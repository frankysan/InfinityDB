"""Conservative delta reconciliation of snapshot-bound loadout corrections."""

from __future__ import annotations

import os
import tempfile
from copy import deepcopy
from pathlib import Path
from typing import Any

from infinity_army_data.merge import parse_source_name
from infinity_db.army_history_pilot import (
    CHILDREN,
    collect_references,
    indexed,
    peripheral_definitions,
    peripheral_signature,
    same,
)
from infinity_db.database.reviewed_loadout_capabilities import load_reviewed_capabilities
from tools.data.compare_army_snapshots import read_snapshot
from tools.data.prepare_update_sources import _load, _pin, _verify_pin
from tools.symbols.export_symbol_source_plan import write_source_plan

CAPABILITIES = Path("data/curated/relationships/loadout-capabilities.json")
Document = dict[str, Any]


class EvidenceError(ValueError):
    """Missing or ambiguous source evidence."""


def _row(rows: Any, identity: int, label: str) -> Document:
    lookup = indexed(rows)
    if lookup is None:
        raise EvidenceError(f"Ambiguous {label}")
    if identity not in lookup:
        raise EvidenceError(f"Missing {label}: {identity}")
    return lookup[identity]


def _matching(rows: Any, ids: set[int], label: str) -> list[Document]:
    if not isinstance(rows, list) or any(
        not isinstance(row, dict) or type(row.get("id")) is not int for row in rows
    ):
        raise EvidenceError(f"Invalid {label} catalog")
    return [row for row in rows if row["id"] in ids]


def _resolve_unit_peripherals(unit: Document, army: Document) -> None:
    """Compare only exact referenced definitions, not recycled Army-local IDs."""
    signatures = peripheral_definitions(army)
    definitions = indexed(army.get("filters", {}).get("peripheral", [])) or {}

    def visit(row: Document, level: str) -> None:
        if "peripheral" in row:
            refs = row["peripheral"]
            if peripheral_signature(refs, signatures) is None:
                raise EvidenceError("Missing or ambiguous attached Peripheral definition")
            row["peripheral"] = [
                {
                    "definition": {
                        key: value for key, value in definitions[ref["id"]].items()
                        if key != "id"
                    },
                    "reference": {key: value for key, value in ref.items() if key != "id"},
                }
                for ref in refs
            ]
        for field, child in CHILDREN.get(level, {}).items():
            rows = indexed(row.get(field, []))
            if rows is None:
                raise EvidenceError(f"Ambiguous {level} {field}")
            for value in rows.values():
                visit(value, child)

    visit(unit, "unit")


def _evidence(documents: dict[str, Document], fact: Document) -> tuple[Document, Document]:
    members = [
        name for name in documents
        if (identity := parse_source_name(name)) and identity[0] == fact["armyId"]
    ]
    if len(members) != 1:
        raise EvidenceError("Missing or ambiguous Army member")
    member = members[0]
    army = documents[member]
    unit = deepcopy(_row(army.get("units"), fact["unitId"], "Unit"))
    group = _row(unit.get("profileGroups"), fact["groupId"], "profile group")
    option = _row(group.get("options"), fact["optionId"], "loadout")
    if option.get("name") != fact["loadoutName"]:
        raise EvidenceError("Loadout identity label changed")
    if fact["catalog"] != "equipment":
        raise EvidenceError("No reviewed delta evidence contract for this catalog")
    meta = documents.get("metadata.json", {})
    refs, _ = collect_references({"units": [unit]})
    refs.setdefault("equips", set()).add(fact["itemId"])
    target = _row(meta.get("equips"), fact["itemId"], "metadata equipment")
    if target.get("name") != fact["itemName"]:
        raise EvidenceError("Catalog identity label changed")
    filters = army.get("filters", {})
    if not isinstance(filters, dict):
        raise EvidenceError("Invalid Army filters")
    catalogs = {}
    for field, source in (("equips", "equip"), ("skills", "skills"), ("weapons", "weapons")):
        ids = refs.get(field, set())
        catalogs[field] = {
            "metadata": _matching(meta.get(field, []), ids, field),
            "local": _matching(filters.get(source, []), ids, source),
        }
    # Preserve owning Unit context while resolving only referenced Peripherals.
    _resolve_unit_peripherals(unit, army)
    evidence = {
        "member": member, "unit": unit, "catalogs": catalogs,
        "extras": filters.get("extras", []),
    }
    return evidence, option


def _references(option: Document, identity: int) -> list[Document]:
    rows = option.get("equip", [])
    if not isinstance(rows, list) or any(
        not isinstance(row, dict) or type(row.get("id")) is not int for row in rows
    ):
        raise EvidenceError("Ambiguous loadout Equipment occurrences")
    return [row for row in rows if row["id"] == identity]


def reconcile_fact(
    before: dict[str, Document], after: dict[str, Document], fact: Document,
) -> Document:
    result: Document = {"fact": fact}
    try:
        old, old_option = _evidence(before, fact)
        new, new_option = _evidence(after, fact)
        result.update({"before": old, "after": deepcopy(new)})
        if _references(old_option, fact["itemId"]):
            raise EvidenceError("Previously reviewed omission is not present in baseline")
        incoming = _references(new_option, fact["itemId"])
        if incoming:
            if len(incoming) != 1:
                raise EvidenceError("Multiple incoming correction occurrences")
            row = incoming[0]
            if (set(row) - {"id", "order", "q", "extra"}
                    or not same(row.get("q"), None) and not same(row.get("q"), 1)
                    or not same(row.get("extra"), None) and not same(row.get("extra"), [])):
                raise EvidenceError("Incoming occurrence has different or ambiguous parameters")
            new_option["equip"].remove(row)
            # An omitted field and an empty list have different source meaning;
            # only restore field absence when this exact addition created it.
            if "equip" not in old_option and not new_option["equip"]:
                del new_option["equip"]
            if same(old, new):
                return {**result, "disposition": "retire-proposed",
                        "reason": "Exact unqualified occurrence now supplied by Army"}
        elif same(old, new):
            return {**result, "disposition": "renew",
                    "reason": "Exact Unit and relevant catalog context unchanged"}
        return {**result, "disposition": "review", "reason": "Relevant context changed"}
    except EvidenceError as exc:
        return {**result, "disposition": "review", "reason": str(exc)}


def prepare_loadout_reconciliation(
    root: Path, run: Path, baseline: Document, sources: Document,
) -> Document:
    path = root / CAPABILITIES
    pin = _pin(path)
    bound, facts, _ = load_reviewed_capabilities(path)
    before, old = read_snapshot(
        _verify_pin(baseline["army"]), _verify_pin(baseline["armyManifest"]),
    )
    after, new = read_snapshot(
        _verify_pin(sources["army"]), _verify_pin(sources["armyManifest"]),
    )
    if before["source"]["language"] != after["source"]["language"]:
        raise ValueError("Army reconciliation languages differ")
    if bound == before["archiveSha256"]:
        findings = [reconcile_fact(old, new, fact) for fact in facts]
    else:
        findings = [
            {"fact": fact, "disposition": "review",
             "reason": "Maintained correction is not bound to the baseline Army"}
            for fact in facts
        ]
    _verify_pin(pin)
    report = write_source_plan(run / "loadout-reconciliation.json", {
        "formatVersion": 1, "maintained": pin, "before": before, "after": after,
        "findings": findings,
    })
    candidate = None
    if all(finding["disposition"] != "review" for finding in findings):
        document = _load(path)
        document["snapshotArchiveSha256"] = after["archiveSha256"]
        document["sourceArchive"] = after["archiveName"]
        document["facts"] = [
            finding["fact"] for finding in findings if finding["disposition"] == "renew"
        ]
        candidate_path = write_source_plan(run / "loadout-capabilities-candidate.json", document)
        load_reviewed_capabilities(candidate_path)
        candidate = _pin(candidate_path)
    _verify_pin(pin)
    return {
        "report": _pin(report), "candidate": candidate,
        "dispositions": [finding["disposition"] for finding in findings],
    }


def check_loadout_reconciliation(
    root: Path, run: Path, review: Document, *, applying: bool = False,
    installed: bool = False,
) -> Document | None:
    """Verify the reviewed candidate and allow only old or approved installed bytes."""
    reconciliation = review.get("loadoutReconciliation")
    if not reconciliation:
        return None
    report_path = _verify_pin(reconciliation["report"])
    report = _load(report_path)
    if (report_path != (run / "loadout-reconciliation.json").resolve()
            or report["formatVersion"] != 1
            or report["before"]["archiveSha256"] != review["baseline"]["army"]["sha256"]
            or report["after"]["archiveSha256"] != review["armySha256"]
            or report["before"]["manifestSha256"] != review["baseline"]["armyManifest"]["sha256"]
            or report["after"]["manifestSha256"] !=
            _load(_verify_pin(review["sources"]))["armyManifest"]["sha256"]
            or report["maintained"]["path"] != str((root / CAPABILITIES).resolve())
            or reconciliation["dispositions"] != [
                finding["disposition"] for finding in report["findings"]
            ]):
        raise ValueError("Loadout reconciliation lineage changed")
    candidate = reconciliation["candidate"]
    if candidate is not None:
        path = _verify_pin(candidate)
        bound, facts, _ = load_reviewed_capabilities(path)
        if (path != (run / "loadout-capabilities-candidate.json").resolve()
                or bound != review["armySha256"]
                or "review" in reconciliation["dispositions"]
                or not same(list(facts), [
                    finding["fact"] for finding in report["findings"]
                    if finding["disposition"] == "renew"
                ])):
            raise ValueError("Loadout reconciliation candidate differs from reviewed findings")
    current = _pin(root / CAPABILITIES)
    if candidate is not None and applying and current["sha256"] == candidate["sha256"]:
        return candidate
    if installed or current != report["maintained"]:
        raise ValueError("Maintained loadout correction input changed")
    return candidate


def apply_loadout_reconciliation(root: Path, run: Path, review: Document) -> None:
    """Install exactly the approved candidate; retry accepts identical installed bytes."""
    if not review.get("loadoutReconciliation"):
        return
    candidate = check_loadout_reconciliation(root, run, review, applying=True)
    if candidate is None:
        raise ValueError("Loadout reconciliation still requires review")
    target = root / CAPABILITIES
    if _pin(target)["sha256"] == candidate["sha256"]:
        return
    payload = _verify_pin(candidate).read_bytes()
    with tempfile.NamedTemporaryFile(dir=target.parent, delete=False) as handle:
        pending = Path(handle.name)
    try:
        pending.write_bytes(payload)
        if _pin(pending)["sha256"] != candidate["sha256"]:
            raise ValueError("Loadout reconciliation candidate changed during transfer")
        check_loadout_reconciliation(root, run, review, applying=True)
        os.replace(pending, target)
    finally:
        pending.unlink(missing_ok=True)
    check_loadout_reconciliation(root, run, review, applying=True, installed=True)



def main() -> int:
    """Prepare a standalone read-only reconciliation for retained source endpoints."""
    import argparse
    import json
    import re

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--before", type=Path, required=True)
    parser.add_argument("--before-manifest", type=Path, required=True)
    parser.add_argument("--after", type=Path, required=True)
    parser.add_argument("--after-manifest", type=Path, required=True)
    parser.add_argument("--run", required=True)
    args = parser.parse_args()
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{0,127}", args.run):
        parser.error("Expected explicit reconciliation run ID")
    root = Path(__file__).resolve().parents[2]
    run = root / "local/work/loadout-reconciliation" / args.run
    result = prepare_loadout_reconciliation(
        root, run,
        {"army": _pin(args.before), "armyManifest": _pin(args.before_manifest)},
        {"army": _pin(args.after), "armyManifest": _pin(args.after_manifest)},
    )
    findings = _load(_verify_pin(result["report"]))["findings"]
    print(json.dumps({
        **result, "findings": [
            {key: finding[key] for key in ("fact", "disposition", "reason")}
            for finding in findings
        ],
    }, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
