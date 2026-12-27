# c042: solution

**Clarifying questions:**

- Is the tree a set, or can a value appear more than once? I assume a set, and a repeated insert returns `False`.
- What should delete do for a missing value? I return `False`.
- Which value type do we store? I start with integers. The C++ version is a template with a comparator.
- Must the tree stay balanced now, or is that a later discussion? I build the plain tree first.
- Do callers keep pointers or iterators to nodes? If they do, delete must relink nodes and may not copy values between them.

**Brute force:** Keep the values in an unsorted array. Search and delete scan the array, and insert must scan too because it checks for a repeat. Each operation costs $O(n)$. A sorted array brings search down to $O(\log n)$ with binary search, but insert and delete still shift $O(n)$ values.

**Optimal approach:** Every comparison with a node tells you which one of its two subtrees can hold the value. All three operations therefore walk a single path down from the root.

- **Search:** Go left when the value is smaller and right when it is larger. Stop on a match or when there is no node.
- **Insert:** Run the same walk. It ends at an empty link, and that link is the only place where a new leaf keeps the order valid.
- **Delete:** Find the node and its parent, and then look at the number of children.
  - With no child, clear the parent's link.
  - With one child, that child takes the node's place. Its whole subtree was already on the correct side of the parent.
  - With two children, find the successor, which is the next larger value. It is the leftmost node of the right subtree. Copy its value into the node and then remove the successor's old node.

The key insight is that the successor has no left child, because otherwise that child would be a smaller candidate. The hard case therefore turns into one of the two easy cases. The successor's value is also larger than everything on the left and smaller than everything else on the right, so the order still holds.

The code uses loops only. A plain tree can become a chain of $n$ nodes, and Python's default recursion limit is 1000.

**Why it is optimal:** Consider any search that only compares the target with stored values, where each comparison answers smaller, equal or larger. After $h$ comparisons, it can have asked about at most $1 + 2 + 4 + \dots + 2^{h-1} = 2^h - 1$ different values over all possible answers. Each of the $n$ values must be asked about before the search can confirm it. So $2^h - 1 \ge n$, and the worst case needs at least $\lceil \log_2(n+1) \rceil$ comparisons. The balanced version stays within a constant factor of this bound. The plain tree meets it only when its shape is good.

**Complexity:** Here $n$ is the number of values and $h$ is the height.

| Operation | Plain, random insert order | Plain, worst case | Balanced, worst case |
|---|---|---|---|
| `search` | $O(\log n)$ expected | $O(n)$ | $O(\log n)$ |
| `insert` | $O(\log n)$ expected | $O(n)$ | $O(\log n)$ |
| `delete` | $O(\log n)$ expected | $O(n)$ | $O(\log n)$ |
| `to_list`, `levels`, `height` | $O(n)$ | $O(n)$ | $O(n)$ |

The tree uses $O(n)$ space. The plain operations need $O(1)$ extra space. The balanced insert and delete keep the path in a list, which takes $O(\log n)$. The delete entry for the random column means one delete from a tree that was built by random inserts.

**Variants:**

- **Balanced version (AVL):** Each node also stores the height of its subtree. After an insert or a delete, walk back up the path, update each height, and compare the two sides. A difference of 2 is repaired with rotations.
  - A rotation lifts a child over its parent and moves one middle subtree across. It changes a constant number of links and keeps the sorted order.
  - If the left side is too tall and the left child leans left or is even, rotate the node right once.
  - If the left child leans right, rotate that child left first and then rotate the node right. The right side is the mirror image.
  - Stop climbing as soon as a subtree has the same height as before, because nothing above it can notice a change.

**Follow-ups:**

1. **Average and worst case:** Each operation costs one step per level, so the cost is $O(h)$.
   - **Worst case:** Sorted input makes a chain with $h = n$. Building that chain takes $0 + 1 + \dots + (n-1) = n(n-1)/2$ steps down.
   - **Average case:** Suppose that all $n!$ insert orders are equally likely. The first value is the root, so it splits the rest at a random rank, exactly as a random pivot does in quicksort. The sum of all node depths has the same recurrence as the number of quicksort comparisons.
   - **Exact value:** An average successful search visits $2(1 + 1/n)H_n - 3$ nodes, where $H_n$ is the harmonic number. This is about $1.39 \log_2 n$ for large $n$. For $n = 1000$ the formula gives 11.99. I built 200 random trees of that size with `solution.py` and measured 12.00.
   - **Limit of the claim:** The average is over random insert orders. Real data, such as timestamps or increasing order ids, often arrives nearly sorted, and then the worst case is the normal case. Many mixed inserts and deletes also break the assumption. Using the successor every time removes nodes from the right side and slowly makes the tree lean.
2. **Moving to AVL or red-black:** Search does not change in either case. Insert and delete get a repair step on the way back up.
   - **AVL:** Add a height or a two-bit balance factor to each node, and apply the rotation cases above. An insert needs at most one single or double rotation. A delete may need a rotation at every level.
   - **AVL height:** The thinnest tree of height $h$ has $N(h) = 1 + N(h-1) + N(h-2)$ nodes. This grows like the Fibonacci numbers, so $h \le 1.45 \log_2(n+1)$.
   - **Red-black:** Add one color bit to each node. The root is black, a red node has no red child, and every path from a node down to an empty link has the same number of black nodes. At least half of the nodes on any path from the root are black, so $h \le 2\log_2(n+1)$.
   - **Red-black insert:** Add the new node as red. If its parent is also red, look at the uncle. A red uncle means that you recolor and move the problem two levels up. A black uncle means that one or two rotations and a recolor finish the job.
   - **Red-black delete:** Removing a black node leaves one path short of a black node. Recoloring moves that shortage up, and at most three rotations end it.
3. **AVL or red-black:** AVL trees have the tighter height bound, so they suit workloads with many searches and few changes. Red-black trees do a constant number of rotations per change, so they suit frequent inserts and deletes. The common standard library versions of `std::map` use red-black trees, although the C++ standard only requires logarithmic cost. I would measure both on the real workload before I claim a winner.
4. **Repeated values:** Store a count in each node. Insert raises the count, and delete lowers it and removes the node at zero. Sending equal values to the right also works in a plain tree. It breaks in a balanced tree, because a rotation can move an equal value to the left side.
5. **Ownership in C++:** Each parent owns its children through `std::unique_ptr`, and the tree owns the root. The default destructor then calls itself once per level. On a deep chain this can overflow the call stack. `binary_search_tree.hpp` avoids that with a loop that rotates left children up and drops the root when it has no left child. The loop takes $O(n)$ time and no extra memory.
6. **When to avoid a binary tree:** Every step down can be a cache miss, because the nodes are scattered in memory. A sorted array wins for small or mostly read-only sets. A B-tree keeps many values per node, so it visits fewer nodes. A hash table gives $O(1)$ expected lookup when nobody needs the order, the next larger value or a range. An order book with a small range of prices can use an array indexed by price tick.

**Pitfalls:**

- Deleting the root has no parent to update. Test it with zero, one and two children.
- The successor can be the direct right child of the deleted node. Its parent is then the deleted node itself, so its old place is a right link and not a left link.
- The successor can have a right child. Forgetting to reattach it loses a whole subtree.
- After the successor's value is copied, two nodes briefly hold the same value. A second search for that value from the root then stops at the wrong node. Keep the successor and its parent from the first walk, and compare node identities when you unlink.
- The size must change only when the tree changes.
- In an AVL delete, the taller child can be even. A double rotation in that case leaves the tree unbalanced, so the double rotation needs a strict comparison.
- After a rotation, update the lower node's height before the upper one.
- In an AVL delete, one rotation may not be enough. Keep climbing until a height stays the same.
- "BST operations are $O(\log n)$" is wrong without the words "balanced" or "on average".

**C++ version:** `binary_search_tree.hpp` holds the plain tree in C++17, with delete named `erase`. A pointer to the owning link removes the special case for the root. `test_binary_search_tree.cpp` compares it with `std::set`. Both compiled without warnings from the code under `-Wall -Wextra`. All 24,259 checks passed, both with the address and undefined-behavior sanitizers and with a 512 KB stack. The same test crashed on that small stack when I put the default destructor back. The balanced version exists only in Python here.

**How to say it in the interview:**

1. "I will treat the tree as a set. A repeated insert and a delete of a missing value both return false. Is that fine?"
2. "Each comparison rules out one subtree, so every operation follows one path down. Search and insert are the same loop, and insert attaches a leaf where the loop ends."
3. "Delete has three cases. With zero or one child I splice the node out. With two children I bring up the successor, which has no left child, so I am back in the easy case."
4. "I will test the empty tree, each delete case at the root, and a successor that is the direct right child."
5. "Every operation costs the height. That is about 1.39 log n on average for random insert orders, and n for sorted input. Market data is often nearly sorted, so I would not rely on the average."
6. "To guarantee log n, I store a height per node and rotate on the way back up, which gives an AVL tree. A red-black tree stores a color, allows a bit more height, and does fewer rotations on delete."
