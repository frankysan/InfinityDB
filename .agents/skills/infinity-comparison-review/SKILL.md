---
name: infinity-comparison-review
description: "Maintain source-backed catalog comparisons after new or changed InfinityDB items, publication revisions or source updates. Review relevant new candidates and affected prior decisions without repeating the full research audit."
---

# Infinity comparison review

**Project domain:** Data processing

Use for incremental comparison maintenance and the systematic comparison backlog.
Follow the [incremental review contract](../../../data/curated/README.md#incremental-catalog-comparison-review).

1. Verify actual checkout and selected database set; read repository instructions.
   Use the [MCP workspace workflow](../infinity-mcp-workspace/SKILL.md) and
   [source reconciliation](../infinity-source-reconciliation/SKILL.md).
2. Generate a fresh audit and compare it to the last applicable accepted report.
   Retrieve bounded exact-ID ledger selections and relevant source evidence.
   Distinguish new items, real evidence changes, candidate changes and broad
   fingerprint invalidation. Do not auto-recertify stale reviews.
3. Select a coherent batch with the strongest new or changed comparison candidates.
   Search the relevant existing inventory, including reviewed-no-comparison items.
   Check both endpoint versions, reconcile the source evidence, add candidates
   and record pair decisions using audit-derived fingerprints.
4. Re-run the ledger, reconcile affected applicability and item decisions, then
   run the final full inventory audit. Verify persisted decisions, source locators,
   and the Git diff; commit only the validated scope.
5. Report new and changed items, accepted/rejected pairs, refreshed prior reviews,
   remaining gaps and blockers. Keep publication changes outside research-only
   batches unless separately requested.

If broad publication hashes invalidate unrelated evidence, follow the freshness
contract and outstanding backlog rather than re-reviewing the entire catalog.
