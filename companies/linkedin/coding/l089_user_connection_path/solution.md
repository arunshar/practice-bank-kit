# l089 solution: shortest chain between two users

The source gave only a title, so the interface below is a practice assumption.

**Clarifying questions:**

- Is friendship mutual, or can a link go one way?
- Should I return the chain of users or only the number of links?
- Does the graph fit in memory, or do I fetch one friend list at a time?
- Is there a largest degree the product cares about, such as 3rd degree?
- Can I return any shortest chain when several exist?
- What should happen for the same user twice, or for a user with no friends?

**Brute force:** Try every chain without repeated users and keep the shortest one that ends at the target. The number of such chains can grow factorially with the number of users $V$. A better first answer is a breadth-first search (BFS) from the first user, which visits users in order of their distance. It records for each user who discovered that user, and it walks those records back from the target. It takes $O(V + E)$ time and space for $E$ friendships.

**Optimal approach:** Run the BFS from both users at once.

1. Keep one record of discovered users for each side, with the user who discovered each one.
2. Expand the side whose current level is smaller, and take turns on a tie. Finish it as one whole level.
3. Stop as soon as a friend on one side is already discovered by the other side.
4. Join the two half chains at that link.
5. When either side has no new users, the two users are not connected.

The key insight is that two small searches usually touch far fewer users than one large search. Suppose each user has about $b$ new friends per step and the answer has $d$ links. One search touches about $b^d$ users. Two searches touch about $2 b^{d/2}$. This is an estimate for a graph that branches evenly, and it is not a guarantee.

**Why it is optimal:**

- **The first meeting is shortest:** Say side A has all users within $p$ links and side B has all users within $q$ links, with no user in common. Then the distance is more than $p + q$, because a chain of at most $p + q$ links has a user inside both sets. Now A expands and finds a friend that B already has. That gives a chain of at most $p + 1 + q$ links, which matches the lower limit. So the search can return at once.
- **The list input needs a full read:** Suppose the two users are not direct friends and an algorithm skips one pair. An adversary can change that pair into a link between the two users, and the answer changes. So the algorithm must read all $E$ pairs, and the base function is optimal in the worst case.
- **The lookup input has no such floor:** The search fetches only what it needs, and no user twice.

**Complexity:**

| Function | Time | Space |
|---|---|---|
| `connection_path`, `degrees_of_separation` | $O(V + E)$ | $O(V + E)$ |
| `connection_path_by_lookup` | $O(V' + E')$ worst case | $O(V' + E')$ |
| `all_connection_paths` | $O(V + E \log V + P \cdot L)$ | $O(V + E + P \cdot L)$ |

Here $V'$ and $E'$ are the users discovered and the friend entries read. $P$ is the number of shortest chains and $L$ is their length. $P$ can grow exponentially with $V$. The times treat one operation on a user name as constant.

**Variants:**

1. **Degrees of separation:** It is the chain length minus one, and the empty chain gives -1 without a special case. A version that returns only the number could store distances in place of the discovery records.
2. **Friend lists on request:** The same two-sided search calls `get_friends` once per expanded user. Before each new level, any chain not yet found has at least $p + q + 1$ links. So the search stops when $p + q$ reaches `max_links`.
3. **Every shortest chain:** Compute each user's distance to the target with one BFS. Then walk from the start and only step to friends that are one link closer. The walk uses its own stack, so a long chain cannot hit Python's recursion limit.

**Follow-ups:**

1. **Too large to scan per query:** Store friend lists by user ID in a key-value store and search from both ends. Ask whether the product can stop at 3rd degree. In that case, intersect the friend list of one user with the friend lists around the other user. Cache the second-degree sets of active users, and accept that they are slightly stale.
2. **Many machines:** Partition friend lists by user ID. Send each level as one batched request per partition and run the requests in parallel. The level is the unit of waiting, so fewer levels and smaller frontiers matter most. Check for a meeting where the replies are merged.
3. **Users with millions of connections:** Expanding the smaller side delays them. Comparing the total friend counts of the two frontiers is a better rule than comparing user counts. When such a user must be crossed, test membership in the large friend list and do not copy it. Cutting the list short would break the shortest guarantee, so say that it is an approximation.
4. **Concurrent changes:** A search can read one friend list before a change and another after it. The returned chain may then contain a removed link. Read from a snapshot when exactness matters. Otherwise verify each link of the final chain and search again if one is gone.
5. **Only 1st, 2nd and 3rd degree:** Pass a limit of 3 links. Precompute or cache first-degree sets, and answer 2nd degree with one set intersection. A 3rd degree check needs one more level from one side.
6. **One-way links:** Search forward along "follows" from the first user and backward along "followed by" from the second. Both lists must be stored. The stopping argument stays the same with directed distances.

**Pitfalls:**

- Mark a user as discovered when you add the user to the queue. Marking on removal lets a user enter many times.
- Finish levels as whole levels. Alternating one user at a time can return a chain that is not shortest.
- Reverse the joined chain when the meeting came from the second user's side.
- Handle the same user before the search, or the two sides never see a meeting.
- A limit of `max_links` allows exactly that many links.
- A dictionary that creates entries on read grows during queries. Use `get` with an empty default.

**How to say it in the interview:**

1. "I will treat users as nodes and friendships as undirected edges with no weights, and I will return the chain."
2. "A breadth-first search from one user finds a shortest chain in $O(V + E)$."
3. "A social graph branches widely, so I will search from both users and always grow the smaller side."
4. "I finish a level at a time, and then the first meeting is shortest." Give the two-sided argument.
5. Write the code, then trace one connected pair, one disconnected pair and the same user twice.
6. "For a graph that does not fit on one machine, I batch friend lookups per level and stop at the 3rd degree."
