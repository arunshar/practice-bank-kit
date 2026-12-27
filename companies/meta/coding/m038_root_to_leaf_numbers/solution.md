# m038 solution: sum of root-to-leaf numbers

**Clarifying questions:**

- Does a number end only at a node with no children? Yes, so a node with one child does not end a number.
- Is every value a single digit from 0 to 9? The source says that each node holds one digit. I raise `ValueError` for anything else.
- What should an empty tree return? I use 0.
- How deep can the tree be? This decides between recursion and an explicit stack.
- Can the result exceed a fixed-width integer? In Python it cannot overflow, but in C++ or Java I need a limit or a modulus.

**Brute force:** Build the list of digits for each root-to-leaf path, convert each list to a number, and add the numbers. Copying a path costs up to $h$ steps for a tree with $h$ levels, and there can be $L$ leaves. The time is $O(n + L \cdot h)$, which can reach $O(n^2)$ when a long chain has a leaf hanging from every node. Storing all the paths takes $O(L \cdot h)$ space.

**Optimal approach:** Two paths that share a beginning also share the digits of that beginning. So carry the number spelled so far down the tree, and never rebuild it. When the walk enters a node, the new number is `above * 10 + node.val`, because appending a digit shifts the earlier digits one place to the left. If the node has no children, add the number to the total. Otherwise pass the number to each child.

The code keeps pairs `(node, number above it)` on an explicit stack. Each pair holds everything needed to continue from that node, so nothing has to be undone when the walk moves to another branch.

For the tree `[3, 1, 6]`, the root turns 0 into 3. The left child turns 3 into 31 and is a leaf, so the total is 31. The right child turns 3 into 36 and is a leaf, so the total is 67.

**Why it is optimal:** Every node lies on at least one root-to-leaf path, and its digit is multiplied by a power of 10 in that number. That factor is at least 1, so it is never zero. Suppose an algorithm returned an answer without reading some node's digit. Changing that digit would change the correct sum, and the algorithm could not notice. So every correct algorithm reads all $n$ digits, which takes $\Omega(n)$ time. The walk visits each node once and matches that bound when one arithmetic operation counts as one step.

**Complexity:** Here $n$ is the number of nodes and $h$ is the number of levels. One arithmetic operation counts as one step.

| Function | Time | Extra space |
|---|---|---|
| `sum_root_to_leaf` | $O(n)$ | $O(h)$ stack entries |
| `sum_root_to_leaf_recursive` | $O(n)$ | $O(h)$ call frames |
| `sum_root_to_leaf_mod` | $O(n)$ | $O(h)$ stack entries, each of fixed size for a fixed modulus |
| `sum_root_to_leaf_constant_space` | $O(n)$ | a fixed number of node references |

The source says that the explicit stack can hold $O(n)$ nodes at worst. That agrees with $O(h)$, because $h$ can be as large as $n$. Follow-up 4 covers the extra time for very long numbers. They also cost space: the exact versions with a stack can hold up to $h$ numbers of up to $h$ digits, which is $O(h^2)$ digits at worst. The constant-space version still holds one number of up to $h$ digits and a total that is slightly longer.

**Variants:**

1. **Recursive version:** `visit(node, above)` returns the sum for one subtree. A missing child returns 0, and a leaf returns its number. The leaf test must come before the two calls, because otherwise a leaf would return 0 + 0.
2. **Sum modulo m:** Reduce after each step. This is correct because $(10a + d) \bmod m$ depends only on $a \bmod m$. Reduce the total as well. Every stored number stays below $m$.
3. **Constant extra space:** This is Morris traversal. Before entering a left subtree, find its last node in left-to-right order and point that node's empty right link back to the current node. The link is the way back up, so no stack is needed.
   - On the return, the current number still ends at that last node. If the node has no left child, it is a real leaf, so add the number.
   - Then divide by $10^{levels}$ to drop the digits below the current node, and set the borrowed link back to `None`.
   - Each link is followed a bounded number of times, so the walk takes $O(n)$ steps.
   - An invalid digit must not raise in the middle of the walk, because borrowed links would stay in the tree. The code remembers the bad node, finishes the walk, and then raises.
   - The tree changes while the function runs, so this version is unsafe when another thread reads the tree.

**Follow-ups:**

1. **How do recursion and iteration compare on a deep tree?** Both visit the same nodes in $O(n)$ time, and both need $O(h)$ extra space. They differ in where that space lives. Recursion uses the call stack, which has a small fixed limit. Python raises `RecursionError` near 1000 frames by default. On my machine, a chain of 900 nodes worked and a chain of 1100 nodes failed. In C++ a stack overflow usually crashes the process. Raising Python's limit with `sys.setrecursionlimit` only moves the failure point. The explicit stack lives on the heap, so available memory is the only limit. For a balanced tree the depth is about $\log_2 n$, so recursion is safe there and is shorter to write.
2. **How much memory can the iterative version need?** At each level it keeps at most one waiting sibling, so the stack holds at most about $h$ entries. A plain chain is cheap, because each node is popped before its only child is pushed, so the stack holds one entry. The worst shape is a long left spine with a right leaf at every node, because all the right leaves wait until the end. A level-by-level walk with a queue would instead need space for the widest level, which is about $n/2$ for a full tree.
3. **When does the result overflow?** A path of $k$ digits is below $10^k$. Any 9-digit number fits in a signed 32-bit integer, and any 18-digit number fits in a signed 64-bit integer. The sum also grows with the number of leaves $L$, and it is below $L \cdot 10^h$. So 64 bits are safe when $L \cdot 10^h \le 2^{63}$. Beyond that I would ask for the result modulo a prime, or use a big-integer type.
4. **Is a chain of $10^5$ nodes still linear?** The number of visits is linear, but the numbers get long. Multiplying a $k$-digit number by 10 takes $O(k)$ time, so a chain costs $O(n^2)$ digit operations in total. In one run, chains of 25,000, 50,000 and 100,000 nodes took about 0.06, 0.24 and 0.95 seconds. The time grew about four times for each doubling. The modulo version took about 0.02 seconds for 100,000 nodes.
5. **What if nodes have any number of children?** The rule for the number stays the same. A leaf is a node with an empty child list, and the walk pushes every child. The time is still $O(n)$. The stack can then hold many siblings per level, so its bound becomes $O(n)$ in place of $O(h)$. Storing one child iterator per level brings it back to $O(h)$.
6. **What if a node can hold several digits?** Appending 12 to 3 must give 312, so multiply by $10^{c}$, where $c$ is the number of digits in the node's value. The value 0 has one digit. Ask whether 05 can appear, because an integer field cannot show a leading zero.

**Pitfalls:**

- Adding the number at a missing child counts each leaf twice. It also counts a node with one child as if it were a leaf.
- Testing `if not node.val` treats a zero digit as a missing node. Compare the node itself with `None`.
- Updating one shared number without restoring it on the way back gives wrong digits in the next branch.
- Converting a very long result to text fails in recent Python versions, which limit integer-to-string conversion to 4300 digits by default. The arithmetic itself still works. The deep tests therefore compare integers with `assertTrue(a == b)`, so a failure does not try to print them.
- `isinstance(True, int)` is true in Python, so the digit check compares the exact type.

**How to say it in the interview:**

1. "Each leaf defines one number, and a node with one child does not end a number. I will return 0 for an empty tree."
2. "Building every path separately repeats the shared beginnings. I will carry the number so far down the tree. At each node it becomes ten times the old number plus the digit."
3. "I add it to the total only at a leaf. Each node is visited once, so the time is linear, and I cannot skip a node because every digit affects the sum."
4. "The recursive version is a few lines, but its depth equals the height of the tree. A chain of a few thousand nodes breaks Python's default limit."
5. "So I will write it with an explicit stack of node and number pairs. The space is still proportional to the height, but it is on the heap."
6. "I will trace a single node, a skewed tree and a tree with zeros. In a fixed-width language I would also ask about overflow."
