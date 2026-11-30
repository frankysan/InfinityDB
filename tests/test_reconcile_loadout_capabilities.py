"""Exact-source delta tests for snapshot-bound loadout corrections."""

from copy import deepcopy

import pytest

from tools.data.reconcile_loadout_capabilities import reconcile_fact

FACT = {
    "armyId": 601, "unitId": 965, "groupId": 2, "optionId": 3,
    "catalog": "equipment", "itemId": 63, "itemName": "Repeater",
    "loadoutName": "KISS! (Repeater)",
}


@pytest.fixture
def endpoints():
    before = {
        "metadata.json": {"equips": [
            {"id": 63, "name": "Repeater"}, {"id": 111, "name": "Deployable Repeater"},
        ]},
        "601-combined-army.json": {"version": "old", "units": [
            {"id": 965, "name": "Bit & KISS!", "profileGroups": [
                {"id": 2, "profiles": [{"id": 1}], "options": [
                    {"id": 3, "name": "KISS! (Repeater)", "equip": []},
                    {"id": 4, "name": "KISS!", "equip": [{"id": 111}]},
                ]},
            ]},
        ]},
    }
    after = deepcopy(before)
    after["601-combined-army.json"]["version"] = "new"
    return before, after


def option(after):
    return after["601-combined-army.json"]["units"][0]["profileGroups"][0]["options"][0]


def test_renew_unchanged_relevant_evidence(endpoints):
    before, after = endpoints
    after["601-combined-army.json"]["units"].append({"id": 1000})
    assert reconcile_fact(before, after, FACT)["disposition"] == "renew"


def test_retirement_is_a_proposal(endpoints):
    before, after = endpoints
    option(after)["equip"].append({"id": 63, "q": 1, "order": 1, "extra": []})
    result = reconcile_fact(before, after, FACT)
    assert result["disposition"] == "retire-proposed"
    assert option(after)["equip"] == [{"id": 63, "q": 1, "order": 1, "extra": []}]
    assert result["after"]["unit"]["profileGroups"][0]["options"][0]["equip"]


@pytest.mark.parametrize("change", [
    "missing", "duplicate", "label", "alternate", "catalog", "qualified",
    "typed-quantity", "unrelated-value", "previously-present", "member",
])
def test_material_or_ambiguous_change_requires_review(endpoints, change):
    before, after = endpoints
    group = after["601-combined-army.json"]["units"][0]["profileGroups"][0]
    if change == "missing":
        group["options"].pop(0)
    elif change == "duplicate":
        group["options"].append(deepcopy(option(after)))
    elif change == "label":
        option(after)["name"] = "Other"
    elif change == "alternate":
        group["options"][1]["equip"] = []
    elif change == "catalog":
        after["metadata.json"]["equips"][0]["name"] = "Other"
    elif change == "qualified":
        option(after)["equip"].append({"id": 63, "extra": [2]})
    elif change == "typed-quantity":
        option(after)["equip"].append({"id": 63, "q": True})
    elif change == "unrelated-value":
        option(after)["equip"].append({"id": 111})
    elif change == "previously-present":
        option(before)["equip"].append({"id": 63})
    else:
        after["601-renamed.json"] = after.pop("601-combined-army.json")
    assert reconcile_fact(before, after, FACT)["disposition"] == "review"


@pytest.fixture
def prepared(tmp_path, monkeypatch, endpoints):
    from tools.data import reconcile_loadout_capabilities as module

    root = tmp_path
    run = root / "run"
    run.mkdir()
    maintained = root / module.CAPABILITIES
    old_archive, new_archive = run / "old.zip", run / "new.zip"
    old_manifest, new_manifest = run / "old.json", run / "new.json"
    for path in (old_archive, new_archive, old_manifest, new_manifest):
        path.write_text(path.name, encoding="utf-8")
    baseline = {"army": module._pin(old_archive), "armyManifest": module._pin(old_manifest)}
    sources = {"army": module._pin(new_archive), "armyManifest": module._pin(new_manifest)}
    source_pin = module._pin(module.write_source_plan(run / "sources.json", sources))
    old, new = endpoints
    fact = {**FACT, "review": {
        "status": "reviewed", "reviewedOn": "2026-11-25", "reason": "Original review",
    }}
    module.write_source_plan(maintained, {
        "format": "InfinityDB reviewed loadout capabilities", "formatVersion": 1,
        "snapshotArchiveSha256": baseline["army"]["sha256"],
        "sourceArchive": "old.zip", "facts": [fact],
    })

    def read_snapshot(archive, manifest):
        return {
            "archiveName": archive.name, "archiveSha256": module._pin(archive)["sha256"],
            "manifestSha256": module._pin(manifest)["sha256"],
            "source": {"language": "en"},
        }, old if archive == old_archive else new

    monkeypatch.setattr(module, "read_snapshot", read_snapshot)
    result = module.prepare_loadout_reconciliation(root, run, baseline, sources)
    review = {
        "baseline": baseline, "armySha256": sources["army"]["sha256"],
        "sources": source_pin, "loadoutReconciliation": result,
    }
    assert module.prepare_loadout_reconciliation(root, run, baseline, sources) == result
    return module, root, run, maintained, review


def test_candidate_install_and_resume(prepared, monkeypatch):
    module, root, run, maintained, review = prepared
    candidate = module.check_loadout_reconciliation(root, run, review)
    assert candidate is not None
    old_bytes = maintained.read_bytes()
    replace = module.os.replace

    def interrupt(source, target):
        replace(source, target)
        raise OSError("interrupted after replacement")

    with monkeypatch.context() as patch:
        patch.setattr(module.os, "replace", interrupt)
        with pytest.raises(OSError, match="interrupted"):
            module.apply_loadout_reconciliation(root, run, review)
    assert maintained.read_bytes() != old_bytes
    with pytest.raises(ValueError, match="changed"):
        module.check_loadout_reconciliation(root, run, review)
    module.apply_loadout_reconciliation(root, run, review)
    assert module.check_loadout_reconciliation(
        root, run, review, applying=True, installed=True,
    ) == candidate
    assert module._load(maintained)["facts"][0]["review"]["reason"] == "Original review"


@pytest.mark.parametrize("changed", ["maintained", "report", "candidate"])
def test_stale_reconciliation_rejected(prepared, changed):
    module, root, run, maintained, review = prepared
    path = maintained if changed == "maintained" else (
        run / ("loadout-reconciliation.json" if changed == "report" else
               "loadout-capabilities-candidate.json")
    )
    path.write_text("{}", encoding="utf-8")
    with pytest.raises(ValueError, match="changed"):
        module.check_loadout_reconciliation(root, run, review, applying=True)


def test_renew_equivalent_peripheral_rekey(endpoints):
    before, after = endpoints
    for source, identity in ((before, 10), (after, 20)):
        army = source["601-combined-army.json"]
        army["filters"] = {"peripheral": [{"id": identity, "name": "BOT"}]}
        option(source)["peripheral"] = [{"id": identity, "q": 1}]
    # Unreferenced definitions do not affect this correction.
    after["601-combined-army.json"]["filters"]["peripheral"].append(
        {"id": 10, "name": "OTHER"},
    )
    assert reconcile_fact(before, after, FACT)["disposition"] == "renew"


@pytest.mark.parametrize("change", ["quantity", "definition", "duplicate", "missing"])
def test_peripheral_rekey_requires_equivalent_evidence(endpoints, change):
    before, after = endpoints
    for source, identity in ((before, 10), (after, 20)):
        army = source["601-combined-army.json"]
        army["filters"] = {"peripheral": [{"id": identity, "name": "BOT"}]}
        option(source)["peripheral"] = [{"id": identity, "q": 1}]
    rows = after["601-combined-army.json"]["filters"]["peripheral"]
    if change == "quantity":
        option(after)["peripheral"][0]["q"] = 2
    elif change == "definition":
        rows[0]["name"] = "OTHER"
    elif change == "duplicate":
        rows.append({"id": 21, "name": "BOT"})
    else:
        rows.clear()
    assert reconcile_fact(before, after, FACT)["disposition"] == "review"
