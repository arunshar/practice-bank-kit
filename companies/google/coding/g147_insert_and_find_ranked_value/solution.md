# g147: solution

Let $n$ be the number of stored values. I count one comparison of two values as one step.

**Clarifying questions:**

- Does `k` start at 0? Yes, `findLargest(0)` is the maximum.
- Do equal values take separate ranks? Yes.
- Is `k` different in each call? Yes, and this rules out a structure built for one rank.
- What is the mix of inserts and finds? How many values are there, and in what range?
- What should happen when `k` is too large? I raise `IndexError`.

**Brute force:** Keep an unsorted list. `insert` appends in $O(1)$ amortized time. `findLargest` sorts a copy from largest to smallest and reads index `k`, which takes $O(n \log n)$ time. This puts the cost on the operation that should be fast.

**Optimal approach:** Keep the values sorted all the time.

1. `insert` finds the right position with binary search and puts the value there.
2. `findLargest(k)` reads index `-1 - k` of the list, which is sorted from smallest to largest.

The stated priority is a fast `findLargest`, and this makes it one index lookup. The source treats the sorted array as the baseline and then discusses balanced trees. So say clearly which workload each design fits, and offer variant 1 when inserts are also frequent.

**Why it is optimal:** `findLargest` takes $O(1)$ time, and no method can do better than constant time.

There is also a limit on both operations together. Insert $n$ values and then ask for every rank. The answers are the values in sorted order, and sorting by comparisons takes $\Omega(n \log n)$ comparisons. So if each find uses $O(1)$ comparisons, the inserts need $\Omega(\log n)$ comparisons on average. Binary search meets that.

The extra cost of `insert` is moving up to $n$ references to make room. I do not claim that this is needed. A tiered vector keeps about $\sqrt{n}$ blocks, each in a circular buffer. It still finds an index in $O(1)$ and inserts in $O(\sqrt{n})$ amortized time. I have not implemented it.

**Complexity:**

| Design | `insert` | `findLargest` | Space |
|---|---|---|---|
| Sorted list (base) | $O(n)$, with $O(\log n)$ comparisons | $O(1)$ | $O(n)$ |
| Balanced tree with sizes (variant 1) | $O(\log d)$ | $O(\log d)$ | $O(d)$ |
| Fenwick tree (variant 2) | $O(\log V)$ | $O(\log V)$ | $O(V)$, also the setup time |
| Heap for one rank (variant 3) | $O(\log k)$ | $O(1)$ | $O(k)$ |

Here $d$ is the number of distinct values ever inserted, and $V$ is the number of possible values in the range. In the last row read $k$ as $k + 1$, so that rank 0 costs $O(1)$.

**Variants:**

1. **Both operations are frequent:** Use a binary search tree that stays balanced. Each node stores a value, its number of copies, and the number of copies in its whole subtree.
   - *Find:* Let `larger` be the size of the right subtree. If `k < larger`, go right. If `k < larger + copies`, this node holds the answer. Otherwise subtract `larger + copies` from `k` and go left.
   - *Insert:* Walk down to the place of the value, add one copy, and update sizes on the way back. My code is an AVL tree, so it rotates when the two heights at a node differ by more than one. The height stays $O(\log d)$, even for sorted input.
   - *Remove:* Lower the number of copies by one, and lower the sizes on the path. A node with no copies stays in the tree, and every search skips it. This is simple and keeps the balance, but it does not free the node.
   - In an interview a treap or a skip list is also fine. Their $O(\log d)$ cost is an expected cost.
2. **The values lie in a known small range:** Keep a count for each possible value in a Fenwick tree. Turn rank `k` from the top into the number of values below the answer, which is $n - 1 - k$. Then move down through the powers of two. Take a jump when the counts inside it still fit under that number. This needs one pass of $O(\log V)$ steps. A binary search that asks for a fresh prefix sum each time takes $O(\log^2 V)$.
3. **The rank never changes:** Keep only the $k + 1$ largest values in a min-heap. The smallest of them is the answer. A new value enters only when it is larger than that one.

**Follow-ups:**

1. **Defend the choice:**
   - I choose the sorted list when finds are much more frequent than inserts, or when $n$ is small. The code is two lines, and moving a block of references is fast.
   - I choose the balanced tree when both operations are frequent and $n$ is large. It is longer to write and easier to get wrong.
   - I choose the Fenwick tree when the values are bounded, or when all values are known in advance and can be renumbered. It is short, but its memory depends on the range.
   - In production Python I would ask to use a tested sorted-list library.
2. **Running median design:** That design keeps two heaps that meet at one rank, the middle. A heap shows only its top. If `k` changes from call to call, many values must move between the heaps, and that can take $O(n \log n)$ time for one call.
3. **Bursts of inserts:** Append new values to a buffer and mark the list as out of date. At the first find, sort the buffer and merge it into the sorted list. A burst of $b$ values costs $O(b \log b + n)$ in all. Inserting the same values one by one costs up to $O(b \cdot (b + n))$. Later finds cost $O(1)$ until the next insert.
4. **Equal values share one rank:** Ignore a value that is already present. A set answers that question in $O(1)$ expected time. Everything else stays the same. With removals, keep a count for each value, and drop the value from the list when its count reaches 0.
5. **Many machines:** For a small `k`, each machine sends its `k + 1` largest values, and the coordinator picks from them. For a large `k`, search over the value. Ask every machine how many of its values are greater than `x`, and add the counts. The answer is the smallest `x` with a total of at most `k`. For $V$ possible values this takes $O(\log V)$ rounds with one number per machine. New inserts during the rounds can change the counts, so ask whether a snapshot is needed.

**Pitfalls:**

- **Negative index:** In Python, `values[-1 - k]` with $k = -1$ reads index 0 and returns the smallest value without an error. Check the rank first.
- **Rank that starts at 1:** `findLargest(1)` is the second value in the list.
- **Removing duplicates:** A set or a tree with unique keys gives 2 for `findLargest(1)` in example 1. The right answer is 3.
- **Plain search tree:** Without balancing, sorted input makes a chain. Each operation then takes $O(n)$ time.
- **Sizes after a rotation:** Refresh the lower node first and then the upper node, because the upper size uses the lower one.
- **Size against copies:** Count the copies in the subtree sizes. Counting only nodes breaks the ranks.

**How to say it in the interview:**

1. "You said that find matters most, so I start with a sorted list. Find is one lookup, and insert is a binary search plus a shift."
2. "If inserts are also frequent, I move to a balanced search tree with subtree sizes. Both operations then take logarithmic time."
3. "The heaps from the running median work for one fixed rank. Here the rank changes in every call."
4. "To find a rank in the tree, I compare `k` with the number of larger values on the right, and then go right, stop or go left."
5. "I will test duplicates, a query between inserts, an empty collection, and a rank that is one too large."
6. "If the values have a small range, a Fenwick tree is the shortest code with logarithmic time."
