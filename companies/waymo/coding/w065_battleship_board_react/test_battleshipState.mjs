// Checks the rules module only, without React. Use: node test_battleshipState.mjs
import assert from "node:assert/strict";
import { cycleMarker, newMarkers, shipStatus } from "./battleshipState.mjs";

const ships = [
  { id: "boat", cells: [[0, 0], [0, 1]], length: 2 },
  { id: "raft", cells: [[2, 2]], length: 1 },
];
const sunk = (markers) => shipStatus(ships, markers).filter((s) => s.sunk).map((s) => s.id);
const click = (markers, ...cells) =>
  cells.reduce((m, [row, col]) => cycleMarker(m, { row, col }), markers);

const start = newMarkers(3, 4);
assert.deepEqual([start.length, start[0].length], [3, 4]);
assert.notEqual(start[0], start[1]);             // rows must not share one array

const one = click(start, [0, 0]);
assert.equal(one[0][0], "red");
assert.equal(start[0][0], "empty");              // the old state is unchanged
assert.equal(one[1], start[1]);                  // untouched rows keep their identity
assert.notEqual(one[0], start[0]);
assert.deepEqual(click(one, [0, 0])[0][0], "white");
assert.deepEqual(click(one, [0, 0], [0, 0]), start);  // three clicks return to empty

assert.deepEqual(sunk(one), []);
const two = click(one, [0, 1]);
assert.deepEqual(sunk(two), ["boat"]);
assert.deepEqual(sunk(click(two, [1, 3])), ["boat"]);   // a marker on water changes no ship
assert.deepEqual(sunk(click(two, [0, 1])), []);         // white again, so the boat is alive
assert.deepEqual(sunk(click(two, [2, 2])), ["boat", "raft"]);

for (const bad of [0, -1, 1.5, "3", NaN, null]) {
  assert.throws(() => newMarkers(bad, 3), RangeError);
  assert.throws(() => newMarkers(3, bad), RangeError);
}
console.log("battleshipState: all checks passed");
