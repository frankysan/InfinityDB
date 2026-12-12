"""P1.3 compact, snapshot-pinned runtime parity and guardrail tests."""
from __future__ import annotations

import json
from copy import deepcopy
from pathlib import Path
from typing import Any

import pytest

from infinity_db.web import create_app_from_database_set
from tools.runtime_semantic_baseline import (
    DEFAULT_BASELINE,
    BaselineError,
    _artifact_identity,
    capture,
    check,
    main,
    semantic_payload,
)
from tools.verify_checkout_server import DEFAULT_CHECKOUT_BASELINE

ROOT = Path(__file__).resolve().parents[1]


def _fake_app(environ: dict[str, Any], start_response: Any) -> list[bytes]:
    path = environ["PATH_INFO"]
    if path in {"/api/armies", "/api/new-armies"}:
        response = {
            "sourceSnapshot": {
                "armyDatabaseSha256": "a" * 64, "rulesDatabaseSha256": "b" * 64,
                "armyArchiveSha256": "c" * 64,
            },
            "items": [{"name": "Army", "id": 1}],
        }
        body = json.dumps(response).encode()
        content_type = "application/json"
    elif path == "/":
        body = b"<html><h1>InfinityDB</h1></html>"
        content_type = "text/html"
    else:
        body = b"not found"
        content_type = "text/plain"
    start_response(
        "200 OK" if path in {"/api/armies", "/api/new-armies", "/"} else "404 Not Found",
        [("Content-Type", content_type)],
    )
    return [body]


def test_immutable_source_hash_remains_in_semantic_digest() -> None:
    original = {
        "sourceSnapshot": {
            "armyDatabaseSha256": "a", "rulesDatabaseSha256": "b",
            "exportPairSha256": "c", "armyArchiveSha256": "source",
            "sourceDate": "2026-09-01",
        },
        "items": [{"id": "skill:camouflage", "citations": [{"sha256": "pdf"}]}],
    }
    updated = {
        "sourceSnapshot": {
            **original["sourceSnapshot"], "armyDatabaseSha256": "changed",
            "rulesDatabaseSha256": "changed", "exportPairSha256": "changed",
        },
        "items": deepcopy(original["items"]),
    }
    assert semantic_payload(original) == semantic_payload(updated)
    updated["sourceSnapshot"]["armyArchiveSha256"] = "different source"
    assert semantic_payload(original) != semantic_payload(updated)
    updated["sourceSnapshot"]["armyArchiveSha256"] = "source"
    updated["items"][0]["citations"][0]["sha256"] = "different pdf"
    assert semantic_payload(original) != semantic_payload(updated)


def test_capture_preserves_source_citations_and_html_markers() -> None:
    observed = capture(_fake_app, paths=("/api/armies", "/"))
    assert [row["kind"] for row in observed["probes"]] == ["json", "html"]
    assert len(observed["probes"][0]["semanticSha256"]) == 64
    assert observed["probes"][1]["markers"] == ["<html"]
    assert "semanticSha256" not in observed["probes"][1]


def test_guard_fails_on_response_mismatch_even_if_artifact_bytes_change() -> None:
    captured = capture(_fake_app, paths=("/api/armies", "/"),
                       artifacts={"armyDbSha256": "a"})
    same_semantics = {
        **captured, "artifacts": {"armyDbSha256": "changed"},
    }
    assert check(captured, same_semantics) == 2
    with pytest.raises(BaselineError, match="artifact hashes differ"):
        check(captured, same_semantics, identical_artifacts=True)
    mismatched = json.loads(json.dumps(same_semantics))
    mismatched["probes"][0]["semanticSha256"] = "0" * 64
    with pytest.raises(BaselineError, match="/api/armies"):
        check(captured, mismatched)
    mismatched = json.loads(json.dumps(same_semantics))
    mismatched["probes"][1]["markers"] = []
    with pytest.raises(BaselineError, match="runtime responses differ"):
        check(captured, mismatched)


def test_alias_allows_an_explicitly_migrated_route_but_not_an_unpinned_path() -> None:
    source = capture(_fake_app, paths=("/api/armies",))
    migrated = capture(
        _fake_app, paths=("/api/armies",),
        route_aliases={"/api/armies": "/api/new-armies"},
    )
    assert check(source, migrated) == 1
    with pytest.raises(BaselineError, match="pinned baseline request"):
        capture(_fake_app, paths=("/api/armies",),
                route_aliases={"/api/unknown": "/api/new-armies"})


def test_guard_rejects_duplicate_or_missing_requests() -> None:
    expected = capture(_fake_app, paths=("/api/armies", "/"))
    duplicate = json.loads(json.dumps(expected))
    duplicate["probes"].append(duplicate["probes"][0])
    with pytest.raises(BaselineError, match="Duplicate baseline paths"):
        check(duplicate, expected)
    shortened = capture(_fake_app, paths=("/api/armies",))
    with pytest.raises(BaselineError, match="Probe paths differ"):
        check(expected, shortened)


def test_reviewed_p1_to_v12_baseline_migration_changes_only_approved_routes() -> None:
    old = json.loads(DEFAULT_BASELINE.read_text(encoding="utf-8"))
    current = json.loads(
        (ROOT / "tests/fixtures/runtime-semantic-baseline-v1.2.json")
        .read_text(encoding="utf-8")
    )
    old_rows = {row["path"]: row for row in old["probes"]}
    new_rows = {row["path"]: row for row in current["probes"]}
    assert old_rows.keys() == new_rows.keys()
    # Historical P1 evidence remains intact. This exact scope pins the known
    # catalogue, Repeater, ITS revision-list and approved JS route migrations;
    # unrelated routes must retain their original P1 semantic identity.
    assert {
        path for path, row in old_rows.items() if row != new_rows[path]
    } == {
        "/api/skills",
        "/api/equipment",
        "/api/scenarios",
        "/api/scenarios?collection=its-18&revision=2026.09.01",
        "/api/weapons/akrylat-kanone",
        "/static/api.js",
    }
    assert old_rows["/static/api.js"]["markers"] == [
        'getJson("/static/restrictions-reference.json"'
    ]
    assert new_rows["/static/api.js"]["markers"] == [
        'getJson("/api/restrictions/chart"'
    ]


def test_reviewed_its_release_baseline_changes_only_affected_routes() -> None:
    earlier = json.loads(
        (ROOT / "tests/fixtures/runtime-semantic-baseline-v1.2-current.json")
        .read_text(encoding="utf-8")
    )
    release = json.loads(
        (ROOT / "tests/fixtures/runtime-semantic-baseline-v1.2-release.json")
        .read_text(encoding="utf-8")
    )
    old_rows = {row["path"]: row for row in earlier["probes"]}
    new_rows = {row["path"]: row for row in release["probes"]}
    assert old_rows.keys() == new_rows.keys()
    assert {path for path in old_rows if old_rows[path] != new_rows[path]} == {
        "/api/skills",
        "/api/scenarios",
        "/api/scenarios?collection=its-18",
        "/api/scenarios/battleground?army_points=300&collection=its-18",
    }


def test_v121_baseline_preserves_routes_and_pins_reviewed_update_scope() -> None:
    earlier = json.loads(
        (ROOT / "tests/fixtures/runtime-semantic-baseline-v1.2-release.json")
        .read_text(encoding="utf-8")
    )
    current = json.loads(
        (ROOT / "tests/fixtures/runtime-semantic-baseline-v1.2.1.json")
        .read_text(encoding="utf-8")
    )
    old_rows = {row["path"]: row for row in earlier["probes"]}
    new_rows = {row["path"]: row for row in current["probes"]}
    assert old_rows.keys() == new_rows.keys()
    assert {path for path in old_rows if old_rows[path] != new_rows[path]} == {
        "/api/armies",
        "/api/units?limit=5&extended=1",
        "/api/skills",
        "/api/equipment",
        "/api/weapons",
        "/api/fireteams",
        "/api/deployed-objects",
        "/api/scenarios",
        "/api/scenarios?collection=its-18",
        "/api/scenarios/domination?army_points=300",
        "/api/scenarios/battleground?army_points=300&collection=its-18",
        "/api/weapons/akrylat-kanone",
        "/api/variant-usage?record_id=skill%3Aberserk",
        "/api/variant-usage?record_id=equipment%3Aalbedo",
    }


def test_v122_baseline_changes_only_reviewed_routes() -> None:
    earlier = json.loads(
        (ROOT / "tests/fixtures/runtime-semantic-baseline-v1.2.1.json")
        .read_text(encoding="utf-8")
    )
    current = json.loads(
        (ROOT / "tests/fixtures/runtime-semantic-baseline-v1.2.2.json")
        .read_text(encoding="utf-8")
    )
    old_rows = {row["path"]: row for row in earlier["probes"]}
    new_rows = {row["path"]: row for row in current["probes"]}
    assert old_rows.keys() == new_rows.keys()
    assert {path for path in old_rows if old_rows[path] != new_rows[path]} == {
        "/api/scenarios/battleground/map.svg?army_points=300&collection=its-18",
        "/api/units?limit=5&extended=1",
        "/api/skills",
    }


def test_v130_unit_detail_preserves_v122_current_semantics() -> None:
    from tools.runtime_semantic_baseline import _digest, _json

    earlier = json.loads(
        (ROOT / "tests/fixtures/runtime-semantic-baseline-v1.2.2.json")
        .read_text(encoding="utf-8")
    )
    path = "/api/units/112-emergency-service"
    pinned = next(row for row in earlier["probes"] if row["path"] == path)
    app = create_app_from_database_set(ROOT / "data/generated")
    detail = _json(app, path)
    assert "historical_contexts" in detail
    assert all("official_army_links" in army for army in detail["armies"])
    assert any(army["official_army_links"] for army in detail["armies"])
    observed = _digest(semantic_payload(detail))
    detail.pop("historical_contexts")
    for profile in detail["general_profiles"]:
        profile.pop("history", None)
    for army in detail["armies"]:
        army.pop("history", None)
        army.pop("official_army_links")
    assert _digest(semantic_payload(detail)) == pinned["semanticSha256"]
    current = json.loads(
        (ROOT / "tests/fixtures/runtime-semantic-baseline-v1.3.0.json")
        .read_text(encoding="utf-8")
    )
    old_rows = {row["path"]: row for row in earlier["probes"]}
    new_rows = {row["path"]: row for row in current["probes"]}
    assert old_rows.keys() == new_rows.keys()
    scenario_path = "/api/scenarios/battleground?army_points=300&collection=its-18"
    scenario = _json(app, scenario_path)
    # Catalog comparisons are independently checked in the current full baseline.
    # Preserve the exact pre-comparison mission and season-rule contract.
    assert scenario.pop("comparisons")
    scenario_digest = _digest(semantic_payload(scenario))
    assert scenario.pop("season_rules")
    assert _digest(semantic_payload(scenario)) == old_rows[scenario_path]["semanticSha256"]
    assert observed == new_rows[path]["semanticSha256"]
    assert scenario_digest == new_rows[scenario_path]["semanticSha256"]
    assert {key for key in old_rows if old_rows[key] != new_rows[key]} == {
        path, scenario_path,
        # Manual acceptance: scenario usage counts, reference-only Equipment
        # ownership/aliases, and official/community glossary definitions.
        "/api/skills",
        "/api/equipment",
        "/api/glossary",
    }


def test_released_data_matches_pinned_current_its_semantic_baseline() -> None:
    assert DEFAULT_CHECKOUT_BASELINE != DEFAULT_BASELINE
    fixture = json.loads(DEFAULT_CHECKOUT_BASELINE.read_text(encoding="utf-8"))
    paths = {probe["path"] for probe in fixture["probes"]}
    previous = json.loads(
        (ROOT / "tests/fixtures/runtime-semantic-baseline-v1.3.0.json").read_text(encoding="utf-8")
    )
    released = json.loads(
        (ROOT / "tests/fixtures/runtime-semantic-baseline-v1.3.1.json").read_text(encoding="utf-8")
    )
    old_probes = {row["path"]: row for row in previous["probes"]}
    released_probes = {row["path"]: row for row in released["probes"]}
    new_probes = {row["path"]: row for row in fixture["probes"]}
    assert old_probes.keys() == released_probes.keys() == new_probes.keys()
    assert {path for path in old_probes if old_probes[path] != released_probes[path]} == {
        "/api/fireteams", "/api/glossary", "/api/scenarios?collection=its-18",
    }
    # Reviewed v1.4 development changes: ITS 16 and Survival Horror,
    # contextual Scenario Skills, shared Specialists, catalog comparisons,
    # and additive Weapon trait previews. All other probes remain exact.
    assert {path for path in released_probes if released_probes[path] != new_probes[path]} == {
        "/api/skills",
        "/api/scenarios",
        "/api/scenarios?collection=its-18",
        "/api/scenarios/domination?army_points=300",
        "/api/scenarios/battleground?army_points=300&collection=its-18",
        "/api/skills/aerial",
        "/api/equipment/360o-visor",
        "/api/weapons/akrylat-kanone",
    }
    assert len(paths) == 41
    assert "/api/scenarios?collection=its-18" in paths
    assert not any("revision=2026.09.01" in path for path in paths)
    army = ROOT / "data/generated/army.db"
    rules = ROOT / "data/generated/rules_n5.db"
    app = create_app_from_database_set(ROOT / "data/generated")
    observed = capture(
        app,
        paths=tuple(row["path"] for row in fixture["probes"]),
        artifacts=_artifact_identity(army, rules),
    )
    assert check(fixture, observed) == len(fixture["probes"])


@pytest.mark.parametrize("arguments", (
    ("--check", "--army-db", "army.db"),
    ("--check", "--rules-db", "rules_n5.db"),
    ("--capture",),
))
def test_baseline_directory_selection_rejects_mixed_or_capture_modes(
    arguments: tuple[str, ...], tmp_path: Path,
) -> None:
    with pytest.raises(SystemExit) as exc:
        main([*arguments, "--db-dir", str(tmp_path / "selected")])
    assert exc.value.code == 2
    assert not list(tmp_path.iterdir())


def test_baseline_directory_selection_fails_before_falling_back_to_release(
    tmp_path: Path, capsys: pytest.CaptureFixture[str],
) -> None:
    selected = tmp_path / "missing"
    with pytest.raises(SystemExit) as exc:
        main(["--check", "--db-dir", str(selected)])
    assert exc.value.code == 1
    assert "Runtime baseline BLOCKED: Database-set directory does not exist" in (
        capsys.readouterr().err
    )
    assert not selected.exists()
