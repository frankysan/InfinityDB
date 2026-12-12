// Probe the shared reference renderer with every reviewed base Ammunition record.
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";

class Node {
  constructor(tag, value = "") {
    this.tag = tag;
    this.children = [];
    this.className = "";
    this.dataset = {};
    this.href = "";
    this.value = value;
  }
  append(...items) {
    for (const item of items) {
      if (typeof item === "string") this.children.push(new Node("#text", item));
      else if (item.tag === "#fragment") this.children.push(...item.children);
      else this.children.push(item);
    }
  }
  set textContent(value) { this.children = [new Node("#text", String(value))]; }
  get textContent() { return this.tag === "#text"
    ? this.value : this.children.map((child) => child.textContent).join(""); }
  setAttribute() {}
  prepend(...items) {
    this.children.unshift(...items);
  }
  get childElementCount() {
    return this.children.filter((child) => !child.tag.startsWith("#")).length;
  }
  get classList() {
    return {
      add: (...names) => {
        this.className = [...new Set([...this.className.split(/\s+/).filter(Boolean), ...names])].join(" ");
      },
    };
  }
  querySelectorAll(selector) {
    return selector.split(",").flatMap((branch) => {
      const [scope, ...classes] = branch.trim().split(/\s*>\s*/);
      assert.equal(scope, ":scope");
      return classes.reduce((nodes, name) => {
        assert.match(name, /^\.[\w-]+$/);
        return nodes.flatMap((node) => node.children.filter(
          (child) => child.className.split(/\s+/).includes(name.slice(1))
        ));
      }, [this]);
    });
  }
  addEventListener() {}
}

globalThis.window = {
  infinityThemeBootstrap: {
    preferenceKey: "test", normalizeSelection: (value) => value,
    applySelection: (value) => value,
  },
  addEventListener() {},
};
globalThis.document = {
  cookie: "", addEventListener() {},
  createElement: (tag) => new Node(tag),
  createTextNode: (text) => new Node("#text", text),
  createDocumentFragment: () => new Node("#fragment"),
};

const { rulesReferenceArticle } = await import(
  "../src/infinity_db/web/static/rules-reference.js"
);
const documentSource = JSON.parse(readFileSync(
  new URL("../data/curated/rules/n5-core-v5.3.json", import.meta.url), "utf8"
));
const ammunition = documentSource.records.filter((record) => record.kind === "ammunition");
assert.equal(ammunition.length, 11);

function descendants(element, predicate) {
  const result = [];
  for (const child of element.children) {
    if (predicate(child)) result.push(child);
    result.push(...descendants(child, predicate));
  }
  return result;
}

const rendered = new Map();
for (const record of ammunition) {
  const states = (record.relations || [])
    .filter((relation) => relation.type === "causes-state"
      || relation.recordId === "rule:face-to-face-rolls")
    .map((relation) => ({
      record: {
        id: relation.recordId, kind: relation.recordId.startsWith("state:") ? "state" : "rule",
        name: `${relation.recordId.split(":")[1]} State`,
        public_reference: {
          catalog: relation.recordId.startsWith("state:") ? "states" : "rules",
          id: relation.recordId.split(":")[1],
        },
      },
    }));
  const article = rulesReferenceArticle({ ...record, display_relations: states });
  const facts = descendants(article, (node) => node.className.split(" ").includes("ammunition-mechanics"));
  assert.equal(facts.length, 1, `${record.id} missing reviewed mechanics`);
  const list = descendants(facts[0], (node) => node.className === "fact-list fact-list--paired ammunition-mechanics-list");
  assert.equal(list.length, 1);
  assert.ok(list[0].children.length >= 4);
  rendered.set(record.id, facts[0]);
}

const eclipse = rendered.get("ammunition:eclipse").textContent;
const smoke = rendered.get("ammunition:smoke").textContent;
assert.match(eclipse, /Multispectral VisorsCannot draw LoF/);
assert.match(smoke, /Multispectral VisorsCan draw LoF/);
assert.match(smoke, /Visor AttacksNormal Rolls against placement/);
assert.match(eclipse, /Visor AttacksQualifying rolled Attacks through Eclipse/);
for (const text of [eclipse, smoke]) {
  assert.doesNotMatch(text, /Saving Roll/);
  assert.match(text, /enemy Attacks requiring a Roll and LoF crossing the zone/);
  assert.match(text, /Dodge inside the Template is a Normal Roll/);
  assert.match(text, /Win every applicable Face to Face Roll/);
  assert.match(text, /CriticalNo additional effect/);
}
for (const id of ["ammunition:smoke", "ammunition:eclipse"]) {
  assert.ok(descendants(rendered.get(id), (node) => node.tag === "a")
    .some((link) => link.href === "/rules/face-to-face-rolls"));
}

const t2 = rendered.get("ammunition:t2").textContent;
assert.match(t2, /2 Wounds per failed Saving Roll/);
assert.match(t2, /1 Wound per failed Saving Roll/);
const para = rendered.get("ammunition:para").textContent;
assert.match(para, /PH−6; no effect if the target lacks this Attribute/);
const em = rendered.get("ammunition:em");
const links = descendants(em, (node) => node.tag === "a");
assert.ok(links.some((link) => link.href === "/states/isolated"));
assert.ok(links.some((link) => link.href === "/states/immobilized-b"));
const shock = rendered.get("ammunition:shock").textContent;
assert.match(shock, /VITA 1 only; bypasses Unconscious/);
const stun = rendered.get("ammunition:stun").textContent;
assert.match(stun, /Courage or equivalent is exempt/);

const nonAmmunition = rulesReferenceArticle({
  id: "skill:test", kind: "skill", name: "Skill",
  summary: "Some rules", facts: { ammunitionResolution: { rollsPerHit: 2 } },
});
assert.equal(descendants(nonAmmunition,
  (node) => node.className.split(" ").includes("ammunition-mechanics")).length, 0);

console.log("11 ammunition cards; source conditions and linked states; no computed results");
