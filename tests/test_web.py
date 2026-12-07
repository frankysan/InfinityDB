from __future__ import annotations

import copy
import importlib
import json
import re
import shutil
import sqlite3
import subprocess
import sys
from collections.abc import Callable, Iterator, Mapping
from pathlib import Path
from typing import Any
from unittest.mock import patch
from urllib.parse import urlencode, urlsplit
from wsgiref.util import setup_testing_defaults

import pytest

from infinity_army_data.merge import make_source, merge_sources
from infinity_army_data.normalize import normalize_master
from infinity_db import __display_version__, __version__
from infinity_db.army_overview import army_overview_out_of_catalog
from infinity_db.army_overview_copy import (
    ArmyOverviewCopyError,
    load_army_overview_copy,
    parse_army_overview_copy,
)
from infinity_db.curated import load_curated_directory
from infinity_db.database import Database, export_database
from infinity_db.database.publication import (
    PUBLISHED_CONTENT_SHA256_KEY,
    published_content_sha256,
)
from infinity_db.domain_references import rule_record_public_reference
from infinity_db.legacy_armies import load_legacy_armies
from infinity_db.rules_database import RulesDatabase, export_rules_database
from infinity_db.symbol_catalog import SymbolCatalog
from infinity_db.web import create_app, create_app_from_database_set
from infinity_db.web.app import Application
from infinity_db.web.presentation import static_asset_revision
from tools.browser.verify_general_rules_browser import source_rules

STATIC_ASSET_REVISION = static_asset_revision(SymbolCatalog())
STATIC_ASSET_VERSION = f"{__version__}-{STATIC_ASSET_REVISION}"


def _refresh_published_content_checksum(path: Path) -> None:
    """Refresh build-integrity metadata after intentional fixture mutation."""

    with sqlite3.connect(path) as connection:
        checksum = published_content_sha256(connection)
        connection.execute(
            "UPDATE __infinity_metadata SET value = ? WHERE key = ?",
            (json.dumps(checksum), PUBLISHED_CONTENT_SHA256_KEY),
        )


def request(
    app: Callable,
    path: str,
    *,
    query: str = "",
    method: str = "GET",
    request_headers: Mapping[str, str] | None = None,
) -> tuple[int, dict[str, str], bytes]:
    parsed = urlsplit(path)
    environ: dict[str, Any] = {}
    setup_testing_defaults(environ)
    environ.update(
        PATH_INFO=parsed.path,
        QUERY_STRING=query or parsed.query,
        REQUEST_METHOD=method,
    )
    if request_headers:
        environ.update(
            {
                f"HTTP_{name.upper().replace('-', '_')}": value
                for name, value in request_headers.items()
            }
        )
    response: dict[str, Any] = {}

    def start_response(status: str, headers: list[tuple[str, str]], exc_info=None) -> None:
        response["status"] = int(status.split()[0])
        response["headers"] = {name.lower(): value for name, value in headers}

    result: Iterator[bytes] = app(environ, start_response)
    try:
        body = b"".join(result)
    finally:
        close = getattr(result, "close", None)
        if close is not None:
            close()
    return response["status"], response["headers"], body


def _isolated_rules_projection(army_path: Path, rules_path: Path) -> Callable:
    """Exercise synthetic Army/Rules joins, not release startup or chart provenance.

    The standalone curated test exporter intentionally does not publish embedded
    Weapon Chart citations. Complete-set startup validation is tested separately;
    this scoped adapter leaves only that unrelated citation loader unavailable.
    """
    with patch(
        "infinity_db.web.app.load_runtime_weapon_profile_publication",
        return_value=(None, None),
    ):
        return create_app(army_path, rules_database_path=rules_path)


def _normalized_css_selector(selector: str) -> str:
    selector = re.sub(r"/\*.*?\*/", "", selector, flags=re.S)
    selector = re.sub(r"\s+", " ", selector.strip())
    return re.sub(r"\s*([>,+~])\s*", r"\1", selector)


def assert_css_rule(
    styles: bytes,
    selector: str,
    declarations: Mapping[str, str],
) -> None:
    target = _normalized_css_selector(selector)
    candidates: list[dict[str, str]] = []
    for match in re.finditer(rb"([^{}]+)\{([^{}]*)\}", styles):
        candidate_selector = _normalized_css_selector(match.group(1).decode())
        if candidate_selector != target:
            continue
        parsed: dict[str, str] = {}
        for declaration in match.group(2).decode().split(";"):
            if ":" not in declaration:
                continue
            name, value = declaration.split(":", 1)
            parsed[name.strip()] = re.sub(r"\s+", " ", value.strip())
        candidates.append(parsed)

    expected = {name: re.sub(r"\s+", " ", value.strip()) for name, value in declarations.items()}
    if any(
        all(candidate.get(name) == value for name, value in expected.items())
        for candidate in candidates
    ):
        return

    raise AssertionError(
        f"CSS rule {selector!r} did not contain expected declarations {expected!r}; "
        f"matching rules: {candidates!r}"
    )


@pytest.fixture(scope="module")
def app_database_template(tmp_path_factory: pytest.TempPathFactory) -> Path:
    shared = {
        "id": 1,
        "name": "Alpha Ranger",
        "isc": "Explorer Prototype",
        "slug": "ranger-prototype",
        "canonical": 999,
        "factions": [101],
        "profileGroups": [
            {
                "id": 1,
                "category": 1,
                "profiles": [
                    {
                        "id": 1,
                        "name": "Ranger Profile",
                        "type": 1,
                        "ava": 2,
                        "skills": [{"id": 11, "extra": [41]}],
                        "equip": [{"id": 21, "q": 2, "extra": [42]}],
                        "weapons": [{"id": 31, "extra": [43]}],
                    }
                ],
                "options": [
                    {
                        "id": 1,
                        "name": "Rifle loadout",
                        "points": 20,
                        "swc": "0",
                        "skills": [{"id": 11, "extra": [41]}],
                        "equip": [{"id": 21, "extra": [42]}],
                        "weapons": [{"id": 31, "q": 2, "extra": [43]}],
                        "orders": [{"type": "regular", "list": 1, "total": 1}],
                    }
                ],
            }
        ],
    }
    # Declared factions and source-origin context deliberately differ from actual occurrences.
    blue_only = {
        "id": 3,
        "name": "100%_Guard",
        "canonical": 1,
        "factions": [201],
    }
    red_only = {"id": 2, "name": "Beta Scout", "canonical": 1, "factions": [201]}
    specops_only = {
        "id": 4,
        "name": "Alpha Spec-Ops",
        "slug": "alpha-spec-ops",
        "canonical": 101,
        "factions": [101],
    }
    teamops_only = {
        "id": 5,
        "name": "Alpha Team Ops",
        "slug": "alpha-team-ops",
        "canonical": 101,
        "factions": [101],
    }
    reinforcement_only = {
        "id": 6,
        "name": "Alpha Reinforcement",
        "canonical": 101,
        "factions": [101],
    }
    documents = [
        ("101-zulu_company.json", [shared, blue_only, specops_only, teamops_only], True),
        ("201-alpha_company.json", [shared, red_only], True),
        ("198-zulu_reinforcements.json", [reinforcement_only], False),
    ]
    sources = []
    for filename, units, is_army in documents:
        document = {
            "version": "test",
            "units": units,
            "filters": {
                "category": [{"id": 1, "name": "Light Infantry"}],
                "type": [{"id": 1, "name": "Line Trooper"}],
                "skills": [{"id": 11, "name": "Stealth"}],
                "equip": [{"id": 21, "name": "Medikit"}],
                "weapons": [{"id": 31, "name": "Combi Rifle"}],
                "extras": [
                    {"id": 41, "name": "+3"},
                    {"id": 42, "name": "Mimetism"},
                    {"id": 43, "name": "AP"},
                ],
            },
        }
        if is_army:
            document["reinforcements"] = None
        if filename.startswith("101-"):
            # This unresolved reference becomes a placeholder, not a browsable unit.
            document["relations"] = [{"units": [{"unit": 9099}]}]
        raw = json.dumps(document)
        source = make_source(filename, raw.encode())
        assert source is not None
        sources.append(source)
    normalized = normalize_master(merge_sources(sources))
    normalized["armyMetadata"] = {
        "sourceFile": "metadata.json",
        "sourceSha256": "test-metadata",
        "data": {"factions": []},
    }
    normalized["tables"]["metadata_equipment"] = [
        {"id": 21, "name": "Medikit", "wiki": "https://infinitythewiki.com/Medikit"}
    ]
    normalized["_meta"]["sourceDataChangedOn"] = "2026-09-03"
    normalized["_meta"]["snapshotDownloadedOn"] = "2026-09-10"
    database_path = tmp_path_factory.mktemp("web-app") / "army.db"
    export_database(normalized, database_path)
    return database_path


@pytest.fixture
def app(tmp_path: Path, app_database_template: Path) -> Callable:
    database_path = tmp_path / "army.db"
    shutil.copy2(app_database_template, database_path)
    return create_app(database_path)


def test_internal_metrics_use_bounded_normalized_route_labels(app: Callable) -> None:
    status, _, _ = request(
        app,
        "/api/units/ranger-prototype",
        query="cache_bust=private-search-term-private-id",
    )
    assert status == 200
    status, _, _ = request(
        app,
        "/api/units/not-a-unit",
        query="cache_bust=another-private-term",
    )
    assert status == 404

    status, headers, body = request(app, "/internal/metrics")
    assert status == 200
    assert headers["content-type"].startswith("text/plain; version=0.0.4")
    assert headers["cache-control"] == "no-store"
    assert b"infinitydb_metrics_started_timestamp_seconds " in body
    assert b"infinitydb_metrics_last_request_timestamp_seconds " in body
    assert b"infinitydb_metrics_last_request_timestamp_seconds 0.000000" not in body
    assert b'infinitydb_http_requests_total{route="/api/units/:id",status_class="2xx"} 1' in body
    assert b'infinitydb_http_requests_total{route="/api/units/:id",status_class="4xx"} 1' in body
    assert b'infinitydb_http_request_duration_seconds_bucket{route="/api/units/:id"' in body
    assert b'infinitydb_http_response_size_bytes_bucket{route="/api/units/:id"' in body
    assert b"ranger-prototype" not in body
    assert b"not-a-unit" not in body
    assert b"private-search-term" not in body
    assert b"private-id" not in body
    assert b"another-private-term" not in body


def test_internal_health_and_metrics_do_not_instrument_themselves(app: Callable) -> None:
    status, _, before = request(app, "/internal/metrics")
    assert status == 200

    status, headers, body = request(app, "/internal/health")
    assert status == 200
    assert headers["cache-control"] == "no-store"
    assert body == b"ok\n"

    status, headers, body = request(app, "/internal/metrics", method="POST")
    assert status == 405
    assert headers["allow"] == "GET, HEAD"
    assert body == b"method not allowed\n"

    status, _, after = request(app, "/internal/metrics")
    assert status == 200
    assert after == before


def test_internal_health_fails_closed_without_exposing_database_errors(
    app: Callable, monkeypatch: pytest.MonkeyPatch
) -> None:
    def fail_health() -> None:
        raise sqlite3.DatabaseError("private database failure detail")

    monkeypatch.setattr(app.api, "validate_health", fail_health)

    status, headers, body = request(app, "/internal/health")

    assert status == 503
    assert headers["cache-control"] == "no-store"
    assert body == b"unavailable\n"
    assert b"private database failure detail" not in body


def test_curated_army_overview_copy_covers_tracked_player_facing_armies() -> None:
    summaries = load_army_overview_copy()
    database = Database(Path("data/generated/army.db"))
    current = {
        database.application_slug("armies", item["id"]) or item["slug"]
        for item in database.list_armies()
        if item["role"] != "grouping"
    }
    legacy = {army.slug for army in load_legacy_armies()}

    assert set(summaries) == current | legacy
    assert len(summaries) == 58


def test_curated_army_overview_copy_rejects_duplicate_slugs() -> None:
    document = {
        "format": "InfinityDB curated Army overview copy",
        "formatVersion": 1,
        "armies": [
            {"slug": "test-army", "summary": "First summary."},
            {"slug": "test-army", "summary": "Second summary."},
        ],
    }

    with pytest.raises(ArmyOverviewCopyError, match="duplicated"):
        parse_army_overview_copy(document)


def test_armies_list_contains_actual_armies_and_counts(app: Callable) -> None:
    status, headers, body = request(app, "/api/armies")
    assert status == 200
    assert headers["content-type"].startswith("application/json")
    armies = {item["id"]: item for item in json.loads(body)["items"]}
    assert set(armies) == {101, 198, 201, 906, 907}
    assert [army["id"] for army in json.loads(body)["items"]] == [101, 198, 201, 906, 907]
    assert armies[101]["slug"] == "zulu_company"
    assert armies[101]["public_slug"] == "zulu-company"
    assert armies[101]["name"]
    assert armies[101]["kind"] == "army"
    assert armies[101]["overview_description"] == (
        "Browse the current Zulu Company roster in Unit Explorer."
    )
    assert armies[101]["overview_group"] == {"id": 101, "name": "Zulu Company"}
    assert armies[198]["kind"] == "reinforcement"
    assert armies[198]["overview_description"]
    assert armies[198]["overview_group"]
    assert {armies[army_id]["unit_count"] for army_id in (101, 198, 201)} == {1, 2, 4}
    assert armies[906]["name"] == "Spiral Corps"
    assert armies[906]["legacy"] is True
    assert armies[906]["overview_description"].startswith("A legacy Tohaa-linked mercenary force")
    assert armies[906]["playable"] is False
    assert armies[906]["overview_group"] == {"id": 901, "name": "Non-Aligned Armies"}
    assert armies[907]["name"] == "Foreign Company"
    assert armies[907]["legacy"] is True
    assert armies[907]["playable"] is False


def test_changes_page_renders_canonical_release_history(app: Callable) -> None:
    status, headers, body = request(app, "/changes")

    assert status == 200
    assert headers["content-type"].startswith("text/html")
    assert b"<title>What's changed \xc2\xb7 InfinityDB</title>" in body
    assert b'<h1 id="page-title">What\'s changed<span>.</span></h1>' in body
    assert b'<p class="eyebrow">Release history</p>' in body
    assert b'<span aria-hidden="true"></span> Release history</span>' in body
    assert b"Project history" not in body
    assert b"<strong>What&#x27;s changed</strong>" in body
    assert b"Player-visible highlights are shown first" in body
    assert b'href="/changes" aria-current="page"' in body
    # A named pending release may appear before the dated history.
    assert b'id="changes-1-0-1"' in body
    assert b'<h2 class="detail-heading">Version 1.0.1</h2>' in body
    assert (
        b'<time class="detail-source changes-release-date" datetime="2026-11-09">'
        b'November 9, 2026</time>' in body
    )
    assert b"Added the ability to save scenario maps" in body
    assert b'id="changes-1-0-0"' in body
    assert b'<h2 class="detail-heading">Version 1.0.0</h2>' in body
    assert b"Expanded the N5.3 reference" in body
    assert b'<time class="detail-source changes-release-date" datetime="2026-11-07">' in body
    assert b'id="changes-0-10-1"' in body
    assert b'<h2 class="detail-heading">Version 0.10.1</h2>' in body
    assert b'id="changes-0-10-0"' in body
    assert (
        b'<section class="surface-body surface-body--inset '
        b'surface-body--flow changes-player-summary">'
        in body
    )
    assert b"<h3>For players</h3>" not in body
    assert b"The new <strong>What&#x27;s changed</strong> page" in body
    assert b'<details class="changes-details">' in body
    assert b"Detailed changes" in body
    assert (
        b"<strong>Web frontend + Project infrastructure:</strong> "
        b"Add a <strong>What&#x27;s changed</strong> page" in body
    )
    assert (
        b'<time class="detail-source changes-release-date" datetime="2026-10-07">'
        b"October 7, 2026</time>" in body
    )
    assert b'id="changes-0-9-1"' in body
    assert (
        b'<time class="detail-source changes-release-date" datetime="2026-09-30">'
        b"September 30, 2026</time>" in body
    )


def test_browser_pages_load_only_their_owned_page_modules(app: Callable) -> None:
    status, _, units = request(app, "/units")
    assert status == 200
    assert f'src="/static/units.js?v={STATIC_ASSET_VERSION}"'.encode() in units
    assert b'/static/app.js' not in units

    status, _, changes = request(app, "/changes")
    assert status == 200
    assert b'/static/units.js' not in changes
    assert b'/static/app.js' not in changes

    status, _, glossary = request(app, "/glossary")
    assert status == 200
    assert f'src="/static/glossary.js?v={STATIC_ASSET_VERSION}"'.encode() in glossary
    assert b'/static/units.js' not in glossary
    assert b'/static/app.js' not in glossary


def test_browser_view_components_own_shared_presentation_primitives(app: Callable) -> None:
    status, headers, components = request(app, "/static/view-components.js")

    assert status == 200
    assert headers["content-type"].startswith("text/javascript")
    assert b"function createPanelSwitcher(" in components
    assert b'container.setAttribute("aria-busy", String(panel === loading))' in components
    assert b"function tableViewport(" in components
    assert (
        b'container.className = `table-viewport${className ? ` ${className}` : ""}`'
        in components
    )

    panel_consumers = (
        "armies.js",
        "catalog-list.js",
        "fireteams.js",
        "glossary.js",
        "reference-catalog.js",
        "search.js",
        "skill-extras.js",
        "units.js",
    )
    for asset in panel_consumers:
        status, _, script = request(app, f"/static/{asset}")
        assert status == 200
        assert b'from "./view-components.js"' in script

    table_consumers = (
        "catalog-detail.js",
        "fireteams.js",
        "hacking-program-detail.js",
        "orders-aros.js",
        "rules-reference.js",
        "skill.js",
        "unit-compare.js",
        "unit-list.js",
    )
    for asset in table_consumers:
        status, _, script = request(app, f"/static/{asset}")
        assert status == 200
        assert b"tableViewport(" in script
        assert b'className = "table-viewport' not in script

    status, _, catalog_list = request(
        app, f"/static/catalog-list.js?v={STATIC_ASSET_VERSION}"
    )
    assert status == 200
    assert f'from "./view-components.js?v={STATIC_ASSET_VERSION}"'.encode() in catalog_list


def test_silhouette_diagrams_use_shared_scale_and_player_surfaces(app: Callable) -> None:
    status, headers, renderer = request(
        app, f"/static/silhouette-diagrams.js?v={STATIC_ASSET_VERSION}"
    )
    assert status == 200
    assert headers["content-type"].startswith("text/javascript")
    assert headers["cache-control"] == "public, max-age=31536000, immutable"
    assert f'from "./maintained-text.js?v={STATIC_ASSET_VERSION}"'.encode() in renderer
    assert b"const SVG_UNITS_PER_MM = 4.23336" in renderer
    assert b"const GLOSSARY_PIXELS_PER_MM = 2.7" in renderer
    assert b"const PREVIEW_PIXELS_PER_MM = 2.2" in renderer
    assert b"(item.viewBoxWidth / SVG_UNITS_PER_MM) * pixelsPerMm" in renderer
    assert b"(item.viewBoxHeight / SVG_UNITS_PER_MM) * pixelsPerMm" in renderer
    assert b"row.dataset.pixelsPerMm = String(pixelsPerMm)" in renderer
    assert 'copy.textContent = "S1–S8 are shown at the same scale'.encode() in renderer
    assert (
        b"const comparison = id === 2 ? [selected] : [selected, SILHOUETTE_BY_ID.get(2)]"
        in renderer
    )
    assert b'reference: item.id === 2 && id !== 2' in renderer
    assert b'if (!selected && id !== 0 && id !== "X") return null' in renderer
    assert b'raw === "X" || raw === "SX"' in renderer
    assert b"otherTemplates.textContent" in renderer
    assert b"The rules also define S0 (25 mm base, 3 mm high) and SX" in renderer
    assert b'if (id === 0 || id === "X")' in renderer
    assert b'No supplied source SVG for S0/SX' in renderer

    expected_viewboxes = {
        1: (149.027, 155.329),
        2: (149.376, 218.829),
        3: (212.875, 184.954),
        4: (276.375, 184.953),
        5: (212.875, 239.987),
        6: (212.875, 282.32),
        7: (276.375, 333.128),
        8: (339.875, 345.826),
    }
    for silhouette, viewbox in expected_viewboxes.items():
        status, asset_headers, svg = request(
            app,
            f"/static/silhouettes/silhouette-{silhouette}.svg?v={STATIC_ASSET_VERSION}",
        )
        assert status == 200
        assert asset_headers["content-type"] == "image/svg+xml"
        assert asset_headers["cache-control"] == "public, max-age=31536000, immutable"
        match = re.search(rb'<svg\b[^>]*viewBox="0 0 ([0-9.]+) ([0-9.]+)"', svg)
        assert match is not None
        assert tuple(map(float, match.groups())) == viewbox

    status, _, glossary = request(app, "/static/glossary.js")
    assert status == 200
    assert b'from "./silhouette-diagrams.js"' in glossary
    assert b'item.id === "attribute:s"' in glossary
    assert b"silhouetteReferenceSet()" in glossary

    status, _, unit = request(app, "/static/unit.js")
    assert status == 200
    assert b'from "./silhouette-diagrams.js"' in unit
    assert b'label === "S" ? silhouetteValuePreview(value) : null' in unit

    status, _, styles = request(app, "/static/styles.css")
    assert status == 200
    assert_css_rule(
        styles,
        ".silhouette-diagram-row",
        {"display": "flex", "align-items": "flex-end"},
    )
    assert_css_rule(
        styles,
        ".silhouette-reference-viewport .silhouette-diagram-row",
        {
            "display": "grid",
            "grid-template-columns": "repeat(auto-fit, minmax(min(100%, 220px), 1fr))",
            "justify-items": "center",
            "width": "100%",
        },
    )
    assert_css_rule(
        styles,
        ".silhouette-figure--reference .silhouette-diagram-image",
        {"opacity": ".45"},
    )
    assert_css_rule(
        styles,
        ".silhouette-diagram-image",
        {"max-width": "none", "filter": "var(--filter-monochrome-artwork)"},
    )
    assert_css_rule(
        styles,
        ':root[data-theme="dark"]',
        {"--filter-monochrome-artwork": "invert(1)"},
    )


def test_silhouette_source_geometry_matches_browser_renderer() -> None:
    """Preserve the approved p.18 source geometry without the retired PDF audit."""
    root = Path(__file__).resolve().parents[1]
    manifest = json.loads(
        (root / "config/validation/silhouette-template-source-table.json")
        .read_text(encoding="utf-8")
    )
    assert manifest["formatVersion"] == 1
    assert (manifest["sourceId"], manifest["sourcePage"]) == ("n5-core-v5.3-pdf", 18)
    assert manifest["domain"] == "trooper-geometry-reference-not-deployed-object-profile"
    assert manifest["reviewStatus"] == "source-reviewed-audit-only"
    assert manifest["proneSilhouette"] == {
        "template": "SX",
        "heightMm": 3,
        "baseWidthRule": "retain-trooper-original-silhouette-base-width",
        "context": "prone-state",
        "fixedBaseMm": None,
    }
    assert manifest["diagramPolicy"] == {
        "diagrams": "S1-S8-only",
        "withoutSvg": ["S0", "SX"],
        "visualization": "source-proportional-uniform-scale",
    }
    rows = manifest["rows"]
    assert [(row["id"], row["template"], row["baseMm"], row["heightMm"])
            for row in rows] == [
        ("X", "SX", None, 3), (0, "S0", 25, 3),
        (1, "S1", 25, 25), (2, "S2", 25, 40),
        (3, "S3", 40, 32), (4, "S4", 55, 32),
        (5, "S5", 40, 45), (6, "S6", 40, 55),
        (7, "S7", 55, 67), (8, "S8", 70, 70),
    ]

    renderer = (root / "src/infinity_db/web/static/silhouette-diagrams.js").read_text(
        encoding="utf-8"
    )
    actual = re.findall(
        r"\{\s*id:\s*([1-8]),\s*widthMm:\s*(\d+),\s*heightMm:\s*(\d+),"
        r"\s*viewBoxWidth:\s*([\d.]+),\s*viewBoxHeight:\s*([\d.]+)\s*\}",
        renderer,
    )
    assert [(int(sid), int(width), int(height))
            for sid, width, height, _, _ in actual] == [
        (row["id"], row["baseMm"], row["heightMm"]) for row in rows[2:]
    ]
    assert all(float(width) > 0 and float(height) > 0
               for _, _, _, width, height in actual)

    curated = json.loads(
        (root / "data/curated/rules/n5-core-v5.3.json").read_text(encoding="utf-8")
    )
    by_id = {row["id"]: row for row in curated["records"]}
    assert len(by_id) == len(curated["records"])
    assert by_id["attribute:s"]["kind"] == "attribute"
    assert any(
        citation.get("sourceId") == "n5-core-v5.3-pdf" and citation.get("page") == 9
        for citation in by_id["attribute:s"]["citations"]
    )
    assert by_id["state:prone"]["kind"] == "state"


def test_legacy_app_static_url_serves_unit_explorer(app: Callable) -> None:
    status, headers, body = request(app, f"/static/app.js?v={STATIC_ASSET_VERSION}")

    assert status == 200
    assert headers["cache-control"] == "public, max-age=31536000, immutable"
    assert f'from "./preferences.js?v={STATIC_ASSET_VERSION}"'.encode() in body
    assert b'elements.sortButton.className = "unit-sort-button"' in body
    assert b".results-toolbar" not in body
    status, _, page = request(app, "/units")
    assert status == 200
    assert b'id="results-summary" class="sr-only" role="status"' in page


def test_army_overview_page_uses_canonical_armies_and_unit_links(app: Callable) -> None:
    status, headers, body = request(app, "/armies")
    assert status == 200
    assert headers["content-type"].startswith("text/html")
    assert b"Army lists" in body
    assert b"Generic Armies and Sectorials" in body
    assert b"<strong>Vanilla</strong>" in body
    assert b'richer <a href="/fireteams">Fireteam</a> charts' in body
    assert b"see which forces are out of catalog" in body
    assert b"Loading Army information." in body
    assert b"catalog status" not in body
    assert b"current N5 Army data" not in body
    assert b"Reading the current Army overview" not in body
    assert b'/static/armies.js?v=' in body
    assert b'href="/armies" aria-current="page"' in body

    status, _, script = request(app, "/static/armies.js")
    assert status == 200
    assert b'from "./api.js"' in script
    assert b'from "./unit-symbols.js"' in script
    assert b"getArmies" in script
    assert b"army.overview_description" in script
    assert b'if (army.role === "main") return "Generic Army";' in script
    assert b"staticSymbolPath(army.symbol_path)" in script
    assert b"article.id = `army-${armyValue(army)}`;" in script
    assert b"requestAnimationFrame(revealHashTarget);" in script
    assert b'target.scrollIntoView({ block: "center" });' in script
    assert b'shareStateHref("/units", "units", filters)' in script
    assert b"army_id: armyValue(army)" in script
    assert b'matching_scope: "profile"' in script
    assert b"and_filters: UNIT_EXPLORER_DEFAULT_AND_FILTERS" in script
    assert b"army.overview_group" in script
    assert b"reinforcementRelationships" not in script
    assert b'article.dataset.armyKind = army.legacy ? "legacy" : army.out_of_catalog' in script
    assert (
        b'? "out-of-catalog" : army.role === "reinforcement" ? "reinforcement" : "default"'
        in script
    )
    assert b'filters.reinforcement = "1"' in script
    assert b"Out of catalog" in script
    assert b"Not playable in N5" in script
    assert b'identity.className = "army-overview-card-identity"' in script
    assert b"groupIdentity" not in script
    assert b"infinity:beforenavigation" in script

    status, _, styles = request(app, "/static/styles.css")
    assert status == 200
    for kind in ("reinforcement", "out-of-catalog", "legacy"):
        assert f'.army-overview-card[data-army-kind="{kind}"]'.encode() in styles

    assert_css_rule(styles, ".catalog-width", {"width": "min(var(--catalog-content-width), 100%)"})
    assert b"catalog-card army-overview-card" in script
    assert b"card-grid army-overview-grid" in script
    assert_css_rule(
        styles,
        ".card-grid",
        {
            "display": "grid",
            "grid-template-columns": (
                "repeat(auto-fit, minmax(min(100%, var(--card-grid-min-width, 280px)), 1fr))"
            ),
        },
    )
    assert_css_rule(
        styles,
        ".army-overview-card-heading",
        {"display": "grid", "grid-template-columns": "64px minmax(0, 1fr)"},
    )
    assert_css_rule(styles, ".army-overview-symbol", {"width": "64px", "height": "64px"})
    assert_css_rule(styles, ".army-overview-card-heading .surface-title", {"min-height": "2.6em"})
    assert_css_rule(
        styles,
        ".status-badge--warning",
        {
            "background": "var(--color-status-warning-surface)",
            "color": "var(--color-status-warning-text)",
        },
    )


def test_reinforcement_catalog_status_uses_main_overview_group_only() -> None:
    armies = {
        101: {"id": 101, "name": "Main", "role": "main", "discontinued": False},
        102: {
            "id": 102,
            "name": "Sectorial",
            "role": "sectorial",
            "group_id": 101,
            "discontinued": True,
        },
        198: {
            "id": 198,
            "name": "Reinforcements",
            "role": "reinforcement",
            "discontinued": False,
            "parent_armies": [{"id": 102}, {"id": 101}],
        },
    }

    assert army_overview_out_of_catalog(armies[198], armies_by_id=armies) is False
    armies[101]["discontinued"] = True
    assert army_overview_out_of_catalog(armies[198], armies_by_id=armies) is True


def test_fireteam_chart_page_and_api_use_application_projection(
    tmp_path: Path, app_database_template: Path
) -> None:
    database_path = tmp_path / "army.db"
    shutil.copy2(app_database_template, database_path)
    with sqlite3.connect(database_path) as connection:
        connection.execute(
            "UPDATE application_fireteam_charts SET description = ? "
            "WHERE application_army_id = 101",
            ("Current chart note",),
        )
        connection.execute(
            "INSERT INTO application_fireteam_chart_limits "
            "(application_army_id, fireteam_type, position, raw_limit) "
            "VALUES (101, 'CORE', 1, 1)"
        )
        connection.execute(
            "INSERT INTO application_fireteams "
            "(application_army_id, fireteam_id, position, name, observation, source_army_id, "
            "source_fireteam_id, is_wildcard) "
            "VALUES (101, 1, 1, 'Ranger Team', 'No Wildcards', 101, 1, 0)"
        )
        connection.execute(
            "INSERT INTO application_fireteam_types "
            "(application_army_id, fireteam_id, position, fireteam_type) "
            "VALUES (101, 1, 1, 'CORE')"
        )
        connection.execute(
            "INSERT INTO application_fireteam_members "
            "(application_army_id, fireteam_id, member_id, position, source_army_id, "
            "source_fireteam_id, source_member_id, slug, name, comment, min_count, max_count, "
            "required, source_unit_id, logical_unit_id, resolution, fto_marker) "
            "VALUES (101, 1, 1, 1, 101, 1, 1, 'ranger-prototype', 'Alpha Ranger', "
            "'Line Trooper', 1, 2, 1, 1, 1, 'army', NULL)"
        )
    _refresh_published_content_checksum(database_path)
    fireteam_app = create_app(database_path)

    status, _, body = request(fireteam_app, "/fireteams")
    assert status == 200
    assert b"Fireteams" in body
    assert b"/static/fireteams.js?v=" in body
    assert b'href="/fireteams" aria-current="page"' in body

    status, _, body = request(fireteam_app, "/api/fireteams")
    assert status == 200
    fireteam_index = json.loads(body)
    assert fireteam_index["reference"] is None
    armies = fireteam_index["items"]
    assert [(item["id"], item["public_slug"], item["fireteam_count"]) for item in armies] == [
        (101, "zulu-company", 1)
    ]

    for query in (
        "unknown=1",
        "army_id=zulu-company&army_id=zulu-company",
        "cache_bust=1&cache_bust=2",
    ):
        status, _, body = request(fireteam_app, "/api/fireteams", query=query)
        assert status == 400
        assert json.loads(body)["error"]

    status, _, body = request(
        fireteam_app, "/api/fireteams", query="army_id=zulu-company&cache_bust=1"
    )
    assert status == 200

    status, _, body = request(fireteam_app, "/api/fireteams", query="army_id=zulu-company")
    assert status == 200
    chart = json.loads(body)
    assert "reference" not in chart
    assert chart["army"]["public_slug"] == "zulu-company"
    assert chart["description"] == "Current chart note"
    assert chart["limits"] == [
        {"type": "CORE", "position": 1, "max_count": 1, "limit_kind": "maximum"}
    ]
    assert chart["teams"][0]["name"] == "Ranger Team"
    assert chart["teams"][0]["wildcards_excluded"] is True
    assert chart["teams"][0]["types"] == ["CORE"]
    member = chart["teams"][0]["members"][0]
    assert member["unit"]["slug"] == "ranger-prototype"
    assert member["required"] is True

    root = Path(__file__).parents[1]
    # The synthetic Army test above owns chart projection; source-backed
    # Fireteam rule publication is a separate complete-set assertion.
    rules_app = create_app_from_database_set(root / "data/generated")
    status, _, body = request(rules_app, "/api/fireteams")
    assert status == 200
    reference = json.loads(body)["reference"]
    assert reference["general"]["facts"]["category"] == "fireteam-general"
    assert reference["general"]["facts"]["memberLimits"] == {"min": 2, "max": 5}
    assert [item["type"] for item in reference["general"]["facts"]["types"]] == [
        "DUO",
        "HARIS",
        "CORE",
    ]
    assert {
        term["term"]: term["provenance"] for term in reference["general"]["facts"]["terminology"]
    } == {
        "Linkable": "historical-official",
        "Pure Fireteam": "community-historical",
    }
    levels = reference["levels"]["facts"]
    assert levels["cumulative"] is True
    assert [level["level"] for level in levels["levels"]] == [1, 2, 3, 4, 5]
    assert levels["levels"][1]["bonuses"] == [
        "[[skill:bs-attack]] ([[rule:special-dice|+1 SD]])"
    ]
    sd_tokens = reference["levels"]["fact_tokens"]["levels"][1]["bonuses"][0]
    assert any(
        token.get("target") == "rule:special-dice"
        and token.get("public_reference") == {"catalog": "rules", "id": "special-dice"}
        for token in sd_tokens
    )
    assert levels["levels"][4]["bonuses"] == ["[[skill:sixth-sense]]"]
    assert any(
        citation.get("source_url") and "Fireteam_Bonuses" in citation["source_url"]
        for citation in reference["levels"]["citations"]
    )

    # Zulu Company belongs to the synthetic Army fixture, not the current
    # published Army set. Check selected-chart suppression on an actual
    # registered Army, keeping the two publication contexts independent.
    status, _, body = request(rules_app, "/api/fireteams")
    assert status == 200
    published_army = next(
        item["public_slug"] for item in json.loads(body)["items"]
        if item["fireteam_count"] > 0
    )
    status, _, body = request(
        rules_app, "/api/fireteams", query=f"army_id={published_army}",
    )
    assert status == 200
    assert "reference" not in json.loads(body)

    status, _, script = request(fireteam_app, "/static/fireteams.js")
    assert status == 200
    assert b"getFireteamArmies" in script
    assert b"getFireteamChart" in script
    assert b'from "./share-state.js"' in script
    assert b'readShareState("fireteams").params.get("army")' in script
    assert b'writeShareState("fireteams", value ? { army: value } : {}, { replace })' in script
    assert b"Chart terms:" in script
    assert b"Counts as:" not in script
    assert b"`${sourceLabel} Fireteam chart.`" in script
    assert b"No members are listed for this Fireteam." in script
    assert b"No member rows are defined for this chart entry." not in script
    assert b"Authoritative" not in script
    assert b"current Army snapshot" not in script
    assert b'army.role === "reinforcement"' in script
    assert b'army.role === "sectorial" || army.role === "non_aligned"' in script
    assert b"value === 256" not in script
    assert b"value === 0" not in script
    assert b'limit.limit_kind || "maximum"' in script
    assert b'kind === "unlimited"' in script
    assert b"`${limit.type}: unlimited`" in script
    assert b'kind === "unavailable"' in script
    assert b'element.classList.add("developer-only")' in script
    assert b'["FTO Profiles", true, "table-column--descriptor"]' in script
    assert b'["Notes", true, "table-column--descriptor"]' in script
    assert b'fto.className = "developer-only table-column--descriptor";' in script
    assert b'note.className = "developer-only table-column--descriptor";' in script
    assert b'if (!wildcard) appendVerifiedFtoSummary(name, member);' in script
    assert b'member.resolution !== "army"' in script
    assert b'table.className = "data-table--reference data-table--fixed";' in script
    assert b'name.className = "table-column--primary";' in script
    assert (
        b'requirements.className = "table-column--descriptor fireteam-member-requirements";'
        in script
    )
    assert b"fireteamsIncludeWildcards" in script
    assert b"const wildcardTeams = teams.filter((team) => team.is_wildcard);" in script
    assert b"if (wildcardTeams.length !== 1) return teams;" in script
    assert b".filter((team) => !team.is_wildcard)" in script
    assert b'if (wildcard) name.append(wildcardBadge());' in script
    assert b"appendMemberRow(member, { wildcard: true })" in script
    assert b'window.addEventListener("fireteamswildcardschange"' in script
    assert b"detail-badges fireteam-card-types" in script
    assert b"function renderReference(reference)" in script
    assert 'new Option("Select an Army…", "")'.encode() in script
    assert b"function renderOverview()" in script
    assert b"currentReference = payload.reference || null;" in script
    assert b"renderReference(chart.reference)" not in script
    assert b"for (const level of levelFacts.levels || [])" in script
    assert b"Historical official term" in script
    assert b"Community / historical shorthand" in script

    status, _, page = request(fireteam_app, "/fireteams")
    assert status == 200
    assert b'id="fireteam-landing"' in page
    assert b'id="fireteam-reference"' in page
    assert b'id="fireteam-reference-content"' in page

    status, _, styles = request(fireteam_app, "/static/styles.css")
    assert status == 200
    assert_css_rule(
        styles,
        ".fireteam-chart-summary, .fireteam-card",
        {"--reference-reading-width": "640px"},
    )
    assert_css_rule(styles, ".fireteam-reference", {"--reference-reading-width": "820px"})
    assert_css_rule(
        styles, ".section-stack", {"grid-template-columns": "minmax(0, 1fr)", "min-width": "0"},
    )
    assert_css_rule(
        styles, ".surface-titlebar--stacked",
        {"flex-direction": "column", "align-items": "stretch"},
    )
    assert b'class="section-stack fireteam-list"' in page
    assert b"reading-width fireteam-reference" in page
    assert (
        b"surface surface--subtle surface--raised surface-body surface-body--flow "
        b"reading-width fireteam-chart-summary" in page
    )
    assert (
        b"""  .fireteam-reference-table table {
    --table-heading-padding: 9px 8px;
    --table-cell-padding: 10px 8px;
    --table-heading-size: var(--font-size-xs);
    --table-cell-size: var(--font-size-sm);
    min-width: 0;
  }"""
        in styles
    )
    assert_css_rule(
        styles,
        ".fireteam-reference-table table",
        {"min-width": "560px"},
    )
    assert_css_rule(
        styles,
        ".fireteam-reference-table",
        {"--fireteam-level-width": "64px", "width": "min(720px, 100%)"},
    )
    assert_css_rule(
        styles,
        ".fireteam-reference-table .table-column--metric",
        {"width": "var(--fireteam-level-width)", "text-align": "center"},
    )
    assert_css_rule(
        styles,
        ".fireteam-reference-table .table-column--descriptor",
        {"width": "calc((100% - var(--fireteam-level-width)) / 2)"},
    )
    assert b'html[data-developer-mode="true"] .fireteam-card {' not in styles
    assert_css_rule(styles, ".data-table--fixed", {"table-layout": "fixed"})
    assert script.count(b'data-table--reference data-table--fixed') == 2
    assert b"    --fireteam-level-width: 52px;" in styles
    assert (
        b"""  .fireteam-member-table table {
    --table-heading-padding: 9px 10px;
    --table-cell-padding: 12px 10px;
    --table-heading-size: var(--font-size-xs);
    --table-cell-size: var(--font-size-base);
  }"""
        in styles
    )
    assert (
        b"""  .fireteam-member-table th,
  .fireteam-member-table td {
    min-width: 0;
    white-space: normal;
  }"""
        in styles
    )
    assert_css_rule(
        styles,
        'html:not([data-developer-mode="true"]) .fireteam-member-table .table-column--primary',
        {"width": "70%", "min-width": "0"},
    )
    assert_css_rule(
        styles,
        'html:not([data-developer-mode="true"]) '
        '.fireteam-member-table .fireteam-member-requirements',
        {"width": "30%"},
    )
    assert_css_rule(
        styles,
        'html[data-developer-mode="true"] .fireteam-member-table table',
        {"min-width": "760px", "table-layout": "auto"},
    )
    assert_css_rule(
        styles,
        ".fireteam-member-table .table-column--primary .skill-category-badge",
        {"margin-left": "8px", "vertical-align": "middle"},
    )
    assert b".fireteam-member-table th:first-child" not in styles
    assert b".fireteam-member-table th:nth-child" not in styles
    assert b".fireteam-reference-table th:first-child" not in styles
    assert b".fireteam-reference-table th:nth-child" not in styles


def test_army_api_exposes_source_derived_roles_and_grouping(tmp_path: Path) -> None:
    unit = {"id": 1, "name": "Shared Unit", "canonical": 101, "factions": [101]}
    documents = [
        ("101-main.json", True, 198),
        ("102-sectorial.json", True, None),
        ("901-non-aligned.json", True, None),
        ("902-independent.json", True, None),
        ("198-main-reinforcements.json", False, None),
    ]
    sources = []
    for filename, ordinary, reinforcement_id in documents:
        document = {"version": "test", "units": [unit]}
        if ordinary:
            document["reinforcements"] = reinforcement_id
        source = make_source(filename, json.dumps(document).encode())
        assert source is not None
        sources.append(source)

    normalized = normalize_master(merge_sources(sources))
    normalized["armyMetadata"] = {
        "sourceFile": "metadata.json",
        "sourceSha256": "test-metadata",
        "data": {
            "factions": [
                {"id": 101, "name": "Main Army", "discontinued": True},
                {"id": 102, "name": "Sectorial", "discontinued": False},
                {"id": 198, "name": "Reinforcements", "discontinued": False},
                {"id": 901, "name": "Non-Aligned Armies", "discontinued": False},
                {"id": 902, "name": "Independent Army", "discontinued": False},
            ]
        },
    }
    normalized["tables"]["metadata_factions"] = [
        {"id": 101, "parent": 101, "name": "Main Army", "slug": "main-army"},
        {"id": 102, "parent": 101, "name": "Sectorial", "slug": "sectorial"},
        {"id": 198, "parent": 101, "name": "Reinforcements", "slug": "reinforcements"},
        {
            "id": 901,
            "parent": 900,
            "name": "Non-Aligned Armies",
            "slug": "non-aligned-armies",
        },
        {"id": 902, "parent": 901, "name": "Independent Army", "slug": "independent-army"},
    ]
    database_path = tmp_path / "roles.db"
    export_database(normalized, database_path)
    role_app = create_app(database_path)

    status, _, body = request(role_app, "/api/armies")
    assert status == 200
    armies = {item["id"]: item for item in json.loads(body)["items"]}
    assert armies[101]["role"] == "main"
    assert armies[102]["role"] == "sectorial"
    assert armies[102]["group_id"] == 101
    assert armies[198]["role"] == "reinforcement"
    assert armies[198]["parent_army_ids"] == [101]
    assert armies[198]["parent_armies"] == [
        {"id": 101, "name": "Main Army", "slug": "main", "public_slug": "main"}
    ]
    assert armies[101]["discontinued"] is True
    assert armies[101]["out_of_catalog"] is True
    assert armies[102]["discontinued"] is False
    assert armies[102]["out_of_catalog"] is False
    assert armies[198]["discontinued"] is False
    assert armies[198]["out_of_catalog"] is True
    assert armies[101]["reinforcement_sections"] == [
        {
            "id": 198,
            "name": "Reinforcements",
            "slug": "main-reinforcements",
            "public_slug": "main-reinforcements",
        }
    ]
    assert armies[902]["role"] == "non_aligned"
    assert armies[902]["group_id"] == 901
    assert armies[901]["role"] == "grouping"
    assert armies[901]["playable"] is False

    status, _, body = request(role_app, "/api/units")
    assert status == 200
    unit_payload = json.loads(body)["items"][0]
    assert unit_payload["main_army_id"] == 101
    assert unit_payload["main_army_slug"] == "main"
    assert unit_payload["display_army_id"] == 101
    assert unit_payload["display_army_slug"] == "main"
    assert unit_payload["main_faction"]["public_slug"] == "main"
    assert unit_payload["display_faction"]["public_slug"] == "main"
    assert {army["id"]: army["public_slug"] for army in unit_payload["armies"]} == {
        101: "main",
        102: "sectorial",
        901: "non-aligned",
        902: "independent",
    }

    status, _, body = request(role_app, "/api/units/1")
    assert status == 200
    detail = json.loads(body)
    detail_armies = {army["id"]: army for army in detail["armies"]}
    assert detail_armies[198]["role"] == "reinforcement"
    assert detail_armies[198]["parent_armies"] == [
        {"id": 101, "name": "Main Army", "slug": "main", "public_slug": "main"}
    ]
    assert detail_armies[101]["reinforcement_sections"] == [
        {
            "id": 198,
            "name": "Reinforcements",
            "slug": "main-reinforcements",
            "public_slug": "main-reinforcements",
        }
    ]

    status, _, body = request(role_app, "/api/units/1", query="reinforcement=0")
    assert status == 200
    detail = json.loads(body)
    detail_armies = {army["id"]: army for army in detail["armies"]}
    assert detail_armies[101]["presentation_visible"] is True
    assert detail_armies[198]["presentation_visible"] is False
    assert detail_armies[198]["presentation_requested"] is False

    status, _, body = request(
        role_app, "/api/units/1", query="reinforcement=0&army_id=198"
    )
    assert status == 200
    detail = json.loads(body)
    detail_armies = {army["id"]: army for army in detail["armies"]}
    assert detail_armies[198]["presentation_visible"] is True
    assert detail_armies[198]["presentation_requested"] is True

    for army_ref in ("901", "non-aligned"):
        status, _, body = request(role_app, "/api/units", query=f"army_id={army_ref}")
        assert status == 400
        assert json.loads(body)["error"] == "Choose a playable Army list to browse its units."
        assert b"grouping-only identity" not in body


def test_army_filter_uses_actual_occurrences(app: Callable) -> None:
    for army_ref, expected in [
        (101, {1, 3}),
        ("zulu-company", {1, 3}),
        (201, {1, 2}),
        ("alpha-company", {1, 2}),
    ]:
        status, _, body = request(
            app, "/api/units", query=urlencode({"army_id": army_ref, "mercs": 1})
        )
        assert status == 200
        payload = json.loads(body)
        assert payload["total"] == 2
        assert {item["id"] for item in payload["items"]} == expected
        shared = next(item for item in payload["items"] if item["id"] == 1)
        assert set(shared["army_ids"]) == {101, 201}
        assert {army["id"] for army in shared["armies"]} == {101, 201}


def test_declared_faction_membership_is_distinct_and_navigable(
    tmp_path: Path, app_database_template: Path
) -> None:
    database_path = tmp_path / "declared-membership.db"
    shutil.copy2(app_database_template, database_path)
    with sqlite3.connect(database_path) as connection:
        connection.execute(
            "INSERT INTO unit_factions (unit_id, faction_id, position) VALUES (?, ?, ?)",
            (3, 907, 2),
        )
    _refresh_published_content_checksum(database_path)
    membership_app = create_app(database_path)

    status, _, body = request(membership_app, "/api/units/3")
    assert status == 200
    unit = json.loads(body)
    memberships = {item["source_faction_id"]: item for item in unit["declared_factions"]}
    assert memberships[201] == {
        "source_faction_id": 201,
        "source_unit_ids": [3],
        "application_army_id": 201,
        "name": "Alpha Company",
        "has_army_list": True,
        "available": False,
    }
    assert memberships[907] == {
        "source_faction_id": 907,
        "source_unit_ids": [3],
        "application_army_id": None,
        "name": "Faction 907",
        "has_army_list": False,
        "available": False,
    }

    status, _, body = request(membership_app, "/api/units", query="declared_faction_id=201&mercs=1")
    assert status == 200
    payload = json.loads(body)
    assert {item["id"] for item in payload["items"]} == {2, 3}
    assert payload["declared_faction"] == {
        "source_faction_id": 201,
        "application_army_id": 201,
        "name": "Alpha Company",
        "has_army_list": True,
    }

    status, _, body = request(membership_app, "/api/units", query="declared_faction_id=907&mercs=1")
    assert status == 200
    payload = json.loads(body)
    assert [item["id"] for item in payload["items"]] == [3]
    assert payload["declared_faction"] == {
        "source_faction_id": 907,
        "application_army_id": None,
        "name": "Faction 907",
        "has_army_list": False,
    }


def test_global_pagination_counts_unique_units(app: Callable) -> None:
    status, _, body = request(app, "/api/units")
    assert status == 200
    all_units = json.loads(body)
    assert all_units["total"] == 2
    assert all_units["limit"] == 50
    assert all_units["offset"] == 0
    expected_ids = [item["id"] for item in all_units["items"]]
    assert len(set(expected_ids)) == 2

    paged_ids = []
    for offset in range(3):
        status, _, body = request(app, "/api/units", query=f"limit=1&offset={offset}")
        assert status == 200
        page = json.loads(body)
        assert (page["total"], page["limit"], page["offset"]) == (2, 1, offset)
        paged_ids.extend(item["id"] for item in page["items"])
    assert paged_ids == expected_ids

    status, _, body = request(app, "/api/units", query="order=desc")
    assert status == 200
    assert [item["id"] for item in json.loads(body)["items"]] == list(reversed(expected_ids))


def test_unit_details_api_exposes_include_relationships(
    tmp_path: Path, app_database_template: Path
) -> None:
    database_path = tmp_path / "army.db"
    shutil.copy2(app_database_template, database_path)

    with sqlite3.connect(database_path) as connection:
        payload_id = connection.execute(
            "SELECT loadout_payload_id FROM loadout_payload_occurrences "
            "WHERE army_id = 101 AND unit_id = 1 AND group_id = 1 AND option_id = 1"
        ).fetchone()[0]
        connection.execute(
            "INSERT INTO profile_occurrence_includes "
            "(army_id, unit_id, group_id, profile_id, position, "
            "target_loadout_payload_id, quantity, raw) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            (101, 1, 1, 1, 1, payload_id, 2, None),
        )
        connection.execute(
            "INSERT INTO loadout_occurrence_includes "
            "(army_id, unit_id, group_id, option_id, position, "
            "target_loadout_payload_id, quantity, raw) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            (101, 1, 1, 1, 1, payload_id, 1, None),
        )
        connection.execute(
            "INSERT INTO unit_options "
            "(unit_id, option_id, position, name, points, swc, minis, disabled) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            (1, 7, 1, "Ranger pair", 50, "1.5", 2, False),
        )
        connection.execute(
            "INSERT INTO unit_option_orders "
            "(unit_id, option_id, position, order_type, list_count, total_count) "
            "VALUES (?, ?, ?, ?, ?, ?)",
            (1, 7, 1, "REGULAR", 2, 2),
        )
        connection.execute(
            "INSERT INTO unit_option_include_targets "
            "(unit_id, option_id, position, target_army_id, "
            "target_loadout_payload_id, quantity, raw) VALUES (?, ?, ?, ?, ?, ?, ?)",
            (1, 7, 1, 101, payload_id, 1, None),
        )
    _refresh_published_content_checksum(database_path)

    include_app = create_app(database_path)
    status, _, body = request(include_app, "/api/units/ranger-prototype")

    assert status == 200
    unit = json.loads(body)
    army = next(item for item in unit["armies"] if item["id"] == 101)
    assert army["profiles"][0]["includes"] == [
        {
            "loadout_payload_id": payload_id,
            "name": "Rifle loadout",
            "quantity": 2,
            "army_id": 101,
        }
    ]
    assert army["loadouts"][0]["includes"] == [
        {
            "loadout_payload_id": payload_id,
            "name": "Rifle loadout",
            "quantity": 1,
            "army_id": 101,
        }
    ]
    assert army["loadouts"][0]["loadout_payload_ids"] == [payload_id]
    assert army["unit_option_includes"] == [
        {
            "option_id": 7,
            "name": "Ranger pair",
            "source_unit_id": 1,
            "includes": [
                {
                    "loadout_payload_id": payload_id,
                    "name": "Rifle loadout",
                    "quantity": 1,
                    "army_id": 101,
                }
            ],
        }
    ]
    assert army["composite_options"] == [
        {
            "option_id": 7,
            "name": "Ranger pair",
            "source_unit_id": 1,
            "points": 50,
            "swc": "1.5",
            "minis": 2,
            "disabled": False,
            "compatible": None,
            "habilities": None,
            "orders": [{"type": "REGULAR", "list": 2, "total": 2}],
            "order_presentations": [
                {
                    "label": "Regular Order",
                    "symbol_descriptor": {
                        "type": "regular",
                        "symbol_path": "orders/regular.svg",
                        "label": "Regular Order",
                        "help_key": "training-orders",
                    },
                }
            ],
            "includes": [
                {
                    "loadout_payload_id": payload_id,
                    "name": "Rifle loadout",
                    "quantity": 1,
                    "army_id": 101,
                }
            ],
        }
    ]


def test_unit_rule_filters_match_profiles_and_loadouts(app: Callable) -> None:
    for parameter in (
        "skill_id=11",
        "equipment_id=21",
        "weapon_id=31",
        "skill_id=stealth",
        "equipment_id=medikit",
        "weapon_id=combi-rifle",
    ):
        status, _, body = request(app, "/api/units", query=parameter)
        assert status == 200
        assert {item["id"] for item in json.loads(body)["items"]} == {1}

    status, _, body = request(app, "/api/units", query="skill_id=stealth&weapon_id=combi-rifle")
    assert status == 200
    assert {item["id"] for item in json.loads(body)["items"]} == {1}

    status, _, body = request(app, "/api/units", query="skill_id=999")
    assert status == 200
    assert json.loads(body)["items"] == []


def test_unit_profile_help_is_rules_backed_and_optional(
    app: Callable, tmp_path: Path,
) -> None:
    status, _, body = request(app, "/api/unit-profile-help")
    assert status == 200
    assert json.loads(body) == {"items": [], "attributes": []}

    root = Path(__file__).parents[1]
    rules_app = create_app_from_database_set(root / "data/generated")

    status, _, body = request(rules_app, "/api/unit-profile-help")
    assert status == 200
    payload = json.loads(body)
    items = payload["items"]
    assert {item["id"] for item in payload["attributes"]} == {
        "attribute:mov",
        "attribute:cc",
        "attribute:bs",
        "attribute:ph",
        "attribute:wip",
        "attribute:arm",
        "attribute:bts",
        "attribute:vita",
        "attribute:str",
        "attribute:ava",
        "attribute:s",
        "attribute:swc",
        "attribute:c",
    }
    assert [item["key"] for item in items] == [
        "unit-profile",
        "attributes",
        "training-orders",
        "troop-type",
        "classification",
        "isc",
        "hackable",
        "peripheral",
        "skills",
        "equipment",
        "weapons",
        "profile-options",
    ]
    assert items[6]["name"] == "Hackable"
    by_key = {item["key"]: item for item in items}
    assert "language-independent name" in by_key["isc"]["summary"]
    assert "O-12 intelligence reporting" in by_key["isc"]["summary"]
    assert by_key["profile-options"]["name"] == "Profiles and Loadouts"
    assert "selectable options" in by_key["profile-options"]["summary"]
    references = [
        token for token in by_key["profile-options"]["summary_tokens"]
        if token["type"] == "reference"
    ]
    assert {token["target"] for token in references} == {
        "skill:peripheral", "attribute:swc", "attribute:c"
    }
    assert all(
        token["public_reference"].get("href")
        or (token["public_reference"].get("catalog") and token["public_reference"].get("id"))
        for token in references
    )
    for key in ("isc", "profile-options"):
        for internal_copy in ("source ", "application identity", "profile rows", "loadout rows"):
            assert internal_copy not in by_key[key]["summary"]


def test_unit_categorical_filters_are_exposed_and_filter_units(app: Callable) -> None:
    status, _, body = request(app, "/api/unit-filters")
    assert status == 200
    assert json.loads(body) == {
        "troop_types": [
            {
                "id": 1,
                "slug": "line-trooper",
                "name": "Line Trooper",
                "display_name": "Line Trooper",
            }
        ],
        "classifications": [
            {"id": 1, "slug": "light-infantry", "name": "Light Infantry"}
        ],
        "characteristics": [],
        "numeric": {
            "ava": {
                "exact_values": ["2"],
                "range": {"min": 2, "max": 2, "step": 1},
            },
            "points": {
                "exact_values": ["20"],
                "range": {"min": 20, "max": 20, "step": 1},
            },
            "swc": {
                "exact_values": ["0"],
                "range": {"min": 0.0, "max": 0.0, "step": 0.5},
            },
        },
    }

    for query in (
        "troop_type=1",
        "troop_type=line-trooper",
        "classification=1",
        "classification=light-infantry",
        "troop_type=line-trooper&classification=light-infantry",
    ):
        status, _, body = request(app, "/api/units", query=query)
        assert status == 200
        assert {item["id"] for item in json.loads(body)["items"]} == {1}

    status, _, body = request(app, "/api/units", query="characteristic=hackable")
    assert status == 200
    assert json.loads(body)["items"] == []


def test_unit_numeric_filters_support_exact_values_and_ranges(app: Callable) -> None:
    matching_queries = (
        "ava=2",
        "ava_min=1&ava_max=2",
        "points=20",
        "points_min=19&points_max=20",
        "swc=0",
        "swc_min=0&swc_max=0",
    )
    for query in matching_queries:
        status, _, body = request(app, "/api/units", query=query)
        assert status == 200
        assert {item["id"] for item in json.loads(body)["items"]} == {1}

    for query in ("ava=total", "ava_min=3", "points_max=19", "swc_min=0.5"):
        status, _, body = request(app, "/api/units", query=query)
        assert status == 200
        assert json.loads(body)["items"] == []



def test_unit_extended_results_are_opt_in_and_include_profile_context(app: Callable) -> None:
    status, _, body = request(app, "/api/units")
    assert status == 200
    normal = next(item for item in json.loads(body)["items"] if item["id"] == 1)
    assert "profiles" not in normal
    assert "general_profiles" not in normal

    status, _, body = request(app, "/api/units", query="extended=1")
    assert status == 200
    item = next(item for item in json.loads(body)["items"] if item["id"] == 1)
    profile = item["profiles"][0]
    assert profile["name"] == "Ranger Profile"
    assert profile["type"] == "Line Trooper"
    assert profile["type_label"] == "Line Trooper"
    assert profile["classification"] == "Light Infantry"
    assert profile["characteristic_presentations"] == []
    assert "loadouts" not in profile
    assert "skills" not in profile
    status, _, detail_body = request(
        app, "/api/units/1", query="mercs=0&specops=0&teamops=0&reinforcement=0",
    )
    assert status == 200
    general = item["general_profiles"]
    assert len(general) == 1
    assert [
        {key: value for key, value in row.items() if key != "availability"}
        for row in general
    ] == [
        row for row in json.loads(detail_body)["general_profiles"]
        if row["presentation_visible"]
    ]
    shared = general[0]["shared_items"]
    assert shared["skills"][0]["name"] == "Stealth"
    assert shared["skills"][0]["extras"][0]["name"] == "+3"
    assert shared["equipment"][0]["name"] == "Medikit"
    assert shared["equipment"][0]["quantity"] == 2
    assert shared["weapons"][0]["quantity"] == 2
    assert shared["weapons"][0]["extras"][0]["name"] == "AP"
    assert general[0]["availability"] == [
        {"army_id": 101, "ava": "2"}, {"army_id": 201, "ava": "2"},
    ]
    assert {entry["army_id"] for entry in profile["availability"]} == {101, 201}
    assert {entry["ava"] for entry in profile["availability"]} == {2}

    status, _, body = request(app, "/api/units", query="extended=yes")
    assert status == 400
    assert json.loads(body)["error"] == "extended must be 0 or 1"

def test_skill_detail_in_place_enrichment_matches_detached_reference() -> None:
    from infinity_db.army_slugs import enrich_army_references
    from infinity_db.domain_references import enrich_rule_relation_references
    from infinity_db.maintained_text_references import enrich_maintained_text_references
    from infinity_db.unit_slugs import enrich_nested_unit_slugs

    application = create_app(
        Path("data/generated/army.db"),
        rules_database_path=Path("data/generated/rules_n5.db"),
    )
    api = application.api
    original = api.skill_catalog.get_skill("mimetism")
    assert original is not None
    expected = enrich_nested_unit_slugs(api.database, original)
    expected = enrich_army_references(api.database, expected)
    expected = api.symbol_catalog.enrich_nested_units(expected)
    expected = enrich_rule_relation_references(api.database, expected)
    expected = enrich_maintained_text_references(
        api.database, api.rules_database, expected,
        additional_records=api._season_rule_records,
    )
    expected["variant_usage_published"] = api.variant_usage is not None
    expected["comparisons"] = []  # This low-level app has no comparison publication.
    for _ in range(2):
        status, _, body = request(application, "/api/skills/mimetism")
        assert status == 200
        assert json.loads(body) == expected
    assert api.skill_catalog.get_skill("mimetism") == original


def test_unit_profile_help_uses_only_attribute_entries_and_caches_payload(monkeypatch) -> None:
    application = create_app(
        Path("data/generated/army.db"),
        rules_database_path=Path("data/generated/rules_n5.db"),
    )
    expected = [
        item for item in application.api.glossary_catalog.embedded_entries()
        if item["domain_slug"] == "attributes"
    ]
    # A fresh app must not build the full Glossary to serve this projection.
    fresh = create_app(
        Path("data/generated/army.db"),
        rules_database_path=Path("data/generated/rules_n5.db"),
    )

    def unexpected(*args, **kwargs):
        pytest.fail("Unit Profile help must not construct the full Glossary")

    monkeypatch.setattr(fresh.api.glossary_catalog, "entries", unexpected)
    status, _, body = request(fresh, "/api/unit-profile-help")
    assert status == 200
    payload = json.loads(body)
    assert payload["attributes"] == expected
    assert payload["items"]
    monkeypatch.setattr(fresh.api.glossary_catalog, "attribute_entries", unexpected)
    status, _, repeated = request(fresh, "/api/unit-profile-help")
    assert status == 200
    assert repeated == body


def test_unit_explorer_capacity_scenario_against_current_snapshot() -> None:
    from urllib.parse import urlsplit

    from tools.performance.capacity_test import discover_scenario

    application = create_app(
        Path("data/generated/army.db"),
        rules_database_path=Path("data/generated/rules_n5.db"),
    )

    def fetch(path: str) -> Mapping[str, Any]:
        parsed = urlsplit(path)
        status, _, body = request(application, parsed.path, query=parsed.query)
        assert status == 200, path
        if not parsed.path.startswith("/api/"):
            return {}
        payload = json.loads(body)
        assert isinstance(payload, dict), path
        return payload

    _, cases = discover_scenario(
        "http://example.invalid", timeout=10,
        fetch_json=lambda _base_url, path: fetch(path),
        scenario="unit-explorer",
    )
    for case in cases:
        payload = fetch(case.path)
        if case.name == "explorer-filters":
            assert payload["catalogs"]["skills"]
        elif case.name.startswith("explorer-extended"):
            assert payload["items"]
            assert all("general_profiles" in item for item in payload["items"])
        elif case.path.startswith("/api/units?"):
            assert "prospective_counts" in payload
            assert "army_usage_counts" in payload


def test_unit_filter_catalogs_match_public_catalog_identities(monkeypatch) -> None:
    application = create_app(
        Path("data/generated/army.db"),
        rules_database_path=Path("data/generated/rules_n5.db"),
    )
    status, _, body = request(application, "/api/unit-filters")
    assert status == 200
    original = json.loads(body)
    status, _, body = request(application, "/api/unit-filters", query="catalogs=0")
    assert status == 200
    assert json.loads(body) == original
    status, _, body = request(application, "/api/unit-filters", query="catalogs=invalid")
    assert status == 400

    def unexpected_usage_query(*args, **kwargs):
        pytest.fail("Filter initialization must not calculate catalog usage")

    with monkeypatch.context() as patch:
        patch.setattr(application.database, "list_catalog_items", unexpected_usage_query)
        patch.setattr(application.equipment_catalog, "_units_for_encoding", unexpected_usage_query)
        status, _, body = request(application, "/api/unit-filters", query="catalogs=1")
        assert status == 200
    payload = json.loads(body)
    catalogs = payload.pop("catalogs")
    assert payload == original
    for catalog, options in catalogs.items():
        status, _, body = request(application, f"/api/{catalog}")
        assert status == 200
        assert options == [
            {key: value for key, value in item.items()
             if key in {"id", "name", "slug", "source_ids"}}
            for item in json.loads(body)["items"]
        ]


def test_materialized_extended_profiles_preserve_detail_and_availability(monkeypatch) -> None:
    from infinity_db.unit_presentation import extended_general_profiles

    application = create_app(
        Path("data/generated/army.db"),
        rules_database_path=Path("data/generated/rules_n5.db"),
    )
    # Several real Units, including a multi-profile Unit and an optional-only path.
    flags = (
        "mercs=0&specops=0&teamops=0&reinforcement=0",
        "mercs=1&specops=1&teamops=1&reinforcement=1",
    )
    original = application.api._present_unit
    calls = []
    detail_projections = []

    def present(*args, **kwargs):
        calls.append(kwargs.get("general_only", False))
        detail_projections.append(kwargs.get("materialized_general_profiles"))
        return original(*args, **kwargs)
    monkeypatch.setattr(application.api, "_present_unit", present)
    for settings in flags:
        query = f"limit=10&extended=1&matching_scope=profile&{settings}"
        status, _, body = request(application, "/api/units", query=query)
        assert status == 200
        first = json.loads(body)
        assert first["items"]
        calls_after_first = len(calls)
        # A different page size uses the stored projection, not a cached list response.
        status, _, body = request(
            application, "/api/units", query=query.replace("limit=10", "limit=5"),
        )
        assert status == 200
        second = json.loads(body)
        assert second["items"] == first["items"][:5]
        assert len(calls) == calls_after_first
        for item in first["items"]:
            status, _, body = request(application, f"/api/units/{item['id']}", query=settings)
            assert status == 200
            detail = json.loads(body)
            # History belongs to the detail cards, not the current Explorer projection.
            assert all("history" not in profile for profile in item["general_profiles"])
            for profile in detail["general_profiles"]:
                profile.pop("history", None)
            assert item["general_profiles"] == extended_general_profiles(detail)
    assert calls.count(True) == 0
    assert calls.count(False) == 20
    assert all(profiles is not None for profiles in detail_projections)


@pytest.mark.parametrize("mask", range(16))
def test_extended_general_projection_matches_all_current_units(mask: int) -> None:
    from infinity_db.general_profile_storage import flags_for_mask
    from infinity_db.unit_presentation import extended_general_profiles

    application = create_app(
        Path("data/generated/army.db"),
        rules_database_path=Path("data/generated/rules_n5.db"),
    )
    api = application.api
    flags = flags_for_mask(mask)
    units = api.database.list_units(
        limit=10_000, _unbounded=True, mercs=flags["mercs"], specops=flags["specops"],
        teamops=flags["teamops"], reinforcement=flags["reinforcement"],
    )["items"]
    assert units
    ids = [item["id"] for item in units]
    selected_flags = frozenset(flag for flag, value in flags.items() if value)
    published = api.database.general_profiles(ids, selected_flags, for_detail=True)
    explorer = api.database.general_profiles(ids, selected_flags)
    assert published is not None and explorer is not None
    for item in units:
        detail = api.database.get_unit(item["id"])
        assert detail is not None
        expected = api._present_unit(detail, optional_filters=flags)
        actual = api._present_unit(
            detail, optional_filters=flags,
            materialized_general_profiles=published[item["id"]],
        )
        assert actual == expected, (mask, item["name"])
        assert explorer[item["id"]] == extended_general_profiles(expected), (mask, item["name"])


def test_optional_unit_modes_are_excluded_until_selected(app: Callable) -> None:
    status, _, body = request(app, "/api/units", query="army_id=101")
    assert status == 200
    assert {item["id"] for item in json.loads(body)["items"]} == {1}

    status, _, body = request(app, "/api/units", query="army_id=101&mercs=1")
    assert status == 200
    assert {item["id"] for item in json.loads(body)["items"]} == {1, 3}

    status, _, body = request(app, "/api/units", query="army_id=101&specops=1")
    assert status == 200
    payload = json.loads(body)
    assert {item["id"] for item in payload["items"]} == {1, 4}
    assert payload["availability"] == {
        "shown": 2,
        "available": 4,
        "filtered": 2,
        "categories": {
            "standard": {"shown": 1, "filtered": 0},
            "mercs": {"shown": 0, "filtered": 1},
            "specops": {"shown": 1, "filtered": 0},
            "teamops": {"shown": 0, "filtered": 1},
            "reinforcement": {"shown": 0, "filtered": 0},
        },
    }

    status, _, body = request(app, "/api/units", query="army_id=101&teamops=1")
    assert status == 200
    assert {item["id"] for item in json.loads(body)["items"]} == {1, 5}

    status, _, body = request(app, "/api/units", query="army_id=101&mercs=1&specops=1&teamops=1")
    assert status == 200
    assert {item["id"] for item in json.loads(body)["items"]} == {1, 3, 4, 5}

    status, _, body = request(app, "/api/units", query="army_id=201")
    assert status == 200
    assert {item["id"] for item in json.loads(body)["items"]} == {1, 2}

    status, _, body = request(app, "/api/units", query="army_id=198")
    assert status == 200
    assert {item["id"] for item in json.loads(body)["items"]} == set()

    status, _, body = request(app, "/api/units", query="army_id=198&reinforcement=1")
    assert status == 200
    assert {item["id"] for item in json.loads(body)["items"]} == {6}


def test_unit_history_is_optional_and_snapshot_bound(
    app_database_template: Path, tmp_path: Path,
) -> None:
    from hashlib import sha256

    database = app_database_template
    projection = tmp_path / "history.json"
    change = {
        "date": "2025-10-15", "scope": "", "category": "Characteristics",
        "actions": [{"action": "Changed", "text": "BS: 11 → 12"}],
    }
    document = {
        "formatVersion": 1,
        "armyDatabaseSha256": sha256(database.read_bytes()).hexdigest(),
        "units": {"1": {
            "general": {"profile ranger": [change]},
            "armies": {"101": [], "201": [change]},
            "unmatched": [{"name": "Former Army", "changes": [change]}],
        }},
    }
    projection.write_text(json.dumps(document), encoding="utf-8")
    ordinary = create_app(database)
    status, _, body = request(ordinary, "/api/units/1")
    assert status == 200
    assert "historical_contexts" not in json.loads(body)
    selected = create_app(database, history_path=projection)
    status, headers, body = request(selected, "/api/units/1")
    assert status == 200
    assert headers["cache-control"] == "no-store"
    assert "etag" not in headers
    unit = json.loads(body)
    assert unit["general_profiles"][0]["history"] == [change]
    assert {army["id"]: army["history"] for army in unit["armies"]} == {
        101: [], 201: [change],
    }
    assert unit["historical_contexts"] == document["units"]["1"]["unmatched"]
    status, _, explicit = request(selected, "/api/units/1", query="history=1")
    assert status == 200 and json.loads(explicit) == unit
    status, headers, omitted = request(selected, "/api/units/1", query="history=0")
    assert status == 200 and headers["cache-control"] == "no-store"
    assert json.loads(omitted) == json.loads(request(ordinary, "/api/units/1")[2])
    assert json.loads(request(selected, "/api/units/1")[2]) == unit
    for query in ("history=", "history=true", "history=2", "history=0&history=1"):
        assert request(selected, "/api/units/1", query=query)[0] == 400
    assert request(selected, "/api/units/no-such-unit", query="history=0")[0] == 404
    document["armyDatabaseSha256"] = "wrong"
    projection.write_text(json.dumps(document), encoding="utf-8")
    with pytest.raises(ValueError, match="does not match"):
        create_app(database, history_path=projection)


def test_unit_history_disclosures_on_real_page(app_database_template: Path, tmp_path: Path) -> None:
    from hashlib import sha256

    from tools.browser_wsgi_transport import route_browser_page

    api = pytest.importorskip("playwright.sync_api")
    change = {
        "date": "2025-10-15", "scope": "", "category": "Characteristics",
        "actions": [{"action": "Changed", "text": "BS: 11 → 12"}],
    }
    same_date = {
        **change, "category": "Skills",
        "actions": [
            {"action": "Gained", "text": "Dodge"},
            {"action": "Lost", "text": "Berserk"},
        ],
    }
    later = {**change, "date": "2025-11-15"}
    projection = tmp_path / "history.json"
    projection.write_text(json.dumps({
        "formatVersion": 1,
        "armyDatabaseSha256": sha256(app_database_template.read_bytes()).hexdigest(),
        "units": {"1": {
            "general": {"profile ranger": [change, same_date, later]},
            "armies": {"101": [], "201": [{**change, "scope": "Loadout A",
                                         "category": "Costs"}]},
            "unmatched": [
                {"name": "Former Army", "changes": [change, same_date]},
                {"name": "Another Former Army", "changes": [change]},
            ],
        }},
    }), encoding="utf-8")
    app = create_app(app_database_template, history_path=projection)
    with api.sync_playwright() as driver:
        try:
            browser = driver.chromium.launch()
        except Exception as exc:
            if "Executable doesn't exist" in str(exc):
                pytest.skip(f"Chromium unavailable: {exc}")
            raise
        try:
            for width, theme in ((1280, "light"), (390, "dark")):
                page = browser.new_page(viewport={"width": width, "height": 900})
                route_browser_page(page, app, "http://infinitydb-browser.test")
                page.goto("http://infinitydb-browser.test/units/ranger-prototype")
                general = page.locator(".general-profile .unit-history").first
                general.wait_for()
                assert general.get_attribute("open") is None
                assert page.locator(".army-profile .unit-history").count() == 2
                assert page.locator(".unit-history[open]").count() == 0
                assert page.locator(".unit-history-change").count() == 0
                assert page.locator(".unit-history > div.unit-history-body").count() == 0
                page.evaluate("(theme) => document.documentElement.dataset.theme = theme", theme)
                assert general.locator(":scope > summary").inner_text() == (
                    "History · 2 updates · 4 changes"
                )
                empty = page.locator(".army-profile .unit-history--empty")
                empty.locator("xpath=..").evaluate("(army) => army.open = true")
                empty_summary = empty.locator(":scope > summary")
                assert empty_summary.inner_text() == "History · No confirmed updates"
                assert empty_summary.evaluate("""element => {
                    const style = getComputedStyle(element);
                    const label = element.querySelector(".unit-history-count");
                    return style.color === getComputedStyle(label).color
                        && style.fontWeight === "400";
                }""")
                empty_summary.focus()
                empty_summary.press("Enter")
                empty.get_by_text(
                    "No changes have been confirmed in the available history for this Army."
                ).wait_for(state="visible")
                empty_summary.press("Enter")
                assert empty.get_attribute("open") is None

                army_history = page.locator(".army-profile .unit-history:not(.unit-history--empty)")
                army_history.locator("xpath=..").evaluate("(army) => army.open = true")
                assert army_history.locator(":scope > summary").inner_text() == (
                    "History · 1 update · 1 change"
                )
                other = page.locator(".unit-history").filter(
                    has=page.locator(":scope > summary", has_text="Other historical contexts"),
                )
                assert other.locator(":scope > summary").inner_text() == (
                    "Other historical contexts · 2 updates · 4 changes"
                )
                other.locator(":scope > summary").click()
                assert other.locator("section > .unit-history > summary").all_inner_texts() == [
                    "History · 1 update · 3 changes", "History · 1 update · 1 change",
                ]
                former = other.locator("section > .unit-history").first
                former.locator(":scope > summary").click()
                former.locator(".unit-history-change").first.wait_for(state="visible")
                general.locator(":scope > summary").click()
                general.locator(".unit-history-date").first.wait_for(state="visible")
                assert general.locator(".unit-history-date").count() == 2
                assert general.locator(".unit-history-change").count() == 4
                assert general.get_by_text("BS: 11 → 12").first.is_visible()
                assert general.get_by_text("2025-10-15").is_visible()
                assert page.locator(".unit-history-change").count() == 7
                general.locator(":scope > summary").click()
                general.locator(":scope > summary").click()
                assert general.locator(".unit-history-change").count() == 4
                page.evaluate("""() => {
                    const toggle = document.querySelector('#distance-unit-toggle');
                    toggle.checked = !toggle.checked;
                    toggle.dispatchEvent(new Event('change', {bubbles: true}));
                }""")
                general.locator(".unit-history-change").first.wait_for(state="visible")
                former.locator(".unit-history-change").first.wait_for(state="visible")
                assert page.locator(".unit-history[open]").count() == 3
                assert page.locator(".unit-history-change").count() == 7
                assert army_history.locator(".unit-history-body").count() == 0
                assert empty.locator(".unit-history-body").count() == 0
                assert page.evaluate("document.documentElement.scrollWidth <= innerWidth + 1")
                page.close()
        finally:
            browser.close()


def test_published_go_pod_history_distances():
    from tools.browser_wsgi_transport import route_browser_page

    generated = Path(__file__).resolve().parents[1] / "data/generated"
    database = Database(generated / "army.db")
    with database._connect() as connection:
        candidates = connection.execute(
            "SELECT unit_id, body FROM unit_history_payloads "
            "WHERE body LIKE '%Super-Jump%' AND body LIKE '%7.5%' AND body LIKE '%20%'"
        ).fetchall()
    units = [(database.get_unit(row[0]), json.loads(row[1])) for row in candidates]
    matches = [(unit, body) for unit, body in units if unit is not None
               and ("go-pod" in unit["name"].casefold()
                    or "go-pod" in json.dumps(body).casefold())]
    assert len(matches) == 1, [unit["name"] for unit, _ in units if unit]
    unit, body = matches[0]
    assert unit is not None
    changes = [
        *[change for rows in body["general"].values() for change in rows],
        *[change for rows in body["armies"].values() for change in rows],
        *[change for context in body["unmatched"] for change in context["changes"]],
    ]
    parts = [part for change in changes for action in change["actions"]
             for part in action.get("parts", []) if isinstance(part, dict)]
    for value in (7.5, 20):
        assert any(p["kind"] == "distance" and float(p["value"]) == value
                   for p in parts), parts
    api = pytest.importorskip("playwright.sync_api")
    app = create_app_from_database_set(generated)
    with api.sync_playwright() as driver:
        try:
            browser = driver.chromium.launch()
        except Exception as exc:
            if "Executable doesn't exist" in str(exc):
                pytest.skip(f"Chromium unavailable: {exc}")
            raise
        page = browser.new_page(viewport={"width": 1280, "height": 900})
        origin = "http://infinitydb-history.test"
        route_browser_page(page, app, origin)
        try:
            page.goto(f"{origin}/units/{unit['slug']}")
            page.locator(".unit-history").first.wait_for()
            page.locator("main details").evaluate_all(
                "(nodes) => nodes.forEach(n => n.open = true)"
            )
            history = page.locator(".unit-history-change")
            for inches, expected in (
                (False, ["Super-Jump (7.5 cm)", "Jump (20 cm)"]),
                (True, ['Super-Jump (3")', 'Jump (8")']),
            ):
                page.evaluate("""inches => {
                    const toggle = document.querySelector('#distance-unit-toggle');
                    toggle.checked = inches;
                    toggle.dispatchEvent(new Event('change', {bubbles: true}));
                }""", inches)
                for label in expected:
                    history.filter(has_text=label).first.wait_for(state="visible")
                    assert any(label in value for value in history.all_inner_texts()), label
                    assert history.filter(has_text=label).first.is_visible()
        finally:
            page.close()
            browser.close()


def test_unit_details_are_available_by_id(app: Callable) -> None:
    status, _, body = request(app, "/api/units/1")
    assert status == 200
    unit = json.loads(body)
    assert unit["name"] == "Alpha Ranger"
    assert unit["slug"] == "ranger-prototype"
    assert unit["public_slug"] == "ranger-prototype"
    assert {army["id"] for army in unit["armies"]} == {101, 201}
    assert {army["id"]: army["public_slug"] for army in unit["armies"]} == {
        101: "zulu-company",
        201: "alpha-company",
    }
    for army in unit["armies"]:
        assert army["profiles"][0]["type"] == "Line Trooper"
        assert army["profiles"][0]["classification"] == "Light Infantry"
        assert army["profiles"][0]["profile_identity"] == "profile ranger"
        assert army["profiles"][0]["display_name"] == army["profiles"][0]["name"]
        assert army["profiles"][0]["skills"] == [
            {
                "id": 11,
                "name": "Stealth",
                "slug": "stealth",
                "quantity": None,
                "extras": [{"id": 41, "name": "+3"}],
            }
        ]
        assert army["profiles"][0]["equipment"] == [
            {
                "id": 21,
                "name": "Medikit",
                "slug": "medikit",
                "quantity": 2,
                "extras": [{"id": 42, "name": "Mimetism"}],
            }
        ]
        assert army["profiles"][0]["weapons"] == [
            {
                "id": 31,
                "name": "Combi Rifle",
                "slug": "combi-rifle",
                "quantity": None,
                "extras": [{"id": 43, "name": "AP"}],
            }
        ]
        assert army["loadouts"][0]["orders"] == [{"type": "regular", "list": 1, "total": 1}]
        assert army["loadouts"][0]["skills"] == [
            {
                "id": 11,
                "name": "Stealth",
                "slug": "stealth",
                "quantity": None,
                "extras": [{"id": 41, "name": "+3"}],
            }
        ]
        assert army["loadouts"][0]["equipment"] == [
            {
                "id": 21,
                "name": "Medikit",
                "slug": "medikit",
                "quantity": None,
                "extras": [{"id": 42, "name": "Mimetism"}],
            }
        ]
        assert army["loadouts"][0]["weapons"] == [
            {
                "id": 31,
                "name": "Combi Rifle",
                "slug": "combi-rifle",
                "quantity": 2,
                "extras": [{"id": 43, "name": "AP"}],
            }
        ]
        assert army["profiles"][0]["type_label"] == "Line Trooper"
        assert army["profiles"][0]["characteristic_presentations"] == []
        assert army["availability_badges"] == []
        assert army["profiles"][0]["specific_items"]["skills"] == []
        assert army["profiles"][0]["specific_items"]["equipment"] == []
        assert army["loadouts"][0]["symbol_descriptors"] == []

    assert unit["general_profiles"] == [
        {
            "profile_identity": "profile ranger",
            "display_name": "Ranger Profile",
            "stats": {
                "move_1": None,
                "move_2": None,
                "is_structure": None,
                "cc": None,
                "bs": None,
                "ph": None,
                "wip": None,
                "arm": None,
                "bts": None,
                "vitality": None,
                "silhouette": None,
            },
            "order_type": "regular",
            "type": "Line Trooper",
            "type_label": "Line Trooper",
            "classification": "Light Infantry",
            "occurrence_count": 2,
            "reinforcement_only": False,
            "symbol_path": None,
            "shared_items": {
                "skills": [army["profiles"][0]["skills"][0]],
                "equipment": [army["profiles"][0]["equipment"][0]],
                "weapons": [army["loadouts"][0]["weapons"][0]],
            },
            "different_stat_labels": [],
            "symbol_descriptors": [
                {
                    "type": "regular",
                    "symbol_path": "orders/regular.svg",
                    "label": "Regular Order",
                    "help_key": "training-orders",
                }
            ],
            "presentation_visible": True,
        }
    ]
    status, headers, body = request(app, "/units/1")
    assert status == 200
    assert headers["content-type"].startswith("text/html")
    assert b"unit.js" in body
    assert b'aria-label="InfinityDB navigation"' in body
    assert b'aria-label="Project navigation"' not in body
    assert b"Skip to unit details" in body

    status, headers, slug_page = request(app, "/units/ranger-prototype")
    assert status == 200
    assert headers["content-type"].startswith("text/html")
    assert b"unit.js" in slug_page

    status, headers, slug_body = request(app, "/api/units/ranger-prototype")
    assert status == 200
    assert headers["content-type"].startswith("application/json")
    assert json.loads(slug_body) == unit

    status, _, body = request(app, "/api/units/not-a-unit")
    assert status == 404
    assert json.loads(body)["error"] == "Unit not found"

    status, _, body = request(app, "/api/units/9099")
    assert status == 404
    assert json.loads(body)["error"] == "Unit not found"


def test_unit_details_expose_source_attributed_notes(app: Callable) -> None:
    database_path = app.database.path
    with sqlite3.connect(database_path) as connection:
        connection.execute(
            "UPDATE units SET notes = ? WHERE id = ?",
            ("Only this source variant has this restriction.", 1),
        )
        connection.execute(
            "INSERT INTO logical_unit_notes (logical_unit_id, source_unit_id, note) "
            "VALUES (?, ?, ?) "
            "ON CONFLICT(logical_unit_id, source_unit_id) DO UPDATE SET note = excluded.note",
            (1, 1, "Only this source variant has this restriction."),
        )
    _refresh_published_content_checksum(database_path)
    notes_app = create_app(database_path)

    status, _, body = request(notes_app, "/api/units/ranger-prototype")

    assert status == 200
    unit = json.loads(body)
    source_note = next(
        item for item in unit["source_notes"] if item["source_unit_id"] == 1
    )
    assert source_note["source_name"] == "Alpha Ranger"
    assert source_note["note"] == "Only this source variant has this restriction."
    assert source_note["is_representative"] is True
    assert {army["id"] for army in source_note["armies"]} == {101, 201}
    assert all("public_slug" in army for army in source_note["armies"])


def test_unit_details_expose_bidirectional_peripheral_controller_links(
    tmp_path: Path, app_database_template: Path
) -> None:
    database_path = tmp_path / "army.db"
    shutil.copy2(app_database_template, database_path)
    peripheral_app = create_app(database_path)

    with sqlite3.connect(database_path) as connection:
        connection.execute(
            "INSERT INTO application_peripheral_unit_sources "
            "(source_unit_id, logical_unit_id, type_id, source_id, source_name) "
            "VALUES (?, ?, ?, ?, ?)",
            (2, 2, "rule:peripheral-type:cyberplug", "test-source", "Beta Scout"),
        )
        connection.execute(
            "INSERT INTO application_peripheral_controller_access "
            "(id, source_id, controller_kind, army_id, unit_id, group_id, parent_id, "
            "source_name, type_id, relationship) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (
                "peripheral-controller-access:test",
                "test-source",
                "loadout",
                101,
                1,
                1,
                1,
                "Alpha Ranger",
                "rule:peripheral-type:cyberplug",
                "access-pool",
            ),
        )
        connection.execute(
            "INSERT INTO application_peripheral_controller_targets "
            "(access_id, target_logical_unit_id) VALUES (?, ?)",
            ("peripheral-controller-access:test", 2),
        )

    status, _, body = request(peripheral_app, "/api/units/ranger-prototype")
    assert status == 200
    controller = json.loads(body)
    army = next(item for item in controller["armies"] if item["id"] == 101)
    assert army["loadouts"][0]["peripheral_access"] == [
        {
            "id": "peripheral-controller-access:test",
            "type_id": "rule:peripheral-type:cyberplug",
            "type_label": "Cyberplug",
            "relationship": "access-pool",
            "targets": [{"id": 2, "slug": "beta-scout", "name": "Beta Scout"}],
        }
    ]

    status, _, body = request(peripheral_app, "/api/units/2")
    assert status == 200
    target = json.loads(body)
    assert target["peripheral_type_ids"] == ["rule:peripheral-type:cyberplug"]
    assert target["peripheral_types"] == [
        {"id": "rule:peripheral-type:cyberplug", "label": "Cyberplug"}
    ]
    assert target["peripheral_controllers"] == [
        {
            "id": "peripheral-controller-access:test",
            "type_id": "rule:peripheral-type:cyberplug",
            "type_label": "Cyberplug",
            "relationship": "access-pool",
            "controller_kind": "loadout",
            "controller_option_name": "Rifle loadout",
            "army": {"id": 101, "name": "Zulu Company"},
            "controller": {
                "id": 1,
                "slug": "ranger-prototype",
                "name": "Alpha Ranger",
            },
        }
    ]


@pytest.mark.parametrize(
    ("unit_id", "expected_flags"),
    [
        (3, ["mercs"]),
        (4, ["specops"]),
        (5, ["teamops"]),
        (6, ["reinforcement"]),
    ],
)
def test_unit_details_include_occurrence_availability_categories(
    app: Callable,
    unit_id: int,
    expected_flags: list[str],
) -> None:
    status, _, body = request(app, f"/api/units/{unit_id}")
    assert status == 200
    unit = json.loads(body)
    assert unit["armies"][0]["availability_flags"] == expected_flags


def test_unit_detail_query_rejects_unknown_and_duplicate_parameters(
    app: Callable,
) -> None:
    for query in (
        "unknown=1",
        "army_id=101&army_id=101",
        "cache_bust=1&cache_bust=2",
    ):
        status, _, body = request(app, "/api/units/ranger-prototype", query=query)
        assert status == 400
        assert json.loads(body)["error"]

    status, _, body = request(
        app, "/api/units/ranger-prototype", query="army_id=101&cache_bust=1"
    )
    assert status == 200
    assert json.loads(body)["id"] == 1


@pytest.mark.parametrize(
    ("query", "expected_ids"),
    [
        ({"search": "ALPHA"}, {1}),
        ({"search": "explorer"}, {1}),
        ({"search": "profile"}, {1}),
        ({"search": "rifle loadout"}, {1}),
        ({"search": "%", "mercs": 1}, {3}),
        ({"search": "_", "mercs": 1}, {3}),
        ({"search": "' OR 1=1 --"}, set()),
        ({"search": "beta", "army_id": 101}, set()),
        ({"search": "beta", "army_id": 201}, {2}),
        ({"army_id": 999}, set()),
        ({"army_id": "missing-army"}, set()),
    ],
)
def test_unit_search_and_empty_results(
    app: Callable, query: dict[str, Any], expected_ids: set[int]
) -> None:
    status, _, body = request(app, "/api/units", query=urlencode(query))
    assert status == 200
    payload = json.loads(body)
    assert payload["total"] == len(expected_ids)
    assert {item["id"] for item in payload["items"]} == expected_ids


@pytest.mark.parametrize(
    "query",
    [
        "limit=0",
        "limit=201",
        "limit=all",
        "offset=-1",
        "offset=1.5",
        "offset=9223372036854775808",
        "army_id=ABC",
        "army_id=9223372036854775808",
        "ava=-1",
        "ava=100",
        "ava=1&ava_min=1",
        "ava_min=3&ava_max=2",
        "points=10&points_max=10",
        "points_min=1.5",
        "swc=free",
        "swc_min=-1",
        "swc_min=2&swc_max=1",
        urlencode({"search": "x" * 201}),
    ],
)
def test_invalid_query_returns_json_error(app: Callable, query: str) -> None:
    status, headers, body = request(app, "/api/units", query=query)
    assert status == 400
    assert headers["content-type"].startswith("application/json")
    assert json.loads(body)["error"]


def test_largest_supported_offset_returns_empty_page(app: Callable) -> None:
    status, _, body = request(app, "/api/units", query="offset=9223372036854775807")
    assert status == 200
    assert json.loads(body)["items"] == []


def test_homepage_and_referenced_static_assets_are_served(app: Callable) -> None:
    status, headers, body = request(app, "/")
    assert status == 200
    assert headers["content-type"].startswith("text/html")
    assert body.count(b"Your Infinity reference,") >= 2
    assert b"Your Infinity data," not in body
    assert b"in one place." in body
    assert b'aria-label="InfinityDB navigation"' in body
    assert b'aria-label="Project navigation"' not in body
    assert b'href="/armies"' in body
    assert b'href="/units"' in body
    assert b'href="/ammunition"' in body
    assert b'href="/traits"' in body
    assert b'href="/labels"' in body
    assert b'href="/rules"' in body
    assert b'href="/states"' in body
    assert b'href="/hacking-programs"' in body
    assert b"Army data last changed" in body
    assert b"September 3, 2026" in body
    assert b'class="snapshot-date developer-only">Snapshot downloaded' in body
    assert b"September 10, 2026" in body
    assert f'data-app-version="{__version__}"'.encode() in body
    assert f'data-static-version="{STATIC_ASSET_VERSION}"'.encode() in body
    assert f'data-static-revision="{STATIC_ASSET_REVISION}"'.encode() in body
    assert b'data-snapshot-revision="' in body
    assert f"/static/version-check.js?v={STATIC_ASSET_VERSION}".encode() in body
    assets = re.findall(r'(?:src|href)=["\'](/static/[^"\']+)', body.decode())
    assert assets
    for asset in assets:
        assert asset.endswith(f"?v={STATIC_ASSET_VERSION}")
        status, headers, body = request(app, asset)
        assert status == 200
        assert body
        assert int(headers["content-length"]) == len(body)
        head_status, head_headers, head_body = request(app, asset, method="HEAD")
        assert head_status == status
        assert head_headers == headers
        assert head_body == b""

    status, headers, body = request(app, "/units")
    assert status == 200
    assert headers["content-type"].startswith("text/html")
    assert b"Unit explorer" in body
    assert b'href="/units" aria-current="page"' in body
    assert body.index(b'id="pagination-top"') < body.index(b'id="results"')
    assert body.index(b'id="results"') < body.index(b'id="pagination-bottom"')
    assert b'id="unit-count-details"' in body
    assert b'id="unit-count-shown-breakdown"' in body
    assert b'id="unit-count-filtered-breakdown"' in body
    assert b'id="army-count-details"' in body
    assert b'id="army-count-shown-breakdown"' in body
    assert b"Matching armies" in body
    assert b"Optional availability categories may overlap" in body
    for filter_id in (
        b'troop-type-filter',
        b'classification-filter',
        b'characteristic-filter',
    ):
        assert filter_id in body
    for exact_filter in (b'ava-filter', b'points-filter', b'swc-filter'):
        assert b'<select id="' + exact_filter + b'" disabled>' in body
    assert body.count(b'<option value="">Any</option>') >= 3
    assert b'id="extended-results" type="checkbox"' in body
    assert b'</details><label class="checkbox-control extended-results-control">' in body
    assert b"Include optional units in this view" not in body
    assert b'id="optional-unit-context" class="detail-source optional-unit-view-value"' in body
    assert b"View matches optional-unit Settings in the Settings menu." in body
    for optional_filter in (b"mercs", b"specops", b"teamops", b"reinforcement"):
        assert b'id="unit-' + optional_filter + b'-filter"' not in body
        assert body.count(b'id="' + optional_filter + b'-filter"') == 1
    for range_filter in (b'ava', b'points', b'swc'):
        assert b'data-range-filter="' + range_filter + b'"' in body
        assert b'id="' + range_filter + b'-min-filter" class="range-input range-input-min"' in body
        assert b'id="' + range_filter + b'-max-filter" class="range-input range-input-max"' in body
        assert (
            b'id="' + range_filter
            + b'-range-reset" class="button button-quiet button--inline numeric-range-reset"'
            in body
        )
        assert b'aria-label="Reset ' in body

    status, _, script = request(app, "/static/units.js")
    assert status == 200
    assert b'className = "page-results-summary"' in script
    assert b"renderAvailabilitySummary(data)" in script
    assert b"summary.shown" in script
    assert b"summary.available" in script
    assert b'populateNumericFilter("ava", unitFilters.numeric?.ava)' in script
    assert b'updateNumericRangeFromInput(control, input)' in script
    assert b'control.container.classList.toggle("is-active", isActive)' in script
    assert b'control.reset.disabled = !isActive' in script
    assert b'resetNumericRangeAndApply(control)' in script
    assert b'avaMin: avaExact ? ""' in script
    assert b'pointsMin: pointsExact ? ""' in script
    assert b'swcMin: swcExact ? ""' in script
    assert b'renderUnitRows(elements.list, data.items, { extended: state.extended })' in script
    assert b'unitAdvancedFiltersOpen()' in script
    assert b'saveUnitAdvancedFiltersOpen(advancedFilters.open)' in script
    assert b'advancedFilters.addEventListener("toggle"' in script
    assert b'extendedPreferenceTouched' not in script
    assert b'params.get("extended") === "1"' in script
    assert b'const OPTIONAL_UNIT_KEYS = ["mercs", "specops", "teamops", "reinforcement"]' in script
    assert b'const hasExplicitState = OPTIONAL_UNIT_KEYS.some((key) => params.has(key))' in script
    assert (
        b'for (const key of OPTIONAL_UNIT_KEYS) '
        b'params.set(key, state[key] ? "1" : "0")' in script
    )
    assert b'optionalUnitSource: optionalUnits.source' in script
    assert b'optionalUnitInvalid: optionalUnits.invalid' in script
    assert b'optionalUnitPreferenceDifferences().length > 0' in script
    assert b'...optionalUnitFilters(),' in script
    assert b'View differs from Settings:' in script
    assert b'View matches optional-unit Settings in the Settings menu.' in script
    assert b'optionalUnitPreferenceDifferences()' in script
    assert b'byId("unit-mercs-filter")' not in script
    assert b'availabilityField?.remove()' not in script

    status, _, unit_list_script = request(app, "/static/unit-list.js")
    assert status == 200
    assert b'unit-extended-profile-subordinate' not in unit_list_script
    assert b'unit.general_profiles' in unit_list_script
    assert b'Shared by all variants of this profile' in unit_list_script
    assert b'unit-profile-availability-value' in unit_list_script
    assert b'if (!extended && displayArmySymbol)' in unit_list_script
    assert b'nameCell.colSpan = 2' in unit_list_script
    assert b'row.append(nameCell, idCell)' in unit_list_script
    assert b'unit-profile-characteristic-symbol' in unit_list_script
    assert b'profile.symbol_descriptors' in unit_list_script
    assert b'developerOnlyCharacteristic' not in unit_list_script
    assert b'unit-profile-troop-type-long' in unit_list_script
    assert b'unit-profile-troop-type-short' in unit_list_script
    assert b'className = "army-availability-link"' in unit_list_script
    assert b'shareStateHref(`/units/${unitId}`, "unit", { army_id: armyId })' in unit_list_script

    status, _, unit_detail_script = request(app, "/static/unit.js")
    assert status == 200
    assert b'readShareState("unit").params.get("army_id")' in unit_detail_script
    assert b'unit.armies.find((army) => army.presentation_requested)' in unit_detail_script
    assert b'unit.armies.filter((army) => army.presentation_visible)' in unit_detail_script

    status, _, unit_presentation_script = request(app, "/static/unit-presentation.js")
    assert status == 200
    for characteristic in (b"no cube", b"non hackable", b"not impetuous"):
        assert characteristic not in unit_presentation_script

    status, _, units_script = request(app, "/static/units.js")
    assert status == 200
    assert b'(item) => item.display_name || item.name' in units_script
    assert b'troopTypeLabel' not in units_script

    status, _, styles = request(app, "/static/styles.css")
    assert status == 200
    assert_css_rule(
        styles,
        ".double-range-slider",
        {
            "z-index": "1",
            "isolation": "isolate",
            "height": "var(--control-height)",
            "overflow": "visible",
        },
    )
    assert_css_rule(
        styles,
        "select, input, .field-control",
        {
            "border": "1px solid var(--color-control-border)",
            "border-radius": "var(--radius-sm)",
            "background": "var(--color-surface-default)",
        },
    )
    assert_css_rule(
        styles,
        ".range-slider-track",
        {
            "top": "50%",
            "right": "10px",
            "left": "10px",
            "transform": "translateY(-50%)",
        },
    )
    assert_css_rule(
        styles,
        ".range-input",
        {"top": "50%", "transform": "translateY(-50%)"},
    )
    assert_css_rule(
        styles,
        ".range-value-bubble",
        {"z-index": "6", "opacity": "0", "visibility": "hidden"},
    )
    assert_css_rule(styles, ".range-value-max", {"top": "30px"})
    assert (
        b".double-range-slider.is-active .range-value-bubble,"
        b"\n.double-range-slider:hover .range-value-bubble,"
        b"\n.double-range-slider:focus-within .range-value-bubble {"
    ) in styles
    assert_css_rule(
        styles,
        ".range-slider-selected",
        {"background": "var(--color-range-selection-muted)"},
    )
    assert_css_rule(
        styles,
        ".double-range-slider.is-active .range-slider-selected",
        {"background": "var(--color-action-primary)"},
    )
    assert_css_rule(
        styles,
        'input[type="checkbox"]:not(.setting-switch)',
        {"width": "16px", "height": "16px", "min-height": "0"},
    )


def test_browser_version_check_uses_an_uncached_server_version(app: Callable) -> None:
    status, headers, body = request(app, "/api/version")

    assert status == 200
    assert headers["cache-control"] == "no-store"
    version = json.loads(body)
    assert version["version"] == __version__
    assert version["static_revision"] == STATIC_ASSET_REVISION
    assert len(version["snapshot_revision"]) == 64
    assert int(version["snapshot_revision"], 16) >= 0

    status, _, script = request(app, "/static/version-check.js")
    assert status == 200
    assert b'from "./api.js"' in script
    assert b"getVersion()" in script
    assert b"snapshot_revision: snapshotRevision" in script
    assert b"static_revision: staticRevision" in script
    assert b"currentStaticRevision" in script
    assert b"currentSnapshotRevision" in script
    assert b'freshUrl.searchParams.set("app-version", version || currentVersion)' in script
    assert b'freshUrl.searchParams.set("static-revision", staticRevision)' in script
    assert b'freshUrl.searchParams.set("snapshot-revision", snapshotRevision)' in script
    assert b"window.location.replace(freshUrl)" in script


def test_browser_json_access_is_routed_through_api_and_transport_modules(app: Callable) -> None:
    for asset, helper in (
        ("catalog-list.js", b"getCatalogItems(page, pageController.signal)"),
        ("catalog-detail.js", b"getCatalogItem(catalog, itemId, pageController.signal)"),
        (
            "hacking-program-detail.js",
            b'getCatalogItem("hacking-programs", itemId, pageController.signal)',
        ),
        ("skill.js", b'getCatalogItem("skills", skillId, pageController.signal)'),
        ("skill-extras.js", b"getSkillExtras(pageController.signal)"),
        ("glossary.js", b"getGlossary(controller.signal)"),
        ("version-check.js", b"getVersion()"),
    ):
        status, _, body = request(app, f"/static/{asset}")
        assert status == 200
        assert b'from "./api.js"' in body
        assert helper in body
        assert b"fetch(" not in body

    status, _, api = request(app, "/static/api.js")
    assert status == 200
    assert b'from "./api-transport.js"' in api
    assert b"preferences.js" not in api
    assert b"fetch(" not in api
    assert b"visibleUnitIds(optionalFilters, signal)" in api
    assert b"observeVisibleUnitIds(getFilters, signal, onChange)" in api
    assert b"visibleUnitIds(getFilters(), signal)" in api

    for asset in ("catalog-detail.js", "skill.js"):
        status, _, body = request(app, f"/static/{asset}")
        assert status == 200
        assert b"optionalUnitFilters" in body
        assert b"observeVisibleUnitIds(optionalUnitFilters, pageController.signal," in body

    status, _, transport = request(app, "/static/api-transport.js")
    assert status == 200
    assert b"async function getJson(path, signal)" in transport
    assert b"fetch(cacheBustedUrl(path)" in transport
    assert b"preferences.js" not in transport


@pytest.mark.parametrize(
    "path",
    [
        "/",
        "/armies",
        "/units",
        "/units/1",
        "/skills",
        "/skills/1",
        "/equipment",
        "/equipment/1",
        "/weapons",
        "/weapons/1",
        "/ammunition",
        "/ammunition/example",
        "/traits",
        "/traits/example",
        "/labels",
        "/labels/example",
        "/rules",
        "/rules/example",
        "/states",
        "/states/example",
        "/hacking-programs",
        "/hacking-programs/example",
        "/fireteams",
        "/glossary",
        "/skill-extras",
        "/about",
    ],
)
def test_every_page_uses_the_shared_page_shell(app: Callable, path: str) -> None:
    status, _, body = request(app, path)

    assert status == 200
    assert b'<header class="topbar page-header">' in body
    assert b'aria-label="Breadcrumb"' in body
    assert b'<footer class="page-footer">' in body
    assert b'<details class="page-footer-notice" open>' in body
    assert b'Toggle InfinityDB accuracy and independence notice' in body
    assert b'page-footer-notice-icon' in body
    assert b'/static/page-footer-notice.js' in body
    assert b'href="/about">About InfinityDB and attribution</a>' in body
    assert f"Version {__display_version__}".encode() in body


def test_player_page_framing_uses_reference_language(app: Callable) -> None:
    for path in ("/armies", "/units", "/search", "/skills", "/equipment", "/weapons"):
        status, _, body = request(app, path)
        assert status == 200
        assert b'<a href="/">InfinityDB</a><span aria-hidden="true">/</span>' in body
        assert b">Database<" not in body

    status, _, home = request(app, "/")
    assert status == 200
    assert b"Explore InfinityDB" in home
    assert b"Explore the database" not in home

    status, _, units = request(app, "/units")
    assert status == 200
    assert b"Browse units<br" in units
    assert b'<span class="catalog-tag"><span aria-hidden="true"></span> Units</span>' in units
    assert b'aria-label="Matching units and armies"' in units
    assert b">01 / UNITS</span>" in units
    assert b"Enable JavaScript to browse and filter units." in units
    assert b'<span class="stat-label">Matching units</span>' in units
    assert b'<span class="stat-label">Matching armies</span>' in units
    assert b"Unit catalog" not in units
    assert b"01 / CATALOG" not in units
    assert b"Browse the database" not in units
    assert b"Armies indexed" not in units

    status, _, unit_detail = request(app, "/units/example")
    assert status == 200
    assert b'<span class="catalog-tag"><span aria-hidden="true"></span> Units</span>' in unit_detail
    assert b"Unit catalog" not in unit_detail

    status, _, search = request(app, "/search")
    assert status == 200
    assert b"All references" in search
    assert b"database domain" not in search


def test_player_unit_tooltips_and_filter_context_use_game_language(app: Callable) -> None:
    status, _, unit_script = request(app, "/static/unit.js")
    assert status == 200
    titles = re.findall(rb'(?:group|item)\.title = "([^"]+)"', unit_script)
    assert any(b"Peripherals this Controller can select" in title for title in titles)
    assert any(b"This Controller can select this Peripheral" in title for title in titles)
    assert all(b"access pool" not in title.lower() for title in titles)
    assert all(b"ownership" not in title.lower() for title in titles)
    assert any(b"does not assign" in title for title in titles)
    assert b"copy.append(maintainedTextFragment(item.summary_tokens, item.summary))" in unit_script
    assert b"preview_tokens: item.summary_tokens" in unit_script
    assert b"copy.textContent = item.summary" not in unit_script

    # Reinforcement parentage and faction membership are developer-only;
    # ordinary Unit availability and player-facing roster links remain public.
    army_block = unit_script.split(b"function renderArmyRelationships(", 1)[1].split(
        b"\nfunction ", 1
    )[0]
    assert (
        b'section.className = "detail-group reading-width '
        b'army-relationships developer-only"' in army_block
    )
    assert b'diagnostic.className = "developer-only"' in army_block
    assert b"This source relationship" in army_block
    selection_block = unit_script.split(b"function renderSelectionRelationships(", 1)[1].split(
        b"\nfunction ", 1
    )[0]
    assert b'detail-group reading-width selection-relationships developer-only' in selection_block
    assert b"source-defined relationships" in selection_block

    status, _, units_script = request(app, "/static/units.js")
    assert status == 200
    assert b"Faction membership:" in units_script
    assert b"may not be available in the faction's current Army lists" in units_script
    assert b"concrete current Army-list availability" not in units_script

    status, _, home = request(app, "/")
    assert status == 200
    assert b"and N5.3 rules references" in home
    assert b"maintained N5.3 rules references" not in home
    status, _, unit = request(app, "/units/example")
    assert status == 200
    assert b"Army availability, and related rules" in unit
    assert b"Army context" not in unit


@pytest.mark.parametrize(
    ("path", "query"),
    [
        ("/api/units/1", "army_id=INVALID"),
        ("/api/fireteams", "army_id=9223372036854775808"),
        ("/api/units", "skill_id=99999999999999999999"),
        ("/api/units", "declared_faction_id=99999999999999999999"),
    ],
)
def test_invalid_reference_selections_use_player_language(
    app: Callable, path: str, query: str,
) -> None:
    status, _, body = request(app, path, query=query)
    assert status == 400
    assert json.loads(body)["error"] == "This filter selection is invalid."
    assert b"domain identifier" not in body
    assert b"slug" not in body


def test_player_loading_empty_and_error_states_hide_storage_language(app: Callable) -> None:
    status, _, armies = request(app, "/armies")
    assert status == 200
    assert b"There are no Army lists to browse right now." in armies
    assert b"current snapshot" not in armies.lower()

    status, _, units = request(app, "/units")
    assert status == 200
    assert b"Loading unit information." in units
    assert b"Units could not be loaded" in units
    assert b"Loading the unit catalog" not in units
    assert b"Getting your catalog ready" not in units

    status, _, units_script = request(app, "/static/units.js")
    assert status == 200
    assert b"No units available" in units_script
    assert b"There are no units to browse right now." in units_script
    assert b"Could not reach InfinityDB. Check your connection and try again." in units_script
    assert b"No units have been added to this database yet." not in units_script
    assert b"Could not connect to the database" not in units_script

    status, _, unit_script = request(app, "/static/unit.js")
    assert status == 200
    assert b"Not currently available" in unit_script
    assert b"Unavailable in this source data" not in unit_script

    status, _, transport = request(app, "/static/api-transport.js")
    assert status == 200
    assert b"This information could not be loaded. Please try again." in transport
    assert b"The database returned an error" not in transport

    status, _, fireteams = request(app, "/fireteams")
    assert status == 200
    assert b"Loading Fireteam rules and Army charts." in fireteams
    assert b"Reading Fireteam reference data." not in fireteams



def test_reference_load_errors_keep_diagnostics_out_of_player_copy() -> None:
    node = shutil.which("node")
    if node is None:
        pytest.skip("Node.js is unavailable")
    harness = Path(__file__).resolve().parent / "reference_load_error_harness.mjs"
    result = subprocess.run([node, str(harness)], capture_output=True, text=True)
    assert result.returncode == 0, result.stderr
    assert "Reference errors: missing, unavailable" in result.stdout


def test_invalid_unit_and_skill_links_use_player_language(app: Callable) -> None:
    status, _, unit_script = request(app, "/static/unit.js")
    assert status == 200
    assert b"This Unit link is invalid." in unit_script
    assert b"requested unit address" not in unit_script.lower()

    status, _, skill_script = request(app, "/static/skill.js")
    assert status == 200
    assert b"This Skill link is invalid." in skill_script
    assert b"requested skill address" not in skill_script.lower()

def test_player_api_failures_hide_storage_language(
    app: Callable, monkeypatch: pytest.MonkeyPatch
) -> None:
    cases = [
        ("/api/armies", "list_armies", "Army information is unavailable. Please try again."),
        (
            "/api/visible-unit-ids",
            "visible_unit_ids",
            "Unit information is unavailable. Please try again.",
        ),
        (
            "/api/unit-filters",
            "list_unit_filter_values",
            "Unit information is unavailable. Please try again.",
        ),
        ("/api/units", "list_units", "Unit information is unavailable. Please try again."),
        (
            "/api/units/ranger-prototype",
            "get_unit",
            "Unit information is unavailable. Please try again.",
        ),
    ]

    for path, method_name, expected_error in cases:
        with monkeypatch.context() as patch:
            def fail(*args, **kwargs):
                raise sqlite3.DatabaseError("private database failure detail")

            patch.setattr(app.api.database, method_name, fail)
            status, _, body = request(app, path)

        assert status == 503
        payload = json.loads(body)
        assert payload == {"error": expected_error}
        assert "database" not in payload["error"].lower()
        assert b"private database failure detail" not in body


def test_rules_reference_api_failures_use_player_language(
    app: Callable, monkeypatch: pytest.MonkeyPatch
) -> None:
    cases = [
        ("/api/skills", app.api.skill_catalog, "list_skills"),
        ("/api/equipment", app.api.equipment_catalog, "list_equipment"),
        ("/api/weapons", app.api.database, "list_catalog_items"),
        ("/api/ammunition", app.api.ammunition_catalog, "list_items"),
        ("/api/labels", app.api.label_catalog, "list_items"),
        ("/api/rules", app.api.general_rules_catalog, "list_items"),
    ]

    for path, owner, method_name in cases:
        with monkeypatch.context() as patch:
            def fail(*args, **kwargs):
                raise sqlite3.DatabaseError("private database failure detail")

            patch.setattr(owner, method_name, fail)
            status, _, body = request(app, path)

        assert status == 503
        payload = json.loads(body)
        assert payload == {
            "error": "Reference information is unavailable. Please try again."
        }
        assert "catalog" not in payload["error"].lower()
        assert "database" not in payload["error"].lower()
        assert b"private database failure detail" not in body


@pytest.mark.parametrize(
    ("path", "query", "service_name", "method_name", "message"),
    [
        ("/api/search", "q=stealth", "search_catalog", "search",
         "Search is unavailable. Please try again."),
        ("/api/fireteams", "", "database", "list_fireteam_armies",
         "The Fireteam chart is unavailable. Please try again."),
        ("/api/fireteams", "army_id=101", "database", "get_fireteam_chart",
         "The Fireteam chart is unavailable. Please try again."),
        ("/api/skills/stealth", "", "skill_catalog", "get_skill",
         "The skill is unavailable. Please try again."),
        ("/api/equipment/1", "", "equipment_catalog", "get_equipment",
         "The reference item is unavailable. Please try again."),
        ("/api/weapons/combi-rifle", "", "database", "get_catalog_item",
         "The reference item is unavailable. Please try again."),
        ("/api/visible-unit-ids", "", "database", "visible_unit_ids",
         "Unit information is unavailable. Please try again."),
        ("/api/units/ranger-prototype", "", "database", "get_unit",
         "Unit information is unavailable. Please try again."),
    ],
)
def test_internal_value_errors_stay_in_diagnostics(
    app: Callable, monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture,
    path: str, query: str, service_name: str, method_name: str, message: str,
) -> None:
    diagnostic = "Source-specific rule has conflicting curated records and source IDs"

    def fail(*args, **kwargs):
        raise ValueError(diagnostic)

    monkeypatch.setattr(getattr(app.api, service_name), method_name, fail)
    status, _, body = request(app, path, query=query)
    assert status == 503
    assert json.loads(body) == {"error": message}
    assert diagnostic.encode() not in body
    assert diagnostic in caplog.text


def test_equipment_weapons_and_fireteams_intros_use_player_language(app: Callable) -> None:
    status, _, equipment = request(app, "/equipment")
    assert status == 200
    assert b"Browse Equipment rules, variants, and the units that use them." in equipment
    assert b"current army snapshot" not in equipment.lower()

    status, _, weapons = request(app, "/weapons")
    assert status == 200
    assert b"Browse Weapon profiles, ranges, Traits, and the units that use them." in weapons
    assert b"current army snapshot" not in weapons.lower()

    status, _, fireteams = request(app, "/fireteams")
    assert status == 200
    assert (
        b"Browse Fireteam charts by Army, including membership requirements, FTO options, and "
        b"Wildcards."
        in fireteams
    )
    assert b'<p class="eyebrow">Fireteam reference</p>' in fireteams
    assert b"Connected game structure" not in fireteams
    assert b"authoritative Infinity Fireteam charts" not in fireteams
    assert b"each Army's current Fireteam chart" not in fireteams


def test_rules_taxonomy_pages_use_player_language(app: Callable) -> None:
    status, _, home = request(app, "/")
    assert status == 200
    assert b"Browse Labels used to classify Skills, Equipment, and rules effects." in home
    assert b"Browse core N5 rules that apply across the game." in home
    assert b"Look up Infinity terms and abbreviations used throughout the reference." in home

    status, _, labels = request(app, "/labels")
    assert status == 200
    assert b"Browse Labels used to classify Skills, Equipment, and rules effects." in labels
    assert b"canonical" not in labels.lower()

    status, _, rules = request(app, "/rules")
    assert status == 200
    assert b"Browse core N5 rules that apply across the game." in rules
    assert b"rules domain" not in rules.lower()
    assert b"more specific rules catalog" not in rules.lower()

    status, _, glossary = request(app, "/glossary")
    assert status == 200
    assert b"Look up Infinity terms and abbreviations used throughout the reference." in glossary
    assert b"Gathering terms and definitions." in glossary
    assert b"canonical terminology" not in glossary.lower()
    assert b"rules domains" not in glossary.lower()
    assert b"embedded vocabularies" not in glossary.lower()


@pytest.mark.parametrize(
    "path",
    [
        "/skills",
        "/skills/example",
        "/equipment",
        "/equipment/example",
        "/weapons",
        "/weapons/example",
        "/traits",
        "/traits/example",
        "/labels",
        "/labels/example",
        "/rules",
        "/rules/example",
        "/states",
        "/states/example",
        "/hacking-programs",
        "/hacking-programs/example",
        "/glossary",
    ],
)
def test_rules_reference_pages_share_the_same_shell_classification(
    app: Callable, path: str
) -> None:
    status, _, body = request(app, path)

    assert status == 200
    assert (
        b'<span class="catalog-tag"><span aria-hidden="true"></span> Rules reference</span>' in body
    )


@pytest.mark.parametrize(
    ("path", "active_href"),
    [
        ("/armies", "/armies"),
        ("/units", "/units"),
        ("/units/example", "/units"),
        ("/skills", "/skills"),
        ("/skills/example", "/skills"),
        ("/skill-extras", "/skills"),
        ("/equipment", "/equipment"),
        ("/equipment/example", "/equipment"),
        ("/weapons", "/weapons"),
        ("/weapons/example", "/weapons"),
        ("/ammunition", "/ammunition"),
        ("/ammunition/example", "/ammunition"),
        ("/traits", "/traits"),
        ("/traits/example", "/traits"),
        ("/labels", "/labels"),
        ("/labels/example", "/labels"),
        ("/rules", "/rules"),
        ("/rules/example", "/rules"),
        ("/states", "/states"),
        ("/states/example", "/states"),
        ("/hacking-programs", "/hacking-programs"),
        ("/hacking-programs/example", "/hacking-programs"),
        ("/fireteams", "/fireteams"),
        ("/glossary", "/glossary"),
        ("/about", "/about"),
    ],
)
def test_browser_routes_keep_their_parent_navigation_active(
    app: Callable, path: str, active_href: str
) -> None:
    status, _, body = request(app, path)

    assert status == 200
    assert f'href="{active_href}" aria-current="page"'.encode() in body


def test_skill_modifiers_remains_internal_to_the_player_skills_page(app: Callable) -> None:
    status, _, skills = request(app, "/skills")
    assert status == 200
    assert b'href="/skill-extras"' not in skills
    assert (
        b"Browse Common, Special, and Scenario-specific Skills, including scenario context, "
        b"rules text, and Army usage where available."
        in skills
    )

    status, _, modifiers = request(app, "/skill-extras")
    assert status == 200
    assert b'href="/skills"' in modifiers
    assert b'href="/skills" aria-current="page"' in modifiers


def test_every_browser_page_has_a_meta_description(app: Callable) -> None:
    for path in (
        "/",
        "/armies",
        "/units",
        "/units/example",
        "/skills",
        "/skills/example",
        "/equipment",
        "/equipment/example",
        "/weapons",
        "/weapons/example",
        "/traits",
        "/traits/example",
        "/labels",
        "/labels/example",
        "/rules",
        "/rules/example",
        "/states",
        "/states/example",
        "/hacking-programs",
        "/hacking-programs/example",
        "/fireteams",
        "/glossary",
        "/skill-extras",
        "/about",
    ):
        status, _, body = request(app, path)
        assert status == 200
        assert b'<meta name="description"' in body


def test_home_and_about_intros_use_reference_language(app: Callable) -> None:
    status, _, home = request(app, "/")
    assert status == 200
    assert b"official Infinity Army information" in home
    assert b"and N5.3 rules references" in home
    assert b"official Infinity Army data" not in home
    assert b"maintained N5.3 rules context" not in home

    status, _, about = request(app, "/about")
    assert status == 200
    assert b"official Infinity Army information" in about
    assert b"Explore units, profiles, and rules" in about
    assert b"official Infinity Army data" not in about
    assert b"Explore the game data you already use" not in about


def test_landing_page_states_independence_and_asset_permission(app: Callable) -> None:
    status, _, body = request(app, "/")

    assert status == 200
    assert b"Open-source Infinity community reference" in body
    assert b"non-commercial open-source community project" in body
    assert b"not affiliated with Corvus Belli S.L." in body
    assert b"explicitly granted InfinityDB permission" in body
    assert b"permission to use and redistribute" in body
    assert b"Infinity graphical" in body
    assert b"assets used by the project" in body


def test_landing_reference_links_match_primary_navigation_order(app: Callable) -> None:
    status, _, body = request(app, "/")

    assert status == 200
    navigation_links = re.findall(rb'<a class="nav-item" href="([^"]+)"', body)
    landing_links = re.findall(
        rb'<a class="surface surface--raised landing-link" href="([^"]+)"', body
    )
    assert navigation_links[:-1] == landing_links
    assert navigation_links[-1] == b"/about"


def test_landing_page_links_to_fireteams(app: Callable) -> None:
    status, _, body = request(app, "/")

    assert status == 200
    assert b'<a class="surface surface--raised landing-link" href="/fireteams">' in body
    assert b"<strong>Fireteams</strong>" in body


def test_landing_reference_cards_describe_player_tasks(app: Callable) -> None:
    status, _, body = request(app, "/")

    assert status == 200
    assert b"Browse Skill rules and see which units use them." in body
    assert b"Browse Equipment rules, variants, and the units that use them." in body
    assert b"Browse Weapon profiles, ranges, Traits, and the units that use them." in body
    assert b"See what Traits mean and where they apply." in body
    assert b"Browse Program profiles, Devices, targets, and related rules." in body
    assert b"rules context" not in body
    assert b"trace related rules" not in body
    assert b"relationships, and usage" not in body
    assert b"connected rules" not in body


def test_project_favicon_is_shared_versioned_brand_asset(app: Callable) -> None:
    svg_href = f'href="/static/favicon.svg?v={STATIC_ASSET_VERSION}"'.encode()
    png_href = f'href="/static/favicon-32.png?v={STATIC_ASSET_VERSION}"'.encode()
    touch_href = (
        f'href="/static/apple-touch-icon.png?v={STATIC_ASSET_VERSION}"'.encode()
    )

    for path in ("/", "/units/ranger-prototype", "/changes"):
        status, _, body = request(app, path)
        assert status == 200
        assert b'<link rel="icon" ' + png_href in body
        assert b'type="image/png" sizes="32x32">' in body
        assert b'<link rel="icon" ' + svg_href in body
        assert b'type="image/svg+xml" sizes="any">' in body
        assert b'<link rel="apple-touch-icon" ' + touch_href in body
        assert b'sizes="180x180">' in body
        assert body.index(png_href) < body.index(svg_href) < body.index(touch_href)

    status, headers, favicon = request(
        app, f"/static/favicon.svg?v={STATIC_ASSET_VERSION}"
    )
    assert status == 200
    assert headers["content-type"] == "image/svg+xml"
    assert headers["cache-control"] == "public, max-age=31536000, immutable"
    assert b'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64">' in favicon
    assert b"Simplified from infinitydb-logo.svg" in favicon
    assert b'fill="#0d2922"' in favicon
    assert b"var(" not in favicon

    for asset, size in (("favicon-32.png", 32), ("apple-touch-icon.png", 180)):
        status, headers, png = request(
            app, f"/static/{asset}?v={STATIC_ASSET_VERSION}"
        )
        assert status == 200
        assert headers["content-type"] == "image/png"
        assert headers["cache-control"] == "public, max-age=31536000, immutable"
        assert png[:8] == b"\x89PNG\r\n\x1a\n"
        assert int.from_bytes(png[16:20], "big") == size
        assert int.from_bytes(png[20:24], "big") == size

    status, headers, fallback = request(app, "/favicon.ico")
    assert status == 200
    assert headers["content-type"] == "image/png"
    assert headers["cache-control"] == "public, max-age=300, stale-while-revalidate=600"
    assert fallback == request(app, "/static/favicon-32.png")[2]


def test_landing_hero_keeps_its_logo_with_the_heading_on_mobile(app: Callable) -> None:
    status, _, body = request(app, "/")

    assert status == 200
    assert b'<div class="landing-hero-heading">' in body
    assert body.index(b"landing-hero-heading") < body.index(b'class="landing-logo"')
    assert body.index(b'class="landing-logo"') < body.index(b"landing-hero-content")

    status, _, styles = request(app, "/static/styles.css")
    assert status == 200
    assert_css_rule(
        styles,
        ".landing-logo",
        {
            "grid-column": "2",
            "grid-row": "1",
            "align-self": "start",
            "width": "min(30vw, 135px)",
            "height": "auto",
        },
    )
    assert_css_rule(styles, ".landing-hero-content", {"grid-column": "1 / -1"})


def test_listing_tables_use_semantic_column_layout(app: Callable) -> None:
    status, _, styles = request(app, "/static/styles.css")

    assert status == 200
    assert_css_rule(
        styles,
        ".table-viewport, .scroll-viewport",
        {
            "width": "100%",
            "min-width": "0",
            "max-width": "100%",
            "overflow-x": "auto",
        },
    )
    assert_css_rule(
        styles,
        ".data-table--listing, .data-table--reference, .data-table--profile, .data-table--fixed",
        {"width": "100%"},
    )
    assert_css_rule(
        styles,
        ".data-table--listing .table-column--primary",
        {"width": "100%"},
    )
    assert_css_rule(
        styles,
        (
            ".data-table--listing .table-column--descriptor, "
            ".data-table--listing .table-column--metric, "
            ".data-table--listing .table-column--technical"
        ),
        {"width": "1%"},
    )
    assert_css_rule(
        styles,
        ".table-column--metric, .table-column--technical",
        {"white-space": "nowrap"},
    )
    assert_css_rule(
        styles,
        ".table-column--metric",
        {"text-align": "right", "font-variant-numeric": "tabular-nums"},
    )
    assert_css_rule(styles, ".table-column--technical", {"text-align": "right"})
    assert_css_rule(
        styles,
        "tbody .table-column--technical",
        {
            "color": "var(--color-text-technical)",
            "font-family": "var(--font-family-mono)",
            "font-size": "var(--font-size-xs)",
        },
    )
    assert_css_rule(
        styles,
        ".data-table--interactive tbody tr:hover",
        {"background": "var(--color-surface-interactive-hover)"},
    )
    assert b"\ntbody tr:hover {" not in styles
    assert b"  .id-column {\n    display: none;\n  }" not in styles

    status, _, units = request(app, "/units")
    assert status == 200
    assert b'class="data-table--listing data-table--unit-list data-table--interactive"' in units
    assert b'class="table-column--primary" scope="col">Unit</th>' in units
    assert b'class="table-column--descriptor" scope="col">Available in</th>' in units
    assert b'class="id-column table-column--technical" scope="col">Unit ID</th>' in units

    assert_css_rule(
        styles,
        ".army-tags",
        {
            "display": "flex",
            "flex-wrap": "wrap",
            "min-width": "0",
            "max-width": "100%",
        },
    )
    assert_css_rule(styles, ".army-tags-compact", {"gap": "3px"})
    assert_css_rule(
        styles,
        ".army-tags-compact .army-symbol",
        {"width": "17px", "height": "17px"},
    )

    status, _, unit_list = request(app, "/static/unit-list.js")
    assert status == 200
    assert b"if (armies.length > 12)" in unit_list


def test_generated_tables_own_accessible_semantics_and_normal_wrapping(app: Callable) -> None:
    status, _, unit_js = request(app, "/static/unit.js")
    assert status == 200
    assert b'caption.className = "sr-only";' in unit_js
    assert b'th.scope = "col";' in unit_js
    assert b'"Loadouts",' in unit_js
    assert b'"Composite options",' in unit_js
    assert b'"Profiles",' in unit_js
    assert b'`${profile.display_name || "Unit"} general profile`' in unit_js

    status, _, styles = request(app, "/static/styles.css")
    assert status == 200
    assert_css_rule(styles, ".unit-name", {"overflow-wrap": "break-word"})
    assert_css_rule(styles, ".army-tag", {"white-space": "nowrap"})
    assert_css_rule(
        styles,
        ".table-row--stacked > *",
        {"overflow-wrap": "break-word"},
    )
    assert_css_rule(
        styles,
        ".table-row--stacked > td::before",
        {"content": "attr(data-label)"},
    )


def test_secondary_tables_use_shared_semantic_layout(app: Callable) -> None:
    status, _, styles = request(app, "/static/styles.css")

    assert status == 200
    assert_css_rule(
        styles,
        ".data-table--listing, .data-table--reference, .data-table--profile, .data-table--fixed",
        {"width": "100%"},
    )
    assert_css_rule(
        styles,
        ".data-table--profile .table-column--descriptor",
        {"width": "100%"},
    )
    assert_css_rule(
        styles,
        ".data-table--profile .table-column--metric",
        {"width": "1%", "text-align": "center"},
    )
    assert_css_rule(
        styles,
        ".data-table--unit-list .table-column--primary",
        {"width": "52%"},
    )
    assert_css_rule(
        styles,
        ".data-table--unit-list .table-column--descriptor",
        {"width": "48%", "min-width": "14rem"},
    )
    assert_css_rule(
        styles,
        ".data-table--top-aligned tbody th, .data-table--top-aligned tbody td",
        {"vertical-align": "top"},
    )

    status, _, skill = request(app, "/static/skill.js")
    assert status == 200
    assert b'data-table--compact data-table--reference' in skill
    assert b'unitUsageDisclosure(' in skill
    status, _, unit_list = request(app, "/static/unit-list.js")
    assert status == 200
    assert (
        b'data-table--compact data-table--listing data-table--unit-list '
        b'data-table--top-aligned data-table--interactive' in unit_list
    )
    assert b'{ label: "Program", role: "primary" }' in skill
    assert b'{ label: "Attack MOD", role: "metric" }' in skill
    assert b'{ label: "Target", role: "descriptor" }' in skill

    status, _, catalog_detail = request(app, "/static/catalog-detail.js")
    assert status == 200
    assert re.search(
        rb'import\s*\{[^}]*\btableViewport\b[^}]*\}\s*from\s*["\']\./view-components\.js["\']',
        catalog_detail,
    )
    assert b'tableViewport(' in catalog_detail
    assert b'data-table--compact data-table--profile weapon-statline' in catalog_detail
    assert b'unitUsageDisclosure(variant,' in catalog_detail
    assert b'cell.className = "table-column--metric";' in catalog_detail

    status, _, hacking = request(app, "/static/hacking-program-detail.js")
    assert status == 200
    assert b'table.className = "data-table--compact data-table--profile";' in hacking
    assert b'"Targets", program.targets?.length' in hacking
    assert b'"descriptor"' in hacking
    assert b'"metric"' in hacking

    status, _, modifiers = request(app, "/skill-extras")
    assert status == 200
    assert b'class="data-table--reference skill-modifier-table"' in modifiers
    assert b'class="table-column--primary" scope="col">Skill</th>' in modifiers
    assert b"skill-modifier-units" in modifiers

    assert b".fireteam-member-table th:first-child" not in styles
    assert b".fireteam-member-table th:nth-child" not in styles
    assert b".fireteam-reference-table th:first-child" not in styles
    assert b".fireteam-reference-table th:nth-child" not in styles


def test_intermediate_widths_reserve_space_for_movement_values(app: Callable) -> None:
    status, _, styles = request(app, "/static/styles.css")

    assert status == 200
    assert b"@media (min-width: 601px) and (max-width: 700px)" in styles
    assert_css_rule(
        styles,
        ".attribute-statline",
        {
            "--movement-column-width": "76px",
            "grid-template-columns": ("var(--movement-column-width) repeat(8, minmax(0, 1fr))"),
        },
    )
    assert_css_rule(
        styles,
        'html[data-distance-unit="in"] .attribute-statline',
        {"--movement-column-width": "56px"},
    )
    assert_css_rule(styles, ".attribute-statline > div", {"padding-inline": "4px"})
    assert_css_rule(
        styles,
        ".attribute-statline, .attribute-statline-with-availability",
        {"grid-template-columns": "var(--movement-column-width) repeat(4, minmax(0, 1fr))"},
    )


def test_very_narrow_detail_layout_wraps_titles_and_stacks_general_profiles(
    app: Callable,
) -> None:
    status, _, styles = request(app, "/static/styles.css")

    assert status == 200
    assert b"@media (max-width: 400px)" in styles
    assert_css_rule(styles, "h1", {"overflow-wrap": "break-word"})
    assert_css_rule(
        styles,
        ".data-table--profile-detail, .data-table--profile-detail tbody",
        {"display": "block", "width": "100%"},
    )
    assert_css_rule(
        styles,
        ".data-table--profile-detail tbody tr:not(.profile-summary)",
        {"display": "grid", "grid-template-columns": "minmax(0, 1fr)"},
    )
    assert_css_rule(
        styles,
        ".general-profile .data-table--profile-detail",
        {
            "--profile-detail-label-padding": "10px 16px 4px",
            "--profile-detail-value-padding": "4px 16px 12px",
        },
    )


def test_developer_mode_controls_database_id_visibility_in_settings_menu(
    app: Callable,
) -> None:
    status, _, body = request(app, "/units")

    assert status == 200
    assert b'id="developer-mode-toggle"' in body
    assert b'id="remember-settings-toggle"' in body
    assert b'id="theme-selector" class="setting-select"' in body
    assert (
        b'id="fireteams-include-wildcards-toggle" class="setting-switch" '
        b'type="checkbox" checked'
        in body
    )
    assert b'id="cookie-consent-dialog"' in body
    assert b"Allow cookies" in body
    assert b"Remember settings with browser cookies" in body
    assert b'href="/about#privacy-policy"' in body
    assert b"Fireteam Wildcard" in body
    assert b"your theme, distance, optional-unit" in body
    assert b"InfinityDB / Player reference" in body
    assert b'<div class="menu settings-menu" data-menu>' in body
    assert b'aria-controls="settings-menu"' in body
    assert body.count(b'class="setting-switch') == 9
    assert b'class="setting-row setting-row--select"' in body
    assert b'class="setting-row setting-row--choice"' in body
    assert b'class="setting-row developer-only"' in body
    assert b'class="settings-group"' in body
    assert b'>Settings <span aria-hidden="true">' in body
    assert body.index(b"compact-navigation-menu") < body.index(b"settings-menu")
    assert b'<th class="id-column table-column--technical" scope="col">Unit ID</th>' in body

    status, _, styles = request(app, "/static/styles.css")
    assert status == 200
    assert_css_rule(
        styles,
        (
            'html:not([data-developer-mode="true"]) .developer-only, '
            'html:not([data-developer-mode="true"]) .id-column, '
            'html[data-developer-mode="true"] .developer-mode-notice'
        ),
        {"display": "none"},
    )
    assert_css_rule(styles, ".settings-menu", {"margin-top": "clamp(12px, 2vh, 20px)"})
    assert_css_rule(
        styles,
        ".setting-row",
        {"display": "flex", "justify-content": "space-between"},
    )
    assert_css_rule(
        styles,
        ".setting-switch",
        {"appearance": "none", "width": "var(--setting-switch-width)"},
    )
    assert_css_rule(
        styles,
        ".setting-switch--choice",
        {"--setting-switch-width": "29px", "--setting-switch-height": "16px"},
    )
    assert_css_rule(
        styles,
        ".setting-select",
        {
            "border": "1px solid var(--color-nav-control-border)",
            "color": "var(--color-nav-text-active)",
            "background": "var(--color-nav-control-surface)",
        },
    )
    assert b".developer-toggle" not in styles
    assert b".optional-unit-toggle" not in styles
    assert b".remember-settings-toggle" not in styles
    assert b".distance-toggle" not in styles
    assert_css_rule(
        styles,
        ".compact-menu-panel",
        {"position": "static", "display": "flex"},
    )
    assert_css_rule(
        styles,
        ".settings-menu>.compact-menu-panel",
        {"display": "none"},
    )
    assert_css_rule(
        styles,
        '.settings-menu[data-open="true"]>.compact-menu-panel',
        {"display": "flex"},
    )
    assert_css_rule(styles, ".menu-label", {"display": "none"})
    assert_css_rule(
        styles,
        ".sidebar",
        {"position": "sticky", "z-index": "4", "inset": "auto", "top": "0"},
    )
    assert b".cookie-consent-dialog" in styles
    assert b"background: var(--color-surface-default);" in styles

    status, _, preferences = request(app, "/static/preferences.js")
    assert status == 200
    assert b'const DEVELOPER_MODE_KEY = "infinity-db-developer-mode";' in preferences
    assert b'from "./theme.js"' in preferences
    assert b'const REMEMBER_SETTINGS_KEY = "infinity-db-remember-settings";' in preferences
    assert (
        b'const FIRETEAMS_INCLUDE_WILDCARDS_KEY = "infinity-db-fireteams-include-wildcards";'
        in preferences
    )
    assert b'const UNIT_ADVANCED_FILTERS_KEY = "infinity-db-unit-advanced-filters";' in preferences
    assert b"function unitAdvancedFiltersOpen()" in preferences
    assert b"function saveUnitAdvancedFiltersOpen(open)" in preferences
    assert b"function fireteamsIncludeWildcards()" in preferences
    assert b"function rememberSettingsEnabled()" in preferences
    assert b"function rememberCurrentSettings()" in preferences
    assert b"function forgetRememberedSettings()" in preferences
    assert b"function developerModeEnabled()" in preferences
    assert b"function disableCacheEnabled()" in preferences
    assert b"function saveDeveloperModeEnabled(enabled)" in preferences
    assert b"function saveDisableCacheEnabled(enabled)" in preferences
    assert b"function themeSelection()" in preferences
    assert b"function saveThemeSelection(selection)" in preferences
    assert b"[THEME_PREFERENCE_KEY, themeSelection()]" in preferences
    assert b"window.localStorage" not in preferences
    assert b"window.sessionStorage.getItem(name)" in preferences
    assert b"window.sessionStorage.setItem(name, value)" in preferences
    assert b"const settingCache = new Map();" in preferences
    assert b"if (settingCache.has(name)) return settingCache.get(name);" in preferences
    assert b"const persistent = cookieValue(name);" in preferences
    assert b"const value = persistent === undefined ? session : persistent;" in preferences
    assert b"if (persistent !== undefined) setSessionValue(name, persistent);" in preferences
    assert b"settingCache.set(name, value);" in preferences
    assert b'=== "cm" ? "cm" : "in"' in preferences
    assert preferences.count(b"defaultValue: true") == 4
    assert b"function optionalUnitDefaultFilters()" in preferences
    assert b"document.getElementById" not in preferences
    assert b"addEventListener(" not in preferences
    assert b"CustomEvent(" not in preferences
    assert b"document.documentElement.dataset" not in preferences

    status, _, settings = request(app, "/static/settings.js")
    assert status == 200
    assert b'from "./preferences.js"' in settings
    assert b'from "./theme.js"' in settings
    assert b"function initializeSettings()" in settings
    assert b"function initializeThemeSelector()" in settings
    assert b'document.getElementById("theme-selector")' in settings
    assert b"populateSelector(selector, themeOptions())" in settings
    assert b"function initializePaletteSelector()" in settings
    assert b'document.getElementById("theme-palette-selector")' in settings
    assert b"populateSelector(selector, paletteOptions())" in settings
    assert b"savePaletteSelection(selector.value)" in settings
    assert b'saveThemeSelection(selector.value)' in settings
    assert b'new CustomEvent("themechange"' in settings
    assert b"function initializeDistanceUnitToggle()" in settings
    assert b"function initializeDeveloperModeToggle()" in settings
    assert b"function initializeDisableCacheToggle()" in settings
    assert b"function initializeOptionalUnitToggles()" in settings
    assert b"function initializeFireteamsIncludeWildcardsToggle()" in settings
    assert b"function initializeRememberSettingsToggle()" in settings
    assert b'document.getElementById("distance-unit-toggle")' in settings
    assert b'document.getElementById("developer-mode-toggle")' in settings
    assert b'document.documentElement.dataset.distanceUnit' in settings
    assert b'document.documentElement.dataset.developerMode' in settings
    assert b'document.documentElement.dataset.disableCache' in settings
    assert b'new CustomEvent("fireteamswildcardschange"' in settings
    assert b'new CustomEvent("developermodechange"' in settings
    assert b"dialog.showModal()" in settings
    assert f'src="/static/theme-startup.js?v={STATIC_ASSET_VERSION}"'.encode() in body
    assert f'src="/static/settings.js?v={STATIC_ASSET_VERSION}"'.encode() in body
    assert b'<meta name="color-scheme" content="light dark">' in body
    startup_src = f'src="/static/theme-startup.js?v={STATIC_ASSET_VERSION}"'.encode()
    stylesheet_href = f'href="/static/styles.css?v={STATIC_ASSET_VERSION}"'.encode()
    assert body.index(startup_src) < body.index(stylesheet_href)
    assert body.index(f'src="/static/settings.js?v={STATIC_ASSET_VERSION}"'.encode()) < body.index(
        f'src="/static/units.js?v={STATIC_ASSET_VERSION}"'.encode()
    )
    assert (
        b'id="distance-unit-toggle" class="setting-switch setting-switch--choice" '
        b'type="checkbox" checked'
        in body
    )
    for optional_id in (
        b"mercs-filter",
        b"specops-filter",
        b"teamops-filter",
        b"reinforcement-filter",
    ):
        assert (
            b'id="' + optional_id + b'" class="setting-switch" type="checkbox" checked'
            in body
        )

    status, _, navigation = request(app, "/static/navigation.js")
    assert status == 200
    assert b'menu.classList.contains("settings-menu")' in navigation


def test_theme_selection_uses_prepaint_shared_preference_contract(app: Callable) -> None:
    status, headers, startup = request(app, "/static/theme-startup.js")
    assert status == 200
    assert headers["content-type"].startswith("text/javascript")
    assert b'const THEME_PREFERENCE_KEY = "infinity-db-theme";' in startup
    assert b'{ value: "system", label: "Auto" }' in startup
    assert b'{ value: "light", label: "Light" }' in startup
    assert b'{ value: "dark", label: "Dark" }' in startup
    assert b'window.matchMedia?.("(prefers-color-scheme: dark)")' in startup
    assert b'document.documentElement.dataset.theme = resolved' in startup
    assert b"applySelection(savedThemeSelection())" in startup
    assert b"applyPalette(savedPreference(PALETTE_PREFERENCE_KEY))" in startup

    status, _, theme = request(app, "/static/theme.js")
    assert status == 200
    assert b"window.infinityThemeBootstrap" in theme
    assert b"function themeOptions()" in theme
    assert b"function applyThemeSelection(value)" in theme

    status, _, body = request(app, "/")
    assert status == 200
    startup_src = f'src="/static/theme-startup.js?v={STATIC_ASSET_VERSION}"'.encode()
    stylesheet_href = f'href="/static/styles.css?v={STATIC_ASSET_VERSION}"'.encode()
    assert startup_src in body
    assert body.index(startup_src) < body.index(stylesheet_href)



def test_theme_runtime_initialization_switching_and_persistence() -> None:
    from infinity_db.theme_palette import palette_options

    root = Path(__file__).resolve().parents[1]
    harness = root / "tests" / "theme_runtime_harness.cjs"
    startup = root / "src" / "infinity_db" / "web" / "static" / "theme-startup.js"
    preferences = root / "src" / "infinity_db" / "web" / "static" / "preferences.js"

    node = shutil.which("node")
    if node is not None:
        command = [node]
    else:
        try:
            importlib.import_module("nodejs_wheel")
        except ModuleNotFoundError:
            pytest.fail("Theme runtime regression test requires the dev Node.js dependency.")
        command = [sys.executable, "-m", "nodejs_wheel"]

    completed = subprocess.run(
        [*command, str(harness), str(startup), str(preferences), json.dumps(palette_options())],
        check=True,
        capture_output=True,
        text=True,
    )
    runtime = json.loads(completed.stdout)

    assert runtime["options"] == ["system", "light", "dark"]
    assert runtime["palettes"] == [option["value"] for option in palette_options()]
    assert runtime["paletteStartup"] == {
        "selected": {"themePalette": "panoceania", "themePreference": "system", "theme": "dark"},
        "remembered": {"themePalette": "nomads", "themePreference": "system", "theme": "light"},
        "switched": "nomads", "afterModeChange": "nomads", "invalid": "infinitydb",
    }
    assert runtime["palettePersistence"] == {
        "paletteTransient": ["panoceania", "panoceania", None],
        "paletteRemembered": ["nomads", "nomads", "nomads"],
        "paletteForgotten": ["nomads", "nomads", None],
    }
    assert all(state.pop("themePalette") == "infinitydb" for state in runtime["startup"].values())
    assert runtime["startup"] == {
        "defaultLight": {"themePreference": "system", "theme": "light"},
        "defaultDark": {"themePreference": "system", "theme": "dark"},
        "sessionWinsWithoutRemember": {"themePreference": "dark", "theme": "dark"},
        "cookieWinsWhenRemembered": {"themePreference": "light", "theme": "light"},
        "invalidFallsBackToSystem": {"themePreference": "system", "theme": "dark"},
        "switchDark": {"themePreference": "dark", "theme": "dark"},
        "switchLight": {"themePreference": "light", "theme": "light"},
        "systemTracksChange": {"themePreference": "system", "theme": "dark"},
    }
    assert runtime["persistence"] == {
        "transientSave": {"selection": "dark", "session": "dark", "cookie": None},
        "rememberedSave": {"selection": "light", "session": "light", "cookie": "light"},
        "restored": {"selection": "dark", "session": "dark", "cookie": "dark"},
        "invalidNormalized": {"selection": "system", "session": "system", "cookie": "system"},
        "forgotten": {"selection": "light", "session": "light", "cookie": None},
    }


def test_representative_pages_share_theme_runtime_contract(app: Callable) -> None:
    status, _, startup = request(app, "/static/theme-startup.js")
    assert status == 200
    registered = re.findall(rb'Object\.freeze\(\{ value: "([^"]+)", label:', startup)
    explicit_themes = [theme for theme in registered if theme != b"system"]
    assert explicit_themes

    status, _, styles = request(app, "/static/styles.css")
    assert status == 200
    for theme in explicit_themes:
        assert b':root[data-theme="' + theme + b'"]' in styles

    startup_src = f'src="/static/theme-startup.js?v={STATIC_ASSET_VERSION}"'.encode()
    settings_src = f'src="/static/settings.js?v={STATIC_ASSET_VERSION}"'.encode()
    stylesheet_href = f'href="/static/styles.css?v={STATIC_ASSET_VERSION}"'.encode()
    representative_paths = (
        "/",
        "/units",
        "/units/ranger-prototype",
        "/skills",
        "/skills/11",
        "/fireteams",
        "/glossary",
        "/changes",
        "/snapshot-compare",
        "/component-gallery",
        "/about",
    )

    for path in representative_paths:
        status, _, body = request(app, path)
        assert status == 200
        assert b'<meta name="color-scheme" content="light dark">' in body
        assert b'id="theme-selector" class="setting-select"' in body
        assert b'id="theme-palette-selector" class="setting-select"' in body
        assert b"data-theme-options=" in body
        assert startup_src in body
        assert settings_src in body
        assert stylesheet_href in body
        assert body.index(startup_src) < body.index(stylesheet_href)
        opening_html = re.search(rb"<html\b[^>]*>", body)
        assert opening_html is not None
        assert b"data-theme=" not in opening_html.group(0)


def test_browser_pages_require_external_same_origin_scripts(app: Callable) -> None:
    paths = (
        "/",
        "/units",
        "/units/ranger-prototype",
        "/skill-extras",
        "/skills",
        "/skills/11",
        "/equipment",
        "/equipment/21",
        "/weapons",
        "/weapons/31",
        "/ammunition",
        "/ammunition/shock",
        "/traits",
        "/traits/suppressive-fire",
        "/labels",
        "/labels/hackable",
        "/states",
        "/states/unconscious",
        "/hacking-programs",
        "/hacking-programs/carbonite",
        "/fireteams",
        "/glossary",
        "/snapshot-compare",
        "/component-gallery",
        "/about",
    )
    expected_csp = (
        "default-src 'self'; script-src 'self'; object-src 'none'; "
        "base-uri 'none'; frame-ancestors 'none'"
    )

    for path in paths:
        status, headers, body = request(app, path)
        assert status == 200
        assert headers["content-security-policy"] == expected_csp
        assert re.search(rb"\son[a-z]+\s*=", body, flags=re.IGNORECASE) is None

        scripts = list(
            re.finditer(
                rb"<script\b(?P<attrs>[^>]*)>(?P<body>.*?)</script\s*>",
                body,
                flags=re.IGNORECASE | re.DOTALL,
            )
        )
        assert scripts
        for script in scripts:
            assert re.search(rb"\bsrc\s*=", script.group("attrs"), flags=re.IGNORECASE)
            assert not script.group("body").strip()


@pytest.mark.full_assets
@pytest.mark.parametrize("engine", ("chromium", "firefox"))
def test_standalone_svg_styles_match_saved_files(tmp_path: Path, engine: str) -> None:
    """Use real HTTP headers; the in-process Playwright transport bypasses CSP."""
    from threading import Thread
    from wsgiref.simple_server import make_server

    api = pytest.importorskip("playwright.sync_api")
    generated = Path(__file__).resolve().parents[1] / "data/generated"
    app = create_app_from_database_set(generated)
    paths = (
        "/api/scenarios/battleground/map.svg?army_points=300&collection=its-18",
        "/api/scenarios/battleground/map.svg?army_points=300&collection=its-18&theme=dark",
        "/api/scenarios/battleground/map.svg?army_points=300&collection=its-18&theme=dark&palette=nomads",
        "/static/armies/aleph/701-aleph.svg",
        "/static/units/aleph/1128-shukra-consultants.svg",
        "/static/silhouettes/silhouette-1.svg",
        "/static/infinitydb-logo.svg",
    )
    styles = """() => [...document.querySelectorAll(
      'svg rect, svg path, svg circle, svg line, svg text, svg stop, svg polygon, svg ellipse'
    )].map(node => {
      const s = getComputedStyle(node);
      return [s.fill, s.stroke, s.strokeWidth, s.fillOpacity, s.stopColor,
        s.fontSize, s.fontWeight].map(value =>
          value.startsWith('url(') && value.includes('#') ? value.split('#').pop() : value);
    })"""
    with make_server("127.0.0.1", 0, app) as server:
        thread = Thread(target=server.serve_forever, daemon=True)
        thread.start()
        origin = f"http://127.0.0.1:{server.server_port}"
        try:
            with api.sync_playwright() as driver:
                try:
                    browser = getattr(driver, engine).launch()
                except Exception as exc:
                    if "Executable doesn't exist" in str(exc):
                        pytest.skip(f"{engine} unavailable: {exc}")
                    raise
                page = browser.new_page()
                try:
                    svg_policy = (
                        "default-src 'none'; style-src 'unsafe-inline'; script-src 'none'; "
                        "object-src 'none'; base-uri 'none'; frame-ancestors 'none'"
                    )
                    for index, path in enumerate(paths):
                        response = page.request.get(origin + path)
                        assert response.status == 200, path
                        assert response.headers["content-security-policy"] == svg_policy
                        head = page.request.head(origin + path)
                        assert head.status == 200
                        assert head.headers["content-security-policy"] == svg_policy
                        assert not head.body()
                        if etag := response.headers.get("etag"):
                            cached = page.request.get(
                                origin + path, headers={"If-None-Match": etag},
                            )
                            assert cached.status == 304
                            assert cached.headers["content-security-policy"] == svg_policy
                            assert not cached.body()
                        saved = tmp_path / f"asset-{index}.svg"
                        saved.write_bytes(response.body())
                        page.goto(saved.as_uri())
                        expected = page.evaluate(styles)
                        assert expected, path
                        page.goto(origin + path)
                        actual = page.evaluate(styles)
                        assert actual == expected, f"{engine}: {path}"
                        page.goto(origin + "/")
                        assert page.evaluate("""async path => {
                          const img = new Image();
                          img.src = path;
                          document.body.append(img);
                          await img.decode();
                          return img.naturalWidth > 0 && img.naturalHeight > 0;
                        }""", path), path
                    logo = page.locator("img.landing-logo")
                    logo.wait_for(state="visible")
                    assert logo.evaluate(
                        "node => node.complete && node.naturalWidth > 0"
                    )
                    assert page.locator("img.brand-mark").evaluate(
                        "node => node.complete && node.naturalWidth > 0"
                    )
                finally:
                    browser.close()
        finally:
            server.shutdown()
            thread.join(timeout=5)


def test_compact_navigation_is_closed_when_a_page_is_restored(app: Callable) -> None:
    status, _, body = request(app, "/units")

    assert status == 200
    assert (
        f'<script type="module" '
        f'src="/static/navigation.js?v={STATIC_ASSET_VERSION}"></script>'.encode()
        in body
    )
    assert (
        f'<script type="module" '
        f'src="/static/page-navigation.js?v={STATIC_ASSET_VERSION}"></script>'.encode()
        in body
    )
    assert b'<p class="nav-label menu-label">Navigation</p>' in body
    assert b'aria-controls="compact-navigation-menu"' in body
    assert b'>Navigation <span aria-hidden="true">' in body
    assert b'data-global-search' in body
    assert b'class="global-search-toggle"' in body
    assert b'aria-controls="global-search-query"' in body

    status, _, navigation = request(app, "/static/navigation.js")
    assert status == 200
    assert b'document.querySelectorAll("[data-menu]")' in navigation
    assert b"themed-logo.js" not in navigation

    status, _, page_navigation = request(app, "/static/page-navigation.js")
    assert status == 200
    assert b"currentMain.replaceWith(nextMain)" in page_navigation
    assert b"window.infinityNavigate" in page_navigation
    assert (
        b'"/static/settings.js", "/static/navigation.js", "/static/page-navigation.js"'
        in page_navigation
    )
    assert b'source.searchParams.set("_navigation", String(navigationNumber))' in page_navigation
    assert b"window.document.body.append(script)" in page_navigation
    assert b"const menus = [...document.querySelectorAll" in navigation
    assert b'button.addEventListener("click"' in navigation
    assert b'window.matchMedia("(max-width: 920px)")' in navigation
    assert b'window.matchMedia("(max-width: 700px)")' in navigation
    assert b'setGlobalSearchOpen(!isOpen, { focus: !isOpen })' in navigation
    assert b'globalSearchToggle.setAttribute("aria-expanded", String(open))' in navigation
    assert (
        b'globalSearchToggle.setAttribute("aria-label", open ? "Close search" : "Open search")'
        in navigation
    )
    assert b'navigationShell.dataset.searchOpen = String(open)' in navigation
    assert b'from "./share-state.js"' in navigation
    assert b'shareStateHref("/search", "search", query ? { q: query } : {})' in navigation
    assert b'document.addEventListener("touchstart", closeOnOutsideInteraction' in navigation
    assert b"menu.dataset.open = String(isOpen)" in navigation
    assert b'document.addEventListener("pointerdown"' in navigation
    assert b'window.addEventListener("pagehide", closeMenu)' in navigation

    status, headers, themed_logo = request(app, "/static/themed-logo.js")
    assert status == 200
    assert headers["content-type"].startswith("text/javascript")
    assert b"hydrateThemedLogos" in themed_logo

    status, _, styles = request(app, "/static/styles.css")
    assert status == 200
    assert_css_rule(
        styles,
        '.menu[data-open="true"] > .compact-menu-panel',
        {"display": "flex"},
    )
    assert_css_rule(styles, ".sidebar", {"position": "sticky", "inset": "auto", "top": "0"})
    assert_css_rule(
        styles,
        '.global-search[data-open="true"] .global-search-input',
        {"display": "block"},
    )
    assert (
        b"@media (max-width: 400px) {\n  .brand>span {\n    display: none;\n  }\n}"
        in styles
    )
    assert b'window.addEventListener("pageshow", closeMenu)' in navigation
    assert b'window.addEventListener("pageshow", (event) => {' in navigation
    assert b"if (event.persisted) closeGlobalSearch();" in navigation


def test_soft_navigation_preserves_shell_state_and_disposes_page_handlers(
    app: Callable,
) -> None:
    status, _, page_navigation = request(app, "/static/page-navigation.js")
    assert status == 200
    assert b"pathname.startsWith(`${linkPath}/`)" in page_navigation
    assert b'link.setAttribute("aria-current", "page")' in page_navigation
    assert b'link.removeAttribute("aria-current")' in page_navigation
    assert b'link.toggleAttribute("aria-current", isCurrent)' not in page_navigation
    assert b"syncDescription(nextDocument)" in page_navigation
    assert b"document.querySelector('meta[name=\"description\"]')" in page_navigation

    for asset in (
        "catalog-list.js",
        "catalog-detail.js",
        "skill.js",
        "skill-extras.js",
        "unit.js",
        "fireteams.js",
        "hacking-program-detail.js",
    ):
        status, _, script = request(app, f"/static/{asset}")
        assert status == 200
        assert b"infinity:beforenavigation" in script
        assert b"pageController.abort()" in script

    for asset in ("catalog-detail.js", "skill.js", "skill-extras.js", "unit.js", "fireteams.js"):
        status, _, script = request(app, f"/static/{asset}")
        assert status == 200
        assert b"signal: pageController.signal" in script


def test_about_page_is_served_with_active_navigation(app: Callable) -> None:
    status, headers, body = request(app, "/about")

    assert status == 200
    assert headers["content-type"].startswith("text/html")
    assert b"Know your options." in body
    assert b'Made by Johannes "Franky" Haglund' in body
    assert f"Version {__display_version__}".encode() in body
    assert b"developed in the open" in body
    assert b"https://github.com/frankysan/InfinityDB" in body
    assert b"LLM code disclosure" in body
    assert b'id="privacy-policy"' in body
    assert b"Privacy policy" in body
    assert b"No visitor profiles" in body
    assert b"sessionStorage" in body
    assert b"<code>localStorage</code> solely to remember its manual dismissal expiry" in body
    assert b"no effect after two hours and is not sent to InfinityDB" in body
    assert b"last for up to one year" in body
    assert b"query/search values from its aggregate metrics" in body
    assert b"A more connected Infinity reference." in body
    assert b"Current work focuses on clearer presentation" in body
    assert b"Know where information comes from" in body
    assert b"official Army information, rules references" in body
    for internal_phrase in (
        b"imports, normalizes, validates, and reconciles",
        b"read-only application database",
        b"Source-native facts",
        b"curated rules context",
        b"provenance",
        b"bidirectional related-rule links",
        b"application-presentation gaps",
        b"release-hardening",
    ):
        assert internal_phrase not in body
    assert b"not affiliated with Corvus Belli S.L." in body
    assert b"explicitly permitted InfinityDB to use and redistribute" in body
    assert b'href="/about" aria-current="page"' in body
    assert b"about.js" not in body


def test_web_route_handlers_keep_presentation_and_api_ownership_separate(app: Callable) -> None:
    page = app.presentation.handle("/units", "")
    assert page is not None
    assert page.content_type == "text/html; charset=utf-8"
    assert app.presentation.handle("/api/version", "") is None

    api = app.api.handle("/api/version", "")
    assert api is not None
    assert api.content_type == "application/json; charset=utf-8"
    assert app.api.handle("/units", "") is None


def test_dynamic_symbol_routes_serve_project_owned_svg_fixtures(
    app: Callable,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    web_presentation = importlib.import_module("infinity_db.web.presentation")
    package_root = tmp_path / "package"
    fixture_paths = (
        "static/armies/test/101-test.svg",
        "static/characteristics/cube.svg",
        "static/orders/regular.svg",
        "static/peripherals/test/test-bot.svg",
        "static/units/test/1-test.svg",
    )
    svg = b'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1 1"></svg>'
    for relative in fixture_paths:
        path = package_root / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(svg)

    monkeypatch.setattr(web_presentation, "files", lambda _: package_root)

    for url in (
        "/static/armies/test/101-test.svg",
        "/static/characteristics/cube.svg",
        "/static/orders/regular.svg",
        "/static/peripherals/test/test-bot.svg",
        "/static/units/test/1-test.svg",
    ):
        status, headers, body = request(app, url)
        assert status == 200
        assert headers["content-type"] == "image/svg+xml"
        assert body == svg

    for url in ("/static/orders/cube.svg", "/static/characteristics/regular.svg"):
        status, _, _ = request(app, url)
        assert status == 404


@pytest.mark.full_assets
def test_army_symbol_is_served(app: Callable) -> None:
    catalog = SymbolCatalog()
    for army_id in [101, 605, 998, 1199]:
        published = catalog.army_path(army_id)
        assert published is not None
        status, headers, body = request(app, f"/static/{published}")
        assert status == 200
        assert headers["content-type"] == "image/svg+xml"
        assert b"<svg" in body
    status, _, _ = request(app, "/static/armies/panoceania/not-an-army.svg")
    assert status == 404
    status, _, _ = request(app, "/static/army-symbols.js")
    assert status == 404


def test_browser_fonts_are_served_from_the_canonical_publication(app: Callable) -> None:
    fonts = (
        "/static/fonts/Audiowide/Audiowide-Regular.woff2",
        "/static/fonts/Oxanium/Oxanium-Variable.woff2",
        "/static/fonts/IBM_Plex_Sans/IBMPlexSans-Variable.woff2",
        "/static/fonts/IBM_Plex_Sans/IBMPlexSans-Italic-Variable.woff2",
        "/static/fonts/IBM_Plex_Sans_Condensed/IBMPlexSansCondensed-Regular.woff2",
        "/static/fonts/IBM_Plex_Sans_Condensed/IBMPlexSansCondensed-Medium.woff2",
        "/static/fonts/IBM_Plex_Sans_Condensed/IBMPlexSansCondensed-SemiBold.woff2",
        "/static/fonts/IBM_Plex_Sans_Condensed/IBMPlexSansCondensed-Bold.woff2",
        "/static/fonts/IBM_Plex_Mono/IBMPlexMono-Regular.woff2",
    )
    for path in fonts:
        status, headers, body = request(app, path)
        assert status == 200
        assert headers["content-type"] == "font/woff2"
        assert body.startswith(b"wOF2")

    status, _, _ = request(app, "/static/fonts/Audiowide/OFL.txt")
    assert status == 404
    status, _, _ = request(app, "/static/fonts/Audiowide/not-a-font.woff2")
    assert status == 404


def test_assets_and_catalog_api_have_release_safe_cache_headers(app: Callable) -> None:
    status, headers, _ = request(app, f"/static/styles.css?v={STATIC_ASSET_VERSION}")
    assert status == 200
    assert headers["cache-control"] == "public, max-age=31536000, immutable"

    status, headers, _ = request(app, f"/static/styles.css?v={__version__}")
    assert status == 200
    assert headers["cache-control"] == "public, max-age=300, stale-while-revalidate=600"

    status, headers, _ = request(app, "/static/unit-list.js")
    assert status == 200
    assert headers["cache-control"] == "public, max-age=300, stale-while-revalidate=600"


def test_component_gallery_live_reference_pages_are_served() -> None:
    app = create_app_from_database_set(Path(__file__).parents[1] / "data/generated")
    status, _, page = request(app, "/component-gallery")
    assert status == 200
    live_section = page.split(b'id="gallery-live-heading"', 1)[1].split(b"</section>", 1)[0]
    links = re.findall(rb'href="([^"]+)"', live_section)
    assert len(links) >= 21
    for link in links:
        path = link.decode("utf-8")
        assert path.startswith("/")
        status, headers, body = request(app, path)
        if status in (301, 302, 307, 308):
            status, headers, body = request(app, headers["location"])
        assert status == 200, path
        assert headers["content-type"].startswith("text/html"), path
        assert b"<main" in body, path


def test_stylesheet_entrypoint_composes_owned_sources_in_order(app: Callable) -> None:
    parts = (
        "/static/foundation.css",
        "/static/themes/light.css",
        "/static/themes/dark.css",
        "/static/themes/army.css",
        "/static/components.css",
        "/static/page-overrides.css",
    )
    sources: dict[str, bytes] = {}
    expected = bytearray()

    for path in parts:
        status, headers, body = request(app, path)
        assert status == 200
        assert headers["content-type"].startswith("text/css")
        sources[path] = body
        expected.extend(body)

    assert b"@font-face" in sources["/static/foundation.css"]
    assert b"--font-size-root:" in sources["/static/foundation.css"]
    assert b"--color-surface-page:" not in sources["/static/foundation.css"]
    assert b':root[data-theme="light"]' in sources["/static/themes/light.css"]
    assert b':root[data-theme="dark"]' not in sources["/static/themes/light.css"]
    assert b"--color-surface-page:" in sources["/static/themes/light.css"]
    assert b':root[data-theme="dark"]' in sources["/static/themes/dark.css"]
    assert b':root[data-theme="light"]' not in sources["/static/themes/dark.css"]
    assert b"--color-surface-page:" in sources["/static/themes/dark.css"]
    assert b'[data-theme-palette="nomads"]' in sources["/static/themes/army.css"]
    assert b".surface {" in sources["/static/components.css"]
    assert b".catalog-width {" in sources["/static/components.css"]
    assert b".catalog-card {" in sources["/static/components.css"]
    assert b".profile-help-grid {" in sources["/static/components.css"]
    assert b".profile-help-grid {" not in sources["/static/page-overrides.css"]
    assert b".results-toolbar" not in sources["/static/components.css"]
    assert b"--color-text-sort-label:" not in sources["/static/themes/light.css"]
    assert b"--color-text-sort-label:" not in sources["/static/themes/dark.css"]
    assert b".army-overview-card {" in sources["/static/page-overrides.css"]
    assert b".fireteam-reference {" in sources["/static/page-overrides.css"]
    assert b".changes-list {" in sources["/static/page-overrides.css"]

    status, headers, body = request(app, "/static/styles.css")
    assert status == 200
    assert headers["content-type"].startswith("text/css")
    assert body == bytes(expected)


def test_narrow_reference_breadcrumb_retains_tag_without_overflow(
    app: Callable,
) -> None:
    """The 320px reference header must shrink its breadcrumb, not clip the tag."""
    status, _, body = request(app, "/static/components.css")
    assert status == 200
    css = body.decode("utf-8").replace("\r\n", "\n")
    small_screen = css.split("@media (max-width: 400px) {")[-1]
    small_screen = small_screen.split("@media (max-width: 600px) {", 1)[0]
    assert ".breadcrumb {\n    min-width: 0;\n    flex-wrap: wrap;\n    gap: 8px;" in small_screen
    assert ".catalog-tag {\n    flex-shrink: 0;" in small_screen


def test_mobile_unit_composite_options_preserve_full_names(app: Callable) -> None:
    """Mobile composite-option cards must wrap names rather than clipping them."""
    status, _, body = request(app, "/static/components.css")
    assert status == 200
    css = body.decode("utf-8")
    narrow = css.split("@media (max-width: 600px) {", 1)[1]
    assert ".composite-option-table tbody {" in narrow
    assert ".composite-option-table .profile-summary {" in narrow
    assert (
        ".composite-option-table .order-symbol-name {\n    flex-wrap: wrap;"
        in narrow
    )
    assert "white-space: normal;\n    overflow-wrap: break-word;" in narrow


def test_narrow_unit_army_profile_rows_preserve_readable_values(app: Callable) -> None:
    """Army profile attributes and loadout names must not compete for narrow columns."""
    status, _, body = request(app, "/static/components.css")
    assert status == 200
    css = body.decode("utf-8").replace("\r\n", "\n")
    narrow = css.rsplit("@media (max-width: 400px) {", 1)[1]

    assert ".data-table--profile-detail tbody {" in narrow
    assert ".data-table--profile-detail tbody tr:not(.profile-summary) {" in narrow
    assert "grid-template-columns: minmax(0, 1fr);" in narrow
    assert (
        ".unit-army-profile .loadout-table .profile-summary {\n"
        "    grid-template-columns: repeat(2, minmax(0, 1fr));"
    ) in narrow
    assert (
        ".unit-army-profile .loadout-table .profile-summary> :first-child {\n"
        "    grid-column: 1 / -1;\n    width: auto;\n    white-space: normal;"
    ) in narrow
    assert_css_rule(
        body,
        ".unit-army-profile .loadout-table .profile-item-label",
        {"width": "auto"},
    )


def test_catalog_api_etag_revalidates_the_current_snapshot(app: Callable) -> None:
    status, headers, body = request(app, "/api/armies")

    assert status == 200
    assert body
    etag = headers["etag"]
    assert etag.startswith(f'"{__version__}-')

    status, conditional_headers, conditional_body = request(
        app,
        "/api/armies",
        request_headers={"If-None-Match": f'"other", W/{etag}'},
    )

    assert status == 304
    assert conditional_body == b""
    assert conditional_headers["etag"] == etag
    assert conditional_headers["cache-control"] == headers["cache-control"]
    assert "content-length" not in conditional_headers

    status, query_headers, _ = request(app, "/api/units", query="limit=1")
    assert status == 200
    assert query_headers["etag"] != etag

    status, missing_headers, _ = request(app, "/api/units/9099")
    assert status == 404
    assert "etag" not in missing_headers


def test_rebuilt_snapshot_changes_the_catalog_api_etag(app: Callable, tmp_path: Path) -> None:
    status, headers, body = request(app, "/api/armies")
    assert status == 200

    rebuilt_database = tmp_path / "rebuilt.db"
    shutil.copyfile(app.database.path, rebuilt_database)
    with sqlite3.connect(rebuilt_database) as connection:
        connection.execute("UPDATE units SET name = ? WHERE id = ?", ("Updated Ranger", 1))
        connection.execute(
            "UPDATE logical_units SET name = ? WHERE representative_unit_id = ?",
            ("Updated Ranger", 1),
        )
    _refresh_published_content_checksum(rebuilt_database)
    rebuilt_app = create_app(rebuilt_database)

    rebuilt_status, rebuilt_headers, rebuilt_body = request(rebuilt_app, "/api/armies")
    assert rebuilt_status == 200
    assert rebuilt_body == body
    assert rebuilt_headers["etag"] != headers["etag"]


def test_database_bytes_change_snapshot_etag(tmp_path: Path) -> None:
    root = Path(__file__).resolve().parents[1] / "data/generated"
    for filename in ("army.db", "rules_n5.db"):
        shutil.copyfile(root / filename, tmp_path / filename)
    army, rules = tmp_path / "army.db", tmp_path / "rules_n5.db"
    first = create_app(army, rules_database_path=rules)
    status, headers, body = request(first, "/api/weapons/rifle")
    assert status == 200

    # A harmless SQLite header change preserves semantics but changes exact bytes.
    content = bytearray(rules.read_bytes())
    content[96:100] = (3040000).to_bytes(4, "big")
    rules.write_bytes(content)
    changed = create_app(army, rules_database_path=rules)
    status, changed_headers, changed_body = request(
        changed, "/api/weapons/rifle", request_headers={"If-None-Match": headers["etag"]},
    )
    assert status == 200
    assert changed_body == body
    assert changed_headers["etag"] != headers["etag"]


def test_versioned_modules_reference_their_matching_release_dependencies(app: Callable) -> None:
    status, unit_headers, unit_body = request(app, f"/static/units.js?v={STATIC_ASSET_VERSION}")
    assert status == 200
    assert unit_headers["cache-control"] == "public, max-age=31536000, immutable"
    assert f'from "./preferences.js?v={STATIC_ASSET_VERSION}"'.encode() in unit_body
    assert f'from "./share-state.js?v={STATIC_ASSET_VERSION}"'.encode() in unit_body

    status, headers, body = request(app, f"/static/unit.js?v={STATIC_ASSET_VERSION}")

    assert status == 200
    assert headers["cache-control"] == "public, max-age=31536000, immutable"
    assert f'from "./api.js?v={STATIC_ASSET_VERSION}"'.encode() in body
    assert f'from "./preferences.js?v={STATIC_ASSET_VERSION}"'.encode() in body
    assert f'from "./unit-presentation.js?v={STATIC_ASSET_VERSION}"'.encode() in body
    assert f'from "./share-state.js?v={STATIC_ASSET_VERSION}"'.encode() in body

    status, headers, presentation = request(
        app, f"/static/unit-presentation.js?v={STATIC_ASSET_VERSION}",
    )
    assert status == 200
    assert headers["cache-control"] == "public, max-age=31536000, immutable"
    assert f'from "./distance.js?v={STATIC_ASSET_VERSION}"'.encode() in presentation

    status, _, settings = request(app, f"/static/settings.js?v={STATIC_ASSET_VERSION}")
    assert status == 200
    assert f'from "./preferences.js?v={STATIC_ASSET_VERSION}"'.encode() in settings
    assert f'from "./theme.js?v={STATIC_ASSET_VERSION}"'.encode() in settings

    status, _, preferences = request(app, f"/static/preferences.js?v={STATIC_ASSET_VERSION}")
    assert status == 200
    assert f'from "./theme.js?v={STATIC_ASSET_VERSION}"'.encode() in preferences

    status, _, distance = request(app, f"/static/distance.js?v={STATIC_ASSET_VERSION}")
    assert status == 200
    assert f'from "./preferences.js?v={STATIC_ASSET_VERSION}"'.encode() in distance

    status, _, body = request(app, f"/static/api.js?v={STATIC_ASSET_VERSION}")
    assert status == 200
    assert f'from "./api-transport.js?v={STATIC_ASSET_VERSION}"'.encode() in body

    status, _, body = request(app, f"/static/api-transport.js?v={STATIC_ASSET_VERSION}")
    assert status == 200
    assert b'cache: "no-store"' in body

    status, headers, _ = request(app, "/api/armies")
    assert status == 200
    assert headers["cache-control"] == "public, max-age=300, stale-while-revalidate=600"


def test_unit_explorer_domain_filters_prefer_public_slugs(app: Callable) -> None:
    status, _, body = request(app, "/static/units.js")

    assert status == 200
    assert b"return army.public_slug || String(army.id);" in body
    assert b"return item.slug || String(item.id);" in body
    assert b"armyId: domainFilterIdentifier(armyId)" in body
    assert b"skillId: domainMultiFilterIdentifiers(skillId)" in body
    assert b"equipmentId: domainMultiFilterIdentifiers(equipmentId)" in body
    assert b"weaponId: domainMultiFilterIdentifiers(weaponId)" in body
    assert b"troopType: domainMultiFilterIdentifiers(troopType)" in body
    assert b"classification: domainMultiFilterIdentifiers(classification)" in body
    assert b"characteristic: domainMultiFilterIdentifiers(characteristic)" in body
    assert b"normalizeArmyFilterState(playableArmies)" in body
    for call in (
        b'normalizeCatalogFilterState(skills, "skillId")',
        b'normalizeCatalogFilterState(equipment, "equipmentId")',
        b'normalizeCatalogFilterState(weapons, "weaponId")',
    ):
        assert call in body
    for call in (
        b'normalizeUnitFilterState(unitFilters.troop_types, "troopType")',
        b'normalizeUnitFilterState(unitFilters.classifications, "classification")',
        b'normalizeUnitFilterState(unitFilters.characteristics, "characteristic")',
    ):
        assert call in body
    status, _, multiselect = request(app, "/static/unit-multiselect.js")
    assert status == 200
    assert b"for (const sourceId of item.source_ids || [])" in multiselect
    assert b"aliases.set(String(sourceId), canonical)" in multiselect


def test_army_selector_uses_backend_role_and_playability(app: Callable) -> None:
    status, _, body = request(app, "/static/units.js")

    assert status == 200
    assert b"Math.floor(Number(army.id) / 100)" not in body
    assert b"army.playable !== false" in body
    assert b'army.role === "reinforcement"' in body
    assert b'army.role === "sectorial" || army.role === "non_aligned"' in body
    assert b'army.role === "non_aligned" && army.group_id' in body


def test_unit_list_renders_all_toggle_visible_armies(app: Callable) -> None:
    status, _, body = request(app, "/static/unit-list.js")

    assert status == 200
    assert b"return [...armies].sort" in body
    assert b"const factionSlugs" not in body
    assert b"function factionSlug(" not in body
    assert b"Math.floor(Number(armyId) / 100)" not in body
    assert b"const faction = unit.display_faction?.slug;" in body
    assert b"const unitId = unit.public_slug || unit.id;" in body
    assert b"const url = `/units/${unit.public_slug || unit.id}`;" in body
    assert b"nameLink.href = `/units/${unit.public_slug || unit.id}`;" in body


def test_unit_details_frontend_uses_backend_reinforcement_flags(app: Callable) -> None:
    status, _, body = request(app, "/static/unit.js")

    assert status == 200
    assert b"[98, 99]" not in body
    assert b"function isReinforcementArmy(" not in body
    assert b"const generalProfiles = unit.general_profiles || [];" in body
    assert b"profile.presentation_visible !== false" in body
    assert b"generalProfiles(allProfiles, allLoadouts)" not in body
    assert b"isEnabledArmy" not in body


def test_unit_details_frontend_uses_backend_faction_metadata(app: Callable) -> None:
    status, _, body = request(app, "/static/unit.js")

    assert status == 200
    assert b"const factionGroups" not in body
    assert b"const factionSlugs" not in body
    assert b"Math.floor(Number(armyId) / 100)" not in body
    assert b"const faction = army.faction;" in body
    assert b"const displayFaction = unit.display_faction?.slug;" in body
    assert b"const unitIdentifier = /^\\/units\\/([a-z0-9]+(?:-[a-z0-9]+)*)$/" in body


def test_unit_details_frontend_collapses_army_profile_tables(app: Callable) -> None:
    status, _, body = request(app, "/static/unit.js")
    assert status == 200
    assert b'document.createElement("details")' in body
    assert b"function isStandardArmy(army)" in body
    assert b"section.open = expanded" in body
    assert b"const generalByIdentity = new Map(generalProfiles.map" in body
    assert b"generalByIdentity.get(profile.profile_identity)" in body
    assert b"(?:REINF|REFUERZOS)" not in body
    assert b"function baseProfileName(" not in body
    assert b"function profileIdentity(" not in body
    assert b"profileIdentityWordAliases" not in body
    assert b"profileIdentityIgnoredWords" not in body


def test_unit_details_frontend_places_unit_symbols_on_general_profiles(
    app: Callable,
) -> None:
    status, _, unit_js = request(app, "/static/unit.js")
    assert status == 200
    assert b"staticSymbolPath" in unit_js
    assert b"profile.symbol_path" in unit_js
    assert b"profile.symbol_paths || []" not in unit_js
    assert b"general-profile-symbols" in unit_js
    assert b"profileTitle(profile, profileSymbols)" in unit_js
    assert b"unitProfileSymbolPath" not in unit_js

    status, _, symbol_js = request(app, "/static/unit-symbols.js")
    assert status == 200
    assert b"export function staticSymbolPath" in symbol_js
    assert b"unit-symbol-map.js" not in symbol_js
    assert b"unitProfileSymbolSlug" not in symbol_js

    status, _, list_js = request(app, "/static/unit-list.js")
    assert status == 200
    assert b"army-symbols.js" not in list_js
    assert b"unit.display_army_symbol_path" in list_js
    assert b"unit.symbol_path" in list_js
    assert b"army.symbol_path" in list_js

    status, _, styles = request(app, "/static/styles.css")
    assert status == 200
    assert b".general-profile-symbols" in styles
    assert b".general-profile-unit-symbol" in styles
    assert_css_rule(
        styles,
        ".unit-symbol.general-profile-unit-symbol",
        {"width": "56px", "height": "56px"},
    )
    assert b"--profile-symbol-title-space" not in unit_js
    assert b"general-profile--with-symbols" not in unit_js
    assert b".unit-symbol-detail" not in styles


def test_unit_details_frontend_displays_high_ava_as_total(app: Callable) -> None:
    status, _, body = request(app, "/static/unit.js")
    assert status == 200
    assert b"function displayAvailability(value)" in body
    assert b'return Number(value) >= 100 ? "Total" : displayStatlineValue(value)' in body


def test_unit_details_frontend_places_attributes_in_a_separate_row(app: Callable) -> None:
    status, _, body = request(app, "/static/unit.js")
    assert status == 200
    assert b"function attributeStatline(" in body
    assert b"generalDifferenceLabels = null" in body
    assert b'className: "data-label profile-attributes-label"' in body
    assert b'className: "data-label general-item-label"' in body
    assert b'"data-table--compact data-table--profile-detail profile-details-table"' in body
    assert b'"data-table--compact data-table--profile-detail loadout-table"' in body
    assert b'"data-table--profile-detail statline"' in body
    assert b'["Name", "Points", "SWC"]' in body
    assert b"attributeStatline(profile, generalStatsForProfile, true)" in body


def test_unit_details_frontend_labels_vitality_as_vita_or_str(app: Callable) -> None:
    status, _, body = request(app, "/static/unit.js")
    assert status == 200
    assert b'["VITA", (profile) => profile.vitality]' in body
    assert b'["W", (profile) => profile.vitality]' not in body
    assert b"profile.is_structure === true || Number(profile.is_structure) === 1" in body
    assert b'label === "VITA" && isStructureProfile(profile) ? "STR" : label' in body
    assert b"mostCommon(profiles" not in body
    status, _, api_body = request(app, "/api/units/1")
    assert status == 200
    assert "is_structure" in json.loads(api_body)["general_profiles"][0]["stats"]


def test_unit_details_frontend_explains_when_optional_settings_hide_every_profile(
    app: Callable,
) -> None:
    status, _, body = request(app, "/static/unit.js")
    assert status == 200
    assert b'army.presentation_visible === false' in body
    assert b'"Profiles filtered out"' in body
    assert b"reading-width unit-filtered-notice" in body
    assert (
        b'"This Unit has profile details, but all of them are hidden by your current '
        b'optional-unit settings.' in body
    )

    status, _, styles = request(app, "/static/styles.css")
    assert status == 200
    assert b"surface-body surface-body--inset surface-body--flow" in body
    assert b'title.className = "surface-title"' in body


def test_unit_details_frontend_pluralizes_general_profile_heading(app: Callable) -> None:
    status, _, body = request(app, "/static/unit.js")
    assert status == 200
    assert b'displayedGeneralProfiles.length === 1 ? "General profile" : "General profiles"' in body
    assert b"generalProfileTableRows([profile])" in body


def test_unit_details_frontend_marks_general_stats_that_vary_by_army(app: Callable) -> None:
    status, _, body = request(app, "/static/unit.js")
    assert status == 200
    assert b"new Set(profile.different_stat_labels || [])" in body
    assert b"function generalStatDifferenceLabels(profile)" not in body
    assert b"general-stat-difference-indicator" in body
    assert b"One or more Army profiles differ from this General profile stat" in body

    status, _, styles = request(app, "/static/styles.css")
    assert status == 200
    assert_css_rule(
        styles,
        ".general-stat-difference-indicator",
        {"font-size": "var(--font-size-xs)", "margin-left": "2px"},
    )


def test_unit_details_frontend_marks_army_profile_section_headings(app: Callable) -> None:
    status, _, body = request(app, "/static/unit.js")
    assert status == 200
    assert b'profilesHeading.className = "army-profiles-heading"' in body


def test_unit_details_frontend_marks_surface_and_deepspace_profiles(app: Callable) -> None:
    status, _, body = request(app, "/static/unit.js")
    assert status == 200
    assert b"function profileNameWithDivisionBadge(profile)" in body
    assert b'for (const division of ["surface", "deepspace"])' in body
    assert b'ruleTag(label, "division", {' in body
    assert b'ruleTag(item.label, "availability", {' in body

    status, _, styles = request(app, "/static/styles.css")
    assert status == 200
    assert_css_rule(
        styles,
        ".rule-tag--division-surface",
        {"--rule-tag-outline": "var(--color-division-surface)"},
    )
    assert_css_rule(
        styles,
        ".rule-tag--division-deepspace",
        {"--rule-tag-outline": "var(--color-division-deepspace)"},
    )


def test_detail_views_reuse_shared_detail_style_primitives(app: Callable) -> None:
    status, _, styles = request(app, "/static/styles.css")
    assert status == 200
    for selector in [
        b".detail-group",
        b".detail-heading",
        b".surface-titlebar",
        b".surface-titlebar--subtle",
        b".data-label",
        b".badge",
    ]:
        assert selector in styles

    for path in ["/static/unit.js", "/static/skill.js", "/static/catalog-detail.js"]:
        status, _, body = request(app, path)
        assert status == 200
        assert b"detail-group" in body
        if path == "/static/skill.js":
            assert b"skillReferenceArticle" in body
        else:
            assert b"surface-titlebar surface-titlebar--subtle" in body

    assert b".data-surface-header" not in styles
    assert b".detail-section-title" not in styles


def test_presentation_colors_are_owned_by_semantic_theme_contract(app: Callable) -> None:
    status, _, styles = request(app, "/static/styles.css")
    assert status == 200

    css = styles.decode("utf-8")
    root = re.search(r":root\s*\{.*?\n\}", css, flags=re.DOTALL)
    assert root is not None
    assert not re.search(r"(?m)^\s*--(?:color|shadow)-", root.group(0))

    light_theme = re.search(
        r':root,\s*:root\[data-theme="light"\]\s*\{.*?\n\}',
        css,
        flags=re.DOTALL,
    )
    assert light_theme is not None
    assert "color-scheme: light;" in light_theme.group(0)

    dark_theme = re.search(
        r':root\[data-theme="dark"\]\s*\{.*?\n\}',
        css,
        flags=re.DOTALL,
    )
    assert dark_theme is not None
    assert "color-scheme: dark;" in dark_theme.group(0)

    light_tokens = set(re.findall(r"--([\w-]+):", light_theme.group(0)))
    dark_tokens = set(re.findall(r"--([\w-]+):", dark_theme.group(0)))
    assert dark_tokens == {name for name in light_tokens if not name.startswith("appearance-")}

    status, _, generated = request(app, "/static/themes/army.css")
    assert status == 200
    generated_css = generated.decode("utf-8")
    assert set(re.findall(r"--([\w-]+):", generated_css)) <= dark_tokens

    component_css = (
        css[: root.start()]
        + css[root.end() : light_theme.start()]
        + css[light_theme.end() : dark_theme.start()]
        + css[dark_theme.end() :]
    )
    # The generated faction overrides are another owned palette source,
    # not component-level color literals.
    assert component_css.count(generated_css) == 1
    component_css = component_css.replace(generated_css, "", 1)
    color_literals = re.findall(
        r"#[0-9a-fA-F]{3,8}\b|(?:rgb|rgba)\([^)]*\)",
        component_css,
    )
    assert color_literals == []

    for token in [
        "--color-surface-data-header",
        "--color-surface-interactive-hover",
        "--color-text-heading",
        "--color-text-tertiary",
        "--color-text-technical",
        "--color-border-subtle",
        "--color-control-border",
        "--color-link-hover",
        "--color-availability-mercs-surface",
        "--color-profile-fallback-surface",
        "--shadow-dialog",
    ]:
        assert f"{token}:".encode() in styles


def test_weapon_range_tables_always_include_canonical_bands(app: Callable) -> None:
    status, _, body = request(app, "/static/catalog-detail.js")

    assert status == 200
    assert b"const canonicalWeaponRangeBands = [20, 40, 60, 80, 100, 120, 240];" in body
    assert b"const rangeBands = canonicalWeaponRangeBands;" in body
    assert b".sort((left, right) => Number(left.max) - Number(right.max));" in body
    assert b".find((range) => Number(range.max) >= maximum);" in body
    assert b'if (!matchingRange) return "--";' in body
    assert b"String(modifier)" in body
    assert b"maximum / DISTANCE_CENTIMETERS_PER_INCH" in body
    assert b"weaponRangeBands" not in body


def test_catalog_detail_frontend_uses_backend_trait_references(
    app: Callable,
) -> None:
    status, _, body = request(app, "/static/catalog-detail.js")

    assert status == 200
    assert b"profile.trait_references" in body
    assert b"function weaponTraitLinks(traits, showStatePrefix = true, asBadges = false)" in body
    assert b"trait.source_alias ? trait.name : trait.label" in body
    assert b"const canonicalSlugs = new Set(traits" in body
    assert b"duplicateAliases.get(trait.slug)" in body
    assert b"sourceAlias.className = \"developer-only weapon-trait-source-alias\"" in body
    assert b"sourceAlias.textContent = ` (Army: ${sourceLabels.join" in body
    assert b"ruleReferenceHref(trait.public_reference)" in body
    assert b"trait.state_references" in body
    assert b"function groupWeaponProperties(references)" in body
    assert b"groups.Labels.push(property)" in body
    assert b"groups.States.push(property)" in body
    assert b"groups.Properties.push(property)" in body
    assert b"state.public_reference" in body
    assert b"href = `/traits/${encodeURIComponent(trait.slug)}`;" in body
    assert b"function canonicalTraitName(" not in body
    assert b"function traitSlug(" not in body
    assert b"Continous Damage" not in body
    assert b"BioWeapon" not in body



def test_weapon_trait_label_and_composite_state_rendering() -> None:
    node = shutil.which("node")
    if node is None:
        pytest.skip("Node.js is unavailable")
    harness = Path(__file__).resolve().parent / "weapon_trait_links_harness.mjs"
    result = subprocess.run([node, str(harness)], capture_output=True, text=True)
    assert result.returncode == 0, result.stderr
    assert "weapon trait and label navigation passed" in result.stdout


def test_surfaces_and_table_densities_use_shared_variants(app: Callable) -> None:
    status, _, styles = request(app, "/static/styles.css")
    assert status == 200
    assert_css_rule(
        styles,
        ".surface",
        {"background": "var(--color-surface-default)"},
    )
    assert_css_rule(
        styles,
        ".content-frame",
        {"width": "fit-content", "max-width": "100%"},
    )
    assert_css_rule(styles, ".surface--clipped", {"overflow": "hidden"})
    assert_css_rule(
        styles,
        ".section-heading",
        {"column-gap": "var(--space-2)"},
    )
    assert_css_rule(
        styles,
        ".section-index",
        {"flex": "0 0 auto", "white-space": "nowrap"},
    )

    for path in ["/units", "/skills", "/fireteams"]:
        status, _, body = request(app, path)
        assert status == 200
        assert b'class="surface surface--clipped content-frame' in body

    assert_css_rule(
        styles,
        ".surface--subtle",
        {"background": "var(--color-surface-subtle)"},
    )
    assert_css_rule(
        styles,
        ".surface--highlighted",
        {"background": "var(--color-surface-highlight)"},
    )
    assert_css_rule(
        styles,
        ".surface--raised",
        {"box-shadow": "var(--shadow-card)"},
    )
    assert_css_rule(
        styles,
        ".data-table--compact",
        {
            "--table-cell-size": "var(--font-size-sm)",
            "--table-heading-size": "var(--font-size-xs)",
        },
    )

    for path in ["/static/unit.js", "/static/skill.js", "/static/catalog-detail.js"]:
        status, _, body = request(app, path)
        assert status == 200
        assert b"data-table--compact" in body

    status, _, weapon_detail = request(app, "/static/catalog-detail.js")
    assert status == 200
    assert (
        b'card.className = "surface surface--clipped content-frame weapon-profile"'
        in weapon_detail
    )
    assert b"const profileTitle = profile.mode || profile.name || variant.name;" in weapon_detail
    assert b'data-table--compact data-table--profile weapon-statline' in weapon_detail
    assert b'class=\\"table-column--descriptor\\" scope=\\"col\\">Ammunition</th>' in weapon_detail
    assert b'class=\\"table-column--metric\\" scope=\\"col\\">PS</th>' in weapon_detail
    assert b'["PS", profile.damage, "metric"]' in weapon_detail
    assert b"function weaponSavingDisplay(profile) {" in weapon_detail
    assert b"const saving = weaponSavingDisplay(profile);" in weapon_detail
    assert b"<th>DAM</th>" not in weapon_detail
    assert b'title.className = "surface-titlebar surface-titlebar--subtle";' in weapon_detail
    assert b"headingText" not in weapon_detail
    assert b'profileHeading.textContent = "Profile";' in weapon_detail
    assert b'propertiesHeading.textContent = heading;' in weapon_detail
    assert b'groupWeaponProperties(traitReferences)' in weapon_detail
    assert b'weaponTraitLinks(properties, heading !== "States")' in weapon_detail
    assert (
        b"function weaponTraitLinks(traits, showStatePrefix = true, asBadges = false)"
        in weapon_detail
    )
    assert b"function canonicalTraitName(" not in weapon_detail
    assert b"function traitSlug(" not in weapon_detail
    assert b"function traitUsageSectionGroup(item)" in weapon_detail
    assert (
        b"title.textContent = catalogName[0].toUpperCase() + catalogName.slice(1);" in weapon_detail
    )
    assert b'detail-heading detail-heading--rule trait-catalog-heading' in weapon_detail
    assert b"ruleReferenceHref(trait.public_reference)" in weapon_detail
    assert b"href = `/traits/${encodeURIComponent(trait.slug)}`;" in weapon_detail
    assert b".data-row-heading" in styles
    assert b'profileRow.className = "data-row"' in weapon_detail
    assert b'profileStats.className = "data-row-value"' in weapon_detail
    assert_css_rule(styles, ".data-row", {"display": "grid"})
    assert_css_rule(
        styles,
        ".data-row-value",
        {"border-inline-start": "1px solid var(--color-border-subtle)"},
    )
    assert b"--color-surface-data-header: #fafbf8" in styles
    assert_css_rule(
        styles,
        "thead th",
        {"background": "var(--color-surface-data-header)"},
    )
    assert_css_rule(
        styles,
        ".weapon-variants, .weapon-variant, .weapon-profile",
        {"width": "100%"},
    )
    assert_css_rule(
        styles,
        ".weapon-profile .weapon-ranges",
        {"width": "100%"},
    )

    status, _, body = request(app, "/static/unit.js")
    assert status == 200
    assert b'generalProfile.className = "surface content-frame general-profile"' in body
    assert_css_rule(
        styles,
        ".general-profile .profile-title",
        {"background": "var(--color-surface-highlight)"},
    )

    status, _, fireteams = request(app, "/fireteams")
    assert status == 200
    assert (
        b"surface surface--subtle surface--raised surface-body surface-body--flow "
        b"reading-width fireteam-reference" in fireteams
    )
    assert (
        b"surface surface--subtle surface--raised surface-body surface-body--flow "
        b"reading-width fireteam-chart-summary" in fireteams
    )

    status, _, fireteam_js = request(app, "/static/fireteams.js")
    assert status == 200
    assert (
        b'article.className = "surface surface--subtle surface--raised '
        b'reading-width fireteam-card";'
        in fireteam_js
    )

    status, _, rules_js = request(app, "/static/rules-reference.js")
    assert status == 200
    assert (
        b'article.className = prose ? "detail-group rule-prose" : '
        b'"surface surface--subtle detail-section";' in rules_js
    )

    status, _, body = request(app, "/about")
    assert status == 200
    assert b"surface surface--highlighted surface-body surface-body--flow about-callout" in body
    assert b"surface surface-body surface-body--flow about-principles" in body
    assert b'<h3 class="surface-title">Connectivity</h3>' in body
    assert b"Connected data</h3>" not in body
    assert b"surface surface--subtle surface-body surface-body--flow about-disclosure" in body

    assert_css_rule(
        styles,
        ".reading-width",
        {"width": "min(var(--reference-reading-width), 100%)"},
    )
    assert b".usage-section-group table.data-table--compact" not in styles


def test_unit_details_frontend_hides_empty_army_profile_item_rows(app: Callable) -> None:
    status, _, body = request(app, "/static/unit.js")
    assert status == 200
    assert body.count(b"if (!items.length) continue;") == 2


def test_unit_details_api_owns_general_profile_shared_item_semantics(
    app: Callable,
) -> None:
    status, _, body = request(app, "/api/units/1")
    assert status == 200
    unit = json.loads(body)
    general = unit["general_profiles"][0]
    assert general["profile_identity"] == "profile ranger"
    assert general["order_type"] == "regular"
    assert [item["name"] for item in general["shared_items"]["skills"]] == ["Stealth"]
    assert [item["name"] for item in general["shared_items"]["equipment"]] == ["Medikit"]
    assert [item["name"] for item in general["shared_items"]["weapons"]] == ["Combi Rifle"]

    status, _, script = request(app, "/static/unit.js")
    assert status == 200
    assert b"function generalProfileSkills(profiles, loadouts)" not in script
    assert b"profile.shared_items" in script


def test_unit_loadout_attribute_override_is_not_linked_as_a_skill(
    app: Callable,
) -> None:
    from infinity_db.skill_config import load_skill_source_config
    from infinity_db.unit_presentation import _separate_loadout_attribute_overrides

    slugs = {
        str(item.skill_ref)
        for item in load_skill_source_config()
        if item.classification == "attribute-override"
    }
    assert "bts-3" in slugs
    source_items = [
        {"id": 280, "slug": "bts-3", "name": "BTS=3"},
        {"id": 278, "slug": "bs-12", "name": "BS=12"},
    ]
    specific_items = {
        "skills": list(source_items),
        "equipment": [],
        "weapons": [],
    }
    _separate_loadout_attribute_overrides(specific_items, slugs)
    assert source_items[0]["name"] == "BTS=3"
    assert specific_items["attribute_overrides"] == [source_items[0]]
    assert specific_items["skills"] == [source_items[1]]

    status, _, script = request(app, "/static/unit.js")
    assert status == 200
    assert b'document.createElement(catalog ? "a" : "span")' in script
    assert b'appendClassifiedNonSkillRows(' in script
    assert b'["attribute_overrides", "Attribute overrides", "Attribute"]' in script


def test_non_skill_army_source_items_use_presentation_categories(app: Callable) -> None:
    from infinity_db.skill_config import load_skill_source_config
    from infinity_db.unit_presentation import _classify_skill_source_presentations

    classifications = {
        str(item.skill_ref): item.classification
        for item in load_skill_source_config()
    }
    source_skills = [
        {"id": 254, "slug": "gizmokit", "name": "Gizmokit"},
        {"id": 273, "slug": "medikit", "name": "MediKit"},
        {"id": 266, "slug": "bangbomb", "name": "Bangbomb"},
        {"id": 258, "slug": "regular", "name": "Regular"},
        {"id": 282, "slug": "infinity-team-ops", "name": "Infinity Team-Ops"},
        {"id": 280, "slug": "bts-3", "name": "BTS=3"},
        {"id": 278, "slug": "bs-12", "name": "BS=12"},
    ]
    native_bangbomb = {"id": 246, "slug": "bangbomb", "name": "Bangbomb"}
    items = {
        "skills": list(source_skills),
        "equipment": [native_bangbomb],
        "weapons": [],
    }

    _classify_skill_source_presentations(items, classifications)

    assert [item["name"] for item in items["skills"]] == ["BS=12"]
    assert [item["name"] for item in items["equipment"]] == [
        "Bangbomb", "Gizmokit", "MediKit"
    ]
    assert items["equipment"][0] is native_bangbomb
    assert all(item["source_classification"] == "equipment" for item in items["equipment"][1:])
    assert [item["name"] for item in items["attribute_overrides"]] == ["BTS=3"]
    assert [item["name"] for item in items["training"]] == ["Regular"]
    assert [item["name"] for item in items["source_markers"]] == ["Infinity Team-Ops"]
    assert len(source_skills) == 7  # input Army identities are preserved

    status, _, script = request(app, "/static/unit.js")
    assert status == 200
    assert b'profileItems(classifiedItems, null, fallbackLabel)' in script
    assert b'["training", "Training", "Training"]' in script
    assert b'["attribute_overrides", "Attribute overrides", "Attribute"]' in script
    # The source-only Team-Ops marker remains available in API data, not as a Skill link.
    assert b'["source_markers"' not in script


def test_unit_details_frontend_links_catalog_items_to_their_details(app: Callable) -> None:
    status, _, body = request(app, "/static/unit.js")
    assert status == 200
    assert b"function profileItems(items, catalog, fallbackLabel)" in body
    assert b"const routeId = item.slug || item.id;" in body
    assert b"link.href = `/${catalog}/${encodeURIComponent(routeId)}`" in body


def test_unit_details_frontend_presents_include_relationships(app: Callable) -> None:
    status, _, unit_js = request(app, "/static/unit.js")

    assert status == 200
    assert b"function includeTargetLink(target, anchorScope)" in unit_js
    assert b'{ value: "Includes", header: true' in unit_js
    assert b"loadout.loadout_payload_ids || []" in unit_js
    assert b"anchoredPayloads.has(payloadId)" in unit_js
    assert b'[army.id, ...(army.availability_flags || [])].join("-")' in unit_js
    assert b"details.open = true" in unit_js
    assert b"function compositeOptionTable(options, anchorScope)" in unit_js
    assert b'"Composite option", "PTS", "SWC"' in unit_js
    assert b"function compositeOptionOrderSummary(option)" in unit_js
    assert b"option.order_presentations?.[index]?.label" in unit_js
    assert b'section.append(subheading("Composite options"));' in unit_js


def test_unit_frontend_presents_army_relationships_and_declared_membership_filter(
    app: Callable,
) -> None:
    status, _, unit_js = request(app, "/static/unit.js")
    assert status == 200
    assert b"function renderArmyRelationships(unit, armies)" in unit_js
    assert b'"Reinforcement relationships" : "Army relationships"' in unit_js
    assert (
        b'section.className = "detail-group reading-width '
        b'army-relationships developer-only";' in unit_js
    )
    assert b'diagnostic.className = "developer-only";' in unit_js
    assert b'link.href = shareStateHref("/units", "units", { army_id: identifier });' in unit_js
    assert (
        b'link.href = shareStateHref("/units", "units", '
        b'{ declared_faction_id: membership.source_faction_id });' in unit_js
    )
    assert b"not a complete Army List validation" in unit_js
    assert b"broader than current Army-list" in unit_js
    assert b"this faction identity has no current Army list" in unit_js

    status, _, units_js = request(app, "/static/units.js")
    assert status == 200
    assert b'declaredFactionId = params.get("declared_faction_id") || ""' in units_js
    assert b'params.set("declared_faction_id", state.declaredFactionId)' in units_js
    assert b"renderDeclaredMembershipContext(data)" in units_js
    assert b"may not be available in the faction's current Army lists" in units_js

    status, _, api_js = request(app, "/static/api.js")
    assert status == 200
    assert b'params.set("declared_faction_id", declaredFactionId)' in api_js

    status, _, styles = request(app, "/static/styles.css")
    assert status == 200
    assert_css_rule(
        styles, ".reading-width", {"width": "min(var(--reference-reading-width), 100%)"}
    )


def test_unit_details_frontend_presents_source_attributed_notes(app: Callable) -> None:
    status, _, unit_js = request(app, "/static/unit.js")

    assert status == 200
    assert b"function renderSourceNotes(unit, armies)" in unit_js
    assert b'heading("Unit notes")' in unit_js
    assert b'heading("Source notes")' not in unit_js
    assert b"it is not a rule for every profile shown for this Unit" in unit_js
    assert b'intro.className = "detail-copy army-relationship-intro developer-only";' in unit_js
    assert b"const appliesToAllShownArmies = shownArmyIds.size > 0" in unit_js
    assert b"if (sourceNote.armies.length && !appliesToAllShownArmies)" in unit_js
    assert b"item.append(armyExplorerLink(army));" in unit_js


def test_unit_details_frontend_presents_selection_relationships(app: Callable) -> None:
    status, _, unit_js = request(app, "/static/unit.js")

    assert status == 200
    assert b"function renderSelectionRelationships(unit, armies)" in unit_js
    assert b'heading("Selection relationships")' in unit_js
    assert (
        b'section.className = "detail-group reading-width '
        b'selection-relationships developer-only";' in unit_js
    )
    assert b'if (relation.family === "same-logical-cross-context-exclusive")' in unit_js
    assert b'else if (relation.family === "cross-logical-shared-cardinality")' in unit_js
    assert b'else if (relation.family === "single-logical-cardinality")' in unit_js
    assert b"appendUnitLinks(item, members);" in unit_js
    assert b"profileGroupLink(army, member.group_id)" in unit_js
    assert b"profileGroupLink(army, target.group_id)" in unit_js
    assert b"dependencyOptionLinks(army, target)" in unit_js
    assert b"Source parameters:" in unit_js
    assert b"InfinityDB does not validate complete Army Lists" in unit_js
    assert b"profilesHeading.id = groupAnchor" in unit_js
    assert b"if (!groupAnchored) loadoutsHeading.id = groupAnchor" in unit_js

    status, _, styles = request(app, "/static/styles.css")
    assert status == 200
    assert_css_rule(
        styles, ".reading-width", {"width": "min(var(--reference-reading-width), 100%)"}
    )
    assert b'sourceParameters.className = "detail-source selection-source-parameters";' in unit_js
    assert_css_rule(
        styles,
        ".detail-source",
        {
            "color": "var(--color-text-tertiary)",
            "font-size": "var(--font-size-sm)",
        },
    )


def test_unit_details_frontend_presents_peripheral_relationships(app: Callable) -> None:
    status, _, unit_js = request(app, "/static/unit.js")
    assert status == 200
    assert b"function appendPeripheralRows(rows, item, anchorScope, colSpan = null)" in unit_js
    assert b'profileHelpLabel("Included peripherals", "peripheral")' in unit_js
    assert b'profileHelpLabel("Attached peripherals", "peripheral")' in unit_js
    assert b'profileHelpLabel("Selectable peripherals", "peripheral")' in unit_js
    assert b"group.append(unitLink(target));" in unit_js
    assert b"function renderPeripheralRelationships(unit)" in unit_js
    assert b"const controllers = unit.peripheral_controllers || [];" in unit_js
    assert b"item.append(unitLink(access.controller));" in unit_js
    assert b"this listing does not assign it to a particular Controller" in unit_js

    status, _, styles = request(app, "/static/styles.css")
    assert status == 200
    assert_css_rule(
        styles, ".reading-width", {"width": "min(var(--reference-reading-width), 100%)"}
    )
    assert (
        b'surface surface--clipped content-frame surface-body surface-body--compact '
        b'connected-unit-surface' in unit_js
    )
    assert_css_rule(styles, ".surface-body--compact", {"padding": "12px 16px 16px"})


@pytest.mark.full_assets
@pytest.mark.parametrize(
    "symbol",
    ["regular", "irregular", "impetuous", "tactical", "lieutenant"],
)
def test_order_symbols_are_served(app: Callable, symbol: str) -> None:
    status, headers, body = request(app, f"/static/orders/{symbol}.svg")
    assert status == 200
    assert headers["content-type"] == "image/svg+xml"
    assert b"<svg" in body


@pytest.mark.full_assets
@pytest.mark.parametrize("symbol", ["peripheral", "hackable", "cube", "cube-2"])
def test_characteristic_symbols_are_served(app: Callable, symbol: str) -> None:
    status, headers, body = request(app, f"/static/characteristics/{symbol}.svg")
    assert status == 200
    assert headers["content-type"] == "image/svg+xml"
    assert b"<svg" in body


def test_unit_details_frontend_renders_order_symbols_as_content(app: Callable) -> None:
    status, _, body = request(app, "/static/unit.js")
    assert status == 200
    assert b"function profileTitle(profile, profileSymbols = null)" in body
    assert b"generalProfile.append(profileTitle(profile, profileSymbols), table(" in body
    assert b"loadout.symbol_descriptors || []" in body
    assert b"function generalProfileOrderType(profiles, loadouts)" not in body
    assert b"function lieutenantOrderCount(items)" not in body
    assert b"function characteristicSymbolTypes(profiles)" not in body
    assert b"descriptor.symbol_path" in body
    assert b"descriptor.label" in body
    assert b'"profile-summary table-row--stacked loadout-start"' in body


def test_rules_badges_and_desktop_sidebar_use_consistent_presentation(app: Callable) -> None:
    status, _, rules_reference = request(app, "/static/rules-reference.js")
    assert status == 200
    assert rules_reference.index(b"for (const label of labels)") < rules_reference.index(
        b"for (const category of categories)"
    )

    status, _, styles = request(app, "/static/styles.css")
    assert status == 200
    assert_css_rule(
        styles,
        ".sidebar",
        {
            "--sidebar-section-gap": "clamp(12px, 2vh, 24px)",
            "--sidebar-edge-padding-top": "clamp(14px, 2vh, 24px)",
            "--sidebar-edge-padding-bottom": "clamp(14px, 2vh, 24px)",
            "--sidebar-body-padding": "clamp(12px, 2.5vh, 24px)",
        },
    )
    assert_css_rule(
        styles,
        ".nav-item",
        {"padding": "clamp(7px, 0.9vh, 9px) 10px"},
    )


def test_preference_state_and_distance_formatter_are_served(app: Callable) -> None:
    status, headers, preferences = request(app, "/static/preferences.js")
    assert status == 200
    assert headers["content-type"].startswith("text/javascript")
    assert b"function distanceUnit()" in preferences
    assert b"distanceunitchange" not in preferences

    status, _, distance = request(app, "/static/distance.js")
    assert status == 200
    assert b'from "./preferences.js"' in distance
    assert b"function formatDistanceExtra(" in distance
    assert b"function formatSkillDistanceExtra(" in distance

    status, _, settings = request(app, "/static/settings.js")
    assert status == 200
    assert b"distanceunitchange" in settings


def test_developer_cache_toggle_is_served(app: Callable) -> None:
    status, _, body = request(app, "/static/settings.js")
    assert status == 200
    assert b"function initializeDisableCacheToggle()" in body
    assert b'document.documentElement.dataset.disableCache = "false";' in body

    status, _, transport = request(app, "/static/api-transport.js")
    assert status == 200
    assert b"function cacheBustedUrl(path)" in transport
    assert b'document.documentElement.dataset.disableCache !== "true"' in transport

    status, _, body = request(app, "/units")
    assert status == 200
    assert b'id="disable-cache-toggle"' in body
    assert b"setting-row developer-only" in body


def test_skill_distance_display_uses_api_parameter_semantics(app: Callable) -> None:
    status, _, distance = request(app, "/static/distance.js")
    assert status == 200
    assert b"function formatSkillDistanceExtra(value, parameterSemantics = null)" in distance
    assert b"parameterSemantics?.positive_sign" in distance

    status, _, unit = request(app, "/static/unit.js")
    assert status == 200
    assert b'from "./unit-presentation.js"' in unit
    assert b"formatProfileItem(item, fallbackLabel)" in unit

    for asset in ("skill.js", "skill-extras.js", "unit-presentation.js"):
        status, _, body = request(app, f"/static/{asset}")
        assert status == 200
        assert b"parameter_semantics" in body
        assert b"Super-Jump" not in body
        assert b"Forward Deployment" not in body


def test_skill_extras_page_and_api_are_served(app: Callable) -> None:
    status, headers, body = request(app, "/skill-extras")
    assert status == 200
    assert headers["content-type"].startswith("text/html")
    assert b"skill-extras.js" in body

    status, _, script = request(app, "/static/skill-extras.js")
    assert status == 200
    assert b"unit.public_slug || unit.id" in script

    status, headers, body = request(app, "/api/skill-extras")
    assert status == 200
    assert headers["content-type"].startswith("application/json")
    assert json.loads(body) == {"items": []}


def test_browser_share_state_codec_is_versioned_scoped_and_legacy_compatible(app: Callable) -> None:
    status, _, script = request(app, "/static/share-state.js")
    assert status == 200
    assert b'const TOKEN_PARAMETER = "s";' in script
    assert b'const TOKEN_VERSION = "v1";' in script
    for scope in (b'u', b'c', b'f', b'd', b's', b'g', b'n'):
        assert b'scope: "' + scope + b'"' in script
    assert b'base64UrlEncode(bytes)' in script
    assert b'appendVarUint(bytes, encoded.length)' in script
    assert b'const legacy = legacyState(definition, source);' in script
    assert b'const hasLegacy = definition.fields.some((field) => source.has(field));' in script
    assert b'if (hasLegacy) return { params: legacy' in script
    assert b'url.searchParams.delete(TOKEN_PARAMETER)' in script
    assert b'url.searchParams.set(TOKEN_PARAMETER, token)' in script


def test_catalog_search_state_is_shareable(app: Callable) -> None:
    status, _, helper = request(app, "/static/catalog-search-state.js")
    assert status == 200
    assert b'from "./share-state.js"' in helper
    assert b'readShareState("catalog").params.get("q")' in helper
    assert b'writeShareState("catalog", query ? { q: query } : {}, { replace: true })' in helper

    for asset in ("catalog-list.js", "reference-catalog.js"):
        status, _, script = request(app, f"/static/{asset}")
        assert status == 200
        assert b'from "./catalog-search-state.js"' in script
        assert b'elements.search.value = readCatalogSearchQuery();' in script
        assert b'replaceCatalogSearchQuery(elements.search.value);' in script

    status, headers, script = request(
        app, f"/static/catalog-list.js?v={STATIC_ASSET_VERSION}"
    )
    assert status == 200
    assert headers["cache-control"] == "public, max-age=31536000, immutable"
    assert (
        f'from "./catalog-search-state.js?v={STATIC_ASSET_VERSION}"'.encode() in script
    )


@pytest.mark.parametrize(
    ("path", "heading"),
    [
        ("/skills", b">Browse skills</h2>"),
        ("/equipment", b">Browse equipment</h2>"),
        ("/weapons", b">Browse weapons</h2>"),
        ("/traits", b">Browse traits</h2>"),
        ("/states", b">Browse states</h2>"),
        ("/hacking-programs", b">Browse Hacking Programs</h2>"),
        ("/ammunition", b">Browse ammunition</h2>"),
        ("/labels", b">Browse labels</h2>"),
        ("/rules", b">Browse general rules</h2>"),
    ],
)
def test_rules_reference_lists_use_browse_language(
    app: Callable, path: str, heading: bytes
) -> None:
    status, _, body = request(app, path)

    assert status == 200
    assert heading in body
    assert b" catalog</h2>" not in body
    assert b" catalog</caption>" not in body
    assert b"Gathering catalog entries." not in body


def test_rules_reference_detail_usage_captions_use_player_language(app: Callable) -> None:
    status, _, body = request(app, "/static/catalog-detail.js")

    assert status == 200
    assert b"Units using this variant" in body
    assert b"Units using this catalog variant" not in body


def test_traits_page_and_api_are_served(app: Callable) -> None:
    status, headers, body = request(app, "/traits")
    assert status == 200
    assert headers["content-type"].startswith("text/html")
    assert b"catalog-list.js" in body
    assert b'href="/traits" aria-current="page"' in body
    assert b">Browse traits</h2>" in body
    assert b"Traits catalog" not in body

    status, headers, body = request(app, "/api/traits")
    assert status == 200
    assert headers["content-type"].startswith("application/json")
    assert json.loads(body) == {"items": []}

    status, headers, body = request(app, "/traits/suppressive-fire")
    assert status == 200
    assert headers["content-type"].startswith("text/html")
    assert b"catalog-detail.js" in body

    status, _, body = request(app, "/api/traits/suppressive-fire")
    assert status == 404
    assert json.loads(body)["error"] == "Trait not found"

    status, _, body = request(app, "/static/catalog-list.js")
    assert status == 200
    assert b'from "./api.js"' in body
    assert b"getCatalogItems(page, pageController.signal)" in body
    assert b"fetch(" not in body
    assert (
        b'["skills", "equipment", "weapons", "traits", "states", "hacking-programs"]'
        b".includes(page)" in body
    )
    assert b"const routeId = item.slug || item.id;" in body
    assert b"link.href = `/${page}/${encodeURIComponent(routeId)}`;" in body


def test_reference_catalog_pages_and_rules_backed_apis_are_served(
    app: Callable, tmp_path: Path
) -> None:
    for path, heading, current_href in (
        ("/ammunition", b"Browse ammunition", b"/ammunition"),
        ("/labels", b"Browse labels", b"/labels"),
        ("/rules", b"Browse general rules", b"/rules"),
    ):
        status, headers, body = request(app, path)
        assert status == 200
        assert headers["content-type"].startswith("text/html")
        assert heading in body
        assert b'href="' + current_href + b'" aria-current="page"' in body
        assert b"reference-catalog.js" in body

    for path in ("/api/ammunition", "/api/labels", "/api/rules"):
        status, _, body = request(app, path)
        assert status == 200
        assert json.loads(body) == {"items": []}

    root = Path(__file__).parents[1]
    rules_app = create_app_from_database_set(root / "data/generated")

    status, _, body = request(rules_app, "/api/ammunition")
    assert status == 200
    ammunition = {item["slug"]: item for item in json.loads(body)["items"]}
    assert len(ammunition) == 11
    assert ammunition["ap"]["name"] == "Armor Piercing (AP) Ammunition"
    assert ammunition["shock"]["name"] == "Shock Ammunition"

    status, headers, body = request(rules_app, "/ammunition/shock")
    assert status == 200
    assert headers["content-type"].startswith("text/html")
    assert b"reference-detail.js" in body

    status, _, body = request(rules_app, "/api/ammunition/shock")
    assert status == 200
    shock = json.loads(body)
    assert shock["slug"] == "shock"
    assert shock["rules"][0]["id"] == "ammunition:shock"
    assert shock["rules"][0]["citations"][0]["source_id"] == "wiki-en-20261116-075926"

    status, _, body = request(rules_app, "/api/rules")
    assert status == 200
    general_rules = {item["slug"]: item for item in json.loads(body)["items"]}
    assert set(general_rules) == set(source_rules(root))
    assert general_rules["game-sequence"]["name"] == "Game Sequence"
    assert general_rules["order-pool"]["name"] == "Order Pool"
    assert general_rules["automatic-reaction-order"]["name"] == "Automatic Reaction Order"
    assert general_rules["command-tokens"]["name"] == "Command Tokens"
    assert general_rules["reinforcements-extra"]["name"] == "Reinforcements Extra"
    assert general_rules["initiative-roll"]["name"] == "Initiative Roll"
    assert general_rules["combat-group"]["name"] == "Combat Group"
    assert general_rules["army-retreat"]["name"] == "Army Retreat!"
    assert general_rules["standard-game"]["name"] == "Standard Game"
    assert general_rules["game-modes"]["name"] == "Game Modes"
    assert general_rules["specialist-troops-standard"]["name"] == "Specialist Troops"
    assert general_rules["modifiers-explained"]["name"] == "Modifiers Explained (MODs)"
    assert general_rules["deployment-phase"]["name"] == "Deployment Phase"
    assert general_rules["regular-order"]["name"] == "Regular Order"
    assert general_rules["irregular-order"]["name"] == "Irregular Order"
    assert general_rules["loss-of-lieutenant"]["name"] == "Loss of Lieutenant"
    assert general_rules["peripheral-type-servant"]["name"] == "Peripheral (Servant)"
    for subtype in ("servant", "synchronized", "control", "ancillary", "cyberplug"):
        status, _, body = request(rules_app, f"/api/rules/peripheral-type-{subtype}")
        assert status == 200
        rule = json.loads(body)["rules"][0]
        if subtype == "ancillary":
            assert any(
                token.get("target") == "rule:fireteam-general"
                and token.get("public_reference") == {"href": "/fireteams"}
                for clause in rule["fact_tokens"]["clarifications"] for token in clause
            )
        assert rule["id"] == f"rule:peripheral-type:{subtype}"
        assert rule["facts"]["effects"]
        assert rule["fact_tokens"]["effects"]
        assert any(
            token.get("public_reference")
            for clause in rule["fact_tokens"]["effects"]
            for token in clause
        )
        status, _, _ = request(rules_app, f"/rules/peripheral-type-{subtype}")
        assert status == 200
    assert general_rules["hacking-area"]["name"] == "Hacking Area"
    assert general_rules["supportware"]["name"] == "Supportware"
    assert general_rules["special-dice"]["name"] == "Special Dice (+1 SD)"
    assert general_rules["face-to-face-rolls"]["name"] == "Face to Face Rolls"
    assert general_rules["saving-rolls"]["name"] == "Saving Rolls"
    assert general_rules["guts-roll"]["name"] == "Guts Roll"
    assert general_rules["order-expenditure-sequence"]["name"] == "Order Expenditure Sequence"
    assert general_rules["coordinated-orders"]["name"] == "Coordinated Orders"

    status, _, body = request(rules_app, "/api/rules/coordinated-orders")
    assert status == 200
    coordinated = json.loads(body)
    assert coordinated["rules"][0]["id"] == "rule:coordinated-orders"
    assert any(
        token.get("target") == "rule:special-dice"
        and token.get("public_reference") is not None
        for clause in coordinated["rules"][0]["fact_tokens"]["clarifications"]
        for token in clause
    )
    status, headers, _ = request(rules_app, "/rules/coordinated-orders")
    assert status == 200
    assert headers["content-type"].startswith("text/html")

    status, _, body = request(rules_app, "/api/rules/order-expenditure-sequence")
    assert status == 200
    order = json.loads(body)
    assert order["rules"][0]["id"] == "rule:order-expenditure-sequence"
    assert any(
        token.get("target") == "trait:disposable-x"
        and token.get("public_reference") is not None
        for clause in order["rules"][0]["fact_tokens"]["restrictions"]
        for token in clause
    )
    status, headers, _ = request(rules_app, "/rules/order-expenditure-sequence")
    assert status == 200
    assert headers["content-type"].startswith("text/html")

    status, _, body = request(rules_app, "/api/rules/guts-roll")
    assert status == 200
    guts = json.loads(body)
    assert guts["rules"][0]["id"] == "rule:guts-roll"
    assert any(
        token.get("target") == "skill:courage"
        and token.get("public_reference") is not None
        for clause in guts["rules"][0]["fact_tokens"]["clarifications"]
        for token in clause
    )
    status, headers, _ = request(rules_app, "/rules/guts-roll")
    assert status == 200
    assert headers["content-type"].startswith("text/html")

    for slug, skill_ref in (
        ("face-to-face-rolls", "skill:dodge"),
        ("saving-rolls", "ammunition:para"),
    ):
        status, _, body = request(rules_app, f"/api/rules/{slug}")
        assert status == 200
        record = json.loads(body)
        assert record["rules"][0]["id"] == f"rule:{slug}"
        assert any(
            token.get("target") == skill_ref and token.get("public_reference")
            for clause in record["rules"][0]["fact_tokens"][
                "clarifications" if slug == "face-to-face-rolls" else "restrictions"
            ]
            for token in clause
        )
        status, headers, _ = request(rules_app, f"/rules/{slug}")
        assert status == 200
        assert headers["content-type"].startswith("text/html")

    for rule_slug, expected_reference in (
        ("hacking-area", "equipment:repeater"),
        ("supportware", "skill:hacker"),
    ):
        status, _, body = request(rules_app, f"/api/rules/{rule_slug}")
        assert status == 200
        rule = json.loads(body)
        assert rule["rules"][0]["id"] == f"rule:{rule_slug}"
        assert any(
            token.get("target") == expected_reference
            and token.get("public_reference") is not None
            for token in rule["rules"][0]["summary_tokens"]
        )

    status, _, body = request(rules_app, "/api/rules/special-dice")
    assert status == 200
    special_dice = json.loads(body)
    assert special_dice["slug"] == "special-dice"
    assert special_dice["rules"][0]["id"] == "rule:special-dice"
    assert any(
        token.get("target") == "skill:berserk" and token.get("public_reference")
        for tokens in special_dice["rules"][0]["fact_tokens"]["restrictions"]
        for token in tokens
    )
    status, headers, body = request(rules_app, "/rules/special-dice")
    assert status == 200
    assert headers["content-type"].startswith("text/html")

    status, _, body = request(rules_app, "/api/equipment")
    assert status == 200
    equipment_items = {item["slug"]: item for item in json.loads(body)["items"]}
    assert equipment_items["firewall"]["name"] == "Firewall"
    assert equipment_items["firewall"]["use_count"] == 0

    status, _, body = request(rules_app, "/api/equipment/firewall")
    assert status == 200
    firewall = json.loads(body)
    assert firewall["slug"] == "firewall"
    assert firewall["rules"][0]["id"] == "equipment:firewall"
    assert not firewall["variants"]
    assert any("+3" in text for text in firewall["rules"][0]["facts"]["effects"])

    rules_database = rules_app.rules_database
    assert rules_database is not None
    tinbot_variant = rules_database.composed_record("equipment:tinbot-firewall")
    assert tinbot_variant is not None
    assert rule_record_public_reference(rules_app.database, tinbot_variant) is None
    assert rules_app.api.equipment_catalog.get_equipment("tinbot-firewall") is None

    # Source 188 is reviewed, but absent from this Army snapshot: it is not
    # a standalone Equipment page or a member of the Army-variant list.
    neuro_variant = rules_database.composed_record("equipment:tinbot-neurocinetics")
    assert neuro_variant is not None
    assert neuro_variant["variant_semantics"]["inheritance"] == "source"
    assert any(
        relation["type"] == "uses-effects-of"
        and relation["record_id"] == "skill:neurocinetics"
        for relation in neuro_variant["relations"]
    )
    assert rule_record_public_reference(rules_app.database, neuro_variant) is None
    assert rules_app.api.equipment_catalog.get_equipment("tinbot-neurocinetics") is None
    # The current published Army *does* contain Repeater. It must resolve
    # from that source, not be dropped by the older synthetic Army fixture.
    assert "repeater" in equipment_items
    assert rules_app.api.equipment_catalog.get_equipment("repeater") is not None

    assert "fireteam-general" not in general_rules
    assert "profile-help-unit-profile" not in general_rules

    status, headers, body = request(rules_app, "/rules/loss-of-lieutenant")
    assert status == 200
    assert headers["content-type"].startswith("text/html")
    assert b"reference-detail.js" in body

    status, _, body = request(rules_app, "/api/rules/loss-of-lieutenant")
    assert status == 200
    loss_of_lieutenant = json.loads(body)
    assert loss_of_lieutenant["slug"] == "loss-of-lieutenant"
    assert loss_of_lieutenant["rules"][0]["id"] == "rule:loss-of-lieutenant"
    loss_rule = loss_of_lieutenant["rules"][0]
    loss_requirements = " ".join(loss_rule["facts"]["requirements"])
    loss_effects = " ".join(loss_rule["facts"]["effects"])
    assert "at the beginning of the [[skill:lieutenant|Lieutenant]]'s next Active Turn" in (
        loss_requirements
    )
    assert "unless [[state:isolated|Isolated]] has been canceled before then" in (
        loss_requirements
    )
    assert (
        "after it has triggered this army-level situation does not itself "
        "cancel that situation"
    ) in loss_effects
    assert {
        (citation["source_id"], citation["page"])
        for citation in loss_rule["citations"]
    } >= {
        ("n5-core-v5.3-pdf", 168),
        ("n5-core-v5.3-es-pdf", 161),
    }
    assert any(
        token.get("target") == "state:isolated"
        and token.get("public_reference") is not None
        for clause in loss_rule["fact_tokens"]["requirements"]
        for token in clause
    )
    lieutenant_reference = next(
        token
        for token in loss_of_lieutenant["rules"][0]["summary_tokens"]
        if token["type"] == "reference"
    )
    assert lieutenant_reference["target"] == "skill:lieutenant"
    assert lieutenant_reference["public_reference"]["catalog"] == "skills"

    status, _, body = request(rules_app, "/api/rules/tactical-order")
    assert status == 200
    tactical_order = json.loads(body)
    assert [item["name"] for item in tactical_order["category_peers"]] == [
        "Irregular Order",
        "Regular Order",
        "Special Lieutenant Order",
    ]
    assert tactical_order["related_category_peers"] == [
        {
            "id": "skill:impetuous",
            "name": "Impetuous",
            "domain": "Skill",
            "public_reference": {"catalog": "skills", "id": "impetuous"},
        }
    ]

    status, _, body = request(rules_app, "/api/labels")
    assert status == 200
    labels = {item["slug"]: item for item in json.loads(body)["items"]}
    assert len(labels) == 24
    assert labels["hackable"]["name"] == "Hackable"

    status, _, body = request(rules_app, "/api/labels/negative-feedback")
    assert status == 200
    nfb = json.loads(body)
    assert "same Trooper" in nfb["description"]
    assert "cancels and overrides" in nfb["description"]
    assert "Only one NFB effect" in nfb["description"]
    assert {item["href"] for item in nfb["used_by"]} >= {
        "/equipment/albedo",
        "/equipment/holoprojector",
        "/hacking-programs/cybermask",
        "/hacking-programs/white-noise",
        "/skills/impersonation",
        "/skills/mimetism",
    }

    status, _, body = request(rules_app, "/api/labels/non-reloadable")
    assert status == 200
    label = json.loads(body)
    assert label["name"] == "Non-Reloadable"
    references = {
        token["target"]: token["public_reference"]
        for token in label["description_tokens"] if token["type"] == "reference"
    }
    assert references["state:unloaded"] == {"catalog": "states", "id": "unloaded"}
    assert references["trait:disposable-x"] == {"catalog": "traits", "id": "disposable-x"}

    status, _, body = request(rules_app, "/api/labels/cc-attack")
    assert status == 200
    assert json.loads(body)["used_by"] == [
        {
            "catalog": "skills",
            "catalog_name": "Skills",
            "name": "Berserk",
            "href": "/skills/berserk",
        }
    ]

    status, _, body = request(rules_app, "/api/labels/comms-equipment")
    assert status == 200
    comms_equipment_users = json.loads(body)["used_by"]
    assert {item["href"] for item in comms_equipment_users} == {
        "/equipment/deployable-repeater",
        "/equipment/evo-hacking-device",
        "/equipment/hacking-device",
        "/equipment/hacking-device-plus",
        "/equipment/killer-hacking-device",
        "/equipment/repeater",
    }
    assert {item["catalog_name"] for item in comms_equipment_users} == {"Equipment"}

    status, _, body = request(rules_app, "/api/search", query="q=Shock")
    assert status == 200
    assert {
        (item["domain"], item["name"], item["href"])
        for item in json.loads(body)["items"]
    } >= {("Ammunition type", "Shock Ammunition", "/ammunition/shock")}

    status, _, body = request(rules_app, "/api/search", query="q=Hackable")
    assert status == 200
    assert {
        (item["domain"], item["name"], item["href"])
        for item in json.loads(body)["items"]
    } >= {("Label", "Hackable", "/labels/hackable")}

    status, _, body = request(rules_app, "/api/search", query="q=Loss of Lieutenant")
    assert status == 200
    assert {
        (item["domain"], item["name"], item["href"])
        for item in json.loads(body)["items"]
    } >= {("General rule", "Loss of Lieutenant", "/rules/loss-of-lieutenant")}

    status, _, script = request(rules_app, "/static/reference-detail.js")
    assert status == 200
    assert b'from "./maintained-text.js"' in script
    assert b"appendMaintainedText(" in script

    status, _, renderer = request(rules_app, "/static/rules-reference.js")
    assert status == 200
    assert b"maintainedTextFragment" in renderer
    assert b"label.description_tokens" in renderer
    assert b'href: label.id ? `/labels/${encodeURIComponent(label.id)}` : null' in renderer

    status, _, detail_script = request(rules_app, "/static/reference-detail.js")
    assert status == 200
    assert b'heading.textContent = "Used by"' in detail_script
    assert b"item.used_by" in detail_script
    assert b'heading.textContent = "Same category"' in detail_script
    assert b'heading.textContent = "Related"' in detail_script
    assert b"item.related_category_peers" in detail_script

def test_hacking_program_pages_and_empty_api_are_served(app: Callable) -> None:
    status, headers, body = request(app, "/hacking-programs")
    assert status == 200
    assert headers["content-type"].startswith("text/html")
    assert b">Browse Hacking Programs</h2>" in body
    assert b"Hacking Program catalog" not in body
    assert (
        b"Browse Hacking Program profiles, targets, Devices, Skills, States, and related rules."
        in body
    )
    assert b"reviewed N5.3 rules semantics" not in body
    assert b"reviewed rules" not in body
    assert b'href="/hacking-programs" aria-current="page"' in body
    assert b'>Uses</th>' not in body

    status, _, body = request(app, "/api/hacking-programs")
    assert status == 200
    assert json.loads(body) == {"items": []}

    status, headers, body = request(app, "/hacking-programs/carbonite")
    assert status == 200
    assert headers["content-type"].startswith("text/html")
    assert b"hacking-program-detail.js" in body

    status, _, script = request(app, "/static/hacking-program-detail.js")
    assert status == 200
    assert b'detail-group reading-width rules-reference hacking-program-profile' in script
    assert b'from "./rules-reference.js"' in script
    assert (
        b"rulesReferenceArticle(rule, { leadingContent, headerContent, beforeRelations })"
        in script
    )
    assert b'detail-card hacking-program-profile-card' not in script
    assert b'from "./skill-categories.js"' in script
    assert b"skillCategoryBadge(category)" in script
    assert b"baselineDevicesGroup(program)" in script
    assert b"No baseline Hacking Device includes this Program." in script
    assert b"including as an Upgrade Program." in script
    assert b"source-specific associations" not in script
    assert (
        b"[\"Targets\", program.targets?.length ? program.targets.join(\", \") : null, "
        b"\"descriptor\"]" in script
    )
    assert b"headerContent" in script
    assert b"beforeRelations" in script
    assert b"rulesReferenceSection" not in script
    assert b'"Entire Order"' not in script

    status, _, body = request(app, "/api/hacking-programs/carbonite")
    assert status == 404
    assert json.loads(body)["error"] == "Hacking Program not found"


def test_states_page_and_rules_backed_api_are_served(app: Callable, tmp_path: Path) -> None:
    status, headers, body = request(app, "/states")
    assert status == 200
    assert headers["content-type"].startswith("text/html")
    assert b">Browse states</h2>" in body
    assert b"States catalog" not in body
    assert b'href="/states" aria-current="page"' in body
    assert b'>Uses</th>' not in body

    status, _, body = request(app, "/api/states")
    assert status == 200
    assert json.loads(body) == {"items": []}

    root = Path(__file__).parents[1]
    rules_app = create_app_from_database_set(root / "data/generated")

    status, _, body = request(rules_app, "/api/states")
    assert status == 200
    items = json.loads(body)["items"]
    states = {item["id"]: item for item in items}
    assert len(states) == len(items) == 26
    assert len([item for item in items if "season" not in item]) == 24
    its_states = {item["id"]: item for item in items if "season" in item}
    assert set(its_states) == {"casevac", "its-17-casevac"}
    assert its_states["its-17-casevac"]["season"] == {
        "collection": "its-17", "revision": "0.2",
    }
    assert its_states["its-17-casevac"]["name"] == "Casevac State"
    assert its_states["casevac"]["season"] == {
        "collection": "its-18", "revision": "2026.09.11",
    }
    assert its_states["casevac"]["name"] == "Casevac State"
    assert states["unconscious"]["name"] == "Unconscious State"
    assert states["targeted"]["name"] == "Targeted State"

    status, headers, body = request(rules_app, "/states/unconscious")
    assert status == 200
    assert headers["content-type"].startswith("text/html")
    assert b"catalog-detail.js" in body

    status, _, body = request(rules_app, "/api/states/unconscious")
    assert status == 200
    state = json.loads(body)
    assert state["slug"] == "unconscious"
    assert {
        relation["record"]["name"]
        for relation in state["rules"][0]["display_relations"]
        if relation["type"] == "cancels-state" and relation["direction"] == "inbound"
    } == {"Doctor", "Engineer", "GizmoKit", "MediKit", "Regeneration"}
    doctor = next(
        relation["record"]
        for relation in state["rules"][0]["display_relations"]
        if relation["record"]["name"] == "Doctor"
    )
    assert doctor["public_reference"] == {"catalog": "skills", "id": "doctor"}

    status, _, body = request(rules_app, "/api/states/not-a-state")
    assert status == 404
    assert json.loads(body)["error"] == "State not found"


def test_cube_profile_characteristic_resolves_to_canonical_equipment(
    tmp_path: Path, app_database_template: Path
) -> None:
    database_path = tmp_path / "cube.db"
    shutil.copy2(app_database_template, database_path)
    with sqlite3.connect(database_path) as connection:
        logical_unit_id = connection.execute(
            "SELECT id FROM logical_units WHERE slug = ?", ("ranger-prototype",)
        ).fetchone()[0]
        profile_payload_id = connection.execute(
            "SELECT id FROM profile_payloads WHERE logical_unit_id = ? ORDER BY id LIMIT 1",
            (logical_unit_id,),
        ).fetchone()[0]
        connection.execute(
            "INSERT INTO characteristics (id, name, source_defined) VALUES (?, ?, ?)",
            (999, "Cube", 1),
        )
        position = connection.execute(
            "SELECT COALESCE(MAX(position), 0) + 1 FROM profile_payload_characteristics "
            "WHERE profile_payload_id = ?",
            (profile_payload_id,),
        ).fetchone()[0]
        connection.execute(
            "INSERT INTO profile_payload_characteristics "
            "(profile_payload_id, position, characteristic_id) VALUES (?, ?, ?)",
            (profile_payload_id, position, 999),
        )
    _refresh_published_content_checksum(database_path)

    root = Path(__file__).parents[1]
    rules_path = tmp_path / "rules_n5.db"
    export_rules_database(load_curated_directory(root / "data" / "curated"), rules_path)
    rules_app = _isolated_rules_projection(database_path, rules_path)

    status, _, body = request(rules_app, "/api/equipment")
    assert status == 200
    equipment = {item["slug"]: item for item in json.loads(body)["items"]}
    assert equipment["cube"]["name"] == "Cube"
    assert equipment["cube"]["use_count"] == 1
    assert equipment["cube-2"]["name"] == "Cube 2.0"
    assert equipment["cube-2"]["use_count"] == 0

    status, _, body = request(rules_app, "/api/equipment/cube")
    assert status == 200
    cube = json.loads(body)
    assert cube["id"] == "cube"
    assert cube["slug"] == "cube"
    assert cube["rules"][0]["id"] == "equipment:cube"
    assert [unit["slug"] for unit in cube["variants"][0]["units"]] == ["ranger-prototype"]

    status, _, body = request(rules_app, "/api/units", query="equipment_id=cube")
    assert status == 200
    filtered = json.loads(body)
    assert filtered["total"] == 1
    assert [item["slug"] for item in filtered["items"]] == ["ranger-prototype"]

    status, _, body = request(rules_app, "/api/units/ranger-prototype")
    assert status == 200
    unit = json.loads(body)
    references = [
        characteristic["equipment_reference"]
        for army in unit["armies"]
        for profile in army["profiles"]
        for characteristic in profile["characteristics"]
        if characteristic["name"] == "Cube"
    ]
    assert references
    assert references[0] == {"id": "cube", "slug": "cube", "name": "Cube"}


@pytest.mark.parametrize("catalog", ["skills", "equipment", "weapons"])
def test_reference_catalog_pages_and_apis_are_served(app: Callable, catalog: str) -> None:
    status, headers, body = request(app, f"/{catalog}")
    assert status == 200
    assert headers["content-type"].startswith("text/html")
    assert b"catalog-list.js" in body
    assert f'href="/{catalog}" aria-current="page"'.encode() in body
    assert b'class="table-column--metric" scope="col">Uses</th>' in body
    if catalog == "skills":
        assert b'class="table-column--descriptor" scope="col">Type(s)</th>' in body
    else:
        assert b'>Type(s)</th>' not in body
    assert b"Reference</th>" not in body

    status, headers, body = request(app, f"/api/{catalog}")
    assert status == 200
    assert headers["content-type"].startswith("application/json")
    expected = {
        "skills": {
            "id": 11,
            "name": "Stealth",
            "wiki": None,
            "source_ids": [11],
            "use_count": 1,
            "slug": "stealth",
            "categories": [
                {"id": "unclassified", "name": "Unclassified", "source": None, "page": None}
            ],
            "category": "Special Skills",
        },
        "equipment": {
            "id": 21,
            "name": "Medikit",
            "wiki": "https://infinitythewiki.com/Medikit",
            "source_ids": [21],
            "use_count": 1,
            "slug": "medikit",
        },
        "weapons": {
            "id": 31,
            "name": "Combi Rifle",
            "slug": "combi-rifle",
            "type": None,
            "category": "Rifles",
            "ammunition": None,
            "properties": None,
            "source_ids": [31],
            "use_count": 1,
        },
    }
    assert json.loads(body)["items"] == [expected[catalog]]


def test_global_search_lightweight_projections_match_full_catalogs(monkeypatch) -> None:
    directory = Path("data/generated")
    application = create_app(
        directory / "army.db", directory / "rules_n5.db",
        season_databases={
            "its-17": directory / "its_17.db",
            "its-18": directory / "its_18.db",
        },
    )
    api = application.api
    search = api.search_catalog
    full_skills = api.skill_catalog.list_skills()
    full_equipment = api.equipment_catalog.list_equipment()
    full_weapons = api.database.list_catalog_items("weapons")
    full_glossary = [
        item for item in api.glossary_catalog.entries() if item["embedded"]
    ]

    def search_fields(items):
        return [
            {key: item[key] for key in (
                "id", "slug", "name", "aliases", "alternate_names", "scenario",
            ) if key in item}
            for item in items
        ]

    assert search_fields(api.skill_catalog.list_skills(filter_only=True)) == search_fields(
        full_skills
    )
    assert search_fields(api.equipment_catalog.list_equipment(filter_only=True)) == search_fields(
        full_equipment
    )
    assert search_fields(api.database.list_catalog_filter_items("weapons")) == search_fields(
        full_weapons
    )

    from infinity_db.glossary_catalog import GlossaryCatalog

    fresh_glossary = GlossaryCatalog(api.database, api.rules_database)

    def unexpected(*args, **kwargs):
        pytest.fail("Search must not construct a full catalog or Glossary")

    monkeypatch.setattr(fresh_glossary, "entries", unexpected)
    assert fresh_glossary.embedded_entries() == full_glossary
    # Compare complete ranked search results with the original full projections.
    queries = (
        "mimetism", "activate console", "hack consoles", "combi", "cube",
        "firewall", "dragoes", "casevac", "close combat", "spiral", "a",
        "nonexistent search term",
    )
    with monkeypatch.context() as old:
        old.setattr(api.skill_catalog, "list_skills", lambda **kwargs: full_skills)
        old.setattr(api.equipment_catalog, "list_equipment", lambda **kwargs: full_equipment)
        old.setattr(
            api.database, "list_catalog_filter_items", lambda catalog: full_weapons,
        )
        old.setattr(api.glossary_catalog, "embedded_entries", lambda: full_glossary)
        expected = {query: search.search(query) for query in queries}

    monkeypatch.setattr(search, "glossary_catalog", fresh_glossary)
    monkeypatch.setattr(api.database, "list_catalog_items", unexpected)
    for query in queries:
        assert search.search(query) == expected[query]


def test_global_search_routes_to_domain_specific_surfaces(app: Callable) -> None:
    status, headers, body = request(app, "/search?q=alpha")
    assert status == 200
    assert headers["content-type"].startswith("text/html")
    assert b"All references" in body
    assert b'action="/search" role="search"' in body
    assert b"search.js" in body

    status, _, script = request(app, "/static/search.js")
    assert status == 200
    assert b'from "./share-state.js"' in script
    assert b'readShareState("search").params.get("q")' in script
    assert b'item.share_state.schema' in script

    status, _, body = request(app, "/api/search", query="q=alpha")
    assert status == 200
    items = json.loads(body)["items"]
    assert {item["domain"] for item in items} >= {"Army", "Unit"}
    assert {item["href"] for item in items} >= {"/units", "/units/ranger-prototype"}
    army = next(item for item in items if item["domain"] == "Army")
    assert army["share_state"] == {
        "schema": "units",
        "values": {"army_id": "alpha-company"},
    }

    status, _, body = request(app, "/api/search", query="q=spiral")
    assert status == 200
    assert {
        "domain": "Army",
        "name": "Spiral Corps",
        "href": "/armies#army-spiral-corps",
    } in json.loads(body)["items"]

    status, _, body = request(app, "/api/search", query="q=combi")
    assert status == 200
    assert {
        "domain": "Weapon",
        "name": "Combi Rifle",
        "href": "/weapons/combi-rifle",
    } in json.loads(body)["items"]

    status, _, body = request(app, "/api/search", query="q=&unexpected=value")
    assert status == 400
    assert json.loads(body)["error"] == "Unknown query parameter: unexpected"

    status, _, body = request(app, "/api/search", query="q=alpha&q=beta")
    assert status == 400
    assert json.loads(body)["error"] == "Provide q exactly once"


def test_global_search_limit_preserves_ranked_results(app: Callable) -> None:
    status, _, body = request(app, "/api/search", query="q=a")
    assert status == 200
    items = json.loads(body)["items"]
    assert len(items) > 1
    status, _, body = request(app, "/api/search", query="q=a&limit=1")
    assert status == 200
    assert json.loads(body) == {"items": items[:1]}
    for limit in ("", "0", "51", "-1", "1.5", "x", "1&limit=2", "999999999"):
        status, _, body = request(app, "/api/search", query=f"q=a&limit={limit}")
        assert status == 400
        assert "limit" in json.loads(body)["error"]


def test_game_modes_recommended_setup_is_public_and_searchable(
    app: Callable, tmp_path: Path,
) -> None:
    root = Path(__file__).parents[1]
    rules_app = create_app_from_database_set(root / "data/generated")
    for query in ("Game Modes", "Game"):
        status, _, body = request(
            rules_app, "/api/search", query=urlencode({"q": query}),
        )
        assert status == 200
        assert {"domain": "General rule", "name": "Game Modes",
                "href": "/rules/game-modes"} in json.loads(body)["items"]
    status, _, body = request(rules_app, "/api/rules/game-modes")
    assert status == 200
    record = json.loads(body)["rules"][0]
    assert record["id"] == "rule:game-modes"
    assert record["facts"]["category"] == "basic-rule"
    table = record["facts"]["gameSetupTable"]
    assert table["scope"] == "recommended-general-setup-with-independent-retreat-thresholds"
    assert len(table["rows"]) == 6
    assert [
        (r["armyPoints"], r["baseSwc"], r["retreatThresholdVictoryPoints"])
        for r in table["rows"]
    ] == [(150, 3, 38), (200, 4, 50), (250, 5, 63),
          (300, 6, 75), (350, 7, 88), (400, 8, 100)]
    assert [c["page"] for c in record["citations"]] == [6, 146, 147]
    assert "scenario" in " ".join(record["facts"]["restrictions"])
    assert "minutes" in record["summary"]
    assert any(t.get("target") == "rule:army-retreat" and t.get("public_reference")
               for t in record["summary_tokens"])
    status, _, body = request(rules_app, "/rules/game-modes")
    assert status == 200
    assert b'id="item-content"' in body


def test_army_retreat_and_standard_game_are_source_scoped_and_routable(
    app: Callable, tmp_path: Path,
) -> None:
    root = Path(__file__).parents[1]
    rules_app = create_app_from_database_set(root / "data/generated")
    for query, name, href in (
        ("Army Retreat", "Army Retreat!", "/rules/army-retreat"),
        ("Retreat", "Army Retreat!", "/rules/army-retreat"),
        ("Standard Game", "Standard Game", "/rules/standard-game"),
    ):
        status, _, body = request(
            rules_app, "/api/search", query=urlencode({"q": query}),
        )
        assert status == 200
        assert {"domain": "General rule", "name": name, "href": href} in (
            json.loads(body)["items"]
        )
    for slug, expected_citations in (
        ("army-retreat", {"n5-core-v5.3-pdf", "n5-core-v5.3-es-pdf",
                          "wiki-retreat-situation-oldid-3942"}),
        ("standard-game", {"n5-core-v5.3-pdf", "n5-core-v5.3-es-pdf"}),
    ):
        status, _, body = request(rules_app, f"/api/rules/{slug}")
        assert status == 200
        record = json.loads(body)["rules"][0]
        assert record["id"] == f"rule:{slug}"
        assert record["facts"]["category"] == "basic-rule"
        assert {c["source_id"] for c in record["citations"]} == expected_citations
        assert any(
            token.get("target") == ("state:retreat" if slug == "army-retreat"
                                     else "rule:army-retreat")
            and token.get("public_reference")
            for token in record["summary_tokens"]
        )
        status, _, body = request(rules_app, f"/rules/{slug}")
        assert status == 200
        assert b'id="item-content"' in body

    status, _, body = request(rules_app, "/api/rules/army-retreat")
    retreat = json.loads(body)["rules"][0]
    assert "25%" in retreat["summary"]
    assert "not yet placed" in retreat["summary"]
    assert "equal to or below" in " ".join(retreat["facts"]["requirements"])
    assert "scenario" in " ".join(retreat["facts"]["restrictions"])
    status, _, body = request(rules_app, "/api/rules/standard-game")
    standard = json.loads(body)["rules"][0]
    assert "three-Game-Round" in standard["summary"]
    assert "Victory Points" in standard["summary"]
    assert "scenario" in " ".join(standard["facts"]["restrictions"])

    for path in ("/api/states/retreat", "/api/rules/loss-of-lieutenant"):
        status, _, body = request(rules_app, path)
        assert status == 200, path
        item = json.loads(body)["rules"][0]
        assert "rule:army-retreat" in json.dumps(item), path


def test_combat_group_source_limit_and_links_are_searchable(
    app: Callable, tmp_path: Path,
) -> None:
    root = Path(__file__).parents[1]
    rules_app = create_app_from_database_set(root / "data/generated")
    expected = {
        "domain": "General rule", "name": "Combat Group",
        "href": "/rules/combat-group",
    }
    for query in ("Combat Group", "Combat"):
        status, _, body = request(
            rules_app, "/api/search", query=urlencode({"q": query}),
        )
        assert status == 200
        assert expected in json.loads(body)["items"]
    status, _, body = request(rules_app, "/api/rules/combat-group")
    assert status == 200
    detail = json.loads(body)
    record = detail["rules"][0]
    assert record["id"] == "rule:combat-group"
    assert record["facts"]["category"] == "basic-rule"
    assert "10 Troopers" in record["summary"]
    assert "15-Trooper" in record["summary"]
    assert {c["source_id"] for c in record["citations"]} == {
        "n5-core-v5.3-pdf", "n5-core-v5.3-es-pdf",
        "wiki-army-list-oldid-3847",
    }
    assert any(c["page"] == 10 for c in record["citations"])
    for target in ("skill:peripheral", "rule:regular-order", "rule:irregular-order"):
        assert any(
            token.get("target") == target and token.get("public_reference")
            for clause in record["fact_tokens"]["effects"] for token in clause
        ), target
    for path, target in (
        ("/api/rules/regular-order", "rule:combat-group"),
        ("/api/rules/irregular-order", "rule:combat-group"),
        ("/api/skills/peripheral", "rule:combat-group"),
        ("/api/skills/strategos", "rule:combat-group"),
    ):
        status, _, body = request(rules_app, path)
        assert status == 200, path
        payload = json.loads(body)
        assert any(
            token.get("target") == target and token.get("public_reference")
            for item in payload["rules"]
            for clause in item.get("fact_tokens", {}).get("effects", [])
            for token in clause
        ) or any(
            token.get("target") == target and token.get("public_reference")
            for item in payload["rules"]
            for token in item.get("summary_tokens", [])
        ), path
    status, _, body = request(rules_app, "/rules/combat-group")
    assert status == 200
    assert b'id="item-content"' in body


def test_initiative_roll_is_linked_and_searchable_in_normal_mode(
    app: Callable, tmp_path: Path,
) -> None:
    root = Path(__file__).parents[1]
    rules_app = create_app_from_database_set(root / "data/generated")

    expected = {
        "domain": "General rule", "name": "Initiative Roll",
        "href": "/rules/initiative-roll",
    }
    for query in ("Initiative Roll", "Initiative"):
        status, _, body = request(
            rules_app, "/api/search", query=urlencode({"q": query}),
        )
        assert status == 200
        assert expected in json.loads(body)["items"]
    status, _, body = request(rules_app, "/api/rules/initiative-roll")
    assert status == 200
    rule = json.loads(body)["rules"][0]
    assert rule["id"] == "rule:initiative-roll"
    assert rule["facts"]["category"] == "basic-rule"
    assert len(rule["facts"]["effects"]) == 4
    assert {citation["section"] for citation in rule["citations"]} == {
        "Initiative Roll", "Keeping Initiative", "Keeping Deployment",
    }
    assert all(citation["page"] == 15 for citation in rule["citations"])
    for target in ("skill:lieutenant", "attribute:wip", "rule:deployment-phase"):
        assert any(
            token.get("target") == target and token.get("public_reference")
            for token in rule["summary_tokens"]
        ), target
    for slug, target in (
        ("deployment-phase", "rule:initiative-roll"),
        ("initiative-roll", "rule:deployment-phase"),
    ):
        status, _, body = request(rules_app, f"/api/rules/{slug}")
        assert status == 200
        record = json.loads(body)["rules"][0]
        assert any(
            token.get("target") == target and token.get("public_reference")
            for token in record["summary_tokens"]
        )
    status, _, body = request(rules_app, "/api/skills/lieutenant")
    assert status == 200
    lieutenant = json.loads(body)
    assert any(
        token.get("target") == "rule:initiative-roll" and token.get("public_reference")
        for token in lieutenant["rules"][0]["summary_tokens"]
    )
    status, _, body = request(rules_app, "/rules/initiative-roll")
    assert status == 200
    assert b'id="item-content"' in body


def test_specialist_troops_general_rule_is_searchable_with_scenario_context(
    app: Callable, tmp_path: Path,
) -> None:
    root = Path(__file__).parents[1]
    rules_app = create_app_from_database_set(root / "data/generated")
    expected = {
        "domain": "General rule", "name": "Specialist Troops",
        "href": "/rules/specialist-troops-standard",
    }
    for query in ("Specialist Troops", "specialist troop", "specialist"):
        status, _, body = request(
            rules_app, "/api/search", query=urlencode({"q": query}),
        )
        assert status == 200
        assert json.loads(body)["items"].count(expected) == 1

    status, _, body = request(rules_app, "/api/glossary")
    assert status == 200
    entries = [
        item for item in json.loads(body)["items"]
        if item["id"] == "rule:specialist-troops:standard"
    ]
    assert len(entries) == 1
    assert entries[0]["href"] == expected["href"]
    assert entries[0]["domain"] == "General rule"

    status, _, body = request(rules_app, "/api/rules/specialist-troops-standard")
    assert status == 200
    details = json.loads(body)
    assert details["id"] == "specialist-troops-standard"
    assert details["rules"][0]["id"] == "rule:specialist-troops:standard"
    assert details["rules"][0]["facts"]["category"] == "basic-rule"
    assert len(details["rules"][0]["facts"]["specialists"]["anyOfSkills"]) == 7
    assert "each scenario determines" in details["description"]
    assert {cite["page"] for cite in details["rules"][0]["citations"]} == {
        107, 152, 154, 155, 54, 57, 90,
    }
    links = {row["href"] for row in details["used_by"]}
    assert len(links) == 46
    assert {"/scenarios/domination", "/scenarios/firefight", "/scenarios/supplies"} <= links
    assert sum("collection=its-16" in href for href in links) == 15
    assert sum("collection=its-17" in href for href in links) == 12
    assert sum("collection=its-18" in href for href in links) == 16


def test_glossary_frozen_pair_reuses_resolved_payload(monkeypatch: pytest.MonkeyPatch) -> None:
    """A repeat Glossary request must not recompute every source-linked description."""
    root = Path(__file__).parents[1]
    rules_app = create_app(
        root / "data/generated/army.db",
        rules_database_path=root / "data/generated/rules_n5.db",
    )
    status, _, original = request(rules_app, "/api/glossary")
    assert status == 200
    entries = json.loads(original)["items"]
    assert len(entries) > 100
    assert any(
        token.get("target") == "skill:peripheral"
        for entry in entries if entry["id"] == "term:peripheral"
        for token in entry["description_tokens"]
    )

    def no_second_build() -> None:
        raise AssertionError("Glossary entries were rebuilt on a repeat request")

    monkeypatch.setattr(rules_app.api.glossary_catalog, "entries", no_second_build)
    status, _, repeated = request(rules_app, "/api/glossary")
    assert status == 200
    assert repeated == original


def test_glossary_projects_canonical_rules_and_embedded_attributes(
    app: Callable, tmp_path: Path,
) -> None:
    root = Path(__file__).parents[1]
    rules_app = create_app_from_database_set(root / "data/generated")
    rules_path = root / "data/generated/rules_n5.db"

    status, headers, body = request(rules_app, "/glossary")
    assert status == 200
    assert headers["content-type"].startswith("text/html")
    assert b"Look up Infinity terms and abbreviations" in body
    assert b"glossary.js" in body
    assert b'href="/glossary" aria-current="page"' in body

    status, _, glossary_script = request(rules_app, "/static/glossary.js")
    assert status == 200
    assert b'from "./share-state.js"' in glossary_script
    assert b'readShareState("glossary").params.get("q")' in glossary_script
    assert (
        b'writeShareState("glossary", query ? { q: query } : {}, { replace: true })'
        in glossary_script
    )
    assert b"setTimeout(applySearch, 150)" in glossary_script
    assert b"if (items) render();" in glossary_script

    status, _, body = request(rules_app, "/api/glossary")
    assert status == 200
    items = json.loads(body)["items"]
    rules = RulesDatabase(rules_path)
    definition_citations = {
        record["id"]: record["citations"]
        for kind in ("attribute", "term", "rule")
        for record in rules.composed_records_by_kind(kind)
    }
    assert all(definition_citations[identifier] for identifier in (
        "attribute:mov", "rule:profile-help:troop-type", "term:fto", "term:marker",
    ))
    trooper = next(item for item in items if item["id"] == "term:trooper")
    assert trooper["domain"] == "Game term"
    assert trooper["href"] == "/glossary#term-trooper"
    assert trooper["embedded"] is True
    assert trooper["description"] == (
        "Troopers are game elements represented by Unit Profiles and belonging to "
        "a player's Army List. They have Attributes, contribute Orders to the Order "
        "Pool, can spend Orders to activate themselves, and can declare and receive "
        "Attacks."
    )
    peripheral = next(item for item in items if item["id"] == "term:peripheral")
    assert peripheral["domain"] == "Game term"
    assert peripheral["href"] == "/glossary#term-peripheral"
    assert peripheral["embedded"] is True
    assert peripheral["description"] == (
        "A [[skill:peripheral|Peripheral]] is a special Trooper category. It cannot "
        "contribute or spend "
        "Orders on its own and does not take a place in the Army List. Normally, it "
        "activates when its Controller spends an Order and copies the Controller's "
        "actions; its type-specific rules may differ.\n\n"
        "Its own Troop Profile lists its Cost, which is also added to the Controller's "
        "Cost. The Special Skill explains the Controller relationship and each type."
    )
    assert any(
        token.get("type") == "reference"
        and token.get("label") == "Peripheral"
        and token.get("target") == "skill:peripheral"
        and token.get("public_reference") == {
            "catalog": "skills",
            "id": "peripheral",
        }
        for token in peripheral["description_tokens"]
    )
    reviewed = {
        record["id"]: record
        for _, document in load_curated_directory(root / "data/curated/rules")
        for record in document["records"]
        if record["id"] in {
            "term:deployable-equipment", "term:deployable-weapon",
            "term:target", "term:hostile", "term:neutral",
        }
    }
    assert len(reviewed) == 5
    for identity, source in reviewed.items():
        item = next(row for row in items if row["id"] == identity)
        assert item["domain"] == "Game term"
        assert item["embedded"] is True
        assert item["href"] == "/glossary#" + identity.replace(":", "-")
        assert item["description"] == source["summary"]
        if identity in {"term:deployable-equipment", "term:deployable-weapon"}:
            assert any(
                token.get("type") == "reference"
                and token.get("label") == "Deployable"
                and token.get("target") == "trait:deployable"
                for token in item["description_tokens"]
            )
        if identity == "term:deployable-weapon":
            assert "may belong" in item["description"]
            assert "must belong" not in item["description"]

    unit_profile = next(item for item in items if item["id"] == "term:unit-profile")
    assert unit_profile["domain"] == "Game term"
    assert unit_profile["href"] == "/glossary#term-unit-profile"
    assert unit_profile["embedded"] is True
    assert unit_profile["description"] == (
        "A Unit Profile represents the Troopers that form a Unit. It gives each "
        "Trooper's numerical Attribute values and lists their Characteristics, "
        "Special Skills, Equipment, and Armor. It also shows the Unit's Trooper "
        "options, which can differ in Skills, Equipment, and Weapons."
    )
    movement = next(item for item in items if item["id"] == "attribute:mov")
    assert movement == {
        "id": "attribute:mov",
        "kind": "attribute",
        "domain": "Attribute",
        "domain_slug": "attributes",
        "name": "Movement (MOV)",
        "description": (
            "Movement (MOV) is the distance a Trooper can move in an Order. It normally "
            "has separate first-move and second-move values; a dash means the Trooper "
            "is stationary."
        ),
        "aliases": [],
        "href": "/glossary#attribute-mov",
        "embedded": True,
        "citations": definition_citations["attribute:mov"],
        "description_tokens": [
            {
                "type": "text",
                "text": (
                    "Movement (MOV) is the distance a Trooper can move in an Order. It "
                    "normally has separate first-move and second-move values; a dash "
                    "means the Trooper is stationary."
                ),
            }
        ],
    }
    troop_type_help = next(
        item for item in items if item["id"] == "rule:profile-help:troop-type"
    )
    assert troop_type_help == {
        "id": "rule:profile-help:troop-type",
        "kind": "rule",
        "domain": "Unit Profile",
        "domain_slug": "rules",
        "name": "Troop Type",
        "description": (
            "Troop Type is a rules category such as LI, MI, HI, REM, TAG, WB, SK, "
            "VH, or Peripheral. It is a separate axis from Trooper Classification "
            "and can be referenced by rules restrictions."
        ),
        "aliases": ["Type"],
        "href": "/glossary#rule-profile-help-troop-type",
        "embedded": True,
        "citations": definition_citations["rule:profile-help:troop-type"],
        "description_tokens": [
            {
                "type": "text",
                "text": (
                    "Troop Type is a rules category such as LI, MI, HI, REM, TAG, WB, "
                    "SK, VH, or Peripheral. It is a separate axis from Trooper "
                    "Classification and can be referenced by rules restrictions."
                ),
            }
        ],
    }

    fto_term = next(item for item in items if item["id"] == "term:fto")
    assert fto_term == {
        "id": "term:fto",
        "kind": "term",
        "domain": "Game term",
        "domain_slug": "terms",
        "name": "FTO (Fireteam Option)",
        "description": (
            "FTO (Fireteam Option) is an identifier suffix on Unit Profile options, not a rule "
            "with effects of its own. If a Fireteams Chart requires FTO for a Unit, only options "
            "with FTO in their option name can join that Fireteam; if it requires a specific form "
            "such as FTO-2, only that named option qualifies."
        ),
        "aliases": ["FTO", "Fireteam Option"],
        "href": "/glossary#term-fto",
        "embedded": True,
        "citations": definition_citations["term:fto"],
        "description_tokens": [
            {
                "type": "text",
                "text": (
                    "FTO (Fireteam Option) is an identifier suffix on Unit Profile options, not a "
                    "rule with effects of its own. If a Fireteams Chart requires FTO for a Unit, "
                    "only options with FTO in their option name can join that Fireteam; if it "
                    "requires a specific form such as FTO-2, only that named option qualifies."
                ),
            }
        ],
    }

    marker_term = next(item for item in items if item["id"] == "term:marker")
    assert marker_term == {
        "id": "term:marker",
        "kind": "term",
        "domain": "Game term",
        "domain_slug": "terms",
        "name": "Marker",
        "description": (
            "A Marker is a game element with Attributes represented by a Marker when "
            "a Skill, Weapon, or Equipment rule allows that representation."
        ),
        "aliases": [],
        "href": "/glossary#term-marker",
        "embedded": True,
        "citations": definition_citations["term:marker"],
        "description_tokens": [
            {
                "type": "text",
                "text": (
                    "A Marker is a game element with Attributes represented by a "
                    "Marker when a Skill, Weapon, or Equipment rule allows that "
                    "representation."
                ),
            }
        ],
    }

    loss_of_lieutenant = next(item for item in items if item["id"] == "rule:loss-of-lieutenant")
    assert loss_of_lieutenant["domain"] == "General rule"
    assert loss_of_lieutenant["href"] == "/rules/loss-of-lieutenant"
    assert loss_of_lieutenant["embedded"] is False
    fireteam_rules = [item for item in items if item["domain_slug"] == "fireteams"]
    assert {item["id"] for item in fireteam_rules} == {
        "rule:fireteam-general", "rule:fireteam-level-bonuses",
    }
    assert all(item["href"] == "/fireteams" and not item["embedded"]
               for item in fireteam_rules)
    assert any(item["id"] == "rule:profile-help:unit-profile" for item in items)
    profile_domain_entries = {
        item["id"]: item
        for item in items
        if item["id"] in {
            "rule:profile-help:skills",
            "rule:profile-help:equipment",
            "rule:profile-help:weapons",
        }
    }
    assert {
        identifier: entry["name"]
        for identifier, entry in profile_domain_entries.items()
    } == {
        "rule:profile-help:skills": "Skills",
        "rule:profile-help:equipment": "Equipment",
        "rule:profile-help:weapons": "Weapons",
    }
    assert profile_domain_entries["rule:profile-help:skills"]["aliases"] == ["Skill"]
    assert profile_domain_entries["rule:profile-help:equipment"]["aliases"] == []
    assert profile_domain_entries["rule:profile-help:weapons"]["aliases"] == ["Weapon"]
    assert not any(
        item["id"] == "rule:profile-help:equipment-weapons" for item in items
    )

    camouflage = next(item for item in items if item["id"] == "skill:camouflage")
    assert camouflage["href"] == "/skills/camouflage"
    assert camouflage["embedded"] is False
    assert any(
        token.get("target") == "state:camouflaged"
        and token.get("public_reference") == {
            "catalog": "states",
            "id": "camouflaged",
        }
        for token in camouflage["description_tokens"]
        if token.get("type") == "reference"
    )

    status, _, body = request(rules_app, "/api/search", query="q=type")
    assert status == 200
    assert {
        "domain": "Unit Profile",
        "name": "Troop Type",
        "href": "/glossary#rule-profile-help-troop-type",
    } in json.loads(body)["items"]

    status, _, body = request(rules_app, "/api/search", query="q=movement")
    assert status == 200
    assert {
        "domain": "Attribute",
        "name": "Movement (MOV)",
        "href": "/glossary#attribute-mov",
    } in json.loads(body)["items"]

    status, _, body = request(rules_app, "/api/search", query="q=fto")
    assert status == 200
    assert {
        "domain": "Game term",
        "name": "FTO (Fireteam Option)",
        "href": "/glossary#term-fto",
    } in json.loads(body)["items"]

    status, _, body = request(rules_app, "/api/search", query="q=marker")
    assert status == 200
    marker_results = json.loads(body)["items"]
    assert {
        "domain": "Game term",
        "name": "Marker",
        "href": "/glossary#term-marker",
    } in marker_results
    assert {
        "domain": "Label",
        "name": "Marker",
        "href": "/labels/marker",
    } in marker_results



def test_curated_weapon_families_are_discoverable_in_glossary(
    app: Callable, tmp_path: Path,
) -> None:
    root = Path(__file__).parents[1]
    rules_app = create_app_from_database_set(root / "data/generated")
    status, _, body = request(rules_app, "/api/glossary")
    assert status == 200
    entries = {
        entry["id"]: entry for entry in json.loads(body)["items"]
        if entry["kind"] == "weapon"
    }
    assert entries["weapon:mines"]["href"] == "/weapons/ap-mine#rule-weapon-mines"
    assert entries["weapon:para-mine"]["href"] == "/weapons/para-mine"
    assert entries["weapon:wildparrot"]["href"] == "/weapons/wildparrot"
    assert "weapon:pt-endgame" not in entries
    assert all(entry["domain_slug"] == "weapons" for entry in entries.values())


def test_visibility_zones_are_discoverable_in_glossary_and_global_search(
    app: Callable, tmp_path: Path,
) -> None:
    rules_app = create_app_from_database_set(Path(__file__).parents[1] / "data/generated")
    rules_path = Path(__file__).parents[1] / "data/generated/rules_n5.db"

    expected = {
        "Visibility Zone": "term-visibility-zone",
        "Low Visibility Zone": "term-low-visibility-zone",
        "Poor Visibility Zone": "term-poor-visibility-zone",
        "Zero Visibility Zone": "term-zero-visibility-zone",
        "White Noise Zone": "term-white-noise-zone",
    }
    status, _, body = request(rules_app, "/api/glossary")
    assert status == 200
    terms = {
        item["name"]: item
        for item in json.loads(body)["items"]
        if item["kind"] == "term" and item["name"] in expected
    }
    assert set(terms) == set(expected)
    for name, anchor in expected.items():
        entry = terms[name]
        assert entry["domain"] == "Game term"
        assert entry["href"] == f"/glossary#{anchor}"
        assert entry["description"]

    searches = {
        "visibility zone": {
            "Visibility Zone",
            "Low Visibility Zone",
            "Poor Visibility Zone",
            "Zero Visibility Zone",
        },
        "visibility conditions": {"Visibility Zone"},
        "low visibility": {"Low Visibility Zone"},
        "poor visibility": {"Poor Visibility Zone"},
        "zero visibility": {"Zero Visibility Zone"},
        "white noise": {"White Noise Zone"},
    }
    for query, names in searches.items():
        status, _, body = request(rules_app, "/api/search", query=urlencode({"q": query}))
        assert status == 200
        results = json.loads(body)["items"]
        for name in names:
            assert {
                "domain": "Game term",
                "name": name,
                "href": f"/glossary#{expected[name]}",
            } in results

    records = {
        record["id"]: record
        for record in RulesDatabase(rules_path).composed_records_by_kind("term")
    }
    for anchor in expected.values():
        record = records[anchor.replace("term-", "term:", 1)]
        assert record["facts"]["scope"] == "visibility-condition"
        assert record["citations"][0]["page"] == 144

    base = records["term:visibility-zone"]["summary"]
    for fragment in (
        "from, into, or through the area",
        "[[skill:dodge|Dodge]] is excluded",
        "[[term:low-visibility-zone|Low Visibility]] applies -3",
        "[[term:poor-visibility-zone|Poor Visibility]] applies -6",
        "[[term:zero-visibility-zone|Zero Visibility]] blocks Line of Fire",
        "[[skill:bs-attack|BS Attack]] exception",
        "[[term:white-noise-zone|White Noise]] restricts sight",
        "**stack with applicable other MODs**",
        "Range, Partial Cover, Special Skills, and Equipment",
        "**never stack with other [[term:visibility-zone|Visibility Zone]] MODs**",
        "most restrictive [[term:visibility-zone|Visibility Zone]] MOD",
    ):
        assert fragment in base, fragment

def test_visibility_zone_five_term_explanations_match_pinned_n5_3_source(
    pinned_n53_core_pdf: Path,
) -> None:
    import hashlib

    pdf = pytest.importorskip("pymupdf")
    root = Path(__file__).resolve().parents[1]
    source = pinned_n53_core_pdf
    review = json.loads(
        (root / "config/validation/weaponry-family-clauses.json").read_text(
            encoding="utf-8"
        )
    )
    assert hashlib.sha256(source.read_bytes()).hexdigest() == review["corePdfSha256"]
    with pdf.open(source) as document:
        page = " ".join(document[143].get_text().split()).casefold()
    for excerpt in (
        "Low Visibility Zones apply a MOD of -3",
        "Poor Visibility Zones apply a MOD of -6",
        "LoF cannot be drawn into, through, or out of a Zero Visibility Zone",
        "A White Noise Zone acts as a Zero Visibility Zone",
        "This MOD for Visibility stacks with other MODs",
        "Partial Cover, Range... but never with other Zone of Visibility MODs",
        "Visibility Zone MODs never stack with other Visibility Zone MODs",
        "always the most restrictive one",
    ):
        assert excerpt.casefold() in page, excerpt


def test_mobile_glossary_hash_targets_clear_sticky_navigation(app: Callable) -> None:
    status, _, styles = request(app, "/static/styles.css")
    assert status == 200
    assert b"@media (max-width: 920px)" in styles
    assert b"The compact sticky navigation must not obscure glossary hash targets." in styles
    assert b".glossary-entry {" in styles
    assert b"scroll-margin-top: 6rem;" in styles


def test_visibility_zone_inline_links_have_glossary_previews(
    app: Callable, tmp_path: Path,
) -> None:
    rules_app = create_app_from_database_set(Path(__file__).parents[1] / "data/generated")
    rules_path = Path(__file__).parents[1] / "data/generated/rules_n5.db"

    expected = {
        "/api/skills/sixth-sense": {
            "term:zero-visibility-zone", "term:poor-visibility-zone",
        },
        "/api/ammunition/smoke": {"term:zero-visibility-zone"},
    }

    def references(value: object) -> list[dict[str, Any]]:
        if isinstance(value, dict):
            result = [value] if value.get("type") == "reference" else []
            for key, item in value.items():
                if key != "preview_tokens":
                    result.extend(references(item))
            return result
        if isinstance(value, list):
            return [ref for item in value for ref in references(item)]
        return []

    for route, required_ids in expected.items():
        status, _, body = request(rules_app, route)
        assert status == 200, route
        payload = json.loads(body)
        tokens = [
            token for token in references(payload)
            if token.get("target", "").startswith("term:")
        ]
        assert required_ids <= {token["target"] for token in tokens}
        for token in tokens:
            assert token["public_reference"] == {
                "href": f"/glossary#{token['target'].replace(':', '-')}",
            }
            assert token["preview_tokens"]
            assert any(item.get("type") == "text" for item in token["preview_tokens"])

    # The lightweight Army fixture does not contain every Equipment or Program
    # catalog item; verify their prose through the same shared token resolver.
    from infinity_db.maintained_text_references import maintained_text_tokens

    rules = RulesDatabase(rules_path)
    for record_id, expected_term in (
        ("equipment:multispectral-visor", "term:visibility-zone"),
        ("hacking-program:white-noise", "term:white-noise-zone"),
    ):
        record = rules.composed_record(record_id)
        assert record is not None
        tokens = maintained_text_tokens(app.database, rules, record["summary"])
        assert tokens is not None
        term_tokens = [
            token for token in tokens
            if token["type"] == "reference" and token["target"] == expected_term
        ]
        assert len(term_tokens) == 1
        assert term_tokens[0]["public_reference"] == {
            "href": f"/glossary#{expected_term.replace(':', '-')}",
        }
        assert term_tokens[0]["preview_tokens"]


def test_catalog_api_exposes_all_accepted_numeric_source_ids(app: Callable) -> None:
    with sqlite3.connect(app.database.path) as connection:
        connection.execute(
            "INSERT INTO application_catalog_sources "
            "(catalog, application_item_id, source_item_id, source_name, has_metadata) "
            "VALUES (?, ?, ?, ?, ?)",
            ("equipment", 21, 244, "Medikit: Legacy Variant", 0),
        )
        connection.commit()

    status, _, body = request(app, "/api/equipment")

    assert status == 200
    item = json.loads(body)["items"][0]
    assert item["id"] == 21
    assert item["slug"] == "medikit"
    assert item["source_ids"] == [21, 244]


@pytest.mark.parametrize(
    ("catalog", "identifier"),
    [("skills", "11"), ("equipment", "21")],
)
def test_catalog_detail_advertises_only_matched_variant_usage_publication(
    app: Callable, catalog: str, identifier: str,
) -> None:
    path = f"/api/{catalog}/{identifier}"
    status, _, body = request(app, path)
    assert status == 200
    assert json.loads(body)["variant_usage_published"] is False

    app.api.variant_usage = {"sourceSnapshot": {}, "variants": []}
    status, _, body = request(app, path)
    assert status == 200
    assert json.loads(body)["variant_usage_published"] is True


def test_variant_usage_page_modules_are_packaged_and_capability_gated(
    app: Callable,
) -> None:
    status, _, module = request(app, "/static/variant-usage.js")
    assert status == 200
    assert b'from "./share-state.js"' in module
    assert b'from "./view-components.js"' in module

    for filename in ("skill.js", "catalog-detail.js"):
        status, _, body = request(app, f"/static/{filename}")
        assert status == 200
        assert b'from "./variant-usage.js"' in body
        assert b"loadExactVariantUsage" in body
    assert b"variant_usage_published" in module
    assert b"developerModeEnabled()" in module
    assert b"getVariantUsages(ruleIds, signal)" in module

    status, _, unit = request(app, "/static/unit.js")
    assert status == 200
    assert b"function revealProfileGroupHash()" in unit
    assert b"requestAnimationFrame(revealProfileGroupHash)" in unit


@pytest.mark.parametrize("catalog", ("skills", "equipment"))
def test_variant_usage_browser_does_not_fetch_unpublished_index(
    app: Callable, catalog: str,
    chromium_test_slot: None,
) -> None:
    from tools.browser_wsgi_transport import route_browser_page

    playwright_api = pytest.importorskip("playwright.sync_api")
    app.api.variant_usage = None
    with playwright_api.sync_playwright() as driver:
        try:
            browser = driver.chromium.launch(channel="chrome")
        except Exception as exc:
            if "Executable doesn't exist" in str(exc) or "not found" in str(exc):
                pytest.skip(f"Chrome unavailable: {exc}")
            raise
        try:
            page = browser.new_page()
            route_browser_page(page, app, "http://variant-usage.test")
            requests: list[str] = []
            page.on("request", lambda request: requests.append(request.url)
                    if "/api/variant-usage" in request.url else None)
            slug = "stealth" if catalog == "skills" else "medikit"
            page.goto(f"http://variant-usage.test/{catalog}/{slug}", wait_until="domcontentloaded")
            selector = "#skill-content" if catalog == "skills" else "#item-content"
            page.locator(selector).wait_for(state="visible", timeout=30000)
            page.locator('button[aria-controls="settings-menu"]').click()
            page.locator("#developer-mode-toggle").set_checked(True)
            page.wait_for_load_state("networkidle")
            assert not requests
            assert page.locator(".exact-variant-usage").count() == 0
            page.close()
        finally:
            browser.close()


@pytest.mark.parametrize("width", (1440, 390, 320))
def test_variant_usage_browser_links_exact_contexts_and_unit_profile_groups(
    app: Callable, width: int, chromium_test_slot: None,
) -> None:
    from tools.browser_wsgi_transport import route_browser_page

    code, _, content = request(app, "/api/units/1")
    assert code == 200
    unit = json.loads(content)
    # Use a real profile group so that navigation targets an actual rendered section.
    army = next(
        item for item in unit["armies"]
        if item["id"] in {101, 201} and item["profiles"]
        and not item.get("availability_flags")
    )
    group_id = army["profiles"][0]["group_id"]
    army_id = army["id"]
    anchor = f"profile-group-{army_id}-{group_id}"

    groups = []
    for record_id in ("skill:stealth", "equipment:medikit"):
        base = {
            "catalog": "skills" if record_id.startswith("skill:") else "equipment",
            "unitId": 1,
            "groupId": group_id,
            "parentId": 1,
        }
        direct = {
            **base, "ownerKind": "profile", "occurrenceId": 1,
            "context": {
                "logicalUnitId": 1, "applicationArmyId": army_id,
                "payloadSha256": "a" * 64,
            },
        }
        repeated = {**direct, "occurrenceId": 2}
        loadout = {
            **base, "ownerKind": "option", "occurrenceId": 3,
            "context": {
                "logicalUnitId": 1, "applicationArmyId": army_id,
                "payloadSha256": "b" * 64,
            },
        }
        shared = {
            **base, "ownerKind": "unit_option", "occurrenceId": 4,
            "context": {"logicalUnitId": None, "applicationArmyId": None},
        }
        groups.append({
            "variantKey": record_id,
            "variant": {
                "recordId": record_id, "collectionId": "n5-core-v5.3",
                "effect": {"sourceVariant": {"kind": "level", "value": 1}},
            },
            "uniqueUnits": 1,
            "sourceRelationshipRows": 4,
            "sourceRows": [direct, repeated, loadout, shared],
        })
    app.api.variant_usage = {"sourceSnapshot": {}, "variants": groups}

    playwright_api = pytest.importorskip("playwright.sync_api")
    with playwright_api.sync_playwright() as driver:
        try:
            browser = driver.chromium.launch(channel="chrome")
        except Exception as exc:
            if "Executable doesn't exist" in str(exc) or "not found" in str(exc):
                pytest.skip(f"Chrome unavailable: {exc}")
            raise
        try:
            for catalog, slug in (("skills", "stealth"), ("equipment", "medikit")):
                page = browser.new_page(viewport={"width": width, "height": 900})
                route_browser_page(page, app, "http://variant-usage.test")
                errors: list[str] = []
                page.on("pageerror", lambda error, failures=errors: failures.append(str(error)))
                requests: list[str] = []
                page.on("request", lambda request, seen=requests: seen.append(request.url)
                        if "/api/variant-usage" in request.url else None)
                try:
                    response = page.goto(
                        f"http://variant-usage.test/{catalog}/{slug}",
                        wait_until="domcontentloaded",
                    )
                    assert response is not None and response.status == 200
                    usage = page.locator(".exact-variant-usage")
                    page.locator("#skill-content" if catalog == "skills"
                                 else "#item-content").wait_for(state="visible")
                    page.wait_for_load_state("networkidle")
                    assert usage.count() == 0 and not requests, (catalog, width)
                    page.locator('button[aria-controls="settings-menu"]').click()
                    toggle = page.locator("#developer-mode-toggle")
                    toggle.set_checked(True)
                    page.locator('button[aria-controls="settings-menu"]').click()
                    usage.wait_for(state="visible", timeout=30000)
                    assert len(requests) == 1
                    assert "Only complete, source-reviewed variants" in usage.inner_text()
                    group = usage.locator(".exact-variant-group")
                    assert group.count() == 1
                    group.locator("summary").focus()
                    group.locator("summary").press("Enter")
                    group.locator("tr[data-owner-kind]").first.wait_for(
                        state="visible", timeout=30000,
                    )
                    assert group.locator("tr[data-owner-kind]").count() == 2
                    assert "shared Unit-option source row" in group.inner_text()
                    links = group.locator('a[href^="/units/"]')
                    assert links.count() == 2
                    previous_group = group.element_handle()
                    page.evaluate("() => window.dispatchEvent(new Event('optionalunitschange'))")
                    page.wait_for_function(
                        "(previous) => !previous.isConnected",
                        arg=previous_group, timeout=30000,
                    )
                    assert usage.count() == 1
                    page.locator('button[aria-controls="settings-menu"]').click()
                    toggle.set_checked(False)
                    assert usage.is_hidden(), (catalog, width)
                    toggle.set_checked(True)
                    page.locator('button[aria-controls="settings-menu"]').click()
                    usage.wait_for(state="visible", timeout=30000)
                    group.locator("summary").focus()
                    group.locator("summary").press("Enter")
                    group.locator("tr[data-owner-kind]").first.wait_for(
                        state="visible", timeout=30000,
                    )
                    assert links.count() == 2
                    assert len(requests) == 1
                    assert all(
                        f"#{anchor}" in (links.nth(index).get_attribute("href") or "")
                        for index in range(links.count())
                    )
                    assert page.evaluate(
                        "() => document.documentElement.scrollWidth <= innerWidth + 1"
                    ), width
                    links.first.focus()
                    links.first.press("Enter")
                    page.wait_for_url(re.compile(r".*/units/ranger-prototype\?.*#profile-group-.*"))
                    page.locator(f'#{anchor}').wait_for(state="visible", timeout=30000)
                    assert page.locator(f'#{anchor}').evaluate(
                        "(element) => element.closest('details')?.open"
                    )
                    assert not errors, (catalog, width, errors)
                finally:
                    page.close()
        finally:
            browser.close()


def test_variant_usage_api_filters_exact_groups_by_canonical_rule(app: Callable) -> None:
    requested = {
        "variantKey": '{"recordId":"skill:stealth","sourceVariant":"level-1"}',
        "variant": {"recordId": "skill:stealth", "sourceVariant": "level-1"},
    }
    other = {
        "variantKey": '{"recordId":"skill:stealth","sourceVariant":"level-2"}',
        "variant": {"recordId": "skill:stealth", "sourceVariant": "level-2"},
    }
    unrelated = {
        "variantKey": '{"recordId":"equipment:medikit","sourceVariant":"default"}',
        "variant": {"recordId": "equipment:medikit", "sourceVariant": "default"},
    }
    app.api.variant_usage = {
        "sourceSnapshot": {"armyArchiveSha256": "a" * 64},
        "variants": [other, unrelated, requested],
    }

    status, _, body = request(
        app, "/api/variant-usage", query="record_id=skill%3Astealth",
    )

    assert status == 200
    payload = json.loads(body)
    assert payload["recordId"] == "skill:stealth"
    assert payload["scope"] == "exact-reviewed-source-variants"
    assert payload["items"] == [requested, other]
    status, _, metrics = request(app, "/internal/metrics")
    assert status == 200
    assert b'route="/api/variant-usage",status_class="2xx"} 1' in metrics


@pytest.mark.parametrize(
    ("query", "message"),
    [
        ("", "Provide record_id exactly once"),
        ("record_id=", "Provide record_id exactly once"),
        ("record_id=skill%3Astealth&record_id=skill%3Astealth",
         "Provide record_id only once"),
        ("record_id=state%3Aretreat", "record_id must identify a Skill or Equipment rule"),
        ("record_id=skill%3Astealth&unknown=1", "Unknown query parameter: unknown"),
    ],
)
def test_variant_usage_api_rejects_invalid_filters(
    app: Callable, query: str, message: str,
) -> None:
    status, _, body = request(app, "/api/variant-usage", query=query)

    assert status == 400
    assert message in json.loads(body)["error"]


def test_variant_usage_api_is_unavailable_without_a_matched_publication(
    app: Callable,
) -> None:
    status, _, body = request(
        app, "/api/variant-usage", query="record_id=skill%3Astealth",
    )

    assert status == 503
    assert "not published" in json.loads(body)["error"]


def test_skill_details_page_and_api_are_served(app: Callable) -> None:
    status, headers, body = request(app, "/skills/11")
    assert status == 200
    assert headers["content-type"].startswith("text/html")
    assert b"skill.js" in body
    assert b'href="/skills" aria-current="page"' in body
    status, headers, body = request(app, "/api/skills/11")
    assert status == 200
    assert headers["content-type"].startswith("application/json")
    skill = json.loads(body)
    assert skill == {
        "id": 11,
        "name": "Stealth",
        "wiki": None,
        "slug": "stealth",
        "variant_usage_published": False,
        "comparisons": [],
        "categories": [
            {"id": "unclassified", "name": "Unclassified", "source": None, "page": None}
        ],
        "variants": [
            {
                "skill_id": 11,
                "skill_name": "Stealth",
                "extras": [{"id": 41, "name": "+3"}],
                "units": [
                    {
                        "id": 1,
                        "name": "Alpha Ranger",
                        "isc": "Explorer Prototype",
                        "slug": "ranger-prototype",
                        "public_slug": "ranger-prototype",
                        "main_army_id": None,
                        "main_army_name": None,
                        "main_faction": None,
                        "display_army_id": None,
                        "display_army_name": None,
                        "display_faction": None,
                        "source_ids": [1],
                        "army_ids": [101, 201],
                        "armies": [
                            {
                                "id": 101,
                                "name": "Zulu Company",
                                "public_slug": "zulu-company",
                                "symbol_path": "armies/panoceania/101-panoceania.svg",
                            },
                            {
                                "id": 201,
                                "name": "Alpha Company",
                                "public_slug": "alpha-company",
                                "symbol_path": "armies/yu-jing/201-yu-jing.svg",
                            },
                        ],
                    }
                ],
            }
        ],
    }

    status, headers, slug_page = request(app, "/skills/stealth")
    assert status == 200
    assert headers["content-type"].startswith("text/html")
    assert b"skill.js" in slug_page

    status, headers, slug_body = request(app, "/api/skills/stealth")
    assert status == 200
    assert headers["content-type"].startswith("application/json")
    assert json.loads(slug_body) == skill

    status, _, body = request(app, "/api/skills/not-a-skill")
    assert status == 404
    assert json.loads(body)["error"] == "Skill not found"

    status, _, body = request(app, "/api/units")
    assert status == 200
    unit = next(item for item in json.loads(body)["items"] if item["id"] == 1)
    assert skill["variants"][0]["units"] == [unit]

    status, _, body = request(app, "/api/skills/999")
    assert status == 404
    assert json.loads(body)["error"] == "Skill not found"


def test_unit_api_adds_training_to_order_occurrences_only_when_rules_exist(
    app: Callable, tmp_path: Path
) -> None:
    root = Path(__file__).parents[1]
    rules_path = tmp_path / "rules_n5.db"
    export_rules_database(load_curated_directory(root / "data" / "curated"), rules_path)
    rules_app = _isolated_rules_projection(app.database.path, rules_path)

    status, _, body = request(rules_app, "/api/units/1")
    assert status == 200
    payload = json.loads(body)
    orders = [
        order
        for army in payload["armies"]
        for loadout in army["loadouts"]
        for order in loadout["orders"]
    ]
    assert orders
    assert all(order["training_reference"]["id"] == "training:regular" for order in orders)
    assert all(order["training_reference"]["citations"][0]["page"] == 11 for order in orders)
    assert not any(
        "training_reference" in profile
        for army in payload["armies"]
        for profile in army["profiles"]
    )

    status, _, body = request(app, "/api/units/1")
    assert status == 200
    assert all(
        "training_reference" not in order
        for army in json.loads(body)["armies"]
        for loadout in army["loadouts"]
        for order in loadout["orders"]
    )


def test_unit_profile_help_links_are_rendered_from_rules_data(app: Callable) -> None:
    status, _, unit_js = request(app, "/static/unit.js")
    assert status == 200
    assert b"getUnitProfileHelp" in unit_js
    assert b'"Profile notation"' in unit_js
    assert b'profileHelpLabel("Type", "troop-type")' in unit_js
    assert b'profileHelpLabel("Classification", "classification")' in unit_js
    for label in ("Included", "Attached", "Selectable"):
        assert f'profileHelpLabel("{label} peripherals", "peripheral")'.encode() in unit_js
    assert b'public_reference: { href: `/glossary#${item.id.replaceAll(":", "-")}` }' in unit_js
    assert unit_js.count(b'profileHelpLabel(label, property)') == 3
    assert b'"equipment-weapons"' not in unit_js
    assert b'label === "Skills" ? "/skills" : null' not in unit_js
    assert b"InfinityDB keeps profile domains separate" not in unit_js
    assert b'descriptor.help_key' in unit_js
    assert b'"training-orders"' not in unit_js

    status, _, body = request(app, "/api/units/1")
    assert status == 200
    unit = json.loads(body)
    assert any(
        descriptor.get("help_key") == "training-orders"
        for profile in unit["general_profiles"]
        for descriptor in profile["symbol_descriptors"]
    )

    status, _, styles = request(app, "/static/styles.css")
    assert status == 200
    assert_css_rule(
        styles,
        ".profile-help-grid",
        {"display": "grid", "grid-template-columns": "repeat(2, minmax(0, 1fr))"},
    )
    assert_css_rule(
        styles,
        ".profile-help-link",
        {"text-decoration-style": "dotted"},
    )


def test_unit_page_hides_textual_training_rows(app: Callable) -> None:
    status, _, body = request(app, "/static/unit.js")
    assert status == 200
    assert b"training_reference" not in body
    assert b"Training rules" not in body


def test_trait_apis_compose_army_usage_with_curated_rules(app: Callable, tmp_path: Path) -> None:
    with sqlite3.connect(app.database.path) as connection:
        connection.execute(
            "INSERT INTO metadata_weapons (position, id, type, name, properties) "
            "VALUES (?, ?, ?, ?, ?)",
            (1, 31, "BS", "Combi Rifle", json.dumps(["Continous Damage", "Disposable (2)"])),
        )
        connection.commit()
    _refresh_published_content_checksum(app.database.path)

    root = Path(__file__).parents[1]
    rules_path = tmp_path / "rules_n5.db"
    export_rules_database(load_curated_directory(root / "data" / "curated"), rules_path)
    rules_app = _isolated_rules_projection(app.database.path, rules_path)

    status, _, body = request(rules_app, "/api/traits")
    assert status == 200
    traits = {item["id"]: item for item in json.loads(body)["items"]}
    assert traits["continuous-damage"]["slug"] == "continuous-damage"
    assert traits["continuous-damage"]["name"] == "Continuous Damage"
    assert traits["disposable-x"]["slug"] == "disposable-x"
    assert traits["disposable-x"]["name"] == "Disposable (X)"

    status, _, body = request(rules_app, "/api/weapons/31")
    assert status == 200
    profile = json.loads(body)["profiles"][0]
    assert profile["traits"] == ["Continous Damage", "Disposable (2)"]
    references = profile["trait_references"]
    assert all(reference["preview_tokens"] for reference in references)
    assert [
        {key: value for key, value in reference.items() if key != "preview_tokens"}
        for reference in references
    ] == [
        {
            "label": "Continous Damage",
            "name": "Continuous Damage",
            "slug": "continuous-damage",
            "source_alias": True,
        },
        {
            "label": "Disposable (2)",
            "name": "Disposable (X)",
            "slug": "disposable-x",
        },
    ]

    status, _, body = request(rules_app, "/api/traits/continuous-damage")
    assert status == 200
    payload = json.loads(body)
    assert payload["slug"] == "continuous-damage"
    assert payload["description"].startswith("Each failed Saving Roll required by a hit")
    assert "additional roll does not apply Continuous Damage" in payload["description"]
    assert "\n\nA Critical" in payload["description"]
    assert payload["variants"][0]["item_id"] == 31
    assert payload["variants"][0]["item_slug"] == "combi-rifle"
    assert payload["rules"][0]["citations"][0]["source_version"] == "N5.3 / oldid 4110"

    status, _, body = request(rules_app, "/api/traits/bs-weapon-wip")
    assert status == 200
    wip_payload = json.loads(body)
    assert "BS Attack (Shock)" in wip_payload["description"]
    assert "BS Attack (Guided)" in wip_payload["description"]
    assert (
        "not [[ammunition:shock|Shock Ammunition]] in general"
        in wip_payload["description"]
    )


def test_skill_api_adds_curated_rules_from_separate_database(app: Callable, tmp_path: Path) -> None:
    root = Path(__file__).parents[1]
    documents = load_curated_directory(root / "data" / "curated")
    current = next(
        document
        for _, document in documents
        if document["collection"]["id"] == "n5-core-v5.3"
    )
    hacking_programs = next(
        item
        for item in documents
        if item[1]["collection"]["id"] == "n5-hacking-programs-v5.3"
    )
    document = copy.deepcopy(current)
    source_skill = next(record for record in document["records"] if record["kind"] == "skill")
    skill_record = copy.deepcopy(source_skill)
    skill_record["id"] = "skill:test-stealth-fixture"
    skill_record["name"] = "Test Stealth Fixture"
    skill_record["armyLinks"] = [{"entity": "skill", "id": 11}]
    skill_record["relations"] = []
    document["records"].append(skill_record)
    declaration = next(
        record
        for record in document["records"]
        if record["id"] == "declaration-category:automatic:p87"
    )
    declaration["armyLinks"].append({"entity": "skill", "id": 11})
    rules_path = tmp_path / "rules_n5.db"
    export_rules_database(
        [(root / "curated.json", document), hacking_programs], rules_path
    )
    rules_app = _isolated_rules_projection(app.database.path, rules_path)

    status, _, body = request(rules_app, "/api/skills/11")

    assert status == 200
    payload = json.loads(body)
    assert payload["categories"] == [
        {
            "id": "automatic",
            "name": "Automatic",
            "source": "N5 Core Rules v5.3",
            "page": 87,
        }
    ]
    assert payload["rules"][0]["id"] == "skill:test-stealth-fixture"
    assert payload["rules"][0]["collection"]["id"] == "n5-core-v5.3"
    assert payload["rules"][0]["scope"] == {"game": "N5", "seasons": ["current"]}
    assert payload["rules"][0]["labels"][0]["name"] == "Optional"
    assert payload["rules"][0]["labels"][0]["description_tokens"]
    assert payload["rules"][0]["labels"][0]["description_tokens"][0]["type"] == "text"
    assert payload["rules"][0]["citations"][0]["page"] == 87

    status, _, body = request(rules_app, "/api/skills")
    assert status == 200
    stealth = next(item for item in json.loads(body)["items"] if item["id"] == 11)
    assert stealth["categories"] == [
        {
            "id": "automatic",
            "name": "Automatic",
            "source": "N5 Core Rules v5.3",
            "page": 87,
        }
    ]

    status, _, body = request(rules_app, "/api/skills/alert")
    assert status == 200
    alert = json.loads(body)
    assert alert["id"] == "alert"
    assert alert["category"] == "Common Skills"
    assert alert["categories"] == [
        {
            "id": "automatic",
            "name": "Automatic",
            "source": "N5 Core Rules v5.3",
            "page": 77,
        }
    ]
    assert alert["variants"] == []
    assert [rule["id"] for rule in alert["rules"]] == ["skill:alert"]

    status, _, body = request(rules_app, "/api/skills/reload")
    assert status == 200
    reload = json.loads(body)
    assert [category["name"] for category in reload["categories"]] == [
        "Short Skill",
        "ARO",
    ]
    assert [skill_type["category_name"] for skill_type in reload["rules"][0]["skill_types"]] == [
        "Short Skill",
        "ARO",
    ]


def test_equipment_api_adds_curated_declaration_category(app: Callable, tmp_path: Path) -> None:
    root = Path(__file__).parents[1]
    rules_path = tmp_path / "rules_n5.db"
    export_rules_database(load_curated_directory(root / "data" / "curated"), rules_path)
    rules_app = _isolated_rules_projection(app.database.path, rules_path)

    status, _, body = request(rules_app, "/api/equipment/medikit")

    assert status == 200
    payload = json.loads(body)
    assert payload["categories"] == [
        {"name": "Short Skill", "source": "N5 Core Rules v5.3", "page": 124}
    ]
    assert payload["rules"][0]["declaration_categories"] == payload["categories"]

    status, _, body = request(rules_app, "/static/catalog-detail.js")
    assert status == 200
    assert b"const categories = (item.categories || [])" in body
    assert "if (categories) meta.append(` · ${categories}`);".encode() in body

    status, _, body = request(rules_app, "/static/rules-reference.js")
    assert status == 200
    assert b"rule.declaration_categories || []" in body
    assert b'className = "surface-titlebar surface-titlebar--ruled rules-card-titlebar"' in body


def test_infinity_wiki_link_labels_omit_query_strings(app: Callable) -> None:
    for asset in ("catalog-detail.js", "skill.js"):
        status, _, body = request(app, f"/static/{asset}")
        assert status == 200
        assert b'new URL(url).hostname.toLowerCase() === "infinitythewiki.com"' in body
        assert b'url.split("?", 1)[0]' in body


def test_visible_unit_ids_api_matches_default_unit_listing(app: Callable) -> None:
    status, _, body = request(app, "/api/visible-unit-ids")
    assert status == 200
    visible_ids = json.loads(body)["ids"]

    status, _, body = request(app, "/api/units?limit=200")
    assert status == 200
    assert visible_ids == [item["id"] for item in json.loads(body)["items"]]

    status, _, body = request(app, "/api/visible-unit-ids?cache_bust=development")
    assert status == 200
    assert json.loads(body)["ids"] == visible_ids


@pytest.mark.parametrize(
    ("catalog", "item_id", "slug", "name"),
    [
        ("equipment", 21, "medikit", "Medikit"),
        ("weapons", 31, "combi-rifle", "Combi Rifle"),
    ],
)
def test_equipment_and_weapon_details_are_served(
    app: Callable,
    catalog: str,
    item_id: int,
    slug: str | None,
    name: str,
) -> None:
    status, headers, body = request(app, f"/{catalog}/{item_id}")
    assert status == 200
    assert headers["content-type"].startswith("text/html")
    assert b"catalog-detail.js" in body

    status, headers, body = request(app, f"/api/{catalog}/{item_id}")
    assert status == 200
    assert headers["content-type"].startswith("application/json")
    payload = json.loads(body)
    assert payload["name"] == name
    if catalog == "equipment":
        assert payload["wiki"] == "https://infinitythewiki.com/Medikit"
        assert payload["variant_usage_published"] is False
    else:
        assert "variant_usage_published" not in payload
    assert payload["slug"] == slug
    assert payload["variants"][0]["units"][0]["id"] == 1

    if slug is not None:
        status, headers, body = request(app, f"/{catalog}/{slug}")
        assert status == 200
        assert headers["content-type"].startswith("text/html")
        assert b"catalog-detail.js" in body

        status, headers, slug_body = request(app, f"/api/{catalog}/{slug}")
        assert status == 200
        assert headers["content-type"].startswith("application/json")
        assert json.loads(slug_body) == payload


def test_equipment_details_frontend_renders_metadata_profiles(app: Callable) -> None:
    status, _, body = request(app, "/static/catalog-detail.js")

    assert status == 200
    assert b'catalog === "equipment" && item.profiles?.length' in body
    assert (
        b"weaponVariants([{ id: item.id, name: item.name, profiles: item.profiles }], "
        b"null, item.rules || [], item.slug)" in body
    )
    assert b'"Equipment profile"' not in body
    assert b'link.target = "_blank"' in body
    assert b'link.rel = "noopener noreferrer"' in body


def test_rule_cards_expose_stable_in_page_reference_anchors(app: Callable) -> None:
    status, _, body = request(app, "/static/rules-reference.js")
    assert status == 200
    assert b'article.id = `rule-${rule.id.replaceAll(":", "-")}`' in body


def test_catalog_detail_frontend_renders_typed_source_variant_labels(
    app: Callable,
) -> None:
    status, _, body = request(app, "/static/catalog-detail.js")

    assert status == 200
    assert b"unitUsageDisclosure(variant," in body
    status, _, shared = request(app, "/static/unit-list.js")
    assert status == 200
    assert b"function sourceVariantLabel(variant)" in shared
    assert b'if (semantics.kind === "named") return semantics.label;' in shared
    assert b'const summaryParts = [semanticLabel, unitCount].filter(Boolean);' in shared
    assert b"gameplayVariantRules(item.variants, {" in body
    assert b'includeSourceSummaries: catalog === "equipment"' in body
    assert b"levelEffectsSection(item.rules)" in body
    assert b'rulesReferenceSection(variantRules, "Variant rules")' in body
    assert b"section.append(rulesReferenceSection(variant.rules" not in body
    assert b'count.textContent = summaryParts.join(" \xc2\xb7 ");' in shared


def test_skill_detail_frontend_flags_exact_variant_rules_before_expansion(
    app: Callable,
) -> None:
    status, _, body = request(app, "/static/skill.js")

    assert status == 200
    assert b'from "./rules-reference.js"' in body
    assert b"gameplayVariantRules(variants)" in body
    assert b"unitUsageDisclosure(" in body
    assert b"deferredRules" not in body
    assert b'skillReferenceSection(variantRules, "Variant rules")' in body


def test_skill_detail_frontend_renders_structured_reference_tables(
    app: Callable,
) -> None:
    status, _, body = request(app, "/static/skill.js")

    assert status == 200
    assert b"function structuredReferenceSection(reference)" in body
    assert b'"hacking-programs"' in body
    assert b'"martial-arts"' in body
    assert b'"random-chart"' in body
    assert b'"Hacking Programs"' not in body
    assert b"hackingDeviceLinks(row.devices)" in body
    assert b"Granted separately / Upgrade" in body
    assert b"Upgrade / source-specific" not in body


def test_catalog_usage_summaries_wrap_variant_context_on_narrow_layouts(
    app: Callable,
) -> None:
    status, _, styles = request(app, "/static/styles.css")

    assert status == 200
    assert_css_rule(
        styles,
        ".usage-disclosure-title",
        {"flex-wrap": "wrap"},
    )
    assert_css_rule(
        styles,
        ".usage-disclosure-title > :is(h2, h3, strong)",
        {"flex": "1 1 140px", "min-width": "0"},
    )
    assert_css_rule(
        styles,
        ".usage-disclosure-title > .section-index",
        {"margin-left": "auto", "text-align": "right"},
    )


def test_unit_explorer_intro_disables_desktop_break_at_tablet_widths(app: Callable) -> None:
    status, _, styles = request(app, "/static/styles.css")

    assert status == 200
    tablet_media = styles.index(b"@media (max-width: 920px)")
    mobile_media = styles.index(b"@media (max-width: 600px)", tablet_media)
    desktop_break = styles.index(b".desktop-break {", tablet_media, mobile_media)
    assert desktop_break > tablet_media
    assert b"display: none" in styles[desktop_break:mobile_media]


def test_skill_details_frontend_opens_wiki_links_in_a_new_tab(app: Callable) -> None:
    status, _, body = request(app, "/static/skill.js")

    assert status == 200
    assert b'link.target = "_blank"' in body
    assert b'link.rel = "noopener noreferrer"' in body


def test_maintained_text_tokens_resolve_links_distances_and_tooltips(
    app: Callable, tmp_path: Path
) -> None:
    root = Path(__file__).parents[1]
    rules_app = create_app_from_database_set(root / "data/generated")

    status, _, body = request(rules_app, "/api/skills/super-jump")
    assert status == 200
    rule = json.loads(body)["rules"][0]
    reference = next(
        token for token in rule["summary_tokens"] if token["type"] == "reference"
    )
    assert {key: reference[key] for key in (
        "type", "target", "label", "public_reference"
    )} == {
        "type": "reference",
        "target": "skill:jump",
        "label": "Jump",
        "public_reference": {"catalog": "skills", "id": "jump"},
    }
    status, _, jump_body = request(rules_app, "/api/skills/jump")
    assert status == 200
    jump = json.loads(jump_body)["rules"][0]
    assert reference["preview_tokens"][0] == jump["summary_tokens"][0]
    assert reference["preview_tokens"][0]["text"].startswith("A Long Common Skill")
    assert all("preview_tokens" not in token for token in reference["preview_tokens"])
    distances = [
        token
        for token in rule["fact_tokens"]["effects"][1]
        if token["type"] == "distance"
    ]
    assert distances == [
        {"type": "distance", "centimeters": 10, "positive_sign": False},
        {"type": "distance", "centimeters": 5, "positive_sign": False},
    ]

    status, _, body = request(rules_app, "/api/states/retreat")
    assert status == 200
    retreat = json.loads(body)
    review_needed = [
        token
        for retreat_rule in retreat["rules"]
        for effect in retreat_rule.get("fact_tokens", {}).get("effects", [])
        for token in effect
        if token["type"] == "review-needed"
    ]
    assert review_needed == []
    holomask = next(
        token
        for retreat_rule in retreat["rules"]
        for effect in retreat_rule.get("fact_tokens", {}).get("effects", [])
        for token in effect
        if token.get("type") == "reference" and token.get("target") == "state:holomask"
    )
    assert holomask["label"] == "HoloMask State"
    assert holomask["public_reference"] == {"catalog": "states", "id": "holomask"}

    status, _, renderer = request(rules_app, "/static/maintained-text.js")
    assert status == 200
    assert b'from "./distance.js"' in renderer
    assert b'node.className = "maintained-distance"' in renderer
    assert b'wrapper.className = "maintained-reference-wrap"' in renderer
    assert b'function reviewNeededReason(reason)' in renderer
    assert b'function reviewNeededNode(token, { interactive = true } = {})' in renderer
    assert b'marker.className = "maintained-review-needed"' in renderer
    assert b'text.textContent = token.text || "Needs verification"' in renderer
    assert b'badge.textContent = "uncertain"' in renderer
    assert b'Needs verification: ${reviewNeededReason(token.reason)}.' in renderer
    assert b'"source-conflict": "the available rules information conflicts"' in renderer
    assert b'"Manual review needed"' not in renderer
    assert b'tooltip.role = "tooltip"' in renderer
    assert b'{ interactive: false }' in renderer
    assert b'link.setAttribute("aria-describedby", tooltip.id)' in renderer
    assert b'event.pointerType !== "touch"' in renderer
    assert b'follow: activeTouchReference === link' in renderer
    assert b'if (!pendingTouchReference.follow) openTouchPreview(link)' in renderer
    assert b'event.preventDefault()' in renderer
    assert b'openTouchPreview(link)' in renderer
    assert b'const viewportGutter = 12' in renderer
    assert b'tooltip.setAttribute("popover", "manual")' in renderer
    assert b'tooltip.showPopover()' in renderer
    assert b'if (!link.isConnected || !tooltip?.isConnected)' in renderer
    assert b'tooltip.hidePopover()' in renderer
    assert b'link.addEventListener("pointerenter", (event) =>' in renderer
    assert b'link.addEventListener("pointerleave", (event) =>' in renderer
    assert b'link.addEventListener("focus", () => openReferencePreview(link))' in renderer
    assert b'link.addEventListener("blur", () => closeReferencePreview(link))' in renderer
    assert b'document.addEventListener("click", (event) =>' in renderer
    assert b'document.addEventListener("infinity:beforenavigation", () =>' in renderer
    assert b'window.addEventListener("resize", () =>' in renderer
    assert b'window.addEventListener("scroll", () =>' in renderer
    assert b'window.addEventListener("distanceunitchange", refreshDistances)' in renderer

    status, _, styles = request(rules_app, "/static/styles.css")
    assert status == 200
    assert b".maintained-reference-tooltip" in styles
    assert b"position: fixed" in styles
    assert b"z-index: 2147483647" in styles
    assert b'.maintained-reference-tooltip[data-tooltip-open="true"]' in styles
    assert b"@supports selector(:popover-open)" in styles
    assert b".maintained-reference-tooltip:popover-open" in styles
    assert b'calc(100vw - 24px)' in styles
    assert b".maintained-review-needed" in styles
    assert b"var(--color-status-warning-surface)" in styles


def test_detached_reference_preview_does_not_open_popover() -> None:
    node = shutil.which("node")
    if node is None:
        pytest.skip("Node.js is unavailable")
    harness = Path(__file__).resolve().parent / "maintained_reference_lifecycle_harness.mjs"
    result = subprocess.run([node, str(harness)], capture_output=True, text=True)
    assert result.returncode == 0, result.stderr
    assert "detached reference prevented popover reopening" in result.stdout


def test_rules_summary_rendering_preserves_links_emphasis_and_source_notes() -> None:
    node = shutil.which("node")
    if node is None:
        pytest.skip("Node.js is unavailable")
    harness = Path(__file__).resolve().parent / "rules_text_render_harness.mjs"
    result = subprocess.run([node, str(harness)], capture_output=True, text=True)
    assert result.returncode == 0, result.stderr
    assert "4 paragraphs; bold links; separate source note" in result.stdout


def test_ammunition_reference_cards_render_reviewed_effects(app: Callable) -> None:
    node = shutil.which("node")
    if node is None:
        pytest.skip("Node.js is unavailable")
    harness = Path(__file__).resolve().parent / "ammunition_facts_render_harness.mjs"
    result = subprocess.run([node, str(harness)], capture_output=True, text=True)
    assert result.returncode == 0, result.stderr
    assert "11 ammunition cards; source conditions and linked states" in result.stdout

    status, _, renderer = request(app, "/static/rules-reference.js")
    assert status == 200
    assert b'from "./ammunition-facts.js"' in renderer
    assert b"appendAmmunitionFacts(container, rule)" in renderer
    status, _, helper = request(app, "/static/ammunition-facts.js")
    assert status == 200
    assert b"export function ammunitionFactRows(" in helper
    status, _, styles = request(app, "/static/styles.css")
    assert status == 200
    assert b".ammunition-mechanics-list" in styles


def test_immunity_skill_card_renders_only_reviewed_conditions(app: Callable) -> None:
    node = shutil.which("node")
    if node is None:
        pytest.skip("Node.js is unavailable")
    harness = Path(__file__).resolve().parent / "immunity_cases_render_harness.mjs"
    result = subprocess.run([node, str(harness)], capture_output=True, text=True)
    assert result.returncode == 0, result.stderr
    assert "23 reviewed Immunity cases, conditions, evidence labels" in result.stdout

    status, _, renderer = request(app, "/static/rules-reference.js")
    assert status == 200
    assert b'from "./immunity-cases.js"' in renderer
    assert b"appendImmunityCases(container, rule, headingTag)" in renderer
    status, _, helper = request(app, "/static/immunity-cases.js")
    assert status == 200
    assert b"export function immunityCaseRows(" in helper


def test_detail_frontends_share_curated_rules_reference_renderer(app: Callable) -> None:
    for asset in ("skill.js", "catalog-detail.js"):
        status, _, body = request(app, f"/static/{asset}")
        assert status == 200
        renderer = b"skillReferenceSection" if asset == "skill.js" else b"rulesReferenceSection"
        assert renderer in body
        assert b'from "./rules-reference.js"' in body

    status, _, body = request(app, "/static/rules-reference.js")
    assert status == 200
    assert b"Rules reference" in body
    assert b"rule.collection?.title" in body
    assert b"rule.supplements || []" in body
    assert b'supplementTitle.textContent = "Additional rules";' in body
    assert b"Additional rules context" not in body
    assert b"export function levelEffectsSection(rules)" in body
    assert b"fact_tokens?.levels?.[levelIndex]?.effects" in body
    assert b"level-effects-table" in body
    requirements = (
        b'appendRuleFactGroup(definitionContainer, rule, "requirements", '
        b'"Requirements", headingTag)'
    )
    effects = (
        b'appendRuleFactGroup(definitionContainer, rule, "effects", "Effects", headingTag)'
    )
    restrictions = (
        b'appendRuleFactGroup(definitionContainer, rule, "restrictions", '
        b'"Restrictions", headingTag)'
    )
    clarifications = (
        b'appendRuleFactGroup(container, rule, "clarifications", '
        b'"Clarifications and examples", headingTag)'
    )
    fact_calls = (requirements, effects, restrictions, clarifications)
    assert all(fragment in body for fragment in fact_calls)
    assert body.index(requirements) < body.index(effects) < body.index(restrictions)
    # Scenario Specialist Troops list qualifying Skills before restrictions.
    qualifying = b'heading.textContent = "Qualifying Skills"'
    immunity = b'appendImmunityCases(container, rule, headingTag)'
    assert body.index(qualifying) < body.index(restrictions)
    assert body.index(qualifying) < body.index(clarifications)
    assert body.index(clarifications) < body.rindex(immunity)
    assert body.index(
        b"appendMaintainedText(paragraph, paragraphTokens)"
    ) < body.index(b"const applicability = includeApplicability && !rule.citations?.length")
    assert b"includeApplicability = true" in body
    assert b"detail-fact-heading" in body
    assert b'heading.textContent = "Related rules"' in body
    assert b"const presentation = relation.presentation;" in body
    assert b"const reference = record.public_reference;" in body
    assert b"if (!reference?.catalog || !reference?.id) return null;" in body
    assert b"return `/${reference.catalog}/${encodeURIComponent(reference.id)}`;" in body
    assert b"presentation?.group_id" in body
    assert b"presentation?.group_label" in body
    assert b"presentation?.group_order" in body
    assert b"presentation?.relation_order" in body
    assert b"left.presentation.relation_order - right.presentation.relation_order" in body
    assert body.index(b"left.label.localeCompare(right.label)") < body.index(
        b"left.record.name.localeCompare(right.record.name"
    )
    assert b"groupHeading.textContent = relationGroup.label" in body
    assert b"relationLabels" not in body
    assert b"relationGroupOrder" not in body
    assert b"Creates & enables" not in body
    assert b'"reduces-modifiers-from"' not in body
    assert b"citation.source_url" in body
    assert b'link.target = "_blank"' in body
    assert b'link.rel = "noopener noreferrer"' in body


def test_072_detail_and_catalog_presentation_contract(app: Callable, tmp_path: Path) -> None:
    for path in (
        "/units/ranger-prototype",
        "/skills/11",
        "/equipment/21",
        "/weapons/31",
        "/traits/suppressive-fire",
    ):
        status, _, body = request(app, path)
        assert status == 200
        assert b"intro-copy developer-only" in body

    root = Path(__file__).parents[1]
    rules_app = create_app_from_database_set(root / "data/generated")
    status, _, body = request(rules_app, "/states/unconscious")
    assert status == 200
    assert b"intro-copy developer-only" in body

    status, _, unit_script = request(app, "/static/unit.js")
    assert status == 200
    assert b"profile.type_label || profile.type" in unit_script
    assert b"troopTypeLabel" not in unit_script
    assert b"formatMovement(profile.move_1, profile.move_2, distanceUnit())" in unit_script

    status, _, presentation_script = request(app, "/static/unit-presentation.js")
    assert status == 200
    assert b"TROOP_TYPE_LABELS" not in presentation_script
    assert b"CHARACTERISTIC_SYMBOLS" not in presentation_script
    assert (
        'if (values.every((value) => Number(value) === -1)) return "—";'.encode()
        in presentation_script
    )
    assert b'Number(value) < 0' in presentation_script
    assert b'DISTANCE_CENTIMETERS_PER_INCH' in presentation_script
    assert b'join("-")}\\"`' in presentation_script
    assert b'`${values.join("-")} cm`' in presentation_script

    status, _, styles = request(app, "/static/styles.css")
    assert status == 200
    assert_css_rule(
        styles,
        ".profile-symbol-link",
        {"display": "inline-flex", "align-items": "center", "line-height": "0"},
    )
    assert_css_rule(
        styles,
        ".data-table--listing .table-column--primary",
        {"width": "100%"},
    )
    assert b"--font-family-brand: \"Audiowide\"" in styles
    assert b"--font-family-display: \"Oxanium\"" in styles
    assert b"--font-family-body: \"IBM Plex Sans\"" in styles
    assert b"--font-family-compact: \"IBM Plex Sans Condensed\"" in styles
    assert b"--font-family-mono: \"IBM Plex Mono\"" in styles
    assert_css_rule(styles, ".brand", {"font-family": "var(--font-family-brand)"})
    assert_css_rule(
        styles,
        "h1,\nh2,\nh3,\nh4,\nh5,\nh6",
        {"font-family": "var(--font-family-display)"},
    )
    assert_css_rule(styles, "table", {"font-family": "var(--font-family-compact)"})
    assert b"font-family: var(--font-family-body)" in styles
    assert b"font-family: var(--font-family-mono)" in styles
    assert b"--font-size-root: 93.75%" in styles
    assert b"font-size: var(--font-size-root)" in styles
    assert b"--font-size-xs: 0.733333rem" in styles
    assert b"--font-size-base: 1rem" in styles
    assert b"--font-size-title: clamp(2.266667rem, 3.5vw, 3.4rem)" in styles
    assert_css_rule(styles, ".intro-copy", {"font-size": "var(--font-size-base)"})
    stylesheet = styles.decode("utf-8")
    token_values = re.findall(r"--font-size-(?!root)[\w-]+:\s*([^;]+);", stylesheet)
    assert token_values
    assert all("px" not in value for value in token_values)
    assert all("rem" in value for value in token_values)
    font_sizes = re.findall(r"(?m)^\s*font-size:\s*([^;]+);", stylesheet)
    assert font_sizes
    assert [
        value for value in font_sizes if not value.startswith("var(") and value != "inherit"
    ] == [
        "max(16px, var(--font-size-base))",  # mobile editable controls: prevent focus zoom
    ]
    font_shorthands = re.findall(r"(?m)^\s*font:\s*([^;]+);", stylesheet)
    assert all(
        value == "inherit" or value.startswith("var(--font-size-") for value in font_shorthands
    )
    for undersized in (
        b"font-size: 8px",
        b"font-size: 9px",
        b"font-size: 10px",
        b"--table-heading-size: 8px",
        b"--table-heading-size: 9px",
    ):
        assert undersized not in styles
    assert_css_rule(
        styles,
        "table",
        {"--table-heading-size": "var(--font-size-xs)"},
    )
    assert_css_rule(
        styles,
        ".data-table--compact",
        {
            "--table-heading-size": "var(--font-size-xs)",
            "--table-cell-size": "var(--font-size-sm)",
        },
    )


def test_skill_category_presentation_uses_shared_semantic_colors(app: Callable) -> None:
    status, _, body = request(app, "/static/catalog-list.js")
    assert status == 200
    assert b'from "./skill-categories.js"' in body
    assert b'const catalogColumnCount = elements.table.querySelectorAll("thead th").length;' in body
    assert b"categoryCell.colSpan = catalogColumnCount;" in body
    assert b'types.className = "skill-category-cell table-column--descriptor"' in body
    assert b"types.append(skillCategoryBadge(category))" in body

    status, _, body = request(app, "/static/rules-reference.js")
    assert status == 200
    assert b'from "./skill-categories.js"' in body
    assert b"skillCategoryBadge(category" in body

    status, _, skill_script = request(app, "/static/skill.js")
    assert status == 200
    assert b'from "./skill-categories.js"' in skill_script
    assert b"declarationCategoryBadges(row.declaration_categories)" in skill_script
    assert b'"Entire Order"' not in skill_script

    status, _, body = request(app, "/static/skill-categories.js")
    assert status == 200
    for token in (b"automatic", b"deployment", b"basic-short", b"short", b"long", b"aro"):
        assert token in body

    status, _, body = request(app, "/static/styles.css")
    assert status == 200
    assert b".skill-category-badge--automatic" in body
    assert b"var(--color-skill-category-automatic)" in body
    assert b".skill-category-badge--deployment" in body
    assert b"var(--color-skill-category-deployment)" in body
    assert b".skill-category-badge--basic-short" in body
    assert b"var(--color-skill-category-basic-short)" in body
    assert b".skill-category-badge--short" in body
    assert b"var(--color-skill-category-short)" in body
    assert b".skill-category-badge--long" in body
    assert b"var(--color-skill-category-long)" in body
    assert b".skill-category-badge--aro" in body
    assert b"var(--color-skill-category-aro)" in body
    assert b".rules-reference" in body
    assert_css_rule(
        body, ".table-viewport, .scroll-viewport", {"width": "100%", "overflow-x": "auto"}
    )
    assert b".detail-card" not in body
    assert b".hacking-program-profile-card" not in body
    assert b".hacking-program-context-row" not in body
    assert b"margin-bottom: var(--space-2);" in body


@pytest.mark.full_assets
def test_unit_symbol_is_served(app: Callable) -> None:
    catalog = SymbolCatalog()
    for slug in [
        "fusiliers",
        "clipper-dronbot",
        "palbots",
        "sartroids-puzzlers-cyberplugged-forward-remotes",
        "yojimbo-motorized-sword-for-hire",
        "blur-spec-ops",
        "next-wave-team-ops",
    ]:
        published = catalog.unit_path(slug)
        assert published is not None
        status, headers, body = request(app, f"/static/{published}")
        assert status == 200
        assert headers["content-type"] == "image/svg+xml"
        assert b"<svg" in body

    staldron = catalog.profile_path("ancillary remote staldron", None, "avatar")
    assert staldron == "peripherals/combined-army/staldron.svg"
    status, headers, body = request(app, f"/static/{staldron}")
    assert status == 200
    assert headers["content-type"] == "image/svg+xml"
    assert b"<svg" in body

    status, _, _ = request(app, "/static/units/unassigned/not-a-unit.svg")
    assert status == 404
    status, _, _ = request(app, "/static/unit-symbol-map.js")
    assert status == 404


@pytest.mark.parametrize("path", ["/", "/api/armies", "/api/units", "/missing"])
def test_head_matches_get_headers_without_response_body(app: Callable, path: str) -> None:
    get_status, get_headers, get_body = request(app, path)
    head_status, head_headers, head_body = request(app, path, method="HEAD")
    assert head_status == get_status
    assert head_headers == get_headers
    assert head_body == b""
    assert int(head_headers["content-length"]) == len(get_body)


@pytest.mark.parametrize("method", ["POST", "PUT", "DELETE"])
def test_unsupported_method_is_rejected(app: Callable, method: str) -> None:
    status, headers, body = request(app, "/api/units", method=method)
    assert status == 405
    assert {item.strip() for item in headers["allow"].split(",")} == {"GET", "HEAD"}
    assert json.loads(body)["error"]


@pytest.mark.parametrize("path", ["/missing", "/api/nope", "/static/../web.py"])
def test_unknown_and_parent_paths_are_not_served(app: Callable, path: str) -> None:
    status, _, _ = request(app, path)
    assert status == 404


def test_missing_database_fails_before_app_starts(tmp_path: Path) -> None:
    database_path = tmp_path / "missing.db"
    with pytest.raises((OSError, ValueError)):
        create_app(database_path)
    assert not database_path.exists()


def test_weapon_api_adds_curated_special_profile_when_rules_database_is_available(
    tmp_path: Path,
) -> None:
    unit = {
        "id": 1,
        "name": "Turret Carrier",
        "canonical": 101,
        "factions": [101],
        "profileGroups": [
            {
                "id": 1,
                "profiles": [{"id": 1, "weapons": [{"id": 226}]}],
                "options": [],
            }
        ],
    }
    document = {
        "version": "test",
        "units": [unit],
        "filters": {
            "weapons": [
                {"id": source_id, "name": name}
                for source_id, name in (
                    (209, "Armed Turret (Combi R.)"),
                    (215, "Armed Turret (Marksman R.)"),
                    (219, "Armed Turret (AP Rifle)"),
                    (222, "Armed Turret (Rifle)"),
                    (226, "Armed Turret"),
                    (228, "Armed Turret (E/Mitter)"),
                )
            ]
        },
        "reinforcements": None,
    }
    source = make_source("101-main.json", json.dumps(document).encode())
    assert source is not None
    normalized = normalize_master(merge_sources([source]))
    normalized["armyMetadata"] = {
        "sourceFile": "metadata.json",
        "sourceSha256": "test-metadata",
        "data": {"factions": []},
    }
    normalized["tables"]["metadata_weapons"] = [
        {
            "position": 1,
            "id": 226,
            "name": "Armed Turret",
            "mode": "Combi Rifle",
            "burst": "3",
            "damage": "7",
        }
    ]

    database_path = tmp_path / "army.db"
    rules_path = tmp_path / "rules_n5.db"
    export_database(normalized, database_path)
    documents = load_curated_directory(Path(__file__).parents[1] / "data" / "curated" / "rules")
    export_rules_database(documents, rules_path)
    rules_app = _isolated_rules_projection(database_path, rules_path)

    status, _, body = request(rules_app, "/api/weapons/226")

    assert status == 200
    payload = json.loads(body)
    assert payload["special_profile"]["stats"] == [
        ["MOV", "--"],
        ["CC", "5"],
        ["BS", "10"],
        ["PH", "--"],
        ["WIP", "--"],
        ["ARM", "2"],
        ["BTS", "3"],
        ["STR", "1"],
        ["S", "2"],
    ]
    assert payload["special_profile"]["equipment"] == ["360º Visor"]
    assert payload["special_profile"]["skills"] == ["Total Reaction"]
    assert payload["special_profile"]["cc_weapon"] == "PARA CC Weapon (-3)"
    assert [record["id"] for record in payload["rules"]] == ["weapon:armed-turret"]


def test_explicit_rules_database_path_is_required(app: Callable, tmp_path: Path) -> None:
    missing = tmp_path / "missing-rules_n5.db"
    with pytest.raises(ValueError, match="Rules database does not exist"):
        create_app(app.database.path, missing)

    invalid = tmp_path / "invalid-rules_n5.db"
    invalid.write_text("not a SQLite database", encoding="utf-8")
    with pytest.raises(sqlite3.DatabaseError):
        create_app(app.database.path, invalid)


def test_adjacent_rules_database_remains_optional_for_local_use(
    app: Callable, tmp_path: Path
) -> None:
    local_root = tmp_path / "local"
    local_root.mkdir()
    database_path = local_root / "army.db"
    shutil.copy2(app.database.path, database_path)
    (local_root / "rules_n5.db").write_text("not a SQLite database", encoding="utf-8")

    local_app = create_app(database_path)

    assert local_app.rules_database is None


def test_local_app_without_rules_database_keeps_army_data_available(
    app: Callable, tmp_path: Path
) -> None:
    local_root = tmp_path / "rules-optional"
    local_root.mkdir()
    database_path = local_root / "army.db"
    shutil.copy2(app.database.path, database_path)

    local_app = create_app(database_path)

    assert local_app.rules_database is None
    for path in ("/", "/skills", "/states", "/api/armies", "/api/units"):
        status, _, _ = request(local_app, path)
        assert status == 200

    status, _, body = request(local_app, "/api/states")
    assert status == 200
    assert json.loads(body) == {"items": []}

    status, _, body = request(local_app, "/api/unit-profile-help")
    assert status == 200
    assert json.loads(body)["items"] == []


@pytest.mark.parametrize("lazy_indexes", [False, True])
def test_wsgi_uses_explicit_complete_directory_from_environment(
    monkeypatch, lazy_indexes: bool,
) -> None:
    directory = Path(__file__).parents[1] / "data/generated"
    monkeypatch.delenv("INFINITY_DB_DATABASE", raising=False)
    monkeypatch.delenv("INFINITY_DB_RULES_DATABASE", raising=False)
    monkeypatch.setenv("INFINITY_DB_DB_DIR", str(directory))
    monkeypatch.delenv("INFINITY_DB_PRELOAD_INDEXES", raising=False)
    if lazy_indexes:
        monkeypatch.setenv("INFINITY_DB_PRELOAD_INDEXES", "0")
    sys.modules.pop("infinity_db.web.wsgi", None)
    with patch.object(
        Application, "preload_runtime_indexes", autospec=True,
        side_effect=Application.preload_runtime_indexes,
    ) as preload:
        module = importlib.import_module("infinity_db.web.wsgi")
    assert module.app.database.path == directory / "army.db"
    assert module.app.rules_database.path == directory / "rules_n5.db"
    if lazy_indexes:
        preload.assert_not_called()
    else:
        preload.assert_called_once_with(module.app)
        with patch.object(
            module.app.database, "_connect",
            side_effect=AssertionError("Preloaded indexes must not reopen SQLite"),
        ):
            assert module.app.database._unit_graph()["groups"]
            assert module.app.database._official_army_unit_links()


def test_preloaded_runtime_indexes_preserve_reference_responses() -> None:
    directory = Path(__file__).parents[1] / "data/generated"
    lazy = create_app_from_database_set(directory)
    warm = create_app_from_database_set(directory)
    warm.preload_runtime_indexes()
    for path in (
        "/api/units/minutemen",
        "/api/units?limit=50&matching_scope=profile&counts=prospective",
        "/api/skills/mimetism",
    ):
        expected = request(lazy, path)
        assert expected[0] == 200
        assert request(warm, path) == expected
        assert request(warm, path) == expected


def test_wsgi_rejects_retired_individual_database_environment(monkeypatch) -> None:
    monkeypatch.setenv("INFINITY_DB_DATABASE", "retired.db")
    monkeypatch.delenv("INFINITY_DB_DB_DIR", raising=False)
    sys.modules.pop("infinity_db.web.wsgi", None)
    with pytest.raises(ValueError, match="settings are retired"):
        importlib.import_module("infinity_db.web.wsgi")


@pytest.mark.parametrize("catalog,slug", [("skills", "stealth"), ("equipment", "medikit")])
def test_catalog_visibility_filtered_first_and_latest_request_wins(
    app: Callable, catalog: str, slug: str,
) -> None:
    from tools.browser_wsgi_transport import route_browser_page

    origin = "http://catalog-visibility.test"
    path = f"/{catalog}/{slug}"
    status, _, body = request(app, "/api" + path)
    assert status == 200
    ids = sorted({unit["id"] for variant in json.loads(body)["variants"]
                  for unit in variant["units"]})
    assert ids
    playwright = pytest.importorskip("playwright.sync_api")
    with playwright.sync_playwright() as driver:
        try:
            browser = driver.chromium.launch(channel="chrome")
        except Exception as exc:
            if "Executable doesn't exist" in str(exc) or "not found" in str(exc):
                pytest.skip(f"Chrome unavailable: {exc}")
            raise
        page = browser.new_page()
        try:
            route_browser_page(page, app, origin)
            pending = []
            page.route("**/api/visible-unit-ids*", lambda route: pending.append(route))
            errors = []
            page.on("pageerror", lambda error: errors.append(str(error)))
            selector = "#skill-content" if catalog == "skills" else "#item-content"
            content = page.locator(selector)
            ready = page.locator(selector + ":not([hidden])")
            variants = content.locator("details.army-profile")
            with page.expect_request("**/api/visible-unit-ids*"):
                page.goto(origin + path, wait_until="domcontentloaded")
            page.wait_for_function("() => true")
            assert len(pending) == 1
            assert content.get_attribute("hidden") is not None

            def respond(route, visible, *, status=200):
                route.fulfill(status=status, content_type="application/json",
                              body=json.dumps({"ids": visible}))

            respond(pending.pop(0), [])
            ready.wait_for(state="attached")
            assert variants.count() == 0
            page.evaluate("window.dispatchEvent(new Event('distanceunitchange'))")
            assert variants.count() == 0

            def refresh():
                with page.expect_request("**/api/visible-unit-ids*"):
                    page.evaluate("window.dispatchEvent(new Event('optionalunitschange'))")
                # Dispatch route callbacks before accessing retained Route objects.
                page.wait_for_function("() => true")

            refresh()
            refresh()
            assert len(pending) == 2
            respond(pending.pop(1), ids)
            variants.first.wait_for(state="visible")
            respond(pending.pop(0), [])
            page.wait_for_load_state("networkidle")
            assert variants.count() > 0

            refresh()
            respond(pending.pop(0), [], status=503)
            ready.wait_for(state="detached")
            assert page.get_by_text(
                "Could not load Unit availability. Please try again.", exact=True
            ).is_visible()
            refresh()
            respond(pending.pop(0), [])
            ready.wait_for(state="attached")
            assert variants.count() == 0
            page.evaluate("window.dispatchEvent(new Event('distanceunitchange'))")
            assert variants.count() == 0
            assert not errors, errors
        finally:
            page.close()
            browser.close()


def test_catalog_detail_reveals_async_rule_fragment_after_render(app: Callable) -> None:
    status, _, script = request(app, "/static/catalog-detail.js")
    assert status == 200
    assert b'requestAnimationFrame(revealHashTarget)' in script
    assert b'window.addEventListener("hashchange", revealHashTarget' in script
    assert b'content.contains(target)' in script


def test_glossary_boost_exposes_distinct_placement_and_triggering_references(
    app: Callable, tmp_path: Path,
) -> None:
    """Boost's linked comparison must reach canonical rules without inventing mechanics."""
    rules_app = create_app_from_database_set(Path(__file__).parents[1] / "data/generated")
    status, _, body = request(rules_app, "/api/glossary")
    assert status == 200
    boost = next(
        item for item in json.loads(body)["items"]
        if item["id"] == "trait:boost"
    )
    assert boost["href"] == "/traits/boost"
    description = boost["description"]
    assert "**Placing is not triggering:**" in description
    assert "the Marker remains exempt from Boost" in description
    assert "Boost alone does not grant that Skill" in description
    assert "becomes active at its Conclusion" in description
    assert "Models **or Markers**" in description
    links = {
        token["target"]
        for token in boost["description_tokens"]
        if token["type"] == "reference" and token.get("public_reference")
    }
    assert {
        "skill:place-deployable", "skill:intuitive-attack",
        "trait:perimeter", "weapon:mines", "state:camouflaged",
    } <= links
    status, _, body = request(rules_app, "/traits/boost")
    assert status == 200
    assert b"<main" in body



def test_mine_detail_profile_order_and_absent_ammunition_source_preservation(
    app: Callable,
) -> None:
    """The browser fixes presentation without rewriting published Army fields."""
    status, _, body = request(app, "/static/catalog-detail.js")
    assert status == 200
    text = body.decode("utf-8")
    assert 'if (profile.ammunition === 0) {' in text
    assert 'cell.textContent = "--";' in text
    assert 'item.rules?.some((rule) => rule.id === "weapon:mines")' in text
    assert text.index('...(profiles ? [profiles] : [])') < text.index(
        '...(modeSupplements ? [modeSupplements] : [])'
    )
    assert 'Number(a.id === "weapon:mines") - Number(b.id === "weapon:mines")' in text

    root = Path(__file__).resolve().parents[1]
    catalog_app = create_app(
        root / "data/generated/army.db",
        rules_database_path=root / "data/generated/rules_n5.db",
    )
    status, _, body = request(catalog_app, "/api/weapons/cybermine")
    assert status == 200
    payload = json.loads(body)
    assert payload["profiles"][0]["ammunition"] == 0
    assert payload["profiles"][0]["saving"] == "BTS"
    assert payload["profiles"][0]["saving_num"] == "2"
