#!/usr/bin/env sh
# Interactively install or update the server checkout to its newest Git tag.
set -eu

config_file=".infinity-db-deploy.env"

fail() {
  echo "Error: $*" >&2
  exit 1
}

prompt() {
  label="$1"
  default="$2"
  printf '%s [%s]: ' "$label" "$default" >&2
  IFS= read -r answer || exit 1
  printf '%s' "${answer:-$default}"
}

config_value() {
  [ -f "$config_file" ] || return 0
  sed -n "s/^$1=//p" "$config_file" | sed -n '1p' | tr -d '\r'
}

git_root="$(git rev-parse --show-toplevel 2>/dev/null)" ||
  fail "run this script from an InfinityDB Git checkout."
cd "$git_root"

# A local tracked edit could be overwritten by changing tags. Untracked files,
# including the optional deployment config and local raw source data, are preserved.
if [ -n "$(git status --porcelain --untracked-files=no)" ]; then
  fail "the checkout has tracked changes; commit, stash, or discard them first."
fi

echo "Fetching release tags from origin..."
git fetch origin --tags --prune
release_tag="$(git tag --sort=-version:refname | sed -n '1p')"
[ -n "$release_tag" ] || fail "no Git tags are available from origin."

# Always continue with the installer shipped by the target release. Without this
# handoff, an updater started from an older checkout keeps executing the old
# script after git checkout and can apply obsolete deployment behavior.
if [ "${INFINITY_DB_INSTALLER_BOOTSTRAP_TAG:-}" != "$release_tag" ]; then
  bootstrap_script="$(mktemp "${TMPDIR:-/tmp}/infinitydb-install-or-update.XXXXXX")" ||
    fail "could not create a temporary installer."
  if ! git show "$release_tag:scripts/install-or-update.sh" > "$bootstrap_script"; then
    rm -f "$bootstrap_script"
    fail "release $release_tag does not contain scripts/install-or-update.sh."
  fi
  echo "Restarting with installer from $release_tag..."
  if INFINITY_DB_INSTALLER_BOOTSTRAP_TAG="$release_tag" sh "$bootstrap_script"; then
    bootstrap_status=0
  else
    bootstrap_status=$?
  fi
  rm -f "$bootstrap_script"
  exit "$bootstrap_status"
fi

echo "Latest release tag: $release_tag"
printf 'Continue with this release? [Y/n]: '
IFS= read -r continue_answer || exit 1
case "${continue_answer:-Y}" in
  Y|y|yes|YES) ;;
  *) echo "No changes made."; exit 0 ;;
esac

domain_default="$(config_value DOMAIN)"
domain="$(prompt 'Public domain (or localhost)' "${domain_default:-localhost}")"
[ -n "$domain" ] || fail "a domain is required."

retain_default="$(config_value RETAIN_APP_IMAGES)"
retain="$(prompt 'Number of deployment image builds to retain' "${retain_default:-3}")"

metrics_bind_default="$(config_value METRICS_BIND_ADDRESS)"
metrics_bind="$(prompt 'Metrics bind address (loopback or server LAN IP)' "${metrics_bind_default:-127.0.0.1}")"
metrics_port_default="$(config_value METRICS_PORT)"
metrics_port="$(prompt 'Metrics LAN port' "${metrics_port_default:-9090}")"
case "$metrics_bind" in
  0.0.0.0|::|\[::\]) fail "metrics bind address must not be a wildcard address." ;;
esac
case "$metrics_port" in
  *[!0-9]* | '' | 0) fail "metrics port must be an integer between 1 and 65535." ;;
esac
if [ "$metrics_port" -gt 65535 ]; then
  fail "metrics port must be an integer between 1 and 65535."
fi
case "$retain" in
  *[!0-9]* | '' | 0) fail "retention must be a positive integer." ;;
esac

printf 'Save these settings to %s for later runs? [Y/n]: ' "$config_file"
IFS= read -r save_answer || exit 1
case "${save_answer:-Y}" in
  Y|y|yes|YES)
    (
      umask 077
      printf 'DOMAIN=%s\nRETAIN_APP_IMAGES=%s\nMETRICS_BIND_ADDRESS=%s\nMETRICS_PORT=%s\n' \
        "$domain" "$retain" "$metrics_bind" "$metrics_port" > "$config_file"
      chmod 600 "$config_file"
    )
    echo "Saved deployment settings to $config_file."
    ;;
esac

prepare_tracked_release_file() {
  path="$1"
  if git cat-file -e "$release_tag:$path" 2>/dev/null \
    && [ -e "$path" ] \
    && ! git ls-files --error-unmatch -- "$path" >/dev/null 2>&1; then
    echo "Removing legacy untracked $path; $release_tag supplies the tracked release copy."
    rm -f "$path"
  fi
}

prepare_tracked_release_file data/generated/army.db
prepare_tracked_release_file data/generated/rules_n5.db
prepare_tracked_release_file data/generated/its_18.db
prepare_tracked_release_file data/generated/its_17.db
prepare_tracked_release_file data/generated/its_16.db
prepare_tracked_release_file data/generated/casual_scenarios.db

echo "Checking out $release_tag..."
git checkout --detach "$release_tag"

if [ ! -x .venv/bin/python ]; then
  echo "Creating Python virtual environment..."
  python3 -m venv .venv
fi

echo "Installing application dependencies..."
.venv/bin/pip install -e .

[ -f data/generated/army.db ] || fail \
  "release $release_tag does not contain tracked data/generated/army.db."
[ -f data/generated/rules_n5.db ] || fail \
  "release $release_tag does not contain tracked data/generated/rules_n5.db."
[ -f data/generated/its_18.db ] || fail \
  "release $release_tag does not contain tracked data/generated/its_18.db."
[ -f data/generated/its_17.db ] || fail \
  "release $release_tag does not contain tracked data/generated/its_17.db."
[ -f data/generated/its_16.db ] || fail \
  "release $release_tag does not contain tracked data/generated/its_16.db."
[ -f data/generated/casual_scenarios.db ] || fail \
  "release $release_tag does not contain tracked data/generated/casual_scenarios.db."

echo "Deploying tracked release artifacts as image app-$release_tag..."
DOMAIN="$domain" IMAGE_TAG="app-$release_tag" RETAIN_APP_IMAGES="$retain" \
METRICS_BIND_ADDRESS="$metrics_bind" METRICS_PORT="$metrics_port" \
  sh ./scripts/deploy.sh
