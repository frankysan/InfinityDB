import { getScenario, getScenarios, getSeasonPolicies } from "./api.js";
import { distanceUnit } from "./preferences.js";
import { appendMaintainedText, tagPreview } from "./maintained-text.js";
import { comparisonSection, ruleContextRestrictionParagraphs, rulesCitationNode, rulesReferenceArticle } from "./rules-reference.js";
import { faqRulingsSection, fetchReviewedFaqRulings } from "./faq-rulings.js";
import { readShareState, writeShareState } from "./share-state.js";
import { collectionLoadMessage, createPanelSwitcher } from "./view-components.js";

const byId = (id) => document.getElementById(id);
const elements = {
  name: byId("scenario-name"),
  description: byId("scenario-description"),
  config: byId("scenario-config"),
  points: byId("scenario-army-points"),
  state: byId("scenario-state"),
  status: byId("scenario-status"),
  error: byId("scenario-error"),
  errorMessage: byId("scenario-error-message"),
  choice: byId("scenario-choice"),
  content: byId("scenario-content"),
};
const DEFAULT_ARMY_POINTS = 300;
const pageController = new AbortController();
const summaryController = new AbortController();
let detailController = null;
let summary = null;
let selectedMainObjectiveSet = "";
const slug = decodeURIComponent(window.location.pathname.split("/").filter(Boolean).at(-1) || "");
const initialShare = readShareState("scenario");
const selectedPublication = {
  collection: initialShare.params.get("collection") || "",
  revision: initialShare.params.get("revision") || "",
};
const show = createPanelSwitcher({
  container: elements.state,
  loading: elements.status,
  panels: [elements.status, elements.error, elements.choice, elements.content],
});

function selectedArmyPointsFromUrl() {
  const { params, source } = readShareState("scenario");
  const raw = params.get("army_points");
  if (!raw || !/^\d+$/.test(raw)) return { points: null, source };
  return { points: Number(raw), source };
}

function setSelectedArmyPoints(value, { replace = true } = {}) {
  writeShareState(
    "scenario",
    {
      ...(value ? { army_points: String(value) } : {}),
      ...(selectedPublication.collection ? { collection: selectedPublication.collection } : {}),
      // Public share URLs select only the season. Historical revisions are not exposed.
    },
    { replace },
  );
}

function updateDocumentIdentity(item) {
  elements.name.replaceChildren(document.createTextNode(item.name), Object.assign(document.createElement("span"), { textContent: "." }));
  elements.description.replaceChildren();
  if (item.publication?.collection_id && item.publication.collection_id !== "n5-core") {
    const edition = document.createElement("strong");
    edition.textContent = `${item.publication.collection_title} · v${item.publication.revision}`;
    elements.description.append(edition, " — ");
  }
  appendMaintainedText(elements.description, item.description_tokens, item.description);
  document.title = `${item.name} · Scenarios · InfinityDB`;
}

function populatePoints(item) {
  for (const points of item.supported_army_points || []) {
    const option = document.createElement("option");
    option.value = String(points);
    option.textContent = `${points} Army Points`;
    elements.points.append(option);
  }
  elements.config.hidden = false;
}

function section(title, ...children) {
  const wrapper = document.createElement("section");
  wrapper.className = "detail-group reading-width scenario-section";
  const heading = document.createElement("h2");
  heading.className = "detail-heading";
  heading.textContent = title;
  wrapper.append(heading, ...children);
  return wrapper;
}

function fact(label, value) {
  const item = document.createElement("div");
  item.className = "fact-row scenario-fact";
  const term = document.createElement("dt");
  term.textContent = label;
  const detail = document.createElement("dd");
  detail.textContent = value;
  item.append(term, detail);
  return item;
}

// Match the shared Infinity rules distance convention, not physical marker mm.
function scenarioDistance(inches) {
  const value = distanceUnit() === "cm" ? Number((inches * 2.5).toFixed(2)) : inches;
  return distanceUnit() === "cm" ? `${value} cm` : `${value}″`;
}

function refreshScenarioDistances() {
  const table = elements.content.querySelector(".scenario-table-size");
  if (table) {
    const width = Number(table.dataset.widthInches);
    const height = Number(table.dataset.heightInches);
    table.textContent = `${scenarioDistance(width)} × ${scenarioDistance(height)}`;
  }
  for (const li of elements.content.querySelectorAll("[data-resilience-size]")) {
    const size = JSON.parse(li.dataset.resilienceSize);
    li.textContent = `${size.armyPoints} Army Points / ${size.swc} SWC: ${scenarioDistance(size.tableWidthIn)} × ${scenarioDistance(size.tableHeightIn)}; Deployment Zone depth ${scenarioDistance(size.deploymentDepthIn)}.`;
  }
  for (const value of elements.content.querySelectorAll("[data-profile-movement]")) {
    const movement = JSON.parse(value.dataset.profileMovement);
    const unit = distanceUnit();
    value.textContent = `${movement[unit === "cm" ? "cm" : "in"].join("-")}${unit === "cm" ? " cm" : "″"}`;
  }
  const image = elements.content.querySelector("img.scenario-map");
  if (!image) return;
  const url = new URL(image.src);
  url.searchParams.set("distance_unit", distanceUnit());
  url.searchParams.set("theme", document.documentElement.dataset.theme === "dark" ? "dark" : "light");
  const palette = document.documentElement.dataset.themePalette;
  if (palette && palette !== "infinitydb") url.searchParams.set("palette", palette);
  else url.searchParams.delete("palette");
  if (image.src !== url.href) image.src = url.href;
}

function setupCard(item) {
  const card = document.createElement("section");
  card.className = "surface surface--clipped scenario-setup-card";
  if (item.setup?.fixed_setup) card.classList.add("scenario-setup-card--fixed");
  const heading = document.createElement("h3");
  heading.className = "surface-titlebar surface-titlebar--subtle surface-titlebar--ruled";
  heading.textContent = "Forces and table";
  const facts = document.createElement("dl");
  facts.className = "fact-list fact-list--technical fact-list--compact scenario-facts";
  facts.classList.add("fact-list--wrap-label");
  const gameSize = item.setup?.game_size || {};
  const geometry = item.placement?.geometry || {};
  const table = geometry.table || {};
  const tableFact = fact("Table", "—");
  const swcFact = fact("SWC", String(gameSize.swc ?? "—"));
  card.append(heading, facts);
  const swcIssue = (item.source_issues || []).find(
    (issue) => issue.status === "needs-verification"
      && issue.gameSizeField === "swc"
      && (issue.armyPoints || []).includes(item.selected_army_points),
  );
  if (swcIssue) {
    swcFact.classList.add("scenario-fact--source-conflict");
    const link = document.createElement("a");
    link.className = "scenario-swc-source-conflict";
    link.href = `#scenario-source-issue-${swcIssue.id}`;
    link.textContent = "Official sources disagree — see source note";
    const note = document.createElement("p");
    note.className = "surface-note surface-note--after scenario-setup-note";
    note.append(link);
    card.append(note);
  }
  if (item.setup?.fixed_setup) {
    facts.append(tableFact);
    for (const deployment of item.setup.fixed_setup.deployments) {
      const side = item.setup.sides.find((entry) => entry.id === deployment.sideId);
      if (deployment.combinedSwcCap != null) {
        facts.append(fact(`${side.name} · combined SWC`, String(deployment.combinedSwcCap)));
      }
      const note = document.createElement("p");
      note.className = "surface-note surface-note--after scenario-setup-note";
      const label = document.createElement("strong");
      label.textContent = `${side.name}: `;
      note.append(label);
      appendMaintainedText(note, deployment.description_tokens, deployment.description);
      card.append(note);
    }
  } else {
    facts.append(
      fact("Army Points", String(item.selected_army_points)),
      swcFact,
      tableFact,
    );
  }
  if (gameSize.minimumVictoryPoints != null) {
    facts.append(fact("Minimum Victory Points", String(gameSize.minimumVictoryPoints)));
  }
  const requirements = item.setup?.play_requirements;
  if (requirements) {
    const countLabel = (count) => count === 0 ? "Not used" : String(count);
    const shared = requirements.sharedClassifiedObjectivesPerRound;
    const fixedShared = requirements.sharedClassifiedObjectives;
    const sharedPool = requirements.sharedClassifiedObjectivesPool;
    const personalLabel = fixedShared || sharedPool
      ? "Personal Classified Objectives"
      : "Classified Objectives";
    facts.append(fact(personalLabel, countLabel(requirements.classifiedObjectives)));
    if (shared) facts.append(fact("Shared per round", String(shared)));
    if (fixedShared) facts.append(fact("Shared Main Classified Objectives", String(fixedShared)));
    if (sharedPool) facts.append(fact("Shared Current Mission Objectives", String(sharedPool)));
    facts.append(
      fact("Tactical Objectives", countLabel(requirements.tacticalObjectives)),
      fact("HVTs", countLabel(requirements.hvts)),
    );
    const note = document.createElement("p");
    note.className = "surface-note surface-note--after scenario-setup-note";
    if (sharedPool) {
      note.textContent = "The shared pool is replenished during play; it is not a limit on completed objectives. Other counts are per player.";
    } else if (fixedShared) {
      note.textContent = "Main Classified Objectives are shared by both players. Other counts are per player.";
    } else {
      note.textContent = shared
        ? "Counts are per player unless marked shared. Shared counts are the starting amount per round."
        : "Objective and HVT counts are per player.";
    }
    card.append(note);
  }
  const event = item.setup?.event_context;
  if (event) {
    if (event.tacticalSupportOptions != null) {
      const support = event.tacticalSupportOptions;
      const row = fact("Tactical Support Options per player", support === 0 ? "Not used" : String(support));
      if (support > 0 && item.tactical_support) {
        const link = document.createElement("a");
        link.href = "#scenario-tactical-support";
        link.textContent = String(support);
        row.querySelector("dd").replaceChildren(link);
      }
      facts.append(row);
    }
    const suitability = event.reinforcements;
    const labels = {
      suitable: "Suitable", "not-suitable": "Not suitable", "not-declared": "Not stated",
    };
    if (suitability.en === suitability.es) {
      facts.append(fact("Reinforcements", labels[suitability.en]));
    } else {
      facts.append(fact("Reinforcements", "Source discrepancy"));
      const note = document.createElement("p");
      note.className = "surface-note surface-note--after scenario-setup-note";
      note.textContent = `Reinforcements: English — ${labels[suitability.en]}; Spanish — ${labels[suitability.es]}.`;
      card.append(note);
    }
  }
  // Table dimensions are derived from canonical inches, not marker footprint metadata.
  const tableValue = tableFact.querySelector("dd");
  if (tableValue && Number.isFinite(table.width) && Number.isFinite(table.height)) {
    tableValue.className = "scenario-table-size";
    tableValue.dataset.widthInches = String(table.width);
    tableValue.dataset.heightInches = String(table.height);
    tableValue.textContent = `${scenarioDistance(table.width)} × ${scenarioDistance(table.height)}`;
  }
  return card;
}

function mapCard(item) {
  const figure = document.createElement("figure");
  figure.className = "surface surface--clipped scenario-map-card";
  const heading = document.createElement("figcaption");
  heading.className = "surface-titlebar surface-titlebar--subtle surface-titlebar--ruled";
  heading.textContent = "Deployment and scenario map";
  const image = document.createElement("img");
  image.className = "scenario-map";
  image.alt = item.selected_army_points == null
    ? `${item.name} deployment and scenario map`
    : `${item.name} deployment and scenario map for ${item.selected_army_points} Army Points`;
  const params = new URLSearchParams({
    distance_unit: distanceUnit(),
    theme: document.documentElement.dataset.theme === "dark" ? "dark" : "light",
  });
  if (item.selected_army_points != null) params.set("army_points", String(item.selected_army_points));
  const palette = document.documentElement.dataset.themePalette;
  if (palette && palette !== "infinitydb") params.set("palette", palette);
  if (selectedPublication.collection) params.set("collection", selectedPublication.collection);
  if (selectedPublication.revision) params.set("revision", selectedPublication.revision);
  image.src = `/api/scenarios/${encodeURIComponent(item.slug)}/map.svg?${params}`;
  figure.append(heading, image);
  if (item.setup?.fixed_setup) {
    const note = document.createElement("p");
    note.className = "surface-note surface-note--after scenario-map-placement-note";
    note.textContent = "Only the Slasher's starting position is fixed. Place the Extraction Zone, antennas and Spec-Boxes according to the scenario rules and source notes.";
    figure.append(note);
  }
  // The current ITS influence circles represent fixed Circular Template areas.
  // Player-placed templates have no map footprint and state their size in the rules.
  const template = item.placement?.circular_template;
  if (template) {
    const note = document.createElement("p");
    note.className = "surface-note surface-note--after scenario-map-placement-note";
    const reference = document.createElement("a");
    reference.href = "/rules/template-weapons-and-equipment";
    reference.textContent = "Circular Template";
    note.append(reference, ` areas: ${template.diameter_cm} cm / ${template.diameter_inches}″ in diameter, drawn to scale.`);
    figure.append(note);
  }
  if (["critical-intervention", "last-launch"].includes(item.slug)) {
    const note = document.createElement("p");
    note.className = "surface-note surface-note--after scenario-map-placement-note";
    note.textContent = "The central room has a Wide Gate on each side. Gate widths are schematic.";
    figure.append(note);
  }
  if (item.slug === "domination" && item.publication?.collection_id === "n5-core") {
    const note = document.createElement("p");
    note.className = "surface-note surface-note--after scenario-map-placement-note";
    note.append("Dashed measurements locate each Console center from the nearest table edges. Shaded Quadrants are scoring areas, not marker footprints.");
    const citation = (item.citations || []).find((entry) => entry.page === 152);
    if (citation) {
      note.append(" · ");
      note.append(rulesCitationNode(citation));
    }
    figure.append(note);
  }
  return figure;
}

function markerCard(item) {
  const markers = item.placement?.marker_dimensions || [];
  if (!markers.length) return null;
  const card = document.createElement("section");
  card.className = "surface surface--clipped scenario-marker-dimensions";
  const dimensions = document.createElement("div");
  dimensions.className = "surface-body surface-body--compact";
  const title = document.createElement("h3");
  title.className = "surface-titlebar surface-titlebar--subtle surface-titlebar--ruled";
  const schematic = markers.some((marker) => marker.diameter_mm == null);
  title.textContent = schematic ? "Objective markers" : "Physical marker sizes";
  const list = document.createElement("ul");
  list.className = "detail-list";
  for (const marker of markers) {
    const row = document.createElement("li");
    row.textContent = marker.diameter_mm == null
      ? `${marker.count} × ${marker.name} — ${marker.size_status === "source-conflict"
        ? "conflicting physical sizes in official sources" : "physical size not specified"}`
      : `${marker.count} × ${marker.name} — ${marker.diameter_mm} mm ${marker.size_status === "token-or-model"
        ? "token diameter (S2 Model alternative)"
        : marker.size_status === "token-or-civilian-model"
          ? "token diameter (Civilian Model alternative)" : "diameter"}`;
    list.append(row);
  }
  const note = document.createElement("p");
  note.className = "detail-source";
  const measured = markers.find((marker) => marker.diameter_mm != null);
  if (measured?.citation) {
    note.append("Token diameters, not scoring area sizes · ");
    note.append(rulesCitationNode(measured.citation));
  }
  if (schematic) {
    note.append(" Markers with an unspecified or disputed diameter show placement only. See the mission rules and source notes.");
  }
  dimensions.append(list, note);
  card.append(title, dimensions);
  return card;
}

const metricLabels = {
  "enemy-army-points-killed": "enemy Army Points killed",
  "surviving-victory-points": "surviving Victory Points",
  "surviving-specialist-troops": "surviving Specialist Troops",
  "enemy-specialist-troops-killed": "enemy Specialist Troops killed",
  "enemy-lieutenants-killed": "enemy Lieutenants killed",
};

function conditionNode(condition) {
  const node = document.createElement("span");
  const kind = condition?.kind;
  if (kind === "reviewed-prose") {
    appendMaintainedText(node, condition.text_tokens, condition.text);
    return node;
  }
  if (kind === "numeric-range") {
    const metric = metricLabels[condition.metric] || condition.metric;
    const range = condition.maximum == null
      ? `${condition.minimum}+`
      : `${condition.minimum}–${condition.maximum}`;
    node.textContent = `${range} ${metric}`;
    return node;
  }
  if (kind === "dominated-region-comparison") {
    const regions = condition.elementIds || [];
    if (regions.length === 1 && regions[0].startsWith("sector-")) {
      node.textContent = "Dominate this Sector";
    } else {
      const label = regions.every((id) => id.startsWith("quadrant-"))
        ? "Quadrants" : "scoring regions";
      node.textContent = condition.comparison === "greater"
        ? `Dominate more ${label} than the opponent`
        : `Dominate the same number of ${label} as the opponent${condition.minimum ? ` (at least ${condition.minimum})` : ""}`;
    }
    return node;
  }
  if (kind === "element-status-any") {
    const ids = condition.elementIds || [];
    node.textContent = ids.every((id) => id.startsWith("console-"))
      ? "Control at least one Console"
      : ids.length === 1 && ids[0] === "tracking-beacon"
        ? "Control the Tracking Beacon"
        : `Control at least one of ${ids.length} scenario elements`;
    return node;
  }
  if (kind === "element-status-count") {
    const count = condition.elementIds?.length || 0;
    node.textContent = `For each ${condition.status} scenario element${count ? `, up to ${count}` : ""}`;
    return node;
  }
  if (kind === "element-status-comparison") {
    if (condition.status === "activated"
      && (condition.elementIds || []).every((id) => id.startsWith("console-"))) {
      node.textContent = "Have more Activated Consoles than the opponent";
      return node;
    }
    node.textContent = condition.comparison === "all"
      ? `Control all ${condition.elementIds?.length || ""} scenario elements`.replace("  ", " ")
      : `Control more ${condition.status} scenario elements than the opponent`;
    return node;
  }
  if (kind === "metric-comparison") {
    node.textContent = `Have more ${metricLabels[condition.metric] || condition.metric} than the opponent`;
    return node;
  }
  node.textContent = "Meet the objective condition";
  return node;
}

const objectiveTimingLabels = {
  immediate: "Scored immediately",
  "end-of-round": "End of each Game Round",
  "end-of-game": "End of game",
};

function objectiveCard(objective, sharedTiming = null) {
  const card = document.createElement("article");
  card.className = "surface surface--subtle surface--clipped reference-card scenario-objective";
  const header = document.createElement("header");
  header.className = "surface-titlebar surface-titlebar--ruled rules-card-titlebar";
  const title = document.createElement("h3");
  appendMaintainedText(title, objective.name_tokens, objective.name);
  const cap = document.createElement("span");
  cap.className = "detail-badge";
  const awards = objective.awards || [];
  const singleAward = objective.aggregation === "exclusive"
    && objective.timing !== "end-of-round"
    && awards.length === 1 && awards[0].objectivePoints === objective.maximumPoints;
  cap.textContent = `${objective.maximumPoints} OP${singleAward ? "" : " max"}`;
  header.append(title, cap);
  const timing = document.createElement("p");
  timing.className = "detail-source scenario-objective-timing";
  const timingParts = [];
  if (objective.timing !== sharedTiming) {
    timingParts.push(objectiveTimingLabels[objective.timing]);
  }
  if (objective.maximumPointsPerRound != null) {
    timingParts.push(`${objective.maximumPointsPerRound} OP max per round`);
  }
  timing.textContent = timingParts.join(" · ");
  const list = document.createElement("ul");
  list.className = "scenario-awards detail-list";
  for (const award of awards) {
    const row = document.createElement("li");
    if (!singleAward) {
      const points = document.createElement("strong");
      points.textContent = `${award.objectivePoints} OP`;
      row.append(points, document.createTextNode(" — "));
    }
    row.append(conditionNode(award.condition));
    list.append(row);
  }
  const body = document.createElement("div");
  body.className = "surface-body surface-body--compact";
  if (timingParts.length) body.append(timing);
  body.append(list);
  card.append(header, body);
  return card;
}

function appendObjectiveGrid(container, objectives) {
  const commonTiming = objectives.length > 1
    && objectives.every((objective) => objective.timing === objectives[0].timing)
    ? objectives[0].timing : null;
  if (commonTiming) {
    const note = document.createElement("p");
    note.className = "detail-copy";
    note.textContent = commonTiming === "immediate"
      ? "Scored immediately." : `Scoring: ${objectiveTimingLabels[commonTiming]}.`;
    container.append(note);
  }
  const grid = document.createElement("div");
  grid.className = "card-grid scenario-objective-grid";
  grid.append(...objectives.map((objective) => objectiveCard(objective, commonTiming)));
  container.append(grid);
}

function objectivesSection(item) {
  const objectives = item.objectives || [];
  const selection = item.objective_selection;
  if (!objectives.length && !selection) return null;
  const wrapper = section("Objectives");
  wrapper.classList.replace("reading-width", "catalog-width");
  if (!selection) {
    appendObjectiveGrid(wrapper, objectives);
    return wrapper;
  }
  const explanation = document.createElement("p");
  explanation.className = "detail-copy";
  explanation.textContent = "Each player chooses a different Main Objective. "
    + "The player who chose Deployment selects first, when choosing Deployment; "
    + "the opponent then chooses one of the remaining sets. "
    + "Secondary and Classified Objectives apply regardless of the selected set.";
  wrapper.append(explanation);

  const label = document.createElement("label");
  label.className = "field scenario-objective-choice";
  label.textContent = "View Main Objective ";
  const select = document.createElement("select");
  select.id = "scenario-main-objective-set";
  const all = document.createElement("option");
  all.value = "";
  all.textContent = "Compare all three sets";
  select.append(all);
  for (const group of selection.sets) {
    const option = document.createElement("option");
    option.value = group.id;
    option.textContent = group.name;
    select.append(option);
  }
  select.value = selection.sets.some((group) => group.id === selectedMainObjectiveSet)
    ? selectedMainObjectiveSet : "";
  label.append(select);
  wrapper.append(label);

  const byId = new Map(objectives.map((objective) => [objective.id, objective]));
  const selectedIds = new Set(selection.sets.flatMap((group) => group.objectiveIds));
  const mainGroups = document.createElement("div");
  mainGroups.className = "section-stack scenario-objective-sets";
  for (const group of selection.sets) {
    const region = document.createElement("section");
    region.className = "detail-group catalog-width scenario-objective-set";
    region.dataset.objectiveSet = group.id;
    const heading = document.createElement("h3");
    heading.className = "detail-fact-heading";
    heading.textContent = group.name;
    region.append(heading);
    appendObjectiveGrid(region, group.objectiveIds.map((id) => byId.get(id)));
    mainGroups.append(region);
  }
  const updateGroups = () => {
    selectedMainObjectiveSet = select.value;
    for (const region of mainGroups.children) {
      region.hidden = !!select.value && region.dataset.objectiveSet !== select.value;
    }
  };
  select.addEventListener("change", updateGroups);
  updateGroups();
  wrapper.append(mainGroups);

  const other = objectives.filter((objective) => !selectedIds.has(objective.id));
  if (other.length) {
    const heading = document.createElement("h3");
    heading.className = "detail-fact-heading";
    heading.textContent = "Secondary and Classified Objectives";
    wrapper.append(heading);
    appendObjectiveGrid(wrapper, other);
  }
  return wrapper;
}

function inlineScenarioRuleArticle(inclusion) {
  const article = document.createElement("article");
  article.className = "detail-group scenario-inline-rule";
  const heading = document.createElement("h3");
  heading.className = "detail-fact-heading";
  appendMaintainedText(heading, inclusion.name_tokens, inclusion.name);
  article.append(heading);
  for (const [index, paragraph] of (inclusion.paragraphs || []).entries()) {
    const text = document.createElement("p");
    text.className = "detail-copy";
    text.setAttribute("data-provenance", "maintained-rule");
    appendMaintainedText(text, inclusion.paragraph_tokens?.[index], paragraph);
    article.append(text);
  }
  return article;
}

function scenarioRuleArticle(rule, standardSpecialists = false) {
  if (standardSpecialists && rule.id === "rule:specialist-troops:standard") {
    const link = document.createElement("a");
    link.href = "/rules/specialist-troops-standard";
    link.textContent = "standard set of Specialist Troops";
    const text = document.createElement("p");
    text.className = "detail-copy";
    text.append("This scenario uses the ", link, ".");
    const compact = { id: rule.id, name: rule.name, kind: rule.kind };
    return rulesReferenceArticle(compact, {
      presentation: "prose", includeApplicability: false, includeCitations: false,
      leadingContent: [text, ...ruleContextRestrictionParagraphs(rule)],
    });
  }
  const specific = ["skill", "equipment", "weapon", "profile"].includes(rule.kind);
  return rulesReferenceArticle(rule, {
    presentation: specific ? "card" : "prose", includeApplicability: false,
  });
}

function scenarioSkillArticle(skill) {
  const detailsLink = document.createElement("a");
  detailsLink.href = `/skills/${encodeURIComponent(skill.id.replace(/^skill:/, ""))}`;
  detailsLink.textContent = "Skill details";
  return rulesReferenceArticle(skill, {
    includeApplicability: false, includeCitations: false, headerContent: [detailsLink],
  });
}

function rulesSections(item) {
  const rules = [];
  const skills = [];
  const appendRule = (rule, standardSpecialists = false) => {
    if (rule.kind === "skill") skills.push(scenarioSkillArticle(rule));
    else rules.push(scenarioRuleArticle(rule, standardSpecialists));
  };
  for (const inclusion of item.special_rules || []) {
    if (inclusion.rule) appendRule(inclusion.rule, inclusion.standard_specialists);
    else if (inclusion.skill) skills.push(scenarioSkillArticle(inclusion.skill));
    else rules.push(inlineScenarioRuleArticle(inclusion));
  }
  for (const skill of item.skills || []) appendRule(skill);
  return [[rules, "Scenario rules", "scenario-rules"],
    [skills, "Scenario Skills", "scenario-skills"]].flatMap(([entries, title, className]) => {
    if (!entries.length) return [];
    const group = document.createElement("div");
    group.className = `${className} rules-card-stack`;
    group.append(...entries);
    return [section(title, group)];
  });
}

function endConditionText(entry) {
  const condition = entry.condition || {};
  if (condition.kind === "round-limit") return `The scenario ends after Game Round ${condition.rounds}.`;
  if (condition.text) return condition.text;
  return "Scenario end condition.";
}

function endSection(item) {
  const list = document.createElement("ul");
  list.className = "scenario-end-list detail-list";
  for (const entry of item.end_conditions || []) {
    const row = document.createElement("li");
    if (entry.condition?.text) appendMaintainedText(row, entry.condition.text_tokens, entry.condition.text);
    else row.textContent = endConditionText(entry);
    list.append(row);
  }
  const panel = document.createElement("div");
  panel.className = "surface surface--subtle surface-body surface-body--compact";
  panel.append(list);
  return section("End of the scenario", panel);
}

function issuesSection(item) {
  if (!(item.source_issues || []).length) return null;
  const cards = item.source_issues.map((issue) => {
    const card = document.createElement("article");
    card.className = "surface surface--subtle surface--clipped surface-body surface-body--compact scenario-source-issue";
    card.id = `scenario-source-issue-${issue.id}`;
    const heading = document.createElement("div");
    heading.className = "surface-titlebar scenario-source-issue-heading";
    const title = document.createElement("h3");
    const reviewed = issue.status === "reviewed-resolution";
    card.setAttribute("data-provenance", reviewed ? "reviewed-interpretation" : "source-uncertainty");
    title.className = "surface-title";
    title.textContent = reviewed ? "Reviewed interpretation" : "Needs verification";
    const badge = document.createElement("span");
    badge.className = "detail-badge rule-tag rule-tag--provenance";
    badge.textContent = reviewed ? "reviewed" : "uncertain";
    heading.append(title, tagPreview(badge, "Source status", null, reviewed
      ? "An InfinityDB-reviewed interpretation of the cited publications."
      : "The cited source information still requires verification."));
    const copy = document.createElement("p");
    copy.className = "detail-copy";
    appendMaintainedText(copy, issue.description_tokens, issue.description);
    card.append(heading, copy);
    return card;
  });
  return section("Source notes", ...cards);
}

function sourcesSection(item) {
  if (!(item.citations || []).length) return null;
  const citations = document.createElement("p");
  citations.className = "scenario-citations detail-source rules-source-citations";
  for (const [index, citation] of item.citations.entries()) {
    if (index) citations.append(" · ");
    citations.append(rulesCitationNode(citation));
  }
  return section("Sources", citations);
}

function provenanceSection(item) {
  const publication = item.publication || {};
  const card = document.createElement("section");
  card.className = "surface surface--subtle surface--clipped scenario-provenance developer-only";
  const heading = document.createElement("h3");
  heading.className = "surface-titlebar surface-titlebar--subtle surface-titlebar--ruled";
  heading.textContent = "Publication";
  const facts = document.createElement("dl");
  facts.className = "fact-list fact-list--technical scenario-facts";
  facts.append(
    fact("Collection", publication.collection_title || publication.collection_id || "—"),
    fact("Revision", publication.revision || "—"),
    fact("Source", publication.source_title || publication.source_collection_id || "—"),
    fact("Content SHA-256", publication.content_sha256 || "—"),
  );
  card.append(heading, facts);
  const wrapper = section("Developer details", card);
  wrapper.classList.add("developer-only");
  return wrapper;
}

function tacticalSupportSection(item) {
  const support = item.tactical_support;
  if (!support) return null;
  const card = document.createElement("article");
  card.id = "scenario-tactical-support";
  card.className = "surface surface--subtle surface--clipped";
  const title = document.createElement("h3");
  title.className = "surface-titlebar surface-titlebar--subtle";
  title.textContent = support.name;
  const body = document.createElement("div");
  body.className = "surface-body surface-body--compact";
  for (const paragraph of [...support.effects, ...support.restrictions]) {
    const text = document.createElement("p");
    text.className = "detail-copy";
    text.textContent = paragraph;
    body.append(text);
  }
  const list = document.createElement("ul");
  list.className = "detail-list";
  for (const option of support.options) {
    const entry = document.createElement("li");
    const label = document.createElement("strong");
    label.textContent = option.name + ": ";
    entry.append(label, option.effect, " — ", option.timing);
    list.append(entry);
  }
  body.append(list);
  for (const note of support.sourceNotes) {
    const text = document.createElement("p");
    text.className = "rules-source-note";
    const label = document.createElement("strong");
    label.className = "rules-provenance-label";
    label.textContent = "Source context: ";
    text.append(label, note);
    body.append(text);
  }
  const sources = document.createElement("p");
  sources.className = "detail-source";
  sources.append("Sources: ");
  for (const [index, citation] of support.citations.entries()) {
    if (index) sources.append(" · ");
    sources.append(rulesCitationNode(citation));
  }
  body.append(sources);
  card.append(title, body);
  return section("Tactical Support", card);
}

function seasonPolicyDetails(policy, publication) {
  const details = document.createElement("div");
  details.className = "detail-group";
  const title = document.createElement("h4");
  title.className = "detail-fact-heading";
  title.textContent = policy.title;
  const effect = document.createElement("p");
  effect.className = "detail-copy";
  effect.textContent = policy.effect.text;
  const target = document.createElement("p");
  target.className = "detail-copy";
  const destination = policy.target.recordId.startsWith("skill:") ? "skills" : "rules";
  const link = document.createElement("a");
  link.href = `/${destination}/${encodeURIComponent(policy.target.recordId.split(":")[1])}`;
  link.textContent = policy.target.name;
  target.append("Applies to: ", link);
  const source = document.createElement("p");
  source.className = "detail-source";
  source.append("Sources: ");
  for (const [index, citation] of (policy.citations || []).entries()) {
    if (index) source.append("; ");
    const label = `${citation.sourceTitle || publication.collection_title}`
      + `, p. ${citation.page} (${citation.section})`;
    if (!citation.sourceUrl) {
      source.append(label);
      continue;
    }
    const link = document.createElement("a");
    link.href = citation.sourceUrl;
    link.target = "_blank";
    link.rel = "noopener noreferrer";
    link.textContent = label;
    source.append(link);
  }
  details.append(title, effect, target, source);
  return details;
}

function seasonContextLabel(context) {
  if (context === "season") return "General season rules";
  if (context === "official-tournament") return "Official tournament rules";
  if (context === "team-ops-extra") return "TEAM-OPS Extra";
  if (context === "spec-ops-extra") return "Spec-Ops Extra";
  return context.replaceAll("-", " ").replace(/\b\w/g, (letter) => letter.toUpperCase());
}

function seasonContextGroup(context, container) {
  const panel = document.createElement(context === "season" ? "section" : "details");
  panel.dataset.seasonContext = context;
  const body = document.createElement("div");
  body.className = "rules-card-stack";
  if (context === "season") {
    panel.className = "detail-group";
    const heading = document.createElement("h3");
    heading.className = "detail-heading";
    heading.textContent = seasonContextLabel(context);
    panel.append(heading);
  } else {
    panel.className = "surface surface--subtle surface--clipped";
    const summary = document.createElement("summary");
    summary.className = "disclosure-toggle disclosure-toggle--panel disclosure-toggle--ruled";
    const heading = document.createElement("h3");
    heading.className = "disclosure-title surface-title";
    heading.textContent = seasonContextLabel(context);
    summary.append(heading);
    panel.append(summary);
    body.classList.add("surface-body");
  }
  panel.append(body);
  container.append(panel);
  return body;
}

async function loadSeasonPolicies(publication, { signal }, container, groups) {
  const { collection_id: season, revision } = publication;
  try {
    const { contexts = [] } = await getSeasonPolicies(season, revision, "", signal);
    if (signal.aborted) return;
    const results = await Promise.all(contexts.map(async (context) => {
      try {
        const { items = [] } = await getSeasonPolicies(season, revision, context, signal);
        return { context, items };
      } catch (error) {
        if (!signal.aborted) console.error("Could not load ITS play-context rules", error);
        return { context, items: [], failed: true };
      }
    }));
    if (signal.aborted) return;
    for (const { context, items, failed } of results) {
      if (!items.length && !failed) continue;
      if (!groups.has(context)) groups.set(context, seasonContextGroup(context, container));
      const body = groups.get(context);
      if (failed) {
        const message = document.createElement("p");
        message.className = "detail-copy";
        message.textContent = "Additional rules for this context could not be loaded.";
        body.append(message);
      } else {
        const policies = document.createElement("section");
        policies.className = "detail-group";
        const heading = document.createElement("h3");
        heading.className = "detail-fact-heading";
        heading.textContent = "Contextual policies";
        policies.append(heading, ...items.map((policy) => seasonPolicyDetails(policy, publication)));
        body.append(policies);
      }
    }
    if (!groups.size) {
      const message = document.createElement("p");
      message.className = "detail-copy";
      message.textContent = "No additional season rules or Extras are currently cataloged for this revision.";
      container.append(message);
    }
  } catch (error) {
    if (signal.aborted) return;
    const message = document.createElement("p");
    message.className = "detail-copy";
    message.textContent = "ITS tournament and Extra policies could not be loaded.";
    container.append(message);
    console.error("Could not list ITS play contexts", error);
  }
}

function resilienceReferenceDetails(rule) {
  if (rule.id !== "rule:resilience-operations") return [];
  const facts = rule.facts;
  const groups = [];
  function group(title, entries) {
    const node = document.createElement("div");
    node.className = "detail-fact-group";
    const heading = document.createElement("h4");
    heading.className = "detail-fact-heading";
    heading.textContent = title;
    const list = document.createElement("ul");
    list.className = "detail-list";
    for (const entry of entries) {
      const li = document.createElement("li");
      li.textContent = entry;
      list.append(li);
    }
    node.append(heading, list);
    groups.push(node);
  }
  const objectives = facts.tacticalObjectives;
  group("Tactical Objective scoring", [
    `Each card awards at most ${objectives.maxPointsPerCard} Objective Points, once per game.`,
    `A card counts as completed with at least ${objectives.completionMinimum} Objective Point.`,
    `Award ${objectives.moreCompletedBonus} extra Objective Point for completing more cards than the opponent.`,
  ]);
  const sizes = facts.gameSizes.map((size) => (
    `${size.armyPoints} Army Points / ${size.swc} SWC: ${scenarioDistance(size.tableWidthIn)} × ${scenarioDistance(size.tableHeightIn)}; Deployment Zone depth ${scenarioDistance(size.deploymentDepthIn)}.`
  ));
  group("Game sizes", sizes);
  const sizeList = groups.at(-1).querySelector("ul");
  for (const [index, size] of facts.gameSizes.entries()) {
    const li = sizeList.children[index];
    li.dataset.resilienceSize = JSON.stringify(size);
  }
  const names = {
    beacons: "Beacons", hvts: "HVTs", beepers: "Beepers",
    objectives: "Objectives", "f13-defensive-turrets": "F-13 Defensive Turrets",
  };
  for (const element of facts.tacticalElements) {
    group(names[element.id] || element.id, [
      element.quantity, element.placement, ...element.rules,
    ]);
  }
  group("Resilience Operations glossary", facts.glossary.map(
    (entry) => `${entry.id.replaceAll("-", " ")}: ${entry.text}`,
  ));
  return groups;
}

function seasonRulesSection(item, controller) {
  const publication = item.publication;
  if (!publication?.collection_id?.startsWith("its-")) return null;
  const disclosure = document.createElement("details");
  disclosure.id = "scenario-season-rules";
  disclosure.className = "surface surface--subtle surface--clipped reading-width scenario-section season-rules";
  const summary = document.createElement("summary");
  summary.className = "disclosure-toggle disclosure-toggle--panel disclosure-toggle--ruled";
  const title = document.createElement("h2");
  title.className = "disclosure-title surface-title";
  title.textContent = "Season Rules";
  summary.append(title);
  disclosure.append(summary);
  const body = document.createElement("div");
  body.className = "surface-body rules-card-stack";
  const note = document.createElement("p");
  note.className = "detail-copy";
  note.textContent = "Tournament rules and optional Extras apply only in their respective play contexts.";
  body.append(note);
  const contexts = new Map();
  for (const rule of item.season_rules || []) {
    const context = rule.facts.applicability.context;
    if (!contexts.has(context)) contexts.set(context, []);
    contexts.get(context).push(rule);
  }
  const contextOrder = ["season", "official-tournament"];
  const orderedContexts = [...contexts].sort(([a], [b]) => (
    (contextOrder.includes(a) ? contextOrder.indexOf(a) : contextOrder.length)
    - (contextOrder.includes(b) ? contextOrder.indexOf(b) : contextOrder.length)
  ));
  const groups = new Map();
  for (const [context, rules] of orderedContexts) {
    const group = seasonContextGroup(context, body);
    groups.set(context, group);
    group.append(...rules.map((rule) => rulesReferenceArticle(rule, {
      presentation: rule.kind === "rule" ? "prose" : "card",
      includeApplicability: false,
      beforeRelations: resilienceReferenceDetails(rule),
    })));
  }
  let policiesRequested = false;
  disclosure.addEventListener("toggle", () => {
    if (!disclosure.open || policiesRequested || controller.signal.aborted) return;
    policiesRequested = true;
    loadSeasonPolicies(publication, controller, body, groups);
  }, { signal: controller.signal });
  disclosure.append(body);
  return disclosure;
}

function victorySection(item) {
  if (!item.victory_conditions?.length) return null;
  const sides = new Map((item.setup.sides || []).map((side) => [side.id, side.name]));
  const timing = {
    immediate: "Immediately",
    "end-of-player-turn": "End of Player Turn",
    "end-of-round": "End of Game Round",
    "end-of-game": "End of game",
  };
  const group = document.createElement("div");
  group.className = "rules-card-stack";
  for (const [id, name] of sides) {
    const card = document.createElement("article");
    card.className = "surface surface--subtle surface--clipped";
    const heading = document.createElement("h3");
    heading.className = "surface-titlebar surface-titlebar--subtle";
    heading.textContent = name;
    const body = document.createElement("div");
    body.className = "surface-body rules-card-stack";
    for (const entry of item.victory_conditions.filter((condition) => condition.sideId === id)) {
      const row = document.createElement("p");
      row.className = "detail-copy";
      const label = document.createElement("strong");
      label.textContent = (timing[entry.checkAt] || entry.checkAt)
        + (entry.round != null ? ` ${entry.round}` : "");
      row.append(label, " — ", conditionNode(entry.condition));
      body.append(row);
    }
    card.append(heading, body);
    group.append(card);
  }
  return section("Victory conditions", group);
}

let nextDecisionGraphId = 0;

function decisionTree(title, nodes) {
  const panel = document.createElement("details");
  panel.className = "surface surface--subtle surface--clipped scenario-decision-tree";
  const heading = document.createElement("summary");
  heading.className = "surface-titlebar surface-titlebar--subtle disclosure-toggle";
  heading.textContent = title;
  const body = document.createElement("div");
  body.className = "surface-body";
  const hint = document.createElement("p");
  hint.className = "detail-source scenario-decision-scroll-hint";
  hint.textContent = "Scroll horizontally to see the full graph.";
  hint.hidden = true;
  const viewport = document.createElement("div");
  viewport.className = "scroll-viewport scenario-decision-viewport";
  viewport.setAttribute("role", "region");
  viewport.setAttribute("aria-label", title);
  const graph = document.createElement("div");
  graph.className = "scenario-decision-graph";
  const namespace = "http://www.w3.org/2000/svg";
  const svg = document.createElementNS(namespace, "svg");
  svg.classList.add("scenario-decision-connectors");
  svg.setAttribute("aria-hidden", "true");
  const markerId = `scenario-decision-arrow-${++nextDecisionGraphId}`;
  const defs = document.createElementNS(namespace, "defs");
  const marker = document.createElementNS(namespace, "marker");
  for (const [key, value] of Object.entries({
    id: markerId, viewBox: "0 0 10 10", refX: "9", refY: "5",
    markerWidth: "7", markerHeight: "7", orient: "auto-start-reverse",
  })) marker.setAttribute(key, value);
  const arrow = document.createElementNS(namespace, "path");
  arrow.setAttribute("d", "M 0 0 L 10 5 L 0 10 z");
  arrow.classList.add("scenario-decision-arrow");
  marker.append(arrow);
  defs.append(marker);
  svg.append(defs);
  graph.append(svg);

  // The validated source order is topological. Longest-path ranks ensure
  // every destination is below all of its predecessors, including joins.
  const ranks = new Map(nodes.map((node) => [node.id, 0]));
  for (const node of nodes) {
    for (const edge of node.edges) {
      ranks.set(edge.target, Math.max(ranks.get(edge.target), ranks.get(node.id) + 1));
    }
  }
  const layers = Array.from({ length: 2 * Math.max(...ranks.values()) + 1 }, () => []);
  const vertices = new Map();
  function vertex(element, layer) {
    const value = { element, incoming: [], position: 0 };
    layers[layer].push(value);
    return value;
  }
  for (const node of nodes) {
    const box = document.createElement("div");
    box.className = `surface surface-body surface-body--flow scenario-decision-node scenario-decision-node--${node.kind}`;
    box.dataset.nodeId = node.id;
    const copy = document.createElement("p");
    copy.className = "detail-copy";
    appendMaintainedText(copy, node.text_tokens, node.text);
    box.append(copy);
    if (node.spanishReading) {
      const note = document.createElement("p");
      note.className = "detail-source scenario-decision-variant";
      const label = document.createElement("strong");
      label.textContent = "Spanish source: ";
      note.append(label);
      appendMaintainedText(note, node.spanishReading_tokens, node.spanishReading);
      box.append(note);
    }
    vertices.set(node.id, vertex(box, 2 * ranks.get(node.id)));
  }

  const links = [];
  for (const node of nodes) {
    for (const edge of node.edges) {
      const path = document.createElementNS(namespace, "path");
      path.classList.add("scenario-decision-edge");
      path.dataset.source = node.id;
      path.dataset.target = edge.target;
      path.setAttribute("marker-end", `url(#${markerId})`);
      svg.append(path);
      const label = document.createElement("span");
      label.className = "surface surface-body detail-source scenario-decision-edge-label";
      label.textContent = edge.label;
      label.setAttribute("role", "group");
      label.setAttribute("aria-label",
        `From ${vertices.get(node.id).element.firstChild.textContent}: ${edge.label}; to ${vertices.get(edge.target).element.firstChild.textContent}`);
      const chain = [
        vertices.get(node.id),
        vertex(label, 2 * ranks.get(node.id) + 1),
      ];
      // Route skipped ranks through reserved empty lanes instead of through
      // intervening nodes. Only authored nodes get visible boxes.
      for (let rank = 2 * ranks.get(node.id) + 2; rank < 2 * ranks.get(edge.target); rank++) {
        const lane = document.createElement("span");
        lane.className = "scenario-decision-lane";
        lane.setAttribute("aria-hidden", "true");
        chain.push(vertex(lane, rank));
      }
      chain.push(vertices.get(edge.target));
      for (let i = 1; i < chain.length; i++) chain[i].incoming.push(chain[i - 1]);
      links.push({ path, chain });
    }
  }
  for (const layer of layers) {
    const center = (value) => value.incoming.length
      ? value.incoming.reduce((sum, parent) => sum + parent.position, 0) / value.incoming.length
      : 0;
    // Stable ordering retains the source's branch order for a common parent.
    layer.sort((a, b) => center(a) - center(b));
    const row = document.createElement("div");
    row.className = "scenario-decision-layer";
    layer.forEach((value, index) => {
      value.position = index - (layer.length - 1) / 2;
      row.append(value.element);
    });
    graph.append(row);
  }
  viewport.append(graph);
  body.append(hint, viewport);
  panel.append(heading, body);

  function draw() {
    if (!panel.open || !graph.clientWidth) return;
    const bounds = graph.getBoundingClientRect();
    svg.setAttribute("viewBox", `0 0 ${bounds.width} ${bounds.height}`);
    const point = (value, bottom) => {
      const rect = value.element.getBoundingClientRect();
      return [
        rect.left + rect.width / 2 - bounds.left,
        (bottom ? rect.bottom : rect.top) - bounds.top,
      ];
    };
    for (const { path, chain } of links) {
      const [x, y] = point(chain[0], true);
      const segments = [`M ${x} ${y}`];
      for (let i = 1; i < chain.length; i++) {
        const previous = chain[i - 1];
        const next = chain[i];
        const [x1] = point(previous, true);
        const [x2, y2] = point(next, false);
        // Horizontal movement stays between rows, even when nodes in a
        // row differ in height. Opaque labels mask the continuous path.
        const exit = previous.element.parentElement.getBoundingClientRect().bottom - bounds.top;
        const entry = next.element.parentElement.getBoundingClientRect().top - bounds.top;
        const middle = (exit + entry) / 2;
        segments.push(`L ${x1} ${exit} C ${x1} ${middle}, ${x2} ${middle}, ${x2} ${entry} L ${x2} ${y2}`);
        if (i < chain.length - 1) {
          const [, bottom] = point(next, true);
          segments.push(`L ${x2} ${bottom}`);
        }
      }
      path.setAttribute("d", segments.join(" "));
    }
    const overflow = viewport.scrollWidth > viewport.clientWidth + 1;
    hint.hidden = !overflow;
    viewport.tabIndex = overflow ? 0 : -1;
  }
  // Measure actual HTML text, including semantic links and live distance
  // preferences. Reflow on font, content or viewport changes without scaling text.
  const observer = new ResizeObserver(draw);
  let opened = false;
  panel.addEventListener("toggle", () => {
    observer.disconnect();
    if (panel.open) {
      observer.observe(viewport);
      observer.observe(graph);
      for (const layer of layers) {
        for (const value of layer) observer.observe(value.element);
      }
      draw();
      if (!opened) {
        const root = vertices.get(nodes[0].id).element.getBoundingClientRect();
        const visible = viewport.getBoundingClientRect();
        viewport.scrollLeft += root.left + root.width / 2 - visible.left - visible.width / 2;
        opened = true;
      }
    }
  });
  return panel;
}

function localProfilesSection(item) {
  if (!item.local_profiles?.length) return null;
  const group = document.createElement("div");
  group.className = "rules-card-stack";
  for (const profile of item.local_profiles) {
    const card = document.createElement("article");
    card.className = "surface surface--subtle surface--clipped scenario-local-profile";
    card.id = `scenario-profile-${profile.id}`;
    const heading = document.createElement("h3");
    heading.className = "surface-titlebar surface-titlebar--subtle surface-titlebar--ruled";
    heading.textContent = profile.name;
    const body = document.createElement("div");
    body.className = "surface-body rules-card-stack";
    const stats = document.createElement("dl");
    stats.className = "fact-list fact-list--technical fact-list--statistics scenario-profile-stats";
    const movement = fact("MOV", "");
    const movementValue = movement.querySelector("dd");
    movementValue.dataset.profileMovement = JSON.stringify({
      in: profile.movementInches, cm: profile.movementCm,
    });
    stats.append(movement);
    for (const key of ["CC", "BS", "PH", "WIP", "ARM", "BTS", "health", "AVA", "S"]) {
      const label = key !== "health" ? key : profile.healthLabels.en === profile.healthLabels.es
        ? profile.healthLabels.en : `${profile.healthLabels.en} / ${profile.healthLabels.es}`;
      stats.append(fact(label, String(profile.attributes[key])));
    }
    body.append(stats);
    for (const [field, title] of [
      ["characteristics", "Characteristics"], ["skills", "Skills"],
      ["weapons", "Weapons and equipment"], ["notes", "Source notes"],
    ]) {
      if (!profile[field].length) continue;
      const block = document.createElement("div");
      block.className = "detail-fact-group";
      const label = document.createElement("h4");
      label.className = "detail-fact-heading";
      label.textContent = title;
      const list = document.createElement("ul");
      list.className = "detail-list";
      for (const [index, value] of profile[field].entries()) {
        const li = document.createElement("li");
        appendMaintainedText(li, profile[`${field}_tokens`]?.[index], value);
        list.append(li);
      }
      block.append(label, list);
      body.append(block);
    }
    const trees = document.createElement("div");
    trees.className = "section-stack scenario-decision-trees";
    trees.append(
      decisionTree("Active Turn decision tree", profile.activeTree),
      decisionTree("ARO decision tree", profile.reactiveTree),
    );
    body.append(trees);
    const sources = document.createElement("p");
    sources.className = "detail-source";
    for (const pin of profile.citations) {
      const citation = item.citations.find((entry) => (
        entry.source_id === pin.sourceId && entry.page === pin.page
      ));
      if (!citation) continue;
      if (sources.childNodes.length) sources.append(" · ");
      sources.append(rulesCitationNode(citation));
    }
    body.append(sources);
    card.append(heading, body);
    group.append(card);
  }
  const wrapper = section("Slasher profiles", group);
  wrapper.classList.replace("reading-width", "catalog-width");
  return wrapper;
}

function render(item, faqItems, controller) {
  updateDocumentIdentity(item);
  const placement = document.createElement("div");
  placement.className = "scenario-setup-grid";
  const preparation = document.createElement("div");
  preparation.className = "section-stack";
  preparation.append(setupCard(item));
  const markers = markerCard(item);
  if (markers) preparation.append(markers);
  placement.append(preparation, mapCard(item));
  const setup = item.selected_army_points == null
    ? section("Setup", placement) : document.createElement("section");
  setup.className = "detail-group catalog-width scenario-section";
  if (item.selected_army_points != null) {
    setup.setAttribute("aria-labelledby", "scenario-config-heading");
    setup.append(placement);
  }
  const sections = [
    setup,
    objectivesSection(item),
    victorySection(item),
    endSection(item),
    ...rulesSections(item),
    tacticalSupportSection(item),
    localProfilesSection(item),
    seasonRulesSection(item, controller),
    faqRulingsSection(faqItems),
    comparisonSection(item.comparisons, "h2", item.name),
    issuesSection(item),
    sourcesSection(item),
    provenanceSection(item),
  ].filter(Boolean);
  elements.content.replaceChildren(...sections);
  show(elements.content);
  refreshScenarioDistances();
}

async function loadDetail(points) {
  detailController?.abort();
  const controller = new AbortController();
  detailController = controller;
  elements.status.textContent = points == null
    ? "Loading fixed scenario setup."
    : `Loading ${points} Army Point setup.`;
  show(elements.status);
  try {
    const [item, faq] = await Promise.all([
      getScenario(slug, points, controller.signal, selectedPublication),
      selectedPublication.collection === "casual-scenarios"
        ? Promise.resolve({ items: [] })
        : fetchReviewedFaqRulings(`scenario:${slug}`, {
        scenarioId: `scenario:${slug}`,
        seasonId: selectedPublication.collection === "n5-core" ? "" : selectedPublication.collection,
        seasonRevision: selectedPublication.collection === "n5-core" ? "" : selectedPublication.revision,
        signal: controller.signal,
      }).catch((error) => {
        if (error.name !== "AbortError") console.error("Could not load FAQ clarifications", error);
        return { items: [] };
      }),
    ]);
    if (controller.signal.aborted || pageController.signal.aborted) return;
    render(item, faq.items || [], controller);
  } catch (error) {
    if (controller.signal.aborted || pageController.signal.aborted) return;
    if (error.name === "AbortError") return;
    elements.errorMessage.textContent = error.status === 400
      ? "This setup is unavailable for your selected rules and game size. Check your selection."
      : collectionLoadMessage(error, "scenario");
    console.error("Could not load scenario setup", error);
    show(elements.error);
  }
}

function choose(points) {
  if (!points) {
    detailController?.abort();
    setSelectedArmyPoints(null);
    show(elements.choice);
    return;
  }
  const numeric = Number(points);
  if (!summary.supported_army_points.includes(numeric)) {
    detailController?.abort();
    elements.errorMessage.textContent = `${numeric} Army Points is not supported by this scenario.`;
    show(elements.error);
    return;
  }
  setSelectedArmyPoints(numeric);
  loadDetail(numeric);
}

async function initialize() {
  show(elements.status);
  try {
    const payload = await getScenarios(summaryController.signal, selectedPublication);
    summary = (payload.items || []).find((item) => item.slug === slug);
    if (!summary) {
      elements.errorMessage.textContent = "Scenario not found.";
      show(elements.error);
      return;
    }
    // Use the server's current revision for exact internal policy/FAQ requests.
    // An explicitly supplied historical revision is still rejected by the API.
    if (selectedPublication.collection && !selectedPublication.revision) {
      selectedPublication.revision = summary.publication?.revision || "";
    }
    updateDocumentIdentity(summary);
    const { points: requested, source } = selectedArmyPointsFromUrl();
    if (!summary.supported_army_points.length) {
      elements.config.hidden = true;
      if (requested != null) {
        elements.errorMessage.textContent = "This fixed scenario does not use Army Points.";
        show(elements.error);
        return;
      }
      if (source !== "token") setSelectedArmyPoints(null);
      await loadDetail(null);
      return;
    }
    populatePoints(summary);
    if (requested != null && summary.supported_army_points.includes(requested)) {
      elements.points.value = String(requested);
      if (source !== "token") setSelectedArmyPoints(requested);
      await loadDetail(requested);
      return;
    }
    if (requested != null) {
      elements.errorMessage.textContent = `${requested} Army Points is not supported by this scenario.`;
      show(elements.error);
      return;
    }
    if (summary.supported_army_points.includes(DEFAULT_ARMY_POINTS)) {
      elements.points.value = String(DEFAULT_ARMY_POINTS);
      setSelectedArmyPoints(DEFAULT_ARMY_POINTS);
      await loadDetail(DEFAULT_ARMY_POINTS);
      return;
    }
    show(elements.choice);
  } catch (error) {
    if (error.name === "AbortError") return;
    elements.errorMessage.textContent = error.status === 400
      ? "This rules set, ITS season or rules revision is unavailable. Choose another from Scenarios."
      : collectionLoadMessage(error, "scenario");
    console.error("Could not load scenario collection", error);
    show(elements.error);
  }
}

elements.points.addEventListener("change", () => choose(elements.points.value));
window.addEventListener("distanceunitchange", refreshScenarioDistances, {
  signal: pageController.signal,
});
window.addEventListener("themechange", refreshScenarioDistances, {
  signal: pageController.signal,
});
document.addEventListener("infinity:beforenavigation", () => {
  pageController.abort();
  summaryController.abort();
  detailController?.abort();
}, { once: true });
initialize();
