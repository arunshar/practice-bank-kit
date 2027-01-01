# Solution p047: Debounce function

**Clarifying questions:**

- Do you mean debounce or throttle? Debounce waits for quiet, and throttle limits the rate. I say this first, because the source says that interviewers often start there.
- Should `fn` run at the start of a burst, at the end, or both? I default to the end.
- Which arguments win? I use those of the newest call.
- Does each new call restart the wait? In a debounce it does.
- With both edges on, should a single call run twice? I run it once.
- Can the returned function be used as a method of an object? I pass `this` on in any case.
- What does `cancel()` reset? I drop the waiting run and end the burst.
- Does the caller need the result of `fn`? The run happens later, so I return nothing by default. If the caller needs the result, I return a promise and ask what happens to replaced calls.

**Brute force:** Start one timer for every call and give each call a number. When a timer fires, run `fn` only if its number is still the newest. This gives the right trailing result. However, $n$ calls in one burst can leave $n$ live timers that each hold their arguments, so the space is $O(n)$.

**Optimal approach:** Only the newest call of a burst can run at the end, so older calls can be forgotten at once. The wrapper keeps one timer handle and one set of arguments.

1. On each call, clear the old timer and set a new one for `wait`.
2. If no timer was set before this call, the call starts a burst. In leading mode, run `fn` now.
3. Otherwise, or when leading is off, store the arguments if trailing is on.
4. When the timer fires, clear the stored state first, and then run `fn` if a call was stored.
5. `cancel()` clears the timer and the stored call.

The timer handle does two jobs. It lets us stop the old timer, and its presence says that a burst is open. The stored call says whether a trailing run is owed. A single leading call stores nothing, so it does not run twice.

**Why it is optimal:** Each call must do some work, because any call can turn out to be the last one and its arguments can be the ones that run. Constant work per call is therefore the best order of growth. The wrapper must also remember one set of arguments until the burst ends, and it stores only that. The trailing run cannot happen earlier either. Before `wait` has passed, another call may still arrive and extend the burst.

**Complexity:** Each call does $O(1)$ work in the wrapper, plus the cost of one clear and one set in the timer service. If that service is a binary heap with $m$ timers, setting one costs $O(\log m)$. With `max_wait`, there is at most one more timer to set and clear. The wrapper uses $O(1)$ extra space, not counting the size of the arguments. A burst of $n$ calls costs $O(n)$ wrapper work and runs `fn` at most twice without `max_wait`. `debounce_result` has the same bounds per call. It keeps one future besides the arguments, because a replaced future is settled, shared or forgotten at once.

**Variants:**

- **Leading and trailing:** Two flags cover all three modes. Leading-only calls that are suppressed still restart the timer, so a steady stream runs once until it pauses.
- **Cancel:** It resets every field, so the next call acts like the first call ever. The source names three uses: a component goes away, the user leaves the page, or the user clears the search box. Without `cancel()`, an old call can still send a wrong request.
- **Returning the result:** See the promise version below. `debounce_result` is the same idea in Python, with futures in place of promises.
- **Flush and pending:** `flush()` copies the stored call, resets the state and then runs it. This is useful when a form closes and the last edit must be saved.
- **Maximum wait:** A steady stream, such as the events of an endless scrolling list, can delay a trailing run forever. A second timer starts when a call begins to wait, and later calls do not restart it. When it fires, the newest stored call runs and the quiet timer stays in place.

**JavaScript, the short version:** Write this first. It answers the main question, and it already has `cancel()`.

```javascript
function debounce(fn, wait) {
  let timer = null;

  function debounced(...args) {
    clearTimeout(timer); // clearing null is allowed
    timer = setTimeout(() => {
      timer = null; // reset first, because fn may call debounced again
      fn.apply(this, args);
    }, wait);
  }

  debounced.cancel = () => {
    clearTimeout(timer);
    timer = null;
  };

  return debounced;
}
```

The `timer` variable lives in the closure, so two debounced functions never share a timer. The arrow function in `setTimeout` keeps the `this` and the `args` of the newest call.

**JavaScript, with both edges and `flush()`:** This version leaves out `maxWait`.

```javascript
function debounce(fn, wait, { leading = false, trailing = true } = {}) {
  if (!leading && !trailing) throw new RangeError("choose at least one edge");
  let timer = null; // set exactly while a burst is open
  let held = null;  // the newest call that has not run: { self, args }

  function debounced(...args) {
    const startsBurst = timer === null;
    clearTimeout(timer); // clearing null is allowed
    timer = setTimeout(() => {
      const call = held;
      timer = null;
      held = null; // reset first, because fn may call debounced again
      if (call) fn.apply(call.self, call.args);
    }, wait);

    if (startsBurst && leading) fn.apply(this, args);
    else if (trailing) held = { self: this, args };
  }

  debounced.cancel = () => {
    clearTimeout(timer);
    timer = null;
    held = null;
  };

  debounced.flush = () => {
    if (!held) return false;
    const call = held;
    debounced.cancel();
    fn.apply(call.self, call.args);
    return true;
  };

  return debounced;
}
```

**TypeScript version:**

```typescript
interface Debounced<A extends unknown[]> {
  (...args: A): void;
  cancel(): void;
}

function debounce<A extends unknown[]>(
  fn: (...args: A) => void,
  wait: number,
): Debounced<A> {
  let timer: ReturnType<typeof setTimeout> | null = null;

  function debounced(this: unknown, ...args: A): void {
    if (timer !== null) clearTimeout(timer);
    timer = setTimeout(() => {
      timer = null; // reset first, because fn may call debounced again
      fn.apply(this, args);
    }, wait);
  }

  debounced.cancel = (): void => {
    if (timer !== null) clearTimeout(timer);
    timer = null;
  };

  return debounced;
}
```

- `A extends unknown[]` captures the argument list of `fn` as a tuple, so the debounced function accepts exactly the same arguments. A call with a wrong argument is a compile error.
- `ReturnType<typeof setTimeout>` is `number` in a browser and `NodeJS.Timeout` in Node. The same code compiles in both.
- `this: unknown` is a declaration for the compiler and not a real parameter. Without it, strict mode reports that `this` implicitly has type `any` on the line with `fn.apply`.

**Promise version:** The hard part is a decision and not the code. A newer call replaces an older one, and somebody may still wait for the older promise.

```javascript
class CallDropped extends Error {}

function debouncePromise(fn, wait, { replaced = "later" } = {}) {
  let timer = null;
  let held = null; // the newest call: { self, args, promise, resolve, reject }

  function debounced(...args) {
    const old = held;
    clearTimeout(timer);
    if (old && replaced === "later") {
      held = { ...old, self: this, args }; // the whole burst shares one promise
    } else {
      held = { self: this, args };
      held.promise = new Promise((resolve, reject) => {
        held.resolve = resolve;
        held.reject = reject;
      });
    }
    timer = setTimeout(() => {
      const call = held;
      timer = null;
      held = null;
      try {
        call.resolve(fn.apply(call.self, call.args)); // follows a promise from fn
      } catch (error) {
        call.reject(error);
      }
    }, wait);
    if (old && replaced === "reject") old.reject(new CallDropped("replaced"));
    return held.promise;
  }

  debounced.cancel = () => {
    const old = held;
    clearTimeout(timer);
    timer = null;
    held = null;
    if (old && replaced !== "pending") old.reject(new CallDropped("canceled"));
  };

  return debounced;
}
```

| Choice for a replaced call | Good for | Cost |
|---|---|---|
| It receives the later result (`"later"`) | a search box, where each caller wants the newest answer | The caller gets a result for other arguments than it sent. |
| It is rejected at once (`"reject"`) | callers that must know that their call did not run | Each caller must handle the rejection. An unhandled one ends a Node process by default. |
| It stays open (`"pending"`) | almost nothing | Code after `await` never runs, and a `finally` block never runs either. |

I would choose `"later"` and say why. All calls of a burst then share one promise, so the wrapper still stores a constant amount of data.

**What I ran:** I ran all four blocks in Node 25.9 with mocked timers. The checks covered both source examples and Examples 1, 4 and 5 for the first three blocks. They also covered `this`, a nested call, both leading modes, `flush()`, and the three promise choices. TypeScript 6.0 in strict mode accepted the TypeScript block. It rejected a call with a wrong argument type, and it reported the `this` error above when I removed `this: unknown`.

**Follow-ups:**

1. **Debounce and throttle:** Debounce means "wait for quiet", and throttle means "limit the rate".

   | | Debounce | Throttle |
   |---|---|---|
   | When `fn` runs | once, after the calls stop | at most once in each time window, while the calls go on |
   | Typical use | search input, the end of a resize, form checks | scrolling, dragging, mouse movement |

   `max_wait` sits between them. It guarantees progress, but it is not a strict rate limit here. With leading on, a new burst can start right after a trailing run.
2. **Cost:** Each call takes constant time in the wrapper, and the wrapper holds one timer and one set of arguments. The burst length does not change the space.
3. **`this` and arguments:** Return a normal `function`, not an arrow function, because an arrow function takes `this` from where it was defined. Collect the arguments with `...args` and run `fn.apply(this, args)`. The call `fn()` loses the arguments, and `fn(args)` passes one array. Both lose `this`, which matters as soon as the debounced function is a method of an object.
4. **TypeScript:** See the TypeScript version above. The three points to say aloud are the tuple type for the arguments, the timer type that fits browsers and Node, and the declared `this`.
5. **React:** The wrapper must survive renders. The first trap is a call to `debounce` in the component body. Every render then makes a new wrapper with its own timer, so calls from different renders are not debounced together. The second trap is a stale closure. A callback that uses state or props sees the values of the render that created it. Create it once per `wait`, cancel it on unmount, and read the newest callback from a ref. You can also pass the changing value as an argument. I have not run this hook.

   ```javascript
   function useDebouncedCallback(callback, wait) {
     const latest = useRef(callback);
     useEffect(() => { latest.current = callback; }, [callback]);

     const debounced = useMemo(
       () => debounce((...args) => latest.current(...args), wait),
       [wait]
     );
     useEffect(() => () => debounced.cancel(), [debounced]);
     return debounced;
   }
   ```

   Keep the input's own state update immediate, and debounce only the costly work. `useDeferredValue` solves a different problem. It lowers the priority of a render, and it does not by itself reduce network requests.
6. **Testing:** Pass in the timer service, or use the fake timers of the test runner, such as `jest.useFakeTimers()` with `jest.advanceTimersByTime(100)`. Vitest has the same calls on `vi`. Then move time by hand and check the exact run times. The edge at exactly `wait` becomes easy to test, and nothing sleeps.
7. **Why not import a library:** In production I would import a tested version, such as the one in lodash, because it covers the edge cases and the team knows it. In the interview, the import would show nothing. The interviewer wants to see how you handle timers, closures and `this`.
8. **Old responses:** Debounce sends fewer requests, but two bursts can still have requests in flight together. Abort the old request with `AbortController`, or number the requests and ignore any response that is not the newest.
9. **Threads:** Put the state changes under one lock and run `fn` outside it. Clearing a timer is not enough, because its callback may have already started and be waiting for the lock. Give each timer a number, and let the callback do nothing if its number is no longer current. Browser JavaScript runs these callbacks and calls on one thread, so it does not need this.

**Pitfalls:**

- Testing the handle for truth breaks in Python when a timer service returns 0 as a handle. Compare with `None`. The tests use 0 as the first handle.
- Storing the timer as a property of the returned function exposes it, so any caller can read or overwrite it. Keep it in the closure.
- Resetting the state after `fn` runs erases a call that `fn` itself made. It also leaves the wrapper stuck if `fn` raises. The sample code in the source uses this order in its basic version and in its version with both edges. In the first, a later call can no longer stop the nested one. In the second, the nested call is lost.
- Running both edges for a single call is a common bug. Store a call only when it did not already run.
- Skipping the timer restart for suppressed leading calls turns the function into a leading throttle.
- One wrapper shared by many rows or objects mixes their calls, so only the newest object gets its run. Create one wrapper for each.
- The wrapper stores references. If the caller changes an argument object before the run, `fn` sees the changed object.
- A real timer can fire late. If the page is busy, a call may arrive after `wait` but before the callback. The code above then extends the burst. Compare timestamps if the exact rule matters.

**How to say it in the interview:**

1. "Debounce runs the function once the calls pause for `wait`. Throttle would run it at a steady rate during the calls. You asked for debounce, so I wait for quiet and use the newest arguments."
2. "I keep the timer in the closure. Each call clears it and sets a new one. I return a normal function, so that `this` comes from the call."
3. "I will also add `cancel()`, because a component needs it when it unmounts." The source says that a senior candidate offers this without being asked.
4. "When the timer fires, I reset the state before I run the function, so nested calls and errors are safe."
5. "For a leading option, I need a second piece of state, which is the newest call that has not run. The timer also tells me that a burst is open."
6. "Let me trace calls at 0, 50 and 120 with a wait of 100. The run happens at 220 with the third call's arguments."
7. "Each call is constant time and the space is constant. For tests I would use fake timers."

**What the interviewer scores (from the source):** The source lists five points. They are the correct `this` and arguments, a timer in the closure, a normal function for the wrapper, the knowledge that `clearTimeout(null)` does nothing, and an offer of `cancel()`. It calls missing `this` and arguments the most common mistake.

Merge intervals (p009) belongs to the same 45 minutes in the Jun 2026 report. That report advises a quick finish there, so that time remains for the frontend questions.
