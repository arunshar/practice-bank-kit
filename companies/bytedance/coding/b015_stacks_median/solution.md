# b015 solution: Min stack, max stack and running median

**Clarifying questions:**

- What should `pop`, `top` and `getMin` do on an empty stack? This solution raises `IndexError`.
- Can `findMedian` be called before any value arrives? This solution raises `ValueError`.
- Does the max stack need `popMax`? The answer changes the data structure, so ask it early.
- If `popMax` is needed, which copy leaves on a tie? This solution removes the copy nearest the top.
- Are the values integers, and is their range small? A small range allows a simpler median.
- Can values be removed from the median, and does one thread do all the work?

**Brute force:** Keep one list. `getMin` and `getMax` scan it in $O(n)$ time. For the median, sort the list again after each insertion, which costs $O(n \log n)$ per value. Keeping a sorted list with `bisect.insort` finds the place in $O(\log n)$, but it still shifts up to $n$ values. For $2 \cdot 10^5$ random insertions that means about $10^{10}$ element moves in total. They are fast memory moves, but the cost per insertion is still $O(n)$.

**Optimal approach:**

*Stacks.* A stack changes only at its top. Everything below an entry stays the same for as long as that entry is present. The minimum of an entry and everything below it is therefore fixed at the moment of the push. Store it next to the value. A push compares the new value with the stored minimum of the old top, and a pop brings back the older minimum with no extra work. The max stack replaces `min` with `max`.

*Median.* The median needs only the middle of the sorted order, so a full sort does too much work. Split the values into a lower half and an upper half. A max-heap holds the lower half and a min-heap holds the upper half, so the two middle values are always on the two tops. Keep two invariants:

1. Every value in the lower half is at most every value in the upper half.
2. The lower half has the same number of values as the upper half, or exactly one more.

To insert, push the value into the lower half, and move the largest lower value to the upper half. This step keeps the first invariant for any input. If the upper half is now larger, move its smallest value back, which restores the second invariant. The median is the top of the lower half for an odd count and the mean of the two tops for an even count. Python's `heapq` is a min-heap, so the lower half stores negated values.

Here is the state for the stream 5, 2, 8, 2, -1:

| Added | Lower half | Upper half | Median |
|---|---|---|---|
| 5 | 5 | empty | 5.0 |
| 2 | 2 | 5 | 3.5 |
| 8 | 2, 5 | 8 | 5.0 |
| 2 | 2, 2 | 5, 8 | 3.5 |
| -1 | -1, 2, 2 | 5, 8 | 2.0 |

**Why it is optimal:** The stack operations take constant time, and no operation can take less than a constant. The stack must also store all $n$ values, because later pops return each of them, so $O(n)$ space is needed.

The median has a lower bound in the comparison model, where the program learns about values only by comparing them. Suppose that we want to sort $n$ distinct values.

1. Add the $n$ values, and then add $n-1$ values that are smaller than all of them. There are now $2n-1$ values, and the median has rank $n$. It is the smallest original value.
2. Add two values that are larger than everything. The median moves up by exactly one rank, so it is now the second smallest original value. Repeat this $n-1$ times to read all original values in sorted order.

This uses fewer than $5n$ operations, and comparisons with the added values reveal nothing new. Sorting needs at least $\log_2(n!) = \Omega(n \log n)$ comparisons in the worst case. The operations therefore cost $\Omega(\log n)$ comparisons on average, so insertion and query cannot both be faster than $O(\log n)$. A small integer range avoids this bound because the program uses values as array indices.

**Complexity:**

| Structure | Update | Query | Space |
|---|---|---|---|
| `MinStack`, `MaxStack` | $O(1)$ | $O(1)$ | $O(n)$ |
| `PopMaxStack` | $O(\log n)$ amortized | $O(1)$ | $O(n)$ |
| `MedianFinder` | $O(\log n)$ | $O(1)$ | $O(n)$ |
| `RemovableMedian`, `MedianMaxStack` | $O(\log n)$ amortized | $O(1)$ | $O(n)$ |
| `BoundedMedian`, range size $R$ | $O(1)$ | $O(R)$ | $O(R)$ |
| `ReservoirQuantile`, sample size $k$ | $O(1)$ | $O(k \log k)$ | $O(k)$ |

Here $n$ is the number of values held. The $O(1)$ stack push is amortized, because a Python list sometimes grows by copying itself.

**Variants:**

1. **MinStack with two stacks:** `MinStackTwoStacks` pushes onto the second stack only when the new value is less than or equal to the current minimum. A pop removes the top minimum when it equals the popped value. The two forms have the same worst case, and this one saves space when new minimums are rare.
2. **MaxStack with popMax:** The pair method stops working, because removing a value from the middle changes the stored maximum of every entry above it. `PopMaxStack` keeps the stack order in a doubly linked list and the values in a max-heap. The heap finds the maximum, and the linked list removes its node in $O(1)$. A plain `pop` leaves a dead entry in the heap, which is deleted when it reaches the top. The heap is rebuilt when dead entries outnumber live ones by more than 16. A removed node also drops its links, because a dead node in the heap would otherwise keep a chain of other removed nodes in memory. Memory therefore stays proportional to the live values, plus a constant. The source suggests two other designs. One uses two stacks with lazy rebalancing. The other replaces the heap with an ordered tree set beside the linked list, which gives $O(\log n)$ worst-case time and leaves no dead entries, but Python has no built-in tree set. Pushing $n$ values and calling `popMax` $n$ times sorts them, so in the comparison model `push` and `popMax` cannot both be $O(1)$. `peekMax` still is.
3. **Batch medians:** `running_medians` calls the two methods once per value, which takes $O(n \log n)$ in total. `running_medians_json` adds the JSON format.

**Follow-ups:**

1. **MaxStack that keeps the median:** I leave the stack as it is and add a median structure that supports removal. Every push adds to both, and every pop removes the same value from both. `MedianMaxStack` does this, and `popMax` needs only the same one extra line. Someone may suggest storing the median beside each stack entry, as with the maximum. That gives the right answer after a pop, but the next push needs correct heaps, so the heaps must support removal anyway.
2. **Values from 0 to 100:** I use an array of 101 counters and a total. An insertion or a removal changes one counter. A query walks the counters until it reaches a middle rank, which is at most 101 steps for any stream length. The code walks once for each of the two middle ranks, so it takes at most 202 steps. Two shards merge exactly by adding their counters. `BoundedMedian` rejects values outside the range, because index -1 would silently change the counter for 100.
3. **Stream larger than memory:** I ask for the allowed error, and whether it is an error in rank or in value. `ReservoirQuantile` keeps a uniform random sample of $k$ values. For one fixed quantile, Hoeffding's inequality gives a rank error above $\epsilon n$ with probability of about $2e^{-2k\epsilon^2}$ or less. An error of 1% with 99% confidence needs about 26,500 samples, and this number does not depend on $n$. A Greenwald-Khanna summary gives a deterministic rank guarantee. A KLL sketch gives a probabilistic one and merges well across machines. A t-digest is compact and accurate near the tails such as p99, but it has no comparable worst-case guarantee. If the question is about recent data only, I keep one sketch per time bucket and merge the buckets in the window.
4. **Removing values:** I use lazy deletion. Each value gets an id, and a map records which half holds each live id. Removing a value deletes its id and lowers the live count of its half. The heap entry stays until it reaches the top. The balance rule must use live counts, because heap lengths include stale entries. I clean both tops at the end of each write, so a query never changes anything. Each entry is deleted at most once and each write moves at most one live value between halves, which gives $O(\log n)$ amortized time. A simpler version deletes the value from its heap and rebuilds the heap, which costs $O(n)$ per removal. A balanced tree with subtree sizes is another alternative, and it gives $O(\log n)$ worst-case time and any rank.
5. **Mostly-read concurrency:** A read-write lock is the simple starting point. It is correct only when queries are pure reads, so lazy cleaning must happen in writes. It can also starve writers, and for an $O(1)$ query the lock itself may cost more than the work. I prefer to publish a result. `PublishedMedian` lets each writer take a lock, update the heaps and replace one immutable pair of count and median. Readers load that pair without a lock, and they see a consistent answer that may be slightly old. In Java the pair needs a volatile reference, and in C++ it needs an atomic shared pointer. For partitions, each shard can take writes independently, but shard medians do not determine the global median. The shards {1, 2, 100} and {3, 4, 5} have medians 2 and 4, and the true median is 3.5. The shards {2, 2, 2} and {4, 4, 4} have the same sizes and medians, and the true median is 3. An exact answer can use a binary search on the value, where each shard reports how many of its values are at most $x$. That takes about 31 rounds per rank for values within $\pm 10^9$, and an even count needs two ranks. All shards must answer for the same moment in time. Mergeable counters or sketches avoid those rounds. A stack does not split well, because the order of all pushes and pops is one global order.

**Pitfalls:**

- In the two-stack form, using `<` in place of `<=` loses the minimum when an equal value is popped.
- Python's `heapq` had no public max-heap functions before version 3.14, so the lower half is negated. The sign must be flipped on the way in and on the way out.
- Pushing straight to the smaller heap breaks the order between the halves. The value must first pass through a comparison with the other half.
- Integer division in the mean returns 1 where 1.5 is correct.
- In C++ or Java, adding the two tops can overflow a 32-bit integer when the input may use the full 32-bit range. Values within $\pm 10^9$ just fit, because their sum stays below 2,147,483,647. A 64-bit type or a double is the safe choice.
- With lazy deletion, comparing heap lengths gives wrong medians. Compare live counts.
- In `PopMaxStack`, a removed node that keeps its links can hold many other removed nodes in memory. Cut the links when the node leaves the list.
- Without rebuilding, a loop that pushes and pops a small value under a large maximum makes the heap grow without limit.
- None of this code uses recursion, so Python's recursion limit does not matter.

**Checks:** The one source example is correct. The base classes agreed with an older version of this solution on 130,000 random operations.

**How to say it in the interview:**

1. "All three parts have one theme. I store just enough extra information at write time to make each read constant time."
2. "In a stack, everything below an entry is frozen while the entry is there. So I store each value with the minimum so far, and a pop brings back the old minimum for free. The max stack is the same with max."
3. "Before I go on, do you need `popMax`? If so, I switch to a linked list plus a heap, and `popMax` becomes $O(\log n)$."
4. "For the median I need only the middle, so I keep two heaps. All lower values are at most all upper values, and the lower half has equal size or one more."
5. "Let me trace 5, 2, 8, 2, -1. The medians are 5, 3.5, 5, 3.5 and 2. Insertion is $O(\log n)$ and the query is $O(1)$."
6. "To support removal I would add lazy deletion with live counts. For values from 0 to 100 I would drop the heaps and use 101 counters."
