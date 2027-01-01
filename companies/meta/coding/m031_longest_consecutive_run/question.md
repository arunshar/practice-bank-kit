# m031: Longest run of consecutive integers

**Metadata:** kind coding | topic arrays, hashing and prefix sums | difficulty medium | roles SWE, MLE | level senior in one of the two related reports | round phone screen or onsite coding, 40 minutes | reported Mar 2026 | mentions 2 | frequency low

**Source:** a reported Meta interview (Mar 2026). The full question page was available. It cites the known problem LeetCode 128, and it gives three examples and two things to prepare for. They are the cost argument and the follow-up that returns the run. The page gives no function signature and no size limits, so the function names are mine.

## Problem

You receive a list of integers `nums` in no particular order. A run is a group of integers in which each one is exactly 1 larger than the one before it, such as 4, 5, 6, 7. Return the length of the longest run whose members all appear somewhere in `nums`.

Only the values matter. The members of a run may sit anywhere in the list and in any order.

Write `longest_consecutive_run(nums)`. Aim for expected time that grows linearly with the length of the list.

## Examples

The first three examples come from the source. The others are mine.

| `nums` | Result | Reason |
|---|---|---|
| `[100, 4, 200, 1, 3, 2]` | 4 | Source example. The run is 1, 2, 3, 4. |
| `[0, 3, 7, 2, 5, 8, 4, 6, 0, 1]` | 9 | Source example. The run goes from 0 to 8, and the repeated 0 adds nothing. |
| `[]` | 0 | Source example. An empty list has no run. |
| `[8, 3, 20, 5, 4, 21, 6]` | 4 | The run 3, 4, 5, 6 is present. The run 20, 21 is shorter. |
| `[2, 1, 2, 3, 3]` | 3 | The run is 1, 2, 3. Repeated values add nothing. |
| `[1, -1, 0, -2]` | 4 | The run -2, -1, 0, 1 passes through zero. |
| `[10, 30, 20]` | 1 | No two values are neighbors, so each value is a run of length 1. |
| `[7]` | 1 | A single value is a run of length 1. |

## Constraints

- The source accepts a first solution in $O(n \log n)$ time, but it says that interviewers almost always ask for linear time. It gives no size limits. I use up to $10^5$ integers as a working size.
- Values may be negative, zero or positive, and they may repeat. A source example holds a repeated value. Negative values are my choice, because the source does not mention them.
- The source lists a 40-minute slot.

## Variants

The first variant is the follow-up that the source tells candidates to expect. The other two are mine.

1. **Return the run (from the source):** The interviewer wants the members and not only the length. Write `longest_run_members(nums)`, which returns the members in ascending order, or `[]` for an empty list. For `[100, 4, 200, 1, 3, 2]`, the result is `[1, 2, 3, 4]`. Also write `longest_run_bounds(nums)`, which returns only the pair `(first, last)`, or `None` for an empty list. For `[9, 1, 8, 2]`, the pair is `(1, 2)`, because the smaller first value wins a tie. The pair function and the tie rule are mine.
2. **Values that arrive one at a time:** Write a class `RunTracker` with the method `add(value)`. It records the value and returns the length of the longest run among all values so far. Adding 1, 3, 2, 2 returns 1, 1, 3, 3.
3. **Run in list order:** Write `longest_ordered_run(nums)`. The members of the run must now appear from left to right in the list, with gaps allowed. For `[3, 1, 2, 4, 3]`, the result is 3, from 1, 2, 3. The base problem gives 4 for the same list.

## Follow-ups

The first follow-up comes from the source. Variant 1 covers the second one that the source expects. The other four are mine.

1. Justify your running time. Why does each element cost only constant time on average, and what is the worst input?
2. What would you do if you could not use extra memory?
3. The values no longer fit on one machine. How do you split the work?
4. How would you support deleting values as well as adding them?
5. What could go wrong with number sizes in C++ or Java?

## Assumptions

- **Order rule:** Position in the list does not matter in the base problem. The source states this. Its short summary calls the run a subsequence, and variant 3 covers that ordered reading.
- **Repeats:** A repeated value counts once and does not break a run.
- **Touching rule:** Two values belong to the same run only when they differ by exactly 1. The values 3 and 5 without 4 form two runs.
- **Zero-length rule:** An empty list gives 0, `None` for the bounds and `[]` for the members. Any other list gives at least 1.
- **Tie rule:** The base problem returns only a length, so ties need no rule. `longest_run_bounds` and `longest_run_members` return the run with the smallest first value.
- **Input checks:** Every value must be an `int`. A `bool`, a float, a string or `None` raises `ValueError`. A rejected `add` leaves the tracker unchanged.
- **Side effects:** No function changes `nums`.
