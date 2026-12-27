# a057: Cover a dollar target with the fewest reward points

**Kind:** coding | **Topic:** heaps, top-k, intervals and sweep line | **Roles:** SWE | **Level:** untagged | **Round:** onsite coding | **Reported month:** Aug 2026 | **Mentions:** 1 | **Difficulty:** medium

**Source:** a reported Amazon interview (Aug 2026). The full question page was available.

## Problem

A customer wants to pay a fixed dollar amount with reward points. The points sit in several reward programs. Each program has three fields:

- `name` identifies the program.
- `balance` is the number of points that the customer holds there.
- `dollars_per_point` is what one point is worth today.

Decide how many points to redeem in each program. You may not redeem more than a program's balance. The redeemed points must cover the target, and the total number of points across all programs must be as small as it can be.

Return the points per program, or report failure when all the balances together are worth less than the target.

## Examples

The source gives the input of example 1 but no expected output. I worked out that answer, and the other examples are mine.

Examples 1 to 3 use these programs, which come from the source:

| name | balance | dollars_per_point |
|---|---|---|
| airline | 36000 | 0.012 |
| store | 12000 | 0.009 |
| credit_card | 25000 | 0.0085 |

| # | Target | Programs | One valid answer | Total points |
|---|---|---|---|---|
| 1 | $168 | the table above | airline 14000, store 0, credit_card 0 | 14000 |
| 2 | $500 | the table above | airline 36000, store 7556, credit_card 0 | 43556 |
| 3 | $752.51 | the table above | failure, because everything is worth $752.50 | none |
| 4 | $0.06 | a: 4 points at $0.05, b: 4 points at $0.02 | a 2, b 0 (worth $0.10) | 2 |

## Constraints

The source gives no numeric limits. These limits are mine:

- There are 0 to 100,000 programs with distinct names.
- Points are whole. A balance is an integer from 0 to 1,000,000,000.
- The target is zero or more, and every rate is positive. Both are exact decimal values.
- For the exact variant, the number of programs times the target in money units is at most 10,000,000. A money unit is the largest amount that divides every rate.

## Variants

1. **Overpayment allowed:** The redeemed value may be more than the target. This is the base problem, `redeem_points`.
2. **Exact coverage required:** The redeemed value must equal the target exactly. Return failure when no choice of whole points does that, even if the balances are worth enough. This is `redeem_points_exactly`. With example 4, the answer becomes b 3 for 3 points. If b holds only 2 points, the result is failure. (These two examples are mine.)

## Follow-ups

The source lists no follow-ups. Its notes say that rates can change daily and that the rounding of fractional cents affects the answer. I turned those two notes into follow-ups 1 and 2, and follow-ups 3 and 4 are my own.

1. The rates change every day. What does that change in your design?
2. Each program rounds its own redemption down to whole cents. Does your method still give the fewest points?
3. Many targets arrive for the same set of programs. How do you answer each one quickly?
4. Each program redeems only in blocks, such as 500 points at a time. What changes?

## Assumptions

1. **Overpayment:** It is allowed in the base problem. The source says to ask, and the exact version is a separate function.
2. **Fractional cents:** Nothing is rounded. The value is the exact sum of points times rate, and it is compared with the exact target. A value equal to the target covers it.
3. **Whole points:** A point cannot be split.
4. **Ties:** Several allocations can share the smallest total. Any of them is accepted, so the tests check the balances, the value and the total.
5. **Output shape:** The result is a dict with one entry per program, and an unused program maps to 0. Failure is `None`.
6. **Zero target:** The answer is 0 points everywhere. With no programs it is an empty dict, and a positive target with no programs is a failure.
7. **Money input:** An amount is an int, a plain decimal string, a `Decimal` or a `Fraction`. A float raises `ValueError`, because it may already hold a rounding error. A string uses ASCII digits with one optional point, so `"$5"` and `"1e3"` raise `ValueError`.
8. **Invalid input:** A negative target, a negative or non-integer balance, and a rate of zero or less raise `ValueError`. An empty or repeated name does too. Input is checked even when the target is 0.
9. **Zero balance:** It is valid, and that program gives 0 points.
