"""Publish only current, explicitly mapped and bidirectional catalog comparisons."""

from infinity_db.catalog_comparison_publication import project_comparisons


def _report():
    a, b = "semantic:skill:dodge", "semantic:skill:reset"
    left, right = "catalog:skills:dodge", "catalog:skills:reset"
    pair = f"{a}|{b}"
    return {
        "items": [
            {"id": a, "name": "Dodge"},
            {"id": b, "name": "Reset"},
            {"id": left, "domain": "skills", "name": "Dodge",
             "href": "/skills/dodge", "status": "reviewed-with-comparisons"},
            {"id": right, "domain": "skills", "name": "Reset",
             "href": "/skills/reset", "status": "reviewed-with-comparisons"},
        ],
        "candidates": [{
            "id": pair, "endpoints": [a, b], "status": "accepted",
            "review": {"description": "Reviewed difference.", "evidence": [{"sourceId": "pdf"}]},
        }],
        "applicability": [
            {"itemId": key, "comparisonId": pair, "matchedEndpoints": [endpoint],
             "status": "applicable"}
            for key, endpoint in ((left, a), (right, b))
        ],
    }


def test_projection_is_bidirectional_and_uses_reviewed_description():
    report = _report()
    result = project_comparisons(report)
    dodge = result["/skills/dodge"][0]
    reset = result["/skills/reset"][0]
    assert dodge["href"] == "/skills/reset"
    assert reset["href"] == "/skills/dodge"
    assert dodge["id"] == reset["id"]
    assert dodge["description"] == reset["description"] == "Reviewed difference."
    assert dodge["evidence"] == reset["evidence"] == [{"sourceId": "pdf"}]


def test_projection_rejects_stale_pairs_and_missing_applicability():
    report = _report()
    report["candidates"][0]["status"] = "stale"
    assert project_comparisons(report) == {}
    report = _report()
    report["applicability"][0]["status"] = "stale"
    assert project_comparisons(report) == {}
    report = _report()
    report["items"][2]["status"] = "stale"
    assert project_comparisons(report) == {}


def test_projection_does_not_guess_ambiguous_family_mapping():
    report = _report()
    alternate = {
        **report["items"][2], "id": "catalog:skills:alternate", "href": "/skills/alternate",
    }
    report["items"].append(alternate)
    report["applicability"].append({
        **report["applicability"][0], "itemId": alternate["id"],
    })
    assert project_comparisons(report) == {}


def test_direct_catalog_pair_requires_current_supported_endpoints():
    report = _report()
    report["candidates"][0]["endpoints"] = [
        "catalog:skills:dodge", "catalog:skills:reset",
    ]
    report["applicability"] = []
    assert len(project_comparisons(report)) == 2
    report["items"][3]["domain"] = "states"
    assert project_comparisons(report) == {}
