# p048: Solution

**Clarifying questions:**

- Does the root level count as left to right? I assume yes, so the second level is the first one that reads from right to left.
- Do you want one list per level or one flat list? The standard form asks for one list per level.
- Can the tree be empty? I return an empty list in that case.
- Can values repeat? They can, because the order depends on position and never on the value.
- How deep can the tree be? The usual limit is 2000 nodes. A chain of that size is already deeper than Python's default recursion limit of 1000, so I want an iterative method.

**Brute force:** Record the path from the root for every node, as a sequence of 0 for left and 1 for right. The path length is the level. Sort the nodes of each level by path, and flip every second level. The paths can take $O(n^2)$ space on a chain of $n$ nodes. A sort makes $O(n \log n)$ comparisons, and each one can read $O(n)$ steps, so $O(n^2 \log n)$ bounds the sorting time. The test file uses this idea as its reference.

**Optimal approach:** The key insight is that the direction affects only the output. The search itself can go from left to right on every level.

1. Keep a list `row` with the nodes of the current level, from left to right.
2. Copy the values of `row` into a new list.
3. Reverse that copy if the level reads from right to left, and append it to the result.
4. Build the next row from the left and right child of each node, in the order of `row`.
5. Flip the direction and repeat until the row is empty.

The row stays in left-to-right order by induction. The first row holds only the root. If a row is in order, all children of an earlier node lie to the left of all children of a later node. Each node also adds its left child before its right child, so the next row is in order too.

**Why it is optimal:** The output holds all $n$ values, so any algorithm needs at least $n$ steps to write it. This method takes $O(n)$ time, so no method can beat it by more than a constant factor. This argument covers time only. I make no such claim about working memory.

**Complexity:** Here $n$ is the number of nodes, and $w$ is the largest number of nodes in one level.

| Function | Time | Extra space without the output |
|---|---|---|
| `zigzag_level_order` | $O(n)$ | $O(w)$ |
| `zigzag_from_array` | $O(m)$ for an array of $m$ entries | $O(m)$, because it builds the tree |
| `zigzag_values` | $O(n)$ for the whole stream | $O(w)$ |
| `zigzag_level_order_nary` | $O(n)$ | $O(w)$ |

The reversals do not change the bound, because each value takes part in at most one of them. In a full binary tree, $w$ is about $n/2$.

**Variants:**

1. **One flat stream:** `zigzag_values` uses two stacks, one for the current level and one for the next. Popping a stack returns the nodes in the opposite order of the pushes. On a left-to-right level I push the left child and then the right child, so the next level comes out from right to left. On a right-to-left level I push the right child first. The caller gets each value as soon as its node is popped, and nothing is reversed. One single `next` call takes $O(1)$ time here, because moving to the next level only swaps two references.
2. **Any number of children:** `zigzag_level_order_nary` uses the same loop and reads the child list from first to last. I check the new row for `None`, because a bad child list would otherwise fail later with an unclear error.

**Follow-ups:**

1. **No reversal:** The two-stack method above does this, and grouping its values by level is a small change. Another way is to allocate a list of the row's length and write value `i` to slot `size - 1 - i` on a right-to-left level. A `deque` with `appendleft` also works. All of these keep the $O(n)$ bound, so I would pick the version that is easiest to read.
2. **A chain of a million nodes:** The code uses loops, so it does not reach the recursion limit. Each row holds one node, and the working memory is constant without the output. The output itself holds a million one-element lists, so the flat stream is better if the caller does not need groups. My tests run a chain of 50,000 nodes.
3. **Depth-first walk:** Visit the nodes in preorder and pass the depth along. Append each value to the list of its depth, because preorder reaches the nodes of one level from left to right. Reverse every odd list at the end. The time stays $O(n)$. The working memory becomes $O(h)$ for height $h$, which helps on wide and shallow trees. The recursive form fails on deep trees in Python, so I would use an explicit stack there. This walk also cannot return the first levels early.
4. **A level that does not fit in memory:** Write each level to a file of node records in left-to-right order. Read the file forward in blocks to write the file for the next level. For the output, read the same file forward on a left-to-right level, and read its blocks from the last to the first on a right-to-left level. Memory then needs only a few blocks. The slow part is fetching the children, which can need one random read per node. Storing the tree in level order turns most of those into sequential reads.
5. **Start from the right:** Set the first value of the direction flag to `False`. Only the output direction of each level changes, and the search stays the same.

**Pitfalls:**

- Reversing the row of nodes itself breaks the next level, because its children are then collected in the wrong order. I reverse only the copied values.
- In the two-stack method, pushing the children in the same order on every level gives a wrong result from the third level on.
- The check `if node.val` or `if value` drops the value 0. I compare with `None`.
- An empty tree must return `[]` and never `[[]]`.
- With a single queue, the level size must be read before the inner loop starts, because the queue grows inside the loop.
- `list.pop(0)` shifts every remaining element. Use a `deque`, or build a new row as I do.

**How to say it in the interview:**

1. "I will confirm two rules first. The root level reads left to right, and an empty tree returns an empty list."
2. "I will walk the tree level by level, and I will keep every row in left-to-right order. Only the output of every second row is reversed."
3. "This visits each node once, so it takes linear time. The extra memory is the widest level."
4. I write the loop, and I name the direction flag clearly.
5. "I will trace the tree 3, 9, 20, 15, 7. The rows are 3, then 9 and 20, which I print as 20 and 9, and then 15 and 7." Then I run the empty tree and a tree with a missing child.
6. "If you want no reversal or a stream of values, I can use two stacks. I would keep this version unless you need that." This round had two problems, so I finish quickly and leave time for the second one.

**Honest note:** The report gives only the problem number, so the interviewer's exact wording and any follow-ups are unknown. The usual example agrees with the code.
