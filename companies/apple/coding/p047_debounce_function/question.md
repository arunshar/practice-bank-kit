# p047: Debounce function

**Kind:** coding | **Topic:** stacks, queues and monotonic structures | **Roles:** SWE (frontend) | **Level:** untagged | **Round:** phone screen, 45 minutes | **Difficulty:** medium for the whole screen | **Reported:** Jun 2026 | **Mentions:** 1

**Source:** a reported Apple interview (Jun 2026). Only a short summary was available. It names the task, the signature `debounce(fn, delay)`, a `cancel()` method, an optional leading call and a talk about complexity. The exact rules below are mine.

## Problem

Some events arrive in fast bursts, such as key presses in a search box. Running the handler for every event wastes work. Write `debounce(fn, delay)`, which returns a new function that you call in place of `fn`.

- Calls belong to one burst while each gap between neighboring calls is shorter than `delay`.
- By default `fn` runs once per burst, `delay` milliseconds after the last call.
- That run uses the arguments of the last call.
- The returned function has a `cancel()` method, which drops a run that has not happened yet.

The original task is JavaScript. This bank uses Python and passes in the timer service, so that the tests control time. The signature is `debounce(fn, delay, timers, *, leading=False, trailing=True, max_wait=None)`. The `timers` object has two methods that work like the browser functions.

- `set_timeout(callback, delay)` runs `callback()` once after `delay` milliseconds and returns a handle.
- `clear_timeout(handle)` stops that callback from running.

After the code works, state the time and space cost.

## Examples

The source shows no examples. All of these are mine, and they use `delay = 100`. An entry such as `220: c` means that `fn("c")` ran at 220 ms.

Examples 1 to 3 share one input. The calls are `a` at 0, `b` at 50, `c` at 120 and `d` at 300.

| Example | Options | Runs of `fn` |
|---|---|---|
| 1 | default (trailing only) | 220: c, 400: d |
| 2 | `leading=True, trailing=False` | 0: a, 300: d |
| 3 | `leading=True, trailing=True` | 0: a, 220: c, 300: d |

**Example 4:** Calls `a` at 0 and `b` at 100 give 100: a and 200: b. Calls `a` at 0 and `b` at 99 give only 199: b.

**Example 5:** The steps are `a` at 0, `b` at 30, `cancel()` at 40 and `c` at 50. The default gives 150: c. With both edges on, the runs are 0: a and 50: c.

**Example 6:** Calls `a` to `f` arrive every 60 ms from 0 to 300. The default gives only 400: f. With `max_wait=250`, the runs are 250: e and 400: f.

## Constraints

The source gives no limits. These are my choices.

- `delay` is a finite number of milliseconds and is at least 0.
- All calls and timer callbacks happen on one thread.
- The function may be called many times inside one burst.

## Variants

The source asks for the first two. The last two are my practice additions.

- **Leading and trailing:** `leading=True` runs the first call of a burst at once. `trailing=False` turns off the run at the end. With both on, the end run happens only if another call arrived after the first one.
- **Cancel:** `cancel()` drops the waiting run and ends the burst.
- **Flush and pending:** `flush()` runs the waiting call now and returns whether it ran anything. `pending()` says whether a call is waiting.
- **Maximum wait:** `max_wait` limits how long a waiting call can be held back while new calls keep coming.

The wider phone screen also asks for merge intervals (p009) and spoken React questions (p084). A newer full-stack form adds CSS basics, isolating UI bugs and splitting a UI into components that are easy to maintain.

## Follow-ups

The source lists only the first one. The others are likely questions that I added.

1. What are the time and space costs?
2. How does debounce differ from throttle?
3. How do you keep `this` and the arguments correct in JavaScript?
4. How would you use it in a React component?
5. `fn` sends a search request. Does debounce stop an old response from replacing a newer one?
6. How do you test it without real waiting?
7. What changes if several threads call it?

## Assumptions

- **Winning arguments:** The newest call wins, with all its positional and keyword arguments.
- **Default edge:** Trailing is on and leading is off.
- **No edge:** Turning both edges off raises `ValueError`, because `fn` could never run through a timer or a call.
- **Exact tie:** A gap equal to `delay` ends the burst. The timer that is due at that moment runs before the new call.
- **Suppressed calls:** In leading-only mode, a suppressed call is lost, but it still restarts the quiet period.
- **Zero delay:** `fn` still waits for the timer service and does not run inside the call. Calls made before that timer fires share one run.
- **After cancel:** The next call starts a new burst, so it runs at once when leading is on. A cancel with nothing waiting is harmless. In leading mode it still ends an open burst.
- **After flush:** A flush that runs a call also ends the burst. A flush with nothing waiting returns `False` and leaves an open burst open.
- **Maximum wait:** The limit counts from the oldest call that is still waiting. The newest waiting call runs at the limit, and the burst stays open. `max_wait` must be at least `delay` and needs trailing mode.
- **Return value:** The wrapped function returns `None`, because the run usually happens later.
- **Errors:** An exception from `fn` passes through, and the wrapper stays usable. A `fn` that is not callable raises `TypeError`. A negative or non-finite duration raises `ValueError`.
- **Calls from inside `fn`:** `fn` may call the wrapped function again. That call follows the normal rules.
