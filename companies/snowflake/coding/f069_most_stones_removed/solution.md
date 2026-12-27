# f069 solution: Most stones removed with same row or column

**Clarifying questions:**

- Does the partner have to be on the grid at the moment of the removal? I assume yes.
- Can two stones share a point? I assume no, and I raise `ValueError` for a repeat.
- Does a stone in between block two partners? I assume no.
- How large are the coordinates, and can they be negative? I allow any integer.
- Do you want only the count, or also the order of the moves? The base problem asks for the count.

**Brute force:** Try every legal removal from the current set of stones, recurse, and cache the result for each set. There are up to $2^n$ sets. Each set tests $n$ stones against $n$ others, so the time is $O(2^n n^2)$ and the memory is $O(2^n)$. The test file uses this method as the reference for up to 8 stones.

**Optimal approach:** Treat each stone as a node, and connect two stones when they share a row or a column. The stones then split into connected groups. The key insight is that each group can shrink to exactly one stone, whatever its shape is. So the answer is the number of stones minus the number of groups.

I count the groups with union-find, which is a structure that merges sets and tells whether two items are in the same set.

1. Keep one map from `x` to the first stone seen with that `x`, and one map for `y`.
2. For each new stone, merge it with the first stone of its row and with the first stone of its column. Every earlier stone of that line is already in the set of the first one, so these two merges are enough.
3. Count the merges that join two separate sets. Each one lowers the number of groups by one, so this count equals stones minus groups.

**Why it is optimal:** The count is exact, and the running time is close to a simple lower bound.

- **No sequence can do better:** Look at the last remaining stone of a group. All of its partners were in the same group, and they are gone. It cannot be removed, so each group keeps at least one stone.
- **A sequence reaches the count:** Pick any stone of the group as the survivor and search outward from it. Each other stone is found from a partner that was found earlier. Remove the stones in reverse order of discovery, and that partner is still present each time. A group of $k$ stones loses $k - 1$.
- **Time bound:** Take $n \ge 2$ stones in one row, where the answer is $n - 1$. If an algorithm never reads one of the stones, that stone could be alone on a new row and column, and the answer would be $n - 2$. A correct algorithm must therefore read all stones on this input, which takes $\Omega(n)$ time.

**Complexity:** Union-find with union by size and path halving takes $O(n\,\alpha(n))$ expected time, where $\alpha$ is the inverse Ackermann function and is at most 4 for any practical size. The word "expected" comes from the hash maps. The space is $O(n)$. The graph search in `removal_order` takes expected $O(n)$ time, which matches the lower bound. I still prefer union-find for the count because it also handles arriving stones.

**Variants:**

1. **Show the moves:** `removal_order` searches each group with an explicit stack and returns the discovered stones in reverse. It deletes each row list and column list after the first scan. Each stone is therefore scanned at most twice, and the time is expected $O(n)$.
2. **Stones arrive one by one:** The merge count after each stone is already the answer for that prefix. One arrival can add 0, 1 or 2 to the answer. It adds 2 when the new stone joins two old groups, because it brings one more stone and one fewer group.
3. **Stones have values:** Any stone of a group can be the survivor, so I keep the cheapest one in each group. The answer is the total value minus the sum of the group minimums. The values are nonnegative, so it never hurts to remove every other stone.

**Follow-ups:**

1. **Why the count is exact:** The last stone of a group has no partner, so at least one stone per group stays. The reverse of a search order removes all the others, so exactly one stays.
2. **Large or negative coordinates:** Nothing changes, because the maps are keyed by value and the arrays are sized by the number of stones. A version that uses one array with `y + 10001` as the column index would break. The trick of storing a column as `~y` also breaks with negative input, because `~y` can equal a real `x`.
3. **Fewest stones to add:** The answer is groups minus 1 when there is at least one stone. A new stone lies on one row and one column, so it touches at most two old groups and lowers the group count by at most one. One new stone can also do it. Put it on the row of a stone in group A and on the column of a stone in group B. That point is empty, because a stone there would already connect A and B.
4. **Three dimensions:** Keep one map per coordinate and do three merges per stone. The proof does not use the number of dimensions, so the answer is still stones minus groups. If two equal coordinates were required, the map keys would be the three coordinate pairs.
5. **Outside deletions:** Plain union-find cannot undo an old merge.
   - If all events are known in advance, each stone is alive for one or more time intervals. I put those intervals in a segment tree over time and walk it with a union-find that can roll back.
   - The nodes there are rows and columns, and each stone is an edge. The number of groups is live rows plus live columns minus successful merges. The time is $O(q \log^2 q)$ for $q$ events.
   - If the events arrive live, a simple choice is to recompute after each deletion in $O(n\,\alpha(n))$. A fully dynamic connectivity structure is faster but much longer to write.
6. **Many machines:** Treat each stone as an edge between a row node and a column node.
   - Each machine runs union-find on its own stones and sends only a spanning forest, which has fewer edges than its number of distinct rows plus columns. The forests are merged in a tree of machines.
   - This works when the distinct rows and columns fit in the memory of one machine. Otherwise I would run an iterative connected-components job that passes the smallest label along edges until nothing changes.

**Pitfalls:**

- Removing any legal stone without a plan can strand stones. In the chain (0,0), (0,1), (1,1), removing the middle stone first leaves two stones with no partner.
- A row number and a column number must not share one key space. Stones (1,2) and (2,1) are not partners.
- Comparing all pairs of stones is correct but takes $O(n^2)$ time. It is fine for 1000 stones and too slow for 100,000.
- A recursive search can pass Python's default recursion limit of 1000 on a long chain. Both methods here are iterative.
- If you count groups with `find`, count the roots after all merges. A root that was saved earlier may be stale.

**How to say it in the interview:**

1. "I will restate the rule. A stone can go only while another remaining stone shares its row or column, and I want the largest number of removals."
2. "I connect stones that share a line. A removal depends only on partners, so each connected group is a separate problem."
3. "The last stone of a group has no partner, so one stone per group must stay. If I remove stones in the reverse of a search order, only one stays. The answer is stones minus groups."
4. "I count groups with union-find. I link each stone to the first stone in its row and the first stone in its column, and I count the merges that succeed."
5. "This takes near-linear time and linear space. The coordinates are only map keys, so their size does not matter."
6. "I will test the ring of six stones, two stones such as (1,2) and (2,1) that share no line, a single stone, and one late stone that joins two groups."

**Source note:** The public form of this problem has a known answer, and the source shows only a title. The interviewer may have changed a rule, so confirm the rule before coding.
