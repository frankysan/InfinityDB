"""Verify exact source evidence, not counts, controls clarification reconciliation."""

import json
from copy import deepcopy

import pytest

from tools.data import reconcile_army_clarifications as module


def source():
    return {
        "metadata.json": {
            "skills": [{"id": 47, "name": "Infiltration"}],
            "weapons": [
                {"id": 221, "name": "Kobra Pistol", "mode": "BS", "savingNum": 1},
                {"id": 221, "name": "Kobra Pistol", "mode": "CC", "savingNum": 2},
            ],
        },
        "101-army.json": {
            "filters": {"skills": [{"id": 47, "name": "Infiltration"}],
                        "extras": [{"id": 277, "name": "ReRoll"}]},
            "units": [{"id": 9, "name": "Test Unit", "slug": "test-unit", "profileGroups": [
                {"id": 1, "profiles": [{"id": 1, "ph": 12, "skills": [
                    {"id": 47, "extra": [277], "order": 1},
                ]}], "options": [{"id": 3, "name": "TEST UNIT"}]},
            ]}],
            "fireteamChart": {"teams": [{"name": "Wildcard", "units": [
                {"name": "TEST UNIT", "slug": "test-unit", "comment": "FTO"},
            ]}]},
        },
    }


def compare(before, after, entry):
    return module.compare_clarifications(
        {entry: "Fixture clarification"}, before, after,
    )["findings"][entry]


def profile(documents):
    return documents["101-army.json"]["units"][0]["profileGroups"][0]["profiles"][0]


def test_unchanged_evidence_does_not_resolve_official_question():
    before = source()
    finding = compare(before, deepcopy(before), "SRC-033")
    assert finding["disposition"] == "unchanged-evidence"
    assert finding["before"]["targetOccurrences"] == 1
    assert finding["changedFields"] == []


@pytest.mark.parametrize("change", ["owner", "ph", "extra", "typed", "removed"])
def test_qualifier_changes_require_review_even_at_same_count(change):
    before = source()
    after = deepcopy(before)
    if change == "owner":
        profile(after)["id"] = 2
    elif change == "ph":
        profile(after)["ph"] = 13
    elif change == "extra":
        after["101-army.json"]["filters"]["extras"][0]["name"] = "Other"
    elif change == "typed":
        profile(after)["ph"] = "12"
    else:
        profile(after)["skills"][0]["extra"] = []
    finding = compare(before, after, "SRC-033")
    assert finding["disposition"] == "review"
    if change != "removed":
        assert finding["before"]["targetOccurrences"] == finding["after"]["targetOccurrences"]
    else:
        assert "assess correction" in finding["reason"]


def test_weapon_modes_remain_distinct_and_typed():
    before = source()
    after = deepcopy(before)
    after["metadata.json"]["weapons"][1]["savingNum"] = True
    finding = compare(before, after, "SRC-021")
    assert finding["disposition"] == "review"
    assert finding["changedFields"] == ["metadata"]
    assert len(finding["before"]["metadata"]) == 2


def test_missing_weapon_identity_requires_review():
    before = source()
    before["metadata.json"]["weapons"].clear()
    finding = compare(before, deepcopy(before), "SRC-021")
    assert finding["disposition"] == "review"
    assert "identity missing" in finding["reason"]


def test_fireteam_uses_exact_member_and_local_loadout():
    before = source()
    after = deepcopy(before)
    assert len(module.fireteam_evidence(before)["unresolved"]) == 1
    after["101-army.json"]["units"][0]["profileGroups"][0]["options"][0]["name"] += " FTO"
    finding = compare(before, after, "SRC-009")
    assert finding["disposition"] == "review"
    assert not finding["after"]["unresolved"]


def test_same_count_different_fireteam_member_requires_review():
    before = source()
    after = deepcopy(before)
    after["101-army.json"]["fireteamChart"]["teams"][0]["units"][0]["slug"] = "missing"
    finding = compare(before, after, "SRC-009")
    assert finding["disposition"] == "review"
    assert len(finding["after"]["unresolved"]) == len(finding["before"]["unresolved"])


def test_unknown_register_id_fails_closed():
    before = source()
    assert compare(before, before, "SRC-999")["disposition"] == "review"
    assert compare(before, before, "SRC-002")["disposition"] == "outside-army-scope"


@pytest.fixture
def prepared(tmp_path, monkeypatch):
    root = tmp_path
    run = root / "run"
    run.mkdir()
    register = root / module.REGISTER
    register.parent.mkdir()
    register.write_text("### SRC-033 — Infiltration\n", encoding="utf-8")
    paths = [run / name for name in ("old.zip", "old.json", "new.zip", "new.json")]
    for path in paths:
        path.write_bytes(path.name.encode())
    baseline = {"army": module._pin(paths[0]), "armyManifest": module._pin(paths[1])}
    sources = {"army": module._pin(paths[2]), "armyManifest": module._pin(paths[3])}
    source_pin = module._pin(module.write_source_plan(run / "sources.json", sources))

    def snapshot(archive, manifest):
        return {
            "archiveSha256": module._pin(archive)["sha256"],
            "manifestSha256": module._pin(manifest)["sha256"], "source": {"language": "en"},
        }, source()

    monkeypatch.setattr(module, "read_snapshot", snapshot)
    result = module.prepare_clarification_reconciliation(root, run, baseline, sources)
    review = {"baseline": baseline, "armySha256": sources["army"]["sha256"],
              "sources": source_pin, "clarificationReconciliation": result}
    assert module.prepare_clarification_reconciliation(root, run, baseline, sources) == result
    module.check_clarification_reconciliation(root, run, review)
    return root, run, review


@pytest.mark.parametrize("changed", ["report", "register"])
def test_pinned_clarification_review_rejects_drift(prepared, changed):
    root, run, review = prepared
    path = root / module.REGISTER if changed == "register" else (
        run / "clarification-reconciliation.json"
    )
    path.write_bytes(b"changed")
    with pytest.raises(ValueError, match="changed"):
        module.check_clarification_reconciliation(root, run, review)


def test_reviewed_delta_is_directional_and_exact():
    before = source()
    after = deepcopy(before)
    profile(after)["ph"] = 13
    endpoints = {"archiveSha256": "a" * 64}, {"archiveSha256": "b" * 64}
    result = module.compare_clarifications({"SRC-033": "Test"}, before, after)
    decision = {
        "entry": "SRC-033", "beforeSha256": "a" * 64, "afterSha256": "b" * 64,
        "findingSha256": module.evidence_digest(result["findings"]["SRC-033"]),
        "reason": "Reviewed exact owner change",
    }
    inventory = {"formatVersion": 1, "reviews": [decision]}
    assert module.reviewed_findings(result, inventory, *endpoints) == [decision]
    assert module.reviewed_findings(result, inventory, *reversed(endpoints)) == []
    profile(after)["ph"] = 14
    changed = module.compare_clarifications({"SRC-033": "Test"}, before, after)
    with pytest.raises(ValueError, match="Stale"):
        module.reviewed_findings(changed, inventory, *endpoints)
    with pytest.raises(ValueError, match="Duplicate"):
        module.reviewed_findings(result, {**inventory, "reviews": [decision, decision]}, *endpoints)


def test_new_decision_invalidates_prepared_review(prepared):
    root, run, review = prepared
    path = root / module.DECISIONS
    path.parent.mkdir(parents=True)
    path.write_text(json.dumps({"formatVersion": 1, "reviews": []}), encoding="utf-8")
    with pytest.raises(ValueError, match="decisions changed"):
        module.check_clarification_reconciliation(root, run, review)


def test_accepted_review_is_pinned_and_no_longer_blocks(prepared, monkeypatch):
    root, run, review = prepared
    (run / "clarification-reconciliation.json").unlink()
    baseline = review["baseline"]
    sources = module._load(module._verify_pin(review["sources"]))
    before, after = source(), source()
    profile(after)["ph"] = 13
    finding = module.compare_clarifications(
        {"SRC-033": "Infiltration"}, before, after,
    )["findings"]["SRC-033"]
    path = root / module.DECISIONS
    path.parent.mkdir(parents=True)
    decision = {
        "entry": "SRC-033", "beforeSha256": baseline["army"]["sha256"],
        "afterSha256": sources["army"]["sha256"], "findingSha256": module.evidence_digest(finding),
        "reason": "Exact fixture evidence reviewed",
    }
    path.write_text(json.dumps({"formatVersion": 1, "reviews": [decision]}), encoding="utf-8")

    def snapshot(archive, manifest):
        digest = module._pin(archive)["sha256"]
        return {
            "archiveSha256": digest, "manifestSha256": module._pin(manifest)["sha256"],
            "source": {"language": "en"},
        }, before if digest == baseline["army"]["sha256"] else after

    monkeypatch.setattr(module, "read_snapshot", snapshot)
    result = module.prepare_clarification_reconciliation(root, run, baseline, sources)
    review["clarificationReconciliation"] = result
    assert result["accepted"] == ["SRC-033"]
    assert result["requiresReview"] == []
    assert module.prepare_clarification_reconciliation(root, run, baseline, sources) == result
    module.check_clarification_reconciliation(root, run, review)
    path.write_text("{}", encoding="utf-8")
    with pytest.raises(ValueError, match="changed"):
        module.check_clarification_reconciliation(root, run, review)
