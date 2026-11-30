"""Prepare, review, apply and resume explicit Army and symbol updates."""

from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import sqlite3
import subprocess
import tempfile
from contextlib import closing
from pathlib import Path
from typing import Any

from infinity_db.build_provenance import (
    BUILD_PROVENANCE_KEY,
    _metadata,
    build_input_fingerprints,
    build_set_id,
    validate_build_record,
)
from infinity_db.cli import _build_army, build_parser
from infinity_db.database_set import COMPLETE_RUNTIME_FILES, validate_database_set
from infinity_db.database_set_builder import build_database_set, collect_build_manifest
from infinity_db.deployment_provenance import validate_database_symbol_provenance
from infinity_db.unit_history_storage import (
    HISTORY_SELECTION,
    history_input_identity,
    history_inputs,
    history_selection,
)
from tools.data.compare_army_snapshots import compare_snapshots
from tools.data.prepare_update_sources import (
    ROOT,
    _load,
    _pin,
    _python,
    _verify_pin,
    add_source_options,
    prepare_sources,
    resume_source_options,
)
from tools.data.rebuild_runtime_set import recorded_source_paths
from tools.data.reconcile_army_clarifications import (
    check_clarification_reconciliation,
    prepare_clarification_reconciliation,
)
from tools.data.reconcile_loadout_capabilities import (
    CAPABILITIES,
    apply_loadout_reconciliation,
    check_loadout_reconciliation,
    prepare_loadout_reconciliation,
)
from tools.data.reconcile_peripheral_identities import (
    PERIPHERALS,
    apply_peripheral_reconciliation,
    check_peripheral_reconciliation,
    prepare_peripheral_reconciliation,
    verify_peripheral_materialization,
)
from tools.data.reconcile_source_anomalies import (
    check_anomaly_reconciliation,
    prepare_anomaly_reconciliation,
    verify_anomaly_materialization,
)
from tools.data.render_update_review import summary, write_artwork_review, write_review_index
from tools.research.prepare_army_history_intake import prepare_intake
from tools.research.rebuild_history_intake import prepare_rebuild
from tools.symbols.build_symbol_artwork_review import _comparison_inventory
from tools.symbols.export_symbol_source_plan import write_source_plan
from tools.symbols.prepare_symbol_publication import (
    load_publication_inputs,
    prepare_symbol_publication,
)
from tools.symbols.promote_symbol_publication import (
    MANIFEST,
    POLICY,
    STATIC,
    _aliases,
    _tree,
    _verify,
    promote_publication,
    recover_publication,
)


def run_directory(root: Path, run: str) -> Path:
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{0,127}", run):
        raise ValueError("Expected an explicit update run ID")
    directory = root / "local/work/updates" / run
    if directory.is_symlink():
        raise ValueError("Update run must not be a symbolic link")
    return directory


def verified_sources(path: Path) -> dict[str, Any]:
    receipt = _load(path)
    if receipt["formatVersion"] != 1:
        raise ValueError("Unsupported source handoff")
    for name in ("settings", "armySelection", "army", "armyManifest"):
        _verify_pin(receipt[name])
    if "symbolInputs" in receipt:
        handoff, aliases = load_publication_inputs(_verify_pin(receipt["symbolInputs"]))
        expected = {
            name: _pin(file) for name, file in {**handoff.files(), "font_aliases": aliases}.items()
        }
        if receipt["symbolFiles"] != expected:
            raise ValueError("Symbol handoff files changed")
        if (expected["army"] != receipt["army"]
                or expected["army_manifest"] != receipt["armyManifest"]):
            raise ValueError("Symbol handoff names a different Army")
    return receipt


def _history(root: Path, army_sha: str) -> dict[str, Any]:
    directory = root / "local/data/history"
    try:
        pins = history_input_identity(directory)
        _, database = history_inputs(directory)
        with closing(sqlite3.connect(database.resolve().as_uri() + "?mode=ro", uri=True)) as db:
            meta = {
                key: json.loads(body) for key, body in db.execute("SELECT key,body FROM metadata")
            }
        accepted = any(
            row["edition"] == "n5" and row["archiveSha256"] == army_sha
            for row in meta["sourceScope"]["directSnapshots"]
        )
        return {"inputs": pins, "acceptedEndpoint": accepted}
    except (OSError, ValueError, KeyError, TypeError, sqlite3.Error) as exc:
        return {"acceptedEndpoint": False, "error": str(exc)}


def _history_candidate(root: Path, run: Path, sources: dict) -> dict:
    settings = _load(_verify_pin(sources["settings"]))
    producer = Path(settings["armyRoot"])
    if producer == root:
        producer = root.parent / "InfinityDB-army-acquisition"
    interpreter = Path(settings["armyPython"]) if settings["armyPython"] else None
    intake = prepare_intake(
        root, run.name, _verify_pin(sources["army"]), _verify_pin(sources["armyManifest"]),
        producer, _python(producer, interpreter),
    )
    rebuild = prepare_rebuild(root, run.name)
    result = _load(rebuild)
    if result["intake"] != _pin(intake) or result["army"] != sources["army"]:
        raise ValueError("History candidate differs from selected Army intake")
    if result["status"] != "review-required":
        raise ValueError("Missing history endpoint did not produce an extended corpus")
    return {
        "rebuild": _pin(rebuild),
        "baseSelection": history_selection(root / "local/data/history"),
        "selection": {
            "archiveSha256": result["archive"]["sha256"],
            "databaseSha256": result["database"]["sha256"],
            "receiptSha256": result["receipt"]["sha256"],
        },
        "identityDelta": result["identityDelta"],
        "newAmbiguousGroups": _load(intake)["newAmbiguousGroups"],
        "expandedAmbiguousGroups": _load(intake)["expandedAmbiguousGroups"],
    }


def _verified_history_candidate(candidate: dict, army_sha: str) -> dict:
    result = _load(_verify_pin(candidate["rebuild"]))
    for key in ("intake", "baseDatabase", "archive", "database", "receipt", "army"):
        _verify_pin(result[key])
    for pin in result["reports"].values():
        _verify_pin(pin)
    intake = _load(_verify_pin(result["intake"]))
    for key in ("baseArchive", "baseReceipt", "army", "armyManifest", "archive", "receipt"):
        _verify_pin(intake[key])
    if (result["status"] != "review-required"
            or result["army"]["sha256"] != army_sha
            or result["army"] != intake["army"]
            or result["archive"] != intake["archive"] or result["receipt"] != intake["receipt"]
            or result["baseDatabase"]["sha256"] != candidate["baseSelection"]["databaseSha256"]
            or intake["baseArchive"]["sha256"] != candidate["baseSelection"]["archiveSha256"]
            or intake["baseReceipt"]["sha256"] != candidate["baseSelection"]["receiptSha256"]
            or candidate["selection"] != {
                "archiveSha256": result["archive"]["sha256"],
                "databaseSha256": result["database"]["sha256"],
                "receiptSha256": result["receipt"]["sha256"],
            }
            or candidate["identityDelta"] != result["identityDelta"]
            or candidate["newAmbiguousGroups"] != intake["newAmbiguousGroups"]
            or candidate["expandedAmbiguousGroups"] != intake["expandedAmbiguousGroups"]):
        raise ValueError("Prepared history candidate lineage changed")
    return result


def _check_history_state(root: Path, review: dict, *, applying: bool = False) -> None:
    current = _history(root, review["armySha256"])
    candidate = review.get("historyCandidate", {})
    if not candidate:
        if current != review["history"]:
            raise ValueError("History input state changed; prepare a new run")
        return
    _verified_history_candidate(candidate, review["armySha256"])
    selected = history_selection(root / "local/data/history")
    if selected == candidate["baseSelection"] and current == review["history"]:
        return
    expected = {key: candidate["selection"][key]
                for key in ("archiveSha256", "databaseSha256")}
    if (applying and selected == candidate["selection"]
            and current == {"inputs": expected, "acceptedEndpoint": True}):
        return
    raise ValueError("History selection changed; prepare a new run")


def _recorded_source(root: Path) -> tuple[Path, Path]:
    archive, manifest = recorded_source_paths(root / "data/generated")
    return root / archive, root / manifest


def _baseline(root: Path) -> dict[str, Any]:
    army, manifest = _recorded_source(root)
    current = root / MANIFEST
    _verify(root / STATIC, current)
    db = root / "data/generated/army.db"
    record = validate_build_record(_metadata(db)[BUILD_PROVENANCE_KEY], "army")
    return {
        "army": _pin(army), "armyManifest": _pin(manifest), "publication": _pin(current),
        "buildSetId": record["buildSetId"],
        "buildInputs": build_input_fingerprints(root, unit_history=True),
        "recordedBuildInputs": record["manifest"]["inputs"],
        "recordedHistory": record["manifest"].get("history"),
    }


def _candidate(root: Path, run: Path, sources: dict, current: dict) -> tuple[dict, dict]:
    if "symbolInputs" not in sources:
        return {}, current
    handoff, aliases = load_publication_inputs(_verify_pin(sources["symbolInputs"]))
    # A fresh attempt preserves earlier diagnostics if preparation was interrupted.
    attempts = run / "review-attempts"
    attempts.mkdir(exist_ok=True)
    attempt = Path(tempfile.mkdtemp(prefix="symbols-", dir=attempts))
    candidate = attempt / "candidate"
    report = prepare_symbol_publication(handoff, candidate, font_aliases=aliases)
    manifest = candidate / "symbol-publication.json"
    # Compare the *promoted* projection, including reviewed compatibility aliases.
    # Do not change the original candidate consumed by the existing promotion tool.
    preview = attempt / "preview"
    shutil.copytree(candidate / "static", preview)
    _aliases(root / POLICY, report, preview)
    if _tree(preview) != report["publishedSha256ByPath"]:
        raise ValueError("Alias-expanded preview does not match the publication manifest")
    preview_manifest = write_source_plan(attempt / "publication-preview.json", report)
    _verify(preview, preview_manifest)
    return {
        "manifest": _pin(manifest),
        "evidence": _pin(candidate / "candidate-evidence.json"),
        "preview": _pin(preview_manifest),
        "assetComparison": _comparison_inventory(current, report),
        "publicationChanged": current != report,
    }, report


def verify_review_inputs(root: Path, path: Path) -> dict:
    review = _load(path)
    if review["formatVersion"] != 1 or review["run"] != path.parent.name:
        raise ValueError("Unsupported or disconnected prepared update")
    verified_sources(_verify_pin(review["sources"]))
    _check_history_state(root, review, applying=(path.parent / "approval.json").exists())
    _verify_pin(review["armyDiff"])
    check_clarification_reconciliation(root, path.parent, review)
    check_anomaly_reconciliation(root, path.parent, review)
    check_loadout_reconciliation(
        root, path.parent, review, applying=(path.parent / "approval.json").exists(),
    )
    check_peripheral_reconciliation(
        root, path.parent, review, applying=(path.parent / "approval.json").exists(),
    )
    if review["symbols"]:
        symbol = review["symbols"]
        manifest = _verify_pin(symbol["manifest"])
        _verify_pin(symbol["evidence"])
        if _tree(manifest.parent / "static") != _load(manifest)["publishedSha256ByPath"]:
            raise ValueError("Prepared candidate assets changed")
        preview = _verify_pin(symbol["preview"])
        _verify(preview.parent / "preview", preview)
    return review


def verify_review(root: Path, path: Path) -> dict:
    review = verify_review_inputs(root, path)
    if _baseline(root) != review["baseline"]:
        raise ValueError("Update baseline or maintained build inputs changed; prepare a new run")
    if review["status"] == "no-change":
        validate_database_set(root / "data/generated", require_complete=True)
    return review


def prepare_review(root: Path, run: Path) -> Path:
    output = run / "prepared.json"
    if output.exists():
        verify_review(root, output)
        print("Prepared review: reused verified outputs", flush=True)
        return output
    source_path = run / "sources.json"
    sources = verified_sources(source_path)
    baseline = _baseline(root)
    army = _verify_pin(sources["army"])
    manifest = _verify_pin(sources["armyManifest"])
    army_sha = sources["army"]["sha256"]
    army_changed = army_sha != baseline["army"]["sha256"]
    diff = compare_snapshots(
        _verify_pin(baseline["army"]), _verify_pin(baseline["armyManifest"]), army, manifest,
    )
    diff_path = write_source_plan(run / "army-diff.json", diff)
    current = _load(_verify_pin(baseline["publication"]))
    symbols, publication = _candidate(root, run, sources, current)
    history = _history(root, army_sha)
    history_candidate = (
        _history_candidate(root, run, sources)
        if not history["acceptedEndpoint"] and "inputs" in history else {}
    )
    blockers = []
    if publication["sourceSnapshot"]["armyArtifact"]["sha256"] != army_sha:
        blockers.append("Symbol publication must be prepared for the selected Army archive.")
    if not history["acceptedEndpoint"] and not history_candidate:
        blockers.append("Selected Army must be an accepted direct N5 history endpoint.")
    reconciliation = (
        prepare_loadout_reconciliation(root, run, baseline, sources) if army_changed else {}
    )
    peripherals = prepare_peripheral_reconciliation(root, run, baseline, sources)
    if peripherals and peripherals["candidate"] is None:
        blockers.append("Peripheral reconciliation: " + peripherals["blocker"])
    clarifications = (
        prepare_clarification_reconciliation(root, run, baseline, sources) if army_changed else {}
    )
    anomalies = (
        prepare_anomaly_reconciliation(root, run, baseline, sources) if army_changed else {}
    )
    if army_changed:
        if reconciliation["candidate"] is None:
            blockers.append("Loadout corrections have unresolved reconciliation findings.")
        if clarifications["requiresReview"]:
            blockers.append(
                "Official source clarification review required: "
                + ", ".join(clarifications["requiresReview"])
            )
        blockers.extend(anomalies["blockers"])
    # No-change is scoped to the explicitly selected sources. An omitted upstream
    # acquisition is not proof that remote source bytes are unchanged.
    maintained_changes = sorted(
        name for name in baseline["buildInputs"].keys() | baseline["recordedBuildInputs"].keys()
        if baseline["buildInputs"].get(name) != baseline["recordedBuildInputs"].get(name)
    )
    needs_build = (
        army_changed or symbols.get("publicationChanged", False) or bool(maintained_changes)
        or bool(history_candidate) or history.get("inputs") != baseline["recordedHistory"]
        or bool(peripherals.get("candidate"))
    )
    if not needs_build and not blockers:
        validate_database_set(root / "data/generated", require_complete=True)
    review = {
        "formatVersion": 1, "run": run.name,
        "sources": _pin(source_path), "baseline": baseline,
        "armySha256": army_sha, "armyChanged": army_changed,
        "armyDiff": _pin(diff_path), "armyChangeCounts": diff["changeCounts"],
        "effectiveReferenceCounts": diff["effectiveReferenceCounts"],
        "symbols": symbols, "history": history, "historyCandidate": history_candidate,
        "loadoutReconciliation": reconciliation,
        "peripheralReconciliation": peripherals,
        "clarificationReconciliation": clarifications,
        "anomalyReconciliation": anomalies,
        "blockers": blockers,
        "maintainedInputChanges": maintained_changes, "requiresBuild": needs_build,
        "status": "blocked" if blockers else ("review-required" if needs_build else "no-change"),
    }
    if _baseline(root) != baseline:
        raise ValueError("Update baseline changed during preparation")
    if verified_sources(source_path) != sources:
        raise ValueError("Source handoff changed during preparation")
    _check_history_state(root, review)
    check_clarification_reconciliation(root, run, review)
    check_anomaly_reconciliation(root, run, review)
    check_peripheral_reconciliation(root, run, review)
    return write_source_plan(output, review)


def _runtime_hashes(directory: Path) -> dict[str, str]:
    return {name: _pin(directory / name)["sha256"] for name in sorted(COMPLETE_RUNTIME_FILES)}


def _validate_runtime(root: Path, directory: Path, expected_set: str) -> dict:
    result = validate_database_set(directory, require_complete=True)
    if result["buildProvenance"]["buildSetId"] != expected_set:
        raise ValueError("Runtime set differs from the reviewed build inputs")
    validate_database_symbol_provenance(directory / "army.db", root / MANIFEST)
    return result


def _check_apply_inputs(root: Path, run: Path, review: dict) -> None:
    actual = build_input_fingerprints(root, unit_history=True)
    expected = dict(review["baseline"]["buildInputs"])
    for path, candidate in (
        (CAPABILITIES, check_loadout_reconciliation(root, run, review, applying=True)),
        (PERIPHERALS, check_peripheral_reconciliation(root, run, review, applying=True)),
    ):
        if candidate is not None and actual.get(path.as_posix()) == candidate["sha256"]:
            expected[path.as_posix()] = candidate["sha256"]
    if {k: v for k, v in actual.items() if k != MANIFEST} != {
        k: v for k, v in expected.items() if k != MANIFEST
    }:
        raise ValueError("Maintained inputs changed since review")
    _check_history_state(root, review, applying=True)


def _promotion_journal(run: Path, review: dict) -> dict | None:
    path = run / "promotion/transaction.json"
    if not path.exists():
        return None
    journal = _load(path)
    symbol = review["symbols"]
    if (not symbol.get("publicationChanged")
            or journal["previousManifestSha256"] != review["baseline"]["publication"]["sha256"]
            or journal["candidateManifestSha256"] != symbol["manifest"]["sha256"]
            or journal["candidateEvidenceSha256"] != symbol["evidence"]["sha256"]):
        raise ValueError("Promotion transaction does not belong to the reviewed candidate")
    return journal


def _recover_interrupted_publication(root: Path, run: Path, review: dict) -> None:
    # A lost process may have moved the current manifest away. Restore it
    # before the maintained-input fingerprint reader tries to open it.
    journal = _promotion_journal(run, review)
    if journal is not None and journal["status"] in {"applying", "recovery-required"}:
        recover_publication(root, run / "promotion")


def _apply_publication(root: Path, run: Path, review: dict, sources: dict) -> None:
    baseline = review["baseline"]["publication"]["sha256"]
    symbol = review["symbols"]
    if not symbol.get("publicationChanged"):
        _verify_pin(review["baseline"]["publication"])
        _verify(root / STATIC, root / MANIFEST)
        return
    transaction = run / "promotion"
    preview = _load(_verify_pin(symbol["preview"]))
    if transaction.exists():
        journal = _promotion_journal(run, review)
        if journal is not None:
            if journal["status"] == "promoted":
                if (_pin(root / MANIFEST)["sha256"] != journal["promotedManifestSha256"]
                        or _verify(root / STATIC, root / MANIFEST) != preview):
                    raise ValueError("Promoted publication changed after approval")
                return
            if journal["status"] in {"applying", "recovery-required"}:
                recover_publication(root, transaction)
            elif journal["status"] != "rolled-back":
                raise ValueError("Unsupported promotion transaction status")
        # Preserve failed attempts, using the producer's existing recovery procedure.
        _verify_pin(review["baseline"]["publication"])
        _verify(root / STATIC, root / MANIFEST)
        retained = Path(tempfile.mkdtemp(prefix="failed-promotion-", dir=run))
        transaction.rename(retained / "transaction")
    candidate = _verify_pin(symbol["manifest"]).parent
    promote_publication(
        candidate, _verify_pin(sources["symbolInputs"]), transaction, root=root,
        expected_current_sha256=baseline,
        expected_candidate_sha256=symbol["manifest"]["sha256"], expected_promoted=preview,
    )
    if _verify(root / STATIC, root / MANIFEST) != preview:
        raise ValueError("Installed symbol publication differs from reviewed preview")


def _copy_history_input(pin: dict, destination: Path) -> None:
    source = _verify_pin(pin)
    if destination.exists():
        if _pin(destination)["sha256"] != pin["sha256"]:
            raise ValueError(f"Existing history artifact differs: {destination}")
        return
    destination.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=destination.parent, delete=False) as handle:
        pending = Path(handle.name)
    try:
        shutil.copyfile(source, pending)
        if _pin(pending)["sha256"] != pin["sha256"]:
            raise ValueError("History artifact changed during transfer")
        os.link(pending, destination)
    finally:
        pending.unlink(missing_ok=True)


def _apply_history(root: Path, review: dict) -> None:
    candidate = review.get("historyCandidate", {})
    if not candidate:
        return
    _check_history_state(root, review, applying=True)
    result = _verified_history_candidate(candidate, review["armySha256"])
    directory = root / "local/data/history"
    selected = candidate["selection"]
    archive, database = history_inputs(directory, selected)
    receipt = archive.with_suffix(".acceptance.json")
    for pin, path in ((result["archive"], archive), (result["database"], database),
                      (result["receipt"], receipt)):
        _copy_history_input(pin, path)
    reports = directory / "reports" / selected["archiveSha256"]
    for pin in result["reports"].values():
        _copy_history_input(pin, reports / Path(pin["path"]).name)
    if history_selection(directory) != selected:
        # Existing immutable corpus files remain available for Git-based rollback.
        target = root / HISTORY_SELECTION
        with tempfile.NamedTemporaryFile(
            mode="w", encoding="utf-8", newline="\n", dir=target.parent, delete=False,
        ) as handle:
            pending = Path(handle.name)
            json.dump({"formatVersion": 1, **selected}, handle, indent=2, sort_keys=True)
            handle.write("\n")
        try:
            _check_history_state(root, review, applying=True)
            os.replace(pending, target)
        finally:
            pending.unlink(missing_ok=True)
    _check_history_state(root, review, applying=True)
    if _pin(receipt)["sha256"] != selected["receiptSha256"]:
        raise ValueError("Selected history receipt differs")


def _build_runtime(root: Path, directory: Path, army: Path, manifest: Path) -> None:
    args = build_parser().parse_args([
        "build", str(army), "--snapshot-manifest", str(manifest),
        "--db-dir", str(directory), "--compact",
    ])
    build_database_set(args, _build_army, root=root)


def _install_runtime(staged: Path, target: Path, before: dict, after: dict) -> None:
    # Individual files are atomically replaced; resume permits only old/new bytes.
    for name, digest in _runtime_hashes(target).items():
        if digest not in (before[name], after[name]):
            raise ValueError(f"Runtime file changed outside this update: {name}")
    for name in sorted(COMPLETE_RUNTIME_FILES):
        destination = target / name
        if _pin(destination)["sha256"] == after[name]:
            continue
        with tempfile.NamedTemporaryFile(prefix=".update-", dir=staged, delete=False) as file:
            pending = Path(file.name)
        try:
            shutil.copyfile(staged / name, pending)
            if _pin(pending)["sha256"] != after[name]:
                raise ValueError(f"Staged runtime bytes changed: {name}")
            os.replace(pending, destination)
        finally:
            pending.unlink(missing_ok=True)


def verify_applied(root: Path, run: Path) -> dict:
    receipt = _load(run / "applied.json")
    _verify_pin(receipt["approval"])
    review = _load(_verify_pin(receipt["review"]))
    check_clarification_reconciliation(root, run, review)
    check_anomaly_reconciliation(root, run, review)
    verify_anomaly_materialization(root / "data/generated/army.db", review)
    if review.get("historyCandidate"):
        _check_history_state(root, review, applying=True)
    check_loadout_reconciliation(root, run, review, applying=True, installed=True)
    check_peripheral_reconciliation(root, run, review, applying=True, installed=True)
    verify_peripheral_materialization(root, root / "data/generated/army.db", review)
    _verify_pin(receipt["publication"])
    _verify(root / STATIC, root / MANIFEST)
    if _runtime_hashes(root / "data/generated") != receipt["runtimeSha256"]:
        raise ValueError("Applied runtime files changed")
    return receipt


def apply_review(root: Path, run: Path, approved_sha256: str) -> Path:
    """Apply only an explicitly reviewed run; retry the same approval after interruption."""
    path = run / "prepared.json"
    review_pin = _pin(path)
    if review_pin["sha256"] != approved_sha256:
        raise ValueError("Approved review SHA-256 does not match prepared.json")
    approval = run / "approval.json"
    output = run / "applied.json"
    target = root / "data/generated"
    if approval.exists():
        intent = _load(approval)
        if intent["formatVersion"] != 1 or intent["review"] != review_pin:
            raise ValueError("Existing application approval differs from this review")
        if output.exists():
            verify_applied(root, run)
            return output
        review = verify_review_inputs(root, path)
    else:
        review = verify_review(root, path)
        if review["blockers"]:
            raise ValueError("Prepared update is blocked: " + "; ".join(review["blockers"]))
        intent = {
            "formatVersion": 1, "review": review_pin, "runtimeBefore": _runtime_hashes(target),
        }
        write_source_plan(approval, intent)
    if review["blockers"]:
        raise ValueError("Prepared update is blocked: " + "; ".join(review["blockers"]))
    sources = verified_sources(_verify_pin(review["sources"]))
    _recover_interrupted_publication(root, run, review)
    _check_apply_inputs(root, run, review)
    stage_record = run / "runtime-build.json"
    staged = run / "runtime"
    before = intent["runtimeBefore"]
    if not stage_record.exists() and _runtime_hashes(target) != before:
        raise ValueError("Runtime files changed before the approved build was staged")
    if review["requiresBuild"]:
        _apply_publication(root, run, review, sources)
        _apply_history(root, review)
        apply_loadout_reconciliation(root, run, review)
        apply_peripheral_reconciliation(root, run, review)
        _check_apply_inputs(root, run, review)
        army, manifest = _verify_pin(sources["army"]), _verify_pin(sources["armyManifest"])
        build_manifest = collect_build_manifest(
            root, army, None, snapshot_manifest=manifest, history_root=root / "local/data/history",
        )
        expected_set = build_set_id(build_manifest)
        if not stage_record.exists():
            _build_runtime(root, staged, army, manifest)
            result = _validate_runtime(root, staged, expected_set)
            verify_peripheral_materialization(root, staged / "army.db", review)
            verify_anomaly_materialization(staged / "army.db", review)
            write_source_plan(stage_record, {
                "formatVersion": 1, "buildSetId": expected_set, "sha256": result["sha256"],
                "approval": _pin(approval),
            })
        stage = _load(stage_record)
        if (stage["formatVersion"] != 1 or stage["approval"] != _pin(approval)
                or stage["buildSetId"] != expected_set
                or _runtime_hashes(staged) != stage["sha256"]):
            raise ValueError("Staged runtime set changed since validation")
        _check_apply_inputs(root, run, review)
        check_loadout_reconciliation(root, run, review, applying=True, installed=True)
        check_peripheral_reconciliation(root, run, review, applying=True, installed=True)
        verify_peripheral_materialization(root, staged / "army.db", review)
        verify_anomaly_materialization(staged / "army.db", review)
        verify_review_inputs(root, path)
        _apply_publication(root, run, review, sources)
        _install_runtime(staged, target, before, stage["sha256"])
        result = _validate_runtime(root, target, expected_set)
        verify_peripheral_materialization(root, target / "army.db", review)
        verify_anomaly_materialization(target / "army.db", review)
        if result["sha256"] != stage["sha256"]:
            raise ValueError("Installed runtime files differ from the validated stage")
    else:
        _verify_pin(review["baseline"]["publication"])
        _verify(root / STATIC, root / MANIFEST)
        result = _validate_runtime(root, target, review["baseline"]["buildSetId"])
    return write_source_plan(output, {
        "formatVersion": 1, "run": run.name,
        "status": "applied" if review["requiresBuild"] else "no-change",
        "approval": _pin(approval), "review": review_pin,
        "publication": _pin(root / MANIFEST), "runtimeSha256": result["sha256"],
        "buildSetId": result["buildProvenance"]["buildSetId"],
    })


def _print_review(path: Path, review: dict, index: Path | None = None) -> None:
    print(json.dumps({
        "run": review["run"], "status": review["status"],
        "prepared": str(path), "preparedSha256": _pin(path)["sha256"],
        "armyChanged": review["armyChanged"], "armyChangeCounts": review["armyChangeCounts"],
        "symbolComparison": review["symbols"].get("assetComparison"),
        "publicationChanged": review["symbols"].get("publicationChanged"),
        "historyCandidate": review.get("historyCandidate", {}),
        "loadoutReconciliation": review.get("loadoutReconciliation", {}),
        "peripheralReconciliation": review.get("peripheralReconciliation", {}),
        "clarificationReconciliation": review.get("clarificationReconciliation", {}),
        "anomalyReconciliation": review.get("anomalyReconciliation", {}),
        "maintainedInputChanges": review["maintainedInputChanges"],
        "requiresBuild": review["requiresBuild"], "blockers": review["blockers"],
        **({"reviewIndex": str(index), "reviewSummary": summary(_load(index))}
           if index is not None else {}),
    }, indent=2, sort_keys=True), flush=True)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    prepare = commands.add_parser("prepare", help="Prepare sources and a review; do not publish")
    army = add_source_options(prepare)
    army.add_argument(
        "--recorded-army", action="store_true", help="Use the current runtime's source",
    )
    for name in ("resume", "status"):
        command = commands.add_parser(name)
        command.add_argument("--run", required=True)
    inspect = commands.add_parser("review", help="Show the verified material-change index")
    inspect.add_argument("--run", required=True)
    inspect.add_argument("--artwork", action="store_true", help="Create an offline SVG pair review")
    apply = commands.add_parser("apply", help="Apply the exact approved review")
    apply.add_argument("--run", required=True)
    apply.add_argument("--approve-sha256", required=True)
    args = parser.parse_args(argv)
    try:
        run = run_directory(ROOT, args.run)
        output = run / "prepared.json"
        approval = run / "approval.json"
        applied = run / "applied.json"
        if args.command == "apply" or (args.command == "resume" and approval.exists()):
            digest = (args.approve_sha256 if args.command == "apply"
                      else _load(approval)["review"]["sha256"])
            receipt = apply_review(ROOT, run, digest)
            print(json.dumps(_load(receipt), indent=2, sort_keys=True), flush=True)
            return 0
        if args.command == "review":
            if approval.exists():
                raise ValueError("Application has started; use status to inspect its state")
            review = verify_review(ROOT, output)
            index = write_review_index(run, review, _pin(output))
            _print_review(output, review, index)
            if args.artwork:
                document = _load(index)
                if not document["artwork"]["selected"]:
                    print("Symbols not selected; no artwork comparison.")
                else:
                    page = write_artwork_review(document, ROOT / STATIC, run)
                    print(f"Artwork review: {page}" if page else "No changed or removed artwork.")
            return 0
        if args.command == "status":
            if applied.exists():
                print(json.dumps(verify_applied(ROOT, run), indent=2, sort_keys=True))
                return 0
            if approval.exists():
                intent = _load(approval)
                _verify_pin(intent["review"])
                print(json.dumps({
                    "run": args.run, "status": "apply-incomplete",
                    "approvedSha256": intent["review"]["sha256"],
                    "runtimeStaged": (run / "runtime-build.json").exists(),
                }, indent=2))
                return 0
            if not output.exists():
                if (run / "sources.json").exists():
                    verified_sources(run / "sources.json")
                print(json.dumps({
                    "run": args.run,
                    "status": "sources-ready" if (run / "sources.json").exists() else (
                        "preparing" if (run / "settings.json").exists() else "not-started"
                    ),
                }))
                return 0
            _print_review(output, verify_review(ROOT, output))
            return 0
        if args.command == "prepare":
            if args.recorded_army:
                if args.army_root is not None or args.army_python is not None:
                    parser.error("--recorded-army does not use the Army producer")
                archive, _ = _recorded_source(ROOT)
                args.snapshot = archive.stem
                args.army_root = ROOT
            args.resume = False
            prepare_sources(args)
        elif not output.exists() and not (run / "sources.json").exists():
            prepare_sources(resume_source_options(run))
        output = prepare_review(ROOT, run)
        review = _load(output)
        index = write_review_index(run, review, _pin(output))
        _print_review(output, review, index)
        return 0
    except (
        OSError, ValueError, KeyError, TypeError, sqlite3.Error, subprocess.CalledProcessError,
    ) as exc:
        parser.exit(1, f"Update {args.command} refused: {exc}\n")


if __name__ == "__main__":
    raise SystemExit(main())
