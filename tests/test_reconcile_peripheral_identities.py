"""Peripheral source-delta evidence must not infer identity from recycled keys."""

from copy import deepcopy

import pytest

from tools.data import reconcile_peripheral_identities as reconciliation
from tools.data.reconcile_peripheral_identities import (
    SourceInventory,
    changed_paths,
    compare_bindings,
    generic_identity_review,
    prepare_candidate,
)

MAPPING = {
    "id": "peripheral-mapping:test", "sourceId": "old", "armyId": 101,
    "peripheralId": 10, "sourceName": "BOT", "entityId": "peripheral:bot",
}
CURATED = {"mappings": [MAPPING], "unitMappings": [], "controllerAccess": []}


def documents(identity=10):
    return {
        "metadata.json": {"skills": [{"id": 243, "name": "Peripheral"}]},
        "101-army.json": {
            "filters": {
                "peripheral": [{"id": identity, "name": "BOT", "mercs": False}],
                "skills": [{"id": 243, "name": "Peripheral"}],
                "extras": [{"id": 1, "name": "Servant"}],
            },
            "units": [{"id": 9, "name": "Controller", "profileGroups": [
                {"id": 1, "profiles": [{"id": 1, "name": "Controller"}],
                 "options": [{"id": 2, "name": "Controller",
                              "peripheral": [{"id": identity, "q": 1}]}]},
                {"id": 2, "profiles": [{"id": 1, "name": "BOT",
                                       "skills": [{"id": 243, "extra": [1]}]}],
                 "options": [{"id": 3, "name": "BOT", "disabled": True}]},
            ]}],
        },
    }


def compare(before, after):
    return compare_bindings(CURATED, "old", SourceInventory(before), SourceInventory(after))


def test_equivalent_rekey_ignores_only_source_peripheral_id():
    before, after = documents(), documents(20)
    # The former key has been recycled for a different definition.
    after["101-army.json"]["filters"]["peripheral"].append({"id": 10, "name": "OTHER"})
    result = compare(before, after)
    finding = result["findings"][0]
    assert finding["disposition"] == "equivalent-rekey"
    assert finding["incomingPeripheralId"] == 20
    assert result["unmappedDefinitions"][0]["peripheralId"] == 10


def test_same_snapshot_preserves_evidence():
    source = documents()
    result = compare(source, deepcopy(source))
    assert result["findings"][0]["disposition"] == "equivalent-evidence"
    assert not result["unmappedDefinitions"]


@pytest.mark.parametrize("change", [
    "quantity", "definition", "duplicate-definition", "missing-reference",
    "extra", "profile", "new-owner",
])
def test_rekey_with_changed_or_ambiguous_evidence_requires_review(change):
    before, after = documents(), documents(20)
    army = after["101-army.json"]
    groups = army["units"][0]["profileGroups"]
    if change == "quantity":
        groups[0]["options"][0]["peripheral"][0]["q"] = 2
    elif change == "definition":
        army["filters"]["peripheral"][0]["mercs"] = True
    elif change == "duplicate-definition":
        army["filters"]["peripheral"].append({
            **army["filters"]["peripheral"][0], "id": 21,
        })
    elif change == "missing-reference":
        groups[0]["options"][0]["peripheral"] = []
    elif change == "extra":
        army["filters"]["extras"][0]["name"] = "Control"
    elif change == "profile":
        groups[1]["profiles"][0]["name"] = "Other"
        groups[1]["options"][0]["name"] = "Other"
    else:
        new_unit = deepcopy(army["units"][0])
        new_unit["id"] = 99
        army["units"].append(new_unit)
    assert compare(before, after)["findings"][0]["disposition"] == "review"


def test_changed_paths_preserve_types_and_missing_fields():
    assert changed_paths({"x": [1], "y": None}, {"x": [True], "z": None}) == [
        "/x/0", "/y", "/z",
    ]


def reviewed_fixture():
    before, after = documents(), documents(20)
    for source in (before, after):
        army = source["101-army.json"]
        army["filters"]["extras"][0]["name"] = "Synchronized"
        group = army["units"][0]["profileGroups"][1]
        group["profiles"][0]["name"] = "BOT Remote"
    after["101-army.json"]["units"][0]["profileGroups"][1]["options"][0]["orders"] = []
    review = {"status": "reviewed", "reviewedOn": "2026-09-22"}
    curated = {
        "format": "InfinityDB curated Peripheral identities", "formatVersion": 3,
        "sources": [{"id": "old", "kind": "army-snapshot", "artifact": "old.zip",
                     "sha256": "a" * 64, "acquiredAt": "2026-09-18", "authority": "primary"}],
        "entities": [{"id": "peripheral:bot", "name": "BOT",
                      "typeId": "rule:peripheral-type:synchronized", "review": review}],
        "profiles": [], "unitMappings": [], "controllerAccess": [],
        "mappings": [{**MAPPING, "review": {
            **review, "reason": "Exact-name source definition reviewed against matched Army "
            "profile evidence encoding Peripheral (Synchronized) via source skill 243.",
        }}],
    }
    return before, after, curated


def test_candidate_preserves_historical_source_and_review():
    before, after, curated = reviewed_fixture()
    report = compare_bindings(curated, "old", SourceInventory(before), SourceInventory(after))
    report["after"] = {
        "archiveName": "JSON new.zip", "archiveSha256": "b" * 64,
        "acquiredAt": "2026-11-25",
    }
    candidate, decisions = prepare_candidate(curated, report, "c" * 64, "2026-11-29")
    assert candidate["sources"][0] == curated["sources"][0]
    assert candidate["mappings"][0] == curated["mappings"][0]
    assert len(candidate["mappings"]) == 2
    renewed = candidate["mappings"][1]
    assert renewed["peripheralId"] == 20
    assert renewed["sourceId"] == "army-json-new"
    assert renewed["entityId"] == MAPPING["entityId"]
    assert "c" * 64 in renewed["review"]["reason"]
    assert decisions == {MAPPING["id"]: "reviewed-identity-equivalence"}


@pytest.mark.parametrize("change", ["subtype", "attachment", "selector", "label", "mode"])
def test_generic_review_does_not_approve_identity_changes(change):
    before, after, curated = reviewed_fixture()
    army = after["101-army.json"]
    groups = army["units"][0]["profileGroups"]
    if change == "subtype":
        army["filters"]["extras"][0]["name"] = "Ancillary"
    elif change == "attachment":
        groups[0]["options"][0]["peripheral"][0]["q"] = 2
    elif change == "selector":
        groups[1]["options"][0]["disabled"] = False
    elif change == "label":
        groups[1]["profiles"][0]["name"] = "Different"
    else:
        curated["mappings"][0]["profileId"] = "peripheral-profile:bot"
    report = compare_bindings(curated, "old", SourceInventory(before), SourceInventory(after))
    finding = report["findings"][0]
    assert finding["disposition"] == "review"
    assert not generic_identity_review(finding, {"peripheral:bot": curated["entities"][0]})


@pytest.fixture
def integrated(tmp_path, monkeypatch):
    before, after, curated = reviewed_fixture()
    root = tmp_path
    run = root / "local/work/updates/fixture"
    run.mkdir(parents=True)
    data = root / "local/data"
    old_archive, old_manifest = reconciliation._army_pair(data, "JSON old")
    new_archive, new_manifest = reconciliation._army_pair(data, "JSON new")
    for path in (old_archive, old_manifest, new_archive, new_manifest):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(path.name.encode())
    curated["sources"][0].update(
        artifact=old_archive.name, sha256=reconciliation._pin(old_archive)["sha256"],
    )
    target = root / reconciliation.PERIPHERALS
    reconciliation.write_source_plan(target, curated)
    baseline = {"army": reconciliation._pin(new_archive),
                "armyManifest": reconciliation._pin(new_manifest)}
    sources = dict(baseline)
    sources_pin = reconciliation._pin(
        reconciliation.write_source_plan(run / "sources.json", sources)
    )

    def read_snapshot(archive, manifest):
        return {
            "archiveName": archive.name, "archiveSha256": reconciliation._pin(archive)["sha256"],
            "manifestSha256": reconciliation._pin(manifest)["sha256"],
            "source": {"language": "en"}, "acquiredAt": "2026-11-25",
        }, before if archive == old_archive else after

    monkeypatch.setattr(reconciliation, "read_snapshot", read_snapshot)
    return root, run, target, baseline, sources, sources_pin, before, after, curated


def _prepare(integrated):
    root, run, _, baseline, sources, sources_pin, *_ = integrated
    result = reconciliation.prepare_peripheral_reconciliation(root, run, baseline, sources)
    return {"baseline": baseline, "sources": sources_pin,
            "armySha256": sources["army"]["sha256"], "peripheralReconciliation": result}


def test_same_army_repair_is_pinned_and_repeatable(integrated):
    root, run, target, _, _, _, _, _, curated = integrated
    review = _prepare(integrated)
    candidate = review["peripheralReconciliation"]["candidate"]
    assert candidate is not None
    assert _prepare(integrated) == review
    assert reconciliation._load(target) == curated
    assert reconciliation.check_peripheral_reconciliation(root, run, review) == candidate


def test_approved_peripheral_install_resumes_after_replace(integrated, monkeypatch):
    root, run, target, _, _, _, _, _, curated = integrated
    review = _prepare(integrated)
    original = target.read_bytes()
    replace = reconciliation.os.replace

    def interrupt(source, destination):
        replace(source, destination)
        raise OSError("simulated interruption")

    with monkeypatch.context() as patch:
        patch.setattr(reconciliation.os, "replace", interrupt)
        with pytest.raises(OSError, match="simulated"):
            reconciliation.apply_peripheral_reconciliation(root, run, review)
    assert target.read_bytes() != original
    with pytest.raises(ValueError, match="changed"):
        reconciliation.check_peripheral_reconciliation(root, run, review)
    reconciliation.apply_peripheral_reconciliation(root, run, review)
    reconciliation.check_peripheral_reconciliation(root, run, review, applying=True, installed=True)
    assert reconciliation._load(target)["mappings"][0] == curated["mappings"][0]
    assert not _prepare(integrated)["peripheralReconciliation"]


@pytest.mark.parametrize("changed", ["maintained", "report", "candidate", "original", "prior"])
def test_peripheral_review_rejects_stale_inputs(integrated, changed):
    root, run, target, _, _, _, _, _, _ = integrated
    review = _prepare(integrated)
    path = {
        "maintained": target, "report": run / "peripheral-reconciliation.json",
        "candidate": run / "peripheral-candidate.json",
        "original": run / "peripheral-original.json",
        "prior": root / "local/data/raw/army/JSON old.zip",
    }[changed]
    path.write_bytes(b"changed")
    with pytest.raises(ValueError, match="changed"):
        reconciliation.check_peripheral_reconciliation(root, run, review, applying=True)


@pytest.mark.parametrize("kind", ["Peripheral", "Cyberplug"])
def test_new_mechanism_blocks_candidate(integrated, kind):
    root, run, _, _, _, _, before, after, _ = integrated
    for source in (before, after):
        source["metadata.json"]["skills"].append({"id": 999, "name": "Cyberplug"})
    army = after["101-army.json"]
    army["units"].append({"id": 100, "name": "New", "profileGroups": [{
        "id": 1, "profiles": [{"id": 1, "name": "New", "skills": [
            {"id": 243, "extra": [1]} if kind == "Peripheral" else {"id": 999},
        ]}], "options": [],
    }]})
    review = _prepare(integrated)
    result = review["peripheralReconciliation"]
    assert result["candidate"] is None
    assert "occurrence inventory changed" in result["blocker"]
    assert reconciliation._load(run / "peripheral-reconciliation.json")["mechanismChanges"]
    assert reconciliation.check_peripheral_reconciliation(root, run, review) is None
    with pytest.raises(ValueError, match="requires review"):
        reconciliation.apply_peripheral_reconciliation(root, run, review)


def test_repeated_identity_renewal_preserves_original_contract():
    before, after, curated = reviewed_fixture()
    report = compare_bindings(curated, "old", SourceInventory(before), SourceInventory(after))
    report["after"] = {
        "archiveName": "JSON new.zip", "archiveSha256": "b" * 64,
        "acquiredAt": "2026-11-25",
    }
    first, _ = prepare_candidate(curated, report, "c" * 64, "2026-11-29")
    latest = deepcopy(after)
    latest["101-army.json"]["units"][0]["profileGroups"][1]["options"][0]["points"] = 7
    report = compare_bindings(
        first, "army-json-new", SourceInventory(after), SourceInventory(latest),
    )
    report["after"] = {
        "archiveName": "JSON latest.zip", "archiveSha256": "d" * 64,
        "acquiredAt": "2026-11-29",
    }
    second, decisions = prepare_candidate(first, report, "e" * 64, "2026-11-29")
    assert second["mappings"][:2] == first["mappings"]
    assert second["mappings"][-1]["id"] == MAPPING["id"] + "-" + "d" * 12
    assert list(decisions.values()) == ["reviewed-identity-equivalence"]
