"""Deterministic SVG projection for validated scenario geometry."""

from __future__ import annotations

import math
import re
from functools import lru_cache
from html import escape
from typing import Literal

from .scenario_geometry import (
    AreaSizeAnnotation,
    CircleRegionElement,
    Coordinate,
    ElementEdgeDistanceAnnotation,
    LineElement,
    MarkerElement,
    QuarterCircleElement,
    RectangleElement,
    RulerAnnotation,
    ScenarioAnnotation,
    ScenarioElement,
    ScenarioGeometry,
    element_bounds,
    element_edge_distance_to_table,
    marker_diameter_mm,
    marker_radius_inches,
    resolve_coordinate,
)
from .theme_palette import DEFAULT_PALETTE, PALETTE_IDS, theme_tokens

_RENDERABLE_ELEMENT_STYLES = frozenset(
    {
        "deployment-a",
        "deployment-b",
        "scoring",
        "no-deploy",
        "exclusion",
        "influence",
        "sector",
        "sector-center",
        "wide-gate-room",
        "narrow-gate-room",
        "plague-round-1",
        "plague-round-2",
        "plague-round-3",
        "objective",
        "guide",
        "measurement",
        "label",
    }
)


class ScenarioMapRenderError(ValueError):
    """Raised when valid scenario geometry cannot be represented by SVG renderer v1."""


# Standalone SVGs use the same semantic map tokens as the browser themes.
# SVGs loaded through <img> cannot inherit the page's CSS variables.
_STYLE_CSS = """\
.table{fill:var(--color-scenario-map-table,#fffefa);
stroke:var(--color-scenario-map-outline,#203b35);stroke-width:.12}
.deployment-a{fill:var(--color-scenario-map-deployment-a,#dbeafe);
stroke:var(--color-scenario-map-deployment-a-edge,#2563eb);stroke-width:.09}
.deployment-b{fill:var(--color-scenario-map-deployment-b,#fee2e2);
stroke:var(--color-scenario-map-deployment-b-edge,#dc2626);stroke-width:.09}
.scoring{fill:var(--color-scenario-map-scoring,#e5e7eb);fill-opacity:.65;
stroke:var(--color-scenario-map-scoring-edge,#6b7280);stroke-width:.07}
.objective{fill:var(--color-scenario-map-marker,#fffefa);
stroke:var(--color-scenario-map-outline,#203b35);stroke-width:.1}
.guide{fill:none;stroke:var(--color-scenario-map-guide,#65716b);
stroke-width:.06;stroke-dasharray:.35 .25}
.measurement{fill:none;stroke:var(--color-scenario-map-measurement,#203b35);stroke-width:.05}
.measurement .endcap-halo{fill:none;stroke:var(--color-scenario-map-text-halo,#fffefa);
stroke-width:.32;stroke-linecap:round}
.measurement line.endcap{stroke-width:.14;stroke-linecap:round}
.center-measurement{fill:none;stroke:var(--color-scenario-map-measurement,#203b35);
stroke-width:.075;stroke-dasharray:.3 .16}
.dimension-label,.area-size{fill:var(--color-scenario-map-text,#203b35);
font-family:sans-serif;font-size:var(--scenario-map-measure-size,1.1px);font-weight:600;
paint-order:stroke;stroke:var(--color-scenario-map-text-halo,#fffefa);stroke-width:.055;stroke-linejoin:round}
.label{fill:var(--color-scenario-map-text,#203b35);
font-family:sans-serif;font-size:var(--scenario-map-label-size,1.4px);font-weight:600}
"""

# Optional ITS-only styling is omitted from maps that do not use it.
_NO_DEPLOY_CSS = """.no-deploy{fill:#f0c6c6;fill-opacity:.72;stroke:#aa7777;stroke-width:.09}
svg[data-theme="dark"] .no-deploy{fill:#744647;stroke:#d5a7a7}
"""
_WIDE_GATE_CSS = """.wide-gate-wall{fill:none;stroke:#aa7777;stroke-width:.12}
svg[data-theme="dark"] .wide-gate-wall{stroke:#d5a7a7}
.wide-gate-label{fill:var(--color-scenario-map-text,#203b35);
font-family:sans-serif;font-size:1.15px;font-weight:600;
paint-order:stroke;stroke:var(--color-scenario-map-text-halo,#fffefa);
stroke-width:.065;stroke-linejoin:round}
.label#room-label,.label#launching-tower-label{font-size:1.4px}
"""
_EXCLUSION_CSS = """.exclusion{fill:url(#scenario-exclusion-hatch);
stroke:var(--color-scenario-map-deployment-b-edge,#dc2626);stroke-width:.09}
"""
_EXCLUSION_DEFS = """<defs><pattern id="scenario-exclusion-hatch"
patternUnits="userSpaceOnUse" width="1.1" height="1.1" patternTransform="rotate(-45)">
<rect width="1.1" height="1.1" fill="var(--color-scenario-map-deployment-b,#fee2e2)"
fill-opacity=".7"/>
<line x1=".2" y1="0" x2=".2" y2="1.1"
stroke="var(--color-scenario-map-deployment-b-edge,#dc2626)" stroke-width=".28"
stroke-opacity=".48"/></pattern></defs>
"""
_SPECIAL_ZONE_CSS = """.influence{fill:#d4c7f1;fill-opacity:.8;stroke:#7463a8;stroke-width:.10}
.sector{fill:#b9c995;fill-opacity:.85;stroke:#667e47;stroke-width:.08}
.sector-center{fill:#eee7b7;fill-opacity:.85;stroke:#9e9855;stroke-width:.08}
svg[data-theme="dark"] .influence{fill:#51476b;stroke:#c0adf0}
svg[data-theme="dark"] .sector{fill:#4b5b3e;stroke:#a6c083}
svg[data-theme="dark"] .sector-center{fill:#6c6444;stroke:#d2c88b}
"""
_BEACON_MARKER_CSS = """.objective#beacon-a{fill:#cf4047;stroke:#8f1520}
.objective#beacon-b{fill:#278ec4;stroke:#15577c}
.objective[data-marker-type="console"]{fill:#84ca7a;stroke:#377735}
svg[data-theme="dark"] .objective#beacon-a{fill:#ed8388;stroke:#f5b6b9}
svg[data-theme="dark"] .objective#beacon-b{fill:#77c4ef;stroke:#c4eafd}
svg[data-theme="dark"] .objective[data-marker-type="console"]{fill:#6aa968;stroke:#b7ebb0}
"""
_TRACKING_BEACON_CSS = """\
.objective[data-marker-type="tracking-beacon"]{fill:#5f8ecc;stroke:#24568f}
.objective[data-marker-type="console"]{fill:#84ca7a;stroke:#377735}
svg[data-theme="dark"] .objective[data-marker-type="tracking-beacon"]{fill:#75b9ec;stroke:#c6e9ff}
svg[data-theme="dark"] .objective[data-marker-type="console"]{fill:#6aa968;stroke:#b7ebb0}
"""
_ANTENNA_TECH_MARKER_CSS = """.objective[data-marker-type="antenna"]{fill:#f7c86a;stroke:#b97b09}
.objective[data-marker-type="tech-coffin"]{fill:#a99ac5;stroke:#6d4d91}
svg[data-theme="dark"] .objective[data-marker-type="antenna"]{fill:#97741e;stroke:#efd18d}
svg[data-theme="dark"] .objective[data-marker-type="tech-coffin"]{fill:#725991;stroke:#dec9f1}
"""
_PROTOTYPE_PANOPLY_CSS = """\
.objective[data-marker-type="prototype"]{fill:#da79a6;stroke:#a33e70}
.objective[data-marker-type="panoply"]{fill:#64b7c0;stroke:#25757c}
svg[data-theme="dark"] .objective[data-marker-type="prototype"]{fill:#a85988;stroke:#f2adce}
svg[data-theme="dark"] .objective[data-marker-type="panoply"]{fill:#468b99;stroke:#b0e5ed}
"""
_EVACUATION_MARKER_CSS = """\
.objective[data-marker-type="civilian"]{fill:#74c9e6;stroke:#237ca7}
.objective[data-marker-type="console"]{fill:#84ca7a;stroke:#377735}
svg[data-theme="dark"] .objective[data-marker-type="civilian"]{fill:#83d5eb;stroke:#b5efff}
svg[data-theme="dark"] .objective[data-marker-type="console"]{fill:#6aa968;stroke:#b7ebb0}
"""
_DEFENSIVE_TURRET_CSS = """\
.objective[data-marker-type="defensive-turret"]{fill:#718096;stroke:#334155}
svg[data-theme="dark"] .objective[data-marker-type="defensive-turret"]{fill:#64748b;stroke:#cbd5e1}
"""
_NARROW_GATE_CSS = """.label#armory-label{font-size:1.05px}
.narrow-gate-bar{stroke:#168047;stroke-width:.35}
svg[data-theme="dark"] .narrow-gate-bar{stroke:#80dc9b}
.narrow-gate-label{fill:var(--color-scenario-map-text,#203b35);
font-family:sans-serif;font-size:1.15px;font-weight:600;
paint-order:stroke;stroke:var(--color-scenario-map-text-halo,#fffefa);
stroke-width:.065;stroke-linejoin:round}
"""
_PLAGUE_CSS = """.label#panic-room-label{font-size:1.05px}
.plague-round-1{fill:#4c9850;fill-opacity:.52;stroke:#326c39;stroke-width:.07}
.plague-round-2{fill:#83b77c;fill-opacity:.48;stroke:#53864d;stroke-width:.07}
.plague-round-3{fill:#bed9aa;fill-opacity:.50;stroke:#759b65;stroke-width:.07}
svg[data-theme="dark"] .plague-round-1{fill:#276c35;stroke:#75b17d}
svg[data-theme="dark"] .plague-round-2{fill:#4e8c50;stroke:#93c88d}
svg[data-theme="dark"] .plague-round-3{fill:#80ac6c;stroke:#b7d7a4}
"""
_HEATING_UNIT_CSS = """.objective[data-marker-type="heating-unit"]{fill:#ffe24a;stroke:#ba302b}
"""
_RULER_CSS = """.placement-ruler{stroke-width:.11}
.placement-ruler line{stroke-width:.11;stroke-dasharray:none}
"""


@lru_cache(maxsize=2 * len(PALETTE_IDS))
def _theme_style(theme: Literal["light", "dark"], palette: str = DEFAULT_PALETTE) -> str:
    """Embed canonical theme tokens so downloaded maps retain their appearance."""
    colors = {f"--{name}": value for name, value in theme_tokens(theme, palette).items()}
    required = set(re.findall(r"--color-scenario-map-[a-z-]+", _STYLE_CSS))
    if not required <= colors.keys():
        raise ScenarioMapRenderError(f"incomplete {theme} scenario-map theme palette")
    return ";".join(f"{name}:{colors[name]}" for name in sorted(required))


def _number(value: float) -> str:
    if abs(value) < 0.0000005:
        return "0"
    rendered = f"{value:.6f}".rstrip("0").rstrip(".")
    return rendered


def _resolved(
    geometry: ScenarioGeometry, value: Coordinate, axis: Literal["x", "y"]
) -> float:
    return resolve_coordinate(value, axis=axis, table=geometry.table)


def _render_wide_gate_room(
    room_id: str, style: str, x1: float, y1: float, x2: float, y2: float,
) -> str:
    """Render four centered, OPEN gates without claiming a source-defined width."""
    mid_x, mid_y = (x1 + x2) / 2, (y1 + y2) / 2
    half_gap = 1.0  # Schematic 2-inch gap only; neither ITS source specifies gate width.
    left, right = mid_x - half_gap, mid_x + half_gap
    top, bottom = mid_y - half_gap, mid_y + half_gap
    segments = (
        f"M{_number(x1)} {_number(y1)} H{_number(left)} "
        f"M{_number(right)} {_number(y1)} H{_number(x2)} "
        f"V{_number(top)} M{_number(x2)} {_number(bottom)} V{_number(y2)} "
        f"H{_number(right)} M{_number(left)} {_number(y2)} H{_number(x1)} "
        f"V{_number(bottom)} M{_number(x1)} {_number(top)} V{_number(y1)}"
    )
    # The Server's Antenna sits tangent to its lower-left corner. Leave room
    # for that token while keeping the bottom label next to the centered gate.
    bottom_label_x = mid_x + .65 if room_id == "server-room" else mid_x
    labels = (
        ("top", mid_x, y1 - .45, ""),
        ("right", x2 + 1.2, mid_y,
         f' transform="rotate(-90 {_number(x2 + 1.2)} {_number(mid_y)})"'),
        ("bottom", bottom_label_x, y2 + 1.15, ""),
        ("left", x1 - .55, mid_y,
         f' transform="rotate(-90 {_number(x1 - .55)} {_number(mid_y)})"'),
    )
    gates = "\n".join(
        f'<g id="{room_id}-gate-{side}" class="wide-gate" data-gate="wide" '
        f'data-side="{side}" data-open="true" data-width-status="unspecified">'
        f'<title>Wide Gate (open; width unspecified)</title>'
        f'<text class="wide-gate-label" x="{_number(x)}" y="{_number(y)}" '
        f'font-family="sans-serif" font-size="1.15" font-weight="600" '
        f'fill="#203b35" text-anchor="middle"{rotation}>Wide Gate</text></g>'
        for side, x, y, rotation in labels
    )
    return (
        f'<rect id="{room_id}" class="{style}" x="{_number(x1)}" '
        f'y="{_number(y1)}" width="{_number(x2 - x1)}" '
        f'height="{_number(y2 - y1)}" style="stroke:none;fill-opacity:1"/>\n'
        f'<path id="{room_id}-walls" class="wide-gate-wall" fill="none" '
        f'stroke="#aa7777" stroke-width=".12" d="{segments}"/>\n{gates}'
    )


def _render_narrow_gate_room(
    room_id: str, x1: float, y1: float, x2: float, y2: float,
) -> str:
    """Render four closed, schematic gates along the room perimeter."""
    mid_x, mid_y = (x1 + x2) / 2, (y1 + y2) / 2
    half = .5
    gates = (
        ("top", mid_x - half, y1, mid_x + half, y1, mid_x, y1 - .45, ""),
        ("right", x2, mid_y - half, x2, mid_y + half, x2 + 1.2, mid_y,
         f' transform="rotate(-90 {_number(x2 + 1.2)} {_number(mid_y)})"'),
        ("bottom", mid_x - half, y2, mid_x + half, y2, mid_x, y2 + 1.15, ""),
        ("left", x1, mid_y - half, x1, mid_y + half, x1 - .55, mid_y,
         f' transform="rotate(-90 {_number(x1 - .55)} {_number(mid_y)})"'),
    )
    markup = "\n".join(
        f'<g id="{room_id}-gate-{side}" class="narrow-gate" data-gate="narrow" '
        f'data-side="{side}" data-open="false" data-width-status="unspecified">'
        f'<title>Narrow Gate (closed; width unspecified)</title>'
        f'<line class="narrow-gate-bar" x1="{_number(gx1)}" y1="{_number(gy1)}" '
        f'x2="{_number(gx2)}" y2="{_number(gy2)}"/>'
        f'<text class="narrow-gate-label" x="{_number(lx)}" y="{_number(ly)}" '
        f'text-anchor="middle"{rotation}>Narrow Gate</text></g>'
        for side, gx1, gy1, gx2, gy2, lx, ly, rotation in gates
    )
    return (
        f'<rect id="{room_id}" class="sector-center" x="{_number(x1)}" '
        f'y="{_number(y1)}" width="{_number(x2 - x1)}" '
        f'height="{_number(y2 - y1)}"/>\n{markup}'
    )


def _render_element(geometry: ScenarioGeometry, element: ScenarioElement) -> str:
    element_id = escape(element.id, quote=True)
    style = escape(element.style, quote=True)

    if isinstance(element, RectangleElement):
        x1 = _resolved(geometry, element.x1, "x")
        y1 = _resolved(geometry, element.y1, "y")
        x2 = _resolved(geometry, element.x2, "x")
        y2 = _resolved(geometry, element.y2, "y")
        if element.style == "wide-gate-room":
            return _render_wide_gate_room(element_id, "no-deploy", x1, y1, x2, y2)
        if element.style == "narrow-gate-room":
            return _render_narrow_gate_room(element_id, x1, y1, x2, y2)
        if (
            element.id in {"server-room", "launching-tower"}
            and element.style == "no-deploy"
            and abs(x2 - x1 - 8) < 0.000001
            and abs(y2 - y1 - 8) < 0.000001
            and abs((x1 + x2) / 2 - geometry.table.width / 2) < 0.000001
            and abs((y1 + y2) / 2 - geometry.table.height / 2) < 0.000001
        ):
            return _render_wide_gate_room(element_id, style, x1, y1, x2, y2)
        return (
            f'<rect id="{element_id}" class="{style}" x="{_number(x1)}" y="{_number(y1)}" '
            f'width="{_number(x2 - x1)}" height="{_number(y2 - y1)}"/>'
        )

    if isinstance(element, CircleRegionElement):
        x = _resolved(geometry, element.x, "x")
        y = _resolved(geometry, element.y, "y")
        return (
            f'<circle id="{element_id}" class="{style}" data-region-shape="circle" '
            f'cx="{_number(x)}" cy="{_number(y)}" r="{_number(element.radius)}"/>'
        )

    if isinstance(element, QuarterCircleElement):
        radius = _number(element.radius)
        width = _number(geometry.table.width)
        height = _number(geometry.table.height)
        x_end = _number(geometry.table.width - element.radius)
        y_end = _number(geometry.table.height - element.radius)
        segments = {
            "top-left": f"M0 0 L{radius} 0 A{radius} {radius} 0 0 1 0 {radius} Z",
            "top-right": (
                f"M{width} 0 L{x_end} 0 A{radius} {radius} 0 0 0 {width} {radius} Z"
            ),
            "bottom-left": (
                f"M0 {height} L0 {y_end} A{radius} {radius} 0 0 1 {radius} {height} Z"
            ),
            "bottom-right": (
                f"M{width} {height} L{width} {y_end} "
                f"A{radius} {radius} 0 0 0 {x_end} {height} Z"
            ),
        }
        return (
            f'<path id="{element_id}" class="{style}" data-region-shape="quarter-circle" '
            f'data-corner="{element.corner}" data-radius-inches="{radius}" '
            f'd="{segments[element.corner]}"/>'
        )

    if isinstance(element, LineElement):
        x1 = _resolved(geometry, element.x1, "x")
        y1 = _resolved(geometry, element.y1, "y")
        x2 = _resolved(geometry, element.x2, "x")
        y2 = _resolved(geometry, element.y2, "y")
        return (
            f'<line id="{element_id}" class="{style}" x1="{_number(x1)}" y1="{_number(y1)}" '
            f'x2="{_number(x2)}" y2="{_number(y2)}"/>'
        )

    if isinstance(element, MarkerElement):
        x = _resolved(geometry, element.x, "x")
        y = _resolved(geometry, element.y, "y")
        marker_type = escape(element.marker_type, quote=True)
        diameter_mm = marker_diameter_mm(element)
        if diameter_mm is None and element.marker_type != "tracking-beacon":
            raise ScenarioMapRenderError(
                "scenario SVG renderer v1 has no canonical marker metadata for "
                f"marker type {element.marker_type!r}"
            )
        if diameter_mm is None:
            size_status = (
                "conflicting-sources" if element.marker_type == "tracking-beacon"
                else "unspecified"
            )
            return (
                f'<circle id="{element_id}" class="{style}" data-marker-type="{marker_type}" '
                f'data-physical-size="{size_status}" cx="{_number(x)}" '
                f'cy="{_number(y)}" r=".3"/>'
            )
        radius = marker_radius_inches(element)
        assert radius is not None
        diameter = f' data-diameter-mm="{_number(diameter_mm)}"'
        return (
            f'<circle id="{element_id}" class="{style}" data-marker-type="{marker_type}"'
            f'{diameter} cx="{_number(x)}" cy="{_number(y)}" r="{_number(radius)}"/>'
        )

    x = _resolved(geometry, element.x, "x")
    y = _resolved(geometry, element.y, "y")
    if "\n" in element.text:
        parts = element.text.split("\n")
        spans = "".join(
            f'<tspan x="{_number(x)}" dy="{"-.45" if index == 0 else "1.1"}em">'
            f'{escape(part)}</tspan>'
            for index, part in enumerate(parts)
        )
        accessible_label = escape(element.text.replace(chr(10), " "), quote=True)
        return (
            f'<text id="{element_id}" class="{style}" x="{_number(x)}" y="{_number(y)}" '
            f'text-anchor="{element.align}" aria-label="{accessible_label}">'
            f'{spans}</text>'
        )
    return (
        f'<text id="{element_id}" class="{style}" x="{_number(x)}" y="{_number(y)}" '
        f'text-anchor="{element.align}">{escape(element.text)}</text>'
    )


def _rectangle_bounds(
    geometry: ScenarioGeometry, rectangle: RectangleElement
) -> tuple[float, float, float, float]:
    return (
        _resolved(geometry, rectangle.x1, "x"),
        _resolved(geometry, rectangle.y1, "y"),
        _resolved(geometry, rectangle.x2, "x"),
        _resolved(geometry, rectangle.y2, "y"),
    )


def _rectangle_outline(bounds: tuple[float, float, float, float]) -> str:
    a, b, c, d = map(_number, bounds)
    return f"M{a} {b}H{c}V{d}H{a}Z"


def _plague_ring_markup(geometry: ScenarioGeometry) -> dict[str, str]:
    """Join exact rectangular plague bands without changing maintained geometry."""
    result: dict[str, str] = {}
    for round_no in range(1, 4):
        style = f"plague-round-{round_no}"
        parts = {
            element.id: _rectangle_bounds(geometry, element)
            for element in geometry.elements
            if isinstance(element, RectangleElement) and element.style == style
        }
        ids = [f"{style}-{side}" for side in ("top", "bottom", "left", "right")]
        if set(parts) != set(ids):
            continue
        top, bottom, left, right = (parts[part_id] for part_id in ids)
        x1, y1, x2, inner_y1 = top
        _, inner_y2, _, y2 = bottom
        inner_x1 = left[2]
        inner_x2 = right[0]
        if (
            bottom != (x1, inner_y2, x2, y2)
            or left != (x1, inner_y1, inner_x1, inner_y2)
            or right != (inner_x2, inner_y1, x2, inner_y2)
            or not x1 < inner_x1 < inner_x2 < x2
            or not y1 < inner_y1 < inner_y2 < y2
        ):
            continue
        outer = _rectangle_outline((x1, y1, x2, y2))
        inner = _rectangle_outline((inner_x1, inner_y1, inner_x2, inner_y2))
        result.update(dict.fromkeys(ids, ""))
        result[ids[0]] = (
            f'<path id="{style}" class="{style}" fill-rule="evenodd" '
            f'd="{outer} {inner}"/>'
        )
    return result


def _measurement_text(value: float, distance_unit: Literal["in", "cm"]) -> str:
    if distance_unit == "cm":
        # Infinity's published distances use 2.5 cm per inch; physical marker
        # footprints remain fixed millimeters in canonical geometry.
        return f"{_number(value * 2.5)} cm"
    return f"{_number(value)}″"


def _render_endcap(x1: float, y1: float, x2: float, y2: float) -> str:
    """Keep the exact tick position visible over map and zone boundaries."""
    x1_text, y1_text, x2_text, y2_text = map(_number, (x1, y1, x2, y2))
    return (
        f'<path class="endcap-halo" d="M{x1_text} {y1_text} L{x2_text} {y2_text}"/>'
        f'<line class="endcap" x1="{x1_text}" y1="{y1_text}" '
        f'x2="{x2_text}" y2="{y2_text}"/>'
    )


def _render_ruler(
    geometry: ScenarioGeometry, ruler: RulerAnnotation,
    text_scale: float, distance_unit: Literal["in", "cm"],
) -> str:
    """Draw an exact, unit-convertible placement guide without adding map geometry."""
    x1 = _resolved(geometry, ruler.x1, "x")
    y1 = _resolved(geometry, ruler.y1, "y")
    x2 = _resolved(geometry, ruler.x2, "x")
    y2 = _resolved(geometry, ruler.y2, "y")
    length = math.hypot(x2 - x1, y2 - y1)
    nx, ny = -(y2 - y1) / length, (x2 - x1) / length
    x1 += ruler.offset * nx
    y1 += ruler.offset * ny
    x2 += ruler.offset * nx
    y2 += ruler.offset * ny
    tick = .25 * text_scale
    label_x = (x1 + x2) / 2 - .95 * text_scale * nx
    label_y = (y1 + y2) / 2 - .95 * text_scale * ny + .27 * text_scale
    if abs(y2 - y1) < 0.000001 and x2 > x1 and ruler.offset > 0:
        # An in-map guide below its measured objects must not put the
        # distance text back over the marker or its surrounding region.
        label_y = (y1 + y2) / 2 + 1.05 * text_scale
    label_transform = ""
    if (
        abs(x2 - x1) < 0.000001
        and min(x1, geometry.table.width - x1) < 4 * text_scale
    ):
        # Follow the ruler near a table edge: a long metric caption should
        # neither straddle the ruler nor extend across the table boundary.
        # Prefer the original caption side, falling back to the inward side
        # when that lane is too narrow. Only the caption moves.
        right = nx < 0
        if right and geometry.table.width - x1 < 1.8 * text_scale:
            right = False
        elif not right and x1 < 1.8 * text_scale:
            right = True
        label_x = x1 + (1.35 if right else -.55) * text_scale
        label_y = (y1 + y2) / 2
        label_transform = f' transform="rotate(-90 {_number(label_x)} {_number(label_y)})"'
    ruler_id = escape(ruler.id, quote=True)
    display_distance = round(length, 3)
    return (
        f'<g id="{ruler_id}" class="measurement placement-ruler" '
        f'data-distance-inches="{_number(display_distance)}" data-ruler-reference="positions">'
        f'<line x1="{_number(x1)}" y1="{_number(y1)}" '
        f'x2="{_number(x2)}" y2="{_number(y2)}"/>'
        f'{_render_endcap(x1 - tick * nx, y1 - tick * ny, x1 + tick * nx, y1 + tick * ny)}'
        f'{_render_endcap(x2 - tick * nx, y2 - tick * ny, x2 + tick * nx, y2 + tick * ny)}'
        f'<text class="dimension-label" x="{_number(label_x)}" '
        f'y="{_number(label_y)}" text-anchor="middle"{label_transform} '
        f'data-distance-inches="{_number(display_distance)}">'
        f'{_measurement_text(display_distance, distance_unit)}</text></g>'
    )


def _render_annotation(
    geometry: ScenarioGeometry,
    annotation: ScenarioAnnotation,
    rectangles: dict[str, RectangleElement],
    markers: dict[str, MarkerElement],
    text_scale: float,
    distance_unit: Literal["in", "cm"],
) -> str:
    if isinstance(annotation, RulerAnnotation):
        return _render_ruler(geometry, annotation, text_scale, distance_unit)
    annotation_id = escape(annotation.id, quote=True)
    target_id = escape(annotation.target, quote=True)

    if isinstance(annotation, ElementEdgeDistanceAnnotation):
        target = markers.get(annotation.target) or rectangles.get(annotation.target)
        if target is None:
            raise ScenarioMapRenderError(
                f"scenario SVG renderer v1 cannot measure target {annotation.target!r}"
            )
        x1, y1, x2, y2 = element_bounds(target, table=geometry.table)
        distance = element_edge_distance_to_table(
            target, edge=annotation.edge, table=geometry.table
        )
        tick = 0.25 * text_scale
        edge = annotation.edge
        if edge in {"left", "right"}:
            edge_x = 0.0 if edge == "left" else geometry.table.width
            target_x = x1 if edge == "left" else x2
            target_y = (y1 + y2) / 2.0
            line_y = target_y + annotation.offset
            measure_x1, measure_x2 = sorted((target_x, edge_x))
            label_x = (measure_x1 + measure_x2) / 2.0
            if abs(distance) < 0.000001:
                label_x += (1.6 if edge == "left" else -1.6) * text_scale
            label_y = (
                line_y - 0.4 * text_scale
                if annotation.offset <= 0
                else line_y + 1.05 * text_scale
            )
            return (
                f'<g id="{annotation_id}" class="measurement" data-target="{target_id}" '
                f'data-edge="{edge}" data-axis="x">'
                f'<line x1="{_number(measure_x1)}" y1="{_number(line_y)}" '
                f'x2="{_number(measure_x2)}" y2="{_number(line_y)}"/>'
                f'{_render_endcap(measure_x1, line_y - tick, measure_x1, line_y + tick)}'
                f'{_render_endcap(measure_x2, line_y - tick, measure_x2, line_y + tick)}'
                f'<text class="dimension-label" x="{_number(label_x)}" '
                f'y="{_number(label_y)}" text-anchor="middle" '
                f'data-distance-inches="{_number(distance)}">'
                f'{_measurement_text(distance, distance_unit)}</text></g>'
            )

        edge_y = 0.0 if edge == "top" else geometry.table.height
        target_y = y1 if edge == "top" else y2
        target_x = (x1 + x2) / 2.0
        line_x = target_x + annotation.offset
        measure_y1, measure_y2 = sorted((target_y, edge_y))
        label_dy = 0.4 * text_scale if annotation.offset <= 0 else -0.4 * text_scale
        mid_y = (measure_y1 + measure_y2) / 2.0
        return (
            f'<g id="{annotation_id}" class="measurement" data-target="{target_id}" '
            f'data-edge="{edge}" data-axis="y">'
            f'<line x1="{_number(line_x)}" y1="{_number(measure_y1)}" '
            f'x2="{_number(line_x)}" y2="{_number(measure_y2)}"/>'
            f'{_render_endcap(line_x - tick, measure_y1, line_x + tick, measure_y1)}'
            f'{_render_endcap(line_x - tick, measure_y2, line_x + tick, measure_y2)}'
            f'<text class="dimension-label" x="{_number(line_x)}" y="{_number(mid_y)}" '
            f'text-anchor="middle" transform="rotate(-90 {_number(line_x)} {_number(mid_y)})" '
            f'dy="{_number(label_dy)}" data-distance-inches="{_number(distance)}">'
            f'{_measurement_text(distance, distance_unit)}</text></g>'
        )

    target = rectangles[annotation.target]
    x1, y1, x2, y2 = _rectangle_bounds(geometry, target)

    if isinstance(annotation, AreaSizeAnnotation):
        x = (x1 + x2) / 2.0
        y = y1 + (y2 - y1) * 0.82
        text = (
            f"{_measurement_text(x2 - x1, distance_unit)} × "
            f"{_measurement_text(y2 - y1, distance_unit)}"
        )
        return (
            f'<text id="{annotation_id}" class="area-size" data-target="{target_id}" '
            f'x="{_number(x)}" y="{_number(y)}" text-anchor="middle" '
            f'data-distance-size-inches="{_number(x2 - x1)},{_number(y2 - y1)}">'
            f'{text}</text>'
        )

    tick = 0.25 * text_scale
    if annotation.axis == "x":
        y = y1 + annotation.offset if annotation.side == "start" else y2 - annotation.offset
        mid_x = (x1 + x2) / 2.0
        label_y = y - 0.4 * text_scale if annotation.side == "start" else y + 1.05 * text_scale
        return (
            f'<g id="{annotation_id}" class="measurement" data-target="{target_id}" data-axis="x">'
            f'<line x1="{_number(x1)}" y1="{_number(y)}" x2="{_number(x2)}" y2="{_number(y)}"/>'
            f'{_render_endcap(x1, y - tick, x1, y + tick)}'
            f'{_render_endcap(x2, y - tick, x2, y + tick)}'
            f'<text class="dimension-label" x="{_number(mid_x)}" y="{_number(label_y)}" '
            f'text-anchor="middle" data-distance-inches="{_number(x2 - x1)}">'
            f'{_measurement_text(x2 - x1, distance_unit)}</text></g>'
        )

    x = x1 + annotation.offset if annotation.side == "start" else x2 - annotation.offset
    mid_y = (y1 + y2) / 2.0
    label_dy = 0.4 * text_scale if annotation.side == "start" else -0.4 * text_scale
    return (
        f'<g id="{annotation_id}" class="measurement" data-target="{target_id}" data-axis="y">'
        f'<line x1="{_number(x)}" y1="{_number(y1)}" x2="{_number(x)}" y2="{_number(y2)}"/>'
        f'{_render_endcap(x - tick, y1, x + tick, y1)}'
        f'{_render_endcap(x - tick, y2, x + tick, y2)}'
        f'<text class="dimension-label" x="{_number(x)}" y="{_number(mid_y)}" '
        f'text-anchor="middle" transform="rotate(-90 {_number(x)} {_number(mid_y)})" '
        f'dy="{_number(label_dy)}" data-distance-inches="{_number(y2 - y1)}">'
        f'{_measurement_text(y2 - y1, distance_unit)}</text></g>'
    )


def _domination_console_centers(geometry: ScenarioGeometry) -> dict[str, MarkerElement]:
    """Return reviewed quadrant-center Consoles, never approximate other maps.

    The four source-defined scoring rectangles and Console IDs are present in
    every N5.3 Domination size. Only draw placement rulers when each physical
    Console is at the exact center of its matching Quadrant.
    """
    rectangles = {
        element.id: element
        for element in geometry.elements
        if isinstance(element, RectangleElement) and element.style == "scoring"
    }
    markers = {
        element.id: element
        for element in geometry.elements
        if isinstance(element, MarkerElement) and element.marker_type == "console"
    }
    if set(rectangles) != {f"quadrant-{index}" for index in range(1, 5)}:
        return {}
    if set(markers) != {f"console-q{index}" for index in range(1, 5)}:
        return {}
    for index in range(1, 5):
        bounds = _rectangle_bounds(geometry, rectangles[f"quadrant-{index}"])
        marker = markers[f"console-q{index}"]
        x = _resolved(geometry, marker.x, "x")
        y = _resolved(geometry, marker.y, "y")
        if abs(x - (bounds[0] + bounds[2]) / 2) > 0.000001:
            return {}
        if abs(y - (bounds[1] + bounds[3]) / 2) > 0.000001:
            return {}
    return markers


def _render_console_center_guides(
    geometry: ScenarioGeometry,
    marker: MarkerElement,
    text_scale: float,
    distance_unit: Literal["in", "cm"],
) -> str:
    """Measure to marker *centers*, not to physical marker boundaries."""
    x = _resolved(geometry, marker.x, "x")
    y = _resolved(geometry, marker.y, "y")
    horizontal_edge = "left" if x < geometry.table.width / 2 else "right"
    vertical_edge = "top" if y < geometry.table.height / 2 else "bottom"
    edge_x = 0.0 if horizontal_edge == "left" else geometry.table.width
    edge_y = 0.0 if vertical_edge == "top" else geometry.table.height
    name = escape(marker.id, quote=True)
    return (
        f'<g id="{name}-center-{horizontal_edge}" class="center-measurement" '
        f'data-target="{name}" data-edge="{horizontal_edge}" data-reference="center">'
        f'<line x1="{_number(edge_x)}" y1="{_number(y)}" '
        f'x2="{_number(x)}" y2="{_number(y)}"/>'
        f'<text class="dimension-label" x="{_number((x + edge_x) / 2)}" '
        f'y="{_number(y + 1.05 * text_scale)}" text-anchor="middle" '
        f'data-distance-inches="{_number(abs(x - edge_x))}">'
        f'{_measurement_text(abs(x - edge_x), distance_unit)}</text></g>\n'
        f'<g id="{name}-center-{vertical_edge}" class="center-measurement" '
        f'data-target="{name}" data-edge="{vertical_edge}" data-reference="center">'
        f'<line x1="{_number(x)}" y1="{_number(edge_y)}" '
        f'x2="{_number(x)}" y2="{_number(y)}"/>'
        f'<text class="dimension-label" x="{_number(x + 1.1 * text_scale)}" '
        f'y="{_number((y + edge_y) / 2)}" text-anchor="start" '
        f'data-distance-inches="{_number(abs(y - edge_y))}">'
        f'{_measurement_text(abs(y - edge_y), distance_unit)}</text></g>'
    )


def _validate_renderer_support(geometry: ScenarioGeometry) -> None:
    for element in geometry.elements:
        if element.style not in _RENDERABLE_ELEMENT_STYLES:
            raise ScenarioMapRenderError(
                "scenario SVG renderer v1 does not support element style "
                f"{element.style!r}"
            )
        if (
            isinstance(element, MarkerElement)
            and marker_diameter_mm(element) is None
            and element.marker_type != "tracking-beacon"
        ):
            raise ScenarioMapRenderError(
                "scenario SVG renderer v1 has no canonical marker metadata for "
                f"marker type {element.marker_type!r}"
            )


def render_scenario_map_svg(
    geometry: ScenarioGeometry, *, distance_unit: Literal["in", "cm"] = "in",
    theme: Literal["light", "dark"] = "light", palette: str = DEFAULT_PALETTE,
) -> str:
    """Render deterministic standalone SVG bytes from validated geometry."""

    if distance_unit not in {"in", "cm"}:
        raise ValueError("distance_unit must be in or cm")
    if theme not in {"light", "dark"}:
        raise ValueError("theme must be light or dark")
    if palette not in PALETTE_IDS:
        raise ValueError("unknown theme palette")
    _validate_renderer_support(geometry)
    width = _number(geometry.table.width)
    height = _number(geometry.table.height)
    title = escape(geometry.title)
    rectangles = {
        element.id: element
        for element in geometry.elements
        if isinstance(element, RectangleElement)
    }
    markers = {
        element.id: element
        for element in geometry.elements
        if isinstance(element, MarkerElement)
    }
    # Increase viewBox-space text on wider tables; at the same on-screen map width,
    # 48-inch maps should no longer render labels at half the size of 24-inch maps.
    text_scale = 1.0 + max(0.0, min(24.0, geometry.table.width - 24.0)) / 48.0
    # Validate all four symmetric quadrants, but display placement distances
    # for only their upper-left representative Console.
    center_consoles = _domination_console_centers(geometry)
    plague_rings = _plague_ring_markup(geometry)
    elements = "\n".join(
        (
            _render_console_center_guides(
                geometry, center_consoles[element.id], text_scale, distance_unit
            ) + "\n"
            if element.id == "console-q1" and element.id in center_consoles else ""
        ) + (
            plague_rings[element.id] if element.id in plague_rings
            else _render_element(geometry, element)
        )
        for element in geometry.elements
    )
    if elements:
        elements += "\n"
    annotations = "\n".join(
        _render_annotation(geometry, annotation, rectangles, markers, text_scale, distance_unit)
        for annotation in geometry.annotations
        if not (
            center_consoles
            and isinstance(annotation, AreaSizeAnnotation)
            and annotation.target in {f"quadrant-{index}" for index in range(1, 5)}
        )
    )
    if annotations:
        annotations += "\n"
    styles = {element.style for element in geometry.elements}
    has_exclusion = "exclusion" in styles
    has_wide_gate_room = "wide-gate-room" in styles or any(
        isinstance(element, RectangleElement)
        and element.id in {"server-room", "launching-tower"}
        and element.style == "no-deploy"
        for element in geometry.elements
    )
    has_special_zones = bool(styles & {"influence", "sector", "sector-center", "narrow-gate-room"})
    has_plague = bool(styles & {"plague-round-1", "plague-round-2", "plague-round-3"})
    has_heating_units = any(
        isinstance(element, MarkerElement) and element.marker_type == "heating-unit"
        for element in geometry.elements
    )
    has_rulers = any(isinstance(a, RulerAnnotation) for a in geometry.annotations)
    has_tracking_beacon = any(
        isinstance(element, MarkerElement) and element.marker_type == "tracking-beacon"
        for element in geometry.elements
    )
    has_civilians = any(
        isinstance(element, MarkerElement) and element.marker_type == "civilian"
        for element in geometry.elements
    )
    has_beacons = any(
        isinstance(element, MarkerElement) and element.marker_type == "beacon"
        for element in geometry.elements
    )
    has_akial_antenna = any(
        isinstance(element, MarkerElement)
        and element.id in {"akial-antenna", "inhibitor-antenna"}
        for element in geometry.elements
    )
    has_defensive_turret = any(
        isinstance(element, MarkerElement) and element.marker_type == "defensive-turret"
        for element in geometry.elements
    )
    has_tech_coffin = any(
        isinstance(element, MarkerElement) and element.marker_type == "tech-coffin"
        for element in geometry.elements
    )
    has_prototype_panoply = any(
        isinstance(element, MarkerElement)
        and element.marker_type in {"prototype", "panoply"}
        for element in geometry.elements
    )
    extra_style = (
        (_NO_DEPLOY_CSS if styles & {"no-deploy", "wide-gate-room"} else "")
        + (_WIDE_GATE_CSS if has_wide_gate_room else "")
        + (_EXCLUSION_CSS if has_exclusion else "")
        + (_SPECIAL_ZONE_CSS if has_special_zones else "")
        + (_ANTENNA_TECH_MARKER_CSS if has_tech_coffin or has_akial_antenna else "")
        + (_BEACON_MARKER_CSS if has_beacons else "")
        + (_TRACKING_BEACON_CSS if has_tracking_beacon else "")
        + (_EVACUATION_MARKER_CSS if has_civilians else "")
        + (_PROTOTYPE_PANOPLY_CSS if has_prototype_panoply else "")
        + (_DEFENSIVE_TURRET_CSS if has_defensive_turret else "")
        + (_RULER_CSS if has_rulers else "")
        + (_NARROW_GATE_CSS if "narrow-gate-room" in styles else "")
        + (_PLAGUE_CSS if has_plague else "")
        + (_HEATING_UNIT_CSS if has_heating_units else "")
        + (
            f'.label[id^="server-a-"],.label[id^="server-b-"]'
            f'{{font-size:{_number(.95 * text_scale)}px}}\n'
            if any(element.id == "server-a-a-label" for element in geometry.elements) else ""
        )
    )
    defs = _EXCLUSION_DEFS if has_exclusion else ""
    # Resolve CSS variables before serialization: standalone SVG renderers may
    # support ordinary SVG styles without supporting CSS custom properties.
    theme_style = (
        f"--scenario-map-label-size:{_number(1.4 * text_scale)}px;"
        f"--scenario-map-measure-size:{_number(1.1 * text_scale)}px;"
        f"{_theme_style(theme, palette)}"
    )
    tokens = {name: value for entry in theme_style.split(";")
              for name, _, value in (entry.partition(":"),)}

    def resolve_variables(markup: str) -> str:
        return re.sub(
            r"var\((--[a-z-]+),([^)]*)\)",
            lambda match: tokens[match[1]],
            markup,
        )

    return (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" '
        f'role="img" aria-labelledby="map-title" data-unit="in" '
        f'data-distance-unit="{distance_unit}" data-theme="{theme}" '
        f'style="{theme_style}">\n'
        f'<title id="map-title">{title}</title>\n'
        f'<style>{resolve_variables(_STYLE_CSS + extra_style)}</style>\n'
        f'{resolve_variables(defs)}'
        f'<rect class="table" x="0" y="0" width="{width}" height="{height}"/>\n'
        f"{elements}"
        f"{annotations}"
        '</svg>\n'
    )
