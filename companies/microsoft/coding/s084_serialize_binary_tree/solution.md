# s084 solution: Serialize and Deserialize a Binary Tree

**Clarifying questions:**

- Is the format fixed, or may I choose it? Here the tests use preorder text with `#` and commas.
- Can values repeat or be negative? Can the tree be empty, and is its text `#`?
- How deep can the tree be? A chain of $10^4$ nodes decides between recursion and an explicit stack.
- Must I detect damaged input, or may I trust the line?

**Brute force:** Writing is a direct walk, so the slow part is reading. A simple reader takes the first token as the root and then looks for the place where the left subtree ends. It can scan forward and count the open positions until none is left. Then it slices the list and repeats the work on both parts. Each level copies its tokens again, so a chain costs $\Theta(n^2)$ time. The test file holds an even simpler reader that tries every split point, and it checks the fast reader on short inputs.

If the format were free, another first idea would be to number the positions as in a full tree and store `position:value`. A position at depth $d$ needs $d + 1$ bits, so a chain gives a string of $\Theta(n^2)$ characters.

**Optimal approach:** To write the tree, visit the node first, then its left subtree, then its right subtree. Write the marker `#` wherever a child is missing. Example 1 becomes `1,2,#,#,3,4,#,#,5,#,#`.

The key insight is that the markers show where each subtree ends. A list of values alone cannot say whether 2 is a left or a right child of 1. With markers, the reader does not have to guess, and it never has to search for the end of the left subtree. It reads one token at a time from left to right.

To write without recursion, keep a stack of nodes and push the right child before the left one. To read the string, keep a stack of child positions that still need a token. Each token fills the position on top of the stack. A number creates a node and opens two new positions, with the left one on top. A marker fills the position with nothing. The tree is complete at the moment when no position is open. This gives two simple checks for damaged data. If positions are still open at the end, the data is too short. If tokens remain when nothing is open, the data is too long.

**Why it is correct:** A preorder string with markers describes only one tree. The empty tree is the only one that starts with `#`. Otherwise the first token is the root's value. The next part is a complete string for the left subtree. It ends at the first point where all its positions are filled, so the split between left and right is forced. Both parts are shorter, and induction on the length finishes the argument.

**Why it is optimal:** The output of `serialize` has $2n + 1$ tokens, so writing it takes $\Omega(n)$ time. A reader must create $n$ nodes, so it also needs $\Omega(n)$ time. Both functions take $O(n)$ steps, so they match the bound up to a constant factor.

**Complexity:** Let $n$ be the number of nodes and $h$ the number of levels. A 32-bit value has at most 11 characters, so each integer token takes constant time. In the text variant, add the total number of characters to $n$. A tree with $n$ nodes has exactly $n + 1$ missing children, so the string has $2n + 1$ tokens.

| Function | Time | Working space besides the string and the tree |
|---|---|---|
| `serialize`, `serialize_text`, `serialize_bst` | $O(n)$ | $O(h)$ for the stack |
| `serialize_rows` | $O(n)$ | $O(w)$ for the queue, where $w$ is the widest row |
| `deserialize`, `deserialize_rows`, `deserialize_bst` | $O(n)$ | $O(n)$ for the list of tokens |
| `deserialize_text` | $O(n)$ | $O(h)$ for the stack |

The reference serializers also collect their tokens in a list and keep a set of visited nodes to reject shared nodes. Both take $O(n)$ space. In an interview I would leave out the set and say that the input is a real tree.

`round_trip` runs one reader and one writer, so it takes $O(n)$ time and $O(n)$ space.

This short recursive version is what I would write first on a whiteboard. It uses $O(h)$ call frames and it trusts its input. It fails on a chain of $10^4$ nodes under Python's default recursion limit, so I would say that aloud and then switch to a stack.

```python
def serialize(root):
    out = []
    def write(node):
        if node is None:
            out.append("#")
            return
        out.append(str(node.val))
        write(node.left)
        write(node.right)
    write(root)
    return ",".join(out)

def deserialize(data):
    tokens = iter(data.split(","))
    def read():
        token = next(tokens)
        if token == "#":
            return None
        node = TreeNode(int(token))
        node.left = read()     # The left side must be read first.
        node.right = read()
        return node
    return read()
```

**Variants:**

1. **Row-by-row format:** Use a queue instead of a stack. The writer takes a node from the front, writes it, and adds both children to the back, including missing ones. The reader keeps a queue of open child positions in the same order. Positions that are still open at the end are missing children, so the nulls at the end can be dropped. An entry with no open position is an error.
2. **Binary search tree:** Preorder values alone are enough. The first value is the root. All smaller values belong to the left subtree and all larger ones to the right, and preorder puts the left group first. The same rule applies inside each group, so only one tree fits. Splitting the groups directly costs $O(n^2)$ on a chain. The code runs in $O(n)$ with a stack of nodes whose right side is still open. A value smaller than the top becomes its left child. Otherwise the code pops every smaller node, and the last one popped becomes the parent. Each node is pushed once and popped at most once. After a pop, no later value may be at or below that parent, and this check catches a list that fits no search tree.
3. **Text values:** A separator fails when a value contains it. Write the length first, as in `3:a,b`, and write `-` for a missing child. The reader takes exactly that many characters and never inspects them, so no character is special. Escaping the separator also works, but it is easier to get wrong because the escape character needs escaping too. In Python the length counts characters. A format that stores bytes should count bytes after encoding.

**Follow-ups:**

1. **Deep trees:** The recursive version raises `RecursionError` near depth 1000 under Python's default limit, and the source allows 10,000 nodes. `solution.py` uses an explicit stack, and the tests run chains of 10,000 nodes in both directions. Raising the recursion limit is a weaker fix, because on some Python versions and platforms the process can run out of real stack memory. The row-by-row version also has no recursion.
2. **Smaller output:** The number of shapes with $n$ nodes is the Catalan number $C_n = \frac{1}{n+1}\binom{2n}{n}$. Different shapes need different strings, so some shape needs at least about $\log_2 C_n = 2n - O(\log n)$ bits. Preorder with one bit per token, 1 for a node and 0 for a missing child, takes $2n + 1$ bits. That is within $O(\log n)$ bits of the limit. The values go in a separate block, for example as variable-length integers. In the search tree variant the order of the values already carries the shape, so no extra bits are needed.
3. **Any number of children:** Write each node as its value and its number of children, and then write the children in order. No missing-child marker is needed, because the count says when a node is finished. The empty tree needs its own string, such as the empty one. The reader keeps a stack of nodes with the number of children still to come.
4. **Two traversals:** Preorder and inorder together determine the tree when all the values are distinct. The root is the first preorder value, and its place in the inorder list splits left from right. This fails when values repeat. A root 5 with a left child 5 and a root 5 with a right child 5 both give `5,5` twice. Preorder with postorder fails even with distinct values, because 1 with a left child 2 and 1 with a right child 2 give the same two lists. One list with markers handles every case and is simpler.
5. **Very large trees:** Preorder works well as a stream. The writer sends each token as soon as it reaches the node, and the reader needs only the open positions, which take $O(h)$ space. I would pass a file object to both functions, read it in blocks and add a checksum. If the tree itself does not fit in memory, I would split it into subtrees, store each one as its own record, and refer to it by an id.
6. **Shared nodes:** The input is then a graph. Give each node an id on the first visit, and write one record per node with its value and the ids of its children. The reader first creates all the nodes and then connects them. This keeps the sharing and it also handles cycles. The tree format would write a shared node twice, and it would never finish on a cycle.

**Pitfalls:**

- Leaving out the markers makes a left child look the same as a right child.
- Leaving out the separator makes 12 followed by 3 look the same as 1 followed by 23.
- Testing `if not node.val` drops nodes that hold 0. Test `node is None`.
- Building the string with `+=` in a loop can take quadratic time. Collect the pieces and join them once.
- Calling `tokens.pop(0)` on a Python list takes linear time per call. Use an iterator, an index or a `deque`.
- Pushing the left child before the right one on a stack reverses the order. The writer and the reader must agree.
- Returning the empty string for the empty tree breaks the format. The empty tree is `#`.
- Python's `int` accepts `1_0`, `+1`, spaces and digits from other scripts. A strict reader checks the characters itself.
- Using `eval` or `pickle` on data from outside can run code that an attacker chose.

**How to say it in the interview:**

1. "I will confirm the format: preorder, `#` for a missing child, commas between tokens. Values are 32-bit integers that may repeat, and the empty tree is `#`."
2. "Values alone lose the shape. The markers show where each subtree ends, so the string fits only one tree."
3. "Reading follows the same order. The first token is the root, then I read the whole left side, then the whole right side." Then write both functions in the short recursive form.
4. "The tree may be a chain of 10,000 nodes, and Python stops near depth 1000. I will replace the recursion with a stack of open child positions."
5. Trace the example by hand. Then check the empty tree, a single node, and a root with only a right child.
6. "Both directions take $O(n)$ time, because there are $2n + 1$ tokens and I handle each one once. The stack takes $O(h)$ space, and the token list takes $O(n)$."
