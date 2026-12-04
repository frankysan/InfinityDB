"""Publish the reviewed catalog comparisons as a Rules-owned projection."""

from __future__ import annotations

import json
import sqlite3
from collections import defaultdict
from contextlib import closing
from pathlib import Path
from typing import Any

from .build_provenance import canonical_bytes
from .rules_database import RULES_METADATA_TABLE
from .sqlite_determinism import normalize_sqlite_header, vacuum_deterministic_sqlite

PUBLIC_DOMAINS = frozenset({"skills", "weapons", "equipment"})
METADATA_KEY = "catalogComparisons"


def project_comparisons(report: dict[str, Any]) -> dict[str, list[dict[str, Any]]]:
    """Resolve both ends explicitly; withhold stale, ambiguous or unsupported pairs."""
    items = {item["id"]: item for item in report["items"]}
    catalog = {
        key: item for key, item in items.items()
        if key.startswith("catalog:")
        and item["domain"] in PUBLIC_DOMAINS
        and item["status"] == "reviewed-with-comparisons"
        and item.get("href", "").startswith(f"/{item['domain']}/")
    }
    mappings: dict[tuple[str, str], list[str]] = defaultdict(list)
    for decision in report["applicability"]:
        if (
            decision["status"] == "applicable"
            and decision["itemId"] in catalog
            and len(decision["matchedEndpoints"]) == 1
        ):
            mappings[
                (decision["comparisonId"], decision["matchedEndpoints"][0])
            ].append(decision["itemId"])

    result: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for pair in report["candidates"]:
        if pair["status"] != "accepted":
            continue
        endpoints = pair["endpoints"]
        if all(endpoint in catalog for endpoint in endpoints):
            resolved = endpoints
        elif all(endpoint.startswith("semantic:") for endpoint in endpoints):
            choices = [mappings.get((pair["id"], endpoint), []) for endpoint in endpoints]
            if any(len(matches) != 1 for matches in choices):
                continue
            resolved = [matches[0] for matches in choices]
        else:
            continue
        left, right = (catalog[key] for key in resolved)
        if left["href"] == right["href"]:
            continue
        review = pair["review"]
        for own, other, own_id, other_id in (
            (left, right, endpoints[0], endpoints[1]),
            (right, left, endpoints[1], endpoints[0]),
        ):
            result[own["href"]].append({
                "id": pair["id"],
                "name": items[other_id]["name"],
                "href": other["href"],
                "scope": items[own_id]["name"],
                "description": review["description"],
                "evidence": review["evidence"],
            })
    return {
        href: sorted(rows, key=lambda row: (row["name"].casefold(), row["id"]))
        for href, rows in sorted(result.items())
    }


def publish_catalog_comparisons(
    directory: Path, publication: dict[str, Any], policy_path: Path,
) -> dict[str, list[dict[str, Any]]]:
    """Build after all selected database projections have been finalized."""
    from .catalog_comparison_review import digest, inventory, ledger

    policy = json.loads(policy_path.read_text(encoding="utf-8"))
    report = ledger(inventory(directory, publication), policy)
    comparisons = project_comparisons(report)
    rules = directory / "rules_n5.db"
    with closing(sqlite3.connect(rules)) as db:
        with db:
            scope = {
                name: sha for name, sha in publication["sha256"].items()
                if name != rules.name
            }
            document = {
                "formatVersion": 1,
                "scope": scope,
                "policySha256": digest(policy),
                "items": comparisons,
            }
            db.execute(
                f"INSERT OR REPLACE INTO {RULES_METADATA_TABLE} (key,value) VALUES (?,?)",
                (METADATA_KEY, canonical_bytes(document).decode("utf-8")),
            )
        vacuum_deterministic_sqlite(db)
    normalize_sqlite_header(rules)
    return comparisons


def load_catalog_comparisons(
    rules: Path | None, fingerprints: dict[str, str],
) -> dict[str, list[dict[str, Any]]]:
    """Never use curation or external files while serving catalog pages."""
    if rules is None:
        return {}
    with closing(sqlite3.connect(rules.resolve().as_uri() + "?mode=ro", uri=True)) as db:
        row = db.execute(
            f"SELECT value FROM {RULES_METADATA_TABLE} WHERE key=?", (METADATA_KEY,),
        ).fetchone()
    if row is None:
        return {}
    document = json.loads(row[0])
    scope = {name: sha for name, sha in fingerprints.items() if name != rules.name}
    if document.get("formatVersion") != 1 or document.get("scope") != scope:
        return {}
    return document["items"]
