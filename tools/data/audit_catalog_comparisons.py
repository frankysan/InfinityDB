"""Inventory selected catalog publications and generate a non-runtime comparison ledger."""
from __future__ import annotations

import argparse
import json
from collections import Counter
from pathlib import Path

from infinity_db.catalog_comparison_publication import (
    load_catalog_comparisons,
    project_comparisons,
)
from infinity_db.catalog_comparison_review import digest, inventory, ledger
from infinity_db.database_set import DEFAULT_DATABASE_DIRECTORY, validate_database_set
from tools.research.report_output import require_new_audit_outputs, write_audit_text_or_exit

POLICY = Path("data/curated/catalog-comparisons/reviews.json")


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
    expected = project_comparisons(report)
    embedded = load_catalog_comparisons(
        args.db_dir / "rules_n5.db", publication["sha256"],
    )
    publication_summary = {
        "pairs": len({row["id"] for rows in expected.values() for row in rows}),
        "pages": dict(sorted(Counter(href.split("/")[1] for href in expected).items())),
        "embeddedMatchesCurrentReview": embedded == expected,
    }
    print(json.dumps({
        "comparisonPublication": publication_summary,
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
