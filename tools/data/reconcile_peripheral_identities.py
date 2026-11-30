"""Compare reviewed Peripheral bindings against retained Army snapshots, read-only."""

from __future__ import annotations

import argparse
import json
import os
import re
import sqlite3
import tempfile
from collections import Counter
from contextlib import closing
from copy import deepcopy
from datetime import date
from pathlib import Path
from typing import Any

from infinity_army_data.merge import parse_source_name
from infinity_db.army_history_pilot import (
    indexed,
    peripheral_definitions,
    peripheral_signature,
    same,
)
from infinity_db.database.importer import export_database
from infinity_db.database.normalized_source import verified_normalized_document
from infinity_db.database.peripheral_relationships import PERIPHERAL_APPLICATION_TABLES
from infinity_db.peripheral_identities import (
    DEFAULT_PERIPHERAL_IDENTITY_CURATED,
    PERIPHERAL_IDENTITY_SHA256_METADATA_KEY,
    PeripheralIdentityCurated,
    load_peripheral_identity_curated,
    parse_peripheral_identity_curated,
    peripheral_identity_source_for_snapshot,
)
from infinity_db.peripheral_identity_coverage import _normalized_review_name
from tools.data.compare_army_snapshots import read_snapshot
from tools.data.prepare_update_sources import _army_pair, _load, _pin, _verify_pin
from tools.data.reconcile_loadout_capabilities import EvidenceError, _row
from tools.symbols.export_symbol_source_plan import write_source_plan

Document = dict[str, Any]
PERIPHERALS = Path("data/curated/peripherals/army-identities.json")


def _indexed(rows: Any, label: str) -> dict[int, Document]:
    result = indexed(rows)
    if result is None:
        raise EvidenceError(f"Ambiguous {label}")
    return result


class SourceInventory:
    """Index exact Army-local definitions and source Unit occurrences."""

    def __init__(self, documents: dict[str, Document]) -> None:
        self.armies: dict[int, tuple[str, Document]] = {}
        self.units: dict[int, dict[int, Document]] = {}
        self.definitions: dict[tuple[int, int], Document] = {}
        self.metadata = documents["metadata.json"]
        self.signatures: dict[int, dict[int, str]] = {}
        for member, document in documents.items():
            identity = parse_source_name(member)
            if identity is None:
                continue
            army_id = identity[0]
            if army_id in self.armies:
                raise EvidenceError(f"Duplicate Army member: {army_id}")
            self.armies[army_id] = member, document
            self.signatures[army_id] = peripheral_definitions(document)
            self.units[army_id] = _indexed(document.get("units"), f"Army {army_id} Units")
            filters = document.get("filters", {})
            for key, row in _indexed(
                filters.get("peripheral", []), f"Army {army_id} Peripheral definitions",
            ).items():
                self.definitions[army_id, key] = row

    def unit(self, army: int, unit: int) -> Document:
        if unit not in self.units.get(army, {}):
            raise EvidenceError(f"Missing Unit {army}:{unit}")
        return self.units[army][unit]

    def unit_occurrences(self, unit: int) -> Document:
        return {
            str(army): {"member": self.armies[army][0], "unit": units[unit]}
            for army, units in sorted(self.units.items()) if unit in units
        }

    def skill_context(self, army: int, groups: list[Document]) -> Document:
        skills: set[int] = set()
        extras: set[int] = set()
        for group in groups:
            for kind in ("profiles", "options"):
                for row in _indexed(group.get(kind, []), kind).values():
                    references = row.get("skills", [])
                    if not isinstance(references, list):
                        raise EvidenceError("Invalid Skill occurrence array")
                    for ref in references:
                        if not isinstance(ref, dict) or type(ref.get("id")) is not int:
                            raise EvidenceError("Ambiguous Skill occurrence")
                        skills.add(ref["id"])
                        values = ref.get("extra") or []
                        if not isinstance(values, list) or any(
                            type(value) is not int for value in values
                        ):
                            raise EvidenceError("Ambiguous Skill extra")
                        extras.update(values)
        filters = self.armies[army][1].get("filters", {})
        return {
            "metadataSkills": {
                key: row for key, row in _indexed(
                    self.metadata.get("skills", []), "metadata Skills",
                ).items() if key in skills
            },
            "localSkills": {
                key: row for key, row in _indexed(
                    filters.get("skills", []), "local Skills",
                ).items() if key in skills
            },
            "localExtras": {
                key: row for key, row in _indexed(
                    filters.get("extras", []), "local Extras",
                ).items() if key in extras
            },
        }

    def equivalent_definition(self, old: SourceInventory, army: int, identity: int) -> int:
        signature = old.signatures.get(army, {}).get(identity)
        if signature is None:
            raise EvidenceError("Baseline Peripheral definition is missing or ambiguous")
        matches = [
            key for key, value in self.signatures.get(army, {}).items() if value == signature
        ]
        if len(matches) != 1:
            raise EvidenceError("No unique equivalent incoming Peripheral definition")
        return matches[0]

    def group_projection(self, army: int, group: Document) -> Document:
        projected = deepcopy(group)
        for kind in ("profiles", "options"):
            for row in _indexed(projected.get(kind, []), kind).values():
                if "peripheral" in row:
                    signature = peripheral_signature(row["peripheral"], self.signatures[army])
                    if signature is None:
                        raise EvidenceError("Ambiguous attached Peripheral evidence")
                    row["peripheral"] = signature
        return projected

    def embedded(self, record: Document, *, identity: int | None = None) -> Document:
        army = record["armyId"]
        identity = record["peripheralId"] if identity is None else identity
        if type(identity) is not int:
            raise EvidenceError("Invalid Peripheral source identity")
        definition = self.definitions.get((army, identity))
        if definition is None:
            raise EvidenceError("Missing Army-local definition")
        if definition.get("name") != record["sourceName"]:
            raise EvidenceError("Army-local definition name changed")
        name = _normalized_review_name(record["sourceName"])
        matching = []
        attached = []
        for unit_id, unit in sorted(self.units[army].items()):
            for group_id, group in sorted(_indexed(
                unit.get("profileGroups", []), "profile groups",
            ).items()):
                rows = [
                    row for kind in ("profiles", "options")
                    for row in _indexed(group.get(kind, []), kind).values()
                ]
                matches = any(
                    _normalized_review_name(str(row.get("name") or "")) == name
                    for row in rows
                )
                attachment = any(
                    ref.get("id") == identity
                    for row in rows for ref in row.get("peripheral", [])
                    if isinstance(ref, dict)
                )
                if matches or attachment:
                    evidence = {
                        "unitId": unit_id, "unitName": unit.get("name"),
                        "groupId": group_id, "group": self.group_projection(army, group),
                        "skillContext": self.skill_context(army, [group]),
                    }
                    if matches:
                        matching.append(evidence)
                    if attachment:
                        attached.append(evidence)
        if not matching:
            raise EvidenceError("No matching profile/loadout group evidence")
        if not attached:
            raise EvidenceError("No exact attached Peripheral occurrence evidence")
        return {"member": self.armies[army][0],
                "definition": {key: value for key, value in definition.items() if key != "id"},
                "matchingGroups": matching, "attachedGroups": attached}

    def standalone(self, record: Document) -> Document:
        occurrences = self.unit_occurrences(record["unitId"])
        if not occurrences:
            raise EvidenceError("Missing Unit-backed Peripheral")
        for army, occurrence in occurrences.items():
            unit = occurrence["unit"]
            if unit.get("name") != record["sourceName"]:
                raise EvidenceError("Unit-backed Peripheral name changed")
            occurrence["skillContext"] = self.skill_context(
                int(army), list(_indexed(unit.get("profileGroups", []), "profile groups").values()),
            )
        return occurrences

    def controller(self, record: Document, unit_mappings: list[Document]) -> Document:
        army = record["armyId"]
        unit = self.unit(army, record["unitId"])
        group = _row(unit.get("profileGroups"), record["groupId"], "Controller group")
        kind = "profiles" if record["controllerKind"] == "profile" else "options"
        parent = _row(group.get(kind), record["parentId"], "Controller occurrence")
        if parent.get("name") != record["sourceName"]:
            raise EvidenceError("Controller occurrence name changed")
        targets = {
            str(mapping["unitId"]): self.standalone(mapping)
            for mapping in unit_mappings if mapping["typeId"] == record["typeId"]
            and mapping["unitId"] in self.units[army]
        }
        return {"member": self.armies[army][0], "unit": unit,
                "skillContext": self.skill_context(army, [group]), "targetEvidence": targets}


def compare_bindings(
    document: Document, source_id: str, old: SourceInventory, new: SourceInventory,
) -> Document:
    findings = []
    matched: set[tuple[int, int]] = set()
    unit_mappings = [row for row in document["unitMappings"] if row["sourceId"] == source_id]
    for section in ("mappings", "unitMappings", "controllerAccess"):
        for record in document[section]:
            if record["sourceId"] != source_id:
                continue
            finding: Document = {"section": section, "record": record}
            try:
                if section == "mappings":
                    army, identity = record["armyId"], record["peripheralId"]
                    before = old.embedded(record)
                    incoming_id = new.equivalent_definition(old, army, identity)
                    after = new.embedded(record, identity=incoming_id)
                    finding["incomingPeripheralId"] = incoming_id
                    finding["beforeDefinition"] = old.definitions[army, identity]
                    finding["afterDefinition"] = new.definitions[army, incoming_id]
                    matched.add((army, incoming_id))
                elif section == "unitMappings":
                    before, after = old.standalone(record), new.standalone(record)
                else:
                    before = old.controller(record, unit_mappings)
                    after = new.controller(record, unit_mappings)
                changed = [
                    key for key in sorted(before.keys() | after.keys())
                    if key not in before or key not in after or not same(before[key], after[key])
                ]
                finding.update({
                    "disposition": "review" if changed else (
                        "equivalent-rekey" if section == "mappings"
                        and finding["incomingPeripheralId"] != record["peripheralId"]
                        else "equivalent-evidence"
                    ),
                    "changedEvidence": changed,
                })
                if changed:
                    finding.update({"before": before, "after": after})
            except EvidenceError as exc:
                finding.update({"disposition": "review", "reason": str(exc)})
            findings.append(finding)
    new_definitions = [
        {"armyId": army, "peripheralId": identity, "definition": new.definitions[army, identity]}
        for army, identity in sorted(new.definitions.keys() - matched)
    ]
    counts = {
        section: dict(Counter(row["disposition"] for row in findings if row["section"] == section))
        for section in ("mappings", "unitMappings", "controllerAccess")
    }
    return {"findings": findings, "counts": counts, "unmappedDefinitions": new_definitions}


def changed_paths(before: Any, after: Any, path: str = "") -> list[str]:
    """Summarize precise changed fields without treating list positions as identities."""
    if same(before, after):
        return []
    if isinstance(before, dict) and isinstance(after, dict):
        return [
            change for key in sorted(before.keys() | after.keys(), key=str)
            for change in (
                [f"{path}/{key}"] if key not in before or key not in after
                else changed_paths(before[key], after[key], f"{path}/{key}")
            )
        ]
    if isinstance(before, list) and isinstance(after, list) and len(before) == len(after):
        return [
            change for index, (left, right) in enumerate(zip(before, after, strict=True))
            for change in changed_paths(left, right, f"{path}/{index}")
        ]
    return [path or "/"]


def identity_projection(evidence: Document) -> Document:
    """Narrow generic embedded identity evidence, not gameplay equivalence.

    Preserve exact groups, references, labels, selectors and Peripheral (243)
    occurrences and definitions. Only points, PH, Orders and non-Peripheral
    Skill occurrences/catalog rows are outside this specific identity decision.
    """
    result = deepcopy(evidence)
    for collection in ("matchingGroups", "attachedGroups"):
        for item in result[collection]:
            context = item["skillContext"]
            extra_ids = set()
            for kind in ("profiles", "options"):
                for row in item["group"].get(kind, []):
                    for field in ("points", "ph", "orders"):
                        row.pop(field, None)
                    if "skills" in row:
                        row["skills"] = [skill for skill in row["skills"] if skill["id"] == 243]
                        for skill in row["skills"]:
                            extra_ids.update(skill.get("extra") or [])
            for field in ("metadataSkills", "localSkills"):
                context[field] = {
                    key: value for key, value in context[field].items() if str(key) == "243"
                }
            context["localExtras"] = {
                key: value for key, value in context["localExtras"].items()
                if int(key) in extra_ids
            }
    return result


def generic_identity_review(finding: Document, entities: dict[str, Document]) -> bool:
    """Only permit the original exact-name/Peripheral-type evidence contract."""
    record = finding["record"]
    if (
        finding["section"] != "mappings" or "before" not in finding
        or "incomingPeripheralId" not in finding or "profileId" in record
    ):
        return False
    old, new = (identity_projection(finding[key]) for key in ("before", "after"))
    if not same(old, new):
        return False
    # Independently verify that the same-name profile still carries the curated
    # subtype, resolved through the actual source Skill and extra definitions.
    expected = entities[record["entityId"]].get("typeId", "").rsplit(":", 1)[-1]
    if expected not in {"synchronized", "ancillary"}:
        return False
    original_reason = (
        "Exact-name source definition reviewed against matched Army profile evidence "
        f"encoding Peripheral ({expected.capitalize()}) via source skill 243."
    )
    if not record["review"]["reason"].endswith(original_reason):
        return False
    name = _normalized_review_name(record["sourceName"])
    confirmed = False
    for item in new["matchingGroups"]:
        context = item["skillContext"]
        skill = next(iter(context["metadataSkills"].values()), {})
        local_skill = next(iter(context["localSkills"].values()), {})
        if skill.get("name") != "Peripheral" or local_skill.get("name") != "Peripheral":
            return False
        extras = {int(key): value for key, value in context["localExtras"].items()}
        group = item["group"]
        profiles = group.get("profiles", [])
        options = group.get("options", [])
        if not any(_normalized_review_name(str(row.get("name") or "")) == name
                   for row in [*profiles, *options]):
            return False
        # An exact loadout label can identify the embedded group even when
        # the sole profile carries a longer presentation name.
        if len(profiles) != 1:
            return False
        types = [
            str(extras.get(key, {}).get("name", "")).casefold()
            for ref in profiles[0].get("skills", []) if ref["id"] == 243
            for key in ref.get("extra", [])
        ]
        if types != [expected]:
            return False
        confirmed = True
    return confirmed


def prepare_candidate(
    curated: Document, report: Document, report_sha: str, reviewed_on: str,
) -> tuple[Document, Document]:
    """Append source-specific mappings, leaving every historical row unchanged."""
    date.fromisoformat(reviewed_on)
    incoming = report["after"]
    source_id = "army-json-" + Path(incoming["archiveName"]).stem.removeprefix("JSON ")
    if any(source["id"] == source_id or source["sha256"] == incoming["archiveSha256"]
           for source in curated["sources"]):
        raise ValueError("Incoming source already has reviewed Peripheral bindings")
    entities = {item["id"]: item for item in curated["entities"]}
    if report["unmappedDefinitions"]:
        raise ValueError("Incoming Peripheral definitions remain unmatched")
    result = deepcopy(curated)
    decisions: Document = {}
    for finding in report["findings"]:
        record = finding["record"]
        disposition = finding["disposition"]
        if disposition == "review":
            if not generic_identity_review(finding, entities):
                raise ValueError(f"Unresolved Peripheral evidence: {record['id']}")
            disposition = "reviewed-identity-equivalence"
        elif disposition not in {"equivalent-evidence", "equivalent-rekey"}:
            raise ValueError(f"Unexpected disposition: {disposition}")
        renewed = deepcopy(record)
        prior = next(row for row in curated["sources"] if row["id"] == record["sourceId"])
        renewed["id"] = (
            record["id"].removesuffix("-" + prior["sha256"][:12])
            + "-" + incoming["archiveSha256"][:12]
        )
        renewed["sourceId"] = source_id
        if finding["section"] == "mappings":
            renewed["peripheralId"] = finding["incomingPeripheralId"]
        renewed["review"] = {
            "status": "reviewed", "reviewedOn": reviewed_on,
            "reason": (
                f"{disposition}: {record['id']}; source delta report SHA-256 {report_sha}. "
                "Retain the original canonical identity and reviewed relationship. "
                + ("Exact identity evidence and Peripheral subtype unchanged; "
                   "unrelated gameplay fields changed. "
                   if disposition == "reviewed-identity-equivalence" else "")
                + record["review"]["reason"].rsplit(
                    "Retain the original canonical identity and reviewed relationship. ", 1,
                )[-1].removeprefix(
                    "Exact identity evidence and Peripheral subtype unchanged; "
                    "unrelated gameplay fields changed. "
                )
            ),
        }
        result[finding["section"]].append(renewed)
        decisions[record["id"]] = disposition
    result["sources"].append({
        "id": source_id, "kind": "army-snapshot", "artifact": incoming["archiveName"],
        "sha256": incoming["archiveSha256"], "acquiredAt": incoming["acquiredAt"],
        "authority": "primary",
    })
    parse_peripheral_identity_curated(result)
    return result, decisions


def _mechanism_inventory(source: SourceInventory) -> Document:
    """Catch newly introduced or removed Peripheral/Cyberplug source occurrences.

    The existing mapping evidence alone cannot discover a new Controller or
    standalone Peripheral that was not in the old curated inventory.
    """
    skills = _indexed(source.metadata.get("skills", []), "metadata Skills")
    relevant = {
        key for key, row in skills.items()
        if str(row.get("name", "")).strip().casefold() in {"peripheral", "cyberplug"}
    }
    inventory: Document = {}
    for army, units in sorted(source.units.items()):
        filters = source.armies[army][1].get("filters", {})
        extras = _indexed(filters.get("extras", []), "local Extras")
        local_skills = _indexed(filters.get("skills", []), "local Skills")
        army_relevant = relevant | {
            key for key, row in local_skills.items()
            if str(row.get("name", "")).strip().casefold() in {"peripheral", "cyberplug"}
        }
        for unit_id, unit in sorted(units.items()):
            groups = _indexed(unit.get("profileGroups", []), "profile groups")
            for group_id, group in sorted(groups.items()):
                for kind in ("profiles", "options"):
                    for parent_id, row in sorted(_indexed(group.get(kind, []), kind).items()):
                        refs = row.get("skills", [])
                        if not isinstance(refs, list):
                            raise EvidenceError("Ambiguous Skill array in mechanism inventory")
                        selected = [
                            ref for ref in refs if isinstance(ref, dict)
                            and ref.get("id") in army_relevant
                        ]
                        if selected:
                            context = []
                            for ref in selected:
                                skill_id = ref["id"]
                                context.append({
                                    "occurrence": ref,
                                    "metadata": skills.get(skill_id),
                                    "local": local_skills.get(skill_id),
                                    "extras": [extras.get(key) for key in ref.get("extra") or []],
                                })
                            key = f"{army}:{unit_id}:{group_id}:{kind}:{parent_id}"
                            inventory[key] = {"name": row.get("name"), "skills": context}
    return inventory


def _source_pair(
    root: Path, curated: Document, baseline: Document,
) -> tuple[Document, Document]:
    matching = [row for row in curated["sources"]
                if row["sha256"] == baseline["army"]["sha256"]]
    if len(matching) == 1:
        return baseline["army"], baseline["armyManifest"]
    # Initial recovery: the current runtime has no binding. Use the sole
    # reviewed source, never guess between multiple historical endpoints.
    if len(curated["sources"]) != 1:
        raise EvidenceError("Current Army lacks an unambiguous reviewed Peripheral baseline")
    source = curated["sources"][0]
    archive, manifest = _army_pair(root / "local/data", Path(source["artifact"]).stem)
    pin = _pin(archive)
    if pin["sha256"] != source["sha256"]:
        raise EvidenceError("Retained Peripheral baseline archive differs from reviewed source")
    return pin, _pin(manifest)


def prepare_peripheral_reconciliation(
    root: Path, run: Path, baseline: Document, sources: Document,
) -> Document:
    """Prepare a pinned candidate even for a same-Army coverage repair."""
    target = root / PERIPHERALS
    pin = _pin(target)
    curated = load_peripheral_identity_curated(target)
    document = curated.document
    army_sha = sources["army"]["sha256"]
    if peripheral_identity_source_for_snapshot(curated, army_sha) is not None:
        return {}
    report_path = run / "peripheral-reconciliation.json"
    # Persist the review date on first preparation so interrupted runs are
    # deterministic across midnight, including the candidate review text.
    reviewed_on = (_load(report_path)["reviewedOn"] if report_path.exists()
                   else date.today().isoformat())
    try:
        prior_army, prior_manifest = _source_pair(root, document, baseline)
    except (EvidenceError, OSError, ValueError) as exc:
        return {"candidate": None, "blocker": str(exc), "maintained": pin}
    before, old = read_snapshot(_verify_pin(prior_army), _verify_pin(prior_manifest))
    after, new = read_snapshot(
        _verify_pin(sources["army"]), _verify_pin(sources["armyManifest"]),
    )
    source_id = peripheral_identity_source_for_snapshot(curated, before["archiveSha256"])
    if source_id is None or before["source"]["language"] != after["source"]["language"]:
        raise ValueError("Peripheral baseline source or language differs")
    old_inventory, new_inventory = SourceInventory(old), SourceInventory(new)
    result = compare_bindings(document, source_id, old_inventory, new_inventory)
    old_mechanisms = _mechanism_inventory(old_inventory)
    new_mechanisms = _mechanism_inventory(new_inventory)
    mechanism_changes = [
        {"coordinate": key, "before": old_mechanisms.get(key),
         "after": new_mechanisms.get(key)}
        for key in sorted(old_mechanisms.keys() | new_mechanisms.keys())
        if key not in old_mechanisms or key not in new_mechanisms
        or not same(old_mechanisms[key], new_mechanisms[key])
    ]
    original = write_source_plan(run / "peripheral-original.json", document)
    report = {
        "formatVersion": 1, "curated": pin, "original": _pin(original),
        "baselineArmy": baseline["army"], "priorArmy": prior_army,
        "priorManifest": prior_manifest, "before": before, "after": after,
        "reviewedOn": reviewed_on, "mechanismChanges": mechanism_changes, **result,
    }
    report_pin = _pin(write_source_plan(report_path, report))
    candidate = None
    decisions = {}
    blocker = None
    try:
        if mechanism_changes:
            raise EvidenceError("Peripheral/Cyberplug occurrence inventory changed")
        renewed, decisions = prepare_candidate(document, report, report_pin["sha256"], reviewed_on)
        candidate = _pin(write_source_plan(run / "peripheral-candidate.json", renewed))
    except ValueError as exc:
        blocker = str(exc)
    _verify_pin(pin)
    return {
        "report": report_pin, "candidate": candidate,
        "counts": result["counts"], "decisions": dict(Counter(decisions.values())),
        "blocker": blocker,
    }


def check_peripheral_reconciliation(
    root: Path, run: Path, review: Document, *, applying: bool = False,
    installed: bool = False,
) -> Document | None:
    reconciliation = review.get("peripheralReconciliation")
    if not reconciliation:
        return None
    target = root / PERIPHERALS
    current = _pin(target)
    if "report" not in reconciliation:
        if current != reconciliation["maintained"] or installed:
            raise ValueError("Maintained Peripheral input changed")
        return None
    report_path = _verify_pin(reconciliation["report"])
    report = _load(report_path)
    original = _verify_pin(report["original"])
    _verify_pin(report["priorArmy"])
    _verify_pin(report["priorManifest"])
    sources = _load(_verify_pin(review["sources"]))
    if (report_path != (run / "peripheral-reconciliation.json").resolve()
            or original != (run / "peripheral-original.json").resolve()
            or report["formatVersion"] != 1
            or report["curated"]["path"] != str(target.resolve())
            or report["baselineArmy"] != review["baseline"]["army"]
            or report["before"]["archiveSha256"] != report["priorArmy"]["sha256"]
            or report["before"]["manifestSha256"] != report["priorManifest"]["sha256"]
            or report["after"]["archiveSha256"] != review["armySha256"]
            or report["after"]["manifestSha256"] != sources["armyManifest"]["sha256"]
            or report["counts"] != reconciliation["counts"]):
        raise ValueError("Peripheral reconciliation lineage changed")
    candidate = reconciliation["candidate"]
    if candidate is not None:
        path = _verify_pin(candidate)
        renewed, decisions = prepare_candidate(
            _load(original), report, reconciliation["report"]["sha256"], report["reviewedOn"],
        )
        if (path != (run / "peripheral-candidate.json").resolve()
                or report["mechanismChanges"] or reconciliation["blocker"]
                or not same(_load(path), renewed)
                or dict(Counter(decisions.values())) != reconciliation["decisions"]):
            raise ValueError("Peripheral candidate differs from reviewed findings")
        if applying and current["sha256"] == candidate["sha256"]:
            return candidate
    if installed or current != report["curated"]:
        raise ValueError("Maintained Peripheral input changed")
    if not same(load_peripheral_identity_curated(target).document, _load(original)):
        raise ValueError("Original Peripheral input differs from maintained evidence")
    return candidate


def apply_peripheral_reconciliation(root: Path, run: Path, review: Document) -> None:
    if not review.get("peripheralReconciliation"):
        return
    candidate = check_peripheral_reconciliation(root, run, review, applying=True)
    if candidate is None:
        raise ValueError("Peripheral reconciliation still requires review")
    target = root / PERIPHERALS
    if _pin(target)["sha256"] == candidate["sha256"]:
        return
    payload = _verify_pin(candidate).read_bytes()
    with tempfile.NamedTemporaryFile(dir=target.parent, delete=False) as handle:
        pending = Path(handle.name)
    try:
        pending.write_bytes(payload)
        if _pin(pending)["sha256"] != candidate["sha256"]:
            raise ValueError("Peripheral candidate changed during transfer")
        check_peripheral_reconciliation(root, run, review, applying=True)
        os.replace(pending, target)
    finally:
        pending.unlink(missing_ok=True)
    check_peripheral_reconciliation(root, run, review, applying=True, installed=True)


def verify_peripheral_materialization(root: Path, database: Path, review: Document) -> None:
    """Require exact curated metadata and full reviewed row coverage after build."""
    if not review.get("peripheralReconciliation"):
        return
    _verify_materialization(
        load_peripheral_identity_curated(root / PERIPHERALS), database, review["armySha256"],
    )


def _verify_materialization(
    curated: PeripheralIdentityCurated, database: Path, army_sha: str,
) -> Document:
    source_id = peripheral_identity_source_for_snapshot(curated, army_sha)
    if source_id is None:
        raise ValueError("Installed Peripheral source does not match reviewed Army")
    coverage = runtime_coverage(database)
    if coverage["snapshotArchiveSha256"] != army_sha:
        raise ValueError("Peripheral runtime Army differs from reviewed source")
    with closing(sqlite3.connect(database.resolve().as_uri() + "?mode=ro", uri=True)) as db:
        row = db.execute(
            "SELECT value FROM __infinity_metadata WHERE key = ?",
            (PERIPHERAL_IDENTITY_SHA256_METADATA_KEY,),
        ).fetchone()
        if row is None or json.loads(row[0]) != curated.content_sha256:
            raise ValueError("Runtime Peripheral metadata differs from reviewed curation")
    document = curated.document
    mappings = [row for row in document["mappings"] if row["sourceId"] == source_id]
    units = [row for row in document["unitMappings"] if row["sourceId"] == source_id]
    access = [row for row in document["controllerAccess"] if row["sourceId"] == source_id]
    expected = {
        "application_peripheral_entities": len({row["entityId"] for row in mappings}),
        "application_peripheral_profiles": len({row["profileId"] for row in mappings
                                                 if "profileId" in row}),
        "application_peripheral_sources": len(mappings),
        "application_peripheral_source_labels": len(mappings),
        "application_peripheral_unit_sources": len(units),
        "application_peripheral_controller_access": len(access),
        "application_peripheral_controller_targets": sum(
            len(row["targetLogicalUnitIds"]) for row in access
        ),
    }
    if coverage["counts"] != expected:
        raise ValueError("Incomplete reviewed Peripheral runtime materialization")
    return coverage


def validate_candidate(
    candidate: Path, normalized: Path, base: Path, output: Path, expected_snapshot: str,
) -> Document:
    """Exercise the actual exporter without changing the maintained runtime set."""
    if output.exists():
        raise ValueError("Select a fresh candidate validation run")
    source, _, _, _ = verified_normalized_document(base, normalized)
    if source["_meta"]["snapshotArchiveSha256"] != expected_snapshot:
        raise ValueError("Candidate validation source differs from incoming snapshot")
    curated = load_peripheral_identity_curated(candidate)
    export_database(source, output, peripheral_identities=curated)
    return _verify_materialization(curated, output, expected_snapshot)


def runtime_coverage(database: Path) -> Document:
    pin = _pin(database)
    with closing(sqlite3.connect(database.resolve().as_uri() + "?mode=ro", uri=True)) as db:
        row = db.execute(
            "SELECT value FROM __infinity_metadata WHERE key = '_meta'",
        ).fetchone()
        if row is None:
            raise ValueError("Missing runtime snapshot provenance")
        snapshot = json.loads(row[0])["snapshotArchiveSha256"]
        counts = {
            table: db.execute(f"SELECT count(*) FROM {table}").fetchone()[0]
            for table in (*PERIPHERAL_APPLICATION_TABLES, "application_peripheral_source_labels")
        }
    _verify_pin(pin)
    return {"database": pin, "snapshotArchiveSha256": snapshot, "counts": counts}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--before", type=Path, required=True)
    parser.add_argument("--before-manifest", type=Path, required=True)
    parser.add_argument("--after", type=Path, required=True)
    parser.add_argument("--after-manifest", type=Path, required=True)
    parser.add_argument("--database", type=Path)
    parser.add_argument("--review-details", action="store_true")
    parser.add_argument("--prepare-candidate", action="store_true")
    parser.add_argument("--reviewed-on")
    parser.add_argument("--approve-review-sha256")
    parser.add_argument("--normalized", type=Path)
    parser.add_argument("--base-database", type=Path)
    parser.add_argument("--run", required=True)
    args = parser.parse_args()
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{0,127}", args.run):
        parser.error("Expected explicit reconciliation run ID")
    root = Path(__file__).resolve().parents[2]
    curated_pin = _pin(DEFAULT_PERIPHERAL_IDENTITY_CURATED)
    curated = load_peripheral_identity_curated()
    before, old = read_snapshot(args.before, args.before_manifest)
    after, new = read_snapshot(args.after, args.after_manifest)
    source_id = peripheral_identity_source_for_snapshot(curated, before["archiveSha256"])
    if source_id is None or before["source"]["language"] != after["source"]["language"]:
        raise ValueError("Baseline must match a reviewed Peripheral source and language")
    result = compare_bindings(
        curated.document, source_id, SourceInventory(old), SourceInventory(new),
    )
    runtime = runtime_coverage(args.database) if args.database else None
    _verify_pin(curated_pin)
    path = write_source_plan(
        root / "local/work/peripheral-reconciliation" / args.run / "report.json",
        {"formatVersion": 1, "curated": curated_pin, "before": before, "after": after,
         "runtime": runtime, **result},
    )
    candidate_result = {}
    if args.prepare_candidate:
        if not args.reviewed_on:
            parser.error("--prepare-candidate requires --reviewed-on")
        report_pin = _pin(path)
        if args.approve_review_sha256 != report_pin["sha256"]:
            raise ValueError("Candidate preparation requires the exact reviewed report SHA-256")
        report = json.loads(path.read_text(encoding="utf-8"))
        document, decisions = prepare_candidate(
            curated.document, report, report_pin["sha256"], args.reviewed_on,
        )
        candidate = write_source_plan(path.parent / "candidate.json", document)
        candidate_result = {
            "candidate": _pin(candidate), "decisions": dict(Counter(decisions.values())),
        }
        if args.normalized and args.base_database:
            coverage = validate_candidate(
                candidate, args.normalized, args.base_database,
                path.parent / "candidate-army.db", after["archiveSha256"],
            )
            candidate_result["validation"] = coverage
            write_source_plan(path.parent / "candidate-validation.json", {
                "candidate": _pin(candidate), "report": report_pin, "coverage": coverage,
            })
    print(json.dumps({
        **candidate_result,
        "report": _pin(path), "counts": result["counts"],
        "unmappedDefinitionCount": len(result["unmappedDefinitions"]), "runtime": runtime,
        "reviewReasons": dict(Counter(
            row.get("reason", ", ".join(row.get("changedEvidence", [])))
            for row in result["findings"] if row["disposition"] == "review"
        )),
        "changedFields": dict(Counter(
            field.rsplit("/", 1)[-1]
            for row in result["findings"] if "before" in row
            for field in changed_paths(row["before"], row["after"])
        )),
        **({"reviewDetails": [
            {
                "id": row["record"]["id"], "name": row["record"]["sourceName"],
                "deltaPaths": changed_paths(row["before"], row["after"]),
                "identityDelta": changed_paths(
                    identity_projection(row["before"]), identity_projection(row["after"]),
                ),
                "matching": [
                    {"profiles": [
                        {"name": profile.get("name"), "skills": profile.get("skills")}
                        for profile in item["group"].get("profiles", [])
                    ], "skillContext": item["skillContext"]}
                    for item in identity_projection(row["after"])["matchingGroups"]
                ],
            } for row in result["findings"] if row["disposition"] == "review" and "before" in row
        ]} if args.review_details else {}),
        "reviewMappings": [
            row["record"]["id"] for row in result["findings"]
            if row["disposition"] == "review"
        ],
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
