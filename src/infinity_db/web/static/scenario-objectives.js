import { appendMaintainedText, ruleTag } from "./maintained-text.js";

const metricLabels = {
  "enemy-army-points-killed": "enemy Army Points killed",
  "surviving-victory-points": "surviving Victory Points",
  "surviving-specialist-troops": "surviving Specialist Troops",
  "enemy-specialist-troops-killed": "enemy Specialist Troops killed",
  "enemy-lieutenants-killed": "enemy Lieutenants killed",
};

export function conditionNode(condition) {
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

const timingLabels = {
  immediate: ["Scored immediately", "Awarded when the objective condition is met."],
  "end-of-round": ["End of each Game Round", "Awarded at the end of each Game Round."],
  "end-of-game": ["End of game", "Awarded at the end of the game."],
};

export function objectiveCard(objective) {
  const card = document.createElement("article");
  card.className = "surface surface--subtle surface--clipped reference-card scenario-objective";
  const header = document.createElement("header");
  header.className = "surface-titlebar surface-titlebar--ruled rules-card-titlebar surface-titlebar--fixed-meta";
  const title = document.createElement("h3");
  title.className = "surface-title surface-title--reference";
  appendMaintainedText(title, objective.name_tokens, objective.name);
  header.append(title, ruleTag(`${objective.maximumPoints} OP max`, "objective-points", {
    description: "Maximum Objective Points available from this objective over the game.",
  }));

  const timing = document.createElement("div");
  timing.className = "detail-badges scenario-objective-timing";
  const [label, description] = timingLabels[objective.timing];
  timing.append(ruleTag(label, "objective-timing", { variant: objective.timing, description }));
  if (objective.maximumPointsPerRound != null) {
    timing.append(ruleTag(`${objective.maximumPointsPerRound} OP max per round`, "objective-points", {
      description: "Maximum Objective Points available from this objective in one Game Round.",
    }));
  }

  const list = document.createElement("ul");
  list.className = "scenario-awards detail-list";
  for (const award of objective.awards || []) {
    const row = document.createElement("li");
    const points = document.createElement("strong");
    points.textContent = `${award.objectivePoints} OP`;
    row.append(points, document.createTextNode(" — "), conditionNode(award.condition));
    list.append(row);
  }
  const body = document.createElement("div");
  body.className = "surface-body surface-body--compact";
  body.append(timing, list);
  card.append(header, body);
  return card;
}

export function appendObjectiveGrid(container, objectives) {
  const grid = document.createElement("div");
  grid.className = "card-grid scenario-objective-grid";
  grid.append(...objectives.map(objectiveCard));
  container.append(grid);
}
