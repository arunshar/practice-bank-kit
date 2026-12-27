# a028: Rearrange digit weights so neighbors sum to at most 9

**Kind:** coding | **Topic:** arrays, hashing and prefix sums | **Roles:** Software Engineer | **Level:** not stated | **Round:** phone screen, 30 minutes | **Reported month:** Aug 2026 | **Difficulty:** medium | **Frequency:** low, marked as new | **Mentions:** 2

**Source:** a reported Amazon interview (Aug 2026). The full question page was available. It lists requirements, one example and short notes.

## Problem

You are given the weights of some packages. Each weight is an integer from 0 to 9. You may put the packages in any order, but you must use every package exactly once.

An order is valid when every two packages that stand next to each other have weights that sum to at most 9. Find out whether a valid order exists, and produce one when it does.

Write `arrange_weights(weights)`. It returns a list with a valid order, or `None` when no valid order exists.

The source says that you should ask first whether the interviewer wants a yes or no answer or the order itself. It also expects you to propose edge cases and to trace at least two of them by hand.

## Examples

This example comes from the source.

| Input | One valid order | Neighbor sums |
|---|---|---|
| `[9, 0, 8, 1, 7]` | `[9, 0, 8, 1, 7]` | 9, 8, 9, 8 |

These examples are mine.

| Input | Output | Reason |
|---|---|---|
| `[5, 5, 4]` | `[5, 4, 5]` | Both neighbor sums are 9. |
| `[5, 5]` | `None` | The only neighbor sum is 10. |
| `[9, 9, 0, 1]` | `None` | A 9 can stand only next to a 0, and there is one 0. |
| `[9]` | `[9]` | A single package has no neighbors. |
| `[]` | `[]` | An empty order breaks no rule. |

## Constraints

- Every weight is an integer from 0 to 9.
- The source gives no bound on the number of packages $n$. This entry uses $0 \le n \le 200{,}000$, which is my choice.

## Variants

1. **Yes or no only:** Return just whether a valid order exists. The bank's name is `can_arrange(weights)`.
2. **Digit string:** The weights arrive as a string of digits such as `"90817"`. Return the rearranged string. The bank's name is `arrange_digit_string(digits)`.
3. **Strict wording:** One phrasing says that each neighbor sum must be strictly less than 10. The weights are integers, so this is the same rule.

## Follow-ups

1. **Linear time:** Suppose that your first solution sorts the weights. Improve it to $O(n)$ by using the fact that only ten different values exist. This follow-up comes from the source. The bank's name for the sorting version is `arrange_weights_baseline(weights)`.
2. **Any limit and any integers:** The weights are now arbitrary integers, and the largest allowed neighbor sum is a parameter. This follow-up is mine. The bank's name is `arrange_with_limit(weights, limit)`.
3. **Too many weights to store:** The weights arrive one at a time, and there are too many to keep in memory. Can you still give the yes or no answer? This follow-up is mine, and `can_arrange` must accept any iterable for it.

## Assumptions

- **Return type:** The source leaves open whether the answer is a boolean or an order. The base version returns the order, and `can_arrange` returns the boolean.
- **Digit string without an answer:** The source does not say what to return. This entry returns `None`.
- **Many valid orders:** Any valid order is accepted.
- **Boundary:** A neighbor sum of exactly 9 is allowed, and a sum of 10 is not. In `arrange_with_limit`, a sum equal to `limit` is allowed.
- **Zero or one package:** The order is valid. The empty input returns `[]`, or `""` for the string version, and `can_arrange` returns `True`.
- **Not a circle:** The first and last packages are not neighbors.
- **Invalid weights:** A weight below 0, above 9, or of a type other than int raises `ValueError`. A bool is also rejected. `arrange_with_limit` accepts any int, including a negative one, and rejects other types for both arguments.
- **Invalid strings:** Only the ten ASCII digits are accepted. A space, a sign, a non-ASCII digit or an input that is not a string raises `ValueError`.
- **Input safety:** The functions do not change the input list.
