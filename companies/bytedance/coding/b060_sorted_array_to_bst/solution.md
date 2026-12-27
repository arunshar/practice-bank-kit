# b060 solution: Height-balanced search tree from a sorted array

**Clarifying questions:**

1. Are the values strictly increasing? I assume yes, and I raise an error on a repeat.
2. Does balanced mean that the two heights differ by at most one at every node? I assume this common meaning.
3. May I return any valid tree? I assume yes, because several can be valid.
4. What should an empty array return? I assume `None`.
5. Do you want me to write the node class and a small check? I offer it, because the editor may start as a blank file.

**Brute force:** Try every value as the root, build every left and right subtree in the same way, and keep a tree that is balanced. The number of search trees on $n$ values is the Catalan number, which grows roughly like $4^n / n^{1.5}$. The test file uses this idea as its oracle for up to 8 values.

A simpler first version picks the middle but passes slices such as `nums[:mid]`. Each level of the recursion then copies about $n$ values, so the time is $O(n \log n)$.

**Optimal approach:** The middle value should be the root.

In-order means left subtree, then node, then right subtree. A search tree read in-order gives its values in sorted order, so `nums` is already the in-order list. Choosing `nums[mid]` as the root fixes the rest: the values before `mid` form the left subtree, and the values after it form the right subtree. The middle makes the two sides differ in size by at most one, and the same step repeats on each side.

```python
def build(lo, hi):              # the half-open range nums[lo:hi]
    if lo == hi:
        return None
    mid = (lo + hi) // 2
    return TreeNode(nums[mid], build(lo, mid), build(mid + 1, hi))
```

The call passes two indices, so nothing is copied. The function `sorted_array_to_bst` adds one pass that checks the input.

**Why it is correct:**

- **Search order:** Everything in `nums[lo:mid]` is smaller than `nums[mid]`, and everything in `nums[mid+1:hi]` is larger. This holds at every node.
- **Balance:** Let $h(m)$ be the height that `build` gives to a range of $m$ values. The larger side has $\lfloor m/2 \rfloor$ values, and $h$ never decreases as $m$ grows. Both facts give $h(m) = 1 + h(\lfloor m/2 \rfloor)$ with $h(0) = 0$, so $h(m) = \lfloor \log_2 m \rfloor + 1$ for $m \ge 1$. Adding one value raises this height by at most one. The two sides differ in size by at most one, so their heights differ by at most one.

**Why it is optimal:** The output has $n$ new nodes, and creating them takes at least $n$ steps. The $O(n)$ time therefore matches the lower bound. The height is also the smallest possible, because a binary tree of height $h$ holds at most $2^h - 1$ nodes. The question does not ask for this extra property.

**Complexity:**

| Function | Time | Extra space besides the output |
|---|---|---|
| `sorted_array_to_bst` | $O(n)$ | $O(\log n)$ for the call stack |
| `sorted_list_to_bst` | $O(n)$ | $O(\log n)$ for the call stack |
| `sorted_array_to_count_bst` | $O(n)$ | $O(d)$ for $d$ distinct values |
| `rebalance_bst` | $O(n)$ | $O(n)$ for the value list |
| `is_height_balanced_bst` | $O(n)$ | $O(n)$ for the node list and heights |

**Variants:**

1. **Sorted linked list:** A list has no fast access to its middle, so I change the order of the work. I count the nodes first. Then `build(count)` builds the left subtree, takes the current list node as the root, moves the pointer one step, and builds the right subtree. The left call uses up exactly the smaller values, so the pointer stands on the right node when the root needs it. Each list node is read once in the build, and the time is $O(n)$.
2. **Repeated values:** Putting equal values on one fixed side can make balance unreachable. Take `[2, 2, 2]` with the rule that equal values go right. No left subtree can hold anything, so the only shape is a chain, and its root has heights 0 and 2. I store a count in each node instead. I group equal neighbors into pairs of value and count, and I build on the pairs.
3. **Rebalance a tree:** I read the old tree in-order into a list and run the base solution on it. The old tree can be a chain, so the in-order walk uses its own stack. A production version can reuse the old nodes, but I return new ones so that the caller's tree stays intact.
4. **Check an answer:** Two rules need two checks. The in-order values must strictly increase. The heights are computed from the bottom up, and the check fails when two sibling heights differ by more than one. I list parents before children and read that list in reverse, so a deep chain does not overflow the call stack.

**Follow-ups:**

1. **Which middle:** Both choices are correct. An even range has two middle positions, and either one leaves sides that differ in size by exactly one. My code takes the upper middle. The choice only changes which valid tree comes out.
2. **Inserting one by one:** Inserting sorted values into a plain search tree makes a chain. The total time is $O(n^2)$, and the result is not balanced. A self-balancing tree such as an AVL tree fixes the balance but takes $O(n \log n)$ time and much more code. The sorted order already tells us where each value goes.
3. **Recursion depth:** The range halves at each step, so the depth is about $\log_2 n$. For 100,000 values the tree has 17 levels, which is far below Python's limit of 1000. Walking an unknown input tree is different, because it can be a chain, so I use a stack there.
4. **Slow and fast pointers:** This method finds the middle by walking the list again for every range. Each level of the recursion walks about $n$ nodes, so it takes $O(n \log n)$ time. It is easy to explain. The in-order build takes $O(n)$ time with the same $O(\log n)$ stack. Copying the list to an array also takes $O(n)$ time, but it uses $O(n)$ extra space.
5. **Unsorted array:** I sort first, which takes $O(n \log n)$ time, and I handle repeats. If the values can only be compared, no method can beat this order of growth in the worst case. Reading a finished search tree in-order takes $O(n)$ time and gives sorted output, so a faster build would also sort faster than the known $\Omega(n \log n)$ comparison bound.
6. **Later inserts and deletes:** I use a self-balancing tree. An AVL tree keeps exactly this height rule with rotations, and each update takes $O(\log n)$ time. A red-black tree allows a looser balance and often does fewer rotations. If updates come in rare large batches, merging the sorted batch and rebuilding takes $O(n + k)$ time for $k$ new values.
7. **Static data:** A binary search on the sorted array answers lookups in $O(\log n)$ time with no pointers, and it uses memory better. The tree helps when nodes must carry pointers or when updates will follow. For data on disk, a B+ tree built from sorted input is the usual choice, because each page read then covers many keys.
8. **Many correct outputs:** I test the rules. The in-order values must equal the input, and every node must be balanced. For small sizes I also list every search tree, filter the balanced ones, and check that my output is in that set. There are 1, 1, 2, 1, 4, 6 and 4 valid trees for 0 to 6 values.

**Pitfalls:**

- Mixing range styles causes most bugs. With a half-open range the left call is `build(lo, mid)`. With a closed range it is `build(lo, mid - 1)`, and the empty test is `lo > hi`.
- Slices give a correct answer, but they raise the time to $O(n \log n)$.
- `lo + hi` can overflow a 32-bit integer in C++ or Java on very large ranges. Use `lo + (hi - lo) / 2` there.
- In the linked list version, the root must be read after the left subtree is built. Reading it first gives the wrong order.
- A checker that compares each node only with its own children misses deeper order errors, such as 6 below 3 on the left side of 5.
- A checker that tests balance only at the root misses unbalanced nodes further down.
- A recursive checker that recomputes heights at every node takes $O(n \log n)$ time on a balanced tree. Returning the height from the same pass avoids the repeated work.

**How to say it in the interview:**

1. "I will confirm that the values are strictly increasing, that balanced means a height gap of at most one at every node, and that any valid tree is fine."
2. "The sorted array is the in-order walk of the tree I want. Once I choose a root, the left and right value sets are fixed."
3. "I choose the middle, so the two sides differ in size by at most one. I repeat on index ranges and copy nothing."
4. "The height depends only on the size of the range, and one extra value adds at most one level. That proves the balance."
5. "The time is O(n), which matches the cost of creating n nodes. The call stack is O(log n)."
6. "I will trace one, two and five values, and then I will check the result with an in-order walk and a height check. If you want the linked list version, I build the tree in in-order with one moving pointer."
