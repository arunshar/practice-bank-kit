# m082 solution: Position of the first value above k in sorted data

Only a title was available for this question, so I confirm the contract first.

**Clarifying questions:**

- Does a value equal to `k` count? The title says strictly greater, so it does not.
- What do I return when no value is above `k`? I propose `None`, and I would use -1 or `n` if you prefer.
- Can values repeat? I assume they can, and I return the smallest valid index.
- Is the order ascending, and can I trust it? I assume both.

**Brute force:** Scan from the left and return the first index whose value is above `k`. This takes $O(n)$ time and $O(1)$ extra memory. It ignores most of what the sorted order tells us.

**Optimal approach:** Ask one yes or no question at each index: is `values[i] > k`? Because the list is sorted, the answers are a run of "no" followed by a run of "yes". The task is to find the first "yes", and binary search finds that boundary. The search never needs to know whether `k` is in the list.

1. Keep a range `[low, high)`, which starts as `[0, n)`. Everything before `low` is a "no", and everything from `high` onward is a "yes".
2. Read the middle value. If it is above `k`, set `high = middle`, because the middle may be the answer.
3. Otherwise set `low = middle + 1`, because the middle and everything before it fail.
4. Stop when `low == high`. This index is the boundary. Return it if it is less than `n`, and return `None` otherwise.

For `[2, 4, 4, 4, 9]` and `k = 4`, the range starts as `[0, 5)`. The middle index 2 holds 4, so the range becomes `[3, 5)`. The middle index 4 holds 9, so it becomes `[3, 4)`. The middle index 3 holds 4, so it becomes `[4, 4)`. The answer is 4.

**Why it is optimal:** The method is correct because both facts in step 1 stay true after each update, and the range shrinks every time. When it is empty, every index before `low` fails and every index from `low` onward passes.

For the lower bound, fix `k = 0` and take the $n + 1$ lists made of some zeros followed by ones. Each list has a different answer. Every read returns 0 or 1, so $d$ reads give a deterministic algorithm at most $2^d$ different outcomes. It needs $2^d \ge n + 1$, so the worst case is at least $\lceil \log_2(n + 1) \rceil$ reads. The loop above leaves at most $\lfloor n/2 \rfloor$ indices after each read, so it uses at most $\lfloor \log_2 n \rfloor + 1$ reads for $n \ge 1$. The two numbers are equal, so the read count matches the bound exactly.

**Complexity:**

| Function | Time | Extra memory |
|---|---|---|
| `first_index_above` | $O(\log n)$ | $O(1)$ |
| `first_index_at_least`, `last_index_at_most` | $O(\log n)$ | $O(1)$ |
| `count_equal` | $O(\log n)$ | $O(1)$ |
| `first_index_below_descending` | $O(\log n)$ | $O(1)$ |
| `first_index_above_reader` | $O(\log(p + 2))$ | $O(1)$ |

Here $p$ is the answer index, or the length of the data when there is no answer.

**Variants:**

- **At or above k:** Change the question to `values[i] >= k`. The loop stays the same.
- **Last value not above k:** Find the first value above `k` and step back one index. If the boundary is 0, there is no such value.
- **Count the copies of k:** Subtract the first index at or above `k` from the first index above `k`. Here a missing match must mean `n`, so the code uses the raw boundary and not `None`.
- **Descending order:** Change the question to `values[i] < k`. The answers still go from "no" to "yes".
- **Unknown length:** Read indices 0, 1, 3, 7 and so on until the value is above `k` or the data has ended. The answer then lies after the last failed probe, and a binary search finishes the job. Both phases take a number of reads that is logarithmic in $p$. An index past the end counts as a "yes", so the boundary stays well defined.

**Follow-ups:**

1. **Why not find a copy of `k` and step right?** The step can cost $O(n)$ when many values equal `k`. For `[5, 5, 5, ..., 5]` and `k = 5` it walks through about half the list. It also needs a separate case for a `k` that is absent.
2. **Can the midpoint fail?** In C++ or Java, `low + high` can overflow a 32-bit signed integer on a very long array. `low + (high - low) / 2` avoids this. Python integers do not overflow, but I write the safe form anyway.
3. **What if the list is not sorted?** For one query I scan in $O(n)$ time. For many queries that need an original index, I first build the running maximum. The first value above `k` is at the first index where the running maximum is above `k`. The running maximum is sorted, so each query then takes $O(\log n)$ time after $O(n)$ setup.
4. **What about many queries on one list?** Separate searches cost $O(q \log n)$ for $q$ queries. If the queries are already sorted, one walk with two pointers costs $O(n + q)$, which is better when $q$ is close to $n$.
5. **Which library function does this?** Python has `bisect.bisect_right(values, k)`, and C++ has `std::upper_bound`. Both give `n` or the end iterator when there is no match. The matching functions for "at or above" are `bisect_left` and `std::lower_bound`.
6. **What if the data is on disk?** Each read of a far index loads a whole block, so I count blocks. I keep the first value of each block in memory if it fits, search that small list, and then load one block. When that small list does not fit either, more levels of the same idea give a B-tree.

**Pitfalls:**

- Using `>=` in the test returns the first copy of `k`, which is the variant and not the base problem.
- Setting `high = middle - 1` with a half-open range can skip the answer.
- Setting `low = middle` can loop forever when the range holds one index.
- Returning `low` without a check gives `n` when there is no match, and reading that index fails.
- Writing `if result:` in the caller treats index 0 as no match. The caller should write `if result is not None:`.
- Checking that the input is sorted costs $O(n)$ and removes the benefit of the search.

**How to say it in the interview:**

1. "I will confirm the contract. The list is ascending, values can repeat, equal does not count, and I return `None` when nothing is above `k`."
2. "A scan takes linear time. Sorted order lets me do better, because the test 'is this value above `k`' goes from false to true only once."
3. "I will search for that boundary with a half-open range. Everything before `low` fails, and everything from `high` onward passes."
4. I write the loop and say why `high` moves to `middle` while `low` moves to `middle + 1`.
5. "I will trace `[2, 4, 4, 4, 9]` with `k = 4`, then check an empty list, a `k` below every value and a `k` equal to the largest value."
6. "This takes logarithmic time and constant memory. The same loop also gives the first value at or above `k`, and the two together count the copies of `k`."
