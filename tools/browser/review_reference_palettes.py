"""Capture a bounded visual review of the shipped faction palettes and rule hierarchy."""
from __future__ import annotations

import argparse
import importlib
from pathlib import Path

from infinity_db.theme_palette import palette_options
from infinity_db.web import create_app_from_database_set
from tools.browser_wsgi_transport import route_browser_page

ORIGIN = "http://infinitydb-browser.test"
ROOT = Path(__file__).resolve().parents[2]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument(
        "--case", action="append",
        choices=(
            "dodge", "dodge-comparisons", "immunity", "fireteams", "domination", "zeros",
            "casevac", "civevac", "activate-antenna", "domination-skill", "medikit",
            "multi-rifle", "monofilament-mine", "plasma-sniper-rifle", "k1-combi-rifle",
            "viral-tactical-bow", "plasma-carbine", "feuerbach", "ap-exp-cc-weapon",
            "component-gallery", "component-gallery-typography", "component-gallery-tables",
            "component-gallery-fixed-tables",
            "component-gallery-definition", "weapon-sections",
            "component-gallery-cards", "component-gallery-surfaces",
            "component-gallery-controls", "army-catalog",
            "scenario-catalog", "scenario-config", "unit-comparison-controls",
            "fireteam-reference-table", "fireteam-member-table", "unit-comparison",
            "fireteam-member-table-developer",
            "component-gallery-supplementary", "release-disclosure", "profile-notation",
            "scenario-map-note", "fireteam-filter", "scenario-filter",
            "component-gallery-profiles", "unit-general-profile", "unit-army-heading",
            "component-gallery-facts", "scenario-setup", "its-catalog",
            "scenario-objectives", "scenario-rules", "scenario-sources", "scenario-its-rules",
            "scenario-its-general", "scenario-its-contexts", "scenario-its-extra",
            "scenario-skills", "scenario-objectives-immediate", "scenario-objectives-shared",
            "scenario-objectives-selection", "scenario-compare-core", "scenario-compare-its",
            "landing-index", "skill-catalog", "glossary-list", "search-list",
            "deployed-catalog", "component-gallery-lists",
            "component-gallery-stack", "fireteam-card", "snapshot-input",
            "component-gallery-inset", "orders-aros", "restrictions", "faq-warning",
            "orders-aros-scenario", "unit-explorer",
        ),
    )
    parser.add_argument(
        "--palette", action="append", choices=[item["value"] for item in palette_options()],
    )
    parser.add_argument("--tag-previews", action="store_true")
    parser.add_argument("--width", action="append", type=int, choices=(320, 390, 600, 601, 1440))
    args = parser.parse_args()
    output = args.output.resolve()
    if not output.is_relative_to(ROOT / "local/validation"):
        raise ValueError("Use a new local/validation output directory")
    output.mkdir(parents=True, exist_ok=False)
    app = create_app_from_database_set(ROOT / "data/generated")
    sync_playwright = importlib.import_module("playwright.sync_api").sync_playwright

    palettes = args.palette or [item["value"] for item in palette_options()]
    cases = [
        ("/skills/dodge", "#rule-skill-dodge", "dodge"),
        ("/skills/dodge", ".rule-comparison-grid", "dodge-comparisons"),
        ("/skills/immunity", '[data-provenance="reviewed-explanation"]', "immunity"),
        ("/fireteams", '[data-provenance="source-discrepancy"]', "fireteams"),
        ("/scenarios/domination?army_points=350", '[data-provenance="source-uncertainty"]',
         "domination"),
        ("/units/401?army_id=503", ".army-profile[open]", "zeros"),
    ]
    if args.case:
        cases += [
            (f"/skills/{slug}", ".scenario-skill-variants", name)
            for slug, name in (
                ("casevac", "casevac"), ("civevac", "civevac"),
                ("scenario-activate-antenna", "activate-antenna"),
            )
        ]
        cases += [
            ("/scenarios/domination?army_points=350", ".scenario-rules .skill-card",
             "domination-skill"),
            ("/equipment/medikit", "#rule-equipment-medikit .skill-card", "medikit"),
        ]
        cases += [
            (f"/weapons/{slug}", ".weapon-card", slug)
            for slug in ("multi-rifle", "monofilament-mine", "plasma-sniper-rifle",
                         "k1-combi-rifle", "viral-tactical-bow", "plasma-carbine", "feuerbach",
                         "ap-exp-cc-weapon")
        ]
        cases.append(("/component-gallery", "#gallery-tags", "component-gallery"))
        cases.append((
            "/component-gallery", '[aria-labelledby="gallery-type-heading"]',
            "component-gallery-typography",
        ))
        cases.append(("/units", "#pagination-top:not([hidden])", "unit-explorer"))
        cases.append((
            "/component-gallery", "#gallery-stacked-statistics", "component-gallery-tables",
        ))
        cases += [
            ("/component-gallery", "#gallery-inset-panel", "component-gallery-inset"),
            ("/orders-aros?scenario=domination", ".orders-aros-controls", "orders-aros"),
            ("/orders-aros?scenario=domination", "#scenario-matrix", "orders-aros-scenario"),
            ("/rules/restrictions", "#restrictions", "restrictions"),
            ("/fireteams", ".faq-source-discrepancy", "faq-warning"),
            ("/component-gallery", "#gallery-section-stack", "component-gallery-stack"),
            ("/fireteams?army=military-orders", ".fireteam-card", "fireteam-card"),
            ("/snapshot-compare", "#snapshot-report", "snapshot-input"),
            ("/", ".landing-link-grid", "landing-index"),
            ("/skills", "#catalog-table-container", "skill-catalog"),
            ("/glossary?q=dodge", "#glossary-list", "glossary-list"),
            ("/search?q=dodge", "#search-list", "search-list"),
            ("/deployed-objects", ".deployed-object-entry", "deployed-catalog"),
            ("/component-gallery", "#gallery-divided-list", "component-gallery-lists"),
            ("/component-gallery", "#gallery-profile-layout", "component-gallery-profiles"),
            ("/component-gallery", "#gallery-fact-list", "component-gallery-facts"),
            ("/scenarios/domination?army_points=350", ".scenario-setup-card", "scenario-setup"),
            ("/scenarios/domination?army_points=350", ".scenario-objective-grid",
             "scenario-objectives"),
            ("/scenarios/critical-intervention?collection=its-18&army_points=300",
             ".scenario-objective-grid", "scenario-objectives-immediate"),
            ("/scenarios/annihilation?army_points=300",
             ".scenario-objective-grid", "scenario-objectives-shared"),
            ("/scenarios/double-bind?collection=its-18&army_points=300",
             ".scenario-objective-sets", "scenario-objectives-selection"),
            ("/scenarios/annihilation?army_points=300",
             ".catalog-comparisons", "scenario-compare-core"),
            ("/scenarios/supplies?collection=its-16&army_points=300",
             ".catalog-comparisons", "scenario-compare-its"),
            ("/scenarios/supplies?army_points=300", ".scenario-rules", "scenario-rules"),
            ("/scenarios/supplies?army_points=300", ".scenario-skills", "scenario-skills"),
            ("/scenarios/domination?army_points=350", ".scenario-citations", "scenario-sources"),
            ("/scenarios/evacuation?collection=its-18&army_points=300",
             "#scenario-season-rules", "scenario-its-rules"),
            ("/scenarios/evacuation?collection=its-18&army_points=300",
             '[data-season-context="season"]', "scenario-its-general"),
            ("/scenarios/evacuation?collection=its-18&army_points=300",
             '[data-season-context="official-tournament"]', "scenario-its-contexts"),
            ("/scenarios/evacuation?collection=its-18&army_points=300",
             '[data-season-context="team-ops-extra"]', "scenario-its-extra"),
            ("/scenarios?collection=its-18", ".scenario-catalog-group", "its-catalog"),
            ("/units/401?army_id=503", ".general-profile", "unit-general-profile"),
            ("/units/401?army_id=503", ".unit-army-profile[open] > summary", "unit-army-heading"),
            ("/component-gallery", "#gallery-supplementary", "component-gallery-supplementary"),
            ("/changes", ".changes-details", "release-disclosure"),
            ("/units/401?army_id=503", "#profile-notation-help", "profile-notation"),
            ("/scenarios/domination?army_points=350", ".scenario-map-placement-note",
             "scenario-map-note"),
            ("/fireteams", ".fireteam-filters", "fireteam-filter"),
            ("/scenarios", ".scenario-collection-controls", "scenario-filter"),
            ("/component-gallery", '[aria-labelledby="gallery-surface-heading"]',
             "component-gallery-surfaces"),
            ("/component-gallery", "#gallery-catalog-cards", "component-gallery-cards"),
            ("/component-gallery", "#gallery-paired-fields", "component-gallery-controls"),
            ("/armies", ".army-overview-card", "army-catalog"),
            ("/scenarios", ".scenario-card", "scenario-catalog"),
            ("/scenarios/domination?army_points=350", "#scenario-config", "scenario-config"),
            ("/unit-compare?left=198&right=300", "#comparison-selectors",
             "unit-comparison-controls"),
            ("/component-gallery", "#gallery-definition .rule-comparison-grid",
             "component-gallery-definition"),
            ("/weapons/plasma-carbine", ".weapon-sources", "weapon-sections"),
            ("/component-gallery", "#gallery-fixed-comparison", "component-gallery-fixed-tables"),
            ("/fireteams", ".fireteam-reference-table", "fireteam-reference-table"),
            ("/fireteams?army=military-orders", ".fireteam-member-table thead",
             "fireteam-member-table"),
            ("/fireteams?army=military-orders", ".fireteam-member-table thead",
             "fireteam-member-table-developer"),
            ("/unit-compare?left=198&right=300", ".comparison-table thead", "unit-comparison"),
        ]
        cases = [case for case in cases if case[2] in args.case]
    with sync_playwright() as driver:
        browser = driver.chromium.launch()
        try:
            for width in (args.width or (1440, 390)):
                page = browser.new_page(viewport={"width": width, "height": 900})
                route_browser_page(page, app, ORIGIN)
                errors: list[str] = []
                page.on("pageerror", lambda error, errors=errors: errors.append(str(error)))
                page.add_init_script(
                    "localStorage.setItem('infinitydb-accuracy-notice-collapsed-until',"
                    "String(Date.now() + 3600000));"
                )
                for path, selector, name in cases:
                    page.goto(ORIGIN + path, wait_until="domcontentloaded")
                    developer = (
                        name.startswith("component-gallery") or name.endswith("-developer")
                        or path.startswith("/orders-aros")
                    )
                    page.locator("#developer-mode-toggle").evaluate(
                        """(node, enabled) => {
                          if (node.checked !== enabled) {
                            node.checked = enabled;
                            node.dispatchEvent(new Event('change'));
                          }
                        }""", developer,
                    )
                    if name in {
                        "scenario-its-general", "scenario-its-contexts", "scenario-its-extra",
                    }:
                        season = page.locator("#scenario-season-rules")
                        season.locator(":scope > summary").click()
                    target = page.locator(selector).first
                    target.wait_for(state="visible", timeout=30000)
                    if name == "scenario-its-extra":
                        target.locator(":scope > summary").click()
                        target.get_by_role(
                            "heading", name="Contextual policies", exact=True,
                        ).wait_for(state="visible", timeout=30000)
                    if name == "unit-explorer":
                        assert page.locator("#results-summary").get_attribute("role") == "status"
                        assert " of " in page.locator("#results-summary").inner_text()
                        assert page.locator(".results-toolbar").count() == 0
                    if name == "unit-general-profile":
                        label = page.locator(".general-profile .general-item-label").first
                        padding = label.evaluate("(node) => getComputedStyle(node).paddingLeft")
                        assert padding == ("16px" if width <= 400 else "46px"), (width, padding)
                    if name == "profile-notation":
                        target.locator("summary").click()
                        grid = target.locator(".profile-help-grid")
                        grid.wait_for(state="visible")
                        columns = grid.evaluate(
                            "(node) => getComputedStyle(node).gridTemplateColumns.split(' ').length"
                        )
                        assert columns == (1 if width <= 600 else 2), (width, columns)
                        assert target.locator(".profile-help-summary-hint").is_visible() == (
                            width > 600
                        )
                    if name in {"dodge", "medikit", "domination-skill"}:
                        margin = target.evaluate(
                            """(node) => getComputedStyle(
                                node.closest(".skill-reference-entry") || node
                            ).scrollMarginTop"""
                        )
                        assert float(margin.removesuffix("px")) > 0, (name, width, margin)
                    for palette in palettes:
                        for mode in ("light", "dark"):
                            page.evaluate(
                                """([palette, mode]) => {
                                  for (const [selector, value] of [
                                    ["#theme-palette-selector", palette],
                                    ["#theme-selector", mode],
                                  ]) {
                                    const select = document.querySelector(selector);
                                    select.value = value;
                                    select.dispatchEvent(new Event("change", {bubbles: true}));
                                  }
                                }""",
                                [palette, mode],
                            )
                            assert page.evaluate(
                                "document.documentElement.scrollWidth <= innerWidth + 1"
                            ), (name, width, palette, mode)
                            if name == "domination":
                                page.wait_for_function(
                                    """([palette, mode]) => {
                                      const image = document.querySelector("img.scenario-map");
                                      if (!image?.complete || !image.naturalWidth) return false;
                                      const params = new URL(image.src).searchParams;
                                      return params.get("theme") === mode
                                        && (params.get("palette") || "infinitydb") === palette;
                                    }""",
                                    arg=[palette, mode],
                                )
                            if not args.palette and name != "immunity" and palette not in {
                                "infinitydb", "panoceania", "yu-jing", "combined-army",
                                "tohaa", "jsa",
                            }:
                                continue
                            page.evaluate("window.scrollTo(0,0)")
                            page.screenshot(
                                path=output / f"{name}-{width}-{palette}-{mode}.jpg",
                                type="jpeg", quality=65, animations="disabled",
                            )
                            if (
                                args.palette or name != "immunity"
                                or palette in {"infinitydb", "tohaa", "jsa"}
                            ):
                                target.scroll_into_view_if_needed()
                                page.screenshot(
                                    path=output / f"{name}-{width}-{palette}-{mode}-detail.jpg",
                                    type="jpeg", quality=65, animations="disabled",
                                )
                            if args.tag_previews:
                                for kind, badge_selector in (
                                    ("skill-type", ".skill-category-badge"),
                                    ("label", ".rule-tag--label"),
                                    ("trait", ".rule-tag--trait"),
                                    ("weapon-property", ".rule-tag--weapon-property"),
                                    ("ammunition", 'td[data-label="Ammunition"] a'),
                                ):
                                    badges = target.locator(badge_selector)
                                    if not badges.count():
                                        continue
                                    badge = badges.first
                                    badge.hover()
                                    tooltip = page.locator(
                                        "#" + badge.get_attribute("aria-describedby")
                                    )
                                    assert tooltip.is_visible(), (name, width, kind)
                                    page.screenshot(
                                        path=output / f"{name}-{width}-{palette}-{mode}-{kind}.jpg",
                                        type="jpeg", quality=80, animations="disabled",
                                    )
                                    page.mouse.move(0, 0)
                    print(
                        f"{name}: {width}px, {len(palettes) * 2} palette/mode combinations PASS",
                        flush=True,
                    )
                assert not errors, errors
                page.close()
        finally:
            browser.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
