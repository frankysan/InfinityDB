import { getFaqRulings } from "./api.js";
import { rulesCitationList, rulesCitationNode } from "./rules-reference.js";

// Intentional, reviewed N5.3 / FAQ v0.1 source snapshot. Never use the
// viewer's clock to change historical FAQ applicability silently.
const PILOT_CONTEXT = Object.freeze({
  rules_revision: "5.3",
  as_of: "2026-09-01",
});

export function fetchReviewedFaqRulings(
  topicId, { scenarioId, seasonId, seasonRevision, signal } = {},
) {
  return getFaqRulings(topicId, {
    ...PILOT_CONTEXT,
    ...(scenarioId ? { scenario_id: scenarioId } : {}),
    ...(seasonId ? { season_id: seasonId } : {}),
    ...(seasonRevision ? { season_revision: seasonRevision } : {}),
  }, signal);
}

export function faqRulingsSection(items) {
  if (!items?.length) return null;
  const group = document.createElement("section");
  group.className = "detail-group reading-width faq-rulings";
  group.setAttribute("aria-label", "FAQ clarifications");

  const heading = document.createElement("h2");
  heading.className = "detail-heading";
  heading.textContent = "FAQ clarifications";
  group.append(heading);

  for (const ruling of items) {
    const card = document.createElement("article");
    card.className = "surface surface--subtle surface-body surface-body--flow detail-section faq-ruling faq-dated-clarification";
    card.setAttribute("data-provenance", "source-faq");

    const question = document.createElement("h3");
    question.className = "surface-title surface-title--small";
    question.textContent = ruling.question;
    const answer = document.createElement("p");
    answer.className = "detail-copy";
    answer.textContent = ruling.answer;
    card.append(question, answer);

    const citation = (ruling.citations || []).find((item) =>
      item.source_id === ruling.selected_citation?.sourceId
      && item.page === ruling.selected_citation?.page
    );
    const source = rulesCitationList(citation ? [citation] : []);
    source.className += " faq-publication-source";
    card.append(source);
    if (ruling.conflicting_citations?.length) {
      const discrepancy = document.createElement("details");
      discrepancy.className = "surface-body surface-body--flow faq-source-discrepancy";
      discrepancy.setAttribute("data-provenance", "source-discrepancy");
      const label = document.createElement("summary");
      label.className = "disclosure-toggle";
      label.textContent = "Source discrepancy — cited publications differ";
      const explanation = document.createElement("p");
      explanation.className = "detail-source";
      explanation.textContent = ruling.selection_reason || "The cited sources differ.";
      for (const alternative of ruling.conflicting_citations) {
        const match = (ruling.citations || []).find((item) =>
          item.source_id === alternative.sourceId && item.page === alternative.page
        );
        if (match) explanation.append(" · ", rulesCitationNode(match));
      }
      discrepancy.append(label, explanation);
      card.append(discrepancy);
    } else if (ruling.applicability_note) {
      const note = document.createElement("p");
      note.className = "detail-source faq-applicability-note";
      note.textContent = ruling.applicability_note;
      card.append(note);
    }
    group.append(card);
  }
  return group;
}
