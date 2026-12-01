"""Prepare pinned, source-locatable Unit comparison research; never publish decisions."""

from __future__ import annotations

import argparse
import hashlib
import json
import sqlite3
from collections import Counter, defaultdict
from contextlib import closing
from pathlib import Path
from typing import Any
from urllib.parse import quote
from zipfile import ZipFile

from infinity_db.database_set import DEFAULT_DATABASE_DIRECTORY, validate_database_set
from tools.data.payload_audit_common import metadata, sha256_file
from tools.research.report_output import require_new_audit_outputs, write_audit_text_or_exit

# Discovery hints only: retain exact Army item IDs and extras, not inferred rules.
ROLE_TERMS = (
    "hacking device", "doctor", "engineer", "forward observer", "paramedic",
    "camouflage", "combat jump", "parachutist", "infiltration", "sensor",
    "repeater", "multispectral visor", "total reaction", "guided",
    "chain of command", "strategos", "peripheral", "minelayer",
)
STATS = ("move", "cc", "bs", "ph", "wip", "arm", "bts", "w", "s", "str")


def compact(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def profile_hints(
    group: dict[str, Any], names: dict[str, dict[int, str]],
) -> set[str]:
    """Group similar source profiles/options without combining different payloads."""
    hints = set()
    category = group.get("category")
    for profile in group.get("profiles", []):
        shape = [profile.get(key) for key in ("type", "s", "str")]
        hints.add(compact(["profile-shape", *shape]))
        hints.add(compact(["profile-stats", profile.get("type"),
                           *[profile.get(key) for key in STATS]]))
    for layer, rows in (("profile", group.get("profiles", [])),
                        ("loadout", group.get("options", []))):
        for row in rows:
            if layer == "loadout" and row.get("disabled"):
                continue
            for field in ("skills", "equip"):
                for item in row.get(field, []):
                    name = names[field].get(item["id"], "")
                    if any(term in name.casefold() for term in ROLE_TERMS):
                        # A loadout item is scoped to its own group category, not
                        # arbitrarily attached to every profile in that group.
                        scope = row.get("type") if layer == "profile" else category
                        hints.add(compact([layer, scope, field, item["id"],
                                           item.get("extra", []), name]))
    return hints


def unit_payload(unit: dict[str, Any]) -> dict[str, Any]:
    """Retain group boundaries, raw IDs, qualifiers, orders and include relations."""
    return {key: unit[key] for key in ("profileGroups", "options", "notes", "spectables")
            if key in unit}


def build_index(
    db: sqlite3.Connection, archive: ZipFile, report: dict[str, Any],
) -> dict[str, Any]:
    db.row_factory = sqlite3.Row
    endpoints = {row["href"]: row for row in report["items"] if row["domain"] == "Unit"}
    if len(endpoints) != sum(row["domain"] == "Unit" for row in report["items"]):
        raise ValueError("Duplicate published Unit route")
    units: dict[int, dict[str, Any]] = {}
    for row in db.execute(
        "SELECT lu.id, lu.name, lu.main_army_id, s.slug "
        "FROM logical_units lu JOIN application_domain_slugs s ON "
        "s.domain='units' AND s.application_id=lu.id AND s.status='resolved' "
        "ORDER BY lu.id"
    ):
        endpoint = endpoints.pop("/units/" + quote(row["slug"], safe=""), None)
        if endpoint is not None:
            units[row["id"]] = {
                "logicalId": row["id"], "slug": row["slug"], "name": row["name"],
                "mainArmyId": row["main_army_id"], "endpoint": endpoint["id"],
                "status": endpoint["status"], "reviewFingerprint": endpoint["reviewFingerprint"],
                "variants": {},
            }
    if endpoints:
        raise ValueError(f"Unmapped Unit routes: {sorted(endpoints)}")
    names = {
        field: dict(db.execute(f"SELECT id,name FROM {table}"))
        for field, table in (("skills", "skills"), ("equip", "equipment"))
    }
    groups: dict[str, set[int]] = defaultdict(set)
    counts: Counter[str] = Counter()
    for army in db.execute("SELECT id,kind,source_file,source_sha256 FROM army_lists ORDER BY id"):
        member = army["source_file"]
        raw = archive.read(member)
        if hashlib.sha256(raw).hexdigest() != army["source_sha256"]:
            raise ValueError(f"Archive member differs from publication: {member}")
        source = json.loads(raw)["units"]
        memberships = list(db.execute(
            "SELECT au.unit_id,au.position,au.availability_kind,ls.logical_unit_id "
            "FROM army_units au LEFT JOIN logical_unit_sources ls "
            "ON ls.source_unit_id=au.unit_id WHERE au.army_id=? ORDER BY au.position",
            (army["id"],),
        ))
        if len(memberships) != len(source):
            raise ValueError(f"Army occurrence count differs: {member}")
        counts["archiveMembers"] += 1
        for position, (row, unit) in enumerate(zip(memberships, source, strict=True)):
            if row["position"] != position + 1 or row["unit_id"] != unit["id"]:
                raise ValueError(f"Army occurrence identity differs: {member}/units/{position}")
            counts["sourceOccurrences"] += 1
            logical_id = row["logical_unit_id"]
            if logical_id not in units:
                counts["nonInventoryOccurrences"] += 1
                continue
            payload = unit_payload(unit)
            fingerprint = hashlib.sha256(compact(payload).encode()).hexdigest()
            variants = units[logical_id]["variants"]
            variant = variants.setdefault(fingerprint, {"payload": payload, "sources": []})
            variant["sources"].append({
                "member": member, "pointer": f"/units/{position}", "sourceUnitId": unit["id"],
                "sourceSlug": unit["slug"], "armyId": army["id"], "armyKind": army["kind"],
                "availabilityKind": row["availability_kind"],
            })
            counts["inventoryOccurrences"] += 1
            # Keep ordinary and reinforcement evidence in separate candidate groups.
            for group in payload.get("profileGroups", []):
                for hint in profile_hints(group, names):
                    groups[compact([army["kind"], *json.loads(hint)])].add(logical_id)
    rows = sorted(units.values(), key=lambda row: row["slug"])
    for row in rows:
        counts["distinctUnitVariants"] += len(row["variants"])
        row["variants"] = [
            {"fingerprint": key, **variant} for key, variant in sorted(row["variants"].items())
        ]
        if not row["variants"]:
            counts["unitsWithoutSourceOccurrence"] += 1
    candidates = [
        {"key": json.loads(key), "logicalIds": sorted(ids)}
        for key, ids in sorted(groups.items()) if len(ids) >= 2
    ]
    covered = {unit_id for candidate in candidates for unit_id in candidate["logicalIds"]}
    counts["units"] = len(rows)
    counts["candidateGroups"] = len(candidates)
    counts["candidateUnits"] = len(covered)
    counts["unitsWithoutCandidateGroup"] = len(rows) - len(covered)
    return {"counts": dict(counts), "groups": candidates, "units": rows}


def index_text(header: dict[str, Any], index: dict[str, Any]) -> str:
    """Provide one line per record and an exact directory for bounded reads."""
    first_unit_line = max(1, len(index["groups"])) + 6
    directory = {
        row["logicalId"]: [row["slug"], line]
        for line, row in enumerate(index["units"], start=first_unit_line)
    }
    output = compact(header)[:-1] + ',\n"unitDirectory":' + compact(directory)
    output += ',\n"groups":[\n'
    output += ",\n".join(compact(row) for row in index["groups"]) + '\n],\n"units":[\n'
    output += ",\n".join(compact(row) for row in index["units"]) + "\n]}\n"
    return output


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--db-dir", type=Path, default=DEFAULT_DATABASE_DIRECTORY)
    parser.add_argument("--archive", required=True, type=Path)
    parser.add_argument("--ledger-report", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    require_new_audit_outputs(parser, args.output)
    publication = validate_database_set(args.db_dir, require_complete=True)
    report = json.loads(args.ledger_report.read_text(encoding="utf-8"))
    if report["publicationSha256"] != publication["sha256"]:
        raise ValueError("Comparison report is from another publication")
    archive_hash = sha256_file(args.archive)
    uri = (args.db_dir / "army.db").resolve().as_uri() + "?mode=ro"
    with closing(sqlite3.connect(uri, uri=True)) as db, ZipFile(args.archive) as archive:
        db.row_factory = sqlite3.Row
        if metadata(db).get("snapshotArchiveSha256") != archive_hash:
            raise ValueError("Archive is from another Army snapshot")
        index = build_index(db, archive, report)
    header = {"formatVersion": 1, "archiveSha256": archive_hash,
              "publicationSha256": publication["sha256"],
              "policySha256": report["policySha256"], "counts": index["counts"]}
    write_audit_text_or_exit(parser, args.output, index_text(header, index))
    print(json.dumps(index["counts"], indent=2))


if __name__ == "__main__":
    main()
