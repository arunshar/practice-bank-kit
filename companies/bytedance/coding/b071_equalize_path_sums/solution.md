# b071 solution: Equalize root-to-leaf sums in an N-ary tree

**Clarifying questions:**

1. Which nodes may I raise? Can I raise the root and the inner nodes, or only the leaves? This is the question to ask before any code, because the second source example gives 2 under one reading and 4 under the other.
2. Can an operation only add 1, or can it also subtract 1? The source says that it only adds, and the up-or-down version is a separate variant below.
3. Can values be negative? I assume yes. The method does not change, but a maximum must not start at 0.
4. What should an empty tree return? I assume 0 for the tree. For the warm-up, I raise an error on an empty array.
5. How deep can the tree be? A depth near 1,000 breaks plain recursion in Python, and before Python 3.12 the short version below already fails near 500.
6. Do you want only the count, or also the increments for each node? The same pass gives both.

**Brute force:** Try every way to spend 0 increments, then every way to spend 1, and so on, until all path sums are equal. Let $n$ be the number of nodes and $C$ the answer. There are $\binom{C+n}{n}$ ways to spend at most $C$ increments on $n$ nodes, and each check walks all the paths. This is far too slow beyond tiny trees, but it is a good test oracle.

**The two readings:** The source example `1(2(2, 2), 3(3, 3))` shows the conflict. Its path sums are 5, 5, 7 and 7.

- **Any node:** Raise the inner node of value 2 two times. Both of its paths grow by 2, so the answer is 2.
- **Leaves only:** Raise each of the two leaves of value 2 by 2, so the answer is 4. The source states this answer.

The source also says that the interviewer accepted the bottom-up method below, and that method gives 2 on this tree. So the stated answer and the accepted method do not use the same rule. I would show both numbers to the interviewer and let the interviewer choose. The first source example, `2(3, 4)`, gives 1 under both readings, so it does not help to decide.

**Optimal approach for any node:** An increment on a node raises every path that goes through it. When several paths are short by the same amount, one increment on a shared ancestor repairs all of them. The rule is therefore to fix a shortfall at the highest node where all the paths below share it.

Work from the leaves up. Let $D(v)$ be the common sum from node $v$ down to its leaves, after the subtree of $v$ has been equalized.

- For a leaf, $D(v) = val(v)$.
- For an inner node with children $c_1, \dots, c_k$, all the children must end with the same downward sum. No child can go down, so the cheapest common value is $M = \max_i D(c_i)$.
- Child $c_i$ is raised by $M - D(c_i)$. One raise of the child lifts every path below it.
- The node then reports $D(v) = val(v) + M$ to its parent.

The answer is the sum of all the raises $M - D(c_i)$ over the whole tree. This is the whiteboard version:

```python
def min_increments(root):
    total = 0

    def down(node):
        nonlocal total
        if not node.children:
            return node.val
        sums = [down(child) for child in node.children]
        target = max(sums)
        total += target * len(sums) - sum(sums)
        return node.val + target

    if root is not None:
        down(root)
    return total
```

This is the trace for `1(2(4, 5), 3)`, where the original path sums are 7, 8 and 4:

| node | child sums | target | raises | cost so far | sum reported up |
|---|---|---|---|---|---|
| 4 | none | none | none | 0 | 4 |
| 5 | none | none | none | 0 | 5 |
| 2 | 4, 5 | 5 | leaf 4 by 1 | 1 | 7 |
| 3 | none | none | none | 1 | 3 |
| 1 | 7, 3 | 7 | leaf 3 by 4 | 5 | 8 |

**Optimal approach for leaves only:** Each leaf lies on exactly one root-to-leaf path, so a raise of one leaf changes one path sum and nothing is shared. Walk down from the root and carry the path sum. Let $S_{\max}$ be the largest original path sum. Each leaf with path sum $S$ needs $S_{\max} - S$ operations, so the answer is $\sum_{leaf} (S_{\max} - S)$. No path can go down, so the common target is at least $S_{\max}$, and a higher target costs more for every leaf. For the second source example the sum is $2 + 2 + 0 + 0 = 4$.

**Why it is optimal:** This proof covers the any-node reading. Let $f(v)$ be the cost that the method spends inside the subtree of $v$. Let $F(v, s)$ be the true smallest cost to give every path from $v$ down to a leaf the sum $s$. The claim is that no solution exists for $s < D(v)$, and that $F(v, s) = f(v) + (s - D(v))$ for $s \ge D(v)$. I prove it by induction from the leaves up.

- For a leaf, the only way to reach $s$ is to raise the leaf by $s - val(v)$, so the claim holds.
- For an inner node, let the solution raise $v$ by $x \ge 0$. Each child must then reach the same sum $t = s - val(v) - x$. By the claim for the children, $t$ must be at least $M$, so $s \ge val(v) + M = D(v)$.
- The cost is $x + \sum_i \big(f(c_i) + t - D(c_i)\big)$. If $t$ drops by 1, then $x$ grows by 1 and the children save $k \ge 1$. The cost does not grow, so $t = M$ is a best choice.
- With $t = M$, the raise on $v$ is $x = s - D(v)$, and the rest of the cost is $f(v)$. This proves the claim.

At the root, the lowest cost is at $s = D(root)$, and it equals $f(root)$. This is the number that the method returns.

The running time also matches a lower bound in the worst case. Take a root with $n - 1 \ge 2$ leaves, and suppose that an algorithm skips the value of one leaf. Raise that leaf by 1. If it was below the maximum, then the true answer falls by 1. If it was a maximum, then every other leaf needs one more increment. The true answer changes in both cases, but the algorithm sees the same input. A correct algorithm must therefore read every leaf of this tree, which takes $\Omega(n)$ time. The root value has no effect on the answer, so the argument covers only the leaves.

**Complexity:** Here $n$ is the number of nodes and $h$ is the height of the tree.

| function | time | extra space |
|---|---|---|
| `min_increments`, `increment_plan` | $O(n)$ | $O(n)$ |
| `min_increments_leaves_only` | $O(n)$ | $O(n)$ |
| `min_increments_recursive` | $O(n)$ | $O(n)$ in the worst case, for the call stack and the lists of child sums |
| `min_increments_from_parents` | $O(n)$ | $O(n)$ |
| `min_steps_up_or_down` | $O(n \log n)$ | $O(n)$ |
| `most_frequent` | $O(m)$ expected for $m$ numbers | $O(u)$ for $u$ distinct values |

These counts treat one integer addition as one step.

**Variants:**

1. **Warm-up:** Count each value in a hash map. Then take the maximum by the key `(count, -value)`. The higher count wins, and the negation makes the smaller number win a tie. One pass is also enough. Keep the best element so far, and after each count update, replace it when the new count is higher, or when the count is equal and the number is smaller. If extra memory is not allowed, sort in place and scan the runs. The scan meets smaller values first, so replacing the best only on a strictly higher count gives the same tie rule.
2. **Return the plan:** The raise $M - D(c_i)$ belongs to child $c_i$, so store it there. The root gets 0. Other plans can have the same total. For example, when a node has one child, a raise on the node can move to that child at no extra cost.
3. **Parent array input:** Check that every parent index is an integer in the range from -1 to $n - 1$, and find the one root. Build the child lists, run the same pass, and confirm that it reached all $n$ nodes. If it did not, the missing nodes hang from a cycle. The range check must come first, because an index of -2 would silently read from the end of a Python list.
4. **Steps up or down:** The maximum is no longer the right target, because a high child can come down.
   - Keep an interval $[low, high]$ for each subtree. It holds the downward sums that the subtree can reach at its lowest cost. For a leaf, both ends equal the value.
   - Every unit outside the interval costs exactly 1 more, because one step on the top node of the subtree moves all its paths together.
   - A node with $k$ children picks a common sum with the lowest total distance to the $k$ intervals. Sort the $2k$ endpoints. Every value between the $k$-th and the $(k+1)$-th endpoint is a best choice.
   - Outside that range, the total distance grows by at least 1 per unit, so a step on the node itself is never worse. The new interval is the two middle endpoints plus the value of the node.
   - For `0(0, 0, 9)`, the endpoints are 0, 0, 0, 0, 9, 9. The third and the fourth are both 0, so the cost is 9.

**Follow-ups:**

1. **Why is the target never above the largest original path sum?** The proof shows that $D(root)$ is the smallest sum that is possible. Each step picks the largest child, so $D(root)$ is the largest original path sum. Any target that is $d$ higher costs exactly $d$ more, because a cheapest way to add $d$ to all paths is to raise the root $d$ times.
2. **What happens at 50,000 levels?** The recursive version raises `RecursionError`, because Python's default limit is 1000 frames. Before Python 3.12, the list comprehension used a second frame per level, so the limit was near 500 levels. I list the nodes in preorder with my own stack, and then I loop over that list in reverse. Each child comes before its parent in the reverse order, so its sum is ready. The tests cover this depth.
3. **What if your result and the example disagree?** I do not change the code at once. I say that my method returns 2 because it raises the shared parent, and I show the two raises by hand. Then I ask whether inner nodes may be raised. If the answer is no, I switch to the leaves-only formula, which gives 4. If the answer is yes, I say that the example needs a correction and I keep the method. Both methods walk the tree once, so the change is small.
4. **What if an increment on $v$ costs $w(v) \ge 0$?** Raising a whole subtree by 1 has a cheapest price $m(v)$. For a leaf, $m(v) = w(v)$. For an inner node, $m(v) = \min\big(w(v), \sum_i m(c_i)\big)$, because I either raise $v$ or raise all its children. The answer is the sum of $(M - D(c_i)) \cdot m(c_i)$ over all children. The pass is still $O(n)$.
5. **What if values change often?** For each inner node, store its number of children $k$, the total of the child sums, and the child sums in a balanced tree or a heap with lazy deletion. Its cost is $k \cdot M$ minus the total. After a change, walk up from the node and repair one entry per level. Stop as soon as a reported sum $D$ does not change, because nothing above it can change either. One update costs $O(h \log n)$ in the worst case, amortized if the heap is lazy. A very deep tree would need a stronger structure.

**Pitfalls:**

- In the any-node reading, raising each leaf by its own shortfall counts shared shortfalls several times. The example `0(1(1, 1, 1), 5)` shows the error, because it gives 9 in place of 3.
- Starting the maximum at 0 breaks trees with negative sums. Take the maximum over the real children, and handle a leaf separately.
- The node must report its value plus the target. Reporting the target alone, or its old smaller sum, spoils every level above.
- A node with one child needs no raise there, but it must still pass the sum up.
- In the warm-up, `max` with the key `(count, value)` picks the larger number on a tie, which is wrong here.
- `Counter.most_common(1)` breaks ties by the first appearance and not by the smaller value.
- Do not start the code before you know which nodes may be raised. The two readings agree on many small trees, so a single passing example does not show that you picked the right one.

**Tests to write in the round:** The source says that the round grades the tests that you write and run. This is a small harness to write from a blank file. I ran it with `most_frequent` and `min_increments` from `solution.py`.

```python
class Node:
    def __init__(self, val, children=None):
        self.val = val
        self.children = children or []

def check(name, got, want):
    print("ok  " if got == want else "FAIL", name, got, want)

check("warm-up tie", most_frequent([3, 1, 3, 1, 2]), 1)
check("warm-up one", most_frequent([7]), 7)
check("source 1", min_increments(Node(2, [Node(3), Node(4)])), 1)
pair = [Node(2, [Node(2), Node(2)]), Node(3, [Node(3), Node(3)])]
check("source 2, any node", min_increments(Node(1, pair)), 2)
check("single node", min_increments(Node(9)), 0)
check("chain", min_increments(Node(4, [Node(7, [Node(1)])])), 0)
check("shared gap", min_increments(Node(0, [Node(1, [Node(1), Node(1)]), Node(5)])), 3)
```

Run at least one test for each of the two problems before you say that you are done. The last test is useful because three separate things must be right: the maximum, the charge for the shared parent, and the sum that goes up.

**Source notes:** The source prints two examples. The first answer, 1, is correct under both readings. The second answer, 4, is correct only when the leaves alone can be raised, and the any-node answer is 2. The other examples in question.md are mine, and the tests compare the code with brute-force searches for both readings.

**How to say it in the interview:**

1. "Let me confirm the rules. I can only add 1, and values may be negative. May I raise inner nodes, or only leaves? On your second example the first rule gives 2 and the second rule gives 4."
2. "For the warm-up, I count with a hash map and take the maximum by count, and then by the smaller value."
3. "In the tree, one increment on a node lifts every path below it. So I want to fix a shared shortfall as high as possible."
4. "I go bottom-up. The children of a node must all match, and they can only go up, so I raise each one to the largest child sum. I add those gaps to the answer and report my value plus that maximum."
5. "It is optimal because a higher common target would save one step at the parent, at best, and it would cost at least one step in the children."
6. "It takes linear time. I will run my tests for both problems now, and I can switch to an explicit stack if the tree is deep."
