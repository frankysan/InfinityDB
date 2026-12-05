"""Validate the selected SQLite runtime set without loose JSON fallbacks.

Current serving requires Army v34/v35, Rules v24, and the independently
published ITS Season 16–18 and Casual Scenarios databases. Earlier two-file embedded schemas remain
inspectable for explicit development/research fixtures; v10/v11 layouts
requiring JSON publications are unsupported.
This module never rebuilds inputs or checks working-tree curation freshness.
"""

from __future__ import annotations

import hashlib
import os
import sqlite3
from collections.abc import Mapping
from contextlib import closing
from pathlib import Path
from typing import Any

from .army_reference_storage import ARMY_SCHEMA_VERSION as ARMY_REFERENCE_SCHEMA_VERSION
from .build_provenance import validate_set_provenance
from .database.repository import Database
from .publication_registry import PublicationRegistry
from .rules_database import CATALOG_PRESENTATION_SCHEMA_VERSION as COMPLETE_RULES_SCHEMA_VERSION
from .rules_database import RulesDatabase
from .search_index_storage import PublishedSearchIndex, search_scope
from .unit_filter_storage import ARMY_SCHEMA_VERSION as UNIT_FILTER_SCHEMA_VERSION
from .unit_history_storage import ARMY_SCHEMA_VERSION as HISTORY_ARMY_SCHEMA_VERSION
from .unit_input_storage import ARMY_SCHEMA_VERSION as COMPLETE_ARMY_SCHEMA_VERSION
from .variant_usage_reference import load_runtime_variant_usage

ARMY_DATABASE_FILENAME = "army.db"
RULES_DATABASE_FILENAME = "rules_n5.db"
DEFAULT_DATABASE_DIRECTORY = Path("data/generated")


def select_database_directory(
    directory: Path | None = None, *, required_environment: bool = False,
    environment: Mapping[str, str] | None = None,
) -> Path:
    """Resolve one operator-selected set without filename or environment aliases."""
    settings = os.environ if environment is None else environment
    retired = ("INFINITY_DB_DATABASE", "INFINITY_DB_RULES_DATABASE")
    if any(settings.get(name) for name in retired):
        raise ValueError(
            "Individual database environment settings are retired; use INFINITY_DB_DB_DIR"
        )
    value = settings.get("INFINITY_DB_DB_DIR")
    if directory is not None:
        return Path(directory).resolve()
    if value:
        return Path(value).resolve()
    if required_environment:
        raise ValueError("INFINITY_DB_DB_DIR must name the complete database directory")
    return DEFAULT_DATABASE_DIRECTORY.resolve()

EMBEDDED_WEAPON_RUNTIME_FILES = frozenset({ARMY_DATABASE_FILENAME, RULES_DATABASE_FILENAME})
# Explicit release registration; neither source names nor season defaults are
# inferred from the contents of an operator-selected directory.
SEASON_DATABASE_SOURCES = {
    "its-18": ("its_18.db", "data/curated/its/n5-its-season-18.json"),
    "its-17": ("its_17.db", "data/curated/its/n5-its-season-17.json"),
    "its-16": ("its_16.db", "data/curated/its/n5-its-season-16.json"),
    "casual-scenarios": (
        "casual_scenarios.db", "data/curated/scenarios/survival-horror-2026.json",
    ),
}
# Only explicitly registered seasons can consume a shared authoring library.
# The library is a build input, not a runtime database dependency.
SEASON_SHARED_LIBRARY_SOURCES: dict[str, str] = {
    "its-17": "data/curated/its/shared/its17-scenarios-v1.json",
    "its-16": "data/curated/its/shared/its-cross-season-components-v1.json",
}


def season_shared_library_source(season: str) -> str | None:
    """Return a registered, repository-relative shared library source."""
    if set(SEASON_SHARED_LIBRARY_SOURCES) - set(SEASON_DATABASE_SOURCES):
        raise ValueError("Shared ITS library registered for an unknown season")
    source = SEASON_SHARED_LIBRARY_SOURCES.get(season)
    if source is None:
        return None
    if not isinstance(source, str):
        raise ValueError(f"Invalid shared ITS library source for {season!r}")
    path = Path(source)
    if (
        path.is_absolute()
        or "\\" in source
        or path.suffix != ".json"
        or path.as_posix() != source
        or len(path.parts) < 5
        or path.parts[:3] != ("data", "curated", "its")
        or any(part in {"", ".", ".."} for part in path.parts)
    ):
        raise ValueError(f"Invalid shared ITS library source for {season!r}")
    return source


COMPLETE_RUNTIME_FILES = EMBEDDED_WEAPON_RUNTIME_FILES | frozenset(
    filename for filename, _source in SEASON_DATABASE_SOURCES.values()
)


def _full_integrity_check(path: Path) -> None:
    with closing(sqlite3.connect(path.as_uri() + "?mode=ro", uri=True)) as connection:
        if connection.execute("PRAGMA integrity_check").fetchall() != [("ok",)]:
            raise ValueError(f"Database integrity check failed: {path.name}")
        if connection.execute("PRAGMA foreign_key_check").fetchone() is not None:
            raise ValueError(f"Database contains broken foreign keys: {path.name}")


def validate_database_set(directory: Path, *, require_complete: bool = False) -> dict[str, Any]:
    """Validate exactly the selected supported runtime artifacts without writing files.

    Other build outputs are ignored, never used to recover missing data.
    Raw archives, curation and graphical assets are outside this check.
    Complete mode requires current embedded projections and matched recorded
    build provenance; older relational schemas are inspectable only through
    non-complete validation.
    """
    directory = Path(directory).resolve()
    if not directory.is_dir():
        raise ValueError(f"Database-set directory does not exist: {directory}")
    required = COMPLETE_RUNTIME_FILES if require_complete else EMBEDDED_WEAPON_RUNTIME_FILES
    missing = sorted(name for name in required if not (directory / name).is_file())
    if missing:
        raise ValueError(f"Incomplete database set; missing: {', '.join(missing)}")

    army_path = directory / ARMY_DATABASE_FILENAME
    rules_path = directory / RULES_DATABASE_FILENAME
    with closing(sqlite3.connect(rules_path.as_uri() + "?mode=ro", uri=True)) as connection:
        schema_version = connection.execute("PRAGMA user_version").fetchone()[0]
    if schema_version not in range(12, COMPLETE_RULES_SCHEMA_VERSION + 1):
        raise ValueError("Unsupported Rules schema for selected database set")
    if require_complete and schema_version != COMPLETE_RULES_SCHEMA_VERSION:
        raise ValueError(
            f"Complete embedded sets require Rules schema v{COMPLETE_RULES_SCHEMA_VERSION}"
        )
    with closing(sqlite3.connect(army_path.as_uri() + "?mode=ro", uri=True)) as connection:
        army_version = connection.execute("PRAGMA user_version").fetchone()[0]
    if require_complete and army_version not in {
        COMPLETE_ARMY_SCHEMA_VERSION, HISTORY_ARMY_SCHEMA_VERSION,
    }:
        raise ValueError(
            f"Complete embedded sets require Army schema v{COMPLETE_ARMY_SCHEMA_VERSION}"
        )
    if require_complete and set(SEASON_SHARED_LIBRARY_SOURCES) - set(SEASON_DATABASE_SOURCES):
        raise ValueError("Shared ITS library registered for an unknown season")
    registered_seasons = {
        season: directory / filename
        for season, (filename, _source) in SEASON_DATABASE_SOURCES.items()
        if (directory / filename).is_file()
    }
    names = EMBEDDED_WEAPON_RUNTIME_FILES | frozenset(
        path.name for path in registered_seasons.values()
    )
    army = Database(army_path)
    army.validate()
    encodings = army.equipment_presentation_encodings()
    classifications = army.skill_source_classifications()
    symbols = army.symbol_publication()
    filter_semantics = (
        army.unit_filter_semantics() if army_version >= UNIT_FILTER_SCHEMA_VERSION else None
    )
    army_reference = (
        army.army_reference_data() if army_version >= ARMY_REFERENCE_SCHEMA_VERSION else None
    )
    rules = RulesDatabase(rules_path)
    rules.validate()
    provenance = validate_set_provenance(army_path, rules_path)
    if provenance["status"] == "matched" and (
        ("history" in provenance) != (army_version == HISTORY_ARMY_SCHEMA_VERSION)
    ):
        raise ValueError("Army history schema differs from recorded build provenance")
    if require_complete and provenance["status"] != "matched":
        raise ValueError("Complete embedded sets require recorded matched build provenance")
    for path in (army_path, rules_path, *registered_seasons.values()):
        _full_integrity_check(path)
    if require_complete:
        with closing(sqlite3.connect(rules_path.as_uri() + "?mode=ro", uri=True)) as db:
            if db.execute(
                "SELECT 1 FROM collections WHERE domain IN ('its', 'casual-scenarios') LIMIT 1"
            ).fetchone() is not None:
                raise ValueError(
                    "Complete N5 Rules database contains an ITS-owned collection "
                    "or a casual-scenario collection"
                )
    season_manifest: dict[str, dict[str, Any]] = {}
    if registered_seasons:
        registry = PublicationRegistry(rules, registered_seasons)
        season_manifest = registry.season_manifest()
        if provenance["status"] == "matched":
            from .build_provenance import recorded_build_input_sha256

            for season, publication in season_manifest.items():
                _filename, source = SEASON_DATABASE_SOURCES[season]
                expected = recorded_build_input_sha256(army_path, source)
                if publication["sourceSha256"] != expected:
                    raise ValueError(
                        f"ITS database {season} does not match selected build source identity"
                    )
                if require_complete:
                    registered_library = season_shared_library_source(season)
                    pinned = publication.get("sharedScenarioLibrary")
                    if registered_library is None:
                        if pinned is not None:
                            raise ValueError(
                                f"ITS database {season} has an unregistered shared library"
                            )
                    elif (
                        not isinstance(pinned, dict)
                        or pinned.get("sha256") != recorded_build_input_sha256(
                            army_path, registered_library,
                        )
                    ):
                        raise ValueError(
                            f"ITS database {season} shared library provenance does not "
                            "match the selected build inputs"
                        )

    objects = rules.deployed_objects_payload(army_path)
    if objects is None or not objects["objects"]:
        raise ValueError("Database set lacks source-matched embedded deployed objects")
    variants, _ = load_runtime_variant_usage(army_path, rules_path)
    if variants is None or not variants["variants"] or variants["formatVersion"] != 2:
        raise ValueError("Database set lacks a source-matched v2 variant publication")
    weapons = rules.weapon_profile_citations_payload(army_path)
    if not weapons:
        raise ValueError("Database set lacks source-matched Weapon profile citations")
    chart = rules.restriction_chart_payload() if schema_version >= 13 else None
    if schema_version >= 13 and (chart is None or len(chart["rows"]) != 6):
        raise ValueError("Database set lacks a complete embedded Restrictions chart")

    trait_links = rules.trait_wiki_links_payload() if schema_version >= 14 else None
    if schema_version >= 14 and not trait_links:
        raise ValueError("Database set lacks complete embedded Trait Wiki links")

    saving_rolls = (
        rules.combined_saving_rolls_payload(army_path)
        if schema_version >= 15 else None
    )
    if schema_version >= 15 and (saving_rolls is None or len(saving_rolls) != 6):
        raise ValueError("Database set lacks exact reviewed Combined Saving Roll profiles")

    ammunition = rules.ammunition_references_payload(army_path) if schema_version >= 16 else None
    if schema_version >= 16 and (ammunition is None or len(ammunition) != 16):
        raise ValueError("Database set lacks complete reviewed Ammunition links")

    properties = rules.weapon_properties_payload(army_path) if schema_version >= 17 else None
    if schema_version >= 17 and (properties is None or len(properties) != 12):
        raise ValueError("Database set lacks source-matched Weapon Properties")

    fingerprints = {}
    for name in sorted(names):
        with (directory / name).open("rb") as stream:
            fingerprints[name] = hashlib.file_digest(stream, "sha256").hexdigest()
    if require_complete and PublishedSearchIndex.select(
        rules_path, search_scope(fingerprints[ARMY_DATABASE_FILENAME], season_manifest),
    ) is None:
        raise ValueError("Global search publication does not match selected database set")
    return {
        "layout": (
            f"v{schema_version}-six-file" if require_complete
            else f"v{schema_version}-two-file"
        ),
        "integrityCheck": "full",
        "buildProvenance": provenance,
        "schemaVersion": schema_version,
        "deployedObjects": len(objects["objects"]),
        "unresolvedDeliveries": len(objects["unresolvedDeliveries"]),
        "variantGroups": len(variants["variants"]),
        **({"equipmentPresentationEncodings": len(encodings)} if encodings is not None else {}),
        **({"skillSourceClassifications": len(classifications)}
           if classifications is not None else {}),
        "variantPublicationVersion": variants["formatVersion"],
        "reviewedWeapons": len({key[0] for key in weapons}),
        **({"restrictionChartRows": len(chart["rows"])} if chart is not None else {}),
        **({"traitWikiLinks": len(trait_links)} if trait_links is not None else {}),
        **({"combinedSavingRollProfiles": len(saving_rolls)} if saving_rolls is not None else {}),
        **({"ammunitionReferences": len(ammunition)} if ammunition is not None else {}),
        **({"weaponProperties": len(properties)} if properties is not None else {}),
        "sha256": fingerprints,
        "seasons": season_manifest,
        **({
            "publishedSymbolMappings": sum(len(symbols[field]) for field in (
                "factionIdToPublishedPath", "unitSlugToPublishedPath",
                "unitProfileLogoToPublishedPath", "profileIdentityToPublishedPath",
            )),
            "publishedSymbolAssets": len(symbols["publishedSha256ByPath"]),
        } if symbols is not None else {}),
        **({
            "armyOverviewSummaries": len(army_reference[0]),
            "legacyArmyIdentities": len(army_reference[1]),
        } if army_reference is not None else {}),
        **({
            "hiddenUnitCharacteristics": len(filter_semantics.hidden_characteristics),
            "sourceClassificationMemberships": len(filter_semantics.classification_memberships),
        } if filter_semantics is not None else {}),
    }


def database_set_health_report(directory: Path) -> dict[str, Any]:
    """Report selected-set health, including failures, for the existing health CLI."""
    report: dict[str, Any] = {
        "format": "InfinityDB database-set health",
        "formatVersion": 1,
        "directory": str(Path(directory).resolve()),
        "status": "unhealthy",
        "sourcePolicyFreshness": "not-checked",
        "graphicalAssets": "not-checked",
    }
    try:
        report.update(validate_database_set(directory, require_complete=True))
    except (OSError, sqlite3.Error, ValueError, KeyError, TypeError) as exc:
        report["error"] = str(exc)
    else:
        report["status"] = "healthy"
    return report
