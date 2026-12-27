# g005 solution: Range duplicate check with constant-time queries

**Clarifying questions:**

- Are the ranges 0-indexed and inclusive on both ends? This bank assumes yes.
- How many queries arrive, and can the array change between them? The answer decides between a static index and a structure that supports updates.
- What values can appear? Hashing handles any integer, so large or negative values change nothing.
- Can a range be empty or out of bounds? This bank treats a bad range as an error.
- Is the target for updates linear time, or something faster?

**Brute force:**

For each query, put the values of `a[l..r]` into a hash set and stop at the first repeat. One query costs $O(r - l + 1)$ time and space, so $q$ queries cost $O(nq)$ in the worst case. This is Stage 1, and it is the right answer when there is only one query.

For Stage 2, a sliding window of the last `k` values in a set finds any two equal values at most `k` apart in $O(n)$ time.

**Optimal approach:**

The key fact is local. A range `[l, r]` has a duplicate exactly when some index `j` in the range has an earlier copy of its value that is also inside the range.

1. Compute `prev[j]`, the last index before `j` with the same value, or `-1` if there is none. One pass with a hash map from value to last index does this in $O(n)$.
2. The range `[l, r]` is distinct exactly when `prev[j] < l` for every `j` in `[l, r]`. That is the same as $\max_{l \le j \le r} \text{prev}[j] < l$.
3. Indices left of `l` can never break the test, because `prev[j] < j < l` for them. So the range maximum can be replaced by the prefix maximum. Define `reach[r] = max(prev[0..r])`.
4. Each query is now one comparison: the range is distinct exactly when `reach[r] < l`.

The value `reach[r] + 1` has a plain meaning. It is the leftmost start `l` for which `a[l..r]` has no duplicate. The record describes this array as the furthest-left start that keeps the window free of duplicates.

**Why it is optimal:**

Any correct method must read every element at least once, because changing one unread element could create or remove a duplicate. So preprocessing needs $\Omega(n)$ time, and the answer table needs $\Omega(n)$ space in general. A query cannot beat $O(1)$. The method meets all three bounds, so no algorithm can be asymptotically faster on this workload.

**Complexity:**

Preprocessing takes $O(n)$ expected time with a hash map, and $O(n)$ space for `prev` and `reach`. Each query takes $O(1)$ time and no extra space.

**Variants:**

- **Stage 1, one query:** Use the hash set scan. It costs $O(r - l + 1)$ and needs no preprocessing.
- **Stage 2, sliding window:** Keep a set of the last `k` values. Before adding `a[j]`, check whether it is already in the set, and remove `a[j-k]` after adding. This takes $O(n)$ time and $O(\min(n, k))$ space. Two pointers over the array also produce `reach + 1` directly, because the left pointer of the longest distinct window ending at `r` is exactly that value.
- **Stage 3, many reads:** Use `prev` plus the prefix maximum `reach`, as above.
- **Updates with a linear target:** After `a[i] = v`, rebuild `prev` and `reach` in one pass. This costs $O(n)$ per update and keeps every query at $O(1)$, which fits a workload with few writes.

**Follow-ups:**

1. **Inclusive ranges and changing arrays:** Ask both questions before coding. An inclusive, 0-indexed convention gives the test `reach[r] < l`. A half-open range `[l, r)` changes the test to `reach[r-1] < l`. If the array is static, the prefix trick is final. If it changes often, the design must shift to a structure that supports updates.
2. **Cost of one update:** Setting `a[i] = v` changes at most three `prev` entries. The entry `prev[i]` becomes the last index before `i` that holds `v`. The next index after `i` with the old value must now point past `i`, to the previous copy of the old value. The next index after `i` with the new value must now point to `i`. The prefix maximum `reach` can change for every index from `i` to the end, so rebuilding it costs $O(n)$. That is why the simple version stays linear and not constant.
3. **Logarithmic updates:** Keep `prev` in a max segment tree and a sorted set of positions for each value. A query asks whether the range maximum of `prev` on `[l, r]` is less than `l`, in $O(\log n)$. An update fixes the three `prev` entries above, each in $O(\log n)$. The trade is that queries rise from $O(1)$ to $O(\log n)$. The code uses sorted Python lists, so the list insert is linear in the worst case, and a balanced tree per value would make the whole update logarithmic.

**Pitfalls:**

- Using `prev[j] <= l` instead of `prev[j] < l` gives the wrong answer when the earlier copy sits exactly at `l`.
- Forgetting that the prefix maximum is valid only because `prev[j] < j` for every `j`. Saying this out loud shows you know why the shortcut is safe.
- Initializing `prev` with `0` instead of `-1`, which falsely makes index 0 look like a previous copy.
- Off-by-one errors when switching between inclusive and half-open ranges.
- In the update, forgetting the successor of `i` in the old value's list. That index keeps pointing to `i` and causes false duplicates.
- A window of size `k` must remove `a[j-k]` after the check, or the window holds one value too many or too few.
- An empty array or a range with `l > r` should raise an error or be rejected before indexing.

**How to say it in the interview:**

1. Confirm that ranges are inclusive, ask whether the array changes, and repeat the stated targets: $O(n)$ preprocessing and $O(1)$ per query.
2. Give the hash set scan for one query and the sliding window with its $O(n)$ cost, so the baseline is on the table in two minutes.
3. Introduce `prev[j]` and say the range is distinct exactly when every `prev[j]` in the range is less than `l`.
4. Explain why the prefix maximum works, since indices left of `l` always satisfy `prev[j] < l`. Then write the one-comparison query.
5. Walk through `[1, 2, 3, 1, 4]`: `prev` is `[-1, -1, -1, 0, -1]`, `reach` is `[-1, -1, -1, 0, 0]`, so `[0, 3]` fails and `[1, 4]` passes.
6. Close with updates. Name the three `prev` entries that change, state the $O(n)$ rebuild, and offer the segment tree for $O(\log n)$ updates if the interviewer wants more.

**Source note:** The record gave no examples, so every example in this bank was written for it and checked by the tests.
