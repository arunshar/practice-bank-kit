# u057: Follow graph with historical snapshots, solution

**Clarifying questions:**

- Can I query the version that is still open? The example does this with version 1, so the answer must be yes.
- What should an unknown `snapId` do? I raise an error, because a silent false would hide a caller's bug.
- Do snapshot ids start at 0 and grow by 1? The source says so, and the ids can then serve as version numbers.
- What happens when someone follows twice, or unfollows a user they do not follow? I treat both as calls without effect.
- Which calls are most frequent? The answer decides whether I spend memory to make reads faster.

**Brute force:** Keep the current edges in a set and copy the whole set in `createSnapshot`. Edits and `isFollowing` cost expected $O(1)$. A snapshot costs $O(E)$ time and memory for $E$ current edges. With 20,000 edges and 20,000 snapshots, the copies hold 400 million entries, even if nothing changed between them. The random tests use this version as their reference.

**Optimal approach:** Store what changed, and never copy the graph. Keep a counter for the open version. For each edge, keep the versions in which its state changed, in increasing order. The state in version `snapId` is the state after the latest change at or before `snapId`, and binary search finds that change.

This is Snapshot Array (LeetCode 1146) with one history per edge in place of one per array index. Databases call the idea multi-version concurrency control (MVCC).

The usual record is a pair `(version, following)`. One more observation removes the boolean. An edge starts absent, and each stored change flips its state. The state is therefore "following" exactly when the number of flips so far is odd.

1. `follow` and `unfollow` compare the wanted state with the present state, which is the parity of the list length. If they agree, nothing happens.
2. If they differ and the last flip belongs to an older version, append the open version.
3. If they differ and the last flip belongs to the open version, remove that flip. Two flips in one version cancel each other. The parity would stay correct without this step, but repeated edits would then fill memory.
4. `createSnapshot` returns the counter and adds 1 to it.
5. `isFollowing` counts the flips with version at most `snapId` through `bisect_right`, and returns whether the count is odd.

Here is a trace of example 2. The edge (1, 2) flips in versions 0, 1 and 3, so its list is `[0, 1, 3]`. For version 2, two flips are at or before it, so the answer is false. For version 4, three flips are at or before it, so the answer is true.

**Why it is optimal:** The memory argument is about what must be remembered. The answers over all versions show exactly where each edge flips. Two histories with different flips therefore give different answers to some query, so an exact structure must tell them apart. The lists store each such flip once and store nothing else about an edge.

For the read, suppose the search may only compare `snapId` with stored versions through yes-or-no comparisons. An edge with $k$ flips, the first of them after version 0, has $k + 1$ ranges of versions, and neighbouring ranges have opposite answers. Each path of comparisons ends with one contiguous block of ranges. If a block held two ranges, the answer would be wrong for one of them. There are therefore at least $k + 1$ endings, and the worst case needs at least $\log_2(k + 1)$ comparisons. Binary search meets this bound up to a constant. A structure that does more than compare can be faster, as follow-up 2 shows.

**Complexity:** Let $k$ be the number of flips of the queried edge and let $F$ be the number of flips over all edges.

| Call | Time | Note |
|---|---|---|
| `follow`, `unfollow` | expected amortized $O(1)$ | the hash lookup is expected, and the append is amortized |
| `createSnapshot` | $O(1)$ | it does not depend on the graph |
| `isFollowing` | expected $O(\log k)$ | $O(1)$ when the edge never flipped |

Memory is $O(F)$. $F$ is at most the number of edits.

**Variants:**

- **Lists at a version:** `SocialNetworkWithLists` keeps two indexes, from a user to the followees and to the followers whose edge has a history. A list query checks each neighbour in the index with the base search and sorts the survivors. Let $d$ be the number of indexed neighbours, $k$ the largest flip count among them, and $r$ the size of the result. The query costs expected $O(d \log k + r \log r)$. The weak point is that $d$ counts everyone with a stored history, so it can be much larger than $r$.
- **Forgetting old versions:** `SocialNetworkWithRetention` shortens every list. Let `seen` be the number of flips at or before `snapId`. If `seen` is even, the edge is absent there and all `seen` flips can go. If `seen` is odd, the last of them must stay, because it says that the edge is present. Both cases remove an even number of flips, so the parity rule still works. One call costs $O(E' + F)$ for $E'$ stored edges, which is $O(F)$ because each stored edge has a flip. A service would do this in the background, or trim an edge when it is next edited.

**Follow-ups:**

1. **Snapshots without edits:** Each one costs $O(1)$ time and adds no stored data, because only the counter moves. This is the main gain over copying.
2. **Reads dominate:** I would first answer queries for the open version from the parity of the list length, which needs no search. For old versions, one bit per version and edge gives an $O(1)$ lookup, but it costs one bit for every version since the edge first appeared. That is worthwhile only for edges that flip often. A cache for popular pairs is safe for saved versions, because a saved version never changes. Entries for the open version must not be cached that way. Dropping versions must also clear the cache.
3. **Many threads:** The simple answer is one lock around every method. The hard part is that an edit must read the version number and write its flip as one step. Otherwise a snapshot could be saved between the two, and the flip would then change a saved version. To allow parallel edits, use a read-write lock with an unusual assignment. Edits take the shared side plus a lock for their own edge shard, and `createSnapshot` takes the exclusive side for a moment. A query takes the lock of its shard, because an edit may be changing the same list.
4. **Many machines:** Partition by follower id, so one machine owns all the outgoing edges of a user. Store rows of the form (follower, followee, version, state), sorted by that key. A query then reads the last row at or before the version. A follower list needs a second copy that is partitioned by followee, and that copy can lag behind. The snapshot is the difficult part, because all partitions must agree on which edits belong to it. One option is a single ordered log with a snapshot marker in it. Every partition applies the log in order, so they all cut at the same place. If one log is too slow, a marker per partition is cheaper, but edits near the marker may then fall on different sides in different partitions. I would ask whether the product accepts that.
5. **An account with tens of millions of followers:** Checking every past follower on each request is too slow. I would save the full follower list at some versions as checkpoints and keep an ordered change log between them. A request loads the nearest checkpoint at or before the version and applies the changes after it. The result should be paged by follower id, and both the checkpoint and the log should be split into the same id ranges. A page then reads only its own range.

**Pitfalls:**

- Use the count of flips at or before `snapId`. With `bisect_left`, a flip made in `snapId` itself is missed, and the first query of the source example fails.
- Do not append twice in one version. With `(version, following)` pairs, a list with `(1, true)` and `(1, false)` wastes memory, and a search that lands on the first of the two is wrong.
- Do not reject the open version. The source example queries it.
- Do not create an empty record when a query or an `unfollow` names an unknown edge. A `defaultdict` does this silently, and memory then grows with reads.
- A Python list accepts index -1, so a negative `snapId` needs an explicit check in any version that indexes by it.
- An edge has a direction. The key (1, 2) differs from the key (2, 1).

**How to say it in the interview:**

1. "I want to confirm that the open version can be queried, that ids start at 0, and what an unknown id should do."
2. "Copying the graph makes a snapshot cost as much as the whole graph, even when nothing changed. I will store changes per edge."
3. "Each edge has a sorted list of the versions where it flipped. A snapshot only increases a counter, and a query is a binary search."
4. "Two flips in one version cancel, so I remove the last entry when it belongs to the open version."
5. I write the four methods and trace the given example. Then I test an edge that is followed, removed and followed again, with several edits in one version.
6. "Edits and snapshots take constant time, a query takes the logarithm of that edge's changes, and memory grows with real changes only. Next I could add follower lists, retention of old versions, or locking."
