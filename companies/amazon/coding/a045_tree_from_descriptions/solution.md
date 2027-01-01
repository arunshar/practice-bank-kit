# a045: Solution

The source shows no worked examples, so there is no source answer to check. All the examples in question.md are mine, and the tests run each one.

**Clarifying questions:**

- Are the values unique? I assume that they are, so a value identifies one node.
- Do the descriptions form one valid tree, or can bad input give one child two parents? I assume valid input first and then offer a checked version.
- Can the descriptions arrive in any order? I assume that they can.
- What should an empty list return? I raise an error, because no root exists.
- How is the side encoded? I use 1 for left and 0 for right.

**Brute force:** Keep the nodes in a plain list. For each description, scan the list for the parent and for the child, and create the ones that are missing. To find the root, take each node and scan all descriptions to see whether it is ever a child. Let $n$ be the number of descriptions. A tree with $n$ distinct links has $n + 1$ nodes, so each scan costs $O(n)$. The build takes $O(n^2)$ time, and so does the root search. The space is $O(n)$ for the nodes.

**Optimal approach:** The key insight is that a description needs only two facts: which object stands for the parent, and which object stands for the child. A hashmap from value to node answers both in expected constant time.

1. For each description, get the parent node and the child node from the map. Create either one if it is missing.
2. Attach the child on the given side.
3. Add the child value to a set.
4. After the loop, return the one node whose value is not in the set.

The root is the only node without a parent, so its value is the only one that never appears as a child. The code waits until the loop ends, because a node that looks like a root now can get a parent in a later description.

**Why it is optimal:** Take an input that describes a chain, where every parent has exactly one child. Suppose that an algorithm returns an answer without reading one of the descriptions. Flip the side flag in that description. The input is still a valid tree, because the other side of that parent is empty, but the correct tree is now different. The algorithm gives the same answer for both inputs, so it is wrong on one of them. It must therefore read all $n$ descriptions of a chain, which takes $\Omega(n)$ time. The solution takes expected $O(n)$ time, so it matches this bound.

**Complexity:**

| Method | Time | Extra space |
| --- | --- | --- |
| Linear searches | $O(n^2)$ | $O(n)$ |
| Hashmap and set | $O(n)$ expected | $O(n)$ |
| Checked version | $O(n)$ expected | $O(n)$ |
| `TreeBuilder`, all $n$ calls | $O(n\,\alpha(n))$ expected, where $\alpha$ is the very slowly growing inverse Ackermann function | $O(n)$ |

The word "expected" matters. If many keys collide, one hashmap lookup can cost $O(n)$.

**Variants:**

1. **Input that may be wrong:** `build_tree_checked` stores the position of each child as a pair of parent and side. A second, different position is an error. A side that is already taken is also an error. After the loop there must be exactly one node without a parent. One more check is needed, because a separate cycle has no root and so does not change the root count. In Example 5, the value 1 is the only root, but 3 and 4 form a cycle. I walk from the root with a stack and compare the number of reached nodes with the number of created nodes.
2. **Descriptions that arrive one at a time:** `TreeBuilder` also keeps a union-find structure, which tracks which values are in the same tree. When a new link arrives, the child has no parent, so it is the root of its own tree. The link closes a cycle exactly when the parent is already in that same tree. Each accepted link between two trees lowers the tree count by one. All checks run before the first change, so a rejected call leaves the builder as it was.

**Follow-ups:**

1. **Why a hashmap helps:** Each value can appear in up to three descriptions, once as a child and twice as a parent. Every appearance must reach the same object. The map gives direct access to that object, and it also makes sure that a value never gets a second node. If the values were known to be small and nonnegative, an array indexed by value would do the same job. In Python that array needs a range check, because a negative index reads from the end.
2. **Complexity with and without it:** With the map there are a fixed number of expected constant-time steps for each description, so the total is $O(n)$. Without it, description $i$ may scan about $i$ nodes for the parent and about $i$ for the child. The sum over all descriptions is $O(n^2)$. For $n = 10^5$ that is on the order of $10^{10}$ comparisons against about $10^5$ map steps. Both versions use $O(n)$ space. Sorting is a middle option, because sorted values allow binary search in $O(n \log n)$ total time.
3. **Descriptions out of order:** The construction still works. Each step uses only the two values in its own description, and for valid input no two descriptions write to the same slot. The final links are therefore the same in every order. Here is Example 2:

   | Step | Description | Values without a parent |
   | --- | --- | --- |
   | 1 | 1 is left of 3 | 3 |
   | 2 | 8 is left of 9 | 3, 9 |
   | 3 | 5 is right of 3 | 3, 9 |
   | 4 | 12 is right of 9 | 3, 9 |
   | 5 | 9 is right of 7 | 3, 7 |
   | 6 | 3 is left of 7 | 7 |

   Two trees exist after step 2, and the real root 7 first appears at step 5. The last step joins the two trees.
4. **Values that are not unique:** The input becomes ambiguous, because a value no longer says which node it means. I would ask for a unique node id in each description and keep the value as a separate field. The algorithm then uses the id as the key.
5. **Finding bad input:** A map from child to position catches two parents. An occupied slot catches two left children. More than one node without a parent means more than one tree. A walk from the single root catches a separate cycle. If no node lacks a parent and the list is not empty, the input has a cycle, because climbing from any node never ends in a finite set.
6. **A list too large for one machine:** I would partition the records by parent value, so that each worker writes one record for each node that has children, with its left and right child ids. A leaf never appears as a parent, so it gets no record, and a reader treats a missing record as a node with no children. To find the root, I would partition both the set of all values and the set of child values by value, and take the difference. The result is a table of nodes with child ids, which other jobs can read without loading the whole tree.

**Pitfalls:**

- Creating a new node for each description gives several objects with one value, and the tree falls apart.
- Taking the first parent as the root fails when the input is shuffled.
- Updating a "current root" inside the loop is easy to get wrong when several trees exist.
- A truth test on the flag reads the string "right" as left. The code accepts only 0 and 1.
- A test such as `if nodes.get(value)` is risky if a node class defines its own truth value. A test with `in` is clear, and it also works for the value 0.
- A count of one root does not prove that the input is a tree.
- A recursive walk fails on a long chain, because Python's default recursion limit is 1000. The checked version uses a stack.

**How to say it in the interview:**

1. "I will first confirm that values are unique and that the descriptions form one valid tree in any order."
2. "The simple way searches a list for each parent and child. That is quadratic."
3. "I will keep a hashmap from value to node, so each value gets one node and each lookup takes expected constant time."
4. "I also record every child value. After the loop, the root is the one value that was never a child."
5. "Let me trace a shuffled input. After two descriptions I have two separate trees, and the last description joins them, so order does not matter."
6. "This takes linear expected time and linear space. If the input can be bad, I add checks for two parents, a taken side and a cycle that is cut off from the root."
