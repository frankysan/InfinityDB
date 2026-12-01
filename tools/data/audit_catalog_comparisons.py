"""Inventory selected catalog publications and generate a non-runtime comparison ledger."""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sqlite3
from collections import Counter, defaultdict
from contextlib import closing
from pathlib import Path
from typing import Any
from urllib.parse import quote

from infinity_db.build_provenance import canonical_bytes
from infinity_db.catalog_projection import CatalogProjection
from infinity_db.catalog_rules import CatalogRules
from infinity_db.database.repository import Database
from infinity_db.database_set import (
    DEFAULT_DATABASE_DIRECTORY,
    SEASON_DATABASE_SOURCES,
    validate_database_set,
)
from infinity_db.domain_references import public_slug_for_reference
from infinity_db.publication_registry import PublicationRegistry
from infinity_db.rules_database import RulesDatabase
from infinity_db.scenario_catalog import ScenarioCatalog
from tools.research.report_output import require_new_audit_outputs, write_audit_text_or_exit

POLICY = Path("data/curated/catalog-comparisons/reviews.json")
ITEM_DECISIONS = frozenset({"reviewed-with-comparisons", "reviewed-no-comparison", "blocked"})
PAIR_DECISIONS = frozenset({"accepted", "rejected", "blocked"})
APPLICABILITY_DECISIONS = frozenset({"applicable", "not-applicable", "blocked"})


def digest(value: Any) -> str:
    return hashlib.sha256(canonical_bytes(value)).hexdigest()


def entry(
    identity: str, domain: str, name: str, evidence: Any, **metadata: Any,
) -> dict[str, Any]:
    return {
        "id": identity, "domain": domain, "name": name,
        "fingerprint": digest(evidence), **metadata,
    }


def unique_entries(rows: list[dict[str, Any]]) -> dict[str, dict[str, Any]]:
    result = {}
    for row in rows:
        key = row["id"]
        if key in result:
            raise ValueError(f"Duplicate inventory identity: {key}")
        result[key] = row
    return dict(sorted(result.items()))


def _without_usage(value: Any) -> Any:
    if isinstance(value, dict):
        return {
            k: _without_usage(v) for k, v in value.items()
            if k not in {"units", "use_count"}
        }
    if isinstance(value, list):
        return [_without_usage(v) for v in value]
    return value


def source_evidence(
    body: dict[str, Any], pins: dict[tuple[str, str], list[Any]],
) -> list[dict[str, Any]]:
    """Retain the source identity and locator of each cited contribution."""
    citations = []
    for contribution in [body, *body.get("supplements", [])]:
        collection = contribution.get("collection", {}).get("id")
        for citation in contribution.get("citations", []):
            citations.append({
                **citation, "collection": collection,
                "sourcePin": pins.get((collection, citation.get("source_id"))),
            })
    return citations


def discovery_hints(body: dict[str, Any]) -> dict[str, Any]:
    """Expose existing source facets as hints, not accepted comparisons."""
    return {
        "category": (body.get("facts") or {}).get("category"),
        "scope": body.get("scope"),
        "relatedSemanticIds": sorted(set(body.get("related_records") or [])),
        "variantInheritance": (body.get("variant_semantics") or {}).get("inheritance"),
    }


def equipment_variant_mappings(detail: dict[str, Any]) -> dict[str, list[str]]:
    """Keep the exact source variants and reference-only definitions on a family page."""
    def is_source_equipment(record: dict[str, Any]) -> bool:
        return (
            record.get("kind") == "equipment"
            and (record.get("variant_semantics") or {}).get("inheritance") == "source"
        )

    active = {
        record["id"]
        for variant in detail.get("variants", [])
        if type(variant.get("item_id")) is int
        for record in variant.get("rules", [])
        if is_source_equipment(record)
    }
    reference_only = {
        record["id"]
        for record in detail.get("reference_only_variants", [])
        if is_source_equipment(record)
    } - active
    return {
        "sourceVariantSemanticIds": sorted(active),
        "referenceOnlyVariantSemanticIds": sorted(reference_only),
    }


def inventory(directory: Path, publication: dict[str, Any]) -> list[dict[str, Any]]:
    """Read the selected validated projections, retaining public and semantic identities."""
    army = Database(directory / "army.db")
    rules = RulesDatabase(directory / "rules_n5.db", immutable_snapshot=True)
    projection = CatalogProjection(rules.path)
    catalog_rules = CatalogRules(rules, database=army)
    registry = PublicationRegistry(rules, {
        season: directory / filename
        for season, (filename, _) in SEASON_DATABASE_SOURCES.items()
    })
    glossary = projection.reference_page("glossary")
    by_href: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for item in glossary:
        by_href[item["href"]].append(item)

    rows = []
    with closing(sqlite3.connect(rules.path.resolve().as_uri() + "?mode=ro", uri=True)) as db:
        core = {
            record_id: json.loads(body)
            for record_id, body in db.execute(
                "SELECT record_id,body FROM composed_rule_records "
                "WHERE scenario_id='' ORDER BY record_id"
            )
        }
        source_pins = {
            (collection, source): [version, sha, language]
            for collection, source, version, sha, language in db.execute(
                "SELECT collection_id,id,version,sha256,language FROM sources "
                "ORDER BY collection_id,id"
            )
        }
        faq_pin = digest([
            [body, source_evidence(body, source_pins)]
            for body in core.values() if body["kind"] == "faq-ruling"
        ])
        for item in glossary:
            record_id = item["id"]
            body = core.get(record_id)
            citations = source_evidence(body, source_pins) if body else item.get("citations", [])
            fallback = publication["sha256"]["rules_n5.db"] if body is None else None
            rows.append(entry(
                f"semantic:{record_id}", item["domain_slug"], item["name"],
                [item, body, citations, faq_pin, fallback],
                layer="semantic", href=item["href"], semanticId=record_id,
                embedded=item["embedded"], citations=citations,
                hints=discovery_hints(body) if body else {},
            ))
        glossary_ids = {item["id"] for item in glossary}
        for record_id, body in core.items():
            if record_id in glossary_ids or body["kind"] in {"faq-ruling", "declaration-category"}:
                continue
            rows.append(entry(
                f"semantic:{record_id}", body["kind"], body["name"],
                [body, source_evidence(body, source_pins), faq_pin],
                layer="supporting", semanticId=record_id,
                citations=source_evidence(body, source_pins), hints=discovery_hints(body),
            ))
        # Scoped records are separate evidence, not aliases of the unscoped identity.
        for record_id, scenario_id, raw in db.execute(
            "SELECT record_id,scenario_id,body FROM composed_rule_records "
            "WHERE scenario_id<>'' ORDER BY record_id,scenario_id"
        ):
            body = json.loads(raw)
            rows.append(entry(
                f"scoped:{scenario_id}:{record_id}", body["kind"], body["name"],
                [body, source_evidence(body, source_pins), faq_pin],
                layer="supporting", semanticId=record_id, scope=scenario_id,
                citations=source_evidence(body, source_pins), hints=discovery_hints(body),
            ))

        catalog_hrefs = set()
        for domain, view in (("skills", "public"), ("equipment", "public"), ("weapons", "army")):
            for item in projection.summary(domain, view):
                slug = item.get("slug") or public_slug_for_reference(army, domain, item["id"])
                if not slug:
                    # Preserve a missing public destination without inventing one.
                    rows.append(entry(
                        f"unresolved:{domain}:{item['id']}", domain, item["name"], item,
                        layer="unresolved",
                    ))
                    continue
                href = f"/{domain}/{quote(str(slug), safe='')}"
                catalog_hrefs.add(href)
                matches = by_href.get(href, [])
                semantic_ids = sorted({match["id"] for match in matches})
                detail = None
                if type(item["id"]) is int:
                    detail = projection.detail(domain, item["id"], expand_usage=False)
                variant_mappings = {}
                if domain == "equipment" and detail is not None:
                    variant_mappings = equipment_variant_mappings(
                        catalog_rules.enrich_catalog_item(domain, {**detail, "slug": slug})
                    )
                variant_ids = sorted({
                    sid for ids in variant_mappings.values() for sid in ids
                })
                # Source changes for profiles without a complete curated definition
                # conservatively reopen review against the pinned Army publication.
                army_pin = publication["sha256"]["army.db"] if domain == "weapons" else None
                evidence = [
                    _without_usage(item), _without_usage(detail),
                    [[match, core.get(match["id"]),
                      source_evidence(core.get(match["id"], {}), source_pins)]
                     for match in matches],
                    army_pin, faq_pin, publication["sha256"] if not matches else None,
                ]
                if variant_ids:
                    # Preserve the exact variant definitions and their source pins;
                    # do not change unrelated family fingerprints.
                    evidence.append([
                        variant_mappings,
                        [[sid, core[sid], source_evidence(core[sid], source_pins)]
                         for sid in variant_ids],
                    ])
                    semantic_ids = sorted(set(semantic_ids) | set(variant_ids))
                rows.append(entry(
                    f"catalog:{domain}:{slug}", domain, item["name"], evidence,
                    layer="catalog", href=href, semanticIds=semantic_ids,
                    **(variant_mappings if variant_ids else {}),
                ))

        seen_search: set[str] = set()
        for (raw,) in db.execute("SELECT result FROM search_index ORDER BY position"):
            item = json.loads(raw)
            href = item["href"]
            if href in catalog_hrefs and not item.get("share_state"):
                continue
            if href.startswith("/glossary#") or any(
                match["name"] == item["name"] for match in by_href.get(href, [])
            ):
                continue
            # Search projections include scoped Armies/Fireteams, and Units;
            # keep those in a separate expansion layer, not the rules denominator.
            expansion = item["domain"] in {"Army", "Unit", "Fireteam chart"}
            scope = item.get("share_state")
            # Contextual search results can share a destination while naming
            # different concepts. Preserve distinct occurrences, and collapse
            # only identical published result payloads.
            key = digest(item)
            if key in seen_search:
                continue
            seen_search.add(key)
            pin = publication["sha256"]["army.db"] if expansion else publication["sha256"]
            evidence = [item, pin]
            rows.append(entry(
                f"search:{key}", item["domain"], item["name"], evidence,
                layer="expansion" if expansion else "catalog", href=href,
                **({"shareState": scope} if scope else {}),
            ))

    scenarios = ScenarioCatalog(rules, registry)
    for season in (None, *SEASON_DATABASE_SOURCES):
        for item in scenarios.list_scenarios(collection=season):
            scope = item["publication"]
            collection, revision = scope["collection_id"], scope["revision"]
            rows.append(entry(
                f"scenario:{collection}@{revision}:{item['slug']}", "scenarios", item["name"],
                [item, publication["sha256"]], layer="scenario",
                scope={"collection": collection, "revision": revision},
                slug=item["slug"],
            ))
    return list(unique_entries(rows).values())


def _decision_status(
    decision: dict[str, Any] | None, fingerprint: str, allowed: frozenset[str],
) -> str:
    if decision is None:
        return "pending"
    if decision["status"] not in allowed or not str(decision.get("reason", "")).strip():
        raise ValueError(f"Invalid review decision: {decision}")
    if decision.get("fingerprint") != fingerprint:
        return "stale"
    return str(decision["status"])


def validate_pair_review(review: dict[str, Any]) -> None:
    """An accepted editorial comparison requires explicit prose and source locators."""
    if review.get("status") != "accepted":
        return
    if not isinstance(review.get("description"), str) or not review["description"].strip():
        raise ValueError("Accepted comparison requires a description")
    evidence = review.get("evidence")
    if not isinstance(evidence, list) or not evidence:
        raise ValueError("Accepted comparison requires source evidence")
    for citation in evidence:
        if (
            not isinstance(citation, dict)
            or not isinstance(citation.get("sourceId"), str)
            or not citation["sourceId"].strip()
            or not isinstance(citation.get("section"), str)
            or not citation["section"].strip()
        ):
            raise ValueError("Invalid comparison source locator")
        archive_fields = {"archiveSha256", "member", "jsonPointers"}
        if archive_fields & citation.keys():
            sha = citation.get("archiveSha256")
            member = citation.get("member")
            pointers = citation.get("jsonPointers")
            if (
                "filePages" in citation
                or not isinstance(sha, str)
                or re.fullmatch(r"[0-9a-f]{64}", sha) is None
                or not isinstance(member, str)
                or not member.endswith(".json")
                or any(char in member for char in "\\:")
                or any(part in {"", ".", ".."} for part in member.split("/"))
                or not isinstance(pointers, list)
                or not pointers
                or any(
                    not isinstance(pointer, str)
                    or not pointer.startswith("/")
                    or re.search(r"~(?![01])", pointer) is not None
                    for pointer in pointers
                )
            ):
                raise ValueError("Invalid comparison source locator")
        elif (
            not isinstance(citation.get("filePages"), list)
            or not citation["filePages"]
            or any(type(page) is not int or page < 1 for page in citation["filePages"])
        ):
            raise ValueError("Invalid comparison source locator")


def comparison_applicability(
    indexed: dict[str, dict[str, Any]],
    candidates: list[dict[str, Any]],
    reviews: dict[str, Any],
) -> tuple[dict[str, list[dict[str, Any]]], list[dict[str, str]]]:
    """Discover mapped canonical pairs, requiring a separate catalog decision."""
    canonical = {
        candidate["id"]: candidate for candidate in candidates
        if all(
            endpoint.startswith("semantic:")
            and (
                endpoint not in indexed
                or indexed[endpoint]["layer"] in {"semantic", "supporting"}
            )
            for endpoint in candidate["endpoints"]
        )
    }
    by_endpoint: dict[str, set[str]] = defaultdict(set)
    for pair_id, candidate in canonical.items():
        if candidate["status"] != "rejected":
            for endpoint in candidate["endpoints"]:
                by_endpoint[endpoint].add(pair_id)

    if not isinstance(reviews, dict):
        raise ValueError("Applicability reviews must be an object")
    for item_id, decisions in reviews.items():
        if not isinstance(decisions, dict):
            raise ValueError(f"Invalid applicability reviews for {item_id}")
        for pair_id, decision in decisions.items():
            if (
                not isinstance(decision, dict)
                or decision.get("status") not in APPLICABILITY_DECISIONS
                or not isinstance(decision.get("reason"), str)
                or not decision["reason"].strip()
            ):
                raise ValueError(f"Invalid applicability decision: {item_id}, {pair_id}")

    results = {}
    orphans = []
    for item_id, decisions in sorted(reviews.items()):
        if indexed.get(item_id, {}).get("layer") != "catalog":
            orphans.extend(
                {"itemId": item_id, "comparisonId": pair_id}
                for pair_id in sorted(decisions)
            )

    for item_id, row in indexed.items():
        if row["layer"] != "catalog":
            continue
        mapped = {f"semantic:{sid}" for sid in row.get("semanticIds", [])}
        decisions = reviews.get(item_id, {})
        pair_ids = set(decisions)
        for endpoint in mapped:
            pair_ids.update(by_endpoint.get(endpoint, ()))
        if not pair_ids:
            continue
        entries = []
        for pair_id in sorted(pair_ids):
            candidate = canonical.get(pair_id)
            matched = sorted(mapped.intersection(candidate["endpoints"])) if candidate else []
            fingerprint = digest([
                row["fingerprint"], matched, pair_id,
                [candidate["fingerprint"], candidate["status"], candidate.get("review")]
                if candidate else None,
            ])
            decision = decisions.get(pair_id)
            if candidate is None:
                status = "missing-comparison"
            elif not matched:
                status = "mapping-mismatch"
            elif candidate["status"] != "accepted":
                status = "comparison-unavailable"
            else:
                status = _decision_status(decision, fingerprint, APPLICABILITY_DECISIONS)
            entries.append({
                "itemId": item_id, "comparisonId": pair_id,
                "matchedEndpoints": matched, "fingerprint": fingerprint, "status": status,
                **({"review": decision} if decision is not None else {}),
            })
        results[item_id] = entries
    return results, orphans


def ledger(rows: list[dict[str, Any]], policy: dict[str, Any]) -> dict[str, Any]:
    if policy.get("formatVersion") != 1:
        raise ValueError("Unsupported comparison review policy")
    indexed = unique_entries(rows)
    item_reviews = policy["itemReviews"]
    pair_reviews = policy["pairReviews"]
    candidates = []
    seen: set[str] = set()
    for raw in policy["candidates"]:
        endpoints = sorted(raw["endpoints"])
        if len(endpoints) != 2 or endpoints[0] == endpoints[1]:
            raise ValueError("Comparison candidate must have two distinct endpoints")
        key = "|".join(endpoints)
        if key in seen:
            raise ValueError(f"Duplicate unordered comparison: {key}")
        seen.add(key)
        missing = [endpoint for endpoint in endpoints if endpoint not in indexed]
        fingerprint = digest([raw["facet"], [
            indexed[endpoint]["fingerprint"] for endpoint in endpoints if endpoint in indexed
        ]])
        review = pair_reviews.get(key)
        if review is not None:
            validate_pair_review(review)
        status = (
            "missing-endpoint" if missing else
            _decision_status(review, fingerprint, PAIR_DECISIONS)
        )
        candidates.append({
            "id": key, "endpoints": endpoints, "facet": raw["facet"],
            "fingerprint": fingerprint, "status": status, "missing": missing,
            **({"review": review} if review is not None else {}),
        })
    candidate_by_endpoint: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for candidate in candidates:
        for endpoint in candidate["endpoints"]:
            candidate_by_endpoint[endpoint].append(candidate)
    applicability, orphan_applicability = comparison_applicability(
        indexed, candidates, policy.get("applicabilityReviews", {}),
    )
    items = []
    for key, row in indexed.items():
        related = sorted(candidate_by_endpoint[key], key=lambda c: c["id"])
        coverage = applicability.get(key, [])
        fingerprint_inputs: list[Any] = [row["fingerprint"], [
            [c["id"], c["fingerprint"], c["status"]] for c in related
        ]]
        # Preserve existing fingerprints for items without applicability candidates.
        if coverage:
            fingerprint_inputs.append([
                [a["comparisonId"], a["fingerprint"], a["status"]] for a in coverage
            ])
        fingerprint = digest(fingerprint_inputs)
        applicable = [a["comparisonId"] for a in coverage if a["status"] == "applicable"]
        has_comparisons = bool(applicable) or any(c["status"] == "accepted" for c in related)
        status = _decision_status(item_reviews.get(key), fingerprint, ITEM_DECISIONS)
        if status.startswith("reviewed-") and (
            any(c["status"] not in {"accepted", "rejected"} for c in related)
            or any(a["status"] not in {"applicable", "not-applicable"} for a in coverage)
            or (status == "reviewed-with-comparisons") != has_comparisons
        ):
            status = "stale"
        items.append({
            **row, "reviewFingerprint": fingerprint, "status": status,
            "candidateIds": [c["id"] for c in related],
            **({
                "applicabilityComparisonIds": [a["comparisonId"] for a in coverage],
                "applicableComparisonIds": applicable,
            } if coverage else {}),
        })
    counts: dict[str, dict[str, int]] = {}
    for layer in sorted({item["layer"] for item in items}):
        counts[layer] = dict(sorted(Counter(
            item["status"] for item in items if item["layer"] == layer
        ).items()))
    return {
        "formatVersion": 1, "items": items, "candidates": sorted(candidates, key=lambda c: c["id"]),
        "counts": counts, "candidateCounts": dict(sorted(Counter(
            c["status"] for c in candidates
        ).items())),
        "applicability": [a for entries in applicability.values() for a in entries],
        "applicabilityCounts": dict(sorted(Counter(
            a["status"] for entries in applicability.values() for a in entries
        ).items())),
        "orphanApplicabilityReviews": orphan_applicability,
        "orphanItemReviews": sorted(set(item_reviews) - set(indexed)),
        "orphanPairReviews": sorted(set(pair_reviews) - seen),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--db-dir", type=Path, default=DEFAULT_DATABASE_DIRECTORY)
    parser.add_argument("--policy", type=Path, default=POLICY)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    require_new_audit_outputs(parser, args.output)
    publication = validate_database_set(args.db_dir, require_complete=True)
    report = ledger(
        inventory(args.db_dir, publication),
        json.loads(args.policy.read_text(encoding="utf-8")),
    )
    report["publicationSha256"] = publication["sha256"]
    report["policySha256"] = digest(json.loads(args.policy.read_text(encoding="utf-8")))
    write_audit_text_or_exit(
        parser, args.output, json.dumps(report, indent=2, ensure_ascii=False) + "\n",
    )
    print(json.dumps({
        "items": len(report["items"]), "counts": report["counts"],
        "candidateCounts": report["candidateCounts"],
        "applicabilityCounts": report["applicabilityCounts"],
        "orphanApplicabilityReviews": report["orphanApplicabilityReviews"],
        "domains": dict(sorted(Counter(
            row["domain"] for row in report["items"] if row["layer"] == "catalog"
        ).items())),
        "missingCandidates": [
            c["id"] for c in report["candidates"] if c["missing"]
        ],
    }, indent=2))


if __name__ == "__main__":
    main()
