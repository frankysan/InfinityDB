"""Shared browser page shell and packaged static-asset delivery."""

from __future__ import annotations

import json
import re
from collections.abc import Callable
from dataclasses import dataclass
from datetime import date
from functools import lru_cache
from hashlib import sha256
from html import escape
from http import HTTPStatus
from importlib.resources import files
from urllib.parse import parse_qs

from infinity_db import __display_version__, __version__
from infinity_db.application_domains import application_domain
from infinity_db.symbol_catalog import SymbolCatalog, SymbolCatalogError
from infinity_db.theme_palette import army_palette_stylesheet, palette_options
from infinity_db.web.release_notes import render_current_release_notes_html
from infinity_db.web.response import WebResponse
from infinity_db.web.routes import (
    AMMUNITION_PAGE_PATH,
    ARMY_SYMBOL_PATH,
    CHARACTERISTIC_SYMBOL_PATH,
    EQUIPMENT_PAGE_PATH,
    HACKING_PROGRAM_PAGE_PATH,
    LABEL_PAGE_PATH,
    ORDER_SYMBOL_PATH,
    PERIPHERAL_SYMBOL_PATH,
    RULE_PAGE_PATH,
    SCENARIO_PAGE_PATH,
    SKILL_PAGE_PATH,
    STATE_PAGE_PATH,
    TRAIT_PAGE_PATH,
    UNIT_PAGE_PATH,
    UNIT_SYMBOL_PATH,
    WEAPON_PAGE_PATH,
)

ASSETS = {
    "/static/version-check.js": ("version-check.js", "text/javascript; charset=utf-8"),
    "/static/styles.css": ("styles.css", "text/css; charset=utf-8"),
    "/static/foundation.css": ("foundation.css", "text/css; charset=utf-8"),
    "/static/themes/light.css": ("themes/light.css", "text/css; charset=utf-8"),
    "/static/themes/dark.css": ("themes/dark.css", "text/css; charset=utf-8"),
    "/static/themes/army.css": ("themes/army.css", "text/css; charset=utf-8"),
    "/static/components.css": ("components.css", "text/css; charset=utf-8"),
    "/static/page-overrides.css": ("page-overrides.css", "text/css; charset=utf-8"),
    "/static/units.js": ("units.js", "text/javascript; charset=utf-8"),
    "/static/share-state.js": ("share-state.js", "text/javascript; charset=utf-8"),
    "/static/armies.js": ("armies.js", "text/javascript; charset=utf-8"),
    "/static/deployed-objects.js": ("deployed-objects.js", "text/javascript; charset=utf-8"),
    "/static/api.js": ("api.js", "text/javascript; charset=utf-8"),
    "/static/api-transport.js": ("api-transport.js", "text/javascript; charset=utf-8"),
    "/static/unit-symbols.js": ("unit-symbols.js", "text/javascript; charset=utf-8"),
    "/static/unit-presentation.js": ("unit-presentation.js", "text/javascript; charset=utf-8"),
    "/static/view-components.js": ("view-components.js", "text/javascript; charset=utf-8"),
    "/static/unit.js": ("unit.js", "text/javascript; charset=utf-8"),
    "/static/unit-compare.js": ("unit-compare.js", "text/javascript; charset=utf-8"),
    "/static/snapshot-compare.js": ("snapshot-compare.js", "text/javascript; charset=utf-8"),
    "/static/component-gallery.js": ("component-gallery.js", "text/javascript; charset=utf-8"),
    "/static/preferences.js": ("preferences.js", "text/javascript; charset=utf-8"),
    "/static/theme-startup.js": ("theme-startup.js", "text/javascript; charset=utf-8"),
    "/static/theme.js": ("theme.js", "text/javascript; charset=utf-8"),
    "/static/settings.js": ("settings.js", "text/javascript; charset=utf-8"),
    "/static/distance.js": ("distance.js", "text/javascript; charset=utf-8"),
    "/static/navigation.js": ("navigation.js", "text/javascript; charset=utf-8"),
    "/static/page-navigation.js": ("page-navigation.js", "text/javascript; charset=utf-8"),
    "/static/page-footer-notice.js": ("page-footer-notice.js", "text/javascript; charset=utf-8"),
    "/static/feedback.js": ("feedback.js", "text/javascript; charset=utf-8"),
    "/static/themed-logo.js": ("themed-logo.js", "text/javascript; charset=utf-8"),
    "/static/skill-extras.js": ("skill-extras.js", "text/javascript; charset=utf-8"),
    "/static/orders-aros.js": ("orders-aros.js", "text/javascript; charset=utf-8"),
    "/static/fireteams.js": ("fireteams.js", "text/javascript; charset=utf-8"),
    "/static/catalog-list.js": ("catalog-list.js", "text/javascript; charset=utf-8"),
    "/static/catalog-search-state.js": (
        "catalog-search-state.js",
        "text/javascript; charset=utf-8",
    ),
    "/static/reference-catalog.js": (
        "reference-catalog.js",
        "text/javascript; charset=utf-8",
    ),
    "/static/restrictions-reference.js": (
        "restrictions-reference.js",
        "text/javascript; charset=utf-8",
    ),
    "/static/restrictions-page.js": (
        "restrictions-page.js",
        "text/javascript; charset=utf-8",
    ),
    "/static/restrictions-reference.json": (
        "restrictions-reference.json",
        "application/json; charset=utf-8",
    ),
    "/static/reference-detail.js": (
        "reference-detail.js",
        "text/javascript; charset=utf-8",
    ),
    "/static/skill.js": ("skill.js", "text/javascript; charset=utf-8"),
    "/static/variant-usage.js": ("variant-usage.js", "text/javascript; charset=utf-8"),
    "/static/unit-list.js": ("unit-list.js", "text/javascript; charset=utf-8"),
    "/static/unit-multiselect.js": ("unit-multiselect.js", "text/javascript; charset=utf-8"),
    "/static/catalog-detail.js": ("catalog-detail.js", "text/javascript; charset=utf-8"),
    "/static/weapon-footnotes.js": ("weapon-footnotes.js", "text/javascript; charset=utf-8"),
    "/static/faq-rulings.js": ("faq-rulings.js", "text/javascript; charset=utf-8"),
    "/static/search.js": ("search.js", "text/javascript; charset=utf-8"),
    "/static/live-search.js": ("live-search.js", "text/javascript; charset=utf-8"),
    "/static/scenarios.js": ("scenarios.js", "text/javascript; charset=utf-8"),
    "/static/scenario.js": ("scenario.js", "text/javascript; charset=utf-8"),
    "/static/scenario-setup.js": ("scenario-setup.js", "text/javascript; charset=utf-8"),
    "/static/scenario-objectives.js": ("scenario-objectives.js", "text/javascript; charset=utf-8"),
    "/static/glossary.js": ("glossary.js", "text/javascript; charset=utf-8"),
    "/static/hacking-program-detail.js": (
        "hacking-program-detail.js",
        "text/javascript; charset=utf-8",
    ),
    "/static/maintained-text.js": ("maintained-text.js", "text/javascript; charset=utf-8"),
    "/static/silhouette-diagrams.js": (
        "silhouette-diagrams.js",
        "text/javascript; charset=utf-8",
    ),
    "/static/rules-reference.js": ("rules-reference.js", "text/javascript; charset=utf-8"),
    "/static/ammunition-facts.js": ("ammunition-facts.js", "text/javascript; charset=utf-8"),
    "/static/immunity-cases.js": ("immunity-cases.js", "text/javascript; charset=utf-8"),
    "/static/skill-categories.js": ("skill-categories.js", "text/javascript; charset=utf-8"),
    "/static/silhouettes/silhouette-1.svg": ("silhouettes/silhouette-1.svg", "image/svg+xml"),
    "/static/silhouettes/silhouette-2.svg": ("silhouettes/silhouette-2.svg", "image/svg+xml"),
    "/static/silhouettes/silhouette-3.svg": ("silhouettes/silhouette-3.svg", "image/svg+xml"),
    "/static/silhouettes/silhouette-4.svg": ("silhouettes/silhouette-4.svg", "image/svg+xml"),
    "/static/silhouettes/silhouette-5.svg": ("silhouettes/silhouette-5.svg", "image/svg+xml"),
    "/static/silhouettes/silhouette-6.svg": ("silhouettes/silhouette-6.svg", "image/svg+xml"),
    "/static/silhouettes/silhouette-7.svg": ("silhouettes/silhouette-7.svg", "image/svg+xml"),
    "/static/silhouettes/silhouette-8.svg": ("silhouettes/silhouette-8.svg", "image/svg+xml"),
    "/static/infinitydb-logo.svg": ("infinitydb-logo.svg", "image/svg+xml"),
    "/static/favicon.svg": ("favicon.svg", "image/svg+xml"),
    "/static/favicon-32.png": ("favicon-32.png", "image/png"),
    "/static/apple-touch-icon.png": ("apple-touch-icon.png", "image/png"),
    "/static/fonts/Audiowide/Audiowide-Regular.woff2": (
        "fonts/Audiowide/Audiowide-Regular.woff2",
        "font/woff2",
    ),
    "/static/fonts/Oxanium/Oxanium-Variable.woff2": (
        "fonts/Oxanium/Oxanium-Variable.woff2",
        "font/woff2",
    ),
    "/static/fonts/IBM_Plex_Sans/IBMPlexSans-Variable.woff2": (
        "fonts/IBM_Plex_Sans/IBMPlexSans-Variable.woff2",
        "font/woff2",
    ),
    "/static/fonts/IBM_Plex_Sans/IBMPlexSans-Italic-Variable.woff2": (
        "fonts/IBM_Plex_Sans/IBMPlexSans-Italic-Variable.woff2",
        "font/woff2",
    ),
    "/static/fonts/IBM_Plex_Sans_Condensed/IBMPlexSansCondensed-Regular.woff2": (
        "fonts/IBM_Plex_Sans_Condensed/IBMPlexSansCondensed-Regular.woff2",
        "font/woff2",
    ),
    "/static/fonts/IBM_Plex_Sans_Condensed/IBMPlexSansCondensed-Medium.woff2": (
        "fonts/IBM_Plex_Sans_Condensed/IBMPlexSansCondensed-Medium.woff2",
        "font/woff2",
    ),
    "/static/fonts/IBM_Plex_Sans_Condensed/IBMPlexSansCondensed-SemiBold.woff2": (
        "fonts/IBM_Plex_Sans_Condensed/IBMPlexSansCondensed-SemiBold.woff2",
        "font/woff2",
    ),
    "/static/fonts/IBM_Plex_Sans_Condensed/IBMPlexSansCondensed-Bold.woff2": (
        "fonts/IBM_Plex_Sans_Condensed/IBMPlexSansCondensed-Bold.woff2",
        "font/woff2",
    ),
    "/static/fonts/IBM_Plex_Mono/IBMPlexMono-Regular.woff2": (
        "fonts/IBM_Plex_Mono/IBMPlexMono-Regular.woff2",
        "font/woff2",
    ),
}

_STATIC_URL = re.compile(
    r'\b(?:src|href)=(?P<quote>["\'])(?P<path>/static/[^"\']+)(?P=quote)'
)
_MODULE_IMPORT_URL = re.compile(
    r'(?P<prefix>\bfrom\s+|\bimport\s*\(\s*)(?P<quote>["\'])'
    r'(?P<path>\./[^"\']+\.js)(?P=quote)'
)
STYLESHEET_PARTS = (
    "foundation.css",
    "themes/light.css",
    "themes/dark.css",
    "themes/army.css",
    "components.css",
    "page-overrides.css",
)
_STATIC_REVISION_FILES = tuple(sorted(
    filename for filename, _ in ASSETS.values() if not filename.endswith(".json")
))
_LEGACY_STATIC_ASSET_ALIASES = {
    "/static/app.js": "/static/units.js",
    "/favicon.ico": "/static/favicon-32.png",
}


@dataclass(frozen=True, slots=True)
class PageSpec:
    filename: str
    breadcrumbs: tuple[tuple[str, str | None], ...]
    catalog_tag: str
    active_page: str | None = None
    template_values: tuple[tuple[str, str], ...] = ()
    body_renderer: Callable[[], str] | None = None


def _reference_page_values(
    domain_slug: str,
    *,
    intro: str,
    meta_description: str,
    detail_meta_description: str,
    summary_heading: str = "Definition",
) -> tuple[tuple[str, str], ...]:
    domain = application_domain(domain_slug)
    return (
        ("DOMAIN_SLUG", domain.slug),
        ("DOMAIN_TITLE", domain.plural_name),
        ("DOMAIN_SINGULAR", domain.singular_name),
        ("DOMAIN_SINGULAR_LOWER", domain.singular_name.lower()),
        ("DOMAIN_PLURAL_LOWER", domain.plural_name.lower()),
        ("INTRO_COPY", intro),
        ("META_DESCRIPTION", meta_description),
        ("DETAIL_META_DESCRIPTION", detail_meta_description),
        ("SUMMARY_HEADING", summary_heading),
    )


_FIXED_PAGES = {
    "/": PageSpec(
        "index.html",
        (("InfinityDB", None), ("Home", None)),
        "Player reference",
    ),
    "/armies": PageSpec(
        "armies.html",
        (("InfinityDB", "/"), ("Armies", None)),
        "Army overview",
        "armies",
    ),
    "/units": PageSpec(
        "units.html",
        (("InfinityDB", "/"), ("Units", None)),
        "Units",
        "units",
    ),
    "/unit-compare": PageSpec(
        "unit-compare.html",
        (("InfinityDB", "/"), ("Unit comparison", None)),
        "Unit comparison",
        "unit-compare",
    ),
    "/search": PageSpec(
        "search.html",
        (("InfinityDB", "/"), ("Search", None)),
        "Global search",
    ),
    "/glossary": PageSpec(
        "glossary.html",
        (("InfinityDB", "/"), ("Glossary", None)),
        "Rules reference",
        "glossary",
    ),
    "/fireteams": PageSpec(
        "fireteams.html",
        (("InfinityDB", "/"), ("Fireteams", None)),
        "Fireteam charts",
        "fireteams",
    ),
    "/skill-extras": PageSpec(
        "skill-extras.html",
        (("InfinityDB", "/"), ("Skills", "/skills"), ("Skill modifiers", None)),
        "Reference data",
        "skills",
    ),
    "/orders-aros": PageSpec(
        "orders-aros.html",
        (("InfinityDB", "/"), ("Skills", "/skills"), ("Orders & AROs", None)),
        "Rules reference",
        "orders-aros",
    ),
    "/skills": PageSpec(
        "skills.html",
        (("InfinityDB", "/"), ("Skills", None)),
        "Rules reference",
        "skills",
    ),
    "/equipment": PageSpec(
        "equipment.html",
        (("InfinityDB", "/"), ("Equipment", None)),
        "Rules reference",
        "equipment",
    ),
    "/weapons": PageSpec(
        "weapons.html",
        (("InfinityDB", "/"), ("Weapons", None)),
        "Rules reference",
        "weapons",
    ),
    "/deployed-objects": PageSpec(
        "deployed-objects.html",
        (("InfinityDB", "/"), ("Weapons", "/weapons"), ("Deployed objects", None)),
        "Rules reference",
        "weapons",
    ),
    "/traits": PageSpec(
        "traits.html",
        (("InfinityDB", "/"), ("Traits", None)),
        "Rules reference",
        "traits",
    ),
    "/states": PageSpec(
        "states.html",
        (("InfinityDB", "/"), ("States", None)),
        "Rules reference",
        "states",
    ),
    "/hacking-programs": PageSpec(
        "hacking-programs.html",
        (("InfinityDB", "/"), ("Hacking Programs", None)),
        "Rules reference",
        "hacking-programs",
    ),
    "/ammunition": PageSpec(
        "reference-catalog.html",
        (("InfinityDB", "/"), ("Ammunition", None)),
        "Rules reference",
        "ammunition",
        _reference_page_values(
            "ammunition",
            intro="Browse the current N5.3 Ammunition types and their core rules effects.",
            meta_description="Browse Infinity N5.3 Ammunition types and concise rules references.",
            detail_meta_description="View Infinity N5.3 Ammunition rules details.",
            summary_heading="Rules reference",
        ),
    ),
    "/labels": PageSpec(
        "reference-catalog.html",
        (("InfinityDB", "/"), ("Labels", None)),
        "Rules reference",
        "labels",
        _reference_page_values(
            "labels",
            intro=(
                "Browse Labels used to classify Skills, Equipment, and rules effects."
            ),
            meta_description="Browse Infinity rules Labels and their definitions.",
            detail_meta_description="View the definition of an Infinity rules Label.",
        ),
    ),
    "/rules": PageSpec(
        "reference-catalog.html",
        (("InfinityDB", "/"), ("General Rules", None)),
        "Rules reference",
        "rules",
        _reference_page_values(
            "rules",
            intro=(
                "Browse core N5 rules that apply across the game."
            ),
            meta_description=(
                "Browse core Infinity N5 General Rules."
            ),
            detail_meta_description="View an Infinity N5 General Rules reference.",
            summary_heading="Rules reference",
        ),
    ),
    "/rules/restrictions": PageSpec(
        "restrictions.html",
        (
            ("InfinityDB", "/"),
            ("General Rules", "/rules"),
            ("Restrictions chart", None),
        ),
        "Rules reference",
        "rules",
    ),
    "/scenarios": PageSpec(
        "scenarios.html",
        (("InfinityDB", "/"), ("Scenarios", None)),
        "Scenario reference",
        "scenarios",
    ),
    "/component-gallery": PageSpec(
        "component-gallery.html",
        (("InfinityDB", "/"), ("Component gallery", None)),
        "Developer tools",
        "component-gallery",
    ),
    "/snapshot-compare": PageSpec(
        "snapshot-compare.html",
        (("InfinityDB", "/"), ("Army snapshot comparison", None)),
        "Source review",
        "snapshot-compare",
    ),
    "/changes": PageSpec(
        "changes.html",
        (("InfinityDB", "/"), ("What's changed", None)),
        "Release history",
        "changes",
        body_renderer=render_current_release_notes_html,
    ),
    "/about": PageSpec(
        "about.html",
        (("InfinityDB", "/"), ("About", None)),
        "Player reference",
        "about",
    ),
}
_DETAIL_PAGES = (
    (
        UNIT_PAGE_PATH,
        PageSpec(
            "unit.html",
            (("InfinityDB", "/"), ("Units", "/units"), ("Details", None)),
            "Units",
            "units",
        ),
    ),
    (
        SKILL_PAGE_PATH,
        PageSpec(
            "skill.html",
            (("InfinityDB", "/"), ("Skills", "/skills"), ("Details", None)),
            "Rules reference",
            "skills",
        ),
    ),
    (
        EQUIPMENT_PAGE_PATH,
        PageSpec(
            "equipment-detail.html",
            (("InfinityDB", "/"), ("Equipment", "/equipment"), ("Details", None)),
            "Rules reference",
            "equipment",
        ),
    ),
    (
        WEAPON_PAGE_PATH,
        PageSpec(
            "weapons-detail.html",
            (("InfinityDB", "/"), ("Weapons", "/weapons"), ("Details", None)),
            "Rules reference",
            "weapons",
        ),
    ),
    (
        TRAIT_PAGE_PATH,
        PageSpec(
            "traits-detail.html",
            (("InfinityDB", "/"), ("Traits", "/traits"), ("Details", None)),
            "Rules reference",
            "traits",
        ),
    ),
    (
        STATE_PAGE_PATH,
        PageSpec(
            "states-detail.html",
            (("InfinityDB", "/"), ("States", "/states"), ("Details", None)),
            "Rules reference",
            "states",
        ),
    ),
    (
        AMMUNITION_PAGE_PATH,
        PageSpec(
            "reference-detail.html",
            (("InfinityDB", "/"), ("Ammunition", "/ammunition"), ("Details", None)),
            "Rules reference",
            "ammunition",
            _reference_page_values(
                "ammunition",
                intro="Browse the current N5.3 Ammunition types and their core rules effects.",
                meta_description=(
                    "Browse Infinity N5.3 Ammunition types and concise rules references."
                ),
                detail_meta_description="View Infinity N5.3 Ammunition rules details.",
                summary_heading="Rules reference",
            ),
        ),
    ),
    (
        LABEL_PAGE_PATH,
        PageSpec(
            "reference-detail.html",
            (("InfinityDB", "/"), ("Labels", "/labels"), ("Details", None)),
            "Rules reference",
            "labels",
            _reference_page_values(
                "labels",
                intro="Browse Labels used to classify Skills, Equipment, and rules effects.",
                meta_description="Browse Infinity rules Labels and their definitions.",
                detail_meta_description="View the definition of an Infinity rules Label.",
            ),
        ),
    ),
    (
        RULE_PAGE_PATH,
        PageSpec(
            "reference-detail.html",
            (("InfinityDB", "/"), ("General Rules", "/rules"), ("Details", None)),
            "Rules reference",
            "rules",
            _reference_page_values(
                "rules",
                intro=(
                    "Browse core N5 rules that apply across the game."
                ),
                meta_description=(
                    "Browse core Infinity N5 General Rules."
                ),
                detail_meta_description="View an Infinity N5 General Rules reference.",
                summary_heading="Rules reference",
            ),
        ),
    ),
    (
        SCENARIO_PAGE_PATH,
        PageSpec(
            "scenario.html",
            (("InfinityDB", "/"), ("Scenarios", "/scenarios"), ("Details", None)),
            "Scenario reference",
            "scenarios",
        ),
    ),
    (
        HACKING_PROGRAM_PAGE_PATH,
        PageSpec(
            "hacking-program-detail.html",
            (
                ("InfinityDB", "/"),
                ("Hacking Programs", "/hacking-programs"),
                ("Details", None),
            ),
            "Rules reference",
            "hacking-programs",
        ),
    ),
)


@lru_cache(maxsize=1)
def _packaged_static_hashes() -> dict[str, str]:
    """Hash immutable package assets once per process, without reading structured JSON."""
    static = files("infinity_db.web").joinpath("static")
    hashes = {
        name: sha256(
            army_palette_stylesheet() if name == "themes/army.css"
            else static.joinpath(*name.split("/")).read_bytes()
        ).hexdigest()
        for name in _STATIC_REVISION_FILES
    }

    def walk(directory, prefix: str) -> None:
        if not directory.is_dir():
            return
        for child in sorted(directory.iterdir(), key=lambda item: item.name):
            name = prefix + "/" + child.name
            if child.is_dir():
                walk(child, name)
            elif child.name.endswith(".svg"):
                hashes[name] = sha256(child.read_bytes()).hexdigest()

    for category in ("armies", "characteristics", "orders", "peripherals", "units"):
        walk(static.joinpath(category), category)
    return hashes


def static_asset_revision(symbols: SymbolCatalog) -> str:
    """Bind one selected mapping projection to verified, packaged graphical bytes."""
    hashes = _packaged_static_hashes()
    for path, expected in symbols.asset_hashes.items():
        if path not in hashes and symbols.path is not None:
            # Earlier Army schemas support reference-only installs without SVGs.
            # An embedded publication requires its complete, verified package.
            continue
        if hashes.get(path) != expected:
            raise SymbolCatalogError(f"Packaged symbol bytes differ or are missing: {path}")
    digest = sha256(symbols.revision.encode("ascii"))
    for name, value in sorted(hashes.items()):
        digest.update(name.encode("utf-8") + b"\0" + value.encode("ascii"))
    return digest.hexdigest()[:16]


def _version_static_urls(document: str, static_version: str) -> str:
    """Give page assets a content-derived immutable URL."""

    return _STATIC_URL.sub(
        lambda match: (
            f"{match.group(0)[:-1]}?v={static_version}{match.group('quote')}"
        ),
        document,
    )


def _composed_stylesheet() -> bytes:
    """Compose the stable stylesheet entry point from owned source layers."""

    static = files("infinity_db.web").joinpath("static")
    return b"".join(
        army_palette_stylesheet() if filename == "themes/army.css"
        else static.joinpath(filename).read_bytes()
        for filename in STYLESHEET_PARTS
    )


def _asset_cache_control(query: str, static_version: str) -> str:
    """Cache fingerprinted assets forever and imported modules briefly."""

    version = parse_qs(query).get("v")
    if version == [static_version]:
        return "public, max-age=31536000, immutable"
    return "public, max-age=300, stale-while-revalidate=600"


def _version_module_imports(source: str, static_version: str) -> str:
    """Keep an ES module and every relative dependency in the same release."""

    return _MODULE_IMPORT_URL.sub(
        lambda match: (
            f"{match.group('prefix')}{match.group('quote')}"
            f"{match.group('path')}?v={static_version}{match.group('quote')}"
        ),
        source,
    )


def _render_page(
    spec: PageSpec,
    *,
    source_data_changed_on: date | None,
    snapshot_downloaded_on: date | None,
    snapshot_revision: str,
    static_revision: str,
) -> bytes:
    """Render a page with the project-wide navigation and page shell."""

    static = files("infinity_db.web").joinpath("static")
    static_version = f"{__version__}-{static_revision}"
    navigation = static.joinpath("navigation.html").read_text(encoding="utf-8")
    navigation_markers = {
        "armies": "ARMIES_CURRENT",
        "units": "UNIT_EXPLORER_CURRENT",
        "unit-compare": "UNIT_COMPARE_CURRENT",
        "skills": "SKILLS_CURRENT",
        "orders-aros": "ORDERS_AROS_CURRENT",
        "equipment": "EQUIPMENT_CURRENT",
        "weapons": "WEAPONS_CURRENT",
        "traits": "TRAITS_CURRENT",
        "states": "STATES_CURRENT",
        "hacking-programs": "HACKING_PROGRAMS_CURRENT",
        "ammunition": "AMMUNITION_CURRENT",
        "labels": "LABELS_CURRENT",
        "rules": "RULES_CURRENT",
        "scenarios": "SCENARIOS_CURRENT",
        "skill-extras": "SKILL_EXTRAS_CURRENT",
        "fireteams": "FIRETEAMS_CURRENT",
        "glossary": "GLOSSARY_CURRENT",
        "changes": "CHANGES_CURRENT",
        "snapshot-compare": "SNAPSHOT_COMPARE_CURRENT",
        "component-gallery": "COMPONENT_GALLERY_CURRENT",
        "about": "ABOUT_CURRENT",
    }
    for page, marker_name in navigation_markers.items():
        navigation = navigation.replace(
            f"{{{{{marker_name}}}}}",
            ' aria-current="page"' if spec.active_page == page else "",
        )
    navigation = navigation.replace(
        "{{ARMY_DATA_DATES}}",
        (
            (
                '<p class="snapshot-date">Army data last changed '
                f'<time datetime="{source_data_changed_on.isoformat()}">'
                f"{source_data_changed_on:%B} {source_data_changed_on.day}, "
                f"{source_data_changed_on:%Y}"
                "</time></p>"
            )
            if source_data_changed_on
            else ""
        )
        + (
            '<p class="snapshot-date developer-only">Snapshot downloaded '
            f'<time datetime="{snapshot_downloaded_on.isoformat()}">'
            f"{snapshot_downloaded_on:%B} {snapshot_downloaded_on.day}, "
            f"{snapshot_downloaded_on:%Y}"
            "</time></p>"
            if snapshot_downloaded_on
            else ""
        ),
    )
    breadcrumb_markup = "".join(
        (
            f'<a href="{escape(href, quote=True)}">{escape(label)}</a>'
            if href
            else f"<strong>{escape(label)}</strong>"
        )
        + ('<span aria-hidden="true">/</span>' if index < len(spec.breadcrumbs) - 1 else "")
        for index, (label, href) in enumerate(spec.breadcrumbs)
    )
    page_header = (
        static.joinpath("page-header.html")
        .read_text(encoding="utf-8")
        .replace("{{BREADCRUMBS}}", breadcrumb_markup)
        .replace("{{CATALOG_TAG}}", escape(spec.catalog_tag))
    )
    page_footer = (
        static.joinpath("page-footer.html")
        .read_text(encoding="utf-8")
        .replace("{{VERSION}}", escape(__display_version__))
    )
    document = static.joinpath(spec.filename).read_text(encoding="utf-8")
    for key, value in spec.template_values:
        document = document.replace(f"{{{{{key}}}}}", escape(value, quote=True))
    if spec.body_renderer is not None:
        document = document.replace("{{PAGE_CONTENT}}", spec.body_renderer())
    return _version_static_urls(
        document.replace(
            '<html lang="en">',
            f'<html lang="en" data-app-version="{__version__}" '
            f'data-static-version="{static_version}" '
            f'data-static-revision="{static_revision}" '
            f'data-snapshot-revision="{snapshot_revision}" '
            f'data-theme-options="{escape(json.dumps(palette_options()), quote=True)}">',
        )
        .replace(
            '<meta charset="utf-8">',
            (
                '<meta charset="utf-8">'
                '<link rel="icon" href="/static/favicon-32.png" '
                'type="image/png" sizes="32x32">'
                '<link rel="icon" href="/static/favicon.svg" '
                'type="image/svg+xml" sizes="any">'
                '<link rel="apple-touch-icon" '
                'href="/static/apple-touch-icon.png" sizes="180x180">'
                '<script src="/static/theme-startup.js"></script>'
                '<script type="module" src="/static/settings.js"></script>'
            ),
        )
        .replace(
            "</head>",
            (
                '<script type="module" '
                f'src="/static/version-check.js?v={static_version}"></script>'
                "</head>"
            ),
        )
        .replace("<!-- navigation -->", navigation)
        .replace("<!-- page-header -->", page_header)
        .replace("<!-- page-footer -->", page_footer),
        static_version,
    ).encode("utf-8")


class PresentationHandler:
    """Serve browser documents, their shared shell, and packaged static assets."""

    def __init__(
        self,
        *,
        source_data_changed_on: date | None,
        snapshot_downloaded_on: date | None,
        snapshot_revision: str,
        static_revision: str,
    ) -> None:
        self.source_data_changed_on = source_data_changed_on
        self.snapshot_downloaded_on = snapshot_downloaded_on
        self.snapshot_revision = snapshot_revision
        self.static_revision = static_revision
        self.static_version = f"{__version__}-{static_revision}"

    def _page_response(self, spec: PageSpec) -> WebResponse:
        return WebResponse(
            body=_render_page(
                spec,
                source_data_changed_on=self.source_data_changed_on,
                snapshot_downloaded_on=self.snapshot_downloaded_on,
                snapshot_revision=self.snapshot_revision,
                static_revision=self.static_revision,
            ),
            content_type="text/html; charset=utf-8",
        )

    def handle(self, path: str, query: str) -> WebResponse | None:
        """Return a presentation response, or None when this handler does not own the path."""

        if spec := _FIXED_PAGES.get(path):
            return self._page_response(spec)

        asset_path = _LEGACY_STATIC_ASSET_ALIASES.get(path, path)
        if asset_path in ASSETS:
            filename, content_type = ASSETS[asset_path]
            if asset_path == "/static/styles.css":
                body = _composed_stylesheet()
            elif asset_path == "/static/themes/army.css":
                body = army_palette_stylesheet()
            else:
                body = files("infinity_db.web").joinpath(
                    "static", *filename.split("/")
                ).read_bytes()
            version = parse_qs(query).get("v")
            if filename.endswith(".js") and version == [self.static_version]:
                body = _version_module_imports(
                    body.decode("utf-8"), self.static_version,
                ).encode("utf-8")
            return WebResponse(
                body=body,
                content_type=content_type,
                cache_control=_asset_cache_control(
                    "" if filename.endswith(".json") else query, self.static_version,
                ),
            )

        symbol = self._symbol_response(path, query)
        if symbol is not None:
            return symbol

        for pattern, spec in _DETAIL_PAGES:
            if pattern.fullmatch(path):
                return self._page_response(spec)
        return None

    def _symbol_response(self, path: str, query: str) -> WebResponse | None:
        asset = None
        if ARMY_SYMBOL_PATH.fullmatch(path):
            filename = path.removeprefix("/static/armies/")
            asset = files("infinity_db.web").joinpath("static", "armies", filename)
        elif PERIPHERAL_SYMBOL_PATH.fullmatch(path):
            filename = path.removeprefix("/static/peripherals/")
            asset = files("infinity_db.web").joinpath(
                "static", "peripherals", filename
            )
        elif UNIT_SYMBOL_PATH.fullmatch(path):
            filename = path.removeprefix("/static/units/")
            asset = files("infinity_db.web").joinpath("static", "units", filename)
        elif match := ORDER_SYMBOL_PATH.fullmatch(path):
            asset = files("infinity_db.web").joinpath(
                "static", "orders", f"{match.group(1)}.svg"
            )
        elif match := CHARACTERISTIC_SYMBOL_PATH.fullmatch(path):
            asset = files("infinity_db.web").joinpath(
                "static", "characteristics", f"{match.group(1)}.svg"
            )
        else:
            return None

        if not asset.is_file():
            return WebResponse.json({"error": "Resource not found"}, status=HTTPStatus.NOT_FOUND)
        return WebResponse(
            body=asset.read_bytes(),
            content_type="image/svg+xml",
            cache_control=_asset_cache_control(query, self.static_version),
        )
