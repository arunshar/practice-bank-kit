# b010 solution: Find a target in a rotated sorted array

**Clarifying questions:**

1. Are all values distinct? The answer decides whether $O(\log n)$ is possible in the worst case.
2. Can the rotation be zero? I assume yes, so a plain sorted list is a legal input.
3. What should an empty list return? I assume `-1`.
4. If values repeat, which index should I return? I assume any index is fine unless you want the smallest one.
5. May I trust that the input really is a rotated ascending list? Checking it would cost $O(n)$.

**Brute force:** Scan the list from left to right and return the first index that holds the target. This takes $O(n)$ time and $O(1)$ extra space. It is correct with duplicates too, so it serves as the test oracle. It ignores the order of the values, so it misses the required bound.

**Optimal approach:** Use one binary search that keeps a closed range `[lo, hi]`. The invariant says that if the target is in the list, its index is inside this range.

The key insight is that a rotated list has at most one drop, which is a place where a value is larger than the next one. Cut the range at `mid`. The drop can be in only one of the two halves, so at least one half is sorted.

- If `nums[lo] <= nums[mid]`, the left half is sorted.
- Otherwise the drop is on the left, so the right half is sorted.

We cannot tell directly whether the target is in the half that has the drop. A sorted half is easy to test, because its two end values bound everything inside it. If the target lies between those ends, keep the sorted half. If it does not, keep the other half. The range loses at least half of its elements at each step.

Here is the dry run for `[4,5,6,7,0,1,2]` and target `0`:

| lo | hi | mid | nums[mid] | sorted half | decision |
|---|---|---|---|---|---|
| 0 | 6 | 3 | 7 | left, 4 to 7 | 0 is outside it, so `lo = 4` |
| 4 | 6 | 5 | 1 | left, 0 to 1 | 0 is inside it, so `hi = 4` |
| 4 | 4 | 4 | 0 | not needed | found, return 4 |

For target `3` the ranges are `[0,6]`, `[4,6]` and `[6,6]`. Then `lo` becomes 7, the range is empty, and the result is `-1`.

**Why it is optimal:** Consider any algorithm that learns about the list only by comparing the target with elements or elements with each other. It must be able to give $n + 1$ different answers, which are the $n$ indexes and `-1`. Each comparison has at most three outcomes, so $k$ comparisons separate at most $3^k$ answers. Therefore $3^k \ge n + 1$, which gives $k \ge \log_3(n + 1)$. The worst case is $\Omega(\log n)$ in this comparison model, and the binary search matches it up to a constant factor.

**Complexity:**

| Function | Time | Extra space |
|---|---|---|
| `search_rotated` | $O(\log n)$ | $O(1)$ |
| `search_rotated_two_step` | $O(\log n)$ for distinct values | $O(1)$ |
| `search_rotated_with_duplicates` | $O(\log n + s)$ with $s$ shrink steps, and $O(n)$ in the worst case | $O(1)$ |
| `find_rotation_start` | $O(\log n)$ for distinct values, and $O(n)$ in the worst case with repeats | $O(1)$ |
| `first_index_with_duplicates` | $O(n)$ in the worst case | $O(1)$ |

All the functions are loops, so Python's recursion limit does not matter.

**Variants:**

1. **Duplicates allowed:** One new case appears. When `nums[lo] == nums[mid] == nums[hi]`, the drop can be in either half. The middle value is not the target at this point, so both ends are not the target either. Move `lo` up by one and `hi` down by one, and the invariant still holds.

   The other two tests stay correct. Suppose the three values are not all equal and `nums[lo] <= nums[mid]`. If the drop were in the left half, then `nums[mid] <= nums[hi] <= nums[lo]`, because each value after the drop is at most each value before it. Together these would make all three values equal, which is a contradiction. So the left half is sorted.

2. **Rotation point:** Compare `nums[mid]` with `nums[hi]`. A larger middle value means that the drop is to the right of `mid`. A smaller one means that the answer is at `mid` or to its left. When they are equal, check whether the drop is exactly at `hi`. Return `hi` if it is, and otherwise reduce `hi` by one. Without that check, `[1,1,3,1]` gives index 0. That index holds the minimum value, but the original list starts at index 3.

3. **Two separate steps:** Find the rotation point, and then run a normal binary search over positions in the original sorted list. Position `r` maps to index `(start + r) % n`. This version is easier to explain, but it runs two searches of $O(\log n)$ steps.

4. **Smallest index with duplicates:** The rotation point splits the list into two sorted slices. Search the left slice for the first value that is at least the target, and then do the same in the right slice. The first match is the smallest index.

**Follow-ups:**

1. **What changes when the end values are equal, and why shrink by one at each end?** With `lo = 0`, `mid = 2` and `hi = 4`, both `[1,0,1,1,1]` and `[1,1,1,0,1]` show the values 1, 1 and 1. The 0 is on the left in the first list and on the right in the second. The three values look the same, so no rule based on them can choose a half safely. We only know that both ends equal the middle value, which is not the target. Removing those two elements is therefore safe, and these three values do not justify removing any other element.

2. **What is the worst case with duplicates, and can anything do better?** The worst case is $O(n)$, and no deterministic algorithm that reads elements can beat it asymptotically. Take a list of $n$ ones and search for 0. The correct answer is `-1`. Suppose an algorithm answers `-1` without reading position $i$. Put a 0 at position $i$. The new list is still a rotation of a sorted list, and the algorithm sees the same values, so it gives the same wrong answer. It must therefore read all $n$ positions. When equal probes are rare, the search still runs in close to $\log_2 n$ steps.

3. **Why is each comparison strict or not strict?**
   - `while lo <= hi` keeps a range with one element alive. With `<`, the list `[1]` and target 1 would return `-1`.
   - `nums[lo] <= nums[mid]` needs the equal case because `lo == mid` when the range has one or two elements. With `<`, the list `[3,1]` and target 1 would return `-1`.
   - `nums[lo] <= target` and `target <= nums[hi]` include the ends, because the target can sit exactly on an end.
   - The comparisons with `nums[mid]` are strict because that element was already checked. Making them non-strict would not change the result, but strict tests match the new bounds `mid - 1` and `mid + 1`.

4. **Which tests would you write?** I would cover an empty list, one element, two elements in both orders, no rotation, and the smallest value at index 1 and at the last index. I would also search for a missing target below, between and above the values. For duplicates I would use a list of equal values and a single 0 at each position of a list of ones. I would then compare every rotation of every small list with a linear scan, which checks the boundaries well.

5. **What changes when many queries arrive for the same array?** Find the rotation point once and store it. Each query is then a plain binary search with the index mapping from variant 3. If memory allows, a dictionary from value to index gives $O(1)$ expected time per query after $O(n)$ setup.

6. **Which index do you return when the target repeats?** I agree on a rule first. Any index is cheapest to code. For the smallest index, I use the rotation point and a lower-bound search in each sorted slice. Finding one copy and walking left from it can take $O(n)$ steps. That walk also needs care, because copies can sit at both ends of the list, as in `[1,1,3,1]`.

**Pitfalls:**

- Using `<` in `nums[lo] <= nums[mid]` breaks ranges of two elements.
- Testing the target against `nums[mid]` alone does not work. Both ends of the sorted half are needed.
- Using the distinct version on repeated values can lose the target. For `[1,0,1,1,1]` and target 0, it treats the left half as sorted and returns `-1`.
- Fixing an off-by-one error without saying why weakens a correct answer. Say what each boundary means as you write it.
- Claiming $O(\log n)$ for the duplicates version is wrong in the worst case.
- Slicing the list in Python copies elements and makes the search $O(n)$. Pass indexes instead.
- Computing `(lo + hi) / 2` can overflow with fixed-width integers in C++ or Java. The form `lo + (hi - lo) / 2` avoids this. Python integers do not overflow.

Both source examples are correct, and the code reproduces them.

**How to say it in the interview:**

1. "I will first confirm that the values are distinct, that zero rotation is allowed, and that an empty list returns -1."
2. "A linear scan takes $O(n)$. The list has at most one drop, so when I cut it at the middle, at least one half is sorted."
3. "My invariant is that the target, if it exists, stays inside the closed range from lo to hi. I find the sorted half, check whether the target is between its ends, and keep the correct half."
4. "I will write the loop now and explain each boundary. I use less-than-or-equal between lo and mid because they can be the same index."
5. "I will trace target 0 and target 3 on the example, and then test one element and `[3,1]`."
6. "This takes $O(\log n)$ time and $O(1)$ space. If values can repeat, three equal probes hide the drop, so I shrink both ends by one and the worst case becomes $O(n)$."
