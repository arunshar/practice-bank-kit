# Solution p047: Debounce function

**Clarifying questions:**

- Should `fn` run at the start of a burst, at the end, or both? I default to the end.
- Which arguments win? I use those of the newest call.
- Does each new call restart the wait? In a debounce it does. If the answer is no, the interviewer wants a throttle.
- With both edges on, should a single call run twice? I run it once.
- What does `cancel()` reset? I drop the waiting run and end the burst.
- Does the caller need a return value? The run happens later, so I return nothing.

**Brute force:** Start one timer for every call and give each call a number. When a timer fires, run `fn` only if its number is still the newest. This gives the right trailing result. However, $n$ calls in one burst can leave $n$ live timers that each hold their arguments, so the space is $O(n)$.

**Optimal approach:** Only the newest call of a burst can run at the end, so older calls can be forgotten at once. The wrapper keeps one timer handle and one set of arguments.

1. On each call, clear the old timer and set a new one for `delay`.
2. If no timer was set before this call, the call starts a burst. In leading mode, run `fn` now.
3. Otherwise, or when leading is off, store the arguments if trailing is on.
4. When the timer fires, clear the stored state first, and then run `fn` if a call was stored.
5. `cancel()` clears the timer and the stored call.

The timer handle does two jobs. It lets us stop the old timer, and its presence says that a burst is open. The stored call says whether a trailing run is owed. A single leading call stores nothing, so it does not run twice.

**Why it is optimal:** Each call must do some work, because any call can turn out to be the last one and its arguments can be the ones that run. Constant work per call is therefore the best order of growth. The wrapper must also remember one set of arguments until the burst ends, and it stores only that. The trailing run cannot happen earlier either. Before `delay` has passed, another call may still arrive and extend the burst.

**Complexity:** Each call does $O(1)$ work in the wrapper, plus the cost of one clear and one set in the timer service. If that service is a binary heap with $m$ timers, setting one costs $O(\log m)$. With `max_wait`, there is at most one more timer to set and clear. The wrapper uses $O(1)$ extra space, not counting the size of the arguments. A burst of $n$ calls costs $O(n)$ wrapper work and runs `fn` at most twice without `max_wait`.

**Variants:**

- **Leading and trailing:** Two flags cover all three modes. Leading-only calls that are suppressed still restart the timer, so a steady stream runs once until it pauses.
- **Cancel:** It resets every field, so the next call acts like the first call ever.
- **Flush and pending:** `flush()` copies the stored call, resets the state and then runs it. This is useful when a form closes and the last edit must be saved.
- **Maximum wait:** A steady stream can delay a trailing run forever. A second timer starts when a call begins to wait, and later calls do not restart it. When it fires, the newest stored call runs and the quiet timer stays in place.

**JavaScript version:** This is the form to write in the interview. I ran this block in Node 25.9 with mocked timers. The checks covered Examples 1 to 5, `this`, and `flush()`. It leaves out `maxWait`.

```javascript
function debounce(fn, delay, { leading = false, trailing = true } = {}) {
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
    }, delay);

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

**Follow-ups:**

1. **Cost:** Each call takes constant time in the wrapper, and the wrapper holds one timer and one set of arguments. The burst length does not change the space.
2. **Debounce and throttle:** Debounce waits for a pause, so it fits search input and window resizing. Throttle runs at a steady maximum rate during the stream, so it fits scroll position updates. `max_wait` sits between them. It guarantees progress, but it is not a strict rate limit here. With leading on, a new burst can start right after a trailing run.
3. **`this` and arguments:** Return a normal `function`, not an arrow function, because an arrow function takes `this` from where it was defined. Collect the arguments with `...args` and run `fn.apply(self, args)`. The timer callback can be an arrow function, because it uses the saved value.
4. **React:** The wrapper must survive renders. Calling `debounce` in the component body on every render makes a new timer each time, and old timers still fire. Create it once per `delay`, cancel it on unmount, and read the newest callback from a ref. I have not run this hook.

   ```javascript
   function useDebouncedCallback(callback, delay) {
     const latest = useRef(callback);
     useEffect(() => { latest.current = callback; }, [callback]);

     const debounced = useMemo(
       () => debounce((...args) => latest.current(...args), delay),
       [delay]
     );
     useEffect(() => () => debounced.cancel(), [debounced]);
     return debounced;
   }
   ```

   Keep the input's own state update immediate, and debounce only the costly work. `useDeferredValue` solves a different problem. It lowers the priority of a render, and it does not by itself reduce network requests.
5. **Old responses:** Debounce sends fewer requests, but two bursts can still have requests in flight together. Abort the old request with `AbortController`, or number the requests and ignore any response that is not the newest.
6. **Testing:** Pass in the timer service, or use the test runner's fake timers. Then move time by hand and check the exact run times. The edge at exactly `delay` becomes easy to test, and nothing sleeps.
7. **Threads:** Put the state changes under one lock and run `fn` outside it. Clearing a timer is not enough, because its callback may have already started and be waiting for the lock. Give each timer a number, and let the callback do nothing if its number is no longer current. Browser JavaScript runs these callbacks and calls on one thread, so it does not need this.

**Pitfalls:**

- Testing the handle for truth breaks in Python when a timer service returns 0 as a handle. Compare with `None`. The tests use 0 as the first handle.
- Resetting the state after `fn` runs erases a call that `fn` itself made. It also leaves the wrapper stuck if `fn` raises.
- Running both edges for a single call is a common bug. Store a call only when it did not already run.
- Skipping the timer restart for suppressed leading calls turns the function into a leading throttle.
- One wrapper shared by many rows or objects mixes their calls, so only the newest object gets its run. Create one wrapper for each.
- The wrapper stores references. If the caller changes an argument object before the run, `fn` sees the changed object.
- A real timer can fire late. If the page is busy, a call may arrive after `delay` but before the callback. The code above then extends the burst. Compare timestamps if the exact rule matters.

**How to say it in the interview:**

1. "I will run the function after the calls pause for `delay`, with the newest arguments. Then I will add a leading option and `cancel()`."
2. "I need two pieces of state. One is the timer, which also tells me that a burst is open. The other is the newest call that has not run."
3. "Each call replaces the timer. A leading call runs now, and any other call is stored for the end."
4. "When the timer fires, I reset the state before I run the function, so nested calls and errors are safe."
5. "Let me trace calls at 0, 50 and 120 with a delay of 100. The run happens at 220 with the third call's arguments."
6. "Each call is constant time and the space is constant. For tests I would use fake timers, and in React I would cancel on unmount."

Merge intervals (p009) belongs to the same 45 minutes. The source advises a quick finish there, so that time remains for the frontend questions.
