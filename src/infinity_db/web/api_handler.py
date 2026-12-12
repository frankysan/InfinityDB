"""JSON API request parsing and domain-response handling."""

from __future__ import annotations

import logging
import re
import sqlite3
from http import HTTPStatus
from typing import Any, Literal
from urllib.parse import parse_qs, quote

from infinity_db import __version__
from infinity_db.application_domains import public_rule_record_domain
from infinity_db.army_overview import (
    army_overview_description,
    army_overview_group,
    army_overview_out_of_catalog,
)
from infinity_db.army_slugs import attach_public_army_slug, enrich_army_references
from infinity_db.catalog_comparison_publication import scenario_comparison_href
from infinity_db.catalog_projection import CatalogProjection
from infinity_db.catalog_rules import CatalogRules
from infinity_db.catalog_slugs import attach_public_catalog_slug
from infinity_db.database import ArmySelectionError, Database
from infinity_db.database.repository import instance_lru_cache
from infinity_db.declaration_matrix import (
    core_declaration_matrix,
    core_scenario_declaration_extension,
)
from infinity_db.domain_references import (
    enrich_rule_relation_references,
    rule_record_public_reference,
)
from infinity_db.domain_slugs import require_domain_slug, validate_typed_domain_id
from infinity_db.equipment_catalog import EquipmentCatalog
from infinity_db.fireteam_reference import fireteam_reference
from infinity_db.glossary_catalog import GlossaryCatalog
from infinity_db.hacking_program_catalog import HackingProgramCatalog
from infinity_db.maintained_text_references import (
    enrich_maintained_text_references,
    maintained_text_tokens,
    maintained_text_tokens_batch,
)
from infinity_db.publication_registry import PublicationReference, PublicationRegistry
from infinity_db.reference_catalog import LabelCatalog, RulesRecordCatalog
from infinity_db.rules_database import RulesDatabase
from infinity_db.scenario_catalog import ScenarioCatalog
from infinity_db.scenario_geometry import parse_scenario_geometry
from infinity_db.scenario_map_svg import render_scenario_map_svg
from infinity_db.search_catalog import SearchCatalog
from infinity_db.search_index_storage import PublishedSearchIndex
from infinity_db.skill_catalog import SkillCatalog
from infinity_db.specialist_filter import SPECIALIST_CONTEXTS, candidate_unit_ids
from infinity_db.state_catalog import StateCatalog
from infinity_db.symbol_catalog import SymbolCatalog
from infinity_db.theme_palette import DEFAULT_PALETTE, PALETTE_IDS
from infinity_db.trait_catalog import TraitCatalog
from infinity_db.unit_composition import present_unit
from infinity_db.unit_history import attach_unit_history
from infinity_db.unit_presentation import (
    OPTIONAL_AVAILABILITY_FLAGS,
    enrich_unit_filter_presentation,
    enrich_unit_list_presentation,
    extended_general_profiles,
)
from infinity_db.unit_slugs import (
    enrich_nested_unit_slugs,
    enrich_unit_items,
)
from infinity_db.weapon_profile_publication import (
    ProfileCitations,
    attach_weapon_profile_citations,
)
from infinity_db.web.response import WebResponse
from infinity_db.web.routes import (
    AMMUNITION_API_PATH,
    DEPLOYED_OBJECT_API_PATH,
    EQUIPMENT_API_PATH,
    HACKING_PROGRAM_API_PATH,
    LABEL_API_PATH,
    RULE_API_PATH,
    SCENARIO_API_PATH,
    SCENARIO_MAP_API_PATH,
    SKILL_API_PATH,
    STATE_API_PATH,
    TRAIT_API_PATH,
    UNIT_API_PATH,
    WEAPON_API_PATH,
)
from infinity_db.web.unit_comparison import comparison_unit
from infinity_db.web.unit_explorer import explorer_unit

LOGGER = logging.getLogger(__name__)
API_CACHE_CONTROL = "public, max-age=300, stale-while-revalidate=600"


def _public_reference_href(reference: dict[str, str] | None) -> str | None:
    if reference is None:
        return None
    if href := reference.get("href"):
        return href
    catalog = reference.get("catalog")
    identifier = reference.get("id")
    if not catalog or not identifier:
        return None
    return f"/{catalog}/{identifier}"


def _scenario_text_tokens(
    database: Database,
    rules_database: RulesDatabase | None,
    value: str,
    *,
    scenario_id: str,
) -> list[dict[str, Any]] | None:
    return maintained_text_tokens(
        database,
        rules_database,
        value,
        scenario_id=scenario_id,
    )


def _enrich_scenario_api_item(
    database: Database,
    rules_database: RulesDatabase | None,
    value: dict[str, Any],
) -> dict[str, Any]:
    """Attach maintained-text and public-reference projections to a scenario read model."""

    result = enrich_rule_relation_references(database, value, rules_database=rules_database)
    scenario_id = f"scenario:{result['slug']}"
    result = enrich_maintained_text_references(
        database,
        rules_database,
        result,
        scenario_id=scenario_id,
    )
    description = result.get("description")
    if isinstance(description, str):
        result["description_tokens"] = _scenario_text_tokens(
            database,
            rules_database,
            description,
            scenario_id=scenario_id,
        )

    def enrich_component(component: dict[str, Any]) -> None:
        for key in ("name", "description"):
            text = component.get(key)
            if isinstance(text, str):
                component[f"{key}_tokens"] = _scenario_text_tokens(
                    database,
                    rules_database,
                    text,
                    scenario_id=scenario_id,
                )
        paragraphs = component.get("paragraphs")
        if isinstance(paragraphs, list) and all(
            isinstance(paragraph, str) for paragraph in paragraphs
        ):
            component["paragraph_tokens"] = [
                _scenario_text_tokens(
                    database,
                    rules_database,
                    paragraph,
                    scenario_id=scenario_id,
                )
                for paragraph in paragraphs
            ]
        condition = component.get("condition")
        if isinstance(condition, dict) and isinstance(condition.get("text"), str):
            condition["text_tokens"] = _scenario_text_tokens(
                database,
                rules_database,
                condition["text"],
                scenario_id=scenario_id,
            )
        awards = component.get("awards")
        if isinstance(awards, list):
            for award in awards:
                if not isinstance(award, dict):
                    continue
                award_condition = award.get("condition")
                if isinstance(award_condition, dict) and isinstance(
                    award_condition.get("text"), str
                ):
                    award_condition["text_tokens"] = _scenario_text_tokens(
                        database,
                        rules_database,
                        award_condition["text"],
                        scenario_id=scenario_id,
                    )

    setup = result.get("setup")
    if isinstance(setup, dict):
        sides = setup.get("sides")
        if isinstance(sides, list):
            for side in sides:
                if isinstance(side, dict):
                    enrich_component(side)
    if isinstance(setup, dict):
        for deployment in setup.get("fixed_setup", {}).get("deployments", []):
            enrich_component(deployment)
    for profile in result.get("local_profiles", []):
        for field in ("skills", "weapons", "characteristics", "notes"):
            profile[f"{field}_tokens"] = [
                _scenario_text_tokens(database, rules_database, text, scenario_id=scenario_id)
                for text in profile[field]
            ]
        for field in ("activeTree", "reactiveTree"):
            for node in profile[field]:
                for key in ("text", "spanishReading"):
                    if key in node:
                        node[f"{key}_tokens"] = _scenario_text_tokens(
                            database, rules_database, node[key], scenario_id=scenario_id,
                        )
    for key in ("objectives", "special_rules", "end_conditions", "source_issues",
                "victory_conditions"):
        components = result.get(key)
        if isinstance(components, list):
            for component in components:
                if isinstance(component, dict):
                    enrich_component(component)
    return result


def _scenario_selection(params: dict[str, list[str]]) -> tuple[str | None, str | None]:
    """Choose a season by default; reject explicit obsolete revision requests."""
    collection = params.get("collection", [None])[0]
    revision = params.get("revision", [None])[0]
    if collection is None and revision is not None:
        raise ValueError("Scenario revision requires a collection")
    if collection is not None:
        require_domain_slug(collection, context="scenario collection")
    if revision is not None and (not revision or revision.strip() != revision):
        raise ValueError("scenario revision must be a non-empty trimmed string")
    return collection, revision


def _scenario_army_points(
    query_string: str,
) -> tuple[int | None, str | None, str | None]:
    params = _validated_query_params(
        query_string, {"army_points", "collection", "revision", "cache_bust"}
    )
    army_points = _integer(params, "army_points", None, 1, 10000)
    collection, revision = _scenario_selection(params)
    if army_points is None and collection != "casual-scenarios":
        raise ValueError("Provide army_points exactly once")
    return army_points, collection, revision


def _scenario_map_options(
    query_string: str,
) -> tuple[int | None, Literal["in", "cm"], Literal["light", "dark"], str, str | None, str | None]:
    params = _validated_query_params(
        query_string,
        {
            "army_points", "distance_unit", "theme", "palette", "collection", "revision",
            "cache_bust",
        },
    )
    army_points = _integer(params, "army_points", None, 1, 10000)
    collection, revision = _scenario_selection(params)
    if army_points is None and collection != "casual-scenarios":
        raise ValueError("Provide army_points exactly once")
    distance_unit = params.get("distance_unit", ["in"])[0]
    if distance_unit == "in":
        unit: Literal["in", "cm"] = "in"
    elif distance_unit == "cm":
        unit = "cm"
    else:
        raise ValueError("distance_unit must be in or cm")
    requested_theme = params.get("theme", ["light"])[0]
    if requested_theme == "light":
        theme: Literal["light", "dark"] = "light"
    elif requested_theme == "dark":
        theme = "dark"
    else:
        raise ValueError("theme must be light or dark")
    palette = params.get("palette", [DEFAULT_PALETTE])[0]
    if palette not in PALETTE_IDS:
        raise ValueError("unknown theme palette")
    return army_points, unit, theme, palette, collection, revision


def _scenario_summary(
    catalog: ScenarioCatalog, identifier: str,
    *, collection: str | None = None, revision: str | None = None,
) -> dict[str, Any] | None:
    return next(
        (
            item
            for item in catalog.list_scenarios(collection=collection, revision=revision)
            if item["slug"] == identifier
        ),
        None,
    )


def _integer(params: dict, key: str, default: int | None, low: int, high: int) -> int | None:
    if key not in params:
        return default
    raw = params[key][0]
    if len(raw) > 19 or not re.fullmatch(r"[0-9]+", raw):
        raise ValueError(f"{key} must be an integer between {low} and {high}")
    value = int(raw)
    if not low <= value <= high:
        raise ValueError(f"{key} must be between {low} and {high}")
    return value


def _flag(params: dict, key: str) -> bool:
    if key not in params:
        return False
    if params[key][0] not in {"0", "1"}:
        raise ValueError(f"{key} must be 0 or 1")
    return params[key][0] == "1"


def _optional_integer(
    params: dict, key: str, low: int = 0, high: int = 2**63 - 1
) -> int | None:
    if key not in params or params[key][0] == "":
        return None
    return _integer(params, key, None, low, high)


def _optional_decimal(params: dict, key: str) -> float | None:
    if key not in params or params[key][0] == "":
        return None
    raw = params[key][0]
    if len(raw) > 32 or re.fullmatch(r"[0-9]+(?:\.[0-9]+)?", raw) is None:
        raise ValueError(f"{key} must be a nonnegative decimal number")
    return float(raw)


def _ava_exact(params: dict) -> int | str | None:
    if "ava" not in params or params["ava"][0] == "":
        return None
    raw = params["ava"][0].strip().casefold()
    if raw in {"t", "total"}:
        return "total"
    if re.fullmatch(r"[0-9]+", raw) is None:
        raise ValueError("ava must be an integer from 0 to 99 or 'total'")
    value = int(raw)
    if not 0 <= value <= 99:
        raise ValueError("ava must be an integer from 0 to 99 or 'total'")
    return value


def _swc_exact(params: dict) -> str | None:
    if "swc" not in params or params["swc"][0] == "":
        return None
    raw = params["swc"][0].strip()
    if re.fullmatch(r"(?:\+)?(?:0|[1-9]\d*)(?:\.[0-9]+)?|-", raw) is None:
        raise ValueError("swc must be a numeric cost, +bonus, or '-'")
    return raw


def _domain_filter_identifier(params: dict, key: str) -> int | str | None:
    """Parse one domain filter as a numeric compatibility ID or public slug."""

    if key not in params or params[key][0] == "":
        return None
    raw = params[key][0]
    if raw.isdigit():
        if len(raw) > 19:
            raise ValueError("This filter selection is invalid.")
        value = int(raw)
        if value > 2**63 - 1:
            raise ValueError("This filter selection is invalid.")
        return value
    try:
        return require_domain_slug(raw, context=key)
    except ValueError as exc:
        raise ValueError("This filter selection is invalid.") from exc


def _unit_filter_selection(
    params: dict[str, list[str]], key: str
) -> int | str | tuple[int | str, ...] | None:
    """Parse a single legacy identifier or up to 16 OR-selected identifiers."""

    raw = params.get(key, [""])[0]
    if not raw:
        return None
    values = raw.split(",")
    if len(raw) > 1024 or len(values) > 16 or any(not value for value in values):
        raise ValueError("This filter selection is invalid.")
    selected = tuple(
        item
        for value in values
        if (item := _domain_filter_identifier({key: [value]}, key)) is not None
    )
    if len(selected) != len(values):
        raise ValueError("This filter selection is invalid.")
    ordered = tuple(sorted(set(selected), key=str))
    return ordered[0] if len(ordered) == 1 else ordered


def _validated_query_params(query: str, allowed: set[str]) -> dict[str, list[str]]:
    params = parse_qs(query, keep_blank_values=True, max_num_fields=40)
    unknown = sorted(set(params) - allowed)
    if unknown:
        raise ValueError(f"Unknown query parameter: {unknown[0]}")
    for key, values in params.items():
        if len(values) != 1:
            raise ValueError(f"Provide {key} only once")
    return params


def _unit_detail_presentation_query(
    query: str,
) -> tuple[dict[str, bool], str | None, bool, bool]:
    params = _validated_query_params(
        query, {"army_id", "cache_bust", "history", "view", *OPTIONAL_AVAILABILITY_FLAGS}
    )
    optional_filters = {
        flag: (_flag(params, flag) if flag in params else True)
        for flag in OPTIONAL_AVAILABILITY_FLAGS
    }
    requested_army = _domain_filter_identifier(params, "army_id")
    view = params.get("view", ["detail"])[0]
    if view not in {"detail", "comparison"}:
        raise ValueError("view must be detail or comparison")
    comparison = view == "comparison"
    include_history = _flag(params, "history") if "history" in params else not comparison
    if comparison and include_history:
        raise ValueError("History is unavailable in the comparison view")
    army_id = None if requested_army is None else str(requested_army)
    return optional_filters, army_id, include_history, comparison


def _unit_query(query: str, *, allow_view: bool = False) -> dict:
    params = parse_qs(query, keep_blank_values=True, max_num_fields=40)
    for key, values in params.items():
        if key not in {
            "army_id",
            "declared_faction_id",
            "search",
            "skill_id",
            "specialist",
            "equipment_id",
            "weapon_id",
            "troop_type",
            "classification",
            "characteristic",
            "ava",
            "ava_min",
            "ava_max",
            "points",
            "points_min",
            "points_max",
            "swc",
            "swc_min",
            "swc_max",
            "limit",
            "offset",
            "mercs",
            "specops",
            "teamops",
            "reinforcement",
            "order",
            "extended",
            "counts",
            "and_filters",
            "not_filters",
            "matching_scope",
            "cache_bust",
        } and not (allow_view and key == "view"):
            raise ValueError(f"Unknown query parameter: {key}")
        if len(values) != 1:
            raise ValueError(f"Provide {key} only once")
    view = params.get("view", ["full"])[0]
    if view not in {"full", "explorer"}:
        raise ValueError("view must be full or explorer")
    if view == "explorer" and not _flag(params, "extended"):
        raise ValueError("The explorer view requires extended=1")
    specialist = params.get("specialist", [""])[0]
    if specialist and specialist not in SPECIALIST_CONTEXTS:
        raise ValueError("Unknown Specialist Troops filter context")
    search = params.get("search", [""])[0].strip()
    if len(search) > 200:
        raise ValueError("search must be at most 200 characters")
    order = params.get("order", ["asc"])[0]
    if order not in {"asc", "desc"}:
        raise ValueError("order must be asc or desc")
    ava = _ava_exact(params)
    ava_min = _optional_integer(params, "ava_min", 0, 99)
    ava_max = _optional_integer(params, "ava_max", 0, 99)
    points = _optional_integer(params, "points")
    points_min = _optional_integer(params, "points_min")
    points_max = _optional_integer(params, "points_max")
    swc = _swc_exact(params)
    swc_min = _optional_decimal(params, "swc_min")
    swc_max = _optional_decimal(params, "swc_max")
    for name, exact, minimum, maximum in (
        ("ava", ava, ava_min, ava_max),
        ("points", points, points_min, points_max),
        ("swc", swc, swc_min, swc_max),
    ):
        if exact is not None and (minimum is not None or maximum is not None):
            raise ValueError(f"{name} exact value cannot be combined with a range")
        if minimum is not None and maximum is not None and minimum > maximum:
            raise ValueError(f"{name}_min must be less than or equal to {name}_max")

    try:
        declared_faction_id = _integer(params, "declared_faction_id", None, 0, 2**63 - 1)
    except ValueError as exc:
        raise ValueError("This filter selection is invalid.") from exc

    and_filters = params.get("and_filters", [""])[0]
    allowed_and = {
        "skill", "equipment", "weapon", "troop_type", "classification", "characteristic",
    }
    and_keys = and_filters.split(",") if and_filters else []
    if len(and_filters) > 128 or any(key not in allowed_and for key in and_keys):
        raise ValueError("Invalid AND filter selection")
    if len(and_keys) != len(set(and_keys)):
        raise ValueError("Duplicate AND filter selection")
    not_filters = params.get("not_filters", [""])[0]
    not_keys = not_filters.split(",") if not_filters else []
    if (
        len(not_filters) > 128 or any(key not in allowed_and for key in not_keys)
        or len(not_keys) != len(set(not_keys)) or set(not_keys).intersection(and_keys)
    ):
        raise ValueError("Invalid NOT filter selection")
    matching_scope = params.get("matching_scope", [""])[0]
    if not_keys and not matching_scope:
        raise ValueError("NOT filters require a matching scope")
    if matching_scope not in {"", "profile", "loadout", "unit"}:
        raise ValueError("Invalid matching scope")
    prospective_only = params.get("counts", [""])[0] == "prospective"
    if prospective_only and not matching_scope:
        raise ValueError("Prospective-only counts require a matching scope")
    return {
        "and_filters": tuple(sorted(and_keys)),
        "not_filters": tuple(sorted(not_keys)),
        "matching_scope": matching_scope or None,
        "army_id": _domain_filter_identifier(params, "army_id"),
        "declared_faction_id": declared_faction_id,
        "search": search,
        "skill_id": _unit_filter_selection(params, "skill_id"),
        "specialist": specialist,
        "equipment_id": _unit_filter_selection(params, "equipment_id"),
        "weapon_id": _unit_filter_selection(params, "weapon_id"),
        "troop_type": _unit_filter_selection(params, "troop_type"),
        "classification": _unit_filter_selection(params, "classification"),
        "characteristic": _unit_filter_selection(params, "characteristic"),
        "ava": ava,
        "ava_min": ava_min,
        "ava_max": ava_max,
        "points": points,
        "points_min": points_min,
        "points_max": points_max,
        "swc": swc,
        "swc_min": swc_min,
        "swc_max": swc_max,
        "limit": _integer(params, "limit", 50, 1, 200),
        "offset": _integer(params, "offset", 0, 0, 2**63 - 1),
        "mercs": _flag(params, "mercs"),
        "specops": _flag(params, "specops"),
        "teamops": _flag(params, "teamops"),
        "reinforcement": _flag(params, "reinforcement"),
        "descending": order == "desc",
        "extended": _flag(params, "extended"),
        **({"_explorer_view": view == "explorer"} if allow_view else {}),
        "include_usage_counts": prospective_only or _flag(params, "counts"),
        **({"include_raw_usage_counts": False} if prospective_only else {}),
    }


class ApiHandler:
    """Own JSON API validation, domain projection, and response payloads."""

    def __init__(
        self,
        database: Database,
        rules_database: RulesDatabase | None,
        *,
        static_revision: str,
        snapshot_revision: str,
        symbol_catalog: SymbolCatalog,
        deployed_objects: dict[str, Any] | None = None,
        variant_usage: dict[str, Any] | None = None,
        variant_usage_revision: str | None = None,
        weapon_profile_citations: ProfileCitations | None = None,
        publication_registry: PublicationRegistry | None = None,
        search_index: PublishedSearchIndex | None = None,
        catalog_comparisons: dict[str, list[dict[str, Any]]] | None = None,
        catalog_projection: CatalogProjection | None = None,
        unit_histories: dict[str, Any] | None = None,
    ) -> None:
        self.database = database
        self.unit_histories = unit_histories
        self.rules_database = rules_database
        self.static_revision = static_revision
        self.snapshot_revision = snapshot_revision
        self.deployed_objects = deployed_objects
        self.variant_usage = variant_usage
        self.variant_usage_revision = variant_usage_revision
        self.catalog_comparisons = catalog_comparisons or {}
        self.weapon_profile_citations = weapon_profile_citations
        self._deployed_by_id = (
            {obj["id"]: obj for obj in deployed_objects["objects"]}
            if deployed_objects is not None else {}
        )
        self.trait_catalog = TraitCatalog(database, rules_database)
        self.state_catalog = StateCatalog(rules_database, publication_registry)
        self._season_rule_records = (
            {
                entry["record"]["id"]: entry["record"]
                for kind in (
                    publication_registry.season_skill_entries(),
                    publication_registry.season_state_entries(),
                )
                for entry in kind
            }
            if publication_registry is not None else {}
        )
        self.scenario_catalog = ScenarioCatalog(rules_database, publication_registry)
        self.skill_catalog = SkillCatalog(
            database, rules_database, self.scenario_catalog, projection=catalog_projection,
        )
        self.equipment_catalog = EquipmentCatalog(
            database, rules_database, projection=catalog_projection,
        )
        self.hacking_program_catalog = HackingProgramCatalog(database, rules_database)
        self.ammunition_catalog = RulesRecordCatalog(rules_database, "ammunition")
        self.label_catalog = LabelCatalog(rules_database)
        self.general_rules_catalog = RulesRecordCatalog(
            rules_database, "rules", publication_registry,
        )
        self.glossary_catalog = GlossaryCatalog(database, rules_database)
        self._glossary_items_cache: list[dict[str, Any]] | None = None
        self.army_overview_summaries, self.legacy_armies = database.army_reference_data()
        self.search_catalog = SearchCatalog(
            database,
            self.skill_catalog,
            self.equipment_catalog,
            self.trait_catalog,
            self.state_catalog,
            self.hacking_program_catalog,
            self.ammunition_catalog,
            self.label_catalog,
            self.general_rules_catalog,
            self.glossary_catalog,
            self.legacy_armies,
            published_search=search_index.search if search_index is not None else None,
        )
        self._presented_catalog_usage = (
            catalog_projection if catalog_projection is not None
            and catalog_projection.has_presented_usage else None
        )
        self.catalog_rules = CatalogRules(rules_database, database=database)
        self.symbol_catalog = symbol_catalog
        self.fireteam_rules_reference = fireteam_reference(rules_database)
        if self.fireteam_rules_reference is not None:
            self.fireteam_rules_reference = enrich_maintained_text_references(
                database, rules_database, self.fireteam_rules_reference
            )

    @instance_lru_cache(maxsize=8)
    def _season_rule_cards(self, season: str, revision: str) -> list[dict[str, Any]]:
        """Project reviewed standalone records for this exact season, not the core catalog."""
        registry = self.scenario_catalog.publication_registry
        if registry is None or not registry.has_season(season, revision):
            return []
        entries = [
            entry
            for records in (
                registry.season_rule_entries(),
                registry.season_skill_entries(),
                registry.season_state_entries(),
            )
            for entry in records
            if entry["collection"] == season and entry["revision"] == revision
        ]
        cards = []
        for entry in entries:
            record = entry["record"]
            context = record["facts"]["applicability"]["context"]
            # Mission-specific support has its own complete contextual card.
            if context == "tactical-support":
                continue
            card = {**record, "citations": entry["citations"]}
            if record["kind"] == "skill":
                slug = record["id"].removeprefix("skill:")
                for route in (f"{season}-{slug}", slug):
                    skill = self.scenario_catalog.get_scenario_skill(route)
                    if skill is None or not any(
                        use["collection"] == season and use["revision"] == revision
                        for use in skill.get("seasons", [])
                    ):
                        continue
                    rule = skill["rules"][0]
                    card.update(
                        skill_types=rule.get("skill_types", []),
                        labels=rule.get("labels", []),
                    )
                    break
            cards.append(card)
        # Bind references to the actual season-local cards, including previews.
        # Unqualified catalog routes may combine or prefer a different season.
        local = {card["id"]: card for card in cards}
        result = enrich_maintained_text_references(
            self.database, self.rules_database, {"items": cards},
            local_rule_ids=frozenset(local), additional_records=local,
        )
        return sorted(
            result["items"], key=lambda card: (
                card["facts"]["applicability"]["context"], card["name"].casefold(),
                card["id"],
            ),
        )

    def _present_unit(
        self, unit: dict[str, Any], *,
        optional_filters: dict[str, bool], requested_army: str | None = None,
        general_only: bool = False,
        materialized_general_profiles: list[dict[str, Any]] | None = None,
    ) -> dict[str, Any]:
        return present_unit(
            unit, database=self.database, skill_catalog=self.skill_catalog,
            equipment_catalog=self.equipment_catalog, symbol_catalog=self.symbol_catalog,
            source_skill_classifications=self._source_skill_classifications(),
            optional_filters=optional_filters, requested_army=requested_army,
            general_only=general_only,
            materialized_general_profiles=materialized_general_profiles,
        )

    @instance_lru_cache(maxsize=1)
    def _source_skill_classifications(self):
        return self.database.skill_source_classifications()

    @instance_lru_cache(maxsize=512)
    def _extended_profiles(
        self, unit_id: int, enabled_flags: frozenset[str],
    ) -> list[dict[str, Any]]:
        """Cache the immutable snapshot's small, availability-specific projection."""
        detail = self.database.get_unit(unit_id)
        if detail is None:
            return []
        return extended_general_profiles(self._present_unit(
            detail,
            optional_filters={flag: flag in enabled_flags for flag in OPTIONAL_AVAILABILITY_FLAGS},
            general_only=True,
        ))

    @instance_lru_cache(maxsize=1)
    def _unit_filter_catalogs(self) -> dict[str, list[dict[str, Any]]]:
        """Initialize the Explorer with the public catalog identities, not usage stats."""
        weapons = [
            dict(item) for item in self.database.list_catalog_filter_items("weapons")
        ]
        for item in weapons:
            attach_public_catalog_slug(self.database, "weapons", item)
        catalogs = {
            "skills": self.skill_catalog.list_skills(filter_only=True),
            "equipment": self.equipment_catalog.list_equipment(filter_only=True),
            "weapons": weapons,
        }
        return {
            catalog: [
                {key: value for key, value in item.items()
                 if key in {"id", "slug", "name", "source_ids"}}
                for item in items
            ]
            for catalog, items in catalogs.items()
        }

    @instance_lru_cache(maxsize=1)
    def _unit_profile_help_payload(self) -> dict[str, Any]:
        """Cache the snapshot-wide, Unit-independent notation and Attribute help."""
        items = (
            self.rules_database.unit_profile_help()
            if self.rules_database is not None else []
        )
        tokens = maintained_text_tokens_batch(
            self.database, self.rules_database, (item["summary"] for item in items),
        )
        for item, summary_tokens in zip(items, tokens, strict=True):
            item["summary_tokens"] = summary_tokens
        return {"items": items, "attributes": self.glossary_catalog.attribute_entries()}

    def validate_health(self) -> None:
        """Exercise the minimum database paths required by the health endpoint."""

        self.database.list_armies()
        if self.rules_database is not None:
            self.state_catalog.list_states()

    def handle(self, path: str, query_string: str) -> WebResponse | None:
        """Return an API response, or None when this handler does not own the path."""

        if not path.startswith("/api/"):
            return None

        status = HTTPStatus.OK
        cache_control = "no-cache"
        payload = None
        if path == "/api/orders-aros":
            cache_control = API_CACHE_CONTROL
            try:
                params = _validated_query_params(
                    query_string, {"scenario", "cache_bust"},
                )
                scenario_slug = params.get("scenario", [None])[0]
                if scenario_slug is not None:
                    require_domain_slug(scenario_slug, context="core scenario")
                    if (
                        self.rules_database is not None
                        and self.rules_database.resolve_scenario_publication(
                            scenario_slug, collection="n5-core",
                        ) is None
                    ):
                        raise ValueError(f"Unsupported current core scenario: {scenario_slug}")
            except ValueError as exc:
                return WebResponse.json(
                    {"error": str(exc)}, status=HTTPStatus.BAD_REQUEST,
                    cache_control=cache_control,
                )
            try:
                if self.rules_database is None:
                    raise ValueError("Core rules reference unavailable")
                projection = self.database.catalog_projection
                payload = projection.reference_page("orders-aros") if projection else None
                if payload is None:
                    payload = core_declaration_matrix(self.database, self.rules_database)
                if scenario_slug is not None:
                    extension = (
                        projection.reference_page(f"orders-aros:{scenario_slug}")
                        if projection else None
                    )
                    payload["scenario"] = (
                        extension if extension is not None else core_scenario_declaration_extension(
                            self.rules_database, scenario_slug,
                        )
                    )
            except (OSError, ValueError, sqlite3.Error):
                LOGGER.exception("Could not project scoped Orders/AROs")
                status = HTTPStatus.SERVICE_UNAVAILABLE
                payload = {"error": "The Orders/AROs reference is unavailable."}
        elif path == "/api/restrictions/chart":
            cache_control = API_CACHE_CONTROL
            try:
                _validated_query_params(query_string, {"cache_bust"})
            except ValueError as exc:
                return WebResponse.json(
                    {"error": str(exc)}, status=HTTPStatus.BAD_REQUEST,
                    cache_control=cache_control,
                )
            try:
                if self.rules_database is None:
                    raise ValueError("Restrictions chart requires a Rules database")
                payload = self.rules_database.restriction_chart_payload()
                if payload is None:
                    raise ValueError("Restrictions chart is unavailable in selected Rules data")
            except (OSError, ValueError, sqlite3.Error):
                LOGGER.exception("Could not read Restrictions chart")
                status = HTTPStatus.SERVICE_UNAVAILABLE
                payload = {"error": "Restrictions chart is unavailable."}
        elif path == "/api/restrictions":
            cache_control = API_CACHE_CONTROL
            try:
                params = _validated_query_params(
                    query_string, {"subject", "record_id", "cache_bust"},
                )
                subject = params.get("subject", [None])[0]
                record_id = params.get("record_id", [None])[0]
                from infinity_db.restriction_storage import validate_restriction_filters

                validate_restriction_filters(subject, record_id)
            except ValueError as exc:
                return WebResponse.json(
                    {"error": str(exc)}, status=HTTPStatus.BAD_REQUEST,
                    cache_control=cache_control,
                )
            try:
                if self.rules_database is None:
                    payload = {
                        "formatVersion": 1, "available": False, "source": None,
                        "polarity": "prohibition", "items": [],
                        "evaluationSupported": False,
                    }
                else:
                    payload = self.rules_database.restrictions_payload(
                        subject=subject, record_id=record_id,
                    )
            except (OSError, ValueError, sqlite3.Error):
                LOGGER.exception("Could not read Restrictions reference")
                status = HTTPStatus.SERVICE_UNAVAILABLE
                payload = {"error": "Restrictions reference is unavailable. Please try again."}
        elif path == "/api/season-policies":
            cache_control = API_CACHE_CONTROL
            try:
                params = _validated_query_params(
                    query_string,
                    {"season_id", "season_revision", "context", "target_id", "cache_bust"},
                )
                for key in ("season_id", "season_revision"):
                    if key not in params or not params[key][0]:
                        raise ValueError(f"Provide {key} exactly once")
                season_id, revision = params["season_id"][0], params["season_revision"][0]
                require_domain_slug(season_id, context="ITS policy season")
                if revision.strip() != revision:
                    raise ValueError("ITS policy selection requires an exact season revision")
                context = params.get("context", [None])[0]
                if context is not None:
                    require_domain_slug(context, context="ITS play context")
                target_id = params.get("target_id", [None])[0]
                if target_id is not None:
                    if context is None:
                        raise ValueError("Provide context when filtering by target_id")
                    kind = target_id.partition(":")[0]
                    if kind not in {"skill", "rule"}:
                        raise ValueError("ITS policy target must be a Skill or Rule identity")
                    validate_typed_domain_id(
                        target_id, expected_domain=kind, context="ITS policy target",
                    )
            except ValueError as exc:
                return WebResponse.json(
                    {"error": str(exc)}, status=HTTPStatus.BAD_REQUEST,
                    cache_control=cache_control,
                )
            try:
                registry = self.scenario_catalog.publication_registry
                contexts = (
                    registry.season_contexts(season_id=season_id, revision=revision)
                    if registry is not None else []
                )
                resolved = (
                    registry.season_policies(
                        season_id=season_id, revision=revision,
                        context=context, target_id=target_id,
                    )
                    if registry is not None and context is not None else []
                )
                payload = {
                    "selection": {
                        "season_id": season_id, "season_revision": revision,
                        "context": context, "target_id": target_id,
                    },
                    "contexts": contexts,
                    "items": [
                        {
                            **entry["policy"],
                            "target": {
                                **entry["policy"]["target"],
                                "name": entry["target"]["name"],
                            },
                        }
                        for entry in resolved
                    ],
                }
            except (OSError, ValueError, sqlite3.Error):
                LOGGER.exception("Could not read ITS season policies")
                status = HTTPStatus.SERVICE_UNAVAILABLE
                payload = {"error": "ITS season policies are unavailable. Please try again."}
        elif path == "/api/faq-rulings":
            cache_control = API_CACHE_CONTROL
            try:
                params = _validated_query_params(
                    query_string,
                    {"topic_id", "rules_revision", "as_of",
                     "season_id", "season_revision", "scenario_id", "cache_bust"},
                )
                required = ("topic_id", "rules_revision", "as_of")
                for key in required:
                    if key not in params or not params[key][0]:
                        raise ValueError(f"Provide {key} exactly once")
                context = {key: values[0] for key, values in params.items()
                           if key != "cache_bust"}
                # Validate against the same date/revision/identity contract
                # even when the installed rules DB contains no FAQ entries.
                from infinity_db.faq_rulings import select_applicable_faq_rulings

                select_applicable_faq_rulings(
                    [],
                    topic_id=context["topic_id"],
                    rules_revision=context["rules_revision"],
                    as_of=context["as_of"],
                    season_id=context.get("season_id"),
                    season_revision=context.get("season_revision"),
                    scenario_id=context.get("scenario_id"),
                )
            except ValueError as exc:
                return WebResponse.json(
                    {"error": str(exc)}, status=HTTPStatus.BAD_REQUEST,
                    cache_control=cache_control,
                )
            try:
                registry = self.scenario_catalog.publication_registry
                selected_season = context.get("season_id")
                selected_revision = context.get("season_revision")
                selected_scenario = context.get("scenario_id")
                valid_selection = (
                    selected_season is None
                    or (
                        registry is not None
                        and registry.has_season(selected_season, selected_revision or "")
                        and (
                            selected_scenario is None
                            or registry.resolve(PublicationReference(
                                selected_season, selected_scenario, selected_revision,
                            )) is not None
                        )
                    )
                )
                items = (
                    self.rules_database.faq_rulings_for_topic(
                        context["topic_id"],
                        rules_revision=context["rules_revision"],
                        as_of=context["as_of"],
                        season_id=selected_season,
                        season_revision=selected_revision,
                        scenario_id=selected_scenario,
                    )
                    if self.rules_database is not None and valid_selection else []
                )
                payload = {"context": context, "items": items}
            except (OSError, ValueError, sqlite3.Error):
                LOGGER.exception("Could not read FAQ rulings")
                status = HTTPStatus.SERVICE_UNAVAILABLE
                payload = {"error": "FAQ rulings are unavailable. Please try again."}
        elif path == "/api/version":
            payload = {
                "version": __version__,
                "static_revision": self.static_revision,
                "snapshot_revision": self.snapshot_revision,
            }
            cache_control = "no-store"
        elif path == "/api/search":
            cache_control = API_CACHE_CONTROL
            try:
                params = parse_qs(query_string, keep_blank_values=True)
                unknown = sorted(set(params) - {"q", "limit", "cache_bust"})
                if unknown:
                    raise ValueError(f"Unknown query parameter: {unknown[0]}")
                if len(params.get("q", [])) != 1:
                    raise ValueError("Provide q exactly once")
                query = params["q"][0].strip()
                if not query:
                    raise ValueError("q must not be empty")
                if len(query) > 200:
                    raise ValueError("q must be at most 200 characters")
                if len(params.get("cache_bust", [])) > 1:
                    raise ValueError("Provide cache_bust only once")
                limit_values = params.get("limit", [])
                limit = None
                if limit_values:
                    if (
                        len(limit_values) != 1
                        or not limit_values[0].isascii()
                        or not limit_values[0].isdigit()
                        or len(limit_values[0]) > 2
                        or not 1 <= int(limit_values[0]) <= 50
                    ):
                        raise ValueError("limit must be an integer from 1 to 50")
                    limit = int(limit_values[0])
            except ValueError as exc:
                return WebResponse.json(
                    {"error": str(exc)}, status=HTTPStatus.BAD_REQUEST,
                    cache_control=cache_control,
                )
            try:
                payload = {"items": self.search_catalog.search(query)[:limit]}
            except (OSError, ValueError, sqlite3.Error):
                LOGGER.exception("Could not search the database")
                status = HTTPStatus.SERVICE_UNAVAILABLE
                payload = {"error": "Search is unavailable. Please try again."}
        elif path == "/api/glossary":
            cache_control = API_CACHE_CONTROL
            try:
                if self._glossary_items_cache is None:
                    items = self.glossary_catalog.entries()
                    tokens = maintained_text_tokens_batch(
                        self.database, self.rules_database,
                        (item["description"] for item in items),
                    )
                    for item, description_tokens in zip(items, tokens, strict=True):
                        item["description_tokens"] = description_tokens
                    self._glossary_items_cache = items
                payload = {"items": self._glossary_items_cache}
            except (OSError, ValueError, sqlite3.Error):
                LOGGER.exception("Could not read Glossary")
                status = HTTPStatus.SERVICE_UNAVAILABLE
                payload = {"error": "The Glossary is unavailable. Please try again."}
        elif path == "/api/fireteams":
            cache_control = API_CACHE_CONTROL
            try:
                params = _validated_query_params(
                    query_string, {"army_id", "cache_bust"}
                )
                army_ref = _domain_filter_identifier(params, "army_id")
            except ValueError as exc:
                return WebResponse.json(
                    {"error": str(exc)}, status=HTTPStatus.BAD_REQUEST,
                    cache_control=cache_control,
                )
            try:
                if army_ref is None:
                    items = [dict(item) for item in self.database.list_fireteam_armies()]
                    for item in items:
                        attach_public_army_slug(self.database, item)
                    payload = {"items": items, "reference": self.fireteam_rules_reference}
                else:
                    payload = self.database.get_fireteam_chart(army_ref)
                    if payload is None:
                        status = HTTPStatus.NOT_FOUND
                        payload = {"error": "Fireteam chart not found"}
                    else:
                        attach_public_army_slug(self.database, payload["army"])
                        for parent in payload["parent_charts"]:
                            attach_public_army_slug(self.database, parent["army"])
            except (OSError, ValueError, sqlite3.Error):
                LOGGER.exception("Could not read Fireteam chart")
                status = HTTPStatus.SERVICE_UNAVAILABLE
                payload = {"error": "The Fireteam chart is unavailable. Please try again."}
        elif path == "/api/unit-profile-help":
            cache_control = API_CACHE_CONTROL
            try:
                payload = self._unit_profile_help_payload()
            except (OSError, ValueError, sqlite3.Error):
                LOGGER.exception("Could not read Unit Profile help")
                status = HTTPStatus.SERVICE_UNAVAILABLE
                payload = {
                    "error": "Unit Profile help is unavailable. Please try again."
                }
        elif path == "/api/skill-extras":
            cache_control = API_CACHE_CONTROL
            try:
                payload = {"items": self.skill_catalog.list_skill_extras()}
                payload = enrich_nested_unit_slugs(self.database, payload)
                payload = enrich_army_references(self.database, payload)
                payload = self.symbol_catalog.enrich_nested_units(payload)
            except (OSError, ValueError, sqlite3.Error):
                LOGGER.exception("Could not read skill modifiers")
                status = HTTPStatus.SERVICE_UNAVAILABLE
                payload = {"error": "The skill modifiers are unavailable. Please try again."}
        elif path == "/api/deployed-objects":
            cache_control = API_CACHE_CONTROL
            if self.deployed_objects is None:
                status = HTTPStatus.SERVICE_UNAVAILABLE
                payload = {
                    "error": "Deployed-object references are not published for this release."
                }
            else:
                payload = {
                    "items": self.deployed_objects["objects"],
                    "scope": self.deployed_objects["scope"],
                    "unresolved_deliveries": self.deployed_objects["unresolvedDeliveries"],
                }
        elif match := DEPLOYED_OBJECT_API_PATH.fullmatch(path):
            cache_control = API_CACHE_CONTROL
            if self.deployed_objects is None:
                status = HTTPStatus.SERVICE_UNAVAILABLE
                payload = {
                    "error": "Deployed-object references are not published for this release."
                }
            else:
                payload = self._deployed_by_id.get(match.group("identifier"))
                if payload is None:
                    status = HTTPStatus.NOT_FOUND
                    payload = {"error": "Deployed-object reference not found"}
        elif path == "/api/variant-usage":
            cache_control = API_CACHE_CONTROL
            try:
                params = _validated_query_params(
                    query_string, {"record_id", "cache_bust"},
                )
                record_ids = params.get("record_id", [])
                if len(record_ids) != 1 or not record_ids[0]:
                    raise ValueError("Provide record_id exactly once")
                record_id = record_ids[0]
                if not re.fullmatch(r"(?:skill|equipment):[a-z0-9][a-z0-9-]*", record_id):
                    raise ValueError("record_id must identify a Skill or Equipment rule")
            except ValueError as exc:
                return WebResponse.json(
                    {"error": str(exc)}, status=HTTPStatus.BAD_REQUEST,
                    cache_control=cache_control,
                )
            if self.variant_usage is None:
                status = HTTPStatus.SERVICE_UNAVAILABLE
                payload = {
                    "error": "Rule variant usage is not published for this release."
                }
            else:
                items = [
                    group for group in self.variant_usage["variants"]
                    if group["variant"]["recordId"] == record_id
                ]
                items.sort(key=lambda group: group["variantKey"])
                payload = {
                    "formatVersion": 1,
                    "scope": "exact-reviewed-source-variants",
                    "recordId": record_id,
                    "sourceSnapshot": self.variant_usage["sourceSnapshot"],
                    "items": items,
                }
        elif path in {"/api/skills", "/api/equipment", "/api/weapons"}:
            cache_control = API_CACHE_CONTROL
            try:
                catalog = path.removeprefix("/api/")
                if catalog == "skills":
                    items = self.skill_catalog.list_skills()
                elif catalog == "equipment":
                    items = self.equipment_catalog.list_equipment()
                else:
                    items = self.database.list_catalog_items(catalog)
                    for item in items:
                        attach_public_catalog_slug(self.database, catalog, item)
                payload = {"items": items}
            except (OSError, ValueError, sqlite3.Error):
                LOGGER.exception("Could not read catalog")
                status = HTTPStatus.SERVICE_UNAVAILABLE
                payload = {"error": "Reference information is unavailable. Please try again."}
        elif path == "/api/traits":
            cache_control = API_CACHE_CONTROL
            try:
                payload = {"items": self.trait_catalog.list_traits()}
            except (OSError, ValueError, sqlite3.Error):
                LOGGER.exception("Could not read traits")
                status = HTTPStatus.SERVICE_UNAVAILABLE
                payload = {"error": "The traits are unavailable. Please try again."}
        elif path == "/api/states":
            cache_control = API_CACHE_CONTROL
            try:
                payload = {"items": self.state_catalog.list_states()}
            except (OSError, ValueError, sqlite3.Error):
                LOGGER.exception("Could not read states")
                status = HTTPStatus.SERVICE_UNAVAILABLE
                payload = {"error": "The states are unavailable. Please try again."}
        elif path == "/api/hacking-programs":
            cache_control = API_CACHE_CONTROL
            try:
                payload = {"items": self.hacking_program_catalog.list_programs()}
            except (OSError, ValueError, sqlite3.Error):
                LOGGER.exception("Could not read Hacking Programs")
                status = HTTPStatus.SERVICE_UNAVAILABLE
                payload = {"error": "The Hacking Programs are unavailable. Please try again."}
        elif path in {"/api/ammunition", "/api/labels", "/api/rules"}:
            cache_control = API_CACHE_CONTROL
            try:
                if path == "/api/ammunition":
                    catalog = self.ammunition_catalog
                elif path == "/api/labels":
                    catalog = self.label_catalog
                else:
                    catalog = self.general_rules_catalog
                payload = {"items": catalog.list_items()}
            except (OSError, ValueError, sqlite3.Error):
                LOGGER.exception("Could not read rules-reference catalog")
                status = HTTPStatus.SERVICE_UNAVAILABLE
                payload = {
                    "error": "Reference information is unavailable. Please try again."
                }
        elif match := SKILL_API_PATH.fullmatch(path):
            cache_control = API_CACHE_CONTROL
            try:
                identifier = match.group("identifier")
                skill_ref = int(identifier) if identifier.isdigit() else identifier
                payload = self.skill_catalog.get_skill(
                    skill_ref, expand_usage=self._presented_catalog_usage is None,
                )
                if payload is None:
                    status = HTTPStatus.NOT_FOUND
                    payload = {"error": "Skill not found"}
                else:
                    # The first enrichment detaches the complete catalog payload.
                    # Subsequent transforms own that copy, not the catalog cache.
                    payload = enrich_nested_unit_slugs(self.database, payload)
                    enrich_army_references(self.database, payload, in_place=True)
                    self.symbol_catalog.enrich_nested_units(payload, in_place=True)
                    enrich_rule_relation_references(
                        self.database, payload, in_place=True,
                        rules_database=self.rules_database,
                    )
                    enrich_maintained_text_references(
                        self.database, self.rules_database, payload,
                        scenario_id=(payload.get("scenario") or {}).get("id"),
                        additional_records=self._season_rule_records,
                        in_place=True,
                    )
                    if self._presented_catalog_usage is not None:
                        self._presented_catalog_usage.present_usage(payload)
                    payload["variant_usage_published"] = self.variant_usage is not None
                    payload["comparisons"] = self.catalog_comparisons.get(
                        f"/skills/{quote(str(payload.get('slug') or identifier), safe='')}", [],
                    )
            except (OSError, ValueError, sqlite3.Error):
                LOGGER.exception("Could not read skill")
                status = HTTPStatus.SERVICE_UNAVAILABLE
                payload = {"error": "The skill is unavailable. Please try again."}
        elif match := EQUIPMENT_API_PATH.fullmatch(path):
            cache_control = API_CACHE_CONTROL
            try:
                identifier = match.group("identifier")
                item_ref = int(identifier) if identifier.isdigit() else identifier
                payload = self.equipment_catalog.get_equipment(
                    item_ref, expand_usage=self._presented_catalog_usage is None,
                )
                if payload is None:
                    status = HTTPStatus.NOT_FOUND
                    payload = {"error": "Reference item not found"}
                else:
                    payload["hacking_programs"] = (
                        self.hacking_program_catalog.programs_for_equipment(
                            payload.get("slug") or payload["id"]
                        )
                    )
                    payload = self.trait_catalog.enrich_catalog_item(payload)
                    payload = self.catalog_rules.enrich_catalog_item("equipment", payload)
                    payload = enrich_nested_unit_slugs(self.database, payload)
                    enrich_army_references(self.database, payload, in_place=True)
                    self.symbol_catalog.enrich_nested_units(payload, in_place=True)
                    enrich_rule_relation_references(
                        self.database, payload, in_place=True,
                        rules_database=self.rules_database,
                    )
                    enrich_maintained_text_references(
                        self.database, self.rules_database, payload, in_place=True,
                    )
                    if self._presented_catalog_usage is not None:
                        self._presented_catalog_usage.present_usage(payload)
                    payload["variant_usage_published"] = self.variant_usage is not None
                    payload["comparisons"] = self.catalog_comparisons.get(
                        f"/equipment/{quote(str(payload.get('slug') or identifier), safe='')}", [],
                    )
            except (OSError, ValueError, sqlite3.Error):
                LOGGER.exception("Could not read reference item")
                status = HTTPStatus.SERVICE_UNAVAILABLE
                payload = {"error": "The reference item is unavailable. Please try again."}
        elif match := WEAPON_API_PATH.fullmatch(path):
            cache_control = API_CACHE_CONTROL
            try:
                identifier = match.group("identifier")
                item_ref = int(identifier) if identifier.isdigit() else identifier
                payload = self.database.get_catalog_item(
                    "weapons", item_ref, expand_usage=self._presented_catalog_usage is None,
                )
                if payload is None:
                    status = HTTPStatus.NOT_FOUND
                    payload = {"error": "Reference item not found"}
                else:
                    attach_public_catalog_slug(self.database, "weapons", payload)
                    payload = self.trait_catalog.enrich_catalog_item(payload)
                    payload = self.catalog_rules.enrich_catalog_item("weapons", payload)
                    local_rule_ids = frozenset(
                        rule["id"] for rule in payload.get("rules", [])
                    )
                    payload = enrich_nested_unit_slugs(self.database, payload)
                    payload = enrich_army_references(self.database, payload)
                    payload = self.symbol_catalog.enrich_nested_units(payload)
                    payload = enrich_rule_relation_references(
                        self.database, payload, local_rule_ids=local_rule_ids,
                        rules_database=self.rules_database,
                    )
                    payload = enrich_maintained_text_references(
                        self.database, self.rules_database, payload,
                        local_rule_ids=local_rule_ids,
                    )
                    if self._presented_catalog_usage is not None:
                        self._presented_catalog_usage.present_usage(payload)
                    attach_weapon_profile_citations(payload, self.weapon_profile_citations)
                    payload["comparisons"] = self.catalog_comparisons.get(
                        f"/weapons/{quote(str(payload.get('slug') or identifier), safe='')}", [],
                    )
            except (OSError, ValueError, sqlite3.Error):
                LOGGER.exception("Could not read reference item")
                status = HTTPStatus.SERVICE_UNAVAILABLE
                payload = {"error": "The reference item is unavailable. Please try again."}
        elif match := TRAIT_API_PATH.fullmatch(path):
            cache_control = API_CACHE_CONTROL
            try:
                payload = self.trait_catalog.get_trait(match.group("identifier"))
                if payload is None:
                    status = HTTPStatus.NOT_FOUND
                    payload = {"error": "Trait not found"}
                else:
                    payload = enrich_nested_unit_slugs(self.database, payload)
                    payload = enrich_army_references(self.database, payload)
                    payload = self.symbol_catalog.enrich_nested_units(payload)
                    payload = enrich_rule_relation_references(
                        self.database, payload, rules_database=self.rules_database,
                    )
                    payload = enrich_maintained_text_references(
                        self.database, self.rules_database, payload
                    )
            except (OSError, ValueError, sqlite3.Error):
                LOGGER.exception("Could not read trait")
                status = HTTPStatus.SERVICE_UNAVAILABLE
                payload = {"error": "The trait is unavailable. Please try again."}
        elif match := STATE_API_PATH.fullmatch(path):
            cache_control = API_CACHE_CONTROL
            try:
                payload = self.state_catalog.get_state(match.group("identifier"))
                if payload is None:
                    status = HTTPStatus.NOT_FOUND
                    payload = {"error": "State not found"}
                else:
                    payload = enrich_rule_relation_references(
                        self.database, payload, rules_database=self.rules_database,
                    )
                    payload = enrich_maintained_text_references(
                        self.database, self.rules_database, payload,
                        additional_records=self._season_rule_records,
                    )
            except (OSError, ValueError, sqlite3.Error):
                LOGGER.exception("Could not read state")
                status = HTTPStatus.SERVICE_UNAVAILABLE
                payload = {"error": "The state is unavailable. Please try again."}
        elif match := HACKING_PROGRAM_API_PATH.fullmatch(path):
            cache_control = API_CACHE_CONTROL
            try:
                identifier = match.group("identifier")
                program_ref = int(identifier) if identifier.isdigit() else identifier
                payload = self.hacking_program_catalog.get_program(program_ref)
                if payload is None:
                    status = HTTPStatus.NOT_FOUND
                    payload = {"error": "Hacking Program not found"}
                else:
                    payload = enrich_rule_relation_references(
                        self.database, payload, rules_database=self.rules_database,
                    )
                    payload = enrich_maintained_text_references(
                        self.database, self.rules_database, payload
                    )
            except (OSError, ValueError, sqlite3.Error):
                LOGGER.exception("Could not read Hacking Program")
                status = HTTPStatus.SERVICE_UNAVAILABLE
                payload = {"error": "The Hacking Program is unavailable. Please try again."}
        elif match := AMMUNITION_API_PATH.fullmatch(path):
            cache_control = API_CACHE_CONTROL
            try:
                payload = self.ammunition_catalog.get_item(match.group("identifier"))
                if payload is None:
                    status = HTTPStatus.NOT_FOUND
                    payload = {"error": "Ammunition not found"}
                else:
                    payload = enrich_rule_relation_references(
                        self.database, payload, rules_database=self.rules_database,
                    )
                    payload = enrich_maintained_text_references(
                        self.database, self.rules_database, payload
                    )
            except (OSError, ValueError, sqlite3.Error):
                LOGGER.exception("Could not read Ammunition")
                status = HTTPStatus.SERVICE_UNAVAILABLE
                payload = {
                    "error": "The Ammunition reference is unavailable. Please try again."
                }
        elif match := RULE_API_PATH.fullmatch(path):
            cache_control = API_CACHE_CONTROL
            try:
                payload = self.general_rules_catalog.get_item(match.group("identifier"))
                if payload is None:
                    status = HTTPStatus.NOT_FOUND
                    payload = {"error": "General rule not found"}
                else:
                    payload = enrich_rule_relation_references(
                        self.database, payload, rules_database=self.rules_database,
                    )
                    payload = enrich_maintained_text_references(
                        self.database, self.rules_database, payload
                    )
            except (OSError, ValueError, sqlite3.Error):
                LOGGER.exception("Could not read General Rule")
                status = HTTPStatus.SERVICE_UNAVAILABLE
                payload = {
                    "error": "The General Rules reference is unavailable. Please try again."
                }
        elif match := LABEL_API_PATH.fullmatch(path):
            cache_control = API_CACHE_CONTROL
            try:
                payload = self.label_catalog.get_item(match.group("identifier"))
                if payload is None:
                    status = HTTPStatus.NOT_FOUND
                    payload = {"error": "Label not found"}
                else:
                    payload["description_tokens"] = maintained_text_tokens(
                        self.database, self.rules_database, payload["description"]
                    )
                    used_by: list[dict[str, str]] = []
                    seen_hrefs: set[str] = set()
                    if self.rules_database is not None:
                        for record in self.rules_database.composed_records_using_label(
                            payload["id"]
                        ):
                            domain = public_rule_record_domain(record)
                            if domain is None:
                                continue
                            href = _public_reference_href(
                                rule_record_public_reference(self.database, record)
                            )
                            if href is None or href in seen_hrefs:
                                continue
                            seen_hrefs.add(href)
                            used_by.append(
                                {
                                    "catalog": domain.slug,
                                    "catalog_name": domain.plural_name,
                                    "name": str(record["name"]),
                                    "href": href,
                                }
                            )
                    payload["used_by"] = sorted(
                        used_by,
                        key=lambda item: (
                            item["catalog_name"].casefold(),
                            item["name"].casefold(),
                            item["href"],
                        ),
                    )
            except (OSError, ValueError, sqlite3.Error):
                LOGGER.exception("Could not read Label")
                status = HTTPStatus.SERVICE_UNAVAILABLE
                payload = {
                    "error": "The Label reference is unavailable. Please try again."
                }
        elif path == "/api/scenarios":
            cache_control = API_CACHE_CONTROL
            try:
                params = _validated_query_params(
                    query_string, {"collection", "revision", "cache_bust"}
                )
                collection, revision = _scenario_selection(params)
            except ValueError as exc:
                return WebResponse.json(
                    {"error": str(exc)},
                    status=HTTPStatus.BAD_REQUEST,
                    cache_control=cache_control,
                )
            try:
                items = [
                    _enrich_scenario_api_item(
                        self.database,
                        self.rules_database,
                        item,
                    )
                    for item in self.scenario_catalog.list_scenarios(
                        collection=collection, revision=revision
                    )
                ]
                payload = {
                    "items": items,
                    "collections": self.scenario_catalog.list_collections(),
                }
            except (OSError, ValueError, sqlite3.Error):
                LOGGER.exception("Could not read scenarios")
                status = HTTPStatus.SERVICE_UNAVAILABLE
                payload = {
                    "error": "Scenario information is unavailable. Please try again."
                }
        elif match := SCENARIO_MAP_API_PATH.fullmatch(path):
            cache_control = API_CACHE_CONTROL
            try:
                (
                    army_points, distance_unit, theme, palette, collection, revision,
                ) = _scenario_map_options(query_string)
            except ValueError as exc:
                return WebResponse.json(
                    {"error": str(exc)},
                    status=HTTPStatus.BAD_REQUEST,
                    cache_control=cache_control,
                )
            try:
                identifier = match.group("identifier")
                summary = _scenario_summary(
                    self.scenario_catalog, identifier,
                    collection=collection, revision=revision,
                )
                if summary is None:
                    return WebResponse.json(
                        {"error": "Scenario not found"},
                        status=HTTPStatus.NOT_FOUND,
                        cache_control=cache_control,
                    )
                if not summary["supported_army_points"] and army_points is not None:
                    return WebResponse.json(
                        {"error": "Fixed scenario does not accept Army Points"},
                        status=HTTPStatus.BAD_REQUEST,
                        cache_control=cache_control,
                    )
                if (
                    summary["supported_army_points"]
                    and army_points not in summary["supported_army_points"]
                ):
                    supported = ", ".join(
                        str(value) for value in summary["supported_army_points"]
                    )
                    return WebResponse.json(
                        {
                            "error": (
                                f"This scenario does not support {army_points} Army Points. "
                                f"Supported values: {supported}."
                            )
                        },
                        status=HTTPStatus.BAD_REQUEST,
                        cache_control=cache_control,
                    )
                scenario = self.scenario_catalog.get_scenario(
                    identifier,
                    army_points=army_points,
                    collection=collection,
                    revision=revision,
                )
                if scenario is None:
                    return WebResponse.json(
                        {"error": "Scenario not found"},
                        status=HTTPStatus.NOT_FOUND,
                        cache_control=cache_control,
                    )
                geometry = parse_scenario_geometry(scenario["placement"]["geometry"])
                svg = render_scenario_map_svg(
                    geometry, distance_unit=distance_unit, theme=theme, palette=palette,
                )
                return WebResponse(
                    body=svg.encode("utf-8"),
                    content_type="image/svg+xml; charset=utf-8",
                    cache_control=cache_control,
                )
            except (OSError, ValueError, sqlite3.Error):
                LOGGER.exception("Could not render scenario map")
                return WebResponse.json(
                    {"error": "Scenario map is unavailable. Please try again."},
                    status=HTTPStatus.SERVICE_UNAVAILABLE,
                    cache_control=cache_control,
                )
        elif match := SCENARIO_API_PATH.fullmatch(path):
            cache_control = API_CACHE_CONTROL
            try:
                army_points, collection, revision = _scenario_army_points(query_string)
            except ValueError as exc:
                return WebResponse.json(
                    {"error": str(exc)},
                    status=HTTPStatus.BAD_REQUEST,
                    cache_control=cache_control,
                )
            try:
                identifier = match.group("identifier")
                summary = _scenario_summary(
                    self.scenario_catalog, identifier,
                    collection=collection, revision=revision,
                )
                if summary is None:
                    status = HTTPStatus.NOT_FOUND
                    payload = {"error": "Scenario not found"}
                elif not summary["supported_army_points"] and army_points is not None:
                    status = HTTPStatus.BAD_REQUEST
                    payload = {"error": "Fixed scenario does not accept Army Points"}
                elif (
                    summary["supported_army_points"]
                    and army_points not in summary["supported_army_points"]
                ):
                    status = HTTPStatus.BAD_REQUEST
                    supported = ", ".join(
                        str(value) for value in summary["supported_army_points"]
                    )
                    payload = {
                        "error": (
                            f"This scenario does not support {army_points} Army Points. "
                            f"Supported values: {supported}."
                        )
                    }
                else:
                    payload = self.scenario_catalog.get_scenario(
                        identifier,
                        army_points=army_points,
                        collection=collection,
                        revision=revision,
                    )
                    if payload is None:
                        status = HTTPStatus.NOT_FOUND
                        payload = {"error": "Scenario not found"}
                    else:
                        payload = _enrich_scenario_api_item(
                            self.database,
                            self.rules_database,
                            payload,
                        )
                        publication = payload["publication"]
                        href = scenario_comparison_href(
                            payload["slug"], publication["collection_id"], publication["revision"],
                        )
                        payload["comparisons"] = self.catalog_comparisons.get(href, [])
                        if publication["collection_id"].startswith("its-"):
                            payload["season_rules"] = self._season_rule_cards(
                                publication["collection_id"], publication["revision"],
                            )
            except (OSError, ValueError, sqlite3.Error):
                LOGGER.exception("Could not read scenario")
                status = HTTPStatus.SERVICE_UNAVAILABLE
                payload = {
                    "error": "Scenario information is unavailable. Please try again."
                }
        elif path == "/api/armies":
            cache_control = API_CACHE_CONTROL
            try:
                items = [dict(item) for item in self.database.list_armies()]
                for item in items:
                    attach_public_army_slug(self.database, item)

                current_by_id = {item["id"]: item for item in items}
                for legacy_army in self.legacy_armies:
                    if legacy_army.id in current_by_id:
                        raise ValueError(
                            f"Legacy Army {legacy_army.id} overlaps a current Army identity"
                        )
                    items.append(legacy_army.as_api_item())

                items.sort(key=lambda item: int(item["id"]))
                armies_by_id = {item["id"]: item for item in items}
                for item in items:
                    item["out_of_catalog"] = army_overview_out_of_catalog(
                        item, armies_by_id=armies_by_id
                    )
                    item["overview_group"] = army_overview_group(
                        item, armies_by_id=armies_by_id
                    )
                    item["overview_description"] = army_overview_description(
                        item,
                        armies_by_id=armies_by_id,
                        summaries=self.army_overview_summaries,
                    )
                payload = enrich_army_references(self.database, {"items": items})
                self.symbol_catalog.enrich_armies(payload["items"])
            except (OSError, ValueError, sqlite3.Error):
                LOGGER.exception("Could not read armies")
                status = HTTPStatus.SERVICE_UNAVAILABLE
                payload = {"error": "Army information is unavailable. Please try again."}
        elif path == "/api/visible-unit-ids":
            cache_control = API_CACHE_CONTROL
            try:
                filters = _unit_query(query_string)
            except ValueError as exc:
                return WebResponse.json(
                    {"error": str(exc)}, status=HTTPStatus.BAD_REQUEST,
                    cache_control=cache_control,
                )
            try:
                payload = {
                    "ids": self.database.visible_unit_ids(
                        mercs=filters["mercs"],
                        specops=filters["specops"],
                        teamops=filters["teamops"],
                        reinforcement=filters["reinforcement"],
                    )
                }
            except (OSError, ValueError, sqlite3.Error):
                LOGGER.exception("Could not read visible unit IDs")
                status = HTTPStatus.SERVICE_UNAVAILABLE
                payload = {"error": "Unit information is unavailable. Please try again."}
        elif path == "/api/unit-filters":
            cache_control = API_CACHE_CONTROL
            try:
                include_catalogs = _flag(parse_qs(query_string, keep_blank_values=True), "catalogs")
            except ValueError as exc:
                return WebResponse.json(
                    {"error": str(exc)}, status=HTTPStatus.BAD_REQUEST,
                    cache_control=cache_control,
                )
            try:
                payload = enrich_unit_filter_presentation(
                    self.database.list_unit_filter_values(),
                    filter_semantics=self.database.unit_filter_semantics(),
                )
                if include_catalogs:
                    payload["catalogs"] = self._unit_filter_catalogs()
            except (OSError, ValueError, sqlite3.Error):
                LOGGER.exception("Could not read Unit filter values")
                status = HTTPStatus.SERVICE_UNAVAILABLE
                payload = {"error": "Unit information is unavailable. Please try again."}
        elif path == "/api/units":
            cache_control = API_CACHE_CONTROL
            try:
                query = _unit_query(query_string, allow_view=True)
                explorer_view = query.pop("_explorer_view")
            except ValueError as exc:
                status = HTTPStatus.BAD_REQUEST
                payload = {"error": str(exc)}
            else:
                equipment_selection = query.get("equipment_id")
                try:
                    logical_unit_ids = None
                    if isinstance(equipment_selection, tuple):
                        encoded = {
                            ref: self.equipment_catalog.characteristic_filter_id_for_equipment(ref)
                            for ref in equipment_selection
                            if self.equipment_catalog.logical_unit_ids_for_filter(ref) is not None
                        }
                        if encoded:
                            if any(value is None for value in encoded.values()):
                                raise ValueError(
                                    "Equipment filter cannot resolve its Characteristic"
                                )
                            query["_equipment_characteristic_ids"] = tuple(
                                sorted(
                                    value for value in set(encoded.values()) if value is not None
                                )
                            )
                            ordinary = tuple(
                                ref for ref in equipment_selection if ref not in encoded
                            )
                            query["equipment_id"] = (
                                ordinary if len(ordinary) > 1
                                else ordinary[0] if ordinary else None
                            )
                    else:
                        logical_unit_ids = self.equipment_catalog.logical_unit_ids_for_filter(
                            equipment_selection
                            if isinstance(equipment_selection, (int, str))
                            else None
                        )
                        if logical_unit_ids is not None:
                            query["equipment_id"] = None
                    specialist = query.pop("specialist")
                    if specialist:
                        if self.rules_database is None:
                            raise ValueError("Specialist filter requires published rules data")
                        projection = self.database.catalog_projection
                        qualifying = (
                            projection.specialist_candidates(specialist)
                            if projection is not None else None
                        )
                        if qualifying is None:
                            qualifying = candidate_unit_ids(
                                self.database, self.rules_database, specialist,
                            )
                        logical_unit_ids = (
                            qualifying if logical_unit_ids is None
                            else logical_unit_ids & qualifying
                        )
                    if logical_unit_ids is not None:
                        query["_logical_unit_ids"] = frozenset(logical_unit_ids)
                    payload = self.database.list_units(**query)
                    if "army_usage_counts" in payload:
                        encoded_ids = (
                            self.equipment_catalog.presentation_equipment_characteristic_ids()
                        )

                        def public_counts(source: dict[str, dict[str, int]]) -> dict:
                            counts = {
                                catalog: dict(values) for catalog, values in source.items()
                                if catalog != "equipment_characteristics"
                            }
                            characteristics = source["equipment_characteristics"]
                            for slug, source_id in encoded_ids.items():
                                if str(source_id) in characteristics:
                                    counts["equipment"][slug] = characteristics[str(source_id)]
                            return counts

                        def public_prospective(source: dict[str, dict[str, int]]) -> dict:
                            counts = {catalog: dict(values) for catalog, values in source.items()}
                            for slug, source_id in encoded_ids.items():
                                key = f"characteristic:{source_id}"
                                counts["equipment"][slug] = counts["equipment"].get(key, 0)
                            counts["equipment"] = {
                                key: count for key, count in counts["equipment"].items()
                                if not key.startswith("characteristic:")
                            }
                            return counts

                        baseline = self.database.list_units(
                            limit=1, include_usage_counts=True,
                            matching_scope=query["matching_scope"],
                            include_raw_usage_counts=query["matching_scope"] is None,
                            **{key: query[key] for key in (
                                "mercs", "specops", "teamops", "reinforcement"
                            )},
                        )
                        if "prospective_counts" in payload:
                            # Repository results are cached; never replace their raw counts.
                            payload = {
                                **payload,
                                "prospective_counts": public_prospective(
                                    payload["prospective_counts"]
                                ),
                            }
                        payload = {
                            **payload,
                            **(
                                {"usage_counts": public_counts(payload["usage_counts"])}
                                if "usage_counts" in payload else {}
                            ),
                            "baseline_usage_counts": (
                                public_counts(baseline["usage_counts"])
                                if query["matching_scope"] is None
                                else {
                                    catalog: {key: value for key, value in counts.items() if value}
                                    for catalog, counts in public_prospective(
                                        baseline["prospective_counts"]
                                    ).items()
                                }
                            ),
                        }
                    payload = {
                        **payload,
                        "items": enrich_unit_items(self.database, payload["items"]),
                    }
                    payload = enrich_army_references(self.database, payload)
                    self.symbol_catalog.enrich_units(payload["items"])
                    enrich_unit_list_presentation(payload["items"])
                    if query["extended"]:
                        enabled_flags = frozenset(
                            flag for flag in OPTIONAL_AVAILABILITY_FLAGS if query[flag]
                        )
                        profiles = self.database.general_profiles(
                            [item["id"] for item in payload["items"]], enabled_flags,
                        ) if self.variant_usage is not None else None
                        for item in payload["items"]:
                            item["general_profiles"] = (
                                profiles[item["id"]] if profiles is not None
                                else self._extended_profiles(item["id"], enabled_flags)
                            )
                        if explorer_view:
                            payload["items"] = [explorer_unit(item) for item in payload["items"]]
                except ArmySelectionError:
                    status = HTTPStatus.BAD_REQUEST
                    payload = {"error": "Choose a playable Army list to browse its units."}
                except (OSError, ValueError, sqlite3.Error):
                    LOGGER.exception("Could not read units")
                    status = HTTPStatus.SERVICE_UNAVAILABLE
                    payload = {"error": "Unit information is unavailable. Please try again."}
        elif match := UNIT_API_PATH.fullmatch(path):
            cache_control = API_CACHE_CONTROL if self.unit_histories is None else "no-store"
            try:
                optional_filters, requested_army, include_history, comparison = (
                    _unit_detail_presentation_query(query_string)
                )
            except ValueError as exc:
                return WebResponse.json(
                    {"error": str(exc)}, status=HTTPStatus.BAD_REQUEST,
                    cache_control=cache_control,
                )
            try:
                identifier = match.group("identifier")
                unit_ref = int(identifier) if identifier.isdigit() else identifier
                payload = self.database.get_unit(unit_ref)
                if payload is not None:
                    flags = frozenset(flag for flag, enabled in optional_filters.items() if enabled)
                    profiles = self.database.general_profiles(
                        [payload["id"]], flags, for_detail=True,
                    ) if self.variant_usage is not None else None
                    payload = self._present_unit(
                        payload, optional_filters=optional_filters, requested_army=requested_army,
                        materialized_general_profiles=(
                            profiles[payload["id"]] if profiles is not None else None
                        ),
                    )
                if payload is not None and include_history:
                    if self.unit_histories is not None:
                        attach_unit_history(payload, self.unit_histories)
                    elif (history := self.database.unit_history(payload["id"])) is not None:
                        attach_unit_history(payload, {str(payload["id"]): history})
                if payload is not None and comparison:
                    payload = comparison_unit(payload)
                if payload is None:
                    status = HTTPStatus.NOT_FOUND
                    payload = {"error": "Unit not found"}
            except (OSError, ValueError, sqlite3.Error):
                LOGGER.exception("Could not read unit")
                status = HTTPStatus.SERVICE_UNAVAILABLE
                payload = {"error": "Unit information is unavailable. Please try again."}
        else:
            status = HTTPStatus.NOT_FOUND
            payload = {"error": "Resource not found"}

        return WebResponse.json(payload, status=status, cache_control=cache_control)
