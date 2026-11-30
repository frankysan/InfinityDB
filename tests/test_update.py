"""Review decisions use exact source and maintained input identity."""

from __future__ import annotations

import json

import pytest

from tools.data import update


@pytest.fixture
def review_fixture(tmp_path, monkeypatch):
    root = tmp_path / "project"
    run = root / "local/work/updates/test-run"
    run.mkdir(parents=True)
    army = run / "JSON fixture.zip"
    manifest = run / "JSON fixture.json"
    army.write_bytes(b"army fixture")
    manifest.write_bytes(b"manifest fixture")
    for name in ("settings.json", "army-selection.json"):
        (run / name).write_text("{}", encoding="utf-8")
    source_path = run / "sources.json"
    sources = {
        "formatVersion": 1,
        "army": update._pin(army), "armyManifest": update._pin(manifest),
        "settings": update._pin(run / "settings.json"),
        "armySelection": update._pin(run / "army-selection.json"),
    }
    update.write_source_plan(source_path, sources)
    sha = sources["army"]["sha256"]
    publication = {"sourceSnapshot": {"armyArtifact": {"sha256": sha}}}
    current = root / update.MANIFEST
    update.write_source_plan(current, publication)
    baseline = {
        "army": sources["army"], "armyManifest": sources["armyManifest"],
        "publication": update._pin(current), "buildSetId": "fixture",
        "buildInputs": {"curation.json": "same"},
        "recordedBuildInputs": {"curation.json": "same"},
        "recordedHistory": {"archiveSha256": "fixture", "databaseSha256": "fixture"},
    }
    history = {"inputs": baseline["recordedHistory"], "acceptedEndpoint": True}
    calls = []
    monkeypatch.setattr(update, "_baseline", lambda root: baseline)
    monkeypatch.setattr(update, "_history", lambda root, army_sha: history)
    monkeypatch.setattr(update, "_history_candidate", lambda *a: {})
    monkeypatch.setattr(update, "prepare_loadout_reconciliation", lambda *a: {"candidate": {}})
    monkeypatch.setattr(update, "prepare_peripheral_reconciliation", lambda *a: {})
    monkeypatch.setattr(update, "prepare_clarification_reconciliation", lambda *a: {
        "requiresReview": [],
    })
    monkeypatch.setattr(update, "check_clarification_reconciliation", lambda *a: None)
    monkeypatch.setattr(update, "prepare_anomaly_reconciliation", lambda *a: {
        "blockers": [],
    })
    monkeypatch.setattr(update, "check_anomaly_reconciliation", lambda *a: None)
    monkeypatch.setattr(update, "_candidate", lambda root, run, sources, current: ({}, current))
    monkeypatch.setattr(update, "compare_snapshots", lambda *a: {
        "changeCounts": {}, "effectiveReferenceCounts": {},
    })
    monkeypatch.setattr(
        update, "validate_database_set",
        lambda *a, **kw: calls.append("runtime-validated"),
    )
    return root, run, baseline, history, sources, calls


def test_no_change_requires_full_runtime_validation(review_fixture):
    root, run, _, _, _, calls = review_fixture
    output = update.prepare_review(root, run)
    review = update._load(output)
    assert review["status"] == "no-change"
    assert not review["requiresBuild"]
    assert calls == ["runtime-validated"]
    original = output.read_bytes()
    assert update.prepare_review(root, run).read_bytes() == original
    assert calls == ["runtime-validated", "runtime-validated"]


def test_resume_reuses_verified_sources_before_preparation(review_fixture, monkeypatch):
    root, run, _, _, _, _ = review_fixture
    monkeypatch.setattr(update, "ROOT", root)

    def unexpected_acquisition(*args, **kwargs):
        pytest.fail("A verified source handoff must not rerun acquisition")

    monkeypatch.setattr(update, "prepare_sources", unexpected_acquisition)
    assert update.main(["resume", "--run", run.name]) == 0
    assert update._load(run / "prepared.json")["status"] == "no-change"
    index = run / "review-index-v1.json"
    original = index.read_bytes()
    assert update._load(index)["prepared"] == update._pin(run / "prepared.json")
    assert update.main(["review", "--run", run.name]) == 0
    assert index.read_bytes() == original
    assert not (run / "approval.json").exists()


def test_resume_rejects_changed_source_receipt(review_fixture, monkeypatch):
    root, run, _, _, _, _ = review_fixture
    monkeypatch.setattr(update, "ROOT", root)
    (run / "settings.json").write_text('{"changed": true}', encoding="utf-8")
    with pytest.raises(SystemExit) as error:
        update.main(["resume", "--run", run.name])
    assert error.value.code == 1
    assert not (run / "prepared.json").exists()


def test_local_curation_requires_build(review_fixture):
    root, run, baseline, _, _, calls = review_fixture
    baseline["buildInputs"]["curation.json"] = "changed"
    review = update._load(update.prepare_review(root, run))
    assert review["status"] == "review-required"
    assert review["requiresBuild"]
    assert review["maintainedInputChanges"] == ["curation.json"]
    assert not calls


def test_same_army_changed_symbols_requires_build(review_fixture, monkeypatch):
    root, run, _, _, _, _ = review_fixture
    monkeypatch.setattr(update, "_candidate", lambda root, run, sources, current: (
        {"publicationChanged": True}, current,
    ))
    review = update._load(update.prepare_review(root, run))
    assert review["status"] == "review-required"
    assert not review["armyChanged"]
    assert review["requiresBuild"]


def test_new_army_without_symbol_or_history_evidence_is_blocked(review_fixture):
    root, run, baseline, history, sources, calls = review_fixture
    old = run / "old.zip"
    old.write_bytes(b"prior Army")
    baseline["army"] = update._pin(old)
    current = root / update.MANIFEST
    current.write_text(json.dumps({
        "sourceSnapshot": {"armyArtifact": {"sha256": baseline["army"]["sha256"]}},
    }), encoding="utf-8")
    baseline["publication"] = update._pin(current)
    history["acceptedEndpoint"] = False
    review = update._load(update.prepare_review(root, run))
    assert review["armySha256"] == sources["army"]["sha256"]
    assert review["armyChanged"]
    assert review["status"] == "blocked"
    assert len(review["blockers"]) == 2
    assert not calls


@pytest.mark.parametrize("changed", ["source", "baseline", "history", "diff"])
def test_review_resume_rejects_drift(review_fixture, changed):
    root, run, baseline, history, sources, _ = review_fixture
    output = update.prepare_review(root, run)
    if changed == "source":
        (run / "JSON fixture.zip").write_bytes(b"new bytes")
    elif changed == "baseline":
        baseline["buildInputs"]["curation.json"] = "changed"
    elif changed == "history":
        history["acceptedEndpoint"] = False
    else:
        (run / "army-diff.json").write_text(json.dumps({"changed": True}), encoding="utf-8")
    with pytest.raises(ValueError, match="changed"):
        update.verify_review(root, output)


def test_invalid_run_id_is_refused(tmp_path):
    for name in ("../other", "a/b", ""):
        with pytest.raises(ValueError, match="run ID"):
            update.run_directory(tmp_path, name)



@pytest.fixture
def apply_fixture(review_fixture, monkeypatch):
    root, run, baseline, history, sources, calls = review_fixture
    target = root / "data/generated"
    target.mkdir(parents=True)
    for name in update.COMPLETE_RUNTIME_FILES:
        (target / name).write_bytes(f"previous {name}".encode())

    monkeypatch.setattr(
        update, "build_input_fingerprints", lambda *a, **kw: baseline["buildInputs"],
    )
    monkeypatch.setattr(update, "_verify", lambda static, manifest: update._load(manifest))
    monkeypatch.setattr(update, "collect_build_manifest", lambda *a, **kw: {"fixture": True})
    monkeypatch.setattr(update, "build_set_id", lambda manifest: "new-build-set")

    def build(root, directory, army, manifest):
        assert army == update._verify_pin(sources["army"])
        assert manifest == update._verify_pin(sources["armyManifest"])
        calls.append("build")
        directory.mkdir(exist_ok=True)
        for name in update.COMPLETE_RUNTIME_FILES:
            (directory / name).write_bytes(f"incoming {name}".encode())

    def validate(root, directory, expected_set):
        calls.append("validate")
        return {
            "buildProvenance": {"buildSetId": expected_set},
            "sha256": update._runtime_hashes(directory),
        }

    monkeypatch.setattr(update, "_build_runtime", build)
    monkeypatch.setattr(update, "_validate_runtime", validate)
    return root, run, baseline, history, sources, calls, target


def _review_sha(root, run):
    return update._pin(update.prepare_review(root, run))["sha256"]


def test_apply_no_change_and_repeat(apply_fixture, monkeypatch):
    root, run, _, _, _, calls, target = apply_fixture
    before = update._runtime_hashes(target)
    digest = _review_sha(root, run)
    with pytest.raises(ValueError, match="Approved review"):
        update.apply_review(root, run, "0" * 64)
    assert not (run / "approval.json").exists()
    receipt_path = update.apply_review(root, run, digest)
    receipt = update._load(receipt_path)
    assert receipt["status"] == "no-change"
    assert receipt["runtimeSha256"] == before
    assert "build" not in calls
    assert update.apply_review(root, run, digest) == receipt_path
    monkeypatch.setattr(update, "ROOT", root)
    assert update.main(["status", "--run", run.name]) == 0
    assert update.main(["resume", "--run", run.name]) == 0
    assert update._runtime_hashes(target) == before


def test_blocked_review_does_not_create_approval(apply_fixture):
    root, run, _, history, _, calls, target = apply_fixture
    history["acceptedEndpoint"] = False
    before = update._runtime_hashes(target)
    digest = _review_sha(root, run)
    with pytest.raises(ValueError, match="blocked"):
        update.apply_review(root, run, digest)
    assert not (run / "approval.json").exists()
    assert update._runtime_hashes(target) == before
    assert not calls


def test_apply_curation_builds_complete_set(apply_fixture):
    root, run, baseline, _, _, calls, target = apply_fixture
    baseline["buildInputs"]["curation.json"] = "changed"
    digest = _review_sha(root, run)
    receipt = update._load(update.apply_review(root, run, digest))
    assert receipt["status"] == "applied"
    assert receipt["buildSetId"] == "new-build-set"
    assert calls.count("build") == 1
    assert receipt["runtimeSha256"] == update._runtime_hashes(target)
    assert update._runtime_hashes(target) == update._runtime_hashes(run / "runtime")


@pytest.mark.parametrize("fail_at", ["build", "install"])
def test_apply_resume_after_interruption(apply_fixture, monkeypatch, fail_at):
    root, run, baseline, _, _, calls, target = apply_fixture
    baseline["buildInputs"]["curation.json"] = "changed"
    digest = _review_sha(root, run)
    before = update._runtime_hashes(target)
    if fail_at == "build":
        def fail_build(*args):
            raise OSError("simulated build failure")

        with monkeypatch.context() as patch:
            patch.setattr(update, "_build_runtime", fail_build)
            with pytest.raises(OSError, match="simulated"):
                update.apply_review(root, run, digest)
        assert update._runtime_hashes(target) == before
        assert not (run / "runtime-build.json").exists()
    else:
        # Interrupt after the first atomic runtime replacement.
        replace = update.os.replace
        replaced = []

        def interrupt(source, destination):
            replace(source, destination)
            if destination.parent == target and not replaced:
                replaced.append(destination)
                raise OSError("simulated install interruption")

        with monkeypatch.context() as patch:
            patch.setattr(update.os, "replace", interrupt)
            with pytest.raises(OSError, match="simulated"):
                update.apply_review(root, run, digest)
        assert (run / "runtime-build.json").is_file()
        assert update._runtime_hashes(target) != before
    assert (run / "approval.json").is_file()
    assert not (run / "applied.json").exists()
    monkeypatch.setattr(update, "ROOT", root)
    assert update.main(["status", "--run", run.name]) == 0
    assert update.main(["resume", "--run", run.name]) == 0
    assert calls.count("build") == 1
    assert update._runtime_hashes(target) == update._runtime_hashes(run / "runtime")


@pytest.mark.parametrize("drift", ["stage", "runtime", "curation"])
def test_apply_resume_refuses_changed_bytes(apply_fixture, monkeypatch, drift):
    root, run, baseline, _, _, calls, target = apply_fixture
    baseline["buildInputs"]["curation.json"] = "changed"
    digest = _review_sha(root, run)

    def fail_install(*args):
        raise OSError("simulated install failure")

    with monkeypatch.context() as patch:
        patch.setattr(update, "_install_runtime", fail_install)
        with pytest.raises(OSError, match="simulated"):
            update.apply_review(root, run, digest)
    if drift == "stage":
        (run / "runtime/army.db").write_bytes(b"unexpected stage")
    elif drift == "runtime":
        (target / "army.db").write_bytes(b"unrelated runtime")
    else:
        baseline["buildInputs"]["curation.json"] = "changed again"
    before = update._runtime_hashes(target)
    with pytest.raises(ValueError, match="changed"):
        update.apply_review(root, run, digest)
    assert calls.count("build") == 1
    assert update._runtime_hashes(target) == before
    assert not (run / "applied.json").exists()


def test_history_candidate_removes_only_history_blocker(review_fixture, monkeypatch):
    root, run, baseline, history, sources, _ = review_fixture
    history["acceptedEndpoint"] = False
    old = run / "old.zip"
    old.write_bytes(b"prior")
    baseline["army"] = update._pin(old)
    candidate = {"selection": {"archiveSha256": "a" * 64}}
    calls = []

    def prepare(project, directory, incoming):
        assert project == root and directory == run and incoming == sources
        calls.append("prepare")
        return candidate

    monkeypatch.setattr(update, "_history_candidate", prepare)
    monkeypatch.setattr(update, "_check_history_state", lambda *a, **kw: None)
    review = update._load(update.prepare_review(root, run))
    assert review["historyCandidate"] == candidate
    assert calls == ["prepare"]
    assert review["requiresBuild"]
    assert not review["blockers"]
    assert review["status"] == "review-required"


def test_same_army_peripheral_candidate_requires_build(apply_fixture, monkeypatch):
    root, run, baseline, _, _, calls, target = apply_fixture
    maintained = root / update.PERIPHERALS
    maintained.parent.mkdir(parents=True)
    maintained.write_bytes(b"original")
    candidate_path = run / "peripheral-candidate.json"
    candidate_path.write_bytes(b"renewed")
    candidate = update._pin(candidate_path)
    original = update._pin(maintained)
    baseline["buildInputs"][update.PERIPHERALS.as_posix()] = original["sha256"]
    baseline["recordedBuildInputs"][update.PERIPHERALS.as_posix()] = original["sha256"]
    monkeypatch.setattr(update, "build_input_fingerprints", lambda *a, **kw: {
        **baseline["buildInputs"], update.PERIPHERALS.as_posix(): update._pin(maintained)["sha256"],
    })
    monkeypatch.setattr(update, "prepare_peripheral_reconciliation", lambda *a: {
        "candidate": candidate, "blocker": None,
    })

    def check(project, directory, review, *, applying=False, installed=False):
        assert project == root and directory == run
        assert review["peripheralReconciliation"]["candidate"] == candidate
        update._verify_pin(candidate)
        actual = update._pin(maintained)
        assert actual == original or (applying and actual["sha256"] == candidate["sha256"])
        if installed:
            assert actual["sha256"] == candidate["sha256"]
        return candidate

    def install(project, directory, review):
        check(project, directory, review, applying=True)
        maintained.write_bytes(candidate_path.read_bytes())
        calls.append("peripheral-installed")

    def materialization(project, database, review):
        assert project == root and maintained.read_bytes() == b"renewed"
        calls.append(f"peripheral-verified:{database.parent.name}")

    monkeypatch.setattr(update, "check_peripheral_reconciliation", check)
    monkeypatch.setattr(update, "apply_peripheral_reconciliation", install)
    monkeypatch.setattr(update, "verify_peripheral_materialization", materialization)
    digest = _review_sha(root, run)
    review = update._load(run / "prepared.json")
    assert review["status"] == "review-required" and review["requiresBuild"]
    assert not review["armyChanged"]
    receipt = update._load(update.apply_review(root, run, digest))
    assert receipt["status"] == "applied"
    assert calls.index("peripheral-installed") < calls.index("build")
    assert "peripheral-verified:runtime" in calls and "peripheral-verified:generated" in calls
    assert update._runtime_hashes(target) == receipt["runtimeSha256"]
    update.verify_applied(root, run)


def test_unresolved_peripheral_candidate_blocks_same_army(review_fixture, monkeypatch):
    root, run, _, _, _, _ = review_fixture
    monkeypatch.setattr(update, "prepare_peripheral_reconciliation", lambda *a: {
        "candidate": None, "blocker": "New Peripheral occurrence",
    })
    monkeypatch.setattr(update, "check_peripheral_reconciliation", lambda *a, **kw: None)
    review = update._load(update.prepare_review(root, run))
    assert review["status"] == "blocked"
    assert not review["armyChanged"]
    assert review["blockers"] == ["Peripheral reconciliation: New Peripheral occurrence"]


def test_clarification_findings_are_explicit_blockers(review_fixture, monkeypatch):
    root, run, baseline, _, _, _ = review_fixture
    old = run / "old.zip"
    old.write_bytes(b"prior")
    baseline["army"] = update._pin(old)
    monkeypatch.setattr(update, "prepare_clarification_reconciliation", lambda *a: {
        "requiresReview": ["SRC-009"],
    })
    review = update._load(update.prepare_review(root, run))
    assert review["status"] == "blocked"
    assert "Official source clarification review required: SRC-009" in review["blockers"]
    assert review["blockers"] == ["Official source clarification review required: SRC-009"]


def test_anomaly_findings_are_explicit_blockers(review_fixture, monkeypatch):
    root, run, baseline, _, _, _ = review_fixture
    old = run / "old.zip"
    old.write_bytes(b"prior")
    baseline["army"] = update._pin(old)
    monkeypatch.setattr(update, "prepare_anomaly_reconciliation", lambda *a: {
        "blockers": ["New or changed normalization warnings require review."],
    })
    review = update._load(update.prepare_review(root, run))
    assert review["status"] == "blocked"
    assert review["blockers"] == ["New or changed normalization warnings require review."]
