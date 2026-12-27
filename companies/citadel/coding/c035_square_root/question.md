# c035: Square root without a library call, then an integer version

**Kind:** coding | **Topic:** binary search on index and on answer | **Roles:** Research Engineer | **Level:** not stated | **Round:** Citadel Securities initial screen, 60 minutes for the whole screen | **Reported month:** not stated | **Mentions:** 1

**Source:** a reported Citadel interview (month not stated). Only titles were available for this problem. One title names a square root task with an integer follow-up. The report's title also ends with a square root task, but its summary is cut off before that part. The link between the two is inferred from the names. The full statement below is a standard completion written for this bank.

**Round context:** The same screen spent about ten minutes on introductions. It then asked two finance questions, which are in c061. Plan for about 20 minutes on this problem. That time is an estimate for practice and is not from the report.

## Problem

Write `square_root(value)`. It takes a number that is at least 0 and returns its non-negative square root as a float.

You may not use a ready-made root. That rules out `math.sqrt`, `math.isqrt`, `cmath.sqrt`, a power of one half, and a detour through logarithms. Basic arithmetic, comparisons and bit operations are allowed. You may also use `math.frexp` and `math.ldexp`, which only split a float into its parts and join them again.

The result must be close to the true root in relative terms. The error may be at most `RELATIVE_TOLERANCE` (which is `1e-12`) times the true root. This must hold for very small and very large floats too.

Then write the integer version, `integer_square_root(number)`. It returns the largest integer whose square is at most `number`. The answer must be exact.

## Examples

The source shows no examples. All of these were written for this bank.

**Example 1:** Real version. Results may differ within the tolerance.

| Call | Result |
|---|---|
| `square_root(4)` | about 2.0 |
| `square_root(2)` | about 1.41421356237 |
| `square_root(0.25)` | about 0.5 |
| `square_root(1e-20)` | about 1e-10 |
| `square_root(0)` | exactly 0.0 |
| `square_root(-1)` | raises `ValueError` |

**Example 2:** Integer version.

| Call | Result | Reason |
|---|---|---|
| `integer_square_root(0)` | 0 | $0^2 = 0$ |
| `integer_square_root(8)` | 2 | $2^2 = 4 \le 8$ and $3^2 = 9 > 8$ |
| `integer_square_root(9)` | 3 | $3^2 = 9$ |
| `integer_square_root(10)` | 3 | $4^2 = 16 > 10$ |

## Constraints

The source gives no limits. These were chosen for this bank.

- `square_root` accepts every finite non-negative float, from the smallest positive one (about $5 \cdot 10^{-324}$) to the largest (about $1.8 \cdot 10^{308}$).
- `integer_square_root` accepts integers of any size. The tests use numbers with more than 1,000 bits.
- Counting up from 0 is too slow for the large inputs.

## Variants

The integer version is the only variant that the titles name. The one below was written for this bank.

- **The caller picks the tolerance:** Write `square_root_within(value, tolerance)`. The result is at most `tolerance` away from the true root, as an absolute distance. Floats near a large root can be farther apart than the tolerance. In that case, return the root itself if it is a float, and otherwise return either of the two floats next to it. The function must finish for every tolerance above 0.

## Follow-ups

The source shows no follow-ups beyond the integer version. These were written for this bank, and the first two are part of the tests.

1. Write `is_perfect_square(number)`, which says whether an integer is the square of an integer.
2. Write `square_root_digits(number, places)`, which returns the root of an integer as a string with exactly `places` decimal places. Later digits are cut off. For example, `square_root_digits(2, 5)` is `"1.41421"` and `square_root_digits(8, 0)` is `"2"`.
3. Why does your method converge, and how fast does it converge?
4. Why not compute the integer root as `int(math.sqrt(number))`?
5. What changes in C++ with a 64-bit unsigned integer?
6. How would you extend the integer version to a cube root or a $k$-th root?
7. You take the root of a variance to get a volatility, and the variance is `-1e-18`. What should the code do?

## Assumptions

- **Input types:** The real functions accept `int` and `float`. The integer functions accept only `int`. Booleans and all other types raise `ValueError`.
- **Bad values:** Negative numbers, NaN and infinity raise `ValueError`. An integer too large for a float also raises `ValueError` in the real functions.
- **Large integers in the real functions:** The value is first converted to a float, and the tolerance applies to that float.
- **Zero:** The root of 0 is exactly `0.0` in the real functions, and `-0.0` counts as 0.
- **Exact squares:** `square_root(4)` may return a float next to 2.0. The integer version has no such freedom, because it is exact at every perfect square and on both sides of it.
- **Tolerance:** It must be a finite number above 0. An error equal to the tolerance is allowed.
- **Decimal places:** `places` is an `int` from 0 to `MAX_PLACES` (which is 1000), and other values raise `ValueError`. With 0 places the string has no decimal point. A root below 1 starts with `0.`, and zeros at the end are kept, so 16 with 2 places gives `"4.00"`.
