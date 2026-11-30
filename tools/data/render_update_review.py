"""Compact read-only index of the evidence for one verified prepared update."""

from __future__ import annotations

from collections import Counter
from pathlib import Path
from typing import Any

from tools.data.prepare_update_sources import _load, _verify_pin
from tools.symbols.build_symbol_artwork_review import (
    COMPARISON_FORMAT,
    _comparison_inventory,
    build_report,
)
from tools.symbols.export_symbol_source_plan import write_source_plan

MAPPINGS = (
    "sourceArchivePathToPublishedPath", "canonicalArchivePathToPublishedPath",
    "factionIdToPublishedPath", "unitSlugToPublishedPath",
    "unitProfileLogoToPublishedPath", "profileIdentityToPublishedPath",
    "staticKeyToPublishedPath",
)
RECONCILIATIONS = (
    "loadoutReconciliation", "peripheralReconciliation",
    "clarificationReconciliation", "anomalyReconciliation",
)


def _mapping_delta(before: dict, after: dict) -> list[dict]:
    return [
        {"mapping": mapping, "key": key, "before": old.get(key), "after": new.get(key)}
        for mapping in MAPPINGS
        for old, new in [(before[mapping], after[mapping])]
        for key in sorted(old.keys() | new.keys())
        if old.get(key) != new.get(key)
    ]


def _unavailable(before: dict, after: dict) -> dict:
    def indexed(manifest):
        result = {}
        for row in manifest["unavailableSourceAssets"]:
            key = (row["url"], row["archivePath"])
            if key in result:
                raise ValueError("Duplicate unavailable symbol identity")
            result[key] = row
        return result

    old, new = indexed(before), indexed(after)
    return {
        "newOrChanged": [new[k] for k in sorted(new) if old.get(k) != new[k]],
        "resolvedOrRemoved": [old[k] for k in sorted(old.keys() - new.keys())],
        "unchanged": [new[k] for k in sorted(new) if old.get(k) == new[k]],
    }


def _army_index(diff: dict) -> dict:
    """Preserve source coordinates; representation-only changes stay in raw diff."""
    sections = []
    counts: Counter[str] = Counter()
    representation = 0

    def append(member, changes):
        nonlocal representation
        material = []
        for index, change in enumerate(changes):
            if change.get("classification") == "representation":
                representation += 1
                continue
            classification = change.get("classification", "review")
            counts[classification] += 1
            material.append({
                "index": index, "path": change["path"], "category": change["category"],
                "classification": classification,
            })
        if material:
            sections.append({"member": member, "changes": material})

    append("metadata.json", diff.get("metadataChanges", []))
    for index, member in enumerate(diff.get("comparisons", [])):
        name = member["member"]
        if member["category"] != "compared":
            counts["review"] += 1
            sections.append({"member": name, "comparisonIndex": index,
                             "category": member["category"]})
            continue
        append(name, member["changes"])
        if (member["effectiveReferences"] or member["sharedReferenceMetadataFindings"]
                or member["beforeReferenceShapeIssues"] != member["afterReferenceShapeIssues"]):
            sections.append({
                "member": name, "comparisonIndex": index,
                "effectiveReferences": len(member["effectiveReferences"]),
                "sharedReferenceMetadataFindings": len(member["sharedReferenceMetadataFindings"]),
                "referenceShapeChanged": (
                    member["beforeReferenceShapeIssues"] != member["afterReferenceShapeIssues"]
                ),
            })
    return {"classificationCounts": dict(counts), "representationChanges": representation,
            "materialSections": sections,
            "effectiveReferenceCounts": diff["effectiveReferenceCounts"]}


def review_index(review: dict, pin: dict) -> dict[str, Any]:
    diff = _load(_verify_pin(review["armyDiff"]))
    if (diff["changeCounts"] != review["armyChangeCounts"]
            or diff["effectiveReferenceCounts"] != review["effectiveReferenceCounts"]):
        raise ValueError("Army comparison summary differs from prepared review")
    symbols = review["symbols"]
    artwork = {"selected": False}
    if symbols:
        before = _load(_verify_pin(review["baseline"]["publication"]))
        after = _load(_verify_pin(symbols["preview"]))
        inventory = _comparison_inventory(before, after)
        if inventory != symbols["assetComparison"]:
            raise ValueError("Artwork comparison differs from prepared review")
        artwork = {
            "selected": True, "publicationChanged": symbols["publicationChanged"],
            "assets": inventory, "mappings": _mapping_delta(before, after),
            "unavailable": _unavailable(before, after),
            "before": review["baseline"]["publication"], "after": symbols["preview"],
        }
    reconciliations = {}
    for name in RECONCILIATIONS:
        section = review.get(name, {})
        if section:
            if "report" in section:
                _verify_pin(section["report"])
            reconciliations[name] = section
    return {
        "formatVersion": 1, "prepared": pin, "run": review["run"],
        "status": review["status"], "requiresBuild": review["requiresBuild"],
        "blockers": review["blockers"], "armyChanged": review["armyChanged"],
        "armyBefore": review["baseline"]["army"], "armyAfterSha256": review["armySha256"],
        "armyDiff": review["armyDiff"], "army": _army_index(diff),
        "artwork": artwork, "history": review["history"],
        "historyCandidate": review.get("historyCandidate", {}),
        "reconciliations": reconciliations,
        "maintainedInputChanges": review["maintainedInputChanges"],
    }


def summary(index: dict) -> dict:
    """Small console view; exact material coordinates remain in the index."""
    army = index["army"]
    artwork = index["artwork"]
    history = index["historyCandidate"]
    return {
        "armyMaterialChangeCounts": army["classificationCounts"],
        "armyRepresentationChanges": army["representationChanges"],
        "effectiveReferenceCounts": army["effectiveReferenceCounts"],
        "artwork": ({
            "assets": {key: len(artwork["assets"][key])
                       for key in ("changed", "added", "missing")},
            "mappingChanges": len(artwork["mappings"]),
            "unavailable": {key: len(rows) for key, rows in artwork["unavailable"].items()},
        } if artwork["selected"] else {"selected": False}),
        "historyAmbiguities": {
            name: len(history.get(name, []))
            for name in ("newAmbiguousGroups", "expandedAmbiguousGroups")
        },
        "reconciliationAreas": sorted(index["reconciliations"]),
        "maintainedInputChanges": len(index["maintainedInputChanges"]),
        "blockers": index["blockers"],
    }


def write_review_index(run: Path, review: dict, pin: dict) -> Path:
    """Derive an immutable view; approval remains exclusively on prepared.json."""
    if _load(_verify_pin(pin)) != review:
        raise ValueError("Review index inputs differ from prepared.json")
    document = review_index(review, pin)
    _verify_pin(pin)
    # A versioned filename allows future presentation improvements without
    # changing the prepared candidate or overwriting previous review evidence.
    return write_source_plan(run / "review-index-v1.json", document)


def write_artwork_review(index: dict, static: Path, run: Path) -> Path | None:
    """Use the existing isolated artwork renderer against the promoted preview."""
    artwork = index["artwork"]
    if not artwork["selected"] or not any(artwork["assets"][key]
                                          for key in ("changed", "missing")):
        return None
    before = _verify_pin(artwork["before"])
    after = _verify_pin(artwork["after"])
    _verify_pin(index["prepared"])
    comparison = write_source_plan(run / "artwork-comparison.json", {
        "format": COMPARISON_FORMAT, "formatVersion": 1,
        "baselineManifestSha256": artwork["before"]["sha256"],
        "candidateManifestSha256": artwork["after"]["sha256"],
        "assetComparison": artwork["assets"],
    })
    output = run / "artwork-review.html"
    build_report(comparison, static, after.parent / "preview", output, after, before)
    _verify_pin(index["prepared"])
    return output
