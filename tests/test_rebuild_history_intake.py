"""Routine history rebuild preserves prior identity policy and report lineage."""

from __future__ import annotations

import copy
import json
import sqlite3
from contextlib import closing

import pytest
from test_army_history_database import fixture as database_fixture
from test_army_history_source import fixture, write_archive

from infinity_db.army_history_source import read_history
from tools.research import build_army_history_database as builder
from tools.research import rebuild_history_intake as rebuild
from tools.research.review_army_history_identities import review_identities


def identity(unit=1, *, status="reviewedSeparateArmyIdentity", faction=101):
    return {
        "unitId": unit, "status": status, "disposition": "keepDistinctNumericId",
        "reasons": ["slugSharedByMultipleIds"],
        "slugEvidence": [{"slug": "unit", "occurrences": [{
            "factionId": faction, "canonical": faction, "idArmy": unit,
            "factions": [faction], "observationIndices": [0], "date": "2026-09-03",
        }]}],
    }


def test_identity_delta_ignores_repeated_observation_and_detects_reopened_decisions():
    original = identity()
    repeated = copy.deepcopy(original)
    repeated["slugEvidence"][0]["occurrences"][0]["observationIndices"].append(99)
    result = rebuild.identity_delta([original], [repeated])
    assert result["retainedReviewedUnitIds"] == [1]
    assert not result["findings"]
    changed = identity(status="review", faction=102)
    changed["disposition"] = None
    new = identity(2, status="review")
    result = rebuild.identity_delta([original], [changed, new])
    assert [finding["kind"] for finding in result["findings"]] == [
        "reviewed-identity-changed", "new-or-changed-ambiguity",
    ]
    assert result["newUnitIds"] == [2]
    assert not result["retainedReviewedUnitIds"]
    with pytest.raises(ValueError, match="lost previous"):
        rebuild.identity_delta([original], [])


def test_existing_ambiguity_scope_change_requires_review():
    original = identity(status="review")
    assert not rebuild.identity_delta([original], [original])["findings"]
    updated = identity(status="review", faction=102)
    assert rebuild.identity_delta([original], [updated])["findings"][0]["kind"] == (
        "new-or-changed-ambiguity"
    )


def test_identity_review_helper_reads_exact_source_observations(tmp_path):
    index, members, _ = fixture()
    archive = tmp_path / "history.zip"
    source = read_history(archive, write_archive(archive, index, members))
    report = review_identities(source, {1, 2, 999})
    assert report["archiveSha256"] == source.sha256
    assert report["units"][1]
    assert report["units"][2]
    assert report["units"][999] == []
    assert report["units"][2][0]["occurrences"][0]["observationIndices"]


def test_regenerated_report_pins_and_database_metadata(tmp_path):
    source, reports = database_fixture()
    selection = {}
    pilot_sha = None
    membership_sha = None
    for key, (name, version, _) in builder.REPORTS.items():
        report = reports[key]
        report["archiveSha256"] = source.sha256
        if version is not None:
            report["formatVersion"] = version
        if key not in {"characterization", "identityReview"}:
            report["edition"] = "n5"
        if key in {"consolidation", "membership", "catalogs"}:
            report["pilotSha256"] = pilot_sha
        if key == "loadouts":
            report["membershipSha256"] = membership_sha
        path = tmp_path / "reports" / name
        path.parent.mkdir(exist_ok=True)
        path.write_text(json.dumps(report), encoding="utf-8")
        sha = rebuild._pin(path)["sha256"]
        selection[key] = (name, version, sha)
        if key == "pilot":
            pilot_sha = sha
        if key == "membership":
            membership_sha = sha
    loaded = builder.selected_reports(tmp_path, source, selection=selection)
    output = tmp_path / "generated/history.db"
    assert builder.write_database(
        output, source, loaded, selection=selection, receipt_sha256="new-receipt",
    )["comparisons"] == 1
    with closing(sqlite3.connect(output)) as db:
        assert json.loads(db.execute(
            "SELECT body FROM metadata WHERE key='receiptSha256'",
        ).fetchone()[0]) == "new-receipt"
        assert dict(db.execute("SELECT report_id,sha256 FROM source_report")) == {
            key: pin for key, (_, _, pin) in selection.items()
        }
    with pytest.raises(FileExistsError):
        builder.write_database(output, source, loaded, selection=selection)
    path = tmp_path / "reports" / selection["pilot"][0]
    path.write_bytes(path.read_bytes() + b" ")
    with pytest.raises(ValueError, match="SHA-256 differs"):
        builder.selected_reports(tmp_path, source, selection=selection)


def test_apply_history_selection_is_resumable_and_retains_base(tmp_path, monkeypatch):
    from tools.data import update

    root = tmp_path
    history = root / "local/data/history"
    directory = root / "candidate"
    directory.mkdir()
    army = directory / "army.zip"
    army.write_bytes(b"new Army")
    army_pin = update._pin(army)
    old_snapshot = "a" * 64

    def corpus(label, snapshot):
        archive = directory / f"{label}.zip"
        archive.write_bytes(label.encode())
        receipt = archive.with_suffix(".acceptance.json")
        receipt.write_bytes(f"{label} receipt".encode())
        database = directory / f"{label}.db"
        with closing(sqlite3.connect(database)) as db, db:
            db.execute("CREATE TABLE metadata(key TEXT,body TEXT)")
            db.execute("INSERT INTO metadata VALUES (?,?)", (
                "sourceScope",
                json.dumps({"directSnapshots": [{"edition": "n5", "archiveSha256": snapshot}]}),
            ))
        files = {key: update._pin(path) for key, path in (
            ("archive", archive), ("receipt", receipt), ("database", database),
        )}
        selection = {f"{key}Sha256": pin["sha256"] for key, pin in files.items()}
        return files, selection

    base, base_selection = corpus("base", old_snapshot)
    incoming, selected = corpus("incoming", army_pin["sha256"])
    archive, database = update.history_inputs(history, base_selection)
    for pin, path in ((base["archive"], archive), (base["database"], database),
                      (base["receipt"], archive.with_suffix(".acceptance.json"))):
        update._copy_history_input(pin, path)
    selector = root / update.HISTORY_SELECTION
    update.write_source_plan(selector, {"formatVersion": 1, **base_selection})

    manifest = directory / "army.json"
    manifest.write_bytes(b"manifest")
    report = directory / "report.json"
    report.write_bytes(b"report")
    intake = directory / "intake.json"
    update.write_source_plan(intake, {
        "baseArchive": update._pin(archive),
        "baseReceipt": update._pin(archive.with_suffix(".acceptance.json")),
        "army": army_pin, "armyManifest": update._pin(manifest),
        "archive": incoming["archive"], "receipt": incoming["receipt"],
        "newAmbiguousGroups": [], "expandedAmbiguousGroups": [],
    })
    rebuild_path = directory / "rebuild.json"
    update.write_source_plan(rebuild_path, {
        **incoming, "army": army_pin, "intake": update._pin(intake),
        "baseDatabase": update._pin(database), "reports": {"pilot": update._pin(report)},
        "status": "review-required", "identityDelta": {},
    })
    review = {
        "armySha256": army_pin["sha256"],
        "history": update._history(root, army_pin["sha256"]),
        "historyCandidate": {
            "rebuild": update._pin(rebuild_path), "baseSelection": base_selection,
            "selection": selected, "identityDelta": {},
            "newAmbiguousGroups": [], "expandedAmbiguousGroups": [],
        },
    }
    assert not review["history"]["acceptedEndpoint"]
    copy_input = update._copy_history_input

    def interrupt(pin, destination):
        if destination.suffix == ".db":
            raise OSError("interrupted transfer")
        copy_input(pin, destination)

    with monkeypatch.context() as patch:
        patch.setattr(update, "_copy_history_input", interrupt)
        with pytest.raises(OSError, match="interrupted"):
            update._apply_history(root, review)
    assert update.history_selection(history) == base_selection
    update._apply_history(root, review)
    assert update.history_selection(history) == selected
    assert update._history(root, army_pin["sha256"])["acceptedEndpoint"]
    assert archive.exists() and database.exists()
    update._apply_history(root, review)
    with pytest.raises(ValueError, match="History selection changed"):
        update._check_history_state(root, review)
    report.write_bytes(b"changed")
    with pytest.raises(ValueError, match="changed"):
        update._apply_history(root, review)
