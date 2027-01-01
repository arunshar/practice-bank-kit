# u138: Solution

**Clarifying questions:**

- Can the amounts differ between indexes inside one query? The source says yes, and this makes the indexes independent.
- Are both ends of a range included? Yes.
- Must each query be used fully? No. Any whole amount from 0 to `value` is allowed.
- Is the list of queries allowed to be empty? Yes, so an array of zeros must give `True`.

**Brute force:** For each index, add up the values of all queries that cover it, and compare the sum with the number there. This costs $O(nq)$ time for $n$ numbers and $q$ queries. With both at $10^5$ that is $10^{10}$ steps, which is too slow.

**Optimal approach:** Call the sum of the values of all queries that cover index $i$ the capacity of $i$.

- If the capacity is below `nums[i]`, no choice can bring that number to 0.
- If the capacity is at least `nums[i]`, go through the covering queries and take as much as is still needed from each one. This ends at exactly 0.
- The choice at one index does not limit any other index. So the answer is `True` exactly when every index has enough capacity.

All capacities can be computed together with a difference array:

1. Make an array `change` with $n + 1$ zeros.
2. For each query, add `value` at `left` and subtract it at `right + 1`.
3. Walk from left to right with a running sum. The sum at $i$ is the capacity of $i$. Return `False` at the first index where it is too small.

For the second source example, `change` is `[1, 2, 0, -1, -2]`. The running sums are 1, 3, 3 and 2. Index 0 needs 4 and has 1, so the walk stops there.

**Why it is optimal:** A correct deterministic method must read all $n$ numbers on some inputs. When every capacity is exactly met, an unread number could be larger by 1, and that changes the answer. It must also read all queries on some inputs. Take one number equal to $q$ and $q$ queries with value 1 that cover it. The answer is `True`, but any unread query could have value 0. So the time is $\Omega(n + q)$ in the worst case, and the method meets this bound.

**Complexity:** In this table $n$ is the length of `nums` and $q$ is the number of queries. The times include the input checks.

| Function | Time | Extra space |
|---|---|---|
| `can_reach_zero` | $O(n + q)$ | $O(n)$ |
| `fewest_leading_queries` | $O((n + q)(1 + \log(q + 1)))$ | $O(n)$ |
| `fewest_leading_queries_second_method` | $O(n + q)$ | $O(n)$ |
| `most_removable_queries` | $O(n + q \log(q + 1))$ | $O(n + q)$ |

**Variants:**

1. **Fewest leading queries:** More queries never lower a capacity. So if the first $k$ queries are enough, the first $k + 1$ are enough too. That allows a binary search on $k$ with the base check. First check all queries, and return -1 if they fail. Then search between 0 and $q$ for the smallest $k$ that passes. With $q = 10^5$ this is at most 17 checks after the first one.
2. **Most queries removed:** Keep as few ranges as possible. Walk from left to right, and add a range only when the current index lacks capacity.
   - The candidates are the ranges that start at or before the current index and are not kept yet. All earlier indexes are already satisfied, so only the right end of a candidate matters.
   - Choose the candidate that reaches farthest to the right. It covers every index from here on that any other candidate covers. So a best solution that uses another candidate at this point can swap it for this one and still be valid.
   - A max-heap of right ends gives that candidate. If the heap is empty, or if its best range ended before this index, the answer is -1.
   - This argument needs equal values. With different values, a long weak range and a short strong range cannot be compared so easily.

**Follow-ups:**

1. **Variant 1 in linear time:** Walk over the indexes with a running capacity, and keep a pointer to the next unused query. When the current index lacks capacity, take the next query.
   - If its range ended before this index, it does not help and is only counted.
   - If its range covers this index, add its value to the capacity now.
   - If its range starts later, record its value at its left end.
   - In the last two cases, also record where the range stops.

   The pointer moves only when the queries so far are not enough for some index, so the final count is the smallest one. Each query is read once and each index is visited once, which gives $O(n + q)$.
2. **The same amount for the whole range:** The method no longer works. For `[1, 0, 1]` and the single query `[0, 2, 1]`, every index has enough capacity, but one shared amount cannot give 1, 0, 1.
   - Look at the differences between neighbors, with a 0 added on both sides of the array. A query with amount $x$ adds $x$ to the difference at `left` and removes $x$ from the difference at `right + 1`.
   - This is a flow problem. The nodes are the positions 0 to $n$, and each query is an edge from `left` to `right + 1` with capacity `value`. Positions where the number rises supply flow, and positions where it falls consume it. The answer is `True` when the maximum flow uses all of the supply.
   - I compared this model with trying all amounts on 4,000 small random inputs, and the results agreed. That check is not part of the test file.
3. **Changing queries:** Keep a segment tree over the slack, which is the capacity minus the number at each index. It supports adding a value to a range and reading the smallest slack. Adding or removing a query takes $O(\log n)$, and the answer is `True` when the smallest slack is at least 0.
4. **Returning the amounts:** At each index, go through the covering queries in a fixed order and take the smaller of the query value and what is still needed. Writing one amount for every covered index can take $O(nq)$ output. A shorter plan lists only the amounts that are not 0.
5. **Overflow:** With the limits in the source, a capacity is at most $10^5 \cdot 10^4 = 10^9$. That fits in a signed 32-bit integer, whose largest value is about $2.1 \cdot 10^9$. If either limit grows, use 64 bits.

**Pitfalls:**

- Subtracting at `right` loses the last index of the range. Subtract at `right + 1`, and give the array one extra place so that this index exists.
- Testing for a capacity equal to the number is wrong. A larger capacity is fine, because amounts can be smaller.
- Applying the queries one by one to `nums` and stopping at 0 gives the right answer, but it costs $O(nq)$.
- In variant 1, test $k = 0$. An array of zeros needs no query.
- In variant 2, a range that ended before the current index must not be used, even if it is the best one in the heap.

**How to say it in the interview:**

1. "Each index chooses its own amount, so the indexes do not affect each other."
2. "An index can reach zero exactly when the total value of the queries that cover it is at least its number."
3. "I need the covering sum for every index. A difference array gives all of them in one pass over the queries and one pass over the array."
4. Trace the second example: the capacities are 1, 3, 3 and 2, and index 0 needs 4.
5. "I test an empty query list, a capacity that is exactly enough, one that is 1 too small, and a range that ends at the last index."
6. "For the fewest leading queries, more queries never hurt, so I can binary search on how many I use with the same check."
