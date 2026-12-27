# s041: Solution

**Clarifying questions:**

- Does a pick remove one element or every copy of the value? It removes one element, and the other copies stay.
- Are all values positive? The source assumes so. Follow-up 3 covers zero and negative values.
- How large can the values be, and are they dense? This decides whether an array indexed by value is safe.
- Can the list be empty? This bank returns 0.

**Brute force:** Try every legal pick from the current list, apply the deletions, and recurse. With $n$ elements there can be up to $n!$ orders of picks, for example when all values are far apart. The tests use this search on small lists, with a cache on the remaining elements.

A better brute force chooses a set of distinct values with no two neighbors. With $k$ distinct values it checks up to $2^k$ sets.

**Optimal approach:** The key insight is that the order of the picks does not matter. Only the set of picked values matters.

1. Once you pick `v`, all copies of `v - 1` and `v + 1` are gone. Nothing left in the list can delete the other copies of `v`, so you should pick all of them. The value `v` is therefore worth `points[v] = v * count(v)` as a whole.
2. Two values can both be picked exactly when they do not differ by 1. So the task is to choose a set of distinct values, with no two neighbors, that has the largest sum of points.
3. A missing value splits the distinct values into separate runs of consecutive integers. Runs do not affect each other, so their best scores add up.
4. Inside one run, walk upward and keep two totals. `take` is the best score when the last value is picked, and `skip` is the best score when it is not.

$$\text{take}' = \text{skip} + \text{points}[v], \qquad \text{skip}' = \max(\text{take}, \text{skip})$$

Both totals start at 0 for each run, and the run adds $\max(\text{take}, \text{skip})$ to the answer.

A value `v` starts a run when `v - 1` is not in the count table. This check finds every run without sorting. The walk visits each distinct value once, because only the start of a run begins a walk.

The source suggests a second form that sorts the distinct values. When there is a gap before `v`, that form uses `take' = max(take, skip) + points[v]`. It gives the same answer and is equally good to write in an assessment.

**Why it is optimal:** The method is correct by induction along a run. A best choice either picks the last value or does not. If it does, the value before it is not picked, so the rest is worth at most `skip`. If it does not, the rest is worth at most the larger of the two old totals. The recurrence covers both cases.

The running time also matches a lower bound. Every algorithm must read all $n$ elements in the worst case, because an unread element could be a very large value that changes the answer. So $\Omega(n)$ time is needed, and the method uses $O(n)$ expected time.

**Complexity:** Let $n$ be the number of elements and $k$ the number of distinct values.

| Method | Time | Extra space |
|---|---|---|
| Runs found with the count table (`max_points`) | $O(n)$ expected | $O(k)$ |
| Sorted distinct values | $O(n + k \log k)$ expected | $O(k)$ |
| Array indexed by value, with largest value $M$ | $O(n + M)$ | $O(M)$ |

The word "expected" covers the hash table. If hash collisions are a concern, sort the whole list and count equal neighbors, which takes $O(n \log n)$ time in the worst case.

**Variants:**

1. **Report the values:** Sort the distinct values and store `best[k]`, the best score with the `k` smallest values. Then walk back from the end. If `best[k] == best[k - 1]`, the value at position `k - 1` is not needed. Otherwise pick it and jump back to the values that are still allowed with it. This takes $O(n + k \log k)$ expected time and $O(k)$ space.
2. **Wider deletion:** For the current value `v`, let `free` be the number of distinct values that are more than `reach` below `v`. Then `best[k + 1] = max(best[k], best[free] + points[v])`. As `v` grows, `free` only moves forward, so all the pointer moves cost $O(k)$ in total. The cost is the same as in variant 1, for any `reach`.

**Follow-ups:**

1. **Why neighbors conflict:** Picking `v` deletes every `v - 1` and `v + 1`, so a game that scores `v` can never score those values later. It also cannot have scored them earlier, because that pick would have deleted `v`. When two values differ by 2 or more, neither pick deletes the other, so both can be scored in full. In the other direction, any set without neighbors can be played in any order. So games and sets without neighbors have the same best score, and the recurrence searches all of those sets.
2. **Values up to $10^{12}$:** An array indexed by value would need about $10^{12}$ slots, so that approach breaks. A loop from the smallest to the largest value breaks for the same reason. The count table only holds values that occur, so this method is unaffected. In a language with fixed-width integers, the total can reach $10^5 \cdot 10^{12} = 10^{17}$, which fits in a signed 64-bit integer but not in 32 bits.
3. **Zero or negative values:** If you may stop at any time, drop every value that is 0 or less and solve the rest. Picking such a value adds nothing and can only delete other elements. If the game must continue until the list is empty, a negative value must be either picked or deleted by a neighbor. The walk then needs three states for the last value: it is picked, it is already deleted by the value below, or it still needs the value above to be picked. The third state is not allowed at the end of a run.
4. **Numbers arrive one at a time:** Each arrival raises `points[v]` for one value. Keep a segment tree over the value range. Each node stores four best scores, one for each choice of whether its lowest and highest values may be picked. Two children merge by forbidding a pick on both sides of the boundary. A missing value has 0 points, so it does no harm. With the range $1$ to $M$, one arrival updates $O(\log M)$ nodes, and the root gives the answer. Nodes can be created only when needed, which uses $O(k \log M)$ space.
5. **Values on a circle:** If `1` and `M` do not both occur, nothing changes. If both occur, solve the task twice, once without the value `1` and once without the value `M`, and return the larger score. A valid set leaves out at least one of the two, so the two cases cover everything. This needs $M \ge 3$, because for smaller $M$ the circle adds no new pair of neighbors.

**Pitfalls:**

- Do not treat neighbors in the sorted list as neighbors in value. In `[4, 6]` both values can be scored.
- Update `take` and `skip` together. If `take` changes first, the new `skip` reads the wrong number.
- Do not assume that the best set alternates. In `[6, 6, 7, 8, 9, 9]` the best game loses two values in a row.
- Do not pick the largest total first. In `[3, 3, 3, 4, 4, 4, 5, 5]` the value 4 has the most points (12), but 3 and 5 give 19 together.
- Multiply by the count. Copies of the same value do not delete each other.
- Do not allocate an array by the largest value before you ask how large it can be.

**How to say it in the interview:**

1. "I will restate the rule. A pick scores one element and deletes all elements one below and one above it."
2. "After I pick a value once, its other copies are safe, so I should take them all. Each distinct value is worth its value times its count."
3. "Now I need a set of values with no two consecutive integers and the largest sum. That is the house robber problem on values."
4. "I walk each run of consecutive values with two totals, take and skip. A missing value ends the run, so I add the scores of the runs."
5. "This takes linear expected time and space for the distinct values. It does not depend on how large the values are."
6. "I will test repeats, a consecutive run, two separated values, a single value and an empty list."
