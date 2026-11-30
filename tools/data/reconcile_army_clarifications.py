"""Read-only exact Army evidence comparisons for the official clarification register."""

from __future__ import annotations

import argparse
import hashlib
import json
import re
from collections import Counter
from pathlib import Path
from typing import Any

from infinity_army_data.merge import parse_source_name
from infinity_db.army_history_pilot import CHILDREN, indexed, same
from infinity_db.fireteam_semantics import fto_option_matches, member_fto_marker
from tools.data.compare_army_snapshots import read_snapshot
from tools.data.prepare_update_sources import _load, _pin, _verify_pin
from tools.symbols.export_symbol_source_plan import write_source_plan

Document = dict[str, Any]
REGISTER = Path("docs/official-source-clarifications.md")
DECISIONS = Path("config/validation/army-clarification-reviews.json")

# Explicit scope inventory: an unclassified new register entry must not silently
# disappear from an Army update. Non-Army entries retain their separate owners.
NON_ARMY = frozenset({
    "SRC-002", "SRC-003", "SRC-004", "SRC-005", "SRC-006", "SRC-007", "SRC-008",
    "SRC-011", "SRC-022", "SRC-023", "SRC-025", "SRC-026", "SRC-031", "SRC-034",
})
SPECIAL = frozenset({"SRC-009", "SRC-030"})
QUALIFIERS = {
    "SRC-001": ("equip", (101,), 344),
    "SRC-027": ("skills", (272,), 1),
    "SRC-028": ("skills", (83,), 33),
    "SRC-029": ("skills", (49, 53), 366),
    "SRC-032": ("skills", (240,), 4),
    "SRC-033": ("skills", (47,), 277),
}
# IDs from the register or its linked source research. For the remaining
# weapon families the exact source label discovers IDs, then all same-ID modes
# are retained (including modes whose names differ).
WEAPONS = {
    "SRC-010": ((226, 25), ()),
    "SRC-012": ((62, 63, 196, 197, 199, 220, 243), (
        "ap mine", "e/m mine", "monofilament mine", "para mine",
        "shock mine", "viral mine", "dazer",
    )),
    "SRC-013": ((220,), ("para mine",)),
    "SRC-014": ((73, 114), ("sepsitor", "sepsitor plus")),
    "SRC-015": ((182,), ("wildparrot",)),
    "SRC-016": ((203,), ()),
    "SRC-017": ((207, 230), ("thunderbolt", "ap thunderbolt")),
    "SRC-018": ((227,), ()),
    "SRC-019": ((92,), ("stun pistol",)),
    "SRC-020": ((72,), ()),
    "SRC-021": ((221,), ()),
    "SRC-024": ((203, 204, 205), ("pt: eraser", "pt: mirrorball", "eraser", "mirrorball")),
}


def register_entries(path: Path) -> dict[str, str]:
    text = path.read_text(encoding="utf-8")
    headings = re.findall(r"^### (SRC-\d{3}) — (.+)$", text, re.MULTILINE)
    entries = dict(headings)
    if len(entries) != len(headings) or not entries:
        raise ValueError("Missing or duplicate official clarification IDs")
    return entries


def _rows(value: Any, context: str) -> list[Document]:
    if not isinstance(value, list) or any(not isinstance(row, dict) for row in value):
        raise ValueError(f"Invalid Army source rows: {context}")
    return value


def _select(rows: Any, ids: set[int], context: str) -> list[Document]:
    return [row for row in _rows(rows, context)
            if type(row.get("id")) is int and row["id"] in ids]


def _owners(document: Document):
    def visit(row: Document, level: str, coordinates: list[Any], labels: list[Document]):
        if level in {"profile", "loadout", "unitOption"}:
            yield coordinates, labels, row
        for field, child in CHILDREN.get(level, {}).items():
            children = indexed(row.get(field, []))
            if children is None:
                raise ValueError(f"Ambiguous owner coordinates: {coordinates}/{field}")
            for identity, item in sorted(children.items()):
                label = {key: item[key] for key in ("name", "slug", "isc") if key in item}
                yield from visit(item, child, [*coordinates, field, identity], [*labels, label])

    yield from visit(document, "faction", [], [])


def qualifier_evidence(
    documents: dict[str, Document], entry: str, field: str, ids: tuple[int, ...], extra: int,
) -> Document:
    catalog = "equips" if field == "equip" else field
    metadata = _select(documents["metadata.json"].get(catalog, []), set(ids), catalog)
    if entry != "SRC-030" and {row["id"] for row in metadata} != set(ids):
        raise ValueError("Clarification catalog identity missing")
    owners = {}
    for member, document in sorted(documents.items()):
        identity = parse_source_name(member)
        if identity is None:
            continue
        filters = document.get("filters", {})
        for coordinates, labels, owner in _owners(document):
            refs = _select(owner.get(field, []), set(ids), field)
            # Keep exact qualified occurrences across all owners, including
            # other qualifiers. Preserve the specific comparator profiles too.
            qualified = [row for row in refs if row.get("extra")]
            unit_id = coordinates[1]
            explicit = (
                entry == "SRC-001" and identity[0] == 601 and unit_id == 498
                and coordinates[-2] == "options" and coordinates[-1] in {4, 9}
                or entry == "SRC-028" and identity[0] == 103 and unit_id in {1913, 1927}
            )
            if entry == "SRC-030":
                explicit = bool(refs)
            if not qualified and not explicit:
                continue
            selected = refs if explicit else qualified
            if entry == "SRC-028" and explicit:
                selected = _select(owner.get(field, []), {58, 83}, field)
            extras = set()
            for row in selected:
                values = row.get("extra") or []
                if not isinstance(values, list) or any(type(value) is not int for value in values):
                    raise ValueError(f"Ambiguous source qualifier: {member}/{coordinates}")
                extras.update(values)
            selected_ids = set(ids) | {row["id"] for row in selected}
            key = member + "/" + "/".join(map(str, coordinates))
            owners[key] = {
                "labels": labels, "references": selected,
                "attributes": {key: owner[key] for key in (
                    ("wip",) if entry == "SRC-029" else ("ph",) if entry == "SRC-033" else ()
                ) if key in owner},
                "localCatalog": _select(filters.get(field, []), selected_ids, field),
                "localExtras": _select(filters.get("extras", []), extras, "extras"),
            }
    return {
        "metadata": metadata, "targetExtra": extra,
        "owners": owners,
        "targetOccurrences": sum(
            extra in (row.get("extra") or []) for owner in owners.values()
            for row in owner["references"] if row["id"] in ids
        ),
    }


def weapon_evidence(
    documents: dict[str, Document], ids: tuple[int, ...], labels: tuple[str, ...],
) -> Document:
    metadata = _rows(documents["metadata.json"].get("weapons", []), "weapons")
    discovered = {
        row["id"] for row in metadata
        if str(row.get("name", "")).strip().casefold() in labels
    }
    identities = set(ids) | discovered
    if not identities or not identities <= {row["id"] for row in metadata}:
        raise ValueError("Clarification weapon identity missing")
    selected = _select(metadata, identities, "weapons")
    # Modes may share IDs: keep their typed payloads and multiplicity, without
    # guessing an ordinal correspondence after the source changes.
    local = {}
    for member, document in sorted(documents.items()):
        if parse_source_name(member) is None:
            continue
        rows = _select(document.get("filters", {}).get("weapons", []), identities, "weapons")
        if rows:
            local[member] = rows
    return {"sourceIds": sorted(identities), "metadata": selected, "local": local}


def fireteam_evidence(documents: dict[str, Document]) -> Document:
    """Compare unresolved exact chart coordinates and local FTO candidates."""
    armies = {member: doc for member, doc in documents.items() if parse_source_name(member)}
    global_slugs: dict[str, set[int]] = {}
    for doc in armies.values():
        for unit in _rows(doc.get("units"), "Units"):
            if isinstance(unit.get("slug"), str) and type(unit.get("id")) is int:
                global_slugs.setdefault(unit["slug"], set()).add(unit["id"])
    findings = {}
    for member, doc in sorted(armies.items()):
        units = indexed(doc.get("units"))
        if units is None:
            raise ValueError("Ambiguous Fireteam Unit coordinates")
        for team_id, team in enumerate(_rows(
            (doc.get("fireteamChart") or {}).get("teams", []), "Fireteam teams",
        ), 1):
            for member_id, row in enumerate(_rows(team.get("units", []), "Fireteam members"), 1):
                slug = row.get("slug")
                candidates = global_slugs.get(slug, set()) if slug else set()
                local = {identity for identity in candidates if identity in units
                         and units[identity].get("slug") == slug}
                marker = member_fto_marker(row.get("name"), row.get("comment"))
                options = []
                if len(local) == 1 and marker is not None:
                    unit = units[next(iter(local))]
                    for group in _rows(unit.get("profileGroups", []), "profile groups"):
                        for option in _rows(group.get("options", []), "loadouts"):
                            options.append({
                                "groupId": group["id"], "optionId": option["id"],
                                "name": option.get("name"),
                            })
                if len(local) == 1 and (marker is None or any(
                    fto_option_matches(row.get("name"), marker, option["name"])
                    for option in options
                )):
                    continue
                findings[f"{member}/{team_id}/{member_id}"] = {
                    "team": team.get("name"), "member": row, "global": sorted(candidates),
                    "local": sorted(local), "fto": marker, "options": options,
                }
    return {"unresolved": findings}


def reinforcement_evidence(documents: dict[str, Document]) -> Document:
    """Keep Army section links and Commlink owners separate from Annex authority."""
    metadata = documents["metadata.json"]
    # Commlink is a local Skill (260), absent from global metadata in the
    # reviewed snapshots. Require its exact local name, not a fuzzy alias.
    local = [
        row for member, document in documents.items() if parse_source_name(member)
        for row in _rows(document.get("filters", {}).get("skills", []), "Skills")
        if row.get("id") == 260 or str(row.get("name", "")).casefold() == "commlink"
    ]
    if not local or any(row.get("id") != 260 or row.get("name") != "Commlink" for row in local):
        raise ValueError("Missing or ambiguous Commlink local identity")
    evidence = qualifier_evidence(documents, "SRC-030", "skills", (260,), -1)
    if not evidence["owners"]:
        raise ValueError("No direct Commlink source occurrences")
    factions = _rows(metadata.get("factions"), "Factions")
    sections = {}
    for member, document in sorted(documents.items()):
        if not parse_source_name(member):
            continue
        if document.get("reinforcements"):
            sections[member] = document["reinforcements"]
    if not sections:
        raise ValueError("No Reinforcement Section source links")
    section_ids = {value for value in sections.values() if type(value) is int}
    evidence["sectionLinks"] = sections
    evidence["sectionMetadata"] = [
        row for row in factions if row.get("id") in section_ids
    ]
    evidence["sectionMembers"] = [
        member for member in sorted(documents) if (identity := parse_source_name(member))
        and identity[0] in section_ids
    ]
    return evidence


def evidence_for(documents: dict[str, Document], entry: str) -> Document:
    if entry in QUALIFIERS:
        return qualifier_evidence(documents, entry, *QUALIFIERS[entry])
    if entry == "SRC-009":
        return fireteam_evidence(documents)
    if entry == "SRC-030":
        return reinforcement_evidence(documents)
    return weapon_evidence(documents, *WEAPONS[entry])


def compare_clarifications(
    entries: dict[str, str], before: dict[str, Document], after: dict[str, Document],
) -> Document:
    findings = {}
    for entry, title in sorted(entries.items()):
        finding: Document = {"title": title}
        if entry in NON_ARMY:
            finding["disposition"] = "outside-army-scope"
        elif entry not in QUALIFIERS and entry not in WEAPONS and entry not in SPECIAL:
            finding.update(disposition="review", reason="No exact Army evidence adapter")
        else:
            try:
                old = evidence_for(before, entry)
                new = evidence_for(after, entry)
                finding.update(
                    disposition="unchanged-evidence" if same(old, new) else "review",
                    before=old, after=new,
                    changedFields=[key for key in sorted(old.keys() | new.keys())
                                   if key not in old or key not in new
                                   or not same(old[key], new[key])],
                )
                if entry in QUALIFIERS and not old["targetOccurrences"]:
                    finding.update(disposition="review", reason="Baseline qualifier not observed")
                elif entry in QUALIFIERS and not new["targetOccurrences"]:
                    finding.update(
                        disposition="review",
                        reason="Qualifier no longer observed; assess correction",
                    )
            except (ValueError, KeyError, TypeError) as exc:
                finding.update(disposition="review", reason=str(exc))
        findings[entry] = finding
    return {"findings": findings, "counts": dict(Counter(
        finding["disposition"] for finding in findings.values()
    ))}


def evidence_digest(finding: Document) -> str:
    """Bind a decision to the full typed before/after finding, not its counts."""
    return hashlib.sha256(json.dumps(
        finding, sort_keys=True, ensure_ascii=False, separators=(",", ":"),
    ).encode("utf-8")).hexdigest()


def reviewed_findings(
    result: Document, decisions: Document, before: Document, after: Document,
) -> list[Document]:
    """Recognize exact reviewed deltas without changing official question status."""
    if decisions.get("formatVersion") != 1 or not isinstance(decisions.get("reviews"), list):
        raise ValueError("Invalid Army clarification review inventory")
    seen = set()
    accepted = []
    for decision in decisions["reviews"]:
        if (
            not isinstance(decision, dict)
            or set(decision) != {"entry", "beforeSha256", "afterSha256", "findingSha256", "reason"}
            or not re.fullmatch(r"SRC-\d{3}", str(decision["entry"]))
            or any(not isinstance(decision[key], str)
                   or not re.fullmatch(r"[0-9a-f]{64}", decision[key])
                   for key in ("beforeSha256", "afterSha256", "findingSha256"))
            or not isinstance(decision["reason"], str) or not decision["reason"].strip()
        ):
            raise ValueError("Invalid Army clarification review decision")
        key = (decision["entry"], decision["beforeSha256"], decision["afterSha256"])
        if key in seen:
            raise ValueError("Duplicate Army clarification review decision")
        seen.add(key)
        if key[1:] != (before["archiveSha256"], after["archiveSha256"]):
            continue
        finding = result["findings"].get(key[0])
        if (finding is None or finding["disposition"] != "review"
                or evidence_digest(finding) != decision["findingSha256"]):
            raise ValueError(f"Stale Army clarification review decision: {key[0]}")
        accepted.append(decision)
    return accepted


def prepare_clarification_reconciliation(
    root: Path, run: Path, baseline: Document, sources: Document,
) -> Document:
    register = _pin(root / REGISTER)
    before, old = read_snapshot(
        _verify_pin(baseline["army"]), _verify_pin(baseline["armyManifest"]),
    )
    after, new = read_snapshot(
        _verify_pin(sources["army"]), _verify_pin(sources["armyManifest"]),
    )
    if before["source"]["language"] != after["source"]["language"]:
        raise ValueError("Clarification comparison languages differ")
    result = compare_clarifications(register_entries(root / REGISTER), old, new)
    decisions_path = root / DECISIONS
    decisions_pin = _pin(decisions_path) if decisions_path.is_file() else None
    accepted = reviewed_findings(
        result, _load(_verify_pin(decisions_pin)) if decisions_pin else {
            "formatVersion": 1, "reviews": [],
        }, before, after,
    )
    accepted_ids = {row["entry"] for row in accepted}
    _verify_pin(register)
    report = write_source_plan(run / "clarification-reconciliation.json", {
        "formatVersion": 1, "register": register, "before": before, "after": after,
        "decisions": decisions_pin, "accepted": accepted, **result,
    })
    return {
        "report": _pin(report), "counts": result["counts"],
        "accepted": sorted(accepted_ids),
        "requiresReview": [
            entry for entry, finding in result["findings"].items()
            if finding["disposition"] == "review" and entry not in accepted_ids
        ],
    }


def check_clarification_reconciliation(root: Path, run: Path, review: Document) -> None:
    reconciliation = review.get("clarificationReconciliation")
    if not reconciliation:
        return
    path = _verify_pin(reconciliation["report"])
    report = _load(path)
    decisions_path = root / DECISIONS
    decisions_pin = report.get("decisions")
    if decisions_pin is not None:
        if _verify_pin(decisions_pin) != decisions_path.resolve():
            raise ValueError("Clarification review decisions changed")
    elif decisions_path.exists():
        raise ValueError("Clarification review decisions changed")
    accepted = reviewed_findings(
        report, _load(_verify_pin(decisions_pin)) if decisions_pin else {
            "formatVersion": 1, "reviews": [],
        }, report["before"], report["after"],
    )
    accepted_ids = sorted(row["entry"] for row in accepted)
    if (path != (run / "clarification-reconciliation.json").resolve()
            or report["formatVersion"] != 1
            or _verify_pin(report["register"]) != (root / REGISTER).resolve()
            or report["before"]["archiveSha256"] != review["baseline"]["army"]["sha256"]
            or report["before"]["manifestSha256"] != review["baseline"]["armyManifest"]["sha256"]
            or report["after"]["archiveSha256"] != review["armySha256"]
            or report["after"]["manifestSha256"] !=
            _load(_verify_pin(review["sources"]))["armyManifest"]["sha256"]
            or report["counts"] != reconciliation["counts"]
            or report["accepted"] != accepted
            or reconciliation["accepted"] != accepted_ids
            or reconciliation["requiresReview"] != [
                entry for entry, finding in report["findings"].items()
                if finding["disposition"] == "review" and entry not in accepted_ids
            ]):
        raise ValueError("Clarification reconciliation lineage changed")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--before", type=Path, required=True)
    parser.add_argument("--before-manifest", type=Path, required=True)
    parser.add_argument("--after", type=Path, required=True)
    parser.add_argument("--after-manifest", type=Path, required=True)
    parser.add_argument("--run", required=True)
    parser.add_argument("--details", action="store_true")
    args = parser.parse_args()
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{0,127}", args.run):
        parser.error("Expected explicit reconciliation run ID")
    root = Path(__file__).resolve().parents[2]
    run = root / "local/work/clarification-reconciliation" / args.run
    result = prepare_clarification_reconciliation(
        root, run,
        {"army": _pin(args.before), "armyManifest": _pin(args.before_manifest)},
        {"army": _pin(args.after), "armyManifest": _pin(args.after_manifest)},
    )
    report = _load(_verify_pin(result["report"]))
    if args.details:
        for entry in sorted(set(result["requiresReview"]) | set(result["accepted"])):
            finding = report["findings"][entry]
            print(json.dumps({"entry": entry, "findingSha256": evidence_digest(finding),
                              "beforeSha256": report["before"]["archiveSha256"],
                              "afterSha256": report["after"]["archiveSha256"]}))
            for field in finding.get("changedFields", []):
                old, new = (finding[key][field] for key in ("before", "after"))
                if isinstance(old, dict) and isinstance(new, dict):
                    for key in sorted(old.keys() | new.keys()):
                        if key not in old or key not in new or not same(old[key], new[key]):
                            print(json.dumps({"coordinate": key, "before": old.get(key),
                                              "after": new.get(key)}, ensure_ascii=False))
                else:
                    print(json.dumps({"field": field, "before": old, "after": new}))
        return 0
    print(json.dumps({
        **result, "entries": {
            entry: {
                "disposition": finding["disposition"],
                "reason": finding.get("reason"),
                "beforeCount": finding.get("before", {}).get("targetOccurrences"),
                "afterCount": finding.get("after", {}).get("targetOccurrences"),
                "sourceIds": finding.get("before", {}).get("sourceIds"),
                "changedFields": finding.get("changedFields"),
                "beforeUnresolved": len(finding.get("before", {}).get("unresolved", {})),
                "afterUnresolved": len(finding.get("after", {}).get("unresolved", {})),
            }
            for entry, finding in report["findings"].items()
        },
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
