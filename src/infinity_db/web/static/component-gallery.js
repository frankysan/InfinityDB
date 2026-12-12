import { developerModeEnabled } from "./preferences.js";
import { ruleTag } from "./maintained-text.js";
import { skillCategoryBadge } from "./skill-categories.js";
import { equipmentReferenceArticle, skillReferenceArticle, stateReferenceArticle } from "./rules-reference.js";
import { unitUsageDisclosure, unitUsageTable } from "./unit-list.js";
import { setupCard, markerCard } from "./scenario-setup.js";
import { appendObjectiveGrid } from "./scenario-objectives.js";

const gallery = document.getElementById("component-gallery");
const disabled = document.getElementById("gallery-disabled");

function syncVisibility() {
  const enabled = developerModeEnabled();
  gallery.hidden = !enabled;
  disabled.hidden = enabled;
}
window.addEventListener("developermodechange", syncVisibility);
syncVisibility();

const sampleUnits = [
  { id: 401, public_slug: "zeros", name: "Zeros", source_ids: [401], armies: [] },
];
document.getElementById("gallery-unit-usage").append(unitUsageTable(sampleUnits, "Sample Unit usage"));

const categories = [
  ["automatic", "Automatic"],
  ["deployment-skill", "Deployment Skill"],
  ["basic-short-skill", "Basic Short Skill"],
  ["short-skill", "Short Skill"],
  ["long-skill", "Long Skill"],
  ["aro", "ARO"],
].map(([id, name]) => ({ id, name }));
document.getElementById("gallery-skill-types").append(...categories.map((category) =>
  skillCategoryBadge(category)
));
document.getElementById("gallery-tags").append(
  ruleTag("Movement", "label", {
    href: "/labels/movement", description: "Example Label preview.",
  }),
  ruleTag("Anti-materiel", "trait", {
    href: "/traits/anti-materiel", description: "Example Trait preview.",
  }),
  ruleTag("Plasma", "weapon-property", {
    href: "/glossary#weapon-property-plasma", description: "Example Weapon Property preview.",
  }),
);
const profileTags = document.getElementById("gallery-profile-tags");
for (const [label, variant] of [
  ["Army", "default"],
  ["Mercenary", "mercs"],
  ["Spec-Ops", "specops"],
  ["Team Operations", "teamops"],
  ["Reinforcements", "reinforcement"],
]) {
  profileTags.append(ruleTag(label, "availability", {
    variant,
    description: `Army occurrence classification: ${label}.`,
  }));
}
for (const [label, variant] of [["Surface", "surface"], ["Deepspace", "deepspace"]]) {
  profileTags.append(ruleTag(label, "division", {
    variant,
    description: `Profile characteristic: ${label}.`,
  }));
}
const definition = skillReferenceArticle({
  kind: "skill",
  name: "Example Skill",
  skill_types: [categories[3], categories[5]],
  labels: [{ name: "Example label", description: "Illustrative qualifier." }],
  summary: "Illustrative description for layout review, not a game rule.",
  facts: {
    requirements: ["First example requirement.", "Second example requirement."],
    effects: ["Example effect with **emphasized text**.", "A longer line to demonstrate wrapping on narrow screens."],
    restrictions: ["Example restriction."],
    clarifications: ["An illustrative clarification outside the definition card."],
    sourceNotes: ["Illustrative source uncertainty linked from the example restriction.", "Illustrative source context.", "Illustrative reviewed interpretation of the example requirement."],
    sourceNoteAnnotations: [
      { status: "needs-verification", targets: [{ field: "restrictions", index: 0 }] },
      { status: "context", targets: [] },
      { status: "reviewed-resolution", targets: [{ field: "requirements", index: 0 }] },
    ],
  },
  display_relations: [{
    presentation: {
      label: "Example relationship", group_id: "example", group_label: "Mechanics",
      group_order: 0, relation_order: 0,
    },
    record: { name: "Example related rule" },
  }],
  citations: [{ source_title: "Illustrative rulebook", page: 12 }],
}, {
  titleTag: "h3",
  comparisons: [{
    name: "Example comparison", href: "/skills/reset",
    description: "Illustrative comparison text demonstrating the shared responsive layout.",
  }],
});
const usage = document.createElement("section");
usage.className = "detail-group reading-width usage-section-group";
const heading = document.createElement("h3");
heading.className = "detail-heading";
heading.textContent = "Uses";
usage.append(heading, unitUsageDisclosure(
  { units: sampleUnits, source_variant: { kind: "named", label: "Illustrative variant" } },
  "Example Skill variant", "Sample usage disclosure", "h3",
));
definition.insertBefore(usage, definition.querySelector(":scope > .skill-reference-sources"));
document.getElementById("gallery-definition").append(definition, stateReferenceArticle({
  kind: "state",
  name: "Example State",
  labels: [{ name: "Example label", description: "Illustrative qualifier." }],
  summary: "Illustrative State description, not a game rule.",
  facts: {
    requirements: ["Example activation condition."],
    effects: ["Example effect.", "Example cancellation condition."],
    restrictions: ["Example restriction."],
    stateSections: { cancellation: [["effects", 1]] },
  },
  citations: [{ source_title: "Illustrative rulebook", page: 13 }],
}, { titleTag: "h3" }), equipmentReferenceArticle({
  kind: "equipment",
  name: "Example Equipment",
  summary: "Illustrative passive Equipment description, not a game rule.",
  facts: {
    effects: ["Example effect."],
    restrictions: ["Example restriction."],
  },
  citations: [{ source_title: "Illustrative rulebook", page: 14 }],
}, { titleTag: "h3" }));

// Component families describe visual intent rather than treating every utility,
// pseudo-state or breakpoint as a separate element. The selector inventory below
// is read from the actual served CSS, so new classes cannot silently disappear.
const galleryFamilies = [
  {
    "id": "type",
    "title": "Typography and section hierarchy",
    "pattern": "eyebrow|intro(?:--.*|-copy)?|detail-heading.*|detail-fact-heading.*|detail-copy|detail-source|detail-list|metadata-line|section-heading.*|section-index|small-label|rule-prose|desktop-break|noscript",
    "purpose": "Establish the reading hierarchy without page-specific font sizes or colors.",
    "primary": "Page introductions, section headings, reference prose and metadata on all pages.",
    "notes": [
      "Page title and eyebrow — identify the page and its domain; the live introduction above is the standard example.",
      "Section heading and fact heading — distinguish major sections from the individual facts within them.",
      "Primary prose, secondary copy and inline links — communicate gameplay content, then supporting context.",
      "Source citation, technical identifier and inline code — identify evidence and machine-readable values without competing with rules text."
    ]
  },
  {
    "id": "surface",
    "title": "Surfaces and cards",
    "pattern": "surface.*|card-grid|catalog-card.*|content-frame|paired-grid|section-stack.*|detail-group|reading-width|catalog-width|reference-detail-content|reference-detail-section|catalog-list-(?:body|intro)|catalog-groups?|catalog-category-row|main-detail|results|detail-section",
    "purpose": "Provide canonical containers, spacing, header and body treatments.",
    "primary": "Ordinary content panels, catalog entries, rule detail sections and responsive card collections.",
    "notes": [
      "Default, Subtle, Raised and Highlighted — choose the appropriate emphasis; clipping is a layout modifier, not another visual card style.",
      "Surface headings — Oxanium at the shared body-size tier, distinguished by font family and weight. The header must not appear smaller than its content.",
      "Reference card — the canonical rule-definition surface, with the explicit reference title size variant.",
      "Catalog cards — a heading, description and aligned action footer for peer entries. Different content lengths are not separate styles.",
      "Card grid, paired grid, reading width and section stack — reusable geometry for arranging those elements. The compact section stack explicitly selects a smaller gap; children retain their standard styling."
    ]
  },
  {
    "id": "list",
    "title": "Divided collections",
    "pattern": "divided-list.*|search-(?:domain|result)|reference-usage-(?:group|list)|catalog-tag",
    "purpose": "Separate peer entries with shared dividers or tiles instead of individually designed cards.",
    "primary": "Glossary-like reference collections, search results and usage lists.",
    "notes": [
      "Divided list — contiguous definitions with aligned metadata.",
      "Result tiles — compact links with a domain label; wrap rather than overflow."
    ]
  },
  {
    "id": "tag",
    "title": "Tags and reference previews",
    "pattern": "detail-badges|badge|status-badge.*|skill-category.*|rule-tag.*|maintained-.*",
    "purpose": "Make semantic categories and reference previews recognizable across the application.",
    "primary": "Skill timing, Labels, Traits, Weapon Properties, Army availability, divisions, source status and linked rule text.",
    "notes": [
      "Timing badges — distinguish Automatic, Deployment, Basic Short, Short, Long and ARO. An unclassified badge is reserved for unknown timing.",
      "Semantic tags — distinguish Labels, Traits and Weapon Properties while preserving their reference destinations.",
      "Availability and division tags — identify Army occurrence classifications and profile characteristics using the same outlined tag geometry and typed previews on Unit detail pages.",
      "Status badges — warnings and muted historical information; these are not rule categories.",
      "Source-status tags — a linked Uncertain, Reviewed or Context tag opens the shared source-note card. Fact-specific tags sit beside the affected clause; whole-Skill notes link from the titlebar.",
      "Objective tags — maximum OP in the titlebar, distinct scoring timing and any per-round limit inside the card. See the Scenario objectives examples.",
      "Maintained references — dotted links and contextual tooltips; previews compose the Standard raised surface with a compact radius and stronger border for legibility. Review-needed indicators identify unresolved source text."
    ],
    "sample": "<div class=\"surface\"><div class=\"surface-body surface-body--compact\"><div class=\"detail-badges\"><span class=\"skill-category-badge skill-category-badge--unclassified\">Unclassified</span><span class=\"status-badge status-badge--warning\">Warning</span><span class=\"status-badge status-badge--muted\">Historical</span><span class=\"badge\">Generic label</span></div><p class=\"detail-copy\"><a class=\"maintained-reference\" href=\"/skills/dodge\">Linked reference</a> · <span class=\"maintained-review-needed\">Review needed</span> · <span class=\"maintained-distance\">4″</span></p></div></div>"
  },
  {
    "id": "controls",
    "title": "Controls and states",
    "pattern": "configuration.*|field.*|filters.*|filter-(?:primary|secondary)-row|filter-row|search-(?:field|input|form)|button(?:-primary|-quiet|--.*)?|checkbox-control|state-.*|spinner|disclosure-.*|fact-.*|pagination.*|page-controls|button-page|page-results-summary|is-active",
    "purpose": "Provide predictable interaction, information density and feedback without route-specific control styling.",
    "primary": "Search, catalog filters, setup selection, expandable information, key/value facts and asynchronous collections.",
    "notes": [
      "Search/select fields, paired fields and field/action rows — align the label, editable control and associated action.",
      "Checkbox and primary/quiet/disabled buttons — indicate choices, action priority and unavailable actions.",
      "Configuration panel and inline configuration — retain a selection with its description or section heading.",
      "Technical facts and statistic grids — align label/value rows or compact attributes, including wrapping labels.",
      "Disclosure — native expandable supplemental content, including heading metadata.",
      "Inset and compact body, ruled panels and section stacks — shared spacing and separators.",
      "Supplementary notes — contextual information before or after a panel's main content.",
      "Empty, error, loading and selection-required states — distinguish the current state from the actual content.",
      "Pagination — move through large result sets and report the visible range."
    ],
    "sample": "<div class=\"detail-group\"><h4 class=\"detail-fact-heading\">Compact and inline actions</h4><p class=\"detail-copy\">Compact outlined buttons are for dense controls; inline quiet buttons are for secondary actions within labels or toolbars.</p><div class=\"detail-badges\"><button type=\"button\" class=\"button button--compact button--outlined\">Compact action</button><button type=\"button\" class=\"button button-quiet button--inline\">Inline action</button></div></div><div class=\"field\"><h3 class=\"detail-fact-heading\">Shared control frame</h3><details><summary class=\"field-control\">Custom selector</summary><p class=\"detail-copy\">An interactive control reusing the native input frame.</p></details></div><div class=\"pagination\"><span class=\"page-results-summary\">1–20 of 80</span><div class=\"page-controls\"><button type=\"button\" class=\"button button-page\" disabled>Previous</button><button type=\"button\" class=\"button button-page\">2</button><button type=\"button\" class=\"button button-page\">Next</button></div></div>"
  },
  {
    "id": "table",
    "title": "Tables and responsive layout",
    "pattern": "table-.*|scroll-viewport|data-table.*|data-row.*|data-label|stat-different|usage-disclosure-title|id-column",
    "purpose": "Use common table geometry, column roles and mobile behavior instead of custom table CSS.",
    "primary": "Catalogs, usage references, attributes, profiles and comparisons.",
    "notes": [
      "Full-width listing — flexible name and descriptor columns plus compact metrics.",
      "Compact native statistics — preserve meaningful columns and scroll the table viewport.",
      "Responsive statistics — stack labelled values only when the row can retain its meaning.",
      "Fixed-column comparison — maintain aligned peer values; top-aligned cells accommodate differing lengths.",
      "Unit usage — reuse the production usage-table renderer rather than a second listing design.",
      "Changed statistic — highlight a value that differs from its reference, not a generic selected cell."
    ]
  },
  {
    "id": "definition",
    "title": "Reference detail composition",
    "pattern": "rules-.*|reference-(?:card|description|source-group)|rule-definition-.*|(?:skill|state|equipment)-card|(?:skill|state|equipment)-reference-.*|skill-source-notes|source-note-card|detail-fact-group|rule-comparison-grid|catalog-comparisons|comparison-entry-list|level-effects-list",
    "purpose": "Compose a definition with facts, comparison, related rules, Uses and Sources in a common reading order.",
    "primary": "Skill, State, Equipment, Weapon and other reference detail pages.",
    "notes": [
      "Definition card — the rule's name, tags and color-coded facts: Requirements, Effects and Restrictions for Skills; Activation, Effects, Restrictions and Cancellation for States.",
      "Comparison and Related rules — peer supplemental sections that stack on narrow viewports.",
      "Uses — expandable production-rendered links to entities using the definition.",
      "Sources — provenance and citations at the end of the definition. Skill source notes use the same cards as scenario source issues, with exact clause or header links.",
      "Evidence blocks — reviewed explanation, source example, interpretation, FAQ, source discrepancy and uncertainty each have distinct semantic treatment."
    ],
    "sample": "<div class=\"surface-body surface-body--flow\"><div data-provenance=\"reviewed-explanation\"><p class=\"detail-copy\">Reviewed explanation</p><p class=\"rules-provenance-caption\">Interpretive explanation supported by review.</p></div><div data-provenance=\"source-example\"><p class=\"detail-copy\">Source example — illustrative example from a publication.</p></div><div data-provenance=\"reviewed-interpretation\"><p class=\"detail-copy\">Reviewed interpretation — distinguish interpretation from source wording.</p></div><div data-provenance=\"source-faq\"><p class=\"detail-copy\">Source FAQ — official question and answer.</p></div><div data-provenance=\"source-discrepancy\"><p class=\"detail-copy\">Source discrepancy — official sources disagree.</p></div><div data-provenance=\"source-uncertainty\"><p class=\"detail-copy\">Source uncertainty — the evidence is not definitive.</p></div></div>"
  },
  {
    "id": "chrome",
    "title": "Application shell and global controls",
    "pattern": "sidebar.*|brand.*|global-search.*|menu.*|settings?.*|compact-menu-panel|nav-.*|edition|main|topbar|breadcrumb|skip-link|sr-only|developer-.*|page-footer.*|feedback-.*|cookie-consent.*|version",
    "purpose": "Keep navigation, preferences, accessibility controls and global notices consistent across routes.",
    "primary": "The header, search, Settings, navigation, breadcrumbs and footer of every page; consent and feedback dialogs when opened.",
    "notes": [
      "The actual application shell on this page is the live sample; use Navigation, Settings and Search to inspect open states.",
      "Brand and breadcrumbs — locate the user within the app.",
      "Settings choices and switches — change presentation preferences; menus and search suggestions use overlay surfaces.",
      "Skip link, focus ring and screen-reader-only text — support keyboard and assistive navigation.",
      "Footer, floating notice, consent and feedback dialogs — keep global status and actions outside domain content."
    ]
  },
  {
    "id": "profile",
    "title": "Unit profile composition",
    "pattern": "general-profile.*|general-item.*|unit-army-profile|unit-detail|faction-profile.*|army-profile.*|army-profiles-heading|profile-(?:title.*|item.*|attributes.*|details-table|summary|name-with-division|symbol.*|help.*)|attribute-.*|movement-.*|order-symbol.*|loadout-.*|composite-option-table|general-stat-difference-indicator|display-army-symbol.*|availability-badges|unit-content",
    "purpose": "Display general and Army-specific profiles, loadout groups, symbols and changed attributes.",
    "primary": "Unit detail.",
    "reason": "Profile topology, native attribute columns, faction accents and loadout grouping carry game-specific meaning. Ordinary containers, titlebars, tables and semantic tags use the Standard styles.",
    "bases": [["surface",".surface / .surface-titlebar"],["controls",".disclosure-toggle"],["table",".data-table--profile-detail"],["tag",".rule-tag"]],
    "overrides": "Profile and loadout grouping, attribute column geometry, faction accent, symbol alignment and profile-name layout.",
    "uses": [
      [
        "Unit detail",
        "/units/401?army_id=503",
        "unit.js"
      ],
      [
        "Unit comparison",
        "/unit-compare",
        "unit-compare.js"
      ]
    ],
    "notes": [
      "General profile and Army disclosure — maintain profile hierarchy and group loadouts.",
      "Attribute, movement and symbol rows — preserve the compact statline and meaningful symbols.",
      "Availability and division tags now use the Standard semantic tag definitions."
    ]
  },
  {
    "id": "unit-context",
    "title": "Unit history and related-unit context",
    "pattern": "unit-history.*|connected-unit.*|selection-.*|official-army-links|army-relationship.*|relationship-filter-context",
    "purpose": "Explain historical changes, related Units and selection or Army relationships.",
    "primary": "Unit detail and relationship-filtered Unit explorer.",
    "reason": "History chronology and action indicators remain specialized. Relationship panels, history date cards, disclosures and notes now compose Standard surfaces, bodies and typography.",
    "bases": [["surface",".surface / .surface-body"],["controls",".disclosure-toggle"],["type",".detail-copy / .detail-source"]],
    "overrides": "History chronology, scope grouping and action indicators, relationship filter accent and positioning.",
    "uses": [
      [
        "Unit detail",
        "/units/401?army_id=503",
        "unit.js"
      ],
      [
        "Unit explorer",
        "/units",
        "units.html"
      ]
    ],
    "sample": "<details class=\"surface surface--clipped unit-history\" open><summary class=\"disclosure-toggle\">History <span class=\"detail-source unit-history-count\">1 change</span></summary><div class=\"unit-history-body\"><article class=\"surface surface-body surface-body--compact unit-history-date\"><h3 class=\"surface-title\">Example snapshot</h3></article><p class=\"unit-history-change\"><span class=\"unit-history-action\">Changed</span> — illustrative attribute change.</p><p class=\"detail-source unit-history-note\">History context.</p></div></details><div class=\"surface surface--clipped content-frame surface-body surface-body--compact connected-unit-surface\"><p class=\"detail-fact-heading connected-unit-type\">Related Unit</p><p class=\"detail-copy connected-unit-context\">Relationship between profiles.</p></div><p class=\"surface surface--subtle surface-body surface-body--compact detail-copy relationship-filter-context\">Relationship-filtered results.</p>"
  },
  {
    "id": "unit-list",
    "title": "Unit listing and extended profile rows",
    "pattern": "unit-extended.*|unit-profile.*|unit-row.*|unit-name.*|unit-symbol|unit-match.*|army-tags?.*|army-availability-link|army-symbol|modifier-unit-links|unit-sort-button|unit-filtered-notice|catalog-stats|stat-value|stat-label|unit-count.*|army-count-details|extended-results-control",
    "purpose": "Summarize Unit availability, matches and profile data in compact or expanded result rows.",
    "primary": "Unit explorer and reusable Unit usage listings.",
    "reason": "Faction coloring, Army symbols, profile geometry and availability counts convey information absent from generic listings. Extended profiles now compose Standard surfaces, bodies, titlebars, fact lists and section stacks.",
    "bases": [["table",".data-table--listing / .table-viewport"],["surface",".surface / .card-grid"],["controls",".disclosure-toggle"],["tag",".rule-tag"]],
    "overrides": "Faction accents, Unit and Army symbols, expanded statline geometry, match contexts and count breakdowns.",
    "uses": [
      [
        "Unit explorer",
        "/units",
        "units.html, units.js, unit-list.js"
      ],
      [
        "Skill usage",
        "/skills/dodge",
        "unit-list.js"
      ],
      [
        "Weapon usage",
        "/weapons/plasma-carbine",
        "unit-list.js"
      ],
      [
        "Equipment usage",
        "/equipment/medikit",
        "unit-list.js"
      ],
      [
        "Other reference usages",
        "/rules",
        "unit-list.js"
      ]
    ],
    "sample": "<div class=\"catalog-stats\"><div><span class=\"stat-value\">42</span> <span class=\"stat-label\">Units</span></div></div><label class=\"extended-results-control\"><input type=\"checkbox\" checked> Extended profiles</label><div class=\"surface surface--clipped\"><div class=\"table-viewport\"><table class=\"data-table--listing data-table--unit-list\"><thead><tr><th>Unit</th><th>Army</th></tr></thead><tbody><tr class=\"unit-row unit-row--faction-nomads\"><td class=\"unit-name\"><a href=\"/units/401?army_id=503\">Example Unit</a></td><td><span class=\"army-tag\">Example Army</span></td></tr></tbody></table></div></div><div class=\"section-stack unit-extended-profiles\"><article class=\"surface surface--subtle surface-body surface-body--flow unit-extended-profile\"><div class=\"surface-titlebar surface-titlebar--baseline unit-extended-profile-heading\"><strong>Example profile</strong><span class=\"detail-source unit-extended-profile-meta\">Light Infantry</span></div><div class=\"section-stack unit-extended-profile-body\"><div class=\"section-stack unit-extended-capability-section\"><strong>Skills</strong><div class=\"section-stack unit-extended-capabilities\">Dodge, Mimetism</div></div></div></article></div>"
  },
  {
    "id": "unit-filter",
    "title": "Unit explorer advanced filters",
    "pattern": "unit-multi.*|unit-filters|advanced-.*|numeric-.*|double-range-slider|range-slider.*|range-input.*|range-value.*|army-field|optional-unit-view.*",
    "purpose": "Filter categorical and numeric Unit data, with match counts and boolean combinations.",
    "primary": "Unit explorer advanced filters.",
    "reason": "AND/OR/NOT selection, dynamic option counts, exact and double-ended ranges need specialized interaction and layout. Disclosure controls and slider frames share Standard field geometry; labels, checkbox options, actions, toolbars and the option panel also compose Standard controls and surfaces.",
    "bases": [["controls",".field / .filters / .checkbox-control / .button"],["surface",".surface"]],
    "overrides": "Boolean multi-selection, option counts and chips, dual-thumb range control and numeric filter arrangement; genuinely new controls have no exact Standard equivalent.",
    "uses": [
      [
        "Unit explorer",
        "/units",
        "units.html, units.js, unit-multiselect.js"
      ]
    ],
    "sample": "<div class=\"surface\"><div class=\"surface-body\"><details class=\"advanced-filters\" open><summary>Advanced filters</summary><div class=\"advanced-filter-row\"><div class=\"field\"><div class=\"surface-titlebar unit-multi-header\"><span class=\"field-label unit-multi-label\">Skills</span><button type=\"button\" class=\"button button--compact button--outlined unit-multi-mode\">AND</button></div><details class=\"unit-multi-select\" open><summary class=\"field-control\">1 selected</summary><div class=\"surface surface-body surface-body--flow unit-multi-panel\"><div class=\"surface-titlebar unit-multi-toolbar\"><input type=\"search\" aria-label=\"Filter choices\" placeholder=\"Find an option…\"><button type=\"button\" class=\"button button-quiet button--inline button--compact unit-multi-clear\">Clear</button></div><div class=\"unit-multi-choices\"><label class=\"checkbox-control unit-multi-option\"><input type=\"checkbox\" checked> Dodge <span class=\"unit-multi-count\">42</span></label><label class=\"checkbox-control unit-multi-option unit-multi-zero-use\"><input type=\"checkbox\"> Example <span class=\"unit-multi-count\">0</span></label></div></div></details><div class=\"unit-multi-chips\"><button class=\"button button--compact button--outlined unit-multi-chip\" type=\"button\">Dodge ×</button></div></div></div><div class=\"advanced-numeric-filter-row\"><fieldset class=\"numeric-filter\"><legend class=\"field-label\">BS</legend><div class=\"numeric-filter-controls\"><label class=\"field detail-source numeric-exact-control\">Exact<select><option>Any</option></select></label><div class=\"field detail-source numeric-range-control\"><div class=\"surface-titlebar numeric-range-heading\"><span class=\"numeric-range-label\">Range</span><button class=\"button button-quiet button--inline numeric-range-reset\" type=\"button\">Reset</button></div><div class=\"field-control double-range-slider\"><span class=\"range-slider-track\"><span class=\"range-slider-selected\"></span></span><input class=\"range-input\" type=\"range\" aria-label=\"Illustrative minimum\" min=\"1\" max=\"20\" value=\"1\"><input class=\"range-input\" type=\"range\" aria-label=\"Illustrative maximum\" min=\"1\" max=\"20\" value=\"20\"></div></div></div></fieldset></div></details></div></div>"
  },
  {
    "id": "weapon",
    "title": "Weapon modes, statistics and range bands",
    "pattern": "weapon-.*|range-modifier.*",
    "purpose": "Present Weapon families, modes, profiles, numerical statistics and range modifiers.",
    "primary": "Weapon detail pages; shared Weapon data rows also appear on Deployed objects.",
    "reason": "Range band color and native profile-table geometry encode rule mechanics. Mode bodies, mode stacks and responsive table grids now compose Standard layout primitives. Labeled data rows are now Standard.",
    "bases": [["surface",".surface / .surface-titlebar"],["definition",".reference-card"],["table",".data-table--compact / .table-viewport"],["tag",".rule-tag"]],
    "overrides": "Mode grouping, range-modifier cell colors and profile statistics; compact data rows compose the standard compact modifier.",
    "uses": [
      [
        "Multi-mode Weapon",
        "/weapons/plasma-carbine",
        "catalog-detail.js"
      ],
      [
        "Object Weapon",
        "/weapons/monofilament-mine",
        "catalog-detail.js"
      ],
      [
        "Deployed objects",
        "/deployed-objects",
        "deployed-objects.js"
      ]
    ],
    "sample": "<article class=\"surface surface--subtle reference-card section-stack weapon-card weapon-variants\"><header class=\"surface-titlebar surface-titlebar--ruled rules-card-titlebar\"><h3 class=\"surface-title surface-title--reference\">Example Weapon</h3></header><div class=\"detail-group weapon-variant\"><div class=\"surface-body surface-body--flow weapon-profile weapon-mode\"><div class=\"surface-titlebar surface-titlebar--subtle rules-card-titlebar weapon-mode-header\"><h4>Example mode</h4></div><div class=\"card-grid weapon-mode-tables\"><div class=\"table-viewport\"><table class=\"data-table--compact data-table--profile data-table--fixed weapon-statline\"><thead><tr><th>Ammunition</th><th>B</th><th>PS</th><th>Saving</th></tr></thead><tbody><tr><td>Normal</td><td>3</td><td>7</td><td>ARM</td></tr></tbody></table></div><div class=\"table-viewport\"><table class=\"data-table--compact weapon-ranges\"><thead><tr><th>0–8″</th><th>8–16″</th><th>16–24″</th><th>24–32″</th></tr></thead><tbody><tr><td class=\"range-modifier-plus-3\">+3</td><td class=\"range-modifier-0\">0</td><td class=\"range-modifier-minus-3\">−3</td><td class=\"range-modifier-minus-6\">−6</td></tr></tbody></table></div></div><div class=\"data-row data-row--compact\"><h4 class=\"data-row-heading\">Ammunition</h4><p class=\"data-row-value\">Normal</p></div></div></div></article>"
  },
  {
    "id": "army",
    "title": "Army overview cards",
    "pattern": "army-overview.*",
    "purpose": "Present Army identity, classification and catalog status as a collection of cards.",
    "primary": "Armies overview.",
    "reason": "The card uses a fixed symbol/identity composition and status-specific backgrounds for reinforcement, legacy and out-of-catalog Armies. Headings now reuse Standard surface titles; background variants remain candidates for shared status treatments.",
    "bases": [["surface",".surface / .catalog-card / .card-grid"],["tag",".status-badge"],["type",".eyebrow / .detail-source"]],
    "overrides": "Fixed symbol column and identity alignment; catalog-status background variants currently remain bespoke.",
    "uses": [
      [
        "Armies overview",
        "/armies",
        "armies.js"
      ]
    ],
    "sample": "<div class=\"card-grid\"><article class=\"surface surface--subtle surface--raised catalog-card army-overview-card\" data-army-kind=\"default\"><div class=\"army-overview-card-heading\"><img class=\"army-overview-symbol\" src=\"/static/infinitydb-logo.svg\" alt=\"\"><div class=\"army-overview-card-identity\"><p class=\"eyebrow\">Generic Army</p><h3 class=\"surface-title\">Example Army</h3></div></div></article><article class=\"surface surface--subtle surface--raised catalog-card army-overview-card\" data-army-kind=\"reinforcement\"><p class=\"eyebrow\">Reinforcements</p><h3 class=\"surface-title\">Example reinforcement</h3></article><article class=\"surface surface--subtle surface--raised catalog-card army-overview-card\" data-army-kind=\"out-of-catalog\"><p class=\"eyebrow\">Out of catalog</p><h3 class=\"surface-title\">Example unavailable Army</h3><span class=\"status-badge status-badge--warning\">Out of catalog</span></article><article class=\"surface surface--subtle surface--raised catalog-card army-overview-card\" data-army-kind=\"legacy\"><p class=\"eyebrow\">Legacy</p><h3 class=\"surface-title\">Example historical Army</h3><span class=\"status-badge status-badge--muted\">Legacy</span></article></div>"
  },
  {
    "id": "fireteam",
    "title": "Fireteam chart and terminology",
    "pattern": "fireteam-.*",
    "purpose": "Present chart membership, Fireteam levels, terminology and source context.",
    "primary": "Fireteam browser and Army-specific charts.",
    "reason": "Member and requirements columns, level-width constraints and developer-only technical columns reflect chart structure. The reference bodies, notes, lists and terminology titles now compose Standard components.",
    "bases": [["surface",".surface / .surface-titlebar"],["table",".data-table--compact / .table-viewport"],["type",".detail-copy / .detail-list"]],
    "overrides": "Chart-specific member and level column widths, developer columns, terminology marker and nested chart layout.",
    "uses": [
      [
        "Fireteam chart",
        "/fireteams?army=military-orders",
        "fireteams.js"
      ],
      [
        "Fireteam reference",
        "/fireteams",
        "fireteams.js"
      ]
    ],
    "sample": "<section class=\"surface surface-body surface-body--flow fireteam-reference\"><div class=\"surface-titlebar fireteam-reference-heading\"><h3 class=\"detail-heading\">Example Fireteam</h3><span class=\"fireteam-tag badge\">Core</span></div><div class=\"fireteam-reference-table table-viewport\"><table class=\"data-table--compact data-table--fixed\"><thead><tr><th class=\"table-column--metric\">Level</th><th class=\"table-column--descriptor\">Bonus</th><th class=\"table-column--descriptor\">Requirements</th></tr></thead><tbody><tr><td class=\"table-column--metric\">2</td><td>Example bonus</td><td>Example requirement</td></tr></tbody></table></div><p class=\"detail-source fireteam-reference-note\">Chart context.</p><div class=\"section-stack fireteam-terminology\"><article class=\"surface-body surface-body--compact fireteam-terminology-item\"><div class=\"surface-titlebar surface-titlebar--baseline fireteam-terminology-title\"><strong>Example term</strong></div><p class=\"detail-copy\">Definition of Fireteam terminology.</p></article></div></section>"
  },
  {
    "id": "scenario",
    "title": "Scenario selection, setup and battlefield map",
    "pattern": "scenario-(?!decision-|skill-variants).*|table|deployment-a|deployment-b|scoring|objective|guide|measurement|center-measurement|dimension-label|area-size|label",
    "purpose": "Show mission selection, Army Points configuration, table geometry, objectives and marker placement.",
    "primary": "Scenario catalog and Scenario detail pages.",
    "reason": "The asymmetric setup grid and scalable map convey physical table geometry; source conflicts need a visible warning. Setup, physical-marker and objective examples use production renderers; map geometry and sample data are illustrative.",
    "bases": [["surface",".surface / .surface-titlebar / .catalog-card"],["controls",".configuration-panel / .fact-list"],["type",".detail-source"]],
    "overrides": "Asymmetric setup grid, map sizing and SVG geometry, source-conflict row accent and scenario catalog metadata.",
    "uses": [
      [
        "Scenario catalog",
        "/scenarios",
        "scenarios.js"
      ],
      [
        "Scenario setup and map",
        "/scenarios/domination?army_points=350",
        "scenario.js"
      ]
    ],
    "sample": "<figure class=\"surface surface--clipped scenario-map-card\"><figcaption class=\"surface-titlebar surface-titlebar--subtle surface-titlebar--ruled\">Illustrative map geometry</figcaption><svg class=\"scenario-map\" viewBox=\"0 0 48 48\" role=\"img\" aria-label=\"Illustrative square battlefield with two deployment zones, scoring area, marker and measurement\"><rect class=\"table\" x=\"0.2\" y=\"0.2\" width=\"47.6\" height=\"47.6\"/><rect class=\"deployment-a\" x=\"0.2\" y=\"0.2\" width=\"47.6\" height=\"12\"/><rect class=\"deployment-b\" x=\"0.2\" y=\"35.8\" width=\"47.6\" height=\"12\"/><rect class=\"scoring\" x=\"18\" y=\"18\" width=\"12\" height=\"12\"/><line class=\"guide\" x1=\"0\" y1=\"24\" x2=\"48\" y2=\"24\"/><circle class=\"objective\" cx=\"24\" cy=\"24\" r=\"1\"/><line class=\"measurement\" x1=\"44\" y1=\"1\" x2=\"44\" y2=\"12\"/><line class=\"center-measurement\" x1=\"24\" y1=\"24\" x2=\"24\" y2=\"36\"/><text class=\"label\" x=\"24\" y=\"6\" text-anchor=\"middle\">Deployment Zone A</text><text class=\"label\" x=\"24\" y=\"42\" text-anchor=\"middle\">Deployment Zone B</text><text class=\"dimension-label\" x=\"45\" y=\"7\">12″</text><text class=\"area-size\" x=\"24\" y=\"28\" text-anchor=\"middle\">12″</text></svg><p class=\"surface-note surface-note--after\">Uses the inline-map compatibility styling. Actual mission maps are standalone, saveable SVG images.</p></figure>",
    "renderSample": renderScenarioSetupSample
  },
  {
    "id": "decision",
    "title": "Scenario decision graph",
    "pattern": "scenario-decision-.*",
    "purpose": "Display branching mission decisions as a graph rather than a prose list.",
    "primary": "Scenarios containing decision trees, including Survival Horror.",
    "reason": "Connected nodes, decision styling and branch labels require graph geometry. Nodes and labels compose Standard surfaces and bodies; the graph uses the shared horizontal scroll viewport.",
    "bases": [["surface",".surface / .surface-body"],["table",".scroll-viewport"],["type",".detail-copy"]],
    "overrides": "Graph layers, node geometry, decision emphasis, edge labels and SVG connectors. The graph itself has no Standard equivalent.",
    "uses": [
      [
        "Scenario catalog — Survival Horror",
        "/scenarios",
        "scenario.js"
      ]
    ],
    "sample": "<div class=\"section-stack scenario-decision-trees\"><section class=\"surface surface-body scenario-decision-tree\"><p class=\"detail-source scenario-decision-scroll-hint\">Scroll horizontally if needed.</p><div class=\"scroll-viewport scenario-decision-viewport\"><div class=\"scenario-decision-graph\"><svg class=\"scenario-decision-connectors\" viewBox=\"0 0 100 100\" preserveAspectRatio=\"none\" aria-hidden=\"true\"><path class=\"scenario-decision-edge\" d=\"M50 20 V38 M50 62 V80\"/><path class=\"scenario-decision-arrow\" d=\"M48 77 L50 81 L52 77 Z\"/></svg><div class=\"scenario-decision-layer\"><div class=\"surface surface-body surface-body--flow scenario-decision-node scenario-decision-node--decision\"><p class=\"detail-copy\">Example decision?</p></div></div><div class=\"scenario-decision-layer\"><span class=\"surface surface-body detail-source scenario-decision-edge-label\">Yes</span></div><div class=\"scenario-decision-layer\"><div class=\"surface surface-body surface-body--flow scenario-decision-node\"><p class=\"detail-copy\">Example outcome</p><p class=\"detail-source scenario-decision-variant\">Context variant</p></div></div></div></div></section></div>"
  },
  {
    "id": "faq",
    "title": "FAQ and source-specific variant exceptions",
    "pattern": "faq-.*|fireteam-faq|exact-variant-usage",
    "purpose": "Show dated FAQ material, source discrepancies and exact source-variant usage.",
    "primary": "Reference details and Fireteam reference.",
    "reason": "Evidence semantics belong to the Standard provenance blocks. FAQ cards and discrepancy disclosures now compose shared body and title components; nested warning emphasis and spacing remain.",
    "bases": [["definition","[data-provenance]"],["surface",".surface / .surface-body / .surface-title"],["controls",".disclosure-toggle"]],
    "overrides": "Nested FAQ spacing, dated clarification heading and source-discrepancy disclosure treatment; review duplication.",
    "uses": [
      [
        "Skills",
        "/skills/dodge",
        "skill.js, faq-rulings.js, variant-usage.js"
      ],
      [
        "Weapons",
        "/weapons/plasma-carbine",
        "catalog-detail.js, faq-rulings.js, variant-usage.js"
      ],
      [
        "Equipment",
        "/equipment/medikit",
        "catalog-detail.js, faq-rulings.js"
      ],
      [
        "Hacking Programs",
        "/hacking-programs",
        "hacking-program-detail.js, faq-rulings.js"
      ],
      [
        "General rules, Labels, Ammunition and other references",
        "/rules",
        "reference-detail.js, faq-rulings.js"
      ],
      [
        "Scenarios",
        "/scenarios",
        "scenario.js, faq-rulings.js"
      ],
      [
        "Fireteam reference",
        "/fireteams",
        "fireteams.js, faq-rulings.js"
      ]
    ],
    "sample": "<div class=\"faq-rulings\"><article class=\"surface surface--subtle surface-body surface-body--flow faq-dated-clarification\" data-provenance=\"source-faq\"><h3 class=\"surface-title\">Dated FAQ clarification</h3><p class=\"detail-copy\">Example answer tied to a source publication.</p></article><details class=\"surface-body surface-body--flow faq-source-discrepancy\" data-provenance=\"source-discrepancy\" open><summary class=\"disclosure-toggle\">Example source discrepancy</summary><p class=\"detail-source\">Two illustrative sources disagree.</p></details></div>"
  },
  {
    "id": "rule-special",
    "title": "Specialized rule charts and contextual Skills",
    "pattern": "hacking-program-profile-table|chart-outcome-.*|skill-modifier.*|trait-catalog-heading|skill-context-choice|scenario-skill-variants|ammunition-mechanics-list|immunity-reviewed-cases",
    "purpose": "Express chart branches, modifier lists, contextual variants and unusual rule data.",
    "primary": "Skill, Trait, Hacking Program and Ammunition/rule reference pages.",
    "reason": "Domain-specific row and context geometry preserves the meaning of rule results. Trait catalog headings extend Standard ruled headings, contextual Skills reuse Standard fields, and ammunition mechanics compose paired fact lists.",
    "bases": [["table",".data-table--compact"],["controls",".field / .disclosure-toggle"],["type",".detail-heading / .detail-list"]],
    "overrides": "Compound chart outcome grouping, contextual selection geometry and modifier-specific table/list arrangements.",
    "uses": [
      [
        "Contextual Skill",
        "/skills/civevac",
        "skill.js, rules-reference.js"
      ],
      [
        "Skill charts and modifiers",
        "/skills",
        "skill.js, skill-extras.js"
      ],
      [
        "Traits",
        "/traits",
        "catalog-detail.js"
      ],
      [
        "Hacking Programs",
        "/hacking-programs",
        "hacking-program-detail.js"
      ],
      [
        "Ammunition",
        "/ammunition",
        "ammunition-facts.js"
      ],
      [
        "General Rules",
        "/rules",
        "immunity-cases.js, rules-reference.js"
      ]
    ],
    "sample": "<div class=\"surface surface-body\"><h3 class=\"detail-heading detail-heading--rule trait-catalog-heading\">Example Trait group</h3><div><label class=\"field skill-context-choice\">Context<select><option>Example scenario</option></select></label></div><div class=\"table-viewport hacking-program-profile-table\"><table class=\"data-table--compact\"><thead><tr><th>Result</th><th>Outcome</th></tr></thead><tbody><tr><td>1–2</td><td><div class=\"chart-outcome-branches\"><div class=\"chart-outcome-component\">TAG: example effect</div><div class=\"chart-outcome-component\">Other: example effect</div></div></td></tr></tbody></table></div><dl class=\"fact-list fact-list--paired ammunition-mechanics-list\"><dt>Example mechanic</dt><dd>Reviewed description of an ammunition effect.</dd></dl></div>"
  },
  {
    "id": "silhouette",
    "title": "Silhouette diagrams and previews",
    "pattern": "silhouette-.*",
    "purpose": "Compare physical silhouette proportions and provide hover/focus previews.",
    "primary": "Glossary silhouette reference and Unit details.",
    "reason": "Physical proportions, relative scale, artwork filtering and diagram alignment must remain distinct from text cards and generic images.",
    "bases": [["type",".detail-heading / .detail-copy"],["tag",".maintained-reference-tooltip"],["surface",".surface / .surface--raised"]],
    "overrides": "Physical diagram scale, reference-image opacity, base alignment and preview dimensions. The diagrams have no Standard equivalent.",
    "uses": [
      [
        "Glossary",
        "/glossary",
        "glossary.js, silhouette-diagrams.js"
      ],
      [
        "Unit detail",
        "/units/401?army_id=503",
        "unit.js, silhouette-diagrams.js"
      ]
    ],
    "sample": "<section class=\"silhouette-reference-section\"><h3 class=\"silhouette-reference-heading\">Illustrative silhouette comparison</h3><p class=\"silhouette-reference-copy\">Native artwork aligned at the base.</p><div class=\"silhouette-reference-viewport\"><div class=\"silhouette-diagram-row\"><figure class=\"silhouette-figure silhouette-figure--reference\"><figcaption class=\"silhouette-figure-caption\">Reference S1</figcaption><img class=\"silhouette-diagram-image\" src=\"/static/silhouettes/silhouette-1.svg\" alt=\"Silhouette 1\" width=\"40\"></figure><figure class=\"silhouette-figure\"><figcaption class=\"silhouette-figure-caption\">S2</figcaption><img class=\"silhouette-diagram-image\" src=\"/static/silhouettes/silhouette-2.svg\" alt=\"Silhouette 2\" width=\"40\"></figure></div></div></section>"
  },
  {
    "id": "objects",
    "title": "Deployed object cards",
    "pattern": "deployed-object.*|detail-section-heading",
    "purpose": "Group deployed-object attributes and Unit usage.",
    "primary": "Deployed objects reference.",
    "reason": "Object-specific attributes are presented as peer cards, with Standard data rows. Cards, nested attribute surfaces and usage separators now compose Standard body modifiers.",
    "bases": [["surface",".surface / .card-grid / .surface-body / .reading-width"],["table",".data-row / .data-row-heading / .data-row-value"],["type",".detail-copy / .detail-list"]],
    "overrides": "Object attribute grouping, object-card grid sizing and separator for Unit usage.",
    "uses": [
      [
        "Deployed objects",
        "/deployed-objects",
        "deployed-objects.js"
      ]
    ],
    "sample": "<div class=\"deployed-object-list card-grid\"><article class=\"surface surface--subtle surface-body surface-body--inset surface-body--flow deployed-object-entry\"><h3 class=\"detail-heading\">Example deployed object</h3><div class=\"surface surface--clipped deployed-object-attributes\"><div class=\"data-row\"><h4 class=\"data-row-heading\">ARM</h4><p class=\"data-row-value\">0</p></div></div><div class=\"surface-body surface-body--ruled surface-body--flow deployed-object-unit-uses\"><p class=\"detail-copy\">Used by example Unit.</p></div></article></div>"
  },
  {
    "id": "orders",
    "title": "Declaration and restriction charts",
    "pattern": "orders-aros.*|restrictions-.*|restrictions-content",
    "purpose": "Keep source-scoped Orders/ARO declarations and restriction subjects in readable reference stacks.",
    "primary": "Orders and AROs and Restrictions chart.",
    "reason": "Bounded reading width, table fit and anchor geometry are currently page-specific. Standard width and section-stack modifiers should be preferred wherever they produce the same result.",
    "bases": [["surface",".section-stack / .reading-width / .surface"],["controls",".field"],["type",".detail-heading"]],
    "overrides": "Source-scoped subject grouping, reading-width exceptions and anchor positioning.",
    "uses": [
      [
        "Orders and AROs",
        "/orders-aros?scenario=domination",
        "orders-aros.js"
      ],
      [
        "Restrictions chart",
        "/rules/restrictions",
        "restrictions-page.js, restrictions-reference.js"
      ]
    ],
    "sample": "<div class=\"orders-aros-reference section-stack\"><section class=\"surface surface-body orders-aros-controls\"><h3 class=\"surface-title\">Declaration context</h3><label class=\"field\">Scenario<select><option>Example scenario</option></select></label></section><section class=\"restrictions-reference section-stack\"><article class=\"restrictions-subject section-stack\"><h3 class=\"detail-heading\">Restriction subject</h3><p class=\"detail-copy\">Example source-scoped restriction.</p></article></section></div>"
  },
  {
    "id": "comparison",
    "title": "Unit and snapshot comparison",
    "pattern": "comparison-(?:table|difference-label|different|items)|snapshot-.*|snapshot-report",
    "purpose": "Expose attribute differences and source snapshot changes.",
    "primary": "Unit comparison and Army snapshot comparison.",
    "reason": "Comparison column proportions, difference indicators and bounded raw-source output reflect comparison-specific content. Shared headings, metadata, lists, bodies and disclosures supply ordinary presentation.",
    "bases": [["table",".data-table--fixed / .table-viewport / .stat-different"],["surface",".section-stack"],["type",".detail-copy"]],
    "overrides": "Comparison column proportions, difference labels, snapshot pair wrapping and bounded raw-source output.",
    "uses": [
      [
        "Unit comparison",
        "/unit-compare",
        "unit-compare.js"
      ],
      [
        "Snapshot comparison",
        "/snapshot-compare",
        "snapshot-compare.js"
      ]
    ],
    "sample": "<div class=\"surface surface--clipped\"><div class=\"table-viewport\"><table class=\"data-table--fixed comparison-table\"><thead><tr><th class=\"table-column--primary\">Attribute</th><th>A</th><th>B</th></tr></thead><tbody><tr class=\"comparison-different\"><th>BS<span class=\"metadata-line comparison-difference-label\">Different</span></th><td class=\"stat-different\">12</td><td>13</td></tr></tbody></table></div></div><section class=\"snapshot-comparison\"><details class=\"surface-body surface-body--flow surface-body--ruled snapshot-change\" open><summary class=\"disclosure-toggle\">Example changed item</summary><div class=\"paired-grid snapshot-pair\"><div>Before</div><div>After</div></div><pre>Illustrative source difference</pre></details><div class=\"surface-titlebar snapshot-pagination\"><button type=\"button\" class=\"button button-quiet\">Next</button></div></section>"
  },
  {
    "id": "changes",
    "title": "Release history",
    "pattern": "changes-.*",
    "purpose": "Present player-facing release summaries and expandable technical change categories.",
    "primary": "What's changed page.",
    "reason": "Release history now composes Standard highlighted surfaces, titles, metadata, bodies and lists. Category column geometry and technical code treatment remain editorial specializations.",
    "bases": [["surface",".surface / .surface-titlebar / .surface-body"],["controls",".disclosure-toggle"],["type",".detail-heading / .detail-copy"]],
    "overrides": "Category column geometry, disclosure inset, technical inline code treatment and responsive layout.",
    "uses": [
      [
        "Release history",
        "/changes",
        "changes.html, release_notes.py"
      ]
    ],
    "sample": "<article class=\"surface surface--clipped surface--highlighted changes-release--unreleased\"><header class=\"surface-titlebar surface-titlebar--subtle surface-titlebar--ruled changes-release-header\"><h2 class=\"detail-heading\">Example release</h2><span class=\"detail-source changes-release-date\">Unreleased</span></header><div class=\"surface-body surface-body--inset surface-body--flow changes-player-summary\"><ul class=\"detail-list\"><li>Example player-visible improvement.</li></ul></div><details class=\"changes-details\" open><summary class=\"disclosure-toggle disclosure-toggle--panel disclosure-toggle--ruled\"><span class=\"disclosure-title changes-details-title\">Detailed changes</span><span class=\"disclosure-hint changes-details-hint\">Full release notes</span></summary><div class=\"changes-details-body\"><div class=\"surface-body surface-body--ruled surface-body--flow changes-category\"><h3 class=\"detail-fact-heading\">Changed</h3><ul class=\"detail-list\"><li><code>example</code> — technical change.</li></ul></div></div></details></article>"
  },
  {
    "id": "glossary",
    "title": "Glossary entries",
    "pattern": "glossary-.*",
    "purpose": "Distinguish term definitions, domain labels and alternate names.",
    "primary": "Glossary.",
    "reason": "Glossary entries compose Standard divided-list items, titles, description and source typography. Anchor targeting, readable line length and term metadata spacing remain specialized.",
    "bases": [["list",".divided-list / .divided-list-item"],["surface",".surface-titlebar"],["type",".detail-copy / .detail-source"]],
    "overrides": "Anchor target outline and offset, term description line length and metadata spacing.",
    "uses": [
      [
        "Glossary",
        "/glossary?q=dodge",
        "glossary.js"
      ]
    ],
    "sample": "<article class=\"glossary-entry divided-list-item\"><header class=\"glossary-entry-header surface-titlebar surface-titlebar--baseline\"><h3 class=\"surface-title\">Example term</h3><span class=\"badge glossary-domain\">Skill</span></header><p class=\"detail-copy glossary-description\">Example definition.</p><p class=\"detail-source glossary-aliases\">Also known as: example alias.</p></article>"
  },
  {
    "id": "landing",
    "title": "Landing and About editorial layouts",
    "pattern": "landing-.*|about-.*",
    "purpose": "Introduce the application, brand, features and editorial information.",
    "primary": "Home and About.",
    "reason": "The hero, logo, numbered landing links and editorial principles have a different communication goal than catalog/reference pages. Raised link cards, editorial panels, headings, copy and principle grids now compose Standard components.",
    "bases": [["surface",".surface / .card-grid"],["type",".intro / .eyebrow / .detail-heading"]],
    "overrides": "Brand hero and logo layout, numbered landing links, editorial feature/principle layout and callout treatment.",
    "uses": [
      [
        "Home",
        "/",
        "index.html"
      ],
      [
        "About",
        "/about",
        "about.html"
      ]
    ],
    "sample": "<div class=\"landing-links\"><a class=\"surface surface--raised landing-link\" href=\"/units\"><span class=\"landing-link-number\">01</span><strong>Explore Units</strong></a></div><div class=\"about-feature\"><span class=\"about-number\">01</span><div><h3 class=\"surface-title\">Example feature</h3><p class=\"detail-copy\">Editorial introduction to an application feature.</p></div></div><div class=\"surface surface--highlighted surface-body surface-body--flow about-callout\"><p class=\"detail-copy\">Illustrative editorial callout.</p></div>"
  }
];

function galleryParagraph(text, className = "detail-copy") {
  const node = document.createElement("p");
  node.className = className;
  node.textContent = text;
  return node;
}

function galleryList(items) {
  const list = document.createElement("ul");
  list.className = "detail-list";
  for (const item of items) {
    const row = document.createElement("li");
    row.textContent = item;
    list.append(row);
  }
  return list;
}

// Illustrative data, rendered by the same setup and marker cards as live scenarios.
function renderScenarioSetupSample(sample) {
  const item = {
    selected_army_points: 300,
    setup: {
      game_size: { swc: 6 },
      play_requirements: {
        classifiedObjectives: 1, sharedClassifiedObjectivesPerRound: 2,
        tacticalObjectives: 0, hvts: 4,
      },
      event_context: { reinforcements: { en: "suitable", es: "suitable" } },
    },
    placement: {
      geometry: { table: { width: 48, height: 48 } },
      marker_dimensions: [{
        count: 1, name: "Example Antenna Token", diameter_mm: 40,
        citation: { source_title: "Illustrative source", page: 18 },
      }],
    },
    source_issues: [{
      status: "needs-verification", gameSizeField: "swc",
      armyPoints: [300], id: "gallery-example",
    }],
  };
  const grid = document.createElement("div");
  grid.className = "scenario-setup-grid";
  const preparation = document.createElement("div");
  preparation.className = "section-stack";
  preparation.append(setupCard(item), markerCard(item));
  grid.append(preparation, sample.firstElementChild);
  const note = galleryParagraph("Illustrative source conflict only; these values are not a mission definition.", "detail-source");
  note.id = "scenario-source-issue-gallery-example";
  sample.replaceChildren(grid, note);
  const heading = document.createElement("h4");
  heading.className = "detail-fact-heading";
  heading.textContent = "Scenario objectives (illustrative)";
  sample.append(heading);
  appendObjectiveGrid(sample, [
    { name: "Activate a Console", timing: "immediate", maximumPoints: 2,
      awards: [{ objectivePoints: 2, condition: { kind: "reviewed-prose", text: "Activate a Console." } }] },
    { name: "Dominate a Zone", timing: "end-of-round", maximumPoints: 6, maximumPointsPerRound: 2,
      awards: [{ objectivePoints: 2, condition: { kind: "reviewed-prose", text: "Dominate the Zone." } }] },
    { name: "Hold the objective", timing: "end-of-game", maximumPoints: 3,
      awards: [{ objectivePoints: 3, condition: { kind: "reviewed-prose", text: "Control the objective." } },
        { objectivePoints: 1, condition: { kind: "reviewed-prose", text: "Contest the objective." } }] },
  ]);
}

function galleryFamilySection(family) {
  const category = family.reason ? "non-standard" : "standard";
  const container = document.getElementById("gallery-" + category);
  let section = container.querySelector('[aria-labelledby="gallery-' + family.id + '-heading"]');
  if (!section) {
    section = document.createElement("section");
    section.className = "detail-group reading-width";
    const heading = document.createElement("h3");
    heading.className = "detail-heading";
    heading.id = "gallery-" + family.id + "-heading";
    heading.textContent = family.title;
    section.setAttribute("aria-labelledby", heading.id);
    section.append(heading);
    container.append(section);
  }
  section.dataset.galleryFamily = family.id;
  section.dataset.galleryCategory = category;
  section.firstElementChild.after(
    galleryParagraph(family.purpose),
    galleryParagraph("Primary use: " + family.primary, "detail-source"),
  );
  if (family.notes) section.append(galleryList(family.notes));
  if (family.sample) {
    // All examples are maintained static markup, never markup from API or user input.
    const sample = document.createElement("div");
    sample.className = "detail-group";
    sample.dataset.gallerySample = family.id;
    sample.innerHTML = family.sample;
    family.renderSample?.(sample);
    section.append(sample);
  }
  if (family.reason) {
    const bases = galleryParagraph("Standard bases:", "detail-source");
    const baseList = document.createElement("ul");
    baseList.className = "detail-list";
    for (const [id, selectors] of family.bases) {
      const row = document.createElement("li");
      const link = document.createElement("a");
      link.href = "#gallery-" + id + "-heading";
      link.textContent = galleryFamilies.find(entry => entry.id === id).title;
      link.addEventListener("click", () => {
        const filter = document.getElementById("gallery-filter");
        if (filter.value) {
          filter.value = "";
          filter.dispatchEvent(new Event("input"));
        }
      });
      const code = document.createElement("code");
      code.textContent = selectors;
      row.append(link, " — ", code);
      baseList.append(row);
    }
    section.append(
      bases, baseList,
      galleryParagraph("Intended overrides: " + family.overrides),
      galleryParagraph("Why non-standard: " + family.reason),
    );
    const uses = document.createElement("ul");
    uses.className = "detail-list";
    for (const [label, href, source] of family.uses) {
      const row = document.createElement("li");
      const link = document.createElement("a");
      link.href = href;
      link.textContent = label;
      row.append(link, " — " + source);
      uses.append(row);
    }
    const label = galleryParagraph("Used in:", "detail-source");
    section.append(label, uses);
  }
  return section;
}

function collectGallerySelectors(rules, selectors) {
  for (const rule of rules) {
    if (rule.selectorText) selectors.add(rule.selectorText);
    if (rule.cssRules) collectGallerySelectors(rule.cssRules, selectors);
  }
}

function selectorDisclosure(selectors, missingNames = []) {
  const details = document.createElement("details");
  const summary = document.createElement("summary");
  summary.className = "disclosure-toggle";
  summary.textContent = "CSS selectors (" + selectors.size + ")";
  details.append(summary);
  if (missingNames.length) {
    details.append(galleryParagraph(
      "Names without matching example markup (" + missingNames.length +
      "): " + missingNames.join(", ") +
      ". These may be utilities, conditional states, live-page elements or missing examples.",
      "detail-source",
    ));
  }
  const list = document.createElement("ul");
  list.className = "detail-list";
  for (const selector of [...selectors].sort()) {
    const item = document.createElement("li");
    item.className = "detail-copy";
    const code = document.createElement("code");
    code.textContent = selector;
    item.append(code);
    list.append(item);
  }
  details.append(list);
  return details;
}

function populateGalleryInventory() {
  const status = document.getElementById("gallery-inventory-status");
  const entries = galleryFamilies.map(family => ({
    ...family,
    matcher: new RegExp("^(?:" + family.pattern + ")$"),
    section: galleryFamilySection(family),
    selectors: new Set(),
    names: new Set(),
  }));
  // Presence is only a markup coverage hint, not proof of visual equivalence
  // or of a matching conditional selector in the current theme and viewport.
  const markupNames = new Set();
  for (const node of document.querySelectorAll("[class], [id]")) {
    if (node.id) markupNames.add(node.id);
    for (const name of node.classList) markupNames.add(name);
  }
  const styleNames = new Set();
  const selectors = new Set();
  for (const sheet of document.styleSheets) {
    if (sheet.href && new URL(sheet.href, location.href).origin !== location.origin) continue;
    collectGallerySelectors(sheet.cssRules, selectors);
  }
  const unknown = new Map();
  const byId = new Map(entries.map(entry => [entry.id, entry]));
  for (const selector of selectors) {
    const tokens = [...selector.matchAll(/[.#]([a-z][\w-]*)/gi)].map(match => match[1]);
    for (const token of tokens) {
      styleNames.add(token);
      const matches = entries.filter(entry => entry.matcher.test(token));
      if (!matches.length) {
        if (!unknown.has(token)) unknown.set(token, new Set());
        unknown.get(token).add(selector);
      }
      for (const entry of matches) {
        entry.selectors.add(selector);
        entry.names.add(token);
      }
    }
    if (!tokens.length) {
      const family = selector.includes("data-provenance") ? "definition" : "type";
      byId.get(family).selectors.add(selector);
    }
  }
  for (const entry of entries) {
    const missingNames = [...entry.names].filter(name => !markupNames.has(name)).sort();
    entry.section.append(selectorDisclosure(entry.selectors, missingNames));
    entry.section.dataset.gallerySearch = (
      entry.section.textContent + " " + [...entry.selectors].join(" ")
    ).toLowerCase();
  }
  if (unknown.size) {
    const section = document.createElement("section");
    section.id = "gallery-unclassified";
    section.className = "detail-group reading-width";
    section.dataset.galleryFamily = "unclassified";
    section.dataset.galleryCategory = "non-standard";
    const heading = document.createElement("h3");
    heading.className = "detail-heading";
    heading.textContent = "Unclassified styles — review required";
    section.append(heading, galleryParagraph(
      "These styles have no registered family, purpose or usage explanation. Classify them and add a visual example before treating the inventory as complete."
    ));
    const unmatchedSelectors = new Set();
    for (const [token, matches] of unknown) {
      section.append(galleryParagraph(token, "detail-source"));
      for (const selector of matches) unmatchedSelectors.add(selector);
    }
    section.append(selectorDisclosure(unmatchedSelectors));
    section.dataset.gallerySearch = section.textContent.toLowerCase();
    document.getElementById("gallery-non-standard").append(section);
  }
  const sections = [...gallery.querySelectorAll("[data-gallery-family]")];
  const filter = document.getElementById("gallery-filter");
  function updateFilter() {
    const query = filter.value.trim().toLowerCase();
    let shown = 0;
    for (const section of sections) {
      section.hidden = !section.dataset.gallerySearch.includes(query);
      if (!section.hidden) shown++;
    }
    status.textContent = shown + " of " + sections.length + " element families · " +
      selectors.size + " unique CSS selectors" +
      (unknown.size ? " · " + unknown.size + " unclassified style names" : " · no unclassified style names") +
      " · " + [...styleNames].filter(name => !markupNames.has(name)).length +
      " of " + styleNames.size + " style names without matching example markup";
  }
  filter.addEventListener("input", updateFilter);
  updateFilter();
}

populateGalleryInventory();

