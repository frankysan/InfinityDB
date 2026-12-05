import { DISTANCE_CENTIMETERS_PER_INCH } from "./distance.js";
import { distanceUnit, optionalUnitFilters } from "./preferences.js";
import { getCatalogItem, getRestrictionsReference, observeVisibleUnitIds } from "./api.js";
import { appendMaintainedText, ruleTag } from "./maintained-text.js";
import { faqRulingsSection, fetchReviewedFaqRulings } from "./faq-rulings.js";
import { renderUnitRows } from "./unit-list.js";
import { restrictionsContextSection } from "./restrictions-reference.js";
import { referenceLoadMessage, tableViewport } from "./view-components.js";
import { exactVariantUsageSection, loadExactVariantUsage } from "./variant-usage.js";
import { weaponFootnotesForProfile, withoutWeaponFootnotes } from "./weapon-footnotes.js";
import {
  comparisonSection,
  gameplayVariantRules,
  levelEffectsSection,
  rulesCitationList,
  rulesReferenceSection,
  weaponRuleParts,
} from "./rules-reference.js";

const catalog = document.body.dataset.catalog;
const itemId = window.location.pathname.split("/").pop();
const name = document.getElementById("item-name");
const meta = document.getElementById("item-meta");
const traitWikiLink = document.getElementById("trait-wiki-link");
const status = document.getElementById("item-status");
const content = document.getElementById("item-content");
const rangeModifierClasses = {
  "0": "range-modifier-0",
  "+3": "range-modifier-plus-3",
  "-3": "range-modifier-minus-3",
  "-6": "range-modifier-minus-6",
};
let currentItem;
let displayedItem;
let visibility = catalog === "states" ? { ids: null } : null;
let faqItems = [];
let restrictionsData = null;
let exactUsage = null;
const pageController = new AbortController();

function displayWikiUrl(url) {
  try {
    return new URL(url).hostname.toLowerCase() === "infinitythewiki.com"
      ? url.split("?", 1)[0]
      : url;
  } catch {
    return url;
  }
}

function withVisibleUnits(item, ids) {
  return { ...item, variants: (item.variants || []).map((variant) => ({
    ...variant, units: variant.units.filter((unit) => ids.has(unit.id)),
  })).filter((variant) => variant.units.length) };
}

function label(item, variant) {
  const variantName = variant.item_name || item.name;
  return variant.extras.length
    ? `${variantName} (${variant.extras.map((extra) => extra.name).join(", ")})`
    : variantName;
}

function sourceVariantLabel(variant) {
  const semantics = variant.source_variant;
  if (!semantics) return null;
  if (semantics.kind === "level") return `Level ${semantics.value}`;
  if (semantics.kind === "named") return semantics.label;
  if (semantics.kind === "attribute-replacement") {
    return `${semantics.attribute} = ${semantics.value}`;
  }
  return null;
}

function text(value) {
  return value === null || value === undefined || value === "" ? "—" : String(value);
}

function weaponSavingDisplay(profile) {
  const saving = profile.saving;
  if (saving == null || ["", "-", "--"].includes(String(saving).trim())) return "--";
  return [saving, profile.saving_num]
    .filter((value) => value !== null && value !== undefined && value !== "")
    .join(" × ");
}

function ruleReferenceHref(reference) {
  if (reference?.href) return reference.href;
  if (reference?.catalog && reference?.id) {
    return `/${reference.catalog}/${encodeURIComponent(reference.id)}`;
  }
  return null;
}

function appendWeaponAmmunition(cell, profile, fallbackReference) {
  // Army uses numeric 0 for an absent ammunition type (for example Cybermine).
  // Preserve the API value, but display the Weapon Chart's empty-field notation.
  if (profile.ammunition === 0) {
    cell.textContent = "--";
    return;
  }
  function appendPart(label, reference) {
    const href = ruleReferenceHref(reference);
    if (!href) {
      cell.append(label);
      return;
    }
    const effect = (profile.ammunition_effects || []).find((item) =>
      ruleReferenceHref(item.public_reference) === href
    );
    const previewTokens = effect ? [
      { type: "text", text: `**Ammunition:** ${effect.name} — ` },
      ...(effect.summary_tokens?.length ? effect.summary_tokens
        : [{ type: "text", text: effect.summary }]),
    ] : [{ type: "text", text: "**Ammunition:** See the linked reference for its rules." }];
    appendMaintainedText(cell, [{
      type: "reference",
      target: effect?.record_id,
      label,
      public_reference: reference,
      preview_tokens: previewTokens,
    }]);
  }
  if (Array.isArray(profile.ammunition_parts)) {
    // All parts come from reviewed metadata IDs, never parsed from display notation.
    for (const part of profile.ammunition_parts) {
      appendPart(part.text, part.public_reference);
    }
    return;
  }
  if (ruleReferenceHref(fallbackReference)) {
    appendPart(text(profile.ammunition), fallbackReference);
  } else {
    cell.textContent = text(profile.ammunition);
  }
}

function weaponPropertyLinks(profile) {
  const badges = document.createDocumentFragment();
  for (const property of profile.weapon_properties || []) {
    badges.append(ruleTag(property.name, "weapon-property", {
      href: ruleReferenceHref(property.public_reference),
      tokens: property.summary_tokens,
      description: property.summary,
    }));
  }
  return badges;
}

function groupWeaponProperties(references) {
  // Army mixes Traits, labels, State names and chart footnote notation.
  const groups = { Traits: [], Labels: [], States: [], Properties: [] };
  for (const reference of references) {
    const property = withoutWeaponFootnotes(reference);
    if (!property) continue;
    const catalogName = property.public_reference?.catalog;
    if (catalogName === "labels") {
      groups.Labels.push(property);
    } else if (
      catalogName === "states"
      || property.state_references?.length
      || /^state:/i.test(property.label || "")
    ) {
      groups.States.push(property);
    } else if (property.slug) {
      groups.Traits.push(property);
    } else {
      groups.Properties.push(property);
    }
  }
  return groups;
}

function weaponTraitLinks(traits, showStatePrefix = true, asBadges = false) {
  const fragment = document.createDocumentFragment();
  const canonicalSlugs = new Set(traits
    .filter((trait) => trait.slug && !trait.source_alias)
    .map((trait) => trait.slug));
  const duplicateAliases = new Map();
  for (const trait of traits) {
    if (!trait.source_alias || !canonicalSlugs.has(trait.slug)) continue;
    const aliases = duplicateAliases.get(trait.slug) || [];
    aliases.push(trait.label);
    duplicateAliases.set(trait.slug, aliases);
  }
  const visibleTraits = traits.filter((trait) => !(
    trait.source_alias && canonicalSlugs.has(trait.slug)
  ));
  for (const [index, trait] of visibleTraits.entries()) {
    if (index && !asBadges) fragment.append(" · ");
    const label = (trait.source_alias ? trait.name : trait.label) || trait.name || "";
    let href = ruleReferenceHref(trait.public_reference);
    if (!href && trait.slug && !label.startsWith("State:")) {
      href = `/traits/${encodeURIComponent(trait.slug)}`;
    }
    if (Array.isArray(trait.state_references) && trait.state_references.length) {
      if (showStatePrefix) fragment.append("State: ");
      for (const [partIndex, state] of trait.state_references.entries()) {
        if (partIndex) fragment.append(" / ");
        const stateHref = ruleReferenceHref(state.public_reference);
        if (stateHref) {
          const link = document.createElement("a");
          link.href = stateHref;
          link.textContent = state.label;
          fragment.append(link);
        } else {
          fragment.append(state.label);
        }
      }
    } else if (href?.startsWith("/labels/") || href?.startsWith("/traits/") || asBadges) {
      fragment.append(ruleTag(label, href?.startsWith("/labels/") ? "label" : "trait", {
        href,
        tokens: trait.preview_tokens,
      }));
    } else if (href) {
      const link = document.createElement("a");
      link.href = href;
      link.textContent = showStatePrefix ? label : label.replace(/^State:\s*/i, "");
      fragment.append(link);
    } else {
      fragment.append(showStatePrefix ? label : label.replace(/^State:\s*/i, ""));
    }
    const sourceLabels = trait.source_alias
      ? [trait.label] : (duplicateAliases.get(trait.slug) || []);
    if (sourceLabels.length) {
      const sourceAlias = document.createElement("span");
      sourceAlias.className = "developer-only weapon-trait-source-alias";
      sourceAlias.textContent = ` (Army: ${sourceLabels.join(", ")})`;
      fragment.append(sourceAlias);
    }
  }
  return fragment;
}

function weaponFootnoteRow(profile, weaponRules, weaponSlug) {
  const footnotes = weaponFootnotesForProfile(profile, weaponRules, weaponSlug, catalog);
  if (!footnotes.length) return null;
  const row = document.createElement("div");
  row.className = "weapon-data-row weapon-source-footnotes";
  const heading = document.createElement("h5");
  heading.className = "weapon-data-heading";
  heading.textContent = "Source footnotes";
  const value = document.createElement("p");
  value.className = "weapon-data-value";
  for (const [index, footnote] of footnotes.entries()) {
    if (index) value.append(" · ");
    value.append(`${footnote.source}: `);
    const node = document.createElement(footnote.target ? "a" : "span");
    node.textContent = footnote.marker;
    node.title = `${footnote.source} ${footnote.marker}: ${footnote.category} rules`;
    if (footnote.target) {
      node.href = footnote.target.href;
      node.setAttribute("aria-label",
        `${footnote.marker}: ${footnote.category} — ${footnote.target.label}`);
    }
    value.append(node, ` ${footnote.category}`);
    if (footnote.unresolved) {
      const detail = document.createElement("span");
      detail.className = "developer-only";
      detail.textContent = " (exact target not verified)";
      value.append(detail);
    }
    if (footnote.mismatch) {
      value.append(" (source discrepancy)");
      if (footnote.issue) {
        const issue = document.createElement("span");
        issue.className = "developer-only";
        issue.textContent = ` (${footnote.issue})`;
        value.append(issue);
      }
    }
  }
  row.append(heading, value);
  return row;
}

function traitDescription(description) {
  const section = document.createElement("section");
  section.className = "surface surface--clipped content-frame";
  const heading = document.createElement("h2");
  heading.className = "surface-titlebar surface-titlebar--subtle";
  heading.textContent = "Rules summary";
  const text = document.createElement("p");
  text.className = "weapon-profile-stats";
  text.textContent = description;
  section.append(heading, text);
  return section;
}

function rangeModifier(ranges, maximum) {
  const orderedRanges = Object.values(ranges || {})
    .filter((range) => range && typeof range === "object" && Number.isFinite(Number(range.max)))
    .sort((left, right) => Number(left.max) - Number(right.max));
  if (!orderedRanges.length) return "";
  const matchingRange = orderedRanges.find((range) => Number(range.max) >= maximum);
  if (!matchingRange) return "--";
  const modifier = matchingRange.mod;
  return modifier === null || modifier === undefined ? "" : String(modifier);
}

const canonicalWeaponRangeBands = [20, 40, 60, 80, 100, 120, 240];

function rangeBandLabel(maximum) {
  return distanceUnit() === "in"
    ? `${maximum / DISTANCE_CENTIMETERS_PER_INCH}"`
    : `${maximum} cm`;
}

function specialWeaponProfile(profile) {
  const card = document.createElement("section");
  card.className = "surface surface--clipped content-frame weapon-profile special-weapon-profile";
  const title = document.createElement("h4");
  title.className = "surface-titlebar surface-titlebar--subtle";
  title.textContent = "Armed Turret profile";
  card.append(title);

  const statTable = document.createElement("table");
  statTable.className =
    "data-table--compact data-table--profile weapon-statline special-weapon-statline data-table--stacked";
  const caption = document.createElement("caption");
  caption.className = "sr-only";
  caption.textContent = "Armed Turret profile attributes";
  const header = document.createElement("thead");
  const headerRow = document.createElement("tr");
  const valueRow = document.createElement("tr");
  valueRow.className = "table-row--stacked";
  for (const [statLabel, value] of profile.stats) {
    const heading = document.createElement("th");
    heading.scope = "col";
    heading.className = "table-column--metric";
    heading.textContent = statLabel;
    headerRow.append(heading);
    const cell = document.createElement("td");
    cell.className = "table-column--metric";
    cell.dataset.label = statLabel;
    if (statLabel === "MOV") cell.classList.add("movement-value");
    cell.textContent = value;
    valueRow.append(cell);
  }
  header.append(headerRow);
  const body = document.createElement("tbody");
  body.append(valueRow);
  statTable.append(caption, header, body);
  card.append(tableViewport(statTable));

  for (const [label, items] of [["Equipment", profile.equipment], ["Special Skills", profile.skills]]) {
    const row = document.createElement("p");
    row.className = "weapon-profile-stats";
    row.textContent = `${label}: ${items.join(" · ")}`;
    card.append(row);
  }
  const ccWeapon = document.createElement("p");
  ccWeapon.className = "weapon-profile-stats";
  ccWeapon.textContent = `CC Weapon: ${profile.cc_weapon}`;
  card.append(ccWeapon);
  return card;
}

function weaponProfileGroup(profileKey, title, className, showOwner = true) {
  const section = document.createElement("section");
  section.className = `detail-fact-group ${className}`;
  section.dataset.weaponProfile = profileKey;
  const heading = document.createElement("h3");
  heading.className = showOwner ? "detail-fact-heading" : "sr-only";
  heading.textContent = title;
  section.append(heading);
  return section;
}

function weaponPageSection(title, className, groups) {
  if (!groups.length) return null;
  const section = document.createElement("section");
  section.className = `detail-group ${className}`;
  const heading = document.createElement("h2");
  heading.className = "detail-heading";
  heading.textContent = title;
  section.append(heading, ...groups);
  return section;
}

// Keep generated descriptions factual and limited to the exact published
// profile data. Maintained rule summaries take precedence.
function weaponProfileDescription(item) {
  const profiles = item.profiles || [];
  const descriptions = profiles.map((profile) => {
    const ammunition = profile.ammunition_effects?.map((effect) => effect.name) || [];
    const ammo = ammunition.length ? ammunition.join(" + ")
      : profile.ammunition && !["-", "--"].includes(String(profile.ammunition))
        ? String(profile.ammunition) + " Ammunition" : "";
    const properties = [...new Set((profile.weapon_properties || []).map((property) => property.name))];
    const groups = groupWeaponProperties(profile.trait_references || []);
    const traits = [...new Set(groups.Traits.map((trait) => trait.name || trait.label).filter(Boolean))];
    return { ammo, properties, traits, name: profile.mode || profile.name || item.name };
  });
  const paragraph = document.createElement("p");
  paragraph.className = "detail-copy";
  paragraph.dataset.provenance = "weapon-chart-description";
  const list = (items) => new Intl.ListFormat("en").format(items);
  const featureText = (values, kind) => values.length
    ? `the ${list(values)} ${kind}${values.length === 1 ? "" : "s"}` : "";
  if (descriptions.length === 1) {
    const { ammo, properties, traits } = descriptions[0];
    const features = [featureText(properties, "Weapon Property"), featureText(traits, "Trait")]
      .filter(Boolean);
    paragraph.textContent = ammo
      ? `${item.name} uses ${ammo}${features.length ? `, with ${list(features)}` : ""}.`
      : features.length ? `${item.name} has ${list(features)}.`
        : `${item.name} has a published Weapon Chart profile; see the statistics below.`;
  } else if (descriptions.length) {
    const names = [...new Set(descriptions.map((profile) => profile.name))];
    const allAmmo = [...new Set(descriptions.map((profile) => profile.ammo).filter(Boolean))];
    const named = names.length > 1 && names.length <= 5 ? ` (${list(names)})` : "";
    const shared = (key) => descriptions[0][key].filter((value) =>
      descriptions.every((profile) => profile[key].includes(value)));
    const features = [featureText(shared("properties"), "Weapon Property"),
      featureText(shared("traits"), "Trait")].filter(Boolean);
    const commonAmmo = allAmmo.length === 1 && descriptions.every((profile) => profile.ammo);
    paragraph.textContent = `${item.name} has ${descriptions.length} profiles${named}.`
      + (commonAmmo ? ` All use ${allAmmo[0]}.` : allAmmo.length
        ? ` The profiles list ${list(allAmmo)}.` : "")
      + (features.length ? ` They share ${list(features)}.` : "");
  } else {
    paragraph.textContent = `${item.name} has no standard Weapon Chart profile.`;
  }
  return paragraph;
}

function appendWeaponRule(rule, presentation, { primary = false, owner = rule.name, destination = null } = {}) {
  const identity = rule.id ? `rule-${rule.id.replaceAll(":", "-")}` : null;
  if (identity && presentation.ruleIds.has(identity)) return;
  if (identity) presentation.ruleIds.add(identity);
  const { description, details, relations, sources } = weaponRuleParts(rule);
  // Only the first paragraph of the exact family definition introduces the
  // Weapon. Shared definitions and mode/variant summaries stay scoped below it.
  if (primary && description.firstElementChild) {
    const intro = document.createElement("article");
    intro.className = "reference-description weapon-description";
    if (identity) intro.id = identity;
    intro.append(description.firstElementChild);
    presentation.description = intro;
  }
  details.prepend(...description.children);
  const heading = (group) => {
    const title = document.createElement("h3");
    title.className = "detail-fact-heading";
    title.textContent = owner;
    group.prepend(title);
  };
  const identify = (group, attribute) => {
    if (identity) group.dataset[attribute] = identity;
  };
  if (details.childElementCount) {
    if (!destination && (!primary || owner !== presentation.name)) heading(details);
    identify(details, "ruleDetailsFor");
    if (identity && presentation.description?.id !== identity) {
      details.id = identity;
    }
    if (destination) destination.append(details);
    else presentation.supplements.push(details);
  }
  if (relations.childElementCount) {
    for (const group of relations.children) group.firstElementChild?.remove();
    identify(relations, "ruleRelationFor");
    if (!primary) heading(relations);
    presentation.relations.push(relations);
  }
  if (sources.childElementCount) {
    identify(sources, "ruleSourceFor");
    if (!primary) heading(sources);
    presentation.sources.push(sources);
  }
  // Source-only records still need a visible, unique fragment target.
  if (identity && !details.id && presentation.description?.id !== identity) {
    if (relations.childElementCount) relations.id = identity;
    else if (sources.childElementCount) sources.id = identity;
    else {
      heading(details);
      details.id = identity;
      if (destination) destination.append(details);
      else presentation.supplements.push(details);
    }
  }
}

// Consolidate identical source locations without losing the exact owning profiles.
function weaponChartSources(entries, profileCount) {
  const groups = new Map();
  for (const { citation, key, owner } of entries) {
    const identity = citation ? JSON.stringify(
      Object.entries(citation).sort(([a], [b]) => a.localeCompare(b))
    ) : null;
    if (!groups.has(identity)) groups.set(identity, { citation, owners: new Map() });
    groups.get(identity).owners.set(key, owner);
  }
  return [...groups.values()].map(({ citation, owners }) => {
    const shared = owners.size === profileCount;
    const label = shared ? "Weapon Chart: "
      : `Weapon Chart (${[...owners.values()].join("; ")}): `;
    const row = rulesCitationList(citation ? [citation] : [], { label });
    row.classList.add("weapon-chart-source");
    row.dataset.weaponProfiles = [...owners.keys()].join(" ");
    return row;
  });
}

function weaponVariants(variants, profileCitationsAvailable = null, weaponRules = [], weaponSlug = null, presentation = null) {
  const section = document.createElement("section");
  section.className = "weapon-variants";
  if (presentation) {
    section.classList.add("surface", "surface--subtle", "reference-card", "weapon-card");
    const header = document.createElement("header");
    header.className = "surface-titlebar surface-titlebar--ruled rules-card-titlebar";
    const title = document.createElement("h2");
    title.textContent = presentation.name;
    header.append(title);
    section.append(header);
  }
  let profileIndex = 0;
  const chartEntries = [];
  const singleProfile = variants.reduce((count, variant) => count + variant.profiles.length, 0) === 1;
  const rangeBands = canonicalWeaponRangeBands;

  for (const variant of variants) {
    const variantSection = document.createElement("section");
    variantSection.className = "detail-group weapon-variant";

    for (const profile of variant.profiles) {
      const card = document.createElement("section");
      card.className = "surface surface--clipped content-frame weapon-profile";
      const profileTitle = profile.mode || profile.name || variant.name;
      const profileKey = String(profileIndex++);
      const owner = profileTitle === variant.name ? profileTitle : `${variant.name} — ${profileTitle}`;
      // The card and page already identify an unambiguous single profile.
      const showOwner = !presentation || !singleProfile || owner !== presentation.name;
      const supplements = presentation
        ? weaponProfileGroup(profileKey, owner, "weapon-mode-supplement", showOwner) : card;
      const sources = presentation
        ? weaponProfileGroup(profileKey, owner, "weapon-mode-sources", showOwner) : card;
      const relations = presentation
        ? weaponProfileGroup(profileKey, owner, "weapon-mode-relations", showOwner) : card;
      if (presentation) {
        card.className = "weapon-profile weapon-mode";
        card.dataset.weaponProfile = profileKey;
      }
      const title = document.createElement("h4");
      title.className = showOwner ? "surface-titlebar surface-titlebar--subtle" : "sr-only";
      title.textContent = profileTitle;
      const traitReferences = Array.isArray(profile.trait_references)
        ? profile.trait_references : [];
      const propertyGroups = groupWeaponProperties(traitReferences);
      if (presentation && showOwner) {
        const modeHeader = document.createElement("header");
        modeHeader.className = "surface-titlebar surface-titlebar--subtle rules-card-titlebar weapon-mode-header";
        title.className = "";
        modeHeader.append(title);
        card.append(modeHeader);
      } else {
        card.append(title);
      }
      if (presentation) {
        const badges = document.createElement("div");
        badges.className = "detail-badges weapon-header-badges";
        badges.dataset.weaponProfile = profileKey;
        badges.append(weaponPropertyLinks(profile), weaponTraitLinks(propertyGroups.Traits, true, true));
        if (badges.childElementCount) {
          const header = singleProfile ? section.firstElementChild : card.firstElementChild;
          header.append(badges);
        }
      }
      if (!showOwner) card.classList.add("weapon-mode--unnamed");
      const tables = presentation ? document.createElement("div") : card;
      if (presentation) {
        tables.className = "weapon-mode-tables";
        card.append(tables);
      }

      const statTable = document.createElement("table");
      statTable.className = "data-table--compact data-table--profile weapon-statline";
      const statCaption = document.createElement("caption");
      statCaption.className = "sr-only";
      statCaption.textContent = `${profileTitle} statistics`;
      statTable.innerHTML = "<thead><tr><th class=\"table-column--descriptor\" scope=\"col\">Ammunition</th><th class=\"table-column--metric\" scope=\"col\">B</th><th class=\"table-column--metric\" scope=\"col\">PS</th><th class=\"table-column--metric\" scope=\"col\">Saving</th></tr></thead>";
      statTable.prepend(statCaption);
      const statRow = document.createElement("tr");
      if (!presentation) {
        statTable.classList.add("data-table--stacked");
        statRow.classList.add("table-row--stacked");
      }
      const ruleReferences = Array.isArray(profile.rule_references)
        ? profile.rule_references : [];
      const ammunitionRule = ruleReferences.find((reference) => (
        reference.kind === "ammunition" && ruleReferenceHref(reference.public_reference)
      ));
      const saving = weaponSavingDisplay(profile);
      for (const [statLabel, value, role] of [
        ["Ammunition", profile.ammunition, "descriptor"],
        ["B", profile.burst, "metric"],
        ["PS", profile.damage, "metric"],
        ["Saving", saving, "metric"],
      ]) {
        const cell = document.createElement("td");
        cell.className = `table-column--${role}`;
        cell.dataset.label = statLabel;
        if (statLabel === "Ammunition") {
          appendWeaponAmmunition(cell, profile, ammunitionRule?.public_reference);
        } else {
          cell.textContent = text(value);
        }
        statRow.append(cell);
      }
      const statBody = document.createElement("tbody");
      statBody.append(statRow);
      statTable.append(statBody);
      tables.append(tableViewport(statTable));
      if (catalog === "weapons") {
        if (profile.profile_citations?.length || profileCitationsAvailable === false) {
          const citations = profile.profile_citations?.length ? profile.profile_citations : [null];
          if (presentation) {
            for (const citation of citations) {
              chartEntries.push({
                citation, key: profileKey,
                owner: variant.name === presentation.name ? profileTitle : owner,
              });
            }
          } else {
            sources.append(rulesCitationList(profile.profile_citations || [], {
              label: "Weapon Chart: ",
            }));
          }
        }
      }

      const modifiers = rangeBands.map((maximum) => rangeModifier(profile.ranges, maximum));
      if (modifiers.some(Boolean)) {
        const rangeTable = document.createElement("table");
        rangeTable.className = "data-table--compact weapon-ranges";
        const rangeCaption = document.createElement("caption");
        rangeCaption.className = "sr-only";
        rangeCaption.textContent = `${profileTitle} range modifiers`;
        const rangeHeader = document.createElement("thead");
        const headerRow = document.createElement("tr");
        for (const maximum of rangeBands) {
          const cell = document.createElement("th");
          cell.scope = "col";
          cell.className = "table-column--metric";
          cell.textContent = rangeBandLabel(maximum);
          headerRow.append(cell);
        }
        rangeHeader.append(headerRow);
        const rangeBody = document.createElement("tbody");
        const rangeRow = document.createElement("tr");
        for (const [index, maximum] of rangeBands.entries()) {
          const cell = document.createElement("td");
          cell.className = "table-column--metric";
          cell.dataset.label = rangeBandLabel(maximum);
          const modifier = modifiers[index];
          cell.textContent = modifier;
          if (rangeModifierClasses[modifier]) cell.classList.add(rangeModifierClasses[modifier]);
          rangeRow.append(cell);
        }
        rangeBody.append(rangeRow);
        rangeTable.append(rangeCaption, rangeHeader, rangeBody);
        tables.append(tableViewport(rangeTable));
      }

      if (profile.profile) {
        const profileRow = document.createElement("div");
        profileRow.className = "weapon-data-row";
        const profileHeading = document.createElement("h5");
        profileHeading.className = "weapon-data-heading";
        profileHeading.textContent = "Profile";
        const profileStats = document.createElement("p");
        profileStats.className = "weapon-data-value";
        profileStats.textContent = profile.profile;
        profileRow.append(profileHeading, profileStats);
        card.append(profileRow);
      }

      for (const [heading, properties] of Object.entries(propertyGroups)) {
        if (!properties.length || (presentation && heading === "Traits")) continue;
        const propertiesRow = document.createElement("div");
        propertiesRow.className = "weapon-data-row";
        const propertiesHeading = document.createElement("h5");
        propertiesHeading.className = "weapon-data-heading";
        propertiesHeading.textContent = heading;
        const propertiesText = document.createElement("p");
        propertiesText.className = "weapon-data-value";
        propertiesText.append(weaponTraitLinks(properties, heading !== "States"));
        propertiesRow.append(propertiesHeading, propertiesText);
        card.append(propertiesRow);
      }
      if (catalog === "weapons" || catalog === "equipment") {
        const footnotes = weaponFootnoteRow(profile, weaponRules, weaponSlug);
        if (footnotes) sources.append(footnotes);
      }
      if (profile.rules?.length) {
        if (presentation) {
          for (const rule of profile.rules) {
            appendWeaponRule(rule, presentation, { owner, destination: supplements });
          }
        } else {
          supplements.append(rulesReferenceSection(profile.rules, "Mode rules"));
        }
      }
      const sourceTraitSlugs = new Set(traitReferences.map((trait) => trait.slug));
      const relatedRules = ruleReferences.filter((reference) => (
        reference.kind !== "ammunition"
        && !(reference.kind === "trait" && sourceTraitSlugs.has(reference.id.slice(6)))
      ));
      if (relatedRules.length) {
        const row = document.createElement("div");
        row.className = "weapon-data-row";
        const heading = document.createElement("h5");
        heading.className = "weapon-data-heading";
        heading.textContent = "Related rules";
        const links = document.createElement("p");
        links.className = "weapon-data-value";
        for (const [index, reference] of relatedRules.entries()) {
          if (index) links.append(" · ");
          const link = document.createElement("a");
          link.href = ruleReferenceHref(reference.public_reference);
          link.textContent = reference.name;
          links.append(link);
        }
        row.append(heading, links);
        relations.append(row);
      }
      if (presentation) {
        for (const [group, destination] of [
          [supplements, presentation.supplements],
          [sources, presentation.sources],
          [relations, presentation.relations],
        ]) {
          if (group.childElementCount > 1) destination.push(group);
        }
      }
      variantSection.append(card);
    }
    section.append(variantSection);
  }
  if (presentation) {
    presentation.sources.unshift(...weaponChartSources(chartEntries, profileIndex));
  }
  return section;
}

function usageSections(item) {
  return [...(item.variants || [])]
    .sort((a, b) => label(item, a).localeCompare(label(item, b), undefined, { numeric: true }))
    .map((variant) => {
      const section = document.createElement("details");
      section.className = "surface surface--clipped content-frame army-profile";
      const summary = document.createElement("summary");
      summary.className = "surface-titlebar surface-titlebar--subtle army-profile-title";
      const title = document.createElement("h2");
      const variantTitle = label(item, variant);
      title.textContent = catalog === "weapons" && variantTitle === item.name
        ? (item.variants.length === 1 ? "Uses" : "Base variant") : variantTitle;
      const count = document.createElement("span");
      count.className = "section-index";
      const semanticLabel = sourceVariantLabel(variant);
      const unitCount = `${variant.units.length} ${variant.units.length === 1 ? "unit" : "units"}`;
      const summaryParts = [semanticLabel, unitCount].filter(Boolean);
      count.textContent = summaryParts.join(" · ");
      summary.append(title, count);
      section.append(summary);
      section.addEventListener("toggle", () => {
        if (!section.open || section.dataset.loaded) return;
        const table = document.createElement("table");
        table.className = "data-table--compact data-table--listing data-table--unit-list data-table--unit-usage data-table--interactive";
        table.innerHTML = "<caption class=\"sr-only\">Units using this variant</caption><thead><tr><th class=\"table-column--primary\" scope=\"col\">Unit</th><th class=\"table-column--descriptor\" scope=\"col\">Armies</th><th class=\"id-column table-column--technical\" scope=\"col\">ID</th></tr></thead>";
        const body = document.createElement("tbody");
        renderUnitRows(body, variant.units);
        table.append(body);
        section.append(tableViewport(table));
        section.dataset.loaded = "true";
      });
      return section;
    });
}

function usageSectionGroup(sections) {
  const group = document.createElement("section");
  group.className = "detail-group usage-section-group";
  if (catalog === "weapons" && sections.length > 1) {
    const heading = document.createElement("h2");
    heading.className = "detail-heading";
    heading.textContent = "Uses";
    group.append(heading);
  }
  group.append(...sections);
  return group;
}

function traitUsageSectionGroup(item) {
  const group = document.createElement("section");
  group.className = "detail-group usage-section-group";
  const groups = new Map();
  for (const variant of item.variants) {
    const catalogName = variant.catalog || "other";
    if (!groups.has(catalogName)) groups.set(catalogName, []);
    groups.get(catalogName).push(variant);
  }
  for (const [catalogName, variants] of [...groups.entries()].sort(([left], [right]) => left.localeCompare(right))) {
    const title = document.createElement("h3");
    title.className = "trait-catalog-heading";
    title.textContent = catalogName[0].toUpperCase() + catalogName.slice(1);
    group.append(title, ...usageSections({ ...item, variants }));
  }
  return group;
}


function hackingProgramsSection(programs) {
  const section = document.createElement("section");
  section.className = "detail-group";
  const heading = document.createElement("h2");
  heading.className = "detail-heading";
  heading.textContent = "Baseline Hacking Programs";
  const list = document.createElement("ul");
  list.className = "detail-list";
  for (const program of programs) {
    const item = document.createElement("li");
    const link = document.createElement("a");
    link.href = `/hacking-programs/${encodeURIComponent(program.slug || program.id)}`;
    link.textContent = program.name;
    item.append(link);
    list.append(item);
  }
  section.append(heading, list);
  return section;
}

function referenceOnlyVariantsSection(rules) {
  const section = rulesReferenceSection(rules, "Other variant references", {
    includeLocationDetails: true,
  });
  const note = document.createElement("p");
  note.className = "detail-copy";
  note.textContent = "These variants are not listed for this Equipment in the current Army data. "
    + "The references do not imply Unit availability. Family sources may describe the parent "
    + "Equipment rather than confirm every named combination.";
  section.firstElementChild.after(note);
  return section;
}

function render(item) {
  displayedItem = item;
  document.title = `${item.name} · InfinityDB`;
  name.firstChild.textContent = item.name;
  if (traitWikiLink) {
    traitWikiLink.hidden = !item.wiki;
    if (item.wiki) traitWikiLink.href = item.wiki;
  }
  if (meta) {
    const categories = (item.categories || []).map((category) => category.name).join(", ");
    if (item.wiki) {
      const link = document.createElement("a");
      link.href = item.wiki;
      link.target = "_blank";
      link.rel = "noopener noreferrer";
      link.textContent = displayWikiUrl(item.wiki);
      meta.replaceChildren(link);
      if (categories) meta.append(` · ${categories}`);
    } else {
      const domain = catalog === "equipment"
        ? "Equipment"
        : catalog === "weapons"
          ? "Weapon"
          : "Weapon trait";
      meta.textContent = `${domain} #${item.id}${categories ? ` · ${categories}` : ""}`;
    }
  }
  const sections = usageSections(item);
  const context = restrictionsData && ["equipment", "states"].includes(catalog)
    ? restrictionsContextSection(restrictionsData, (item.rules || []).map((rule) => rule.id))
    : null;
  const variantRules = gameplayVariantRules(item.variants, {
    includeSourceSummaries: catalog === "equipment",
  });
  const levelEffects = levelEffectsSection(item.rules);
  const weaponPresentation = {
    name: item.name, description: null, supplements: [], sources: [], relations: [], ruleIds: new Set(),
  };
  const profiles = catalog === "weapons" && item.weapon_variants?.length
    ? weaponVariants(item.weapon_variants, item.profile_citations_available, item.rules || [], item.slug, weaponPresentation) : null;
  // Named Mines need their specific Weapon Chart profile before the long
  // shared family reference. Chest Mine does not use that family rule.
  const mineFamily = catalog === "weapons"
    && item.rules?.some((rule) => rule.id === "weapon:mines");
  const rules = mineFamily
    ? [...item.rules].sort((a, b) => Number(a.id === "weapon:mines") - Number(b.id === "weapon:mines"))
    : item.rules;
  if (catalog === "weapons") {
    const primary = (rules || []).find((rule) => rule.id === `weapon:${item.slug}`)
      || (rules || []).find((rule) => rule.name === item.name);
    if (primary) appendWeaponRule(primary, weaponPresentation, { primary: true });
    if (!weaponPresentation.description) {
      const description = document.createElement("div");
      description.className = "reference-description weapon-description";
      description.append(weaponProfileDescription(item));
      weaponPresentation.description = description;
    }
    for (const rule of rules || []) {
      if (rule !== primary) appendWeaponRule(rule, weaponPresentation);
    }
    for (const rule of variantRules) appendWeaponRule(rule, weaponPresentation);
  }
  const modeSupplements = weaponPageSection("Additional rules", "weapon-supplements", weaponPresentation.supplements);
  const modeSources = weaponPageSection("Sources", "weapon-sources", weaponPresentation.sources);
  const modeRelations = weaponPageSection("Related rules", "weapon-relations", weaponPresentation.relations);
  const comparisons = comparisonSection(item.comparisons, "h2", item.name);
  const comparisonGrid = document.createElement("div");
  comparisonGrid.className = "rule-comparison-grid";
  if (comparisons) comparisonGrid.append(comparisons);
  if (modeRelations) comparisonGrid.append(modeRelations);
  content.replaceChildren(
    ...(catalog === "weapons" ? [weaponPresentation.description] : []),
    ...(profiles ? [profiles] : []),
    ...(catalog === "weapons" && item.special_profile ? [specialWeaponProfile(item.special_profile)] : []),
    ...(catalog !== "weapons" && rules?.length ? [rulesReferenceSection(rules, "Rules reference", {
      pageTitle: catalog === "weapons" ? item.name : null,
    })] : []),
    ...(modeSupplements ? [modeSupplements] : []),
    ...(catalog === "weapons" && comparisonGrid.childElementCount ? [comparisonGrid] : comparisons ? [comparisons] : []),
    ...(context ? [context] : []),
    ...(levelEffects ? [levelEffects] : []),
    ...(catalog !== "weapons" && variantRules.length ? [rulesReferenceSection(variantRules, "Variant rules")] : []),
    ...(catalog === "equipment" && item.reference_only_variants?.length
      ? [referenceOnlyVariantsSection(item.reference_only_variants)] : []),
    ...(catalog === "traits" && item.description && !item.rules?.length
      ? [traitDescription(item.description)] : []),
    ...(catalog === "equipment" && item.profiles?.length
      ? [weaponVariants([{ id: item.id, name: item.name, profiles: item.profiles }], null, item.rules || [], item.slug)] : []),
    ...(catalog === "equipment" && item.hacking_programs?.length
      ? [hackingProgramsSection(item.hacking_programs)] : []),
    ...(catalog === "equipment" && exactUsage
      ? [exactVariantUsageSection(exactUsage, currentItem || item)].filter(Boolean) : []),
    ...(catalog === "weapons" && faqItems.length ? [faqRulingsSection(faqItems)] : []),
    ...(sections.length ? [catalog === "traits" ? traitUsageSectionGroup(item) : usageSectionGroup(sections)] : []),
    ...(catalog !== "weapons" && faqItems.length ? [faqRulingsSection(faqItems)] : []),
    ...(modeSources ? [modeSources] : []),
  );
  content.hidden = false;
  status.hidden = true;
}

if (["equipment", "states"].includes(catalog)) {
  getRestrictionsReference(pageController.signal).then((data) => {
    if (pageController.signal.aborted) return;
    restrictionsData = data;
    if (displayedItem) render(displayedItem);
  }).catch((error) => {
    if (error.name !== "AbortError") console.error("Restrictions chart unavailable", error);
  });
}

// Rule cards arrive after the initial document fragment navigation. Restore
// that target once the catalog API response has rendered the card.
function revealHashTarget() {
  if (!window.location.hash) return;
  let targetId;
  try {
    targetId = decodeURIComponent(window.location.hash.slice(1));
  } catch {
    return;
  }
  const target = document.getElementById(targetId);
  if (!target || !content.contains(target)) return;
  target.scrollIntoView({ block: "start" });
}

document.addEventListener(
  "infinity:beforenavigation",
  () => pageController.abort(),
  { once: true },
);
window.addEventListener("hashchange", revealHashTarget, { signal: pageController.signal });
window.addEventListener("distanceunitchange", () => {
  if (displayedItem && catalog === "weapons") render(displayedItem);
}, { signal: pageController.signal });

function renderVisibleItem() {
  if (!currentItem || !visibility || pageController.signal.aborted) return;
  if (visibility.error) {
    displayedItem = undefined;
    content.hidden = true;
    status.hidden = false;
    status.textContent = "Could not load Unit availability. Please try again.";
    console.error("Could not load Unit availability", visibility.error);
    return;
  }
  const firstRender = !displayedItem;
  render(visibility.ids === null ? currentItem : withVisibleUnits(currentItem, visibility.ids));
  if (firstRender) requestAnimationFrame(revealHashTarget);
}

getCatalogItem(catalog, itemId, pageController.signal).then((item) => {
  if (pageController.signal.aborted) return;
  currentItem = item;
  if (catalog === "states") renderVisibleItem();
  else observeVisibleUnitIds(optionalUnitFilters, pageController.signal, (result) => {
    visibility = result;
    renderVisibleItem();
  });
  if (["equipment", "traits", "states"].includes(catalog)) {
    const prefix = { equipment: "equipment", traits: "trait", states: "state" }[catalog];
    const topicId = item.rules?.find((rule) => rule.id?.startsWith(`${prefix}:`))?.id
      || `${prefix}:${itemId}`;
    if (catalog === "equipment") {
      loadExactVariantUsage(item, "equipment", pageController.signal, (payload) => {
        exactUsage = payload;
        if (displayedItem) render(displayedItem);
      });
    }
    fetchReviewedFaqRulings(topicId, { signal: pageController.signal })
      .then((payload) => {
        if (pageController.signal.aborted) return;
        faqItems = payload.items || [];
        if (faqItems.length && displayedItem) render(displayedItem);
      })
      .catch((error) => {
        if (error.name !== "AbortError") console.error("Could not load FAQ clarifications", error);
      });
  }
}).catch((error) => {
  if (error.name === "AbortError") return;
  name.firstChild.textContent = "Item unavailable";
  status.textContent = referenceLoadMessage(error, "item");
  console.error("Could not load catalog detail", error);
});
