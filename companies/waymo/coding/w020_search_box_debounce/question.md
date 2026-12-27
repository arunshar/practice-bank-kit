# w020: Autocomplete search box with debounce

**Metadata:** kind coding | topic heaps, top-k, intervals and sweep line | roles Frontend SWE | level senior | round onsite round 4 | reported month Jul 2026 (the interview took place between Apr and Jun 2026) | mentions 1 | difficulty not stated

**Source:** a reported Waymo interview (Jul 2026). The report itself gives the live round one line, which says that the task was an autocomplete search bar with a debounce. The simulation below is the written exercise that the source attached to that line. Its hint panel and its test case panel were collapsed.

## Problem

A search box offers suggestions while the user types. A request for every keystroke would be wasteful, so the box waits for a pause. It sends a search only when `delay` milliseconds have passed with no new input.

You write the core logic, and a list of typing events replaces the real user. Each event holds a time in milliseconds and the full text in the box at that time. The times strictly increase.

- An event at `time` plans a search for its text at `time + delay`.
- A new event cancels a planned search that has not run yet, and it plans its own search.
- If a new event arrives at the exact millisecond when a search is planned, the event is handled first. The old search is canceled.

Report every search that really runs, in order, with its run time and its text.

The text form of the input has `delay` on line 1, the number of events `n` on line 2, and then `n` lines of the form `time query`. The output has one line `trigger_time query` for each search.

Implement these functions:

- `debounce_searches(delay, events)` returns the searches as a list of `(trigger_time, query)` pairs.
- `run_simulation(text)` reads the text form and returns the output text.

The Variants section adds `searches_with_max_wait`, `displayed_results` and the class `DebouncedSearchBox`.

## Examples

The first example comes from the source. The others were worked out for this bank.

**Source example:**

```text
Input:
300
4
0 a
100 ab
250 abc
700 abcd

Output:
550 abc
1000 abcd
```

**Bank examples:**

| delay | events | searches |
|---|---|---|
| 300 | (0, a) | (300, a) |
| 300 | (0, a), (300, ab) | (600, ab) |
| 300 | (0, a), (301, ab) | (300, a), (601, ab) |
| 1 | (0, a), (1, ab), (3, abc) | (2, ab), (4, abc) |
| 300 | none | none |

## Constraints

The source gives these limits.

- $1 \le delay \le 10^5$
- $1 \le n \le 10^5$
- $0 \le time \le 10^9$
- A query has at most 100 characters and contains no spaces.

## Variants

The first variant is the reported live round. The other three were added for this bank.

1. **Live search bar (reported, one line only):** Build the search bar as front-end code with a working debounce. The report names no framework for this round and gives no rules for loading, errors or late responses. An earlier round in the same loop used Angular.
2. **Longest wait (added):** A user who never pauses would never see a suggestion. `searches_with_max_wait(delay, max_wait, events)` also forces a search `max_wait` milliseconds after the first input that no search has covered yet. An event at the exact forced time is handled first, so the search runs at that time with the new text. With delay 300, longest wait 500 and events (0, a), (200, ab), (400, abc), (600, abcd), the searches are (500, abc) and (900, abcd).
3. **Late responses (added):** Search number `i` gets its response `latencies[i]` milliseconds after it runs. `displayed_results(delay, events, latencies)` returns the `(arrival_time, query)` pairs that the box should show. A response is dropped when a newer search has already run, and a search that runs at the exact arrival time counts as newer. For the source example with latencies 600 and 100, only (1100, abcd) is shown.
4. **Live events (added):** The events now arrive one at a time. Build `DebouncedSearchBox(delay)` with the methods `on_input(time, query)` and `advance_to(time)`. Each method returns the search that ran since the previous call, or `None`.

## Follow-ups

The source reports no follow-ups. All of these were added for this bank.

1. How does a debounce differ from a throttle, and which one fits a search box?
2. A slow response for an old query arrives after the response for a new query. How do you keep the wrong list off the screen?
3. What should happen when the user clears the box, types one letter, or returns to the text that was searched last?
4. How do you test this code without waiting for real time?
5. How would you choose the delay?
6. How do you make the suggestion list work for keyboard and screen reader users?
7. The search service is still overloaded after the debounce. What do you do next?

## Assumptions

1. **Tie rule:** An event at exactly `time + delay` cancels the search. The source states this rule. An event one millisecond later does not cancel it.
2. **Last search:** The final event has nothing after it, so its search runs. The source example shows this.
3. **Repeated text:** Two equal queries in a row are two events, and both may cause searches.
4. **Empty text:** A query may be the empty string, which means that the user cleared the box. The simulation still searches for it. In the text form, such a line holds only the time, and the output line then holds only the trigger time.
5. **Spaces:** A query that contains any whitespace character raises `ValueError`.
6. **No events:** An empty event list gives an empty result, and `n = 0` gives an empty output text.
7. **Bad numbers:** `delay` must be an integer of at least 1. Times must be integers of at least 0 that strictly increase. `max_wait` must be an integer of at least `delay`. Everything else raises `ValueError`, and so do `True` and `False`.
8. **Text form:** Numbers use the ten ASCII digits only. Blank lines at the end are ignored. A missing or an extra event line raises `ValueError`. The output has no newline at the end.
9. **Upper limits:** The code does not enforce the upper limits on delay, n, time or query length.
10. **Latencies:** There is exactly one latency per search that runs, and each is an integer of at least 0. Anything else raises `ValueError`. Every request succeeds.
11. **Live events:** `advance_to(time)` promises that all input up to and including `time` was already delivered. A search planned for exactly `time` therefore runs. Every later call must use a larger time, or it raises `ValueError` and changes nothing.
