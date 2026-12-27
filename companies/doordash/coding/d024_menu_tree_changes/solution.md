# Solution d024: Count changed nodes between two menu trees

**Clarifying questions:**

- Does a removed section count as 1, or does each node below it count too? The source says that each node counts, and I would still say it aloud.
- Does "position" mean the chain of parents or the index among the children? I assume the chain of parents, so a new order alone is no change.
- Can two children of one node share a key? I assume that they cannot, and I reject such a menu.
- If a key changes, is that one change or a removal plus an addition? I assume a removal plus an addition, because the key is what identifies the node.
- Does an item that moved to another section count once? The source says it counts twice, as one removal and one addition. Confirm this before coding, because it is an easy place to get a wrong answer.
- How deep can a menu be? This decides whether recursion is safe.

**Brute force:** List every node of both menus with its full path of keys. For each old node, scan all new nodes for the same path and compare the values. Then scan again for the new nodes that have no partner. With $n$ old nodes, $m$ new nodes and depth $h$, this makes $O(nm)$ path comparisons of up to $O(h)$ keys each, so it takes $O(nmh)$ time. The tests use this method as the reference.

**Optimal approach:** Walk both trees at the same time and visit matched nodes as a pair.

The key insight is that a match depends on the parents. Two children can match only when their parents already match. For a matched pair, I therefore compare only the two lists of children, and I never search the rest of the menu.

1. If the roots have equal keys, start with the pair of roots. Otherwise start with the old root alone and the new root alone.
2. Take a pair from a stack. Add 1 if one side is missing or if the values differ.
3. Put the new children in a dictionary from key to node.
4. For each old child, take the new child with the same key out of the dictionary. Push the two as a pair, or push the old child alone.
5. Push each new child that is still in the dictionary alone, because it was added.

A node without a partner needs no special code. Its children have nothing to match, so they are pushed alone and each one adds 1.

A common shorter form is a recursive function on `(old_node, new_node)`, with a small `count_subtree(node)` helper for a branch that exists on one side only. It is fine when the menu is shallow. My code uses a stack, and it needs no helper.

Trace of source example 1: the `a` pair adds 0. `b` is alone, so `b`, `d` and `e` add 3. The `c` pair adds 0, and the `f` pair adds 1 for the new value. The total is 4.

Trace of source example 2: the `a` and `b` pairs add 0. The `d` and `e` pairs add 0, although their order changed. `f` adds 1. `c` is alone on the old side, so `c` and `g` add 2. `h` is alone on the new side, so `h` and `g` add 2. The total is 5.

Trace of my main example: the `menu` pair adds 0. The `mains` pair adds 0, `burger` adds 1, `pasta` adds 0 and `salad` adds 1. `drinks` is alone, so it adds 1, and `tea` and `cola` add 2. `desserts` and `cake` are alone and add 2. The total is 7.

**Why it is optimal:** Take two identical menus with $n$ nodes each, where the right answer is 0. Suppose a method answers 0 without reading the value of some node. Change that value to something new. The method sees the same input and still says 0, but the right answer is now 1. A correct method therefore reads all $2n$ values in this case, which takes $\Omega(n + m)$ time. This argument assumes that nothing about the menus was computed in advance. Follow-up 2 shows how stored hashes change that.

**Complexity:** The walk takes expected $O(n + m)$ time, because each node enters one dictionary at most and leaves the stack once. The word "expected" is there because dictionaries use hashing. I treat hashing a key and comparing two values as constant work. The extra space is $O(n + m)$ for the stack and for the set of visited nodes in the input check.

**Variants:**

1. **List the changes:** The walk is the same, and it reports each counted node. Building a full path at every node would cost $O(h)$ per node, even when nothing changed. The code instead passes a link to the parent's link, which takes constant time, and it builds the tuple only for a reported node. The time is expected $O(n + m + p)$, where $p$ is the total length of the reported paths. In a deep menu, $p$ can be quadratic. If all 100,000 nodes of a single chain change, the paths hold about 5 billion keys, so I would return only the node and its parent link in that case.
2. **The index counts:** Label each child with its index and its key, and match equal labels. The cost is the same. One item inserted at the front shifts all the others, so each shifted item can count twice. I would point this out and ask whether the merchant would call that a change.
3. **Repeated keys:** Label each child with its key and its occurrence number, such as "the second `a`". The cost is the same, and the result equals the base result when no key repeats.
4. **Moves:** Keys are now unique in a whole menu, so the position is no longer needed to find a partner. Build one dictionary per menu from the key to the parent's key and the value, and compare the entries. This takes expected $O(n + m)$ time. Nodes below a moved node keep their parent, so they do not count. If the root is renamed, each direct child has a new parent key and counts as moved.

All three matching rules share one walk in the code. Only the function that labels the children differs.

**Follow-ups:**

1. **Deep menus:** The code keeps its own stack, so the depth does not matter. A direct recursive version is shorter, but it fails near Python's default recursion limit of 1000. If I write the recursive version first, I say this limit aloud. The tests run every version on a chain of 20,000 nodes, and they run the base count on a chain of 100,000.
2. **Small updates to a large menu:** I would store a hash at each node of the saved menu. It covers the key, the value and the hashes of the children, sorted by key because order does not matter. When a matched pair has equal hashes, I skip everything below it. The merchant still sends the full menu, so hashing the new one is done once, in $O(m \log k)$ time when a node has at most $k$ children and they are sorted by key. The comparison then visits only the pairs whose hashes differ, together with their children. Two different subtrees could in theory share a hash, so I would use a strong one such as SHA-256 and accept the tiny risk. This helps most when the two menus are on different machines, because only hashes need to travel for the unchanged parts.
3. **Applying the changes:** I would build the list from variant 1 and apply it in one transaction. The request carries the version of the menu that the comparison used, and the write fails if the stored version is newer. The merchant's update also has an id, so a retry does not apply it twice. If the list removes a large share of the menu, I would hold it for review, because an incomplete upload looks exactly like a mass removal.
4. **Smallest count with repeated keys:** It is not the smallest in general. For `a=1, a=2` and `a=2`, matching by occurrence gives 2, because `a=1` changes to `a=2` and the second `a` is removed. Matching the equal nodes gives 1. The smallest count needs the best pairing inside each group of equal keys, and the cost of a pair is the count for its two subtrees. That is an assignment problem, which takes $O(k^3)$ time for $k$ children on each side once the pair costs are known. I would first ask the merchant for unique item ids.
5. **Several fields:** I would ask whether we count nodes or fields. For nodes, the value becomes a dictionary of fields, and one unequal field makes the node count once. The code already does this, because dictionaries compare by content. For fields, I would add the number of field names whose values differ. A price should be a whole number of cents, so that rounding does not create false changes.
6. **Testing:** I would compare the count with the brute force on small random menus that use few keys, so that matches are common. I would also check three properties. A menu compared with itself gives 0, and swapping the two menus gives the same count. Replaying the change list on the old menu must give the new menu.

**Pitfalls:**

- Counting a removed section as 1 and forgetting the nodes below it changes the answer. Settle this rule first.
- Looping only over the old children misses every added node.
- Stopping at a node whose value changed misses the changes below it. The children still have to be compared.
- One dictionary from key to node for the whole menu breaks when `tea` appears in two sections. Match under matched parents, or use the full path.
- Joining the path into a string such as `a/b` mixes up a key that contains `/` with two levels. Use a tuple of keys.
- `if not child.value` treats `0`, `""` and `None` as a missing node. Check whether the node exists.
- Building a dictionary from children with a repeated key silently drops one of them. Check for repeats, or agree on a rule.
- An input with a cycle would make the walk run forever. The input check stops at the first node that is reached twice.

**Practice advice from the source:** State the identity rule and the double count for a moved node before you write code. The source treats this talk about the rules as about half of the grading signal.

**How to say it in the interview:**

1. "I will first agree on the rules. A changed value counts 1, and each removed or added node counts 1, including everything below it. A node that moved to a new parent counts twice. Is that right?"
2. "I also want to check that child order does not matter, and that two children of one node cannot share a key."
3. "The simple way compares every old node with every new node by path, which is quadratic or worse."
4. "Children can match only when their parents match, so I will walk both trees together and match the children of each pair with a dictionary."
5. "A child without a partner continues alone, so the nodes below it are counted by the same code. This takes linear time in the size of both menus."
6. "I will use my own stack in case a menu is deep. I will test equal menus, a missing menu, a changed root key, a new order, and an update that mixes all three kinds of change."
