"""Chromium acceptance for the generated N5.3 Orders/AROs reference page."""

from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest

from infinity_db.web import create_app
from tools.browser_wsgi_transport import route_browser_page

ROOT = Path(__file__).resolve().parents[1]
ORIGIN = "http://infinitydb-orders-aros-browser.test"
SECTION_COUNTS = {
    "basic-short-skill": 3,
    "short-skill": 23,
    "long-skill": 15,
    "aro": 16,
}


def _assert_card_gap(page: Any, before: str, after: str) -> None:
    before_box = page.locator(before).bounding_box()
    after_box = page.locator(after).bounding_box()
    assert before_box and after_box
    minimum = page.evaluate(
        "() => parseFloat(getComputedStyle(document.documentElement)"
        ".getPropertyValue('--space-3'))"
    )
    assert minimum > 0
    gap = after_box["y"] - (before_box["y"] + before_box["height"])
    assert gap >= minimum - 1, (before, after, gap, minimum)


@pytest.fixture(scope="module")
def app() -> Any:
    return create_app(
        ROOT / "data/generated/army.db",
        rules_database_path=ROOT / "data/generated/rules_n5.db",
    )


@pytest.fixture(scope="module")
def chrome() -> Iterator[Any]:
    sync_api = pytest.importorskip("playwright.sync_api")
    with sync_api.sync_playwright() as driver:
        try:
            browser = driver.chromium.launch(channel="chrome")
        except Exception as exc:
            if "Executable doesn't exist" in str(exc) or "not found" in str(exc):
                pytest.skip(f"Chrome unavailable: {exc}")
            raise
        try:
            yield browser
        finally:
            browser.close()


@pytest.mark.parametrize("width,height", [
    (1440, 900), (1024, 768), (390, 844), (320, 640),
])
def test_orders_aros_page_renders_and_filters_without_overflow(
    app: Any, chrome: Any, width: int, height: int,
) -> None:
    page = chrome.new_page(viewport={"width": width, "height": height})
    route_browser_page(page, app, ORIGIN)
    errors: list[str] = []
    failed_requests: list[str] = []
    http_errors: list[str] = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.on("requestfailed", lambda request: failed_requests.append(request.url))
    page.on("response", lambda response: http_errors.append(
        f"{response.status} {response.url}",
    ) if response.status >= 400 else None)
    try:
        response = page.goto(f"{ORIGIN}/", wait_until="domcontentloaded")
        assert response is not None and response.status == 200
        landing_link = page.locator('a.landing-link[href="/orders-aros"]')
        assert not landing_link.is_visible()
        assert page.locator('nav a[href="/orders-aros"]').evaluate(
            "node => getComputedStyle(node).display === 'none'"
        )
        page.locator("#developer-mode-toggle").evaluate(
            """node => { node.checked = true; node.dispatchEvent(new Event('change')); }"""
        )
        assert landing_link.is_visible()
        assert "Orders and AROs" in landing_link.inner_text()
        assert page.evaluate(
            "() => document.documentElement.scrollWidth <= window.innerWidth + 1"
        ), width
        landing_link.click()
        page.wait_for_url(f"{ORIGIN}/orders-aros")
        page.wait_for_function(
            "() => document.querySelector('#matrix-count')?.textContent === "
            "'57 declarations'",
            timeout=20000,
        )
        assert page.locator('a.nav-item[aria-current="page"]').get_attribute(
            "href"
        ) == "/orders-aros"
        assert page.locator("#matrix-sections[aria-busy=false]").count() == 1
        assert page.locator("#matrix-sections tbody tr").count() == 57
        assert page.locator("#matrix-state").inner_text() == ""
        reference = page.locator("#matrix-sections")
        assert reference.evaluate("node => getComputedStyle(node).rowGap") == "24px"
        assert reference.evaluate("node => node.offsetWidth <= 860")
        groups = reference.locator(":scope > .orders-aros-group")
        assert groups.count() == 4
        if width <= 390:
            search_box = page.locator("#matrix-search").bounding_box()
            select_box = page.locator("#matrix-scenario").bounding_box()
            assert search_box and select_box
            assert search_box["width"] >= 220
            assert abs(search_box["width"] - select_box["width"]) <= 1
            assert search_box["y"] + search_box["height"] <= select_box["y"]
        group_box = groups.first.bounding_box()
        parent_box = reference.bounding_box()
        assert group_box and parent_box
        assert abs(group_box["width"] - parent_box["width"]) <= 2, width
        _assert_card_gap(page, ".orders-aros-controls", "#matrix-sections > section:first-child")
        assert groups.first.locator(".table-viewport").evaluate(
            "(node) => Math.abs(node.getBoundingClientRect().width"
            " - node.parentElement.getBoundingClientRect().width) <= 2"
        )
        assert page.locator(".orders-aros-intro").evaluate(
            "(node) => parseFloat(getComputedStyle(node).paddingLeft) >= 16"
        )
        for theme in ("light", "dark"):
            page.evaluate(
                "(value) => document.documentElement.dataset.theme = value",
                theme,
            )
            assert groups.first.is_visible()
            _assert_card_gap(
                page, ".orders-aros-controls", "#matrix-sections > section:first-child",
            )
            assert page.evaluate(
                "() => document.documentElement.scrollWidth <= innerWidth + 1"
            ), (width, theme)
        assert "not whether it is legal" in page.locator("#main").inner_text()
        assert "N5.3 Core Rules, p. 191" in page.locator("#main").inner_text()

        for section, count in SECTION_COUNTS.items():
            node = page.locator(f"#orders-aros-{section}")
            assert node.is_visible(), section
            assert node.locator("xpath=../following-sibling::div//tbody/tr").count() == count

        # The source's "Equipment" type includes the Skill Activate Disco Ball.
        search = page.locator("#matrix-search")
        search.fill("Equipment")
        assert page.locator("#matrix-count").inner_text() == "4 declarations"
        assert set(page.locator("#matrix-sections tbody tr").evaluate_all(
            "(rows) => rows.map((row) => row.dataset.recordId)"
        )) == {
            "skill:activate-disco-ball",
            "equipment:deactivator",
            "equipment:gizmokit",
            "equipment:medikit",
        }
        search.fill("Controlled Jump")
        assert page.locator("#matrix-count").inner_text() == "2 declarations"
        assert page.locator("#matrix-sections a").count() == 2
        search.fill("impossible-query-zzzz")
        assert page.locator("#matrix-count").inner_text() == "0 declarations"
        assert page.locator("#matrix-state").inner_text() == "No matching actions."
        assert page.locator("#matrix-sections section").count() == 0
        search.fill("")
        assert page.locator("#matrix-count").inner_text() == "57 declarations"

        # Data tables may be scrollable, but the page itself must not overflow.
        assert page.evaluate(
            "() => document.documentElement.scrollWidth <= window.innerWidth + 1"
        ), width
        assert not errors, errors
        assert not failed_requests, failed_requests
        assert not http_errors, http_errors
    finally:
        page.close()


@pytest.mark.parametrize("width,record_id,target", [
    (1440, "equipment:deactivator", "/equipment/deactivator"),
    (390, "hacking-program:controlled-jump", "/hacking-programs/controlled-jump"),
    (320, "skill:move", "/skills/move"),
])
def test_orders_aros_links_open_existing_reference_details(
    app: Any, chrome: Any, width: int, record_id: str, target: str,
) -> None:
    page = chrome.new_page(viewport={"width": width, "height": 844})
    route_browser_page(page, app, ORIGIN)
    page.add_init_script("sessionStorage.setItem('infinity-db-developer-mode', 'true')")
    errors: list[str] = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    try:
        page.goto(f"{ORIGIN}/orders-aros", wait_until="domcontentloaded")
        page.locator(f'#matrix-sections tr[data-record-id="{record_id}"] a').first.wait_for(
            state="visible", timeout=20000,
        )
        link = page.locator(f'#matrix-sections tr[data-record-id="{record_id}"] a').first
        assert link.get_attribute("href") == target
        link.click()
        page.wait_for_url(f"{ORIGIN}{target}")
        if record_id == "skill:move":
            page.locator("#skill-content").wait_for(state="visible", timeout=15000)
            assert "Move" in page.locator("#skill-name").inner_text()
        else:
            page.locator("#item-name").wait_for(state="visible", timeout=15000)
        assert not errors, errors
    finally:
        page.close()


@pytest.mark.parametrize(
    ("scenario", "action", "width"),
    [
        ("domination", "hack-consoles", 1440),
        ("supplies", "pick-up-supply-boxes", 390),
    ],
)
def test_orders_aros_scenario_context_stays_separate_and_deep_links(
    app: Any, chrome: Any, scenario: str, action: str, width: int,
) -> None:
    page = chrome.new_page(viewport={"width": width, "height": 844})
    route_browser_page(page, app, ORIGIN)
    page.add_init_script("sessionStorage.setItem('infinity-db-developer-mode', 'true')")
    errors: list[str] = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    try:
        page.goto(f"{ORIGIN}/orders-aros", wait_until="domcontentloaded")
        page.wait_for_function(
            "() => document.querySelector('#matrix-count')?.textContent === '57 declarations'"
        )
        assert page.locator("#scenario-matrix").is_hidden()
        page.locator("#matrix-scenario").select_option(scenario)
        scoped = page.locator("#scenario-matrix")
        page.wait_for_function(
            "() => document.querySelector('#scenario-matrix-count')?.textContent"
            " === '1 additional declaration'",
            timeout=15000,
        )
        assert scoped.is_visible()
        if width <= 390:
            heading = scoped.locator(":scope > .section-heading")
            assert heading.evaluate("node => getComputedStyle(node).flexDirection") == "column"
            assert heading.evaluate("node => node.scrollWidth <= node.clientWidth + 1")
        _assert_card_gap(page, ".orders-aros-controls", "#scenario-matrix")
        _assert_card_gap(page, "#scenario-matrix", "#matrix-sections > section:first-child")
        assert scenario.title() in page.locator("#scenario-matrix-title").inner_text()
        assert page.locator("#matrix-sections tbody tr").count() == 57
        assert page.locator("#scenario-matrix-sections tbody tr").count() == 1
        assert (
            f"N5.3 p. {151 if scenario == 'domination' else 153}"
            in page.locator("#scenario-matrix-sections tbody tr").inner_text()
        )
        assert "scenario=" + scenario in page.url

        target = f"/scenarios/{scenario}?army_points=300#rule-skill-{action}"
        link = scoped.locator(f'tr[data-record-id="skill:{action}"] a')
        assert link.get_attribute("href") == target
        page.reload(wait_until="domcontentloaded")
        page.wait_for_function(
            "() => document.querySelector('#scenario-matrix-count')?.textContent"
            " === '1 additional declaration'",
            timeout=15000,
        )
        assert page.locator("#matrix-scenario").input_value() == scenario
        assert page.locator("#matrix-sections tbody tr").count() == 57
        page.locator(f'tr[data-record-id="skill:{action}"] a').click()
        page.wait_for_url(f"{ORIGIN}{target}", timeout=15000)
        page.locator(f"#rule-skill-{action}").wait_for(state="visible", timeout=15000)
        assert not errors, errors
    finally:
        page.close()


@pytest.mark.parametrize("width", [1440, 320])
def test_orders_aros_empty_scenario_context_and_clear_selection(
    app: Any, chrome: Any, width: int,
) -> None:
    page = chrome.new_page(viewport={"width": width, "height": 844})
    route_browser_page(page, app, ORIGIN)
    page.add_init_script("sessionStorage.setItem('infinity-db-developer-mode', 'true')")
    errors: list[str] = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    try:
        page.goto(
            f"{ORIGIN}/orders-aros?scenario=annihilation",
            wait_until="domcontentloaded",
        )
        page.wait_for_function(
            "() => document.querySelector('#scenario-matrix-count')?.textContent"
            " === '0 additional declarations'",
            timeout=15000,
        )
        assert page.locator("#matrix-sections tbody tr").count() == 57
        assert page.locator("#scenario-matrix-state").inner_text().startswith(
            "This scenario adds no separately declared Skills"
        )
        page.locator("#matrix-scenario").select_option("")
        page.wait_for_function(
            "() => !document.querySelector('#matrix-scenario')?.disabled"
            " && document.querySelector('#scenario-matrix')?.hidden"
        )
        assert page.locator("#matrix-count").inner_text() == "57 declarations"
        assert "scenario=" not in page.url
        assert not errors, errors
    finally:
        page.close()


def test_orders_aros_invalid_url_scope_fails_closed_but_can_be_corrected(
    app: Any, chrome: Any,
) -> None:
    page = chrome.new_page(viewport={"width": 390, "height": 844})
    route_browser_page(page, app, ORIGIN)
    page.add_init_script("sessionStorage.setItem('infinity-db-developer-mode', 'true')")
    errors: list[str] = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    try:
        page.goto(
            f"{ORIGIN}/orders-aros?scenario=battleground",
            wait_until="domcontentloaded",
        )
        page.wait_for_function(
            "() => document.querySelector('#matrix-count')?.textContent === 'Unavailable'"
        )
        assert page.locator("#matrix-scenario").input_value() == "battleground"
        assert "Unsupported scenario" in page.locator("#matrix-scenario").inner_text()
        assert page.locator("#matrix-state").inner_text()
        assert page.locator("#scenario-matrix").is_hidden()
        page.locator("#matrix-scenario").select_option("domination")
        page.wait_for_function(
            "() => document.querySelector('#scenario-matrix-count')?.textContent"
            " === '1 additional declaration'",
            timeout=15000,
        )
        assert page.locator("#matrix-count").inner_text() == "57 declarations"
        assert page.locator("#matrix-scenario").input_value() == "domination"
        assert not errors, errors
    finally:
        page.close()

@pytest.mark.parametrize("width", [1440, 390])
def test_orders_aros_direct_access_requires_developer_mode(
    app: Any, chrome: Any, width: int,
) -> None:
    page = chrome.new_page(viewport={"width": width, "height": 844})
    route_browser_page(page, app, ORIGIN)
    try:
        page.goto(f"{ORIGIN}/orders-aros?scenario=domination", wait_until="domcontentloaded")
        notice = page.locator(".developer-mode-notice")
        reference = page.locator(".orders-aros-reference")
        assert notice.is_visible()
        assert reference.is_hidden()
        assert page.locator('meta[name="robots"]').get_attribute("content") == "noindex"
        toggle = page.locator("#developer-mode-toggle")
        toggle.evaluate(
            """node => { node.checked = true; node.dispatchEvent(new Event('change')); }"""
        )
        reference.wait_for(state="visible")
        assert notice.is_hidden()
        page.locator("#scenario-matrix").wait_for(state="visible")
        assert page.locator("#matrix-sections tbody tr").count() == 57
        page.reload(wait_until="domcontentloaded")
        reference.wait_for(state="visible")
        toggle.evaluate(
            """node => { node.checked = false; node.dispatchEvent(new Event('change')); }"""
        )
        assert reference.is_hidden()
        assert notice.is_visible()
        assert page.locator('nav a[href="/orders-aros"]').evaluate(
            "node => getComputedStyle(node).display === 'none'"
        )
    finally:
        page.close()
