# f030 solution: Delete a node from a forest stored as a parent array

**Clarifying questions:**

- What happens to the direct children of the deleted node? They could become roots, attach to the grandparent, or be deleted too. I would use root promotion if the interviewer has no preference.
- Must the survivors keep their relative order? I assume yes, so each number above the deleted one drops by one.
- Do you want a new array, or may I change the input? I return a new array.
- Can a parent have a higher number than its child? I assume yes, because the prompt gives no ordering.
- Is the node number valid? I raise an error if it is not, because Python accepts a negative index and would read the wrong entry without a warning.

**Brute force:** Write the list of surviving old numbers. For each survivor, decide its new parent in the old numbering, and then search the list for the position of that parent. Each search costs $O(n)$, so the total is $O(n^2)$ time and $O(n)$ space. The tests use this version as the reference.

**Optimal approach:** The search is not needed, because the new number of an old node is known directly. Let $d$ be the deleted node. A survivor $x$ gets the new number $f(x) = x$ when $x < d$, and $f(x) = x - 1$ when $x > d$.

Go through the nodes once and skip $d$. For each survivor $i$ do two steps in this order:

1. Repair the parent in the old numbering. If `parent[i] == d`, the parent becomes $i$ itself. Otherwise it stays the same.
2. Apply $f$ to the repaired parent and append the result.

The order of the steps is the key insight. All decisions use the old numbers, and the translation happens once at the end. A root needs no special case, because its parent is itself and $f$ sends both to the same new number.

Here is the trace of deleting root 0 from `[0, 0, 0, 1, 2]`:

| old node | old parent | repaired parent (old number) | new parent |
|---|---|---|---|
| 1 | 0 | 1 | 0 |
| 2 | 0 | 2 | 1 |
| 3 | 1 | 1 | 0 |
| 4 | 2 | 2 | 1 |

The result is `[0, 1, 0, 1]`.

**Why it is optimal:** Suppose $n \ge 3$ and every node is a root. Suppose an algorithm answers without reading `parent[i]` for some survivor $i$. Change that entry to another survivor $j$. The array is still a valid forest, but the correct output is now different at the position of $i$. The algorithm cannot see the change, so it is wrong on one of the two inputs. It must therefore read $n - 1$ entries in the worst case, which gives $\Omega(n)$ time. The single pass matches this bound.

**Complexity:** The base function takes $O(n)$ time. The core loop needs $O(1)$ memory beyond the output. The code also checks that the input is a valid forest, which takes $O(n)$ time and $O(n)$ memory. You can leave that check out in the interview, because the input is guaranteed valid.

**Variants:**

- **Variant A, attach to the grandparent:** Only the repair step changes. A child of $d$ gets `parent[d]` when $d$ is not a root, and becomes a root when $d$ is one. The cost stays $O(n)$ time.
- **Variant B, delete the subtree:** Build the lists of children, mark everything below $d$ with an explicit stack, and then renumber the survivors. The parent of a survivor also survives, so no repair is needed. This takes $O(n)$ time and $O(n)$ space.
- **Variant C, several nodes with root promotion:** One subtraction is no longer enough, so build an array `new_id` with a running count of survivors. A survivor whose parent is marked becomes a root. This takes $O(n + k)$ time for $k$ given numbers.
- **Variant C, several nodes with ancestry kept:** A deleted node may have a deleted parent, so walk up until a survivor appears. Store the answer for every deleted node on the walk. Each deleted node is then walked through once, and the total stays $O(n + k)$. Without the stored answers, a long deleted chain with many children at its lower end can cost $O(n^2)$.
- **Variant D, change the list itself:** Use a read position and a write position. The write position is never ahead of the read position, so no unread entry is overwritten. The last slot is removed at the end. This takes $O(n)$ time and $O(1)$ extra space.

**Follow-ups:**

1. **One sentence for the child rule:** "When I delete a node, should its direct children become roots, move up to its parent, or be deleted with it?" Then I say which rule I will code and keep the repair in one line so that it is easy to change.
2. **Checking the input:** First check that each entry is an integer from 0 to $n - 1$. Then follow parents from each node and mark the nodes on the current walk. Meeting a node of the current walk again means there is a cycle, so the input is invalid. Nodes that are known to reach a root stop later walks, so the check is $O(n)$. The code is `is_valid_forest`.
3. **Many deletions over time:** Keep the old numbers stable and mark a deleted node with a flag. Under root promotion, a node is a root if it is its own parent or if its parent is flagged. One deletion and one parent lookup then cost $O(1)$ each. Renumber everything in one $O(n)$ pass when a compact array is needed. If ancestry is kept, use a union-find structure with path compression to jump over flagged nodes to the nearest survivor. If all deletions are known in advance, Variant C does them in one pass.
4. **Old numbers held by the caller:** Return the `new_id` array as well, with $-1$ for deleted nodes. For a single deletion, the caller can compute the new number by subtracting one from every number above $d$. Stable identifiers in a separate column are the safer design when many callers hold numbers.
5. **Any numbering allowed:** Move the last node into slot $d$, so only one node changes its number. The children of $d$ and the children of the moved node still need new entries, and the parent array alone does not list them. One deletion therefore still scans the array. With a set of children per node, the cost falls to $O(1 + c_d + c_m)$ expected time, where $c_d$ and $c_m$ are the two child counts.
6. **First tests:** I would test a root with two children, a leaf, the only node, a forest with several roots, and an entry above the deleted number. I would add a child of node $d + 1$, because it catches the wrong step order. Then I would compare random small forests with the brute force.

**Pitfalls:**

- Shifting the numbers first and checking for $d$ afterwards is wrong. Old node $d + 1$ now has the number $d$, so its children look like children of the deleted node. For `[0, 0, 2, 2]` with node 1 deleted, the right answer is `[0, 1, 1]`, and the wrong order gives `[0, 1, 2]`.
- A promoted child must point to its own new number. Its old number is wrong when the child comes after $d$.
- Removing the entry with `del parent[d]` handles the positions but leaves the stored values unshifted.
- Comparing with `>=` in place of `>` does no harm in the base version, because a repaired parent never equals $d$. Relying on that hides a missed repair, so use `>`.
- Several deletions done one by one must go from the highest number to the lowest, or the later numbers point to the wrong nodes.
- Recursion on a long chain exceeds the default Python limit of 1000, so Variant B uses a stack.

**How to say it in the interview:**

1. "Each entry is a parent number, and a root points to itself. Before I code, should the children of the deleted node become roots?"
2. "The tree part is small. The care goes into the numbers, because every node after the deleted one moves down by one."
3. "I will repair parents in the old numbering first, and translate to the new numbering once at the end."
4. "Let me trace a root with two children by hand." Then I write the small table above.
5. "This is one pass, so it takes $O(n)$ time. The output has $n - 1$ entries, and each one depends on an input entry that I must read."
6. "I will run a leaf, the only node, several roots, and a parent number above the deleted one. If you prefer the grandparent rule, only the repair line changes."

**Source notes:** The source page gives no worked example, so there is no source example to dispute. The edge cases in the first tests come from its list, and the test for a child of node $d + 1$ is ours.
