# b123 answer bank: React hooks questions and a code review

The interview snippet is missing from the source, so nobody can say which bug it held. This page prepares the concepts in the record and the usual bugs. The formulas are small models that make the rules exact, and an interviewer will rarely ask for them.

## Two-minute opening for step 1

"`useEffect` keeps a component in step with something outside React, such as a network connection, a timer or a browser API. React runs the effect after it has committed the render to the page. The dependency array tells React when to run it again. React compares each entry with its last value by `Object.is`. With no array, the effect runs after every render. With an empty array, it runs once after mount. The function I return is the cleanup. React runs it before the next run of the effect and when the component is removed. Most bugs come from three places: a value is missing from the array, the cleanup is missing, or the effect was not needed."

## How to run the review in step 2

1. **Say the intent:** State in one sentence what the component should do.
2. **Check each effect:** List the props, state and local values it reads, and compare that list with the array.
3. **Check cleanup:** Look for a timer, a subscription, a listener or a request, and find the code that stops it.
4. **Check the loop:** Ask whether the effect sets state that changes its own dependencies.
5. **Check refs and memos:** A ref should not feed the screen, and a memo should list everything it reads.
6. **Report:** Name the bug, the symptom and the fix, with the worst bug first.

## Concept 1: What useEffect does

**One breath:** `useEffect(setup, deps)` runs `setup` after React commits a render, so that the component can connect to a system outside React.

**Math:** Let $d_i^{(k)}$ be dependency $i$ in render $k$. After the first render, the effect runs again when

$$
\exists\, i:\ \neg\,\mathrm{Object.is}\left(d_i^{(k)},\, d_i^{(k-1)}\right)
$$

With an empty array there is no such $i$, so the effect never runs again. With no array, React skips the test and always runs the effect.

**Intuition:** Rendering should only compute what the screen looks like. The effect is the place for work that touches the outside world.

**Next follow-up:** Does it run before or after the browser paints?

**Answer:** It usually runs after paint. React can run it before paint when the render came from a direct user action such as a click. Code that must run before paint belongs in `useLayoutEffect`.

## Concept 2: The dependency array

**One breath:** The array must list every value from the component that the effect reads, because it describes the code and is not a schedule that you choose.

**Math:** Let $R$ be the set of reactive values that the effect reads, and let $D$ be the declared list. The effect is safe when

$$
R \subseteq D
$$

A value in $R \setminus D$ can be stale. A value in $D \setminus R$ only causes extra runs.

**Intuition:** Objects and functions made during render are new each time. `Object.is({}, {})` is false, so an object in the array makes the effect run after every render.

**Next follow-up:** An effect needs an options object. What do you do?

**Answer:** I build the object inside the effect and list the simple values it uses, such as `roomId`. If a child needs the same object, I can keep it stable with `useMemo`. I keep the `react-hooks/exhaustive-deps` lint rule on, and I change the code when it complains.

## Concept 3: Cleanup

**One breath:** The returned function undoes the setup, and React runs it with the old values before the next setup and once at unmount.

**Math:** Suppose the setup has run $n$ times and each run opens one subscription. The number still open is

$$
A_{\text{no cleanup}} = n, \qquad A_{\text{cleanup}} = 1
$$

After unmount, the second number falls to 0 and the first stays at $n$.

**Intuition:** Setup and cleanup are a pair, like opening and closing a file.

**Next follow-up:** What happens to a timer that is never cleared?

**Answer:** It keeps firing after the component is gone, and it keeps the values in its closure in memory. If the effect runs again, two timers are active and the state changes too often.

## Concept 4: Stale closures

**One breath:** A callback remembers the values from the render that created it, so a long-lived callback can read old state.

**Math:** Let $s_0$ be the state in the first render. An interval with an empty array calls `setSeconds(seconds + 1)`. After $n \ge 1$ ticks,

$$
s_{\text{stale}} = s_0 + 1, \qquad s_{\text{updater}} = s_0 + n
$$

**Intuition:** Each render is a photograph of the state. The timer keeps looking at the first photograph.

**Next follow-up:** Name three fixes.

**Answer:** The first fix is the updater form, `setSeconds((s) => s + 1)`, which reads the current state from React. The second fix lists the value as a dependency, which restarts the timer on every change. The third fix keeps the latest value in a ref and reads it in the callback. React 19.2 also has `useEffectEvent`, which lets an effect call code that always sees the latest props and state.

## Concept 5: Render loops

**One breath:** A loop happens when an effect sets state and that state change makes the same effect run again.

**Math:** The loop stops only if some render $k$ leaves every dependency unchanged:

$$
\exists\, k\ \forall\, i:\ \mathrm{Object.is}\left(d_i^{(k)},\, d_i^{(k-1)}\right)
$$

An array or object created in each render never meets this test.

**Intuition:** The effect changes its own trigger.

**Next follow-up:** Does setting the same value also loop?

**Answer:** It does not loop for a simple value. React compares the new state with the old one by `Object.is` and skips the update when they match, though it may render the component one more time first. A new array with equal contents counts as a different value.

## Concept 6: Race conditions in data fetching

**One breath:** Two requests can finish in the wrong order, so the cleanup must cancel or ignore the older one.

**Math:** Request 1 starts at time 0, and request 2 starts at time $\Delta$. Their latencies are $L_1$ and $L_2$. The old response wins when $L_1 > \Delta + L_2$. If both latencies are independent and exponential with rate $\lambda$, then

$$
P(L_1 > \Delta + L_2) = \tfrac{1}{2}\, e^{-\lambda \Delta}
$$

With a mean latency of 200 ms and a gap of 100 ms, this is about 0.30. The exponential model is only an illustration.

**Intuition:** The last response to arrive writes the state, and it may not belong to the last request.

**Next follow-up:** Do you prefer an ignore flag or `AbortController`?

**Answer:** An ignore flag is enough for correctness, because the old response can no longer set state. `AbortController` also stops the browser from waiting for the old response. I use the controller and check `signal.aborted` before I set state. In a real product I would use a data library that also handles caching and retries.

## Concept 7: useRef

**One breath:** `useRef` gives a box with a `current` field that survives renders, and changing it does not cause a render.

**Math:** Let $V$ be what the screen shows, $s$ the state, $p$ the props and $r$ the ref. A pure component satisfies

$$
V = f(p, s)
$$

The ref $r$ is not an input of $f$, so a change in $r$ alone never updates the screen.

**Intuition:** State is on the display board, and a ref is a note in your pocket.

**Next follow-up:** When do you use it?

**Answer:** I use it for a DOM node, for a timer id, and for the latest value that a callback needs. I read and write it in effects and event handlers. I avoid doing so during render, except to create an expensive object once.

## Concept 8: useMemo

**One breath:** `useMemo(fn, deps)` keeps the last result of a calculation and computes it again only when a dependency changes.

**Math:** Let $C$ be the cost of the calculation, $c$ the cost of comparing the dependencies, and $p$ the chance that nothing changed. The memo saves time when

$$
c + (1 - p)\,C < C \quad\Longleftrightarrow\quad p\,C > c
$$

**Intuition:** It is a cache with one entry. It pays off for heavy work with stable inputs.

**Next follow-up:** Can the program depend on the cached value being kept?

**Answer:** It should not. React documents `useMemo` as a performance tool and may drop the value. The code must stay correct if the function runs on every render. The function must also be pure, because Strict Mode calls it twice in development.

## Concept 9: useRef compared with useMemo

This is the follow-up from the source.

**One breath:** Both keep something between renders, but I write to a ref by hand, while React recomputes a memo from its dependencies.

| Point | `useRef` | `useMemo` |
|---|---|---|
| What it holds | any value that I change | the result of a pure function |
| Who updates it | my code, at any time | React, during render |
| Dependencies | none | an array |
| Causes a render | no | no |
| Safe to read in render | normally no | yes |
| Kept for the whole life of the component | yes | not promised |
| Main use | DOM nodes, timer ids, latest values | heavy calculations, stable references |

**Math:** A memo is a function of its inputs, $m_k = f(d^{(k')})$, where $k' \le k$ is the last render in which a dependency changed. A ref has no such formula, because $r$ is whatever the last assignment stored.

**Intuition:** A memo is derived data, and a ref is private memory.

**Next follow-up:** Can you build one from the other?

**Answer:** A memo can be imitated with a ref that stores the last dependencies and the last result. That code writes to a ref during render, so I would use `useMemo` in real code. The object from `useRef(x)` acts like `useState(() => ({ current: x }))[0]`, because its identity never changes.

## Concept 10: useCallback and React.memo

**One breath:** `useCallback` keeps a function reference stable, and that helps mainly when a memoized child or a dependency array compares it.

**Math:** The two hooks are related by

$$
\texttt{useCallback}(f, D) \equiv \texttt{useMemo}(() \Rightarrow f,\ D)
$$

A child wrapped in `React.memo` skips a render caused by its parent when every prop $q_j$ passes $\mathrm{Object.is}(q_j^{\text{new}}, q_j^{\text{old}})$. One unstable prop breaks the skip.

**Intuition:** `React.memo` checks whether the props are the same, and `useCallback` makes that check succeed for functions.

**Next follow-up:** Should you wrap every function?

**Answer:** I would not. A plain child renders again anyway, so the hook adds code with no gain. I measure with the React Profiler first. The React Compiler can also add this memoization at build time.

## Concept 11: useEffect compared with useLayoutEffect

**One breath:** `useLayoutEffect` runs after the DOM changes and before the paint, so it can measure and fix the layout without a flicker.

**Math:** At 60 frames per second the budget for one frame is

$$
\frac{1000\ \text{ms}}{60} \approx 16.7\ \text{ms}
$$

Work in a layout effect uses this budget and delays the paint.

**Intuition:** The user should see only the final layout, so the measurement has to finish first.

**Next follow-up:** Give one correct use.

**Answer:** A tooltip needs its own height before React can place it. I measure it in `useLayoutEffect` and set the position, and the user never sees the wrong place.

## Concept 12: Cases that need no effect

**One breath:** A value that comes from props or state should be computed during render, and work caused by a click belongs in the click handler.

**Math:** If $t = g(s)$, then storing $t$ as state creates two copies that can differ. The effect version commits one render with the old $t$, so each change costs two renders where one is enough.

**Intuition:** A stored copy has to be kept in step, and a computed value is always in step.

**Next follow-up:** How do you reset all state when an id changes?

**Answer:** I give the component a `key`, such as `<LiveComments key={roomId} roomId={roomId} />`. React then removes the old instance and mounts a new one with fresh state.

## Concept 13: Strict Mode and the rules of hooks

**One breath:** In development, Strict Mode runs an extra setup and cleanup to expose a missing cleanup, and hooks must run in a fixed order because React finds their state by position.

**Math:** Suppose render $k$ calls hooks $h_1, \dots, h_n$. React gives the $j$-th call the $j$-th slot. If a condition skips $h_2$, then $h_3$ reads the slot of $h_2$, and every later hook is off by one.

**Intuition:** The slots are numbered lockers with no names on them.

**Next follow-up:** How do you handle the double run?

**Answer:** I write a cleanup that makes setup, cleanup, setup look the same as one setup. I do not block the second run with a ref, because that hides the missing cleanup. Production builds run the effect once per mount.

## Model review: snippet A

1. **Stale closure:** The callback always computes `0 + 1`, so the screen shows 1 and stays there. A small model of the hook rules, written in plain JavaScript without React, showed 1 after 5 ticks. The fixed version showed 5.
2. **Missing cleanup:** The timer survives unmount. In development, Strict Mode also leaves two timers running.

```jsx
useEffect(() => {
  const id = setInterval(() => setSeconds((s) => s + 1), 1000);
  return () => clearInterval(id);
}, []);
```

**Extra point:** Browsers slow down timers in background tabs, so counting ticks drifts. An exact timer stores the start time and shows the difference from the current time.

## Model review: snippet B

1. **Race condition:** A slow response for an old query can replace the new list.
2. **No error path:** A failed request is never caught, and an HTTP 500 response is treated as data.
3. **Derived state:** `total` is a copy of `rows.length`, so the effect causes an extra render and a short mismatch.
4. **Unescaped query:** A search for `a&b` breaks the URL, so the code needs `encodeURIComponent`.

```jsx
function SearchResults({ query }) {
  const [rows, setRows] = useState([]);
  const [error, setError] = useState(null);

  useEffect(() => {
    const controller = new AbortController();
    const { signal } = controller;

    async function load() {
      try {
        const url = `/api/search?q=${encodeURIComponent(query)}`;
        const res = await fetch(url, { signal });
        if (!res.ok) throw new Error(`HTTP ${res.status}`);
        const data = await res.json();
        if (signal.aborted) return;
        setRows(data);
        setError(null);
      } catch (err) {
        if (!signal.aborted) setError(err);
      }
    }

    load();
    return () => controller.abort();
  }, [query]);

  if (error) return <p role="alert">The search failed.</p>;
  return (
    <section>
      <h2>{rows.length} results</h2>
      <ul>{rows.map((r) => <li key={r.id}>{r.title}</li>)}</ul>
    </section>
  );
}
```

**Extra point:** A search box should also debounce the query, so that each key press does not send a request.

## Model review: snippet C

Report the bugs in this order:

1. **Async effect:** An `async` function returns a promise, and React expects a cleanup function or nothing. React warns in development. When the effect runs again or the component unmounts, React calls the promise as if it were the cleanup, and this throws an error. Here the first new render is enough to trigger it. The async code must sit inside the effect. The request also has no error path and can race.
2. **Request loop:** `options` is a new object in every render, so the effect runs after every render. The crash in bug 1 hides this at first. Once the async code is moved inside the effect, the component fetches, sets a new array, renders and fetches again without end.
3. **Stale list:** The subscription callback keeps the empty list from the first render. Each new comment replaces the whole list with one comment.
4. **Wrong room and leak:** The empty array hides `roomId`, so a room change keeps the old subscription. No cleanup calls the unsubscribe function.
5. **Stale filter:** `useMemo` reads `keyword` but does not list it. Typing in the box does not change the list until `comments` itself changes.
6. **Ref on the screen:** `countRef.current` is read during render and is computed from the stale list. The comments that the fetch loaded never change it. The count is derived data, so `comments.length` is enough.
7. **Index as key:** A filter shifts the positions, so React can match a row with the wrong comment. The key should be `c.id`.

```jsx
function mergeById(older, newer) {
  const byId = new Map();
  for (const c of [...older, ...newer]) byId.set(c.id, c);
  return [...byId.values()];
}

// The parent renders <LiveComments key={roomId} roomId={roomId} pageSize={50} />.
function LiveComments({ roomId, pageSize }) {
  const [comments, setComments] = useState([]);
  const [keyword, setKeyword] = useState("");
  const [error, setError] = useState(null);

  useEffect(() => {
    return subscribe(roomId, (comment) => {
      setComments((prev) => mergeById(prev, [comment]));
    });
  }, [roomId]);

  useEffect(() => {
    const controller = new AbortController();
    const { signal } = controller;

    async function loadHistory() {
      try {
        const res = await fetch(
          `/api/rooms/${encodeURIComponent(roomId)}/comments?size=${pageSize}`,
          { signal }
        );
        if (!res.ok) throw new Error(`HTTP ${res.status}`);
        const history = await res.json();
        if (signal.aborted) return;
        setComments((prev) => mergeById(history, prev));
        setError(null);
      } catch (err) {
        if (!signal.aborted) setError(err);
      }
    }

    loadHistory();
    return () => controller.abort();
  }, [roomId, pageSize]);

  const visible = useMemo(
    () => comments.filter((c) => c.text.includes(keyword)),
    [comments, keyword]
  );

  return (
    <section>
      <input value={keyword} onChange={(e) => setKeyword(e.target.value)} />
      {error && <p role="alert">Old comments did not load.</p>}
      <p>{comments.length} comments</p>
      <ul>{visible.map((c) => <li key={c.id}>{c.text}</li>)}</ul>
    </section>
  );
}
```

**Why the merge is needed:** A live comment can arrive before the history does. A plain `setComments(history)` would delete it, and the merge keeps it without duplicates.

**Is useMemo needed here:** The filter costs $O(n)$ string checks. For a short list the memo is optional, and saying so shows judgment. For a busy live room, the bigger gains are to cap the list, to batch updates and to draw only the visible rows.

## Rapid-fire questions

1. **When does an effect with no array run?** It runs after every render of the component.
2. **When does an effect with an empty array run?** It runs once after mount, and once more in development Strict Mode.
3. **How does React compare dependencies?** It uses `Object.is` on each entry and does not look inside objects.
4. **Is `Object.is(NaN, NaN)` true?** It is true, so a `NaN` dependency does not cause a new run.
5. **When does cleanup run?** It runs before the next setup and at unmount.
6. **Which values does cleanup see?** It sees the props and state of the render that created it.
7. **Can the effect function be async?** It should not be, because it would return a promise. An async function can be defined and called inside it.
8. **Does changing a ref cause a render?** It does not.
9. **Should a ref be a dependency?** The ref object never changes, so it adds nothing. A change to `ref.current` does not start an effect either.
10. **What does `useCallback` cache?** It caches the function itself and does not cache the result of calling it.
11. **Does `useMemo` make the first render faster?** It does not, because the first calculation still runs.
12. **Do effects run during server rendering?** They do not. They run in the browser after hydration.
13. **In which order do parent and child effects run?** The effects of the child run first.
14. **Can a hook sit inside an `if` block?** It cannot, because hooks need the same order in every render. The `use` function in React 19 is an exception.
15. **What does `useState(() => init())` do?** It runs `init` only for the first render, and `useState(init())` calls it in every render.
16. **Why use `setCount((c) => c + 1)`?** Several updates in one batch then build on each other.
17. **What is automatic batching?** React 18 groups state updates into one render, also inside promises and timers.
18. **When is an index a safe key?** It is safe when the list never changes order, never gets filtered and has no state in its rows.
19. **When do you choose `useReducer`?** I choose it when several state fields change together or when the next state depends on complex rules.
20. **Which hook reads an external store?** `useSyncExternalStore` does, and it keeps all components on the same snapshot.
21. **What is a custom hook?** It is a function that starts with `use` and calls other hooks. It shares logic, and each caller gets its own state.
22. **How do you find a slow render?** I record it with the React Profiler, find the component that takes the most time, and only then add memoization.
23. **How do you test an effect?** I render the component with a fake timer or a fake server, change a prop, unmount it, and check that the cleanup ran.

## Mistakes that cost points

- The candidate says that `useEffect` is only "componentDidMount" and never mentions synchronization or cleanup.
- The candidate silences the lint rule and does not fix the dependency.
- The candidate wraps everything in `useMemo` before measuring.
- The candidate fixes the first bug and stops reading. The snippet may hold a second one.

## If you do not know the answer

Say which rule you are sure of, and reason from it aloud. For example: "I know that each render has its own values, so this callback must see the old count." Clear reasoning from one correct rule is better than a guess about an API name.
