# Catalog comparison audit

**Project domains:** Data processing, Web backend, Web frontend

**Status:** Initial candidate discovery and design evidence, 2026-11-30.
Not a published reference, completed audit or gameplay-relation specification.

## Baseline and distinction

The starting checkout is `dev/v1.4.0` at
`67358696c98400c32415acf3cabdfd7b131dc4e3`. Use the selected current
Rules, Army and applicable season publications; see
[N5 source history](n5-source-history.md) and
[publication ownership](season-publication-ownership.md).

The existing [interaction checklist](rules-interaction-checklist.md) records
182 primary items (95 Skills, 30 Equipment, 33 Traits and 24 States), 241
supporting identities and 518 authored outgoing relations at its recorded
baseline. These are discovery inputs, not the current comparison denominator.
That audit measures mechanical interaction coverage, not functional similarity.
For example, Combat Jump and Parachutist have no direct interaction edge.
Do not infer a comparison from an interaction edge alone or add a mechanical
edge to represent editorial similarity.

## Scope and audit method

Inventory the actual current published canonical catalog identities and their
valid destinations, not only the old interaction checklist. Include Skills,
Equipment, States, Traits, Ammunition, Hacking Programs, Weapons, General
Rules, Labels and relevant embedded vocabulary. Evaluate Fireteam and
scenario concepts within their own publication scope. Evaluate Units and
Armies separately: their profiles, availability and tactical roles change
with Army revisions, and they must not be inferred equivalent from names.
Avoid assuming every item or domain needs a comparison.

1. Generate a deterministic inventory with typed semantic IDs, public slugs,
   applicability, source citations, family/variant relationships and available
   structured facts. Include items without a curated definition or destination
   in the audit disposition, not in unsupported published links.
2. Assign overlapping functional facets from reviewed facts: purpose,
   prerequisites, timing, declaration type, targets, resource expenditure,
   resolution, effects, failure, cancellation, exceptions and scope.
   Discover candidates across domains using these facets, existing edges,
   family membership and names as hints. No automatic publication from
   similarity scores, shared labels or transitive closure.
3. Review each candidate against both owning definitions and their applicable
   pinned sources, including relevant FAQ and source discrepancies. Compare
   material similarities and differences; record exact variant/season limits.
4. Maintain a compact coverage ledger keyed by identity and candidate set:
   pending, reviewed with accepted comparisons, reviewed with no useful
   comparison, rejected candidate (reason), or blocked (evidence missing).
   Distinguish item review from pair/group review. Record source and endpoint
   fingerprints so changed evidence reopens affected review without
   invalidating unrelated work.
5. Review the strongest player-useful comparisons first. Follow with
   cross-domain and less obvious functional comparisons, then weapon profiles
   and remaining low-similarity candidates. Audit each item without requiring
   exhaustive all-pairs prose or arbitrary quotas.
6. Before accepting a completed audit, reconcile the denominator with current
   publication identities, check unresolved candidates and report scope and
   disposition counts. Retain the detailed reviewed comparison data and
   compact coverage evidence; retire this bounded discovery document once
   its findings are dispositioned.

## Inventory and ledger checkpoint

The read-only inventory generator is
`tools/data/audit_catalog_comparisons.py`. Run it against the complete selected
database set, for example:

```powershell
python -m tools.data.audit_catalog_comparisons --output local/research/catalog-comparisons/inventory.json
```

The tracked candidate/review policy is
[`reviews.json`](../data/curated/catalog-comparisons/reviews.json).
Generated reports are local research artifacts, not runtime input. Use a new
output path for each run. For bounded follow-up questions about published Army
facts, prefer hash-pinned SQLite queries and batch file identity checks when
available; see the [MCP research workflow](../.agents/skills/infinity-mcp-workspace/SKILL.md#source-and-artifact-research).
For review coverage, use the latest applicable ledger checkpoint, then select
`/items` by exact `id` with the needed fingerprint, status and comparison-ID
fields. Resolve names or slugs through the appropriate index first; exact-file
search can locate unfamiliar records. Group related endpoints in one selection;
retain the returned Pointers and source hash. The same targeted retrieval applies
to normalized Unit evidence and exact Army ZIP members. Historical ledgers may
legitimately report a superseded disposition. Follow the MCP workflow's omission
and source-identity checks before interpreting results.
Reuse unchanged pinned evidence within a review batch. Keep the existing
inventory and ledger generator for full coverage, fingerprint and source-set
validation; a SQL sample alone does not establish a comparison disposition.
The report retains distinct catalog, semantic,
supporting, scenario and expansion layers; their counts must not be interpreted
as counts of unique game concepts. Catalog rows retain resolved semantic links.

The source-pinned run on 2026-11-30 produced 1,699 inventory entries: 316
catalog, 453 semantic, 37 supporting, 40 scenario and 853 expansion records.
All 30 initial candidate pairs resolved in that baseline run. The local report is
`local/research/catalog-comparisons/inventory-source-pinned.json`.
Endpoint fingerprints include curated definition and citation evidence; where
granular evidence is unavailable, the selected publication hashes are a
conservative freshness boundary. FAQ changes may also reopen unrelated reviews.
The inventory is not evidence that every useful comparison has been discovered.

### First comparative review batch (2026-11-30)

All 30 initial pairs have received source-reviewed editorial descriptions in
the tracked policy. The review consulted the selected English N5.3 PDF,
the English FAQ v0.1, the Spanish T2 paragraph and corroborating official
Wiki passages. The local PDFs were found under `local/data/pdf/`; their
existing repository pins were used, not independently rehashed in this pass.
Each accepted pair records its prose, rationale, endpoint fingerprint and
explicit source ID, one-based **file** page locators, and section. Acceptance
is an editorial research disposition, not a published feature or a completed
item-level audit. The proposed runtime data model is still pending.

Eighty additional candidate pairs span deployment, concealment, detection,
movement, recovery, survival, protection, orders, command, hacking, combat,
states, Ammunition, Traits, Weapons, Fireteams, and scenario Skills. The
Hack Consoles candidate uses the Domination-scoped identity rather than a
nonexistent unscoped semantic ID. Further review must verify whether the
comparison is genuinely useful within its scenario context.

Continue source review of the expanded candidates and systematic item-level
coverage, without marking endpoints complete merely because one pair has been
accepted. Compare Fireteam types as a group when implementing the UI to avoid
repeating the existing size and Level explanations.

### Second comparative review batch (2026-11-30)

Reviewed five pending deployment/concealment candidates and discovered one
additional State-to-State candidate, which was also reviewed. Accepted five
comparisons: Forward Deployment/Strategic Deployment, Impersonation/Infiltration,
Camouflage/Hidden Deployment, Camouflage/Impersonation, and Camouflaged
State/Hidden Deployment State. Rejected the mixed Hidden Deployment Skill/
Camouflaged State pair as redundant with the more precise Skill and State pairs.
Strategic Deployment is accepted despite its mechanical dependency because
individual versus Fireteam-wide deployment is a meaningful player distinction.

The English N5.3 and FAQ v0.1 files were independently SHA-256 verified against
their curated source pins. Review used the English rulebook file pages 87, 92,
95–97, 112, 157, 161–162 and 166 and the applicable FAQ, retaining the
Camouflage (1 Use), IMP-2-only and unresolved Infiltration ReRoll (SRC-033)
qualifications. The two concealment comparisons address different abstraction
levels; consider their presentation together to avoid redundant prose.

The regenerated report is
`local/research/catalog-comparisons/review-batch-02-final.json` (summary lines
46237–46268): 1,699 inventory entries; 111 candidate pairs, 35 accepted,
one rejected and 75 pending, with zero missing endpoints, stale decisions
or orphan reviews. All item-level coverage decisions remain pending.
Next review the remaining concealment, detection and movement candidates.

### Third comparative review batch (2026-11-30)

Accepted six pending concealment and detection comparisons: Albedo/Mimetism,
Biometric Visor/Multispectral Visor, HoloMask/Decoy, Holoprojector/Decoy,
Combat Instinct/Sixth Sense, and Discover/Sensor. Distinguish identity
disguise from static and moving replicas, ordinary targeted detection from
area detection, and attacker-specific MODs from general defensive MODs.
Keep Visor level and Surprise Attack conditions explicit; Sixth Sense does
not grant unrestricted 360-degree LoF.

The English N5.3 PDF and FAQ v0.1 again match their curated SHA-256 pins.
Review consulted rulebook file pages 77, 88, 90, 102, 111–112, 119–120,
124–125, 159, 162–164 and 166, plus applicable FAQ pages. The regenerated
report is `local/research/catalog-comparisons/review-batch-03-final.json`
(summary lines 46362–46393): 1,699 inventory entries; 111 candidate pairs,
41 accepted, one rejected and 69 pending; no missing endpoints, stale
decisions or orphan reviews. Item-level coverage remains pending.
Next review the five pending movement candidates.

### Fourth comparative review batch (2026-11-30)

Accepted five movement comparisons: Climb/Jump, Climbing Plus/Super-Jump,
Cautious Movement/Move, AI Motorcycle/Motorcycle, and Aerial/Super-Jump.
Distinguish movement geometry and landing requirements, Order expenditure,
ARO exposure, mounted profile restrictions and dismounted Peripheral behavior.
Aerial does not independently grant additional movement: the rulebook explicitly
describes Super-Jump and Terrain (Total) as representing aerial movement.
Preserve the Stealth exception, applicable Hacking Area conditions, profile
distance variants and the named Jet Propulsion variant.

The English N5.3 PDF and FAQ v0.1 match their curated SHA-256 pins.
Review consulted rulebook file pages 28, 32, 34, 86, 88, 112–113, 119 and
125, and the applicable FAQ on file pages 2–3. The regenerated report is
`local/research/catalog-comparisons/review-batch-04-final.json` (summary
lines 46478–46509): 1,699 inventory entries; 111 candidate pairs, 46 accepted,
one rejected and 64 pending, with zero missing endpoints, stale decisions
or orphan reviews. All item-level coverage decisions remain pending.
Next review recovery, healing and survival candidates.

### Fifth comparative review batch (2026-11-30)

Accepted five recovery and four survival comparisons: MediKit/Doctor,
GizmoKit/Engineer, Doctor/Regeneration, Tech-Recovery/Technorganic,
Protheion/Regeneration, NWI/Remote Presence, Dogged/Remote Presence,
Dogged/Shasvastii, and Explode/Exrah. Preserve roll ownership, ordinary
recovery eligibility, failure outcomes and the difference between recovery
and other State cancellation. Tech-Recovery excludes Unconscious State;
Technorganic requires it. Consider grouping Dogged, NWI and Remote Presence
in presentation to avoid repetitive prose. Preserve unresolved source issues
REA-038, SRC-029 and SRC-034 without inventing target eligibility or MODs.

The English N5.3 PDF and FAQ v0.1 match their curated SHA-256 pins.
Review consulted rulebook file pages 90–92, 104, 109–111, 115–116, 123–124,
and FAQ file page 3 for the Protheion excess Saving Rolls ruling.
The regenerated report is `local/research/catalog-comparisons/review-batch-05-final.json`
(summary lines 46638–46669): 1,699 inventory entries; 111 candidate pairs,
55 accepted, one rejected and 55 pending, with zero missing endpoints,
stale decisions or orphan reviews. All item-level coverage remains pending.
Next review cover, resolve, command and reactive-fire candidates.

### Sixth comparative review batch (2026-11-30)

Accepted eight comparisons across cover, resolve, command, Orders and reactive
fire: Deployable Cover/Nanoscreen, Nanoscreen/Sapper, Courage/Warhorse,
Religious Troop/Warhorse, NCO/Strategos, Lieutenant/Tactical Awareness,
Enhanced Reaction/Total Reaction, and Suppressive Fire/Total Reaction.
Distinguish actual Partial Cover from personal defensive MODs, stationary
Foxhole benefits from mobile protection, Guts effects from command resilience,
and Order reallocation from Order generation. Distinguish sustained fixed
Burst, a cancellable weapon mode and native weapon Burst; do not infer
unverified stacking. Preserve the unresolved SRC-028 qualifier.

The English N5.3 PDF and FAQ v0.1 match their curated SHA-256 pins.
Review consulted rulebook file pages 11, 55, 60, 85, 90, 99, 104, 110–111,
113, 115–116, 118, 122, 125, 161 and 171, with the FAQ's Deployable Cover
clarification. The regenerated report is
`local/research/catalog-comparisons/review-batch-06-final.json` (summary
lines 46786–46817): 1,699 inventory entries; 111 candidate pairs, 63 accepted,
one rejected and 47 pending, with zero missing endpoints, stale decisions
or orphan reviews. All item-level coverage decisions remain pending.
Next review attack methods and attack modifiers, followed by hacking.

### Seventh comparative review batch (2026-11-30)

Accepted six attack-method and modifier comparisons: Intuitive Attack/Speculative
Attack, BS Attack/Triangulated Fire, Spotlight/Forward Observer, Berserk/Guard,
Martial Arts/Natural Born Warrior, and X-Visor/Marksmanship.
Distinguish declaration economy, target eligibility, contact and LoF
requirements, Roll Attributes, Saving Rolls, and the precise scope of MOD
exceptions. Natural Born Warrior does not cancel the opponent's positive
Martial Arts benefits. Triangulated Fire ignores positive and negative Roll
MODs, but retains Burst MODs and maximum-range requirements.
Preserve the FAQ's Long Skill restrictions on Special Dice and the specific
Berserk exception; do not extend protected-Marker targeting permissions.

The English N5.3 PDF and FAQ v0.1 match their curated SHA-256 pins.
Review consulted rulebook file pages 39, 48–49, 55, 60, 86, 92, 95, 100,
103, 118, 125, 127 and 171–172, with the FAQ's BS Attack and Long Skill
clarification. The regenerated report is
`local/research/catalog-comparisons/review-batch-07-final.json` (summary
lines 46906–46937): 1,699 inventory entries; 111 candidate pairs, 69 accepted,
one rejected and 41 pending, with zero missing endpoints, stale decisions
or orphan reviews. All item-level coverage decisions remain pending.
Next review hacking-related candidates, followed by ammunition and weapons.

### Eighth comparative review batch (2026-11-30)

Accepted ten hacking comparisons across Hacking Device variants, Repeater
deployment, offensive Hacking Programs, Firewall/Fairy Dust and
Cybermask/Impersonation. Distinguish default program access from profile
Upgrades, carrier-based effects from independent deployables and delivery
weapons, and shared attack mechanics from different target eligibility and
resulting States. Preserve SRC-001 without assigning an unsupported Upgrade
scope. Consider grouped presentation of device program access and Repeater
deployment methods.

The English N5.3 PDF and FAQ v0.1 match their curated SHA-256 pins.
Review consulted rulebook file pages 48, 55–56, 58–61, 73, 82, 96, 122–123,
166 and 175. The regenerated report is
`local/research/catalog-comparisons/review-batch-08-final.json` (summary
lines 47086–47117): 1,699 inventory entries; 111 candidate pairs, 79 accepted,
one rejected and 31 pending, with zero missing endpoints, stale decisions
or orphan reviews. All item-level coverage decisions remain pending.
Next review control, deception and survival States, then ammunition, traits
and weapon families.

### Ninth comparative review batch (2026-11-30)

Accepted nine State comparisons: Immobilized-B/Isolated, Disconnected/Isolated,
Possessed/Sepsitorized, Stunned/Targeted, Holoecho/HoloMask, Decoy/Holoecho,
Impersonation-1/Impersonation-2, Camouflaged/Impersonation-2 and
Dead/Unconscious. Distinguish declaration limits, Order Pool and Combat Group
effects, control transfer and cancellation. Preserve the Cyberplug exception
to Disconnected and the special-rule exceptions to ordinary Dead State.
State-level descriptions compare representation and effects rather than
repeating the granting Skill or Equipment's deployment rules.

The English N5.3 PDF matches its curated SHA-256 pin. Review consulted
rulebook file pages 49, 59, 96, 107, 110, 157–160, 162–166 and 168–172.
The regenerated report is `local/research/catalog-comparisons/review-batch-09-final.json`
(summary lines 47246–47277): 1,699 inventory entries; 111 candidate pairs,
88 accepted, one rejected and 22 pending, with zero missing endpoints,
stale decisions or orphan reviews. All item-level coverage decisions remain
pending. Next review ammunition, resource/placement traits, deployables
and weapons, then remaining visibility, Fireteam, equipment and scenario
candidates.

### Tenth comparative review batch (2026-11-30)

Accepted four ammunition comparisons: AP/DA, E/M/PARA, Normal/Shock and
PARA/Stun. Distinguish protection reduction from additional Saving Rolls,
damage from disabling effects, and the VITA 1 condition of Shock. Combined
ammunition, weapon-specific traits, Immunity and Guts eligibility remain
separate. Rejected EXP/T2 as a redundant standalone pair; its meaningful
difference is covered by the accepted DA/EXP and DA/T2 damage comparisons.
Consider a single DA/EXP/T2 group instead of an automatic comparison clique.
Retain the English/Spanish T2 Saving Roll Attribute discrepancy.

The English N5.3 PDF and FAQ v0.1 match their curated SHA-256 pins. Review
consulted rulebook file pages 63–67, Spanish rulebook file page 67, the FAQ
and curated T2 source notes. No applicable FAQ amendment to these ammunition
distinctions was found. The regenerated report is
`local/research/catalog-comparisons/review-batch-10-final.json` (summary
lines 47339–47370): 1,699 inventory entries; 111 candidate pairs, 92 accepted,
two rejected and 17 pending, with zero missing endpoints, stale decisions
or orphan reviews. All item-level coverage decisions remain pending.
Next review resource and placement traits, followed by deployables and weapons.

### Eleventh comparative review batch (2026-11-30)

Accepted four resource and placement comparisons: Baggage/Reload,
Disposable/Non-Reloadable, Indiscriminate/Targetless and Boost/Perimeter.
Distinguish declared recovery from automatic States Phase recovery,
limited uses from permanent depletion, absence of a valid nearby target
from absence of a designated target, and placement from later triggering.
Preserve the Reactive Turn Line of Fire requirement for Targetless and
the FAQ exception for Aerial Troopers triggering Boost. These are useful
complementary distinctions, not claims of interchangeable mechanics.

The English N5.3 PDF and FAQ v0.1 hashes remain unchanged. Review consulted
rulebook file pages 69, 82–83, 120 and 175, and FAQ file page 3.
The regenerated report is
`local/research/catalog-comparisons/review-batch-11-final.json` (summary
lines 47416–47447): 1,699 inventory entries; 111 candidate pairs, 96 accepted,
two rejected and 13 pending, with zero missing endpoints, stale decisions
or orphan reviews. All item-level coverage decisions remain pending.
Next review deployables and weapons, then remaining visibility, Fireteam,
equipment and scenario candidates.

### Twelfth comparative review batch (2026-11-30)

Accepted six deployable and weapon comparisons: Crazykoala/WildParrot,
Mines/WildParrot, Chest Mine/Mines, Drop Bears/Mine Dispenser,
Chain-colt/Nanopulser and Sepsitor/Sepsitor Plus. Distinguish Perimeter
placement from Boost or Mine triggering, ordinary concealed Mine placement
from visible tokens, and delivery weapons from the deployed Mine profile.
Chest Mines explicitly do not use the ordinary Mine rule. Preserve the
different BS/PH attributes, modes and charge limits of Mine Dispenser
and Drop Bears. Compare printed weapon profiles without inferring
individual Trooper bonuses.

Retain the existing WildParrot Non-Lethal Trait, Mine object Silhouette,
Mine Dispenser saving-number and Sepsitor Plus reference-marker source
discrepancies. Consider a grouped Chain-colt/Chain Rifle/Nanopulser
comparison of template size and Saving Roll Attribute; the two existing
pair descriptions remain individually useful.

The English N5.3 PDF and FAQ v0.1 hashes remain unchanged. Review consulted
rulebook file pages 69, 71–74, 82, 121, 181 and 186–187, and FAQ file pages
3–4. The regenerated report is
`local/research/catalog-comparisons/review-batch-12-final.json` (summary
lines 47530–47561): 1,699 inventory entries; 111 candidate pairs, 102 accepted,
two rejected and seven pending, with zero missing endpoints, stale decisions
or orphan reviews. All item-level coverage decisions remain pending.
Next review the remaining visibility, Fireteam, equipment and scenario
candidates before systematic item-level coverage and further discovery.

### Thirteenth comparative review batch, part A (2026-11-30)

Accepted three visibility comparisons: Smoke/White Noise,
Poor Visibility/Zero Visibility and White Noise Zone/Zero Visibility.
Separate the methods of creating temporary zones from the zone effects.
Preserve the selective White Noise effect, the Zero Visibility return-fire
exception and the restriction on Multispectral Visors reducing White
Noise MODs. Review consulted English N5.3 PDF file pages 61, 66 and 144.

Following repeated message timeouts, continue in smaller two- or
three-comparison checkpoints with filtered tool output. The regenerated
report is `local/research/catalog-comparisons/review-batch-13a-final.json`
(summary lines 47581–47612): 1,699 inventory entries; 111 candidate pairs,
105 accepted, two rejected and four pending; no missing endpoints, stale
decisions or orphan reviews. All item-level coverage decisions remain
pending. Next review the two remaining Fireteam candidates, then ECM/
Firewall and the scoped Domination Hack Consoles/Activate Disco Ball
candidate.

### Thirteenth comparative review batch, part B (2026-11-30)

Accepted Core/Duo and Core/Fireteam Level. Distinguish formation type
from total membership and composition-based cumulative bonuses.
A five-member Core of non-equivalent Units may be Level 1, and losing
members does not change the original type. Prefer a grouped Duo/Haris/Core
presentation to avoid redundant descriptions of Fireteam creation and
integrity, while retaining the type-versus-Level comparison.

Evidence: English N5.3 PDF file pages 132 and 135; FAQ v0.1 file page 4.
Report: `local/research/catalog-comparisons/review-batch-13b-final.json`
(summary lines 47628–47659): 1,699 inventory entries; 111 candidate pairs,
107 accepted, two rejected and two pending; no missing endpoints, stale
decisions or orphan reviews. All item-level coverage decisions remain
pending. Next review ECM/Firewall and scoped Domination Hack
Consoles/Activate Disco Ball.

### Thirteenth comparative review batch, part C (2026-11-30)

Accepted ECM (Hacker)/Firewall: distinguish the attack-type-specific
negative MOD from Firewall's Comms Attack protection and fixed +3
Saving Roll MOD. Do not infer mutual exclusivity or identify ECM as
a Firewall. Rejected scoped Domination Hack Consoles/Activate Disco
Ball: a shared WIP resolution mechanic does not establish a meaningful
functional comparison. The former is a scenario objective interaction;
the latter remotely reactivates an allied deployable's Eclipse zone.

Evidence: English N5.3 PDF file pages 55, 71 and 122; FAQ v0.1 file
page 2; ITS 18 revision 2026.09.11 English PDF file page 137 (the
measured SHA-256 matches the curated source declaration).

Report: `local/research/catalog-comparisons/review-batch-13c-final.json`
(summary lines 47673–47704): 1,699 inventory entries; all 111 initial
candidate pairs reviewed, 108 accepted and three rejected, with no
pending or stale candidate decisions, missing endpoints or orphan
reviews. All item-level coverage decisions remain pending. Initial
candidate review is complete, not the overall catalog audit.
Next establish systematic item-level coverage and further candidate
discovery in bounded, persisted checkpoints. Reconcile evidence citations
and grouped presentation before publishing comparisons.

### Systematic checkpoint 01: delayed appearance

Use the existing inventory and ledger for bounded functional groups. Review the
canonical definitions, adjacent mechanisms, variant and catalog mappings, and
existing candidates. Add and resolve meaningful new pairs before taking item
review fingerprints from a fresh report. Record the item-level rationale only
for assessed identities, then regenerate and check coverage and integrity.

Combat Jump and Parachutist now have item-level dispositions. In addition to
their existing comparison, both have accepted comparisons with Hidden
Deployment: flexible Active Turn entry versus a recorded deployment position
that can be revealed reactively. Consider presenting these three as a group.
Controlled Jump/Combat Jump is rejected as a support interaction rather than
an alternative deployment ability. Preserve Explosion, Deployment Zone and
scenario-specific Designated Landing Area applicability. Optional Request
Reinforcements remains separate due to its N4-origin group procedure.

Evidence: verified English N5.3 and FAQ v0.1 SHA-256 pins; rulebook file pages
59, 89, 95, 105, 155, 161–162 and FAQ file page 2. The curated Controlled Jump
FAQ locator incorrectly identifies file page 1; retain this for the citation
reconciliation pass.

The two corresponding catalog rows map to their canonical semantic identities;
leave them pending until mapped coverage can distinguish inherited comparisons
from genuinely comparison-free items. The current ledger only counts direct
candidate endpoints. Hidden Deployment, Controlled Jump, labels and adjacent
deployment concepts remain pending for their own functional-group reviews.

Report: `local/research/catalog-comparisons/systematic-01-final.json`
(summary lines 47775–47805): 114 candidates, 110 accepted, four rejected;
two of 453 semantic entries reviewed, 1,697 inventory entries pending.
No missing endpoints, stale decisions or orphan reviews. Next review advanced
deployment and concealment, including Hidden Deployment's remaining relations.

### Systematic checkpoint 02: advanced deployment

Forward Deployment, Infiltration and Strategic Deployment now have item-level
dispositions. Accepted Forward Deployment/Impersonation and Infiltration/
Strategic Deployment, distinguishing fixed extra distance, flexible individual
placement and coordinated Fireteam placement. Reject Hidden Deployment/
Infiltration as independent placement and concealment axes with an explicit
combined-use interaction. Minelayer concerns additional objects, not a further
placement permission. Consider grouping Forward Deployment, Infiltration,
Impersonation and Strategic Deployment; avoid a redundant Strategic Deployment/
Impersonation pair. Preserve the unresolved bare Infiltration ReRoll (SRC-033),
specific profile variants and scenario placement overrides.

Evidence: verified English N5.3 and FAQ v0.1 SHA-256 pins; rulebook file pages
89, 92, 95–97, 102, 105, 112 and 161–162; applicable FAQ. The three catalog
mappings resolve to their respective canonical skills but remain pending
under the mapped-coverage limitation noted above.

Report: `local/research/catalog-comparisons/systematic-02-final.json`
(summary lines 47867–47897): 117 candidates, 112 accepted, five rejected;
five of 453 semantic entries reviewed, 1,694 inventory entries pending.
No missing endpoints, stale decisions or orphan reviews. Next review the
concealment and deception group, including Hidden Deployment and Impersonation.

### Systematic checkpoint 03: concealment and deception

Accepted HoloMask/Impersonation and Holoprojector/Camouflage: distinguish
a disguised Model and protected Marker, and mobile targetable replicas
and a concealed single representation. Reviewed the broader deception
group rather than creating all possible pairs. Hidden Deployment conceals
presence; Decoy produces static false positions; Holoprojector creates
mobile replicas; HoloMask disguises identity; Cybermask grants in-play
IMP-2 activation. Preserve the explicit combinations, NFB, Coherency,
one-use Camouflage and deployment exceptions.

Evidence: verified English N5.3 and FAQ v0.1 SHA-256 pins; rulebook file
pages 59, 87, 90, 96, 124, 157, 159 and 161–166; relevant FAQ. HoloMask,
Holoprojector, Cybermask, Camouflage, Decoy, Hidden Deployment and
Impersonation now have semantic item-level dispositions. State entries
remain separate; mapped catalog entries remain pending.

Report: `local/research/catalog-comparisons/systematic-03-final.json`
(summary lines 47932–47962): 119 candidates, 114 accepted, five rejected;
12 of 453 semantic entries reviewed, 1,687 inventory entries pending.
No missing endpoints, stale decisions or orphan reviews. Next review
deception States and the detection/countermeasure group.

### Systematic checkpoint 04: deception States

Reviewed the seven canonical deception States independently of their granting
Skills, Equipment and Hacking Programs. Accepted Camouflaged/Holoecho for
target eligibility, LoF and reactive timing, and HoloMask/Impersonation-2
for disguised Model versus protected Marker and Fireteam membership.
Preserve existing Decoy/Holoecho, Holoecho/HoloMask, Camouflaged/Hidden
Deployment, Camouflaged/IMP-2 and IMP-1/IMP-2 comparisons. Group related
State distinctions rather than generating every possible combination.
Keep the explicit combination of Hidden Deployment and Holoecho, and
Decoys represented by Camouflaged or Impersonation Markers, separate from
comparative similarity.

Evidence: verified English N5.3 and FAQ v0.1 SHA-256 pins; rulebook file
pages 157–159 and 161–167, reusing the prior checkpoint's pinned source
review, and the curated State definitions. Preserve whole-Order
cancellation, Coherency, Intuitive Attack and scope qualifications.

Report: `local/research/catalog-comparisons/systematic-04-final.json`
(summary lines 47994–48024): 121 candidates, 116 accepted, five rejected;
19 of 453 semantic entries reviewed, 1,680 inventory entries pending.
No missing endpoints, stale decisions or orphan reviews. Next review
detection mechanisms and countermeasures.

### Systematic checkpoint 05: detection and countermeasures

Accepted 360º Visor/Sixth Sense (continuous LoF versus attack-directed
reaction), Biometric Visor/Combat Instinct (conditional versus broader
Surprise Attack protection), and Multispectral Visor/Sensor (LoF-dependent
detection improvements versus area revelation). Rejected Multispectral
Visor/Mimetism as direct mechanical opposition rather than functional
alternatives. Preserve the existing Albedo/Mimetism, Visor, Discover/Sensor
and Combat Instinct/Sixth Sense comparisons.

Completed semantic item reviews for 360º Visor, Albedo, Biometric Visor,
Multispectral Visor, Combat Instinct, Discover, Mimetism, Sensor and Sixth
Sense. Evidence: verified English N5.3 and FAQ v0.1 SHA-256 pins; rulebook
file pages 77, 88, 102, 111–112, 119–120 and 125; curated definitions and
previously reviewed deception State evidence. Retain the MSV3 Active-Turn
targeting versus revelation distinction, the conditional Sixth Sense/MSV1
FAQ exception and variant-specific scope.

Report: `local/research/catalog-comparisons/systematic-05-verified.json`
(summary lines 48116–48146): 125 candidates, 119 accepted, six rejected;
28 of 453 semantic entries reviewed, 1,671 inventory entries pending.
No missing endpoints, stale decisions or orphan reviews. Mapped catalog
entries remain pending. Next review the movement group.

### Systematic checkpoint 06: movement

Accepted Move/Climb, Move/Jump, Cautious Movement/Stealth and Climbing
Plus/Terrain. Distinguish ordinary supported movement, vertical and
airborne trajectories, full-Order versus automatic ARO suppression,
and vertical versus matching Terrain-area mobility. Rejected Aerial/
Terrain as complementary movement and interaction mechanics; retain
the accepted Aerial/Super-Jump comparison. Existing Climb, Jump,
Climbing Plus, Super-Jump and Motorcycle/AI Motorcycle comparisons
remain valid.

Completed semantic item reviews for Move, Cautious Movement, Climb,
Climbing Plus, Jump, Super-Jump, Terrain, Aerial, Stealth, Motorcycle
and AI Motorcycle. Evidence: verified English N5.3 and FAQ v0.1 SHA-256
pins; rulebook file pages 28–29, 32–34, 86, 88, 112–113, 116, 119 and
125; applicable FAQ and curated variant definitions. Preserve supported
vaulting, valid endpoints, profile-distance replacement, Jet Propulsion,
Partial Cover restrictions, mixed-activation Stealth scope (SRC-025)
and mounted/dismounted profile restrictions.

Report: `local/research/catalog-comparisons/systematic-06-verified.json`
(summary lines 48271–48301): 130 candidates, 123 accepted, seven rejected;
39 of 453 semantic entries reviewed, 1,660 inventory entries pending.
No missing endpoints, stale decisions or orphan reviews. Mapped catalog
entries remain pending. Next review recovery mechanisms.

### Systematic checkpoint 07: recovery

Accepted Engineer/Tech-Recovery for alternate State cancellation and
Engineer/Regeneration for Order-based repair versus States Phase
self-recovery. Rejected MediKit/Paramedic because Paramedic grants the
Equipment rather than defining another procedure. Existing eight
recovery comparisons remain accepted.

Completed semantic item reviews for Doctor, Engineer, Paramedic, MediKit,
GizmoKit, Regeneration, Tech-Recovery, Technorganic and Protheion.
Evidence: verified English N5.3 and FAQ v0.1 SHA-256 pins; rulebook file
pages 90–91, 105, 109, 115–116 and 123–124, curated definitions and
the Protheion excess-Saving-Rolls FAQ. Preserve target eligibility,
roll ownership, repair versus cancellation failure, any-success
recovery, Remote Presence and Technorganic exceptions, and unresolved
SRC-029, SRC-034 and REA-038 qualifications.

Report: `local/research/catalog-comparisons/systematic-07-verified.json`
(summary lines 48361–48391): 133 candidates, 125 accepted, eight rejected;
48 of 453 semantic entries reviewed, 1,651 inventory entries pending.
No missing endpoints, stale decisions or orphan reviews. Mapped catalog
entries remain pending. Next review survival and incapacitation.

### Systematic checkpoint 08: survival and incapacitation

Accepted Escape System/No Wound Incapacitation, Escape System/Explode
and SymbioMate/Immunity (specifically Enhanced). Distinguish alternate
profile replacement with Eclipse placement, continued operational
Unconscious exceptions, death-triggered attacks and temporary versus
persistent incoming-effect protection. Rejected Immunity/NWI as
independent defensive mechanisms. Existing Dogged, NWI, Remote Presence,
Shasvastii and Explode/Exrah comparisons remain accepted.

Completed semantic item reviews for Escape System, Dogged, Explode,
Exrah, Immunity, No Wound Incapacitation, Remote Presence and Shasvastii.
Evidence: verified English N5.3 and FAQ v0.1 SHA-256 pins; rulebook file
pages 91–92, 95–96, 104, 109–111, 117–118 and 126; curated definitions
and prior recovery review. Preserve shared Wounds and applicable States
across profile replacement, the Escape System Possessed exception,
Shock interactions, healing restrictions, Explode timing and safety,
Remote Presence repair, and Immunity variant and Critical exceptions.
SymbioMate's item-level review remains pending for the protection group.

Report: `local/research/catalog-comparisons/systematic-08-verified.json`
(summary lines 48487–48517): 137 candidates, 128 accepted, nine rejected;
56 of 453 semantic entries reviewed, 1,643 inventory entries pending.
No missing endpoints, stale decisions or orphan reviews. Mapped catalog
entries remain pending. Next review Cover and protection mechanisms.

### Systematic checkpoint 09: Cover and protection

Accepted Deployable Cover/Sapper, Firewall/Cover, Nanoscreen/Cover,
Nanoscreen/Mimetism and Cover/Foxhole State. Distinguish placed scenery,
positional Cover, independent personal modifiers, stationary fortification
and analogous Comms Attack protection. Rejected Sapper/Foxhole State:
the Skill is the activation mechanism rather than a separate defense.
Retain existing Limited Cover/No Cover, Nanoscreen and Deployable Cover
comparisons, ECM: Hacker/Firewall, Fairy Dust/Firewall and
SymbioMate/Immunity.

Completed ten semantic item reviews and two supporting ECM variant
reviews; refreshed Mimetism after extending its comparison set.
ECM and ECM: Guided have no separate accepted comparison at their
respective scopes; ECM: Hacker retains its Firewall comparison.
Evidence: verified English N5.3 and FAQ v0.1 SHA-256 pins; rulebook file
pages 41–42, 55–56, 95–96, 100, 102, 104, 111, 122, 125–126 and 161;
curated definitions and FAQ restrictions for Deployable Cover and disabled
Hacking Devices. Preserve ordinary Cover requirements, independent
Nanoscreen MODs, Vitroferro defense cap, No Cover precedence, Foxhole
cancellation, fixed Firewall Saving Roll bonus and SymbioMate expenditure.

Report: `local/research/catalog-comparisons/systematic-09-verified.json`
(summary lines 48672–48705): 143 candidates, 133 accepted, ten rejected;
66 of 453 semantic and two of 37 supporting entries reviewed, 1,631
inventory entries pending. No missing endpoints, stale decisions or
orphan reviews. Mapped catalog entries remain pending. Next review
Guts, morale and State-resistance mechanisms.

### Systematic checkpoint 10: Guts, morale and State resistance

Accepted Army Retreat!/Loss of Lieutenant and Isolated/Retreat! State.
Distinguish army-level situations from personal operational restrictions.
Rejected Army Retreat!/Retreat! State as a trigger and its consequence,
not competing procedures. Existing Courage/Religious Troop/Warhorse
comparisons remain accepted.

Completed seven semantic reviews: Courage, Religious Troop, Warhorse,
Guts Roll, Army Retreat!, Loss of Lieutenant and Retreat! State. Guts
Roll has no independent accepted comparison. Isolated State remains
pending for the broader State-restriction group. Veteran is not a
current canonical Skill in the curated rules; defer classification and
scenario-specific usages to their respective reviews.

Evidence: verified English N5.3 and FAQ v0.1 SHA-256 pins; rulebook file
pages 16–18, 38, 90, 110, 118, 146, 168 and 170; curated definitions.
Preserve voluntary versus obligatory Guts success, individual exemptions
without army-wide cancellation, Warhorse's specific BS Attack (-X)
protection, replacement Lieutenant eligibility and timing, scenario
end conditions and the unresolved SRC-028 qualifier. The direct Loss
of Lieutenant rulebook section is on file page 18; its existing curated
citations omit this page. Record for source reconciliation.

Report: `local/research/catalog-comparisons/systematic-10-verified.json`
(summary lines 48766–48799): 146 candidates, 135 accepted, eleven rejected;
73 of 453 semantic and two of 37 supporting entries reviewed, 1,624
inventory entries pending. No missing endpoints, stale decisions or
orphan reviews. Mapped catalog entries remain pending. Next review
operational restriction and control States.

### Systematic checkpoint 11 — operational restriction and control States

Completed Isolated, Disconnected, Immobilized-A, Immobilized-B, Stunned,
Targeted, Possessed and Sepsitorized. Retained the six existing accepted
comparisons and added Immobilized-B/Stunned: Cybermines explicitly inflict
different States according to target eligibility. Distinguish declaration
locks from Order Pool and Comms disruption, temporary own-Roll penalties
from opponent-facing bonuses, and transferred control from inactive
Peripheral Null States. Do not equate all Null States or duplicate
trigger-and-consequence comparisons.

Evidence: verified English N5.3 and FAQ v0.1 SHA-256 pins; rulebook file
pages 15, 72, 106–107, 146, 160, 164–165 and 168–171; curated definitions
and applicable FAQ on disabled Hacking Devices, Peripheral declarations,
Disconnected/Unconscious and ITS scoring. Preserve recovery/re-infliction
sequencing, Cyberplug Autonomous and Ancillary Controller exceptions,
cause-dependent Disconnected recovery, Fireteam and Lieutenant timing,
and Possessed profile and cancellation versus Sepsitorized's lack of
ordinary cancellation. The current Targeted scoring note is not a
general State activation rule. SRC-028 and other open source issues remain
unchanged.

Report: `local/research/catalog-comparisons/systematic-11-verified.json`
(summary lines 48797–48830): 147 candidates, 136 accepted, eleven
rejected; 81 of 453 semantic and two of 37 supporting entries reviewed,
1,616 inventory entries pending. No missing endpoints, stale decisions
or orphan reviews. Mapped catalog entries remain pending. Next review
Order access, generation and command continuity.

### Systematic checkpoint 12 — Order economy and command Skills

Completed Lieutenant, Chain of Command, Mnemonica, NCO, Tactical Awareness,
Strategos, Inspiring Leadership and Counterintelligence, plus the two
supporting Strategos Levels. Retained four existing accepted comparisons
and added Inspiring Leadership/Strategos. Distinguish Order generation,
personal conversion, pooled conversion and Coordinated Order expenditure
from command succession. Counterintelligence has no independent comparable
countermeasure in this group; the Strategos Levels need no duplicate
comparisons beyond the family and existing Level distinctions.

Evidence: verified English N5.3 and FAQ v0.1 SHA-256 pins; rulebook file
pages 11, 16–18, 76, 87, 90, 99, 103–104, 113, 115, 118, 128–129,
146 and 168; curated definitions and prior relevant evidence. Preserve
Chain of Command trigger and eligibility, Mnemonica host and transfer
exceptions, NCO cross-group expenditure and Isolation restrictions,
Tactical Awareness late deployment, discrete Strategos Levels, Inspiring
Leadership's separate Fireteam Coherency requirement, and the precise
Counterintelligence Strategic Use scope. Preserve SRC-031's unresolved
English double negative at Lieutenant Order Count and SRC-028.

Report: `local/research/catalog-comparisons/systematic-12-verified.json`
(summary lines 48829–48862): 148 candidates, 137 accepted, eleven
rejected; 89 of 453 semantic and four of 37 supporting entries reviewed,
1,606 inventory entries pending. No missing endpoints, stale decisions
or orphan reviews. Next review the Order types, Training, Order Pool,
Impetuous activation and Command Token procedures.

### Systematic checkpoint 13 — Order types and resource procedures

Completed Regular, Irregular, Special Lieutenant and Tactical Orders,
Order Pool, Command Tokens and Strategic Use, Impetuous, Frenzy and both
Training classifications. Refreshed Tactical Awareness. Accepted five
comparisons: Regular/Irregular Orders, Irregular/Tactical Orders,
Special Lieutenant/Tactical Orders, Impetuous/Tactical Awareness and
Command Tokens/Order Pool. Group Order-type presentation where useful.
Frenzy grants Impetuous; Training classifications and Strategic Use do
not require duplicate independent comparisons.

Evidence: verified English N5.3 and FAQ v0.1 SHA-256 pins; rulebook file
pages 10–12, 16–18, 90, 93, 97, 99, 104, 113, 115, 128–130 and 168,
with previously reviewed command and Retreat evidence and curated
definitions. Preserve group-local pooling, personal expenditure, Order
Count eligibility and off-table exceptions, distinct conversion routes,
Impetuous phase and movement limits, Frenzy trigger, and Command Token
mode timing and shared match resource. An Isolated Trooper's Irregular
Order cannot be converted. Preserve SRC-031 and other open source issues.

Report: `local/research/catalog-comparisons/systematic-13-verified.json`
(summary lines 48999–49032): 153 candidates, 142 accepted, eleven
rejected; 98 of 453 semantic and six of 37 supporting entries reviewed,
1,595 inventory entries pending. No missing endpoints, stale decisions
or orphan reviews. Next review coordinated activation, Combat Groups,
Fireteams and Peripherals.

### Systematic checkpoint 14 — Coordinated activation and leadership

Completed Combat Group, Coordinated Orders, Fireteam General, FT Master,
G: Jumper, Number 2 and Peripheral. Refreshed Chain of Command and Inspiring
Leadership. Accepted five comparisons: Coordinated Orders/Fireteams,
Fireteams/Peripheral, G: Jumper/Peripheral, FT Master/Inspiring Leadership
and Chain of Command/Number 2. Combat Group is a resource ownership and
list allocation boundary, not a simultaneous activation method.

Evidence: verified English N5.3 and FAQ v0.1 SHA-256 pins; rulebook file
pages 10–12, 87, 93, 99, 105–108, 128–136 and applicable FAQ answers.
Preserve separate activation, target and Burst rules, group accounting,
Fireteam creation versus continuing integrity, succession timing,
Coherency bonuses and explicit subtype exceptions.

Source reconciliation required before publication: the Coordinated Orders
record's general Controller prohibition omits the Ancillary Controller
exception explicitly stated on rulebook file page 107 and already curated
under Peripheral and Fireteam General. This checkpoint records the finding
without changing the rules corpus or publication databases.

Report: `local/research/catalog-comparisons/systematic-14-verified.json`
(summary lines 49166–49199): 158 candidates, 147 accepted, eleven
rejected; 105 of 453 semantic and six of 37 supporting entries reviewed,
1,588 inventory entries pending. No missing endpoints, stale decisions
or orphan reviews. Next review the five Peripheral types, Cyberplug,
Fireteam types and Levels, and related supporting terms.

### Systematic checkpoint 15 — Peripheral and Fireteam variants

Completed all five Peripheral types, Cyberplug, Duo, Haris, Core,
Fireteam Level and Bonuses, Fireteam Level, Fireteam Leader,
Fireteams Chart and the Peripheral terminology entry. Retained the
four Fireteam type/Level comparisons. Accepted Ancillary/Synchronized,
Control/Synchronized and Cyberplug/Servant; rejected Control/Servant
because shared unlimited operating distance does not establish a
functional alternative to delegated recovery.

Evidence: verified English N5.3 and FAQ v0.1 SHA-256 pins; rulebook file
pages 90, 106–108, 132–136 and 173, applicable FAQ answers and existing
curated source discrepancy notes. Preserve subtype-specific Coherency,
activation and targeting, Ancillary deployment and team eligibility,
Cyberplug Connected/Autonomous exceptions and Servant recovery
restrictions. Preserve Fireteam formation versus continuing Type,
chart equivalence, cumulative bonuses and unresolved source conflicts.
The Cyberplug granting Skill and supporting rule/term definitions
do not need duplicate subtype or family comparisons.

Report: `local/research/catalog-comparisons/systematic-15-verified.json`
(summary lines 49292–49325): 162 candidates, 150 accepted, twelve
rejected; 119 of 453 semantic and six of 37 supporting entries reviewed,
1,574 inventory entries pending. No missing endpoints, stale decisions
or orphan reviews. Next review support and profile modification Skills,
including deployment-independent equipment and Attribute modifiers.

### Systematic checkpoint 16 — Support and profile modification

Completed Booty, MetaChemistry, RemDriver, TAGCom, Morpho-scan,
Infinity Spec-Ops, Transmutation, Request SpecBall and Request Speedball.
Accepted five comparisons: Booty/MetaChemistry, RemDriver/TAGCom,
Morpho-scan/Transmutation, Infinity Spec-Ops/Transmutation and
Request SpecBall/Request Speedball. Preserve the granting relationship
between Spec-Ops and its supply procedure, and the Escape System
variant relationship with Transmutation rather than duplicating comparisons.

Evidence: verified English N5.3 and FAQ v0.1 SHA-256 pins; rulebook file
pages 84, 86–87, 98, 101, 103, 110, 115, 117 and 128, and curated
source notes. Distinguish random additive deployment benefits,
assigned versus Combat Group-wide machine support, copied Attributes
versus predefined profile changes, shared Wounds and applicable States,
and the two supply-drop procedures. Preserve the English SpecBall
introduction wording discrepancy and the variant-specific conditions.

Report: `local/research/catalog-comparisons/systematic-16-verified.json`
(summary lines 49453–49486): 167 candidates, 155 accepted, twelve
rejected; 128 of 453 semantic and six of 37 supporting entries reviewed,
1,565 inventory entries pending. No missing endpoints, stale decisions
or orphan reviews. Next review Close Combat specialization and
related attack mechanics.

### Systematic checkpoint 17 — Close Combat specialization

Completed Berserk, Guard, Martial Arts, Natural Born Warrior and the
five supporting Martial Arts Levels. Retained both previously accepted
comparisons: Berserk/Guard and Martial Arts/Natural Born Warrior.
No duplicate Level-specific comparisons are necessary. Protheion
remains reviewed through its earlier recovery comparison.

Evidence: verified English N5.3 and FAQ v0.1 SHA-256 pins; rulebook file
pages 29, 76, 86, 95, 100–101, 103 and 172, and the FAQ Movement
clarification. Preserve actual contact and full-declaration Idle on
failed Berserk reach, Guard's contact-dependent effects for both
combatants and Aerial restriction, exact non-cumulative Martial Arts
Levels, Burst versus Special Dice, and Natural Born Warrior's
opposing-CC-Attack Face to Face requirement and negative MOD scope.

Report: `local/research/catalog-comparisons/systematic-17-verified.json`
(summary lines 49453–49486): 167 candidates, 155 accepted, twelve
rejected; 132 of 453 semantic and eleven of 37 supporting entries
reviewed, 1,556 inventory entries pending. No missing endpoints, stale
decisions or orphan reviews. Next review ordinary attack mechanics,
including CC Attack, BS Attack, their specialized alternatives and
related attack MODs.

### Systematic checkpoint 18 — Ordinary and specialized attack methods

Completed BS Attack, CC Attack, Intuitive Attack, Speculative Attack,
Triangulated Fire, and the three supporting Attribute-replacement variants
BS=11, BS=12 and CC=21. Accepted BS Attack/CC Attack, BS Attack/Intuitive
Attack and BS Attack/Speculative Attack; retained Intuitive/Speculative
Attack and BS Attack/Triangulated Fire. No duplicate value-specific pairs.

Evidence: verified English N5.3 and FAQ v0.1 SHA-256 pins; rulebook file
pages 39–40, 48–49, 51–52, 75 and 118, and FAQ file pages 2–4.
Preserve contact versus LoF, eligible-item exceptions, Attribute selection,
Burst and ammunition declarations, shooting into CC, Coup de Grâce,
multi-Trooper CC bonuses, protected-target and trajectory requirements,
specialized MOD scope, retry limits, Main Target and template placement.
The FAQ confirms applicability of BS Attack MODs to qualifying Skills,
subject to their specific restrictions and the Long Skill +1 SD exclusion.
Preserve SRC-032. Guided is a profile-qualified BS Attack variant; defer
its exact catalog/expansion identities and Targeted interaction to the
applicable variant review. No runtime or curated rule changes.

Report: `local/research/catalog-comparisons/systematic-18-final.json`
(summary lines 49562–49595): 170 candidates, 158 accepted, twelve
rejected; 137 of 453 semantic and 14 of 37 supporting entries reviewed,
1,548 inventory entries pending. No missing endpoints, stale decisions
or orphan reviews. All four publication database hashes are unchanged.
Next review attack MOD Skills and Equipment, including Marksmanship,
X Visor and Surprise Attack, then reactive fire and related Traits.

### Systematic checkpoint 19 — Attack MODs and countermeasures

Completed Marksmanship, X-Visor and Surprise Attack; refreshed Mimetism,
Combat Instinct and Multispectral Visor. Retained Marksmanship/X-Visor.
Accepted Marksmanship/Multispectral Visor, Mimetism/Surprise Attack and
Combat Instinct/Surprise Attack (a direct counter, not an alternative).

Evidence: verified English N5.3 and FAQ v0.1 SHA-256 pins; rulebook file
pages 88, 100, 102, 114, 119, 125 and 127 and FAQ file page 3.
Preserve distinct negative MOD sources, unchanged Saving Roll benefits,
shared Albedo, White Noise and Reflective countermeasures, Visor Levels,
Range-band scope, and conditional Active Turn Surprise Attack eligibility.
Surprise Attack applies only to targeted opponents' Face to Face ARO
Rolls; preserve Attribute-specific and multiple-attacker non-stacking
rules. Combat Instinct does not independently grant ARO eligibility.

Report: `local/research/catalog-comparisons/systematic-19-verified.json`
(summary lines 49668–49701): 173 candidates, 161 accepted, twelve
rejected; 140 of 453 semantic and 14 of 37 supporting entries reviewed,
1,545 inventory entries pending. No missing endpoints, stale decisions
or orphan reviews. All four publication database hashes are unchanged.
Next review reactive fire and related Traits, including Total Reaction,
Neurocinetics, Enhanced Reaction and Suppressive Fire.

### Systematic checkpoint 20 — Reactive fire

Completed Total Reaction, Neurocinetics, Enhanced Reaction and the
Suppressive Fire Skill, State and Trait. Retained the three existing
Total Reaction comparisons with Neurocinetics, Enhanced Reaction and
Suppressive Fire; no redundant pairs or duplicate State/Trait comparisons.

Evidence: verified English N5.3 and FAQ v0.1 SHA-256 pins; rulebook file
pages 36, 55, 60, 75, 85, 104, 116, 127, 136, 171 and 175.
Preserve optional full weapon Burst, obligatory Active Turn tradeoff,
fixed B2 sustained Supportware, and SF Mode B3 with changed Range bands.
Retain the SF State's distinct opponent MOD, single-target restriction,
cancellation conditions, Fireteam and G: Jumper exceptions and original
non-Range/Burst weapon values. Distinguish Special Dice from Burst.
Do not infer a combined-effect ruling for overlapping Burst mechanisms.

Report: `local/research/catalog-comparisons/systematic-20-verified.json`
(summary lines 49668–49701): 173 candidates, 161 accepted, twelve
rejected; 146 of 453 semantic and 14 of 37 supporting entries reviewed,
1,539 inventory entries pending. No missing endpoints, stale decisions
or orphan reviews. All four publication database hashes are unchanged.
Next review Hacking infrastructure and Supportware, followed by
individual Hacking Program effects.

### Systematic checkpoint 21 — Hacking infrastructure and Supportware

Completed Hacker, all four Hacking Device types, Repeater, Deployable
Repeater, FastPanda, Pitcher, Supportware, Hacking Area and Zone of
Control. Retained eight existing device and Repeater comparisons. Added
Hacking Area/Zone of Control to distinguish network reach from local
geometry and ordinary reaction eligibility.

Evidence: verified English N5.3 and FAQ v0.1 SHA-256 pins; rulebook file
pages 20, 54–58, 60, 73, 82, 175 and 186–187; FAQ file pages 2–3.
Preserve default Program sets versus assigned Programs and Upgrades,
enemy Repeater access and Firewall restrictions, carried versus placed
network nodes, placement methods, timing and use counts, and sustained
Supportware exclusivity and cancellation. Retain SRC-001 and revised
Pitcher Range bands; no inferred general Upgrade or reaction permission.

Report: `local/research/catalog-comparisons/systematic-21-final.json`
(summary lines 49702–49735): 174 candidates, 162 accepted, twelve
rejected; 158 of 453 semantic and 14 of 37 supporting entries reviewed,
1,527 inventory entries pending. No missing endpoints, stale decisions
or orphan reviews. All four publication database hashes are unchanged.
Next review individual Hacking Program effects and relevant States.

### Systematic checkpoint 22 — Hacking Program effects

Completed ten remaining Hacking Programs and Reset; refreshed Enhanced
Reaction and retained the completed Cybermask review. All twelve Hacking
Programs now have completed semantic reviews. Added Assisted Fire/Enhanced
Reaction, Enhanced Reaction/Fairy Dust, Carbonite/Total Control and Zero
Pain/Reset. Retained the Controlled Jump/Combat Jump rejection.

Evidence: verified English N5.3 and FAQ v0.1 SHA-256 pins; rulebook file
pages 55, 59–61, 85 and 100; FAQ file page 1. Preserve target eligibility,
active and reactive Burst, ammunition, PS and Saving Roll resolution,
Critical additional Saves, State effects and cancellation. Distinguish
individual REM Supportware from whole-type benefits and preserve whole-
Program replacement cancellation. Controlled Jump is immediate and excludes
Speedballs; White Noise and Cybermask have distinct NFB durations.

Report: `local/research/catalog-comparisons/systematic-22-final.json`
(summary lines 49828–49861): 178 candidates, 166 accepted, twelve
rejected; 169 of 453 semantic and 14 of 37 supporting entries reviewed,
1,516 inventory entries pending. No missing endpoints, stale decisions
or orphan reviews. All four publication database hashes are unchanged.
Next review target marking and attack prevention, including Forward
Observer, Dodge, and remaining relevant defense mechanisms.

### Systematic checkpoint 23 — Target marking and defensive declarations

Completed Forward Observer, Flash Pulse, Dodge and Alert!; refreshed Reset.
Added Forward Observer/Flash Pulse, Dodge/Reset and Alert!/Dodge.
Retained the existing Spotlight/Forward Observer and Zero Pain/Reset
comparisons. Corrected the preceding Reset review: both Dodge and Reset
can oppose Guided BS Attacks, and a successful opposing Reset also cancels
Targeted State.

Evidence: verified English N5.3 and FAQ v0.1 SHA-256 pins; rulebook file
pages 39–40, 75, 77, 79–80, 85, 92, 96, 160, 171 and 186.
Preserve Forward Observer's no-Save Targeted effect versus Flash Pulse's
Stun BTS Save, the latter's bilingual source discrepancy disposition,
Dodge's conditional PH penalties, movement and State cancellation,
and Alert!'s automatic facing change without an ARO. Retain the
PDF-based Dodge (ARM+3) reading and unresolved Wiki discrepancy.

Report: `local/research/catalog-comparisons/systematic-23-final.json`
(summary lines 49927–49960): 181 candidates, 169 accepted, twelve
rejected; 173 of 453 semantic and 14 of 37 supporting entries reviewed,
1,512 inventory entries pending. No missing endpoints, stale decisions
or orphan reviews. All four publication database hashes are unchanged.
Next review visibility zones and their creation methods, including Smoke,
Eclipse and White Noise, and remaining relevant ammunition and Traits.

### Systematic checkpoint 24 — Visibility zones

Completed Smoke, Eclipse, Low Visibility, Poor Visibility, Zero Visibility,
White Noise Zone, Visibility Zone, Saturation and Reflective. Retained five
existing comparisons covering visibility effects and their creation methods;
White Noise Program remains reviewed. Added Saturation/Visibility Zone.

Evidence: verified English N5.3 and FAQ v0.1 SHA-256 pins; rulebook file
pages 61, 64, 66, 125, 143–144 and 175. Preserve conditional Smoke/Eclipse
opposition and Template retention, scenery truncation, Visor exceptions,
selective White Noise effects, return-fire rules, and nonstacking Visibility
MODs. Saturation instead modifies allocated Burst and may coexist with
Visibility. Reflective is a shared Trait, not a separate zone or procedure.

Report: `local/research/catalog-comparisons/systematic-24-final.json`
(summary lines 49959–49992): 182 candidates, 170 accepted, twelve
rejected; 182 of 453 semantic and 14 of 37 supporting entries reviewed,
1,503 inventory entries pending. No missing endpoints, stale decisions
or orphan reviews. All four publication database hashes are unchanged.
Next review deployable equipment and delivery methods, including Disco
Baller, Activate Disco Ball, Drop Bears and related Traits.

### Systematic checkpoint 25 — Deployable placement and delivery

Completed Minelayer, Place Deployable, Prior Deployment, Disco Baller,
Activate Disco Ball, Deactivator, Drop Bears, Mine Dispenser, Deployable,
Double Shot, Disposable (X), Indiscriminate and Targetless. Refreshed Pitcher.
Added Minelayer/Place Deployable, Minelayer/Prior Deployment, Disco Baller/
Pitcher and Deactivator/Activate Disco Ball; retained existing delivery
and Trait comparisons and the rejected scenario-console comparison.

Evidence: verified English N5.3 and FAQ v0.1 SHA-256 pins; rulebook file
pages 64, 71–73, 82, 102, 121 and 175; FAQ file pages 2–3. Preserve
deployment-time versus in-play placement, distinct enemy exclusion rules,
supported surfaces, occupied-location fallback, Conclusion timing,
shared and failed-use expenditure, and launcher/object separation.
Disco Ball reactivation is separate from enemy Deployable removal;
successful removal does not prevent current-Order triggering.

Report: `local/research/catalog-comparisons/systematic-25-final.json`
(summary lines 50086–50119): 186 candidates, 174 accepted, twelve
rejected; 195 of 453 semantic and 14 of 37 supporting entries reviewed,
1,490 inventory entries pending. No missing endpoints, stale decisions
or orphan reviews. All four publication database hashes are unchanged.
Next review triggered Deployable Weapons and automated reactions,
including Mines, Cybermines, Boost, Perimeter and turrets.

### Systematic checkpoint 26 — Triggered Deployables and automated attacks

Completed Mines, Cybermine, Chest Mine, WildParrot, Crazykoala, Madtraps,
Armed Turret, Boost, Perimeter and Concealed. Retained six existing
comparisons; added Armed Turret/Crazykoala to distinguish stationary
attack declarations from contact-seeking single-use Boost.

Evidence: verified English N5.3 and FAQ v0.1 SHA-256 pins; rulebook file
pages 69–70, 72, 74, 82 and 175; FAQ file page 3. Preserve separate
placement and triggering conditions, Marker and Aerial exclusions,
template-based Trigger Areas and allied safety, Normal Dodge versus
Reset, and later Dodge/Guts movement exemptions. Preserve WildParrot
Non-Lethal Trait and all existing Mine and Armed Turret profile source
discrepancies, including the separate turret E/Mitter Saving Roll issue.

Report: `local/research/catalog-comparisons/systematic-26-final.json`
(summary lines 50118–50151): 187 candidates, 175 accepted, twelve
rejected; 205 of 453 semantic and 14 of 37 supporting entries reviewed,
1,480 inventory entries pending. No missing endpoints, stale decisions
or orphan reviews. All four publication database hashes are unchanged.
Next review remaining persistent deployed support equipment and terrain
effects, including Dazer and Deployable Cover; then named Mine profiles.

### Systematic checkpoint 27 — Persistent deployed equipment and terrain

Reviewed Dazer, Difficult Terrain and Special Terrain; refreshed Deployable
Cover and retained the existing Terrain Skill review. Added Dazer/Deployable
Cover and Dazer/Difficult Terrain to distinguish persistent battlefield
equipment, physical scenery and the optional terrain characteristic. Special
Terrain is the configuration umbrella, not a competing effect.

Evidence: verified English N5.3 and FAQ v0.1 SHA-256 pins; rulebook file
pages 82, 116, 121–122, 143–144 and 186; FAQ file page 3. Preserve Dazer's
contact placement versus its Zone of Control effect, infinite height, explicit
Terrain (Total) exception and unresolved S0/S1 discrepancy
(RR-AW-OBJECT-002). Preserve Difficult Terrain's contact interruption and
later movement reduction, ordinary matching Terrain Skill scope, and
Deployable Cover's variant, removal and movement restrictions.

Report: `local/research/catalog-comparisons/systematic-27-final.json`
(summary lines 50184–50217): 189 candidates, 177 accepted, twelve
rejected; 208 of 453 semantic and 14 of 37 supporting entries reviewed,
1,477 inventory entries pending. No missing endpoints, stale decisions
or orphan reviews. All four publication database hashes are unchanged.
Next review named Mine profiles and ammunition-specific differences.

### Systematic checkpoint 28 — Named Mine profiles

Reviewed AP Mine, E/M Mine, Monofilament Mine, PARA Mine, Shock Mine and
Viral Mine. Added four profile-level comparisons: AP/Shock,
AP/Monofilament, E/M/PARA and Shock/Viral. These distinguish saving
attributes, roll counts, damage and resulting States without duplicating
the shared Mines placement and triggering comparison or constructing
every possible pair.

Evidence: verified English N5.3 and FAQ v0.1 SHA-256 pins; rulebook file
pages 63–65, 72, 174–176 and 181, with the existing curated delivery
and source reconciliation. Preserve Monofilament's printed Normal
Ammunition, ARM=0 and Dead State effect; Viral's printed one BTS Save
versus target-dependent BioWeapon (DA+Shock) resolution; and PARA's
reference-marker discrepancy. Preserve the shared Mine object Silhouette
discrepancy and existing Cybermine and Chest Mine exceptions.

Report: `local/research/catalog-comparisons/systematic-28-final.json`
(summary lines 50321–50354): 193 candidates, 181 accepted, twelve
rejected; 214 of 453 semantic and 14 of 37 supporting entries reviewed,
1,471 inventory entries pending. No missing endpoints, stale decisions
or orphan reviews. All four publication database hashes are unchanged.
Next review the remaining Ammunition definitions and their existing
comparisons, then related combined-ammunition and weapon-property effects.

### Systematic checkpoint 29 — Ammunition definitions

Reviewed Normal, AP, DA, E/M, EXP, PARA, Shock, Stun and T2; retained
the existing Smoke and Eclipse reviews. All eleven Ammunition definitions
are now reviewed. Retained six accepted comparisons and the rejected
redundant EXP/T2 pair; no new candidate pairs are needed for this group.

Evidence: verified English and Spanish N5.3 and English FAQ v0.1
SHA-256 pins; English rulebook file pages 63–65, 67 and 95–96 and
Spanish file page 67. Preserve separate saving-attribute, roll-count,
Wound-count and State-effect axes, mandatory DA/EXP rolls, E/M and Stun
Guts eligibility, PARA's no-PH exception, Shock's VITA 1 condition,
and T2's distinct hit and extra Critical roll effects. Preserve the
English/Spanish T2 Saving Roll Attribute discrepancy and applicable
Immunity scope, including the weapon-specific Flash Pulse example.
Combined Ammunition is not a set of independent Critical rolls.

Report: `local/research/catalog-comparisons/systematic-29-final.json`
(summary lines 50321–50354): 193 candidates, 181 accepted, twelve
rejected; 223 of 453 semantic and 14 of 37 supporting entries reviewed,
1,462 inventory entries pending. No missing endpoints, stale decisions
or orphan reviews. All four publication database hashes are unchanged.
Next review combined-ammunition, combined-saving-roll and weapon-property
effects, distinguishing them from weapon Traits and printed profiles.

### Systematic checkpoint 30 — Weapon Properties and combined effects

Reviewed all twelve application-owned Weapon Properties: AP+DA, AP+EXP,
AP+Shock, AP+T2, Breaker, K1, Monofilament, MULTI, N+E/M, Plasma,
Silenced and Viral. Added eight accepted comparisons; Silenced has no
useful standalone property alternative. Retained the canonical origins
and exact reviewed profile membership in the existing Weapon Property
configuration, without adding official Ammunition or Trait definitions.

Evidence: verified English and Spanish N5.3 and English FAQ v0.1
SHA-256 pins; English rulebook file pages 63–67, 95–96, 174–175,
177, 180–183 and 185–186; Spanish file page 67; existing source
reconciliation and reviewed property profiles. Distinguish combined
ammunition effects, combined Saving Attributes, selectable modes,
defense reduction and conditional BioWeapon effects. Preserve T2's
Critical exception, Silenced Pistol's specific BTS/2 and Silent (-6),
Monofilament's Immunity example, and the separate Armed Turret E/Mitter
roll-count discrepancy. Plasma retains both Saving Attributes under
Immunity (Enhanced); its Critical adds an ARM roll.

Report: `local/research/catalog-comparisons/systematic-30-final.json`
(summary lines 50600–50633): 201 candidates, 189 accepted, twelve
rejected; 235 of 453 semantic and 14 of 37 supporting entries reviewed,
1,450 inventory entries pending. No missing endpoints, stale decisions
or orphan reviews. All four publication database hashes are unchanged.
Next review remaining Weapon Traits governing Saving Rolls, damage,
State effects and target eligibility.

### Systematic checkpoint 31 — Damage and target-eligibility Traits

Reviewed eight remaining Weapon Traits: Anti-materiel, ARM=0, BioWeapon,
BTS=0, Continuous Damage, Non-Lethal, State and Target (Attribute).
Added three accepted comparisons: ARM=0/BTS=0, BioWeapon/Target
(Attribute), and DA/Continuous Damage. Refreshed the DA review to retain
its existing ammunition comparisons alongside the new Trait comparison.
Anti-materiel, Non-Lethal and State have no useful standalone alternative.

Evidence: verified English and Spanish N5.3 and English FAQ v0.1
SHA-256 pins; English rulebook file pages 63–65, 95–96, 174–175 and 177.
Distinguish zeroing from halving defense Attributes, fixed mandatory
Saving Rolls from conditional repetition, and target-dependent additional
effects from restrictions on target eligibility. Preserve the extra
Critical roll exception for Continuous Damage, applicable Immunity,
Non-Lethal precedence, the State: Stunned exception and the unresolved
Kobra Pistol CC Anti-materiel source conflict (SRC-021).

Report: `local/research/catalog-comparisons/systematic-31-final.json`
(summary lines 50704–50737): 204 candidates, 192 accepted, twelve
rejected; 243 of 453 semantic and 14 of 37 supporting entries reviewed,
1,442 inventory entries pending. No missing endpoints, stale decisions
or orphan reviews. All four publication database hashes are unchanged.
Next review remaining Weapon Traits governing attack declarations,
Burst, attack Attributes and Templates.

### Systematic checkpoint 32 — Attack declaration and remaining Weapon Traits

Reviewed fourteen remaining Weapon Traits: ARO, BS Weapon (PH), BS
Weapon (WIP), Burst (B), Burst: Single Target, CC, Direct Template,
Impact Template, Improvised, Intuitive Attack, Non-Reloadable, Silent
(X), Speculative Attack and Zone of Control (ZoC). Added the accepted
BS Weapon (PH)/BS Weapon (WIP) comparison and retained the existing
Direct/Impact Template and Disposable/Non-Reloadable comparisons.
Permission Traits and generic profile fields do not need duplicate
comparisons of their associated Skills or rules. All 33 Weapon Traits
now have completed reviews.

Evidence: verified English and Spanish N5.3 and English FAQ v0.1
SHA-256 pins; English rulebook file pages 39, 43–49, 83, 120,
174–175 and 182, Spanish file page 182, FAQ file page 2 and prior
Fireteam and Immunity reconciliation. Preserve Guided restrictions on
PH/WIP attacks, the WIP-specific BS Attack (Shock) Skill restriction,
Direct Template secondary-target LoF, separate Impact Template
opposition, Non-Reloadable precedence and Silent's unresolved
bilingual wording and Immunity timing questions.

Report: `local/research/catalog-comparisons/systematic-32-final.json`
(summary lines 50736–50769): 205 candidates, 193 accepted, twelve
rejected; 257 of 453 semantic and 14 of 37 supporting entries reviewed,
1,428 inventory entries pending. No missing endpoints, stale decisions
or orphan reviews. All four publication database hashes are unchanged.
Next review troop types, classifications and their functional distinctions.

### Systematic checkpoint 33 — Troop Types and Trooper Classifications

Reviewed all eight embedded Troop Types and eleven embedded classification
identities. Added three accepted Troop Type comparisons: HI/LI, HI/VH
and REM/TAG, based on explicit default Hackable, E/M, movement, leadership
and Hacking Program restrictions. MI, SK and WB do not require additional
redundant comparisons of the representative type distinctions.

Evidence: verified English N5.3 and English FAQ v0.1 SHA-256 pins;
English rulebook file pages 8, 18, 32, 59, 61, 64 and 169, and
RS-BR-UP-003/004. Classifications identify roles and can matter for
mission composition; no individual combat mechanics are defined by
the classification list. Preserve the combined Headquarters/Mechanized
Army filter identity without treating it as another official classification.
Peripheral is listed as a Troop Type in the rulebook but is not a ninth
embedded Army filter identity in this inventory; the separate Peripheral
rules remain authoritative. Do not infer fixed Attributes, Training,
Skills, Hackable status or tactical quality from descriptive names.

Report: `local/research/catalog-comparisons/systematic-33-final.json`
(summary lines 50838–50871): 208 candidates, 196 accepted, twelve
rejected; 276 of 453 semantic and 14 of 37 supporting entries reviewed,
1,409 inventory entries pending. No missing endpoints, stale decisions
or orphan reviews. All four publication database hashes are unchanged.
Next review remaining profile Attributes and related rules vocabulary.

### Systematic checkpoint 34 — Profile Attributes

Reviewed all thirteen embedded Attribute definitions. Accepted five
comparisons: ARM/BTS, BS/CC, PH/WIP, STR/VITA and Cost/SWC. AVA, MOV
and Silhouette do not require standalone alternatives. Regular and
Irregular Training were already reviewed; their Order comparison remains
canonical. Retain Army Points and Unit Profile for the remaining terminology
review, where related concepts can be assessed together.

Evidence: verified English and Spanish N5.3 SHA-256 pins; both rulebooks
file pages 9–10, English file pages 7–8, 36–38, 52, 54, 63–65,
90–91 and 174–175. Distinguish defense Attributes from the Saving
Roll procedure, default attack Attributes from substituted Attributes,
durability from defense and points budgets from availability. Preserve
the normal VITA/STR Wound thresholds, recovery eligibility, conditional
Shock effect on VITA 1, target-specific Traits, extra SWC convention
and the distinction between an absent Attribute and numeric zero. A
dash prohibits Skills requiring that Attribute; absent MOV specifically
means the Trooper cannot move. Silhouette is a template identifier,
not a linear size measurement.

Report: `local/research/catalog-comparisons/systematic-34-final.json`
(summary lines 51013–51046): 213 candidates, 201 accepted, twelve
rejected; 289 of 453 semantic and 14 of 37 supporting entries reviewed,
1,396 inventory entries pending. No missing endpoints, stale decisions
or orphan reviews. All four publication database hashes are unchanged.
Next review remaining profile and Army List terminology, then other
semantic and supporting identities.

### Systematic checkpoint 35 — Army List and profile terminology

Reviewed ten embedded terms. Accepted four comparisons: Generic Army /
Sectorial Army, Army Points / Victory Points, Trooper / Unit, and Unit /
Unit Profile. Army List, Faction and Vanilla were reviewed without standalone
comparisons. Vanilla is community shorthand for Generic Army, not a third
Army type.

Evidence: verified English N5.3 SHA-256 pin; file pages 7–10 and 173;
existing reviewed community terminology and scoring comparisons. Preserve
selected Army roster and AVA, the distinction between an individual game
element and a Unit identity, profile-option differences, Peripheral Order
restrictions, and specific exceptions to normal Victory Points accounting.
Do not conflate Victory Points with scenario Objective Points.

Report: `local/research/catalog-comparisons/systematic-35-final.json`
(summary lines 51142–51175): 217 candidates, 205 accepted, twelve
rejected; 299 of 453 semantic and 14 of 37 supporting entries reviewed,
1,386 inventory entries pending. No missing endpoints, stale decisions
or orphan reviews. All four publication database hashes are unchanged.
Next review remaining game-element and alignment terminology.

### Systematic checkpoint 36 — Game elements and alignment

Reviewed twelve embedded terms. Accepted seven comparisons: Ally / Enemy,
Enemy / Hostile, Hostile / Neutral, Marker / Model, Marker / Token,
State Token / Token, and Deployable Equipment / Deployable Weapon.
Scenery Element and Target were reviewed without standalone comparisons.

Evidence: verified English N5.3 SHA-256 pin; file pages 70, 72 and 173;
existing curated terminology. Preserve the distinctions between alignment,
representation, game-element identity and rule-specific target eligibility.
Hostile alignment is distinct from the Hostile Label. The Armed Turret
and Mine rules illustrate representation-specific effects; do not extend
these examples into general targeting restrictions. Physical tokens are
not necessarily deployable representations.

Report: `local/research/catalog-comparisons/systematic-36-final.json`
(summary lines 51357–51390): 224 candidates, 212 accepted, twelve
rejected; 311 of 453 semantic and 14 of 37 supporting entries reviewed,
1,374 inventory entries pending. No missing endpoints, stale decisions
or orphan reviews. All four publication database hashes are unchanged.
Next review remaining embedded terminology and Labels.

### Systematic checkpoint 37 — Embedded terminology and Labels

Reviewed the six remaining embedded terms and all 24 Labels. Accepted
eight comparisons: Airborne Deployment / Superior Deployment, BS Attack /
CC Attack, CC Attack / CC Special Skill, Comms Attack / Comms Equipment,
Comms Equipment / Hackable, No LoF / No Roll, Obligatory / Optional, and
Private Information (Label) / Open Information (term).

Evidence: verified English N5.3 SHA-256 pin; file pages 7, 133 and 174;
existing curated definitions and review evidence. Preserve distinctions
between action classification, targeting, resolution, declaration choice
and information disclosure. Do not duplicate comparisons of separately
scoped terms, Traits or Skills. FAQs is a reference classification, not a
gameplay effect. Preserve the Assignable (Transmutation) bilingual timing
discrepancy and existing FTO option restrictions. Community terminology
dispositions rely on the existing reviewed secondary-source definitions;
the community source was not freshly rechecked.

Report: `local/research/catalog-comparisons/systematic-37-final.json`
(summary lines 51604–51637): 232 candidates, 220 accepted, twelve
rejected; 341 of 453 semantic and 14 of 37 supporting entries reviewed,
1,344 inventory entries pending. No missing endpoints, stale decisions
or orphan reviews. All four publication database hashes are unchanged.
Next reconcile the remaining semantic identities and continue the
weapon and other unreviewed catalog groups.

### Systematic checkpoint 38 — Close-combat weapon profiles

Reviewed nine semantic CC weapon identities and accepted nine comparisons:
Normal / AP, AP / AP+EXP, AP+EXP / EXP, Normal / DA, DA / EXP,
Normal / E/M, E/M / PARA, Normal / Shock, and Shock / Viral.

Evidence: verified English and Spanish N5.3 SHA-256 pins; English file
pages 63–67, 174 and 177, Spanish file page 184. Both weapon charts
agree on these profiles. Preserve the differences between Saving Roll
count, protection Attribute and combined Ammunition; E/M CC Weapon has
the Normal component, PARA has no PS and targets PH-6, and Viral applies
BioWeapon (DA+Shock) only to VITA targets. Keep the existing Immunity
qualifications and the additional Saving Roll for Critical hits.
Printed variants without standalone semantic identities remain in the
expansion layer; this is not a review of every printed CC profile.

Report: `local/research/catalog-comparisons/systematic-38-final.json`
(summary lines 51960–51993): 241 candidates, 229 accepted, twelve
rejected; 350 of 453 semantic and 14 of 37 supporting entries reviewed,
1,335 inventory entries pending. No missing endpoints, stale decisions
or orphan reviews. All four publication database hashes are unchanged.
The remaining semantic inventory was inspected in the weapon section,
not fully categorized. Continue with pistol families and other pending
weapon groups, then reconcile the remaining semantic identities.

### Systematic checkpoint 39 — Pistol families and firing modes

Reviewed ten semantic pistol identities and the supporting Kobra Pistol
CC Mode; refreshed the previously reviewed DA CC Weapon. Accepted ten
comparisons covering the Normal baseline, Heavy and AP Heavy Pistol,
Breaker, Silenced and Stun Pistol, Boarding and MULTI modes, and Kobra's
separate BS and CC modes.

Evidence: verified English and Spanish N5.3 SHA-256 pins; English file
pages 63–68, 175, 177 and 182, Spanish file pages 68, 184 and 191; existing
curated source dispositions. Preserve the Kobra CC Mode DA Saving Roll
discrepancy and unresolved Anti-materiel conflict, the Stun Pistol Spanish
Wiki conflict, and the Silenced Pistol Immunity timing question. The
Spanish chart prints range bands for Boarding Pistol Blast Mode which
the English chart omits; the comparison relies on the shared Direct
Template and Intuitive Attack Traits, without adjudicating that difference.
Printed variants without standalone identities remain expansion work.

Report: `local/research/catalog-comparisons/systematic-39-final.json`
(summary lines 52355–52388): 251 candidates, 239 accepted, twelve
rejected; 360 of 453 semantic and 15 of 37 supporting entries reviewed,
1,324 inventory entries pending. No missing endpoints, stale decisions
or orphan reviews. All four publication database hashes are unchanged.
Continue with pending ranged weapon families, including rifle variants
and direct-template weapons.

### Systematic checkpoint 40 — Rifle families

Reviewed nine semantic identities and accepted eight comparisons covering
K1 Combi and Sniper Rifles, MULTI Rifle, MULTI Marksman and Sniper Rifles,
Breaker Marksman Rifle, and Plasma and Viral Sniper Rifles. The Marksman
Rifles family reference was reviewed without a standalone comparison.

Evidence: verified English and Spanish N5.3 SHA-256 pins; English file
pages 180, 183 and 185, Spanish file pages 186–188, applicable Ammunition
and Traits and existing curated source dispositions. Preserve the printed
ARM=0 attribute rather than creating a K1 Ammunition type; distinguish
alternative MULTI modes, mode-specific Burst and Traits, Plasma combined
Saving Attributes and Viral's conditional BioWeapon effects. Retain the
existing Breaker Marksman naming reconciliation. Printed profiles without
standalone semantic identities remain expansion work.

Report: `local/research/catalog-comparisons/systematic-40-final.json`
(summary lines 52676–52709): 259 candidates, 247 accepted, twelve
rejected; 369 of 453 semantic and 15 of 37 supporting entries reviewed,
1,315 inventory entries pending. No missing endpoints, stale decisions
or orphan reviews. All four publication database hashes are unchanged.
Continue with direct-template weapons and the other pending ranged groups.

### Systematic checkpoint 41 — Direct-template weapon families

Reviewed seven semantic identities. Revalidated three existing accepted
comparisons (Chain-colt / Chain Rifle, Chain-colt / Nanopulser and Sepsitor /
Sepsitor Plus), and accepted two additional comparisons: Chain Rifle /
Pulzar and Nanopulser / Pulzar. The Flamethrowers family reference was
reviewed without a standalone comparison.

Evidence: verified English and Spanish N5.3 SHA-256 pins; English file
pages 73, 178, 186 and 187, Spanish file pages 189 and 194–196.
Preserve the printed base profiles, template size and Saving Attribute
differences, and Sepsitor target eligibility and Disposable limit.
The individual Light and Heavy Flamethrower profiles and other printed
variants without standalone semantic identities remain expansion work.

Report: `local/research/catalog-comparisons/systematic-41-final.json`
(summary lines 52752–52785): 261 candidates, 249 accepted, twelve
rejected; 376 of 453 semantic and 15 of 37 supporting entries reviewed,
1,308 inventory entries pending. No missing endpoints, stale decisions
or orphan reviews. All four publication database hashes are unchanged.
Continue with pending ranged weapon groups, including the MULTI heavy
weapon profiles and launchers.

### Systematic checkpoint 42 — Heavy weapon and launcher modes

Reviewed five semantic identities and accepted four comparisons:
Hyper-Rapid Magnetic Cannon / MULTI Heavy Machine Gun, Hyper-Rapid
Magnetic Cannon / MULTI Spitfire, MULTI Heavy Machine Gun / MULTI
Spitfire, and Flammenspeer / Missile Launcher.

Evidence: verified English and Spanish N5.3 SHA-256 pins; English file
pages 178, 179, 185 and 187, Spanish file pages 183, 184, 192, 194 and
195. Preserve the EXP versus DA distinction in Anti-Materiel Mode,
different Burst and PS profiles, and mode-specific Traits. Flammenspeer
and Missile Launcher use separate Blast and Hit modes; only the Blast
modes carry the circular Impact Template. Retain the shared Disposable
limit and Continuous Damage for Flammenspeer, and three Saving Rolls
and Anti-materiel for Missile Launcher.

Report: `local/research/catalog-comparisons/systematic-42-final.json`
(summary lines 52909–52942): 265 candidates, 253 accepted, twelve
rejected; 381 of 453 semantic and 15 of 37 supporting entries reviewed,
1,303 inventory entries pending. No missing endpoints, stale decisions
or orphan reviews. All four publication database hashes are unchanged.
Continue with the remaining ranged and special weapon identities.

### Systematic checkpoint 43 — Remaining ranged and mixed weapon profiles

Reviewed four semantic identities and refreshed the AP+EXP CC Weapon
review. Accepted AP Thunderbolt / E/Mitter and AP+EXP CC Weapon /
D-Charges. Mixed Weapons is a shared rule for alternative BS and CC
modes, not a standalone selectable profile, and was reviewed without
a comparison.

Evidence: verified English and Spanish N5.3 SHA-256 pins; English file
pages 63–64, 68, 70, 177 and 186, Spanish file pages 184 and 193–195,
and existing curated source dispositions. Retain the AP Thunderbolt
archived Wiki Ammunition discrepancy. Preserve D-Charges' shared
Disposable limit, Improvised CC Mode and separate Demolition Mode.
Standard Thunderbolt and other concrete profiles without standalone
semantic identities remain expansion work.

Report: `local/research/catalog-comparisons/systematic-43-final.json`
(summary lines 52990–53023): 267 candidates, 255 accepted, twelve
rejected; 385 of 453 semantic and 15 of 37 supporting entries reviewed,
1,299 inventory entries pending. No missing endpoints, stale decisions
or orphan reviews. All four publication database hashes are unchanged.
Continue with the remaining Pheroware and SymbioBomb identities,
then reconcile the outstanding semantic inventory before catalog review.

### Systematic checkpoint 44 — Pheroware and assignable resources

Reviewed two semantic identities and one supporting identity; refreshed
Trinity and SymbioMate. Accepted PT: Endgame / Trinity as damaging
WIP-based Comms Attacks with different targets, range, Saving Attributes
and expenditure, and SymbioBomb / SymbioMate as optional offensive/support
versus obligatory defensive single-use assignable resources. The PT family
is reviewed without a standalone comparison. SymbioBomb enables one PT
profile, not an additional attack profile.

Evidence: verified English and Spanish N5.3 and English FAQ SHA-256 pins;
English file pages 55, 61, 74, 126 and 182, Spanish file page 193.
No matching PT, SymbioBomb, SymbioMate or Trinity terms were found in the
selected FAQ. Preserve Endgame's printed Double Shot and the existing
Army legacy-label and missing-Trait discrepancies. Eraser and Mirrorball
lack standalone semantic identities; their concrete profiles remain for
catalog and expansion review.

Report: `local/research/catalog-comparisons/systematic-44-final.json`
(summary lines 53060–53093): 269 candidates, 257 accepted, twelve
rejected; 387 of 453 semantic and 16 of 37 supporting entries reviewed,
1,296 inventory entries pending. No missing endpoints, stale decisions
or orphan reviews. All four publication database hashes are unchanged.

#### Remaining semantic review groups

The complete 66-item pending semantic inventory in this report is grouped
below for subsequent bounded reviews. These are review groups, not candidate
pairs or dispositions. Supporting identities can be reviewed alongside
their functional group; count them separately from semantic records.

- Equipment (5): Baggage, Bangbomb, Cube, Cube 2.0 and TinBot. Include
  Reload and Unloaded in the Baggage review; consider the six pending
  supporting TinBot variants with their parent family.
- Fireteam terminology (2): Linkable and Pure Fireteam.
- General rules (22): Access Width, Automatic Reaction Order, Coherency,
  Deployment Phase, Distances and Measurements, Face to Face Rolls, Game
  Modes, Game Sequence, General Movement, Initiative Roll, Line of Fire,
  Modifiers Explained, Moving and Measuring, Order Expenditure Sequence,
  Reinforcements Extra, Replacing Game Elements, Saving Rolls, Special
  Dice, Standard Specialist Troops, Standard Game, Template Weapons and
  Equipment, and Zones and Contact.
- Profile help (12): Attributes, Classification, Equipment, Hackable, ISC,
  Peripheral, Profile Options, Skills, Training/Orders, Troop Type, Unit
  Profile and Weapons.
- Skill types (6): ARO, Automatic, Basic Short Skill, Deployment Skill,
  Long Skill and Short Skill.
- Skills (9): Commlink, Idle, Journalist, Look Out, Non-Hackable, Reload,
  Request Reinforcements, Specialist Operative and Vulnerability.
- States (6): Dead, Engaged, Normal, Prone, Unconscious and Unloaded.
- Templates (3): Circular, Large Teardrop and Small Teardrop.
- Weapon (1): Feuerbach, still pending after the earlier launcher review.

Continue with Feuerbach and the remaining resource/Equipment groups before
general rules and vocabulary. Complete the semantic and supporting layers
before broad catalog review. Catalog coverage must explicitly validate
applicability of inherited semantic comparisons and variant differences
without creating duplicate canonical pairs; the existing item disposition
mechanism does not yet support that inheritance.

### Systematic checkpoint 45 — Final weapon and reload resources

Reviewed four semantic identities and refreshed Missile Launcher. Accepted
Feuerbach / Missile Launcher: both have PS 6 and Anti-materiel in two
alternative modes, but differ in Burst, ammunition, Saving Rolls, Template
application and range bands. Revalidated the existing Baggage / Reload
comparison without adding a duplicate candidate. Unloaded was reviewed
without a standalone comparison: it prevents use of the exhausted item
rather than disabling the Trooper as a whole.

Evidence: verified English and Spanish N5.3 SHA-256 pins; English file
pages 83, 120, 172, 175 and 186–187, Spanish file page 195, and existing
curated definitions. Preserve declared Reload's one-recipient-per-Order
limit, separate automatic States Phase recovery, Non-Reloadable exclusions,
already-deployed items and scenario-specific cancellation rules.

Report: `local/research/catalog-comparisons/systematic-45-final.json`
(summary lines 53098–53131): 270 candidates, 258 accepted, twelve
rejected; 391 of 453 semantic and 16 of 37 supporting entries reviewed,
1,292 inventory entries pending. No missing endpoints, stale decisions
or orphan reviews. All four publication database hashes are unchanged.

All standalone semantic weapon identities are now reviewed. Continue
with Bangbomb, Cube, Cube 2.0 and TinBot (including applicable supporting
variants), then the remaining Skills, States, general rules and vocabulary.

### Systematic checkpoint 46 — Remaining Equipment and TinBot options

Reviewed four semantic and six supporting identities; refreshed Dodge.
Accepted Bangbomb / Dodge (ARM+3), distinguishing the conditional PH
Roll modifier from the profile-specific ARM Saving Roll modifier, and
TinBot: ECM Guided / TinBot: Firewall, distinguishing attack scope and
the fixed Firewall Saving Roll bonus. Revalidated Cube / Cube 2.0.

TinBot itself was reviewed without a standalone comparison, as were the
Albedo, Discover, Neurocinetics and Repeater options: their underlying
effects or declaration are already defined separately. Retain the shared
owner eligibility, Fireteam distribution, strongest same-benefit MOD and
non-stacking rules. The printed Discover (+3) example is not a universal
modifier; the curated Army ReRoll occurrence is distinct. A TinBot Token
is not an independently targetable Repeater.

Evidence: verified English and Spanish N5.3 and English FAQ SHA-256 pins;
English file pages 55, 75, 120–122 and 126–127, Spanish file pages 75 and
124, and existing curated variant and source reconciliations. Preserve
the unresolved Wiki versus bilingual PDF Dodge (ARM+3) timing discrepancy.

Report: `local/research/catalog-comparisons/systematic-46-final.json`
(summary lines 53170–53203): 272 candidates, 260 accepted, twelve
rejected; 395 of 453 semantic and 22 of 37 supporting entries reviewed,
1,282 inventory entries pending. No missing endpoints, stale decisions
or orphan reviews. All four publication database hashes are unchanged.

All semantic Equipment identities are now reviewed. Continue with the
remaining Skills and States, then general rules and vocabulary.

### Systematic checkpoint 47 — Remaining States

Reviewed five semantic identities and refreshed Immobilized-A and
Foxhole. Accepted Engaged / Immobilized-A, distinguishing declaration
restrictions and Dodge cancellation, and Foxhole / Prone, distinguishing
fortified position from reduced Silhouette and movement. Revalidated
Dead / Unconscious. Normal was reviewed without a standalone comparison
because it provides the default and ordinary recovery baseline.

Evidence: verified the English N5.3 SHA-256 pin; English file pages
110, 159–161, 164, 168–169 and 172, with existing curated definitions.
Preserve Remote Presence's two Unconscious levels and scenario exceptions
to Dead State, the valid separation requirement for Engaged cancellation,
and Prone's separate movement and recovery restrictions.

Report: `local/research/catalog-comparisons/systematic-47-final.json`
(summary lines 53232–53265): 274 candidates, 262 accepted, twelve
rejected; 400 of 453 semantic and 22 of 37 supporting entries reviewed,
1,277 inventory entries pending. No missing endpoints, stale decisions
or orphan reviews. All four publication database hashes are unchanged.

All semantic State identities are now reviewed. Continue with the remaining
Skills, then general rules and vocabulary.

### Systematic checkpoint 48 — Remaining Skills

Reviewed eight semantic identities and refreshed Alert!, Courage, Firewall
and Immunity. Accepted Alert! / Look Out! (automatic versus declared facing
adjustment), Courage / Journalist (automatic personal Guts success versus
nearby Roll modifiers), Firewall / Non-Hackable (Roll protection versus
target eligibility), and Immunity / Vulnerability (protection and its
profile-specific exception).

Idle, Specialist Operative, Commlink and Request Reinforcements were reviewed
without standalone comparisons. Commlink enables the separate optional
Tactical Phase step; neither should be treated as an ordinary deployment
declaration. Retain the N4-origin annex warning and unresolved N5-specific
procedure status.

Evidence: verified English N5.3 and ITS Season 18 PDF SHA-256 pins; N5.3
English file pages 55, 77, 80–81, 90, 95–96, 99, 105, 112 and 118,
ITS Season 18 file page 27, and existing curated source reconciliations.
Preserve the unresolved SRC-027 Journalist (+3) Army qualifier.

Report: `local/research/catalog-comparisons/systematic-48-final.json`
(summary lines 53357–53390): 278 candidates, 266 accepted, twelve
rejected; 408 of 453 semantic and 22 of 37 supporting entries reviewed,
1,269 inventory entries pending. No missing endpoints, stale decisions
or orphan reviews. All four publication database hashes are unchanged.

All semantic Skill identities are now reviewed. Continue with general rules,
Skill-type vocabulary, Fireteam terms, Templates and profile help.

### Systematic checkpoint 49 — Spatial rules and Templates

Reviewed eight general rules and three Template identities; refreshed Zone
of Control. Accepted Line of Fire / Zone of Control, Distances and
Measurements / Moving and Measuring, Circular / Large Teardrop Template,
and Large / Small Teardrop Template.

Access Width, Coherency, General Movement Rules, Template Weapons and
Equipment, and Zones and Contact received no standalone comparisons:
these are shared procedures, definitions or constraints. Preserve
measurement timing, governing-rule exceptions, and the distinction between
Line of Fire or proximity and actual ARO eligibility.

Evidence: verified English N5.3 PDF SHA-256 pin; file pages 18–22, 27–30,
43–46, 49 and 145, with existing curated definitions. Retain the curated
published dimensions (Circular diameter 120 mm, Large Teardrop length
260 mm, Small Teardrop length 212 mm); estimated widths and head shapes
remain non-official measurements. Direct/Impact procedure is separate
from Template shape.

Report: `local/research/catalog-comparisons/systematic-49-final.json`
(summary lines 53490–53523): 282 candidates, 270 accepted, twelve
rejected; 419 of 453 semantic and 22 of 37 supporting entries reviewed,
1,258 inventory entries pending. No missing endpoints, stale decisions
or orphan reviews. All four publication database hashes are unchanged.

Continue with the remaining general rules, Skill types, Fireteam terms
and profile help.

### Systematic checkpoint 50 — Roll resolution and Skill types

Reviewed seven general rules and six Skill-type identities; refreshed
Guts Roll and Burst. Accepted Initiative Roll / Face to Face Rolls,
Face to Face Rolls / Saving Rolls, Guts Roll / Saving Rolls, Special
Dice / Burst, Basic Short Skills / Short Skills, Long Skills / Short
Skills, and ARO Skills / Automatic Skills.

Automatic Reaction Order, Modifiers Explained, Order Expenditure Sequence
and Deployment Skills received no standalone comparisons: shared procedures,
notation or classification rather than alternative mechanics. Preserve the
legal Order combinations, explicit ARO authorization, and the distinction
between opposition, hit effects and post-attack morale.

Evidence: verified English and Spanish N5.3 and English FAQ SHA-256 pins;
English file pages 13–15, 24–25, 37–39, 45, 75–76 and 136, Spanish file
pages 75 and 140, FAQ file page 3, and existing curated reconciliations.
Retain the unresolved Spanish Fireteam dice-cap discrepancy; +1 SD does
not increase Burst, and Coordinated Orders retain applicable SD MODs.

Report: `local/research/catalog-comparisons/systematic-50-final.json`
(summary lines 53729–53762): 289 candidates, 277 accepted, twelve
rejected; 432 of 453 semantic and 22 of 37 supporting entries reviewed,
1,245 inventory entries pending. No missing endpoints, stale decisions
or orphan reviews. All four publication database hashes are unchanged.

Remaining semantic inventory: seven general rules, two Fireteam terms
and twelve profile-help records. Finish these before the supporting layer
and explicit catalog comparison applicability work.

### Systematic checkpoint 51 — Game rules and Fireteam terminology

Reviewed seven remaining general rules and two Fireteam terms. Accepted
Game Modes / Standard Game, Reinforcements Extra / Standard Game, and
Linkable / Pure Fireteam. Distinguish recommended setup presets from actual
scoring and ending rules, optional force organization from victory conditions,
and historical membership shorthand from historical composition terminology.

Deployment Phase, Game Sequence, Replacing Game Elements and Specialist
Troops received no standalone comparisons: shared procedures or scoped
classification. Preserve the N4-origin Reinforcements annex warning and
historical Fireteam terminology provenance; neither Linkable nor Pure
Fireteam is a current universal binary attribute.

Evidence: verified English N5.3 and ITS Season 18 PDF SHA-256 pins;
English file pages 6, 15–17, 22, 132–133, 135, 146–147, 152, 154–155,
ITS18 file page 27 and existing curated reconciliations, including
RS-FT-TERM-001/002 in [rules semantics](rules-semantics.md).

Report: `local/research/catalog-comparisons/systematic-51-final.json`
(summary lines 53833–53866): 292 candidates, 280 accepted, twelve
rejected; 441 of 453 semantic and 22 of 37 supporting entries reviewed,
1,236 inventory entries pending. No missing endpoints, stale decisions
or orphan reviews. All four publication database hashes are unchanged.

Only twelve profile-help records remain in the semantic layer. Finish
these before the supporting layer and explicit catalog applicability work.

### Systematic checkpoint 52 — Profile help and semantic layer completion

Reviewed all twelve profile-help records against N5.3 English file pages
8–11, Spanish file page 9 (Hackable), and their curated definitions.
All resolve to Glossary anchors and received reviewed-no-comparison
dispositions. Troop Type and Trooper Classification are separate axes;
Unit Profile and Profiles and Loadouts describe complementary levels
of presentation. Their existing definitions already explain these
distinctions. Attributes, Training and Orders, Hackable, Peripheral,
Skills, Equipment and Weapons refer to mechanics or categories whose
canonical identities own the relevant comparisons. ISC is nomenclature,
not a mechanic. Preserve shared versus option-specific scope, missing
Attributes, target-specific Hacking Program requirements and Peripheral
notation without inventing redundant comparisons.

Report: `local/research/catalog-comparisons/systematic-52-final.json`
(summary lines 53833–53866): 292 candidates, 280 accepted, twelve
rejected; all 453 semantic entries reviewed (347 with comparisons,
106 without), and 22 of 37 supporting entries reviewed. Overall,
475 of 1,699 entries reviewed; 1,224 pending. No missing endpoints,
stale decisions or orphan reviews. All four publication database
hashes are unchanged.

Next, review the fifteen pending supporting identities, then implement
explicit validated applicability/coverage before broad catalog and
expansion review. Semantic completion does not imply catalog coverage.

### Systematic checkpoint 53 — Core scenarios and supporting layer completion

Reviewed four supporting core-scenario definitions and eleven scoped
rules or Skills against N5.3 English file pages 149–156 and existing
curated source reconciliations. Accepted three scoped comparisons:

- Hack Consoles / Pick Up Supply Boxes: contact-based Specialist
  actions, with a Normal WIP Roll versus roll-free acquisition.
- Carrying Supply Boxes / Controlling Supply Boxes: physical possession
  versus additional game-end scoring requirements.
- Dominate Quadrants / Controlling Supply Boxes: round-end eligible
  Victory Point superiority versus game-end qualifying possession.

The two scoped Killing definitions are identical; preserve their
individual mission scopes without duplicating a comparison. Console
and Supply Box placement rules, Designated Landing Area and Reinforced
Tactical Link received no standalone comparisons. The four supporting
scenario definitions also received no standalone comparisons: reserve
whole-mission comparisons for their distinct versioned scenario
inventory entries. The English 350-point Annihilation survival-band
discrepancy and existing Spanish-derived curated bands remain unchanged.

Report: `local/research/catalog-comparisons/systematic-53-final.json`
(summary lines 53926–53958): 295 candidates, 283 accepted, twelve
rejected; all 453 semantic and 37 supporting entries reviewed. Overall,
490 of 1,699 entries reviewed; 1,209 pending. No missing endpoints,
stale decisions or orphan reviews. All four publication database
hashes are unchanged.

Next, implement explicit validated comparison applicability/coverage
before catalog and expansion review. Scoped comparisons remain bound
to their source missions; the versioned scenario layer is still pending.

### Systematic checkpoint 54 — Explicit catalog comparison applicability

The audit ledger now supports an optional `applicabilityReviews` object
in the existing formatVersion 1 policy. It is keyed by catalog inventory
ID, then by the existing sorted canonical comparison ID. Each decision
contains a status (`applicable`, `not-applicable` or `blocked`), the
generated applicability fingerprint, and a reason explaining the exact
catalog identity/variant and source-backed scope.

Discovery uses a catalog row's explicit semantic IDs and the canonical
pair endpoints, not names, transitive relationships or family membership.
Already rejected canonical pairs do not generate new applicability
candidates. Scoped scenario pairs do not propagate through this mechanism.
Unmapped catalog and expansion rows do not acquire coverage implicitly.

The fingerprint binds the catalog evidence (including exact projected
detail), matched endpoint IDs, pair fingerprint, current pair status and
review content. Changes to variant evidence, mapping, either definition,
or comparison prose/evidence reopen affected applicability. Missing or
unavailable comparisons and mismatched mappings fail closed; retained
decisions for removed catalog rows are reported as orphans. Retire
obsolete decisions explicitly and regenerate rather than retaining
unavailable comparisons as accepted.

The report distinguishes `applicabilityComparisonIds` (candidates) from
`applicableComparisonIds` (fresh accepted references). Its top-level
`applicability` entries carry fingerprints, matched endpoints and statuses;
`applicabilityCounts` and `orphanApplicabilityReviews` expose coverage
independently of item and pair counts. A catalog item still requires its
own current item review, all direct and applicable canonical candidates
dispositioned, and at least one accepted direct or applicable comparison
for reviewed-with-comparisons. Existing unaffected item fingerprints
are preserved. Do not copy canonical prose into catalog pairs.

Pilot: reviewed the exact `catalog:equipment:360o-visor` mapping to
`equipment:360o-visor` and accepted its existing Sixth Sense comparison
(N5.3 English file pages 111 and 119). The initial applicability decision
left the item pending until its separate item review was recorded.

Report: `local/research/catalog-comparisons/systematic-54-final.json`
(applicability summary lines 57766–57780): 327 applicability candidates,
one applicable and 326 pending. 491 of 1,699 items reviewed, including
all 453 semantic, all 37 supporting and one catalog item. Canonical and
scoped candidate counts remain 283 accepted and twelve rejected; no
stale, missing or orphan reviews. All publication hashes are unchanged.

Continue with coherent catalog groups, explicitly verifying variant
applicability and adding genuinely new comparisons only where useful.
This is audit infrastructure, not a runtime publication contract.

### Systematic checkpoint 55 — Visibility and targeting Equipment

Reviewed the four exact catalog Equipment mappings for Albedo, Biometric
Visor, Multispectral Visor and X Visor against their previously reviewed
canonical comparisons, curated Army links and variant definitions.
Accepted seven applicability decisions covering six distinct canonical
pairs. No new pair or duplicated comparison prose was needed.

Albedo's reviewed -3 and -6 occurrence parameters share the same attacker
eligibility; the comparison with Mimetism does not fix a MOD value.
Biometric Visor retains its qualifying state and LoF/CC conditions.
The MSV family comparisons retain the distinct three levels, including
the Level 3-only automatic Discover and Active-Turn Marker attack
permission and existing FAQ/cancellation qualifications. X Visor
retains its Range-band effects on both attacks and applicable Common
Skills. The previously rejected MSV/Mimetism comparison is unchanged.

Report: `local/research/catalog-comparisons/systematic-55-final.json`
(summary lines 57812–57826): eight applicable and 319 pending applicability
decisions; five of 316 catalog entries reviewed. Overall, 495 of 1,699
items reviewed. The 283 accepted and twelve rejected canonical/scoped
pairs, all completed semantic/supporting reviews and all four publication
hashes remain unchanged. No stale, missing or orphan decisions.

Next, continue with the Hacking Devices and Repeater Equipment groups,
preserving occurrence-specific program and delivery distinctions.

### Systematic checkpoint 56 — Hacking Devices and Repeater Equipment

Reviewed seven exact catalog identities: the four Hacking Device
families, Deployable Repeater, FastPanda and Repeater. Accepted fourteen
applicability decisions covering eight distinct canonical pairs without
adding duplicate comparisons.

The Hacking Device comparisons concern default program sets, not all
possible upgraded profiles. Reviewed occurrence-specific program grants
and modifiers remain separate, including the EVO Trinity upgrade.
The unresolved Charontid SR-1 qualifier (SRC-001) remains unexpanded.
Repeater Equipment comparisons distinguish carried Equipment, independent
Tokens, ordinary contact placement, Perimeter placement and Pitcher
delivery; shared Hacking Area and enemy-use restrictions remain intact.

Report: `local/research/catalog-comparisons/systematic-56-final.json`
(summary lines 57903–57917): 22 applicable and 305 pending applicability
decisions; twelve of 316 catalog entries reviewed. Overall, 502 of
1,699 items reviewed. All 283 accepted and twelve rejected pairs,
completed semantic/supporting reviews and four publication hashes remain
unchanged. No stale, missing or orphan decisions.

Next, continue with the remaining Equipment groups, including recovery
and protection Equipment, and verify any occurrence-specific effects.

### Systematic checkpoint 57 — Recovery and damage protection Equipment

Reviewed seven exact catalog identities: Baggage, Cube, Cube 2.0,
Escape System, GizmoKit, MediKit and SymbioMate. Accepted eleven
applicability decisions covering nine distinct canonical pairs without
adding duplicate comparisons.

Baggage retains the distinction between declared Reload and automatic
States Phase recovery. Cube 2.0 extends conditional recovery rerolls
with Sepsitor-specific protection. Reviewed GizmoKit and MediKit
ranged Burst and target-PH parameters do not change Roll ownership or
normal target eligibility; preserve Remote Presence, Technorganic,
Tech-Recovery and scenario qualifications and unresolved recovery
source questions. Escape System retains its profile-specific threshold
and alternate-profile outcome, distinct from Wound recovery or Explode.
SymbioMate retains obligatory single-Order protection, including the
different applicability of ARM/BTS replacement and Immunity (Enhanced)
against Comms Attacks.

Report: `local/research/catalog-comparisons/systematic-57-final.json`
(summary lines 57976–57990): 33 applicable and 294 pending applicability
decisions; nineteen of 316 catalog entries reviewed. Overall, 509 of
1,699 items reviewed. All 283 accepted and twelve rejected pairs,
completed semantic/supporting reviews and four publication hashes remain
unchanged. No stale, missing or orphan decisions.

Next, review the remaining Equipment groups, including terrain and cover,
deception, mobility and electronic protection. Check unmapped or
family-only variant coverage explicitly before completing those items.

### Systematic checkpoint 58 — Terrain, cover and deception Equipment

Reviewed six exact catalog identities: Dazer, Deactivator, Deployable
Cover, HoloMask, Holoprojector and Nanoscreen. Accepted sixteen
applicability decisions covering thirteen distinct canonical pairs.

Retain the distinction between contact placement, Perimeter placement,
generated terrain and actual Partial Cover. Both Cutting Foam and
Vitroferro are covered, including their different benefits, the defense
cap and non-stacking restrictions. Nanoscreen remains personal protection
rather than actual Cover. The Dazer Silhouette discrepancy
(RR-AW-OBJECT-002) remains unresolved. Deactivator's enemy removal is
distinct from allied Disco Ball reactivation. HoloMask and Holoecho
retain their distinct representation, activation and cancellation rules.

Report: `local/research/catalog-comparisons/systematic-58-final.json`
(summary lines 58078–58092): 49 applicable and 278 pending applicability
decisions; 25 of 316 catalog entries reviewed. Overall, 515 of 1,699
items reviewed. All 283 accepted and twelve rejected pairs, completed
semantic/supporting reviews and four publication hashes remain unchanged.
No stale, missing or orphan decisions.

Next, review the six remaining Equipment entries: AI Motorcycle,
Motorcycle, Bangbomb, Firewall, ECM and TinBot. Check the family-to-variant
mapping for ECM and TinBot before closing their reviews.

### Systematic checkpoint 59 — Complete Equipment catalog review

Reviewed the six remaining Equipment entries: AI Motorcycle, Motorcycle,
Bangbomb, Firewall, ECM and TinBot. Accepted nine applicability decisions
covering seven distinct canonical pairs.

The glossary-only mapping omitted source-specific Equipment records.
Reuse the existing CatalogRules enrichment with the resolved public slug
to discover exact source variants and explicit reference-only variants.
Retain these categories separately in the report and include their
curated records and source pins in the catalog fingerprint. This changes
only the ECM and TinBot catalog evidence in the current publication,
without reopening any previously completed item or canonical pair.
Two additional applicability candidates become visible.

ECM: Guided and ECM: Hacker are present source variants; only Hacker
is compared with Firewall. TinBot: Discover, ECM Guided, Firewall and
Repeater are present source variants, while Albedo and Neurocinetics
are reference-only. The defensive TinBot comparison applies specifically
to ECM Guided and Firewall. Preserve the existing variant-specific
effects, Fireteam sharing and non-stacking restrictions.

Motorcycle comparisons retain the distinct AI Peripheral and remount
conditions. Bangbomb applies its listed PH MOD only against qualifying
non-Template Attacks, distinct from Dodge (ARM+3); the existing
PDF/Wiki timing discrepancy remains unresolved.

Report: `local/research/catalog-comparisons/systematic-59-final.json`
(summary lines 58188–58202): 58 applicable and 271 pending applicability
decisions; all 31 Equipment catalog entries reviewed. Overall, 521 of
1,699 items reviewed, including 31 of 316 catalog entries. All 283 accepted
and twelve rejected pairs, completed semantic/supporting reviews and four
publication hashes remain unchanged. No stale, missing or orphan decisions.

Next, review Skills catalog groups, including exact occurrence-specific
and source-variant mappings where relevant. Keep catalog completion
separate from expansion and scenario review.

### Systematic checkpoint 60 — Movement Skills

Reviewed nine catalog identities: Aerial, Cautious Movement, Climb,
Climbing Plus, Jump, Move, Stealth, Super-Jump and Terrain. Accepted
twenty applicability decisions covering ten existing canonical pairs.

Preserve the distinction between ordinary supported movement, vertical
surface movement and airborne trajectories. Climb and Jump profile
distances replace their usual 2-inch bonus; Super-Jump retains its
standard Long Skill allowance, Short Skill profile-distance parameter
and Jet Propulsion trajectory-only variant. Terrain retains five fixed
types, Total and the Aquatic/Jungle choose-one parameter. Aerial
provides interaction restrictions rather than additional movement.
Cautious Movement and Stealth retain endpoint, LoF, Hackable Model,
counter-skill and Deployable qualifications, including the existing
mixed-activation FAQ question-scope note (SRC-025).

Report: `local/research/catalog-comparisons/systematic-60-final.json`
(summary lines 58317–58331): 78 applicable and 251 pending applicability
decisions; nine Skills and all 31 Equipment catalog entries reviewed.
Overall, 530 of 1,699 items reviewed, including 40 of 316 catalog
entries. All 283 accepted and twelve rejected pairs, completed
semantic/supporting reviews and four publication hashes remain unchanged.
No stale, missing or orphan decisions.

Next, review deployment and concealment Skills, retaining their
distinct deployment methods and Marker/Model restrictions.

### Systematic checkpoint 61 — Deployment and concealment Skills

Reviewed nine catalog identities: Camouflage, Combat Jump, Decoy,
Forward Deployment, Hidden Deployment, Impersonation, Infiltration,
Parachutist and Strategic Deployment. Accepted 26 applicability
decisions covering 16 existing canonical pairs.

Preserve Camouflage's one-use parameter and linked Marker State,
Decoy's replica counts, and the distinct IMP-1 and IMP-2 revelation
conditions. Hidden Deployment records a private position rather than
selecting a landing or entry point during play. Combat Jump retains
its PH modifier and replacement parameters and the separate Explosion
effect after final landing. Parachutist's Deployment Zone parameter
changes eligible entry positions, not the entry method.

Forward Deployment retains its profile-specific distance, Infiltration
its half-table geometry and PH replacements, and Impersonation its
distinct WIP attempt into the enemy Deployment Zone. Strategic
Deployment retains its first-Team-Leader condition and Fireteam-wide
extension. The unresolved bare Infiltration ReRoll parameter (SRC-033)
remains unresolved.

Report: `local/research/catalog-comparisons/systematic-61-final.json`
(summary lines 58482–58496): 104 applicable and 225 pending applicability
decisions; 18 Skills and all 31 Equipment catalog entries reviewed.
Overall, 539 of 1,699 items reviewed, including 49 of 316 catalog
entries. All 283 accepted and twelve rejected pairs, completed
semantic/supporting reviews and four publication hashes remain unchanged.
No stale, missing or orphan decisions.

Next, review detection, reaction and visibility-related Skills,
retaining their eligible targets, Roll modifiers and cancellation rules.

### Systematic checkpoint 62 — Reaction Skills

Reviewed Alert, Dodge, Look Out and Reset. Accepted eight applicability
decisions covering five existing canonical pairs.

Alert retains its automatic Conclusion timing and lack of prior activation
or ARO; Look Out instead grants designated allies facing-only Dodge
(PH-3) AROs, including outside ordinary LoF and ZoC. Dodge retains its
PH and movement parameters, opposing Roll MODs, special die and ARM+3
occurrence, including the unresolved PDF/Wiki timing discrepancy.
Reset retains its WIP-based Comms and Guided defense, state cancellation,
cumulative state MODs and Sixth Sense exceptions. Zero Pain does not
grant Reset's additional effects.

Report: `local/research/catalog-comparisons/systematic-62-final.json`
(summary lines 58534–58548): 112 applicable and 217 pending applicability
decisions; 22 Skills and all 31 Equipment catalog entries reviewed.
Overall, 543 of 1,699 items reviewed, including 53 of 316 catalog
entries. All 283 accepted and twelve rejected pairs, completed
semantic/supporting reviews and four publication hashes remain unchanged.
No stale, missing or orphan decisions.

Next, review the remaining detection and visibility Skills: Discover,
Sensor, Combat Instinct, Sixth Sense, Surprise Attack, Mimetism and
Marksmanship. Preserve their target, timing and variant qualifications.

### Systematic checkpoint 63 — Detection and visibility Skills

Reviewed Discover, Sensor, Combat Instinct, Sixth Sense, Surprise Attack,
Mimetism and Marksmanship. Accepted sixteen applicability decisions covering
twelve existing canonical pairs using the pinned, previously reconciled
canonical evidence and current curated definitions.

Discover retains eligible Marker, LoF, WIP and failed-attempt restrictions.
Sensor separately provides ZoC area detection and a Camouflage-specific
Discover bonus, including Hidden Deployment scope and Camouflage re-entry
restrictions. Combat Instinct counters Surprise Attack and Stealth without
granting unrestricted reaction eligibility. Sixth Sense's attack-specific
outside-LoF response and specified MOD exceptions differ from continuous
360-degree LoF. Surprise Attack retains its Active Turn, initial Marker or
Hidden Deployment, target Face to Face ARO and profile-specific MOD scope.
Mimetism retains its profile MOD and LoF/Discover scope; Marksmanship
removes the specified negative BS MODs, not Saving Roll protection.
The rejected Multispectral Visor/Mimetism comparison remains rejected.

Report: `local/research/catalog-comparisons/systematic-63-final.json`
(summary lines 58637–58651): 128 applicable and 201 pending applicability
decisions; 29 Skills and all 31 Equipment catalog entries reviewed.
Overall, 550 of 1,699 items reviewed, including 60 of 316 catalog
entries. All 283 accepted and twelve rejected pairs, completed
semantic/supporting reviews and four publication hashes remain unchanged.
No stale, missing or orphan decisions.

Next, continue with coherent attack and attack-modifier Skills groups.

### Systematic checkpoint 64 — Attack and attack-modifier Skills

Reviewed BS Attack, CC Attack, Intuitive Attack, Speculative Attack,
Triangulated Fire, Berserk, Guard, Martial Arts and Natural Born Warrior.
Accepted fourteen applicability decisions covering seven existing canonical
pairs using the pinned, previously reconciled evidence and current definitions.

Ordinary BS/CC Attack retain exact Attribute replacement variants, targeting,
Burst allocation and the distinct close-combat conditions. Intuitive Attack
retains protected-target eligibility, its single unmodified WIP Attack Roll,
retry restrictions and conditional Deployable placement. Speculative Attack
retains trajectory, Range and -6 MODs and legal Circular Template placement;
Triangulated Fire retains LoF, maximum range and Burst MODs. Berserk retains
required contact, combined MOV, profile MODs and the Special Dice exception;
Guard waives contact within LoF and ZoC but preserves Aerial restrictions.
Martial Arts retains non-cumulative Levels and the distinction between Burst
and Special Dice; Natural Born Warrior negates opponent-imposed negative MODs
only in the qualifying opposed CC Attack. SRC-032 remains unresolved.

Report: `local/research/catalog-comparisons/systematic-64-final.json`
(summary lines 58730–58744): 142 applicable and 187 pending applicability
decisions; 38 Skills and all 31 Equipment catalog entries reviewed.
Overall, 559 of 1,699 items reviewed, including 69 of 316 catalog
entries. All 283 accepted and twelve rejected pairs, completed
semantic/supporting reviews and four publication hashes remain unchanged.
No stale, missing or orphan decisions.

Next, review reactive-fire and other combat-support Skills as coherent groups.

### Systematic checkpoint 65 — Reactive fire, targeting and cover Skills

Reviewed Neurocinetics, Total Reaction, Suppressive Fire, Forward Observer,
Limited Cover, No Cover and Sapper. Accepted eleven applicability decisions
covering eight existing canonical pairs using the previously reconciled
source evidence and current curated definitions.

Neurocinetics retains its obligatory Active-Turn Burst reduction and
Reactive-Turn Burst MODs, including its +1B occurrence. Total Reaction
uses full weapon Burst against one activated target, distinct from
Enhanced Reaction Supportware and Suppressive Fire's cancellable State.
Suppressive Fire retains SF Mode, range, opposing Roll MOD and the
G: Jumper cancellation exception. Forward Observer retains WIP, LoF,
its own range bands, Targeted without a Saving Roll and its +1SD
occurrence, distinguishing Spotlight and Flash Pulse.
Limited Cover removes only the attacker-facing BS MOD; No Cover removes
all Partial Cover MODs and takes precedence. Sapper retains the Foxhole
entry, Silhouette space, stationary protection and cancellation rules,
distinct from shared Deployable Cover and automatic Nanoscreen effects.

Report: `local/research/catalog-comparisons/systematic-65-final.json`
(summary lines 58803–58817): 153 applicable and 176 pending applicability
decisions; 45 Skills and all 31 Equipment catalog entries reviewed.
Overall, 566 of 1,699 items reviewed, including 76 of 316 catalog
entries. All 283 accepted and twelve rejected pairs, completed
semantic/supporting reviews and four publication hashes remain unchanged.
No stale, missing or orphan decisions.

Next, review recovery and incapacitation-related Skills as coherent groups.

### Systematic checkpoint 66 — Recovery Skills

Reviewed Doctor, Engineer, Paramedic, Protheion, Regeneration,
Tech-Recovery and Technorganic. Accepted sixteen applicability decisions
covering nine existing canonical pairs against the previously reconciled
source evidence and current curated definitions.

Doctor and Engineer retain distinct ordinary VITA healing and STR repair,
eligible condition cancellation, failure consequences, contact and reroll
rules, with explicit recovery exceptions. Paramedic grants MediKit rather
than a separate recovery declaration. Regeneration retains optional States
Phase PH self-recovery, Null State activity and profile PH replacements.
Protheion retains CC-based recovery, healing before capped VITA increase,
and the FAQ restriction on excess failed Saving Rolls after Dead State.
Tech-Recovery cancels eligible conditions other than Unconscious through
allied GizmoKit; Technorganic broadens only Unconscious recovery eligibility.
Direct target allegiance (REA-038), legacy ReRoll -3 (SRC-029) and the
bilingual Engineer contact discrepancy (SRC-034) remain unresolved.

Report: `local/research/catalog-comparisons/systematic-66-final.json`
(summary lines 58906–58920): 169 applicable and 160 pending applicability
decisions; 52 Skills and all 31 Equipment catalog entries reviewed.
Overall, 573 of 1,699 items reviewed, including 83 of 316 catalog
entries. All 283 accepted and twelve rejected pairs, completed
semantic/supporting reviews and four publication hashes remain unchanged.
No stale, missing or orphan decisions.

Next, review incapacitation and death-related Skills as a coherent group.

### Systematic checkpoint 67 — Incapacitation and death-related Skills

Reviewed Dogged, No Wound Incapacitation, Remote Presence, Shasvastii,
Explode and Exrah. Accepted twelve applicability decisions covering seven
existing canonical pairs against previously reconciled source evidence
and current curated definitions.

Dogged and No Wound Incapacitation retain their immediate activation
requirements and distinct duration, healing and death consequences.
Remote Presence retains its STR-only second Unconscious level and repair
behavior; combined Dogged/NWI use requires entry into either level.
Shasvastii retains in-game scenario and Retreat Victory Point counting,
not continued activity or end-of-game scoring. Qualifying Shock bypass
and cancellation rules remain distinct from ordinary Wounds.
Explode retains its end-of-Order Attack timing, direct-death and
Dogged/NWI exceptions, and allied-safety cancellation of the Attack only.
Exrah retains its direct transition to Dead without another Wound.
Escape System remains a threshold-based profile transition, not healing.

Report: `local/research/catalog-comparisons/systematic-67-final.json`
(summary lines 58984–58998): 181 applicable and 148 pending applicability
decisions; 58 Skills and all 31 Equipment catalog entries reviewed.
Overall, 579 of 1,699 items reviewed, including 89 of 316 catalog
entries. All 283 accepted and twelve rejected pairs, completed
semantic/supporting reviews and four publication hashes remain unchanged.
No stale, missing or orphan decisions.

Next, review command, Order economy and leadership-related Skills.

### Systematic checkpoint 68 — Command and Order economy Skills

Reviewed Chain of Command, Mnemonica, Number 2, Lieutenant, NCO,
Strategos, Tactical Awareness, Impetuous, FT Master and Inspiring
Leadership. Accepted sixteen applicability decisions covering eight
existing canonical pairs against previously reconciled evidence.

Chain of Command, Mnemonica and Number 2 retain distinct succession
triggers, timing, eligibility and transferred roles or abilities.
Lieutenant retains its private role, open Initiative WIP and exact
additional Order and Command Token occurrences. NCO and Strategos
reallocate existing Special Lieutenant Orders, whereas Tactical Awareness
generates its own Tactical Order and Impetuous grants a restricted
optional activation. Strategos retains exact Levels, deployment reserve
and Level 2 transfer. FT Master and Inspiring Leadership retain distinct
Fireteam and army scope, Regular Training and non-cumulative Coherency
effects, named-Unit dependency and applicable Lieutenant conditions.

Report: `local/research/catalog-comparisons/systematic-68-final.json`
(summary lines 59090–59104): 197 applicable and 132 pending applicability
decisions; 68 Skills and all 31 Equipment catalog entries reviewed.
Overall, 589 of 1,699 items reviewed, including 99 of 316 catalog
entries. All 283 accepted and twelve rejected pairs, completed
semantic/supporting reviews and four publication hashes remain unchanged.
No stale, missing or orphan decisions.

Next, review morale and resistance-related Skills.

### Systematic checkpoint 69 — Morale and resistance Skills

Reviewed Courage, Journalist, Religious Troop, Warhorse, Immunity,
Vulnerability and Non-Hackable. Accepted twelve applicability decisions
covering seven existing canonical pairs against previously reconciled
source evidence and current curated definitions.

Courage, Religious Troop and Journalist retain distinct optional or
obligatory Guts procedures and nearby Roll modifiers. Warhorse retains
Regular status, Isolation protection and specific BS Attack (-X) protection
without a Guts modifier. Immunity retains its profile-specific categories,
Saving Roll and State triggers and exceptions; SymbioMate grants Enhanced
specifically and Vulnerability restricts the listed protection.
Non-Hackable restricts eligible Hacking Attack targets rather than
granting Firewall-style Roll protection. Journalist (+3) (SRC-027),
Religious Troop (Total) (SRC-028) and Silent/Immunity timing remain unresolved.

Report: `local/research/catalog-comparisons/systematic-69-final.json`
(summary lines 59169–59183): 209 applicable and 120 pending applicability
decisions; 75 Skills and all 31 Equipment catalog entries reviewed.
Overall, 596 of 1,699 items reviewed, including 106 of 316 catalog
entries. All 283 accepted and twelve rejected pairs, completed
semantic/supporting reviews and four publication hashes remain unchanged.
No stale, missing or orphan decisions.

Next, review remaining support, profile-changing and deployment-related Skills.

### Systematic checkpoint 70 — Remaining comparison-bearing Skills

Reviewed Activate Disco Ball, Booty, MetaChemistry, G: Jumper, Peripheral,
Infinity Spec-Ops, Transmutation, Morpho-Scan, Minelayer, Place Deployable,
Reload, REMDriver, TAGCom, Request SpecBall and Request Speedball.
Accepted eighteen applicability decisions covering eleven existing
canonical pairs against the reconciled evidence and curated definitions.

Preserved deployment and in-play placement restrictions, optional
chart benefits, distinct linked activation and Combat Group accounting,
exact profile transition and copied Attribute effects, Baggage recovery
timing, REMDriver/TAGCom scope and supply Token procedures. The English
SpecBall printing discrepancy and Controlled Jump Speedball FAQ exception
remain explicit. Corrected one stale Infinity Spec-Ops completion
fingerprint after the initial audit; retained that report separately.

Report: `local/research/catalog-comparisons/systematic-70-validated.json`
(summary lines 59292–59306): 227 applicable and 102 pending applicability
decisions; 90 Skills and all 31 Equipment catalog entries reviewed.
Overall, 611 of 1,699 items reviewed, including 121 of 316 catalog
entries. All 283 accepted and twelve rejected pairs, completed
semantic/supporting reviews and four publication hashes remain unchanged.
No stale, missing or orphan decisions.

Next, review remaining Skills without accepted comparisons, distinguishing
mapped semantic records from scenario-specific and unmapped catalog entries.

### Systematic checkpoint 71 — Mapped Skills without accepted comparisons

Completed catalog reviews for Commlink, Counterintelligence, Cyberplug,
Frenzy, Hacker, Idle, Request Reinforcements and Specialist Operative.
Each matches an already completed semantic no-comparison review.

Preserved enabling versus independent mechanisms, profile-specific access,
delayed grants, invalid declaration handling and Specialist eligibility.
Commlink and Request Reinforcements remain complementary procedures within
the optional N4-origin annex; no N5-specific annex revision is established.

Report: `local/research/catalog-comparisons/systematic-71-final.json`
(summary lines 59293–59307): 227 applicable and 102 pending applicability
decisions; 98 Skills and all 31 Equipment catalog entries reviewed.
Overall, 619 of 1,699 items reviewed, including 129 of 316 catalog
entries. All 283 accepted and twelve rejected pairs, completed
semantic/supporting reviews and four publication hashes remain unchanged.
No stale, missing or orphan decisions.

Next, reconcile the remaining 30 unmapped Skills with their published
catalog and scenario sources before assigning completion dispositions.

### Systematic checkpoint 72 — ITS18 scoped objective comparisons

Reconciled the seven distinct ITS18 Data-Harvest, Neutralization and
The Dig action definitions against the September hotfix English and Spanish
PDFs, both independently verified against their recorded SHA-256 pins.
Added three accepted direct catalog pairs: extraction, pickup and
neutralization. The existing ledger supports direct catalog endpoints;
no artificial unscoped semantic identities or applicability decisions
were introduced.

Data-Harvest extraction removes the depleted two-item Tech-Coffin;
Neutralization has no established per-Box depletion rule. Both retain
the bilingual base/Silhouette contact discrepancy. Pickup retains the
Hyperthermal Tech-specific Stun hit, PS 9 BTS Saving Roll and Immunity
exceptions. Data-Harvest neutralization requires a qualifying Trooper
and WIP Roll against an Active Harvester; The Dig requires an Analyzed
Tech bearing the player's Token and no Roll. Distinguish Neutralization's
separate area-based removal procedure. Analyze Hyperthermal Tech remains
for the console-action group.

Report: `local/research/catalog-comparisons/systematic-72-final.json`
(summary lines 59414–59428): 286 accepted and twelve rejected pairs;
227 applicable and 102 pending applicability decisions. Item completion
counts remain 619/1,699 overall and 129/316 catalog (98/128 Skills).
Keep the scoped item reviews pending until adjacent objective-action
families have been checked. No stale, missing or orphan decisions;
all four publication hashes unchanged.

Next, compare the remaining extraction and pickup families, including
Supply Boxes, then the console/antenna and other scoped actions.

### Systematic checkpoint 73 — Scoped extraction and pickup families

Reviewed Provisioning's Extract Supply Boxes and Pick Up Supply Boxes,
Hardlock's Pick Up Beacon, Corporate Appropriation's Pick Up Prototype
and Critical Intervention's Extract Data Pack against the current ITS18
and archived ITS17 V0.2 English and Spanish source definitions. Verified
both ITS17 PDF hashes and consulted the pinned ITS18 PDFs.

Accepted five direct catalog pairs: Supply Box/Data-Harvester extraction,
Supply Box/Data-Harvester pickup, Data Pack/Supply Box extraction,
Beacon/Prototype pickup and Beacon/Supply Box pickup. Retained the
bilingual contact and emptied Tech-Coffin differences, the Safe Area
Specialist WIP-3 exception and its broader ITS18 English wording,
Activated/Connected Console discrepancy, Prototype second-Move
restriction with Baggage exception, and Attacker-only Data Pack
WIP-6/unlocked procedure. No transitive equivalence was inferred.

Completed eleven scoped catalog item reviews across the extraction,
pickup and neutralization families, including six checkpoint 72
endpoints. The remaining console/antenna and other mission actions
retain their own scope; Analyze Hyperthermal Tech remains pending.

Report: `local/research/catalog-comparisons/systematic-73-final.json`
(summary lines 59690–59704): 291 accepted and twelve rejected pairs;
227 applicable and 102 pending applicability decisions. Overall
630/1,699 items reviewed, including 140/316 catalog entries
(109/128 Skills). No stale, missing or orphan decisions;
all four publication hashes unchanged.

Next, review console, antenna and related activation actions, including
The Dig's Analyze Hyperthermal Tech.

### Systematic checkpoint 74 — Scoped Console and Antenna actions

Reconciled Activate Antenna, Activate Console, Hack Consoles, Analyze
Hyperthermal Tech and Use Inhibitor Antenna against the pinned ITS18
September hotfix and archived ITS17 V0.2 English and Spanish PDFs.
Verified all four source hashes. Accepted four direct catalog comparisons
and completed five catalog item reviews without new semantic identities
or applicability decisions.

Ordinary Antenna and Hardlock Console activation replace opposing
activation. Area of Interest instead normally requires no Roll, with an
opposing Hacker ARO producing a Face to Face WIP Roll; preserve the
optional EN versus mandatory ES selection wording and Connected/Activated
terminology. Double Bind's destroyed Antenna requires a Hacker wholly
within the Zone of Influence and a Normal WIP-3 Roll.

Superiority retains independent hacking credit for both players, unlike
Hardlock. B-Pong uses Console activation for Beacon movement rather than
Control; retain the ITS18 Spanish omission of the Beacon-contact and
once-per-round restrictions and the differing Magnetize distance wording.
The Dig excludes Consoles already bearing the player's Token and gives
the opponent Tech selection below the three Analyzed or Neutralized Tech
threshold. Critical Intervention's Inhibitor Antenna unlocks the Data
Console only for the Attacker or operates the Defense System for either
side. These effects remain mission-specific.

Report: `local/research/catalog-comparisons/systematic-74-final.json`
(summary lines 59963–59977): 295 accepted and twelve rejected pairs;
227 applicable and 102 pending applicability decisions. Overall
635/1,699 items reviewed, including 145/316 catalog entries
(114/128 Skills). No stale, missing or orphan decisions;
all four publication hashes unchanged.

Next, review the scoped evacuation and transport actions, including
CasEvac, CivEvac and Activate Extraction Console, then the remaining
ID, Beacon relocation, medical and season-specific Skills.

### Systematic checkpoint 75 — Evacuation and transport actions

Reconciled the season-scoped Casevac and CivEvac Common Skills and
the Evacuation and Last Launch extraction actions using the pinned
ITS18 September hotfix and ITS17 V0.2 English and Spanish PDFs.
Accepted two direct catalog comparisons and completed four item reviews.

Casevac transports an eligible allied casualty without a Roll, subject
to the PH requirement and Baggage exception. Normally one casualty is
carried; State effects govern movement, AROs and cancellation. CivEvac
controls up to two eligible Civilians with WIP+3 (without the +3 MOD
for Hostile Civilians); cancellation leaves the Civilian on the table.
Retain the bilingual target-contact/Token wording and Skill type
differences, the ITS18 English Casevac cancellation terminology and
the State activation text's omission of the Skill's Baggage exception.

Activate Extraction Console removes one CivEvaced Civilian or enemy
HVT on successful Specialist Normal WIP. CivEvac is a prerequisite,
not an alternative extraction action. Retain the first Game Round
versus first Game Turn wording and the explicit Spanish opposing
Console reactivation clause. Extract Identified Trooper removes an
ID-bearing Trooper without a Roll, including its Peripherals inside
the Tower, with separate points and Loss of Lieutenant effects.
The EN plural versus ES singular removed Trooper cost discrepancy
persists in both seasons; Peripheral scoring remains unresolved.

Report: `local/research/catalog-comparisons/systematic-75-validated.json`
(summary lines 60086–60100): 297 accepted and twelve rejected pairs;
227 applicable and 102 pending applicability decisions. Overall
639/1,699 items reviewed, including 149/316 catalog entries
(118/128 Skills). No stale, missing or orphan decisions;
all four publication hashes unchanged.

Next, review the remaining Last Launch ID acquisition/transfer actions
and related objective relocation, then medical and season-specific Skills.

### Systematic checkpoint 76 — ID acquisition and Beacon relocation

Reviewed Download ID, Swap ID and Relocate the Tracking Beacon
against ITS17 V0.2 and ITS18 September hotfix English and Spanish
originals. Accepted two direct catalog comparisons, completed three
item reviews and refreshed the existing Activate Console item review.

Last Launch Download ID requires a Specialist at an ID Scanner and
a Normal WIP Roll; Swap ID takes an existing allied Token without a
Roll, with the declaring Trooper as recipient and no stated Specialist
requirement. Both share the one-Token limit, Marker State prohibition
and removal on Dead State. Extraction remains a separate action.

B-Pong direct relocation requires Specialist contact with the Beacon
and no Roll, once per Game Round. Console-mediated movement instead
requires contact with a Console and a Normal WIP Roll, choosing Nudge
or centerward Magnetize. Preserve the ITS18 ES omissions of the
Beacon-contact and successful-activation limits, and the ES distance
wording for Magnetize. Direct relocation measures from the old Beacon
position except ITS18 ES, which measures from the declaring Trooper.
Both ES editions also phrase the traversable path from the Trooper
rather than the old Beacon position as in EN. Retain the ITS18
diameter and Beacon control timing differences; relocation is not
control. These source differences remain unresolved.

Report: `local/research/catalog-comparisons/systematic-76-final.json`
(summary lines 60204–60218): 299 accepted and twelve rejected pairs;
227 applicable and 102 pending applicability decisions. Overall
642/1,699 items reviewed, including 152/316 catalog entries
(121/128 Skills). No stale, missing or orphan decisions;
all four publication hashes unchanged.

Next, review the medical and remaining season-specific Skills,
including Scan Infected, Stabilize Infected, Emit Akial Interference,
Filter Signal, Use Panoply, Request TACBall and Team-Ops.

### Systematic checkpoint 77 — Medical and signal actions

Reviewed Scan Infected, Stabilize Infected, Emit Akial Interference
and Filter the Signal against the pinned ITS17 V0.2 and ITS18
September hotfix English and Spanish originals. Accepted two direct
catalog comparisons and completed four item reviews.

Outbreak's medical actions share Doctor, Paramedic or Specialist
Operative eligibility and repeatable Normal WIP Rolls. Scan requires
both LoF and ZoC and permits one successful scan per player per
Infected; Stabilize requires contact with the Infected or an allied
CivEvacing Trooper and is exclusive to one player. The alternative
Stabilization Zone method requires both models fully inside at the
end of the Player Turn. Doctor and Paramedic grant +1SD to both
actions and CivEvac on Infected. EN permits stabilization Tokens;
ES requires them.

Akial Interference's Antenna actions share Specialist contact.
Emission requires a qualifying accomplished Common card and Normal
WIP to cancel an opponent's symbol-matching completion. Retain the
one-use-per-card limit and the unresolved once-per-round versus
repeatable-failure wording, including explicit ES declaration wording.
Filtering needs no Roll, preserves any accomplishments on the chosen
current Common card, discards it if neither player accomplished it,
and draws a replacement from the acting player's deck.

Report: `local/research/catalog-comparisons/systematic-77-final.json`
(summary lines 60316–60330): 301 accepted and twelve rejected pairs;
227 applicable and 102 pending applicability decisions. Overall
646/1,699 items reviewed, including 156/316 catalog entries
(125/128 Skills). No stale, missing or orphan decisions;
all four publication hashes unchanged.

Next, complete the remaining three Skill entries: Use Panoply,
Request TACBall and Team-Ops.

### Systematic checkpoint 78 — Complete the Skill catalog

Completed Use Panoply, Request a Tacball and Team-Ops against
the pinned N5.3 English core and relevant ITS17 V0.2 and ITS18
September hotfix English and Spanish originals. Accepted four direct
catalog comparisons and refreshed the existing Booty, Infinity Spec-Ops,
Request SpecBall and Request Speedball item reviews.

Use Panoply and Booty both grant extra equipment, but have different
timing and eligibility. Booty waives the Panoply WIP Roll, not its
contact or Short Skill requirement. Preserve the Panoply acquisition
limit, duplicate-result reroll and distinct Unloaded cancellation.
Both ES editions explicitly specify Normal WIP. The ITS18 Panoply
Chart artwork was not independently reverified in this checkpoint.

Team-Ops and Infinity Spec-Ops both customize profiles at list
creation, but differ in group size, chart selections and applicability.
Team-Ops requires all three distinct Units or equivalents and one
different chart choice per member under its optional Extra, which
excludes Spec-Ops. Request a Tacball differs from both Request
SpecBall and Request Speedball: Round 2, no Roll, one route-contact
Token and one chosen item applied at Order end, leaving a stationary
reactive deployable. Preserve SpecBall's two choices, profile transition
and EN opening-sentence naming discrepancy, and Speedball's two
Tokens, strategic Command Token access and collection mechanics.

Report: `local/research/catalog-comparisons/systematic-78-final.json`
(summary lines 60534–60548): 305 accepted and twelve rejected pairs;
227 applicable and 102 pending applicability decisions. Overall
649/1,699 items reviewed, including 159/316 catalog entries
(128/128 Skills and 31/31 Equipment). No stale, missing or orphan
decisions; all four publication hashes unchanged.

The Skill and Equipment catalog passes are complete. Next, begin the
133-entry Weapon catalog applicability and item review, using the
already-reviewed semantic comparisons and exact catalog identities
rather than repeating the semantic research. The remaining 24 other
catalog entries, expansion and scenario passes remain outstanding.

### Systematic checkpoint 79 — Pistol catalog applicability

Completed all eleven Pistol catalog entries using the Army metadata
in `local/data/raw/army/JSON 20261125-162328.zip` and the pinned
N5.3 English Weapon Chart (file page 182). The ten mapped entries
have eighteen applicable endpoint decisions across nine existing
semantic comparisons. No semantic comparisons were repeated or
changed. Viral Pistol has no mapped semantic weapon identity, so
a direct Breaker Pistol comparison was accepted.

Preserve the AP Heavy, Breaker, Heavy and ordinary Pistol defense,
Ammunition, PS and Burst distinctions; Boarding and MULTI modes
remain independent. The Kobra comparison concerns BS Mode, not
its CC Mode. Army lists two CC Saving Rolls and Anti-materiel while
the PDFs print one roll and omit that Trait; retain the established
DA two-roll rule and unresolved Anti-materiel source conflict.
The separately reviewed Kobra CC semantic comparison is not
automatically inherited by the catalog family. Preserve the existing
Silenced Immunity/Silent and Spanish Wiki Stun discrepancies.

Viral Pistol retains its printed Normal Ammunition, full BTS and
single-roll baseline. BioWeapon applies DA and Shock against VITA
targets only (N5.3 EN file page 174), unlike Breaker Pistol's AP
against halved BTS. Neither source profile requires modification.

Report: `local/research/catalog-comparisons/systematic-79-final.json`
(summary lines 60684–60698): 306 accepted and twelve rejected pairs;
245 applicable and 84 pending applicability decisions. Overall
660/1,699 items reviewed, including 170/316 catalog entries
(11/133 Weapons). No stale, missing or orphan decisions;
all four publication hashes unchanged.

Next, review the mapped CC Weapon families and their source variants,
then continue with coherent ranged and deployable Weapon families.

### Systematic checkpoint 80 — CC Weapon catalog applicability

Completed seventeen CC-related Weapon catalog entries, including
D-Charges and Trench-Hammer. Verified Army metadata in
`local/data/raw/army/JSON 20261125-162328.zip` and N5.3 EN p. 177 /
ES p. 184, with the D-Charges and mixed-weapon rule pages.
Recorded twenty-one applicable endpoint decisions across eleven
existing semantic comparisons and eight new direct comparisons.

AP+DA, AP+Shock and AP+T2 comparisons isolate the combined effects
rather than creating separate attacks. DA and EXP determine the
number of hit Saving Rolls; T2 distinguishes hit damage from the
additional Critical Saving Roll. PARA, E/M and BioWeapon retain
their separate damage, defense and State effects.

Monofilament and Vorpal have equivalent printed CC profiles.
Trench-Hammer and DA CC Weapon differ in PS and the former has
a separate PH-based BS Mode. Both mixed weapons have additional
BS range bands in the PDFs that are absent from Army metadata;
preserve the discrepancies without changing profiles.
D-Charges retain their shared Disposable (3) and CC Improvised
restrictions. The existing DA/Kobra CC semantic comparison
applies to DA CC Weapon, not automatically to the Kobra family
catalog entry; its mode-specific source conflict remains open.

Report: `local/research/catalog-comparisons/systematic-80-final.json`
(summary lines 61139–61153): 314 accepted and twelve rejected pairs;
266 applicable and 63 pending applicability decisions. Overall
677/1,699 items reviewed, including 187/316 catalog entries
(28/133 Weapons). No stale, missing or orphan decisions;
all four publication hashes unchanged.

Next, review the deployable Weapon families, including mines
and related Perimeter devices, then continue with ranged families.

### Systematic checkpoint 81 — Mines and Perimeter Weapons

Completed fourteen Weapon catalog item reviews and nineteen applicable
endpoint decisions across eleven existing semantic comparisons. Verified
the 2026-11-25 Army metadata and N5.3 EN pp. 69–74, 82, 181, 186–187.
No new direct pairs were necessary for this mapped group.

Preserve concealed Mine placement, shared triggering and the distinct
Cybermine Reset requirement and State effects. Chest Mine is a carried
weapon with separate BS and CC modes, not an ordinary Mine.
Drop Bears and Mine Dispenser are delivery mechanisms with different
Attributes, modes and shared-use restrictions; do not confuse delivery
profiles with the deployed Mine attack.

Crazykoala and Madtraps use Boost; WildParrot follows E/M Mine
triggering after visible Perimeter placement. Armed Turret instead
remains stationary and reacts using its own attack profile.
Retain the previously documented WildParrot Non-Lethal Trait omission,
Mine Dispenser savingNum discrepancy, Mine silhouette discrepancy and
Armed Turret profile conflicts without adjudicating them.

Report: `local/research/catalog-comparisons/systematic-81-final.json`
(summary lines 61267–61281): 314 accepted and twelve rejected pairs;
285 applicable and 44 pending applicability decisions. Overall
691/1,699 items reviewed, including 201/316 catalog entries
(42/133 Weapons). No stale, missing or orphan decisions;
all four publication hashes unchanged.

Next, review the mapped ranged delivery and support weapons,
including Pitcher and Disco Baller, and continue by functional family.

### Systematic checkpoint 82 — Ranged delivery and support weapons

Completed eleven Weapon catalog reviews using the 2026-11-25 Army
metadata and the N5.3 English rules and Weapon Chart profiles.
Recorded five applicable endpoint decisions across four existing
semantic comparisons and nine new direct comparisons.

Pitcher delivers a Repeater, unlike contact or Perimeter placement;
Disco Baller delivers a persistent Disco Ball with a temporary
reactivatable Eclipse zone. Flash Pulse uses WIP and a Stun Saving
Roll rather than Forward Observer's direct Targeted effect.

Distinguish thrown PH-based Grenades from BS-based launchers for
Normal, E/M, Smoke and Eclipse ammunition. Normal and E/M share
delivery characteristics but not defense Attributes or effects;
Smoke and Eclipse differ through Reflective. Preserve the Eclipse
Grenade Launcher Army savingNum 1 discrepancy against the printed
no-roll profile. Its comparison with Disco Baller distinguishes
temporary visibility zones from persistent deployed objects.

Report: `local/research/catalog-comparisons/systematic-82-final.json`
(summary lines 61595–61609): 323 accepted and twelve rejected pairs;
290 applicable and 39 pending applicability decisions. Overall
702/1,699 items reviewed, including 212/316 catalog entries
(53/133 Weapons). No stale, missing or orphan decisions;
all four publication hashes unchanged.

Next, review the rifle families and related ranged profiles, including
the mapped K1 and MULTI weapons, in coherent functional groups.

### Systematic checkpoint 83 — Rifle and Combi Rifle families

Completed twelve Weapon catalog reviews, including Adhesive Launcher
Rifle, with Army metadata from the 2026-11-25 archive and N5.3
EN p. 183 / ES p. 186. Recorded four applicable endpoint decisions
across three existing semantic comparisons and twelve direct pairs.

Preserve Rifle versus Combi range profiles independently of Ammunition.
AP and Breaker use the same Ammunition but different Saving Attributes;
K1 sets ARM to zero rather than introducing a separate Ammunition type.
MULTI retains separate AP, Shock and DA modes. T2 distinguishes
hit damage from the additional Critical Saving Roll, while Viral
BioWeapon adds DA and Shock only against VITA targets.
Plasma requires one ARM and one BTS Saving Roll, with an additional
ARM roll on a Critical and separate Hit and Blast modes.
Adhesive Launcher Rifle instead applies non-lethal PARA effects.
No changes to the underlying source profiles were required.

Report: `local/research/catalog-comparisons/systematic-83-final.json`
(summary lines 62088–62102): 335 accepted and twelve rejected pairs;
294 applicable and 35 pending applicability decisions. Overall
714/1,699 items reviewed, including 224/316 catalog entries
(65/133 Weapons). No stale, missing or orphan decisions;
all four publication hashes unchanged.

Next, review Marksman and Sniper Rifle families in coherent groups,
including the remaining mapped K1, MULTI, Plasma and Viral endpoints.

### Systematic checkpoint 84 — Marksman and Sniper Rifle families

Completed fifteen Weapon catalog reviews against the 2026-11-25
Army metadata and N5.3 EN pp. 180, 185 / ES pp. 188, 187.
Recorded twelve applicable endpoint decisions across seven existing
semantic comparisons and eleven direct comparisons.

Marksman Rifle variants retain their common range profile and PS 7;
compare AP, Breaker, K1, Shock, T2 and conditional Viral effects.
Fixed AP profiles match the corresponding MULTI AP modes.
Ordinary Sniper Rifle uses Shock rather than Normal Ammunition;
its profile matches the MULTI Shock Mode. MULTI Sniper retains
Burst 2 in all three modes, unlike MULTI Marksman Rifle's Burst 1
DA mode. K1 Sniper retains PS 7 rather than the usual Sniper PS 5.
Plasma Hit and Blast retain their separate PS values, combined
Saving Attributes and Critical rule; Viral BioWeapon remains
conditional on VITA. No source-profile corrections were necessary.

Report: `local/research/catalog-comparisons/systematic-84-final.json`
(summary lines 62602–62616): 346 accepted and twelve rejected pairs;
306 applicable and 23 pending applicability decisions. Overall
729/1,699 items reviewed, including 239/316 catalog entries
(80/133 Weapons). No stale, missing or orphan decisions;
all four publication hashes unchanged.

Next, review the high-Burst ranged families: HMG, Spitfire,
Red Fury and Submachine Gun, including mapped MULTI and HRMC
comparisons, before continuing with remaining Weapon groups.

### Systematic checkpoint 85 — High-Burst ranged Weapon families

Completed twelve Weapon catalog reviews against the 2026-11-25
Army metadata and N5.3 EN pp. 179, 183, 185, 187 / ES pp. 183, 192, 194.
Recorded twelve direct comparisons and six applicable endpoints across
the three established HRMC, MULTI HMG and MULTI Spitfire comparisons.

Fixed AP profiles match their corresponding MULTI AP modes. Ordinary
HMG, Spitfire and Submachine Gun use Normal Ammunition; ordinary Red
Fury uses Shock and matches MULTI Red Fury's Shock Mode. HMG has PS 5,
Spitfire PS 6, Red Fury and Submachine Gun PS 7. HRMC has PS 5 and
Burst 5 in AP/Shock modes, compared with Burst 4 for HMG, Spitfire
and Red Fury; Submachine Gun has Burst 3. MULTI HMG's Burst 1 EXP
Anti-materiel Mode requires three ARM rolls rather than the two of
the HRMC, MULTI Spitfire and MULTI Red Fury DA modes. Suppressive
Fire belongs to AP/Shock modes, not the Anti-materiel modes.
Red Fury retains its -3 range band through 40 inches rather than
Spitfire's 32; HRMC's longest band is 0 rather than HMG's -3.
No source-profile corrections were necessary.

Report: `local/research/catalog-comparisons/systematic-85-final.json`
(summary lines 63089–63103): 358 accepted and twelve rejected pairs;
312 applicable and 17 pending applicability decisions. Overall
741/1,699 items reviewed, including 251/316 catalog entries
(92/133 Weapons). No stale, missing or orphan decisions;
all four publication hashes unchanged.

Next, review the remaining direct-template and shotgun families,
followed by launchers, disposable support and unusual ranged profiles.

### Systematic checkpoint 86 — Direct-template Weapon families

Completed ten Weapon catalog reviews against the 2026-11-25
Army metadata and N5.3 EN pp. 178, 184, 186–188 /
ES pp. 189, 192, 194–196, with EN Ammunition rules pp. 64–65.
Recorded seven direct comparisons and eight applicable endpoints
across four existing semantic comparisons.

Chain-colt, Chain Rifle, Nanopulser and Pulzar share PS 7/B1
Normal Ammunition and Intuitive Attack; distinguish Small/Large
Teardrop and ARM/BTS Saving Attributes. Flamethrowers add Continuous
Damage; the Heavy profile has PS 6 rather than the Light profile's
PS 7. E/Marat and Zapper share PS 7/B1 Non-Lethal E/M with two
halved-BTS rolls and differ by template size. Riotstoppers use
PARA with no PS and PH-6 instead. Both Spanish Riotstopper chart
rows omit the Saving Roll count; Army and the English chart specify
one, consistent with the PARA rule (EN p. 65). Preserve this source
discrepancy without modifying the published profiles.

Report: `local/research/catalog-comparisons/systematic-86-final.json`
(summary lines 63416–63430): 365 accepted and twelve rejected pairs;
320 applicable and nine pending applicability decisions. Overall
751/1,699 items reviewed, including 261/316 catalog entries
(102/133 Weapons). No stale, missing or orphan decisions;
all four publication hashes unchanged.

Next, review shotguns, then launchers, disposable support and
remaining unusual ranged or non-lethal profiles, including Sepsitors.

### Systematic checkpoint 87 — Shotgun Weapon family

Completed five Weapon catalog reviews against the 2026-11-25
Army metadata and N5.3 EN p. 184 / ES p. 185, including the
T2 Ammunition Critical exception (EN p. 67). Recorded five direct
comparisons; no mapped semantic applicability decisions were needed.

All five profiles share Burst 2 and +6/0/-3 range bands through
24 inches. Neither Army nor either N5.3 chart assigns a Template
mode or Impact Template Trait. Light Shotgun uses PS 7 Normal;
Boarding and Heavy use AP at PS 6 and 5 respectively. T2 Boarding
uses PS 6 T2 and Anti-materiel; Vulkan uses PS 6 AP and Continuous
Damage. Preserve the T2 distinction between failed hit Saving Rolls
and failed additional Critical Saving Rolls. No source-profile
corrections were necessary.

Report: `local/research/catalog-comparisons/systematic-87-final.json`
(summary lines 63602–63616): 370 accepted and twelve rejected pairs;
320 applicable and nine pending applicability decisions. Overall
756/1,699 items reviewed, including 266/316 catalog entries
(107/133 Weapons). No stale, missing or orphan decisions;
all four publication hashes unchanged.

Next, review the launcher families and related disposable support
weapons, then remaining unusual ranged and non-lethal profiles.

### Systematic checkpoint 88 — Launcher and ranged support Weapons

Completed nine Weapon catalog reviews against the 2026-11-25
Army metadata and N5.3 EN pp. 178, 184, 186–188 /
ES pp. 184, 189, 194–196. Recorded nine direct comparisons and
four applicable endpoints across two existing semantic comparisons.

Rocket Launchers share Normal Ammunition, Burst 2 and Continuous
Damage, with a Circular Impact Template only in Blast Mode.
Flammenspeer has Burst 1, Disposable (2) and AP Hit Mode.
Missile Launcher uses EXP Blast and AP+EXP Hit Modes; Feuerbach
uses EXP and AP+DA without Templates. Panzerfaust shares Missile
Launcher Hit Mode resolution, but is Disposable (2); Portable
Autocannon has PS 5/B2 AP+EXP. Katyusha MRL uses DA and
Anti-materiel; Uragan MRL uses AP+Shock and Burst: Single Target.
Both MRLs have Speculative Attack in their Template profiles.
The Spanish MRL charts contain an additional -6 range entry
beyond the Army profiles' 120 cm maximum; retain the discrepancy
for reconciliation without changing published profiles.

Report: `local/research/catalog-comparisons/systematic-88-final.json`
(summary lines 63976–63990): 379 accepted and twelve rejected pairs;
324 applicable and five pending applicability decisions. Overall
765/1,699 items reviewed, including 275/316 catalog entries
(116/133 Weapons). No stale, missing or orphan decisions;
all four publication hashes unchanged.

Next, review the remaining unusual ranged and non-lethal Weapon
profiles, including E/M variants and Sepsitors.

### Systematic checkpoint 89 — Ranged disabling Weapons and Sepsitors

Completed nine Weapon catalog reviews against the 2026-11-25
Army metadata and N5.3 EN pp. 64–65, 73, 176, 178, 186–187 /
ES pp. 184–185, 193, 195–196. Recorded five direct comparisons
and four applicable endpoints across two existing semantic comparisons.

Akrylat-Kanone and Blitzen share Burst 1, Disposable (2) and range
bands, but use PARA and E/M respectively. Blitzen, E/Mitter and
E/M Carbine distinguish PS, Burst, range bands and Disposable limits.
Jammer uses WIP, Comms Attack, No LoF and Zone of Control rather
than ranged E/M resolution. Thunderbolt and AP Thunderbolt share
their base profile except for Normal versus AP Ammunition.
Sepsitor and Sepsitor Plus share their target restrictions and
Sepsitorized effect; distinguish PS 4 / Disposable (2) from PS 3
without a Disposable limit. Retain the archived Wiki AP Thunderbolt
Ammunition discrepancy and Army's omitted Sepsitor Plus [*] marker.
No source-profile corrections were made.

Report: `local/research/catalog-comparisons/systematic-89-final.json`
(summary lines 64199–64213): 384 accepted and twelve rejected pairs;
328 applicable and one pending applicability decision. Overall
774/1,699 items reviewed, including 284/316 catalog entries
(125/133 Weapons). No stale, missing or orphan decisions;
all four publication hashes unchanged.

Next, review the eight remaining Weapon catalog entries, including
SymbioBomb's outstanding semantic applicability decision.

### Systematic checkpoint 90 — Remaining Weapon catalog profiles

Completed eight Weapon catalog reviews, five direct comparisons,
one applicable endpoint and three refreshed item reviews.
Reviewed the 2026-11-25 Army metadata and N5.3 EN pp. 74, 126,
176, 182–183, 185–187 / ES pp. 183, 185–186, 192–195.

Contender and Ohotnik share Burst 2 T2 and Anti-materiel; distinguish
PS and range. Mk12 and Spitfire share Normal Ammunition and
Suppressive Fire, but differ in PS and Burst. Plasma Carbine shares
range bands with E/M Carbine, and combined ARM/BTS resolution and
Blast/Hit mode PS with Plasma Rifle. Tactical Bow uses DA; Viral
Tactical Bow uses base Normal Ammunition and conditional Bioweapon.
PT is a family reference, not a standalone attack, and is reviewed
without a comparison. Preserve the legacy Army PT Trait labels
and Endgame's omitted Double Shot. SymbioBomb's assignable
single-use resource comparison with SymbioMate applies.

Retain Mk12's extra printed -6 range entry and the Spanish Plasma
Rifle Blast Mode omission of Suppressive Fire for source
reconciliation. No published profile corrections were made.

Report: `local/research/catalog-comparisons/systematic-90-final.json`
(summary lines 64398–64411): 389 accepted and twelve rejected pairs;
329 applicable endpoints and no pending applicability decisions.
Overall 782/1,699 items reviewed, including 292/316 catalog entries
(133/133 Weapons). No stale, missing or orphan decisions;
all four publication hashes unchanged.

The Weapon catalog pass is complete. Next, review the remaining
24 catalog entries: States, Templates, Troop Types and Trooper
Classifications, before proceeding to the expansion inventory.

### Systematic checkpoint 91 — States and Templates

Completed both season-scoped Casevac State catalog entries and
all three Template entries, with two direct Template comparisons.
Compared ITS17 v0.2 EN pp. 20–21 and ITS18 2026.09.11 EN
pp. 25–26 against their owning records. The carrying requirements,
joint activation, restrictions and cancellation mechanics agree.
Keep the distinct season identities; neither is a functional
alternative to the other, so both are reviewed without comparison.

Reviewed Template geometry and placement against N5.3 EN
pp. 43–45, 49 and the owning rule's documented dimensions.
Compare Circular versus Large Teardrop Blast Focus, and Small
versus Large Teardrop footprint. Preserve the distinction between
shape and Direct/Impact attack mechanics. The three search entries
share a rule destination; these comparisons are research records,
not links between distinct detail pages. Preserve official lengths
and diameter separately from measured widths and estimated outlines.

Report: `local/research/catalog-comparisons/systematic-91-final.json`
(summary lines 64465–64478): 391 accepted and twelve rejected pairs;
329 applicable endpoints, no pending applicability decisions.
Overall 787/1,699 items reviewed, including 297/316 catalog entries.
No stale, missing or orphan decisions; all four publication hashes
unchanged.

Next, review eight Troop Types and eleven Trooper Classifications
to complete the catalog inventory before expansion research.

### Systematic checkpoint 92 — Troop Types and Trooper Classifications

Completed all eight Troop Type and eleven Trooper Classification
catalog entries. Verified the Army 2026-11-25 type and category
IDs against the exact published filter identities. Reviewed N5.3
EN pp. 8, 18, 32, 59, 61, 64, 169 and the existing semantic comparisons.

Accepted three catalog-level Troop Type comparisons: HI/LI, HI/VH
and REM/TAG, preserving default Hackable eligibility, additional
E/M Immobilized-B, Cautious Movement and Prone restrictions,
Lieutenant restrictions, and Assisted Fire/Total Control targets.
MI, SK and WB do not require additional standalone comparisons.

All eleven classifications were reviewed without standalone mechanical
comparisons. They describe operational function and can affect
mission composition, but do not grant Skills or fixed Attributes.
Preserve the combined Headquarters/Mechanized Army category 12
as an imported filter identity rather than a new rules category.
ITS17 EN p. 21 and ITS18 EN p. 26 Long Service grant Character
troopers Veteran classification within the respective seasons;
this does not grant the Veteran Special Skill.

Report: `local/research/catalog-comparisons/systematic-92-final.json`
(summary lines 64566–64579): 394 accepted and twelve rejected pairs;
329 applicable endpoints, no pending applicability decisions.
Overall 806/1,699 items reviewed, including all 316 catalog entries
(291 with comparisons, 25 without). No stale, missing or orphan
decisions; all four publication hashes unchanged.

The primary catalog, semantic and supporting inventory passes are
complete. Next, inspect the expansion inventory by domain and
functional group, and continue the scenario inventory review.

### Systematic checkpoint 93 — Expansion inventory and Army identity scope

The 853 expansion entries comprise 738 Units, 59 Armies and 56
Fireteam charts. These are published search identities, not counts
of source profiles, roster occurrences or individual Fireteam rows.
Keep comparisons revision-pinned; shared names, faction membership
and similar tactical descriptions do not establish equivalence.

Completed three Army dispositions without comparisons: Spiral Corps
(906) and Foreign Company (907) are reference-only legacy identities
absent from the selected 2026-11-25 Army archive; Non-Aligned Armies
(901) is a grouping, not a standalone playable roster. Verified
the pinned archive, curated legacy identities and application Army
role derivation. Contracted Back-Up source IDs 998 and 999 share a
slug; retain their source distinction and resolve the canonical
mapping before comparative roster research.

The existing Army/faction semantic audit could not run against the
published Army database: its raw sibling is absent and the retained
normalized export in `local/work/build/army` failed the publication
generation check. Do not bypass that check or rebuild publication
assets solely for comparison research. The pinned source archive
remains available.

Before accepting structured Army comparisons, extend the ledger's
PDF-only evidence validation to support explicit archive/member
and structured record locators. Preserve existing PDF validation.
Use canonical Army roles and roster occurrences, then Fireteam
composition and eligibility, then independently useful Unit groups;
prioritize shared functional alternatives and actual differences
in current profiles over exhaustive pairwise comparisons.

Report: `local/research/catalog-comparisons/systematic-93-final.json`
(summary lines 64567–64580): 394 accepted and twelve rejected pairs;
329 applicable endpoints; 809/1,699 items reviewed, including
3/853 expansion entries. No stale, missing or orphan decisions;
all four publication hashes unchanged.

Next: implement structured evidence locators and establish a
generation-matched read-only Army research path before roster and
Fireteam comparison batches.

### Systematic checkpoint 94 — Structured evidence and matched Army source

Accepted pair evidence now supports either the existing PDF page
locator or a structured JSON archive locator. For structured evidence,
record `sourceId`, `section`, `archiveSha256`, `member` and a nonempty
`jsonPointers` array (RFC 6901 record/field paths). Use the exact
archive digest, relative JSON member and inspected record locations.
The ledger validates locator structure; the research review must
resolve the pointers against the verified archive. PDF evidence
remains unchanged, and a pair may cite both source types.

The five additional retained normalized documents failed the generation
check. The existing full preparation command also rejected changed
checkout inputs. Its strict full source-audit gate remains unchanged.
The new research-only mode reconstructs the recorded Army archive
with its recorded build provenance and requires the complete normalized
export fingerprint to match before creating a new output file.
It does not replace the runtime publication or existing audit artifacts.

```powershell
python -m tools.testing.prepare_source_audit --normalized-output local/research/catalog-comparisons/systematic-94-normalized.json
python -m tools.data.audit_army_faction_semantics data/generated/army.db --normalized local/research/catalog-comparisons/systematic-94-normalized.json --output local/research/catalog-comparisons/systematic-94-army-identities.json
```

Verified export generation:
`50db83a7bb5389e17ed2534251eba2587aded4f2bdd1c09f11401bf5622c7dda`.
Normalization: 73 checks passed, 49/49 mercenary matches, 116 source
warnings matching the accepted baseline. The Army/faction audit
confirmed 58 source lists, 57 canonical application Army identities,
46 reinforcement-parent associations, 4,146 roster occurrences and
no source name/slug mismatches. Contracted Back-Up source ID 998 maps
to canonical ID 999; both source lists remain represented.

Report: `local/research/catalog-comparisons/systematic-94-final.json`.
Coverage remains 809/1,699, with 394 accepted and twelve rejected
pairs and 329 applicable endpoints. No review statuses changed.
Next, use the verified identity report and pinned source archive
for Army roster and Fireteam comparison batches.

### Systematic checkpoint 95 — PanOceania Army rosters

Reviewed all eight PanOceanian Army entries against the pinned
2026-11-25 archive and generation-matched Army identity report.
Standard/optional mercenary source occurrences respectively:
PanOceania 55/49, Acontecimento 31/48, Military Orders 38/49,
Neoterra 38/47, Varuna 29/49, Winter Force 40/44, Kestrel 42/46,
Code: Capital 13/0. These are source occurrences, not logical-unit
counts or counts of eligible loadouts.

Accepted four roster comparisons: PanOceania/Neoterra, Military
Orders/Winter Force, Acontecimento/Varuna and Kestrel/Neoterra.
Use actual standard roster differences and shared identities,
not subjective tactical rankings. Neoterra includes Auxilia and
Clausewitz Uhlans absent from the main list; the main chart has
no Core allowance. Preserve the discontinued metadata for
Acontecimento and Varuna separately from application availability.
Code: Capital (199) is the common reinforcement source, not a
standalone alternative to an ordinary Army. Reviewed without comparison.

The four accepted pairs cite the exact ZIP digest, JSON members
and inspected record pointers. Fireteam chart and Unit inventory
reviews remain separate.

Report: `local/research/catalog-comparisons/systematic-95-final.json`
(summary lines 64776–64789): 398 accepted and twelve rejected pairs;
329 applicable endpoints. Overall 817/1,699 items reviewed, including
11/59 Armies. No stale, missing or orphan decisions; all four
publication hashes unchanged.

Next: PanOceanian Fireteam charts, using their actual composition
rows, team limits and reinforcement-specific interpretation.

### Systematic checkpoint 96 — PanOceania Fireteam charts

Reviewed all eight PanOceanian chart identities against their exact
Army archive members and N5.3 EN pp. 133–135. Main PanOceania
allows two Duos, one Haris and no Core. All six sectorials allow
one Core and unlimited Duos (source sentinel 256); Winter Force
allows two Haris, the other five sectorials one each.

Accepted four chart comparisons: PanOceania/Neoterra, Neoterra/
Kestrel, Military Orders/Winter Force and Acontecimento/Varuna.
Preserve alternative required-member groups, numeric minima,
army-local FTO/profile qualifiers, separate Wildcards and chart
notes. Shared unit names do not establish identical eligibility.
Code: Capital has three zero-valued own limits but explicit
Bolt reinforcement and Squalos composition groups; retain parent
limits separately. Reviewed without ordinary-chart comparison.

Report: `local/research/catalog-comparisons/systematic-96-final.json`.
402 accepted and twelve rejected pairs; 329 applicable endpoints.
825/1,699 items reviewed, including 11/59 Armies and 8/56 charts.
No pending, stale, missing or orphan comparison decisions;
all four publication hashes unchanged.

Next: Yu Jing Army and Fireteam chart comparison research.

### Systematic checkpoint 97 — Yu Jing Armies and Fireteam charts

Reviewed all five Army and five chart identities against the pinned
2026-11-25 archive and N5.3 EN pp. 133–135. Standard/optional
mercenary source occurrences: Yu Jing 58/48, Imperial Service 45/46,
Invincible Army 36/49, White Banner 48/47, Daebak Force 13/0.

Accepted roster and chart comparisons for Yu Jing/Imperial Service
and Invincible Army/White Banner. Main Yu Jing is not a strict
superset of its sectorials. The main chart allows two Duos, one Haris
and no Core; Imperial Service allows unlimited Duos, two Haris and
one Core. Its Kuang Shi Core requires 2–4 Kuang Shi and exactly one
Celestial Guard Monitor, and cancels if the Monitor leaves.
Invincible Army and White Banner allow one Core, one Haris and
unlimited Duos, with distinct mixed composition groups. Invincible
Army's Forward Duo requires Hulang FTO-2 and optionally Kokram FTO-2;
the source note explicitly excludes Wildcards.

Daebak Force (299) is the common reinforcement pool for all four
ordinary lists. Its own chart limits are zero, with Jujak and Hwarang
reinforcement composition groups and separate Wildcards. Reviewed
both identities without standalone ordinary-list comparisons.

Report: `local/research/catalog-comparisons/systematic-97-final.json`.
406 accepted and twelve rejected pairs; 329 applicable endpoints.
835/1,699 items reviewed, including 16/59 Armies and 13/56 charts.
No pending, stale, missing or orphan comparison decisions.

Next: Ariadna Army and Fireteam chart comparison research.

### Systematic checkpoint 98 — Ariadna Armies and Fireteam charts

Reviewed all seven Army and seven chart identities against the pinned
2026-11-25 archive and N5.3 EN pp. 133–135. Standard/optional
mercenary source occurrences: Ariadna 54/48, Caledonia 25/47,
Merovingia 24/46, USAriadna 24/48, Tartary 32/48, Kosmoflot 38/48,
L'Équipe Argent 12/0.

Accepted roster and chart comparisons for Ariadna/Tartary,
Caledonia/Kosmoflot and Merovingia/USAriadna. Main Ariadna
allows two Duos, one Haris and no Core; all five sectorials allow
unlimited Duos, one Haris and one Core. Preserve exact chart
composition, alternative required-member groups, numeric minima,
FTO qualifiers and separate Wildcard pools. Shared Scots Guards
and Kazak identities do not transfer army-local eligibility.

L'Équipe Argent (399) is the common reinforcement pool for all six
ordinary lists. Unlike the preceding reinforcement charts, its own
limits are one Core, one Haris and one Duo. Both reinforcement
composition groups list all three types, with minimum one respective
Loup-Garou or Briscard. Preserve own and parent limits separately
without inferring combined eligibility. Both reinforcement identities
were reviewed without ordinary-list comparisons.

Report: `local/research/catalog-comparisons/systematic-98-final.json`.
412 accepted and twelve rejected pairs; 329 applicable endpoints.
849/1,699 items reviewed, including 23/59 Armies and 20/56 charts.
No pending, stale, missing or orphan comparison decisions.

Next: Haqqislam Army and Fireteam chart comparison research.

### Systematic checkpoint 99 — Haqqislam Armies and Fireteam charts

Reviewed all five Army and five chart identities against the pinned
2026-11-25 archive and N5.3 EN pp. 133–135. Standard/optional
mercenary source occurrences: Haqqislam 59/46, Hassassin Bahram
35/47, Qapu Khalqi 40/44, Ramah Taskforce 39/45, Melek Reaction
Group 13/0.

Accepted roster and chart comparisons for Haqqislam/Hassassin
Bahram and Qapu Khalqi/Ramah Taskforce. Main Haqqislam allows
two Duos, one Haris and no Core. All three sectorials allow one
Core and unlimited Duos; Qapu Khalqi allows two Haris, Bahram
and Ramah one each. Distinguish standard mercenary access from
optional mercenary occurrences and preserve required-member
alternatives, FTO qualifiers and chart-specific Wildcards.
Qapu Khalqi's armored Duo requires a Shakush, Triphammer, Iguana,
Scarface or Cordelia Turner; Ramah's requires a Maghariba or
Rafiq FTO.

Melek Reaction Group (499) is the common reinforcement pool for
all four ordinary lists. Its own chart limits are zero, with Sekban
and Azra'il reinforcement groups and separate Wildcards. Preserve
parent limits separately. Both reinforcement identities were
reviewed without ordinary-list comparisons.

Report: `local/research/catalog-comparisons/systematic-99-final.json`.
416 accepted and twelve rejected pairs; 329 applicable endpoints.
859/1,699 items reviewed, including 28/59 Armies and 25/56 charts.
No pending, stale, missing or orphan comparison decisions.

Next: Nomads Army and Fireteam chart comparison research.

### Systematic checkpoint 100 — Nomads Armies and Fireteam charts

Reviewed all five Army and five chart identities against the pinned
2026-11-25 archive and N5.3 EN pp. 133–135. Standard/optional
mercenary source occurrences: Nomads 56/48, Corregidor 42/46,
Bakunin 50/45, Tunguska 46/44, Vipera Pursuit Force 12/0.

Accepted roster and chart comparisons for Nomads/Corregidor
and Bakunin/Tunguska. Main Nomads allows two Duos, one Haris
and no Core; all three sectorials allow one Core, one Haris and
unlimited Duos. Corregidor explicitly names Surface and Deepspace
composition groups and separate Wildcard pools, including Iguana
and Gator armored Duo requirements and different Gecko support
options. Preserve these source contexts without assuming that
eligibility or limits can be combined. Bakunin's armored Duo
requires a Stigmaton or Lizard, while Tunguska's VATRA Duo
requires a Kriza Borac or Anaconda.

Vipera Pursuit Force (599) is the common reinforcement pool for
all four ordinary lists. Its own chart limits are zero, with Vipera
Marspider/Kulak required alternatives, a Lizard Duo requiring
exactly one Lizard, and separate reinforcement Wildcards. Preserve
parent limits separately. Both reinforcement identities were
reviewed without ordinary-list comparisons.

Report: `local/research/catalog-comparisons/systematic-100-final.json`.
420 accepted and twelve rejected pairs; 329 applicable endpoints.
869/1,699 items reviewed, including 33/59 Armies and 30/56 charts.
No pending, stale, missing or orphan comparison decisions.

Next: Combined Army and Fireteam chart comparison research.

### Systematic checkpoint 101 — Combined Army and Fireteam charts

Reviewed all six Army and six chart identities against the pinned
2026-11-25 archive and N5.3 EN pp. 133–135. Standard/optional
mercenary source occurrences: Combined Army 55/47, Morat 37/49,
Shasvastii 32/47, Onyx 37/49, Next Wave 39/49, The Exrah
Comissariat 12/0.

Accepted roster and chart comparisons for Combined Army/Onyx,
Morat/Shasvastii and Combined Army/Next Wave. The main Army
allows two Duos, one Haris and no Core. Morat, Onyx and Next Wave
allow one Core, two Haris and unlimited Duos; Shasvastii allows
one Core, one Haris and unlimited Duos. Onyx splits Unidron and
Exrah groups and permits one or two Overdrons in its dedicated
Duo, unlike the main Army's exactly one Overdron with listed
supporting members. Morat has an explicit Tarlok Terrain (Jungle)
provision; Shasvastii distinguishes Nox and Haiduk numeric minima
from Shaveshii Shock required alternatives. Next Wave's Team
Achilles composition explicitly prohibits Wildcards; preserve
the exact FTO and FTO-2 restrictions.

The Exrah Comissariat (699) is the common reinforcement pool for
all five ordinary lists. Its own chart limits are zero; its Void,
Base and Caskuda groups and separate reinforcement Wildcards
remain distinct from the parent limits. Both reinforcement
identities were reviewed without ordinary-list comparisons.

Report: `local/research/catalog-comparisons/systematic-101-final.json`.
426 accepted and twelve rejected pairs; 329 applicable endpoints.
881/1,699 items reviewed, including 39/59 Armies and 36/56 charts.
No pending, stale, missing or orphan comparison decisions.

Next: ALEPH Army and Fireteam chart comparison research.

### Systematic checkpoint 102 — ALEPH Armies and Fireteam charts

Reviewed all four Army and four chart identities against the pinned
2026-11-25 archive and N5.3 EN pp. 133–135. Standard/optional
mercenary source occurrences: ALEPH 55/46, Steel Phalanx 36/49,
Operations Subsection 50/46, Ank Program 13/0.

Accepted roster and chart comparisons for ALEPH/Operations Subsection
and Steel Phalanx/Operations Subsection. Main ALEPH allows two Duos,
one Haris and no Core. Operations Subsection allows unlimited Duos,
one Haris and one Core. Steel Phalanx allows unlimited Duos, Haris
and Cores, but the chart explicitly limits each Core to four members.
Its Myrmidon and Thorakitai groups are Core-only. Operations Subsection
has distinct Dikpala/Deva, Samarthan, Asura, Bounty Hunter, MAX-OP and
OPTIMATES compositions; preserve required alternatives, numeric minima,
exact FTO qualifiers and separate Wildcard pools.

Ank Program (799) is the common reinforcement pool for all three
ordinary lists. Its own chart limits are zero; Ank Teams has
Riksha/Dawon FTO required alternatives, and its Maximus Duo requires
exactly one Maximus. Preserve parent limits separately. Both
reinforcement identities were reviewed without ordinary-list comparisons.

Report: `local/research/catalog-comparisons/systematic-102-final.json`.
430 accepted and twelve rejected pairs; 329 applicable endpoints.
889/1,699 items reviewed, including 43/59 Armies and 40/56 charts.
No pending, stale, missing or orphan comparison decisions.

Next: Tohaa Army and Fireteam chart comparison research.

### Systematic checkpoint 103 — Tohaa Army and Fireteam charts

Reviewed both Army and both chart identities against the pinned
2026-11-25 archive and N5.3 EN pp. 133–135. Standard/optional
mercenary source occurrences: Tohaa 42/47, Deras kaar 12/0.
Spiral Corps remains a reference-only legacy identity absent from
the selected source archive, as established in checkpoint 93.

Accepted a cross-faction Fireteam chart comparison with Steel Phalanx:
both allow unlimited Haris, but Tohaa permits only two Duos and no
Core, whereas Steel Phalanx permits unlimited Duos and Cores with
a four-member Core cap. Tohaa has mixed Triad, Reex Escorts and
Chaksa Duo/Haris compositions and no separate ordinary Wildcard group.
Preserve Reex and Chaksa Longarm minima, the Chaksa Auxiliar FTO
qualification and army-specific Fireteam Level annotations. Refreshed
the Steel Phalanx chart disposition for the expanded candidate set.

Deras kaar (899) is the Tohaa reinforcement pool. Its own chart
limits are zero; its Triad and Chaksa Duo/Haris compositions and
separate reinforcement Wildcards remain distinct from parent limits.
Both reinforcement identities and the ordinary Tohaa roster were
reviewed without ordinary-list comparisons.

Report: `local/research/catalog-comparisons/systematic-103-final.json`.
431 accepted and twelve rejected pairs; 329 applicable endpoints.
893/1,699 items reviewed, including 45/59 Armies and 42/56 charts.
No pending, stale, missing or orphan comparison decisions.

Next: Non-Aligned Army and Fireteam chart comparison research.

### Systematic checkpoint 104 — Non-Aligned Armies and Fireteam charts

Reviewed all five playable NA2 rosters and their charts, plus both
Contracted Back-Up identities in the application, against the pinned
2026-11-25 archive and N5.3 EN pp. 133–135. Standard/optional mercenary
source occurrences: Druze 37/42, Ikari 38/45, StarCo 35/42, Dahshat
41/43, White Company 46/38 and Contracted Back-Up 10/0.

Accepted roster and chart comparisons for Druze/Ikari, Druze/Dahshat
and StarCo/White Company. The first two share substantial standard
roster overlap; the third shares several named characters, Anaconda
and CSU. All five ordinary charts allow one Core, one Haris and
unlimited Duos, but their composition groups differ. Preserve
Druze/Brawler alternatives, Ikari Keisotsu and Wu Ming minima,
Dahshat Ghulam and Zuyong minima and Assault alternatives, StarCo
Alguacil/Mobile Brigada and Riot Grrl groups, and White Company
Kaplan/Karhu and ORC/Jujak groups. Retain army-specific FTO and
Wildcard qualifications.

All five playable lists explicitly reference reinforcement source 999.
The application maps Contracted Back-Up to 999, with ten occurrences;
source 998 has nine and lacks the additional Samsa entry. Their chart
compositions match. Preserve both source identities without inventing
a second application endpoint. Reinforcement chart limits are zero;
Brawler and Anaconda minima, PrivEnforcers alternatives and separate
Wildcards remain distinct from parent limits. Both application
reinforcement identities were reviewed without ordinary-list comparisons.

Report: `local/research/catalog-comparisons/systematic-104-final.json`.
437 accepted and twelve rejected pairs; 329 applicable endpoints.
905/1,699 items reviewed, including 51/59 Armies and 48/56 charts.
No pending, stale, missing or orphan comparison decisions.

Next: O-12 Army and Fireteam chart comparison research.

### Systematic checkpoint 105 — O-12 Armies and Fireteam charts

Reviewed all four Army and four chart identities against the pinned
2026-11-25 archive and N5.3 EN pp. 133–135. Standard/optional mercenary
source occurrences: O-12 52/49, Starmada 44/48, Torchlight Brigade
38/49 and Teams Gladius 13/0.

Accepted roster and chart comparisons for O-12/Starmada and
O-12/Torchlight Brigade. Main O-12 allows two Duos, one Haris and
no Core; both sectorials allow unlimited Duos, one Haris and one
Core. Main O-12 uses two mixed composition groups without separate
Wildcards. Starmada has Security Kappa/Bluecoat alternatives,
Nyoka FTO, Betatrooper, Bronze and Varangian minima, and
Lawkeeper/Roadbot alternatives. Torchlight has Silverstar/Hellblazer
alternatives, a required Kludger entry, Wrecker minimum, and
specifically qualified Stormbot and Jamie Rover FTO Wildcards.
Preserve army-specific composition and Fireteam Level annotations.

Teams Gladius (1099) is the common reinforcement pool for all three
ordinary lists. Its own chart limits are zero; Jackboot and Bronze
minima, Dikpala/Deva alternatives and separate reinforcement Wildcards
remain distinct from parent limits. Both reinforcement identities were
reviewed without ordinary-list comparisons.

Report: `local/research/catalog-comparisons/systematic-105-final.json`.
441 accepted and twelve rejected pairs; 329 applicable endpoints.
913/1,699 items reviewed, including 55/59 Armies and 52/56 charts.
No pending, stale, missing or orphan comparison decisions.

Next: JSA Army and Fireteam chart comparison research.

### Systematic checkpoint 106 — JSA Armies and Fireteam charts

Reviewed all four Army and four chart identities against the pinned
2026-11-25 archive and N5.3 EN pp. 133–135. Standard/optional mercenary
source occurrences: JSA 46/47, Shindenbutai 38/45, Ōban 37/44 and
Hayabusa 12/0.

Accepted roster and chart comparisons for JSA/Shindenbutai and
JSA/Ōban. Main JSA allows two Duos, one Haris and no Core;
both sectorials allow unlimited Duos, one Haris and one Core.
Shindenbutai has Senku and Jizamurai minima, Sayō Tanuki required
entry and Shizoku Strategic Deployment qualification, and Yamabushi
FTO and Mechazoid Duo minima. Ōban has Keisotsu and Domaru minima,
Domaru/Karakuri/Shikami required alternatives, and Banzai and
Aragoto minima. Preserve distinct Wildcard pools, profile
qualifications and Fireteam Level annotations.

Hayabusa (1199) is the common reinforcement pool for all three
ordinary lists. Unlike zero-valued reinforcement charts, its own
source chart specifies one Core, one Haris and one Duo. Preserve
these values separately from parent limits; do not infer permission
to exceed parent or Reinforcement rules. Its Genbutai and Shōhei
groups have numeric minima and separate reinforcement Wildcards.
Both reinforcement identities were reviewed without ordinary-list
comparisons.

Report: `local/research/catalog-comparisons/systematic-106-final.json`.
445 accepted and twelve rejected pairs; 329 applicable endpoints.
921/1,699 items reviewed, including all 59 Armies and all 56 charts.
No pending, stale, missing or orphan comparison decisions.
The remaining inventory is 738 Units and 40 Scenarios.

Next: Unit comparison research, starting with source-backed identity
and profile-equivalence scoping for coherent functional groups.

### Systematic checkpoint 107 — Unit research preparation

Prepared a reusable, non-runtime evidence index using
`tools.data.prepare_unit_comparisons`. The extractor joins each published
Unit route to its logical identity and all Army-local source occurrences.
It validates publication and archive pins, every member hash, source ID,
and source position. Deduplication preserves exact profile-group and
top-level option payloads, with all source locators, Army kind and
availability kind retained. No inferred profile/loadout combinations
or new accepted comparisons are generated.

Report: `local/research/catalog-comparisons/systematic-107-unit-index-v2.json`.
SHA-256: `30689d104c3468e4dec59beff74d5c011163ee5246bfec24e6ade8d856b4b39a`.
All 738 Unit endpoints map to 4,146 source occurrences in 58 archive
members, reduced to 1,550 distinct exact Unit payload variants.
There are 341 discovery groups: 103 exact profile-stat groups,
41 profile-shape groups, 81 profile role-item groups and 116 loadout
role-item groups. 292 groups have at most twelve members.
The groups cover 737 Units; Su-Jian needs manual discovery.
Coverage is not a review disposition.

Use the directory on line two to locate a Unit by logical ID and
read its single evidence row. Prefer small stat/role groups; inspect
complete source groups, option qualifiers and availability contexts
before selecting comparisons. Profile and loadout role hints remain
separate. Auxiliary profiles can create matches between otherwise
different Units, so never interpret a shared stat signature as
whole-Unit equivalence. Reinforcement and ordinary source groups
remain separate; standard and optional mercenary flags are retained
at the occurrence level.

Initial promising groups include S4 support REMs and comparable
line infantry/support specialists. Start with one coherent group;
select only useful pairs, validate descriptions against exact raw
source locators, regenerate ledger fingerprints, and commit reviewed
endpoints incrementally. Review unique or ungrouped Units manually.

No review decisions changed: 921/1,699 items reviewed, 445 accepted
and twelve rejected pairs. All 738 Units and 40 Scenarios remain
pending substantive research.

### Systematic checkpoint 108 — S4 support REMs

Reviewed Mulebot, Pangguling, Kameel, Salyut, Probot and Fuzzbot
using the checkpoint 107 source index. All 33 standard occurrences
and eleven distinct exact payload variants were examined.
Accepted five pairs using Mulebot as the common reference rather
than introducing all fifteen possible pairs.

All six share the same profile statistics, Baggage, Remote Presence
and Courage. Their baseline Deactivator/Repeater and EVO Hacker
options cost eight and fourteen points respectively (EVO 0.5 SWC).
Their baseline Total Reaction options use a Combi Rifle at seventeen
points, except Kameel's sixteen-point Rifle/Light Shotgun option.
Kameel explicitly lists No Cube. Pangguling adds a twelve-point
Light Shotgun FTO; Ikari Pangguling has Immunity (Shock) and
fifteen-point EVO and nineteen-point Total Reaction options.
Shindenbutai Pangguling, StarCo Salyut and Steel Phalanx Probot
have AVA 1 instead of the usual AVA 2. Preserve exact Army-local
variants and do not infer identical Fireteam eligibility.

Report: `local/research/catalog-comparisons/systematic-108-final.json`.
450 accepted and twelve rejected pairs; 329 applicable catalog endpoints.
927/1,699 items reviewed, including 6/738 Units.
No pending pair decisions, stale, missing or orphan decisions.

Next: comparable S3/S4 REM families or line infantry/support specialists
from the indexed discovery groups.

### Systematic checkpoint 109 — S3 missile REMs

Reviewed Clipper, Son-Bae, Shaytaniyah, Vertigo, T-Drone, Samekh,
Millicent and Uran across 41 Army-local occurrences and 16 distinct
payload variants. Accepted seven pairs with Clipper as the reference.

All eight share identical profile statistics and a 16-point,
1.5 SWC Guided Missile Launcher option. Preserve the distinction
between profile-level Guided on Vertigo, Millicent and Uran and
loadout-level Guided on the other ordinary REMs. Clipper and Son-Bae
offer 19-point Missile Launcher (+1B) FTOs; Shaytaniyah offers the
same weapon option without an FTO label. Shasvastii T-Drone and
Operations Samekh offer 15-point Missile Launcher/Flash Pulse FTOs.
Son-Bae, Shaytaniyah, T-Drone and Millicent explicitly list No Cube
in ordinary sources. Preserve Army-local AVA 1 or 2 and Fireteam
eligibility. Daebak Son-Bae Mk12, Exrah T-Drone Light Rocket
Launcher/Contender and Ank Program Samekh alternate loadouts remain
reinforcement-specific.

Report: `local/research/catalog-comparisons/systematic-109-final.json`.
457 accepted and twelve rejected pairs; 329 applicable catalog endpoints.
935/1,699 items reviewed, including 14/738 Units.
No pending pair decisions, stale, missing or orphan decisions.

Next: S3 fast Repeater/Flash Pulse REM family.

### Systematic checkpoint 110 — S3 fast Repeater/Flash Pulse REMs

Reviewed Fugazi, Chaiyi, Fanous, Transductor, R-Drone, Lamedh, Kyttä
and Robio across 38 Army-local occurrences and 14 distinct payload
variants. Accepted seven pairs with Fugazi as the reference.

All eight share identical profile statistics and a single Regular
7-point, 0 SWC loadout with Repeater, Flash Pulse, PARA CC Weapon (-3),
Mimetism (-3), Courage and Remote Presence. Chaiyi and Fanous explicitly
list No Cube. Fugazi has AVA 1–3, Chaiyi 1–2 and Fanous 1 or 3;
Transductor and R-Drone have AVA 1–2, Lamedh 2 and Kyttä and Robio 1.
Preserve Army-local availability and Fireteam eligibility. Skill and
weapon ordering, empty extras and implicit versus explicit single
quantities are not demonstrated gameplay differences.

Report: `local/research/catalog-comparisons/systematic-110-final.json`.
464 accepted and twelve rejected pairs; 329 applicable catalog endpoints.
943/1,699 items reviewed, including 22/738 Units.
No pending pair decisions, stale, missing or orphan decisions.

Next: S3 Total Reaction REM family.

### Systematic checkpoint 111 — S3 Total Reaction REMs

Reviewed Sierra, Husong, Shihab, Reaktion, Q-Drone, Zayin, Peeler and
Garon across 40 Army-local occurrences and 18 exact payload variants.
Accepted seven pairs with Sierra as the reference.

All eight ordinary REMs share matching profile statistics, Total Reaction,
360º Visor, Courage, Remote Presence and PARA CC Weapon (-3). Sierra,
Husong and Shihab offer 23-point HMG (1 SWC) and 18-point Thunderbolt
(+1B) (0 SWC) options. Husong, Shihab and ordinary Q-Drone explicitly
list No Cube. Shihab adds Immunity (Shock) outside main Haqqislam in
its reviewed rosters. Reaktion, Zayin and Peeler add Climbing Plus and
cost one point more for the corresponding options. Q-Drone adds
Mimetism (-3), costs more and offers Plasma Rifle; Garon adds Mk12
and offers Thunderbolt with Smoke Grenade Launcher instead of +1B.
Preserve Army-local AVA 1–3, exact costs and SWC, and Zayin's absent
explicit Not Impetuous annotation without inferring an Impetuous Order.
The Exrah Q-Drone and Hayabusa Garon reinforcement variants lack
Total Reaction and have distinct loadouts and costs.

Report: `local/research/catalog-comparisons/systematic-111-final.json`.
471 accepted and twelve rejected pairs; 329 applicable catalog endpoints.
951/1,699 items reviewed, including 30/738 Units.
No pending pair decisions, stale, missing or orphan decisions.

Next: S3 Sensor/Forward Observer REM family.

### Systematic checkpoint 112 — S3 Sensor/Forward Observer REMs

Reviewed Pathfinder, Weibing, Rafiq, Stempler, M-Drone, Daleth, Oko
and Atom across 46 Army-local occurrences and 23 exact payload variants.
Accepted seven pairs with Pathfinder as the reference.

All eight ordinary REMs share matching profile statistics, Forward Observer,
Repeater, Deactivator, Courage and Remote Presence. Pathfinder and Weibing
offer 14-point Combi Rifle and 17-point Tactical Awareness options.
Stempler, Daleth and Oko add Climbing Plus; M-Drone adds Terrain (Total).
Their corresponding options cost one point more. Preserve Stempler's
Super-Jump FTO and Thunderbolt (+1B)/BS=12/Tactical Awareness option,
and Shasvastii's Nanoscreen/No Cover Tactical Awareness M-Drone FTO.
Rafiq has profile-level Sensor but loadout-level Triangulated Fire, with
Rifle/Light Shotgun and Red Fury FTO options. Atom has profile-level
Triangulated Fire but loadout-level Sensor, with an alternate Combi Rifle
(PS=6)/Flash Pulse (+1B) option. Ordinary Weibing, Rafiq and M-Drone
explicitly list No Cube. Preserve Army-local AVA 1–3, exact costs,
SWC and contextual Fireteam eligibility.

All eight have reinforcement variants: Code Capital Pathfinder uses
MULTI Rifle; Daebak Weibing restricts Sensor to one option; Melek Rafiq
omits FTO and No Cube annotations; Vipera Stempler and Ank Program
Daleth have distinct loadout-scoped skills; Exrah M-Drone retains all
three options without FTO or No Cube; Teams Gladius Oko lacks Sensor,
Triangulated Fire and Deactivator; Hayabusa Atom retains both options.

Report: `local/research/catalog-comparisons/systematic-112-final.json`.
478 accepted and twelve rejected pairs; 329 applicable catalog endpoints.
959/1,699 items reviewed, including 38/738 Units.
No pending pair decisions, stale, missing or orphan decisions.

Next: specialist hacking and support REM families.

### Systematic checkpoint 113 — S4 Baggage and artillery REMs

Confirmed the six previously reviewed EVO support REMs and their five
accepted comparisons remain current. Reviewed Traktor Mul and Kuryer
across nine Army-local occurrences and two exact payload variants.
Accepted Mulebot–Traktor Mul and Traktor Mul–Kuryer comparisons.

Traktor Mul shares S4, ARM 2, AVA 2, Baggage, Courage and Remote Presence
with Mulebot but has lower BS, BTS, PH and WIP, ECM: Guided (-6), no
Repeater or EVO Hacking Device, and 5-point Deactivator, 9-point Guided
Katyusha MRL and 14-point Guided Uragan MRL/Total Reaction options.
Kuryer shares the artillery chassis and ECM, adds BS 11, Minelayer,
Warhorse, profile-level BS Attack (Guided), Chest Mine and Shock Mine.
Its Katyusha costs 15 points and adds BS Attack (-3); its Uragan costs
18 points and has Total Reaction. Both artillery options cost 1 SWC.
Kuryer has no basic Deactivator loadout.

Report: `local/research/catalog-comparisons/systematic-113-final.json`.
480 accepted and twelve rejected pairs; 329 applicable catalog endpoints.
961/1,699 items reviewed, including 40/738 Units.
No pending pair decisions, stale, missing or orphan decisions.

Next: servant REM family.

### Systematic checkpoint 114 — servant REMs

Reviewed Palbot, Yaozao, Yudbot, Nasmat, Zondbot, Slave Drone and
Elektronik across 49 Army-local occurrences and 21 exact payload variants.
Accepted six comparisons with Palbot as the reference.

All seven have S1, Peripheral (Servant), Mimetism (-3), Courage and
PARA CC Weapon (-3), a single 0 SWC loadout and no independent Order
listed. The first six share identical numeric profile attributes and cost
3 points. Elektronik costs 2 points and has lower MOV, CC, PH, WIP and
BTS. Preserve Army-local AVA 1–4, Yaozao's explicit ordinary No Cube
and Not Impetuous, and Slave Drone's explicit ordinary Not Impetuous.
The reinforcement variants retain their respective loadout and cost;
Yaozao and Slave Drone omit those ordinary characteristic annotations.
Do not infer opposite characteristics from absent annotations.
Embedded servants remain scoped to their parent Unit and loadouts.

Report: `local/research/catalog-comparisons/systematic-114-final.json`.
486 accepted and twelve rejected pairs; 329 applicable catalog endpoints.
968/1,699 items reviewed, including 47/738 Units.
No pending pair decisions, stale, missing or orphan decisions.

Next: guided missile REM family (check existing review coverage first).

### Systematic checkpoint 115 — light S4 attack REMs

Confirmed all seven guided missile REMs already have current reviews and
six accepted comparisons; no duplicate candidates added.
Reviewed Bulleteer, Peacemaker, Rui Shi and Lu Duan across 39 Army-local
occurrences and 18 exact payload variants. Accepted three comparisons:
Bulleteer–Peacemaker, Bulleteer–Rui Shi and Rui Shi–Lu Duan.

Bulleteer has Mimetism (-6), Repeater and ordinary Heavy Shotgun (+1B)
or Spitfire. Peacemaker instead has Mimetism (-3), Forward Deployment
(+20), Pulzar, Heavy or Boarding Shotgun and optional synchronized
Auxbot; preserve the included peripheral and Minelayer scopes, rather
than conflating Army-local peripheral identifiers with game differences.
Rui Shi has BTS 6 and loadout-specific MSV L2 Spitfire or MSV L1 Red
Fury with Mine Dispenser (Shock). Lu Duan shares the ordinary Rui Shi
numeric attributes but has Holoprojector, MSV L1, Surprise Attack (-3)
and BS Attack (+1B), distinct weapon packages and no Repeater.
Preserve the different Code Capital, Daebak and Hayabusa reinforcement
configurations, exact costs, SWC and Army-local AVA.

Report: `local/research/catalog-comparisons/systematic-115-final.json`.
489 accepted and twelve rejected pairs; 329 applicable catalog endpoints.
972/1,699 items reviewed, including 51/738 Units.
No pending pair decisions, stale, missing or orphan decisions.

Next: heavier S4 attack REMs (Tsyklon, Vostok, Rudras and Stormbot).

### Systematic checkpoint 116 — heavier S4 attack REMs

Reviewed Tsyklon, Vostok, Rudras and Stormbot across 15 Army-local
occurrences and twelve exact payload variants. Accepted four comparisons:
Tsyklon–Vostok, Vostok–Rudras, Rudras–Stormbot and Vostok–Stormbot.

Tsyklon has one STR, 360º Visor, X Visor, Climbing Plus and Repeater;
its ordinary non-FTO alternatives add Forward Deployment (+10), with
Minelayer (2) and Crazykoala on the Spitfire alternative. Vostok has two
STR, Mimetism (-6), Immunity (AP) and Climbing Plus, with Repeater only
on ordinary non-FTO loadouts. Rudras has two STR, ARM 4, BS 13,
Immunity (AP), Climbing Plus, ECM: Hacker (-3), BS Attack (-3),
BS Attack (SR-1), Tech-recovery and Repeater. Stormbot shares two STR,
BS 13 and BS Attack (SR-1), but has ARM 3 and distinct Heavy Rocket
Launcher and Combi Rifle packages. Preserve weapon modifiers, FTO
scope, Army-local AVA and reinforcement loadouts, including profile-level
Repeater on reinforcement Vostok.

Report: `local/research/catalog-comparisons/systematic-116-final.json`.
493 accepted and twelve rejected pairs; 329 applicable catalog endpoints.
976/1,699 items reviewed, including 55/738 Units.
No pending pair decisions, stale, missing or orphan decisions.

Next: remaining specialist REMs and comparable peripheral teams.

### Systematic checkpoint 117 — airborne and ground-based specialist REMs

Reviewed Garuda, Meteor and Riksha across ten Army-local occurrences
and seven exact payload variants. Accepted two comparisons:
Garuda–Meteor and Garuda–Riksha.

Garuda and Meteor share Combat Jump, Parachutist and Super-Jump
(Jet Propulsion). Meteor has S3, profile-level Forward Observer,
Sensor, Triangulated Fire, Repeater and ECM: Hacker (-3); Garuda
has S2, Mimetism (-3), higher BS, faster first MOV and loadout-specific
Forward Observer. Riksha shares Garuda's S2 and two identically
priced weapon packages, but has ARM 3, BS 13, Dodge (+5), Terrain
(Total) and ECM: Hacker (-3) instead of airborne deployment.
Preserve Army-dependent AVA and the Ank reinforcement configuration.

Report: `local/research/catalog-comparisons/systematic-117-final.json`.
495 accepted and twelve rejected pairs; 329 applicable catalog endpoints.
979/1,699 items reviewed, including 58/738 Units.
No pending pair decisions, stale, missing or orphan decisions.

Next: forward-deployment REMs and cyberplugged peripheral teams.

### Systematic checkpoint 118 — forward-deployment scout REMs

Reviewed Moonraker, Yaksha and Kinnara across six Army-local occurrences
and three exact payload variants. Accepted Moonraker–Yaksha and
Yaksha–Kinnara comparisons.

Moonraker and Yaksha share Camouflage (1 Use), Surprise Attack (-3),
Mimetism (-3) and Forward Deployment (+20). Moonraker is a 14–15-point
mine-carrying REM; Yaksha adds ARM 4, BS 13, Terrain (Total), ECM:
Hacker (-3) and 23–31-point weapon and specialist packages. Kinnara
shares the S2 scout role but has CC 23, Martial Arts L2, Sensor,
Decoy (2), Stealth, Climbing Plus, profile-level Specialist Operative,
and loadout-specific Infiltration or Parachutist. Preserve the different
deployment options and specialist scope.

Report: `local/research/catalog-comparisons/systematic-118-final.json`.
497 accepted and twelve rejected pairs; 329 applicable catalog endpoints.
982/1,699 items reviewed, including 61/738 Units.
No pending pair decisions, stale, missing or orphan decisions.

Next: cyberplugged peripheral teams, beginning with Sartroid Puzzlers
and Ranters.

### Systematic checkpoint 119 — Sartroid Cyberplug REMs

Reviewed Puzzlers and Ranters across four Army-local occurrences and four
exact payload variants. Accepted one direct comparison. Both are S5
Cyberplug Peripherals with ARM 3, BTS 6, one STR, Connected and Autonomous
profiles, and AVA 1 in Combined Army versus 2 in Next Wave. Puzzlers
specialize in concealed deployment and non-lethal disruption; Camouflage
(1 Use) and Hidden Deployment are distinct loadout options. Ranters offer
conventional ranged attack packages, Mimetism (-6), ECM: Hacker (-3)
and Forward Deployment (+10). Preserve profile-specific attributes and
Ranters' Autonomous Not Impetuous characteristic.

Verified Army-local Cyberplug qualifier and controller loadout scope:
Med-Tech Obsidon in both armies, and Gearheads in Next Wave. These are
separately selected Peripherals, not fixed included-loadout attachments.
Independently verified the N5.3 English PDF and consulted file pages
107–108 for required controller association and profile switching.

Report: `local/research/catalog-comparisons/systematic-119-final.json`.
498 accepted and twelve rejected pairs; 329 applicable catalog endpoints.
984/1,699 items reviewed, including 63/738 Units.
No pending pair decisions, stale, missing or orphan decisions.

Next: Puppetactica and comparable peripheral teams, subject to exact
source and current review coverage.

### Systematic checkpoint 120 — Puppetactica and Fiddler

Reviewed Puppetactica and Fiddler across 48 Army-local occurrences and
47 exact payload variants. Accepted one comparison. Puppetactica has one
variant in Nomads and Tunguska. Fiddler has 46 indexed variants, but
normalization of Army-local attachment IDs and absent versus null notes
reduces these to one gameplay payload; representative standard and
mercenary source occurrences were verified.

Both offer S1 combat REMs controlled by an infantry Trooper. Puppetactica
uses separately selected PuppetBots with Peripheral (Control), coherency
to a Spearhead, three weapon packages and Full Power/Battle Ravaged
profiles. Fiddler instead uses one or two included Synchronized Jackbots,
with coherency to the Engineer controller; her FTO option has no Jackbot.
Preserve separate selection versus included costs, profile-specific
attributes and the distinction between the two Peripheral subtypes.
Verified the pinned N5.3 English PDF and consulted file pages 106–108.

Report: `local/research/catalog-comparisons/systematic-120-final.json`.
499 accepted and twelve rejected pairs; 329 applicable catalog endpoints.
986/1,699 items reviewed, including 65/738 Units.
No pending pair decisions, stale, missing or orphan decisions.

Next: Roadbots and functionally comparable alternate-form or specialist
REMs, subject to exact evidence and current review coverage.

### Systematic checkpoint 121 — Roadbots and RacerBots

Reviewed Roadbots and RacerBots across six Army-local occurrences and
three exact payload variants. Accepted one comparison of fast mobile
REMs. Roadbots' two variants differ only in Army-local Sidebot IDs;
RacerBots have one payload across four armies.

Roadbots have Transmutation (Auto), S3 High Mobility and S5 Combat
Forms with distinct attributes and skills, plus Paramedic options.
Two specific loadouts include a Synchronized Sidebot. RacerBots are
fixed S2, 9-point disruption REMs with Bangbomb (+4), No Cover,
360º Visor and two non-lethal weapon packages. Preserve the existing
Bangbomb timing uncertainty rather than extending its interpretation.
Verified the pinned N5.3 English PDF and consulted file pages 106
(previous checkpoint) and 117.

Report: `local/research/catalog-comparisons/systematic-121-final.json`.
500 accepted and twelve rejected pairs; 329 applicable catalog endpoints.
988/1,699 items reviewed, including 67/738 Units.
No pending pair decisions, stale, missing or orphan decisions.

Next: Sekudroids and comparable security or disruption REMs; then
remaining specialist REMs according to exact source and review coverage.

### Systematic checkpoint 122 — Sekudroids and Ikadron

Reviewed two previously pending Units across seven Army-local occurrences
and three exact payload variants. Revisited RacerBots from checkpoint 121
and accepted Sekudroid–Ikadron and Sekudroid–RacerBot comparisons.

Sekudroids have two STR, ARM 2, BTS 6, 360º Visor, Mimetism (-3),
Climbing Plus, non-lethal ranged options and Flash Pulse (+1B).
Starmada and Teams Gladius share loadouts but have AVA 2 and 1
respectively. Ikadron offers inexpensive template defense, Dogged,
Baggage and Repeater support instead. RacerBots emphasize mobility
and inexpensive non-lethal disruption; retain the earlier Roadbot
comparison and Bangbomb timing qualification. The new candidate set
required refreshing the RacerBot item fingerprint.

Report: `local/research/catalog-comparisons/systematic-122-final.json`.
502 accepted and twelve rejected pairs; 329 applicable catalog endpoints.
990/1,699 items reviewed, including 69/738 Units.
No pending pair decisions, stale, missing or orphan decisions.

Next: remaining specialist REMs, beginning with E-Drones and Dikpala
where supported by existing coverage and exact source evidence.

### Systematic checkpoint 123 — E-Drones and Dikpala

Reviewed two pending Units across ten Army-local occurrences and nine
exact payload variants. Revisited Probots and Riksha (five variants,
six occurrences); accepted two comparisons and refreshed both existing
item fingerprints.

E-Drone versus EVO Probot distinguishes mobile armed EVO support from
cheaper Baggage-based EVO support and alternative non-Hacker loadouts.
E-Drone has AVA 2 in Combined Army and Next Wave, and AVA 1 in Morat,
Shasvastii and Onyx; preserve these differences.

Dikpala versus Riksha distinguishes economical line combat and
specialist selection from higher BS and ARM with Forward Observer.
Dikpala's Commlink/Specialist Operative option is specific to ALEPH
and Operations; Imperial Service and O-12 lack it. Teams Gladius
retains only HMG, MULTI Sniper Rifle and Paramedic options, with
reinforcement-specific characteristics. The Commlink identity is
verified through the Army-local skill filter, not global metadata.

Report: `local/research/catalog-comparisons/systematic-123-final.json`.
504 accepted and twelve rejected pairs; 329 applicable catalog endpoints.
992/1,699 items reviewed, including 71/738 Units.
No pending pair decisions, stale, missing or orphan decisions.

Next: Sharvara and Dawon, and comparable close-combat REMs, subject
to exact source and current review coverage.

### Systematic checkpoint 124 — Sharvara and Dawon

Reviewed two pending Units across five Army-local occurrences and five
exact payload variants, inspecting every corresponding archive record.
Accepted one close-combat REM comparison.

Sharvara and Dawon share CC 22, BS 11, WIP 12, BTS 3, one STR,
Remote Presence and Dodge bonuses. Sharvara emphasize forward
deployment, mobility, Natural Born Warrior and CC Attack (-6);
Dawon emphasize Martial Arts L2, Immunity (Enhanced), Dogged and
close-range weapon packages. Preserve Sharvara's DA CC Weapon
(PS=7), Dawon's E/M or Shock CC Weapon (PS=6), loadout-specific
Burst modifiers and distinct silhouette, MOV and ARM attributes.

Sharvara have AVA 1 in ALEPH and 2 in Operations. Dawon have AVA 5
in ALEPH and Ank Program reinforcements, and 2 in Operations.
Reinforcement identity and skill ordering do not change the Dawon
gameplay package.

Report: `local/research/catalog-comparisons/systematic-124-final.json`.
505 accepted and twelve rejected pairs; 329 applicable catalog endpoints.
994/1,699 items reviewed, including 73/738 Units.
No pending pair decisions, stale, missing or orphan decisions.

Next: review residual REM coverage and select the next coherent
unreviewed Unit group using the exact index and current audit.

### Systematic checkpoint 125 — Unidron and Dikpala

Checked residual REM-profile coverage against the current audit.
Many remaining entries are mixed infantry/Peripheral teams, TAGs
with pilot profiles or customizable Spec-Ops/Team-Ops rather than
standalone REMs. Unidron and Vystrel are standalone exceptions
selected for further research. Reviewed Unidron across all three
exact payload variants and archive occurrences; reused verified
Dikpala evidence from checkpoint 123 and accepted one comparison.

Unidron emphasize Dogged, higher BTS, plasma/K1 firepower and
Forward Observer or Firewall options. Dikpala emphasize mobility,
Mimetism (-3), ECM: Hacker (-3) and different specialist options.
Preserve Onyx's Commlink (+1) versus unmodified Commlink in Combined
Army and Next Wave, and Next Wave AVA 2 versus unlimited elsewhere.
The Dikpala item fingerprint was refreshed; its Riksha comparison
remains accepted.

Report: `local/research/catalog-comparisons/systematic-125-final.json`.
506 accepted and twelve rejected pairs; 329 applicable catalog endpoints.
995/1,699 items reviewed, including 74/738 Units.
No pending pair decisions, stale, missing or orphan decisions.

Next: Vystrel and comparable artillery REMs, followed by mixed
infantry/Peripheral teams and other residual profile groups.

### Systematic checkpoint 126 — Vystrel and Kuryer

Reviewed Vystrel across two exact payload variants and three
Army-local occurrences; rechecked Kuryer's one exact variant
and two occurrences. Inspected all five corresponding archive
records and accepted one specialized artillery REM comparison.

Vystrel has two STR, BS 12, Sapper, BS Attack (SR-1 and Shock),
AP Sniper Rifle or Portable Autocannon with Light Rocket Launcher,
and loadout-specific Neurocinetics. Kuryer has one STR, BS 11,
Baggage, Guided artillery, Minelayer and Warhorse, with Chest Mine
and Shock Mine. Preserve Neurocinetics versus Total Reaction and
Vystrel AVA 1 in Ariadna versus AVA 2 in Merovingia and Tartary.

The Kuryer item fingerprint was refreshed; its earlier Traktor Mul
comparison already covers the inexpensive artillery baseline and
remains accepted.

Report: `local/research/catalog-comparisons/systematic-126-final.json`.
507 accepted and twelve rejected pairs; 329 applicable catalog endpoints.
996/1,699 items reviewed, including 75/738 Units.
No pending pair decisions, stale, missing or orphan decisions.

Next: mixed infantry/Peripheral teams, beginning with Arjuna and
Coyotes, subject to exact source and current review coverage.

### Systematic checkpoint 127 — Arjuna and Coyotes

Reviewed six exact payload variants across six Army-local occurrences,
inspecting every corresponding archive record and the Army-local
Peripheral identities and qualifiers. Accepted one comparison of
specialist infantry with included Synchronized REM options, supported
by N5.3 file page 106.

Standard Arjuna emphasize Tactical Awareness, Specialist Operative
and combat packages with optional Kiranbots. Coyotes emphasize
Forward Observer, reconnaissance and Killer Hacker options with
optional BambaBots. Both have controller-only alternatives.
BambaDroids are independently selectable REMs, not included
Synchronized Peripherals.

Preserve standard Arjuna availability and the materially different
Ank reinforcement controller and Kiranbot attributes, prices and
restricted attachment options. Only Kiranbot option 1 is included
by Ank controller options despite option 2 being listed in its
Peripheral group. Preserve Corregidor Surface across all three
Coyote profile groups and the AVA differences from Nomads.

Report: `local/research/catalog-comparisons/systematic-127-final.json`.
508 accepted and twelve rejected pairs; 329 applicable catalog endpoints.
998/1,699 items reviewed, including 77/738 Units.
No pending pair decisions, stale, missing or orphan decisions.

Next: Raptor, Scylla and other Synchronized infantry/Peripheral teams,
subject to exact source evidence and current review coverage.

### Systematic checkpoint 128 — Raptor and Scylla

Reviewed four exact payload variants across four Army-local occurrences,
inspecting every corresponding archive record and the Army-local
Peripheral identities and qualifiers. Accepted one comparison supported
by N5.3 file page 106.

Raptor emphasizes heavy infantry combat with NCO and a mandatory
Synchronized Devabot across all four loadouts. Scylla emphasizes hacking
support with optional Charybdis and independently selectable Charybdis
FTO. Preserve the different Terrain qualifiers, weapon and equipment
packages, Raptor availability and the source-listed Trinity (SR-2)
upgrade on Scylla's EVO option without inferring additional program
availability.

Report: `local/research/catalog-comparisons/systematic-128-final.json`.
509 accepted and twelve rejected pairs; 329 applicable catalog endpoints.
1,000/1,699 items reviewed, including 79/738 Units.
No pending pair decisions, stale, missing or orphan decisions.

Next: remaining Synchronized infantry/Peripheral teams, prioritizing
coherent functional comparisons and exact Army source coverage.

### Systematic checkpoint 129 — Auxilia and Deva Functionaries

Reviewed all six exact payload variants across six Army-local occurrences,
including the Neoterran alternatives, ordinary Deva profiles in ALEPH,
Imperial Service and Operations, and Teams Gladius reinforcement Deva.
Resolved the actual included Peripheral options, local attachment IDs and
qualifiers against the pinned archive and N5.3 file page 106.

Auxilia always include an S1 Synchronized Auxbot with Mimetism (-3) and
360º Visor, with distinct Forward Observer and Deployable Repeater packages.
Deva have an optional S2 Devabot, more durable controller profiles and
controller-only specialist alternatives. Preserve Army-specific Lieutenant
availability, AVA and the distinct reinforcement profiles without a Devabot.
Accepted one comparison without inferring interchangeable Army options.

Report: `local/research/catalog-comparisons/systematic-129-final.json`.
510 accepted and twelve rejected pairs; 329 applicable catalog endpoints.
1,002/1,699 items reviewed, including 81/738 Units.
No pending pair decisions, stale, missing or orphan decisions.

Next: remaining Synchronized infantry/Peripheral teams, including Team
Sirius and Bit & Kiss!, subject to exact source evidence and current coverage.

### Systematic checkpoint 130 — Team Sirius and Bit & Kiss! teams

Reviewed four exact payload variants and all corresponding Army-local
occurrences, actual included Peripheral options, local qualifiers and
pinned metadata, using N5.3 file page 106 for the shared Peripheral rules.
Accepted one comparison of mandatory Synchronized infantry/REM disruption
teams. Team Sirius emphasizes Forward Deployment and Mimetism on both
models, an explicit Repeater and Heavy Riotstopper on Siriusbot, and varied
controller roles. Bit emphasizes Minelayer, Pitcher, Deployable Repeater
and upgraded hacking programs with an Adhesive Launcher Rifle Peripheral.
Preserve the different Combined Army and Onyx Killer Hacker packages,
Next Wave's restricted selection, and the KISS! (Repeater) option label
without inferring Repeater equipment absent from the pinned payload.

Report: `local/research/catalog-comparisons/systematic-130-final.json`.
511 accepted and twelve rejected pairs; 329 applicable catalog endpoints.
1,004/1,699 items reviewed, including 83/738 Units.
No pending pair decisions, stale, missing or orphan decisions.

Next: combat-oriented Synchronized teams, including Drakios, and remaining
functionally distinct controller/Peripheral groups.

### Systematic checkpoint 131 — Drakios and Raptor

Reviewed all three exact variants and corresponding archive occurrences,
Army-local attachment and qualifier identities, pinned metadata and the
N5.3 Peripheral rules (file page 106). Accepted one comparison of two-VITA
assault controllers with Synchronized Heavy Flamethrower REMs. Distinguish
Drakios's mobility, built-in Specialist Operative, close combat and
Kydoimos's Mine Dispenser and Explode from Raptor's higher BS and ARM,
NCO, 360º Visor and selectable Forward Observer or Killer Hacker roles.
Preserve Drakios's three controller-only FTO options and Raptor's mandatory
Devabot and Army-specific AVA. Retain the prior Raptor–Scylla comparison
and refresh Raptor's item review fingerprint.

Report: `local/research/catalog-comparisons/systematic-131-final.json`.
512 accepted and twelve rejected pairs; 329 applicable catalog endpoints.
1,005/1,699 items reviewed, including 84/738 Units.
No pending pair decisions, stale, missing or orphan decisions.

Next: remaining controller/Peripheral groups, including Jazz & Billie,
then vehicle pilots and other distinct multi-profile Units.

### Systematic checkpoint 132 — Jazz & Billie and Bit & Kiss! teams

Reviewed four exact variants and five archive occurrences, including the
composite package order quantities, disabled component options, Army-local
qualifiers and N5.3 Peripheral rules (file page 106). Accepted one Hacker/REM
comparison. Distinguish the two independently activated Regular Order models
in Jazz & Billie from Bit's one-order Synchronized team. Preserve Jazz's
solo FTO option, the absence of an independently selectable Billie option,
and exact hacking upgrades, repeater equipment and Army-specific Kiss!
loadouts. Retain the prior Bit & Kiss!–Team Sirius comparison and refresh
the Bit & Kiss! item review fingerprint.

Report: `local/research/catalog-comparisons/systematic-132-final.json`.
513 accepted and twelve rejected pairs; 329 applicable catalog endpoints.
1,006/1,699 items reviewed, including 85/738 Units.
No pending pair decisions, stale, missing or orphan decisions.

Next: vehicle pilots and other distinct multi-profile Units, after checking
for remaining controller/Peripheral groups.

### Systematic checkpoint 133 — Rasail and Guarda de Assalto

The indexed Peripheral discovery keys identify additional unreviewed
controller teams, so retain this research group before vehicle pilots.
Reviewed three exact variants and corresponding archive occurrences,
including active and inactive Rasail profiles, mandatory living Chaksa
versus REM Auxbot companions, exact loadout qualifiers and N5.3 Peripheral
rules (file page 106). Accepted one boarding-team comparison. Preserve
Rasail's standard/reinforcement distinctions in troop type, AVA, Shock
Mine, Spitfire SWC and Lieutenant selection, and Guarda's shared Combat
Instinct and Mimetism with Eclipse-equipped Auxbot support.

Report: `local/research/catalog-comparisons/systematic-133-final.json`.
514 accepted and twelve rejected pairs; 329 applicable catalog endpoints.
1,008/1,699 items reviewed, including 87/738 Units.
No pending pair decisions, stale, missing or orphan decisions.

Next: Zoe & Pi-Well, Order Sergeants, Drummers and other remaining
controller/Peripheral groups; then mounted teams and vehicle pilots.

### Systematic checkpoint 134 — Zoe & Pi-Well and Jazz & Billie

Reviewed three exact variants and four archive occurrences, including
local qualifiers, order quantities and disabled component selections.
Accepted one Hacker/REM character-team comparison. Preserve Zoe's solo
FTO choices, two-order composite FTO packages and one-order Synchronized
package; Pi-Well FTO and SYNC have materially different skill and weapon
sets. Distinguish Zoe's engineering support and Zero Pain upgrade from
Jazz's Hacking Device Plus with Trinity (SR-1), lower-cost two-order pair
and solo FTO. Neither REM has a standalone selectable option. Retain the
prior Jazz & Billie–Bit & Kiss! comparison and refresh the Jazz & Billie
item review fingerprint. Peripheral rules: N5.3 file page 106.

Report: `local/research/catalog-comparisons/systematic-134-final.json`.
515 accepted and twelve rejected pairs; 329 applicable catalog endpoints.
1,009/1,699 items reviewed, including 88/738 Units.
No pending pair decisions, stale, missing or orphan decisions.

Next: Order Sergeants and Drummers, followed by remaining controller and
mounted Peripheral teams.

### Systematic checkpoint 135 — Order Sergeants and Drummers

Reviewed three exact variants and corresponding archive occurrences,
including Army-local attachment identifiers, modifiers and the N5.3
Peripheral rules (file page 106). Accepted one infantry support-team
comparison. Distinguish inexpensive controller-only Order Sergeant FTO
options from Escort Sergeant Auxbot packages and mandatory Drummer
attachments. Preserve the Escort Neurocinetics and FTO Hacker Pitcher
differences, all five Drumbot options, eight controller packages, two
specific dual-Peripheral packages, and PanOceania versus Kestrel AVA.

Report: `local/research/catalog-comparisons/systematic-135-final.json`.
516 accepted and twelve rejected pairs; 329 applicable catalog endpoints.
1,011/1,699 items reviewed, including 90/738 Units.
No pending pair decisions, stale, missing or orphan decisions.

Next: remaining controller/Peripheral teams, including mounted teams,
then vehicle pilots and other distinct multi-profile Units.

### Systematic checkpoint 136 — Zondnautica and Lawkeepers

Reviewed four exact variants and corresponding archive occurrences,
including mounted/dismounted profile inclusions, attachment quantities,
Army-local modifiers and N5.3 Peripheral rules (file page 106).
Accepted one mounted-team comparison. Preserve Zondnautica's three
selectable packages with corresponding mounted and dismounted forms,
form-dependent Zondmate, smoke and Hacker option, and Nomads versus
Tunguska AVA. Distinguish Lawkeepers' mounted-only Army profile and
explicit zero, one or two Sidebot configurations, Specialist Operative,
BS Attack and Dodge modifiers. Both units generate one Regular and one
Impetuous Order per selected package.

Report: `local/research/catalog-comparisons/systematic-136-final.json`.
517 accepted and twelve rejected pairs; 329 applicable catalog endpoints.
1,013/1,699 items reviewed, including 92/738 Units.
No pending pair decisions, stale, missing or orphan decisions.

Next: remaining controller/Peripheral teams, then vehicle pilots and
other distinct multi-profile Units.

### Systematic checkpoint 137 — Überfallkommando and Oznat

Reviewed three exact variants and corresponding archive occurrences,
including living Synchronized companion quantities, local modifiers and
N5.3 Peripheral rules (file page 106). Accepted one warband-team
comparison. Distinguish Chimera's mandatory three Pupniks, Eclipse,
Enhanced Immunity and Irregular Order from Oznat's Regular Order, smoke,
solo FT Master (Hungries) alternatives and single Sync Preta Sensor
package. Preserve Nomads versus Bakunin availability and the distinct
controller and companion skills and weapons.

Report: `local/research/catalog-comparisons/systematic-137-final.json`.
518 accepted and twelve rejected pairs; 329 applicable catalog endpoints.
1,015/1,699 items reviewed, including 94/738 Units.
No pending pair decisions, stale, missing or orphan decisions.

Next: remaining living Peripheral teams, particularly Devil Dog Teams,
Streloks, Tyrok Hunters, Jayth Cutthroats and Kerail Preceptors.

### Systematic checkpoint 138 — Devil Dog Teams, Streloks and Tyrok Hunters

Reviewed four exact variants and corresponding archive occurrences,
including living Synchronized companions, local modifiers and N5.3
Peripheral rules (file page 106). Accepted Devil Dog Teams–Streloks
and Tyrok Hunters–Streloks comparisons. Preserve the two materially
different K-9 Antipode profiles, Devil Dog assault and solo FTO choices,
Strelok camouflage and reconnaissance options, Tartary-specific
Specialist Operative and Minelayer options, and Tyrok's inexpensive
forward-deployed Skurgot package. Distinguish the controller and
companion skills, weapons, attachment costs and order types.

Report: `local/research/catalog-comparisons/systematic-138-final.json`.
520 accepted and twelve rejected pairs; 329 applicable catalog endpoints.
1,018/1,699 items reviewed, including 97/738 Units.
No pending pair decisions, stale, missing or orphan decisions.

Next: Jayth Cutthroats and Kerail Preceptors, followed by remaining
living Peripheral and other controller teams.

### Systematic checkpoint 139 — Jayth Cutthroats and Kerail Preceptors

Reviewed both exact variants and corresponding archive occurrences,
including living Synchronized attachment quantities, local modifiers and
N5.3 Peripheral rules (file page 106). Accepted one assault-team
comparison. Distinguish Jayth's four controller-only FTO options and
Pit Patrol with Taigha from Kerail's mandatory one or two Surdas or one
Mutan. Preserve Kerail's active and inactive Symbiont Armor differences,
shared Super-Jump modifier, smoke and distinct beast weapon choices,
and Jayth's visor, Mimetism, Berserk and Discover modifier.

Report: `local/research/catalog-comparisons/systematic-139-final.json`.
521 accepted and twelve rejected pairs; 329 applicable catalog endpoints.
1,020/1,699 items reviewed, including 99/738 Units.
No pending pair decisions, stale, missing or orphan decisions.

Next: Carmen Johns and other remaining living Peripheral teams, then
remaining controller/REM teams and vehicle pilots.

### Systematic checkpoint 140 — Carmen Johns & Bâtard and Devil Dog Teams

Grouped 45 exact Carmen payload variants across 46 archive occurrences.
All attachment IDs resolve to Bâtard and all used local modifiers agree;
null versus omitted notes do not change gameplay. Four standard Army
occurrences (Merovingia, Tartary, Ramah and White Company) share one
17-point controller selection with one mandatory five-point companion.
The other 42 mercenary occurrences have empty faction lists and do not
establish standard availability. Accepted one Synchronized living
Antipode assault comparison with Devil Dog Teams. Distinguish Carmen's
Motorcycle, Limited Cover, Mimetism and Dogged, Bâtard's CC Attack (Shock)
and Dogged, and Devil Dog's tougher S6 controller, two K-9 packages and
solo FTO. Retain the distinct companion attributes, skills and weapons.

Report: `local/research/catalog-comparisons/systematic-140-final.json`.
522 accepted and twelve rejected pairs; 329 applicable catalog endpoints.
1,021/1,699 items reviewed, including 100/738 Units.
No pending pair decisions, stale, missing or orphan decisions.

Next: check remaining living Peripheral teams, then outstanding
controller/REM teams and vehicle pilots.

### Systematic checkpoint 141 — Dart and Optimate Agent Maximus

Reviewed ten exact variants across seven standard Army members, resolving
all used local modifiers and attachment identifiers. Dart has one normalized
configuration with three solo options and one Minelayer with Sharvara.
Maximus has two configurations: four Armies share both companion and solo
Lieutenant options, whereas Neoterra has a distinct Inspiring Leadership
Lieutenant FTO. Accepted a comparison of the optional six-point Synchronized
REMs, distinguishing Sharvara's forward-deployed concealment and Heavy
Riotstopper from Minimus's Repeater, as well as controller roles, order
quantities and exact selection costs. Do not equate companion component
cost with the difference between alternative controller selections.

Report: `local/research/catalog-comparisons/systematic-141-final.json`.
523 accepted and twelve rejected pairs; 329 applicable catalog endpoints.
1,023/1,699 items reviewed, including 102/738 Units.
No pending pair decisions, stale, missing or orphan decisions.

Next: Go-Pod and remaining controller/REM teams; review Gorgos with TAGs
and Hatail with Spec-Ops rather than forcing living Peripheral pairs.

### Systematic checkpoint 142 — Go-Pod and Peacemaker Armbots

Reviewed twelve exact variants and corresponding archive occurrences.
Resolved all local attachment identifiers and modifiers, yielding one
Go-Pod configuration and two Peacemaker configurations differing in AVA.
Accepted a STR-based assault team comparison, distinguishing Go-Pod's
S7 aerial Vehicle, Jet Propulsion, Tech-recovery and mandatory Go-Bot
from Peacemaker's forward-deployed REM, Repeater, Remote Presence and
optional Auxbot or Minelayer Auxbot choices. Preserve both Go-Pod weapon
packages, all four Peacemaker choices and exact companion quantities.

Report: `local/research/catalog-comparisons/systematic-142-final.json`.
524 accepted and twelve rejected pairs; 329 applicable catalog endpoints.
1,024/1,699 items reviewed, including 103/738 Units.
No pending pair decisions, stale, missing or orphan decisions.

Next: reconcile remaining unreviewed controller groups and transition
into TAGs and vehicle pilots, including Gorgos and Seraphs.

### Systematic checkpoint 143 — Gorgos Squad and Seraphs

Reviewed both exact standard Army variants and all five TAG selections,
resolving local modifiers and attachment identifiers. Accepted a comparison
of heavy TAGs with optional Synchronized companions. Distinguish Gorgos's
living active and inactive Symbiont Armor profiles, optional Chaksa A or B,
and Seraph's STR-based TAG, mandatory Ancillary Crabbot and optional Auxbot.
Verify Synchronized and Ancillary deployment and coherency separately against
N5.3 file pages 106–107; do not treat inactive armor as a separate pilot.
Preserve weapon packages, component costs, selection totals and AVA.

Report: `local/research/catalog-comparisons/systematic-143-final.json`.
525 accepted and twelve rejected pairs; 329 applicable catalog endpoints.
1,026/1,699 items reviewed, including 105/738 Units.
No pending pair decisions, stale, missing or orphan decisions.

Next: continue TAGs with Ancillary REMs, alternative profiles and pilots,
then other distinct multi-profile Units.

### Systematic checkpoint 144 — Sphinx and Cutter

Reviewed five exact standard Army variants and occurrences, resolving all
local modifiers and attachment identifiers. Both Units normalize to two
configurations differing in AVA. Accepted a comparison of concealed
TAGs with Hidden Deployment, Camouflage and Mimetism (-6). Distinguish
Cutter's armor, MULTI Heavy Machine Gun and NCO/Lieutenant alternatives
from Sphinx's smaller silhouette, faster movement, Climbing Plus,
close-range armament and Tactical Awareness. Preserve the mandatory
Ancillary Crabbot and Scindron differences, exact selection costs,
order quantities and Army-specific AVA.

Report: `local/research/catalog-comparisons/systematic-144-final.json`.
526 accepted and twelve rejected pairs; 329 applicable catalog endpoints.
1,028/1,699 items reviewed, including 107/738 Units.
No pending pair decisions, stale, missing or orphan decisions.

Next: compare heavy and lighter fire-support TAGs, including Jotum
and Squalo Mk-II, preserving reinforcement-specific configurations.

### Systematic checkpoint 145 — Jotum and Squalo Mk-II

Reviewed six exact Army variants and occurrences, including the distinct
Code Capital reinforcement source. Reconciled local modifiers and the
mandatory Crabbot across all eight selections. Accepted a comparison of
heavy and lighter fire-support TAGs, distinguishing Jotum's armor,
critical immunity and Lieutenant alternative from Squalo's Combat
Instinct, cheaper weapon packages and NCO. Preserve the reinforcement
AP Spitfire substitutions, 60-point NCO, AVA 1 and three-point Crabbot
rather than conflating them with standard Squalo selections.

Report: `local/research/catalog-comparisons/systematic-145-final.json`.
527 accepted and twelve rejected pairs; 329 applicable catalog endpoints.
1,030/1,699 items reviewed, including 109/738 Units.
No pending pair decisions, stale, missing or orphan decisions.

Next: continue heavy fire-support TAGs and close-assault TAGs, including
remaining distinct Ancillary and pilot configurations.

### Systematic checkpoint 146 — heavy HRMC TAGs

Reviewed five exact Army variants and occurrences for Szalamandra,
Dragão and Zeta. Accepted Szalamandra/Dragão and Szalamandra/Zeta,
covering the functional group without redundant all-pairs comparisons.
Distinguish Tactical Awareness from NCO and Lieutenant alternatives,
armor and BTS, continuous damage immunity, guided ECM modifiers,
climbing and close-range secondary weapons. Preserve mandatory
Ancillary Robbybot, Crabbot and Zetbot costs, terrain and movement
skills, specialist status and Army-specific AVA.

Report: `local/research/catalog-comparisons/systematic-146-final.json`.
529 accepted and twelve rejected pairs; 329 applicable catalog endpoints.
1,033/1,699 items reviewed, including 112/738 Units.
No pending pair decisions, stale, missing or orphan decisions.

Next: compare Overdron and Xeodron Batroids and continue other TAG
fire-support and assault configurations.

### Systematic checkpoint 147 — Xeodron and Overdron Batroids

Reviewed three exact Army variants and occurrences, including the two
Overdron configurations differing in AVA. Accepted the assault versus
fire-support TAG comparison, preserving all six selectable packages,
Overdron's Albedo and two TinBot effects, Xeodron's ECM and Super-Jump,
and the distinct mandatory three-point Staldron profiles. Both supply
one Regular and one Tactical Awareness Order. Preserve the Xeodron
companion's Super-Jump separately from the Overdron companion.

Report: `local/research/catalog-comparisons/systematic-147-final.json`.
530 accepted and twelve rejected pairs; 329 applicable catalog endpoints.
1,035/1,699 items reviewed, including 114/738 Units.
No pending pair decisions, stale, missing or orphan decisions.

Next: continue mobile assault TAGs and other distinct TAG configurations.

### Systematic checkpoint 148 — O-Yoroi and Guijia

Reviewed six exact Army variants and occurrences, normalizing two AVA
configurations per Unit. Accepted the heavy Martial Arts L2 TAG
comparison, distinguishing Guijia's armor and Super-Jump from O-Yoroi's
higher CC, improved Dodge, Stealth, Minelayer and Crazykoala. Preserve
both standard and Lieutenant selections, differing Lieutenant SWC,
mandatory Ancillary Shàngdiào and Kobaruto costs, movement and skills.

Report: `local/research/catalog-comparisons/systematic-148-final.json`.
531 accepted and twelve rejected pairs; 329 applicable catalog endpoints.
1,037/1,699 items reviewed, including 116/738 Units.
No pending pair decisions, stale, missing or orphan decisions.

Next: continue mobile assault TAGs, including Blue Wolf and other
lighter or close-combat-oriented configurations.

### Systematic checkpoint 149 — Blue Wolf and Shakush

Reviewed six exact Army variants and occurrences, normalizing two Blue
Wolf AVA configurations and one Shakush configuration. Accepted the
light AP Spitfire assault TAG comparison, distinguishing Blue Wolf's
Berserk, extra Burst, movement, melee and Terrain (Total) from Shakush's
lower cost, Warhorse, defensive BS modifier and HMG alternative. Preserve
all three selections and the distinct two-point Ancillary Shàngdiào and
Jandab profiles, including BTS, WIP, Dodge and Terrain differences.

Report: `local/research/catalog-comparisons/systematic-149-final.json`.
532 accepted and twelve rejected pairs; 329 applicable catalog endpoints.
1,039/1,699 items reviewed, including 118/738 Units.
No pending pair decisions, stale, missing or orphan decisions.

Next: continue remaining lighter TAGs and mobile fire-support configurations,
including Tikbalang and Gecko where their roles justify comparisons.

### Systematic checkpoint 150 — Tikbalang and Clausewitz Uhlan

Reviewed five exact Army variants and occurrences, including the exclusive
Military Orders Montesa selection and distinct Tikbalang AVA configurations.
Accepted a mobile PanOceanian Mimetism TAG comparison, preserving all five
selectable packages, Tikbalang's climbing and terrain mobility, double-order
Lieutenant and Montesa melee alternative, and Uhlan's Camouflage, Surprise
Attack, Warhorse and option-specific BS Attack effects. Preserve distinct
three-point Crabbot profiles and their movement or Remote Presence skills.

Report: `local/research/catalog-comparisons/systematic-150-final.json`.
533 accepted and twelve rejected pairs; 329 applicable catalog endpoints.
1,041/1,699 items reviewed, including 120/738 Units.
No pending pair decisions, stale, missing or orphan decisions.

Next: continue lighter TAGs, including Gecko and related low-cost fire-support
or assault configurations; preserve distinct pilots and reinforcement variants.

### Systematic checkpoint 151 — Gecko and Gator

Reviewed all four exact Army variants and occurrences across Nomads and
Corregidor, and four distinct selectable packages. Accepted the light/heavy
Nomad TAG comparison: Gecko's 49–55-point S6 selections with BS Attack
(+1B), BS Attack (SR-2) and Zero-G terrain versus Gator's 73-point S7
MULTI HMG package with ARM 8, NCO, melee modifiers and AP Mine Dispenser.
Preserve distinct AVA, Gator's Corregidor-only Deepspace characteristic,
and Gecko's Zero-G Robbybot capability. Both include mandatory two-point
Ancillary Robbybots.

Report: `local/research/catalog-comparisons/systematic-151-final.json`.
534 accepted and twelve rejected pairs; 329 applicable catalog endpoints.
1,043/1,699 items reviewed, including 122/738 Units.
No pending pair decisions, stale, missing or orphan decisions.

Next: continue remaining TAG groups, including Lizard and Bultrak; consider
Triphammer separately because of its extensive exact variant inventory.

### Systematic checkpoint 152 — Lizard, Gator, Bultrak and Juggernaut

Reviewed four previously unreviewed exact Army variants and occurrences,
plus both previously reviewed Gator variants. Accepted Lizard/Gator as
heavy Nomad fire-support alternatives, preserving all three Bakunin and two
Vipera reinforcement selections, profile-level versus option-level Shock,
Repeater, NCO, melee and deployable differences. Accepted Bultrak/Juggernaut
as melee-capable Combined Army TAG alternatives, preserving both Morat
heavy-weapon selections and all three Next Wave selections, distinct command
roles, movement and resilience skills, and mandatory Rakdron/Staldron profiles.
Refreshed Gator's item review without changing the existing Gecko comparison.

Report: `local/research/catalog-comparisons/systematic-152-final.json`.
536 accepted and twelve rejected pairs; 329 applicable catalog endpoints.
1,046/1,699 items reviewed, including 125/738 Units.
No pending pair decisions, stale, missing or orphan decisions.

Next: continue remaining TAG configurations; investigate Triphammer as a
separate bounded variant-reconciliation batch.

### Systematic checkpoint 153 — Triphammer and Gecko

Reconciled all 53 exact Triphammer variants and occurrences across 46 archive
members (seven standard and 46 mercenary occurrences), including every local
Turtlemek reference and modifier. Normalized four selectable packages, with
AVA 2 in standard Qapu Khalqi and AVA 1 elsewhere. Accepted a budget TAG
comparison with Gecko, preserving Triphammer's Full Power and Battle-Ravaged
profiles, damage-triggered Transmutation (2), shared STR, four-point Turtlemek,
and Gecko's contrasting armour, BTS, ECM, weapon effects and two-point Robbybot.
Refreshed Gecko's item review without changing the existing Gator comparison.

Report: `local/research/catalog-comparisons/systematic-153-final.json`.
537 accepted and twelve rejected pairs; 329 applicable catalog endpoints.
1,047/1,699 items reviewed, including 126/738 Units.
No pending pair decisions, stale, missing or orphan decisions.

Next: investigate Anaconda, including its operator and Escape System, as a
separate bounded variant-reconciliation batch.

### Systematic checkpoint 154 — Anaconda and Triphammer

Reconciled four exact Anaconda variants and all 53 occurrences across 48
archive members (46 mercenary, five standard Army and two reinforcement
occurrences). Accepted comparison with Triphammer, preserving both 59-point
Anaconda selections, reinforcement-specific Escape System equipment and AP
CC Weapon, parent-profile Operator inclusion, AVA differences and the
Transmutation threshold, shared damage and Escape System effects. Reused
previously reconciled Triphammer evidence and refreshed its item review.

Report: `local/research/catalog-comparisons/systematic-154-final.json`.
538 accepted and twelve rejected pairs; 329 applicable catalog endpoints.
1,048/1,699 items reviewed, including 127/738 Units.
No pending pair decisions, stale, missing or orphan decisions.

Next: investigate Scarface and Cordelia, including package-level selection,
mandatory Engineer, Turtlemek and Army-specific variants.

### Systematic checkpoint 155 — Scarface and Cordelia and Triphammer

Reconciled all 46 exact Scarface and Cordelia variants and occurrences across
46 archive members (five standard and 41 mercenary occurrences). Accepted
comparison with Triphammer, preserving three selectable team packages,
non-selectable component options, Cordelia's mandatory Engineer component and
separate Regular Order, the shared four-point Ancillary Turtlemek, and
package-level costs. Reused previously reconciled Triphammer evidence and
refreshed its item review.

Report: `local/research/catalog-comparisons/systematic-155-final.json`.
539 accepted and twelve rejected pairs; 329 applicable catalog endpoints.
1,049/1,699 items reviewed, including 128/738 Units.
No pending pair decisions, stale, missing or orphan decisions.

Next: identify remaining TAG configurations and meaningful comparison groups.

### Systematic checkpoint 156 — Iguana and Anaconda

Reconciled both exact Iguana variants and occurrences in Corregidor and
Qapu Khalqi, including both selectable TAG packages and their matched
non-selectable Operator options. Accepted comparison with Anaconda,
preserving Escape System-3 versus Escape System-2, shared damage and order
continuity, profile-specific equipment and skills, and the reinforcement
Anaconda distinctions. Reused the 53 previously reconciled Anaconda
occurrences and refreshed its item review.

Report: `local/research/catalog-comparisons/systematic-156-final.json`.
540 accepted and twelve rejected pairs; 329 applicable catalog endpoints.
1,050/1,699 items reviewed, including 129/738 Units.
No pending pair decisions, stale, missing or orphan decisions.

Next: investigate Avatar and Marut as high-end BTS 9 TAG alternatives,
then continue remaining TAG configurations.

### Systematic checkpoint 157 — Avatar and Marut

Reconciled all three exact Avatar and Marut variants and occurrences, with
three selectable packages and mandatory Staldron/Karkata companions.
Accepted an elite BTS 9 TAG comparison, preserving Strategos L2 scope,
Lieutenant Order conversion, Avatar's additional Command Token and Mnemonica,
Marut's optional command selection, MSV2 and Remote Presence repair behavior,
and the distinct weapon packages, defensive attributes and Army availability.

Report: `local/research/catalog-comparisons/systematic-157-final.json`.
541 accepted and twelve rejected pairs; 329 applicable catalog endpoints.
1,052/1,699 items reviewed, including 131/738 Units.
No pending pair decisions, stale, missing or orphan decisions.

Next: investigate Maghariba Guard and Raicho as heavy ARM 8 TAG alternatives,
then continue remaining TAG configurations.

### Systematic checkpoint 158 — Maghariba Guard and Raicho

Reconciled all four exact Army variants and occurrences, with five distinct
selectable packages and mandatory Jandab/Rakdron companions. Accepted a heavy
ARM 8 TAG comparison, preserving Maghariba's Baggage, 360-degree Visor and
weapon alternatives, Raicho's Warhorse, Combat Instinct, Immunity (Critical)
and NCO selection, the distinction between generated and converted Orders,
and the different ancillary remote attributes and Army availability.

Report: `local/research/catalog-comparisons/systematic-158-final.json`.
542 accepted and twelve rejected pairs; 329 applicable catalog endpoints.
1,054/1,699 items reviewed, including 133/738 Units.
No pending pair decisions, stale, missing or orphan decisions.

Next: identify meaningful comparison groups among remaining unreviewed TAGs.

### Systematic checkpoint 159 — Agamemnon and Mechazoid

Reconciled all three exact Army variants and occurrences, six distinct
selectable packages and mandatory Karkata/Kobaruto companions. Accepted an
S6 melee-capable assault TAG comparison, preserving Agamemnon's Remote
Presence, Natural Born Warrior and BS Attack (Continuous Damage), and
Mechazoid's Martial Arts L2, extended Dodge, Climbing Plus, Combat Instinct
and Stealth. Preserved optional Lieutenant selections and Army availability.

Report: `local/research/catalog-comparisons/systematic-159-final.json`.
543 accepted and twelve rejected pairs; 329 applicable catalog endpoints.
1,056/1,699 items reviewed, including 135/738 Units.
No pending pair decisions, stale, missing or orphan decisions.

Next: continue remaining TAG configurations, including Stigmata, Lóngwáng,
Caskuda, Chernobog, Wreckers and Maximus (Optimate).

### Systematic checkpoint 160 — Chernobog and Triphammer

Reconciled both exact Chernobog variants and occurrences in Ariadna and
Kosmoflot, two selectable packages and mandatory Samodelkin companion.
Accepted comparison with Triphammer, preserving Transmutation (2), shared
damage, the distinct Battle-Ravaged profiles, local modifiers and availability.
Reused the 53 previously reconciled Triphammer occurrences and refreshed its
item review.

Report: `local/research/catalog-comparisons/systematic-160-final.json`.
544 accepted and twelve rejected pairs; 329 applicable catalog endpoints.
1,057/1,699 items reviewed, including 136/738 Units.
No pending pair decisions, stale, missing or orphan decisions.

Next: continue remaining TAG configurations, including Stigmata, Lóngwáng,
Caskuda, Wreckers and Maximus (Optimate).

### Systematic checkpoint 161 — Stigmata and Wreckers

Reconciled the sole Stigmata occurrence and both Wrecker variants and
occurrences, including selectable packages and all local modifiers. Accepted
comparison of similarly priced S6 Remote Presence TAGs: Stigmata's integrated
Hacker and upgraded Carbonite versus Wreckers' AP firepower, higher BTS,
Terrain (Total) and mandatory Ancillary Zetbot specialist. Preserved the
Army-specific AVA and local peripheral identities.

Rechecked checkpoint 153's Gecko evidence in Nomads and Corregidor against
the pinned archive. Both Unit and Robbybot pointers were correct; removed
unrelated +5 and AP modifier pointers and added the missing PH=11 pointer
in each member. The comparison description and review fingerprints remain
unchanged.

Report: `local/research/catalog-comparisons/systematic-161-final.json`.
545 accepted and twelve rejected pairs; 329 applicable catalog endpoints.
1,059/1,699 items reviewed, including 138/738 Units.
No pending pair decisions, stale, missing or orphan decisions.

Next: continue Lóngwáng, Caskuda and Maximus (Optimate).

### Systematic checkpoint 162 — Lóngwáng and Caskuda

Reconciled both Lóngwáng and all three Caskuda exact variants and five
occurrences, including selectable packages, local modifiers and mandatory
Ancillary specialist remotes. Accepted comparison of BS 14, ARM 7 assault
TAGs: Lóngwáng's control weapons, Biometric Visor and NCO option versus
Caskuda's airborne entry, enhanced shooting and Remote Presence. Preserved
Caskuda's separate lower-cost Reinforcement configuration without Combat Jump
and checked the Explosion variant against the selected N5.3 rules.

Report: `local/research/catalog-comparisons/systematic-162-final.json`.
546 accepted and twelve rejected pairs; 329 applicable catalog endpoints.
1,061/1,699 items reviewed, including 140/738 Units.
No pending pair decisions, stale, missing or orphan decisions.

Next: continue Maximus (Optimate) and related transformation TAGs.

### Systematic checkpoint 163 — Maximus Optimate and Iguana

Reconciled all three Maximus variants and six occurrences and reverified both
Iguana occurrences. Accepted comparison of Escape System-3 TAGs with retained
Operator weapon packages, shared damage, Eclipse and Possessed cancellation.
Preserved Maximus's standard Lieutenant, Neoterran Inspiring Leadership and
ANK Reinforcement Chain of Command options, including the distinct Reinforcement
Operator order records. Refreshed Iguana's item review without removing its
accepted Anaconda comparison.

Report: `local/research/catalog-comparisons/systematic-163-final.json`.
547 accepted and twelve rejected pairs; 329 applicable catalog endpoints.
1,062/1,699 items reviewed, including 141/738 Units.
No pending pair decisions, stale, missing or orphan decisions.

Next: compare the distinct Optimate Agent Maximus with Maximus Optimate.

### Systematic checkpoint 164 — Optimate Agent Maximus and Maximus Optimate

Reverified five Agent and six TAG occurrences. Accepted their direct
comparison, preserving the shared character restriction in standard rosters,
Agent survivability and synchronized Minimus versus Tinbot FTO packages,
TAG Escape System and included Operator, and Army-specific command choices.
The Agent is independently selectable, not the TAG's Operator profile.
Refreshed both existing item reviews while retaining the Dart and Iguana
comparisons. Neither item is newly counted as reviewed.

Report: `local/research/catalog-comparisons/systematic-164-final.json`.
548 accepted and twelve rejected pairs; 329 applicable catalog endpoints.
1,062/1,699 items reviewed, including 141/738 Units.
No pending pair decisions, stale, missing or orphan decisions.

Next: identify remaining unreviewed TAG configurations and continue the Unit audit.

### Systematic checkpoint 165 — TAG coverage closure, Kriza Boracs and Gamma

Queried the pinned publication Army database for distinct logical Units with
profile type 4 and matched all 38 resulting identities against the pinned
Unit index and existing item reviews. Initial TAG review coverage is 38/38;
the grouped discovery inventory alone identified only 34 of these Units.
The next cohort is the 21 logical Units with type 3, S5 profiles.

Reconciled both Kriza variants and one Gamma variant across three occurrences.
Accepted comparison of high-Burst S5 heavy infantry fire-support platforms:
Kriza's additional BS Attack modifier, Terrain and zero-SWC alternative
versus Gamma's armor, No Wound Incapacitation and Feuerbach options. Preserved
Lieutenant options, Orders, costs and Army-specific availability.

Report: `local/research/catalog-comparisons/systematic-165-final.json`.
549 accepted and twelve rejected pairs; 329 applicable catalog endpoints.
1,064/1,699 items reviewed, including 143/738 Units.
No pending pair decisions, stale, missing or orphan decisions.

Next: continue S5 heavy infantry fire support with Yān Huǒ and Azra'il.

### Systematic checkpoint 166 — Yān Huǒ and Azra'il

Reconciled two Yān Huǒ variants and three Azra'il variants across five
occurrences. Accepted S5 ARM 5 heavy infantry fire-support comparison:
Yān Huǒ's ARM immunity, morale skills and heavy active/reactive selections
versus Azra'il's lower-cost armor-piercing weapons, SR-1 and Continuous Damage.
Preserved FTO and Neurocinetics choices, the distinct Melek Reinforcement
loadouts, costs, Orders and Army-specific AVA.

Report: `local/research/catalog-comparisons/systematic-166-final.json`.
550 accepted and twelve rejected pairs; 329 applicable catalog endpoints.
1,066/1,699 items reviewed, including 145/738 Units.
No pending pair decisions, stale, missing or orphan decisions.

Next: continue S5 heavy infantry with Sogarat, Al Fasid and other relevant fire-support alternatives.

### Systematic checkpoint 167 — Al Fasid and Sogarat

Reconciled two Al Fasid variants and one Sogarat variant across four
occurrences. Accepted S5 heavy infantry fire-support comparison of Al Fasid's
mine deployment, reactive skills, Albedo and smoke-capable HMG package versus
Sogarat's armor, wound tolerance, armor-piercing weapons, Disco Baller and
command flexibility. Preserved all six Sogarat choices, NCO and Lieutenant
options, additional Command Token, local modifiers, costs, Orders and AVA.

Report: `local/research/catalog-comparisons/systematic-167-final.json`.
551 accepted and twelve rejected pairs; 329 applicable catalog endpoints.
1,068/1,699 items reviewed, including 147/738 Units.
No pending pair decisions, stale, missing or orphan decisions.

Next: continue S5 heavy infantry with Haetae and Silverstar Prime.

### Systematic checkpoint 168 — Haetae and Silverstar Prime

Reconciled two Haetae variants and one Silverstar Prime variant across four
occurrences. Accepted S5 BS 14 Tactical Awareness heavy infantry comparison:
Haetae's cheaper AP HMG and Guided Heavy Rocket Launcher choices versus
Silverstar Prime's MSV L1, BS Attack modifier, BTS 9, Heavy Riotstopper and
Lieutenant option. Preserved equivalent standard and Reinforcement Haetae
packages, weapon modifiers, costs, Orders and Army-specific AVA.

Report: `local/research/catalog-comparisons/systematic-168-final.json`.
552 accepted and twelve rejected pairs; 329 applicable catalog endpoints.
1,070/1,699 items reviewed, including 149/738 Units.
No pending pair decisions, stale, missing or orphan decisions.

Next: continue S5 heavy infantry with Blackjacks, Ratnik and relevant alternatives.

### Systematic checkpoint 169 — Blackjacks and Ratnik

Reconciled one Blackjack and two Ratnik variants across three Army occurrences.
Accepted their S5 Transmutation heavy infantry comparison, contrasting the
Blackjacks' lower-cost long-range support against Ratnik's Tactical Awareness,
initial armor, Dogged and assault-oriented weapon options. Preserved Battle
Ravaged profiles, modifiers, selectable loadouts, Orders and Army-specific AVA.
Reused the hash-verified Unit evidence index, confirmed both identities with a
pinned SQLite query and checked the exact archive occurrences and metadata.

Report: `local/research/catalog-comparisons/systematic-169-final.json`.
553 accepted and twelve rejected pairs; 329 applicable catalog endpoints.
1,072/1,699 items reviewed, including 151/738 Units.
No pending pair decisions, stale, missing or orphan decisions.

Next: continue the remaining S5 heavy infantry cohort.

### Systematic checkpoint 170 — Mówáng and Daiyōkai

Reconciled two Mówáng and three Daiyōkai variants across six Army occurrences.
Accepted their S5 assault heavy infantry comparison, contrasting Mówáng's
Mimetism, higher BTS and command flexibility with Daiyōkai's Martial Arts,
offensive saving-roll modifier and universal NCO. Preserved all seven selectable
packages, matching Hayabusa Reinforcement loadouts, Orders and Army-specific AVA.
Used the verified Unit index to select the cohort and read each relevant archive
member once for the exact source records and local modifier pointers.

Report: `local/research/catalog-comparisons/systematic-170-final.json`.
554 accepted and twelve rejected pairs; 329 applicable catalog endpoints.
1,074/1,699 items reviewed, including 153/738 Units.
No pending pair decisions, stale, missing or orphan decisions.

Next: continue S5 heavy infantry with Kaitok, Penitent Observants and relevant alternatives.

### Systematic checkpoint 171 — Kaitok and Penitent Observants

Reconciled the two exact Army occurrences and all six selectable loadouts.
Accepted their S5 heavy infantry comparison, contrasting Kaitok's inexpensive
assault and heavy-weapon packages, Dodge and saving-roll modifier with Penitent's
Mimetism, anti-hacking ECM, Continuous Damage and E/M alternatives. Preserved
common morale skills, option-specific modifiers, Orders and availability.

Report: `local/research/catalog-comparisons/systematic-171-final.json`.
555 accepted and twelve rejected pairs; 329 applicable catalog endpoints.
1,076/1,699 items reviewed, including 155/738 Units.
No pending pair decisions, stale, missing or orphan decisions.

Next: continue the remaining S5 heavy infantry cohort.

### Systematic checkpoint 172 — Bøyg Soldiers and the Charontids

Reconciled the two exact Army occurrences and all eight selectable loadouts.
Accepted their S5 BS 14, ECM and X Visor heavy infantry comparison, contrasting
Bøyg's lower-cost fire support, Burst and Albedo with the Charontids' wound
tolerance, WIP, advanced visor or Hacker packages and Lieutenant options.
Preserved local modifiers, weapon alternatives, Orders and availability.

Report: `local/research/catalog-comparisons/systematic-172-final.json`.
556 accepted and twelve rejected pairs; 329 applicable catalog endpoints.
1,078/1,699 items reviewed, including 157/738 Units.
No pending pair decisions, stale, missing or orphan decisions.

Next: continue the remaining S5 heavy infantry cohort, including AJAX, Kiel-Saan,
Knights of the Holy Sepulchre, Taskmasters and Sù-Jiàn.

### Systematic checkpoint 173 — remaining S5 heavy infantry

Reconciled seven Army occurrences and thirteen selectable loadouts across five
Units. Accepted AJAX versus Kiel-Saan for close-combat assault, Taskmasters
versus Holy Sepulchre for ranged and melee utility, and Sù-Jiàn versus Holy
Sepulchre for mobile assault and offensive modifiers. Preserved form changes,
Symbiont Armor, Fireteam and command options, Orders and source-local modifiers.
All 21 S5 heavy infantry Units identified in checkpoint 165 are now reviewed.

Report: `local/research/catalog-comparisons/systematic-173-final.json`.
559 accepted and twelve rejected pairs; 329 applicable catalog endpoints.
1,083/1,699 items reviewed, including 162/738 Units.
No pending pair decisions, stale, missing or orphan decisions.

Next: identify coherent S2 heavy infantry cohorts from the pinned Unit index.

### Systematic checkpoint 174 — Zúyǒng, Jujak and Wú Míng

The pinned Unit index identifies 132 logical Units with at least one S2 heavy
infantry profile, including mixed-profile and special-format entries. Selected
three previously unreviewed conventional Yu Jing heavy infantry Units and
reconciled eight Army occurrences. Accepted Zúyǒng versus Jujak for line and
specialist support, and Zúyǒng versus Wú Míng for assault alternatives. Preserved
all 29 selectable packages across distinct standard and Reinforcement loadout
sets, local modifiers, command and specialist options, Orders and availability.

Report: `local/research/catalog-comparisons/systematic-174-final.json`.
561 accepted and twelve rejected pairs; 329 applicable catalog endpoints.
1,086/1,699 items reviewed, including 165/738 Units.
No pending pair decisions, stale, missing or orphan decisions.

Next: conventional S2 heavy infantry including ORC Troops and Mobile Brigada.

### Systematic checkpoint 175 — ORC Troops and Mobile Brigada

Reconciled thirteen Army occurrences across nine exact variants. Accepted
ORC Troops versus Mobile Brigada for conventional S2 heavy infantry fire
support, preserving standard, Reinforcement and sectorial packages, local
modifiers, command and Hacker alternatives, Orders and availability. Recorded
the StarCo Hacker's duplicate CC Weapon source entry without treating it as
a separate weapon choice.

Report: `local/research/catalog-comparisons/systematic-175-verified.json`.
562 accepted and twelve rejected pairs; 329 applicable catalog endpoints.
1,088/1,699 items reviewed, including 167/738 Units.
No pending pair decisions, stale, missing or orphan decisions.

Next: conventional S2 heavy infantry, including Janissaries and Suryats.

### Systematic checkpoint 176 — Janissaries, Suryats and Shàng Jí

Reconciled eight Army occurrences across seven exact variants and twenty
selectable packages. Accepted Janissaries versus Suryats for religious heavy
infantry fire support and Suryats versus Shàng Jí for assault and Tactical
Awareness. Preserved AP immunity, attack modifiers, mobility, medical and
other specialist choices, Firewall and visor packages, Orders and availability.

Report: `local/research/catalog-comparisons/systematic-176-final.json`.
564 accepted and twelve rejected pairs; 329 applicable catalog endpoints.
1,091/1,699 items reviewed, including 170/738 Units.
No pending pair decisions, stale, missing or orphan decisions.

Next: conventional S2 heavy infantry and specialized high-BS alternatives.

### Systematic checkpoint 177 — Hsien, Aquila Guard and Asuras

Reconciled seven Army occurrences and exact variants. Accepted Hsien versus
Aquila Guard for high-BS visor-equipped heavy infantry, and Aquila Guard
versus Asuras for MSV3 and ECM. Preserved Reinforcement and sectorial command
availability, local modifiers, specialist packages, upgraded hacking, Orders
and wound tolerance.

Report: `local/research/catalog-comparisons/systematic-177-final.json`.
566 accepted and twelve rejected pairs; 329 applicable catalog endpoints.
1,094/1,699 items reviewed, including 173/738 Units.
No pending pair decisions, stale, missing or orphan decisions.

Next: continue specialized S2 heavy infantry; consider Griffin, Swiss Guard,
Hac Tao, Omega and other coherent groups after checking current coverage.

### Systematic checkpoint 178 — Swiss Guard, Hac Tao and Omega

Reconciled seven Army occurrences and exact variants. Accepted Swiss Guard
versus Hac Tao for concealed heavy infantry and Swiss Guard versus Omega for
Mimetism (-6) fire support. Preserved Reinforcement concealment differences,
White Banner-specific Hacker availability and SWC, missile modifiers, option-
specific Firewall, specialist and command alternatives, Orders and AVA.

Report: `local/research/catalog-comparisons/systematic-178-final.json`.
568 accepted and twelve rejected pairs; 329 applicable catalog endpoints.
1,097/1,699 items reviewed, including 176/738 Units.
No pending pair decisions, stale, missing or orphan decisions.

Next: continue specialized S2 heavy infantry; consider Griffin and other
coherent functional groups after checking current coverage.

### Systematic checkpoint 179 — Griffin Troops and Riot Grrls

Reconciled four exact Army occurrences and nine distinct selectable packages.
Accepted their S2 MSV1 heavy infantry comparison, contrasting Griffin's BS,
protection, Jump and long-range command/fire support with Riot Grrls' lower
cost, Dodge, offensive saving-roll modifier, Frenzy and specialist utility.
Used hash-pinned targeted selections of the latest ledger, normalized Unit
index, exact Army ZIP records and metadata, retaining source-local pointers.

Report: `local/research/catalog-comparisons/systematic-179-final.json`.
569 accepted and twelve rejected pairs; 329 applicable catalog endpoints.
1,099/1,699 items reviewed, including 178/738 Units.
No pending pair decisions, stale, missing or orphan decisions.

Next: continue specialized S2 heavy infantry, including suitable specialist
and assault cohorts after checking current coverage.

### Systematic checkpoint 180 — Hǎidào and Evaders

Reconciled five exact Army occurrences and eleven selectable packages.
Accepted their S2 NWI specialist heavy infantry comparison, contrasting
Hǎidào command, hacking and visor options with Evaders' climbing, Albedo,
Deactivator and engineering packages. Preserved shared resilience,
local modifiers, Orders and Army availability using hash-pinned evidence.

Report: `local/research/catalog-comparisons/systematic-180-final.json`.
570 accepted and twelve rejected pairs; 329 applicable catalog endpoints.
1,101/1,699 items reviewed, including 180/738 Units.
No pending pair decisions, stale, missing or orphan decisions.

Next: continue specialized S2 heavy infantry and assault cohorts; consider
Hortlak Janissaries, Bronzes and Knight of Justice where comparisons fit.

### Systematic checkpoint 181 — Knight of Justice and Team CRUX

Reconciled five exact Army occurrences and thirteen selectable packages
(with a sectorial SWC variant for Justice). Accepted their S2 elite knight
comparison, distinguishing Justice's higher BTS and command options from
CRUX's deployment flexibility, offensive modifiers and universal specialist
utility. Resolved the Armed Turret identity from each Army's local weapon
filter because its ID is absent from shared weapon metadata.

Report: `local/research/catalog-comparisons/systematic-181-final.json`.
571 accepted and twelve rejected pairs; 329 applicable catalog endpoints.
1,103/1,699 items reviewed, including 182/738 Units.
No pending pair decisions, stale, missing or orphan decisions.

Next: continue elite and specialized S2 heavy infantry, including related
knights, Bronzes and Hortlak Janissaries where comparisons fit.

### Systematic checkpoint 182 — Hospitaller, Santiago and Teutonic Knights

Reconciled six exact Army occurrences and nineteen selectable packages.
Accepted Hospitaller versus Santiago for specialist and command roles, and
Hospitaller versus Teutonic for conventional versus lower-cost Impetuous
assault infantry. Preserved local modifiers, deployment, medical and hacking
options, command Orders, cover limitations and Army availability.

Report: `local/research/catalog-comparisons/systematic-182-final.json`.
573 accepted and twelve rejected pairs; 329 applicable catalog endpoints.
1,106/1,699 items reviewed, including 185/738 Units.
No pending pair decisions, stale, missing or orphan decisions.

Next: continue specialized S2 heavy infantry, including Bronzes and Hortlak
Janissaries where meaningful comparisons fit.

### Systematic checkpoint 183 — Bronzes, Karakuri, Hortlaks and Mukhtars

Reconciled eight exact Army and Reinforcement occurrences and eighteen
selectable packages. Accepted Bronzes versus Karakuri for Enhanced Immunity
and durable specialist roles, and Hortlak Janissaries versus Mukhtars for
NWI and Mimetism across heavy and medium infantry in Ramah. Preserved
VITA/STR differences, deployment, command, recovery and local modifiers,
including Reinforcement Bronzes' Red Fury and Tactical Order differences.

Report: `local/research/catalog-comparisons/systematic-183-final.json`.
575 accepted and twelve rejected pairs; 329 applicable catalog endpoints.
1,110/1,699 items reviewed, including 189/738 Units.
No pending pair decisions, stale, missing or orphan decisions.

Next: continue specialized S2 infantry, including Hulang and Shikami
where meaningful comparisons fit.

### Systematic checkpoint 184 — Hulang and Shikami

Reconciled six exact Army and Reinforcement occurrences and eight
selectable variant packages. Accepted their Mimetism close-combat
specialist comparison, distinguishing Hulang's NWI, Berserk and Minelayer
options from Shikami's two VITA, stronger Martial Arts, vertical mobility
and Eclipse Grenades. Preserved Hayabusa deployment and weapon differences,
local modifiers, Orders and availability.

Report: `local/research/catalog-comparisons/systematic-184-final.json`.
576 accepted and twelve rejected pairs; 329 applicable catalog endpoints.
1,112/1,699 items reviewed, including 191/738 Units.
No pending pair decisions, stale, missing or orphan decisions.

Next: continue specialized S2 assault infantry, including Crane Agents and
Knights of Montesa where meaningful comparisons fit.

### Systematic checkpoint 185 — specialized S2 assault and concealed deployment

Reconciled eleven exact Army occurrences and thirty-five selectable
packages across six Units. Accepted Crane Agents versus Asawira for elite
melee and command roles, Domaru versus non-motorized Montesa for low-cost
assault roles, and DaoFei versus Ayyar for concealed-deployment specialists.
Compared all retrieved profile groups with the pinned normalized index;
all matched, and all referenced metadata identities and modifiers resolved.

Report: `local/research/catalog-comparisons/systematic-185-final.json`.
579 accepted and twelve rejected pairs; 329 applicable catalog endpoints.
1,118/1,699 items reviewed, including 197/738 Units.
No pending pair decisions, stale, missing or orphan decisions.

Next: continue six-to-ten-Unit checkpoints where source complexity permits;
consider remaining assault, deployment and specialist infantry cohorts.

### Systematic checkpoint 186 — assault officers and Transmutation infantry

Reconciled fifteen exact Army and Reinforcement occurrences and forty-nine
selectable variant packages across eight Units. Accepted Neko versus
Jizamurai, Yadu versus Shakti, Ectros versus Neema, and Sukeul versus
Sakiel. All retrieved profile groups matched the pinned normalized index;
all referenced metadata identities and local modifiers resolved. Preserved
alternate Transmutation profiles and sectorial command and cost differences.
Recorded duplicate AP Spitfire and MediKit entries in Deras Kaar without
inferring extra weapon or equipment capability.

Report: `local/research/catalog-comparisons/systematic-186-final.json`.
583 accepted and twelve rejected pairs; 329 applicable catalog endpoints.
1,126/1,699 items reviewed, including 205/738 Units.
No pending pair decisions, stale, missing or orphan decisions.

Next: continue six-to-ten-Unit checkpoints, prioritizing remaining mobile
assault infantry and functional specialist cohorts.

### Systematic checkpoint 187 — airborne, visor and assault specialists

Reconciled fifteen exact Army and Reinforcement occurrences and thirty-nine
selectable variant packages across eight Units. Accepted Bokhtar versus
Gao-Tarsos, Djanbazan versus Gao-Rael, Eudoros versus Hippolyta and Achilles
versus Patroclus. All retrieved profile groups matched the pinned normalized
index; all referenced metadata identities and local modifiers resolved.
Preserved alternate Transmutation profiles, deployment and Order
differences, Reinforcement restrictions and local Lieutenant SWC values.

Report: `local/research/catalog-comparisons/systematic-187-final.json`.
587 accepted and twelve rejected pairs; 329 applicable catalog endpoints.
1,134/1,699 items reviewed, including 213/738 Units.
No pending pair decisions, stale, missing or orphan decisions.

Next: continue six-to-ten-Unit checkpoints with remaining assault infantry
and specialist cohorts, including Caledonian and other related units.

### Systematic checkpoint 188 — Caledonian and Ariadnan assault infantry

Reconciled fourteen exact Army occurrences and thirty-one selectable
packages across eight Units. Accepted Wulvers versus Cadin, Greys versus
Mormaers, Cameronians versus Dog-Warriors and Scots Guards versus
Frontoviks. All retrieved profile groups matched the pinned normalized
index; all referenced metadata identities and local modifiers resolved.
Preserved Dog-Warrior Transmutation profiles, differing Order generation,
and the Scots Guards profile skill entry for MediKit (PH=14).

Report: `local/research/catalog-comparisons/systematic-188-final.json`.
591 accepted and twelve rejected pairs; 329 applicable catalog endpoints.
1,142/1,699 items reviewed, including 221/738 Units.
No pending pair decisions, stale, missing or orphan decisions.

Next: continue six-to-ten-Unit checkpoints with remaining Ariadnan
assault, command and specialist cohorts.

### Systematic checkpoint 189 — Ariadnan heavy infantry, infiltrators and warbands

Reconciled twenty exact Army occurrences and thirty-five distinct or
variant-specific selectable packages across eight Units. Accepted Minutemen
versus Veteran Kazaks, Volkolaks versus Unknown Ranger, SAS versus Uxia,
and 45th Highlanders versus Varangians. All retrieved profile groups matched
the pinned normalized index; all referenced metadata identities and local
modifiers resolved. Preserved regional visor and weapon alternatives,
MediKit profile modifiers and Regular/Irregular Order differences.

Report: `local/research/catalog-comparisons/systematic-189-final.json`.
595 accepted and twelve rejected pairs; 329 applicable catalog endpoints.
1,150/1,699 items reviewed, including 229/738 Units.
No pending pair decisions, stale, missing or orphan decisions.

Next: continue six-to-ten-Unit checkpoints with Ariadnan reconnaissance,
specialist and command cohorts.

### Systematic checkpoint 190 — Ariadnan reconnaissance and specialist infantry

Reconciled seventeen exact Army and Reinforcement occurrences and forty-nine
distinct or variant-specific selectable packages across eight Units. Accepted
Foxtrots versus Chasseurs, Scouts versus Hardcases, Briscards versus Moblots
and Marauders versus Zouaves. All retrieved profile groups matched the pinned
normalized index; all referenced metadata identities and local modifiers
resolved. Preserved Reinforcement deployment and specialist differences,
profile MediKit modifiers and local Lieutenant SWC values.

Report: `local/research/catalog-comparisons/systematic-190-final.json`.
599 accepted and twelve rejected pairs; 329 applicable catalog endpoints.
1,158/1,699 items reviewed, including 237/738 Units.
No pending pair decisions, stale, missing or orphan decisions.

Next: continue six-to-ten-Unit checkpoints with remaining Ariadnan
fire support, airborne and command cohorts.

### Systematic checkpoint 191 — Ariadnan airborne, fire support and command

Reconciled seventeen exact Army and Reinforcement occurrences and twenty-nine
distinct or variant-specific selectable packages across eight Units. Accepted
Airborne Rangers versus Para-Commandos, Spetsnaz versus Loup-Garous, Wallace
versus Pavel and Isobel versus Rosie. All retrieved profile groups matched
the pinned normalized index; all referenced metadata identities and local
modifiers resolved. Preserved Reinforcement deployment and cost differences,
Wallace's Non Specialist Chain of Command and sectorial Lieutenant access.

Report: `local/research/catalog-comparisons/systematic-191-final.json`.
603 accepted and twelve rejected pairs; 329 applicable catalog endpoints.
1,166/1,699 items reviewed, including 245/738 Units.
No pending pair decisions, stale, missing or orphan decisions.

Next: continue six-to-ten-Unit checkpoints with Ariadnan line infantry,
support and remaining functional cohorts.

### Systematic checkpoint 192 — Ariadnan line infantry, doctors and motorcycles

Reconciled twenty-five exact Army and Reinforcement occurrences and forty-three
distinct selectable packages across eight Units. Accepted Line Kazaks versus
Grunts, Volunteers versus Metros, foot versus motorized 112, and Desperadoes
versus Dynamos. All retrieved profile groups matched the pinned normalized
index. Commlink was absent from shared metadata and resolved consistently
from five Army-local skill filters; all other referenced identities and
modifiers resolved. Preserved Reinforcement pistol and Order differences.

Report: `local/research/catalog-comparisons/systematic-192-final.json`.
607 accepted and twelve rejected pairs; 329 applicable catalog endpoints.
1,174/1,699 items reviewed, including 253/738 Units.
No pending pair decisions, stale, missing or orphan decisions.

Next: continue six-to-ten-Unit checkpoints with remaining Ariadnan support
and specialist cohorts, then other coherent infantry groups.

### Systematic checkpoint 193 — engineers, doctors and concealed command infantry

Reconciled twenty-eight exact Army occurrences and twenty-five distinct
selectable packages across eight Units. Accepted Dozers versus Najjarun,
Mekhaniks versus Irmandinhos, Tankhunters versus Vassily and Kazak Doktor
versus Zhanshi Yisheng. All retrieved profile groups matched the pinned
normalized index. Armed Turret (Rifle), absent from shared metadata, resolved
consistently through Army-local weapon filters. All other referenced identities
and modifiers resolved.

Report: `local/research/catalog-comparisons/systematic-193-final.json`.
611 accepted and twelve rejected pairs; 329 applicable catalog endpoints.
1,182/1,699 items reviewed, including 261/738 Units.
No pending pair decisions, stale, missing or orphan decisions.

Next: continue remaining Ariadnan specialist and character cohorts;
handle widely replicated mercenary records in bounded evidence batches.

### Systematic checkpoint 194 — Ariadnan assault teams and regular doctors

Reconciled twenty-one exact Army and Reinforcement occurrences across six
Units. Accepted Van Zant versus Equipe Mirage-5, Antipode Assault Pack versus
Polaris Team, and Trauma-Docs versus Daktaris. All selected profile groups
matched the pinned normalized index. Preserved standard versus Reinforcement
deployment and Order differences, controlled versus bundled creatures, Alpha
and Beta loadouts, Army-local Peripheral references and doctor attributes.
Shared skill, equipment and weapon identities and relevant local modifiers
resolved. Deferred McMurrough (forty-six occurrences), Highlander Caterans,
Wardrivers and Monstruckers for dedicated bounded evidence batches.

Report: `local/research/catalog-comparisons/systematic-194-final.json`.
614 accepted and twelve rejected pairs; 329 applicable catalog endpoints.
1,188/1,699 items reviewed, including 267/738 Units.
No pending pair decisions, stale, missing or orphan decisions.

Next: continue remaining Ariadnan characters and specialist cohorts,
including Brigadier Bruant; address high-fan-out records separately.

### Systematic checkpoint 195 — command characters, assault characters and territorial infantry

Reconciled twenty-two exact Army and Reinforcement occurrences across six
Units. Accepted Brigadier Bruant versus Colonel Voronin, Denma Connolly
versus Ioann Bann, and Barsuks versus Konduktors. All selected profile groups
matched the pinned normalized index. Preserved additional Lieutenant Order
versus Command Token, Reinforcement NCO, STR versus transmuting VITA,
Impetuous Skill versus listed Orders, deployment options and AVA differences.
All referenced shared identities and source-local modifiers resolved.

Report: `local/research/catalog-comparisons/systematic-195-final.json`.
617 accepted and twelve rejected pairs; 329 applicable catalog endpoints.
1,194/1,699 items reviewed, including 273/738 Units.
No pending pair decisions, stale, missing or orphan decisions.

Next: continue remaining Ariadnan specialist and assault cohorts; consider
Apaches, Kibervolk Patrol and other suitable pending counterparts.

### Systematic checkpoint 196 — assault groups and Intel variants

Reconciled twenty-one exact Army and Reinforcement occurrences across six
Units. Accepted Apaches versus Daturazi, Kibervolk Patrol versus Kuang Shi,
and Intel Spec-Ops versus Ariadna Team-Ops. An initial Intel payload mismatch
was caused by a fixed retrieval field projection omitting `spectables`;
projecting the actual normalized payload keys reconciled the full profiles
and upgrade tables without changing the index. Preserve composition, Order,
deployment, Reinforcement and selectable versus disabled Specbot differences.
Resolved shared identities, local modifiers and Army-local Armed Turret (Rifle).

Report: `local/research/catalog-comparisons/systematic-196-final.json`.
620 accepted and twelve rejected pairs; 329 applicable catalog endpoints.
1,200/1,699 items reviewed, including 279/738 Units.
No pending pair decisions, stale, missing or orphan decisions.

Next: continue remaining Ariadnan specialist and assault cohorts and
functionally related Units from other factions; bound high-fan-out retrieval.

### Systematic checkpoint 197 — TAG support pilots and motorcycles

Reconciled twenty-one exact Army occurrences across eight Units. Accepted
Mekhamobilya versus SayiQ, Qishi versus Taguraida, Faredak versus TAG-Treiber,
and Mavericks versus Kum. Preserved TAGCom modifier differences, chassis-specific
availability, technical equipment, specialist and hacking choices, and
Regular versus Irregular motorcycle Order economy. Complete normalized payload
projections matched all selected source occurrences; all referenced shared
identities and source-local modifiers resolved.

Report: `local/research/catalog-comparisons/systematic-197-final.json`.
624 accepted and twelve rejected pairs; 329 applicable catalog endpoints.
1,208/1,699 items reviewed, including 287/738 Units.
No pending pair decisions, stale, missing or orphan decisions.

Next: continue remaining Ariadnan specialist and assault cohorts and
functionally related Units from other factions; bound high-fan-out retrieval.

### Systematic checkpoint 198 — basic infantry and low-cost warbands

Reconciled twenty-four exact Army occurrences across eight Units. Accepted
Gakis versus Pretas, Shaolin versus Morlocks, Alguaciles versus Moderators,
and Fusiliers versus Zhanshi. Preserved Order economy, martial arts, smoke
and direct-template loadouts, characteristic and specialist differences,
sectorial AVA, Commlink availability and the Corregidor-specific Gatta options.
Complete payloads matched the pinned source; all referenced shared identities,
Army-local Commlink identities and modifiers resolved.

Report: `local/research/catalog-comparisons/systematic-198-final.json`.
628 accepted and twelve rejected pairs; 329 applicable catalog endpoints.
1,216/1,699 items reviewed, including 295/738 Units.
No pending pair decisions, stale, missing or orphan decisions.

Next: continue comparable pending infantry and specialist cohorts; handle
high-fan-out mercenaries in separately bounded batches.

### Systematic checkpoint 199 — terrain infantry, airborne troops and skirmishers

Reconciled eighteen exact Army occurrences across eight Units. Accepted
Acontecimento Regulars versus Fennec Fusiliers, Ragiks versus Hellcats,
Jaguars versus Ghazi Muttawi'ah, and Bandits versus Hunzakuts. Preserved
terrain, airborne modifiers, specialist packages, Order economy, smoke
and control weapons, and Infiltration differences. The Starco Hellcat
basic loadout repeats Pistol and CC Weapon entries in the source;
no additional capability was inferred. All referenced identities,
Army-local Commlink identities and modifiers resolved.

Report: `local/research/catalog-comparisons/systematic-199-final.json`.
632 accepted and twelve rejected pairs; 329 applicable catalog endpoints.
1,224/1,699 items reviewed, including 303/738 Units.
No pending pair decisions, stale, missing or orphan decisions.

Next: continue comparable pending infantry and specialist cohorts; handle
high-fan-out mercenaries in separately bounded batches.

### Systematic checkpoint 200 — command, hacking and ambush specialists

Reconciled twenty-two exact Army and Reinforcement occurrences across eight
Units. Accepted Ghulam versus Hafza, Barids versus Interventors, Al Hawwa
versus Farzans, and Hecklers versus Nadhir. Preserved command modifiers,
hacking devices and upgrades, infiltration and reinforcement distinctions,
one-use Camouflage versus Hidden Deployment, and specialist loadouts.
All referenced shared identities, local Commlink identities and modifiers
resolved against the pinned source.

Report: `local/research/catalog-comparisons/systematic-200-final.json`.
636 accepted and twelve rejected pairs; 329 applicable catalog endpoints.
1,232/1,699 items reviewed, including 311/738 Units.
No pending pair decisions, stale, missing or orphan decisions.

Next: continue comparable pending infantry and specialist cohorts; handle
high-fan-out mercenaries in separately bounded batches.

### Systematic checkpoint 201 — technical, medical and fire-support specialists

Reconciled eighteen exact Army and Reinforcement occurrences across eight
Units. Accepted Clockmakers versus Mech-Engineers, Hakims versus Tomcats,
Lasiqs versus Govads, and Muyibs versus Wildcats. Preserved GizmoKit
modifiers, Army-local Armed Turret identities, included Servant groups,
Reinforcement deployment differences, precision weapons, and additional
Order and specialist options. Attached Servants were resolved through
the explicit included profile-group options, not top-level Unit IDs.

Report: `local/research/catalog-comparisons/systematic-201-final.json`.
640 accepted and twelve rejected pairs; 329 applicable catalog endpoints.
1,240/1,699 items reviewed, including 319/738 Units.
No pending pair decisions, stale, missing or orphan decisions.

Next: continue comparable pending infantry and specialist cohorts; handle
high-fan-out mercenaries in separately bounded batches.

### Systematic checkpoint 202 — fire support, engineers and infiltration

Reconciled fourteen exact Army and Reinforcement occurrences across eight
Units. Accepted Grenzers versus Sin-Eaters, Prowlers versus Shujae,
Kurgats versus Kumotail, and Zeros versus Morans. Preserved Neurocinetics
and detection distinctions, advanced deployment and Reinforcement
Tactical Awareness, assault versus dual-role medical engineering,
and the Moran Camouflage/Repeater alternatives. All shared identities
and source-local modifiers resolved against the pinned source.

Report: `local/research/catalog-comparisons/systematic-202-final.json`.
644 accepted and twelve rejected pairs; 329 applicable catalog endpoints.
1,248/1,699 items reviewed, including 327/738 Units.
No pending pair decisions, stale, missing or orphan decisions.

Next: continue comparable pending infantry and specialist cohorts; handle
high-fan-out mercenaries in separately bounded batches.

### Systematic checkpoint 203 — concealed skirmishers, Reverends and desert infantry

Reconciled fourteen exact Army and Reinforcement occurrences across eight
Units. Accepted Spektrs versus Nagas, Reverend Custodiers versus Healers,
Reverend Cenobites versus Moiras, and Daylami versus Naffatun. Preserved
standard versus Reinforcement concealment, hacker versus medical roles,
durable assault versus ranged and command support, and source-specific
Regular/Irregular Orders. All shared identities and source-local modifiers
resolved against the pinned source.

Report: `local/research/catalog-comparisons/systematic-203-final.json`.
648 accepted and twelve rejected pairs; 329 applicable catalog endpoints.
1,256/1,699 items reviewed, including 335/738 Units.
No pending pair decisions, stale, missing or orphan decisions.

Next: continue comparable pending infantry and specialist cohorts; handle
high-fan-out mercenaries in separately bounded batches.

### Systematic checkpoint 204 — airborne specialists, impersonators, engineers and assault

Reconciled sixteen exact Army and Reinforcement occurrences across eight
Units. Accepted Delta versus Nahab, Speculo Killers versus Hassassin Fiday,
LAMBDA versus Kosuil, and Extreme Zellenkrieger versus Korsan. Preserved
the attached Yudbot-B, distinct Impersonation weapon and recovery packages,
active/inactive Symbiont Armor and Reinforcement Minelayer distinctions,
and source-specific Order and close-assault choices. All referenced shared
identities and source-local modifiers resolved against the pinned source.

Report: `local/research/catalog-comparisons/systematic-204-final.json`.
652 accepted and twelve rejected pairs; 329 applicable catalog endpoints.
1,264/1,699 items reviewed, including 343/738 Units.
No pending pair decisions, stale, missing or orphan decisions.

Next: continue comparable pending infantry and specialist cohorts; handle
high-fan-out mercenaries in separately bounded batches.

### Systematic checkpoint 205 — combat doctors, command, mobile specialists and Counterintelligence

Reconciled twelve exact Army and Reinforcement occurrences across eight
Units. Accepted Machaon versus Mother Healer Agatha Wabara, Kosmosoldat
versus Kornak, EXOs versus Kotail, and Yara Haddad versus Taagma.
Preserved Doctor modifiers, distinct Lieutenant Order packages,
Army-local Exrah identity, active/inactive Symbiont Armor, source-specific
Chain of Command and Strategic Deployment options. All referenced shared
identities and source-local modifiers resolved against the pinned source.

Report: `local/research/catalog-comparisons/systematic-205-final.json`.
656 accepted and twelve rejected pairs; 329 applicable catalog endpoints.
1,272/1,699 items reviewed, including 351/738 Units.
No pending pair decisions, stale, missing or orphan decisions.

Next: continue comparable pending infantry and specialist cohorts; handle
high-fan-out mercenaries in separately bounded batches.

### Systematic checkpoint 206 — infiltrating assault, engineers, airborne troops and Hassassin characters

Reconciled twelve exact Army occurrences across eight Units. Accepted
Andromeda versus Malignos, Trisha N33 versus Carlota Kowalsky, Crusader
Brethren versus Akalis, and Hassassin Husam Yasbir versus Hussein Al-Djabel.
Preserved Infiltration modifiers, Malignos Dazer equipment, Moriarty's
attached Servant and disabled standalone option, Jet Propulsion and
Yasbir's separate Holomask and Parachutist/Decoy loadouts. All referenced
skill, equipment, weapon identities and source-local modifiers resolved.

Report: `local/research/catalog-comparisons/systematic-206-final.json`.
660 accepted and twelve rejected pairs; 329 applicable catalog endpoints.
1,280/1,699 items reviewed, including 359/738 Units.
No pending pair decisions, stale, missing or orphan decisions.

Next: continue comparable pending infantry and specialist cohorts; handle
high-fan-out mercenaries in separately bounded batches.

### Systematic checkpoint 207 — assault characters, command, motorcycles and MSV L2 infantry

Reconciled fourteen exact Army occurrences across eight Units. Accepted
Cassandra Kusanagi versus Mendoza, De Fersen versus Knight Commander,
Penthesilea versus Motorized Knights of Montesa, and Nisses versus Agema
Marksmen. Preserved distinct Lieutenant Orders and SWC, modified Trinity,
Mendoza's forward-deployed and FTO alternatives, motorcycle Order packages,
and option-specific Agema concealment. All referenced skill, equipment,
weapon identities and source-local modifiers resolved.

Report: `local/research/catalog-comparisons/systematic-207-final.json`.
664 accepted and twelve rejected pairs; 329 applicable catalog endpoints.
1,288/1,699 items reviewed, including 367/738 Units.
No pending pair decisions, stale, missing or orphan decisions.

Next: continue comparable pending infantry and specialist cohorts; handle
high-fan-out mercenaries in separately bounded batches.

### Systematic checkpoint 208 — JSA concealed troops, command support and close assault

Reconciled twenty-two exact Army and Reinforcement occurrences across
eight Units. Accepted Ninjas versus Oniwaban, Ryuken Unit-9 versus Raiden
Seibutai, Keisotsu versus Kempeitai, and Kyojin Killers versus Myrmidons.
Preserved the Hayabusa Reinforcement Ninja's separate deployment and
loadouts, source-specific sniper availability, Commlink (+1) identity and
Ikari exception, option-level deployment packages and distinct Order types.

Report: `local/research/catalog-comparisons/systematic-208-final.json`.
668 accepted and twelve rejected pairs; 329 applicable catalog endpoints.
1,296/1,699 items reviewed, including 375/738 Units.
No pending pair decisions, stale, missing or orphan decisions.

Next: continue comparable pending infantry and specialist cohorts; handle
high-fan-out mercenaries in separately bounded batches.

### Systematic checkpoint 209 — ALEPH infantry, technical and deployment specialists

Reconciled twenty exact Army and Reinforcement occurrences across eight
Units. Accepted Hoplites versus Thorakitai, Sophotects versus Dactyls,
Apsaras versus Danavas Hackers, and Ekdromoi versus Dasyus. Preserved
standard and ANK Program variants, Steel Phalanx-specific loadouts,
Apsara SWC differences, local Commlink and two Armed Turret identities,
and the duplicate AP Submachine Gun entry in the Reinforcement Dasyu source.

Report: `local/research/catalog-comparisons/systematic-209-final.json`.
672 accepted and twelve rejected pairs; 329 applicable catalog endpoints.
1,304/1,699 items reviewed, including 383/738 Units.
No pending pair decisions, stale, missing or orphan decisions.

Next: continue comparable pending infantry and specialist cohorts; handle
high-fan-out mercenaries in separately bounded batches.

### Systematic checkpoint 210 — Yu Jing infantry, reconnaissance, airborne and command support

Reconciled eighteen exact Army occurrences across eight Units. Accepted
Celestial Guard versus Zhanying Imperial Agents, Zhencha versus Guilang,
Liu Xing versus Tiger Soldiers, and Sun Tze versus Shukra Consultants.
Preserved local Commlink, separate Combat Jump modifiers, distinct
Lieutenant Order and Command Token options, Operations-specific Strategos
L1 Lieutenant, and the duplicate Pistol entry in the Guilang source.

Report: `local/research/catalog-comparisons/systematic-210-final.json`.
676 accepted and twelve rejected pairs; 329 applicable catalog endpoints.
1,312/1,699 items reviewed, including 391/738 Units.
No pending pair decisions, stale, missing or orphan decisions.

Next: continue comparable pending infantry and specialist cohorts; handle
high-fan-out mercenaries in separately bounded batches.

### Systematic checkpoint 211 — order beacons, motorcycles and mobile melee specialists

Reconciled eleven exact Army occurrences across six Units. Accepted Ímetron
versus Netrods, Aragoto versus Kuroshi Rider, and Hatamoto versus Jing Qo.
Preserved Army-specific AVA, mandatory deployment-phase Combat Jump, separate
Dodge modifiers, NCO and Lieutenant alternatives, and the Army-local Plasma
Carbine identity (shared metadata ID 111 also names Deployable Repeater).

Report: `local/research/catalog-comparisons/systematic-211-final.json`.
679 accepted and twelve rejected pairs; 329 applicable catalog endpoints.
1,318/1,699 items reviewed, including 397/738 Units.
No pending pair decisions, stale, missing or orphan decisions.

Next: continue comparable pending Units; bound high-fan-out mercenary cohorts
separately.

### Systematic checkpoint 212 — faction-specific Infinity Spec-Ops

Reconciled twenty-three exact Army occurrences across eight Units. Accepted
Hatail versus Husam, Blur versus Shasvastii Corax, Kaizoku versus Guǐ Fēng,
and Ŝtormo versus Rumbler. Preserved Initial and enhanced profile distinctions,
Hatail's two upgraded Symbiont Armour profiles (both list VITA 3), option-specific
medical, melee and ranged modifiers, and distinct synchronized companion profiles
and loadouts. Rumbler's GizmoKit option lacks D-Charges in the source.

Report: `local/research/catalog-comparisons/systematic-212-final.json`.
683 accepted and twelve rejected pairs; 329 applicable catalog endpoints.
1,326/1,699 items reviewed, including 405/738 Units.
No pending pair decisions, stale, missing or orphan decisions.

Next: review additional comparable pending Units, including remaining Spec-Ops
and Team-Ops cohorts where useful.

### Systematic checkpoint 213 — remaining Spec-Ops and associated Team-Ops

Reconciled twenty-six exact Army occurrences across eight Units. Accepted
Chandra versus ALEPH Team-Ops, Indigo versus Confessor, Treitak versus Nexus-7,
and Vortex versus Nomads Team-Ops. Preserved distinct Team-Ops profile groups
and Regular Order companion options, Indigo's PanOceania-specific Irregular
Hacker and source-listed S0 Blueberry, Chandra's enhanced CC 11, Confessor's
separate Dodge modifiers and the absence of a Peripheral skill entry for Asklad.

Report: `local/research/catalog-comparisons/systematic-213-final.json`.
687 accepted and twelve rejected pairs; 329 applicable catalog endpoints.
1,334/1,699 items reviewed, including 413/738 Units.
No pending pair decisions, stale, missing or orphan decisions.

Next: continue comparable pending Team-Ops cohorts.

### Systematic checkpoint 214 — remaining Team-Ops

Reconciled thirty-two exact Army occurrences across twelve Units. Accepted
Indigo versus Confessor, Combined Army versus Morat, Shasvastii versus Next Wave,
JSA versus Yu Jing, Tohaa versus Haqqislam, and NA2 versus O-12 Team-Ops.
Preserved separate light, heavy and support profiles, Hatail's active/inactive
Symbiont Armour profiles, Confessor's missing heavy Hacker melee PS modifier,
and empty Order lists for Morat Asklad Forward Observer and O-12 light Hacker.

Report: `local/research/catalog-comparisons/systematic-214-final.json`.
693 accepted and twelve rejected pairs; 329 applicable catalog endpoints.
1,346/1,699 items reviewed, including 425/738 Units.
No pending pair decisions, stale, missing or orphan decisions.

Next: continue remaining comparable Unit cohorts.

### Systematic checkpoint 215 — assault, engineering and NCO infantry

Reconciled seventeen exact Army occurrences across eight Units. Accepted
Zuleyka versus Zamira Nazarova, Military Order Curators versus Med-Tech Obsidon
Medchanoid, Hwarang Corps versus Sulsa Warriors, and Stingers versus Fireflies.
Preserved standard/reinforcement distinctions, sectorial AVA and Cyberplug SWC,
and resolved Army-local Armed Turret identifiers 209 and 215 absent from shared
metadata using exact source-local weapon filter pointers.

Report: `local/research/catalog-comparisons/systematic-215-final.json`.
697 accepted and twelve rejected pairs; 329 applicable catalog endpoints.
1,354/1,699 items reviewed, including 433/738 Units.
No pending pair decisions, stale, missing or orphan decisions.

Next: continue remaining comparable Unit cohorts.

### Systematic checkpoint 216 — visor-equipped and line infantry

Reconciled twelve exact Army occurrences across six Units. Accepted Yaogat
versus Bào, Senku versus Kappa, and Morat Vanguard versus Securitate.
Preserved sectorial AVA, Lieutenant SWC, available loadout differences and
option-specific Commlink modifiers. Resolved Commlink identity 260 through
nine exact Army-local skill filters because shared metadata omits it.

Report: `local/research/catalog-comparisons/systematic-216-final.json`.
700 accepted and twelve rejected pairs; 329 applicable catalog endpoints.
1,360/1,699 items reviewed, including 439/738 Units.
No pending pair decisions, stale, missing or orphan decisions.

Next: continue remaining comparable Unit cohorts.

### Systematic checkpoint 217 — heavy, security, climbing and command infantry

Reconciled fifteen exact Army occurrences across eight Units. Accepted Silverstar
versus Hetkari, Blockers versus Bluecoats, Nyoka versus Epsilon, and Taqeul
versus Alpha. Preserved standard/reinforcement security loadouts, sectorial AVA,
Tactical Awareness and separate Lieutenant command-resource options.

Report: `local/research/catalog-comparisons/systematic-217-final.json`.
704 accepted and twelve rejected pairs; 329 applicable catalog endpoints.
1,368/1,699 items reviewed, including 447/738 Units.
No pending pair decisions, stale, missing or orphan decisions.

Next: continue remaining comparable Unit cohorts.

### Systematic checkpoint 218 — Tohaa support, ambush and assault infantry

Reconciled six exact Army occurrences across six Units. Accepted Kriigel versus
Kaeltar, Clipsos versus Nikoul, and Diablos versus Makaul. Preserved distinct
SymbioMate/SymbioBomb and Pheroware options, ambush deployment and profile
differences, and Regular versus Irregular Impetuous Orders. Resolved
SymbioBomb identity 144 through the Tohaa-local weapon filter.

Report: `local/research/catalog-comparisons/systematic-218-final.json`.
707 accepted and twelve rejected pairs; 329 applicable catalog endpoints.
1,374/1,699 items reviewed, including 453/738 Units.
No pending pair decisions, stale, missing or orphan decisions.

Next: continue remaining comparable Unit cohorts.

### Systematic checkpoint 219 — Umbra and Protheion specialists

Reconciled eight exact Army occurrences across four Units. Accepted Umbra
Samaritans versus Legates, and Caliban versus Nourkias. Preserved standard
and reinforcement Legate profiles, Order generation, sectorial specialist and
Lieutenant options, and Nourkias's two hacking upgrades and weapon ordering.

Report: `local/research/catalog-comparisons/systematic-219-final.json`.
709 accepted and twelve rejected pairs; 329 applicable catalog endpoints.
1,378/1,699 items reviewed, including 457/738 Units.
No pending pair decisions, stale, missing or orphan decisions.

Next: continue remaining comparable Unit cohorts.

### Systematic checkpoint 220 — airborne assault and forward reconnaissance

Reconciled eight exact Army occurrences across four Units. Accepted Banshees
versus Kirpal Singh and Nøkken versus Croc Men. Preserved Jet Propulsion,
sectorial AVA, command and hacking loadouts, and concealed versus forward
deployment. Deferred Tarkshya for a more appropriate comparison cohort.

Report: `local/research/catalog-comparisons/systematic-220-final.json`.
711 accepted and twelve rejected pairs; 329 applicable catalog endpoints.
1,382/1,699 items reviewed, including 461/738 Units.
No pending pair decisions, stale, missing or orphan decisions.

Next: continue remaining comparable Unit cohorts.

### Systematic checkpoint 221 — Ramah elite infantry

Reconciled five exact Army occurrences across three Units. Accepted Khawarijs
versus Zhayedan and Khawarijs versus Namurr, preserving distinct mobility,
resilience, ranged modifiers, medical, command and Tactical Awareness options.
Retained the source-specific Khawarij skill ordering. Deferred Father Lucien
Sforza for dedicated high-fan-out reconciliation (48 occurrences).

Report: `local/research/catalog-comparisons/systematic-221-final.json`.
713 accepted and twelve rejected pairs; 329 applicable catalog endpoints.
1,385/1,699 items reviewed, including 464/738 Units.
No pending pair decisions, stale, missing or orphan decisions.

Next: continue remaining comparable Unit cohorts.

### Systematic checkpoint 222 — sniper specialization and forward skirmishers

Reconciled eight exact Army occurrences across four Units. Accepted Atalanta
versus Agêma Marksmen and Zerat versus Nightshades. Preserved distinct concealed
and reactive sniper options, infiltration versus forward deployment, melee
and specialist packages, and reinforcement-specific Nightshade restrictions.
Updated the previously reviewed Agêma item fingerprint to include both pairs.

Report: `local/research/catalog-comparisons/systematic-222-final.json`.
715 accepted and twelve rejected pairs; 329 applicable catalog endpoints.
1,388/1,699 items reviewed, including 467/738 Units.
No pending pair decisions, stale, missing or orphan decisions.

Next: continue remaining comparable Unit cohorts.

### Systematic checkpoint 223 — character infantry and sniper specialization

Reconciled eight exact Army occurrences across six Units. Accepted Alkê versus
Thorakitai, Konstantinos versus Order Sergeants and Teucer versus Atalanta.
Preserved command, specialist, concealed deployment, Auxbot and reactive
fire-support distinctions; resolved the Steel Phalanx Commlink locally.
Updated three previously reviewed endpoint fingerprints. Monstruckers have
53 source occurrences and remain pending for dedicated reconciliation.

Report: `local/research/catalog-comparisons/systematic-223-final.json`.
718 accepted and twelve rejected pairs; 329 applicable catalog endpoints.
1,391/1,699 items reviewed, including 470/738 Units.
No pending pair decisions, stale, missing or orphan decisions.

Next: continue remaining comparable Unit cohorts.

### Systematic checkpoint 224 — high-fan-out Engineer field support

Reconciled 59 exact Army occurrences across 48 members: six Machinists and
53 Monstruckers (five standard, 46 mercenary and two reinforcement). Accepted
Machinists versus Monstruckers. Preserved sectorial Machinist variants,
Irregular versus Regular Orders and the restricted reinforcement loadouts.
Resolved Armed Turret identities locally; retained mercenary turret ID 219
despite its absence from PanOceania and Kestrel weapon filters.

Report: `local/research/catalog-comparisons/systematic-224-final.json`.
719 accepted and twelve rejected pairs; 329 applicable catalog endpoints.
1,393/1,699 items reviewed, including 472/738 Units.
No pending pair decisions, stale, missing or orphan decisions.

Next: continue remaining comparable Unit cohorts, including high-fan-out entries.

### Systematic checkpoint 225 — high-fan-out mercenary forward deception

Reconciled 94 exact Army occurrences across 48 members: 46 Aïda Swanson
(five standard, 41 mercenary) and 48 Father Lucien Sforza (five standard,
41 mercenary, two reinforcement). Accepted Aïda versus Sforza. Preserved
standard versus mercenary Aïda CC, Minelayer, concealment and CC Weapon
differences, Sforza's Holoprojector and Albedo alternatives, and the restricted
reinforcement loadout and source ordering. Resolved modifiers locally.

Report: `local/research/catalog-comparisons/systematic-225-final.json`.
720 accepted and twelve rejected pairs; 329 applicable catalog endpoints.
1,395/1,699 items reviewed, including 474/738 Units.
No pending pair decisions, stale, missing or orphan decisions.

Next: continue remaining comparable Unit cohorts, including high-fan-out entries.

### Systematic checkpoint 226 — cybercombat, infiltration and infantry roles

Reconciled 13 exact Army occurrences across eight Units. Accepted Waveriders
versus Cyberghosts, Jaan Staar versus Kiiutan Imposters, Raktorak versus Morat
Vanguard Infantry and Yamabushi versus Shaolin Warrior Monks. Preserved device
upgrades, transmutation profiles, Morat source-local Commlink and Lieutenant
differences, and Regular versus Irregular/Impetuous assault packages.
Updated two previously reviewed endpoints.

Report: `local/research/catalog-comparisons/systematic-226-final.json`.
724 accepted and twelve rejected pairs; 329 applicable catalog endpoints.
1,401/1,699 items reviewed, including 480/738 Units.
No pending pair decisions, stale, missing or orphan decisions.

Next: continue remaining comparable Unit cohorts, including high-fan-out entries.

### Systematic checkpoint 227 — field support and heavy infantry

Reconciled 16 exact Army occurrences across eight Units. Accepted Shénjī Yíng
versus Machinists, Coadjutor Crosiers versus Order Sergeants, Hector versus
Ajax and Hollow Men versus Karakuri. Preserved Engineer and deployable
equipment modifiers, synchronized peripheral support, command-order
differences and Remote Presence resilience. Updated four prior endpoints.

Report: `local/research/catalog-comparisons/systematic-227-final.json`.
728 accepted and twelve rejected pairs; 329 applicable catalog endpoints.
1,405/1,699 items reviewed, including 484/738 Units.
No pending pair decisions, stale, missing or orphan decisions.

Next: continue remaining comparable Unit cohorts, including high-fan-out entries.

### Systematic checkpoint 228 — specialist infantry and transformation

Reconciled nine exact Army occurrences across four Units. Accepted Tanuki
Team versus Jackboots and Dog-Warriors versus Switchers Gruppa. Preserved
standard and reinforcement specialist packages, local weapon modifiers,
Transmutation (1) versus Transmutation (WIP), and differing Order types.
Updated the previously reviewed Dog-Warriors endpoint.

Report: `local/research/catalog-comparisons/systematic-228-final.json`.
730 accepted and twelve rejected pairs; 329 applicable catalog endpoints.
1,408/1,699 items reviewed, including 487/738 Units.
No pending pair decisions, stale, missing or orphan decisions.

Next: continue remaining comparable Unit cohorts, including high-fan-out entries.

### Systematic checkpoint 229 — forward specialists and combat support

Reconciled 17 exact Army occurrences across eight Units and 14 members.
Accepted Foxtrot Rangers versus Sāchā, Zerat versus Qiánfēng, Shénjī Yíng
versus Yuriko Oda and Robin Hook versus RoadBots. Preserved local equipment
modifiers, deployment alternatives, reinforcement exclusions and distinct
Transmutation forms. Updated four previously reviewed endpoints.

Report: `local/research/catalog-comparisons/systematic-229-final.json`.
734 accepted and twelve rejected pairs; 329 applicable catalog endpoints.
1,412/1,699 items reviewed, including 491/738 Units.
No pending pair decisions, stale, missing or orphan decisions.

Next: continue remaining comparable Unit cohorts, including high-fan-out entries.

### Systematic checkpoint 230 — infantry support and concealed deployment

Reconciled 16 exact Army occurrences across eight Units and 13 members.
Accepted Chaksa Auxiliars versus Longarms, Gwailos versus Azra'il, Tian Gǒu
versus Zhànying and Seed-Soldiers versus Razor. Preserved reinforcement
differences, defensive modifiers, deception and distinct deployment
mechanisms. Updated two previously reviewed endpoints.

Report: `local/research/catalog-comparisons/systematic-230-final.json`.
738 accepted and twelve rejected pairs; 329 applicable catalog endpoints.
1,418/1,699 items reviewed, including 497/738 Units.
No pending pair decisions, stale, missing or orphan decisions.

Next: continue remaining comparable Unit cohorts, including high-fan-out entries.

### Systematic checkpoint 231 — mobile and forward-deployed specialists

Reconciled eight exact Army occurrences across four Units and five members.
Accepted Karhu versus Vargar and Striders versus Locust. Preserved distinct
mobility, visor, concealment, defensive and hacking modifiers, and specialist
loadouts. Completed four previously pending Unit reviews.

Report: `local/research/catalog-comparisons/systematic-231-final.json`.
740 accepted and twelve rejected pairs; 329 applicable catalog endpoints.
1,422/1,699 items reviewed, including 501/738 Units.
No pending pair decisions, stale, missing or orphan decisions.

Next: continue remaining comparable Unit cohorts, including high-fan-out entries.

### Systematic checkpoint 232 — Protheion characters and Posthumans

Reconciled six exact Army occurrences across three Units and five members.
Accepted Sheskiin versus Nourkias, retaining the existing Caliban comparison.
Preserved ranged and hacking packages, VITA, movement, command and defensive
differences. Reviewed Posthumans without comparison: the four Proxy groups and
explicit multi-Proxy composition distinguish the whole Unit from single troops.
Completed two previously pending Unit reviews.

Report: `local/research/catalog-comparisons/systematic-232-final.json`.
741 accepted and twelve rejected pairs; 329 applicable catalog endpoints.
1,424/1,699 items reviewed, including 503/738 Units.
No pending pair decisions, stale, missing or orphan decisions.

### Systematic checkpoint 233 — mercenary sniper characters

Reconciled 92 exact Army occurrences across 46 members and five normalized
variants. Accepted Knauf versus Armand; preserved standard and mercenary
availability, Knauf's FTO option, Armand's active and inactive Symbiont Armor
profiles, sniper modifiers, deployment, and alternative Minelayer or visor
loadouts. Completed two previously pending high-fan-out Unit reviews.

Report: `local/research/catalog-comparisons/systematic-233-final.json`.
742 accepted and twelve rejected pairs; 329 applicable catalog endpoints.
1,426/1,699 items reviewed, including 505/738 Units.
No pending pair decisions, stale, missing or orphan decisions.

### Systematic checkpoint 234 — mercenary forward infantry and hacking options

Reconciled 151 exact Army occurrences across 46 members and four Units.
Accepted Libertos versus Hunzakuts and Valerya Gromoz versus Druze Hacker
options. Preserved Dahshat-specific Libertos profiles, Hunzakut availability,
Valerya's distinct mercenary BTS and cost, and Druze AVA, hacking devices and
sectorial loadouts. Completed three previously pending high-fan-out Unit reviews.

Report: `local/research/catalog-comparisons/systematic-234-final.json`.
744 accepted and twelve rejected pairs; 329 applicable catalog endpoints.
1,429/1,699 items reviewed, including 508/738 Units.
No pending pair decisions, stale, missing or orphan decisions.

### Systematic checkpoint 235 — mercenary martial artists and Yojimbo variants

Reconciled 184 exact Army occurrences across 46 members and four Units.
Accepted Liang Kai versus Miyamoto Mushashi and Motorized versus foot Yojimbo.
Preserved martial arts, order, mobility, equipment and cost differences,
Mushashi's Oban-specific Regular FTO option and the explicit one-Yojimbo-per-list
restriction. Completed four previously pending high-fan-out Unit reviews.

Report: `local/research/catalog-comparisons/systematic-235-final.json`.
746 accepted and twelve rejected pairs; 329 applicable catalog endpoints.
1,433/1,699 items reviewed, including 512/738 Units.
No pending pair decisions, stale, missing or orphan decisions.

### Systematic checkpoint 236 — aerial platforms and specialist infantry

Reconciled 57 distinct exact Army occurrences across 46 members and seven Units.
Accepted Oktavia versus Agema, Daemonist versus Taskmasters, Tarkshya versus
Firebat and Firebat versus Skyhounds. Preserved Oktavia's mercenary differences,
command options, aerial recovery modifiers and included Operator profiles.
Resolved Skyhounds' shared weapon ID 111 through the Next Wave local filter.
Completed five previously pending Unit reviews and refreshed two existing reviews.

Report: `local/research/catalog-comparisons/systematic-236-final.json`.
750 accepted and twelve rejected pairs; 329 applicable catalog endpoints.
1,438/1,699 items reviewed, including 517/738 Units.
No pending pair decisions, stale, missing or orphan decisions.

### Systematic checkpoint 237 — tactical infantry and specialist characters

Reconciled 13 distinct exact Army occurrences across 13 members and seven Units.
Accepted Ironsides versus Sonya, Sonya versus Arslan, Maakrep versus Satrah,
and Shurayuki versus Dukash. Preserved Tactical Awareness and Lieutenant
alternatives, visor and defensive equipment, distinct specialist loadouts,
and Satrah's Reinforcement variant. Completed seven pending Unit reviews.

Report: `local/research/catalog-comparisons/systematic-237-final.json`.
754 accepted and twelve rejected pairs; 329 applicable catalog endpoints.
1,445/1,699 items reviewed, including 524/738 Units.
No pending pair decisions, stale, missing or orphan decisions.

### Systematic checkpoint 238 — specialist and support infantry

Reconciled 25 distinct exact Army occurrences across 22 members and nine Units.
Accepted Agnes versus Shifta, Bipandra versus Tokusetsu, Shifta versus
Odalisques, Helot Militia versus Diplomatic Delegates (low-cost Irregular
support), and Bixie versus Jing Qo. Preserved distinct Reinforcement variants
and resolved the Tokusetsu Armed Turret identity in local weapon filters.
Completed eight pending Unit reviews and refreshed Jing Qo.

Report: `local/research/catalog-comparisons/systematic-238-final.json`.
759 accepted and twelve rejected pairs; 329 applicable catalog endpoints.
1,453/1,699 items reviewed, including 532/738 Units.
No pending pair decisions, stale, missing or orphan decisions.

### Systematic checkpoint 239 — assault and specialist engineering infantry

Reconciled 21 distinct exact Army occurrences across 14 members and nine Units.
Accepted Shinobu versus Oniwaban, Shizoku versus Teutonic Knights, Ko Dali
versus Casanova, Casanova versus Vigilantes, and Gearheads versus Tokusetsu.
Preserved distinct Reinforcement and sectorial options, local modifiers and
weapon identities. Completed six pending Unit reviews and refreshed three.

Report: `local/research/catalog-comparisons/systematic-239-final.json`.
764 accepted and twelve rejected pairs; 329 applicable catalog endpoints.
1,459/1,699 items reviewed, including 538/738 Units.
No pending pair decisions, stale, missing or orphan decisions.

### Systematic checkpoint 240 — Tekdrakens, line and specialist infantry

Reconciled 23 distinct exact Army occurrences across 13 members and ten Units.
Accepted Blackhearts versus Steeljaws, Kamael versus Fusiliers, Cliff-Jumpers
versus Tiger Soldiers, Infirmarers versus Bipandra, and Quinn versus Bagh-Mari.
Resolved local Commlink, Plasma Carbine and Armed Turret identities.
Completed seven pending Unit reviews and refreshed three existing reviews.

Report: `local/research/catalog-comparisons/systematic-240-final.json`.
769 accepted and twelve rejected pairs; 329 applicable catalog endpoints.
1,466/1,699 items reviewed, including 545/738 Units.
No pending pair decisions, stale, missing or orphan decisions.

### Systematic checkpoint 241 — forward, airborne and Morat infantry

Reconciled ten distinct exact Army occurrences across five members and eight Units.
Accepted Koga Ninjas versus Kǎnrèn, Dropsuit Taryot versus Rasyat, Makhai versus
Ironsides, and Zabuk versus Vanguard (low-cost infantry support). Preserved
deployment modifiers, Tactical Awareness, specialist and command alternatives.
Completed six pending Unit reviews and refreshed two existing reviews.

Report: `local/research/catalog-comparisons/systematic-241-final.json`.
773 accepted and twelve rejected pairs; 329 applicable catalog endpoints.
1,472/1,699 items reviewed, including 551/738 Units.
No pending pair decisions, stale, missing or orphan decisions.

### Systematic checkpoint 242 — resilient infantry and command specialists

Reconciled 18 distinct exact Army occurrences across 16 members and eight Units.
Accepted Burkut versus Evaders, Rodok versus Betatroopers, Tai Sheng versus
Zúyǒng, and Sulyong versus Makhai. Preserved engineering packages, vertical
mobility, command and order skills, and distinct Reinforcement variants.
Completed five pending Unit reviews and refreshed three existing reviews.

Report: `local/research/catalog-comparisons/systematic-242-final.json`.
777 accepted and twelve rejected pairs; 329 applicable catalog endpoints.
1,477/1,699 items reviewed, including 556/738 Units.
No pending pair decisions, stale, missing or orphan decisions.

### Systematic checkpoint 243 — security infantry and cyber specialists

Reconciled 67 distinct exact Army occurrences across 51 members and five Units.
Accepted Kyoshō versus Wardrivers and Kǎnrèn, and Jelena Kovač versus Securitate.
Preserved eight Wardriver variants, Zero Pain and Commlink alternatives,
distinct Reinforcement profiles and the option without a listed Order.
Completed three pending Unit reviews and refreshed two existing reviews.

Report: `local/research/catalog-comparisons/systematic-243-final.json`.
780 accepted and twelve rejected pairs; 329 applicable catalog endpoints.
1,480/1,699 items reviewed, including 559/738 Units.
No pending pair decisions, stale, missing or orphan decisions.

### Systematic checkpoint 244 — visor snipers and Joan of Arc variants

Reconciled 52 distinct exact Army occurrences across 46 members and four Units.
Accepted Major Lunah versus Agêma Marksmen and Joan of Arc versus Mobility
Armor. Preserved standard and mercenary Lunah variants, targeting and
concealment modifiers, and Joan's distinct command options, armor and SWC.
Completed three pending Unit reviews and refreshed one existing review.

Report: `local/research/catalog-comparisons/systematic-244-final.json`.
782 accepted and twelve rejected pairs; 329 applicable catalog endpoints.
1,483/1,699 items reviewed, including 562/738 Units.
No pending pair decisions, stale, missing or orphan decisions.

### Systematic checkpoint 245 — McMurrough and Dog-Warriors

Reconciled 48 distinct exact Army occurrences across 46 members and two Units.
Accepted McMurrough versus Dog-Warriors, preserving the fixed character profile,
Transmutation-linked forms, VITA, armor, melee skills, weapon modifiers and
standard versus optional mercenary availability. Completed one pending Unit
review and refreshed one existing review.

Report: `local/research/catalog-comparisons/systematic-245-final.json`.
783 accepted and twelve rejected pairs; 329 applicable catalog endpoints.
1,484/1,699 items reviewed, including 563/738 Units.
No pending pair decisions, stale, missing or orphan decisions.

### Systematic checkpoint 246 — mercenary martial characters

Reconciled 139 distinct exact Army occurrences across 47 members and three Units.
Accepted Valkyrie versus Señor Massacre and Wolfgang Amadeus Wolff.
Preserved shared martial skills, distinct defenses and weapon packages,
and Wolfgang's standard, optional mercenary and Reinforcement variants.
Completed three pending Unit reviews.

Report: `local/research/catalog-comparisons/systematic-246-final.json`.
785 accepted and twelve rejected pairs; 329 applicable catalog endpoints.
1,487/1,699 items reviewed, including 566/738 Units.
No pending pair decisions, stale, missing or orphan decisions.

### Systematic checkpoint 247 — mercenary marksmen and security infantry

Reconciled 201 distinct exact Army occurrences across 48 members and four Units.
Accepted Wild Bill versus Miranda, Miranda versus Authorized Bounty Hunters,
and CSU versus Authorized Bounty Hunters. Preserved standard and optional
mercenary profiles, AVA, Dahshat options and distinct Contracted Back-up
Reinforcement loadouts, costs and Order types. Completed four pending reviews.

Report: `local/research/catalog-comparisons/systematic-247-final.json`.
788 accepted and twelve rejected pairs; 329 applicable catalog endpoints.
1,491/1,699 items reviewed, including 570/738 Units.
No pending pair decisions, stale, missing or orphan decisions.

### Systematic checkpoint 248 — concealed ranged infantry and visor specialists

Reconciled nine exact Army occurrences across nine members and three Units.
Accepted Noctifers versus Intruders and Intruders versus Vidocq. Preserved
deployment and defensive modifiers, visor levels, specialist loadouts, AVA
and the distinct Vidocq Reinforcement marksman option.

Report: `local/research/catalog-comparisons/systematic-248-final.json`.
790 accepted and twelve rejected pairs; 329 applicable catalog endpoints.
1,494/1,699 items reviewed, including 573/738 Units.
No pending pair decisions, stale, missing or orphan decisions.

### Systematic checkpoint 249 — heavy infantry and forward-operating characters

Reconciled eight exact Army occurrences across eight members and five Units.
Accepted Patsy Garnett versus Jamie Arantes, Bran do Castro versus Greif
Operators and Bran do Castro versus Thrasymedes. Preserved distinct deployment,
specialist and command options, modifiers, loadouts and Army-local turret identity.

Report: `local/research/catalog-comparisons/systematic-249-final.json`.
793 accepted and twelve rejected pairs; 329 applicable catalog endpoints.
1,499/1,699 items reviewed, including 578/738 Units.
No pending pair decisions, stale, missing or orphan decisions.

### Systematic checkpoint 250 — engineering, climbing and named infantry

Reconciled nineteen exact Army occurrences across sixteen members and seven Units.
Accepted Chief Jeong versus Marspiders, Patchers versus Marspiders, Tarik
Mansuri versus Khawarij, and Kurayami Ninjas versus Ninjas. Preserved
standard and Reinforcement profile distinctions, modifiers, loadouts and Orders.
Refreshed two existing endpoint reviews without removing prior comparisons.

Report: `local/research/catalog-comparisons/systematic-250-final.json`.
797 accepted and twelve rejected pairs; 329 applicable catalog endpoints.
1,504/1,699 items reviewed, including 583/738 Units.
No pending pair decisions, stale, missing or orphan decisions.

### Systematic checkpoint 251 — aerial remotes and specialist infantry

Reconciled fifteen exact Army occurrences across twelve members and six Units.
Accepted Fēiquán versus Haytham and Vector Operators, Thamyris versus Nexus
Operatives, and Dr. Harper versus Nexus Operatives. Preserved Army-specific
weapon options, Hacking Device upgrades, Reinforcement differences and Orders.

Report: `local/research/catalog-comparisons/systematic-251-final.json`.
801 accepted and twelve rejected pairs; 329 applicable catalog endpoints.
1,510/1,699 items reviewed, including 589/738 Units.
No pending pair decisions, stale, missing or orphan decisions.

### Systematic checkpoint 252 — warbands and concealed specialists

Reconciled thirteen exact Army occurrences across twelve members and six Units.
Accepted Taigha versus Zellenkrieger, Kurayami Ninjas versus Contrabandoleros,
and Noctifers versus Hùndùn. Preserved Army-specific AVA and loadouts.
Refreshed two existing endpoint reviews and corrected the earlier Kurayami
Ninja comparison's AVA to 1 or 2.

Report: `local/research/catalog-comparisons/systematic-252-final.json`.
804 accepted and twelve rejected pairs; 329 applicable catalog endpoints.
1,514/1,699 items reviewed, including 593/738 Units.
No pending pair decisions, stale, missing or orphan decisions.

### Systematic checkpoint 253 — support specialists and characters

Reconciled eight exact Army occurrences across six members and four Units.
Accepted K2 Auxiliars versus Strannik and Acmon versus Kyra Sharma. Preserved
structural support, repair and medical alternatives, weapon modifiers,
Tactical Orders and Army-specific airborne options and AVA.

Report: `local/research/catalog-comparisons/systematic-253-final.json`.
806 accepted and twelve rejected pairs; 329 applicable catalog endpoints.
1,518/1,699 items reviewed, including 597/738 Units.
No pending pair decisions, stale, missing or orphan decisions.

### Systematic checkpoint 254 — high-fanout character Hacker

Reconciled 47 exact Army occurrences across 46 members and two Units,
including Uhahu's two standard and 44 mercenary entries. Accepted Uhahu
versus Thamyris, preserving Hacking Device variants, upgrades, loadouts and
availability kinds. Refreshed Thamyris's existing review.

Report: `local/research/catalog-comparisons/systematic-254-final.json`.
807 accepted and twelve rejected pairs; 329 applicable catalog endpoints.
1,519/1,699 items reviewed, including 598/738 Units.
No pending pair decisions, stale, missing or orphan decisions.

### Systematic checkpoint 255 — security, command and support infantry

Reconciled sixteen exact Army occurrences across fourteen members and eight Units.
Accepted Nox versus Metsuke, K2 Auxiliars versus Tinkers, Bayara versus
Rounders, and Hùndùn versus Nimrods. Preserved profile-specific deployment,
command and specialist alternatives, support equipment, Army-local modifiers,
and the REINF.-named Vipera entry's indexed availability kind.
Refreshed two existing endpoint reviews without removing previous comparisons.

Report: `local/research/catalog-comparisons/systematic-255-final.json`.
811 accepted and twelve rejected pairs; 329 applicable catalog endpoints.
1,525/1,699 items reviewed, including 604/738 Units.
No pending pair decisions, stale, missing or orphan decisions.

### Systematic checkpoint 256 — heavy infantry characters and specialists

Reconciled sixteen exact Army occurrences across fourteen members and six Units.
Accepted Hawkins versus Qiang Gao, Thyreos versus Leila Sharif, and Artalis
versus Krit Kokram. Preserved distinct command, hacking and support options,
Leila's Reinforcement cost and upgrade changes, and Artalis's Reinforcement
Deactivator and duplicated Doctor weapon-array entry.

Report: `local/research/catalog-comparisons/systematic-256-final.json`.
814 accepted and twelve rejected pairs; 329 applicable catalog endpoints.
1,531/1,699 items reviewed, including 610/738 Units.
No pending pair decisions, stale, missing or orphan decisions.

### Systematic checkpoint 257 — command support and assault infantry

Reconciled ten exact Army occurrences across nine members and six Units.
Accepted Pheasant Imperial Agent versus Mentor, Stephen Rao versus Phoenix,
and Sōhei versus Nokizaru. Preserved Army-dependent AVA, Mentor's sectorial-only
Lieutenant options, distinct command resources and the Hayabusa Reinforcement
identity and point cost for Sōhei.

Report: `local/research/catalog-comparisons/systematic-257-final.json`.
817 accepted and twelve rejected pairs; 329 applicable catalog endpoints.
1,537/1,699 items reviewed, including 616/738 Units.
No pending pair decisions, stale, missing or orphan decisions.

### Systematic checkpoint 258 — command officers and mobile support

Reconciled eleven new exact Army occurrences and reused four pinned occurrences
for two previously reviewed endpoints. Accepted Saladin versus Myrmidon Officer,
Cheerkillers versus WCD Base Operators, Pheasant Imperial Agent versus Neoterra
Bolts, and Mentor versus Victor Messer. Preserved the Army-local Exrah identity,
hacking upgrades and standard/Reinforcement differences, including the Bolts'
missing Paramedic Drop Bears and Lieutenant option in Code Capital.

Report: `local/research/catalog-comparisons/systematic-258-final.json`.
821 accepted and twelve rejected pairs; 329 applicable catalog endpoints.
1,543/1,699 items reviewed, including 622/738 Units.
No pending pair decisions, stale, missing or orphan decisions.

### Systematic checkpoint 259 — maintenance, assault and specialist alternatives

Reconciled twenty new Army occurrences and ten previously reviewed occurrences
across five comparisons: Tinkers versus Tech-Bees, Sōhei versus Tankō, Victor
Messer versus Mary Problems, Reex Escorts versus Minescorp Jackals, and
Sophotects versus Claire Lazhari. Preserved distinct TAGCom modifiers,
Impetuous Orders, hacking device upgrades, FTO Doctor modifiers and
standard/Reinforcement differences.

Report: `local/research/catalog-comparisons/systematic-259-final.json`.
826 accepted and twelve rejected pairs; 329 applicable catalog endpoints.
1,549/1,699 items reviewed, including 628/738 Units.
No pending pair decisions, stale, missing or orphan decisions.

### Systematic checkpoint 260 — visor infantry, command variants and attack platforms

Reconciled twelve new Army occurrences and thirteen previously reviewed
occurrences across five comparisons: PSI-Cops versus Black Friars, Black Friars
versus Black A.I.R., the distinct Saladin liaison officers, Bulleteer versus
Lóng Yá, and Triggermen versus Kriza Boracs. Preserved distinct Saladin
identities, visor and specialist alternatives, Reinforcement weapon modifiers,
deployment and attack modifiers, and Army-specific AVA.

Report: `local/research/catalog-comparisons/systematic-260-verified.json`.
831 accepted and twelve rejected pairs; 329 applicable catalog endpoints.
1,555/1,699 items reviewed, including 634/738 Units.
No pending pair decisions, stale, missing or orphan decisions.

### Systematic checkpoint 261 — high-fanout journalist comparison

Reconciled 90 exact Army occurrences across 46 members: 39 standard Warcors,
46 mercenary Warcors and five Glyph Warcors. Accepted Warcors versus Glyph
Warcors, preserving the distinct standard and mercenary source identities,
AVA, point cost and Glyph Warcors' Dodge modifier.

Report: `local/research/catalog-comparisons/systematic-261-final.json`.
832 accepted and twelve rejected pairs; 329 applicable catalog endpoints.
1,557/1,699 items reviewed, including 636/738 Units.
No pending pair decisions, stale, missing or orphan decisions.

### Systematic checkpoint 262 — high-fanout specialist infantry comparison

Reconciled 49 exact Army occurrences across 46 members: 46 mercenary Kaplan,
two standard Kaplan and one Kamau. Accepted Kaplan versus Kamau, preserving
distinct mercenary and standard identities and AVA, medical and engineering
alternatives, tactical orders, hacking and visor options.

Report: `local/research/catalog-comparisons/systematic-262-final.json`.
833 accepted and twelve rejected pairs; 329 applicable catalog endpoints.
1,559/1,699 items reviewed, including 638/738 Units.
No pending pair decisions, stale, missing or orphan decisions.

### Systematic checkpoint 263 — high-fanout transmutation assault comparison

Reconciled 55 exact occurrences across 48 Army and Reinforcement members:
five standard Army Diggers, 46 mercenary Diggers, two Reinforcement Diggers
and two Dog-Warriors. Accepted their close-assault comparison, preserving
Transmutation profiles, distinct identities, AVA, Orders and Reinforcement
No Cover and AP CC Weapon differences. Refreshed the Dog-Warriors review.

Report: `local/research/catalog-comparisons/systematic-263-final.json`.
834 accepted and twelve rejected pairs; 329 applicable catalog endpoints.
1,560/1,699 items reviewed, including 639/738 Units.
No pending pair decisions, stale, missing or orphan decisions.

### Systematic checkpoint 264 — high-fanout irregular airborne comparison

Reconciled 102 exact Army occurrences across 46 members: 51 Bashi Bazouks
and 51 Yuan Yuan, each with five standard and 46 mercenary entries.
Accepted their airborne infantry comparison, preserving distinct source
identities and AVA, deception, specialist options, weapon modifiers,
smoke support and Impetuous Orders.

Report: `local/research/catalog-comparisons/systematic-264-final.json`.
835 accepted and twelve rejected pairs; 329 applicable catalog endpoints.
1,562/1,699 items reviewed, including 641/738 Units.
No pending pair decisions, stale, missing or orphan decisions.

### Systematic checkpoint 265 — character specialists and combat platforms

Reconciled 18 exact Army and Reinforcement occurrences for Aelis Keesan
versus Xi Zhuang, Adil (Crane Rank Armor) versus Crane Agents, Zeybek
versus Skyhounds, and Johnny Kao versus Pilot-X. Preserved distinct
specialist roles, aerial and operator groups, Pilot-X Army-dependent
WIP, points and SWC, and source-local Plasma Carbine identities.
Refreshed the Crane Agents and Skyhounds reviews.

Report: `local/research/catalog-comparisons/systematic-265-final.json`.
839 accepted and twelve rejected pairs; 329 applicable catalog endpoints.
1,568/1,699 items reviewed, including 647/738 Units.
No pending pair decisions, stale, missing or orphan decisions.

### Systematic checkpoint 266 — assault, command and naval infantry

Reconciled 13 exact Army and Reinforcement occurrences for Gunnar Lundmark
versus Hellblazers, Harbingers versus Raveneye Officers, and Sekban versus
Echo-Bravo. Preserved distinct additional Order types, specialist roles,
Torchlight-only command options, AVA and Reinforcement package differences.
Used exact Army-local filter identities for weapons, skills and modifiers.

Report: `local/research/catalog-comparisons/systematic-266-final.json`.
842 accepted and twelve rejected pairs; 329 applicable catalog endpoints.
1,574/1,699 items reviewed, including 653/738 Units.
No pending pair decisions, stale, missing or orphan decisions.

### Systematic checkpoint 267 — dual medical and engineering specialists

Reconciled six exact Army and Reinforcement occurrences for Parvati versus
Sophotects, including source-local skill, equipment, weapon and modifier
identities. Distinguished Parvati's two STR and enhanced recovery package
from Sophotect resilience, deployable support and Reinforcement-specific
medical access. Preserved previous Sophotect comparisons.

Report: `local/research/catalog-comparisons/systematic-267-final.json`.
843 accepted and twelve rejected pairs; 329 applicable catalog endpoints.
1,575/1,699 items reviewed, including 654/738 Units.
No pending pair decisions, stale, missing or orphan decisions.

### Systematic checkpoint 268 — Kunai and Samsa

Reconciled 98 exact occurrences across 47 Army and Reinforcement members:
51 Kunai and 47 Samsa occurrences, preserving distinct standard and
mercenary identities, Kunai AVA differences and Samsa's Reinforcement
package. Compared concealed precision attacks and close combat with mobile
specialist shooting and objective work using source-local filter identities.

Report: `local/research/catalog-comparisons/systematic-268-final.json`.
844 accepted and twelve rejected pairs; 329 applicable catalog endpoints.
1,577/1,699 items reviewed, including 656/738 Units.
No pending pair decisions, stale, missing or orphan decisions.

### Systematic checkpoint 269 — specialist infantry comparisons

Reconciled nine exact Army occurrences for Silver Snakes versus Territorials,
Teishin Guntai versus Cadmus, and Kludgers versus Orphans of the Observance.
Preserved Army-specific AVA and classifications, distinct Cadmus seed and
developed profiles, specialist packages and source-local weapon modifiers.

Report: `local/research/catalog-comparisons/systematic-269-final.json`.
847 accepted and twelve rejected pairs; 329 applicable catalog endpoints.
1,583/1,699 items reviewed, including 662/738 Units.
No pending pair decisions, stale, missing or orphan decisions.

### Systematic checkpoint 270 — reconnaissance and disruption specialists

Reconciled twelve exact Army occurrences across eleven members for Gangbusters
versus Zulú-Cobra, Léi Gōng versus Lobos, and Táowù versus Dragon Lords.
Preserved Army-specific reconnaissance and command packages, distinct Order
types and source-local modifiers; did not infer identities for empty weapon
entries in Varuna's Zulú-Cobra packages.

Report: `local/research/catalog-comparisons/systematic-270-final.json`.
850 accepted and twelve rejected pairs; 329 applicable catalog endpoints.
1,589/1,699 items reviewed, including 668/738 Units.
No pending pair decisions, stale, missing or orphan decisions.

### Systematic checkpoint 271 — economical infantry and engineering support

Reconciled nineteen distinct Army and Reinforcement occurrences for Gūdǎn
versus Daylami, Kulak versus Blade-Ops, and Brawlers versus Blade-Ops.
Preserved Regular and Irregular distinctions, Army-specific AVA and SWC,
Reinforcement weapon and Order differences, and the previous Daylami
comparison with Naffatun.

Report: `local/research/catalog-comparisons/systematic-271-final.json`.
853 accepted and twelve rejected pairs; 329 applicable catalog endpoints.
1,593/1,699 items reviewed, including 672/738 Units.
No pending pair decisions, stale, missing or orphan decisions.

### Systematic checkpoint 272 — detection and mobile disruption

Reconciled nine exact Army and Reinforcement occurrences for Jìnwèi versus
Kaauri Sentinels and Treitak Anyat versus Ruby Monday. Preserved Structure
and Wound distinctions, Regular and Irregular Orders, source-specific
Kaauri Reinforcement packages and detection and disruption modifiers.

Report: `local/research/catalog-comparisons/systematic-272-final.json`.
855 accepted and twelve rejected pairs; 329 applicable catalog endpoints.
1,597/1,699 items reviewed, including 676/738 Units.
No pending pair decisions, stale, missing or orphan decisions.

### Systematic checkpoint 273 — dedicated close-combat specialists

Reconciled 49 exact Army and Reinforcement occurrences across 48 members for
Shona Carano versus Igao. Preserved standard, mercenary and Reinforcement
identities, distinct deployment, resilience, movement and CC modifiers.
Shona's weapon ID 227 is absent from 16 local weapon filters; its identity
is corroborated by the same profile reference and explicit definitions in
other cited members. Preserved the duplicated raw Reinforcement Igao
DA CC Weapon entry without inferring an additional capability.

Report: `local/research/catalog-comparisons/systematic-273-final.json`.
856 accepted and twelve rejected pairs; 329 applicable catalog endpoints.
1,599/1,699 items reviewed, including 678/738 Units.
No pending pair decisions, stale, missing or orphan decisions.

### Systematic checkpoint 274 — command and mobile assault

Reconciled eleven exact Army and Reinforcement occurrences across nine
members for Katherine Cho versus Pheasant Rank Imperial Agent, Jamie
Arantes versus Hector, and Void Operators versus Fraacta. Preserved distinct
command and Tactical Orders, Fraacta forms, Reinforcement AVA and existing
Pheasant Agent and Hector comparisons.

Report: `local/research/catalog-comparisons/systematic-274-final.json`.
859 accepted and twelve rejected pairs; 329 applicable catalog endpoints.
1,603/1,699 items reviewed, including 682/738 Units.
No pending pair decisions, stale, missing or orphan decisions.

### Systematic checkpoint 275 — concealed support and economical infantry

Reconciled nine distinct Army occurrences across seven members for Zenit-7
versus Haiduks and Sombras, and Gūdǎn versus Rokots. Preserved AVA,
deployment and specialist package differences, source-local modifiers and
the existing Gūdǎn comparison with Daylami.

Report: `local/research/catalog-comparisons/systematic-275-final.json`.
862 accepted and twelve rejected pairs; 329 applicable catalog endpoints.
1,607/1,699 items reviewed, including 686/738 Units.
No pending pair decisions, stale, missing or orphan decisions.

### Systematic checkpoint 276 — aerial support, hacking and servants

Reconciled eighteen exact Army and Reinforcement occurrences across eighteen
members for Redeye versus Skyhounds, Dokkaebi versus Cyberghosts, and Chaksa
Servant versus Nasmat. Preserved source-local weapon identities, distinct
Order lists, hacking upgrades, living and Structure-based servant profiles,
Reinforcement differences and previous accepted comparisons.

Report: `local/research/catalog-comparisons/systematic-276-final.json`.
865 accepted and twelve rejected pairs; 329 applicable catalog endpoints.
1,610/1,699 items reviewed, including 689/738 Units.
No pending pair decisions, stale, missing or orphan decisions.

### Systematic checkpoint 277 — mobile heavy infantry specialists

Reconciled four exact Army occurrences across four members for Bearcats
versus Rindak. Distinguished airborne specialist insertion from ground-based
forward support, detection and Paramedic packages, including VITA versus
Structure, immunity modifiers, AVA and source-local identities. All five
packages per Unit retain their explicit Regular Orders.

Report: `local/research/catalog-comparisons/systematic-277-final.json`.
866 accepted and twelve rejected pairs; 329 applicable catalog endpoints.
1,612/1,699 items reviewed, including 691/738 Units.
No pending pair decisions, stale, missing or orphan decisions.

### Systematic checkpoint 278 — hacking and Myrmidon assault specialists

Reconciled six exact Army occurrences across four members for Pandora versus
Mary Problems and Perseus versus the Myrmidon Officer. Distinguished defensive
and offensive hacking upgrades, specialist support, Smoke versus Eclipse,
mobility, command options and exact Regular and Lieutenant Order lists.
Preserved the existing Victor Messer and Saladin comparisons.

Report: `local/research/catalog-comparisons/systematic-278-final.json`.
868 accepted and twelve rejected pairs; 329 applicable catalog endpoints.
1,614/1,699 items reviewed, including 693/738 Units.
No pending pair decisions, stale, missing or orphan decisions.

### Systematic checkpoint 279 — shock infantry, specialists and concealed fire support

Reconciled ten exact Army and Reinforcement occurrences across seven members
for So-ra Kwon versus Jujak, Tensho versus Seed-Soldiers, and Wraith-1 versus
Hexas. Distinguished standard and Reinforcement command options, two-form
Hatching, detection, concealment, FTO and Hacker packages. Preserved previous
Zúyǒng and Razor comparisons and explicit Order lists.

Report: `local/research/catalog-comparisons/systematic-279-final.json`.
871 accepted and twelve rejected pairs; 329 applicable catalog endpoints.
1,618/1,699 items reviewed, including 697/738 Units.
No pending pair decisions, stale, missing or orphan decisions.

### Systematic checkpoint 280 — airborne insertion and concealed reconnaissance

Reconciled thirteen exact Army occurrences across twelve archive members for
Jīnyào versus Garuda, Crushers versus Hellcats, and Scarecrows versus Croc Men.
Distinguished REM mobility and restraint weapons, forward versus airborne
deployment, resilient demolition, concealed infiltration and specialist
packages. Preserved previous comparisons and the Starco duplicate-sidearm
source anomaly.

Report: `local/research/catalog-comparisons/systematic-280-final.json`.
874 accepted and twelve rejected pairs; 329 applicable catalog endpoints.
1,621/1,699 items reviewed, including 700/738 Units.
No pending pair decisions, stale, missing or orphan decisions.

### Systematic checkpoint 281 — hacking, concealed command and infiltration

Reconciled ten exact Army and Reinforcement occurrences across seven archive
members for Kerr-Nau versus Victor Messer, Dāoyīng versus Mentor, and
Initiated Observants versus Prowlers. Distinguished hacking upgrades,
Lieutenant Order generation and sectorial availability, airborne versus
concealed insertion, and the separate Prowler Reinforcement packages.
Preserved all previously accepted comparisons.

Report: `local/research/catalog-comparisons/systematic-281-final.json`.
877 accepted and twelve rejected pairs; 329 applicable catalog endpoints.
1,624/1,699 items reviewed, including 703/738 Units.
No pending pair decisions, stale, missing or orphan decisions.

### Systematic checkpoint 282 — concealed fire support and Mnemonica command

Reconciled seven exact Army occurrences across five archive members for BLINK
versus Noctifers and Anathematics versus Charontids. Distinguished concealed
ranged packages, Dogged and deployment modifiers, Mnemonica, upgraded hacking,
detection equipment, and Lieutenant Order versus Command Token benefits.
Preserved all previously accepted comparisons.

Report: `local/research/catalog-comparisons/systematic-282-final.json`.
879 accepted and twelve rejected pairs; 329 applicable catalog endpoints.
1,626/1,699 items reviewed, including 705/738 Units.
No pending pair decisions, stale, missing or orphan decisions.

### Systematic checkpoint 283 — elite infiltrating ninja

Reconciled all 46 Saito Tōgan occurrences and both Oniwaban occurrences across
46 archive members. Preserved the five standard versus 41 mercenary Saito
entries and the Druze-specific Specialist Operative package. Distinguished
concealment, Bangbomb, Smoke Grenades, infiltration and close-combat modifiers,
demolition and Lieutenant alternatives. Preserved previous Oniwaban comparisons.

Report: `local/research/catalog-comparisons/systematic-283-final.json`.
880 accepted and twelve rejected pairs; 329 applicable catalog endpoints.
1,627/1,699 items reviewed, including 706/738 Units.
No pending pair decisions, stale, missing or orphan decisions.

### Systematic checkpoint 284 — medical support, cybercombat and midfield specialists

Reconciled fourteen exact Army and Reinforcement occurrences across eight
archive members for Rouhani versus Hakims, Dartok versus Barid, and Tuareg
versus Shrouded. Distinguished medical delivery and recovery, hacking upgrades,
concealment, specialist packages and the Dazer SWC difference. Preserved
previous Hakim and Barid comparisons and Reinforcement distinctions.

Report: `local/research/catalog-comparisons/systematic-284-final.json`.
883 accepted and twelve rejected pairs; 329 applicable catalog endpoints.
1,631/1,699 items reviewed, including 710/738 Units.
No pending pair decisions, stale, missing or orphan decisions.

### Systematic checkpoint 285 — reconnaissance, concealed fire support and airborne demolition

Reconciled sixteen exact Army and Reinforcement occurrences across twelve
archive members for Ŝarko versus Razor, Lynx versus Hexas, and Shadowcrow
versus Crushers. Distinguished deployment, hacking and specialist options,
faction-specific equipment and Reinforcement capabilities. Preserved the
Ariadna Shadowcrow's empty source Orders list without inferring order type.
Preserved previous Razor, Hexas and Crusher comparisons.

Report: `local/research/catalog-comparisons/systematic-285-final.json`.
886 accepted and twelve rejected pairs; 329 applicable catalog endpoints.
1,634/1,699 items reviewed, including 713/738 Units.
No pending pair decisions, stale, missing or orphan decisions.

### Systematic checkpoint 286 — symbiont demolition and concealed remote support

Reconciled eight exact Army and Reinforcement occurrences across seven archive
members for Draal versus Sukeul and Sunduqbut versus Sphinx. Distinguished
active and inactive Transmutation profiles, Reinforcement deployment and
Minelayer differences, reusable versus one-use concealment, Remote Presence
and defensive fire-support options. Preserved previous comparisons.

Report: `local/research/catalog-comparisons/systematic-286-final.json`.
888 accepted and twelve rejected pairs; 329 applicable catalog endpoints.
1,636/1,699 items reviewed, including 715/738 Units.
No pending pair decisions, stale, missing or orphan decisions.

### Systematic checkpoint 287 — O-12 airborne demolition

Reconciled three exact Army and Reinforcement occurrences across three archive
members for Cuervo Goldstein versus Yellowjackets. Distinguished close-combat
and specialist packages, Mimetism, BTS, demolition and deployment options.
Cuervo's Reinforcement variant omits the standard airborne and Super-Jump skills.

Report: `local/research/catalog-comparisons/systematic-287-final.json`.
889 accepted and twelve rejected pairs; 329 applicable catalog endpoints.
1,638/1,699 items reviewed, including 717/738 Units.
No pending pair decisions, stale, missing or orphan decisions.

### Systematic checkpoint 288 — resilient firepower and character specialists

Reconciled eight exact Army and Reinforcement occurrences across eight archive
members for Kyosot versus Genbutai and Corax Hasht versus Uma Sørensen.
Distinguished offensive BS modifiers, specialist packages, Combat Instinct,
deployment and concealment options, and the Reinforcement PARA CC Weapon modifier.

Report: `local/research/catalog-comparisons/systematic-288-final.json`.
891 accepted and twelve rejected pairs; 329 applicable catalog endpoints.
1,642/1,699 items reviewed, including 721/738 Units.
No pending pair decisions, stale, missing or orphan decisions.

### Systematic checkpoint 289 — concealed assault and biometric command support

Reconciled eight exact Army and Reinforcement occurrences across eight archive
members for Trinitarians versus Raindancers and BCA Magistrates versus Ment Agents.
Distinguished Regular and Irregular Orders, concealed infiltration versus melee
assault, and optional versus inherent Chain of Command with specialist alternatives.

Report: `local/research/catalog-comparisons/systematic-289-final.json`.
893 accepted and twelve rejected pairs; 329 applicable catalog endpoints.
1,646/1,699 items reviewed, including 725/738 Units.
No pending pair decisions, stale, missing or orphan decisions.

### Systematic checkpoint 290 — mimetic Panzerfaust specialists

Reconciled two exact Army occurrences across two archive members for Yě Māo
versus Lupe Balboa. Distinguished mobile firepower and technical specialists
from smoke, disabling support and command succession.

Report: `local/research/catalog-comparisons/systematic-290-final.json`.
894 accepted and twelve rejected pairs; 329 applicable catalog endpoints.
1,648/1,699 items reviewed, including 727/738 Units.
No pending pair decisions, stale, missing or orphan decisions.

### Systematic checkpoint 291 — mercenary medical support

Reconciled 97 exact standard and mercenary occurrences across 46 archive
members for Avicenna versus Cube Jäger, consolidating provenance per member.
Distinguished Doctor (+3), WIP, Immunity (ARM), Regular Orders and resilience
from airborne Paramedic access, Shock immunity and Irregular Orders.

Report: `local/research/catalog-comparisons/systematic-291-final.json`.
895 accepted and twelve rejected pairs; 329 applicable catalog endpoints.
1,650/1,699 items reviewed, including 729/738 Units.
No pending pair decisions, stale, missing or orphan decisions.

### Systematic checkpoint 292 — mercenary command officers

Reconciled 93 exact occurrences across 46 archive members for Hannibal versus
John Hawkwood. Distinguished Tactical Awareness, Strategic Deployment and
Neoterran/White Company command alternatives from resilient combat and command
succession. The O-12 member lacks Hawkwood's weapon ID 110 filter entry;
other pinned members identify it as K1 Sniper Rifle. Empty source weapon
placeholders remain unchanged.

Report: `local/research/catalog-comparisons/systematic-292-final.json`.
896 accepted and twelve rejected pairs; 329 applicable catalog endpoints.
1,652/1,699 items reviewed, including 731/738 Units.
No pending pair decisions, stale, missing or orphan decisions.

### Systematic checkpoint 293 — mercenary mimetic specialists

Reconciled 92 exact occurrences across 46 archive members for Emily Handelman
versus Laxmee. Distinguished Forward Observer, Dogged, Number 2, ranged fire
support and the White Company Chain of Command option from Hacking Device Plus
with Fairy Dust, Minelayer, Pitcher and Cybermine. All referenced source-local
identities and modifiers resolved.

Report: `local/research/catalog-comparisons/systematic-293-final.json`.
897 accepted and twelve rejected pairs; 329 applicable catalog endpoints.
1,654/1,699 items reviewed, including 733/738 Units.
No pending pair decisions, stale, missing or orphan decisions.

### Systematic checkpoint 294 — mercenary mobile assault

Reconciled 107 exact occurrences across 47 archive members for Beasthunters
versus Krakot Renegades. Distinguished Irregular concealed assault and area
denial from Regular/Impetuous direct assault, Berserk and MetaChemistry.
Preserved three army-specific 17-point Beasthunter packages and the Limited
Cover Reinforcement variant. All referenced filter identities resolved.

Report: `local/research/catalog-comparisons/systematic-294-final.json`.
898 accepted and twelve rejected pairs; 329 applicable catalog endpoints.
1,656/1,699 items reviewed, including 735/738 Units.
No pending pair decisions, stale, missing or orphan decisions.

### Systematic checkpoint 295 — mercenary mimetic positioning

Reconciled 98 exact occurrences across 47 archive members for Highlander
Caterans versus Raoul Spector. Distinguished concealed sniper positioning,
Climbing Plus and optional Forward Deployment from airborne or Fireteam
specialist assault, Super-Jump and melee. Preserved the distinct Vipera
Pursuit Force Reinforcement profile. All referenced filter identities resolved.

Report: `local/research/catalog-comparisons/systematic-295-final.json`.
899 accepted and twelve rejected pairs; 329 applicable catalog endpoints.
1,658/1,699 items reviewed, including 737/738 Units.
No pending pair decisions, stale, missing or orphan decisions.

### Systematic checkpoint 296 — irregular motorcycle assault

Reconciled 56 exact occurrences across 46 archive members for Motorized Bounty
Hunters versus Kum Motorized Troops. Distinguished Booty (ReRoll), Limited
Cover and disabling weapons from Dogged, No Cover, smoke and melee. Refreshed
Kum's item review while preserving its existing comparison with Mavericks.
All referenced source-local identities and modifiers resolved.

Report: `local/research/catalog-comparisons/systematic-296-final.json`.
900 accepted and twelve rejected pairs; 329 applicable catalog endpoints.
1,659/1,699 items reviewed, including all 738 Units.
All non-scenario inventory reviewed; 40 scenarios remain pending.
No pending pair decisions, stale, missing or orphan decisions.

### Systematic checkpoint 297 — versioned Annihilation

Reviewed ITS 17 V0.2, ITS 18 2026.09.11 and Core N5.3 Annihilation
as distinct endpoints. ITS 17 uses the pinned shared scenario definition;
ITS 18 uses its revisioned source family; Core composes typed components.
Reused the existing PDF source-ID/file-page provenance format. All six
English and Spanish PDF hashes matched their curated pins. Compared source
text and previously reviewed geometry (see `its-season-database.md`).
Both ITS versions share English scoring, No Quarter and three-round ending;
Core differs at 350 points and has an additional all-Null ending. Preserved
the separate Spanish scoring discrepancies and the ITS 350-point gap.

Report: `local/research/catalog-comparisons/systematic-297-final.json`.
903 accepted and twelve rejected pairs; 329 applicable catalog endpoints.
1,662/1,699 items reviewed; three of 40 scenarios reviewed.
No pending pair decisions, stale, missing or orphan decisions.

### Systematic checkpoint 298 — versioned Cutthroat and Battleground

Compared both ITS versions of Cutthroat and Battleground using four
hash-verified English/Spanish PDFs and previously reviewed geometry.
Cutthroat replaces historical Key Ops objectives with Lieutenant-led
kills; residual Key Ops attribution wording remains a source issue.
Battleground transfers Key Ops awards to near/far Sector scoring.
Retained the bilingual eligibility, Lieutenant-kill and Shasvastii
distinctions without changing curated mission definitions.

Report: `local/research/catalog-comparisons/systematic-298-final.json`.
905 accepted and twelve rejected pairs; 329 applicable catalog endpoints.
1,666/1,699 items reviewed; seven of 40 scenarios reviewed.
No pending pair decisions, stale, missing or orphan decisions.

### Systematic checkpoint 299 — versioned Superiority, Provisioning and Uplink Center

Compared three season-specific mission pairs using four hash-verified
English/Spanish PDFs and previously reviewed geometry. Superiority
transfers its Key Ops point to the fourth Console. Provisioning retains
scoring and geometry but changes English handling of emptied Coffins,
Safe Area recovery and deposition; bilingual contact and Reinforcements
discrepancies remain explicit. Uplink Center retains its mission mechanics
with distinct historical placement and Tactical Support context.

Report: `local/research/catalog-comparisons/systematic-299-final.json`.
908 accepted and twelve rejected pairs; 329 applicable catalog endpoints.
1,672/1,699 items reviewed; thirteen of 40 scenarios reviewed.
No pending pair decisions, stale, missing or orphan decisions.

### Systematic checkpoint 300 — versioned Area of Interest, Outbreak and Last Launch

Compared three season-specific mission pairs using four hash-verified
English/Spanish PDFs and previously reviewed geometry. Area of Interest
retains scoring and contested activation, with historical Reinforcements
and bilingual ARO/INTELCOM differences. Outbreak combines Alpha scoring
and extends Infected separation; Last Launch retains extraction and
ID mechanics with distinct historical context and bilingual wording.

Report: `local/research/catalog-comparisons/systematic-300-final.json`.
911 accepted and twelve rejected pairs; 329 applicable catalog endpoints.
1,678/1,699 items reviewed; nineteen of 40 scenarios reviewed.
No pending pair decisions, stale, missing or orphan decisions.

### Systematic checkpoint 301 — versioned B-Pong, Crossing Lines and Hardlock

Compared three season-specific mission pairs using four hash-verified
English/Spanish PDFs and previously reviewed geometry. B-Pong retains
scoring while current bilingual relocation, diameter, control timing
and Console restrictions differ. Crossing Lines retains scoring and
split deployments but explicitly removes HVT Models in ITS 18.
Hardlock retains Beacon and Console mechanics and bilingual differences.

Report: `local/research/catalog-comparisons/systematic-301-final.json`.
914 accepted and twelve rejected pairs; 329 applicable catalog endpoints.
1,684/1,699 items reviewed; twenty-five of 40 scenarios reviewed.
No pending pair decisions, stale, missing or orphan decisions.

### Systematic checkpoint 302 — versioned Corporate Appropriation, Critical Intervention and Akial Interference

Compared three season-specific mission pairs using four hash-verified
English/Spanish PDFs and previously reviewed geometry. Corporate
Appropriation retains scoring with current bilingual targeting, ADS and
capture differences. The curated Panoply charts agree; historical PDF
text column ordering does not establish a chart change. Critical
Intervention retains asymmetric awards and distinguishes the printed
Defender sum from mutually exclusive objectives, with current Turret
reaction and STR wording differences. Akial Interference retains card
mechanics and the unresolved Emit retry restriction.

Report: `local/research/catalog-comparisons/systematic-302-final.json`.
917 accepted and twelve rejected pairs; 329 applicable catalog endpoints.
1,690/1,699 items reviewed; thirty-one of 40 scenarios reviewed.
No pending pair decisions, stale, missing or orphan decisions.

### Systematic checkpoint 303 — versioned Evacuation

Compared both Evacuation versions using four hash-verified English/Spanish
PDFs and previously reviewed geometry. Extraction scoring, Civilian and HVT
setup, Specialist Console interaction and Operational Learning agree.
Bilingual Classified award, first-round restriction and reactivation
wording differences persist. All sixteen same-name ITS season pairs
have now been reviewed.

Report: `local/research/catalog-comparisons/systematic-303-final.json`.
918 accepted and twelve rejected pairs; 329 applicable catalog endpoints.
1,692/1,699 items reviewed; thirty-three of 40 scenarios reviewed.
No pending pair decisions, stale, missing or orphan decisions.

### Systematic checkpoint 304 — Core Domination, Firefight and Supplies

Reviewed three functional comparisons with current ITS 18 counterparts
using four hash-verified English/Spanish PDFs and previously reviewed
geometry. Domination versus Superiority distinguishes positive ties,
exclusive versus bilateral Console credit and learning modifiers.
Firefight versus Cutthroat distinguishes Specialist and Lieutenant
incentives, tactical overlays and endings. Supplies versus Provisioning
distinguishes direct Specialist pickup, Tech-Coffin extraction, Safe
Area scoring and carrying rules. Refreshed the three existing ITS item
reviews after their candidate sets expanded.

Report: `local/research/catalog-comparisons/systematic-304-final.json`.
921 accepted and twelve rejected pairs; 329 applicable catalog endpoints.
1,695/1,699 items reviewed; thirty-six of 40 scenarios reviewed.
No pending pair decisions, stale, missing or orphan decisions.

### Systematic checkpoint 305 — remaining ITS 18-exclusive Scenarios

Completed the four outstanding Scenario reviews using both hash-verified
ITS 18 language PDFs and previously reviewed geometry. Data-Harvest
versus Provisioning compares extraction, carriage, delivery and denial.
Double Bind versus Corporate Appropriation compares destructible
objectives, automated defenses and objective eligibility. Neutralization
versus The Dig compares transported Tech neutralization with remote
analysis and direct interaction. Refreshed both existing affected item
reviews after their candidate sets expanded.

Report: `local/research/catalog-comparisons/systematic-305-final.json`.
924 accepted and twelve rejected pairs; 329 applicable catalog endpoints.
1,699/1,699 items reviewed; all 40 scenarios reviewed.
No pending pair decisions, stale, missing or orphan decisions.

The systematic research inventory is complete. This does not imply
exhaustive all-pairs coverage or runtime publication: applicability and
publication remain separate reviewed decisions.

### Incremental migration — ITS 16 and Survival Horror

After Scenario Skill consolidation, the inventory contains 1,728 items.
The scoped fingerprint migration first restored 853 Army expansion item
reviews and 506 pairs using the matched normalized Army exports.

Reconstructed the pre-integration endpoint fingerprint algorithm from
commit `380657940f5d1c12bcd84b4082e0203fec39678d`, applying its exact
legacy publication pins to the current read models. Restored only decisions
whose original endpoint evidence was reproduced, whose comparison scope
and mappings remained unchanged, and whose dependent decisions resolved.
Verified all six original Core/ITS 17/ITS 18 PDF hashes. The ITS 17
collection-title changes were normalized solely for the legacy check;
CivEvac/Casevac classification changes were not normalized away. The older
shared-library checksum did not match the current file, but Git showed
no library change from the pre-integration commit and the reconstructed
legacy Scenario fingerprints matched.

The proposal matched 830 prior non-expansion endpoint fingerprints.
Applied 519 fingerprint-only changes: 170 catalog, 67 semantic and 36
Scenario item reviews, 144 pair reviews and 102 applicability decisions.
No comparison descriptions, evidence locators or dispositions changed.

Final report: `local/research/catalog-comparisons/incremental-reconciled-final.json`.
1,674/1,728 reviewed; 908 accepted and twelve rejected pairs, sixteen
stale pairs; all 329 applicability decisions current. No missing or
orphan decisions. Remaining work: 21 stale Skill items and four stale
Evacuation/Outbreak Scenario versions; five new Skill items and 24 new
Scenarios. Review the changed families and affected neighbors, then the
new Scenarios and Skills, including new cross-version candidates.

### Incremental review — changed Scenario Skills and existing pairs

Reconciled the fourteen changed Skill families, seven comparison neighbors
and four Evacuation/Outbreak Scenario versions against the pinned ITS 16, 17
and 18 sources. All sixteen stale comparison pairs were reviewed, with
version-specific declaration types, activation and extraction procedures,
Bonuses, objective handling and scoring distinctions retained. Added ITS 16
source locators and clarified historical ITS 17/18 comparison scope; corrected
older ITS 17 section labels that had named ITS 18-only Scenarios. Refreshed
the 25 dependent item fingerprints using the regenerated pair ledger.

Final report: `local/research/catalog-comparisons/incremental-scenario-skill-final.json`.
1,699/1,728 reviewed; 924 accepted and twelve rejected pairs; all 329
applicability decisions current. No stale or missing candidate decisions.
The remaining inventory is the 24 new Scenarios and five new Scenario Skills;
the existing-pair reconciliation does not replace targeted discovery of new
cross-version or functional comparisons.

### Incremental ITS 16 Direct Action comparisons

Reviewed ITS 16 V0.2 Annihilation, Battleground and Cutthroat against their
ITS 17 and ITS 18 counterparts, plus Core N5.3 Annihilation. Reused the
existing pinned later-publication evidence and checked ITS 16 English file
pages 61–66 and Spanish file pages 60–65.

- Annihilation: matching bilingual 1/3/4 survival awards, shared ITS 350-point
  gap, distinct Core bands and all-Null ending, and no explicit ITS 16
  Reinforcements suitability declaration.
- Battleground: historical 1/3/4 Sector awards and exclusive Kill/Threaten Key
  Ops awards versus ITS 18 Sector-only scoring; distinct Shasvastii wording
  and bilingual REM/VH exclusion.
- Cutthroat: historical Key Ops scoring versus ITS 18 Lieutenant-led kills;
  both ITS 16 languages retain former-Lieutenant kill attribution and REM/VH
  exclusion.

Seven new pairs accepted and seven previously reviewed endpoints refreshed.
Final report:
`local/research/catalog-comparisons/incremental-its16-direct-action-final.json`.
Coverage: 1,702/1,728 reviewed (43/64 Scenarios), 931 accepted and twelve
rejected pairs, 329 current applicability decisions, no stale or missing
candidates. The remaining 26 items are new inventory; no unrelated reviews
were reopened.

### Incremental ITS 16 Quadrant and Antenna comparisons

Reviewed ITS 16 Superiority and Uplink Center against their ITS 17 and
ITS 18 counterparts, plus Core N5.3 Domination. Reused the established
later-publication evidence and checked ITS 16 English file pages 67–70
and Spanish file pages 66–69. Native PDF inspection confirmed the maps
on English pages 68 and 70 and Spanish pages 67 and 69.

- Superiority: bilateral Console hacking, fixed Hacker Bonus, historical
  Dominant Key Ops scoring and Core's positive-tie/exclusive-credit rules.
- Uplink Center: fixed Engineer/Hacker Bonus, independent activation and
  physical control, and bilingual diagram-confirmed 4-inch/10 cm Antenna
  offsets at 150 points versus 6 inches in the later seasons.

Five new pairs accepted and five previously reviewed endpoints refreshed.
Final report:
`local/research/catalog-comparisons/incremental-its16-control-final.json`.
Coverage: 1,704/1,728 reviewed (45/64 Scenarios), 936 accepted and twelve
rejected pairs, 329 current applicability decisions, no stale or missing
candidates. The remaining 24 items are new inventory.

### Incremental ITS 16 Beacon and extraction comparisons

Reviewed B-Pong, Evacuation and Last Launch against both later-season
counterparts. Checked ITS 16 English file pages 20–21, 30–31 and 41–43,
Spanish pages 22–23, 40–41 and 57–59, and all six original diagram pages.
Reused the established later-season evidence.

- B-Pong: Trooper-relative relocation, bilingual path wording and activation
  declaration/retry restrictions. Both ITS 16 maps show 8/12/12-inch-equivalent
  rear zones instead of the English table's 12/16/16 inches; both 150-point
  maps show a 4-inch/10 cm exclusion half-width instead of the 2-inch/5 cm
  prose. The existing curated configuration was not changed in this audit.
- Evacuation: historical HVT/Classified scoring, fixed Forward Observer Bonus
  and explicit bilingual first-round extraction restriction. The maps support
  the same Civilian and Console placement as the later versions.
- Last Launch: shared ID and extraction sequence, Peripheral scoring ambiguity,
  and English 8/12/12-inch deployment depths versus Spanish 30/40/40 cm
  force-table entries and 30 cm diagram labels. Drawn zones match the English
  proportions; no geometry change was made.

Six new pairs accepted and six previously reviewed endpoints refreshed.
Final report:
`local/research/catalog-comparisons/incremental-its16-extraction-final.json`.
Coverage: 1,707/1,728 reviewed (48/64 Scenarios), 942 accepted and twelve
rejected pairs, 329 current applicability decisions, no stale or missing
candidates. All eight direct ITS 16 counterparts have now been reviewed.

### Incremental ITS 16 functional comparisons: Antennas, plague and capture

Reviewed Acquisition, Biotechvore and Capture and Protect against the
closest functional neighbors, rather than treating shared actions or
objectives as evidence of mission equivalence. Checked the bilingual ITS 16
mission text and six diagram pages (EN 19, 23 and 25; ES 19, 25 and 30),
with the existing later-season evidence retained.

- Acquisition: all three Uplink Center versions share Antenna activation
  and control and Tech-Coffin scoring. Acquisition adds a Classified
  Objective and player-placed QAZ Creatures. Both original maps confirm
  4-inch/10 cm Antenna offsets at 150 points, matching ITS 16 Uplink Center.
- Biotechvore: Annihilation shares survival thresholds but not scoring;
  Panic Room shares plague and deployment mechanics but uses progressive
  hazard areas and protective Antennas. Both Biotechvore diagrams confirm
  fixed 8/16-inch Plague Areas and 4/8-inch Deployment Zones.
- Capture and Protect: Hardlock shares Beacon pickup and control; Corporate
  Appropriation shares capture and return objectives. Retain the distinct
  scoring, activation prerequisites, Prototype destruction, QAZ, Hazmat
  Ops and INTELCOM provisions rather than assuming equivalent mechanics.

Nine new pairs accepted and eight previously reviewed endpoints refreshed.
Panic Room remains pending its own broader functional review.
Final report:
`local/research/catalog-comparisons/incremental-its16-functional-final.json`.
Coverage: 1,710/1,728 reviewed (51/64 Scenarios), 951 accepted and twelve
rejected pairs, 329 current applicability decisions, no stale or missing
candidates.

### Incremental ITS 16 Classified and Lieutenant comparisons

Reviewed Countermeasures, Highly Classified and Decapitation using
bilingual ITS 16 mission text and six diagram pages (EN 27, 29 and 40;
ES 35, 37 and 21), retaining the established later-season evidence.

- Countermeasures and Highly Classified: distinguish the replenished
  three-card Current Mission Objective pool from four fixed public Main
  objectives, private Secondary selection and Secure HVT substitution.
  Both differ from Akial Interference's round-based Common objectives
  and central Antenna cancellation/replacement actions.
- Decapitation: all three Cutthroat versions share comparative Army Points
  and Lieutenant elimination awards. Decapitation instead rewards hostile
  Designated Targets and retains ambiguous Lieutenant Null State timing
  in both languages; the English mission ending omits the explicit
  three-round limit stated in Spanish.
- The inspected diagrams confirm Countermeasures' 4/8-inch exclusion
  half-widths and 8/12-inch deployment depths, Highly Classified's
  8/12-inch depths, and Decapitation's 12/16-inch depths.

Eight new pairs accepted and five previously reviewed endpoints refreshed.
Final report:
`local/research/catalog-comparisons/incremental-its16-classified-final.json`.
Coverage: 1,713/1,728 reviewed (54/64 Scenarios), 959 accepted and twelve
rejected pairs, 329 current applicability decisions, no stale or missing
candidates.

### Incremental ITS 16 combat, environmental and Sector comparisons

Reviewed Firefight, Frostbyte and Frontline using bilingual ITS 16 mission
text and six original diagram pages (EN 33, 36 and 38; ES 56, 33 and 46),
retaining the established evidence for Core and later-season counterparts.

- Firefight: compare Core Firefight, all three Cutthroat versions and both
  Corporate Appropriation versions. Preserve elimination scoring differences,
  Designated Landing Area, Panoply acquisition and QAZ; the bilingual maps
  confirm edge-touching 150-point outer Panoplies.
- Frostbyte: compare both Crossing Lines versions, distinguishing the central
  Exclusion Zone, Dead Zones, Heating Units and Killer Cold from exchanged
  deployment strips and reversible Antenna objectives. Retain the existing
  source-backed geometry reconciliation.
- Frontline: compare all three Battleground versions. Shared end-game
  Sector geometry and domination differ in scoring, Classified Objectives,
  INTELCOM Support and Control and QAZ.

Eleven new pairs accepted and eleven previously reviewed endpoints refreshed.
Final report:
`local/research/catalog-comparisons/incremental-its16-combat-final.json`.
Coverage: 1,716/1,728 reviewed (57/64 Scenarios), 970 accepted and twelve
rejected pairs, 329 current applicability decisions, no stale or missing
candidates.

### Incremental ITS 16 server, room and supply comparisons

Reviewed Mindwipe, Panic Room and Supplies using bilingual ITS 16 mission
text and six original diagram pages (EN 46, 49 and 52; ES 28, 49 and 52),
retaining established later-season and Core evidence.

- Mindwipe: Double Bind and both Critical Intervention versions share
  activation or server-related objectives, but Mindwipe has irreversible
  Console activation, Rogue AI identification and nonrepairable Servers.
- Panic Room: compare all three Last Launch versions, distinguishing
  room domination, Essential Personnel, expanding plague and protective
  Antennas from Tower extraction. Retain the earlier Biotechvore pair.
- Supplies: compare both Provisioning versions and Core Supplies; preserve
  Specialist extraction, carrying limits, control, different scoring,
  fixed Doctor/Paramedic Bonus and INTELCOM Counterespionage.

Nine new pairs accepted and nine previously reviewed endpoints refreshed.
Final report:
`local/research/catalog-comparisons/incremental-its16-server-room-supply-final.json`.
Coverage: 1,719/1,728 reviewed (60/64 Scenarios), 979 accepted and twelve
rejected pairs, 329 current applicability decisions, no stale or missing
candidates.

### Incremental ITS 16 final mission comparisons

Reviewed Supremacy, The Armory and Unmasking using bilingual ITS 16
mission text and six original diagram pages (EN 54, 57 and 60; ES 54, 44
and 39), retaining established later-season and Core evidence.

- Supremacy: all three Superiority versions and Core Domination share
  Quadrant and Console scoring. Preserve positive ties, independent
  hacking credit, the Spanish Move-only Hacker Bonus discrepancy,
  QAZ Creatures and INTELCOM Provisions.
- The Armory: Panic Room shares central-room domination; Firefight and
  both Corporate Appropriation versions share Panoply mechanics. Retain
  closed Narrow Gates, the separate opening action, and bilingual
  INTELCOM timing and wording differences.
- Unmasking: Decapitation, Mindwipe and Uplink Center share hostile-target
  or activation mechanics, but private HVT designation, decoy revelation
  and reversible Console control remain distinct.

Eleven new pairs accepted and eleven previously reviewed endpoints refreshed.
All 23 ITS 16 missions have now received item reviews.
Final report:
`local/research/catalog-comparisons/incremental-its16-final-missions-final.json`.
Coverage: 1,722/1,728 reviewed (63/64 Scenarios), 990 accepted and twelve
rejected pairs, 329 current applicability decisions, no stale or missing
candidates. Survival Horror and five catalog items remain.

### Incremental comparison audit completion

Reviewed Survival Horror and five newly distinct scenario-local Skills
using the bilingual pinned publications and the established comparison
evidence for the existing endpoints.

- Open Spec-Box versus Use Panoply: automatic single-use opening versus
  Short Skill acquisition, distinct reward procedures and reuse limits.
- Repair Extraction Antenna versus Activate Antenna: cooperative cumulative
  repairs and contact modifiers versus mission-specific activation.
- Connect Console and Open the Armory Gates versus Activate Console:
  distinct irreversible Heating Unit selection and simultaneous gate opening.
- Data Erasure versus Trinity: scenario-specific Server damage versus
  Core anti-Hacker offense, with different targets, range and damage.
- Survival Horror: rejected Panic Room as a thematic rather than functional
  comparison. Retain the distinct cooperative victory, equipment progression,
  respawn and Slasher procedures and documented bilingual discrepancies.

Five new pairs accepted, one rejected and five existing endpoints refreshed.
Final report: `local/research/catalog-comparisons/incremental-final.json`.
All 1,728 items are reviewed: 321 catalog, 853 expansion, 453 semantic,
37 supporting and 64 Scenarios. There are 995 accepted and 13 rejected
pairs, with all 329 applicability decisions current. No outstanding item
or candidate reviews remain. Runtime projection and publication are separate
implementation tasks.

### Scenario publication reconciliation — 2026-12-06

The Specialist Troops consolidation reopened 54 Scenario item reviews and
70 Scenario pair decisions. Compared every resolved configuration from the
exact six runtime databases at `d74a2de19e098c4b2bdd302fc367a980c57312e1`
against the current set; historical fingerprints reproduced all 64 accepted
item dispositions. The only changed mission evidence was the 46 standard
Specialist Troops inclusions, their new citations and publication content
identities. The seven qualifiers, contextual restrictions and original
source pins were preserved; all other mission facts and FAQ evidence matched.
Eight additional item reviews reopened through affected comparison neighbors.

Refreshed 70 pair and 54 item fingerprints, preserving every disposition,
description, rationale and source locator. The 64 Scenario reviews are
current: 63 with accepted comparisons, one reviewed without a useful
comparison (Survival Horror). The projection accepts 90 unordered pairs
across 63 exact Scenario versions. No unrelated review was refreshed.
The local reconciliation evidence is retained in
`local/research/catalog-comparisons/scenario-reconciliation-proposal-20261206.json`.
The rebuilt publication passed the exact embedded-projection audit
(`local/research/catalog-comparisons/scenario-publication-accepted-20261206.json`),
including all 90 bidirectional Scenario pairs and 153 existing catalog pairs.
The Scenario API and shared Compare browser checks passed after correcting
an asynchronous navigation assertion; eight representative visual capture
combinations passed. Other stale comparison domains remain separate backlog work.

## Initial candidate discovery

The following groups were identified from the existing primary and supporting
interaction inventory and selected curated records. They are **research
candidates**, not assertions of equivalence or complete sets of accepted pairs.
For each group, review the discriminating questions. Do not construct a clique
of links between every listed member.

| Functional area | Candidate concepts | Distinguishing questions |
| --- | --- | --- |
| Airborne deployment | Combat Jump, Parachutist, Controlled Jump | Entry location, roll, failure, variants; distinguish support from alternatives |
| Advanced deployment | Forward Deployment, Infiltration, Strategic Deployment, Minelayer, Hidden Deployment, Impersonation | Deployment distance, timing, risk, visibility, additional objects |
| Concealment and deception | Camouflage, Mimetism, Decoy, Holomask, Holoprojector, Impersonation, Hidden Deployment, Cybermask | Marker versus Model, identity, detection, modifiers, reveal conditions |
| Detection and countermeasures | Discover, Sensor, Biometric Visor, Multispectral Visor, Sixth Sense, Combat Instinct, Albedo | Valid targets, detection rolls, bypassed restrictions versus direct interaction |
| Movement | Move, Cautious Movement, Climb, Climbing Plus, Jump, Super-Jump, Terrain, Aerial, Motorcycle, AI Motorcycle | Movement geometry, action cost, ARO exposure, terrain and contact restrictions |
| Recovery | Doctor, Engineer, Paramedic, MediKit, GizmoKit, Regeneration, Tech-Recovery, Technorganic, Protheion | VITA/STR, actor and target, roll, healing, state recovery, failure |
| Survival | Dogged, No Wound Incapacitation, Remote Presence, Shasvastii, Escape System, Explode, Immunity | Continued action, damage thresholds, healing, scoring, state transition |
| Cover and protection | Cover, Limited Cover, No Cover, Nanoscreen, Deployable Cover, Sapper, Foxhole, ECM, Firewall, SymbioMate | Source of protection, affected rolls, timing and expendability |
| Resolve and command | Courage, Religious Troop, Warhorse, Chain of Command, Lieutenant, Mnemonica, Strategos, Inspiring Leadership, Counterintelligence | Guts, Retreat, command continuity, Orders and strategic restrictions |
| Orders | Regular, Irregular, Impetuous, Tactical Awareness, NCO, Lieutenant, Order Pool, Coordinated Orders | Order generation, eligibility, expenditure and group scope |
| Reactive fire | Total Reaction, Neurocinetics, Enhanced Reaction, Suppressive Fire, Sixth Sense | Active/reactive distinction, Burst, range and declaration constraints |
| Attack methods | BS Attack, CC Attack, Intuitive Attack, Speculative Attack, Triangulated Fire, Forward Observer, Guard, Berserk | Targeting, LoF, attributes, roll modifiers, declaration and range |
| Attack modifiers | Marksmanship, Mimetism, X Visor, MSV, Martial Arts, Natural Born Warrior, Surprise Attack | Actor, opponent, conditional MODs versus ability substitution |
| Hacking infrastructure | Hacker, Hacking Device, Hacking Device Plus, Killer Hacking Device, EVO Hacking Device, Repeater, Deployable Repeater, FastPanda, Pitcher | Program access, access area, deployable placement, direct versus granted capability |
| Hacking effects | Carbonite, Oblivion, Spotlight, Total Control, Trinity, Zero Pain, Cybermask, Fairy Dust, Assisted Fire, Enhanced Reaction | Valid targets, resulting state, opposition, supportware and duration |
| Immobilization and control | Immobilized-A, Immobilized-B, Isolated, Disconnected, Possessed, Sepsitorized, Stunned, Targeted | Prohibited actions, control, cancellation and eligibility |
| Deception states | Camouflaged, Hidden Deployment, Holoecho, HoloMask, Decoy, Impersonation-1, Impersonation-2 | Representation, enemy information and reveal/cancellation |
| Incapacitation states | Normal, Unconscious, Dead, Retreat, Engaged, Prone, Foxhole | Null effects, order contribution, movement and scoring |
| Ammunition | Normal, AP, DA, EXP, T2, Shock, E/M, PARA, Stun, Smoke, Eclipse | Saves, attribute changes, Wounds, states, Criticals, visibility |
| Template and target rules | Direct Template, Impact Template, Targetless, Indiscriminate, Intuitive Attack, Speculative Attack | Roll, template placement, target, LoF and friendly-model constraints |
| Weapon resource rules | Disposable, Non-Reloadable, Unloaded, Reload, Baggage | Expenditure, replenishment, scope and exceptions |
| Deployables | Deployable, Perimeter, Boost, Mines, Cybermine, Chest Mine, Crazykoala, Madtraps, WildParrot, Drop Bears, Mine Dispenser | Deployment, concealment, trigger, movement, Dodge/Reset and effects |
| Weapon families | Rifles, MULTI weapons, Pistols, Chain Rifle/Chain-colt, Flamethrowers, CC Weapons, Sepsitor/Sepsitor Plus | Exact profiles, modes, range, Burst, saving attribute and ammunition |
| Visibility | Low, Poor, Zero Visibility and White Noise Zones, Smoke, Eclipse, MSV, Albedo | Visibility restrictions, modifiers, exceptions, LoF and duration |
| Fireteams and Peripherals | Duo, Haris, Core; Peripheral subtypes; Number 2, FT Master | Composition, activation, benefits, membership, control and scope |
| Scenario mechanics | Specialist Troops, objective interactions, supply-box rules, season-specific Skills | Shared purpose versus mission-specific requirements and scoring |

Also review remaining vocabulary (Attributes, Training, Labels, information
terms and army-building concepts) for player-confusable distinctions. The
initial grouping is not a disposition of every item; coverage must be measured
against the generated current inventory.

## First comparison drafts

These editorial drafts were checked against existing reviewed records in
[`n5-core-v5.3.json`](../data/curated/rules/n5-core-v5.3.json).
The cited source locators below are inherited from those records. The
underlying original sources and applicable FAQ have not been independently
rechecked for these new comparison texts in this pass; all remain pending
final comparison review.

### Combat Jump and Parachutist

Both allow a Trooper to remain off-table and enter play during its Active Turn.
Combat Jump attempts a PH Roll to land on an eligible surface, with a fallback
to its own Deployment Zone edge on failure. Parachutist enters from an eligible
table edge without a Roll; entering the enemy Deployment Zone requires its
specific Deployment Zone variant.

- IDs: `skill:combat-jump`, `skill:parachutist`.
- Evidence: N5 v5.3 PDF pp. 89 and 105; Wiki revisions 3456 and 4047.
- Distinction: entry geometry and risk; variant scope is essential.

### Dogged and No Wound Incapacitation

Both allow a Trooper entering Unconscious State to keep acting. Dogged lasts
until the end of that Player Turn and prevents healing, after which the Trooper
dies; No Wound Incapacitation has no such turn-end limit and permits recovery.
Another Wound while either is active causes death.

- IDs: `skill:dogged`, `skill:no-wound-incapacitation`.
- Evidence: Wiki revisions 3071 and 3813; N5 v5.3 PDF p. 104 (NWI).
- Distinction: duration, recovery eligibility and shared failure condition.

### Doctor and Paramedic

Both provide ways to recover Unconscious Troopers. Doctor normally uses the
user's WIP Roll in Silhouette contact with a VITA target, while Paramedic is
an automatic Skill granting a MediKit for recovery of eligible allies.

- IDs: `skill:doctor`, `skill:paramedic`, `equipment:medikit`.
- Evidence: N5 v5.3 PDF p. 90; Wiki revision 3119 (Paramedic).
- Review the MediKit definition and Doctor exceptions before finalizing a
  fuller contrast of roll, distance and eligible targets.

## Proposed publication contract

Use one reviewed comparison per unordered pair, with explicit semantic
endpoints, concise self-contained shared-purpose and difference prose,
applicability, evidence from both sides and review state. Use a group when
several variants share a genuine comparison axis and separate pairs would
repeat the same explanation. Derive navigation in both directions from the
same authored content; never infer additional pairwise or transitive relations
from group membership. Prefer typed references and canonical route resolvers.
Do not turn comparisons into gameplay rules, filtering equivalence, or
assertions of interchangeable Army options.

Keep comparison-specific prose separate from canonical rule definitions and
directional mechanical edges. The precise storage shape is pending the audit;
reuse existing composition, citation, text-link and build-validation mechanisms
where appropriate. Weapons require an explicit family/profile distinction
and authoritative profile facts, not guessed statistics from names.

On applicable detail pages, propose a compact **Compare with** section with
linked canonical names and one or two short sentences, using the same text
from either endpoint. Do not repeat full rule summaries or duplicate a
comparison already clearly presented in a family/level table. Keep existing
Related rules semantics intact and show both sections only if each adds value.
Omit empty sections. Preserve mobile layout, accessibility, valid contextual
destinations and source visibility.

Validate unique unordered pairs/groups, endpoint and scope resolution,
source references, text links, deterministic reverse projections, missing
or changed sources and no leakage into mechanical relations. Add representative
API and browser acceptance for both directions, cross-domain cases, variants,
group display and empty or unresolved items. Publication remains pending
audit review and implementation.
