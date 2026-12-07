from __future__ import annotations

import hashlib
import json
import os
import sqlite3
import subprocess
import sys
import zipfile
from collections.abc import Callable, Mapping
from contextlib import closing
from io import BytesIO
from pathlib import Path
from typing import Any
from unittest.mock import patch

import pytest

from infinity_army_data.cli import main as army_data_main
from infinity_army_data.merge import load_sources
from infinity_db.curated import load_curated_document
from infinity_db.database import export_database, raw_database_path
from infinity_db.snapshot_revision import database_set_snapshot_revision
from infinity_db.variant_usage_source import normalized_source_connection
from tools.research import report_reference_baseline as baseline_cli
from tools.research.report_reference_baseline import (
    _NESTED_SOURCE_FIELDS,
    CURRENT_CITATION_COLLECTIONS,
    FROZEN_DECLARATION_COMMIT,
    FROZEN_DECLARATION_SOURCE,
    ReferenceBaselineError,
    _artifact_evidence,
    _is_current_rule_citation_source,
    _revision_oldid,
    _route_hint,
    _source_location,
    _source_page_identity,
    _verify_army_archive_sources,
    _verify_published_characteristics_orders,
    _verify_published_peripherals_includes,
    _verify_published_profile_extras,
    _verify_published_profile_references,
    _verify_published_unit_options,
    audit_conditional_declaration_evidence,
    audit_current_rule_citation_minimum,
    audit_numeric_army_replacement_variants,
    audit_visibility_zone_evidence,
    build_baseline,
    build_explanation_review_pilot,
    join_explanation_reviewed_evidence,
    main,
    parse_frozen_explanation_inventory,
    plan_explanation_review_batches,
    reconcile_declaration_owners,
    reconcile_explanation_inventory,
    render_markdown,
    verify_declaration_review,
    verify_served_revision,
)
from tools.research.source_paths import pinned_pdf_path

ROOT = Path(__file__).resolve().parents[1]
ARMY_DB = ROOT / "data/generated/army.db"
RULES_DB = ROOT / "data/generated/rules_n5.db"


@pytest.mark.parametrize(
    ("source", "collection_id", "expected"),
    [
        ({"id": "n5-core-v5.3-pdf", "version": "5.3",
          "localPath": "rules.pdf", "sha256": "a" * 64}, "n5-core-v5.3", True),
        ({"id": "n5-faq-v0.1-en-pdf", "version": "0.1",
          "url": "https://example.org/faq"}, "n5-faq-v0.1", True),
        ({"id": "n5-faq-v0.0-en-pdf", "version": "0.0",
          "url": "https://example.org/faq-old"}, "n5-faq-v0.1", False),
        ({"id": "wiki-traits-oldid-4110", "kind": "wiki",
          "version": "N5.3 / oldid 4110",
          "url": "https://example.org/wiki"}, "n5-core-v5.3", True),
        ({"id": "reinforcements-annex-wiki-n4", "kind": "wiki",
          "version": "N4 Annex / oldid 3614",
          "url": "https://example.org/n4"}, "n5-core-v5.3", False),
        ({"id": "wiki-en-20261116-075926", "kind": "wiki",
          "version": "20261116-075926",
          "url": "https://example.org/wiki"}, "n5-hacking-programs-v5.3", False),
        ({"id": "wiki-en-20261116-075926", "kind": "wiki",
          "version": "20261116-075926", "language": "en",
          "localPath": "data/wiki/WIKI-en 20261116-075926.zip",
          "sha256": "a" * 64}, "n5-hacking-programs-v5.3", True),
        ({"id": "wiki-es-20261116-092640", "kind": "wiki",
          "version": "20261116-092640", "language": "es",
          "localPath": "data/wiki/WIKI-es 20261116-092640.zip",
          "sha256": "b" * 64}, "n5-core-v5.3", True),
        ({"id": "wiki-en-20261116-075926", "kind": "wiki",
          "version": "20260926-200832", "language": "en",
          "localPath": "data/wiki/WIKI-en 20261116-075926.zip",
          "sha256": "a" * 64}, "n5-core-v5.3", False),
    ],
)
def test_current_citation_minimum_rejects_historical_or_unpinned_sources(
    source: dict[str, Any], collection_id: str, expected: bool,
) -> None:
    assert _is_current_rule_citation_source(
        source, collection_id=collection_id,
    ) is expected


def test_current_citation_minimum_covers_live_n5_reference_collections() -> None:
    report = audit_current_rule_citation_minimum()
    assert tuple(row["collection"] for row in report["collections"]) == (
        CURRENT_CITATION_COLLECTIONS
    )
    assert all(row["records"] > 0 for row in report["collections"])
    assert report["totalRecords"] == sum(
        row["records"] for row in report["collections"]
    )
    assert report["withCurrentCitation"] == report["currentSourceRequiredRecords"]
    assert report["communityRecords"] == report["withCommunityCitation"] == 4
    assert report["totalRecords"] == (
        report["currentSourceRequiredRecords"] + report["communityRecords"]
    )
    assert report["withoutCommunityCitation"] == 0
    assert report["communityGaps"] == []
    assert report["withoutCurrentCitation"] == 0
    assert report["gaps"] == []
    assert "weapon-property-origin-projection" in report["excludedScope"]


def test_current_citation_minimum_reports_historical_only_record() -> None:
    documents = []
    for collection_id in CURRENT_CITATION_COLLECTIONS:
        current_source = {
            "id": "n5-faq-v0.1-en-pdf" if collection_id == "n5-faq-v0.1"
            else "n5-core-v5.3-pdf",
            "version": "0.1" if collection_id == "n5-faq-v0.1" else "5.3",
            "url": "https://example.org/current",
        }
        documents.append({
            "collection": {"id": collection_id, "status": "current"},
            "sources": [
                current_source,
                {"id": "n5-faq-v0.0-en-pdf", "version": "0.0",
                 "url": "https://example.org/historical"},
            ],
            "records": [{
                "id": "rule:only-historical" if collection_id == "n5-faq-v0.1"
                else f"rule:current-{collection_id}",
                "kind": "rule",
                "citations": [{
                    "sourceId": "n5-faq-v0.0-en-pdf" if collection_id == "n5-faq-v0.1"
                    else current_source["id"],
                }],
            }],
        })
    with patch("infinity_db.curated.load_curated_document", side_effect=documents):
        report = audit_current_rule_citation_minimum()
    assert report["totalRecords"] == 3
    assert report["withCurrentCitation"] == 2
    assert report["withoutCurrentCitation"] == 1
    assert report["gaps"] == [{
        "collection": "n5-faq-v0.1",
        "recordId": "rule:only-historical",
        "citedSourceIds": ["n5-faq-v0.0-en-pdf"],
    }]


@pytest.mark.parametrize("kind,scope,authority,expected_current,expected_community", [
    ("term", "community-terminology", "secondary", 0, 0),
    ("rule", "community-terminology", "secondary", 1, 0),
    ("term", "army-building", "secondary", 1, 0),
    ("term", "community-terminology", "primary", 0, 1),
])
def test_citation_minimum_requires_classification_and_secondary_provenance(
    kind: str, scope: str, authority: str, expected_current: int, expected_community: int,
) -> None:
    documents = []
    for collection_id in CURRENT_CITATION_COLLECTIONS:
        current = {
            "id": "n5-faq-v0.1-en-pdf" if collection_id == "n5-faq-v0.1"
            else "n5-core-v5.3-pdf",
            "version": "0.1" if collection_id == "n5-faq-v0.1" else "5.3",
            "url": "https://example.org/current",
        }
        documents.append({
            "collection": {"id": collection_id, "status": "current"},
            "sources": [current, {
                "id": "community-acronym-glossary-2017",
                "kind": "web",
                "authority": authority,
                "version": "Post 1",
                "url": "https://example.org/community",
            }],
            "records": [{
                "id": "term:example",
                "kind": kind,
                "facts": {"scope": scope},
                "citations": [{"sourceId": "community-acronym-glossary-2017"}],
            }] if collection_id == "n5-core-v5.3" else [],
        })
    with patch("infinity_db.curated.load_curated_document", side_effect=documents):
        report = audit_current_rule_citation_minimum()
    assert report["withoutCurrentCitation"] == expected_current
    assert report["withoutCommunityCitation"] == expected_community
    assert len(report["gaps"]) == expected_current
    assert len(report["communityGaps"]) == expected_community


def test_frozen_explanation_inventory_reconciles_current_source_identities() -> None:
    result = reconcile_explanation_inventory()
    assert result["status"] == "identity-bridge-only-pending-clause-and-browser-acceptance"
    assert (result["frozenCount"], result["currentCount"]) == (367, 483)
    assert (result["retainedCount"], result["addedCount"], result["removedCount"]) == (
        350, 133, 17,
    )
    assert result["frozenTiers"] == {"D": 304, "S": 63}
    assert len(result["retainedScreeningOnlyIds"]) == 46
    assert result["addedKinds"] == {
        "declaration-category": 20, "equipment": 3, "rule": 33,
        "skill": 2, "term": 22, "weapon": 53,
    }
    assert len(result["currentRecords"]) == 483
    assert {
        f"term:{slug}" for slug in (
            "generic-army", "sectorial-army", "army-list", "army-points", "faction",
            "unit", "open-information", "vanilla", "cheerleader", "rambo", "wysiwyg",
            "duo", "haris", "core", "fireteam-leader", "fireteam-level", "fireteams-chart",
        )
    } <= set(result["addedIds"])
    assert all(row["id"].startswith("declaration-category:")
               and row["replacementVerified"] is False
               for row in result["retiredIdentityRows"])
    assert all(row["fullRecordAcceptance"] == "not-assessed-in-this-audit"
               for row in result["currentRecords"])
    assert result["fullRecordApprovalsIssuedByThisAudit"] == 0
    assert {identity for group in result["sourceSections"]
            for identity in group["currentRecordIds"]} == {
        row["id"] for row in result["currentRecords"]
    }
    assert result["sourceSectionCount"] > 100
    selected = {
        row["id"]: row["selectedBrowserTest"]
        for row in result["currentRecords"] if row["selectedBrowserTest"]
    }
    assert set(selected) == {
        "rule:initiative-roll", "rule:combat-group", "rule:army-retreat",
        "rule:standard-game", "rule:game-modes", "equipment:firewall",
        "rule:modifiers-explained",
        "skill:activate-disco-ball", "skill:request-specball",
        "skill:combat-instinct", "skill:sixth-sense",
        "skill:neurocinetics", "skill:total-reaction",
        "weapon:multi-rifle", "weapon:multi-heavy-machine-gun",
        "weapon:multi-marksman-rifle", "weapon:multi-pistol",
        "weapon:boarding-pistol", "weapon:missile-launcher",
        "weapon:k1-combi-rifle", "weapon:k1-sniper-rifle",
        "rule:order-expenditure-sequence", "skill:look-out",
        "skill:discover", "skill:place-deployable", "skill:reload", "skill:alert",
        "skill:guard", "rule:hacking-area", "rule:peripheral-type:cyberplug",
        "skill:stealth",
        "term:visibility-zone", "term:low-visibility-zone",
        "term:poor-visibility-zone", "term:zero-visibility-zone",
        "term:white-noise-zone",
    }
    for row in result["currentRecords"]:
        assert row["sourceDisposition"] == "pending-full-material-clause-reconciliation"
        assert row["browserDisposition"] in {
            "pending-full-normal-mode-acceptance",
            "selected-route-smoke-evidence-not-full-acceptance",
            "source-variant-pending-owner-context-presentation-review",
        }


def test_explanation_review_planner_is_complete_deterministic_and_pending() -> None:
    report = reconcile_explanation_inventory()
    plan = plan_explanation_review_batches(report, batch_limit=35)
    summary = plan["summary"]
    assert plan["status"] == "triage-only-no-source-or-browser-approvals"
    assert summary["currentRecords"] == report["currentCount"]
    assert summary["sourceLocators"] == report["sourceSectionCount"]
    assert summary["approvedRecords"] == summary["approvedSourceLocators"] == 0
    assert summary["recordLocatorLinks"] >= summary["sourceLocators"]
    assert summary["sharedSourceLocators"] == sum(
        section["recordCount"] > 1 for section in report["sourceSections"]
    )
    assert summary["historicalScreeningRecords"] == len(report["retainedScreeningOnlyIds"])
    assert summary["addedAfterFrozenInventory"] == report["addedCount"]
    assert sum(batch["recordCount"] for batch in plan["batches"]) == report["currentCount"]
    assert all(batch["recordCount"] <= 35 for batch in plan["batches"])
    assert len({batch["id"] for batch in plan["batches"]}) == len(plan["batches"])
    assert {
        record["id"]
        for batch in plan["batches"]
        for record in batch["records"]
    } == {record["id"] for record in report["currentRecords"]}
    assert all(
        record["status"] == "pending-full-material-review"
        for batch in plan["batches"] for record in batch["records"]
    )
    assert json.dumps(plan, sort_keys=True) == json.dumps(
        plan_explanation_review_batches(report, batch_limit=35), sort_keys=True,
    )
    with pytest.raises(ReferenceBaselineError, match="batch limit"):
        plan_explanation_review_batches(report, batch_limit=0)
    malformed = {
        **report,
        "sourceSections": [
            {**report["sourceSections"][0], "currentRecordIds": []},
            *report["sourceSections"][1:],
        ],
    }
    with pytest.raises(ReferenceBaselineError, match="Source locator owners disagree"):
        plan_explanation_review_batches(malformed)


def test_source_page_identity_requires_addressable_locator() -> None:
    assert _source_page_identity("n5-rules-v5.3-en", 8) == (
        "n5-rules-v5.3-en", "page:8",
    )
    assert _source_page_identity("wiki-hacking-oldid-12345", None) == (
        "wiki-hacking-oldid-12345", "revision",
    )
    assert _source_page_identity(
        "wiki-en-20261116-075926", None, "Camouflaged_State.html",
    ) == ("wiki-en-20261116-075926", "member:Camouflaged_State.html")
    assert _source_page_identity("wiki-en-20261116-075926", None) is None
    assert _source_page_identity("n5-rules-v5.3-en", True) is None


def test_v1s082_fixed_pilot_selection_is_valid_fail_closed_and_unapproved(
    tmp_path: Path,
) -> None:
    report = reconcile_explanation_inventory()
    pilot = build_explanation_review_pilot(report)
    summary = pilot["summary"]
    assert pilot["status"] == "planned-not-reviewed-no-source-or-browser-approvals"
    assert summary["selectedRecords"] == 35
    assert summary["semanticCohorts"] >= 6
    assert summary["sourceFirstProbes"] >= 1
    assert summary["sourceApprovals"] == summary["browserApprovals"] == 0
    assert pilot["formatVersion"] == 2
    assert summary["uniqueSelectedSourceLocators"] <= summary["selectedSourceCitationOccurrences"]
    assert summary["sourcePageIdentityComplete"] is True
    assert summary["knownUniqueSourcePageIdentities"] == 105
    assert summary["unresolvedSourcePageIdentityLocators"] == 0
    assert summary["unresolvedSourcePageIdentitySources"] == []
    assert summary["uniqueSelectedSourcePages"] == 105
    assert summary["sourcePageOpensPotentiallyReusable"] == 27
    camouflaged = next(record for record in pilot["records"] if record["id"] == "state:camouflaged")
    assert any(
        citation.get("member") == "Camouflaged_State.html"
        for citation in camouflaged["citations"]
    )
    assert all(
        row["sourceDisposition"] == "pending-semantic-acceptance"
        and row["normalBrowserDisposition"] == "pending-browser-acceptance"
        and len(row["curatedRecordSha256"]) == 64
        and all(value is None for value in row["measurements"].values())
        for row in pilot["records"]
    )
    assert all(
        row["status"] == "pending-independent-source-scan"
        for row in pilot["sourceFirstProbes"]
    )
    assert pilot == build_explanation_review_pilot(report)
    source = ROOT / "config/validation/v1s082-review-pilot-v1.json"
    manifest = json.loads(source.read_text(encoding="utf-8"))
    manifest["records"][1]["recordId"] = manifest["records"][0]["recordId"]
    changed = tmp_path / "duplicate-pilot.json"
    changed.write_text(json.dumps(manifest), encoding="utf-8")
    with pytest.raises(ReferenceBaselineError, match="Missing/duplicate pilot record"):
        build_explanation_review_pilot(report, manifest_path=changed)


def test_v1s082_pilot_suppresses_page_metrics_when_wiki_member_is_missing() -> None:
    report = reconcile_explanation_inventory()
    original_loader = load_curated_document
    member_removed = False

    def load_without_camouflage_member(source: Path) -> dict[str, Any]:
        nonlocal member_removed
        document = original_loader(source)
        for record in document["records"]:
            if record["id"] != "state:camouflaged":
                continue
            for citation in record["citations"]:
                if (citation.get("sourceId") == "wiki-en-20261116-075926"
                        and citation.get("member") == "Camouflaged_State.html"):
                    citation.pop("member")
                    member_removed = True
        return document

    with patch(
        "infinity_db.curated.load_curated_document",
        side_effect=load_without_camouflage_member,
    ):
        summary = build_explanation_review_pilot(report)["summary"]
    assert member_removed
    assert summary["sourcePageIdentityComplete"] is False
    assert summary["unresolvedSourcePageIdentityLocators"] == 1
    assert summary["unresolvedSourcePageIdentitySources"] == [
        "wiki-en-20261116-075926",
    ]
    assert summary["uniqueSelectedSourcePages"] is None
    assert summary["sourcePageOpensPotentiallyReusable"] is None


def _reviewed_explanation_join_inputs() -> dict[str, Any]:
    report = reconcile_explanation_inventory()
    report["conditionalDeclarations"] = audit_conditional_declaration_evidence()
    report["visibilityZones"] = audit_visibility_zone_evidence()
    migration = reconcile_declaration_owners(report)
    migration["review"] = verify_declaration_review(migration)
    report["declarationMigrations"] = migration
    return report


def test_frozen_declaration_evidence_works_without_git_and_rejects_drift(tmp_path: Path) -> None:
    report = reconcile_explanation_inventory()
    with patch(
        "tools.research.report_reference_baseline.subprocess.run",
        side_effect=AssertionError("The clean export must not require Git history"),
    ):
        crosswalk = reconcile_declaration_owners(report, repository=tmp_path)
        assert verify_declaration_review(crosswalk)["retiredReviewed"] == 17
        changed = tmp_path / "changed.json"
        changed.write_bytes(FROZEN_DECLARATION_SOURCE.read_bytes() + b" ")
        with pytest.raises(ReferenceBaselineError, match="source hash changed"):
            reconcile_declaration_owners(report, historical_snapshot=changed)


def test_frozen_declaration_extract_matches_original_git_records_when_available() -> None:
    source = subprocess.run(
        ["git", "show", f"{FROZEN_DECLARATION_COMMIT}:data/curated/rules/n5-core-v5.3.json"],
        cwd=ROOT, capture_output=True, check=False,
    )
    if source.returncode != 0:
        pytest.skip("Optional extraction replay requires historical Git evidence")
    snapshot = json.loads(FROZEN_DECLARATION_SOURCE.read_bytes())
    assert hashlib.sha256(source.stdout).hexdigest() == snapshot["historicalFileSha256"]
    original = {r["id"]: r for r in json.loads(source.stdout)["records"]}
    assert len(snapshot["records"]) == 17
    assert all(r == original[r["id"]] for r in snapshot["records"])


def test_frozen_367_records_join_reviewed_evidence_without_rewriting_tiers() -> None:
    report = _reviewed_explanation_join_inputs()
    evidence = join_explanation_reviewed_evidence(report)
    assert evidence["status"] == "reviewed-evidence-joined-no-full-record-acceptance"
    summary = evidence["summary"]
    assert summary == {
        "frozen": 367, "historicalD": 304, "historicalS": 63,
        "retained": 350, "retiredDeclarations": 17,
        "added": 133, "current": 483, "retainedHistoricalS": 46,
        "historicalIdentitiesWithLaterEvidence": 26,
        "reviewedDeclarationTransitions": 17,
        "reviewedNewDeclarationHeadings": 20,
        "selectedConditionalCases": 10,
        "selectedVisibilityTerms": 5,
        "selectedBrowserTestAnchors": 36,
        "currentIdentitiesWithLaterEvidence": 56,
        "wholeRecordApprovals": 0,
        # P3 moves ITS Battleground source ownership to its_18.db; the
        # N5 Rules source-section inventory loses those two non-core entries.
        # Neither that migration nor V1S-083 grants whole-record approval.
        # Eleven glossary additions contribute seven new source locators.
        # Six Fireteam definitions reuse existing locators.
        # Shared Specialist Troops adds the N5.3 Cyberplug restriction locator.
        "pendingSourceSections": 838,
    }
    historical = {row["id"]: row for row in evidence["historicalRecords"]}
    current = {row["id"]: row for row in evidence["currentRecords"]}
    assert len(historical) == 367 and len(current) == 483
    assert current["rule:special-terrain"]["sourceLocatorCount"] == 2
    assert ("n5-core-v5.3-pdf", "107", "Peripheral (Cyberplug)") in {
        (row["sourceId"], row["page"], row["heading"])
        for row in report["sourceSections"]
        if "rule:specialist-troops:standard" in row["currentRecordIds"]
    }
    hackable_locators = {
        (row["sourceId"], row["page"], row["heading"])
        for row in report["sourceSections"]
        if "rule:profile-help:hackable" in row["currentRecordIds"]
    }
    assert hackable_locators == {
        ("n5-core-v5.3-pdf", "8", "Trooper Characteristics"),
        ("n5-core-v5.3-es-pdf", "9", "Características de las Tropas"),
    }
    for identity, heading in (
        ("weapon:pt", "Pheroware Tactics (PT)"),
        ("weapon:pt-endgame", "Weapon Chart: PT: Endgame"),
    ):
        assert {
            (row["sourceId"], row["page"], row["heading"])
            for row in report["sourceSections"]
            if identity in row["currentRecordIds"]
        } == {("n5-core-v5.3-pdf", "182", heading)}
    trait_pdf_locators = {
        (row["sourceId"], row["page"], row["heading"])
        for row in report["sourceSections"]
        if set(row["currentRecordIds"]) & {
            "trait:deployable", "trait:disposable-x",
            "trait:non-reloadable", "trait:target-attribute",
        } and row["sourceId"] in {"n5-core-v5.3-pdf", "n5-core-v5.3-es-pdf"}
    }
    assert trait_pdf_locators == {
        ("n5-core-v5.3-pdf", "175", "Deployable"),
        ("n5-core-v5.3-pdf", "175", "Disposable (X)"),
        ("n5-core-v5.3-pdf", "175", "Non-Reloadable"),
        ("n5-core-v5.3-pdf", "175", "Target (Attribute)"),
        ("n5-core-v5.3-es-pdf", "182", "Posicionable"),
        ("n5-core-v5.3-es-pdf", "182", "Desechable (X)"),
        ("n5-core-v5.3-es-pdf", "182", "No Recargable"),
        ("n5-core-v5.3-es-pdf", "182", "Objetivo (Atributo)"),
    }
    assert {row["historicalTier"] for row in historical.values()} == {"D", "S"}
    assert all(row["fullRecordAcceptance"] == (
        "not-approved-by-identity-or-evidence-join"
    ) for row in historical.values())
    assert all(row["fullRecordAcceptance"] == "not-assessed-in-this-audit"
               for row in current.values())
    assert historical["declaration-category:aro:p103"]["currentRecordIds"] == [
        "declaration-category:short-skill:p103"
    ]
    assert historical["declaration-category:aro:p103"]["migrationDisposition"] == (
        "corrected-classification"
    )
    assert historical["declaration-category:aro:p103"]["historicalTier"] == "S"
    assert historical["skill:stealth"]["currentRecordIds"] == ["skill:stealth"]
    assert historical["skill:stealth"]["laterEvidence"] == [{
        "currentRecordId": "skill:stealth",
        "evidenceKinds": [
            "selected-browser-test-anchor", "selected-conditional-clause",
        ],
    }]
    assert historical["declaration-category:aro:p103"]["laterEvidence"] == [{
        "currentRecordId": "declaration-category:short-skill:p103",
        "evidenceKinds": ["reviewed-declaration-heading"],
    }]
    assert any(row["kind"] == "selected-conditional-clause"
               for row in current["skill:stealth"]["laterEvidence"])
    assert any(row["kind"] == "reviewed-declaration-heading"
               for row in current["declaration-category:short-skill:p103"]["laterEvidence"])
    assert any(row["kind"] == "selected-visibility-term"
               for row in current["term:visibility-zone"]["laterEvidence"])
    assert any(row["kind"] == "selected-browser-test-anchor"
               for row in current["rule:army-retreat"]["laterEvidence"])
    assert current["equipment:ecm-hacker"]["laterEvidence"] == []
    assert current["skill:stealth"]["sourceDisposition"] == (
        "pending-full-material-clause-reconciliation"
    )
    assert current["skill:stealth"]["sourceLocatorCount"] > 0
    assert current["skill:stealth"]["curatedReviewedOn"] is not None
    assert report["fullRecordApprovalsIssuedByThisAudit"] == 0


def test_frozen_reviewed_join_rejects_missing_or_changed_evidence(tmp_path: Path) -> None:
    report = _reviewed_explanation_join_inputs()
    with pytest.raises(ReferenceBaselineError, match="requires declaration"):
        join_explanation_reviewed_evidence(reconcile_explanation_inventory())
    altered = json.loads(json.dumps(report))
    altered["currentRecords"].pop()
    with pytest.raises(ReferenceBaselineError, match="identity count drift"):
        join_explanation_reviewed_evidence(altered)
    altered = json.loads(json.dumps(report))
    altered["visibilityZones"]["records"][0]["id"] = "term:nonexistent"
    with pytest.raises(ReferenceBaselineError, match="evidence target or count drift"):
        join_explanation_reviewed_evidence(altered)
    manifest = json.loads((ROOT / "config/validation/declaration-inventory-migration-v1.json")
                          .read_text(encoding="utf-8"))
    manifest["retiredTransitions"][0]["currentIds"] = ["declaration-category:aro:p40"]
    changed = tmp_path / "bad-declaration-owners.json"
    changed.write_text(json.dumps(manifest), encoding="utf-8")
    with pytest.raises(ReferenceBaselineError):
        join_explanation_reviewed_evidence(report, declaration_manifest=changed)


def test_reviewed_explanation_join_cli_is_deterministic_and_non_approving(
    tmp_path: Path,
) -> None:
    output = tmp_path / "joined.json"
    markdown = tmp_path / "joined.md"
    args = [
        "--reconcile-explanation-inventory", "--reconcile-declarations",
        "--audit-conditional-declarations", "--audit-visibility-zones",
        "--join-reviewed-evidence",
        "--json-output", str(output), "--markdown-output", str(markdown),
    ]
    assert main(args) == 0
    first = output.read_bytes()
    first_markdown = markdown.read_bytes()
    fresh = [
        *args[:-4],
        "--json-output", str(tmp_path / "joined-second.json"),
        "--markdown-output", str(tmp_path / "joined-second.md"),
    ]
    assert main(fresh) == 0
    assert (tmp_path / "joined-second.json").read_bytes() == first
    assert (tmp_path / "joined-second.md").read_bytes() == first_markdown
    assert output.read_bytes() == first
    saved = json.loads(first)
    joined = saved["reviewedEvidenceJoin"]
    assert len(joined["historicalRecords"]) == 367
    assert len(joined["currentRecords"]) == 483
    assert joined["summary"]["wholeRecordApprovals"] == 0
    assert saved["fullRecordApprovalsIssuedByThisAudit"] == 0
    text = markdown.read_text(encoding="utf-8")
    assert "Frozen-to-current reviewed evidence join" in text
    assert "test anchor is not test execution" in text


def test_selected_weapon_browser_evidence_fails_closed_on_missing_test() -> None:
    """Selected browser markers must resolve to an actual maintained test."""
    with patch.dict(
        "tools.research.report_reference_baseline.SELECTED_EXPLANATION_BROWSER_TESTS",
        {"weapon:multi-rifle": "test_nonexistent_multi_weapon_browser_case"},
        clear=True,
    ):
        with pytest.raises(
            ReferenceBaselineError,
            match="Selected browser evidence no longer exists: weapon:multi-rifle",
        ):
            reconcile_explanation_inventory()


def test_post_inventory_equipment_distinguishes_source_variants_from_public_firewall() -> None:
    """ECM curated variants require owner context, not whole-record approval."""
    report = reconcile_explanation_inventory()
    current = {row["id"]: row for row in report["currentRecords"]}
    added_equipment = {
        item for item in report["addedIds"] if item.startswith("equipment:")
    }
    assert added_equipment == {
        "equipment:ecm-guided", "equipment:ecm-hacker", "equipment:firewall",
    }
    for identifier in ("equipment:ecm-guided", "equipment:ecm-hacker"):
        item = current[identifier]
        assert item["sourceSpecificVariant"] is True
        assert item["browserDisposition"] == (
            "source-variant-pending-owner-context-presentation-review"
        )
        assert item["selectedBrowserTest"] is None
        assert any(citation["sourceId"] == "n5-core-v5.3-pdf"
                   and citation["page"] == 122
                   for citation in item["citations"])
    firewall = current["equipment:firewall"]
    assert firewall["sourceSpecificVariant"] is False
    assert firewall["selectedBrowserTest"] == "test_added_equipment_firewall_normal_browser"
    assert firewall["browserDisposition"] == (
        "selected-route-smoke-evidence-not-full-acceptance"
    )
    assert any(citation["sourceId"] == "n5-core-v5.3-pdf"
               and citation["page"] == 55
               for citation in firewall["citations"])
    assert all(current[item]["fullRecordAcceptance"] == "not-assessed-in-this-audit"
               for item in added_equipment)


def test_post_inventory_ecm_and_firewall_clauses_match_pinned_n5_3_pdf(
    pinned_n53_core_pdf: Path,
) -> None:
    """Selected source clauses only, not full Equipment review or gameplay resolution."""
    pdf = pinned_n53_core_pdf
    pymupdf = pytest.importorskip("pymupdf")
    pins = json.loads((
        ROOT / "config/validation/restrictions-source-chart.json"
    ).read_text(encoding="utf-8"))
    assert hashlib.sha256(pdf.read_bytes()).hexdigest() == pins["sourcePdfSha256"]
    expected = {
        75: ("ECM (Hacking -3)", "Hacking Program against the user"),
        122: (
            "Electronic Countermeasures",
            "owner must be the target of the Attack type",
            "Both the affected Attack type and the MOD",
        ),
        55: (
            "Any enemy that declares a Comms Attack",
            "MOD of +3 to their Saving Rolls",
            "only benefit from one Firewall at a time",
        ),
    }
    with pymupdf.open(pdf) as document:
        for page, phrases in expected.items():
            source = " ".join(document[page - 1].get_text("text").split()).casefold()
            for phrase in phrases:
                assert " ".join(phrase.split()).casefold() in source, (page, phrase)


def test_declaration_migration_review_matches_historical_owners_and_current_pdf(
    reference_pdf_layout: str,
) -> None:
    report = reconcile_explanation_inventory()
    try:
        crosswalk = reconcile_declaration_owners(report)
    except ReferenceBaselineError as exc:
        if "Historical curated snapshot unavailable" in str(exc):
            pytest.skip("Full Git history required for optional migration audit")
        raise
    assert crosswalk["retiredCount"] == 17
    assert crosswalk["addedCount"] == 20
    pins = json.loads((
        ROOT / "config/validation/restrictions-source-chart.json"
    ).read_text(encoding="utf-8"))
    source = pinned_pdf_path(
        ROOT, "data/pdf/rules/n5-rules-v5.3-en.pdf",
        pins["sourcePdfSha256"], layout=reference_pdf_layout, missing_ok=True,
    )
    if source is not None:
        pytest.importorskip("pymupdf")
    verified = verify_declaration_review(crosswalk, pdf_path=source)
    assert verified["retiredReviewed"] == 17
    assert verified["newHeadingsReviewed"] == 20
    assert verified["kindCorrections"] == 3
    assert verified["multiOwnerSplits"] == 1
    assert verified["retiredCategoryAliasesCreated"] == 0
    assert verified["fullRecordApprovalsIssued"] == 0
    if source is not None:
        assert verified["status"] == "pinned-n5.3-pdf-headings-verified"


def test_declaration_migration_review_rejects_unreviewed_identity_or_owner_changes(
    tmp_path: Path,
) -> None:
    report = reconcile_explanation_inventory()
    try:
        crosswalk = reconcile_declaration_owners(report)
    except ReferenceBaselineError as exc:
        if "Historical curated snapshot unavailable" in str(exc):
            pytest.skip("Full Git history required for optional migration audit")
        raise
    manifest = json.loads((
        ROOT / "config/validation/declaration-inventory-migration-v1.json"
    ).read_text(encoding="utf-8"))
    edits = [
        ("removed-review", lambda x: x["retiredTransitions"].pop()),
        ("wrong-owner", lambda x: x["retiredTransitions"][0].update(
            historicalOwners=["skill:not-the-original-owner"]
        )),
        ("wrong-target", lambda x: x["retiredTransitions"][0].update(
            currentIds=["declaration-category:automatic:p86"]
        )),
        ("wrong-type", lambda x: x["retiredTransitions"][0].update(
            disposition="corrected-source-page"
        )),
        ("missing-added", lambda x: x["addedHeadings"].pop()),
        ("wrong-classification", lambda x: x["addedHeadings"][0].update(
            printedClassification="AUTOMATIC SKILL"
        )),
    ]
    for filename, alter in edits:
        changed = json.loads(json.dumps(manifest))
        alter(changed)
        path = tmp_path / f"{filename}.json"
        path.write_text(json.dumps(changed), encoding="utf-8")
        with pytest.raises(ReferenceBaselineError):
            verify_declaration_review(crosswalk, manifest_path=path)


def test_explanation_migration_cli_includes_verified_declaration_owners(
    tmp_path: Path,
) -> None:
    report = reconcile_explanation_inventory()
    try:
        reconcile_declaration_owners(report)
    except ReferenceBaselineError as exc:
        if "Historical curated snapshot unavailable" in str(exc):
            pytest.skip("Full Git history required for optional migration audit")
        raise
    json_output = tmp_path / "declarations.json"
    markdown_output = tmp_path / "declarations.md"
    assert main([
        "--reconcile-explanation-inventory", "--reconcile-declarations",
        "--json-output", str(json_output),
        "--markdown-output", str(markdown_output),
    ]) == 0
    migrated = json.loads(json_output.read_text(encoding="utf-8"))[
        "declarationMigrations"
    ]
    assert migrated["review"]["retiredReviewed"] == 17
    assert migrated["review"]["newHeadingsReviewed"] == 20
    markdown = markdown_output.read_text(encoding="utf-8")
    assert "17 historical retirements" in markdown
    assert "skill `morpho-scan`" in markdown
    assert "No historical aliases or" in markdown


def test_five_visibility_zone_terms_are_reviewed_post_inventory_additions() -> None:
    evidence = audit_visibility_zone_evidence()
    assert evidence["reviewedTermCount"] == 5
    assert evidence["verifiedPdfLanguages"] == []
    assert evidence["historicalInventoryExtended"] is False
    assert evidence["fullRecordApprovalsIssued"] == 0
    expected = {
        "term:visibility-zone", "term:low-visibility-zone",
        "term:poor-visibility-zone", "term:zero-visibility-zone",
        "term:white-noise-zone",
    }
    assert {row["id"] for row in evidence["records"]} == expected
    assert {row["href"] for row in evidence["records"]} == {
        f"/glossary#{identity.replace(':', '-')}" for identity in expected
    }
    report = reconcile_explanation_inventory()
    assert expected <= set(report["addedIds"])
    assert all(row["fullRecordAcceptance"] == "pending-whole-corpus-acceptance"
               for row in evidence["records"])


def test_visibility_pdf_layouts_keep_evidence_and_source_identity(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    pymupdf = pytest.importorskip("pymupdf")
    manifest = json.loads((
        ROOT / "config/validation/visibility-zone-terms-v1.json"
    ).read_text(encoding="utf-8"))
    selections: list[tuple[str, str]] = []

    def selected(root: Path, label: str, digest: str, *, layout: str) -> Path:
        assert root == ROOT
        assert manifest["sourcePins"][label] == digest
        selections.append((label, layout))
        prefix = "data/pdf" if layout == "legacy" else "local/data/pdf"
        return root / prefix / label.removeprefix("data/pdf/")

    class PdfPage:
        def __init__(self, path: Path):
            language = "english" if path.name.endswith("-en.pdf") else "spanish"
            self.text = " ".join(
                entry[f"{language}Clause"] for entry in manifest["entries"]
            )

        def __enter__(self):
            return self

        def __exit__(self, *_args: object) -> None:
            return None

        def __getitem__(self, index: int):
            assert index in (143, 147)
            return self

        def get_text(self) -> str:
            return self.text

    monkeypatch.setattr(baseline_cli, "pinned_pdf_path", selected)
    monkeypatch.setattr(pymupdf, "open", PdfPage)
    legacy = audit_visibility_zone_evidence(verify_pdfs=True)
    local = audit_visibility_zone_evidence(verify_pdfs=True, source_layout="local")
    assert legacy == local
    assert local["verifiedPdfLanguages"] == ["english", "spanish"]
    assert selections == [
        (label, layout) for layout in ("legacy", "local")
        for label in manifest["sourcePins"]
    ]


def test_visibility_pdf_binding_rejects_mismatch_before_open(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    pymupdf = pytest.importorskip("pymupdf")

    def reject(*_args: object, **_kwargs: object) -> Path:
        raise baseline_cli.SourcePathError("Source hash mismatch")

    monkeypatch.setattr(baseline_cli, "pinned_pdf_path", reject)
    with patch.object(pymupdf, "open", side_effect=AssertionError("PDF opened before hash check")):
        with pytest.raises(ReferenceBaselineError, match="Source hash mismatch"):
            audit_visibility_zone_evidence(verify_pdfs=True, source_layout="local")


def test_visibility_pdf_layout_cli_flag_is_forwarded(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    selected: list[tuple[bool, str]] = []

    def audit(*, verify_pdfs: bool = False, source_layout: str = "legacy") -> dict:
        selected.append((verify_pdfs, source_layout))
        return audit_visibility_zone_evidence()

    monkeypatch.setattr(baseline_cli, "audit_visibility_zone_evidence", audit)
    assert main([
        "--reconcile-explanation-inventory", "--audit-visibility-zones",
        "--verify-visibility-pdfs", "--source-layout", "local",
        "--json-output", str(tmp_path / "visibility.json"),
    ]) == 0
    assert selected == [(True, "local")]


def test_five_visibility_zone_terms_match_bilingual_pinned_pdfs(
    pinned_pdf_sources: Callable[[Mapping[str, str]], dict[str, Path]],
    reference_pdf_layout: str,
) -> None:
    manifest = json.loads((
        ROOT / "config/validation/visibility-zone-terms-v1.json"
    ).read_text(encoding="utf-8"))
    pinned_pdf_sources(manifest["sourcePins"])
    pytest.importorskip("pymupdf")
    evidence = audit_visibility_zone_evidence(
        verify_pdfs=True, source_layout=reference_pdf_layout,
    )
    assert evidence["verifiedPdfLanguages"] == ["english", "spanish"]
    assert evidence["reviewedTermCount"] == 5


def test_five_visibility_zone_evidence_rejects_identity_clause_scope_and_pin_drift(
    tmp_path: Path,
) -> None:
    original = json.loads((
        ROOT / "config/validation/visibility-zone-terms-v1.json"
    ).read_text(encoding="utf-8"))
    changes = (
        ("missing-term", lambda c: c["entries"].pop()),
        ("duplicate-id", lambda c: c["entries"][1].update(
            id=c["entries"][0]["id"]
        )),
        ("changed-summary", lambda c: c["entries"][0].update(
            summaryClause="an invented Visibility Zone explanation"
        )),
        ("changed-source-page", lambda c: c["entries"][0].update(
            sourcePage=111
        )),
        ("changed-route", lambda c: c["entries"][0].update(
            href="/glossary#term-nonexistent"
        )),
        ("unapproved-scope", lambda c: c.update(
            scope="all-records-complete"
        )),
        ("missing-test", lambda c: c["entries"][0].update(
            existingTests=[]
        )),
    )
    for label, mutate in changes:
        changed = json.loads(json.dumps(original))
        mutate(changed)
        path = tmp_path / f"{label}.json"
        path.write_text(json.dumps(changed), encoding="utf-8")
        with pytest.raises(ReferenceBaselineError):
            audit_visibility_zone_evidence(manifest_path=path)
    changed = json.loads(json.dumps(original))
    changed["sourcePins"]["data/pdf/rules/n5-rules-v5.3-es.pdf"] = "0" * 64
    path = tmp_path / "bad-pin.json"
    path.write_text(json.dumps(changed), encoding="utf-8")
    with pytest.raises(ReferenceBaselineError, match="pin definitions"):
        audit_visibility_zone_evidence(manifest_path=path, verify_pdfs=True)


def test_five_visibility_zone_cli_keeps_whole_corpus_gate_open(tmp_path: Path) -> None:
    path = tmp_path / "evidence.json"
    markdown = tmp_path / "evidence.md"
    assert main([
        "--reconcile-explanation-inventory", "--audit-visibility-zones",
        "--json-output", str(path), "--markdown-output", str(markdown),
    ]) == 0
    report = json.loads(path.read_text(encoding="utf-8"))
    assert report["visibilityZones"]["reviewedTermCount"] == 5
    assert report["fullRecordApprovalsIssuedByThisAudit"] == 0
    assert report["frozenCount"] == 367
    assert report["currentCount"] == 483
    assert "Five post-inventory Visibility Zone" in markdown.read_text(encoding="utf-8")
    assert all(
        row["sourceDisposition"] == "pending-full-material-clause-reconciliation"
        for row in report["currentRecords"]
        if row["id"].startswith("term:") and row["id"] in {
            item["id"] for item in report["visibilityZones"]["records"]
        }
    )


def test_conditional_declaration_crosswalk_validates_selected_source_evidence() -> None:
    result = audit_conditional_declaration_evidence()
    assert result["selectedCaseCount"] == 10
    assert result["status"] == "curated-clause-citation-and-test-anchor-verified"
    assert not result["globalAroEligibilityReviewed"]
    assert result["fullRecordApprovalsIssued"] == 0
    assert len({row["key"] for row in result["cases"]}) == 10
    assert {item["recordId"] for item in result["cases"]} >= {
        "rule:order-expenditure-sequence", "skill:look-out",
        "skill:place-deployable", "skill:reload", "skill:alert",
        "skill:discover", "skill:guard", "skill:stealth",
        "rule:hacking-area", "rule:peripheral-type:cyberplug",
    }
    assert all(row["disposition"] ==
               "selected-evidence-only-pending-full-record-review"
               for row in result["cases"])


def test_conditional_declaration_crosswalk_checks_pinned_pdf_when_present(
    pinned_n53_core_pdf: Path,
) -> None:
    pytest.importorskip("pymupdf")
    result = audit_conditional_declaration_evidence(pdf_path=pinned_n53_core_pdf)
    assert result["status"] == "pinned-source-clause-and-curated-evidence-verified"
    assert result["selectedCaseCount"] == 10


def test_conditional_declaration_crosswalk_fails_closed_on_scope_and_clause_drift(
    tmp_path: Path,
) -> None:
    original = json.loads((
        ROOT / "config/validation/conditional-declaration-evidence-v1.json"
    ).read_text(encoding="utf-8"))
    mutations = (
        ("removed-case", lambda d: d["entries"].pop()),
        ("duplicate-case", lambda d: d["entries"][1].update(
            key=d["entries"][0]["key"]
        )),
        ("wrong-record", lambda d: d["entries"][0].update(
            recordId="skill:nonexistent"
        )),
        ("wrong-clause", lambda d: d["entries"][0].update(
            factNeedle="a made-up unsupported declaration rule"
        )),
        ("wrong-page", lambda d: d["entries"][0].update(page=3)),
        ("missing-test", lambda d: d["entries"][0].update(
            testName="test_nonexistent_source_review"
        )),
        ("unsafe-test-path", lambda d: d["entries"][0].update(
            testFile="../other.py"
        )),
        ("changed-scope", lambda d: d.update(
            disposition="globally-approved-all-aro"
        )),
    )
    for label, mutate in mutations:
        changed = json.loads(json.dumps(original))
        mutate(changed)
        path = tmp_path / f"{label}.json"
        path.write_text(json.dumps(changed), encoding="utf-8")
        with pytest.raises(ReferenceBaselineError):
            audit_conditional_declaration_evidence(manifest_path=path)


def test_conditional_declaration_crosswalk_cli_does_not_approve_whole_corpus(
    tmp_path: Path,
) -> None:
    json_path = tmp_path / "evidence.json"
    markdown_path = tmp_path / "evidence.md"
    assert main([
        "--reconcile-explanation-inventory", "--audit-conditional-declarations",
        "--json-output", str(json_path),
        "--markdown-output", str(markdown_path),
    ]) == 0
    report = json.loads(json_path.read_text(encoding="utf-8"))
    evidence = report["conditionalDeclarations"]
    assert evidence["selectedCaseCount"] == 10
    assert report["fullRecordApprovalsIssuedByThisAudit"] == 0
    assert "pending-full-material-clause-reconciliation" == (
        report["currentRecords"][0]["sourceDisposition"]
    )
    markdown = markdown_path.read_text(encoding="utf-8")
    assert "Selected declaration and reaction exception evidence" in markdown
    assert "not a v1.0 release gate pass" in markdown


def test_numeric_army_source_skill_replacements_do_not_modify_base_profiles() -> None:
    archive = ROOT / "local/data/raw/army/JSON 20260929-114335.zip"
    if not archive.is_file():
        pytest.skip("Pinned private Army source ZIP unavailable")
    report = audit_numeric_army_replacement_variants(archive)
    assert report["status"] == "pinned-army-numerical-variants-verified"
    assert report["variantCount"] == 3
    assert report["factionFileOccurrenceCount"] == 17
    assert report["fullRecordApprovalsIssued"] == 0
    values = {
        item["id"]: (item["armySourceId"], item["replacementValue"],
                     item["factionFileOccurrences"])
        for item in report["records"]
    }
    assert values == {
        "skill:bs-11": (279, 11, 2),
        "skill:bs-12": (278, 12, 9),
        "skill:cc-21": (274, 21, 6),
    }
    assert all(
        source["sourceVariantQuantity"] == 1
        and source["replacementAttribute"] == item["baseAttribute"]
        and item["replacementValue"] not in source["profileBaseValues"]
        for item in report["records"] for source in item["occurrences"]
    )
    assert {entry["unitName"] for item in report["records"]
            for entry in item["occurrences"]} >= {
        "POLARIS TEAM", "STEMPLER ZONDS", "SWISS GUARD",
    }
    for item in report["records"]:
        assert item["sourceScope"] == "army-option-skill-not-permanent-profile-stat"
        assert item["rulesPages"] in ([39, 75], [51, 75])


def test_numeric_army_variants_reject_unverified_source_and_curated_drift(
    tmp_path: Path,
) -> None:
    archive = ROOT / "local/data/raw/army/JSON 20260929-114335.zip"
    if not archive.is_file():
        pytest.skip("Pinned private Army source ZIP unavailable")
    curated = ROOT / "data/curated/rules/n5-core-v5.3.json"
    document = json.loads(curated.read_text(encoding="utf-8"))
    record = next(item for item in document["records"] if item["id"] == "skill:bs-12")
    record["variantSemantics"]["sourceVariant"]["value"] = 13
    changed = tmp_path / "changed-curated.json"
    changed.write_text(json.dumps(document), encoding="utf-8")
    with pytest.raises(ReferenceBaselineError, match="variant classification drift"):
        audit_numeric_army_replacement_variants(archive, curated_path=changed)

    invalid = tmp_path / "changed-army.zip"
    invalid.write_bytes(archive.read_bytes() + b"extra")
    with pytest.raises(ReferenceBaselineError, match="Pinned Army ZIP"):
        audit_numeric_army_replacement_variants(invalid)


def test_numeric_army_replacement_cli_preserves_full_record_gate(
    tmp_path: Path,
) -> None:
    archive = ROOT / "local/data/raw/army/JSON 20260929-114335.zip"
    if not archive.is_file():
        pytest.skip("Pinned private Army source ZIP unavailable")
    json_output = tmp_path / "numeric.json"
    markdown_output = tmp_path / "numeric.md"
    assert main([
        "--reconcile-explanation-inventory",
        "--verify-numeric-army-archive", str(archive),
        "--json-output", str(json_output),
        "--markdown-output", str(markdown_output),
    ]) == 0
    report = json.loads(json_output.read_text(encoding="utf-8"))
    assert report["numericArmyVariants"]["factionFileOccurrenceCount"] == 17
    assert report["fullRecordApprovalsIssuedByThisAudit"] == 0
    assert "fullRecordAcceptance" in report["currentRecords"][0]
    markdown = markdown_output.read_text(encoding="utf-8")
    assert "17 faction-file occurrences" in markdown
    assert "Base Unit attributes remain unchanged" in markdown
    assert "not a v1.0 release gate pass" in markdown


def test_frozen_explanation_parser_rejects_duplicate_and_malformed_rows() -> None:
    sample = (
        "## Record inventory\n"
        "| Record identity | File | Tier |\n"
        "| --- | --- | --- |\n"
        "| `skill:one` | C | D | 0 | - | S1 p. 5 |\n"
        "## Scenario component inventory\n"
    )
    assert parse_frozen_explanation_inventory(sample) == {
        "skill:one": {"collection": "C", "historicalTier": "D"},
    }
    duplicate = sample.replace(
        "## Scenario component inventory",
        "| `skill:one` | H | S | 0 | - | p. 5 |\n"
        "## Scenario component inventory",
    )
    with pytest.raises(ReferenceBaselineError, match="Duplicate frozen identity"):
        parse_frozen_explanation_inventory(duplicate)
    broken = sample.replace("| C | D |", "| X | D |")
    with pytest.raises(ReferenceBaselineError, match="Malformed frozen"):
        parse_frozen_explanation_inventory(broken)


def test_frozen_explanation_reconciliation_rejects_changed_historical_snapshot(
    tmp_path: Path,
) -> None:
    source = ROOT / "config/validation/frozen-explanation-inventory-v1.md"
    modified = tmp_path / "changed-history.md"
    modified.write_text(
        source.read_text(encoding="utf-8").replace(
            "`attribute:mov`", "`attribute:movement`", 1,
        ), encoding="utf-8",
    )
    with pytest.raises(ReferenceBaselineError, match="hash changed"):
        reconcile_explanation_inventory(inventory_path=modified)


def test_explanation_reconciliation_cli_writes_ignored_style_reports(
    tmp_path: Path,
) -> None:
    json_path, markdown_path = tmp_path / "crosswalk.json", tmp_path / "crosswalk.md"
    assert main([
        "--reconcile-explanation-inventory",
        "--json-output", str(json_path),
        "--markdown-output", str(markdown_path),
    ]) == 0
    result = json.loads(json_path.read_text(encoding="utf-8"))
    assert (result["currentCount"], result["addedCount"]) == (483, 133)
    markdown = markdown_path.read_text(encoding="utf-8")
    assert "not a v1.0 release gate pass" in markdown
    assert "declaration-category:aro:p40" in markdown
    assert "rule:game-modes" in markdown


@pytest.mark.parametrize("occupied", ("json", "markdown"))
def test_report_cli_refuses_existing_output_before_audit(
    tmp_path: Path, occupied: str, capsys: pytest.CaptureFixture[str],
) -> None:
    json_output, md_output = tmp_path / "baseline.json", tmp_path / "baseline.md"
    selected = json_output if occupied == "json" else md_output
    original = b"accepted previous report\n"
    selected.write_bytes(original)
    with patch(
        "tools.research.report_reference_baseline.build_baseline",
        side_effect=AssertionError("A collision must block work before the audit"),
    ) as build:
        with pytest.raises(SystemExit) as exit_info:
            main([
                "--json-output", str(json_output),
                "--markdown-output", str(md_output),
            ])
    assert exit_info.value.code == 1
    assert "already exists" in capsys.readouterr().err
    build.assert_not_called()
    assert selected.read_bytes() == original
    other = md_output if occupied == "json" else json_output
    assert not other.exists()


def test_report_cli_refuses_duplicate_normalized_destinations(
    tmp_path: Path, capsys: pytest.CaptureFixture[str],
) -> None:
    output = tmp_path / "baseline.json"
    with patch(
        "tools.research.report_reference_baseline.build_baseline",
        side_effect=AssertionError("Repeated destination must fail before audit"),
    ) as build:
        with pytest.raises(SystemExit) as exit_info:
            main([
                "--json-output", str(output),
                "--markdown-output", str(tmp_path / "nested" / ".." / "baseline.json"),
            ])
    assert exit_info.value.code == 1
    assert "different files" in capsys.readouterr().err
    build.assert_not_called()
    assert not output.exists()


def test_report_cli_refuses_dangling_symlink_before_audit(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    output = tmp_path / "baseline.json"
    # Windows may require privileges for filesystem symlink creation.
    monkeypatch.setattr(type(output), "is_symlink", lambda path: path == output)
    with patch(
        "tools.research.report_reference_baseline.build_baseline",
        side_effect=AssertionError("Symlink must block work"),
    ) as build:
        with pytest.raises(SystemExit) as exit_info:
            main(["--json-output", str(output)])
    assert exit_info.value.code == 1
    build.assert_not_called()
    assert not output.exists()


@pytest.mark.parametrize("option", ("--review-batches-output", "--review-pilot-output"))
def test_report_cli_refuses_existing_review_evidence_before_reconciliation(
    tmp_path: Path, option: str,
) -> None:
    output = tmp_path / "local" / "validation" / "previous.json"
    output.parent.mkdir(parents=True)
    original = b"review evidence to preserve\n"
    output.write_bytes(original)
    with patch(
        "tools.research.report_reference_baseline.reconcile_explanation_inventory",
        side_effect=AssertionError("Review output collision must block work"),
    ) as reconcile:
        with pytest.raises(SystemExit) as exit_info:
            main(["--reconcile-explanation-inventory", option, str(output)])
    assert exit_info.value.code == 1
    reconcile.assert_not_called()
    assert output.read_bytes() == original


def test_citation_minimum_cli_refuses_existing_json_before_audit(
    tmp_path: Path,
) -> None:
    output = tmp_path / "minimum.json"
    output.write_bytes(b"previous citation audit\n")
    with patch(
        "tools.research.report_reference_baseline.audit_current_rule_citation_minimum",
        side_effect=AssertionError("Existing receipt must block work"),
    ) as audit:
        with pytest.raises(SystemExit) as exit_info:
            main(["--audit-current-citation-minimum", "--json-output", str(output)])
    assert exit_info.value.code == 1
    audit.assert_not_called()
    assert output.read_bytes() == b"previous citation audit\n"


def test_report_cli_refuses_output_appearing_during_audit(
    tmp_path: Path, capsys: pytest.CaptureFixture[str],
) -> None:
    output = tmp_path / "baseline.json"
    original = b"another process published its report\n"

    def build(*args: object, **kwargs: object) -> dict[str, Any]:
        output.write_bytes(original)
        return {"inventory": [], "sourceGroups": []}

    with (
        patch("tools.research.report_reference_baseline.build_baseline", side_effect=build),
        patch(
            "tools.research.report_reference_baseline.render_markdown",
            return_value="# report\n",
        ),
    ):
        with pytest.raises(SystemExit) as exit_info:
            main(["--json-output", str(output)])
    assert exit_info.value.code == 1
    captured = capsys.readouterr()
    assert "already exists" in captured.err
    assert "category rows" not in captured.out
    assert output.read_bytes() == original


def test_report_writer_preserves_utf8_lf_and_uses_exclusive_creation(
    tmp_path: Path,
) -> None:
    output = tmp_path / "nested" / "baseline.md"
    text = "ÅÄÖ\nsource line\n"
    baseline_cli._write_new_report(output, text)
    original = text.encode("utf-8")
    assert output.read_bytes() == original
    with pytest.raises(FileExistsError, match="already exists"):
        baseline_cli._write_new_report(output, "replacement")
    assert output.read_bytes() == original


def test_report_cli_preserves_json_markdown_format_and_stdout_only(
    tmp_path: Path, capsys: pytest.CaptureFixture[str],
) -> None:
    json_output = tmp_path / "baseline.json"
    md_output = tmp_path / "baseline.md"
    report = {"inventory": [{"id": "example"}], "sourceGroups": [{"id": "source"}]}
    with (
        patch("tools.research.report_reference_baseline.build_baseline", return_value=report),
        patch(
            "tools.research.report_reference_baseline.render_markdown",
            return_value="# Report\n",
        ),
    ):
        assert main([
            "--json-output", str(json_output),
            "--markdown-output", str(md_output),
        ]) == 0
        assert main([]) == 0
    assert json_output.read_bytes() == (
        json.dumps(report, indent=2, sort_keys=True) + "\n"
    ).encode("utf-8")
    assert md_output.read_bytes() == b"# Report\n"
    assert capsys.readouterr().out.count("category rows") == 2


def test_baseline_reports_pinned_publication_without_claiming_completeness() -> None:
    report = build_baseline(ARMY_DB, RULES_DB)

    assert report["status"] == "initial-evidence-only-not-a-completeness-verdict"
    assert report["armySnapshot"]["archiveVerification"] == "not-supplied"
    assert len(report["armySnapshot"]["archiveSha256"]) == 64
    assert len(report["rulesPublication"]["publishedDatabaseSha256"]) == 64
    # The historical report field now identifies the Rules bytes containing
    # embedded Weapon citations; no loose JSON publication is required.
    assert report["weaponProfilePublicationSha256"] == (
        report["rulesPublication"]["publishedDatabaseSha256"]
    )
    assert report["runtimeSnapshotRevision"] == database_set_snapshot_revision({
        "army.db": report["armySnapshot"]["publishedDatabaseSha256"],
        "rules_n5.db": report["rulesPublication"]["publishedDatabaseSha256"],
    })
    # The published Rules database owns core missions only; ITS lives in its_18.db.
    assert report["scenarioMembershipCount"] == 4
    assert report["scenarioMemberships"] == [
        *[
            {
                "collectionId": "n5-core",
                "collectionRevision": "5.3",
                "position": position,
                "scenarioId": f"scenario:{slug}",
                "publicationCollectionId": "n5-core-v5.3",
            }
            for position, slug in enumerate((
                "annihilation", "domination", "supplies", "firefight"
            ))
        ],
    ]
    with sqlite3.connect(RULES_DB) as db:
        assert db.execute(
            "SELECT collection_id, COUNT(*) FROM scenario_memberships "
            "GROUP BY collection_id ORDER BY collection_id"
        ).fetchall() == [("n5-core", 4)]
    assert "rules:scenario" in {item["id"] for item in report["inventory"]}
    assert "army:profiles" in {item["id"] for item in report["inventory"]}
    assert all(item["scopeDecision"] == "pending" for item in report["inventory"])
    assert all(item["browserEntryPoint"] is None for item in report["inventory"])
    assert all(item["apiReadPath"] is None for item in report["inventory"])
    assert all(item["factCoverage"] == "not-reviewed-against-source"
               for item in report["inventory"])
    assert len(report["sourceInventory"]) >= len(report["sourceGroups"])
    # URL-backed Wiki revisions cannot be collapsed into one generic source.
    revisions = [source for source in report["sourceGroups"]
                 if source["verificationStatus"] == "revision-url-pinned"]
    assert len(revisions) > 1
    assert len({source["url"] for source in revisions}) == len(revisions)
    assert all(source["revisionOldid"] for source in revisions)
    assert sum(report["sourceVerificationCounts"].values()) == len(report["sourceGroups"])
    assert all(item["rowsWithCitations"] <= item["publishedRows"]
               for item in report["inventory"] if item["rowsWithCitations"] is not None)


def test_route_hints_reuse_published_surfaces_without_claiming_coverage() -> None:
    from infinity_db.web.presentation import PresentationHandler
    from infinity_db.web.routes import metric_route

    report = build_baseline(ARMY_DB, RULES_DB)
    entries = {item["id"]: item for item in report["inventory"]}
    assert entries["army:armies"]["routeHint"] == {
        "mode": "overview", "browser": "/armies", "api": "/api/armies",
    }
    assert entries["army:profiles"]["routeHint"] == {
        "mode": "nested-unit", "browser": "/units/:id", "api": "/api/units/:id",
    }
    assert entries["rules:weapon"]["routeHint"] == {
        "mode": "catalog", "browser": "/weapons", "api": "/api/weapons",
    }
    assert entries["rules:attribute"]["routeHint"] == {
        "mode": "embedded-glossary", "browser": "/glossary", "api": "/api/glossary",
    }
    assert entries["rules:rule"]["routeHint"] is None
    assert _route_hint("army:catalog:unknown") is None

    presentation = PresentationHandler(
        source_data_changed_on=None,
        snapshot_downloaded_on=None,
        snapshot_revision="audit-test",
        static_revision="audit-test",
    )
    for entry in entries.values():
        hint = entry["routeHint"]
        if hint is None:
            continue
        browser = hint["browser"].replace(":id", "test-identity")
        api = hint["api"].replace(":id", "test-identity")
        assert metric_route(browser, ()) != "/other", (entry["id"], browser)
        assert metric_route(api, ()) != "/other", (entry["id"], api)
        assert presentation.handle(browser, "") is not None, (entry["id"], browser)
        # Discovery is not proof that each published source fact is presented.
        assert entry["browserEntryPoint"] is None
        assert entry["apiReadPath"] is None
        assert entry["presentationCoverage"] == "not-reviewed"
        assert entry["scopeDecision"] == "pending"


def test_unavailable_sources_and_pinned_url_revisions_are_not_conflated(
    tmp_path: Path,
) -> None:
    report = build_baseline(ARMY_DB, RULES_DB, root=tmp_path)
    assert any(item["localStatus"] == "missing-local-artifact"
               for item in report["sourceGroups"])
    assert any(item["localStatus"] == "url-backed/no-local-artifact"
               for item in report["sourceGroups"])
    assert _source_location(tmp_path, "../outside.pdf") == "unsafe-declared-path"
    assert _source_location(tmp_path, r"..\outside.pdf") == "unsafe-declared-path"
    assert _source_location(tmp_path, r"C:\outside.pdf") == "unsafe-declared-path"
    assert _source_location(tmp_path, None) == "url-backed/no-local-artifact"
    assert "not a completeness verdict" in render_markdown(report)


def test_local_source_hash_evidence_and_unpinned_pdf(tmp_path: Path) -> None:
    path = tmp_path / "rules.pdf"
    path.write_bytes(b"pinned bytes")
    checksum = hashlib.sha256(path.read_bytes()).hexdigest()

    matched = _artifact_evidence(tmp_path, "rules.pdf", None, {checksum})
    assert matched["verificationStatus"] == "hash-matched"
    assert matched["artifactSha256"] == checksum
    assert matched["declaredHashMatches"] is True

    unpinned = _artifact_evidence(tmp_path, "rules.pdf", None, set())
    assert unpinned["verificationStatus"] == "local-file-no-hash-pin"
    assert unpinned["artifactSha256"] == checksum

    wrong = _artifact_evidence(tmp_path, "rules.pdf", None, {"0" * 64})
    assert wrong["verificationStatus"] == "hash-mismatch-needs-review"
    assert wrong["declaredHashMatches"] is False
    conflict = _artifact_evidence(tmp_path, "rules.pdf", None, {checksum, "0" * 64})
    assert conflict["verificationStatus"] == "conflicting-source-hashes"


def test_explicit_local_pdf_layout_keeps_source_labels_and_verifies_hash(tmp_path: Path) -> None:
    label = "data/pdf/rules/pinned.pdf"
    original = b"unchanged reviewed source"
    digest = hashlib.sha256(original).hexdigest()
    legacy = tmp_path / label
    legacy.parent.mkdir(parents=True)
    legacy.write_bytes(original)
    # The local layout must not discover or accept the legacy copy.
    missing = _artifact_evidence(
        tmp_path, label, None, {digest}, source_layout="local",
    )
    assert missing["localStatus"] == "missing-local-artifact"
    assert missing["artifactSha256"] is None
    assert _artifact_evidence(tmp_path, label, None, {digest})[
        "verificationStatus"
    ] == "hash-matched"

    local = tmp_path / "local/data/pdf/rules/pinned.pdf"
    local.parent.mkdir(parents=True)
    local.write_bytes(original)
    selected = _artifact_evidence(tmp_path, label, None, {digest}, source_layout="local")
    assert selected["localStatus"] == "available"
    assert selected["verificationStatus"] == "hash-matched"
    assert selected["artifactSha256"] == digest
    assert selected["declaredHashMatches"] is True

    local.write_bytes(b"tampered source")
    with pytest.raises(ReferenceBaselineError, match="Source hash mismatch"):
        _artifact_evidence(tmp_path, label, None, {digest}, source_layout="local")
    with pytest.raises(ReferenceBaselineError, match="one declared SHA-256"):
        _artifact_evidence(tmp_path, label, None, {digest, "0" * 64}, source_layout="local")
    with pytest.raises(ReferenceBaselineError, match="one declared SHA-256"):
        _artifact_evidence(tmp_path, label, None, set(), source_layout="local")


def test_local_baseline_layout_is_opt_in_and_retains_source_inventory(tmp_path: Path) -> None:
    legacy = build_baseline(ARMY_DB, RULES_DB, root=tmp_path)
    local = build_baseline(ARMY_DB, RULES_DB, root=tmp_path, source_layout="local")
    assert local["sourceInventory"] == legacy["sourceInventory"]
    assert local["sourceGroups"] == legacy["sourceGroups"]
    with pytest.raises(ReferenceBaselineError, match="Unknown source layout"):
        build_baseline(ARMY_DB, RULES_DB, root=tmp_path, source_layout="unknown")


def test_url_pin_is_not_offline_content_verification(tmp_path: Path) -> None:
    exact = "https://infinitythewiki.com/index.php?title=Reset&oldid=3056"
    assert _revision_oldid(exact) == "3056"
    assert _revision_oldid("https://infinitythewiki.com/wiki/Reset") is None
    assert _revision_oldid(exact + "&oldid=3057") is None
    pinned = _artifact_evidence(tmp_path, None, exact, set())
    assert pinned["verificationStatus"] == "revision-url-pinned"
    assert pinned["artifactSha256"] is None
    assert pinned["declaredHashMatches"] is None
    assert _artifact_evidence(tmp_path, None, "https://example.org", set())[
        "verificationStatus"] == "url-without-revision-pin"


def _verified_smoke_army_export(tmp_path: Path) -> tuple[Path, Path, Path]:
    """Build a real, tiny ZIP-pinned export for source-archive parity acceptance."""
    fixture = ROOT / "tests/fixtures/deployment-smoke"
    archive = tmp_path / "JSON 20261112-000000.zip"
    with zipfile.ZipFile(archive, "w") as destination:
        for source in sorted(fixture.glob("*.json")):
            destination.write(source, arcname=source.name)
    generated = tmp_path / "generated"
    assert army_data_main([
        "build", str(archive), "--output-dir", str(generated), "--compact",
    ]) == 0
    normalized = generated / "normalized.json"
    published = generated / "army.db"
    export_database(json.loads(normalized.read_text(encoding="utf-8")),
                    published, finalize=False, include_raw=True)
    return archive, published, normalized


def test_normalized_archive_source_parity_without_raw_sibling(tmp_path: Path) -> None:
    archive, published, normalized = _verified_smoke_army_export(tmp_path)
    from tools.research.report_reference_baseline import _metadata

    with closing(sqlite3.connect(published)) as army, closing(sqlite3.connect(
        raw_database_path(published)
    )) as raw:
        army.row_factory = sqlite3.Row
        evidence_meta = _metadata(army, "__infinity_metadata")["_meta"]
        raw_evidence = _verify_army_archive_sources(
            archive, evidence_meta, army, raw,
        )
        with normalized_source_connection(published, normalized) as (source, _generation):
            json_evidence = _verify_army_archive_sources(
                archive, evidence_meta, army, source,
                source_storage="verified-normalized.json",
            )
        expected = dict(raw_evidence)
        expected["nestedStorage"] = {
            **raw_evidence["nestedStorage"],
            "profiles": "verified-normalized.json",
            "loadout_options": "verified-normalized.json",
        }
        assert json_evidence == expected
    raw_database_path(published).unlink()
    with closing(sqlite3.connect(published)) as army:
        with normalized_source_connection(published, normalized) as (source, _generation):
            assert _verify_army_archive_sources(
                archive, evidence_meta, army, source,
                source_storage="verified-normalized.json",
            ) == json_evidence


def test_archive_baseline_with_verified_normalized_source_and_no_raw(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    archive, published, normalized = _verified_smoke_army_export(tmp_path)
    # This tiny fixture uses the tracked full Rules DB, whose reviewed Weapon
    # citations are deliberately bound to a different, released Army generation.
    monkeypatch.setattr(
        "tools.research.report_reference_baseline.load_runtime_weapon_profile_publication",
        lambda *_: (None, None),
    )
    with pytest.raises(ReferenceBaselineError, match="requires --army-archive"):
        build_baseline(published, RULES_DB, normalized=normalized)
    raw_database_path(published).unlink()
    report = build_baseline(
        published, RULES_DB, army_archive=archive, normalized=normalized,
    )
    assert report["armySnapshot"]["archiveVerification"] == (
        "hash-verified-source-identities"
    )
    evidence = report["armySnapshot"]["sourceIdentityEvidence"]
    assert evidence["matchedArmyListIds"] == 2
    assert evidence["nestedStorage"]["profiles"] == "verified-normalized.json"
    assert "verified normalized.json" in render_markdown(report)
    output = tmp_path / "baseline.json"
    assert main([
        "--army-db", str(published), "--rules-db", str(RULES_DB),
        "--army-archive", str(archive), "--normalized", str(normalized),
        "--json-output", str(output),
    ]) == 0
    saved = json.loads(output.read_text(encoding="utf-8"))
    assert saved["armySnapshot"]["sourceIdentityEvidence"]["nestedStorage"] == (
        evidence["nestedStorage"]
    )
    assert not raw_database_path(published).exists()


def test_baseline_refuses_unverified_normalized_source_without_raw_fallback(
    tmp_path: Path,
) -> None:
    archive, published, normalized = _verified_smoke_army_export(tmp_path)
    # Keep the valid legacy raw sibling present to demonstrate that an
    # explicitly selected but changed normalized source never falls back.
    document = json.loads(normalized.read_text(encoding="utf-8"))
    document["tables"]["units"][0]["name"] = "unverified change"
    normalized.write_text(json.dumps(document), encoding="utf-8")
    with pytest.raises(ReferenceBaselineError, match="Verified normalized Army source"):
        build_baseline(
            published, RULES_DB, army_archive=archive, normalized=normalized,
        )
    assert raw_database_path(published).exists()


def test_baseline_cli_refuses_normalized_without_pinned_archive(
    tmp_path: Path, capsys: pytest.CaptureFixture[str],
) -> None:
    with pytest.raises(SystemExit) as exc:
        main(["--normalized", str(tmp_path / "normalized.json")])
    assert exc.value.code == 2
    assert "--normalized requires --army-archive" in capsys.readouterr().err


def test_normalized_archive_source_rejects_provenance_drift(tmp_path: Path) -> None:
    archive, published, normalized = _verified_smoke_army_export(tmp_path)
    raw_database_path(published).unlink()
    document = json.loads(normalized.read_text(encoding="utf-8"))
    document["tables"]["units"][0]["name"] = "unsourced revision"
    normalized.write_text(json.dumps(document), encoding="utf-8")
    with pytest.raises(ValueError, match="does not match"):
        with normalized_source_connection(published, normalized):
            pytest.fail("Tampered normalized source was accepted")


def _synthetic_army_archive(tmp_path: Path) -> Path:
    archive = tmp_path / "army.zip"
    with zipfile.ZipFile(archive, "w") as output:
        output.writestr("metadata.json", '{"source":"fixture"}')
        output.writestr(
            "101-first.json", json.dumps({
                "version": "7.26246.158",
                "units": [
                    {
                        "id": 10,
                        "options": [{
                            "id": 99, "name": "Shared global option",
                            "points": 12, "swc": "0.5", "minis": 1,
                            "disabled": False,
                            "includes": [{"group": 7, "option": 9, "q": 2}],
                        }],
                        "profileGroups": [{
                            "id": 7, "category": 5, "isc": "Main",
                            "profiles": [{
                                "id": 1, "name": "Test Unit", "type": 2,
                                "move": [15, 10], "cc": 16, "w": 1,
                                "str": False,
                                "chars": [51, 52],
                                "peripheral": [{"id": 74, "order": 2, "q": 3}],
                                "includes": [{"group": 7, "option": 9, "q": 2}],
                                "skills": [
                                    {"id": 11, "q": 1, "order": 2, "extra": [41, 42]},
                                    {"id": 12, "q": 2, "order": 1},
                                ],
                                "equip": [{"id": 21, "extra": [43]}],
                                "weapons": [{"id": 31, "order": 3, "extra": [44]}],
                            }],
                            "options": [{
                                "id": 9, "name": "Test Loadout",
                                "points": 17, "swc": "0.5",
                                "minis": 1, "disabled": False,
                                "chars": [53],
                                "peripheral": [{"id": 75, "q": 1}],
                                "includes": [{"group": 7, "option": 9, "q": 1}],
                                "orders": [
                                    {"type": "regular", "list": 1, "total": 2},
                                    {"type": "irregular", "list": 0, "total": 1},
                                ],
                                "skills": [{"id": 11, "q": 1, "extra": [45]}],
                                "equip": [{"id": 22, "order": 2, "extra": [46]}],
                                "weapons": [{"id": 32, "extra": [47, 48]}],
                            }],
                        }],
                    },
                    {"id": 11},
                ],
                "reinforcements": 201,
            })
        )
        output.writestr(
            "201-second.json", json.dumps({
                "version": "7.26246.159",
                "units": [{"id": 11}],
            })
        )
    return archive


def test_global_unit_option_include_expansion_rejects_drift(tmp_path: Path) -> None:
    sources, _ = load_sources(_synthetic_army_archive(tmp_path))
    with sqlite3.connect(":memory:") as db:
        db.execute(
            "CREATE TABLE unit_options "
            "(unit_id, option_id, position, name, points, swc, minis, disabled)"
        )
        db.execute(
            "INSERT INTO unit_options VALUES "
            "(10, 99, 1, 'Shared global option', 12, '0.5', 1, 0)"
        )
        db.execute(
            "CREATE TABLE loadout_payload_occurrences "
            "(army_id, unit_id, group_id, option_id, loadout_payload_id)"
        )
        db.executemany(
            "INSERT INTO loadout_payload_occurrences VALUES (?, ?, ?, ?, ?)",
            [(101, 10, 7, 9, 50), (201, 10, 7, 9, 60)],
        )
        db.execute(
            "CREATE TABLE unit_option_include_targets "
            "(unit_id, option_id, position, target_army_id, "
            "target_loadout_payload_id, quantity)"
        )
        db.executemany(
            "INSERT INTO unit_option_include_targets VALUES (?, ?, ?, ?, ?, ?)",
            [(10, 99, 1, 101, 50, 2), (10, 99, 1, 201, 60, 2)],
        )
        assert _verify_published_unit_options(db, sources) == {
            "globalOptions": 1,
            "sourceIncludeOccurrences": 1,
            "publishedExpandedIncludeTargets": 2,
        }
        db.execute("UPDATE unit_options SET points = 42")
        with pytest.raises(
            ReferenceBaselineError, match="unit_options: source/published facts differ"
        ):
            _verify_published_unit_options(db, sources)
        db.execute("UPDATE unit_options SET points = 12")
        db.execute("UPDATE unit_options SET position = 2")
        with pytest.raises(
            ReferenceBaselineError, match="unit_options: source/published facts differ"
        ):
            _verify_published_unit_options(db, sources)
        db.execute("UPDATE unit_options SET position = 1")
        db.execute(
            "UPDATE unit_option_include_targets SET quantity = 7 "
            "WHERE target_army_id = 201"
        )
        with pytest.raises(
            ReferenceBaselineError,
            match="unit_option_include_targets: source/published facts differ",
        ):
            _verify_published_unit_options(db, sources)
        db.execute(
            "UPDATE unit_option_include_targets SET quantity = 2 "
            "WHERE target_army_id = 201"
        )
        db.execute(
            "UPDATE unit_option_include_targets SET target_loadout_payload_id = 61 "
            "WHERE target_army_id = 201"
        )
        with pytest.raises(
            ReferenceBaselineError,
            match="unit_option_include_targets: source/published facts differ",
        ):
            _verify_published_unit_options(db, sources)
        db.execute(
            "UPDATE unit_option_include_targets SET target_loadout_payload_id = 60 "
            "WHERE target_army_id = 201"
        )
        db.execute("DELETE FROM unit_option_include_targets WHERE target_army_id = 201")
        with pytest.raises(
            ReferenceBaselineError,
            match="unit_option_include_targets: source/published identities differ",
        ):
            _verify_published_unit_options(db, sources)
        db.execute(
            "INSERT INTO unit_option_include_targets VALUES (10, 99, 1, 201, 60, 2)"
        )
        db.execute(
            "INSERT INTO unit_option_include_targets VALUES (10, 99, 1, 201, 60, 2)"
        )
        with pytest.raises(ReferenceBaselineError, match="duplicate published identities"):
            _verify_published_unit_options(db, sources)


def test_published_peripherals_and_includes_reject_drift(tmp_path: Path) -> None:
    sources, _ = load_sources(_synthetic_army_archive(tmp_path))
    with sqlite3.connect(":memory:") as db:
        db.execute(
            "CREATE TABLE loadout_payload_occurrences "
            "(army_id, unit_id, group_id, option_id, loadout_payload_id)"
        )
        db.execute(
            "INSERT INTO loadout_payload_occurrences VALUES (101, 10, 7, 9, 50)"
        )
        db.execute(
            "CREATE TABLE profile_peripherals "
            "(army_id, unit_id, group_id, profile_id, position, item_id, "
            "display_order, quantity)"
        )
        db.execute(
            "CREATE TABLE option_peripherals "
            "(army_id, unit_id, group_id, option_id, position, item_id, "
            "display_order, quantity)"
        )
        for kind, identity in (("profile", "profile_id"), ("loadout", "option_id")):
            db.execute(
                f"CREATE TABLE {kind}_occurrence_includes "
                f"(army_id, unit_id, group_id, {identity}, position, "
                "target_loadout_payload_id, quantity)"
            )
        db.execute(
            "INSERT INTO profile_peripherals VALUES (101, 10, 7, 1, 1, 74, 2, 3)"
        )
        db.execute(
            "INSERT INTO option_peripherals VALUES (101, 10, 7, 9, 1, 75, NULL, 1)"
        )
        db.execute(
            "INSERT INTO profile_occurrence_includes VALUES (101, 10, 7, 1, 1, 50, 2)"
        )
        db.execute(
            "INSERT INTO loadout_occurrence_includes VALUES (101, 10, 7, 9, 1, 50, 1)"
        )
        expected = {
            "profile.peripherals": 1, "loadout.peripherals": 1,
            "profile.includes": 1, "loadout.includes": 1,
        }
        assert _verify_published_peripherals_includes(db, sources) == expected

        db.execute("UPDATE profile_peripherals SET item_id = 999")
        with pytest.raises(ReferenceBaselineError, match="relationship differs"):
            _verify_published_peripherals_includes(db, sources)
        db.execute("UPDATE profile_peripherals SET item_id = 74")
        db.execute("UPDATE option_peripherals SET quantity = 5")
        with pytest.raises(ReferenceBaselineError, match="relationship differs"):
            _verify_published_peripherals_includes(db, sources)
        db.execute("UPDATE option_peripherals SET quantity = 1")
        db.execute("UPDATE profile_occurrence_includes SET target_loadout_payload_id = 99")
        with pytest.raises(ReferenceBaselineError, match="relationship differs"):
            _verify_published_peripherals_includes(db, sources)
        db.execute("UPDATE profile_occurrence_includes SET target_loadout_payload_id = 50")
        db.execute("UPDATE loadout_occurrence_includes SET position = 2")
        with pytest.raises(ReferenceBaselineError, match="occurrence positions differ"):
            _verify_published_peripherals_includes(db, sources)
        db.execute("UPDATE loadout_occurrence_includes SET position = 1")
        db.execute("DELETE FROM profile_peripherals")
        with pytest.raises(ReferenceBaselineError, match="occurrence positions differ"):
            _verify_published_peripherals_includes(db, sources)
        db.execute("INSERT INTO profile_peripherals VALUES (101, 10, 7, 1, 1, 74, 2, 3)")
        db.execute("INSERT INTO profile_peripherals VALUES (101, 10, 7, 1, 1, 74, 2, 3)")
        with pytest.raises(ReferenceBaselineError, match="duplicate"):
            _verify_published_peripherals_includes(db, sources)


def test_published_characteristics_and_orders_reject_drift(tmp_path: Path) -> None:
    sources, _ = load_sources(_synthetic_army_archive(tmp_path))
    with sqlite3.connect(":memory:") as db:
        for kind, identity in (("profile", "profile_id"), ("loadout", "option_id")):
            db.execute(
                f"CREATE TABLE {kind}_payload_occurrences "
                f"(army_id, unit_id, group_id, {identity}, {kind}_payload_id)"
            )
            db.execute(
                f"INSERT INTO {kind}_payload_occurrences VALUES (101, 10, 7, "
                f"{1 if kind == 'profile' else 9}, 1)"
            )
            db.execute(
                f"CREATE TABLE {kind}_payload_characteristics "
                f"({kind}_payload_id, position, characteristic_id)"
            )
        db.execute(
            "CREATE TABLE loadout_payload_orders "
            "(loadout_payload_id, position, order_type, list_count, total_count)"
        )
        db.executemany(
            "INSERT INTO profile_payload_characteristics VALUES (?, ?, ?)",
            [(1, 1, 51), (1, 2, 52)],
        )
        db.execute("INSERT INTO loadout_payload_characteristics VALUES (1, 1, 53)")
        db.executemany(
            "INSERT INTO loadout_payload_orders VALUES (?, ?, ?, ?, ?)",
            [(1, 1, "regular", 1, 2), (1, 2, "irregular", 0, 1)],
        )
        expected = {
            "profile.characteristics": 2,
            "loadout.characteristics": 1,
            "loadout.orders": 2,
        }
        assert _verify_published_characteristics_orders(db, sources) == expected

        db.execute(
            "UPDATE profile_payload_characteristics SET characteristic_id = 99 "
            "WHERE position = 2"
        )
        with pytest.raises(ReferenceBaselineError, match="source/published facts differ"):
            _verify_published_characteristics_orders(db, sources)
        db.execute(
            "UPDATE profile_payload_characteristics SET characteristic_id = 52 "
            "WHERE position = 2"
        )
        db.execute("UPDATE loadout_payload_orders SET total_count = 9 WHERE position = 1")
        with pytest.raises(ReferenceBaselineError, match="source/published facts differ"):
            _verify_published_characteristics_orders(db, sources)
        db.execute("UPDATE loadout_payload_orders SET total_count = 2 WHERE position = 1")
        db.execute("UPDATE loadout_payload_orders SET position = 3 WHERE position = 2")
        with pytest.raises(ReferenceBaselineError, match="occurrence positions differ"):
            _verify_published_characteristics_orders(db, sources)
        db.execute("UPDATE loadout_payload_orders SET position = 2 WHERE position = 3")
        db.execute("DELETE FROM loadout_payload_characteristics")
        with pytest.raises(ReferenceBaselineError, match="occurrence positions differ"):
            _verify_published_characteristics_orders(db, sources)
        db.execute("INSERT INTO loadout_payload_characteristics VALUES (1, 1, 53)")
        db.execute("INSERT INTO loadout_payload_characteristics VALUES (1, 1, 53)")
        with pytest.raises(ReferenceBaselineError, match="duplicate"):
            _verify_published_characteristics_orders(db, sources)


def test_published_nested_reference_occurrences_reject_source_drift(
    tmp_path: Path,
) -> None:
    sources, _ = load_sources(_synthetic_army_archive(tmp_path))
    with sqlite3.connect(":memory:") as db:
        for kind, reference_name in (
            ("profile", "profile_id"),
            ("loadout", "option_id"),
        ):
            db.execute(
                f"CREATE TABLE {kind}_payload_occurrences "
                f"(army_id, unit_id, group_id, {reference_name}, {kind}_payload_id)"
            )
            db.execute(
                f"INSERT INTO {kind}_payload_occurrences VALUES (101, 10, 7, "
                f"{1 if kind == 'profile' else 9}, 1)"
            )
            for field in ("skills", "equipment", "weapons"):
                db.execute(
                    f"CREATE TABLE {kind}_payload_{field} "
                    f"({kind}_payload_id, position, item_id, display_order, quantity)"
                )
                suffix = "skill_extras" if field == "skills" else (
                    "weapon_extras" if field == "weapons" else "equipment_extras"
                )
                db.execute(
                    f"CREATE TABLE {kind}_payload_{suffix} "
                    f"({kind}_payload_id, occurrence_position, position, extra_id)"
                )
        values = {
            "profile_payload_skills": [(1, 1, 11, 2, 1), (1, 2, 12, 1, 2)],
            "profile_payload_equipment": [(1, 1, 21, None, None)],
            "profile_payload_weapons": [(1, 1, 31, 3, None)],
            "loadout_payload_skills": [(1, 1, 11, None, 1)],
            "loadout_payload_equipment": [(1, 1, 22, 2, None)],
            "loadout_payload_weapons": [(1, 1, 32, None, None)],
        }
        for table, rows in values.items():
            db.executemany(f"INSERT INTO {table} VALUES (?, ?, ?, ?, ?)", rows)
        extras = {
            "profile_payload_skill_extras": [(1, 1, 1, 41), (1, 1, 2, 42)],
            "profile_payload_equipment_extras": [(1, 1, 1, 43)],
            "profile_payload_weapon_extras": [(1, 1, 1, 44)],
            "loadout_payload_skill_extras": [(1, 1, 1, 45)],
            "loadout_payload_equipment_extras": [(1, 1, 1, 46)],
            "loadout_payload_weapon_extras": [(1, 1, 1, 47), (1, 1, 2, 48)],
        }
        for table, rows in extras.items():
            db.executemany(f"INSERT INTO {table} VALUES (?, ?, ?, ?)", rows)
        assert _verify_published_profile_extras(db, sources) == {
            "profile.skills": 2, "profile.equipment": 1, "profile.weapons": 1,
            "loadout.skills": 1, "loadout.equipment": 1, "loadout.weapons": 2,
        }
        db.execute("UPDATE profile_payload_skill_extras SET extra_id = 99 WHERE position = 2")
        with pytest.raises(ReferenceBaselineError, match="published extra differs"):
            _verify_published_profile_extras(db, sources)
        db.execute("UPDATE profile_payload_skill_extras SET extra_id = 42 WHERE position = 2")
        db.execute("UPDATE loadout_payload_weapon_extras SET position = 3 WHERE position = 2")
        with pytest.raises(ReferenceBaselineError, match="extra positions differ"):
            _verify_published_profile_extras(db, sources)
        db.execute("UPDATE loadout_payload_weapon_extras SET position = 2 WHERE position = 3")
        db.execute("DELETE FROM profile_payload_equipment_extras")
        with pytest.raises(ReferenceBaselineError, match="extra positions differ"):
            _verify_published_profile_extras(db, sources)
        db.execute("INSERT INTO profile_payload_equipment_extras VALUES (1, 1, 1, 43)")
        db.execute("INSERT INTO profile_payload_equipment_extras VALUES (1, 1, 1, 43)")
        with pytest.raises(ReferenceBaselineError, match="duplicate"):
            _verify_published_profile_extras(db, sources)
        db.execute("DELETE FROM profile_payload_equipment_extras WHERE rowid = "
                   "(SELECT MAX(rowid) FROM profile_payload_equipment_extras)")
        assert _verify_published_profile_references(db, sources) == {
            "profile.skills": 2, "profile.equipment": 1, "profile.weapons": 1,
            "loadout.skills": 1, "loadout.equipment": 1, "loadout.weapons": 1,
        }
        db.execute("UPDATE profile_payload_skills SET quantity = 9 WHERE position = 2")
        with pytest.raises(ReferenceBaselineError, match="published reference differs"):
            _verify_published_profile_references(db, sources)
        db.execute("UPDATE profile_payload_skills SET quantity = 2 WHERE position = 2")
        db.execute("DELETE FROM loadout_payload_weapons")
        with pytest.raises(
            ReferenceBaselineError, match="source/published reference identities differ"
        ):
            _verify_published_profile_references(db, sources)


def test_pinned_army_archive_source_identity_matches_publication(tmp_path: Path) -> None:
    archive = _synthetic_army_archive(tmp_path)
    metadata = {
        "sourceFileCount": 2,
        "sourceVersions": {"7.26246.158": 1, "7.26246.159": 1},
    }
    with sqlite3.connect(":memory:") as db, sqlite3.connect(":memory:") as raw_db:
        db.execute(
            "CREATE TABLE army_lists (id INTEGER PRIMARY KEY, version TEXT, "
            "kind TEXT, source_file TEXT, source_sha256 TEXT)"
        )
        db.execute(
            "CREATE TABLE army_units (army_id INTEGER, unit_id INTEGER, position INTEGER)"
        )
        for table, (identities, values) in _NESTED_SOURCE_FIELDS.items():
            target = db if table == "profile_groups" else raw_db
            target.execute(f"CREATE TABLE {table} ({', '.join((*identities, *values))})")
        sources, _ = load_sources(archive)
        db.executemany(
            "INSERT INTO army_lists VALUES (?, ?, ?, ?, ?)",
            [
                (
                    source.faction_id, source.data["version"],
                    "army" if "reinforcements" in source.data else "reinforcement",
                    source.filename, source.sha256,
                )
                for source in sources
            ],
        )
        db.executemany(
            "INSERT INTO army_units VALUES (?, ?, ?)",
            [(101, 10, 1), (101, 11, 2), (201, 11, 1)],
        )
        profile_values = {
            "army_id": 101, "unit_id": 10, "group_id": 7,
            "profile_id": 1, "position": 1, "name": "Test Unit",
            "type_id": 2, "move_1": 15, "move_2": 10,
            "cc": 16, "vitality": 1, "is_structure": 0,
        }
        rows = {
            "profile_groups": {
                "army_id": 101, "unit_id": 10, "group_id": 7,
                "position": 1, "category_id": 5, "isc": "Main",
            },
            "profiles": profile_values,
            "loadout_options": {
                "army_id": 101, "unit_id": 10, "group_id": 7,
                "option_id": 9, "position": 1,
                "name": "Test Loadout", "points": 17, "swc": "0.5",
                "minis": 1, "disabled": 0,
            },
        }
        for table, row in rows.items():
            identities, values = _NESTED_SOURCE_FIELDS[table]
            target = db if table == "profile_groups" else raw_db
            target.execute(
                f"INSERT INTO {table} VALUES ({', '.join('?' for _ in (*identities, *values))})",
                tuple(row.get(field) for field in (*identities, *values)),
            )
        evidence = _verify_army_archive_sources(archive, metadata, db, raw_db)
        assert evidence == {
            "status": "source-identities-match-published-army-lists",
            "archiveJsonDocuments": 3,
            "sourceFileCount": 2,
            "sourceVersions": metadata["sourceVersions"],
            "matchedArmyListIds": 2,
            "matchedSourceProvenanceRows": 2,
            "matchedUnitMembershipOccurrences": 3,
            "matchedNestedSourceRows": {
                "profile_groups": 1, "profiles": 1, "loadout_options": 1,
            },
            "nestedStorage": {
                "profile_groups": "published-army.db",
                "profiles": "paired-army.raw.db",
                "loadout_options": "paired-army.raw.db",
            },
        }
        raw_db.execute("UPDATE profiles SET cc = 99 WHERE army_id = 101")
        with pytest.raises(ReferenceBaselineError, match="profiles source facts differ"):
            _verify_army_archive_sources(archive, metadata, db, raw_db)
        raw_db.execute("UPDATE profiles SET cc = 16 WHERE army_id = 101")
        raw_db.execute("UPDATE loadout_options SET points = 99 WHERE army_id = 101")
        with pytest.raises(
            ReferenceBaselineError, match="loadout_options source facts differ"
        ):
            _verify_army_archive_sources(archive, metadata, db, raw_db)
        raw_db.execute("UPDATE loadout_options SET points = 17 WHERE army_id = 101")
        db.execute("UPDATE profile_groups SET position = 2 WHERE army_id = 101")
        with pytest.raises(
            ReferenceBaselineError, match="profile_groups source facts differ"
        ):
            _verify_army_archive_sources(archive, metadata, db, raw_db)
        db.execute("UPDATE profile_groups SET position = 1 WHERE army_id = 101")
        with pytest.raises(ReferenceBaselineError, match="source count differs"):
            _verify_army_archive_sources(
                archive, {**metadata, "sourceFileCount": 3}, db
            )
        with pytest.raises(ReferenceBaselineError, match="source versions differ"):
            _verify_army_archive_sources(
                archive, {**metadata, "sourceVersions": {"unknown": 2}}, db
            )
        db.execute("UPDATE army_lists SET source_sha256 = ? WHERE id = 201", ("bad",))
        with pytest.raises(ReferenceBaselineError, match="source provenance differs"):
            _verify_army_archive_sources(archive, metadata, db)
        db.execute(
            "UPDATE army_lists SET source_sha256 = ? WHERE id = 201",
            (next(source.sha256 for source in sources if source.faction_id == 201),),
        )
        db.execute("UPDATE army_units SET position = 3 WHERE army_id = 101 AND unit_id = 11")
        with pytest.raises(ReferenceBaselineError, match="memberships/positions differ"):
            _verify_army_archive_sources(archive, metadata, db)
        db.execute("UPDATE army_units SET position = 2 WHERE army_id = 101 AND unit_id = 11")
        db.execute("DELETE FROM army_lists WHERE id = 201")
        db.execute("INSERT INTO army_lists (id) VALUES (999)")
        with pytest.raises(ReferenceBaselineError, match="list identities differ"):
            _verify_army_archive_sources(archive, metadata, db)


def test_army_archive_source_identity_rejects_unexpected_json(
    tmp_path: Path,
) -> None:
    archive = tmp_path / "army.zip"
    with zipfile.ZipFile(archive, "w") as output:
        output.writestr("other.json", "{}")
        output.writestr("101-first.json", '{"version":"v1","units":[]}')
    with sqlite3.connect(":memory:") as db:
        db.execute("CREATE TABLE army_lists (id INTEGER PRIMARY KEY)")
        db.execute("INSERT INTO army_lists (id) VALUES (101)")
        with pytest.raises(ReferenceBaselineError, match="metadata.json"):
            _verify_army_archive_sources(
                archive, {"sourceFileCount": 1, "sourceVersions": {"v1": 1}}, db
            )


@pytest.mark.parametrize(
    "units",
    [
        [{"id": 10}, {"id": 10}],
        [{"id": "10"}],
        [{"id": True}],
    ],
)
def test_army_archive_rejects_invalid_or_duplicate_unit_ids(
    tmp_path: Path, units: list[dict[str, object]],
) -> None:
    archive = tmp_path / "army.zip"
    with zipfile.ZipFile(archive, "w") as output:
        output.writestr("metadata.json", "{}")
        output.writestr(
            "101-first.json", json.dumps({"version": "v1", "units": units})
        )
    sources, _ = load_sources(archive)
    source = sources[0]
    with sqlite3.connect(":memory:") as db:
        db.execute(
            "CREATE TABLE army_lists (id INTEGER PRIMARY KEY, version TEXT, "
            "kind TEXT, source_file TEXT, source_sha256 TEXT)"
        )
        db.execute(
            "INSERT INTO army_lists VALUES (?, ?, ?, ?, ?)",
            (101, "v1", "reinforcement", source.filename, source.sha256),
        )
        with pytest.raises(ReferenceBaselineError, match="invalid or duplicate"):
            _verify_army_archive_sources(
                archive, {"sourceFileCount": 1, "sourceVersions": {"v1": 1}}, db
            )


def _require_release_matched_normalized_army() -> Path:
    """Only opt into local source audits with the current normalized Army source."""
    normalized = ROOT / "local/work/build/army/normalized.json"
    if not normalized.is_file():
        pytest.skip("Normalized Army source is ignored and unavailable in clean CI")
    return normalized


def test_pinned_army_archive_nested_publication_when_available() -> None:
    manifest = json.loads(
        (ROOT / "data/manifests/symbol-publication.json").read_text(encoding="utf-8")
    )
    archive = ROOT / "local/data/raw/army" / manifest["sourceSnapshot"]["armyArtifact"]["name"]
    if not archive.is_file():
        pytest.skip("Optional pinned Army source archive is not available")
    normalized = _require_release_matched_normalized_army()
    report = build_baseline(ARMY_DB, RULES_DB, army_archive=archive, normalized=normalized)
    evidence = report["armySnapshot"]["sourceIdentityEvidence"]
    assert evidence["matchedArmyListIds"] == 58
    assert evidence["matchedUnitMembershipOccurrences"] > 0
    assert evidence["matchedNestedSourceRows"]["profile_groups"] > 0
    assert evidence["matchedNestedSourceRows"]["profiles"] > 0
    assert evidence["matchedNestedSourceRows"]["loadout_options"] > 0
    published = evidence["matchedPublishedReferences"]
    assert set(published) == {
        "profile.skills", "profile.equipment", "profile.weapons",
        "loadout.skills", "loadout.equipment", "loadout.weapons",
    }
    assert all(count > 0 for count in published.values()), published
    extras = evidence["matchedPublishedExtras"]
    assert set(extras) == set(published)
    assert sum(extras.values()) > 0, extras
    characteristics_orders = evidence["matchedPublishedCharacteristicsOrders"]
    assert set(characteristics_orders) == {
        "profile.characteristics",
        "loadout.characteristics",
        "loadout.orders",
    }
    assert characteristics_orders["profile.characteristics"] == 15047
    assert characteristics_orders["loadout.orders"] == 15232
    # No loadout Characteristics exist in this pinned source. The parity
    # check still rejects unexpectedly published rows for this category.
    assert characteristics_orders["loadout.characteristics"] == 0
    peripherals_includes = evidence["matchedPublishedPeripheralsIncludes"]
    assert set(peripherals_includes) == {
        "profile.peripherals", "loadout.peripherals",
        "profile.includes", "loadout.includes",
    }
    assert sum(peripherals_includes.values()) > 0, peripherals_includes
    global_options = evidence["matchedPublishedGlobalUnitOptions"]
    assert global_options["globalOptions"] > 0
    assert global_options["sourceIncludeOccurrences"] > 0, global_options
    assert global_options["publishedExpandedIncludeTargets"] >= (
        global_options["sourceIncludeOccurrences"]
    )


def test_army_archive_identity_evidence_is_visible_in_markdown() -> None:
    report = build_baseline(ARMY_DB, RULES_DB)
    report["armySnapshot"]["sourceIdentityEvidence"] = {
        "archiveJsonDocuments": 59,
        "matchedArmyListIds": 58,
        "matchedSourceProvenanceRows": 58,
        "matchedUnitMembershipOccurrences": 12345,
        "matchedNestedSourceRows": {
            "profile_groups": 4748, "profiles": 5020, "loadout_options": 9000,
        },
        "matchedPublishedReferences": {
            "profile.skills": 20, "loadout.weapons": 30,
        },
        "matchedPublishedExtras": {
            "profile.skills": 12, "loadout.weapons": 17,
        },
        "matchedPublishedCharacteristicsOrders": {
            "profile.characteristics": 41,
            "loadout.characteristics": 37,
            "loadout.orders": 26,
        },
        "matchedPublishedPeripheralsIncludes": {
            "profile.peripherals": 13, "loadout.includes": 27,
        },
        "matchedPublishedGlobalUnitOptions": {
            "globalOptions": 34,
            "sourceIncludeOccurrences": 5,
            "publishedExpandedIncludeTargets": 9,
        },
    }
    markdown = render_markdown(report)
    assert "59 archive JSON documents (including metadata.json)" in markdown
    assert "58 matched published Army-list IDs" in markdown
    assert "58 matched per-file provenance records" in markdown
    assert "12345 ordered Unit membership occurrences" in markdown
    assert "4748 profile groups in published army.db" in markdown
    assert "5020 profiles and 9000 loadouts" in markdown
    assert "export-paired army.raw.db" in markdown
    assert "loadout.weapons=30, profile.skills=20" in markdown
    assert "loadout.weapons=17, profile.skills=12" in markdown
    assert "loadout.characteristics=37, loadout.orders=26" in markdown
    assert "profile.characteristics=41" in markdown
    assert "loadout.includes=27, profile.peripherals=13" in markdown
    assert "Global Unit-option parity: 34 options, 5 source Includes" in markdown
    assert "9 army-expanded published targets" in markdown


def test_baseline_requires_published_databases_and_verified_supplied_army_zip(
    tmp_path: Path,
) -> None:
    with pytest.raises(ReferenceBaselineError, match="database is unavailable"):
        build_baseline(tmp_path / "missing.db", RULES_DB)
    archive = tmp_path / "unmatched.zip"
    archive.write_bytes(b"incorrect source bytes")
    with pytest.raises(ReferenceBaselineError, match="differs from published metadata"):
        build_baseline(ARMY_DB, RULES_DB, army_archive=archive)


class _VersionResponse(BytesIO):
    status = 200


@pytest.mark.parametrize(
    "command",
    (
        (str(Path("tools") / "research" / "report_reference_baseline.py"),),
        ("-m", "tools.research.report_reference_baseline"),
    ),
)
def test_baseline_cli_runs_with_no_pythonpath(command: tuple[str, ...]) -> None:
    environment = os.environ.copy()
    environment.pop("PYTHONPATH", None)
    result = subprocess.run(
        [sys.executable, *command, "--help"], cwd=ROOT, env=environment,
        capture_output=True, text=True, check=False,
    )
    assert result.returncode == 0, result.stderr


def test_served_revision_matches_exact_inventoried_database_pair() -> None:
    from infinity_db.web import create_app

    report = build_baseline(ARMY_DB, RULES_DB)
    app = create_app(ARMY_DB, rules_database_path=RULES_DB)
    assert report["runtimeSnapshotRevision"] == app.snapshot_revision

    payload = {
        "snapshot_revision": report["runtimeSnapshotRevision"],
        "version": "1.0.0",
        "static_revision": "abc",
    }
    with patch(
        "tools.served_runtime.urlopen",
        return_value=_VersionResponse(json.dumps(payload).encode()),
    ) as opened:
        observed = verify_served_revision(report, "http://127.0.0.1:8000")
    assert observed["status"] == "exact-database-pair-match-not-source-completeness"
    assert observed["snapshotRevision"] == app.snapshot_revision
    assert opened.call_args.args[0].full_url == "http://127.0.0.1:8000/api/version"
    assert opened.call_args.args[0].get_header("User-agent") == "Mozilla/5.0"
    assert opened.call_args.kwargs == {"timeout": 10}


def test_served_revision_rejects_stale_and_invalid_runtime() -> None:
    report = {"runtimeSnapshotRevision": "a" * 64}
    stale = {"snapshot_revision": "b" * 64}
    with patch(
        "tools.served_runtime.urlopen",
        return_value=_VersionResponse(json.dumps(stale).encode()),
    ):
        with pytest.raises(ReferenceBaselineError, match="does not match"):
            verify_served_revision(report, "http://localhost:8000/")
    for base in (
        "file:///data/generated/army.db",
        "http://user:pass@localhost:8000",
        "http://localhost:8000/api",
        "http://localhost:8000?skip=1",
    ):
        with pytest.raises(ReferenceBaselineError, match="Server base URL"):
            verify_served_revision(report, base)
    with patch(
        "tools.served_runtime.urlopen",
        return_value=_VersionResponse(b"[]"),
    ):
        with pytest.raises(ReferenceBaselineError, match="did not return an object"):
            verify_served_revision(report, "http://localhost:8000")


def test_baseline_cli_rejects_stale_server_before_writing_outputs(
    tmp_path: Path,
) -> None:
    path = tmp_path / "baseline.json"
    payload = {"snapshot_revision": "0" * 64}
    with patch(
        "tools.served_runtime.urlopen",
        return_value=_VersionResponse(json.dumps(payload).encode()),
    ):
        assert main([
            "--verify-server", "http://127.0.0.1:8000",
            "--json-output", str(path),
        ]) == 1
    assert not path.exists()


def test_baseline_cli_records_served_pair_in_json_and_markdown(tmp_path: Path) -> None:
    report = build_baseline(ARMY_DB, RULES_DB)
    payload = {
        "snapshot_revision": report["runtimeSnapshotRevision"],
        "version": "1.0.0",
        "static_revision": "static-test",
    }
    json_path = tmp_path / "baseline.json"
    markdown_path = tmp_path / "baseline.md"
    with patch(
        "tools.served_runtime.urlopen",
        return_value=_VersionResponse(json.dumps(payload).encode()),
    ):
        assert main([
            "--verify-server", "http://localhost:8000",
            "--json-output", str(json_path),
            "--markdown-output", str(markdown_path),
        ]) == 0
    saved = json.loads(json_path.read_text(encoding="utf-8"))
    assert saved["servedSnapshot"]["status"] == (
        "exact-database-pair-match-not-source-completeness"
    )
    assert saved["servedSnapshot"]["snapshotRevision"] == report[
        "runtimeSnapshotRevision"
    ]
    markdown = markdown_path.read_text(encoding="utf-8")
    assert "Served runtime: exact-database-pair-match" in markdown
    assert report["weaponProfilePublicationSha256"] in markdown


def test_pinned_army_derived_relationships_have_live_published_targets() -> None:
    """Reconcile independent source/Army audits with foreign-key-like projections.

    Existence checks do not prove player-facing rendering or correct game rules.
    """
    from infinity_db.database import Database
    from infinity_db.database.peripheral_relationships import validate_peripheral_source_labels
    from tools.data.audit_fireteam_semantics import audit_database as audit_fireteams
    from tools.data.audit_unit_semantics import audit_database as audit_units

    baseline = build_baseline(ARMY_DB, RULES_DB)
    fireteams = audit_fireteams(ARMY_DB)
    units = audit_units(ARMY_DB)

    assert baseline["armySnapshot"]["publishedDatabaseSha256"] == hashlib.sha256(
        ARMY_DB.read_bytes()
    ).hexdigest()
    assert baseline["rulesPublication"]["publishedDatabaseSha256"] == hashlib.sha256(
        RULES_DB.read_bytes()
    ).hexdigest()
    assert fireteams["reinforcementContext"]["parentEdgeCount"] > 0
    assert units["summary"]["repeatedLogicalUnitCount"] > 0
    assert fireteams["chartShape"]["teamCount"] > 0
    assert fireteams["typeLimits"]["projectionMismatchCount"] == 0
    assert fireteams["ftoEligibility"]["markerProjectionMismatchCount"] == 0

    # The published runtime omits raw source tables; source parity is exercised
    # separately with the release-matched normalized source below.
    Database(ARMY_DB).validate()
    with sqlite3.connect(ARMY_DB.resolve().as_uri() + "?mode=ro", uri=True) as db:
        validate_peripheral_source_labels(db)
        for table, count in (
            ("application_peripheral_sources", 279),
            ("application_peripheral_unit_sources", 17),
            ("application_peripheral_controller_access", 4),
            ("application_peripheral_controller_targets", 8),
        ):
            assert db.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0] == count
        assert db.execute("SELECT COUNT(*) FROM option_peripherals").fetchone()[0] > 0
        # Every published FTO option points to its original Army-local
        # source occurrence and the same canonical reusable payload.
        fto_rows = db.execute(
            "SELECT COUNT(*) FROM application_fireteam_member_loadouts"
        ).fetchone()[0]
        missing_fto = db.execute(
            "SELECT COUNT(*) FROM application_fireteam_member_loadouts AS f "
            "WHERE NOT EXISTS ("
            "SELECT 1 FROM loadout_payload_occurrences AS o "
            "WHERE o.army_id = f.source_army_id "
            "AND o.unit_id = f.source_unit_id "
            "AND o.group_id = f.group_id "
            "AND o.option_id = f.option_id "
            "AND o.loadout_payload_id = f.loadout_payload_id)"
        ).fetchone()[0]
        assert fto_rows > 0
        assert missing_fto == 0, missing_fto
        # Include targets remain Army-scoped and resolve to actual source
        # loadout occurrences, not merely a reusable payload ID.
        for table, army_col in (
            ("profile_occurrence_includes", "army_id"),
            ("loadout_occurrence_includes", "army_id"),
            ("unit_option_include_targets", "target_army_id"),
        ):
            total = db.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
            missing = db.execute(
                f"SELECT COUNT(*) FROM {table} AS i WHERE NOT EXISTS ("
                "SELECT 1 FROM loadout_payload_occurrences AS o "
                f"WHERE o.army_id = i.{army_col} "
                "AND o.loadout_payload_id = i.target_loadout_payload_id)"
            ).fetchone()[0]
            assert total > 0, table
            assert missing == 0, (table, missing)

        assert db.execute(
            "SELECT COUNT(*) FROM application_army_reinforcement_parents AS r "
            "LEFT JOIN application_armies AS a ON a.id = r.parent_army_id "
            "LEFT JOIN application_armies AS b ON b.id = r.reinforcement_army_id "
            "WHERE a.id IS NULL OR b.id IS NULL OR b.role != 'reinforcement'"
        ).fetchone()[0] == 0
        assert db.execute(
            "SELECT COUNT(*) FROM application_army_reinforcement_parents"
        ).fetchone()[0] == fireteams["reinforcementContext"]["parentEdgeCount"]


def test_pinned_army_derived_relationships_match_raw_source_when_available() -> None:
    """Source derivation requires the ignored, release-matched normalized source."""
    from infinity_db.variant_usage_peripherals import build_peripheral_provenance
    from tools.data.audit_army_faction_semantics import audit_database as audit_factions

    normalized = _require_release_matched_normalized_army()
    with closing(sqlite3.connect(ARMY_DB.resolve().as_uri() + "?mode=ro", uri=True)) as app:
        app.row_factory = sqlite3.Row
        with normalized_source_connection(ARMY_DB, normalized) as (source, _generation):
            provenance = build_peripheral_provenance(app, source)
        assert len(provenance["peripheralControllerEdges"]) == 8
    faction = audit_factions(ARMY_DB, normalized=normalized)
    assert faction["applicationModel"]["sourceDerivedIdentityEquivalent"] is True
    assert faction["applicationModel"]["runtimeIdentityEquivalent"] is True
    assert faction["summary"]["applicationReinforcementParentCount"] > 0
    with sqlite3.connect(ARMY_DB) as db:
        assert faction["summary"]["applicationReinforcementParentCount"] == db.execute(
            "SELECT COUNT(*) FROM application_army_reinforcement_parents"
        ).fetchone()[0]


def test_raw_source_relationship_audit_skips_clean_checkout(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    """The source-only proof must not make clean CI require ignored data."""
    monkeypatch.setattr(sys.modules[__name__], "ROOT", tmp_path)
    with pytest.raises(pytest.skip.Exception, match="ignored and unavailable"):
        test_pinned_army_derived_relationships_match_raw_source_when_available()


def test_baseline_cli_writes_stable_local_reports(tmp_path: Path) -> None:
    json_output = tmp_path / "baseline.json"
    markdown_output = tmp_path / "baseline.md"
    args = [
        "--army-db", str(ARMY_DB), "--rules-db", str(RULES_DB),
        "--json-output", str(json_output),
        "--markdown-output", str(markdown_output),
    ]
    assert main(args) == 0
    first = json_output.read_bytes()
    first_markdown = markdown_output.read_bytes()
    next_args = [
        *args[:-4],
        "--json-output", str(tmp_path / "baseline-second.json"),
        "--markdown-output", str(tmp_path / "baseline-second.md"),
    ]
    assert main(next_args) == 0
    assert (tmp_path / "baseline-second.json").read_bytes() == first
    assert (tmp_path / "baseline-second.md").read_bytes() == first_markdown
    assert json_output.read_bytes() == first
    saved = json.loads(first)
    assert saved["formatVersion"] == 2
    assert len(saved["scenarioMemberships"]) == saved["scenarioMembershipCount"] == 4
    markdown = markdown_output.read_text(encoding="utf-8")
    assert "## Published scenario memberships by collection" in markdown
    assert "| `its-18` |" not in markdown
    assert "| `n5-core` | `5.3` | 0 | `scenario:annihilation` |" in markdown
    assert "ITS publications are stored separately" in markdown
    assert "Candidate browser / API" in markdown
    assert "pending source/API/browser review" in markdown
    assert "## Outstanding 1.0 evidence" in markdown
