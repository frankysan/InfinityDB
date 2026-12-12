"""Build and inspect an isolated ITS season database, independent of the serving set.

The database has one explicit season owner. The current complete runtime
registers ITS 18; other season IDs may be built for isolated acceptance tests
without silently changing the production publication set.
"""
from __future__ import annotations

import hashlib
import json
import os
import sqlite3
import tempfile
from contextlib import closing
from pathlib import Path
from typing import Any

from .curated import load_curated_document
from .its_source_family import project_its_source_family
from .scenario_components import compose_scenario_document
from .scenario_definition import parse_scenario_definition_record
from .sqlite_determinism import (
    configure_deterministic_sqlite,
    normalize_sqlite_header,
    vacuum_deterministic_sqlite,
)

ITS_APPLICATION_ID = 0x49445331  # "IDS1", distinct from Rules/Army databases
ITS_SCHEMA_VERSION = 2
ITS_METADATA_TABLE = "__its_metadata"
DEFAULT_CORE_REVISION = "5.3"


def _canonical(value: Any) -> bytes:
    return json.dumps(
        value, sort_keys=True, ensure_ascii=False, separators=(",", ":"), allow_nan=False,
    ).encode("utf-8")


def _digest(value: Any) -> str:
    return hashlib.sha256(_canonical(value)).hexdigest()


def _file_sha(path: Path) -> str:
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def _builder_revision() -> str:
    """Bind the output to the relevant parser/exporter code, not host paths."""
    modules = (
        "its_season_database.py", "its_source_family.py", "curated.py", "scenario_components.py",
        "scenario_reuse.py",
        "scenario_definition.py", "scenario_mission.py", "scenario_geometry.py",
        "template_dimensions.py",
        "sqlite_determinism.py",
    )
    directory = Path(__file__).resolve().parent
    fingerprints = {
        name: hashlib.sha256((directory / name).read_bytes().replace(b"\r\n", b"\n")).hexdigest()
        for name in modules
    }
    return _digest(fingerprints)


def _input_identity(source: Path, document: dict[str, Any], core_revision: str) -> dict[str, Any]:
    collection = document["collection"]
    scenario_set = document["scenarioCollection"]
    return {
        "sourceCollectionId": collection["id"],
        "sourceSha256": hashlib.sha256(source.read_bytes().replace(b"\r\n", b"\n")).hexdigest(),
        "seasonId": scenario_set["id"],
        "seasonRevision": scenario_set["revision"],
        "effectiveFrom": collection["effectiveFrom"],
        "requiredCoreRulesRevision": core_revision,
        "builderRevision": _builder_revision(),
        "schemaVersion": ITS_SCHEMA_VERSION,
        **({"sharedScenarioLibrary": document["sharedScenarioLibrary"]}
           if "sharedScenarioLibrary" in document else {}),
        "sources": [
            {"id": entry["id"], "sha256": entry.get("sha256")}
            for entry in document["sources"]
        ],
    }


def _validate_season_policy(
    policy: dict[str, Any], *, season_id: str, revision: str, source_ids: set[str],
) -> None:
    """Validate ITS-only published event policy data, never core definitions."""
    from datetime import date

    from .domain_slugs import require_domain_slug, validate_typed_domain_id

    if not isinstance(policy, dict) or set(policy) != {
        "id", "title", "target", "applicability", "effect", "citations", "review",
    }:
        raise ValueError("ITS season policy requires exact maintained fields")
    identity = require_domain_slug(policy["id"], context="ITS season policy")
    context = f"ITS season policy {identity!r}"
    if not isinstance(policy["title"], str) or not policy["title"].strip():
        raise ValueError(f"{context}: title is required")
    target = policy["target"]
    if not isinstance(target, dict) or set(target) != {"domain", "recordId"}:
        raise ValueError(f"{context}: invalid target reference")
    if target["domain"] != "rules-n5":
        raise ValueError(f"{context}: target must explicitly reference rules-n5")
    record_id = target["recordId"]
    if not isinstance(record_id, str) or ":" not in record_id:
        raise ValueError(f"{context}: target requires a typed record ID")
    kind = record_id.partition(":")[0]
    if kind not in {"skill", "rule"}:
        raise ValueError(f"{context}: unsupported target kind")
    validate_typed_domain_id(record_id, expected_domain=kind, context=context)
    applicability = policy["applicability"]
    if not isinstance(applicability, dict) or set(applicability) != {
        "seasonId", "revision", "context",
    }:
        raise ValueError(f"{context}: invalid applicability")
    if (
        applicability["seasonId"] != season_id
        or applicability["revision"] != revision
        or applicability["context"] not in {
            "official-tournament", "team-ops-extra", "reinforcements-extra",
        }
    ):
        raise ValueError(f"{context}: not applicable to the selected ITS publication")
    effect = policy["effect"]
    if (
        not isinstance(effect, dict) or set(effect) != {"kind", "text"}
        or effect["kind"] not in {"prohibited", "optional-availability"}
        or not isinstance(effect["text"], str) or not effect["text"].strip()
    ):
        raise ValueError(f"{context}: invalid effect")
    citations = policy["citations"]
    if not isinstance(citations, list) or not citations:
        raise ValueError(f"{context}: requires official source citations")
    for citation in citations:
        if (
            not isinstance(citation, dict)
            or set(citation) != {"sourceId", "page", "section"}
            or citation["sourceId"] not in source_ids
            or type(citation["page"]) is not int or citation["page"] <= 0
            or not isinstance(citation["section"], str) or not citation["section"].strip()
        ):
            raise ValueError(f"{context}: invalid source citation")
    review = policy["review"]
    if not isinstance(review, dict) or set(review) != {"status", "reviewedOn"}:
        raise ValueError(f"{context}: invalid review metadata")
    if review["status"] != "reviewed":
        raise ValueError(f"{context}: requires source review")
    try:
        if date.fromisoformat(review["reviewedOn"]).isoformat() != review["reviewedOn"]:
            raise ValueError("noncanonical date")
    except (TypeError, ValueError) as exc:
        raise ValueError(f"{context}: invalid review date") from exc



def _validate_season_skill(
    record: dict[str, Any], *, season_id: str, revision: str,
) -> None:
    """Validate standalone ITS Skills without inventing scenario applicability."""
    from .domain_slugs import validate_typed_domain_id

    validate_typed_domain_id(
        record["id"], expected_domain="skill", context="ITS season Skill",
    )
    facts = record.get("facts")
    required = {
        "category", "typeIds", "requirements", "effects", "restrictions", "applicability",
    }
    if (not isinstance(facts, dict) or set(facts) - (required | {"clarifications", "sourceLabels"})
            or required - set(facts)):
        raise ValueError("ITS season Skill requires typed declaration, effects and applicability")
    if facts["category"] not in {"common-skill", "special-skill"}:
        raise ValueError("ITS season Skill must be Common or Special, not scenario-scoped")
    labels = facts.get("sourceLabels", [])
    if (not isinstance(labels, list)
            or any(not isinstance(label, str) or not label.strip()
                   or label != label.strip() for label in labels)
            or len(labels) != len(set(labels))):
        raise ValueError("ITS season Skill has invalid source labels")
    types = facts["typeIds"]
    if (not isinstance(types, list) or len(types) != 1
            or types[0] not in {
                "basic-short-skill", "short-skill", "short-movement-skill", "automatic",
            }):
        raise ValueError("ITS season Skill requires one supported declaration category")
    for field in ("requirements", "effects", "restrictions", "clarifications"):
        values = facts.get(field, [])
        if (not isinstance(values, list)
                or (field == "effects" and not values)
                or any(not isinstance(value, str) or not value.strip()
                       or value != value.strip() for value in values)):
            raise ValueError(f"ITS season Skill has invalid {field}")
    applicability = facts["applicability"]
    if (
        not isinstance(applicability, dict)
        or set(applicability) != {"context", "revision"}
        or applicability["revision"] != revision
        or applicability["context"] not in {"season", "team-ops-extra"}
    ):
        raise ValueError("ITS season Skill requires exact current-revision applicability")
    if record["scope"] != {"game": "N5", "seasons": [season_id]}:
        raise ValueError("ITS season Skill must not acquire scenario or cross-season scope")
    if record["composition"] != {"role": "definition"} or record.get("armyLinks"):
        raise ValueError("ITS season Skill cannot redefine an Army Skill")
    if not record.get("citations") or record.get("review", {}).get("status") != "reviewed":
        raise ValueError("ITS season Skill requires reviewed source citations")


def _validate_season_state(
    record: dict[str, Any], *, season_id: str, revision: str,
) -> None:
    """A season State is not a core State and never has scenario membership."""
    from .domain_slugs import validate_typed_domain_id

    validate_typed_domain_id(
        record["id"], expected_domain="state", context="ITS season State",
    )
    facts = record.get("facts")
    required = {"category", "requirements", "effects", "restrictions", "applicability"}
    if (not isinstance(facts, dict) or required - set(facts)
            or set(facts) - (required | {"clarifications", "stateSections"})):
        raise ValueError("ITS season State requires complete typed State facts")
    if facts["category"] != "state":
        raise ValueError("ITS season State must have state category")
    for field in ("requirements", "effects", "restrictions", "clarifications"):
        values = facts.get(field, [])
        if (not isinstance(values, list)
                or (field == "effects" and not values)
                or any(not isinstance(value, str) or not value.strip()
                       or value.strip() != value for value in values)):
            raise ValueError(f"ITS season State has invalid {field}")
    if facts["applicability"] != {"context": "season", "revision": revision}:
        raise ValueError("ITS season State requires exact revision applicability")
    if record["scope"] != {"game": "N5", "seasons": [season_id]}:
        raise ValueError("ITS season State must not acquire core or scenario scope")
    if record["composition"] != {"role": "definition"} or record.get("armyLinks"):
        raise ValueError("ITS season State cannot redefine an Army record")
    if not record.get("citations") or record.get("review", {}).get("status") != "reviewed":
        raise ValueError("ITS season State requires reviewed source citations")


def _validate_season_rule(
    record: dict[str, Any], *, season_id: str, revision: str,
) -> None:
    if record["id"] == "rule:resilience-operations":
        _validate_season_extra(record, season_id=season_id, revision=revision)
        return
    if record["id"] != "rule:tactical-support":
        _validate_season_reference_rule(record, season_id=season_id, revision=revision)
        return
    facts = record.get("facts")
    if (
        not isinstance(facts, dict)
        or set(facts) != {"category", "applicability", "effects", "restrictions",
                          "options", "sourceNotes"}
        or facts["category"] != "basic-rule"
        or facts["applicability"] != {"context": "tactical-support", "revision": revision}
        or season_id not in {"its-16", "its-17"}
        or record["scope"] != {"game": "N5", "seasons": [season_id]}
        or record["composition"] != {"role": "definition"}
        or record.get("armyLinks")
        or not record.get("citations")
        or record.get("review", {}).get("status") != "reviewed"
    ):
        raise ValueError("Tactical Support requires season-local reviewed rule facts")
    for key in ("effects", "restrictions", "sourceNotes"):
        entries = facts[key]
        if not isinstance(entries, list) or not entries or any(
            not isinstance(entry, str) or not entry.strip() for entry in entries
        ):
            raise ValueError(f"Tactical Support requires {key}")
    options = facts["options"]
    names: set[str] = set()
    if not isinstance(options, list) or not options:
        raise ValueError("Tactical Support requires options")
    for option in options:
        if (
            not isinstance(option, dict)
            or set(option) != {"name", "effect", "timing"}
            or any(not isinstance(v, str) or not v.strip() for v in option.values())
            or option["name"] in names
        ):
            raise ValueError("Invalid Tactical Support option")
        names.add(option["name"])


def _validate_season_reference_rule(
    record: dict[str, Any], *, season_id: str, revision: str,
) -> None:
    """Validate standalone prose rules without admitting core or scenario definitions."""
    from .domain_slugs import validate_typed_domain_id

    validate_typed_domain_id(
        record["id"], expected_domain="rule", context="ITS season Rule",
    )
    facts = record.get("facts")
    required = {"category", "applicability", "effects", "restrictions"}
    extra_ids = {
        "rule:escalation-tournament", "rule:free-game", "rule:soldiers-of-fortune",
        "rule:direct-action", "rule:reinforcements-extra",
    }
    if season_id == "its-17":
        extra_ids.add("rule:spec-ops-extra")
    if season_id == "its-18":
        extra_ids.add("rule:team-ops-extra")
    identifier = record["id"]
    is_extra = identifier in extra_ids
    extra_context = identifier.removeprefix("rule:").removesuffix("-extra") + "-extra"
    contexts = (extra_context,) if is_extra else ("season", "official-tournament")
    if (
        not isinstance(facts, dict) or required - set(facts)
        or set(facts) - (required | {"requirements", "clarifications", "sourceNotes"})
        or facts["category"] != ("optional-extra" if is_extra else "basic-rule")
        or facts["applicability"] not in [
            {"context": context, "revision": revision} for context in contexts
        ]
        or record["scope"] != {"game": "N5", "seasons": [season_id]}
        or record["composition"] != {"role": "definition"}
        or record.get("armyLinks")
        or not record.get("citations")
        or record.get("review", {}).get("status") != "reviewed"
    ):
        raise ValueError("ITS season Rule requires exact season-local reviewed applicability")
    for key in ("requirements", "effects", "restrictions", "clarifications", "sourceNotes"):
        values = facts.get(key, [])
        if (not isinstance(values, list) or (key == "effects" and not values)
                or any(not isinstance(v, str) or not v.strip() or v.strip() != v
                       for v in values)):
            raise ValueError(f"ITS season Rule has invalid {key}")


def _validate_season_extra(
    record: dict[str, Any], *, season_id: str, revision: str,
) -> None:
    """Keep a tournament Extra separate from scenario memberships and core rules."""
    from .domain_slugs import require_domain_slug, validate_typed_domain_id

    validate_typed_domain_id(
        record["id"], expected_domain="rule", context="ITS tournament Extra",
    )
    facts = record.get("facts")
    fields = {
        "category", "applicability", "tacticalObjectives", "battleConditions",
        "gameSizes", "tacticalElements", "glossary", "effects", "restrictions",
        "sourceNotes",
    }
    if not isinstance(facts, dict) or set(facts) != fields:
        raise ValueError("ITS tournament Extra requires complete typed Extra facts")
    if facts["category"] != "optional-extra":
        raise ValueError("ITS tournament Extra must be an optional-extra Rule")
    context = facts["applicability"]
    if (
        not isinstance(context, dict)
        or set(context) != {"context", "revision"}
        or context["context"] != "resilience-operations-extra"
        or context["revision"] != revision
    ):
        raise ValueError("ITS tournament Extra must pin its season revision and context")
    for key, required in (
        ("tacticalObjectives", {
            "draw", "discard", "maxPointsPerCard", "completionMinimum",
            "moreCompletedBonus", "commandTokenRedraw", "revealPerRound",
            "priorityTargetFirst", "privateUntilRevealed",
        }),
        ("battleConditions", {
            "draw", "discard", "appliesToBoth", "wholeGame", "duplicateResolution",
            "stackMovementBonuses",
        }),
    ):
        item = facts[key]
        if not isinstance(item, dict) or set(item) != required:
            raise ValueError(f"ITS tournament Extra requires complete {key}")
    objectives = facts["tacticalObjectives"]
    conditions = facts["battleConditions"]
    if (
        any(type(objectives[key]) is not int or objectives[key] < 0 for key in (
            "draw", "discard", "maxPointsPerCard", "completionMinimum",
            "moreCompletedBonus", "commandTokenRedraw", "revealPerRound",
        ))
        or objectives["discard"] >= objectives["draw"]
        or type(objectives["priorityTargetFirst"]) is not bool
        or type(objectives["privateUntilRevealed"]) is not bool
        or any(type(conditions[key]) is not int or conditions[key] < 0
               for key in ("draw", "discard"))
        or conditions["discard"] >= conditions["draw"]
        or any(type(conditions[key]) is not bool
               for key in ("appliesToBoth", "wholeGame", "stackMovementBonuses"))
        or conditions["duplicateResolution"] != "second-player-redraws"
    ):
        raise ValueError("ITS tournament Extra deck semantics are invalid")
    sizes = facts["gameSizes"]
    if not isinstance(sizes, list) or not sizes:
        raise ValueError("ITS tournament Extra requires published game sizes")
    point_sizes: set[int] = set()
    for item in sizes:
        if (not isinstance(item, dict) or set(item) != {
            "armyPoints", "swc", "tableWidthIn", "tableHeightIn", "deploymentDepthIn",
        } or any(type(value) is not int or value <= 0 for value in item.values())
                or item["armyPoints"] in point_sizes
                or item["deploymentDepthIn"] * 2 >= item["tableHeightIn"]):
            raise ValueError("ITS tournament Extra has invalid deployment geometry")
        point_sizes.add(item["armyPoints"])
    for key, required in (
        ("tacticalElements", {"id", "quantity", "placement", "rules"}),
        ("glossary", {"id", "text"}),
    ):
        entries = facts[key]
        if not isinstance(entries, list) or not entries:
            raise ValueError(f"ITS tournament Extra requires {key}")
        seen: set[str] = set()
        for entry in entries:
            if (
                not isinstance(entry, dict) or set(entry) != required
                or not isinstance(entry.get("id"), str)
                or require_domain_slug(entry["id"], context=f"ITS {key}") in seen
            ):
                raise ValueError(f"ITS tournament Extra has invalid {key} entry")
            seen.add(entry["id"])
            if key == "tacticalElements":
                if (
                    not isinstance(entry["quantity"], str) or not entry["quantity"].strip()
                    or not isinstance(entry["placement"], str)
                    or not entry["placement"].strip()
                    or not isinstance(entry["rules"], list) or not entry["rules"]
                    or any(not isinstance(v, str) or not v.strip() for v in entry["rules"])
                ):
                    raise ValueError("ITS Extra Tactical Element must describe its source rules")
            elif not isinstance(entry["text"], str) or not entry["text"].strip():
                raise ValueError("ITS tournament Extra glossary requires text")
    for key in ("effects", "restrictions", "sourceNotes"):
        values = facts[key]
        if (not isinstance(values, list) or not values or any(
            not isinstance(v, str) or not v.strip() for v in values
        )):
            raise ValueError(f"ITS tournament Extra requires {key}")
    if (
        record["scope"] != {"game": "N5", "seasons": [season_id]}
        or record["composition"] != {"role": "definition"}
        or record.get("armyLinks")
        or not record.get("citations")
        or record.get("review", {}).get("status") != "reviewed"
    ):
        raise ValueError("ITS tournament Extra requires season-local reviewed provenance")


CASUAL_SCENARIO_DOMAIN = "casual-scenarios"


def _publication_domain(set_id: str, source_id: str) -> str:
    """Identify independent scenario ownership without conflating casual games with ITS."""
    if set_id == CASUAL_SCENARIO_DOMAIN and source_id.startswith("casual-scenarios-"):
        return CASUAL_SCENARIO_DOMAIN
    if set_id.startswith("its-") and set_id[4:] and source_id.startswith(
        f"its-season-{set_id[4:]}-"
    ):
        return "its"
    raise ValueError("Scenario builder requires matching season and source collection identities")


def _publication_format(domain: str) -> str:
    return (
        "InfinityDB casual scenario database" if domain == CASUAL_SCENARIO_DOMAIN
        else "InfinityDB ITS season database"
    )


def _validate_its_document(document: dict[str, Any], core_revision: str) -> None:
    from .domain_slugs import require_domain_slug

    collection = document["collection"]
    season = document.get("scenarioCollection")
    if not isinstance(season, dict):
        raise ValueError("ITS builder requires a season scenario set")
    season_id = require_domain_slug(season.get("id"), context="ITS season")
    domain = _publication_domain(season_id, collection["id"])
    if (
        collection["domain"] != domain
        or not isinstance(season.get("revision"), str)
        or not season["revision"]
    ):
        raise ValueError("ITS builder requires matching season and source collection identities")
    if (
        not isinstance(core_revision, str)
        or not core_revision.strip()
        or core_revision != core_revision.strip()
    ):
        raise ValueError("An explicit N5 core rules revision is required")
    if not any(
        item["kind"] == "pdf"
        and item["authority"] == "primary"
        and item["version"] == season["revision"]
        and isinstance(item.get("sha256"), str)
        and len(item["sha256"]) == 64
        for item in document["sources"]
    ):
        raise ValueError("ITS publication requires a revision-matched primary PDF source")
    source_ids = {source["id"] for source in document["sources"]}
    policies = document.get("seasonPolicies", [])
    if not isinstance(policies, list):
        raise ValueError("ITS season policies must be an array")
    if domain == CASUAL_SCENARIO_DOMAIN and policies:
        raise ValueError("Casual scenarios cannot publish ITS tournament policies")
    seen_policy_ids: set[str] = set()
    for policy in policies:
        _validate_season_policy(
            policy, season_id=season_id,
            revision=season["revision"], source_ids=source_ids,
        )
        if policy["id"] in seen_policy_ids:
            raise ValueError(f"Duplicate ITS season policy {policy['id']!r}")
        seen_policy_ids.add(policy["id"])
    for record in document["records"]:
        scope = record["scope"]
        if scope.get("game") != "N5" or season_id not in scope.get("seasons", []):
            raise ValueError(f"ITS publication contains out-of-season record {record['id']!r}")
        if domain == CASUAL_SCENARIO_DOMAIN and record["kind"] != "scenario":
            raise ValueError("Casual publication records must be scenarios")
        if record["kind"] == "skill":
            _validate_season_skill(record, season_id=season_id, revision=season["revision"])
        elif record["kind"] == "state":
            _validate_season_state(record, season_id=season_id, revision=season["revision"])
        elif record["kind"] == "rule":
            _validate_season_rule(record, season_id=season_id, revision=season["revision"])
        elif record["kind"] != "scenario":
            raise ValueError(f"ITS publication contains unsupported record {record['id']!r}")


def _schema(connection: sqlite3.Connection) -> None:
    connection.executescript(
        f"""
        BEGIN;
        PRAGMA application_id = {ITS_APPLICATION_ID};
        PRAGMA user_version = {ITS_SCHEMA_VERSION};
        CREATE TABLE {ITS_METADATA_TABLE} (
            key TEXT PRIMARY KEY, value TEXT NOT NULL
        );
        CREATE TABLE collections (
            id TEXT PRIMARY KEY, title TEXT NOT NULL, domain TEXT NOT NULL,
            status TEXT NOT NULL, effective_from TEXT NOT NULL, authority TEXT NOT NULL
        );
        CREATE TABLE sources (
            collection_id TEXT NOT NULL, id TEXT NOT NULL,
            descriptor_json TEXT NOT NULL,
            PRIMARY KEY (collection_id, id),
            FOREIGN KEY (collection_id) REFERENCES collections(id)
        );
        CREATE TABLE records (
            collection_id TEXT NOT NULL, id TEXT NOT NULL, kind TEXT NOT NULL,
            name TEXT NOT NULL, composition_role TEXT NOT NULL,
            payload_json TEXT NOT NULL, content_sha256 TEXT NOT NULL,
            PRIMARY KEY (collection_id, id),
            FOREIGN KEY (collection_id) REFERENCES collections(id)
        );
        CREATE TABLE record_citations (
            collection_id TEXT NOT NULL, record_id TEXT NOT NULL,
            position INTEGER NOT NULL, source_id TEXT NOT NULL,
            page INTEGER, member TEXT, heading TEXT, section TEXT,
            PRIMARY KEY (collection_id, record_id, position),
            FOREIGN KEY (collection_id, record_id) REFERENCES records(collection_id, id),
            FOREIGN KEY (collection_id, source_id) REFERENCES sources(collection_id, id)
        );
        CREATE TABLE scenario_sets (
            id TEXT NOT NULL, revision TEXT NOT NULL, title TEXT NOT NULL,
            source_collection_id TEXT NOT NULL,
            PRIMARY KEY (id, revision),
            UNIQUE (source_collection_id),
            FOREIGN KEY (source_collection_id) REFERENCES collections(id)
        );
        CREATE TABLE scenario_memberships (
            set_id TEXT NOT NULL, set_revision TEXT NOT NULL, position INTEGER NOT NULL,
            scenario_id TEXT NOT NULL, publication_collection_id TEXT NOT NULL,
            PRIMARY KEY (set_id, set_revision, scenario_id),
            UNIQUE (set_id, set_revision, position),
            FOREIGN KEY (set_id, set_revision) REFERENCES scenario_sets(id, revision),
            FOREIGN KEY (publication_collection_id, scenario_id)
                REFERENCES records(collection_id, id)
        );
        CREATE TABLE scenario_configurations (
            collection_id TEXT NOT NULL, scenario_id TEXT NOT NULL,
            configuration_id TEXT NOT NULL, army_points_json TEXT NOT NULL,
            geometry_json TEXT NOT NULL,
            PRIMARY KEY (collection_id, scenario_id, configuration_id),
            FOREIGN KEY (collection_id, scenario_id) REFERENCES records(collection_id, id)
        );
        CREATE TABLE season_policies (
            source_collection_id TEXT NOT NULL, id TEXT NOT NULL,
            context TEXT NOT NULL, target_domain TEXT NOT NULL,
            target_id TEXT NOT NULL, payload_json TEXT NOT NULL,
            content_sha256 TEXT NOT NULL,
            PRIMARY KEY (source_collection_id, id),
            FOREIGN KEY (source_collection_id) REFERENCES collections(id)
        );
        CREATE TABLE season_policy_citations (
            source_collection_id TEXT NOT NULL, policy_id TEXT NOT NULL,
            position INTEGER NOT NULL, source_id TEXT NOT NULL,
            page INTEGER NOT NULL, section TEXT NOT NULL,
            PRIMARY KEY (source_collection_id, policy_id, position),
            FOREIGN KEY (source_collection_id, policy_id)
                REFERENCES season_policies(source_collection_id, id),
            FOREIGN KEY (source_collection_id, source_id)
                REFERENCES sources(collection_id, id)
        );
        CREATE INDEX season_policies_by_target ON season_policies(target_domain, target_id);
        CREATE INDEX scenario_memberships_by_identity ON scenario_memberships(scenario_id);
        """
    )


def _populate(
    connection: sqlite3.Connection, document: dict[str, Any], identity: dict[str, Any],
) -> None:
    collection = document["collection"]
    season = document["scenarioCollection"]
    collection_id = collection["id"]
    connection.execute(
        "INSERT INTO collections VALUES (?, ?, ?, ?, ?, ?)",
        (collection_id, collection["title"], collection["domain"], collection["status"],
         collection["effectiveFrom"], collection["authority"]),
    )
    connection.execute(
        "INSERT INTO scenario_sets VALUES (?, ?, ?, ?)",
        (season["id"], season["revision"], season["title"], collection_id),
    )
    for source in document["sources"]:
        connection.execute(
            "INSERT INTO sources VALUES (?, ?, ?)",
            (collection_id, source["id"], _canonical(source).decode("utf-8")),
        )
    for record in document["records"]:
        payload = _canonical(record)
        connection.execute(
            "INSERT INTO records VALUES (?, ?, ?, ?, ?, ?, ?)",
            (collection_id, record["id"], record["kind"], record["name"],
             record["composition"]["role"], payload.decode("utf-8"),
             hashlib.sha256(payload).hexdigest()),
        )
        for position, citation in enumerate(record["citations"]):
            connection.execute(
                "INSERT INTO record_citations VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                (collection_id, record["id"], position, citation["sourceId"],
                 citation.get("page"), citation.get("member"),
                 citation.get("heading"), citation.get("section")),
            )
        if record["kind"] == "scenario" and record["composition"]["role"] == "definition":
            parsed = parse_scenario_definition_record(record)
            for configuration in record["facts"]["configurations"]:
                connection.execute(
                    "INSERT INTO scenario_configurations VALUES (?, ?, ?, ?, ?)",
                    (collection_id, record["id"], configuration["id"],
                     _canonical(configuration.get("armyPoints", [])).decode("utf-8"),
                     _canonical(configuration["geometry"]).decode("utf-8")),
                )
            if len(parsed.configurations) != len(record["facts"]["configurations"]):
                raise ValueError(f"Scenario configuration count mismatch: {record['id']}")
    for position, member in enumerate(season["members"]):
        connection.execute(
            "INSERT INTO scenario_memberships VALUES (?, ?, ?, ?, ?)",
            (season["id"], season["revision"], position, member["scenarioId"], collection_id),
        )
    for policy in document.get("seasonPolicies", []):
        payload = _canonical(policy)
        connection.execute(
            "INSERT INTO season_policies VALUES (?, ?, ?, ?, ?, ?, ?)",
            (
                collection_id, policy["id"], policy["applicability"]["context"],
                policy["target"]["domain"], policy["target"]["recordId"],
                payload.decode("utf-8"), hashlib.sha256(payload).hexdigest(),
            ),
        )
        for position, citation in enumerate(policy["citations"]):
            connection.execute(
                "INSERT INTO season_policy_citations VALUES (?, ?, ?, ?, ?, ?)",
                (
                    collection_id, policy["id"], position, citation["sourceId"],
                    citation["page"], citation["section"],
                ),
            )
    for key, value in {
        "format": _publication_format(collection["domain"]),
        "formatVersion": ITS_SCHEMA_VERSION,
        "inputIdentity": identity,
        "buildId": _digest(identity),
        "scenarioCount": len(season["members"]),
        "policyCount": len(document.get("seasonPolicies", [])),
    }.items():
        connection.execute(
            f"INSERT INTO {ITS_METADATA_TABLE} VALUES (?, ?)",
            (key, _canonical(value).decode("utf-8")),
        )


def inspect_its_database(
    path: Path, *, source: Path | None = None, core_revision: str | None = None,
    require_current_builder: bool = False, shared_library: Path | None = None,
) -> dict[str, Any]:
    """Validate the stored publication; optionally require current builder inputs."""
    if not path.is_file():
        raise ValueError(f"ITS database does not exist: {path}")
    with closing(sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True)) as connection:
        connection.row_factory = sqlite3.Row
        application_id = connection.execute("PRAGMA application_id").fetchone()[0]
        version = connection.execute("PRAGMA user_version").fetchone()[0]
        if application_id != ITS_APPLICATION_ID or version != ITS_SCHEMA_VERSION:
            raise ValueError("Not an ITS season database with supported schema")
        if connection.execute("PRAGMA quick_check").fetchone()[0] != "ok":
            raise ValueError("ITS database integrity check failed")
        if connection.execute("PRAGMA foreign_key_check").fetchone() is not None:
            raise ValueError("ITS database contains broken references")
        metadata = {
            row["key"]: json.loads(row["value"])
            for row in connection.execute(f"SELECT key, value FROM {ITS_METADATA_TABLE}")
        }
        if (
            set(metadata) != {
                "format", "formatVersion", "inputIdentity", "buildId",
                "scenarioCount", "policyCount",
            }
            or metadata["formatVersion"] != ITS_SCHEMA_VERSION
            or not isinstance(metadata["inputIdentity"], dict)
            or metadata["buildId"] != _digest(metadata["inputIdentity"])
        ):
            raise ValueError("ITS build provenance is invalid")
        identity = metadata["inputIdentity"]
        if (
            not isinstance(identity.get("seasonId"), str)
            or not isinstance(identity.get("sourceCollectionId"), str)
            or identity.get("schemaVersion") != ITS_SCHEMA_VERSION
            or not isinstance(identity.get("builderRevision"), str)
            or len(identity["builderRevision"]) != 64
        ):
            raise ValueError("ITS season or builder identity is invalid")
        domain = _publication_domain(identity["seasonId"], identity["sourceCollectionId"])
        collection_rows = connection.execute("SELECT id, domain FROM collections").fetchall()
        if (
            metadata["format"] != _publication_format(domain)
            or [(row["id"], row["domain"]) for row in collection_rows]
            != [(identity["sourceCollectionId"], domain)]
        ):
            raise ValueError("Scenario publication ownership differs from its stored identity")
        if domain == CASUAL_SCENARIO_DOMAIN and metadata["policyCount"] != 0:
            raise ValueError("Casual scenarios cannot publish ITS tournament policies")
        if require_current_builder and identity["builderRevision"] != _builder_revision():
            raise ValueError("ITS database requires rebuilding after builder change")
        if core_revision is not None and identity.get("requiredCoreRulesRevision") != core_revision:
            raise ValueError("ITS database requires a different N5 core revision")
        if source is not None and hashlib.sha256(
            source.read_bytes().replace(b"\r\n", b"\n")
        ).hexdigest() != identity.get("sourceSha256"):
            raise ValueError("ITS source bytes do not match the built database")
        library_identity = identity.get("sharedScenarioLibrary")
        if library_identity is not None and (
            not isinstance(library_identity, dict)
            or set(library_identity) != {"id", "sha256"}
            or not isinstance(library_identity["id"], str)
            or not isinstance(library_identity["sha256"], str)
            or len(library_identity["sha256"]) != 64
        ):
            raise ValueError("Invalid ITS shared scenario library provenance")
        if shared_library is not None and (
            library_identity is None
            or _file_sha(shared_library) != library_identity["sha256"]
        ):
            raise ValueError("ITS shared scenario library bytes differ from build provenance")
        source_rows = connection.execute(
            "SELECT id, descriptor_json FROM sources ORDER BY id"
        ).fetchall()
        stored_sources = [
            {"id": row["id"], "sha256": json.loads(row["descriptor_json"]).get("sha256")}
            for row in source_rows
        ]
        if stored_sources != sorted(identity["sources"], key=lambda item: item["id"]):
            raise ValueError("ITS stored source descriptors differ from build provenance")
        record_rows = connection.execute(
            "SELECT id, kind, payload_json, content_sha256 FROM records ORDER BY id"
        ).fetchall()
        scenario_rows = [row for row in record_rows if row["kind"] == "scenario"]
        skill_rows = [row for row in record_rows if row["kind"] == "skill"]
        state_rows = [row for row in record_rows if row["kind"] == "state"]
        extra_rows = [row for row in record_rows if row["kind"] == "rule"]
        if domain == CASUAL_SCENARIO_DOMAIN and len(scenario_rows) != len(record_rows):
            raise ValueError("Casual publication records must be scenarios")
        if (
            len(scenario_rows) != metadata["scenarioCount"]
            or len(scenario_rows) + len(skill_rows) + len(state_rows) + len(extra_rows)
            != len(record_rows)
        ):
            raise ValueError("ITS season has unexpected record kinds or scenario count")
        for row in [*skill_rows, *state_rows, *extra_rows]:
            record = json.loads(row["payload_json"])
            if (
                row["id"] != record.get("id")
                or _digest(record) != row["content_sha256"]
            ):
                raise ValueError("ITS season record content does not match stored hash")
            if row["kind"] == "skill":
                _validate_season_skill(
                    record, season_id=identity["seasonId"], revision=identity["seasonRevision"],
                )
            elif row["kind"] == "state":
                _validate_season_state(
                    record, season_id=identity["seasonId"], revision=identity["seasonRevision"],
                )
            else:
                _validate_season_rule(
                    record, season_id=identity["seasonId"], revision=identity["seasonRevision"],
                )
            citation_rows = connection.execute(
                "SELECT source_id, page, member, heading, section FROM record_citations "
                "WHERE collection_id=? AND record_id=? ORDER BY position",
                (identity["sourceCollectionId"], row["id"]),
            ).fetchall()
            authored_citations = [
                {
                    "source_id": citation["sourceId"],
                    "page": citation.get("page"),
                    "member": citation.get("member"),
                    "heading": citation.get("heading"),
                    "section": citation.get("section"),
                }
                for citation in record["citations"]
            ]
            if [dict(citation) for citation in citation_rows] != authored_citations:
                raise ValueError("ITS season record citation content differs from source")
            if any(citation["source_id"] not in {
                item["id"] for item in identity["sources"]
            } for citation in citation_rows):
                raise ValueError("ITS season record references unknown publication source")
        publications = connection.execute(
            "SELECT s.id, s.revision, s.source_collection_id, m.scenario_id, m.position, "
            "r.payload_json, r.content_sha256 FROM scenario_sets AS s "
            "JOIN scenario_memberships AS m ON m.set_id=s.id AND m.set_revision=s.revision "
            "JOIN records AS r ON r.collection_id=m.publication_collection_id "
            "AND r.id=m.scenario_id ORDER BY m.position"
        ).fetchall()
        if not publications or len(publications) != metadata["scenarioCount"]:
            raise ValueError("ITS scenario membership count does not match provenance")
        scenarios = []
        for row in publications:
            if (row["id"], row["revision"], row["source_collection_id"]) != (
                identity["seasonId"], identity["seasonRevision"],
                identity["sourceCollectionId"],
            ):
                raise ValueError("ITS scenario membership belongs to another publication")
            record = json.loads(row["payload_json"])
            if _digest(record) != row["content_sha256"] or record.get("id") != row["scenario_id"]:
                raise ValueError("ITS scenario publication content hash mismatch")
            scope = record.get("scope", {})
            if (
                scope.get("game") != "N5"
                or identity["seasonId"] not in scope.get("seasons", [])
            ):
                raise ValueError("ITS scenario record does not belong to selected season")
            parsed = parse_scenario_definition_record(record)
            configs = connection.execute(
                "SELECT configuration_id, army_points_json, geometry_json "
                "FROM scenario_configurations WHERE collection_id=? AND scenario_id=? "
                "ORDER BY configuration_id",
                (identity["sourceCollectionId"], row["scenario_id"]),
            ).fetchall()
            if len(configs) != len(parsed.configurations):
                raise ValueError("ITS scenario configurations are incomplete")
            indexed = {
                row["configuration_id"]: (json.loads(row["army_points_json"]),
                                          json.loads(row["geometry_json"]))
                for row in configs
            }
            for configuration in record["facts"]["configurations"]:
                if indexed.get(configuration["id"]) != (
                    configuration.get("armyPoints", []), configuration["geometry"]
                ):
                    raise ValueError("ITS scenario geometry or Army Points mismatch")
            citations = connection.execute(
                "SELECT source_id, page, member, heading, section "
                "FROM record_citations WHERE collection_id=? AND record_id=? ORDER BY position",
                (identity["sourceCollectionId"], row["scenario_id"]),
            ).fetchall()
            if [dict(r) for r in citations] != [
                {key: c.get(key2) for key, key2 in (
                    ("source_id", "sourceId"), ("page", "page"), ("member", "member"),
                    ("heading", "heading"), ("section", "section"),
                )} for c in record["citations"]
            ]:
                raise ValueError("ITS citation projection differs from source record")
            scenarios.append({
                "id": row["scenario_id"],
                "position": row["position"],
                "contentSha256": row["content_sha256"],
                "configurationCount": len(parsed.configurations),
                "citations": len(citations),
            })
        policies = []
        stored = connection.execute(
            "SELECT * FROM season_policies ORDER BY source_collection_id, id"
        ).fetchall()
        if len(stored) != metadata["policyCount"]:
            raise ValueError("ITS season policy count differs from provenance")
        source_ids = {
            row["id"] for row in connection.execute(
                "SELECT id FROM sources WHERE collection_id=?",
                (identity["sourceCollectionId"],),
            )
        }
        for row in stored:
            policy = json.loads(row["payload_json"])
            if row["source_collection_id"] != identity["sourceCollectionId"]:
                raise ValueError("ITS policy belongs to a different source collection")
            _validate_season_policy(
                policy, season_id=identity["seasonId"],
                revision=identity["seasonRevision"], source_ids=source_ids,
            )
            if (
                _digest(policy) != row["content_sha256"]
                or policy["id"] != row["id"]
                or policy["target"] != {
                    "domain": row["target_domain"], "recordId": row["target_id"],
                }
                or policy["applicability"]["context"] != row["context"]
            ):
                raise ValueError("ITS season policy content hash or target differs")
            citations = [
                {"sourceId": entry["source_id"], "page": entry["page"],
                 "section": entry["section"]}
                for entry in connection.execute(
                    "SELECT source_id, page, section FROM season_policy_citations "
                    "WHERE source_collection_id=? AND policy_id=? ORDER BY position",
                    (identity["sourceCollectionId"], policy["id"]),
                )
            ]
            if citations != policy["citations"]:
                raise ValueError("ITS season policy citations differ from publication")
            policies.append({
                "id": policy["id"],
                "context": policy["applicability"]["context"],
                "target": policy["target"]["recordId"],
                "contentSha256": row["content_sha256"],
            })
        report = {
            "schemaVersion": ITS_SCHEMA_VERSION,
            "inputIdentity": identity,
            "buildId": metadata["buildId"],
            "sha256": _file_sha(path),
            "scenarios": scenarios,
            "skills": [
                {"id": row["id"], "contentSha256": row["content_sha256"]}
                for row in skill_rows
            ],
            "states": [
                {"id": row["id"], "contentSha256": row["content_sha256"]}
                for row in state_rows
            ],
            "policies": policies,
        }
        for key, rows in (
            ("extras", [
                row for row in extra_rows
                if json.loads(row["payload_json"])["facts"]["category"] == "optional-extra"
            ]),
            ("seasonRules", [
                row for row in extra_rows
                if json.loads(row["payload_json"])["facts"]["category"] == "basic-rule"
            ]),
        ):
            if rows:
                report[key] = [
                    {"id": row["id"], "contentSha256": row["content_sha256"]}
                    for row in rows
                ]
        return report




def select_its_scenario(
    path: Path, *,
    season_id: str, revision: str, scenario_id: str,
) -> dict[str, Any] | None:
    """Read one exact published mission; never infer a season or revision.

    The output is a season-owned authored/composed record and its original
    citation-bearing publication metadata, not a second scenario read model.
    """
    from .domain_slugs import require_domain_slug, validate_typed_domain_id

    require_domain_slug(season_id, context="ITS scenario collection")
    if not isinstance(revision, str) or not revision.strip() or revision.strip() != revision:
        raise ValueError("ITS scenario revision must be provided exactly")
    validate_typed_domain_id(
        scenario_id, expected_domain="scenario", context="ITS scenario identity",
    )
    inspect_its_database(path)
    return _read_validated_its_scenario(
        path, season_id=season_id, revision=revision, scenario_id=scenario_id,
    )


def _read_validated_its_scenario(
    path: Path, *,
    season_id: str, revision: str, scenario_id: str,
) -> dict[str, Any] | None:
    """Read an exact mission from an already validated immutable season snapshot."""
    with closing(sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True)) as connection:
        connection.row_factory = sqlite3.Row
        row = connection.execute(
            "SELECT r.payload_json, r.content_sha256, s.source_collection_id, "
            "s.title, c.title AS source_collection_title, "
            "c.effective_from, c.status, c.authority, m.position "
            "FROM scenario_memberships AS m "
            "JOIN scenario_sets AS s ON s.id=m.set_id AND s.revision=m.set_revision "
            "JOIN collections AS c ON c.id=s.source_collection_id "
            "JOIN records AS r ON r.collection_id=m.publication_collection_id "
            "AND r.id=m.scenario_id "
            "WHERE m.set_id=? AND m.set_revision=? AND m.scenario_id=?",
            (season_id, revision, scenario_id),
        ).fetchone()
        if row is None:
            return None
        sources = [
            json.loads(item["descriptor_json"])
            for item in connection.execute(
                "SELECT src.descriptor_json FROM record_citations AS cite "
                "JOIN sources AS src ON src.collection_id=cite.collection_id "
                "AND src.id=cite.source_id "
                "WHERE cite.collection_id=? AND cite.record_id=? "
                "ORDER BY cite.position",
                (row["source_collection_id"], scenario_id),
            )
        ]
        unique_sources = list({source["id"]: source for source in sources}.values())
        return {
            "record": json.loads(row["payload_json"]),
            "publication": {
                "collectionId": season_id,
                "revision": revision,
                "sourceCollectionId": row["source_collection_id"],
                "sourceCollectionTitle": row["source_collection_title"],
                "title": row["title"],
                "effectiveFrom": row["effective_from"],
                "status": row["status"],
                "authority": row["authority"],
                "position": row["position"],
                "contentSha256": row["content_sha256"],
                "sources": unique_sources,
            },
        }



def select_its_policies(
    path: Path, *,
    season_id: str, revision: str, context: str,
    target_id: str | None = None,
) -> list[dict[str, Any]]:
    """Select only ITS-owned policies for an exact event/Extra context.

    Does not apply a policy to a core Skill or resolve cross-domain targets.
    That joined resolution and the UI presentation belong to P3.4.
    """
    from .domain_slugs import require_domain_slug, validate_typed_domain_id

    require_domain_slug(season_id, context="ITS policy season")
    require_domain_slug(context, context="ITS policy context")
    if not isinstance(revision, str) or not revision.strip() or revision != revision.strip():
        raise ValueError("ITS policy revision must be an exact non-empty string")
    if target_id is not None:
        kind = target_id.partition(":")[0]
        if kind not in {"skill", "rule"}:
            raise ValueError("ITS policy target must be a Skill or Rule identity")
        validate_typed_domain_id(target_id, expected_domain=kind, context="ITS policy target")
    inspected = inspect_its_database(path)
    identity = inspected["inputIdentity"]
    if season_id != identity["seasonId"] or revision != identity["seasonRevision"]:
        return []
    with closing(sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True)) as connection:
        connection.row_factory = sqlite3.Row
        rows = connection.execute(
            "SELECT payload_json FROM season_policies WHERE source_collection_id=? "
            "AND context=? ORDER BY id",
            (identity["sourceCollectionId"], context),
        ).fetchall()
    return [
        policy
        for row in rows
        if (policy := json.loads(row["payload_json"]))
        and (target_id is None or policy["target"]["recordId"] == target_id)
    ]

def build_its_database(
    source: Path, output: Path, *, core_revision: str = DEFAULT_CORE_REVISION,
    shared_library: Path | None = None,
) -> dict[str, Any]:
    """Build/validate in a disposable sibling, then atomically replace the output."""
    source, output = source.resolve(), output.resolve()
    if source == output or output.name in {"army.db", "rules_n5.db"}:
        raise ValueError("ITS output must not replace curated or core runtime artifacts")
    document = project_its_source_family(
        load_curated_document(source, shared_scenario_library=shared_library)
    )
    _validate_its_document(document, core_revision)
    identity = _input_identity(source, document, core_revision)
    composed = compose_scenario_document(document)
    output.parent.mkdir(parents=True, exist_ok=True)
    fd, tmpname = tempfile.mkstemp(prefix=".its-season-", suffix=".db", dir=output.parent)
    os.close(fd)
    temporary = Path(tmpname)
    try:
        with closing(sqlite3.connect(temporary)) as connection:
            configure_deterministic_sqlite(connection)
            connection.execute("PRAGMA foreign_keys=ON")
            with connection:
                _schema(connection)
                _populate(connection, composed, identity)
            vacuum_deterministic_sqlite(connection)
        normalize_sqlite_header(temporary)
        result = inspect_its_database(
            temporary, source=source, core_revision=core_revision,
            require_current_builder=True, shared_library=shared_library,
        )
        current_source = project_its_source_family(
            load_curated_document(source, shared_scenario_library=shared_library)
        )
        if _input_identity(source, current_source, core_revision) != identity:
            raise ValueError("ITS source changed during build; output retained")
        os.replace(temporary, output)
        return result
    finally:
        if temporary.exists():
            temporary.unlink()
