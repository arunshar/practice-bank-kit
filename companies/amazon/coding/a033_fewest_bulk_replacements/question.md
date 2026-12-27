# a033: Fewest bulk replacements to make values contiguous

**Kind:** coding | **Topic:** graph traversal, topological order and union-find | **Roles:** Software Engineer | **Level:** not given | **Round:** not given, listed at 40 minutes | **Reported month:** not given | **Difficulty:** hard | **Frequency:** low | **Mentions:** 2

**Source:** a reported Amazon interview (month not given). Only a two-sentence summary was available. The source showed no examples, limits or function signature.

## Problem

You get an array of integers called `values`. You may edit it with one kind of operation, as many times as you like. You name two values `x` and `y`, and every element that currently equals `x` becomes `y`. One operation counts as one, no matter how many elements it changes.

The array is finished when each value that is still present sits in one unbroken run. The runs do not have to be in sorted order.

Return the smallest number of operations that finishes the array. The bank's name for the function is `fewest_replacements(values)`.

Plan about 40 minutes, which is the time that the source lists.

## Examples

The source showed no examples. All of these are mine.

| `values` | Output | Reason |
|---|---|---|
| `[3, 1, 1, 2]` | 0 | Each value is already one run. |
| `[1, 2, 1]` | 1 | Turning 2 into 1 gives `[1, 1, 1]`. |
| `[5, 8, 8, 8, 5]` | 1 | Turning 8 into 5 is one operation, although it changes three elements. |
| `[1, 2, 1, 3, 2, 3]` | 2 | Turning 2 into 1 and then 3 into 1 works, and no single operation does. |
| `[4, 1, 4, 2, 2, 6, 2, 6]` | 2 | Turning 1 into 4 and 6 into 2 gives `[4, 4, 4, 2, 2, 2, 2, 2]`. |
| `[-1, 0, -1, 9, 9]` | 1 | Turning 0 into -1 is enough. |

## Constraints

The source gives no limits. These are the bank's choices.

- The length `n` satisfies $0 \le n \le 2 \cdot 10^5$.
- Each value satisfies $-10^9 \le values[i] \le 10^9$, so zero and negative values are valid.
- For the ring in variant 3, assume $n \le 2000$.

## Variants

The source shows no variants. The three below are mine.

1. **Return the operations:** Return a shortest list of operations as pairs `(x, y)`, in the order in which they are applied. The bank's name is `replacement_steps(values)`.
2. **Break ties by changed elements:** Among all plans with the fewest operations, find the smallest total number of element changes. Return the pair `(operations, changes)`. The bank's name is `fewest_replacements_and_changes(values)`. For `[5, 8, 8, 8, 5]` the answer is `(1, 2)`.
3. **Values on a ring:** The last element is next to the first, so a run may wrap around the end. Return the smallest number of operations. The bank's name is `fewest_replacements_on_ring(values)`. For `[1, 2, 3, 1]` the ring answer is 0, while the plain answer is 2.

## Follow-ups

The source shows no follow-ups. These are mine.

1. **Elements arrive one at a time:** After each new element, report the answer for the array so far. The bank's name is `running_fewest_replacements(values)`, which returns one answer per prefix.
2. **Values from outside the array:** May `y` be a value that is not in the array, and can that ever lower the answer?
3. **A different price:** The related bank question a018 charges one unit for each changed element. Can one plan be best under both prices?
4. **Data on many machines:** The array is split into consecutive pieces on several machines. How do you compute the answer without moving the whole array?

## Assumptions

- **Meaning of `x` and `y`:** They are values and not positions. One operation changes every matching element in the whole array.
- **Choice of `y`:** `y` may be any integer, even one that is not in the array. An operation with `x` equal to `y`, or with `x` absent, still counts as one operation and changes nothing.
- **Touching runs:** Two different values that sit next to each other are two separate runs, and this is acceptable. `[1, 1, 2, 2]` needs 0 operations.
- **Single elements:** A value that occurs once is already one run.
- **Empty array:** The answer is 0. The functions that return lists return an empty list, and the pair is `(0, 0)`.
- **Repeated changes:** In variant 2, an element that changes twice counts as two changes.
- **Ties in the operations:** `replacement_steps` keeps the value that appears first when several choices are equally short. It lists the operations by the first position of `x`, and it changes each value at most once.
- **Ring of one value:** A ring in which every element is equal is one run.
- **Range checks:** Any integer is accepted, and the code does not reject values outside the stated range.
- **Input:** The functions do not modify the input list.
