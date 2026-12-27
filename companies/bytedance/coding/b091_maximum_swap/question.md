# b091: Maximum swap

**Kind:** coding | **Topic:** arrays, hashing and prefix sums | **Roles:** untagged | **Level:** untagged | **Round:** untagged | **Reported month:** not shown | **Difficulty:** untagged | **Mentions:** 1

**Source:** a reported ByteDance interview (month not shown). Only the title was available. The statement below is the standard form of the problem with that title. The examples, constraints, variants and follow-ups are mine.

## Problem

You receive a non-negative integer `num`. You may choose two positions in its decimal form and exchange the digits there. You may do this once, or you may leave the number as it is.

Return the largest integer that you can get.

Write `maximum_swap(num: int) -> int`.

## Examples

The source shows no example. All of these are mine:

| num | result | what it covers |
|---|---|---|
| `4827` | `8427` | the first digit takes a larger digit from its right |
| `8653` | `8653` | the digits never rise, so no swap helps |
| `1993` | `9913` | the largest digit appears twice, and the copy further right moves |
| `98368` | `98863` | the first digits are already as large as they can be |
| `120` | `210` | the number holds a zero |
| `7747` | `7774` | the improvement is at the end of the number |
| `100` | `100` | zeros follow the only nonzero digit |
| `5` | `5` | one digit has nothing to swap with |
| `0` | `0` | this is the smallest input |

## Constraints

The source gives no limits. I use this range:

- $0 \le$ `num` $\le 10^{18}$

## Variants

The source shows no variant. These five are mine, for extra practice:

1. **Very long numbers:** Write `maximum_swap_numeral(numeral: str) -> str`. The number arrives as a decimal string that can have a million digits, and the answer is a string too. The work must be linear in the number of digits.
2. **Report the swap:** Write `find_best_swap(numeral: str) -> Optional[Tuple[int, int]]`. Return the two positions `(i, j)` with `i < j`, counted from 0 at the left. Return `None` when no swap makes the number larger. The numeral `"1993"` gives `(0, 2)`.
3. **Smallest number:** Write `minimum_swap(num: int) -> int`. Return the smallest value after at most one swap. The result must not start with 0 unless it is the number 0. For example, `2020` gives `2002` and `100` gives `100`.
4. **Negative numbers:** Write `maximum_swap_signed(num: int) -> int`. The input may be negative, the sign stays in place, and only digits move. For example, `-21` gives `-12`.
5. **At most k swaps:** Write `maximum_k_swaps(num: int, k: int) -> int`. You may make up to `k` swaps, one after the other. For example, `1022` with `k = 2` gives `2210`. Assume at most 12 digits.

## Follow-ups

The source shows no follow-up question. These are mine:

1. Can you solve the base problem with integer arithmetic and no strings?
2. The digits arrive one at a time from left to right. How do you keep the best swap current after each digit?
3. What changes if you must make exactly one swap?
4. For `k` swaps, why is it not enough to repeat the best single swap `k` times?
5. Which tests would you write?

## Assumptions

- **Number of swaps:** At most one swap is allowed, so the answer is never below `num`.
- **Positions:** The two positions must differ, and they do not need to be next to each other.
- **Tie rule:** When the largest digit appears several times to the right, the copy furthest right moves. Any other copy gives a smaller number.
- **Equal digits:** Swapping two equal digits changes nothing. Variant 2 therefore returns `None` when no swap gives a strictly larger number.
- **Short input:** A number with one digit, including 0, is returned unchanged.
- **Input checks:** A value that is not an integer, or is below 0, raises `ValueError`. A boolean counts as a non-integer here. Variant 4 accepts negative integers.
- **Upper limit:** The code does not reject a larger `num`. Python's `str` and `int` refuse numbers above their digit limit (4300 by default) with a `ValueError`, so longer numbers need variant 1.
- **Strings in variants 1 and 2:** The string must not be empty, must hold only the ASCII digits 0 to 9, and must not start with 0 unless it is `"0"`. Anything else raises `ValueError`.
- **Variant 5:** `k` may be 0, and unused swaps are allowed. A negative `k` raises `ValueError`.
- **Follow-up 2:** Each step reports the best swap for the digits read so far. A digit outside 0 to 9 raises `ValueError`, and so does any digit after a leading 0.
- **Follow-up 3:** A number with one digit raises `ValueError`, because it has no pair to swap. A swap may put 0 in front, so `10` becomes `01`, which is the value 1.
