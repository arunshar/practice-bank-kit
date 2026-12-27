# Solution to q013: traffic light with start, pause and reset

**Clarifying questions:**

- Does Pause keep the unfinished time, or does the light get a full phase again? I assume that it keeps the unfinished time.
- Does Reset stop the light or restart it? I assume that it stops, because the card speaks of the next run.
- Should the light stay on the real schedule after the tab was in the background? I assume yes.
- Can the order or the durations change while the page is open? I assume that they are fixed at load.

**Brute force:** Wake up every millisecond, or on every short tick, and subtract the tick from a counter. A gap of $T$ ms costs $O(T)$ wake-ups. Almost all of them change nothing. The count is also wrong in a browser, because ticks arrive late and the lost time adds up. The random tests use this slow counter with a perfect clock as the reference.

**Optimal approach:** The key insight is to store a moment in time and no countdown. A running light needs its current phase and the deadline at which that phase ends. A stopped light needs its current phase and the time that was left.

- **Start:** Return at once if the light is running. Otherwise set `deadline = now + left` and arm one timeout.
- **Pause:** Save `left = max(0, deadline - now)` and cancel the timeout.
- **Reset:** Cancel the timeout, go to phase 0 and set `left` to its full duration.
- **Timeout:** Move to the next phase, add its duration to the old deadline, and arm one new timeout.

One variable holds the timeout handle, and every new timeout first clears that handle. Together with the early return in Start, this keeps at most one timer pending. The phases sit in one table, so a new order needs only a new table.

`TrafficLight` in `solution.py` needs no timer at all. It adds the running time to a position inside the rotation, takes the remainder by the length $C$ of one rotation, and finds the phase by binary search over the phase ends. For the defaults the ends are 3000, 6000 and 7000. `TimerTrafficLight` is the version that matches the browser page.

**Why it is optimal:**

- **Wake-ups:** Every visible change needs code to run at that moment, so $m$ changes need at least $m$ wake-ups in a timer design. One timeout per change meets this bound when the timers fire on time.
- **Clock query:** Suppose that the $k$ phases have different names. A search that compares the position with phase ends must tell $k$ answers apart, so it needs at least $\lceil \log_2 k \rceil$ comparisons in the worst case. Binary search has the same order. With $k = 3$ a plain loop is just as good.

**Complexity:**

| Operation | Time | Extra space |
|---|---|---|
| `TrafficLight` constructor | $O(k)$ | $O(k)$ |
| `light`, `remaining`, `pause` | $O(\log k)$ at most | $O(1)$ |
| `start`, `reset` | $O(1)$ | $O(1)$ |
| Timer version, on-time change | $O(1)$ | $O(1)$ |
| Timer version, late change | $O(k)$ at most | $O(1)$ |

Drawing one change on the page touches each lamp once.

**Variants:**

1. **Timers and drawing:** `TimerTrafficLight` takes the clock and the timer functions as arguments. A late timer first drops whole missed rotations with a remainder, and then walks at most one rotation. It arms the next timer before it draws, so a `draw` function may safely call `pause`.
2. **Another order or other durations:** Pass another `phases` list. On the page, edit the `PHASES` table, and add a lamp when a new name appears.

**The page:** The full page is `traffic_light.html`. This is its central part.

```javascript
function onTimer() {
  timer = null;
  const now = performance.now();
  if (now >= deadline) {
    let late = (now - deadline) % cycle;
    index = (index + 1) % phases.length;
    while (late >= phases[index].ms) {
      late -= phases[index].ms;
      index = (index + 1) % phases.length;
    }
    deadline = now - late + phases[index].ms;
    draw(phases[index].light);
  }
  arm();
}

function start() {
  if (running) return;
  running = true;
  deadline = performance.now() + left;
  arm();
}
```

`node test_traffic_light.mjs` runs the script of the page against a small fake document and fake timers, and its 7 tests pass. The look of the page was not checked in a real browser. In a 45 minute round, write the simple timeout first and add the late-timer loop only after the buttons work.

**Difference from the sample on the source card:** The sample sets each new deadline from the moment the callback runs, so small delays add up. It also uses `Date.now()`, which jumps when the system clock is corrected. Our page adds each duration to the old deadline and uses `performance.now()`, which does not go backwards. The sample is still correct on every rule that the card states.

**Follow-ups:**

1. **Background tab:** Browsers slow down timers in hidden tabs, so a callback may come many seconds late. The deadline shows how late it is. The code then jumps to the phase that is due and draws once. If the product should freeze instead, call `pause()` on `visibilitychange` when the tab is hidden, and resume only if the light was running before.
2. **`setInterval`:** The phases have different lengths, so one fixed interval does not fit. A 1000 ms tick with a counter works for these defaults, but it breaks for a duration such as 1500 ms. It also loses the unfinished part of a tick on pause.
3. **New durations while running:** First agree on the meaning. The simplest rule is that the current light finishes its old duration and the next light uses the new table. Swap the table inside the timeout callback, at the change of phase. If the current light must change too, compute the time already spent and set `left = max(0, newDuration - spent)`.
4. **Countdown:** Compute `deadline - now` and show it in seconds, rounded up. Refresh it with `requestAnimationFrame` or a separate display timer. The display only reads the state, so it cannot change the pace.
5. **Two lights at a crossing:** Use one controller with one table, where each phase names both lights, such as (green, red), (yellow, red), (red, red). Two separate timers could drift apart. With one table, a check over all rows proves that no row has two greens.
6. **Testing:** Pass in the clock and the timer functions, or use the fake timers of a test library. The tests here move the time by hand and count the pending timers.
7. **Accessibility:** The lamp position already helps, and the page also puts the name of the light into the label of the housing. Visible text next to the lamp would help more people. The buttons are real `button` elements, so the keyboard works. A live region that speaks every few seconds would be tiring, so I would make it optional.

**Pitfalls:**

- Start without the early return creates a second chain of timeouts, and the light changes twice as often.
- Pause that only clears the timeout loses the unfinished time.
- Reset must clear the timeout first. Otherwise an old callback changes the light after the reset.
- A handle must be compared with `null`. A test such as `if (timer)` fails when a handle is 0. Browser handles are positive, but the fake timers in our tests begin at 0.
- The lamps on the housing are red, yellow, green from top to bottom, while the rotation is red, green, yellow. Do not rotate over the elements in page order.
- The exact boundary belongs to the new light. `bisect_left` would keep the old light for one more millisecond.

**How to say it in the interview:**

1. "I will keep the phases in one table and treat the light as a small state machine: a phase index, a running flag, one timer handle and a deadline."
2. "While the light runs I store when the phase ends. While it is stopped I store how much time was left. That makes pause and resume exact."
3. "Start returns early when the light is running, and every new timer clears the old one, so there is never a second timer."
4. "I will write the HTML and the draw function first, then the timeout, then the three buttons. I will test each step in the browser."
5. "Now I test by hand: I click Start many times, pause in the middle of green, reset during yellow, and then start again."
6. "Each change is constant time. For a hidden tab I use the deadline to catch up, and with more time I would add a countdown and fake-timer tests."
