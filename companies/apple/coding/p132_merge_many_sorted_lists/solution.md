# p132: Merge many sorted linked lists into one

Below, $N$ is the total number of nodes and $k$ is the number of lists.

**Clarifying questions:**

- May I change the links of the input nodes, or must the inputs survive? The source does not say. I reuse the nodes.
- Can the array be empty, and can it hold empty lists? Yes, Examples 2 and 3 show both.
- Can values repeat, and does the order among equal values matter? I put the list with the smaller index first, which keeps the merge stable.
- How large are $k$ and $N$? If $k$ is 2 or 3, a simple scan of the heads is enough.
- Can two lists share nodes? I assume that they do not, and the code rejects it.

**Brute force:** Collect all the nodes in one array, sort it by value and relink the nodes. A comparison sort takes $O(N \log N)$ time in general and $O(N)$ extra memory. A second simple method scans all $k$ heads for each output node. It takes $O(Nk)$ time. At the limits of the source, $10^4$ lists with one node each already need about $5 \cdot 10^7$ steps even if finished lists are dropped. With $N = 200{,}000$ and $k = 10^4$, the count can reach $2 \cdot 10^9$.

**Optimal approach:** Each list is sorted, so the smallest remaining node is one of the $k$ heads. After I take a node, only one head changes. A min-heap of the heads fits this well, because it finds the smallest head and replaces it in $O(\log k)$ time.

1. Put `(value, list index, node)` into the heap for each list that is not empty.
2. Read the top entry and link its node after `tail`.
3. If that node has a successor, replace the top entry with the successor. Otherwise pop the entry.
4. When only one list is left, stop. Its remaining nodes are already linked in order.
5. Return `dummy.next`.

The loop keeps this invariant: the nodes up to `tail` are the smallest ones in the final order, and the heap holds the first remaining node of every unfinished list. The list index in the entry settles ties. It is unique in the heap, so Python never tries to compare two nodes.

`solution.py` first makes one read-only pass that finds an unsorted list or a shared tail before any link changes. In an interview I would state those preconditions aloud and write only the merge.

**Why it is optimal:** The argument covers algorithms that learn the order only by comparing values. Suppose that each of the $k$ lists has $m$ nodes, so $N = km$. Split the values into $m$ blocks, where every value in block $j$ is smaller than every value in block $j+1$. Let the $j$-th node of each list fall into block $j$. Every list is then sorted, whatever the order inside a block is. Each block can have any of $k!$ orders, so there are at least $(k!)^m$ different correct outputs. A decision tree needs at least

$$\log_2 (k!)^m = m \log_2 k! \ge m \cdot \frac{k}{2} \log_2 \frac{k}{2} = \frac{N}{2} \log_2 \frac{k}{2}$$

comparisons in the worst case. For $k \ge 4$ this is $\Omega(N \log k)$, which matches the heap. Any method must also look at all $k$ entries of the array. For integers from a small range, a counting method avoids this comparison bound, as follow-up 8 shows.

**Complexity:** Building the heap takes $O(k)$ time, and each node costs $O(\log k)$. The total is $O(k + N \log k)$ for $k \ge 2$. With a single list the code still takes $O(N)$ time, because the check reads every node. The heap and the check use $O(k)$ extra memory, and the result reuses the input nodes. The bounds of the variants below are also for $k \ge 2$.

**Variants:** The source shows none. These three are mine.

- **Small working memory:** `merge_lists_small_memory` merges neighbors in pairs, round by round, and stores each result in the array. There are $\lceil \log_2 k \rceil$ rounds, and each round visits each node at most once. The time is $O(k + N \log k)$, and the merge uses $O(1)$ memory beyond the array. The loop uses a doubling step, so it needs no recursion. The check for shared nodes keeps a set of $k$ tails. I would drop that check if the caller guarantees separate lists and the memory limit is strict.
- **Keep the inputs intact:** `merge_lists_copy` feeds the values of each list to the lazy merge and creates one new node per value. It takes $O(k + N \log k)$ time and $O(N + k)$ memory, including the output.
- **Lazy sources:** `iter_merged` keeps one value per source in the heap. It reads the next value of a source only after the caller asks for more output, so endless sources work. Each step takes $O(\log k)$ time after an $O(k)$ start. Python's `heapq.merge` offers the same kind of merge, but the interviewer will want to see the loop.

**Follow-ups:** The source shows none, so I wrote these questions and answers.

1. **One after another:** Early nodes are visited again in almost every later merge. With $k$ lists of $m$ nodes each, the visits can add up to about $m(2 + 3 + \dots + k)$, which is $O(Nk)$. Merging in pairs keeps the two sides balanced, so each node takes part in only $\lceil \log_2 k \rceil$ merges.
2. **Only the first n values:** I stop after $n$ outputs. The time of the merge loop is $O(k + n \log k)$. The check at the start of `merge_lists` reads all $N$ nodes, so I would drop it here. `iter_merged` has no such check. With `iter_merged`, the sources are not read any further, so a reader over files also saves input. When the lists are on other machines, each one needs to send at most $n$ values.
3. **1 TB of data with 10 GB of memory:** I would use an external merge sort. First I read about 10 GB at a time, sort it in memory and write it out as a sorted run, which gives about 100 runs. Then I merge the runs with one input buffer per run. With 16 MB buffers, 100 runs need about 1.6 GB, so one merge pass is enough. Large buffers matter because they turn many small random reads into fewer sequential ones. If there were too many runs for the memory, I would merge them in groups over several passes.
4. **One huge list:** The heap version still pays $O(\log k)$ for each node of the huge list until the small lists end. I can merge the tiny lists first and then merge that result with the huge one. If $S$ is the total size of the tiny lists, this takes $O(k + S \log k + N)$ time. In general, I would merge the two shortest lists first, as in Huffman coding, which gives the smallest total number of node visits among pairwise merge orders. Both plans join lists that are not neighbors, so equal values can leave the array order. If that order matters, I store the list index with each node and compare it on a tie.
5. **Several cores:** The pair merges of one round are independent, so they can run in parallel. The last merge is still a single task over all $N$ nodes. For arrays, I would pick splitter values, find them in each array with binary search, and let each core merge one value range. The ranges are then joined in order. Sampling the data gives splitters of similar load, but many equal values can still make one range large. In CPython I would use processes or native code for this, because the usual build runs Python bytecode on one thread at a time.
6. **Each value once:** Equal values leave the heap next to each other. I compare each value with the last one that I kept, and I skip it when they match. The time does not change.
7. **Descending order:** I put the negated value in the heap, or I use a max-heap. The index still breaks ties, and the check that rejects unsorted input flips too. If the output must be ascending, I also push each chosen node to the front of the result. This reverses the order among equal values, so I ask whether that order matters.
8. **Small range of values:** There are only $R = 20{,}001$ possible values. I keep one bucket per value with its first and last node, and I append every node to its bucket, list by list. Then I join the buckets in ascending order. This takes $O(N + k + R)$ time and $O(R)$ memory, and it keeps the tie order. It makes no use of the sorted lists. At $N = 10^4$ the array of buckets is larger than the data, so I would still write the heap version.

**Pitfalls:**

- A heap entry `(value, node)` fails on a tie, because Python then compares two nodes and raises `TypeError`. The index prevents that.
- Reading `head.value` without a test for `None` raises `AttributeError` on an empty list.
- With the pairwise method, merging list 0 with the last list gives the right values but breaks the tie order.
- The pairwise loop must stop at `len(lists) - step`. A larger bound reads past the end when $k$ is not a power of two.
- `if not node.value` treats 0 as missing. The code tests nodes against `None`.
- A recursive two-list merge needs one stack frame per node. The result can hold $10^4$ nodes, so it hits Python's default recursion limit of 1000.
- The old heads lead into the merged list afterwards, so the caller must not use them.

**How to say it in the interview:**

1. "I have k ascending linked lists, and I will relink the nodes into one list. Can the array hold empty lists, and does the order among equal values matter?"
2. "Sorting all the nodes takes $O(N \log N)$ and ignores the existing order. The next node must be one of the k heads, so I only need the smallest head each time."
3. "I keep the heads in a min-heap. Each entry has the value, the list index and the node, and the index settles ties."
4. I write the loop with a dummy node, and I replace the top entry with the successor of the node that I took.
5. I trace Example 1, which has equal values in different lists. Then I test an empty array, an array with one empty list, a single list and all-equal values.
6. "This takes $O(k + N \log k)$ time and $O(k)$ memory. If memory is tight, I can merge neighbors in pairs with the same time. For data on disk, the same loop is the merge phase of an external sort."
