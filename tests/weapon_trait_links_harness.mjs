import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { fileURLToPath } from "node:url";
import path from "node:path";
import vm from "node:vm";
import { withoutWeaponFootnotes } from "../src/infinity_db/web/static/weapon-footnotes.js";

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
const code = readFileSync(path.join(root, "src/infinity_db/web/static/catalog-detail.js"), "utf8");
const start = code.indexOf("function ruleReferenceHref(reference) {");
const end = code.indexOf("function traitDescription(description) {", start);
assert(start >= 0 && end > start);

function fragment() {
  return { children: [], append(...children) { this.children.push(...children); } };
}
const document = {
  createDocumentFragment: fragment,
  createElement(tag) {
    return { tag, textContent: "", className: "", href: "" };
  },
};
const { render, groupProperties, renderAmmo } = vm.runInNewContext(
  `${code.slice(start, end)}\n({ render: weaponTraitLinks, groupProperties: groupWeaponProperties, renderAmmo: appendWeaponAmmunition })`,
  {
    document, encodeURIComponent, text: (value) => value == null ? "—" : String(value),
    withoutWeaponFootnotes,
    appendMaintainedText(cell, tokens) {
      for (const token of tokens) {
        cell.append({
          tag: "a", textContent: token.label,
          href: `/${token.public_reference.catalog}/${token.public_reference.id}`,
          tokens: token.preview_tokens,
        });
      }
    },
    ruleTag(label, kind, { href }) {
      return { tag: href ? "a" : "span", textContent: label, href,
        className: `rule-tag rule-tag--${kind}` };
    },
  },
);
const output = render([
  { label: "Comms. Attack", name: "Comms Attack", slug: null,
    source_alias: true, public_reference: { catalog: "labels", id: "comms-attack" } },
  { label: "No LoF", name: "No LoF", slug: null,
    public_reference: { catalog: "labels", id: "no-lof" } },
  { label: "CC Attack (+3)", name: "CC Attack (+3)", slug: null,
    public_reference: { catalog: "labels", id: "cc-attack" } },
  { label: "State: Stunned / Immbolized-B", name: "State: Stunned / Immobilized-B",
    slug: null, source_alias: true, state_references: [
      { label: "Stunned", public_reference: { catalog: "states", id: "stunned" } },
      { label: "Immobilized-B", public_reference: { catalog: "states", id: "immobilized-b" } },
    ] },
  { label: "State: Unknown / Stunned", name: "State: Unknown / Stunned", slug: null },
]);
const links = output.children.filter((item) => typeof item !== "string" && item.tag === "a");
assert.deepEqual(links.map((item) => [item.textContent, item.href]), [
  ["Comms Attack", "/labels/comms-attack"],
  ["No LoF", "/labels/no-lof"],
  ["CC Attack (+3)", "/labels/cc-attack"],
  ["Stunned", "/states/stunned"],
  ["Immobilized-B", "/states/immobilized-b"],
]);
assert.deepEqual(links.map((item) => item.className), [
  ...Array(3).fill("rule-tag rule-tag--label"), "", "",
]);
const aliases = output.children.filter((item) => item?.className === "developer-only weapon-trait-source-alias");
assert.equal(aliases.length, 2);
assert(aliases[0].textContent.includes("Comms. Attack"));
assert(aliases[1].textContent.includes("Immbolized-B"));
assert(output.children.includes("State: Unknown / Stunned"));
// Source 'properties' are a mixed bucket; display canonical rule domains separately.
const grouped = groupProperties([
  { label: "Disposable (2)", name: "Disposable (X)", slug: "disposable-x" },
  { label: "Comms. Attack", name: "Comms Attack", slug: null,
    public_reference: { catalog: "labels", id: "comms-attack" } },
  { label: "State: Sepsitorized", name: "Sepsitorized State", slug: null,
    public_reference: { catalog: "states", id: "sepsitorized" } },
  { label: "State: Stunned / Immbolized-B", name: "State: Stunned / Immobilized-B",
    slug: null, state_references: [
      { label: "Stunned", public_reference: { catalog: "states", id: "stunned" } },
      { label: "Immobilized-B", public_reference: { catalog: "states", id: "immobilized-b" } },
    ] },
  { label: "State: Unknown / Stunned", name: "State: Unknown / Stunned", slug: null },
  { label: "Unreviewed Property", name: "Unreviewed Property", slug: null },
]);
assert.equal(grouped.Traits.length, 1);
assert.equal(grouped.Labels.length, 1);
assert.equal(grouped.States.length, 3);
assert.equal(grouped.Properties.length, 1);
assert.deepEqual(grouped.States.map((item) => item.label).join("|"),
  "State: Sepsitorized|State: Stunned / Immbolized-B|State: Unknown / Stunned");
const traitOutput = render(grouped.Traits);
assert(traitOutput.children.some((item) => item.tag === "a"
  && item.href === "/traits/disposable-x"
  && item.className === "rule-tag rule-tag--trait"));
const stateOutput = render(grouped.States, false);
assert(!stateOutput.children.includes("State: "));
assert(stateOutput.children.some((item) => item.tag === "a"
  && item.href === "/states/sepsitorized" && item.textContent === "Sepsitorized"));
assert(stateOutput.children.some((item) => item.tag === "a"
  && item.href === "/states/stunned" && item.textContent === "Stunned"));
assert(stateOutput.children.includes("Unknown / Stunned"));
const ammoCell = fragment();
renderAmmo(ammoCell, {
  ammunition: "AP+DA",
  ammunition_effects: [
    { name: "Armor Piercing", summary: "AP effect",
      public_reference: { catalog: "ammunition", id: "ap" } },
    { name: "Double Action", summary: "DA effect",
      public_reference: { catalog: "ammunition", id: "da" } },
  ],
  ammunition_parts: [
    { text: "AP", public_reference: { catalog: "ammunition", id: "ap" } },
    { text: "+" },
    { text: "DA", public_reference: { catalog: "ammunition", id: "da" } },
  ],
}, null);
assert.deepEqual(ammoCell.children.map((item) =>
  typeof item === "string" ? item : [item.textContent, item.href]), [
  ["AP", "/ammunition/ap"], "+", ["DA", "/ammunition/da"],
]);
assert.equal(ammoCell.children[0].tokens[0].text, "**Ammunition:** Armor Piercing — ");
assert.equal(ammoCell.children[0].tokens[1].text, "AP effect");
assert.equal(ammoCell.children[2].tokens[1].text, "DA effect");
const unknownAmmo = fragment();
renderAmmo(unknownAmmo, { ammunition: "AP/DA" }, null);
assert.equal(unknownAmmo.textContent, "AP/DA");
console.log("weapon trait and label navigation passed; ammunition navigation passed");
