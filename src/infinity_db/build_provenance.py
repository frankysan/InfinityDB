"""Deterministic input identity shared by the databases of one offline build."""

from __future__ import annotations

import hashlib
import json
import re
import sqlite3
import tomllib
from contextlib import closing
from pathlib import Path
from typing import Any

BUILD_PROVENANCE_KEY = "database_set_build"
MANIFEST_FORMAT = "InfinityDB database-set build inputs"
MANIFEST_VERSION = 2
FAMILIES = ("army", "rules-n5")
_SHA256 = re.compile(r"[0-9a-f]{64}")

# These modules are shared by web serving and standalone presentation tools.
# Neither transforms the stored Army, Rules or ITS publications.
_PRESENTATION_ONLY_SOURCES = frozenset({
    "src/infinity_db/scenario_map_svg.py",
    "src/infinity_db/theme_palette.py",
})


def canonical_bytes(value: Any) -> bytes:
    return json.dumps(
        value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False,
    ).encode("utf-8")


def file_sha256(path: Path) -> str:
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


# Only reviewed descriptive metadata is irrelevant to database generation.
# Retain dependencies, package identity/version, resource mappings, build
# backend configuration and every unrecognized setting by default.
_PROJECT_DESCRIPTION_FIELDS = frozenset({
    "description", "readme", "license", "license-files", "authors",
    "maintainers", "keywords", "classifiers", "urls",
})


def _pyproject_build_digest(data: bytes) -> str:
    project = tomllib.loads(data.decode("utf-8"))
    tool = project.get("tool")
    for table, fields in (
        (project.get("project"), _PROJECT_DESCRIPTION_FIELDS),
        (tool.get("setuptools") if isinstance(tool, dict) else None, {"license-files"}),
    ):
        if isinstance(table, dict):
            for field in fields:
                table.pop(field, None)
    # A legacy table containing only license-files may disappear after migration.
    if isinstance(tool, dict) and tool.get("setuptools") == {}:
        tool.pop("setuptools")
    if tool == {}:
        project.pop("tool")
    if project.get("project") == {}:
        project.pop("project")
    try:
        content = canonical_bytes(project)
    except (TypeError, ValueError) as exc:
        raise ValueError("Unsupported database-build pyproject configuration") from exc
    return hashlib.sha256(b"InfinityDB pyproject build inputs v1\0" + content).hexdigest()


def build_input_fingerprints(
    root: Path, *, unit_history: bool = False, manifest_version: int = MANIFEST_VERSION,
) -> dict[str, str]:
    """Hash the maintained input envelope without requiring upstream archives."""
    if manifest_version not in (1, MANIFEST_VERSION):
        raise ValueError("Unsupported database-set input manifest version")
    paths = [
        path for directory in (
            "config/catalogs", "config/identity", "config/validation", "config/symbols",
            "data/curated",
        ) for path in (root / directory).rglob("*.json") if path.name != "example.json"
    ]
    # HTTP/browser serving code does not transform runtime database content.
    # Keep the builder/model sources pinned without coupling every web edit
    # to a rebuild of the tracked SQLite publications.
    web_root = root / "src/infinity_db/web"
    paths.extend(
        path for path in (root / "src").rglob("*.py")
        if not path.is_relative_to(web_root)
        and path.relative_to(root).as_posix() not in _PRESENTATION_ONLY_SOURCES
    )
    paths.extend([
        root / "pyproject.toml", root / "data/manifests/symbol-publication.json",
        root / "src/infinity_db/web/static/restrictions-reference.json",
    ])
    if unit_history:
        paths.extend(root / "tools/research" / name for name in (
            "build_army_history_database.py", "project_army_history.py",
            "summarize_army_history.py", "render_player_army_history.py", "render_army_history.py",
        ))
    result = {}
    for path in paths:
        name = path.relative_to(root).as_posix()
        # The envelope consists exclusively of maintained text inputs. Normalize
        # checkout line endings for the same identity on Windows and Unix.
        data = path.read_bytes().replace(b"\r\n", b"\n")
        result[name] = (
            _pyproject_build_digest(data) if name == "pyproject.toml" and manifest_version >= 2
            else hashlib.sha256(data).hexdigest()
        )
    return dict(sorted(result.items()))


def _is_digest(value: Any) -> bool:
    return isinstance(value, str) and _SHA256.fullmatch(value) is not None


def _validate_manifest(manifest: Any) -> None:
    if (
        not isinstance(manifest, dict)
        or set(manifest) - {"history"} != {"format", "formatVersion", "families",
                                          "builderRevision", "source", "inputs"}
        or manifest["format"] != MANIFEST_FORMAT
        or type(manifest["formatVersion"]) is not int
        or manifest["formatVersion"] not in (1, MANIFEST_VERSION)
        or manifest["families"] != list(FAMILIES)
        or not _is_digest(manifest["builderRevision"])
        or not isinstance(manifest["inputs"], dict) or not manifest["inputs"]
    ):
        raise ValueError("Invalid database-set input manifest")
    for identity, digest in manifest["inputs"].items():
        if (
            not isinstance(identity, str) or not identity or "\\" in identity
            or identity.startswith("/") or ":" in identity
            or any(part in {"", ".", ".."} for part in identity.split("/"))
            or not _is_digest(digest)
        ):
            raise ValueError("Invalid database-set input identity or digest")
    if "history" in manifest:
        history = manifest["history"]
        if (not isinstance(history, dict) or set(history) != {"archiveSha256", "databaseSha256"}
                or not all(_is_digest(value) for value in history.values())):
            raise ValueError("Invalid historical Army source identity")
    source = manifest["source"]
    if (
        not isinstance(source, dict)
        or set(source) != {"archiveName", "archiveSha256", "metadataName", "metadataSha256"}
        or any(
            not isinstance(source[name], str) or not source[name]
            or any(char in source[name] for char in "/\\:")
            for name in ("archiveName", "metadataName")
        )
        or any(not _is_digest(source[key]) for key in ("archiveSha256", "metadataSha256"))
    ):
        raise ValueError("Invalid database-set source identity")


def build_set_id(manifest: dict[str, Any]) -> str:
    """Hash inputs before writing any output; never include final database hashes."""
    _validate_manifest(manifest)
    prefix = f"InfinityDB database-set build v{manifest['formatVersion']}\0".encode("ascii")
    content = prefix + canonical_bytes(manifest)
    return hashlib.sha256(content).hexdigest()


def build_record(
    manifest: dict[str, Any], family: str, *, army_generation: str | None = None,
) -> dict[str, Any]:
    record = {
        "formatVersion": 1, "buildSetId": build_set_id(manifest),
        "family": family, "manifest": manifest,
    }
    if army_generation is not None:
        record["requiredArmyExportPairSha256"] = army_generation
    validate_build_record(record, family)
    return record


def validate_build_record(record: Any, family: str) -> dict[str, Any]:
    expected = {"formatVersion", "buildSetId", "family", "manifest"}
    if family == "rules-n5":
        expected.add("requiredArmyExportPairSha256")
    if (
        family not in FAMILIES or not isinstance(record, dict) or set(record) != expected
        or type(record["formatVersion"]) is not int or record["formatVersion"] != 1
        or record["family"] != family
        or record["buildSetId"] != build_set_id(record["manifest"])
        or (family == "rules-n5" and not _is_digest(record["requiredArmyExportPairSha256"]))
    ):
        raise ValueError("Invalid database-set build provenance")
    return record


def _metadata(path: Path, *, rules: bool = False) -> dict[str, Any]:
    from .database.schema import METADATA_TABLE
    from .rules_database import RULES_METADATA_TABLE

    table = RULES_METADATA_TABLE if rules else METADATA_TABLE
    with closing(sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True)) as connection:
        return {
            key: json.loads(value)
            for key, value in connection.execute(f"SELECT key,value FROM {table}")
        }


def validate_set_provenance(army: Path, rules: Path) -> dict[str, Any]:
    """Reject mixed/partial recorded generations; identify older unrecorded sets."""
    army_meta, rules_meta = _metadata(army), _metadata(rules, rules=True)
    records = army_meta.get(BUILD_PROVENANCE_KEY), rules_meta.get(BUILD_PROVENANCE_KEY)
    if BUILD_PROVENANCE_KEY not in army_meta and BUILD_PROVENANCE_KEY not in rules_meta:
        return {"status": "not-recorded"}
    army_record, rules_record = (
        validate_build_record(record, family)
        for record, family in zip(records, FAMILIES, strict=True)
    )
    if army_record["buildSetId"] != rules_record["buildSetId"]:
        raise ValueError("Database-set build generations do not match")
    generation = army_meta.get("export_pair_sha256")
    if not _is_digest(generation) or rules_record["requiredArmyExportPairSha256"] != generation:
        raise ValueError("Rules database requires a different Army export generation")
    if army_meta.get("_meta", {}).get("snapshotArchiveSha256") != (
        army_record["manifest"]["source"]["archiveSha256"]
    ):
        raise ValueError("Database-set manifest does not match the Army source archive")
    metadata = army_meta.get("armyMetadata", {})
    source = army_record["manifest"]["source"]
    if (
        metadata.get("sourceSha256") != source["metadataSha256"]
        or metadata.get("sourceFile") != source["metadataName"]
    ):
        raise ValueError("Database-set manifest does not match the Army metadata source")
    return {
        "status": "matched", "buildSetId": army_record["buildSetId"],
        "builderRevision": army_record["manifest"]["builderRevision"],
        "armyExportPairSha256": generation,
        **({"history": army_record["manifest"]["history"]}
           if "history" in army_record["manifest"] else {}),
    }


def recorded_build_input_sha256(army: Path, relative_path: str) -> str:
    """Read the selected build's recorded input digest without touching source files."""
    record = validate_build_record(_metadata(army).get(BUILD_PROVENANCE_KEY), "army")
    digest = record["manifest"]["inputs"].get(relative_path)
    if not _is_digest(digest):
        raise ValueError(f"Selected database build lacks input identity: {relative_path}")
    return digest


def validate_build_input_freshness(army: Path, root: Path) -> None:
    """Release/source gate: require the maintained checkout inputs recorded by the build."""
    record = validate_build_record(_metadata(army).get(BUILD_PROVENANCE_KEY), "army")
    root = root.resolve()
    expected = record["manifest"]["inputs"]
    actual = build_input_fingerprints(
        root, unit_history="history" in record["manifest"],
        manifest_version=record["manifest"]["formatVersion"],
    )
    changed = sorted(name for name in expected.keys() | actual.keys()
                     if expected.get(name) != actual.get(name))
    if changed:
        raise ValueError(f"Runtime databases require rebuilding after input change: {changed[0]}")
