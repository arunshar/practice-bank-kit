# g025 solution: Binary tree level-order traversal with a trie follow-up

**Clarifying questions:**

- Is the input a built tree root, or the level-order array itself? (Assume a root, and offer to write the array-to-tree helper.)
- Should an empty tree return an empty list? (Yes.)
- Can values repeat, and does that matter? (They can repeat, and grouping depends only on position.)
- Is the tree possibly very deep, such as a 2000-node chain? (Yes, so avoid deep Python recursion.)
- Do you want a specific variant, such as zigzag or bottom-up order? (Ask, and mention that each one is a small change.)

**Brute force:** Compute the height $h$ of the tree. For each depth $d$ from 0 to $h-1$, walk the whole tree and collect the nodes at depth $d$ from left to right. Each walk visits up to all $n$ nodes, so time is $O(n \cdot h)$, which is $O(n^2)$ for a chain. Extra space is $O(h)$ for the recursion.

**Optimal approach:** Use breadth-first search with a queue. Put the root in the queue. At the top of each loop, the queue holds exactly one full level, so record its length $k$. Pop $k$ nodes, append each value to the current level list, and push each node's left child and then its right child. After the $k$ pops, append the level list to the result. The key insight is that a FIFO queue naturally finishes every node at depth $d$ before it starts depth $d+1$, and the size snapshot tells you where one level ends.

The reporter's depth-first version is also correct. A preorder walk (node, then left, then right) reaches the nodes of any one depth in left-to-right order. Pass the depth down, and create a new inner list when the depth equals the current number of lists. The code in `solution.py` runs this walk with an explicit stack, so a 2000-node chain cannot hit Python's recursion limit.

**Why it is optimal:** Every value must appear in the output, so any correct algorithm reads all $n$ nodes and writes $n$ values. That gives a lower bound of $\Omega(n)$ time, and BFS matches it. The output itself takes $\Theta(n)$ space, so the $O(w)$ queue (with $w$ the maximum level width) adds nothing to the asymptotic cost.

**Complexity:** Time is $O(n)$ because each node is pushed and popped once. Extra space is $O(w)$ for the queue, where $w \le \lceil n/2 \rceil$ on the last level of a complete tree. The depth-first version uses $O(h)$ stack space instead, which is better for wide, shallow trees and worse for deep, narrow ones.

**Variants:**

- **Bottom-up order:** Run the same BFS and reverse the list of levels at the end. You can also insert each level at the front of a deque. Cost stays $O(n)$.
- **Zigzag order:** Run the same BFS and reverse every odd-indexed level. A deque that appends to the left on odd levels avoids the extra pass, but the cost is $O(n)$ either way.
- **Right side view:** Keep only the last value popped in each level. The depth-first form visits right before left and records the first node seen at each new depth.
- **Level averages:** Keep a running sum and count per level and divide at the end of the level. Use a float result, and note that Python integers cannot overflow, while Java or C++ would need a 64-bit sum.
- **Recursive version:** Use preorder with a depth argument as described above. Its output matches BFS exactly.

**Follow-ups:**

1. **What a trie is:** A trie stores strings as paths from a shared root, with one edge per character and a flag on nodes that end a word. Insert, exact search and prefix check each walk at most $L$ edges for a key of length $L$, so each costs $O(L)$, independent of how many words are stored. Exact search needs the end flag, while a prefix check only needs the path to exist.
2. **Level-order traversal of a trie:** A trie is a rooted tree, so the same BFS works. Depth $d$ equals string length $d$, so BFS returns stored words grouped by length, shortest first. Sorting children at each node makes each length group alphabetical. This is the direct link between the coding question and the trie follow-up, and `Trie.words_by_level` implements it.
3. **Autocomplete:** Walk the prefix in $O(P)$ time. If the walk fails, return nothing. Otherwise run DFS from that node to list every word below it, which costs $O(P + S)$ for $S$ total output characters. For a top-$k$ suggestion list, store a small sorted list of the best $k$ words at each node, which trades memory for $O(P)$ queries.
4. **Trie versus hash set:** A hash set answers exact lookups in expected $O(L)$ time and uses less memory. A trie wins when you need prefix queries, sorted iteration, or longest-prefix matching, as in routing tables and spell checkers. A trie's memory cost is one node per distinct prefix, plus child-map overhead. A compressed trie (radix tree) merges single-child chains to cut that cost.
5. **Why the recursive code was called "not optimal":** It has the same $O(n)$ time as BFS. The real costs are Python's default recursion limit of about 1000 frames, which a 2000-node chain exceeds, and function-call overhead. An explicit stack or the BFS queue removes the depth risk. Say this plainly when asked, because it shows that you know the asymptotic cost and the practical limits apart.

**Pitfalls:**

- Reading `len(queue)` inside the inner loop condition breaks level boundaries, because the queue grows as children are pushed. Snapshot the size first.
- Pushing the right child before the left child reverses each level.
- Building the tree from the array must skip children of missing nodes. The format does not list them, so a naive index formula like $2i+1$ misplaces nodes.
- An array that starts with `null` represents an empty tree.
- In the recursive form, visiting right before left reverses the level order.
- In the trie, forgetting the end-of-word flag makes `search("app")` return true after only `"apple"` was inserted.
- Inserting the same word twice must not create duplicates in traversal output.

**How to say it in the interview:**

1. Restate the task as "group values by depth, left to right," and confirm the empty-tree output and the input format.
2. Name the brute force (one walk per depth, $O(n \cdot h)$) in one sentence, and say BFS does it in one pass.
3. Explain the queue invariant: at the start of each round, the queue holds exactly one level, so a size snapshot marks the boundary.
4. Write the BFS, then dry-run it on `[3, 9, 20, null, null, 15, 7]` and show the queue after each level.
5. State $O(n)$ time and $O(w)$ space, and mention the depth-first alternative with $O(h)$ space and its recursion-limit risk.
6. Bridge to tries: a trie is a tree, so the same BFS lists stored words by length, and then cover insert, search and prefix costs.
