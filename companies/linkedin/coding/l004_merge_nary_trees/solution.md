# l004 solution: Merge two N-ary trees by node key

**Clarifying questions:**

1. Are keys unique in the whole tree or only among siblings? What should happen with a repeated sibling key?
2. Do nodes hold values, and does the second value overwrite the first or add to it?
3. Can the two root keys differ, and can a tree be empty?
4. Must the result be independent of the inputs, or can it reuse their nodes?
5. Does child order matter in the result?
6. How deep can a tree be? The answer decides between recursion and an explicit stack.

**Brute force:** For each matched pair, compare every child of the first node with every child of the second node. A pair with $d_1$ and $d_2$ children costs $O(d_1 d_2)$ key comparisons. Two star-shaped trees make this $O(nm)$, where $n$ and $m$ are the two node counts. With 100,000 nodes on each side, that is about $10^{10}$ comparisons.

A second simple method writes each tree as a table from the full key path to the value, and then takes the union of the two tables. It is easy to trust, so the randomized test uses it as the oracle. A deep chain makes the paths long, and their total length grows to $O(n^2)$.

**Optimal approach:** The key insight is that a node can have only one possible partner. The partner must have the same key, and its parent must be the partner of this node's parent. A hash map from key to child finds that partner in one expected $O(1)$ lookup.

1. Check that the root keys match, and create the merged root.
2. Put the triple (first node, second node, output node) on a stack.
3. Pop a triple and index both child lists by key. Reject a repeated sibling key at this point.
4. For each child key in either map, create one output child and push its triple. If one side has no such child, that side is `None`.
5. Stop when the stack is empty.

A triple with `None` on one side copies an unmatched subtree. The same loop therefore handles matched nodes, unmatched nodes and an empty input tree. Children are attached in their final order when the parent is processed, so the order of the stack does not affect the result.

**Why it is optimal:** Let $c$ be the number of matched pairs. The result has $n + m - c$ nodes. Each pair uses one node from each tree, so $c \le \min(n, m)$, and the result has at least $\max(n, m) \ge (n+m)/2$ nodes. Any method that returns a fresh tree must create all of them, so it needs $\Omega(n+m)$ time. The algorithm matches this bound in expectation. The argument depends on the copy. A result that may reuse input nodes can attach an unmatched subtree in $O(1)$, and it then needs work only at matched nodes and their child lists.

**Complexity:**

- Merging takes expected $O(n+m)$ time. Each input node enters one child index and is processed once. Key length is at most 50, so hashing a key counts as constant work.
- Space is $O(n+m)$ for the output, the stack and the child indexes.
- The text version also sorts siblings, which adds $O(\sum_v d_v \log d_v)$, where $d_v$ is the number of children of $v$ in the output. A star-shaped result returns all its keys in sorted order, so a comparison-based method cannot avoid this cost in the worst case.

**Variants:**

- **Overwrite and sum:** The conflict rule is a function argument, so the traversal does not change. The code calls the rule only when both values exist. This choice stops a node without a value from erasing a real value.
- **Binary trees:** The position (left or right) takes the role of the key, so no map is needed. `merge_binary_trees` uses the same stack of triples and runs in $O(n+m)$ time.
- **Repeated sibling keys:** If the interviewer allows them, a map from key to one child is wrong. One clear rule is to pair the first `a` with the first `a`, the second with the second, and so on. The map then holds a list per key. This entry rejects repeats.

**Follow-ups:**

1. **Serialization:** Write the nodes in preorder and store the child count with each node. The child counts make the text decodable, because the reader knows how many subtrees belong to each open node. The decoder keeps a stack of nodes that still wait for children. Both directions take $O(n)$ time plus the size of the values.
   - `serialize_tree` writes one flat JSON array of `[key, value, childCount]` rows. JSON puts each key in quotation marks and escapes quotes and newlines inside it, so a key can hold spaces, quotes or newlines. The flat shape matters because Python's `json` module recurses on nested arrays, so a nested format would fail on a deep tree.
   - `deserialize_tree` writes the rebuilt tree again and compares the two texts. This one check rejects repeated siblings, extra spaces, and the NaN and infinity that Python's reader accepts.
   - The plain record format needs care after a merge. Keys can be unique in each input and still repeat in the result, as Example 3 shows. A reader that looks up nodes by key would then fail. A reader that uses preorder position and child counts still works.
   - If two equal trees must give equal text, sort siblings by key before writing.
2. **Concurrent updates:** I would first ask what readers may see and what should happen when two writers change the same key. Then I would compare two designs.
   - **One lock for the tree:** Every reader and writer takes it. It is simple and correct, but a long merge blocks all readers. A read-write lock lets readers share, and a writer still blocks them.
   - **Versioned copy-on-write:** Published nodes never change. A reader takes the current root and keeps a consistent snapshot. A writer builds a new tree from the current version, then takes a short lock and publishes only if the version is still the same. If another writer won, it tries again on the new version. `SharedTree` implements this design.
   - **Costs:** The class copies the whole tree for each attempt, which takes $O(n+m)$ time. A better version shares every unmatched subtree and copies only matched nodes with their child lists. Sharing is safe because published nodes are immutable. Under heavy write contention, retries waste work, so I would queue the updates for one writer thread, which can also batch them.
   - **Locks per node:** They allow parallel writes in separate subtrees. They need a fixed lock order, such as parent before child, and a reader that wants the whole tree needs extra coordination to get a consistent snapshot.
   - **Several machines:** A version check in the database replaces the local lock. The update must carry an identifier when the rule is sum, because a repeated delivery would add the value twice.
3. **Conflict policy:** Addition of integers is commutative and associative, so the final sums do not depend on the commit order. Overwrite depends on the order, so the last commit wins. If the business needs the latest event to win, store a timestamp or version with each value and compare it inside the rule. The rule can run more than once because of retries, so it must have no side effects.

**Pitfalls:**

- Recursion fails on a deep tree, because Python's default recursion limit is 1000.
- A lookup by key across the whole tree combines nodes that sit under different parents. Matching must start from paired parents.
- Attaching an input subtree directly makes the result share nodes with the input. A later edit then changes both trees.
- The test `if value` treats 0 as missing. The code compares with `None`.
- A map built without a check silently drops a repeated sibling.
- Reversing the arguments of the conflict rule changes the overwrite result, and the sum rule hides the bug.
- In the record parser, "each node has one parent" does not rule out a cycle away from the root. The parser also counts the nodes it can reach.

**Pace:** The source suggests practicing this merge, with a child map and a conflict function as an argument, in 20 minutes.

**The source example:** I checked it by hand and by test, and its output is correct.

**How to say it in the interview:**

1. "I will confirm three rules first: sibling keys are unique, the second value overwrites the first, and the result must not share nodes with the inputs."
2. "Two nodes can combine only if their parents combined and their keys match, so each node has at most one partner."
3. "I index the children by key and visit the union of the child keys. A key on one side only means that I copy that subtree."
4. "I use an explicit stack because the tree can be deep. The conflict rule is a function that I pass in."
5. "Each node is indexed once and processed once, so time and space are $O(n+m)$. The output itself can have that size."
6. "I will dry run the example, then test an empty tree, different roots, disjoint children and a repeated sibling. For concurrency, I would publish immutable versions and retry a writer that loses the race."
