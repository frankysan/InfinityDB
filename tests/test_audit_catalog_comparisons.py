"""Comparison audit coverage must not imply accepted game relations."""
import pytest

from infinity_db.catalog_comparison_review import (
    army_comparison_pins,
    citation_pins,
    discovery_hints,
    entry,
    equipment_variant_mappings,
    ledger,
    scenario_comparison_evidence,
    source_evidence,
)


def test_scenario_evidence_ignores_unrelated_publication_changes():
    item = {"publication": {
        "collection_id": "its", "revision": "1", "source_collection_id": "source",
        "content_sha256": "content", "status": "active", "effective_from": None,
        "authority": "official", "sources": [{"id": "mission", "version": "1"}],
    }}
    details = [{"objectives": ["score"], "publication": {"title": "Original"}}]
    pins = {"mission": [["its", "1", "sha", "en"]]}
    baseline = scenario_comparison_evidence(item, details, pins, "old-db", "faq")
    details[0]["publication"]["title"] = "Renamed"
    pins["other"] = [["other", "1", "other-sha", "en"]]
    pins["mission"].append(["its", "2", "new-version-sha", "en"])
    assert scenario_comparison_evidence(item, details, pins, "new-db", "faq") == baseline
    assert scenario_comparison_evidence(item, details, pins, "new-db", "new-faq") != baseline
    assert scenario_comparison_evidence(
        item, [*details, {"objectives": ["different"]}], pins, "new-db", "faq",
    ) != baseline
    pins["mission"][0] = ["its", "1", "changed", "en"]
    assert scenario_comparison_evidence(item, details, pins, "new-db", "faq") != baseline


def test_unresolved_citation_keeps_conservative_fallback():
    citation = {"source_id": "pdf", "source_version": "1"}
    for pins in ({}, {"pdf": [["core", "1", None, "en"]]},
                 {"pdf": [["core", "2", "sha", "en"]]}):
        assert citation_pins(citation, pins, "old") != citation_pins(citation, pins, "new")


def test_army_pins_ignore_build_envelope(monkeypatch, tmp_path):
    import infinity_db.catalog_comparison_review as audit

    source = {"archiveSha256": "archive", "metadataSha256": "metadata"}
    record = {"manifest": {"source": source}}
    monkeypatch.setattr(audit, "_metadata", lambda _: {
        audit.BUILD_PROVENANCE_KEY: record,
        audit.PUBLISHED_CONTENT_SHA256_KEY: "content",
    })
    monkeypatch.setattr(audit, "validate_build_record", lambda body, _: body)
    publication = {"sha256": {"army.db": "old"}, "buildProvenance": {"status": "matched"}}
    baseline = army_comparison_pins(tmp_path, publication)
    assert baseline == (source, "content")
    publication["sha256"]["army.db"] = "new"
    assert army_comparison_pins(tmp_path, publication) == baseline
    source["archiveSha256"] = "new-archive"
    assert army_comparison_pins(tmp_path, publication) != baseline
    publication["buildProvenance"]["status"] = "unrecorded"
    assert army_comparison_pins(tmp_path, publication) == ("new", "new")


def test_new_candidate_only_reopens_related_review():
    rows, policy = fixture()
    policy["candidates"] = []
    for item in ledger(rows, policy)["items"]:
        policy["itemReviews"][item["id"]] = {
            "fingerprint": item["reviewFingerprint"], "status": "reviewed-no-comparison",
            "reason": "reviewed",
        }
    rows.append(entry("c", "skills", "C", {"fact": 3}, layer="semantic"))
    assert ledger(rows, policy)["counts"]["semantic"]["reviewed-no-comparison"] == 2
    policy["candidates"].append({"facet": "test", "endpoints": ["a", "c"]})
    statuses = {row["id"]: row["status"] for row in ledger(rows, policy)["items"]}
    assert statuses == {"a": "stale", "b": "reviewed-no-comparison", "c": "pending"}


def fixture():
    rows = [
        entry("a", "skills", "A", {"fact": 1}, layer="semantic"),
        entry("b", "equipment", "B", {"fact": 2}, layer="semantic"),
    ]
    policy = {
        "formatVersion": 1, "candidates": [{"facet": "test", "endpoints": ["b", "a"]}],
        "itemReviews": {}, "pairReviews": {},
    }
    return rows, policy


def test_pending_and_deterministic_order():
    rows, policy = fixture()
    report = ledger(rows, policy)
    assert report == ledger(list(reversed(rows)), policy)
    assert report["counts"] == {"semantic": {"pending": 2}}
    assert report["candidates"][0]["id"] == "a|b"
    assert report["candidateCounts"] == {"pending": 1}


def test_review_reopens_only_when_evidence_changes():
    rows, policy = fixture()
    pair = ledger(rows, policy)["candidates"][0]
    policy["pairReviews"]["a|b"] = {
        "fingerprint": pair["fingerprint"], "status": "accepted", "reason": "reviewed",
        "description": "A and B differ in their effects.",
        "evidence": [{"sourceId": "pdf", "filePages": [1], "section": "A and B"}],
    }
    assert ledger(rows, policy)["candidates"][0]["review"]["description"] == (
        "A and B differ in their effects."
    )
    item = ledger(rows, policy)["items"][0]
    policy["itemReviews"]["a"] = {
        "fingerprint": item["reviewFingerprint"], "status": "reviewed-with-comparisons",
        "reason": "reviewed",
    }
    assert ledger(rows, policy)["items"][0]["status"] == "reviewed-with-comparisons"
    rows[1] = entry("b", "equipment", "B", {"fact": 3}, layer="semantic")
    report = ledger(rows, policy)
    assert report["candidateCounts"] == {"stale": 1}
    assert report["items"][0]["status"] == "stale"


def test_reversed_duplicate_rejected():
    rows, policy = fixture()
    policy["candidates"].append({"facet": "other", "endpoints": ["a", "b"]})
    with pytest.raises(ValueError, match="Duplicate unordered"):
        ledger(rows, policy)


def test_missing_endpoint_and_orphans_are_visible():
    rows, policy = fixture()
    policy["pairReviews"]["x|y"] = {}
    policy["itemReviews"]["x"] = {}
    report = ledger(rows[:1], policy)
    assert report["candidateCounts"] == {"missing-endpoint": 1}
    assert report["orphanItemReviews"] == ["x"]
    assert report["orphanPairReviews"] == ["x|y"]


def test_unresolved_pair_prevents_item_completion():
    rows, policy = fixture()
    item = ledger(rows, policy)["items"][0]
    policy["itemReviews"]["a"] = {
        "fingerprint": item["reviewFingerprint"], "status": "reviewed-no-comparison",
        "reason": "premature",
    }
    assert ledger(rows, policy)["items"][0]["status"] == "stale"


def test_missing_optional_facts_are_not_invented():
    assert discovery_hints({"facts": None, "related_records": None}) == {
        "category": None, "scope": None, "relatedSemanticIds": [],
        "variantInheritance": None,
    }


def test_source_evidence_keeps_collection_specific_pin():
    body = {
        "collection": {"id": "core"},
        "citations": [{"source_id": "pdf", "page": 42}],
        "supplements": [{
            "collection": {"id": "faq"},
            "citations": [{"source_id": "pdf", "page": 2}],
        }],
    }
    pins = {("core", "pdf"): ["1", "hash", "en"]}
    assert [citation["sourcePin"] for citation in source_evidence(body, pins)] == [
        ["1", "hash", "en"], None,
    ]


def test_accepted_comparison_requires_description_and_evidence():
    rows, policy = fixture()
    pair = ledger(rows, policy)["candidates"][0]
    review = {"fingerprint": pair["fingerprint"], "status": "accepted", "reason": "reviewed"}
    policy["pairReviews"]["a|b"] = review
    with pytest.raises(ValueError, match="requires a description"):
        ledger(rows, policy)
    review["description"] = "Comparison"
    with pytest.raises(ValueError, match="requires source evidence"):
        ledger(rows, policy)
    review["evidence"] = [{"sourceId": "pdf", "filePages": [0], "section": "Rules"}]
    with pytest.raises(ValueError, match="Invalid comparison source locator"):
        ledger(rows, policy)


@pytest.fixture
def normalized_preparation(monkeypatch, tmp_path):
    from tools.testing import prepare_source_audit as preparation

    generation = "a" * 64
    archive_digest = "b" * 64
    metadata_digest = "c" * 64
    record = {"manifest": {"source": {
        "archiveName": "army.zip", "archiveSha256": archive_digest,
        "metadataName": "metadata.json", "metadataSha256": metadata_digest,
    }}}
    monkeypatch.setattr(preparation, "validate_set_provenance",
                        lambda *_: {"armyExportPairSha256": generation})
    monkeypatch.setattr(preparation.Database, "validate", lambda _: None)
    monkeypatch.setattr(preparation, "_metadata",
                        lambda _: {preparation.BUILD_PROVENANCE_KEY: record})
    monkeypatch.setattr(preparation, "validate_build_record", lambda value, _: value)
    monkeypatch.setattr(preparation, "verify_pinned_army_build_source", lambda *_: None)
    monkeypatch.setattr(preparation, "file_sha256", lambda _: archive_digest)
    monkeypatch.setattr(preparation, "discover_metadata", lambda *_, **__: {
        "sourceFile": "metadata.json", "sourceSha256": metadata_digest,
    })

    def build(args, provenance):
        assert provenance is record
        assert args.no_verify is False
        (args.output_dir / "normalized.json").write_bytes(b"verified source")
        return 0

    monkeypatch.setattr(preparation, "_build_army", build)
    monkeypatch.setattr(preparation, "verified_normalized_generation",
                        lambda *_: generation)
    return preparation, tmp_path / "local/research/normalized.json", generation


def test_normalized_preparation_reuses_recorded_generation(normalized_preparation, tmp_path):
    preparation, output, generation = normalized_preparation
    assert preparation.prepare_normalized(output, tmp_path) == generation
    assert output.read_bytes() == b"verified source"
    with pytest.raises(ValueError, match="already exists"):
        preparation.prepare_normalized(output, tmp_path)
    assert output.read_bytes() == b"verified source"


@pytest.mark.parametrize("failure", ["archive", "metadata", "generation"])
def test_normalized_preparation_rejects_mismatch(
    normalized_preparation, tmp_path, monkeypatch, failure,
):
    preparation, output, _ = normalized_preparation
    if failure == "archive":
        monkeypatch.setattr(preparation, "file_sha256", lambda _: "d" * 64)
    elif failure == "metadata":
        monkeypatch.setattr(preparation, "discover_metadata", lambda *_, **__: None)
    else:
        monkeypatch.setattr(preparation, "verified_normalized_generation", lambda *_: "d" * 64)
    with pytest.raises(ValueError, match="published"):
        preparation.prepare_normalized(output, tmp_path)
    assert not output.exists()


def test_accepted_comparison_supports_pinned_archive_members():
    rows, policy = fixture()
    pair = ledger(rows, policy)["candidates"][0]
    policy["pairReviews"]["a|b"] = {
        "fingerprint": pair["fingerprint"], "status": "accepted", "reason": "reviewed",
        "description": "Comparison based on structured records.",
        "evidence": [
            {"sourceId": "army", "archiveSha256": "a" * 64,
             "member": "101-panoceania.json", "jsonPointers": ["/units/0", "/filters/type"],
             "section": "Profiles"},
            {"sourceId": "pdf", "filePages": [8], "section": "Rules"},
        ],
    }
    assert ledger(rows, policy)["candidateCounts"] == {"accepted": 1}


@pytest.mark.parametrize("changes", [
    {"archiveSha256": ""},
    {"archiveSha256": "G" * 64},
    {"member": "../metadata.json"},
    {"member": "/metadata.json"},
    {"member": "C:\\metadata.json"},
    {"member": "metadata.txt"},
    {"jsonPointers": []},
    {"jsonPointers": ["units/0"]},
    {"jsonPointers": ["/units/~2"]},
    {"jsonPointers": [0]},
    {"filePages": [1]},
])
def test_invalid_archive_locator_is_rejected(changes):
    rows, policy = fixture()
    pair = ledger(rows, policy)["candidates"][0]
    policy["pairReviews"]["a|b"] = {
        "fingerprint": pair["fingerprint"], "status": "accepted", "reason": "reviewed",
        "description": "Comparison",
        "evidence": [{
            "sourceId": "army", "archiveSha256": "a" * 64,
            "member": "metadata.json", "jsonPointers": ["/factions/0"],
            "section": "Factions", **changes,
        }],
    }
    with pytest.raises(ValueError, match="Invalid comparison source locator"):
        ledger(rows, policy)


def applicability_fixture():
    rows = [
        entry("semantic:skill:a", "skills", "A", {"fact": 1}, layer="semantic"),
        entry("semantic:equipment:b", "equipment", "B", {"fact": 2}, layer="semantic"),
        entry("catalog:skills:a", "skills", "A", {"variant": 1},
              layer="catalog", semanticIds=["skill:a"]),
        entry("catalog:skills:a-variant", "skills", "A Variant", {"variant": 2},
              layer="catalog", semanticIds=["skill:a"]),
        entry("catalog:skills:unmapped", "skills", "Unmapped", {},
              layer="catalog", semanticIds=[]),
    ]
    pair_id = "semantic:equipment:b|semantic:skill:a"
    policy = {
        "formatVersion": 1,
        "candidates": [{"facet": "test", "endpoints": pair_id.split("|")}],
        "itemReviews": {}, "pairReviews": {}, "applicabilityReviews": {},
    }
    pair = ledger(rows, policy)["candidates"][0]
    policy["pairReviews"][pair_id] = {
        "fingerprint": pair["fingerprint"], "status": "accepted", "reason": "reviewed",
        "description": "A and B differ in their effects.",
        "evidence": [{"sourceId": "pdf", "filePages": [1], "section": "A and B"}],
    }
    return rows, policy, pair_id


def item_by_id(report, item_id):
    return next(item for item in report["items"] if item["id"] == item_id)


def applicability_by_id(report, item_id):
    return next(a for a in report["applicability"] if a["itemId"] == item_id)


def review_applicability(rows, policy, item_id, pair_id, status):
    candidate = applicability_by_id(ledger(rows, policy), item_id)
    policy["applicabilityReviews"][item_id] = {
        pair_id: {
            "status": status, "fingerprint": candidate["fingerprint"],
            "reason": "Reviewed exact catalog variant against canonical comparison",
        },
    }


def review_item(rows, policy, item_id, status):
    item = item_by_id(ledger(rows, policy), item_id)
    policy["itemReviews"][item_id] = {
        "status": status, "fingerprint": item["reviewFingerprint"], "reason": "reviewed",
    }


def test_applicability_requires_explicit_variant_and_item_reviews():
    rows, policy, pair_id = applicability_fixture()
    item_id = "catalog:skills:a"
    report = ledger(rows, policy)
    assert report == ledger(list(reversed(rows)), policy)
    assert report["applicabilityCounts"] == {"pending": 2}
    assert item_by_id(report, item_id)["applicableComparisonIds"] == []
    assert item_by_id(report, "catalog:skills:unmapped")["status"] == "pending"
    review_item(rows, policy, item_id, "reviewed-no-comparison")
    assert item_by_id(ledger(rows, policy), item_id)["status"] == "stale"
    review_applicability(rows, policy, item_id, pair_id, "applicable")
    assert item_by_id(ledger(rows, policy), item_id)["status"] == "stale"
    review_item(rows, policy, item_id, "reviewed-with-comparisons")
    report = ledger(rows, policy)
    item = item_by_id(report, item_id)
    assert item["status"] == "reviewed-with-comparisons"
    assert item["candidateIds"] == []
    assert item["applicableComparisonIds"] == [pair_id]
    assert report["candidateCounts"] == {"accepted": 1}
    assert report["applicabilityCounts"] == {"applicable": 1, "pending": 1}
    sibling = item_by_id(report, "catalog:skills:a-variant")
    assert sibling["status"] == "pending"
    assert sibling["applicableComparisonIds"] == []


@pytest.mark.parametrize("decision, expected", [
    ("not-applicable", "reviewed-no-comparison"),
    ("blocked", "stale"),
])
def test_applicability_exclusion_and_blocking(decision, expected):
    rows, policy, pair_id = applicability_fixture()
    item_id = "catalog:skills:a"
    review_applicability(rows, policy, item_id, pair_id, decision)
    review_item(rows, policy, item_id, "reviewed-no-comparison")
    report = ledger(rows, policy)
    assert item_by_id(report, item_id)["status"] == expected
    assert item_by_id(report, item_id)["applicableComparisonIds"] == []


@pytest.mark.parametrize("change, expected", [
    ("variant", "stale"),
    ("comparison-description", "stale"),
    ("endpoint-evidence", "comparison-unavailable"),
    ("mapping", "mapping-mismatch"),
    ("pair-removed", "missing-comparison"),
    ("pair-rejected", "comparison-unavailable"),
])
def test_applicability_reopens_on_changed_evidence(change, expected):
    rows, policy, pair_id = applicability_fixture()
    item_id = "catalog:skills:a"
    review_applicability(rows, policy, item_id, pair_id, "applicable")
    review_item(rows, policy, item_id, "reviewed-with-comparisons")
    if change == "variant":
        rows[2] = entry(item_id, "skills", "A", {"variant": 99},
                        layer="catalog", semanticIds=["skill:a"])
    elif change == "comparison-description":
        policy["pairReviews"][pair_id]["description"] = "Revised comparison."
    elif change == "endpoint-evidence":
        rows[0] = entry("semantic:skill:a", "skills", "A", {"fact": 3}, layer="semantic")
    elif change == "mapping":
        rows[2]["semanticIds"] = []
    elif change == "pair-removed":
        policy["candidates"] = []
        policy["pairReviews"] = {}
    elif change == "pair-rejected":
        policy["pairReviews"][pair_id]["status"] = "rejected"
    report = ledger(rows, policy)
    assert applicability_by_id(report, item_id)["status"] == expected
    assert item_by_id(report, item_id)["status"] == "stale"
    assert item_by_id(report, item_id)["applicableComparisonIds"] == []


def test_new_canonical_pair_reopens_catalog_item():
    rows, policy, pair_id = applicability_fixture()
    item_id = "catalog:skills:a"
    review_applicability(rows, policy, item_id, pair_id, "applicable")
    review_item(rows, policy, item_id, "reviewed-with-comparisons")
    rows.append(entry("semantic:skill:c", "skills", "C", {}, layer="semantic"))
    policy["candidates"].append({
        "facet": "another", "endpoints": ["semantic:skill:a", "semantic:skill:c"],
    })
    report = ledger(rows, policy)
    assert item_by_id(report, item_id)["status"] == "stale"
    assert report["applicabilityCounts"] == {
        "applicable": 1, "comparison-unavailable": 2, "pending": 1,
    }


def test_applicability_orphans_and_unmapped_pair_are_visible():
    rows, policy, pair_id = applicability_fixture()
    item_id = "catalog:skills:a"
    review_applicability(rows, policy, item_id, pair_id, "applicable")
    decision = policy["applicabilityReviews"][item_id][pair_id]
    policy["applicabilityReviews"]["catalog:skills:unmapped"] = {pair_id: decision}
    policy["applicabilityReviews"]["semantic:skill:a"] = {pair_id: decision}
    rows.pop(2)
    report = ledger(rows, policy)
    assert report["orphanApplicabilityReviews"] == [
        {"itemId": item_id, "comparisonId": pair_id},
        {"itemId": "semantic:skill:a", "comparisonId": pair_id},
    ]
    assert applicability_by_id(report, "catalog:skills:unmapped")["status"] == (
        "mapping-mismatch"
    )


def test_applicability_requires_valid_reason_and_status():
    rows, policy, pair_id = applicability_fixture()
    policy["applicabilityReviews"]["catalog:skills:a"] = {
        pair_id: {"status": "applicable", "reason": " "},
    }
    with pytest.raises(ValueError, match="Invalid applicability decision"):
        ledger(rows, policy)


def test_missing_canonical_endpoint_prevents_catalog_completion():
    rows, policy, _ = applicability_fixture()
    rows.pop(1)
    item_id = "catalog:skills:a"
    report = ledger(rows, policy)
    assert report["candidateCounts"] == {"missing-endpoint": 1}
    assert applicability_by_id(report, item_id)["status"] == "comparison-unavailable"
    review_item(rows, policy, item_id, "reviewed-no-comparison")
    assert item_by_id(ledger(rows, policy), item_id)["status"] == "stale"


def test_rejected_canonical_pair_does_not_require_new_applicability_review():
    rows, policy, pair_id = applicability_fixture()
    policy["pairReviews"][pair_id]["status"] = "rejected"
    report = ledger(rows, policy)
    assert report["applicability"] == []
    item_id = "catalog:skills:a"
    review_item(rows, policy, item_id, "reviewed-no-comparison")
    assert item_by_id(ledger(rows, policy), item_id)["status"] == "reviewed-no-comparison"


def test_applicability_does_not_propagate_scoped_or_expansion_comparisons():
    rows, policy, _ = applicability_fixture()
    scoped_id = "scoped:scenario:x:skill:b"
    rows.extend([
        entry(scoped_id, "skills", "Scoped B", {}, layer="supporting"),
        entry("search:unit", "Unit", "Unit", {}, layer="expansion", semanticIds=["skill:a"]),
    ])
    policy["candidates"].append({
        "facet": "scoped", "endpoints": [scoped_id, "semantic:skill:a"],
    })
    report = ledger(rows, policy)
    assert report["applicabilityCounts"] == {"pending": 2}
    assert "applicabilityComparisonIds" not in item_by_id(report, "search:unit")


def test_equipment_variant_mappings_preserve_active_and_reference_only_records():
    def record(slug, kind="equipment", inheritance="source"):
        return {
            "id": f"{kind}:{slug}", "kind": kind,
            "variant_semantics": {"inheritance": inheritance},
        }

    active = record("tinbot-firewall")
    reference = record("tinbot-neurocinetics")
    detail = {
        "variants": [
            {"item_id": 169, "rules": [active, record("tinbot", inheritance="family")]},
            {"item_id": 169, "rules": [active]},
            {"item_id": "unmapped", "rules": [record("unmapped")]},
            {"item_id": 1, "rules": [record("discover", kind="skill")]},
        ],
        "reference_only_variants": [active, reference, record("tinbot", inheritance="family")],
    }
    assert equipment_variant_mappings(detail) == {
        "sourceVariantSemanticIds": ["equipment:tinbot-firewall"],
        "referenceOnlyVariantSemanticIds": ["equipment:tinbot-neurocinetics"],
    }
    assert equipment_variant_mappings({}) == {
        "sourceVariantSemanticIds": [], "referenceOnlyVariantSemanticIds": [],
    }


def test_equipment_family_variant_mapping_requires_applicability_review():
    rows, policy, pair_id = applicability_fixture()
    item_id = "catalog:equipment:family"
    rows.append(entry(
        item_id, "equipment", "Family", {"variants": ["equipment:b"]},
        layer="catalog", semanticIds=["equipment:family", "equipment:b"],
    ))
    report = ledger(rows, policy)
    assert item_by_id(report, item_id)["applicabilityComparisonIds"] == [pair_id]
    review_applicability(rows, policy, item_id, pair_id, "applicable")
