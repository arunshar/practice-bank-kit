# p084: Answer bank for React and frontend concepts

**How to use this file:** Say the one-breath answer first and then stop. Give the intuition or the math only when the interviewer asks for more. The code samples are short sketches for speaking, and they were not run.

**The execution model in one breath:** A state update schedules a render. React calls the components to build a new element tree, compares it with the current tree, and commits the differences to the DOM. The browser then paints, and passive effects run, usually after that paint.

Most answers below attach to one of those steps.

| Step | What happens | Can React interrupt it? | Concepts |
|---|---|---|---|
| Schedule | React gives the update a priority. | It can reorder work by priority. | 4 |
| Render | React calls components and diffs the trees. | Yes, for concurrent updates. | 1, 2, 4 |
| Commit | React changes the DOM, sets refs and runs layout effects. | No | 1, 3 |
| Paint | The browser computes style and layout, then draws pixels. | React does not control it. | 7 |
| Passive effects | React runs `useEffect` cleanups and callbacks. | No | 3 |

## 1. What the Virtual DOM is

**One breath:** The Virtual DOM is a tree of plain JavaScript objects that describes what the UI should look like. React builds a new tree on each render, compares it with the previous one, and applies only the differences to the real DOM. That comparison is called reconciliation.

**Math:** A general algorithm for the smallest edit between two trees of $n$ nodes costs about $O(n^3)$. React uses two rules of thumb to bring the cost down to

$$
O(n)
$$

For $n = 1000$, that is about $10^3$ steps where the general method needs about $10^9$.

1. Elements of different types produce different trees, so React discards the old subtree and builds a new one.
2. A `key` tells React which child is the same item across renders.

**Intuition:** An architect marks up a new floor plan against the old one. The builder then changes only the marked walls.

**Worked example with keys:** The list A, B, C, D becomes X, A, B, C, D.

- **With stable keys:** React matches the four old rows and inserts one new node. It performs 1 insertion.
- **With index keys:** Position 0 changes from A to X, position 1 from B to A, and so on. React updates 4 rows in place and inserts 1 row at the end.
- **The correctness bug:** Local state stays with the position. Text typed into row A now appears beside X.

**Next follow-up:** What is a fiber, and how does it differ from an element?

**Answer:** An element is an immutable description that a render returns. A fiber is React's internal, mutable record for one component instance. It holds the hooks, the pending updates and links to its parent, child and sibling. Those links let React pause a render and resume it later. React keeps a current tree and a work-in-progress tree, and it swaps them at commit.

**A deeper follow-up:** Does React find the fewest moves when a keyed list is reordered?

**Answer:** It does not. React scans the new list from left to right and remembers the largest old index it has kept in place. Suppose A, B, C, D becomes D, A, B, C. React keeps D and moves the other three, although moving D alone would be enough. The result is still correct, and the scan stays linear.

## 2. How the Virtual DOM helps React

**One breath:** It lets me write the UI as a function of state, while React works out the DOM changes. It also lets React batch updates, pause a render before anything is visible, and target other platforms such as native apps. It is not automatically faster than careful hand-written DOM code.

**Math:** Let $C_{\text{render}}$ be the cost of calling components, $C_{\text{diff}}$ the cost of comparing, and $k$ the number of DOM changes. Then

$$
T_{\text{update}} = C_{\text{render}} + C_{\text{diff}} + k \cdot C_{\text{DOM}}
$$

Hand-written code that already knows the $k$ changes pays only the last term. React pays the first two terms to discover them.

**Intuition:** The Virtual DOM is a draft. A writer can revise or discard a draft at no cost to readers, because only the final copy is published.

**Next follow-up:** If the diff is overhead, how do you reduce it?

**Answer:** I shrink the first two terms. I keep state close to where it is used, so fewer components render. I wrap costly children in `memo` when their props stay equal, and I virtualize long lists so that only visible rows exist. The React Compiler can also add memoization at build time. I measure with the Profiler before I change anything.

**A deeper follow-up:** Do all frameworks use a Virtual DOM?

**Answer:** They do not. Svelte compiles components into direct DOM updates, and Solid tracks fine-grained dependencies with signals. They avoid most diffing, but they place more work in a compiler or a dependency graph.

## 3. Hooks: which ones and why

**One breath:** Hooks let a function component keep state and connect to systems outside React. I use `useState` for values that affect the screen, `useRef` for values that do not, and `useEffect` to synchronize with something external. I add `useMemo` and `useCallback` only after I measure a need, and I extract repeated logic into custom hooks.

**Hook table:**

| Hook | Purpose | Common mistake |
|---|---|---|
| `useState` | It stores a value and triggers a render when the value changes. | The code mutates an object in place, so React sees the same reference. |
| `useReducer` | It handles several related values or complex transitions. | The reducer contains side effects. |
| `useEffect` | It synchronizes with a network, a timer or a subscription. | The effect derives state that render could compute. |
| `useLayoutEffect` | It measures layout before the browser paints. | Slow work inside it delays the paint. |
| `useRef` | It keeps a mutable value or a DOM node without a render. | The code reads or writes it during render. |
| `useMemo` | It caches a computed value between renders. | The calculation is cheaper than the cache. |
| `useCallback` | It keeps a function reference stable. | The child is not wrapped in `memo`, so nothing is saved. |
| `useContext` | It reads a value from a provider above. | One large, changing value makes every consumer render. |

**Example for `useEffect`:** This effect loads a user and ignores a response that arrives too late.

```jsx
useEffect(() => {
  const controller = new AbortController();
  fetch(`/api/users/${id}`, { signal: controller.signal })
    .then((r) => {
      if (!r.ok) throw new Error(`HTTP ${r.status}`);
      return r.json();
    })
    .then((data) => {
      if (!controller.signal.aborted) setUser(data);
    })
    .catch((e) => {
      if (!controller.signal.aborted) setError(e);
    });
  return () => controller.abort();
}, [id]);
```

The cleanup runs before the next effect and on unmount. Without it, a slow response for an old `id` could overwrite the new user. Both handlers check the signal, so a late error for an old `id` is ignored too.

**Example for `useMemo`:** This line sorts again only when `rows` changes.

```jsx
const sorted = useMemo(() => [...rows].sort((a, b) => a.t - b.t), [rows]);
```

**Example for `useCallback`:** A memoized `Row` can skip its render, because `onSelect` keeps the same reference.

```jsx
const onSelect = useCallback((id) => setSelected(id), []);
return rows.map((r) => <Row key={r.id} row={r} onSelect={onSelect} />);
```

**Example for `useRef`:** The ref holds a DOM node, and a click handler focuses it.

```jsx
const input = useRef(null);
return (
  <>
    <input ref={input} />
    <button onClick={() => input.current.focus()}>Edit</button>
  </>
);
```

**Example for a custom hook:** This hook debounces a value, so a search box sends fewer requests.

```jsx
function useDebouncedValue(value, delay) {
  const [settled, setSettled] = useState(value);
  useEffect(() => {
    const t = setTimeout(() => setSettled(value), delay);
    return () => clearTimeout(t);
  }, [value, delay]);
  return settled;
}
```

**Math:** Let $p$ be the chance that the inputs are unchanged, $C_{\text{work}}$ the cost of the work, and $C_{\text{check}}$ the cost of comparing the inputs. Memoization saves time when

$$
p \cdot C_{\text{work}} > C_{\text{check}}
$$

If a parent creates a new object prop on every render, then $p = 0$ and the memo only adds cost.

**Intuition:** State is what the audience sees on stage. A ref is a note in the actor's pocket. An effect is a phone call to someone outside the theater.

**Next follow-up:** Why must hooks run in the same order on every render?

**Answer:** React stores hook state in a list on the fiber and matches each call by its position. A hook inside a condition would shift every later position, so state would land in the wrong hook. For that reason, hooks belong at the top level of a component or another hook. The React 19 `use` API is an exception, because it may appear inside conditions and loops.

**A deeper follow-up:** What is a stale closure?

**Answer:** Each render creates new functions that capture the props and state of that render. An interval created once with `[]` keeps reading the first value of `count`. I fix it with the updater form `setCount(c => c + 1)`, or I list the real dependencies.

**One more follow-up:** When do you not need an effect?

**Answer:** I compute derived values during render, and I put logic caused by a click in the event handler. An effect that copies props into state causes an extra render and can show stale data for one frame.

## 4. React 18 concurrent features

**One breath:** React 18 made rendering interruptible. With `createRoot`, React can start a low-priority render, pause it for typing, and then resume it or discard it. The visible tools are automatic batching, `startTransition`, `useDeferredValue`, and Suspense with streaming server rendering.

**What changed:**

| Feature | Effect |
|---|---|
| `createRoot` | It replaces `ReactDOM.render` and turns on the new behavior. |
| Automatic batching | Updates in promises, timers and native handlers now share one render. |
| `startTransition`, `useTransition` | They mark an update as non-urgent. The hook also returns `isPending`. |
| `useDeferredValue` | It lets a slow part of the screen lag behind a fast value. |
| Streaming server rendering | The server sends HTML in pieces, split at Suspense boundaries. |
| Selective hydration | React hydrates boundaries separately and favors the one the user touches. |
| `useId`, `useSyncExternalStore` | They give matching ids on server and client, and safe reads of outside stores. |
| Strict Mode check | In development, React mounts, unmounts and remounts each new component to expose missing cleanup. |

**Math:** A 60 Hz screen allows

$$
\frac{1000}{60} \approx 16.7 \text{ ms}
$$

per frame. A blocking render of 200 ms covers about $200 / 16.7 \approx 12$ frames, so typing feels frozen. A concurrent render yields to the browser about every 5 ms, so a key press waits for one slice. The total work does not shrink.

**Intuition:** One cook prepares a banquet and also serves walk-in customers. The cook can set the banquet aside between steps. The cook has not become faster, but no customer waits for the whole banquet.

**Example:** The input updates at once, and the heavy list follows.

```jsx
function onChange(e) {
  setText(e.target.value);
  startTransition(() => setQuery(e.target.value));
}
```

**Next follow-up:** Is this multithreading?

**Answer:** It is not. JavaScript still runs on one main thread, and React yields between units of work. The commit is synchronous, so the user never sees a half-updated tree. One very slow component also blocks, because React can pause only between components.

**A deeper follow-up:** How does a transition differ from debounce?

**Answer:** Debounce waits for a fixed quiet time and runs the work once. A transition starts at once and gives way when urgent input arrives, so a fast device sees no added delay. Debounce still helps with network calls, because a transition does not reduce the number of requests.

**One more follow-up:** What is tearing?

**Answer:** A paused render can read an outside store twice and see two values, so parts of one screen disagree. `useSyncExternalStore` detects the change and renders again synchronously. React state does not have this problem, because each render reads a fixed snapshot.

## 5. Server components and client components

**One breath:** A server component runs only on the server or at build time, and its code never reaches the browser. It can read a database directly, but it cannot hold state, run effects or handle events. A client component can do those things, and its code ships in the bundle.

**Comparison:**

| Question | Server component | Client component |
|---|---|---|
| Where does it run? | It runs on the server or at build time. | It runs in the browser, and usually also on the server for the first HTML. |
| Does its code ship to the browser? | No | Yes |
| Can it use state, effects and event handlers? | No | Yes |
| Can it be an async function that awaits data? | Yes | No |
| How is it marked? | It is the default in a framework that supports it. | The file starts with `"use client"`. |

**Math:** Let $S$ be the size of the shipped code in megabits and $B$ the bandwidth in megabits per second. The download time is

$$
T_{\text{download}} = \frac{S}{B}
$$

Suppose a markdown library adds 200 KB, which is 1.6 megabits. On a 4 megabit per second link it costs $1.6 / 4 = 0.4$ seconds, before parsing. A server component removes that cost, because only the rendered result travels.

**Intuition:** A restaurant kitchen sends out a finished plate. The diner never carries the oven home. A client component is the small grill at the table, which the diner must be able to touch.

**Rules at the boundary:**

- The `"use client"` directive marks an entry point. Every module that file imports also joins the client bundle.
- A client component cannot import a server component and keep it on the server. It can receive one as `children`.
- Props that cross the boundary must be serializable. An ordinary function cannot cross, but a server function can.
- The `"use server"` directive marks server functions that the client can call. It does not mark a server component.

**Next follow-up:** How do server components differ from server-side rendering?

**Answer:** Server-side rendering turns components into HTML for a fast first view. The browser still downloads client component code and hydrates it, which means that React attaches state and event handlers to the existing HTML. Server components produce a serialized tree that needs no hydration and can refresh without losing client state. Frameworks often use both together.

**A deeper follow-up:** What causes a hydration mismatch, and how do you fix it?

**Answer:** The first client render must match the server HTML. Reading the clock, a random number, the locale or `window` during render breaks that match. I move the browser-only value into an effect, or I pass the server value down as a prop. I use `useId` for ids.

**One more follow-up:** What is the security risk?

**Answer:** A server function is a public endpoint, even if no button shows it. I check the login, the permission and the input inside each one. I also return only the fields the client needs, because every prop sent to a client component is visible in the browser.

**Version note:** React 18 introduced the groundwork, and frameworks shipped server components on canary builds. React 19 made them stable.

## 6. Error handling in React

**One breath:** I put error boundaries around parts of the page that can fail alone, and each one shows a fallback and logs the error. Boundaries catch errors thrown while React renders. I handle event handlers and network calls with `try` and `catch`, and I keep expected failures as ordinary state.

**Example:** React itself supports a boundary only as a class, and many teams use a small library that wraps it.

```jsx
class ErrorBoundary extends React.Component {
  state = { error: null };
  static getDerivedStateFromError(error) {
    return { error };
  }
  componentDidCatch(error, info) {
    report(error, info.componentStack);
  }
  render() {
    return this.state.error ? this.props.fallback : this.props.children;
  }
}
```

**What a boundary catches:** It catches errors from rendering, class lifecycle methods, constructors and effect callbacks in the tree below it.

**What a boundary does not catch:**

| Case | What I do |
|---|---|
| Event handlers | I use `try` and `catch`, and then I set error state. |
| Timers and promise callbacks | I catch the rejection and set error state. |
| Errors during server rendering | The class boundary does not run there. Streaming sends the nearest Suspense fallback, and the client tries again. |
| Errors in the boundary itself | A boundary higher in the tree catches them. |

**React 19 exception:** An error thrown inside the function passed to the `startTransition` from `useTransition` does reach the nearest boundary.

**Math:** Suppose a page has $m$ independent widgets, and each fails with probability $q$. Without boundaries, any failure removes the whole page, so

$$
P(\text{blank page}) = 1 - (1 - q)^m
$$

For $m = 10$ and $q = 0.01$, that is $1 - 0.99^{10} \approx 0.096$. With one boundary per widget, the user loses about $mq = 0.1$ widgets per view, and the page stays up.

**Intuition:** Boundaries are watertight doors in a ship. A leak floods one room, and the ship stays afloat.

**Next follow-up:** What happens when no boundary exists?

**Answer:** React unmounts the whole root, and the user sees a blank page. React chose this because a broken UI can mislead people, for example by showing the wrong payment amount. I therefore keep one boundary at the root and more around each main section.

**A deeper follow-up:** How does the user recover?

**Answer:** The fallback offers a retry button that clears the error state. The cause must also be cleared, or the same error returns. Changing the `key` of the boundary, for example to the route or the item id, resets it when the user moves on.

**One more follow-up:** How do you send an async error to a boundary?

**Answer:** I catch the error, store it in state, and throw it during the next render. Data libraries with Suspense support do this for me.

## 7. Core CSS

**One breath:** CSS decides which rule wins, computes a box for each element, and places the boxes through a layout mode. The cascade picks the winner by origin and importance, then layer, then specificity, then source order. I use flexbox for one direction, grid for two, and positioning for overlays.

### Box model

**Math:** With declared width $w$, padding $p$ and border $b$ on each side, the rendered width is

$$
W_{\text{content-box}} = w + 2p + 2b, \qquad W_{\text{border-box}} = w
$$

For 200 px, 20 px and 5 px, `content-box` gives $200 + 40 + 10 = 250$ px. The `border-box` width stays 200 px, and the content shrinks to 150 px. Margin lies outside in both cases.

### Specificity

**Math:** Specificity is a triple $(a, b, c)$ that counts ids, then classes with attributes and pseudo-classes, then element types with pseudo-elements. Triples compare from left to right, so no number of classes can beat one id.

- The selector `#nav .item a` scores $(1, 1, 1)$.
- The selector `.a.b.c.d` scores $(0, 4, 0)$ and loses to it.
- `:where()` adds nothing. `:is()` and `:not()` take the score of their most specific argument.

### Flexbox

**Math:** Let item $i$ have basis $b_i$ and grow factor $g_i$ in a container of width $W$. When there is free space and the factors sum to at least 1, its width is

$$
w_i = b_i + \frac{g_i}{\sum_j g_j}\Big(W - \sum_j b_j\Big)
$$

Take $W = 600$ and three items with basis 100 and factors 1, 1 and 2. The free space is 300, so the widths are 175, 175 and 250. This formula ignores gaps and minimum or maximum sizes.

### Positioning and stacking

- `static` keeps the element in normal flow, and `relative` shifts it while its original space remains.
- `absolute` removes it from the flow and places it against the nearest positioned ancestor.
- `fixed` normally uses the viewport, but an ancestor with a `transform` takes over that role.
- `sticky` acts as relative until it reaches a scroll offset, and it stays inside its parent.
- A `z-index` competes only inside its own stacking context. An `opacity` below 1 or a `transform` creates a new context.

**Intuition:** A stacking context is a folder of papers. Reordering the pages inside one folder never lifts a page above another folder.

### Responsive layout

I start with the small screen and add `min-width` media queries. I use `rem` for text, so it follows the user's font size. Container queries let a component respond to its own container and not to the whole window.

**Next follow-up:** When do you pick grid over flexbox?

**Answer:** I pick grid when rows and columns must line up together, as in a page shell or a card gallery. I pick flexbox when items flow along one line and share space by content, as in a toolbar.

**A deeper follow-up:** Which properties are cheap to animate?

**Answer:** The browser runs style, layout, paint and composite in that order. Changing `width` or `top` reruns layout. Changing `transform` or `opacity` can usually skip to compositing, so those two animate smoothly.

**One more follow-up:** Why does a long word overflow a flex item?

**Answer:** A flex item has an automatic minimum width equal to its smallest content size, so it refuses to shrink. I set `min-width: 0` on the item and then allow the text to wrap or truncate.

## 8. Diagnosing UI issues and structuring components

### Diagnosing a UI issue

**One breath:** I reproduce the bug with the smallest steps, and then I decide which layer is wrong: data, state, render, style or browser. I check one layer at a time with the developer tools. After the fix, I add a test that fails without it.

**Order of checks:**

1. **Reproduce:** I record the browser, the screen size, the account and the exact steps.
2. **Console and network:** I look for errors, failed requests and wrong response data.
3. **State:** React DevTools shows whether the props and state are correct.
4. **DOM:** If the state is right and the markup is wrong, the render logic or a key is at fault.
5. **CSS:** If the markup is right, I read the computed styles and see which rule was overridden.
6. **Speed:** For slowness, I record the React Profiler and the browser Performance panel.

**Math:** Halving is the fastest way to isolate a cause. A regression among $N$ commits takes about

$$
\lceil \log_2 N \rceil
$$

tests with `git bisect`. For 1000 commits, that is about 10 tests. The same idea works when I remove half of a page at a time.

**Intuition:** An electrician tests the wire at the middle. One reading rules out half of the house.

**Next follow-up:** A button does nothing on one page. What do you check?

**Answer:** I inspect the point under the cursor first, because an invisible overlay often takes the click. Next I check `disabled` and `pointer-events`, and then whether the handler is attached and runs. If the page was rendered on the server, I check whether hydration failed.

**A deeper follow-up:** Typing in a form is slow. What do you do?

**Answer:** I record a Profiler session and find which components render on each key press. The usual cause is state held too high in the tree. I move the state into the field, memoize the costly sibling, or defer the slow part with `useDeferredValue`. I then record again to confirm the gain.

### Structuring components

**One breath:** I give each component one job and keep state at the lowest common parent that needs it. Data flows down through props, and events flow up through callbacks. I separate data loading from display, and I reuse logic through custom hooks.

**Example:** A search page divides in this way.

```text
SearchPage            owns the query and loads the results
  SearchBox           receives value and onChange
  FilterPanel         receives filters and onChange
  ResultList          receives items, loading and error
    ResultRow         receives one item
```

**Math:** Suppose a component has $k$ independent boolean props. It then has $2^k$ possible states, so five flags give 32. A single `status` field with the values idle, loading, error and success has 4. Fewer states mean fewer impossible screens and fewer tests.

**Intuition:** A good component is like a kitchen drawer with a label. People find what they need, and they can replace the drawer without moving the others.

**Next follow-up:** When do you split a component?

**Answer:** I split it when parts change for different reasons, when a part has its own state, or when I need to test it alone. Length by itself is a weak reason. I wait for a second or third real use before I build a shared abstraction.

**A deeper follow-up:** How do you avoid prop drilling?

**Answer:** I try composition first and pass elements as `children`, so the middle layers never see the props. I use context for values that change rarely, such as the theme or the user. I use a store with selectors for shared state that changes often. Server data belongs in a query cache, which also handles staleness.

**One more follow-up:** How do you make components accessible?

**Answer:** I use native elements such as `button` and `label`, because they bring keyboard and screen reader support. I keep focus visible, move it into a dialog when it opens, and return it on close. I check that normal text has a contrast ratio of at least 4.5 to 1.

## 9. Bridge to the coding part

These answers cover only what the interviewer may ask aloud. The full solutions are in p009 and p047.

**Debounce in one breath:** Debounce runs a function only after calls have stopped for `delay` milliseconds. Trailing mode fires at the end of the quiet period, and leading mode fires on the first call of a burst. `cancel()` clears the pending timer and resets the state.

**Math for debounce:** Each call costs $O(1)$ time, and the wrapper stores one timer and the last arguments, which is $O(1)$ space. A burst of 10 key presses with gaps shorter than `delay` causes 1 trailing call.

**Intuition:** An elevator door waits until people stop walking in. Each new person restarts the wait.

**Next follow-up:** How does throttle differ, and what goes wrong with debounce in React?

**Answer:** Throttle runs at most once per interval while calls continue, so it suits scrolling. In React, creating the debounced function during render makes a new timer each time, so nothing is debounced. I keep one stable instance and call `cancel()` on unmount.

**Merge intervals in one breath:** I sort by start and scan once. If the next start is at most the current end, I extend the current end to the larger end. Otherwise I begin a new interval.

**Math for merge intervals:** Sorting costs $O(n \log n)$ and the scan costs $O(n)$. The output needs up to $O(n)$ space.

**Intuition:** After sorting, an interval can only overlap the group that is currently open.

**Next follow-up:** Do intervals that share an endpoint merge?

**Answer:** They do under the statement in p009, so [1,2] and [2,3] become [1,3]. I confirm this rule before I write the comparison.

## Rapid-fire questions

1. **What does a render mean in React?** React calls the component to get elements. It does not mean that the DOM changed.
2. **What triggers a render?** A state change, a parent render or a context change triggers it. A prop change arrives through a parent render.
3. **Does `memo` stop every render?** It does not. The component still renders when its own state or a context it reads changes.
4. **Why is state immutable?** React compares references with `Object.is`, so a mutated object looks unchanged.
5. **What does `setCount(count + 1)` called twice in one handler do?** It adds 1, because both calls read the same snapshot. The updater form adds 2.
6. **When does `useEffect` run with `[]`?** It runs after the first commit, and its cleanup runs on unmount. Strict Mode adds one extra cycle in development.
7. **When do you need `useLayoutEffect`?** I need it when I measure the DOM and must adjust it before the user sees a flicker.
8. **Can `useMemo` guarantee that a value is kept?** It cannot. React may drop the cache, so the code must be correct without it.
9. **What is a controlled input?** React state supplies its value, and `onChange` updates that state. An uncontrolled input keeps its value in the DOM.
10. **Why should a random number never be a key?** Each render creates new keys, so React remounts every row and loses its state and focus.
11. **When are index keys safe?** They are safe when the list never reorders, never filters and holds no local state.
12. **What does Suspense do?** It shows a fallback while a child waits for code or for data from a source that supports Suspense.
13. **Does Suspense see a fetch inside `useEffect`?** It does not, because the component has already rendered without waiting.
14. **Can a transition control a text input?** It cannot. The input value must update urgently, and only the derived work goes into the transition.
15. **What is a portal?** It renders children into another DOM node, which suits dialogs. Events still bubble through the React tree.
16. **How do you force a component to reset?** I change its `key`, and React mounts a new instance.
17. **What is code splitting?** It loads part of the bundle on demand, for example with `lazy` and Suspense.
18. **How do `display: none` and `visibility: hidden` differ?** The first removes the box from layout. The second keeps the space and hides the content.
19. **How do `em` and `rem` differ?** For lengths such as padding, `em` follows the element's own font size, and `rem` follows the root font size.
20. **What is margin collapse?** Vertical margins of adjacent blocks combine into the larger one. It does not happen between flex or grid items.
21. **How do you center a box?** I set `display: grid` and `place-items: center` on the parent.
22. **What does event delegation mean?** One listener on a parent handles events that bubble from its children. React attaches most of its listeners at the root.
23. **How do cookies and `localStorage` differ?** The browser sends matching cookies with requests, and an HttpOnly cookie is hidden from scripts. Any script on the page can read `localStorage`.
24. **Does React prevent cross-site scripting?** It escapes text in JSX. It does not protect `dangerouslySetInnerHTML` or unsafe URLs.
25. **What do you test in a component?** I test what the user sees and does, and I avoid tests that depend on internal state.

## Mistakes that cost points

- The candidate says that the Virtual DOM is always faster than the real DOM.
- The candidate says that concurrent rendering uses several threads.
- The candidate says that client components run only in the browser.
- The candidate says that an error boundary catches a failed `fetch` in a click handler.
- The candidate adds `useMemo` everywhere and gives no measurement.
- The candidate claims React experience that the resume does not show.
