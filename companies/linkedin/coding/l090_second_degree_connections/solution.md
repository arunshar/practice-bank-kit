# l090: Solution

Only the title of this question was available. Everything below answers the practice statement in question.md.

**Clarifying questions:**

- Does a friendship go both ways, or is this a one-way follow graph?
- Does "two-hop" mean exactly two steps, or everyone within two steps?
- Should the result be ranked, for example by the number of shared friends?
- Do I get a list of pairs, a friend list per user, or a service that returns friend lists?
- Is this one query or many queries on the same graph?
- Can the input hold repeated pairs or a user paired with themselves?

**Brute force:** For every other user, check that they are not a friend and that they share a friend with the given user. Each check scans the pair list again if nothing is stored. With $V$ users and $E$ pairs this costs $O(V \cdot E)$ time.

**Optimal approach:** Read the pair list twice. The first pass collects the friends of the user in a set $F$. The second pass looks at every pair, and when one end is in $F$ it records the other end. Then remove $F$ and the user from the recorded people, and sort what is left.

The key insight is that a person two steps away is exactly a neighbor of a friend who is not the user and not a friend. A set gives the "each person once" rule for free.

With many queries, build a friend set for each user once. A query then unions the friend sets of the user's friends and subtracts the same two things.

**Why it is optimal:** Let $R$ be the number of people returned.

- **Reading the input:** Suppose the user has a friend $f$ and an algorithm skips one pair in an unordered list. That pair could be $(f, z)$ for a new person $z$, which changes the answer. So the algorithm must read all $E$ pairs in the worst case.
- **Sorted output:** A comparison sort of $R$ distinct ids needs $\Omega(R \log R)$ comparisons in the worst case. The argument applies because the ids can reach us in any order.

**Complexity:** Let $d$ be the number of friends.

- One query on a pair list takes $O(E + R \log R)$ expected time with hash sets. The sets hold $O(d + R)$ ids. The code also keeps a validated copy of the pairs, which is $O(E)$ space, so that a one-pass iterable works.
- With friend sets already built, a query takes $O(S + R \log R)$ expected time, where $S = \sum_{f \in F} \deg(f)$. Building the sets costs $O(E)$ once.
- The times treat one id comparison or hash as constant work.

**Variants:**

1. **Friends included:** Keep the friends in the result. It is the union of $F$ and the two-step set.
2. **Ranked suggestions:** Count how often each person appears across the friend sets. The count is the number of shared friends. A heap of size `limit` gives $O(S + R \log \text{limit})$ time after the graph is built. The friend sets must be sets, or a repeated pair would count twice.
3. **Any distance:** Run a breadth-first search one layer at a time and stop after `hops` layers. Keep a set of people already seen, so that nobody returns in a later layer. It costs $O(V + E)$ plus the final sort.
4. **A network that changes:** Store a set of friends per user. Adding and removing are $O(1)$ expected, and a query reads the current sets.
5. **Friend lists behind a service:** Make one call for the user and then $\lceil d / \text{batch size} \rceil$ calls for the friends. The first reply must arrive before the others are known, so there are at least two rounds. The later batches can run in parallel.

**Follow-ups:**

1. **Cost and expensive users:** The cost is the total length of the friends' lists. A user with a few very popular friends is expensive, even if the user has a small list.
2. **Many machines:** Split the friend lists by user id. Fetch the user's list, group the friend ids by shard, and send one request per shard in parallel. Each shard can union its own lists and drop duplicates before it replies. The coordinator unions the replies, then removes the friends and the user. An offline job can also join the edge table with itself on the middle user.
3. **Very large accounts:** Do not expand a huge friend list on the request path. Sample from it, cap it, or precompute it. Say clearly that the result then becomes partial, and ask whether the product accepts that. A page of suggestions usually can.
4. **Low latency:** Precompute the top suggestions per user in a batch job and cache them. Update on new friendships with a stream job if freshness matters. A new friend must be filtered out at read time, because the cache may still list that person.
5. **Blocks and privacy:** Filter blocked people in both directions before returning. A hidden friend list should not be used as a middle step if the policy forbids it. A shared-friend count can also leak a hidden friendship, so ask what may be shown.

**Pitfalls:**

- A direct friend who also shares a friend with the user must be removed.
- The user appears in every friend's list and must be removed.
- A path count is not a distance. One person can be reached through many friends and must appear once.
- Testing `len(pair) == 2` alone accepts the string `"ab"` as a pair.
- Reading a one-pass iterable twice returns an empty result the second time.

**How to say it in the interview:**

1. "I will take friendship as two-way and return people at distance exactly two, without you and your friends. Is that right?"
2. "I get the friends first. Then I look at their friends and collect them in a set."
3. "I subtract the friends and the user, and I sort only if you want a fixed order."
4. "On a pair list this is two passes. With many queries I build friend sets once, and a query costs the sum of my friends' degrees."
5. "I will test a triangle, a repeated pair and a user with no friends."
6. "At scale, popular friends dominate the cost, so I would shard, batch and precompute."
