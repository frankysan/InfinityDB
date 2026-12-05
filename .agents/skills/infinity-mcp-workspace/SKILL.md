---
name: infinity-mcp-workspace
description: "Use connected mcp-lab workspace tools for InfinityDB development, validation, interactive browser investigation and source/artifact research."
---

# InfinityDB MCP workspace

**Project domain:** Project infrastructure

MCP is optional direct development access, not a separate source of truth or
a requirement for terminal-capable agents. The mcp-lab README,
BROWSER_AUTOMATION.md and SECURITY_RUNBOOK.md own tool contracts and limits.
Discover the actual client schemas; do not assume planned tools are available.
At a server update or capability reassessment, call `gateway_capabilities()`
when discovered. Check startup/current source and HEAD comparisons separately,
registered tools and effective features. Matching sampled source bytes are not
loaded-byte attestation; a registered tool is not proof of client discovery or
successful execution. Use `ping` if connectivity is uncertain.

## Development and validation

- Discover repositories with `list_workspace`; inspect branch, HEAD, status
  and applicable instructions. Use scoped file reads, search and Git diffs.
- Prefer `read_workspace_file(output_format="exact")` for unprefixed source
  anchors and current-byte SHA-256 pins, then `edit_workspace_files` for
  coherent coordinated replacements when discovered. Supply the inspected
  HEAD and current file hashes; anchors must occur exactly once in the
  original snapshot and must not overlap. Use a hash-pinned dry run for
  complex or uncertain batches, then apply the same request if still current.
  Review the actual Git diff and receipt; neither replaces focused tests.
  Use `replace_workspace_text` for an isolated change and reserve
  `apply_workspace_patch` for Git-generated diffs, new/deleted files or other
  unsupported operations. Do not hand-author unified diffs for routine edits.
  On refusal inspect the reported file/replacement coordinates, re-read only
  affected anchors and re-evaluate changed hashes before retrying.
- Run non-test canonical checks through `run_checks` or
  `run_checks_workspace`. For compatible focused local tests, prefer one
  `start_test_job(targets=[...])` invocation for 2–8 distinct tracked whole
  test files; use `target` for a single file or node. Keep separate jobs when
  independent outcomes, isolation, different options or workers are needed.
  Use `start_script_job` for custom test-bearing workloads and
  `start_development_job` for a supported named profile when appropriate;
  neither substitutes for required canonical checks. Recover existing jobs
  with `list_script_jobs` after disconnect rather than submitting duplicates.
- Use `start_database_build_job` for the integrated build and tracked
  project tools for specialized research and benchmarks. For local asynchronous
  scripts that already accept JSON object arguments, pass objects directly in
  `args`; retain the returned `script_input` identity when needed. Do not
  invent JSON parameters or change a script solely to use this feature.
  Review generated artifacts and provenance before staging.
- Use `list_workers`, explicit synchronization and expected-commit pinning
  for Linux validation. Keep worker and interactive checkouts distinct.
  Bounded worker file transfers target ignored local paths; use existing
  asset staging for large inputs.
- Follow [Git authorization](../../../AGENTS.md) for explicit staging,
  commits and fast-forward pushes; inspect terminal job results. Managed
  worktrees can isolate tasks without enabling mandatory coordination.
  Follow the [testing guide](../../../docs/testing.md) for validation.

### Development job output

Use `poll_script_job` with `output_mode="compact"` at offset zero for routine
local development checks when the current schema supports it. For known local
non-receipt pytest/unittest jobs, use `wait_seconds=10` instead of repeatedly
polling immediately; use ordinary polling for other jobs. A bounded wait can
return a running status and does not cancel the underlying job. Read terminal
status, exit code, retained selectors and structured `test_outcome` counts,
duration and availability; inspect raw output when metadata is missing or
inconsistent. RTK/native compaction may fall back to raw. Compression is not
additional test evidence.
Use `output_mode="raw", offset=0` and follow `next_offset` for original output
when diagnosing failures, investigating timings, verifying detailed results or
collecting acceptance evidence. Recover the same job; do not rerun it merely to
retrieve logs. For running jobs and raw continuations, preserve the existing
cursor contract. Do not change server-wide automatic compression settings or
assume compression applies to remote, generic script or receipt-bearing jobs.

## Interactive browser investigation

When the configured origin policy permits, use actual browser observations
for exploratory testing and visual iteration, not instead of tracked tests.

1. Open an isolated session at an approved HTTPS destination with a
   representative viewport. Query exact roles, labels or CSS selectors.
   Computed styles, geometry and hit observations help diagnose spacing,
   clipping, overlapping labels and layout differences.
2. Exercise clicks, checks (including supported ARIA controls), native
   selects, field input and dragging. Read field values and assert resulting
   state with waits. Batch known sequences; recover partial results and
   inspect state after failure before retrying mutations.
3. Resize to representative desktop/mobile widths. Exercise filters, history
   disclosures, reference navigation, faction themes and scenario maps.
   Capture viewport, region or bounded full-page PNGs. Retrieve saved inline
   previews and compare hash-verified captures at equal dimensions under
   controlled content, theme and viewport. Pixel differences locate changes;
   they do not determine correctness or accessibility.
4. Emulate print CSS and use guarded PDF capture for permitted pages.
   Read passive diagnostics when exposed for warning/error categories,
   failed requests and HTTP errors. Raw messages and URLs are omitted;
   absence of events does not prove health.
5. Record meaningful evidence (revision, page, state, viewport, results,
   capture IDs/hashes as appropriate), close sessions and translate stable
   regressions into focused tests.

The external browser accepts configured HTTPS origins, not arbitrary local
development URLs. Prefer managed Linux previews for exploratory testing of an
explicitly approved exact revision when `linux_preview_start` and
`linux_preview_action` are available; confirm the receipt, ownership and
revision, use the allowed actions and stop the session when finished. Do not
assume that external `browser_batch` or Windows source-preview browser access
is available on a Linux preview. Discover preview capabilities separately;
never treat preview startup as deployment or release acceptance. Do not bypass
denied origins, revision approval or print restrictions. Use the local browser
harness or authorized direct access for other builds. See
[browser acceptance](../infinity-browser-acceptance/SKILL.md).

## Source and artifact research

- Prefer exact-file `search_workspace` for known text evidence: batch literal
  terms in `queries`, request only necessary numbered context, and check
  `complete`, `truncated` and individual `text_truncated` indicators. Directory
  search remains useful for discovery. A clipped line is not a complete record.
- Prefer `select_workspace_json` for known JSON ledgers, normalized Unit indexes
  and Army snapshot members. Use exact JSON Pointers or exact type-sensitive
  scalar matches on arrays; project only needed fields and group related
  selectors from the same source. Prefer stable IDs to display names. For ZIPs,
  use the exact member path and retain both archive and member identity.
- Inspect every selector's status, unmatched value indices, missing fields and
  returned record Pointers; distinguish a missing field from an empty value and
  an unmatched name from an absent entity. Reuse an observed `expected_sha256`
  for subsequent reads of the same source revision; do not reuse Pointers across
  changed bytes without resolving them again. If a live artifact changes,
  refresh the relevant identity and recheck dependent observations.
- Stay within discovered limits; use targeted selections for investigation, not
  full-set or provenance validation. Fall back to the existing tracked readers
  for unsupported sources, oversized records, exhaustive checks or more complex
  selection semantics. Do not reconstruct a whole JSON file in chat merely to
  recover a few fields.

- Browse ZIP members and read relevant text without extracting everything.
  Use `read_workspace_pdf_pages` for text-only PDF research. Prefer
  `inspect_workspace_pdf_pages` for visual PDF research when discovered:
  request explicit 1-based file pages, reuse the observed source SHA-256,
  and inspect the actual native images using each row's content index.
  Use normalized displayed-page crops [left, top, right, bottom] for
  small diagram details and optional whole-page text when both forms of
  evidence are needed. Start with one or two complex pages at a suitable
  resolution; group up to the discovered page limit when useful. Check
  encoding, dimensions, source and rendered-image identities, and ordered
  per-page status; retry only failed or budget-omitted pages. Do not equate
  extracted text with visual evidence or a derived image with original PDF bytes.
  Preserve `tools.research.render_its_source_pages` for unsupported workloads,
  larger batches and retained research artifacts.
- Use native image inspection for permitted static images. Batch 2–4 preview
  images for comparisons; use hash-pinned exact mode when original bytes
  are necessary and within its limits. Distinguish source from derived preview
  identity, and retry only failed or budget-omitted rows.
  Avoid binary reconstruction and whole-file transfers for visual inspection.
- Use `verify_workspace_files` for up to 50 explicit files in a single call.
  Reuse complete observed hashes for unchanged inputs; reverify on suspected
  changes or at a required evidence gate. Retry only failed/incomplete entries.
  Hash equality is not semantic correctness.
- For ad hoc questions about standalone databases, use
  `inspect_workspace_sqlite` for schema and `query_workspace_sqlite` for a
  bounded SELECT pinned to the observed source SHA-256. Prefer exact table
  details, projected columns, grouped counts and bounded ordered samples over
  broad inventories. Check truncation and source identity. These tools do not
  replace complete-set validation, domain resolvers, normalized Army evidence
  or the tracked catalog comparison ledger. For repeated related queries or
  unsupported SQL/database formats, keep using existing tracked research tools.
- Render Markdown previews where useful and inspect the actual result.
  Preserve original sources, private evidence and artifact locations.
  Distinguish observed live behavior from authoritative source facts and
  curated interpretations. Do not publish captures or third-party assets
  implicitly.
- Follow [source reconciliation](../infinity-source-reconciliation/SKILL.md)
  and [Army data pipeline](../infinity-army-data-pipeline/SKILL.md).

## Capability gaps and feedback

The 2026-12-02 authenticated reassessment verified local multi-file tests,
structured outcomes, compact/raw recovery, bounded polling, multi-file hashes
and pinned SQLite inspection/SELECT against InfinityDB. Image and managed
preview schemas were discovered; use them when relevant and verify actual
execution before claiming downstream acceptance. The subsequent authenticated
retrieval reassessment selected three Unit review records from the 86,234-line
`systematic-173-final.json` ledger: 3 numbered reads versus 1 hash-pinned
selection, 3,566 versus 1,502 UTF-8 response bytes, and 6.49 versus 1.68 seconds
of measured tool-call elapsed time. The baseline already knew the line locations.
Exact-file search located all three names; the later `systematic-178-final.json`
returned their updated reviewed status by exact ID. These are retrieval-stage
results, not complete audit timings. Prefer this workflow for scoped evidence;
preserve standalone project tools for full validation and unsupported operations.
On 2026-12-04, authenticated direct PDF inspection delivered and visually
verified eight English/Spanish ITS 16 pages, targeted retries and a lossless
Mindwipe diagram crop with independently verified native-byte SHA-256.
The two-page direct request took 5.424 s versus 9.673 s across four calls
for the previous render/locate/inspect workflow; delivered 577,459 versus
537,111 bytes and eliminated intermediate PNGs. This is one representative
retrieval measurement, not an end-to-end research benchmark. Prefer direct
inspection for ordinary visual PDF research within discovered limits.
Do not assume arbitrary JSON queries or general SVG visual previews.

Measure representative workflow improvements by calls, launches, job runtime,
response volume and useful completed work; distinguish these from complete
agent elapsed time. Record concrete server limitations and improvements in
mcp-lab's roadmap, not InfinityDB's release backlog. Keep domain interpretation
and acceptance expectations in the consuming repository.

Distinguish source implementation, running gateway deployment, refreshed
client discovery and actual deployed execution. After a server update, verify
required tools in the current conversation; refresh/reconnect or hand off if
needed. Never infer acceptance from schema discovery alone.
