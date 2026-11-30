"""The consolidated index is a derived view, not an approval authority."""

from __future__ import annotations

from typing import Any

import pytest

from tools.data.prepare_update_sources import _pin
from tools.data.render_update_review import (
    MAPPINGS,
    _army_index,
    review_index,
    summary,
    write_artwork_review,
    write_review_index,
)
from tools.symbols import build_symbol_artwork_review as artwork_review
from tools.symbols.build_symbol_artwork_review import _comparison_inventory
from tools.symbols.export_symbol_source_plan import write_source_plan


def test_material_index_preserves_exact_source_coordinates():
    changes = [
        {"path": ["version"], "category": "sourceRevisionField",
         "classification": "representation"},
        {"path": ["units", 7, "ph"], "category": "gameplayFieldCandidate",
         "classification": "gameplayCandidate"},
    ]
    result = _army_index({
        "metadataChanges": [],
        "comparisons": [
            {"member": "101.json", "category": "compared", "changes": changes,
             "effectiveReferences": [{"category": "effectiveReview"}],
             "sharedReferenceMetadataFindings": [],
             "beforeReferenceShapeIssues": {}, "afterReferenceShapeIssues": {"x": 1}},
            {"member": "102.json", "category": "observedMemberAppearance"},
        ],
        "effectiveReferenceCounts": {"effectiveReview": 1},
    })
    assert result["representationChanges"] == 1
    assert result["classificationCounts"] == {"gameplayCandidate": 1, "review": 1}
    assert result["materialSections"][0]["changes"][0]["index"] == 1
    assert result["materialSections"][0]["changes"][0]["path"] == changes[1]["path"]
    assert result["materialSections"][1]["referenceShapeChanged"]
    assert result["materialSections"][2]["comparisonIndex"] == 1


def test_mapping_only_and_unavailable_changes_are_visible(tmp_path):
    before: dict[str, Any] = {mapping: {} for mapping in MAPPINGS}
    before.update({
        "publishedSha256ByPath": {"units/a.svg": "a"},
        "unavailableSourceAssets": [
            {"url": "old", "archivePath": "old.svg"},
            {"url": "same", "archivePath": "same.svg"},
        ],
    })
    after = {**before, "unitSlugToPublishedPath": {"unit": "units/a.svg"},
             "unavailableSourceAssets": [
                 {"url": "new", "archivePath": "new.svg"},
                 {"url": "same", "archivePath": "same.svg"},
             ]}
    old = _pin(write_source_plan(tmp_path / "old.json", before))
    new = _pin(write_source_plan(tmp_path / "new.json", after))
    diff = _pin(write_source_plan(tmp_path / "diff.json", {
        "changeCounts": {}, "effectiveReferenceCounts": {},
    }))
    review = {
        "run": "fixture", "armyDiff": diff, "armyChangeCounts": {},
        "effectiveReferenceCounts": {}, "baseline": {"army": old, "publication": old},
        "armySha256": "fixture", "armyChanged": False, "requiresBuild": True,
        "status": "review-required", "blockers": [], "history": {},
        "symbols": {"preview": new, "publicationChanged": True,
                    "assetComparison": _comparison_inventory(before, after)},
        "maintainedInputChanges": [],
    }
    prepared = write_source_plan(tmp_path / "prepared.json", review)
    pin = _pin(prepared)
    index = review_index(review, pin)
    assert index["artwork"]["mappings"] == [
        {"mapping": "unitSlugToPublishedPath", "key": "unit", "before": None,
         "after": "units/a.svg"},
    ]
    assert summary(index)["artwork"] == {
        "assets": {"changed": 0, "added": 0, "missing": 0}, "mappingChanges": 1,
        "unavailable": {"newOrChanged": 1, "resolvedOrRemoved": 1, "unchanged": 1},
    }
    output = write_review_index(tmp_path, review, pin)
    assert write_review_index(tmp_path, review, pin) == output
    with pytest.raises(ValueError, match="differ"):
        write_review_index(tmp_path, {**review, "blockers": ["invented"]}, pin)
    (tmp_path / "new.json").write_text("{}", encoding="utf-8")
    with pytest.raises(ValueError, match="Pinned source changed"):
        write_review_index(tmp_path, review, pin)


def test_artwork_uses_exact_promoted_preview(tmp_path, monkeypatch):
    monkeypatch.setattr(artwork_review, "LOCAL_ROOT", tmp_path)
    old_static = tmp_path / "static"
    new_static = tmp_path / "preview"
    name = "units/a.svg"
    for directory, color in ((old_static, "red"), (new_static, "blue")):
        target = directory / name
        target.parent.mkdir(parents=True)
        target.write_text(
            f'<svg xmlns="http://www.w3.org/2000/svg"><path fill="{color}"/></svg>',
            encoding="utf-8",
        )

    def manifest(directory, filename):
        document = {
            "format": "InfinityDB symbol publication mapping", "formatVersion": 2,
            "publishedSha256ByPath": {name: _pin(directory / name)["sha256"]},
            "sourceArchivePathToPublishedPath": {name: name},
            "canonicalArchivePathToPublishedPath": {name: name},
        }
        return document, _pin(write_source_plan(tmp_path / filename, document))

    before, old = manifest(old_static, "old.json")
    after, new = manifest(new_static, "new.json")
    prepared = _pin(write_source_plan(tmp_path / "prepared.json", {"fixture": True}))
    index = {"prepared": prepared, "artwork": {
        "selected": True, "before": old, "after": new,
        "assets": _comparison_inventory(before, after),
    }}
    path = write_artwork_review(index, old_static, tmp_path)
    assert path is not None
    page = path.read_text(encoding="utf-8")
    assert name in page
    assert page.count("data:image/svg+xml;base64,") >= 2
    assert old["sha256"] in page and new["sha256"] in page
    assert not (tmp_path / "approval.json").exists()
