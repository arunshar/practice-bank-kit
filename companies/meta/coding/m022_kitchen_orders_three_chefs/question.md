# m022: Schedule dish steps across three chefs

**Metadata:** kind coding | topic heaps, top-k, intervals and sweep line | difficulty medium | roles SWE, MLE | level E6 mentioned | round onsite AI-assisted coding, 60 minutes | reported month Nov 2026 | mentions 3

**Source:** a reported Meta interview (Nov 2026). The full question was available. The question was last reported as asked on 11 November 2026. The source rates its frequency as low and tags it with scheduling, simulation and greedy. It publishes no input format, no example data and no function signature. The function names, the data layout and every example table below are mine.

## Problem

The reported round works in a codebase with several files. It has 4 to 5 sub-tasks that build on each other, starting with simulating the kitchen and ending with improving the schedule. Early sub-tasks include reviewing existing or AI-written code. The split into functions below is mine.

A kitchen receives an order with several dishes. Each dish is a fixed list of steps, and each step happens at a named station such as `"chop"` or `"fry"`. The steps of one dish must run in their listed order, and steps of different dishes may overlap.

Three chefs share the work. Each chef has a known time in seconds for each station. A chef does one step at a time and does not pause a started step. You choose the chef and the start time for every step, and you want the last step to finish as early as possible.

The input is `dishes`, a list of lists of station names, and `chefs`, a list of dictionaries from station name to seconds. A schedule is a list of tuples `(dish, step, chef, start, finish)`. All indices count from 0, and the list is sorted by start time and then by chef number.

Write these functions:

1. `is_valid_schedule(dishes, chefs, schedule)` returns whether a schedule cooks every step exactly once and breaks no rule. It accepts the entries in any order.
2. `finish_time(schedule)` returns the finish time of the last step.
3. `baseline_schedule(dishes, chefs)` follows a simple rule from the source: each step goes to the chef who is fastest at it. Plan the dishes one after another in the given order. A step starts when its chef has finished all work given so far and the previous step of its dish is done.
4. `improved_schedule(dishes, chefs, rounds=1000, seed=0)` returns a valid schedule that never finishes later than the baseline. It must finish earlier on the first four examples, and it must handle hundreds of steps. The source says that reordering steps across dishes saves 30 seconds on its three-dish example. A larger `rounds` allows more work, and `seed` fixes any random choices.
5. `optimal_schedule(dishes, chefs)` returns a schedule with the earliest possible finish time for a small order.
6. `simulate_plan(dishes, chefs, plan)` plays the kitchen. A plan is a list of `(dish, chef)` pairs, and the j-th pair that names a dish places step j of that dish. The pairs are placed in the given order, and each step starts as soon as its chef and its dish are both free. It returns the schedule. It raises `ValueError` for a number out of range, for a chef without the station, and for a plan that does not place every step exactly once.
7. `best_reordering(dishes, chefs)` keeps every step with the chef that the baseline gives it. It returns the earliest finishing schedule that is possible under this limit, for a small order.

The source asks for a better result than the baseline by reordering steps across dishes. Functions 4, 5 and 7 are three readings of that request.

## Examples

The source mentions a three-dish example on which reordering saves 30 seconds, but it does not publish the data. All examples here are mine. The first group uses this table of seconds.

| Chef | chop | fry | plate |
|---|---|---|---|
| 0 | 2 | 6 | 3 |
| 1 | 5 | 4 | 4 |
| 2 | 6 | 7 | 1 |

| Dishes | Baseline finish | Best finish |
|---|---|---|
| `[fry, chop]`, `[chop, fry]`, `[chop, plate]` | 12 | 8 |
| `[fry, chop, plate]`, `[chop, plate]`, `[chop, fry]` | 14 | 8 |
| `[fry]`, `[fry]`, `[fry]`, `[fry]` | 16 | 8 |
| `[chop]`, `[chop]`, `[chop]`, `[chop]` | 8 | 6 |
| `[fry, chop, plate]` | 7 | 7 |
| no dishes | 0 | 0 |

`best_reordering` finishes the six orders at 8, 8, 16, 8, 7 and 0 seconds.

The baseline schedule for the first row is:

```text
[(0, 0, 1, 0, 4), (0, 1, 0, 4, 6), (1, 0, 0, 6, 8),
 (2, 0, 0, 8, 10), (1, 1, 1, 8, 12), (2, 1, 2, 10, 11)]
```

The plan `[(0, 1), (1, 0), (2, 0), (0, 0), (1, 1), (2, 2)]` for the first order gives this schedule, which finishes at 8:

```text
[(1, 0, 0, 0, 2), (0, 0, 1, 0, 4), (2, 0, 0, 2, 4),
 (0, 1, 0, 4, 6), (1, 1, 1, 4, 8), (2, 1, 2, 4, 5)]
```

The next order is my own stand-in for the source's three-dish example. The dishes are `[fry, chop, plate]`, `[chop, plate]` and `[chop, fry]`.

| Chef | chop | fry | plate |
|---|---|---|---|
| 0 | 10 | 30 | 15 |
| 1 | 25 | 20 | 20 |
| 2 | 30 | 35 | 5 |

The baseline finishes at 70 seconds. `best_reordering` finishes at 40 seconds, so it saves 30 seconds.

## Constraints

- The source gives three chefs and several dishes, and no size limits.
- My working size for `optimal_schedule` and `best_reordering` is about 10 steps in total.
- My working size for `improved_schedule` is about 1,000 steps in total.
- Times are positive integers in seconds.

## Variants

The source shows no variants. All four are mine.

1. **Any number of chefs:** The same functions must work for one chef, two chefs or more than three.
2. **Missing skills:** A chef's dictionary may lack a station, and then that chef cannot do steps there. If no chef can do a needed step, raise `ValueError`.
3. **How good is the answer:** Write `finish_time_floor(dishes, chefs)`, which returns the larger of two numbers. The first is the largest total time of any one dish when each step takes its smallest time. The second is the total over all steps of these smallest times, divided by the number of chefs and rounded up.
4. **Code review drill:** The source reports a review step and publishes no code. The files `ai_review.md` and `ai_candidate.py` are a practice drill of mine with planted bugs. Check correctness on the example before you try to make the result faster.

## Follow-ups

The source shows one follow-up, which is number 1. The others are mine.

1. Improve on the choice of the fastest chef for each step by reordering steps across dishes. Why does the new order finish earlier?
2. Can one method be both exact and fast on every large order?
3. How far from the best finish time can the baseline be?
4. What changes when a station has only one unit, so that two chefs cannot fry at the same time?
5. What changes when new dishes arrive while the kitchen is already working?
6. An AI assistant writes a scheduler for you in this round. How do you check it before you trust it?

## Assumptions

- **Unit of time:** The source states a saving in seconds, so all times are in seconds. No function depends on the unit.
- **Number of chefs:** The source says three. My functions accept any positive number, and an empty list raises `ValueError`.
- **The 30 seconds:** The source gives the saving and not the data. My stand-in order above has the same saving, and it is not the source's order.
- **Meaning of reordering:** The source does not say whether a chef choice may change too. `best_reordering` keeps the chefs, and `improved_schedule` and `optimal_schedule` may change them.
- **Goal of the improvement:** The source does not say whether the exact best is needed. I ask for a better schedule at large sizes and for the exact best at small sizes.
- **Stations:** Any number of chefs may use the same station at once. Only the chefs are limited.
- **Handover:** A dish may change chefs between steps at no cost, and it may wait between steps.
- **Touching times:** A step may start at the exact minute when the chef's last step or the dish's previous step finishes.
- **Zero-length steps:** They are not allowed. A time that is zero, negative, fractional or a boolean raises `ValueError`, even for a station that no dish needs.
- **Ties:** The baseline picks the lowest chef number when two chefs are equally fast. The improved and optimal functions may return any schedule that meets their contract.
- **Empty input:** An order without dishes gives an empty schedule that finishes at 0. A dish without steps needs no work, and it still keeps its index.
- **Bad labels:** `is_valid_schedule` returns `False` for a negative or too large dish, step or chef number. It raises `ValueError` only when the dishes or the chefs are bad input.
- **Bad rounds:** A negative or non-integer `rounds` raises `ValueError`.
