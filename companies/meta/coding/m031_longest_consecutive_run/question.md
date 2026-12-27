# m031: Longest run of consecutive integers

**Metadata:** kind coding | topic arrays, hashing and prefix sums | difficulty medium | roles SWE, MLE | level not stated | round not stated (listed as a 40-minute coding question) | reported month not stated | mentions 2

**Source:** a reported Meta interview (month not stated). Only a short summary was available. It has no examples, no function signature and no size limits. The listing rates the question as low frequency.

## Problem

You receive a list of integers `nums` in no particular order. A run is a group of integers in which each one is exactly 1 larger than the one before it, such as 4, 5, 6, 7. Return the length of the longest run whose members all appear somewhere in `nums`.

Only the values matter. The members of a run may sit anywhere in the list and in any order.

Write `longest_consecutive_run(nums)`. Aim for expected time that grows linearly with the length of the list.

## Examples

The source shows no examples. All of these are mine.

| `nums` | Result | Reason |
|---|---|---|
| `[8, 3, 20, 5, 4, 21, 6]` | 4 | The run 3, 4, 5, 6 is present. The run 20, 21 is shorter. |
| `[2, 1, 2, 3, 3]` | 3 | The run is 1, 2, 3. Repeated values add nothing. |
| `[1, -1, 0, -2]` | 4 | The run -2, -1, 0, 1 passes through zero. |
| `[10, 30, 20]` | 1 | No two values are neighbors, so each value is a run of length 1. |
| `[7]` | 1 | A single value is a run of length 1. |
| `[]` | 0 | An empty list has no run. |

## Constraints

- The source asks for a linear-time solution and gives no size limits. I use up to $10^5$ integers as a working size.
- Values may be negative, zero or positive, and they may repeat. This is my choice, because the source does not say.
- The source lists a 40-minute slot.

## Variants

The source names no variants. These three are mine.

1. **Return the run:** Write `longest_run_bounds(nums)`, which returns the pair `(first, last)` of the longest run, or `None` for an empty list. For `[9, 1, 8, 2]`, the result is `(1, 2)`, because the smaller first value wins a tie.
2. **Values that arrive one at a time:** Write a class `RunTracker` with the method `add(value)`. It records the value and returns the length of the longest run among all values so far. Adding 1, 3, 2, 2 returns 1, 1, 3, 3.
3. **Run in list order:** Write `longest_ordered_run(nums)`. The members of the run must now appear from left to right in the list, with gaps allowed. For `[3, 1, 2, 4, 3]`, the result is 3, from 1, 2, 3. The base problem gives 4 for the same list.

## Follow-ups

The source names no follow-ups. These five are mine.

1. Justify your running time. What is the worst input for it?
2. What would you do if you could not use extra memory?
3. The values no longer fit on one machine. How do you split the work?
4. How would you support deleting values as well as adding them?
5. What could go wrong with number sizes in C++ or Java?

## Assumptions

- **Order rule:** Position in the list does not matter in the base problem. The source calls the run a subsequence, but the standard problem it cites ignores order. Variant 3 covers the ordered reading.
- **Repeats:** A repeated value counts once and does not break a run.
- **Touching rule:** Two values belong to the same run only when they differ by exactly 1. The values 3 and 5 without 4 form two runs.
- **Zero-length rule:** An empty list gives 0, or `None` for the bounds. Any other list gives at least 1.
- **Tie rule:** The base problem returns only a length, so ties need no rule. `longest_run_bounds` returns the run with the smallest first value.
- **Input checks:** Every value must be an `int`. A `bool`, a float, a string or `None` raises `ValueError`. A rejected `add` leaves the tracker unchanged.
- **Side effects:** No function changes `nums`.
