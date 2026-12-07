const assert = require("node:assert/strict");
const fs = require("node:fs");
const vm = require("node:vm");
const path = require("node:path");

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
    this.classList = {
      add() {},
      replace: (oldName, newName) => {
        this.className = this.className.split(" ").map(
          (name) => name === oldName ? newName : name
        ).join(" ");
      },
    };
  }
  append(...nodes) { this.children.push(...nodes); }
  replaceChildren(...nodes) { this.children = nodes; }
}
const nodes = new Map();
const document = new EventTarget();
document.getElementById = (id) => {
  if (!nodes.has(id)) nodes.set(id, new Element());
  return nodes.get(id);
};
document.createElement = (tag) => new Element(tag);
document.createTextNode = (text) => text;
const window = new EventTarget();
window.location = { pathname: "/scenarios/double-bind" };
const context = vm.createContext({
  document, window, AbortController, URLSearchParams, encodeURIComponent,
  appendMaintainedText: (node, _tokens, fallback) => node.append(fallback),
  ruleTag: (label, kind, options = {}) => {
    const tag = new Element("span");
    tag.className = `rule-tag rule-tag--${kind}` + (options.variant ? ` rule-tag--${kind}-${options.variant}` : "");
    tag.textContent = label;
    return tag;
  },
  getScenarios: () => new Promise(() => {}),
  readShareState: () => ({ params: new URLSearchParams(), source: "none" }),
  createPanelSwitcher: () => () => {},
});
const objectiveSource = path.join(path.dirname(source), "scenario-objectives.js");
vm.runInContext(fs.readFileSync(objectiveSource, "utf8").replace(/^import .*;$/gm, "").replace(/^export /gm, ""), context);
vm.runInContext(fs.readFileSync(source, "utf8").replace(/^import .*;$/gm, ""), context);

const objective = (id, name) => ({
  id, name, maximumPoints: 2, timing: "end-of-game", aggregation: "exclusive",
  awards: [{ objectivePoints: 2, condition: { kind: "reviewed-prose", text: name } }],
});
context.item = {
  objectives: [
    objective("encryption-one", "Activate an Antenna"),
    objective("sabotage", "Destroy an Antenna"),
    objective("secure-vector-one", "Dominate the Zone"),
    objective("kill-more", "Kill more enemy points"),
  ],
  objective_selection: {
    firstChooser: "player-who-chose-deployment",
    selectionTiming: "when-deployment-is-chosen",
    distinctSetsRequired: true,
    sets: [
      { id: "encryption", name: "Encryption", objectiveIds: ["encryption-one"] },
      { id: "sabotage", name: "Sabotage", objectiveIds: ["sabotage"] },
      { id: "secure-vector", name: "Secure Vector", objectiveIds: ["secure-vector-one"] },
    ],
  },
};
const wrapper = vm.runInContext("objectivesSection(item)", context);
const select = wrapper.children[2].children[0];
const regions = wrapper.children[3].children;
const secondary = wrapper.children[5];
assert.equal(select.value, "", "Default should compare all Main Objective sets");
assert.equal(regions.length, 3);
assert(regions.every((region) => !region.hidden), "No Main Objective selected by default");
assert.equal(secondary.children.length, 1);
assert.equal(secondary.children[0].children[0].children[0].children[0], "Kill more enemy points");

select.value = "sabotage";
select.dispatchEvent(new Event("change"));
assert.equal(regions.filter((region) => !region.hidden).length, 1);
assert.equal(regions[1].hidden, false);
assert.equal(secondary.children.length, 1, "Secondary scoring must remain visible");

context.item = { objectives: [objective("alone", "Standard objective")] };
const ordinary = vm.runInContext("objectivesSection(item)", context);
assert.equal(ordinary.children.length, 2, "Ordinary scenarios contain only heading and grid");
const simple = ordinary.children[1].children[0];
function verifyCard(card, cap, timing, awardPoints, roundCap = null) {
  assert.equal(card.children[0].children.length, 2);
  assert.equal(card.children[0].children[1].textContent, cap);
  assert.equal(card.children[0].children[1].className, "rule-tag rule-tag--objective-points");
  const body = card.children[1];
  const tags = body.children[0].children;
  assert.equal(tags[0].textContent, timing);
  assert.equal(tags.length, roundCap ? 2 : 1);
  if (roundCap) assert.equal(tags[1].textContent, roundCap);
  const rows = body.children[1].children;
  assert.equal(rows.length, awardPoints.length);
  for (const [index, points] of awardPoints.entries()) {
    assert.equal(rows[index].children[0].tag, "strong");
    assert.equal(rows[index].children[0].textContent, `${points} OP`);
    assert.equal(rows[index].children[1], " — ");
  }
}
verifyCard(simple, "2 OP max", "End of game", [2]);
const immediate = context.objectiveCard({ ...objective("now", "Score now"), timing: "immediate" });
verifyCard(immediate, "2 OP max", "Scored immediately", [2]);
const round = context.objectiveCard({
  ...objective("round", "Score per round"), timing: "end-of-round",
  maximumPoints: 6, maximumPointsPerRound: 2,
});
verifyCard(round, "6 OP max", "End of each Game Round", [2], "2 OP max per round");
const cumulative = context.objectiveCard({ ...objective("each", "Score each"), aggregation: "cumulative" });
verifyCard(cumulative, "2 OP max", "End of game", [2]);
const exclusive = context.objectiveCard({
  ...objective("tiers", "Score tiers"), awards: [
    { objectivePoints: 2, condition: { kind: "reviewed-prose", text: "First tier" } },
    { objectivePoints: 1, condition: { kind: "reviewed-prose", text: "Second tier" } },
  ],
});
verifyCard(exclusive, "2 OP max", "End of game", [2, 1]);
context.item = { objectives: [objective("one", "First"), objective("two", "Second")] };
const shared = vm.runInContext("objectivesSection(item)", context);
assert.equal(shared.children.length, 2, "Timing must never move outside the cards");
for (const card of shared.children[1].children) verifyCard(card, "2 OP max", "End of game", [2]);
context.item.objectives[1].timing = "immediate";
const mixed = vm.runInContext("objectivesSection(item)", context);
assert.equal(mixed.children.length, 2);
verifyCard(mixed.children[1].children[0], "2 OP max", "End of game", [2]);
verifyCard(mixed.children[1].children[1], "2 OP max", "Scored immediately", [2]);
assert.equal(new Set([simple, immediate, round].map(
  (card) => card.children[1].children[0].children[0].className,
)).size, 3);
fs.writeSync(1, "scenario Main Objective selection: passed\n");
fs.writeSync(1, "scenario Main Objective selection: passed\n");
