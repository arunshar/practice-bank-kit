# u013 solution: Serialize and rebuild a binary tree, then an N-ary tree

**Clarifying questions:**

- May I choose the format, or must another program read it?
- What are the values? Integers are easy to separate, but free text needs more care.
- Can values repeat or be negative? Can the tree be empty?
- For the N-ary tree, does the order of the children matter?
- How deep can the tree be? This decides between recursion and an explicit stack.
- Must I detect damaged input, or may I trust that the string came from my own function?

**Brute force:** Give each binary node its position number in a full binary tree. The root is 1, and the children of position $i$ are $2i$ and $2i + 1$. Write `position:value` for each node, and rebuild the tree by looking up positions. This is correct, but a position at depth $d$ has $d + 1$ bits. On a chain of $n$ nodes the string has $\Theta(n^2)$ characters, so the time is also at least quadratic. The N-ary version of this idea writes the full path of child numbers for each node, and it has the same quadratic cost on a chain.

**Optimal approach:** Write the tree in preorder and store just enough to show where each subtree ends.

- **Binary tree:** Write the node, then its left subtree, then its right subtree. Write a marker `#` wherever a child is missing. Example 3 becomes `1,2,#,#,3,4,#,#,5,#,#`.
- **N-ary tree:** Write `value:count` for each node, then the subtrees of its children in order. Example 1 becomes `1:2 2:0 3:1 4:0`.

The key insight is that a list of values cannot say who the parent of a value is. The marker or the count supplies exactly that fact, so the reader does not have to guess.

To read the binary string, keep a stack of child positions that still need a token. Each token fills the position on top. A number creates a node and opens two new positions, with the left one on top. A marker fills the position with nothing.

To read the N-ary string, keep a stack of parents with the number of children still to come. Each new node joins the parent on top, and that parent leaves the stack when its number reaches zero. The new node then goes on the stack if it expects children of its own. The source describes the same method, except that it removes full parents just before the next node arrives.

Writing the N-ary tree also uses a stack. The children are pushed in reverse, so the first child is on top and is written first.

**Why it is correct:** A preorder string with counts describes only one tree. The first record is the root, and it says how many subtrees follow. Each subtree is a complete string of its own. It ends at the first point where no child is awaited, so the split between siblings is forced. The parts are shorter, and induction on the length finishes the argument. The same argument works for the binary string, where the empty tree is the only one that starts with `#`.

**Why it is optimal:** Any correct serializer must read the value of each node. If it skipped one, then two trees that differ only in that value would give the same string, and the round trip would fail for one of them. So $\Omega(n)$ time is needed, and this method takes $O(n)$ steps.

**Complexity:** Let $n$ be the number of nodes, $h$ the number of levels and $w$ the size of the widest row. Values are treated as having bounded length. A binary tree with $n$ nodes has $n + 1$ missing children, so its string has $2n + 1$ tokens. The N-ary string has $n$ records.

| Function | Time | Working space besides the string and the tree |
|---|---|---|
| `serialize`, `serialize_text` | $O(n)$ | $O(h)$ for the stack |
| `serialize_nary`, `serialize_brackets` | $O(n)$ | $O(n)$ for the stack, because all the children of a node wait on it |
| `serialize_rows` | $O(n)$ | $O(w)$ for the queue |
| `deserialize`, `deserialize_nary`, `deserialize_rows` | $O(n)$ | $O(n)$ for the list of tokens |
| `deserialize_text`, `deserialize_brackets` | $O(n)$ | $O(h)$ for the stack |

The reference serializers also collect their tokens in a list and keep a set of visited nodes to reject shared nodes. Both take $O(n)$ space. In an interview I would leave out the set and say that the input is a real tree.

These short recursive versions are what I would write first. They trust their input, and they use $O(h)$ call frames. The stated depth limit of 200 is safe for them.

```python
def serialize(root):
    out = []
    def write(node):
        if node is None:
            out.append("#")
            return
        out.append(str(node.value))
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

def serialize_nary(root):
    if root is None:
        return ""
    out = []
    def write(node):
        out.append(f"{node['val']}:{len(node['children'])}")
        for child in node["children"]:
            write(child)
    write(root)
    return " ".join(out)

def deserialize_nary(data):
    if not data:
        return None
    records = iter(data.split(" "))
    def read():
        value, count = map(int, next(records).split(":"))
        return {"val": value, "children": [read() for _ in range(count)]}
    return read()
```

**Variants:**

1. **Nested brackets:** A bracket opens before the first child and closes after the last one, so it does the job of the count. The writer puts punctuation on the same stack as the nodes. The reader keeps a stack of nodes whose bracket is open. A value joins the node on top, `[` pushes the latest value, and `]` pops. The reader must refuse a second bracket after a closed node, as in `1[2][3]`. Brackets are easier for a person to read, and the writer does not need the count in advance. Count records are simpler to parse.
2. **JSON requests:** `handle_request` parses the request, calls one of the two functions and prints compact JSON. I keep it apart from the tree code, so the tree code can be tested without any input or output. The `json` module has a nesting limit, but a depth of 200 fits.
3. **Row by row:** Use a queue instead of a stack. The writer takes a node from the front, writes it, and adds both children to the back, including missing ones. The reader keeps a queue of open child positions in the same order. Positions that are still open at the end are missing children, so the nulls at the end can be dropped. An entry with no open position is an error.
4. **Text values:** A separator fails when a value contains it. Write the length first, as in `3:a,b`, and write `-` for a missing child. The reader takes exactly that many characters and never inspects them, so no character is special. Escaping the separator also works, but it is easier to get wrong because the escape character needs escaping too. In Python the length counts characters. A format that stores bytes should count bytes after encoding.

**Follow-ups:**

1. **From binary to N-ary:** The marker `#` works in a binary tree because each node has exactly two child positions. An N-ary node has no fixed number of positions, so I replace the markers with a child count. An end marker after the last child, or a pair of brackets, works too. Another way is to turn the N-ary tree into a binary tree first. The left link points to the first child and the right link points to the next sibling. Then the binary functions work without changes, but a long list of siblings becomes a deep chain.
2. **Values alone:** A root 1 with a left child 2 and a root 1 with a right child 2 both give the values `1,2`. In the N-ary case, `1,2,3` may be a chain or a root with two leaves. The information is missing from the list, so no reader can recover it.
3. **Your own tests:** I would test an empty tree, one node, a lopsided tree, repeated values and negative values. For N-ary trees I would add nodes with zero, one and many children, and two trees that differ only in the order of the children. The main check is that the rebuilt tree equals the original. It must compare the two trees directly. Comparing `serialize(deserialize(text))` with `text` alone would miss a writer that drops information. Then I would run random small trees through the round trip.
4. **Deep trees:** The recursive version raises `RecursionError` near depth 1000 under Python's default limit. `solution.py` uses explicit stacks, and the tests run chains of 100,000 nodes. Raising the recursion limit is a weaker fix, because on some Python versions and platforms the process can run out of real stack memory.
5. **Damaged data:** Start with one awaited node. Each record `value:count` uses one awaited node and adds `count` new ones. The number of awaited nodes must reach zero exactly at the last record. If it reaches zero earlier, there is extra data. If it is above zero at the end, the data was cut short. This finds extra records at the end, and it finds every cut that leaves some text. An empty string still reads as the empty tree. The check cannot find a changed value, and it cannot find changed counts that still balance, as in `1:1 2:2 3:0 4:0` for Example 1. A checksum can catch these cases.
6. **Smaller output:** The number of binary shapes with $n$ nodes is the Catalan number $C_n = \frac{1}{n+1}\binom{2n}{n}$. Different shapes need different strings, so some shape needs at least about $\log_2 C_n = 2n - O(\log n)$ bits. Preorder with one bit per token, 1 for a node and 0 for a missing child, takes $2n + 1$ bits. The number of ordered N-ary shapes with $n$ nodes is $C_{n-1}$, so about $2n$ bits are enough there too. One bit for each open or closed bracket reaches that. The values go in a separate block, for example as variable-length integers.
7. **Very large trees:** Preorder works well as a stream. The writer sends each token as soon as it reaches the node, and the reader needs only its stack, which takes $O(h)$ space. I would pass a file object to both functions, read it in blocks and add a checksum. If the tree itself does not fit in memory, I would split it into subtrees, store each one as its own record, and refer to it by an id.
8. **Shared nodes:** The input is then a graph. Give each node an id on the first visit, and write one record per node with its value and the ids of its children. The reader first creates all the nodes and then connects them. This keeps the sharing and it also handles cycles. The tree format would write a shared node twice, and it would never finish on a cycle.
9. **Search trees:** With distinct values, the preorder values alone are enough. The first value is the root. All smaller values belong to the left subtree and all larger ones to the right, and the same rule applies inside each group. A reader that passes down the allowed range of values runs in $O(n)$ time. This saves the $n + 1$ markers. I did not include code for it here.

**Pitfalls:**

- Leaving out the markers makes a left child look the same as a right child.
- Leaving out the separator makes 12 followed by 3 look the same as 1 followed by 23.
- Using values as node ids breaks as soon as two values are equal.
- Testing `if not node.value` drops nodes that hold 0. Test `node is None`.
- Pushing children on a stack in their normal order reverses them. Push them in reverse.
- Using `-` as a separator clashes with negative values.
- Building the string with `+=` in a loop can take quadratic time. Collect the pieces and join them once.
- Calling `tokens.pop(0)` on a Python list takes linear time per call. Use an iterator, an index or a `deque`.
- Returning from the N-ary reader when the first parent is full loses the parents above it. Finish only when the stack is empty.
- Python's `int` accepts `1_0`, `+1`, spaces and digits from other scripts. A strict reader checks the characters itself.
- Using `eval` or `pickle` on data from outside can run code that an attacker chose.

**How to say it in the interview:**

1. "I will confirm that I may choose the format, that values are integers which may repeat, and that the tree may be empty."
2. "Values alone lose the shape. I will write the binary tree in preorder and put a marker for each missing child, so the string fits only one tree."
3. "Reading follows the same order. The first token is the root, then I read the whole left side, then the whole right side." Then write both functions in the short recursive form.
4. "This round expects me to run code, so I will write a small function that compares two trees. I will test the empty tree, one node, a lopsided tree and repeated values."
5. "An N-ary node has no fixed number of child positions, so I replace the markers with a child count. The reader loops that many times." If the round starts with the N-ary tree, start at this step.
6. "All four functions take $O(n)$ time. The recursion takes $O(h)$ space, and for a very deep tree I would replace it with a stack."
