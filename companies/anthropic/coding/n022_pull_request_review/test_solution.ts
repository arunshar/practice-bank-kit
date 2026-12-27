/**
 * node --test test_solution.ts              checks solution.ts
 * CHECK=prs node --test test_solution.ts    checks the pull request files as they stand
 * Add --test-name-pattern="PR 1" to look at one pull request.
 */
import assert from "node:assert/strict";
import { test } from "node:test";

const files =
  process.env.CHECK === "prs"
    ? ["pr1_retry", "pr2_history", "pr3_cache", "pr4_tools", "pr5_search_box", "pr6_reconnect"]
    : ["solution"];
const lib: any = Object.assign({}, ...(await Promise.all(files.map((f) => import(`./${f}.ts`)))));

const tick = () => new Promise<void>((resolve) => setImmediate(resolve));

function deferred<T>() {
  let resolve!: (value: T) => void;
  let reject!: (error: unknown) => void;
  const promise = new Promise<T>((yes, no) => ((resolve = yes), (reject = no)));
  return { promise, resolve, reject };
}

/** A fake `send` that plays a script of errors and replies, and records the waits. */
function script(steps: unknown[]) {
  const waits: number[] = [];
  const state = { sent: 0, waits, finishedWaits: 0 };
  return {
    state,
    send: async () => {
      const step = steps[state.sent++];
      if (step instanceof Error) throw step;
      return step;
    },
    sleep: async (ms: number) => {
      waits.push(ms);
      await tick();
      state.finishedWaits++;
    },
  };
}

test("PR 1: retries a busy server and waits between attempts", async () => {
  const s = script([new lib.ApiError(529), new lib.ApiError(null), "ok"]);
  assert.equal(await lib.withRetry(s.send, 3, s.sleep), "ok");
  assert.deepEqual(s.state.waits, [500, 1000]);
  assert.equal(s.state.finishedWaits, 2);
});

test("PR 1: maxAttempts counts every call, and the last error comes out", async () => {
  const last = new lib.ApiError(503);
  const s = script([new lib.ApiError(500), last, "too late"]);
  await assert.rejects(lib.withRetry(s.send, 2, s.sleep), (error) => error === last);
  assert.equal(s.state.sent, 2);
  assert.equal(s.state.waits.length, 1);
});

test("PR 1: a bad request and a bug in our code are not retried", async () => {
  for (const error of [new lib.ApiError(400), new lib.ApiError(499), new TypeError("bug")]) {
    const s = script([error, "never"]);
    await assert.rejects(lib.withRetry(s.send, 3, s.sleep), (e) => e === error);
    assert.equal(s.state.sent, 1);
  }
});

test("PR 1: the wait from the server is in seconds, and 0 is a real value", async () => {
  const s = script([new lib.ApiError(429, 2), new lib.ApiError(429, 0), "ok"]);
  await lib.withRetry(s.send, 3, s.sleep);
  assert.deepEqual(s.state.waits, [2000, 0]);
});

const size = (m: any) => m.text.length;
const chat = () => [
  { role: "user", text: "aaaa" },
  { role: "assistant", text: "bb", toolCallIds: ["t1"] },
  { role: "user", text: "cc", toolResultIds: ["t1"] },
  { role: "assistant", text: "ddd" },
  { role: "user", text: "ee" },
];

test("PR 2: keeps the newest turn, not the oldest", () => {
  assert.deepEqual(lib.trimHistory(chat(), size, 12), chat().slice(4));
  assert.deepEqual(lib.trimHistory(chat(), size, 13), chat());
});

test("PR 2: does not change the caller's list", () => {
  const messages = chat();
  lib.trimHistory(messages, size, 5);
  assert.deepEqual(messages, chat());
});

test("PR 2: refuses a limit of 0 and a turn that is too long", () => {
  assert.throws(() => lib.trimHistory(chat(), size, 0), RangeError);
  assert.throws(() => lib.trimHistory(chat(), size, 1), RangeError);
  assert.deepEqual(lib.trimHistory([], size, 1), []);
});

const ask = (prompt: string, more = {}) => ({ model: "m", system: "", prompt, temperature: 0, ...more });

test("PR 3: every field of the request matters", async () => {
  let n = 0;
  const cache = new lib.ReplyCache(async () => `reply ${++n}`);
  const requests = [ask("q"), ask("q", { model: "x" }), ask("q", { system: "x" }), ask("q", { temperature: 1 })];
  for (const r of requests) await cache.get(r);
  assert.equal(n, 4);
  assert.equal(await cache.get(ask("q")), "reply 1");
});

test("PR 3: an empty reply is a hit", async () => {
  let n = 0;
  const cache = new lib.ReplyCache(async () => (n++, ""));
  await cache.get(ask("q"));
  assert.equal(await cache.get(ask("q")), "");
  assert.equal(n, 1);
});

test("PR 3: a reply expires at exactly the time limit", async () => {
  let n = 0;
  let now = 0;
  const cache = new lib.ReplyCache(async () => `${++n}`, 5, 100, () => now);
  await cache.get(ask("q"));
  now = 99;
  assert.equal(await cache.get(ask("q")), "1");
  now = 100;
  assert.equal(await cache.get(ask("q")), "2");
});

test("PR 3: joined fields cannot collide", async () => {
  let n = 0;
  const cache = new lib.ReplyCache(async () => `${++n}`);
  await cache.get(ask('b","c', { system: "a" }));
  assert.equal(await cache.get(ask("c", { system: 'a","b' })), "2");
});

test("PR 3: drops the least recently used reply at the size limit", async () => {
  const loads: string[] = [];
  const cache = new lib.ReplyCache(async (r: any) => (loads.push(r.prompt), r.prompt), 2);
  for (const p of ["a", "b", "a", "c", "a", "b"]) await cache.get(ask(p));
  assert.deepEqual(loads, ["a", "b", "c", "b"]);
});

test("PR 3: equal requests at the same time share one load, and a failure is not kept", async () => {
  const loads: any[] = [];
  const cache = new lib.ReplyCache(() => (loads.push(deferred<string>()), loads.at(-1).promise));
  const both = Promise.allSettled([cache.get(ask("q")), cache.get(ask("q"))]);
  await tick();
  const count = loads.length;
  loads.forEach((l) => l.reject(new Error("down")));
  assert.deepEqual((await both).map((r) => r.status), ["rejected", "rejected"]);
  assert.equal(count, 1);
  const again = cache.get(ask("q"));
  await tick();
  loads.at(-1).resolve("ok");
  assert.equal(await again, "ok");
});

const tool = (run: (input: any) => Promise<string>, needsApproval = false) => ({ run, needsApproval });
const yes = async () => true;

test("PR 4: waits for every tool and keeps the order of the calls", async () => {
  const slow = async (ms: number) => (await new Promise((r) => setTimeout(r, ms)), `${ms}`);
  const calls = [20, 1].map((ms, i) => ({ id: `t${i}`, name: "slow", input: ms }));
  assert.deepEqual(await lib.runToolCalls(calls, { slow: tool(slow) }, yes), [
    { toolUseId: "t0", content: "20", isError: false },
    { toolUseId: "t1", content: "1", isError: false },
  ]);
});

test("PR 4: a tool that needs approval does not run without a yes", async () => {
  let ran = 0;
  const tools = { bash: tool(async () => (ran++, "done"), true) };
  const no = async () => false;
  const results = await lib.runToolCalls([{ id: "t", name: "bash", input: "rm" }], tools, no);
  await tick();
  assert.equal(ran, 0);
  assert.equal(results[0].isError, true);
  const broken = async () => Promise.reject(new Error("dialog closed"));
  assert.equal((await lib.runToolCalls([{ id: "t", name: "bash", input: "" }], tools, broken))[0].isError, true);
  assert.equal(ran, 0);
});

test("PR 4: only a clear true counts as a yes", async () => {
  let ran = 0;
  const tools = { bash: tool(async () => (ran++, "done"), true) };
  for (const answer of ["no", 1, undefined, {}]) {
    const [r] = await lib.runToolCalls([{ id: "t", name: "bash", input: "" }], tools, async () => answer);
    assert.deepEqual(r, { toolUseId: "t", content: "the user did not approve this call", isError: true });
  }
  assert.equal(ran, 0);
});

test("PR 4: an unknown tool and a failing tool give error results", async () => {
  const tools = { ok: tool(async () => "fine"), bad: tool(async () => Promise.reject(new Error("boom"))) };
  const calls = ["bad", "constructor", "ok"].map((name, i) => ({ id: `t${i}`, name, input: null }));
  assert.deepEqual(await lib.runToolCalls(calls, tools, yes), [
    { toolUseId: "t0", content: "tool failed: boom", isError: true },
    { toolUseId: "t1", content: "unknown tool: constructor", isError: true },
    { toolUseId: "t2", content: "fine", isError: false },
  ]);
});

test("PR 4: at most maxParallel tools run together", async () => {
  let active = 0;
  let peak = 0;
  const run = async () => {
    peak = Math.max(peak, ++active);
    await tick();
    active--;
    return "";
  };
  const calls = Array.from({ length: 7 }, (_, i) => ({ id: `t${i}`, name: "t", input: 0 }));
  await lib.runToolCalls(calls, { t: tool(run) }, yes, 3);
  assert.equal(peak, 3);
});

test("PR 5: a late reply to an old query is ignored", async () => {
  const waiting: Record<string, any> = { c: deferred(), ca: deferred() };
  const box = new lib.SearchBox((q: string) => waiting[q].promise);
  const old = box.type("c");
  const current = box.type("ca");
  waiting.ca.resolve(["cat"]);
  await current;
  waiting.c.resolve(["cow"]);
  await old;
  assert.deepEqual([box.results, box.loading], [["cat"], false]);
});

test("PR 5: a failed search stops the spinner, and a blank query sends nothing", async () => {
  let sent = 0;
  const box = new lib.SearchBox(async () => (sent++, Promise.reject(new Error("offline"))));
  await box.type("cat");
  assert.deepEqual([box.results, box.loading, box.failed], [[], false, true]);
  await box.type("  ");
  assert.deepEqual([sent, box.failed], [1, false]);
});

test("PR 6: one copy per id, the fetched copy wins, oldest first", () => {
  const m = (id: string, sentAt: number, text = id) => ({ id, sentAt, text });
  assert.deepEqual(
    lib.mergeMessages([m("9", 1), m("10", 2, "old")], [m("10", 2, "edited"), m("2", 3)]),
    [m("9", 1), m("10", 2, "edited"), m("2", 3)],
  );
});

test("Issues: send button, badge and title", { skip: process.env.CHECK === "prs" }, () => {
  assert.deepEqual([" \n", "hi"].map((t) => lib.canSend(t, false)), [false, true]);
  assert.equal(lib.canSend("hi", true), false);
  assert.deepEqual([3, 4].map((n) => lib.canSend("x".repeat(n), false, 3)), [true, false]);
  assert.deepEqual([0, 1, 99, 100].map(lib.badgeText), ["", "1", "99", "99+"]);
  assert.throws(() => lib.badgeText(-1), RangeError);
  assert.deepEqual([" a\n b ", "", "abcdef", "😀😀😀"].map((t) => lib.shortenTitle(t, 8)), [
    "a b", "New chat", "abcdef", "😀😀😀",
  ]);
  assert.equal(lib.shortenTitle("😀😀😀😀", 3), "😀😀…");
});
