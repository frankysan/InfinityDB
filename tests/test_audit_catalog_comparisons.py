"""Comparison audit coverage must not imply accepted game relations."""
import pytest

from tools.data.audit_catalog_comparisons import discovery_hints, entry, ledger, source_evidence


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
