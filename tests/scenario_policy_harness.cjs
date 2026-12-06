const assert = require("node:assert/strict");
const fs = require("node:fs");
const vm = require("node:vm");

const source = process.argv[2];
if (!source) throw new Error("Missing scenario script");
class Element extends EventTarget {
  constructor(tag = "div") {
    super();
    this.tag = tag;
    this.children = [];
    this.value = "";
    this.hidden = false;
    this.dataset = {};
    this.classList = { add() {} };
  }
  append(...nodes) { this.children.push(...nodes); }
  replaceChildren(...nodes) { this.children = nodes; }
}
const elements = new Map();
const document = new EventTarget();
document.getElementById = (id) => {
  if (!elements.has(id)) elements.set(id, new Element());
  return elements.get(id);
};
document.createElement = (tag) => new Element(tag);
document.createTextNode = (text) => text;
const window = new EventTarget();
window.location = { pathname: "/scenarios/battleground" };
const requests = [];
const context = vm.createContext({
  document,
  window,
  AbortController,
  URLSearchParams,
  encodeURIComponent,
  getScenarios: () => new Promise(() => {}),
  getSeasonPolicies: (season, revision, mode, signal) => new Promise((resolve) => {
    requests.push({ season, revision, mode, signal, resolve });
  }),
  readShareState: () => ({ params: new URLSearchParams(), source: "none" }),
  createPanelSwitcher: () => () => {},
  rulesReferenceArticle: (rule, options) => {
    const card = new Element("article");
    card.presentation = options.presentation;
    card.textContent = rule.name;
    return card;
  },
});
vm.runInContext(fs.readFileSync(source, "utf8").replace(/^import .*;$/gm, ""), context);

const item = {
  publication: {
    collection_id: "its-18", revision: "2026.09.11",
    collection_title: "ITS Season 18: Overheat",
  },
};
const settle = () => new Promise((resolve) => setImmediate(resolve));
const policy = (title) => ({
  title,
  target: { recordId: "skill:infinity-spec-ops", name: "Infinity Spec-Ops" },
  effect: { text: "Prohibited in this play context" },
  citations: [{
    page: 27, section: "Spec-Ops",
    sourceUrl: "https://experience.corvusbelli.com/en/infinity/its-rules",
  }],
});

async function run() {
  context.controller = new AbortController();
  context.item = {
    ...item,
    season_rules: [
      { name: "Civilians", kind: "rule", facts: { applicability: { context: "season" } } },
      { name: "Team-Ops", kind: "rule", facts: { applicability: { context: "team-ops-extra" } } },
    ],
  };
  const disclosure = vm.runInContext("seasonRulesSection(item, controller)", context);
  assert.equal(disclosure.tag, "details");
  assert.equal(Boolean(disclosure.open), false);
  const [summary, body] = disclosure.children;
  assert.equal(summary.children[0].textContent, "Season Rules");
  const [, general, extra] = body.children;
  assert.equal(general.children[0].textContent, "General season rules");
  assert.equal(general.children[1].children[0].textContent, "Civilians");
  assert.equal(general.children[1].children[0].presentation, "prose");
  assert.equal(extra.tag, "details");
  assert.equal(Boolean(extra.open), false);
  assert.equal(extra.children[0].children[0].textContent, "TEAM-OPS Extra");
  assert.equal(extra.children[1].children[0].textContent, "Team-Ops");
  assert.equal(requests.length, 0, "Collapsed season rules must not fetch policies");
  disclosure.open = true;
  disclosure.dispatchEvent(new Event("toggle"));
  assert.equal(requests[0].mode, "");
  requests[0].resolve({ contexts: ["official-tournament", "team-ops-extra", "empty-extra"] });
  await settle();
  assert.deepEqual(requests.slice(1).map(({ mode }) => mode),
    ["official-tournament", "team-ops-extra", "empty-extra"]);
  for (const request of requests) {
    assert.equal(request.season, "its-18");
    assert.equal(request.revision, "2026.09.11");
    assert.equal(request.signal, context.controller.signal);
  }
  requests[1].resolve({ items: [policy("Tournament restriction"), policy("Second tournament rule")] });
  requests[2].resolve({ items: [policy("TEAM-OPS restriction")] });
  requests[3].resolve({ items: [] });
  await settle();
  assert.equal(body.children.length, 4, "No duplicate or empty context panels");
  const tournament = body.children[3];
  assert.equal(tournament.tag, "details");
  assert.equal(tournament.children[0].children[0].textContent, "Official tournament rules");
  const tournamentPolicies = tournament.children[1].children[0];
  assert.equal(tournamentPolicies.children[0].textContent, "Contextual policies");
  assert.equal(tournamentPolicies.children[1].children[0].textContent, "Tournament restriction");
  assert.equal(tournamentPolicies.children[2].children[0].textContent, "Second tournament rule");
  const extraPolicy = extra.children[1].children[1].children[1];
  assert.equal(extraPolicy.children[0].textContent, "TEAM-OPS restriction");
  assert.equal(extraPolicy.children[2].children[1].href, "/skills/infinity-spec-ops");
  assert.match(extraPolicy.children[3].children[1].textContent, /p\. 27/);
  disclosure.open = false;
  disclosure.dispatchEvent(new Event("toggle"));
  disclosure.open = true;
  disclosure.dispatchEvent(new Event("toggle"));
  assert.equal(requests.length, 4, "Reopening must not duplicate requests");

  context.controller = new AbortController();
  const abandoned = vm.runInContext("seasonRulesSection(item, controller)", context);
  abandoned.open = true;
  abandoned.dispatchEvent(new Event("toggle"));
  requests[4].resolve({ contexts: ["team-ops-extra"] });
  await settle();
  context.controller.abort();
  requests[5].resolve({ items: [policy("Late restriction")] });
  await settle();
  assert.equal(abandoned.children[1].children[2].children[1].children.length, 1);
  context.controller = new AbortController();
  const obsolete = vm.runInContext("seasonRulesSection(item, controller)", context);
  context.controller.abort();
  obsolete.open = true;
  obsolete.dispatchEvent(new Event("toggle"));
  assert.equal(requests.length, 6, "Aborted disclosures must not start requests");
  assert.equal(vm.runInContext(
    "seasonRulesSection({publication:{collection_id:'n5-core'}}, controller)", context,
  ), null);
  fs.writeSync(1, "scenario ITS context cards: passed\n");
}

run().catch((error) => {
  console.error(error);
  process.exitCode = 1;
});
