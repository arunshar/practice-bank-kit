# s005: solution

**Clarifying questions:**

- What happens when several values tie at the cutoff in form 1? I keep exactly `k` values, and the earlier copies stay. The other rule keeps every tie, so the result may be longer than `k`.
- What does `is_open` do in form 2? It can remove closed stores, it can break ties, or it can be a field that nobody uses. I remove closed stores by default.
- What order should form 3 return, and do duplicates count separately? I return largest first, and equal values take separate places.
- What is the valid range of `k`? I accept 0 and values larger than the list, and I reject negative numbers.
- What happens when two stores tie on score and distance? I keep their input order.
- May I change the input list? I assume that I may not.

**Brute force:** Sort everything and take the first `k`. This costs $O(n \log n)$ time and $O(n)$ space. Form 1 sorts the positions by value, takes `k` of them, and sorts those positions again. This answer is correct and short, so say it first and then improve it.

**Optimal approach:** All three forms share one step, which is to find the `k` best items. A min-heap of size `k` does this in one pass.

1. Give each item a key in which a larger key means a better item.
2. Fill a min-heap with the first `k` keys. Its root is the weakest item that we kept.
3. Compare each later key with the root. Replace the root when the new key is larger, and skip the item otherwise.
4. Put the `k` survivors in the order that the form asks for.

The key insight is that a new item only has to beat the weakest item that we kept. If it does not, then `k` better items are already in the heap, so we can drop it for good.

The forms differ only in the key and in the last step.

| Form | Key | Last step |
|---|---|---|
| Keep in order | `(value, -index)` | sort the kept positions |
| Rank stores | `(score, -distance, flag, -index)` | sort the keys from high to low |
| Return the largest | `value` | sort the values from high to low |

The negative signs turn "smaller is better" into "larger is better". The term `-index` settles every tie in favor of the earlier item. In the store key, the flag is `is_open` under `"tiebreak"` and a constant under the other rules.

On `[4, 7, 4, 9, 4]` with `k = 3`, the heap first holds positions 0, 1 and 2. The value 9 beats the root, which is the later 4 at position 2. The last 4 loses to the 4 at position 0. Positions 0, 1 and 3 remain, so the result is `[4, 7, 9]`.

In real code, `heapq.nlargest(k, stores, key=lambda s: (s.score, -s.distance))` ranks the stores in one line. It keeps the input order on full ties, because it matches a stable sort in descending order. Offer it, and be ready to write the heap by hand.

**Why it is optimal:** The heap is a good interview answer, but it is not the fastest method in theory.

- Take $1 \le k < n$. A correct method must read all `n` values, because an unread value could be larger than all others. This gives $\Omega(n)$ for every form.
- Form 1 needs no sorted output. Variant 3 solves it in expected $O(n)$ time, so it matches this bound.
- Forms 2 and 3 return ordered items. There are $k!$ possible orders, so a method that only compares items needs at least $\log_2(k!)$ comparisons on some input, which is $\Omega(k \log k)$. The bound is therefore $\Omega(n + k \log k)$, and variant 4 reaches it in expected time.
- The heap can lose a factor of up to $\log k$ to these bounds. In return it has a guaranteed worst case, uses $O(k)$ space and reads the input once.

**Complexity:** Let $m = \min(k, n)$, and read $\log m$ as at least 1. Each item costs at most one heap operation, so the scan takes $O(n \log m)$. The last sort takes $O(m \log m)$, which is no larger. The extra space is $O(m)$ for all three forms.

**Variants:**

1. **Keep every tie at the cutoff:** Find the k-th largest value with quickselect on a copy. Then sweep the list and keep each value that is at least this threshold. The time is $O(n)$ expected and the space is $O(n)$. This is the version that surprises people, because all `n` values can survive when they are equal.
2. **Different values only:** Keep a set next to the heap with the same members, and skip a value that is already there. A value that was pushed out cannot come back, because the root never gets smaller. The expected time is $O(n \log m)$ and the space is $O(m)$.
3. **Keep in order, tighter time:** Find the threshold with quickselect on a copy. Count how many of the `k` largest values equal the threshold, and call this number the quota. Sweep the original list, keep every value above the threshold, and keep values equal to it until the quota is used up. The time is $O(n)$ expected and the space is $O(n)$. Unlucky pivots make the worst case $O(n^2)$.
4. **Return the largest, tighter time:** Keep a buffer of at most $2k$ values. When it is full, use quickselect to move the `k` largest to the front, and delete the rest. One cut takes $O(k)$ expected time and removes `k` values, so at most about $n/k$ cuts happen. The total is $O(n + k \log k)$ expected time and $O(k)$ space. The worst case is $O(nk)$.

**Follow-ups:**

1. **Heap or quickselect with a sweep:**
   - I choose the heap when `k` is small, when the data is a stream, when memory is tight, or when I need a guaranteed worst case. It needs one pass and $O(k)$ space. On random input most values cost one comparison, so it is fast in practice.
   - I choose quickselect when the data is in memory and `k` is a large share of `n`. Its expected time is $O(n)$ and does not depend on `k`. It needs a copy or permission to reorder the input, and it needs a second pass for the sweep. A random pivot makes the slow case unlikely. A three-way partition is also needed, because many equal values would otherwise make it slow.
2. **Stream with unknown n:** The heap works for all three forms, because it reads one item at a time and never needs `n`. For form 1, I store the value with its position, so I do not have to read the stream again. The rule that keeps every tie needs more memory, because the number of ties has no limit.
3. **Changing the ranking order:** I pass a key function, so the heap code stays the same and only the key changes. Every key must follow one direction, such as larger is better. A text field that sorts from A to Z cannot be negated, so I would write a small class with its own `__lt__` for that case.
4. **Many machines:** Each machine sends its own best `k` stores, and one coordinator picks the best `k` of those. A store outside its local best `k` has `k` better stores on its own machine, so the global answer does not need it. With $q$ machines, at most $qk$ stores move. Ties need a rule that all machines share, such as a store id, because an input position means nothing across machines.
5. **First test cases:** I would test a tie at the cutoff, `k` equal to 0, `k` larger than the list, all values equal, and negative values. For stores I would add two stores with equal scores, a closed store with the best score, and fewer than `k` open stores.

**Pitfalls:**

- A sweep that keeps every value at or above the threshold can return more than `k` values. Agree on the tie rule first, and use a quota when the result must hold exactly `k`.
- A sweep that keeps the first `k` values at or above the threshold is also wrong. On `[4, 7, 4, 9, 4]` with `k = 3` it returns `[4, 7, 4]` and loses the 9.
- Reading the root when `k` is 0 fails on an empty heap, so handle that case first.
- Filtering closed stores after picking the best `k` can return too few stores. Filter before the selection.
- Sorting by `(score, distance)` with `reverse=True` puts the farther store first on a tie. Negate the distance.
- The heap list is not in sorted order. Sort it before you return it.
- `itertools.islice` raises `ValueError` when its stop is above `sys.maxsize`. The code limits `k` to the list length first.
- Python slices hide a negative `k`. For example, `ordered[:-1]` returns almost everything, so check `k` first.
- A NaN score makes every ordering comparison false, and the ranking then depends on the input order. The code rejects it.

**How to say it in the interview:**

1. "Before I code, I want to settle two rules. What happens when values tie at the cutoff, and does the open flag filter stores or only break ties?"
2. "The simple answer sorts everything in $O(n \log n)$. I only need the best `k`, so I can do better."
3. "I keep a min-heap of size `k`. A new item matters only if it beats the weakest one that I kept."
4. "For stores the key is score and then negative distance. For the keep-in-order form I store the position too, and I sort the kept positions at the end."
5. "I will test a tie at the cutoff, `k` equal to 0, `k` larger than the list, and a closed store with the best score."
6. "The time is $O(n \log k)$ and the space is $O(k)$. If `k` is close to `n` and the data is in memory, quickselect with a sweep gives $O(n)$ expected time."
