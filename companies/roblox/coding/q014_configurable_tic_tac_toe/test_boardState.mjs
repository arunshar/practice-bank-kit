// Checks the rules module only, without React. Use: node test_boardState.mjs
import assert from "node:assert/strict";
import { newGame, placeMark } from "./boardState.mjs";

const start = newGame(3);
assert.deepEqual(start, { rows: Array(3).fill([null, null, null]), player: "X" });

const one = placeMark(start, { row: 0, col: 0 });
assert.equal(one.rows[0][0], "X");
assert.equal(one.player, "O");
assert.equal(start.rows[0][0], null);           // the old state is unchanged
assert.equal(one.rows[1], start.rows[1]);       // untouched rows keep their identity
assert.notEqual(one.rows[0], start.rows[0]);
assert.deepEqual(placeMark(start, { row: 0, col: 0 }), one);  // a repeated call is safe

const two = placeMark(one, { row: 1, col: 1 });
assert.equal(two.rows[1][1], "O");
assert.equal(two.player, "X");
assert.equal(placeMark(two, { row: 0, col: 0 }), two);        // a filled cell changes nothing

for (const bad of [0, -1, 1.5, "3", NaN, null]) assert.throws(() => newGame(bad), RangeError);
assert.equal(newGame(1).rows.length, 1);
console.log("boardState: all checks passed");
