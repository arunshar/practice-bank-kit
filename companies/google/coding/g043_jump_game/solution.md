# g043: Jump Game, solution notes

**Clarifying questions:**

- Which version do you want: a yes or no answer, or the fewest jumps? The report did not say, so ask this first.
- Is a value the exact jump length or the largest allowed length? In the base problem it is the largest, so any shorter jump is also allowed.
- Can the array be empty, and is a single element already at the goal? I will treat one element as `True` with zero jumps.
- Are all values non-negative? Negative values would allow backward moves and change the problem into a graph search.
- For the minimum version, is the goal always reachable, or should I return -1?

**Brute force:**

Treat each index as a graph node with an edge from `i` to every index in `i+1 .. i+nums[i]`. A DFS or BFS from index 0 answers both versions. A jump cannot usefully pass the end of the array, so index `i` has at most `min(nums[i], n-1-i)` useful edges. The worst case is therefore $O(n \cdot \min(n, \max(nums)))$ time, which is about $5 \times 10^7$ edges at the given limits. A bottom-up DP with `good[i] = any(good[j] for j in i+1..i+nums[i])` has the same cost and $O(n)$ space.

**Optimal approach:**

Keep one number, `farthest`, the largest index you can reach using indices seen so far. Scan left to right. At index `i`, if `i > farthest`, nothing before `i` can reach it, so return `False`. Otherwise update `farthest = max(farthest, i + nums[i])`. If `farthest` reaches the last index, return `True`.

The key insight is that the reachable indices always form a prefix `0 .. farthest`. If you can reach index `k`, you can reach every index before it, because the jump that passes over them could have stopped earlier. So one number describes the whole reachable set.

A second form walks from the right. Keep a `goal`, starting at the last index. Index `i` becomes the new goal when `i + nums[i] >= goal`. The answer is `True` when the goal moves all the way to 0.

**Why it is optimal:**

Any correct algorithm must read every value in the worst case. If it skips index `i`, an adversary can set `nums[i]` to 0 or to a large number and flip the answer, as in `[1,1,...,1,?,0,...]`. So $\Omega(n)$ time is a lower bound, and the greedy scan meets it with $O(1)$ extra space.

The greedy is correct by induction on the prefix claim. Before index `i`, `farthest` equals the largest index reachable through indices `0 .. i-1`. If `i <= farthest`, index `i` is reachable and its jump extends the prefix to `i + nums[i]`. If `i > farthest`, no reachable index jumps to `i` or beyond, so the goal is cut off.

**Complexity:**

The base greedy runs in $O(n)$ time and $O(1)$ extra space. The minimum-jumps variant also runs in $O(n)$ time and $O(1)$ space.

**Variants:**

- **V1, minimum jumps:** Run BFS by levels without a queue. The window `[start, end]` holds every index reachable in exactly `jumps` jumps. While scanning that window, track `farthest`. When `i` reaches `end`, increase `jumps` and set `end = farthest`. If `farthest` did not move past `end`, the goal is unreachable, so return -1. This is $O(n)$ time and $O(1)$ space. For `[2,3,1,1,4]` the levels are `{0}`, `{1,2}`, `{3,4}`, so the answer is 2.
- **V2, both directions to a zero:** Each index has at most two outgoing edges, so a plain BFS or DFS from the start visits each index once. This takes $O(n)$ time and $O(n)$ space. The greedy prefix trick fails here, because backward moves break the prefix property.
- **V3, teleport between equal values:** Build a map from value to list of indices, then BFS from index 0. After you expand one index of a value group, delete that group from the map. Without the delete, an array of identical values costs $O(n^2)$. With it, each index enters the queue once and each group is scanned once, so the total is $O(n)$ time and $O(n)$ space.
- **V4, binary string with a jump window:** Index `j` is reachable when `s[j] == '0'` and some reachable index lies in `[j - maxJump, j - minJump]`. Keep a running count of reachable indices in that window. Add `reach[j - minJump]` as it enters and subtract `reach[j - maxJump - 1]` as it leaves. This gives $O(n)$ time and $O(n)$ space. A prefix-sum array over `reach` works the same way.

**Follow-ups:**

1. **One pass with O(1) space:** The forward greedy already does this. Mention the early exit once `farthest >= n - 1`, which helps on arrays with a big early value.
2. **Proof of the greedy:** Use the prefix claim above. The reachable set is always `0 .. farthest`, and each new reachable index can only extend that prefix. An exchange argument also works for V1: among all indices in the current level, the one with the largest `i + nums[i]` gives a next level that contains every other choice's next level.
3. **Return one shortest path:** First confirm reachability. For each target `j`, record `parent[j]` as the smallest index `i` with `i + nums[i] >= j`. A single moving pointer finds all parents in $O(n)$, because the smallest covering index never moves left as `j` grows. Jump counts never decrease with the index, so the smallest parent also has the smallest count. Follow parents from the last index back to 0, then reverse. For `[2,3,1,1,4]` this gives `[0,1,4]`. The code is `min_jumps_path`.
4. **Streaming input:** Keep `farthest` and a "broken" flag. When value `i` arrives, if `i > farthest` the newest index and every later one are unreachable for good. Otherwise extend `farthest`. Each push costs $O(1)$. The class `StreamingJump` implements this.
5. **Weighted jumps:** With non-negative costs on edges, the problem becomes a shortest path on a DAG, because every edge moves forward. A DP in index order computes `cost[j] = min(cost[i] + w(i, j))`. That costs $O(\sum nums[i])$ in general. If the cost is a fixed price per landing index, keep a min-heap of `(cost[i], i)` and lazily drop any `i` with `i + nums[i] < j`, which gives $O(n \log n)$. The indices that cover `j` do not form a contiguous window when the jump limits differ, so the sliding-window minimum deque gives $O(n)$ only when every index has the same jump limit `k`.

**Pitfalls:**

- A single element array must return `True` and 0 jumps. Some V1 loops return 1 by mistake.
- In V1, loop only to `n - 2`. If you also process the last index, you can count one extra jump when `end` lands exactly on it.
- In V1 without a reachability guarantee, check for `farthest <= end` at a level boundary, or the loop silently returns a wrong count.
- A zero in the middle is only a trap when no earlier jump passes over it. `[2,0,0]` is `True` and `[1,0,0]` is `False`.
- Large values such as $10^5$ overflow nothing in Python, but in C++ or Java `i + nums[i]` still fits in a 32-bit int at these limits.
- In V3, forgetting to delete the value group turns the BFS into $O(n^2)$ time on repeated values.
- In V4, the window bounds are easy to get off by one. Add the index `j - minJump` and remove `j - maxJump - 1`.
- The brute-force DFS can hit Python's recursion limit at $n = 10^4$.

**How to say it in the interview:**

1. "First I will confirm the version. Do you want reachability or the minimum number of jumps, and is a single element already at the goal?"
2. "The direct way is a graph search over jump edges. It is correct but quadratic in the worst case, with about $5 \times 10^7$ edges at $n = 10^4$."
3. "The key fact is that the reachable indices form a prefix. If I can reach index `k`, I can reach every index before it, so one number `farthest` describes everything."
4. "I scan once. If my index passes `farthest`, I am cut off and return false. Otherwise I extend `farthest`, and I return true once it covers the last index. That is $O(n)$ time and $O(1)$ space, and $\Omega(n)$ is a lower bound because every value can change the answer."
5. "For the minimum-jumps version, I run BFS by levels with two pointers. Each level is a window, and the farthest jump from that window sets the next level's end."
6. "I would test a single element, a zero that is jumped over, a zero that blocks, and one very large first value."

**Source note:** The record gives two examples, and both match the code. The record's open point is that the interviewer may have asked a different Jump Game version. The bank covers V0 through V4 for that reason.
