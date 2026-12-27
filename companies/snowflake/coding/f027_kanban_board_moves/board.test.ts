// Run with: node --test board.test.ts   (Node 24 or later removes the types by itself)
import assert from "node:assert/strict";
import { test } from "node:test";
import { boardReducer, createBoard, neighbor, visibleRows } from "./board.ts";
import type { BoardState, Direction, Task } from "./board.ts";

const tasks: Task[] = [
  { id: "a", title: "Write spec", status: "todo" },
  { id: "b", title: "Build API", status: "in_progress" },
  { id: "c", title: "Fix login", status: "todo" },
  { id: "d", title: "Set up CI", status: "done" },
  { id: "e", title: "Add tests", status: "in_progress" },
];
const move = (s: BoardState, id: string, direction: Direction) =>
  boardReducer(s, { type: "MOVE_TASK", id, direction });

test("a moved task goes to the bottom of its new column", () => {
  const start = createBoard(tasks);
  let s = move(start, "a", "right");
  assert.deepEqual(s.idsByStatus, { todo: ["c"], in_progress: ["b", "e", "a"], done: ["d"] });
  s = move(s, "b", "left");
  s = move(s, "a", "left");
  assert.deepEqual(s.idsByStatus, { todo: ["c", "b", "a"], in_progress: ["e"], done: ["d"] });
  assert.equal(s.tasksById["b"].status, "todo");
  assert.deepEqual(start.idsByStatus.todo, ["a", "c"]);
});

test("two moves in a row leave one copy of the id", () => {
  const s = move(move(createBoard(tasks), "a", "right"), "a", "right");
  assert.deepEqual(s.idsByStatus, { todo: ["c"], in_progress: ["b", "e"], done: ["d", "a"] });
});

test("an ignored move returns the same state", () => {
  const s = createBoard(tasks);
  assert.equal(move(s, "a", "left"), s);
  assert.equal(move(s, "d", "right"), s);
  assert.equal(move(s, "constructor", "right"), s);
});

test("untouched tasks and columns keep their references", () => {
  const s = createBoard(tasks);
  const after = move(s, "a", "right");
  assert.equal(after.idsByStatus.done, s.idsByStatus.done);
  assert.equal(after.tasksById["b"], s.tasksById["b"]);
});

test("the edges have no neighbor", () => {
  assert.equal(neighbor("todo", "left"), undefined);
  assert.equal(neighbor("done", "right"), undefined);
  assert.equal(neighbor("in_progress", "left"), "todo");
});

test("duplicate ids are rejected", () => {
  assert.throws(() => createBoard([tasks[0], tasks[0]]));
});

test("visible rows", () => {
  assert.deepEqual(visibleRows(30, 600, 60, 100_000), [0, 11]);
  assert.deepEqual(visibleRows(6000, 600, 60, 100_000, 3), [97, 113]);
  assert.deepEqual(visibleRows(9999, 100, 50, 10), [8, 10]);
  assert.deepEqual(visibleRows(0.5, 100, 50, 10), [0, 3]);
  assert.deepEqual(visibleRows(0, 100, 50, 0), [0, 0]);
});
