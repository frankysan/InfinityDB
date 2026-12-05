import { developerModeEnabled } from "./preferences.js";
import { ruleTag } from "./maintained-text.js";
import { skillCategoryBadge } from "./skill-categories.js";
import { skillReferenceArticle } from "./rules-reference.js";
import { unitUsageTable } from "./unit-list.js";

const gallery = document.getElementById("component-gallery");
const disabled = document.getElementById("gallery-disabled");

function syncVisibility() {
  const enabled = developerModeEnabled();
  gallery.hidden = !enabled;
  disabled.hidden = enabled;
}
window.addEventListener("developermodechange", syncVisibility);
syncVisibility();

document.getElementById("gallery-unit-usage").append(unitUsageTable([
  { id: 401, public_slug: "zeros", name: "Zeros", source_ids: [401], armies: [] },
], "Sample Unit usage"));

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
document.getElementById("gallery-definition").append(skillReferenceArticle({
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
    sourceNotes: ["Illustrative source context."],
  },
}, { titleTag: "h3" }));
