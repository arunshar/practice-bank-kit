# a052: Maximize the bitwise AND of K elements under an increment budget

**Kind:** coding | **Topic:** arrays, hashing and prefix sums | **Roles:** Software Engineer | **Level:** not given | **Round:** online assessment | **Reported month:** Sep 2026 | **Difficulty:** hard | **Frequency:** single report | **Mentions:** 1

**Source:** a reported Amazon interview (Sep 2026). The full page was available. It had one example, and it gave no limits and no function signature.

## Problem

You get an array of integers `values`, a count `k` and a budget `budget`.

First, you may raise elements. Each element can go up by any whole amount, including zero, and the amounts added over the whole array may sum to at most `budget`. You cannot lower an element.

Next, you choose `k` elements of the raised array. They can sit at any positions, so they do not have to be neighbors.

Your score is the bitwise AND of the `k` chosen values. Return the largest score that you can reach. The bank's name for the function is `max_and(values, k, budget)`.

The source warns that the original wording was hard to follow. Work through the first example by hand before you write any code.

## Examples

This example comes from the source.

| `values` | `k` | `budget` | Output | Reason |
|---|---|---|---|---|
| `[5, 4, 1, 7, 2]` | 3 | 3 | 6 | Choose 5, 4 and 7. Raise them to 6, 6 and 7, which costs 3. Then `6 & 6 & 7 = 6`. |

These examples are mine.

| `values` | `k` | `budget` | Output | Reason |
|---|---|---|---|---|
| `[5, 4, 1, 7, 2]` | 3 | 2 | 5 | One unit less rules out 6. Raising 4 to 5 costs 1, and `5 & 5 & 7 = 5`. |
| `[5, 4, 1, 7, 2]` | 3 | 0 | 4 | Nothing can be raised, and `5 & 4 & 7 = 4`. |
| `[5, 4, 1, 7, 2]` | 1 | 3 | 10 | One element is enough, so raise 7 to 10. |
| `[3, 3]` | 2 | 2 | 4 | Both become 4, although neither value had that bit at the start. |
| `[1, 2]` | 2 | 0 | 0 | The two values share no bit. |
| `[4, 5]` | 1 | 0 | 5 | Choose the 5. |

## Constraints

The source did not record the limits. It only suggests that you assume inputs large enough to rule out a check of every possible answer. The limits below are the bank's choices.

- The length `n` satisfies $1 \le n \le 10^5$.
- The count satisfies $1 \le k \le n$.
- Each value satisfies $0 \le values[i] \le 10^9$.
- The budget satisfies $0 \le budget \le 10^{14}$.

## Variants

The source shows no variants. These three are mine.

1. **Return the plan:** Return `(best, chosen, additions)`. Here `chosen` lists the `k` chosen positions in increasing order, and `additions` holds the amount added at every position. The plan must reach `best` with the smallest possible total. The bank's name is `max_and_plan(values, k, budget)`.
2. **Neighbors only:** The `k` chosen elements must now sit next to each other. The bank's name is `max_and_consecutive(values, k, budget)`. For `[5, 4, 1, 7, 2]` with `k = 3` and `budget = 3`, the answer drops from 6 to 4.
3. **Turn the question around:** Return the smallest budget that lets the score reach at least `target`. The bank's name is `smallest_budget(values, k, target)`. For `[5, 4, 1, 7, 2]` with `k = 3`, a target of 6 needs a budget of 3. For `[6, 6]` with `k = 2`, a target of 5 needs a budget of 0.

## Follow-ups

The source shows no follow-ups. These are mine.

1. **Lowering allowed:** An element may now go up or down, and each unit costs 1 either way. What changes?
2. **Fixed-width integers:** You must write this in Java or C++. Where can a number overflow?
3. **Data on many machines:** The array is split over several machines. How do you find the answer without moving all of it?
4. **At least `k`:** The rule changes from exactly `k` chosen elements to at least `k`. Does the answer change?

## Assumptions

- **Scope of the budget:** It is one shared total, and not a limit for each element. Spending exactly `budget` is allowed, and spending less is allowed too.
- **Size of a step:** Every addition is a whole number that is zero or more.
- **Order of steps:** You know which elements you will choose when you spend the budget, so spending on other elements is never needed.
- **Number chosen:** You choose exactly `k` different positions. Equal values at different positions count separately.
- **Single element:** The AND of one value is that value.
- **Range of results:** A raised value may exceed the input limit of $10^9$.
- **Invalid input:** A negative value, a negative budget, a negative target, or a `k` outside 1 to `n` raises `ValueError`. An empty array therefore raises `ValueError` for every `k`.
- **Ties in the plan:** When several positions cost the same, `max_and_plan` takes the smaller position. Positions that are not chosen get an addition of 0.
- **Input:** The functions do not modify the input list.
