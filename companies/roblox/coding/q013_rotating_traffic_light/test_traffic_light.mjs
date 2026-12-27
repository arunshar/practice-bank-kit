// Run with: node test_traffic_light.mjs
// It runs the page's own script against a small fake document and fake timers.
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";

const html = readFileSync(new URL("./traffic_light.html", import.meta.url), "utf8");
const script = html.match(/<script>([\s\S]*?)<\/script>/)[1];
const lampNames = [...html.matchAll(/data-light="([^"]+)"/g)].map((match) => match[1]);

function loadPage() {
  let now = 0.25; // performance.now() returns fractions
  let nextId = 1;
  let mostPending = 0;
  const pending = new Map();
  const lamps = lampNames.map((light) => {
    const lamp = { dataset: { light }, on: false };
    lamp.classList = { toggle: (name, value) => { assert.equal(name, "on"); lamp.on = value; } };
    return lamp;
  });
  const elements = new Map();
  const element = (selector) => {
    assert.ok(html.includes(`id="${selector.slice(1)}"`), `missing ${selector}`);
    if (!elements.has(selector)) {
      elements.set(selector, {
        attributes: {},
        setAttribute(name, value) { this.attributes[name] = value; },
        addEventListener(type, handler) { assert.equal(type, "click"); this.click = handler; },
      });
    }
    return elements.get(selector);
  };
  const document = {
    querySelector: element,
    querySelectorAll: (selector) => { assert.equal(selector, ".lamp"); return lamps; },
  };
  const setTimeout = (callback, delay) => {
    pending.set(nextId, { due: now + Math.trunc(delay), callback });
    mostPending = Math.max(mostPending, pending.size);
    return nextId++;
  };
  const clearTimeout = (id) => pending.delete(id);
  new Function("document", "performance", "setTimeout", "clearTimeout", script)(
    document, { now: () => now }, setTimeout, clearTimeout);

  return {
    lit() {
      const on = lamps.filter((lamp) => lamp.on).map((lamp) => lamp.dataset.light);
      assert.equal(on.length, 1, "exactly one lamp is on");
      assert.equal(element("#housing").attributes["aria-label"], `Traffic light: ${on[0]}`);
      return on[0];
    },
    click: (name) => element(`#${name}`).click(),
    pending: () => pending.size,
    mostPending: () => mostPending,
    // lateBy models a throttled tab: every timer waits this much longer.
    advance(ms, lateBy = 0) {
      const target = now + ms;
      for (;;) {
        const due = [...pending].sort((a, b) => a[1].due - b[1].due)[0];
        if (!due || due[1].due + lateBy > target) break;
        now = Math.max(now, due[1].due + lateBy);
        pending.delete(due[0]);
        due[1].callback();
      }
      now = target;
    },
  };
}

const tests = {
  "the page rotates red, green, yellow, red on its own"() {
    const page = loadPage();
    assert.equal(page.lit(), "red");
    page.advance(2999); assert.equal(page.lit(), "red");
    page.advance(1); assert.equal(page.lit(), "green");
    page.advance(3000); assert.equal(page.lit(), "yellow");
    page.advance(999); assert.equal(page.lit(), "yellow");
    page.advance(1); assert.equal(page.lit(), "red");
  },
  "pause keeps the light and the unfinished time"() {
    const page = loadPage();
    page.advance(4000);
    page.click("pause");
    assert.equal(page.pending(), 0);
    page.advance(60000); assert.equal(page.lit(), "green");
    page.click("pause");
    page.click("start");
    page.advance(1999); assert.equal(page.lit(), "green");
    page.advance(1); assert.equal(page.lit(), "yellow");
  },
  "repeated start keeps one timer and the same pace"() {
    const page = loadPage();
    for (let i = 0; i < 5; i++) { page.advance(500); page.click("start"); }
    assert.equal(page.mostPending(), 1);
    page.advance(499); assert.equal(page.lit(), "red");
    page.advance(1); assert.equal(page.lit(), "green");
  },
  "reset stops on red and restores the full duration"() {
    const page = loadPage();
    page.advance(6500);
    page.click("reset");
    assert.equal(page.lit(), "red");
    assert.equal(page.pending(), 0);
    page.advance(9000); assert.equal(page.lit(), "red");
    page.click("start");
    page.advance(2999); assert.equal(page.lit(), "red");
    page.advance(1); assert.equal(page.lit(), "green");
  },
  "late timers do not add up"() {
    const page = loadPage();
    page.advance(70000, 40); // ten rotations, every timer 40 ms late
    page.advance(100, 40); assert.equal(page.lit(), "red");
    page.advance(2899, 40); assert.equal(page.lit(), "red");
    page.advance(41, 40); assert.equal(page.lit(), "green");
  },
  "a very late timer skips to the light that is due"() {
    const page = loadPage();
    page.advance(7000 * 3 + 6200, 7000 * 3 + 3200);
    assert.equal(page.lit(), "yellow");
  },
  "a late timer that lands exactly on a boundary shows the new light"() {
    const page = loadPage();
    page.advance(6000, 3000); // the timer for 3000 fires at 6000, when green ends
    assert.equal(page.lit(), "yellow");
    page.advance(999); assert.equal(page.lit(), "yellow");
    page.advance(1); assert.equal(page.lit(), "red");
  },
};

for (const [name, run] of Object.entries(tests)) { run(); console.log(`ok - ${name}`); }
console.log(`${Object.keys(tests).length} page tests passed`);
