# m065: Merge three sorted arrays without duplicates

**Metadata:** kind coding | topic two pointers and sliding window | difficulty medium (my rating, the source has none) | roles SWE | level not stated | round phone screen | reported Jul 2026 | mentions 1

**Source:** a reported Meta interview (Jul 2026). The candidate describes this problem in one line. A practice version in the same source adds the full statement, one example and the limits. The source gave no hint and no test cases. A second listing gives only a title and keywords.

## Problem

You receive three integer lists `a`, `b` and `c`. Each list is already in nondecreasing order, and it may hold repeated values. Any of the lists may be empty.

Write `merge_three_unique(a, b, c)`, which returns one list in increasing order. The list holds each value that occurs anywhere in the input exactly once.

You may not join the three lists and sort the result. Apart from the input, try to use memory that grows only with the size of the output.

The practice version reads text. It has three lines, and each line holds a list length followed by that many values. The program prints the merged values with spaces between them. Write `solve(text)` for that format.

## Examples

The first example comes from the source. The others are mine.

| `a` | `b` | `c` | Result |
|---|---|---|---|
| `[1, 2, 2, 8]` | `[2, 3, 8]` | `[0, 1, 3, 3, 9]` | `[0, 1, 2, 3, 8, 9]` |
| `[]` | `[]` | `[]` | `[]` |
| `[5, 5, 5]` | `[]` | `[5]` | `[5]` |
| `[-3, -1]` | `[-2, -1, 0]` | `[-3]` | `[-3, -2, -1, 0]` |
| `[1, 2]` | `[3, 4]` | `[5, 6]` | `[1, 2, 3, 4, 5, 6]` |
| `[2, 1]` | `[]` | `[]` | `ValueError` |

In the text format, the source example has this input:

```text
4 1 2 2 8
3 2 3 8
5 0 1 3 3 9
```

The output is `0 1 2 3 8 9`.

## Constraints

- Each list holds between $0$ and $2 \cdot 10^5$ values.
- Every value fits in a signed 32-bit integer.
- Extra memory should be proportional to the output size where that is possible.

## Variants

The source shows no variants. These three are mine.

1. **Any number of lists:** Write `merge_many_unique(arrays)`, which has the same contract for a sequence of sorted lists. For example, `[[1, 4], [1, 3], [], [2, 4]]` gives `[1, 2, 3, 4]`.
2. **Streams:** Write `merge_unique_streams(streams)`, which yields the merged values one at a time. The streams may be endless. The first result must appear after reading only one value from each stream.
3. **Few distinct values:** Write `merge_three_unique_long_runs(a, b, c)`, which has the same result for sorted input. Suppose that each list is very long but holds only a few distinct values. Read far fewer elements than the lists contain.

## Follow-ups

The source shows no follow-ups. These are mine.

1. What is the running time of your merge, and how do you prove it?
2. Could you merge two lists first and then merge the third? What does that cost?
3. What changes if `a` has enough free space at its end to hold everything, and you must write the result there?
4. What changes if a value should be kept only when it occurs in at least two of the three lists?
5. The lists are now files that do not fit in memory. How do you merge them?

## Assumptions

- **Duplicates:** A repeat is removed whether it occurs inside one list or across lists. The source example shows both cases.
- **Unsorted input:** `merge_three_unique` and `merge_many_unique` raise `ValueError` when a list decreases anywhere. Equal neighbors are allowed.
- **Unsorted streams:** `merge_unique_streams` raises `ValueError` when it reads a value smaller than the previous value of the same stream. The caller keeps the results that came before the error.
- **Long runs:** `merge_three_unique_long_runs` trusts that its input is sorted, because a check would read every element.
- **Empty input:** Three empty lists give an empty list, and zero lists or streams give no values. `solve` then returns an empty string.
- **Input lists:** The functions return a new list and never change the input.
- **Text format:** `solve` ignores blank lines and needs exactly three other lines. An empty list is the line `0`. A missing line, a wrong or negative length, or a token that is not an integer in ASCII digits raises `ValueError`.
- **Value range:** The code does not enforce the 32-bit limit, because Python integers do not overflow.
