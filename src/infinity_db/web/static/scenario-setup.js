import { distanceUnit } from "./preferences.js";
import { appendMaintainedText } from "./maintained-text.js";
import { rulesCitationNode } from "./rules-reference.js";

export function fact(label, value) {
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
export function scenarioDistance(inches) {
  const value = distanceUnit() === "cm" ? Number((inches * 2.5).toFixed(2)) : inches;
  return distanceUnit() === "cm" ? `${value} cm` : `${value}″`;
}

export function setupCard(item) {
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

export function markerCard(item) {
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
