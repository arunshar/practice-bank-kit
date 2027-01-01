# u134: Integer square root without a power function

**Metadata:** kind: coding | topic: binary search on index and on answer | roles: SWE | level: not given | round: phone screen | reported month: Jan 2026 (last asked 2026-01-22) | mentions: 1 | difficulty: easy | listed frequency: single report

**Source:** a reported Uber interview (Jan 2026). The source gives a full statement, two examples and the limit. It also suggests writing a second method. This entry started from a related question in the Citadel bank (c035), and its text, code and tests were rewritten for this page.

## Problem

You get an integer `x` that is at least 0. Return its square root, rounded down to an integer. In other words, return the largest integer whose square is at most `x`. The answer is never negative.

Ready-made powers are forbidden, both as a function and as an operator. That rules out calls such as `pow(x, 0.5)` in C++ and expressions such as `x ** 0.5` in Python.

Implement `integer_square_root(x)`.

## Examples

The first two examples come from the source. The others are mine, and the source names their inputs 0, 1 and $2^{31} - 1$ as edge cases to test.

| `x` | Answer | Reason |
|---|---|---|
| 4 | 2 | The root of 4 is exactly 2. |
| 8 | 2 | The root is about 2.828, and it is rounded down. |
| 0 | 0 | $0^2 = 0$ |
| 1 | 1 | $1^2 = 1$ |
| 9 | 3 | $3^2 = 9$ |
| 2147483647 | 46340 | $46340^2 = 2147395600$ and $46341^2 = 2147488281$ |

## Constraints

- `0 <= x <= 2^31 - 1` (source)

## Variants

The source has no variant. These two are mine.

1. **Perfect square:** Say whether `x` is the square of an integer. Write `is_perfect_square(x)`. The result for 16 is `True`, and the result for 8 is `False`.
2. **Decimal places:** Return the root as text with exactly `places` digits after the point. Cut later digits off and do not round. Write `square_root_digits(x, places)`. For `x = 8` and `places = 2` the result is `"2.82"`. For `x = 8` and `places = 0` it is `"2"`.

## Follow-ups

The first two come from the source. The others are mine.

1. What can go wrong with 32-bit integers, and how do you avoid it?
2. Solve it again with a different method. The coding form is `integer_square_root_second_method(x)`, which follows the same rules.
3. How many steps does each of your methods take for the largest `x`?
4. Suppose that a library root were allowed. Is `int(math.sqrt(x))` safe?
5. How would you find a cube root, rounded down?

## Assumptions

- **Ready-made roots:** I also rule out `math.sqrt`, `math.isqrt` and a detour through logarithms, because they avoid the task. The tests check that the Python file holds no exponent operator and no such call.
- **Rounding:** The result is always rounded down. The root of 3 gives 1.
- **Larger inputs:** Both root functions and `is_perfect_square` accept Python integers above $2^{31} - 1$ too.
- **Limits in variant 2:** `square_root_digits` accepts `x` up to $2^{31} - 1$ and `places` from 0 to 1000.
- **Text in variant 2:** With 0 places there is no decimal point. Zeros at the end are kept, so 4 with 3 places gives `"2.000"`. A root of 0 with 2 places gives `"0.00"`.
- **Invalid input:** A negative number, a value above a stated limit, a Boolean and any other value that is not an integer raise `ValueError`.
