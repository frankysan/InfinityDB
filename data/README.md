# Data directories

**Project domains:** Acquisition, Data processing

InfinityDB separates external inputs, human-reviewed material, generated
provenance/state, and build outputs.

## Accepted ignored-artifact policy (prospective)

For **newly designed** project-owned ignored outputs, use a categorized
`local/` destination: `local/data/` for acquisition and processing artifacts,
`local/research/` for source-pinned investigations,
`local/validation/` for checks and run evidence,
`local/performance/` for benchmarks, `local/operations/` for operational
diagnostics, `local/work/` for temporary work and `local/handoffs/`
for verified producer transfers. Include domain, purpose, scope and
source revision/candidate in the path. For repeatable evidence prefer
a UTC run identifier plus short Git or source SHA as the directory name;
record source/artifact SHA-256 in accepted receipts. Retain immutable
upstream basenames and identities instead of renaming source archives.
Do not create empty category trees, loose `local/` files or `misc/`.

**New run-evidence writers must refuse an existing destination** instead
of overwriting or truncating earlier evidence. A reviewed, explicit
tracked-publication command may replace only its designated published
artifact; this is not permission to overwrite generic run evidence.
Scratch may be pruned following verified successful completion, open
diagnostics after closeout, and immutable source, recovery and release
evidence only after their independent provenance, consumer, backup/restore
and retention obligations are satisfied. Do not use an automatic age-based
deletion rule. Standard language caches, virtual environments, OS/editor
state, host secrets, selected test scratch, external producer staging and
the production SQLite service volume are owner-specific exceptions, not
alternative report roots. Historical ignored `data/`, root `reports/` and
`docs/audits/` material belongs under `local/`; the former
`image_overrides/` sender now belongs to `InfinityDB-symbol-tools/local/image_overrides/`.
Loose web-font downloads remain an exception until replaced by published assets.

The three published `data/generated/` databases, tracked curated
inputs, the symbol publication manifest, reviewed generated checklists
and immutable tracked acceptance/source records **remain tracked**.
Normal serve, Docker and installed-wheel builds do not require `local/`
research artifacts. The 2026-11-14 cleanup completed the source and reader
cutovers described below; unique local evidence and legitimate cross-host
exceptions retain their independently documented ownership.

**R6 cutover (2026-11-14):** The Windows checkout has 124 hash-checked
files under `local/data/`: Army, Wiki/Human-Sphere and raw-symbol ZIPs, their
available provenance manifests, and PDFs. One older Army ZIP has no manifest.
All **124 verified duplicate source files** (49 ZIPs/manifests plus 75 PDFs)
were retired from ignored legacy `data/` after the source-reader and
Syncthing cutover. The four Windows sender folders and current Army build
inputs use `local/data/`. PDF research and pinned-source test defaults
use `local/data/pdf/`, retaining canonical `data/pdf/` source labels.
The unique expanded Wiki mirrors were moved to
`local/data/wiki-extracted/` (outside the synchronized ZIP sender);
the PDF revision index moved to `local/data/pdf/rules/sources.txt`.
Only obsolete Windows-locked directory/marker remnants may still occupy
the retired source roots.

## Current paths and behavior

- `local/data/raw/army/` — immutable Corvus Belli Army snapshot ZIPs.
  Older raw-symbol ZIPs reside under `local/data/raw/symbols/`.
- `local/data/history/archive/` — separately selected private historical Army
  archives and producer acceptance receipts. The offline
  `infinity_db.army_history_source` reader verifies format v1 using an explicit
  archive and SHA-256; its CLI also requires an explicit receipt and SHA-256.
  It preserves source observations, same-day alternatives, unresolved faction
  identities and contextual metadata references. It does not establish
  upstream publication order or canonical Unit identity. Never route this
  input through live snapshot discovery or public assets. The default
  `infinity-db build` selects only the accepted archive and
  generated research database under this history root, verifies both pins,
  and materializes player-facing history in Army v35 before Rules publication.
  The selected current Army snapshot must be a direct endpoint in that corpus.
  Neither the archive nor the research database is a runtime dependency.
  Prepare additional direct endpoints from an imported v3 Army pair:

  ```powershell
  python -m tools.research.prepare_army_history_intake --run RUN-ID --snapshot "JSON YYYYMMDD-HHMMSS"
  ```

  This explicit offline command selects the accepted archive and receipt,
  invokes the Army producer's append command in its own environment, and
  independently verifies the resulting v1 archive and handoff receipt. It
  preserves the existing observation indices, content objects, source evidence
  and assignments, and checks each incoming member against the selected
  snapshot. New or expanded same-day ambiguities are reported separately.
  Repeated ZIP identities reuse the accepted base. The pinned result is
  `local/work/history-intake/RUN-ID/intake.json`; new source archives remain
  in the producer's `local/work/history/RUN-ID/` directory. Use
  `--army-root` or `--army-python` to select a different producer environment.
  Regenerate the private semantic research corpus from that intake:

  ```powershell
  python -m tools.research.rebuild_history_intake --run RUN-ID
  ```

  This rebuilds the seven complete evidence reports using the existing
  comparison and identity rules, records exact report dependency hashes,
  and validates the research database and its selected direct endpoint.
  Previously reviewed identity dispositions are checked against their
  distinct observed source scopes; new or changed ambiguities are retained
  as findings rather than silently assigned. Completed rebuilds reuse the
  verified result; failed attempts remain private for diagnosis. The
  `rebuild.json` receipt identifies the candidate archive, report and
  database bytes. A no-change intake reuses the accepted database. Neither
  standalone command activates an extended corpus for runtime projection.

  Routine `tools.data.update prepare` automatically invokes both commands
  when the selected Army is not a direct endpoint in the accepted corpus.
  The review pins the extended corpus and exposes identity and ambiguity
  findings. Approved application copies the immutable archive, receipt,
  research database and reports into their content-addressed history
  locations and selects them through `data/manifests/army-history.json`.
  The selection records archive, database and receipt SHA-256 values, not
  machine-specific paths. With no selection file, the original accepted
  corpus and filenames remain the default. For new selections the archive
  is `archive/army-history-ARCHIVE_SHA256.zip`, the receipt has the matching
  `.acceptance.json` suffix, the database is
  `generated/army_history_n5-DATABASE_SHA256.db`, and reports are retained
  under `reports/ARCHIVE_SHA256/`. These paths are relative to
  `local/data/history/`.

  Retain previous corpus generations. Commit the selected manifest with the
  matching runtime set and transfer the selected ignored inputs to other
  development hosts before source builds. Resume verifies the pinned
  inputs and reuses completed transfers; the selection changes only after
  the artifacts are present. Runtime build provenance includes the exact
  archive and database hashes. No historical input is needed when serving
  the built runtime set. The original hash-pinned research database builder
  remains available for reproducing the original baseline.

  The retained September 29 snapshot added 59 direct observations and one
  metadata object, without new or expanded ambiguous groups; intake of the
  already represented November 25 snapshot reused the original base.
  The semantic rebuild took 167.4 s and retained all five reviewed identities.
  A read-only runtime projection against the current November Army reproduced
  all 738 published Unit history payloads exactly (158.7 s including verification).
  Reproduce this check with `--verify-current-projection` on the rebuild
  command when the candidate contains the current runtime's direct endpoint.
  The offline `python -m tools.research.characterize_army_history` command
  (also available as `infinity_db.army_history_characterization`) accepts the
  same archive/receipt pins plus an explicit `--output` JSON path under
  `local/data/history/reports/`. Its report separates edition-specific
  record shapes, scoped numeric-key and label overlap, contextual metadata
  ID membership, unordered same-day alternatives, and adjacent observed
  date comparisons. Parsed JSON equality ignores object key order only;
  revision-field-only differences are identified separately, and all other
  differences require semantic review. Metadata ID membership is not proof
  of meaning (weapon IDs can have several modes); neither numeric-key overlap
  nor label overlap establishes canonical identity. Coverage gaps are
  observation gaps, not evidence of missing releases or Unit removal.
  The private N5 pilot (`python -m tools.research.compare_army_history`)
  accepts the same explicit archive and receipt pins, an exclusive
  `--output` path, and an optional `--summary-output` path under the
  history reports directory. Each directional comparison uses adjacent
  distinct encoded revision dates with exactly one assigned content at
  both endpoints. Ambiguous endpoint pairs remain explicit omissions.
  Changes retain typed before/after source values, presence, nested
  source IDs, label-change flags and endpoint observation/metadata
  references. Record appearances/disappearances are not canonical Unit
  events. Reference order-only changes require identical multisets after
  removing the display-order field; quantities, extras and duplicates
  are retained. Peripheral IDs are army-local: changed references with the
  same unique local definition (apart from ID) and identical remaining
  reference fields/order are classified as equivalent-definition rekeys.
  Other changes remain review candidates. This does not establish canonical
  identity or resolve changed definitions behind unchanged references.
  Shared referenced catalog IDs are compared across all available
  contextual metadata objects without selecting a preferred context;
  missing metadata entries are checked against faction filter membership
  without claiming the filter establishes full rule semantics. The pilot
  does not publish gameplay events or introduce a runtime history database.
  The private N5 consolidation report
  (`python -m tools.research.consolidate_army_history`) additionally pins the
  accepted pilot report by SHA-256 and checks its directional pair coverage,
  endpoint observation references and eligible typed field values against the
  archive. Its identity inventory covers all assigned N5 contents, including
  unordered alternatives. Consistent numeric Unit IDs and unique slugs form
  provisional identity keys. Reviewed N5 exceptions retain distinct army-scoped
  IDs for Reinforcements Wardrivers and Rui Shi and retain ID 1852 across the
  Zaybak/Zeybek spelling revision. The dispositions require the exact observed
  slug sets and army scopes; the alias also requires nonoverlapping ordered
  observations. Source review is reproducible with
  `python -m tools.research.review_army_history_identities` and explicit
  Unit IDs, archive/receipt pins and private output path.
  Scalar/stat changes first consolidate by identical date bounds, nested
  source keys, before/after values and target-record fingerprints (including
  parent labels and locally resolved Peripheral definitions). Format v2 then
  consolidates identical transitions across overlapping observation windows
  only if the complete overlap component has a common intersection, contains
  no repeated army, and has no competing eligible transition at that path
  overlapping the intersection. The resulting bounds are a common observation
  window, not a proven release date. Format v3 also consolidates changed
  Skill, Equipment and Weapon occurrence multisets using each endpoint's
  unique named faction filter definitions and all available contextual
  metadata record fingerprints (including multiple weapon modes).
  Quantities, extra definitions, unknown occurrence fields and duplicates
  are retained; display ordering and known army-list filter flags are
  excluded from these signatures. Missing metadata entries are explicitly
  filter-only evidence; ambiguous contexts, absent/duplicate filter IDs
  and unresolved extra definitions remain outside candidate grouping.
  IDs remain in the signatures: same-name references with different IDs
  are not presumed equivalent. Army-specific availability and
  nested record lifecycle are handled by the private
  `python -m tools.research.compare_army_history_membership` report.
  It uses the same archive/receipt and pilot pins, validates each selected
  source field and record against its endpoints, and retains army-scoped
  list appearances/disappearances, AVA/disabled changes and declared
  faction membership claims separately. Declared claims are grouped by
  exact window and corroborated against overlapping actual list changes;
  absent corroboration is not a negative availability finding. Positive
  observations in other armies distinguish some list changes from global
  Unit lifecycle changes. Nested records can be grouped only when their
  parent labels, source keys, record signatures and observation windows
  agree; potential sibling replacements remain review evidence. A unique
  mutual match of the full sibling payload apart from its ID (with resolved
  local Peripheral IDs) is an exact-record replacement candidate, not proof
  that all referenced rules remained unchanged.
  The private `python -m tools.research.reconcile_army_history_loadouts`
  report additionally pins the membership report by SHA-256. It compares
  complete sibling collections at each endpoint, with resolved historical
  reference multisets and Peripheral definitions. Composition excludes only
  source ID, name and costs; null extra fields are equivalent to absent extras.
  Unresolved siblings or nonempty includes prevent continuity inference.
  Same-composition replacements require a unique match across all siblings
  at both endpoints and retain the original records and changed costs/labels.
  Possible modifications require a distinctive shared reference occurrence
  and mutual uniqueness; identical review questions are bundled without
  merging observation windows. Other key changes remain separate, including
  one-sided changes with no opposing key. These are provisional source
  continuity findings, not proof of canonical loadout identity.
  The private `python -m tools.research.compare_army_history_catalogs`
  report uses the archive/receipt and pilot pins to compare definitions
  behind persistent reference occurrences. It requires matching nested
  record keys and labels and typed reference occurrences (excluding display
  order); modifiers retain their source reference evidence. Faction-filter
  definitions remain army-scoped and exclude known army-list context flags.
  Contextual metadata must agree across all associated contexts at each
  endpoint; Weapon modes and duplicate rows are preserved as multisets.
  Changed columns are compared without assigning a mode pairing. Link-only,
  identity/type, mechanics and other definition differences remain distinct.
  Identical metadata before/after transitions share an evidence group,
  not a common publication date or necessarily a single historical event.
  Missing or ambiguous definitions are coverage/review findings, not changes.
  Catalog differences are not changes to Unit reference composition, and
  contextual metadata alone does not establish historical rules validity.
  Every included occurrence retains its faction, endpoint and pilot location;
  excluded categories remain available in the pinned pilot. These are candidate
  groups, not canonical events or a claim of exact publication dates.
  The private `python -m tools.research.build_army_history_database --output
  local/data/history/generated/army_history_n5.db` command imports the
  explicitly pinned full research corpus into a queryable SQLite evidence
  index. It verifies the archive and receipt, report hashes and dependency
  pins, all comparison endpoints and evidence links, and SQLite integrity.
  Use a new output path for each rebuild; existing files are not overwritten.
  The database remains outside the tracked generated runtime set and is not
  a build, serving, packaging or deployment input. Its persistence model is
  described in the [data model](../docs/data-model-history.md#private-army-history-research-database).
  Run `python -m tools.research.project_army_history --history-sha256 HASH
  --output local/data/history/generated/unit_history_preview.json` with the
  exact SHA-256 of the generated history database to prepare a private Unit
  history read model. It uses the tracked Army database and the pinned source
  archive, records both database hashes, and refuses a different current
  source snapshot. The output remains private and requires no runtime change.
  Render the preview for local browser review with
  `python -m tools.research.render_army_history --preview
  local/data/history/generated/unit_history_preview.json --preview-sha256 HASH
  --output local/data/history/generated/unit_history_review.html`. Use the
  exact preview SHA-256; the renderer also verifies both linked database
  hashes. The standalone searchable HTML requires no web server or network.
  It is an ignored private review artifact, not a player-facing publication.
  The private effective-loadout pilot is generated with
  `python -m tools.research.summarize_army_history --preview
  local/data/history/generated/unit_history_preview.json --preview-sha256 HASH
  --output local/data/history/generated/effective_history_pilot.json`.
  The tool pins the preview and linked databases, reads accepted evidence
  and archive endpoints, and records both summaries and excluded/review
  outcomes. No runtime publication is created.
  Generate the separate private player-facing timeline with
  `python -m tools.research.render_player_army_history --preview
  local/data/history/generated/unit_history_preview.json --preview-sha256 HASH
  --semantic local/data/history/generated/effective_history_pilot.json
  --semantic-sha256 HASH --output local/data/history/generated/unit_history_player.html`.
  Both input hashes and the linked databases/archive are verified. Optional
  repeatable `--inspect-unit ID` emits representative timelines for review.
  The output is standalone HTML, remains ignored and must not be published.
  Optional `--browser-review` verifies navigation and evidence disclosure in
  desktop and mobile Chromium viewports and saves private screenshots. Use
  `--inspect-unit ID` to select representative Units for this review.
- `local/data/wiki/` — immutable English/Spanish Infinity Wiki and
  Human Sphere snapshot ZIPs, including history variants. The three expanded
  research mirrors live under `local/data/wiki-extracted/`, which is not
  synchronized.

  The independently acquired Wiki snapshots dated 2026-11-16 retain their
  exact ZIPs, v3 manifests and detailed inventories in
  `local/data/manifests/snapshots/inventories/`. English current/history contain
  711 pages and 2,801 oldid revisions; Spanish contain 930 pages and 2,655
  revisions. Current pages use portable `.html` members (including nested and
  Unicode-suffixed paths); Spanish pages are under `es/`. The inventories
  identify source URLs and archive members, while `_history/index.json` owns
  oldid resolution. Do not derive paths from titles or mix snapshots across
  naming schemes.
  New verified Wiki captures are intended to supersede older active captures
  of the same language. Re-pin curated source declarations, exact member
  citations and supported tools/tests against the latest acquired ZIP and
  inventory before retiring older files. A new member path or matching heading
  alone does not prove unchanged rules semantics: require exact source mapping
  and review changed content or missing locators. Preserve historical `oldid`
  URL identities, confirming they resolve in the replacement history archive.
  Older captures remain available until the migrated publication and source
  consumers pass acceptance; dated historical reports can retain their
  original source identities as historical evidence, not active dependencies.

  For each replacement, run `tools.research.audit_wiki_snapshot_migration`
  with `--en-current`, `--en-history`, `--es-current` and `--es-history`
  set to the acquired ZIP stems (without `.zip`). Review its JSON mapping and
  generated Git patch; a changed/missing revision or heading prevents a patch.
  Apply the checked patch, rebuild and validate the affected publication.
  Before retiring old files, compare their current/history pairs against the
  replacements using `tools.research.audit_wiki_archive_retirement`. Require
  zero missing older revision IDs and no historical page-identity conflicts;
  the comparison does not prove identical archived HTML bytes or static assets.
  The Human Sphere capture `HUMAN-SPHERE 20261117-002753.zip` has 74,193
  documents and a detailed inventory; its extracted research mirror is under
  `local/data/wiki-extracted/`. Human Sphere captures do not have the separate
  history archives required by the Infinity Wiki retirement comparator.
  `tools.research.audit_human_sphere_retirement` instead verifies both archive
  manifests/content hashes, matches captured pages by MediaWiki identity and
  revision, and reports missing non-page paths. Changed revisions and absent
  assets require review before retiring older Human Sphere ZIPs; matching
  revisions alone do not prove identical HTML or historical completeness.
- `local/data/pdf/` — physical research PDFs and the preserved
  `rules/sources.txt` revision index. Canonical `data/pdf/` source labels
  remain unchanged in curated provenance. ITS 17's six original EN/ES
  V0.0–V0.2 editions are under `legacy/its_17/` with pinned hashes in
  `tools/research/acquire_its_pdf.py`; current ITS 18 PDFs remain under
  `its/`. Do not infer a document revision from the historical ITS 17
  download URL suffix `v1.0.2` (it contains the document labelled V0.2).
  The following additional unpublished research inputs were measured
  locally on 2026-12-04 (SHA-256, byte count and file page count):
  - `its/its-rules-season-16-part-2-v0.2-en.pdf`:
    `2f0139a2df8deb6cced950fd67148016389ed6c6fb1f7751c69c7252d72df7fb`,
    30,209,851 bytes, 77 pages. The document labels itself V0.2 on
    page 2; standard missions begin on p. 18, Direct Action on p. 61,
    Resilience Operations on p. 71 and Stealth Operations on p. 75.
  - `its/its-rules-season-16-part-2-v0.2-es.pdf`:
    `25708e6fd8abb9960d997a8f7213bc03314b04ab00fa27ae1dec62b93832e7e0`,
    30,194,465 bytes, 76 pages. Page 2 confirms V0.2; standard missions
    begin on p. 18, Direct Action on p. 60, Resilience Operations on p. 70
    and Stealth Operations on p. 74. The Spanish changelog identifies B-Pong
    specifically for the map-layout correction; English refers more generally
    to some scenario maps. Both original files are now locally hash-pinned.
  - `scenarios/infinity-survival-horror-halloween-en.pdf`:
    `61219740cbdb1906161395e688b6f791976fd3dbc3362123ac53867193e56561`,
    17,229,581 bytes, 12 pages.
  - `scenarios/infinity-survival-horror-halloween-es.pdf`:
    `c20216fab148f391e833c265374e5182ca2e2eb32e00b42024ae8537e0f984d5`,
    17,248,907 bytes, 12 pages.
    Both Halloween PDFs are associated with the publisher's
    [Survival Horror announcement](https://infinityuniverse.com/en/news/survival-horror)
    of 2026-10-29 in the local source index. These are source identities,
    not completed bilingual audits or runtime publication declarations.
- The independent Wiki acquisition checkout keeps incomplete crawl work
  under its own `local/work/wiki/`.
- `local/archive/symbols/` retains historical in-tree symbol work, reports,
  build logs, backup sets and the old build manifest. The retired processor
  cannot resume that material; accepted external promotions use their own
  transactions under `local/`.
- `local/archive/runtime/pre-direct-database-set/` retains the obsolete
  four-file Docker preparation bundle; it is not used for serving or deployment.
- `local/archive/its/its_18-legacy-output.db` preserves the old standalone
  ITS build, which differs from the current `local/work/its/its_18.db`.
- `local/archive/legacy-root/` groups 414 completed one-off local runs by
  domain and lifetime: recovery, restructuring, v1-release, validation-logs,
  rules-research, reference-review, infrastructure-history, and one-off-scripts.
  Their original names and contents were retained by same-volume rename.
- `local/candidates/variant-usage/` is the preferred location for new
  `variant-usage-*.json` review candidates. Eleven historical candidates
  and related reports are preserved under its `legacy/` subdirectory.
  The old root-level candidate output format remains an explicit
  compatibility path, not the recommended location.
- `local/research/pdf/revision-inventory.json` pins private PDF source
  hashes for the revision-difference audit without changing citation labels.
- The completed v1 changelog, N5 citation migration, Hacking Device
  citation staging, and reviewed-reference artifacts are preserved under
  `local/archive/legacy-root/` by domain; the old standalone Rules database
  is preserved there under `legacy-builds/`. None are active build inputs.
- `local/data/manifests/snapshots/` — downloader-generated snapshot provenance. Each JSON
  record is labeled from the archive filename, records both the logical snapshot
  content SHA-256 and exact archive SHA-256, and records the snapshot type,
  archive label/path when project-relative, acquisition time, source URL,
  document count, optional language, and optional input-artifact provenance. Army
  manifests also record the latest source-data date encoded by the contained Army
  document versions.
  Immutable manifests accept an already-existing path only when its
  complete canonical JSON bytes match the selected acquisition.
  The writer creates an exclusive sibling staging file and uses
  same-directory hard-link publication so a concurrent acquisition
  cannot replace different provenance. Symlinks and stale staging
  are rejected; verify ownership before removing interrupted
  temporary files. Publishing requires hard-link support on the
  selected filesystem; an unsupported mount must fail without
  substituting an overwriting rename.
  Ignored by Git, excluded from Docker build context, and outside Python package
  data.
- `manifests/symbol-publication.json` — tracked release manifest for the processed SVG
  publication. It owns the published path/SHA-256 inventory, browser mappings, summary,
  and compact Army source archive identity used to bind `army.db` during deployment.
- `local/archive/symbols/army-symbol-build.json` — ignored historical in-tree
  build evidence, not a current pipeline, publication, or deployment input.
- `curated/rules/` — source-controlled, human-reviewed rules-reference
  collections consumed by `infinity-db build-rules`.
- `curated/identities/` — source-controlled, reviewed source-derived identity and
  presentation relationships consumed by the relevant build/normalization stage.
- `curated/snapshot-notes/` — source-controlled, human-authored descriptions,
  comparison targets, and notable-change notes bound to immutable snapshots by
  SHA-256. Acquisition tools never modify this subtree.
- `generated/` — six tracked runtime databases: `army.db`
  (Army v35/compatibility 44), `rules_n5.db` (Rules v24/compatibility 26),
  `its_16.db` (23 missions, V0.2), `its_17.db` (16 missions, V0.2),
  `its_18.db` (20 missions, 2026.09.11) and `casual_scenarios.db` (Survival Horror).
  Exact variants, reviewed Weapon citations, deployed objects, Restrictions,
  symbol mappings, General profiles and Unit history remain embedded in Army/Rules. The ITS databases
  publish season-specific missions and applicable tournament/Extra policies.
  Superseded ITS 18 Battleground facts and source identity remain in
  `curated/its/n5-its-season-18.json`, not a selectable older revision.
  See [ITS season database](../docs/its-season-database.md).

**Complete runtime build:** `infinity-db build --compact` selects the latest
timestamped Army ZIP from `local/data/raw/army/` (not by copy mtime), with
its matching v3 manifest in `local/data/manifests/snapshots/`. Missing or
mismatched provenance blocks this implicit build; it never falls back to
`data/raw/` or downloads data. An explicit source ZIP remains supported;
`--snapshot-manifest` pins its provenance. Explicit `--metadata` retains
the legacy unpinned metadata override behavior.
When rebuilding the existing published runtime set solely to update maintained
build inputs (such as a version bump), run
`python -m tools.data.rebuild_runtime_set --use-recorded-source`.
This selects the exact Army ZIP/manifest pair recorded by the current
`data/generated/army.db`, verifies the archive hash, and refuses missing
sources instead of silently selecting a newer snapshot. Both build entry points
include Unit history by default. Missing or mismatched history inputs, or an
Army snapshot not represented by the accepted corpus, block publication rather
than falling back to a history-free set. Use `--no-unit-history` explicitly
for development-only builds (prefer a separate `--db-dir`); the previous
`--with-unit-history` flag remains accepted.

For an R1 source-pinned build, supply **both** the exact ZIP and its
version-3 provenance manifest, optionally choosing a separate complete
database-set output directory:

```powershell
infinity-db build "local/data/raw/army/JSON EXAMPLE.zip" --snapshot-manifest "local/data/manifests/snapshots/JSON EXAMPLE.json" --db-dir "local/work/data/army-selection/RUN_ID" --compact
```

This example is a path contract, **not** an instruction to move sources
or publish a new tracked runtime set. The explicit manifest mode checks
the selected ZIP's filename, exact archive/content hashes, source
revision/date, language (`en`), document count and embedded metadata.
A neighboring `metadata.json` is allowed only when byte-for-byte
identical to the ZIP member; `--metadata` is forbidden with
`--snapshot-manifest`. No other directory or newest-file fallback is
searched. The selected manifest is checked again before publication;
changed inputs leave the previously selected database set untouched.
The standalone `infinity-army build` also discovers the latest timestamped
ZIP only in `local/data/raw/army/`; explicit source paths still work.
Standalone `merge`, `normalize` and `build` write default intermediates
under `local/work/build/army/`. The standalone Army and Wiki producer
repositories now create new ZIPs and provenance in their **own** ignored
`local/data/` directories; transferring a selected pair to this checkout
can use `tools.data.import_acquisition_snapshot` for verified ZIP/manifest
pairs. Four Syncthing sender source paths use `local/data/` while Linux
staging roots and the optional image-overrides sender remain unchanged.
The published runtime set is unaffected by those historical acquisition migrations. Current
symbol-publication pins and other maintained inputs must still match.

Default output is `data/generated/`; `--db-dir PATH` selects a
complete alternate destination and is independent of the serving-only
`INFINITY_DB_DB_DIR` setting. The old `--output-dir` form is
retired from the integrated build. Lossless verification is mandatory.

Disposable files under ignored `local/work/build/` hold normalization, the
Army export, Rules and ITS construction. The variant-usage publication
takes its source-only relationships from `normalized.json`, reconstructs
the necessary source tables in memory, and verifies the complete normalized
model against the selected Army database's export-generation fingerprint.
Army v27–v31 overlays reuse one build-local normalized-source receipt instead
of repeatedly parsing and validating the full JSON document. Each reuse
checks the exact source bytes, base Army table content, shared metadata and
export generation. The receipt is neither persisted nor accepted as a CLI
input; standalone source verification and export retain full validation.
No raw SQLite sibling is required. The General-profile projection composes
General profiles from the v31 Army and temporary core Rules model, before
final Rules publications bind the resulting Army bytes. The standalone CLI
exports application-only SQLite; legacy paired inspection remains a research
interface with explicit inputs.
The builder validates all
six runtime databases, cross-domain references and source/build provenance,
checks that its inputs remain unchanged, then replaces the selected set and
discards intermediates.
Unit history publication resolves its checkout-local research modules explicitly,
including when launched through the installed console entry point. The builder
checks their availability before generation when Unit history is enabled.
Generation/validation failure before replacement preserves destination bytes.
Unrelated destination files are preserved. Stop serving before rebuilding.
On Windows the builder checks delete-sharing access for all existing runtime
outputs and obsolete files before generation, and repeats the check immediately
before publication. A blocked file aborts with its path and instructions to close
applications using it. The check is non-destructive; a lock acquired after the
final check can still interrupt replacement, leaving a mixed set recovered by rerun.

Normal serving opens only that completed directory. Precedence is explicit
`serve --db-dir PATH`, `INFINITY_DB_DB_DIR`, then `data/generated/` relative
to the working directory. WSGI requires the environment setting. The retired
individual-database variables are rejected. There is no automatic checkout
bundle selection or older-file fallback. Docker copies the same tracked
six-file set into its image. The cache revision hashes sorted active filenames and
their exact file hashes.

`infinity-army build --output-dir PATH` retains the source JSON pipeline;
`infinity-db export NORMALIZED.json OUTPUT.db` creates only an Army database.
Their work outputs are not complete serving sets.
`build-rules` retains a narrow standalone v10 export in ignored
`local/work/build/rules-standalone.db`, without runtime assembly or promotion.
Research tools receive an explicit raw archive path; normal serving never opens it.

Source/release verification compares the recorded build-input hashes against
maintained inputs using the recorded manifest version (including the
[semantic package-configuration digest](../docs/data-model.md#shared-runtime-build-input-provenance))
and validates SVG bytes before image creation. Runtime startup
validates embedded provenance, schemas and contents without re-reading build
JSON, raw sources or working-tree policy. Installed build resources may still
exist for independent development commands; they are not serving dependencies.

**Selected runtime health:** `infinity-db database-health --db-dir PATH`
validates exactly the selected directory through the shared
`infinity_db.database_set` validator. Startup and directory health require
`army.db`, `rules_n5.db`, `its_16.db`, `its_17.db`, `its_18.db` and
`casual_scenarios.db`,
Army v34/v35 / Rules v24 / ITS v2, with matched provenance
and compatible source and core revisions.
Low-level fixture APIs retain explicit older-model injection for semantic tests;
they do not establish an operator-facing alternate selection contract.

It checks schema/application compatibility, full SQLite integrity and foreign keys,
embedded deployed-object/Army pairing, embedded variant identities/extras/counts
in v11–v17, and current PDF, page, review and Army-profile bindings of the
embedded v12–v17 Weapon citations or older JSON publication. v13 onward also
checks six source-ordered Restrictions chart rows, fourteen exact conditions
against the separate normalized constraints, original labels/notes/links,
qualifiers, source identity and embedded content fingerprint. v14 checks
all current canonical Trait identities, their reviewed Wiki URLs and names,
and a complete link inventory with a deterministic content fingerprint.
v15 validates six source-reviewed Combined Saving Roll Weapon/mode
signatures against the selected Army, the current Rules PDF and the
relational source fingerprint. No calculation of saving-roll outcomes
or interpretation of Ammunition composition is added.
v16 verifies 16 reviewed Ammunition ID/name pairs against the
selected Army, the 11 base canonical N5 Ammunition records,
five separately authored ordered combined compositions, and the
content fingerprint. No component semantics are inferred from source text.
v17 validates the 12 authored Weapon Property definitions, ordered
origins, source-profile/mode and Trait lists against current canonical
N5 records and the selected Army. Their source-authority and content
fingerprints are checked without creating official rules records.
Rules v18 adds composed records; v19 validates the compact global search
projection and its binding to the selected Army and ordered ITS publications.
Rules v20 adds scope-bound catalog summaries and deduplicated detail usage;
v21 adds the four bounded Specialist candidate sets; v22 adds compact
maintained-text reference target descriptors; v23 adds raw Glossary entries
and bounded Orders/AROs projections.
It reports final file SHA-256 hashes and returns a nonzero status for an
incomplete, corrupt or mismatched set. It never creates missing files,
selects another directory, rebuilds curation or reads the raw archive.
The strict check also verifies shared build-set identity, family roles and
required Army export generation. Other files are ignored and cannot repair a
missing projection. The builder, health CLI, direct server, WSGI and image checks
all apply this complete-set contract. The low-level validator can inspect
transitional fixtures when explicitly requested by development code.

`infinity_db.web.create_app_from_database_set(PATH)` validates and opens exactly
the selected six-database set, without selecting environment paths or discovering
another directory. The semantic-baseline tool's `--db-dir` exercises this factory.

The current six-file runtime layout embeds Army Equipment presentation
encodings, reviewed Skill source classifications, Unit filter semantics,
Army overview text, legacy identities, symbol mappings/hashes, General profiles,
Unit history, and the Rules projections described above. See the
[data model](../docs/data-model.md) for the current schemas and projection contracts.
The following schema milestones describe transitional compatibility, not the
required current serving versions.
Older v10–v16 Rules layouts
remain transitional compatibility. The browser
fetches `/api/restrictions/chart`; for a pre-v13 release the endpoint
returns its original packaged static publication. The v13+ chart
handler reads SQLite only. v14 Trait pages read reviewed Wiki links from
Rules SQLite without loading their packaged configuration; pre-v14
releases keep their existing JSON adapter. v15 Combined Saving Roll
profiles are read from Rules SQLite; pre-v15 releases retain the
maintained source JSON adapter. v16 Ammunition display links and
combined-component references are read from Rules SQLite; pre-v16
releases retain the reviewed JSON adapter. v17 Weapon Property origins
and exact source-profile references likewise read from Rules SQLite;
earlier schemas retain their validated JSON adapter. The v27
EquipmentCatalog reads Cube mappings from Army SQLite; v26
retains its validated JSON adapter. v28 Skill source classifications
are consumed by SkillCatalog and Unit-detail presentation from
Army SQLite, while older snapshots use the reviewed JSON adapter.
v29 Unit Explorer filtering and filter-choice presentation read their
overlays from Army SQLite; earlier schemas retain the JSON adapter.
v30 Army overview summaries and historical identities are read from Army
SQLite for `/api/armies` and legacy-aware search; earlier schemas and
explicit source tools retain their authored JSON adapters.
v31 symbol lookups and cache identity use embedded maps/hashes plus actual
packaged SVG/static bytes, without reading the publication manifest. The
builder and application startup verify published SVG hashes; selected-set
database health checks validate the stored projection without opening assets.
v33 General-profile payloads and the 16-mask selection matrix are generated
during the complete build and validated by the Army content checksum.
Extended Explorer and Unit details consume the same stored rows, with
runtime composition for requested-Army selections that add excluded occurrences.
In complete runtime builds, Army v27–v31 overlays
recheck the complete normalized source model against the pinned base export
generation; the complete builder does not create a raw SQLite sibling.
Each extended schema's checksum includes its published relational rows.
This alone does not verify working-tree curation/config freshness or graphical
assets; release/source and graphical-publication checks still own those
obligations. `--db-dir` is explicit and cannot be combined with an individual
database argument or `--normalized`. Individual Army health can verify the
complete normalized source generation. The [data model](../docs/data-model.md#shared-metadata-and-integrity)
owns the embedded build-provenance fields.
The P2.6 filename, default selection and shared serving-directory contract
are implemented. Current file placement follows the
[workspace conventions](../docs/architecture.md#accepted-workspace-conventions-prospective-not-a-path-migration);
[release guidance](../docs/releasing.md) owns integration and release acceptance.

Raw inputs, generated acquisition/build provenance, and intermediate outputs stay outside
source control so machine-local snapshot state does not obscure code changes.
For the private Linux worker, [Syncthing-staged development assets](../docs/syncthing-assets.md)
defines the separate source staging and explicit, verified checkout activation procedure.
The six tracked runtime databases are release artifacts:
a tagged checkout includes exactly what production serves. Their embedded
projections bind reviewed source relationships and common build provenance;
runtime JSON sidecars are not release inputs. Rebuild the complete set when inputs in the
[build-input envelope](../docs/data-model.md#shared-runtime-build-input-provenance)
change, then validate its source freshness and published symbols before commit or deployment.
Presentation-only changes outside that envelope do not require a database rebuild. Never rebuild on
the deployment host or rewrite binary artifacts during packaging. Ignored
build/acquisition manifests remain local provenance records.

Generated Army database data is replaceable. The complete runtime build
validates the entire normalized source and its relational staging database,
publishes only a temporary application database, and uses the deterministic
`export_pair_sha256` generation fingerprint to bind source-only rows and
shared metadata to its subsequent Army overlays and Rules publication.
It creates no `army.raw.db`. Only the six selected runtime databases are
installed into the target directory, after complete-set validation.

The standalone `infinity-db export` command publishes **application-only**
SQLite output, matching the complete-build pipeline. The export retains full
normalized input checks, source-to-canonical staging validation, deterministic
finalization and the complete `export_pair_sha256` source-generation fingerprint.
The former `--with-raw` and `database-health --require-raw` options are retired;
`--no-raw` remains an accepted hidden compatibility alias. Use verified
normalized JSON for current source inspection and health checks.
The Python `infinity_db.database.export_database(..., include_raw=True)`
and programmatic pair-health interfaces remain for independent legacy
source-audit and determinism parity consumers. Paired output still validates
both siblings and produces byte-identical `army.db` output from the same source.
`tools.testing.prepare_source_audit` prepares the release-matched legacy
test inputs in `local/work/build/army/`; these are not runtime artifacts.
Retain existing private audit copies; do not silently delete them.
For new `tools.data.audit_source_variant_inputs` runs, select verified source
JSON with `--normalized PATH`. The legacy default paired archive remains
`local/work/build/army/army.raw.db`; `--raw PATH` selects another legacy pair.
Neither source is a runtime input, and either must match the application's
source generation.

Application-only export **refuses** a destination with an existing raw
sibling, rather than silently deleting or leaving stale private source
evidence. Select an isolated destination instead. For example:

```powershell
.venv\Scripts\python.exe -m infinity_db export local/data/build/normalized.json local/data/build/standalone/army.db
.venv\Scripts\python.exe -m infinity_db database-health local/data/build/standalone/army.db --normalized local/data/build/normalized.json --json
```

The example paths must identify a destination without a raw sibling and the
**exact same normalized source generation**. `--normalized` is unavailable
for `database-health --db-dir`,
which validates only the published runtime set. Explicit normalized health
verifies all source rows and metadata against the selected application's
export-generation fingerprint; it fails on changed/missing source data even
when a valid raw sibling happens to exist. Default health JSON and raw-pair
health reports remain unchanged; an explicit normalized check adds
`normalizedSource` evidence with status, generation SHA-256 and input path.

The cross-platform determinism manifest now defaults to **format v2**:
it hashes the application-only export plus the same normalized, Rules/ITS,
archive, symbol and reviewed-citation artifacts as before. Explicit
`tools.ci.build_determinism_manifest --legacy-paired` recreates **format v1**
with an additional temporary `army.raw.db` hash. Each manifest version
can be compared across machines, but the comparison tool intentionally
rejects mixed v1/v2 inputs rather than silently dropping old evidence.
Use the **digest-pinned container runner** for byte-for-byte v2 checks
between Windows and Linux developer hosts. The host-native Python/SQLite/zlib
versions are not guaranteed to produce identical physical SQLite or ZIP bytes,
even if their content is identical. The container runner selects one
`linux/amd64` OCI image by immutable digest and uses the same Linux SQLite,
zlib and Git toolchain on both hosts. Docker must be installed with a
working Linux engine. From either checkout (the commands below work in
PowerShell as well as Linux shells):

```powershell
python -m tools.ci.run_pinned_determinism --probe
python -m tools.ci.run_pinned_determinism --output local/reports/determinism-v2-container.json
```

Use the selected project virtual environment on each host.
The runner mounts the checkout read-only, disables container networking,
runs with a temporary writable `/tmp`, and writes only the selected
manifest under `local/`. Choose a fresh, categorized
`local/validation/determinism/<UTC-run-id>-<short-SHA>/manifest.json`
for each subsequent run. The runner refuses an already present manifest
rather than overwriting its evidence; the old explicit `local/reports/`
selection remains accepted until its independently reviewed cutover.
The probe pulls and prints the exact pinned image digest and toolchain
versions. Compare the Windows and Linux manifest files with:

```powershell
python -m tools.ci.compare_determinism_manifests local/reports/determinism-v2-windows.json local/reports/determinism-v2-linux.json
```

A v2 comparison across the two development hosts at the same commit
passed **10/10 exact SHA-256 checks** on 2026-11-12. In hosted CI,
`.github/workflows/source-checks.yml` retains the native Ubuntu,
Windows and macOS build checks, while two independent Ubuntu 24.04
and 26.04 hosts generate the pinned-container manifests. The original
strict `deterministic-outputs` job downloads both manifests and
compares their entire v2 artifact sets, failing on missing or
different hashes. The comparator also executes when the native source
matrix fails independently, but its **required job status still fails**
until those native checks succeed. GitHub-hosted Windows/macOS runners
are not required to provide Linux Docker. Both pinned-container jobs
passed in the first hosted pull-request run, while the native source
matrix reported a separate stale tracked runtime-database input. A
fully green hosted run remains a separate acceptance gate.

The two legacy paired destination files cannot be replaced as one filesystem
transaction, so the retained explicit programmatic paired export uses its
established commit order and recovery policy:

1. replace `army.raw.db` first;
2. replace `army.db` last; the application replacement is the commit point.

If a process stops before the raw replacement, the previous pair remains. If it
stops between replacements, normal serving remains on the previous validated
`army.db`, while the newer raw archive is intentionally treated as unpaired.
Raw-dependent audit tooling must validate the pair metadata and fail closed rather
than combine generations. Rerunning the export rolls both siblings forward and is
the supported recovery operation; temporary files are not a rollback contract. On
a first-ever publication, the same interruption may leave only the raw sibling, and
a rerun completes the pair. If the process stops after the application replacement,
both destination siblings already belong to the new generation.

Older pairs created before `export_pair_sha256` remain acceptable when their full
shared metadata dictionaries match. New exports always carry the stronger pair
fingerprint. Verify an existing legacy pair with
`python -m tools.data.inspect_raw_archive --application PATH --raw PATH verify`.
The installed health command validates the application and optionally its
normalized source, not a raw sibling.

For local source inspection, `tools.data.inspect_raw_archive` supports either
an explicit `--normalized` source JSON file verified against the application's
complete `export_pair_sha256` generation or the legacy paired raw SQLite
archive. Its historical name is retained for existing callers. It never
combines unverified generations: if both sources are selected, or the selected
source has changed, inspection is refused. Zero-row source tables remain
visible, table names are constrained to the normalized schema, and returned
rows preserve their exact source JSON (including absent versus null fields).
From the repository root, for a matched local Army export:

```powershell
.venv\Scripts\python.exe -m tools.data.inspect_raw_archive --application local/work/build/army/army.db --normalized local/work/build/army/normalized.json verify
.venv\Scripts\python.exe -m tools.data.inspect_raw_archive --application local/work/build/army/army.db --normalized local/work/build/army/normalized.json rows skills --start 0 --limit 20
```

The `local/work/build/army/` paths above are illustrative: select the actual
verified outputs of the same source generation. The inspection CLI requires
an explicit `--normalized` or `--raw` selection; it no longer automatically
opens the sibling. A stale or mismatched pair fails closed. Bounded listings accept at most 100 entries. This tool is
read-only, does not change imported, curated or published data, and is not
part of the runtime API.

The optional `tools.data.audit_normalization_links`,
`tools.data.audit_peripheral_semantics` and `tools.data.audit_relationship_semantics`
commands also accept `--normalized PATH` with the selected application
database. They verify the complete normalized document against the Army
export-generation fingerprint, then materialize only the required missing
source tables as read-only temporary views backed by in-memory SQLite.
Empty tables are preserved. Their existing legacy combined-database and
validated raw-sibling behavior remains the default; an explicit normalized
path never silently falls back to a sibling archive. For example:

```powershell
.venv\Scripts\python.exe -m tools.data.audit_relationship_semantics local/work/build/army/army.db --normalized local/work/build/army/normalized.json --current-only
```

The example paths identify a matched local source generation, not a
persistent runtime artifact.

The read-only `tools.data.audit_source_variant_inputs` CLI likewise accepts an
explicit `--normalized PATH` bound to the selected Army application database.
It inventories exact Skill and Equipment source occurrences, ordered Extra
signatures and the optional `--owner-extra-id` context without a raw SQLite
archive. Its legacy `--raw` route now verifies the application/raw pair
before reading any cross-source rows; a mismatched generation is rejected.
Direct raw-only Extra-owner inspection remains available for historical
single-source research, without claiming it matches an application database.
For a matched local generation:

```powershell
.venv\Scripts\python.exe -m tools.data.audit_source_variant_inputs --application local/data/build/army.db --normalized local/data/build/normalized.json --rules data/generated/rules_n5.db --catalog skills --source-id 11
```

The selected Rules database supplies reviewed semantics independently; choose
the applicable Rules revision when interpreting the source rows. Raw and
normalized inputs are mutually exclusive, and an explicit normalized source
never falls back to an available raw archive.

The read-only `tools.data.audit_army_faction_semantics` and
`tools.data.audit_source_presentation` commands also support explicit
`--normalized PATH` to audit a matched Army application database without
retaining raw SQLite. The faction audit still re-derives application Army
identities from independent source relationships and fails on disagreement.
The presentation audit still measures occupancy of every potentially
unrepresented source field and enforces `--require-no-occupied-gaps`
without treating missing evidence as success. Its existing `rawEvidence`
JSON key is retained for report compatibility even when that evidence
originates from verified normalized JSON. For example:

```powershell
.venv\Scripts\python.exe -m tools.data.audit_army_faction_semantics local/data/build/army.db --normalized local/data/build/normalized.json
.venv\Scripts\python.exe -m tools.data.audit_source_presentation local/data/build/army.db --normalized local/data/build/normalized.json --require-no-occupied-gaps
```

As above, these are example paths for a matched source generation. Omitting
`--normalized` retains the existing matched raw-sibling behavior; a
supplied but mismatched normalized source is rejected rather than falling back.

The read-only `tools.research.report_reference_baseline` source-ZIP audit can
verify a pinned Army archive with either a matching standalone
`army.raw.db` sibling (legacy default), or an explicit `--normalized PATH`
file. The normalized route requires `--army-archive` and a matching Army
application database. It validates the archived ZIP SHA-256 and the full
normalized export-generation fingerprint, then compares source Army IDs,
file provenance, membership positions, nested profile/loadout rows and
published occurrence, Extra, Characteristics, order, Peripheral and Include
relationships. It will not silently fall back to a raw sibling. For example,
using **the same source generation** for all inputs:

```powershell
.venv\Scripts\python.exe -m tools.research.report_reference_baseline --army-db local/data/build/army.db --rules-db local/data/build/rules_n5.db --army-archive local/data/snapshots/army-source.zip --normalized local/data/build/normalized.json --json-output local/reports/reference-baseline.json
```

These paths are illustrative, not implicit build inputs. The selected Rules
database must itself match the reviewed Army publication for the independent
Weapon citation check; source verification is not a substitute for that gate.

The legacy format v1 determinism comparison explicitly generates a temporary
`army.raw.db` through the programmatic paired-export interface. See the
[format v2 contract above](#current-paths-and-behavior); the normal current
manifest and runtime set do not require or retain a raw sibling.

PDFs and wiki snapshots are research sources, not Army-pipeline inputs. The
curated rules contract records the local reviewed artifact plus its upstream source URL;
`curated/README.md` owns the current format version and validation rules. PDF citations use
printed pages. Archived wiki sources bind to an
exact timestamped ZIP/hash and citations use archive members; exact pinned wiki
revisions remain URL-backed sources.

The [local PDF revision inventory](../docs/n5-source-history.md#local-pdf-revision-inventory-2026-11-06)
records available rules, FAQ and ITS revisions, their exact hashes and renamed
locators. Additional local revisions are research evidence until explicitly
reviewed and selected; they do not automatically replace cited publications.

Official Corvus Belli news posts can provide **dated, supplementary publication-change
and clarification evidence**, separate from the underlying rules, Army, FAQ, and ITS
sources. The relevant N5.3 release announcement is
<https://infinityuniverse.com/en/news/infinity-rules-update-5-3>, published **2026-09-01**.
It contains distinct Army and N5.3 rules changelogs, plus ITS Season 18 context.
Record the post URL/date and the applicable changelog scope when citing a change;
verify the actual rule or profile against the corresponding versioned primary source
before changing maintained gameplay data. This web URL is a reference, not a
byte-pinned local artifact or a new implicit build/network dependency.

Use [N5 source and update history](../docs/n5-source-history.md) for the indexed
official notices, the historical Army backup source, and the mandatory cross-source
research procedure. Current Army/PDF/FAQ/Wiki evidence and historical sources must
be versioned separately; neither a blog post nor a third-party Army backup
establishes current gameplay truth by itself.

## Snapshot provenance contract

The standalone
[InfinityDB-army-acquisition](https://github.com/frankysan/InfinityDB-army-acquisition),
[InfinityDB-wiki-acquisition](https://github.com/frankysan/InfinityDB-wiki-acquisition)
and [InfinityDB-symbol-tools](https://github.com/frankysan/InfinityDB-symbol-tools)
producers write version-3 `InfinityDB snapshot provenance` documents under the
selected working directory's `manifests/snapshots/`. Producers hand off only immutable
source ZIPs and their matching manifests. InfinityDB's offline
`tools.data.army_snapshot_source` verifies acquired Army ZIPs; the normal build,
serve and Docker workflows never install or run the external producers. Version 3 retains the logical content and exact
archive identities introduced in version 2 and adds `source.dataChangedOn` for
Army snapshots. Version-1 and version-2 manifests remain valid historical
provenance.
Wiki acquisition is fail-closed for required content: if any required eligible URL or required
MediaWiki enumeration request cannot be fetched, the run reports the failed URLs, publishes no
archive or snapshot provenance, and preserves the partial crawl under `work/wiki/`. Optional site
chrome/project links that are not part of the mirrored content contract—such as `/favicon.ico`
and configured MediaWiki project namespaces—are reported as ignored rather than failures. Infinity
Wiki crawls are language-scoped: English is the default, Spanish is selected explicitly,
same-language pages are mirrored, and cross-language assets are included only when an included
page references them. Human Sphere is currently English-only; its MediaWiki-enumerated
main-namespace page inventory is the required content contract, so orphaned content pages remain
covered while stale link-discovered HTTP 404s do not block publication. Human Sphere Talk pages and
site-service endpoints are also ignored as non-content, while transient/server failures and any
failed API-enumerated page remain fatal. Requests use a source-specific courtesy delay. Only a
complete successful crawl becomes an immutable wiki snapshot.

The manifest filename mirrors the archive label with a `.json` suffix. Version 2
and later store two separate SHA-256 values:

- `snapshot.contentSha256` identifies the logical snapshot from normalized
  relative member paths plus member bytes. ZIP timestamps, permissions,
  compression method/level, entry order, comments, and other container metadata
  do not affect this identity.
- `snapshot.archive.sha256` identifies the exact ZIP byte stream and remains the
  integrity check for the physical artifact.

Snapshot ZIP creation also normalizes member ordering, timestamps, permissions,
comments, and extra fields and uses a fixed DEFLATE profile, so archives created
by the same implementation from identical files are byte-for-byte reproducible.
The logical content hash remains independent of compressor implementation details.
Generated JSON serialization is deterministic.

Persistent paths are stored only when the file is inside the project root, and
then use portable project-relative POSIX form. Machine-specific absolute paths
are never written. A repeated attempt to write identical provenance for the same
manifest label is idempotent only when its complete UTF-8/LF bytes match;
different line endings also count as a conflict. New manifests use exclusive
sibling `.json.tmp` staging followed by a non-replacing hard link. Symlink
destinations, occupied staging and filesystems without hard-link support fail
closed; there is no overwriting fallback. Only this invocation's staging is
cleaned up. Acquisition transactions use `write_snapshot_manifest(require_new=True)`
and reject even an identical pre-existing or concurrently published manifest:
rollback must never delete another run's output. The default writer API retains
idempotent reuse for callers that do not claim transactional ownership.
Reacquiring the same logical content under a different
archive label may therefore produce another provenance record with the same
`contentSha256`, even if the exact archive SHA-256 differs.

Symbol snapshot provenance also records the hash of the Army source artifact.
The external producer records its stage inputs and outputs in SHA-bound receipts;
InfinityDB verifies their chain before preparing a candidate. The tracked
publication manifest owns each published SVG path/SHA-256, runtime Army,
Unit/profile and static mappings, and the compact Army source archive identity
used to bind the tracked database during deployment. Historical in-tree
`army-symbol-build.json` states are evidence, not resumable processing inputs.

The human annotation contract is documented in
[`curated/snapshot-notes/README.md`](curated/snapshot-notes/README.md). Snapshot
notes are not application/runtime inputs. Their version-1 contract uses the exact archive SHA-256;
logical-content identity in acquisition provenance does not change that maintained binding.

Army JSON `version` values are per-document Corvus Belli source revisions, not
InfinityDB snapshot versions. Their evidence-backed interpretation and the
required distinction between source revision and snapshot acquisition date are
documented in [`docs/data-model.md`](../docs/data-model.md#army-source-revision-interpretation).

### Army snapshot reconciliation

For every new Army snapshot, reconcile source discrepancies **before promoting
its runtime publication**. This is part of normal Army integration, not a
separate exhaustive review of every unchanged rule or profile.

1. Pin the previously published and incoming ZIP/manifest pairs by archive
   SHA-256 and source revisions. Generate the [structured snapshot diff](#army-snapshot-diff-reports)
   for these explicit endpoints and review the semantic contents of Army lists
   and shared metadata, ignoring JSON object-property ordering.
2. Recheck Army-dependent entries in the
   [official source clarification register](../docs/official-source-clarifications.md)
   against their exact affected source identities. Record confirmed corrections,
   continuing discrepancies, changed scope and new evidence in the owning
   register entry. Retain historical evidence; close a discrepancy only when
   an applicable official source establishes the correction or ruling.
3. Review changed source relationships, unresolved references (including
   Army-local Fireteam/FTO targets), unreviewed variant signatures and
   added/removed variant groups. Investigate new anomalies and disappearances
   individually; an unchanged normalization-warning count does not establish
   that the discrepancy inventory is unchanged. Distinguish actual source
   conflicts from ordinary data updates and application defects.
4. Before the complete rebuild, revalidate every snapshot-bound curated
   correction against the incoming source, including exact owner coordinates,
   names and relevant values. Update its source binding only where the evidence
   still supports it; retire superseded corrections and preserve prior provenance
   in Git. Never carry a correction forward merely by changing its archive hash.
5. Reconcile affected publication expectations, player-facing caveats and
   source-parity tests. Run relevant semantic audits and focused checks, then
   normal complete-build and release validation. Record genuine unresolved
   player-relevant questions without inventing gameplay effects.

Follow the [source-reconciliation workflow](../.agents/skills/infinity-source-reconciliation/SKILL.md)
for evidence and interpretation. Keep substantive findings in their existing
canonical owners; do not create a second discrepancy register or a recurring
release audit diary.

### Army snapshot diff reports

Generate a private, deterministic, version-1 `InfinityDB Army snapshot diff`
JSON report using the previously published and incoming Army ZIP/manifest pairs:

```powershell
.venv\Scripts\python.exe -m tools.data.compare_army_snapshots "local/data/raw/army/JSON OLD.zip" "local/data/raw/army/JSON NEW.zip" --before-manifest "local/data/manifests/snapshots/JSON OLD.json" --after-manifest "local/data/manifests/snapshots/JSON NEW.json"
```

The labels above are placeholders for explicit retained archives. The command
verifies both manifests and archives offline, requires matching source languages,
and writes under ignored `local/data/reports/army-snapshot-diffs/`. The default
filename is the ordered pair of exact archive SHA-256 values. Use `--output`
within that directory to retain another run; existing files are never overwritten.
The console prints the report identity, counts and SHA-256.

Reports retain both archive and logical content identities (when present), exact
manifest and member hashes, source revisions and member coordinates. They reuse
the historical comparison and effective reference projections:

- `comparisons` retains observed source-field changes with typed before/after
  values, classifications and record-key paths. Army documents are matched by
  exact member name; member appearance or disappearance is not a canonical
  Unit addition or removal.
- `metadataChanges` preserves shared catalog record differences and unknown
  fields without guessing weapon-mode identities. Shared reference metadata
  findings and reference-shape issues retain uncertainty in Army contexts.
- `effectiveReferences` compares changed reference fields across stable
  single-profile groups and same-key loadouts; it distinguishes lost/gained
  effective occurrences from equivalent occurrences and explicit review cases.
  A profile-to-loadout move is not automatically neutral. Catalog definition
  changes are separate, and ambiguous relationships, rekeys and unsupported
  contexts are not promoted into confirmed gameplay changes.

Reports compare the selected endpoint observations, not all intermediate source
states or official publication dates. They are review evidence, not a curated
changelog, and do not replace the remaining reconciliation steps. Curated
[snapshot notes](curated/snapshot-notes/README.md) remain the human interpretation;
neither reports nor notes become runtime inputs.

To review a selected pair in the browser, enable Developer mode and open
**Army snapshot comparison** (`/snapshot-compare`). Choose the generated
version-1 JSON report using the local file picker. The screen shows both
endpoint identities, recorded provenance, scope limitations, appeared,
disappeared and updated source records, effective occurrence changes and
unresolved reference evidence. Filter by source member, change kind,
classification or source-coordinate text; expand an entry for exact before
and after values (including missing versus null) and the original report
record.

The browser reads only the explicitly selected report (up to 64 MiB)
in memory. It does not read the source ZIPs, access a server-side report
directory, upload or persist report contents, or independently verify
the source hashes. Report generation and verification remain the offline
command above; the browser renders its existing semantics rather than
implementing another comparison engine. Developer mode controls discoverability,
not access to any private server-side data.

### Cross-repository acquisition handoff (P5.3)

Optional acquisition may run from a different Git repository or machine.
Its supported handoff to InfinityDB is **a complete immutable ZIP plus
its version-3 snapshot provenance JSON**, not a Python module import
or an on-disk crawler work tree. The receiving checkout supplies both
paths explicitly and verifies the hashes with
`infinity_db.snapshot_provenance.load_snapshot_manifest(path, archive=zip_path)`.
The manifest's `archive.path` is an optional producer-relative locator,
not an instruction to read from the producer's directory. The exact
archive SHA-256 and logical `contentSha256` remain authoritative
after copying or renaming the ZIP. Incomplete acquisitions are not
handed off; changed bytes and missing or mismatched provenance fail
closed. The portable copy/rejection contract is tested for Army, Wiki
and symbol snapshot types in `tests/test_snapshot_provenance.py`.

An explicitly selected archive may therefore live under a different local
layout while its unchanged manifest still names the original producer-relative
path. Do not rewrite the manifest to match the receiver or search other roots
using its path field. The pinned Army build selector additionally requires
the original archive and matching manifest basenames, Army/en identity and
source-revision metadata; the generic provenance reader's hash checks do not
replace that stronger build-input contract.

### Routine update preparation

The maintenance interface `tools.data.update` wraps source preparation and
produces a pinned review without changing runtime data or published symbols.

```powershell
python -m tools.data.update prepare --run RUN-ID --acquire-army --acquire-symbols
python -m tools.data.update status --run RUN-ID
python -m tools.data.update apply --run RUN-ID --approve-sha256 REVIEW_HASH
python -m tools.data.update resume --run RUN-ID
```

It accepts the source preparation options below. Use `--recorded-army`
instead of acquisition or a producer snapshot to reuse the exact source of
the current runtime. It supports local curated changes without either
external producer, or symbol processing for the recorded Army.

The review at `local/work/updates/RUN-ID/prepared.json` pins the source
handoff, Army endpoint comparison, maintained build input fingerprints,
history identity and symbol candidate (if selected). The symbol comparison
includes the compatibility aliases that promotion would install, rather
than treating those as removed assets. Resume uses the originally selected
inputs, and status verifies existing review evidence.

A `no-change` result requires the selected Army, prospective publication,
maintained input envelope and accepted history to match the current build,
and the complete runtime set to pass validation. It describes only the
selected local inputs, not remote sources that were not acquired. A different
Army archive requires a matching symbol publication, a verified direct N5
history endpoint and explicit correction/clarification reconciliation.
Preparation automatically builds a history candidate if necessary, and
surfaces identity and same-day ambiguity findings for review. Missing
symbol or reconciliation prerequisites remain blockers.

Changed-Army preparation also writes `loadout-reconciliation.json`, comparing
the maintained equipment corrections against exact Army member, Unit, group and
loadout coordinates. The conservative first implementation compares the whole
owning Unit and relevant catalog evidence (including alternate loadouts and
local extra definitions). Attached Peripheral references resolve through exact,
unique Army-local definitions, ignoring only the source ID. Changes to unrelated
Peripheral definitions no longer trigger review; changed or ambiguous referenced
definitions remain unresolved. Unchanged evidence permits renewal, an exact newly supplied
unqualified occurrence permits a retirement proposal, and other changes remain
unresolved. The report pins both verified endpoint manifests and the original
curated document. A complete candidate is written separately as
`loadout-capabilities-candidate.json`; original human review text is preserved
for renewed facts. Preparation never changes maintained curation.
The reviewed candidate can be installed atomically during approved application
and resumed only from the original or exact candidate bytes. Changed-Army
application requires resolved reconciliation findings across all inventories;
no automatic closure of official clarification entries is implied.

Changed-Army preparation writes `clarification-reconciliation.json`, pinning
the official clarification register and both verified Army endpoints.
The Army evidence adapters compare exact qualified Skill/Equipment owners
and local extras, weapon modes and local definitions, unresolved Fireteam
members and FTO loadout candidates, and Reinforcement links and Commlink
occurrences. Register entries unrelated to Army remain outside this scope;
new unclassified entries, missing evidence and changed values require review.
A source qualifier disappearing is a proposed correction to investigate, not
an official answer. No register status is changed by the tool. The prepared
review blocks application on the individual SRC IDs requiring review.
Locally reviewed deltas are recorded in
`config/validation/army-clarification-reviews.json`, keyed by SRC ID, directed
archive pair and SHA-256 of the complete typed finding. A new or changed
finding requires a new decision. These decisions acknowledge update evidence;
they do not answer the publisher questions. Prepare a fresh run after editing
the decision inventory; prepared runs pin it.
`tools.data.reconcile_army_clarifications` also supports standalone
comparisons with the same endpoint and run arguments described below.

The September 29 to November 25 comparison covered all 34 entries: 14 outside
Army scope, 16 unchanged evidence projections and four review findings
(SRC-009, SRC-017, SRC-021, SRC-033). The unresolved Fireteam inventory grew
from 16 to 17; AP Thunderbolt and Kobra Pistol metadata was unchanged but local
catalog contexts changed; the Infiltration qualifier count remained five
despite changed owner evidence. All four findings have now been reviewed:
Shadowcrow's FTO mismatch is already recorded in SRC-009; six new AP Thunderbolt
catalog entries and one Kobra Pistol catalog entry leave global weapon profiles
unchanged; Casanova's fixed Infiltration PH changed from 15 to 16, without any
change to the five bare ReRoll owner records. The directed endpoint review
accepts those exact deltas with no outstanding clarification blockers.

Changed-Army preparation also writes `anomaly-reconciliation.json`. The
normalizer runs against both verified endpoint archives using the maintained
identity configuration. Complete typed warning records are compared as a
multiset; anonymous references, missing catalog definitions, relation Unit
placeholders and unresolved Fireteam members additionally retain exact source
coordinates. New or changed warnings or coordinates require review. The
historical count ceiling remains an independent validation gate. A Category
placeholder's first-reference reason may change without a material warning
change only when all its actual reference coordinates and values are identical.
Both raw warning records remain in the report. The staged and installed Army
databases must contain the exact incoming warning inventory.
`tools.data.reconcile_source_anomalies` supports standalone endpoint comparisons
and optional `--database` verification.

The September 29 to November 25 comparison found 116 warnings at both endpoints,
115 identical warning records, one equivalent Category 0 first-reference change
and 201 unchanged source coordinates. The installed November Army database
matched the incoming inventory; no anomaly blockers remained.

For independent retained-source investigation, both
`tools.data.reconcile_loadout_capabilities` and
`tools.data.reconcile_peripheral_identities` accept explicit `--before`,
`--before-manifest`, `--after`, `--after-manifest` and `--run` arguments.
They write immutable private reports under `local/work/`; the latter accepts
`--database` to inspect materialized Peripheral coverage without modifying it.
The Peripheral audit compares uniquely equivalent Army-local definitions
ignoring only the source ID, together with exact matched group and attachment
context and referenced Skill/extra definitions. Standalone Unit and Controller
evidence is compared separately. Equivalent findings are review evidence,
not permission to activate a new curated source. New definitions, ambiguous
matches and changed context remain visible.

Unified preparation includes Peripheral reconciliation whenever the selected
Army lacks a reviewed binding, even for an unchanged Army archive. It uses
the reviewed baseline or, for recovery from an unbound runtime, the sole
retained reviewed source; ambiguous baseline selection blocks preparation.
It pins the original document, both verified sources, the occurrence inventory
and the renewed candidate under the update run. New or changed Peripheral/
Cyberplug occurrences without equivalent evidence block the update. Approved
application installs only the exact candidate before the staged build;
interrupted application accepts only original or approved candidate bytes.
The staged and installed Army databases must carry matching curated metadata
and complete materialized relationship coverage. Repeated renewals retain the
historical bindings without accumulating source suffixes in mapping IDs.

The September 18 to November 25 comparison recovered all 279 embedded
definitions after ID churn. Of these, 266 had equivalent full evidence; the
remaining 13 (Minimus, Jandab, Go-Bot and Skurgot) retained their exact identity,
attachment and subtype evidence despite changes to other gameplay properties.
The 17 Unit-backed mappings and four Controller records also retained their
compared evidence. The reviewed candidate preserves the original September
bindings and adds 300 November bindings. Use `--prepare-candidate`,
`--approve-review-sha256` and `--reviewed-on` after reviewing the immutable
report; optional `--normalized` and `--base-database` must identify a verified
matching export generation for candidate Army export validation. The real
candidate export materialized 56 entities, 279 embedded mappings, 17 Unit-backed
mappings, four Controller records and eight target edges. At that stage the candidate
remained private; the maintained runtime was subsequently updated as described below.
The rekey-aware loadout comparison also renewed all three KISS! corrections
against the September 29 endpoint.

The retained November 25 combined source run passed in 338.8 s (resume:
5.3 s); the independent candidate preparation took 18.2 s and reproduced
the accepted publication manifest. The unified review classified both this
run and recorded-Army-only preparation as no-change.

Preparation and pre-approval resume also generate the immutable
`review-index-v1.json`, bound to the exact `prepared.json` SHA-256.
It indexes material Army source coordinates (representation-only changes
remain in the full diff), artwork and mapping deltas, unavailable assets,
history ambiguities, correction reconciliation reports and build inputs.
The printed `reviewSummary` gives counts; the index retains exact report pins
and coordinates. Omitted symbol acquisition is explicitly marked unselected.
Inspect or regenerate the same index with
`python -m tools.data.update review --run RUN-ID`. Add `--artwork` to create
`artwork-review.html` using the existing offline artwork reviewer against the
verified alias-expanded preview. It displays changed pairs and removed URLs;
added assets and mapping-only changes remain in the index. The HTML report is
not an approval and is created exclusively, without overwriting earlier review
evidence. Changed inputs refuse inspection; prepare a new run. No additional
UI or per-item approval store is required. The prepared candidate remains the
only application authority.

After reviewing the findings and candidate, use the printed
`preparedSha256` as `REVIEW_HASH`. Stop serving the checkout before applying
a changed update. Apply refuses blocked reviews or changed inputs and records
the exact approval. It skips promotion and rebuilding for no-change results.
For changes it reuses the existing symbol promotion transaction, requiring the
approved alias-expanded preview, selects the reviewed history corpus when
extended, and builds the complete runtime set in the run's ignored
`runtime/` directory. Only validated, source-bound database
files are installed. Each file replacement is atomic, not the whole set;
keep serving stopped until application succeeds.

If interrupted, use `resume` with the same run ID. Before approval this
continues preparation; after approval it continues application, recovering an
interrupted symbol transaction, reusing completed promotion, history transfer
and staged database outputs, and refusing unrelated runtime-file changes.
A failed build after successful promotion leaves the new source selections
and previous databases in place; resume the approved build before serving,
or deliberately restore the previous history selection and publication
from Git and the retained promotion backup. Do not change
maintained inputs or run another application concurrently during recovery.
The final `applied.json` records the publication and four runtime file hashes;
status checks these identities. No Git commit, release or deployment is
performed.

#### Retained-source update acceptance (2026-11-30)

The isolated September 29 to November 25 Army and symbol forward replay
passed: baseline build 244.15 s, prepare 49.22 s with no blockers, and
approved apply 301.32 s. All four runtime databases validated, all 300
reviewed Peripheral bindings and three loadout corrections were restored,
and the Shadowcrow Operator symbol was added. Status and repeated application
verified the same receipts. Both history endpoints were already accepted;
append-only intake and semantic regeneration were independently exercised.
The maintained runtime, publication and curated files were not changed.
The retained replay records the prepared review SHA-256
`d5022cc8473526d2d44590f05379bbd9da3fac6614afe799d20dbb71714963c0`,
applied build set `0d4dcabc405aaf19c16588a8e5c4823d590cf77729b1488ca57fc57879c7af57`
and publication SHA-256 `66b86773021ebf77da7abe947b49b0e01c9de46061449cdd1aadba432401f5c7`.

The consolidated review was independently exercised retrospectively against
the exact pre-promotion manifest in the verified transaction backup: 157
gameplay candidates, 461 other findings, 927 representation-only changes,
212 effective occurrence changes, 71 equivalent occurrences, 69 effective
reference findings, one added symbol, four mapping changes and no blockers.
A subsequent real no-change prepare, immutable review index, apply and repeat
passed without rebuilding or replacing runtime files. This was not a fresh
combined application through the new review CLI. The retrospective and
no-change checks together took 47.07 s.

The history browser verifier passed all ten desktop/mobile checks across five
representative Units (738 embedded payloads, 161 general entries, 3,047 Army
entries and 250 unmatched entries). The focused orchestration, reconciliation,
history and publication regression suite passed 161 tests. Data-only rebuilds,
artwork-only changes and interruption/resume are covered by fixtures rather
than separate real-source applications. Routine updates now use one prepare,
one exact-hash apply and optional targeted review; the previous operator
interaction count was not independently timed. Full live source acquisition
was not repeated; network routing and bounded HTTP revalidation were tested.

The maintained Peripheral repair was completed on 2026-11-30 during v1.3.1
release preparation, using the existing November 25 Army snapshot. The explicitly
approved review renewed all 300 bindings with no unresolved findings. The
complete runtime rebuild and independent deployment artifact verification passed;
both ITS databases and the symbol publication remained byte-identical.
The installed build-set identity is
`1ff7a7d763971b4aa265b40e8b0860b0396559421b45d31ae09d2bdaab26251b`.

### Routine source preparation

Run the explicit maintenance command from InfinityDB, using its development
environment. The acquisition and symbol producers remain separate repositories
and are invoked using their own Python environments.

```powershell
python -m tools.data.prepare_update_sources --run RUN-ID --acquire-army --acquire-symbols
```

For a retained Army producer snapshot, replace `--acquire-army` with
`--snapshot "JSON YYYYMMDD-HHMMSS"`. Omit the symbol option for an Army-only
handoff; alternatively, use `--raw-archive PATH` for an offline symbol run
with a raw ZIP and its matching manifest/report already present. Relative raw
archive and override paths are relative to the symbol producer checkout.

The default producer roots are the adjacent InfinityDB-army-acquisition and
InfinityDB-symbol-tools repositories. Override them with `--army-root` and
`--symbol-root`, and select other Python interpreters with `--army-python`
and `--symbol-python`. The default interpreters are the respective local
virtual environments. The routine runner defaults to four symbol workers
(`--jobs` overrides this). New symbol runs reuse eligible duplicate renders and
compression results in the producer's `local/cache/symbols/` directory.
Use `--no-symbol-cache` for a fresh uncached comparison. Text conversion is
uncached by default; `--symbol-http-cache` explicitly enables strong ETag
revalidation with `--acquire-symbols`. This saves transferred SVG bytes, not
requests. The selection is pinned in run settings, including on resume;
legacy runs without cache settings retain their original behavior. The cache
is disposable and initially cold; every new run still produces a complete
verified handoff. The November retained-source integrated benchmark passed
independent publication verification with 390.74 s cold / 118.13 s warm.

The command records the exact selection in
`local/work/updates/RUN-ID/settings.json`. Live Army acquisition uses a fresh
isolated directory in the Army producer; the selected pair is pinned before
being imported through the existing no-clobber snapshot importer. The symbol
plans are generated from the verified imported Army and maintained inputs,
then passed directly to the symbol producer. The resulting `sources.json`
pins the imported pair, selection, and complete symbol handoff (when requested).
No runtime data or artwork is promoted.

Repeat the same command with `--resume` to reuse the selection and completed
producer stages. Changed inputs or settings require a new run ID; no directory
search for the latest snapshot is performed. Only the explicitly selected
acquisition options can perform network requests. Never run two preparations
for the same ID concurrently. The symbol handoff must still pass independent
candidate preparation.

The current producer contracts are:

- **Army:** `JSON YYYYMMDD-HHMMSS.zip` with one `metadata.json`
  and validated per-faction `<id>-<slug>.json` documents. Manifest
  type `army` includes source URL/language, acquired timestamp,
  document count and `source.dataChangedOn` derived from the contained
  source revisions. Two download passes must agree before publication.
  The offline importer remains in InfinityDB; external acquisition
  must not choose a rules interpretation or rebuild runtime databases.
- **Infinity Wiki / Human Sphere:** `WIKI-<language> ...zip` or
  `HUMAN-SPHERE ...zip` containing complete, portable relative
  HTML/asset paths and optional `_history` revision data. Manifest
  type `wiki` pins the source URL, language, acquired timestamp
  and file count. Required-page failures must not publish an archive.
  The archived pages remain research inputs, never an implicit
  runtime/source-authority update.
- **Symbols:** `SYMBOLS ...zip` plus type `symbols` provenance
  bound to its input Army artifact by `inputArtifact.sha256`.
  `InfinityDB-symbol-tools` owns raw acquisition, reviewed SVG overrides, font alias/substitution,
  text-to-path conversion, duplicate detection and compression.
  InfinityDB remains responsible for authoritative source selection,
  semantic/browser identity mappings, final static asset placement
  and `symbol-publication.json`. Browser UI font packaging
  (`prepare_web_fonts.py`) is separate from SVG font substitution.
  As preparation, `tools.symbols.export_symbol_source_plan` can explicitly
  generate a **read-only** v1 request plan from a verified Army ZIP,
  the pinned static declarations and legacy identity configuration.
  It records only sorted approved URLs, selected archive paths and
  the input Army file's name/SHA-256. The independent
  [InfinityDB-symbol-tools](https://github.com/frankysan/InfinityDB-symbol-tools)
  validator can check the plan and input bytes offline. An explicit
  `infinity-symbol-source --acquire` in the standalone repository now
  produces a deterministic raw `SYMBOLS ...zip`, its Army-bound v3
  snapshot provenance and a separate `.raw-report.json` of acquired
  and HTTP-404-unavailable source URLs. The request plan is **not**
  snapshot provenance and does not confer source authority by itself.
  Use `tools.symbols.verify_raw_symbol_handoff` in InfinityDB to verify the
  complete external ZIP/manifest/report against the pinned Army ZIP
  and source plan. The former in-tree acquisition, override and processing
  commands have been retired. Normal database builds do not acquire assets.
  For separate override processing, `tools.symbols.export_symbol_override_lookups`
  generates a SHA-pinned URL-to-override-path plan. The standalone
  `infinity-symbol-overrides` command can then create an intermediate
  `EFFECTIVE-SYMBOLS ...zip`, its v3 Army-bound provenance and a
  version-1 effective report recording raw/upstream, override and
  effective SVG identities. `tools.symbols.verify_effective_symbol_handoff`
  checks that chain independently, optionally against local reviewed
  override files. The standalone `infinity-symbol-preflight` and
  `infinity-symbol-font-audit` commands now produce matching legacy
  audit report formats plus immutable, hash-pinned stage receipts.
  These audit steps do not modify the effective SVG ZIP or promote it
  to publication-ready status. The standalone
  `infinity-symbol-duplicates` stage now consumes the passed font
  audit and produces canonical SVG mappings, the three existing
  exact/visual duplicate CSVs and a hash-pinned stage receipt
  containing renderer/version/settings. Render failures remain
  visible and fail the receipt instead of claiming visual coverage.
  `tools.symbols.verify_symbol_duplicate_handoff` verifies its byte, path,
  summary and receipt evidence independently, but cannot establish
  visual equivalence without rerendering. External text-to-path conversion
  and render-validated compression now provide immutable canonical ZIPs,
  reports and receipts. The [matched-input processor comparison](https://github.com/frankysan/InfinityDB/blob/4774abde079a0e91ea87c9ee417c4ca1e2429403/docs/testing.md#p57-matched-input-symbol-processor-parity)
  passed; [candidate preparation](#external-processed-symbol-publication-candidates)
  consumes that handoff without running graphical processors. The
  [accepted cutover](https://github.com/frankysan/InfinityDB/blob/4774abde079a0e91ea87c9ee417c4ca1e2429403/docs/testing.md#p57-accepted-symbol-publication-cutover)
  completed artwork, browser and hosting review.

The *format* and verification contract stay owned by InfinityDB's
snapshot-provenance module. An extracted producer must emit compatible
bytes/fields and pass consumer-side conformance tests without importing
InfinityDB at runtime. No source downloader, network access or external
Git checkout is required for `infinity-db build`, `serve` or Docker
packaging. Raw third-party files remain untracked and separately
licensed; this handoff does not grant redistribution permission.

## Symbol build lifecycle

This file owns the current acquisition/build-state and publication lifecycle for symbol artifacts.
[`docs/architecture.md`](../docs/architecture.md) defines only the subsystem boundary, while
[`docs/data-model.md`](../docs/data-model.md) defines runtime identity/persistence semantics.
Implementation details remain in the symbol tooling, and unfinished lifecycle work belongs in
[`docs/TODO.md`](../docs/TODO.md).

### External processed symbol publication candidates

**Project domain:** Data processing

`python -m tools.symbols.prepare_symbol_publication` prepares an offline candidate from
the external producer's v1 processing handoff. It uses InfinityDB's semantic mapper,
rederiving authoritative Army references and approved
source/override lookups from the selected Army snapshot and maintained inputs.
It requires neither the external Python package nor installed renderers,
converters or fonts.

```powershell
python -m tools.symbols.prepare_symbol_publication --source-plan SOURCE_PLAN.json --override-lookups LOOKUPS.json --army "JSON YYYYMMDD-HHMMSS.zip" --army-manifest ARMY_MANIFEST.json --raw-archive "SYMBOLS YYYYMMDD-HHMMSS.zip" --effective-archive "EFFECTIVE-SYMBOLS YYYYMMDD-HHMMSS.zip" --stage-reports STAGE_REPORTS --processed-root PROCESSED_OUTPUT --font-aliases font-aliases.json --output local/symbol-candidate
```

For routine updates, the standalone `tools.run_pipeline` command in
InfinityDB-symbol-tools generates the complete handoff and a v1
`handoff/inputs.json` selection. Prepare the candidate directly from that
selection, or select the exact named sibling producer run:

```powershell
python -m tools.symbols.prepare_symbol_publication --producer-run RUN-ID --output local/work/symbols/RUN-ID/candidate
```

The default producer root is the adjacent InfinityDB-symbol-tools repository;
`--producer-root` selects a different checkout. For an arbitrary layout,
use `--inputs PATH-TO-INPUTS.json`. Both forms use the same input contract
as promotion. They are mutually exclusive with individual artifact paths.
No newest-file discovery, acquisition or processing is performed by the
consumer. See the [producer guide](https://github.com/frankysan/InfinityDB-symbol-tools/blob/main/README.md#full-pipeline)
for invocation and resume.

The reusable runner was verified with the 2026-11-25 Army/raw inputs:
1,102 effective and 808 canonical SVGs, 107 text conversions. Effective,
canonical and compressed ZIPs and the consumer candidate publication
manifest matched the earlier production run byte for byte. With four
workers, the complete offline run took 405.9 s and a fully completed
resume took 0.7 s (compression: 271.6 s versus 676.9 s with two workers
in the earlier run). These are observed Windows timings, not a general
performance guarantee. No publication was promoted by the acceptance run.

Select actual immutable paths. Each raw/effective ZIP's same-directory `.json`
manifest and `.raw-report.json` or `.effective-report.json` companion must be
present. `--stage-reports` selects the preflight/font/duplicate receipts and
reports, with duplicate CSVs under `duplicates/`. `--processed-root` selects
`CANONICAL.zip`, `COMPRESSED.zip`, both final stage receipts and their conversion
and compression CSV/JSON reports. `--font-aliases` must select the exact bytes
pinned by the producer, even when another JSON file has equivalent content.

For a standalone check of the processed handoff, select its seven actual files:

```powershell
.\.venv\Scripts\python.exe -m tools.symbols.verify_processed_symbol_handoff `
  --canonical-archive CANONICAL.zip --conversion-receipt CONVERSION-STATE.json `
  --compressed-archive COMPRESSED.zip --compression-receipt COMPRESSION-STATE.json `
  --compression-report COMPRESSION-REPORT.csv --candidates-report CANDIDATES.csv `
  --run-report COMPRESSION-RUN.json
```

This check does not rerender artwork or approve a publication. Candidate
preparation invokes it alongside the other source and stage checks.

The consumer independently verifies raw/effective provenance and override
decisions, passed preflight/font/duplicate evidence, source-to-canonical
identity, conversion input hashes and successful CSV coverage, and compressed
member hashes/structure. It joins each stage to the same immutable source and
checks that all selected inputs remain unchanged during preparation.
Canonical and publication paths use the existing Unit/Peripheral ownership,
profile identity and collision rules; raw source IDs never invent a new owner.

The destination must be new. It contains `static/`, the current v2
`symbol-publication.json` and `candidate-evidence.json` with input hashes and
the publication-manifest hash. Validation or mapping failure installs no
candidate; a failed installation rolls back its new directory. Existing output
is never replaced. Input archives, tracked static assets and runtime databases
remain unchanged.

A prepared candidate is available for artwork, URL/mapping, browser and hosting
review. It does not approve graphical changes against the tracked publication,
promote a release or rebuild embedded mappings.
The normal build/serve/Docker path continues using the tracked publication.

### Offline publication artwork review

**Project domains:** Data processing, Project infrastructure

`tools.symbols.build_symbol_artwork_review` compares explicitly selected current and
candidate publications without processing or promoting assets. First record
the expected SHA-256 values of the two selected v2 manifests from trusted
evidence. Computing a hash alone does not establish approval or provenance.
Replace the placeholders below with the selected paths and hashes; use a fresh
run directory under ignored `local/`:

```powershell
.\.venv\Scripts\python.exe -m tools.symbols.build_symbol_artwork_review --write-comparison `
  --comparison local\validation\symbols\publication\RUN-ID\comparison.json `
  --current-manifest CURRENT-MANIFEST.json --manifest CANDIDATE-MANIFEST.json `
  --expected-current-sha256 CURRENT_SHA256 --expected-candidate-sha256 CANDIDATE_SHA256

.\.venv\Scripts\python.exe -m tools.symbols.build_symbol_artwork_review `
  --comparison local\validation\symbols\publication\RUN-ID\comparison.json `
  --current CURRENT-STATIC --current-manifest CURRENT-MANIFEST.json `
  --candidate CANDIDATE-STATIC --manifest CANDIDATE-MANIFEST.json `
  --candidate-evidence CANDIDATE-EVIDENCE.json `
  --output local\validation\symbols\publication\RUN-ID\review.html
```

Comparison generation verifies both manifest formats and expected hashes and
writes a deterministic inventory of changed, added and removed paths. Review
generation checks that inventory against the same manifests, verifies each
embedded changed SVG and each removed SVG against its manifest, and rejects
unsafe paths, malformed SVGs, drift or existing output files. The optional
candidate evidence must bind to the selected candidate manifest; its recorded
input details are displayed, but the review does not rerun the handoff receipt
chain. `--provenance` may select a matching classification report; its pins
must include the same comparison, manifests and candidate evidence. The review
checks report format, coverage, asset hashes, cause values and summary; it does
not reopen or authenticate the attribution inputs. Establish the report's
provenance independently. The retired P5-specific audit is not a general
classifier for future external-only publications.

The self-contained page provides side-by-side/overlay views and filters for
changed artwork. Added paths are listed, not visually reviewed. Removed URLs
remain unresolved compatibility requirements even if their source identities
map elsewhere. Export decisions before closing: browser storage is not
automatic. Imports require the exact input fingerprint and replace the
decision set. Without independently verified provenance, classifications are
reviewer annotations, not established causes. The review does not accept
artwork, verify all unchanged/added asset bytes or approve semantic mappings;
use the candidate, compatibility and publication checks separately.
Retain the comparison, page, decision export and selected evidence for the
review's lifetime. The [P5 classification evidence](https://github.com/frankysan/InfinityDB/blob/4774abde079a0e91ea87c9ee417c4ca1e2429403/docs/testing.md#p57-override-provenance-classification)
describes the older, legacy-input-specific audit and its limitations.

### Accepted external symbol publication promotion

**Project domains:** Data processing, Project infrastructure

`python -m tools.symbols.promote_symbol_publication` consumes an explicitly accepted
candidate and the same `SymbolPublicationHandoff` file selections used to prepare
it. The promotion input JSON uses
`format: "InfinityDB symbol publication promotion inputs"`, `formatVersion: 1`,
the eight handoff fields (`source_plan`, `override_lookups`, `army`,
`army_manifest`, `raw_archive`, `effective_archive`, `stage_reports`,
`processed_root`) and `font_aliases`, each holding a local path. Relative paths
resolve from the working directory. Expected current and candidate manifest
SHA-256 values pin the replacement base and approved input.

The operation verifies the complete candidate asset inventory, reruns the existing
raw/effective/processed receipt verification and semantic mapping without any
graphical processors, and requires byte-identical candidate manifest/evidence.
It then copies approved compressed artwork and applies
`config/symbols/publication-compatibility-aliases.json`. Alias paths must be new,
portable published SVG paths pointing directly to an existing canonical target.
Aliases copy its exact bytes and hash; source/canonical/browser mapping keys are
unchanged. The v2 manifest's `compatibilityAliases` records the alias-to-target
map, and its published inventory/byte totals include those files. Startup's
embedded asset inventory therefore verifies compatibility URLs too.

The accepted P5 publication has **807 canonical SVGs / 808 published URLs**:
807 are browser-referenced and one is the former Seed Soldier URL,
`units/combined-army/512-shasvastii-seed-soldiers--1-2.svg`, backed by
`units/combined-army/512-shasvastii-seed-soldiers.svg`. A compatibility URL is
an additional physical publication file, not a new source identity.

Stop checkout serving before promotion. The operation requires a fresh transaction
directory under ignored `local/`. It retains verified previous bytes, the incoming
publication and a persistent journal before replacing the generated category
directories and manifest. Caught installation/validation failures, including
keyboard interruption, restore the previous publication. For a killed process
or interrupted rollback, use `--recover --transaction <same-directory>` before
serving; recovery verifies backups and refuses unrelated destination drift.
Retain the transaction until acceptance is complete. It is private operational
evidence, not a runtime input. A completed transaction is not an implicit rollback
request.

```powershell
.\.venv\Scripts\python.exe -m tools.symbols.promote_symbol_publication `
  --candidate CANDIDATE-DIRECTORY --inputs PROMOTION-INPUTS.json `
  --transaction local\operations\symbols\RUN-ID `
  --expected-current-sha256 CURRENT_SHA256 --expected-candidate-sha256 CANDIDATE_SHA256
```

Promotion replaces graphical publication only. Rebuild the **complete four-file**
Army/Rules/ITS set using the accepted manifest, validate embedded hashes/mappings
and deployment assets, then resume serving. Do not patch only the Army SQLite
rows or serve a mixed database/publication set. The
[P5 cutover evidence](https://github.com/frankysan/InfinityDB/blob/4774abde079a0e91ea87c9ee417c4ca1e2429403/docs/testing.md#p57-accepted-symbol-publication-cutover)
records the dated acceptance; hosted/release gates remain separate.
Acquisition, overrides, font conversion, duplicate detection and compression
are producer-owned; InfinityDB retains source planning, independent handoff
verification, semantic mapping and publication promotion.

Raw Army data, generated databases, PDF documents, wiki snapshots, and Corvus
Belli graphical assets are not covered by InfinityDB's MIT License. Corvus Belli
has explicitly permitted redistribution of the processed graphical publication used by this
non-commercial project. By project policy, the generated runtime databases are also distributed
only as part of the non-commercial InfinityDB application/release and remain outside the MIT
License. The tracked `data/generated/army.db` and `rules_n5.db` are therefore release artifacts,
while raw Army/wiki/PDF/source-symbol archives remain separate local provenance inputs. Review the
repository's
[third-party notices](../THIRD_PARTY_NOTICES.md) for the full boundary.
