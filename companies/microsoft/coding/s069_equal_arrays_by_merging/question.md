# s069: Longest identical arrays after merging contiguous segments

**Metadata:** kind: coding | topic: two pointers and sliding window | roles: Software Engineer | level: new graduate | round: online assessment on HackerRank, first of two problems (s070 is the second) | reported month: Sep 2026 | mentions: 1 | difficulty: untagged

**Source:** This comes from a reported Microsoft interview (Sep 2026). The source gives a short recalled task and a fuller restated version with an input format, limits and one example. The trend guide lists the same task by title and keywords only. The original assessment text and the hidden tests are not shown.

## Problem

You receive two arrays, `A` and `B`, that hold positive integers. One operation picks a contiguous block in either array and replaces the whole block with a single element, which is the sum of the block. You may apply any number of operations to each array, including none.

The goal is to make the two arrays identical. That means equal lengths and equal values at every index.

**Base task:** Return the greatest length that the identical arrays can have. Return `-1` when no sequence of operations makes them identical.

**Function to write:** `max_equal_length(a, b) -> int`

**Program form:** The assessment reads the input as text. The first line holds `n` and `m`, the second line holds the `n` values of `A`, and the third line holds the `m` values of `B`. The program prints one integer. The function `solve(text) -> str` covers this form.

## Examples

Example 1 comes from the source. The other examples were written for this bank.

| Example | A | B | Answer | Reason |
|---|---|---|---|---|
| 1 (source) | `[1, 2, 3]` | `[3, 1, 2]` | `2` | Both arrays can become `[3, 3]`. |
| 2 | `[4, 1, 5]` | `[4, 1, 5]` | `3` | The arrays already match, so no operation is needed. |
| 3 | `[1, 4, 2]` | `[3, 4]` | `1` | Only `[7]` is reachable from both. |
| 4 | `[2, 2]` | `[5]` | `-1` | No operation can make them match. |
| 5 | `[1, 1, 1, 1]` | `[2, 2]` | `2` | `A` becomes `[2, 2]`. |

The source also shows one operation on its own: merging the block `[3, 4]` inside `[2, 3, 4]` gives `[2, 7]`.

As program input, example 1 is the three lines `3 3`, `1 2 3` and `3 1 2`, and the output is `2`.

## Constraints

These limits come from the source.

- `1 <= n, m <= 2 * 10**5`
- `1 <= A[i], B[i] <= 10**9`
- A sum can reach `2 * 10**14`, so a language with fixed-size integers needs a 64-bit type.

## Variants

The source shows no variants. These four were added for practice.

1. **Return the array:** `longest_common_merge(a, b)` returns the longest identical array itself, or `None` when there is none. Example: `[1, 2, 3]` and `[3, 1, 2]` give `[3, 3]`.
2. **Zeros allowed:** `max_equal_length_nonnegative(a, b)` accepts values of zero or more. Example: `[0, 0, 3]` and `[0, 3]` give `2`.
3. **Any integers:** `max_equal_length_signed(a, b)` also accepts negative values, with arrays of at most a few thousand elements. Example: `[1, 1, 3]` and `[2, -1, 4]` give `2`.
4. **Many arrays:** `max_equal_length_many(arrays)` makes every array in a list of positive arrays identical. Example: `[1, 2, 3]`, `[3, 1, 2]` and `[3, 3]` give `2`.

## Follow-ups

The source shows no follow-ups. These five are likely ones and were added for practice.

1. Prove that your method finds the greatest length.
2. Where does the method break when zeros or negative values are allowed?
3. What changes when the arrays arrive as streams that do not fit in memory?
4. What can go wrong with number types in C++ or Java?
5. How many operations do you need to reach the longest identical array?

## Assumptions

- **Empty arrays:** The limits say that both arrays have at least one element, so an empty array raises `ValueError`.
- **Bad values:** The base function, variant 1 and variant 4 raise `ValueError` for zero, a negative number, a boolean or a value that is not an integer. Variant 2 accepts zero, and variant 3 accepts every integer.
- **Upper limits:** The functions do not reject inputs above the stated size or value limits.
- **Block of one:** A block with one element is allowed and changes nothing. An empty block is not allowed, so no operation can create a new zero.
- **Input arrays:** The functions do not change the lists that the caller passes in.
- **Many arrays:** A list with one array returns the length of that array. An empty list raises `ValueError`.
- **Program input:** Any whitespace may separate the numbers. A wrong count of numbers, or a token with a character outside the ten ASCII digits, raises `ValueError`.
