# p047: Debounce function

**Kind:** coding | **Topic:** stacks, queues and monotonic structures | **Roles:** SWE (frontend) | **Level:** untagged | **Round:** phone screen (both reports), 45 minutes in the Jun 2026 report | **Difficulty:** medium | **Frequency:** single report for the full statement, and one separate summary | **Reported:** Feb and Jun 2026 | **Mentions:** 2

**Source:** two reported Apple interviews.

- **Feb 2026, phone screen:** The source gives the full JavaScript statement, `debounce(fn, wait)`, with examples and follow-ups.
- **Jun 2026, phone screen:** Only a short summary was available. It names the task with the signature `debounce(fn, delay)`, a `cancel()` method, an optional leading call and a talk about complexity.

The rules below follow the full statement. The Assumptions section fixes the points that the source leaves open, and those choices are mine.

## Problem

Some events arrive in fast bursts, such as key presses in a search box. One request per key press wastes work. It is better to send a single request after the typing pauses.

Write `debounce(fn, wait)` in JavaScript. It returns a new function that you call in place of `fn`.

- A call does not run `fn` at once. `fn` runs when `wait` milliseconds have passed since the last call.
- A new call before that moment starts the wait again.
- `fn` runs with the arguments of the last call.

Then add a `cancel()` method to the returned function. It drops a run that has not happened yet. The Jun 2026 summary makes this method part of the task, and the full statement has it as the first follow-up.

After the code works, state the time and space cost.

**Python form of this bank:** The tests need to control time, so the bank uses Python and passes in the timer service. The signature is `debounce(fn, wait, timers, *, leading=False, trailing=True, max_wait=None)`. The `timers` object has two methods that work like the browser functions.

- `set_timeout(callback, delay)` runs `callback()` once after `delay` milliseconds and returns a handle. The handle is never `None`.
- `clear_timeout(handle)` stops that callback from running. It does nothing when the handle is `None` or its callback already ran.

Practice the JavaScript form as well, because that is what the interview asks for.

## Examples

**From the source:** An entry such as `220: c` means that `fn("c")` ran at 220 ms.

| `wait` | Calls | Runs of `fn` |
|---|---|---|
| 300 | `log("a")`, `log("b")`, `log("c")`, quickly one after the other | Only `c` is printed, 300 ms after the last call. |
| 100 | `1`, `2` and `3` at 0, then `4` at 200 | 100: 3, 300: 4 |

The source also uses a wait of 300 ms for a search box and 150 ms for a layout update after a window resize.

**Mine:** All of the examples below use `wait = 100`.

Examples 1 to 3 share one input. The calls are `a` at 0, `b` at 50, `c` at 120 and `d` at 300.

| Example | Options | Runs of `fn` |
|---|---|---|
| 1 | default (trailing only) | 220: c, 400: d |
| 2 | `leading=True, trailing=False` | 0: a, 300: d |
| 3 | `leading=True, trailing=True` | 0: a, 220: c, 300: d |

**Example 4:** Calls `a` at 0 and `b` at 100 give 100: a and 200: b. Calls `a` at 0 and `b` at 99 give only 199: b.

**Example 5:** The steps are `a` at 0, `b` at 30, `cancel()` at 40 and `c` at 50. The default gives 150: c. With both edges on, the runs are 0: a and 50: c.

**Example 6:** Calls `a` to `f` arrive every 60 ms from 0 to 300. The default gives only 400: f. With `max_wait=250`, the runs are 250: e and 400: f.

**Example 7:** This one uses `debounce_result` from the variants, and `fn` turns text into upper case. The calls are `a` at 0 and `b` at 50, so `fn("b")` runs at 150. The future of `b` receives `B` in each mode.

| `replaced` | The future of `a` |
|---|---|
| `"later"` | receives `B` at 150 |
| `"reject"` | fails with `CallDropped` at 50 |
| `"pending"` | never completes |

## Constraints

The source gives no limits. These are my choices.

- `wait` is a finite number of milliseconds and is at least 0.
- All calls and timer callbacks happen on one thread.
- The function may be called many times inside one burst, so the wrapper may not keep a timer or the arguments of every call.

## Variants

The source describes the first four. The last one is my practice addition.

- **Leading edge:** `leading=True, trailing=False` runs the first call of a burst at once, and then ignores further calls until the calls pause for `wait`. This suits a button that must react at once and must not run twice.
- **Leading and trailing:** With both on, the end run happens only if another call arrived after the first one. A single call runs once.
- **Maximum wait:** `max_wait` limits how long a waiting call can be held back while new calls keep coming. The source calls it `maxWait` and names a page with endless scrolling as a use.
- **Returning the result:** The returned function gives back a promise of the result of `fn`. You must choose what a call that was replaced by a newer one gets. Its promise can fail, receive the later result, or stay open forever. In Python, write `debounce_result(fn, wait, timers, *, replaced="later")`, whose calls return `concurrent.futures.Future` objects.
- **Flush and pending:** `flush()` runs the waiting call now and returns whether it ran anything. `pending()` says whether a call is waiting.

The wider phone screen of Jun 2026 also asks for merge intervals (p009) and spoken React questions (p084). A newer full-stack form adds CSS basics, isolating UI bugs and splitting a UI into components that are easy to maintain.

## Follow-ups

The source gives the first seven. I added the last two.

1. How does debounce differ from throttle? The source says that interviewers often ask this first.
2. What are the time and space costs?
3. How do you keep `this` and the arguments correct in JavaScript?
4. How do you write it in TypeScript?
5. Now use it in a React component. What can go wrong?
6. How do you test it without real waiting?
7. Why would you not just import a library version?
8. `fn` sends a search request. Does debounce stop an old response from replacing a newer one?
9. What changes if several threads call it?

## Assumptions

- **Receiver in JavaScript:** `fn` gets the same `this` as the last call, so the returned function also works as a method of an object. The source's statement does not say this, but its notes do.
- **Bursts:** Calls belong to one burst while each gap between neighboring calls is shorter than `wait`.
- **Winning arguments:** The newest call wins, with all its positional and keyword arguments.
- **Default edge:** Trailing is on and leading is off.
- **No edge:** Turning both edges off raises `ValueError`, because `fn` could never run through a timer or a call.
- **Exact tie:** A gap equal to `wait` ends the burst. The timer that is due at that moment runs before the new call.
- **Suppressed calls:** In leading-only mode, a suppressed call is lost, but it still restarts the quiet period.
- **Zero wait:** `fn` still waits for the timer service and does not run inside the call. Calls made before that timer fires share one run.
- **After cancel:** The next call starts a new burst, so it runs at once when leading is on. A cancel with nothing waiting is harmless. In leading mode it still ends an open burst.
- **After flush:** A flush that runs a call also ends the burst. A flush with nothing waiting returns `False` and leaves an open burst open.
- **Maximum wait:** The limit counts from the oldest call that is still waiting. The newest waiting call runs at the limit, and the burst stays open. `max_wait` must be at least `wait` and needs trailing mode.
- **Return value:** The function from `debounce` returns `None`, because the run usually happens later. Only `debounce_result` gives the result back.
- **Result futures:** `debounce_result` has the trailing mode only. An exception from `fn` goes into the future. In `"later"` mode, every call of a burst receives the result of the last call. `cancel()` makes the waiting future fail with `CallDropped`, except in `"pending"` mode, where it never completes. The caller cannot cancel a future directly. Any other value of `replaced` raises `ValueError`.
- **Errors:** In `debounce`, an exception from `fn` passes through, and the wrapper stays usable. A `fn` that is not callable raises `TypeError`. A duration that is negative, not finite or not a number raises `ValueError`. A boolean does not count as a number.
- **Calls from inside `fn`:** `fn` may call the wrapped function again. That call follows the normal rules.
