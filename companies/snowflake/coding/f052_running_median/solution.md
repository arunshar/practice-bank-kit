# f052: solution

Here $n$ is the number of values so far, $R$ is the number of integers in the bounded range, $t$ is the number of values outside it, and $w$ is the window size.

**What the source gives:** It gives only a title, one sentence that defines the median, and topic tags. One tag names the heap, so the approach below matches the listing. The source shows no example, so there was none to check.

**Clarifying questions:**

- When the count is even, do you want the average of the two middle values, returned as a float?
- What should a query do before any value arrives?
- Are the values always integers, and do duplicates count separately?
- How often are queries made compared with adds?
- Is anything known about the range of the values? This question leads to the first two follow-ups.
- Does every value stay forever, or can old values expire?

**Brute force:** Keep all values in a list and sort a copy for each query. An add takes $O(1)$ amortized time and a query takes $O(n \log n)$. This is `BaselineMedianFinder`. A better simple version keeps the list sorted. Binary search finds the place in $O(\log n)$, but the list must shift its items, so an add still takes $O(n)$. A query then takes $O(1)$.

**Optimal approach:** The key insight is that the median depends only on the values next to the middle. We never need the full order. We need the largest value of the lower half and the smallest value of the upper half.

A heap gives quick access to one extreme, so we use two heaps:

- `lower` is a max-heap with the lower half.
- `upper` is a min-heap with the upper half.

Two facts hold after every add. Every value in `lower` is at most every value in `upper`. The size of `lower` equals the size of `upper`, or is larger by one.

An add works in two cases:

1. **The sizes are equal:** `lower` must grow by one. Push the new value into `upper`, pop the smallest value there, and push that into `lower`.
2. **`lower` is larger by one:** `upper` must grow by one. Push the new value into `lower`, pop the largest value there, and push that into `upper`.

Passing the value through the other heap keeps the order fact true without any special case. In case 1, the popped value is the smallest among the upper half and the new value, so it is at most everything left in `upper`. The old values in `lower` were already at most everything in `upper`, and the popped value either came from `upper` or is the new value. If it is the new value, it is at most all of `upper`, so it belongs in `lower`. If it came from `upper`, the new value stayed in `upper` because it was at least as large. Case 2 mirrors this.

For a query, an odd count returns the top of `lower`. An even count returns the average of both tops.

Here is the second example from `question.md`:

| Add | `lower` | `upper` | Median |
|---|---|---|---|
| 5 | 5 | empty | 5.0 |
| 2 | 2 | 5 | 3.5 |
| 10 | 2, 5 | 10 | 5.0 |
| 4 | 2, 4 | 5, 10 | 4.5 |

**Why it is optimal:** Consider structures that learn about values only by comparing them. Such a structure can be used to sort $n$ values, as follows.

1. Add the $n$ values, then add $n - 1$ copies of a number smaller than all of them. There are now $2n - 1$ values, and the median is at position $n$. That is the smallest of the original values.
2. Add two copies of a number larger than all of them. The median moves up by one position, so it is the next original value.
3. Repeat step 2 until all $n$ values have come out in order.

This uses $4n - 3$ adds and $n$ queries. Sorting by comparisons needs $\Omega(n \log n)$ comparisons in the worst case, so the adds and queries together need that many. Therefore, adds and queries cannot both take $o(\log n)$ amortized comparisons. The two heaps meet this limit with $O(\log n)$ adds and $O(1)$ queries.

The same steps show that an exact structure cannot throw values away. The later medians reveal all $n$ original values, so its memory must still determine every one of them. The test `test_medians_can_sort` runs this reduction.

**Complexity:**

| Version | Add | Query | Space |
|---|---|---|---|
| Sort for each query | $O(1)$ amortized | $O(n \log n)$ | $O(n)$ |
| Sorted list | $O(n)$ | $O(1)$ | $O(n)$ |
| Two heaps | $O(\log n)$ | $O(1)$ | $O(n)$ |
| Bounded range | $O(1)$ | $O(R)$ | $O(R)$ |
| Mostly bounded, middle inside the range | $O(1)$ amortized | $O(R)$ | $O(R + t)$ |
| Mostly bounded, middle in a tail | $O(1)$ amortized | $O(R + t \log t)$ | $O(R + t)$ |
| Latest $w$ values | $O(\log w)$ amortized | $O(1)$ | $O(w)$ |

**Variants:** The source shows none.

**Follow-ups:**

1. **Small bounded range:** Keep one counter for each integer in the range. An add increases one counter. A query walks up from the lowest counter until it has passed half of the values. Memory no longer grows with $n$. This does not break the lower bound above, because using a value as an array index is not a comparison.
   - **Faster queries:** If $R$ is larger, a Fenwick tree over the counters makes both operations $O(\log R)$.
   - **When to keep the heaps:** For ints over a wide range, $R$ can be far larger than $n$. The heaps are then better.
2. **Mostly bounded:** Keep the counters and add two containers, one for values below the range and one for values above it. To find the value at a sorted position, first skip the count of the lower container, then walk the counters.
   - **Why the tails rarely matter:** Suppose each tail holds fewer than half of the values. Then both middle positions are inside the range. For an even $n$, the left middle has position $n/2 - 1$, counting from 0. A lower tail of at most $n/2 - 1$ values ends before it, and the upper side is the mirror image. If 99% of the values so far are in the range, each tail holds at most 1% of them, so this holds.
   - **The strong version of the promise:** If the interviewer guarantees 99% at every query, the tails need only two integers, one count each. Memory is then $O(R)$. Ask before you assume this.
   - **The version in the code:** The first few values may all be outliers, so `MostlyBoundedMedianFinder` stores the tail values in plain lists. It sorts a list only when a middle position falls in it. The answer stays exact, and the usual query never touches the tails.
   - **If the promise fails for long:** Repeated sorting becomes slow. Two heaps are the safe choice when the promise is doubtful.
3. **Recent values only:** A heap cannot remove an arbitrary old value quickly, so `WindowMedianFinder` uses lazy deletion. Each heap entry carries its arrival number, and an entry is expired once $w$ newer values have arrived.
   - **Live sizes:** The heap lengths now include expired entries, so the code counts the live entries of each half separately. It remembers which half holds each value in the window, so it knows which count to lower when a value expires.
   - **One add:** Expire the oldest value, restore the size rule, insert the new value, and restore the size rule again. Expired entries are dropped when they reach a top. The first repair keeps both facts true before each insert, which makes the code easy to check. Without it, a window of size 2 can end with the two halves crossed. For example, take 1, 5, 9. The average of the two tops hides that case, so tests on the answers do not catch it. The test `test_halves_stay_ordered_and_balanced` looks at the two halves directly.
   - **Memory:** An expired entry can stay deep in a heap for a long time. On a rising stream, the small old values never reach the top of the max-heap. The code therefore rebuilds a heap from its live entries once its length passes $2w$. At most $w$ entries are live, so each $O(w)$ rebuild removes more than $w$ expired entries. The amortized cost is $O(1)$ per add.
   - **Simpler choice:** For a small window, a sorted list with binary search is shorter to write. It costs $O(w)$ per add because the items shift.
4. **Too much data for memory:** The argument above shows that exact answers need all values in general, so I would offer an approximate median. A quantile sketch such as KLL or t-digest keeps a small summary, and summaries from many machines can be merged.
   - **Error:** KLL bounds the error in rank with high probability. For example, the position of the returned value is within 1% of $n$ from the middle. A t-digest works well in practice but has no such worst-case guarantee.
   - **Merging:** The median of the machines' medians is not the global median in general, so do not merge that way. With a small known range, add the counters from all machines, and the answer is exact.
   - **Link to a data warehouse:** Snowflake SQL has an exact `MEDIAN` and an approximate `APPROX_PERCENTILE`, and the second one uses a t-digest. This comes from my general knowledge and not from the source, so check the current documentation before you say it.

**Pitfalls:**

- Python's basic `heapq` functions give a min-heap, so store negated values for the lower half. Negate again on every read. Forgetting one sign gives wrong answers that can look plausible.
- Pushing a new value directly into the smaller heap breaks the order fact. Add 5, then 2. If 2 goes straight into `upper`, then `lower` holds 5, and the halves are crossed.
- Use `/` and not `//` for the average. With `//`, the median of -3 and -8 becomes -6 instead of -5.5.
- In languages with fixed-size integers, the sum of the two tops can overflow. Convert to a wider type first.
- With counters, a value just below `low` gives index -1, and Python silently changes the last counter. Check the range before indexing.
- With an even count and overflow containers, one middle value can be in a tail and the other in the range. Look up the two positions separately.
- Two bare counts can replace the tail containers only when each tail is promised to hold fewer than half of the values at every query.
- In the window version, compare live counts and not heap lengths, because the lengths include expired entries.

**How to say it in the interview:**

1. "I will confirm the rules first. An even count averages the two middle values as a float, and I will raise an error when the stream is empty."
2. "The simple version sorts on each query, which costs $n \log n$ every time. I only need the values around the middle, so full order is wasted work."
3. "I keep the lower half in a max-heap and the upper half in a min-heap. Their sizes are equal, or the lower half has one more. Each new value passes through one heap, and one value crosses to the other, so both rules hold."
4. "An add is $O(\log n)$ and a query is $O(1)$. I will write it, then trace 5, 2, 10, 4 with a query after each add. Then I will run tests for an empty stream, duplicates and negative values."
5. "If all values lie in a small range, I replace the heaps with counters. Adds are $O(1)$ and memory depends only on the range."
6. "If only 99% are in the range, I keep the counters and add one container for each tail. The median stays in the range as long as each tail holds fewer than half of the values. I would ask whether that is guaranteed at every query."
