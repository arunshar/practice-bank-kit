// Runs the script of piano.html against a small stand-in for the DOM.
// Use: node test_piano.mjs
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";

const html = readFileSync(new URL("./piano.html", import.meta.url), "utf8");
const script = html.match(/<script>([\s\S]*)<\/script>/)[1];

class FakeElement {
  constructor() {
    this.children = []; this.listeners = {}; this.classes = new Set(); this.textContent = "";
    this.classList = { toggle: (name, on) => (on ? this.classes.add(name) : this.classes.delete(name)) };
  }
  set className(text) { this.classes = new Set(text.split(" ")); }
  appendChild(child) { this.children.push(child); }
  addEventListener(type, fn) { (this.listeners[type] ??= []).push(fn); }
  fire(type, event = {}) { (this.listeners[type] ?? []).forEach((fn) => fn(event)); }
}

// A letter key keeps its code when Shift or Option changes the character.
const codeOf = (k) => (k.length === 1 ? `Key${k.toUpperCase()}` : k);

function load() {
  const root = new FakeElement(), window = new FakeElement();
  const document = { getElementById: () => root, createElement: () => new FakeElement() };
  new Function("document", "window", script)(document, window);
  const key = (note) => root.children.find((c) => c.textContent === note);
  return {
    down: (k, extra = {}) => window.fire("keydown", { key: k, code: codeOf(k), ...extra }),
    up: (k, extra = {}) => window.fire("keyup", { key: k, code: codeOf(k), ...extra }),
    press: (note, button = 0) => key(note).fire("mousedown", { button }),
    release: (button = 0) => window.fire("mouseup", { button }),
    blur: () => window.fire("blur"),
    labels: () => root.children.map((c) => c.textContent).join(""),
    active: () => root.children.filter((c) => c.classes.has("active")).map((c) => c.textContent).join(""),
  };
}

const cases = {
  "six labels in order": (p) => assert.equal(p.labels(), "CDEFGA"),
  "unrelated keys": (p) => {
    for (const k of ["k", "Enter", "ArrowUp", "b"]) { p.down(k); assert.equal(p.active(), ""); p.up(k); }
  },
  "chord": (p) => {
    p.down("c"); p.down("e"); assert.equal(p.active(), "CE");
    p.up("c"); assert.equal(p.active(), "E"); p.up("e"); assert.equal(p.active(), "");
  },
  "both inputs on one note": (p) => {
    p.down("d"); p.press("D"); p.release(); assert.equal(p.active(), "D");
    p.press("D"); p.up("d"); assert.equal(p.active(), "D"); p.release(); assert.equal(p.active(), "");
  },
  "release elsewhere and other buttons": (p) => {
    p.press("F", 2); assert.equal(p.active(), "");
    p.press("F"); p.release(2); assert.equal(p.active(), "F"); p.release(); assert.equal(p.active(), "");
  },
  "repeat, Shift and shortcuts": (p) => {
    p.down("c"); p.down("c"); p.down("Shift"); p.up("C"); assert.equal(p.active(), "");
    p.down("c", { ctrlKey: true }); assert.equal(p.active(), "");
  },
  "Option changes the character of the release": (p) => {
    p.down("c"); p.down("e"); p.down("Alt", { altKey: true });
    p.down("ç", { code: "KeyC", altKey: true }); assert.equal(p.active(), "CE");
    p.up("ç", { code: "KeyC", altKey: true }); assert.equal(p.active(), "E");
    p.up("Dead", { code: "KeyE", altKey: true }); assert.equal(p.active(), "");
  },
  "lost releases": (p) => {
    p.down("c"); p.down("Meta", { metaKey: true }); p.up("Meta"); assert.equal(p.active(), "");
    p.down("c"); p.press("E"); p.blur(); assert.equal(p.active(), "");
    p.press("C"); p.press("D"); assert.equal(p.active(), "D");
  },
};
for (const [name, run] of Object.entries(cases)) { run(load()); console.log(`ok  ${name}`); }
console.log(`${Object.keys(cases).length} cases pass`);
