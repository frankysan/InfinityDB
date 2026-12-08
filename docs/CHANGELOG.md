# Changelog

All notable user- or operator-relevant changes to InfinityDB are documented here.
Each release with entries begins with a concise **Player summary** containing only changes visible
or useful to players; an empty pending section is omitted from the browser page. The remaining
sections preserve fuller user/operator release detail. Entries describe
meaningful release outcomes rather than detailed implementation history. New or materially revised
entries use the project-domain labels defined in `docs/project-domains.md`; historical release notes
are not retroactively relabeled.

## [1.4.0] - Unreleased

### Player summary

- **Skills:** Separated the Skill description and supplementary references from
  the definition card. Color-coded Requirements, Effects and Restrictions
  improve scanning in light/dark mode and faction themes. Consolidated Scenario
  and ITS Skills display exact definitions through a context selector instead
  of partial overview cards; comparisons follow the definitions. The same Skill
  cards appear within Scenario and Skill-typed Equipment references.
- **States:** Adopted the shared Skill-style definition cards with Activation,
  Effects, optional Restrictions and Cancellation sections. Kept reviewed
  clarifications, related rules and sources separate from the definition.
- **Weapons:** Grouped Weapon Chart profiles into a recognizable family card,
  with aligned statistics and range modifiers, all modes visible, and
  mode-specific supplementary rules and chart references outside the card.
  Omitted redundant name headings for unambiguous single-profile Weapons.
  Moved Weapon Properties and Traits into their owning card or mode header
  as linked badges, and improved spacing between detail sections.
- **Weapons:** Replaced repeated shared Ammunition rule sections with canonical
  previews on individual Ammunition statline links. Consolidated identical
  Weapon Chart citations across modes while preserving distinct source ownership.
  Placed Weapon introductions above the family card, and separated additional
  rules, related rules and source context into the page-level sections.
  Matched reference title-to-description spacing to catalog indexes and
  consolidated Skill/Weapon page spacing and card shell styling.
- **Rules tags:** Distinguished Skill types, Labels, Traits and Weapon Properties
  with colored outlines and consistently labelled reference previews.
- **Catalog references:** Added reviewed comparisons between Skills, Weapons
  and Equipment, with links in both directions. Skill pages display Compare
  before Related rules, side by side where space permits.
- **Scenarios:**
  - Added all 23 ITS Season 16, Part II: Uncharted Horizons (V0.2) missions,
    including five Direct Action missions, with six Army Points choices,
    scoring, scenario rules, battlefield maps and source citations.
  - Added Survival Horror in a separate Casual Scenarios collection, with
    fixed setup, cooperative Survivor and Slasher roles, scenario-specific
    profiles, victory conditions and Active Turn and ARO decision graphs.
  - Standardized ITS season titles and improved battlefield diagrams,
    including placement rulers, Heating Unit markers, gates and plague areas.
  - Consolidated equivalent ITS 16 actions into existing Scenario Skill pages
    while retaining contextual rules and citations. Corrected the ITS 17
    CivEvac and Casevac Skill classification.

### Added

- **Web frontend:** Added a developer-mode Component gallery using existing
  shared styles and rule renderers for visual review across theme palettes.
  Includes compact native and responsive statistics, fixed-column comparisons
  and shared Unit usage tables, plus a complete reference detail composition,
  peer catalog cards, responsive form controls, supplementary disclosures and
  reusable Unit profile layouts, grouped catalogs, configuration panels and
  technical fact lists, divided search/reference collections, panel stacks and
  inset reference panels. Links to live pages cover specialized domain layouts.
- **Data processing + Web backend + Web frontend:** Projected current accepted
  catalog comparisons into the Rules database, requiring explicit applicability
  and unambiguous endpoints for semantic comparisons. The catalog detail APIs
  expose reciprocal descriptions and evidence without loading curated files.
- **Data processing + Web backend + Web frontend:** Added the independently
  selectable ITS 16 Part II V0.2 publication with 18 standard missions and
  five Direct Action missions. Its 69 battlefield configurations cover six
  Army Points choices. Retained version-specific mechanics, scoring and
  source discrepancies. ITS 16 is presented alongside current N5.3 rules;
  this is not a declaration of historical N5.1 rules equivalence.
- **Data processing + Web backend + Web frontend:** Added the official 2026
  Halloween scenario, Survival Horror, as an independent casual publication.
  It includes a fixed 48-inch battlefield without an Army Points selector,
  role-specific setup and victory conditions without Objective Points, three
  scenario-local Slasher profiles and expandable, labelled decision graphs.
  Player-selected marker positions and divergent source readings remain explicit.

### Changed

- **Web frontend:** Consolidated shared reference reading widths, detail-stack
  spacing, compact focus styling, fact/relation grouping and checkbox geometry.
  Shared responsive table roles, profile layouts, catalog groups, controls,
  disclosures, configuration panels and reference stacks now replace repeated
  page-local styling across the major browser domains. Increased shared section
  and fact heading sizes and applied Oxanium to semantic tags and Skill types.
  Matched surface titlebar corners to the card radius and strengthened raised
  surface shadows while preserving the stronger reference-card treatment.
- **Web frontend:** Moved the Orders and AROs declaration matrix and its
  navigation links into Developer mode.
- **Web frontend:** Refined Scenario detail hierarchy with shared scoring
  cards, reading-width rule sections and end conditions alongside scoring;
  retained wider maps and local profile decision graphs. Separated mission rule
  prose from Skill cards, shortened the standard Specialist Troops reference,
  and linked to Skill detail pages instead of repeating their citations.
  Omitted redundant Effects headings from ordinary mission rule prose.
  Integrated the game-size selector into the Setup heading and grouped physical
  marker requirements with table-preparation facts rather than map notes.
  Simplified fixed objective awards and shared scoring timing; corrected the
  displayed timing of immediately scored objectives.
- **Data processing + Web frontend:** Consolidated all reviewed Core and ITS
  Specialist Troops definitions into the General Rule, preserving the ITS-only
  Repeater restriction and source evidence; shortened the Scenario reference
  and linked all applicable mission versions from the General Rule.
- **Web frontend:** Streamlined inherited Season Rules using shared prose and
  independent tournament and Extra disclosures, with contextual policies
  grouped alongside the applicable definitions.
- **Data processing + Web frontend:** Extended the reviewed comparison
  projection and shared Compare section to exact Scenario publication versions.
  Reconciled all 64 Scenario reviews after Specialist Troops consolidation;
  90 reviewed pairs qualify for publication across 63 Scenario versions.
  Stale comparison reviews in other domains remain withheld.
- **Web frontend:** Introduced a dedicated Skill definition card on Skill
  detail pages, with consistent title metadata, theme-aware fact headings,
  separate clarifications, source references and Unit usage.
- **Data processing + Web frontend:** Standardized season display titles:
  ITS Season 16, Part II: Uncharted Horizons; ITS Season 17: Seekers; and
  ITS Season 18: Overheat. Collection IDs and source revisions remain separate.
- **Data processing + Web frontend:** Expanded battlefield map geometry and
  visual guidance for ITS 16, including Heating Unit markers, schematic gates,
  contiguous Panic Room plague bands and centreline-based Exclusion Zone
  measurements.
- **Data processing + Deployment:** Expanded the matched runtime database set
  from four to six files, adding independent ITS 16 and Casual Scenarios
  databases. Local serving and container deployments use the same complete set.
- **Data processing:** Updated build provenance so descriptive package metadata
  edits no longer invalidate database freshness after rebuilding with the new
  manifest format. Build-relevant settings and source pins remain checked;
  existing manifests retain their original validation rules.

### Fixed

- **Web frontend:** Kept the Unit explorer result-count live status attached
  to the document while removing the obsolete hidden results toolbar.
- **Data processing + Web backend:** Consolidated reviewed ITS 16 Scenario Skill
  occurrences into existing Core/ITS canonical identities, retaining scoped
  routes, contextual rules and citations. Distinct actions remain separate.
- **Data processing:** Corrected the ITS 17 CivEvac and Casevac catalog types
  to Short Skill with the Movement Label, retaining the English/Spanish
  source wording as a disclosed interpretation.
- **Project infrastructure + Deployment:** Migrated Python package license
  metadata to the supported setuptools format and included the MIT license
  and third-party notices in the package and container build configuration.

### Upgrade notes

- **Deployment:** Upgrade the complete matched six-file database set together;
  do not combine the new application with a four-file v1.3.1 database set.
  See the [deployment guide](deployment.md).

## [1.3.1] - 2026-11-30

### Player summary

- Added NOT to the Unit Explorer's advanced categorical filters, alongside AND and OR.
- Expanded the Glossary and global search with Fireteam terminology, including Duo,
  Haris, Core, Fireteam Leader, Fireteam Level and Fireteams Chart.
- Made Skill types, Troop Types, Trooper Classifications, Template types and
  Fireteam rules searchable, with links to their relevant reference or Unit filters.
- Added official Template dimensions, measured Teardrop widths and estimated geometry to General Rules.
  Circular Template dimensions are shared with scenario descriptions and maps.
- Improved mobile search and form readability to reduce unintended focus zoom.
- Restored reviewed Peripheral and Controller relationships for the current Army snapshot.
- The accuracy and independence notice stays collapsed for two hours after manual dismissal,
  including across tabs and browser reopening.

### Added

- **Web frontend + Web backend:** Added scope-aware NOT matching and prospective
  exclusion counts for all six Unit Explorer categorical filters. Shared links
  preserve the selected operators.
- **Data processing:** Added six source-backed N5 Fireteam terms to the Glossary
  and global search.
- **Data processing + Web backend + Web frontend:** Projected existing Skill
  types, Army filter vocabularies, Templates and Fireteam references into
  Glossary and search, including contextual links and reviewed aliases.
- **Data processing + Web frontend:** Published official Template dimensions,
  separately identified physical Teardrop width measurements and estimated broad-end geometry.
- **Data processing + Web backend + Web frontend:** Unified Circular Template
  dimensions in General Rules, scenario text and map footprints; scenario labels
  use the official physical size rather than the gameplay distance conversion.
- **Acquisition + Data processing:** Added a unified Army and symbol maintenance
  workflow with resumable source preparation, a consolidated review of changes,
  exact-hash approval and validated runtime publication. Unchanged inputs can be
  accepted without rebuilding. Changed Army snapshots require reviewed source
  corrections, Peripheral identity reconciliation and a matching history endpoint;
  new history endpoints can be prepared automatically. The workflow does not
  commit, release or deploy automatically. See the [data update guide](../data/README.md#routine-update-preparation).

### Fixed

- **Data processing:** Renewed 300 reviewed Peripheral identity and Controller bindings
  for the current Army snapshot, preserving canonical identities and historical source
  bindings.
- **Web frontend:** Keep editable text fields, dropdowns and textareas at least
  16 CSS pixels on narrow and touch layouts to reduce unintended focus zoom
  without restricting manual zoom.
- **Web frontend:** Persist manual accuracy notice dismissal for two hours across
  tabs and reloads, restoring the expanded default at expiry.

## [1.3.0] - 2026-11-28

### Player summary

- **Armies and Units:**
  - Added N5 Unit profile and Army availability history, organized by revision date
    and type of change. Historical coverage is incomplete.
  - Added side-by-side Unit comparison, with selectable profiles and loadouts,
    a differences-only view and shareable comparisons.
  - Added direct links from Unit profile cards to official Infinity Army.
  - Improved Army overview cards, Unit Explorer filter counts and matching
    configuration displays. Adopted Generic Army terminology throughout.
- **Search and Glossary:**
  - Added live search suggestions in the navigation and live results while typing
    in Search, the Glossary and Unit comparison.
  - Expanded the Glossary with official, community and historical game terms,
    including Vanilla, Linkable and Pure Fireteam, and added common search aliases.
- **Rules and scenarios:**
  - Made rules, examples, explanations, FAQ clarifications, interpretations
    and source disagreements easier to distinguish.
  - Linked reviewed N5.3 Weapon and Equipment profile footnotes to the relevant rules.
    Uncertain footnote references remain visible.
  - Expanded ITS 17 and 18 coverage of season-wide rules, tournament formats
    and Extras, accessible from a new collapsible Season Rules section.
  - Corrected Equipment variant links and Scenario-specific Skill usage counts,
    and improved FAQ cards and scenario maps.
- Added eleven Army-inspired themes, independently selectable from Light, Dark
  or Auto mode. Saved scenario maps retain the chosen appearance.
- Added anonymous reporting of incorrect information or website problems from any
  page, when reporting is enabled.
- **Performance improvements:**
  - Faster global search and inline rules reference previews.
  - Faster loading of the Glossary, Orders/AROs and Skills, Equipment and Weapons
    catalogs, including Unit usage lists.
  - Faster Unit Explorer loading, Specialist Troops and other filtering,
    Extended results, pagination and Army availability selections.
  - Faster first access to Units after startup and quicker detail-page loading.

### Added

- **Armies and Units:**
  - **Web frontend:** Adopted Generic Army terminology in Army overview and
    Unit Explorer, and explained the community term Vanilla.
  - **Web frontend + Web backend:** Added side-by-side comparison of current
    Unit profiles and loadouts, with independent selections, live search,
    a differences-only view and shareable links.
  - **Data processing + Web backend + Web frontend:** Added collapsible N5
    Unit histories, distinguishing shared General-profile changes, Army-specific
    changes and former Army memberships. Available source history is incomplete.
    History is included in the Army database rather than a separate JSON file.
  - **Web backend + Web frontend:** Added direct links to matching Units in official
    Infinity Army, including multiple Army memberships and Reinforcement parents
    where the destination is known. Ambiguous or unsupported links are omitted.
- **Search and Glossary:**
  - **Web frontend + Web backend:** Added live search suggestions in navigation
    with direct links and keyboard navigation. Full search and ranking remain available.
  - **Web frontend:** Added live filtering in the Glossary and full search results,
    preserving shareable search selections.
  - **Data processing + Web backend:** Added eleven Game terms, made existing
    Fireteam terminology searchable in the Glossary, and added F2F/FtF aliases.
    Community usage does not establish gameplay rules.
- **ITS Season Rules:**
  - **Web backend + Web frontend:** Added a collapsible Season Rules section to ITS
    scenario pages for season-wide Rules, Skills, States and tournament policies,
    with citations and optional Extras identified separately.
  - **Data processing:** Expanded ITS 17 and 18 coverage of Civilians, Designated
    Targets, Classified Objectives, HVTs, tournament Army Lists, Long Service,
    tournament formats, scoring, pairings and byes. Added Treasure Hunters for
    ITS 17 and Resilience Operations and Team-Ops Tacball objectives for ITS 18,
    including structured Resilience Operations details. Sources include English
    and Spanish publications.
- **Web frontend + Web backend:** Added eleven Army-inspired themes based on
  faction colors, emblems and miniature paint schemes, available in Light and Dark
  mode and reflected in saved scenario maps.
- **Web frontend + Web backend + Deployment:** Added anonymous error reporting
  from any page, with optional page context the player can inspect before sending.
  Reports use configurable email delivery and are not stored by the application.
- **Army snapshot maintenance:**
  - **Data processing:** Added offline, provenance-pinned Army snapshot diff reports for
    maintenance, separating source changes, effective reference changes and unresolved evidence.
  - **Web frontend + Web backend:** Added a Developer-mode Army snapshot comparison
    screen for locally opened two-endpoint JSON reports, including change filters,
    exact values and recorded provenance without uploading private source evidence.
- **Web backend:** Served the existing branded PNG for conventional favicon requests.
- **Deployment:** Added a public Host-header override for direct Caddy release verification.

### Changed

- **Rules reference:**
  - **Data processing + Web frontend:** Linked reviewed N5.3 Weapon Chart
    footnotes to the relevant rules for each Weapon mode and Equipment profile.
    Original Traits and unresolved footnote markers remain visible.
  - **Web frontend:** Improved the visual distinction between gameplay rules,
    explanations, examples, reviewed interactions, FAQ clarifications and source
    disagreements, including scenario rules. Rules and explanatory text remain
    equally readable in every theme. Gameplay content is unchanged, and dates
    are shown for official changes only when verified.
- **Performance improvements:**
  - **Data processing + Web backend:** Materialized deduplicated General-profile
    selections during database generation; Extended Explorer and Unit details
    share them while preserving public profile and availability semantics.
  - **Data processing + Web backend:** Materialized composed current N5 Rules
    records during database generation for faster reference and catalog lookups,
    preserving scoped contributions, reverse relations and citations.
  - **Data processing + Web backend:** Materialized global search identities and
    normalized search terms across Army, Rules and ITS; preserved matching,
    ranking and public routes.
  - **Data processing + Web backend:** Materialized catalog summaries, filter
    identities and canonical Army detail usage with shared Unit display records.
    Contextual matching and curated detail enrichment remain dynamic.
  - **Web backend + Deployment:** Preloaded the shared Unit graph and official Army
    links before worker forks to reduce redundant first-access initialization.
  - **Web backend + Web frontend:** Reduced Extended Explorer and Unit comparison
    response payloads without changing matching or selection semantics.
  - **Web frontend:** Deferred history body rendering and Season Rules policy
    requests until expansion; removed redundant initial catalog detail rendering.
- **Web backend + Deployment:** Evaluated SQLite immutable connection mode
  against the complete runtime set; retained ordinary read-only connections
  because measured Linux request gains did not justify a separate policy.
- **Data processing + Project infrastructure:** Retired installed CLI
  `export --with-raw` and `database-health --require-raw`; use verified
  normalized source health instead. The source-row inspection CLI requires explicit
  input selection. Independent legacy release-audit and determinism
  parity consumers and prior private audit files remain supported.

### Fixed

- **Armies and Units:**
  - **Web frontend:** Distinguished Default, Reinforcements, Out of catalog and
    Legacy Army cards through theme-aware shading, and made expandable matching
    configurations easier to identify.
  - **Web backend + Web frontend:** Corrected Equipment filter counts and restricted
    Matching armies to playable Armies.
  - **Data processing + Web frontend:** Corrected historical Skill distances and MOV
    changes to follow the cm/in preference without closing open History sections.
- **Rules reference:**
  - **Data processing + Web backend + Web frontend:** Corrected links to rules for
    reference-only Equipment variants and added MSV as an alias for Multispectral Visor.
  - **Web frontend:** Improved FAQ card spacing and made backgrounds consistent,
    preserving special styling for source discrepancies.
- **Scenarios:**
  - **Web backend + Web frontend:** Changed Scenario-specific Skill usage counts
    to show scenarios rather than Units.
  - **Web frontend:** Reduced excess space in Tactical Support cards.
  - **Web backend:** Aligned vertical placement ruler labels near map edges,
    without changing measured distances.
- **Appearance:**
  - **Web frontend:** Darkened the Nomads sidebar to better reflect its faction colors.
  - **Web backend:** Corrected direct SVG viewing for scenario maps, Army and Unit
    symbols, Silhouettes and the logo without weakening HTML security.
- **Data processing:** Included Unit history in normal runtime builds and required
  an explicit opt-out for history-free development builds.
- **Project infrastructure:** Corrected identical-tree CI reuse when GitHub's newer API omits PR merge identity.

### Upgrade notes

- Use the matched four-database set and graphical publication bundled with v1.3.0.
  Older database schemas are not supported by the complete serving path.
- Anonymous error reporting is disabled by default. Configure the private SMTP
  settings described in the deployment guide to enable it; ordinary browsing
  does not require SMTP.
- For source-only inspection and export health checks, use verified normalized JSON
  rather than the retired installed CLI raw SQLite options.

## [1.2.2] - 2026-11-26

### Player summary

- Improved standalone scenario SVG compatibility and range helper endcap contrast.
- Extended Unit Explorer results now show General profiles, including the
  Skills, Equipment and Weapons shared by their profile variants.
- Army filter counts and the Armies summary reflect matching Units and their
  visible availability. Matching armies shows the availability total and a
  collapsible breakdown by Army type. Army overview links use current filter defaults.
- Faster Unit Explorer initial loading, filter changes and Extended results,
  with unchanged matching and availability semantics.
- Faster Unit details, Skill and Weapon catalogs, scenario Skill pages and
  global search. Skill and Equipment pages transfer less data in normal mode.
- Consolidated equivalent Scenario Skills across Core N5 and ITS seasons, with
  applicable scenario links and exact seasonal or mission-specific differences.

### Added

- **Web backend + Web frontend:** Show only the General profiles in Extended
  Unit Explorer results, including shared Skills, Equipment and Weapons as
  plain text. Army-specific variants and loadouts remain on the Unit page.
- **Data processing + Web backend + Web frontend:** Group reviewed equivalent
  Scenario Skills and ITS CivEvac/Casevac into canonical catalog and Search
  identities; retain context-specific rules, source citations and scoped routes.

### Changed

- **Web backend + Web frontend:** Reduce repeated Unit Explorer filtering and
  General profile work; accelerate Unit Profile help, reference catalog loading,
  scenario Skill lookups and global search. Load exact variant usage on demand
  in Developer Mode rather than transferring it for every Skill or Equipment page.
- **Project infrastructure:** Reuse successful hosted validation for identical
  merge trees when the release evidence checks permit it.
- **Project infrastructure:** Support representative Unit Explorer HTTP capacity
  workloads and disposable runtime-image capacity measurements.

### Fixed

- **Web backend:** Resolve map colors and font sizes before SVG serialization and
  draw contrasting ruler endcaps without changing measurement coordinates.
- **Web backend + Web frontend:** Calculate Army usage across the filtered Unit
  population before pagination, respecting optional availability settings.
  Army overview links use Same profile and AND defaults and enable
  Reinforcements for Reinforcement sections.

## [1.2.1] - 2026-11-25

### Player summary

- Updated to the November 25, 2026 Infinity Army data, including
  the Shadowcrow Operator, revised Unit profiles and Fireteam Charts.
- Clarified scenario and Skill descriptions, setup instructions and differences
  between the English and Spanish rules.

### Changed

- **Data processing:** Refreshed all 58 Army lists from the November 25
  snapshot and rebuilt the runtime database set.
- **Data processing + Web frontend:** Added the Shadowcrow Operator symbol
  while preserving all existing published SVGs and compatibility URLs.
- **Data processing + Web frontend:** Revised player-facing core and ITS scenario,
  Skill and Extra copy to explain gameplay directly while retaining source
  citations and unresolved rule differences.

## [1.2.0] - 2026-11-23

### Player summary

- Added the complete ITS Season 17 (16 missions) and ITS Season 18 (20 missions)
  catalogs, with source-cited scoring, deployment maps for six game sizes and
  season-specific rules. Select the season; each uses its current revision.
- Grouped scenarios alphabetically by Standard and Direct Action. Setup cards
  show objective and HVT counts, Reinforcements suitability and applicable
  Tactical Support options. Double Bind offers its alternative Main Objective sets.
- Improved scenario maps with distinct zones, clearer placement rulers, exact
  marker and Circular Template sizes, and four Wide Gates on central rooms.
- Added searchable scenario-specific and season-wide Skills, with standard
  Requirements, Effects, declaration types and Labels, and season-specific
  Casevac States.
- Corrected mission-specific scoring, placement, objective and Skill details;
  known differences in the official sources are disclosed on the relevant pages.

### Added

- **Data processing + Web backend + Web frontend:** Published the September
  2026 ITS Season 18 hotfix as the current selectable publication. Added Crossing Lines, Double Bind,
  The Dig, Annihilation, Cutthroat, Superiority, Uplink Center, Hardlock and
  B-Pong, Akial Interference, Evacuation, Neutralization, Provisioning and
  Area of Interest, Data-Harvest, Last Launch, Corporate Appropriation,
  Outbreak and Critical Intervention, with reviewed source citations, scoring, geometry,
  special rules and source discrepancies. Historical September 1 Battleground
  facts remain preserved in the curated source family, not the public selector.
  Double Bind exposes mutually exclusive Main Objective sets in the scenario
  viewer, and the shared map renderer supports circular and corner deployment
  geometry. Exclusion Zones have diagonal hatching, Antenna Zones of Influence
  and Battleground Sectors have distinct colors, misplaced Deployment Zone
  labels are corrected, and antenna/Console/deployment-radius placement
  rulers are now visible. B-Pong distinguishes the Tracking Beacon from
  Consoles and records conflicting bilingual marker-size and movement rules.
  Akial Interference documents the shared/private Classified Objective workflow,
  Emission and Signal Filtering at its central Antenna, and source ambiguity
  about failed attempts versus per-round activation limits. Evacuation
  adds four schematic Civilians and two Extraction Consoles, with source-pinned
  game sizes and bilingual activation/Classified wording discrepancies.
  Neutralization adds four Antenna-centered Circular Template Areas and two
  central Tech Boxes; extraction-capacity and Carrier Marker State wording
  remain explicitly scoped as source issues. Provisioning adds three diagonal
  Tech-Coffins holding four Supply Boxes, player-placed Safe Areas, and
  end-game Control scoring, with bilingual pickup and Token-disposition
  differences and source-language Reinforcements suitability explicitly recorded.
  Area of Interest adds three player-placed Zones of Operations, a central
  Communication Antenna with round-based activation scoring, and INTELCOM
  Support and Control. English/Spanish ARO and end-round wording differences
  remain disclosed. Data-Harvest adds three central Tech-Coffins, six
  extractable Data-Harvesters, four player-placed enemy-side Designated
  Zones, and per-round/at-game-end activation and neutralization scoring.
  Last Launch adds ID Scanners and Checker, an 8-inch Launching Tower with
  highlighted No Deployment area, Trooper extraction, specialist comparisons,
  and No Quarter. Corporate Appropriation adds paired Prototypes and Panoplies,
  exclusive own-Prototype scoring, the ADS profile, Panoply Chart, and
  physical marker dimensions. Outbreak adds the central Alpha Infected,
  four player-placed Infected, two player-placed Stabilization Zones,
  and Scan/Stabilization/CivEvac objectives without Classifieds.
  Critical Intervention completes the twenty-mission hotfix catalog,
  with Attacker/Defender roles, an 8-inch Server Room, Inhibitor
  Antenna, schematic defensive Turrets, asymmetric scoring and INTELCOM.
  Both language editions print a 12-OP Defender total; it is preserved
  as a source issue rather than silently capped at 10. Known bilingual
  discrepancies remain disclosed.

- **Data processing + Web backend + Web frontend:** Published all sixteen
  ITS Season 17 V0.2 missions as an independent season, with scoring, geometry,
  rules and citations appropriate to that season. Added its Tactical Support
  selection rules and twelve effects, Resilience Operations Extra, and historical
  CivEvac and Casevac Skills and Casevac State. Same-named scenarios and Skills
  retain season-specific meanings; for example, Outbreak's Alpha Infected scoring
  differs between seasons, and CivEvac/Casevac retain their historical Short
  Movement Skill declarations. ITS 18 also includes Team-Ops and Request a Tacball
  scoped to the Team-Ops Extra.
- **Data processing + Web backend + Web frontend:** Added Scenario-specific Skills
  to the normal Skill catalog and Search, with direct context links and reviewed
  Requirements and Effects for all 31 ITS 18 and 22 ITS 17 scenario actions.
  Added missing actions in Double Bind, The Dig, Corporate Appropriation,
  Neutralization and Provisioning, and exposed Core scenario Skills with their
  exact N5 citations. Skill cards show their source-declared Labels (including
  Attack and Scenario) and declaration types without duplicating type suffixes.

### Changed

- **Web frontend:** Scenario catalogs are alphabetical within Standard and
  Direct Action groups. Scenario setup shows per-player Classified Objectives,
  Tactical Objectives and HVT counts (including explicit non-use), shared
  Classified counts where relevant, ITS 17 Tactical Support options and both
  seasons' Reinforcements suitability. Tournament and Extra rules have separate
  padded cards. Absent suitability labels and bilingual discrepancies remain
  distinct from explicit exclusions.
- **Web backend + Web frontend:** Improved the downloadable scenario maps.
  Physical marker descriptions
  distinguish 25 mm Defensive Turret Tokens from S2 Models, 25 mm Civilians and
  Hardlock's Beacon. Evacuation and Critical Intervention preserve unspecified
  placement clearances. ITS 17 B-Pong renders its verified 25 mm Tracking Beacon
  to scale, while ITS 18 retains the official diameter conflict. Placement rulers
  are clearer in Double Bind, B-Pong, Crossing Lines and Neutralization; Crossing
  Lines shows Antenna offsets of 6, 8 or 12 inches for the relevant table.
  Removed redundant center and mirrored measurements, including in Core N5
  Domination and Supplies.
- **Data processing + Web backend:** Consolidated ITS 18 revision history into
  one source family and introduced versioned reusable scenario and Skill
  definitions with exact season-local citations and reviewed overrides.
  Unchanged material can be reused without conflating different season rules.
  Superseded revisions remain internal evidence rather than selectable publications.

### Fixed

- **Data processing + Web backend:** Circular Template Areas explicitly use a
  12 cm diameter. The fixed Double Bind and Neutralization footprints use
  a physical radius of 6 cm rather than a schematic 2.5 inches; player-placed
  zones retain their size without invented coordinates. Critical Intervention's
  40 mm Inhibitor Antenna is tangent below the Server Room with the left edges
  aligned. Critical Intervention and Last Launch show four Wide Gate openings
  and a ruler beneath their central 8-inch rooms; gate widths are schematic.
  Room and gate labels are clearer and avoid adjacent markers.
- **Data processing:** Corrected ITS 18 Crossing Lines' Shasvastii Domination
  wording and disclosed the source discrepancy. ITS 17 Outbreak uses its
  historical Infected separation rule and excludes Secure Treasure.
  ITS 17 Crossing Lines requires one HVT per player under its deployment rule,
  unlike ITS 18's explicit exclusion.
- **Deployment:** Tagged production images use the release version rather than
  a development worktree suffix. Image cleanup skips tags referenced by running
  or stopped containers, without failing an otherwise healthy deployment.

### Upgrade notes

- **Data processing + Deployment:** The required runtime set now consists of
  `army.db`, `rules_n5.db`, `its_17.db` and `its_18.db`. Upgrade the complete
  source-matched set together. The standard offline builder and release image
  include all four files; older three-file directories do not satisfy current
  startup validation. Rollback uses the matching retained release image.

## [1.1.0] - 2026-11-15

### Player summary

- Expanded Unit Explorer with multi-selection across six categories,
  per-filter AND/OR switches, and a global matching scope (same profile,
  same loadout or anywhere in Unit). Prospective counts show the number of
  matching Units after selecting each option. Unavailable options are omitted;
  currently unmatched options remain selectable.
- Recognizes Repeater equipment on KISS! (Repeater) in Bit & KISS
  without confusing it with the alternative Deployable Repeater loadout.
- ITS Season 18 scenario pages offer explicit tournament and optional Extra
  context selection. Event-only Spec-Ops restrictions no longer appear as
  default N5 Skill restrictions.
- Refreshed Army, Unit, Peripheral, Order and Characteristic symbols while
  preserving the existing Seed Soldier image URL.
- Added links from reviewed N5.3 Weapon Chart footnotes to their rules, while
  keeping unverified or conflicting source markers distinct from Traits.

### Added

- **Web backend + Web frontend:** Added searchable, shareable multi-selection for
  Skills, Equipment, Weapons, Troop Type, Classification and Characteristics.
  Each category has its own AND/OR switch and a global Same profile / Same loadout /
  Anywhere in Unit selector, with prospective logical-Unit counts that equal the
  result total after choosing an option. Original source-usage counts remain
  available to API callers; historical filter links retain legacy semantics.
  Optional-unit Settings control which options appear in each menu.
  Filtered profile/loadout results also compare matching configurations in an
  expandable disclosure, highlighting selected differences in Skills, Equipment,
  Weapons and Points/SWC instead of repeating identical Army source labels.
  Disabled loadouts cannot independently satisfy filters; explicit Includes
  still contribute their capabilities to a matching parent loadout.
  Disabled Unit options do not contribute Skills, Equipment, Weapons or
  Include targets to Anywhere in Unit matches.
- **Project infrastructure + Data processing:** Added explicit PDF-layout
  selection to the Reinforcements evidence auditor, preserving original source
  labels, byte pins and applicability findings. Legacy paths remain the default;
  changing the selected layout does not migrate files or change published rules.
- **Project infrastructure + Acquisition:** Added an explicit local-workspace
  layout for verifying and previewing staged Army, Wiki and raw-symbol snapshot
  pairs. Legacy activation remains the default; neither selection changes
  Syncthing folders or migrates existing sources, PDFs or overrides.
- **Data processing + Web backend:** Added deterministic multi-season ITS
  publication validation and synthetic duplicate-slug acceptance, preserving
  explicit source ownership and independent season/revision selection.
  No additional real season content is included in this release.
- **Data processing + Web backend + Web frontend:** Added source-cited ITS Season 18
  play-context policies with explicit tournament, TEAM-OPS and Reinforcements
  Extra selection. The policy API never applies a context by default; scenario
  pages show only policies chosen by the player and link to their official
  source references.
- **Data processing + Web frontend:** Distinguished N5.3 Weapon Chart footnotes
  from gameplay Traits and linked reviewed rules for Mines, grenades, E/M
  weapons, Deactivator and Sepsitor Plus. Unverified footnote destinations
  remain unlinked, and differing Army/PDF markers remain visible without
  exposing internal issue IDs to players.
- **Data processing + Project infrastructure:** Added `database-health --db-dir`
  to inspect a complete runtime directory offline, including SQLite integrity,
  source-matched references and file fingerprints. Missing or mismatched data
  produce an unhealthy report without changing the selected files.
- **Data processing + Project infrastructure:** Added an offline complete-runtime
  build with `build --db-dir`, using a selected local Army archive and maintained
  references. The build records shared input provenance, validates all outputs
  before replacing the selected files, and retains existing outputs when
  generation or validation fails.
- **Data processing + Web backend + Deployment:** Embedded exact reviewed
  Skill/Equipment occurrences in Rules for complete runtime builds, removing
  the variant-usage JSON requirement while preserving group counts, source
  contexts and browser links. Damaged or mismatched embedded data is rejected.

### Changed

- **Web frontend:** Consolidated matching Peripheral metadata and exact
  Included-loadout links into one **Included peripherals** row on Unit
  profiles. Unresolved attachments and merely selectable Controller-access
  pools remain distinct, so an eligible Peripheral is never presented as
  automatically included; separate Peripheral Trooper profiles are retained.
- **Web backend + Web frontend:** Simplified General-profile loadout details:
  when every compatible loadout has the same Skill, Equipment or Weapon but
  with different extras, General shows its base form once. The plain variant
  is omitted from individual loadout details, while extra-bearing variants
  remain explicit (including Harbingers' Breaker Pistol).
- **Web frontend + Web backend:** Made AND the default for new Unit Explorer
  selections, while preserving historical OR behavior for older shared URLs.
  Kept the OR/AND switches available even without selections. Combined filters
  respect compatible Army/profile/loadout contexts.
- **Web frontend:** Simplified Specialist Troops choices to the functionally
  distinct **Standard set** and **Any** options. Existing scenario-specific API
  requests remain available; old equivalent Unit Explorer selections still work.
- **Project infrastructure:** Reorganized maintained developer tools by domain
  and moved local research/build outputs to the ignored `local/` workspace.
  Retired superseded development plans and reports while preserving active
  documentation and reproducible release inputs.
- **Acquisition + Project infrastructure:** Moved Army JSON and Wiki/Human Sphere
  snapshot acquisition to standalone producers, retiring the in-tree downloader
  and producer-export commands. InfinityDB remains an offline consumer of pinned
  archives and provenance manifests.
- **Data processing:** Normalized Army exports and complete runtime builds no
  longer produce a raw Army SQLite companion by default. Explicit raw-source
  export remains available for workflows that require it.
- **Acquisition + Data processing:** Symbol acquisition and graphical processing
  now use the external producer. InfinityDB continues to verify and promote its
  handoff; the retired in-tree processor can no longer resume old builds.
- **Data processing + Web frontend:** Published the approved external symbol
  artwork and retained the former Seed Soldier filename as a byte-identical
  compatibility alias. Existing image links continue to work.
- **Web backend + Data processing:** Preserved scenario-specific N5 FAQ
  applicability across seasons: a core mission's ruling cannot follow an
  independently published ITS mission merely because both share an ID.
  General N5 rulings remain available in valid selected seasons.
- **Data processing + Web frontend:** Removed ITS-specific Spec-Ops/TEAM-OPS
  restrictions from the default N5 Spec-Ops and Request SpecBall rules cards,
  retaining their core Skill semantics and bilingual printing caveat.
- **Data processing + Web backend + Deployment:** Retired loose deployed-object
  JSON serving, legacy v8/v9 build modes and image assembly, and v1 variant
  publications. Current builds and images require database-embedded deployed
  objects and v2 variant data; obsolete inputs fail closed. Older releases
  remain recoverable through their matching retained images.

### Fixed

- **Data processing + Web backend:** Published a reviewed, source-archive-pinned
  correction for Repeater equipment on the KISS! (Repeater) loadout of
  Bit & KISS (Unit #965). The selected KISS loadout, not Bit's Trooper
  profile or unrelated loadouts, owns the added property; its separate
  Deployable Repeater alternative remains unchanged.
- **Web backend:** Corrected Unit Explorer option counts for logical Units
  merged from multiple Army source records, so selected Skills and Weapons
  match the number of displayed Units, including BS Attack and Adhesive
  Launcher Rifle. Contextual profile/loadout restrictions remain intact.
- **Web frontend:** Removed unnecessary count flicker during filter updates,
  kept scrollbar gutters clear of counts and made individual Clear buttons
  reset their corresponding option search text as well as selections.
- **Acquisition + Data processing:** Kept snapshot provenance byte-exact across
  standalone producers and the offline consumer. Manifest collisions fail
  without replacing prior evidence, and acquisition rollback preserves a
  competing producer's manifest even when its bytes are identical.
- **Deployment + Web backend:** Added the ITS season-policy API route to the
  bounded metrics-history allowlist, preserving request history for that route
  without accepting arbitrary metric labels.

### Upgrade notes

- **Deployment + Data processing:** The release ships a matched Army, Rules
  and ITS Season 18 SQLite runtime set. Use the accompanying release image and
  artifacts together; current images no longer consume the retired loose
  variant-usage, Weapon publication or deployed-object JSON files. The existing
  1.0.1 image remains the recovery path for the earlier format.
- **Acquisition + Data processing:** Source rebuilds use pinned Army ZIPs and
  matching manifests under `local/data/`; Wiki/PDF research inputs also live
  there. Existing ignored source files are not migrated automatically.
  Production images require none of those local acquisition files.

## [1.0.1] - 2026-11-09

### Player summary

- Added the ability to save scenario maps directly as SVG images through the browser's
  image context menu, retaining the selected Light/Dark theme, Army Points and distance units.
- Completed Battleground map labels and measurements for both Deployment Zones and all
  three Sectors, including the Objective Points available to each player.
- Added clearer spacing between Orders & AROs controls, scenario rules and reference cards.
- Identified upcoming release notes by their target version and marked them as unreleased.

### Added

- **Deployment:** Added a disposable Docker image preview for staged or tracked runtime
  artifacts. It checks packaged data, startup health and reference APIs, then cleans up
  the preview container and image without replacing the deployed service.

### Changed

- **Web backend + Web frontend:** Added version-specific headings for upcoming release notes,
  showing the target version and Unreleased status without a release date.
- **Web backend + Web frontend:** Kept scenario maps as ordinary images that can be
  saved directly. Each standalone SVG embeds the selected theme palette, and the map
  updates when display preferences change.
- **Data processing + Web backend:** Made `build-rules` write current Rules to
  `local/rules-standalone.db` and prepare a complete local runtime for `serve` by default.
  Explicit `--output` selects a standalone Rules-only build; `--legacy-v8` and `--legacy-v9`
  retain older formats. Direct writes to the tracked release Rules database are rejected.

### Fixed

- **Data processing + Web frontend:** Completed ITS Season 18 Battleground maps at every
  supported game size with Deployment Zone A/B labels, the table center line, Sector scoring
  for both players and depth measurements for both Deployment Zones and all three Sectors.
  Measurements follow the selected inches/centimeters preference.
- **Web frontend:** Added vertical spacing between Orders & AROs declaration controls,
  the optional scenario card and the following reference cards.
- **Data processing + Web backend + Deployment:** Restored the
  `build --compact` → `build-rules` → `serve` checkout workflow, using
  up-to-date local Rules, exact-variant data and Weapon citations without
  requiring Docker release publication. Docker uses only verified, matched release
  artifacts. `serve` selects the verified local runtime when present and reports
  incomplete or stale builds with instructions to rebuild. A checkout
  without a local runtime uses the tracked release data; an explicit `--database` bypasses
  automatic selection.
- **Data processing + Deployment:** Promoted the verified v10 Rules database
  and matching variant/Weapon publications together, retaining existing
  rules semantics and the improved Battleground map. Embedded reviewed deployed
  objects in the rules database and preserved independent JSON compatibility
  for legacy release images.
- **Data processing:** Updated shared Rules staging to retain the current database
  format and rebuild its reviewed deployed-object model, preserving Restrictions
  and source pairing after the v10 migration. Updated source audits and staging
  comparisons to read embedded objects without requiring a legacy JSON file.
- **Web frontend:** Fixed keyboard navigation between Army overview cards and
  Back/Forward through their fragment links. Kept the existing page in place so
  focus stays on the linked card instead of racing a page reload.
- **Deployment + Project infrastructure:** Fixed deployment file permissions after saving
  private installer settings. Kept the settings file restricted to its owner without
  applying that restriction to subsequent checkout files, and ensured the metrics-history
  helper remains readable by its service user. Preserved fingerprinted SVG bytes across
  checkouts to avoid line-ending changes invalidating release verification.

### Upgrade notes

- **Deployment:** Changed direct Docker builds to require a prepared runtime bundle under
  `data/runtime/`, created with `python -m tools.prepare_runtime_bundle`; `deploy.sh` handles
  this preparation automatically. Current Rules store deployed objects in the database,
  while legacy images retain their separate JSON file. Deployment requires the matched
  Army/Rules databases and variant/Weapon publications for the selected release.
- **Data processing + Web backend:** Preparing the automatic checkout runtime requires
  `build --compact` before `build-rules` so the paired raw Army data is available for
  exact-variant references.
  An existing stale local runtime requires rebuilding before `serve` can use it.

## [1.0.0] - 2026-11-07

### Player summary

- Expanded the N5.3 reference with linked explanations of the Player Turn, Orders and AROs,
  Command Tokens, movement, combat, Hacking and Fireteams, with citations beside the rules.
- Added searchable Weapon Properties, expandable Ammunition help and separate profiles for
  17 deployed objects. Expanded Equipment and Glossary references and made more source links
  available directly from Unit and Weapon profiles.
- Added 29 dated FAQ clarifications beside the affected rules and scenarios, and explained
  known disagreements between Army, rulebooks, Wiki pages and language editions in context.
- Added scenario-specific Specialist Troops filtering, optional Reinforcements references
  and the ITS Season 18 Battleground pilot with game-size-specific maps and scoring.
- Improved rules charts, core-scenario maps and narrow-screen Unit pages. Added clearer
  keyboard navigation and page announcements, and made the accuracy notice collapsible.

### Added

- **Data processing + Web backend + Web frontend:** Added Game Sequence and Order Pool
  references covering the five phases of the Player Turn, Tactical Phase checks, Combat Group
  Order ownership, hidden and off-table Orders, unused Orders and repeat spending. Explained
  the source disagreement over Lieutenant Order eligibility alongside the supported reading.
- **Data processing + Web backend + Web frontend:** Added an Orders/AROs quick reference
  linking core declarations to their rules, with scenario actions and Request Reinforcements
  separately identified. Added an ARO overview covering eligibility, declaration timing,
  valid targets, one reaction per Order, default Burst and the restriction on splitting Burst.
- **Data processing + Web backend + Web frontend:** Added a Command Tokens reference
  explaining the shared four-token match pool and Strategic, Executive and Operational uses,
  including first-turn restrictions, expenditure timing, eligible actions and repeat-use limits.
- **Data processing + Web backend + Web frontend:** Added Initiative Roll and Combat Group
  references covering Lieutenant WIP, rerolls, turn-order and Deployment choices, the
  ten-member Combat Group limit, Peripheral capacity, group information and transfer exceptions.
  Added separate Army Retreat! and Standard Game references explaining the survivor check,
  Loss of Lieutenant, recovery and evacuation, and the Standard Game's rounds, scoring and
  ending conditions without applying those endings to scenarios.
- **Data processing + Web backend + Web frontend:** Added a Game Modes table with six
  N5.3 game sizes, Army Points, base SWC, recommended table and Deployment Zone dimensions,
  estimated play times and Retreat! thresholds. Kept setup recommendations distinct from
  scenario-specific requirements.
- **Data processing + Web backend + Web frontend:** Added a dedicated General Rules page
  for the N5.3 Restrictions chart, covering six subjects and fourteen prohibitions, including
  mounted Motorcycles, upward movement, ladder use and Lieutenant selection. Linked related
  Skill, Equipment and State restrictions to their source context in Developer Mode.
- **Data processing + Web backend + Web frontend:** Expanded movement and battlefield geometry
  references for Move, Climb, Jump, Line of Fire, Cover, zones, Coherency and replacement
  positioning. Added supporting-surface requirements, vertical-movement and posture exceptions,
  and linked Silhouette explanations, including S0 and SX alongside the existing S1–S8 diagrams.
  Expanded Deployment Phase help with base placement, contact, fit, Prone and pregame measurement
  restrictions.
- **Data processing + Web backend + Web frontend:** Added eighteen suggested terrain
  combinations, including optional difficulty, combined visibility and conditional Zero-G.
  Made Narrow Gate and Wide Gate discoverable through search and the Glossary, linking to
  Access Width.
- **Data processing + Web backend + Web frontend:** Expanded linked combat references for
  the Order Expenditure Sequence, Coordinated Orders, Guts Rolls, Face to Face and Saving Rolls,
  Special Dice and Mixed Weapons. Added BS/CC Attack explanations for shooting into close
  combat, Coup de Grâce and multiple-Trooper attacks, plus distinct Direct and Impact Template
  guidance for targeting, cancellation, Dodge, Criticals and scenery.
- **Data processing + Web backend + Web frontend:** Expanded Hacking Area, Firewall,
  Supportware and Modifiers Explained references with linked targeting, timing, exceptions
  and recovery guidance. Added N5.3 chart citations to Hacking Device references alongside
  their Wiki sources.
- **Data processing + Web backend + Web frontend:** Expanded Weapon references across
  CC Weapons, Pistols, Rifles, Sniper Rifles, heavy and support weapons, Mines and deployed
  objects. Explained mode-specific placement, charges, templates and effects for Weapons
  including D-Charges, Disco Baller, SymbioBomb, Pitcher and Mine Dispenser. Made Breaker
  Marksman Rifle searchable even without current Unit usage.
- **Data processing + Web backend + Web frontend:** Added searchable Weapon Properties with
  linked previews and cited examples, including Plasma, Viral, Breaker, K1, MULTI,
  Monofilament, Silenced, AP combinations and N+E/M. Added expandable Ammunition help on
  Weapon profiles while preserving each mode's Saving Rolls, Traits, Labels and States.
  Added exact N5.3 Weapon Chart citations for reviewed profiles and individual modes.
- **Data processing + Web backend + Web frontend:** Added standalone profiles for 17 reviewed
  deployed objects, with source links, delivery methods and explicitly disputed or unavailable
  attributes. Covered WildParrot's two placement methods, FastPanda's Perimeter deployment
  and Armed Turret profiles, and retained the unresolved Mine Dispenser subtype. Linked
  reviewed delivery sources to their carrying Unit profiles and loadouts where established.
- **Data processing + Web backend + Web frontend:** Added 29 dated FAQ clarifications beside
  the Equipment, Scenarios, Skills, Traits, States, General Rules, Hacking Programs and
  Fireteams they affect. Linked current English/Spanish answers and retained the original
  FAQ version where applicable. Added a General Deployment repositioning reference and
  identified the Ancillary scoring answer's Annihilation-only scope as InfinityDB's reviewed
  interpretation, with the source ambiguity disclosed.
- **Data processing + Web backend + Web frontend:** Added a Specialist Troops reference and
  a Unit Explorer filter with InfinityDB Standard, Domination, Supplies and Firefight choices.
  Results identify candidate Units for the selected context without implying that every
  profile qualifies.
- **Data processing + Web backend + Web frontend:** Added optional Reinforcements Extra,
  Commlink and Request Reinforcements references, with links to Reinforcement Section pools,
  their owning Armies and filtered Unit Explorer views. Marked the procedures as **N4-origin**
  because current N5/ITS references had not established that the historic procedures were
  reissued unchanged. Scoped Commlink (+1)/(+2) Trooper-limit increases to that Extra,
  preserving the normal N5 roster limit.
- **Data processing + Web backend + Web frontend:** Added a separate Request SpecBall
  reference covering eligibility, token drop and collection, Enhanced Profiles and SpecBot
  handling, with links distinguishing it from Request Speedball and ITS TEAM-OPS procedures.
- **Data processing + Web backend + Web frontend:** Added scenario collection and revision
  selection, plus the ITS Season 18 Battleground pilot with size-specific maps, Sectors,
  end-of-game scoring and special rules. Updated shared scenario links to retain the selected
  collection and game size.
- **Web backend + Web frontend:** Added Equipment such as Cubes and TinBots to the Glossary
  with links to their reference pages. Added source citations to embedded Attribute,
  Game-term and Unit Profile definitions and contextual profile-notation help, and exposed
  Label vocabulary sources with their scope clearly identified.
- **Web backend + Web frontend:** Added Developer Mode links from reviewed Skill and
  Equipment variants to their exact source occurrences and Army-specific Unit profiles or
  loadouts. Excluded unreviewed variants and shared options without established assignments.

### Changed

- **Data processing + Web backend + Web frontend:** Improved Martial Arts, Booty and
  MetaChemistry charts by hiding inapplicable modifiers, separating Booty's TAG/other-Troop-Type
  results and MetaChemistry's compound outcomes, and linking related Weapons, Skills and
  Equipment without changing the source results.
- **Data processing + Web frontend:** Expanded Trooper, Unit Profile and Peripheral Glossary
  definitions to explain profile choices, Attributes, Orders, Attacks, Controller activation,
  Army List limits and Cost accounting. Clarified Deployable Equipment and Weapons, valid
  Targets and the distinction between Hostile and Neutral game elements.
- **Data processing + Web frontend:** Expanded Label and Trait definitions with deployment
  limits, attack/Hacking eligibility, close-combat modifiers, fixed results, Null States and
  Private Information conditions. Clarified Deployable targetability, spent Disposable uses,
  Unloaded, Non-Reloadable, Target (Attribute) and Silent's conditional stacking, while retaining
  Assignable's bilingual timing difference and the unresolved Silent/Immunity interaction.
- **Data processing + Web backend + Web frontend:** Expanded Peripheral, Doctor and Engineer
  guidance with treatment and recovery examples, and clarified Immunity with simultaneous
  State effects. Expanded explanations of Stealth, Controlled Jump/Speedball, Intuitive Attack,
  BS Weapon (WIP), Continuous Damage and Negative Feedback lifetimes. Kept ordinary rules,
  conditional exceptions and reviewed examples visibly distinct.
- **Data processing + Web frontend:** Clarified Fireteam formation and ongoing membership,
  Team Leader and shared actions, leaving/rejoining, TinBot sharing, Special Dice and Disposable
  spending. Explained the Level 3 Morat example without granting Level 4 bonuses. Added links
  between Fireteams and relevant State rules, including Suppressive Fire, Retreat!, Isolated
  and the Ancillary-specific Disconnected exception.
- **Data processing + Web frontend:** Added separate ECM: Guided and ECM: Hacker explanation
  cards with their attack scope and citations. Distinguished cited, reference-only Equipment
  combinations from options present in current Army data, without implying that a Unit has
  those combinations or that a family citation verifies every named variant.
- **Data processing + Web backend + Web frontend:** Made known source disagreements visible
  beside the affected rules and retained imported Army values. Explained disputes over
  Weapon profiles and Saving Rolls, Mine/Dazer and Armed Turret Silhouettes, Dodge (ARM+3),
  Fireteam dice/member-count examples and Doctor/Engineer target eligibility. Added contextual
  explanations for unresolved Army qualifiers, FAQ question scope and Engineer's bilingual
  contact wording.
- **Web frontend:** Made desktop navigation more compact and mobile menus scrollable on short
  screens. Moved keyboard focus to newly loaded content and announced navigation to assistive
  technologies while preserving scroll restoration. Made the accuracy/independence notice
  collapsible to an accessible icon for the current browsing session.
- **Web frontend:** Presented FAQ answers and deployed-object profiles in separate cards,
  improved Orders/AROs tables and section spacing, and removed repeated subtitles, date metadata
  and source captions while retaining linked citations. Moved exact source occurrences and
  technical Reinforcement relationships into Developer Mode and reduced repeated processing
  when loading Glossary definitions.

### Fixed

- **Data processing + Web backend + Web frontend:** Corrected reviewed Skill declaration
  categories and conditional ARO explanations. Identified Alert! as an automatic facing
  adjustment, clarified Climbing Plus/Super-Jump declarations, and corrected guidance for
  Guard/Aerial, Combat Instinct/Sixth Sense, Look Out!, Reload/Place Deployable, Discover and
  Hacking Area reaction windows. Distinguished additive Range/Cover/Skill MODs from the
  most-restrictive, non-stacking Visibility Zone MOD.
- **Data processing + Web backend + Web frontend:** Corrected Hackable profile help to
  identify default HI/REM/TAG/VH eligibility, the Hacker exception regardless of Troop Type
  and Program-specific allied/enemy targeting. Explained an unspecified Hacking Program Target
  dash without treating it as no valid target. Corrected Repeater and Supportware source links,
  added primary citations for Hacking Programs and clarified White Noise timing and Zero Pain's
  two-roll defense in either turn. Corrected Pheroware Tactics and PT: Endgame citations to the
  N5.3 Weapon Chart on page 182.
- **Data processing + Web backend + Web frontend:** Corrected Doctor (2W) to remove
  **up to two Wounds**. Clarified an Isolated Lieutenant's next-Active-Turn Loss of Lieutenant
  trigger and the difference between clearing Isolated before that turn and after the
  army-level situation has begun.
- **Data processing + Web frontend:** Clarified Ammunition, Critical and Immunity exceptions,
  including PARA with missing PH, Shock's VITA condition, T2's additional Critical roll and
  Stun/Guts. Separated Smoke/Eclipse opposition, Visor interactions, Dodge, template retention,
  scenery and Critical effects in compact help. Kept Combined Ammunition distinct from
  Combined Saving Rolls.
- **Data processing + Web frontend:** Clarified Mine Trigger Area measurement, Total Cover,
  concealed Markers, revealed objects and exceptional movement. Put Mine-specific profiles
  before shared rules and displayed Cybermine's absent Ammunition as "--". Distinguished
  Deactivator removal and persistent deployed-object effects from Boost contact attacks,
  Armed Turret reactions and allied Disco Ball activation.
- **Data processing + Web frontend:** Corrected Domination Console placement distances to
  use marker centers and table edges, and displayed physical Console/Supply Box diameters
  separately from scoring areas. Disclosed Domination's conflicting English 6 SWC and Spanish
  7 SWC values at 350 points. Corroborated Annihilation's corrected survival bands while
  retaining the four core scenarios' distinct scoring and ending conditions.
- **Web backend + Web frontend:** Respected chart exclusions for Fireteam Wildcards,
  including Invincible Army Forward Fireteams and Next Wave Team Achilles. Preserved original
  member annotations, flagged unverified Unit/FTO references and stopped treating every
  parenthesized term as a counts-as rule. Kept Reinforcement parent-Army limits separate from
  Section members and repaired links to the Fireteam quick reference.
- **Data processing + Web backend + Web frontend:** Put Equipment imported in Army's Skill
  category, Regular Training and loadout Attribute overrides in their proper Unit categories.
  Removed nonexistent Skill links created by source-only markers. Explained how dashed
  Attributes limit declarations and use, and retained SWC's support-weapon meaning.
- **Data processing + Web backend:** Restored fourteen source-scoped Restrictions in the
  shipped rules data and the Restrictions API without changing reviewed deployed-object
  profiles or existing relationships.
- **Web frontend:** Fixed narrow-screen clipping of dense Unit attributes, loadouts,
  composite-option names, Points/SWC, Order symbols and reference breadcrumbs. Kept Glossary
  headings below the navigation bar and prevented detached previews from reopening after
  navigation. Made official Wiki heading links available on all 33 canonical Trait pages.
- **Web backend + Web frontend:** Included nonempty upcoming-release notes on **What's changed**
  and omitted empty development sections. Added Orders and AROs to the home page reference links.
- **Deployment:** Fixed aggregate metrics-history collection for reviewed variant-use requests
  and Orders/AROs routes without retaining query values.

### Upgrade notes

- **Deployment:** This release requires the complete image with matched Army/rules databases,
  deployed-object, variant-usage and Weapon-profile publications, and graphical assets.
  Mixing artifacts from different releases or rebuilding source data on the production
  server remains unsupported.
- **Data processing:** Local installations maintaining generated data require the
  release's curated inputs and guarded v9 rules/publication workflow. Migration requires
  retaining original upstream snapshots and recovery copies.

## [0.10.1] - 2026-10-10

### Player summary

- Browse the four core scenarios: Annihilation, Domination, Supplies and Firefight,
  with game-size-specific setup, objectives, scoring and deployment maps. Maps follow
  your theme and distance preference.
- Ammunition pages now show compact mechanics and linked State effects. Weapon profiles link
  reviewed Ammunition components and separate Traits, Labels and States for easier lookup.
- Rules references explain more of the conditions and exceptions that matter during play,
  including Immunity, Dodge, Reset, State cancellation, Smoke/Eclipse and Critical Saving Rolls.
- Corrected explanations cover IMP-2 Discover modifiers, Stealth against Deployables,
  Deployable Cover, TinBot sharing and Fireteam formation requirements. Special Weapon
  references explain their distinct modes and keep unresolved source disagreements visible.
- Visibility Zones are easier to find through search, the Glossary and linked rules tooltips;
  longer rules cards use clearer sections and separate source notes.

### Added

- **Data processing + Web backend + Web frontend:** Add the four current core scenarios,
  with a default 300-point selection, point-dependent setup/scoring, linked scenario Rules
  and Skills, source notes and deployment maps generated from the maintained geometry.
  Scenario selection is shareable; maps support Light/Dark themes and inches/centimeters.
- **Data processing + Web backend + Web frontend:** Add compact, source-cited mechanics for
  all eleven base Ammunition references, including conditional State effects and Critical
  exceptions. Weapon profiles link base Ammunition and the reviewed AP+DA, AP+Exp,
  AP+Shock and AP+T2 components while retaining imported Saving Rolls.
- **Data processing + Web backend:** Add distinct rules references for Drop Bears,
  Flash Pulse, Kobra Pistol CC Mode, PARA Mine, Mines, Cybermine, Chest Mine, PT: Endgame,
  Sepsitor, Sepsitor Plus and WildParrot. Explain mode-specific behavior and preserve disagreements
  with Army or other cited sources without silently changing imported profiles.
- **Data processing + Web backend:** Identify Combined Saving Rolls on the six Plasma
  Hit/Blast profiles in the Weapon API, including the additional ARM Saving Roll for a
  Critical. Keep these distinct from Combined Ammunition and retain source profile values.
- **Web backend + Web frontend:** Make Visibility Zone and its Low, Poor, Zero and White
  Noise variants discoverable in search and the Glossary, with linked explanation tooltips
  in rules text.

### Changed

- **Data processing:** Reduce database rebuild time, especially on Windows, while preserving
  generated contents, validation and deterministic release artifacts.
- **Data processing + Web frontend:** Present long rules references in topic-based paragraphs
  with separate source notes. Immunity keeps Requirements, Effects and Restrictions in order,
  followed by clarifications, examples and reviewed interactions with conditional outcomes
  and evidence labels. Explain AP+DA protection, the Flash Pulse exception and
  the different AP-only, Shock-only and BTS Immunities against Silenced Pistol without implying
  that unreviewed combinations have been resolved. Critical-Immunity examples
  cover all five reviewed combined Ammunition forms, keeping their original
  effects and target conditions explicit. E/M-only protection against the
  E/M CC Weapon also distinguishes suppressed E/M effects from remaining Normal Wounds.
  Silent's unresolved Attribute-Immunity timing and English/Spanish wording
  difference are explained on its Trait page and linked from the relevant references.
- **Web backend + Web frontend:** Group Weapon properties under Traits, Labels or States,
  linking each to its owning reference. Use reviewed N5 names for legacy Army labels;
  original wording remains available in Developer Mode and unknown properties remain visible.

### Fixed

- **Data processing:** Correct IMP-2 Discover modifiers and Stealth's Deployable exception.
  Discover now explains its Range MODs and the retry limit after a failed attempt against an
  Impersonation Marker. Deployable Cover explains Vitroferro's pre-PS cap,
  eligibility and printed S3, Disposable (2), Indiscriminate and Perimeter properties.
  TinBot retains owner requirements, Fireteam sharing and non-stacking benefits.
  Kobra Pistol links the correct CC Attribute.
- **Data processing + Web frontend:** Identify Fireteam Type counts as formation requirements,
  distinguish ongoing integrity and type persistence, and preserve the existing count data.
- **Data processing:** Clarify Dodge and Reset roll/movement conditions, cumulative State
  penalties and cancellation exceptions; explain Smoke/Eclipse opposition and Visor limits,
  AP/E/M rounding, T2 Critical Wounds and Continuous Damage's extra-roll exception.
- **Data processing:** Correct Counterintelligence's Command Token effects, Protheion's
  Attribute penalty and post-death limits, Controlled Jump timing/cancellation and its Speedball
  exclusion. Clarify Doctor, Engineer, MediKit, GizmoKit, Intuitive Attack, Disposable,
  Double Shot, Non-Lethal and Boost exceptions, and BS Weapon (WIP)'s Skill restrictions.
- **Web frontend:** Display no Saving Rolls for Weapon profiles without a Saving Attribute.
- **Data processing + Web frontend:** Correct Annihilation's 350-point surviving-force scoring
  boundaries and Supplies' edge-to-edge Supply Box placement at every game size. Preserve
  Domination's printed 350-point 6 SWC and explain the unresolved source inconsistency.

### Upgrade notes

- **Deployment:** Deploy the release-matched application and both tracked runtime databases
  together. Older rules databases are incompatible with the new scenario references; local
  installations maintaining their own generated data must rebuild the rules database from
  this release's curated inputs. Tagged production deployment uses the bundled databases
  and must not rebuild them on the server.

## [0.10.0] - 2026-10-07

### Player summary

- You can now choose a Light or Dark theme, or let InfinityDB follow your device's settings.
- Silhouette diagrams in the Glossary and Unit previews show templates at the same scale,
  making their sizes easier to compare.
- The new **What's changed** page collects release notes in one place, and the privacy policy
  explains what InfinityDB stores.
- Rules descriptions and Unit help are clearer, artwork has been corrected, and Unit and Fireteam
  pages are easier to read on small screens.

### Added

- **Web frontend:** Add System, Light, and Dark theme selection in Settings. System follows the
  operating-system preference; explicit choices use existing Settings persistence and apply before
  first paint. Add a project favicon that stays legible in light and dark browser chrome.
- **Web frontend:** Add scale-preserving S1–S8 Silhouette diagrams to the Glossary and Unit
  statline previews. Other supported Silhouettes include a faded S2 reference at the same scale;
  S2 appears alone and the normal statline stays compact.
- **Web frontend + Project infrastructure:** Add a **What's changed** page with concise player
  summaries and expandable release details, plus a public privacy policy linked from cookie
  consent. Explain aggregate-only monitoring, session settings, opt-in preference cookies, and
  shareable URL state.
- **Data processing + Web frontend:** Add **FTO (Fireteam Option)** to the Glossary, explaining
  option-name identifiers and chart requirements for specific variants such as FTO-2.
- **Deployment:** Add bounded aggregate metrics history and operator reports by week, version,
  and snapshot. A separate private collector retains request/status/error summaries and latency
  estimates without visitor identities. Updates capture outgoing and incoming generations without
  blocking a healthy application; history survives restarts and rollback, and format upgrades are
  transactional with older collectors refusing newer stores.
- **Deployment:** Add privacy-preserving resource capture, sanitized warning/error diagnostics,
  and configurable operational alerts for CPU, memory, storage, errors, and health failures.
- **Deployment:** Add repeatable HTTP capacity testing and controlled worker/resource comparisons.
  The matched 2x4 versus 4x4 experiment establishes 4x4 as the first bounded scale step, with an
  explicit latency/error/resource trigger for review. Production continues to default to 2x4;
  measured results and comparison commands are retained in deployment guidance.
- **Deployment:** Add `infinity-db database-health` to validate Army databases and optionally
  verify their application/raw export pair, with revision, timing, and JSON output.
- **Acquisition:** Add English-only Human Sphere wiki research snapshots, including orphaned
  content pages, deterministic archive identities, and resumable downloads. Missing required pages
  block publication; unrelated Talk/service pages and stale discovered 404s remain diagnostics.

### Changed

- **Web frontend:** Use clearer game/reference language throughout navigation, page introductions,
  Unit notes, profile notation, rules help, and empty/error/loading states. Unresolved reference
  information appears as **Needs verification** with an **uncertain** marker and readable reasons.
- **Data processing:** Publish validated application/raw exports as one matching generation.
  Interrupted publication preserves the previous serving database, rejects mismatched raw-dependent
  audits, and recovers by rerunning the export.
- **Web backend + Web frontend:** Interpret Fireteam limit sentinels explicitly and include legacy
  Armies in global search, linking to their entries on the Armies overview.
- **Data processing + Web frontend:** Refresh processed faction, Order, Characteristic, Peripheral,
  and Unit artwork. Preserve distinct contextual variants, publish Peripheral-only artwork in its
  own namespace, and keep mixed-role artwork with its Unit identity.

### Fixed

- **Web frontend:** Give Unit Profile row headers maintained help and Glossary links, keep
  Fireteam columns and cm-mode statlines readable at narrow widths, and improve text, status,
  link, and focus contrast in both themes. Army links now scroll to and highlight the matching card.
- **Web backend + Web frontend:** Explain when optional-unit Settings hide all Unit profiles,
  remove redundant one-Unit Characteristics from filter choices, and match the combined
  Headquarters/Mechanized classification through either component filter.
- **Web backend:** Reject unknown or duplicate semantic parameters on Fireteam and Unit-detail
  APIs while preserving the Developer-mode cache-bust parameter.
- **Web frontend:** Display stationary MOV as an em dash rather than a negative distance, and
  keep cm/in conversion consistent across profiles, rules help, and Weapon ranges.
- **Data processing:** Update Armed Turret to current N5 v5.3 citations while preserving the
  documented conflict between sources for its deployable-profile Silhouette.
- **Acquisition:** Apply symbol overrides to all same-category upstream-identical artwork;
  conflicting overrides fail explicitly rather than producing ambiguous results.
- **Data processing + Web backend + Web frontend:** Correct Unit and General-profile symbol
  assignments, preserve genuine profile-specific artwork, and repair repeated upstream
  misassignments such as Crabbots on Cutters and Dragões while retaining source provenance.
- **Deployment:** Include published Peripheral artwork in installed packages and release images.

### Upgrade notes

- **Deployment:** Deploy the release-matched tracked Army database, rules database, and complete
  processed SVG publication together. Normal server upgrades consume these artifacts without
  rebuilding databases in production.
- **Deployment:** Preserve the metrics-history volume during updates and rollback. Older
  collectors refuse newer history formats; rollback must not downgrade or delete retained history.

## [0.9.1] - 2026-09-30

### Player summary

- Shared Unit Explorer links show when their optional-unit choices differ from your Settings,
  without changing your saved preferences.
- Order references are more complete, and Strategos and Multispectral Visor levels are easier
  to compare.
- Army symbols wrap more neatly when a Unit is available to many Armies.

### Changed

- **Web frontend:** Replace the Unit Explorer's duplicate optional-unit controls with a compact
  status showing whether the URL-owned view matches Settings and, when it does not, which optional
  unit categories differ. Clearing filters returns the view to the current Settings baseline, while
  shared views remain reproducible without overwriting the recipient's saved Settings.

### Fixed

- **Data processing + Web backend + Web frontend:** Publish Regular Order and Irregular Order as
  General Rules alongside Special Lieutenant Order and Tactical Order, so all four Order types
  cross-link through the `order-type` category. Impetuous remains a Skill and is surfaced as a
  related reference rather than being misclassified as an Order.
- **Data processing + Web frontend:** Publish the concrete Strategos L1/L2 effects from the core
  rules and surface gameplay-bearing source variants before collapsed Unit-usage sections while
  keeping identity-only variants out of the player-facing rule view.
- **Data processing + Web frontend:** Present level-based reference data such as Multispectral
  Visor in a compact level-effects table between the family rules and Unit-usage sections.
- **Web frontend:** Keep Army-availability symbols bounded and horizontally wrapping in both the
  Unit Explorer and reverse Unit-usage tables, preventing dense Army sets from clipping or
  collapsing into one-symbol-wide columns.

### Upgrade notes

- Deploy the release-matched tracked `data/generated/rules.db` shipped with 0.9.1; it contains the
  new Order references and reviewed Strategos/Multispectral Visor level content.
- No Army database rebuild is required solely for 0.9.1.

## [0.9.0] - 2026-09-29

### Player summary

- New **Ammunition**, **Labels**, and **General Rules** pages, a **Glossary**, and site-wide search
  make rules easier to find.
- Unit Explorer has more filters and an optional view of profile stats. The Armies page covers
  both current and legacy forces.
- Rules text links to related references, and shared links preserve search, filter, and Army
  selections. Pages are easier to use on small screens.

### Added

- **Data processing + Web backend + Web frontend:** Expand the rules/reference surface with
  first-class **Ammunition**, **Labels**, and **General Rules** catalogs. General Rules is the
  fallback home for reviewed concepts without a clearer domain owner, while Fireteam rules,
  profile help, Attributes, and scoped terminology stay with their more specific surfaces.
- **Data processing + Web backend + Web frontend:** Add canonical **Attributes** and scoped
  **Game terms** as embedded vocabularies plus a federated **Glossary** across the reference
  domains. Same-name concepts remain distinct by semantic kind, and browsable entries link back
  to their owning detail surfaces instead of creating duplicate catalogs.
- **Web backend + Web frontend:** Add global search across the player-facing reference, including
  Armies, Units, rules catalogs, Hacking Programs, and Fireteam charts, with results routed to the
  corresponding application surface.
- **Data processing + Web backend + Web frontend:** Add rules-backed **Profile notation** help to
  Unit details for Attributes, Orders, Troop Type, Classification, ISC, Hackable, Peripheral,
  Equipment/Weapon domains, and profile/loadout structure without making the profile tables denser.
- **Web backend + Web frontend:** Expand Unit Explorer with Troop Type, Classification,
  Characteristics, AVA, Points, and SWC filters plus an optional extended result mode showing
  profile statlines and Army-specific AVA. The complete filter and presentation state is shareable.
- **Data processing + Web backend + Web frontend:** Add an **Armies** overview for current and
  legacy forces with symbols, catalog status, gameplay-focused summaries, and direct Unit Explorer
  links. The page also explains the practical distinction between Generic Army Lists and
  Sectorials and identifies playable forces that are out of catalog.
- **Web backend + Web frontend:** Present source-specific Unit notes and composite Unit options with
  their applicable Army/source context, including costs, miniature count, Orders, and linked
  constituent loadouts where that structure is available.

### Changed

- **Data processing + Web backend + Web frontend:** Make maintained rules prose navigable through
  semantic references. Reviewed Skill, Equipment, Weapon, Trait, State, and Hacking Program links
  can preview definitions and open canonical detail pages, Label badges and Related rules links
  open their canonical references, and typed gameplay distances follow the user's cm/in preference.
  The maintained corpus is now fully reviewed with no unresolved semantic-link migration debt.
- **Web backend + Web frontend:** Make shared browser state compact and reproducible across Unit
  Explorer, Unit Army targeting, Fireteams, catalog search, global search, and Glossary search.
  Optional Unit availability is carried with shared Unit views without overwriting the recipient's
  saved Settings, Army-availability symbols open Units in the selected Army context, and existing
  explicit-parameter links remain compatible.
- **Web backend + Web frontend:** Normalize Fireteams around the shared landing/scoped interaction:
  the unscoped page shows the Army selector and general rules, while selecting an Army switches to
  the shareable Army chart. Wildcard handling and ordinary-player layouts stay compact while
  Developer mode retains the additional source detail.
- **Web frontend:** Standardize responsive behavior across Unit Explorer, catalogs, reference
  details, Hacking Programs, Weapons, Fireteams, navigation, and Settings. Army symbols/headings,
  rules-card badge ordering, narrow-screen tables, short-viewport sidebar spacing, and Advanced
  filter disclosure state now follow the shared presentation rules.

### Fixed

- **Web backend:** Keep compound Unit filters coherent when AVA, Points, or SWC is involved, so
  profile/loadout-sensitive criteria must be satisfied within one compatible context rather than
  assembled from unrelated options on the same Unit.
- **Data processing + Web backend + Web frontend:** Restore missing canonical rule links and labels,
  including Peripheral subtype links into General Rules and Supportware, No Roll, Comms Attack,
  and Negative Feedback (NFB) on Hacking Programs.
- **Web backend:** Merge Skill-detail variants whose distance extras differ only by source spelling,
  preventing duplicate converted values while preserving the original source forms.
- **Web frontend:** Correct narrow-screen and soft-navigation regressions affecting active
  navigation, Unit Explorer introductory wrapping, and Fireteam member tables.

### Upgrade notes

- Deploy the release-matched tracked `data/generated/infinity.db` and
  `data/generated/rules.db` shipped with 0.9.0. They include the additional Unit-option source
  data and reviewed rules/reference content required by the release.
- Normal server upgrades from 0.8.1 onward do **not** rebuild databases in production. Raw
  Army/wiki/PDF inputs remain development and release-preparation inputs only.

## [0.8.1] - 2026-09-27

### Player summary

- Hacking Programs use the same action labels and page layout as Skills.
- Fonts are more consistent across the site, and the sidebar shows when Army data last changed.

### Changed

- **Web backend + Web frontend:** Present Hacking Programs with the same declaration language and
  detail-card structure as Skills, including canonical **Long Skill** presentation for Army's
  legacy `entire order` source value.
- **Web frontend + Project infrastructure:** Adopt bundled redistributable browser fonts and a
  shared typography scale so headings, body text, compact tables, and diagnostic text remain
  consistent and responsive across the application.
- **Acquisition + Data processing + Web backend + Web frontend:** Distinguish when the contained
  Army data last changed from when a snapshot was downloaded. The player-facing sidebar now shows
  the Army-data change date while acquisition time remains Developer-mode provenance, and older
  snapshot manifests remain readable.
- **Deployment + Project infrastructure:** Make release tags self-contained for deployment by
  tracking the exact runtime Army/rules databases and the publication metadata that binds them to
  the processed symbol set. Production no longer needs raw source archives or symbol-build state.

### Upgrade notes

- No Army or rules database rebuild is required solely for 0.8.1; deploy the tracked runtime
  databases shipped with the release.
- The first upgrade from 0.8.0 must bootstrap the 0.8.1 installer as documented in
  `docs/deployment.md`. From 0.8.1 onward, updates hand off to the target release's installer before
  checkout-side effects occur.
- Snapshot manifest versions 1 and 2 remain supported, and production servers do not need the raw
  Army/wiki/PDF/source-symbol archives used during release preparation.

## [0.8.0] - 2026-09-26

### Player summary

- Hacking Programs have their own reference pages, and Fireteam charts can be browsed by Army,
  with rules, limits, Wildcards, and FTO options.
- Unit pages show linked profiles, Peripherals, Controllers, and selection requirements more
  clearly. Profile artwork and Fireteam layouts have also been improved.

### Added

- **Data processing + Web backend + Web frontend:** Promote Hacking Programs to a first-class
  reference surface with program statlines, targets, declaration types, effects, related rules,
  baseline Hacking Device associations, and reverse links from Hacking Devices.
- **Data processing + Web backend + Web frontend:** Add first-class Army-scoped Fireteam browsing
  with current chart limits, membership requirements, FTO-eligible loadouts, Wildcards,
  equivalence labels, notes, Unit links, and reviewed general Fireteam rules/Level bonuses.
- **Web backend + Web frontend:** Expand Unit details with Reinforcement relationships,
  source-declared faction membership, reviewed selection constraints, profile/loadout includes,
  same-Unit dependencies, and canonical Peripheral/Controller relationships while keeping
  source-oriented diagnostics in Developer mode where appropriate.
- **Deployment:** Add an optional trusted-LAN listener and workstation reporting path for the
  aggregate request metrics introduced in 0.7.2, without exposing the application's internal
  metrics endpoint publicly.

### Changed

- **Acquisition + Web backend + Web frontend:** Improve Unit artwork placement and profile-specific
  symbol resolution so General profiles show the correct Army/contextual artwork and the complete
  processed symbol publication is addressable by the browser.
- **Web backend + Web frontend:** Refine the shared shell, reference navigation, and Fireteam
  presentation, including compact ordinary-player cards, a Unit-Explorer-style Army hierarchy,
  clearer unlimited type allowances, and a persistent setting that folds a single Wildcard set
  into each ordinary Fireteam table.
- **Data processing + Web backend + Deployment:** Use one tracked symbol-publication contract for
  browser lookup, completeness validation, packaging, and deployment instead of separate generated
  lookup inventories.

### Upgrade notes

- Rebuild the generated Army database and `rules.db` before deploying 0.8.0 so the Fireteam and
  Hacking Program application/reference data is present.
- Deploy the application, rebuilt databases, and processed SVG publication from the same release
  revision.
- The trusted-LAN metrics listener is optional; configure its bind address only when remote
  workstation reporting is needed.

## [0.7.2] - 2026-09-26

### Player summary

- On first use, distances are shown in inches and all optional Unit types are included.
  Troop Type names are clearer, and profiles show **VITA** or **STR** as appropriate.
- Settings can be collapsed on desktop, and text and layouts are easier to read.

### Changed

- **Deployment + Web backend:** Replace routine per-request production access logging with bounded,
  privacy-preserving aggregate request metrics while retaining Gunicorn error logging for
  diagnostics.
- **Web backend + Web frontend:** Improve presentation defaults and readability: Settings can
  collapse in the desktop sidebar, first-use preferences use inches and include all optional Unit
  types, troop types use rules-facing names, Unit health shows `VITA` or `STR` from profile
  semantics, detail metadata is Developer-mode only, and catalog/rules layouts use a clearer
  shared type scale.
- **Web backend + Web frontend:** Apply an explicit same-origin Content Security Policy so browser
  scripts remain external modules without permitting inline executable code.

### Upgrade notes

- Redeploy the application image for 0.7.2 so the production web/metrics configuration moves as one
  release.
- No Army or rules database rebuild is required solely for 0.7.2; 0.7.1-compatible generated
  databases remain usable.

## [0.7.1] - 2026-09-25

### Player summary

- Equipment such as MediKit, GizmoKit, and Deactivator uses the same action presentation as Skills.
- Paramedic links correctly to MediKit, and reference pages refresh correctly after an app update.

### Changed

- Make generated archives, reports, symbol metadata, and SQLite databases reproducible at the byte
  level across supported operating systems.
- Present declaration-bearing Equipment such as MediKit, GizmoKit, and Deactivator with the same
  action-card and declaration-category language used for Skills.

### Fixed

- Model Paramedic as equipping its user with MediKit and keep MediKit/GizmoKit relationships routed
  to the Equipment reference.
- Prevent immutable frontend assets from remaining stale when browser resources are rebuilt under
  the same application version.
- Prevent platform line-ending conversion from invalidating checksum-bound symbol publication
  metadata.

### Upgrade notes

- Rebuild `rules.db` before deployment so the Paramedic → MediKit equipment relationship is
  available.
- No Army database rebuild is required solely for 0.7.1.

## [0.7.0] - 2026-09-25

### Player summary

- Skills, Equipment, Traits, and States have fuller rules explanations and more links to related
  rules, including a complete State reference.
- Skill pages include Hacking Program, Martial Arts, Booty, and MetaChemistry tables.
  Cube and Cube 2.0 pages list the Units that use them.
- Unit pages are easier to read on very small screens.

### Added

- Complete the rules-backed Skill, Equipment, Trait, and State reference for the 0.7 milestone,
  including reviewed N5.3 relationships for requirements, effects, restrictions, recovery,
  deployment, mobility, morale, combat, and Peripheral interactions.
- Add the complete current State reference, including distinct IMP-1 and IMP-2 concepts with
  reviewed entry, cancellation, recovery, restriction, modifier, and reverse relationships.
- Surface Army's structured Hacking Program, Martial Arts, Booty, and MetaChemistry data on Skill
  details, and make Cube/Cube 2.0 profile-symbol usage available through the canonical Equipment
  reference.

### Changed

- Make rules presentation come from the maintained application/rules data rather than parallel
  browser assumptions, with clearer Skill categories, Requirements/Effects/Restrictions, related
  rules, exact variants, and source/applicability context.
- Present Army weapon-profile `damage` as N5 Possibility of Survival (`PS`) while preserving the
  upstream field in stored data.
- Update the landing/About presentation for the rules-enriched scope, roadmap, open-source and
  non-commercial status, non-affiliation, and Corvus Belli graphical-asset permission.
- Track the validated processed Corvus Belli SVG publication as release content while keeping raw
  Army/wiki/PDF/source-symbol archives as local provenance inputs.

### Fixed

- Keep very narrow Unit details readable by allowing long titles to wrap and stacking General
  profile labels above their values instead of compressing the Attribute statline.

### Upgrade notes

- Rebuild the generated Army database before deploying 0.7.0 so the structured Hacking Program,
  Martial Arts, Booty, and MetaChemistry data is available.
- Rebuild `rules.db` so the complete 0.7 Skill, Equipment, Trait, State, and interaction reference
  is deployed.
- Deploy the tracked processed SVG publication with the matching release revision; raw source
  archives remain local build/provenance inputs.

## [0.6.3] - 2026-09-22

### Player summary

- Doctor, Engineer, Cyberplug, and Peripheral references explain which Controllers can use
  each type of Peripheral.
- Unit pages show which profiles and loadouts are linked and explain requirements that affect
  those choices.

### Added

- Add reviewed N5.3 Doctor, Engineer, Cyberplug, Peripheral, and Peripheral-type reference data,
  including Controller eligibility and Connected/Autonomous profile-mode semantics.
- Add canonical Peripheral attachments, Controller access pools, Unit/Profile/Loadout include
  relationships, reviewed Unit selection constraints, and same-Unit profile-group dependencies
  without guessing unresolved Army selector semantics.

### Changed

- Split generated Army storage into a self-contained runtime `infinity.db` and a separate
  `infinity.raw.db` containing the complete normalized source representation. The deployed
  application database becomes substantially smaller while source/audit detail remains available
  to development tooling.

### Upgrade notes

- Rebuild generated Army databases before deploying 0.6.3; there is no in-place migration from the
  earlier combined storage layout.

## [0.6.2] - 2026-09-21

### Player summary

- Browser links use readable names instead of numbers.
- Unit Explorer shows how many Units match your filters and breaks down their availability.
  Skill, Equipment, and Weapon filters also include related variants more consistently.

### Added

- Add deterministic readable public slugs for Armies, Units, Skills, Equipment, and Weapons while
  continuing to accept numeric identifiers for compatibility and provenance.

### Changed

- Use readable slugs throughout browser links, catalog/detail APIs, Unit Explorer filters, and
  canonical cross-domain references where a stable application identity exists.
- Show the Unit Explorer's visible unique-Unit count alongside the total available under the same
  filters, with an expandable availability breakdown.

### Fixed

- Resolve grouped Skill, Equipment, and Weapon filters across all source variants and canonicalize
  accepted legacy numeric references to readable slugs when available.
- Keep session-only Settings, Team Operations-only Skill usage, merged Skill identities, and
  reviewed catalog naming consistent across browser and API surfaces.

### Upgrade notes

- Rebuild generated Army databases before deploying 0.6.2; older generated `infinity.db` files are
  not compatible with this release.

## [0.6.1] - 2026-09-20

### Player summary

- Units, Skills, Equipment, and Weapons are shown consistently across Army views.
- Army totals count each Unit once, even when it appears in several related Army Lists.

### Changed

- Move Unit, Army, profile/loadout, Skill, Equipment, and Weapon browsing onto canonical
  application data while preserving source-specific context and improving Army-oriented query
  performance.
- Preserve richer source projections behind canonical identities so cross-Army relationships and
  profile metadata remain available without treating one Army view as the complete game model.

### Fixed

- Count Army totals by logical Units rather than duplicate source representations.
- Protect deployment artifacts from synthetic development/test data and reject deployments whose
  runtime database and processed graphical assets come from different Army snapshots.

### Upgrade notes

- Rebuild generated Army databases before deploying 0.6.1; there is no in-place migration from the
  previous application-data layout.

## [0.6.0] - 2026-09-19

### Player summary

- Unit availability, Army labels, symbols, and Weapon ranges are more accurate and consistent.

### Added

- Add a separately versioned rules database for cited N5 rules knowledge, including
  skill declaration categories, parameter semantics, trait summaries, and exceptional
  weapon profiles.
- Add reliable logical-unit identities and explicit availability for standard,
  mercenary, and reinforcement units.
- Add verifiable, reproducible source snapshots for Army, wiki, and symbol data.
- Add a resumable symbol build and publication workflow that produces complete local
  graphical assets with source provenance.
- Add a unified validation workflow for local development and CI, including data,
  code, package, deployment, and full-asset checks.
- Add deployment checks and tooling for safely publishing validated local graphical
  assets.

### Changed

- Use authoritative imported relationships and reviewed policy to determine army
  roles, faction presentation, unit identity, and optional-unit availability.
- Move maintained game knowledge into validated configuration and cited rules data,
  rather than duplicating it in application code.
- Treat third-party graphical symbols as locally generated deployment artifacts rather
  than source-distributed assets.
- Require production deployments to include validated Army and rules databases.
- Derive browser-facing faction, profile, army-role, and weapon-range information
  from backend data contracts.

### Upgrade notes

- Rebuild existing generated databases before deploying 0.6.0.

### Fixed

- Preserve distinct graphical-symbol variants and their provenance through publication,
  including explicitly unavailable upstream assets.
- Make symbol publication recoverable and reproducible after interrupted or failed
  builds.
- Keep installed-package validation and symbol processing reliable across the supported
  development workflow.

## [0.5.1a] - 2026-09-15

### Player summary

- No player-facing changes.

### Added

- Add the foundation for cited curated rules data and archived wiki sources.
- Clarify licensing boundaries for InfinityDB code, external game data, and graphical
  assets.

### Changed

- Stop distributing third-party graphical symbols in the source tree by default.
- Improve cross-platform handling of wiki-mirror paths and local asset URLs.

## [0.5.1] - 2026-09-14

### Player summary

- No player-facing changes.

### Fixed

- Mark the deployment, install/update, and application-image pruning scripts executable so the
  documented server maintenance commands work directly from a release checkout.

## [0.5.0] - 2026-09-14

### Player summary

- Unit lists can be filtered by Skills, Equipment, and Weapons.
- The new **Traits** pages explain their effects and link to the Weapons, Skills, and Equipment
  that use them.

### Added

- Add advanced unit-catalog filters for skills, equipment, and weapons.
- Add a Traits catalog and detail pages covering traits used by weapons, Skills, and Equipment,
  with concise summaries and usage grouped by catalog type.
- Add server deployment, install/update, and application-image pruning scripts with documented
  image-retention behavior.
- Add a Developer-mode control for bypassing cached API responses while reviewing a local
  deployment.

### Changed

- Document the release deployment workflow and refresh immutable static-asset URLs so linked
  browser modules load their matching release versions after deployment.

### Fixed

- Remove incompatible browser theme metadata from static pages.

## [0.4.2] - 2026-09-14

### Player summary

- Mercenary and Reinforcement results now follow your optional-unit settings without leaving
  outdated results on screen.

### Fixed

- Apply optional-unit settings consistently to unit availability, including
  mercenary and reinforcement armies, without stale browser results.

## [0.4.1] - 2026-09-13

### Player summary

- Support and feedback links now take you to the project's GitHub page.

### Changed

- Direct support questions, suggestions, and feedback to the project GitHub page.

## [0.4.0] - 2026-09-13

### Player summary

- Unit and reference pages respond faster, and it is clearer when a page is still loading.
- The browser refreshes automatically after an app update or a change to Army data.

### Added

- Add a raw database archive for development and data review alongside the lean
  deployed database.
- Add snapshot-aware API caching and automatic browser refresh when release or source
  data changes.
- Add a maintained backlog for future performance, pipeline, operational, and product
  work.

### Changed

- Improve responsiveness of high-volume unit and catalog queries.
- Improve browser navigation feedback while page data is loading.
- Clarify InfinityDB's data-driven reference scope and future direction.

## [0.3.3] - 2026-09-13

### Player summary

- Reference lists and detail pages no longer get stuck loading after an app update.

### Fixed

- Prevent cached browser modules from mixing releases and leaving catalog or detail
  pages in a loading state.

## [0.3.2] - 2026-09-13

### Player summary

- Settings let you include mercenaries, Spec-Ops, Team Operations, and Reinforcements,
  and remember your preferences on this device.
- The browser detects app updates more reliably, and optional-unit settings and wiki-link labels
  are consistent across pages.

### Added

- Add global controls for including mercenaries, Spec-Ops, Team Operations, and
  reinforcements across relevant unit lists.
- Add an opt-in cookie consent flow for saving display and browsing preferences on the
  current device.
- Add release-aware browser updates and clear startup guidance when a server port is
  already in use.

### Changed

- Improve responsiveness of the web reference and update project release metadata.

### Fixed

- Apply global optional-unit settings and external wiki-link labels consistently on
  catalog detail pages.

## [0.3.1] - 2026-09-13

### Player summary

- Settings adapt to different screen sizes, and Army colours make Unit and reference pages
  easier to scan.
- Movement values are displayed correctly, and mobile navigation works more reliably.

### Added

- Add a reusable responsive Settings menu.

### Changed

- Improve unit search and catalog presentation, including army-color accents.
- Make the browser footer accurately identify unreleased checkouts.
- Use the newest available local source archive for default builds and debugging.

### Fixed

- Correct movement-value presentation and mobile navigation behavior.

## [0.3.0] - 2026-09-12

### Player summary

- A new home page, simpler navigation, and division badges make the site easier to browse.
  Pages also adapt more consistently to smaller screens.

### Added

- Add an opt-in Developer mode for database IDs and data-review columns.
- Add a landing page, compact navigation, and division badges for applicable unit
  profiles.

### Changed

- Establish a consistent responsive visual system and shared page shell across browser
  routes.
- Require validated Army metadata when building a database.

### Upgrade notes

- Rebuild existing databases before deploying 0.3.0.

## [0.2.1] - 2026-09-12

### Player summary

- The About page explains what InfinityDB offers, where its data comes from, and that it's
  an independent community project.

### Changed

- Expand the About page with InfinityDB's purpose, local data flow, current reference
  features, future direction, and independent-project disclosures.

## [0.2.0] - 2026-09-11

### Player summary

- Skills, Equipment, and Weapons have searchable pages with links to the Units and loadouts
  that use them.
- Weapon profiles show Ammunition, Traits, ranges, icons, and special rules, and Unit pages show
  more complete profile and loadout details.
- AVA values display correctly, searches handle punctuation, and symbol display is more reliable.

### Added

- Add searchable Skills, Equipment, and Weapons catalogs with detail pages that link
  rule items to the unit profiles and loadouts that use them.
- Add weapon profiles, ammunition, traits, range modifiers, special-weapon details,
  and relevant order and characteristic icons to unit references.
- Add maintenance support for organizing Army symbol assets.

### Changed

- Improve unit-detail presentation of shared, army-specific, profile, and loadout
  information.
- Preserve catalog-item usage and associated details throughout database and browser
  views.
- Use stable static paths for graphical symbols.

### Upgrade notes

- Rebuild existing databases before deploying 0.2.0.

### Fixed

- Correct displayed AVA, literal punctuation searches, missing-asset responses, and
  packaged symbol availability.

## [0.1.2] - 2026-09-11

### Player summary

- Unit rows open their detail pages, and search ignores differences in case, accents, and
  punctuation. The browser also shows when Army data was downloaded.
- Reinforcements and related profiles are grouped more reliably when their names differ between
  Army Lists.

### Added

- Add an About page, snapshot download dates in the browser, and clickable unit
  catalog rows.

### Changed

- Make unit search insensitive to case, accents, and punctuation.
- Improve reinforcement matching and profile grouping despite source naming variants.

### Upgrade notes

- Rebuild existing databases before deploying 0.1.2.

## [0.1.1] - 2026-09-11

### Player summary

- You can switch between centimetres and inches, look up Skill Modifiers, and choose whether
  to include Reinforcements.
- General profiles show Troop Type and Classification. Equivalent Army Lists are grouped together
  in filters, and profile and loadout tables are easier to read on small screens.

### Added

- Add a persistent centimetre/inch preference, Skill Modifiers reference, and
  reinforcement filtering and availability in unit views.
- Add profile type and classification to general unit profiles.

### Changed

- Present equivalent army lists as one filterable army and improve profile and
  loadout grouping.

### Fixed

- Correct distance-modifier display and keep profile and loadout rows usable on
  narrow screens.

## [0.1.0] - 2026-09-10

### Player summary

- The first release lets you browse Units across Armies and look up their profiles, loadouts,
  Skills, Equipment, Weapons, and availability.
- Unit pages bring shared and Army-specific details together, with symbols and mercenary
  availability.

### Added

- Add a validated SQLite-backed Infinity data pipeline, command-line workflows, and
  local browser and JSON API.
- Add unit catalog and detail views for armies, profiles, loadouts, skills,
  equipment, weapons, AVA, and optional-unit availability.
- Add imported faction and catalog metadata, graphical symbols, source-acquisition
  tools, developer documentation, automated coverage, and repeatable Linux
  deployment.

### Changed

- Validate source reconstruction, normalized relationships, and database integrity
  before replacing an existing database.
- Improve army labels, faction grouping, mercenary availability, and presentation of
  shared and army-specific unit details.

### Fixed

- Correct mercenary main-army designations, source-symbol resolution, and profile and
  loadout rendering.
