# p127 solution: Kth largest value in an unsorted array

**Clarifying questions:**

- Do copies count separately? The source says yes, and its second example shows it. Removing copies first would return 3 there, and the right answer is 4.
- Is `k` always between 1 and $n$? The limits promise it. I still raise `ValueError` for a bad `k`, because `k = 0` would read index $-1$ in Python.
- May I reorder the input? If yes, the main approach needs $O(1)$ extra space. If no, I work on a copy.
- Does the data fit in memory, or does it arrive as a stream? The answer decides between the main approach and Variant 1.

**Brute force:** Sort the list from largest to smallest and read index $k - 1$. This takes $O(n \log n)$ time. It is correct and takes one line, so I would say it first. It does more work than needed, because it orders every value and the question asks about one position. The source also asks for a way around it.

**Optimal approach:** Use quickselect with a random pivot.

1. Pick a random item of the current window as the pivot.
2. Rearrange the window into three blocks: values larger than the pivot, values equal to it, and values smaller than it.
3. If the target index $k - 1$ falls in the equal block, return the pivot.
4. If it falls in the larger block, keep only that block. If it falls in the smaller block, keep only that one. Then repeat.

The key insight is that one partition puts the equal block in its final sorted position. The target index can then lie in only one block, so the other blocks can be dropped without sorting them. Quicksort has to process both sides, and quickselect continues with one.

The target index never needs adjusting, because the window keeps its original indices in the array.

**Why it is optimal:** Any correct algorithm must read $\Omega(n)$ values.

- Take a list with $k$ ones and $n - k$ zeros. The answer is 1. Changing any single one to 0 makes the answer 0, so an algorithm that skips a one cannot be sure. It must read all $k$ ones.
- Take a list with $k - 1$ ones and $n - k + 1$ zeros. The answer is 0. Changing any single zero to 1 makes the answer 1, so the algorithm must read all $n - k + 1$ zeros.
- The larger of $k$ and $n - k + 1$ is at least $(n + 1)/2$, so some input of size $n$ needs at least that many reads.

Quickselect meets this bound on average:

- Call a pivot good when the block that survives holds at most $3/4$ of the window. At least half of the positions in sorted order give a good pivot, so it takes at most 2 rounds on average to get one.
- The window therefore shrinks by a factor of $3/4$ in every 2 rounds on average.
- The expected number of items examined is at most $2n(1 + 3/4 + (3/4)^2 + \dots) = 8n$, which is $O(n)$.

This average is over the random pivots, so it holds for every input.

**Complexity:**

| Approach | Time | Extra space | Best use |
| --- | --- | --- | --- |
| Sorting | $O(n \log n)$ | $O(n)$ in Python | many queries on one list |
| Min-heap of size $k$ | $O(n \log k)$ | $O(k)$ | streams and small $k$ |
| Quickselect, random pivot | $O(n)$ expected, $O(n^2)$ worst | $O(1)$ in place, $O(n)$ for my copy | one query in memory |
| Counting | $O(n + R)$, where $R$ is the number of possible values | $O(R)$ | small known range |
| Median of medians | $O(n)$ worst | $O(n)$ as written | a hard guarantee |

**Variants:**

1. **Values arrive one at a time:** `kth_largest_from_stream` keeps the $k$ largest values seen so far in a min-heap. The root is the smallest of them, so it is the current answer. A new value matters only when it is larger than the root, and then it replaces the root. A dropped value already has $k$ kept values at least as large as itself, so dropping it cannot change the answer.
2. **Small known range:** `kth_largest_in_range` counts how often each value occurs. It then walks from `high` down and subtracts each count from $k$ until $k$ is used up. The stated limits give $R = 20{,}001$ counters, which is small next to $n = 10^5$. This is a good reply when the interviewer objects to the worst case of quickselect.
3. **A guarantee on every input:** `kth_largest_guaranteed` picks its pivot by the median of medians rule. It splits the items into groups of 5, takes the median of each group, and uses the median of those medians as the pivot.
   - About half of the groups have a median at least as large as the pivot, and each of those full groups holds 3 such items. The same holds on the smaller side.
   - Each round therefore drops about $3n/10$ items or more, up to a constant.
   - The cost satisfies $T(n) \le T(n/5) + T(7n/10) + O(n)$, up to constants inside the arguments. Since $1/5 + 7/10 = 9/10 < 1$, the total is $O(n)$.
   - The recursion that finds the pivot shrinks the input by 5 each time, so its depth is about $\log_5 n$. That is about 7 levels for $10^5$ items.
4. **Copies count once:** `kth_largest_distinct` puts the values in a set and runs the main approach on it. This takes $O(n)$ expected time and $O(n)$ space.

**Follow-ups:**

1. **Without a full sort:** "Yes. I would write quickselect, because it is $O(n)$ on average and needs no extra memory if I may reorder the list. Sorting is the shortest and costs $O(n \log n)$. A size-$k$ min-heap costs $O(n \log k)$ and is the right choice for a stream or a small $k$. When $k$ is close to $n$, I would keep the $n - k + 1$ smallest values in a max-heap, whose root is the same answer."
2. **Explain the worst case in two sentences:** "If each pivot is the largest or smallest item left, a round removes only one item, so the total is $n + (n-1) + \dots + 1 = O(n^2)$. A random pivot means that no fixed input, such as a sorted list, causes this every time, and a long run of bad pivots becomes very unlikely." A random pivot lowers the chance of the worst case and does not remove it. Copies need the separate equal block, which I cover under Pitfalls.
3. **Many values of `k` on one list:** Sort once in $O(n \log n)$ and answer each query in $O(1)$. If there are only a few queries, quickselect for each one is cheaper. All the wanted positions can also share the partitions, by recursing only into blocks that contain a wanted position.
4. **Data on many machines:** One coordinator picks a random pivot and sends it to every machine. Each machine returns how many of its values are larger and how many are equal. The coordinator adds the counts and decides which side survives, as in quickselect. This takes $O(\log n)$ rounds on average and sends only counts. The pivot must be uniform over all surviving values, so the coordinator first picks a machine with probability proportional to its surviving count. If $k$ is small, each machine can send its own top $k$ values, and the coordinator selects from those.
5. **Return all of the `k` largest:** When quickselect stops, the first $k$ items of the array are the $k$ largest, in no particular order. Sorting them adds $O(k \log k)$. The heap version already holds the same values.

**Pitfalls:**

- A partition with only two blocks is slow on copies. If every value is equal, one side stays empty, and each round removes one item even with a random pivot. The three-way partition finishes that input in one round.
- After a swap with the right end, the new item at `scan` has not been examined. Moving `scan` forward at that moment skips it.
- The answer for ascending order is at index $n - k$, and for descending order it is at index $k - 1$. Mixing the two is a common error, so I state the order aloud before I write code.
- A max-heap of size $k$ is the wrong tool for this scan. The item to drop is the smallest one kept, so the root must be the minimum.
- In the counting version, a value below `low` gives a negative index, and Python would silently count it at the wrong end. The code checks the range first.
- `list(set(nums))` answers Variant 4 and gives wrong answers for the base problem.

**How to say it in the interview:**

1. "I want to confirm that copies count separately and that `k` is always valid. May I reorder the array?"
2. "Sorting gives the answer in $O(n \log n)$. You asked for a way without a full sort, and we need only one position, so we can do less work."
3. "I will use quickselect. I pick a random pivot, split the window into larger, equal and smaller, and continue only in the block that contains index $k - 1$."
4. While coding, I say the invariant: "The answer is in the window, everything to its left is larger, and everything to its right is smaller."
5. "I will trace `[3, 2, 1, 5, 6, 4]` with `k = 2`. If the pivot is 4, the larger block holds 5 and 6, and the target index 1 is inside it. If the next pivot is 5, it lands at index 1 and we return 5." I then check all-equal values, `k = 1`, `k = n` and negative values.
6. "This is $O(n)$ on average and $O(n^2)$ in the worst case. For a stream I would switch to a size-$k$ min-heap, and for this small value range counting gives $O(n + R)$ with no bad case."
