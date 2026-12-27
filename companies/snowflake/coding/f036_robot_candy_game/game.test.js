// Run with: node game.test.js
// The page code runs against a small fake document, so no browser is needed.
const assert = require("node:assert/strict");
const { createState, step, isOver, mountGame } = require("./game.js");

const SMALL = ["R.C", ".#.", "C.."];
const ARROWS = { U: "ArrowUp", D: "ArrowDown", L: "ArrowLeft", R: "ArrowRight" };
const play = (lines, moves) =>
  [...moves].reduce((state, move) => step(state, ARROWS[move]), createState(lines));

// Rules.
let state = play(SMALL, "RRDDLL");
assert.deepEqual([state.score, state.moves, state.robot], [2, 6, [2, 0]]);
assert.equal(isOver(state), true);
assert.equal(step(state, "ArrowUp"), state);

state = play(SMALL, "UDRU");
assert.deepEqual([state.score, state.moves, state.robot], [0, 2, [0, 0]]);

const start = createState(["RC"]);
assert.equal(step(start, "Enter"), start);
assert.equal(step(start, "toString"), start);
assert.equal(step(start, "ArrowDown"), start);
step(start, "ArrowRight");
assert.deepEqual([start.score, start.candies.size], [0, 1]); // The old state is unchanged.

for (const bad of [[], [""], ["R.", "."], ["C."], ["RR"], ["R?"]]) {
  assert.throws(() => createState(bad));
}

// Page code.
class FakeElement {
  constructor() {
    this.children = [];
    this.style = {};
    this.listeners = {};
  }
  setAttribute() {}
  focus() {}
  append(...items) {
    for (const item of items) item.parent = this;
    this.children.push(...items);
  }
  remove() {
    this.parent.children = this.parent.children.filter((item) => item !== this);
  }
  addEventListener(name, handler) {
    this.listeners[name] = handler;
  }
  removeEventListener(name, handler) {
    if (this.listeners[name] === handler) delete this.listeners[name];
  }
}
const root = new FakeElement();
const destroy = mountGame(root, SMALL, { createElement: () => new FakeElement() });
const [status, board] = root.children;
const text = () => board.children.map((cell) => cell.textContent || ".").join("");
let prevented = 0;
const press = (name) =>
  board.listeners.keydown({ key: name, preventDefault: () => (prevented += 1) });

assert.equal(text(), "R.C.#.C..");
press("ArrowRight");
press("Tab");
assert.equal(prevented, 1);
press("ArrowRight");
assert.equal(text(), "..R.#.C..");
assert.equal(status.textContent, "Score: 1. Moves: 2.");
for (const move of "DDLL") press(ARROWS[move]);
assert.equal(text(), "....#.R..");
assert.equal(status.textContent, "Score: 2. Moves: 6. All candies are eaten.");
destroy();
assert.deepEqual([root.children, board.listeners], [[], {}]);

console.log("game.js: all checks passed");
