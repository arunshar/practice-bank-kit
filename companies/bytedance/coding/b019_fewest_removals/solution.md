# b019: Fewest intervals to delete so that none overlap, solution

**Clarifying questions:**

1. Do you want the fewest deletions or the largest total length of what remains? One report describes the second goal, and the greedy method is wrong for it. I solve the first goal unless you say otherwise.
2. Do two intervals that only touch overlap? I assume that they do not, because the end is excluded.
3. Is `start < end` guaranteed? I raise `ValueError` when it is broken.
4. Is the input sorted, and can it hold copies? I assume any order, and each copy counts as its own interval.
5. Do you need only the count, or also which intervals to delete? I return the count, and the positions need only a small change.

**Brute force:** Try every subset, reject the ones that contain an overlap, and keep the largest valid one. There are $2^n$ subsets and each check compares up to $n(n-1)/2$ pairs, so the cost is $O(2^n n^2)$ time and $O(n)$ space. The tests use this method as the reference answer. A better first step sorts by end and runs a dynamic program that looks back at every earlier interval. That takes $O(n^2)$ time, which is $4 \cdot 10^{10}$ steps at the reported limit.

**Optimal approach:** Deleting the fewest intervals is the same task as keeping the most. Sort the intervals by end and scan them once. Keep an interval when its start is at or after the end of the last kept one. The answer is `n` minus the number kept.

The key insight is that a kept interval affects later choices only through its end. Among the intervals that can come next, the one that ends first leaves the most room, so choosing it never hurts. Its length and its start do not matter once it fits.

Here is a trace on the source example, sorted by end:

| Interval | Last kept end | Decision | Kept so far |
|---|---|---|---|
| `[1,2)` | none | keep | 1 |
| `[2,3)` | 2 | keep, because 2 >= 2 | 2 |
| `[1,3)` | 3 | delete, because 1 < 3 | 2 |
| `[3,4)` | 3 | keep, because 3 >= 3 | 3 |

The result is $4 - 3 = 1$, which matches the source.

**Why it is optimal:** There are two separate claims.

- **The count is the smallest possible:** Let the kept ends be $e_1 < e_2 < \dots < e_k$. Every input interval $[s, e)$ satisfies $s < e_j \le e$ for at least one $j$. A kept interval satisfies this with its own end. A deleted interval was rejected because $s < e_j$ for the last kept end $e_j$, and $e_j \le e$ holds because the scan goes in order of end. Assign each interval to one such $j$, which makes $k$ groups. Two intervals in group $j$ overlap, because the larger of their starts is below $e_j$ and the smaller of their ends is at least $e_j$. A valid selection therefore holds at most one interval per group, so it holds at most $k$ intervals. The greedy scan keeps exactly $k$, so no selection beats it.
- **The running time is the best for comparisons:** Consider an algorithm that learns about the endpoints only by comparing them. Take inputs whose $n$ intervals are far apart, so the answer is 0. Let $A$ and $B$ be two intervals that are next to each other on the line, with $A$ first. The algorithm must compare the end of $A$ with the start of $B$. If it did not, we could swap the order of just those two values. Every comparison it made would give the same result, yet the two intervals would now overlap and the answer 0 would be wrong. The comparisons on that path therefore fix the full left-to-right order of the intervals. Different orders need different paths, and there are $n!$ orders. A comparison has at most three outcomes, so some path has at least $\log_3(n!) = \Omega(n \log n)$ comparisons.

The second claim covers only algorithms that compare endpoints. Integers from a small range can be sorted faster with a counting or radix sort.

**Complexity:** Let $n$ be the number of intervals and $c$ the capacity in follow-up 4.

| Function | Time | Extra space |
|---|---|---|
| `fewest_removals`, `fewest_removals_closed`, `intervals_to_remove` | $O(n \log n)$ | $O(n)$ |
| `longest_total_length`, `fewest_removals_longest_rest` | $O(n \log n)$ | $O(n)$ |
| `fewest_removals_sorted_by_start` | $O(n)$ | $O(1)$ |
| `fewest_removals_with_capacity` | $O(n \log n + n c)$ | $O(n)$ |

Every function is iterative, so Python's recursion limit does not matter.

**Variants:**

1. **Longest total length:** This is weighted interval scheduling, where the weight is the length. The greedy method fails on `[1,10], [1,2], [2,3]`. It keeps the two short intervals for a total of 2, while the long one alone gives 9. Sort by end and let `best[i]` be the best score that uses the first `i` intervals. For interval `i`, either skip it or take it. Taking it adds its length to `best[p]`, where `p` is the number of intervals that end at or before its start. A binary search on the sorted ends finds `p` in $O(\log n)$. The score is the pair (length, count), so a tie on length goes to fewer deletions.
2. **Fewest deletions, then largest coverage:** Use the same dynamic program with the score (count, length). Python compares tuples from left to right, so length only breaks ties. The plain greedy method gives the right count here, but it can leave too little coverage. On `[1,2], [1,5]` it keeps `[1,2]`, while the better choice keeps `[1,5]` for a length of 4.
3. **Touching counts as overlap:** Change the test from `start >= last_end` to `start > last_end`. The proof still works with closed intervals, because every interval in group $j$ now contains the point $e_j$ itself.

**Follow-ups:**

1. **Return the positions:** Sort positions by their interval's end, record the kept ones, and return the rest. The answer may not be unique, so agree with the interviewer that any smallest set is fine.
2. **Prove the greedy choice:** Give the group argument above. The usual exchange argument also works. Take any best selection and replace its first interval with the one that ends first overall. The new interval ends no later, so the rest still fits and the size does not change. Repeat this on the intervals that start at or after that end.
3. **Input sorted by start, one at a time:** Keep only the last end and a counter. When a new interval starts before the last end, one of the two must go, so add 1 and set the last end to the smaller of the two ends. Forgetting this minimum is the usual mistake. The scan needs $O(n)$ time and $O(1)$ extra space, and it works on a generator.
4. **Capacity for several overlaps:** Scan by start and keep the ends of the open intervals in order. Remove the ends that are at or before the new start, then add the new end. If more than `capacity` intervals are open, delete the one that ends last. One of them must go, because they all contain the points just after the current start. Deleting the one that ends last leaves the smallest possible ends for later intervals. With a capacity of 1 this becomes follow-up 3. The sorted list costs $O(c)$ per insertion, and a balanced tree would lower that to $O(\log c)$.
5. **Orders that fail:** Keeping the earliest start fails on `[1,100], [2,3], [4,5], [6,7]`, where it deletes three intervals and one is enough. Taking the shortest first fails on `[1,5], [4,6], [5,9]`. It keeps only `[4,6]` and deletes two, while deleting `[4,6]` alone is enough.

**Pitfalls:**

- Solving the wrong goal is the largest risk here, because one report describes length and the other sources describe count.
- Writing `start > last_end` deletes intervals that only touch.
- Starting with `last_end = 0` breaks on negative values. Testing `if last_end` in place of `if last_end is None` also breaks, because an end can be 0.
- Sorting the caller's list in place changes their data. The code uses `sorted`, which makes a copy.
- Returning the number kept in place of the number deleted is an easy slip at the end.
- `str.isdigit` accepts characters outside the ten ASCII digits, so the parser checks each token against `[0-9]`.

**Practice advice from the source:** Allow 15 minutes for the code. Then spend 10 minutes on a comparison with brute force over all subsets of small inputs, and include duplicate intervals and touching endpoints.

**How to say it in the interview:**

1. "First I want to confirm the goal. Do we want the fewest deletions, or the longest total length that remains? I also assume that touching intervals do not overlap."
2. "Deleting the fewest is the same as keeping the most. Checking every subset is exponential, so I want an order that lets me decide once per interval."
3. "I sort by end. The interval that ends first leaves the most room for the rest, so I keep it and skip everything that starts before it ends."
4. "This is optimal because each interval contains the moment just before one of my kept ends. That makes k groups of intervals that all overlap each other, and any answer can use at most one from each group."
5. "The sort costs O(n log n) and the scan costs O(n). For 200,000 intervals that is fast." Then write the code and trace the example with the touching case.
6. "If the goal is total length, the greedy method fails, and I would use a dynamic program over the same sorted order with a binary search."
