# g017 solution: Active communication top users and the most-active-user API

## Clarifying questions

- How should users with equal counts be ordered? (I assume the smaller id first.)
- Does a repeated pair count again, and is `B-A` the same as `A-B`?
- What happens with a self pair such as `A-A`? Is it ignored, or does it add one to A?
- What should `mostActiveUser()` return before any registration?
- Can relationships ever be removed? If counts can fall, the cache argument below breaks.
- Roughly how many users and pairs arrive, and how often is top K queried compared with `register`?
- Does the caller need ties in a fixed order, or will any tied user do?

## Brute force

**Base problem:** Count every pair into a hash map and sort at the end. This costs $O(P + U \log U)$ for $P$ pairs and $U$ users, which is already close to optimal.

**API:** Keep a contact set per user. Each `mostActiveUser()` call scans all users for the largest set, so it costs $O(U)$. Each top K query sorts all users, so it costs $O(U \log U)$.

## Optimal approach

**Pair normalization:** Turn every pair into a sorted tuple `(min(a, b), max(a, b))`. Then `A-B` and `B-A` share one key, and one hash set of edges answers "have these two talked before" in expected $O(1)$. Keep this layer separate from the counting layer, because the interviewer probes them separately.

**Base problem:** Run one pass with a hash map from user to count. Skip self pairs when they are ignored, and skip known edges when deduplication is on. Sort the map items by the key `(-count, user)`. For top K offline, use a heap of size K and avoid the full sort.

**API, O(1) most active user:** Cache the current winner. A new edge raises only its two endpoints, and each by exactly one. Every other user keeps its count, and no count ever falls. So the winner after the update is either the old winner or one of the two endpoints. Compare each endpoint with the cached winner by `(count, smaller id)` and replace it when the endpoint wins. A duplicate edge changes nothing, so it skips the check.

**API, top K with changing K:** Keep an array `order` of all users sorted by count descending. Users with the same count form one contiguous block. Store `head[c]`, the first index of block `c`, and `size[c]`. Because a count rises by exactly one, a user at count `c` can swap places with the user at `head[c]`. After the swap the user sits at the boundary between block `c + 1` and block `c`, so it joins block `c + 1` by moving that boundary one step. This is the same trick as the classic "all O(1)" counter structure. Each increment is $O(1)$, and `order[:K]` gives the top K in $O(K)$ when ties may come back in any order. To honor the id tie rule, sort each full block on the way and take a size-limited heap of the last, partial block.

**Balanced-tree alternative:** A balanced ordered index keyed by `(-count, user)` also works. Remove and reinsert a user whenever its count changes, which costs $O(\log U)$. Reading the first K entries costs $O(\log U + K)$, and ties come out in id order for free. Mention this option when the interviewer allows a sorted container, or when counts can also fall.

## Why it is optimal

- Any algorithm must read every pair once, so the base problem needs $\Omega(P)$ time. Counts are integers no larger than $P$, so a bucket sort by count gives $O(P + U)$ when ties may come back in any order. The id tie rule adds a sort inside each bucket, which is where the $U \log U$ term comes from.
- For the API, `register` must at least test edge membership and update two counters, so $O(1)$ expected per call cannot be beaten. `mostActiveUser()` at $O(1)$ is constant by definition.
- Top K must output K items, so $\Omega(K)$ is a lower bound on the read. The block structure meets it when ties may come back in any order.
- Storing distinct edges needs $\Omega(E)$ space, because deduplication must remember which pairs it has seen. In a dense graph $E$ is about $U^2 / 2$, which is why a claim of linear space is wrong once deduplication is required.

## Complexity

| Operation | Time | Space |
| --- | --- | --- |
| `rank_users` | $O(P + U \log U)$ | $O(U)$, plus $O(E)$ with dedupe |
| `top_k_users` (offline) | $O(P + U \log K)$ | $O(U + K)$ |
| `register` | expected $O(1)$ | adds $O(1)$ |
| `most_active_user` | $O(1)$ | none |
| `top_k` with id tie rule | $O(K \log K + B \log K)$, where $B$ is the boundary block size | $O(K + B)$ |
| `top_k_any_order` | $O(K)$ | $O(K)$ |
| Whole tracker | | $O(U + E)$, up to $O(U^2)$ when dense |

## Variants

**Most-active-user API:** The tracker in `solution.py` is `ActivityTracker`. It always counts distinct contacts, as the variant requires. `register` returns `True` only when it creates a new contact.

**Changing K:** `ActivityTracker.top_k(k)` answers any K at query time. A fixed-size heap does not fit this need, because a heap built for one K cannot answer a larger K later without a rebuild. That is why the fixed-size priority queue did not settle the discussion in the reported round.

## Follow-ups

**Self pairs:** Make it a policy flag. When ignored, `A-A` returns early and changes nothing. When allowed, it normalizes to `(A, A)`, enters the edge set once, and raises A's count by one. The code must not increment A twice, so it checks `b != a` before the second increment.

**Deduplicate pairs:** Normalize the pair and test the edge set before any count changes. A duplicate then changes no count and cannot disturb the cached winner.

**Top K offline:** Use `heapq.nsmallest(k, items, key=(-count, user))`, which costs $O(U \log K)$. For K close to U, a full sort is just as good.

**O(1) most active user:** Use the cached winner described above. The argument rests on two facts. Counts only rise, and only the two endpoints change. If the interviewer adds an unregister operation, the cache can lose its winner, and the block structure then supplies the answer from `order[0]` plus a tie check, or the balanced tree supplies it from its first entry.

**Space challenge:** Agree that per-user contact sets, or one global edge set, cost $O(E)$ and can reach $O(U^2)$. The counters, the cache and the index are $O(U)$. If memory is tight and duplicates are known not to happen, drop the edge set and keep $O(U)$. A Bloom filter can also cut the edge memory, but its false positives would silently drop real new contacts, so state that trade-off plainly.

## Pitfalls

- Treating `A-B` and `B-A` as different edges, which double-counts contacts.
- Incrementing A twice for an accepted `A-A` pair.
- Updating counts before the duplicate check, which inflates counts on repeats.
- Forgetting the empty state, which crashes on `max()` of an empty map.
- Comparing only counts in the cache, which gives a winner that depends on arrival order when the rule asks for the smaller id.
- In the block structure, forgetting to delete an empty block, which leaves a stale `head` entry.
- Parsing ids that contain a hyphen. Ask about the format, or accept tuples.
- No reference example in the record looked wrong, so the code follows the record directly.

## How to say it in the interview

1. Restate the problem and ask the tie rule, the self-pair rule, the duplicate rule and the empty-state answer. Write the agreed rules at the top of the doc.
2. Present the base solution: normalize pairs, count with a hash map, sort by `(-count, user)`. Dry-run `A-B, B-C` to get `B, A, C`.
3. For the API, explain the cached winner. Say clearly that counts only rise and only two users change per call, so the winner can only move to an endpoint.
4. Address space honestly. The counters are $O(U)$, but deduplication needs the edge set, which is $O(E)$ and up to $O(U^2)$.
5. For changing K, explain why a fixed heap fails. Offer the count-block array for $O(1)$ updates and $O(K)$ reads, and the balanced tree for $O(\log U)$ updates with ids in order.
6. Close with a dry run that includes a duplicate edge and a self pair, and show that neither one changes the winner.
