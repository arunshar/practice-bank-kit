# t013: Solution

**Clarifying questions:**

- Are both ends of an interval included? Yes.
- Can two intervals touch, such as `(1, 1), (2, 2)`? The statement says no, but a test does it. I accept them and I do not merge them.
- Is the index always valid? The statement says yes. I raise an error for a bad index, and I return an empty list for index 0 on an empty list.
- In the cipher book form, are the pieces sorted, or do they come in the order of the text? I assume text order.
- Is this one deletion, or a long series of them? The base task has one.

Let $n$ be the number of intervals and $V$ the number of covered integers.

**Brute force:** Write out every covered integer, delete one, and rebuild the intervals. This takes $O(V)$ time and space. For `(1, 1000000000)` that is a billion integers. A plain rebuild also merges touching intervals, which gives a wrong answer for the base task.

**Optimal approach:** The size of an interval is `end - start + 1`, so the integers inside it never have to be listed. Whole intervals can be skipped by subtracting their sizes from the index.

1. Set `remaining = index`.
2. For each interval, compare `remaining` with its size. If `remaining >= size`, subtract the size and go on.
3. Otherwise the target is `start + remaining`.
4. Keep the left part `(start, target - 1)` if `start < target`. Keep the right part `(target + 1, end)` if `target < end`.
5. Return the intervals before, the kept parts, and the intervals after.

Step 4 covers all four cases with two tests. A first value has no left part, a last value has no right part, a middle value has both, and a single value has neither.

For `[(4, 7), (10, 11), (13, 15)]` and index 5, the first interval has size 4, so `remaining` becomes 1. The second has size 2, so the target is $10 + 1 = 11$. Only the left part `(10, 10)` is kept.

**Why it is optimal:** Suppose that the target lies in interval $j$. A correct algorithm must look at every interval before $j$. If it skipped one that has a free integer after it, I could extend that interval by one integer. The input would still be valid, but every later position would shift, so the correct removed integer would change. The algorithm would give the same answer for both inputs, and one answer would be wrong. With $j = n$, this forces $\Omega(n)$ time in the worst case when nothing was computed in advance. Returning a new list also costs $\Omega(n)$, because the output can have $n + 1$ pairs.

**Complexity:** The time is $O(n)$ and the output takes $O(n)$ space. The search itself uses $O(1)$ extra space. The code here also copies the input while it checks it, which is another $O(n)$. Prefix sums with binary search find the interval in $O(\log n)$, but they need $O(n)$ time and space first. They help only when there are many lookups on a list that does not change.

**Variants:**

- **Cipher book:** The walk never uses the sorted order. It only adds up sizes, so the same code works for pieces in any order. `read_cover` checks its bounds first, because a negative start in Python would silently read from the end of the book.
- **Simplified cover:** Go through the pieces once. If a piece starts exactly 1 after the last kept piece ends, extend the kept piece. Otherwise append it. This takes $O(n)$ time. It gives the fewest pieces for this sequence of positions, because a piece can only step up by 1, so each other step needs a new piece.
- **Reason for the merge:** Deleting from a sorted cover never creates a new merge, because the deleted integer leaves a gap. In an unsorted cover it can. Deleting index 3 from `[(1, 3), (9, 9), (4, 6)]` removes the piece between two others, and they become `(1, 6)`. This is why I read the follow-up in text order. The source does not confirm that reading.
- **Limit of the merge:** `simplify_cover` keeps the same positions. The book may contain the same text elsewhere, and other positions could then use fewer pieces. That is a different question (t017 in this bank).

**Follow-ups:**

1. **Many deletions:** Keep the intervals in a balanced search tree. Each node also stores how many integers its whole subtree covers. To find an index, compare it with the count of the left subtree. Go left, stop here, or subtract and go right. A deletion then changes one node, removes it, or adds one node for a split. The code uses a treap, which is a search tree that stays balanced through random priorities. It cuts the tree at the value, drops the value, and joins the two parts. Each lookup, deletion or insertion takes $O(\log n)$ expected time, where $n$ is the current number of intervals, and the tree takes $O(n)$ space. The constructor joins the given intervals one at a time, so it takes $O(n \log n)$ expected time, and `get_intervals` takes $O(n)$.
   - A segment tree over a fixed array is awkward, because a split needs a new slot in the middle. The source sketches a tree but leaves out this split.
   - A skip list that stores covered counts on its links gives the same expected time.
   - For $10^4$ intervals, a plain list may be fast enough. I would measure before I build a tree.
2. **Insertions too:** If the value is covered, return at once. Otherwise look at the last interval below it and the first interval above it. Take each one that touches the value, and put back one joined interval. The tree does this in $O(\log n)$ expected time. With a plain list, binary search finds the place in $O(\log n)$, but shifting the list costs $O(n)$.
   - The source code has a bug here. It searches for the first start that is not below the value, and then checks only the interval before that place. Inserting 10 into `[(4, 7), (10, 11), (13, 15)]` therefore adds `(10, 10)` next to `(10, 11)`. The tests cover inserting a start, an end and an inside value.
3. **At most K additions:** The number of intervals drops only when a gap is filled completely. Filling a gap of size $g$ costs $g$ integers and saves exactly one interval. All gaps save the same amount, so take the cheapest ones first. If any $m$ gaps fit into $k$, then the $m$ smallest gaps also fit, so the greedy choice is best. Sorting takes $O(n \log n)$ time, and listing the added integers takes at most $O(k)$ more. For a very large $k$, I would return ranges instead of single integers.
   - The source counts touching intervals as separate in this step. I count them as joined, because nothing is missing between them.
4. **Delete a range of indices:** Find the values at the first and last index, cut the tree before the first and after the last, and drop the middle part. This is still $O(\log n)$ expected time, however many intervals disappear. On a plain list, one walk does it in $O(n)$.
5. **All indices known in advance:** Sort the $q$ indices, remove repeats, and walk the intervals once with a second pointer on the indices. This takes $O(n + q \log q)$ time and needs no tree. If each index refers to the row after the earlier deletions, they must be converted first, and the tree from follow-up 1 is the simpler answer.

**Pitfalls:**

- Using `remaining > size` puts the first integer of the next interval into the wrong interval.
- Forgetting the `+ 1` in `end - start + 1` breaks every index after the first interval.
- Merging touching intervals changes the answer in the base task. For `[(1, 1), (2, 2), (3, 3)]` and index 0, the answer is `[(2, 2), (3, 3)]`, but a version that merges returns `[(2, 3)]`. The source example uses index 1, where both versions agree, so it does not catch this bug.
- A negative index silently counts from the end in Python, so check it.
- Changing the input list while you walk it surprises the caller.
- In the tree, every node on the path needs its count updated after a change.
- The tree code is recursive. Its depth is $O(\log n)$ in expectation, so Python's limit of 1000 is not a practical concern. A sorted insert into a tree without balancing would hit it.

**How to say it in the interview:**

1. "I will confirm that both ends are included, and ask whether touching intervals should stay separate."
2. "Writing out all integers is the simple way, but one interval can hold a billion of them. I only need the sizes."
3. "I walk the intervals and subtract sizes until the index falls inside one. Then the target is the start plus what is left."
4. "I keep a left part and a right part when they are not empty. That handles the first, last, middle and single cases together." Then I write the code and run one test for each case.
5. "One deletion takes linear time, and that is needed without any preparation. For many edits, I use a balanced tree that stores covered counts."
6. "For the K additions, each filled gap saves one interval, so I fill the smallest gaps first."
