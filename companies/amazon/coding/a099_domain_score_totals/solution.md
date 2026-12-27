# Solution to a099: Domain score accumulation

The source has only a short summary. It names the technique used here, and the rest of this write-up is mine.

**Clarifying questions:**

- What is the input format? I assume a mapping from name to integer score.
- Does a parent that is not listed count as 0? I assume yes.
- Is a leaf a listed name with nothing listed below it, and do you want every leaf or one host?
- Can scores be negative, and can the table change between questions?
- Are names case-insensitive, and can a name end with a dot?

**Brute force:** For each name, scan all other names to see whether one ends with `"." + name`. If none does, the name is a leaf, and I look up each of its suffixes. With $n$ names of length at most $m$, the scan costs $O(n^2 m)$ time.

A better simple version stores the scores in a hash map and marks the parents of every listed name as non-leaves. A name with $k$ labels has $k$ suffixes, and slicing and hashing them costs $O(km)$ characters. For real host names, $k$ is small, so this version is good enough in many interviews. It repeats work when many hosts share the same parents.

**Optimal approach:** The parent of a name shares its ending, so names that belong together agree from the right. I split each name on dots and insert the labels into a trie from last to first. The path for `mail.domain.com` is `com`, then `domain`, then `mail`. A node now stands for exactly one domain, and its ancestors are exactly the parents whose scores must be added.

1. Insert every name. The final node stores the score and the full name. Other nodes keep score 0 and no name.
2. Walk down from the root and carry the sum of scores so far. Each child receives the running sum of its parent.
3. When a node has no children, it is a leaf, so record its running sum.

Every path in the trie was created by a listed name, so a node without children is always listed. The walk uses an explicit stack, because a recursive walk would fail at Python's default limit of 1000 frames on a very deep name.

For the second example, the walk carries 1 at `com` and 11 at `domain`. It then records 111 at `mail` and 211 at `web`. The shared part `domain.com` was added up once.

**Why it is optimal:** Let $L$ be the total number of characters in the names. Take a table made of pairs, where each pair holds a long name $u$ and the name `x.` followed by $u$. The names $u$ are all of one length, all different, and none of them lies below another. Only the longer name of each pair is a leaf. Suppose an algorithm skips one character of $u$, or the matching character inside the longer name. Replace that character with one that appears nowhere else in the table. The two names no longer share their ending, so $u$ becomes a leaf and the result needs one more entry. The algorithm sees no difference, so it is wrong on one of the two tables. It must therefore read everything except the `x.` parts, which is $\Omega(L)$ characters. This matches the $O(L)$ upper bound.

**Complexity:** Building and walking take $O(L)$ expected time, because the hash maps give expected constant time per label after its characters are hashed. The trie uses $O(L)$ space. The stack holds at most one entry per node.

**Variants:**

1. **Any host:** `total_score` builds the table and follows the host's labels from the right. It adds scores and stops at the first missing label, because nothing listed can lie beyond it. One lookup on a built table costs $O(h)$ expected time for a host of $h$ characters.
2. **Table that changes:** `DomainScores` keeps the trie. `set_score`, `remove` and `total` each cost time in proportion to the length of the name. `remove` clears the node and then deletes childless, unlisted nodes from the bottom up. Without this step, removing `x.y.com` would leave `y` as a false dead end and hide the real leaf `com`.
3. **Best leaf:** `best_leaf` picks the largest total among the leaves and breaks ties by name. It cannot skip a branch early, because scores may be negative or positive further down.

**Follow-ups:**

1. **Many reads and few changes:** I could store the running sum at every node. A read still walks the labels to find the node, so its cost stays $O(h)$ and the gain is small. A change would then have to update every node below the changed name, and that is the whole `com` branch in the worst case. I would keep plain scores. If the same hosts repeat, I would put a cache of host totals in front and give the table a version number that each change increases.
2. **Sum of everything below:** The order of the walk flips. I process children before their parent and add each child's sum to the parent, again with an explicit stack. If the table changes, each node can store its subtree sum, and one score change adds its difference to every ancestor on the path. That update costs $O(h)$.
3. **Wildcard rules:** I store `*` as a special child. I first agree on the meaning with the interviewer. If `*.domain.com` applies once to any host strictly below `domain.com`, then at each node on the walk I check for a `*` child while labels remain, and I add its score. This keeps the walk linear. If the most specific rule should win instead, I remember the last wildcard that I passed and use only that one.
4. **Many machines:** I split by a short ending such as the last two labels, so that a host and most of its parents live on one shard. Scores for the top level, such as `com`, are few, and I copy them to every shard. One very large domain can overload its shard, so I would split that domain again by its next label. A leaf total then needs only one shard plus the copied top-level scores. Changes to copied scores reach the shards at slightly different times, so I would ask whether briefly stale totals are acceptable.

**Pitfalls:**

- Text matching with `endswith("domain.com")` wrongly accepts `mydomain.com`. The match must respect whole labels.
- Inserting labels from left to right groups `mail.a.com` with `mail.b.org`, which share no parent.
- A listed score of 0 is different from a missing name. Testing `if node.score` would confuse them.
- Reporting every listed name is wrong, because `com` is not a leaf when `a.com` is listed.
- A trailing dot is legal in DNS notation. This solution rejects it, so say this choice aloud.

**How to say it in the interview:**

1. "I will confirm that a missing parent counts as 0 and that a leaf is a listed name with nothing listed below it."
2. "A hash map of suffixes works, but hosts that share parents repeat the same additions."
3. "Parents share the right end of a name, so I will read the labels from right to left and store them in a trie."
4. "I walk down once and carry the running sum. When a node has no children, I record its total."
5. "Each character is handled a constant number of times, so time and space are linear in the total input length."
6. "I will test a missing middle parent, `mydomain.com` against `domain.com`, a zero score and a very deep name."
