# q013: Traffic light that changes by itself, with start, pause and reset

**Kind:** coding. **Topic:** arrays, hashing and prefix sums. **Roles:** frontend and full stack. **Level:** not stated (the reporter called it challenging). **Round:** virtual onsite coding, and the trend guide also lists it for the frontend phone screen. **Reported:** Oct 2026. **Mentions:** 1.

The source is a reported Roblox interview (Oct 2026). The candidate gave only one line: a self-rotating traffic light in plain JavaScript with no framework. The page that carried the report expanded that line into the full card, which includes the durations and the three buttons. Its hint and test panels were closed in the source pages.

## Problem

Build a traffic light widget with HTML, CSS and plain JavaScript. You may not use a framework or a library. Hand in one HTML file that works when a browser opens it. The candidate reported that there was no starter code.

- **Lamps:** The page shows a red, a yellow and a green lamp. Exactly one of them is on at any moment.
- **Order:** The lights go red, green, yellow, and then red again without end.
- **Durations:** Red lasts 3000 ms, green lasts 3000 ms and yellow lasts 1000 ms.
- **Page load:** The light is red at first, and its time starts to run at once.
- **Start button:** It starts the rotation, or resumes it after a pause. Extra clicks on Start must not add a second timer or make the light change faster.
- **Pause button:** It stops the rotation and leaves the current light on.
- **Reset button:** It stops the rotation and shows red. The next run then begins with a full red phase.
- **Easy to change:** A later change to the order or the durations should need only a small edit.

**Python practice model:** This part is a study aid and is not in the report. Write the same rules as a class, so that tests can control the time.

```python
class TrafficLight:
    def __init__(self, clock, phases=DEFAULT_PHASES): ...  # running at once
    def light(self) -> str: ...        # the light that is on now
    def remaining(self) -> int: ...    # ms of running time left for this light
    def is_running(self) -> bool: ...
    def start(self) -> None: ...
    def pause(self) -> None: ...
    def reset(self) -> None: ...
```

`clock()` returns the current time in whole milliseconds. `phases` is a list of `(name, duration)` pairs in the order of rotation.

## Examples

The source showed no example runs. All five examples are ours, and they use the order and durations from the source card. Times are ms since the light was built.

**Example 1, rotation:**

| Time | 0 | 2999 | 3000 | 5999 | 6000 | 6999 | 7000 | 10000 |
|---|---|---|---|---|---|---|---|---|
| Light | red | red | green | green | yellow | yellow | red | green |

**Example 2, pause and resume:** Pause is clicked at 4000, so the light is green with 2000 ms left. Start is clicked at 64000. The light is green with 1 ms left at 65999, and it turns yellow at 66000.

**Example 3, repeated Start:** Start is clicked at 500, 1000, 1500, 2000 and 2500. The light is still red with 500 ms left at 2500, and it turns green at 3000.

**Example 4, reset:** Reset is clicked at 6500 while the light is yellow. The light becomes red with 3000 ms left and stays there. Start is clicked at 15500, and the light turns green at 18500.

**Example 5, other phases:** The phases are red 20, red+yellow 5, green 30 and yellow 5. The lights at 0, 20, 25, 55 and 60 are red, red+yellow, green, yellow and red.

## Constraints

- The source gives no limits on the input size.
- There is at least one phase. Each name is non-empty text, and each duration is a positive whole number of milliseconds.
- The clock of `TrafficLight` never goes backwards.
- Any amount of time may pass between two calls.

## Variants

1. **Timers and drawing:** This is the form closest to the browser page. Write `TimerTrafficLight(clock, set_timer, clear_timer, draw, phases)` with the same methods.
   - `set_timer(callback, delay_ms)` returns a handle, and `clear_timer(handle)` cancels that timer.
   - `draw(name)` runs once at the start, once for each change that a timer makes, and once for each reset.
   - At most one timer may be pending, and none may be pending while the light is stopped.
   - A timer may fire late or early. The source does not discuss this case.
2. **Another order or other durations:** The source asks for code that is easy to change in this way. Both classes take `phases`, and Example 5 shows a case.

## Follow-ups

The source lists no spoken follow-ups. These are ours, and they are likely next questions for this task.

1. What happens when the browser tab is in the background for ten minutes?
2. Why not use `setInterval`?
3. How would you change the durations while the light is running?
4. How would you show a countdown next to the lamp?
5. How would you run two lights at a crossing, so that both are never green?
6. How do you test this without waiting for real seconds?
7. How does a user who cannot tell the colors apart, or who uses a screen reader, follow the light?

## Assumptions

- **Unfinished time:** Pause keeps the unfinished time of the light, and Start continues from there. The card itself only says that the visible light stays. Its sample solution keeps the unfinished time too.
- **Reset:** Reset leaves the light stopped until the next Start. It goes to the first phase in the list, which is red by default.
- **Exact boundary:** A phase covers its first millisecond and not its end. The light at exactly 3000 ms is green with 3000 ms left. A pause at that moment keeps green.
- **Timer and click at the same moment:** The timer runs first in our tests.
- **Zero length:** A duration of zero or less raises `ValueError`. So does a duration that is not a whole number, an empty name or an empty list.
- **Idle clicks:** Pause while stopped and Start while running do nothing. Reset may be repeated.
- **Late timer (Variant 1):** The light moves to the phase that should be on by now, and `draw` runs once. Later changes stay on the original schedule.
- **Early timer (Variant 1):** Nothing changes, and the light waits for the rest of the phase.
- **Pause while a change is late (Variant 1):** The light on the screen stays, with 0 ms left. The next Start changes it as soon as the timer fires, and the new light gets its full duration.
- **Repeated names:** One light may appear in several phases, such as a blinking red.
- **Clock errors:** `TrafficLight` raises `ValueError` when the clock goes backwards or does not return a whole number.
- **Unit tests in the interview:** Another reader asked whether unit tests must pass, and the candidate did not answer that part.
