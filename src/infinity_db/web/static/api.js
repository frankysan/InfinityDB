import { getJson } from "./api-transport.js";

/** Same-origin application API. Page modules do not need to know transport details. */
export async function visibleUnitIds(optionalFilters, signal) {
  const filters = new URLSearchParams();
  for (const [name, enabled] of Object.entries(optionalFilters)) {
    if (enabled) filters.set(name, "1");
  }
  const payload = await getJson(`/api/visible-unit-ids?${filters}`, signal);
  return new Set(payload.ids);
}

/** Refresh catalog visibility on preference changes; ignore superseded requests. */
export function observeVisibleUnitIds(getFilters, signal, onChange) {
  let generation = 0;
  function refresh() {
    const request = ++generation;
    onChange(null);
    visibleUnitIds(getFilters(), signal).then((ids) => {
      if (!signal.aborted && request === generation) onChange({ ids });
    }).catch((error) => {
      if (!signal.aborted && request === generation && error.name !== "AbortError") {
        onChange({ error });
      }
    });
  }
  window.addEventListener("optionalunitschange", refresh, { signal });
  refresh();
}

export function getArmies(signal) {
  return getJson("/api/armies", signal);
}

export function getFireteamArmies(signal) {
  return getJson("/api/fireteams", signal);
}

export function getFireteamChart(armyId, signal) {
  const params = new URLSearchParams({ army_id: armyId });
  return getJson(`/api/fireteams?${params}`, signal);
}

export function getFaqRulings(topicId, context, signal) {
  const params = new URLSearchParams({ topic_id: topicId, ...context });
  return getJson(`/api/faq-rulings?${params}`, signal);
}

/** Season selection alone never opts a player into tournament or Extra rules. */
export function getSeasonPolicies(seasonId, revision, context, signal) {
  const params = new URLSearchParams({
    season_id: seasonId,
    season_revision: revision,
  });
  if (context) params.set("context", context);
  return getJson(`/api/season-policies?${params}`, signal);
}

export function getOrdersAros(signal, scenario = "") {
  const params = new URLSearchParams();
  if (scenario) params.set("scenario", scenario);
  return getJson(`/api/orders-aros${params.size ? `?${params}` : ""}`, signal);
}

export function getCatalogItems(catalog, signal) {
  return getJson(`/api/${encodeURIComponent(catalog)}`, signal);
}

export function getCatalogItem(catalog, itemId, signal) {
  return getJson(`/api/${encodeURIComponent(catalog)}/${encodeURIComponent(itemId)}`, signal);
}

export function getVariantUsage(recordId, signal) {
  return getJson(`/api/variant-usage?${new URLSearchParams({ record_id: recordId })}`, signal);
}

/** Keep source-specific rule groups distinct while sharing one page section. */
export async function getVariantUsages(recordIds, signal) {
  const payloads = await Promise.all(recordIds.map((recordId) => getVariantUsage(recordId, signal)));
  if (!payloads.length) return null;
  const fingerprint = JSON.stringify(payloads[0].sourceSnapshot);
  if (payloads.some((payload) => payload.scope !== "exact-reviewed-source-variants"
      || JSON.stringify(payload.sourceSnapshot) !== fingerprint)) {
    throw new Error("Inconsistent reviewed variant usage publication");
  }
  return {
    ...payloads[0],
    items: payloads.flatMap((payload) => payload.items).sort(
      (left, right) => left.variantKey.localeCompare(right.variantKey),
    ),
  };
}

export function getUnitFilters(signal) {
  return getJson("/api/unit-filters?catalogs=1", signal);
}

export function getUnitProfileHelp(signal) {
  return getJson("/api/unit-profile-help", signal);
}

export function getSkillExtras(signal) {
  return getJson("/api/skill-extras", signal);
}

export function getVersion(signal) {
  return getJson("/api/version", signal);
}

export function getSearchResults(query, signal, { limit } = {}) {
  const params = new URLSearchParams({ q: query });
  if (limit !== undefined) params.set("limit", String(limit));
  return getJson(`/api/search?${params}`, signal);
}

export function getGlossary(signal) {
  return getJson("/api/glossary", signal);
}

export function getRestrictionsReference(signal) {
  return getJson("/api/restrictions/chart", signal);
}

export function getScenarios(signal, { collection = "", revision = "" } = {}) {
  const params = new URLSearchParams();
  if (collection) params.set("collection", collection);
  if (revision) params.set("revision", revision);
  const query = params.toString();
  return getJson(`/api/scenarios${query ? `?${query}` : ""}`, signal);
}

export function getScenario(scenarioId, armyPoints, signal, { collection = "", revision = "" } = {}) {
  const params = new URLSearchParams();
  if (armyPoints != null) params.set("army_points", String(armyPoints));
  if (collection) params.set("collection", collection);
  if (revision) params.set("revision", revision);
  return getJson(`/api/scenarios/${encodeURIComponent(scenarioId)}?${params}`, signal);
}

export function getUnits({ armyId, declaredFactionId, search, skillId, specialist, equipmentId, weaponId, troopType, classification, characteristic, andFilters, notFilters, matchingScope, ava, avaMin, avaMax, points, pointsMin, pointsMax, swc, swcMin, swcMax, limit, offset, mercs, specops, teamops, reinforcement, descending, extended }, signal) {
  const params = new URLSearchParams({
    limit: String(limit), offset: String(offset), counts: matchingScope ? "prospective" : "1",
  });
  if (armyId) params.set("army_id", armyId);
  if (declaredFactionId) params.set("declared_faction_id", declaredFactionId);
  if (search) params.set("search", search);
  if (skillId) params.set("skill_id", skillId);
  if (specialist) params.set("specialist", specialist);
  if (equipmentId) params.set("equipment_id", equipmentId);
  if (weaponId) params.set("weapon_id", weaponId);
  if (troopType) params.set("troop_type", troopType);
  if (classification) params.set("classification", classification);
  if (characteristic) params.set("characteristic", characteristic);
  if (andFilters) params.set("and_filters", andFilters);
  if (notFilters) params.set("not_filters", notFilters);
  if (matchingScope) params.set("matching_scope", matchingScope);
  if (ava) params.set("ava", ava);
  if (avaMin) params.set("ava_min", avaMin);
  if (avaMax) params.set("ava_max", avaMax);
  if (points) params.set("points", points);
  if (pointsMin) params.set("points_min", pointsMin);
  if (pointsMax) params.set("points_max", pointsMax);
  if (swc) params.set("swc", swc);
  if (swcMin) params.set("swc_min", swcMin);
  if (swcMax) params.set("swc_max", swcMax);
  if (mercs) params.set("mercs", "1");
  if (specops) params.set("specops", "1");
  if (teamops) params.set("teamops", "1");
  if (reinforcement) params.set("reinforcement", "1");
  if (descending) params.set("order", "desc");
  if (extended) {
    params.set("extended", "1");
    params.set("view", "explorer");
  }
  return getJson(`/api/units?${params}`, signal);
}

export function getUnit(
  unitIdentifier,
  { optionalFilters = {}, armyId = "", includeHistory = true, view = "detail" } = {},
  signal,
) {
  const params = new URLSearchParams();
  for (const key of ["mercs", "specops", "teamops", "reinforcement"]) {
    params.set(key, optionalFilters[key] === false ? "0" : "1");
  }
  if (armyId) params.set("army_id", armyId);
  if (!includeHistory) params.set("history", "0");
  if (view !== "detail") params.set("view", view);
  const query = params.toString();
  return getJson(`/api/units/${encodeURIComponent(unitIdentifier)}${query ? `?${query}` : ""}`, signal);
}
