# f063 solution: Count nodes equal to the average of their subtree

The two keywords in the source are tree and depth-first search.

**Clarifying questions:**

1. How is the average rounded? I assume that it rounds down, which is the standard form. The source gives only a title, so this is the first question to ask.
2. Does the subtree include the node itself? I assume yes, so every leaf counts.
3. Can values be negative? The standard limits say no. If they can, I need to know whether -1.5 becomes -2 or -1. I assume -2.
4. How deep can the tree be? I assume that it can be one long chain.
5. Can the tree be empty? I return 0 in that case.

**Brute force:** For each node, walk its whole subtree, add the values, count the nodes and compare. A node at depth $d$ is read once for itself and once for each of its $d$ ancestors. With $n$ nodes and height $h$ (counted in edges), the time is $O(n(h+1))$, which becomes $O(n^2)$ on a chain. The test file uses this method as an independent check.

**Optimal approach:** The key insight is that a parent cannot use the averages of its children, but it can use their sums and sizes. Let $S(v)$ be the sum of the subtree at $v$ and $C(v)$ its number of nodes. Then

$$S(v) = \text{val}(v) + S(\text{left}) + S(\text{right}), \qquad C(v) = 1 + C(\text{left}) + C(\text{right}).$$

A missing child gives $(0, 0)$. So one postorder walk, which finishes both children before their parent, has everything it needs at each node. The node counts when $\text{val}(v) = \lfloor S(v) / C(v) \rfloor$.

The recursive version is short, and it is the one to write first in an interview:

```python
def count_average_nodes(root):
    matches = 0

    def totals(node):
        nonlocal matches
        if node is None:
            return 0, 0
        left_sum, left_size = totals(node.left)
        right_sum, right_size = totals(node.right)
        total = left_sum + right_sum + node.val
        size = left_size + right_size + 1
        matches += node.val == total // size
        return total, size

    totals(root)
    return matches
```

The file `solution.py` does the same walk with an explicit stack. Each node is pushed a second time under its children, with a flag that says that the children are done. A second list holds the finished pairs until the parent takes them.

On `[4,8,5,0,1,null,6]`, the leaves 0, 1 and 6 match. Node 8 has the pair (9, 3), so its average is 3 and it fails. Node 5 has the pair (11, 2), so its average is 5 and it matches. The root has the pair (24, 6), so its average is 4 and it matches. The total is 5.

**Why it is optimal:** Any correct algorithm must read every value when $n \ge 2$. Take the tree where every value is 0, so the answer is $n$, and suppose that the algorithm skips node $v$. Change the value of $v$ to some $M \ge n$.

- If $v$ has a child, its new average is at most $M/2$, so $v$ no longer matches.
- If $v$ is a leaf, its parent still has the value 0. The parent's subtree has at most $n$ nodes, so its new average is at least $\lfloor M/n \rfloor \ge 1$, and the parent no longer matches.

The answer drops in both cases, but the algorithm cannot see the change. So the time is $\Omega(n)$, and one walk matches that bound.

**Complexity:** The time is $O(n)$, because each node is pushed twice and does constant work. The extra space is $O(h + 1)$. The stack keeps at most two waiting entries per level, and the second list keeps at most one finished left pair per level plus the newest pair. On a chain, $h$ is $n - 1$.

**Variants:** I added both, because the source shows none.

- **Exact average:** Compare $\text{val}(v) \cdot C(v)$ with $S(v)$. This needs no division, so nothing is rounded. A comparison with `total / size` uses floating point, and it gives a wrong match for the tree $[10^{17}, 10^{17}+16]$. The cost stays the same.
- **Parent array:** There are no child pointers, so work from the leaves upward. Count the unfinished children of each node and start with the nodes that have none. When a node finishes, add its sum and size to its parent, and release the parent after its last child. Nodes on a cycle never reach zero, so a short finished count reveals a cycle. This takes $O(n)$ time and $O(n)$ space. It handles any number of children and several roots without extra code.

**Follow-ups:** The source shows none, so these answer the practice questions that I added.

1. **Long chain:** The recursive version fails on a left chain of 1000 nodes under Python's default recursion limit of 1000. I ran it, and it raised `RecursionError`, although 1000 nodes is inside the standard limits. The version with an explicit stack passes a test with 20,000 nodes.
2. **Negative values:** Python's `//` rounds toward negative infinity. In C++ and Java, integer division rounds toward zero, so -3 divided by 2 gives -1 there and -2 in Python. The two rules agree when no sum is negative. I would confirm the rule before I port the code. In Java, `Math.floorDiv` gives the Python behavior.
3. **Leave out the node itself:** The same pair is enough. Compare the value with `(total - val) // (size - 1)`. A leaf has no other nodes, so its average is undefined. I would ask, and I would not count leaves by default.
4. **Single value changes:** Store the sum, the size and a match flag at each node, plus a parent pointer. When a value changes by $\delta$, only the node and its ancestors get new sums. Add $\delta$ to each of these sums, test each node again, and adjust the count when a flag flips. An update costs $O(d+1)$ for a node at depth $d$, and reading the count costs $O(1)$. A deep tree makes updates slow, so I would ask about its shape.
5. **One thread is not enough:** Each subtree can return three numbers, which are its sum, its size and its number of matches. All three combine by addition, so separate subtrees can run on separate workers. Cut the tree into subtrees of moderate size, process those in parallel, and finish the small top part on one thread. A chain has no separate subtrees to split, so this plan gives no speedup there.

**Pitfalls:**

- The average of the child averages is wrong when the children have different sizes. The tree `[4,0,8,null,null,8,8]` catches this.
- The size must include the node itself. Without it, a leaf divides by zero.
- Python's `/` returns a float, so `val == total / size` silently solves the exact variant. It loses node 5 in the standard example.
- `round` and `int` follow other rules than rounding down. The tree `[2,1]` catches the first one, and a negative sum catches the second one.
- In C++ or Java, check the size of the sum. The standard limits allow at most $1000 \cdot 1000 = 10^6$, which fits in 32 bits, but larger limits may not.
- In the parent array, a parent of -2 would silently read from the end of a Python list, so the code checks every index first.

**How to say it in the interview:**

1. "I will restate it. For each node I compare its value with the rounded-down average of its subtree, and the subtree includes the node. Is that the rounding rule that you want?"
2. "The direct way sums every subtree again, and that is quadratic on a chain."
3. "Averages do not combine, but sums and sizes do. So each call returns a sum and a size, and the parent finishes in constant time."
4. "I will write the recursive postorder walk first. If the tree can be deep, I will switch to an explicit stack."
5. "This takes linear time, because each node is handled once. The extra space is the height of the tree."
6. "I will test a single node, a tree where the average rounds down, children of different sizes, and a one-sided tree."
