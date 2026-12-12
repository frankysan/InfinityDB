"""Chromium acceptance for Weapon and Equipment profiles and source conflicts."""

from __future__ import annotations

import json
import re
import sqlite3
from collections import defaultdict
from collections.abc import Iterator
from pathlib import Path
from socketserver import ThreadingMixIn
from threading import Thread
from typing import Any
from unittest.mock import patch
from urllib.request import urlopen
from wsgiref.simple_server import WSGIRequestHandler, WSGIServer, make_server

import pytest

from infinity_db.weapon_properties import WeaponProperties
from infinity_db.web import create_app
from tools.browser_wsgi_transport import route_browser_page
from tools.testing.browser_test_metrics import launch_timed_chromium


class _ThreadedServer(ThreadingMixIn, WSGIServer):
    daemon_threads = True


class _QuietHandler(WSGIRequestHandler):
    def log_message(self, format: str, *args: object) -> None:
        pass


@pytest.fixture(scope="module")
def weapon_app() -> Any:
    root = Path(__file__).resolve().parents[1]
    return create_app(
        root / "data/generated/army.db",
        rules_database_path=root / "data/generated/rules_n5.db",
    )


@pytest.fixture(scope="module")
def origin(weapon_app: Any) -> Iterator[str]:
    server = make_server(
        "127.0.0.1", 0, weapon_app,
        server_class=_ThreadedServer, handler_class=_QuietHandler,
    )
    thread = Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        yield f"http://127.0.0.1:{server.server_port}"
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=5)


@pytest.fixture(scope="module")
def chrome(weapon_app: Any, origin: str, pooled_chromium_browser: Any) -> Iterator[Any]:
    class RoutedBrowser:
        def __init__(self, browser: Any):
            self.browser = browser

        def new_page(self, **kwargs: Any) -> Any:
            page = self.browser.new_page(**kwargs)
            route_browser_page(page, weapon_app, origin)
            return page

    if pooled_chromium_browser is not None:
        yield RoutedBrowser(pooled_chromium_browser)
        return

    sync_api = pytest.importorskip("playwright.sync_api")
    with sync_api.sync_playwright() as driver:
        try:
            browser = launch_timed_chromium(driver, "weapon-cards")
        except Exception as exc:
            if "Executable doesn't exist" in str(exc) or "not found" in str(exc):
                pytest.skip(f"Chromium unavailable: {exc}")
            raise
        try:
            yield RoutedBrowser(browser)
        finally:
            browser.close()


@pytest.mark.parametrize("width", (320, 390, 1440))
def test_catalog_index_shared_layouts(origin: str, chrome: Any, width: int) -> None:
    page = chrome.new_page(viewport={"width": width, "height": 900})
    try:
        for path, selector in (
            ("/", ".landing-link-grid.paired-grid"),
            ("/skills", "#catalog-table-container"),
            ("/glossary?q=dodge", "#glossary-list.divided-list"),
            ("/search?q=dodge", "#search-list.divided-list"),
            ("/deployed-objects", "#deployed-list.card-grid"),
        ):
            page.goto(origin + path, wait_until="domcontentloaded")
            layout = page.locator(selector)
            layout.wait_for(state="visible", timeout=30000)
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth + 1"), path
            if path == "/":
                assert layout.evaluate(
                    "node => getComputedStyle(node).gridTemplateColumns.split(' ').length"
                ) == (2 if width > 760 else 1)
            elif path == "/skills":
                field = page.locator("#catalog-search")
                assert field.evaluate("node => getComputedStyle(node).paddingInlineStart") == "12px"
                if width <= 390:
                    assert field.evaluate(
                        "node => getComputedStyle(node.parentElement).gridColumn"
                    ) == "1 / -1"
            elif path.startswith("/search"):
                assert page.locator("#search-query").evaluate(
                    "node => getComputedStyle(node).paddingInlineStart"
                ) == "37px"
                assert layout.locator(".divided-list-item").count() > 0
            elif path.startswith("/glossary"):
                assert layout.locator(".divided-list-item").count() > 0
            else:
                assert layout.evaluate(
                    "node => getComputedStyle(node)"
                    ".getPropertyValue('--card-grid-min-width').trim()"
                ) == "360px"
                summary = layout.locator(".deployed-object-unit-uses summary").first
                assert "▸" in summary.evaluate(
                    "node => getComputedStyle(node, '::before').content"
                )
                summary.press("Enter")
                assert summary.evaluate("node => node.parentElement.open")
    finally:
        page.close()


CASES = (
    ("d-charges", "weapon:d-charges", {"CC Mode", "Demolition Mode"}, {70, 186}),
    ("disco-baller", "weapon:disco-baller", {None, "Disco Ball"}, {71, 186}),
)


@pytest.mark.parametrize("width", (1440, 390, 320))
def test_weapon_property_origins_reach_sources_in_normal_browser(
    origin: str, chrome: Any, width: int,
) -> None:
    examples = {
        "plasma": "plasma-sniper-rifle",
        "viral": "viral-cc-weapon",
        "breaker": "breaker-marksman-rifle",
        "k1": "k1-combi-rifle",
        "multi": "multi-rifle",
        "ap-da": "feuerbach",
        "ap-exp": "ap-exp-cc-weapon",
        "ap-shock": "silenced-pistol",
        "monofilament": "monofilament-mine",
        "silenced": "silenced-pistol",
        "n-em": "e-m-cc-weapon",
    }
    page = chrome.new_page(viewport={"width": width, "height": 900})
    errors: list[str] = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    try:
        page.goto(f"{origin}/weapons/breaker-marksman-rifle", wait_until="domcontentloaded")
        property_link = page.locator(
            '.weapon-card header a.rule-tag--weapon-property'
            '[href="/glossary#weapon-property-breaker"]'
        ).first
        property_link.wait_for(state="visible", timeout=30000)
        property_link.hover()
        tooltip = page.locator("#" + property_link.get_attribute("aria-describedby"))
        assert tooltip.is_visible()
        assert tooltip.locator("strong").first.inner_text() == "Weapon Property:"
        assert len(tooltip.inner_text()) > len("Weapon Property:") + 10
        property_link.focus()
        property_link.press("Enter")
        page.wait_for_url(f"{origin}/glossary#weapon-property-breaker", timeout=30000)
        page.locator("#weapon-property-breaker").wait_for(state="visible", timeout=30000)

        for property_slug, weapon_slug in examples.items():
            entry = page.locator(f"#weapon-property-{property_slug}")
            assert entry.count() == 1, (property_slug, width)
            assert entry.locator(f'a[href="/weapons/{weapon_slug}"]').count() == 1
        ap_t2 = page.locator("#weapon-property-ap-t2")
        assert ap_t2.count() == 1
        assert "p. 67" in ap_t2.inner_text()
        assert "p. 177: AP+T2 CC Weapon Chart" in ap_t2.inner_text()
        assert ap_t2.locator('a[href="/ammunition/ap"]').count() == 1
        assert ap_t2.locator('a[href="/ammunition/t2"]').count() == 1
        assert page.evaluate(
            "() => document.documentElement.scrollWidth <= innerWidth + 1"
        ), width

        example = page.locator(
            '#weapon-property-breaker a[href="/weapons/breaker-marksman-rifle"]'
        )
        example.focus()
        example.press("Enter")
        page.wait_for_url(f"{origin}/weapons/breaker-marksman-rifle", timeout=30000)
        citation = page.locator(
            '[data-rule-source-for="rule-weapon-breaker-marksman-rifle"] .rules-source-citations'
        )
        citation.wait_for(state="visible", timeout=30000)
        source = citation.locator("a").filter(has_text="N5 Core Rules v5.3, p. 180")
        assert source.count() == 1
        assert source.get_attribute("href") == (
            "https://experience.corvusbelli.com/en/infinity/resources"
        )

        page.goto(f"{origin}/weapons/ap-t2-cc-weapon", wait_until="domcontentloaded")
        property_link = page.locator(
            '.weapon-card header a.rule-tag--weapon-property'
            '[href="/glossary#weapon-property-ap-t2"]'
        ).first
        property_link.wait_for(state="visible", timeout=30000)
        property_link.focus()
        property_link.press("Enter")
        page.wait_for_url(f"{origin}/glossary#weapon-property-ap-t2", timeout=30000)
        page.locator("#weapon-property-ap-t2").wait_for(state="visible", timeout=30000)
        assert "p. 177: AP+T2 CC Weapon Chart" in page.locator(
            "#weapon-property-ap-t2"
        ).inner_text()
        assert not errors, (width, errors)
    finally:
        page.close()


@pytest.mark.parametrize("width", (1440, 390, 320))
@pytest.mark.parametrize("color_scheme", ("light", "dark"))
def test_reviewed_weapon_chart_sources_reach_exact_modes_in_browser(
    origin: str, chrome: Any, width: int, color_scheme: str,
) -> None:
    page = chrome.new_page(viewport={"width": width, "height": 900}, color_scheme=color_scheme)
    errors: list[str] = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.context.route(
        "https://experience.corvusbelli.com/**",
        lambda route: route.fulfill(status=200, content_type="text/plain", body="Source site"),
    )
    try:
        page.goto(f"{origin}/weapons/uragan-mrl", wait_until="domcontentloaded")
        cards = page.locator(".weapon-variant .weapon-profile")
        cards.first.wait_for(state="visible", timeout=30000)
        assert cards.count() == 2
        assert {card.locator("h4").inner_text() for card in cards.all()} == {
            "Blast Mode", "Hit Mode",
        }
        assert cards.locator(".rules-source-citations").count() == 0
        citation = page.locator(".weapon-sources > .weapon-chart-source")
        assert citation.count() == 1
        assert citation.get_attribute("data-weapon-profiles").split() == [
            card.get_attribute("data-weapon-profile") for card in cards.all()
        ]
        assert citation.inner_text() == "Weapon Chart: N5 Core Rules v5.3, p. 188"
        assert page.locator(".weapon-sources h3:visible").count() == 0
        link = citation.locator("a")
        assert link.get_attribute("href") == (
            "https://experience.corvusbelli.com/en/infinity/resources"
        )
        assert link.get_attribute("target") == "_blank"
        assert link.get_attribute("rel") == "noopener noreferrer"

        page.goto(f"{origin}/weapons/rifle", wait_until="domcontentloaded")
        card = page.locator(".weapon-variant .weapon-profile").first
        card.wait_for(state="visible", timeout=30000)
        key = card.get_attribute("data-weapon-profile")
        chart = page.locator(f'.weapon-chart-source[data-weapon-profiles="{key}"]')
        assert "N5 Core Rules v5.3, p. 183" in chart.inner_text()
        assert page.locator(".weapon-ammunition-effects").count() == 0
        ammunition = card.locator('td[data-label="Ammunition"] a')
        ammunition.hover()
        tooltip = page.locator("#" + ammunition.get_attribute("aria-describedby"))
        assert tooltip.is_visible()
        assert tooltip.inner_text().startswith("Ammunition: Normal")
        assert "Weapon Chart:" not in tooltip.inner_text()
        page.mouse.move(0, 0)
        assert page.evaluate("() => document.documentElement.scrollWidth <= innerWidth + 1")
        link = chart.locator("a")
        link.focus()
        assert link.evaluate("(node) => document.activeElement === node")
        with page.expect_popup() as popup_info:
            link.press("Enter")
        popup = popup_info.value
        try:
            popup.wait_for_load_state("domcontentloaded", timeout=30000)
            assert popup.url == "https://experience.corvusbelli.com/en/infinity/resources"
        finally:
            popup.close()
        assert not errors, (width, color_scheme, errors)
    finally:
        page.close()


def test_distinct_weapon_chart_sources_preserve_profile_ownership(
    origin: str, chrome: Any, weapon_app: Any,
) -> None:
    # Simulate one different published location without modifying the database.
    citations = weapon_app.api.weapon_profile_citations
    keys = [key for key in citations if key[2] == "Blast Mode"]
    assert keys
    revised = dict(citations)
    for key in keys:
        revised[key] = {**revised[key], "page": 999}
    with patch.object(weapon_app.api, "weapon_profile_citations", revised):
        page = chrome.new_page(viewport={"width": 320, "height": 900})
        try:
            page.goto(f"{origin}/weapons/uragan-mrl", wait_until="domcontentloaded")
            rows = page.locator(".weapon-chart-source")
            rows.first.wait_for()
            assert rows.count() == 2
            blast = rows.filter(has_text="Blast Mode")
            hit = rows.filter(has_text="Hit Mode")
            assert "p. 999" in blast.inner_text()
            assert "p. 188" in hit.inner_text()
            for mode, row in [("Blast Mode", blast), ("Hit Mode", hit)]:
                card = page.locator(".weapon-profile").filter(
                    has=page.locator("h4", has_text=mode)
                )
                assert row.get_attribute("data-weapon-profiles") == card.get_attribute(
                    "data-weapon-profile"
                )
            assert page.evaluate("() => document.documentElement.scrollWidth <= innerWidth + 1")
        finally:
            page.close()


def test_missing_weapon_chart_publication_is_visible_in_browser(
    origin: str, chrome: Any, weapon_app: Any,
) -> None:
    with patch.object(weapon_app.api, "weapon_profile_citations", None):
        page = chrome.new_page(viewport={"width": 390, "height": 900})
        try:
            page.goto(f"{origin}/weapons/rifle", wait_until="domcontentloaded")
            card = page.locator(".weapon-variant .weapon-profile").first
            card.wait_for(state="visible", timeout=30000)
            key = card.get_attribute("data-weapon-profile")
            assert card.locator(".rules-source-citations").count() == 0
            citation = page.locator(f'.weapon-chart-source[data-weapon-profiles="{key}"]')
            assert citation.inner_text() == "Weapon Chart: Unavailable."
            assert citation.locator("a").count() == 0
        finally:
            page.close()


def test_unroutable_weapon_property_example_shows_source_section_in_browser(
    origin: str, chrome: Any,
) -> None:
    root = Path(__file__).resolve().parents[1]
    app = create_app(
        root / "data/generated/army.db",
        rules_database_path=root / "data/generated/rules_n5.db",
    )
    rules = app.rules_database
    assert rules is not None
    composed_record = rules.composed_record

    def unroutable_example(record_id: str, **kwargs: Any) -> Any:
        record = composed_record(record_id, **kwargs)
        if record_id == "weapon:breaker-marksman-rifle" and record is not None:
            return {**record, "army_links": [{"entity": "weapon", "id": "missing-weapon-slug"}]}
        return record

    with patch.object(rules, "composed_record", side_effect=unroutable_example):
        app.api.glossary_catalog._weapon_properties = WeaponProperties(
            rules, database=app.database
        )

    page = chrome.browser.new_page(viewport={"width": 390, "height": 900})
    route_browser_page(page, app, origin)
    try:
        page.goto(f"{origin}/glossary#weapon-property-breaker", wait_until="domcontentloaded")
        entry = page.locator("#weapon-property-breaker")
        entry.wait_for(state="visible", timeout=30000)
        assert (
            "Weaponry (reviewed profile example): N5.3 p. 180: Breaker Marksman Rifle"
            in entry.locator(".glossary-property-origins").inner_text()
        )
        assert entry.locator('a[href="/weapons/breaker-marksman-rifle"]').count() == 0
        assert entry.locator('a[href="/weapons/missing-weapon-slug"]').count() == 0
        assert entry.locator('a[href="/ammunition/ap"]').count() == 1
    finally:
        page.close()


@pytest.mark.parametrize("width", (1440, 390, 320))
@pytest.mark.parametrize(
    ("slug", "name", "source_page"),
    (("cube", "Cube", 121), ("tinbot", "TinBot", 127)),
)
def test_equipment_glossary_reaches_cited_detail_with_keyboard(
    origin: str, chrome: Any, width: int, slug: str, name: str, source_page: int,
) -> None:
    page = chrome.new_page(viewport={"width": width, "height": 900})
    errors: list[str] = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    try:
        page.goto(f"{origin}/glossary", wait_until="domcontentloaded")
        page.locator("#glossary-list .glossary-entry").first.wait_for(
            state="visible", timeout=30000
        )
        page.locator("#glossary-search").fill(name)
        entry = page.locator(f"#equipment-{slug}")
        entry.wait_for(state="visible", timeout=30000)
        assert entry.locator(".glossary-domain").inner_text().casefold() == "equipment"
        link = entry.locator(f'header a[href="/equipment/{slug}"]')
        assert link.count() == 1
        assert page.evaluate("() => document.documentElement.scrollWidth <= innerWidth + 1")
        link.focus()
        link.press("Enter")
        page.wait_for_url(f"{origin}/equipment/{slug}", timeout=30000)
        card = page.locator(f"#rule-equipment-{slug}")
        card.wait_for(state="visible", timeout=30000)
        citation = card.locator(".rules-source-citations a").filter(
            has_text=f"N5 Core Rules v5.3, p. {source_page}"
        )
        assert citation.count() == 1
        assert citation.get_attribute("href") == (
            "https://experience.corvusbelli.com/en/infinity/resources"
        )
        assert page.evaluate("() => document.documentElement.scrollWidth <= innerWidth + 1")
        assert not errors, (width, slug, errors)
    finally:
        page.close()


@pytest.mark.parametrize("width", (1440, 390))
def test_glossary_filter_preserves_focused_matching_link(
    origin: str, chrome: Any, width: int,
) -> None:
    page = chrome.new_page(viewport={"width": width, "height": 900})
    try:
        page.goto(f"{origin}/glossary", wait_until="domcontentloaded")
        link = page.locator('#equipment-tinbot header a[href="/equipment/tinbot"]')
        link.wait_for(state="visible")
        previous_count = page.locator("#glossary-count").inner_text()
        previous_ids = page.locator("#glossary-list > article").evaluate_all(
            "nodes => nodes.map(node => node.id)"
        )
        # Focus a matching result before the pending debounced render executes.
        page.evaluate("""() => {
            const search = document.querySelector("#glossary-search");
            search.focus();
            search.value = "TinBot";
            search.dispatchEvent(new Event("input", { bubbles: true }));
            document.querySelector('#equipment-tinbot header a').focus();
        }""")
        page.wait_for_function(
            "previous => document.querySelector('#glossary-count').textContent !== previous",
            arg=previous_count,
        )
        assert link.evaluate("node => document.activeElement === node")
        assert page.locator("#glossary-list > article").count() < len(previous_ids)
        # Re-expanding must restore source order without moving the retained link.
        page.evaluate("""() => {
            const search = document.querySelector("#glossary-search");
            search.value = "";
            search.dispatchEvent(new Event("input", { bubbles: true }));
        }""")
        page.wait_for_function(
            "previous => document.querySelector('#glossary-count').textContent === previous",
            arg=previous_count,
        )
        assert page.locator("#glossary-list > article").evaluate_all(
            "nodes => nodes.map(node => node.id)"
        ) == previous_ids
        assert link.evaluate("node => document.activeElement === node")
        page.keyboard.press("Enter")
        page.wait_for_url(f"{origin}/equipment/tinbot")
        page.locator("#rule-equipment-tinbot").wait_for(state="visible")
    finally:
        page.close()


@pytest.mark.parametrize("width", [1440, 390])
@pytest.mark.parametrize(("slug", "rule_id", "modes", "pages"), CASES)
def test_pinned_weapon_modes_rules_links_and_citations(
    origin: str, chrome: Any, width: int, slug: str, rule_id: str,
    modes: set[str | None], pages: set[int],
) -> None:
    page = chrome.new_page(viewport={"width": width, "height": 900})
    errors: list[str] = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    try:
        response = page.request.get(f"{origin}/api/weapons/{slug}")
        assert response.status == 200
        item = response.json()
        profiles = item["profiles"]
        assert len(profiles) == 2
        assert {profile["mode"] for profile in profiles} == modes
        rule = next(rule for rule in item["rules"] if rule["id"] == rule_id)
        assert pages <= {
            citation["page"] for citation in rule["citations"]
            if citation["source_id"] == "n5-core-v5.3-pdf"
        }
        variants = item["weapon_variants"]
        expected_profile_titles = [
            profile.get("mode") or profile.get("name") or variant["name"]
            for variant in variants for profile in variant["profiles"]
        ]
        assert len(expected_profile_titles) == 2

        route = f"{origin}/weapons/{slug}#rule-{rule_id.replace(':', '-')}"
        page.goto(route, wait_until="domcontentloaded")
        page.locator("#item-content").wait_for(state="visible", timeout=60000)
        cards = page.locator(".weapon-variant .weapon-profile")
        assert cards.count() == 2, (slug, width)
        assert [card.locator("h4").first.text_content() for card in cards.all()] == (
            expected_profile_titles
        )
        for card, profile in zip(cards.all(), (
            profile for variant in variants for profile in variant["profiles"]
        ), strict=True):
            stat = card.locator(".weapon-statline tbody tr").first
            assert stat.locator('td[data-label="B"]').text_content() == str(profile["burst"])
            assert stat.locator('td[data-label="PS"]').text_content() == str(profile["damage"])
            assert card.locator("h4").first.is_visible()
            if profile.get("profile"):
                assert profile["profile"] in card.inner_text()

        article = page.locator(f'[id="rule-{rule_id.replace(":", "-")}"]')
        article.wait_for(state="visible", timeout=10000)
        assert article.count() == 1
        identity = f"rule-{rule_id.replace(':', '-')}"
        sources = page.locator(f'[data-rule-source-for="{identity}"]')
        relations = page.locator(f'[data-rule-relation-for="{identity}"]')
        assert all(f"p. {number}" in sources.inner_text() for number in pages)
        assert "[[" not in page.locator("#item-content").inner_text()
        for relation in rule.get("display_relations", []):
            if not relation.get("presentation"):
                continue
            reference = relation["record"].get("public_reference") or {}
            href = reference.get("href")
            if not href and reference.get("catalog") and reference.get("id"):
                href = f"/{reference['catalog']}/{reference['id']}"
            if href:
                assert relations.locator(".rules-relations a").evaluate_all(
                    "(links, href) => links.some(link => link.getAttribute('href') === href)",
                    href,
                ), (slug, width, relation["record"]["id"], href)
        assert not errors, (slug, width, errors)
        assert page.evaluate(
            "() => document.documentElement.scrollWidth <= window.innerWidth + 1"
        ), (slug, width)
    finally:
        page.close()

@pytest.mark.parametrize("width", (1440, 390, 320))
@pytest.mark.parametrize(
    ("slug", "source_page", "modes"),
    (
        (
            "multi-rifle", 183,
            (
                ("Anti-Materiel Mode", "DA", "1", "7", "ARM × 2",
                 "Anti-materiel", "Suppressive Fire"),
                ("AP Mode", "AP", "3", "7", "ARM/2 × 1",
                 "Suppressive Fire", "Anti-materiel"),
                ("Shock Mode", "Shock", "3", "7", "ARM × 1",
                 "Suppressive Fire", "Anti-materiel"),
            ),
        ),
        (
            "multi-heavy-machine-gun", 179,
            (
                ("Anti-materiel Mode", "Exp", "1", "5", "ARM × 3",
                 "Anti-materiel", "Suppressive Fire"),
                ("AP Mode", "AP", "4", "5", "ARM/2 × 1",
                 "Suppressive Fire", "Anti-materiel"),
                ("Shock Mode", "Shock", "4", "5", "ARM × 1",
                 "Suppressive Fire", "Anti-materiel"),
            ),
        ),
        (
            "multi-marksman-rifle", 180,
            (
                ("Anti-Material Mode", "DA", "1", "7", "ARM × 2",
                 "Anti-materiel", "Suppressive Fire"),
                ("AP Mode", "AP", "3", "7", "ARM/2 × 1",
                 "Suppressive Fire", "Anti-materiel"),
                ("Shock Mode", "Shock", "3", "7", "ARM × 1",
                 "Suppressive Fire", "Anti-materiel"),
            ),
        ),
        (
            "multi-pistol", 182,
            (
                ("Anti-Material Mode", "DA", "1", "7", "ARM × 2",
                 "Anti-materiel", "Suppressive Fire"),
                ("AP Mode", "AP", "2", "7", "ARM/2 × 1",
                 None, "Anti-materiel"),
                ("Shock Mode", "Shock", "2", "7", "ARM × 1",
                 None, "Anti-materiel"),
            ),
        ),
    ),
)
def test_multi_weapon_modes_stay_separate_in_normal_browser(
    origin: str, chrome: Any, width: int, slug: str, source_page: int,
    modes: tuple[tuple[str, str, str, str, str, str | None, str], ...],
) -> None:
    """V1-A08: source-scoped MULTI modes must not transfer Burst or Traits."""
    page = chrome.new_page(viewport={"width": width, "height": 900})
    errors: list[str] = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    try:
        page.goto(f"{origin}/weapons", wait_until="domcontentloaded")
        entry = page.locator(f'#catalog-list a[href="/weapons/{slug}"]')
        entry.wait_for(state="visible", timeout=30000)
        entry.click()
        page.wait_for_url(f"{origin}/weapons/{slug}", timeout=30000)
        cards = page.locator(".weapon-variant .weapon-profile")
        cards.first.wait_for(state="visible", timeout=30000)
        assert cards.count() == len(modes), (slug, width)
        family = page.locator(".weapon-card")
        assert family.count() == 1
        assert family.locator(".weapon-mode").count() == len(modes)
        assert family.locator(".weapon-mode-header > h4").count() == len(modes)
        assert family.locator(".weapon-ammunition-effects, .rules-source-citations").count() == 0
        assert family.evaluate(
            """card => [...card.querySelectorAll('.table-viewport')].every(
                table => table.scrollWidth <= table.clientWidth + 1
            )"""
        ), (slug, width)
        for card, (name, ammo, burst, ps, saving, required, forbidden) in zip(
            cards.all(), modes, strict=True,
        ):
            assert card.locator("h4").first.inner_text() == name
            cells = card.locator(".weapon-statline tbody tr td")
            assert [
                cell.inner_text() for cell in cells.all()
            ] == [ammo, burst, ps, saving], (slug, width, name)
            text = card.inner_text()
            if required is not None:
                assert required in text, (slug, width, name, required)
            else:
                assert not card.locator(".weapon-mode-header .rule-tag--trait").count(), (
                    slug, width, name
                )
            assert forbidden not in text, (slug, width, name, forbidden)
        rule = page.locator(f'#rule-weapon-{slug}')
        rule.wait_for(state="visible", timeout=30000)
        assert f"p. {source_page}" in page.locator(
            f'[data-rule-source-for="rule-weapon-{slug}"] .rules-source-citations'
        ).inner_text()
        assert page.evaluate(
            "() => document.documentElement.scrollWidth <= innerWidth + 1"
        ), (slug, width)
        ap_link = cards.nth(1).locator('a[href="/ammunition/ap"]').first
        ap_link.wait_for(state="visible", timeout=10000)
        ap_link.focus()
        ap_link.press("Enter")
        page.wait_for_url(f"{origin}/ammunition/ap", timeout=30000)
        assert not errors, (slug, width, errors)
    finally:
        page.close()


@pytest.mark.parametrize("width", (1440, 390, 320))
@pytest.mark.parametrize(
    ("slug", "page_number", "profiles"),
    (
        (
            "boarding-pistol", 182,
            (
                ("Blast Mode", "N", "1", "ARM × 1",
                 ("Intuitive Attack", "Direct Template (Small Teardrop)")),
                ("Hit Mode", "N", "2", "ARM × 1", ()),
            ),
        ),
        (
            "missile-launcher", 187,
            (
                ("Blast Mode", "Exp", None, "ARM × 3",
                 ("Impact Template (Circular)", "Anti-materiel")),
                ("Hit Mode", "AP+Exp", None, "ARM/2 × 3",
                 ("Anti-materiel",)),
            ),
        ),
    ),
)
def test_blast_and_hit_weapon_modes_keep_effects_separate_in_browser(
    origin: str, chrome: Any, width: int, slug: str, page_number: int,
    profiles: tuple[tuple[str, str, str | None, str, tuple[str, ...]], ...],
) -> None:
    """V1-A08: template, ammunition and attack-mode effects must not leak."""
    page = chrome.new_page(viewport={"width": width, "height": 900})
    errors: list[str] = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    try:
        response = page.goto(f"{origin}/weapons", wait_until="domcontentloaded")
        assert response is not None and response.status == 200
        entry = page.locator(f'#catalog-list a[href="/weapons/{slug}"]')
        entry.wait_for(state="visible", timeout=30000)
        entry.click()
        page.wait_for_url(f"{origin}/weapons/{slug}", timeout=30000)
        cards = page.locator(".weapon-variant .weapon-profile")
        cards.first.wait_for(state="visible", timeout=30000)
        assert cards.count() == 2, (slug, width)
        for card, (mode, ammo, burst, saving, traits) in zip(
            cards.all(), profiles, strict=True,
        ):
            assert card.locator("h4").inner_text() == mode
            statline = card.locator(".weapon-statline tbody tr").first
            assert statline.locator('td[data-label="Ammunition"]').inner_text() == ammo
            assert statline.locator('td[data-label="Saving"]').inner_text() == saving
            if burst is not None:
                assert statline.locator('td[data-label="B"]').inner_text() == burst
            text = card.inner_text()
            for trait in traits:
                assert trait in text, (slug, mode, trait)
            if mode == "Hit Mode":
                for template in ("Direct Template", "Impact Template", "Intuitive Attack"):
                    assert template not in text, (slug, mode, template)
            if slug == "boarding-pistol":
                assert card.locator(".weapon-ranges").count() == (
                    0 if mode == "Blast Mode" else 1
                ), (slug, mode)
        rule = page.locator(f"#rule-weapon-{slug}")
        rule.wait_for(state="visible", timeout=30000)
        assert f"p. {page_number}" in page.locator(
            f'[data-rule-source-for="rule-weapon-{slug}"] .rules-source-citations'
        ).inner_text()
        assert page.evaluate(
            "() => document.documentElement.scrollWidth <= innerWidth + 1"
        ), (slug, width)
        ammo_href = "/ammunition/normal" if slug == "boarding-pistol" else "/ammunition/exp"
        first_link = cards.first.locator(f'a[href="{ammo_href}"]').first
        first_link.wait_for(state="visible", timeout=10000)
        first_link.focus()
        first_link.press("Enter")
        page.wait_for_url(f"{origin}{ammo_href}", timeout=30000)
        assert not errors, (slug, width, errors)
    finally:
        page.close()


@pytest.mark.parametrize("width", (1440, 390, 320))
@pytest.mark.parametrize(
    ("slug", "source_page", "burst", "suppressive"),
    (
        ("k1-combi-rifle", 183, "3", True),
        ("k1-sniper-rifle", 185, "2", False),
    ),
)
def test_k1_weapon_profiles_keep_normal_ammunition_and_arm_zero_in_browser(
    origin: str, chrome: Any, width: int, slug: str,
    source_page: int, burst: str, suppressive: bool,
) -> None:
    """V1-A08: K1 affects printed Saving, not ammunition or other K1 traits."""
    page = chrome.new_page(viewport={"width": width, "height": 900})
    errors: list[str] = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    try:
        response = page.goto(f"{origin}/weapons", wait_until="domcontentloaded")
        assert response is not None and response.status == 200
        entry = page.locator(f'#catalog-list a[href="/weapons/{slug}"]')
        entry.wait_for(state="visible", timeout=30000)
        entry.click()
        page.wait_for_url(f"{origin}/weapons/{slug}", timeout=30000)
        profile = page.locator(".weapon-variant .weapon-profile")
        profile.wait_for(state="visible", timeout=30000)
        assert profile.count() == 1, (slug, width)
        assert profile.locator("h4.sr-only").count() == 1
        card_title = page.locator(".weapon-card > header h2").inner_text()
        repeated_headings = page.locator("#item-content :is(h2,h3,h4)").evaluate_all(
            """(headings, title) => headings.filter(heading =>
                heading.textContent === title && !heading.closest('.sr-only')
            ).map(heading => heading.outerHTML + " in " + heading.parentElement.className)""",
            card_title,
        )
        assert len(repeated_headings) == 1, (slug, width, repeated_headings)
        statline = profile.locator(".weapon-statline tbody tr").first
        expected = {
            "Ammunition": "N",
            "B": burst,
            "PS": "7",
            "Saving": "ARM=0 × 1",
        }
        for label, value in expected.items():
            assert statline.locator(
                f'td[data-label="{label}"]'
            ).inner_text() == value, (slug, width, label)
        badges = page.locator(".weapon-card > header .weapon-header-badges")
        traits = badges.locator(".rule-tag--trait").all_text_contents()
        assert "Anti-materiel" in traits
        assert any("Suppressive Fire" in trait for trait in traits) is suppressive, (slug, width)
        trait = badges.locator(".rule-tag--trait").filter(has_text="Anti-materiel")
        trait.hover()
        tooltip = page.locator("#" + trait.get_attribute("aria-describedby"))
        assert tooltip.is_visible()
        assert tooltip.locator("strong").first.inner_text() == "Trait:"
        assert "no separate definition" not in tooltip.inner_text()
        assert len(tooltip.inner_text()) > len("Trait:") + 10
        colors = badges.locator(".rule-tag").evaluate_all(
            "nodes => nodes.map(node => getComputedStyle(node).boxShadow)"
        )
        assert len(set(colors)) == 2, (slug, width, colors)
        assert not profile.locator(".rule-tag--trait, .rule-tag--weapon-property").count()
        assert badges.locator(
            'a.rule-tag--weapon-property[href="/glossary#weapon-property-k1"]'
        ).count() == 1
        assert page.locator("#item-content").evaluate(
            "node => parseFloat(getComputedStyle(node).rowGap) >= 20"
        ), (slug, width)
        rule = page.locator(f"#rule-weapon-{slug}")
        rule.wait_for(state="visible", timeout=30000)
        summary = rule.inner_text()
        assert "not a separate K1 Ammunition" in summary, (slug, width)
        assert "ARM/2" in summary, (slug, width)
        assert f"p. {source_page}" in page.locator(
            f'[data-rule-source-for="rule-weapon-{slug}"] .rules-source-citations'
        ).inner_text()
        assert page.evaluate(
            "() => document.documentElement.scrollWidth <= innerWidth + 1"
        ), (slug, width)
        link = statline.locator('a[href="/ammunition/normal"]').first
        link.wait_for(state="visible", timeout=10000)
        link.focus()
        link.press("Enter")
        page.wait_for_url(f"{origin}/ammunition/normal", timeout=30000)
        assert not errors, (slug, width, errors)
    finally:
        page.close()


@pytest.fixture(scope="module")
def published_weapons(origin: str) -> list[dict[str, Any]]:
    """Read every published Weapon detail once for storage/API/browser checks."""
    def get(path: str) -> dict[str, Any]:
        with urlopen(f"{origin}{path}", timeout=15) as response:
            assert response.status == 200, path
            return json.load(response)

    items = get("/api/weapons")["items"]
    assert len(items) >= 50, "Pinned Weapon catalog unexpectedly sparse"
    details = [get(f"/api/weapons/{item['slug']}") for item in items]
    assert [detail["slug"] for detail in details] == [item["slug"] for item in items]
    return details


@pytest.fixture(scope="module")
def multi_profile_weapons(published_weapons: list[dict[str, Any]]) -> list[dict[str, Any]]:
    details = []
    for detail in published_weapons:
        profiles = [
            profile for variant in detail.get("weapon_variants", [])
            for profile in variant.get("profiles", [])
        ]
        assert len(profiles) == len(detail["profiles"]), detail["slug"]
        if len(profiles) > 1:
            details.append(detail)
    assert len(details) >= 2, "Pinned catalog unexpectedly lacks multi-profile Weapons"
    return details


def _saving_display(profile: dict[str, Any]) -> str:
    saving = profile.get("saving")
    if saving is None or str(saving).strip() in ("", "-", "--"):
        return "--"
    return " × ".join(
        str(value) for value in (saving, profile.get("saving_num"))
        if value is not None and value != ""
    )


def _stat_display(value: Any) -> str:
    return "—" if value is None or value == "" else str(value)


def _ammunition_display(profile: dict[str, Any]) -> str:
    if profile.get("ammunition") == 0:
        return "--"
    if isinstance(profile.get("ammunition_parts"), list):
        return "".join(part["text"] for part in profile["ammunition_parts"])
    return _stat_display(profile.get("ammunition"))


def _expected_weapon_trait_groups(profile: dict[str, Any]) -> dict[str, str]:
    references = profile.get("trait_references") or []
    canonical_slugs = {
        reference["slug"] for reference in references
        if reference.get("slug") and not reference.get("source_alias")
    }
    groups: dict[str, list[str]] = {
        "Traits": [],
        "Labels": [],
        "States": [],
        "Properties": [],
    }
    for reference in references:
        slug = reference.get("slug")
        source_alias = bool(reference.get("source_alias"))
        if source_alias and slug in canonical_slugs:
            continue

        source_label = reference.get("label") or ""
        # Weapon Chart [*], [**] and [***] are footnote notation, not
        # actual Weapon properties; the frontend strips those markers.
        normalized_label = re.sub(r"\[\*{1,3}\]", "", source_label).strip()
        if normalized_label != source_label:
            if not normalized_label:
                continue
            source_alias = True
        state_references = reference.get("state_references") or []
        public_reference = reference.get("public_reference") or {}
        if public_reference.get("catalog") == "labels":
            group = "Labels"
        elif (
            public_reference.get("catalog") == "states"
            or state_references
            or source_label.casefold().startswith("state:")
        ):
            group = "States"
        elif slug:
            group = "Traits"
        else:
            group = "Properties"

        if state_references:
            label = " / ".join(state["label"] for state in state_references)
        else:
            label = (
                (reference.get("name") if slug else normalized_label)
                if normalized_label != source_label
                else reference.get("name") if source_alias else reference.get("label")
            ) or reference.get("name") or ""
            if group == "States" and label.casefold().startswith("state:"):
                label = label.split(":", 1)[1].strip()
        if label:
            groups[group].append(label)

    return {
        group: " · ".join(labels)
        for group, labels in groups.items()
        if labels
    }


def _rendered_weapon_trait_groups(card: Any) -> dict[str, str]:
    return card.evaluate(
        """card => {
          const groups = Object.fromEntries(
            [...card.querySelectorAll('.data-row')].flatMap(row => {
              const heading = row.querySelector('.data-row-heading')?.textContent ?? '';
              if (!['Traits', 'Labels', 'States', 'Properties'].includes(heading)) {
                return [];
              }
              return [[
                heading,
                row.querySelector('.data-row-value')?.innerText
                  .trim().replace(/\\s+/g, ' ') ?? ''
              ]];
            })
          );
          const family = card.closest('.weapon-card');
          const header = family?.querySelector(
            '.weapon-header-badges[data-weapon-profile="' + card.dataset.weaponProfile + '"]'
          );
          const traits = [...(header?.querySelectorAll('.rule-tag--trait') ?? [])]
            .map(badge => badge.textContent);
          if (traits.length) groups.Traits = traits.join(' · ');
          return groups;
        }"""
    )


@pytest.mark.parametrize(("width", "theme"), ((1440, "light"), (390, "dark"), (320, "light")))
def test_standard_components_are_context_independent(
    origin: str, chrome: Any, width: int, theme: str,
) -> None:
    page = chrome.new_page(viewport={"width": width, "height": 900})
    page.add_init_script(
        f"sessionStorage.setItem('infinity-db-theme', '{theme}');"
        "sessionStorage.setItem('infinity-db-developer-mode', 'true');"
    )
    try:
        page.goto(f"{origin}/component-gallery", wait_until="domcontentloaded")
        gallery = page.locator("#component-gallery")
        gallery.wait_for(state="visible")
        page.locator("#gallery-definition .state-card").wait_for(state="visible")
        result = page.evaluate("""() => {
            const properties = [
                "marginBlockStart", "marginBlockEnd", "marginInlineStart", "marginInlineEnd",
                "paddingBlockStart", "paddingBlockEnd", "paddingInlineStart", "paddingInlineEnd",
                "rowGap", "columnGap", "fontFamily", "fontSize", "fontWeight", "lineHeight",
                "letterSpacing", "color", "backgroundColor", "borderBlockStartWidth",
                "borderBlockStartColor", "borderRadius"
            ];
            const selectors = [
                "#gallery-definition > .skill-reference-entry",
                "#gallery-definition > .state-reference-entry",
                "#gallery-definition > .equipment-reference-entry",
                "#gallery-definition .rules-relations",
                "#gallery-catalog-cards",
                "#gallery-inset-panel",
                "#gallery-section-stack",
                "#gallery-paired-fields",
                "#gallery-fact-list",
                ".fact-list--paired",
                ".data-row--compact",
                ".detail-badges .button",
                ".reference-detail-section"
            ];
            const host = document.createElement("div");
            host.style.cssText = "position:absolute;left:0;top:0;width:280px;" +
                "visibility:hidden;pointer-events:none";
            document.body.append(host);
            const wrappers = [
                "",
                "rules-reference",
                "rules-card-stack",
                "reference-detail-content",
                "surface-body surface-body--inset section-stack section-stack--compact"
            ];
            const snapshot = root => [root, ...root.querySelectorAll(
                ".rule-definition-card, .rules-card-titlebar, .surface-title, " +
                ".detail-heading, .detail-fact-heading, .detail-list, .detail-copy, " +
                ".detail-source, .rules-relations, .rules-relation-group, " +
                ".rules-relation-group-heading, .reference-source-group, " +
                ".surface-body, .card-grid, .section-stack, .fact-list--paired, " +
                ".field, .button, .data-row, .data-row-heading, .data-row-value"
            )].map(node => properties.map(property => getComputedStyle(node)[property]));
            const differences = [];
            let checked = 0;
            for (const selector of selectors) {
                const original = document.querySelector(selector);
                if (!original) continue;
                let baseline;
                for (const context of wrappers) {
                    const wrapper = document.createElement("div");
                    wrapper.className = context;
                    if (context) {
                        for (const token of [
                            "--surface-body-gap", "--surface-body-padding", "--card-grid-gap",
                            "--card-grid-min-width", "--section-stack-gap", "--fact-pair-gap",
                            "--data-row-padding", "--field-gap", "--button-padding",
                            "--button-min-height", "--reference-section-gap"
                        ]) wrapper.style.setProperty(token, "99px");
                    }
                    const clone = original.cloneNode(true);
                    wrapper.append(clone);
                    host.append(wrapper);
                    const current = snapshot(clone);
                    if (!baseline) baseline = current;
                    else for (let i = 0; i < current.length; i++) {
                        for (let j = 0; j < properties.length; j++) {
                            if (current[i][j] !== baseline[i][j]) differences.push({
                                selector, context, element: i, property: properties[j],
                                expected: baseline[i][j], actual: current[i][j]
                            });
                        }
                    }
                    wrapper.remove();
                }
                checked++;
            }
            host.remove();
            return { checked, differences };
        }""")
        assert result["checked"] >= 10, result
        assert result["differences"] == [], result
    finally:
        page.close()


@pytest.mark.parametrize("width", (1440, 390, 320))
def test_component_gallery_respects_developer_mode(
    origin: str, chrome: Any, width: int,
) -> None:
    page = chrome.new_page(viewport={"width": width, "height": 900})
    try:
        page.goto(f"{origin}/component-gallery", wait_until="domcontentloaded")
        gallery = page.locator("#component-gallery")
        notice = page.locator("#gallery-disabled")
        link = page.locator('nav a[href="/component-gallery"]')
        assert not gallery.is_visible()
        assert notice.is_visible()
        assert not link.is_visible()
        page.locator("#developer-mode-toggle").evaluate(
            """node => { node.checked = true; node.dispatchEvent(new Event('change')); }"""
        )
        gallery.wait_for(state="visible")
        assert not notice.is_visible()
        inventory = gallery.locator("#gallery-inventory-status")
        assert "no unclassified style names" in inventory.inner_text(), (
            inventory.inner_text(),
            gallery.locator("#gallery-unclassified").all_text_contents(),
        )
        standard = gallery.locator("#gallery-standard")
        nonstandard = gallery.locator("#gallery-non-standard")
        assert standard.locator("[data-gallery-category='standard']").count() >= 8
        exceptions = nonstandard.locator("[data-gallery-category='non-standard']")
        assert exceptions.count() >= 14
        assert exceptions.evaluate_all(
            """nodes => nodes.every(node =>
                node.textContent.includes('Primary use:') &&
                node.textContent.includes('Standard bases:') &&
                node.textContent.includes('Intended overrides:') &&
                node.textContent.includes('Why non-standard:') &&
                node.textContent.includes('Used in:') &&
                [...node.querySelectorAll('a[href^="#gallery-"]')].length > 0 &&
                [...node.querySelectorAll('a[href^="#gallery-"]')].every(link =>
                    document.querySelector(link.getAttribute('href'))
                        ?.closest('[data-gallery-category="standard"]')
                ) &&
                node.querySelector('a[href]') &&
                node.querySelector('details code')
            )"""
        )
        search = gallery.locator("#gallery-filter")
        search.fill("scenario-decision-edge")
        assert gallery.locator("[data-gallery-family]:visible").count() == 1
        assert gallery.locator("[data-gallery-family='decision']").is_visible()
        search.fill("")
        # Verify that a change to the actual base rule reaches extensions
        # without requiring changes to their domain-specific selectors.
        assert gallery.evaluate(
            """gallery => {
                const selectors = [
                    '[aria-labelledby="gallery-surface-heading"] .rule-comparison-grid > .surface',
                    '[data-gallery-sample="decision"] .scenario-decision-node',
                    '[data-gallery-sample="objects"] .deployed-object-entry',
                    '[data-gallery-sample="unit-context"] .unit-history-date',
                    '[data-gallery-sample="unit-list"] .unit-extended-profile',
                    '[data-gallery-sample="unit-filter"] .unit-multi-panel'
                ];
                const samples = selectors.map(selector => gallery.querySelector(selector));
                if (samples.some(node => !node)) return false;
                const base = [...document.styleSheets].flatMap(sheet => [...sheet.cssRules])
                    .find(rule => rule.selectorText === '.surface');
                if (!base) return false;
                const original = base.style.getPropertyValue('border-radius');
                const priority = base.style.getPropertyPriority('border-radius');
                try {
                    base.style.setProperty('border-radius', '19px');
                    return samples.every(node => getComputedStyle(node).borderRadius === '19px');
                } finally {
                    base.style.setProperty('border-radius', original, priority);
                }
            }"""
        )
        assert gallery.evaluate(
            """gallery => {
                const controls = [...gallery.querySelectorAll(
                    '[data-gallery-sample="unit-filter"] .field-control'
                )];
                const native = gallery.querySelector('[data-gallery-sample="unit-filter"] select');
                const base = [...document.styleSheets].flatMap(sheet => [...sheet.cssRules])
                    .find(rule => rule.selectorText === 'select, input, .field-control');
                if (!native || !base || controls.length !== 2) return false;
                const original = base.style.getPropertyValue('border-radius');
                try {
                    base.style.setProperty('border-radius', '17px');
                    return [native, ...controls].every(node =>
                        getComputedStyle(node).borderRadius === '17px'
                    );
                } finally {
                    base.style.setProperty('border-radius', original);
                }
            }"""
        )
        assert gallery.evaluate(
            """gallery => {
                const selectors = [
                    '#gallery-data-rows .data-row-heading',
                    '[data-gallery-sample="weapon"] .data-row-heading',
                    '[data-gallery-sample="objects"] .data-row-heading'
                ];
                const samples = selectors.map(selector => gallery.querySelector(selector));
                const base = [...document.styleSheets].flatMap(sheet => [...sheet.cssRules])
                    .find(rule => rule.selectorText === '.data-row-heading');
                if (!base || samples.some(node => !node)) return false;
                const original = base.style.getPropertyValue('font-size');
                try {
                    base.style.setProperty('font-size', '19px');
                    return samples.every(node => getComputedStyle(node).fontSize === '19px');
                } finally {
                    base.style.setProperty('font-size', original);
                }
            }"""
        )
        assert gallery.evaluate(
            """gallery => {
                const controls = [...gallery.querySelectorAll(
                    '[data-gallery-sample="unit-filter"] button.button'
                )];
                const base = [...document.styleSheets].flatMap(sheet => [...sheet.cssRules])
                    .find(rule => rule.selectorText === '.button');
                if (!base || controls.length !== 4) return false;
                const original = base.style.getPropertyValue('font-weight');
                try {
                    base.style.setProperty('font-weight', '700');
                    // Inline actions deliberately inherit the surrounding label's weight.
                    return controls.filter(node => !node.classList.contains('button--inline'))
                        .every(node => getComputedStyle(node).fontWeight === '700');
                } finally {
                    base.style.setProperty('font-weight', original);
                }
            }"""
        )
        # Production tag renderers must share the surface frame even while their
        # tooltips retain a compact radius, stronger border and raised shadow.
        assert gallery.evaluate(
            """gallery => {
                const previews = [...gallery.querySelectorAll(
                    '#gallery-tags .maintained-reference-tooltip'
                )];
                const base = [...document.styleSheets].flatMap(sheet => [...sheet.cssRules])
                    .find(rule => rule.selectorText === '.surface');
                if (!base || previews.length === 0) return false;
                const original = base.style.getPropertyValue('background');
                try {
                    base.style.setProperty('background', 'rgb(17, 34, 51)');
                    return previews.every(node =>
                        node.matches('.surface.surface--raised') &&
                        getComputedStyle(node).backgroundColor === 'rgb(17, 34, 51)'
                    );
                } finally {
                    base.style.setProperty('background', original);
                }
            }"""
        )
        assert gallery.locator(".skill-card.reference-card.rule-definition-card").count() == 1
        state_card = gallery.locator(".state-card.reference-card.rule-definition-card")
        assert state_card.count() == 1
        assert state_card.locator(".detail-fact-heading").all_inner_texts() == [
            "Activation", "Effects", "Restrictions", "Cancellation",
        ]
        fact_group = gallery.locator(".skill-card .detail-fact-group").first
        assert fact_group.evaluate("node => getComputedStyle(node).display") == "grid"
        assert gallery.locator("#gallery-skill-types .skill-category-badge").count() == 6
        section = gallery.get_by_role("heading", name="Section heading", exact=True)
        fact = gallery.get_by_role("heading", name="Fact heading", exact=True)
        assert section.evaluate("node => getComputedStyle(node).fontSize") == "17px"
        assert fact.evaluate("node => getComputedStyle(node).fontSize") == "15px"
        tags = gallery.locator(
            "#gallery-skill-types .skill-category-badge, #gallery-tags .rule-tag"
        )
        assert tags.count() == 9
        assert tags.evaluate_all(
            "nodes => nodes.every(node => getComputedStyle(node).fontFamily.includes('Oxanium'))"
        )
        profile_tags = standard.locator("#gallery-profile-tags .rule-tag")
        assert profile_tags.count() == 7
        assert profile_tags.evaluate_all(
            """nodes => {
                const reference = getComputedStyle(
                    document.querySelector('#gallery-tags .rule-tag')
                );
                const properties = [
                    'fontFamily', 'fontSize', 'fontWeight', 'minHeight',
                    'padding', 'borderRadius', 'backgroundColor', 'color'
                ];
                return nodes.every(node => {
                    const style = getComputedStyle(node);
                    return properties.every(key => style[key] === reference[key]) &&
                        style.boxShadow.includes('1.5px');
                });
            }"""
        )
        assert profile_tags.evaluate_all(
            "nodes => new Set(nodes.map(node => getComputedStyle(node).boxShadow)).size === 7"
        )
        for tag, prefix in (
            (profile_tags.first, "Availability:"),
            (profile_tags.last, "Division:"),
        ):
            tag.focus()
            tooltip = page.locator("#" + tag.get_attribute("aria-describedby"))
            assert tooltip.is_visible()
            assert tooltip.inner_text().startswith(prefix)
        page.locator("#gallery-filter").focus()
        surfaces = gallery.locator('[aria-labelledby="gallery-surface-heading"]')
        headers = surfaces.locator(".surface > .surface-titlebar--subtle:first-child")
        assert headers.count() == 3
        assert headers.evaluate_all(
            """nodes => nodes.every(node => {
                const style = getComputedStyle(node);
                const parent = getComputedStyle(node.parentElement);
                return parseFloat(style.borderTopLeftRadius) ===
                    parseFloat(parent.borderTopLeftRadius) - parseFloat(parent.borderTopWidth)
                    && style.borderTopLeftRadius === style.borderTopRightRadius
                    && style.borderBottomWidth === '1px'
                    && parent.overflow === 'visible'
                    && style.fontFamily.startsWith('Oxanium')
                    && style.fontSize === getComputedStyle(document.documentElement).fontSize
                    && parseFloat(style.fontSize) >= parseFloat(
                        getComputedStyle(node.nextElementSibling).fontSize
                    );
            })"""
        )
        assert surfaces.locator(".surface-title:not(.surface-title--reference)").evaluate_all(
            """nodes => nodes.every(node => {
                const style = getComputedStyle(node);
                return style.fontFamily.startsWith("Oxanium") &&
                    style.fontSize === getComputedStyle(document.documentElement).fontSize &&
                    parseFloat(style.fontSize) >= parseFloat(
                        getComputedStyle(node.nextElementSibling).fontSize
                    );
            })"""
        )
        reference_title = surfaces.locator(".surface-title--reference")
        assert reference_title.evaluate(
            """node => {
                const style = getComputedStyle(node);
                return style.fontFamily.startsWith("Oxanium") &&
                    parseFloat(style.fontSize) > parseFloat(
                        getComputedStyle(document.documentElement).fontSize
                    );
            }"""
        )
        scenario = gallery.locator('[data-gallery-sample="scenario"]')
        assert scenario.locator(".scenario-setup-card").get_by_role(
            "heading", name="Forces and table",
        ).is_visible()
        assert scenario.locator(".scenario-marker-dimensions").get_by_role(
            "heading", name="Physical marker sizes",
        ).is_visible()
        assert scenario.locator(".scenario-fact--source-conflict").count() == 1
        assert "40 mm diameter" in scenario.locator(".scenario-marker-dimensions").inner_text()
        assert scenario.locator(".scenario-setup-grid > .section-stack > .surface").count() == 2
        assert scenario.locator(".scenario-setup-grid > .scenario-map-card").count() == 1
        assert scenario.locator(
            ".scenario-setup-card, .scenario-marker-dimensions, .scenario-map-card"
        ).evaluate_all(
            """nodes => {
                const base = document.querySelector(
                    '[aria-labelledby="gallery-surface-heading"] .rule-comparison-grid > .surface'
                );
                return nodes.length === 3 && nodes.every(node =>
                    ['border', 'borderRadius', 'backgroundColor', 'boxShadow'].every(property =>
                        getComputedStyle(node)[property] === getComputedStyle(base)[property]
                    ) &&
                    ['fontFamily', 'fontSize', 'fontWeight', 'lineHeight', 'padding',
                     'backgroundColor', 'color'].every(property =>
                        getComputedStyle(node.firstElementChild)[property] ===
                        getComputedStyle(base.firstElementChild)[property]
                    )
                );
            }"""
        )
        objectives = scenario.locator(".scenario-objective")
        assert objectives.count() == 3
        assert objectives.locator("header .rule-tag--objective-points").all_inner_texts() == [
            "2 OP max", "6 OP max", "3 OP max",
        ]
        timing = objectives.locator(".surface-body .rule-tag--objective-timing")
        assert timing.all_inner_texts() == [
            "Scored immediately", "End of each Game Round", "End of game",
        ]
        round_caps = objectives.locator(".surface-body .rule-tag--objective-points")
        assert round_caps.all_inner_texts() == ["2 OP max per round"]
        assert objectives.locator(".scenario-awards li > strong:first-child").all_inner_texts() == [
            "2 OP", "2 OP", "3 OP", "1 OP",
        ]
        assert objectives.evaluate_all(
            """nodes => nodes.every(node => {
                const header = node.querySelector('header');
                const title = header.firstElementChild.getBoundingClientRect();
                const tag = header.querySelector('.rule-tag').getBoundingClientRect();
                return tag.left >= title.right - 1 &&
                    Math.abs(title.top - tag.top) <= 1 &&
                    tag.right <= header.getBoundingClientRect().right;
            })"""
        )
        assert timing.evaluate_all(
            """nodes => {
                const root = document.documentElement;
                const original = root.dataset.theme;
                try {
                    return ['light', 'dark'].every(theme => {
                        root.dataset.theme = theme;
                        return new Set(nodes.map(node =>
                            getComputedStyle(node).backgroundColor
                        )).size === 3;
                    });
                } finally {
                    if (original === undefined) delete root.dataset.theme;
                    else root.dataset.theme = original;
                }
            }"""
        )
        cards = gallery.locator("#gallery-catalog-cards > .catalog-card")
        assert cards.count() == 2
        first, second = cards.nth(0).bounding_box(), cards.nth(1).bounding_box()
        assert first is not None and second is not None
        actions = gallery.locator("#gallery-catalog-cards .catalog-card-actions")
        if width == 1440:
            assert abs(first["y"] - second["y"]) <= 1
            assert second["x"] >= first["x"] + first["width"]
            assert actions.evaluate_all(
                "nodes => Math.abs(nodes[0].getBoundingClientRect().bottom - "
                "nodes[1].getBoundingClientRect().bottom) <= 1"
            )
        else:
            assert second["y"] >= first["y"] + first["height"]
            assert actions.first.evaluate(
                "node => getComputedStyle(node).flexDirection"
            ) == "column"
        fields = gallery.locator("#gallery-paired-fields > .field")
        assert fields.count() == 2
        labels = gallery.locator("#gallery-paired-fields label")
        assert labels.evaluate_all(
            "nodes => getComputedStyle(nodes[0]).fontSize === getComputedStyle(nodes[1]).fontSize"
        )
        first_field, second_field = fields.nth(0).bounding_box(), fields.nth(1).bounding_box()
        assert first_field is not None and second_field is not None
        if width == 1440:
            assert abs(first_field["y"] - second_field["y"]) <= 1
        else:
            assert second_field["y"] >= first_field["y"] + first_field["height"]
        divided = gallery.locator("#gallery-divided-list .divided-list").first
        assert divided.evaluate("node => getComputedStyle(node).gap") == "1px"
        tiles = gallery.locator("#gallery-result-tiles")
        assert tiles.evaluate("node => node.scrollWidth <= node.clientWidth + 1")
        assert tiles.locator(".divided-list-item").first.evaluate(
            "node => getComputedStyle(node).flexWrap"
        ) == "wrap"
        configuration = gallery.locator("#gallery-configuration")
        assert configuration.evaluate("node => getComputedStyle(node).flexDirection") == (
            "row" if width > 760 else "column"
        )
        facts = gallery.locator("#gallery-fact-list")
        assert facts.locator(".fact-list--compact .fact-row").count() == 2
        assert facts.locator(".fact-list--statistics .fact-row").count() == 4
        assert facts.locator(".fact-list--statistics dd").first.evaluate(
            "node => getComputedStyle(node).textAlign"
        ) == "center"
        assert facts.locator(".surface-body--ruled").evaluate(
            "node => getComputedStyle(node).borderTopWidth"
        ) == "1px"
        disclosure_example = gallery.locator("#gallery-disclosure")
        toggle = disclosure_example.locator("summary")
        assert "▸" in toggle.evaluate("node => getComputedStyle(node, '::before').content")
        toggle.focus()
        assert toggle.evaluate("node => node.matches(':focus-visible')")
        toggle.press("Enter")
        assert disclosure_example.evaluate("node => node.open")
        assert "▾" in toggle.evaluate("node => getComputedStyle(node, '::before').content")
        toggle.press("Space")
        assert not disclosure_example.evaluate("node => node.open")
        stack = gallery.locator("#gallery-section-stack")
        assert stack.evaluate("node => getComputedStyle(node).rowGap") == "20px"
        assert stack.locator(".surface-titlebar").evaluate(
            "node => getComputedStyle(node).flexDirection"
        ) == ("column" if width <= 600 else "row")
        inset = gallery.locator("#gallery-inset-panel")
        assert inset.evaluate("node => getComputedStyle(node).paddingLeft") == (
            "24px" if width > 700 else "16px"
        )
        assert inset.evaluate("node => getComputedStyle(node).rowGap") == "16px"
        assert inset.locator("p.detail-copy").evaluate(
            "node => getComputedStyle(node).marginTop"
        ) == "0px"
        note = gallery.locator("#gallery-supplementary")
        assert note.locator(".surface-note--before").evaluate(
            "node => getComputedStyle(node).borderBottomWidth"
        ) == "1px"
        assert note.locator(".surface-note--after").evaluate(
            "node => getComputedStyle(node).borderTopWidth"
        ) == "1px"
        single = gallery.locator("#gallery-single-filter .field")
        assert single.evaluate("node => node.offsetWidth <= 420")
        assert single.evaluate("node => node.offsetWidth <= node.parentElement.clientWidth")
        profile_layout = gallery.locator("#gallery-profile-layout")
        assert profile_layout.locator(".unit-army-profile").evaluate(
            "node => node.closest('.unit-detail') === null"
        )
        profile_tables = profile_layout.locator(".data-table--profile-detail")
        assert profile_tables.count() == 2
        for profile_table in profile_tables.all():
            detail_row = profile_table.locator("tbody tr:not(.profile-summary)").first
            if width > 600 or width <= 400:
                assert detail_row.evaluate("node => getComputedStyle(node).display") == (
                    "grid" if width <= 400 else "table-row"
                )
            if width <= 400:
                label = detail_row.locator("th").bounding_box()
                value = detail_row.locator("td").bounding_box()
                assert label is not None and value is not None
                assert value["y"] >= label["y"] + label["height"] - 1
        army_summary = profile_layout.locator(".unit-army-profile > summary")
        assert "▾" in army_summary.evaluate("node => getComputedStyle(node, '::before').content")
        army_summary.press("Enter")
        assert not profile_layout.locator(".unit-army-profile").evaluate("node => node.open")
        army_summary.press("Enter")
        assert profile_layout.locator(".unit-army-profile").evaluate("node => node.open")
        native = gallery.locator("#gallery-native-statistics")
        stacked = gallery.locator("#gallery-stacked-statistics")
        assert native.locator("tbody tr").evaluate(
            "node => getComputedStyle(node).display"
        ) == "table-row"
        assert stacked.locator("tbody tr").evaluate(
            "node => getComputedStyle(node).display"
        ) == ("grid" if width <= 600 else "table-row")
        assert stacked.locator("thead").is_visible() == (width > 600)
        assert stacked.locator("td").first.evaluate(
            "node => getComputedStyle(node, '::before').content"
        ) == ('"Ammunition"' if width <= 600 else "none")
        assert native.evaluate("node => node.parentElement.scrollWidth >= node.offsetWidth")
        fixed = gallery.locator("#gallery-fixed-comparison")
        assert fixed.evaluate("node => getComputedStyle(node).tableLayout") == "fixed"
        assert fixed.locator("tbody td").first.evaluate(
            "node => getComputedStyle(node).verticalAlign"
        ) == "top"
        usage = gallery.locator("#gallery-unit-usage .table-viewport table")
        assert usage.locator("caption").text_content() == "Sample Unit usage"
        assert usage.locator("thead th").all_text_contents() == ["Unit", "Armies", "ID"]
        assert usage.locator("tbody th").inner_text() == "Zeros"
        definition = gallery.locator("#gallery-definition > .skill-reference-entry")
        compare = definition.locator(".catalog-comparisons")
        relations = definition.locator(".rules-relations")
        left, right = compare.bounding_box(), relations.bounding_box()
        assert left is not None and right is not None
        if width == 1440:
            assert abs(left["y"] - right["y"]) <= 1
            assert right["x"] >= left["x"] + left["width"]
        else:
            assert right["y"] >= left["y"] + left["height"]
        assert compare.locator(".detail-fact-heading--section").count() == 1
        assert relations.locator(".detail-fact-heading--section").count() == 1
        headings = definition.locator(
            ".catalog-comparisons > .detail-fact-heading, "
            ".rules-relations > .detail-fact-heading, "
            ".usage-section-group > .detail-heading, "
            ".reference-source-group > .detail-fact-heading"
        )
        assert headings.count() == 4
        assert len(set(headings.evaluate_all(
            "nodes => nodes.map(node => getComputedStyle(node).fontSize)"
        ))) == 1
        disclosure = definition.locator(".usage-section-group details")
        assert "Illustrative variant · 1 unit" in disclosure.locator("summary").inner_text()
        assert disclosure.locator("table").count() == 0
        disclosure.locator("summary").click()
        disclosure.locator("table").wait_for(state="visible")
        assert disclosure.locator("caption").text_content() == "Sample usage disclosure"
        assert definition.locator(".reference-source-group").inner_text().endswith(
            "Illustrative rulebook, p. 12"
        )
        notes = definition.locator(".skill-source-notes .source-note-card")
        assert notes.count() == 3
        assert notes.filter(has_text="Uncertain").count() == 1
        assert notes.filter(has_text="Reviewed").count() == 1
        assert notes.filter(has_text="Context").count() == 1
        links = definition.locator('.skill-card a[href^="#skill-source-note-"]')
        assert links.count() == 3
        for link in links.all():
            href = link.get_attribute("href")
            assert href and definition.locator(href).count() == 1
        checkbox = gallery.get_by_role("checkbox", name="Checkbox", exact=True)
        assert checkbox.evaluate("node => node.getBoundingClientRect().width") == 16
        checkbox.check()
        assert checkbox.is_checked()
        badge = gallery.locator(".rule-tag--weapon-property").first
        badge.hover()
        tooltip = page.locator("#" + badge.get_attribute("aria-describedby"))
        assert tooltip.is_visible()
        assert tooltip.inner_text().startswith("Weapon Property:")
        page.mouse.move(0, 0)
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth + 1")
        page.reload(wait_until="domcontentloaded")
        gallery.wait_for(state="visible")
        page.locator("#developer-mode-toggle").evaluate(
            """node => { node.checked = false; node.dispatchEvent(new Event('change')); }"""
        )
        assert not gallery.is_visible()
        assert notice.is_visible()
    finally:
        page.close()


@pytest.mark.parametrize("width", (1440, 320))
def test_reference_pages_use_shared_unit_usage_table(
    origin: str, chrome: Any, width: int,
) -> None:
    page = chrome.new_page(viewport={"width": width, "height": 900})
    try:
        for path, caption in (
            ("/skills/dodge", "Units using this skill variant"),
            ("/weapons/plasma-carbine", "Units using this variant"),
        ):
            page.goto(origin + path, wait_until="domcontentloaded")
            section = page.locator(".usage-section-group details.army-profile").first
            section.wait_for(state="visible")
            assert section.locator(".usage-disclosure-title").count() == 1
            assert section.locator("table").count() == 0
            assert section.evaluate(
                "node => node.parentElement.classList.contains('reading-width')"
            )
            section.evaluate("node => { node.open = true; }")
            table = section.locator(".table-viewport > table")
            table.wait_for(state="visible")
            assert table.locator("caption").text_content() == caption
            assert table.locator("thead th").all_text_contents() == ["Unit", "Armies", "ID"]
            assert table.locator("tbody th.table-column--primary").count() > 0
            assert table.locator("tbody td").first.evaluate(
                "node => getComputedStyle(node).verticalAlign"
            ) == "top"
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth + 1")
    finally:
        page.close()


@pytest.mark.parametrize("width", (601, 600, 320))
def test_responsive_statistics_use_explicit_layout_policy(
    origin: str, chrome: Any, width: int,
) -> None:
    page = chrome.new_page(viewport={"width": width, "height": 900})
    try:
        cases = (
            ("/weapons/plasma-carbine", ".weapon-card .weapon-statline tbody tr", False),
            ("/weapons/plasma-carbine", ".weapon-card .weapon-ranges tbody tr", False),
            ("/weapons/armed-turret", ".special-weapon-statline tbody tr", True),
            ("/units/401?army_id=503", ".army-profile[open] .loadout-table .profile-summary", True),
        )
        for path, selector, stacks in cases:
            page.goto(origin + path, wait_until="domcontentloaded")
            row = page.locator(selector).first
            row.wait_for(state="visible")
            expected = "grid" if stacks and width <= 600 else "table-row"
            assert row.evaluate("node => getComputedStyle(node).display") == expected
            cell = row.locator("td[data-label]").first
            label = cell.get_attribute("data-label")
            assert cell.evaluate("node => getComputedStyle(node, '::before').content") == (
                json.dumps(label) if expected == "grid" else "none"
            )
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth + 1")
    finally:
        page.close()


@pytest.mark.parametrize("width", (1440, 601, 600, 400, 390, 320))
def test_unit_profile_detail_rows_and_movement_geometry(
    origin: str, chrome: Any, width: int,
) -> None:
    page = chrome.new_page(viewport={"width": width, "height": 900})
    try:
        page.goto(origin + "/units/401?army_id=503", wait_until="domcontentloaded")
        general = page.locator(".general-profile .data-table--profile-detail").first
        general.wait_for(state="visible")
        opened = page.locator(".unit-army-profile[open]").first
        opened.wait_for(state="visible")
        army_index = opened.evaluate(
            "node => [...document.querySelectorAll('.unit-army-profile')].indexOf(node)"
        )
        army = page.locator(".unit-army-profile").nth(army_index)
        for table in (general, army.locator(".profile-details-table").first,
                      army.locator(".loadout-table").first):
            assert table.evaluate("node => node.classList.contains('data-table--profile-detail')")
            row = table.locator("tbody tr:not(.profile-summary)").first
            if width <= 400:
                assert row.evaluate("node => getComputedStyle(node).display") == "grid"
                assert row.evaluate("""node => {
                  const cells = node.children;
                  return cells[1].getBoundingClientRect().top
                    >= cells[0].getBoundingClientRect().bottom - 1;
                }""")
        summary = army.locator(":scope > summary")
        assert "▾" in summary.evaluate("node => getComputedStyle(node, '::before').content")
        summary.press("Space")
        assert not army.evaluate("node => node.open")
        summary.press("Space")
        assert army.evaluate("node => node.open")
        for distance in ("cm", "in"):
            page.evaluate("unit => document.documentElement.dataset.distanceUnit = unit", distance)
            assert general.locator(".attribute-statline").evaluate(
                "node => getComputedStyle(node).gridTemplateColumns.split(' ')[0]"
            ) == ("76px" if distance == "cm" else "56px")
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth + 1")
    finally:
        page.close()


@pytest.mark.parametrize("width", (1440, 900, 390, 320))
def test_reference_description_spacing_matches_index(
    origin: str, chrome: Any, width: int,
) -> None:
    page = chrome.new_page(viewport={"width": width, "height": 900})
    try:
        geometry = []
        for catalog, slugs in (
            ("weapons", ("plasma-carbine", "ap-exp-cc-weapon")),
            ("skills", ("dodge", "stealth")),
        ):
            page.goto(f"{origin}/{catalog}", wait_until="domcontentloaded")
            index_gap = page.locator(".intro-copy").first.evaluate(
                "node => node.getBoundingClientRect().top "
                "- document.querySelector('.intro h1').getBoundingClientRect().bottom"
            )
            for slug in slugs:
                page.goto(f"{origin}/{catalog}/{slug}", wait_until="domcontentloaded")
                description = page.locator(".reference-description > .detail-copy").first
                description.wait_for(state="visible")
                detail_gap = description.evaluate(
                    "node => node.getBoundingClientRect().top "
                    "- document.querySelector('.intro h1').getBoundingClientRect().bottom"
                )
                assert abs(detail_gap - index_gap) <= 1, (width, slug, index_gap, detail_gap)
                card = page.locator(".reference-card").first
                card.wait_for(state="visible")
                geometry.append(card.evaluate("""node => {
                  const style = getComputedStyle(node);
                  const header = getComputedStyle(node.querySelector('.rules-card-titlebar'));
                  return [style.borderTopWidth, style.boxShadow,
                          header.paddingTop, header.paddingLeft];
                }"""))
                gap = card.evaluate("""node => node.getBoundingClientRect().top
                  - document.querySelector('.reference-description').getBoundingClientRect().bottom
                """)
                assert abs(gap - 20) <= 1, (width, slug, gap)
        assert all(style == geometry[0] for style in geometry), (width, geometry)
    finally:
        page.close()


def _assert_weapon_page_hierarchy(page: Any, slug: str) -> None:
    intro = page.locator("#item-content > .weapon-description")
    assert intro.count() == 1, slug
    assert intro.inner_text().strip(), slug
    assert intro.evaluate("node => node === node.parentElement.firstElementChild"), slug
    assert page.get_by_role("heading", name="Rules reference", exact=True).count() == 0, slug
    sources = page.locator("#item-content > .weapon-sources")
    if sources.count():
        assert sources.evaluate("node => node === node.parentElement.lastElementChild"), slug
    assert page.locator(".weapon-description .rules-source-citations").count() == 0, slug
    assert page.locator(".weapon-description .rules-relations").count() == 0, slug


def test_all_published_multi_profile_weapon_statlines_render_on_mobile(
    origin: str, chrome: Any, multi_profile_weapons: list[dict[str, Any]],
) -> None:
    """All published multi-profile source rows must reach their own rendered card."""
    page = chrome.new_page(viewport={"width": 390, "height": 900})
    errors: list[str] = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    try:
        for weapon in multi_profile_weapons:
            slug = weapon["slug"]
            expected = [
                [
                    profile.get("mode") or profile.get("name") or variant["name"],
                    _ammunition_display(profile),
                    _stat_display(profile.get("burst")),
                    _stat_display(profile.get("damage")),
                    _saving_display(profile),
                    profile.get("profile") or "",
                ]
                for variant in weapon["weapon_variants"]
                for profile in variant["profiles"]
            ]
            page.goto(f"{origin}/weapons/{slug}", wait_until="domcontentloaded")
            page.locator("#item-content").wait_for(state="visible", timeout=15000)
            _assert_weapon_page_hierarchy(page, slug)
            actual = page.locator(".weapon-variant .weapon-profile").evaluate_all(
                """(cards) => cards.map((card) => {
                  const cell = (label) => card.querySelector(
                    '.weapon-statline tbody td[data-label="' + label + '"]'
                  )?.innerText ?? '';
                  const profileRow = [...card.querySelectorAll('.data-row')].find(
                    row => row.querySelector('.data-row-heading')?.textContent === 'Profile'
                  );
                  return [
                    card.querySelector('h4')?.textContent ?? '',
                    cell('Ammunition'), cell('B'), cell('PS'), cell('Saving'),
                    profileRow?.querySelector('.data-row-value')?.textContent ?? ''
                  ];
                })"""
            )
            assert actual == expected, (slug, actual, expected)
            source_profiles = [
                profile for variant in weapon["weapon_variants"]
                for profile in variant["profiles"]
            ]
            for card, profile in zip(
                page.locator(".weapon-variant .weapon-profile").all(),
                source_profiles,
                strict=True,
            ):
                expected_modifiers = _expected_range_modifiers(profile)
                assert card.locator(".weapon-ranges tbody td").all_text_contents() == (
                    expected_modifiers if any(expected_modifiers) else []
                ), (slug, profile["mode"], expected_modifiers)
                assert _rendered_weapon_trait_groups(card) == (
                    _expected_weapon_trait_groups(profile)
                ), (slug, profile["mode"])
                parts = profile.get("ammunition_parts")
                if not isinstance(parts, list):
                    continue
                expected_links = []
                for part in parts:
                    reference = part.get("public_reference") or {}
                    href = reference.get("href")
                    if not href and reference.get("catalog") and reference.get("id"):
                        href = f"/{reference['catalog']}/{reference['id']}"
                    if href:
                        expected_links.append((part["text"], href))
                links = card.locator('.weapon-statline td[data-label="Ammunition"] a')
                actual_links = [
                    (link.text_content(), link.get_attribute("href"))
                    for link in links.all()
                ]
                assert actual_links == expected_links, (slug, profile["mode"])
            assert page.evaluate(
                "() => document.documentElement.scrollWidth <= window.innerWidth + 1"
            ), slug
        assert not errors, errors
    finally:
        page.close()

def test_published_weapon_profiles_preserve_source_metadata(
    published_weapons: list[dict[str, Any]],
) -> None:
    """Full published source-row parity; curated rules remain a separate layer."""
    root = Path(__file__).resolve().parents[1]
    source_rows: dict[tuple[int, str | None], list[dict[str, Any]]] = defaultdict(list)
    with sqlite3.connect(
        f"{(root / 'data/generated/army.db').resolve().as_uri()}?mode=ro",
        uri=True,
    ) as connection:
        connection.row_factory = sqlite3.Row
        rows = connection.execute(
            "SELECT id, name, mode, type, ammunition, burst, damage, "
            "saving, savingNum, profile, properties, distance "
            "FROM metadata_weapons"
        ).fetchall()
    for row in rows:
        source_rows[(row["id"], row["mode"])].append(dict(row))

    checked = 0
    profileless = []
    for weapon in published_weapons:
        flat = [
            profile for variant in weapon["weapon_variants"]
            for profile in variant["profiles"]
        ]
        assert flat == weapon["profiles"], weapon["slug"]
        if not flat:
            profileless.append(weapon["slug"])
            continue
        for profile in flat:
            key = (profile["id"], profile["mode"])
            candidates = source_rows.get(key, [])
            assert candidates, (weapon["slug"], key)
            comparable = {
                "id": profile["id"],
                "name": profile["name"],
                "mode": profile["mode"],
                "type": profile["type"],
                "ammunition": profile["ammunition_source_id"],
                "burst": profile["burst"],
                "damage": profile["damage"],
                "saving": profile["saving"],
                "savingNum": profile["saving_num"],
                "profile": profile["profile"],
            }
            matching = [
                row for row in candidates
                if all(row[column] == value for column, value in comparable.items())
            ]
            assert matching, (weapon["slug"], key, comparable, candidates)
            source = matching[0]
            assert [
                reference["label"] for reference in profile.get("trait_references", [])
            ] == profile["traits"], (weapon["slug"], key, profile["traits"])
            for source_column, api_key, default in (
                ("properties", "traits", []),
                ("distance", "ranges", {}),
            ):
                raw = source[source_column]
                decoded = json.loads(raw) if isinstance(raw, str) else (
                    default if raw is None else raw
                )
                assert decoded == profile[api_key], (
                    weapon["slug"], key, api_key, decoded, profile[api_key]
                )
            checked += 1
    assert checked >= 100, checked
    # SymbioBomb has a reviewed rules card but no standalone chart statline.
    assert "symbiobomb" in profileless



def _expected_range_modifiers(profile: dict[str, Any]) -> list[str]:
    ranges = sorted(
        (
            band for band in (profile.get("ranges") or {}).values()
            if isinstance(band, dict) and band.get("max") is not None
        ),
        key=lambda band: float(band["max"]),
    )
    modifiers = []
    for maximum in (20, 40, 60, 80, 100, 120, 240):
        matching = next(
            (band for band in ranges if float(band["max"]) >= maximum),
            None,
        )
        modifiers.append(
            "" if matching is None and not ranges
            else "--" if matching is None
            else str(matching["mod"]) if matching.get("mod") is not None
            else ""
        )
    return modifiers


@pytest.mark.parametrize("shard", [0, 1, 2])
def test_all_published_single_profile_weapon_cards_at_mobile_width(
    origin: str, chrome: Any, published_weapons: list[dict[str, Any]], shard: int,
) -> None:
    """Shard the full published single-profile browser audit for bounded check runs."""
    singles = [weapon for weapon in published_weapons if len(weapon["profiles"]) == 1]
    assert len(singles) >= 20, len(singles)
    selected = singles[shard::3]
    assert selected
    page = chrome.new_page(viewport={"width": 390, "height": 900})
    errors: list[str] = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    try:
        for weapon in selected:
            slug = weapon["slug"]
            (variant,) = weapon["weapon_variants"]
            (profile,) = variant["profiles"]
            page.goto(f"{origin}/weapons/{slug}", wait_until="domcontentloaded")
            page.locator("#item-content").wait_for(state="visible", timeout=15000)
            _assert_weapon_page_hierarchy(page, slug)
            cards = page.locator(".weapon-variant .weapon-profile")
            assert cards.count() == 1, slug
            card = cards.first
            observed = card.evaluate(
                """(card) => {
                  const cell = label => card.querySelector(
                    '.weapon-statline tbody td[data-label="' + label + '"]'
                  )?.innerText ?? '';
                  const profileRow = [...card.querySelectorAll('.data-row')].find(
                    row => row.querySelector('.data-row-heading')?.textContent === 'Profile'
                  );
                  return [
                    card.querySelector('h4')?.textContent ?? '',
                    cell('Ammunition'), cell('B'), cell('PS'), cell('Saving'),
                    profileRow?.querySelector('.data-row-value')?.textContent ?? ''
                  ];
                }"""
            )
            expected = [
                profile.get("mode") or profile.get("name") or variant["name"],
                _ammunition_display(profile),
                _stat_display(profile.get("burst")),
                _stat_display(profile.get("damage")),
                _saving_display(profile),
                profile.get("profile") or "",
            ]
            assert observed == expected, (slug, observed, expected)

            source_modifiers = _expected_range_modifiers(profile)
            rendered_range = card.locator(".weapon-ranges tbody td").all_text_contents()
            assert rendered_range == (
                source_modifiers if any(source_modifiers) else []
            ), (slug, rendered_range, source_modifiers)
            assert _rendered_weapon_trait_groups(card) == (
                _expected_weapon_trait_groups(profile)
            ), (slug, profile["mode"])

            parts = profile.get("ammunition_parts")
            if isinstance(parts, list):
                expected_links = []
                for part in parts:
                    reference = part.get("public_reference") or {}
                    href = reference.get("href")
                    if not href and reference.get("catalog") and reference.get("id"):
                        href = f"/{reference['catalog']}/{reference['id']}"
                    if href:
                        expected_links.append((part["text"], href))
                actual_links = [
                    (link.text_content(), link.get_attribute("href"))
                    for link in card.locator(
                        '.weapon-statline td[data-label="Ammunition"] a'
                    ).all()
                ]
                assert actual_links == expected_links, (slug, actual_links, expected_links)
            assert page.evaluate(
                "() => document.documentElement.scrollWidth <= window.innerWidth + 1"
            ), slug
        assert not errors, errors
    finally:
        page.close()


def test_profileless_symbiobomb_still_exposes_reviewed_rules(
    origin: str, chrome: Any, published_weapons: list[dict[str, Any]],
) -> None:
    weapon = next(weapon for weapon in published_weapons if weapon["slug"] == "symbiobomb")
    assert weapon["profiles"] == []
    assert any(rule["id"] == "weapon:symbiobomb" for rule in weapon["rules"])
    page = chrome.new_page(viewport={"width": 390, "height": 900})
    try:
        page.goto(f"{origin}/weapons/symbiobomb", wait_until="domcontentloaded")
        page.locator("#item-content").wait_for(state="visible", timeout=15000)
        assert page.locator(".weapon-variant .weapon-profile").count() == 0
        article = page.locator('[id="rule-weapon-symbiobomb"]')
        article.wait_for(state="visible")
        assert "SymbioBomb" in article.inner_text()
    finally:
        page.close()


@pytest.mark.parametrize("width", (1440, 390, 320))
@pytest.mark.parametrize("theme", ("light", "dark"))
def test_pheroware_chart_citations_and_variant_scope_in_normal_browser(
    origin: str, chrome: Any, width: int, theme: str,
) -> None:
    page = chrome.new_page(viewport={"width": width, "height": 900})
    page.add_init_script(f"sessionStorage.setItem('infinity-db-theme', '{theme}')")
    errors: list[str] = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    try:
        response = page.request.get(f"{origin}/api/weapons/pt")
        assert response.status == 200
        item = response.json()
        variants = {variant["id"]: variant for variant in item["weapon_variants"]}
        assert set(variants) == {203, 204, 205}
        owners = {variant["item_id"]: variant for variant in item["variants"]}
        assert set(owners) == set(variants)
        assert [rule["id"] for rule in owners[203]["rules"]] == ["weapon:pt-endgame"]
        assert all(not owners[source_id].get("rules") for source_id in (204, 205))

        page.goto(f"{origin}/weapons", wait_until="domcontentloaded")
        entry = page.locator('#catalog-list a[href="/weapons/pt"]')
        entry.wait_for(state="visible", timeout=30000)
        entry.focus()
        assert entry.evaluate("node => document.activeElement === node")
        entry.press("Enter")
        page.wait_for_url(f"{origin}/weapons/pt", timeout=30000)
        family = page.locator("#rule-weapon-pt")
        family.wait_for(state="visible", timeout=30000)
        assert page.locator("html").get_attribute("data-theme") == theme
        variant_section = page.locator(".weapon-supplements")
        assert variant_section.locator("#rule-weapon-pt-endgame").count() == 1

        for identity in ("weapon-pt", "weapon-pt-endgame"):
            citations = page.locator(
                f'[data-rule-source-for="rule-{identity}"] .rules-source-citations'
            )
            citations.wait_for(state="visible", timeout=30000)
            assert "p. 182" in citations.inner_text()
            assert "p. 181" not in citations.inner_text()
            source = citations.locator("a")
            assert source.count() == 1
            assert source.get_attribute("href") == (
                "https://experience.corvusbelli.com/en/infinity/resources"
            )
            source.focus()
            assert source.evaluate("node => document.activeElement === node")

        for source_id, variant in variants.items():
            assert len(variant["profiles"]) == 1
            profile = variant["profiles"][0]
            title = profile.get("mode") or profile.get("name") or variant["name"]
            card = page.locator(".weapon-profile").filter(
                has=page.get_by_role("heading", name=title, exact=True),
            )
            assert card.count() == 1, (source_id, title)
            assert card.locator("#rule-weapon-pt-endgame").count() == 0
        assert page.evaluate(
            "() => document.documentElement.scrollWidth <= innerWidth + 1"
        ), (width, theme)
        assert not errors, (width, theme, errors)
    finally:
        page.close()


@pytest.mark.parametrize("width", [1440, 390])
def test_kobra_conflicting_sources_stay_visible_on_cc_mode_only(
    origin: str, chrome: Any, width: int,
) -> None:
    page = chrome.new_page(viewport={"width": width, "height": 900})
    try:
        page.goto(f"{origin}/weapons/kobra-pistol", wait_until="domcontentloaded")
        page.locator("#item-content").wait_for(state="visible", timeout=15000)
        bs = page.locator(".weapon-profile").filter(
            has=page.get_by_role("heading", name="BS Mode", exact=True)
        )
        cc = page.locator(".weapon-profile").filter(
            has=page.get_by_role("heading", name="CC Mode", exact=True)
        )
        assert bs.count() == cc.count() == 1
        bs_key = bs.get_attribute("data-weapon-profile")
        cc_key = cc.get_attribute("data-weapon-profile")
        bs_supplement = page.locator(f'.weapon-mode-supplement[data-weapon-profile="{bs_key}"]')
        cc_supplement = page.locator(f'.weapon-mode-supplement[data-weapon-profile="{cc_key}"]')
        assert bs_supplement.locator('[id="rule-weapon-kobra-pistol-cc"]').count() == 0
        assert bs.locator('td[data-label="Ammunition"]').inner_text() == "Shock"
        assert cc.locator('td[data-label="Saving"]').inner_text() == "ARM × 2"
        card = cc_supplement.locator('[id="rule-weapon-kobra-pistol-cc"]')
        card.wait_for(state="visible")
        sources = page.locator('[data-rule-source-for="rule-weapon-kobra-pistol-cc"]')
        notes = sources.locator(".rules-source-note").all_inner_texts()
        assert len(notes) == 2
        assert "Saving Rolls" in notes[0]
        assert "publication conflict unresolved" in notes[1]
        assert "Anti-materiel" in notes[1]
        assert "p. 182" in sources.inner_text()
        assert page.evaluate(
            "() => document.documentElement.scrollWidth <= window.innerWidth + 1"
        ), width
    finally:
        page.close()

def test_katyusha_pdf_unsigned_mod_keeps_reviewed_plus_three_in_browser(
    origin: str, chrome: Any,
) -> None:
    root = Path(__file__).resolve().parents[1]
    review = json.loads(
        (root / "config/validation/weapon-range-source-review.json")
        .read_text(encoding="utf-8")
    )
    (candidate,) = review["candidates"]
    assert candidate["name"] == "Katyusha MRL"
    assert candidate["pdfUnsignedLabel"] == "3"
    assert candidate["resolvedRangeMod"] == "+3"
    assert candidate["classification"] == "confirmed-pdf-sign-omission"
    page = chrome.new_page(viewport={"width": 390, "height": 900})
    try:
        page.goto(f"{origin}/weapons/katyusha-mrl", wait_until="domcontentloaded")
        page.locator("#item-content").wait_for(state="visible", timeout=15000)
        actual = page.locator(
            ".weapon-profile .weapon-ranges tbody td"
        ).all_inner_texts()
        assert actual == ["-3", "+3", "+3", "0", "0", "-6", "--"]
        assert page.evaluate(
            "() => document.documentElement.scrollWidth <= window.innerWidth + 1"
        )
    finally:
        page.close()


@pytest.mark.parametrize("slug", (
    "ap-mine", "e-m-mine", "monofilament-mine",
    "para-mine", "shock-mine", "viral-mine",
))
def test_mine_object_silhouette_sources_remain_disclosed(
    origin: str, chrome: Any, slug: str,
) -> None:
    page = chrome.new_page(viewport={"width": 390, "height": 900})
    errors: list[str] = []
    failed_requests: list[str] = []
    api_responses: list[str] = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.on(
        "requestfailed",
        lambda request: failed_requests.append(f"{request.url}: {request.failure}"),
    )
    page.on(
        "response",
        lambda response: api_responses.append(f"{response.status} {response.url}")
        if "/api/weapons/" in response.url or "/api/visible-unit-ids" in response.url
        else None,
    )
    try:
        url = f"{origin}/weapons/{slug}"
        page.goto(url, wait_until="domcontentloaded")
        rule = page.locator('[id="rule-weapon-mines"]')
        try:
            rule.wait_for(state="visible", timeout=45000)
        except Exception as exc:
            status = page.locator("#item-status").inner_text(timeout=2500)
            content_hidden = page.locator("#item-content").is_hidden(timeout=2500)
            raise AssertionError(
                f"{slug} at 390px: {url}; status={status!r}; "
                f"content hidden={content_hidden}; API responses={api_responses!r}; "
                f"page errors={errors!r}; failed requests={failed_requests!r}"
            ) from exc
        note = page.locator(
            '[data-rule-source-for="rule-weapon-mines"] .rules-source-note'
        ).first
        assert note.is_visible()
        content = note.inner_text()
        assert "S0" in content and "S1" in content
        assert "No official correction or source precedence has been confirmed" in content
        assert not errors, errors
    finally:
        page.close()

# The auxiliary Weapon Chart object names are not necessarily the item carried by
# a Trooper (notably Disco Ball/Disco Baller). Keep their source identity and
# deployed object's mode separate. The tuple pins Army's S, not source precedence.
AUXILIARY_OBJECTS = (
    ("AP Mine", None, 1, 181),
    ("Cybermine", None, 0, 181),
    ("Drop Bears", "Deployable Mode", 0, 181),
    ("E/M Mine", None, 1, 181),
    ("Monofilament Mine", None, 1, 181),
    ("PARA Mine", None, 1, 181),
    ("Shock Mine", None, 1, 181),
    ("Viral Mine", None, 1, 181),
    ("WildParrot", None, 1, 181),
    ("Crazykoala", None, 1, 186),
    ("Dazer", None, 0, 186),
    ("Deployable Repeater", None, 1, 186),
    ("Disco Baller", "Disco Ball", 1, 186),
    ("FastPanda", None, 1, 186),
)


@pytest.mark.parametrize("width", [1440, 390])
def test_all_chart_auxiliary_objects_have_catalog_profile_in_normal_browser(
    origin: str, chrome: Any, published_weapons: list[dict[str, Any]], width: int,
) -> None:
    """The 14 pinned chart objects are reachable without picking a carrier Unit.

    This validates Army profile preservation, not precedence when official
    publications conflict (six Mines and Dazer).
    """
    import re

    assert len(AUXILIARY_OBJECTS) == 14
    by_name = {weapon["name"].casefold(): weapon for weapon in published_weapons}
    page = chrome.new_page(viewport={"width": width, "height": 900})
    errors: list[str] = []
    failed_requests: list[str] = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.on(
        "requestfailed",
        lambda request: failed_requests.append(f"{request.url}: {request.failure}"),
    )
    try:
        for name, mode, army_s, pdf_page in AUXILIARY_OBJECTS:
            if name in {"Dazer", "Deployable Repeater", "FastPanda"}:
                # These object identities are Equipment, not Weapon carriers.
                assert name.casefold() not in by_name
                slug = name.casefold().replace(" ", "-")
                response = page.request.get(f"{origin}/api/equipment/{slug}")
                assert response.status == 200
                equipment = response.json()
                assert any(rule["id"] == f"equipment:{slug}" for rule in equipment["rules"])
                page.goto(f"{origin}/equipment/{slug}", wait_until="domcontentloaded")
                rule_card = page.locator(f'[id="rule-equipment-{slug}"]')
                rule_card.wait_for(state="visible", timeout=15000)
                content = rule_card.inner_text()
                if name == "Dazer":
                    note = rule_card.locator(".rules-source-note").first
                    assert "S0" in note.inner_text() and "S1" in note.inner_text()
                    assert "ARM 0, BTS 0 and STR 1" in content
                elif name == "Deployable Repeater":
                    assert "ARM 0, BTS 0, STR 1 and S 1" in content
                else:
                    assert "ARM 0, BTS 0, STR 1, S 1" in content
                matching = [
                    profile for profile in equipment.get("profiles", [])
                    if profile.get("mode") == mode
                ]
                assert len(matching) == 1, (name, mode)
                (profile,) = matching
                source_text = profile["profile"]
                assert source_text
                attributes = {
                    key: int(value)
                    for key, value in re.findall(
                        r"\b(ARM|BTS|STR|S)\s*=\s*(\d+)\b", source_text
                    )
                }
                assert attributes == {"ARM": 0, "BTS": 0, "STR": 1, "S": army_s}
                cards = page.locator(".weapon-variant .weapon-profile").filter(
                    has=page.get_by_role(
                        "heading", name=mode or profile["name"], exact=True
                    )
                )
                assert cards.count() == 1, (name, mode)
                assert source_text in cards.first.inner_text()
                assert page.evaluate(
                    "() => document.documentElement.scrollWidth <= window.innerWidth + 1"
                ), (name, width)
                continue
            weapon = by_name[name.casefold()]
            source_profiles = [
                p for variant in weapon["weapon_variants"]
                for p in variant["profiles"]
                if p["mode"] == mode
            ]
            assert len(source_profiles) == 1, (name, mode, pdf_page)
            (profile,) = source_profiles
            source_text = profile["profile"]
            assert isinstance(source_text, str) and source_text, (name, mode)
            attributes = {
                key: int(value)
                for key, value in re.findall(r"\b(ARM|BTS|STR|S)\s*=\s*(\d+)\b", source_text)
            }
            assert attributes == {"ARM": 0, "BTS": 0, "STR": 1, "S": army_s}, name

            url = f"{origin}/weapons/{weapon['slug']}"
            failed_requests.clear()
            page.goto(url, wait_until="domcontentloaded")
            try:
                page.locator("#item-content").wait_for(
                    state="visible", timeout=45000
                )
            except Exception as exc:
                # The async catalog loader can remain hidden if fetch/render
                # fails. Preserve the exact object, status and network cause
                # when a parallel Chromium run exceeds its render deadline.
                status_text = page.locator("#item-status").inner_text()
                raise AssertionError(
                    f"{name} ({mode}) at {width}px: {url}; "
                    f"catalog status={status_text!r}; "
                    f"page errors={errors!r}; "
                    f"failed requests={failed_requests!r}"
                ) from exc
            cards = page.locator(".weapon-variant .weapon-profile")
            candidates = cards.filter(
                has=page.get_by_role(
                    "heading", name=mode or profile["name"], exact=True,
                )
            )
            assert candidates.count() == 1, (name, mode)
            card = candidates.first
            profile_rows = card.locator(".data-row").filter(
                has=page.get_by_role("heading", name="Profile", exact=True)
            )
            assert profile_rows.count() == 1, (name, mode)
            assert source_text in profile_rows.first.inner_text(), (name, source_text)
            assert page.evaluate(
                "() => document.documentElement.scrollWidth <= window.innerWidth + 1"
            ), (name, width)
        assert not errors, errors
    finally:
        page.close()


@pytest.mark.parametrize("width", [1440, 390])
def test_armed_turret_curated_object_profile_keeps_source_conflict_visible(
    origin: str, chrome: Any, width: int,
) -> None:
    """Armed Turret has a curated Trooper profile, not a Weapon Chart object row."""
    page = chrome.new_page(viewport={"width": width, "height": 900})
    errors: list[str] = []
    failed_requests: list[str] = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.on(
        "requestfailed",
        lambda request: failed_requests.append(f"{request.url}: {request.failure}"),
    )
    try:
        response = page.request.get(f"{origin}/api/weapons/armed-turret")
        assert response.status == 200
        weapon = response.json()
        profile = weapon["special_profile"]
        assert dict(profile["stats"])["S"] == "2"
        assert dict(profile["stats"])["ARM"] == "2"
        assert dict(profile["stats"])["BTS"] == "3"
        assert dict(profile["stats"])["STR"] == "1"

        url = f"{origin}/weapons/armed-turret"
        page.goto(url, wait_until="domcontentloaded")
        card = page.locator(".special-weapon-profile")
        try:
            card.wait_for(state="visible", timeout=45000)
        except Exception as exc:
            status_text = page.locator("#item-status").inner_text()
            raise AssertionError(
                f"Armed Turret at {width}px: {url}; "
                f"catalog status={status_text!r}; "
                f"page errors={errors!r}; failed requests={failed_requests!r}"
            ) from exc
        observed = card.evaluate(
            """(element) => [...element.querySelectorAll('thead th')].map(
              (th, index) => [
                th.textContent,
                element.querySelectorAll('tbody td')[index]?.textContent
              ]
            )"""
        )
        assert observed == profile["stats"]
        assert "360º Visor" in card.inner_text()
        assert "Total Reaction" in card.inner_text()
        assert profile["cc_weapon"] in card.inner_text()

        rule = page.locator('[id="rule-weapon-armed-turret"]')
        rule.wait_for(state="visible", timeout=15000)
        notes = page.locator(
            '[data-rule-source-for="rule-weapon-armed-turret"] .rules-source-note'
        ).all_inner_texts()
        assert len(notes) >= 2
        assert "S1" in notes[0] and "S2" in notes[0]
        assert "Unresolved Silhouette conflict" in notes[0]
        assert "one Saving Roll" in notes[1]
        assert not errors, errors
        assert page.evaluate(
            "() => document.documentElement.scrollWidth <= window.innerWidth + 1"
        ), width
    finally:
        page.close()
