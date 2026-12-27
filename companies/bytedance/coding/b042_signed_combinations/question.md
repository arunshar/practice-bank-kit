# b042: Unique combinations that hit a target, with negatives

**Metadata:** kind coding, topic backtracking and recursion, roles SWE (short video team), level experienced hire, round phone screen, reported Sep 2026, difficulty not stated, mentions 1.

**Source:** a reported ByteDance interview (Sep 2026). The exact interview problem is not confirmed. The candidate said only that it was a variant of a known practice problem with negative numbers allowed. The rules below come from a reconstruction on the source, which matched the report to the combination sum problem that uses each element once. A trend table row repeats the same idea with a title and keywords only.

## Problem

You receive an array of integers and an integer target. The array may hold negative numbers, zeros and repeated values.

Find every distinct combination of array elements that sums to the target. You may use each array position at most once. Two positions that hold the same value are two separate elements, so a value may appear in a combination as many times as it appears in the array.

Follow these output rules:

- Do not list the same combination twice. Two combinations are the same when they hold the same values with the same number of copies.
- Write the numbers inside a combination in non-decreasing order.
- List the combinations in lexicographic order.

Write `unique_combinations(numbers, target)`, which returns the list of combinations.

The full program reads `n`, then the `n` numbers, then the target. It prints one combination per line with spaces between the numbers. It prints one empty line when no combination exists. The function `solve(text)` does this work on strings, and `parse_input(text)` returns the numbers and the target. The exercise file also has `unique_combinations_plain(numbers, target)`, which returns the same list and is meant for your first working version.

## Examples

**Example 1 (input from the source, output corrected):**

```text
6
-1 0 1 2 -1 3
1
```

```text
-1 -1 0 1 2
-1 -1 0 3
-1 -1 1 2
-1 -1 3
-1 0 2
-1 2
0 1
1
```

The source printed only the last five of these lines. A brute-force check finds all eight, and each of the three missing lines sums to 1.

The remaining examples are mine.

| Example | Numbers | Target | Combinations |
|---|---|---|---|
| 2 | `-3 -1 0 1` | `-3` | `-3`, then `-3 -1 0 1`, then `-3 -1 1`, then `-3 0` |
| 3 | `-2 -1` | `-3` | `-2 -1` |
| 4 | `0 0 0` | `0` | `0`, then `0 0`, then `0 0 0` |
| 5 | `1 2` | `50` | none, so the program prints one empty line |

## Constraints

- $1 \le n \le 20$
- $-50 \le$ each number $\le 50$
- $-200 \le$ target $\le 200$

## Variants

The source reports no variant. I added these two for practice.

1. **Count only:** Return the number of distinct combinations without listing them. Write `count_combinations(numbers, target)`.
2. **Fixed size:** Return only the combinations with exactly `size` elements. Write `unique_combinations_of_size(numbers, target, size)`.

## Follow-ups

The source reports no follow-up for this problem. I added these for practice.

1. The target is 0. Does the empty combination count, and what changes in the code?
2. The usual code for positive numbers stops when it hits the target, and it also stops when the sum passes the target. Which of these stops is still safe here?
3. Each element may now be used any number of times. What goes wrong with negative numbers?
4. The array has 40 elements and the values can be very large. You only need to know whether one combination exists. What do you do?
5. The output is too large to hold in memory. How do you change the design?

## Assumptions

1. **Interview problem:** The report does not confirm the exact problem. I use the "each element once" version, because the source reconstructed that one.
2. **Empty combination:** The statement does not say whether it counts when the target is 0. The code suggested on the source records it, so ask the interviewer. I leave it out by default. `unique_combinations` and `count_combinations` accept `include_empty=True` for the other reading. In variant 2, `size = 0` asks for the empty combination directly, so target 0 gives `[[]]`.
3. **Tie rule in the order:** Numbers compare by value and not as text. When one combination is the start of another, the shorter one comes first, so `-3` comes before `-3 0`.
4. **Zeros:** A zero is an ordinary element. The combinations `0`, `0 0` and `0 0 0` are all different.
5. **Empty array:** The constraints exclude it in the text input. The functions accept it and return no combinations.
6. **Invalid input:** `parse_input` raises `ValueError` when a token is not a plain integer in ASCII digits, when the token count is wrong, or when a limit is broken. The other functions accept any length, and they raise `ValueError` for a value or a target that is not an integer. Variant 2 also rejects a negative size.
