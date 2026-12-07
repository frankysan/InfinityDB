# InfinityDB backlog

This file tracks unfinished development work, including maintenance, research
and product expansion. Merge, final-main CI evidence, tagging, deployment and
post-deployment verification belong to the [release checklist](releasing.md),
not to the development backlog.

This file does not define current application behavior. Current behavior belongs in
the relevant reference documentation; lasting design direction belongs in
`docs/architecture.md` or `docs/data-model.md`; durable release acceptance criteria
belong in `docs/releasing.md`.

Follow [backlog completion and retirement](README.md#backlog-completion-and-retirement).
A checkmark means the entire task subtree, required validation and documentation
handoff are complete. Remove finished entries; retain only brief linked context
for an open parent. Reopen affected tasks and checked ancestors before adding
work. Deferred test design/execution belongs in the [validation queue](validation-queue.md);
required pending acceptance keeps its owning task open.
New or materially revised work items use the canonical project-domain labels
defined in `docs/project-domains.md`; section-level domain declarations may be used
when all contained work shares the same owner.

Use these links to jump directly to a workstream:

- **Reference and UI:** [Sources](#external-source-clarifications), [Source updates](#source-family-revision-updates), [History](#per-reference-change-history), [Lists](#list-and-session-configuration), [Sharing](#routing-and-long-term-compatibility).
- **Engineering:** [Backlog policy](README.md#backlog-completion-and-retirement), [Agent coordination](#concurrent-agent-development-safety), [Army/symbol updates](../data/README.md#routine-update-preparation), [Performance/build](#performance-storage-and-build-tooling), [Army snapshots](../data/README.md#army-snapshot-diff-reports).
- **Expansion:** [ITS/scenarios](#its-scenarios-and-game-tools), [Native applications](#native-applications), [Portable tools](#user-owned-tools-and-portable-data).

## Active development

### Packaging

- [ ] **Project infrastructure + Deployment:** Complete
  [GitHub issue #38](https://github.com/frankysan/InfinityDB/issues/38) acceptance.
  The PEP 639 migration, exact license-file checks, source distribution and
  installed-wheel smoke passed locally. Verify the disposable application
  container build and installed license metadata/bytes before closing the issue.
  See [deferred validation](validation-queue.md#pending-deferred-execution).

### Search and Glossary coverage

- [ ] **Data processing + Web backend + Web frontend:** Expand vocabulary
  coverage using the [search vocabulary audit](search-vocabulary-audit.md).
  - [x] Project existing Skill types, Troop Types, Trooper Classifications,
    Fireteam rules and Template concepts through their canonical identities
    and valid contextual destinations.
  - [ ] Curate source-backed fundamental N5 Game terms; use aliases or
    existing definitions where appropriate.
  - [ ] Add reviewed aliases and prioritize exact alias/name matches ahead
    of incidental substring matches, preserving deterministic search parity.
  - [ ] Extend search to publication-aware Scenario destinations and review
    ITS terminology with appropriate season applicability.
  - [ ] Review informal and historical candidates separately; publish only
    supported definitions and aliases with clear provenance.
  - [ ] Validate affected published search/Glossary results and live
    suggestions, then retire the bounded audit after transferring lasting
    contracts to their canonical owners.

- [ ] **Web frontend:** Audit mobile editable controls for unintended focus zoom
  and keyboard-induced clipping. The shared 16px floor and representative
  control regression are implemented and pass Chromium. Live-search journeys
  at desktop and reduced mobile viewport sizes pass Chromium, Firefox, WebKit
  and Edge (18/18 each). The initial Edge scenario loading timeout did not
  recur on an unchanged rerun; its underlying cause remains undetermined.
  The maintainer confirmed the original iOS live-search issue is fixed on
  2026-11-30; device version and measured viewport scale were not recorded.
  - [ ] **Optional follow-up (non-blocking for v1.3.1):** Verify iPadOS
    Safari and Android Chrome/Firefox with the
    native keyboard, recording viewport scale and visibility before and after
    focus, selection and navigation; desktop emulation is supplementary only.

### Browser preference persistence

- [ ] **Web frontend + Project infrastructure (v1.4.0):** Preserve remembered
  browser preferences across releases and harden their lifetime and removal.
  - Findings (2026-12-06): The maintainer observed a settings reset in one
    browser around the v1.3.0/v1.3.1 deployments. The cause is unconfirmed.
    Comparison of the published v1.2.2, v1.3.0 and v1.3.1 tags found no
    version-dependent invalidation: existing cookie names, values, consent
    handling and 365-day lifetime were preserved. v1.3.0 added the independent
    `infinity-db-theme-palette` preference (default `infinitydb`); the
    System-to-Auto label change retained the stored `system` value.
    `preferences.js`, `settings.js`, `theme.js` and `theme-startup.js`
    are unchanged between v1.3.0 and v1.3.1. The accuracy notice uses separate
    localStorage state. Existing theme harness tests cover legacy theme
    restoration, but a full cross-release browser upgrade was not exercised.
  - [ ] Renew the consent cookie when saving persistent preferences with
    Remember settings enabled; address expiry divergence so otherwise valid
    preferences are not silently ignored when consent expires. Respect explicit
    opt-out and do not infer consent from orphaned preference cookies.
  - [ ] Confirm disabling Remember settings before deleting persistent
    preferences; cancellation must preserve consent and all existing values.
    Keep session-only behavior after confirmed opt-out.
  - [ ] Review static asset versioning/cache behavior at deployment boundaries.
    Mixed old/new theme bootstrap and module exports could interrupt settings
    initialization; this is a hypothesis, not a confirmed incident cause.
  - [ ] Extend the existing theme/preference tests and add a real browser
    upgrade regression using v1.2.2, v1.3.0, v1.3.1 and the v1.4.0 candidate
    on the same origin with the same persistent browser profile. Configure
    non-default preferences, accept consent, close/reopen the browser and
    retain the cache across upgrades. Verify stored cookies and effective
    settings, including legacy mode restoration and the new palette default;
    also cover consent renewal and confirmed/cancelled opt-out.
  - [ ] Document that application release versions are independent of
    preference compatibility; migrate compatible saved values when formats
    change rather than resetting them. Transfer lasting behavior and test
    contracts to their canonical documentation before retiring this task.

### Catalog comparisons

- [ ] **Web frontend:** Establish a consistent detail-page presentation before
  publishing catalog comparisons. Use Dodge as the first Skill card pilot.
  - [ ] Review current desktop/mobile layouts for Dodge, Immunity, Martial
    Arts, MULTI Rifle, Hacking Device Plus and MediKit; identify redundant
    wrappers, inconsistent typography, spacing and section ordering.
    Dodge and Immunity reviewed in the Skill pilot. Shared Skill/Weapon title,
    description, section rhythm and card shell consolidated. Review other
    reference, Unit, Army, Scenario and listing layouts for shared primitives
    before adding more route-specific CSS. Consolidate common widths, section
    wrappers, sources/relations presentation and title/metadata markup where
    their roles agree; preserve genuinely different domain content.
  - [ ] Migrate Non-Standard gallery families to explicit Standard component
    composition with minimal, justified overrides. Use the gallery base links
    and intended overrides to guide each review; eliminate duplicated base
    declarations, promote reusable variants and retain independent geometry
    only where no meaningful Standard base exists. Check propagation of
    non-overridden base styles in representative consumers. Availability and
    division tags migrated to the shared tag renderer. Scenario catalog headings,
    decision nodes and labels, deployed-object cards, Fireteam reference bodies,
    Army overview titles, Glossary entries, Unit relationship panels and history
    date cards, FAQ disclosures and release history now reuse additional Standard
    primitives. Unit profile titlebars, filtered-state panels, extended rows,
    custom filter frames and Weapon mode body/grid layout also compose shared
    primitives. Labeled data rows are now Standard; comparison disclosures,
    Trait headings, landing cards and editorial panels compose shared primitives.
    Compact and inline actions, floating count panels, field labels and profile
    statistic labels also compose Standard components. Count breakdowns and
    ammunition mechanics share paired fact lists; contextual Skill fields,
    Scenario size stacks and Fireteam loadout lists use shared layout primitives.
    Reference and silhouette tooltips now share the raised surface frame;
    profile differences configure the Standard warning indicator width, and
    intermediate profile widths no longer repeat the desktop grid definitions.
    Advanced filter options compose the Standard checkbox control. Decision
    graphs share horizontal viewport behavior with tables; deployed-object
    reading width and release-note disclosure insets use shared configuration.
    Retain domain-specific chart, profile, map and filter geometry. Full-suite
    validation on 2026-12-06 exposed unrelated Army export-pair and source/ITS
    baseline failures as well as outdated presentation test contracts. The
    corrected presentation cohort passed 41 tests, including all 26 targeted
    failures. The live Unit relationship cohort also passed after aligning its
    loopback server backlog with the release browser harness. The separate
    validation repair restored the pinned Army audit generation using
    `tools.testing.prepare_source_audit`, corrected stale Scenario and release
    CI contracts and verified the intended eight-route semantic baseline
    migration without changing historical evidence. Focused affected families
    passed. The first asset-inclusive rerun (2026-12-06) passed 7,392 tests
    with 268 Chromium slot setup errors and no assertion failures. The
    documented eight-worker Windows browserlanes configuration eliminated
    all setup errors: 7,659 passed, 1 failed, 49 skipped, 7 subtests passed.
    The remaining live-search timeout exposed a lifecycle race: initial
    pageshow dismissed pending input. Regression cases at 768px and 390px
    reproduced the defect; dismissal on pageshow is now restricted to
    restored pages. The asset-inclusive focused rerun passed all 14 cases,
    including both lifecycle regressions and the original failing viewport.
    The next full run passed 7,661 tests with one Glossary keyboard
    navigation timeout, 49 skips and seven passing subtests. The debounced
    filter replaced the focused matching result; deterministic desktop and
    mobile regression cases reproduced focus loss. Glossary filtering now
    retains matching nodes in source order without replacing them.
    All 40 focused asset-inclusive cases passed, including both new
    regressions, original keyboard navigation, movement and live search.
    Ruff, Pyright and documentation checks passed.
    Reports are retained under `local/reports/checks/`:
    `full-validation-repair-20261206.txt`,
    `full-validation-repair-browserlanes-20261206.txt`,
    `validation-repair-live-search-20261206.txt`,
    `full-validation-repair-final-20261206.txt`,
    `validation-repair-glossary-20261207.txt` and
    `full-validation-repair-20261207.txt` (PASS).
    The final asset-inclusive Windows browserlanes run on 2026-12-07
    passed 7,664 tests, with 49 expected skips, seven passing subtests,
    no failures or setup errors, in 1,996.29 seconds.
    Representative maintainer visual review remains pending.
  - [x] Extract a reusable, visually identifiable Skill card containing only
    the existing title row (name, labels and Skill types), Requirements,
    Effects and Restrictions. Give the three fact headings distinct,
    theme-aware amber, green and red treatments inspired by the official Wiki.
    Preserve heading text and contrast in light/dark mode and faction palettes.
    Place the Skill description above the card without a redundant Rules
    reference heading. The maintainer accepted the basic Skill layout after
    the Compare/Related rules ordering and final Sources placement refinements.
  - [ ] Render clarifications/examples, reviewed interactions, FAQ, Related
    rules, sources/source discrepancies and Unit usage outside the card.
    Skill detail pages now separate these from the definition card, with
    Sources after Unit usage.
    Extend consistent hierarchy and ordering to Weapon and Equipment pages;
    keep provenance, uncertainty, contextual links and developer-only boundaries.
    Preserve the distinct Compare section for editorial comparisons.
    Contextual Skill pages have an accepted exact-definition selector.
  - [x] Reuse the same Skill card on Scenario pages and other applicable
    references, preserving exact contextual definitions and existing links.
    Typed Equipment definitions also use the shared card.
  - [ ] Establish recognizable Weapon and Equipment card presentations using
    the same surrounding detail-page conventions and appropriate profile tables.
    The initial Weapon family-card pilot groups visible modes, aligns statistics
    and range bands, and separates mode-specific supplementary rules and chart
    sources. Description placement and rule-level Sources and Related rules
    have been implemented; review the new layout and replace profile-derived
    introductions with individually reviewed prose where useful. Refine special/
    profileless Weapon layouts before extending the design to passive Equipment.
  - [ ] Validate the representative pages at desktop/mobile widths, in light
    and dark themes and representative faction palettes; inspect card
    recognition, readability, alignment, overflow and navigation.

- [ ] **Data processing + Web backend + Web frontend:** Audit related and
  functionally similar catalog items and publish short comparative descriptions.
  See the [catalog comparison audit](catalog-comparison-audit.md).
  - [x] Generate the current canonical catalog inventory and comparison-review
    coverage ledger; classify functional facets and cross-domain candidates.
  - [x] Review the 24 new Scenarios and five newly distinct Scenario Skills
    against relevant counterparts, refreshing affected prior endpoints and
    discovering meaningful new comparisons for the expanded Skill families.
    The pre-publication audit verified 1,728 item reviews, 1,008 pair
    dispositions and 329 applicability decisions. Maintain them using the
    [incremental comparison workflow](../data/curated/README.md#incremental-catalog-comparison-review).
  - [x] Review candidate groups against pinned sources and applicable FAQ;
    record accepted, rejected, no-comparison and blocked dispositions, including
    exact variant, weapon-profile and publication scope.
  - [ ] After the detail-page redesign pilot, prioritize publication on Skills,
    Weapons and Equipment, including comparisons between these domains.
    Preserve exact family/profile and variant applicability; defer other
    catalog domains until the initial presentation is accepted.
  - [x] Select the validated comparison data model and implement shared
    database/API projections and concise bidirectional detail-page presentation.
    Initial publication accepts exact, current, uniquely mapped pairs; ambiguous
    or unsupported mappings remain unpublished. The pilot publishes 153 pairs
    on 181 pages, with the responsive Related rules / Compare grid on Skills.
  - [x] Extend publication projection and shared Compare rendering to exact
    Scenario collection/revision/slug identities.
  - [x] Reconcile the Specialist Troops consolidation against the prior exact
    runtime set: all 64 Scenario reviews current, 90 accepted pairs across
    63 versions; retain the rejected Survival Horror pair.
  - [x] Rebuild and verify the embedded Scenario comparison projection and
    representative browser presentation. The published set matches the ledger
    exactly; all 90 Scenario pairs resolve bidirectionally.
  - [ ] Investigate rebuild-induced comparison review freshness changes. The
    post-consolidation audit leaves 1,039 non-Scenario items and 620 pairs
    stale; all 329 applicability decisions remain current. Verify changed
    endpoint evidence before refreshing fingerprints; stale comparisons are
    withheld. The Scenario reconciliation is complete.
  - [ ] Validate source and endpoint integrity, review freshness, deterministic
    reverse projection and desktop/mobile behavior; reconcile coverage and
    retire bounded audit evidence when dispositioned.

### External source clarifications

**Project domain:** Data processing

- [ ] Prepare and submit consolidated publisher questions from the
  [SRC register](official-source-clarifications.md), including
  SRC-002 and SRC-030; record dated official responses under their
  stable IDs and open implementation tasks only when needed.
  Preserve unresolved uncertainty in player-facing material until
  authoritative clarification is available.
- [ ] **Optional comprehensive source reconciliation:** Expand the historical
  source-family planner and clause-disposition evidence when useful. Inventory
  additional official PDF/Wiki/Army source concepts and language/revision
  discrepancies, review uncataloged clauses and decide whether any discovered
  facts should enter the maintained reference. Retain reproducible source
  evidence without treating every unreviewed page or unresolved SRC issue as
  an implementation requirement.
  The verified English/Spanish Wiki snapshots and histories from 2026-11-16
  are available for explicit edition/revision comparison; their portable
  member names were migrated into curated N5.3 after exact URL, heading,
  and source revision identity verification.

### Source-family revision updates

- [ ] **Acquisition + Data processing:** Implement a repeatable, reviewable
  **Rules / FAQ / ITS revision intake and reconciliation workflow**, building
  on the current ITS Season 18 source-family and per-fact revision model.
  - [ ] Preserve each new official release as immutable source evidence with
    exact revision identity, original bytes, hashes, language, citation
    locations and trustworthy publication/effective-date provenance. Do not
    infer publication dates from filenames or PDF metadata alone.
  - [ ] Compare successive releases by stable fact identity; classify added,
    modified, removed, unchanged, editorial-only and ambiguous/conflicting
    facts. Generate deterministic, cited before/after reports for human review,
    reusing unchanged facts rather than re-curating whole publications.
  - [ ] Promote only reviewed changes, retaining superseded values, per-fact
    revision applicability, citations and historical source provenance.
    Validate current and historical projections, citation integrity, and
    fail-closed handling of unresolved changes before publishing only the
    latest applicable facts to players.
  - [ ] Extend Rules and FAQ incrementally and exercise the same workflow on
    future ITS revisions; share tooling where actual source-family needs
    overlap. Historical browsing remains a separate, optional feature.

### Per-reference change history

- [ ] **Data processing + Web backend + Web frontend:** Extend the published N5
  Unit history beyond the initial accepted corpus.
  The v35 projection, enabled by default, is documented in the
  [history data model](data-model-history.md#private-army-history-research-database)
  and [presentation contract](web-design-guidelines.md#unit-history-presentation).
  - [ ] Extend the accepted corpus for new source states, material contextual
    metadata, or a newly selected current Army archive not already accepted as
    a direct endpoint, before publishing its history.
    Validate identity, revision dates, comparison scope, provenance and contextual
    General/Army attribution. The [intake review](n5-source-history.md#direct-snapshot-intake-review)
    found no additional source states among currently available manifest-backed archives.
  - [ ] Improve coverage where independently supported: unresolved loadout
    replacement/modification groups, changed labels, missing definitions,
    unresolved reference shapes, ambiguous same-day alternatives, complex
    lifecycle/attachment changes, multi-target and group-owned loadout changes,
    other classified items and asynchronous or incomplete observations.
    Keep ambiguous cases as review/coverage evidence; never weaken continuity
    criteria merely to increase the displayed count.
  - [ ] Later: extend to N4/CodeOne only with edition-specific validation,
    provisional identities and independently supported source provenance.
  Final Docker and release acceptance of the initial N5 publication belongs
  to the [release checklist](releasing.md).

- [ ] **Data processing + Web backend + Web frontend:** Add optional
  **historical FAQ edition replay and source-date/season selection**,
  separate from the current-reference API. Independently curate
  v0.0-selected historical ruling contributions and evidence for
  compatibility with the appropriate historical N5 revision(s);
  validate historical topic/Scenario identities, effective windows,
  supersession, source authority and unresolved ITS boundaries.
  Preserve stable FAQ identities and original citations without
  replacing current v0.1 selection, backdating it, or interpreting
  announcement/PDF creation dates as verified publication days.
  Add browser controls only after a trustworthy historical read
  model exists; ambiguous dates must remain visibly qualified.
  See the [current FAQ contract](data-model-rules.md#dated-faqerrata-layer-published-reviewed-subset).

- [ ] **Data processing + Web backend + Web frontend:** Extend per-reference
  change indicators beyond the initial Unit histories to applicable Rules,
  Skills, Weapons and other entities. Show when and what changed, and why only
  when documented by an authoritative source.
  - [ ] Derive reviewed events from versioned N5 Army snapshots, rules/FAQ PDFs,
    exact Wiki revisions and official Corvus Belli update posts. Distinguish
    gameplay changes, editorial wording, source-format changes and unresolved
    conflicts; preserve stable identities, citations and successive revisions.
  - [ ] Add concise accessible detail-page indicators and links to evidence;
    do not mark unchanged records or invent reasons or effective dates.
    Keep unknown reasons/dates explicit and historical facts separate from
    the current reference.

### List and session configuration

- [ ] **Data processing + Web backend + Web frontend:** Model Spec-Ops/Team-Ops
  `spectables` as structured configurable list/session data, preserving the distinction
  between a Unit's base reference profile, a player's selected upgrades, and later
  in-game profile transitions. Do not attach selected choices to the replaceable Army
  snapshot or present the complete chart as immutable Unit detail.
  **Deferred:** Implement only when needed by future Army-list or live game tracking
  features.
  **Source boundary:** Infinity Spec-Ops and Request SpecBall are already
  defined in N5.3 core rules p. 98 and represented by the current reference.
  ITS Season 18 p. 26 prohibits ordinary Spec-Ops in official tournaments;
  its separate TEAM-OPS Extra is on p. 28. This deferred customization task
  does not make the published core Skills ITS-only or require a configurator
  for core reference publication. Review source-chart exclusions against
  the maintained source evidence.

- [ ] **Data processing + Web backend + Web frontend:** Revisit loadout `disabled` and
  `minis` only when a reviewed source contract or roster-builder use establishes their
  player-facing meaning. Until then retain the source values without inferring either
  current availability or a miniature-count rule.

### Routing and long-term compatibility

- [ ] **Web frontend + Project infrastructure:** Design a **stateless, self-contained v2
  sharing format**, replacing the earlier server-side short-link registry proposal.
  **No `/s/<id>` lookup service, server-stored share-token strings, or user-authored
  content database.** Preserve decoding of existing v1 `s=` and legacy explicit links.
  - [ ] Define a versioned, scope-bound canonical typed payload and deterministic
    encoding/decoding, including normalization, meaningful ordering, default elision,
    ruleset/source revision, integrity checking, and error/migration behavior.
  - [ ] Benchmark complete URL length for realistic Unit Explorer, catalog, search,
    scenario presets and **large user-defined scenarios** against v1. Evaluate a
    compact binary codec and measured optional compression, without a server registry.
  - [ ] Prefer URL fragment payloads for authored content to avoid sending it in
    ordinary HTTP requests; test coexistence with existing `#rule-*`/other anchors,
    browser history, browser navigation, clipboard sharing, and soft navigation.
    Document remaining privacy exposure: fragments are not secret or encrypted.
  - [ ] Handle payloads too long for practical URLs with an explicit versioned
    import/export file; a short deterministic hash may verify or identify locally
    available content but **cannot replace the encoded payload** for arbitrary
    user-authored content.
  - [ ] Validate untrusted inputs with resource limits and safe text rendering;
    test compatibility, corrupt payloads, missing rule revisions, and round-trip
    behavior on a completely offline local installation.

- [ ] Before retiring or redirecting numeric routes, define and implement a
  per-domain slug-freezing, reviewed-override, alias/redirect, and canonical-URL
  compatibility policy. Until then, preserve the current contract: canonical generated
  links prefer stable domain slugs while numeric routes remain accepted compatibility forms.

### Concurrent-agent development safety

**Project domain:** Project infrastructure

- [ ] **Optional; explicit user request only:** Complete remaining
  multi-agent coordination; the [checkout/claim protocol](multi-agent-workspaces.md#activation-and-default-workflow)
  stays disabled by default. Implemented worktrees, claims, integration and
  recovery are documented there; see [focused acceptance](testing.md#agent-coordination-safety-acceptance).
  - [ ] Verify an owned Linux checkout's real claim/status round trip after
    authorized remote metadata-push access is restored. Keep interactive
    and pinned test checkouts independent; the earlier registry push was
    rejected without changing the existing remote claims.
  - [ ] Add inspected abandoned-task recovery, ownership transfer and
    cross-machine handoff; never auto-expire claims or overwrite an owner.
  - [ ] Complete named-checkout MCP Git operations and the remote worker
    allowlist without adding write access to validation checkouts.
  - [ ] Surface read-only workspace/claim/integration status in the monitor
    and verify real Linux refusal/race behavior before unattended use.

### Performance, storage, and build tooling

- [ ] **Deferred browser test-performance investigation:** Use the existing
  [Chromium benchmarks](testing-performance.md#controlled-chromium-concurrency-and-browser-reuse-benchmark)
  and failure-only API/DOM diagnostics. Linux four-slot and Windows two-slot
  settings remain unchanged unless repeated evidence supports a change.
  - [ ] Reproduce intermittent full-load Windows Glossary/Spec-Ops
    chart-visibility timeouts; isolated passing tests do not explain them.
  - [ ] Measure Scenario FAQ tail latency, fresh versus pooled contexts,
    and CPU/RAM under sustained parallel load before adjusting capacity.
  - [ ] Review cross-host optional PDF/staging source-byte coverage only if
    needed; label host-only and missing-source skips explicitly.
  - [ ] Consider a pinned Playwright test container only after verifying a
    suitable Linux test container engine, separate from production Compose.

- [ ] Compare otherwise equivalent deployment variants backed by SQLite and by
  `normalized.json`, with both variants exposing the same API and representative
  load scenario. Define the JSON variant's startup parsing, indexing, and caching
  semantics before interpreting performance results so the comparison measures
  runtime data models rather than repeated JSON parsing. Evaluate both request
  performance and deployment portability/multi-platform suitability before
  deciding whether a storage/query abstraction is justified.

- [ ] Retire legacy programmatic raw-SQLite readers and exporters when their
  remaining source-backed release-test and v1 determinism parity consumers have
  been replaced. The v1.3.0 CLI retirement is complete; the independent audit
  fixture and historical comparison paths remain intentional.
  Prefer verified normalized sources for new audits. Preserve source-only
  row fidelity, absent-versus-null values, exact occurrence/Extra relationships
  and fail-closed provenance. See the [data lifecycle](../data/README.md).
  This further migration is not a v1.3.0 release requirement.

### ITS, scenarios, and game tools

ITS Seasons 17 (V0.2) and 18 (2026.09.11) have completed source audit,
diagram and focused browser acceptance. All 36 season-mission definitions
(216 setups) have been reviewed; known source discrepancies remain disclosed.
See [release browser acceptance](its-season-database.md#release-browser-acceptance).
Final-candidate acceptance is governed by [the release checklist](releasing.md).
ITS 16 Part II and Survival Horror are implemented and registered in the
development build; outstanding acceptance and source-scope work is below.
The pinned source inventory is in the [data lifecycle](../data/README.md).

- [ ] Extend the versioned ITS reference library to remaining archived seasons
  and historical revision browsing as appropriate. ITS 17 V0.2 and ITS 18
  2026.09.11 are already published with independent selected revisions and
  source-family evidence. Preserve season/date isolation, curated differences,
  historical facts and the official Army app's authority for list legality.
  - [ ] Publish additional ITS-only FAQ clarifications after verifying exact
    season/scenario identity, version and bilingual citation; keep seasonal
    actions and rulings scoped to their reviewed context.
- [ ] **Data processing + Web backend:** Extend the shared scenario/Skill
  authoring model only where real reuse requires reviewed typed overrides.
  ITS 17/18 scenario coverage and canonical Skill consolidation are published;
  see [ITS database documentation](its-season-database.md).
  - [ ] Add narrow typed field overrides for remaining scenario components
    when needed, rejecting incompatible facts and preserving citations.
  - [ ] Review remaining ITS 17 V0.0/V0.1 historical differences, V0.2
    bilingual discrepancies, optional Extras and reusable components as
    justified by further publication or historical replay. All six original
    PDFs are pinned; do not infer cross-revision or cross-season equivalence.
  - [ ] Complete ITS 16 Part II V0.2 source and diagram acceptance.
    All 23 missions, six Army Points choices, independent registration and
    comparison inventory are implemented. Establish historical N5 compatibility
    without implying N5.3 equivalence, keeping the original N4-era Season 16
    distinct. Finish reviewing season-wide rules and event scope, including
    Resilience Operations as a tournament format and Stealth Operations as
    a mid-season event rule, not additional missions. Retain the bilingual
    discrepancies and remaining diagram checks identified in the
    [ITS 16 integration evidence](its-season-database.md#initial-its-16-part-ii-cross-season-comparison).
  - [ ] Complete Survival Horror visual and source-aware acceptance against the
    pinned bilingual PDFs. Its independent casual publication, fixed setup,
    victory conditions, scenario-local profiles, decision graphs, scoped Skills
    and comparison inventory are implemented. Preserve unresolved source
    discrepancies and verify the final presentation, including labelled
    decision branches, without treating player-selected placements as fixed
    official coordinates. See the [scenario data model](data-model-scenarios.md#fixed-battlefield-reference-contract-implemented-validation).

- [ ] **Data processing + Web frontend:** Extend the shared scenario geometry
  model and SVG renderer only when later seasonal content or the scenario
  editor requires unsupported, source-backed geometry. Preserve source
  provenance and compatibility fixtures; do not introduce an ITS-only format.

- [ ] **Data processing + Web frontend:** Build a **scenario creator/editor**
  using the canonical scenario component model and map renderer, with no server-side
  user-content storage (see `docs/data-model.md`).
  - [ ] Start from a blank scenario or copy/modify a published scenario without
    changing its authoritative identity, provenance, or rules; label edited copies as
    player-defined variants.
  - [ ] Select preset Deployment Zone/table geometry, complete rule sets or individual
    Rules/Skills; combine them with custom scenario elements, local Skills/rules,
    objectives, scoring methods, setup, roles, and end conditions.
  - [ ] Define a safe, extensible **typed custom-rule** vocabulary with explicit
    applicability, targets, timing, conditions, modifiers, units, and outcomes.
    Permit prose-only rules when semantics are not representable; do not imply
    InfinityDB can validate or execute unknown game mechanics.
  - [ ] Reuse schema validation, renderer and reference resolvers; test composition,
    conflicting overlays, source-version compatibility, untrusted text, and offline
    round trips with self-contained URLs and portable file import/export.
  Player-authored scenarios must not alter authoritative published scenarios or their acceptance.

- [ ] **Web backend + Web frontend:** Add an interactive Fireteam builder within a
  selected Army context. Build compositions from the canonical Fireteam projection and general
  Fireteam-rule facts rather than duplicating chart logic in the client.
  - [ ] Enforce Fireteam-local requirements and limits while composing a team: chart type,
    minimum/maximum counts, required choices, FTO eligibility, Wildcards, equivalence/alias
    semantics, and any other reviewed Army-local constraints represented by the canonical model.
  - [ ] Resolve the resulting Fireteam type and Level, then show the applicable bonuses from the
    same canonical Fireteam Level data used by the reference UI. Explain incomplete or invalid
    compositions in terms of the specific local requirement that is not satisfied.
  - [ ] Keep the tool narrower than a full Army-list legality engine. Unit availability and
    Fireteam composition must come from InfinityDB's maintained snapshot, while the official Army
    app/site remains authoritative for complete list legality.

- [ ] Add mission-aware list capability guidance once saved-list support exists.
  - [ ] Derive a transparent checklist from the selected ITS scenario and the
    imported profile data: ITS Specialist Troops, relevant equipment/skills,
    Reinforcement or Team-Ops constraints, and scenario interactions. Explain
    missing capabilities without declaring a list illegal or strategically
    inadequate.
  Temporary scenario-granted skills, designated Troopers, classified
  cards, tactical support and private information belong to per-game/session
  state, never to the replaceable Army snapshot.

- [ ] Provide an optional ITS organizer/event companion using portable, local
  event data rather than requiring server-side user-authored storage.
  - [ ] Support season-aware event setup: published scenarios, allowed extras,
    player count/round guidance, pairings, byes, score entry, and a printable
    control-sheet checklist. Do not infer an official ranking submission or
    replace the Online Tournament Manager.
  - [ ] Include setup aids from ITS documents while keeping organizer choices and
    local participant data clearly separate from official records.

- [ ] Add optional play-aid pages for core procedures, distinct from the unit
  database: order expenditure/ARO sequence, modifiers, movement/combat
  resolution, command tokens, and Fireteam quick reference. Use concise cited
  checklists rather than source excerpts.

### Native applications

- [ ] **Project infrastructure + Web frontend:** Evaluate adapting InfinityDB into
  native stand-alone Android and iOS applications. Compare BeeWare/Toga, Kivy, and other suitable
  Python-capable or cross-platform frameworks before committing to an implementation.
  - [ ] Evaluate candidates against InfinityDB-specific requirements: reuse of Python domain/data
    logic, local/offline SQLite snapshots and rules data, UI/navigation reuse versus rewrite,
    performance and startup cost, accessibility, platform-native integration, persistent storage,
    snapshot/update delivery, package size, signing/store distribution, and CI/release burden.
  - [ ] Build a small read-only proof of concept for at least one representative workflow (for
    example Unit or Fireteam browsing) before choosing a framework, and record which existing web
    assumptions would need to be separated into shared application services.
  If accepted, share canonical data/rules artifacts and semantics with the
  web client; revisit the domain taxonomy only for a permanent native frontend.

### User-owned tools and portable data

**Project domains:** Web frontend, Project infrastructure

Future personal-content tools use transient editing, privacy-aware
self-contained URLs and portable import/export, without mandatory accounts,
server-side saves or share-token registries. Optional device-local
persistence needs a separate privacy decision; the official Army app
remains authoritative for list legality.

- [ ] Build a curated unit-model image repository; do not assume open uploads.
  - [ ] **Data processing + Web frontend:** **Dependency-bound:** Automatically generate printable model
    identification sheets for all current factions and Armies/sectorials from
    the published `miniatures.db`. Begin once the curated database and
    representative image coverage are sufficient for useful, accurate sheets;
    retain the goal of complete current-faction coverage. Include Unit names,
    representative images, and explicit missing-image handling; consider
    optional older sculpts/alternatives. Provide print-friendly layouts and PDF
    export, with regeneration after Army or miniature database updates.
    Respect asset publication permissions and preserve canonical identities.
- [ ] Evaluate an offline/portable model-collection tracker without accounts.
- [ ] Support portable army lists, favourites and notes with export/import,
  independent of replaceable Army snapshots.
- [ ] Build army-list export/integration with game-mode and mission-aware
  capability guidance, without claiming tournament legality or disclosing
  hidden information; coordinate with the ITS guidance above.
- [ ] Add Developer-mode data-review screens for normalization warnings,
  unresolved placeholders and raw-archive record provenance.
- [ ] Extend archived snapshot browsing beyond the initial N5 Unit history
  where it becomes player-useful; existing ZIPs provide recovery.
