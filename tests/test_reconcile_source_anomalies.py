"""Compare typed individual warnings and exact source coordinates, not counts."""

import json
import sqlite3
from copy import deepcopy

import pytest

from tools.data import reconcile_source_anomalies as module


def warning(code="anonymous_reference", **context):
    return {"code": code, "message": "Fixture warning", "context": context}


def normalized(rows):
    from collections import Counter

    return {"warnings": rows, "_meta": {
        "warningCount": len(rows), "warningCounts": dict(Counter(row["code"] for row in rows)),
    }}


def test_warning_inventory_checks_summary_and_types():
    row = warning(value={"q": 1})
    source = normalized([row])
    assert module.warning_inventory(source) == [row]
    source["_meta"]["warningCount"] = True
    with pytest.raises(ValueError, match="differs from summary"):
        module.warning_inventory(source)


def test_equal_warning_count_does_not_hide_changed_context():
    old = [warning(army_id=101, value=1)]
    new = [warning(army_id=101, value=True)]
    assert module.compare_inventory(old, new) == {"unchanged": 0, "removed": old, "added": new}


def test_warning_multiplicity_and_order():
    a, b = warning(value=1), warning(value=2)
    assert module.compare_inventory([a, b, a], [b, a]) == {
        "unchanged": 2, "removed": [a], "added": [],
    }


def category_warning(reason):
    return warning("catalog_placeholder", catalog="category", item_id=0, reason=reason)


def source():
    return {"101-army.json": {
        "units": [{"id": 12, "profileGroups": [
            {"id": 2, "category": 0, "profiles": [{"id": 1, "skills": [
                {"q": 1}, {"id": 47},
            ]}], "options": []},
        ]}, {"id": 1912, "profileGroups": [
            {"id": 2, "category": 0, "profiles": [], "options": []},
        ]}],
        "relations": [{"units": [{"unit": 100, "depends": [{"unit": 100}]}]}],
        "fireteamChart": {"teams": [{"name": "Wildcard", "units": [
            {"name": "MISSING", "slug": "missing"},
        ]}]},
    }}


def test_exact_coordinates_cover_known_anomaly_types():
    warnings = [
        category_warning("first"), warning("unit_placeholder", unit_id=100, reference_count=2),
        warning("unresolved_fireteam_slug", army_id=101, fireteam_id=1, slug="missing"),
        warning("anonymous_reference"),
    ]
    rows = module.source_coordinates(source(), warnings)
    assert len(rows) == 6
    assert sum(row["code"] == "catalog_placeholder" for row in rows) == 2
    assert sum(row["code"] == "unit_placeholder" for row in rows) == 2
    assert any(row["path"] == ["units", 12, "profileGroups", 2, "profiles", 1, "skills", 1]
               for row in rows)


def test_category_first_reference_change_requires_exact_equivalent_coordinates():
    before, after = [category_warning("first")], [category_warning("second")]
    coordinates = module.source_coordinates(source(), before)
    delta, equivalent = module.effective_warning_delta(before, after, coordinates, coordinates)
    assert not delta["added"] and not delta["removed"]
    assert equivalent == [{"before": before[0], "after": after[0], "references": 2}]


@pytest.mark.parametrize("change", ["new-owner", "missing-owner", "no-evidence", "value", "other"])
def test_first_reference_change_does_not_hide_changed_or_missing_evidence(change):
    before, after = [category_warning("first")], [category_warning("second")]
    old = module.source_coordinates(source(), before)
    new = deepcopy(old)
    category = next(row for row in new if row["code"] == "catalog_placeholder")
    if change == "new-owner":
        category["path"][1] = 999
    elif change == "missing-owner":
        new.remove(category)
    elif change == "no-evidence":
        old, new = [], []
    elif change == "value":
        category["value"] = False
    else:
        after[0]["context"]["catalog"] = "skills"
    delta, equivalent = module.effective_warning_delta(before, after, old, new)
    assert delta["added"] == after
    assert not equivalent


@pytest.fixture
def prepared(tmp_path, monkeypatch):
    root = tmp_path
    run = root / "run"
    run.mkdir()
    policy = root / module.BASELINE
    policy.parent.mkdir(parents=True)
    policy.write_text(json.dumps({
        "format": "InfinityDB source anomaly baseline", "formatVersion": 1,
        "baseline": {
            "snapshotDownloadedOn": "2026-09-18", "snapshotArchiveSha256": "a" * 64,
            "sourceVersions": {"v1": 1}, "warningCounts": {"catalog_placeholder": 1},
        },
    }), encoding="utf-8")
    paths = [run / name for name in ("old.zip", "old.json", "new.zip", "new.json")]
    for path in paths:
        path.write_bytes(path.name.encode())
    baseline = {"army": module._pin(paths[0]), "armyManifest": module._pin(paths[1])}
    sources = {"army": module._pin(paths[2]), "armyManifest": module._pin(paths[3])}
    source_pin = module._pin(module.write_source_plan(run / "sources.json", sources))

    def snapshot(archive, manifest):
        rows = [category_warning("first" if archive == paths[0] else "second")]
        data = normalized(rows)
        data["_meta"]["snapshotArchiveSha256"] = module._pin(archive)["sha256"]
        return ({
            "archiveSha256": module._pin(archive)["sha256"],
            "manifestSha256": module._pin(manifest)["sha256"], "source": {"language": "en"},
        }, data, module.source_coordinates(source(), rows))

    monkeypatch.setattr(module, "normalize_snapshot", snapshot)
    result = module.prepare_anomaly_reconciliation(root, run, baseline, sources)
    review = {"baseline": baseline, "armySha256": sources["army"]["sha256"],
              "sources": source_pin, "anomalyReconciliation": result}
    assert result["blockers"] == []
    assert result["equivalentFirstReferenceChanges"] == 1
    assert module.prepare_anomaly_reconciliation(root, run, baseline, sources) == result
    module.check_anomaly_reconciliation(root, run, review)
    return root, run, review


@pytest.mark.parametrize("changed", ["report", "policy"])
def test_pinned_inputs_reject_drift(prepared, changed):
    root, run, review = prepared
    path = root / module.BASELINE if changed == "policy" else run / "anomaly-reconciliation.json"
    path.write_bytes(b"changed")
    with pytest.raises(ValueError, match="changed"):
        module.check_anomaly_reconciliation(root, run, review)


def test_runtime_verification_matches_raw_reviewed_warning_not_just_count(prepared):
    _, run, review = prepared
    database = run / "army.db"
    data = normalized([category_warning("second")])
    data["_meta"]["snapshotArchiveSha256"] = review["armySha256"]
    with sqlite3.connect(database) as db:
        db.execute("CREATE TABLE __infinity_metadata (key TEXT, value TEXT)")
        db.executemany("INSERT INTO __infinity_metadata VALUES (?, ?)", [
            (key, json.dumps(value)) for key, value in data.items()
        ])
    module.verify_anomaly_materialization(database, review)
    with sqlite3.connect(database) as db:
        db.execute("UPDATE __infinity_metadata SET value = ? WHERE key = 'warnings'",
                   (json.dumps([category_warning("other")]),))
    with pytest.raises(ValueError, match="differ from reviewed evidence"):
        module.verify_anomaly_materialization(database, review)
