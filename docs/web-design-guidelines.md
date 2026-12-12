# Web design guidelines

**Project domain:** Web frontend

This document defines InfinityDB's target browser design contract. It is intentionally aspirational: it describes what the interface should converge toward, not every detail of the current implementation.

The browser presentation layer should follow the same engineering philosophy as the rest of the project: define reusable structures, keep responsibilities explicit, simplify repeated behavior, and remove duplication rather than accumulating page-specific exceptions. When current UI behavior conflicts with this document, treat the mismatch as implementation debt to resolve deliberately rather than copying the inconsistency into new work.

`docs/architecture.md` remains authoritative for subsystem boundaries and frontend/backend
responsibility. This document owns the reusable visual, interaction, and player-facing language
vocabulary and the intended behavior of shared browser structures. The CSS source files described
under [Typography and tokens](#typography-and-tokens) implement the visual contract; the
presentation layer composes them at `/static/styles.css`. The checked-in `styles.css` only documents
that entry point and contains no component rules.

## Design principles

Unit-detail relationship rows must distinguish an **included Peripheral**
(source-backed attachment with one exact Include target), an **attached
Peripheral** whose target is not uniquely linkable, and an **eligible but
unselected Peripheral** in a Controller access pool. Do not show duplicate
Include/Peripheral rows for the same exact source target, or collapse an
included Peripheral's separate Trooper profile and loadouts.

### Prefer reusable structures over page-local styling

Recurring UI behavior should be represented by shared primitives with explicit semantics. A new page should normally compose existing structures before adding new ones. When two pages solve the same presentation problem differently, first determine whether the difference is meaningful; otherwise consolidate them.

Page-specific CSS and markup remain appropriate for genuinely unique content, but they should not redefine common concepts such as surfaces, table geometry, badges, headers, controls, spacing, responsive behavior, or developer-only presentation.

**Reference page layout:** Index and detail title blocks share the responsive
`--intro-copy-gap`. Use `intro--reference-detail` when the description is in
the following reference content stack instead of the title block. Use
`reference-detail-content` for the page-level section rhythm and
`reference-description` for the introductory prose group. Use
`reference-card` for the strong outline, shadow and titlebar geometry;
domain classes own only the differing card contents. Definition entries own
the same internal section rhythm when standalone or embedded. Page stacks own
the space between independent components, not their internal spacing. Do not
introduce a domain-specific title spacing or card shell when these shared
components express the same role.

### Component-first visual refinement

The consolidated CSS architecture is the baseline for ongoing visual
refinement, not an invitation to resume independent page styling. Treat a
reported page or screenshot as the discovery context, not automatically as
the scope of the solution.

- Identify the semantic role, existing component or token owner, and relevant
  consumers before editing. Adjust shared typography, spacing, padding,
  borders, controls and responsive behavior at that owner.
- Prefer composing existing components, modifiers and semantic tokens.
  Extend the shared vocabulary only for a meaningful reusable distinction;
  do not introduce selectors, inline styles or route-specific overrides merely
  to reproduce existing behavior on one page.
- Review the impact on other consumers. If the requested change would improve
  one layout but harm another, identify the conflict and resolve the shared
  design or discuss the necessary distinction before adding an exception.
  Genuine domain geometry and explicit compatibility requirements remain valid
  reasons for narrowly scoped differences.
- Use the Component gallery as a permanent visual reference. Update its
  examples when introducing or materially changing reusable variants, using
  the production components and renderers.
- Verify representative affected consumers, relevant mobile and desktop widths,
  and Light, Dark and Army palettes as appropriate. Scale verification to the
  actual impact; routine adjustments do not require a full browser matrix.

### Context-independent component appearance

Standard components must have identical intrinsic appearance wherever rendered
at the same theme, viewport and explicit variant. A parent may place, size or
arrange components, but must not silently change their margins, padding,
typography, colors or internal gaps. Use explicit same-element modifiers for
meaningful variants. Set component-specific custom property defaults on the
component itself, not only in `var()` fallbacks, so nested components cannot
accidentally inherit another instance's configuration. Theme tokens and
deliberate available-width constraints remain shared.

Shared text and list roles own their margin baseline. Do not rely on broad
descendant resets in reference wrappers or use specificity to cancel a page's
browser-default margins. Use explicit component classes on headings, cards and
lists; the containing layout owns external spacing. Tests should compare
computed styles of the same role across real routes and nested contexts, not
just verify that a CSS class exists.

### Standard components and Non-Standard extensions

Non-Standard elements must compose the relevant Standard classes and renderers
wherever a meaningful base exists. The base owns appearance and behavior;
the extension declares only the necessary differences. This is class composition
on the same element (or composition of shared child components), not duplication
of CSS declarations or reliance on CSS inheritance alone. Sharing theme tokens
without sharing component rules is insufficient.

For example, use `class="surface surface-body army-card"` when an Army card
needs the Standard surface and body, and let `.army-card` declare only its
distinct column geometry. Prefer existing component custom properties for
supported configuration. Do not copy base padding, borders, typography, focus
states or breakpoints into extensions. Where a property is intentionally
overridden, document the reason and preserve all other base behavior.

Independent styles are justified only for genuinely distinct visual or
interaction geometry without a meaningful base, such as SVG battlefield markings
or graph connectors. Even there, compose Standard containers, headings, controls
and notes around the specialized content. Promote recurring deviations into
Standard modifiers when they represent a coherent reusable role.

Apply this direction incrementally to existing families during consolidation.
Do not declare an existing exception compliant merely because it has been
classified or because it uses shared tokens. Verify actual consumer markup and
CSS declarations when migrating a family, and check that changes to the base
continue to propagate to non-overridden properties.

### Component gallery and CSS consolidation

Use the developer-mode **Component gallery** (`/component-gallery`) as the
visual inventory of the application. Separate **Standard** reusable elements
and supported variants from **Non-Standard** domain-specific elements and
remaining presentation exceptions. Standard is the default for new work;
Non-Standard is not an approval to retain an avoidable exception.

Each family must explain its purpose and primary use, and describe its visual
variants. Non-Standard families must also identify the consuming pages and
source modules, identify the Standard bases (with concrete class names and
gallery links), and describe the intended override properties separately from
the reason for the exception. These are the target composition contract, not
proof that every existing declaration already conforms. If no meaningful base
exists for a specialized part, state that explicitly. Review
exceptions for consolidation when the same result can be achieved by a shared
component. Keep illustrative samples on production CSS and reuse production
renderers where practical. Link to the actual pages for complete data-dependent
compositions and interactive states.

The gallery indexes selectors from the served stylesheets, including responsive
and state selectors. A selector is not necessarily a separate visual element:
related styles are grouped into families. Unclassified style names are shown
explicitly and must be assigned a family and reviewed for sample coverage.
The selector disclosures identify names without matching example markup as a
review aid. Conditional states, utilities and full-page compositions may
legitimately have no standalone sample; missing visual variants must not be
silently treated as covered. Update the visual examples, purpose and usage
documentation alongside CSS changes; selector classification alone does not
establish complete visual coverage.
Developer mode is a presentation preference, not authentication; examples must
contain no private information.

Shared reading widths and detail-stack spacing are defined by
`--reference-reading-width`, `--detail-section-gap` and `--detail-end-space`.
Avoid redefining these per route. Shared components also own responsive profile
rows, configuration panels, native disclosures, fact lists, divided collections,
section stacks and inset reference panels. Keep component breakpoints alongside
their component rules. Preserve distinct geometry only when the information
requires it, for example native wide statistics tables and maps. Use the
Non-Standard gallery entries and their live reference links to review these
exceptions against the shared components.

### Global search suggestions

The navigation search offers a bounded list of live suggestions from the same
ranked cross-domain search used by the full results page. Typing does not change
page or history state. Show names and domain labels, preserve the full search
action, and support pointer, touch, arrow keys, Enter and Escape. Keep keyboard
focus in the search field during suggestion selection; close the panel when
leaving search or navigating. Debounce requests and ignore superseded responses.
Use theme tokens and keep the panel within narrow viewports.

Page-local search inputs also update live where the existing results can be
filtered or fetched efficiently. Reuse loaded Glossary and catalog data;
debounce API-backed full search and Unit comparison lookups. Keep explicit
submit actions available, preserve keyboard focus and shareable filter state,
and cancel obsolete work on input changes or navigation. Searching for a Unit
to compare must not silently change an existing selection.

### Card spacing

**Give every content card an explicit inset.** The `.surface` class supplies
the border and background. A titlebar pads only its own content. For a card
with a full-width titlebar, put the body, citations, and loading or error
messages in a padded `.surface-body` or use an existing component that
provides equivalent insets. For a card with an inset heading, use a shared
padded card component so the heading and body align. Keep padding for
grouped policies and other repeated content consistent within the same card.

For new or changed cards, check the rendered layout at desktop and narrow
mobile widths. Verify a visible inset on both sides and below the last
content line, alignment between heading and body text, and a clear gap
between adjacent cards. Include any alternate state that changes the markup
inside the card.

### Curated rules text hierarchy

**Author for scanning, not for source-file density.** Separate setup, triggers,
resolution, restrictions, exceptions, and distinct modes into meaningful paragraphs
using blank lines in the curated `summary`. A long summary should not be one unbroken
block: review summaries over roughly 350 source characters and keep individual
paragraphs reasonably short. Shorter summaries may remain single paragraphs. Use
inline **bold emphasis** for useful mode/topic labels, preserving typed semantic
links and literal source notation such as `[**]` (not Markdown emphasis).

For structured reference cards, preserve **Requirements → Effects → Restrictions**
in that order. Scenario Specialist Troops cards place **Qualifying Skills** before
Restrictions. Put explanatory examples and clarifying interpretations in a separate
**Clarifications and examples** section after Restrictions, not in Effects.
When reviewed, condition-scoped interaction cases are available, display
**Reviewed interactions** after those clarifications, retaining their evidence
labels. Do not infer new interactions from presentation markup. Use the shared
rule renderers rather than duplicating content. In a reference card, omit
a summary that only repeats its title as `Rules for Title` (with optional
final period). Preserve the maintained source value, meaningful summaries,
linked summary text, facts, source notes, applicability and citations.
Apply this in the shared renderer, not by deleting source data.

**Skill definition cards:** On Skill detail pages, render the description above
a distinct Skill card without a redundant Rules reference heading. The card
contains only the name, declaration types, Labels, Requirements, Effects and
Restrictions. The three fact headings use semantic amber, green and red
accents mixed with the active theme's surface colors; retain text labels
and readable contrast. Clarifications, reviewed interactions, Related rules,
source notes, citations and additional contextual material remain outside the
card and retain their semantic markup and fragment navigation. On Skill detail
pages, place one Sources section last, after Unit usage, grouping evidence by
exact definition and context where necessary. Omit empty
groups. Use a stronger two-pixel outline and the shared theme-aware reference
card shadow to distinguish the definition from surrounding reference material.
Use the same renderer for embedded Skill definitions on Scenario and other
reference pages, and Equipment definitions with an explicit Skill type. Place
an existing Skill details link in a compact, right-aligned card footer. Keep
supplemental material outside the card, and label embedded source sections
with the owning definition's name (Sources — Name). Do not infer a Skill type from
prose or apply the Skill card to passive Equipment or other rule kinds.

**Related rules:** Render relationship groups with the same shared section
heading, group headings and compact lists on standalone and embedded references.
The component owns its list and heading margins; surrounding page wrappers do
not determine its internal spacing. Weapon profile references use the same list
presentation, retaining their exact profile ownership without invented
relationship labels.

**Equipment definition cards:** Active and passive Equipment compose the same
Standard rule-definition renderer as Skills, using Requirements, Effects and
Restrictions where those maintained clauses exist. Summary-only variants show
their authored prose inside the card without inventing sections. Level tables,
Weapon Chart profiles, Hacking Programs and usage remain separate shared
components. Standalone definitions place Sources last; distinct family and
variant definitions retain their individually attributable sources.

**State definition cards:** Compose the same Standard rule-definition card and
reference stack as Skills. The shared titlebar and fact-list styles own their
spacing independently of the surrounding page or reference wrapper. Use
Activation, Effects, optional Restrictions and
Cancellation, in that order; omit empty sections. Activation uses the Requirements
accent and Cancellation uses a distinct blue accent. Keep remaining reviewed
clarifications, related rules and restrictions-chart context outside the card;
place Sources last. Explicit State section assignments reference original
maintained fact fields and indexes so citations, inline links and source-note
targets remain stable. Do not infer cancellation from keyword matches.

**Weapon family cards:** Keep all chart modes visible within one distinct card
with the Skill card's theme-aware outline and shadow. Render separate mode blocks,
with aligned statistics and range bands alongside one another when space allows
and stacked otherwise. Preserve native table semantics and narrow-width readability.
Keep Weapon Properties and Traits in a shared outlined badge row in the family
header for a single profile, or the corresponding mode header for multiple
profiles. Keep Labels, States, unresolved Army properties and object statistics
in the exact mode body. Preserve semantic reference links and previews, wrap
badges on narrow screens, and do not duplicate them in the body. Use the same
detail-page section spacing as Skill pages. Show shared Ammunition summaries
as typed previews on the statline links rather than duplicate supplementary
sections. Group mode rules and footnotes outside the card under explicit owning
profile names where needed. Consolidate identical Weapon Chart citations into
one Sources entry; omit mode names when the citation covers every profile,
and identify the exact owning profiles when only a subset shares a source.
Keep mode-specific footnotes separate.
Do not repeat the card title as a mode heading for an identically named single
profile, or repeat the page title in its supplementary rule or source headings.
Use the heading Uses for a sole identically named Unit usage variant. With
multiple usage variants, use a Uses section and label the identically named
variant Base variant; retain distinct variant labels.
Retain accessible profile identity and distinguish genuinely different modes
and definitions. Place the exact family rule's first summary paragraph before
the Weapon card; provide a factual profile-derived introduction if none exists.
Place remaining rule text and facts under Additional rules, rule relations beside
Compare, and citations and source context after Uses. Keep shared family,
mode and variant rule anchors and source ownership intact. Special profiles
and passive Equipment remain follow-up work.

**Compare and Related rules:** Keep mechanical relationships distinct from
editorial comparisons. On single-definition Skill pages, place both sections
in a responsive grid, using two equal columns when each has at least 320px
and stacking them otherwise. Compare comes first, to the left on wide screens
and above Related rules on narrow screens. Multi-definition pages retain
individual rule contexts and a single catalog-level Compare section. For
consolidated Scenario/ITS Skills, show the family overview as text, not a
partial Skill card. Provide a rule-context selector with exact definition
cards and an All definitions option; place Compare after the definitions,
applicable contexts after Compare and Sources last. Do not duplicate the
synthetic overview's citations when all exact contextual citations cover them
and the overview has no source notes. Omit empty sections;
show the exact reviewed endpoint name and scope where it differs from the
catalog family. Do not copy comparison prose into frontend code.

**Show every source-declared Skill Label.** Standard Skill and Scenario Skill
cards use the same badge row for declaration types and applicable Labels.
Preserve source order; link Labels with canonical N5 definitions and display
source-only qualifiers (such as ITS **Scenario**) as plain badges rather than
inventing a Label route. Do not infer Labels from a Skill category or hide
them because a Scenario action already has a Short Skill badge. Labels,
Weapon Traits, Weapon Properties, Army availability classifications and profile
divisions use the same outlined tag geometry, with distinct theme-aware border
colors. Availability and division variants retain their semantic color roles
and use typed Availability or Division previews. Preserve the filled colors
for individual declaration types. Every rules tag has a hover, keyboard focus
and touch preview beginning with a bold kind label (Skill type, Label, Trait or
Weapon Property), followed by its existing canonical description where available.
Unlinked source-only qualifiers retain their identity and provide contextual
help without inventing a rules definition. Preserve existing reference routes.

**Separate gameplay rules from editorial provenance.** Keep rules players act on
at normal body size. Source-history, Army/PDF mismatches, and legacy terminology
belong in `facts.sourceNotes`; retain their
citations and maintained-text references. Do not use a final summary paragraph as
an implicit source note. Important unresolved *gameplay* ambiguities remain visible
in normal mode with an intelligible explanation; developer mode is not a way to
hide conflicting rules.

**Accepted design direction (not yet implemented):** Distinguish official rules
and statistics, recent official changes, examples, explanations, corrections,
interpretations and source inconsistencies using shared semantic presentation.
Official change notices must use reviewed change history; editorial corrections
and interpretations must not appear to be official rulings. Meaning must remain
clear independently of color. The final typography and visual treatments are
subject to the representative-content comparison tracked in [TODO](TODO.md).

**Prefer canonical player labels.** Present reviewed N5 Trait names and preserve
source labels in the API. Pure spelling, abbreviation, and duplicate Army labels
(`Zone of Control` versus `Zone of Control (ZoC)`) are developer-only annotations
in weapon profiles, not extra text on the player-facing link. A substantial
rules difference should instead have a separate readable source note in the rules
card. Developer Mode exposes the original Army label beside its canonical name.

**Link what the source actually names.** Army's weapon `properties` contain
N5 Traits, Labels, signed modifiers, and State names; they are not all Traits.
Resolve each through its canonical domain (`/traits`, `/labels`, `/states`),
without inventing a Trait route for a Label. A property naming multiple States
should link each resolved State individually. Preserve source spelling in the
API and, when it differs from canonical wording, in Developer Mode. Unknown
references must remain unlinked rather than opening an unrelated rule. For
Weapon profiles, show resolved Traits in the exact profile's card header and
group the other resolved properties under their actual rules-domain headings
(**Labels** and **States**) rather than presenting every Army property as a Trait. Keep unknown properties
visible under **Properties** without assigning an unverified domain. Preserve
source order within each heading and avoid duplicating a `State:` prefix under a
States heading.

Army's N5.3 Weapon Chart markers `[*]`, `[**]` and `[***]` denote
Weaponry, Ammunition, and Skills/Equipment rule sections, respectively.
Display markers separately from Traits. **A unique related rule is not
proof of the footnote's destination.** Link only when a pinned, reviewed
publication/row/mode identifies the exact rule and that target is routable
from the published API; otherwise show the legend category and leave the
exact target unverified.

The N5.3 chart (pp. 176–188) has 46 marked profile rows. The complete
Army metadata inventory reviewed on 2026-11-27 has 45 marked profiles;
no marked Army identity is absent from the chart. The mapping in
`src/infinity_db/web/static/weapon-footnotes.js` resolves 42 chart rows
in the Weapon and Equipment catalogs using the legend and contextual
rules, including both modes of Mixed Weapons, Drop Bears and D-Charges,
Perimeter Weapons, and ammunition-specific profiles. The three
Skill-only chart entries (Discover, Forward Observer and Suppressive
Fire Mode Weapon) are represented by their canonical Skill rules,
not separate published Weapons. Chest Mine BS Mode has matching Army
and PDF notation but remains unlinked; its CC Mode alone links to the
reviewed Chest Mine rule. The combined E/M CC marker links to E/M
Ammunition, not an invented combined-Ammunition rule. Equipment markers
link to their exact Equipment rules, never inferred Weapons.

Show Army and PDF markers separately on disagreement (SRC-013/014).
Split combined labels such as `NON-LETHAL [**]` for display, retaining
the raw source in the API and Developer Mode. Never infer missing
gameplay Traits or agreement between publications.

**Glossary term previews.** Where curated rules prose names a reviewed Visibility Zone
variant, use a typed `term:` link to its Game term definition. The shared inline
reference preview provides the explanation on hover, keyboard focus, or touch,
with navigation to the Glossary on activation. Do not match and link arbitrary
common nouns automatically; the full Game-term vocabulary needs separate review.

**Unspecified Hacking Program targets.** On Program profiles, retain the
source `Targets` dash when the Army chart supplies no Troop Type, but explain
that the player must consult the Program rules for eligibility and effect
scope. Do not convert a missing source category to `No valid targets`, infer
`Any Trooper` for every Program, or add a target identity not present in Army.
The explanatory note is conditional; explicit source Troop Types need no
fallback. The shared rules card remains the authority for requirements and
effects (English N5.3 pp. 57–61).

### Distinguish rules provenance without implying new authority

**Source identity is not publication recency.** Use the available cited
publication, source revision, dated FAQ applicability and explicit discrepancy
metadata. Never infer an official erratum or a "recently updated" status from
a modified local record, an Army snapshot date, a missing citation or the
viewer's clock. A dated update label requires a verified upstream change,
the source/version and its effective date.

Use the following text-first visual vocabulary across player-facing
references, with theme tokens and a second cue beyond color:

- **Official/source-native data:** retain source values in ordinary statlines
  and source citations. Do not recolor an Army profile into "updated rules"
  merely because its values differ from a maintained summary. Display a
  specific authoritative revision/change only when a verified publication
  record identifies it.
- **InfinityDB-maintained reference:** shared Rule cards present curated
  summaries, requirements and effects alongside a concise **Sources** line.
  The project-wide accuracy/independence notice explains editorial ownership;
  do not repeat a maintenance disclaimer on every card or suggest that its
  gameplay meaning differs from cited official rules.
- **Explanations, examples and reviewed interpretations:** keep gameplay
  requirements/effects in upright primary body text. Use an inset explanation
  with a solid leading edge and an italic InfinityDB-reviewed caption for mixed
  **Clarifications and examples**. Use a dashed edge for explicitly identified
  source examples and a double edge for reviewed interpretations, accompanied
  by a compact semibold evidence label before the explanation. Do not classify
  unstructured prose by keyword. A curation review date alone is not an
  official rules effective date.
- **Skill source notes:** use the Standard source-note card, including for
  embedded and contextual Skills. Put gameplay in Requirements, Effects or
  Restrictions; place the explanation of any uncertainty in **Source notes**.
  Link the exact affected clause with its status tag (Uncertain, Reviewed or
  Context). Use a titlebar tag for a note about the entire Skill rather than
  attributing it to an unrelated fact. Unannotated context is neutral, not
  automatically uncertain. A mission issue already owning the same explanation
  remains canonical and is linked rather than repeated. Other source history
  retains its secondary **Source context** presentation. Cite sources separately
  without conflating Wiki evidence, PDFs and official Army data.
- **Dated FAQ/errata:** render an actual source-reviewed FAQ in its own
  **FAQ clarifications** section with selected version and linked citation.
  Show a publication date only when independently established. The current FAQ
  v0.1 date is an announcement-era source anchor, not an independently verified
  PDF publication date (see [FAQ source scope](data-model-rules.md#dated-faqerrata-layer-published-reviewed-subset)).
  Do not present that anchor as a publication date or use an automatically
  assigned "new" or "changed" badge. Future official
  errata must have equally explicit publication evidence before adopting
  a distinct revision status.
- **Unresolved conflict:** when structured competing citations exist, show
  **Source discrepancy — cited publications differ** in the ordinary
  interface even while explanatory detail remains collapsible. The warning
  uses readable text, a leading border and accessible warning theme colors.
  Unresolved scenario source uncertainty uses the same warning treatment;
  reviewed scenario interpretations use the interpretation treatment.
  Inline `[[review-needed:source-conflict]]` markers retain their own
  visible uncertainty labels. Do not silently select a winner or hide
  material gameplay ambiguity in Developer Mode.

The shared Rule renderer owns curated explanations, source context and rule
citations; the FAQ renderer owns source-dated rulings and conflict warnings.
This **provenance presentation contract** does not authorize invented source
classifications or complete an audit of every Army statline, scenario
discrepancy, or possible historical update. Maintain the source-model
boundaries in [data-model.md](data-model.md) and test both light/dark,
desktop/mobile layouts and non-color text cues. Use the shared provenance
styles across all palettes; distinguish categories without changing body
font family or relying on color alone.

### Unit history presentation

Put a collapsed
**History** disclosure immediately beneath the current content of each
General profile and within each applicable Army profile card. History
belongs to the particular profile or Army context it describes; do not
repeat a shared General-profile event in every Army card. For Units with
multiple General profiles (including distinct forms and Peripherals), keep
their histories separate. An Army history stays within its parent card
and remains independently collapsed by default. Retain readable historical
contexts without a corresponding current card in a separate collapsed
historical section rather than inventing a current profile or Army.

Within each disclosure, group changes by encoded Army revision date (newest
first), then by meaningful profile/loadout scope and change category:
characteristics, Skills, Equipment, Weapons, costs, availability and
lifecycle/relationships as applicable. Classification changes must be
distinguished from gains, losses and changed values. Use concise
before/after rows, explicit action labels, and clear spacing between
scopes and categories; color is supplementary. Consolidate identical
effects only where the underlying history model supports the scope.
Keep normal-mode text readable on narrow screens and technical evidence
available separately. An empty General-profile history must explicitly identify
the shared General-profile scope and direct readers to the Army histories for
individual changes. An empty or incomplete history is not evidence that a
profile has never changed. Direct-owner capability scope excludes attached
entities; explain that distinction without repeating it in loadout headings
or splitting otherwise identical display scopes. Show the number of dated
update posts and displayed change rows in each collapsed heading, counting
each revision date once per context. Aggregate the displayed posts and rows
across Other historical contexts. Keep empty disclosures muted but readable
and expandable, with an explicit "No confirmed updates" label. Identify
incomplete history and the revision-date convention in every disclosure. The
[historical data contract](data-model-history.md#private-army-history-research-database)
owns attribution, observation windows and unresolved evidence.
Use the shared Skill distance and MOV formatters for historical typed values,
honoring the cm/in preference without converting unrelated numbers. Keep open
disclosures open when that preference changes. Construct history bodies on first
expansion, retaining headings and counts immediately; browser Find cannot match
unopened history bodies until they have been rendered.

### Official Army links

Place **Open in Infinity Army** at the top of the relevant expanded Army
profile card, outside its disclosure summary. Open the external destination
in a separate tab and label distinct parent Army or source Unit destinations
when necessary. Omit the link row for unsupported targets and never attach a
current destination to a former historical context. Use the
[data-model contract](data-model-army.md#official-army-unit-destinations) rather
than deriving external paths from display names.

### Explain rules interactions, not just outcomes

**Target design direction:** When showing a reviewed interaction, give the
player the result first, then the shortest useful chain of reasoning: ordinary
rule, applicable modifier, explicit exception, and resulting roll/State/Wound
condition. Link each rule at its point of relevance and keep its source
traceable. A compact answer should make it possible to explain the result to
an opponent without reading implementation metadata; deeper citations and
source discrepancies can remain in the normal rules card's existing detail
and source-note areas. Do not imply the app simulates combat or resolves
unreviewed cases.

When a conflict affects the outcome, explain the uncertainty visibly rather
than presenting a confident result with a hidden caveat. Editorial source
history belongs in secondary notes, but a material gameplay ambiguity must
remain readable in normal mode. This is a presentation target, **not** a claim
that every current page already provides a structured interaction explanation.
The curation review standard and Flash Pulse example live in
[the curated-data contract](../data/curated/README.md#explaining-rules-interactions).

### Ammunition reference navigation

Weapon statline Ammunition may be a single base type, a source-defined combined
form, or an unresolved alternative. Display the imported source name and link only
individual component spans that the backend identifies from reviewed source
metadata; keep operators such as `+` as literal text. Do not split names in
JavaScript, treat a `/` as a generic composition operator, or infer Ammunition
components from Saving Roll notation such as `ARM/2 × 2`. If the server has no
reviewed component reference, leave the source name readable without fabricating
a destination. Each linked component previews its canonical name and summary
under a bold Ammunition prefix, using the existing hover, focus and touch
contract. The Ammunition detail page remains the canonical semantic owner,
including its complete rules and citations. Do not duplicate these descriptions
as shared-effects sections on Weapon pages.

### Weapon Properties and their rules origins

On reviewed Weapon profiles, show linked **Weapon Properties** separately from
the source-provided Traits, Labels and States. Use the same inline rule-preview
interaction (including touch) as other canonical references. Curated rules prose
may use explicit `[[weapon-property:slug]]` links, resolved to the same
Glossary entry and summary preview without creating separate rules ownership.
Link to the embedded Glossary
entry rather than duplicating a new rules detail page. Each Property entry
must expose the actual rules-domain and source-section origins, with links
to canonical rules wherever available; role labels distinguish baselines,
conditional effects and combinations. Do not derive membership by parsing
weapon names, Ammunition punctuation, or Saving Roll notation. Keep source
profile statistics, modes and existing Ammunition explanations authoritative.

### Present reviewed Ammunition mechanics without calculating outcomes

The eleven canonical Ammunition reference cards show the existing source-cited
`ammunitionResolution` or `visibilityZone` facts as compact, labeled mechanics
below the prose. Display roll counts, applicable Attributes, failed-roll State
conditions, Critical exceptions, and Smoke/Eclipse visibility separately; link
States through the existing curated relationships. Do not turn these facts into
a combat calculator or infer component-level Immunity, combined Saving Roll
results, or exceptions that are not in the data. Keep the source-cited summary
and relation links visible: the compact facts are not a substitute for full rules.

### Give visual rules semantic meaning

Style according to what an element is and what role it serves, not merely where it happens to appear. Prefer concepts such as primary column, metric column, technical metadata, surface header, and status badge over positional rules such as first child, third column, or last row.

A semantic role should behave consistently when surrounding content changes. Adding, hiding, or reordering unrelated elements should not accidentally change its visual treatment.

### Simplify before adding exceptions

When a layout problem appears, first look for unnecessary width, spacing, wrappers, overrides, or duplicated rules. Prefer removing conflicting behavior or strengthening a shared primitive over adding another narrowly targeted selector.

An exception should exist because the information has different requirements, not because the current cascade makes the common structure inconvenient to reuse.

### Readable reference loading failures

For Skill, Equipment, Hacking Program, General Rule and Unit detail pages,
distinguish a missing reference (HTTP 404) from a temporary loading failure.
Catalogs, Army overview, Unit Explorer, Fireteams, search, skill modifiers,
Orders/AROs and scenarios use shared collection-loading feedback. Neither
route may display raw server errors, schema diagnostics or storage messages;
log technical details to the developer console instead.

Preserve specific player decisions separately: unsupported Army or scenario
selection, unavailable publication/revision, and unsupported Army Points
are not interchangeable with a network failure. Do not claim a game size is
unsupported solely because an API request returned HTTP 400. Use the actual
selected scenario's supported values when validating sizes. Error panels use
an accessible alert role; existing detail/Orders status regions retain their
polite status role. Do not hide material source disagreements under generic
load-failure copy.

### Standalone source charts and contextual links

Full source tables, such as the N5.3 Restrictions chart, belong on their
own navigable reference page (`/rules/restrictions`), linked from the
relevant catalog. Do not append a full chart below an unrelated listing.
On Skill, Equipment and State details, retain the contextual,
source-scoped condition links in **Developer Mode only**; important
qualifiers (such as upward-only Jump or Lieutenant selection rather than
Skill use) still lead to exact rows on the public standalone page.
Exact reviewed source occurrences on Skill/Equipment detail pages are
also Developer Mode only; ordinary rules, variants and their citations
stay visible. The chart is
a finite source reference, not a general action-legality evaluator.

### Spec-Ops source choices and technical identity

The Unit detail page lists source-defined Spec-Ops/TEAM-OPS and SpecBall
choices without implying that an option has already been selected or is
legal for every Army List. The chart's player label is its source name.
Show raw source Unit IDs and Army source-version diagnostics in Developer
Mode only, retaining them in the API. Keep source chart entries,
compound choices, Skill links, and literal `q` source notation visible:
`q` must not be rewritten as an unverified stat modifier or final value.
Keep a clear warning that the chart is a choice inventory, not a
configured Army List.

### Specialist Troops filtering is contextual

The Unit Explorer exposes an optional Specialist Troops selector with
**Standard set** (InfinityDB's reviewed reference) as its only current
non-empty choice. Reviewed Domination, Supplies, and Firefight currently
return the same candidate Unit set, so duplicate options are omitted.
A focused test guards this equivalence; if scenarios diverge, show each
functionally distinct choice. Existing scenario-specific API queries remain
supported, and equivalent older Unit Explorer links display Standard set.

Filtering shows Units with at least one qualifying Skill occurrence across
source profiles, loadouts or Unit options. This does not certify each
profile or Army context; actual status depends on scenario rules and the
chosen profile. Chain of Command (Non Specialist) does not qualify through
that Skill, while other qualifying Skills remain valid. Link to the reviewed
General Rule rather than embedding a separate Skill list in UI code.

### Unit Explorer categorical filter controls

Provide the six categorical filters as consistent searchable multi-select
disclosures with independent, always-operable AND/OR/NOT toggles, clear selected
chips and accessible **prospective matching-Unit** counts. Each toggle displays
its current operator and cycles AND → OR → NOT → AND; fresh views default to AND.
A separate global scope
selector offers **Same profile** (fresh default), **Same loadout** and
**Anywhere in Unit** in narrow-to-broad order. Explain that Included models
can contribute only through source-backed links, that profile alternatives
are not necessarily active together, and that matching is reference discovery,
not a list-building or active-game-state legality claim. Historical shared
links without a scope show a labelled legacy compatibility setting until
changed. Switching scope updates the result and all count labels in one
request and persists through sharing, navigation and Back/Forward.
The [data model](data-model-army.md#context-coherent-filtering) owns the query
and share-state contract.

An individual Clear button resets both its selections and option search.
Hide choices with no Settings-adjusted, scope-aware baseline presence;
visually de-emphasize currently zero-prospective-match choices without
disabling them. A selected option's count always equals the current total.
Reserve a scrollbar
gutter for count labels, and retain the last displayed numbers while the
next request loads instead of flashing placeholders. Keep option labels,
counts, search, keyboard focus and chips usable at narrow widths.

### Optimize for lookup, comparison, and scanning

InfinityDB is a dense reference application. The interface should make names, values, relationships, and differences easy to scan without feeling cramped. Decorative complexity must not compete with data hierarchy.

Use whitespace to separate meaningful groups, not to distribute empty space evenly. Dense information may be compact, but compactness must not force premature wrapping, unstable columns, or ambiguous grouping.

Reviewed collections of independent objects (such as Deployed objects)
should use separate, padded peer cards rather than nesting all entries in
one large surface. Preserve stable anchors and source-linked detail disclosures.
Reference matrices such as Orders & AROs should fill their available reading
column rather than shrink to the width of a short category name.

A cited rules card should not repeat the publication/version and game
scope as a separate applicability line immediately before `Sources:`.
Keep the scope line for uncited cards where it adds necessary context.
Dated FAQ cards should have one compact `Sources:` citation row, using the
same link and version/page formatting as normal rules cards. Do not print a
second, repeated publication/date line above the group. Keep archival source
dates and first-publication attribution in the maintained data, and preserve
an explicit expandable discrepancy note when cited sources materially differ.
Maintain separation between detail/usage panels and following FAQ cards.
Use a single background for the question and answer, with a small inset from
an otherwise unpadded containing surface. Keep discrepancy callouts distinct.

### Preserve predictable geometry

Equivalent structures should occupy equivalent visual roles across pages. Normal interaction such as enabling developer mode, changing filters, expanding optional information, or moving between similar catalog pages should not cause unrelated columns or controls to jump unpredictably when that can be avoided.

Stable geometry is especially important for side-by-side comparison and repeated navigation through catalogs.

Scenario-map measurement guides should show **only non-obvious placement or
region dimensions**. Omit rulers from table edges to objects at the exact
table center; for fully mirrored object placements or identical opposite
zone extents, show one representative measurement instead of both. Preserve
rulers that explain off-center positions, distances between objects,
quarter-circle radii and relevant Deployment/Exclusion Zone sizes. The
physical geometry remains source-backed and unchanged when presentation
rulers are removed. Check label clearance in both inches and centimeters.
For central square Objective Rooms with four source-defined Wide Gates,
show one opening at the midpoint of each wall, label the openings and
place the room-width measurement below the room. Do not label an
illustrative gate gap as a physical width unless a source supplies it.

### Use progressive disclosure for secondary information

Player-facing information should dominate the normal view. Provenance, internal identifiers, source diagnostics, and developer metadata should remain available without distorting the ordinary layout.

Developer mode should add technical depth rather than redefine the primary presentation.
On Unit detail pages, source-defined **Reinforcement relationships** and
technical Army/faction membership diagnostics belong in Developer Mode;
normal profile availability and ordinary Army/Unit navigation remain public.
On the Army overview, distinguish default, Reinforcements, out-of-catalog and
legacy cards through theme-aware shading alongside readable role/status labels;
do not repeat the reinforcement relationship lines there. Matched configuration
summaries are independent disclosures within navigable Unit Explorer rows:
highlight the summary on hover/focus and use a normal cursor on its expanded content.

The accuracy and independence notice is a **floating, viewport-bottom
section** in the shared page shell, rather than an ordinary footer row.
It starts **expanded** unless a manual dismissal is still active, reiterating InfinityDB's
non-commercial, non-affiliated status and potential inaccuracies, and links to
the existing About/attribution page. Native `details`/`summary` permits
keyboard/touch collapse to a **44px icon-only control** that remains reachable
at the bottom corner. The open panel is viewport-bounded, adapts to narrow
widths, and leaves scroll clearance at the end of the document. A collapse
choice persists for two hours from manual collapse in browser-local storage,
including soft navigation, reload and new tabs/windows in the same browser profile.
It returns to expanded at expiry without renewing the dismissal on navigation.
Manual reopening cancels the dismissal. It is not a cookie, permanent dismissal,
or consent control. Without storage, the native disclosure still works in the current page.
Keep visible focus and accessible expanded/collapsed state, avoid obscuring
mobile navigation or other fixed controls. Both the ordinary footer and the
expanded notice offer the same error-reporting dialog with an optional page
context preview, no personal/contact fields and explicit submission. Preserve
native modal keyboard/focus behavior and communicate submission success or
failure without navigating away. Dedicated assistive-technology testing
remains part of final accessibility acceptance.

### Write player-facing copy for players

Normal browser surfaces should describe Infinity concepts, player choices, and visible outcomes
rather than InfinityDB's implementation. A player should not need to understand the data pipeline,
persistence model, source-processing vocabulary, or maintainer workflow to understand a page,
control, status message, or empty state.

Prefer game/reference language and direct user outcomes. Avoid implementation-facing terms such
as `database`, `snapshot`, `domain`, `canonical`, `normalized`, `source-native`, `provenance`, or
`application database` in ordinary player copy when a clearer player-facing description exists.
These terms remain appropriate in Developer mode, operator/deployment surfaces, privacy/security
explanations where precision matters, and documentation aimed at maintainers. This rule does not
replace legitimate Infinity terminology: game concepts such as AVA, SWC, Sectorial, Fireteam,
Reinforcements, Common Skill, and similar terms should remain precise when they are the concepts
being presented. Do not perform mechanical terminology replacement without considering context.

Data-review and maintainer-diagnostic surfaces may remain directly addressable when useful for
development, but they must not be presented as normal player features or linked from ordinary
player navigation unless the information itself has a genuine player use. Route availability is
not a security boundary; sensitive information must still be protected independently.

When source uncertainty or incomplete review affects rules meaning, keep that uncertainty
visible, but describe the uncertainty rather than the maintainer workflow. For example, prefer
language such as **Needs verification** or **Uncertain** over copy such as **Manual review needed**.
Do not hide ambiguity merely to make the interface sound simpler.

Apply the same rule to titles, introductions, breadcrumbs, control labels, helper text, badges,
empty/error/loading states, and release summaries. Copy should explain what the player can find,
compare, or do before explaining how InfinityDB stores or derives it.

### Make responsiveness a content-priority decision

Responsive design is not simply shrinking desktop geometry. At narrower widths, preserve the most important information and relationships first, then deliberately choose whether secondary content should wrap, scroll, collapse, or transform.

The shared sidebar should keep every navigation destination directly discoverable on
desktop without excessive viewport-scaled gaps. Use compact but readable link
rows and retain visible focus, current-page identity and scroll-to-focus
behavior. The existing compact navigation and Settings popovers retain the
same links and controls below the sidebar breakpoint; bound their height to
the viewport and allow their contents to scroll rather than letting the last
options become inaccessible on short touch screens. Do not hide desktop
navigation destinations in new disclosures simply to reduce empty space.

Breakpoints should correspond to layout failure or content need rather than arbitrary device categories.

On narrow layouts and devices with a coarse pointer, text-entry inputs,
selects and textareas must use at least 16 CSS pixels for text, respecting
larger user font preferences and excluding switches and sliders,
to reduce unintended mobile focus zoom. WebKit on iOS is the observed case;
[Gecko](https://bugzilla.mozilla.org/show_bug.cgi?id=1738696) and
[Blink](https://chromium.googlesource.com/chromium/src/+/372f342fd9876263d0e04d5376a4b0c578e579f5/third_party/blink/renderer/core/exported/web_view_impl.cc)
also implement conditional focus zoom. The 16px floor is not a universal
guarantee against their different heuristics. Preserve native user-controlled viewport zoom.

### Treat accessibility as part of the component contract

Reusable structures must remain usable with keyboard navigation, visible focus, screen readers, user font scaling, reduced motion where relevant, and non-color-only meaning. A component is not complete if its intended interaction depends on a mouse, a specific viewport width, or a specific color perception.

When soft navigation replaces the route's `<main>`, move focus to the new main landmark without changing the restored scroll position, update the browser title, and announce the new page through a persistent polite status region. The first full-page load uses the browser's native focus and announcement behavior. The floating accuracy notice retains native `details`/`summary` semantics, including an accessible name while icon-only and its expanded/collapsed state; do not turn the notice into an interrupting alert.

Fragment-only navigation, including Back/Forward within the same path and query,
keeps the current main landmark. Preserve native fragment history and the page's
hash-target focus behavior without starting another soft-navigation lifecycle.

### Keep browser-chrome branding self-contained

The project favicon is a small-size derivative of the InfinityDB logo rather than a second brand
design. It uses a self-contained high-contrast surface so it remains recognizable in light and
dark browser chrome without depending on page-theme CSS. Keep the SVG as the scalable primary
icon with `sizes="any"`, provide a small raster fallback for older browser favicon handling, and
derive the Apple touch icon from the same simplified mark rather than introducing alternate
branding.

### Keep theme and layout concerns separate

Themes define semantic color and appearance roles. Layout primitives define structure, spacing, sizing, and interaction behavior. Components should consume both without baking a particular theme into geometry or duplicating layout for individual theme variants.

Theme identity and theme mode are independent preferences. InfinityDB remains
the default palette; eleven optional faction palettes are ordered by numerical
Army ID. Auto, Light and Dark apply to every palette. Semantic game colors
remain independent of the selected palette, and the same contrast contract
applies to every combination.

Faction themes are authored interpretations, not official paint recipes.
Use Army colors, the published faction SVG emblems under `static/armies/`,
and miniature paint schemes as inspiration. Corvus Belli's
[painting article](https://infinityuniverse.com/en/news/alternative-color-scheme-for-infinity-troops)
describes the studio blue, yellow/orange, green, earth, red and cool-gray schemes.
The [official Infinity paint sets](https://thearmypainter.com/pages/infinity),
developed with Corvus Belli, provide additional faction-specific color families.
The [Beyond Operation Sandtrap](https://store.corvusbelli.com/en/infinity/wargame/miniatures/beyond-operation-sandtrap)
miniatures illustrate the contrast between PanOceania's blue armor and JSA's
cool neutral armor and red accents. The
[Combined Army paint set](https://thearmypainter.com/products/private-label-corvus-belli-combined-army-paint-set-wp8104p)
uses corrupted reds and neutral mechanical greys, supporting restrained plum tones.

Give each palette distinguishable chrome, page surfaces and action accents.
Use dark navy, steel blue and cyan (PanOceania), golden yellow and ochre
(Yu Jing), military olive (Ariadna), sand and olive (Haqqislam), red and near-black charcoal
(Nomads), desaturated grey-plum (Combined Army), cool lavender (ALEPH),
amber and graphite (Tohaa), jade (Non-Aligned Armies), navy and gold (O-12),
and muted teal-grey with crimson (JSA). The editable appearance seeds are in
`static/themes/light.css` and are shared by both modes. Keep default InfinityDB
and established Army identity colors unchanged.

### Maintain measurable contrast and non-color meaning

Follow [WCAG 2.2](https://www.w3.org/TR/WCAG22/) success criteria 1.4.1, 1.4.3
and 1.4.11. As a design principle, distinguish neutral/base, primary,
secondary and accent families, as in the
[US Web Design System](https://designsystem.digital.gov/design-tokens/color/theme-tokens/).
Reserve strong chroma for smaller accents and use restrained large surfaces.
Check actual adjacent foreground/background pairs, including interactive
states; do not infer accessibility from the seed colors alone.

Normal and compact text roles must maintain at least 4.5:1 contrast against the surfaces they own in every shipped theme. Meaningful focus indicators and other graphical cues that communicate state or structure must maintain at least 3:1 against the adjacent audited surface. Disabled controls and purely decorative separators are not treated as normal readable content.

Status, range, rules-category, and similar semantic colors must retain readable text or another explicit label/value so meaning never depends on hue alone. Faction colors are supplementary identity accents: Unit/Army names and symbols remain the identity source, so faction gradients may stay visually subtle instead of being forced into text-contrast roles. The executable palette audit lives in `tests/test_theme_contrast.py`; new theme tokens that carry readable or state-bearing content should be added to that contract.

## Design vocabulary

Use these terms when discussing, documenting, or implementing the browser UI.

### Page and surface vocabulary

- **Page shell** — the persistent shared navigation, header, footer, and page frame surrounding route-specific content.
- **Main content** — the route-specific content area inside the page shell.
- **Surface** — a visually grouped container for related content. A card is a kind of surface, but `surface` is the general design term. A surface owns visual containment, not page width or overflow policy.
- **Content frame** — a layout role for a bounded or intrinsic block of structured content. It may be combined with a surface, but owns geometry only: it does not draw the box or clip descendants.
- **Clipped surface** — an explicit surface variant used when edge-to-edge child backgrounds must stay inside the surface boundary. Clipping is opt-in and must not substitute for a table viewport or responsive overflow policy.
- **Section heading** — the heading row that introduces a major page section or catalog region. It may carry a compact index/count beside the heading, but it is not owned by a nested record surface.
- **Surface titlebar** — the heading area owned by a surface. Record-wide classification, actions, and compact metadata may live here when they describe the whole surface rather than one row.
- **Detail heading** — a heading inside the detail flow that introduces a subsection or group without creating a new surface titlebar.
- **Detail group** — a reusable grouping of related fields or subsections within a detail page.
- **Catalog surface** — the complete reusable structure for browsing one catalog: title/context, controls or filters, result state, and catalog table/list.
- **Control bar** — a grouped row or responsive cluster of filters, search, sorting, display options, or actions associated with a surface.
- **Settings group** — a labeled collection of related persistent/session preferences.
- **Setting row** — one preference row pairing its label/context with the control that changes it.
- **Switch** — the shared binary-control primitive used when a setting represents an immediate on/off choice. Visual size variants are acceptable only when the interaction context genuinely differs.
- **Badge** — a compact labeled semantic value, category, state, or role. A badge is treated as one visual token and should not break internally.
- **Metadata** — secondary descriptive information that supports the main content without becoming its primary identity.
- **Technical metadata** — internal identifiers, diagnostics, provenance, or implementation-facing information intended primarily for developer mode.

### Table vocabulary

- **Table viewport** — the container immediately around a table. It owns clipping or horizontal scrolling behavior.
- **Table** — the semantic tabular structure itself.
- **Table header / header row** — the table's heading region.
- **Column header** — one heading cell describing a column.
- **Data row** — a normal record or value row.
- **Group row** — a row that labels or separates a group of following rows rather than representing a normal record.
- **Primary column** — the identifying column for the row, such as Unit, Skill, Equipment, Weapon, State, or Hacking Program name.
- **Descriptor column** — textual or tokenized metadata that classifies or describes the primary record, such as Skill Type.
- **Metric column** — short values intended for quick comparison, such as Uses, AVA, Points, MOD, Burst, or similar concise values.
- **Technical column** — developer-facing identifiers or diagnostics.
- **Core columns** — the columns that define the normal player-facing table.
- **Developer columns** — technical columns shown only in developer mode.
- **Compact table** — a table using reduced visual density. Compactness is a spacing/type treatment, not a column-width policy.
- **Intrinsic table** — a table whose useful width is primarily determined by its content and does not expand merely to fill its container.
- **Full-width table** — a table intentionally designed to occupy the available surface width.
- **Scrollable table** — a table that preserves useful column geometry and delegates insufficient horizontal space to its table viewport.
- **Responsive/stacked table** — a table with an intentionally designed narrow-screen representation that changes its visual structure while preserving the underlying information hierarchy.

## Reusable structure rules

### Shared primitives own recurring behavior

When a behavior appears on multiple pages, prefer one shared primitive or modifier over multiple page selectors. Shared structures should own their normal spacing, typography, alignment, responsive behavior, focus treatment, and common states.

Modifiers should express meaningful variants such as compact density, highlighted surface, or technical metadata. Avoid modifiers whose only purpose is to patch one page's incidental geometry.

### Composition should remain shallow and understandable

Prefer composing a small number of explicit primitives over deep layers of wrappers and overrides. A maintainer should be able to identify which structure owns a visual rule without reconstructing a long selector chain.

The cascade should reinforce the component model rather than act as a hidden dependency graph.

### Page-specific rules should be narrow

A page-specific rule should normally describe content unique to that page. It should not redefine the baseline behavior of common surfaces, tables, controls, badges, or detail groups.

If several page-specific rules converge on the same behavior, replace them with a shared abstraction.

## Surface and information hierarchy

Surfaces should group information that belongs together and establish a clear reading order. Nesting is acceptable when it communicates real hierarchy, but repeated borders, backgrounds, or padding should not create unnecessary visual boxes.

Visual containment and layout geometry must remain separate responsibilities. A surface decides how a grouped region is drawn; a content frame or owning page/component decides whether that region is intrinsic, bounded, full-width, or otherwise constrained. Neither role should silently own unrelated overflow behavior. When visual edge containment genuinely requires clipping, use an explicit clipped-surface variant; data overflow still belongs to the structure that owns the data, such as a table viewport.

Section headings, surface titlebars, and detail headings have distinct ownership. A section heading introduces the surrounding page region; a surface titlebar belongs to one contained record/card; a detail heading introduces a subsection within the detail flow. Do not create page-specific heading classes merely because the same role appears in a different domain.

Surface titlebars should contain information that applies to the whole surface. For example, a record-wide type/classification belongs naturally with the record title when it does not vary by row. Row-specific values belong in the table or detail structure that owns those rows.

Surface headings use the display font (Oxanium) at the base body-size tier
(`--font-size-base`). The font family and weight provide visual hierarchy without
requiring a larger heading. A heading must not appear smaller than the content
it introduces; do not reduce it to metadata size to fit a layout. Prefer wrapping
and shared responsive geometry.

Scenario objective cards reserve the upper-right titlebar position for the total
`x OP max` tag. Every award starts with bold `x OP` followed by an em dash,
including a single fixed-value award. Each card shows its own scoring timing tag
(immediate, end of round or end of game) in the body, even when all adjacent cards
share the timing. A per-round cap is a separate body tag when applicable. Use the
shared tag geometry and distinct, theme-aware timing colors; never promote timing
to a shared paragraph outside the cards.

Equivalent catalog/detail pages should place equivalent concepts consistently. A user moving from Skills to Hacking Programs or Equipment should not have to relearn where identity, classification, related rules, usage, or technical metadata appear unless the data genuinely differs.

Use `reading-width` on readable detail sections and bounded prose, independently
of surface styling. Use `detail-group` and the shared `--detail-group-gap` for
subsection flow, and `detail-fact-heading--section` for a fact heading that
introduces a peer reference section rather than a fact inside a definition.
`referenceComparisonGroup()` composes Compare before Related rules, only using a
two-column grid when both exist and space allows. `reference-source-group` owns
the spacing of grouped evidence. Use `unitUsageDisclosure()` for lazy catalog
usage sections; it owns the shared title, typed variant label, count and table.

Use `catalog-width` for the shared wider catalog region, `card-grid` for peer
cards that wrap according to available width, and `catalog-card` with
`catalog-card-description` and `catalog-card-actions` for entries whose actions
align at the bottom. Set `--card-grid-min-width` and `--card-grid-gap` when
the content requires wider cards or a different gap. Use `catalog-list-body`
for responsive catalog insets. Use `divided-list` and `divided-list-item`
for border-separated reference records; `divided-list--tiles` allows compact
search results to wrap into columns. Reuse `surface-titlebar--baseline` for
record headings with adjacent metadata; the header wraps on narrow screens.
Plain inputs use standard insets; only inputs in `search-input` reserve
leading icon space. A lone field fills the mobile filter region.
Use `filters--stacked` for multiple full-width mobile controls and
`section-heading--stacked` where a long heading and count need separate rows.
Use `paired-grid` for equal-width comparison regions that stack at 760px,
`field` for both explicit and wrapping labels, and `field-action-row` for a
field and its adjacent action. These patterns should not require page-specific
control colors or geometry. `catalog-groups` and `catalog-group` own grouped
catalog rhythm; `catalog-list-intro` aligns introductory content to the list.
Use `configuration-panel` with a `configuration-copy` and a shared `field`
for described selections that stack at 760px. Use `configuration-panel--inline`
for a persistent selection alongside a section heading without a surrounding
card or repeated introduction. Scenario detail flow uses the shared
`reference-detail-content` section spacing. Keep the game-size selector above
the setup results during loading and group physical marker requirements with
forces and table facts, leaving map-specific notes with the battlefield. Keep setup maps, objective
card grids and local profiles with decision graphs at catalog width; use reading
width for ordinary mission prose, end conditions, season rules and citations.
Present scoring with shared `reference-card` headers and compact surface bodies.
Display identical scoring timing once per objective grid; retain separate timing
for mixed grids. A single exclusive award equal to its total cap can show its
score once in the header, except for recurring round scoring. Keep cumulative,
tiered and per-round scoring limits explicit. Place end conditions after
objectives or victory conditions, before the mission rule definitions. Separate Scenario rules from Scenario Skills. Use
shared prose headings for general mission rules and definition cards for typed
catalog items. In prose, omit the Effects heading when neither Requirements nor
Restrictions needs a separate gameplay fact heading; keep the effects themselves
and preserve the full heading structure in definition cards. Reference the
standard Specialist Troops set by link alone, adding a bold contextual
restriction label and text only when applicable. Full qualifying Skills, common
restrictions and citations belong on the General Rule page. Non-standard
qualifier sets retain their complete definition. Embedded mission Skill cards link to their
detail pages instead of repeating citations; preserve material source notes.
Keep inherited Season Rules collapsed by default. Within that disclosure,
render general rules as prose and typed definitions using their existing cards;
keep official tournament rules and each optional Extra independently collapsed.
Group contextual policies and their source evidence with the corresponding
play context instead of repeating the context in a second set of panels.
Preserve exact publication-specific definitions, local rule anchors and lazy
policy loading; expanding reference material does not opt a player into it.
Use the shared Compare section after mission rules and FAQ, before sources
and provenance. Omit empty comparisons and qualify each linked Scenario name
with its publication and revision. Never treat editorial comparisons as
mechanical rule relations.
Retain the distinct battlefield and decision graph
geometry. Use `section-stack` for
a shrinkable single-column layout of peer panels, with a default detail
section gap or a locally scoped `--section-stack-gap`. Use
`surface-titlebar--stacked` where a panel heading and adjacent metadata
should stack at 600px. Fireteam cards retain their intentionally bounded
reading widths and specialized table column proportions.

Use `fact-list` and `fact-row` for semantic definition lists of label/value
facts, with `fact-list--technical` for monospaced values,
`fact-list--compact` for short fixed-size metrics and
`fact-list--statistics` for a wrapping grid of centered attributes.
Use `surface-body--compact` for tight supplementary content panels,
`surface-body--ruled` for a leading divider, and `surface-title` for a
heading inside a surface. `disclosure-toggle--panel` supplies shared panel
insets; `disclosure-toggle--ruled` adds an open-state divider. Use
`surface-body--flow` for direct content without default paragraph margins,
and `surface-body--inset` for a padded standalone reference surface. Override
`--surface-body-gap`, `--surface-body-padding` or
`--disclosure-panel-inset` locally when content requires distinct geometry.
Source discrepancies retain provenance colors when using shared disclosures.

Use `disclosure-toggle` on native summary elements for shared open/closed
indicators and focus treatment, with `disclosure-title` and `disclosure-hint`
for structured labels. Use `surface-note` and its before/after modifiers for
supplementary text separated from the primary surface contents; use
`metadata-line` for secondary record context. Single-field filter bars use
`filters filters--single` with a bounded `field`.

Unit profile cards retain distinct faction emphasis and cost/attribute geometry.
Use `unit-army-profile` for actual Army profile disclosures (not reverse Unit
usage) and `data-table--profile-detail` for General, Army profile and loadout
tables that stack detail label/value rows at 400px. The profile component owns
its styling independently of the containing Unit route; preserve the loadout
cost summary grid and General profile insets.

## Table design contract

Tables are a primary interaction surface in InfinityDB. Their behavior must be intentional and stable rather than an emergent result of browser auto-layout plus unrelated CSS overrides.

### Every table has an explicit width policy

Each table family should deliberately choose one of these behaviors:

- **Intrinsic** when the useful content is narrow and expanding it would create empty space.
- **Full-width/bounded** when distributing content across the available surface improves scanning or comparison.
- **Scrollable** when meaningful column widths should be preserved beyond the available viewport.
- **Responsive/stacked** only when a deliberately designed alternate representation is clearer than horizontal scrolling.

`width: 100%` should not be an accidental default for every table, and a table should not become wide merely because its parent surface is wide.

### Column behavior is semantic, not positional

Column sizing, wrapping, alignment, and visibility should follow column roles. Do not depend on `first-child`, `last-child`, or fragile `nth-child()` rules when the intended behavior means primary, metric, descriptor, or technical column.

Adding a developer column, optional column, or future field should not silently change how the existing semantic columns are styled.

### The primary column gets first claim on useful space

The primary column carries row identity and should remain easy to scan. It should receive flexible horizontal space before short supporting columns do.

Names should normally stay on one line when the viewport has enough room. They may wrap at ordinary word boundaries when space genuinely runs out, but should not be forced into early line breaks while neighbouring short columns retain large amounts of unused whitespace.

Avoid arbitrarily low global maximum widths for primary/title columns. If a table family needs a bound, define it from that family's actual comparison/readability requirements rather than inheriting an unrelated limit.

### Short columns stay short

Metrics, IDs, short flags, and similarly concise fields should size near their useful content. They should not receive large percentages of table width merely to fill the row.

Metric and identifier values normally use `nowrap`. Numeric comparison columns should use consistent alignment and tabular numerals where appropriate.

### Descriptor columns have an explicit wrapping policy

Descriptor text may wrap when it contains natural prose or several independent tokens. Individual badges/tokens should not break internally. When a descriptor represents a record-wide classification rather than row-specific data, prefer moving it to the surface header/titlebar instead of reserving a sparse table column.

Collections of compact symbols or badges are not ordinary content-sized descriptors. When a column presents a potentially large availability or membership set, give that collection a reusable bounded column role with enough horizontal space to wrap into rows; do not let intrinsic sizing collapse it to one token per line. Equivalent collections should use the same geometry everywhere they appear.

### Developer mode is additive

Enabling developer mode should expose technical information without needlessly changing the geometry of the core table.

Developer columns should normally appear after core columns and remain compact. When adding them makes the table too wide, prefer expanding/scrolling the table viewport rather than compressing ordinary columns into a different layout. Player-facing column order, labels, and semantic meaning must remain unchanged.

### Density and geometry are independent

Compact tables may reduce padding or type size, but compact density must not implicitly change the table's width policy, column roles, or responsive strategy.

Do not use a density modifier as a substitute for defining proper column behavior.

Use `data-table--fixed` when the entire table fills its viewport and
column geometry must not depend on the longest cell. Domain components
retain their meaningful column proportions and minimum widths; in particular
Fireteam member tables switch to automatic layout for the additional developer
columns, and Unit comparison tables scroll when too narrow. Use
`data-table--top-aligned` for multi-line comparative or usage rows that should
align at the top. Assign semantic roles to headings as well as data cells.
Use the shared `unitUsageTable()` renderer for catalog Unit usage tables
rather than recreating the table header, body and viewport per domain.

A surface body is a single-column grid with a shrinkable track
(`minmax(0, 1fr)`), so nested table viewports remain within the surface
rather than expanding the track to a table's minimum content width.

### The table viewport owns overflow

Cells should not individually solve insufficient horizontal space through arbitrary clipping or emergency wrapping. The table viewport decides whether the table may overflow horizontally, and the table's responsive policy decides whether a structural transformation is warranted.

Long unbreakable source strings may use defensive overflow handling, but `overflow-wrap: anywhere` should not be a general solution for ordinary names or labels.

Use `table-row--stacked` for explicitly selected statistics rows that become
a labelled grid at 600px and below. Supply each data cell's original column
heading as `data-label`; the shared component owns label typography and grid
geometry. Use `data-table--stacked` when the entire table adopts this
responsive policy. Keep native table markup, captions and column headings.
Native tables, including Weapon family statistics and range bands, do not
opt in: their viewport owns any necessary horizontal overflow. Unit loadout
and composite option rows retain their distinct column and grouping behavior.

### Group rows span the active table

Group rows should visually and semantically span the active set of columns. Their behavior must remain correct when optional or developer columns are shown or hidden.

A group row labels a group; it should not inherit metric or technical column alignment merely because of its position in the table.

### Alignment follows data type

As a default:

- names and descriptive text align left;
- comparable numeric values align consistently, usually right or centered depending on the table's scan pattern;
- internal identifiers align consistently and use the technical/monospace treatment;
- badges and short categorical values use the alignment that best preserves row scanning without creating excessive whitespace.

Alignment should be consistent within a table family and across equivalent catalog tables.

### Empty values must preserve structure

Empty, unavailable, and not-applicable values should use one consistent representation appropriate to the domain. Their presence must not cause columns to collapse, shift, or adopt a different visual role from populated rows.

Do not insert decorative placeholders solely to force geometry that the table structure should own directly.

## Catalog table conventions

Catalog list pages should converge on one shared family of structures rather than carrying independent table layouts for Skills, Equipment, Weapons, Traits, States, Hacking Programs, and future catalogs.

For a normal catalog table:

- the primary identity column comes first;
- descriptors/classification follow only when they vary meaningfully by row;
- concise metrics follow descriptors;
- technical/developer columns come last;
- the title column remains the main flexible column;
- short columns remain content-sized;
- developer mode should not make the core columns jump or reorder;
- equivalent controls, result counts, empty states, and table headers should use shared structures.

Differences between catalog domains should come from the data they present, not from unrelated CSS geometry.

## Responsive behavior

When horizontal space decreases, resolve pressure in a deliberate order:

1. Remove unnecessary margins, gaps, or empty expansion.
2. Let flexible columns consume the space released by intrinsically sized short columns.
3. Allow descriptive prose to wrap at sensible boundaries.
4. Preserve semantic tokens and concise metrics without internal wrapping.
5. Use horizontal table scrolling when preserving the comparison structure is more useful than squeezing it.
6. Transform to a stacked/responsive representation only when that representation has been explicitly designed for the table family.

Do not start by shrinking every column equally. A narrow viewport should not make the least important whitespace more stable than the primary data.

Responsive transformations must preserve reading order, labels, relationships, keyboard access, and screen-reader meaning. If a table ceases to behave like a visual table on narrow screens, its accessible semantics must still communicate each value's label and record association.

## Controls and interaction

Controls that perform equivalent actions should use equivalent visual structures, labels, spacing, and states across pages. Search, filtering, sorting, settings, expand/collapse behavior, and mode switches should not each invent new control geometry.

Settings should compose shared setting rows and switch controls rather than styling each preference independently. Preference-specific classes or IDs should own behavior/state only; they should not redraw the same switch. A labeled choice such as `cm / in` may specialize the shared switch through a semantic size/context modifier, but the switch mechanism remains one primitive.

Control groups should remain visually associated with the surface they affect. A control should not appear to apply globally when it only changes one catalog or detail group. Related persistent/session preferences may be grouped under a settings-group label; standalone settings should keep the same row alignment and control treatment.

Interactive state changes should preserve surrounding geometry where practical. Loading, empty, error, and disabled states should not cause avoidable layout shifts or remove context needed to understand what changed.

## Developer-mode presentation

Developer mode exists to expose additional implementation and provenance information while retaining the player-facing view as the reference geometry.

Technical information should therefore:

- use shared technical typography/metadata treatment;
- remain visually subordinate to player-facing identity and rules data;
- appear in predictable locations;
- avoid changing ordinary labels or reinterpreting existing fields;
- avoid forcing core data to wrap merely because an identifier was added;
- use shared developer-only structures rather than page-specific diagnostics markup.

The Orders and AROs declaration matrix (`/orders-aros`) is a developer-only
reference. Hide its navigation and landing-page links in normal mode, and show
an enable-Developer-mode notice on direct visits. The linked gameplay rules
and API remain available independently of this presentation preference.

Where technical detail cannot fit without harming the normal layout, prefer a dedicated metadata area, expandable section, or scrollable table viewport rather than compressing the core presentation.

## Typography and tokens

Typography, spacing, radii, border treatment, focus styling, color roles, shadows, and component density should come from shared design tokens or primitives. Literal visual values should be introduced only when they represent a deliberate new shared role or an unavoidable unique asset constraint.

Theme-facing tokens describe **meaning**, not a particular hue or page. Prefer roles such as default/subtle/data surfaces, primary/secondary/technical text, normal/strong/subtle borders, actions, focus, controls, status, and data emphasis. Components consume those roles; they should not copy a light-theme color merely because it currently looks correct. A component-local custom property may adapt a shared role for geometry or state, but its visual value should come from the semantic theme layer.

When the same literal presentation color recurs, treat that as a signal to identify the shared role rather than repeat the value. Unique literals may remain for genuinely local presentation while their meaning is still unique; if the role recurs, promote it. Domain-identity colors such as faction or rules-category accents remain explicit semantic data tokens rather than being folded into generic interface colors.

Each theme should therefore replace semantic token values, not duplicate component/layout rules. Light and Dark are the initial first-class themes, not an architectural limit: additional themes should plug into the same semantic token contract. Theme work may need theme-specific contrast-safe values for domain accents, but should preserve the component contract and non-color meaning.

CSS source ownership mirrors that contract. Foundational font/geometry/typography tokens live in
`foundation.css`; each explicit theme owns one complete semantic palette in `themes/<theme>.css`;
`themes/army.css` supplies Army palette variations; established reusable layout and
component rules live in `components.css`, including their responsive behavior;
late route-specific deltas and explicitly supported compatibility geometry live in
`page-overrides.css`. The browser continues
to request the single `/static/styles.css` entry point, which composes those sources in order. A new
theme should be added as a new palette file rather than appended to another theme's file. Do not
bypass the stable entry point from templates, introduce a CSS build step merely to concatenate the
files, or move a recurring component rule into page overrides to avoid identifying its shared role.

Text hierarchy should communicate function: identity/title, section heading, normal content, compact/tabular content, metadata, and technical identifiers are different semantic roles. Pages should not invent new type sizes or weights merely to make one local element appear important.

Section headings (`detail-heading` and `detail-fact-heading--section`) use
`--font-size-lg`; ordinary fact headings use `--font-size-base`.
Skill-type badges and semantic rule tags use the shared
`--font-family-display` (Oxanium), including within compact tables.

## Exceptions and evolution

These guidelines define defaults, not a prohibition on specialized design. A deliberate exception is valid when the information has requirements that the shared structure cannot express cleanly.

When introducing an exception:

1. confirm that the need is semantic rather than incidental;
2. keep the exception as local as possible;
3. avoid weakening the shared primitive for unrelated pages;
4. document the reason when it is not obvious from the data structure; and
5. if the exception recurs, promote the common behavior into the shared vocabulary instead.

The design system should become simpler as it matures: fewer independent rules, clearer ownership, stronger reusable structures, and smaller page-specific deltas.

## Review checklist

Use this checklist when adding or materially changing a browser surface:

- Is this behavior already represented by a shared primitive or semantic role?
- If not, is the new structure reusable, or is it genuinely page-specific?
- Does the markup/CSS describe semantic roles rather than element positions?
- Are spacing and width used for information hierarchy rather than empty distribution?
- For tables, is the width policy explicit and are column roles defined?
- Do primary names avoid unnecessary line breaks while short columns remain compact?
- Does developer mode add information without destabilizing the core layout?
- Does normal player-facing copy use game/reference language instead of implementation,
  data-pipeline, or maintainer-workflow vocabulary?
- Are data-review and maintainer-diagnostic surfaces absent from normal player discovery unless
  they provide genuine player value?
- Do empty, error, loading, and uncertainty states describe the player's situation rather than
  internal database or review mechanics?
- Does the narrow-screen behavior preserve the important data and relationships?
- Are focus, keyboard, touch, screen-reader, scaling, and non-color meaning preserved?
- Would another page solving the same problem be expected to use the same structure?
- Can any new rule replace duplicated behavior instead of adding another exception?
