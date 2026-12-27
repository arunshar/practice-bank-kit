# a109 solution: Largest string from elements that unlock over time

The source names a max-heap of (value, index) pairs, a left-to-right admission step and a time of $O((n + m) \log n)$. The proofs below are the bank's own.

**Clarifying questions:**

- Is the result a list of integers or a string of characters?
- Can I pick the same position twice?
- Does a used position still unlock its right neighbor?
- Does the pick come before the update, and do all changes in one update happen together?
- What should I return when `m` is larger than the number of positions that can ever open?
- How large are `n`, `m` and the values?

**Brute force:** Follow the statement literally. Scan all $n$ positions for the largest unused value with a `1`, append it, and then scan again to update the state. Each of the $m$ steps costs $O(n)$, so the total is $O(nm)$ time and $O(n)$ space. Trying every order of picks is exponential and serves only as a test oracle.

**Optimal approach:** The key insight is that the unlock times do not depend on the picks. Every `1` spreads right by one position per update, whatever you choose. So position $i$ opens after exactly $w_i = i - p$ updates, where $p$ is the nearest `1` at or to the left of $i$ in the original state. If there is no such `1`, the position never opens.

1. Scan once from left to right, remember the last `1`, and place each position in a bucket by its wait $w_i$. Skip waits of $m$ or more, because the last pick sees only $m - 1$ updates.
2. For step $t = 0, \dots, m-1$, push bucket $t$ into a max-heap.
3. Pop the largest value and append it.

**Why it is optimal:**

- **The process does not stall:** Let $R$ be the number of positions from the first `1` to the end. If some of these positions are still locked, one of them has an open left neighbor, so each update opens at least one more. After $t$ updates at least $\min(R, t+1)$ positions are open and only $t$ are used. An unused open position therefore exists at every step $t < R$, whichever picks came before.
- **The greedy result is the largest:** Take any other valid result and look at the first step where it differs from the greedy result. Both runs have used the same multiset of values so far, and the set of open positions is the same. Both runs therefore choose from the same multiset of available values. The greedy run took the largest one, so the other result has a smaller value there and is smaller.
- **The time bound is tight for comparisons:** With an all-`1` state and $m = n$, the output is the input sorted in descending order. Any algorithm that learns the order only by comparing values needs $\Omega(n \log n)$ comparisons in the worst case. A small set of values avoids this bound (see follow-up 4).

**Complexity:** The scan takes $O(n)$ time. At most $n$ pushes and $m \le n$ pops cost $O(\log n)$ each, so the total is $O(n \log n)$ time and $O(n)$ space. This treats one integer comparison as constant time. The source's $O((n + m) \log n)$ is the same bound here, because $m \le n$.

**Variants:**

- **V1, positions:** Store the pair (negated value, position) in the heap. The smaller position then wins among equal values that are available at that step.
- **V2, characters:** Use the code point of each character as its value. The rest does not change.
- **V3, reuse allowed:** Nothing leaves the available set, so each pick is the largest value opened so far. Keep the best value per wait and take a running maximum. No position opens after $n - 1$ updates, so the last maximum repeats when $m > n$. The time is $O(n + m)$ and the heap is not needed.
- **V4, only the picked element unlocks:** The unlock times now depend on the picks, so the base argument fails. Each `1` starts a chain that ends before the next `1`, and a chain can be used only from its front. The task becomes a merge of several lists into the largest list.
  - **Rule:** Pick from the chain whose whole remaining list is lexicographically largest. Comparing only the front values is wrong. For `values = [1, 2, 1, 9]` and `state = "1010"`, both fronts are `1`, but the second one opens `9`, so the answer is `[1, 9, 1, 2]`.
  - **Length:** Every partial merge can be extended to a full one, so the best result of length $m$ is the first $m$ values of the best full merge.
  - **Evidence:** This is the standard rule for the largest merge of two sequences. I did not write a proof for more than two chains here. The tests compare it with every pick order on small random cases, including cases with many chains over two values.
  - **Cost:** The remaining chains hold at most $n$ values, so each pick costs $O(n)$ and the total is $O(nm)$ time. That is too slow when $n$ and $m$ are both near 200,000. A suffix array of the chains, joined with separators that sort below every value, gives each remaining chain a rank. A heap ordered by rank then lowers the time to $O(n \log n)$. I did not code that version.

**Follow-ups:**

1. **Larger `m` than the initial count of `1`, and can it run out?** `m` may exceed the initial count, because updates open more positions. Unlocking keeps up whenever $m \le R$, since at least $\min(R, t+1)$ positions are open at step $t$. If $m > R$, no run can reach length $m$, so the code raises `ValueError`.
2. **Never picking a position twice:** Each position is pushed once and a pop removes it, so it cannot return. The source suggests a `used` array with lazy deletion. That is needed only if picked entries stay in the heap, and here they do not.
3. **Proof that the result is the largest:** The open set at step $t$ is the same for every run, because picks do not affect unlocking. The first difference from the greedy result must therefore be a smaller value. Ties do not matter, because equal values leave the same multiset behind.
4. **Small set of values:** Replace the heap with one counter per distinct value. With $\sigma$ distinct values, each pick scans the counters from the largest down. After sorting the distinct values once, the time is $O(n + m\sigma)$ plus the cost of that sort.
5. **Update before pick:** The first pick then sees one update already applied. Step $t$ uses the buckets $0, \dots, t + 1$, so push bucket 1 together with bucket 0 at the start. The last pick now sees $m$ updates, so the scan must also keep the positions with wait $m$. The base code drops them.
6. **Smallest result:** Push the values themselves into a min-heap. The same argument works with the order reversed, because the open set still does not depend on the picks.
7. **Unlock up to $d$ positions per update:** A position at distance $w$ from its nearest `1` on the left opens after $\lceil w / d \rceil$ updates. Bucket by that value and keep the rest.
8. **Step-by-step admission:** Keep a frontier, which is the list of positions that opened in the last step. It starts as all the original `1` positions. In each step, position $p + 1$ joins the next frontier when $p$ is in the current one and `state[p + 1]` is `0` in the original string. Each position enters a frontier at most once, so all the steps together cost $O(n + m)$ besides the heap.

**Pitfalls:**

- A single pointer that admits one index per step is wrong when the state has several runs. One update can open a position in every run at once. Example 2 shows this.
- An in-place left-to-right update lets one `1` open the whole run in a single step. Compute waits from the original state, or update from right to left.
- A used position must keep its `1`. Setting it to `0` changes the unlock rule.
- Zeros before the first `1` never open. A missing "last one" value of `-1` must not be used as a real position.
- The last pick sees $m - 1$ updates, so a position with wait $m$ is too late.
- The values are compared as integers. Comparing them as text puts `9` above `10`.
- Python's `heapq` is a min-heap. Negate the value.

**How to say it in the interview:**

1. "I first want to confirm that each position is used once, and that the pick happens before a simultaneous update."
2. "The direct simulation costs $O(nm)$, because it rescans the state at every step."
3. "The unlock schedule does not depend on my picks. Each position opens after a wait equal to its distance from the nearest `1` on its left."
4. "So I bucket positions by wait, push one bucket per step into a max-heap, and pop the largest."
5. "This is correct because every run sees the same open set, so the first difference from the greedy result is a smaller value."
6. "The cost is $O(n \log n)$ time and $O(n)$ space. I will trace `[10, 5, 7, 6]` with `0101` and then test `m = 0` and an `m` that is too large."

**Practice drill from the source:** Draw the state after each step for a few short inputs. Then write the heap part from memory, and check the sign of the value that you push.

The source suggests LeetCode 1942 as warm-up practice for the pattern of admitting entries into a heap over time.
