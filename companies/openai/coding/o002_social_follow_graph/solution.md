# o002 solution: Social network follow graph with timestamps, snapshots and recommendations

**Clarifying questions:**

- Does a follow at time `t` already count at time `t`?
- Can updates arrive out of time order, and is there an unfollow?
- How are ties broken in the suggestions?
- Must a snapshot raise an error for an unknown user, or return an empty list?
- How often are snapshots taken compared with follows? This decides whether a full copy is acceptable.

**Brute force:** Keep one flat list of $N$ events. `check` scans the list for the latest matching event at or before `t`, which costs $O(N)$. `recommend` tests every candidate against every possible middle person, which needs $O(U^2)$ checks for $U$ users and costs $O(U^2 N)$ in total. The tests use this version as the judge.

**Optimal approach:** The state of one pair changes only at its own events. I therefore keep one small history per pair, sorted by time.

- `_out[a][b]` holds the history of the pair, as a list of times and a list of states (follow or unfollow).
- To answer a question at time `t`, a binary search finds the last event at or before `t`. The pair is active when that event is a follow.
- `_incoming[b][a]` points to the same history object. `get_followers` then reads only the people who ever followed `b`, and the two directions cannot disagree.
- `recommend` walks two steps. For each active followee, it adds one to every person that the followee follows at time `t`. It skips the user and the direct follows. A bounded heap then picks the best `k` by path count, recency and id.

On Example 1, B adds one to C and D, and M adds one to C. The counts are 2 and 1, so the answer is C and then D.

**State changes to say aloud:** A pair starts as "not following". A follow event moves it to "following", and an unfollow event moves it back. A repeated event keeps the state. A late event is inserted at its own time, so it changes answers only up to the next event of that pair.

**Why it is optimal:** Suppose that `check` may only compare `t` with the $H$ stored times of a pair, and that the pair alternates between follow and unfollow. Comparisons with sorted times leave a contiguous range of gaps between events, and two neighboring gaps have different answers. Each leaf of the decision tree must therefore hold exactly one gap, so there are at least $H + 1$ leaves and the depth is at least $\log_2(H + 1)$. Binary search matches this up to rounding. If the problem has follows only, the earliest time per pair is enough for `check`, and the cost drops to $O(1)$. In a snapshot, `recommend` with a large enough `k` must read each follow of every followee, because any unread one could name a new candidate. The $O(W)$ walk below matches that bound. I do not claim that the heap step is optimal.

**Complexity:** Let $H$ be the events of one pair, $F$ the number of people on the user's list (for `FollowGraph`, everyone ever on it), and $W$ the total length of the lists of the user's followees. $W$ is the source's $F \cdot G$. Let $C$ be the number of candidates, $U$ the users and $E$ the follows. Hash operations count as $O(1)$ expected.

| Operation | Time | Extra space |
|---|---|---|
| `FollowGraph.update`, in time order | $O(\log H)$ | $O(1)$ |
| `FollowGraph.update`, late event | $O(H)$ for the list insert | $O(1)$ |
| `FollowGraph.check` | $O(\log H)$ | $O(1)$ |
| `FollowGraph.get_following`, `get_followers` | $O(F \log H + F \log F)$ | $O(F)$ |
| `FollowGraph.recommend` | $O((F + W) \log H + C \log k)$ | $O(F + C + k)$ |
| `SocialNetwork.add_user`, `follow` | $O(1)$ | $O(1)$ |
| `SocialNetwork.create_snapshot` | $O(U + E)$ | $O(U + E)$ |
| `Snapshot.is_following` | $O(1)$ | $O(1)$ |
| `Snapshot.get_following`, `get_followers` | $O(F \log F)$ with the sort | $O(F)$ |
| `Snapshot.recommend` | $O(F + W + C \log k)$ | $O(F + W)$ at most |
| `LargeSocialNetwork.create_snapshot` | $O(U)$ | $O(U)$ |
| `LargeSocialNetwork.follow` | $O(1)$, or the size of the two touched sets on their first change after a snapshot | the same |
| `latest_posts` over $K$ lists | $O(K + n \log K)$ | $O(K + n)$ |

The source lists $O(F)$ for the two list methods, which is right when any order is allowed. My sort adds the log factor and gives a stable answer for tests.

**A point where the source contradicts itself:** The page says that `Counter.most_common(k)` uses a heap, and it also says that the call costs $O(C \log C)$. In CPython, `most_common(k)` with a given `k` calls `heapq.nlargest`, so it costs $O(C \log k)$. Only `most_common()` without an argument sorts everything. The page also describes the reverse index as a map from the follower. The key must be the followee, and the value is the set of people who follow that user.

**Variants:**

1. **Snapshots:** The constructor copies every followee set. `dict(following)` alone copies only the outer map, so a later `follow` would still appear in the old snapshot. The constructor also builds the followers map once, so `get_followers` does not scan the graph. `recommend` counts with a `Counter`, removes the user and the direct follows, and then ranks.
2. **Cheaper snapshots:** `LargeSocialNetwork` uses copy-on-write. A snapshot copies only the two outer maps and shares the inner sets. The network then forgets which sets it owns. The next `follow` that touches a shared set first replaces it with a copy, so the snapshot keeps the old one. A set is copied at most once per snapshot, and only when it changes. The first follow of a hub after a snapshot still copies the hub's whole follower set, which is the weak point of this method.
3. **Timed posts:** The heap holds the newest unread post of each list. Each step takes the newest one and replaces it with the next post of the same list. Building the heap costs $O(K)$, and each of the $n$ steps costs $O(\log K)$.
4. **Unfollow:** It is the same insert with the state False. No other method changes, which is a good reason to store states from the start.

**Follow-ups:**

1. **Unchangeable snapshots at scale:** I would begin with the full copy, because it is easy to prove correct. Copy-on-write is the next step, and Variant 2 shows it. Edge versions go further. Each follow stores `[created_at, deleted_at)`, and a snapshot is just a version number, so taking one costs $O(1)$. A read then filters by version. `FollowGraph` already works this way if `t` is a counter that goes up with each write. The price is that reads touch old edges, so versions older than the oldest live snapshot must be cleaned up.
2. **Millions of users:** I would partition the follows by follower and keep a second copy partitioned by followee. Each question about a list then goes to one partition. The two copies are written separately, so I would write a log first and build both from it. For history, I would store a full copy from time to time plus the changes since then. A question about time `t` loads the nearest earlier copy and applies the changes up to `t`. Time ranges on edges are better when questions touch only a few users. Suggestions for active users can be computed ahead of time, and direct follows are filtered again when they are served. I would sample the list of a followee who follows a very large number of people, because that list dominates $W$.
3. **Many threads:** A snapshot never changes, so readers need no lock once they hold one. Only `add_user`, `follow` and `create_snapshot` take the lock in `ConcurrentSocialNetwork`. `create_snapshot` must take it too, because a follow writes two maps and a snapshot between the two writes would be inconsistent. The source suggests a read-write lock. That helps when readers question the live graph directly. The Python standard library has no such lock, and a simple one can starve writers, so I would give waiting writers priority.
4. **Richer suggestions:** One choice is to replace the count with a sum of weights, such as $2^{-age / h}$ for a follow or an interaction of the given age and a half-life $h$. The walk stays the same. `recommend_by_distance` covers more steps with a breadth-first search, and it lists nearer people first. Its cost grows quickly, because three steps can reach a large part of the graph. A weighted search would instead give each step a decay factor and add up all paths. I would tune such weights on follows that were hidden from the recommender, and then confirm the result with an A/B test.

**Pitfalls:**

- A shallow snapshot passes a simple test and fails after the next `follow`. Write that test first.
- `bisect_left` in `check` makes a follow at exactly `t` invisible. Use `bisect_right` and step back by one.
- A set of strings has a different order in different Python runs. `most_common(k)` keeps first-seen order for ties, so its result can change between runs. An explicit tie rule fixes this.
- `defaultdict` creates an entry on a plain read such as `follows[x]`. A question about an unknown user then changes the graph. Use `get`.
- Returning the internal set lets the caller change the snapshot. Return a new list.
- Remove the user and the direct follows before you cut to `k`. If you cut first, the list can come out too short.

**How to say it in the interview:**

1. "Following is one way, so I will confirm the time rule, the tie rule, and what happens with an unknown user."
2. "Each pair has its own short history. I keep it sorted by time, and the last event at or before `t` gives the state."
3. "I will write `update` and `check` first, with tests for just before, exactly at, and just after the follow time."
4. "For follower lists, I add a map in the other direction that points to the same history objects."
5. "For suggestions, I walk two steps, count the paths, remove the user and the direct follows, and pick the top `k` with a heap."
6. "If you want snapshots, I start with a full copy and a test that a later follow stays hidden. Then I can move to copy-on-write or edge versions."
