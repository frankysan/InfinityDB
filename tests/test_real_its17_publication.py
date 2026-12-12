"""Real ITS 17/18 runtime selection, identity isolation, and presentation readiness."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from infinity_db.database_set import COMPLETE_RUNTIME_FILES, validate_database_set
from infinity_db.web import create_app_from_database_set
from tools.browser_wsgi_transport import route_browser_page, wsgi_response

ROOT = Path(__file__).resolve().parents[1]
GENERATED = ROOT / "data/generated"


@pytest.fixture(scope="module")
def published_app():
    return create_app_from_database_set(GENERATED)


def get(app, url: str):
    status, headers, body = wsgi_response(app, "https://seasons.test" + url)
    return status, dict(headers), body


def get_json(app, url: str) -> dict:
    status, _, body = get(app, url)
    assert status == 200, (status, url, body[:500])
    return json.loads(body)


def test_both_seasons_are_required_and_registered(published_app) -> None:
    report = validate_database_set(GENERATED, require_complete=True)
    assert report["layout"] == "v24-six-file"
    assert set(report["sha256"]) == COMPLETE_RUNTIME_FILES == {
        "army.db", "rules_n5.db", "its_16.db", "its_17.db", "its_18.db", "casual_scenarios.db",
    }
    assert {key: value["revision"] for key, value in report["seasons"].items()} == {
        "its-16": "0.2",
        "its-17": "0.2",
        "its-18": "2026.09.11",
        "casual-scenarios": "2026.10.29",
    }
    assert report["seasons"]["its-17"]["sharedScenarioLibrary"]["id"] == "its17-scenarios"


def test_both_season_catalogs_and_revisions_fail_closed(published_app) -> None:
    app = published_app
    core = get_json(app, "/api/scenarios")
    assert len(core["items"]) == 4
    assert {
        (x["id"], x["scenario_count"]) for x in core["collections"]
    } >= {("its-17", 16), ("its-18", 20)}
    for season, revision, count in (("its-17", "0.2", 16), ("its-18", "2026.09.11", 20)):
        result = get_json(app, f"/api/scenarios?collection={season}")
        assert len(result["items"]) == count
        assert all(item["publication"]["revision"] == revision for item in result["items"])
        assert get_json(app, f"/api/scenarios?collection={season}&revision=legacy")["items"] == []
        stale = f"/api/scenarios/evacuation?army_points=300&collection={season}&revision=legacy"
        assert get(app, stale)[0] == 404


def test_same_named_scenarios_render_independently(published_app) -> None:
    app = published_app
    details = {}
    for season, revision in (("its-17", "0.2"), ("its-18", "2026.09.11")):
        url = f"/api/scenarios/outbreak?collection={season}&army_points=300"
        item = get_json(app, url)
        assert item["publication"]["collection_id"] == season
        assert item["publication"]["revision"] == revision
        details[season] = item
        status, headers, svg = get(
            app, f"/api/scenarios/outbreak/map.svg?collection={season}&army_points=300",
        )
        assert status == 200 and "image/svg+xml" in headers["Content-Type"]
        assert b"<svg" in svg
    assert details["its-17"]["objectives"] != details["its-18"]["objectives"]
    assert get(app, "/api/scenarios/outbreak?army_points=300")[0] == 404


def test_historical_casevac_routes_are_distinct(published_app) -> None:
    app = published_app
    skills = {row["slug"]: row for row in get_json(app, "/api/skills")["items"]}
    assert "casevac" in skills and "its-17-casevac" not in skills
    assert {use["collection"] for use in skills["casevac"]["seasons"]} == {"its-17", "its-18"}
    for slug, season, declaration in (
        ("its-18-casevac", "its-18", "short-skill"),
        ("its-17-casevac", "its-17", "short-skill"),
        ("its-17-civevac", "its-17", "short-skill"),
        ("its-18-civevac", "its-18", "basic-short-skill"),
    ):
        detail = get_json(app, f"/api/skills/{slug}")
        assert detail["rules"][0]["scope"]["seasons"] == [season]
        assert detail["categories"][0]["id"] == declaration
        assert ("movement" in {
            label.get("id") for label in detail["rules"][0]["labels"]
        }) == (season == "its-17")
    states = {row["slug"]: row for row in get_json(app, "/api/states")["items"]}
    for slug, season in (("casevac", "its-18"), ("its-17-casevac", "its-17")):
        assert states[slug]["season"]["collection"] == season
        detail = get_json(app, f"/api/states/{slug}")
        assert detail["rules"][0]["scope"]["seasons"] == [season]


def test_real_scenario_skill_identities_cover_all_scoped_actions(published_app) -> None:
    app = published_app
    skills = [
        item for item in get_json(app, "/api/skills")["items"]
        if item["category"] == "Scenario-specific Skills"
    ]
    def collections(item):
        contexts = [item["scenario"]] if "scenario" in item else item["scenarios"]
        return {context["collection"] for context in contexts}

    assert len(skills) == 31
    standalone = {
        item["slug"] for item in skills if collections(item) == {"its-16"}
    }
    assert standalone == {
        "its-16-frostbyte-connect-console",
        "its-16-the-armory-open-armory-gates",
        "its-16-mindwipe-data-erasure",
    }
    casual = [item for item in skills if collections(item) == {"casual-scenarios"}]
    assert {item["name"] for item in casual} == {"Open Spec-Box", "Repair Extraction Antenna"}
    routes = {
        slug: item["slug"]
        for item in skills for slug in item.get("aliases", [item["slug"]])
    }
    assert len(routes) == sum(len(item.get("aliases", [item["slug"]])) for item in skills) == 77
    assert sum(slug.startswith("its-16-") for slug in routes) == 20
    assert sum(slug.startswith("its-17-") for slug in routes) == 22
    assert sum(slug.startswith("its-18-") for slug in routes) == 31
    expected = {
        "supremacy-hack-consoles": "hack-consoles",
        "superiority-hack-consoles": "hack-consoles",
        "acquisition-activate-communication-antenna": "activate-antenna",
        "uplink-center-activate-communication-antenna": "activate-antenna",
        "b-pong-activate-console": "activate-console",
        "mindwipe-activate-console": "activate-console",
        "unmasking-activate-console": "activate-console",
        "b-pong-relocate-tracking-beacon": "relocate-tracking-beacon",
        "evacuation-activate-extraction-console": "activate-extraction-console",
        "last-launch-download-id": "download-id",
        "last-launch-swap-id": "swap-id",
        "last-launch-extract-identified-trooper": "extract-identified-trooper",
        "firefight-use-panoply": "use-panoply",
        "the-armory-use-panoply": "use-panoply",
        "supplies-extract-supply-boxes": "extract-supply-boxes",
        "supplies-pickup-supply-boxes": "pick-up-supply-boxes",
        "capture-and-protect-pickup-beacon": "pick-up-beacon",
    }
    assert {
        route.removeprefix("its-16-"): canonical.removeprefix("scenario-")
        for route, canonical in routes.items()
        if route.startswith("its-16-") and route != canonical
    } == expected
    for route in sorted(standalone | {f"its-16-{key}" for key in expected}):
        detail = get_json(app, f"/api/skills/{route}")
        assert detail["scenario"]["collection"] == "its-16"
        assert all(
            cite["source_id"].startswith("its-season-16-")
            for cite in detail["rules"][0]["citations"]
        )
        if route not in standalone:
            canonical = get_json(app, f"/api/skills/{routes[route]}")
            exact_rule = detail["rules"][0]
            if "context_variants" in canonical:
                variants = [
                    rule for variant in canonical["context_variants"]
                    for rule in variant["rules"] if rule["id"] == f"skill:{route}"
                ]
                assert len(variants) == 1
                assert variants[0]["facts"] == exact_rule["facts"]
                assert variants[0]["citations"] == exact_rule["citations"]
            else:
                combined = canonical["rules"][0]
                assert {
                    k: v for k, v in combined["facts"].items() if k != "applicability"
                } == {
                    k: v for k, v in exact_rule["facts"].items() if k != "applicability"
                }
                assert all(cite in combined["citations"] for cite in exact_rule["citations"])
    results = get_json(app, "/api/search?q=activate%20console")["items"]
    assert [row["href"] for row in results if row["name"] == "Activate Console"] == [
        "/skills/scenario-activate-console",
    ]
    canonical = get_json(app, "/api/skills/scenario-activate-antenna")
    assert len(canonical["aliases"]) == 10
    assert len(canonical["scenarios"]) == 9
    assert canonical["scenario_use_count"] == 9
    assert canonical["use_count"] == 0
    assert all(
        "WIP-3" not in clause
        for clause in canonical["rules"][0]["facts"].get("effects", [])
    )
    for item in skills:
        contexts = [item["scenario"]] if "scenario" in item else item["scenarios"]
        assert item["scenario_use_count"] == len({
            (context["collection"], context["id"]) for context in contexts
        })
        assert item["use_count"] == 0
        for slug in item.get("aliases", []):
            exact = get_json(app, f"/api/skills/{slug}")
            assert exact["canonical_slug"] == item["slug"]
            assert exact["scenario_use_count"] == 1
            assert exact["scenario"]["collection"] in {
                context["collection"] for context in item["scenarios"]
            }
            assert exact["rules"][0]["citations"]


@pytest.mark.parametrize("width", [1280, 390])
def test_consolidated_scenario_skill_browser(published_app, width) -> None:
    sync_api = pytest.importorskip("playwright.sync_api")
    with sync_api.sync_playwright() as driver:
        try:
            browser = driver.chromium.launch(channel="chrome")
        except Exception as exc:
            if "Executable doesn't exist" in str(exc) or "not found" in str(exc):
                pytest.skip(f"Chrome unavailable: {exc}")
            raise
        page = browser.new_page(viewport={"width": width, "height": 900})
        origin = "http://scenario-skills.test"
        route_browser_page(page, published_app, origin)
        errors: list[str] = []
        page.on("pageerror", lambda error: errors.append(str(error)))
        try:
            page.goto(origin + "/skills", wait_until="domcontentloaded")
            antenna = page.locator('a[href="/skills/scenario-activate-antenna"]')
            antenna.wait_for(state="visible")
            assert antenna.locator("xpath=../..").locator(".table-column--metric").inner_text() == (
                "9 scenarios"
            )
            single = next(
                item for item in get_json(published_app, "/api/skills")["items"]
                if item.get("scenario_use_count") == 1
            )
            row = page.locator(f'a[href="/skills/{single["slug"]}"]').locator("xpath=../..")
            assert row.locator(".table-column--metric").inner_text() == "1 scenario"
            page.goto(origin + "/skills/scenario-activate-console", wait_until="domcontentloaded")
            contexts = page.locator(".scenario-skill-contexts")
            contexts.wait_for(state="visible")
            assert contexts.locator("a").count() == 7
            assert all(f"ITS {season}" in contexts.inner_text() for season in (16, 17, 18))
            variants = page.locator(".scenario-skill-variants")
            assert variants.is_visible()
            assert "Hardlock" in variants.inner_text() and "B-Pong" in variants.inner_text()
            overview = page.locator("#skill-content > .skill-reference")
            assert overview.locator(".skill-reference-description").is_visible()
            assert "A Specialist Troop in contact with a Console" in overview.inner_text()
            assert overview.locator(".skill-card").count() == 0
            definitions = variants.locator("[data-skill-context]")
            assert definitions.count() > 1
            assert variants.locator("[data-skill-context]:visible").count() == 1
            variants.get_by_label("Rule context").select_option("all")
            assert variants.locator("[data-skill-context]:visible").count() == definitions.count()
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth + 2")
            page.goto(
                origin + "/skills/its-18-hardlock-activate-console",
                wait_until="domcontentloaded",
            )
            page.locator('a[href="/skills/scenario-activate-console"]').wait_for(state="visible")
            assert page.locator(".scenario-skill-variants").count() == 0
            assert not errors, errors
        finally:
            browser.close()


def test_marker_source_follows_selected_season(published_app) -> None:
    for season, expected_source, expected_page in (
        ("its-17", "its-season-17-v0.2-en-pdf", 13),
        ("its-18", "its-season-18-en-pdf", 18),
    ):
        item = get_json(
            published_app, f"/api/scenarios/uplink-center?collection={season}&army_points=300",
        )
        markers = item["placement"]["marker_dimensions"]
        source = next(x["citation"] for x in markers if x["citation"] is not None)
        assert source["source_id"] == expected_source
        assert source["page"] == expected_page
