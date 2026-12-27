# i007: Solution

**Clarifying questions:**

- Should part 2 return the full length with a `-1` suffix, or the survivors only? The source's rules and its printed result disagree, so I ask this first.
- Can a parent have a larger index than its child?
- Can the input already contain `-1` slots, and what should happen when the target is one of them?
- May I change the input array, and is $O(n)$ extra memory acceptable?
- How deep can a tree be? The answer decides between recursion and an explicit stack.

**Brute force:** For each node, walk up to its root and check whether the target is on the path. Mark the node if it is. For part 2, find each new parent index by counting the live slots before the old parent. Both parts take $O(n^2)$ time in the worst case. A chain is the worst case for the walk.

**Optimal approach:** The array tells each node its parent, but a deletion must travel from a node to its children. So I invert the links once.

1. Scan the array and build a child list for every node. Skip the root's link to itself, because a root is not its own child.
2. Start a stack with the target. Pop a node, mark it `-1`, and push its children.
3. Scan the marked array and give each survivor the next free position. Store this in `old_to_new`.
4. Scan again and output `old_to_new[parent[old]]` for each survivor. Then fill the rest with `-1`.

The key insight for part 2 is that an index has two meanings here. It is a place in the array, and it is also the name of a node. Moving a node renames it, so every link to it must be translated. The table must be complete before the translation starts, because a parent may come after its child.

A survivor never has a deleted parent. If the parent were in the deleted subtree, the child would be a descendant of the target and would be deleted too. So the lookup always finds a valid new position. A surviving root maps to its own new position, so it still points to itself.

**Trace of the source example:** The array is `[0, 0, 0, 2, 4, 4]` with target 2. The stack visits 2 and then 3, which gives `[0, 0, -1, -1, 4, 4]`. The table maps 0 to 0, 1 to 1, 4 to 2, and 5 to 3. The surviving parents 0, 0, 4, 4 become 0, 0, 2, 2. The source prints exactly these four values. Its rules also ask for the suffix, so the full answer is `[0, 0, 2, 2, -1, -1]`.

**Why it is optimal:** Any correct part 1 must read at least $n - 1$ entries in the worst case. Take the input where every node is a root. Suppose the algorithm never reads the entry of some node $i$ other than the target. Changing that entry to the target makes $i$ a child of the target, so the correct output at $i$ changes from $i$ to $-1$. The algorithm sees no difference, so it is wrong on one of the two inputs. This gives $\Omega(n)$ time, and the solution takes $O(n)$. The $O(n)$ extra memory is not claimed to be a minimum, and Variant E removes it for part 2.

**Complexity:** Marking takes $O(n)$ time and $O(n)$ extra space, because each node enters one child list and is marked once. Compaction takes $O(n)$ time and $O(n)$ space for the table. The input checks also take $O(n)$. In an interview I would state them and write the core first.

**Variants:**

- **Variant A (survivors only):** This is the same code without the suffix. `compact_forest` calls it and pads the result.
- **Variant B (many targets):** Put all targets on the stack at the start and skip a node that is already marked. The time is $O(n + k)$ for $k$ targets. One traversal per target could cost $O(nk)$ if it did not stop at marked nodes, or if it rebuilt the child lists each time.
- **Variant C (parents come first):** One left-to-right pass is enough. A node is deleted when it is the target or when its parent's result is already `-1`. The parent's result is final because the parent comes earlier. This needs $O(1)$ memory beyond the output. It gives wrong answers when a child can come before its parent, so the code checks the order.
- **Variant D (node data):** Filter the payload with the same live test and in the same order. In a real system, all the columns must move together.
- **Variant E (limited memory):** Pack two numbers into each live slot, in the form `own_new_index * n + parent`. The first pass adds the new index. The second pass replaces the old parent with the parent's new index and keeps the high part. The third pass slides the low parts left. The time is $O(n)$ with a constant number of extra variables. In Java or C++ the slots must hold values up to $n^2 - 1$, so a 32-bit slot overflows when $n > 46340$. Use a 64-bit array there. In Python the larger integers use some extra memory while the function runs.

**Follow-ups:**

- **Follow-up 1 (why shifting is not enough):** Shifting gives `[0, 0, 4, 4]` on the source example. Old node 4 now sits at index 2, but its entry says 4, so it no longer looks like a root. Index 4 is also a deleted slot now.
- **Follow-up 2 (recursion and depth):** The recursive form is short:

  ```python
  def mark(node):
      result[node] = -1
      for child in children[node]:
          mark(child)
  ```

  Python's default recursion limit is 1000, so this raises `RecursionError` on a chain of a few thousand nodes. The explicit stack uses heap memory and handles a chain of 50,000 nodes in the tests. Visiting order does not matter here, so a queue works equally well.
- **Follow-up 3 (tests):** I test a leaf, a root with descendants, one whole tree among several, every node, a single node, a parent stored after its child, and a deep chain. I assert that each surviving link lies inside the live prefix and that each surviving root points to itself. I also assert that each new link leads to the same old parent. A seeded random test compares everything with the brute force.
- **Follow-up 4 (many deletions over time):** Marking is cheap to repeat if the child lists are kept, because each node is marked only once. The total marking work over all deletions is then $O(n)$. Compaction costs $O(\text{array length})$ each time, so I would delay it until at least half of the slots are `-1`. I would also drop the `-1` suffix after each compaction, so every dead slot is new. The cost is then at most a constant times the number of nodes deleted since the last compaction. The price is up to twice the memory. The child lists must be rebuilt or translated after each compaction.
- **Follow-up 5 (outside references):** An index saved before compaction may now name another node or an empty slot. One fix is to return `old_to_new` so that callers can translate. A second fix is to give each node a permanent id and keep a map from id to index. Callers then store only the id.

**Pitfalls:**

- A root appears in its own child list if you do not skip the self link. A traversal without a visited check then never ends when the target is a root.
- A negative target such as `-1` silently selects the last node in Python, so check the range first.
- A single left-to-right marking pass is wrong when a child can come before its parent.
- Filling `old_to_new` and translating in the same pass fails for the same reason.
- Overwriting entries while you still need the old parents corrupts the result. Read from the input and write to a copy.
- The value `old_to_new[-1]` is a valid lookup in Python, so skip deleted entries before you translate.

**How to say it in the interview:**

1. "The index is both the position and the name of a node. A root points to itself. I want to confirm whether you want the `-1` suffix or only the survivors."
2. "The brute force walks up from every node, which is quadratic on a chain. The links point up and deletion moves down, so I will invert them once."
3. "I start a stack at the target, mark each node, and push its children. I use a stack because a chain could exceed the recursion limit."
4. "For part 2, I first number the survivors in order. Then I translate each parent through that table. I need two passes because a parent can come after its child."
5. "On the example, the survivors 0, 1, 4 and 5 become 0 to 3, so the result is 0, 0, 2, 2 and then two `-1` slots."
6. "Both parts take linear time and space. I would test a leaf, a full tree, every node, and a deep chain. If memory matters, I can compact in place."
