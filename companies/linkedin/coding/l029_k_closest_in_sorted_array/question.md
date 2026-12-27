# l029: K closest elements in a sorted array

**Kind:** coding | **Topic:** binary search on index and on answer | **Roles:** SWE | **Level:** untagged | **Round:** onsite coding | **Reported month:** Aug 2026 (last asked 16 Aug 2026) | **Mentions:** 1

**Source:** a reported LinkedIn interview (Aug 2026). The source gives a short statement, the two follow-ups and grading notes. It gives no examples and no size limits. It says that the problem matches LeetCode 658, and it rates the problem medium.

## Problem

You receive an array of numbers that is already sorted from small to large, a target `x` and an integer `k`.

Write `k_closest(values, target, k)`. It returns the `k` values that are closest to `x`. The result must also be sorted from small to large. When two values are equally far from `x`, prefer the smaller one.

Be ready to prove that your code is correct, above all when two distances are equal.

## Examples

The source shows no examples, so all of these are mine.

```text
1. values = [1, 3, 4, 8, 10, 15], x = 7, k = 3  ->  [4, 8, 10]
2. values = [2, 4, 6, 8], x = 5, k = 1          ->  [4]
3. values = [2, 4, 6, 8], x = 5, k = 3          ->  [2, 4, 6]
4. values = [1, 1, 2, 2, 2, 2, 2, 3, 3], x = 3, k = 3  ->  [2, 3, 3]
5. values = [5, 6, 9], x = -4, k = 2            ->  [5, 6]
```

- In example 1 the distances are 6, 4, 3, 1, 3 and 8. The three smallest belong to 8, 4 and 10.
- In example 2 the values 4 and 6 are both at distance 1, so the smaller one wins.
- In example 3 the values 4 and 6 are in the result. The values 2 and 8 are both at distance 3, so 2 takes the last place.
- Example 5 shows that the target may lie outside the range of the array.

## Constraints

The source gives no limits. These are mine:

- The array holds between 1 and $10^6$ integers, and $1 \le k \le n$.
- The array may contain repeated values, and `x` does not have to be in it.
- When `k` is small, the code should read only a small part of the array.

## Variants

1. **A second method (from the source):** The interviewer wants two different in-memory methods and a comparison of their costs. Implement the other one as `k_closest_second_method(values, target, k)`. Compare the two when `k` is small and when `k` is close to $n$.
2. **Unsorted input (from the source):** Implement `k_closest_unsorted(values, target, k)`. The values arrive in any order, and in my version they may come from an iterator that can be read only once. The result must still be sorted. For example, `[8, 1, 15, 4, 10, 3]` with `x = 7` and `k = 3` gives `[4, 8, 10]`.
3. **Data that does not fit in memory (from the source, interface mine):** The sorted data is stored in blocks. Implement `k_closest_from_blocks(index, read_block, target, k)`.
   - `index[b]` is a tuple with the first value, the last value and the number of values of block `b`. The index fits in memory.
   - `read_block(b)` returns the sorted values of block `b`, and it is expensive.
   - Read a block at most once, and only when at least one of its values is in the result.
   - For the blocks `[1, 3]`, `[4, 8]`, `[10, 15]` with `x = 9` and `k = 1`, the answer is `[8]` and only block 1 is read.

## Follow-ups

1. Prove that each step of your search moves in the correct direction. What happens on a tie, and why? (From the source, which calls this the main grading point.)
2. What changes when the input is unsorted? (From the source.)
3. What changes when the array does not fit in memory? Which reads are random and which are sequential? (From the source.)
4. How do the two in-memory methods compare for small `k` and for `k` close to $n$? (From the source, as preparation advice.)
5. What changes when a tie should prefer the larger value? (mine)
6. How would you answer many targets on the same array with the same `k`? (mine)

## Assumptions

- Distance means $|v - x|$. The full order is the distance first and the smaller value second.
- Repeated values count separately, so the result may repeat a value as often as the array does.
- Equal copies of a value look the same in the result, so it does not matter which copy is taken.
- The values and the target are integers. The code also runs on finite floats, but rounding could then decide a near tie.
- `k` is an integer from 1 to $n$. Any other `k` raises `ValueError`, and so does `True`. An empty array therefore raises `ValueError` for every `k`.
- The caller guarantees the sorted order. The code does not check it, because a check would read the whole array.
- The result is a new list, and the input does not change.
- In the block variant, every block holds at least one value, and equal values may cross a block border. A broken index, or a block that does not match its index entry, raises `ValueError`.
