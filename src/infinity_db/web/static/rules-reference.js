import { appendMaintainedText, maintainedTextFragment, ruleTag } from "./maintained-text.js";
import { ammunitionFactRows } from "./ammunition-facts.js";
import { immunityCaseRows } from "./immunity-cases.js";
import { skillCategoryBadge } from "./skill-categories.js";
import { tableViewport } from "./view-components.js";

function citationLabel(citation, { includeLocationDetails = false } = {}) {
  const source = citation.source_title || citation.source_id || "Source";
  const version = citation.source_version && !source.toLowerCase().includes(
    citation.source_version.toLowerCase()
  ) ? ` v${citation.source_version}` : "";
  const location = citation.page
    ? `p. ${citation.page}`
    : citation.heading || citation.member || citation.section || "";
  const details = includeLocationDetails
    ? [...new Set([citation.heading, citation.section].filter((value) => value && value !== location))]
    : [];
  return `${source}${version}${location ? `, ${location}` : ""}`
    + (details.length ? ` (${details.join("; ")})` : "");
}

export function rulesCitationNode(citation, options = {}) {
  const label = citationLabel(citation, options);
  if (!citation.source_url) return document.createTextNode(label);
  const link = document.createElement("a");
  link.href = citation.source_url;
  link.target = "_blank";
  link.rel = "noopener noreferrer";
  link.textContent = label;
  return link;
}

export function rulesCitationList(citations, {
  label = "Sources: ", discloseArchive = false, includeLocationDetails = false,
} = {}) {
  const paragraph = document.createElement("p");
  paragraph.className = "detail-source rules-source-citations";
  if (label) {
    const heading = document.createElement("strong");
    heading.className = "rules-provenance-label";
    heading.textContent = label;
    paragraph.append(heading);
  }
  if (!citations.length) {
    paragraph.append("Unavailable.");
  } else {
    for (const [index, citation] of citations.entries()) {
      if (index) paragraph.append(" · ");
      paragraph.append(rulesCitationNode(citation, { includeLocationDetails }));
      if (discloseArchive && citation.member) {
        paragraph.append(` (archived member ${citation.member}`);
        if (citation.source_url) paragraph.append("; link opens source site");
        paragraph.append(")");
      }
    }
  }
  return paragraph;
}

function applicabilityText(rule) {
  const parts = [];
  if (rule.collection?.title) parts.push(rule.collection.title);
  if (rule.scope?.game) parts.push(rule.scope.game);
  const seasons = Array.isArray(rule.scope?.seasons) ? rule.scope.seasons : [];
  if (seasons.length && !(seasons.length === 1 && seasons[0] === "current")) {
    parts.push(seasons.join(", "));
  }
  const scenarios = Array.isArray(rule.applicable_scenarios) ? rule.applicable_scenarios : [];
  if (scenarios.length) parts.push(scenarios.map((item) => item.name).join(", "));
  return parts.join(" · ");
}

function relationHref(record) {
  const reference = record.public_reference;
  if (reference?.href) return reference.href;
  if (!reference?.catalog || !reference?.id) return null;
  return `/${reference.catalog}/${encodeURIComponent(reference.id)}`;
}

function relationPresentation(relation) {
  const presentation = relation.presentation;
  const record = relation.record;
  if (!presentation?.label || !presentation?.group_id || !presentation?.group_label
      || !Number.isFinite(presentation?.group_order)
      || !Number.isFinite(presentation?.relation_order) || !record?.name) return null;
  return { relation, presentation, label: presentation.label, record };
}

function relationNode(presentation) {
  const { label, record } = presentation;
  const item = document.createElement("li");
  if (label) {
    const relationLabel = document.createElement("span");
    relationLabel.className = "rules-relation-label";
    relationLabel.textContent = `${label}: `;
    item.append(relationLabel);
  }

  const href = relationHref(record);
  if (href) {
    const link = document.createElement("a");
    link.href = href;
    link.textContent = record.name;
    item.append(link);
  } else {
    item.append(document.createTextNode(record.name));
  }
  return item;
}

function relatedRulesSection(groups, headingTag, includeHeading = true) {
  const section = document.createElement("div");
  section.className = "detail-fact-group rules-relations";
  if (includeHeading) {
    const heading = document.createElement(headingTag);
    heading.className = "detail-fact-heading detail-fact-heading--section";
    heading.textContent = "Related rules";
    section.append(heading);
  }
  for (const { label, items } of groups) {
    const group = document.createElement("div");
    group.className = "rules-relation-group";
    if (label) {
      const groupHeading = document.createElement(headingTag === "h3" ? "h4" : "h5");
      groupHeading.className = "rules-relation-group-heading";
      groupHeading.textContent = label;
      group.append(groupHeading);
    }
    const list = document.createElement("ul");
    list.className = "detail-list";
    list.append(...items.map(relationNode));
    group.append(list);
    section.append(group);
  }
  return section;
}

// Profile references have no authored relationship labels. Share the list
// presentation without inventing a mechanical relationship.
export function relatedRuleReferences(references, { headingTag = "h4", includeHeading = true } = {}) {
  return relatedRulesSection(
    [{ items: references.map((record) => ({ record })) }], headingTag, includeHeading,
  );
}

function appendRuleRelations(container, rule, headingTag = "h4") {
  const relations = (rule.display_relations || [])
    .map(relationPresentation)
    .filter(Boolean);
  if (!relations.length) return;

  const groups = new Map();
  for (const item of relations) {
    const { group_id: id, group_label: label, group_order: order } = item.presentation;
    const relationGroup = groups.get(id) || { id, label, order, relations: [] };
    relationGroup.relations.push(item);
    groups.set(id, relationGroup);
  }

  const sorted = [...groups.values()].sort((left, right) => (
    left.order - right.order || left.label.localeCompare(right.label)
  )).map((group) => ({
    label: group.label,
    items: group.relations.sort((left, right) => (
      left.presentation.relation_order - right.presentation.relation_order
      || left.label.localeCompare(right.label)
      || left.record.name.localeCompare(right.record.name, undefined, { numeric: true })
    )),
  }));
  container.append(relatedRulesSection(sorted, headingTag));
}

function ruleBadgeRow(rule) {
  const skillTypes = rule.skill_types || (rule.skill_type ? [rule.skill_type] : []);
  const declarationCategories = rule.declaration_categories || [];
  const categories = [];
  const seenCategories = new Set();
  for (const category of [...skillTypes, ...declarationCategories]) {
    const key = (category?.category_name || category?.name || category?.id)?.trim().toLowerCase();
    if (!key || seenCategories.has(key)) continue;
    seenCategories.add(key);
    categories.push(category);
  }
  const labels = rule.labels || [];
  if (!categories.length && !labels.length) return null;

  const badgeRow = document.createElement("p");
  badgeRow.className = "detail-badges";
  for (const label of labels) {
    badgeRow.append(ruleTag(label.name, "label", {
      href: label.id ? `/labels/${encodeURIComponent(label.id)}` : null,
      tokens: label.description_tokens,
      description: label.description || (label.name === "Scenario"
        ? "A qualifier identifying a Skill defined by the Scenario rules."
        : ""),
    }));
  }
  for (const category of categories) {
    badgeRow.append(
      skillCategoryBadge(category, category.category_name || category.name)
    );
  }
  return badgeRow;
}

const sourceStatuses = {
  context: ["Source context", "Context", "Additional source context; open the source note."],
  "needs-verification": ["Needs verification", "Uncertain", "The source meaning is uncertain. Open the source note."],
  "reviewed-resolution": ["Reviewed interpretation", "Reviewed", "Open the reviewed source interpretation."],
};

function sourceStatusTag(issue, suffix = "") {
  const [, label, description] = sourceStatuses[issue.status] || sourceStatuses.context;
  return ruleTag(label + suffix, "provenance", { href: issue.href, description });
}

// All source notes, including mission issues, use the same evidence-card geometry.
export function sourceNoteCard(issue, { id, className = "" } = {}) {
  const [title, , description] = sourceStatuses[issue.status] || sourceStatuses.context;
  const card = document.createElement("article");
  card.className = `surface surface--subtle surface--clipped surface-body surface-body--compact source-note-card ${className}`.trim();
  if (id) card.id = id;
  if (issue.status === "needs-verification") card.setAttribute("data-provenance", "source-uncertainty");
  else if (issue.status === "reviewed-resolution") card.setAttribute("data-provenance", "reviewed-interpretation");
  const heading = document.createElement("div");
  heading.className = "surface-titlebar";
  const label = document.createElement("h3");
  label.className = "surface-title";
  label.textContent = title;
  heading.append(label, ruleTag(sourceStatuses[issue.status]?.[1] || "Context", "provenance", { description }));
  const copy = document.createElement("p");
  copy.className = "detail-copy";
  appendMaintainedText(copy, issue.description_tokens, issue.description);
  card.append(heading, copy);
  return card;
}

let sourceNoteSequence = 0;

// Notes own their text once. Links are projected for each rendered card instance,
// so repeated embedded Skills cannot point to the wrong occurrence.
function prepareSkillSourceNotes(rule) {
  const cards = [];
  const general = [];
  const factIssues = [...(rule.fact_source_issues || [])];
  for (const [index, note] of (rule.facts?.sourceNotes || []).entries()) {
    const annotation = rule.facts.sourceNoteAnnotations?.[index];
    const id = `skill-source-note-${++sourceNoteSequence}`;
    const issue = {
      status: annotation?.status || "context",
      description: note,
      description_tokens: rule.fact_tokens?.sourceNotes?.[index],
      href: `#${id}`,
    };
    cards.push(sourceNoteCard(issue, { id, className: "rules-source-note" }));
    const targets = annotation?.targets || [];
    if (!targets.length) general.push(issue);
    else for (const target of targets) factIssues.push({ ...target, status: issue.status, href: issue.href });
  }
  return { rule: { ...rule, fact_source_issues: factIssues }, cards, general };
}

function appendGeneralSourceTags(header, issues) {
  if (!issues.length) return;
  const tags = header.querySelector(":scope > .detail-badges") || document.createElement("div");
  tags.className = "detail-badges";
  for (const [index, issue] of issues.entries()) {
    const sameStatus = issues.filter((entry) => entry.status === issue.status).length;
    tags.append(sourceStatusTag(issue, sameStatus > 1 ? ` (${index + 1})` : ""));
  }
  if (!tags.parentElement) header.append(tags);
}

function appendSkillNoteCards(sources, cards, headingTag) {
  if (!cards.length) return;
  const notes = document.createElement("section");
  notes.className = "detail-fact-group skill-source-notes";
  const heading = document.createElement(headingTag);
  heading.className = "detail-fact-heading";
  heading.textContent = "Source notes";
  notes.append(heading, ...cards);
  sources.prepend(notes);
}

function appendRuleFactGroup(container, rule, key, label, headingTag = "h4", entries = null) {
  const facts = rule.facts || {};
  const rows = entries ?? (Array.isArray(facts[key])
    ? facts[key].map((_, index) => [key, index]) : []);
  if (!rows.length) return;
  const group = document.createElement("div");
  group.className = "detail-fact-group";
  group.dataset.ruleFact = key;
  group.setAttribute("data-provenance", key === "clarifications"
    ? "reviewed-explanation" : "maintained-rule");
  const heading = document.createElement(headingTag);
  heading.className = "detail-fact-heading";
  heading.textContent = label;
  if (key === "clarifications") {
    const context = document.createElement("p");
    context.className = "rules-provenance-caption";
    context.textContent = "InfinityDB-reviewed explanation or example; see source citations.";
    group.append(heading, context);
  }
  const list = document.createElement("ul");
  list.className = "detail-list";
  for (const [field, index] of rows) {
    const item = document.createElement("li");
    if (field !== key) item.dataset.sourceFact = `${field}:${index}`;
    appendMaintainedText(item, rule.fact_tokens?.[field]?.[index], facts[field][index]);
    const issues = (rule.fact_source_issues || []).filter(
      (issue) => issue.field === field && issue.index === index,
    );
    for (const issue of issues) {
      const context = issues.length > 1 && issue.collection
        ? ` (${issue.collection.toUpperCase().replace("-", " ")})` : "";
      item.append(" ", sourceStatusTag(issue, context));
    }
    list.append(item);
  }
  if (key === "clarifications") group.append(list);
  else {
    if (label) group.append(heading);
    group.append(list);
  }
  container.append(group);
}

function appendGameSetupTable(container, rule) {
  if (rule.id !== "rule:game-modes") return;
  const setup = rule.facts?.gameSetupTable;
  if (!Array.isArray(setup?.rows)) return;
  const group = document.createElement("section");
  group.className = "detail-fact-group game-setup-reference";
  const heading = document.createElement("h4");
  heading.className = "detail-fact-heading";
  heading.textContent = "N5.3 recommended Game Modes and Retreat! thresholds";
  const guidance = document.createElement("p");
  guidance.className = "detail-copy";
  guidance.textContent = "Table and Deployment Zone dimensions are in inches per player; duration is an estimate in minutes. Retreat! thresholds are army-level game conditions, not recommendations.";
  const table = document.createElement("table");
  table.className = "data-table--reference";
  table.setAttribute("aria-label", "Recommended Game Modes and source Retreat thresholds");
  const head = document.createElement("thead");
  const headers = ["Game mode", "Army points", "Base SWC", "Table (in)", "Deployment Zone (in)", "Duration (min)", "Retreat! at or below (VP)"];
  const headingRow = document.createElement("tr");
  for (const label of headers) {
    const th = document.createElement("th");
    th.scope = "col";
    th.textContent = label;
    headingRow.append(th);
  }
  head.append(headingRow);
  const body = document.createElement("tbody");
  for (const mode of setup.rows) {
    const row = document.createElement("tr");
    const cells = [
      mode.name, mode.armyPoints, mode.baseSwc,
      mode.tableInches.join(" × "), mode.deploymentZoneInches.join(" × "),
      mode.durationMinutes, mode.retreatThresholdVictoryPoints,
    ];
    for (const [index, value] of cells.entries()) {
      const cell = document.createElement(index === 0 ? "th" : "td");
      if (index === 0) cell.scope = "row";
      cell.textContent = String(value);
      row.append(cell);
    }
    body.append(row);
  }
  table.append(head, body);
  group.append(heading, guidance, tableViewport(table));
  container.append(group);
}

function appendTemplateDimensions(container, rule) {
  const dimensions = rule.facts?.templateDimensions;
  if (!Array.isArray(dimensions) || !dimensions.length) return;
  const group = document.createElement("section");
  group.className = "detail-fact-group";
  const heading = document.createElement("h4");
  heading.className = "detail-fact-heading";
  heading.textContent = "Template types and dimensions";
  const guidance = document.createElement("p");
  guidance.className = "detail-copy";
  guidance.textContent = "Official physical dimensions are shown in both units as labelled in the source illustration.";
  const list = document.createElement("ul");
  list.className = "detail-list";
  for (const template of dimensions) {
    const item = document.createElement("li");
    const name = document.createElement("strong");
    name.textContent = template.name;
    item.append(name, `: ${template.millimeters / 10} cm / ${template.inches}″ ${template.dimension}.`);
    list.append(item);
  }
  const estimates = document.createElement("div");
  estimates.setAttribute("data-provenance", "reviewed-explanation");
  const estimateHeading = document.createElement("h4");
  estimateHeading.className = "detail-fact-heading";
  estimateHeading.textContent = "Measured Teardrop widths and estimated geometry";
  const note = document.createElement("p");
  note.className = "rules-provenance-caption";
  note.textContent = "Widths measured with digital calipers on one physical example of each template. Nominal widths and broad-end shapes are estimates from the official illustration and photographs. These are not official outline specifications.";
  const estimateList = document.createElement("ul");
  estimateList.className = "detail-list";
  for (const template of dimensions) {
    if (template.measuredWidthMillimeters == null) continue;
    const item = document.createElement("li");
    const name = document.createElement("strong");
    name.textContent = template.name;
    item.append(name, `: ${template.measuredWidthMillimeters} mm measured width; likely nominal width ${template.estimatedNominalWidthMillimeters} mm. Estimated broad end: ${template.estimatedHeadShape}.`);
    if (template.estimatedHeadLengthMillimeters) {
      item.append(` The fitted ellipse is approximately ${template.estimatedHeadLengthMillimeters.join("–")} mm along its long axis.`);
    }
    estimateList.append(item);
  }
  estimates.append(estimateHeading, note, estimateList);
  group.append(heading, guidance, list, estimates);
  container.append(group);
}

function appendTerrainExamples(container, rule) {
  if (rule.id !== "rule:special-terrain") return;
  const examples = rule.facts?.terrainExamples;
  if (!Array.isArray(examples?.rows)) return;
  const group = document.createElement("section");
  group.className = "detail-fact-group terrain-examples-reference";
  group.setAttribute("data-provenance", "source-example");
  const heading = document.createElement("h4");
  heading.className = "detail-fact-heading";
  heading.textContent = "Suggested terrain combinations";
  const guidance = document.createElement("p");
  guidance.className = "detail-copy";
  guidance.textContent = "Examples to agree before play, not additional Terrain Types or mandatory scenery. A dash preserves a dash in the source; optional and conditional values remain as printed.";
  const table = document.createElement("table");
  table.className = "data-table--reference";
  table.setAttribute("aria-label", "Suggested terrain combinations");
  const head = document.createElement("thead");
  const headingRow = document.createElement("tr");
  for (const label of ["Example", "Terrain Type", "Difficult Terrain", "Visibility Conditions", "Saturation Zone"]) {
    const cell = document.createElement("th");
    cell.scope = "col";
    cell.textContent = label;
    headingRow.append(cell);
  }
  head.append(headingRow);
  const body = document.createElement("tbody");
  for (const example of examples.rows) {
    const row = document.createElement("tr");
    for (const [index, field] of ["name", "terrainType", "difficultTerrain", "visibility", "saturation"].entries()) {
      const cell = document.createElement(index === 0 ? "th" : "td");
      if (index === 0) cell.scope = "row";
      cell.textContent = example[field];
      row.append(cell);
    }
    body.append(row);
  }
  table.append(head, body);
  const viewport = tableViewport(table);
  viewport.tabIndex = 0;
  viewport.setAttribute("role", "region");
  viewport.setAttribute("aria-label", "Suggested terrain combinations, scroll for all columns");
  group.append(heading, guidance, viewport);
  container.append(group);
}

function appendAmmunitionFacts(container, rule) {
  if (rule.kind !== "ammunition") return;
  const states = new Map((rule.display_relations || [])
    .filter((relation) => relation.record?.kind === "state")
    .map((relation) => [relation.record.id, relation.record]));
  const stateNames = Object.fromEntries(
    [...states].map(([id, state]) => [id, state.name])
  );
  const rows = ammunitionFactRows(rule.facts, stateNames);
  const references = new Map((rule.display_relations || [])
    .filter((relation) => relation.record)
    .map((relation) => [relation.record.id, relation.record]));
  if (!rows.length) return;
  const group = document.createElement("div");
  group.className = "detail-fact-group ammunition-mechanics";
  const heading = document.createElement("h4");
  heading.className = "detail-fact-heading";
  heading.textContent = "Reviewed mechanics";
  const list = document.createElement("dl");
  list.className = "fact-list fact-list--paired ammunition-mechanics-list";
  for (const [label, value, referenceId] of rows) {
    const term = document.createElement("dt");
    const reference = referenceId ? references.get(referenceId) : null;
    const href = reference ? relationHref(reference) : null;
    if (href) {
      const link = document.createElement("a");
      link.href = href;
      link.textContent = label;
      term.append(link);
    } else {
      term.textContent = label;
    }
    const description = document.createElement("dd");
    description.textContent = value;
    list.append(term, description);
  }
  const caveat = document.createElement("p");
  caveat.className = "detail-source";
  caveat.textContent = "See the rules above for all conditions and exceptions.";
  group.append(heading, list, caveat);
  container.append(group);
}

function appendImmunityCases(container, rule, headingTag = "h4") {
  if (rule.id !== "skill:immunity") return;
  const rows = immunityCaseRows(rule.facts);
  if (!rows.length) return;
  const group = document.createElement("div");
  group.className = "detail-fact-group immunity-reviewed-cases";
  const heading = document.createElement(headingTag);
  heading.className = "detail-fact-heading";
  heading.textContent = "Reviewed interactions";
  const list = document.createElement("ul");
  list.className = "detail-list";
  for (const row of rows) {
    const item = document.createElement("li");
    item.setAttribute("data-provenance", row.provenance);
    const title = document.createElement("strong");
    appendMaintainedText(title, row.title);
    const explanation = document.createElement("p");
    explanation.className = "detail-copy";
    appendMaintainedText(explanation, row.detail);
    const provenance = document.createElement("p");
    provenance.className = "detail-source";
    provenance.textContent = row.evidence;
    item.append(title, provenance, explanation);
    list.append(item);
  }
  const caveat = document.createElement("p");
  caveat.className = "detail-source";
  caveat.textContent = "Only these conditions are reviewed. Critical counts assume no Immunity (Critical) unless a case explicitly covers it; see the cited rules below.";
  group.append(heading, list, caveat);
  container.append(group);
}

// Blank lines mark semantic paragraphs in maintained summaries. Preserve inline
// links and emphasis when a paragraph boundary falls inside a text token.
function summaryParagraphs(tokens, fallback = "") {
  const paragraphs = [[]];
  const source = Array.isArray(tokens) ? tokens : [{ type: "text", text: fallback }];
  for (const token of source) {
    if (token?.type !== "text") {
      paragraphs[paragraphs.length - 1].push(token);
      continue;
    }
    const parts = (token.text || "").split(/\n\s*\n/);
    for (const [index, part] of parts.entries()) {
      if (index) paragraphs.push([]);
      if (part) paragraphs[paragraphs.length - 1].push({ type: "text", text: part });
    }
  }
  return paragraphs.filter((tokens) => tokens.some(
    (token) => token.type !== "text" || token.text.trim(),
  ));
}

function hasRedundantRuleSummary(rule) {
  if (typeof rule.name !== "string" || typeof rule.summary !== "string") return false;
  const summary = rule.summary.trim();
  const label = `Rules for ${rule.name}`;
  return (summary === label || summary === `${label}.`)
    && (!Array.isArray(rule.summary_tokens)
      || rule.summary_tokens.every((token) => token?.type === "text"));
}

export function ruleContextRestrictionParagraphs(rule) {
  return (rule.facts?.contextRestrictions || [])
    .map((restriction, index) => {
      const paragraph = document.createElement("p");
      paragraph.className = "detail-copy";
      const label = document.createElement("strong");
      label.textContent = `${restriction.label}: `;
      paragraph.append(label);
      appendMaintainedText(paragraph, rule.fact_tokens?.contextRestrictions?.[index], restriction.text);
      return paragraph;
    });
}

// State sections are a presentation projection of the original maintained facts.
// Keep original field/index identities for reference tokens and source annotations.
function stateFactSections(facts) {
  const assignments = new Map();
  for (const [section, references] of Object.entries(facts.stateSections || {})) {
    for (const [field, index] of references) assignments.set(`${field}:${index}`, section);
  }
  const sections = Object.fromEntries(
    ["activation", "effects", "restrictions", "cancellation", "clarifications"]
      .map((key) => [key, []]),
  );
  for (const field of ["requirements", "effects", "restrictions", "clarifications"]) {
    for (const [index] of (facts[field] || []).entries()) {
      const section = assignments.get(`${field}:${index}`)
        || (field === "requirements" ? "activation" : field);
      sections[section].push([field, index]);
    }
  }
  return sections;
}

function appendRuleDetails(
  container,
  rule,
  {
    includeBadges = true,
    includeApplicability = true,
    beforeRelations = [],
    includeLocationDetails = false,
    summaryContainer = container,
    definitionContainer = container,
    relationContainer = container,
    sourceContainer = container,
    citationLabel = "Sources: ",
    includeCitations = true,
    compactProse = false,
    headingTag = "h4",
    includeSourceNotes = true,
  } = {},
) {
  for (const paragraphTokens of (
    hasRedundantRuleSummary(rule) ? [] : summaryParagraphs(rule.summary_tokens, rule.summary)
  )) {
    const paragraph = document.createElement("p");
    paragraph.className = "detail-copy";
    paragraph.setAttribute("data-provenance", "maintained-rule");
    appendMaintainedText(paragraph, paragraphTokens);
    summaryContainer.append(paragraph);
  }

  const badgeRow = includeBadges ? ruleBadgeRow(rule) : null;
  if (badgeRow) container.append(badgeRow);

  const facts = rule.facts || {};
  const stateSections = rule.kind === "state" ? stateFactSections(facts) : null;
  if (stateSections) {
    for (const [key, label] of [
      ["activation", "Activation"], ["effects", "Effects"],
      ["restrictions", "Restrictions"], ["cancellation", "Cancellation"],
    ]) {
      appendRuleFactGroup(definitionContainer, rule, key, label, headingTag, stateSections[key]);
    }
  } else {
    appendRuleFactGroup(definitionContainer, rule, "requirements", "Requirements", headingTag);
    if (compactProse && !facts.requirements?.length && !facts.restrictions?.length) {
      appendRuleFactGroup(definitionContainer, rule, "effects", "", headingTag);
    } else {
      appendRuleFactGroup(definitionContainer, rule, "effects", "Effects", headingTag);
    }
  }
  appendGameSetupTable(container, rule);
  appendTemplateDimensions(container, rule);
  appendTerrainExamples(container, rule);
  appendAmmunitionFacts(container, rule);

  const specialists = facts.specialists?.anyOfSkills;
  if (Array.isArray(specialists) && specialists.length) {
    const group = document.createElement("div");
    group.className = "detail-fact-group";
    const heading = document.createElement(headingTag);
    heading.className = "detail-fact-heading";
    heading.textContent = "Qualifying Skills";
    const list = document.createElement("ul");
    list.className = "detail-list";
    for (const [index, identifier] of specialists.entries()) {
      const item = document.createElement("li");
      appendMaintainedText(item, rule.fact_tokens?.specialists?.[index], identifier);
      list.append(item);
    }
    group.append(heading, list);
    container.append(group);
  }

  if (!stateSections) {
    appendRuleFactGroup(definitionContainer, rule, "restrictions", "Restrictions", headingTag);
  }
  definitionContainer.append(...ruleContextRestrictionParagraphs(rule));
  appendRuleFactGroup(
    container, rule, "clarifications", "Clarifications and examples", headingTag,
    stateSections?.clarifications,
  );
  appendImmunityCases(container, rule, headingTag);

  container.append(...beforeRelations);
  appendRuleRelations(relationContainer, rule, headingTag);

  for (const [index, note] of (includeSourceNotes ? rule.facts?.sourceNotes || [] : []).entries()) {
    const paragraph = document.createElement("p");
    paragraph.className = "rules-source-note";
    const label = document.createElement("strong");
    label.className = "rules-provenance-label";
    label.textContent = "Source context: ";
    paragraph.append(label);
    appendMaintainedText(paragraph, rule.fact_tokens?.sourceNotes?.[index], note);
    sourceContainer.append(paragraph);
  }

  const applicability = includeApplicability && !rule.citations?.length
    ? applicabilityText(rule) : "";
  if (applicability) {
    const context = document.createElement("p");
    context.className = "detail-source";
    context.textContent = applicability;
    sourceContainer.append(context);
  }

  if (includeCitations && rule.citations?.length) {
    sourceContainer.append(rulesCitationList(rule.citations, {
      label: citationLabel, includeLocationDetails,
    }));
  }
}


export function hasGameplayRuleFacts(rule) {
  return [rule, ...(rule?.supplements || [])].some((contribution) => {
    const facts = contribution?.facts || {};
    return ["requirements", "effects", "restrictions", "clarifications"].some(
      (key) => Array.isArray(facts[key]) && facts[key].length,
    );
  });
}

export function gameplayVariantRules(variants, { includeSourceSummaries = false } = {}) {
  const result = [];
  const seen = new Set();
  for (const variant of variants || []) {
    for (const rule of variant.rules || []) {
      const reviewedSourceSummary = includeSourceSummaries
        && rule.variant_semantics?.inheritance === "source"
        && typeof rule.summary === "string" && rule.summary.trim();
      if (!hasGameplayRuleFacts(rule) && !reviewedSourceSummary) continue;
      const key = rule.id || rule;
      if (seen.has(key)) continue;
      seen.add(key);
      result.push(rule);
    }
  }
  return result;
}

export function levelEffectsSection(rules) {
  const rule = (rules || []).find((candidate) => (candidate.facts?.levels || []).some(
    (level) => Array.isArray(level?.effects) && level.effects.length,
  ));
  if (!rule) return null;

  const levels = rule.facts.levels
    .map((level, index) => ({ level, index }))
    .filter(({ level }) => Array.isArray(level?.effects) && level.effects.length);
  const section = document.createElement("section");
  section.className = "detail-group";
  const heading = document.createElement("h2");
  heading.className = "detail-heading";
  heading.textContent = `${rule.name} levels`;

  const table = document.createElement("table");
  table.className = "data-table--compact data-table--reference level-effects-table";
  const caption = document.createElement("caption");
  caption.className = "sr-only";
  caption.textContent = `${rule.name} level effects`;
  const head = document.createElement("thead");
  head.innerHTML = '<tr><th class="table-column--metric" scope="col">Level</th><th class="table-column--descriptor" scope="col">Effects</th></tr>';
  const body = document.createElement("tbody");

  for (const { level, index: levelIndex } of levels) {
    const row = document.createElement("tr");
    const levelCell = document.createElement("th");
    levelCell.scope = "row";
    levelCell.className = "table-column--metric";
    levelCell.textContent = String(level.level);
    const effectsCell = document.createElement("td");
    effectsCell.className = "table-column--descriptor";
    const list = document.createElement("ul");
    list.className = "detail-list level-effects-list";
    const tokenRows = rule.fact_tokens?.levels?.[levelIndex]?.effects || [];
    for (const [effectIndex, effect] of level.effects.entries()) {
      const item = document.createElement("li");
      appendMaintainedText(item, tokenRows[effectIndex], effect);
      list.append(item);
    }
    effectsCell.append(list);
    row.append(levelCell, effectsCell);
    body.append(row);
  }

  table.append(caption, head, body);
  section.append(heading, tableViewport(table));
  return section;
}

function ruleTitlebar(rule, titleTag, headerContent = []) {
  const header = document.createElement("header");
  header.className = "surface-titlebar surface-titlebar--ruled rules-card-titlebar";
  const title = document.createElement(titleTag);
  title.className = "surface-title";
  title.textContent = rule.name;
  header.append(title);
  const badgeRow = ruleBadgeRow(rule);
  if (badgeRow) header.append(badgeRow);
  header.append(...headerContent);
  return header;
}

function appendRuleSupplements(container, rule, { includeApplicability, includeLocationDetails, includeCitations = true, headingTag = "h4", skillNotes = null }) {
  for (const supplement of rule.supplements || []) {
    const supplemental = document.createElement("div");
    supplemental.className = "rules-supplement";
    const supplementTitle = document.createElement(headingTag);
    supplementTitle.className = "detail-fact-heading";
    supplementTitle.textContent = "Additional rules";
    supplemental.append(supplementTitle);
    const prepared = skillNotes ? prepareSkillSourceNotes(supplement) : null;
    if (prepared) {
      appendGeneralSourceTags(supplemental, prepared.general);
      skillNotes.push(...prepared.cards);
    }
    appendRuleDetails(supplemental, prepared?.rule || supplement, {
      includeApplicability, includeLocationDetails, includeCitations, includeSourceNotes: !prepared,
    });
    container.append(supplemental);
  }
}

export function rulesReferenceArticle(
  rule,
  {
    leadingContent = [],
    headerContent = [],
    beforeRelations = [],
    includeApplicability = true,
    includeLocationDetails = false,
    pageTitle = null,
    presentation = "card",
    includeCitations = true,
  } = {},
) {
  // Use the definition's declared type, not the page it happens to appear on.
  if (rule.kind === "state") {
    return stateReferenceArticle(rule, {
      leadingContent, headerContent, beforeRelations, includeApplicability, includeLocationDetails,
      includeCitations,
      sourceHeading: includeCitations ? `Sources — ${rule.name}` : `Source notes — ${rule.name}`,
    });
  }
  if (rule.kind === "skill" || rule.kind === "equipment") {
    const renderDefinition = rule.kind === "equipment" ? equipmentReferenceArticle : skillReferenceArticle;
    return renderDefinition(rule, {
      leadingContent, headerContent, beforeRelations, includeApplicability, includeLocationDetails,
      includeCitations,
      sourceHeading: includeCitations ? `Sources — ${rule.name}` : `Source notes — ${rule.name}`,
    });
  }
  const article = document.createElement("article");
  const prose = presentation === "prose";
  article.className = prose ? "detail-group rule-prose"
    : "surface surface--subtle detail-section reference-detail-section";
  if (rule.id) article.id = `rule-${rule.id.replaceAll(":", "-")}`;
  const header = prose ? document.createElement("h3") : ruleTitlebar(rule, "h3", headerContent);
  if (prose) {
    header.className = "detail-fact-heading";
    header.textContent = rule.name;
  }
  if (!prose && rule.name === pageTitle) {
    // Keep the definition's accessible title and any distinct header badges.
    if (header.childElementCount === 1) header.className = "sr-only";
    else header.firstElementChild.className = "sr-only";
  }
  article.append(header, ...leadingContent);
  appendRuleDetails(article, rule, {
    includeBadges: false,
    includeApplicability,
    beforeRelations,
    includeLocationDetails,
    includeCitations,
    compactProse: prose,
  });

  appendRuleSupplements(article, rule, { includeApplicability, includeLocationDetails, includeCitations });
  return article;
}

export function rulesReferenceSection(
  rules, headingText = "Rules reference", { includeLocationDetails = false, pageTitle = null } = {},
) {
  const section = document.createElement("section");
  section.className = "detail-group reading-width rules-reference";
  const heading = document.createElement("h2");
  heading.className = "detail-heading";
  heading.textContent = headingText;
  section.append(heading, ...rules.map((rule) => rulesReferenceArticle(
    rule, { includeLocationDetails, pageTitle },
  )));
  return section;
}

export function comparisonSection(comparisons, headingTag = "h2", currentName = "") {
  if (!comparisons?.length) return null;
  const section = document.createElement("section");
  section.className = "detail-fact-group reading-width catalog-comparisons";
  const heading = document.createElement(headingTag);
  heading.className = "detail-fact-heading detail-fact-heading--section";
  heading.textContent = "Compare";
  const list = document.createElement("ul");
  list.className = "comparison-entry-list";
  for (const comparison of comparisons) {
    const item = document.createElement("li");
    const link = document.createElement("a");
    link.href = comparison.href;
    link.textContent = comparison.name;
    const description = document.createElement("p");
    description.className = "detail-copy";
    description.textContent = comparison.description;
    item.append(link);
    if (comparison.scope && comparison.scope !== currentName) {
      const scope = document.createElement("p");
      scope.className = "detail-source";
      scope.textContent = `Applies to ${comparison.scope}`;
      item.append(scope);
    }
    item.append(description);
    list.append(item);
  }
  section.append(heading, list);
  return section;
}

// Keep functional comparisons distinct from mechanical rule relations.
export function referenceComparisonGroup(comparison, relations) {
  if (!comparison || !relations) return comparison || relations || null;
  const grid = document.createElement("div");
  grid.className = "rule-comparison-grid reading-width";
  grid.append(comparison, relations);
  return grid;
}

function appendComparisons(container, comparisons, headingTag, currentName) {
  const section = comparisonSection(comparisons, headingTag, currentName);
  if (!section) return;
  const relations = container.querySelector(":scope > .rules-relations");
  const next = relations?.nextSibling || null;
  container.insertBefore(referenceComparisonGroup(section, relations), next);
}

// Split Weapon definitions into page-level sections without changing the
// shared Skill or passive Equipment article renderers.
export function weaponRuleParts(rule) {
  const description = document.createElement("div");
  description.className = "weapon-reference-description";
  const details = document.createElement("article");
  details.className = "weapon-reference-details detail-fact-group reading-width";
  const relations = document.createElement("div");
  relations.className = "weapon-reference-relations detail-fact-group reading-width";
  const sources = document.createElement("section");
  sources.className = "weapon-reference-sources reference-source-group detail-fact-group reading-width";
  const options = {
    includeBadges: true,
    summaryContainer: description,
    relationContainer: relations,
    sourceContainer: sources,
    citationLabel: "",
    headingTag: "h3",
  };
  appendRuleDetails(details, rule, options);
  for (const supplement of rule.supplements || []) {
    const group = document.createElement("div");
    group.className = "rules-supplement detail-fact-group";
    appendRuleDetails(group, supplement, {
      ...options, summaryContainer: group, definitionContainer: group,
    });
    if (group.childElementCount) details.append(group);
  }
  return { description, details, relations, sources };
}

// Skills, States and Equipment share a definition card and keep the fragment
// anchor on the complete reference, including its supporting evidence.
export function skillReferenceArticle(rule, options = {}) {
  return definitionReferenceArticle(rule, "skill", options);
}

export function stateReferenceArticle(rule, options = {}) {
  return definitionReferenceArticle(rule, "state", options);
}

export function equipmentReferenceArticle(rule, options = {}) {
  // Active Equipment retains the established Skill presentation and aliases.
  return definitionReferenceArticle(rule, rule.skill_types?.length || rule.skill_type
    ? "skill" : "equipment", options);
}

function definitionReferenceArticle(rule, domain, {
  titleTag = "h3",
  leadingContent = [],
  headerContent = [],
  beforeRelations = [],
  includeApplicability = true,
  includeLocationDetails = false,
  comparisons = [],
  currentName = rule.name,
  showDefinition = true,
  includeCitations = true,
  sourceHeading = "Sources",
} = {}) {
  const article = document.createElement("article");
  article.className = `rule-definition-entry ${domain}-reference-entry`;
  article.dataset.ruleName = rule.name;
  if (rule.id) article.id = `rule-${rule.id.replaceAll(":", "-")}`;

  const description = document.createElement("div");
  description.className = `reference-description ${domain}-reference-description`;
  const card = document.createElement("div");
  card.className = `surface surface--subtle reference-card rule-definition-card ${domain}-card`;
  const prepared = showDefinition
    ? prepareSkillSourceNotes(rule)
    : { rule: { ...rule, fact_source_issues: [] }, cards: [], general: [] };
  const header = ruleTitlebar(rule, titleTag);
  header.firstElementChild.classList.add("surface-title--reference");
  appendGeneralSourceTags(header, prepared.general);
  card.append(header);

  const sources = document.createElement("section");
  sources.className = `${domain}-reference-sources reference-source-group`;
  const headingTag = titleTag === "h2" ? "h3" : "h4";
  if (showDefinition) article.append(card);
  article.append(...leadingContent);
  appendRuleDetails(article, prepared.rule, {
    includeBadges: false,
    includeApplicability,
    beforeRelations,
    includeLocationDetails,
    includeSourceNotes: false,
    summaryContainer: description,
    definitionContainer: card,
    sourceContainer: sources,
    citationLabel: "",
    includeCitations,
    headingTag,
  });
  // Some source-reviewed Equipment variants have only an authored summary.
  // Show that definition as prose within the standard card, not an empty shell
  // or a fabricated Requirements/Effects classification.
  if (showDefinition && domain === "equipment" && card.childElementCount === 1
    && description.childElementCount) {
    description.classList.add("surface-body", "surface-body--compact");
    card.append(description);
  }
  if (headerContent.length) {
    const footer = document.createElement("footer");
    footer.className = "rule-definition-links";
    if (domain === "skill") footer.classList.add("skill-reference-links");
    footer.append(...headerContent);
    (showDefinition ? card : article).append(footer);
  }
  if (description.childElementCount && !description.parentElement) article.prepend(description);
  appendRuleSupplements(article, rule, {
    includeApplicability, includeLocationDetails, includeCitations, headingTag, skillNotes: prepared.cards,
  });
  appendSkillNoteCards(sources, prepared.cards, headingTag);
  appendComparisons(article, comparisons, headingTag, currentName);
  for (const heading of article.querySelectorAll(
    ":scope > .detail-fact-group > .detail-fact-heading, :scope > .rule-comparison-grid > .detail-fact-group > .detail-fact-heading"
  )) {
    heading.classList.add("detail-fact-heading--section");
  }
  if (sources.childElementCount) {
    const heading = document.createElement(headingTag);
    heading.className = "detail-fact-heading detail-fact-heading--section";
    heading.textContent = sourceHeading;
    sources.prepend(heading);
    article.append(sources);
  }
  return article;
}

export function skillReferenceSection(rules, headingText = "", comparisons = [], currentName = "") {
  const section = document.createElement("section");
  section.className = "detail-group reading-width rules-reference skill-reference";
  if (headingText) {
    const heading = document.createElement("h2");
    heading.className = "detail-heading";
    heading.textContent = headingText;
    section.append(heading);
  }
  const titleTag = headingText ? "h3" : "h2";
  section.append(...rules.map((rule) => skillReferenceArticle(rule, {
    titleTag, comparisons: rules.length === 1 ? comparisons : [], currentName: currentName || rule.name,
  })));
  if (rules.length !== 1) {
    const comparison = comparisonSection(comparisons, headingText ? "h3" : "h2", currentName);
    if (comparison) section.append(comparison);
  }
  return section;
}
