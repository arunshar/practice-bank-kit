# x044: Answer bank

Each concept has a one-breath answer, the math, an intuition and the next follow-up. Say the one-breath answer first and stop. Go deeper only when the interviewer asks. Each code block is a complete script. Its last comment shows the output from Node.js 25 when the file is saved as a CommonJS script (`.cjs`).

The follow-ups here are practice questions written for this bank. The report says only that the interviewer asked for more detail.

## Plan for about 10 minutes

1. Give the one-breath answers for sections 1, 2, 4 and 6. They cover all three reported questions.
2. Write the seven-letter ordering puzzle from section 7 and trace it aloud. It shows more knowledge than any definition.
3. Attach each idea to the portal: parallel page loads, stale search results, and a chart that freezes the page.
4. State the limits of your experience early, then keep reasoning. The last section has wording for this.

## 1. Promises

**One breath:** A promise is an object that stands for a result that is not ready yet. It starts pending, and it settles once, either fulfilled with a value or rejected with a reason. I attach handlers with `then`, `catch` and `finally`, and each call returns a new promise, so steps can be chained.

**Math:** The state machine has one transition at most:

$$
\text{pending} \to \text{fulfilled}(v) \quad \text{or} \quad \text{pending} \to \text{rejected}(e).
$$

A handler decides the state of the promise that `then` returned. Let $f$ be the handler and $v$ the input value:

$$
\mathrm{then}(f)(v) =
\begin{cases}
\text{fulfilled}(f(v)) & \text{if } f \text{ returns a plain value} \\
\text{the state of } f(v) & \text{if } f \text{ returns a promise} \\
\text{rejected}(e) & \text{if } f \text{ throws } e
\end{cases}
$$

**Intuition:** A promise is like a numbered ticket at a counter. You hold the ticket now, and the order arrives later. You can hand the ticket to other people, and they all receive the same result.

**Next follow-up:** What do promises improve over plain callbacks?

**Answer:** They fix three problems. Nested callbacks become a flat chain. One `catch` at the end handles a failure in any earlier step. A promise also settles only once and always calls handlers asynchronously, so a library cannot call my handler twice or call it before my own code has finished.

**Second follow-up:** What is the difference between "resolved" and "fulfilled"?

**Answer:** A promise is resolved when its fate is fixed. It may be resolved to another promise that is still pending, so it is not fulfilled yet. Fulfilled means that it holds a final value.

## 2. Promises compared with async/await

**One breath:** Async/await is syntax on top of promises. An `async` function always returns a promise, and `await` pauses only that function until a promise settles. I use async/await for step-by-step logic, and I use promise combinators such as `Promise.all` when work should overlap.

**Math:** The two forms below are equivalent for a successful value:

$$
\texttt{const x = await p; rest(x)} \quad \equiv \quad \texttt{p.then(x => rest(x))}.
$$

Let $n$ independent calls take times $t_1, \dots, t_n$. Awaiting them one by one and starting them together give

$$
T_{\text{sequential}} = \sum_{i=1}^{n} t_i, \qquad T_{\text{parallel}} \approx \max_i t_i.
$$

For three calls of 200, 300 and 500 ms, the first takes 1000 ms and the second takes about 500 ms.

**Intuition:** `await` puts a bookmark in the function and gives the thread back. The rest of the program keeps running, and the function continues from the bookmark later.

| Point | `then` chain | async/await |
| --- | --- | --- |
| Returned value | A promise | A promise |
| Error handling | `.catch(handler)` | `try/catch`, or `.catch` on the returned promise |
| Loops and branches | Awkward to write | Normal `for` and `if` |
| Sharing earlier values | Needs nesting or an outer variable | Normal local variables |
| Overlapping work | `Promise.all([...])` | `await Promise.all([...])` |
| Common mistake | A handler forgets to `return` its promise | An `await` in a loop makes independent work sequential |

**Next follow-up:** Does `await` block the thread?

**Answer:** No. It suspends one function, and the call stack becomes free for other work. A long synchronous loop does block the thread, even inside an `async` function.

**Second follow-up:** Does `Promise.all` start the work?

**Answer:** No. The work starts when each function is called and its promise is created. `Promise.all` only waits for promises that already exist. This is why passing an array of functions to it does nothing useful.

```js
const wait = (ms, v) => new Promise((r) => setTimeout(() => r(v), ms));
(async () => {
  let start = Date.now();
  await wait(60);
  await wait(60);
  const sequential = Date.now() - start;
  start = Date.now();
  await Promise.all([wait(60), wait(60)]);
  const parallel = Date.now() - start;
  console.log(sequential >= 115, parallel < 110);
})();
// prints: true true
```

## 3. Error handling

**One breath:** A rejection travels down a promise chain until a `catch` handles it. With async/await, `await` turns the rejection into a thrown error, so `try/catch` works. In both styles I catch errors where I can act on them, add context, and rethrow the ones that I cannot handle.

**Math:** Suppose a page makes $n$ independent calls and each succeeds with probability $p$. A page that needs every call succeeds with probability

$$
P(\text{page works}) = p^n.
$$

With $p = 0.99$ and $n = 10$, this is about $0.904$. A page that uses `Promise.allSettled` can show the working panels instead of failing almost one time in ten.

**Intuition:** A chain is a pipe with a second pipe for errors next to it. A failure moves to the error pipe and skips every `then` until a `catch` moves it back.

```js
const fail = () => Promise.reject(new Error("no run"));

fail()
  .then(() => console.log("skipped"))
  .catch((e) => { console.log("chain:", e.message); return "fallback"; })
  .then((v) => console.log("recovered:", v));

(async () => {
  try {
    await fail();
  } catch (e) {
    console.log("await:", e.message);
  } finally {
    console.log("cleanup");
  }
})();
// prints: await: no run | cleanup | chain: no run | recovered: fallback
```

**Mistakes to name without being asked:**

- **Missing `await`:** `try { save(); } catch {}` does not catch an asynchronous rejection from `save()`. The function leaves the `try` block before the failure arrives.
- **`return` inside `try`:** `return save()` also skips the local `catch`. Writing `return await save()` keeps the function inside the `try` block until the promise settles.
- **HTTP errors:** `fetch` rejects on a network failure, but it does not reject on a 404 or 500 status. The code must check `response.ok` and throw.
- **`forEach` with an async callback:** `forEach` ignores the returned promises, so nothing waits for them and nothing catches their errors. Use `for...of` or `Promise.all(items.map(...))`.
- **Empty `catch`:** It turns a failure into a silent `undefined` value.

```js
const save = async () => { throw new Error("disk"); };
const loose = async () => { try { return save(); } catch { return "caught"; } };
const strict = async () => { try { return await save(); } catch { return "caught"; } };
(async () => {
  console.log(await loose().catch((e) => "escaped " + e.message));
  console.log(await strict());
})();
// prints: escaped disk | caught
```

**Next follow-up:** What happens to a rejection that nobody handles?

**Answer:** The browser fires an `unhandledrejection` event on `window` and logs an error. Node.js ends the process by default since version 15. I add a global handler for logging, but it is a safety net and does not replace local handling.

**Second follow-up:** What is the difference between `.then(ok, bad)` and `.then(ok).catch(bad)`?

**Answer:** In the first form, `bad` handles only a rejection from the earlier promise. In the second form, `bad` also handles an error thrown by `ok`. The second form is the safer default.

### Combinators

| Call | Fulfills when | Rejects when | Portal use |
| --- | --- | --- | --- |
| `Promise.all` | Every input fulfills | The first input rejects | Run detail needs both the run and its permissions |
| `Promise.allSettled` | Every input settles | Never because of an input rejection | Dashboard panels can fail one at a time |
| `Promise.race` | The first settled input fulfilled | The first settled input rejected | Timeout |
| `Promise.any` | The first input fulfills | Every input rejects, with an `AggregateError` | Two replicas of one service |

`Promise.all` does not cancel the other calls after a failure. They keep running, and their results are ignored.

### Cancellation, timeouts and retries

**One breath:** A promise has no cancel method, so I pass an `AbortSignal` to the operation. I set a deadline with `AbortSignal.timeout(ms)`, and I retry only temporary failures of idempotent calls, with exponential backoff and jitter.

**Math:** Let $b$ be the base delay, $c$ the cap and $k = 0, 1, 2, \dots$ the attempt number. With full jitter, the delay is

$$
d_k \sim \mathrm{Uniform}\left(0,\ \min(c,\ b \cdot 2^k)\right).
$$

**Intuition:** Backoff gives a struggling server time to recover. Jitter spreads the clients out, so they do not all return at the same moment.

**Next follow-up:** Would you retry a request that promotes a model to production?

**Answer:** Only with an idempotency key. The first request may have succeeded while its response was lost. The server stores the key with the result and returns the same result for a repeat.

## 4. Closures

**One breath:** A closure is a function together with the variables of the scope where it was created. The function can still read and change those variables after the outer function has returned. I use closures to keep private state, to configure functions, and to give callbacks the data they need.

**Math:** Write a function value as a pair of code and environment:

$$
\text{closure} = \langle \text{code},\ \rho \rangle, \qquad \rho : \text{variable name} \to \text{storage location}.
$$

The environment $\rho$ maps names to locations, and it does not map them to copied values. This is why a closure sees later changes to a variable.

**Intuition:** The function carries a backpack that holds the variables it needs. Two functions created in the same call share one backpack. Each new call of the outer function makes a new one.

```js
function makeCounter() {
  let count = 0;
  return { inc: () => ++count, get: () => count };
}
const a = makeCounter();
const b = makeCounter();
a.inc();
a.inc();
b.inc();
console.log(a.get(), b.get(), a.count);
// prints: 2 1 undefined
```

**Next follow-up:** A `var` loop schedules three timers that print `i`. What do they print, and why?

**Answer:** They print 3, 3, 3. `var` creates one variable for the whole function, and the timers run after the loop has ended. `let` creates a new variable for each iteration, so the timers print 0, 1, 2.

```js
for (var i = 0; i < 3; i++) setTimeout(() => console.log("var", i), 0);
for (let j = 0; j < 3; j++) setTimeout(() => console.log("let", j), 0);
// prints: var 3 | var 3 | var 3 | let 0 | let 1 | let 2
```

**Second follow-up:** Can a closure leak memory?

**Answer:** Yes. The captured variables stay reachable while the function is reachable. An event listener or an interval that is never removed can keep a large array alive. I remove listeners and clear intervals when the component goes away, and I capture only the fields that I need.

## 5. Closures in practice

**One breath:** The everyday uses are debounce, memoize, run-once guards, partial application and event handlers. All of them keep a small piece of state between calls without a global variable.

**Math:** Debounce with delay $w$ fires after a call at time $t_i$ only when the next call comes late enough:

$$
\text{fire at } t_i + w \iff t_{i+1} - t_i \geq w.
$$

A user who types 10 letters with 100 ms gaps sends one request when $w = 300$ ms. Without debounce, the page sends 10 requests.

**Intuition:** Debounce is like an elevator door. Each new person restarts the wait, and the elevator leaves when people stop arriving.

```js
function debounce(fn, ms) {
  let timer;
  return (...args) => {
    clearTimeout(timer);
    timer = setTimeout(() => fn(...args), ms);
  };
}
const search = debounce((q) => console.log("search", q), 20);
search("r");
search("re");
search("resnet");
// prints: search resnet
```

**Next follow-up:** The user types a new filter, and an old response arrives after the new one. How do you stop the old data from replacing the new data?

**Answer:** I keep a request number in a closure and accept a response only when its number is still the latest one. I also abort the old request to save bandwidth. The number check matters even with an abort, because a response may already be in progress through later steps.

```js
function latestOnly(load, show) {
  let latest = 0;
  return async (query) => {
    const id = ++latest;
    const result = await load(query);
    if (id === latest) show(result);
  };
}
const delays = { old: 40, fresh: 10 };
const load = (q) => new Promise((r) => setTimeout(() => r(q), delays[q]));
const run = latestOnly(load, (r) => console.log("show", r));
run("old");
run("fresh");
// prints: show fresh
```

**Second follow-up:** What is a stale closure in React?

**Answer:** Each render creates new variables, and a callback captures the variables from its own render. An interval created in the first render keeps reading the first value of the state. I fix it with a functional update such as `setCount(c => c + 1)`, or by listing the value in the effect's dependencies.

## 6. The event loop

**One breath:** JavaScript runs on one main thread with one call stack. The event loop takes one macrotask, runs it to completion, then empties the whole microtask queue, and then the browser may render. Timers, clicks and network events create macrotasks, while promise handlers and `queueMicrotask` create microtasks.

**Math:** Let one turn of the loop run a macrotask of length $M$, then $k$ microtasks of lengths $m_1, \dots, m_k$, then rendering work $R$. The time before the page can respond to the next event is

$$
T_{\text{turn}} = M + \sum_{i=1}^{k} m_i + R.
$$

A 60 Hz screen has a frame budget of $1000 / 60 \approx 16.7$ ms. The page drops frames when $T_{\text{turn}}$ is larger than that.

**Intuition:** One cook works in a kitchen. The cook finishes one order (a macrotask), then clears every small note on the counter (the microtasks), and only then looks at the dining room (rendering). A note that keeps creating new notes makes the dining room wait forever.

| Point | Macrotask (task) | Microtask |
| --- | --- | --- |
| Sources | `setTimeout`, `setInterval`, user events, `postMessage`, script start | Promise handlers, code after `await`, `queueMicrotask`, `MutationObserver` |
| How many run in a turn | One | All, including new ones added while the queue drains. The queue also empties between two listeners of one user click, because the call stack is empty there |
| Rendering | May happen between two tasks | Cannot happen until the queue is empty |
| Main risk | One long task blocks input | An endless chain starves tasks and rendering |

**Next follow-up:** Who does the waiting when JavaScript has one thread?

**Answer:** The runtime does. The browser or Node.js handles timers and network traffic outside the JavaScript stack, and it queues a callback when an event is ready. JavaScript is therefore concurrent for input and output, but it does not run two pieces of main-thread code in parallel.

**Second follow-up:** Does `setTimeout(f, 0)` run at once?

**Answer:** No. Zero is a minimum delay. The callback waits for the current task, for all microtasks, and for earlier tasks. Browsers also raise the delay to at least 4 ms when timers are nested several levels deep.

**Third follow-up:** Is `requestAnimationFrame` a microtask?

**Answer:** It is neither a microtask nor an ordinary task. The browser runs its callbacks as part of the rendering step, just before style, layout and paint.

## 7. Microtask and macrotask order

**One breath:** I trace order with three rules. Synchronous code runs first, then every microtask in queue order, then one macrotask, and the last two steps repeat. An `async` function runs synchronously until its first `await`.

**Math:** For callbacks queued during the same task, the order is

$$
\text{synchronous} \prec \text{all microtasks} \prec \text{next macrotask}.
$$

Each of the two queues is first in, first out for callbacks of the same kind and the same delay.

**Intuition:** Microtasks finish the current job. Macrotasks start a new job.

```js
console.log("A");
setTimeout(() => console.log("B"), 0);
Promise.resolve().then(() => {
  console.log("C");
  queueMicrotask(() => console.log("D"));
});
(async () => {
  console.log("E");
  await null;
  console.log("F");
})();
console.log("G");
// prints: A | E | G | C | F | D | B
```

**Trace:**

1. The script prints A, E and G, because all three lines are synchronous.
2. The microtask queue then holds C and F, in that order.
3. C runs and adds D to the end of the queue, so F runs before D.
4. The queue is empty, so the timer task prints B.

**Next follow-up:** Two timers are ready, and the first one queues a microtask. Does the second timer run before that microtask?

**Answer:** No. The microtask queue is emptied after each macrotask, so the microtask runs between the two timers. Node.js has worked this way since version 11. Older versions could run several expired timers first.

```js
setTimeout(() => {
  console.log("t1");
  Promise.resolve().then(() => console.log("m1"));
}, 0);
setTimeout(() => console.log("t2"), 0);
// prints: t1 | m1 | t2
```

**Second follow-up:** How does Node.js differ from the browser?

**Answer:** Node.js moves through phases such as timers, poll and check, and `setImmediate` runs in the check phase. It also has a `process.nextTick` queue. In a CommonJS script, that queue is emptied before the promise microtasks. At the top level of an ES module, promise microtasks run first, because the module body itself runs inside a microtask.

## 8. Long tasks and starvation

**One breath:** The page freezes when one task runs too long or when microtasks never stop. I split long work into chunks that yield to a macrotask, or I move heavy work to a Web Worker.

**Math:** Work of total length $W$ that is split into chunks of at most $q$ needs

$$
n = \left\lceil \frac{W}{q} \right\rceil
$$

chunks, and a click then waits about $q$ at most, plus any queued work. Parsing for 400 ms in chunks of 10 ms makes 40 chunks, and the worst wait falls from about 400 ms to about 10 ms.

**Intuition:** A long meeting with short breaks still takes the same total time, but urgent questions get an answer during the breaks.

**Next follow-up:** Why does `await Promise.resolve()` inside a long loop fail to keep the page responsive?

**Answer:** It yields only to the microtask queue, and the browser empties that queue before it handles input or renders. I need a real task boundary, such as `setTimeout`, a `MessageChannel` message, or `scheduler.yield()` where the browser supports it.

```js
const log = [];
setTimeout(() => log.push("click"), 0);
(async () => {
  for (let i = 0; i < 3; i++) { log.push("micro" + i); await null; }
  for (let i = 0; i < 2; i++) { log.push("task" + i); await new Promise((r) => setTimeout(r, 5)); }
  console.log(log.join(" "));
})();
// prints: micro0 micro1 micro2 task0 click task1
```

**Second follow-up:** When do you choose a Web Worker?

**Answer:** I choose it for processor-heavy work, such as downsampling a large metric series. The worker has its own thread and event loop and cannot touch the DOM. Messages are copied by default, so I transfer an `ArrayBuffer` when the data is large.

## 9. Limiting concurrency

**One breath:** Mapping 500 runs to `fetch` calls starts 500 requests together, and `Promise.all` only waits for them. I use a small pool of async workers that share one index, so at most $k$ requests are in flight.

**Math:** With $n$ calls of equal length $t$ and a limit of $k$, the total time is

$$
T = \left\lceil \frac{n}{k} \right\rceil t.
$$

For $n = 500$, $k = 10$ and $t = 100$ ms, this is 5 seconds. That number is also a good argument for a batch endpoint on the server.

**Intuition:** Ten cashiers serve one line. Each cashier takes the next customer when the last one leaves.

```js
async function mapLimit(items, k, fn) {
  const out = new Array(items.length);
  let next = 0;
  const worker = async () => {
    while (next < items.length) {
      const i = next++;
      out[i] = await fn(items[i]);
    }
  };
  await Promise.all(Array.from({ length: Math.min(k, items.length) }, worker));
  return out;
}
let active = 0;
let peak = 0;
const job = async (x) => {
  peak = Math.max(peak, ++active);
  await new Promise((r) => setTimeout(r, 5));
  active--;
  return x * x;
};
mapLimit([1, 2, 3, 4, 5], 2, job).then((r) => console.log(r.join(","), "peak", peak));
// prints: 1,4,9,16,25 peak 2
```

**Next follow-up:** Why does `next++` need no lock?

**Answer:** The code between two `await` points runs to completion on one thread, so no other worker can interrupt the read and the increment. A race is still possible when a value is read before an `await` and written after it.

**Second follow-up:** What does this pool do when one call fails?

**Answer:** `Promise.all` rejects at once, but the other workers keep taking items. For a real page I would pass an `AbortSignal` and stop the workers, or record each error next to its item.

## 10. Link to the portal design

- **Run detail page:** Load the run, metrics and artifacts in parallel. Use `Promise.allSettled` so that a failed artifact panel does not hide the metrics.
- **Experiment search:** Combine debounce, `AbortController` and the latest-request check.
- **Promotion button:** Disable it while the request is in flight, send an idempotency key, and show the server's reason when it refuses.
- **Monitoring charts:** Aggregate on the server first. Downsample in a worker when the browser still receives too many points.
- **Live status:** Poll with a timer that starts after the previous response has finished. This prevents overlapping requests when the server is slow.

## 11. What to say about your own experience

The report shows that an honest limit did not end the interview. The candidate said that they had not used JavaScript for a long time and still received a verbal offer. Strong answers on model monitoring in the same round helped, so move the talk toward your strengths.

**Opening line:** "JavaScript is not one of my main languages. I can explain the model and trace the code, and I will tell you when I am unsure of a detail."

**Python comparison:** Python's `asyncio` also runs coroutines on one thread with an event loop. One difference is easy to state. Calling a JavaScript `async` function starts it at once, while calling a Python `async def` function only creates a coroutine that must be awaited or scheduled. Python's `asyncio` also has no separate microtask queue.

## Rapid fire

1. **Q:** What are the three states of a promise? **A:** They are pending, fulfilled and rejected.
2. **Q:** Can a settled promise change its state? **A:** No, it keeps its first result.
3. **Q:** What does an `async` function return? **A:** It always returns a promise, even when the body returns a plain value.
4. **Q:** What does `await 5` do? **A:** It gives 5, but the rest of the function still continues in a microtask.
5. **Q:** Is the function passed to `new Promise(...)` synchronous? **A:** Yes, it runs at once, and only the handlers run later.
6. **Q:** What does `finally` receive? **A:** It receives no arguments, and it passes the earlier result through unless it throws or returns a rejected promise.
7. **Q:** Does `fetch` reject on a 500 status? **A:** No, so the code must check `response.ok`.
8. **Q:** Which combinator never rejects because of an input? **A:** `Promise.allSettled` reports each result with its status.
9. **Q:** What does `Promise.any` reject with? **A:** It rejects with an `AggregateError` when every input rejects.
10. **Q:** Can you cancel a promise? **A:** No, but an `AbortController` can cancel the operation behind it when that operation supports a signal.
11. **Q:** Does a closure copy the variable? **A:** No, it keeps access to the variable itself, so it sees later changes.
12. **Q:** Why does `let` fix the loop puzzle? **A:** Each iteration gets its own variable.
13. **Q:** What is the difference between debounce and throttle? **A:** Debounce waits for a quiet period, and throttle allows at most one call in each interval.
14. **Q:** Which runs first, a resolved promise handler or `setTimeout(f, 0)`? **A:** The promise handler runs first, because it is a microtask.
15. **Q:** How many macrotasks run before the microtasks are emptied? **A:** One macrotask runs.
16. **Q:** Can microtasks block rendering? **A:** Yes, a microtask that always queues another one stops the page from painting.
17. **Q:** Is code before the first `await` asynchronous? **A:** No, it runs synchronously when the function is called.
18. **Q:** Does `forEach` wait for async callbacks? **A:** No, it ignores the promises that they return.
19. **Q:** Is JavaScript single-threaded? **A:** A page's main code runs on one thread, and Web Workers add more threads with separate event loops.
20. **Q:** Can single-threaded code have a race condition? **A:** Yes, other code can change shared state while a function waits at an `await`.
21. **Q:** What does a `then` handler that returns nothing pass on? **A:** It passes `undefined` to the next handler.
22. **Q:** When is `setImmediate` available? **A:** It is a Node.js function, and browsers do not support it as a standard.

## Mistakes that cost points

- Saying that `await` blocks the thread.
- Saying that async/await replaces promises, when it is built on them.
- Describing the queues without saying that the whole microtask queue empties after each task.
- Defining closures without one practical use.
- Forgetting that `Promise.all` does not cancel the remaining work.
