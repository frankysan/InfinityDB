"""Validated semantic geometry for Infinity scenario maps."""

from __future__ import annotations

import math
import re
from dataclasses import dataclass
from typing import Any, Literal, TypeAlias

from infinity_db.template_dimensions import (
    CIRCULAR_TEMPLATE_DIAMETER_CM as CIRCULAR_TEMPLATE_DIAMETER_CM,
)
from infinity_db.template_dimensions import (
    CIRCULAR_TEMPLATE_RADIUS_INCHES,
    CIRCULAR_TEMPLATE_REF,
)

SCENARIO_GEOMETRY_FORMAT = "InfinityDB scenario geometry"
SCENARIO_GEOMETRY_VERSION = 1

_MM_PER_INCH = 25.4

# ITS 17 V0.2 p. 13 and ITS 18 2026.09.11 p. 18 define these
# token diameters. Civilian markers use the 25 mm Civilian/CivEvac
# footprint. Tracking Beacon has no global diameter because ITS 18 conflicts;
# ITS 17 B-Pong supplies its reviewed 25 mm diameter in geometry.
_CANONICAL_MARKER_DIAMETER_MM_BY_TYPE = {
    "console": 40.0,
    "beacon": 25.0,
    "supply-box": 25.0,
    "antenna": 40.0,
    "tech-coffin": 40.0,
    "hyperthermal-tech": 25.0,
    "prototype": 40.0,
    "panoply": 40.0,
    "objective": 40.0,
    "heating-unit": 40.0,  # ITS 16 Objective Token (p. 9).
    "player-a-b": 25.0,
    "data-pack": 25.0,
    "defensive-turret": 25.0,
    "civevac": 25.0,
    "civilian": 25.0,
}

_ELEMENT_ID_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")


class ScenarioGeometryError(ValueError):
    """Raised when scenario geometry does not satisfy the versioned contract."""


@dataclass(frozen=True, slots=True)
class AnchorCoordinate:
    """One table-relative coordinate on a single axis."""

    anchor: str
    offset: float = 0.0


Coordinate: TypeAlias = float | AnchorCoordinate


@dataclass(frozen=True, slots=True)
class ScenarioTable:
    """Physical table dimensions in canonical inches."""

    width: float
    height: float


@dataclass(frozen=True, slots=True)
class RectangleElement:
    id: str
    style: str
    x1: Coordinate
    y1: Coordinate
    x2: Coordinate
    y2: Coordinate


@dataclass(frozen=True, slots=True)
class LineElement:
    id: str
    style: str
    x1: Coordinate
    y1: Coordinate
    x2: Coordinate
    y2: Coordinate


@dataclass(frozen=True, slots=True)
class CircleRegionElement:
    id: str
    style: str
    x: Coordinate
    y: Coordinate
    radius: float


@dataclass(frozen=True, slots=True)
class QuarterCircleElement:
    id: str
    style: str
    corner: Literal["top-left", "top-right", "bottom-left", "bottom-right"]
    radius: float


@dataclass(frozen=True, slots=True)
class MarkerElement:
    id: str
    style: str
    marker_type: str
    x: Coordinate
    y: Coordinate
    diameter_mm: float | None = None


@dataclass(frozen=True, slots=True)
class LabelElement:
    id: str
    style: str
    x: Coordinate
    y: Coordinate
    text: str
    align: Literal["start", "middle", "end"]


ScenarioElement: TypeAlias = (
    RectangleElement | LineElement | CircleRegionElement | QuarterCircleElement
    | MarkerElement | LabelElement
)


@dataclass(frozen=True, slots=True)
class DimensionAnnotation:
    """Derived width/height measurement for a rectangle element."""

    id: str
    target: str
    axis: Literal["x", "y"]
    side: Literal["start", "end"]
    offset: float


@dataclass(frozen=True, slots=True)
class AreaSizeAnnotation:
    """Derived width × height label for a rectangle element."""

    id: str
    target: str


@dataclass(frozen=True, slots=True)
class RulerAnnotation:
    """Source-pinned distance between two table positions, with a display offset."""

    id: str
    x1: Coordinate
    y1: Coordinate
    x2: Coordinate
    y2: Coordinate
    offset: float


@dataclass(frozen=True, slots=True)
class ElementEdgeDistanceAnnotation:
    """Derived clearance from an element boundary to one table edge."""

    id: str
    target: str
    edge: Literal["left", "right", "top", "bottom"]
    offset: float


ScenarioAnnotation: TypeAlias = (
    DimensionAnnotation | AreaSizeAnnotation | ElementEdgeDistanceAnnotation
    | RulerAnnotation
)


@dataclass(frozen=True, slots=True)
class ScenarioGeometry:
    """One validated scenario-map geometry definition."""

    title: str
    table: ScenarioTable
    elements: tuple[ScenarioElement, ...]
    annotations: tuple[ScenarioAnnotation, ...]


def marker_diameter_mm(marker: str | MarkerElement) -> float | None:
    """Resolve the reviewed instance diameter, falling back to canonical type metadata."""

    if isinstance(marker, MarkerElement):
        if marker.diameter_mm is not None:
            return marker.diameter_mm
        marker = marker.marker_type
    return _CANONICAL_MARKER_DIAMETER_MM_BY_TYPE.get(marker)


def marker_radius_inches(marker: str | MarkerElement) -> float | None:
    """Return the physical radius in geometry units for a known marker."""

    diameter_mm = marker_diameter_mm(marker)
    if diameter_mm is None:
        return None
    return diameter_mm / _MM_PER_INCH / 2.0


def _object(value: Any, context: str) -> dict[str, Any]:
    if not isinstance(value, dict):
        raise ScenarioGeometryError(f"{context} must be an object")
    return value


def _only_keys(
    value: dict[str, Any], required: set[str], optional: set[str], context: str
) -> None:
    keys = set(value)
    missing = required - keys
    extra = keys - required - optional
    if missing:
        raise ScenarioGeometryError(
            f"{context} is missing required field(s): {', '.join(sorted(missing))}"
        )
    if extra:
        raise ScenarioGeometryError(
            f"{context} contains unsupported field(s): {', '.join(sorted(extra))}"
        )


def _finite_number(value: Any, context: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ScenarioGeometryError(f"{context} must be a finite number")
    number = float(value)
    if not math.isfinite(number):
        raise ScenarioGeometryError(f"{context} must be a finite number")
    return number


def _positive_number(value: Any, context: str) -> float:
    number = _finite_number(value, context)
    if number <= 0:
        raise ScenarioGeometryError(f"{context} must be greater than zero")
    return number


def _non_empty_string(value: Any, context: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ScenarioGeometryError(f"{context} must be a non-empty string")
    if value != value.strip():
        raise ScenarioGeometryError(f"{context} must not have surrounding whitespace")
    return value


def _element_id(value: Any, context: str) -> str:
    element_id = _non_empty_string(value, context)
    if _ELEMENT_ID_RE.fullmatch(element_id) is None:
        raise ScenarioGeometryError(
            f"{context} must use lowercase kebab-case ASCII identity"
        )
    return element_id


def _style(value: Any, context: str) -> str:
    """Validate a semantic presentation-role identity without fixing renderer support."""

    return _element_id(value, context)


def _coordinate(value: Any, axis: Literal["x", "y"], context: str) -> Coordinate:
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        return _finite_number(value, context)

    raw = _object(value, context)
    _only_keys(raw, {"anchor"}, {"offset"}, context)
    anchor = _non_empty_string(raw.get("anchor"), f"{context}.anchor")
    allowed = {"left", "center", "right"} if axis == "x" else {"top", "center", "bottom"}
    if anchor not in allowed:
        raise ScenarioGeometryError(
            f"{context}.anchor must be one of {sorted(allowed)} for the {axis}-axis"
        )
    offset = _finite_number(raw.get("offset", 0), f"{context}.offset")
    return AnchorCoordinate(anchor=anchor, offset=offset)


def _parse_element(value: Any, index: int) -> ScenarioElement:
    context = f"scenario geometry.elements[{index}]"
    raw = _object(value, context)
    kind = _non_empty_string(raw.get("kind"), f"{context}.kind")
    common_required = {"id", "kind", "style"}

    if kind == "rectangle":
        required = common_required | {"x1", "y1", "x2", "y2"}
        _only_keys(raw, required, set(), context)
        return RectangleElement(
            id=_element_id(raw.get("id"), f"{context}.id"),
            style=_style(raw.get("style"), f"{context}.style"),
            x1=_coordinate(raw.get("x1"), "x", f"{context}.x1"),
            y1=_coordinate(raw.get("y1"), "y", f"{context}.y1"),
            x2=_coordinate(raw.get("x2"), "x", f"{context}.x2"),
            y2=_coordinate(raw.get("y2"), "y", f"{context}.y2"),
        )

    if kind == "line":
        required = common_required | {"x1", "y1", "x2", "y2"}
        _only_keys(raw, required, set(), context)
        return LineElement(
            id=_element_id(raw.get("id"), f"{context}.id"),
            style=_style(raw.get("style"), f"{context}.style"),
            x1=_coordinate(raw.get("x1"), "x", f"{context}.x1"),
            y1=_coordinate(raw.get("y1"), "y", f"{context}.y1"),
            x2=_coordinate(raw.get("x2"), "x", f"{context}.x2"),
            y2=_coordinate(raw.get("y2"), "y", f"{context}.y2"),
        )

    if kind == "circle":
        _only_keys(raw, common_required | {"x", "y", "radius"}, set(), context)
        return CircleRegionElement(
            id=_element_id(raw["id"], f"{context}.id"),
            style=_style(raw["style"], f"{context}.style"),
            x=_coordinate(raw["x"], "x", f"{context}.x"),
            y=_coordinate(raw["y"], "y", f"{context}.y"),
            radius=(
                CIRCULAR_TEMPLATE_RADIUS_INCHES
                if raw["radius"] == CIRCULAR_TEMPLATE_REF
                else _positive_number(raw["radius"], f"{context}.radius")
            ),
        )

    if kind == "quarter-circle":
        _only_keys(raw, common_required | {"corner", "radius"}, set(), context)
        corner = raw["corner"]
        if corner not in {"top-left", "top-right", "bottom-left", "bottom-right"}:
            raise ScenarioGeometryError(f"{context}.corner is not a table corner")
        return QuarterCircleElement(
            id=_element_id(raw["id"], f"{context}.id"),
            style=_style(raw["style"], f"{context}.style"),
            corner=corner,
            radius=_positive_number(raw["radius"], f"{context}.radius"),
        )

    if kind == "marker":
        required = common_required | {"markerType", "x", "y"}
        _only_keys(raw, required, {"diameterMm"}, context)
        marker_type = _element_id(raw.get("markerType"), f"{context}.markerType")
        diameter = None
        if "diameterMm" in raw:
            diameter = _positive_number(raw["diameterMm"], f"{context}.diameterMm")
            if marker_type != "tracking-beacon" or diameter != 25:
                raise ScenarioGeometryError(
                    f"{context}.diameterMm must describe a reviewed Tracking Beacon footprint"
                )
        return MarkerElement(
            id=_element_id(raw.get("id"), f"{context}.id"),
            style=_style(raw.get("style"), f"{context}.style"),
            marker_type=marker_type,
            x=_coordinate(raw.get("x"), "x", f"{context}.x"),
            y=_coordinate(raw.get("y"), "y", f"{context}.y"),
            diameter_mm=diameter,
        )

    if kind == "label":
        required = common_required | {"x", "y", "text"}
        _only_keys(raw, required, {"align"}, context)
        align = raw.get("align", "middle")
        if align not in {"start", "middle", "end"}:
            raise ScenarioGeometryError(
                f"{context}.align must be one of ['end', 'middle', 'start']"
            )
        return LabelElement(
            id=_element_id(raw.get("id"), f"{context}.id"),
            style=_style(raw.get("style"), f"{context}.style"),
            x=_coordinate(raw.get("x"), "x", f"{context}.x"),
            y=_coordinate(raw.get("y"), "y", f"{context}.y"),
            text=_non_empty_string(raw.get("text"), f"{context}.text"),
            align=align,
        )

    raise ScenarioGeometryError(
        f"{context}.kind must be one of "
        "['circle', 'label', 'line', 'marker', 'quarter-circle', 'rectangle']"
    )


def _parse_annotation(value: Any, index: int) -> ScenarioAnnotation:
    context = f"scenario geometry.annotations[{index}]"
    raw = _object(value, context)
    kind = _non_empty_string(raw.get("kind"), f"{context}.kind")

    if kind == "dimension":
        _only_keys(raw, {"id", "kind", "target", "axis", "side"}, {"offset"}, context)
        axis = raw.get("axis")
        if axis not in {"x", "y"}:
            raise ScenarioGeometryError(f"{context}.axis must be one of ['x', 'y']")
        side = raw.get("side")
        if side not in {"start", "end"}:
            raise ScenarioGeometryError(
                f"{context}.side must be one of ['end', 'start']"
            )
        offset = _finite_number(raw.get("offset", 0.75), f"{context}.offset")
        if offset < 0:
            raise ScenarioGeometryError(f"{context}.offset must be zero or greater")
        return DimensionAnnotation(
            id=_element_id(raw.get("id"), f"{context}.id"),
            target=_element_id(raw.get("target"), f"{context}.target"),
            axis=axis,
            side=side,
            offset=offset,
        )

    if kind == "ruler":
        _only_keys(raw, {"id", "kind", "x1", "y1", "x2", "y2"}, {"offset"}, context)
        return RulerAnnotation(
            id=_element_id(raw["id"], f"{context}.id"),
            x1=_coordinate(raw["x1"], "x", f"{context}.x1"),
            y1=_coordinate(raw["y1"], "y", f"{context}.y1"),
            x2=_coordinate(raw["x2"], "x", f"{context}.x2"),
            y2=_coordinate(raw["y2"], "y", f"{context}.y2"),
            offset=_finite_number(raw.get("offset", 0), f"{context}.offset"),
        )

    if kind == "area-size":
        _only_keys(raw, {"id", "kind", "target"}, set(), context)
        return AreaSizeAnnotation(
            id=_element_id(raw.get("id"), f"{context}.id"),
            target=_element_id(raw.get("target"), f"{context}.target"),
        )

    if kind == "element-edge-distance":
        _only_keys(raw, {"id", "kind", "target", "edge"}, {"offset"}, context)
        edge = raw.get("edge")
        if edge not in {"left", "right", "top", "bottom"}:
            raise ScenarioGeometryError(
                f"{context}.edge must be one of ['bottom', 'left', 'right', 'top']"
            )
        return ElementEdgeDistanceAnnotation(
            id=_element_id(raw.get("id"), f"{context}.id"),
            target=_element_id(raw.get("target"), f"{context}.target"),
            edge=edge,
            offset=_finite_number(raw.get("offset", 0), f"{context}.offset"),
        )

    raise ScenarioGeometryError(
        f"{context}.kind must be one of "
        "['area-size', 'dimension', 'element-edge-distance', 'ruler']"
    )


def resolve_coordinate(
    coordinate: Coordinate, *, axis: Literal["x", "y"], table: ScenarioTable
) -> float:
    """Resolve one absolute or table-relative coordinate to canonical inches."""

    if not isinstance(coordinate, AnchorCoordinate):
        return float(coordinate)

    limit = table.width if axis == "x" else table.height
    if coordinate.anchor in {"left", "top"}:
        base = 0.0
    elif coordinate.anchor == "center":
        base = limit / 2.0
    else:
        base = limit
    return base + coordinate.offset


def element_bounds(
    element: RectangleElement | MarkerElement, *, table: ScenarioTable
) -> tuple[float, float, float, float]:
    """Resolve the physical bounds of an element in canonical table inches."""

    if isinstance(element, RectangleElement):
        return (
            resolve_coordinate(element.x1, axis="x", table=table),
            resolve_coordinate(element.y1, axis="y", table=table),
            resolve_coordinate(element.x2, axis="x", table=table),
            resolve_coordinate(element.y2, axis="y", table=table),
        )

    radius = marker_radius_inches(element)
    if radius is None:
        raise ScenarioGeometryError(
            "element boundary distance requires canonical marker metadata for "
            f"marker type {element.marker_type!r}"
        )
    x = resolve_coordinate(element.x, axis="x", table=table)
    y = resolve_coordinate(element.y, axis="y", table=table)
    return x - radius, y - radius, x + radius, y + radius


def element_edge_distance_to_table(
    element: RectangleElement | MarkerElement,
    *,
    edge: Literal["left", "right", "top", "bottom"],
    table: ScenarioTable,
) -> float:
    """Return edge-to-edge clearance from an element to the selected table edge."""

    x1, y1, x2, y2 = element_bounds(element, table=table)
    if edge == "left":
        return x1
    if edge == "right":
        return table.width - x2
    if edge == "top":
        return y1
    return table.height - y2


def _validate_resolved_geometry(geometry: ScenarioGeometry) -> None:
    table = geometry.table

    def resolved(coordinate: Coordinate, axis: Literal["x", "y"], context: str) -> float:
        value = resolve_coordinate(coordinate, axis=axis, table=table)
        limit = table.width if axis == "x" else table.height
        if value < 0 or value > limit:
            raise ScenarioGeometryError(
                f"{context} resolves to {value:g} in outside table {axis}-range 0..{limit:g}"
            )
        return value

    for element in geometry.elements:
        context = f"scenario geometry element {element.id!r}"
        if isinstance(element, (RectangleElement, LineElement)):
            x1 = resolved(element.x1, "x", f"{context}.x1")
            y1 = resolved(element.y1, "y", f"{context}.y1")
            x2 = resolved(element.x2, "x", f"{context}.x2")
            y2 = resolved(element.y2, "y", f"{context}.y2")
            if isinstance(element, RectangleElement) and (x2 <= x1 or y2 <= y1):
                raise ScenarioGeometryError(
                    f"{context} rectangle must resolve to positive width and height"
                )
        elif isinstance(element, CircleRegionElement):
            x = resolved(element.x, "x", f"{context}.x")
            y = resolved(element.y, "y", f"{context}.y")
            if (
                x - element.radius < 0 or x + element.radius > table.width
                or y - element.radius < 0 or y + element.radius > table.height
            ):
                raise ScenarioGeometryError(f"{context} circular region extends outside table")
        elif isinstance(element, QuarterCircleElement):
            if element.radius > min(table.width, table.height):
                raise ScenarioGeometryError(f"{context} quarter-circle extends outside table")
        elif isinstance(element, MarkerElement):
            resolved(element.x, "x", f"{context}.x")
            resolved(element.y, "y", f"{context}.y")
            radius = marker_radius_inches(element)
            if radius is not None:
                x1, y1, x2, y2 = element_bounds(element, table=table)
                if x1 < 0 or y1 < 0 or x2 > table.width or y2 > table.height:
                    raise ScenarioGeometryError(
                        f"{context} physical marker boundary resolves outside the table"
                    )
        else:
            resolved(element.x, "x", f"{context}.x")
            resolved(element.y, "y", f"{context}.y")

    elements_by_id = {element.id: element for element in geometry.elements}
    for annotation in geometry.annotations:
        context = f"scenario geometry annotation {annotation.id!r}"
        if isinstance(annotation, RulerAnnotation):
            x1 = resolved(annotation.x1, "x", f"{context}.x1")
            y1 = resolved(annotation.y1, "y", f"{context}.y1")
            x2 = resolved(annotation.x2, "x", f"{context}.x2")
            y2 = resolved(annotation.y2, "y", f"{context}.y2")
            dx, dy = x2 - x1, y2 - y1
            length = math.hypot(dx, dy)
            if length < 0.000001:
                raise ScenarioGeometryError(f"{context} ruler requires distinct endpoints")
            nx, ny = -dy / length, dx / length
            for x, y in ((x1, y1), (x2, y2)):
                if not (0 <= x + annotation.offset * nx <= table.width
                        and 0 <= y + annotation.offset * ny <= table.height):
                    raise ScenarioGeometryError(
                        f"{context} ruler offset moves a measured endpoint outside table"
                    )
            continue
        target = elements_by_id.get(annotation.target)
        if target is None:
            raise ScenarioGeometryError(
                f"{context}.target references unknown element {annotation.target!r}"
            )
        if isinstance(annotation, ElementEdgeDistanceAnnotation):
            if not isinstance(target, (MarkerElement, RectangleElement)):
                raise ScenarioGeometryError(
                    f"{context}.target must reference a marker or rectangle element"
                )
            x1, y1, x2, y2 = element_bounds(target, table=table)
            element_edge_distance_to_table(target, edge=annotation.edge, table=table)
            cross_position = (
                ((y1 + y2) / 2.0) + annotation.offset
                if annotation.edge in {"left", "right"}
                else ((x1 + x2) / 2.0) + annotation.offset
            )
            cross_limit = (
                table.height if annotation.edge in {"left", "right"} else table.width
            )
            if cross_position < 0 or cross_position > cross_limit:
                raise ScenarioGeometryError(
                    f"{context}.offset places the dimension outside the table"
                )
            continue

        if not isinstance(target, RectangleElement):
            raise ScenarioGeometryError(
                f"{context}.target must reference a rectangle element"
            )
        x1 = resolve_coordinate(target.x1, axis="x", table=table)
        y1 = resolve_coordinate(target.y1, axis="y", table=table)
        x2 = resolve_coordinate(target.x2, axis="x", table=table)
        y2 = resolve_coordinate(target.y2, axis="y", table=table)
        if isinstance(annotation, DimensionAnnotation):
            cross_size = (y2 - y1) if annotation.axis == "x" else (x2 - x1)
            if annotation.offset * 2 > cross_size:
                raise ScenarioGeometryError(
                    f"{context}.offset is too large for target {annotation.target!r}"
                )


def parse_scenario_geometry(document: Any) -> ScenarioGeometry:
    """Validate and compile one scenario geometry v1 document."""

    root = _object(document, "scenario geometry")
    _only_keys(
        root,
        {"format", "formatVersion", "title", "table", "elements"},
        {"annotations"},
        "scenario geometry",
    )
    if root.get("format") != SCENARIO_GEOMETRY_FORMAT:
        raise ScenarioGeometryError(
            f"scenario geometry.format must be {SCENARIO_GEOMETRY_FORMAT!r}"
        )
    if root.get("formatVersion") != SCENARIO_GEOMETRY_VERSION:
        raise ScenarioGeometryError(
            f"scenario geometry.formatVersion must be {SCENARIO_GEOMETRY_VERSION}"
        )

    table_raw = _object(root.get("table"), "scenario geometry.table")
    _only_keys(table_raw, {"width", "height", "unit"}, set(), "scenario geometry.table")
    if table_raw.get("unit") != "in":
        raise ScenarioGeometryError("scenario geometry.table.unit must be 'in'")
    table = ScenarioTable(
        width=_positive_number(table_raw.get("width"), "scenario geometry.table.width"),
        height=_positive_number(table_raw.get("height"), "scenario geometry.table.height"),
    )

    elements_raw = root.get("elements")
    if not isinstance(elements_raw, list):
        raise ScenarioGeometryError("scenario geometry.elements must be an array")
    elements = tuple(_parse_element(value, index) for index, value in enumerate(elements_raw))
    ids = [element.id for element in elements]
    if len(set(ids)) != len(ids):
        duplicates = sorted({value for value in ids if ids.count(value) > 1})
        raise ScenarioGeometryError(
            "scenario geometry.elements contains duplicate id(s): " + ", ".join(duplicates)
        )

    annotations_raw = root.get("annotations", [])
    if not isinstance(annotations_raw, list):
        raise ScenarioGeometryError("scenario geometry.annotations must be an array")
    annotations = tuple(
        _parse_annotation(value, index) for index, value in enumerate(annotations_raw)
    )
    all_ids = ids + [annotation.id for annotation in annotations]
    if len(set(all_ids)) != len(all_ids):
        duplicates = sorted({value for value in all_ids if all_ids.count(value) > 1})
        raise ScenarioGeometryError(
            "scenario geometry contains duplicate id(s): " + ", ".join(duplicates)
        )

    geometry = ScenarioGeometry(
        title=_non_empty_string(root.get("title"), "scenario geometry.title"),
        table=table,
        elements=elements,
        annotations=annotations,
    )
    _validate_resolved_geometry(geometry)
    return geometry
