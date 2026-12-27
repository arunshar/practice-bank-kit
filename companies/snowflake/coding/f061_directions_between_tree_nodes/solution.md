# Solution for f061: Step-by-step directions between two binary tree nodes

The source tags this question as a tree problem with depth-first search and tree traversal.

**Clarifying questions:**

- Is the output a string of `L`, `R` and `U`? I assume yes, because the short source summary does not show the output.
- Are both targets in the tree? I assume yes, and I raise `ValueError` when one is missing.
- Can `start` equal `dest`? I return the empty string in that case.
- Do the nodes have parent links? The base problem has none.
- How deep can the tree be? I assume that it can be one long chain, so I avoid recursion.

**Brute force:** Treat the tree as an undirected graph. Add an edge labeled `U` from each child to its parent, and run a breadth-first search from `start`. Each queue entry carries the string of letters so far. The search visits each node at most once, but it copies a string at every node. A string has at most $2h$ letters, where $h$ is the height in edges, so the time is $O(n(h+1))$. The space has the same bound. On a chain this is $O(n^2)$. Storing one back pointer per node removes the copying and gives $O(n)$, but the search still needs the extra graph.

**Optimal approach:** The key insight is that two walks from the root tell you everything. Write down the `L` and `R` moves from the root to `start`, and do the same for `dest`.

1. The two move lists agree for some first part. That shared part leads from the root to the lowest common ancestor, which is the deepest node that has both targets at or below it.
2. The shared part is of no use to the walk, so remove it from both lists.
3. The rest of the `start` list goes down from the common ancestor to `start`. We walk it in the other direction, so each of its moves becomes one `U`.
4. The rest of the `dest` list is already in the right order, so append it unchanged.

For the example, the root reaches 3 by `LL` and reaches 6 by `RL`. No first letter is shared, so the answer is `UU` followed by `RL`.

The code visits each node once with an explicit stack. It stores the parent, the move and the depth for each value. It then follows the parents from each target up to the root and reverses the moves. The same visit checks that the values are exactly 1 to $n$.

**Why it is optimal:**

- **Correct walk:** A tree has exactly one path between two nodes that repeats no node. A shortest walk repeats no node, because cutting out the loop would make it shorter. So the shortest walk is this one path. Our walk goes up to the common ancestor and then down into a different branch, so it repeats no node and must be that path.
- **Time:** Any correct method needs $\Omega(n)$ time in the worst case. The values follow no order, so a target can be in the last node that the method reads. Before that read, the method cannot tell which of the unread nodes holds the target. The solution takes $O(n)$ time, so it matches this bound.

**Complexity:** The base solution takes $O(n)$ time and $O(n)$ extra space. The space holds one record per node. The answer has at most $2h$ letters.

**Variants:**

- **Parent links:** Build the list of nodes from each target up to its root. If the two roots differ, the nodes are in different trees. Remove shared nodes from the root end of both lists. Each remaining node on the `start` side gives one `U`. Each remaining node on the `dest` side gives `L` or `R`, read from the top down. This takes $O(h+1)$ time and space, and it does not read the rest of the tree.
- **Many questions about one tree:** Build the parent, move and depth records once in $O(n)$. For each pair, move the deeper of the two nodes up until they meet. A move on the `start` side adds a `U`. A move on the `dest` side records the letter, and these letters are reversed at the end. When the depths are equal, either side can move, because two different nodes at the same depth both lie below the common ancestor. A query takes $O(d+1)$ time, where $d$ is the length of the answer. Writing the answer already takes $d$ steps, so this query cost cannot be improved by more than a constant factor.

**Follow-ups:**

1. **Why is there only one shortest walk?** A tree has exactly one path between two nodes that repeats no node. If there were two, their edges would contain a cycle, and a tree has none. The output is therefore unique, and there is no tie to break.
2. **What happens on a chain of $10^5$ nodes?** A plain recursive search fails, because Python's default recursion limit is 1000. The explicit stack handles it, and the tests cover chains of this size to the left and to the right. A recursive version that joins strings on the way up can also take $O(n^2)$ time, so I collect letters in a list.
3. **How do you reduce the extra memory when the tree is not deep?** Run a depth-first search that keeps only the current list of moves. Add a move when you enter a child and remove it when you leave. Copy the list when you reach a target. The space becomes $O(h+1)$ and the time stays $O(n)$. This version no longer detects repeated values without more memory.
4. **What changes when only the number of steps is needed for many pairs?** The answer is $depth(s) + depth(t) - 2 \cdot depth(a)$, where $a$ is the lowest common ancestor. Binary lifting stores the ancestors at distances $1, 2, 4, \dots$ for each node. It uses $O(n \log n)$ space and finds $a$ in $O(\log n)$ time. The full string still needs time proportional to its length.
5. **How would you extend it to nodes with any number of children?** Store the child's index as the move, and return a list of moves. A string would be ambiguous once an index has two digits. The shared-prefix step does not change.
6. **What changes for a binary search tree?** The order of the values shows which way each target lies. Go down from the root while both targets are on the same side. The node where they split is the common ancestor. This takes $O(h+1)$ time when both targets are known to be in the tree.

**Pitfalls:**

- Removing every equal letter is wrong. Only the shared first part goes. In the tree `[1,2,3,4,null,5]`, nodes 4 and 5 are reached by `LL` and `RL`, and the last `L` must stay.
- The shared-prefix loop must stop at the end of the shorter list. This happens when one target is an ancestor of the other.
- Swapping the two sides gives a valid walk from `dest` to `start`, which is the wrong direction.
- An array indexed by value would accept the label 0 or -1 without an error in Python. The code uses a dictionary and checks both targets.
- The dictionary treats `True` and `3.0` as the keys 1 and 3, so the code also checks the type.

**How to say it in the interview:**

1. "I will confirm the output letters, whether both values exist, and what to return when they are equal."
2. "The simple method is a breadth-first search over the tree with parent edges added. It works, but it needs an extra graph and it can copy long strings."
3. "The path has to go up to the lowest common ancestor and then down. So I will find the moves from the root to each target."
4. "I remove the shared first moves. What is left for the start becomes `U` moves, and what is left for the destination stays as it is."
5. "I will use an explicit stack, because the tree may be a long chain. The time is $O(n)$ and the space is $O(n)$."
6. "I will test the example, both ancestor cases, equal nodes, a missing value and a long chain."
