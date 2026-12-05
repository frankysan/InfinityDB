# Architecture

**Project domains:** Project infrastructure, Data processing, Web backend, Web frontend, Deployment

This document owns InfinityDB's **system architecture**: engineering principles, subsystem
boundaries, durable cross-layer contracts, and accepted design direction. Detailed data semantics
belong in `docs/data-model.md`; browser component/layout rules belong in
`docs/web-design-guidelines.md`; artifact/provenance lifecycle belongs in `data/README.md`; concrete
unfinished work belongs in `docs/TODO.md`.

Unless a section is explicitly marked **Design direction**, it describes current behavior.

## Project goals

1. Maintain validated, queryable Infinity data while preserving the source/context needed to
   explain where each application fact came from.
2. Provide a fast, read-only web reference that connects Units, Armies, rules concepts, and their
   relationships without requiring users to reason about raw Army storage.
3. Keep acquisition, curation, generation, runtime serving, browser presentation, and deployment
   independently understandable and reproducible.

## Guiding principles

1. **Accuracy.** Prefer official sources and preserve uncertainty when evidence is incomplete or
   ambiguous.
2. **Flexibility.** Add useful ways to browse and understand the data without turning the project
   into a rules engine or list builder by default.
3. **Transparency.** Distinguish InfinityDB code/interpretation from external data, quoted text,
   fonts, and graphical assets.
4. **Privacy.** Collect aggregate operational information only; do not build visitor profiles or
   persistent tracking.

## Engineering principles

1. **Preserve source inputs.** Raw upstream data/assets are immutable inputs; transformations happen
   in separate working/generated layers.
2. **Never lose information silently.** Normalization, deduplication, filtering, and cleanup must
   preserve provenance and surface ambiguity or discarded structure explicitly.
3. **Code defines behavior; validated data defines maintained knowledge.** Aliases, mappings,
   exceptions, curation, and other independently maintained domain decisions should not be buried
   in consumer code. Generated manifests describe provenance/build state, not policy.
4. **One pinned input set per build.** Every generated artifact must be reproducible from explicit
   source identities, curated inputs, configuration, and project revision.
5. **Prefer explicit relationships over conventions.** Do not reconstruct semantic ownership from
   ID ranges, naming conventions, or UI assumptions when the relationship can be stored or derived
   centrally.
6. **Make semantic provenance explicit.** Source-native facts, source-derived facts,
   InfinityDB-owned abstractions, and presentation conveniences are different categories and must
   not be silently conflated.
7. **Rules are semantic evidence, not an application schema.** Model the rules concepts needed to
   explain and connect InfinityDB's reference data; do not attempt to encode the entire game engine.
8. **Build conservatively.** Fail closed on unsupported schema, ambiguous mapping, stale curation,
   or mismatched provenance rather than guessing.
9. **Separate responsibilities.** The project-domain boundaries in `docs/project-domains.md` are
   architectural boundaries as well as planning labels.
10. **Determinism and portability are artifact contracts.** Given the same inputs and declared
    toolchain, persistent generated artifacts must be byte-identical across supported platforms.
11. **Prefer build-time computation.** When all inputs to a deterministic transformation are
    known at database-build time, prefer storing its result in the runtime database set over
    repeating it per request or worker, when storage, build and maintenance costs justify it.
    See the [accepted design direction](#design-direction-build-time-materialization).

## Accepted workspace conventions (prospective, not a path migration)

New project-owned Git-ignored source material, research, run evidence and
intermediates should be organized under `local/` by domain, purpose, scope
and lifetime. The intended families are `local/data/`, `local/research/`,
`local/validation/`, `local/performance/`, `local/operations/`,
`local/work/` and `local/handoffs/`. Create categories when needed, not
empty trees or a `misc/` catch-all. Preserve exact upstream source names
and identities for immutable acquisitions.

New maintained developer/operator modules should be grouped by responsibility
beneath `tools/data/`, `research/`, `symbols/`, `browser/`, `testing/`,
`ci/`, `operations/`, `performance/`, `dev/` or `_shared/`, with
`tools/run_checks.py` and package `__init__.py` as the initial minimal
root exceptions. Existing modules and their imports/entrypoints are **not**
renamed by this policy; each requires a validated, atomic cutover.

The prospective conventions do not alter the currently implemented paths
below. Standard language/OS/editor caches, virtual environments, host secrets,
explicit test scratch, externally owned staging and the production
`metrics_history` volume retain separately justified ownership. Normal
checkout/installed-wheel serving, deterministic builds and Docker images
must never depend on accidentally present private `local/` contents.
Published databases, maintained configuration, reviewed curation, accepted
source/review records and symbol publication remain tracked. See the
[artifact lifecycle](../data/README.md#accepted-ignored-artifact-policy-prospective)
for naming and retention. The completed 2026-11-14 cleanup adopted the
directory conventions and migrated the supported tools and source readers.
Any remaining exceptional ignored material is owned by its existing
producer/operator workflow, not a new cleanup gate.

## System boundaries

InfinityDB has six engineering domains:

- **Acquisition** fetches immutable Army/wiki/symbol source snapshots and records provenance. It is
  explicit and networked; ordinary builds/tests are not.
- **Data processing** validates, normalizes, curates, derives canonical application identities, and
  produces deterministic runtime artifacts.
- **Web backend** opens validated runtime databases read-only and exposes application-shaped
  repository/API responses. It does not reconstruct build-time policy.
- **Web frontend** renders backend-owned semantics, local presentation preferences, and shareable
  browser state. It does not become a second normalization layer.
- **Deployment** packages one release's application code, tracked runtime databases, and processed
  graphical publication into an immutable production image.
- **Project infrastructure** owns CI, packaging, release orchestration, documentation conventions,
  and cross-platform validation.

The canonical ownership definitions are in `docs/project-domains.md`.

## Runtime targets

InfinityDB permanently supports two serving targets that share the same
read-only application/API and validated database models:

- **Directly from a checkout (local or self-hosted).** Run
  `infinity-db build --compact`, then `infinity-db serve` from the repository
  root. One offline build produces the complete `data/generated/army.db`,
  `rules_n5.db`, `its_16.db`, `its_17.db`, `its_18.db` and `casual_scenarios.db`
  set. Serving selects explicit `--db-dir`, then
  `INFINITY_DB_DB_DIR`, then the working-directory-relative default. Production
  WSGI requires that single environment setting. An invalid selected set fails
  closed. Stop the service before rebuilding its selected directory.
- **Docker for public internet serving.** The image copies those same six
  tracked databases directly into `/app/data/`, configured with
  `INFINITY_DB_DB_DIR=/app/data`. No host promotion directory, raw archive,
  curation or JSON publication is a serving dependency. Source/release checks
  verify recorded build-input freshness before image creation; runtime startup
  validates the built set independently of source files.

Both targets use the strict complete-set startup factory and shared validator.
Runtime cache identity includes the sorted active database filenames and their
exact SHA-256 values. A changed file or filename changes snapshot identity.
The [data lifecycle](../data/README.md) owns artifact paths and provenance;
[deployment](deployment.md) owns hosting. These development changes do not
authorize deployment or a release.

## Semantic provenance

Every nontrivial application fact should fit one of these classes:

- **source-native** — represented directly by an upstream Army/rules/wiki source;
- **source-derived** — deterministically inferred from explicit source relationships;
- **curated/reviewed** — maintained by InfinityDB from cited evidence where the source does not
  provide the needed application structure directly;
- **InfinityDB abstraction** — a project-owned concept introduced to make the combined data useful,
  such as logical Units or the General profile; or
- **presentation-only** — browser grouping, formatting, disclosure, or other UI structure that does
  not create new game semantics.

The implementation must preserve enough provenance to distinguish these categories. The detailed
identity and fact model is owned by `docs/data-model.md`.

## Maintained knowledge, generated state, and runtime artifacts

InfinityDB deliberately separates four kinds of repository data:

- `config/` contains validated maintained policy used by build/normalization logic.
- `data/curated/` contains human-reviewed source-derived knowledge and rules-reference content.
- `data/manifests/` contains publication/provenance state; the tracked symbol publication manifest
  is a release contract, while acquisition/build manifests are normally local generated evidence.
- `data/generated/` contains the six tracked runtime databases: `army.db`,
  `rules_n5.db`, `its_16.db`, `its_17.db`, `its_18.db` and `casual_scenarios.db`.
  Structured reference facts and symbol mappings are embedded.
  SVG/CSS/JS remain ordinary static files. Development intermediates and raw
  exports belong under ignored `local/work/build/`.

Runtime code must not reach back into raw archives or working-tree curation to reinterpret an
already-built database. Build-time configuration may be packaged for installed build commands, but
opening a runtime database remains independent of repository-relative build policy.

See `data/README.md` and `data/curated/README.md` for the concrete file contracts.

## Design direction: build-time materialization

**Accepted direction for v1.3.0; General profiles, composed Rules, search and catalogs implemented.**

The immutable runtime database set is the publication boundary. Move suitable
deterministic composition, enrichment and indexing from request handling into
the existing database build pipeline. The backend should primarily retrieve,
select, filter and present application-shaped data, rather than reconstruct it
on cold requests or maintain redundant per-worker caches.

Materialized projections are generated derivatives, never separately maintained
knowledge or replacements for authoritative normalized occurrences, curated
facts or their provenance. Build them from the complete pinned input set,
including applicable Rules/FAQ/ITS publications, configuration and symbols
when consumed. Keep composition semantics in one reusable implementation;
do not introduce independent build-time and runtime definitions. Rebuild
projections with their dependencies, validate their coverage and compatibility
with the selected database set, and preserve deterministic cross-platform
output. Use existing generated databases and build machinery unless a
measured need justifies additional infrastructure.

The first candidate is the General profile. Its four optional availability
flags (Mercenaries, Spec-Ops, Team Operations and Reinforcements) give
16 combinations per logical Unit. Army v33 publishes a complete selection
matrix and deduplicated General-profile payloads, preserving hidden rows
and raw shared-item buckets. Extended Explorer reads the appropriate
projections in one batch; Unit details use them to calculate specific-item
differences. An explicitly requested Army that changes the effective
selection still uses the shared runtime composer. The existing
[General profile contract](data-model-army.md#general-profile) remains authoritative;
both surfaces agree for equivalent selections.

Rules v18 additionally publishes composed current Rules records with
their contributions, citations, reverse relations and Army links, indexed
by identity, kind and applicable N5 scenario context. The canonical
composer remains the build implementation and legacy reader. Rules v19 adds a
compact global search projection from canonical catalog entries after the Army
and ITS publications are finalized. Search matching and ranking remain dynamic;
complete serving requires matching Army and ordered season fingerprints.
Rules v20 adds canonical catalog summaries, filter identities and Army detail
usage, with shared logical Unit display records instead of repeated Unit
payloads. Rules v24 additionally publishes presentation-enriched shared Unit
usage records, bound to the embedded Army symbol publication. The catalog API
retains Unit IDs until after catalog-specific enrichment and expands the prepared
records only for the final response. Raw repository reads remain unchanged;
curated detail enrichment and contextual filter counts remain dynamic. Retain
this projection based on the [Docker comparison](testing-performance.md#catalog-presentation-materialization-pilot--2026-11-27):
latency, throughput and peak container memory improved across all three catalog
cases. Additional serialized-response materialization is not currently justified.
Army v34 publishes the canonical source-owned filter contexts with shared
property sets and exact occurrence coordinates. The same runtime matcher
selects eligible occurrences and evaluates prospective counts. The Unit graph
remains relational: the pilot's small construction-time gain did not justify
its additional storage and peak allocations.
Rules v21 adds the four bounded Specialist qualification candidate sets,
derived from reviewed qualifying Skills and exact Army variants. Candidate
membership is not permanent Specialist status or a filtered result.
Full invariant Unit-detail materialization is not selected: its measured
gain did not justify duplicating the enriched occurrence payloads.
Rules v22 publishes compact maintained-text target descriptors, including
parsed preview tokens and canonical routes. Resolve local anchors, scenario
selection, display forms and season-owned fallback targets in the consumer.
Rules v23 publishes canonical raw Glossary entries and the core Orders/AROs
matrix with separate core scenario declaration extensions. The Glossary reuses
the reference target projection instead of storing fully enriched previews.
Unit-profile help retains its small runtime cache; Scenario SVGs retain
runtime rendering because the measured savings do not justify duplication.
Arbitrary filter combinations, prospective counts, pagination and user
preferences remain runtime selection/query work; precompute reusable
associations or indexes rather than enumerating unbounded query results.

Choose materialization granularity and storage representation using measured
tradeoffs: cold and repeated request latency, build duration, generated
database size, application startup and per-worker memory. Preserve public
API behavior and source provenance, and retire superseded runtime work/caches
when parity and compatibility are established. The objective is less total
work and simpler serving, not maximum precomputation at any cost.

The published General-profile and composed Rules paths bypass their legacy
composition caches. Keep those caches for compatible fallback readers.
Published catalog detail reads decode fresh expanded Unit usage without
retaining it in the repository LRU caches. Keep legacy composition caches
and small catalog summary caches. The Glossary cache retains runtime-enriched
tokens, and the shared maintained-text target cache avoids repeated decoding.

The production WSGI entry point warms the shared Unit graph and official Army
link index before Gunicorn forks, using the existing snapshot caches. The
loaders close all read-only SQLite connections; contextual and request-specific
results remain lazy. The direct application factory stays lazy. This is a
runtime-only choice supported by the [paired Docker comparison](testing-performance.md#pre-fork-runtime-index-initialization-pilot);
no generated database content changes. The cross-route comparison shows a
route-dependent memory tradeoff: the warmup reduces Unit-detail memory but
increases Explorer and catalog peak memory relative to lazy initialization.
Retain it for the substantial first-access improvement; measure mixed-traffic
memory during deployment capacity acceptance. The diagnostic opt-out is
documented with the benchmark procedure.

Retain SQLite's ordinary `mode=ro` connection semantics. The standard
read-only Docker image has an immutable database lifecycle, but direct
checkout serving and build/research readers do not have the same guarantee.
The [paired SQLite benchmark](testing-performance.md#sqlite-immutable-mode-pilot--2026-11-27)
found only small repeated-request improvements on Linux; they do not justify
a separate deployment-only connection policy and its propagation across
runtime readers. Application-level immutable snapshot caches remain separate
from SQLite's `immutable=1` flag. Reconsider only with a measured workload
showing significant connection/locking overhead.

Implementation priorities and remaining tasks belong to the
[performance backlog](TODO.md#performance-storage-and-build-tooling).

## Application domains

`src/infinity_db/application_domains.py` is the canonical capability registry for player-facing
semantic ownership. Domain identity is separate from presentation shape: a domain may be a catalog,
overview, explorer, scoped view, or embedded vocabulary, and capabilities such as navigation,
search, glossary participation, detail pages, and publication are independent.

Current published top-level domains are Armies, Units, Skills, Equipment, Weapons, Ammunition,
Traits, States, Hacking Programs, Fireteams, Labels, General Rules, and Scenarios.
Attributes, scoped Game terms and Weapon Properties are published embedded vocabularies.
Global search and Glossary are cross-domain projections,
not competing semantic owners.

`docs/application-domains.md` owns the detailed domain/presentation contract.

### Scenario domain

**Current bounded scenario surface.** All four core scenarios maintain typed setup, scoring,
geometry, special rules, and end conditions. Authoring definition v2 composes
shared Rules, separate scoped Skills, and typed setup/geometry/objective/ending components by explicit
identity. Validation/export resolves those references and retains component provenance in the runtime
record payload. Same display names do not imply shared semantics.

The shared Specialist Rule owns its Skill-reference array and common restrictions; scenarios author
only additions/removals. Backend composition resolves semantics and scope, while the common Skill-card
renderer owns labels, links, list formatting, and ordinary Skill detail structure. Scoped definitions
are excluded from default core help, and cannot grant permanent Army profile facts. Runtime reads
consume the materialized `rules_n5.db`, independently of curation files.

[The data model](data-model-scenarios.md#scenario-model-implemented-core-and-future-extensions) owns the implemented contract. Dedicated
scenario collection/publication indexes and central revision-aware selection live in `rules_n5.db`. The
JSON API exposes the current list plus exact Army-Points detail projections, and `/scenarios` plus
`/scenarios/<slug>` provide the corresponding player-facing catalog/detail surface. The backend
remains configuration-explicit; in the browser an absent selection defaults to 300 Army Points and is
immediately written through the common versioned share-state token, while explicit valid shared state
wins. The map is rendered from the same maintained geometry through the SVG API. Scenarios participate in primary
navigation and the landing page, while global search and Glossary participation remain deliberately
disabled because the bounded published collections are directly discoverable through the Scenario picker.

Core-rules scenarios are a required first-class application domain for 1.0. The architecture review
covered the four N5.3 core scenarios, the final ITS Season 17 set, and the current ITS Season 18 set.
The comparison is retained in `docs/rules-semantics.md`; it establishes that core-only assumptions
would be too narrow for deployment geometry, scoring cadence, asymmetric sides, Classified
Objectives, scenario elements, and revision/season provenance.

The accepted design places scenario definitions in the rules curation pipeline and `rules_n5.db`,
not in Army export or mutable match state. Publication uses a hybrid model: stable identities,
provenance, collection membership, and cross-domain references are relational; ordered and nested
scenario structures remain validated typed payloads. Scenario identity, source revision, and
collection/season membership remain independent.

**Cross-season reuse (scenario/component/Skill build slices implemented for synthetic data):** Maintain a
stable, versioned canonical definition for each genuinely shared scenario,
scenario Skill, or component. ITS season membership references an exact
definition version and retains its own applicable source citations and optional
explicit, reviewed field overrides. Different seasons may use the same
definition without maintaining duplicate curated mechanics; substantial changes
produce a new definition version, not an implicit update to previous seasons.
Reuse is selected by typed identity and verified semantic equivalence, never by
matching display names. Distinguish **season-wide ITS Skills** from
scenario-specific actions: ITS 18 defines CivEvac and Casevac as Common
Skills, plus Team-Ops and Request a Tacball under the optional Team-Ops Extra.
The Extra itself is not the same entity as the Team-Ops Special Skill, and
Casevac State is not a second Skill. Season-wide definitions require a
season/revision applicability binding even when no scenario references them;
optional Extras retain explicit activation scope. This is now supported by
the season-scoped Skill records and `sharedSeasonSkillBindings` build-time
authoring path, without runtime inheritance or scenario-scoped placeholders.
General ITS mechanics may be reused between seasons only after source-by-source comparison;
context-specific requirements and outcomes stay scoped to their scenario
or season.

Extend the existing build-time scenario-component composition rather than
introducing runtime cross-database inheritance. The selected season database
still materializes its resolved, self-contained scenario and Skill payloads,
even if that duplicates compiled SQLite bytes. Keep each season's independent
publication validation, source provenance and current-revision selection, and
retain existing scenario/Skill URLs as compatibility aliases when a definition
becomes shared. Cross-season composition must be in place before curating ITS
17 against ITS 18. The detailed authoring and override invariants belong in
[the data model](data-model-scenarios.md#accepted-cross-season-scenario-and-skill-reuse).

**Implemented v1.2.2:** Separate a reviewed canonical
Scenario Skill identity from the exact versioned definition and its applicability.
Functionally equivalent Skills may share a catalog and Search entry even when
context-specific requirements, MODs, types or effects differ. Similar names
identify review candidates, not automatic equivalence; distinct functions retain
distinct identities. A canonical detail card presents common mechanics and
explicit season/scenario variants with links to applicable scenarios. Scoped URLs
and scenario cards continue to resolve the exact applicable definition and source
citations. Grouping does not relax the existing fact/version validation or
independent season publication contracts. The maintained occurrence mapping in
`scenario_skill_identity.py` groups reviewed source-local actions; explicit
pinned shared identities also group across their contextual versions. The
canonical read model is a presentation projection, not a new rules source.

Geometry and scoring are maintained semantic data. Core diagrams and reference views are generated
from that data, with source/season overlays kept distinct from canonical Army or rules facts.
A **post-1.0 scenario editor** will reuse this component model and renderer for
new player-defined scenarios and edits of existing ones. It will compose local
copies/overlays, not mutate authoritative source publications or `rules_n5.db`.
Its serialization follows the stateless-sharing direction below and its custom
rule semantics follow `docs/data-model.md`.
The implemented deterministic SVG projection covers all four N5.3 Core
scenarios, ITS Seasons 16–18 and the fixed Survival Horror mission. See the
[ITS database](its-season-database.md#release-diagram-acceptance) for reviewed
season geometry and acceptance, and the [scenario data model](data-model-scenarios.md)
for the casual publication's fixed battlefield and decision graphs.
Point markers retain semantic marker identity;
known marker types resolve through canonical marker metadata, including physical diameter where that
affects the represented game object. N5.3 Domination requires a Console A Marker or same-diameter
scenery, so Console footprint is rules-relevant; the ITS token table supplies the explicit 40 mm value.
Renderer-only styling remains separate. The SVG response embeds the canonical map palette
from the selected palette and Light or Dark mode, so it has the same appearance as a saved standalone file;
the map API defaults to InfinityDB Light for existing callers and accepts explicit
`theme=light|dark` and optional `palette=<army-slug>` parameters. Scenario pages retain the SVG as a normal `<img>` element for native browser
Save Image As support. Theme changes update the image URL rather than inlining SVG or injecting
styles into the page. Renderer typography scales with table width in viewBox coordinates
without changing scenario geometry. The endpoint accepts `distance_unit=in|cm` for deterministic
standalone labels; changing the browser's distance-unit preference also refreshes the image URL.
The SVG retains canonical inch measurements in `data-distance-inches` /
`data-distance-size-inches`, while table dimensions and maintained-text distance tokens
use the same preference. Game geometry remains inch-based, while
physical marker diameters stay in millimeters. Structured map annotations may reference semantic
geometry to derive displayed distances and area sizes; they must not duplicate the underlying measurements.
Geometry v1 includes rectangle dimensions/area sizes plus element-to-table-edge distances, which covers
the core Domination and Supplies measurement callouts without introducing arbitrary annotation geometry.
Scenario placement distances are edge-to-edge by default: when a marker is stated to be a distance from
an edge or another element, its canonical physical footprint participates in that distance rather than
its center point, unless the source explicitly says otherwise.
Semantic style and marker identities are open at the geometry boundary rather than coupled to the current
SVG palette; renderer v1 separately validates the styles and canonical marker metadata it can faithfully
project and fails closed for unsupported presentation. Geometry also permits asymmetric and multiple
Deployment Zone regions without encoding a one-zone-per-side rule.
Reviewed ITS variation constrains the extension points. Published missions use
the shared model; unsupported geometry for future seasons and an interactive
map editor remain backlog work. Existing catalog entities are referenced by
typed identity rather than duplicated locally.
Core and ITS scenarios share this boundary; tournament pairing, rankings
and mutable match state remain outside it.

The detailed accepted scenario model belongs to
[the data model](data-model-scenarios.md#scenario-model-implemented-core-and-future-extensions). Source comparison and rationale remain in
`docs/rules-semantics.md`; concrete implementation tasks remain in `docs/TODO.md`.

## Identifiers and routing

Application-facing identities use stable domain-local slugs where the domain supports them. Numeric
source/application IDs remain accepted where required for compatibility and provenance, but generated
links, share state, and maintained application-facing configuration should prefer slugs.

A domain's central resolver owns slug/numeric resolution. Consumers must not introduce parallel slug
logic or infer routes from labels. Public rules-reference route ownership is derived from the
application-domain registry.

Browser URLs and JSON API parameters are separate contracts:

- APIs retain explicit query parameters suitable for programmatic clients.
- Shareable browser presentation state uses the common versioned, scope-bound `s=` token implemented
  by `src/infinity_db/web/static/share-state.js`.
- Legacy explicit browser parameters remain readable compatibility inputs and are canonicalized by
  the owning page; they are not the preferred generated link form.

### Design direction — stateless sharing and user-authored content (post-1.0)

**Decision (2026-10-08):** InfinityDB must not require accounts, server-side saved
user content, a share-link registry, or a mutable server database of URL tokens.
This supersedes the previously proposed v2 short-link/lookup service. The app's
release databases remain immutable and replaceable. Operational aggregate metrics
and the existing opt-in *browser preference* cookies are separate from authored
scenario/list content; neither may become a repository for user-authored content.

- Shareable state must be **self-contained and versioned**: a recipient can decode
  it from the URL plus the same locally available app/reference release, with no
  registration, lookup, or remote dependency. Existing v1 `s=` links and explicit
  browser parameter compatibility are retained.
- For potentially sensitive authored content, prefer encoding in the URL **fragment**
  (not transmitted in normal HTTP requests), subject to testing coexistence with
  existing fragment anchors/deep links. Browser history, clipboard, shared links,
  client-side scripts, and extensions can still expose fragments; this is **not**
  encryption or a confidentiality guarantee. Ordinary non-sensitive filter state
  may continue to use the current query-based `s=` contract.
- A deterministic content hash is useful for integrity, comparison, or canonical
  identity, **not** as a reversible encoding. A hash alone can resolve only data
  already available in the client's immutable reference bundle or an explicitly
  imported local file; it must not silently require a remote hash registry.
- Define a deterministic canonical representation before compression/encoding:
  schema/codec version, scope, referenced ruleset or source revision, typed values,
  defaults, ordering semantics, and normalizations are part of the contract.
  Version migration and missing/changed reference behavior must be explicit.
- Test realistic URL size limits and decode safety. For content too large to share
  reliably as a URL, offer portable import/export files containing the same
  versioned data; **never** silently upload or persist it on the server.
- No arbitrary execution of shared content. Parsing/validation must bound payload
  size and complexity, reject unsafe/unknown executable semantics, and escape
  user-authored text. Importing a shared scenario must not modify canonical rules.
- Creating, previewing, and decoding user scenarios should work against the locally
  packaged reference data without Internet access. A local InfinityDB installation
  can serve the existing backend; a genuinely browser-only/offline distribution
  requires separate packaging and verification, not an assumption that a remotely
  hosted website remains usable without connectivity.

Implementation and codec choices remain post-1.0; the current browser `s=` format
and server behavior are **unchanged** by this decision. See `docs/TODO.md` for
benchmarks/acceptance tasks and `docs/data-model-scenarios.md` for the authored-scenario model.

## Acquisition and snapshot lifecycle

Network acquisition is explicit. Successful downloaders publish immutable timestamped archives only
after validating the acquisition and write generated provenance separately. Ordinary database builds
consume a chosen local snapshot and do not fetch newer data implicitly.

Snapshot provenance distinguishes logical content identity from exact archive-byte identity. The
current Army provenance also records the latest source-data date encoded by the contained Army
versions so the UI can distinguish **source data changed on** from **InfinityDB downloaded on**.

Raw Army/wiki/PDF/source-symbol archives remain local inputs by project policy. They are not runtime
server dependencies and are not committed merely because the processed graphical publication may be
redistributed.

The detailed snapshot/archive contract is owned by `data/README.md`.

## Generated database boundary

InfinityDB serves six tracked runtime databases:

- `data/generated/army.db` — canonical application data derived from Army snapshots and reviewed
  source relationships;
- `data/generated/rules_n5.db` — curated N5 rules/reference semantics;
- `data/generated/its_16.db`, `data/generated/its_17.db` and
  `data/generated/its_18.db` — independently selected ITS scenario
  publications and scoped policies;
- `data/generated/casual_scenarios.db` — independently owned casual missions.

`army.raw.db` remains an optional **legacy paired-export** research format
for programmatic parity and release-audit consumers only. The installed CLI
no longer creates it; see the [data lifecycle](../data/README.md#current-paths-and-behavior). Runtime repositories query application
tables and materialized provenance; they never fall back to raw source tables.

The complete serving contract requires Army v34/v35, Rules v24 and ITS v2,
with source-bound embedded publications and no runtime JSON sidecars.
Explicit two-file historical fixture validation is retained for research,
not as an alternate serving path. The [data lifecycle](../data/README.md)
owns the current build, publication and selection contracts.

Database validation checks application/schema identity, compatibility revision, and required
metadata before normal reads. Persistent user-authored state is not part of the current runtime
model, so generated databases remain replaceable release artifacts.

Complete embedded-set application composition now has one explicit factory,
`infinity_db.web.create_app_from_database_set`. It uses the shared database-set
validator's complete mode before opening the selected six-file set.
Current Army/Rules projections, matched recorded provenance and ITS season/core
source identity are required; incomplete or internally mismatched sets fail before
application creation. Exact working-tree build-input freshness is a separate
[release/deployment check](data-model.md#shared-runtime-build-input-provenance).
The CLI server and production WSGI use this path. The default
tracked Army/Rules/scenario set is shared with Docker, with explicit `--db-dir`
or `INFINITY_DB_DB_DIR` selection.
Low-level `create_app` retains explicit database injection for source-semantic
fixtures, not an alternative operator-facing serving contract.

Current semantic/storage details are in `docs/data-model.md`.

## Symbol publication boundary

The processed SVG publication under `src/infinity_db/web/static/` is tracked release content and is
bound by `data/manifests/symbol-publication.json`. The manifest owns published paths/hashes, browser
mappings, and the compact Army source identity needed to prove that runtime Army data and symbols
come from the intended source snapshot. Peripheral profile artwork has its own
`peripherals/<main-army>/` publication namespace rather than inheriting parent-Unit filenames.
Accepted external publications are promoted through a verified, recoverable application-owned
operation. Maintained compatibility aliases copy approved canonical SVG bytes and remain in the
published hash inventory; they do not create additional source or canonical identities.
The [data lifecycle](../data/README.md#accepted-external-symbol-publication-promotion)
owns promotion, alias policy and recovery. The external producer owns acquisition,
override application and graphical processing; InfinityDB owns source selection,
handoff verification and semantic publication. Normal builds, serving and Docker
packaging do not require the producer repository or its graphical tools.

Complete builds embed the four serving mappings and published SVG hashes
in Army v31. For that schema the manifest is a build/provenance input rather
than a runtime lookup dependency; older Army schemas retain its validated
adapter. Each application computes its static cache identity from the selected
mapping revision and actual packaged asset bytes, verifying the embedded SVG
hashes. Immutable package bytes are hashed once per process; selecting another
database does not mutate an existing application's URLs or module versions.
For older manifest-backed Army schemas, a reference-only installation may
omit SVGs and return 404 for them, as checked by installed-wheel acceptance.
Present but incorrect SVG bytes still fail validation. Embedded v31
publications require all declared SVGs at startup.

Raw/source symbol archives, conversion work trees and detailed stage reports
remain local processing evidence. Production deployment requires the tracked
publication, not the raw symbol pipeline.

Corvus Belli has explicitly permitted InfinityDB to redistribute the processed graphical assets for
this non-commercial project. They remain Corvus Belli property and outside the MIT license; see
`THIRD_PARTY_NOTICES.md`.

## Rules-reference boundary

Curated rules data is built independently from Army data. It may define concise reviewed summaries,
typed identities, aliases, declaration categories, relations, Labels, embedded vocabularies, and
other application semantics needed by the reference UI.

Maintained prose uses typed semantic tokens for supported reference namespaces. Completed review
batches are enforced by `maintained-text-link-reviews.json`: new unlinked semantic candidates are
errors. If a passage is genuinely ambiguous, use an explicit `review-needed` marker rather than
silently choosing a target. Reviewed ordinary-text collisions are passage-fingerprinted so wording
changes reopen review.

Relations are authored once in their semantic direction and may derive reverse presentation edges.
Do not duplicate reciprocal facts merely to make both pages navigable. The rules database remains
semantic/reference data, not a simulation engine.

Detailed schemas and review policy are owned by `data/curated/README.md`,
`docs/rules-semantics.md`, and the generated `docs/rules-interaction-checklist.md`.

## Web backend boundary

The WSGI application is read-only with respect to game/reference data. Its responsibilities are to:

- validate/open the release databases;
- compose repository/domain read models;
- enforce query validation and contextual filtering semantics;
- expose JSON APIs and static/browser routes;
- provide revision-aware caching; and
- collect privacy-preserving aggregate operational metrics.

The backend owns semantic composition used by multiple browser consumers: domain routing,
relationship labels/groups, canonical references, Army/faction presentation identities, contextual
filter coherence, and other data meaning should not be reconstructed in JavaScript.

Unknown resources use normal HTTP not-found behavior, unsupported methods are rejected, invalid
query input is a client error, and database read failures must not expose internal exception detail.
Tests are the executable API contract; architecture deliberately does not duplicate every endpoint
payload field.

## Browser boundary

The browser is a read-only reference client with a shared server-rendered shell and JavaScript
page modules for data-driven browsing and interaction. Changes renders its release notes on the
server; Unit Explorer, Glossary entries, and catalog results load through JavaScript/API modules.
The browser owns presentation state, responsive composition, accessibility behavior,
and local preferences, while semantic data comes from backend/application contracts.

Current persistent preferences are local browser settings such as distance units, Developer mode,
and optional availability defaults. Shareable page state is URL-owned and must not overwrite the
recipient's saved preferences. A page may seed missing share state from preferences, but explicit
URL state wins for that view. Preference values and persistence are owned by `static/preferences.js`;
the shared Settings controls and their browser events are bound by `static/settings.js`. Page modules
consume preference state but do not initialize or read those shared controls directly. Reusable
distance formatting is separate from both concerns in `static/distance.js`.

Browser JSON access is routed through `static/api.js`, which owns application endpoint shapes and
delegates same-origin request mechanics to `static/api-transport.js`. Transport does not import
preference/UI modules; page modules pass presentation-derived request state explicitly. Page-specific
modules are named for and loaded only by the pages that own them; shell-only or server-rendered pages
must not load an unrelated page module just to obtain shared behavior.

Reusable browser view primitives that encode shared presentation contracts live in
`static/view-components.js`. They own generic behaviors such as mutually exclusive page-state panels
with `aria-busy` synchronization and the canonical table-viewport wrapper; they must not absorb
domain interpretation or page-specific state.

Soft navigation must preserve the shared shell while disposing transient page listeners/requests
before replacing content. Release/static/snapshot revision changes trigger a clean reload rather than
mixing incompatible module/data generations.

Visual/component rules, responsive table behavior, typography, Developer-mode presentation, and
accessibility are owned by `docs/web-design-guidelines.md`.

### Browser theming

The browser CSS separates theme-neutral geometry/typography from an explicit semantic theme
contract. Component and layout rules consume semantic color/shadow roles rather than concrete
palette literals. Light and Dark provide the base InfinityDB palettes. Faction palettes use
separate authored accent, surface and chrome seeds, with luminance-controlled tinting and
contrast-audited surface levels. Domain identity, rules-category, status, range and
deployment colors retain their existing semantic meaning.

CSS source ownership is explicit without introducing a build pipeline: `static/foundation.css` owns
font declarations and theme-neutral foundational tokens, the base modes own semantic
palette files under `static/themes/` (`light.css` and `dark.css`),
`static/components.css` owns the established shared layout/component rules, and
`static/page-overrides.css` owns late page-specific exceptions that intentionally sit after the
shared rules. `/static/styles.css` remains the stable public stylesheet URL; the presentation layer
composes those sources with generated Army palette overrides immediately after the base palettes.
`theme_palette.py` resolves eleven faction-inspired palettes from the authored
appearance seeds in `themes/light.css`, separately from the unchanged Army
identity pairs. Both modes share these seeds with the standalone SVG renderer.
The generated stylesheet is cached and included in static-asset revision
hashing. Seed-only changes do not require database regeneration.

Theme defaults to **InfinityDB**; Theme mode defaults to **Auto**, following the operating-system
color scheme. Both use the existing session-first, optional-cookie persistence contract. The mode
retains its original preference key and stored `system` value for compatibility. The backend embeds
the ordered palette registry on the page root. The synchronous `static/theme-startup.js` bootstrap
resolves both `data-theme` and `data-theme-palette` before first paint, without an API request.
`static/preferences.js` owns persistence; `static/settings.js` owns both selectors and live
Auto-mode updates. Theme palettes are faction-based; separate sectorial palettes
are not planned.

Theme contrast is enforced as a browser design contract: compact/normal text roles must retain at
least 4.5:1 contrast against their owned surfaces, while meaningful focus/status/graphical cues use
a 3:1 minimum. Faction gradients are supplementary identity accents and do not replace textual
identity. Automated theme regressions are complemented by the browser acceptance guidance in
`docs/testing.md`.

## Privacy-preserving observability

The user-facing privacy policy is published in the project `README.md` and on `/about#privacy-policy`.
This architecture section owns the implementation constraints behind that policy.

Production observability is aggregate-first. InfinityDB may collect bounded metrics such as
normalized-route request counts, status classes, latency/response-size histograms, active requests,
and build identity. Query strings, search terms, IP addresses, user agents, referrers, cookies,
persistent visitor IDs, and other per-person tracking data are not analytics inputs.

The preloaded Gunicorn application uses a fixed-cardinality shared request registry.
`/internal/metrics` and `/internal/health` are not public application routes; the public Caddy site
blocks `/internal/*`. An optional separate Caddy listener may expose only `/metrics` and `/health`
on loopback or an explicitly configured trusted LAN address. Deployment refuses wildcard metrics
binds. The live metrics surface is volatile process-lifetime state, not the historical store. It exposes
shared generation-start and latest-completed-request Unix timestamps alongside build identity so a
restart is observable even when version and snapshot revision are unchanged. Reading the metrics
endpoint does not advance either timestamp.

The accepted boundary for retained metrics history is a separate operational service, not writable
state inside the application container. `tools/operations/metrics_history.py` now owns the standalone SQLite
collection/aggregation engine: one rolling scrape state is converted into generation-aware counter
deltas and bounded weekly summaries keyed by week/version/snapshot. The deployed service scrapes
the private `app:8000/internal/metrics` endpoint over the Compose network, runs with an immutable
root filesystem and no published port, and owns one bounded writable volume containing its SQLite
history. The web-facing `app` remains immutable and unaware of historical
persistence. The live generation timestamps are the canonical restart boundary so application
restarts cannot be mistaken for negative/request deltas. Retention is automatically enforced by the
engine rather than relying on operator cleanup. The collector is operationally subordinate to the
application: its health/status is observable, but it must not participate in the availability-critical
app/Caddy health gate or make historical persistence a prerequisite for serving InfinityDB. Deployment
transitions use the collector image as a one-shot client before and after application replacement so
the outgoing generation can be closed and the incoming generation opened without giving the collector
control over application rollback. Collector/database failures may lose monitoring evidence and must be
reported, but they do not invalidate a healthy application deployment.

The history database is forward-moving operational state. Its schema uses explicit, transactional,
one-version-at-a-time forward migrations; unsupported newer formats and non-empty unversioned
stores are refused without downgrade or destructive recovery. Application rollback does not imply a
history-schema rollback. Rolling back to a release without metrics-history support stops the collector but
preserves its volume for a later compatible release. Isolated local deployments follow the same
lifecycle under their own Compose project namespace
so their writable history volume cannot collide with production; routine teardown preserves local
history for update testing, while `stop-local-test.sh --purge` removes only local-test volumes for
deliberate clean-slate runs. Historical reporting remains an operator-side SQLite/CLI concern rather
than another network service: exact or aggregated week/version/snapshot selections can expose only the
already-bounded status, normalized-route, latency-histogram, and response-size-histogram dimensions.
Percentile values are derived only as histogram upper-bound estimates; raw request timing/size samples
are never reconstructed or retained. `docs/deployment.md` owns the implemented collector lifecycle
and operator commands.

Temporary raw request logging is an incident-diagnostic exception, not the normal analytics path,
and should be minimized and short-lived.

Voluntary error reports are a separate, explicit communication channel, not
analytics or a personal-content store. The shared form posts bounded JSON to
`/api/feedback` with an inspectable, optional reference page path (including its
public entity identifier when present), category and message. The handler
accepts only recognized page routes, excludes URL queries and fragments, and
adds the running version. Requests omit preference cookies and the referrer
path; no visitor identifiers, request headers or source IPs enter the report.
Same-origin checks, a honeypot field, a 16 KiB body limit, a 2,000-character
message limit and a process-local six-report sliding-minute cap bound casual
abuse without tracking individual visitors. The cap is shared by threads of
each worker, not across workers; it is not a distributed anti-spam service.

The app sends a plain-text email through a configured SMTP relay using
certificate-validated TLS (STARTTLS or implicit TLS). Sender and recipient
are fixed operator configuration, never reporter-supplied headers. An
unconfigured relay disables reporting; delivery errors are reported without
logging content, credentials or addresses. At most one mail delivery runs
per worker at a time, and the rate limit counts delivery attempts. The server
holds no report store or retry queue; successful submission means the SMTP
relay accepted the message, not confirmed inbox delivery.
The [deployment policy](deployment.md#voluntary-error-reports) owns
configuration and mailbox retention.

Capacity/resource evidence follows the same boundary. Retained host/container reports may contain
bounded CPU, memory/swap, filesystem/inode, disk-I/O, network, container utilization, and
restart/OOM state, but not hostnames, IP addresses, request URLs/query values, arbitrary Docker
event attributes, or wrapped command lines. Missing platform counters are reported as unavailable
rather than inferred from unrelated signals.

## Determinism, portability, and validation

Supported development/runtime Python begins at 3.11. Maintained tooling supports Windows, Linux,
and macOS; production deployment is Linux/container based.

Persistent generators own canonical bytes: UTF-8/LF text, deterministic ordering and JSON
serialization, normalized archive metadata, and canonical SQLite finalization. Git attributes protect
tracked checksum-bound files from checkout rewriting, but are not a substitute for deterministic
generators.

`tools/run_checks.py` is the canonical local check orchestrator. Hosted CI validates source/build
behavior across supported platforms, compares representative deterministic-output hashes, tests an
installed wheel outside the checkout, and smoke-tests the production container. See
`docs/testing.md` and `docs/ci.md`.

## Deployment architecture

Release tags are self-contained for runtime deployment. A normal server update:

1. resolves the target release tag;
2. hands off to the installer shipped by that target release;
3. checks out the tag;
4. uses the tracked `army.db`, `rules_n5.db`, `its_18.db`, processed SVG publication, and publication manifest;
5. builds/verifies an immutable application image; and
6. activates it while retaining configured rollback images.

Production does **not** rebuild Army/rules databases from raw inputs. Historical upgrade exceptions
and exact operator commands belong in `docs/deployment.md`.

## Documentation ownership

Architecture intentionally does not contain a second backlog, release diary, benchmark history,
endpoint field manual, web-style guide, or data-model audit log. Use:

- `docs/data-model.md` for data semantics and persistence;
- `docs/application-domains.md` for player-facing semantic ownership;
- `docs/web-design-guidelines.md` for browser design contracts;
- `data/README.md` / `data/curated/README.md` for artifact and curation contracts;
- `docs/testing.md` / `docs/ci.md` for validation mechanics;
- `docs/deployment.md` for operations;
- `docs/TODO.md` for unfinished work; and
- `docs/CHANGELOG.md` / Git history for historical implementation outcomes.
