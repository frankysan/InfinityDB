"""Normal Chromium scenario-page acceptance for scoped N5 FAQ clarifications."""

from __future__ import annotations

import json
import os
import re
from collections.abc import Callable, Iterator
from pathlib import Path
from typing import Any
from xml.etree import ElementTree

import pytest

from infinity_db.curated import load_curated_directory
from infinity_db.its_season_database import build_its_database
from infinity_db.web import create_app, create_app_from_database_set
from tools.browser.verify_unit_skill_presentation_browser import (
    DOM_SNAPSHOT,
    _settings_script,
    assert_unit_dom,
)
from tools.browser_wsgi_transport import route_browser_page, wsgi_response

ROOT = Path(__file__).resolve().parents[1]
ORIGIN = "http://infinitydb-browser.test"


def _rendered_scenario_image(page: Any) -> ElementTree.Element:
    """The browser displays an image; inspect its downloaded, self-contained SVG."""
    image = page.locator("img.scenario-map")
    image.wait_for(state="visible", timeout=30000)
    page.wait_for_function(
        """() => {
          const image = document.querySelector('img.scenario-map');
          return image?.complete && image.naturalWidth > 0;
        }""",
        timeout=30000,
    )
    markup = page.evaluate(
        """async () => {
          const image = document.querySelector('img.scenario-map');
          const response = await fetch(image.src);
          if (!response.ok) throw new Error("Scenario SVG request failed");
          return response.text();
        }"""
    )
    return ElementTree.fromstring(markup)


KNOWN_DISCLOSURES = (
    ("equipment", "hacking-device-plus", "SRC-001", ("SR-1", "no all-Programs")),
    ("skill", "journalist", "SRC-027", ("(+3)", "objective-roll modifier")),
    ("skill", "religious-troop", "SRC-028", ("(Total)", "no official correction")),
    ("skill", "doctor", "SRC-029", ("ReRoll -3", "without converting")),
    ("skill", "engineer", "SRC-029", ("ReRoll -3", "without converting")),
    ("skill", "engineer", "SRC-034", ("p. 91", "p. 98", "omits", "remote use")),
    ("skill", "cc-attack", "SRC-032", ("(+1 Dam)", "No increase or decrease to PS")),
    ("skill", "infiltration", "SRC-033", ("PH=X", "No replacement", "precedence")),
    ("skill", "stealth", "SRC-025", ("outside", "not establish", "new permission")),
    ("trait", "deployable", "SRC-026", ("firing", "placing", "contradictory answer")),
)


@pytest.mark.parametrize(("kind", "slug", "issue", "limits"), KNOWN_DISCLOSURES)
def test_known_source_disclosures_in_release_api(
    release_scenario_app: Callable[..., Any],
    kind: str, slug: str, issue: str, limits: tuple[str, ...],
) -> None:
    """Keep source uncertainty inspectable on the shipped reference, with citations."""
    domain = "equipment" if kind == "equipment" else f"{kind}s"
    status, _, body = wsgi_response(release_scenario_app, f"/api/{domain}/{slug}")
    assert status == 200
    rule = next(r for r in json.loads(body)["rules"] if r["id"] == f"{kind}:{slug}")
    note = next(note for note in rule["facts"]["sourceNotes"] if issue in note)
    assert all(limit in note for limit in limits), note
    assert rule["citations"]
    if issue == "SRC-034":
        assert "The user must be in Silhouette contact with the target." in (
            rule["facts"]["requirements"]
        )
        assert any(c["source_id"] == "n5-core-v5.3-es-pdf" and c["page"] == 98
                   for c in rule["citations"])
    if issue in {"SRC-025", "SRC-026"}:
        assert {"n5-faq-v0.1-en-pdf", "n5-faq-v0.1-es-pdf"} <= {
            c["source_id"] for c in rule["citations"]
        }


@pytest.mark.parametrize("width", (1440, 390, 320))
@pytest.mark.parametrize("theme", ("light", "dark"))
@pytest.mark.parametrize(("kind", "slug", "issue", "limits"), KNOWN_DISCLOSURES)
def test_known_source_disclosures_normal_browser(
    release_scenario_app: Callable[..., Any], chrome: Any,
    width: int, theme: str, kind: str, slug: str, issue: str,
    limits: tuple[str, ...],
) -> None:
    """Disclose uncertainty through keyboard catalog navigation in normal mode."""
    domain = "equipment" if kind == "equipment" else f"{kind}s"
    page = chrome.new_page(viewport={"width": width, "height": 900})
    route_browser_page(page, release_scenario_app, ORIGIN)
    page.add_init_script(
        f"sessionStorage.setItem('infinity-db-theme', '{theme}');"
        "sessionStorage.setItem('infinity-db-developer-mode', 'false');"
    )
    errors: list[str] = []
    failures: list[str] = []
    responses: list[tuple[str, int]] = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.on("requestfailed", lambda request: failures.append(request.url))
    page.on("response", lambda response: responses.append((response.url, response.status)))
    try:
        response = page.goto(f"{ORIGIN}/{domain}", wait_until="domcontentloaded")
        assert response is not None and response.status == 200
        link = page.locator(f'#catalog-list a[href="/{domain}/{slug}"]')
        link.wait_for(state="visible", timeout=30000)
        link.focus()
        assert link.evaluate("node => document.activeElement === node")
        link.press("Enter")
        page.wait_for_url(f"{ORIGIN}/{domain}/{slug}", timeout=30000)
        card = page.locator(f"#rule-{kind}-{slug}")
        card.wait_for(state="visible", timeout=30000)
        sources = (
            page.locator(f'[data-rule-source-for="rule-{kind}-{slug}"]')
            if kind == "skill" else card
        )
        note = sources.locator(".rules-source-note").filter(has_text=issue)
        assert note.count() == 1
        assert note.is_visible()
        content = note.inner_text()
        if kind == "skill":
            assert note.locator(".surface-titlebar .rule-tag--provenance").count() == 1
            assert note.get_attribute("id")
            tag = card.locator(f'a[href="#{note.get_attribute("id")}"]')
            assert tag.count() >= 1
            tag.first.click()
            assert page.evaluate("location.hash") == f'#{note.get_attribute("id")}'
        else:
            assert "Source context:" in content
        assert all(limit in content for limit in limits), content
        assert "[[" not in content
        assert sources.locator(".rules-source-citations").inner_text().strip()
        assert any(url.endswith(f"/api/{domain}/{slug}") and status == 200
                   for url, status in responses), responses
        assert not any(status >= 400 for _, status in responses), responses
        assert page.evaluate(
            "() => document.documentElement.scrollWidth <= innerWidth + 1"
        ), (kind, slug, width, theme)
        assert not errors, errors
        assert not failures, failures
    finally:
        page.close()


@pytest.mark.parametrize(("width", "theme"), ((1440, "light"), (390, "dark"), (320, "light")))
def test_state_definition_card_sections(
    release_scenario_app: Callable[..., Any], chrome: Any,
    width: int, theme: str,
) -> None:
    page = chrome.new_page(viewport={"width": width, "height": 900})
    route_browser_page(page, release_scenario_app, ORIGIN)
    page.add_init_script(f"sessionStorage.setItem('infinity-db-theme', '{theme}');")
    errors: list[str] = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    try:
        # The card owns its spacing even outside a surrounding rules-reference.
        spacing_script = """card => {
            const properties = ["marginBlockStart", "marginBlockEnd", "paddingBlockStart",
                "paddingBlockEnd", "paddingInlineStart", "paddingInlineEnd", "rowGap"];
            const spacing = node => properties.map(key => getComputedStyle(node)[key]);
            return [...card.querySelectorAll(
                ":scope > header, :scope > header .detail-badges, " +
                ":scope > .detail-fact-group:first-of-type"
            )].map(spacing);
        }"""
        response = page.goto(f"{ORIGIN}/skills/climb")
        assert response is not None and response.status == 200
        skill_card = page.locator("#skill-content .skill-card.rule-definition-card").first
        skill_card.wait_for(state="visible", timeout=30000)
        skill_spacing = skill_card.evaluate(spacing_script)
        skill_list = skill_card.locator(":scope > .detail-fact-group > .detail-list").first
        list_spacing = skill_list.evaluate(
            "node => [getComputedStyle(node).marginBlockStart, "
            "getComputedStyle(node).marginBlockEnd, getComputedStyle(node).padding]"
        )
        assert list_spacing[:2] == ["0px", "0px"]
        for slug in ("camouflaged", "casevac", "its-17-casevac"):
            response = page.goto(f"{ORIGIN}/states/{slug}")
            assert response is not None and response.status == 200
            card = page.locator("#item-content .state-card.rule-definition-card")
            card.wait_for(state="visible", timeout=30000)
            if slug == "camouflaged":
                assert card.evaluate(spacing_script) == skill_spacing
            assert card.locator(":scope > .detail-fact-group > .detail-list").evaluate_all(
                """nodes => nodes.map(node => {
                    const style = getComputedStyle(node);
                    return [style.marginBlockStart, style.marginBlockEnd, style.padding];
                })"""
            ) == [list_spacing] * 4
            headings = card.locator(":scope > [data-rule-fact] > .detail-fact-heading")
            assert headings.all_inner_texts() == [
                "Activation", "Effects", "Restrictions", "Cancellation",
            ]
            assert len(set(headings.evaluate_all(
                "nodes => nodes.map(node => getComputedStyle(node).backgroundColor)"
            ))) == 4
            cancellation = card.locator('[data-rule-fact="cancellation"]')
            if slug == "camouflaged":
                assert "entire declared Order" in cancellation.inner_text()
                assert cancellation.locator('a[href="/skills/discover"]').count() >= 1
                assert "Deployment Phase" in card.locator(
                    '[data-rule-fact="activation"]'
                ).inner_text()
            else:
                assert "Impetuous Phase" in cancellation.inner_text()
                assert "Impetuous Phase" not in card.locator(
                    '[data-rule-fact="effects"]'
                ).inner_text()
            assert card.locator(".rules-source-citations, .rules-relations").count() == 0
            sources = page.locator("#item-content > .state-reference-sources")
            assert sources.locator(".rules-source-citations").count() >= 1
            assert sources.evaluate("node => node === node.parentElement.lastElementChild")
            assert page.get_by_role("heading", name="Rules reference", exact=True).count() == 0
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth + 1")
        assert not errors, errors
    finally:
        page.close()


@pytest.mark.parametrize(("width", "theme"), ((1440, "light"), (390, "dark"), (320, "light")))
def test_equipment_definition_cards_share_standard_layout(
    release_scenario_app: Callable[..., Any], chrome: Any, width: int, theme: str,
) -> None:
    page = chrome.new_page(viewport={"width": width, "height": 900})
    route_browser_page(page, release_scenario_app, ORIGIN)
    page.add_init_script(f"sessionStorage.setItem('infinity-db-theme', '{theme}');")
    errors: list[str] = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    try:
        baseline = None
        for path, anchor in (
            ("/skills/climb", "rule-skill-climb"),
            ("/equipment/medikit", "rule-equipment-medikit"),
            ("/equipment/firewall", "rule-equipment-firewall"),
            ("/equipment/multispectral-visor", "rule-equipment-multispectral-visor"),
        ):
            response = page.goto(ORIGIN + path)
            assert response is not None and response.status == 200
            reference = page.locator("#" + anchor)
            card = reference.locator(":scope > .rule-definition-card.reference-card")
            card.wait_for(state="visible", timeout=30000)
            signature = card.evaluate("""card => {
                const props = ["paddingBlockStart", "paddingBlockEnd", "paddingInlineStart",
                    "paddingInlineEnd", "marginBlockStart", "marginBlockEnd", "fontSize",
                    "fontWeight", "lineHeight", "borderRadius", "backgroundColor", "rowGap"];
                return [card, card.querySelector("header"),
                    card.querySelector("header .surface-title"),
                    card.querySelector('[data-rule-fact="effects"] .detail-fact-heading'),
                    card.querySelector('[data-rule-fact="effects"] .detail-list')]
                    .map(node => props.map(prop => getComputedStyle(node)[prop]));
            }""")
            if baseline is None:
                baseline = signature
            else:
                assert signature == baseline, path
            assert not card.locator(".rules-relations, .rules-source-citations").count()
            if path.startswith("/equipment/"):
                assert page.get_by_role("heading", name="Rules reference", exact=True).count() == 0
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth + 1")
        page.goto(ORIGIN + "/equipment/tinbot")
        summary_card = page.locator("#rule-equipment-tinbot-neurocinetics > .equipment-card")
        summary_card.wait_for(state="visible", timeout=30000)
        assert summary_card.locator(".reference-description .detail-copy").count() > 0
        assert summary_card.locator("[data-rule-fact]").count() == 0
        assert not errors, errors
    finally:
        page.close()


@pytest.mark.parametrize("width", (1440, 390, 320))
@pytest.mark.parametrize("theme", ("light", "dark"))
def test_dodge_skill_card_definition_and_reference_are_separate(
    release_scenario_app: Callable[..., Any], chrome: Any,
    width: int, theme: str,
) -> None:
    page = chrome.new_page(viewport={"width": width, "height": 900})
    route_browser_page(page, release_scenario_app, ORIGIN)
    page.add_init_script(
        f"sessionStorage.setItem('infinity-db-theme', '{theme}');"
    )
    errors: list[str] = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    try:
        response = page.goto(f"{ORIGIN}/skills/dodge#rule-skill-dodge")
        assert response is not None and response.status == 200
        reference = page.locator("#rule-skill-dodge")
        card = reference.locator(":scope > .skill-card")
        card.wait_for(state="visible", timeout=30000)
        assert reference.count() == 1
        assert reference.locator(":scope > .skill-reference-description + .skill-card").count() == 1
        assert "evading applicable Attacks" in reference.locator(
            ".skill-reference-description"
        ).inner_text()
        assert card.locator(":scope > header").get_by_role("heading", name="Dodge").count() == 1
        assert "movement" in card.locator(".detail-badges").inner_text().casefold()
        label = card.locator('a.rule-tag--label[href="/labels/movement"]')
        assert label.count() == 1
        assert label.evaluate("(node) => getComputedStyle(node).boxShadow !== 'none'")
        label.hover()
        preview = page.locator("#" + label.get_attribute("aria-describedby"))
        assert preview.is_visible()
        assert preview.locator("strong").first.inner_text() == "Label:"
        assert "no separate definition" not in preview.inner_text()
        types = card.locator(".skill-category-badge")
        for badge in types.all():
            badge.focus()
            tooltip = page.locator("#" + badge.get_attribute("aria-describedby"))
            assert tooltip.is_visible()
            assert tooltip.locator("strong").first.inner_text() == "Skill type:"
            assert len(tooltip.inner_text()) > len("Skill type:") + 10
            assert badge.evaluate("node => getComputedStyle(node).boxShadow") != label.evaluate(
                "node => getComputedStyle(node).boxShadow"
            )
        types.last.evaluate("node => node.blur()")
        page.mouse.move(0, 0)
        assert card.evaluate("(node) => getComputedStyle(node).borderTopWidth") == "2px"
        assert card.evaluate("(node) => getComputedStyle(node).boxShadow !== 'none'")
        facts = card.locator(":scope > [data-rule-fact]")
        assert facts.evaluate_all("(nodes) => nodes.map(node => node.dataset.ruleFact)") == [
            "requirements", "effects", "restrictions",
        ]
        headings = facts.locator(".detail-fact-heading")
        assert headings.all_inner_texts() == ["Requirements", "Effects", "Restrictions"]
        assert len(set(headings.evaluate_all(
            "(nodes) => nodes.map(node => getComputedStyle(node).backgroundColor)"
        ))) == 3
        assert card.locator(":scope > *").count() == 4
        assert card.locator('a[href="/skills/reset"]').count() >= 1
        assert card.locator(
            ".detail-copy, .rules-relations, .rules-source-note, .rules-source-citations"
        ).count() == 0
        assert reference.locator(':scope > [data-rule-fact="clarifications"]').is_visible()
        assert reference.locator(".rules-relations").is_visible()
        sources = page.locator("#skill-content > .skill-sources-section")
        assert sources.locator(".rules-source-note").count() >= 1
        assert reference.locator(".skill-reference-sources").count() == 0
        assert sources.evaluate("node => node === node.parentElement.lastElementChild")
        assert sources.locator('[data-rule-source-for="rule-skill-dodge"]').count() == 1
        assert page.get_by_role("heading", name="Sources", exact=True).count() == 1
        assert sources.locator(
            ".skill-reference-sources .rules-source-citations .rules-provenance-label"
        ).count() == 0
        assert sources.locator(".skill-reference-sources .rules-source-citations a").count() >= 1
        assert page.get_by_role("heading", name="Rules reference", exact=True).count() == 0
        assert page.get_by_role("heading", name="Unit usage", exact=True).is_visible()
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth + 1")
        assert not errors, errors
    finally:
        page.close()


@pytest.mark.parametrize("width", (1440, 390, 320))
@pytest.mark.parametrize("path", (
    "/scenarios/domination?army_points=350",
    "/scenarios/survival-horror?collection=casual-scenarios",
    "/equipment/medikit",
))
def test_embedded_skill_cards(
    release_scenario_app: Callable[..., Any], chrome: Any, width: int, path: str,
) -> None:
    page = chrome.new_page(viewport={"width": width, "height": 900})
    route_browser_page(page, release_scenario_app, ORIGIN)
    errors: list[str] = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    try:
        page.goto(ORIGIN + path, wait_until="domcontentloaded")
        if path.startswith("/equipment/"):
            references = page.locator("#rule-equipment-medikit")
        else:
            references = page.locator(".scenario-skills > .skill-reference-entry")
        references.first.wait_for(state="visible", timeout=30000)
        for reference in references.all():
            card = reference.locator(":scope > .skill-card")
            assert card.count() == 1
            assert card.locator(":scope > header .detail-badges").count() == 1
            types = card.locator(".skill-category-badge").all_inner_texts()
            assert len(types) == len(set(types))
            for badge in card.locator(".rule-tag, .skill-category-badge").all():
                badge.focus()
                tooltip = page.locator("#" + badge.get_attribute("aria-describedby"))
                assert tooltip.is_visible()
                assert tooltip.inner_text().startswith(("Skill type:", "Label:", "Source status:"))
                assert len(tooltip.inner_text()) > 20
            if path.startswith("/equipment/"):
                assert types == ["Short Skill"]
            assert card.locator(":scope > [data-rule-fact='effects']").count() == 1
            assert card.locator(
                ".rules-source-citations, .rules-source-note, .rules-relations, "
                "[data-rule-fact='clarifications']"
            ).count() == 0
            assert card.evaluate("node => getComputedStyle(node).borderTopWidth") == "2px"
            assert card.evaluate("node => getComputedStyle(node).boxShadow !== 'none'")
            if path.startswith("/equipment/"):
                sources = page.locator(
                    f'[data-rule-source-for="{reference.get_attribute("id")}"]'
                )
                assert sources.locator(".rules-source-citations a").count() >= 1
                assert sources.get_by_role("heading", name="Sources", exact=True).count() == 1
                assert sources.evaluate("node => node === node.parentElement.lastElementChild")
            else:
                assert reference.locator(".rules-source-citations").count() == 0
            if path.startswith("/scenarios/"):
                footer = card.locator(":scope > footer.skill-reference-links")
                link = footer.get_by_role("link", name="Skill details", exact=True)
                assert link.count() == 1
                href = link.get_attribute("href")
                assert href == "/skills/" + reference.get_attribute("id")[11:]
                status, _, _ = wsgi_response(release_scenario_app, "/api" + href)
                assert status == 200, href
                assert footer.evaluate("node => node === node.parentElement.lastElementChild")
                bounds, link_bounds = footer.bounding_box(), link.bounding_box()
                assert bounds is not None and link_bounds is not None
                right_gap = bounds["x"] + bounds["width"] - link_bounds["x"] - link_bounds["width"]
                assert 0 <= right_gap <= 20
        if path.startswith("/scenarios/"):
            prose = page.locator(".scenario-rules > :is(.rule-prose, .scenario-inline-rule)")
            assert prose.count() >= 1
            assert page.locator(".scenario-rules > .skill-reference-entry").count() == 0
            assert page.locator(".scenario-rules > .rule-prose.surface").count() == 0
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth + 1")
        assert not errors, errors
    finally:
        page.close()


@pytest.mark.parametrize("width", (1440, 390, 320))
@pytest.mark.parametrize("slug", ("casevac", "civevac", "scenario-activate-antenna"))
def test_contextual_skill_layout(
    release_scenario_app: Callable[..., Any], chrome: Any, width: int, slug: str,
) -> None:
    status, _, body = wsgi_response(release_scenario_app, f"/api/skills/{slug}")
    assert status == 200
    skill = json.loads(body)
    variants = skill["context_variants"]
    assert len(variants) > 1
    page = chrome.new_page(viewport={"width": width, "height": 900})
    route_browser_page(page, release_scenario_app, ORIGIN)
    errors: list[str] = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    try:
        page.goto(f"{ORIGIN}/skills/{slug}", wait_until="domcontentloaded")
        select = page.get_by_label("Rule context")
        select.wait_for(state="visible", timeout=30000)
        content = page.locator("#skill-content")
        cards = content.locator(".skill-card")
        groups = content.locator("[data-skill-context]")
        assert groups.count() == len(variants)
        assert cards.count() == len(variants)
        assert cards.locator("[data-rule-fact='effects']").count() == len(variants)
        assert cards.filter(visible=True).count() == 1
        assert content.get_by_role("heading", name="Common mechanics").count() == 0
        assert select.locator("option").count() == len(variants) + 1
        for index, variant in enumerate(variants):
            select.select_option(str(index))
            group = groups.nth(index)
            assert group.is_visible()
            assert cards.filter(visible=True).count() == 1
            assert variant["rules"][0]["name"] in group.locator(".skill-card").inner_text()
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth + 1")
        select.select_option("all")
        assert cards.filter(visible=True).count() == len(variants)
        assert content.locator(".skill-sources-section").evaluate(
            "node => node === node.parentElement.lastElementChild"
        )
        assert content.locator(".skill-reference-sources").count() >= len(variants)
        if skill["comparisons"]:
            assert content.locator(".scenario-skill-variants").evaluate(
                "node => node.compareDocumentPosition("
                "document.querySelector('.catalog-comparisons')) & Node.DOCUMENT_POSITION_FOLLOWING"
            )
        assert not errors, errors
    finally:
        page.close()


@pytest.mark.parametrize(("width", "theme"), ((1440, "light"), (390, "dark"), (320, "light")))
def test_related_rules_share_layout_across_reference_pages(
    release_scenario_app: Callable[..., Any], chrome: Any, width: int, theme: str,
) -> None:
    page = chrome.new_page(viewport={"width": width, "height": 900})
    route_browser_page(page, release_scenario_app, ORIGIN)
    page.add_init_script(f"sessionStorage.setItem('infinity-db-theme', '{theme}');")
    errors: list[str] = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    try:
        baseline = None
        for route in ("/skills/climb", "/states/camouflaged", "/equipment/multispectral-visor"):
            response = page.goto(f"{ORIGIN}{route}")
            assert response is not None and response.status == 200
            section = page.locator(".rules-relations").first
            section.wait_for(state="visible", timeout=30000)
            signature = section.evaluate("""section => {
                const props = ["marginBlockStart", "marginBlockEnd", "rowGap",
                    "paddingInlineStart", "fontSize", "fontWeight", "color", "lineHeight"];
                return [":scope", ":scope > .detail-fact-heading",
                    ".rules-relation-group", ".rules-relation-group-heading", ".detail-list"]
                    .map(selector => {
                        const node = selector === ":scope"
                            ? section : section.querySelector(selector);
                        const style = getComputedStyle(node);
                        return props.map(key => style[key]);
                    });
            }""")
            assert signature[3][:2] == signature[4][:2] == ["0px", "0px"]
            if baseline is None:
                baseline = signature
            else:
                assert signature == baseline, route
            assert section.locator(".rules-relation-group .detail-list a").count() > 0
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth + 1")
        assert not errors, errors
    finally:
        page.close()


@pytest.mark.parametrize("width", (1440, 390, 320))
def test_dodge_comparison_layout(
    release_scenario_app: Callable[..., Any], chrome: Any, width: int,
) -> None:
    status, _, body = wsgi_response(release_scenario_app, "/api/skills/dodge")
    assert status == 200
    comparisons = json.loads(body)["comparisons"]
    reset = next(row for row in comparisons if row["href"] == "/skills/reset")
    status, _, body = wsgi_response(release_scenario_app, "/api/skills/reset")
    assert status == 200
    reverse = next(row for row in json.loads(body)["comparisons"] if row["id"] == reset["id"])
    assert reverse["href"] == "/skills/dodge"
    assert reverse["description"] == reset["description"]
    page = chrome.new_page(viewport={"width": width, "height": 900})
    route_browser_page(page, release_scenario_app, ORIGIN)
    errors: list[str] = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    try:
        page.goto(f"{ORIGIN}/skills/dodge", wait_until="domcontentloaded")
        grid = page.locator("#rule-skill-dodge .rule-comparison-grid")
        grid.wait_for(state="visible", timeout=30000)
        related = grid.locator(".rules-relations")
        compare = grid.locator(".catalog-comparisons")
        assert compare.get_by_role("heading", name="Compare", exact=True).count() == 1
        link = compare.locator('a[href="/skills/reset"]')
        assert link.count() == 1
        assert reset["description"] in compare.inner_text()
        left, right = compare.bounding_box(), related.bounding_box()
        assert left is not None and right is not None
        if width == 1440:
            assert abs(left["y"] - right["y"]) <= 1
            assert right["x"] >= left["x"] + left["width"]
        else:
            assert abs(left["x"] - right["x"]) <= 1
            assert right["y"] >= left["y"] + left["height"]
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth + 1")
        link.focus()
        link.press("Enter")
        page.wait_for_url(f"{ORIGIN}/skills/reset")
        page.locator('.catalog-comparisons a[href="/skills/dodge"]').wait_for(state="visible")
        assert not errors, errors
    finally:
        page.close()


@pytest.mark.parametrize("width", (1440, 390, 320))
def test_survival_horror_runtime(
    release_scenario_app: Callable[..., Any], chrome: Any, width: int,
) -> None:
    app = release_scenario_app
    page = chrome.new_page(viewport={"width": width, "height": 900})
    route_browser_page(page, app, ORIGIN)
    errors: list[str] = []
    failures: list[str] = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.on("response", lambda response: failures.append(response.url)
            if response.status >= 400 else None)
    try:
        page.goto(f"{ORIGIN}/scenarios?collection=casual-scenarios")
        link = page.locator(
            '#scenario-grid a[href="/scenarios/survival-horror?collection=casual-scenarios"]'
        )
        link.wait_for(state="visible", timeout=30000)
        assert page.locator(".scenario-card").count() == 1
        assert "Fixed battlefield" in page.locator(".scenario-card-sizes").inner_text()
        link.click()
        page.locator("#scenario-content").wait_for(state="visible", timeout=30000)
        assert not page.locator("#scenario-army-points").is_visible()
        assert "army_points" not in page.url
        assert "combined SWC" in page.locator(".scenario-setup-card").inner_text()
        assert "48″ × 48″" in page.locator(".scenario-table-size").inner_text()
        assert "army_points" not in page.locator("img.scenario-map").get_attribute("src")
        assert _rendered_scenario_image(page).get("viewBox") == "0 0 48 48"
        assert page.get_by_role("heading", name="Victory conditions", exact=True).is_visible()
        assert not page.get_by_role("heading", name="Objectives", exact=True).count()
        assert page.locator(".scenario-local-profile").count() == 3
        assert page.locator(".scenario-setup-card .fact-list--wrap-label").count() == 1
        stats = page.locator(".scenario-local-profile .fact-list--statistics")
        assert stats.count() == 3
        assert stats.first.locator(".fact-row").count() == 10
        assert stats.first.locator("dd").first.evaluate(
            "node => getComputedStyle(node).textAlign"
        ) == "center"
        assert page.locator(".scenario-decision-tree").count() == 6
        status, _, body = wsgi_response(
            app, "/api/scenarios/survival-horror?collection=casual-scenarios",
        )
        assert status == 200
        for profile in json.loads(body)["local_profiles"]:
            card = page.locator("#scenario-profile-" + profile["id"])
            for index, field in enumerate(("activeTree", "reactiveTree")):
                tree = card.locator(".scenario-decision-tree").nth(index)
                tree.locator("summary").click()
                tree.locator(".scenario-decision-edge[d]").first.wait_for()
                expected = profile[field]
                actual = tree.locator(".scenario-decision-node").evaluate_all(
                    "nodes => nodes.map(node => node.dataset.nodeId)"
                )
                assert len(actual) == len(set(actual)) == len(expected)
                assert set(actual) == {node["id"] for node in expected}
                edges = tree.locator(".scenario-decision-edge").evaluate_all(
                    "paths => paths.map(path => [path.dataset.source, path.dataset.target])"
                )
                assert sorted(edges) == sorted(
                    [node["id"], edge["target"]]
                    for node in expected for edge in node["edges"]
                )
                assert tree.locator(".scenario-decision-edge-label").count() == len(edges)
                assert tree.locator(".scenario-decision-graph").evaluate(
                    """graph => {
                        const bounds = graph.getBoundingClientRect();
                        const nodes = [...graph.querySelectorAll(".scenario-decision-node")];
                        const byId = new Map(nodes.map(node => [node.dataset.nodeId, node]));
                        const paths = [...graph.querySelectorAll(".scenario-decision-edge")];
                        return paths.every(path => {
                            const a = byId.get(path.dataset.source).getBoundingClientRect();
                            const b = byId.get(path.dataset.target).getBoundingClientRect();
                            const start = path.getPointAtLength(0);
                            const end = path.getPointAtLength(path.getTotalLength());
                            return b.top > a.bottom
                                && Math.abs(start.x - (a.left + a.width / 2 - bounds.left)) < 1
                                && Math.abs(start.y - (a.bottom - bounds.top)) < 1
                                && Math.abs(end.x - (b.left + b.width / 2 - bounds.left)) < 1
                                && Math.abs(end.y - (b.top - bounds.top)) < 1
                                && path.getAttribute("marker-end").startsWith("url(#")
                                && getComputedStyle(path).stroke !== "none";
                        }) && nodes.every((node, i) => {
                            const a = node.getBoundingClientRect();
                            return nodes.slice(i + 1).every(other => {
                                const b = other.getBoundingClientRect();
                                return a.right <= b.left || b.right <= a.left
                                    || a.bottom <= b.top || b.bottom <= a.top;
                            });
                        });
                    }"""
                )
        trip = page.locator("#scenario-profile-terrifying-triphammer")
        viewport = trip.locator(".scenario-decision-viewport").first
        if width < 400:
            assert viewport.evaluate("el => el.scrollWidth > el.clientWidth")
            assert viewport.get_attribute("tabindex") == "0"
            assert viewport.evaluate("el => el.scrollLeft > 0")
        assert trip.get_by_text("Spanish source:", exact=True).first.is_visible()
        assert trip.get_by_text("17–20 · Heavy Flamethrower (+1B)", exact=True).is_visible()
        assert trip.get_by_text("Trinity", exact=True).is_visible()
        assert page.locator(".scenario-source-issue").count() == 12
        assert page.locator("#scenario-content").inner_text().find("[[") == -1
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth + 1")
        assert not errors, errors
        assert not failures, failures
    finally:
        page.close()


def test_its16_annihilation_preview(tmp_path: Path, chrome: Any) -> None:
    """Exercise the unregistered pilot with the existing N5.3 preview core."""
    curated = ROOT / "data/curated/its"
    release = ROOT / "data/generated"
    pilot = tmp_path / "its_16_preview.db"
    build_its_database(
        curated / "n5-its-season-16.json", pilot,
        shared_library=curated / "shared/its-cross-season-components-v1.json",
        core_revision="5.3",
    )
    app = create_app(
        release / "army.db", release / "rules_n5.db",
        season_databases={
            "its-16": pilot, "its-17": release / "its_17.db",
            "its-18": release / "its_18.db",
        },
    )
    status, _, body = wsgi_response(app, "/api/scenarios?collection=its-16")
    assert status == 200
    assert {row["slug"] for row in json.loads(body)["items"]} == {
        "annihilation", "battleground", "frontline", "superiority", "supremacy",
        "acquisition", "uplink-center", "cutthroat", "decapitation", "b-pong", "evacuation",
        "last-launch", "panic-room",
        "biotechvore", "frostbyte",
        "firefight", "the-armory",
        "supplies", "capture-and-protect",
        "highly-classified", "countermeasures",
        "mindwipe", "unmasking",
    }
    page = chrome.new_page(viewport={"width": 1440, "height": 900})
    route_browser_page(page, app, ORIGIN)
    errors: list[str] = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    try:
        page.goto(f"{ORIGIN}/scenarios?collection=its-16", wait_until="domcontentloaded")
        link = page.locator('#scenario-grid a[href="/scenarios/annihilation?collection=its-16"]')
        link.wait_for(state="visible", timeout=30000)
        assert page.locator(".scenario-card").count() == 23
        direct = page.locator('section[aria-labelledby="scenario-group-direct-action"]')
        assert direct.locator(".scenario-card").count() == 5
        assert {
            href.split("?")[0].rsplit("/", 1)[-1]
            for href in direct.locator("a[href*='/scenarios/']").evaluate_all(
                "links => links.map(link => link.getAttribute('href'))"
            )
        } == {"annihilation", "battleground", "cutthroat", "superiority", "uplink-center"}
        assert page.locator(
            'section[aria-labelledby="scenario-group-standard"] .scenario-card'
        ).count() == 18
        link.click()
        page.locator("#scenario-content").wait_for(state="visible", timeout=30000)
        assert "ITS Season 16, Part II: Uncharted Horizons" in page.locator(
            "#scenario-description"
        ).inner_text()
        select = page.locator("#scenario-army-points")
        for points, view_box in (
            (150, "0 0 24 32"), (200, "0 0 32 48"), (250, "0 0 32 48"),
            (300, "0 0 48 48"), (350, "0 0 48 48"), (400, "0 0 48 48"),
        ):
            query = f"collection=its-16&army_points={points}"
            status, _, body = wsgi_response(app, f"/api/scenarios/annihilation?{query}")
            assert status == 200
            detail = json.loads(body)
            assert detail["publication"]["collection_id"] == "its-16"
            assert detail["publication"]["revision"] == "0.2"
            assert len(detail["source_issues"]) == (2 if points == 350 else 0)
            select.select_option(str(points))
            page.wait_for_function(
                """points => document.querySelector('#scenario-content')?.hidden === false
                   && document.querySelector('.scenario-setup-card .scenario-facts dd')
                     ?.textContent?.trim() === points""",
                arg=str(points), timeout=30000,
            )
            assert _rendered_scenario_image(page).attrib["viewBox"] == view_box
            assert page.locator(".scenario-source-issue").count() == (2 if points == 350 else 0)
        for slug, central, far in (("battleground", 3, 4), ("frontline", 2, 3)):
            page.goto(
                f"{ORIGIN}/scenarios/{slug}?collection=its-16&army_points=300",
                wait_until="domcontentloaded",
            )
            page.locator("#scenario-content").wait_for(state="visible", timeout=30000)
            svg = _rendered_scenario_image(page)
            assert svg.attrib["viewBox"] == "0 0 48 48"
            text = " ".join(svg.itertext())
            assert f"Central Sector · {central} OP" in text
            assert f"A: 1 OP · B: {far} OP" in text
            assert page.locator(".scenario-source-issue").count() == 1
            if slug == "frontline":
                assert "Quantum Anomaly Zones" in page.locator("#scenario-content").inner_text()
            else:
                assert "Key Ops" in page.locator("#scenario-content").inner_text()
        for slug, special in (("superiority", "Dominant Key Ops"), ("supremacy", "QAZ Creatures")):
            query = "collection=its-16&army_points=300"
            status, _, body = wsgi_response(app, f"/api/scenarios/{slug}?{query}")
            assert status == 200
            detail = json.loads(body)
            assert detail["publication"]["collection_id"] == "its-16"
            markers = detail["placement"]["marker_dimensions"]
            assert len(markers) == 1
            assert markers[0]["marker_type"] == "console"
            assert markers[0]["count"] == 4 and markers[0]["diameter_mm"] == 40
            assert markers[0]["citation"]["source_id"] == "its-season-16-v0.2-en-pdf"
            assert markers[0]["citation"]["page"] == 9
            page.goto(f"{ORIGIN}/scenarios/{slug}?{query}", wait_until="domcontentloaded")
            page.locator("#scenario-content").wait_for(state="visible", timeout=30000)
            assert _rendered_scenario_image(page).attrib["viewBox"] == "0 0 48 48"
            content = page.locator("#scenario-content").inner_text()
            assert special in content
            assert "Hacker Bonus" in content
            assert "Operational Learning" not in content
        for slug in ("acquisition", "uplink-center"):
            query = "collection=its-16&army_points=150"
            status, _, body = wsgi_response(app, f"/api/scenarios/{slug}?{query}")
            assert status == 200
            detail = json.loads(body)
            assert detail["publication"]["collection_id"] == "its-16"
            markers = detail["placement"]["marker_dimensions"]
            assert {m["marker_type"]: m["count"] for m in markers} == {
                "antenna": 2, "tech-coffin": 1,
            }
            assert all(m["diameter_mm"] == 40 and m["citation"]["page"] == 9 for m in markers)
            assert all(m["citation"]["source_id"] == "its-season-16-v0.2-en-pdf" for m in markers)
            page.goto(f"{ORIGIN}/scenarios/{slug}?{query}", wait_until="domcontentloaded")
            page.locator("#scenario-content").wait_for(state="visible", timeout=30000)
            assert _rendered_scenario_image(page).attrib["viewBox"] == "0 0 24 32"
            content = page.locator("#scenario-content").inner_text()
            assert "Engineer and Hacker Bonus" in content
            assert "Operational Learning" not in content
            if slug == "acquisition":
                assert "QAZ Creatures" in content
                assert len(detail["tactical_support"]["options"]) == 12
                assert page.locator("#scenario-tactical-support").is_visible()
            else:
                assert "Active Lieutenant" in content
                assert "tactical_support" not in detail
                assert page.locator("#scenario-tactical-support").count() == 0
        for slug, special in (("cutthroat", "Key Ops"), ("decapitation", "Hazmat Ops")):
            query = "collection=its-16&army_points=300"
            status, _, body = wsgi_response(app, f"/api/scenarios/{slug}?{query}")
            assert status == 200
            detail = json.loads(body)
            assert detail["publication"]["collection_id"] == "its-16"
            page.goto(f"{ORIGIN}/scenarios/{slug}?{query}", wait_until="domcontentloaded")
            page.locator("#scenario-content").wait_for(state="visible", timeout=30000)
            assert _rendered_scenario_image(page).attrib["viewBox"] == "0 0 48 48"
            content = page.locator("#scenario-content").inner_text()
            assert special in content
            assert "Reinforced Tactical Link" in content
            if slug == "decapitation":
                assert "Designated Targets" in content
                assert "Mission ending source note" in content
                assert page.locator(".scenario-source-issue").count() == 1
            else:
                assert page.locator(".scenario-source-issue").count() == 0
        for slug in ("b-pong", "evacuation"):
            query = "collection=its-16&army_points=200"
            status, _, body = wsgi_response(app, f"/api/scenarios/{slug}?{query}")
            assert status == 200
            detail = json.loads(body)
            assert detail["publication"]["collection_id"] == "its-16"
            markers = detail["placement"]["marker_dimensions"]
            expected = {"console": 2, "tracking-beacon": 1} if slug == "b-pong" else {
                "console": 2, "civilian": 4,
            }
            assert {m["marker_type"]: m["count"] for m in markers} == expected
            assert all(m["citation"]["source_id"] == "its-season-16-v0.2-en-pdf" for m in markers)
            assert len(detail["tactical_support"]["options"]) == 12
            page.goto(f"{ORIGIN}/scenarios/{slug}?{query}", wait_until="domcontentloaded")
            page.locator("#scenario-content").wait_for(state="visible", timeout=30000)
            assert _rendered_scenario_image(page).attrib["viewBox"] == "0 0 32 48"
            content = page.locator("#scenario-content").inner_text()
            if slug == "b-pong":
                assert "Relocate the Tracking Beacon" in content
                assert page.locator(".scenario-source-issue").count() == 5
            else:
                assert "Forward Observer Bonus" in content
                assert "CivEvac (ITS 16)" in content
                assert page.locator(".scenario-source-issue").count() == 0
            assert page.locator("#scenario-tactical-support").is_visible()
        for slug in ("last-launch", "panic-room"):
            query = "collection=its-16&army_points=300"
            status, _, body = wsgi_response(app, f"/api/scenarios/{slug}?{query}")
            assert status == 200
            detail = json.loads(body)
            markers = detail["placement"]["marker_dimensions"]
            expected = {"tech-coffin": 2, "console": 1} if slug == "last-launch" else {"antenna": 4}
            assert {m["marker_type"]: m["count"] for m in markers} == expected
            assert all(m["citation"]["source_id"] == "its-season-16-v0.2-en-pdf" for m in markers)
            page.goto(f"{ORIGIN}/scenarios/{slug}?{query}", wait_until="domcontentloaded")
            page.locator("#scenario-content").wait_for(state="visible", timeout=30000)
            assert _rendered_scenario_image(page).attrib["viewBox"] == "0 0 48 48"
            content = page.locator("#scenario-content").inner_text()
            if slug == "last-launch":
                assert "Extract Identified Trooper" in content
                assert page.locator(".scenario-source-issue").count() == 3
                assert page.locator("#scenario-tactical-support").is_visible()
            else:
                assert "Biotechvore Plague Area" in content
                assert "Essential Personnel" in content
                assert page.locator(".scenario-source-issue").count() == 1
                assert page.locator("#scenario-tactical-support").count() == 0
        for slug in ("biotechvore", "frostbyte"):
            query = "collection=its-16&army_points=300"
            status, _, body = wsgi_response(app, f"/api/scenarios/{slug}?{query}")
            assert status == 200
            markers = json.loads(body)["placement"]["marker_dimensions"]
            expected = {} if slug == "biotechvore" else {"heating-unit": 4, "console": 3}
            assert {m["marker_type"]: m["count"] for m in markers} == expected
            page.goto(f"{ORIGIN}/scenarios/{slug}?{query}", wait_until="domcontentloaded")
            page.locator("#scenario-content").wait_for(state="visible", timeout=30000)
            assert _rendered_scenario_image(page).attrib["viewBox"] == "0 0 48 48"
            content = page.locator("#scenario-content").inner_text()
            if slug == "biotechvore":
                assert "Biotechvore Plague Area" in content
                assert page.locator("#scenario-tactical-support").count() == 0
            else:
                assert "Hazmat Ops" in content
                assert "Heating Units" in content
                assert page.locator("#scenario-tactical-support").is_visible()
        for slug, count in (("firefight", 3), ("the-armory", 2)):
            query = "collection=its-16&army_points=300"
            status, _, body = wsgi_response(app, f"/api/scenarios/{slug}?{query}")
            assert status == 200
            markers = json.loads(body)["placement"]["marker_dimensions"]
            assert {m["marker_type"]: m["count"] for m in markers} == {"panoply": count}
            page.goto(f"{ORIGIN}/scenarios/{slug}?{query}", wait_until="domcontentloaded")
            page.locator("#scenario-content").wait_for(state="visible", timeout=30000)
            assert _rendered_scenario_image(page).attrib["viewBox"] == "0 0 48 48"
            content = page.locator("#scenario-content").inner_text()
            assert "Panoply Chart" in content
            if slug == "firefight":
                assert "Designated Landing Area" in content
            else:
                assert "Open the Armory Gates" in content
                assert "INTELCOM" in content
        for slug in ("supplies", "capture-and-protect"):
            query = "collection=its-16&army_points=300"
            status, _, body = wsgi_response(app, f"/api/scenarios/{slug}?{query}")
            assert status == 200
            markers = json.loads(body)["placement"]["marker_dimensions"]
            expected = {"tech-coffin": 3} if slug == "supplies" else {"beacon": 2}
            assert {m["marker_type"]: m["count"] for m in markers} == expected
            page.goto(f"{ORIGIN}/scenarios/{slug}?{query}", wait_until="domcontentloaded")
            page.locator("#scenario-content").wait_for(state="visible", timeout=30000)
            assert _rendered_scenario_image(page).attrib["viewBox"] == "0 0 48 48"
            content = page.locator("#scenario-content").inner_text()
            if slug == "supplies":
                assert "Extract Supply Boxes" in content
                assert "QAZ Creatures" in content
                assert "Counterespionage" in content
            else:
                assert "Pick Up Beacon" in content
                assert "Hazmat Ops" in content
                assert "Provisions" in content
        for slug in ("highly-classified", "countermeasures"):
            query = "collection=its-16&army_points=300"
            status, _, body = wsgi_response(app, f"/api/scenarios/{slug}?{query}")
            assert status == 200
            requirements = json.loads(body)["setup"]["play_requirements"]
            page.goto(f"{ORIGIN}/scenarios/{slug}?{query}", wait_until="domcontentloaded")
            page.locator("#scenario-content").wait_for(state="visible", timeout=30000)
            assert _rendered_scenario_image(page).attrib["viewBox"] == "0 0 48 48"
            content = page.locator("#scenario-content").inner_text()
            if slug == "highly-classified":
                assert requirements["sharedClassifiedObjectives"] == 4
                assert requirements["classifiedObjectives"] == 1
                assert "Shared Main Classified Objectives" in content
                assert "High Difficulty Mode" in content
            else:
                assert requirements["sharedClassifiedObjectivesPool"] == 3
                assert requirements["hvts"] == 3
                assert "Shared Current Mission Objectives" in content
                assert "The shared pool is replenished during play" in content
                assert "Multiple HVTs" in content
        for slug in ("mindwipe", "unmasking"):
            query = "collection=its-16&army_points=300"
            status, _, body = wsgi_response(app, f"/api/scenarios/{slug}?{query}")
            assert status == 200
            payload = json.loads(body)
            markers = payload["placement"]["marker_dimensions"]
            expected = {"console": 2, "tech-coffin": 6} if slug == "mindwipe" else {"console": 3}
            assert {m["marker_type"]: m["count"] for m in markers} == expected
            page.goto(f"{ORIGIN}/scenarios/{slug}?{query}", wait_until="domcontentloaded")
            page.locator("#scenario-content").wait_for(state="visible", timeout=30000)
            assert _rendered_scenario_image(page).attrib["viewBox"] == "0 0 48 48"
            content = page.locator("#scenario-content").inner_text()
            if slug == "mindwipe":
                assert "Data Erasure" in content
                assert "Überhacker Special Order" in content
                assert "Rogue AI" in content
                assert page.locator("#scenario-tactical-support").is_visible()
            else:
                assert "Subterfuge" in content
                assert "Target Decoys" in content
                assert payload["setup"]["play_requirements"]["hvts"] == 3
                assert page.locator("#scenario-tactical-support").count() == 0
        refined = {
            "biotechvore": ("plague-area-depth",),
            "countermeasures": ("exclusion-zone-half-depth",),
            "firefight": ("outer-panoply-offset",),
            "frostbyte": ("heating-unit-deployment-offset", "heating-unit-dead-offset",
                          "outer-console-offset", "exclusion-zone-half-depth"),
            "mindwipe": ("console-side-offset", "server-side-offset",
                         "server-center-offset", "server-deployment-edge-offset"),
            "panic-room": ("antenna-side-offset", "plague-round-1-depth",
                           "plague-round-2-depth", "plague-round-3-depth"),
            "supplies": ("outer-tech-coffin-offset",),
            "the-armory": ("exclusion-zone-half-depth",),
            "unmasking": ("outer-console-offset", "exclusion-zone-half-depth"),
        }
        for slug, rulers in refined.items():
            for points, view_box in ((150, "0 0 24 32"), (200, "0 0 32 48"),
                                     (300, "0 0 48 48")):
                query = f"collection=its-16&army_points={points}"
                page.goto(f"{ORIGIN}/scenarios/{slug}?{query}", wait_until="domcontentloaded")
                page.locator("#scenario-content").wait_for(state="visible", timeout=30000)
                svg = _rendered_scenario_image(page)
                assert svg.attrib["viewBox"] == view_box
                by_id = {node.get("id"): node for node in svg.iter()}
                assert all(ruler in by_id for ruler in rulers), (slug, points)
                if slug in {"panic-room", "the-armory"}:
                    gate = "wide" if slug == "panic-room" else "narrow"
                    gates = [node for node in svg.iter() if node.get("data-gate") == gate]
                    assert {node.get("data-side") for node in gates} == {
                        "top", "bottom", "left", "right",
                    }
                    assert all(node.get("data-open") == str(gate == "wide").lower()
                               for node in gates)
                if slug == "firefight":
                    ruler = by_id["outer-panoply-offset"]
                    assert any(node.get("data-distance-inches") == str(
                        {150: 0, 200: 4, 300: 8}[points]
                    ) for node in ruler.iter())
                if slug == "frostbyte":
                    assert sum(node.get("data-marker-type") == "heating-unit"
                               for node in svg.iter()) == 4
                    for ruler_id, marker_id, distance in (
                        ("heating-unit-deployment-offset", "heating-unit-b-deployment", 4),
                        ("heating-unit-dead-offset", "heating-unit-a-dead",
                         10 if points == 150 else 14),
                    ):
                        ruler = by_id[ruler_id]
                        assert float(ruler.attrib["data-distance-inches"]) == distance
                        assert abs(float(ruler[0].attrib["x1"]) - float(
                            by_id[marker_id].attrib["cx"]
                        )) == pytest.approx(1.8)
                if slug == "mindwipe":
                    ruler = by_id["server-deployment-edge-offset"]
                    assert float(ruler.attrib["data-distance-inches"]) == (
                        4 if points == 150 else 6
                    )
                    assert abs(float(ruler[0].attrib["x1"]) - float(
                        by_id["server-a-c"].attrib["cx"]
                    )) == pytest.approx(1.8)
                if slug == "unmasking":
                    ruler = by_id["exclusion-zone-half-depth"]
                    assert float(ruler.attrib["data-distance-inches"]) == (
                        4 if points == 150 else 8
                    )
                    assert float(ruler[0].attrib["y1"]) == (16 if points == 150 else 24)
                if slug == "panic-room":
                    for round_no in range(1, 4):
                        ring = by_id[f"plague-round-{round_no}"]
                        assert ring.tag.endswith("}path")
                        assert ring.get("fill-rule") == "evenodd"
                        assert ring.attrib["d"].count("M") == 2
        assert not errors, errors
    finally:
        page.close()


@pytest.fixture(scope="module")
def scenario_app() -> Callable[..., Any]:
    """Serve the complete source-bound runtime database set."""
    return create_app_from_database_set(ROOT / "data/generated")


@pytest.fixture(scope="module")
def release_scenario_app() -> Callable[..., Any]:
    """Exercise the same validated set used for checkout and Docker serving."""
    return create_app_from_database_set(ROOT / "data/generated")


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


@pytest.fixture(scope="module")
def akial_source_issue_app(tmp_path_factory: pytest.TempPathFactory) -> Callable[..., Any]:
    location = tmp_path_factory.mktemp("akial-source-issues")
    curated = ROOT / "data/curated/its"
    season_databases = {}
    for season in ("17", "18"):
        output = location / f"its_{season}.db"
        build_its_database(
            curated / f"n5-its-season-{season}.json",
            output,
            shared_library=curated / "shared/its17-scenarios-v1.json" if season == "17" else None,
        )
        season_databases[f"its-{season}"] = output
    return create_app(
        ROOT / "data/generated/army.db", ROOT / "data/generated/rules_n5.db",
        season_databases=season_databases,
    )


@pytest.mark.parametrize("width", [1440, 390])
def test_akial_restriction_links_to_exact_source_issue(
    akial_source_issue_app: Callable[..., Any], chrome: Any, width: int,
) -> None:
    page = chrome.new_page(viewport={"width": width, "height": 900})
    route_browser_page(page, akial_source_issue_app, ORIGIN)
    errors: list[str] = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    try:
        for season, issue_id in (
            ("17", "its17-akial-interference-emit-retries-per-round"),
            ("18", "emit-once-per-round-vs-retries"),
        ):
            anchor = f"#scenario-source-issue-{issue_id}"
            path = f"/scenarios/akial-interference?collection=its-{season}&army_points=300"
            page.goto(ORIGIN + path, wait_until="domcontentloaded")
            skill = page.locator(".scenario-skills .skill-reference-entry").filter(
                has=page.get_by_role("heading", name="Emit Akial Interference", exact=True),
            )
            skill.wait_for(state="visible", timeout=30000)
            restrictions = skill.locator('[data-rule-fact="restrictions"]')
            row = restrictions.locator("li").filter(has_text="only once per Game Round")
            assert row.count() == 1
            tag = row.get_by_role("link", name="Uncertain", exact=True)
            assert tag.get_attribute("href") == anchor
            assert skill.locator('[data-rule-fact="clarifications"]').count() == 0
            assert "failed" in skill.locator('[data-rule-fact="effects"]').inner_text().lower()
            note = page.locator(anchor)
            assert note.count() == 1
            assert note.get_attribute("data-provenance") == "source-uncertainty"
            assert "attempts" in note.inner_text()
            tag.click()
            assert page.evaluate("location.hash") == anchor
            assert note.evaluate("node => node.getBoundingClientRect().top < innerHeight")
            skill_path = f"/skills/its-{season}-akial-interference-emit-akial-interference"
            page.goto(ORIGIN + skill_path, wait_until="domcontentloaded")
            link = page.locator('[data-rule-fact="restrictions"]').get_by_role(
                "link", name="Uncertain", exact=True,
            )
            link.wait_for(state="visible", timeout=30000)
            assert link.get_attribute("href") == path + anchor
            link.click()
            page.locator(anchor).wait_for(state="visible", timeout=30000)
            assert page.evaluate("location.hash") == anchor
            assert page.locator(anchor).evaluate(
                "node => node.getBoundingClientRect().top < innerHeight"
            )
        assert not errors, errors
    finally:
        page.close()


@pytest.mark.parametrize("width", [1440, 390])
def test_rules_content_hierarchy_across_palettes(
    scenario_app: Callable[..., Any], chrome: Any, width: int,
) -> None:
    """Audit real cards across every palette without reclassifying source text."""
    from infinity_db.theme_palette import palette_options

    page = chrome.new_page(viewport={"width": width, "height": 900})
    route_browser_page(page, scenario_app, ORIGIN)
    errors: list[str] = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    try:
        for path, expected_roles in (
            ("/skills/immunity", {
                "reviewed-explanation": "solid", "source-example": "dashed",
                "reviewed-interpretation": "double",
            }),
            ("/fireteams", {"source-faq": "solid", "source-discrepancy": "solid"}),
            ("/scenarios/domination?army_points=350", {"source-uncertainty": "solid"}),
        ):
            page.goto(f"{ORIGIN}{path}", wait_until="domcontentloaded")
            for role in expected_roles:
                page.locator(f'[data-provenance="{role}"]').first.wait_for(
                    state="visible", timeout=30000,
                )
            failures = page.evaluate(
                """({palettes, roles}) => {
                  const root = document.documentElement;
                  const failures = [];
                  for (const palette of palettes) {
                    for (const mode of ["light", "dark"]) {
                      root.dataset.themePalette = palette;
                      root.dataset.theme = mode;
                      for (const [role, border] of Object.entries(roles)) {
                        const node = document.querySelector('[data-provenance="' + role + '"]');
                        const style = getComputedStyle(node);
                        const expectedSurface = role.startsWith("source-discrepancy")
                          || role === "source-uncertainty"
                          ? "--color-status-warning-surface" : "--color-surface-default";
                        const probe = document.createElement("span");
                        probe.style.color = "var(" + expectedSurface + ")";
                        root.append(probe);
                        const expected = getComputedStyle(probe).color;
                        probe.remove();
                        if (style.borderInlineStartStyle !== border
                            || style.backgroundColor !== expected) {
                          failures.push([palette, mode, role, style.borderInlineStartStyle,
                            style.backgroundColor, expected]);
                        }
                      }
                      const primary = getComputedStyle(root)
                        .getPropertyValue("--color-text-primary");
                      const probe = document.createElement("span");
                      probe.style.color = primary;
                      root.append(probe);
                      const expectedPrimary = getComputedStyle(probe).color;
                      probe.remove();
                      for (const node of document.querySelectorAll(
                        '.detail-fact-group:is([data-provenance="maintained-rule"],'
                        + ' [data-provenance="reviewed-explanation"]) > .detail-list,'
                        + ' :is([data-provenance="source-faq"], [data-provenance="source-example"],'
                        + ' [data-provenance="reviewed-interpretation"]) > .detail-copy'
                      )) {
                        if (getComputedStyle(node).color !== expectedPrimary) {
                          failures.push([palette, mode, "prose color", node.className]);
                        }
                      }
                      if (root.scrollWidth > innerWidth + 1) {
                        failures.push([palette, mode, "overflow", root.scrollWidth]);
                      }
                    }
                  }
                  return failures;
                }""",
                {"palettes": [option["value"] for option in palette_options()],
                 "roles": expected_roles},
            )
            assert not failures, (path, failures)
        assert not errors, errors
    finally:
        page.close()


@pytest.mark.parametrize("width", (1440, 390, 320))
@pytest.mark.parametrize(
    ("slug", "page_number", "required", "excluded", "inbound_path"),
    (
        (
            "neurocinetics", 104,
            (
                "During the Active Turn",
                "reduced to 1",
                "During the Reactive Turn",
                "full Burst against a single target",
                "Burst MODs apply in the Reactive Turn",
            ),
            "The ARO must target one of the Troopers activated by the Order",
            "/skills",
        ),
        (
            "total-reaction", 116,
            (
                "When declaring a BS Attack ARO",
                "full Burst of the selected weapon",
                "including Burst MODs",
                "target one of the Troopers activated by the Order",
            ),
            "During the Active Turn, the Burst of all",
            "/weapons/armed-turret",
        ),
    ),
)
def test_reactive_burst_skill_permissions_normal_browser(
    release_scenario_app: Callable[..., Any], chrome: Any, width: int,
    slug: str, page_number: int, required: tuple[str, ...],
    excluded: str, inbound_path: str,
) -> None:
    """V1-A08: Neurocinetics and Total Reaction retain distinct Burst scope."""
    page = chrome.new_page(viewport={"width": width, "height": 900})
    route_browser_page(page, release_scenario_app, ORIGIN)
    errors: list[str] = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    try:
        response = page.goto(f"{ORIGIN}/skills", wait_until="domcontentloaded")
        assert response is not None and response.status == 200
        entry = page.locator(f'#catalog-list a[href="/skills/{slug}"]')
        entry.wait_for(state="visible", timeout=30000)
        entry.click()
        page.wait_for_url(f"{ORIGIN}/skills/{slug}", timeout=30000)
        card = page.locator(f"#rule-skill-{slug}")
        card.wait_for(state="visible", timeout=30000)
        visible = card.inner_text()
        for phrase in required:
            assert phrase in visible, (slug, width, phrase)
        assert excluded not in visible, (slug, width, excluded)
        assert f"p. {page_number}" in page.locator(
            f'[data-rule-source-for="rule-skill-{slug}"] .rules-source-citations'
        ).inner_text()
        link = card.locator('a[href="/skills/bs-attack"]').first
        link.wait_for(state="visible", timeout=10000)
        assert page.evaluate(
            "() => document.documentElement.scrollWidth <= innerWidth + 1"
        ), (slug, width)
        page.goto(f"{ORIGIN}{inbound_path}", wait_until="domcontentloaded")
        selector = f'a[href="/skills/{slug}"]'
        if inbound_path == "/skills":
            selector = f"#catalog-list {selector}"
        inbound = page.locator(selector).first
        inbound.wait_for(state="visible", timeout=30000)
        inbound.focus()
        inbound.press("Enter")
        page.wait_for_url(f"{ORIGIN}/skills/{slug}", timeout=30000)
        assert not errors, (slug, width, errors)
    finally:
        page.close()


@pytest.mark.parametrize("width", (1440, 390, 320))
@pytest.mark.parametrize(
    ("slug", "pages", "clauses", "related"),
    (
        (
            "combat-instinct", (88, 112, 20),
            (
                "other MODs and ARO conditions still apply",
                "ordinary Zone of Control eligibility",
                "does not create LoF",
                "does not grant an outside-LoF response",
                "ignores the MODs imposed by Surprise Attack",
            ),
            "/skills/surprise-attack",
        ),
        (
            "sixth-sense", (111, 112, 20),
            (
                "Attacks directed at them from outside LoF",
                "not arbitrary movement outside LoF",
                "only to Attacks directed at the user",
                "without granting unrestricted LoF",
                "MSV1 by itself still has its printed -6",
            ),
            "/skills/stealth",
        ),
    ),
)
def test_stealth_counter_reaction_permissions_normal_browser(
    release_scenario_app: Callable[..., Any], chrome: Any, width: int,
    slug: str, pages: tuple[int, ...], clauses: tuple[str, ...], related: str,
) -> None:
    """V1-A08: Combat Instinct and Sixth Sense do not grant equivalent AROs."""
    page = chrome.new_page(viewport={"width": width, "height": 900})
    route_browser_page(page, release_scenario_app, ORIGIN)
    errors: list[str] = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    try:
        response = page.goto(f"{ORIGIN}/skills", wait_until="domcontentloaded")
        assert response is not None and response.status == 200
        entry = page.locator(f'#catalog-list a[href="/skills/{slug}"]')
        entry.wait_for(state="visible", timeout=30000)
        entry.click()
        page.wait_for_url(f"{ORIGIN}/skills/{slug}", timeout=30000)
        card = page.locator(f"#rule-skill-{slug}")
        card.wait_for(state="visible", timeout=30000)
        visible = card.inner_text()
        for fragment in clauses:
            assert fragment in visible, (slug, width, fragment)
        # Compare is editorial context, not part of the Skill's rule definition.
        definition_parts = card.locator(
            ":scope > :not(.rule-comparison-grid, .catalog-comparisons)"
        )
        definition = "\n".join(definition_parts.all_inner_texts())
        if slug == "combat-instinct":
            assert "The user can respond to Attacks directed at them" not in definition
        else:
            assert "ignores Surprise Attack MODs" not in definition
        citations = page.locator(
            f'[data-rule-source-for="rule-skill-{slug}"] .rules-source-citations'
        ).inner_text()
        for number in pages:
            assert f"p. {number}" in citations, (slug, width, number)
        assert page.evaluate(
            "() => document.documentElement.scrollWidth <= innerWidth + 1"
        ), (slug, width)
        link = card.locator(f'a[href="{related}"]').first
        link.wait_for(state="visible", timeout=10000)
        link.focus()
        link.press("Enter")
        page.wait_for_url(f"{ORIGIN}{related}", timeout=30000)
        assert not errors, (slug, width, errors)
    finally:
        page.close()


@pytest.mark.parametrize("width", (1440, 390, 320))
@pytest.mark.parametrize(
    ("slug", "source_page", "expected", "inbound_path", "outbound_path"),
    (
        (
            "activate-disco-ball", 71,
            (
                "Deactivator", "allied", "LoF", "Zone of Control",
                "Enemy Disco Balls cannot be activated", "WIP +3",
                "Conclusion Step", "States Phase",
            ),
            "/weapons/disco-baller", "/equipment/deactivator",
        ),
        (
            "request-specball", 98,
            (
                "Game Round 2 or 3", "Active Turn", "55 mm",
                "PH 15", "two different items", "once per game",
                "at the end of that Order", "English printing discrepancy",
                "Request Speedball",
            ),
            "/skills/infinity-spec-ops", "/skills/combat-jump",
        ),
    ),
)
def test_added_source_skills_normal_browser(
    release_scenario_app: Callable[..., Any], chrome: Any, width: int,
    slug: str, source_page: int, expected: tuple[str, ...],
    inbound_path: str, outbound_path: str,
) -> None:
    """V1-A08: newly added source Skills remain readable on the release pair."""
    page = chrome.new_page(viewport={"width": width, "height": 900})
    route_browser_page(page, release_scenario_app, ORIGIN)
    errors: list[str] = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    try:
        response = page.goto(f"{ORIGIN}/skills", wait_until="domcontentloaded")
        assert response is not None and response.status == 200
        entry = page.locator(f'#catalog-list a[href="/skills/{slug}"]')
        entry.wait_for(state="visible", timeout=30000)
        entry.click()
        page.wait_for_url(f"{ORIGIN}/skills/{slug}", timeout=30000)
        rule = page.locator(f"#rule-skill-{slug}")
        rule.wait_for(state="visible", timeout=30000)
        sources = page.locator(f'[data-rule-source-for="rule-skill-{slug}"]')
        visible = rule.inner_text() + "\n" + sources.inner_text()
        for phrase in expected:
            assert phrase in visible, (slug, width, phrase)
        if slug == "request-specball":
            # Source discrepancies belong to the separate source section.
            assert "English printing discrepancy" in sources.inner_text()
            assert "Requesting a Speedball" in sources.inner_text()
            assert "Request Speedball" in rule.inner_text()
            # ITS 18 TEAM-OPS restrictions are shown only after selecting
            # that season's explicit Extra context, never on this N5 Skill.
            assert "TEAM-OPS" not in visible
        assert f"p. {source_page}" in sources.locator(".rules-source-citations").inner_text()
        outbound = rule.locator(f'a[href="{outbound_path}"]').first
        outbound.wait_for(state="visible", timeout=10000)
        assert page.evaluate(
            "() => document.documentElement.scrollWidth <= innerWidth + 1"
        ), (slug, width)
        page.goto(f"{ORIGIN}{inbound_path}", wait_until="domcontentloaded")
        inbound = page.locator(f'a[href="/skills/{slug}"]').first
        inbound.wait_for(state="visible", timeout=30000)
        inbound.focus()
        inbound.press("Enter")
        page.wait_for_url(f"{ORIGIN}/skills/{slug}", timeout=30000)
        page.locator(f"#rule-skill-{slug}").wait_for(
            state="visible", timeout=30000,
        )
        assert not errors, (slug, width, errors)
    finally:
        page.close()


@pytest.mark.parametrize("width", (1440, 390, 320))
def test_modifiers_explained_normal_reference_navigation(
    release_scenario_app: Callable[..., Any], chrome: Any, width: int,
) -> None:
    """V1-A08: reviewed MOD boundaries are readable via normal rule/weapon routes."""
    page = chrome.new_page(viewport={"width": width, "height": 900})
    route_browser_page(page, release_scenario_app, ORIGIN)
    errors: list[str] = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    try:
        response = page.goto(f"{ORIGIN}/rules", wait_until="domcontentloaded")
        assert response is not None and response.status == 200
        rule_link = page.locator(
            '#catalog-list a[href="/rules/modifiers-explained"]'
        )
        rule_link.wait_for(state="visible", timeout=30000)
        rule_link.click()
        page.wait_for_url(f"{ORIGIN}/rules/modifiers-explained", timeout=30000)
        card = page.locator("#rule-rule-modifiers-explained")
        card.wait_for(state="visible", timeout=30000)
        visible = card.inner_text()
        for phrase in (
            "round brackets", "only while using that entry",
            "Positive MODs benefit the user", "Negative MODs apply to enemies",
            "Automatic Skills", "Face to Face Rolls",
            "reroll one die", "Active Turn", "B6",
            "PARA CC Weapon", "Saving Roll",
        ):
            assert phrase in visible, (width, phrase)
        citations = card.locator(".rules-source-citations").inner_text()
        assert "p. 68" in citations and "p. 75" in citations
        for href in ("/rules/special-dice", "/weapons/para-cc-weapon"):
            link = card.locator(f'a[href="{href}"]').first
            link.wait_for(state="visible", timeout=10000)
        assert page.evaluate(
            "() => document.documentElement.scrollWidth <= innerWidth + 1"
        ), width

        page.goto(f"{ORIGIN}/weapons/trench-hammer", wait_until="domcontentloaded")
        inbound = page.locator('a[href="/rules/modifiers-explained"]').first
        inbound.wait_for(state="visible", timeout=30000)
        inbound.focus()
        inbound.press("Enter")
        page.wait_for_url(f"{ORIGIN}/rules/modifiers-explained", timeout=30000)
        page.locator("#rule-rule-modifiers-explained").wait_for(
            state="visible", timeout=30000,
        )
        assert not errors, errors
    finally:
        page.close()


@pytest.mark.parametrize("width", (1440, 390, 320))
def test_command_token_general_reference_normal_browser(
    release_scenario_app: Callable[..., Any], chrome: Any, width: int,
) -> None:
    """V1S-032A: command module is discoverable and links its scoped uses."""
    page = chrome.new_page(viewport={"width": width, "height": 900})
    route_browser_page(page, release_scenario_app, ORIGIN)
    errors: list[str] = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    try:
        response = page.goto(f"{ORIGIN}/rules", wait_until="domcontentloaded")
        assert response is not None and response.status == 200
        link = page.locator('#catalog-list a[href="/rules/command-tokens"]')
        link.wait_for(state="visible", timeout=30000)
        link.click()
        page.wait_for_url(f"{ORIGIN}/rules/command-tokens", timeout=30000)
        card = page.locator("#rule-rule-command-tokens")
        card.wait_for(state="visible", timeout=30000)
        body = card.inner_text()
        for phrase in (
            "four Command Tokens", "Strategic", "Executive", "Operational",
            "one Procedural", "one Logistical", "more than ten",
            "two Speedball Tokens", "ten-member limit", "Possessed State",
            "Irregular Order", "Guts Roll", "Fireteam Leader",
            "Reactive Turn", "cannot be spent",
        ):
            assert phrase in body, (width, phrase)
        cites = card.locator(".rules-source-citations").inner_text()
        assert "p. 128" in cites and "p. 129" in cites
        strategic = card.locator(
            'a[href="/rules/command-token-strategic-use"]'
        ).first
        strategic.wait_for(state="visible", timeout=10000)
        assert page.evaluate(
            "() => document.documentElement.scrollWidth <= innerWidth + 1"
        ), width
        strategic.focus()
        strategic.press("Enter")
        page.wait_for_url(
            f"{ORIGIN}/rules/command-token-strategic-use", timeout=30000,
        )
        page.locator("#rule-rule-command-token-strategic-use").wait_for(
            state="visible", timeout=30000,
        )
        assert not errors, (width, errors)
    finally:
        page.close()


@pytest.mark.parametrize("width", (1440, 390, 320))
def test_source_ecm_variant_summaries_normal_browser(
    release_scenario_app: Callable[..., Any], chrome: Any, width: int,
) -> None:
    """Source-specific ECM attack types remain clear on the parent Equipment page."""
    page = chrome.new_page(viewport={"width": width, "height": 900})
    route_browser_page(page, release_scenario_app, ORIGIN)
    errors: list[str] = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    try:
        response = page.goto(f"{ORIGIN}/equipment/ecm", wait_until="domcontentloaded")
        assert response is not None and response.status == 200
        for slug, phrase in (
            ("guided", "Guided Attacks targeting its owner"),
            ("hacker", "Hacking Programs against its owner"),
        ):
            card = page.locator(f"#rule-equipment-ecm-{slug}")
            card.wait_for(state="visible", timeout=30000)
            assert phrase in card.inner_text(), (width, slug)
            assert "p. 122" in card.locator(".rules-source-citations").inner_text()
            assert card.locator('a[href="/equipment/ecm"]').count() >= 1
        assert page.evaluate(
            "() => document.documentElement.scrollWidth <= innerWidth + 1"
        ), width
        assert not errors, errors
    finally:
        page.close()


@pytest.mark.parametrize("width", (1440, 390, 320))
def test_added_equipment_firewall_normal_browser(
    release_scenario_app: Callable[..., Any], chrome: Any, width: int,
) -> None:
    """V1-A08: Firewall is public; ECM source variants remain non-standalone."""
    page = chrome.new_page(viewport={"width": width, "height": 900})
    route_browser_page(page, release_scenario_app, ORIGIN)
    errors: list[str] = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    try:
        response = page.goto(f"{ORIGIN}/equipment", wait_until="domcontentloaded")
        assert response is not None and response.status == 200
        link = page.locator('#catalog-list a[href="/equipment/firewall"]')
        link.wait_for(state="visible", timeout=30000)
        link.click()
        page.wait_for_url(f"{ORIGIN}/equipment/firewall", timeout=30000)
        card = page.locator("#rule-equipment-firewall")
        card.wait_for(state="visible", timeout=30000)
        visible = card.inner_text()
        for phrase in ("Comms Attack", "+3", "-3", "-6", "only one", "Isolated"):
            assert phrase in visible, (width, phrase)
        sources = page.locator('[data-rule-source-for="rule-equipment-firewall"]')
        assert "p. 55" in sources.locator(".rules-source-citations").inner_text()
        assert page.evaluate(
            "() => document.documentElement.scrollWidth <= innerWidth + 1"
        ), width
        assert not errors, errors
    finally:
        page.close()


@pytest.mark.parametrize("width", (1440, 390, 320))
@pytest.mark.parametrize("theme", ("light", "dark"))
def test_tinbot_reference_only_variants_normal_browser(
    release_scenario_app: Callable[..., Any], chrome: Any, width: int, theme: str,
) -> None:
    status, _, body = wsgi_response(release_scenario_app, "/api/equipment/tinbot")
    assert status == 200
    item = json.loads(body)
    references = {
        record["id"]: record for record in item["reference_only_variants"]
    }
    expected = {
        "albedo": ("/equipment/albedo", "#rule-equipment-albedo"),
        "neurocinetics": ("/skills/neurocinetics", "#rule-skill-neurocinetics"),
    }
    page = chrome.new_page(viewport={"width": width, "height": 900})
    route_browser_page(page, release_scenario_app, ORIGIN)
    page.add_init_script(f"sessionStorage.setItem('infinity-db-theme', '{theme}')")
    errors: list[str] = []
    failures: list[str] = []
    usage_requests: list[str] = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.on("requestfailed", lambda request: failures.append(request.url))
    page.on(
        "request",
        lambda request: usage_requests.append(request.url)
        if "/api/variant-usage?" in request.url else None,
    )
    try:
        response = page.goto(f"{ORIGIN}/equipment", wait_until="domcontentloaded")
        assert response is not None and response.status == 200
        entry = page.locator('#catalog-list a[href="/equipment/tinbot"]')
        entry.wait_for(state="visible", timeout=30000)
        entry.focus()
        assert entry.evaluate("node => document.activeElement === node")
        entry.press("Enter")
        page.wait_for_url(f"{ORIGIN}/equipment/tinbot", timeout=30000)
        section = page.locator("section.rules-reference").filter(
            has=page.get_by_role("heading", name="Other variant references", exact=True),
        )
        section.wait_for(state="visible", timeout=30000)
        page.wait_for_load_state("networkidle")
        assert not usage_requests
        assert page.locator(".exact-variant-usage").count() == 0
        assert page.locator("html").get_attribute("data-theme") == theme
        assert section.locator(":scope > .detail-copy").inner_text() == (
            "These variants are not listed for this Equipment in the current Army data. "
            "The references do not imply Unit availability. Family sources may describe "
            "the parent Equipment rather than confirm every named combination."
        )
        parent_citations = page.locator("#rule-equipment-tinbot .rules-source-citations")
        assert "p. 127" in parent_citations.inner_text()
        assert "p. 127 (TinBot)" not in parent_citations.inner_text()
        for slug, (href, _) in expected.items():
            record = references[f"equipment:tinbot-{slug}"]
            card = section.locator(f"#rule-equipment-tinbot-{slug}")
            assert card.locator("h3").inner_text() == record["name"]
            assert "[[" not in card.inner_text()
            citations = card.locator(".rules-source-citations")
            assert "p. 127 (TinBot)" in citations.inner_text()
            links = citations.locator("a")
            sources = [citation for citation in record["citations"] if citation["source_url"]]
            assert links.count() == len(sources) >= 1
            for index, citation in enumerate(sources):
                source = links.nth(index)
                assert source.get_attribute("href") == citation["source_url"]
                assert source.get_attribute("target") == "_blank"
                assert source.get_attribute("rel") == "noopener noreferrer"
                source.focus()
                page.keyboard.press("Shift+Tab")
                page.keyboard.press("Tab")
                assert source.evaluate("node => document.activeElement === node")
            assert card.locator(f'a[href="{href}"]').count() >= 1
            assert page.locator(f'a[href="/equipment/tinbot-{slug}"]').count() == 0
        assert not page.evaluate(
            "() => document.documentElement.scrollWidth > innerWidth + 1"
        ), (width, theme)

        slug = "albedo" if theme == "light" else "neurocinetics"
        href, destination = expected[slug]
        link = section.locator(f"#rule-equipment-tinbot-{slug}").locator(
            f'a[href="{href}"]',
        ).first
        link.focus()
        link.press("Enter")
        page.wait_for_url(f"{ORIGIN}{href}", timeout=30000)
        page.locator(destination).wait_for(state="visible", timeout=30000)
        assert not errors and not failures, (width, theme, errors, failures)
    finally:
        page.close()


@pytest.mark.parametrize("width", (1440, 390, 320))
@pytest.mark.parametrize("theme", ("light", "dark"))
def test_skill_faq_card_padding_and_developer_occurrence_geometry(
    release_scenario_app: Callable[..., Any], chrome: Any, width: int, theme: str,
) -> None:
    """VD-0112: source card geometry and exact-usage visibility at three widths."""
    page = chrome.new_page(viewport={"width": width, "height": 900})
    route_browser_page(page, release_scenario_app, ORIGIN)
    page.add_init_script(
        f"sessionStorage.setItem('infinity-db-theme', '{theme}');"
        "sessionStorage.setItem('infinity-db-developer-mode', 'false');"
    )
    errors: list[str] = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    try:
        page.goto(f"{ORIGIN}/skills/climb", wait_until="domcontentloaded")
        group = page.locator("#skill-content .faq-rulings")
        group.wait_for(state="visible", timeout=30000)
        assert group.evaluate(
            "(node) => parseFloat(getComputedStyle(node).marginTop) >= 24"
        )
        card = group.locator(".faq-dated-clarification").first
        card.wait_for(state="visible", timeout=30000)
        assert card.locator("h3").evaluate(
            "node => getComputedStyle(node).backgroundColor === 'rgba(0, 0, 0, 0)'"
        )
        card_box = card.bounding_box()
        assert card_box
        for selector in ("h3", ".detail-copy", ".faq-publication-source"):
            box = card.locator(selector).first.bounding_box()
            assert box, (width, theme, selector)
            assert box["x"] >= card_box["x"] + 12, selector
            assert box["x"] + box["width"] <= card_box["x"] + card_box["width"] - 12
        source = card.locator(".faq-publication-source")
        assert source.locator(".rules-provenance-label").inner_text().strip() == "Sources:"
        assert source.locator("a").count() == 1
        assert group.locator(":scope > .detail-source").count() == 0

        usage = page.locator(".exact-variant-usage")
        assert usage.count() == 0, (width, theme)
        page.locator('button[aria-controls="settings-menu"]').click()
        toggle = page.locator("#developer-mode-toggle")
        toggle.set_checked(True)
        page.locator('button[aria-controls="settings-menu"]').click()
        usage.wait_for(state="visible", timeout=30000)
        assert usage.evaluate(
            "(node) => parseFloat(getComputedStyle(node).marginTop) >= 24"
            " && parseFloat(getComputedStyle(node).marginBottom) >= 24"
        )
        disclosure = usage.locator(".exact-variant-group").first
        summary = disclosure.locator("summary")
        summary.focus()
        summary.press("Enter")
        assert disclosure.evaluate("(node) => node.open")
        assert page.evaluate(
            "() => document.documentElement.scrollWidth <= window.innerWidth + 1"
        ), (width, theme)
        page.locator('button[aria-controls="settings-menu"]').click()
        toggle.set_checked(False)
        assert usage.is_hidden()
        assert not errors, (width, theme, errors)
    finally:
        page.close()


@pytest.mark.parametrize(("route", "minimum_cards"), (
    ("/skills/jump", 2),
    ("/equipment/deployable-cover", 1),
))
@pytest.mark.parametrize("width", (1440, 390, 320))
@pytest.mark.parametrize("theme", ("light", "dark"))
def test_faq_single_source_line_and_card_separation(
    release_scenario_app: Callable[..., Any], chrome: Any,
    route: str, minimum_cards: int, width: int, theme: str,
) -> None:
    """VD-0114: one linked source per FAQ and stable spacing in player views."""
    page = chrome.new_page(viewport={"width": width, "height": 900})
    route_browser_page(page, release_scenario_app, ORIGIN)
    page.add_init_script(
        f"sessionStorage.setItem('infinity-db-theme', '{theme}');"
        "sessionStorage.setItem('infinity-db-developer-mode', 'false');"
    )
    errors: list[str] = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    try:
        page.goto(f"{ORIGIN}{route}", wait_until="domcontentloaded")
        group = page.locator(".faq-rulings")
        group.wait_for(state="visible", timeout=30000)
        assert group.locator(":scope > .detail-source").count() == 0
        assert group.evaluate(
            "(node) => parseFloat(getComputedStyle(node).marginTop) >= 24"
            " && parseFloat(getComputedStyle(node).marginBottom) >= 24"
        )
        assert group.evaluate(
            """(node) => {
              let next = node.nextElementSibling;
              while (next && getComputedStyle(next).display === 'none') {
                next = next.nextElementSibling;
              }
              return !next ||
                next.getBoundingClientRect().top - node.getBoundingClientRect().bottom >= 16;
            }"""
        ), (route, width, theme)
        cards = group.locator(".faq-dated-clarification")
        assert cards.count() >= minimum_cards
        for i in range(cards.count()):
            card = cards.nth(i)
            assert card.evaluate("node => getComputedStyle(node).rowGap") == "12px"
            assert card.locator("h3").evaluate(
                "node => getComputedStyle(node).backgroundColor"
            ) == "rgba(0, 0, 0, 0)"
            source = card.locator(".faq-publication-source")
            assert source.count() == 1
            assert source.locator(".rules-provenance-label").inner_text().strip() == "Sources:"
            assert source.locator("a").count() == 1
            assert "date anchor" not in source.inner_text()
            assert card.evaluate(
                "(node) => parseFloat(getComputedStyle(node).paddingLeft) >= 18"
            )
            if i:
                previous = cards.nth(i - 1).bounding_box()
                current = card.bounding_box()
                assert previous and current
                assert current["y"] - (previous["y"] + previous["height"]) >= 12
        assert page.evaluate(
            "() => document.documentElement.scrollWidth <= innerWidth + 1"
        ), (route, width, theme)
        assert not errors, (route, width, theme, errors)
    finally:
        page.close()


def test_tinbot_reference_only_variants_keep_unfiltered_classification(
    release_scenario_app: Callable[..., Any], chrome: Any,
) -> None:
    page = chrome.new_page(viewport={"width": 1440, "height": 900})
    route_browser_page(page, release_scenario_app, ORIGIN)
    requests = 0

    def filter_units(route: Any) -> None:
        nonlocal requests
        requests += 1
        if requests == 1:
            status, _, body = wsgi_response(release_scenario_app, route.request.url)
            route.fulfill(status=status, content_type="application/json", body=body)
        else:
            route.fulfill(status=200, content_type="application/json", body='{"ids":[]}')

    page.route("**/api/visible-unit-ids*", filter_units)
    errors: list[str] = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    try:
        page.add_init_script("sessionStorage.setItem('infinity-db-developer-mode', 'true')")
        page.goto(f"{ORIGIN}/equipment/tinbot", wait_until="domcontentloaded")
        page.locator("#rule-equipment-tinbot-firewall").wait_for(
            state="visible", timeout=30000,
        )
        page.wait_for_load_state("networkidle")
        exact_usage = page.locator(".exact-variant-usage").all_inner_texts()
        page.locator('button[aria-controls="settings-menu"]').click()
        toggle = page.locator("#mercs-filter")
        with page.expect_response("**/api/visible-unit-ids*"):
            toggle.set_checked(not toggle.is_checked())
        page.wait_for_function(
            """() => !document.querySelector("#rule-equipment-tinbot-firewall")
                && document.querySelector("#rule-equipment-tinbot-albedo")
                && document.querySelector("#rule-equipment-tinbot-neurocinetics")"""
        )
        assert requests >= 2
        assert page.locator("#rule-equipment-tinbot-albedo").count() == 1
        assert page.locator("#rule-equipment-tinbot-neurocinetics").count() == 1
        assert page.get_by_role("heading", name="Other variant references").count() == 1
        assert page.locator(
            "#item-content .usage-section-group:not(.exact-variant-usage)"
        ).count() == 0
        assert page.locator(".exact-variant-usage").all_inner_texts() == exact_usage
        assert not errors, errors
    finally:
        page.close()


@pytest.mark.parametrize("width", (1440, 390, 320))
def test_unpublished_tinbot_source_variant_is_not_a_fake_public_route(
    release_scenario_app: Callable[..., Any], chrome: Any, width: int,
) -> None:
    """N5 source ID 188 is reviewed but absent from published TinBot usage."""
    page = chrome.new_page(viewport={"width": width, "height": 900})
    route_browser_page(page, release_scenario_app, ORIGIN)
    errors: list[str] = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    try:
        response = page.goto(f"{ORIGIN}/equipment", wait_until="domcontentloaded")
        assert response is not None and response.status == 200
        assert page.locator(
            '#catalog-list a[href="/equipment/tinbot-neurocinetics"]'
        ).count() == 0
        entry = page.locator('#catalog-list a[href="/equipment/tinbot"]')
        entry.wait_for(state="visible", timeout=30000)
        entry.click()
        page.wait_for_url(f"{ORIGIN}/equipment/tinbot", timeout=30000)
        details = page.locator("#item-content")
        details.wait_for(state="visible", timeout=30000)
        assert "TinBot" in page.locator("#item-name").inner_text()
        reference = details.locator("#rule-equipment-tinbot-neurocinetics")
        reference.wait_for(state="visible", timeout=30000)
        assert reference.locator('a[href="/skills/neurocinetics"]').count() >= 1
        assert details.locator('a[href="/equipment/tinbot-neurocinetics"]').count() == 0
        assert page.evaluate(
            "() => document.documentElement.scrollWidth <= innerWidth + 1"
        ), width

        page.goto(f"{ORIGIN}/skills", wait_until="domcontentloaded")
        skill = page.locator('#catalog-list a[href="/skills/neurocinetics"]')
        skill.wait_for(state="visible", timeout=30000)
        skill.focus()
        skill.press("Enter")
        page.wait_for_url(f"{ORIGIN}/skills/neurocinetics", timeout=30000)
        page.locator("#rule-skill-neurocinetics").wait_for(
            state="visible", timeout=30000,
        )
        target = page.locator(
            '.rules-relations a[href="/equipment/tinbot#rule-equipment-tinbot-neurocinetics"]'
        )
        target.wait_for(state="visible")
        target.click()
        page.wait_for_url(f"{ORIGIN}/equipment/tinbot#rule-equipment-tinbot-neurocinetics")
        page.locator("#rule-equipment-tinbot-neurocinetics").wait_for(state="visible")
        assert not errors, (width, errors)
    finally:
        page.close()


@pytest.mark.parametrize("width", (1440, 390, 320))
def test_tinbot_firewall_source_169_usage_normal_browser(
    release_scenario_app: Callable[..., Any], chrome: Any, width: int,
) -> None:
    """V1S-082: the published TinBot family exposes exact source-169 usage."""
    status, _, body = wsgi_response(release_scenario_app, "/api/equipment/tinbot")
    assert status == 200
    source_variants = [
        variant for variant in json.loads(body)["variants"]
        if any(rule["id"] == "equipment:tinbot-firewall"
               for rule in variant.get("rules", []))
    ]
    assert source_variants
    assert {variant["item_id"] for variant in source_variants} == {169}
    assert {extra["name"] for variant in source_variants
            for extra in variant.get("extras", [])} >= {"-3", "-6"}

    page = chrome.new_page(viewport={"width": width, "height": 900})
    route_browser_page(page, release_scenario_app, ORIGIN)
    errors: list[str] = []
    failures: list[str] = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.on("requestfailed", lambda request: failures.append(request.url))
    try:
        response = page.goto(f"{ORIGIN}/equipment", wait_until="domcontentloaded")
        assert response is not None and response.status == 200
        link = page.locator('#catalog-list a[href="/equipment/tinbot"]')
        link.wait_for(state="visible", timeout=30000)
        link.focus()
        assert link.evaluate("node => document.activeElement === node")
        link.press("Enter")
        page.wait_for_url(f"{ORIGIN}/equipment/tinbot", timeout=30000)
        family = page.locator("#rule-equipment-tinbot")
        family.wait_for(state="visible", timeout=30000)
        assert "most advantageous" in family.inner_text()
        variant = page.locator("#rule-equipment-tinbot-firewall")
        variant.wait_for(state="visible", timeout=30000)
        assert "Check the Unit Profile for the listed MOD" in variant.inner_text()
        assert "p. 127" in variant.locator(".rules-source-citations").inner_text()
        assert variant.locator('a[href="/equipment/firewall"]').count() >= 1

        summaries = page.locator(
            "#item-content .usage-section-group:not(.exact-variant-usage)"
            " > details > summary"
        )
        summaries.first.wait_for(state="visible", timeout=30000)
        visible_usage = summaries.all_inner_texts()
        for modifier in ("-3", "-6"):
            assert any(
                "TinBot: Firewall" in row and modifier in row for row in visible_usage
            ), (width, modifier, visible_usage)
        assert page.locator("#rule-equipment-tinbot-neurocinetics").count() == 1
        assert all(
            "TinBot: Neurocinetics" not in row and "TinBot: Albedo" not in row
            for row in visible_usage
        )
        assert page.evaluate(
            "() => document.documentElement.scrollWidth <= innerWidth + 1"
        ), width
        assert not errors and not failures, (width, errors, failures)
    finally:
        page.close()


@pytest.mark.parametrize("width", [1440, 390, 320])
def test_visibility_zone_terms_normal_browser(
    release_scenario_app: Callable[..., Any], chrome: Any, width: int,
) -> None:
    """V1-A08: all five post-inventory term hashes use one responsive Glossary."""
    page = chrome.new_page(viewport={"width": width, "height": 900})
    route_browser_page(page, release_scenario_app, ORIGIN)
    errors: list[str] = []
    api_responses: list[tuple[str, int]] = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.on(
        "response",
        lambda response: api_responses.append((response.url, response.status))
        if "/api/glossary" in response.url else None,
    )
    try:
        cases = (
            ("visibility-zone", "Visibility Zone", "never stack"),
            ("low-visibility-zone", "Low Visibility Zone", "-3 MOD"),
            ("poor-visibility-zone", "Poor Visibility Zone", "-6 MOD"),
            ("zero-visibility-zone", "Zero Visibility Zone", "Line of Fire"),
            ("white-noise-zone", "White Noise Zone", "Multispectral Visor"),
        )
        response = page.goto(
            f"{ORIGIN}/glossary#term-visibility-zone", wait_until="domcontentloaded",
        )
        assert response is not None and response.status == 200
        try:
            page.locator("#term-visibility-zone").wait_for(
                state="visible", timeout=15000,
            )
        except pytest.importorskip("playwright.sync_api").TimeoutError as exc:
            # Keep the original 15 s acceptance gate. On a full-load
            # timeout, distinguish pending API delivery from a rendered
            # error/empty state or an actual browser JS exception.
            try:
                state = page.evaluate(
                    """() => ({
                        readyState: document.readyState,
                        loadingHidden: document.getElementById("glossary-loading")?.hidden,
                        errorHidden: document.getElementById("glossary-error")?.hidden,
                        errorText: document.getElementById("glossary-error-message")?.textContent,
                        listHidden: document.getElementById("glossary-list")?.hidden,
                        listCount: document.querySelectorAll(".glossary-entry").length,
                    })"""
                )
            except Exception as probe_error:
                state = {"probeError": str(probe_error)}
            pytest.fail(
                f"Glossary term not visible at width {width} after 15 s; "
                f"state={state!r}; apiResponses={api_responses!r}; "
                f"pageErrors={errors!r}; timeout={exc}",
                pytrace=False,
            )
        snapshots = page.evaluate(
            """(slugs) => slugs.map((slug) => {
                const anchor = `term-${slug}`;
                window.location.hash = anchor;
                const node = document.getElementById(anchor);
                return {
                    hash: window.location.hash,
                    heading: node?.querySelector("h3")?.textContent?.trim(),
                    text: node?.querySelector(".glossary-description")?.textContent || "",
                    domain: node?.querySelector(".glossary-domain")?.textContent?.trim(),
                    overflow: document.documentElement.scrollWidth > innerWidth + 1,
                };
            })""",
            [slug for slug, _, _ in cases],
        )
        for (slug, name, fragment), snapshot in zip(cases, snapshots, strict=True):
            assert snapshot["hash"] == f"#term-{slug}"
            assert snapshot["heading"] == name
            assert fragment in snapshot["text"]
            assert snapshot["domain"] == "Game term"
            assert not snapshot["overflow"], (width, slug)
        assert not errors, errors
    finally:
        page.close()


@pytest.mark.parametrize("width", (1440, 390, 320))
def test_attribute_dash_and_swc_normal_browser(
    release_scenario_app: Callable[..., Any], chrome: Any, width: int,
) -> None:
    page = chrome.new_page(viewport={"width": width, "height": 900})
    route_browser_page(page, release_scenario_app, ORIGIN)
    errors: list[str] = []
    failures: list[str] = []
    responses: list[tuple[str, int]] = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.on("requestfailed", lambda request: failures.append(request.url))
    page.on("response", lambda response: responses.append((response.url, response.status)))
    status, _, body = wsgi_response(release_scenario_app, "/api/glossary")
    assert status == 200
    api_entries = {item["id"]: item for item in json.loads(body)["items"]}
    try:
        response = page.goto(f"{ORIGIN}/units/1", wait_until="domcontentloaded")
        assert response is not None and response.status == 200
        link = page.locator(
            '.profile-attributes-label a[href="/glossary#rule-profile-help-attributes"]'
        ).first
        link.wait_for(state="visible", timeout=30000)
        link.focus()
        assert link.evaluate("node => document.activeElement === node")
        link.press("Enter")
        page.wait_for_url(re.compile(r"/glossary(?:\?.*)?#rule-profile-help-attributes$"))
        for identity, needle in (
            ("rule:profile-help:attributes", "cannot declare or use a Skill that requires it"),
            ("attribute:swc", "adding a Support Weapon to a Trooper of that Unit"),
        ):
            if identity == "attribute:swc":
                page.locator("#glossary-search").fill("Support Weapons Cost")
            entry = page.locator("#" + identity.replace(":", "-"))
            entry.wait_for(state="visible", timeout=30000)
            visible = " ".join(entry.locator(".glossary-description").inner_text().split())
            tokens = api_entries[identity]["description_tokens"]
            expected = "".join(
                token.get("label", "") if token["type"] == "reference"
                else token.get("text", "") for token in tokens
            )
            assert visible == " ".join(expected.split()), (identity, width)
            assert needle in visible
            assert "[[" not in visible
            if identity == "rule:profile-help:attributes":
                for slug in ("mov", "vita", "str"):
                    assert entry.locator(f'a[href="/glossary#attribute-{slug}"]').count() == 1
            assert not page.evaluate(
                "() => document.documentElement.scrollWidth > innerWidth + 1"
            ), (identity, width)
        assert all(status < 400 for _, status in responses), responses
        assert any("/api/unit-profile-help" in url for url, _ in responses)
        assert any("/api/glossary" in url for url, _ in responses)
        assert not errors, errors
        assert not failures, failures
    finally:
        page.close()


@pytest.mark.parametrize("width", (1440, 390, 320))
@pytest.mark.parametrize("theme", ("light", "dark"))
def test_embedded_sources_in_glossary_and_contextual_help(
    release_scenario_app: Callable[..., Any], chrome: Any, width: int, theme: str,
) -> None:
    page = chrome.new_page(viewport={"width": width, "height": 900})
    route_browser_page(page, release_scenario_app, ORIGIN)
    page.add_init_script(f"sessionStorage.setItem('infinity-db-theme', '{theme}')")
    errors: list[str] = []
    failures: list[str] = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.on("requestfailed", lambda request: failures.append(request.url))
    status, _, body = wsgi_response(release_scenario_app, "/api/glossary")
    assert status == 200
    entries = {item["id"]: item for item in json.loads(body)["items"]}
    identifiers = ("attribute:mov", "term:unit-profile", "rule:profile-help:attributes")
    assert len(entries["term:unit-profile"]["citations"]) == 2
    try:
        response = page.goto(f"{ORIGIN}/units/1", wait_until="domcontentloaded")
        assert response is not None and response.status == 200
        summary = page.locator("#profile-notation-help > summary")
        summary.wait_for(state="visible", timeout=30000)
        summary.focus()
        summary.press("Enter")
        contextual = page.locator("#profile-help-attributes .rules-source-citations")
        contextual.wait_for(state="visible", timeout=30000)
        assert "p. 9" in contextual.inner_text()
        assert "(Attributes)" in contextual.inner_text()
        contextual_link = contextual.locator("a").first
        assert contextual_link.get_attribute("href") == (
            entries["rule:profile-help:attributes"]["citations"][0]["source_url"]
        )

        link = page.locator(
            '.profile-attributes-label a[href="/glossary#rule-profile-help-attributes"]'
        ).first
        link.focus()
        link.press("Enter")
        page.wait_for_url(re.compile(r"/glossary(?:\?.*)?#rule-profile-help-attributes$"))
        page.wait_for_function(
            "() => document.activeElement?.id === 'rule-profile-help-attributes'"
        )
        assert page.locator("html").get_attribute("data-theme") == theme
        for identifier in identifiers:
            entry = page.locator("#" + identifier.replace(":", "-"))
            citations = entry.locator(".rules-source-citations")
            citations.wait_for(state="visible", timeout=30000)
            rendered_links = citations.locator("a")
            expected = entries[identifier]["citations"]
            assert rendered_links.count() == sum(bool(item["source_url"]) for item in expected)
            for index, citation in enumerate(expected):
                source = rendered_links.nth(index)
                assert source.get_attribute("href") == citation["source_url"]
                assert source.get_attribute("target") == "_blank"
                assert source.get_attribute("rel") == "noopener noreferrer"
                text = source.inner_text()
                assert citation["source_title"] in text
                if citation["source_version"].lower() not in citation["source_title"].lower():
                    assert f"v{citation['source_version']}" in text
                if citation["page"]:
                    assert f"p. {citation['page']}" in text
                if citation["section"]:
                    assert citation["section"] in text
                source.focus()
                page.keyboard.press("Shift+Tab")
                page.keyboard.press("Tab")
                assert source.evaluate("node => document.activeElement === node")
            assert not page.evaluate(
                "() => document.documentElement.scrollWidth > innerWidth + 1"
            ), (identifier, width, theme)
        assert not errors, (width, theme, errors)
        assert not failures, (width, theme, failures)
    finally:
        page.close()


def test_embedded_sources_report_unavailable_and_archived_members(
    release_scenario_app: Callable[..., Any], chrome: Any,
) -> None:
    page = chrome.new_page(viewport={"width": 320, "height": 900})
    route_browser_page(page, release_scenario_app, ORIGIN)
    errors: list[str] = []
    page.on("pageerror", lambda error: errors.append(str(error)))

    def partial_sources(route: Any) -> None:
        status, _, body = wsgi_response(release_scenario_app, route.request.url)
        assert status == 200
        payload = json.loads(body)
        for item in payload["items"]:
            if item["id"] in {"attribute:mov", "rule:profile-help:attributes"}:
                item["citations"] = []
            if item["id"] == "term:trooper":
                item["citations"] = [{
                    "source_id": "archived-example",
                    "source_title": "Archived example",
                    "source_version": "1",
                    "source_url": None,
                    "page": None,
                    "member": "Reviewed_Member",
                    "heading": "Reviewed heading",
                    "section": "Specific section",
                }]
        route.fulfill(status=status, content_type="application/json", body=json.dumps(payload))

    page.route("**/api/glossary*", partial_sources)
    page.route("**/api/unit-profile-help*", partial_sources)
    try:
        page.goto(f"{ORIGIN}/units/1", wait_until="domcontentloaded")
        summary = page.locator("#profile-notation-help > summary")
        summary.wait_for(state="visible", timeout=30000)
        summary.click()
        contextual = page.locator("#profile-help-attributes .rules-source-citations")
        contextual.wait_for(state="visible", timeout=30000)
        assert contextual.inner_text() == "Sources: Unavailable."
        assert contextual.locator("a").count() == 0

        page.goto(f"{ORIGIN}/glossary#attribute-mov", wait_until="domcontentloaded")
        for identity in ("attribute-mov", "rule-profile-help-attributes"):
            citations = page.locator(f"#{identity} .rules-source-citations")
            citations.wait_for(state="visible", timeout=30000)
            assert citations.inner_text() == "Sources: Unavailable."
            assert citations.locator("a").count() == 0
        archive = page.locator("#term-trooper .rules-source-citations")
        archive.wait_for(state="visible", timeout=30000)
        assert "Archived example v1" in archive.inner_text()
        assert "Reviewed heading" in archive.inner_text()
        assert "Specific section" in archive.inner_text()
        assert "archived member Reviewed_Member" in archive.inner_text()
        assert "link opens source site" not in archive.inner_text()
        assert archive.locator("a").count() == 0
        assert not page.evaluate(
            "() => document.documentElement.scrollWidth > innerWidth + 1"
        )
        assert not errors, errors
    finally:
        page.close()


@pytest.mark.parametrize("width", (1440, 390, 320))
def test_movement_attribute_glossary_anchor_normal_browser(
    release_scenario_app: Callable[..., Any], chrome: Any, width: int,
) -> None:
    """V1S-082: keyboard navigation reaches the actual MOV definition, not just a link."""
    page = chrome.new_page(viewport={"width": width, "height": 900})
    route_browser_page(page, release_scenario_app, ORIGIN)
    errors: list[str] = []
    failures: list[str] = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.on("requestfailed", lambda request: failures.append(request.url))
    try:
        response = page.goto(
            f"{ORIGIN}/glossary#rule-profile-help-attributes",
            wait_until="domcontentloaded",
        )
        assert response is not None and response.status == 200
        parent = page.locator("#rule-profile-help-attributes")
        parent.wait_for(state="visible", timeout=30000)
        link = parent.locator('a[href="/glossary#attribute-mov"]')
        link.wait_for(state="visible", timeout=30000)
        link.focus()
        assert link.evaluate("node => document.activeElement === node")
        link.press("Enter")
        page.wait_for_url(f"{ORIGIN}/glossary#attribute-mov", timeout=30000)
        movement = page.locator("#attribute-mov")
        movement.wait_for(state="visible", timeout=30000)
        assert movement.locator("h3").inner_text() == "Movement (MOV)"
        summary = " ".join(movement.locator(".glossary-description").inner_text().split())
        assert "first-move and second-move values" in summary
        assert "stationary" in summary
        assert "[[" not in summary
        assert page.evaluate(
            "() => document.documentElement.scrollWidth <= innerWidth + 1"
        ), width
        assert not errors and not failures, (width, errors, failures)
    finally:
        page.close()


@pytest.mark.parametrize("width", (1440, 390, 320))
def test_hackable_profile_help_normal_browser(
    release_scenario_app: Callable[..., Any], chrome: Any, width: int,
) -> None:
    page = chrome.new_page(viewport={"width": width, "height": 900})
    route_browser_page(page, release_scenario_app, ORIGIN)
    errors: list[str] = []
    failures: list[str] = []
    responses: list[tuple[str, int]] = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.on("requestfailed", lambda request: failures.append(request.url))
    page.on("response", lambda response: responses.append((response.url, response.status)))
    try:
        response = page.goto(
            f"{ORIGIN}/glossary?q=Hackable#rule-profile-help-hackable",
            wait_until="domcontentloaded",
        )
        assert response is not None and response.status == 200
        entry = page.locator("#rule-profile-help-hackable")
        entry.wait_for(state="visible", timeout=30000)
        visible = " ".join(entry.locator(".glossary-description").inner_text().split())
        assert all(clause in visible for clause in (
            "HI, REM, TAG, and VH", "unless otherwise stated",
            "Hackers", "regardless of Troop Type", "Allied and enemy",
            "each Program's own target requirements",
        )), (width, visible)
        assert "[[" not in visible
        assert not page.evaluate(
            "() => document.documentElement.scrollWidth > innerWidth + 1"
        ), width
        link = entry.locator('a[href="/skills/hacker"]')
        assert link.count() == 1
        link.focus()
        assert link.evaluate("node => document.activeElement === node")
        link.press("Enter")
        page.wait_for_url(f"{ORIGIN}/skills/hacker", timeout=30000)
        assert any(url.endswith("/api/glossary") and status == 200
                   for url, status in responses), responses
        assert not any(status >= 400 for _, status in responses), responses
        assert not errors, errors
        assert not failures, failures
    finally:
        page.close()


@pytest.mark.parametrize("width", (1440, 390, 320))
def test_trooper_term_normal_browser(
    release_scenario_app: Callable[..., Any], chrome: Any, width: int,
) -> None:
    page = chrome.new_page(viewport={"width": width, "height": 900})
    route_browser_page(page, release_scenario_app, ORIGIN)
    errors: list[str] = []
    api_responses: list[tuple[str, int]] = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.on(
        "response",
        lambda response: api_responses.append((response.url, response.status))
        if "/api/glossary" in response.url else None,
    )
    try:
        response = page.goto(
            f"{ORIGIN}/glossary#term-trooper", wait_until="domcontentloaded",
        )
        assert response is not None and response.status == 200
        page.locator("#term-trooper").wait_for(state="visible", timeout=15000)
        snapshot = page.locator("#term-trooper").evaluate(
            """node => ({
                heading: node.querySelector("h3")?.textContent?.trim(),
                text: node.querySelector(".glossary-description")?.textContent || "",
                domain: node.querySelector(".glossary-domain")?.textContent?.trim(),
                overflow: document.documentElement.scrollWidth > innerWidth + 1,
            })"""
        )
        assert snapshot["heading"] == "Trooper"
        assert snapshot["text"] == (
            "Troopers are game elements represented by Unit Profiles and belonging "
            "to a player's Army List. They have Attributes, contribute Orders to the "
            "Order Pool, can spend Orders to activate themselves, and can declare "
            "and receive Attacks."
        )
        assert snapshot["domain"] == "Game term"
        assert not snapshot["overflow"], width
        assert any(
            url.endswith("/api/glossary") and status == 200
            for url, status in api_responses
        ), api_responses
        assert not errors, errors
    finally:
        page.close()


@pytest.mark.parametrize("width", (1440, 390, 320))
def test_peripheral_term_normal_browser(
    release_scenario_app: Callable[..., Any], chrome: Any, width: int,
) -> None:
    page = chrome.new_page(viewport={"width": width, "height": 900})
    route_browser_page(page, release_scenario_app, ORIGIN)
    errors: list[str] = []
    api_responses: list[tuple[str, int]] = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.on(
        "response",
        lambda response: api_responses.append((response.url, response.status))
        if "/api/glossary" in response.url else None,
    )
    try:
        response = page.goto(
            f"{ORIGIN}/glossary#term-peripheral", wait_until="domcontentloaded",
        )
        assert response is not None and response.status == 200
        entry = page.locator("#term-peripheral")
        entry.wait_for(state="visible", timeout=15000)
        snapshot = entry.evaluate(
            """node => {
                const description = node.querySelector(".glossary-description");
                const skillLink = description?.querySelector("a");
                return {
                    heading: node.querySelector("h3")?.textContent?.trim(),
                    text: description?.innerText || "",
                    domain: node.querySelector(".glossary-domain")?.textContent?.trim(),
                    linkText: skillLink?.textContent?.trim(),
                    linkHref: skillLink?.getAttribute("href"),
                    linkTabIndex: skillLink?.tabIndex,
                    overflow: document.documentElement.scrollWidth > innerWidth + 1,
                };
            }"""
        )
        assert snapshot["heading"] == "Peripheral"
        assert " ".join(snapshot["text"].split()) == (
            "A Peripheral is a special Trooper category. It cannot contribute or spend "
            "Orders on its own and does not take a place in the Army List. Normally, it "
            "activates when its Controller spends an Order and copies the Controller's "
            "actions; its type-specific rules may differ. Its own Troop Profile lists "
            "its Cost, which is also added to the Controller's Cost. The Special Skill "
            "explains the Controller relationship and each type."
        )
        assert snapshot["domain"] == "Game term"
        assert snapshot["linkText"] == "Peripheral"
        assert snapshot["linkHref"] == "/skills/peripheral"
        assert snapshot["linkTabIndex"] >= 0
        skill_link = entry.locator(".glossary-description a")
        assert skill_link.is_visible()
        skill_link.focus()
        assert skill_link.evaluate("node => node === document.activeElement")
        assert not snapshot["overflow"], width
        assert any(
            url.endswith("/api/glossary") and status == 200
            for url, status in api_responses
        ), api_responses
        assert not errors, errors
    finally:
        page.close()


@pytest.mark.parametrize("width", (1440, 390, 320))
def test_unit_profile_term_normal_browser(
    release_scenario_app: Callable[..., Any], chrome: Any, width: int,
) -> None:
    page = chrome.new_page(viewport={"width": width, "height": 900})
    route_browser_page(page, release_scenario_app, ORIGIN)
    errors: list[str] = []
    api_responses: list[tuple[str, int]] = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.on(
        "response",
        lambda response: api_responses.append((response.url, response.status))
        if "/api/glossary" in response.url else None,
    )
    try:
        response = page.goto(
            f"{ORIGIN}/glossary?q=Armor#term-unit-profile",
            wait_until="domcontentloaded",
        )
        assert response is not None and response.status == 200
        entry = page.locator("#term-unit-profile")
        entry.wait_for(state="visible", timeout=15000)
        snapshot = entry.evaluate(
            """node => ({
                heading: node.querySelector("h3")?.textContent?.trim(),
                text: node.querySelector(".glossary-description")?.innerText || "",
                domain: node.querySelector(".glossary-domain")?.textContent?.trim(),
                query: document.querySelector("#glossary-search")?.value,
                overflow: document.documentElement.scrollWidth > innerWidth + 1,
            })"""
        )
        assert snapshot["heading"] == "Unit Profile"
        assert " ".join(snapshot["text"].split()) == (
            "A Unit Profile represents the Troopers that form a Unit. It gives each "
            "Trooper's numerical Attribute values and lists their Characteristics, "
            "Special Skills, Equipment, and Armor. It also shows the Unit's Trooper "
            "options, which can differ in Skills, Equipment, and Weapons."
        )
        assert snapshot["domain"] == "Game term"
        assert snapshot["query"] == "Armor"
        assert not snapshot["overflow"], width
        assert any(
            url.endswith("/api/glossary") and status == 200
            for url, status in api_responses
        ), api_responses
        assert not errors, errors
    finally:
        page.close()


@pytest.mark.parametrize("width", (1440, 390, 320))
@pytest.mark.parametrize(
    ("slug", "name", "required", "deployable_link"),
    (
        ("deployable-equipment", "Deployable Equipment", (
            "Attributes belonging", "receive Attacks",
        ), True),
        ("deployable-weapon", "Deployable Weapon", (
            "may belong", "perform and receive Attacks",
        ), True),
        ("target", "Target", (
            "capable of being chosen", "Skills or Equipment",
        ), False),
        ("hostile", "Hostile", (
            "own Attributes", "Enemy by all players",
        ), False),
        ("neutral", "Neutral", (
            "has Attributes", "no player's Army List",
        ), False),
    ),
)
def test_v1s082_p173_glossary_normal_browser(
    release_scenario_app: Callable[..., Any], chrome: Any, width: int,
    slug: str, name: str, required: tuple[str, str], deployable_link: bool,
) -> None:
    page = chrome.new_page(viewport={"width": width, "height": 900})
    route_browser_page(page, release_scenario_app, ORIGIN)
    errors: list[str] = []
    api_responses: list[tuple[str, int]] = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.on(
        "response",
        lambda response: api_responses.append((response.url, response.status))
        if "/api/glossary" in response.url else None,
    )
    try:
        response = page.goto(
            f"{ORIGIN}/glossary?q={name.replace(' ', '%20')}#term-{slug}",
            wait_until="domcontentloaded",
        )
        assert response is not None and response.status == 200
        entry = page.locator(f"#term-{slug}")
        entry.wait_for(state="visible", timeout=15000)
        snapshot = entry.evaluate(
            """node => ({
                heading: node.querySelector("h3")?.textContent?.trim(),
                text: node.querySelector(".glossary-description")?.innerText || "",
                domain: node.querySelector(".glossary-domain")?.textContent?.trim(),
                links: Array.from(node.querySelectorAll(".glossary-description a"))
                    .map(a => [a.textContent?.trim(), a.getAttribute("href")]),
                query: document.querySelector("#glossary-search")?.value,
                overflow: document.documentElement.scrollWidth > innerWidth + 1,
            })"""
        )
        assert snapshot["heading"] == name
        assert snapshot["domain"] == "Game term"
        assert snapshot["query"] == name
        assert all(fragment in snapshot["text"] for fragment in required)
        if deployable_link:
            assert ["Deployable", "/traits/deployable"] in snapshot["links"]
            assert any(
                link.get_attribute("href") == "/traits/deployable"
                for link in entry.locator(".glossary-description a").all()
            )
        if slug == "deployable-weapon":
            assert "must belong" not in snapshot["text"]
        if slug == "neutral":
            assert "treated as an Enemy" not in snapshot["text"]
        assert not snapshot["overflow"], width
        assert any(
            url.endswith("/api/glossary") and status == 200
            for url, status in api_responses
        ), api_responses
        assert not errors, errors
    finally:
        page.close()


@pytest.mark.parametrize("width", (1440, 390, 320))
@pytest.mark.parametrize(
    ("slug", "required"),
    (
        ("airborne-deployment", ("every Skill carrying this Label",)),
        ("assignable-transmutation", ("already represented", "at most one",
            "base contact", "State Token", "English rules", "Spanish rules",
            "additional timing condition")),
        ("attack", ("cannot be declared against Allies or Neutral", "Models or Markers")),
        ("cc-special-skill", ("Silhouette contact", "combine", "Active and Reactive",
                              "unless")),
        ("comms-attack", ("Reset", "Dodge", "Partial Cover has no effect")),
        ("hackable", ("Characteristic or Label", "either Allies or Enemies", "Each Program")),
        ("hostile", ("own Attributes", "Every player", "declare and receive")),
        ("non-reloadable", ("Disposable", "with this Label", "cannot be canceled",
                             "cannot be recovered")),
        ("no-roll", ("without a Roll", "fixed", "brackets")),
        ("null", ("Trooper", "neither an Order nor Victory Points", "Dead", "Disconnected",
                  "Possessed", "Sepsitorized", "Unconscious")),
        ("private-information", ("possesses a Special Skill or Equipment", "is used",
                                 "game ends")),
        ("superior-deployment", ("outside the Deployment Zone", "every Skill carrying")),
    ),
)
def test_v1s082_labels_normal_browser(
    release_scenario_app: Callable[..., Any], chrome: Any, width: int,
    slug: str, required: tuple[str, ...],
) -> None:
    """The corrected Label definition must be reachable in normal player mode."""
    page = chrome.new_page(viewport={"width": width, "height": 900})
    route_browser_page(page, release_scenario_app, ORIGIN)
    errors: list[str] = []
    failures: list[str] = []
    responses: list[tuple[str, int]] = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.on("requestfailed", lambda request: failures.append(request.url))
    page.on("response", lambda response: responses.append((response.url, response.status)))
    try:
        response = page.goto(f"{ORIGIN}/labels", wait_until="domcontentloaded")
        assert response is not None and response.status == 200
        link = page.locator(f'#catalog-list a[href="/labels/{slug}"]')
        link.wait_for(state="visible", timeout=30000)
        link.focus()
        assert link.evaluate("node => document.activeElement === node")
        link.press("Enter")
        page.wait_for_url(f"{ORIGIN}/labels/{slug}", timeout=30000)
        copy = page.locator("#item-content .detail-copy").first
        copy.wait_for(state="visible", timeout=30000)
        visible = copy.inner_text()
        assert all(phrase in visible for phrase in required), (slug, width, visible)
        assert "[[" not in visible
        status, _, body = wsgi_response(release_scenario_app, f"/api/labels/{slug}")
        assert status == 200
        item = json.loads(body)
        assert page.locator("#item-name").evaluate(
            "node => node.firstChild.textContent"
        ) == item["name"]
        expected = "".join(
            token["label"] if token["type"] == "reference" else token["text"]
            for token in item["description_tokens"]
        )
        for token in item["description_tokens"]:
            if token["type"] == "reference":
                assert token["label"] in visible
        assert " ".join(visible.split()) == " ".join(expected.split())
        assert any(
            url.endswith(f"/api/labels/{slug}") and status == 200
            for url, status in responses
        ), responses
        assert not any(status >= 400 for _, status in responses), responses
        assert not page.evaluate(
            "() => document.documentElement.scrollWidth > innerWidth + 1"
        ), (slug, width)
        assert not errors, errors
        assert not failures, failures
    finally:
        page.close()


@pytest.mark.parametrize("width", (1440, 390, 320))
@pytest.mark.parametrize("theme", ("light", "dark"))
@pytest.mark.parametrize("slug", ("hackable", "faqs"))
def test_label_vocabulary_sources_in_normal_browser(
    release_scenario_app: Callable[..., Any], chrome: Any, width: int,
    theme: str, slug: str,
) -> None:
    page = chrome.new_page(viewport={"width": width, "height": 900})
    route_browser_page(page, release_scenario_app, ORIGIN)
    page.add_init_script(f"sessionStorage.setItem('infinity-db-theme', '{theme}')")
    errors: list[str] = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    try:
        page.goto(f"{ORIGIN}/labels", wait_until="domcontentloaded")
        link = page.locator(f'#catalog-list a[href="/labels/{slug}"]')
        link.wait_for(state="visible", timeout=30000)
        link.focus()
        assert link.evaluate("node => document.activeElement === node")
        link.press("Enter")
        page.wait_for_url(f"{ORIGIN}/labels/{slug}", timeout=30000)
        citations = page.locator("#item-content .rules-source-citations")
        citations.wait_for(state="visible", timeout=30000)
        assert page.locator("html").get_attribute("data-theme") == theme
        text = citations.inner_text()
        assert "Label vocabulary sources:" in text
        assert "Infinity Wiki snapshot (English) v20261116-075926, Labels" in text
        assert "archived member Labels.html; link opens source site" in text
        assert "N5 Core Rules v5.3, p. 174" in text
        assert page.get_by_text(
            "These sources describe the Label vocabulary as a whole; "
            "a source may not cover this specific Label.",
            exact=True,
        ).is_visible()
        wiki = citations.locator('a[href="https://infinitythewiki.com/"]')
        pdf = citations.locator(
            'a[href="https://experience.corvusbelli.com/en/infinity/resources"]'
        )
        assert wiki.count() == pdf.count() == 1
        for source in (wiki, pdf):
            assert source.get_attribute("target") == "_blank"
            assert source.get_attribute("rel") == "noopener noreferrer"
            source.focus()
            assert source.evaluate("node => document.activeElement === node")
        assert not page.evaluate(
            "() => document.documentElement.scrollWidth > innerWidth + 1"
        ), (slug, width, theme)
        assert not errors, (slug, width, theme, errors)
    finally:
        page.close()


def test_label_vocabulary_sources_unavailable_in_normal_browser(
    release_scenario_app: Callable[..., Any], chrome: Any,
) -> None:
    page = chrome.new_page(viewport={"width": 320, "height": 900})
    route_browser_page(page, release_scenario_app, ORIGIN)
    errors: list[str] = []
    page.on("pageerror", lambda error: errors.append(str(error)))

    def omit_sources(route: Any) -> None:
        status, _, body = wsgi_response(release_scenario_app, route.request.url)
        assert status == 200
        payload = json.loads(body)
        payload["vocabulary_sources"] = []
        route.fulfill(status=status, content_type="application/json", body=json.dumps(payload))

    page.route("**/api/labels/hackable*", omit_sources)
    try:
        page.goto(f"{ORIGIN}/labels/hackable", wait_until="domcontentloaded")
        citations = page.locator("#item-content .rules-source-citations")
        citations.wait_for(state="visible", timeout=30000)
        assert citations.inner_text() == "Label vocabulary sources: Unavailable."
        assert citations.locator("a").count() == 0
        assert page.locator("#item-content .detail-copy").first.is_visible()
        assert not page.evaluate(
            "() => document.documentElement.scrollWidth > innerWidth + 1"
        )
        assert not errors, errors
    finally:
        page.close()


@pytest.mark.parametrize("width", (1440, 390, 320))
@pytest.mark.parametrize("slug,clauses", (
    ("deployable", ("chosen as a target", "without requiring another Wound")),
    ("disposable-x", ("number of available uses", "When all uses are spent",
                       "several Disposable", "exhausted item", "+1 SD")),
    ("non-reloadable", ("Disposable", "cannot cancel", "expended uses cannot be regained")),
    ("silent-x", ("making an Attack", "outside LoF", "Face to Face", "stacks")),
    ("target-attribute", ("lacking that Attribute", "no Saving Roll", "no effect")),
))
def test_v1s082_traits_normal_browser(
    release_scenario_app: Callable[..., Any], chrome: Any, width: int,
    slug: str, clauses: tuple[str, ...],
) -> None:
    page = chrome.new_page(viewport={"width": width, "height": 900})
    route_browser_page(page, release_scenario_app, ORIGIN)
    errors: list[str] = []
    failures: list[str] = []
    responses: list[tuple[str, int]] = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.on("requestfailed", lambda request: failures.append(request.url))
    page.on("response", lambda response: responses.append((response.url, response.status)))
    try:
        response = page.goto(f"{ORIGIN}/traits", wait_until="domcontentloaded")
        assert response is not None and response.status == 200
        link = page.locator(f'#catalog-list a[href="/traits/{slug}"]')
        link.wait_for(state="visible", timeout=30000)
        link.focus()
        assert link.evaluate("node => document.activeElement === node")
        link.press("Enter")
        page.wait_for_url(f"{ORIGIN}/traits/{slug}", timeout=30000)
        card = page.locator(f"#rule-trait-{slug}")
        card.wait_for(state="visible", timeout=30000)
        visible = card.inner_text()
        assert all(clause in visible for clause in clauses), (slug, width, visible)
        assert "[[" not in visible
        status, _, body = wsgi_response(release_scenario_app, f"/api/traits/{slug}")
        assert status == 200
        item = json.loads(body)
        rule = next(r for r in item["rules"] if r["id"] == f"trait:{slug}")
        assert page.locator("#item-name").evaluate(
            "node => node.firstChild.textContent"
        ) == item["name"]
        for token in rule["summary_tokens"]:
            if token["type"] == "reference":
                assert token["label"] in visible
        citations = card.locator(".rules-source-citations").inner_text()
        assert "p. 175" in citations and "p. 182" in citations
        if slug == "silent-x":
            assert "Unresolved timing question" in visible
            assert "Needs verification" in visible
            assert "Spanish N5.3 p. 182" in visible
        assert any(url.endswith(f"/api/traits/{slug}") and status == 200
                   for url, status in responses), responses
        assert not any(status >= 400 for _, status in responses), responses
        assert not page.evaluate(
            "() => document.documentElement.scrollWidth > innerWidth + 1"
        ), (slug, width)
        assert not errors, errors
        assert not failures, failures
    finally:
        page.close()


@pytest.mark.parametrize("width", (1440, 390, 320))
@pytest.mark.parametrize(
    ("route", "record_id", "page_numbers", "clauses", "related"),
    (
        (
            "/skills/guard", "skill-guard", (86, 95),
            (
                "Aerial target", "not Unconscious",
                "Silhouette contact", "does not independently grant an ARO",
            ),
            "/skills/aerial",
        ),
        (
            "/rules/hacking-area", "rule-hacking-area", (55, 57),
            (
                "outside both LoF and ZoC cannot react",
                "gains its own Reset",
                "only if the Marker reveals itself",
                "unrevealed Marker",
            ),
            "/skills/reset",
        ),
        (
            "/rules/peripheral-type-cyberplug",
            "rule-peripheral-type-cyberplug", (107, 108),
            (
                "Controller performs Idle", "Autonomous",
                "both Cyberplugs become Autonomous",
                "Neither Profile grants an ARO without ordinary reaction eligibility",
            ),
            "/skills/cyberplug",
        ),
        (
            "/skills/stealth", "skill-stealth", (112,),
            (
                "Mixed-activation example",
                "other activated Trooper",
                "becomes Idle",
                "different active Trooper is not by itself an exception to Stealth",
                "Marker form",
            ),
            "/skills/cautious-movement",
        ),
    ),
)
def test_remaining_conditional_crosswalk_cases_normal_browser(
    release_scenario_app: Callable[..., Any], chrome: Any, width: int,
    route: str, record_id: str, page_numbers: tuple[int, ...],
    clauses: tuple[str, ...], related: str,
) -> None:
    """V1-A08: conditional ARO explanations remain scoped in player routes."""
    page = chrome.new_page(viewport={"width": width, "height": 900})
    route_browser_page(page, release_scenario_app, ORIGIN)
    errors: list[str] = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    try:
        catalog = route.split("/")[1]
        response = page.goto(f"{ORIGIN}/{catalog}", wait_until="domcontentloaded")
        assert response is not None and response.status == 200
        entry = page.locator(f'#catalog-list a[href="{route}"]')
        entry.wait_for(state="visible", timeout=15000)
        entry.click()
        page.wait_for_url(f"{ORIGIN}{route}", timeout=15000)
        card = page.locator(f"#rule-{record_id}")
        card.wait_for(state="visible", timeout=15000)
        visible = card.inner_text()
        for fragment in clauses:
            assert fragment in visible, (route, width, fragment)
        sources = (
            page.locator(f'[data-rule-source-for="rule-{record_id}"]')
            if catalog == "skills" else card
        )
        citations = sources.locator(".rules-source-citations").inner_text()
        for number in page_numbers:
            assert f"p. {number}" in citations, (route, width, number)
        assert page.evaluate(
            "() => document.documentElement.scrollWidth <= innerWidth + 1"
        ), (route, width)
        link = card.locator(f'a[href="{related}"]').first
        link.wait_for(state="visible", timeout=10000)
        link.focus()
        link.press("Enter")
        page.wait_for_url(f"{ORIGIN}{related}", timeout=15000)
        assert not errors, (route, width, errors)
    finally:
        page.close()


@pytest.mark.parametrize("width", [1440, 390, 320])
@pytest.mark.parametrize(
    ("slug", "page_number", "clauses", "related"),
    (
        (
            "discover", 77,
            (
                "same Marker again until the next Player Turn",
                "different Marker",
                "re-enters",
                "If the Camouflaged target declares an ARO",
                "Discover Roll is not needed",
            ),
            "/skills/bs-attack",
        ),
        (
            "place-deployable", 82,
            (
                "In the Reactive Turn",
                "LoF to the Active Trooper",
                "Perimeter",
                "does not remove this reactive LoF requirement",
                "only the placing Trooper",
                "subsequent Orders",
            ),
            "/traits/perimeter",
        ),
        (
            "reload", 83,
            (
                "both be in non-Null States",
                "Only one Allied Trooper",
                "does not bypass ordinary",
                "automatic recovery",
                "Non-Reloadable",
            ),
            "/equipment/baggage",
        ),
        (
            "alert", 77,
            (
                "has not activated in the same Order",
                "not a declared ARO",
                "Conclusion Step",
                "after Saving Rolls",
                "does not grant a new ARO",
            ),
            "/rules/order-expenditure-sequence",
        ),
    ),
)
def test_selected_conditional_skills_normal_browser(
    release_scenario_app: Callable[..., Any], chrome: Any, width: int,
    slug: str, page_number: int, clauses: tuple[str, ...], related: str,
) -> None:
    """V1-A08: selected source-backed reaction restrictions reach normal players."""
    page = chrome.new_page(viewport={"width": width, "height": 900})
    route_browser_page(page, release_scenario_app, ORIGIN)
    errors: list[str] = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    try:
        response = page.goto(f"{ORIGIN}/skills", wait_until="domcontentloaded")
        assert response is not None and response.status == 200
        entry = page.locator(f'#catalog-list a[href="/skills/{slug}"]')
        entry.wait_for(state="visible", timeout=30000)
        entry.click()
        page.wait_for_url(f"{ORIGIN}/skills/{slug}", timeout=30000)
        card = page.locator(f"#rule-skill-{slug}")
        card.wait_for(state="visible", timeout=30000)
        visible = card.inner_text()
        for fragment in clauses:
            assert fragment in visible, (slug, width, fragment)
        assert f"p. {page_number}" in page.locator(
            f'[data-rule-source-for="rule-skill-{slug}"] .rules-source-citations'
        ).inner_text()
        assert page.evaluate(
            "() => document.documentElement.scrollWidth <= innerWidth + 1"
        ), (slug, width)
        link = card.locator(f'a[href="{related}"]').first
        link.wait_for(state="visible", timeout=10000)
        link.focus()
        link.press("Enter")
        page.wait_for_url(f"{ORIGIN}{related}", timeout=30000)
        assert not errors, (slug, width, errors)
    finally:
        page.close()


@pytest.mark.parametrize("width", [1440, 390, 320])
@pytest.mark.parametrize(
    ("path", "card_id", "expected"),
    [
        (
            "/rules/order-expenditure-sequence",
            "#rule-rule-order-expenditure-sequence",
            ("all Basic Short Skills", "Resolution instead", "Disposable"),
        ),
        (
            "/skills/look-out",
            "#rule-skill-look-out",
            ("Dodge", "PH-3", "outside their LoF"),
        ),
    ],
)
def test_conditional_reaction_source_slices_visible_in_normal_browser(
    release_scenario_app: Callable[..., Any], chrome: Any, width: int,
    path: str, card_id: str, expected: tuple[str, ...],
) -> None:
    """V1-A08: two selected timing/exception explanations, not global ARO approval."""
    page = chrome.new_page(viewport={"width": width, "height": 900})
    route_browser_page(page, release_scenario_app, ORIGIN)
    errors: list[str] = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    try:
        response = page.goto(f"{ORIGIN}{path}", wait_until="domcontentloaded")
        assert response is not None and response.status == 200
        card = page.locator(card_id)
        card.wait_for(state="visible", timeout=10000)
        visible = card.inner_text()
        for fragment in expected:
            assert fragment in visible, (path, fragment)
        sources = (
            page.locator(f'[data-rule-source-for="{card_id[1:]}"]')
            if path.startswith("/skills/") else card
        )
        assert sources.locator(".rules-source-citations").count() == 1
        assert page.evaluate(
            "() => document.documentElement.scrollWidth <= innerWidth + 1"
        ), width
        assert not errors, errors
    finally:
        page.close()


@pytest.mark.parametrize("width", [1440, 390, 320])
@pytest.mark.parametrize(
    ("slug", "name", "attribute", "value"),
    [
        ("bs-attack", "BS Attack", "BS", 11),
        ("bs-attack", "BS Attack", "BS", 12),
        ("cc-attack", "CC Attack", "CC", 21),
    ],
    ids=["bs11", "bs12", "cc21"],
)
def test_numeric_replacement_skill_variants_normal_browser(
    release_scenario_app: Callable[..., Any], chrome: Any, width: int,
    slug: str, name: str, attribute: str, value: int,
) -> None:
    """V1-A08: Skill-scoped source replacements remain visible on parent pages."""
    page = chrome.new_page(viewport={"width": width, "height": 900})
    route_browser_page(page, release_scenario_app, ORIGIN)
    errors: list[str] = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    try:
        response = page.goto(f"{ORIGIN}/skills/{slug}", wait_until="domcontentloaded")
        assert response is not None and response.status == 200
        page.locator("#skill-content").wait_for(state="visible", timeout=8000)
        assert page.locator("#skill-name").inner_text().strip().startswith(name)
        assert f"{attribute} = {value}" in page.locator("#skill-content").inner_text()
        parent_rule = page.locator(f"#rule-skill-{slug}")
        parent_rule.wait_for(state="visible", timeout=8000)
        assert attribute in parent_rule.inner_text()
        assert page.locator("details.army-profile").count() >= 1
        assert page.evaluate(
            "() => document.documentElement.scrollWidth <= innerWidth + 1"
        ), width
        assert not errors, errors
    finally:
        page.close()


@pytest.mark.parametrize("width", [1440, 390, 320])
def test_game_modes_source_table_normal_reference_navigation(
    release_scenario_app: Callable[..., Any], chrome: Any, width: int,
) -> None:
    """V1-A04: published source rows and advisory boundary in normal browser."""
    page = chrome.new_page(viewport={"width": width, "height": 900})
    route_browser_page(page, release_scenario_app, ORIGIN)
    errors: list[str] = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    try:
        page.goto(f"{ORIGIN}/rules", wait_until="domcontentloaded")
        link = page.locator('#catalog-list a[href="/rules/game-modes"]')
        link.wait_for(state="visible", timeout=30000)
        link.click()
        page.wait_for_url(f"{ORIGIN}/rules/game-modes", timeout=30000)
        rule = page.locator("#rule-rule-game-modes")
        rule.wait_for(state="visible", timeout=30000)
        table = rule.locator(
            "table[aria-label='Recommended Game Modes and source Retreat thresholds']"
        )
        table.wait_for(state="visible", timeout=30000)
        assert table.locator("thead th").count() == 7
        assert table.locator("tbody tr").count() == 6
        first = table.locator("tbody tr").first.locator("th,td")
        last = table.locator("tbody tr").last.locator("th,td")
        assert [cell.inner_text() for cell in first.all()] == [
            "Beginner Games", "150", "3", "24 × 32", "8 × 24", "40", "38",
        ]
        assert [cell.inner_text() for cell in last.all()] == [
            "Large-Scale Games", "400", "8", "48 × 48", "12 × 48", "120", "100",
        ]
        assert "not mandatory scenario rules" in rule.inner_text().lower()
        assert page.evaluate(
            "() => document.documentElement.scrollWidth <= innerWidth + 1"
        )
        scroll = rule.locator(".table-viewport")
        assert scroll.evaluate("(el) => el.scrollWidth >= el.clientWidth")
        target = rule.locator('a[href="/rules/army-retreat"]').first
        target.wait_for(state="visible")
        target.focus()
        target.press("Enter")
        page.wait_for_url(f"{ORIGIN}/rules/army-retreat")
        assert not errors, errors
    finally:
        page.close()


@pytest.mark.parametrize("width", [1440, 390, 320])
@pytest.mark.parametrize(
    ("slug", "target", "expected"),
    [
        ("army-retreat", "/states/retreat", ("25%", "Lieutenant", "survivors")),
        ("standard-game", "/rules/army-retreat", ("Game Round", "Victory Points", "Retreat")),
    ],
)
def test_army_retreat_standard_game_normal_reference_navigation(
    release_scenario_app: Callable[..., Any], chrome: Any, width: int,
    slug: str, target: str, expected: tuple[str, ...],
) -> None:
    """V1-A03: source-backed rules remain usable on player-facing browsers."""
    page = chrome.new_page(viewport={"width": width, "height": 900})
    route_browser_page(page, release_scenario_app, ORIGIN)
    errors: list[str] = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    try:
        page.goto(f"{ORIGIN}/rules", wait_until="domcontentloaded")
        link = page.locator(f'#catalog-list a[href="/rules/{slug}"]')
        link.wait_for(state="visible", timeout=30000)
        link.click()
        page.wait_for_url(f"{ORIGIN}/rules/{slug}", timeout=30000)
        card = page.locator(f"#rule-rule-{slug}")
        card.wait_for(state="visible", timeout=30000)
        visible = card.inner_text()
        for fragment in expected:
            assert fragment in visible
        assert page.evaluate(
            "() => document.documentElement.scrollWidth <= innerWidth + 1"
        )
        reference = card.locator(f'a[href="{target}"]').first
        reference.wait_for(state="visible")
        reference.focus()
        reference.press("Enter")
        page.wait_for_url(f"{ORIGIN}{target}")
        assert not errors, errors
    finally:
        page.close()


@pytest.mark.parametrize("width", (1440, 390, 320))
def test_isolated_lieutenant_loss_timing_normal_browser(
    release_scenario_app: Callable[..., Any], chrome: Any, width: int,
) -> None:
    """V1S-082: Isolated Lieutenant timing is readable and linked in the normal Rule card."""
    page = chrome.new_page(viewport={"width": width, "height": 900})
    route_browser_page(page, release_scenario_app, ORIGIN)
    errors: list[str] = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    try:
        response = page.goto(f"{ORIGIN}/rules", wait_until="domcontentloaded")
        assert response is not None and response.status == 200
        entry = page.locator(
            '#catalog-list a[href="/rules/loss-of-lieutenant"]'
        )
        entry.wait_for(state="visible", timeout=30000)
        entry.click()
        page.wait_for_url(f"{ORIGIN}/rules/loss-of-lieutenant", timeout=30000)

        card = page.locator("#rule-rule-loss-of-lieutenant")
        card.wait_for(state="visible", timeout=30000)
        visible = card.inner_text()
        assert "at the beginning of the Lieutenant's next Active Turn" in visible
        assert "unless Isolated has been canceled before then" in visible
        assert (
            "Canceling Isolated after it has triggered this army-level situation does not "
            "itself cancel that situation." in visible
        )
        citations = card.locator(".rules-source-citations").inner_text()
        assert "p. 168" in citations and "p. 161" in citations
        assert page.evaluate(
            "() => document.documentElement.scrollWidth <= innerWidth + 1"
        ), width

        isolated = card.locator('a[href="/states/isolated"]').first
        isolated.wait_for(state="visible", timeout=10000)
        isolated.focus()
        isolated.press("Enter")
        page.wait_for_url(f"{ORIGIN}/states/isolated", timeout=30000)
        page.locator("#rule-state-isolated").wait_for(
            state="visible", timeout=30000,
        )
        assert not errors, (width, errors)
    finally:
        page.close()


@pytest.mark.parametrize("width", [1440, 390, 320])
def test_combat_group_normal_reference_navigation(
    release_scenario_app: Callable[..., Any], chrome: Any, width: int,
) -> None:
    """V1-A02: Combat Group is readable and navigable in the shipped rules pair."""
    page = chrome.new_page(viewport={"width": width, "height": 900})
    route_browser_page(page, release_scenario_app, ORIGIN)
    errors: list[str] = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    try:
        page.goto(f"{ORIGIN}/rules", wait_until="domcontentloaded")
        link = page.locator('#catalog-list a[href="/rules/combat-group"]')
        link.wait_for(state="visible", timeout=30000)
        link.click()
        page.wait_for_url(f"{ORIGIN}/rules/combat-group", timeout=30000)
        rule = page.locator("#rule-rule-combat-group")
        rule.wait_for(state="visible", timeout=30000)
        visible = rule.inner_text()
        assert "10 Troopers" in visible
        assert "15-Trooper" in visible
        assert "Open Information" in visible
        assert "Peripherals" in visible
        assert page.evaluate(
            "() => document.documentElement.scrollWidth <= innerWidth + 1"
        )
        order = rule.locator('a[href="/rules/regular-order"]').first
        order.wait_for(state="visible")
        order.focus()
        order.press("Enter")
        page.wait_for_url(f"{ORIGIN}/rules/regular-order")
        return_link = page.locator('a[href="/rules/combat-group"]').first
        return_link.wait_for(state="visible")
        assert not errors, errors
    finally:
        page.close()


@pytest.mark.parametrize("width", [1440, 390])
def test_initiative_roll_normal_reference_navigation(
    release_scenario_app: Callable[..., Any], chrome: Any, width: int,
) -> None:
    """V1-A01: source-backed Initiative is usable through ordinary player navigation."""
    page = chrome.new_page(viewport={"width": width, "height": 900})
    route_browser_page(page, release_scenario_app, ORIGIN)
    errors: list[str] = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    try:
        page.goto(f"{ORIGIN}/rules", wait_until="domcontentloaded")
        link = page.locator('#catalog-list a[href="/rules/initiative-roll"]')
        link.wait_for(state="visible", timeout=30000)
        link.click()
        page.wait_for_url(f"{ORIGIN}/rules/initiative-roll", timeout=30000)
        rule = page.locator("#rule-rule-initiative-roll")
        rule.wait_for(state="visible", timeout=30000)
        visible = rule.inner_text()
        assert "Keeping Initiative" in visible
        assert "Keeping Deployment" in visible
        assert "Open Information" in visible
        assert "Lieutenant" in visible
        assert page.evaluate(
            "() => document.documentElement.scrollWidth <= innerWidth + 1"
        )
        deployment = rule.locator('a[href="/rules/deployment-phase"]').first
        deployment.wait_for(state="visible")
        deployment.focus()
        deployment.press("Enter")
        page.wait_for_url(f"{ORIGIN}/rules/deployment-phase")
        return_link = page.locator('a[href="/rules/initiative-roll"]').first
        return_link.wait_for(state="visible")
        assert not errors, errors
    finally:
        page.close()


@pytest.mark.parametrize("slug", ("annihilation", "domination", "supplies", "firefight"))
@pytest.mark.parametrize("width", (1440, 390, 320))
@pytest.mark.parametrize("theme", ("light", "dark"))
def test_final_frozen_scenario_browser_navigation_theme_and_size(
    release_scenario_app: Callable[..., Any], chrome: Any,
    slug: str, width: int, theme: str,
) -> None:
    """Final Army/rules pair: keyboard/touch, two themes, resize and history."""
    page = chrome.new_page(
        viewport={"width": width, "height": 844},
        has_touch=width <= 390,
    )
    route_browser_page(page, release_scenario_app, ORIGIN)
    page.add_init_script(
        f"sessionStorage.setItem('infinity-db-theme', '{theme}');"
        "sessionStorage.setItem('infinity-db-developer-mode', 'false');"
    )
    errors: list[str] = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    try:
        page.goto(f"{ORIGIN}/scenarios", wait_until="domcontentloaded")
        link = page.locator(f'#scenario-grid a[href="/scenarios/{slug}"]')
        link.wait_for(state="visible", timeout=30000)
        if width <= 390:
            link.tap()
        else:
            link.focus()
            assert link.evaluate("(node) => document.activeElement === node")
            link.press("Enter")
        page.wait_for_url(f"{ORIGIN}/scenarios/{slug}*", timeout=30000)
        page.wait_for_function(
            """() => document.querySelector('#scenario-content')?.hidden === false
               && document.querySelector('.scenario-setup-card .scenario-facts dd')
                 ?.textContent?.trim() === '300'
               && document.querySelector('img.scenario-map') !== null""",
            timeout=30000,
        )
        assert page.evaluate("document.documentElement.dataset.theme") == theme
        select = page.locator("#scenario-army-points")
        select.focus()
        assert select.evaluate("(node) => document.activeElement === node")
        select.select_option("350")
        page.wait_for_function(
            """() => document.querySelector('#scenario-content')?.hidden === false
               && document.querySelector('.scenario-setup-card .scenario-facts dd')
                 ?.textContent?.trim() === '350'
               && document.querySelector('img.scenario-map') !== null""",
            timeout=30000,
        )
        assert _rendered_scenario_image(page).attrib["viewBox"] == "0 0 48 48"
        assert page.locator(".scenario-citations a").count() >= 1
        assert page.evaluate(
            "() => document.documentElement.scrollWidth <= innerWidth + 1"
        ), (slug, width, theme)
        page.go_back(wait_until="domcontentloaded")
        page.locator("#scenario-grid").wait_for(state="visible", timeout=30000)
        assert page.locator(".scenario-card").count() == 4
        page.go_forward(wait_until="domcontentloaded")
        page.wait_for_function(
            """() => document.querySelector('#scenario-content')?.hidden === false
               && document.querySelector('.scenario-setup-card .scenario-facts dd')
                 ?.textContent?.trim() === '350'""",
            timeout=30000,
        )
        assert select.input_value() == "350"
        assert page.evaluate("document.documentElement.dataset.theme") == theme
        assert not errors, (slug, width, theme, errors)
    finally:
        page.close()


@pytest.mark.parametrize(("mode", "width"), (
    ("empty", 1440), ("empty", 320), ("error", 1440), ("error", 320),
))
def test_final_frozen_scenario_catalog_empty_and_error(
    release_scenario_app: Callable[..., Any], chrome: Any,
    mode: str, width: int,
) -> None:
    """The tracked database pair keeps controlled catalog fallback readable."""
    page = chrome.new_page(viewport={"width": width, "height": 844})
    route_browser_page(page, release_scenario_app, ORIGIN)
    page.route(
        "**/api/scenarios*",
        lambda route: route.fulfill(
            status=200 if mode == "empty" else 503,
            content_type="application/json",
            body='{"items":[],"collections":[]}' if mode == "empty"
                 else '{"error":"Controlled unavailable publication"}',
        ),
    )
    errors: list[str] = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    try:
        page.goto(f"{ORIGIN}/scenarios", wait_until="domcontentloaded")
        panel = page.locator("#scenario-empty" if mode == "empty" else "#scenario-error")
        panel.wait_for(state="visible", timeout=30000)
        assert page.locator("#scenario-grid").is_hidden()
        assert page.locator("#scenario-loading").is_hidden()
        assert page.locator("#scenario-results").get_attribute("aria-busy") == "false"
        assert page.evaluate(
            "() => document.documentElement.scrollWidth <= innerWidth + 1"
        )
        assert not errors, errors
    finally:
        page.close()


@pytest.mark.parametrize(("slug", "width"), (
    ("annihilation", 1440), ("domination", 390),
    ("supplies", 1440), ("firefight", 390),
))
def test_final_frozen_scenario_rapid_selection_and_reload(
    release_scenario_app: Callable[..., Any], chrome: Any,
    slug: str, width: int,
) -> None:
    """Overlapping size selections on all four scenarios keep only the last."""
    page = chrome.new_page(viewport={"width": width, "height": 844})
    route_browser_page(page, release_scenario_app, ORIGIN)
    errors: list[str] = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    try:
        page.goto(
            f"{ORIGIN}/scenarios/{slug}?army_points=150", wait_until="domcontentloaded"
        )
        page.wait_for_function(
            """() => document.querySelector('#scenario-content')?.hidden === false
               && document.querySelector('.scenario-setup-card .scenario-facts dd')
                 ?.textContent?.trim() === '150'""",
            timeout=30000,
        )
        page.evaluate(
            """() => {
                const select = document.querySelector('#scenario-army-points');
                for (const value of ['200', '400', '250', '300', '350']) {
                    select.value = value;
                    select.dispatchEvent(new Event('change', { bubbles: true }));
                }
            }"""
        )
        page.wait_for_function(
            """() => document.querySelector('#scenario-content')?.hidden === false
               && document.querySelector('.scenario-setup-card .scenario-facts dd')
                 ?.textContent?.trim() === '350'
               && document.querySelector('img.scenario-map') !== null""",
            timeout=30000,
        )
        assert page.locator(".scenario-setup-card .scenario-fact").nth(
            1
        ).locator("dd").inner_text().splitlines()[0] in {"6", "7"}
        assert _rendered_scenario_image(page).attrib["viewBox"] == "0 0 48 48"
        page.reload(wait_until="domcontentloaded")
        page.wait_for_function(
            """() => document.querySelector('.scenario-setup-card .scenario-facts dd')
                 ?.textContent?.trim() === '350'""",
            timeout=30000,
        )
        assert page.locator("#scenario-army-points").input_value() == "350"
        assert not errors, errors
    finally:
        page.close()


@pytest.mark.parametrize(("slug", "width"), (
    ("annihilation", 390), ("domination", 1440),
    ("supplies", 390), ("firefight", 1440),
))
def test_final_frozen_scenario_detail_error_recovers(
    release_scenario_app: Callable[..., Any], chrome: Any,
    slug: str, width: int,
) -> None:
    """A failed exact-size API request does not poison the next configuration."""
    page = chrome.new_page(viewport={"width": width, "height": 844})
    route_browser_page(page, release_scenario_app, ORIGIN)
    pattern = f"**/api/scenarios/{slug}*"
    def unavailable(route: Any) -> None:
        route.fulfill(
            status=503, content_type="application/json",
            body='{"error":"Controlled unavailable scenario"}',
        )
    page.route(pattern, unavailable)
    errors: list[str] = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    try:
        page.goto(
            f"{ORIGIN}/scenarios/{slug}?army_points=350", wait_until="domcontentloaded"
        )
        panel = page.locator("#scenario-error")
        panel.wait_for(state="visible", timeout=30000)
        assert page.locator("#scenario-content").is_hidden()
        page.unroute(pattern, unavailable)
        page.locator("#scenario-army-points").select_option("300")
        page.wait_for_function(
            """() => document.querySelector('#scenario-content')?.hidden === false
               && document.querySelector('.scenario-setup-card .scenario-facts dd')
                 ?.textContent?.trim() === '300'
               && document.querySelector('img.scenario-map') !== null""",
            timeout=30000,
        )
        assert panel.is_hidden()
        assert page.locator(".scenario-citations a").count() >= 1
        assert page.evaluate(
            "() => document.documentElement.scrollWidth <= innerWidth + 1"
        )
        assert not errors, errors
    finally:
        page.close()


@pytest.mark.parametrize("width", [1440, 390])
@pytest.mark.parametrize("response", ["empty", "error"])
def test_core_scenario_catalog_controlled_empty_and_error_states(
    scenario_app: Callable[..., Any], chrome: Any, width: int, response: str,
) -> None:
    page = chrome.new_page(viewport={"width": width, "height": 900})
    route_browser_page(page, scenario_app, ORIGIN)
    if response == "empty":
        page.route(
            "**/api/scenarios*",
            lambda route: route.fulfill(
                status=200, content_type="application/json",
                body='{"items":[],"collections":[]}',
            ),
        )
    else:
        page.route(
            "**/api/scenarios*",
            lambda route: route.fulfill(
                status=503, content_type="application/json",
                body='{"error":"Controlled unavailable publication"}',
            ),
        )
    errors: list[str] = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    try:
        page.goto(f"{ORIGIN}/scenarios", wait_until="domcontentloaded")
        expected = page.locator(
            "#scenario-empty" if response == "empty" else "#scenario-error"
        )
        expected.wait_for(state="visible", timeout=30000)
        assert page.locator("#scenario-grid").is_hidden()
        assert not page.locator("#scenario-loading").is_visible()
        heading = (
            "No scenarios available" if response == "empty"
            else "Scenarios could not be loaded"
        )
        assert heading in expected.inner_text()
        assert not errors, errors
    finally:
        page.close()


@pytest.mark.parametrize("width", [1440, 390])
def test_domination_scoped_rule_link_keyboard_navigation_restores_selection(
    scenario_app: Callable[..., Any], chrome: Any, width: int,
) -> None:
    page = chrome.new_page(viewport={"width": width, "height": 900})
    route_browser_page(page, scenario_app, ORIGIN)
    errors: list[str] = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    try:
        page.goto(
            f"{ORIGIN}/scenarios/domination?army_points=350",
            wait_until="domcontentloaded",
        )
        reference = page.locator(
            '.scenario-rules a.maintained-reference[href="/skills/shasvastii"]'
        ).first
        reference.wait_for(state="visible", timeout=30000)
        reference.focus()
        assert reference.evaluate("(node) => document.activeElement === node")
        reference.press("Enter")
        page.wait_for_url(f"{ORIGIN}/skills/shasvastii", timeout=30000)
        page.locator("#rule-skill-shasvastii").wait_for(
            state="visible", timeout=30000,
        )
        page.go_back(wait_until="domcontentloaded")
        page.wait_for_function(
            """() => document.querySelector('#scenario-content')?.hidden === false
              && document.querySelector('.scenario-setup-card .scenario-facts dd')
                ?.textContent?.trim() === '350'""",
            timeout=30000,
        )
        assert page.locator("#scenario-army-points").input_value() == "350"
        assert page.locator("#scenario-source-issue-350-point-swc").is_visible()
        assert not errors, errors
    finally:
        page.close()


@pytest.mark.parametrize("width", [1440, 390])
def test_domination_rapid_size_changes_leave_only_final_configuration(
    scenario_app: Callable[..., Any], chrome: Any, width: int,
) -> None:
    """Browser changes may overlap API and SVG requests; latest size wins."""
    page = chrome.new_page(viewport={"width": width, "height": 900})
    route_browser_page(page, scenario_app, ORIGIN)
    errors: list[str] = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    try:
        page.goto(
            f"{ORIGIN}/scenarios/domination?army_points=150",
            wait_until="domcontentloaded",
        )
        page.wait_for_function(
            "() => document.querySelector('.scenario-setup-card .scenario-facts dd')"
            "?.textContent === '150'",
            timeout=30000,
        )
        page.evaluate(
            """() => {
              const selector = document.querySelector('#scenario-army-points');
              for (const points of ['200', '250', '300', '400', '350']) {
                selector.value = points;
                selector.dispatchEvent(new Event('change', { bubbles: true }));
              }
            }"""
        )
        page.wait_for_function(
            """() => document.querySelector('#scenario-content')?.hidden === false
              && document.querySelector('.scenario-setup-card .scenario-facts dd')
                ?.textContent?.trim() === '350'
              && document.querySelector('img.scenario-map') !== null""",
            timeout=30000,
        )
        assert page.locator("#scenario-army-points").input_value() == "350"
        config = page.locator("#scenario-config.configuration-panel")
        assert config.evaluate("node => getComputedStyle(node).flexDirection") == (
            "row" if width > 760 else "column"
        )
        assert page.get_by_role("heading", name="Setup", exact=True).count() == 1
        assert config.evaluate("node => getComputedStyle(node).padding") == "0px"
        assert page.locator(".scenario-setup-card .fact-list--compact").count() == 1
        assert page.locator("#scenario-content").evaluate(
            "node => getComputedStyle(node).rowGap"
        ) == "20px"
        assert page.locator(".scenario-setup-card .scenario-fact").nth(
            1
        ).locator("dd").inner_text().splitlines()[0] == "6"
        assert _rendered_scenario_image(page).attrib["viewBox"] == (
            "0 0 48 48"
        )
        assert page.locator("#scenario-source-issue-350-point-swc").is_visible()
        page.reload(wait_until="domcontentloaded")
        page.wait_for_function(
            "() => document.querySelector('.scenario-setup-card .scenario-facts dd')"
            "?.textContent === '350'",
            timeout=30000,
        )
        assert not errors, errors
    finally:
        page.close()


@pytest.mark.parametrize("width", [1440, 390])
def test_core_scenario_detail_error_recovers_after_valid_size_choice(
    scenario_app: Callable[..., Any], chrome: Any, width: int,
) -> None:
    page = chrome.new_page(viewport={"width": width, "height": 900})
    route_browser_page(page, scenario_app, ORIGIN)
    pattern = "**/api/scenarios/domination*"
    def unavailable(route: Any) -> None:
        route.fulfill(
            status=503, content_type="application/json",
            body='{"error":"Controlled missing scenario"}',
        )
    page.route(pattern, unavailable)
    errors: list[str] = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    try:
        page.goto(
            f"{ORIGIN}/scenarios/domination?army_points=350",
            wait_until="domcontentloaded",
        )
        panel = page.locator("#scenario-error")
        panel.wait_for(state="visible", timeout=30000)
        assert "Scenario could not be loaded" in panel.inner_text()
        assert page.locator("#scenario-content").is_hidden()
        page.unroute(pattern, unavailable)
        page.locator("#scenario-army-points").select_option("300")
        page.wait_for_function(
            """() => document.querySelector('#scenario-content')?.hidden === false
              && document.querySelector('.scenario-setup-card .scenario-facts dd')
                ?.textContent?.trim() === '300'""",
            timeout=30000,
        )
        assert panel.is_hidden()
        page.locator("img.scenario-map").wait_for(state="visible", timeout=30000)
        assert not errors, errors
    finally:
        page.close()


@pytest.mark.parametrize("width", [1440, 390])
@pytest.mark.parametrize(("season", "standard_count"), [("its-17", 11), ("its-18", 15)])
def test_its_scenario_catalog_groups_standard_and_direct_action(
    scenario_app: Callable[..., Any], chrome: Any,
    width: int, season: str, standard_count: int,
) -> None:
    page = chrome.new_page(viewport={"width": width, "height": 900})
    route_browser_page(page, scenario_app, ORIGIN)
    errors: list[str] = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    try:
        page.goto(f"{ORIGIN}/scenarios?collection={season}", wait_until="domcontentloaded")
        catalog = page.locator("#scenario-grid")
        catalog.wait_for(state="visible", timeout=30000)
        assert catalog.locator(".scenario-catalog-group > h3").all_text_contents() == [
            "Standard scenarios", "Direct Action scenarios",
        ]
        groups = catalog.locator(".scenario-catalog-group.catalog-group")
        assert catalog.evaluate("node => getComputedStyle(node).rowGap") == "28px"
        assert groups.first.evaluate("node => getComputedStyle(node).rowGap") == "12px"
        standard = groups.nth(0).locator(".scenario-card h4").all_text_contents()
        direct = groups.nth(1).locator(".scenario-card h4").all_text_contents()
        assert len(standard) == standard_count
        assert standard == sorted(standard, key=str.casefold)
        assert direct == [
            "Annihilation", "Battleground", "Cutthroat", "Superiority", "Uplink Center",
        ]
        assert not set(standard) & set(direct)
        assert page.locator("#scenario-count").inner_text() == f"{standard_count + 5} scenarios"
        assert catalog.locator(".scenario-card-footer a").count() == standard_count + 5
        assert all(
            f"collection={season}" in url
            for url in catalog.locator(".scenario-card-footer a").evaluate_all(
                "(links) => links.map(link => link.href)"
            )
        )
        assert page.evaluate("() => document.documentElement.scrollWidth <= innerWidth + 1")
        assert not errors, errors
    finally:
        page.close()


@pytest.mark.parametrize("width", [1440, 390])
@pytest.mark.parametrize(
    ("season", "revision", "count"), [("its-17", "0.2", 16), ("its-18", "2026.09.11", 20)]
)
def test_all_its_scenario_setups_render_current_season(
    release_scenario_app: Callable[..., Any], chrome: Any, width: int,
    season: str, revision: str, count: int,
) -> None:
    """Exercise all six published setups, including season-local source notes."""
    status, _, raw = wsgi_response(
        release_scenario_app, f"{ORIGIN}/api/scenarios?collection={season}"
    )
    assert status == 200
    items = json.loads(raw)["items"]
    assert len(items) == count
    page = chrome.new_page(viewport={"width": width, "height": 900})
    route_browser_page(page, release_scenario_app, ORIGIN)
    page.add_init_script(
        "sessionStorage.setItem('infinity-db-distance-unit', 'in');"
        "sessionStorage.setItem('infinity-db-developer-mode', 'false');"
    )
    errors: list[str] = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    sizes = [(150, 3, 24, 32), (200, 4, 32, 48), (250, 5, 32, 48),
             (300, 6, 48, 48), (350, 7, 48, 48), (400, 8, 48, 48)]
    try:
        for item in items:
            slug = item["slug"]
            page.goto(
                f"{ORIGIN}/scenarios/{slug}?collection={season}&army_points=150",
                wait_until="domcontentloaded",
            )
            select = page.locator("#scenario-army-points")
            select.wait_for(state="visible", timeout=60000)
            assert [option.get_attribute("value") for option in select.locator("option").all()] == [
                "", "150", "200", "250", "300", "350", "400",
            ], (season, slug)
            for points, swc, table_width, table_height in sizes:
                context = (season, slug, points, width)
                if points != 150:
                    select.select_option(str(points))
                page.wait_for_function(
                    """(points) => document.querySelector('#scenario-content')?.hidden === false
                      && document.querySelector('.scenario-facts dd')?.textContent
                          === String(points)
                      && new URL(document.querySelector('img.scenario-map').src)
                          .searchParams.get('army_points') === String(points)""",
                    arg=points, timeout=30000,
                )
                status, _, raw = wsgi_response(
                    release_scenario_app,
                    f"{ORIGIN}/api/scenarios/{slug}?collection={season}&army_points={points}",
                )
                assert status == 200, context
                detail = json.loads(raw)
                assert detail["publication"]["revision"] == revision, context
                assert f"v{revision}" in page.locator("#scenario-description").inner_text(), context
                facts = page.locator(".scenario-setup-card .scenario-fact")
                assert facts.nth(0).locator("dd").inner_text() == str(points), context
                assert facts.nth(1).locator("dd").inner_text().splitlines()[0] == str(swc), context
                assert facts.nth(2).locator("dd").inner_text() == (
                    f"{table_width}″ × {table_height}″"
                ), context
                image = page.locator("img.scenario-map")
                assert f"collection={season}" in image.get_attribute("src"), context
                svg = _rendered_scenario_image(page)
                assert svg.attrib["viewBox"] == f"0 0 {table_width} {table_height}", context
                gate_note = page.locator(".scenario-map-placement-note").filter(
                    has_text="Gate widths are schematic."
                )
                assert gate_note.is_visible() == (slug in {
                    "critical-intervention", "last-launch",
                }), context
                assert page.locator(".scenario-objective:visible").count() == len(
                    detail["objectives"]
                ), context
                assert page.locator(".scenario-citations a").count() >= 1, context
                notes = page.locator(".scenario-source-issue")
                expected_ids = {
                    f"scenario-source-issue-{issue['id']}" for issue in detail["source_issues"]
                }
                assert set(notes.evaluate_all("(nodes) => nodes.map(node => node.id)")) == (
                    expected_ids
                ), context
                assert notes.locator(".detail-copy:visible").count() == len(expected_ids), context
                assert all(
                    text.strip() for text in notes.locator(".detail-copy").all_text_contents()
                ), context
                assert not page.locator("#scenario-error").is_visible(), context
                assert not page.locator(".scenario-provenance").is_visible(), context
                assert page.evaluate(
                    "() => document.documentElement.scrollWidth <= innerWidth + 1"
                ), context
            assert not errors, (season, slug, errors)
    finally:
        page.close()


@pytest.mark.parametrize("width", [1440, 390, 320])
def test_core_scenario_catalog_keyboard_soft_navigation_and_back(
    scenario_app: Callable[..., Any], chrome: Any, width: int,
) -> None:
    """Normal-mode scenario selection preserves the catalog and back stack."""
    page = chrome.new_page(viewport={"width": width, "height": 900})
    route_browser_page(page, scenario_app, ORIGIN)
    errors: list[str] = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    try:
        page.goto(f"{ORIGIN}/scenarios", wait_until="domcontentloaded")
        for slug in ("annihilation", "domination", "supplies", "firefight"):
            catalog = page.locator("#scenario-grid")
            catalog.wait_for(state="visible", timeout=30000)
            assert page.locator(".scenario-card").count() == 4
            link = page.locator(f'#scenario-grid a[href="/scenarios/{slug}"]')
            assert link.count() == 1
            link.focus()
            assert link.evaluate("(node) => document.activeElement === node")
            link.press("Enter")
            page.wait_for_url(f"{ORIGIN}/scenarios/{slug}*", timeout=30000)
            page.wait_for_function(
                """() => document.querySelector('#scenario-content')?.hidden === false
                  && document.querySelector('.scenario-setup-card .scenario-facts dd')
                    ?.textContent?.trim() === '300'""",
                timeout=30000,
            )
            assert page.locator("#scenario-army-points").input_value() == "300"
            assert page.locator(".scenario-objective").count() > 0
            page.go_back(wait_until="domcontentloaded")
            page.locator("#scenario-grid").wait_for(state="visible", timeout=30000)
            assert page.locator(".scenario-card").count() == 4
            assert page.evaluate(
                "() => document.documentElement.scrollWidth <= innerWidth + 1"
            ), (width, slug)
        assert not errors, errors
    finally:
        page.close()


@pytest.mark.parametrize("width", [1440, 390])
@pytest.mark.parametrize(
    ("slug", "source_page", "swc_350", "objective_count", "rule_count", "has_minimum"),
    [
        ("annihilation", 150, 7, 3, 1, False),
        ("domination", 151, 6, 2, 4, True),
        ("supplies", 153, 7, 3, 5, True),
        ("firefight", 155, 7, 4, 4, False),
    ],
)
def test_all_24_core_scenario_setups_render_source_backed_browser_contract(
    scenario_app: Callable[..., Any], chrome: Any, width: int,
    slug: str, source_page: int, swc_350: int, objective_count: int,
    rule_count: int, has_minimum: bool,
) -> None:
    """Direct loads and subsequent size changes reach the player-facing DOM.

    Source-chart values are pinned separately by test_scenario_catalog.py.
    These checks ensure they actually reach ordinary browser presentation.
    """
    page = chrome.new_page(viewport={"width": width, "height": 900})
    route_browser_page(page, scenario_app, ORIGIN)
    errors: list[str] = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    sizes = [
        (150, 3, 24, 32, 38), (200, 4, 32, 48, 50),
        (250, 5, 32, 48, 63), (300, 6, 48, 48, 75),
        (350, swc_350, 48, 48, 88), (400, 8, 48, 48, 100),
    ]
    try:
        page.goto(
            f"{ORIGIN}/scenarios/{slug}?army_points=150",
            wait_until="domcontentloaded",
        )
        select = page.locator("#scenario-army-points")
        select.wait_for(state="visible", timeout=60000)
        assert [item.get_attribute("value") for item in select.locator("option").all()] == [
            "", "150", "200", "250", "300", "350", "400",
        ]
        for points, swc, table_width, table_height, minimum in sizes:
            if points != 150:
                select.select_option(str(points))
            page.wait_for_function(
                """(points) =>
                  document.querySelector('#scenario-content')?.hidden === false
                  && document.querySelector('.scenario-setup-card .scenario-facts dd')
                    ?.textContent?.trim() === String(points)
                  && document.querySelector('img.scenario-map') !== null""",
                arg=points,
                timeout=30000,
            )
            setup = page.locator(".scenario-setup-card .scenario-fact")
            assert setup.nth(0).locator("dd").inner_text() == str(points)
            assert setup.nth(1).locator("dd").inner_text().splitlines()[0] == str(swc)
            assert setup.nth(2).locator("dd").inner_text() == (
                f"{table_width}″ × {table_height}″"
            )
            assert setup.count() == (7 if has_minimum else 6)
            if has_minimum:
                assert setup.nth(3).locator("dd").inner_text() == str(minimum)
            for index, label in enumerate(
                ("Classified Objectives", "Tactical Objectives", "HVTs"),
                start=4 if has_minimum else 3,
            ):
                assert setup.nth(index).locator("dt").inner_text() == label
                assert setup.nth(index).locator("dd").inner_text() == "Not used"

            svg = _rendered_scenario_image(page)
            assert svg.attrib["viewBox"] == f"0 0 {table_width} {table_height}"
            assert len(svg.findall("{http://www.w3.org/2000/svg}rect[@class='table']")) == 1
            objectives = page.locator(".scenario-objective.reference-card")
            assert objectives.count() == objective_count
            assert objectives.locator("header .rule-tag--objective-points").count() == (
                objective_count
            )
            assert objectives.locator(".surface-body .rule-tag--objective-timing").count() == (
                objective_count
            )
            assert objectives.locator(".scenario-awards li").count() == objectives.locator(
                ".scenario-awards li > strong:first-child"
            ).count()
            assert objectives.locator(":scope > .surface-body > .scenario-awards").count() == (
                objective_count
            )
            rules = page.locator(".scenario-rules > article, .scenario-skills > article")
            assert rules.count() == rule_count
            for prose in page.locator(".scenario-rules > .rule-prose").all():
                effects = prose.locator(":scope > [data-rule-fact='effects']")
                if effects.count():
                    assert effects.locator(".detail-list li").count() > 0
                    other = prose.locator(
                        ":scope > [data-rule-fact='requirements'], "
                        ":scope > [data-rule-fact='restrictions']"
                    )
                    assert effects.get_by_role("heading", name="Effects").count() == (
                        1 if other.count() else 0
                    )
            for card in page.locator(".scenario-skills .skill-card").all():
                effects = card.locator(":scope > [data-rule-fact='effects']")
                if effects.count():
                    assert effects.get_by_role("heading", name="Effects").count() == 1
            assert page.locator(".scenario-rules").locator("..").evaluate(
                "node => node.classList.contains('reading-width')"
            )
            headings = page.locator("#scenario-content > section > h2").all_inner_texts()
            assert headings.index("Objectives") < headings.index("End of the scenario")
            assert headings.index("End of the scenario") < headings.index(
                "Scenario rules"
            )
            assert page.locator(".scenario-citations a").count() >= 1
            assert f"p. {source_page}" in page.locator(
                ".scenario-citations"
            ).inner_text()
            expected_issue = slug in ("annihilation", "domination") and points == 350
            assert (page.locator(".scenario-source-issue").count() == 1) == expected_issue
            assert not page.locator("#scenario-error").is_visible()
            assert page.evaluate(
                "() => document.documentElement.scrollWidth <= innerWidth + 1"
            ), (width, slug, points)
        page.reload(wait_until="domcontentloaded")
        page.wait_for_function(
            "() => document.querySelector('.scenario-setup-card .scenario-facts dd')"
            "?.textContent?.trim() === '400'",
            timeout=30000,
        )
        assert select.input_value() == "400"
        assert not errors, errors
    finally:
        page.close()


@pytest.mark.parametrize("width", (1440, 390, 320))
@pytest.mark.parametrize("army", ("o-12", "starmada"))
def test_army_17_ioann_duo_membership_reaches_fireteam_browser(
    release_scenario_app: Callable[..., Any], chrome: Any, width: int, army: str,
) -> None:
    page = chrome.new_page(viewport={"width": width, "height": 900})
    route_browser_page(page, release_scenario_app, ORIGIN)
    errors: list[str] = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    try:
        response = page.goto(
            f"{ORIGIN}/fireteams?army={army}", wait_until="domcontentloaded",
        )
        assert response is not None and response.status == 200
        page.locator("#fireteam-content").wait_for(state="visible", timeout=30000)
        matches = page.locator(".fireteam-member-table tr").filter(
            has=page.locator('a[href="/units/ioann-bann-varangian-dog-warrior"]')
        )
        assert matches.count() >= 1
        assert any("Max 1" in row.inner_text() for row in matches.all())
        assert page.evaluate(
            "() => document.documentElement.scrollWidth <= innerWidth + 1"
        ), (army, width)
        assert not errors, errors
    finally:
        page.close()


@pytest.mark.parametrize("width", (1440, 390, 320))
@pytest.mark.parametrize(
    ("slug", "expected"),
    (
        ("ioann-bann-varangian-dog-warrior", "DOG-WARRIOR FORM"),
        ("najjarun-engineers", "Deactivator"),
        ("sacha-xenotech-hunters", "Xenotech Hunters"),
        ("racerbots", "Bangbomb"),
    ),
)
def test_army_17_20_selected_unit_publication_is_responsive(
    release_scenario_app: Callable[..., Any], chrome: Any,
    width: int, slug: str, expected: str,
) -> None:
    """Pinned Army Unit pages render source-backed profile/equipment references."""
    page = chrome.new_page(viewport={"width": width, "height": 900})
    route_browser_page(page, release_scenario_app, ORIGIN)
    errors: list[str] = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    try:
        response = page.goto(f"{ORIGIN}/units/{slug}", wait_until="domcontentloaded")
        assert response is not None and response.status == 200
        page.locator(".general-profile").first.wait_for(state="visible", timeout=30000)
        assert expected in page.locator("#unit-content").inner_text()
        if slug == "ioann-bann-varangian-dog-warrior":
            assert "DOGFACE FORM" in page.locator("#unit-content").inner_text()
        elif slug == "najjarun-engineers":
            assert page.locator(
                '.general-profile a[href="/equipment/deactivator"]'
            ).count() == 1
            assert page.locator(".army-profile").first.locator(
                ".loadout-start"
            ).count() >= 2
        elif slug == "racerbots":
            assert page.locator(
                '.general-profile a[href="/equipment/bangbomb"]'
            ).count() == 1
            assert page.locator('a[href="/skills/bangbomb"]').count() == 0
        assert page.evaluate(
            "() => document.documentElement.scrollWidth <= innerWidth + 1"
        ), (slug, width)
        assert not errors, errors
    finally:
        page.close()


@pytest.mark.parametrize("width", (1440, 390, 320))
@pytest.mark.parametrize(
    "army_slug", (None, "torchlight-brigade", "kestrel-colonial-force",
                  "invincible-army", "usariadna"),
)
def test_sacha_numeric_ava_is_visible_in_its_army_context(
    release_scenario_app: Callable[..., Any], chrome: Any,
    width: int, army_slug: str | None,
) -> None:
    """AVA is usable through native disclosures and Army-specific Unit links."""
    page = chrome.new_page(viewport={"width": width, "height": 900})
    route_browser_page(page, release_scenario_app, ORIGIN)
    errors: list[str] = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    try:
        path = "/units/sacha-xenotech-hunters"
        if army_slug:
            path += f"?army_id={army_slug}"
        page.goto(f"{ORIGIN}{path}", wait_until="domcontentloaded")
        page.locator(".general-profile").first.wait_for(state="visible", timeout=30000)
        assert page.locator(".general-profile").get_by_text("AVA", exact=True).count() == 0
        contexts = {
            "torchlight-brigade": "Torchlight Brigade",
            "kestrel-colonial-force": "Kestrel Colonial Force",
            "invincible-army": "Invincible Army",
            "usariadna": "USAriadna",
        }
        for slug, label in contexts.items():
            if army_slug and slug != army_slug:
                continue
            army = page.locator(".army-profile").filter(
                has=page.locator("summary.army-profile-title").filter(has_text=label),
            )
            assert army.count() == 1, (slug, width)
            summary = army.locator(":scope > summary")
            if army_slug:
                assert army.get_attribute("open") is not None, (slug, width)
            elif army.get_attribute("open") is None:
                summary.focus()
                summary.press("Enter")
            value = army.locator(".attribute-statline-with-availability > div").filter(
                has=page.get_by_text("AVA", exact=True),
            ).locator(".attribute-value")
            assert value.count() == 1, (slug, width)
            assert value.is_visible(), (slug, width)
            assert value.inner_text() == "1", (slug, width)
        assert page.evaluate(
            "() => document.documentElement.scrollWidth <= innerWidth + 1"
        ), (army_slug, width)
        assert not errors, errors
    finally:
        page.close()


@pytest.mark.parametrize("width", (1440, 390, 320))
@pytest.mark.parametrize("theme", ("light", "dark"))
@pytest.mark.parametrize(
    ("slugs", "expected_totals"),
    (
        pytest.param(
            ("indigo-spec-ops", "indigo-team-ops", "confessor-spec-ops",
             "confessor-team-ops", "gu-feng-spec-ops", "yu-jing-team-ops"),
            {"armies": 22, "profiles": 66, "loadouts": 220}, id="army02-04",
        ),
        pytest.param(
            ("intel-spec-ops", "ariadnateam-ops", "husam-spec-ops",
             "haqqislam-team-ops", "vortex-spec-ops", "nomads-team-ops",
             "nexus-7-spec-ops", "combined-army-team-ops"),
            {"armies": 33, "profiles": 111, "loadouts": 328}, id="army05-08",
        ),
        pytest.param(
            ("treitak-spec-ops", "morat-team-ops", "shasvastii-corax-spec-ops",
             "shasvastii-team-ops", "blur-spec-ops", "next-wave-team-ops",
             "chandra-spec-ops", "aleph-team-ops"),
            {"armies": 13, "profiles": 39, "loadouts": 128}, id="army09-12",
        ),
        pytest.param(
            ("tormo-spec-ops", "o12-team-ops", "kaizoku-spec-ops", "jsa-team-ops",
             "hatail-spec-ops", "tohaa-team-ops", "rumbler-spec-ops", "na2-team-ops"),
            {"armies": 25, "profiles": 77, "loadouts": 248}, id="army13-16",
        ),
        pytest.param(
            ("ioann-bann-varangian-dog-warrior", "najjarun-engineers",
             "sacha-xenotech-hunters", "racerbots"),
            {"armies": 22, "profiles": 30, "loadouts": 37}, id="army17-20",
        ),
    ),
)
def test_army_update_native_profiles_costs_and_ava_in_browser(
    release_scenario_app: Callable[..., Any], chrome: Any, width: int, theme: str,
    slugs: tuple[str, ...], expected_totals: dict[str, int],
) -> None:
    """API-to-DOM parity complements the independent pinned-source profile audit."""
    page = chrome.new_page(viewport={"width": width, "height": 900})
    route_browser_page(page, release_scenario_app, ORIGIN)
    page.add_init_script(_settings_script({}, "cm"))
    page.add_init_script(f"sessionStorage.setItem('infinity-db-theme', '{theme}')")
    errors: list[str] = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    totals = {"armies": 0, "profiles": 0, "loadouts": 0}
    try:
        for slug in slugs:
            status, _, body = wsgi_response(
                release_scenario_app, f"{ORIGIN}/api/units/{slug}",
            )
            assert status == 200
            unit = json.loads(body)
            page.goto(f"{ORIGIN}/units/{slug}", wait_until="domcontentloaded")
            page.locator(".army-profile").first.wait_for(state="visible", timeout=30000)
            assert page.locator("html").get_attribute("data-theme") == theme
            dom = page.evaluate(DOM_SNAPSHOT)
            assert_unit_dom(unit, dom, slug, "cm")
            assert page.locator(".army-profile").count() == len(unit["armies"])
            for army in unit["armies"]:
                expected_heading = army["name"] + "".join(
                    badge["label"] for badge in army.get("availability_badges") or []
                )
                indices = [
                    index for index, value in enumerate(dom["armies"])
                    if value["name"] == expected_heading
                ]
                assert len(indices) == 1, (slug, army["name"])
                section = page.locator(".army-profile").nth(indices[0])
                if section.get_attribute("open") is None:
                    section.locator(":scope > summary").focus()
                    section.locator(":scope > summary").press("Enter")
                assert section.locator(
                    ".profile-details-table tr.profile-summary th",
                ).all_text_contents() == [profile["name"] for profile in army["profiles"]]
                stats = section.locator(".attribute-statline-with-availability")
                assert stats.count() == len(army["profiles"])
                for index, profile in enumerate(army["profiles"]):
                    actual = stats.nth(index).evaluate("""root => Object.fromEntries(
                        [...root.children].map(item => [
                            item.querySelector('.attribute-label').innerText.trim(),
                            item.querySelector('.attribute-value').innerText.trim(),
                        ])
                    )""")
                    expected = {
                        label: str(profile[key]) for label, key in (
                            ("CC", "cc"), ("BS", "bs"), ("PH", "ph"), ("WIP", "wip"),
                            ("ARM", "arm"), ("BTS", "bts"), ("S", "silhouette"),
                        )
                    }
                    expected["STR" if profile["is_structure"] else "VITA"] = str(
                        profile["vitality"],
                    )
                    expected["MOV"] = f"{profile['move_1']}-{profile['move_2']} cm"
                    expected["AVA"] = "—" if profile["ava"] < 0 else str(profile["ava"])
                    assert actual == expected, (slug, army["id"], profile["name"])
                    assert stats.nth(index).is_visible()
                rows = section.locator(".loadout-table tbody tr.profile-summary")
                assert rows.count() == len(army["loadouts"])
                for index, loadout in enumerate(army["loadouts"]):
                    assert rows.nth(index).locator("td").all_text_contents() == [
                        loadout["name"], str(loadout["points"]), loadout["swc"],
                    ], (slug, army["id"], loadout["option_id"])
                    assert rows.nth(index).is_visible()
                totals["armies"] += 1
                totals["profiles"] += stats.count()
                totals["loadouts"] += rows.count()
            assert not page.evaluate("document.documentElement.scrollWidth > innerWidth + 1")
        assert totals == expected_totals
        assert not errors, errors
    finally:
        page.close()


@pytest.mark.parametrize("width", (1440, 390, 320))
@pytest.mark.parametrize(
    ("army_slug", "team_name"),
    (("invincible-army", "Forward Fireteams"), ("next-wave", "Team Achilles Fireteams")),
)
@pytest.mark.parametrize("only_excluded_team", (False, True))
def test_fireteam_no_wildcards_note_controls_combined_view(
    release_scenario_app: Callable[..., Any], chrome: Any,
    width: int, army_slug: str, team_name: str, only_excluded_team: bool,
) -> None:
    """Source exclusions survive the default view and the real Settings toggle."""
    status, _, body = wsgi_response(
        release_scenario_app, f"{ORIGIN}/api/fireteams?army_id={army_slug}",
    )
    assert status == 200
    chart = json.loads(body)
    if only_excluded_team:
        chart["teams"] = [
            team for team in chart["teams"] if team["is_wildcard"] or team["name"] == team_name
        ]
    excluded = next(team for team in chart["teams"] if team["name"] == team_name)
    wildcard_team = next(team for team in chart["teams"] if team["is_wildcard"])
    assert excluded["wildcards_excluded"] is True
    assert wildcard_team["members"]
    page = chrome.new_page(viewport={"width": width, "height": 900})
    route_browser_page(page, release_scenario_app, ORIGIN)
    if only_excluded_team:
        page.route(
            "**/api/fireteams?army_id=*",
            lambda route: route.fulfill(json=chart),
        )
    errors: list[str] = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    try:
        page.goto(f"{ORIGIN}/fireteams?army={army_slug}", wait_until="domcontentloaded")
        page.locator("#fireteam-content").wait_for(state="visible", timeout=30000)
        for combined in (True, False, True):
            toggle = page.locator("#fireteams-include-wildcards-toggle")
            if toggle.is_checked() != combined:
                if not toggle.is_visible():
                    page.locator('button[aria-controls="settings-menu"]').click()
                toggle.set_checked(combined)
            for team in chart["teams"]:
                if combined and team["is_wildcard"] and not only_excluded_team:
                    continue
                card = page.locator(".fireteam-card").filter(
                    has=page.get_by_role("heading", name=team["name"].strip(), exact=True),
                )
                assert card.count() == 1, (team["name"], width, combined)
                extra = len(wildcard_team["members"]) if (
                    combined and not team["is_wildcard"] and not team["wildcards_excluded"]
                ) else 0
                assert card.locator("tbody tr").count() == len(team["members"]) + extra
            card = page.locator(".fireteam-card").filter(
                has=page.get_by_role("heading", name=team_name, exact=True),
            )
            assert card.locator(".fireteam-observation").inner_text() == excluded["observation"]
            assert card.locator("tbody th .skill-category-badge").count() == 0
            assert page.evaluate(
                "() => document.documentElement.scrollWidth <= innerWidth + 1"
            ), (army_slug, width, combined)
        assert not errors, errors
    finally:
        page.close()


@pytest.mark.parametrize("width", (1440, 390, 320))
def test_esx04_ap_t2_cc_weapon_property_is_visible_in_browser(
    scenario_app: Callable[..., Any], chrome: Any, width: int,
) -> None:
    """Bilingual N5.3 AP+T2 CC properties reach the ordinary Weapon page."""
    page = chrome.new_page(viewport={"width": width, "height": 900})
    route_browser_page(page, scenario_app, ORIGIN)
    errors: list[str] = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    try:
        response = page.goto(
            f"{ORIGIN}/weapons/ap-t2-cc-weapon",
            wait_until="domcontentloaded",
        )
        assert response is not None and response.status == 200
        card = page.locator(".weapon-profile")
        card.wait_for(state="visible", timeout=30000)
        assert card.count() == 1
        text = card.inner_text()
        assert "ARM/2" in text
        assert card.locator('a[href="/ammunition/ap"]').count() >= 1
        assert card.locator('a[href="/ammunition/t2"]').count() >= 1
        family = page.locator(".weapon-card").filter(has=card)
        trait = family.locator('.weapon-header-badges a[href="/traits/anti-materiel"]')
        assert trait.is_visible()
        assert trait.inner_text() == "Anti-materiel"
        assert page.evaluate(
            "() => document.documentElement.scrollWidth <= innerWidth + 1"
        ), width
        assert not errors, errors
    finally:
        page.close()


@pytest.mark.parametrize("width", (1440, 390, 320))
def test_esx03_msv3_targeting_does_not_conflate_marker_revelation(
    scenario_app: Callable[..., Any], chrome: Any, width: int,
) -> None:
    """Current N5.3 MSV3 references keep turn scope and cancellation separate."""
    page = chrome.new_page(viewport={"width": width, "height": 900})
    route_browser_page(page, scenario_app, ORIGIN)
    errors: list[str] = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    try:
        response = page.goto(
            f"{ORIGIN}/equipment/multispectral-visor",
            wait_until="domcontentloaded",
        )
        assert response is not None and response.status == 200
        card = page.locator("#rule-equipment-multispectral-visor")
        card.wait_for(state="visible", timeout=30000)
        assert card.count() == 1
        level_table = page.locator(".level-effects-table")
        assert level_table.count() == 1
        level_text = level_table.inner_text()
        assert "During the Active Turn" in level_text
        assert "Camouflage Marker" in level_text
        body = card.inner_text()
        assert "merely declaring the attack does not reveal the Marker" in body
        assert "must make a Saving Roll" in body
        assert "neither a Reactive Turn attack permission" in body
        sources = page.locator('[data-rule-source-for="rule-equipment-multispectral-visor"]')
        note = sources.locator(".rules-source-note")
        assert note.count() == 1
        assert "rest of the army" in note.inner_text()
        assert "historical Spanish wording change remains unverified" in (
            note.inner_text()
        )
        citations = sources.locator(".rules-source-citations").inner_text()
        assert "p. 125" in citations and "p. 131" in citations
        assert card.locator('a[href="/states/camouflaged"]').count() >= 1
        assert page.evaluate(
            "() => document.documentElement.scrollWidth <= innerWidth + 1"
        ), width
        assert not errors, errors
    finally:
        page.close()


@pytest.mark.parametrize("width", (1440, 390, 320))
def test_esx02_jet_propulsion_variant_scope_is_visible_in_browser(
    scenario_app: Callable[..., Any], chrome: Any, width: int,
) -> None:
    """N5.3 Jet Propulsion changes direction freely, not Jump distance."""
    page = chrome.new_page(viewport={"width": width, "height": 900})
    route_browser_page(page, scenario_app, ORIGIN)
    errors: list[str] = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    try:
        response = page.goto(
            f"{ORIGIN}/skills/super-jump", wait_until="domcontentloaded",
        )
        assert response is not None and response.status == 200
        card = page.locator("#rule-skill-super-jump")
        card.wait_for(state="visible", timeout=30000)
        assert card.count() == 1
        body = card.inner_text()
        assert "change direction and heading in mid-air as many times as desired" in body
        assert "not a general benefit of Super-Jump" in body
        assert "does not add Jump distance or remove the once-per-Order limit" in body
        assert "first MOV value plus 4" in body
        assert "Short Skill Jump adds that distance" in body
        sources = page.locator('[data-rule-source-for="rule-skill-super-jump"]')
        source_note = sources.locator(".rules-source-note")
        assert source_note.count() == 1
        assert "complete path to be declared in advance" in source_note.inner_text()
        assert "Spanish N5.3 p. 116" in source_note.inner_text()
        citations = sources.locator(".rules-source-citations").inner_text()
        assert "p. 113" in citations and "p. 116" in citations
        assert card.locator('a[href="/skills/jump"]').count() >= 1
        assert page.evaluate(
            "() => document.documentElement.scrollWidth <= innerWidth + 1"
        ), width
        assert not errors, errors
    finally:
        page.close()


@pytest.mark.parametrize("width", (1440, 390, 320))
def test_esx01_stealth_contact_reaction_choices_are_published_in_browser(
    scenario_app: Callable[..., Any], chrome: Any, width: int,
) -> None:
    """Current N5.3 English/Spanish Stealth contact exception is discoverable."""
    page = chrome.new_page(viewport={"width": width, "height": 900})
    route_browser_page(page, scenario_app, ORIGIN)
    errors: list[str] = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    try:
        response = page.goto(
            f"{ORIGIN}/skills/stealth", wait_until="domcontentloaded",
        )
        assert response is not None and response.status == 200
        card = page.locator("#rule-skill-stealth")
        card.wait_for(state="visible", timeout=30000)
        assert card.count() == 1
        content = card.inner_text()
        assert "For that Silhouette-contact case" in content
        assert "protected movement itself does not grant a reaction" in content
        for slug in ("cc-attack", "dodge", "reset"):
            assert card.locator(f'a[href="/skills/{slug}"]').count() >= 1
        assert card.locator('a[href="/states/engaged"]').count() >= 1
        citations = page.locator(
            '[data-rule-source-for="rule-skill-stealth"] .rules-source-citations'
        ).inner_text()
        assert "p. 112" in citations and "p. 114" in citations
        assert page.evaluate(
            "() => document.documentElement.scrollWidth <= innerWidth + 1"
        ), width
        assert not errors, errors
    finally:
        page.close()


@pytest.mark.parametrize("app_fixture", ("scenario_app", "release_scenario_app"))
def test_n53_05_guts_geometry_survives_public_api(
    request: pytest.FixtureRequest, app_fixture: str,
) -> None:
    """The current curated and tracked publications both retain N5.3 p. 38."""
    app = request.getfixturevalue(app_fixture)
    status, _, body = wsgi_response(app, f"{ORIGIN}/api/rules/guts-roll")
    assert status == 200
    rules = json.loads(body)["rules"]
    assert [rule["id"] for rule in rules] == ["rule:guts-roll"]
    guts = rules[0]
    assert ("n5-core-v5.3-pdf", 38) in {
        (citation["source_id"], citation["page"])
        for citation in guts["citations"]
    }
    clarifications = guts["facts"]["clarifications"]
    assert "only from the positions where they actually attacked" in clarifications[0]
    assert "already outside all relevant Lines of Fire" in clarifications[0]
    assert "goes [[state:prone|Prone]]" in clarifications[0]
    assert "relocate up to [[distance:2:inch]]" in guts["facts"]["effects"][1]
    assert any(
        token.get("target") == "state:prone"
        for clause in guts["fact_tokens"]["clarifications"]
        for token in clause
    )


@pytest.mark.parametrize("width", (1440, 390, 320))
def test_n53_05_guts_attack_position_geometry_renders_in_chromium(
    scenario_app: Callable[..., Any], chrome: Any, width: int,
) -> None:
    """Guts geometry and its scoped Prone fallback remain readable on player pages."""
    page = chrome.new_page(viewport={"width": width, "height": 900})
    route_browser_page(page, scenario_app, ORIGIN)
    errors: list[str] = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    try:
        response = page.goto(
            f"{ORIGIN}/rules/guts-roll", wait_until="domcontentloaded",
        )
        assert response is not None and response.status == 200
        card = page.locator("#rule-rule-guts-roll")
        card.wait_for(state="visible", timeout=30000)
        assert card.count() == 1
        assert card.get_by_role("heading", name="Guts Roll").is_visible()
        clarifications = card.locator('[data-provenance="reviewed-explanation"]')
        assert clarifications.count() == 1
        explanation = clarifications.inner_text()
        assert "only from the positions where they actually attacked" in explanation
        assert "already outside all relevant Lines of Fire" in explanation
        assert "goes Prone instead of making the withdrawal movement" in explanation
        assert "p. 38" in card.locator(".rules-source-citations").inner_text()
        prone_link = clarifications.locator(
            'a.maintained-reference[href="/states/prone"]'
        )
        assert prone_link.count() >= 1
        assert prone_link.first.is_visible()
        assert page.evaluate(
            "() => document.documentElement.scrollWidth <= innerWidth + 1"
        ), width
        assert not errors, errors
    finally:
        page.close()


@pytest.mark.parametrize("width", [1440, 390])
def test_specialist_troops_search_leads_to_general_rule_and_scenarios(
    scenario_app: Callable[..., Any], chrome: Any, width: int,
) -> None:
    page = chrome.new_page(viewport={"width": width, "height": 900})
    route_browser_page(page, scenario_app, ORIGIN)
    errors: list[str] = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    try:
        page.goto(
            f"{ORIGIN}/search?q=Specialist%20Troops",
            wait_until="domcontentloaded",
        )
        search_link = page.locator(
            '#search-list a[href="/rules/specialist-troops-standard"]'
        )
        search_link.wait_for(state="visible", timeout=60000)
        assert search_link.count() == 1
        assert search_link.inner_text() == "Specialist Troops"
        assert "GENERAL RULE" in search_link.locator("..").inner_text()
        search_link.click()
        page.wait_for_url(f"{ORIGIN}/rules/specialist-troops-standard")
        card = page.locator("#rule-rule-specialist-troops-standard")
        card.wait_for(state="visible", timeout=60000)
        assert "each scenario determines" in card.inner_text()
        assert card.get_by_role("heading", name="Qualifying Skills").is_visible()
        assert card.locator(".detail-list li").count() >= 7
        assert "Non Specialist" in card.inner_text()
        assert "p. 152" in card.inner_text()
        links = page.locator('.reference-usage-list a[href^="/scenarios/"]')
        hrefs = [link.get_attribute("href") or "" for link in links.all()]
        core_links = {"/scenarios/domination", "/scenarios/firefight", "/scenarios/supplies"}
        assert core_links <= set(hrefs)
        assert len(hrefs) == 46
        assert any("collection=its-16" in href for href in hrefs)
        assert any("collection=its-17" in href for href in hrefs)
        assert any("collection=its-18" in href for href in hrefs)
        page.locator('.reference-usage-list a[href="/scenarios/supplies"]').click()
        page.wait_for_url(f"{ORIGIN}/scenarios/supplies")
        scoped = page.locator("#rule-rule-specialist-troops-standard")
        scoped.wait_for(state="visible", timeout=60000)
        assert scoped.get_by_role("heading", name="Qualifying Skills").count() == 0
        assert scoped.get_by_role("link", name="standard set of Specialist Troops").is_visible()
        assert [line for line in scoped.inner_text().splitlines() if line.strip()] == [
            "Specialist Troops", "This scenario uses the standard set of Specialist Troops.",
        ]
        assert scoped.locator(".rules-source-citations").count() == 0
        for collection, slug in (
            ("its-16", "supremacy"), ("its-17", "evacuation"), ("its-18", "double-bind"),
        ):
            page.goto(
                f"{ORIGIN}/scenarios/{slug}?collection={collection}&army_points=300",
                wait_until="domcontentloaded",
            )
            scoped.wait_for(state="visible", timeout=60000)
            assert [line for line in scoped.inner_text().splitlines() if line.strip()] == [
                "Specialist Troops", "This scenario uses the standard set of Specialist Troops.",
                "ITS restriction: Specialist tasks cannot be performed through Repeaters.",
            ]
            assert scoped.locator("strong").inner_text().strip() == "ITS restriction:"
            assert scoped.locator(".rules-source-citations").count() == 0
        assert not errors, errors
    finally:
        page.close()


@pytest.mark.parametrize("width", [1440, 390])
@pytest.mark.parametrize("theme", ["light", "dark"])
def test_reference_source_lines_remain_distinct_across_themes(
    scenario_app: Callable[..., Any], chrome: Any, width: int, theme: str,
) -> None:
    page = chrome.new_page(viewport={"width": width, "height": 900})
    route_browser_page(page, scenario_app, ORIGIN)
    errors: list[str] = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    try:
        page.goto(
            f"{ORIGIN}/rules/specialist-troops-standard",
            wait_until="domcontentloaded",
        )
        card = page.locator("#rule-rule-specialist-troops-standard")
        card.wait_for(state="visible", timeout=60000)
        page.evaluate(
            "(value) => document.documentElement.setAttribute('data-theme', value)",
            theme,
        )
        assert card.locator(".rules-card-provenance").count() == 0
        sources = card.locator(".rules-source-citations")
        assert sources.count() == 1
        assert sources.locator(".rules-provenance-label").inner_text().strip() == "Sources:"
        assert "p. 152" in sources.inner_text()
        caption = card.locator(".rules-provenance-caption")
        assert caption.count() == 1
        assert caption.locator("..").get_attribute("data-provenance") == "reviewed-explanation"
        assert "InfinityDB-reviewed explanation" in caption.inner_text()
        assert sources.locator(".rules-provenance-caption").count() == 0

        page.goto(
            f"{ORIGIN}/scenarios/supplies?army_points=300",
            wait_until="domcontentloaded",
        )
        card = page.locator("#rule-rule-scenario-supply-boxes")
        card.wait_for(state="visible", timeout=60000)
        page.evaluate(
            "(value) => document.documentElement.setAttribute('data-theme', value)",
            theme,
        )
        assert card.locator(".rules-card-provenance").count() == 0
        assert "Sources:" in card.locator(".rules-source-citations").inner_text()
        faq = page.locator("#scenario-content .faq-dated-clarification")
        faq.wait_for(state="visible", timeout=60000)
        source = faq.locator(".faq-publication-source")
        assert source.locator(".rules-provenance-label").inner_text().strip() == "Sources:"
        assert "English v0.1" in source.inner_text()
        assert page.locator("#scenario-content .faq-rulings > .detail-source").count() == 0
        assert page.evaluate(
            "() => document.documentElement.scrollWidth <= innerWidth + 1"
        ), (width, theme)
        assert not errors, errors
    finally:
        page.close()


@pytest.mark.parametrize("width", [1440, 390])
def test_circular_template_physical_dimensions_follow_units(
    release_scenario_app: Callable[..., Any], chrome: Any, width: int,
) -> None:
    page = chrome.new_page(viewport={"width": width, "height": 900})
    route_browser_page(page, release_scenario_app, ORIGIN)
    try:
        page.goto(
            f"{ORIGIN}/scenarios/neutralization?army_points=300&collection=its-18",
            wait_until="domcontentloaded",
        )
        diameter = page.locator('.maintained-distance[data-physical-inches="4.7"]')
        diameter.wait_for(state="visible", timeout=30000)
        note = page.locator(".scenario-map-placement-note").filter(
            has_text="Circular Template areas",
        )
        assert "12 cm / 4.7″" in note.inner_text()
        assert note.locator("a").get_attribute("href") == "/rules/template-weapons-and-equipment"
        for unit, expected in (("cm", "12 cm"), ("in", '4.7"')):
            page.evaluate(
                """unit => {
                    const toggle = document.getElementById("distance-unit-toggle");
                    toggle.checked = unit === "in";
                    toggle.dispatchEvent(new Event("change", { bubbles: true }));
                }""", unit,
            )
            assert diameter.inner_text() == expected
            svg = _rendered_scenario_image(page)
            circles = [node for node in svg.iter() if node.get("data-region-shape") == "circle"]
            assert len(circles) == 4
            assert all(float(node.get("r", "nan")) == pytest.approx(60 / 25.4)
                       for node in circles)
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth + 1")
    finally:
        page.close()


@pytest.mark.parametrize("width", [1440, 390])
def test_core_scenario_marker_sizes_are_visible_and_physically_fixed(
    scenario_app: Callable[..., Any], chrome: Any, width: int,
) -> None:
    page = chrome.new_page(viewport={"width": width, "height": 900})
    route_browser_page(page, scenario_app, ORIGIN)
    errors: list[str] = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    try:
        for slug, expected in (
            ("domination", "4 × Console A Marker — 40 mm diameter"),
            ("supplies", "3 × Supply Box Marker — 25 mm diameter"),
            ("annihilation", None),
            ("firefight", None),
        ):
            page.goto(
                f"{ORIGIN}/scenarios/{slug}?army_points=300",
                wait_until="domcontentloaded",
            )
            page.locator(".scenario-map-card").wait_for(state="visible", timeout=60000)
            marker = page.locator(".scenario-marker-dimensions")
            if expected is None:
                assert marker.count() == 0
                continue
            assert marker.count() == 1
            assert page.locator(".scenario-map-card .scenario-marker-dimensions").count() == 0
            assert marker.locator("..").locator(".scenario-setup-card").count() == 1
            panels = page.locator(
                ".scenario-setup-card, .scenario-marker-dimensions, .scenario-map-card"
            )
            assert panels.count() == 3
            assert panels.evaluate_all(
                """nodes => nodes.every(node =>
                    node.classList.contains('surface') &&
                    !node.classList.contains('surface--subtle') &&
                    node.firstElementChild.matches(
                        '.surface-titlebar--subtle.surface-titlebar--ruled'
                    ) &&
                    getComputedStyle(node).backgroundColor ===
                        getComputedStyle(nodes[0]).backgroundColor &&
                    getComputedStyle(node).boxShadow === getComputedStyle(nodes[0]).boxShadow &&
                    ['fontFamily', 'fontSize', 'fontWeight', 'lineHeight', 'padding',
                     'backgroundColor', 'color'].every(property =>
                        getComputedStyle(node.firstElementChild)[property] ===
                        getComputedStyle(nodes[0].firstElementChild)[property]
                    )
                )"""
            )
            assert page.locator("img.scenario-map").evaluate(
                "node => getComputedStyle(node).backgroundColor === 'rgba(0, 0, 0, 0)'"
            )
            for unit in ("in", "cm"):
                page.evaluate(
                    """async (unit) => {
                      const preferences = await import("/static/preferences.js");
                      preferences.saveDistanceUnit(unit);
                      window.dispatchEvent(new Event("distanceunitchange"));
                    }""",
                    unit,
                )
                assert expected in marker.inner_text()
                assert "Token diameters, not scoring area sizes" in marker.inner_text()
                citation = marker.locator(".detail-source a")
                assert citation.count() == 1
                assert "ITS Season 18" in citation.inner_text()
                assert "p. 18" in citation.inner_text()
                assert page.evaluate(
                    "() => document.documentElement.scrollWidth <= innerWidth + 1"
                ), (width, slug, unit)
        assert not errors, errors
    finally:
        page.close()


@pytest.mark.parametrize("width", [1440, 390])
@pytest.mark.parametrize("theme", ["light", "dark"])
def test_scenario_map_is_saveable_image_and_tracks_theme_and_units(
    scenario_app: Callable[..., Any], chrome: Any, width: int, theme: str,
) -> None:
    page = chrome.new_page(viewport={"width": width, "height": 900})
    route_browser_page(page, scenario_app, ORIGIN)
    page.add_init_script(f"sessionStorage.setItem('infinity-db-theme', '{theme}');")
    try:
        page.goto(f"{ORIGIN}/scenarios/battleground?collection=its-18&army_points=300",
                  wait_until="domcontentloaded")
        # A normal image element enables the browser's native Save Image As action.
        image = page.locator("img.scenario-map")
        svg = _rendered_scenario_image(page)
        assert page.locator("svg.scenario-map").count() == 0
        assert image.get_attribute("alt")
        assert "theme=" + theme in image.get_attribute("src")
        assert svg.attrib["data-theme"] == theme
        assert svg.attrib["viewBox"] == "0 0 48 48"
        assert "collection=its-18" in image.get_attribute("src")

        next_theme = "light" if theme == "dark" else "dark"
        page.evaluate(
            """(theme) => {
              const select = document.querySelector("#theme-selector");
              select.value = theme;
              select.dispatchEvent(new Event("change", { bubbles: true }));
            }""",
            next_theme,
        )
        page.wait_for_function(
            "(theme) => document.querySelector('img.scenario-map')?.src.includes('theme=' + theme)",
            arg=next_theme, timeout=30000,
        )
        svg = _rendered_scenario_image(page)
        assert svg.attrib["data-theme"] == next_theme
        default_style = svg.attrib["style"]
        default_accent = page.evaluate(
            "() => getComputedStyle(document.documentElement).getPropertyValue('--color-accent')"
        )
        page.evaluate(
            """() => {
              const select = document.querySelector("#theme-palette-selector");
              select.value = "nomads";
              select.dispatchEvent(new Event("change", { bubbles: true }));
            }"""
        )
        page.wait_for_function(
            "() => document.querySelector('img.scenario-map')?.src.includes('palette=nomads')",
            timeout=30000,
        )
        svg = _rendered_scenario_image(page)
        assert svg.attrib["data-theme"] == next_theme
        assert svg.attrib["style"] != default_style
        assert page.evaluate(
            "() => getComputedStyle(document.documentElement).getPropertyValue('--color-accent')"
        ) != default_accent

        page.evaluate(
            """() => {
              const toggle = document.querySelector("#distance-unit-toggle");
              toggle.checked = false;
              toggle.dispatchEvent(new Event("change", { bubbles: true }));
            }"""
        )
        page.wait_for_function(
            "() => document.querySelector('img.scenario-map')?.src.includes('distance_unit=cm')",
            timeout=30000,
        )
        svg = _rendered_scenario_image(page)
        assert svg.attrib["data-distance-unit"] == "cm"
        assert svg.attrib["data-theme"] == next_theme
        assert "palette=nomads" in image.get_attribute("src")
        assert page.locator("html").get_attribute("data-theme-palette") == "nomads"
        assert page.evaluate(
            "() => document.documentElement.scrollWidth <= innerWidth + 1"
        )
    finally:
        page.close()


@pytest.mark.parametrize("width", [1440, 390])
def test_domination_embedded_map_emphasizes_console_center_placement(
    scenario_app: Callable[..., Any], chrome: Any, width: int,
) -> None:
    page = chrome.new_page(viewport={"width": width, "height": 900})
    route_browser_page(page, scenario_app, ORIGIN)
    errors: list[str] = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    try:
        for points, horizontal, vertical in ((150, 6, 12), (200, 8, 18), (300, 12, 18)):
            page.goto(
                f"{ORIGIN}/scenarios/domination?army_points={points}",
                wait_until="domcontentloaded",
            )
            svg = _rendered_scenario_image(page)
            namespace = "{http://www.w3.org/2000/svg}"
            guides = svg.findall(f".//{namespace}g[@class='center-measurement']")
            assert len(guides) == 2
            assert len(svg.findall(f".//{namespace}rect[@class='scoring']")) == 4
            assert not any(
                node.attrib.get("data-target", "").startswith("quadrant-")
                for node in svg.findall(f".//{namespace}text[@class='area-size']")
            )
            note = page.locator(".scenario-map-placement-note")
            assert note.is_visible()
            assert "each Console center" in note.inner_text()
            assert "scoring areas" in note.inner_text()
            assert "p. 152" in note.inner_text()
            for unit, scale, suffix in (("in", 1, "″"), ("cm", 2.5, " cm")):
                page.evaluate(
                    """(unit) => {
                      const toggle = document.querySelector("#distance-unit-toggle");
                      toggle.checked = unit === "in";
                      toggle.dispatchEvent(new Event("change", { bubbles: true }));
                    }""",
                    unit,
                )
                svg = _rendered_scenario_image(page)
                for edge, inches in (("left", horizontal), ("top", vertical)):
                    group = next(
                        node for node in svg.iter(f"{namespace}g")
                        if node.attrib.get("id") == f"console-q1-center-{edge}"
                    )
                    assert group.attrib["data-reference"] == "center"
                    label = group.find(f"{namespace}text[@class='dimension-label']")
                    assert label is not None
                    assert label.attrib["data-distance-inches"] == str(inches)
                    assert label.text == f"{inches * scale:g}{suffix}"
                assert page.evaluate(
                    "() => document.documentElement.scrollWidth <= innerWidth + 1"
                ), (width, points, unit)
        assert not errors, errors
    finally:
        page.close()


@pytest.mark.parametrize("width", [1440, 770, 390])
def test_domination_350_swc_conflict_is_visible_at_its_value_and_scoped(
    scenario_app: Callable[..., Any], chrome: Any, width: int,
) -> None:
    page = chrome.new_page(viewport={"width": width, "height": 900})
    route_browser_page(page, scenario_app, ORIGIN)
    errors: list[str] = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    try:
        for slug, points in (
            ("domination", 300), ("domination", 350), ("domination", 400),
            ("annihilation", 350), ("firefight", 350), ("supplies", 350),
        ):
            page.goto(
                f"{ORIGIN}/scenarios/{slug}?army_points={points}",
                wait_until="domcontentloaded",
            )
            setup = page.locator(".scenario-setup-card")
            setup.wait_for(state="visible", timeout=60000)
            conflict = setup.locator(".scenario-fact--source-conflict")
            issue = page.locator("#scenario-source-issue-350-point-swc")
            if slug == "domination" and points == 350:
                assert conflict.count() == 1
                assert conflict.locator("dt").inner_text() == "SWC"
                assert conflict.locator("dd").inner_text().startswith("6")
                link = setup.locator("a.scenario-swc-source-conflict")
                assert link.count() == 1
                assert "Official sources disagree" in link.inner_text()
                assert link.get_attribute("href") == "#scenario-source-issue-350-point-swc"
                assert issue.is_visible()
                detail = issue.inner_text()
                assert "needs verification" in detail.lower()
                assert "English N5.3 (p. 151)" in detail
                assert "English Wiki (revision 3264) give 6 SWC" in detail
                assert "Spanish N5.3 (p. 155) gives 7 SWC" in detail
                assert "intended SWC limit remains unclear" in detail
                link.focus()
                assert link.evaluate("(node) => document.activeElement === node")
                link.press("Enter")
                assert page.evaluate("() => location.hash") == (
                    "#scenario-source-issue-350-point-swc"
                )
            else:
                assert conflict.count() == 0
                assert issue.count() == 0
            assert setup.locator(".scenario-fact dt, .scenario-fact dd").evaluate_all(
                """cells => cells.every(cell => {
                  const range = document.createRange();
                  range.selectNodeContents(cell);
                  return range.getClientRects().length === 1;
                })"""
            ), (width, slug, points)
            assert page.evaluate(
                "() => document.documentElement.scrollWidth <= innerWidth + 1"
            ), (width, slug, points)
        assert not errors, errors
    finally:
        page.close()


@pytest.mark.parametrize("width", [1440, 390])
def test_scenario_compare_uses_shared_section_and_exact_link(
    scenario_app: Any, chrome: Any, width: int, monkeypatch: pytest.MonkeyPatch,
) -> None:
    core = "/scenarios/annihilation?collection=n5-core&revision=5.3"
    its = "/scenarios/annihilation?collection=its-18&revision=2026.09.11"
    row = {"id": "test", "name": "Annihilation — ITS 18", "href": its,
           "scope": "Annihilation", "description": "Reviewed difference.", "evidence": []}
    monkeypatch.setattr(scenario_app.api, "catalog_comparisons", {core: [row]})
    page = chrome.new_page(viewport={"width": width, "height": 900})
    route_browser_page(page, scenario_app, ORIGIN)
    try:
        page.goto(f"{ORIGIN}/scenarios/annihilation?army_points=300",
                  wait_until="domcontentloaded")
        compare = page.locator(".catalog-comparisons")
        compare.wait_for(state="visible")
        assert compare.get_by_role("heading", name="Compare").is_visible()
        assert compare.locator(".detail-copy").inner_text() == "Reviewed difference."
        assert compare.locator(".detail-source").count() == 0
        link = compare.get_by_role("link", name="Annihilation — ITS 18")
        assert link.get_attribute("href") == its
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth + 1")
        link.click()
        page.locator("#scenario-description").filter(
            has_text="ITS Season 18: Overheat · v2026.09.11",
        ).wait_for(state="visible")
        page.locator("#scenario-content").wait_for(state="visible")
        assert compare.count() == 0
    finally:
        page.close()


@pytest.mark.parametrize(("width", "theme"), [(1440, "light"), (390, "dark")])
def test_scenario_season_rules_disclosure(
    scenario_app: Callable[..., Any], chrome: Any, width: int, theme: str,
) -> None:
    page = chrome.new_page(viewport={"width": width, "height": 900})
    route_browser_page(page, scenario_app, ORIGIN)
    page.add_init_script(f"sessionStorage.setItem('infinity-db-theme', '{theme}');")
    errors: list[str] = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    policy_requests: list[str] = []
    page.on("request", lambda request: policy_requests.append(request.url)
            if "/api/season-policies?" in request.url else None)
    try:
        for season, revision, skill_type, extra in (
            ("its-18", "2026.09.11", "Basic Short Skill", "#rule-skill-team-ops"),
            ("its-17", "0.2", "Short Movement Skill", "#rule-rule-resilience-operations"),
        ):
            policy_requests.clear()
            page.goto(
                f"{ORIGIN}/scenarios/evacuation?army_points=300"
                f"&collection={season}&revision={revision}",
                wait_until="domcontentloaded",
            )
            disclosure = page.locator("#scenario-season-rules")
            disclosure.wait_for(state="visible", timeout=30000)
            assert not disclosure.evaluate("node => node.open")
            summary = disclosure.locator(":scope > summary.disclosure-toggle--panel")
            assert summary.evaluate("node => getComputedStyle(node).borderBottomWidth") == "0px"
            skill = disclosure.locator("#rule-skill-civevac")
            assert not skill.is_visible()
            assert not policy_requests
            with page.expect_request("**/api/season-policies?*", timeout=30000):
                summary.press("Enter")
            skill.wait_for(state="visible", timeout=30000)
            assert skill_type in skill.inner_text()
            assert skill.locator(".rules-source-citations").is_visible()
            assert disclosure.locator("#rule-rule-civilians.rule-prose").is_visible()
            contexts = disclosure.locator("details[data-season-context]")
            assert contexts.count() > 0
            assert contexts.evaluate_all("nodes => nodes.every(node => !node.open)")
            assert disclosure.locator(extra).is_hidden()
            assert disclosure.locator("#rule-rule-tournament-army-lists").is_hidden()
            for group in contexts.all():
                group.locator(":scope > summary").press("Enter")
            assert disclosure.locator(extra).is_visible()
            if season == "its-18":
                policy = disclosure.locator('[data-season-context="official-tournament"]')
                policy.get_by_role("heading", name="Contextual policies").wait_for(state="visible")
                assert "Spec-Ops Tournament Restriction" in policy.inner_text()
                assert policy.count() == 1
                assert disclosure.locator('[data-season-context="team-ops-extra"]').count() == 1
            civilian = disclosure.locator("#rule-rule-civilians")
            assert civilian.is_visible()
            assert civilian.locator("a[href='#rule-skill-civevac']").count()
            assert civilian.locator(".rules-source-citations").is_visible()
            assert disclosure.locator("#rule-rule-classified-objectives").is_visible()
            assert disclosure.locator("#rule-rule-high-value-target").is_visible()
            assert disclosure.locator("#rule-rule-tournament-army-lists").is_visible()
            assert disclosure.locator("#rule-rule-treasure-hunters").count() == (
                1 if season == "its-17" else 0
            )
            assert disclosure.locator("#rule-state-casevac a[href='#rule-skill-casevac']").count()
            assert disclosure.locator("#rule-rule-tactical-support").count() == 0
            resilience = disclosure.locator("#rule-rule-resilience-operations")
            assert resilience.is_visible()
            assert "Tactical Objective scoring" in resilience.inner_text()
            assert "F-13 Defensive Turrets" in resilience.inner_text()
            assert resilience.locator("[data-resilience-size]").count() == 6
            assert disclosure.locator("#rule-rule-tournament-scoring").is_visible()
            assert disclosure.locator("#rule-rule-free-game").is_visible()
            assert disclosure.locator("#rule-rule-long-service").is_visible()
            if season == "its-18":
                assert "Placement is unresolved" in resilience.inner_text()
                assert disclosure.locator("#rule-rule-team-ops-extra").is_visible()
                assert disclosure.locator("#rule-rule-spec-ops-extra").count() == 0
            else:
                assert disclosure.locator("#rule-rule-spec-ops-extra").is_visible()
                assert disclosure.locator("#rule-rule-team-ops-extra").count() == 0
                support = page.locator("#scenario-tactical-support")
                assert support.is_visible()
                assert support.locator(".surface-body > p").first.evaluate(
                    "node => getComputedStyle(node).marginBlockEnd === '0px'"
                )
                assert support.locator(".surface-body > ul").evaluate(
                    "node => getComputedStyle(node).marginBlockStart === '0px'"
                )
                assert disclosure.locator("#rule-skill-team-ops").count() == 0
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth + 1")
        page.goto(
            f"{ORIGIN}/scenarios/b-pong?army_points=300&collection=its-17&revision=0.2",
            wait_until="domcontentloaded",
        )
        support = page.locator("#scenario-tactical-support")
        support.wait_for(state="visible", timeout=30000)
        assert support.locator(".surface-body > p").first.evaluate(
            "node => getComputedStyle(node).marginBlockEnd === '0px'"
        )
        assert support.locator(".surface-body > ul").evaluate(
            "node => getComputedStyle(node).marginBlockStart === '0px'"
        )
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth + 1")
        page.goto(f"{ORIGIN}/scenarios/annihilation?army_points=300",
                  wait_until="domcontentloaded")
        page.locator("#scenario-content").wait_for(state="visible", timeout=30000)
        assert page.locator("#scenario-season-rules").count() == 0
        assert not errors, errors
    finally:
        page.close()


@pytest.mark.parametrize("width", [1440, 390])
def test_scenario_rule_cards_omit_only_redundant_subtitles(
    scenario_app: Callable[..., Any], chrome: Any, width: int,
) -> None:
    page = chrome.new_page(viewport={"width": width, "height": 900})
    route_browser_page(page, scenario_app, ORIGIN)
    errors: list[str] = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    try:
        page.goto(f"{ORIGIN}/scenarios/supplies?army_points=300",
                  wait_until="domcontentloaded")
        placeholder = page.locator("#rule-rule-scenario-supply-boxes")
        placeholder.wait_for(state="visible", timeout=60000)
        assert placeholder.locator("h3").first.inner_text() == "Supply Boxes"
        assert placeholder.locator(".detail-copy").count() == 0
        assert placeholder.locator(".detail-fact-group").count() > 0
        assert placeholder.locator(".detail-source").count() > 0
        assert "Rules for Supply Boxes." not in placeholder.inner_text()
        assert not errors, errors
    finally:
        page.close()


@pytest.mark.parametrize("width", [1440, 390, 320])
def test_supplies_faq_is_visible_and_does_not_leak_to_other_scenarios(
    scenario_app: Callable[..., Any], chrome: Any, width: int,
) -> None:
    page = chrome.new_page(viewport={"width": width, "height": 900})
    route_browser_page(page, scenario_app, ORIGIN)
    errors: list[str] = []
    failed_requests: list[str] = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.on("requestfailed", lambda request: failed_requests.append(request.url))
    try:
        for slug, expected in (
            ("supplies", "Can a Trooper carrying a scenario element"),
            ("annihilation", "Does an undeployed Peripheral"),
            ("domination", None),
            ("firefight", None),
        ):
            page.goto(
                f"{ORIGIN}/scenarios/{slug}?army_points=300",
                wait_until="domcontentloaded",
            )
            page.locator("#scenario-content").wait_for(state="visible", timeout=60000)
            rulings = page.locator("#scenario-content .faq-rulings .faq-ruling")
            if expected is None:
                assert rulings.count() == 0, (width, slug, rulings.all_inner_texts())
                assert page.locator("#scenario-content .faq-rulings").count() == 0
                continue
            assert rulings.count() == 1, (width, slug, rulings.all_inner_texts())
            assert expected in rulings.first.locator("h3").inner_text()
            source = rulings.first.locator(".faq-publication-source")
            assert source.locator(".rules-provenance-label").inner_text().strip() == "Sources:"
            assert "N5 FAQs" in source.inner_text() and "v0.1" in source.inner_text()
            assert source.locator("a").count() == 1
            assert page.locator(
                "#scenario-content .faq-rulings > .detail-source"
            ).count() == 0
            assert page.locator("#scenario-content .faq-rulings").is_visible()
            if slug == "supplies":
                assert "cannot enter Marker State" in rulings.first.inner_text()
                assert page.locator(
                    "#scenario-content .faq-rulings > h2"
                ).inner_text() == "FAQ clarifications"
                assert rulings.first.locator(".detail-source a").count() >= 1
                assert page.locator(
                    "#scenario-content .developer-only .faq-ruling"
                ).count() == 0
            else:
                assert "cannot enter Marker State" not in rulings.first.inner_text()
                note = rulings.first.locator(".faq-applicability-note")
                assert note.is_visible()
                assert "Annihilation only as a conservative reviewed choice" in note.inner_text()
                assert "not an official scenario assignment" in note.inner_text()
                assert rulings.first.locator(".faq-source-discrepancy").count() == 0
            assert page.evaluate(
                "document.documentElement.scrollWidth <= window.innerWidth + 1"
            ), (width, slug)
        page.goto(f"{ORIGIN}/equipment/hacking-device", wait_until="domcontentloaded")
        page.locator(".faq-rulings").wait_for(state="visible", timeout=60000)
        assert page.locator(".faq-applicability-note").count() == 0
        assert not errors, errors
        assert not failed_requests, failed_requests
    finally:
        page.close()


@pytest.mark.parametrize("width", [1440, 390])
def test_fireteam_faq_discloses_real_source_conflict_not_language_omission(
    scenario_app: Callable[..., Any], chrome: Any, width: int,
) -> None:
    """Selected English Haris ruling shows cited Spanish conflict in normal UI.

    The Spanish FT Master omission is compatible with the selected English
    answer and must not generate a false contradictory-source warning.
    """
    faq = next(
        document for _, document in load_curated_directory(ROOT / "data/curated")
        if document["collection"]["id"] == "n5-faq-v0.1"
    )
    records = {record["id"]: record for record in faq["records"]}
    conflicts = {
        identifier: record["facts"]["conflictingCitations"]
        for identifier, record in records.items()
        if record["facts"]["conflictingCitations"]
    }
    assert conflicts == {
        "faq-ruling:fireteam-type-after-member-loss": [
            {"sourceId": "n5-faq-v0.1-es-pdf", "page": 3},
        ],
    }
    page = chrome.new_page(viewport={"width": width, "height": 900})
    route_browser_page(page, scenario_app, ORIGIN)
    errors: list[str] = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    try:
        page.goto(f"{ORIGIN}/fireteams", wait_until="domcontentloaded")
        root = page.locator("#fireteam-faq .faq-rulings")
        root.wait_for(state="visible", timeout=30000)
        cards = root.locator(".faq-ruling")
        assert cards.count() == 3  # two general Fireteam and one bonus ruling

        # Verify the FAQ surface against its containing card in both modes.
        assert root.evaluate("""node => {
            const html = document.documentElement;
            const original = html.dataset.theme;
            const outer = node.closest('.fireteam-explorer');
            try {
                for (const mode of ['light', 'dark']) {
                    html.dataset.theme = mode;
                    const bounds = node.getBoundingClientRect();
                    const container = outer.getBoundingClientRect();
                    if (bounds.left - container.left < 8
                        || container.right - bounds.right < 8) return false;
                    for (const card of node.querySelectorAll('.faq-ruling')) {
                        const heading = card.querySelector('h3');
                        if (getComputedStyle(heading).backgroundColor !== 'rgba(0, 0, 0, 0)')
                            return false;
                        const warning = card.querySelector('.faq-source-discrepancy');
                        if (warning && getComputedStyle(warning).backgroundColor
                            === getComputedStyle(card).backgroundColor) return false;
                    }
                }
                return true;
            } finally {
                html.dataset.theme = original;
            }
        }""")

        def ruling_card(identifier: str) -> Any:
            question = records[identifier]["facts"]["question"]
            heading = root.locator(".faq-ruling h3").get_by_text(question, exact=True)
            heading.wait_for(state="visible", timeout=30000)
            return heading.locator("xpath=..")

        haris = ruling_card("faq-ruling:fireteam-type-after-member-loss")
        assert "three-member HARIS" in haris.locator(".detail-copy").inner_text()
        selected = haris.locator(".faq-publication-source")
        assert selected.locator(".rules-provenance-label").inner_text().strip() == "Sources:"
        assert "English v0.1" in selected.inner_text()
        assert "p. 3" in selected.inner_text()
        assert selected.locator("a").count() == 1
        assert root.locator(":scope > .detail-source").count() == 0

        warning = haris.locator("details.faq-source-discrepancy")
        assert warning.count() == 1
        summary = warning.locator("summary")
        assert summary.is_visible()
        assert "Source discrepancy" in summary.inner_text()
        assert not warning.evaluate("(node) => node.open")
        assert "▸" in summary.evaluate("node => getComputedStyle(node, '::before').content")
        summary.press("Enter")
        assert "▾" in summary.evaluate("node => getComputedStyle(node, '::before').content")
        assert warning.evaluate("(node) => node.open")
        explanation = warning.locator(".detail-source")
        assert explanation.is_visible()
        assert explanation.inner_text() == (
            records["faq-ruling:fireteam-type-after-member-loss"]["facts"]["selectionReason"]
            + " · " + explanation.locator("a").inner_text()
        )
        assert "three-to-two-member HARIS" in explanation.inner_text()
        assert "two-member HARIS loses one Trooper" in explanation.inner_text()
        assert "Spanish" in explanation.locator("a").inner_text()
        assert "p. 3" in explanation.locator("a").inner_text()
        assert explanation.locator("a").count() == 1
        summary.click()
        assert not warning.evaluate("(node) => node.open")

        required = ruling_card("faq-ruling:fireteam-required-member-lost")
        assert "FT Master Special Skill" in required.locator(".detail-copy").inner_text()
        assert required.locator(".faq-publication-source a").count() == 1
        assert required.locator(".faq-source-discrepancy").count() == 0
        assert root.locator(".faq-source-discrepancy").count() == 1
        assert not errors, errors
    finally:
        page.close()


# Each reviewed FAQ has at least one specific normal-player entry point. Keep
# the route/topic selection separate from curated topicIds so a removed route,
# missing frontend FAQ fetch or a no-longer-published catalog record fails.
FAQ_BROWSER_ROUTES = {
    "skills": (
        ("/skills/aerial", "skill:aerial", ("aerial-boost-no-silhouette-contact",)),
        ("/skills/bs-attack", "skill:bs-attack", (
            "bs-attack-roll-label-mods", "skill-declaration-target-position",
        )),
        ("/skills/camouflage", "skill:camouflage", (
            "camouflage-one-use-infiltration-failure",
        )),
        ("/skills/minelayer", "skill:minelayer", ("deployment-private-zoc-coherency",)),
        ("/skills/discover", "skill:discover", ("discover-fireteam-sd-bonuses",)),
        ("/skills/peripheral", "skill:peripheral", (
            "peripheral-controller-unable-to-declare",
        )),
        ("/skills/place-deployable", "skill:place-deployable", (
            "place-deployable-space-occupied",
        )),
        ("/skills/protheion", "skill:protheion", ("protheion-excess-saving-rolls",)),
        ("/skills/sixth-sense", "skill:sixth-sense", (
            "sixth-sense-msv1-zero-visibility",
        )),
        ("/skills/stealth", "skill:stealth", ("stealth-aro-multiple-activations",)),
        ("/skills/surprise-attack", "skill:surprise-attack", (
            "surprise-attack-multiple-users",
        )),
        ("/skills/climb", "skill:climb", ("vault-during-climb-and-jump",)),
    ),
    "catalogs": (
        ("/states/camouflaged", "state:camouflaged", (
            "camouflaged-marker-total-cover", "marker-automatic-skill-declarations",
        )),
        ("/hacking-programs/controlled-jump", "hacking-program:controlled-jump", (
            "controlled-jump-speedball",
        )),
        ("/equipment/deployable-cover", "equipment:deployable-cover", (
            "deployable-cover-no-placement",
        )),
        ("/traits/direct-template", "trait:direct-template", (
            "direct-template-secondary-target-los",
        )),
        ("/traits/deployable", "trait:deployable", (
            "fired-deployable-vertical-surface",
        )),
        ("/equipment/hacking-device", "equipment:hacking-device", (
            "hacking-device-firewall-disabled",
        )),
        ("/states/disconnected", "state:disconnected", (
            "null-state-marker-and-cautious-movement",
        )),
        ("/states/prone", "state:prone", (
            "prone-at-end-of-move-distance", "prone-movement-label",
        )),
    ),
    "rules": (
        ("/rules/coordinated-orders", "rule:coordinated-orders", (
            "coordinated-order-special-dice",
        )),
        ("/rules/deployment-phase", "rule:deployment-phase", (
            "deployment-phase-reposition-after-measurement",
        )),
        ("/fireteams", "rule:fireteam-general", (
            "fireteam-required-member-lost", "fireteam-type-after-member-loss",
        )),
    ),
    "scenarios": (
        ("/scenarios/annihilation?army_points=300", "scenario:annihilation", (
            "undeployed-ancillary-not-killed",
        )),
        ("/scenarios/supplies?army_points=300", "scenario:supplies", (
            "scenario-element-carrier-marker-state",
        )),
    ),
}


# Every additional authored topic association must have a real player-facing
# owner. Embedded rules share their normal Fireteams/Scenario surfaces rather
# than inventing duplicate standalone pages. The primary map above verifies one
# entry point per FAQ; this secondary map verifies the other 19 topic edges.
FAQ_ADDITIONAL_TOPIC_ROUTES = {
    "skills": (
        ("/skills/intuitive-attack", "skill:intuitive-attack", (
            "bs-attack-roll-label-mods",
        )),
        ("/skills/speculative-attack", "skill:speculative-attack", (
            "bs-attack-roll-label-mods",
        )),
        ("/skills/infiltration", "skill:infiltration", (
            "camouflage-one-use-infiltration-failure",
        )),
        ("/skills/request-speedball", "skill:request-speedball", (
            "controlled-jump-speedball",
        )),
        ("/skills/decoy", "skill:decoy", ("deployment-private-zoc-coherency",)),
        ("/skills/cautious-movement", "skill:cautious-movement", (
            "null-state-marker-and-cautious-movement",
        )),
        ("/skills/jump", "skill:jump", (
            "prone-movement-label", "vault-during-climb-and-jump",
        )),
        ("/skills/berserk", "skill:berserk", ("prone-movement-label",)),
        ("/skills/stealth", "skill:stealth", (
            "marker-automatic-skill-declarations",
        )),
    ),
    "catalogs": (
        ("/traits/boost", "trait:boost", ("aerial-boost-no-silhouette-contact",)),
        ("/rules/special-dice", "rule:special-dice", (
            "coordinated-order-special-dice",
        )),
        ("/states/holoecho", "state:holoecho", ("deployment-private-zoc-coherency",)),
        ("/states/isolated", "state:isolated", ("hacking-device-firewall-disabled",)),
        ("/states/unconscious", "state:unconscious", (
            "null-state-marker-and-cautious-movement",
        )),
        ("/equipment/multispectral-visor", "equipment:multispectral-visor", (
            "sixth-sense-msv1-zero-visibility",
        )),
    ),
    "embedded": (
        ("/fireteams", "rule:fireteam-level-bonuses", (
            "discover-fireteam-sd-bonuses",
        )),
        ("/scenarios/annihilation?army_points=300", "rule:scenario:killing", (
            "undeployed-ancillary-not-killed",
        )),
        ("/scenarios/supplies?army_points=300",
         "rule:scenario:carrying-supply-boxes", (
             "scenario-element-carrier-marker-state",
         )),
    ),
}


def test_faq_browser_routes_cover_every_published_topic_association() -> None:
    """Current FAQ topic links resolve to 42 player-facing owners, 48 edges."""
    faq = next(
        document for _, document in load_curated_directory(ROOT / "data/curated")
        if document["collection"]["id"] == "n5-faq-v0.1"
    )
    records = {row["id"].removeprefix("faq-ruling:"): row for row in faq["records"]}
    expected = {
        (topic, slug)
        for slug, record in records.items()
        for topic in record["facts"]["topicIds"]
    }
    routes = [
        entry
        for grouping in (FAQ_BROWSER_ROUTES, FAQ_ADDITIONAL_TOPIC_ROUTES)
        for group_routes in grouping.values()
        for entry in group_routes
    ]
    actual = [(topic, slug) for _, topic, slugs in routes for slug in slugs]
    assert len(records) == 29
    assert len(expected) == len(actual) == len(set(actual)) == 48
    assert {topic for topic, _ in expected} == {topic for topic, _ in actual}
    assert len({topic for topic, _ in expected}) == 42
    assert set(actual) == expected


@pytest.mark.parametrize("width", [1440, 390])
@pytest.mark.parametrize("group", tuple(FAQ_ADDITIONAL_TOPIC_ROUTES))
def test_every_additional_faq_topic_link_is_visible_from_its_normal_page(
    scenario_app: Callable[..., Any], chrome: Any, group: str, width: int,
) -> None:
    """The additional 19 topic edges render real FAQ cards, not just API links."""
    faq = next(
        document for _, document in load_curated_directory(ROOT / "data/curated")
        if document["collection"]["id"] == "n5-faq-v0.1"
    )
    records = {row["id"].removeprefix("faq-ruling:"): row for row in faq["records"]}
    page = chrome.new_page(viewport={"width": width, "height": 900})
    route_browser_page(page, scenario_app, ORIGIN)
    errors: list[str] = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    try:
        for path, topic, identifiers in FAQ_ADDITIONAL_TOPIC_ROUTES[group]:
            page.goto(f"{ORIGIN}{path}", wait_until="domcontentloaded")
            for identifier in identifiers:
                record = records[identifier]
                assert topic in record["facts"]["topicIds"], (path, identifier)
                heading = page.locator(".faq-rulings .faq-ruling h3").get_by_text(
                    record["facts"]["question"], exact=True,
                )
                heading.wait_for(state="visible", timeout=20000)
                assert heading.count() == 1, (path, identifier)
                card = heading.locator("xpath=..")
                assert record["facts"]["answer"] in card.inner_text()
                source = card.locator(".faq-publication-source")
                assert source.locator(".rules-provenance-label").inner_text().strip() == "Sources:"
                assert "English v0.1" in source.inner_text()
                assert f"p. {record['facts']['selectedCitation']['page']}" in (
                    source.inner_text()
                )
                assert source.locator("a").count() >= 1
            assert not errors, (path, errors)
    finally:
        page.close()


@pytest.mark.parametrize("width", [1440, 390])
@pytest.mark.parametrize("group", tuple(FAQ_BROWSER_ROUTES))
def test_every_published_faq_has_a_normal_browser_entry_point(
    scenario_app: Callable[..., Any], chrome: Any, group: str, width: int,
) -> None:
    """Full 29-ruling source -> API -> ordinary browser reachability gate.

    Source/version and selected scenario applicability are independently tested
    in test_faq_ruling_references.py. This verifies live, visible browser cards.
    """
    faq = next(
        document for _, document in load_curated_directory(ROOT / "data/curated")
        if document["collection"]["id"] == "n5-faq-v0.1"
    )
    records = {row["id"].removeprefix("faq-ruling:"): row for row in faq["records"]}
    routes = FAQ_BROWSER_ROUTES
    all_rulings = [
        ruling_id
        for group_routes in routes.values()
        for _, _, ids in group_routes
        for ruling_id in ids
    ]
    assert len(all_rulings) == len(set(all_rulings)) == 29
    assert set(all_rulings) == set(records)

    page = chrome.new_page(viewport={"width": width, "height": 900})
    route_browser_page(page, scenario_app, ORIGIN)
    errors: list[str] = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    try:
        for path, topic, identifiers in routes[group]:
            page.goto(f"{ORIGIN}{path}", wait_until="domcontentloaded")
            for identifier in identifiers:
                record = records[identifier]
                assert topic in record["facts"]["topicIds"], (path, identifier)
                heading = page.locator(".faq-rulings .faq-ruling h3").get_by_text(
                    record["facts"]["question"], exact=True,
                )
                heading.wait_for(state="visible", timeout=20000)
                assert heading.count() == 1, (path, identifier)
                card = heading.locator("xpath=..")
                assert record["facts"]["answer"] in card.inner_text()
                source = card.locator(".faq-publication-source")
                assert source.locator(".rules-provenance-label").inner_text().strip() == "Sources:"
                assert "English v0.1" in source.inner_text()
                assert f"p. {record['facts']['selectedCitation']['page']}" in source.inner_text()
                assert source.locator("a").count() >= 1
            assert not errors, (path, errors)
    finally:
        page.close()


# Release-only browser gate: unlike source-oriented tests, serve the
# actual tracked rules database paired with the tracked Army database.
@pytest.mark.skipif(
    os.environ.get("INFINITYDB_RELEASE_FAQ_PARITY") != "1",
    reason="Opt in after rebuilding the release-matched tracked databases",
)
@pytest.mark.parametrize("width", [1440, 390])
@pytest.mark.parametrize("group", tuple(FAQ_BROWSER_ROUTES))
def test_release_faq_primary_entry_points_use_tracked_database(
    release_scenario_app: Callable[..., Any], chrome: Any, group: str, width: int,
) -> None:
    test_every_published_faq_has_a_normal_browser_entry_point(
        release_scenario_app, chrome, group, width,
    )


@pytest.mark.skipif(
    os.environ.get("INFINITYDB_RELEASE_FAQ_PARITY") != "1",
    reason="Opt in after rebuilding the release-matched tracked databases",
)
@pytest.mark.parametrize("width", [1440, 390])
@pytest.mark.parametrize("group", tuple(FAQ_ADDITIONAL_TOPIC_ROUTES))
def test_release_faq_secondary_entry_points_use_tracked_database(
    release_scenario_app: Callable[..., Any], chrome: Any, group: str, width: int,
) -> None:
    test_every_additional_faq_topic_link_is_visible_from_its_normal_page(
        release_scenario_app, chrome, group, width,
    )


@pytest.mark.skipif(
    os.environ.get("INFINITYDB_RELEASE_FAQ_PARITY") != "1",
    reason="Opt in after rebuilding the release-matched tracked databases",
)
@pytest.mark.parametrize("width", [1440, 390])
def test_release_faq_haris_conflict_uses_tracked_database(
    release_scenario_app: Callable[..., Any], chrome: Any, width: int,
) -> None:
    test_fireteam_faq_discloses_real_source_conflict_not_language_omission(
        release_scenario_app, chrome, width,
    )
