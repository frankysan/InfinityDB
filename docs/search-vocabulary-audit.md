# Search vocabulary coverage audit

**Project domains:** Data processing + Web backend + Web frontend

**Evidence baseline:** 2026-11-29, `dev/v1.3.1`,
`ce03d31b09dc32fcc69feaf4ed47377d800bd79f`.

This is a bounded inventory of search coverage gaps, not a current publication
contract or a second glossary. The [application domains](application-domains.md)
own semantic identities and the [search projection](data-model-rules.md#global-search-projection-in-rules-v19)
owns current indexing behavior. Remaining implementation work is tracked in
[TODO](TODO.md#search-and-glossary-coverage). Retire this audit to Git history
when its actionable findings have been implemented or explicitly dispositioned.

## Evidence and limitations

The audit queried the actual published `search_index` and
`search_index_terms` in `data/generated/rules_n5.db`, using the application's
accent-insensitive normalization and substring matching. The index contained
3,300 normalized term rows, including 42 distinct Game term names (not
42 term rows). An initial candidate inventory and targeted follow-up comprised
462 distinct query strings; 229 returned no match at all. Additional targeted
classification and abbreviation probes followed. A nonempty result was also
inspected for relevance: incidental matches against Unit names or unrelated
catalog aliases do not constitute vocabulary coverage.

Sources for candidate discovery and comparison:

- English N5 Core Rules v5.3, local pinned PDF
  `n5-rules-v5.3-en.pdf` (196 pages).
- English ITS 18 revision 2026.09.11, local pinned PDF
  `its-18-rules-v2026.09.11-en.pdf`.
- Current curated Rules vocabulary, Unit Profile help, Fireteam records,
  published Army/catalog identities, and the existing search implementation.

The audit used PDF text extraction, case-insensitive phrase searches, and
capitalized-phrase mining. Frequencies are literal text-extraction counts,
not counts of independent rules or definitions; extracted text and word
boundaries can affect them. Page numbers below refer to PDF page indices
(counted from 1). This was a candidate-driven review, not an exhaustive
linguistic inventory or a review of every source clause. The 229 zero-result
queries include variants, abbreviations and historical/community candidates;
they are not 229 unique missing concepts. Source wording and applicability
still require review before authoring definitions. No live Wiki re-review
or community-source research was performed. The temporary read-only audit
script was removed after the analysis.

## Fundamental N5 vocabulary

The following lacked a suitable search result at the baseline. Prefer a
source-reviewed embedded Game term when the concept warrants its own
definition; otherwise expose an alias or contextual link to its canonical
owner.

| Group | Candidate terms |
| --- | --- |
| Game sequence | Active Player, Reactive Player, Active Turn, Reactive Turn |
| Activation and declaration | Active Trooper, Reactive Trooper, All at Once, ARO Check |
| Rolls | Normal Roll, Success Value (SV), Critical, Attack Roll |
| Targeting | Main Target, Secondary Target, Area of Effect (AoE), Blast Focus |
| Weapon mechanics | Possibility of Survival (PS), Range Band, Blast Mode, Trigger Area |
| Battlefield | Deployment Zone, Facing, Silhouette Template, Terrain Area |
| State terminology | Marker State, Non-Null State |
| Coordinated Orders | Spearhead |

Selected N5.3 text frequencies demonstrate the practical value of these
terms: Active Turn (180), Active Player (90), Active Trooper (81), Critical
(71), Deployment Zone (64), Reactive Turn (60), Success Value (45),
Reactive Player (37), Circular Template (36), Attack Roll (34), Normal Roll
(33), and Area of Effect (33). The Game Sequence record already describes
the Active/Reactive Player distinction; the Face to Face Rolls and Saving
Rolls records already explain some relevant dice concepts. Normal Roll,
Critical and Success Value are discussed on Core PDF p. 24; Template
targeting is discussed on pp. 43–50. Avoid re-authoring existing mechanics.

Other candidates uncovered in the follow-up include Camouflage/Camouflaged
Marker, Impersonation Marker, Decoy Marker, Discover Roll, Dodge Roll,
Dodge Movement, Silhouette Value, Allied Trooper, Enemy Trooper, and
Supportware Program. Review whether these need aliases to their existing
Skill, State, Attribute, or rule owners rather than standalone definitions.
Jumper Trooper, Active Proxy Token, Connected Profile and Control Unit
are more specialized follow-up candidates.

Already covered: Order Pool, Regular Order, Irregular Order, Special
Lieutenant Order, Tactical Order, Combat Group, Automatic Reaction Order,
Initiative Roll, Deployment Phase, Game Round, Player Turn, Face to Face
Rolls, Saving Rolls, Cover (including Partial/Total Cover aliases), Zone
of Control, Line of Fire, and Specialist Troops. Do not duplicate these.

## Existing vocabularies missing from search

### Skill types

All six canonical `skillTypes` entries already exist in the curated N5.3
document but lack a suitable search result: Automatic Skill, Deployment
Skill, Basic Short Skill, Short Skill, Long Skill, ARO Skill. Expose existing
identities, names and singular/plural aliases through Glossary and search.
Common Skill, Special Skill and Automatic Equipment are additional
source-review candidates. Optional and Obligatory already exist as Labels;
do not conflate those Labels with declaration types.

### Troop Types and Trooper Classifications

N5.3 Core PDF p. 8 explicitly enumerates eight Troop Types and ten Trooper
Classifications. None had an appropriate dedicated search result. The
existing Troop Type and Trooper Classification help entries do not make
each value discoverable.

| Abbreviation | Troop Type |
| --- | --- |
| LI | Light Infantry |
| MI | Medium Infantry |
| HI | Heavy Infantry |
| REM | Remote |
| TAG | Tactical Armored Gear |
| WB | Warband |
| SK | Skirmisher |
| VH | Vehicle |

The ten classifications are Garrison Troopers, Line Troopers, Specially
Trained Troopers, Veteran Troopers, Elite Troopers, Headquarters Troopers,
Mechanized Troopers, Support Troopers, Mercenary Troopers, and Character.
Reuse the existing Army/curated vocabulary and applicable source labels;
do not invent mechanical definitions for classifications. A useful proposed
search destination is the corresponding Unit Explorer filter (with existing
share-state semantics), alongside a glossary explanation where warranted.
Confirm mappings and availability for values not present in current Army data.

### Fireteams

Duo, Haris, Core, Fireteam Leader, Fireteam Level and Fireteams Chart are
already indexed after the first v1.3.1 expansion. Linkable, Pure Fireteam
and FTO are also covered.

Missing or ineffective queries: Wildcard, Fireteam Member, Fireteam
Integrity, Fireteam Creation, Fireteam Order, Fireteam ARO, Fireteam
Bonuses, Fireteam Leader Token and Fireteam Composition. Core PDF
pp. 132–142 is the relevant source section; distinguish source-native
terms from convenient descriptive aliases.

The canonical `rule:fireteam-general` and
`rule:fireteam-level-bonuses` records already exist, including aliases
such as Fireteam Bonuses. Their Fireteam-specific categories are outside
the current General Rules search projection. Expose these records through
their actual Fireteam destinations, not fictional General Rule URLs or
duplicated mechanics. Wildcard merits particular attention as an existing
chart concept.

### Templates

Circular Template, Large Teardrop Template, Small Teardrop Template and
Teardrop Template currently return no results despite the canonical
Template Weapons and Equipment reference and its newly published dimensions.
Template Weapon (singular), Direct Template Weapon and Impact Template Weapon
also lack suitable queries; the short Direct Template and Impact Template
Trait names already work.

Project dimensions from the existing rule (Core PDF p. 43 and the official
Wiki template illustration documented in [rules semantics](rules-semantics.md)).
Preserve the official/measured/inferred distinction and link to the
existing reference; do not duplicate physical measurements.

## ITS terminology and scenario discovery

The following candidates lacked suitable results in the current index.
Definitions must preserve applicable season/revision context and may link
to existing rules or scenario sections rather than create universal
mechanics.

| Group | Candidate terms |
| --- | --- |
| Scoring | Objective Points (OP), Tournament Points (TP) |
| Objectives | Classified Objective, Tactical Objective, Main Objectives |
| Decks | Classified Deck, Tactical Objectives Deck, Operations Deck |
| Game elements | High Value Target (HVT), Civilian, Console, Antenna, Panoply, Tech-Coffin |
| Battlefield | Zone of Operations, Zone of Influence, Exclusion Zone |
| Formats | Infinity Tournament System (ITS), Direct Action, Resilience Operations |
| Other | Tactical Support, Scenario Skill |

Console, Antenna and Panoply return associated Skills but not the element
itself. Other scenario-defined zone names (Designated Zone, Safe Area,
Stabilization Zone, Neutralization Area) can be considered when a contextual
definition is useful; do not assume they have identical meaning across missions.
Victory Points already has a Game term; CivEvac and Casevac already have
searchable Skills. In the ITS 18 PDF, Objective Points occurred 78 times,
HVT 77, Classified Objective 57, Zone of Operations 35, and Civilian 38.
Review the actual source sections and ITS 17 applicability during curation.

A separate projection gap: global search does not index Scenario identities
as direct destinations. Neutralization, The Dig, Supplies, Domination,
Firefight and Annihilation have no relevant direct Scenario result.
Hardlock, Double Bind, Uplink Center, Area of Interest and B-Pong may
return associated Skills instead. Include the existing Core/ITS Scenario
identities using publication-aware routes and distinguish shared scenario
names from season-specific versions without inventing new identities.
This is a proposed extension, not current behavior.

## Alias and ranking gaps

The following common shorthand queries failed to find their intended
existing concepts. They are alias candidates, not new glossary identities.
Verify exact targets, usage and ambiguity against official or appropriate
secondary evidence before publication.

| Query | Candidate destination |
| --- | --- |
| HMG | Heavy Machine Gun (including relevant variants) |
| SMG | Submachine Gun |
| ML | Missile Launcher |
| HRL / LRL | Heavy / Light Rocket Launcher |
| BSG / LSG | Boarding / Light Shotgun |
| MMR | Marksman Rifle or MULTI Marksman Rifle; resolve ambiguous usage |
| ADHL | Adhesive Launcher Rifle (review historical naming) |
| NWI | No Wound Incapacitation |
| CoC | Chain of Command |
| FO | Forward Observer |
| HD / HDP / KHD | Hacking Device / Plus / Killer Hacking Device |
| MSV1 / MSV2 / MSV3 (including spaced variants) | Multispectral Visor |
| VP | Victory Points |
| Normal Ammunition | Normal (N) Ammunition |
| International Standard Code | ISC |

MSV, F2F and FtF already have exact aliases; NCO already has a suitable
result. PS, SV, OP, TP and the Troop Type codes also need meaningful targets,
not just any substring result. Trooper Profile, Troop Classification,
State Marker and common singular/plural forms are additional alias candidates
where the source meaning is equivalent. Avoid ambiguous single-letter aliases
that create noise.

The current ranker prioritizes a name prefix, then alphabetical name and
domain, regardless of whether the query exactly matched a normalized alias.
Thus short searches such as PS, SV and FO can show unrelated substring
matches. Proposed improvement: rank exact name/alias matches ahead of
incidental prefix/substring results, preserving deterministic tie ordering
and parity between the composed and materialized search paths. Review how
live suggestion limits affect short queries; exact-target acceptance matters
more than a nonempty result.

## Informal and historical terminology

Candidates for later secondary-source review: Alpha Strike, ARO Piece,
Attack Piece, Order Battery, Roadblock, Speedbump, Button Pusher, Trading
Piece, Link Team, Flash Bot and Pie Slicing. These are not yet reviewed
definitions. Preserve informal/historical provenance and edition context,
following the existing Cheerleader, Rambo and Vanilla examples. Do not
publish outdated mechanics as current rules.

## Delivery boundary

This evidence supports targeted extensions to existing canonical vocabularies,
search projection and ranking. It does not authorize unrestricted full-text
indexing of rule prose or a new standalone catalog for every term. Prefer
existing ownership and stable contextual links. Validate representative
queries against the rebuilt published index, exact intended destinations,
Glossary entries, composed/materialized parity and live search suggestions.
Check season routing and scope for ITS terms. Source-review and implementation
are pending; no application behavior changed in this audit.
