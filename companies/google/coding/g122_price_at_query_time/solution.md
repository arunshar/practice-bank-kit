# g122 solution

Let $n$ be the number of changes and $q$ the number of queries. In every bound, read a logarithm as at least 1.

**Clarifying questions:**

- Does a query at the exact time of a change see the new price? The source says yes.
- What should I return for a query before the first change? The source says `None`.
- Can two changes share a timestamp, and which one wins? I assume the later one in the list.
- Are both lists sorted, or only the changes?
- Should the answers keep the order of the queries?

**Brute force:** For each query, scan all changes and keep the last one that is not after the query. This takes $O(nq)$ time. With $10^5$ of each, that is $10^{10}$ steps, which is too slow.

**Optimal approach:** Both lists are sorted, so sweep them together with two pointers.

1. Keep `used`, the number of changes that are at or before the current query, and `current`, the price of the last of them. At the start, `used` is 0 and `current` is `None`.
2. For each query, move `used` forward while the next change has a timestamp less than or equal to the query. Update `current` at each step.
3. Append `current` to the answers.

The pointer never moves back, because a later query can only include more changes. After the loop for a query, `current` holds the price of the latest change at or before it, which is the definition of the answer.

Here is the trace for the source example.

| Query | Changes taken in this step | `current` |
|---|---|---|
| -10 | none | `None` |
| 20 | time 0 | Price A |
| 50 | time 50 | Price B |
| 499 | none | Price B |
| 600 | time 500 | Price C |

**Why it is optimal:** Writing the output already takes $\Omega(q)$ time. For the changes, consider methods that learn about timestamps only by comparing them, and let all $n$ prices differ. The answers of sorted queries form a list of $q$ choices that never go down, where each choice is one of $n + 1$ outcomes. There are $\binom{n+q}{q}$ such lists, so some input needs at least $\log_2 \binom{n+q}{q}$ comparisons. For $q = n$ this is at least $n$, so the sweep is best possible up to a constant factor when the two lists have similar lengths. It is not the best choice when $q$ is much smaller than $n$, and follow-up 2 covers that case.

**Complexity:**

| Function | Time | Extra space beyond the output |
|---|---|---|
| `prices_at_queries` | $O(n + q)$ | $O(1)$ |
| `prices_in_any_order` | $O(n + q \log n)$ | $O(n)$ for the list of times |
| `prices_in_any_order_batch` | $O(n + q \log q)$ | $O(q)$ |
| `TimeMap.set` | $O(1)$ expected and amortized | at most one entry per write |
| `TimeMap.get` | $O(\log m)$ expected, for $m$ writes of the key | $O(1)$ |

The $O(n)$ part of `prices_in_any_order` comes from checking the order of the changes and copying their times. If the caller promises a sorted list, search the pairs directly and the time is $O(q \log n)$. The `TimeMap` rows treat hashing one key as constant time.

**Variants:**

1. **A store with many keys:** Keep a dictionary from each key to two parallel lists, one with times and one with values. Writes for a key arrive in order, so an append keeps the times sorted. A read is the same lookup as in follow-up 1. The only differences are the dictionary and the empty string for a missing value.

**Follow-ups:**

1. **Queries in any order:** There are two good methods.
   - **One search per query:** Count the changes at or before the query with `bisect_right`, which is an upper bound search. If the count is 0, the answer is `None`. Otherwise the answer is at index count minus one.
   - **Sort and sweep:** Sort the indexes of the queries by time, run the sweep, and write each answer back to its original index.
   - **Comparison:** The costs are $q \log n$ against $q \log q + n$. The search is never worse by more than a constant factor. If $q \ge n$, then $q \log n \le q \log q$. If $q < n$, then $q \log_2 n = q \log_2 q + q \log_2(n/q)$, and the last term is less than $n$. The search also answers each query as soon as it arrives.
   - **When to sort:** Sorting is useful when the changes can only be read once from start to end, for example from a file. It is also good when the queries are almost sorted, because Python's sort runs close to linear time on such input.
2. **Ten queries and a billion changes:** Use one binary search per query. That is about 30 steps per query, and the sweep would read the whole list. For sorted queries, start each search at the position of the last answer and double the step until it passes the query. This is called galloping, and its cost is $O(q \log(2 + n/q))$.
3. **A late correction:** Insert the pair at its sorted position, or replace the price if the timestamp exists. The search is $O(\log n)$, but a Python list shifts up to $n$ items, so the insert is $O(n)$. If corrections are common, a balanced search tree makes both steps $O(\log n)$. Old reports may have used the wrong price, so I would also store when each row was recorded.
4. **Millions of products:** Store rows with the key (product, timestamp) in sorted order, in a database index or in sorted files. One lookup seeks to (product, query time) and steps back to the previous row, and it must check that the row has the same product. Partition by product so that one lookup touches one machine. For a large batch, sort the queries by (product, time) and merge them with the rows.

**Pitfalls:**

- **Lower bound in place of upper bound:** `bisect_left` at time 50 in the source example gives count 1, so the answer becomes Price A. The right answer is Price B.
- **Missing guard:** With count 0, index -1 silently returns the newest price.
- **Starting with the first price:** `current` must start as `None`. Starting with Price A gives a wrong answer for the query at -10.
- **An `if` in place of the `while`:** One query can pass several changes at once, for example when the only query is 600.
- **Lost order:** After sorting the queries, write the answers back to the original positions.
- **Testing for a price with `if price`:** A price of 0 is a real price. Compare with `None`.

**How to say it in the interview:**

1. "A query on a change time takes the new price, and a query before the first change gives `None`. I will confirm both rules."
2. "The simple version scans all changes for each query, which is $n$ times $q$."
3. "Both lists are sorted, so one pointer over the changes only moves forward. The total is $n + q$."
4. "I will trace -10, 50 and 600, because they cover the start, an exact match and the end."
5. "If the queries are not sorted, I run one upper bound search per query and step back by one. That is $q \log n$."
6. "I could also sort the query indexes and reuse the sweep. The search is never worse by more than a constant factor, and it can answer queries one at a time."
