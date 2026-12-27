# s044: Solution

**Clarifying questions:**

- Does the root level count as left to right? The source says that the first level does, so the second level is the first one that reads from right to left.
- Do you want one list per level or one flat list? The source groups the values by depth, so I return one list per level.
- Can the tree be empty? I return an empty list in that case.
- Can values repeat? They can, because the order depends on position and never on the value.
- How deep can the tree be? The usual limit is 2000 nodes. A chain of that size is already deeper than Python's default recursion limit of 1000, so I want an iterative method.

**Brute force:** Record the path from the root for every node, as a sequence of 0 for left and 1 for right. The path length is the level. Sort the nodes of each level by path, and flip every second level. The paths can take $O(n^2)$ space on a chain of $n$ nodes. A sort makes $O(n \log n)$ comparisons, and each one can read $O(n)$ steps, so $O(n^2 \log n)$ bounds the sorting time. The test file uses this idea as its reference.

**Optimal approach:** The key insight is that the direction affects only the output. The search itself can go from left to right on every level.

1. Keep a queue that starts with the root.
2. Read the length of the queue. This is the size of the current level.
3. Take that many nodes from the front. Add the left child and then the right child of each node to the back.
4. Write each value to the back of a deque on a left-to-right level, and to its front on a right-to-left level.
5. Turn the deque into a list, append it to the result, flip the direction and repeat until the queue is empty.

The queue holds each level in left-to-right order by induction. The first level holds only the root. If a level is in order, all children of an earlier node lie to the left of all children of a later node. Each node also adds its left child before its right child, so the next level is in order too. Writing an ordered level to the front of a deque gives its mirror image, which is the order that the right-to-left levels need.

**Why it is optimal:** The output holds all $n$ values, so any algorithm needs at least $n$ steps to write it. This method takes $O(n)$ time, so no method can beat it by more than a constant factor. This argument covers time only. I make no such claim about working memory.

**Complexity:** Here $n$ is the number of nodes, and $w$ is the largest number of nodes in one level.

| Function | Time | Extra space without the output |
|---|---|---|
| `zigzag_level_order` | $O(n)$ | $O(w)$ |
| `zigzag_level_order_alternate` | $O(n)$ | $O(w)$ |
| `zigzag_from_array` | $O(m)$ for an array of $m$ entries | $O(m)$, because it builds the tree |
| `zigzag_values` | $O(n)$ for the whole stream | $O(w)$ |
| `zigzag_level_order_nary` | $O(n)$ | $O(w)$ |

Each write to either end of a deque takes $O(1)$ time. The third variant reverses a copy of every second level, and each value takes part in at most one reversal, so the bound is the same. In a perfect binary tree, where every level is full, $w$ is about $n/2$.

**Variants:**

1. **Two alternating stacks (from the source):** `zigzag_level_order_alternate` pops the current level from one stack and pushes the children onto the other. Popping returns nodes in the opposite order of the pushes. On a left-to-right level I push the left child and then the right child, so the next level comes out from right to left. On a right-to-left level I push the right child first. The two stacks swap roles after each level.
2. **One flat stream:** `zigzag_values` uses the same two stacks and yields each value as soon as its node is popped. One single `next` call takes $O(1)$ time apart from list growth, because moving to the next level only swaps references.
3. **Any number of children:** `zigzag_level_order_nary` keeps each level as a list in left-to-right order and reverses a copy of the values on every second level. I check the new level for `None`, because a bad child list would otherwise fail later with an unclear error.

**Hand trace of the two stacks:** The tree is `[1,2,3,4,5,6,7]`, and the top of each stack is on the right.

| Level | Stack at the start | Values read | Push order | Next stack |
|---|---|---|---|---|
| 1, left to right | 1 | 1 | left, right | 2, 3 |
| 2, right to left | 2, 3 | 3, 2 | right, left | 7, 6, 5, 4 |
| 3, left to right | 7, 6, 5, 4 | 4, 5, 6, 7 | left, right | empty |

**Follow-ups:**

1. **Two stacks:** Variant 1 is the answer, and the table above is the trace that I would draw. The push order must change because a stack hands back its nodes in reverse. To read the next level from right to left, the rightmost node must be on top, so it is pushed last. To read it from left to right, the leftmost node must be on top. The cost stays at $O(n)$ time and $O(w)$ memory. I prefer the queue version, because its search never changes direction and is harder to get wrong.
2. **No reversal:** The deque in the base solution already avoids it, and so do the two stacks. Another way is to allocate a list of the level's length and write value `i` to slot `size - 1 - i` on a right-to-left level. All of these keep the $O(n)$ bound.
3. **A chain of a million nodes:** The code uses loops, so it does not reach the recursion limit. Each level holds one node, and the working memory is constant without the output. The output itself holds a million one-element lists, so the flat stream is better if the caller does not need groups. My tests run a chain of 50,000 nodes.
4. **Depth-first walk:** Visit the nodes in preorder and pass the depth along. Append each value to the list of its depth, because preorder reaches the nodes of one level from left to right. Reverse every odd list at the end. The time stays $O(n)$. The working memory becomes $O(h)$ for height $h$, which helps on wide and shallow trees. The recursive form fails on deep trees in Python, so I would use an explicit stack there. This walk also cannot return the first levels early.
5. **A level that does not fit in memory:** Write each level to a file of node records in left-to-right order. Read the file forward in blocks to write the file for the next level. For the output, read the same file forward on a left-to-right level, and read its blocks from the last to the first on a right-to-left level. Memory then needs only a few blocks. The slow part is fetching the children, which can need one random read per node. Storing the tree in level order turns most of those into sequential reads.
6. **Start from the right:** Set the first value of the direction flag to `False`. Only the output direction of each level changes, and the search stays the same.

**Pitfalls:**

- Reversing the nodes of a level, and not only their values, breaks the next level. Its children are then collected in the wrong order.
- In the two-stack method, pushing the children in the same order on every level gives a wrong result from the third level on.
- The check `if node.val` or `if value` drops the value 0. I compare with `None`.
- An empty tree must return `[]` and never `[[]]`.
- With a single queue, the level size must be read before the inner loop starts, because the queue grows inside the loop.
- `list.pop(0)` shifts every remaining element. Use a `deque`.

**How to say it in the interview:**

1. "I will confirm two rules first. The root level reads left to right, and an empty tree returns an empty list."
2. "I will walk the tree level by level with a queue, and the queue always holds a level from left to right. Only the end where I write each value changes."
3. "This visits each node once, so it takes linear time. The extra memory is the widest level."
4. I write the loop. I read the level size before the inner loop starts, and I name the direction flag clearly.
5. "I will trace the tree 3, 9, 20, 15, 7. The levels are 3, then 9 and 20, which I write as 20 and 9, and then 15 and 7." Then I run the empty tree and a one-sided tree.
6. "With two stacks, the push order flips on every level, because a stack reverses what it receives." I draw three levels before I write that version, because the third level shows a wrong push order.

**Honest note:** The source gives a short statement and the two-stack follow-up. The interviewer's exact wording, the signature and the limits are unknown. The other follow-ups are my guesses. The usual example for LeetCode 103 agrees with the code.
