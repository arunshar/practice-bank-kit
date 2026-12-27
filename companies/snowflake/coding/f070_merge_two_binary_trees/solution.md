# f070: Merge two binary trees, solution

The source gave only the title, so this answer follows the standard form of the problem. The standard example `[1,3,2,5]` plus `[2,1,3,null,4,null,7]` gives `[3,4,5,5,4,null,7]`, and the code confirms it.

**Clarifying questions:**

- May I change the input trees, or must they stay as they are?
- If they must stay, may the result share nodes with them, or do you want a full copy?
- Can either tree be empty?
- How deep can a tree be? A chain of $10^5$ nodes breaks plain recursion in Python.
- Do nodes match by position only, and is the rule for two values their sum?

**Brute force:** List every position in either tree as a path of left and right steps. For each path, walk down from both roots, add the values that exist, and place a node in the result. Each position costs a walk of up to $h$ steps, so the time is $O((n + m) \cdot h)$. Here $n$ and $m$ are the tree sizes and $h$ is the larger height. On a chain this is quadratic.

**Optimal approach:** Walk both trees at the same time. The key insight is that a pair of nodes at one position leads directly to the pairs at the two positions below it. The left children form one pair and the right children form the other, so no walk ever restarts at a root.

1. Make the output root from the two input roots.
2. Keep a stack of entries. Each entry holds an output node and the two input nodes at its position, and one of the inputs may be missing.
3. Pop an entry, build its left and right output children, and push each child that exists.
4. Stop when the stack is empty.

The recursive version is shorter, and it is a good first draft in the interview:

```python
def merge(a, b):
    if a is None and b is None:
        return None
    return TreeNode(
        (a.val if a else 0) + (b.val if b else 0),
        merge(a.left if a else None, b.left if b else None),
        merge(a.right if a else None, b.right if b else None),
    )
```

It fails in Python near a depth of 1000, so `solution.py` uses the stack.

**Why it is optimal:** The base function must return a tree that shares no node with the inputs. Let $u$ be the number of positions that at least one tree fills. Any correct program has to create $u$ nodes, and $u \ge \max(n, m) \ge (n + m)/2$. The time is therefore $\Omega(n + m)$, and the walk matches it because it handles each of the $u$ positions once.

**Complexity:** The time is $O(n + m)$. The result holds $u \le n + m$ nodes. The stack holds at most one waiting entry per level plus the newest one, so the extra space is $O(h)$. That is $O(n + m)$ in the worst case of a chain-like tree.

**Variants:**

1. **Inputs may be changed:** `merge_trees_in_place` adds the second value into the first node. It visits only positions that both trees fill. When the first tree has no child at some place, it takes over the whole subtree of the second tree with one link. When the second tree has no child there, nothing needs to be done. With $c$ common positions the time is $O(c)$, and $c \le \min(n, m)$. The stack needs space up to the height of the common part. A program must read both values at every common position, because a change to either one changes the answer. So $\Omega(c)$ is a lower bound, and the variant meets it.
2. **Many trees:** `merge_many_trees` keeps one group of input nodes per position. Every input node belongs to exactly one group, so the time is $O(N + k)$ for $N$ nodes in $k$ trees. The groups on the stack hold each input node at most once, so the extra space is $O(N)$ in the worst case.

**Follow-ups:**

1. **A chain of $10^5$ nodes:** The recursive version raises `RecursionError`. The stack version works, and the tests run it on such a chain. Raising the recursion limit is a weak fix, because very deep recursion can also exhaust the memory of the thread stack in some Python versions.
2. **Sharing nodes with the inputs:** Create new nodes only where both trees have a node, and link to the existing subtree elsewhere. The time and the new memory drop from $O(n + m)$ to $O(c)$. The risk is that a later change to an input also changes the result. This is safe when nodes are never changed after creation, and that is how persistent data structures work.
3. **A different rule:** Pass a function `combine(x, y)` and call it only where both nodes exist. Do not feed it a default of 0 for a missing node, because the maximum of 0 and -3 is 0, but the right answer is -3. The sum can use 0 because adding 0 changes nothing.
4. **Many trees and the order:** The sum of integers does not depend on the order, so any order gives the same tree. The cost can differ. Suppose that `merge_trees` is applied one tree after another. It then copies the growing result every time, and that can cost $O(k \cdot u)$ for a merged tree of $u$ nodes. The group version reads each node once. Repeated use of `merge_trees_in_place` also costs $O(N + k)$, but it consumes the inputs. Merging partial results on several workers is possible because the sum is associative.
5. **Trees in tables:** Store each node as `(path, val)`, where `path` is a string such as `LRL` and the root has the empty string. A merge then needs no walk at all:

   ```sql
   SELECT path, SUM(val) AS val
   FROM (
       SELECT path, val FROM first_tree
       UNION ALL
       SELECT path, val FROM second_tree
   ) AS both_trees
   GROUP BY path;
   ```

   I ran this query in SQLite on the standard example and it gave the expected rows. It uses only common SQL, and I did not run it in Snowflake or PostgreSQL. `UNION ALL` matters, because plain `UNION` would drop one of two equal rows and lose part of a sum. The paths of a chain take quadratic space in total, so this layout suits trees of modest depth. If a table stores `id` and `parent_id`, a recursive query has to compute the paths first.

**Pitfalls:**

- Stopping when one node is missing drops the rest of the other tree.
- A test such as `if a.val` treats a real node with the value 0 as missing. Test the node itself.
- Returning a subtree of an input looks harmless, but it shares nodes. Say so, or make a copy.
- The in-place version must not push a pair with a missing node, and it must not use the second tree afterwards.
- Matching nodes by value is wrong, because only the position counts.

**How to say it in the interview:**

1. "I line the trees up at their roots. Where both have a node I add the values, and where one has a node I keep it. Let me draw a small example."
2. "First I want to check whether I may change the inputs, and whether the result may share nodes with them."
3. "I walk both trees together. One pair of nodes gives me the pair of left children and the pair of right children."
4. "Here is the short recursive version. I will switch to a stack because a deep tree would pass the recursion limit in Python."
5. "Each position is handled once, so the time is linear in the total size, and the stack grows only with the height."
6. "I will test two empty trees, one empty tree, children on opposite sides, and a value of zero. If changing the inputs is allowed, I only need to visit the common part."
