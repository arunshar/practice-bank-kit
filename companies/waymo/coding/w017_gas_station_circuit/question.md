# w017: Gas station circuit start

**Metadata:** kind: coding | topic: arrays, hashing and prefix sums | roles: SWE | level: PhD tag, no level stated | round: phone screen or onsite, not specified | reported month: Jul 2026 | mentions: 1 | difficulty: not stated

**Source:** This is a reported Waymo interview (Jul 2026). The candidate's own note only names the gas station topic. The full statement, the limits and the example come from a summary attached to that report, so the interviewer's exact wording is unknown. The problem matches LeetCode 134.

## Problem

A circular road has `n` fuel stations, numbered from `0` to `n - 1`. You can pick up `gas[i]` units of fuel at station `i`. The drive from station `i` to the next one burns `cost[i]` units, and the station after `n - 1` is station `0`.

Your car has a tank of unlimited size, and the tank is empty at the beginning. You choose one station, fill up there and drive the circle one full time in the direction of increasing index. The tank must never go below zero.

**Base task:** Return the index of the station where you must begin. Return `-1` if no station works. The source promises that there is at most one valid station.

**Function to write:** `find_start_station(gas, cost) -> int`

**Text form:** The source also gives a text format. The first line holds `n`, the second line holds the `n` gas values, and the third line holds the `n` cost values. The output is the index alone. Write `solve_text(text) -> str` for this form.

## Examples

Example 1 comes from the source. The other examples were written for this bank.

| Example | gas | cost | Answer | Reason |
|---|---|---|---|---|
| 1 (source) | `[1, 2, 3, 4, 5]` | `[3, 4, 5, 1, 2]` | `3` | The fuel left after each drive from station 3 is 3, 6, 4, 2 and 0. |
| 2 | `[2, 3, 4]` | `[3, 4, 3]` | `-1` | The circle burns 10 units and offers only 9. |
| 3 | `[5]` | `[5]` | `0` | One station still needs one drive back to itself. |
| 4 | `[4]` | `[5]` | `-1` | The single drive needs one more unit. |
| 5 | `[0, 0, 5]` | `[1, 1, 3]` | `2` | Only the last station gives a loop, and the tank ends at exactly 0. |

In text form, example 1 is this input, and its output is `3`.

```
5
1 2 3 4 5
3 4 5 1 2
```

## Constraints

These limits come from the source.

- $1 \le n \le 10^5$
- $0 \le$ `gas[i]`, `cost[i]` $\le 10^4$

## Variants

The source reports no variants. The three below were written for this bank as practice.

1. **Every valid start:** Drop the promise of one answer. Return every valid station in increasing order, or an empty list. Write `all_start_stations(gas, cost) -> list[int]`. For `gas = [3, 1, 1]` and `cost = [1, 2, 1]`, the answer is `[0, 2]`.
2. **Limited tank:** The tank holds at most `capacity` units, and fuel that does not fit is lost. Return the smallest valid station, or `-1`. Write `find_start_station_with_capacity(gas, cost, capacity) -> int`. For example 1, the answer is `3` with capacity 8 and `-1` with capacity 7.
3. **Spare fuel:** The start is fixed. Return the smallest amount of fuel that must already be in the tank before you fill up there. Write `min_starting_fuel(gas, cost, start) -> int`. For example 1, start 0 needs `6` and start 3 needs `0`.

## Follow-ups

The source reports no follow-ups. These are likely ones, written for this bank.

1. Prove that your method is correct.
2. What does your function return when several stations are valid?
3. When is the valid station unique?
4. What changes if you may drive in either direction?
5. The gas and cost values change often, and you must answer after each change. What would you build?

## Assumptions

- **Round:** The title of the report calls it a technical phone screen. In a reply, the candidate says that the report lists coding questions from both the phone screen and the onsite. It does not say which round asked this one. The report does not give the length or the language.
- **Arriving empty:** Reaching a station with exactly 0 units is allowed. Finishing the loop with exactly 0 units is also allowed.
- **One station:** With `n = 1`, the car must still pay `cost[0]` once.
- **Several valid stations:** The source rules this out. If it happens anyway, `find_start_station` returns the smallest valid index. For example, all-zero input returns `0`.
- **Fuel order:** The car fills up at a station before it leaves. It takes all the fuel there, up to the capacity when there is one.
- **Closing the loop:** The trip ends on arrival at the start. The car does not fill up there a second time.
- **Invalid input:** Empty lists, lists of different lengths, negative values and values that are not integers raise `ValueError`. A Boolean does not count as an integer.
- **Invalid start or capacity:** A `start` outside `0` to `n - 1` raises `ValueError`. A negative `capacity` also raises `ValueError`, and a capacity of 0 is allowed.
- **Upper limits:** The functions accept values above the source limits, because the answer stays well defined.
- **Text form:** Any whitespace may separate the numbers, so line breaks are not checked. The text must hold exactly `2n + 1` numbers made of the ASCII digits 0 to 9, or `solve_text` raises `ValueError`.
