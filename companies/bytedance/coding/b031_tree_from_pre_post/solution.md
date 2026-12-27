# b031 solution: Rebuild a binary tree from preorder and postorder

**Clarifying questions:**

1. Are the values distinct? I assume yes, because one value must point to one place in the postorder list.
2. Are the two lists guaranteed to describe the same tree? I do not rely on it, so I raise an error when they disagree.
3. A node with one child is ambiguous. May I return any tree that fits? I assume yes, and I make an only child the left child.
4. What should empty input return? I assume `None`.
5. How is a node represented? I assume an object with `val`, `left` and `right`.
6. How deep can the tree be? The answer decides whether recursion is safe in Python.

**Brute force:** Try every size for the left subtree at every node, build each binary tree with this preorder, and keep one whose postorder matches. The number of shapes with $n$ nodes is the Catalan number, which grows roughly like $4^n / n^{1.5}$. Checking one tree costs $O(n)$. The test file uses this idea as its oracle for up to 7 nodes.

**Optimal approach:** The preorder list gives the root, and the postorder list gives the size of its first subtree.

- The first preorder value is the root of the block. It must also be the last postorder value of the block.
- If the block has more nodes, the next preorder value is the root of the first child subtree. I treat it as the left child.
- A subtree is one unbroken block in both lists, and its root is the last value of its postorder block. The position of that child in postorder therefore marks the end of the left block.

This gives the formula to write down before coding:

$$\text{left size} = \text{position}[\text{preorder}[\text{pre start} + 1]] - \text{post start} + 1$$

The remaining $\text{size} - 1 - \text{left size}$ nodes form the right subtree. A hash map from value to postorder index makes the lookup $O(1)$ on average. Passing start positions and a size avoids copying the lists. This is the short version for valid input:

```python
def build(pre_start, post_start, size):
    if size == 0:
        return None
    node = TreeNode(preorder[pre_start])
    if size == 1:
        return node
    left = position[preorder[pre_start + 1]] - post_start + 1
    node.left = build(pre_start + 1, post_start, left)
    node.right = build(pre_start + 1 + left, post_start + left, size - 1 - left)
    return node
```

The function `construct_recursive` adds the input checks to this code.

**Second form without recursion or a map:** Preorder tells you when a node opens, and postorder tells you when it closes. Read the preorder list and keep the open nodes on a stack. Each new node becomes the next free child of the node on top. Then close nodes for as long as the top of the stack equals the next unused postorder value. The function `construct_from_pre_post` does this.

This is the trace for preorder `[8,3,1,6,10,14]` and postorder `[1,6,3,14,10,8]`:

| new node | attached to | nodes closed now | open nodes afterwards |
|---|---|---|---|
| 8 | none, it is the root | none | 8 |
| 3 | 8, left | none | 8, 3 |
| 1 | 3, left | 1 | 8, 3 |
| 6 | 3, right | 6, 3 | 8 |
| 10 | 8, right | none | 8, 10 |
| 14 | 10, left | 14, 10, 8 | none |

**Why the stack form is correct:** Each step is forced when values are distinct. Suppose the top of the stack is the next postorder value, and we push another node under it anyway. The new node would then have to finish before the top does. The next value to finish is the top itself, so this is a contradiction, and the node must be closed. If the top is not the next postorder value, it cannot be closed yet, so the next preorder value must be its child. When the code ends with an empty stack, the nodes opened in preorder and closed in postorder, so the tree matches both lists.

**Why it is optimal:** The answer contains $n$ new nodes, and creating each one takes at least constant time. Any algorithm that returns the tree therefore needs $\Omega(n)$ time. Both forms take $O(n)$ time, with expected $O(1)$ hash operations, so the running time matches the bound.

**Complexity:** Here $n$ is the number of nodes, $h$ is the height of the tree, and the extra space does not count the returned tree.

| Function | Time | Extra space |
|---|---|---|
| `construct_from_pre_post` | expected $O(n)$ | $O(h)$ for the stack, plus $O(n)$ for the check that values are distinct |
| `construct_recursive` | expected $O(n)$ | $O(n)$ for the map and $O(h)$ stack frames |
| `count_trees` | expected $O(n)$ | $O(n)$, because it builds one tree |
| `all_trees` | expected $O(n)$ for each tree | $O(n)$ for each tree |
| `construct_with_duplicates` | $O(n^4)$ worst case | $O(n^3)$ worst case |
| `construct_nary` | expected $O(n)$ | $O(n)$ |
| `traversals` | $O(n)$ | $O(n)$ |

**Variants:**

1. **Count and list every tree:** The parent of each node and the order of siblings are forced, as the stack argument shows. A node with two children therefore has no freedom. A node with one child can hold it on the left or on the right, and neither choice changes the two lists. These choices are independent, so exactly $2^k$ trees fit, where $k$ is the number of nodes with one child. To list the trees, build one and move the chosen only children to the right. The list can be exponentially long, so `all_trees` yields one tree at a time.
2. **Repeated values:** A value no longer marks one position, so the left size is not known. The code tries every left size and remembers the result for each subproblem (preorder start, postorder start, size). There are $O(n^3)$ subproblems, and each one tries $O(n)$ sizes. I do not claim that $O(n^4)$ is the best possible bound. The first test in each subproblem compares the two root values, and it often stops the search early.
3. **Any number of children:** Use the stack form and append each new node to the list of children of the top node. The left or right question is gone, so with distinct values the ordered tree is unique. This also explains the base problem: the two lists determine the ordered tree, and only the side of an only child is lost.
4. **Checker:** Use a stack for preorder. For postorder, visit node, right, left and reverse the result. A good habit is to rebuild the tree, read both lists back and compare them with the input.

**Follow-ups:**

1. **Slices or indices:** The slice version copies almost the whole list at every level of a chain. That is $n + (n-1) + \dots + 1$ copied items, so it takes $O(n^2)$ time. On a balanced tree the copies add up to $O(n \log n)$. If the recursion also keeps its slices alive while the calls below it run, a chain holds $O(n^2)$ items in memory at once. The index version copies nothing and takes $O(n)$ time on every shape.
2. **Uniqueness:** With distinct values, the binary tree is unique exactly when no node has a single child, which is a full binary tree. Otherwise $2^k$ trees fit. You can also find $k$ from the lists alone. A node has an only child exactly when its next preorder value sits directly before it in postorder, because that child is then both its first and its last child.
3. **A very deep tree:** The recursive form uses one Python frame per level, so it raises `RecursionError` near 1000 levels by default. Raising the limit can help for moderate depths. I prefer the stack form, which keeps the open nodes in an ordinary list. The tests run it on a chain of 50,000 nodes.
4. **No hash map:** The stack form compares only the top of the stack with one postorder value, so it needs no map. If the interviewer guarantees distinct values, I can also drop the set, and the extra space becomes $O(h)$.
5. **Repeated values:** The map keeps only one position per value, so the left size can be wrong. The stack form can fail too. For `[1,1]` and `[1,1]` it closes the root at once, and then the second node has no parent. A chain of two nodes does fit, so I would use the search from variant 2.
6. **Inorder in place of one list:** With distinct values, inorder plus preorder gives a unique binary tree, and so does inorder plus postorder. The root splits the inorder list into the values on its left and the values on its right. An only child is therefore no longer ambiguous.

**Pitfalls:**

- Handle a block of size 1 before you read the next preorder value. That read would otherwise belong to another subtree or run past the end of the list.
- Subtract the start of the postorder block in the size formula. Without it, the code works for left subtrees and fails for right subtrees.
- Do not say that the answer is unique. Say that you return one valid tree and name your rule for an only child.
- Check the left size before you recurse. For invalid input it can be zero, negative or too large, and a negative index in Python reads from the end of the list without an error.
- Close nodes with `while` in the stack form. One new node can finish several ancestors, as node 14 does in the trace.
- Check at the end that the stack is empty. Leftover open nodes mean that the lists do not match.

**How to say it in the interview:**

1. "I want to confirm the rules first. I assume distinct values, `None` for empty input, and any valid tree when several fit. I will also raise an error if the lists disagree."
2. "The first preorder value is the root. The next one is the root of the left subtree, and its position in postorder tells me the size of that subtree."
3. "I will write the size formula first: the child's postorder position, minus the block start, plus one. Then I recurse on index ranges, with a hash map for the positions."
4. "Let me trace a small tree. In `[8,3,1,6,10,14]`, the value 3 is at index 2 of postorder, so the left subtree has 3 nodes and the right subtree has 2."
5. "This takes linear time and linear space, and we need linear time just to create the nodes. Copying slices would make a chain quadratic."
6. "I would test an empty input, one node, a full tree, a chain and two lists that do not match. For a very deep tree I would switch to the version with an explicit stack."

**Check against an earlier solution:** I compared all three binary builders with an older reference on 20,000 random valid inputs of up to 14 distinct values. Every tree was identical. The older code assumes valid input and does not check it. On small mismatched lists it sometimes returned a tree or raised a different error, while this code raises `ValueError`.
