# k034: Drone delivery along a line with charging stations

**Metadata:** kind: coding | topic: binary search on index and on answer | roles: SWE (full time) | level: not stated | round: onsite | reported month: Apr 2026 | mentions: 1

Source: a reported Coinbase interview (Apr 2026). A related report title calls the round "system design", but the question shown is a coding problem.

## Problem

A package must travel along a straight line from position 0 to position `target`, where `target` is a positive integer. You also get an integer array `stations` with the positions of charging stations.

A drone can take off only at a station. One flight moves forward by at most 10 units. After a flight, the package is wherever the drone landed.

The delivery repeats the following round. Let `current` be the package position.

1. Find the closest station `s` with `s >= current`.
2. A person carries the package from `current` to `s`.
3. The drone takes off at `s`, flies forward and lands at `land`.
4. `current` becomes `land`.

The process stops when `current >= target`. Return the total distance of the process.

The source says that "total distance" is ambiguous, so confirm its meaning with the interviewer. The source example counts only the distance that the person carries the package.

Write `walking_distance(target, stations)`, which returns the distance that the person carries the package.

## Examples

Example 1 comes from the source, and the source prints the output 5.

| # | From | target | stations | Carried |
|---|---|---|---|---|
| 1 | source | 25 | [0, 7, 15] | 5 |

The source also shows the raw input as three lines: the target, the station count, then the positions.

```
25
3
0 7 15
```

The trace for example 1 is as follows. The person carries 0 units to station 0, and the drone flies to 10. The person carries 5 units to station 15, and the drone flies to 25.

Examples 2 to 6 were written for this bank, and they rely on the Assumptions below. The last column counts the carried distance plus the flown distance. The source does not show that sum for any example.

| # | target | stations | Carried | Carried plus flown |
|---|---|---|---|---|
| 2 | 8 | [3] | 3 | 13 |
| 3 | 30 | [12] | 20 | 30 |
| 4 | 10 | [] | 10 | 10 |
| 5 | 5 | [9] | 5 | 5 |
| 6 | 19 | [9, 0] | 9 | 19 |

For example 1, the sum of carried and flown distance is 25.

## Constraints

The source states only `target > 0` and integer positions. It gives no size limits. The rest of this list was chosen for this bank.

- `target` is a positive integer.
- Each station is a non-negative integer.
- `stations` may be empty, unsorted or contain duplicates.
- The flight range is a positive integer, and it is 10 unless a caller says otherwise.
- Invalid values raise `ValueError`.
- `target` can be very large, for example $10^{18}$.

## Variants

1. **Carried distance only (source):** `walking_distance(target, stations, flight_range=10)`.
2. **Carried plus flown distance (source):** `total_distance(target, stations, flight_range=10)`.
3. **Raw input (code for the source format):** `parse_delivery(text)` returns `(target, stations)` from the three-line form.
4. **Free landing point (added for practice):** `least_walking_distance(target, stations, flight_range=10)` returns the smallest possible carried distance when you may choose where each flight lands. The person may also pass a station without using it.
5. **Many targets (added for practice):** `walking_distances(targets, stations, flight_range=10)` returns one carried distance for each target, under the rules of variant 1.

## Follow-ups

The source shows no follow-up questions. All of these are practice questions.

1. Does flying as far as possible on every flight give the least carried distance? If it does not, how do you get the least?
2. The station list is fixed, and there are many targets. How do you answer them quickly?
3. `target` is huge and there are few stations. Does your running time still hold?
4. The stations are already sorted and only a few flights are needed. Can you avoid reading every station?
5. Stations arrive one at a time in increasing order. Can you keep the answer current?
6. Each station has its own flight range. What changes?

## Assumptions

The source does not confirm any of these. Each one is a practice choice.

- "Total distance" means the carried distance in the base function, because that matches the source output of 5. The sum with flights is a separate function.
- Under the fixed process, the drone always flies the full flight range, even past `target`. A flight past `target` counts in full in `total_distance`.
- If no station lies at or ahead of the package, the person carries it the rest of the way to `target`.
- If the closest station lies at or beyond `target`, the person stops at `target`. The distance past `target` is not counted.
- A station exactly at `current` is used, and it costs 0 carried units.
- A station exactly at `target` starts no flight, because the delivery is complete on arrival.
- A landing exactly on `target` ends the delivery.
- Duplicate stations act as one station.
- The input may be unsorted, and the functions do not modify it.
- A negative station, a non-integer value, a boolean, a `target` below 1 or a flight range below 1 raises `ValueError`.
- The raw input parser accepts any whitespace between tokens. It accepts only the ten ASCII digits, and the count must match the number of positions.
