# t008: Solution

**Clarifying questions:**
- The query returns a set, but the text asks for sorted results. Do you want the order, or only the right ids?
- Is the threshold inclusive? Can `k` be 0 or larger than the number of customers?
- Can revenue be zero or negative? Can it change after the insert?
- What should happen for an unknown referrer?
- Does credit stop at the direct referrer? I expect a follow-up here, so I want to leave room for it.
- What is the ratio of inserts to queries? The answer decides the data structure.

**Brute force:** Keep each total in a map and update the referrer on insert, which takes $O(1)$. On each query, filter by the threshold, sort by `(total, id)` and take the first $k$. The query takes $O(n \log n)$ time. A heap of size $k$ lowers it to $O(n \log k)$, but every query still reads all $n$ customers.

**Optimal approach:**

Store each total in a list indexed by id. Next to it, keep a sorted set of keys `(total, id)`.

**Key insight:** One insert changes only two totals, which are the new customer's and the referrer's. The sorted order can therefore be repaired with one removal and two additions. The pair `(total, id)` already contains the tie rule, so the sorted set needs no special comparison.

1. **Insert:** Validate first, then add the key `(revenue, new_id)`. If there is a referrer, remove its old key, raise its total, and add its new key.
2. **Query:** Jump to the first key that is at least `(min_total_revenue, -1)`. Every real id is at least 0, so this start point sits just before all customers who tie with the threshold. Then read $k$ keys in order.

The Python standard library has no sorted set, so the code has a small skip list. A skip list is a sorted linked list with extra levels of shortcut links. In an interview, ask to use `SortedList` from the `sortedcontainers` package, or `TreeSet` in Java. The rest of the class stays the same.

**Why it is optimal:** The query has to output up to $k$ ids, so $\Omega(k)$ is needed for the output. The $\log n$ factor also has a reason. Take $n$ distinct integers and insert them without referrers. Then run $n$ queries with $k = 1$, where each minimum is the previous answer's total plus 1. The answers list the customers in sorted order. An algorithm that branches on two-way comparisons needs $\Omega(n \log n)$ steps in the worst case to tell the $n!$ orders apart. There are $2n$ operations, so the average cost per operation is $\Omega(\log n)$ on such inputs. Our bounds match this one in that model, in expectation. The bound allows a trade between the two operations, and the write-heavy variant uses that freedom.

**Complexity:** $n$ is the number of customers, $d$ is the number of referrers above the new customer, and $m$ is the number of customers visited below one customer. The skip list bounds are expected values over its random levels.

| Operation | Time |
|---|---|
| `RevenueSystem.insert` | $O(\log n)$ |
| `lowest_k_in_order`, `get_lowest_k_by_total_revenue` | $O(\log n + k)$ |
| `get_total_revenue` | $O(1)$ |
| `get_referral_levels`, `get_revenue_n_levels` | $O(m \log m)$, where the log comes only from sorting each generation by id |
| `MultiLevelRevenueSystem.insert` | $O((d + 1) \log n)$, with $d$ capped by `max_levels` |
| `WriteHeavyRevenueSystem` | $O(1)$ amortized insert, $O(n \log n)$ first query after an insert, then $O(\log n + k)$ |
| `subtree_totals` | $O(n)$ |
| `LiveKBoard.insert` | $O(\log n)$ amortized, and `current` takes $O(k \log k)$ |

Every structure uses $O(n)$ space.

**Variants:**

1. **Account credits:** This is the same structure with new names. The two open questions become settings. Credits are integers, so a strict threshold $t$ is the same as an inclusive threshold $t + 1$. For highest first, the keys are `(-credit, id)`, and this keeps the smaller id first in a tie. The query then starts at the front and stops at the first account below the threshold. The indirect setting repeats the credit step up the chain of referrers.
2. **Many inserts, few queries:** Do not keep the order current. Each insert changes the totals and marks the saved order as stale. The first query after that sorts once, and later queries reuse the sorted list with a binary search. If inserts and queries strictly alternate, each query pays for a full sort, so the sorted set is the better choice there.
3. **Discussion-first phone screen:** The table below is what to have ready.

| Design | Insert | Query | Best for |
|---|---|---|---|
| Map, then sort on query | $O(1)$ | $O(n \log n)$ | very rare queries |
| Map, then a size-$k$ heap on query | $O(1)$ | $O(n \log k)$ | rare queries with small $k$ |
| Saved sorted order | $O(1)$ | $O(n \log n)$ first, then $O(\log n + k)$ | bursts of inserts, then bursts of queries |
| Sorted set | $O(\log n)$ | $O(\log n + k)$ | mixed load or many queries |

**Follow-ups:**

1. **A live top-k list:** A single heap of size $k$ is not enough for the lowest totals. A referral can raise a member's total so far that the member must leave, and the replacement comes from outside the heap. `LiveKBoard` therefore keeps two heaps. One holds the members with the worst one on top, and the other holds the remaining eligible customers with the best one on top. After each change, it swaps the two tops while the outside one is better.

   A changed total does not search the heap for the old entry. The code pushes a new entry and skips an old one when it reaches the top. Each insert adds at most a constant number of entries, so the cost is $O(\log n)$ amortized. If a sorted set is already in place, reading its first $k$ keys gives the same list with no extra code.

   The highest totals are easier when revenue is never negative. A member's total can only rise, so only a customer whose own total just changed can enter. A small structure over the $k$ members is enough in that case.

2. **Multi-level credit:** There are two basic choices.
   - **Many reads:** On insert, walk up the referrer links and add the revenue to every ancestor. Each changed total also needs its key removed and added again. The insert costs $O((d + 1) \log n)$, and $d$ can reach $n - 1$ when the referrals form one long chain. Reads keep their old cost.
   - **Many writes:** On insert, store only the revenue and the referrer. On a query, compute all totals in one pass. A referrer always has a smaller id than the customer it referred, so going from the newest id to the oldest finishes each child before its parent. `subtree_totals` does this in $O(n)$ time with no recursion. A lowest-k query then sorts, or uses a size-$k$ heap.

   Example 1 is a good one to trace aloud. Customer 4 brings 50, so customer 2 goes from 100 to 150 and customer 0 goes from 550 to 600. If a business rule caps the depth at $L$, the walk stops after $L$ steps and the insert costs $O((L + 1) \log n)$.

3. **Referrals by generation:** Run a breadth-first search over the child lists, and turn each frontier into one inner list. Start from the direct referrals, so the customer never enters the result. No visited set is needed, because each customer has one referrer and that referrer is older.

4. **Revenue down to N levels:** Use the same search and stop after $n$ generations. The search builds each generation only when it is needed. If one fixed small $N$ is queried all the time, keep the sum for each depth from 0 to $N$ per customer. An insert then updates at most $N$ ancestors, and the read adds at most $N + 1$ numbers.

**Pitfalls:**
- Changing a total while its key is still in the sorted set breaks the order. Remove the old key first, then change the total, then add the new key.
- The source's multi-level sample reads a parent link that its customer class never defines. Add that field. It also leaves out the sorted set, where every updated ancestor must be moved.
- The source's sample scans the sorted set from its start, which costs $O(n)$ when many customers are below the threshold. Its later version uses a binary search and avoids this.
- The source's loops check the size only after they add an id, except in the binary search version. For `k = 0` they return every qualifying customer.
- A referrer id of 0 is valid, so test `referrer_id is not None`. The test `if referrer_id:` loses the credit of customer 0.
- An id of -1 would silently read the last customer from a Python list. Validate the range before any change, so that a failed insert leaves no half-added customer.
- A recursive walk fails in Python near 1000 levels. All walks here are loops, and the tests use a chain of 5,000 customers and one of 50,000.
- `list.pop(0)` in a breadth-first search shifts the whole list each time. Use one list per generation, or a `deque`.

**How to say it in the interview:**
1. "I will confirm the rules first: direct referrals only, an inclusive threshold, and the smaller id on a tie. The return type is a set, so I will ask whether you also need the order."
2. "The simple version sorts on each query. That is fine when queries are rare, but it reads every customer each time."
3. "One insert changes only two totals. I can keep a sorted set of total and id, move the referrer's key, and answer a query with one search and k steps."
4. "I will write that version now. I remove the referrer's old key before I change the total, and I search from the minimum with id -1 to include ties."
5. "I will test the given example, a tie, `k = 0`, an unknown referrer, and a referrer with id 0."
6. "For multi-level credit, I can pay on insert by walking up the chain, or pay on read with one pass from newest to oldest. I would choose by the read and write ratio."
