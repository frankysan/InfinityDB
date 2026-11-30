"""Compare individual normalization warnings for verified Army endpoints."""

from __future__ import annotations

import argparse
import json
import re
import sqlite3
from collections import Counter
from contextlib import closing
from pathlib import Path
from typing import Any
from zipfile import ZipFile

from infinity_army_data.cli import snapshot_downloaded_on
from infinity_army_data.merge import load_sources, merge_sources, parse_source_name, validate_master
from infinity_army_data.metadata import decode_metadata
from infinity_army_data.normalize import normalize_master, validate_normalized
from infinity_db.army_history_pilot import CHILDREN
from infinity_db.display_identities import load_display_identity_curated
from infinity_db.identities import load_identity_config
from infinity_db.source_anomalies import (
    SourceAnomalyBaselineError,
    load_source_anomaly_baseline,
    validate_normalized_source_anomalies,
)
from tools.data.compare_army_snapshots import read_snapshot
from tools.data.prepare_update_sources import _load, _pin, _verify_pin
from tools.symbols.export_symbol_source_plan import write_source_plan

Document = dict[str, Any]
BASELINE = Path("config/validation/source-anomalies.json")


def _encoded(value: Any) -> str:
    return json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(",", ":"))


def warning_inventory(normalized: Document) -> list[Document]:
    """Preserve complete typed warning records; reject inconsistent summaries."""
    warnings = normalized["warnings"]
    if not isinstance(warnings, list) or any(
        not isinstance(row, dict) or not isinstance(row.get("code"), str)
        or not isinstance(row.get("message"), str) for row in warnings
    ):
        raise ValueError("Invalid normalization warning records")
    counts = dict(Counter(row["code"] for row in warnings))
    meta = normalized["_meta"]
    if _encoded(counts) != _encoded(meta["warningCounts"]) or (
        type(meta["warningCount"]) is not int or meta["warningCount"] != len(warnings)
    ):
        raise ValueError("Normalization warning inventory differs from summary")
    return sorted(warnings, key=_encoded)


def compare_inventory(before: list[Document], after: list[Document]) -> Document:
    """A replaced warning is removal plus addition, even at identical counts."""
    old = Counter(map(_encoded, before))
    new = Counter(map(_encoded, after))
    return {
        "unchanged": sum((old & new).values()),
        "removed": [json.loads(item) for item in sorted((old - new).elements())],
        "added": [json.loads(item) for item in sorted((new - old).elements())],
    }


def _owners(document: Document):
    def visit(row: Document, level: str, path: list[Any]):
        if level in {"group", "profile", "loadout", "unitOption"}:
            yield path, row
        for field, child in CHILDREN.get(level, {}).items():
            for item in row.get(field, []):
                yield from visit(item, child, [*path, field, item["id"]])

    yield from visit(document, "faction", [])


def source_coordinates(documents: dict[str, Document], warnings: list[Document]) -> list[Document]:
    """Expand warnings whose normalizer messages omit occurrence positions or owners.

    Retain all source coordinates (including global-option appearances in each
    Army member), not generated occurrence IDs or a first-reference heuristic.
    """
    placeholders = {
        (row["context"]["catalog"], row["context"]["item_id"])
        for row in warnings if row["code"] == "catalog_placeholder"
    }
    units = {
        row["context"]["unit_id"] for row in warnings if row["code"] == "unit_placeholder"
    }
    fireteams = {
        (row["context"]["army_id"], row["context"]["fireteam_id"], row["context"]["slug"])
        for row in warnings if row["code"] in {
            "fireteam_unit_not_in_army", "unresolved_fireteam_slug", "ambiguous_fireteam_slug",
        }
    }
    evidence = []
    for member, document in sorted(documents.items()):
        identity = parse_source_name(member)
        if identity is None:
            continue
        def emit(code: str, path: list[Any], value: Any, member: str = member) -> None:
            evidence.append({"code": code, "member": member, "path": path, "value": value})

        for path, owner in _owners(document):
            if ("category", owner.get("category")) in placeholders:
                emit("catalog_placeholder", [*path, "category"], owner["category"])
            for field in ("skills", "equip", "weapons", "peripheral"):
                for position, ref in enumerate(owner.get(field, []), 1):
                    if not isinstance(ref, dict):
                        continue
                    coordinate = [*path, field, position]
                    if ref.get("id") is None:
                        emit("anonymous_reference", coordinate, ref)
                    if (field, ref.get("id")) in placeholders:
                        emit("catalog_placeholder", coordinate, ref)
                    extras = ref.get("extra")
                    for extra_position, extra in enumerate(
                        extras if isinstance(extras, list) else [], 1,
                    ):
                        if ("extras", extra) in placeholders:
                            emit("catalog_placeholder", [*coordinate, "extra", extra_position], ref)
            if ("type", owner.get("type")) in placeholders:
                emit("catalog_placeholder", [*path, "type"], owner["type"])
            for position, value in enumerate(owner.get("chars", []), 1):
                if ("chars", value) in placeholders:
                    emit("catalog_placeholder", [*path, "chars", position], value)
        for relation_id, relation in enumerate(document.get("relations", []), 1):
            for row_id, row in enumerate(relation.get("units", []), 1):
                path = ["relations", relation_id, "units", row_id]
                if row.get("unit") in units:
                    emit("unit_placeholder", path, row)
                for dep_id, dependency in enumerate(row.get("depends", []), 1):
                    if dependency.get("unit") in units:
                        emit("unit_placeholder", [*path, "depends", dep_id], dependency)
        for team_id, team in enumerate((document.get("fireteamChart") or {}).get("teams", []), 1):
            for row_id, row in enumerate(team.get("units", []), 1):
                if (identity[0], team_id, row.get("slug")) in fireteams:
                    emit("fireteam_reference", ["fireteamChart", "teams", team_id, "units", row_id],
                         {"team": team.get("name"), "member": row})
    return sorted(evidence, key=_encoded)


def effective_warning_delta(
    before: list[Document], after: list[Document],
    before_coordinates: list[Document], after_coordinates: list[Document],
) -> tuple[Document, list[Document]]:
    """Ignore first-reference changes only with identical complete Category evidence.

    The normalizer creates each catalog placeholder once. Its reason records
    the first encounter, not the identity or complete reference set. Retain
    the original warning bytes separately for runtime verification.
    """
    def category_warning(row: Document) -> bool:
        context = row.get("context", {})
        return row["code"] == "catalog_placeholder" and context.get("catalog") == "category"

    def references(rows: list[Document], identity: Any) -> list[Document]:
        return [
            row for row in rows if row["code"] == "catalog_placeholder"
            and row["path"][-1] == "category" and _encoded(row["value"]) == _encoded(identity)
        ]

    def without_reason(row: Document) -> Document:
        return {
            **row, "context": {key: value for key, value in row["context"].items()
                               if key != "reason"},
        }

    old, new = list(before), list(after)
    equivalent = []
    for row in before:
        if not category_warning(row):
            continue
        matches = [other for other in new if category_warning(other)
                   and _encoded(without_reason(row)) == _encoded(without_reason(other))]
        if len(matches) != 1 or _encoded(matches[0]) == _encoded(row):
            continue
        identity = row["context"]["item_id"]
        prior_refs = references(before_coordinates, identity)
        next_refs = references(after_coordinates, identity)
        if not prior_refs or compare_inventory(prior_refs, next_refs) != {
            "unchanged": len(prior_refs), "removed": [], "added": [],
        }:
            continue
        # Only one warning per catalog identity is emitted by the normalizer.
        if sum(category_warning(other) and _encoded(without_reason(other))
               == _encoded(without_reason(row)) for other in old) != 1:
            continue
        old.remove(row)
        new.remove(matches[0])
        equivalent.append({"before": row, "after": matches[0], "references": len(prior_refs)})
    return compare_inventory(old, new), equivalent


def normalize_snapshot(archive: Path, manifest: Path) -> tuple[Document, Document, list[Document]]:
    """Run the real normalization path, without writing or exporting databases."""
    endpoint, documents = read_snapshot(archive, manifest)
    sources, _ = load_sources(archive)
    master = merge_sources(sources)
    with ZipFile(archive) as source:
        master["armyMetadata"] = decode_metadata(source.read("metadata.json"), "metadata.json")
    master["_meta"].update(
        snapshotDownloadedOn=snapshot_downloaded_on(archive),
        snapshotArchiveSha256=endpoint["archiveSha256"],
    )
    validate_master(master, sources)
    config = load_identity_config()
    display = load_display_identity_curated()
    normalized = normalize_master(
        master, canonical_faction_overrides=config.canonical_faction_overrides,
        display_army_overrides=display.resolve_master(master),
    )
    validate_normalized(normalized)
    warnings = warning_inventory(normalized)
    coordinates = source_coordinates(documents, warnings)
    if _pin(archive)["sha256"] != endpoint["archiveSha256"] or (
        _pin(manifest)["sha256"] != endpoint["manifestSha256"]
    ):
        raise ValueError("Army endpoint changed during warning normalization")
    return endpoint, {"_meta": normalized["_meta"], "warnings": warnings}, coordinates


def prepare_anomaly_reconciliation(
    root: Path, run: Path, baseline: Document, sources: Document,
) -> Document:
    policy = _pin(root / BASELINE)
    ceiling = load_source_anomaly_baseline(root / BASELINE)
    before, old, old_coordinates = normalize_snapshot(
        _verify_pin(baseline["army"]), _verify_pin(baseline["armyManifest"]),
    )
    after, new, new_coordinates = normalize_snapshot(
        _verify_pin(sources["army"]), _verify_pin(sources["armyManifest"]),
    )
    if before["source"]["language"] != after["source"]["language"]:
        raise ValueError("Anomaly comparison languages differ")
    old_warnings, new_warnings = warning_inventory(old), warning_inventory(new)
    delta = compare_inventory(old_warnings, new_warnings)
    coordinate_delta = compare_inventory(old_coordinates, new_coordinates)
    effective, equivalent = effective_warning_delta(
        old_warnings, new_warnings, old_coordinates, new_coordinates,
    )
    count_blocker = None
    try:
        validate_normalized_source_anomalies(new, ceiling)
    except SourceAnomalyBaselineError as exc:
        count_blocker = str(exc)
    blockers = []
    if effective["added"]:
        blockers.append("New or changed normalization warnings require review.")
    if coordinate_delta["added"]:
        blockers.append("New or changed anomaly source coordinates require review.")
    if count_blocker:
        blockers.append(count_blocker)
    _verify_pin(policy)
    report = {
        "formatVersion": 1, "policy": policy, "before": before, "after": after,
        "oldWarnings": old_warnings, "newWarnings": new_warnings,
        "oldCoordinates": old_coordinates, "newCoordinates": new_coordinates,
        "warningDelta": delta, "coordinateDelta": coordinate_delta,
        "effectiveWarningDelta": effective, "equivalentFirstReferenceChanges": equivalent,
        "beforeCounts": old["_meta"]["warningCounts"], "afterCounts": new["_meta"]["warningCounts"],
        "blockers": blockers,
    }
    path = write_source_plan(run / "anomaly-reconciliation.json", report)
    return {
        "report": _pin(path), "blockers": blockers,
        "warnings": {"unchanged": delta["unchanged"], "added": len(delta["added"]),
                     "removed": len(delta["removed"])},
        "equivalentFirstReferenceChanges": len(equivalent),
        "coordinates": {"unchanged": coordinate_delta["unchanged"],
                        "added": len(coordinate_delta["added"]),
                        "removed": len(coordinate_delta["removed"])},
    }


def check_anomaly_reconciliation(root: Path, run: Path, review: Document) -> None:
    result = review.get("anomalyReconciliation")
    if not result:
        return
    path = _verify_pin(result["report"])
    report = _load(path)
    sources = _load(_verify_pin(review["sources"]))
    if (path != (run / "anomaly-reconciliation.json").resolve()
            or report["formatVersion"] != 1
            or _verify_pin(report["policy"]) != (root / BASELINE).resolve()
            or report["before"]["archiveSha256"] != review["baseline"]["army"]["sha256"]
            or report["before"]["manifestSha256"] != review["baseline"]["armyManifest"]["sha256"]
            or report["after"]["archiveSha256"] != review["armySha256"]
            or report["after"]["manifestSha256"] != sources["armyManifest"]["sha256"]
            or report["blockers"] != result["blockers"]):
        raise ValueError("Anomaly reconciliation lineage changed")
    for name, prefix in (("warnings", "warning"), ("coordinates", "coordinate")):
        delta = compare_inventory(
            report["old" + name.capitalize()], report["new" + name.capitalize()],
        )
        if _encoded(delta) != _encoded(report[prefix + "Delta"]) or result[name] != {
            "unchanged": delta["unchanged"], "added": len(delta["added"]),
            "removed": len(delta["removed"]),
        }:
            raise ValueError("Anomaly reconciliation inventory changed")
    effective, equivalent = effective_warning_delta(
        report["oldWarnings"], report["newWarnings"],
        report["oldCoordinates"], report["newCoordinates"],
    )
    if (_encoded(effective) != _encoded(report["effectiveWarningDelta"])
            or _encoded(equivalent) != _encoded(report["equivalentFirstReferenceChanges"])
            or result["equivalentFirstReferenceChanges"] != len(equivalent)):
        raise ValueError("Anomaly reconciliation equivalence changed")


def verify_anomaly_materialization(database: Path, review: Document) -> None:
    result = review.get("anomalyReconciliation")
    if not result:
        return
    report = _load(_verify_pin(result["report"]))
    with closing(sqlite3.connect(database.resolve().as_uri() + "?mode=ro", uri=True)) as db:
        metadata = {key: json.loads(value) for key, value in db.execute(
            "SELECT key, value FROM __infinity_metadata WHERE key IN ('_meta', 'warnings')"
        )}
    if metadata["_meta"]["snapshotArchiveSha256"] != review["armySha256"] or (
        _encoded(warning_inventory(metadata)) != _encoded(report["newWarnings"])
    ):
        raise ValueError("Runtime normalization warnings differ from reviewed evidence")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--before", type=Path, required=True)
    parser.add_argument("--before-manifest", type=Path, required=True)
    parser.add_argument("--after", type=Path, required=True)
    parser.add_argument("--after-manifest", type=Path, required=True)
    parser.add_argument("--database", type=Path, help="Verify a database for the incoming Army")
    parser.add_argument("--run", required=True)
    args = parser.parse_args()
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{0,127}", args.run):
        parser.error("Expected explicit reconciliation run ID")
    root = Path(__file__).resolve().parents[2]
    run = root / "local/work/anomaly-reconciliation" / args.run
    result = prepare_anomaly_reconciliation(
        root, run, {"army": _pin(args.before), "armyManifest": _pin(args.before_manifest)},
        {"army": _pin(args.after), "armyManifest": _pin(args.after_manifest)},
    )
    report = _load(_verify_pin(result["report"]))
    if args.database:
        pin = _pin(args.database)
        verify_anomaly_materialization(args.database, {
            "anomalyReconciliation": result, "armySha256": report["after"]["archiveSha256"],
        })
        _verify_pin(pin)
    print(json.dumps({
        "databaseVerified": bool(args.database),
        **result, "beforeCounts": report["beforeCounts"], "afterCounts": report["afterCounts"],
        "addedWarningRecords": report["warningDelta"]["added"],
        "removedWarningRecords": report["warningDelta"]["removed"],
        "addedCoordinateCodes": dict(Counter(
            row["code"] for row in report["coordinateDelta"]["added"]
        )),
        "removedCoordinateCodes": dict(Counter(
            row["code"] for row in report["coordinateDelta"]["removed"]
        )),
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
