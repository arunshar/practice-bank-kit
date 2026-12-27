# j032: solution

**Clarifying questions:**

- Should the old data disappear on a change of id, or stay on screen while the new data loads? I clear it.
- Does the transport support cancellation? `fetch` does, but an SDK may not.
- What should the user see on an error, and is a retry button needed?
- Is a JSON `null` a valid body, and how should it look?
- Is this request a read? Ignoring the result of a write is a different problem.

**Brute force:** Keep the whole history of events. After each event, replay the history to find the last selection and check whether its own request has finished. For $n$ events this costs $O(n^2)$ time and $O(n)$ memory. The tests use this method as the independent check.

**Optimal approach:** The bug is a missing question. Before a completion writes state, it must ask whether it still belongs to the current run of the effect.

React already gives us the right hook. It runs the cleanup of the old effect before it runs the next effect, and it also runs the cleanup on unmount. So each run gets its own token, and the cleanup turns that token off. In React the token is an `AbortController`. In Python it is a small `_Run` object with a `live` flag.

1. On a new id, turn off the old run and cancel its request.
2. Create a new run, clear the data and the error, and set loading.
3. Send the request. Its callbacks close over their own run.
4. When a completion arrives, do nothing if its run is off. Otherwise write the data or the error together with `loading = false`.

Data, error and loading are written in one guarded place. An old request therefore cannot clear the loading flag of the current one.

```jsx
function ResourcePanel({ resourceId }) {
  // null means that nothing has finished for the current id yet.
  const [result, setResult] = React.useState(null);

  React.useEffect(() => {
    const controller = new AbortController();

    async function load() {
      let next;
      try {
        const response = await fetch(
          `/api/resources/${encodeURIComponent(resourceId)}`,
          { signal: controller.signal }
        );
        if (!response.ok) throw new Error(`HTTP ${response.status}`);
        next = { id: resourceId, data: await response.json() };
      } catch (err) {
        next = { id: resourceId, error: err.message || "Unable to load resource" };
      }
      // The single gate. An aborted run stops here, whatever happened above.
      if (!controller.signal.aborted) setResult(next);
    }

    setResult(null);
    load();
    return () => controller.abort();
  }, [resourceId]);

  // The id check hides old data in the one render before the effect runs.
  const current = result !== null && result.id === resourceId ? result : null;
  if (current === null) return <p>Loading...</p>;
  if (current.error) return <p role="alert">Error: {current.error}</p>;
  return (
    <pre>
      {current.data === null ? "No data" : JSON.stringify(current.data, null, 2)}
    </pre>
  );
}
```

This component was not run in real React. Its effect logic, and the logic of Variant 1, did run in Node against a small stand-in for the hooks. The JSX was replaced by plain strings there. That check covered the source timeline, HTTP and network errors, the A, B, A case and unmount, with a `fetch` that honors the abort signal and one that ignores it.

The suggested answer in the source keeps three separate state values and checks the signal in three places. That also works. I use one result object, so there is one check and no mix of old and new values.

**Why it is optimal:** Each completion needs one flag check, which is $O(1)$, and any solution must do at least constant work per event. The number of requests is also the smallest under our rules, because every change of id must load fresh data. A cache or a debounce would change those rules.

The repair is correct for this reason. At most one run is live at any time, because the old run is turned off before the new one is created. Only a live run can write state. So every write after a selection comes from that selection's own request.

**Complexity:** Each selection and each completion takes $O(1)$ time, plus the time to parse and print the body. The panel keeps $O(1)$ state. With $k$ quick changes of id, there can be $k$ open requests when the transport ignores cancellation. `replay` takes $O(n)$ steps for $n$ events, plus the printing.

**Variants:**

1. **No cancellation:** Keep a sequence number in a ref. Each run remembers its own number, and a completion writes only when its number is still the newest. The cleanup also raises the number, which covers unmount.

```jsx
const latest = React.useRef(0);
React.useEffect(() => {
  const mine = ++latest.current;
  const settle = (next) => {
    if (mine === latest.current) setResult({ id: resourceId, ...next });
  };
  setResult(null);
  fetch(`/api/resources/${encodeURIComponent(resourceId)}`)
    .then((response) => {
      if (!response.ok) throw new Error(`HTTP ${response.status}`);
      return response.json();
    })
    .then(
      (data) => settle({ data }),
      (err) => settle({ error: err.message || "Unable to load resource" })
    );
  return () => { latest.current += 1; };
}, [resourceId]);
```

   This shows the same screen as the first version. The browser still downloads every old answer, so aborting is the better default when the transport supports it.

2. **SDK version:** `latest_only` keeps the newest task. A new call cancels the older task. After its own task ends, each call checks that it is still the newest, because the wrapped function may ignore the cancel. An older caller gets `Superseded`, so it cannot mistake an old value for a fresh one. A cancel that comes from the caller, such as a timeout, stays a cancel. To tell the two apart, the wrapper compares the caller's `cancelling()` count before and after the wait. This method needs Python 3.11 or newer.

**Follow-ups:**

1. **Why the race happens:** JavaScript runs one callback at a time, so this is not a race between threads. Two requests are open, and the network does not promise that they finish in the order they were sent. Both callbacks write the same state, and the last writer wins. The repair ties the right to write to the current effect run. The order of arrival then stops mattering.
2. **Cancel and check:** Keep both. Cancelling saves work, and the check gives correctness. The body may already be parsed when the abort happens, and the waiting code can then continue with a good value. A wrapper around `fetch` may also ignore the signal.
3. **A, B, A:** Comparing ids is weaker. The first and the third request have the same id, so an older copy of A could overwrite the newer one. An old failure could also replace a good result. The token belongs to a request, so it tells the two apart.
4. **What cancelling saves:** The browser stops the download and may free the connection. The server may have finished the work already, or it may not notice that the client left. Server savings need support in the server code.
5. **Debounce:** It lowers the number of requests, but it does not remove the race. Two requests that both pass the delay can still finish out of order. I would add a debounce for load, on top of the token.
6. **Testing:** Replace `fetch` with a fake whose promises I resolve by hand. Then I choose the order: B then A, A then B, a failure of A after B, and an unmount in the middle. I check the loading text after every step. I first confirm that the test fails on the shipped code. The Python tests do the same thing and add 3,000 random timelines.
7. **Writes:** Aborting a payment request does not undo the payment. The client cannot tell whether the server handled it. I would send an idempotency key, which is a unique id that lets the server recognize a repeat. I would retry with the same key and show the state that the server reports. I would also disable the button while the request is open.
8. **Cache:** Keep a map from id to result. On a return to A, show the cached copy and refresh it in the background. The token still guards the refresh. The cache needs a size limit and an expiry rule. A library such as TanStack Query handles this, and I would suggest it for a real product.
9. **Customer role play:** I would first repeat the symptom in my own words and ask about impact. I would then ask for the SDK version, the code around the call and one example with request ids and times. "Sometimes" suggests a timing problem, so I would slow down the first request to reproduce it every time. I would show the two calls finishing in the opposite order, give a workaround with a token, and confirm it with the customer. Then I would say who follows up on the SDK side and when.

**Pitfalls:**

- Guarding `setData` but leaving `setLoading(false)` in an unguarded `finally` block. The old request then clears the current loading state.
- Expecting `fetch` to reject on a 404 or a 500. It rejects on network failures, so the code must check `response.ok`.
- Showing the abort error to the user. The cleanup causes that error on purpose.
- Marking the effect function itself as `async`. React expects a cleanup function or nothing, and an async function returns a promise.
- Sharing one controller across runs through a ref without care. A new controller per run is simpler, because an aborted signal cannot be reset.
- Forgetting the render that happens between the change of the prop and the effect. That render still holds the old data. The stored id solves it, and so does `key={resourceId}` on the component.
- Reading "two requests in development" as a bug. React Strict Mode runs an extra setup and cleanup there, and this cleanup handles it.
- In Python, testing the body with `if not data`. That hides `[]` and `{}`, which JavaScript treats as truthy.
- In Python, calling `cancel()` before turning the run off. A transport that reports the cancel at once would then write an error.

**How to say it in the interview:**

1. "I will reproduce it first. I delay A, answer B at 50 ms and A at 100 ms, and the panel ends on A."
2. "Both callbacks write the same state, and responses can arrive in any order. The last writer wins, and that may be the wrong one."
3. "Each effect run needs its own token. React calls the cleanup before the next run and on unmount, so I turn the token off there. `AbortController` is that token, and it also stops the download."
4. "I write data, error and loading behind one check. An old request cannot touch the loading state of the new one. I also check `response.ok`, because `fetch` does not reject on a 500."
5. "I test B before A, A before B, an old failure after a new success, A to B to A, and unmount."
6. "If the transport cannot cancel, I use a sequence number in a ref. For writes I would use idempotency keys, because ignoring a response does not undo the write."
