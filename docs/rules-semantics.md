# Rules semantics

**Project domain:** Data processing

This document records source-authoritative Infinity rules semantics that already
have a known use in InfinityDB's data interpretation, normalization, validation,
relationships, querying/filtering, or presentation work.

A known consumer may be current behavior or an accepted design direction. Implementation status
belongs to the canonical references and `docs/TODO.md`; a reviewed source finding alone does not
mean its proposed application behavior has been implemented.

It is not a replacement rules reference and must not become a copy of the
rulebook. Verified findings that do not yet have a concrete InfinityDB consumer
belong in `rules-research.md`.

## Audited source baseline

The initial systematic rules audit completed on 2026-09-21. It reviewed the N5
V5.3 core rules (`data/pdf/rules/n5-rules-v5.3-en.pdf`), N5 FAQ v0.1
(`data/pdf/faq/n5-faq-v0.1-en.pdf`), the pinned English Wiki snapshot
`wiki-en-20260918-130233`, the official Reinforcements Extra as a separate annex
scope, and relevant ITS/FAQ material without silently merging season/scenario
content into core rules.

That pass established the maintained `RS-*` semantic record set in this file and the
separate `RR-*` research set in `rules-research.md`. Both have continued to evolve as
reviewed findings were promoted, added, or retired, so this reference deliberately does not
freeze their current counts. The detailed page-by-page audit ledger was intentionally retired
after completion; Git history retains it. Future rules-version audits should establish a new
explicit source baseline and update these maintained semantic/research records rather than revive
an indefinitely growing process log.

Source handling remains: prefer current official material when it supersedes an
older local copy; use Wiki pages for traversal/canonical page identity and PDFs for
stable edition/page citations; keep core, FAQ/errata, Reinforcements, ITS, and
historical scopes explicit; and preserve discrepancies rather than silently
combining them. Infinity Army remains authoritative for current list data and
availability while rules sources explain semantics.

## Classification contract

Every finding should distinguish among:

- **Source-native concept:** explicitly defined by Infinity rules or official
  source data.
- **InfinityDB abstraction:** a project-owned concept used to organize or present
  source data and not claimed to exist in the source rules.
- **InfinityDB-derived interpretation:** a reproducible conclusion derived from
  source-native facts and documented assumptions.

Rules-derived semantics should retain source scope and citations even when later
materialized into curated data or `rules.db`.

## Basic Rules / Cross-cutting semantics

### RS-BR-BASE-001 — Labels and Traits are separate rules vocabularies

**Classification:** source-native.

Labels describe defining aspects of Skills, Special Skills, and Equipment for
quick reference. Traits instead describe special features of Weapons and
Equipment, often by referring to Skills or specific effects. They are related
classification systems but are not interchangeable.

InfinityDB should keep curated Labels and Traits as separate semantic concepts.
The existing Trait catalog should not become a catch-all for Skill/Equipment
Labels merely because both are reusable rules metadata.

Sources:

- Wiki: <https://infinitythewiki.com/Basic_Rules#Labels_and_Traits_in_Infinity>
- PDF: Infinity N5 V5.3, printed page 7

### RS-BR-BASE-003 — Label definitions retain their conditions and exceptions

**Classification:** source-native, with an explicitly disclosed bilingual timing difference.

The Label vocabulary is maintained independently of rule-record identities. Its
English N5.3 definitions preserve the following qualifications through `rules.db`,
the Label API, ordinary Label pages and contextual Label help:

- Airborne Deployment and Superior Deployment group every Skill carrying the
  corresponding Label when another rule refers to that group.
- Assignable (Transmutation) requires a Transmutation recipient represented by a
  Model during Deployment, limits each recipient to one item of each type, and
  keeps the assigned State Token in contact with its recipient. English N5.3 and
  N5.2 additionally tie assignment to deploying the owner. Spanish N5.3 specifies
  the Deployment Phase without that extra timing phrase; the ordinary definition
  discloses this difference rather than inventing a shared timing ruling.
- Attack prohibits declarations against Allies and Neutral elements, including
  Models and Markers. CC Special Skill requires Silhouette contact and permits
  combining its MODs with other CC Special Skills in either Turn, subject to the
  Skill's own exceptions. Comms Attack uses Reset rather than Dodge; Partial Cover
  does not protect against it under the English definition.
- Hackable allows applicable Programs from Allies as well as Enemies, without
  making every Program eligible. Hostile elements have Attributes, no player's
  Army List membership, Enemy treatment by all players and Attack capability.
- Non-Reloadable applies to Disposable Weapons/Equipment carrying the Label.
  No Roll retains a fixed result when one is supplied, using the English source's
  bracket notation (Spanish says parentheses). Null identifies the Trooper's
  Order/Victory Point loss and the five States explicitly listed in N5.3; that
  explicit list is absent from the reviewed N5.2 Label paragraph.
- Private Information concerns possession of the labelled Skill or Equipment
  until use or game end; public reference definitions are not secret game data.

The 23 printed Labels remain distinct from the existing Wiki-only FAQs category.
The original Wiki vocabulary citation is retained alongside English N5.3 p. 174;
the PDF citation does not make FAQs a printed gameplay Label. These definitions
are reference facts, not target validation, roster legality or an effects engine.

Sources: pinned English N5.3 p. 174, Spanish N5.3 p. 181, English N5.2 p. 173,
and the archived English Wiki `Labels` revision 4067. Exact hashes and the
bounded review disposition are maintained in the
[coverage audit](https://github.com/frankysan/InfinityDB/blob/add22806258f0d7616fe251e6d77485939de4ce3/docs/v1.0-source-coverage-audit.md#v1s-082-bounded-source-review-label-definitions-2026-11-06).

### RS-BR-BASE-002 — Game States are transient, cumulative game conditions

**Classification:** source-native with an InfinityDB data-boundary consequence.

A State is an altered condition that applies to a Trooper or other game element.
Each State defines its own effects and activation/cancellation rules, and
multiple States can apply cumulatively.

Static Army/Profile data can identify rules that interact with States, but it
must not be interpreted as the Trooper's current in-game State. The Game States catalog belongs in the rules/reference layer and now exposes reviewed
State identities for navigation and interaction discovery; actual per-game state still
belongs to a separate session/game model.

Sources:

- Wiki: <https://infinitythewiki.com/Basic_Rules#Game_States>
- PDF: Infinity N5 V5.3, printed page 9

### RS-BR-INFO-001 — Open/Private status belongs to Army-List game context

**Classification:** source-native semantics with an InfinityDB presentation
consequence.

During a game, Army-List information is Open unless the rules explicitly make it
Private. The Private list includes Cost/SWC, several deployment/identity facts,
Marker contents, and Lieutenant identity; Private Information becomes Open when
the game ends.

This is a disclosure rule for a player's constructed Army List and current game,
not a rule that makes the corresponding catalog/profile facts globally secret.
InfinityDB may display source Cost, SWC, Skills, and similar static reference data.
Future saved-list/share or game-session features must apply privacy at the list/
session boundary rather than deleting or obscuring those facts in the canonical
reference model.

Sources:

- Wiki: <https://infinitythewiki.com/Open_and_Private_Information>
- PDF: Infinity N5 V5.3, printed page 7

## Basic Rules / Unit Profile

### RS-BR-UP-001 — Unit, Unit Profile, and Trooper options

**Classification:** source-native.

A Unit groups Troopers belonging to an Army. A Unit Profile represents the
Troopers that form a Unit, gives each Trooper's numerical Attribute values, and
lists their Characteristics, Special Skills, Equipment, and Armor. The English
N5.3 glossary uses "Armor" for its final category; the Spanish N5.3 glossary
uses "Armament". The English N5.2 glossary matches the English N5.3 wording.
This is a source-language terminology difference; these glossary entries do
not establish a separate gameplay effect.

A Unit Profile supplies the data needed to use those Troopers, while the
profile can expose multiple Trooper options with different combinations of
Skills, Equipment, Weapons, and Cost.

This gives InfinityDB a source-native vocabulary for distinguishing the Unit
from the selectable/profile options represented beneath it. It should be used
when documenting canonical unit/profile/loadout relationships rather than
calling every source row a distinct game Unit.

Sources:

- English Wiki, oldid 3762 (2025-10-13):
  <https://infinitythewiki.com/index.php?title=Unit+Profile&oldid=3762&redirect=no>
- Spanish Wiki, oldid 3724 (2025-11-11):
  <https://infinitythewiki.com/wiki-es/index.php?title=Perfil+de+Unidad&oldid=3724&redirect=no>
- English N5.3 Core Rules, printed pages 8 and 173; Spanish N5.3 Core Rules,
  printed pages 8 and 180
- English N5.2 Core Rules, printed page 172

### RS-BR-UP-002 — Common Unit data versus option-specific data

**Classification:** source-native semantics with an InfinityDB presentation
consequence.

The Unit Profile separates data common to all options from information attached
to one option. Common Attributes, Equipment, and Special Skills belong to the
Unit-level profile presentation; an individual option may add its own Skill,
Equipment, Weapons, Peripheral, SWC, and Cost information.

InfinityDB's existing **General profile** terminology remains an InfinityDB
abstraction. The rules explain the common-versus-option-specific source meaning,
but do not define an entity named "General profile". Documentation and UI text
should preserve that distinction.

Sources:

- English Wiki, oldid 3762 (2025-10-13):
  <https://infinitythewiki.com/index.php?title=Unit+Profile&oldid=3762&redirect=no>
- Spanish Wiki, oldid 3724 (2025-11-11):
  <https://infinitythewiki.com/wiki-es/index.php?title=Perfil+de+Unidad&oldid=3724&redirect=no>
- English and Spanish N5.3 Core Rules, printed page 8

### RS-BR-UP-003 — Trooper Characteristics taxonomy

**Classification:** source-native.

The Unit Profile groups several concepts under Trooper Characteristics:

- Training, expressed through Regular or Irregular Order contribution;
- Troop Type, including LI, MI, HI, REM, TAG, WB, SK, VH, and Peripheral;
- Trooper Classification, describing the Unit's function and operational role;
- ISC (International Standard Code);
- Hackable.

Cube/Cube 2.0, Tactical Order, and Impetuous can also appear as Unit Profile
icons, but they should not be collapsed into Training merely because they are
displayed alongside other profile symbols.

The Hackable Characteristic applies by default to HI, REM, TAG and VH Troopers
unless otherwise stated, and to Hackers regardless of Troop Type. Both allied
and enemy Troopers can be targeted by certain Hacking Programs; the Program's
own targeting requirements still govern eligibility. This source-backed help
is descriptive and does not infer eligibility from a partial Army profile.

This taxonomy is useful for naming and grouping existing profile fields and
symbols, for filter/help text, and for keeping game semantics separate from
asset-storage categories.

Sources:

- Wiki: <https://infinitythewiki.com/Unit_Profile#Trooper_Characteristics>
- PDF: Infinity N5 V5.3, English printed page 8; Spanish printed pages 8–9

### RS-BR-UP-004 — Troop Type and Trooper Classification are different axes

**Classification:** source-native.

Troop Type identifies categories such as LI, REM, or TAG and participates in
rules restrictions. Trooper Classification instead describes the Unit's
function and operational role and can affect army composition in missions or
scenarios.

InfinityDB should therefore treat `type` and `classification` as semantically
different fields rather than interchangeable labels. Presentation and filtering
should preserve both concepts independently.

Sources:

- Wiki: <https://infinitythewiki.com/Unit_Profile#Trooper_Characteristics>
- PDF: Infinity N5 V5.3, printed page 8

### RS-BR-UP-005 — ISC is source nomenclature, not InfinityDB identity

**Classification:** source-native with an InfinityDB identity consequence.

ISC is the rules-defined International Standard Code: a language-independent
nomenclature used for O-12 intelligence reporting. InfinityDB can present and
search ISC/ISC abbreviations as source metadata, but it should not silently
replace established source IDs or domain slugs with ISC as an application
identity key without separate uniqueness/stability evidence.

Sources:

- Wiki: <https://infinitythewiki.com/Unit_Profile#Trooper_Characteristics>
- PDF: Infinity N5 V5.3, printed page 8

### RS-BR-UP-006 — Attribute `-` is semantic absence, not unknown data

**Classification:** source-native.

A dash in place of an Attribute value means that the game element does not have
that Attribute. It cannot declare or use a Skill that requires the absent Attribute. For
MOV specifically, a dash means the Trooper is stationary and cannot move.

The contextual Attributes help and its Glossary entry expose this prerequisite,
with typed links to MOV and the alternative VITA/STR durability Attributes.

Normalization, database storage, validation, and API serialization must not
collapse this state into an ordinary unknown/missing value without retaining
the distinction.

Sources:

- Wiki: <https://infinitythewiki.com/Unit_Profile#Attributes>
- PDF: Infinity N5 V5.3, printed page 9

### RS-BR-UP-007 — VITA and STR are alternative durability Attributes

**Classification:** source-native.

STR is defined as the alternative to VITA used for mechanical Troopers and some
scenery structures. InfinityDB should present the appropriate durability
Attribute without implying that VITA and STR are simply two unrelated stats that
all Troopers are expected to possess.

Sources:

- Wiki: <https://infinitythewiki.com/Unit_Profile#Vitality_.28VITA.29>
- Wiki: <https://infinitythewiki.com/Unit_Profile#Structure_.28STR.29>
- PDF: Infinity N5 V5.3, printed page 9

### RS-BR-UP-008 — AVA is Army List context

**Classification:** source-native.

AVA is the number of Troopers from a Unit allowed in a single Army List. It is
therefore contextual list-construction information rather than an intrinsic
combat Attribute of a canonical Trooper payload.

InfinityDB keeps availability/occurrence context separate from reusable canonical profile
payloads. The current context-coherent query contract is owned by
`docs/data-model.md`; Army-specific AVA must not be generalized across occurrences.

Sources:

- Wiki: <https://infinitythewiki.com/Unit_Profile#Availability_.28AVA.29>
- PDF: Infinity N5 V5.3, printed page 9

### RS-BR-UP-009 — Peripheral and Controller relationship

**Classification:** source-native.

A Peripheral is a special category of Trooper associated with a Controller. In
Unit Profile notation, Peripherals are distinct from ordinary Weapons and
Equipment, and the profile example explicitly identifies the Unit option as the
Controller of its Peripheral.

The N5.3 Glossary further states that a Peripheral cannot contribute or spend
Orders by itself and takes no space in the Army List. It is activated when its
Controller spends an Order, replicating the Controller's actions. The
Peripheral's own Troop Profile shows its Cost, which is also added to the
Controller's Cost. Type-specific Peripheral rules can qualify that baseline.
The Spanish N5.3 terminology definition on p. 7 confirms the Order, Army List,
and activation facets but does not state the Cost treatment.

This is relationship semantics, not merely display text. It supports treating
Peripheral/controller identity and eligibility as a reviewed relationship layer
rather than flattening a Peripheral into a generic equipment or weapon value.

Sources:

- Wiki: <https://infinitythewiki.com/Unit_Profile>
- PDF: Infinity N5 V5.3, printed page 8
- PDF: Infinity N5 V5.3, printed page 173 (Glossary)
- PDF: Spanish Infinity N5 V5.3, printed page 7 (Terminology and Alignment)
- PDF: Infinity N5 V5.3, printed pages 106-108 (Peripheral Special Skill)

### RS-BR-UP-010 — Unit Profile notation carries domain meaning

**Classification:** source-native presentation semantics.

The rules distinguish common data, option-specific Skills/Equipment, BS
Weapons, Peripherals, and CC/special melee weapons through consistent profile
placement and separators. InfinityDB does not need to reproduce the Army layout,
but profile help, tooltips, imports from presentation-oriented sources, and any
notation-aware views should preserve those distinctions rather than treating the
profile as one undifferentiated equipment string.

Sources:

- Wiki: <https://infinitythewiki.com/Unit_Profile>
- PDF: Infinity N5 V5.3, printed page 8

## Basic Rules / Army List

### RS-BR-AL-001 — Army List membership and AVA are army-contextual

**Classification:** source-native with an InfinityDB canonicalization
consequence.

Generic and Sectorial Army Lists are distinct list-construction contexts. A
Sectorial may expose a different set of Units and different AVA values from its
parent generic faction; using one list does not grant the membership or AVA of
the other.

This supports InfinityDB's existing separation between cross-Army logical Unit
identity and army-specific occurrence/availability. A Unit's presence in one
Army List must not be generalized into universal faction membership, and AVA
must remain attached to the applicable Army/profile occurrence.

Sources:

- Wiki: <https://infinitythewiki.com/Army_List#Sectorial_Army_Lists>
- Wiki: <https://infinitythewiki.com/Army_List#Availability_.28AVA.29>
- PDF: Infinity N5 V5.3, printed pages 9-10

### RS-BR-AL-002 — Cost and SWC are option/list-construction values

**Classification:** source-native with an InfinityDB persistence consequence.

Army Points constrain the total Cost of the Troopers selected for an Army List.
SWC is specified per Unit Profile option according to its Weapons/Equipment and
is constrained by the list's available SWC. A positive `+SWC` value has a
special meaning: it adds SWC to the player's allowance and the option itself is
considered to cost zero SWC.

The embedded SWC definition retains printed p. 9's support-weapon context.
Option costs and positive allowance modifications follow the Army List rules.

InfinityDB should preserve Cost/points and SWC on the selectable Army occurrence
rather than promoting them to invariant loadout payload facts. SWC also cannot be
blindly coerced to a non-negative scalar because its source notation can encode
this additional rule meaning.

Sources:

- Wiki: <https://infinitythewiki.com/Army_List#Army_Points_and_Value>
- Wiki: <https://infinitythewiki.com/Army_List#Support_Weapons_Cost_.28SWC.29>
- PDF: Infinity N5 V5.3, printed pages 9-11

## Basic Rules / Orders and activation

### RS-BR-ORD-001 — Training and generated Order types are related but distinct

**Classification:** source-native.

Regular and Irregular are Training characteristics that determine the ordinary
Order contributed by a Trooper. The rules additionally define Special Lieutenant
Orders and Tactical Orders, which are kept separately rather than becoming new
Training values. Tactical Awareness is a Special Skill that grants an extra
Tactical Order in addition to the Order provided by Training.

InfinityDB should therefore preserve `REGULAR`/`IRREGULAR`, `LIEUTENANT`, and
`TACTICAL` order-generation records as distinct facts and must not label a
Tactical Order itself as Tactical Awareness. Technical asset categories such as
`orders/` remain storage/presentation organization, not the rules ontology.

Sources:

- Wiki: <https://infinitythewiki.com/Orders_and_the_Order_Pool#Types_of_Orders>
- Wiki: <https://infinitythewiki.com/Unit_Profile#Trooper_Characteristics>
- Wiki: <https://infinitythewiki.com/Tactical_Awareness>
- PDF: Infinity N5 V5.3, printed page 11

### RS-BR-ORD-002 — Order generation is not the runtime Order Pool

**Classification:** source-native with an InfinityDB modeling consequence.

Each Combat Group has its own runtime Order Pool containing Regular Orders only.
Irregular, Special Lieutenant, and Tactical Orders remain separate. The pool is
recalculated during each Active Turn and depends on deployment and current game
State, so it is not an immutable property of the Unit or loadout.

InfinityDB's imported/generated order payload can describe what Orders an option
normally generates, but it must not be presented as a persisted live Order Pool.
A future game/session layer would have to derive runtime pools from the selected
list and current state.

Sources:

- Wiki: <https://infinitythewiki.com/Orders_and_the_Order_Pool#Order_Pool>
- PDF: Infinity N5 V5.3, printed pages 11-12

### RS-BR-ACT-001 — Basic Short, Short, and Long are declaration categories

**Classification:** source-native and already represented by curated rules data.

Trooper Activation defines three composition-relevant Skill categories. Basic
Short Skills may combine with another Basic Short Skill or with one Short Skill;
Short Skills require a Basic Short Skill partner; a Long Skill consumes the
whole Order. The two Skills of one Order are resolved as simultaneous actions
even though they are declared sequentially.

This confirms the semantic basis of InfinityDB's curated
`declaration-category` records. Category labels are rule-derived metadata
about Skills or Equipment and should remain in `rules.db`, not be inferred from Army usage or
hard-coded in browser code.

Sources:

- Wiki: <https://infinitythewiki.com/Trooper_Activation>
- PDF: Infinity N5 V5.3, printed page 13

## Basic Rules / Dynamic game state

### RS-BR-LOL-001 — Loss of Lieutenant does not rewrite static Training

**Classification:** source-native with an InfinityDB interpretation consequence.

During Loss of Lieutenant, all Troopers in the player's Army List are treated as
Irregular for that situation. The effect is temporary and the player appoints a
new Lieutenant at the end of the Turn; Unit Profiles that are intrinsically
Irregular and REM Troop Types are also restricted from being appointed.

A static Unit Profile's Regular/Irregular Training and imported Order-generation
payload therefore describe the source profile, not every possible runtime Order
state. InfinityDB must not mutate or canonicalize the source Training value based
on temporary game effects such as Loss of Lieutenant.

Sources:

- Wiki: <https://infinitythewiki.com/Loss_of_Lieutenant>
- PDF: Infinity N5 V5.3, printed page 18

### RS-BR-LOL-002 — Isolated Lieutenant triggers Loss of Lieutenant on its next Active Turn

**Classification:** source-native.

An Isolated Lieutenant does not trigger Loss of Lieutenant immediately. If the
Lieutenant is still Isolated at the beginning of its next Active Turn, the Army
enters the army-level situation; canceling Isolated before then prevents that
trigger. Once Loss of Lieutenant has begun for this reason, canceling Isolated
alone does not end the situation. The existing Loss of Lieutenant cancellation
conditions still apply.

Keep the trigger and its persistence in the State/Rule reference facts and link
the Lieutenant Skill to the canonical Loss of Lieutenant rule. Do not treat
clearing the Trooper's State as an automatic cancellation of the army-level
situation.

Sources:

- PDF: Infinity N5 V5.3, English printed page 168 and Spanish printed page 161
- Wiki: archived English `Isolated State`, oldid 4095; `Loss of Lieutenant`, oldid 3508

## Basic Rules / Spatial semantics

### RS-BR-GEO-001 — Silhouette is a template identity with defined geometry

**Classification:** source-native.

The Silhouette (`S`) Attribute selects a fixed Silhouette Template that defines a
Trooper's rules volume. The value is therefore a categorical template identity,
not a free-standing measurement: S0-S8 (and SX) map to defined base widths and
heights.

InfinityDB may store/display the source `S` code compactly, but contextual help,
geometry-aware filtering, or future tabletop tools should resolve that code
through the rules-defined template mapping rather than treating `S=2` as a
literal dimension. N5.3 p. 18 explicitly defines S0 as a 25 mm base
with a 3 mm height; S0 is not absent merely because the illustrations
show S1-S8.

The Glossary publishes S1-S8 diagrams at one physical scale and explains S0
and SX using their printed dimensions without inventing extra artwork. The
Unit preview handles S0 and SX with explanatory text and keeps the scale-
preserving S1-S8 comparisons (S2 as a reference). This implements reference
presentation, not live tabletop geometry or Silhouette-based filtering.

Sources:

- Wiki: <https://infinitythewiki.com/Silhouette>
- PDF: Infinity N5 V5.3, printed pages 18-19

### RS-BR-GEO-002 — Rules-table distances are measured in inches

**Classification:** source-native with a source/presentation-unit consequence.

The tabletop rules define distances in inches and measure Trooper-to-Trooper
distance between the closest parts of their Silhouettes. This unit convention is
separate from how a particular upstream API serializes movement or range data.

InfinityDB must therefore retain explicit unit/source semantics when converting
Army-derived metric values for display. A bare numeric value is insufficient to
establish rules meaning; centimetre source data and inch rules presentation are
representations of a distance, not interchangeable raw fields.

The current Army source serializes those gameplay distances on a nominal metric grid where
`2.5 cm` corresponds to `1 inch`. InfinityDB uses that **2.5 cm ↔ 1 rules inch** mapping for
Army-derived values and typed maintained-rule distances so switching display units round-trips the
game value exactly. This is a game/source representation convention, not an SI physical conversion;
do not substitute `2.54 cm` when formatting these values. The Army MOV sentinel `-1/-1` represents
stationary movement and must be rendered as semantic absence (`—`) rather than converted as a
negative distance.

Sources:

- Wiki: <https://infinitythewiki.com/Distances_and_Measurements>
- PDF: Infinity N5 V5.3, printed page 21

### RS-BR-GEO-003 — Coherency is a relationship constraint around a Reference Trooper

**Classification:** source-native relationship semantics.

Coherency applies when linked Troopers act together and a rule requires them to
remain close. The applicable rule identifies a Reference Trooper, and the other
linked Troopers must remain inside that Trooper's Zone of Control. The Reference
Trooper is role/context dependent: examples include a Fireteam Team Leader and a
Peripheral's Controller.

This is useful semantic context for InfinityDB's Peripheral/controller and
Fireteam relationship models. `Controller`, `Team Leader`, and `Reference Trooper`
should not be collapsed into one identity relation: the first two can supply the
reference role for particular rules, while Coherency describes the spatial
constraint applied to that relationship.

Sources:

- Wiki: <https://infinitythewiki.com/Coherency>
- PDF: Infinity N5 V5.3, printed page 21

## Basic Rules / Rolls and profile modifiers

### RS-BR-ROLL-001 — Parenthetical profile values are scoped to the item being used

**Classification:** source-native with a parsing/presentation consequence.

A MOD or value shown in round brackets beside a Special Skill, Weapon, or piece
of Equipment applies only when that Skill, Weapon, or Equipment is being used.
It is not a permanent modification of the Trooper's base Attribute or a generic
Unit-wide statistic.

InfinityDB should therefore retain modifier/extras association with the source
Skill/Weapon/Equipment occurrence. Presentation such as Skill Modifiers must not
promote an item-local annotation into an unconditional profile Attribute.

Sources:

- Wiki: <https://infinitythewiki.com/Rolls#Modifiers_.28MOD.29>
- PDF: Infinity N5 V5.3, printed pages 23-24

### RS-BR-ROLL-002 — Modifier notation encodes multiple semantic operations

**Classification:** source-native with a curated-data consequence.

Parenthetical profile notation is not one uniform signed-number system. The
Basic Rules distinguish, among other forms:

- ordinary positive/negative MODs;
- Attribute replacement such as `PH=10`;
- weapon-value replacement such as `PS=5`;
- Burst changes such as `+1B`;
- `ReRoll`;
- Special Dice (`+1SD`);
- added Ammunition or Traits;
- Saving-Roll modifiers.

These forms affect different targets and phases and sometimes have additional
constraints. InfinityDB should preserve the raw/exact source representation and
attach rule-derived parameter semantics where needed rather than flattening all
extras into a generic numeric modifier. This aligns with the existing curated
`variantSemantics.occurrenceParameters` boundary.

Sources:

- Wiki: <https://infinitythewiki.com/Rolls#Modifiers_.28MOD.29>
- PDF: Infinity N5 V5.3, printed pages 23-24

## Game States and Glossary / State semantics

### RS-GSG-STATE-001 — States are runtime overlays, not canonical profile facts

**Classification:** source-native with an InfinityDB data-boundary consequence.

States represent positive or negative runtime conditions of Troopers or other
game elements. They are cumulative, have explicit activation and cancellation
procedures, and can modify the same Attribute cumulatively.

InfinityDB must therefore keep static Army/Profile facts separate from current
in-game State. A rules catalog may describe what a State does and which Skills,
Weapons, or Equipment interact with it, but a canonical Unit/Profile payload
must not be rewritten to reflect a temporary State. Actual active States would
belong to a future game/session layer.

Sources:

- Wiki: <https://infinitythewiki.com/States>
- PDF: Infinity N5 V5.3, printed page 157

### RS-GSG-STATE-002 — State Tokens are reminders, not the underlying State or identity

**Classification:** source-native presentation semantics.

The rules represent States using State Tokens, while Terminology defines a State
Token as a game element indicating the effect of a rule, Skill, or State as a
reminder. This is distinct from a Model, Marker, and deployable Token.

InfinityDB UI/help and any future game-state model should therefore distinguish
`state`, `state token`, `marker`, `token`, and `model` rather than treating every
tabletop indicator as one generic marker type. The underlying rules concept
should remain addressable even when its physical representation changes.

Sources:

- Wiki: <https://infinitythewiki.com/States>
- Wiki: <https://infinitythewiki.com/Terminology#State_Token>
- PDF: Infinity N5 V5.3, printed pages 157 and 173

### RS-GSG-STATE-003 — Null is a Label that classifies a finite subset of States

**Classification:** source-native with a curated-data consequence.

`Null` is a rules Label, not a separate kind of State. In N5.3 the Null States
are Dead, Disconnected, Possessed, Sepsitorized, and Unconscious. A Trooper in a
State carrying this Label does not provide an Order or Victory Points to its
player.

InfinityDB should model this as a relationship from State identities to the
`Null` Label rather than by duplicating `is_null` rules in consumers. The current
curated `null` Label is therefore a useful reusable vocabulary entry for the
State catalog.

Sources:

- Wiki: <https://infinitythewiki.com/Labels#Null>
- Wiki: <https://infinitythewiki.com/States>
- PDF: Infinity N5 V5.3, printed pages 157 and 174

### RS-GSG-STATE-004 — State effects can change effective Training, alignment, or profiles

**Classification:** source-native with an InfinityDB canonicalization consequence.

Several States demonstrate that runtime values can diverge materially from
static source data without changing canonical identity:

- Isolated can make a Trooper Irregular for a Turn and suppress its Order-Pool
  contribution while the State persists.
- Possessed changes which side treats the Trooper as Ally/Enemy and requires a
  Possessed Trooper profile overlay.
- Foxhole and Prone alter effective Silhouette/movement behavior.
- Suppressive Fire substitutes an SF Mode profile for the selected weapon.

These are runtime overlays. They must not mutate canonical Training, alignment,
Unit/Profile, or weapon-profile source facts. This reinforces the existing rule
that imported payload identity describes the source profile, while game-session
conditions would be modeled separately.

Sources:

- Wiki: <https://infinitythewiki.com/Isolated_State>
- Wiki: <https://infinitythewiki.com/Possessed_State>
- Wiki: <https://infinitythewiki.com/Foxhole_State>
- Wiki: <https://infinitythewiki.com/Prone_State>
- Wiki: <https://infinitythewiki.com/Suppressive_Fire_State>
- PDF: Infinity N5 V5.3, printed pages 161 and 168-171

### RS-GSG-STATE-005 — Similar State names can encode materially different mechanics

**Classification:** source-native with an identity consequence.

Immobilized-A and Immobilized-B are distinct State identities. IMM-A restricts
the affected Trooper to Dodge with a PH-6 MOD, while IMM-B uses Reset with a
WIP-3 MOD. Both still provide Orders. Impersonation similarly has meaningful
IMP-1 and IMP-2 levels with different interaction/reveal behavior.

State canonicalization must preserve these distinctions. The State catalog may expose
family/group relationships such as `Immobilized` or `Impersonation`,
but a normalized family name must never erase the source State/level that
controls rules behavior.

Sources:

- Wiki: <https://infinitythewiki.com/Immobilized-A_State>
- Wiki: <https://infinitythewiki.com/Immobilized-B_State>
- Wiki: <https://infinitythewiki.com/Impersonation_State>
- PDF: Infinity N5 V5.3, printed pages 164-167

### RS-GSG-STATE-005A — State cancellation is a bidirectional rules relationship

**Classification:** source-native interaction with an InfinityDB presentation consequence.

Skills such as Doctor and Engineer explicitly cancel named States under their own
requirements. InfinityDB authors that fact once as a typed `cancels-state` edge from
the Skill to the State and derives the reverse navigation on the State page. The edge says
that a cancellation path exists. Reviewed self-recovery paths such as Dodge or Reset may
also be authored as `cancels-state` edges; exact Attribute MODs, declaration conditions,
Roll outcomes, and automatic phase cancellation remain facts of the owning rules and must
not be flattened into the edge itself.

State detail pages expose those reverse links, so players can discover recovery paths without
already knowing which Skill or Equipment to search for. The current graph includes Doctor,
Engineer, Dodge, Reset, MediKit, GizmoKit, Reload, and Baggage where their owning rules define
the cancellation; eligibility, exceptions, and outcomes stay in the rule facts.

Recovery is not one generic clear-status operation. The source procedures distinguish Dodge for
Immobilized-A, Reset for Immobilized-B/Isolated/Targeted, VITA/STR recovery through Doctor/Engineer,
Command Tokens or Total Control for Possessed, and Reload/Baggage for Unloaded. Scenario-specific
routes and explicit exceptions retain their own scope; this source inventory does not assert that
every cancellation procedure is already represented by a generic graph edge.

Sources:

- Wiki: <https://infinitythewiki.com/Doctor>
- Wiki: <https://infinitythewiki.com/Engineer>
- Wiki: <https://infinitythewiki.com/States>
- PDF: Infinity N5 V5.3, printed pages 164-172

### RS-GSG-STATE-005B — State activation and behavioral effects belong in the interaction graph

**Classification:** source-native interaction with an InfinityDB presentation consequence.

A State page should expose both how the State is caused or cancelled and which player-facing
Skills it changes. These relationships should be authored only where the source rule owns
them and then projected in reverse automatically.

Targeted State is the canonical example:

- Forward Observer explicitly causes Targeted State, represented by `causes-state`.
- Reset cancels Targeted, Immobilized-B, and Isolated States, represented by `cancels-state`.
- Targeted modifies rolls for BS Attack, Discover, and Reset.
- Targeted prevents Cautious Movement and Stealth, represented by `restricts-use-of`.

The graph edge communicates the interaction category, not the complete rule. Exact values
such as Targeted's +3 and -3 MODs, Forward Observer's LoF requirement, and Reset's
State-specific MODs remain facts of the owning definitions.

Isolated State now has two deliberately distinct relations to existing N5.3
rule topics: `prevents-membership-in` → `rule:fireteam-general` and
`prevents-participation-in` → `rule:coordinated-orders`. The subject
is the *affected Trooper*, not the entire Fireteam or Order. An Isolated
Leader cancels the whole team; a non-Leader leaves without necessarily
canceling it. Existing reviewed Fireteam text renders its State references
on the dedicated Fireteams landing, while the Coordinated Orders detail
derives the reciprocal relation from the single authored Isolated edge.
The State also links both topics explicitly. Neither link grants or
computes eligibility, overrides the other rules, or indicates that a
static Unit is currently Isolated.

Sources:

- Wiki: <https://infinitythewiki.com/Targeted_State>
- Wiki: <https://infinitythewiki.com/Forward_Observer>
- Wiki: <https://infinitythewiki.com/Reset>
- Wiki: <https://infinitythewiki.com/Cautious_Movement>

### RS-GSG-STATE-005C — State prerequisites can enable another rule without making it legal by themselves

**Classification:** source-native interaction with an InfinityDB presentation consequence.

Some rules require the user to begin an Order in a particular State or presentation form.
Surprise Attack explicitly requires Marker form (including Camouflaged State) or Hidden
Deployment at the start of the Order, in addition to its Active Turn and Attack-declaration
requirements.

InfinityDB represents the State/form prerequisite with `enables-use-of` edges from reviewed
Camouflaged State and Hidden Deployment State to Surprise Attack. The reverse projection lets
players reading Surprise Attack discover those enabling States. The edge does **not** mean that
being in one of those States is sufficient by itself: the remaining requirements stay on the
Surprise Attack definition.

This is distinct from `enters-state`: Camouflage and Hidden Deployment Skills describe how their
States are entered, while `enables-use-of` describes a gameplay consequence of already being in
the State.

Sources:

- Wiki: <https://infinitythewiki.com/Camouflaged>
- Wiki: <https://infinitythewiki.com/Hidden_Deployment_State>
- Wiki: <https://infinitythewiki.com/Surprise_Attack>

### RS-GSG-STATE-005E — Dodge/Reset outcomes depend on each effect and State

**Classification:** source-native interaction; reviewed player-facing explanation (REA-014).

Dodge and Reset each roll once, but that result is evaluated against every applicable
opposing Attack or other effect separately. The same Dodge die can beat one shot yet
fail against a Mine or Template that uses a different Success Value. The N5.3 Dodge
and Bangbomb examples explicitly withhold Dodge movement when a simultaneous
Attack is not evaded, even if another Attack was. The three circumstances listed
under Dodge's -3 PH reminder produce **one shared -3** when several occur; they do
not stack with one another. Other, independent applicable MODs remain separate.

A passed Dodge does not by itself remove Engaged. Under Engaged State cancellation,
the Trooper must actually reach a valid position outside enemy Silhouette contact;
otherwise it stays Engaged and does not move. IMM-A uses its own PH -6 recovery
penalty and cancellation rule, independently of this movement requirement.

Reset's State-specific WIP penalties accumulate. IMM-B (-3) plus Isolated (-9) gives
-12; Targeted adds -3 before the standard **-12 cap**, rather than removing the
other penalties. Sixth Sense ignores ordinary negative Reset MODs (including
Targeted), but **not** the explicit IMM-B or Isolated exceptions. Successful Reset
opposes only eligible Comms Attacks / BS Attacks (Guided) targeting that Trooper;
it does not negate attacks on other targets.

These are scoped, non-executable clarifications in `facts.clarifications`, linked to
Dodge, Reset, Engaged and Bangbomb. The existing `cancels-state` and
`modifies-rolls-for` edges are retained; they are **not** unconditional rules for
arbitrating multiple attacks or cancelling States.

Sources: English N5.3 pp. 24, 79–80, 85, 111, 120, 160, 165, 168, 171;
Spanish N5.3 pp. 80–82, 113, 124, 164, 179.

REA-014 reference acceptance (2026-10-15) verified all eight connected
Dodge, Reset, Engaged, Isolated, IMM-B, Targeted, Sixth Sense and
Bangbomb cards in Chromium at 1440/390/320 px (48/48 render/navigation
checks). The authored restrictions, cumulative MOD rules, per-attack
outcomes and State relationships were unchanged; no new cancellation
engine was introduced. REA-015/026 remain separately scoped.

### RS-GSG-STATE-005F — State cancellation is source-specific, including Marker lifecycles

**Classification:** source-native interaction; reviewed player-facing explanation (REA-015).

The State reference pages now expose their individual cancellation procedures in
`facts.clarifications`, rather than using a universal "reveal the Marker" rule:

- Camouflaged and Impersonation Markers have specific permitted ARO declarations,
  delayed-reaction outcomes, and whole-Order revelation; a successful Discover
  against IMP-1 only changes it to IMP-2, while Discover against IMP-2 reveals
  the Model.
- Hidden Deployment ends on Order/ARO declaration or specified other triggers;
  an independently available Marker State may remain under the enumerated
  exceptions. Hidden Troopers are not automatically ordinary deployed Markers.
- Holoecho distinguishes cancellation of the real bearer from removal of one
  holographic duplicate; a failed starting Coherency Check removes duplicates
  immediately, unlike the normal end-of-Order replacement. HoloMask uses its
  own end-of-Order Model replacement procedure.
- Disconnected recovery depends on the cause: Controller recovery, a passed
  Coherency Check, or Engineer intervention for externally induced effects.
- Prone, Retreat!, and Suppressive Fire have distinct automatic or declared
  cancellation routes. Prone also has separate Impetuous restrictions, and the
  General Movement Rules' Berserk exception must not be silently generalized
  from the shorter Prone State paragraph.

These are non-executable player explanations. Existing typed relations do not
become unconditional state transitions; overlapping source conditions must
still be evaluated within the applicable Order and State rules.

REA-015 browser acceptance (2026-10-15) verified all ten State cards
and twelve cross-reference routes at 1440/390/320 px (66/66 checks).
The IMP-1 ARO sentence also received a grammar-only correction with
its exact reviewed-plain occurrence fingerprint refreshed; the existing
non-Trait classification remains unchanged. REA-026 is separately scoped.

Sources: English N5.3 pp. 29, 97, 157–171; Spanish N5.3 pp. 30,
96, 162–178. See the detailed per-record citations and REA-015.

### RS-GSG-STATE-005D — Self-recovery rolls are both cancellation and roll interactions

**Classification:** source-native interaction with an InfinityDB presentation consequence.

Some restrictive States provide a self-recovery Skill and modify the Roll used to escape
the State. InfinityDB should model both facts when reviewed:

- Immobilized-A allows Dodge as the exceptional declaration, applies PH -6 to that Dodge,
  and a successful Dodge cancels the State.
- Immobilized-B allows Reset as the exceptional declaration, applies WIP -3 to that Reset,
  and a successful Reset cancels the State.
- Isolated applies WIP -9 to Reset, and a successful Reset cancels the State.

The cancellation capability is represented by `cancels-state`; the State-specific Roll
interaction is represented separately by `modifies-rolls-for`. This lets a player discover
the escape route from the State page and also see, from Dodge or Reset, which States alter
that recovery Roll. Exact MOD values remain in the State facts rather than being encoded in
the graph edge.

Sources:

- Wiki: <https://infinitythewiki.com/Dodge>
- Wiki: <https://infinitythewiki.com/Reset>
- Wiki: <https://infinitythewiki.com/Immobilized-A_State>
- Wiki: <https://infinitythewiki.com/Immobilized-B_State>
- Wiki: <https://infinitythewiki.com/Isolated_State>

### RS-GSG-STATE-006 — Unloaded is item-specific runtime state

**Classification:** source-native with rules-reference and future state-model consequences.

Unloaded State is activated when the ammunition/uses of a relevant Disposable
weapon or piece of Equipment are exhausted. Its effect is that the **relevant
weapon or Equipment** can no longer be used, and cancellation/reload semantics
operate on Disposable items. This means a State associated with a Trooper/game
element can have an item-specific target rather than describing the bearer as a
whole.

A future play/session model should therefore not assume every State is a simple
boolean attached only to a Trooper ID. State instances may need affected-item or
mode context. The rules-backed catalog now exposes Unloaded State and authors one
`causes-state` edge from `Disposable (X)` so both endpoints expose the activation
path. This is reference navigation only: it does not assert that a particular
Trooper or item is currently Unloaded. `Non-Reloadable` remains a separate rule
about cancellation and is not flattened into this edge.

Sources:

- Wiki: <https://infinitythewiki.com/Unloaded_State>
- Wiki: <https://infinitythewiki.com/Traits#Disposable_.28X.29>
- PDF: Infinity N5 V5.3, printed pages 172 and 174-175

## Game States and Glossary / Terminology and Alignment

### RS-GSG-TERM-001 — Model, Marker, Token, and State Token are distinct game-element concepts

**Classification:** source-native.

Terminology defines four different representation/object concepts:

- a Model is a game element with Attributes represented by a miniature;
- a Marker is a game element with Attributes represented by a Marker under a
  Skill/Weapon/Equipment rule;
- a Token represents Deployable Equipment or a Deployable Weapon;
- a State Token is a reminder indicating the effect of a rule, Skill, or State.

InfinityDB should use these terms precisely in reference/help text and future
tabletop/session features. In particular, a visible Marker is not merely a UI
icon and a State Token does not become the canonical identity of the affected
Trooper or item.

Sources:

- Wiki: <https://infinitythewiki.com/Terminology>
- PDF: Infinity N5 V5.3, printed page 173

### RS-GSG-TERM-002 — Deployable Weapons and Equipment become independent game elements

**Classification:** source-native relationship semantics.

Terminology and the Deployable Trait establish that deployed Weapons/Equipment
can become independent battlefield game elements with their own Attributes and
can be targeted. Deployable Equipment belongs to an Army List; a Deployable
Weapon may belong to one, depending on the rule.

Current Weapon/Equipment details can expose a deployed object's defensive profile. That profile
belongs to the deployed element rather than the carrier. A dedicated deployables projection remains
in the 1.0 backlog; it must keep carrier/catalog identity and deployed-game-element identity separate.

Sources:

- Wiki: <https://infinitythewiki.com/Terminology>
- Wiki: <https://infinitythewiki.com/Traits#Deployable>
- PDF: Infinity N5 V5.3, printed pages 173-175

### RS-GSG-TERM-003 — Victory Points are runtime Cost aggregation over non-Null Troopers

**Classification:** source-native with an InfinityDB context consequence.

Victory Points are defined as the combined Cost of a player's Troopers that are
in a non-Null State. They therefore combine static list Cost with current runtime
State rather than being a static Unit/Profile value.

InfinityDB may expose Cost as imported Army-list option data, but it must not
present a simple sum of canonical Costs as current Victory Points without a
specific Army List and game-state context.

Sources:

- Wiki: <https://infinitythewiki.com/Terminology#Victory_Points>
- Wiki: <https://infinitythewiki.com/Labels#Null>
- PDF: Infinity N5 V5.3, printed pages 173-174

### RS-GSG-ALIGN-001 — Alignment is contextual and Hostile is not Neutral

**Classification:** source-native.

Alignment classifies game elements relative to the players' Army Lists: Ally
belongs to the player's side, Enemy to the opposing side, Hostile belongs to no
player but is treated as Enemy by everyone and can declare/receive Attacks, and
Neutral belongs to neither player's Army List without the additional Hostile
Enemy rule.

These terms must not be inferred from canonical faction ownership alone. Future
scenario/game-session data should carry explicit alignment semantics where rules
create Hostile or Neutral game elements, and glossary/UI text must not use
`Hostile` and `Neutral` interchangeably.

Sources:

- Wiki: <https://infinitythewiki.com/Alignment>
- PDF: Infinity N5 V5.3, printed page 173

### RS-GSG-VOC-001 — Same surface terms require scoped thesaurus concepts

**Classification:** source-native vocabulary with an InfinityDB abstraction consequence.

The rules reuse the same surface terms in distinct but related semantic roles:

- `Hackable` is both a Trooper Characteristic and a Label;
- `Hostile` is both an Alignment term and a Label;
- `Marker` is both a Terminology game-element concept and a Label;
- `Null` is a Label used to classify States and is commonly referenced through
  the derived phrase “Null State”;
- `Non-Reloadable` exists as both a Label and a Trait.

InfinityDB's embedded Game-term vocabulary therefore does not use normalized display text alone as
global identity. Canonical `term:*` records retain a semantic `facts.scope` (for example
`alignment`, `game-element`, `profile`, or `state-classification`) while Labels, Traits, States, and
other domains keep their own typed identities. This avoids accidental merges while still allowing
cross-links and aliases as those relationships are reviewed.

Sources:

- Wiki: <https://infinitythewiki.com/Unit_Profile#Trooper_Characteristics>
- Wiki: <https://infinitythewiki.com/Terminology>
- Wiki: <https://infinitythewiki.com/Alignment>
- Wiki: <https://infinitythewiki.com/Labels>
- PDF: Infinity N5 V5.3, printed pages 8 and 173-174

## Game States and Glossary / Labels and Traits

### RS-GSG-LABEL-001 — Labels are semantic selectors, not display-only badges

**Classification:** source-native and already represented by curated rules data.

Labels identify defining aspects shared by Skills, Weapons, and Equipment, and
rules may refer to a Label as a group. For example, a rule referring to Airborne
Deployment applies to all Skills carrying the AD Label, while `Hackable`,
`Movement`, `Comms Attack`, `Private Information`, and other Labels carry shared
interaction semantics.

InfinityDB should therefore preserve Label membership as structured rules data
where consumers need it. Label behavior belongs in the curated rules layer and
should not be reconstructed from names or duplicated as browser-only logic.

Sources:

- Wiki: <https://infinitythewiki.com/Labels>
- PDF: Infinity N5 V5.3, printed page 174

### RS-GSG-LABEL-002 — `FAQs` in curated labels is InfinityDB metadata, not an N5 Label

**Classification:** InfinityDB abstraction.

The N5.3 rules define 23 Labels, and all 23 are represented by name in
`data/curated/rules/n5-core-v5.3.json`. That curated vocabulary contains one
additional entry named `FAQs`, described as a category for FAQ-related rule
references. `FAQs` is not one of the source-native Labels listed by the N5.3
rules.

Consumers must therefore not present the complete curated `labels` array as if
it were a verbatim list of Infinity rules Labels. Either the project-specific
entry must remain explicitly typed/scoped as metadata, or future vocabulary
modeling should separate source Labels from project/navigation categories.

Sources:

- Wiki: <https://infinitythewiki.com/Labels>
- PDF: Infinity N5 V5.3, printed page 174
- Curated data: `data/curated/rules/n5-core-v5.3.json`

### RS-GSG-TRAIT-001 — Trait names have complete current curated identity coverage

**Classification:** source-native vocabulary with an existing curated-data mapping.

The current N5.3 Traits page defines 33 Traits. The curated N5 V5.3 rules file
contains 33 `kind: "trait"` records with matching canonical names. Current Trait
**identity/name coverage is therefore complete**.

The Army metadata `properties` field is not equivalent to that rules-native Trait
vocabulary. The reviewed snapshot includes `Comms. Attack` and `No LoF`, which are
current Labels; `CC Attack (+3)`, which is generic modifier notation; and the legacy
property spellings `Technical Weapon` / `Throwing Weapon`, whose current N5.3
semantics are represented by `BS Weapon (WIP)` / `BS Weapon (PH)`. Conversely, current
canonical Traits such as `ARM = 0`, `ARO`, `BTS = 0`, `Burst (B)`, and
`Prior Deployment` may have no Army-profile occurrence in a particular snapshot.

InfinityDB must therefore anchor the rules-backed Trait catalog in the curated current
Trait vocabulary rather than treating `metadata_weapons.properties` as its ontology.
Raw Army properties contribute usage through canonical names, curated aliases, and
parameterized prefixes. Values that resolve to Labels or generic signed
Skill/Equipment modifier notation remain source properties without acquiring a Trait
route. Unresolved source properties remain visible provisionally rather than being
discarded.

**Published-property navigation audit (2026-10-09):** The 42 distinct Army
weapon properties in the pinned `infinity.db` now resolve to actual references
rather than being assumed to be Traits. `Comms. Attack` (source abbreviation)
and `No LoF` resolve to the existing `Comms Attack` and `No LoF` Label pages;
`CC Attack (+3)` keeps its modifier but links to the `CC Attack` Label.
Cybermine's source text `State: Stunned / Immbolized-B` contains a spelling
error and two separate States. The display links to **Stunned** and
**Immobilized-B** separately, while Developer Mode preserves the raw spelling.
The typo is retained as a state alias for lookup compatibility, not as
canonical N5 terminology. This is a link/identity audit only; it does not
prove complete gameplay rules coverage or imply all curated labels are
source-native (see RS-GSG-LABEL-002).

This finding is about vocabulary/identity coverage, not full rules coverage. Complete
attachment of Traits to every relevant Weapon/Equipment/Skill and complete structured
effect relationships remain separate completeness concerns; the identity count alone
does not establish either.

Sources:

- Wiki Traits: <https://infinitythewiki.com/index.php?title=Traits&oldid=4110>
- Wiki Labels: <https://infinitythewiki.com/Labels>
- Wiki Weapon Chart: <https://infinitythewiki.com/Weapon_Chart_N5>
- PDF: Infinity N5 V5.3, printed pages 174-175
- Curated data: `data/curated/rules/n5-core-v5.3.json`

### RS-GSG-TRAIT-002 — Traits encode typed parameters and cross-domain relationships

**Classification:** source-native with a parsing/curated-data consequence.

Traits are not a uniform bag of booleans. Examples include:

- `BS Weapon (PH)` / `BS Weapon (WIP)`, which substitute the Attribute used for
  BS rules;
- `Disposable (X)`, whose X gives the available uses, and `Silent (X)`, whose
  parameter supplies the conditional Dodge MOD;
- `Direct Template (...)` / `Impact Template (...)`, which identify a template;
- `State`, which points to a Game State named by the profile;
- `Target (Attribute)`, which selects VITA or STR: a target lacking the indicated
  Attribute makes no Saving Roll because that Weapon/Equipment has no effect;
- `Suppressive Fire (SF)`, which links a weapon to Suppressive Fire State/profile
  behavior;
- `Deployable`, which changes the carrier/item relationship by creating an
  independent game element that can itself be chosen as a target.

Exhausting Disposable uses activates Unloaded. The English N5.3 definition
explicitly applies it to the exhausted item when a Trooper carries several
Disposable Weapons/Equipment; the Spanish paragraph mentions the Trooper
without that extra item distinction. This is not evidence that all of a
Trooper's other Weapons become unavailable. Non-Reloadable separately forbids
both cancellation of Unloaded and recovery of the spent uses. The current
summaries retain those clauses alongside existing Burst, shared-mode and
Special Dice exceptions; this vocabulary does not calculate charges or game state.

InfinityDB should continue using canonical Trait identities plus structured
parameter/source semantics rather than flattening Trait text or reparsing it in
each consumer. The existing `sourceIdentity.prefixes` pattern for parameterized
Traits is an appropriate foundation to extend.

Sources:

- Wiki: <https://infinitythewiki.com/Traits>
- PDF: Infinity N5 V5.3, printed pages 174-175
- Curated data: `data/curated/rules/n5-core-v5.3.json`

### RS-GSG-TRAIT-003 — Silent exposes its Dodge modifier relationship

**Classification:** source-native cross-domain gameplay relationship semantics.

`Silent (X)` applies its bracketed MOD to Face to Face Dodge Rolls when the attack is
declared inside the target's Zone of Control but outside LoF. The parameter value belongs
to the Trait occurrence, while the affected declaration is the canonical Dodge Skill.
That MOD stacks with other applicable Dodge MODs. The English N5.3 wording
expressly requires a Face to Face Dodge; Spanish N5.3 omits that express
qualifier. The English-facing reference preserves its narrower scope and
continues to disclose the unresolved
[Silent/Attribute-Immunity question](official-source-clarifications.md#src-002--silent-versus-attribute-immunity-bilingual-qualifier).
Stacking does not settle that timing/Immunity question or extend the MOD to
every reaction.

InfinityDB therefore authors `imposes-modifiers-on` from Silent (X) toward Dodge.
`rules.db` derives the inverse navigation so Dodge identifies Silent (X) as a possible
modifier without duplicating the relationship. The exact MOD value and ZoC/LoF conditions
remain on the Trait occurrence and curated Trait summary rather than on the relation edge.

Sources:

- Wiki: <https://infinitythewiki.com/index.php?title=Traits&oldid=4110#Silent_(X)>
- PDF: Infinity N5 V5.3, printed pages 174-175

### RS-GSG-TRAIT-004 — Concealed uses Camouflaged State effects without entering it

**Classification:** source-native cross-domain gameplay relationship semantics.

`Concealed` gives its bearer the effects of Camouflaged State while retaining a distinct
Silhouette 2 concealing Marker. It is not a generic transition into Camouflaged State, so
representing it with `enters-state` would misstate the rule.

InfinityDB therefore authors `uses-effects-of` from Concealed toward Camouflaged State.
`rules.db` derives the reverse navigation so the State page identifies Concealed as a
consumer of its effects without duplicating the Trait's Marker-specific behavior. The
Marker Silhouette remains on the Trait, not the relation edge.

Sources:

- Wiki: <https://infinitythewiki.com/index.php?title=Traits&oldid=4110#Concealed>
- PDF: Infinity N5 V5.3, printed pages 174-175

### RS-GSG-TRAIT-005 — Weapon Traits can enable same-named Common Skills

**Classification:** source-native cross-domain prerequisite relationship.

The Intuitive Attack and Speculative Attack Common Skills require the user to employ a BS
Weapon with the corresponding same-named Trait. Suppressive Fire likewise requires the
user to select a Weapon with the Suppressive Fire Trait. The Trait satisfies one explicit
prerequisite for declaring the Skill, but does not by itself satisfy the Skill's remaining
requirements.

InfinityDB therefore authors `enables-use-of` from each Weapon Trait toward its Common
Skill: Intuitive Attack, Speculative Attack, and Suppressive Fire. `rules.db` derives the
reverse navigation so each Skill identifies the Trait that makes the declaration available.
This is the same scoped prerequisite semantics already used for Stealth/Cautious Movement
and State/Surprise Attack interactions; it does not mean possession of the Trait makes every
declaration legal.

Sources:

- Wiki: <https://infinitythewiki.com/Intuitive_Attack>
- Wiki: <https://infinitythewiki.com/Speculative_Attack>
- Wiki: <https://infinitythewiki.com/Suppressive_Fire>
- Wiki: <https://infinitythewiki.com/Traits>

## Skills and Equipment / Module semantics

### RS-SE-SCOPE-001 — Navigation membership does not determine rules scope

**Classification:** source-native scope with an audit/provenance consequence.

The core N5 V5.3 Skills and Equipment chapter occupies printed pages 75-127 and
contains 18 Common Skills, 76 Special Skills, and 26 Equipment entries. The live
Special Skills navigation additionally links `Commlink` and `Request
Reinforcements`, but those rules belong to the Reinforcements annex rather than
the core chapter.

InfinityDB must therefore retain source scope alongside a rule identity.
Discovering a term under a wiki navigation list is not sufficient evidence that
it belongs to core N5. Annex, FAQ, ITS, and core material may cross-link through
the same live wiki.

Sources:

- Wiki: <https://infinitythewiki.com/Skills_and_Equipment_Module>
- Wiki: Reinforcements-linked `Commlink` and `Request Reinforcements` pages
- PDF: Infinity N5 V5.3, printed pages 75-127

### RS-SE-KIND-001 — Common Skills, Special Skills, and Equipment are distinct rule kinds

**Classification:** source-native with a catalog-model consequence.

Common Skills can be declared by any Trooper and do not need to appear in its
Unit Profile. Special Skills are available because the Unit Profile lists them.
Equipment is a separate kind of game object that can grant passive effects and,
in some cases, actions.

InfinityDB must not interpret the absence of a Common Skill from Army metadata as
missing Unit data. Rules-reference identity and Army-profile occurrence are
different concerns. Equipment likewise must not be coerced into the Skill domain
merely because using a piece of Equipment can declare a Skill-like action.

Sources:

- Wiki: <https://infinitythewiki.com/Skills_and_Equipment_Module>
- PDF: Infinity N5 V5.3, printed pages 76 and 119

### RS-SE-CAT-001 — Declaration category is independent of rule/catalog kind

**Classification:** source-native with a curated-data modeling consequence.

Automatic, Deployment, Basic Short, Short, Long, and ARO describe when or how an
action/rule is used. They are not synonyms for Common Skill, Special Skill, or
Equipment. One rule can also carry more than one declaration category; for
example, Sapper is both a Deployment Skill and a Long Skill.

Equipment can participate in the same action vocabulary. GizmoKit and MediKit
are Equipment whose use is a Short Skill, and Deactivator also appears as a
Short Skill in the current Orders/AROs reference.

That declaration category describes the action exposed by the Equipment; it does
not move the canonical identity into the Skill domain. InfinityDB therefore presents
the action with the same declaration-category card language used for Skills while
keeping the page, links, Army occurrence, and relation target as Equipment.

A reusable declaration-category relation therefore needs at least:

- the referenced rules/catalog domain;
- the canonical entity identity within that domain;
- one or more current declaration categories;
- source scope/version and citation.

It must not be structurally restricted to `entity == "skill"`.

Sources:

- Wiki: <https://infinitythewiki.com/Skills_and_Equipment_Module>
- PDF: Infinity N5 V5.3, printed pages 76, 111, 121, 123-124, and 191

### RS-SE-CAT-002 — Declaration categories are reconciled against N5 V5.3

**Classification:** resolved InfinityDB curated-data correctness requirement.

The tracked `skillTypes` vocabulary defines the six current categories: Automatic,
Deployment, Basic Short, Short, Long, and ARO. Generic `declaration-category` records use
`facts.typeId` to resolve that vocabulary, so the same typed classification can apply to Skills
and Equipment without changing their catalog identity.

The 2026-09-23 reconciliation corrected the audited mismatches: BS Attack, CC Attack,
Dodge, and Forward Observer are Short Skill / ARO; Doctor and Engineer are Short Skill;
Cyberplug and Paramedic are Automatic; Parachutist and Triangulated Fire are Long Skill;
and Berserk uses Long Skill rather than the obsolete `Entire Order` label. Deactivator,
GizmoKit, and MediKit are represented as Equipment-domain Short Skill actions rather
than pseudo-Skills.

`Regular` requires a different interpretation. The rules classify
Regular/Irregular as Training, but Army-derived data also exposes `Regular`
through a skill-like source structure. That source representation is valid
provenance and may be retained for compatibility; it must not be treated as
evidence that the rules-domain concept itself is a Skill. InfinityDB can preserve
the Army occurrence while classifying/presenting the semantic concept as
Training.

This distinction is now implemented using reviewed `training:regular` and
`training:irregular` records whose typed `facts.orderType` matches source
loadout Order-generation entries. They are presented per loadout with core
N5.3 citations. Tactical and Lieutenant Orders remain separate facts, and no
rule-engine or temporary Isolated/Loss-of-Lieutenant state is inferred.

Multi-category Skill classification is intrinsic to full Skill definitions through ordered
`facts.typeIds`. Browser/API composition therefore exposes all categories for rules-native Skills
as well as Army-linked Skills. Linked `declaration-category` records remain only as the
partial-classification path for Army Skills without a full definition and for Equipment. The
current typed relation vocabulary also distinguishes modification of another rule's use, State-entry
prohibition and triggers, and explicit Equipment grants such as Paramedic providing MediKit rather
than treating those interactions as generic related-item links.

Sources:

- PDF: Infinity N5 V5.3, printed pages 76, 77-85, 86-118, 121, 123-124, and 191
- Curated data: `data/curated/rules/n5-core-v5.3.json`
- Validation/query ownership: `src/infinity_db/curated.py` and
  `src/infinity_db/rules_database.py`

### RS-SE-MOD-001 — MOD notation encodes direction, target, timing, and operation

**Classification:** source-native with a parsing/presentation consequence.

The Skills and Equipment module makes parenthetical MOD semantics more specific
than a generic signed number:

- positive MODs apply to the user;
- negative MODs apply to enemies, with different timing for Automatic versus
  declared Skills/Weapons/Equipment;
- Burst MODs normally apply only in the Active Turn;
- `ReRoll` changes dice handling rather than an Attribute;
- `+1SD` adds/selects a die without increasing Burst;
- `Attribute=value` and `PS=value` replace the relevant value;
- ammunition, Trait, Saving-Roll, and other annotations modify different parts of
  resolution.

These rules refine `RS-BR-ROLL-001/002`. InfinityDB should preserve the exact
source annotation and use typed parameter semantics for interpretation. A value
such as `-3` is insufficient without the owning rule and semantic target.

The current curated model represents the reviewed exact-source Attribute-replacement subset
explicitly: Army Skill IDs 278 (`BS=12`) and 279 (`BS=11`) are typed variants of BS Attack,
and ID 274 (`CC=21`) is a typed variant of CC Attack. Their structured
`source_variant` metadata carries `kind: attribute-replacement`, the target
Attribute, and the replacement value. No runtime display-name parsing is used; PH
replacement forms and the remaining MOD/reroll/Special Dice annotations stay opaque
until reviewed separately.

Sources:

- Wiki: <https://infinitythewiki.com/Skills_and_Equipment_Module#Modifiers_Explained_.28MODs.29>
- PDF: Infinity N5 V5.3, printed page 75

### RS-SE-LEVEL-001 — Levels are not generic parameters, and `Total` is a selector

**Classification:** source-native with an identity/presentation consequence.

For a Special Skill or piece of Equipment with actual Levels, a Trooper may use
only the listed Level; Levels are not cumulative. `Total` instead permits the
player to select the applicable Level for each Order or ARO.

This concept must remain distinct from parenthetical variants or parameters such
as `Mimetism (-3)`, `Immunity (POS)`, or `Forward Deployment (+4")`. Application
identity may group source records into a rule family, but the exact Level/variant
attached to the profile occurrence determines which rules apply.

The existing canonical grouping of Martial Arts L1-L5 and Strategos L1-L2 is
therefore compatible with the rules only while the source Level remains
preserved and presentable.

The current curated model types Martial Arts source IDs 19-23 as Levels 1-5 and Strategos
source IDs 69-70 as Levels 1-2. The application keeps the
family browsing identity while exposing the exact Level as `source_variant` metadata on
the matching source occurrence; no `L<number>` runtime name parsing is used.

Sources:

- Wiki: <https://infinitythewiki.com/Skills_and_Equipment_Module#Levels.2C_Labels_and_Traits>
- PDF: Infinity N5 V5.3, printed page 76
- Identity configuration: `config/identity/source-identities.json`

### RS-SE-NFB-001 — NFB is a cross-domain compatibility constraint

**Classification:** source-native.

Negative Feedback (NFB) is not simply descriptive metadata. Use of a Special
Skill, Equipment item, Hacking Program, or other relevant rule carrying NFB is
incompatible with other NFB rules as specified by the Label/Trait interaction.

InfinityDB should model NFB as semantic rules metadata where compatibility
guidance is exposed. It should not infer compatibility merely because two effects
belong to different catalog domains.

Sources:

- Wiki: <https://infinitythewiki.com/Skills_and_Equipment_Module#Levels.2C_Labels_and_Traits>
- PDF: Infinity N5 V5.3, printed page 76

### RS-SE-RULE-001 — Requirements, Effects, Restrictions, Labels, and applicability are separate facts

**Classification:** source-native with a curated-reference consequence.

Skill and Equipment rules repeatedly separate declaration category, Labels,
Optional/Obligatory applicability, Requirements, Effects, and Restrictions.
These fields answer different questions and can change independently.

The existing direction of keeping concise structured rule facts in `rules.db` is
therefore preferable to flattening a rule into one prose summary. In particular,
`Optional` and `Obligatory` describe whether an available rule is applied, while
Requirements determine whether an attempted use is valid and Restrictions limit
otherwise permitted behavior.

Sources:

- Wiki: <https://infinitythewiki.com/Skills_and_Equipment_Module>
- PDF: Infinity N5 V5.3, printed pages 75-127

## Skills and Equipment / Profile and relationship semantics

### RS-SE-PROFILE-001 — Alternate Unit Profiles can be rule-driven states of one Trooper

**Classification:** source-native with a canonicalization consequence.

Some Skills and Equipment explicitly switch a Trooper between different Unit
Profiles instead of describing separate canonical Troopers. Transmutation uses a
rule/trigger to move to another profile. AI Motorcycle similarly has Mounted and
Dismounted profiles, with different weapon sets and representation behavior.

Canonicalization must therefore distinguish:

- logical Trooper/Unit identity;
- available profile variants;
- the rule-driven transition between those variants;
- the currently active profile in a game/session.

Two differing profiles under such a rule are meaningful alternatives, not
duplicate source rows to collapse simply because they share a Unit identity.

Sources:

- Wiki: <https://infinitythewiki.com/Seed-Embryo> (Transmutation)
- Wiki: <https://infinitythewiki.com/AI_Motorcycle>
- PDF: Infinity N5 V5.3, printed pages 117 and 119

### RS-SE-MIMETISM-001 — Mimetism exposes its affected declarations

**Classification:** source-native cross-rule gameplay relationship semantics.

Mimetism imposes its listed negative MOD on enemy BS Attacks that require LoF and on
Discover attempts against the user. Those are direct rule-to-rule interactions, not
profile eligibility or derived Unit capabilities.

InfinityDB therefore authors `imposes-modifiers-on` from Mimetism toward BS Attack and
Discover. `rules.db` derives the inverse navigation so those declaration pages identify
Mimetism as a possible modifier without duplicating the relationship. The actual MOD
value and LoF/target conditions remain in Mimetism's facts and the Unit Profile.

Sources:

- Wiki: <https://infinitythewiki.com/index.php?title=Mimetism&oldid=3102>
- Wiki: <https://infinitythewiki.com/Skills_and_Equipment_Module>

### RS-SE-MSV-001 — Multispectral Visor reduces Mimetism MODs

**Classification:** source-native cross-domain gameplay relationship semantics.

Mimetism imposes its listed negative MOD on enemy BS Attacks requiring LoF and on
Discover attempts against the user. Every Multispectral Visor Level changes that
Mimetism interaction: Level 1 reduces Mimetism (-3) to 0 and Mimetism (-6) to -3,
while Levels 2 and 3 reduce Mimetism MODs to 0. The exact Visor Level still owns
its more detailed visibility, Smoke, Discover, Surprise Attack, and Camouflaged
Marker effects.

InfinityDB therefore models the family-level interaction as one authored
`reduces-modifiers-from` edge from Multispectral Visor to Mimetism. This edge is
valid for every Level without pretending that all Levels have identical effects.
`rules.db` derives the inverse navigation, allowing a player reading Mimetism to
discover that Multispectral Visor reduces its MODs even though Mimetism's own rule
text does not need to maintain a reciprocal list. Level-specific detail remains in
the Multispectral Visor rule facts rather than being duplicated onto the relation.

Sources:

- Wiki: <https://infinitythewiki.com/index.php?title=Mimetism&oldid=3102>
- Wiki: <https://infinitythewiki.com/index.php?title=Multispectral_Visor&oldid=4111>

### RS-SE-COUNTER-001 — Counter-rules are authored once and navigated from both endpoints

**Classification:** source-native cross-rule gameplay relationship semantics.

Stealth explicitly becomes ineffective against Troopers with Sixth Sense or Combat
Instinct. Combat Instinct also ignores Surprise Attack MODs imposed by attackers. These
are direct gameplay interactions between otherwise independent Skill identities, and a
player reading the affected Skill benefits from knowing which other rules counter it.

InfinityDB therefore authors `negates-effects-of` from Sixth Sense and Combat Instinct
toward Stealth, and `ignores-modifiers-from` from Combat Instinct toward Surprise Attack.
`rules.db` derives the inverse navigation so Stealth lists both counters and Surprise
Attack identifies Combat Instinct without maintaining reciprocal curated rows. The edge
expresses only the documented interaction; activation requirements, exceptions, and the
rest of each Skill remain in that Skill's own facts.

**Scoped ARO eligibility (N5.3 pp. 20, 88, 111-112):** Stealth's
suppression of certain outside-LoF AROs does not apply to Troopers
with Combat Instinct or Sixth Sense. This restores otherwise eligible
reactions, such as those triggered inside Zone of Control, but does
not remove the reacting Skill's requirements. Combat Instinct also
ignores Surprise Attack MODs; it does not grant an outside-LoF
attack reaction or a 360-degree LoF arc. Sixth Sense separately grants
an outside-LoF/360-degree-LoF response **only to Attacks directed
at the user**. An enemy's movement without an Attack does not
activate that permission. These are distinct rules, not a general
ARO or LoF grant. Existing inverse relation navigation remains
unchanged; the distinctions are explained in each counter-Skill.

Sources:

- Wiki: <https://infinitythewiki.com/index.php?title=Stealth&oldid=3914>
- Wiki: <https://infinitythewiki.com/index.php?title=Sixth_Sense&oldid=3901>
- Wiki: <https://infinitythewiki.com/index.php?title=Combat_Instinct&oldid=3135>
- Wiki: <https://infinitythewiki.com/index.php?title=Surprise_Attack&oldid=3943>

### RS-SE-STEALTH-001 — Stealth enables a scoped Cautious Movement exception

**Classification:** source-native cross-rule gameplay relationship semantics.

Cautious Movement normally generates AROs when it begins or ends inside an enemy Model or
Marker's Zone of Control, and Hackable Models must also remain outside enemy Hacking Areas.
Stealth explicitly changes that interaction: its user may declare Cautious Movement inside
those enemy Zones of Control and Hacking Areas, while the rest of the Cautious Movement and
Stealth requirements still apply.

InfinityDB represents that documented exception with an `enables-use-of` edge from Stealth
to Cautious Movement. The edge does not claim that Stealth makes every Cautious Movement
legal or suppresses every ARO condition; it exposes the specific enabling relationship while
leaving geometry, LoF, Active-Turn, Hackable, and other conditions in the owning rule facts.
`rules.db` derives the reverse navigation so Cautious Movement can identify Stealth as a
rule that expands where it may be used.

**REA-016 acceptance:** Stealth does not suppress valid Deployable
triggering (for example, a Mine whose own Trigger Area and Template
requirements are met). In a mixed activation, another Trooper can
generate an ARO aimed at the Stealth user, but it becomes Idle unless
that user declares a Skill permitting the reaction. Optional Stealth
must be announced even when used by a Marker. These are distinct
procedures, not universal ARO-generation or Marker-reveal edges.
The maintained examples cite N5.3 EN p. 112 / ES p. 114 and FAQ v0.1
EN/ES p. 2; 39/39 desktop/mobile browser checks passed on 2026-10-15.
The broken generic `weapon:mines` catalog route is separately tracked
for the 1.0 cross-surface reference gate.

Sources:

- Wiki: <https://infinitythewiki.com/Stealth>
- Wiki: <https://infinitythewiki.com/Cautious_Movement>

### RS-SE-SENSOR-001 — Sensor is a multi-edge interaction hub

**Classification:** source-native cross-rule and cross-state gameplay relationship semantics.

Sensor is classified as a Short Skill in N5.3, not as a Basic Short Skill or ARO.
InfinityDB therefore assigns only the `short-skill` declaration category to both the full
Skill definition and its Army-linked fallback classification.

Sensor interacts with several independent rules at once. Its Sensor Roll ignores Mimetism
MODs, can Discover enemies in Camouflaged or Hidden Deployment State inside the user's
Zone of Control, restricts enemies with Camouflage from regaining Camouflaged State in
that Zone of Control, and grants +6 WIP to Discover against Camouflage Markers. These are
not aliases or family relationships; they are separate gameplay interactions that players
benefit from discovering from either endpoint.

InfinityDB therefore authors Sensor's edges once: `ignores-modifiers-from` toward
Mimetism, `modifies-rolls-for` toward Discover, `restricts-use-of` toward Camouflage, and
`reveals-state` toward Camouflaged State and Hidden Deployment State. Hidden Deployment
Skill separately authors `enters-state` toward Hidden Deployment State. `rules.db` derives
the inverse navigation so the affected Skill/State pages identify Sensor automatically.
The exact +6 value, Zone of Control restriction, and other conditions remain in Sensor's
rule facts rather than being duplicated into the relation edge.

Sources:

- Wiki: <https://infinitythewiki.com/index.php?title=Sensor&oldid=3274>
- Wiki: <https://infinitythewiki.com/index.php?title=Hidden_Deployment&oldid=3084>
- Wiki: <https://infinitythewiki.com/index.php?title=Hidden_Deployment_State&oldid=3835>

### RS-GSG-TRAIT-006 — Deployable and Peripheral (Ancillary) enable Place Deployable

**Classification:** source-native cross-domain prerequisite relationship.

Place Deployable requires the user to have a Weapon or piece of Equipment with the
Deployable Label, or to have a Peripheral (Ancillary). The Peripheral rules likewise state
that a Controller deploys an undeployed Peripheral (Ancillary) by performing Place
Deployable. Each endpoint therefore satisfies one explicit prerequisite for the Common
Skill without making every declaration automatically legal.

InfinityDB authors `enables-use-of` from Deployable and Peripheral (Ancillary) toward Place
Deployable. `rules.db` derives the reverse navigation so the Common Skill exposes both ways
it can become available. Reactive-Turn LoF, placement geometry, Camouflage-Marker
restrictions, and the Perimeter placement exception remain facts of the owning rules rather
than being flattened into these edges.

Sources:

- Wiki: <https://infinitythewiki.com/Place_Deployable>
- Wiki: <https://infinitythewiki.com/Peripheral>
- Wiki: <https://infinitythewiki.com/Traits#Deployable>

### RS-GSG-TRAIT-007 — BS Weapon Attribute substitution is a BS Attack roll interaction

**Classification:** source-native cross-domain gameplay relationship semantics.

`BS Weapon (PH)` and `BS Weapon (WIP)` are still BS Weapons, but they replace the
Attribute used for their BS Attacks. Rules and MODs that normally affect BS instead affect
PH or WIP for the corresponding weapon. InfinityDB therefore authors
`modifies-rolls-for` from each Trait to the canonical BS Attack Skill; the exact replacement
Attribute remains part of the Trait definition rather than being encoded in the edge.

The BS Weapon (WIP) summary excludes the named BS Attack (Shock) and BS Attack
(Guided) Skills, not ordinary BS Attack or a profile's Shock Ammunition.
The player-facing Clarifications distinguish: Flash Pulse as an ordinary BS
Attack with WIP substituted for BS; the named Shock Skill versus a weapon's
ammunition; and Guided's prohibition even when the enemy is Targeted and
Guided would otherwise waive LoF. Exact attack variants still lack separate
canonical record identities, so typed restriction edges remain in the future
interaction ledger. Do not flatten these into restrictions on ordinary BS Attack.
(REA-005 reference acceptance, 2026-10-14.)

Sources:

- Wiki: <https://infinitythewiki.com/Traits#BS_Weapon_.28PH.29>
- Wiki: <https://infinitythewiki.com/Traits#BS_Weapon_.28WIP.29>
- Wiki: <https://infinitythewiki.com/BS_Attack#Guided_Mode>
- PDF: Infinity N5 V5.3 English pp. 39/175; Spanish p. 39

### RS-GSG-TRAIT-008 — CC and Non-Reloadable expose direct Skill relationships

**Classification:** source-native cross-domain gameplay relationship semantics.

The `CC` Trait identifies a weapon that can be used when making CC Attacks. InfinityDB
models that explicit capability as `enables-use-of` toward CC Attack, using the same scoped
prerequisite semantics as other Trait-to-Skill edges: the relation does not satisfy the
remaining declaration requirements by itself.

`Non-Reloadable` explicitly prevents eligible Disposable uses from being recovered and
prevents Unloaded State from being cancelled through Reload. InfinityDB therefore authors
`restricts-use-of` toward Reload. The edge is deliberately Skill-facing rather than a generic
State restriction: Unloaded State remains the condition that Reload would otherwise cancel.

Sources:

- Wiki: <https://infinitythewiki.com/Traits#CC>
- Wiki: <https://infinitythewiki.com/Traits#Non-Reloadable>
- Wiki: <https://infinitythewiki.com/Reload>
- PDF: Infinity N5 V5.3, printed pages 174-175

### RS-GSG-TRAIT-009 — Conditional Trait interactions must not be over-generalized

**Classification:** source-native semantics with an interaction-modeling consequence.

Several reviewed Traits have real cross-rule interactions that the current graph cannot yet
represent without losing important conditions. The long-lived interaction ledger therefore
retains them explicitly instead of creating broader current edges:

- BioWeapon applies the combined effects of DA and Shock Special Ammunition, pending the
  canonical Ammunition domain;
- Double Shot has a specific interaction with Disposable (2) that consumes both remaining
  uses and results in Unloaded State;
- Indiscriminate bypasses the normal restriction created by Camouflage and Hiding Markers in
  its Area of Effect; and
- Continuous Damage repeats Saving Rolls after a failed ordinary hit save until success or
  Dead State. Its additional Critical Saving Roll is separate: a failure can inflict an ordinary
  Wound but does not trigger additional rolls. Applicable Immunity (Trait) or a matching
  non-Comms Immunity (ARM)/(BTS) can suppress the repeated-roll Trait effect without
  automatically removing the ordinary hit or Critical-added Saving Roll; only Immunity
  (Critical) removes the extra Critical roll. Two player-facing examples now distinguish
  these outcomes (REA-004). The indirect Dead outcome is not an unconditional
  `causes-state` edge.

This is the same fail-closed policy used elsewhere in the rules graph: keep exact behavior in
the owning definition and preserve unresolved relationships in the future queue until both
target identity and relation semantics are precise enough.

Sources:

- Wiki: <https://infinitythewiki.com/Traits>
- PDF: Infinity N5 V5.3, printed pages 174-175

### RS-GSG-STATE-007 — Broad State interactions stay fail-closed until generic targets exist

**Classification:** source-native cross-domain semantics with an interaction-modeling consequence.

Several reviewed States interact with broad game concepts rather than one specific Skill or
Equipment identity. Stunned prevents every Attack declaration and applies a -3 MOD to every
Roll except Saving Rolls. Disconnected is activated by Controller/Peripheral conditions, including
Isolated and Null States, where the participant role is essential. Unconscious automatically puts
eligible Troopers into Prone State and cancels that Prone State when Unconscious is cancelled.

InfinityDB therefore does not approximate these rules with incomplete BS Attack / CC Attack or
unconditional State-to-State edges. The interaction ledger retains Stunned toward generic Attack
declaration and Roll abstractions, Unconscious toward Prone State, and the role-conditional
Isolated / Null-State activation of Disconnected until the missing targets or participant-role
semantics are canonical. Unloaded needs no new outbound edge: Disposable already causes the State,
while Reload and Baggage cancel it and Non-Reloadable restricts that recovery path.

Sources:

- Wiki: <https://infinitythewiki.com/Stunned_State>
- Wiki: <https://infinitythewiki.com/Disconnected_State>
- Wiki: <https://infinitythewiki.com/Unconscious_State>
- Wiki: <https://infinitythewiki.com/Unloaded_State>

### RS-GSG-WEAPON-001 — Armed Turret composes existing rule identities

**Classification:** source-native cross-domain gameplay relationship semantics.

Armed Turret explicitly has Disposable (1), Deployable, Non-Reloadable, and Perimeter; its profile
also has 360º Visor and Total Reaction, and the weapon reacts by declaring BS Attack or CC Attack
under its own targeting conditions. These are existing rule dependencies rather than duplicated
copies of those rules.

InfinityDB therefore authors `uses-effects-of` from Armed Turret to the four canonical Trait
families, 360º Visor, and Total Reaction, plus `enables-use-of` toward BS Attack and CC Attack.
The exact Disposable value and all trigger/target conditions remain owned by the Armed Turret
source rule; the Total Reaction edge reuses the canonical reviewed Skill rather than duplicating
its Burst/ARO behavior.

Source:

- Wiki: <https://infinitythewiki.com/Armed_Turret>

### RS-GSG-WEAPON-002 — Armed Turret E/Mitter Saving Roll disagreement

**Classification:** confirmed cross-source discrepancy, unresolved precedence;
not a new Ammunition rule.

The imported Army `Armed Turret` source weapon 226, mode `E/Mitter`,
lists E/M, BTS/2 and **one** Saving Roll. All six locally preserved Army
snapshots dated 2026-09-10 through 2026-09-29 agree. The separate Army
`E/Mitter` source weapon 25 lists **two** BTS/2 Saving Rolls. The English
N5.3 Weapon Chart (p. 186), Spanish N5.3 chart (p. 195), corresponding
captured Wiki charts, and canonical E/M Ammunition all specify two.
The Armed Turret rule (N5.3 p. 70) identifies the BS Weapon by name but
does not give a special Saving Roll count. Reviewed English/Spanish N5
FAQ v0.1 texts contain no turret/E/Mitter exception.

InfinityDB retains the imported Army mode's **one** roll without
inferring a turret-specific E/M exception or a correction to two.
The Armed Turret reference preserves the underlying gameplay summary,
with the conflicting values and cross-links to E/Mitter and E/M
Ammunition in `facts.sourceNotes`, next to but independent of REA-037's
S1/S2 Silhouette note. This is *source disclosure*, not a judgement
that the imported one-roll count is official or intentional. A scoped
Corvus Belli clarification remains the only way to settle the conflict.
See REA-045 in `docs/rules-explanation-audit-1.0.md`.

Sources: N5.3 English pp. 70, 186; Spanish p. 195; captured official Army
metadata from 2026-09-10 through 2026-09-29; English Wiki capture
`WIKI-en 20261116-075926` (Weapon Chart, Armed Turret, E/M Ammunition);
Spanish Wiki capture `WIKI-es 20261116-092640` (Tabla de Armas);
English/Spanish N5 FAQ v0.1.

### RS-SE-ROLL-001 — Skill-to-Skill roll effects use `modifies-rolls-for`

**Classification:** source-native cross-rule gameplay relationship semantics.

Some Automatic Special Skills directly change the Roll or MOD processing of a named Common
Skill without enabling that Common Skill or replacing its declaration. In the reviewed N5.3
set, Martial Arts supplies Attack/Opponent/Burst MODs when CC Attack is declared, Marksmanship
changes which negative BS MODs are applied when BS Attack is declared, and Sixth Sense removes
most negative MODs from Dodge and Reset.

InfinityDB therefore authors `modifies-rolls-for` from Martial Arts to CC Attack, from
Marksmanship to BS Attack, and from Sixth Sense to Dodge and Reset. Exact Level values, Cover/
Nanoscreen scope, and Sixth Sense exceptions remain in the owning Skill facts rather than the
graph edges. `rules.db` derives the inverse navigation so each affected Common Skill identifies
the Special Skills that can change its Roll.

Super-Jump is intentionally not included in this relation family. It transforms how Jump is
declared and executed rather than modifying a Roll, and the current relation vocabulary does not
express that transformation precisely. Do not substitute `enables-use-of` merely because
Super-Jump permits a Short-Skill form of Jump; Jump is already usable without Super-Jump.

Sources:

- Wiki: <https://infinitythewiki.com/Martial_Arts>
- Wiki: <https://infinitythewiki.com/Marksmanship>
- Wiki: <https://infinitythewiki.com/Sixth_Sense>
- Wiki: <https://infinitythewiki.com/Super-Jump>

### RS-SE-ROLL-002 — Common Skills can expose downstream roll interactions

**Classification:** source-native cross-rule gameplay relationship semantics.

Some Common Skills do not merely carry a source label; their own effects explicitly change
how another reviewed Skill is rolled or which reviewed modifier source applies. Look Out!
allows alerted Troopers to make Dodge Rolls at PH-3 in the same Order. Speculative Attack
explicitly applies its own -6 MOD and Range MODs while excluding other negative MODs such as
Mimetism.

InfinityDB therefore authors `modifies-rolls-for` from Look Out to Dodge and
`ignores-modifiers-from` from Speculative Attack to Mimetism. `rules.db` derives inverse
navigation so Dodge and Mimetism expose those interactions without reciprocal curated rows.
The exact PH-3 and Speculative Attack -6 values remain in the owning Skill facts.

**Discover is a Basic Short Skill/ARO with target-specific limits
(N5.3 p. 77):** The declaring Trooper must have LoF to the
target Marker and cannot declare Discover twice against the
same target in one Order. On a failed Roll, that Trooper may
not retry the same Marker until the next Player Turn; another
Trooper may still try it, and the original Trooper may target
a different Marker. A revealed Trooper later re-entering
Camouflaged or Impersonation Marker State counts as a new Marker.
Discover + Attack is legal because Discover is a Basic Short
Skill. If the Camouflaged target reveals itself by declaring
an ARO, no Discover Roll is needed before resolving the
declared Attack; otherwise Discover must succeed first.
These are target-specific declaration and resolution rules,
not a general exception to LoF or ARO entitlement.

**Look Out! is a scoped allied ARO permission (N5.3 p. 81):**
The reacting user needs LoF to the active enemy. After
Look Out! is declared, the Reactive Player selects other
allied Troopers for Dodge (PH-3) in that same Order. Those
Troopers count as declaring an ARO even if the enemy is
outside their own LoF and ZoC, provided they have not
already declared another ARO. The roll is unopposed unless
an incoming Attack can be opposed by a Face to Face Dodge.
Successful alerted Troopers can adjust facing without
displacement. This is not a general permission for other
ARO Skills; the existing Dodge-modifier relation stays scoped.

The BS Attack labels on Intuitive Attack and Speculative Attack remain source-native labels,
not graph edges: the current relation vocabulary describes gameplay effects between records,
not an `is-a` or label-membership relationship.

Sources:

- Wiki: <https://infinitythewiki.com/Look_Out>
- Wiki: <https://infinitythewiki.com/Speculative_Attack>

### RS-SE-MARKSMANSHIP-001 — Marksmanship and MSV have explicit counter-interactions

**Classification:** source-native cross-rule gameplay relationship semantics.

Marksmanship ignores negative BS MODs from Partial Cover and Nanoscreen when used with
a BS Attack. The current Marksmanship and Multispectral Visor rules also explicitly call
out the same counter-elements: Albedo, Reflective effects, and White Noise Zones. Albedo
and Reflective are directly representable as Equipment/Trait relationships. White Noise
is now a first-class Hacking Program, but the counter-interaction still depends on a
temporary White Noise Zone and Line-of-Fire context that the current generic relation
vocabulary cannot represent without flattening an important condition.

InfinityDB therefore authors `imposes-modifiers-on` from Albedo to Marksmanship and
Multispectral Visor because Albedo applies its listed negative Attribute MOD when those
users make the specified attacks or Discover attempts against the bearer. Reflective
authors `applies-effects-to` toward the same two endpoints because the Trait explicitly
extends the owning item's effects to them. `rules.db` derives the inverse navigation so
Marksmanship and MSV identify both counters without maintaining reciprocal curated rows.
Exact conditions and MOD values remain in the owning rule facts.

Sources:

- Wiki: <https://infinitythewiki.com/index.php?title=Marksmanship&oldid=3812>
- Wiki: <https://infinitythewiki.com/index.php?title=Albedo&oldid=3163>
- Wiki: <https://infinitythewiki.com/index.php?title=Traits&oldid=4110>

### RS-SE-NBW-001 — Natural Born Warrior ignores opposing negative CC MODs

**Classification:** source-native cross-rule gameplay relationship semantics.

Natural Born Warrior applies when its user is the target of a CC Attack and also declares
a CC Attack. In the resulting CC Face to Face Roll, the user ignores all negative MODs
imposed by the opposing Trooper. The current N5.3 example explicitly demonstrates this
against Surprise Attack, Martial Arts, CC Attack (-3), and a PARA CC Weapon modifier.

InfinityDB models the two already-reviewed catalog endpoints as
`ignores-modifiers-from` edges from Natural Born Warrior to Martial Arts and Surprise
Attack. `rules.db` derives the reverse navigation so those Skill pages identify Natural
Born Warrior as a counter. Generic signed CC Attack parameters and weapon/ammunition MODs
remain outside this edge set until their own parameter semantics are reviewed; the graph
must not imply that Natural Born Warrior universally disables either Skill outside the
CC Face to Face requirements recorded on the owning rule.

Sources:

- PDF: Infinity N5 V5.3, printed page 101
- Wiki: <https://infinitythewiki.com/index.php?title=Natural_Born_Warrior&oldid=3109>

### RS-SE-COVER-001 — No Cover takes precedence over Limited Cover

**Classification:** source-native cross-rule gameplay relationship semantics.

Limited Cover removes the -3 BS MOD normally granted by Partial Cover. No Cover is the
more severe restriction: a Trooper with No Cover cannot benefit from any Partial Cover
MODs, and the current N5.3 rules explicitly state that No Cover still applies when the
Trooper also gains Limited Cover from another rule or Skill.

InfinityDB therefore authors one `overrides-effects-of` edge from No Cover to Limited
Cover. `rules.db` derives the inverse navigation so the Limited Cover page identifies
No Cover as the overriding rule. This edge describes precedence only; it must not be
rendered as if Limited Cover were globally disabled in situations where No Cover does not
apply.

Sources:

- Wiki: <https://infinitythewiki.com/index.php?title=No_Cover&oldid=3969>
- Wiki: <https://infinitythewiki.com/index.php?title=Limited_Cover&oldid=3970>

### RS-SE-EQUIP-001 — Cube/Cube 2.0 are Equipment encoded by profile symbols

**Classification:** source-native with a presentation-encoding consequence.

The Skills and Equipment chapter defines Cube and Cube 2.0 as Automatic
Equipment. Infinity Army Unit Profiles do not list them alongside the textual
Equipment entries; their presence is encoded only through the dedicated Cube or
Cube 2.0 profile symbol.

That symbol is therefore an Army presentation/source occurrence of the canonical
Equipment concept, not evidence of a competing Army classification. InfinityDB
preserves the exact source-symbol occurrence and resolves it through the maintained
`equipment-presentation-encodings.json` map to the canonical Cube/Cube 2.0 Equipment
identity. The Equipment catalog, detail usage, Unit API references, and Equipment filter
consume that mapping without inventing a textual Army Equipment row or treating the
symbol's asset grouping as a rules taxonomy. The rules-enrichment coverage audit
must enumerate this same public Equipment catalog, including encoded Cube/Cube 2.0
and curated-only Equipment such as Firewall. Auditing only the raw Army Equipment
rows incorrectly reports valid canonical Sepsitor-to-Cube relationships as
unresolved; this is a source-to-browser coverage obligation, not a new rule.

Sources:

- Wiki: <https://infinitythewiki.com/Cube>
- PDF: Infinity N5 V5.3, printed page 121

### RS-SE-VARIANT-001 — Canonical equipment families do not erase exact source variants

**Classification:** source-native semantics with an InfinityDB identity consequence.

Some Equipment concepts have named variants whose rules differ. Hacking Device
types grant different program sets. TinBot source variants grant different
Equipment, Skills, or MODs. Firewall values also encode specific interaction
parameters.

InfinityDB may group such source records under a canonical application identity
for browsing, but the exact source variant remains contextual player-relevant
information. Family identity alone is insufficient to determine the applicable
rules.

This supports the current application/catalog policy of retaining
`application_catalog_sources` and source labels alongside canonical identities.

The current curated model preserves this distinction for the TinBot identity group.
The Firewall, Neurocinetics, Albedo, Discover, ECM Guided, and Repeater source records
are typed `named` exact-source variants of the TinBot family. Their Army occurrence
extras remain separate source data: the exact `Firewall`, `Discover` and
`ECM Guided` source parameters are now reviewed without making their
parenthetical modifiers part of the named variant identities. Other variants
remain independently scoped. The unqualified TinBot source record remains represented by the family
rule because it carries no additional named advantage.

Sources:

- Wiki: <https://infinitythewiki.com/Hacking_Device>
- Wiki: <https://infinitythewiki.com/TinBot>
- Wiki: <https://infinitythewiki.com/Firewall>
- PDF: Infinity N5 V5.3, printed pages 123 and 127
- Identity configuration: `config/identity/source-identities.json`

### RS-SE-RECOVERY-001 — VITA/STR recovery domains have explicit rule exceptions

**Classification:** source-native cross-domain relationship semantics.

The normal recovery split aligns Doctor/MediKit with VITA-bearing targets and
Engineer/GizmoKit with STR-bearing targets. The Skills and Equipment rules also
define exceptions rather than making that split an immutable type rule:
Technorganic can allow either recovery route while the Trooper is Unconscious,
regardless of whether the profile uses VITA or STR.

The current graph keeps Doctor/Engineer and MediKit/GizmoKit recovery paths distinct and links
Technorganic to all four through explicit `applies-effects-to` edges. Exact eligibility and
exceptions remain in the owning rule facts; VITA/STR alone does not determine every recovery path.

Sources:

- Wiki: Doctor, Engineer, GizmoKit, and MediKit pages
- PDF: Infinity N5 V5.3, printed pages 90-91, 116, and 123-124

### RS-SE-RECOVERY-002 — Recovery, State cancellation, and failed Rolls are separate cases

**Classification:** source-native mechanics with source-scoped reference explanations.

Doctor's ordinary recovery requires Silhouette contact, a VITA target and
Unconscious State. A successful WIP Roll removes one Wound and cancels
Unconscious; failure causes Dead. Other State/Skill rules provide explicit, separately scoped exceptions:
Stunned cancellation accepts Doctor on VITA or Engineer on STR;
No Wound Incapacitation allows a Trooper with Doctor to treat itself
while ignoring the Unconscious Null restrictions; and Technorganic
allows Doctor to recover an Unconscious STR Trooper, but does not grant
continued ordinary Doctor Wound healing after Unconscious ends.
A merely wounded operational VITA Trooper does not satisfy the ordinary
Unconscious requirement. These cases are explained on the Doctor card
(REA-002); they are not generic extensions of ordinary healing.
Engineer instead has separate effects: repair an STR target (a failed WIP Roll
inflicts a Wound), or cancel eligible non-Unconscious States (failure has no
negative consequence). Thus an allied **VITA Trooper in Targeted** can
receive Engineer condition cancellation without STR or Wound repair; a
failed cancellation WIP Roll is harmless, unlike failed STR repair.
The Stunned cancellation rule distinguishes VITA (Doctor) from STR
(Engineer). These checked examples are published in the Engineer card.
The direct Doctor/Engineer requirements contain no universal Allied-only
clause; the explicit Allied target gates of MediKit/GizmoKit and the
Servant/Connected Cyberplug contact exception do not generalize to the
underlying Skills. Engaged State and Interacting with a Close Combat
separately prohibit their declarations/target treatment in the applicable
close-combat situations. This is now explained in the player references;
whether non-Allied Unconscious/Immobilized, Neutral, Hostile or scenario
targets qualify for direct Skill use remains an unconfirmed source decision
(REA-038), not an inferred blanket permission.

MediKit and GizmoKit resolve target PH Rolls, not Saving Rolls. If multiple
successful hits/uses occur in one Order, any successful target PH Roll gives
at most one ordinary recovered Wound; Remote Presence and other explicit
exceptions can alter that outcome. The canonical
`rule:order-expenditure-sequence` now owns the complete simultaneous
recovery example (REA-009): a WIP Roll first cancels existing IMM-A,
then a Riotstopper PARA PH-6 Saving Roll can inflict a new IMM-A.
Successful saving leaves the old IMM-A canceled; failed Engineer WIP
leaves the old IMM-A in place. The sequence is source-native English
and Spanish N5.3 p. 15, and is cross-linked from Engineer, Doctor and
IMM-A. It describes outcome ordering, not action/declaration timing
or a new general state-machine resolver.
A Disposable Burst increase spends more charges; a Special Die does not.
Double Shot with Disposable (2) needs both charges unspent.

**Current consumer:** reviewed `skill:doctor`, `skill:engineer`,
`equipment:medikit`, `equipment:gizmokit`, `trait:disposable-x`, and
`trait:double-shot` curated references. This is explanatory knowledge, not
an executable recovery resolver.

Sources: N5.3 English and Spanish rules, printed pages 15, 90-91,
104, 110, 116, 123-124 and 175 (English pagination); review evidence
REA-001, REA-002, REA-009, REA-022 and REA-038.

### RS-SE-INTUITIVE-001 — Intuitive Attack resolves with its WIP Roll

**Classification:** source-native Skill resolution and placement exception.

Intuitive Attack uses **one unmodified WIP Roll** to resolve a Burst 1 attack,
not an initial WIP gate followed by another BS Roll. Applicable Attack/Dodge
reactions oppose that WIP Roll. A Critical affects only the Main Target as a
Critical. Placing a Deployable with a Camouflaged enemy Marker in its Trigger
Area uses this Skill unless a valid non-camouflaged enemy Model is also there;
failed placement does not put the weapon on the table and spends one
Disposable use when applicable.

The published Skill card also provides three source-reviewed examples:
a CAMO Marker that declines its ARO (successful WIP is the actual Attack
Roll, followed by its ordinary Saving Roll), a valid reacting Marker and
other Template-affected Trooper (eligible opposition uses the same WIP
Roll; only the Main Target suffers Critical), and a Deployable placed in
a Trigger Area with a CAMO Marker (failed WIP prevents placement and
consumes a Disposable use; a valid non-CAMO enemy Model exempts that
specific placement condition). These examples document the rule, not
new independent game mechanics.

**Current consumer:** `skill:intuitive-attack` curated reference. Do not
extrapolate placement requirements to unrelated Deployables.

Sources: N5.3 English PDF printed page 49 and Spanish PDF printed page 48;
review evidence REA-003.

### RS-SE-PERIPHERAL-001 — Cyberplug is an explicit Skill-to-Peripheral relationship

**Classification:** source-native relationship semantics.

Cyberplug is an Automatic Special Skill that grants access to Peripherals
(Cyberplug). Those Peripherals have Controller relationships and Connected/
Autonomous profile behavior defined by the Peripheral rules.

This supports the implemented Peripheral contract: controller eligibility
and Peripheral type are reviewed rules relationships, not strings that should be
inferred from similar names in Army data. The Skill and the Peripheral remain
separate concepts connected by a rules-derived edge.

Sources:

- Wiki: <https://infinitythewiki.com/Cyberplug>
- Wiki: <https://infinitythewiki.com/Peripheral>
- PDF: Infinity N5 V5.3, printed pages 90 and 106-109

### RS-SE-SPECOPS-001 — Spec-Ops customization is list/session context, not immutable Unit data

**Classification:** source-native with a persistence-boundary consequence.

Infinity Spec-Ops allows a player to customize a Trooper while constructing an
Army List and provides Initial/Enhanced Unit Profiles that can transition during
play. The selected options are therefore user/list configuration applied to a
rules-defined base concept, not immutable canonical source facts for every
instance of that Unit.

A future saved-list/game model should keep those selections outside the
replaceable imported Army snapshot. Tournament legality remains a separately
scoped ITS concern rather than being inferred from the existence of the core
rule.

Sources:

- Wiki: <https://infinitythewiki.com/Infinity_Spec-Ops>
- PDF: Infinity N5 V5.3, printed pages 98-99

## Combat Module

### RS-CM-BASE-001 — Attack family and catalog kind are independent axes

**Classification:** source-native with an InfinityDB modeling consequence.

The Combat Module defines three combat families: Ballistic Skills (BS), Close
Combat (CC), and Quantronic Combat (Hacking). A BS or CC Attack can be performed
using a Weapon, Special Skill, or piece of Equipment that authorizes that action;
Hacking Programs likewise form rules actions reached through Hacker/Device
semantics.

InfinityDB must therefore avoid equating `weapon`, `equipment`, or `skill` catalog
identity with one combat/action type. Rules-derived action relationships should be
modeled separately from source catalog kind.

Sources:

- Wiki: <https://infinitythewiki.com/Combat_Module>
- Wiki: <https://infinitythewiki.com/BS_Attack>
- Wiki: <https://infinitythewiki.com/CC_Attack>
- PDF: Infinity N5 V5.3, printed pages 36, 39, and 51

### RS-CM-BURST-001 — Burst is contextual action data, not a universal attack count

**Classification:** source-native.

Burst (`B`) is the number of dice used for the declared Attack in its current
context. The Active Player normally uses the full current Burst and declares how
it is allocated. In ARO, Burst is normally reduced to 1 unless another rule
modifies it. Burst-changing MODs, optional bonuses, and Special Dice are distinct;
the general maximum Burst of an Attack is 6, while `+1SD` does not increase B.

Stored Weapon/Program B is therefore a base profile fact. Runtime ARO Burst,
Fireteam bonuses, multiple-Trooper CC bonuses, and similar effects must not be
written back into canonical source profiles.

The maintained BS Attack reference now states that shots allocated across
targets originate at one declared firing position and use one Ammunition type
for the whole Burst. Dice allocated to a target that fails the Requirements
are lost; eligible dice still resolve normally (N5.3 pp. 36, 39). Maximum
Range failure still spends the Order and a Disposable use (p. 42).

Sources:

- Wiki: <https://infinitythewiki.com/Combat_Module#Burst_.28B.29>
- PDF: Infinity N5 V5.3, printed page 36

### RS-CM-PS-001 — N5 uses Possibility of Survival, not Damage, as the profile value

**Classification:** source-native with a source/presentation-boundary consequence.

N5 V5.3 defines **Possibility of Survival (PS)** as the value used when resolving
harm/effects. Lower PS is more lethal because PS is added to the target's
protection when determining the Saving-Roll Success Value.

Infinity Army metadata currently reaches InfinityDB through a source field named
`damage`; preserving that source key is provenance, not permission to present the
N5 concept as `Damage`/`DAM`. InfinityDB now renders that field as **PS** in the
shared Weapon/Equipment profile UI while retaining the upstream `damage` key in
application payloads for source fidelity and compatibility. The same renderer covers
ranged and melee profiles, so the rules-native label is consistent across both.

Sources:

- Wiki: <https://infinitythewiki.com/Possibility_of_Survival_%28PS%29>
- Wiki: <https://infinitythewiki.com/Ranged_Weapon_Profile>
- PDF: Infinity N5 V5.3, printed pages 37 and 46
- Presentation boundary: `src/infinity_db/web/static/catalog-detail.js`

### RS-CM-SR-001 — Saving-Roll profile fields encode typed expressions

**Classification:** source-native with a persistence/presentation consequence.

A combat profile separately specifies PS, the Saving Roll Attribute/expression,
and the number of Saving Rolls. The Saving expression may identify ARM, BTS,
PH or another Attribute; combine Attributes; halve/substitute a value; or apply
a MOD. Some effects have no PS and instead require a direct Attribute Roll with
a listed MOD.

InfinityDB should therefore preserve the exact source fields and their typed
meaning rather than deriving a single generic `damage-versus-defense` scalar.
`saving` and `savingNum` are independent facts, and rules summaries should not
assume every hit resolves against unmodified ARM or BTS.

Sources:

- Wiki: <https://infinitythewiki.com/Saving_Roll_%28SR%29>
- Wiki: <https://infinitythewiki.com/Ranged_Weapon_Profile>
- PDF: Infinity N5 V5.3, printed pages 37 and 46-47

### RS-CM-WPN-001 — Canonical Weapon identity does not replace exact mode/profile semantics

**Classification:** source-native semantics with an InfinityDB identity
consequence.

Ranged Weapon profiles independently define Range MODs, PS, Burst, Ammunition,
Saving Roll Attribute, number of Saving Rolls, and Traits. A Weapon may expose
multiple modes whose values differ across those fields. Melee profiles use the
same combat-profile vocabulary but normally omit Range bands.

This confirms the current application-catalog boundary: canonical Weapon identity
can group equivalent source identities for browsing, while `metadata_weapons`
modes/profiles remain contextual player-relevant data. Consumers must not infer a
specific mode's combat values from the canonical family identity alone.

Sources:

- Wiki: <https://infinitythewiki.com/Ranged_Weapon_Profile>
- Wiki: <https://infinitythewiki.com/Melee_Weapon_Profile>
- PDF: Infinity N5 V5.3, printed pages 46-47 and 53
- Model contract: `docs/data-model.md`, application catalog identity and metadata context

### RS-CM-RANGE-001 — Range profiles belong to attack-capable rules, not only Weapons

**Classification:** source-native.

BS Weapons, pieces of Equipment, and Special Skills capable of making BS Attacks
can define Range MODs. If the target is beyond the applicable maximum Range, the
Attack fails; this is different from merely receiving another numeric Range MOD.

Rules-reference composition should therefore be able to associate a range profile
with an action supplied by Equipment or a Skill as well as by a Weapon. The
current Weapon metadata range table remains valid for Weapon profiles, but it is
not a complete ontology of every ranged action in the game.

Sources:

- Wiki: <https://infinitythewiki.com/Ballistic_Skills#Range>
- Wiki: <https://infinitythewiki.com/Ranged_Weapon_Profile>
- PDF: Infinity N5 V5.3, printed pages 42 and 46-47

### RS-CM-TPL-001 — Template type is attack semantics, not catalog identity

**Classification:** source-native cross-domain semantics.

Template Weapons and Equipment use area-of-effect geometry. Direct Templates and
Impact Templates are distinct use modes: Direct Templates normally make no BS
Roll to hit, while Impact Templates require an Attack Roll. Either behavior may
be supplied by a Weapon or Equipment item.

`Direct Template` and `Impact Template` should therefore remain Traits/rules
semantics attached to the relevant profile rather than being used to decide that
the source item belongs in the Weapon catalog.

`rule:template-weapons-and-equipment` now owns the shared Main Target, Area of
Effect, Dodge, Critical, cancellation and scenery explanation. The two canonical
Traits link to that General Rule and own their distinct placement and resolution
procedures. These are descriptive references, not a template-placement evaluator.

The shared rule preserves failure when the Main Target is outside the template,
secondary-target comparisons and Main-Target-only Criticals. A template affecting
an allied or neutral Trooper cancels that shot unless it has neither PS nor an
imposed condition; other Burst shots and eligible reactions remain independent,
and Disposable use is still spent. A template touching a close combat affects
every Trooper involved. Partial Cover grants no +3 Saving Roll MOD against a
template; scenery can still block its Area of Effect from the Blast Focus.

Direct Templates ordinarily require no Attack Roll. They have teardrop/circular
placement requirements, a one-Roll Dodge against multiple incoming templates,
and an explicit attacker exclusion unless a specific rule overrides it.
The retained FAQ prohibits firing around corners at secondary targets outside
the firing Trooper's Line of Fire, even if Blast Focus visibility exists.
Intuitive Attack retains its separate WIP/opposition procedure.

Impact Templates require an Attack Roll and ordinarily center on a valid visible
Main Target. Its MODs determine the shared Attack Roll, which is compared
independently against each target. One Dodge Roll is compared separately against
each incoming Impact Template Attack. Targetless and Speculative Attack retain
their expressly scoped placement exceptions.

**Physical template dimensions (distinct from gameplay distance conversion):**
The official [template illustration](https://assets.corvusbelli.net/wiki/dual-types-of-templates-1024.jpg)
on Wiki revision 3880 labels the Circular Template as 12 cm / 4.7″ diameter,
the Large Teardrop as 26 cm / 10.2″ long, and the Small Teardrop as
21.2 cm / 8.3″ long. The canonical rule publishes these printed pairs in
`facts.templateDimensions`. The Circular Template uses a shared physical
specification in `template_dimensions.py`; the rule's `sizeRef` and scenario
text and footprint references all resolve to that specification. Show the
official label rather than applying the gameplay 2.5 cm-per-inch conversion.
The 6 cm Circular Template radius remains the fixed map-footprint basis,
using 25.4 mm per physical inch.

The official illustration does not specify Teardrop widths or exact outlines.
The separately labelled InfinityDB estimates use manually sampled outlines
from the official illustration and two maintainer photographs of acrylic
templates against a centimeter grid (2026-11-29). Perspective correction used
grid intersections; approximate least-squares circle and ellipse fits used
points around the broad ends. Scaling the illustration by its printed lengths
gives approximately 106 mm width for the Large Teardrop and 61 mm for the Small.
The Small Teardrop broad-end ellipse fit gives approximately 61 × 74 mm
in the illustration and 60 × 79 mm in the photograph. A circular head fits
the Large Teardrop reasonably well in the illustration; the Small Teardrop
is distinctly elongated. Subsequent digital-caliper photographs supplied by
the maintainer (2026-11-29, `Large Teardrop 2.jpg` and `Small Teardrop 2.jpg`)
show maximum widths of 104.65 mm and 59.68 mm, respectively. These specimen
measurements supersede the image-based width estimates; likely nominal
widths are 105 mm and 60 mm. The Small Teardrop longitudinal ellipse diameter
remains an image-derived estimate of 75–80 mm. A 60 × 80 mm ellipse is a
plausible nominal model, not a confirmed design specification. Caliper
readings are observations of individual specimens, not manufacturing
tolerances or official geometry.
Straight tapered sides and rounded tips are observable, but exact tangent
points, tip radii and outline dimensions are not established. Do not use
the estimates for automated coverage or legality decisions.

The [V1S-034 follow-up](https://github.com/frankysan/InfinityDB/blob/add22806258f0d7616fe251e6d77485939de4ce3/docs/v1.0-source-coverage-audit.md#template-and-base-ammunition-follow-up-v1s-034-2026-11-04)
records exact source members and pending source/API/browser acceptance.

Sources:

- Wiki: <https://infinitythewiki.com/Template_Weapons_and_Equipment>
- Wiki: <https://infinitythewiki.com/Direct_Template_Weapons>
- Wiki: <https://infinitythewiki.com/Impact_Template_Weapons>
- PDF: Infinity N5 V5.3, printed pages 43-50

### RS-CM-CC-001 — Close Combat bonuses are runtime relationship effects

**Classification:** source-native with a canonicalization consequence.

CC Attack uses the attacker's applicable CC profile, but Close Combat with
multiple Troopers can add Burst according to which allied Troopers/Peripherals are
currently in Silhouette contact and eligible under the current States. That bonus
is produced by the live engagement relationship, not by the Weapon's static B.

InfinityDB should preserve base melee profile Burst and treat multi-Trooper CC
bonuses as runtime rules context. Peripheral/controller identity can inform the
relationship graph without turning the situational bonus into a canonical loadout
fact.

The CC Attack reference distinguishes the N5.3 p. 52 conditions. With at least
two Troopers in contact with the target, the Active Player selects one attacker
activated by the Order. Each eligible ally or Peripheral in contact contributes
+1 Burst; Null or Immobilized allies do not. In the Reactive Turn, only one
attacker is selected, and allies that declared Dodge, Idle or Reset also cannot
contribute. Contact limits remain four Models around a 25 mm base and six around
a base of 40 mm or larger; no limit for other sizes is inferred here.

Contact with an allied Model in Engaged State also restricts declarations to
CC Attack, Dodge or other Skills permitted in close combat. It does not authorize
Doctor or Engineer on the engaged ally (p. 51).

Sources:

- Wiki: <https://infinitythewiki.com/Close_Combat>
- Wiki: <https://infinitythewiki.com/CC_Attack>
- PDF: Infinity N5 V5.3, printed pages 51-53

### RS-CM-CC-002 — Attacking an engagement and Coup de Grâce have different conditions

**Project domain:** Data processing

**Classification:** source-native, curated descriptive reference.

Against an enemy engaged in close combat, a BS Attack takes an additional -6
MOD for each allied Trooper engaged with that target. Every failed BS Attack
Roll hits an ally in that combat, requiring the applicable Saving Rolls; with
several allies, their player assigns each hit (N5.3 p. 40).

CC Attack instead permits Coup de Grâce against an Unconscious enemy, including
a Shasvastii-Embryo Token: the target enters Dead State without an Attack Roll
or Saving Roll. An activated Dogged or No Wound Incapacitation requires an
ordinary CC Attack instead (p. 51). These conditional explanations do not
assert that a Unit is currently engaged, Unconscious or Dead, or create a
general unconditional State transition.

The owning BS Attack and CC Attack records carry printed-page and archived
Wiki member citations. The pinned September 26 Wiki agrees: Ballistic Skills
revision 4094, CC Attack revision 3953 and Close Combat revision 4023. The
last preserves the older “more than two” wording separately from the N5.3
“two or more” update; the current explanation follows the latter. The
[source review](https://github.com/frankysan/InfinityDB/blob/add22806258f0d7616fe251e6d77485939de4ce3/docs/v1.0-source-coverage-audit.md#basic-attack-and-close-combat-follow-up-v1s-034-2026-11-04)
owns evidence and outstanding acceptance.

### RS-CM-HACK-001 — Hacking Device variants grant explicit Program sets

**Classification:** source-native relationship semantics.

`Hacker` identifies Troopers capable of using Hacking Devices/Programs. Each
Hacking Device variant grants an explicit Program set, while Hackers may also
receive Upgrade Programs separately. In N5 V5.3 the standard Device families map
to finite sets of the twelve core Hacking Programs.

InfinityDB materializes baseline Device-to-Program associations from explicit Army metadata and
composes them with curated Program identities/effects. Source-specific Upgrades remain separate
from that baseline matrix. Neither association is inferred from Equipment labels or flattened into
the canonical Hacking Device family; see `RS-EQ-CORE-006`.

Sources:

- Wiki: <https://infinitythewiki.com/Hacker>
- Wiki: <https://infinitythewiki.com/Hacking_Device>
- PDF: Infinity N5 V5.3, printed pages 54 and 58-62

### RS-CM-HACK-001A — Upgrade Program access and modifiers are separate questions

**Classification:** cross-edition primary-source review; named program
access is supported by Spanish N5.3 text and Army examples,
while each exact source signature still requires guarded curation.

**Source comparison (2026-11-01):**

- **English N5 v1, v1.1, v5.1, v5.2, v5.3, and English wiki:** the
  Hacker rule distinguishes the Hacking Device's granted program set from
  Upgrade Programs that may be assigned to a Hacker. The Upgrade heading
  describes customized software and its location on the Unit Profile,
  but never explicitly states how a modifier-bearing named Upgrade
  interacts with baseline program access. N5.3 p. 58 is authoritative
  for the **baseline** programs; an Upgrade is not added to that chart.
- **N4 (original official English rulebook pp. 59-60 and N4 2.1):**
  substantially the same wording. The 2024 N4 wiki archive has the
  same conceptual split. N4 FAQ v1.1.1 has no answer defining Upgrade
  Program access or a modifier-bearing Upgrade.
- **Spanish N4 and N5.3 official wording:** substantially clearer
  than the English versions. Both describe Upgrade Programs as
  programs **unavailable through standard Hacking Devices**
  **or complementing those devices in some way**. This appears
  in the pinned Spanish N5.3 PDF, p. 54, the current
  Spanish official wiki, and Spanish N4 p. 59.
  It is current-edition textual evidence for both adding
  program access and enhancing an existing program.
- **N3 (official English rulebook pp. 159-161):** named Upgrade
  Hacking Programs are presented as their own program category
  (Cybermask, Sucker Punch, White Noise, etc.), and the Hacking
  Device Plus equipment explicitly **allows use** of named Upgrade
  Programs. This is stronger historical evidence that a named
  Upgrade can provide a *new executable Program*, rather than only
  modifying an existing one. N3's Device families and program set
  differ from N5: do not import N3 program lists or values.
- **N5 FAQ v0.0/v0.1 and the current official wiki:** no specific
  clarification was found describing whether each named
  `UPGRADE: Program (B/PS/SD/SR)` both grants access and applies
  the indicated program-specific modifier.

**Accepted semantic distinction:** A named program Upgrade can
supply access to a program absent from a Device's baseline *and*
change that program's characteristics. EVO source `182`,
`UPGRADE: Trinity (SR-2)`, has been reviewed and explicitly
contains both `grantsProgram: true` and its target Saving Roll
modifier. A program already in the Device's baseline instead
needs its modifier represented without duplicating access.
This distinction is **explicit in the Spanish N5.3 text**,
though neither language specifies a universal machine-readable
grammar for each `UPGRADE: Program (modifier)` source string.
The [publisher's March 2025 Army update](https://infinityuniverse.com/en/news/army-update-march-2025)
also moves Nourkias to a standard Hacking Device with a
Trinity (PS=5) Upgrade despite Trinity being absent from
the standard device's baseline chart.

**Implemented Trinity mapping correction (2026-11-01):**
The six standalone modifier signatures on Hacking
Device `100` (Trinity extras `290/378/339/352`)
and Device Plus `101` (`378/339`), plus both
exact compound signatures containing Trinity
`PS=5` (extra `343`), now explicitly
include `grantsProgram: true` on their existing
Trinity modifier/replacement effect. This covers
**19 source occurrences**. The modifier types,
numeric effects, baseline programs, other
compound effects, and bare program grants
remain unchanged. See [data-model.md](data-model.md)
for the exact one-time guarded migration and
validation contract. The unqualified Charontid
`UPGRADE: SR-1` still names no program and
remains unresolved under
[SRC-001](official-source-clarifications.md#src-001--charontid-hacking-device-plus-unqualified-sr-1).
`UPGRADE: Firewall` names defensive equipment
semantics, not a Hacking Program; no generic
prefix-based grant interpretation was added.

**Sources:** N5.3 English pp. 54, 58; N5 English v5.1/v5.2
p. 54; N3 English pp. 159-161 (historical);
[N4 original rules](https://downloads.corvusbelli.com/infinity/rules/infinity-rules-en.pdf),
pp. 59-60;
[Spanish N4 rules](https://downloads.corvusbelli.com/infinity/rules/infinity-rules-es.pdf),
p. 59;
[Spanish N5.3 wiki](https://infinitythewiki.com/es/Combate_Cuantr%C3%B3nico_(Hackeo)),
and pinned `data/pdf/rules/n5-rules-v5.3-es.pdf`, p. 54;
[N4 FAQ v1.1.1](https://downloads.corvusbelli.com/infinity/faq/n4-faq-en-v1-1-1.pdf);
[Hacker](https://infinitythewiki.com/Hacker);
[Quantronic Combat](https://infinitythewiki.com/Quantronic_Combat_(Hacking));
[Hacking Device](https://infinitythewiki.com/Hacking_Device).
See `docs/data-model.md` for the current exact-source variant
representation and `docs/TODO.md` for the bounded correction.

### RS-CM-HACK-002 — Hacking Area is a derived runtime relationship graph

**Classification:** source-native relationship semantics.

A Hacker's Hacking Area includes the Hacker's own ZoC plus the ZoCs of allied
Repeaters and Deployable Repeaters, with additional rules for interacting through
enemy Repeaters. It can create ARO/target relationships without LoF and outside
the Hacker's own ZoC.

**Reactive declaration windows (N5.3 pp. 55, 57):** Hacking
Area can give a reactive Hacker an ARO against an Active Hacker
outside ordinary LoF/ZoC, but another Trooper does not gain an
ARO against the Active Hacker's initial Idle solely by being a
possible target of a later Program. If subsequently targeted by
a Comms Attack, that Trooper can declare Reset. A Camouflaged
Marker acting inside a Hacker's Hacking Area can instead cause
the Hacker to delay its ARO; in the official example, the
Hacker can declare an ARO only if that Marker reveals itself
during the second Short Skill. Neither Hacking Area presence
nor a delayed declaration overrides the Program's Requirements.

Hacking Area is therefore not a fixed range value that belongs on a Hacker's
canonical Unit Profile. InfinityDB may document which entities extend or use the
area, but an actual live Hacking Area requires game positions, Repeater state,
Army-list alignment, and current States.

Sources:

- Wiki: <https://infinitythewiki.com/Hacking_Area>
- Wiki: <https://infinitythewiki.com/Repeater>
- PDF: Infinity N5 V5.3, printed pages 55-57

### RS-CM-HACK-003 — Firewall is a two-sided, non-stacking defensive modifier

**Classification:** source-native parameter and relationship semantics.

Firewall applies a parameterized negative MOD to an enemy's Comms Attack WIP
Roll and normally gives the protected Trooper +3 to Saving Rolls against that
Comms Attack. A Trooper benefits from only one Firewall at a time even when
multiple sources are available. The parenthetical value in `Firewall (-3)` or
`Firewall (-6)` therefore does not describe the whole effect.

InfinityDB should not flatten Firewall to a single scalar modifier. The attack
MOD, Saving-Roll MOD, applicability to Comms Attacks, source relationship, and
non-stacking rule are separate facts.

Sources:

- Wiki: <https://infinitythewiki.com/Firewall>
- Wiki: <https://infinitythewiki.com/Repeater>
- PDF: Infinity N5 V5.3, printed pages 55-56

### RS-CM-HACK-006 — Program resolution timing and defensive rolls stay scoped

**Project domain:** Data processing

**Classification:** source-native, curated explanatory context.

White Noise is placed at the end of the Order after its successful Normal WIP
Roll. Its Circular Template must be wholly inside the user's Hacking Area,
extends infinitely upwards and lasts until the start of the States Phase.
Its existing NFB restriction applies to the creating Hacker while the template
remains. This timing differs from Controlled Jump's immediate declaration effect.

Zero Pain permits two WIP dice in the applicable Face to Face Roll in either
turn, with WIP -3 to the enemy Comms Attack. Winning with either die makes
that Attack fail: the user makes no Saving Rolls and avoids its special effects.
The Program still requires an eligible Active declaration or ARO; its reactive
Burst does not independently create an ARO opportunity.

The maintained Program records now cite their primary N5.3 pp. 59–61 sections.
Supportware's general conditions are on p. 55, with its use/cancellation example
on p. 60; Repeater is on p. 56. These corrections preserve source identity,
the Program statistics and existing scoped relationships. The
[V1S-035 review](https://github.com/frankysan/InfinityDB/blob/add22806258f0d7616fe251e6d77485939de4ce3/docs/v1.0-source-coverage-audit.md#hacking-firewall-and-supportware-follow-up-v1s-035-2026-11-04)
owns the exact source inventory and outstanding acceptance.

### RS-CM-HACK-004 — Hacking Programs have a dedicated typed profile schema

**Classification:** source-native rules-domain semantics.

The Hacking Programs chart defines Program profiles using **Attack MOD, Opponent
MOD, PS, Burst, Target, Skill Type, and Special**. Targets may be Troop Types,
Hackers, broader game elements, or effectively unrestricted depending on the
Program. Program effects can invoke Ammunition, States, Supportware, profile
changes, MODs, or non-damaging effects. Army's structured metadata still uses the
legacy `entire order` declaration value for Long Skills; InfinityDB preserves that
raw source value but composes it as the canonical **Long Skill** category, using the
same declaration-category identity and presentation language as Skills.

Hacking Programs are therefore a first-class rules-reference domain rather than
being encoded as pseudo-Weapons or pseudo-Skills solely to reuse an existing schema.
Shared concepts such as PS, Burst, Ammunition, Labels, and States are related across
domains while the Program-specific profile fields remain distinct.

Sources:

- Wiki: <https://infinitythewiki.com/Hacking_Programs_Chart>
- Wiki: <https://infinitythewiki.com/Quantronic_Combat_%28Hacking%29>
- PDF: Infinity N5 V5.3, printed pages 57-62

### RS-CM-HACK-005 — Controlled Jump applies on declaration, not at Resolution

**Classification:** source-native; published as a curated Hacking Program explanation.

Controlled Jump is a No Roll Supportware Short Skill / ARO. Unlike the usual
Resolution timing, its effect begins immediately when the Hacker declares it.
That makes a reactive declaration against an enemy Combat Jump meaningful:
the -3 PH MOD affects the Combat Jump currently being resolved, even if the
Hacker is elsewhere on the game table. The ARO is optional; the Hacker can
choose another legal reaction instead. The table-wide effect applies to
Troopers without the Hackable Characteristic as well.

While active, Controlled Jump gives allied Combat Jump PH Rolls +3 and enemy
ones -3. If both players have Controlled Jump active, **both Programs' effects
cancel**. This is an explicit Program-specific exception, not a general rule
that opposing MODs cancel. Independent rules remain effective; Firefight's
Designated Landing Area +3 is explicitly cumulative with other MODs. A
player can have only one Controlled Jump Program active.

**Accepted examples (REA-006):** The Program card now shows the
reactive Hacker declaration affecting that same Combat Jump PH Roll,
two opposing Programs canceling one another's effects while Firefight's
+3 remains applicable, and the full-table Trooper scope versus
Speedball Tokens excluded by FAQ. This complements, rather than changes,
the existing Supportware effects and their timing. Both English N5.3
p. 59 and Spanish p. 61 explicitly support the same interpretation.

The maintained text links Combat Jump and Hacker where canonical identities
exist. Scenario-rule identities are not currently valid maintained-text link
targets, so the Firefight example remains plain text with a PDF citation.
The separate Request Speedball exclusion is now explicit in both curated
references: Request Speedball uses Combat Jump *placement* rules with PH 15 for
each Speedball Token, but this does not make the Tokens Troopers. The FAQ
expressly limits Controlled Jump to Troopers, so neither its +3 nor its -3
modifies Speedball rolls. The `uses-effects-of` link from Request Speedball to
Combat Jump is not a claim that every Trooper-only modifier applies to it.
This is an explicit FAQ exception (v0.1, printed p. 1), not a general rule
about every other Combat Jump modifier. **REA-007 acceptance:** The Speedball
Skill now includes a PH 15 example showing that allied/enemy Controlled Jump
cannot turn that Roll into PH 18/12; the Program and Skill cards both retain
their reciprocal links and FAQ provenance. Other possible scenario modifiers
are outside the scope of this exclusion. No `uses-effects-of` relation or
Program mechanics were changed.
The FAQ source is cited as `n5-faq-v0.1-en-pdf` on both cards. Its
`publishedDate` uses the official 2026-09-01 N5.3/FAQ announcement as a
release-era source anchor; the FAQ PDF's exact separate publication date is
not independently established (see source manifest S2). It must not be
presented as a verified per-file publication date.

Sources:

- English PDF: Infinity N5 V5.3, printed p. 59 (Controlled Jump), p. 155 (Firefight).
- Spanish PDF: Infinity N5 V5.3, printed p. 61 (Salto Controlado).
- FAQ: Infinity N5 v0.1, printed p. 1 (Controlled Jump and Speedballs).

## Ammunition and Weaponry

### RS-AW-AMMO-001 — Ammunition is a typed rules-effect vocabulary

**Classification:** source-native with a curated-data consequence.

N5 V5.3 defines eleven base Ammunition types: Normal (N), Armor Piercing (AP),
Double Action (DA), Eclipse, Electromagnetic (E/M), Explosive (EXP), Paralysis
(PARA), Shock, Smoke, Stun, and T2.

These identities describe different rule operations rather than variants of one
numeric damage scalar. Depending on the type, Ammunition can change the
effective Saving Roll Attribute, number of Saving Rolls, Wounds caused, State
effects, visibility effects, or whether a target can be affected at all.

InfinityDB therefore publishes the reviewed base Ammunition identities in the rules
layer and links Weapon profiles to their Ammunition identities. Source Ammunition
IDs/names remain provenance. Deeper typed effect/component relationships remain explicit
completeness work rather than being inferred from Weapon display names.

Sources:

- Wiki: <https://infinitythewiki.com/Ammunition>
- Wiki: <https://infinitythewiki.com/Ammunition_Summary_Chart>
- PDF: Infinity N5 V5.3, printed pages 63-67

### RS-AW-AMMO-002 — Ammunition effects are orthogonal to PS and profile fields

**Classification:** source-native with a Weapon-profile interpretation
consequence.

The same Weapon-profile schema separates PS, Ammunition, Saving Roll Attribute,
number of Saving Rolls, and Traits because Ammunition can modify different parts
of resolution. AP halves the applicable ARM/BTS value; DA and EXP increase the
number of Saving Rolls; T2 changes Wounds per failed Roll; E/M/PARA/Stun can
cause States; Smoke/Eclipse create visibility effects without ordinary damaging
Saving Rolls.

InfinityDB must preserve those fields independently. A rules-aware view may
explain how they combine, but normalization must not replace them with one
derived "damage" value.

Sources:

- Wiki: <https://infinitythewiki.com/Ammunition_Summary_Chart>
- PDF: Infinity N5 V5.3, printed pages 63-67

### RS-AW-AMMO-002B — Smoke placement opposition and the Reflective exception

**Classification:** explicit, source-backed N5.3 interaction guidance; non-executable.

Ordinary Smoke is a non-offensive placement attack. It does not require an
opposing Trooper as a target, and the placement Roll is unopposed when no
qualifying enemy Attack crosses the generated Zero Visibility Zone. A rolled
enemy Attack whose LoF crosses that zone opposes Smoke's placement Roll;
other attacks do not oppose it merely because they occur in the same Order.
When several such attacks oppose placement, **every** Face to Face Roll must
be won to leave the Template. A failed unopposed Roll or lost opposition
removes it in the Effects step. Smoke Criticals have no extra effect beyond
winning applicable opposition. An enemy Dodge inside the Smoke Template
also rolls without opposition from Smoke.

A Multispectral Visor user can draw LoF through ordinary Smoke, so that
user's Attack does not oppose the Smoke placement Roll. **Eclipse** otherwise
uses Smoke's placement and visibility-zone behavior, but its **Reflective**
exception allows qualifying enemy Multispectral Visor attacks to oppose the
Eclipse placement Roll when their LoF crosses the zone. Once established,
Eclipse blocks LoF even through Multispectral Visors, regardless of Level.
An MSV user's defense against a BS Attack into, through or out of the
Reflective zone also cannot reduce the resulting Poor Visibility MOD.

These are conditions for placing and opposing the Template, not a generic
promise that Smoke or Eclipse prevents every Attack. The structured
`facts.visibilityZone` properties remain separate from the curated
`facts.clarifications` explanations; neither represents a roll evaluator.
The REA-030 review now publishes the FAQ's narrow Sixth Sense/MSV1
exception on their owning reference cards: both are present and the user
is the target of a BS Attack through a Zero Visibility Zone. This does
not change the standalone MSV1 LoF -6 MOD or imply a general Smoke,
Eclipse, Visibility Zone or MOD-cancellation evaluator.

REA-012 browser acceptance (2026-10-15) verified these authored
boundaries on Smoke, Eclipse, Multispectral Visor, Reflective and Dodge
at 1440/390/320 px with 33/33 content/navigation checks. The only
observed overflow, 6 px in the shared Ammunition breadcrumb at 320 px,
predates this reference and is separately tracked for final layout work.

Sources: English N5 v5.3, pp. 64 and 66 (including the Smoke example),
MSV p. 125; Spanish N5 v5.3, pp. 64-65 and 130; FAQ v0.1, p. 2
(for the separately scoped Sixth Sense/MSV1 interaction).

### RS-AW-AMMO-002A — Saving Roll facts and visibility zones are distinct

**Classification:** source-native semantics with a curated-data boundary.

Normal and Shock inflict one Wound for each failed Saving Roll; Shock additionally
skips Unconscious for VITA-1 targets on failure. Stun applies Stunned State on
failure and forces failure of the subsequent Guts Roll unless Courage or an
equivalent rule applies. Smoke generates a Zero Visibility Zone through which
Multispectral Visors can draw LoF; Eclipse is Reflective and blocks even those
Visors. Zone expiration and area shape are independent of Saving Roll resolution.

InfinityDB stores these reviewed properties as `facts.ammunitionResolution` or
`facts.visibilityZone`, never by deriving effects from Weapon Chart syntax.
The nine base Ammunition types that produce Saving Rolls each document
`criticalAdditionalSavingRolls: 1`; Smoke and Eclipse have no Saving Roll
fact. A Critical with Combined Ammunition produces **one** additional Saving
Roll for the combined hit, retaining the applicable effects from its components.
This is not one additional roll *per component* (AP+DA has two rolls from its
hit and one additional Critical roll; AP+EXP has three plus one). A failed
additional Critical roll for T2 inflicts one Wound rather than the two
associated with its regular hit. This is reviewed, non-executable reference
data; the component mapping does not calculate a combined roll total.

Combined Saving Rolls follow a different rule: the additional Critical
Saving Roll is against ARM (see RS-AW-SAVE-001). The typed facts do not
adjudicate Face to Face rolls, immunity, or general Combined Ammunition.

Sources: N5 v5.3 Combined Ammunition and Combined Saving Roll rules,
Ammunition Summary Chart and T2 Ammunition rules; pinned Wiki N5.3
pages <https://infinitythewiki.com/Combined_Ammunition>,
<https://infinitythewiki.com/Combined_Saving_Roll>, and
<https://infinitythewiki.com/Ammunition_Summary_Chart>.

Sources: N5 v5.3 Ammunition definitions, curated Wiki snapshot
`wiki-en-20261116-075926` (Normal, Shock, Stun, Smoke, Eclipse); current N5.3
Wiki pages <https://infinitythewiki.com/N>,
<https://infinitythewiki.com/SHOCK>,
<https://infinitythewiki.com/Stun_Ammunition>,
<https://infinitythewiki.com/Smoke_Ammunition>, and
<https://infinitythewiki.com/Eclipse_Ammunition>.

### RS-AW-IMM-001 — Immunity changes covered effects, not the attack identity

**Classification:** reviewed source-native exception boundary; non-executable.

When an applicable Immunity (Ammunition), (ARM), (BTS) or (Enhanced) covers an
attack, covered Ammunition is treated as Normal: its special effects and its
Saving Roll Attribute/count modifiers are ignored. For a covered non-Comms
attack using ARM or BTS, Immunity (ARM)/(BTS), including Enhanced, additionally
negates the attack's Weapon, Skill, or Equipment Traits that cause States,
inflict Wounds, or reduce the target's Attributes. These are **two separate
protections**: negating Ammunition effects does not itself explain why the
weapon's State/Attribute Traits are ignored, and neither protection removes the
ordinary Saving Roll. N5.3 printed Example 2 makes this distinction concrete:
against a Monofilament weapon requiring ARM, Immunity (ARM) ignores ARM=0 and
State: Dead, so the target rolls with full ARM and does not enter Dead from that
Trait on failure. The published Skill now explicitly links the corresponding
State/Continuous Damage/ARM=0/BTS=0 examples to the Attribute-specific
baseline. The printed Monofilament example takes **one ARM save on a hit,
two on a Critical**; only Immunity (Critical) cancels the Critical-added
roll. General Immunity does not
apply to Comms Attacks (except Immunity (State)), and does not negate the
Non-Lethal or State: Stunned Traits. Those Traits still require their own
normal conditions: this does **not** assert that every attack stuns a target.

`skill:immunity` owns the validated `facts.immunityInteraction` object. The
source-ID mapping of `AP+DA`, `AP+Exp`, `AP+Shock` and `AP+T2` continues to
publish **components only**. The typed facts do not decide which Immunity a
target has, whether it matches a particular component or weapon Trait, or a
combined outcome. Do not apply the generic Critical count or a hypothetical
Immunity override to a Weapon profile without matching its explicit sources.

Two **rule-derived, non-executable examples** now document the intersection of
these rules for **non-Comms ARM Saving Roll attacks**. Against an AP+DA hit (two
rolls, three on Critical) or AP+EXP hit (three rolls, four on Critical), a
defender with **Immunity (ARM)** instead treats the covered combined Ammunition
as Normal: one ARM Saving Roll for a hit, or two for a Critical unless
Immunity (Critical) also applies. These examples are derived from the general
N5.3 clauses, **not** independently printed Immunity examples. Their explicit
preconditions must accompany any presentation; they are not a universal
Immunity result or a computation for arbitrary Weapon profiles.

The record's `reviewedCombinedCases` gives the exact Army Ammunition source ID,
ordered component IDs, applicability, original rolls and covered-attack rolls.
The current nine cases distinguish Attribute-wide protection from AP-, Shock-
and E/M-component protection. A surviving component retains its own roll count,
Saving Attribute modifiers and failed-save effects; removing one component
does not authorize discarding the others. The cases are a closed descriptive
set: unlisted pairings are not automatically evaluated or published as a result.
An additional **explicit source example** now has its own validated
`reviewedVulnerabilityCases` entry: a defender with Immunity (Enhanced) and
Vulnerability (Viral) cannot use that Immunity against a weapon whose **name**
contains `Viral`. The match is on the weapon name, not on whether an attack
contains a Viral Ammunition component. This exact case does not establish a
component-specific Immunity algorithm, nor is it run against Army profiles.
The `skill:vulnerability` reference gives players the original example.

A third **rule-derived, non-executable example** covers Immunity (AP) against
an ARM-based AP+DA attack. The AP component is treated as Normal while the DA
component retains its two Saving Rolls: effectively N+DA = DA. The target
therefore makes two rolls using full ARM, or three for a Critical. Unlike the
Immunity (ARM) example, this does **not** collapse the hit to one roll. The
original Army source identity remains AP+DA; the DA-only result describes the
conditional effect, not a mutation to Army data or an official named example.

The **explicitly printed** Immunity (BTS) versus Flash Pulse example
(English N5.3 PDF p. 96, Example 4; Weapon Chart p. 186) confirms that
covered STUN Ammunition is treated as Normal **without changing the BTS Saving
Roll to ARM**. The reviewed interaction now carries the direct pinned-PDF
Example 4 evidence classification; Wiki Immunity `oldid=3643` and Weapon
Chart `oldid=4083` remain corroborating citations. The rule's **IMPORTANT** exception explicitly preserves the weapon's
Non-Lethal Trait (no Wounds) and State: Stunned Trait (**Stunned only if the BTS
Saving Roll fails**). The [Spanish Immunity rule](https://infinitythewiki.com/wiki-es/index.php?title=Inmunidad&oldid=3677)
(N5.2, Example 4) confirms the outcome. The [Spanish N5.3 Weapon Chart](https://infinitythewiki.com/wiki-es/index.php?title=Tabla_de_Armas&oldid=3987)
nonetheless omits State: Stunned and lists two BTS rolls. The official Spanish
N5.3 PDF Weapon Chart (printed p. 196) agrees with the English N5.3 PDF
(printed p. 186): one BTS/PB roll and both Traits. The remaining conflict is
between the Spanish Wiki and both PDFs, not between the published rulebooks.
The source-scoped `reviewedWeaponCases` preserves the confirmed interaction
without providing a general BTS attack or component evaluator.

**Historical six-case acceptance.** The earlier Skill card combined five
reviewed Weapon, Vulnerability and Combined Ammunition examples with the
independent `reviewedSavingRollCases` entry for N5.3 p. 96, Example 3.
That review checked conditions, roll counts, source-evidence classification
and owning rule links. The expanded current set is summarized below.

**Plasma Rifle versus Immunity (Enhanced)** is explicitly printed, not a
deduction. The Plasma Rifle uses Normal Ammunition and a **Combined Saving
Roll** requiring one ARM and one BTS Saving Roll. Immunity (Enhanced) does not
remove either roll; this does not imply Combined Ammunition components or
determine a new Critical outcome. The authored case is tied to that printed
Weapon and reviewed source-profile contract, not generalized to other Weapons
or BTS-based combined Ammunition. The earlier REA-011 five-card browser
acceptance and subsequent six-case renderer, source/API and Chromium
acceptance at 1440/390/320 px remain historical. Current regressions
verify the expanded reference set, including evidence labels, semantic
links, error-free rendering and no horizontal overflow.

**E/M CC Weapon versus Immunity (BTS)** is a *rule-derived* fourth
`reviewedCombinedCases` interaction, distinct from the printed Plasma
Combined Saving Roll example. English N5.3 p. 177 identifies this
non-Comms CC Weapon with `N+E/M`, BTS/2 and two Saving Rolls. The
Combined Ammunition example (p. 67) confirms two half-BTS rolls for
a hit and three for a Critical, with Normal Wound and E/M State
effects when those rolls fail. Applying Immunity (BTS) under p. 95
treats the **covered Combined Ammunition** as Normal: one unmodified
BTS Saving Roll on a hit, or two on a Critical unless the defender
also has Immunity (Critical) (p. 96). It does not change the Saving
Roll Attribute to ARM. This is conditional on an actual non-Comms
E/M CC Weapon attack, **not** a rule that E/M effects disappear from
Comms Attacks or a generic result for other weapons. No target State,
Wound or immunity outcome is calculated at runtime; the Army
Weapon profile continues to show its original BTS/2 × 2 fields.

**Standalone E/Mitter versus Immunity (BTS)** is another narrowly
scoped, *rule-derived* example, this time for **E/M Ammunition
without a combined component**. The N5.3 p. 186 chart lists the
standalone E/Mitter as E/M, BTS/2, two Saving Rolls, Non-Lethal,
with no Comms Attack Trait. Under pp. 64, 95–96, covered E/M
becomes Normal, so one unmodified BTS Saving Roll remains for a hit
(two for a Critical absent Immunity (Critical)); E/M's Isolated and
conditional Immobilized-B effects are ignored. The Non-Lethal
Trait is expressly unaffected by Immunity and continues to prevent
Wounds. This authored case is restricted to standalone Army weapon
source ID 25 and Ammunition source ID 14. It **does not** resolve
REA-045: Armed Turret weapon 226 retains an unexplained imported
E/Mitter variant with one BTS/2 Saving Roll. Neither source profile
is modified by the reviewed interaction.

**Silenced Pistol versus Immunity (AP)** adds one tightly scoped
**partial-component** BTS case. The official N5.3 p. 182 Weapon
Chart identifies its AP+Shock source Ammunition and a single BTS/2
Saving Roll, while pp. 63, 65, 67 and 95–96 establish the AP
defense reduction, Shock's conditional failed-roll effect,
Combined Ammunition and Immunity (AP) applicability. Against
that reviewed non-Comms Weapon profile, Immunity (AP) ignores
only AP: the target makes **one full-BTS Saving Roll** on a hit,
or two for a Critical absent Immunity (Critical). Shock remains
operative, so failure against a VITA=1 target still cancels
applicable Unconscious protection and causes Dead State.
The separate Silent (-6) Trait continues to use its own
ZoC/outside-LoF conditions (p. 175); it is not a Saving Roll
MOD. This is a rule-derived case, not a printed Immunity
example. It neither changes the Army Silenced Pistol's
BTS/2 source profile nor adjudicates arbitrary AP+Shock
or mixed-Attribute attacks.

**Silenced Pistol versus Immunity (BTS)** is a separate, rule-derived
whole-combination case, supported by the same pinned N5.3 pp. 63,
65, 67, 95–96, 175 and 182. Attribute-based Immunity covers both
AP and Shock on this exact non-Comms BTS profile: one unmodified
BTS Saving Roll remains on a hit, two on a Critical without
Immunity (Critical). Shock's VITA=1 direct-to-Dead effect is ignored;
a failed ordinary Normal Saving Roll can still inflict a Wound.
Silent (-6) concerns conditional Face to Face Dodge Rolls rather
than Saving Rolls; this case does not adjudicate its interaction
with Immunity. The published case is distinct from the AP-only example and does not
rewrite the source BTS/2 profile, resolve target outcomes or grant
protection against Comms Attacks.

**BTS partial-component examples: Immunity (Shock) and Immunity (E/M)**
are two additional rule-derived cases from pinned N5.3 pp. 63–65,
67, 95–96, 177 and 182. They apply the listed Ammunition protection
only to the reviewed component, preserving the other component:

| Exact non-Comms Weapon | Protection | Remaining hit / Critical rolls | Effects retained |
| --- | --- | --- | --- |
| Silenced Pistol, source Ammunition 30 AP+Shock | Immunity (Shock) | 1 / 2 using BTS/2 | AP still halves BTS and can inflict one Wound per failed roll; Shock's VITA=1 direct-Dead effect is ignored |
| E/M CC Weapon, source Ammunition 5 N+E/M | Immunity (E/M) | 1 / 2 using full BTS | Normal can still inflict one Wound per failed roll; E/M's BTS reduction, extra hit roll, Isolated and conditional Immobilized-B effects are ignored |

Neither case removes the Saving Roll or grants immunity to ordinary
Wounds. The Critical counts assume the defender does **not** also have
Immunity (Critical); if that separate protection applies, it removes
the one extra Critical roll. The E/M CC Weapon case does not add an
ARM Saving Roll or grant protection against Comms Attacks. These are
conditional references, not printed Immunity examples, Weapon rewrites
or calculated target outcomes. The Silent reaction/Attribute-Immunity
timing question remains a separate review.

**Silent and Attribute-Immunity timing — unresolved application.**
English N5.3 p. 14 determines MODs and opposing Rolls in Resolution,
then applies Saving Rolls in Effects. Immunity p. 95 lists the relevant
Saving Roll trigger and Attribute-specific Trait protection. Silent p. 175
applies its conditional MOD to a **Face to Face Dodge Roll** inside the
target's ZoC and outside its LoF. The reviewed clauses do not explicitly
settle how that Trait protection applies to the earlier Dodge MOD.
InfinityDB has no adopted ruling for this interaction, and its Saving
Roll examples do not decide it.

Spanish N5.3 pp. 14 and 99 preserve the sequence and activation evidence;
its Silent text on p. 182 says Dodge without the English Face to Face
qualifier. The reference follows the explicit English scope without treating
the Spanish omission as permission to modify every reaction. The supplied
English FAQ v0.0/v0.1 and Spanish FAQ v0.1 contain no direct named
Silent/Immunity entry; that bounded term inventory is not a claim about all
possible or later official rulings. Exact PDF byte identities are retained in
the curated source declarations and source regressions.

`trait:silent-x` owns the visible clarification, primary-source citations,
bilingual note and `review-needed:scope-unclear` marker. Immunity and
Silenced Pistol link to that owner in their ordinary Clarifications sections.
All 23 typed Saving Roll references remain unchanged. The disclosure closes
the local source review; authoritative resolution remains an external
clarification, with final release-matched disclosure acceptance separate.

**AP+T2 CC Weapon versus Immunity (AP)** is the sixth strictly
reviewed Combined Ammunition example. The N5.3 p. 177 Weapon
Chart specifies one ARM/2 Saving Roll using AP+T2 with
Anti-materiel and CC Traits. Immunity (AP) ignores only the AP
component (N5.3 pp. 63, 95–96): the target makes **one
unmodified ARM Saving Roll** per hit, plus one on a Critical
unless Immunity (Critical) also applies. T2 remains fully
effective. Its N5.3 p. 67 Wound distinction **must survive**
the partial Immunity: failure of the hit roll inflicts **2
Wounds**; failure of the **extra Critical roll** inflicts
**1 Wound**. Players must identify the two dice before rolling.
Anti-materiel is an independent Trait, not an additional roll
or extra Wound. These are conditional, source-derived reference
facts, not a printed Immunity example or an executable Wound
calculator. The actual Army AP+T2 Weapon profile retains its
original one ARM/2 Saving Roll and component identity.

**Monofilament CC Weapon versus Immunity (ARM)** promotes the
directly printed N5.3 p. 96, Example 2 into the third
`reviewedWeaponCases` record. The p. 177 chart identifies one
Normal Ammunition Saving Roll with ARM=0 and State: Dead
Traits, not a separate Monofilament Ammunition identity.
Immunity (ARM) ignores **ARM=0** and the **State: Dead
Trait**; the target uses its full ARM for one Saving Roll
on a hit or two on a Critical unless Immunity (Critical)
also applies. Failure of a Normal Ammunition Saving Roll
still has its ordinary consequences; it does **not**
apply the suppressed State: Dead Trait. This is an
explicitly printed example, not a derived rule for
arbitrary State-causing Weapons or an attack calculator.
The source Weapon profile remains unchanged.

**Missile Launcher (Blast Mode) versus Immunity (ARM)**
promotes the printed N5.3 p. 96 **Example 1** as a
fourth typed `reviewedWeaponCases` entry. The p. 187
Weapon Chart distinguishes Blast Mode (EXP, three ARM
Saving Rolls, Circular Impact Template, Anti-materiel)
from Hit Mode (AP+EXP, three ARM/2 Saving Rolls,
Anti-materiel but no Circular Template). The example's
EXP-only description matches **Blast Mode**. With
Immunity (ARM), this mode's EXP is treated as Normal,
so the defender makes one ARM Saving Roll on a hit,
or two on a Critical absent Immunity (Critical).
The listed Impact Template and Anti-materiel Traits
remain source-visible and linked; this example
does not adjudicate their independent effects or
remove template placement. It is **not** a published
Immunity ruling for the AP+EXP Hit Mode, and neither
Army source mode is altered.

**Plasma Rifle versus Immunity (Critical)** is a distinct
*rule-derived* Combined Saving Roll case, not an additional
printed Immunity example. N5.3 p. 67 requires one ARM and
one BTS roll for the underlying Combined Saving Roll and
**one extra ARM roll** on a Critical. With Immunity (Critical)
(p. 95), the Critical-added ARM roll is removed, leaving
**one ARM and one BTS roll**, not zero rolls or two BTS
rolls. The p. 96 printed Immunity (Enhanced) Example 3
continues to describe a different protection and retains
its explicit-PDF classification. The scoped condition is a
non-Comms Plasma Rifle attack with source Normal Ammunition;
this is a reviewed reference, not a general Critical or
Immunity calculator. The Army Weapon's source annotation
remains one ARM + one BTS with one additional ARM on Critical.

**AP+T2 CC Weapon versus Immunity (Critical)** is a
distinct rule-derived and tightly source-scoped case,
not the previously reviewed Immunity (AP) outcome. The
N5.3 p. 177 Weapon Chart defines one ARM/2 Saving Roll
and AP+T2 Ammunition; p. 67 assigns a failed original
T2 hit roll **2 Wounds**, but a failed additional
Critical roll only **1 Wound**. Immunity (Critical)
(p. 95) removes that additional roll entirely, leaving
one ARM/2 Saving Roll; failing that hit roll still
inflicts two Wounds. AP halving and the separately
listed Anti-materiel Trait are not suppressed.
The reviewed `reviewedCriticalCases` collection is
separate from `reviewedCombinedCases` (component
Immunity) and `reviewedSavingRollCases` (multiple
defense Attributes). It does not execute an attack or
infer combinations for unrelated Weapons.

**AP+DA CC Weapon versus Immunity (Critical)** adds a
second exact `reviewedCriticalCases` reference. N5.3 p. 67
explicitly says that an AP+DA Critical requires three
Saving Rolls: **two DA rolls and one Critical-added roll**,
all with ARM/BTS halved by AP. The p. 177 AP+DA CC Weapon
is a non-Comms ARM/2 × 2 profile, with Anti-materiel and CC
Traits. Applying Immunity (Critical) from p. 95 removes
**only the third roll**, leaving **two ARM/2 Saving Rolls**.
It neither cancels DA's original two rolls nor restores
full ARM; Anti-materiel remains independent. This is a
rule-derived conditional reference, not a fifth printed
Immunity example or a generic attack engine. The source
Army profile and component identity remain unchanged.

**Remaining reviewed Combined Ammunition versus Immunity (Critical)**
adds three exact, rule-derived examples from pinned N5.3 pp. 63–65,
67, 95, 177 and 182. The Critical rule adds **one** Saving Roll to
the combined effect, rather than one per component. Immunity (Critical)
removes that extra roll without treating the underlying Ammunition as
Normal or ignoring its effects:

| Exact non-Comms Weapon | Source Ammunition | Ordinary Critical | With Immunity (Critical) | Effects retained |
| --- | --- | --- | --- | --- |
| AP+EXP CC Weapon | 13, AP+Exp | 4 ARM/2 rolls | 3 ARM/2 rolls | AP halves ARM; EXP requires three rolls per hit |
| Silenced Pistol | 30, AP+Shock | 2 BTS/2 rolls | 1 BTS/2 roll | AP halves BTS; Shock inflicts one Wound per failed roll and bypasses Unconscious for VITA=1 targets |
| E/M CC Weapon | 5, N+E/M | 3 BTS/2 rolls | 2 BTS/2 rolls | Normal inflicts one Wound per failed roll; E/M halves BTS and causes Isolated, plus Immobilized-B for HI/TAG/REM/VH targets |

Shock's State effect and both E/M State effects require a **failed**
Saving Roll; Immunity (Critical) alone does not prevent them. N+E/M
adds no ARM Saving Roll. Silent (-6) and Anti-materiel remain linked
source Traits whose separate mechanics are not adjudicated here.
Together with AP+DA and AP+T2, these cases cover one exact Weapon
for every reviewed combined form. They do not establish every Weapon,
Comms Attack, target-specific exception or Critical interaction.
The printed p. 96 Immunity examples retain their separate evidence labels.

**E/M Grenade Launcher versus Immunity (BTS)** adds
another strictly source-derived, *non-Comms* E/M
Weapon case. N5.3 p. 179 shows the E/M Grenade
Launcher with BTS/2 × 2, Non-Lethal, Speculative
Attack and Circular Impact Template; p. 64 defines
the Isolated and conditional Immobilized-B effects
of E/M, and pp. 95–96 define the Immunity exceptions.
For this exact attack, Immunity (BTS) treats E/M as
Normal, reducing two BTS/2 rolls to **one full-BTS
Saving Roll** (three to two on Critical absent
Immunity (Critical)). The E/M State effects are
ignored; the expressly exempt **Non-Lethal**
Trait persists and prevents Wounds. Circular
Impact Template and Speculative Attack remain
independent source Traits: this Immunity reference
does not adjudicate template placement or attack
mechanics. This does not extend to Comms Attacks,
all E/M Weapons, or the unresolved Armed Turret
E/Mitter profile. The Army Weapon profile stays
unchanged and no attack outcome is calculated.

**Oblivion and the Comms Attack exception** adds one
source-scoped `reviewedCommsCases` record. English
N5.3 p. 95 excludes Comms Attacks from normal
Immunity, *except Immunity (State)*; pp. 57–58
identify Oblivion as a Comms Attack with AP
Ammunition, a BTS Saving Roll, Non-Lethal,
and State: Isolated on failed Saving Rolls.
Therefore **Immunity (BTS) does not apply**:
it does not ignore AP's BTS reduction and
does not prevent Isolated from Oblivion.
By contrast **Immunity (State: Isolated)**
prevents that State, but does not cancel the
underlying Saving Roll. The Hacking Program
chart's **B2** is the number of attack dice,
not a Saving Roll count; no roll count or
outcome calculator is inferred. The example
is *derived from two primary rule sections*,
not a printed Immunity example, and does not
generalize to every Comms Attack or other
Hacking Programs. Source Hacking Program
fields and published attributes stay unchanged.

The Skill reference now presents **23
reviewed interactions**: nine Combined Ammunition,
five exact Weapon, two Plasma Combined Saving Roll,
five exact Critical, one Vulnerability and one
Oblivion Comms-exception reference. Chromium at
1440/390/320 px verifies the distinct exception
and semantic links.
Other component-specific Immunities, BTS-based attacks, Comms Attack
rules and conditional State interactions remain unresolved. Do not
extrapolate an evaluator or project outcomes into Weapon profiles.

Sources: N5.3 English PDF printed pp. 95-96; Spanish PDF printed p. 99
(Immunity) and p. 196 (Flash Pulse Weapon Chart); N5.3 Wiki
[Immunity](https://infinitythewiki.com/Immunity) (`oldid=3643`),
[Combined Ammunition](https://infinitythewiki.com/Combined_Ammunition)
(`oldid=3000`), and [Vulnerability](https://infinitythewiki.com/Vulnerability)
(`oldid=3156`). All four numbered N5.3 p. 96 Immunity examples have
their own direct pinned-PDF evidence classifications: Missile Launcher,
Monofilament, Plasma Rifle, and Flash Pulse. The additional combined
Ammunition cases are explicitly marked rule-derived; the named Viral
Vulnerability example remains pinned to the Wiki. Broader precedence
remains open.

### RS-AW-AMMO-003 — Combined Ammunition is explicit composition

**Classification:** source-native relationship semantics.

When Ammunition types are joined with `+`, the rules treat them as one Combined
Ammunition whose component effects apply together. Criticals add one additional
Saving Roll applying the relevant combined effects; the component rules still
determine effects such as defense halving, Saving Roll count, Wounds, and States.

Army may expose a combined expression such as `AP+DA` as its own source
Ammunition row. InfinityDB should preserve that source identity while a curated
rules layer records reviewed component relationships. Canonical composition must
not depend solely on parsing punctuation from a display label when source IDs
and reviewed mappings are available.

Sources:

- Wiki: <https://infinitythewiki.com/Combined_Ammunition>
- PDF: Infinity N5 V5.3, printed page 67

### RS-AW-SAVE-001 — Combined Saving Roll is not Combined Ammunition

**Classification:** source-native with a parsing/presentation consequence.

A Weapon may require Saving Rolls against more than one Attribute, represented
by a combined Saving Roll expression such as `ARM+BTS`. This is a different
operation from an Ammunition expression such as `AP+DA`: the former identifies
multiple defense Attributes/Rolls; the latter composes Ammunition effects.

The `+` token is therefore field-scoped syntax. InfinityDB must retain typed
field context when parsing, normalizing, validating, or presenting Weapon
profiles instead of assigning a universal meaning to the character.

**Implemented source-profile pilot (Data processing + Web backend):** N5.3
specifies that a Critical with a Combined Saving Roll adds one Saving Roll
against **ARM**, not one additional roll against every combined Attribute.
All six source profiles for Plasma Carbine, Plasma Rifle, and Plasma Sniper Rifle
(Blast and Hit modes) carry an exact-match `combined_saving_roll` API annotation
with one ARM roll, one BTS roll, and the additional Critical ARM roll. Reviewed
profile signatures live in `config/catalogs/weapon-combined-saving-rolls.json`;
neither the browser nor the API interprets textual separators to infer this
behavior. The annotation is descriptive, and missing/mismatched profile
signatures stay unannotated. It does not change the Normal Ammunition identity
or create `ammunition_composition`.

Sources:

- Wiki: <https://infinitythewiki.com/Combined_Saving_Roll>
- PDF: Infinity N5 V5.3, printed page 67

### RS-AW-AMMO-004 — Reviewed effects belong to canonical Ammunition rules

**Classification:** N5 source-native effects with an InfinityDB typed-fact pilot.

The AP Ammunition rule halves the *applicable* ARM or BTS Attribute; the DA
rule requires two Saving Rolls for each hit. E/M uses BTS/2 and two Saving
Rolls and can cause Isolated after any failed roll, plus Immobilized-B for a
failed roll by an HI, TAG, REM, or VH target. These conditions belong to the
Ammunition rules, not to every weapon bearing the name. The initial
`facts.ammunitionResolution` pilot retains those operations with reviewed
citations and typed State identities, without treating them as executable rules.

For AP, the applicable ARM or BTS is halved and **rounded upward** (for
example, ARM 5 becomes ARM 3); E/M similarly halves BTS for both Saving
Rolls and rounds upward. Halving cannot reduce a positive defense Attribute
below 1. The underlying Saving Roll Attribute still comes from the weapon
profile. These instructions are published as `facts.clarifications` while
`defenseModifier` remains the non-executable `halve` operation.

REA-013 browser acceptance (2026-10-15) verified the existing AP/E/M
round-up examples (5 becomes 3), their weapon-defined Saving Roll
Attributes, and the T2 instruction to distinguish its 2-Wound hit die
from its 1-Wound extra Critical die **before** rolling. The maintained
`facts.ammunitionResolution` continues to preserve all of these
operations independently. At 320 px, the three pages share the
previously tracked 6 px `catalog-tag` layout overflow; this is not a
rules/curation defect.

The reviewed EXP rule requires three Saving Rolls per hit. PARA requires a PH-6
Saving Roll and applies Immobilized-A on failure, but has no effect when a target
has no PH Attribute. T2 inflicts two Wounds for a failed hit Saving Roll; a failed
*additional Critical* Saving Roll inflicts only one Wound. Curated facts
preserve that exception explicitly instead of treating all failed T2 rolls as
identical. Before rolling a T2 Critical's Saving Rolls, identify which die
belongs to the original hit and which to the extra Critical roll; the
results cause different numbers of Wounds. That procedure is also exposed
as a curated clarification, without a die-tracking engine. None of these
operations is calculated by InfinityDB.

For E/M, PARA, Shock, and Stun, the authored `causes-state` edges now point
to the canonical State records already named by `stateEffects`. The curated
validator rejects missing, additional, or mismatched edges. A graph edge
means the Ammunition **can** cause the State under its reviewed conditions;
it does not mean that every hit or failed Saving Roll causes every linked
State. In particular E/M's Immobilized-B is restricted to HI/TAG/REM/VH,
Shock's Dead transition requires VITA 1, and PARA has no effect without PH.
The individual `stateEffects` facts retain those qualifications. These
relationships do not adjudicate Criticals or compose effects between types.

Feuerbach's reviewed `AP+DA` metadata identifies two component rules, but
`ARM/2` and `2` remain the independent, authoritative source profile fields.
Plasma Carbine uses Normal Ammunition and a combined `ARM and BTS` Saving Roll;
there must be no `ammunition_composition` inferred from that notation. The
existing profile/API pilot enforces these different ownership boundaries.

The N5.3 Combined Ammunition example (p. 67) also explicitly combines
Normal (N) and E/M for E/M CC Weapon, source Ammunition ID 5. The reviewed
map links the ordered canonical components; `weapon-property:n-em` explains
potential Normal Wounds and E/M's conditional State effects. The Weapon
Chart still specifies **two BTS/2 Saving Rolls per hit** without an
additional ARM roll. A Critical adds one Saving Roll for the combination,
not one per component. No generic composition engine is introduced.
The separately imported Armed Turret E/Mitter mode lists only one BTS/2
Saving Roll and must not be rewritten based on generic E/M facts.

The EXP definition (English and Spanish N5.3 p. 65; pinned English Wiki
revision 2994) requires all three Saving Rolls even after the first failure
or Unconscious. A Critical adds one roll, not three more; the printed AP+EXP
example (English N5.3 p. 67) applies AP's defense reduction across the
resulting four rolls. A qualifying Immunity (ARM) interaction can instead
treat covered AP+EXP as Normal, as already documented in RS-AW-IMM-001.

T2 has a cross-source wording discrepancy on its base Saving Roll:
English N5.3 p. 67 specifies an **ARM Roll**, whereas Spanish N5.3 p. 67 and
the pinned English Wiki T2 revision 2999 say **Saving Roll** without specifying
the Attribute. All agree that a failed hit roll inflicts two Wounds while
failure of the additional Critical roll inflicts only one. The maintained
source note preserves the discrepancy; InfinityDB does not infer an
Attribute override for individual Weapon profiles from either wording.

Sources:

- Curated Wiki snapshot `wiki-en-20261116-075926`: AP, DA, E/M, EXP, PARA,
  and T2 Ammunition.
- Current N5.3 Wiki: <https://infinitythewiki.com/EXP>,
  <https://infinitythewiki.com/Paralysis_(PARA)_Ammunition>, and
  <https://infinitythewiki.com/T2> (effects and Critical exception).
- Current N5.3 Wiki: <https://infinitythewiki.com/Combined_Ammunition>
  and <https://infinitythewiki.com/Combined_Saving_Roll>.
- PDFs: Infinity N5 V5.3, English printed pages 63-64 and 67;
  Spanish printed pages 64, 66 and 67 (AP/E/M rounding and T2 Critical die
  identification).

### RS-AW-WPN-001 — Canonical Weapon identity and mode profile are separate

**Classification:** source-native with an InfinityDB canonicalization
consequence.

Mixed Weapons can operate as both BS and CC Weapons, and each mode can carry
different Attack Attribute semantics, Range, Burst, Ammunition, Saving Roll
fields, and Traits. Other multi-mode Weapons likewise change profile facts
without becoming unrelated canonical items.

This confirms the current application boundary: canonical Weapon identity may
group reviewed variants/modes, while exact metadata mode/profile rows remain
contextual data. A consumer must select the applicable mode rather than merge
mode fields into one synthetic profile.

Sources:

- Wiki: <https://infinitythewiki.com/Mixed_Weapons>
- PDF: Infinity N5 V5.3, printed pages 68-69

### RS-AW-WPN-002 — Disposable use pools can be shared across Weapon modes

**Classification:** source-native with a future session-model consequence.

For a Disposable Weapon with multiple modes, the Disposable use count is shared
between those modes. Drop Bears and D-Charges are explicit examples: using one
mode consumes from the same limited resource available to the other mode.

Static Weapon profiles should therefore preserve the shared-resource semantic
relationship. A future game/session model must not create an independent use
counter for every metadata mode row.

Sources:

- Wiki: <https://infinitythewiki.com/Traits#Disposable>
- Wiki: <https://infinitythewiki.com/Drop_Bears>
- Wiki: <https://infinitythewiki.com/D-Charges>
- PDF: Infinity N5 V5.3, printed pages 70-71

### RS-AW-DEP-001 — Deployables become independent game elements with profiles

**Classification:** source-native relationship semantics.

Deployable Weapons and Equipment can be placed on the table as game elements
separate from their bearer. Several have their own ARM, BTS, STR, and S values,
and some have their own Weapons, Equipment, Skills, trigger rules, or
representation.

InfinityDB should distinguish ownership/source loadout from the rules identity
and profile of the deployed object. A Deployable is not automatically a
Peripheral, and its table profile must not be flattened into the bearer's Unit
Profile.

Sources:

- Wiki: <https://infinitythewiki.com/Perimeter_Weapons>
- Wiki: <https://infinitythewiki.com/Armed_Turret>
- Wiki: <https://infinitythewiki.com/Mines>
- PDF: Infinity N5 V5.3, printed pages 69-74

### RS-AW-DEP-002 — Delivery Weapons can place another rules object

**Classification:** source-native relationship semantics with a
missing-value/presentation consequence.

Some Weapon profiles primarily deliver or place another game element: Pitcher
places a Deployable Repeater; Mine Dispenser and Drop Bears can place Mines;
Disco Baller places a Disco Ball effect. Their delivery profile can therefore
legitimately have no PS, Ammunition, or Saving Roll value of its own.

Blank/dash attack-effect fields on such a profile are semantic absence, not
automatically incomplete source data. A rules-aware model should express the
`delivers/places` relationship instead of fabricating damage values.

Sources:

- Wiki: <https://infinitythewiki.com/Pitcher>
- Wiki: <https://infinitythewiki.com/Mine_Dispenser>
- Wiki: <https://infinitythewiki.com/Drop_Bears>
- Wiki: <https://infinitythewiki.com/Disco_Baller>
- PDF: Infinity N5 V5.3, printed pages 71-73

### RS-AW-MINE-001 — Runtime representation does not change deployable identity

**Classification:** source-native with an InfinityDB identity consequence.

A Mine may initially be represented by a Camouflaged Marker and later by a Mine
Token when its identity is revealed. That is a runtime representation/state
transition of the same deployed rules object, not evidence for separate
canonical Mine entities.

This follows the glossary distinction between Model, Marker, Token, and the
underlying game element. InfinityDB rules/reference identity should remain
separate from table representation.

Sources:

- Wiki: <https://infinitythewiki.com/Mines>
- Wiki: <https://infinitythewiki.com/Camouflaged>
- PDF: Infinity N5 V5.3, printed page 72

### RS-AW-EFFECT-001 — Weapon/Ammunition effects can depend on target predicates

**Classification:** source-native with a rules-relationship consequence.

Several effects are conditional on target data rather than merely on a hit and a
numeric profile. E/M can impose additional State effects on specified Troop
Types; PARA has no effect on targets without PH; Shock has specific interaction
with VITA 1 and Unconscious-related rules; Sepsitor can affect only eligible
Troopers with Cube or equivalent Equipment.

If InfinityDB exposes these interactions, they should be represented as cited
target/effect predicates tied to rules identities. They must not be promoted to
unconditional static properties of every Weapon occurrence.

The 1.0 Ammunition review confirms that PARA has no Saving Roll or effect for
targets without PH; a failed PH-6 roll causes IMM-A only if the target can make
that roll. Successful Engineer/Dodge recovery does not protect against
re-infliction by a new failed PARA roll during the same Order. Shock causes
one Wound per failed Saving Roll, but the direct-to-Dead exception and
cancellation of Unconscious forms (including Dogged, NWI and Shasvastii-Embryo)
require **VITA 1** and a failed save. The pinned Shock Wiki also excludes
Explode when the target goes straight to Dead without entering Unconscious.
Stun imposes Stunned only after a failed Saving Roll; it automatically fails
an otherwise eligible subsequent Guts Roll unless Courage or equivalent
protection applies. The printed Flash Pulse versus Immunity (BTS) case retains
Non-Lethal and State: Stunned, but does not establish a generic immunity rule
for every Stun weapon. See RS-AW-IMM-001 for that exact exception boundary.

Evidence: English N5.3 pp. 65, 67; Spanish N5.3 pp. 63, 66–67; pinned
English Wiki PARA revision 3419, Shock revision 3074, Stun revision 3420,
and Immunity revision 3643.

Sources:

- Wiki: <https://infinitythewiki.com/Electromagnetic_(E/M)_Ammunition>
- Wiki: <https://infinitythewiki.com/Paralysis_(PARA)_Ammunition>
- Wiki: <https://infinitythewiki.com/Shock_Ammunition>
- Wiki: <https://infinitythewiki.com/Sepsitor>
- PDF: Infinity N5 V5.3, printed pages 64-65 and 73

### RS-AW-DATA-001 — Army Ammunition identity and rules identity are separate layers

**Classification:** source-native data plus InfinityDB rules-reference
interpretation.

Army-derived data already carries Ammunition lookup identities and Weapon
profiles reference those source values. The N5 rules independently define the
semantic identities/effects of the eleven base Ammunition types and the
composition rules for combined forms.

InfinityDB should preserve the Army IDs/labels and map them to reviewed
rules-reference identities rather than rewriting source rows. This follows the
same source-versus-semantic boundary used elsewhere: the shape chosen by Army is
valid provenance but does not force InfinityDB's rules ontology.

Sources:

- PDF: Infinity N5 V5.3, printed pages 63-67
- Source model: normalized/metadata Ammunition tables and Weapon profile
  Ammunition references

## Fireteams

### RS-FT-CHART-001 — Infinity Army Fireteams Charts are the current composition authority

**Classification:** source-native with an InfinityDB source-authority consequence.

The N5 Fireteams rules explicitly state that the official, current Fireteams
Charts are those shown in Infinity Army. The core rules define how to read and
apply a chart, while the chart supplies army/sectorial-specific Fireteam
composition.

InfinityDB should therefore preserve and present imported Army Fireteam-chart
data as the authority for current Unit/profile eligibility. Curated rules data
may explain Fireteam concepts, but must not replace Army chart membership with
a separately reconstructed eligibility list.

Sources:

- Wiki: <https://infinitythewiki.com/Fireteams_Chart>
- PDF: Infinity N5 V5.3, printed page 133

### RS-FT-BASE-001 — Fireteam Type and Fireteam Level are independent concepts

**Classification:** source-native.

`Duo`, `Haris`, and `Core` are Fireteam Types. Fireteam Level is a separate
bonus tier determined from same-Unit / chart-equivalent membership. FAQ v0.1
also clarifies that a Fireteam does not change Type merely because it loses
members.

InfinityDB must keep `type` and level/bonus composition separate. A current
member count can contribute to Level and integrity, but it is not a replacement
identity for the Fireteam Type.

The current curated `rule:fireteam-general` reference also retains the general creation sizes:
Duo has two members, Haris three, and Core three to five. `/fireteams` displays those defaults;
Army-chart conditions remain authoritative for chart-specific eligibility and exceptions.

Sources:

- Wiki: <https://infinitythewiki.com/Fireteams:_Basic_Rules>
- Wiki: <https://infinitythewiki.com/Fireteams_Chart>, N5 FAQ v0.1
- PDF: Infinity N5 V5.3, printed pages 132-135
- FAQ: N5 FAQ v0.1, printed page 3

### RS-FT-TERM-001 — `Linkable` is historical official terminology and modern shorthand

**Classification:** historical-official terminology with a current presentation consumer.

**Scope:** terminology provenance; historical N3 plus current community usage.

`Linkable` was not merely fan terminology: official Human Sphere N3 profile
material used `Linkable` as a descriptor for Troopers participating in
Fireteams. Current N5 instead expresses eligibility through the Army Fireteams
Chart, with Fireteam-specific membership, FTO restrictions, Wildcards,
min/max/required conditions, and notes.

The current curated Fireteam general reference retains `Linkable` with
`historical-official` provenance and presents its meaning in the landing page
Terminology section. It is explanatory reference text, not a universal Unit eligibility
boolean. Glossary and global search project the same definition and provenance.

Sources:

- Historical official PDF: Infinity Human Sphere N3, e.g.
  <https://assets.infinitythegame.net/downloads/hsn3rules/en/v3.2/hsn3rules.pdf>
  (`Linkable` in Unit/Profile material)
- Current rules: <https://infinitythewiki.com/Fireteams_Chart>

### RS-FT-TERM-002 — `pure Fireteam` is community shorthand rooted in N4 Composition Bonuses

**Classification:** historical rule facts and community terminology with a current presentation consumer.

**Scope:** terminology provenance; N4/community usage versus current N5.

N4 officially distinguished Fireteam Size Bonuses from **Fireteam Composition
Bonuses**, with the latter requiring a Fireteam made only from the same Unit
and/or chart entries identified as such. Contemporary player discourse widely
called a Fireteam satisfying that composition condition a **pure Fireteam**.

No current N5 rule term `pure Fireteam` was found in this audit. N5.3 instead
uses a single **Fireteam Level** that increases with the number of same-Unit /
bracket-equivalent members, so the old pure/impure binary is not a faithful
current model.

The current curated Fireteam general reference retains `Pure Fireteam` with
`community-historical` provenance and explains it in the landing page Terminology section.
It is not presented as a current Fireteam Type or authoritative boolean. Glossary
and global search project the same definition and provenance.

Sources:

- Historical official N4 Fireteams Annex:
  <https://downloads.corvusbelli.com/infinity/rules/rules-annex-eng.pdf>
  (`Fireteam Composition Bonuses`)
- Current N5: <https://infinitythewiki.com/Fireteam_Bonuses>
- Community provenance example: Corvus Belli forum archived N4 discussion,
  `Ridiculous Discovery Bonus for Pure Fireteams` (2022)

### RS-FT-CHART-002 — Fireteam chart composition is Army-local contextual data

**Classification:** source-native with an InfinityDB canonicalization consequence.

A Fireteams Chart belongs to an Army or Sectorial and defines its permitted
Fireteams, Types, composition limits, and exceptions. Fireteam eligibility is
therefore contextual to that Army chart rather than an invariant property of a
game-wide logical Unit.

InfinityDB should attach canonical Unit/profile identities to the source chart
occurrence without promoting that occurrence into universal Unit membership.
This follows the same source-context boundary already used for army-specific AVA
and other list-local facts.

Sources:

- Wiki: <https://infinitythewiki.com/Fireteams_Chart>
- PDF: Infinity N5 V5.3, printed page 133
- Source model: Army `fireteamChart`

### RS-FT-CHART-003 — Fireteam min/required values are formation constraints

**Classification:** source-native plus source-data interpretation.

Fireteams Chart minimums, maximums, and required entries govern creation.
FAQ v0.1 explicitly confirms that losing a Trooper required to form the
Fireteam does not itself cancel the Fireteam; the minimum applies when the team
is created.

Observed Army chart data can mark several rows `required: true` while each has
`min: 0`. This corresponds to the chart's asterisk rule requiring at least one
member from the marked set, not every marked row individually.

InfinityDB should model these as creation/formation constraints and required-
choice membership rather than as permanent invariants or one-row mandatory
flags.

Sources:

- Wiki: <https://infinitythewiki.com/Fireteams_Chart>, N5 FAQ v0.1
- PDF: Infinity N5 V5.3, printed page 133
- FAQ: N5 FAQ v0.1, printed page 3
- Source model: Army Fireteam member `min`, `max`, and `required`

### RS-FT-FTO-001 — FTO eligibility belongs to Unit Profile options

**Classification:** source-native with an InfinityDB relationship consequence.

`FTO` stands for **Fireteam Option**. It is an identifier suffix on Unit Profile
options rather than a Skill, Equipment item, or rule with effects of its own.

`FTO` stands for **Fireteam Option**. It is an identifier suffix on Unit Profile
options rather than a Skill, Equipment item, or rule with effects of its own.

When a Fireteams Chart lists a Unit as `FTO`, only Unit Profile options carrying
FTO in the option name can join that Fireteam. A more specific chart term such
as `FTO-2` restricts eligibility to that specific option.

A Fireteam member relation resolved only to a Unit identity is therefore
insufficient to express all N5 eligibility. InfinityDB should preserve the
source chart wording and, when materializing Fireteam relationships, resolve
FTO restrictions against applicable source option/loadout identities.

Sources:

- Wiki: <https://infinitythewiki.com/Fireteams_Chart>
- PDF: Infinity N5 V5.3, printed page 133

### RS-FT-WILD-001 — Wildcard is an Army-local Fireteam eligibility relationship

**Classification:** source-native relationship semantics.

A Wildcard can join any Fireteam permitted by the applicable Army's chart,
subject to the maximum shown for that Wildcard entry. `Wildcard` therefore
describes a relationship between an Army chart entry and its Fireteams, not an
intrinsic cross-Army Characteristic of the Unit.

InfinityDB should keep Wildcard eligibility scoped to the source Army/chart and
must not infer universal Fireteam eligibility from a Unit being a Wildcard in
one context.

Sources:

- Wiki: <https://infinitythewiki.com/Fireteams_Chart>
- PDF: Infinity N5 V5.3, printed pages 133 and 137

### RS-FT-LEVEL-001 — Bracket terms define Fireteam-Level equivalence, not Unit identity

**Classification:** source-native with an InfinityDB identity consequence.

Fireteam Level is based on the number of members considered to belong to the
same Unit. For this calculation, the rules also treat Troopers with the same
term in brackets (or equivalent chart note) as belonging to the same Unit.

This equivalence is scoped to Fireteam bonus calculation. A chart label such as
`(Morat)` or `(Fennec)` must not merge the underlying Units in InfinityDB's
logical-Unit layer or become a generic Unit alias. It is a Fireteam-context
equivalence relationship.

**Reviewed exception (REA-034):** Five CORE members do not imply
Level 5 or Level 4. The published N5.3 Morat Case 2 (3 matching Vanguard,
Kyosot, Zabuk) qualifies for Level 3 and cumulative bonuses through
Level 3. Both English p. 138 and Spanish p. 142 examples incorrectly
include Level 4's +1 BS/CD; the corresponding tables reserve it for
four equivalent members (English pp. 135?136; Spanish pp. 139?140).
InfinityDB publishes the table interpretation and labels the unresolved
printed example contradiction in `facts.sourceNotes`. Do not reinterpret
Unit identity or create a Fireteam-specific bonus override from the
example; await a scoped official correction.

Sources:

- Wiki: <https://infinitythewiki.com/Fireteam_Bonuses>
- Wiki: <https://infinitythewiki.com/Fireteam_Examples>
- PDF: Infinity N5 V5.3 English pp. 135?136/138, Spanish pp. 139?140/142

### RS-FT-NOTE-001 — Fireteam chart notes can override general Fireteam rules

**Classification:** source-native with a source-preservation consequence.

The Fireteams Chart rules explicitly allow additional conditions for creation or
operation, and state that these notes take priority over the General Rules of
Fireteams.

Army Fireteam descriptions/observations are therefore potentially rule-bearing
context rather than disposable display text. InfinityDB should preserve and
surface them with the relevant chart entry. Structured interpretation should be
reviewed and use-driven rather than inferred automatically from arbitrary note
text.

The current chart read model recognizes the complete Army observations
`No Wildcards` (Next Wave, Team Achilles Fireteams) and
`No Wildcards Special Fireteam` (Invincible Army, Forward Fireteams) as explicit
exclusions when combining Wildcard rows. Both occur in the pinned September 29
Army archive, source revision `7.26246.158`. Other observations remain
uninterpreted by this decoder; an unrecognized note does not prove eligibility.
See [the data model](data-model-army.md#fireteams) for the publication contract.

Sources:

- Wiki: <https://infinitythewiki.com/Fireteams_Chart>
- PDF: Infinity N5 V5.3, printed page 133
- Source model: Army Fireteam chart `desc` / team `obs`

### RS-FT-ELIG-001 — Chart eligibility and current runtime eligibility are different scopes

**Classification:** source-native with an InfinityDB presentation consequence.

A Fireteams Chart states which Troopers/options may form a Fireteam, while the
general Fireteam rules can prevent otherwise chart-eligible Troopers from
joining or remaining in one because of current State, representation, role, or
other runtime conditions.

InfinityDB should describe static/reference information as **Fireteam chart
eligibility**. It should not claim that a listed Trooper is unconditionally
"able to Fireteam" in every game state, nor should it try to derive current
runtime membership from static Army data.

Sources:

- Wiki: <https://infinitythewiki.com/Fireteams:_Basic_Rules>
- Wiki: <https://infinitythewiki.com/Fireteam_Integrity>
- PDF: Infinity N5 V5.3, printed pages 132-134

## Command

### RS-CMD-TOK-001 — Command Tokens are player/match resources

**Classification:** source-native with an InfinityDB data-boundary consequence.

Command Tokens represent command-and-control resources available to a player.
The core Command rules normally give each player four for the match. Strategic,
Executive, and Operational are use modes for that same resource rather than
different token identities.

InfinityDB now publishes `rule:command-tokens` as a General Rules overview
for Strategic, Executive and Operational use, with exact N5.3 pp.128–129
timing, recipient and Reactive-Turn restrictions. The pre-existing
`rule:command-token-strategic-use` remains separately linked.
A current token balance is not an invariant Unit/Profile/catalog fact;
actual availability and expenditure belong to a constructed-list/game-session
context. The overview is reference prose, not a token-use evaluator.

Sources:

- Wiki: <https://infinitythewiki.com/Command_Tokens>
- PDF: Infinity N5 V5.3, printed pages 128-129

### RS-CMD-TOK-002 — Static catalog facts can modify a session resource conditionally

**Classification:** source-native relationship semantics.

Some static profile/catalog facts interact with Command Tokens only when their
game/list conditions apply. A Lieutenant option can provide `+1 Command Token`
when that Trooper is selected as the Lieutenant. Counterintelligence modifies
specific effects of the opponent's Strategic Use of a Command Token. During
its owner's first Turn, Counterintelligence reduces the opponent's attempted
two-Order removal to one, or, alternatively, allows its owner to spend up to
two Command Tokens despite the opponent's one-token restriction. The removal
option itself requires more than ten Regular, Irregular, and Tactical Orders
(excluding Troopers in Hidden Deployment or off-table via Airborne Deployment);
neither effect grants the opponent an additional token.
These are alternate conditional protections, not unconditional extra resources.

InfinityDB should preserve the source Skill/profile facts and may curate these
relationships for explanation or search. It should not materialize their
resulting match resource as an unconditional property of the logical Unit.

The September 29 pinned Army snapshot assigns source-119 Lieutenant
`245/TEXT:+1 Command Token` to **30** loadout options. N5.3 p. 99
defines this as one additional Command Token for the **match when
that Trooper is chosen as Lieutenant**. It is conditional on Army List
selection and must not be projected to all options for the parent Unit.
A separate `246/TEXT:+1 Order` annotation appears on **53**
Lieutenant loadout options; N5.3 p. 99 states that it creates
**two Special Lieutenant Orders per Turn** rather than one, not
a new Regular Order. Both exact Army signatures are pinned by
a source-only regression, and neither has yet been promoted
to a typed per-occurrence usage index.

Sources:

- Wiki: <https://infinitythewiki.com/Command_Tokens>
- Wiki: <https://infinitythewiki.com/Lieutenant>
- Wiki: <https://infinitythewiki.com/Counterintelligence>
- PDF: Infinity N5 V5.3, printed pages 90, 99, and 128-129

### RS-CMD-RES-001 — Command Tokens and Orders are distinct resource domains

**Classification:** source-native.

Command Tokens can be spent together with or act upon Orders, but they are not
Order types. A normal Coordinated Order spends one Command Token plus one Regular
Order. Separately, NCO operates on Special Lieutenant Orders by replacing them
with Tactical Orders; it does not turn them into Command Tokens.
Lieutenant `+1 Order` refers to a second *Special Lieutenant Order*
each Turn, whereas Lieutenant `+1 Command Token` affects the
player's separate Command Token pool for the match (N5.3 p. 99).

InfinityDB should therefore keep Command-resource semantics separate from
Training and generated Order semantics. Cross-links may describe interactions,
but one resource vocabulary must not be used as the storage/type system for the
other.

Sources:

- Wiki: <https://infinitythewiki.com/Command_Tokens>
- Wiki: <https://infinitythewiki.com/Coordinated_Orders>
- Wiki: <https://infinitythewiki.com/NCO>
- PDF: Infinity N5 V5.3, printed pages 104 and 128-131

### RS-CMD-CO-001 — Coordinated Order participation is runtime/session context

**Classification:** source-native with an InfinityDB relationship-boundary
consequence.

A Coordinated Order temporarily activates a selected set of up to four Troopers.
The set exists for that Order and is constrained by current list/game context:
participants must share a Combat Group and Training, and runtime rules exclude
such cases as Peripherals/Controllers and Fireteam members.

InfinityDB should not materialize "coordinated with" as a persistent Unit or
profile relationship. Combat Group membership of a constructed list and actual
Coordinated Order participation belong to a future list/session layer.

Sources:

- Wiki: <https://infinitythewiki.com/Coordinated_Orders>
- PDF: Infinity N5 V5.3, printed pages 129-131

### RS-CMD-CO-002 — Coordinated Order eligibility reinforces Training semantics

**Classification:** source-native with a source-representation consequence.

Participants in one Coordinated Order must have the same Training
(`Regular`/`Irregular`). This is a rules-domain predicate over Training, not over
membership in a Skill catalog.

Army-derived data can validly expose `Regular` through a skill-like compatibility
structure. InfinityDB should preserve that source occurrence for provenance while
resolving the semantic concept to Training when interpreting rules relationships
such as Coordinated Order eligibility.

Sources:

- Wiki: <https://infinitythewiki.com/Coordinated_Orders>
- PDF: Infinity N5 V5.3, printed page 129

### RS-CMD-CO-003 — Shared Skill identity does not require a shared implementing item

**Classification:** source-native with a catalog-model consequence.

Coordinated Order participants declare the same sequence of Skills, but they can
perform the same Skill in different ways. In a coordinated BS Attack, for
example, different Troopers may use different Weapons or Equipment while still
sharing the `BS Attack` declaration.

InfinityDB should therefore keep action/Skill identity separate from the
Weapon/Equipment used to perform that action. Reviewed relationships may connect
those domains without collapsing their canonical identities.

Sources:

- Wiki: <https://infinitythewiki.com/Coordinated_Orders#Coordinating_Skills>
- PDF: Infinity N5 V5.3, printed pages 129-130

### RS-CMD-FT-001 — Command-based Fireteam creation does not redefine chart eligibility

**Classification:** source-native cross-domain relationship semantics.

Operational Use of a Command Token can create a Fireteam, but the selected
Trooper must meet the Army Fireteam Chart Requirements. The Command rule is a
runtime creation mechanism; it does not add chart eligibility or alter the
Army-local composition authority.

InfinityDB should keep imported Fireteam chart eligibility independent from
Command Token/session state. A future play aid can cross-link the creation
mechanism to Fireteam rules without merging the domains.

Sources:

- Wiki: <https://infinitythewiki.com/Command_Tokens#Command_Tokens:_Operational_Use>
- Wiki: <https://infinitythewiki.com/Fireteams_Chart>
- PDF: Infinity N5 V5.3, printed page 129

## Movement

### RS-MOV-ATTR-001 — MOV is an ordered two-part movement allowance

**Classification:** source-native with an InfinityDB persistence/presentation
consequence.

The MOV Attribute normally contains two positionally meaningful values. The
first value is used the first time the Trooper moves in an Order; a second Move
uses the second value. The rules express those values in inches.

InfinityDB should preserve `move_1` and `move_2` as an ordered pair rather than
collapse them into a single speed value. The current source-native metric
storage and optional browser conversion to inches are representation choices
around those facts; conversion must not change which value is first or second.

Sources:

- Wiki: <https://infinitythewiki.com/Movement_Module>
- Wiki: <https://infinitythewiki.com/Move>
- PDF: Infinity N5 V5.3, printed pages 27-29

### RS-MOV-LABEL-001 — Movement is a cross-domain Label, not a declaration category

**Classification:** source-native with a curated-data consequence.

`Movement` classifies Skills/AROs whose use is movement. It is independent from
the declaration category that determines Order expenditure. Move is a Basic
Short Skill, ordinary Jump and Climb are Long Skills, and other rules can modify
those categories while the action remains Movement.

InfinityDB should keep the curated `movement` Label separate from
`declaration-category` facts. Label membership should be reviewed/cited
rather than inferred from a Skill name or from Basic Short/Short/Long/ARO
classification.

Sources:

- Wiki: <https://infinitythewiki.com/Moving_and_Measuring>
- Wiki: <https://infinitythewiki.com/General_Movement_Rules>
- Wiki: <https://infinitythewiki.com/Labels>
- PDF: Infinity N5 V5.3, printed pages 27-31

### RS-MOV-PARAM-001 — Parenthetical movement distances modify a Skill, not MOV itself

**Classification:** source-native with a parsing/curated-parameter consequence.

Ordinary Jump and Climb use the first MOV value plus a rules-defined bonus. In
N5.3 that bonus is normally 2 inches. When the applicable Skill is listed in the
Unit Profile with a distance in round brackets, the listed distance replaces
that normal bonus; it is not the total movement distance and does not replace
`move_1` or `move_2`.

Super-Jump and Climbing Plus further modify how Jump/Climb can be declared and
performed without rewriting the base MOV Attribute. InfinityDB should therefore
keep a movement-distance extra attached to its Skill occurrence and describe it
with Skill-specific parameter semantics rather than treating it as a generic
profile-stat modifier.

Sources:

- Wiki: <https://infinitythewiki.com/Jump>
- Wiki: <https://infinitythewiki.com/Climb>
- Wiki: <https://infinitythewiki.com/Super-Jump>
- Wiki: <https://infinitythewiki.com/Climbing_Plus>
- PDF: Infinity N5 V5.3, printed pages 32-35

### RS-MOV-CAP-001 — MOV is not a complete mobility classification

**Classification:** InfinityDB-derived interpretation from source-native movement
semantics.

MOV provides the base movement allowances used by the rules, while Skills,
States, and table geometry can change which routes/surfaces are available, how a
movement action is declared, or how far a particular Jump/Climb can travel.
Consequently two Troopers with the same MOV pair can have materially different
movement capabilities.

InfinityDB should present MOV as the source profile Attribute and relate relevant
Skills/Equipment/States where useful. It should not infer a single authoritative
`mobility` or `speed` score from MOV alone.

Sources:

- Wiki: <https://infinitythewiki.com/General_Movement_Rules>
- Wiki: <https://infinitythewiki.com/Jump>
- Wiki: <https://infinitythewiki.com/Climb>
- Wiki: <https://infinitythewiki.com/Super-Jump>
- Wiki: <https://infinitythewiki.com/Climbing_Plus>
- PDF: Infinity N5 V5.3, printed pages 27-35

## Terrain and Scenery Structures

### RS-TS-SCOPE-001 — Special Terrain is optional table context

**Classification:** source-native with an InfinityDB data-boundary consequence.

Special Terrain is optional battlefield configuration agreed before play. Each
Special Terrain area has a Type of Terrain and at least one additional
characteristic from Difficult Terrain, Saturation, or Visibility Conditions;
its effects depend on the Trooper's relationship to that area on the table.

InfinityDB may use these rules to explain profile Skills, Equipment, and
cross-domain relationships, but a selected Special Terrain zone is not an
intrinsic Unit/Profile/Army fact. Actual zone placement and current effects
belong to scenario/table/session context.

Sources:

- Wiki: <https://infinitythewiki.com/Terrain_and_Scenery_Structures>
- PDF: Infinity N5 V5.3, printed page 143

### RS-TS-TYPE-001 — Type of Terrain is a finite parameter vocabulary

**Classification:** source-native with a profile-parameter consequence.

The current Types of Terrain are Aquatic, Desert, Mountain, Jungle, and Zero-G.
The Terrain Special Skill uses those same identities as its profile parameter.
When several Types are listed, one is chosen when the Trooper is placed on the
table; `Terrain (Total)` covers all current Types.

A Terrain parenthetical value is a typed terrain scope/choice, not a Level
or generic text/numeric modifier. The N5.3 source-58 family now retains all
seven exact Army qualifiers as reviewed `terrain-type-applicability` effects:
five fixed single Types, `Aquatic/Jungle` as choose-one-when-placed, and
`Total` as all five current Types. The base Skill still supplies the
movement rules; a variant does not stack additional MOV bonuses. All 1,235
qualified direct source occurrences are accounted for, plus one unqualified
row. SRC-028's unrelated `Religious Troop (Total)` source anomaly remains
unreviewed, without reassigning its annotation to Terrain. This is metadata
for the future Unit-use index, not published roster/terrain resolution.

Sources:

- Wiki: <https://infinitythewiki.com/Types_of_Terrain>
- Wiki: <https://infinitythewiki.com/Terrain>
- PDF: Infinity N5 V5.3, printed pages 116 and 143

### RS-TS-CHAR-001 — Named terrain examples compose independent characteristics

**Classification:** source-native structure with an InfinityDB modeling
consequence.

The rules define Special Terrain using independent characteristics: Type of
Terrain, Difficult Terrain, Saturation, and Visibility Conditions. Named examples
such as Beach, Swamp, Woods, Jungle, Engine Room, or Generator Room are suggested
combinations of those characteristics, not additional canonical Types of
Terrain.

InfinityDB should not infer a permanent terrain taxonomy from the examples. A
future scenario/table record may preserve a named area's display identity while
representing its mechanical characteristics separately.

The current Special Terrain reference publishes all eighteen p. 145 suggested
combinations in a source-value table. Optional difficulty, dashes, conditional
Zero-G and Storm's relative visibility change remain explicit. Players still
agree on their actual areas before play; a suggested row neither creates an
Army/Unit property nor overrides scenario setup. Narrow Gate and Wide Gate
are discoverable aliases of Access Width, whose passage rules remain unchanged.

Sources:

- Wiki: <https://infinitythewiki.com/Terrain_and_Scenery_Structures>
- PDF: Infinity N5 V5.3, printed pages 143-145

### RS-TS-VIS-001 — Visibility Conditions are reusable zone concepts across domains

**Classification:** source-native cross-domain relationship semantics.

The current Visibility Conditions are Low Visibility, Poor Visibility, Zero
Visibility, and White Noise. They can be assigned to Special Terrain, but the
same zone semantics also arise outside terrain: Smoke/Eclipse create visibility
zones and the White Noise Hacking Program creates a White Noise Zone.

InfinityDB should therefore treat these as reusable rules-reference/glossary
concepts rather than creating independent terrain-, ammunition-, and
Hacking-specific identities for the same zone meaning. Whether a zone currently
exists and affects an action remains table/session state.

Sources:

- Wiki: <https://infinitythewiki.com/Visibility_Conditions>
- Wiki: <https://infinitythewiki.com/Smoke_Ammunition>
- Wiki: <https://infinitythewiki.com/Eclipse_Ammunition>
- Wiki: <https://infinitythewiki.com/White_Noise>
- PDF: Infinity N5 V5.3, printed pages 66 and 144-145

## Triumph and Defeat

### RS-TD-SCORE-001 — Objective Points and Victory Points are distinct scoring domains

**Classification:** source-native with an InfinityDB scenario-model consequence.

Victory Points are derived from the Cost of a player's Troopers that are not in
a Null State. Missions and scenarios instead define objectives that award
Objective Points. If both players finish a scenario with the same Objective
Points, Victory Points are used as the tiebreaker.

InfinityDB should therefore keep Cost, Victory Points, and Objective Points as
separate semantic concepts. A scenario reference can relate objectives to their
Objective Point awards, while current Victory Points require Army-list and
runtime-State context and must not be stored as a canonical Unit/Profile value.

Sources:

- Wiki: <https://infinitythewiki.com/Triumph_and_Defeat_Module>
- Wiki: <https://infinitythewiki.com/Terminology#Victory_Points>
- PDF: Infinity N5 V5.3, printed pages 146-147

### RS-TD-RET-001 — Retreat! situation and Retreat! State have different scopes

**Classification:** source-native with an InfinityDB state-model consequence.

The core Retreat! check applies to the player's army as a whole. When the army
enters the Retreat! situation, surviving Troopers normally enter Retreat! State.
The two concepts are not interchangeable: the situation is army/session state,
while Retreat! State is a Trooper State with its own effects and cancellation
rules.

InfinityDB should preserve that distinction in glossary/state relationships.
For example, spending a Command Token can cancel Retreat! State for one Trooper
without cancelling the army's Retreat! situation.

Sources:

- Wiki: <https://infinitythewiki.com/Triumph_and_Defeat_Module>
- PDF: Infinity N5 V5.3, printed pages 146 and 170

### RS-TD-RET-002 — The Retreat! threshold is session/list context, not static army data

**Classification:** source-native with an InfinityDB data-boundary consequence.

Under the core Retreat! rule, the threshold is 25% of the Army Points available
for building the Army List and is compared with the army's current Victory
Points. Troopers not yet placed on the table are treated as survivors for this
check.

The threshold therefore depends on game/list setup plus runtime State. InfinityDB
must not derive a permanent `retreat threshold` from a faction, Unit, or
canonical profile, nor assume that summing imported option Costs alone yields
the current Retreat! status.

Sources:

- Wiki: <https://infinitythewiki.com/Triumph_and_Defeat_Module>
- PDF: Infinity N5 V5.3, printed page 146

## Setting up the Gaming Table

### RS-TABLE-SCOPE-001 — Generic table setup is advisory; scenario setup is scoped data

**Classification:** source-native scope semantics with an InfinityDB presentation
consequence.

The Setting up the Gaming Table section explicitly describes its terrain/layout
guidance as informative and advisable rather than mandatory. Its point-based
table-size recommendations are generic setup guidance. Basic Rules Game Modes
also provide recommended table/deployment dimensions, while an individual
scenario can define its own Forces and Deployment parameters.

InfinityDB distinguishes a generic **recommended setup** from a scenario's
**scenario-scoped setup facts**. The N5.3 `/rules/game-modes` reference now
publishes the six reviewed presets and independent Retreat! thresholds. A future
scenario-aware setup tool may present both, but must never turn generic advice
into universal list-legality rules or overwrite explicit scenario dimensions.

Sources:

- Wiki: <https://infinitythewiki.com/Setting_up_the_Gaming_Table>
- Wiki: <https://infinitythewiki.com/Basic_Rules#Game_Modes>
- PDF: Infinity N5 V5.3, printed pages 6 and 147-148

## Scenarios

### RS-SCN-SCOPE-001 — Core scenarios are first-class 1.0 data; ITS remains an extension scope

**Classification:** InfinityDB scope boundary derived from source-native scenario structure.

The N5.3 Scenarios section contains four introductory missions: `Annihilation`, `Domination`,
`Supplies`, and `Firefight`. Additional official missions exist in ITS. InfinityDB 1.0 must provide
maintained structured definitions and a usable browsable presentation for all four current core
scenarios, including the scenario-defined Skills, roles, elements, scoring, setup, and scoped rule
overlays needed to understand them.

ITS-specific missions, season material, tournament/event procedure, and a historical ITS library are
not 1.0 completeness requirements. They were nevertheless used as architecture evidence so the core
implementation cannot bake in assumptions that would require a second scenario model later.

Sources:

- Wiki: <https://infinitythewiki.com/Scenarios>, N5.3
- PDF: Infinity N5 V5.3, printed pages 149-156
- 1.0 acceptance boundary: `docs/releasing.md`

### RS-SCN-ID-001 — Scenario identity, publication revision, and collection membership are distinct

**Classification:** source-native provenance plus an InfinityDB identity consequence.

The architecture comparison completed on 2026-10-05 covered the complete current N5.3 core set, the
final ITS Season 17 v1.0.2 mission set, and the then-current ITS Season 18 set. Season 17's final
publication contains eleven regular scenarios after `Outbreak` was added during the season, plus five
Direct Action scenarios. Season 18 expands that set to twenty by adding `Data-Harvest`, `Double Bind`,
`Neutralization`, and `The Dig`.

The September 2026 Season 18 hotfix subsequently changed rules inside `The Dig`, `Double Bind`, and
`Crossing Lines` without creating new scenario identities. A scenario title/slug therefore cannot
also identify a particular source revision, and season membership cannot be an intrinsic property of
the scenario identity. InfinityDB must preserve stable scenario identity, authoritative
publication/revision, collection/season membership, and applicability as independent concerns.

Sources:

- Core scenario index: <https://infinitythewiki.com/Scenarios>, N5.3
- ITS Season 17 v1.0.2:
  <https://downloads.corvusbelli.com/infinity/organized-play/its-rules-season-17-en-v1.0.2.pdf>
- ITS Season 18 launch: <https://infinityuniverse.com/en/news/infinity-rules-update-5-3>
- ITS Season 18 September hotfix: <https://infinityuniverse.com/en/news/its18-hotfix-september>

### RS-SCN-STRUCT-001 — Geometry and scoring need structured, parameterized scenario data

**Classification:** source-native scenario structure with an InfinityDB model consequence.

The core scenarios already vary scoring thresholds and Deployment Zone dimensions by Army Points.
`Domination` adds quadrant control scored every Game Round and fixed Console locations, while
`Supplies` places carryable Supply Boxes. ITS broadens the same semantic problem: `Crossing Lines`
gives each player two Deployment Zones and scores Dead Zones per round, while `Provisioning` uses
opposite-corner radius-based Deployment Zones and Safe Areas.

InfinityDB must represent table geometry as typed table-local regions/anchors with dimensions
parameterized by force/table configuration; source diagrams are presentation evidence, not canonical
machine geometry. Objectives likewise need explicit timing, Objective Points/caps, side/applicability,
and typed comparison/threshold semantics where practical. Reviewed prose can supplement unusual
procedures without requiring a complete game-state execution engine. This structured geometry is the
canonical input for the 1.0 core-scenario SVG renderer and later ITS map-generation extensions.

Sources:

- Wiki: <https://infinitythewiki.com/Annihilation>, N5.3
- Wiki: <https://infinitythewiki.com/Domination>, N5.3
- Wiki: <https://infinitythewiki.com/Supplies>, N5.3
- ITS Season 17 v1.0.2 (`Crossing Lines`, `Provisioning`):
  <https://downloads.corvusbelli.com/infinity/organized-play/its-rules-season-17-en-v1.0.2.pdf>

### RS-SCN-FEATURE-001 — Asymmetry and seasonal mechanics are optional scenario features

**Classification:** source-native scenario variation with an InfinityDB composition consequence.

`Critical Intervention` assigns different Attacker and Defender objective sets. `Akial Interference`
uses Common and Private Classified Objectives and scenario-local actions whose effects depend on card
symbols and prior accomplishment. `Crossing Lines` uses no Classified Objectives. Season 18's
`Double Bind` adds selectable Main Objective sets whose choice is tied to the Deployment decision.

A scenario therefore cannot be modeled as one symmetric objective list plus a fixed Classified
count. The stable common structure is scenario + publication + sides + configurations + geometry +
objectives + rules/elements + end conditions. Classified systems, HVTs, custom roles/actions, carried
objects, control areas, selectable objective sets, Reinforcements suitability, season options, and
similar mechanics compose as optional reusable features or collection-scoped overlays. Existing
canonical Skills, Equipment, States, Traits, Labels, and General Rules are referenced rather than
duplicated when a scenario modifies or depends on them.

Sources:

- ITS Season 17 v1.0.2 (`Akial Interference`, `Critical Intervention`, `Crossing Lines`):
  <https://downloads.corvusbelli.com/infinity/organized-play/its-rules-season-17-en-v1.0.2.pdf>
- ITS Season 18 September hotfix (`Double Bind`, `Crossing Lines`):
  <https://infinityuniverse.com/en/news/its18-hotfix-september>

### RS-SCN-SKILL-001 — Scenario-only Skills are scoped Skills, not profile facts

**Classification:** source-native Skill semantics with an InfinityDB scope
consequence.

Domination defines **Hack Consoles** as a Short Skill with the Attack Label.
Supplies defines **Pick Up Supply Boxes** as a Short Skill with the Attack Label.
Their availability is created by the applicable scenario and its requirements;
they are not Skills granted by an Army Unit Profile.

InfinityDB should be able to represent such Skills in the rules-reference
catalog with scenario provenance/scope, declaration category, Labels, and related
concepts. They must not be added to the Army-derived Skill set of every Trooper
who can satisfy the scenario's requirements.

Sources:

- Wiki: <https://infinitythewiki.com/Domination>
- Wiki: <https://infinitythewiki.com/Supplies>
- PDF: Infinity N5 V5.3, printed pages 151-154

### RS-SCN-SPEC-001 — Specialist Troop is a scenario-scoped derived role

**Classification:** source-native contextual relationship semantics.

In Domination, Supplies, and Firefight, Specialist Troop eligibility is defined
for the purposes of that scenario from existing Trooper facts: Doctor, Engineer,
Forward Observer, Hacker, Paramedic, Specialist Operative, or Chain of Command.
Those scenarios also restrict Doctors and Engineers from using Peripherals for
Specialist-Troop tasks.

InfinityDB should therefore treat **Specialist Troop** as a contextual role that
can be derived for a selected scenario, not as another permanent Unit
Characteristic or source Skill. Even when several scenarios share the same
membership rule, the scenario scope must remain explicit so another mission or
season can define it differently.

Sources:

- Wiki: <https://infinitythewiki.com/Domination>
- Wiki: <https://infinitythewiki.com/Supplies>
- Wiki: <https://infinitythewiki.com/Firefight>
- PDF: Infinity N5 V5.3, printed pages 152, 154, and 156

### RS-SCN-ELEM-001 — Scenario objective elements are not Trooper Equipment

**Classification:** source-native domain distinction with an InfinityDB modeling
consequence.

Domination uses Consoles as scenario objective elements. Supplies uses Supply
Boxes, which can be picked up and carried by Models. The fact that a Trooper can
interact with or carry a scenario element does not make that element Equipment
on the Trooper's Unit Profile.

InfinityDB may need a rules-reference identity for an objective element so a
scenario-only Skill or relationship can target it coherently. Such an identity
should remain distinct from the Army Equipment catalog unless the source
actually defines it as Equipment.

Sources:

- Wiki: <https://infinitythewiki.com/Domination>
- Wiki: <https://infinitythewiki.com/Supplies>
- PDF: Infinity N5 V5.3, printed pages 151-154

### RS-SCN-OVERLAY-001 — Scenario special rules are scoped overlays on general rules

**Classification:** source-native scope semantics with an InfinityDB provenance
consequence.

Firefight's Reinforced Tactical Link changes Lieutenant information and
replacement/deployment behavior for that mission. Its Designated Landing Area
modifies Combat Jump and Airborne Deployment behavior. These are scenario-local
overlays: they do not change the canonical definitions of Lieutenant, Open/
Private Information, Combat Jump, or the Airborne Deployment Label.

Scenario-specific reference facts should therefore retain their mission (and,
where applicable, season) scope and link to the general concepts they modify.
InfinityDB must not rewrite static Unit/Profile data or the base-rule record to
make a mission-local exception appear universal.

The 1.0 Firefight review compared N5.3 printed pp. 155–156 with English
N5.2 printed p. 154 and pinned English Wiki Firefight revision 3267. Its
four end-of-game comparisons award **2** Objective Points for more surviving
Specialists, **1** for more enemy Specialists killed, **3** for more enemy
Lieutenants killed, and **4** for more enemy Army Points killed. Ties do not
earn these awards. The sources do **not** define a Classified Objective for
Firefight; no inferred Classified Objective interaction is added.

Shared Killing includes Troopers in Dead, those remaining Null at game end,
and enemy Troopers never deployed as Models or Markers. Reinforced Tactical
Link makes the Lieutenant identity Open, requires deployment before the first
round and permits an on-table replacement without Order expenditure at the
start of the active Tactical Phase when no valid Lieutenant remains.
Designated Landing Area applies table-wide, adds a cumulative +3 Combat
Jump PH modifier and removes the enemy Deployment Zone restriction for
Airborne Deployment-labeled Skills. These exceptions are mission-scoped,
not overrides to the canonical Lieutenant or Combat Jump definitions.
The three-round ending and separate all-Null early ending retain their
distinct Tactical Phase and end-of-Player-Turn timings.

Sources:

- Wiki: <https://infinitythewiki.com/Firefight>
- PDF: Infinity N5 V5.3, printed pages 155-156

### RS-SCN-ANN-001 — Resolve the N5.3 Annihilation 350-point survival typo

**Classification:** reviewed correction of a source-native tabular discrepancy.

The Annihilation mission-objectives table in N5 v5.3 printed page 149 has inconsistent bands for
surviving Victory Points in a 350-point game: 85–150 gives 1 Objective Point, 176–270 gives 3, and
more than 250 gives 4. This leaves 151–175 uncovered and gives two awards for 251–270. The same
column for killed enemy Army Points uses 85–175, 176–270, and more than 270, and the surrounding
game-size rows consistently form contiguous increasing bands.

The Spanish N5.3 Aniquilación table (printed page 153) explicitly gives
85–175 for 1 Objective Point, 176–270 for 3, and more than 270 for 4.
This independently corroborates InfinityDB's existing resolution; it is not
just an inference from the English table's surrounding progression.
The `reviewed-resolution` note retains both published variants so the English
discrepancy is not silently erased. It is not an overlap waiver: maintained
exclusive score ranges must remain unambiguous.

Sources: English N5 Core Rules v5.3 (2026-08-10), printed page 149
(`data/pdf/rules/n5-rules-v5.3-en.pdf`); official Spanish N5.3,
`data/pdf/rules/n5-rules-v5.3-es.pdf`, printed page 153 (Anexos /
Aniquilación). The pilot's setup, Killing definition, and end conditions
are cited to English printed page 150.
The 1.0 review verifies all six source scoring bands (killed enemy Army Points
and surviving Victory Points as **separate** end-of-game measures), the two
Objective Points for killing the enemy Lieutenant, and their exclusively
selected thresholds. The shared Killing definition counts enemy Troopers
entering Dead or remaining Null at game end, and enemy Troopers never deployed
as Models or Markers. The mission normally ends after Game Round three, but
the separate early-ending condition is checked during the active player's
Tactical Phase and finishes at the **end of that Player Turn**. Do not confuse
this all-Null check with the minimum-Victory-Points rule in other scenarios.
The corrected 350-point bands are **not** printed in the English N5.3 table;
they are printed in the official Spanish N5.3 table (p. 153).

**FAQ v0.1 exception (distinct from the core Killing definition):** The
English and Spanish FAQ on printed p. 4 explicitly state that an undeployed
Peripheral (Ancillary) does **not** count as Killed for scenario objectives;
it counts only when deployed and then entering Dead State or remaining Null
at the end of the game. The reviewed FAQ pilot is linked to Annihilation as a
conservative initial scenario scope, without rewriting the shared Killing
record or claiming that the FAQ is limited to Annihilation. The canonical
FAQ ruling has its own original publication and source citations.

### RS-SCN-DOM-001 — Domination keeps scenario-specific SWC and minimum-VP values

**Classification:** source-native game-size values retained by the typed mission reference.

The Domination Forces and Deployment chart in N5 Core Rules v5.3 (2026-08-10), printed page 151,
gives 3, 4, 5, 6, 6, and 8 SWC for 150, 200, 250, 300, 350, and 400 Army Points. The 350-point
6 SWC row differs from the 7 SWC in Annihilation on printed page 150. Neither another mission's
chart nor an inferred Points-to-SWC formula authorizes rewriting Domination's value. The maintained
record retains 6 SWC and a source issue scoped to the 350-point `swc` field.
The English N5.2 chart (printed p. 150) and pinned English Wiki Domination
revision 3264 also print 6 SWC. **The official Spanish N5.3 Domination
chart (printed p. 155) instead prints 7 CAP/SWC at 350 Army Points.**
This is a genuine conflict between current official editions, not simply
a question of why an otherwise consistent chart deviates from a progression.
InfinityDB retains the English-source value of 6 for now, explicitly flags
the conflicting Spanish value, and awaits authoritative clarification rather
than silently treating one language as a universal correction.

The same chart gives minimum Victory Points of 38, 50, 63, 75, 88, and 100 respectively. Printed
page 152 ends the mission at the end of the active Player Turn if the Tactical Phase count of
non-Null Troopers' Victory Points is below that row's minimum. This is distinct from both the
three-Game-Round limit and Annihilation's all-Null condition. The maintained definition keeps literal
thresholds and separate check/finish timings rather than deriving a threshold from Army Points.

Domination's interaction review confirms the two mutually exclusive
round-end Quadrant awards: 1 Objective Point only when both players dominate
the same number and the scoring player dominates at least one; 2 for dominating
more, capped at 6 across three rounds. More than half a Trooper's base must
occupy the Quadrant, and only eligible non-Null Trooper Models/Markers count,
except Shasvastii-Embryo. Equipment markers cannot score. Four Consoles
score at game end for the **last successful** player's Hack, not every
historical success. Hack Consoles is restricted to qualifying Specialists in
Silhouette contact, with repeatable Normal WIP rolls (+3 for Hackers), and
Doctors/Engineers cannot delegate Specialist tasks to Peripherals.

Source: `data/pdf/rules/n5-rules-v5.3-en.pdf`, N5 v5.3 printed pages 150–152. Domination's
objectives, control rules, Consoles, and Hack Consoles are on page 151; Specialist eligibility
and the Peripheral restriction are on page 152.

### RS-SCN-SUP-001 — Supplies places outer boxes 8 inches from the table edges

**Classification:** source-native scenario geometry confirmed by written rule and diagram review.

The Supply Boxes paragraph in N5 Core Rules v5.3 (2026-08-10), printed page 153, places two outer
boxes on the center line 8 inches from the table edges, with a third box at the table center. The
300/350/400-point illustration on printed page 154 includes a 12-inch guide ruler, but the outer
Supply Box marker is visibly closer to the table edge than that guide distance. The 12-inch label is
therefore not the Supply Box placement dimension. The 200/250-point and 150-point illustrations also
show the 8-inch placement.

Infinity scenario distance language is interpreted edge-to-edge unless the source explicitly names a
center/reference point. Therefore the maintained geometry places each outer Supply Box so the nearest
edge of its 25 mm marker is exactly 8 inches from the table edge; the marker center is farther inboard by
its 12.5 mm radius. The maintained definition carries no Supplies placement source issue.

The structured scoring reference separately
preserves the three additive end-of-game objectives: 2 points per controlled box, 2 for more
controlled boxes than the opponent, and 2 extra for all three. Control requires a Model carrier,
excludes Null carriers and enemy Model contact, and is distinct from the pickup/carriage procedures.
These are scenario-local reference facts, not permanent Unit/Profile capabilities or stored match
state.

The final 1.0 interaction review corroborates the maintained text with English
N5.2 p. 152 and pinned English Wiki Supplies revision 3266. A qualifying
Specialist may use Pick Up Supply Boxes as an Attack Short Skill without a Roll
when touching an uncarried Token, any Null Model with a box, or an allied
Normal Model with a box. Only Models carry boxes, at most one per Specialist;
the Token stays on the table when its carrier becomes Null. At game end,
control requires a non-Null Model carrier not touching an enemy Model.
The three scoring awards are additive but are all checked at game end,
not when a box is picked up. Shared Specialist qualification excludes
delegating the task to Doctor/Engineer Peripherals. The three-round end
condition and the Tactical Phase minimum-VP check (ending at the Player
Turn's end) stay distinct. No game-state tracker or unconditional effect
relationship is implied by these mission-local rules.

Source: `data/pdf/rules/n5-rules-v5.3-en.pdf`, N5 v5.3 printed pages 153–154. Page 153 owns
objectives, placement prose, pickup, carrying, control, and the deployment-contact restriction;
page 154 owns Specialist eligibility, the Peripheral restriction, and end conditions.

### RS-SCN-FF-001 — Firefight compares combat metrics and retains mission-local overlays

**Classification:** source-native scenario reference facts with scoped overlay ownership.

N5 Core Rules v5.3 (2026-08-10), printed page 155, awards Firefight 2 points for more surviving
Specialist Troops than the opponent, 1 for killing more Specialist Troops, 3 for killing more
Lieutenants, and 4 for killing more Army Points. The maintained definition records four distinct
strict-greater metrics and end-of-game awards, retaining the scenario Killing and Specialist
definitions as ordered rules rather than deriving them from static profile fields.

Reinforced Tactical Link makes Lieutenant identity Open Information, requires the Lieutenant on
the table at the beginning of the first round as a Model or Marker, and provides a Tactical Phase
replacement procedure for an undeployed or Null Lieutenant. It does not justify adding an Isolated
replacement trigger absent from that scenario text. The new Lieutenant must be on the table and
its identity remains Open Information.

Designated Landing Area gives Combat Jump a cumulative +3 deployment PH modifier across the whole
table and lets Troopers with an Airborne Deployment-labelled Skill ignore the enemy Deployment
Zone prohibition. These overlays remain Firefight-local; canonical Lieutenant and Combat Jump
facts are unchanged. The scenario finishes after the third Game Round or at the end of a Player
Turn following an all-Null Tactical Phase check, without a minimum-VP chart.

Source: `data/pdf/rules/n5-rules-v5.3-en.pdf`, N5 v5.3 printed page 155 (objectives, game-size
chart, special rules, Specialist eligibility, and endings) and page 156 (deployment diagrams).

## Quick Reference Charts

### RS-QR-PROJ-001 — Quick-reference charts are derived projections of owning rule facts

**Classification:** source-native presentation structure with an InfinityDB
architecture consequence.

The N5 Quick Reference section reorganizes Weapon profiles, Ammunition effects,
declaration categories, Hacking Programs, Skill tables, restrictions, Fireteam
bonuses, and Retreat!/Loss of Lieutenant rules into compact charts. It does not
define a second independent identity for those concepts.

InfinityDB should likewise generate reference tables from canonical Army facts
and curated semantic relationships where possible, rather than duplicate the
same facts in chart-specific records. A chart may have its own column/order/view
configuration, but its rows should remain projections of the owning entities and
relationships.

Sources:

- Wiki: <https://infinitythewiki.com/Quick_Reference_Charts>
- PDF: Infinity N5 V5.3, printed pages 176-195

### RS-QR-WPN-001 — Weapon and Ammunition charts are unit-neutral profile projections

**Classification:** source-native presentation structure with a generated-view
consequence.

The Weapon/Alternative Weapon charts project the same typed facts already
identified by the Combat and Ammunition audits: mode, Range MODs, PS, Burst,
Ammunition, Saving Roll Attribute/count, and Traits. The Ammunition summary
projects the effects of Ammunition identities independently of Unit ownership.

InfinityDB can therefore build unit-neutral, filterable Weapon/Ammunition views
from imported Weapon metadata plus curated Ammunition/Trait semantics, while
adding reverse links to Unit/loadout uses. The chart is a presentation of those
facts, not a separate source of canonical Weapon identity.

Sources:

- Wiki: <https://infinitythewiki.com/Weapon_Chart>
- Wiki: <https://infinitythewiki.com/Alternative_Weapon_Chart>
- Wiki: <https://infinitythewiki.com/Ammunition_Summary_Chart>
- PDF: Infinity N5 V5.3, printed pages 176-188 and 193

### RS-SE-CAT-003 — Army's skill-like source bucket is not the rules Skill ontology

**Classification:** source-presentation encoding with a catalog-composition consequence.

The reviewed Army application catalog contains several values in its skill-like source bucket
that current N5.3 does not classify as Common or Special Skills. `Bangbomb`, `GizmoKit`, and
`MediKit` are Equipment; `Regular` is Training; `BTS=3` is a loadout-specific Attribute
override; and `Infinity Team-Ops` is a source marker for Team-Ops presentation. InfinityDB
preserves those raw occurrences for provenance and compatibility but excludes their application
identities from the rules-backed Skill catalog when a valid `rules.db` is available.

For Unit details, the known `BTS=3` occurrence is kept in
the underlying Army Skill-bucket data, but its public
loadout-specific presentation is separated into an
**Attribute overrides** row, not linked to a Skill page.
This preserves the canonical general-profile BTS value
and the exact per-loadout BTS replacement without inventing
an Automatic Skill or ARO. Other ordinary Skill and
Equipment links remain unchanged.

Conversely, rules-native Skills do not need an Army occurrence to be catalog identities. The
current core catalog includes canonical Special Skill `Non-Hackable` with zero
Army uses, just as Common Skills can exist without profile rows. The optional
N4-origin annex now publishes `Request Reinforcements` in the wider Skills
catalog without making it a **core N5** or Army-carried Skill. Unknown future
Army skill-like values remain visible provisionally rather than being dropped.

The cross-domain source classifications are maintained in
`config/catalogs/skill-source-classifications.json`; they are presentation/catalog policy, not
rewrites of the preserved Army snapshot.

Sources:

- Wiki: <https://infinitythewiki.com/Skills_and_Equipment_Module>
- Wiki: <https://infinitythewiki.com/Special_Skills>
- Wiki: <https://infinitythewiki.com/Equipment>
- Wiki: <https://infinitythewiki.com/Unit_Profile>
- Wiki: <https://infinitythewiki.com/Non-Hackable>

### RS-QR-ACTION-001 — Orders/AROs is a cross-domain declaration-category matrix

**Classification:** source-native relationship projection with a validation
consequence.

The Orders and AROs reference chart groups declarable actions by Basic Short,
Short, Long, and ARO while identifying whether the action comes from Common/
Special Skills, Hacking, or Equipment. Declaration category and owning catalog
domain are therefore independent axes.

The N5 declaration-category reconciliation is complete. The pinned N5.3
p. 191 source review verifies all **57 printed rows** (3 Basic Short, 15 Long,
23 Short, 16 ARO) against **42 existing canonical owners**, including all 19
Hacking Program declaration occurrences cross-checked against Army metadata. The PDF-backed source Type is not always the canonical owning kind:
the Equipment-labelled Activate Disco Ball is a Skill, and Look Out! shares the
canonical Look Out identity. Neither case creates a new deployed object.

The player-facing `/orders-aros` page and `/api/orders-aros` endpoint now
project the same **57 printed declaration occurrences** directly from current
core Skill and declarable Equipment `facts.typeIds`, plus Army-backed Hacking
Program metadata. Three source-reviewed Equipment actions (Deactivator,
GizmoKit and MediKit) now have `["short-skill"]` explicitly authored and
validated in their N5.3 core definitions, each citing p. 191. Equipment without
authored declaration types is not implicitly classified. Activate Disco Ball
retains its Skill identity and printed Equipment source Type.
Source-replacement Skill variants are not separate declarations.

The coordinated rules.db/deployed-object publication rebuild changes only
the rules DB fingerprint in the 17-object publication; reviewed deployed-object
identities and delivery paths are unchanged. Promotion retains a recovery
backup and checks the entire 57-row source projection after replacement.

The pinned source table in
`config/validation/orders-aro-object-adjacent-source-review.json` remains
the independent reference for the current declaration-matrix publication
test, not a second runtime chart. The one-use PDF/audit command was retired
in P5.1 after the accepted source-to-runtime parity checks moved into
`tests/test_hacking_program_publication.py`. The matrix is
scoped to unmodified N5 core declarations: it excludes scenario/season overlays,
Reinforcements phase actions, automatic/passive categories, and Deployment-only
categories. It does not calculate whether a declaration is currently legal.
An optional `?scenario=<core-slug>` selection exposes **separate scoped
declarations** from the existing current Core scenario publication and its
`scenario_reference().skills`. Domination contributes `skill:hack-consoles`
(Short Skill, N5.3 p. 151); Supplies contributes
`skill:pick-up-supply-boxes` (Short Skill, p. 153). Annihilation and
Firefight contribute no extra declared Skills. Each scoped row links to the
actual source-cited Skill card in the selected scenario detail, not to an
unscoped Army Skill page. The core 57-row response and core category counts
are unchanged even with a scenario selected. Unsupported and ITS-only
scenario selections are rejected rather than treated as default Core.

The Reinforcements Extra is separately published as an **N4-origin optional
annex reference**. Request Reinforcements is classified as a
`tactical-phase-step`, **outside** the N5 Core Short/Long/ARO chart.
ITS season/revision actions remain independent follow-ups and must not leak
into the Core declaration matrix.

Sources:

- Wiki: <https://infinitythewiki.com/Orders_and_AROs_Reference_Chart>
- PDF: Infinity N5 V5.3, printed page 191

### RS-QR-HACK-001 — Hacking Program charts can be generated from explicit Program/Device data

**Classification:** source-native structured metadata plus rules-derived
relationship semantics.

The Hacking Programs chart and Programs Loaded by Each Hacking Device matrix are
two views of the Program model already established by the Combat audit. Army
metadata also carries structured Hacking Program profile fields and explicit
Device associations, which InfinityDB preserves in `metadata_hacking_programs`.

InfinityDB projects that source structure into the application database for exact Program
profile data, including Device associations, targets, declaration types, PS, Burst, and source
special text. All 12 Programs are also first-class rules/reference identities whose curated
records add reviewed effects and typed Skill/State relationships. The Hacker Skill detail surface
and Program catalog compose those layers without treating Programs as static Unit facts or
inferring Program sets from Equipment display names. Baseline Device associations remain
Army-derived; Upgrade and other source-specific Program availability stays distinct.

**Target-column scope (N5.3 pp. 57–61):** the printed Program-chart
`Target` column identifies a Troop Type when one is specified. A dash is
not a universal statement that a Program cannot affect Troopers:
[[hacking-program:spotlight|Spotlight]] lists no Troop Type yet its detailed
rules allow targets without the Hackable characteristic;
[[hacking-program:cybermask|Cybermask]] affects only its user, and
[[hacking-program:white-noise|White Noise]] places a zone. In the normal
Program detail view, preserve the source-derived dash and explicitly refer
readers to each Program's maintained requirements and effects rather than
substituting an invented target category. This does not change Army `targets`
arrays or model an executable target validator.

Sources:

- Wiki: <https://infinitythewiki.com/Hacking_Programs_Chart>
- Wiki: <https://infinitythewiki.com/Hacking_Device>
- PDF: Infinity N5 V5.3, printed pages 193-194
- Source preservation: `src/infinity_army_data/metadata.py`

### RS-QR-LOOKUP-001 — Source lookup tables can enrich Skill reference without becoming Unit facts

**Classification:** source-native structured metadata with a runtime-scope
consequence.

Martial Arts, Booty, and MetaChemistry are presented as compact tables in Quick
Reference. Army metadata already preserves their structured rows in
`metadata_martial_arts`, `metadata_booty`, and `metadata_metachemistry`.

These rows now drive generated tables on the corresponding Skill detail pages.
Martial Arts rows describe the effects of explicit Levels; Booty and MetaChemistry
rows describe random result outcomes. The latter remain reference/chart data rather
than Unit facts: InfinityDB does not write a rolled result back onto a Unit or
loadout. Conditional result text such as TAG-versus-other-Troop-Type outcomes is
preserved intact until richer typed result semantics are reviewed.

Sources:

- Wiki: <https://infinitythewiki.com/Martial_Arts_Chart>
- Wiki: <https://infinitythewiki.com/Booty_Chart>
- Wiki: <https://infinitythewiki.com/MetaChemistry_Chart>
- PDF: Infinity N5 V5.3, printed page 192
- Source preservation: `src/infinity_army_data/metadata.py`

### RS-QR-REST-001 — The Restrictions Chart is a finite static relationship matrix, not an action engine

**Classification:** source-native cross-domain restriction semantics.

The V5.3 Restrictions Chart explicitly relates profile/rule facts to prohibited
actions or roles: TAG, Motorcycle, Aerial, VH, REM, and Irregular each carry one
or more listed restrictions involving Prone, Cautious Movement, Climb/ladders,
upward Jump, or Lieutenant eligibility.

These are useful explicit relationships for contextual reference and generated
comparison/filter views. InfinityDB can link the affected Troop Type, Training,
Equipment, or Skill to the restricted action/role without attempting to infer a
complete `can declare X` result for arbitrary live game state. This closes the earlier
Unit Profile restrictions research question without creating a live legality engine.

**N5.3 p. 194 source audit (2026-10-30):**
`config/validation/restrictions-source-chart.json` pins all **six** printed
subject rows and **14** explicit negative conditions. Their source wording
was checked against the pinned PDF during the completed 2026-10-30 audit;
the maintained validator now checks the accepted manifest, curated facts and
published projection without retaining the one-use PDF parser. The
source selectors for TAG, VH, and REM have no canonical Troop Type identity in
the current rules registry. Existing `equipment:motorcycle`, `skill:aerial`,
`training:irregular`, `skill:cautious-movement` and `skill:lieutenant`
records retain related clauses. A complete conditional projection of
the chart is now available at `/rules/restrictions`; it is generated
from the source-review manifest, not inferred from the incomplete
generic relation graph. Source-only Troop Type labels are displayed
without fictitious canonical record links.

Two typed-relation limitations are material: Motorcycle's
`restricts-use-of → skill:jump` edge lacks the printed **upwards-only**
qualifier (horizontal/downward Jump remains permitted), while Irregular
Training's `restricts-use-of → skill:lieutenant` describes **selection as
Lieutenant**, not a prohibition on using every aspect of that Skill.
Motorcycle ladder use is a separate source restriction, not an inferred
Climb alias. The publication retains each prohibition, its exact
conditional scope and any reviewed Skill/Equipment/State destination;
a missing edge conveys neither permission nor prohibition. Its source
provenance is English N5.3 p. 194. The read-only projection introduces
no new Unit facts, canonical Troop Type identities or executable
action-legality behavior. Contextual reverse links on the relevant
Skill, Equipment and State detail pages are derived from the same
reviewed publication (`ownerRecordId` / `targetRecordId`), not copied
into independent rules definitions. They point to the exact restriction
row and retain the source's negative-only semantics. Irregular
Training's restriction is discoverable from Lieutenant and the chart,
but no dedicated Training catalog page or verified Unit-level
Irregular occurrence mapping exists.

**Typed condition semantics (2026-10-30):**
`src/infinity_db/restriction_conditions.py` compiles the complete
14-row negative constraint graph with explicit source-subject selectors,
existing owner and target references when present, context scopes, and
five typed operation kinds. `directional-skill-movement` restricts
only upward Jump while mounted; `terrain-traversal` models ladders
without inventing a Skill; `army-role-selection` restricts Lieutenant
eligibility rather than declaring a Skill. The publication carries these
operation qualifiers additively and source parity fails closed on
broadened or missing conditions. The existing `rules.db` relation
graph still has seven absent conventional edges and two generic
relations that cannot express these qualifiers. Do not infer legality
from it; its schema migration remains separate to preserve API
compatibility.

Sources:

- PDF: Infinity N5 V5.3, printed page 194
- Wiki cross-reference: <https://infinitythewiki.com/Unit_Profile#Trooper_Characteristics>

### RS-QR-DEP-001 — Deployable defensive profiles belong to deployed objects, not carriers

**Classification:** source-native profile relationship semantics with a
presentation consequence.

The page-195 Deployable Profiles chart provides ARM, BTS, STR, and S for deployed
objects including Armed Turret, CrazyKoala, Cybermine, Dazer, Deployable
Repeater, Disco Ball, Drop Bears, FastPanda, MadTraps, Mines, and WildParrot.
Current Army Weapon/Equipment metadata already carries a `profile` field for many
of these, and InfinityDB supplies reviewed corrections where source Mine profiles
are omitted.

A generated deployables reference should attach this defensive profile to the
**deployed game element**, keep the originating Weapon/Equipment identity and
carrier/loadout relationship separate, and cross-link the relevant rule and
Unit uses. Deployables need not be forced into one catalog domain merely to share
a profile table.

The V5.3 sources conflict for Armed Turret Silhouette in **both languages**:
English detailed p. 70 and Spanish detailed p. 74 give **S2**, while the
English deployable summaries pp. 74/195 and Spanish p. 203 give **S1**.
Pinned English and Spanish Wiki detailed profiles corroborate S2.
According to the N5.3 English Silhouette chart p. 18, both share a 25 mm
base, but S1 is 25 mm tall versus S2 at 40 mm, affecting LoF and
clearance. InfinityDB retains S2 from the authored detailed profile
and **now displays a source-conflict note** on the Armed Turret Weapon
reference. This is a provisional publication baseline, not an official
precedence or an excuse to rewrite imported data. Do not change the
Silhouette without a scoped Corvus Belli ruling or an accepted, recorded
source-precedence decision (REA-037).

Sources:

- Wiki: <https://infinitythewiki.com/Armed_Turret>
- PDF: Infinity N5 V5.3 English pp. 18, 70, 74, 195; Spanish pp. 74, 203
- Source/correction boundary: `config/catalogs/weapon-overrides.json` and
  `data/curated/rules/n5-core-v5.3.json`

### RS-WPN-PT-001 — Pheroware source variants must not inherit each other’s effects

**Classification:** reviewed Weapon Chart-to-Army source discrepancy and exact-variant relationship.

InfinityDB presents the three Pheroware Tactics (PT) profiles (Endgame, Eraser,
Mirrorball) under the application Weapon slug `/weapons/pt`. They share a chart
classification of **BS Weapon (WIP)**, whereas the imported Army profiles retain
legacy **Technical Weapon** wording. N5 v5.3 explicitly gives **Double Shot** to
**PT: Endgame**: in the Active Turn the user may increase Burst by one, consuming
both Disposable (2) uses. The imported Endgame profile has base B1 and omits
Double Shot. The April 2025 official rules update lists the same Trait revision.

`weapon:pt` supplies only the shared source-classification context. The reviewed
`weapon:pt-endgame` record is linked to numeric Army Weapon source id 203 with
`variantSemantics.inheritance=source`; only the Endgame source variant exposes
its gameplay effects and Double Shot relation. It is not applied to Eraser (204)
or Mirrorball (205). Existing imported source Trait lists remain unchanged;
a linked, cited rule does not imply source metadata has been corrected.

In Weapon-profile Trait rows, reviewed *exact* curated aliases present the N5
canonical Trait name as the link, followed by the original Army label. If the
Army profile already contains both the canonical and legacy names (for example,
Drop Bears' `BS Weapon (PH)` plus `Throwing Weapon`), the row merges those
references into one canonical link. The additional Army spelling is shown only
in Developer Mode, to avoid duplicate or equivalent labels in the player view.
Material rule/source discrepancies remain in separate, player-readable
`facts.sourceNotes` rather than being suppressed. Raw `traits` and
`trait_references.label` remain unchanged in the API. Parameterized
Traits such as `Disposable (2)` retain their source-specific numbers rather than
being displayed as the generic `Disposable (X)` record name.

Sources: N5 v5.3 Weapon Chart p. 182; [April 2025 official rules update]
(<https://infinityuniverse.com/en/news/infinity-n5-rules-update>), Pheroware Tactics
change notice; [archived Wiki Weapon Chart](<https://infinitythewiki.com/Weapons_Chart>).
The N5 PDF source is hash-pinned in `docs/n5-source-history.md` and
`config/validation/weapon-trait-wiki-review.json`. This closes the scoped
Endgame reference gap, **not** the upstream Army/PDF reconciliation.

## Reinforcements

### RS-RF-SCOPE-001 — Reinforcements is a separately scoped annex, not core N5 rules data

**Classification:** source-native source-scope semantics.

The current wiki navigation presents Infinity Reinforcements alongside the N5.3
main sections, and the core N5 V5.3 Game Modes table still names games with
Reinforcements. The detailed Reinforcements page itself, however, explicitly
identifies the material as an official N4 Annex rule with provisional annex
status. The official **ITS Season 18, version 2026.09.01, p. 27** also lists
Reinforcements as an optional tournament Extra and directs players to the
Reinforcements Annex. This establishes current optional-mode applicability,
**not** an edition-verified text of the annex or an unchanged N4 procedure.

InfinityDB publishes a **separate, N4-origin optional Extra reference** in
`reinforcements-extra-n4-reference`, not a silent addition to core N5 rules.
The normal `/rules/reinforcements-extra`, `/skills/commlink` and
`/skills/request-reinforcements` routes explain the available annex text,
clearly disclose its N4 source edition and link the N5/ITS optional-mode
references. The Extra remains usable by player or event agreement; this is
**not** proof that an official N5-specific rewrite or unchanged N4 adoption
exists. The distinction between an optional mode's continued availability
and the edition of its procedures is deliberate.

The maintained audit `config/validation/reinforcements-n5-applicability-review.json`
checks N5.3 p. 6, ITS18 v2026.09.01 p. 27 and both byte-pinned N4 annex PDFs.
It now explicitly permits **labelled historical-source publication** while
retaining `currentN5ProceduresAuthorized: false`. Commlink remains an
Automatic Skill; Request Reinforcements is a **Tactical Phase step**, not an
Order declaration or ARO, and cannot enter the unscoped 57-row core matrix.
The separate `rules.db` collection and generated deployed-object publication
are synchronized, preserving all 17 existing deployed-object definitions.
The reviewed interaction status refers to the **disclosed N4-origin reference
and authored links**, not official certification of N5 gameplay procedures.

Still unresolved: identify an authoritative N5 annex revision or adoption
statement, pin its effective date and edition, and reconcile any differences
before representing those procedures as N5-native. The following RS-RF
sections describe the retained **N4 annex semantics and source/Army modeling
implications**; the exact typed `Commlink (+X)` parameters are published
in the matched v9 rules/deployed-object pair. The pinned-source
Reinforcement Section parity regression confirms that the application's
profiles and loadouts retain their original Army/Section occurrences.
Army-list legality modeling remains separate work.

**1.0 authority decision (V1S-040; 2026-11-04):** Reaffirm the
optional N4-origin reference rather than claiming verified N5-native
procedures. The pinned N5.3 and ITS Season 18 references identify the
mode's continued availability, whereas both hash-pinned annex PDFs
identify N4. A fresh check of the [official Wiki annex](https://infinitythewiki.com/Infinity_Reinforcements) still labels the
detailed rules as originating in N4; no edition-identified N5 annex or
explicit unchanged-adoption ruling was established in this review.
Failure to find one does **not** establish that no such source exists.
The read-only `tools.research.audit_reinforcements_applicability` check at
`ba057539` exited 0 with two current references and two historical
annex PDFs, explicitly reporting N5 procedural publication as
`BLOCKED`. This is source/applicability evidence, not an acceptance
of N5 procedural legality or new execution of browser regressions.
V1S-040 closes as a **documented decision**, with no change to the
curated source, database pair or public wording. Keep
[SRC-030](official-source-clarifications.md#src-030--which-reinforcements-annex-procedures-govern-optional-n5-games)
open for a publisher ruling or new primary publication, and keep
V1S-041 / final release gates open for matched Section, Commlink and
ordinary-browser acceptance **at the time of this source decision**.
No new deferred VD/VR tests are generated by this documentation-only decision.
The later [V1S-041 frozen-pair browser acceptance](https://github.com/frankysan/InfinityDB/blob/add22806258f0d7616fe251e6d77485939de4ce3/docs/v1.0-source-coverage-audit.md#v1s-041-frozen-pair-optional-reinforcements-browser-acceptance-2026-11-07)
closes that browser gate without establishing N5-native authority.

Sources:

- Wiki: <https://infinitythewiki.com/index.php?title=Infinity_Reinforcements&oldid=3614>
- Official N4 annex: <https://downloads.corvusbelli.com/infinity/rules/reinforcement-rules-en.pdf>
- PDF cross-reference: Infinity N5 V5.3, printed page 6
- Current optional-mode cross-reference: `data/pdf/its/its-18-rules-v2026.09.01-en.pdf`,
  version 2026.09.01, printed page 27 (Reinforcements Extra)

### RS-RF-SECTION-001 — Reinforcement eligibility is Army-List section/occurrence context

**Classification:** source-native list relationship semantics with an InfinityDB
application-model consequence.

The Extra divides one Army List into a Main Section and a Reinforcement Section.
Only Unit Profiles explicitly named `Reinforcements (Reinf.)` can be included in
the Reinforcement Section, and those profiles cannot be placed in the Main
Section. Section-specific AVA and deployment rules therefore belong to the
source occurrence/profile context, not intrinsic logical-Unit identity.

InfinityDB may reconcile a Reinforcement source Unit with its standard logical
Unit while retaining the source profile/list occurrence that says where that
variant can be selected. Canonicalization must not turn Reinforcement eligibility
into a universal Unit property.

Sources:

- Wiki: <https://infinitythewiki.com/index.php?title=Infinity_Reinforcements&oldid=3614>
- Source/application context: `army_units`, canonical profile/loadout occurrences

### RS-RF-POOL-001 — A faction Reinforcement Section is a shared pool attached to ordinary Armies

**Classification:** source-native relationship semantics plus InfinityDB
application abstraction.

Each faction has one Reinforcement Section shared by its generic and Sectorial
armies, with its own Units, AVA, and Fireteams Chart. The source Army documents
likewise explicitly link ordinary lists to Reinforcement-list identities, which
InfinityDB materializes in `application_army_reinforcement_parents`.

The application `role = reinforcement` identity is therefore a useful canonical
**catalog Section/pool context**, not evidence of an independently legal Army
List. For these rows, `application_armies.playable` means browser/application
selectability only. Parentage and source occurrence data carry the rules-relevant
meaning.

Sources:

- Wiki: <https://infinitythewiki.com/index.php?title=Infinity_Reinforcements&oldid=3614>
- Application model: `application_armies`, `application_army_reinforcement_parents`

### RS-RF-COMM-001 — Commlink separates a profile Skill from the list capability it grants

**Classification:** source-native Skill and list-level relationship semantics.

`Commlink` is an Automatic, Obligatory Special Skill. A Reinforcements Army List
must contain one Commlink Trooper in its Main Section, and at most one Trooper in
the Army List may possess the Skill. Commlink grants access to `Request
Reinforcements` during the Tactical Phase even if the bearer is Null or has been
removed from the table.

InfinityDB should therefore keep the profile occurrence (`this Trooper has
Commlink`) distinct from the list/session capability that follows from it. The
capability is not lost by mutating the imported profile when the bearer changes
runtime State.

Source:

- Wiki: <https://infinitythewiki.com/index.php?title=Infinity_Reinforcements&oldid=3614>

### RS-RF-PARAM-001 — `Commlink (+X)` is a maximum-Trooper-count parameter

**Classification:** source-native typed parameter semantics.

A positive value in parentheses after Commlink increases the maximum number of
Troopers permitted in the Army List beyond the normal limit of 15. The source
also allows this bonus to combine with other effects that modify that maximum.

The parenthetical value is therefore neither a Skill Level nor a generic MOD to
an Attribute. The optional annex now encodes the pinned Army
`298/TEXT:+1` and `299/TEXT:+2` signatures as
`max-trooper-count-increase` in curated
`variantSemantics.occurrenceParameters`, scoped solely to
`optional-reinforcements-extra-army-list`. The source is reviewed
without inferring list legality or N5-native procedural authority.
The exact reviewed +1/+2 effects are now included in the guardedly
promoted tracked v9 rules/publication pair, without introducing roster-legality
evaluation or claiming independent N5 annex authority.

Source:

- Wiki: <https://infinitythewiki.com/index.php?title=Infinity_Reinforcements&oldid=3614>

### RS-RF-REQ-001 — Request Reinforcements sits outside the normal Order declaration matrix

**Classification:** source-native activation/category semantics.

`Request Reinforcements` is a Special Skill used in its own Tactical Phase step
when the current activation condition is met. The source does not make it a
Basic Short, Short, Long, or ARO declaration performed through the normal Order
expenditure flow.

Rules-reference validation must allow phase-scoped actions to have a different
activation classification instead of treating the absence of a normal
`skillTypes` category as missing data. Generated Orders/AROs views should exclude
or separately identify such actions rather than inventing an Order category.

Source:

- Wiki: <https://infinitythewiki.com/index.php?title=Infinity_Reinforcements&oldid=3614>

### RS-RF-FT-001 — Reinforcement Fireteams combine section-local composition with parent-Army quotas

**Classification:** source-native contextual relationship semantics.

The Reinforcement Section has its own Fireteams Chart and Main/Reinforcement
Troopers cannot be mixed in one Fireteam. At deployment, however, the player must
also obey the selected parent Army List's allowed Fireteam Types and existing
Type limits.

A canonical Fireteam relationship model therefore needs both contexts: the
Reinforcement Section chart controls member/composition eligibility, while the
ordinary Army List remains relevant to allowed Type/count. Neither can be
reduced to an intrinsic Unit flag or a Reinforcement-only chart lookup.

Source:

- Wiki: <https://infinitythewiki.com/index.php?title=Infinity_Reinforcements&oldid=3614>

### RS-EQ-CORE-001 — Equipment interaction review uses the same typed graph as Skills and Traits

**Classification:** source-native Equipment interaction semantics.

The interaction review covers public Equipment identities independently of Skill and Trait
coverage. A reviewed Equipment definition may legitimately have no outgoing gameplay edge when
its rule is self-contained, while Equipment that changes a named action authors the same typed
relations used elsewhere in the graph.

For the first full-catalog Equipment slice, 360º Visor is reviewed with no outgoing relation
because its effect is entirely local to the user's LoF arc. Nanoscreen authors
`imposes-modifiers-on` toward BS Attack because it directly applies a -3 MOD to eligible BS
Attack Rolls. X-Visor authors `modifies-rolls-for` toward BS Attack, Discover, and Suppressive
Fire because it changes the user's negative Range MOD processing for those ranged actions.
Exact numerical and eligibility conditions remain in the Equipment facts rather than being
duplicated on reverse edges.

Sources:

- Wiki: <https://infinitythewiki.com/index.php?title=360º_Visor&oldid=3511>
- Wiki: <https://infinitythewiki.com/index.php?title=Nanoscreen&oldid=3187>
- Wiki: <https://infinitythewiki.com/index.php?title=X-Visor&oldid=3193>

### RS-EQ-CORE-002 — Equipment review distinguishes direct graph edges from contained or deferred rules

**Classification:** source-native Equipment interaction semantics.

Biometric Visor directly changes Discover processing and ignores qualifying Surprise Attack MODs,
so it authors `modifies-rolls-for` toward Discover and `ignores-modifiers-from` toward Surprise
Attack. With Impersonation-1 now canonical, its successful-Discover cancellation also authors
`cancels-state` toward that State. Deactivator likewise authors `ignores-modifiers-from` toward Mimetism, while
its generic ability to remove deployed items and ignore Cover remains deferred until those target
semantics have precise graph identities/relations.

Deployable Repeater and FastPanda explicitly contain a Repeater. InfinityDB models that reuse with
`uses-effects-of` toward the canonical Repeater Equipment definition instead of duplicating the
Hacking Area behavior in each deployable item. Repeater itself is review-complete with its Hacking
Area extension retained as future work because the current relation vocabulary has no precise
network-extension edge. Dazer is similarly review-complete while its Difficult Terrain area remains
deferred. Deployable Cover authors `modifies-rolls-for` toward BS Attack for its variant-specific
Cover MOD handling; its underlying Partial Cover reuse remains queued until Partial Cover is a
canonical rule identity.

Sources:

- Wiki: <https://infinitythewiki.com/Biometric_Visor>
- Wiki: <https://infinitythewiki.com/Dazer>
- Wiki: <https://infinitythewiki.com/Deactivator>
- Wiki: <https://infinitythewiki.com/Deployable_Cover>
- Wiki: <https://infinitythewiki.com/Deployable_Repeater>
- Wiki: <https://infinitythewiki.com/FastPanda>
- Wiki: <https://infinitythewiki.com/Repeater>

### RS-SK-DEPLOY-001 — Deployment and arrival Skills keep State entry distinct from conditional failure effects

**Classification:** source-native Skill/State interaction semantics.

Combat Jump, Decoy, Impersonation, Infiltration, Minelayer, Parachutist, Sapper, and Strategic
Deployment are canonical Skill definitions. State-producing rules author stable `enters-state`
edges: Decoy enters Decoy State, Impersonation can enter its distinct IMP-1 or IMP-2 State according
to the profile variant, and Sapper enters Foxhole State. IMP-1 and IMP-2 remain separate identities
because their Discover transitions differ. Both Impersonation States can enable Surprise Attack,
while Discover reveals Decoy and IMP-2; Biometric Visor carries the special cancellation edge for
IMP-1.

Request Speedball now authors `uses-effects-of` toward Combat Jump, and Strategic Deployment
authors `enables-use-of` toward Forward Deployment. Conditional consequences that the current
graph cannot state precisely remain in the maintained future ledger: failed Infiltration losing
Marker/Hidden Deployment options, temporary loss of Partial Cover during airborne arrival,
Foxhole's Partial Cover semantics, and Minelayer's item-dependent Disposable consumption.

**Infiltration source-specific PH and ReRoll annotations (N5.3 p. 97):**
The Infiltration Roll normally uses PH-3. When the Unit Profile lists an explicit
`PH=X`, the rule applies **X-3** to this Roll, not the Trooper's ordinary PH and
not a general Attribute replacement. The specific `ReRoll PH=X` rule allows
a failed Infiltration Roll to be rerolled using the indicated PH value, with
the second result binding. The general N5 ReRoll rule separately provides
one die rerolled when using the annotated Skill; the five Army
`ReRoll`-only profiles **do not supply an explicit PH=X value**, so no
additional PH replacement is inferred.

The pinned September 29 Army snapshot has **216 direct source-47
Infiltration occurrences**. Exactly **17** have one of five `PH=X`
extras (12, 15, 16, 18 or 19), and **five** have
`277/TEXT:ReRoll`; **21** of the qualified occurrences belong to
profiles and **one** to an option. A source-only regression pins all
22 exact occurrence IDs and owner kinds. They remain unreviewed
occurrence parameters for the variant index until typed semantics and
publication guards are implemented; this source reconciliation changes
neither a Skill definition nor the paired published rules database.

Sources:

- Wiki: <https://infinitythewiki.com/index.php?title=Combat_Jump&oldid=3456>
- Wiki: <https://infinitythewiki.com/index.php?title=Decoy&oldid=3069>
- Wiki: <https://infinitythewiki.com/index.php?title=Decoy_State&oldid=4071>
- Wiki: <https://infinitythewiki.com/index.php?title=Impersonation&oldid=3303>
- Wiki: <https://infinitythewiki.com/index.php?title=Impersonation_State&oldid=3929>
- Wiki: <https://infinitythewiki.com/index.php?title=Infiltration&oldid=3909>
- Wiki: <https://infinitythewiki.com/index.php?title=Minelayer&oldid=4124>
- Wiki: <https://infinitythewiki.com/index.php?title=Parachutist&oldid=4047>
- Wiki: <https://infinitythewiki.com/index.php?title=Sapper&oldid=3286>
- Wiki: <https://infinitythewiki.com/index.php?title=Foxhole_State&oldid=3834>
- Wiki: <https://infinitythewiki.com/index.php?title=Strategic_Deployment&oldid=3137>

### RS-SK-COMBAT-001 — Combat/reaction Skills reuse existing attack semantics without flattening conditional MOD scope

**Classification:** source-native Skill interaction semantics.

Berserk reuses Move and CC Attack as the two actions combined by its Long Skill. Guard enables
CC Attack without the normal Silhouette-contact requirement. The inverse Aerial restriction is owned
by the canonical Aerial definition, which restricts Guard rather than duplicating the same condition
on Guard. Neurocinetics and Total Reaction both alter
BS Attack Burst processing across Active/Reactive Turn contexts, so they author
`modifies-rolls-for` toward BS Attack without turning their turn-specific conditions into universal
BS Attack behavior.

Triangulated Fire reuses BS Attack and explicitly ignores Mimetism MODs. Its broader suppression
of Range and Cover MODs stays in the maintained future ledger because InfinityDB does not yet have
canonical generic Range MOD / Partial Cover targets suitable for those edges. With canonical
Neurocinetics and Total Reaction identities now available, the previously planned
TinBot: Neurocinetics and Armed Turret dependencies are promoted to current `uses-effects-of`
relationships.

Sources:

- Wiki: <https://infinitythewiki.com/index.php?title=Berserk&oldid=3236>
- Wiki: <https://infinitythewiki.com/index.php?title=Guard&oldid=3952>
- Wiki: <https://infinitythewiki.com/index.php?title=Neurocinetics&oldid=3111>
- Wiki: <https://infinitythewiki.com/index.php?title=Total_Reaction&oldid=3147>
- Wiki: <https://infinitythewiki.com/index.php?title=Triangulated_Fire&oldid=3873>

### RS-SK-MOBILITY-001 — Mobility/environment Skills expose only stable cross-rule effects

**Classification:** source-native Skill interaction semantics.

Aerial directly prevents Cautious Movement, prevents Guard from being used against the active
Aerial Trooper unless it is Unconscious, and stops Boost weapons from activating against it.
Those interactions therefore author `restricts-use-of` toward Cautious Movement and Guard, and
`negates-effects-of` toward Boost. The Aerial rule is the source endpoint for the Guard edge so
reverse navigation on Guard correctly reads as being restricted by Aerial. Its Prone and Engaged
prohibitions are modeled explicitly with `prevents-state-entry` relations to those States.

Climbing Plus reuses Climb while changing its declaration timing, and explicitly extends its
vertical-movement effects to Move and Dodge. It therefore authors `uses-effects-of` toward Climb
and `applies-effects-to` toward Move and Dodge. The current `rule:guts-roll` reference
already explains and links the failed-Guts vertical movement exception, but a typed
edge must preserve its *failed-Roll movement* condition rather than imply that
Climbing Plus modifies every Guts Roll. Partial Cover still needs a precise
benefit-suppression relation.

Terrain is a reviewed zero-edge definition at the current graph boundary: its MOV bonus targets
any Movement-labelled Skill and bypasses *matching* Special Terrain movement restrictions.
The canonical `rule:special-terrain` now exists, but a typed edge must retain the
specific Terrain type and restriction-bypass condition instead of implying a generic immunity. Warhorse now authors `negates-effects-of` toward Loss of
Lieutenant and `prevents-state-entry` toward Isolated State. Its Retreat interaction and the exact BS
Attack (-X) modifier form remain in the maintained future ledger rather than being approximated by
over-broad edges.

Sources:

- Wiki: <https://infinitythewiki.com/index.php?title=Aerial&oldid=4040>
- Wiki: <https://infinitythewiki.com/index.php?title=Climbing_Plus&oldid=3993>
- Wiki: <https://infinitythewiki.com/index.php?title=Terrain&oldid=3146>
- Wiki: <https://infinitythewiki.com/index.php?title=Warhorse&oldid=3155>

### RS-SK-MORALE-001 — Morale/behavior Skills separate stable reuse from phase- and situation-scoped effects

**Classification:** source-native Skill interaction semantics.

Courage and Religious Troop both alter Guts Roll and Retreat behavior, but in materially different
ways: Courage optionally lets its user pass a Guts Roll automatically, while Religious Troop
automatically passes and allows a WIP Roll to apply failed-Guts effects. Both ignore the army-level
Retreat situation while remaining affected by Loss of Lieutenant. Both `rule:guts-roll`
and `rule:army-retreat` now exist, with scoped prose links to the Skills. The historical
future ledger still models additional *typed* interactions as planned: optional
versus compulsory Guts resolution and army-level Retreat immunity must not be
flattened into identical or unscoped edges. The old `rule:retreat` placeholder is
not automatically interchangeable with `rule:army-retreat` or `state:retreat`.
Loss of Lieutenant is canonical, but these Skills do not negate it, so their
explicit continued susceptibility remains a fact rather than a special graph edge. Foxhole State explicitly grants Courage, so that existing
planned edge is now a current `uses-effects-of` relationship.

Frenzy grants Impetuous and Limited Cover after its direct-Wound/Dead-State trigger, so it authors
`uses-effects-of` edges to those canonical Skills. When Frenzy grants Impetuous it also cancels
Marker States and prevents re-entry; InfinityDB authors `cancels-state` edges to the currently
modeled Camouflaged, Decoy, and Impersonation-1/2 States while retaining the generic all-Marker
State/prevention semantics in the future ledger. The Wound/Dead trigger also remains deferred until
event-trigger relationships are modeled precisely.

Impetuous authors the stable State interactions that the current graph can represent: it cancels
Prone, Holoecho, and HoloMask and prevents entry into Prone. Its allowed activation combinations,
mandatory Movement-labelled behavior, generic Marker-State prohibition, and Retreat-phase
suppression remain phase- or category-scoped semantics in the maintained future ledger rather than
being approximated by over-broad Skill or State edges.

Sources:

- Wiki: <https://infinitythewiki.com/index.php?title=Courage&oldid=3600>
- Wiki: <https://infinitythewiki.com/index.php?title=Frenzy&oldid=3806>
- Wiki: <https://infinitythewiki.com/index.php?title=Impetuous&oldid=4039>
- Wiki: <https://infinitythewiki.com/index.php?title=Religious_Troop&oldid=3601>

### RS-SK-SURVIVAL-001 — Survivability Skills separate State overrides from conditional recovery outcomes

**Classification:** source-native Skill and State interaction semantics.

Dogged and No Wound Incapacitation both activate as the user enters Unconscious State, override
that State's normal effects, and let the Trooper operate using Normal State behavior. InfinityDB
therefore authors `overrides-effects-of` toward Unconscious and `uses-effects-of` toward Normal.
Dogged additionally sends its user to Dead State automatically in the States Phase, so that stable
transition authors `enters-state`; NWI's additional-Wound and failed-healing Dead outcomes remain
future-tracked because they are conditional rather than automatic Skill transitions.

Remote Presence changes Unconscious into a two-level progression for STR users and changes how
Engineer and GizmoKit recovery removes Wounds, so it authors `overrides-effects-of` toward
Unconscious and `applies-effects-to` toward Engineer and GizmoKit. Dogged and NWI each carry a
Remote Presence-specific activation clause, represented by `applies-effects-to` toward Remote
Presence. Command-Token rerolls and the modified Dead-entry threshold remain deferred until the
graph has precise targets and relation semantics for those rules.

Shasvastii overrides the normal Victory Point consequences of Unconscious State while the game is
in progress, and therefore authors `overrides-effects-of` toward Unconscious. Regeneration has a
stable successful path that cancels Unconscious State, so it authors `cancels-state`. Protheion is
an Automatic CC Special Skill whose recovery/VITA effect is driven by Wounds inflicted through
CC Attack, so it authors `applies-effects-to` toward CC Attack while Wound/VITA event semantics
remain in the future ledger.

Healing prevention, self-use exceptions, Shock interactions, Wound thresholds, and the Shasvastii
Retreat calculation are deliberately not flattened into broader current edges: those interactions
need participant-role, event, ammunition, or army-situation semantics that the current relation
vocabulary does not yet encode safely.

Protheion's profile-listed negative MOD (for example, -3 or -6) applies to the enemy's
Attribute in the Face to Face Roll, not to the user's own CC. The N5.3 FAQ limits its
Wound-to-recovery conversion: failed Saving Rolls beyond those required for the
opponent to enter Dead State have no further effect, so they cannot restore Wounds or
raise VITA. For an Unconscious target that fails two Saving Rolls, only the failure
that sends it to Dead can benefit Protheion. Preserve the printed recovery-before-
received-Wounds sequence and +2 VITA cap without inventing an event resolver or
unconditional relation to Dead State.

Sources:

- English and Spanish N5.3 rules PDFs, printed p. 109 (Protheion).
- N5 FAQ v0.1, printed p. 2 (Special Skills — Protheion).
- Wiki: <https://infinitythewiki.com/index.php?title=Dogged&oldid=3071>
- Wiki: <https://infinitythewiki.com/index.php?title=No_Wound_Incapacitation&oldid=3813>
- Wiki: <https://infinitythewiki.com/index.php?title=Remote_Presence&oldid=3126>
- Wiki: <https://infinitythewiki.com/index.php?title=Shasvastii&oldid=3976>
- Wiki: <https://infinitythewiki.com/index.php?title=Regeneration&oldid=3123>
- Wiki: <https://infinitythewiki.com/index.php?title=Protheion&oldid=3908>

### RS-EQ-CORE-003 — Recovery Equipment authors only stable current-State interactions

**Classification:** source-native Equipment interaction semantics.

MediKit and GizmoKit can both cancel Unconscious State through their successful recovery
procedure, so each authors `cancels-state` toward the canonical Unconscious State identity.
InfinityDB keeps remaining outcome semantics at their natural boundary instead of flattening
them into the cancellation edge. MediKit's failed Roll already authors its direct Dead-State
outcome now that Dead is canonical. Remote Presence owns its GizmoKit recovery modifier through
`applies-effects-to`, while the canonical Tech-Recovery Skill now authors `applies-effects-to`
toward GizmoKit and its reviewed State cancellations. This keeps Tech-Recovery eligibility/effects
on the owning Skill instead of duplicating them on the Equipment record.

Paramedic is a separate Automatic Special Skill. Its rule says that Paramedics are equipped
with MediKits; it does not make Paramedic an alias for the MediKit action or reuse MediKit's
effects as part of the Paramedic declaration. The graph therefore authors `equips-with` from
Paramedic to the canonical `equipment:medikit` record. The inverse MediKit presentation reads
"Provided by: Paramedic", while every link still resolves to the Equipment domain.

Sources:

- Wiki: <https://infinitythewiki.com/MediKit>
- Wiki: <https://infinitythewiki.com/GizmoKit>

### RS-EQ-CORE-004 — Motorcycle restrictions and AI Motorcycle composition are separate semantics

**Classification:** source-native Equipment interaction semantics.

Motorcycle directly prevents use of Climb, upward Jump, and Cautious Movement while mounted, so
it authors `restricts-use-of` edges toward those Skills. Its prohibition on entering Prone is
modeled separately with `prevents-state-entry` toward Prone State.

AI Motorcycle reuses the Motorcycle rules while mounted and Peripheral (Synchronized) rules while
dismounted, so it authors `uses-effects-of` edges toward those canonical identities. With
Transmutation now canonical, the Transmutation (Auto) transition is also a current
`uses-effects-of` edge rather than a queued dependency.

Sources:

- Wiki: <https://infinitythewiki.com/Motorcycle>
- Wiki: <https://infinitythewiki.com/AI_Motorcycle>

### RS-EQ-CORE-005 — TinBot family browsing does not erase exact-variant interactions

**Classification:** source-native Equipment family/variant interaction semantics.

TinBot is a browsing family whose actual gameplay effect is defined by the Equipment or MOD shown
in the exact source variant. Exact variants therefore carry their own reviewed relationships rather
than inheriting one generic TinBot interaction set. Current canonical targets allow TinBot Albedo
to `uses-effects-of` Albedo, TinBot Discover to `modifies-rolls-for` Discover, TinBot ECM Guided to
`uses-effects-of` ECM, TinBot Repeater to `uses-effects-of` Repeater, and TinBot Neurocinetics to
`uses-effects-of` Neurocinetics. A canonical `equipment:firewall` now exists and
`equipment:tinbot-firewall` already links to it in explanatory prose, but its
future typed reuse edge remains unpromoted: source-169's reviewed (-3/-6)
modifier applies to enemy Comms Attacks against the TinBot owner, with
conditional protection and Fireteam sharing governed by their own rules.
A generic unconditional Equipment edge would not establish those conditions.

Source:

- Wiki: <https://infinitythewiki.com/TinBot>

### RS-EQ-CORE-006 — Hacking Device baseline Program grants remain Army-derived

**Classification:** source-native Equipment-to-program semantics.

Hacking Device, Hacking Device Plus, Killer Hacking Device, and EVO Hacking Device are reviewed
Equipment identities, and all 12 Hacking Programs are now first-class rules/reference identities.
The baseline Device-to-Program matrix is structured Army metadata, so InfinityDB generates and
composes those associations instead of duplicating them as curated generic rules edges. Curated
Program records own the reviewed effects and typed Skill/State relationships, while Upgrade and
other source-specific Program availability remains distinct from the baseline Device matrix.

Source:

- Wiki: <https://infinitythewiki.com/Hacking_Device>

### RS-EQ-CORE-007 — Self-contained or parameterized Equipment may review to zero current edges

**Classification:** source-native Equipment interaction semantics.

A reviewed Equipment item does not need an authored outgoing edge when its external semantics are
not representable as one stable target. ECM is parameterized by the attack type and MOD listed in
the Unit Profile, so InfinityDB must not invent one fixed affected Skill. HoloMask and Holoprojector
are reviewed with their HoloMask/Holoecho State-entry interactions retained in the future queue.
Escape System now authors its stable `uses-effects-of` edge to canonical Transmutation, and
SymbioMate likewise authors its stable `uses-effects-of` edge to canonical Immunity; only
conditional or not-yet-canonical parts of those rules remain deferred.

Sources:

- Wiki: <https://infinitythewiki.com/ECM>
- Wiki: <https://infinitythewiki.com/HoloMask>
- Wiki: <https://infinitythewiki.com/Holoprojector>
- Wiki: <https://infinitythewiki.com/Escape_System>
- Wiki: <https://infinitythewiki.com/SymbioMate>

### RS-EQ-CORE-008 — Baggage and Reload have complementary participant requirements

**Classification:** reviewed cross-rule interpretation.

Baggage and Reload describe the same recovery interaction from opposite participant perspectives.
Baggage states the conditions on its holder and the affected Allied Trooper; Reload states the
conditions from the reloading user's perspective. InfinityDB therefore preserves both source
formulations and presents the combined requirement explicitly: the Baggage holder and affected
Trooper must both be in non-Null States, and the affected Trooper must be inside the Baggage
holder's Zone of Control. This is a reviewed composition of complementary prerequisites, not a new
independent game rule inferred from shared wording.

The canonical records keep their distinct identities and relations: Baggage enables Reload and both
can cancel Unloaded State where their requirements and restrictions are satisfied.

**ARO versus phase timing (N5.3 pp. 83, 120):** Reload is a
Short Skill/ARO and still requires ordinary reaction eligibility,
a valid expended or Unloaded item, and a suitable non-Null
Baggage holder inside whose Zone of Control the user stands.
Its effect reaches one allied Trooper per Order. Baggage separately
grants automatic recovery during the States Phase, without a
Reload ARO declaration. This later recovery must not be mistaken
for an extra Reload declaration or used to retroactively restore
deployed weapons in an earlier Order.

**Reactive placement (N5.3 p. 82):** Place Deployable requires LoF
to the Active Trooper in the Reactive Turn. The combination of
Deployable and Perimeter changes placement from Silhouette
contact to a valid location entirely in Zone of Control with a
passable path; it does not waive that reactive LoF requirement.
The placed item arrives at the Conclusion of the Order and can
only operate in later Orders/AROs. The existing FAQ occupied-spot
exception remains independent of the original declaration.

Sources:

- Wiki: <https://infinitythewiki.com/Baggage>, reviewed 2026-09-23
- Wiki: <https://infinitythewiki.com/Reload>, reviewed 2026-09-23

## N5 FAQ v0.1 general clarification curation

### RS-FAQ-V01-002 — Dated general FAQ rulings remain separate from base mechanics

**Classification:** source-backed supplemental interpretation,
reviewed 2026-10-15.

Six newly curated general-gameplay rulings supplement the earlier
Firewall/Ancillary pilots. Their canonical references and printed
FAQ page positions are:

- Skill declaration / target position: `skill:bs-attack` (EN/ES p. 1).
  Choose the target position in Resolution before measuring Range;
  declare the other Skill details, and let the active player choose
  declaration order where necessary.
- Fired Deployables on vertical surfaces: `trait:deployable`
  (EN p. 1, ES p. 2). The Token must have full supporting surface;
  this is not a global alteration of placing other Deployables.
  **Bilingual question-scope difference, checked 2026-10-29:**
  English asks whether a Deployable may be *fired* onto a vertical
  surface; Spanish more broadly asks about *placing* Deployables on
  vertical surfaces. Both answers forbid vertical placement, but the
  broader Spanish question does not silently expand the selected
  English FAQ's topic to every form of placement. Record the differing
  question breadth in provenance, not as conflicting answer text.
- Controller unable to declare: `skill:peripheral` (EN/ES p. 2).
  Controller and Peripherals declare the same Skill; any participant
  who cannot declare it substitutes Idle.
- Camouflaged Marker in Total Cover: `state:camouflaged`
  (EN/ES p. 3). A BS Attack that forces a Saving Roll reveals
  the Marker, but does not hit the covered element.
- Special Dice in Coordinated Orders: `rule:coordinated-orders`
  and `rule:special-dice` (EN p. 2, ES p. 3). Special Dice do
  not alter Burst values and therefore still apply.
- Fireteam required member lost: `rule:fireteam-general`
  (EN/ES p. 3). Chart minimum membership applies at creation;
  the FT Master Special Skill can add its own requirements. **Bilingual
  source omission, checked 2026-10-29:** English FAQ v0.1 p. 3 explicitly
  qualifies the answer with FT Master's own rules; Spanish v0.1 p. 3
  gives the creation-only minimum without that qualifier. N5.3 English
  Fireteam Integrity p. 134 and the separately reviewed
  `skill:ft-master` restriction support keeping that exception visible.
  Spanish does not explicitly deny it, so this is documented as an
  omission in the selection rationale, not a conflicting FAQ citation.
  This does not change which Fireteam conditions cause cancellation.

These entries are absent from the pinned English FAQ v0.0 and
first appear in the available English v0.1 publication. They
use the official 2026-09-01 announcement as the project's
existing date anchor; this does not establish the exact PDF
upload date. The source-specific English/Spanish printed-page
differences are preserved as separate citations.

**Deferred:** The separate FAQ question about Fireteam type after
losing a member has a contradictory Spanish example: a Haris is
described as having two members before and after losing one.
The English example uses three followed by two. Do not infer
the Spanish example was intended to match English silently;
retain this discrepancy for further source review.

Sources: N5 FAQ v0.1 English and Spanish,
`data/pdf/faq/n5-faq-v0.1-en.pdf` and
`data/pdf/faq/n5-faq-v0.1-es.pdf`; comparison to the
pinned English v0.0 PDF under `data/pdf/faq/`.

### RS-FAQ-V00-003 — Original FAQ identity persists through v0.1 republication

**Classification:** source-native historical provenance plus current applicability,
reviewed 2026-10-15.

Eight general clarifications occur in both official English FAQ v0.0 and
English/Spanish v0.1. The same ruling identity is reused. The
`originalPublication` citation points to historical English v0.0;
`selectedCitation` points to current English v0.1, and the Spanish
v0.1 citation retains its own printed page. These are corroborating
sources for one ruling, not independent mechanics or supersession events:

- Prone eligibility: `state:prone` (v0.0 EN p. 1;
  v0.1 EN/ES p. 1). Movement Label allows entry/cancellation,
  except Jump and Berserk.
- Vaulting with Climb/Jump: `skill:climb` and `skill:jump`
  (v0.0 EN p. 1; v0.1 EN/ES p. 1). Both use general
  Movement vaulting rules.
- Direct Template corners: `trait:direct-template`
  (v0.0 EN p. 1; v0.1 EN/ES p. 1). Secondary targets cannot
  be hit by firing around corners beyond the attacker's LoF.
- Occupied Place Deployable position: `skill:place-deployable`
  (v0.0 EN p. 1; v0.1 EN/ES p. 2). Reposition legally
  or lose the Deployable; rolled Deployable weapons are included.
- Multiple Surprise Attack users: `skill:surprise-attack`
  (v0.0 EN p. 1; v0.1 EN/ES p. 2). MODs are
  applied separately, not stacked.
- Sixth Sense plus MSV1: `skill:sixth-sense` and
  `equipment:multispectral-visor` (v0.0 EN p. 2;
  v0.1 EN/ES p. 2). The combined user ignores the -6
  Zero Visibility LoF MOD when attacked through that zone.
- Excess Protheion failed Saves: `skill:protheion`
  (v0.0 EN p. 2; v0.1 EN/ES p. 2). No additional
  benefit beyond the failures required for Dead State.
- Camouflage (1 Use): `skill:camouflage` and
  `skill:infiltration` (v0.0 EN p. 2; v0.1 EN/ES p. 2).
  Deployment as Model does not expend the use, but
  failing Infiltration after attempting Marker deployment does.
  The pinned September 29 Army source uses Skill ID **29** with
  extra **43/TEXT:1 Use** on **223 of 597 direct Camouflage
  occurrences**. The reviewed exact `43/TEXT:1 Use` source
  parameter maps to a `camouflaged-state-one-use` effect with one
  permitted Camouflaged State entry. The existing
  `faq-ruling:camouflage-one-use-infiltration-failure` supplies
  two explicit boundaries: deploying as a Model preserves the use;
  attempting Marker deployment and failing Infiltration consumes it.
  This does not imply that simply deploying in Model form always
  expends the use, nor introduce a general resource state machine.
  The paired v9 rules and deployed-object publication contain only
  this scoped source metadata; no Unit-usage projection is published.

The original v0.0 source's `2025-10-15` date is a version-associated
official update anchor from the source history; the PDF creation
metadata agrees, but its exact release/upload day has not been
independently verified. The current 2026-09-01 v0.1 date similarly
remains the documented release-era anchor. Do not promote either
to a precision claim in the browser. The browser presents the
selected v0.1 source plus an explicit earlier v0.0 origin/date anchor.
All eight carry-forwards are currently scoped to N5.3 from the
v0.1 source, **not** automatically to prior gameplay revisions.

Remaining original v0.0 and ITS-specific questions are not covered
by this batch; ITS rulings require their own scenario/season scopes.

Sources: pinned FAQ PDFs
`data/pdf/faq/n5-faq-v0.0-en.pdf`,
`data/pdf/faq/n5-faq-v0.1-en.pdf`, and
`data/pdf/faq/n5-faq-v0.1-es.pdf`;
source chronology in `docs/n5-source-history.md`.

### RS-FAQ-V00-004 — Further general FAQ carry-forwards and scope boundaries

**Classification:** source-native current clarification with retained
original-publication evidence, reviewed 2026-10-15.

Ten further gameplay Q&A entries in English FAQ v0.0 recur in English
and Spanish FAQ v0.1 without a verified material answer change:

- Minelayer/Decoy/Holoecho private deployment checks: `skill:minelayer`,
  `skill:decoy`, `state:holoecho` (v0.0 EN p. 1, v0.1 EN/ES p. 1).
  ZoC/Coherency is checked while the opponent looks away; this does not
  make the check or hidden placement public.
- Prone at the end of movement: `state:prone` (v0.0 EN p. 1,
  v0.1 EN/ES p. 1). Entering Prone at the end does not shorten the move.
- BS Attack Rolls/Label MODs: `skill:bs-attack`,
  `skill:intuitive-attack`, `skill:speculative-attack` (v0.0 EN p. 1,
  v0.1 EN/ES p. 1). They count as BS Attacks for relevant MODs;
  +1 SD does not apply to Long Skills.
- Controlled Jump versus Speedballs: `hacking-program:controlled-jump`,
  `skill:request-speedball` (v0.0 EN p. 1, v0.1 EN/ES p. 1).
  Controlled Jump affects Troopers, not Speedballs.
- Automatic Skill/Equipment declarations in Marker State:
  `state:camouflaged`, `skill:stealth` (v0.0 EN p. 2, v0.1 EN/ES p. 2).
  Declare only those which change activation or restrict AROs.
- Aerial Troopers and Boost: `skill:aerial`, `trait:boost`
  (v0.0 EN p. 2, v0.1 EN/ES p. 2).
  Lack of Silhouette contact prevents activation of Boost.
- Stealth and grouped AROs: `skill:stealth` (v0.0 EN p. 2,
  v0.1 EN/ES p. 2). ARO targeting a Stealth user is permitted
  initially, but becomes Idle if the declared Skill does not permit AROs.
  **Bilingual question-context qualifier, checked 2026-10-29:**
  Spanish v0.1 p. 2 specifically describes the Stealth user outside
  the reactive Trooper's Zone of Control or Hacking Area; English
  v0.1 and the earlier English v0.0 questions omit that positional
  condition. The conditional Idle answers agree. Keep the selected
  English wording without interpreting the narrower Spanish example
  as permission for unrelated inside-ZoC/Hacking-Area situations.
- Deployable Cover: `equipment:deployable-cover` (v0.0 EN p. 2,
  v0.1 EN p. 2, ES p. 3). Nothing may be placed or end movement on it.
- Disconnected/Unconscious: `state:disconnected`,
  `state:unconscious`, `skill:cautious-movement`
  (v0.0 EN p. 2, v0.1 EN p. 2, ES p. 3).
  These Troopers do not block Marker re-entry or cancel Cautious Movement.
- Discover bonuses: `skill:discover`,
  `rule:fireteam-level-bonuses` (v0.0 EN p. 2, v0.1 EN/ES p. 3).
  Neither BS Attack (+1 SD) nor a Fireteam +1 BS bonus applies to Discover.

The initial owner of each dated FAQ is a canonical Skill, State,
Equipment, Trait, Hacking Program or the existing Fireteams surface;
there is no new mechanics category or source rewrite. The same FAQ ID
can be linked from multiple appropriate canonical topics and therefore
several pages. Dates remain version-associated source anchors, not
independently established PDF upload days.

**Later follow-up:** The broader Deployment Phase repositioning ruling
now belongs to `rule:deployment-phase`, not a misleading Special Skill.
Season-scoped ITS rulings and the disputed Fireteam-type examples remain
separate unresolved inventories.

Sources: the three pinned N5 FAQ PDFs identified in
RS-FAQ-V00-003 and the private dated reconciliation in
`local/audits/`.

### RS-FAQ-V00-005 — General Deployment Phase timing has its own canonical owner

**Classification:** official N5.3 Basic Rules plus a separately cited
carried-forward FAQ clarification, reviewed 2026-10-15.

The canonical `rule:deployment-phase` summarizes the Deployment
order/sequence and applicable reserve-rule exceptions from N5.3,
English printed p. 15. It is a General Rules detail and can be
found independently of Minelayer, Strategos, Forward Deployment,
or any other individual deployment Skill.

Official English FAQ v0.0 p. 1 establishes that game elements may be
repositioned within the player's main Deployment Phase step *until*
a Roll or measurement is made for the affected element. Affected
elements then retain their positions for the remainder of Deployment.
Checking a Fireteam's Coherency and adjusting its members illustrates
the boundary. English and Spanish FAQ v0.1 p. 1 corroborate that
answer, with original publication and selected source recorded
separately on `faq-ruling:deployment-phase-reposition-after-measurement`.

This timing clarification applies to the general phase, not only
to the placement of Minelayer items or any particular scenario.
It is separate from the canonical N5.3 sequence and does not
rewrite any deployment Skill, scoped scenario configuration, or
Army Unit deployment fact.

### RS-FAQ-ITS-001 — Season 18 names confirmed, publication deliberately deferred

**Classification:** verified source applicability with an open
publication dependency, reviewed 2026-10-15.

The official Season 18 PDF (version 2026.09.01) confirms
Crossing Lines (p. 61), Akial Interference (pp. 86–89), and
Area of Interest (pp. 113–115) as active ITS mission contexts
referenced in the N5 FAQ. Nine ITS-specific FAQ rulings appear
in the English v0.0 and are carried forward into v0.1; the
separate Ancillary exception first appears in v0.1.

**No new ITS FAQ entry is published by this review.** The
current scenario catalog publishes N5 Core scenario identities
but not those three Season 18 missions. The exporter correctly
rejects unresolvable scenario targets, and the default browser
read model does not implicitly choose ITS season/revision.
Such rulings must retain exact season, mission, Classified
Objective/card and source context, rather than overriding the
base N5 rule for all games. The detailed source crosswalk and
dependency ordering are private under
`local/audits/faq-its-season18-source-scope-20261015.md`.

## ITS FAQ

### RS-FAQ-SCOPE-001 — Ruling publication identity and ITS applicability are separate axes

**Classification:** source-native provenance and scope semantics.

The current Season 18 ITS FAQ carries nine rulings originally published as FAQ
v0.0 in October 2025 together with a v0.1 September 2026 ruling. The v0.1
Peripheral (Ancillary) ruling is also cross-posted on the topical Peripheral
page.

A canonical FAQ ruling must therefore be identified independently of wiki page
placement. Store its publication version/date and source locator separately from
its applicable rules, topics, ITS season, and scenario scope. This allows one
ruling to appear in several reference contexts without cloning it, and allows a
carried-forward ruling to remain applicable without pretending it was
republished in the current season.

Sources:

- Wiki: <https://infinitythewiki.com/ITS_FAQ>
- Wiki: <https://infinitythewiki.com/Peripheral>
- Official FAQ v0.0 PDF, printed pages 2–3:
  <https://downloads.corvusbelli.com/infinity/rules/infinity-faq-n5-en-v5.0.0.pdf>
- Official ITS Season 18 catalog:
  <https://infinityuniverse.com/games/infinity/its/tournament/5566>

### RS-FAQ-OVERLAY-001 — ITS FAQ rulings are scoped overlays, not core-rule mutations

**Classification:** source-native scoped relationship semantics.

Current ITS rulings alter or clarify behavior only in objective/scenario context:
Neutral HVTs do not block movement, a Trooper carrying a scenario element cannot
enter Marker State, an undeployed Peripheral (Ancillary) is not Killed for
scenario objectives, and Crossing Lines supplies deployment and Impetuous
exceptions of its own.

InfinityDB should link these rulings to the canonical Neutral, Marker,
Peripheral, State, deployment, and movement concepts while retaining ITS and,
where applicable, scenario scope. They must not overwrite the base concept or be
materialized as universal Unit/Profile facts.

Source:

- Wiki: <https://infinitythewiki.com/ITS_FAQ>

### RS-FAQ-OBJ-001 — Objective completion is not equivalent to entering a resulting State

**Classification:** source-native scenario/objective relationship semantics.

For the Telemetry and HVT: Designation Classified Objectives, the FAQ makes the
successful Spotlight Roll(s) the completion condition and explicitly says the
target does not need to enter Targeted State.

A future objective relationship therefore cannot infer completion solely from
the normal State effect of the Skill or Program used. Scenario/classified
objective conditions need to reference the qualifying action, Roll/event count,
and scope directly while linking to the underlying Spotlight identity.

Sources:

- Wiki: <https://infinitythewiki.com/ITS_FAQ>
- Official FAQ v0.0 PDF, printed page 2:
  <https://downloads.corvusbelli.com/infinity/rules/infinity-faq-n5-en-v5.0.0.pdf>

### RS-FAQ-ACTION-001 — Scenario actions require scope-aware declaration relationships

**Classification:** source-native scoped action/category semantics.

The Area of Interest ruling describes `Activate Communication Antenna` as a
scenario Short Skill and `Oppose Activation` as an ARO. It adds a scenario-only
ARO trigger and makes `Oppose Activation` the only ARO that resolves Face to
Face against the activation. The Akial ruling likewise treats `Emit Akial
Interference` as a Skill used by that scenario.

These action identities are legitimate rules-reference concepts if included by
the scenario-catalog pass, but their declaration categories and interactions
must retain scenario/season scope. Generated Orders/AROs validation should be
able to project a core matrix separately from scoped scenario extensions rather
than either omitting valid scenario actions or promoting them to universal N5
categories.

Sources:

- Wiki: <https://infinitythewiki.com/ITS_FAQ>
- Official FAQ v0.0 PDF, printed page 3:
  <https://downloads.corvusbelli.com/infinity/rules/infinity-faq-n5-en-v5.0.0.pdf>

### PARA Mine source-reference discrepancy (N5 v5.3)

**Project domain:** Data processing

`weapon:para-mine` is a reviewed, player-visible reference for PARA Mines. It
connects shared Mines placement/triggering mechanics with PARA ammunition
(PH-6, Immobilized-A), without replacing any imported Army weapon fields.
The N5.3 Weapon Chart and pinned Wiki revision 4083 use `[*]` (additional
Weaponry explanation); Army uses `[**]` (Ammunition under the printed N5.3
legend). InfinityDB exposes both rule owners, preserving the source-marker
conflict. This does not establish why Army chose the marker or adjudicate an
upstream data correction. N5 v5.3 printed pp. 72, 176, 181; PDF SHA-256
`53921e91c2d3d62ad5f7125abcd4174b2cf937d45320233eed5b6d301b66af3f`.

## 1.0 Cautious Movement and ARO suppression

**N5.3 pp. 32 and 112:** Cautious Movement remains a Long Skill,
not an ARO. Ordinarily it prevents reactions only when both start
and end positions are outside all enemy Model/Marker LoF and ZoC.
For Hackable Troopers in Model form, those positions must also be
outside enemy Hacking Areas; a non-Hackable Trooper's presence
inside a Hacking Area alone does not generate AROs. Hidden
Deployment Troopers are neither Models nor Markers for this
LoF/ZoC trigger.

Stealth allows the Active Trooper to declare Cautious Movement
within enemy ZoC and Hacking Areas without granting those
reactions, but enemies with LoF may still react. Combat Instinct
and Sixth Sense counter Stealth; Deployable triggers are also
independent. The exceptions concern **eligibility to react**,
not changing Cautious Movement's category or waiving other
reaction requirements. The owning Skill and linked source pages
provide the player-facing explanation.

## 1.0 Alert! automatic Conclusion

**N5.3 p. 77:** Alert! is an Optional Automatic Common
Skill, not an ARO that its user declares. To be eligible,
a Trooper must not have activated through an Order or ARO
during the current Order, and must itself have been attacked
or have an allied Trooper inside its Zone of Control that
was attacked. Eligible Troopers may adjust facing at
Conclusion, **after all Saving Rolls**, without moving
position, making a Roll, or granting further AROs.

Unlike Look Out!'s declared allied Dodge ARO, Alert! gives
only a late automatic facing adjustment to non-activated
Troopers. Its source-dependent trigger and conclusion
timing must not be converted into a generic out-of-LoF ARO.
