import { getGlossary } from "./api.js";
import { appendMaintainedText } from "./maintained-text.js";
import { rulesCitationList } from "./rules-reference.js";
import { silhouetteReferenceSet } from "./silhouette-diagrams.js";
import { readShareState, shareStateHref, writeShareState } from "./share-state.js";
import { createPanelSwitcher, referenceLoadMessage } from "./view-components.js";

const byId = (id) => document.getElementById(id);
const elements = {
  search: byId("glossary-search"),
  count: byId("glossary-count"),
  results: byId("glossary-results"),
  loading: byId("glossary-loading"),
  error: byId("glossary-error"),
  errorMessage: byId("glossary-error-message"),
  empty: byId("glossary-empty"),
  list: byId("glossary-list"),
};
const controller = new AbortController();
let query = readShareState("glossary").params.get("q")?.trim().slice(0, 200) || "";

let items;
let searchTimer;

const show = createPanelSwitcher({
  container: elements.results,
  loading: elements.loading,
  panels: [elements.loading, elements.error, elements.empty, elements.list],
});

function anchorId(item) {
  return item.id.replaceAll(":", "-");
}

function matches(item, needle) {
  if (!needle) return true;
  const values = [item.name, item.domain, item.description, ...(item.aliases || [])];
  return values.some((value) => String(value || "").toLocaleLowerCase().includes(needle));
}

function entryNode(item) {
  const article = document.createElement("article");
  article.className = "divided-list-item glossary-entry";
  article.id = anchorId(item);
  article.tabIndex = -1;
  article.dataset.kind = item.kind;

  const header = document.createElement("header");
  header.className = "surface-titlebar surface-titlebar--baseline glossary-entry-header";
  const title = document.createElement("h3");
  title.className = "surface-title";
  if (item.embedded) {
    title.textContent = item.name;
  } else {
    const link = document.createElement("a");
    link.href = item.href;
    link.textContent = item.name;
    title.append(link);
  }
  const domain = document.createElement("span");
  domain.className = "badge glossary-domain";
  domain.textContent = item.domain;
  header.append(title, domain);

  const description = document.createElement("p");
  description.className = "detail-copy glossary-description";
  appendMaintainedText(description, item.description_tokens, item.description);
  article.append(header, description);

  if (item.related_href) {
    const context = document.createElement("p");
    const link = document.createElement("a");
    link.href = item.share_state
      ? shareStateHref(item.related_href, item.share_state.schema, item.share_state.values)
      : item.related_href;
    link.textContent = item.share_state ? "View matching Units" : "View reference";
    context.append(link);
    article.append(context);
  }

  if (item.embedded && Array.isArray(item.citations)) {
    article.append(rulesCitationList(item.citations, {
      discloseArchive: true, includeLocationDetails: true,
    }));
  }

  if (Array.isArray(item.origins) && item.origins.length) {
    const origins = document.createElement("p");
    origins.className = "detail-source glossary-property-origins";
    origins.append("Rules origins: ");
    for (const [index, origin] of item.origins.entries()) {
      if (index) origins.append(" · ");
      origins.append(origin.domain + " (" + origin.role.replaceAll("-", " ") + "): ");
      const reference = origin.public_reference;
      const href = reference?.href || (reference?.catalog && reference?.id
        ? "/" + reference.catalog + "/" + encodeURIComponent(reference.id) : null);
      if (href) {
        const link = document.createElement("a");
        link.href = href;
        link.textContent = origin.name;
        origins.append(link);
      } else {
        origins.append(origin.sourceSection || origin.name);
      }
    }
    article.append(origins);
  }

  if (item.id === "attribute:s") article.append(silhouetteReferenceSet());

  if (item.aliases?.length) {
    const aliases = document.createElement("p");
    aliases.className = "detail-source glossary-aliases";
    aliases.textContent = `Also: ${item.aliases.join(", ")}`;
    article.append(aliases);
  }

  const identifier = document.createElement("p");
  identifier.className = "detail-source developer-only";
  identifier.textContent = item.id;
  article.append(identifier);
  return article;
}

function revealHashTarget() {
  if (!window.location.hash) return;
  const target = document.getElementById(decodeURIComponent(window.location.hash.slice(1)));
  if (!target || target.hidden) return;
  target.scrollIntoView({ block: "start" });
  target.focus?.({ preventScroll: true });
}

function render({ reveal = false } = {}) {
  const needle = query.toLocaleLowerCase();
  const visible = items.filter((item) => matches(item, needle));
  elements.count.textContent = `${visible.length.toLocaleString()} term${visible.length === 1 ? "" : "s"}`;
  const visibleIds = new Set(visible.map(anchorId));
  for (const node of [...elements.list.children]) {
    if (!visibleIds.has(node.id)) node.remove();
  }
  // The source order is stable. Retain matching entries in place so a pending
  // filter cannot discard a user's focused result before keyboard activation.
  let next = elements.list.firstElementChild;
  for (const item of visible) {
    if (next?.id === anchorId(item)) {
      next = next.nextElementSibling;
    } else {
      elements.list.insertBefore(entryNode(item), next);
    }
  }
  if (!visible.length) return show(elements.empty);
  show(elements.list);
  if (reveal) requestAnimationFrame(() => {
    if (!controller.signal.aborted && document.activeElement !== elements.search) revealHashTarget();
  });
}

async function load() {
  show(elements.loading);
  try {
    const payload = await getGlossary(controller.signal);
    if (controller.signal.aborted) return;
    items = payload.items;
    render({ reveal: true });
  } catch (error) {
    if (error.name === "AbortError") return;
    elements.errorMessage.textContent = referenceLoadMessage(error, "glossary");
    console.error("Could not load glossary", error);
    show(elements.error);
  }
}

elements.search.value = query;
writeShareState("glossary", query ? { q: query } : {}, { replace: true });
function applySearch() {
  clearTimeout(searchTimer);
  const nextQuery = elements.search.value.trim().slice(0, 200);
  if (nextQuery === query) return;
  query = nextQuery;
  writeShareState("glossary", query ? { q: query } : {}, { replace: true });
  if (items) render();
}
function scheduleSearch(event) {
  clearTimeout(searchTimer);
  if (!event.isComposing) searchTimer = setTimeout(applySearch, 150);
}
elements.search.addEventListener("input", scheduleSearch);
elements.search.addEventListener("compositionend", scheduleSearch);
elements.search.form?.addEventListener("submit", (event) => {
  event.preventDefault();
  applySearch();
});
document.addEventListener("infinity:beforenavigation", () => {
  clearTimeout(searchTimer);
  controller.abort();
}, { once: true });
window.addEventListener("hashchange", revealHashTarget);
load();
