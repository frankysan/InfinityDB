"""Validated maintained scenario definitions that own scenario geometry."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from .domain_slugs import require_domain_slug, validate_typed_domain_id
from .scenario_components import compose_scenario_record, scenario_typed_id
from .scenario_geometry import ScenarioGeometry, parse_scenario_geometry
from .scenario_mission import ScenarioMission, parse_scenario_mission

SCENARIO_DEFINITION_VERSION = 1


class ScenarioDefinitionError(ValueError):
    """Raised when maintained scenario facts do not satisfy the typed contract."""


@dataclass(frozen=True, slots=True)
class ScenarioConfiguration:
    """One geometry-bearing configuration selected by Army Points or fixed setup."""

    id: str
    army_points: tuple[int, ...]
    geometry: ScenarioGeometry
    fixed: bool = False


@dataclass(frozen=True, slots=True)
class ScenarioDefinition:
    """One maintained scenario definition compiled from a curated scenario record."""

    id: str
    name: str
    configurations: tuple[ScenarioConfiguration, ...]
    mission: ScenarioMission | None = None


def _object(value: Any, context: str) -> dict[str, Any]:
    if not isinstance(value, dict):
        raise ScenarioDefinitionError(f"{context} must be an object")
    return value


def _only_keys(value: dict[str, Any], required: set[str], optional: set[str], context: str) -> None:
    keys = set(value)
    missing = required - keys
    extra = keys - required - optional
    if missing:
        raise ScenarioDefinitionError(
            f"{context} is missing required field(s): {', '.join(sorted(missing))}"
        )
    if extra:
        raise ScenarioDefinitionError(
            f"{context} contains unsupported field(s): {', '.join(sorted(extra))}"
        )


def _positive_int(value: Any, context: str) -> int:
    if type(value) is not int or value <= 0:
        raise ScenarioDefinitionError(f"{context} must be a positive integer")
    return value


def parse_scenario_definition_record(
    record: Any, *, definitions: dict[str, Any] | None = None
) -> ScenarioDefinition:
    """Validate the typed v1 facts of one curated scenario definition record."""

    root = _object(record, "scenario record")
    if isinstance(root.get("facts"), dict) and root["facts"].get("definitionVersion") == 1 and (
        definitions is not None
        and (
            any("skillDefinition" in rule
                for rule in root["facts"].get("mission", {}).get("rules", []))
            or any(
                isinstance(item, dict) and "ref" in item
                for field in ("objectives", "endConditions")
                if isinstance(root["facts"].get("mission", {}).get(field), list)
                for item in root["facts"]["mission"][field]
            )
        )
    ):
        try:
            root = compose_scenario_record(root, definitions)
        except ValueError as exc:
            raise ScenarioDefinitionError(str(exc)) from exc
    if isinstance(root.get("facts"), dict) and root["facts"].get("definitionVersion") == 2:
        if type(root["facts"]["definitionVersion"]) is not int or definitions is None:
            raise ScenarioDefinitionError(
                "Scenario definition v2 requires its definition collection"
            )
        try:
            root = compose_scenario_record(root, definitions)
        except ValueError as exc:
            raise ScenarioDefinitionError(str(exc)) from exc
    if root.get("kind") != "scenario":
        raise ScenarioDefinitionError("scenario record.kind must be 'scenario'")

    scenario_id = root.get("id")
    try:
        validate_typed_domain_id(
            scenario_id, expected_domain="scenario", context="scenario record.id"
        )
    except ValueError as exc:
        raise ScenarioDefinitionError(str(exc)) from exc
    assert isinstance(scenario_id, str)

    name = root.get("name")
    if not isinstance(name, str) or not name.strip() or name != name.strip():
        raise ScenarioDefinitionError("scenario record.name must be a non-empty trimmed string")

    facts = _object(root.get("facts"), "scenario record.facts")
    _only_keys(
        facts,
        {"definitionVersion", "configurations"},
        {"relatedCategories", "mission", "componentSources", "playRequirements", "eventContext"},
        "scenario record.facts",
    )
    if (
        type(facts.get("definitionVersion")) is not int
        or facts["definitionVersion"] != SCENARIO_DEFINITION_VERSION
    ):
        raise ScenarioDefinitionError(
            f"scenario record.facts.definitionVersion must be {SCENARIO_DEFINITION_VERSION}"
        )

    if "playRequirements" in facts:
        context = "scenario record.facts.playRequirements"
        requirements = _object(facts["playRequirements"], context)
        _only_keys(
            requirements,
            {"classifiedObjectives", "tacticalObjectives", "hvts"},
            {
                "sharedClassifiedObjectivesPerRound",
                "sharedClassifiedObjectives",
                "sharedClassifiedObjectivesPool",
            },
            context,
        )
        for key, count in requirements.items():
            if type(count) is not int or count < 0:
                raise ScenarioDefinitionError(f"{context}.{key} must be a non-negative integer")

    if "eventContext" in facts:
        context = "scenario record.facts.eventContext"
        event = _object(facts["eventContext"], context)
        _only_keys(event, {"reinforcements"}, {"tacticalSupportOptions"}, context)
        suitability = _object(event["reinforcements"], f"{context}.reinforcements")
        _only_keys(suitability, {"en", "es"}, set(), f"{context}.reinforcements")
        for value in suitability.values():
            if value not in ("suitable", "not-suitable", "not-declared"):
                raise ScenarioDefinitionError(f"{context}: invalid Reinforcements declaration")
        if "tacticalSupportOptions" in event:
            count = event["tacticalSupportOptions"]
            if type(count) is not int or count < 0:
                raise ScenarioDefinitionError(f"{context}: invalid Tactical Support count")

    raw_configurations = facts.get("configurations")
    if not isinstance(raw_configurations, list) or not raw_configurations:
        raise ScenarioDefinitionError(
            "scenario record.facts.configurations must be a non-empty array"
        )

    seen_ids: set[str] = set()
    seen_army_points: set[int] = set()
    configurations: list[ScenarioConfiguration] = []
    for index, value in enumerate(raw_configurations):
        context = f"scenario record.facts.configurations[{index}]"
        raw = _object(value, context)
        _only_keys(raw, {"id", "geometry"}, {"armyPoints", "selection"}, context)
        fixed = raw.get("selection") == "fixed"
        if "selection" in raw and not fixed:
            raise ScenarioDefinitionError(f"{context}.selection must be 'fixed'")
        if fixed and ("armyPoints" in raw or len(raw_configurations) != 1):
            raise ScenarioDefinitionError(
                f"{context}: a fixed configuration must stand alone without Army Points"
            )

        try:
            config_id = require_domain_slug(raw.get("id"), context=f"{context}.id")
        except ValueError as exc:
            raise ScenarioDefinitionError(str(exc)) from exc
        if config_id in seen_ids:
            raise ScenarioDefinitionError(f"{context}.id duplicates {config_id!r}")
        seen_ids.add(config_id)

        raw_points = [] if fixed else raw.get("armyPoints")
        if not isinstance(raw_points, list) or (not fixed and not raw_points):
            raise ScenarioDefinitionError(f"{context}.armyPoints must be a non-empty array")
        army_points = tuple(
            _positive_int(point, f"{context}.armyPoints[{point_index}]")
            for point_index, point in enumerate(raw_points)
        )
        if len(set(army_points)) != len(army_points):
            raise ScenarioDefinitionError(f"{context}.armyPoints must not contain duplicates")
        duplicate_points = seen_army_points.intersection(army_points)
        if duplicate_points:
            duplicates = ", ".join(str(point) for point in sorted(duplicate_points))
            raise ScenarioDefinitionError(
                f"{context}.armyPoints overlaps another configuration: {duplicates}"
            )
        seen_army_points.update(army_points)

        try:
            geometry = parse_scenario_geometry(raw.get("geometry"))
        except ValueError as exc:
            raise ScenarioDefinitionError(f"{context}.geometry: {exc}") from exc
        if geometry.title != name:
            raise ScenarioDefinitionError(
                f"{context}.geometry.title must match scenario record.name {name!r}"
            )
        configurations.append(
            ScenarioConfiguration(
                id=config_id,
                army_points=army_points,
                geometry=geometry,
                fixed=fixed,
            )
        )

    mission = None
    if "mission" in facts:
        try:
            mission = parse_scenario_mission(facts["mission"], tuple(configurations))
            if mission.local_profiles:
                pins = {
                    (citation.get("sourceId"), citation.get("page"))
                    for citation in root.get("citations", [])
                    if isinstance(citation, dict)
                }
                for profile in mission.local_profiles:
                    if not set(profile.citations).issubset(pins):
                        raise ScenarioDefinitionError(
                            f"Scenario profile {profile.id!r} cites outside its mission source"
                        )
        except ValueError as exc:
            raise ScenarioDefinitionError(str(exc)) from exc

    return ScenarioDefinition(
        id=scenario_id,
        name=name,
        configurations=tuple(configurations),
        mission=mission,
    )


def scenario_definition_from_curated_document(
    document: Any, scenario_id: str
) -> ScenarioDefinition:
    """Resolve one maintained scenario definition from a validated curated document."""

    scenario_id = scenario_typed_id(scenario_id)
    root = _object(document, "curated document")
    records = root.get("records")
    if not isinstance(records, list):
        raise ScenarioDefinitionError("curated document.records must be an array")

    matches = [
        record
        for record in records
        if isinstance(record, dict)
        and record.get("kind") == "scenario"
        and record.get("id") == scenario_id
    ]
    if not matches:
        raise ScenarioDefinitionError(f"unknown scenario definition {scenario_id!r}")
    if len(matches) != 1:
        raise ScenarioDefinitionError(f"duplicate scenario definition {scenario_id!r}")
    return parse_scenario_definition_record(matches[0], definitions=root)


def select_scenario_geometry(
    definition: ScenarioDefinition, army_points: int | None = None,
) -> ScenarioGeometry:
    """Select the fixed geometry or the geometry for an exact Army Points value."""

    if len(definition.configurations) == 1 and definition.configurations[0].fixed:
        if army_points is not None:
            raise ScenarioDefinitionError("Fixed scenario does not accept Army Points")
        return definition.configurations[0].geometry
    _positive_int(army_points, "army_points")
    for configuration in definition.configurations:
        if army_points in configuration.army_points:
            return configuration.geometry
    supported = sorted(
        point for configuration in definition.configurations for point in configuration.army_points
    )
    raise ScenarioDefinitionError(
        f"scenario {definition.id!r} does not support {army_points} Army Points; "
        f"supported values: {supported}"
    )
