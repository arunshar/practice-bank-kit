# p107: solution

Only the title of this problem was available. The rules come from the assumptions in `question.md`. Nothing was reused from another bank. The closest lookup hit counts a linked chain, which is a different task.

**Clarifying questions:**

- Is the tree guaranteed to be complete, or must I check it?
- Should the count be faster than visiting every node?
- What does the existence check take: a level-order position, a value or a node reference?
- Are positions counted from 0 or from 1?
- Can the tree change while I read it?

**Brute force:** Visit every node with a stack and add one for each. This takes $O(n)$ time. The stack holds $O(h)$ entries, where $h$ is the height. It ignores the fact that the tree is complete.

**Optimal approach:** All levels above the last one are full, so only the size of the last level is unknown.

1. Follow left links from the root to get the height $h$. The height is the number of links on that path.
2. Number positions level by level, with the root at 1. The last level holds positions $2^h$ to $2^{h+1}-1$.
3. Position $2^h$ is filled. The filled positions form one unbroken block from the left, so binary search for the largest filled one.
4. To test position $p$, write $p$ in binary and drop the leading 1. Read the remaining digits from left to right. A 0 means go left and a 1 means go right.

That largest filled position is the node count. For six nodes, $h=2$ and the search covers positions 4 to 7. Position 6 is `110` in binary, so the path is right and then left.

**Why it is optimal:** Trees of one height differ only on the last level. So any correct method must read at least $h$ links to reach that level. My method reads $O(h^2)$ links. I have not proved that $h^2$ is a lower bound for this pointer version, so I do not claim it.

For the hidden tree variant there is a proof. Each call to `exists` gives one yes or no answer. A tree of height $h$ has $2^h$ possible sizes, so at least $h$ calls are needed in the worst case. Doubling and then binary search uses $O(\log n)$ calls, which matches that bound up to a constant factor.

**Complexity:** The height walk takes $O(\log n)$. The binary search makes at most $h$ tests, and each test walks at most $h$ links. The total is $O(\log^2 n)$ time and $O(1)$ extra memory.

**Variants:**

- **Does a node exist:** Walk the binary digits of the position. It takes $O(\log n)$ time, and it stops early at a missing child.
- **Hidden tree:** Test positions 1, 2, 4, 8 and so on until one is empty. Then binary search between the last filled and the first empty position.
- **Check the promise:** Visit the tree level by level and include the missing children. A node that appears after a missing one means the tree is not complete. This takes $O(n)$.
- **Any binary tree:** Count with an explicit stack in $O(n)$. A recursive version can pass Python's recursion limit of 1000 on a long chain.

A second common answer for the base problem moves down the tree. At each node, measure the height of the right subtree along its left links. If it is one less than the height of the current subtree, the left subtree is perfect and you continue to the right. Otherwise the right subtree is perfect and you continue to the left. You add the size of the perfect side in one step. It also takes $O(\log^2 n)$.

**Follow-ups:**

1. **Running time in terms of n:** The height of a complete tree is $\lfloor \log_2 n \rfloor$. The count therefore takes $O(\log^2 n)$. For about a million nodes, $h$ is 19, so the work is a few hundred link reads.
2. **Stored subtree sizes:** The count becomes $O(1)$, because the root holds it. Each insert or delete must then update every ancestor, which is $O(\log n)$. Each node also needs one more field.
3. **Array storage:** The count is the length of the array, if the array has no unused slots. With a fixed buffer and empty markers at the end, binary search for the first empty slot in $O(\log n)$, because each test is one array read.
4. **Input that is not complete:** The fast count can return a wrong number without any error. A full check has to look at the whole tree, because one misplaced node can sit anywhere. So the cheap choices are to trust the caller or to check once when the tree is built.
5. **Concurrent changes:** A count taken during inserts may match no single moment. A reader and writer lock gives a consistent answer. Another choice is to let the writer keep a size counter and publish it with each change.

**Pitfalls:**

- Using `(low + high) // 2` while also setting `low = middle` loops forever when two positions remain. Round the middle up.
- Mixing up height in links and height in levels shifts the search range by one level.
- A position of 0 or below has no binary path. Reject it before the walk.
- Comparing only the leftmost and rightmost depth detects a perfect tree, but it does not count the other shapes.
- Calling the answer $O(\log n)$ is wrong for linked nodes, because each test costs a walk.

**How to say it in the interview:**

1. "A full traversal is $O(n)$. It works, but it does not use completeness."
2. "Only the last level is unknown, and it is filled from the left."
3. "So I can binary search for the last filled position on that level."
4. "The binary form of a position gives me the path from the root, so one test costs one walk."
5. "That is at most $h$ tests of $h$ steps, so $O(\log^2 n)$ time and $O(1)$ memory."
6. "I will check sizes 0, 1, a full last level and a last level with one node."
