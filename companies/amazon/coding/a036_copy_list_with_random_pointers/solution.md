# a036: solution

The source gives only a two-sentence summary, with $O(n)$ time as the one stated limit and "hashmap" as a tag. It shows no examples, so there is no source example to check. The variants and follow-ups below are mine.

**Clarifying questions:**

- What differs from the public problem? The summary says "variant" but describes the usual list, so ask this first.
- Can values repeat? I assume yes, so I must compare nodes by identity.
- Can a random pointer be `None`, or point to its own node? I assume yes to both.
- Is every random target inside the list, and does the list end? I assume yes, and the main version raises an error otherwise.
- May I change the input for a short time, if I restore it? This decides whether the low-memory version is allowed.
- Should the values be copied too? I assume that only the nodes are copied.

**Brute force:** Copy the `next` chain first. Then, for each original node, scan the original list from the head to find the position $j$ of its random target, and walk $j$ steps in the copy. Each node can cost $O(n)$ steps, so the total is $O(n^2)$ time. The extra memory is $O(1)$ beyond the new nodes.

**Optimal approach:** The difficulty is that a random pointer can lead to a node whose copy does not exist yet. Even when the copy exists, we need a fast way to find it from the original node.

The key insight is to separate making the nodes from linking them. A hash map from each original node to its copy answers "where is the copy of this node?" in one lookup.

1. Walk the `next` chain. Make a bare copy of each node and store `copy_of[original] = clone`.
2. Go through the map. Set `clone.next = copy_of[original.next]` and `clone.random = copy_of[original.random]`, and leave `None` as it is.
3. Return `copy_of[head]`.

After step 1 every original node has exactly one copy, so each lookup in step 2 succeeds. Every pointer that step 2 writes comes from the map's values, so no pointer in the copy leads to an original node.

**Trace of the first example:** The input is `[(5, 2), (8, 1), (5, 0), (2, None)]`, with nodes A, B, C and D. Step 1 makes A', B', C' and D'. Step 2 sets `A'.random = C'`, `B'.random = B'` and `C'.random = A'`, and `D'.random` stays `None`. A and C both hold 5, but they are different keys because the map uses identity.

**Why it is optimal:** The output contains $n$ new nodes, and creating each one takes at least constant time. Any correct algorithm therefore needs $\Omega(n)$ time, and both linear versions match that bound. The low-memory version uses $O(1)$ extra memory, which cannot be improved by more than a constant factor.

**Complexity:**

| Version | Time | Extra memory beyond the copy |
|---|---|---|
| Brute force | $O(n^2)$ | $O(1)$ |
| `copy_random_list` | expected $O(n)$ | $O(n)$ |
| `copy_random_list_low_memory` | worst-case $O(n)$ | $O(1)$ |
| `copy_reachable` | expected $O(m)$ for $m$ reachable nodes | $O(m)$ |

The word "expected" comes from the hash map. The low-memory version has no hash map, so its bound holds in the worst case.

**Variants:**

- **Fixed extra memory:** `copy_random_list_low_memory` stores the map inside the list itself.
  1. Insert each copy right after its original, so `A -> B` becomes `A -> A' -> B -> B'`. The copy of any node `x` is now `x.next`.
  2. For each original, set `clone.random = node.random.next` when the random pointer is not `None`.
  3. Separate the two lists, which restores the original `next` pointers.
  - A loop in the `next` pointers would make step 1 run forever. The function therefore checks for a loop with a slow and a fast walker before it changes anything.
  - It cannot cheaply tell whether a random target is outside the list, so the caller must guarantee that.
- **Pointers without the list rules:** `copy_reachable` treats the nodes as a graph with at most two outgoing edges per node. It keeps the same map and a stack of nodes that still need linking. A node enters the map when it is first seen, so each node is copied once and loops end. This is the same idea as cloning a general graph (LeetCode 133).

**Follow-ups:**

1. **Which version to ship:** I would ship the hash map version. It never changes the input, it checks for malformed lists, and it is easier to review. I would use the low-memory version only when memory is a measured problem and one thread owns the list. That version changes the list during the call, so a concurrent reader would see copies mixed with originals. Concurrent writers are a problem for both versions, and they need a lock or an immutable snapshot.
2. **Saving to a file:** Pointers have no meaning outside the process, so replace each random pointer with the position of its target. `to_pairs` numbers the nodes in one walk and then writes `(value, position)` for each node. `from_pairs` creates all nodes first and then links them. Both take $O(n)$ time, expected for `to_pairs`. The loader must reject bad positions, because `nodes[-1]` in Python silently returns the last node.
3. **Testing depth:** Check four facts. The copy has the same values and the same random positions. No node object appears in both lists. The original pointers are the same objects as before the call. A change to the copy does not show in the original. A comparison of values alone would accept a function that returns `head`.
4. **Mutable values:** The copy and the original share the value objects, so a change inside a shared value shows in both lists. If the caller needs separate values, pass in a function that copies one value, and call it when each node is created.
5. **`copy.deepcopy`:** It handles loops and shared targets, because it keeps its own map of copied objects. It follows pointers recursively, so a long list exceeds Python's default recursion limit of 1000. It also copies the values, which may not be wanted. An interviewer will expect you to write the map yourself.

**Pitfalls:**

- Using the value as the map key breaks as soon as two nodes hold the same value.
- Giving the node class an `__eq__` method without `__hash__` makes the nodes unhashable in Python. A value-based pair of methods would merge different nodes with equal values.
- Copying `original.random` directly leaves the copy pointing into the original list.
- In the low-memory version, separating the lists in the same pass that sets the random pointers fails. A random pointer that leads backward would then find a node whose `next` is no longer its copy.
- In the low-memory version, the last copy has no following node, so `clone.next.next` needs a `None` check.
- A recursive solution fails on a long list in Python.

**How to say it in the interview:**

1. "I want to confirm the details. Values can repeat, random can be null or point to its own node, and I should not leave the input changed. Is anything different from the standard problem?"
2. "The simple way copies the chain and then finds each random target by scanning. That is quadratic, because I search again for every node."
3. "The problem is finding the copy of a given node. I will keep a map from each original node to its copy, and I will create all the nodes before I link any of them."
4. "Now I will write two passes. The first one creates the copies, and the second one translates both pointers through the map."
5. "Let me check it on three nodes with one self pointer and one backward pointer. I will also check the empty list."
6. "This takes expected linear time and linear extra memory. If memory matters, I can place each copy right after its original, and then the map is not needed. That changes the list for a short time, so I would do it only with a single owner."
