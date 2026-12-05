import { tagPreview } from "./maintained-text.js";

// Fallbacks for Army and Scenario category projections without vocabulary text.
// Core definitions are preferred whenever the API includes them.
const categoryDescriptions = {
  automatic: "Can be employed without expending an Order or ARO.",
  deployment: "Used during the Deployment Phase or when a Trooper is deployed.",
  "basic-short": "Expends one Basic Short Skill.",
  short: "Expends one Short Skill.",
  long: "Expends the entire Order and can only be declared in the Active Turn.",
  aro: "May be performed as an ARO.",
};

export function skillCategoryToken(category) {
  const id = typeof category === "object" && category ? category.id : null;
  if (typeof id === "string") {
    const byId = {
      automatic: "automatic",
      "deployment-skill": "deployment",
      "basic-short-skill": "basic-short",
      "short-skill": "short",
      "short-movement-skill": "short",
      "long-skill": "long",
      aro: "aro",
    }[id];
    if (byId) return byId;
  }
  return "unclassified";
}

export function skillCategoryBadge(category, label = null) {
  const badge = document.createElement("span");
  badge.className = `skill-category-badge skill-category-badge--${skillCategoryToken(category)}`;
  const categoryName = typeof category === "object" && category
    ? category.category_name || category.name
    : category;
  badge.textContent = label || categoryName || "";
  const description = category?.descriptions?.singular
    || categoryDescriptions[skillCategoryToken(category)]
    || "Source declaration category; no canonical Skill type definition is available.";
  return tagPreview(badge, "Skill type", null, description);
}
