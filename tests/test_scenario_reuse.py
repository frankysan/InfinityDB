"""Synthetic ITS 17/18 reuse tests; fixture content is not historical ITS 17 evidence."""
from __future__ import annotations

import hashlib
import json
from copy import deepcopy
from pathlib import Path

import pytest

from infinity_db.curated import load_curated_document
from infinity_db.its_season_database import (
    build_its_database,
    inspect_its_database,
    select_its_scenario,
)
from infinity_db.its_source_family import project_its_source_family
from infinity_db.scenario_components import ScenarioComponents
from infinity_db.scenario_reuse import (
    LIBRARY_FORMAT,
    materialize_shared_scenarios,
)

ROOT = Path(__file__).resolve().parents[1]
ITS18 = ROOT / "data/curated/its/n5-its-season-18.json"
SCENARIO_ID = "scenario:battleground"
VERSION = "synthetic-v1"
REVISION17 = "2025.09.01"


def _write(path: Path, value: dict) -> Path:
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return path


def _fixture(tmp_path: Path) -> tuple[dict, Path, Path, dict]:
    # Use historical ITS 18 facts as an authoring *shape*. The second
    # season and its citations are synthetic and must never be shipped.
    original = project_its_source_family(
        load_curated_document(ITS18), revision="2026.09.01",
    )
    record = deepcopy(original["records"][0])
    assert record["id"] == SCENARIO_ID
    source_id = "synthetic-its17-pdf"
    local_citations = deepcopy(record["citations"])
    for citation in local_citations:
        citation["sourceId"] = source_id
    library = {
        "format": LIBRARY_FORMAT, "formatVersion": 1, "id": "synthetic-shared",
        "definitions": [{
            "id": SCENARIO_ID, "version": VERSION,
            "origin": {
                "sourceCollectionId": original["collection"]["id"],
                "seasonId": "its-18",
                "revision": original["scenarioCollection"]["revision"],
                "sourceIds": sorted({c["sourceId"] for c in record["citations"]}),
            },
            "record": record, "components": [],
        }],
    }
    library_path = _write(tmp_path / "shared.json", library)
    source = deepcopy(original)
    source["collection"].update(
        id="its-season-17-synthetic", title="Synthetic ITS 17",
        effectiveFrom="2025-09-01",
    )
    source["scenarioCollection"].update(
        id="its-17", title="Synthetic ITS 17", revision=REVISION17,
        members=[{
            "scenarioId": SCENARIO_ID,
            "sharedDefinition": {
                "version": VERSION, "citations": local_citations,
                "review": deepcopy(record["review"]),
                "componentCitations": {},
                "overrides": [{
                    "target": SCENARIO_ID, "field": "summary",
                    "value": "Synthetic alternate-season summary, not historical evidence.",
                }],
            },
        }],
    )
    source["sources"] = [{
        **source["sources"][0],
        "id": source_id, "title": "Synthetic ITS 17 publication",
        "version": REVISION17, "publishedDate": "2025-09-01",
        "sha256": "ab" * 32,
        "localPath": "tests/fixtures/nonexistent-its17.pdf",
        "url": "https://example.invalid/synthetic-its17",
    }]
    source["records"] = []
    source["seasonPolicies"] = []
    source["sharedScenarioLibrary"] = {
        "id": library["id"],
        "sha256": hashlib.sha256(library_path.read_bytes()).hexdigest(),
    }
    return source, library_path, _write(tmp_path / "synthetic17.json", source), record


def test_two_season_reuse_preserves_publication_and_materialized_records(
    tmp_path: Path,
) -> None:
    source, library_path, source_path, original = _fixture(tmp_path)
    output = tmp_path / "its_17.db"
    built = build_its_database(source_path, output, shared_library=library_path)
    inspected = inspect_its_database(
        output, source=source_path, shared_library=library_path, core_revision="5.3",
        require_current_builder=True,
    )
    assert built == inspected
    assert built["inputIdentity"]["sharedScenarioLibrary"] == source["sharedScenarioLibrary"]
    selected = select_its_scenario(
        output, season_id="its-17", revision=REVISION17, scenario_id=SCENARIO_ID,
    )
    assert selected is not None
    record = selected["record"]
    assert record["id"] == original["id"]
    assert record["facts"] == original["facts"]
    assert record["summary"].startswith("Synthetic alternate-season")
    assert record["citations"] == source["scenarioCollection"]["members"][0][
        "sharedDefinition"
    ]["citations"]
    assert record["scope"]["seasons"] == ["its-17"]
    assert record["sharedDefinition"] == {
        "libraryId": "synthetic-shared", "id": SCENARIO_ID, "version": VERSION,
        "origin": {
            "sourceCollectionId": "its-season-18-2026.09.01",
            "seasonId": "its-18", "revision": "2026.09.01",
            "sourceIds": ["its-season-18-en-pdf"],
        },
    }
    assert [source["id"] for source in selected["publication"]["sources"]] == [
        "synthetic-its17-pdf",
    ]
    assert selected["publication"]["revision"] == REVISION17
    assert selected["publication"]["sourceCollectionId"] == "its-season-17-synthetic"
    # No cross-database dependency: all record facts and citations are local.
    assert output.is_file() and output.stat().st_size > 0
    assert build_its_database(source_path, tmp_path / "repeat.db",
                              shared_library=library_path)["sha256"] == built["sha256"]
    with pytest.raises(ValueError, match="library bytes"):
        inspect_its_database(output, shared_library=ITS18)


@pytest.mark.parametrize(("edit", "message"), [
    (lambda s: s["scenarioCollection"]["members"][0]["sharedDefinition"].update(
        version="unregistered"), "Unknown pinned"),
    (lambda s: s["scenarioCollection"]["members"][0]["sharedDefinition"]["overrides"].append(
        {"target": SCENARIO_ID, "field": "summary", "value": "Second"}
    ), "Conflicting"),
    (lambda s: s["scenarioCollection"]["members"][0]["sharedDefinition"]["overrides"][0].update(
        target="scenario:not-battleground"), "unknown target"),
    (lambda s: s["scenarioCollection"]["members"][0]["sharedDefinition"]["overrides"][0].update(
        field="facts.mission.rules"), "Unsupported"),
    (lambda s: s["scenarioCollection"]["members"][0]["sharedDefinition"]["overrides"][0].update(
        field="facts.playRequirements.hvts", value=-1), "non-negative"),
    (lambda s: s["scenarioCollection"]["members"][0]["sharedDefinition"].update(
        citations=[{"sourceId": "its-season-18-en-pdf", "page": 1}]
    ), "outside its publication"),
    (lambda s: s["scenarioCollection"]["members"][0]["sharedDefinition"].update(
        componentCitations={"geometry:unknown": []}
    ), "must match"),
    (lambda s: s["scenarioCollection"]["members"][0]["sharedDefinition"]["review"].update(
        status="draft"
    ), "requires reviewed evidence"),
    (lambda s: s["records"].append({"id": SCENARIO_ID}), "conflicts with a local"),
])
def test_reuse_fails_closed_on_invalid_season_binding(
    tmp_path: Path, edit, message: str,
) -> None:
    source, library, _, _ = _fixture(tmp_path)
    edit(source)
    with pytest.raises(ValueError, match=message):
        materialize_shared_scenarios(source, library)


def test_missing_library_and_wrong_digest_fail_closed(tmp_path: Path) -> None:
    source, library, source_path, _ = _fixture(tmp_path)
    with pytest.raises(ValueError, match="path is required"):
        build_its_database(source_path, tmp_path / "missing.db")
    source["sharedScenarioLibrary"]["sha256"] = "0" * 64
    with pytest.raises(ValueError, match="SHA-256"):
        materialize_shared_scenarios(source, library)




def test_version_pinned_shared_components_compose_in_season_database(tmp_path: Path) -> None:
    source, library_path, source_path, original = _fixture(tmp_path)
    library = json.loads(library_path.read_text(encoding="utf-8"))
    record = deepcopy(original)
    facts = record["facts"]
    mission = facts["mission"]
    facts["definitionVersion"] = 2
    components = []

    def component(kind: str, name: str, payload: dict) -> dict:
        identity = f"{kind}:{name}"
        components.append({
            "id": identity, "kind": kind, "version": "v1",
            "payload": deepcopy(payload), "citations": deepcopy(record["citations"]),
            "scenarios": [SCENARIO_ID],
        })
        return {"ref": identity, "version": "v1"}

    for config in facts["configurations"]:
        config["geometry"] = component(
            "geometry", f"synthetic-{config['id']}", config["geometry"],
        )
    setup = {key: mission[key] for key in ("sides", "gameSizes")}
    objectives = mission["objectives"]
    endings = mission["endConditions"]
    facts["mission"] = {
        "setup": component("setup", "synthetic-battleground", setup),
        "objectives": [
            component("objective", f"synthetic-{index}", objective)
            for index, objective in enumerate(objectives)
        ],
        "rules": [],
        "endConditions": [
            component("end-condition", f"synthetic-{index}", ending)
            for index, ending in enumerate(endings)
        ],
        "sourceIssues": deepcopy(mission["sourceIssues"]),
    }
    library["definitions"][0]["record"] = record
    library["definitions"][0]["components"] = components
    _write(library_path, library)
    source["sharedScenarioLibrary"]["sha256"] = hashlib.sha256(
        library_path.read_bytes()
    ).hexdigest()
    binding = source["scenarioCollection"]["members"][0]["sharedDefinition"]
    binding["componentCitations"] = {
        component["id"]: deepcopy(binding["citations"])
        for component in components
    }
    _write(source_path, source)
    output = tmp_path / "composed.db"
    built = build_its_database(source_path, output, shared_library=library_path)
    assert built["scenarios"][0]["id"] == SCENARIO_ID
    selected = select_its_scenario(
        output, season_id="its-17", revision=REVISION17, scenario_id=SCENARIO_ID,
    )
    assert selected is not None
    resolved = selected["record"]
    assert resolved["facts"]["definitionVersion"] == 1
    assert len(resolved["facts"]["componentSources"]) == len(components)
    assert {c["citations"][0]["sourceId"] for c in resolved["facts"]["componentSources"]} == {
        "synthetic-its17-pdf",
    }
    assert resolved["facts"]["configurations"] == original["facts"]["configurations"]
    for entry in library["definitions"][0]["components"]:
        if entry["kind"] == "geometry":
            entry["payload"] = {"ref": entry["id"], "version": "v1"}
            break
    _write(library_path, library)
    source["sharedScenarioLibrary"]["sha256"] = hashlib.sha256(
        library_path.read_bytes()
    ).hexdigest()
    _write(source_path, source)
    with pytest.raises(ValueError, match="Cyclic"):
        build_its_database(source_path, tmp_path / "cyclic.db", shared_library=library_path)

def _shared_component_across_scenarios(tmp_path: Path) -> tuple[dict, dict, Path, Path]:
    """Two synthetic scenario definitions share one versioned, source-cited setup."""
    source, library_path, _, original = _fixture(tmp_path)
    library = json.loads(library_path.read_text(encoding="utf-8"))
    second_id = "scenario:synthetic-neighbor"
    setup_id = "setup:synthetic-shared-sizes"
    mission = original["facts"]["mission"]
    setup = {
        "id": setup_id,
        "kind": "setup",
        "version": "v1",
        "payload": {
            "sides": deepcopy(mission["sides"]),
            "gameSizes": deepcopy(mission["gameSizes"]),
        },
        "citations": deepcopy(original["citations"]),
        "scenarios": [SCENARIO_ID, second_id],
    }
    library["components"] = [setup]
    base = deepcopy(library["definitions"][0])
    definitions = []
    for scenario_id in (SCENARIO_ID, second_id):
        definition = deepcopy(base)
        definition["id"] = scenario_id
        record = definition["record"]
        record["id"] = scenario_id
        if scenario_id == second_id:
            record["name"] = "Synthetic neighboring scenario"
        facts = record["facts"]
        facts["definitionVersion"] = 2
        old = facts["mission"]
        facts["mission"] = {
            "setup": {"ref": setup_id, "version": "v1"},
            "objectives": deepcopy(old["objectives"]),
            "rules": [],
            "endConditions": deepcopy(old["endConditions"]),
            "sourceIssues": deepcopy(old["sourceIssues"]),
        }
        definition["components"] = [{"ref": setup_id, "version": "v1"}]
        definitions.append(definition)
    library["definitions"] = definitions

    base_member = source["scenarioCollection"]["members"][0]
    base_member["sharedDefinition"]["componentCitations"] = {
        setup_id: [{
            "sourceId": "synthetic-its17-pdf",
            "page": 30,
            "section": "Synthetic first scenario setup",
        }],
    }
    alternate = deepcopy(base_member)
    alternate["scenarioId"] = second_id
    alternate["sharedDefinition"]["overrides"] = []
    alternate["sharedDefinition"]["componentCitations"][setup_id][0].update(
        page=31, section="Synthetic second scenario setup",
    )
    source["scenarioCollection"]["members"].append(alternate)
    library_path = _write(library_path, library)
    source["sharedScenarioLibrary"]["sha256"] = hashlib.sha256(
        library_path.read_bytes(),
    ).hexdigest()
    return source, library, _write(tmp_path / "two-scenarios.json", source), library_path


def test_reused_component_has_one_definition_and_per_scenario_citations(
    tmp_path: Path,
) -> None:
    source, library, source_path, library_path = _shared_component_across_scenarios(tmp_path)
    setup_id = library["components"][0]["id"]
    assert len(library["components"]) == 1
    assert all(definition["components"] == [{"ref": setup_id, "version": "v1"}]
               for definition in library["definitions"])
    resolved = materialize_shared_scenarios(source, library_path)
    definitions = resolved["scenarioComponents"]["definitions"]
    assert len(definitions) == 1
    assert definitions[0]["scenarios"] == [
        SCENARIO_ID, "scenario:synthetic-neighbor",
    ]
    assert {key: pins[0]["page"] for key, pins
            in definitions[0]["scenarioCitations"].items()} == {
        SCENARIO_ID: 30, "scenario:synthetic-neighbor": 31,
    }
    output = tmp_path / "its-17-reused-components.db"
    built = build_its_database(source_path, output, shared_library=library_path)
    assert {row["id"] for row in built["scenarios"]} == {
        SCENARIO_ID, "scenario:synthetic-neighbor",
    }
    for scenario_id, expected_page in (
        (SCENARIO_ID, 30), ("scenario:synthetic-neighbor", 31),
    ):
        selected = select_its_scenario(
            output, season_id="its-17", revision=REVISION17,
            scenario_id=scenario_id,
        )
        assert selected is not None
        record = selected["record"]
        assert record["facts"]["definitionVersion"] == 1
        assert record["facts"]["mission"]["gameSizes"] == (
            library["components"][0]["payload"]["gameSizes"]
        )
        assert record["facts"]["componentSources"] == [{
            "id": setup_id,
            "citations": [{
                "sourceId": "synthetic-its17-pdf",
                "page": expected_page,
                "section": (
                    "Synthetic first scenario setup" if expected_page == 30
                    else "Synthetic second scenario setup"
                ),
            }],
        }]
    assert build_its_database(
        source_path, tmp_path / "reused-components-repeat.db",
        shared_library=library_path,
    )["sha256"] == built["sha256"]


@pytest.mark.parametrize(("mutate", "message"), [
    (
        lambda source, library: library["definitions"][1]["components"][0].update(
            version="v2",
        ),
        "Unknown pinned shared component",
    ),
    (
        lambda source, library: library["definitions"][1]["components"].append({
            **deepcopy(library["components"][0]),
            "payload": {"sides": [], "gameSizes": []},
        }),
        "Conflicting pinned shared component",
    ),
    (
        lambda source, library: library["components"][0].update(
            scenarios=[SCENARIO_ID],
        ),
        "incompatible scenario scope",
    ),
    (
        lambda source, library: source["scenarioCollection"]["members"][1][
            "sharedDefinition"
        ].update(componentCitations={}),
        "must match pinned component identities",
    ),
    (
        lambda source, library: source["scenarioCollection"]["members"][1][
            "sharedDefinition"
        ]["componentCitations"]["setup:synthetic-shared-sizes"][0].update(
            sourceId="its-season-18-en-pdf",
        ),
        "outside its publication",
    ),
])
def test_shared_component_reuse_rejects_unsafe_versions_and_sources(
    tmp_path: Path, mutate, message: str,
) -> None:
    source, library, _, library_path = _shared_component_across_scenarios(tmp_path)
    mutate(source, library)
    library_path = _write(library_path, library)
    source["sharedScenarioLibrary"]["sha256"] = hashlib.sha256(
        library_path.read_bytes(),
    ).hexdigest()
    with pytest.raises(ValueError, match=message):
        materialize_shared_scenarios(source, library_path)


def test_shared_component_citation_map_rejects_missing_scenario(tmp_path: Path) -> None:
    source, _library, _, library_path = _shared_component_across_scenarios(tmp_path)
    document = materialize_shared_scenarios(source, library_path)
    definition = document["scenarioComponents"]["definitions"][0]
    del definition["scenarioCitations"]["scenario:synthetic-neighbor"]
    with pytest.raises(ValueError, match="exact scenario scope"):
        ScenarioComponents(document)


def test_shared_scenario_membership_preserves_current_and_archived_source_family(
    tmp_path: Path,
) -> None:
    """One logical source retains fact tags after a definition moves to a library."""
    original = load_curated_document(ITS18)
    scenario_id = "scenario:battleground"
    record = next(item for item in original["records"] if item["id"] == scenario_id)
    library = {
        "format": LIBRARY_FORMAT, "formatVersion": 1,
        "id": "synthetic-revisioned-scenarios",
        "definitions": [{
            "id": scenario_id, "version": "v1",
            "origin": {
                "sourceCollectionId": original["collection"]["id"],
                "seasonId": "its-18",
                "revision": original["scenarioCollection"]["revision"],
                "sourceIds": sorted({cite["sourceId"] for cite in record["citations"]}),
            },
            "record": deepcopy(record),
            "components": [],
        }],
    }
    library_path = _write(tmp_path / "source-family-library.json", library)
    shared = deepcopy(original)
    shared["records"] = [item for item in shared["records"] if item["id"] != scenario_id]
    member = next(
        item for item in shared["scenarioCollection"]["members"]
        if item["scenarioId"] == scenario_id
    )
    member["sharedDefinition"] = {
        "version": "v1",
        "citations": deepcopy(record["citations"]),
        "review": deepcopy(record["review"]),
        "componentCitations": {},
        "overrides": [],
    }
    shared["sharedScenarioLibrary"] = {
        "id": library["id"], "sha256": hashlib.sha256(library_path.read_bytes()).hexdigest(),
    }
    source_path = _write(tmp_path / "its-family.json", shared)
    loaded = load_curated_document(source_path, shared_scenario_library=library_path)
    for revision in ("2026.09.11", "2026.09.01"):
        expected = project_its_source_family(original, revision=revision)
        actual = project_its_source_family(loaded, revision=revision)
        # Shared composition may move a scenario record, but neither scenario
        # membership nor independent season Skill/State records may change.
        expected_by_id = {item["id"]: item for item in expected["records"]}
        actual_by_id = {item["id"]: item for item in actual["records"]}
        assert len(expected_by_id) == len(expected["records"])
        assert len(actual_by_id) == len(actual["records"])
        assert set(actual_by_id) == set(expected_by_id)
        assert [item for item in actual["records"] if item["kind"] != "scenario"] == [
            item for item in expected["records"] if item["kind"] != "scenario"
        ]
        assert {
            item["id"] for item in actual["records"] if item["kind"] == "scenario"
        } == {
            member["scenarioId"] for member in actual["scenarioCollection"]["members"]
        }
        for identity, left in actual_by_id.items():
            right = expected_by_id[identity]
            without_origin = {key: value for key, value in left.items()
                              if key != "sharedDefinition"}
            assert without_origin == right
        assert actual["sources"] == expected["sources"]
        assert actual["scenarioCollection"] == expected["scenarioCollection"]
    built = build_its_database(
        source_path, tmp_path / "revisioned.db", shared_library=library_path,
    )
    assert built["scenarios"]
    selected = select_its_scenario(
        tmp_path / "revisioned.db", season_id="its-18",
        revision="2026.09.11", scenario_id=scenario_id,
    )
    assert selected is not None
    assert selected["record"]["sharedDefinition"]["version"] == "v1"



def test_complete_set_builder_registers_shared_library_source(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Registered season builds use pinned library bytes and remain self-contained."""
    from infinity_db import database_set, database_set_builder

    source, library_path, _, _ = _fixture(tmp_path)
    root = tmp_path / "checkout"
    season_relative = "data/curated/its/n5-its-season-17.json"
    library_relative = "data/curated/its/shared/synthetic-library.json"
    season_file = root / season_relative
    shared_file = root / library_relative
    shared_file.parent.mkdir(parents=True, exist_ok=True)
    shared_file.write_bytes(library_path.read_bytes().replace(b"\r\n", b"\n"))
    source["sharedScenarioLibrary"]["sha256"] = hashlib.sha256(
        shared_file.read_bytes()
    ).hexdigest()
    season_file.parent.mkdir(parents=True, exist_ok=True)
    season_file.write_bytes(
        (json.dumps(source, ensure_ascii=False, indent=2) + "\n").encode("utf-8")
    )
    assert b"\r\n" not in shared_file.read_bytes()
    assert source["sharedScenarioLibrary"]["sha256"] == hashlib.sha256(
        shared_file.read_bytes().replace(b"\r\n", b"\n")
    ).hexdigest()
    registration = {"its-17": ("its_17.db", season_relative)}
    monkeypatch.setattr(database_set, "SEASON_DATABASE_SOURCES", registration)
    monkeypatch.setattr(database_set_builder, "SEASON_DATABASE_SOURCES", registration)
    monkeypatch.setattr(
        database_set, "SEASON_SHARED_LIBRARY_SOURCES", {"its-17": library_relative},
    )
    stage = tmp_path / "stage"
    stage.mkdir()
    database_set_builder._build_registered_seasons(stage, root, "5.3")
    output = stage / "its_17.db"
    report = inspect_its_database(
        output, source=season_file, core_revision="5.3",
        shared_library=shared_file, require_current_builder=True,
    )
    assert report["inputIdentity"]["sharedScenarioLibrary"] == source[
        "sharedScenarioLibrary"
    ]
    assert report["scenarios"][0]["id"] == SCENARIO_ID
    from infinity_db.publication_registry import PublicationRegistry
    from infinity_db.rules_database import RulesDatabase

    registry = PublicationRegistry(
        RulesDatabase(ROOT / "data/generated/rules_n5.db"), {"its-17": output},
    )
    assert registry.season_manifest()["its-17"]["sharedScenarioLibrary"] == source[
        "sharedScenarioLibrary"
    ]
    before = output.read_bytes()

    shared_file.write_bytes(shared_file.read_bytes() + b"\n")
    with pytest.raises(ValueError, match="SHA-256"):
        database_set_builder._build_registered_seasons(stage, root, "5.3")
    assert output.read_bytes() == before

    shared_file.write_bytes(library_path.read_bytes())
    monkeypatch.delitem(database_set.SEASON_SHARED_LIBRARY_SOURCES, "its-17")
    with pytest.raises(ValueError, match="library path is required"):
        database_set_builder._build_registered_seasons(stage, root, "5.3")
    assert output.read_bytes() == before


@pytest.mark.parametrize("relative", [
    "../shared.json",
    "data/curated/its/other.json",
    "data/curated/its/shared/../library.json",
    "C:/source/shared.json",
    "local/data/curated/its/shared/library.json",
    "data\\curated\\its\\shared\\library.json",
])
def test_registered_library_paths_are_restricted(
    monkeypatch: pytest.MonkeyPatch, relative: str,
) -> None:
    from infinity_db import database_set

    monkeypatch.setitem(
        database_set.SEASON_SHARED_LIBRARY_SOURCES, "its-18", relative,
    )
    with pytest.raises(ValueError, match="Invalid shared ITS library source"):
        database_set.season_shared_library_source("its-18")


def test_library_registration_cannot_activate_an_unregistered_season(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from infinity_db import database_set

    unknown = "its-999"
    assert unknown not in database_set.SEASON_DATABASE_SOURCES
    monkeypatch.setitem(
        database_set.SEASON_SHARED_LIBRARY_SOURCES, unknown,
        "data/curated/its/shared/synthetic-library.json",
    )
    with pytest.raises(ValueError, match="unknown season"):
        database_set.season_shared_library_source(unknown)


def test_shared_component_versions_and_reference_cycles_are_checked() -> None:
    # The existing resolver remains the only component composition engine.
    document = {
        "records": [{"id": SCENARIO_ID, "kind": "scenario",
                     "facts": {"definitionVersion": 1}}],
        "scenarioComponents": {
            "formatVersion": 1,
            "definitions": [{
                "id": "geometry:test", "kind": "geometry", "version": "v1",
                "payload": {"ref": "geometry:test", "version": "v1"},
                "scenarios": [SCENARIO_ID], "citations": [{"sourceId": "synthetic"}],
            }],
        },
    }
    with pytest.raises(ValueError, match="Cyclic"):
        ScenarioComponents(document)
    document["scenarioComponents"]["definitions"][0]["payload"] = {
        "ref": "geometry:other", "version": "v1",
    }
    with pytest.raises(ValueError, match="Unknown"):
        ScenarioComponents(document)


ITS16 = ROOT / "data/curated/its/n5-its-season-16.json"
CROSS_SEASON = ROOT / "data/curated/its/shared/its-cross-season-components-v1.json"
ITS17 = ROOT / "data/curated/its/n5-its-season-17.json"
ITS17_LIBRARY = ROOT / "data/curated/its/shared/its17-scenarios-v1.json"


def test_its16_annihilation_pilot_reuses_reviewed_components(tmp_path: Path) -> None:
    output = tmp_path / "its16.db"
    built = build_its_database(ITS16, output, core_revision="5.1", shared_library=CROSS_SEASON)
    assert built["inputIdentity"]["seasonId"] == "its-16"
    assert built["inputIdentity"]["requiredCoreRulesRevision"] == "5.1"
    assert [item["id"] for item in built["scenarios"]] == [
        "scenario:frontline", "scenario:supremacy", "scenario:annihilation",
        "scenario:battleground", "scenario:superiority",
        "scenario:acquisition", "scenario:uplink-center",
        "scenario:cutthroat", "scenario:decapitation", "scenario:b-pong", "scenario:evacuation",
        "scenario:last-launch", "scenario:panic-room",
        "scenario:biotechvore", "scenario:frostbyte",
        "scenario:firefight", "scenario:the-armory",
        "scenario:supplies", "scenario:capture-and-protect",
        "scenario:highly-classified", "scenario:countermeasures",
        "scenario:mindwipe", "scenario:unmasking",
    ]
    selected = select_its_scenario(
        output, season_id="its-16", revision="0.2", scenario_id="scenario:annihilation",
    )
    assert selected is not None
    facts = selected["record"]["facts"]
    old = load_curated_document(ITS17, shared_scenario_library=ITS17_LIBRARY)
    later = load_curated_document(ITS18)
    for doc in (old, later):
        comparison = next(r for r in doc["records"] if r["id"] == "scenario:annihilation")
        for field in ("objectives", "endConditions", "gameSizes", "rules"):
            assert facts["mission"][field] == comparison["facts"]["mission"][field]
    assert facts["eventContext"] == {
        "reinforcements": {"en": "not-declared", "es": "not-declared"},
        "tacticalSupportOptions": 0,
    }
    assert len(facts["componentSources"]) == 4
    for component in facts["componentSources"]:
        assert {c["sourceId"] for c in component["citations"]} == {
            "its-season-16-v0.2-en-pdf", "its-season-16-v0.2-es-pdf",
        }
    issues = facts["mission"]["sourceIssues"]
    assert {issue["objectiveId"] for issue in issues} == {"destroy-forces", "preserve-forces"}
    assert all(issue["armyPoints"] == [350] and "275" in issue["description"] for issue in issues)
    assert [size["armyPoints"] for size in facts["mission"]["gameSizes"]] == [
        150, 200, 250, 300, 350, 400,
    ]


def test_its16_sector_missions_retain_distinct_awards_and_shared_citations(tmp_path: Path) -> None:
    output = tmp_path / "its16.db"
    build_its_database(ITS16, output, core_revision="5.1", shared_library=CROSS_SEASON)
    missions = {}
    for slug in ("frontline", "battleground"):
        selected = select_its_scenario(
            output, season_id="its-16", revision="0.2", scenario_id=f"scenario:{slug}",
        )
        assert selected is not None
        missions[slug] = selected["record"]["facts"]
    front, battle = missions["frontline"], missions["battleground"]
    for facts, central, far, classified, hvts in (
        (front, 2, 3, 4, 1), (battle, 3, 4, 0, 0),
    ):
        objectives = {obj["id"]: obj for obj in facts["mission"]["objectives"]}
        assert objectives["near-sector-a"]["maximumPoints"] == 1
        assert objectives["near-sector-b"]["maximumPoints"] == 1
        assert objectives["central-sector"]["maximumPoints"] == central
        assert objectives["far-sector-a"]["maximumPoints"] == far
        assert objectives["far-sector-b"]["maximumPoints"] == far
        assert facts["playRequirements"]["classifiedObjectives"] == classified
        assert facts["playRequirements"]["hvts"] == hvts
        assert facts["mission"]["endConditions"][0]["condition"]["rounds"] == 3
    assert {rule["id"] for rule in front["mission"]["rules"]} >= {
        "intelcom", "quantum-anomaly-zones",
    }
    assert {rule["id"] for rule in battle["mission"]["rules"]} >= {
        "key-ops", "threaten-key-ops",
    }
    for facts, pages in ((front, {37, 45}), (battle, {63, 62})):
        pins = next(
            c["citations"] for c in facts["componentSources"]
            if c["id"] == "objective:battleground-near-sector-a"
        )
        assert {c["page"] for c in pins} == pages
    old = load_curated_document(ITS17, shared_scenario_library=ITS17_LIBRARY)
    baseline = next(r for r in old["records"] if r["id"] == "scenario:battleground")
    assert battle["mission"]["objectives"] == baseline["facts"]["mission"]["objectives"]


def test_its16_quadrant_missions_preserve_distinct_scoring(tmp_path: Path) -> None:
    output = tmp_path / "its16.db"
    build_its_database(ITS16, output, core_revision="5.1", shared_library=CROSS_SEASON)
    records = {}
    for slug in ("superiority", "supremacy"):
        selected = select_its_scenario(
            output, season_id="its-16", revision="0.2", scenario_id=f"scenario:{slug}",
        )
        assert selected is not None
        records[slug] = selected["record"]["facts"]
    superiority, supremacy = records["superiority"], records["supremacy"]
    for facts, classified, hvts in ((superiority, 0, 0), (supremacy, 1, 1)):
        mission = facts["mission"]
        objectives = {obj["id"]: obj for obj in mission["objectives"]}
        assert objectives["hack-consoles"]["maximumPoints"] == 3
        assert objectives["dominate-more-quadrants"]["maximumPointsPerRound"] == 2
        assert facts["playRequirements"]["classifiedObjectives"] == classified
        assert facts["playRequirements"]["hvts"] == hvts
        assert [end["id"] for end in mission["endConditions"]] == ["round-limit", "retreat"]
        assert "hacker-bonus" in {rule["id"] for rule in mission["rules"]}
        assert "operational-learning" not in {rule["id"] for rule in mission["rules"]}
    assert supremacy["mission"]["objectives"][0]["awards"][1]["condition"]["minimum"] == 1
    assert supremacy["mission"]["objectives"][0]["awards"][1]["condition"]["comparison"] == "equal"
    assert supremacy["mission"]["objectives"][0]["aggregation"] == "exclusive"
    assert len(superiority["mission"]["objectives"][0]["awards"]) == 1
    assert {obj["id"] for obj in supremacy["mission"]["objectives"]} == {
        "dominate-more-quadrants", "hack-consoles", "classified-objective", "intelcom-provisions",
    }
    assert {rule["id"] for rule in supremacy["mission"]["rules"]} >= {
        "qaz-creatures", "intelcom-provisions",
    }
    for facts, pages in ((superiority, {67, 66}), (supremacy, {53})):
        citations = next(
            c["citations"] for c in facts["componentSources"]
            if c["id"] == "objective:superiority-hack-consoles"
        )
        assert {c["page"] for c in citations} == pages


def test_its16_antenna_missions_preserve_distinct_requirements(tmp_path: Path) -> None:
    output = tmp_path / "its16.db"
    report = build_its_database(ITS16, output, core_revision="5.1", shared_library=CROSS_SEASON)
    assert [rule["id"] for rule in report["seasonRules"]] == ["rule:tactical-support"]
    records = {}
    for slug in ("acquisition", "uplink-center"):
        selected = select_its_scenario(
            output, season_id="its-16", revision="0.2", scenario_id=f"scenario:{slug}",
        )
        assert selected is not None
        records[slug] = selected["record"]["facts"]
    acquisition, uplink = records["acquisition"], records["uplink-center"]
    assert acquisition["mission"]["objectives"][:3] == uplink["mission"]["objectives"][:3]
    assert [obj["maximumPoints"] for obj in uplink["mission"]["objectives"]] == [4, 2, 3, 1]
    assert acquisition["mission"]["objectives"][-1]["id"] == "classified-objective"
    assert uplink["mission"]["objectives"][-1]["id"] == "active-lieutenant"
    for facts, tactical, classified, hvts, pages in (
        (acquisition, 1, 1, 1, {18}), (uplink, 0, 0, 0, {68, 69}),
    ):
        assert facts["eventContext"]["tacticalSupportOptions"] == tactical
        assert facts["playRequirements"]["classifiedObjectives"] == classified
        assert facts["playRequirements"]["hvts"] == hvts
        geometry = facts["configurations"][0]["geometry"]
        markers = {element["id"]: element for element in geometry["elements"]}
        assert markers["antenna-left"]["x"] == 4
        assert markers["antenna-right"]["x"] == 20
        assert markers["tech-coffin"]["x"] == 12
        assert [end["id"] for end in facts["mission"]["endConditions"]] == [
            "round-limit", "retreat",
        ]
        pins = next(
            c["citations"] for c in facts["componentSources"]
            if c["id"] == "objective:uplink-center-activate-communication-antennas"
        )
        assert {c["page"] for c in pins} == pages
        rules = {rule["id"] for rule in facts["mission"]["rules"]}
        assert "engineer-hacker-bonus" in rules
        assert "operational-learning" not in rules
        assert ("qaz-creatures" in rules) == bool(tactical)


def test_its16_lieutenant_missions_preserve_distinct_elimination_rules(tmp_path: Path) -> None:
    output = tmp_path / "its16.db"
    build_its_database(ITS16, output, core_revision="5.1", shared_library=CROSS_SEASON)
    records = {}
    for slug in ("cutthroat", "decapitation"):
        selected = select_its_scenario(
            output, season_id="its-16", revision="0.2", scenario_id=f"scenario:{slug}",
        )
        assert selected is not None
        records[slug] = selected["record"]["facts"]
    cut, dec = records["cutthroat"], records["decapitation"]
    for facts, hvts in ((cut, 0), (dec, 2)):
        mission = facts["mission"]
        assert [obj["maximumPoints"] for obj in mission["objectives"][:3]] == [3, 2, 3]
        assert facts["playRequirements"]["hvts"] == hvts
        assert facts["playRequirements"]["classifiedObjectives"] == 0
        assert facts["eventContext"]["reinforcements"] == {"en": "suitable", "es": "suitable"}
        assert mission["endConditions"][0]["condition"]["rounds"] == 3
        assert len(mission["endConditions"]) == 1
        assert {"no-quarter", "reinforced-tactical-link"} <= {
            rule["id"] for rule in mission["rules"]
        }
    assert [obj["id"] for obj in cut["mission"]["objectives"][-2:]] == [
        "kill-enemy-key-ops", "kill-more-with-key-ops",
    ]
    assert dec["mission"]["objectives"][-1]["maximumPoints"] == 4
    assert dec["mission"]["objectives"][-1]["id"] == "kill-designated-targets"
    assert dec["mission"]["sourceIssues"][0]["id"] == (
        "its16-decapitation-lieutenant-elimination-timing"
    )
    assert {"hazmat-ops", "quantum-anomaly-zones", "mission-ending-source-note"} <= {
        rule["id"] for rule in dec["mission"]["rules"]
    }
    assert {c["id"] for c in dec["componentSources"]} == {
        "objective:cutthroat-kill-more-army-points",
    }
    assert len(cut["componentSources"]) == 6


def test_its16_beacon_and_evacuation_retain_original_rules(tmp_path: Path) -> None:
    output = tmp_path / "its16.db"
    build_its_database(ITS16, output, core_revision="5.1", shared_library=CROSS_SEASON)
    records = {}
    for slug in ("b-pong", "evacuation"):
        selected = select_its_scenario(
            output, season_id="its-16", revision="0.2", scenario_id=f"scenario:{slug}",
        )
        assert selected is not None
        records[slug] = selected["record"]["facts"]
    beacon, evac = records["b-pong"], records["evacuation"]
    for facts, hvts in ((beacon, 1), (evac, 2)):
        assert facts["eventContext"]["tacticalSupportOptions"] == 2
        assert facts["playRequirements"]["hvts"] == hvts
        assert facts["playRequirements"]["classifiedObjectives"] == 2
        assert facts["mission"]["objectives"][-1]["maximumPoints"] == 2
        assert facts["mission"]["objectives"][-1]["awards"][0]["objectivePoints"] == 1
    assert [obj["maximumPoints"] for obj in beacon["mission"]["objectives"]] == [2, 3, 3, 2]
    assert [obj["maximumPoints"] for obj in evac["mission"]["objectives"]] == [4, 4, 2]
    assert evac["mission"]["objectives"][1]["awards"][0]["objectivePoints"] == 2
    assert len(beacon["mission"]["endConditions"]) == 1
    assert len(evac["mission"]["endConditions"]) == 2
    relocate = next(r for r in beacon["mission"]["rules"] if r["id"] == "relocate-tracking-beacon")
    assert "declaring the Skill" in relocate["skillFacts"]["effects"][0]
    assert len(beacon["mission"]["sourceIssues"]) == 5
    assert evac["mission"]["sourceIssues"] == []
    rules = {r["id"]: r for r in evac["mission"]["rules"]}
    assert "forward-observer-bonus" in rules and "operational-learning" not in rules
    assert "Basic Short Skill" in rules["civevac-season-16"]["paragraphs"][0]
    assert rules["activate-extraction-console"]["skillFacts"]["restrictions"] == [
        "This Skill cannot be declared during the first Game Round.",
    ]
    for facts, pages in ((beacon, {20, 22}), (evac, {30, 40})):
        citations = next(
            c["citations"] for c in facts["componentSources"]
            if c["id"] == "objective:b-pong-classified-objectives"
        )
        assert {c["page"] for c in citations} == pages


def test_its16_room_missions_preserve_distinct_rules(tmp_path: Path) -> None:
    output = tmp_path / "its16.db"
    build_its_database(ITS16, output, core_revision="5.1", shared_library=CROSS_SEASON)
    records = {}
    for slug in ("last-launch", "panic-room"):
        selected = select_its_scenario(
            output, season_id="its-16", revision="0.2", scenario_id=f"scenario:{slug}",
        )
        assert selected is not None
        records[slug] = selected["record"]["facts"]
    launch, panic = records["last-launch"], records["panic-room"]
    assert [obj["maximumPoints"] for obj in launch["mission"]["objectives"]] == [2, 2, 2, 1, 3]
    assert [obj["maximumPoints"] for obj in panic["mission"]["objectives"]] == [3, 3, 3, 1]
    assert [obj["timing"] for obj in panic["mission"]["objectives"][:2]] == [
        "end-of-round", "end-of-round",
    ]
    assert len(launch["componentSources"]) == 6
    assert len(launch["mission"]["sourceIssues"]) == 3
    assert launch["eventContext"]["tacticalSupportOptions"] == 2
    assert panic["eventContext"]["tacticalSupportOptions"] == 0
    assert panic["playRequirements"]["hvts"] == 0
    assert panic["playRequirements"]["classifiedObjectives"] == 1
    rules = {rule["id"]: rule for rule in panic["mission"]["rules"]}
    assert {"biotechvore-plague", "biotechvore-antennas", "essential-personnel",
            "confused-deployment", "evo-hacker-bonus", "joint-command"} <= rules.keys()
    for facts, room_id, depths in (
        (launch, "launching-tower", [8, 12, 12]),
        (panic, "panic-room", [4, 8, 8]),
    ):
        for config, depth in zip(facts["configurations"], depths, strict=True):
            elements = {el["id"]: el for el in config["geometry"]["elements"]}
            room = elements[room_id]
            assert room["x2"] - room["x1"] == room["y2"] - room["y1"] == 8
            assert elements["deployment-a"]["y2"] == depth
            if facts is panic:
                antennas = [el for el in elements.values() if el.get("markerType") == "antenna"]
                assert len(antennas) == 4
                assert {el["y"] for el in antennas} == {
                    depth, config["geometry"]["table"]["height"] - depth,
                }
        assert len(facts["mission"]["endConditions"]) == 1


def test_its16_environmental_missions_preserve_distinct_rules(tmp_path: Path) -> None:
    output = tmp_path / "its16.db"
    build_its_database(ITS16, output, core_revision="5.1", shared_library=CROSS_SEASON)
    records = {}
    for slug in ("biotechvore", "frostbyte"):
        selected = select_its_scenario(
            output, season_id="its-16", revision="0.2", scenario_id=f"scenario:{slug}",
        )
        assert selected is not None
        records[slug] = selected["record"]["facts"]
    bio, frost = records["biotechvore"], records["frostbyte"]
    assert [obj["maximumPoints"] for obj in bio["mission"]["objectives"]] == [2, 2, 3, 3]
    assert [obj["maximumPoints"] for obj in frost["mission"]["objectives"]] == [2, 3, 3, 2]
    survival = bio["mission"]["objectives"][2]["awards"]
    bands = [
        (a["objectivePoints"], a["condition"]["minimum"], a["condition"]["maximum"])
        for a in survival if a["armyPoints"] == [350]
    ]
    assert bands == [(1, 85, 175), (2, 176, 274), (3, 276, None)]
    assert len(bio["mission"]["sourceIssues"]) == 1
    assert len(frost["mission"]["sourceIssues"]) == 3
    assert bio["eventContext"]["tacticalSupportOptions"] == 0
    assert frost["eventContext"]["tacticalSupportOptions"] == 1
    assert bio["playRequirements"]["classifiedObjectives"] == 3
    assert frost["playRequirements"]["classifiedObjectives"] == 2
    assert bio["playRequirements"]["hvts"] == frost["playRequirements"]["hvts"] == 1
    assert len(bio["componentSources"]) == 1
    assert len(frost["componentSources"]) == 2
    rules = {rule["id"]: rule for rule in frost["mission"]["rules"]}
    assert {"killer-cold", "heating-units", "automated-defense-system",
            "damage-and-destroy", "connect-console", "hazmat-ops",
            "hazmat-ops-special-order"} <= rules.keys()
    assert rules["connect-console"]["skillTypeIds"] == ["short-skill"]
    for config, depth in zip(bio["configurations"], [8, 16, 16], strict=True):
        elements = {el["id"]: el for el in config["geometry"]["elements"]}
        assert elements["plague-a"]["y2"] == depth
        assert elements["deployment-a"]["y2"] == depth / 2
    for config, depth in zip(frost["configurations"], [8, 16, 16], strict=True):
        elements = {el["id"]: el for el in config["geometry"]["elements"]}
        exclusion = elements["exclusion-zone"]
        assert exclusion["y2"] - exclusion["y1"] == depth
        assert sum(el.get("markerType") == "heating-unit" for el in elements.values()) == 4
        assert sum(el.get("markerType") == "console" for el in elements.values()) == 3
    for facts in records.values():
        assert len(facts["mission"]["endConditions"]) == 1


def test_its16_panoply_missions_preserve_distinct_rules(tmp_path: Path) -> None:
    output = tmp_path / "its16.db"
    build_its_database(ITS16, output, core_revision="5.1", shared_library=CROSS_SEASON)
    records = {}
    for slug in ("firefight", "the-armory"):
        selected = select_its_scenario(
            output, season_id="its-16", revision="0.2", scenario_id=f"scenario:{slug}",
        )
        assert selected is not None
        records[slug] = selected["record"]["facts"]
    fire, armory = records["firefight"], records["the-armory"]
    assert [obj["maximumPoints"] for obj in fire["mission"]["objectives"]] == [2, 2, 2, 1, 3]
    assert [obj["maximumPoints"] for obj in armory["mission"]["objectives"]] == [6, 1, 2, 1]
    assert armory["mission"]["objectives"][0]["maximumPointsPerRound"] == 2
    assert armory["mission"]["objectives"][0]["timing"] == "end-of-round"
    assert fire["eventContext"]["reinforcements"] == {"en": "suitable", "es": "suitable"}
    assert len(fire["mission"]["endConditions"]) == 1
    assert len(armory["mission"]["endConditions"]) == 2
    assert len(fire["mission"]["sourceIssues"]) == 1
    assert len(armory["mission"]["sourceIssues"]) == 3
    assert len(fire["componentSources"]) == len(armory["componentSources"]) == 2
    fire_rules = {rule["id"]: rule for rule in fire["mission"]["rules"]}
    armory_rules = {rule["id"]: rule for rule in armory["mission"]["rules"]}
    assert fire_rules["use-panoply"]["skillFacts"] == armory_rules["use-panoply"]["skillFacts"]
    assert fire_rules["panoply-chart"] == armory_rules["panoply-chart"]
    assert {"designated-landing-area", "quantum-anomaly-zones", "no-quarter"} <= fire_rules.keys()
    assert {"open-armory-gates", "intelcom", "evo-hacker-bonus"} <= armory_rules.keys()
    for facts, marker_count, depths in ((fire, 3, [12, 16, 16]), (armory, 2, [8, 12, 12])):
        for config, depth in zip(facts["configurations"], depths, strict=True):
            elements = {el["id"]: el for el in config["geometry"]["elements"]}
            assert elements["deployment-a"]["y2"] == depth
            panoplies = [el for el in elements.values() if el.get("markerType") == "panoply"]
            assert len(panoplies) == marker_count
            if facts is armory:
                room = elements["armory"]
                assert room["x2"] - room["x1"] == room["y2"] - room["y1"] == 8


def test_its16_recoverable_objective_missions_preserve_distinct_rules(tmp_path: Path) -> None:
    output = tmp_path / "its16.db"
    build_its_database(ITS16, output, core_revision="5.1", shared_library=CROSS_SEASON)
    records = {}
    for slug in ("supplies", "capture-and-protect"):
        selected = select_its_scenario(
            output, season_id="its-16", revision="0.2", scenario_id=f"scenario:{slug}",
        )
        assert selected is not None
        records[slug] = selected["record"]["facts"]
    supplies, capture = records["supplies"], records["capture-and-protect"]
    assert [obj["maximumPoints"] for obj in supplies["mission"]["objectives"]] == [6, 1, 1, 2]
    assert [obj["maximumPoints"] for obj in capture["mission"]["objectives"]] == [6, 2, 1, 1, 1]
    assert capture["mission"]["objectives"][0]["maximumPointsPerRound"] == 2
    assert capture["mission"]["objectives"][0]["timing"] == "end-of-round"
    assert supplies["eventContext"]["reinforcements"] == {"en": "suitable", "es": "suitable"}
    assert supplies["eventContext"]["tacticalSupportOptions"] == 1
    assert capture["eventContext"]["tacticalSupportOptions"] == 0
    assert supplies["playRequirements"]["hvts"] == 1
    assert capture["playRequirements"]["hvts"] == 0
    assert len(supplies["componentSources"]) == 3
    assert len(capture["componentSources"]) == 2
    assert len(supplies["mission"]["sourceIssues"]) == 3
    assert len(capture["mission"]["sourceIssues"]) == 2
    supply_rules = {rule["id"]: rule for rule in supplies["mission"]["rules"]}
    capture_rules = {rule["id"]: rule for rule in capture["mission"]["rules"]}
    assert {"extract-supply-boxes", "pickup-supply-boxes", "doctor-paramedic-bonus",
            "qaz-creatures", "intelcom-counterespionage"} <= supply_rules.keys()
    assert {"pickup-beacon", "captured-enemy-beacon", "hazmat-ops",
            "hvt-not-used", "intelcom-provisions"} <= capture_rules.keys()
    assert "hazmat-ops-special-order" not in capture_rules
    for facts in records.values():
        assert len(facts["mission"]["endConditions"]) == 2
    for config, offset in zip(supplies["configurations"], [6, 8, 12], strict=True):
        elements = {el["id"]: el for el in config["geometry"]["elements"]}
        assert elements["tech-coffin-left"]["x"] == offset
        assert elements["tech-coffin-right"]["x"] == config["geometry"]["table"]["width"] - offset
        assert sum(el.get("markerType") == "tech-coffin" for el in elements.values()) == 3
    for config in capture["configurations"]:
        elements = {el["id"]: el for el in config["geometry"]["elements"]}
        assert elements["beacon-a"]["y"] == elements["deployment-a"]["y2"]
        assert elements["beacon-b"]["y"] == elements["deployment-b"]["y1"]
        assert sum(el.get("markerType") == "beacon" for el in elements.values()) == 2


def test_its16_classified_missions_preserve_distinct_setup_and_scoring(tmp_path: Path) -> None:
    output = tmp_path / "its16.db"
    build_its_database(ITS16, output, core_revision="5.1", shared_library=CROSS_SEASON)
    records = {}
    for slug in ("highly-classified", "countermeasures"):
        selected = select_its_scenario(
            output, season_id="its-16", revision="0.2", scenario_id=f"scenario:{slug}",
        )
        assert selected is not None
        records[slug] = selected["record"]["facts"]
    highly, counter = records["highly-classified"], records["countermeasures"]
    assert highly["playRequirements"] == {
        "classifiedObjectives": 1, "tacticalObjectives": 0, "hvts": 1,
        "sharedClassifiedObjectives": 4,
    }
    assert counter["playRequirements"] == {
        "classifiedObjectives": 0, "tacticalObjectives": 0, "hvts": 3,
        "sharedClassifiedObjectivesPool": 3,
    }
    assert [obj["maximumPoints"] for obj in highly["mission"]["objectives"]] == [3, 4, 3]
    assert [obj["maximumPoints"] for obj in counter["mission"]["objectives"]] == [2, 8]
    for facts, awards in ((highly, [3, 2]), (counter, [2, 1])):
        assert [a["objectivePoints"] for a in facts["mission"]["objectives"][0]["awards"]] == awards
        assert facts["eventContext"]["reinforcements"] == {"en": "suitable", "es": "suitable"}
        assert facts["eventContext"]["tacticalSupportOptions"] == 0
        assert len(facts["mission"]["endConditions"]) == 2
        assert len(facts["componentSources"]) == 2
    highly_rules = {rule["id"] for rule in highly["mission"]["rules"]}
    counter_rules = {rule["id"] for rule in counter["mission"]["rules"]}
    assert {"main-classified-objectives", "secondary-classified-objective",
            "secure-hvt", "high-difficulty-mode", "hazmat-ops", "joint-command"} <= highly_rules
    assert {"classified-objectives", "multiple-hvts", "secure-hvt-not-used",
            "qaz-creatures", "evo-hacker-bonus"} <= counter_rules
    assert len(counter["mission"]["sourceIssues"]) == 2
    for config, depth in zip(counter["configurations"], [8, 16, 16], strict=True):
        elements = {el["id"]: el for el in config["geometry"]["elements"]}
        zone = elements["exclusion-zone"]
        assert zone["y2"] - zone["y1"] == depth
    for config in highly["configurations"]:
        assert not any(el["id"] == "exclusion-zone" for el in config["geometry"]["elements"])


def test_its16_target_identification_missions_preserve_distinct_rules(tmp_path: Path) -> None:
    output = tmp_path / "its16.db"
    build_its_database(ITS16, output, core_revision="5.1", shared_library=CROSS_SEASON)
    records = {}
    for slug in ("mindwipe", "unmasking"):
        selected = select_its_scenario(
            output, season_id="its-16", revision="0.2", scenario_id=f"scenario:{slug}",
        )
        assert selected is not None
        records[slug] = selected["record"]["facts"]
    mind, unmask = records["mindwipe"], records["unmasking"]
    assert [obj["maximumPoints"] for obj in mind["mission"]["objectives"]] == [3, 2, 2, 1, 1, 1]
    assert [obj["maximumPoints"] for obj in unmask["mission"]["objectives"]] == [3, 2, 1, 2, 2]
    assert mind["playRequirements"] == {
        "classifiedObjectives": 1, "tacticalObjectives": 0, "hvts": 1,
    }
    assert unmask["playRequirements"] == {
        "classifiedObjectives": 0, "tacticalObjectives": 0, "hvts": 3,
    }
    assert mind["eventContext"]["tacticalSupportOptions"] == 1
    assert unmask["eventContext"]["tacticalSupportOptions"] == 0
    for facts in records.values():
        assert facts["eventContext"]["reinforcements"] == {"en": "suitable", "es": "suitable"}
        assert len(facts["mission"]["endConditions"]) == 2
        assert len(facts["componentSources"]) == 2
    mind_rules = {rule["id"]: rule for rule in mind["mission"]["rules"]}
    unmask_rules = {rule["id"]: rule for rule in unmask["mission"]["rules"]}
    assert {"destroy-servers", "data-pack", "data-erasure",
            "uberhacker-special-order", "hacker-bonus"} <= mind_rules.keys()
    assert {"subterfuge", "designated-target", "classified-deck-not-used"} <= unmask_rules.keys()
    assert (mind_rules["activate-console"]["skillFacts"]
            != unmask_rules["activate-console"]["skillFacts"])
    assert mind_rules["data-erasure"]["sourceLabels"] == ["Attack"]
    assert len(mind["mission"]["sourceIssues"]) == 2
    for config, offsets in zip(
        mind["configurations"], [[4, 12, 20], [6, 16, 26], [12, 24, 36]], strict=True,
    ):
        elements = {el["id"]: el for el in config["geometry"]["elements"]}
        assert [elements[f"server-a-{letter}"]["x"] for letter in "abc"] == offsets[::-1]
        assert [elements[f"server-b-{letter}"]["x"] for letter in "abc"] == offsets
        assert sum(el.get("markerType") == "tech-coffin" for el in elements.values()) == 6
        assert sum(el.get("markerType") == "console" for el in elements.values()) == 2
    for config, offset in zip(unmask["configurations"], [8, 12, 12], strict=True):
        elements = {el["id"]: el for el in config["geometry"]["elements"]}
        assert elements["console-center"]["x"] - elements["console-left"]["x"] == offset
        assert elements["console-right"]["x"] - elements["console-center"]["x"] == offset


@pytest.mark.parametrize("defect", ["version", "source", "scope", "unused", "missing", "page"])
def test_standalone_component_binding_fails_closed(tmp_path: Path, defect: str) -> None:
    source = json.loads(ITS16.read_text(encoding="utf-8"))
    binding = source["sharedComponentBindings"][0]
    annihilation = next(r for r in source["records"] if r["id"] == "scenario:annihilation")
    pins = binding["scenarioCitations"]["scenario:annihilation"]
    if defect == "version":
        binding["version"] = "unknown"
    elif defect == "source":
        pins[0]["sourceId"] = "its-season-17-v0.2-en-pdf"
    elif defect == "scope":
        binding["scenarioCitations"] = {"scenario:other": pins}
    elif defect == "unused":
        library = json.loads(CROSS_SEASON.read_text(encoding="utf-8"))
        annihilation["facts"]["mission"]["objectives"][0] = (
            library["standaloneComponents"][0]["payload"]
        )
    elif defect == "missing":
        source["sharedComponentBindings"].pop(0)
    elif defect == "page":
        pins[0]["page"] = 9999
    path = _write(tmp_path / "invalid.json", source)
    with pytest.raises(ValueError):
        load_curated_document(path, shared_scenario_library=CROSS_SEASON)
