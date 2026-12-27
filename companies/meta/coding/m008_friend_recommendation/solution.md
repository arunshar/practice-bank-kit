# m008 solution: Friend recommendation on a user graph

**Clarifying questions:**

- Is friendship symmetric, and can pairs repeat or link a user to themselves?
- How are ties broken, and may a person with no mutual friends appear in the result?
- What should the function return when fewer than `k` people are valid?
- Does Part 2 return one user or `k` users, and must the choice be uniform?
- Is there one query per graph or many? The answer decides whether to build the whole graph.

**Brute force:** Intersect the target's friend set with the friend set of every other user, then sort everyone by score. A set intersection costs at most the size of the smaller set, so scoring costs $O(\sum_c \min(d_u, d_c))$, where $d_x$ is the number of friends of $x$. The loop itself costs $O(n)$ even when the target has one friend, and the sort costs $O(n \log n)$. The brute force in the tests uses an adjacency matrix and is slower still, but it is easy to trust.

**Optimal approach:** A candidate with a positive score is a friend of one of the target's friends. We can therefore start from the target and walk two steps.

- Take each friend $f$ of the target, and add 1 to the count of every person in $f$'s friend set.
- A candidate $c$ gets exactly one increment for each $f$ that is a friend of both people. The final count is therefore $|friends(u) \cap friends(c)|$.
- Remove the target and the existing friends from the counts. This enforces the Part 1 rule once at the end.
- Pick the best `k` with a bounded heap, using the key `(-count, id)`.

On Example 1, friend 1 adds one count to users 0 and 3. Friend 2 adds one count to users 0, 3 and 4. After user 0 is removed, the counts are 2 for user 3 and 1 for user 4, so the answer is 3 4.

**Part 1:** The correct test is `candidate is not user and candidate not in user.friends`. A user is not in their own friend set, so a check on `friends` alone still lets the user through. Writing `or` in place of `and` accepts everybody, because the user passes the second half and a friend passes the first half.

**Part 2:** The simple method filters all $n$ users on every call. The faster method draws a random position and rejects a person who is invalid or already picked. This is safe when at least half of the users are valid and `k` is at most half of that number. At least a quarter of all users then stay available until the last pick, so each draw succeeds with probability at least $1/4$. The expected number of draws is at most $4k$. Otherwise, the code filters the list and samples from it. The choice is uniform because the procedure treats all valid users in the same way.

**Why it is optimal:** For one query on an unsorted pair list, any correct deterministic algorithm must read at least $m - 1$ pairs in the worst case. Suppose that the target is user 0, that user 1 is the target's only friend, and that no other pair touches either of them. The answer is empty. If the algorithm skips any pair other than `(0, 1)`, that pair could have been `(1, c)`, and the answer would then be `c`. The two inputs look the same to the algorithm, so it is wrong on one of them. `recommend_from_pairs` uses $O(m)$ expected time before the final selection, so its reading and counting cost matches this bound. I do not claim that the heap step is optimal. A selection algorithm gives $O(C + r \log r)$ expected time, where $r = \min(k, C)$. The heap is simpler, and it is fast for a small `k`.

**Complexity:** Let $W(u) = \sum_{f \in friends(u)} d_f$, and let $C$ be the number of candidates with a positive score. Hash operations are taken as $O(1)$ expected.

| Function | Time | Extra space |
|---|---|---|
| `valid_recommend` | $O(1)$ | $O(1)$ |
| `random_recommend` | $O(k)$ expected with few friends and a small `k`, otherwise $O(n)$ | $O(k)$ or $O(n)$ |
| `build_users` | $O(n + m)$ | $O(n + m)$ |
| `top_k_mutual_friends` | $O(W(u) + C \log(k + 1))$ plus the sort of the result | $O(W(u))$ at most |
| `recommend_from_pairs` | $O(m + C \log(k + 1))$ plus the sort of the result | $O(m)$ at most |
| `top_k_popular` | $O(n \log(k + 1))$ | $O(k)$ |

The sort of the result costs $O(r \log(r + 1))$ with $r = \min(k, C)$. In `random_recommend`, the $O(n)$ case is not wasteful for a short friend list, because it then runs only when `k` is a constant fraction of $n$.

**Measured run:** I ran the code on this Mac with 100,000 users and 1.5 million random pairs, in one process, in several runs. `recommend_from_pairs` took about 0.12 to 0.17 seconds. `build_users` took about 0.9 to 1.1 seconds, and peak process memory was about 530 MB. After that build, 1,000 calls of `top_k_mutual_friends` took about 0.3 to 0.4 seconds. An earlier run on the same Mac was roughly 7 to 12 times slower, probably because other work was running. An interview sandbox may be slow in the same way, so leave a margin. The September candidate estimated that such sandboxes offer about 1.5 CPU cores and 2 GB of memory, and that estimate is not confirmed.

**Variants:**

1. **Users and pairs:** For one query, `recommend_from_pairs` does not build the whole graph. One pass finds the target's friends, and a second pass stores neighbor sets only for those friends. The sets remove repeated pairs, which would otherwise count twice. For many queries, build the graph once with `build_users`.
2. **Popularity:** `top_k_popular` ranks by the number of friends. It works for a new user who has no friends, but it gives nearly the same list to everyone. It is a different signal, and it does not approximate mutual friends. The Part 1 rule still applies.
3. **Fill:** `top_k_with_fill` takes the scored candidates first. It scans all users only when the list is still short, so the common case stays fast.

**Follow-ups:**

1. **Second-degree connections:** Mutual-friend scoring already finds people two steps away, but it looks only at first-degree overlap. The wider score also counts the candidate's friends who are themselves two steps from the target. This brings in people three steps away, which helps a user with few friends. My version keeps mutual friends as the first key, because a direct shared friend is stronger evidence. The extra cost is the sum of the friend counts over everyone two steps away. That can approach the whole graph when a hub is nearby, so I would cap or sample the hubs. A weighted sum such as $s_1 + \beta s_2$ with $\beta < 1$ is another choice, and $\beta$ would be tuned on held-out data.
2. **Comparing the metrics:** Mutual friends is easy to explain, costs $O(W(u))$, and favors people with many friends. Jaccard divides by the size of the union, so it corrects for popular people at the same cost. It can overrate a person who has one friend. An embedding lookup trains a vector per user and finds the nearest vectors. An exact scan costs $O(n \cdot dim)$ per query, and an approximate index usually checks far fewer vectors with some loss of recall. Embeddings can link people who share no friend, but they need training and refreshing, and they are harder to explain. I would use mutual friends to generate candidates first, and add embeddings when the data shows a gap.
3. **Evaluation:** Hide some friendships, rebuild the graph without them, and check whether the recommender brings them back. The hidden pairs must leave the graph, because an existing friend can never be recommended. A split by time is better than a random split, since it matches the real task of predicting future friendships. Report precision and recall at `k`, averaged over users, and compare with the random and popularity rankings. Offline precision is probably too low, because a good suggestion may simply not have happened yet. The final check is an A/B test on accepted requests, with a guard metric for hides and reports.
4. **Fast random recommendation:** The usual slow version builds a list of all valid users on every call, or tests `candidate in some_list`. I would keep `friends` as a set and draw random positions, as described in Part 2. In my large test, 3,000 calls on 100,000 users must finish within 2 seconds. I would also tell the AI the expected call count and data size before it writes code.
5. **All users and hubs:** The walk for every user costs $\sum_v d_v^2$, because person $v$ is visited once per friend and each visit reads $d_v$ entries. One hub with 100,000 friends alone adds $10^{10}$ steps. I would cap or sample the friend list of a hub, or give each shared friend the weight $1 / \log d_v$, which makes a hub count for little. The lists can be computed in a batch job that is partitioned by the middle person $v$. A cached list must be filtered again with `valid_recommend` when it is served, because friendships change after the batch.

**Pitfalls:**

- A repeated pair counts twice if neighbor lists are used in place of sets.
- A negative id reads from the end of a Python list without an error, so the code checks the range first.
- Removing only the target leaves existing friends in the result whenever two friends know each other.
- Sorting by `(count, id)` in reverse puts the larger id first on ties. The key must be `(-count, id)`.
- Random draws with no fallback may never finish when nearly everyone is already a friend.
- Jaccard uses float division here. This is safe at these sizes, because equal ratios round to the same float. Two different ratios differ by at least $1/(b_1 b_2)$, where $b_1$ and $b_2$ are the union sizes. Each union has at most $10^5$ people, so the gap is at least $10^{-10}$, far above the rounding error.

**Practice plan:** The source suggests LeetCode 1311 and LeetCode 547 as graph drills. It also suggests a three-sentence comparison of mutual friends, Jaccard and embeddings, and a short prompt for Part 2. The prompt should name the `User` class, say that `friends` is a set of `User` objects, ask for `k` random users who are not friends, and exclude the user.

**Source example check:** The one source example gives `3 4`, and the code agrees with it.

**How to say it in the interview:**

1. "I will read `User` and `valid_recommend` first. The rule needs two checks, which are not the user and not already a friend. I will add a small test for each one."
2. "For the random version, I will keep the existing interface and state the target scale. I will draw and reject when most people are valid, and I will filter the list otherwise."
3. "For the ranking, only friends of friends can have a positive score. I will walk two steps from the user and count, so I never touch the rest of the network."
4. "The cost is the sum of my friends' friend counts, plus a heap for the top k. I will confirm ties, zero scores and short results before I code."
5. "I will check the counts against direct set intersections on small random graphs. Then I will count neighbor visits before I run the largest suite."
6. "Next, I would talk about hubs, compare Jaccard and embeddings, and measure precision and recall on hidden friendships."
