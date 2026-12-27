# h005: Smallest number from given digits, at or above a lower bound

**Metadata:** kind coding | topic backtracking and recursion | role SWE | level untagged | round tech screen and phone screen, 45 minutes | reported Aug 2026 (last asked 26 Aug 2026), also Jun 2026 | mentions 5 | difficulty medium

**Source:** This is a reported Airbnb interview (Aug 2026). A full question page was available. The listing shows 5 related discussions, and the trend report counts 2 in its own window.

## Problem

You receive some decimal digits. They arrive either as an integer `n`, whose digits you use, or as a list `digits` of values from 0 to 9. You may also receive an integer `lowerBound`.

**Part 1:** No bound is given. Return the smallest integer, as a string, that the digits can form. For a list, use every non-zero digit exactly once and leave the zeros out. For an integer, keep the zeros.

**Part 2:** A bound is given. Return the smallest integer, as a string, that is at least `lowerBound` and uses every given digit exactly once. Zeros count in this part, for both kinds of input.

The result must not start with a zero, unless the interviewer allows it. When no arrangement reaches the bound, return a sentinel that you agree on first. This bank uses the empty string.

## Examples

The first four rows come from the source. The last seven were written for this bank. The source names the inputs `n = 100` with bound 10 and `[0, 0, 1]` as drills, but it gives no answers for them.

| Input | `lowerBound` | Result | Reason |
|---|---|---|---|
| `[1, 3, 3, 4, 2]` | none | `"12334"` | All the digits are non-zero. |
| `[0, 1, 2]` | none | `"12"` | Part 1 leaves the zero out of a list. |
| `[7, 1, 8]` | 719 | `"781"` | 718 is just below the bound. |
| `n = 178` | 200 | `"718"` | No arrangement starts with 2. |
| `n = 201` | none | `"102"` | An integer keeps its zero. |
| `n = 100` | 10 | `"100"` | 001 and 010 start with a zero. |
| `[0, 0, 1]` | none | `"1"` | Both zeros are left out. |
| `[0, 0, 1]` | 1 | `"100"` | Part 2 must use both zeros. |
| `[7, 1, 8]` | 718 | `"718"` | The bound itself is allowed. |
| `[7, 1, 8]` | 872 | `""` | The largest arrangement is 871. |
| `[7, 1, 8]` | 1000 | `""` | Three digits cannot reach four. |

## Constraints

The source gives no numeric limits.

- Each list value is an integer from 0 to 9, and values can repeat.
- `n` is a non-negative integer.
- The bank tests use lists with up to 4,000 digits.

## Variants

The first two come from the source. The third follows from the source's remark that an interviewer may allow leading zeros.

1. **Input form:** The input is an integer or a list. The two forms differ only in how part 1 treats zeros.
2. **Strictly greater:** Return the smallest arrangement that is greater than the bound, so the bound itself no longer counts.
3. **Leading zeros allowed:** Return a string that uses every digit, zeros included, and may start with zeros. Compare it with the bound by its value. For example, `[0, 1, 2]` with bound 5 gives `"012"`.

## Follow-ups

The first one comes from the source. The others were written for this bank.

1. There is no separate bound now. Given an integer, what is the next larger integer with exactly the same digits?
2. Can your search ever take exponential time?
3. How would you find the largest arrangement that is at most a given bound?
4. How would you test this function?

## Assumptions

- **Sentinel:** The result is a string, and `""` means that no valid number exists. The source allows `-1` or an empty result.
- **Zero rule in part 1:** A list drops its zeros and an integer keeps them. The source's requirements mention only non-zero digits, but its notes keep the zeros of an integer. This bank follows the notes.
- **Tie rule:** A value equal to the bound is accepted in the base problem. Variant 2 rejects it.
- **Leading zero:** A result with two or more digits cannot start with 0. The single digit `"0"` is a valid number.
- **All zeros:** Part 1 on `[0, 0]` returns `""`, because no non-zero digit is left. Part 2 on `[0, 0]` also returns `""`, because `"00"` starts with a zero. Part 2 on `[0]` with bound 0 returns `"0"`, and so does `n = 0` with no bound.
- **Empty list:** It returns `""` in every function that takes a list.
- **Bound of zero or below:** Every valid arrangement satisfies it, so the result is the smallest one. A bound of 0 is still a bound, so a list keeps its zeros.
- **Bad input:** A value outside 0 to 9, a value that is not an integer, a boolean, or a negative `n` raises `ValueError`. A bound that is not an integer also raises `ValueError`.
- **Input safety:** The caller's list is not changed.
