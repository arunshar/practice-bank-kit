# u107 solution: Customer revenue tracker with referral credit

**Clarifying questions:**

- Should `getLowestK` return a sorted list or a set? The source sorts by total and then by id, and it warns that the interviewer may say "set".
- Does credit stop at the direct referrer? The source's first example says yes.
- Is the threshold inclusive? The source says "at least", so yes.
- Can revenue be zero? The limits allow it. Can a total change later in another way, for example through a refund?
- How many queries arrive for each insert? The answer decides the data structure.

**Brute force:** Store each total in a list indexed by id. On each query, filter by the threshold, sort all qualifying pairs `(total, id)` and take the first $k$. An insert takes $O(1)$ time, and a query takes $O(n \log n)$ for $n$ customers.

**Optimal approach:** With at most $10^4$ calls, I write the simple version first and make its query cheaper. This is also the version that the source recommends to code.

1. **Insert:** Validate the input, append `revenue` to the list of totals, and return the index. With a referrer, add `revenue` to the referrer's entry. Only these two totals change.
2. **Query:** Walk over all totals and skip those below the threshold. Keep the $k$ smallest pairs `(total, id)` in a max-heap. A new pair enters only if it is smaller than the largest pair in the heap. At the end, sort the heap.

The pair `(total, id)` already contains the tie rule, so no special comparison is needed. In Python, `heapq.nsmallest(k, pairs)` does all of step 2 and returns a sorted list.

With $c$ customers and $10^4 - c$ queries, the walks check at most $c(10^4 - c)$ totals. The largest value is $5{,}000 \cdot 5{,}000 = 25$ million, so this version is fast enough for the source's limits.

**For many queries:** Keep a second structure, which is a sorted set of the pairs `(total, id)`. One insert changes only two totals, so the order can be repaired with one removal and two additions. A query jumps to the first pair that is at least `(minTotalRevenue, -1)`. Every id is at least 0, so this point lies just before all customers who tie with the threshold. Then it reads $k$ pairs in order. `FrequentQueryTracker` does this.

The Python standard library has no sorted set, so the code has a small skip list. A skip list is a sorted linked list with extra levels of shortcut links. In an interview, ask to use `SortedList` from the `sortedcontainers` package, or `TreeSet` in Java. The rest of the class stays the same.

**Why it is optimal:** The simple version is not the fastest design for many queries, and I would say so. For the sorted set there is a matching bound. Take $n$ different integers and insert them without referrers. Then run $n$ queries with $k = 1$, where each threshold is the previous answer's total plus 1. The answers list the customers in sorted order. An algorithm that branches on two-way comparisons needs $\Omega(n \log n)$ steps in the worst case to tell the $n!$ orders apart. There are $2n$ calls, so the average cost per call is $\Omega(\log n)$ on such inputs. The sorted set takes $O(\log n)$ expected time per call here, so it matches the bound in that model. In that model, no design can make both calls take constant time.

**Complexity:** Here $n$ is the number of customers, $m = \min(k, n)$, and $d$ is the number of customers above a new one in its referral chain. The bounds for the skip list are expected values over its random levels.

| Operation | Time |
|---|---|
| `CustomerRevenueTracker`, both inserts | $O(1)$ amortized |
| `CustomerRevenueTracker.getLowestK` | $O(n \log(m + 1))$ |
| `FrequentQueryTracker`, both inserts | $O(\log n)$ |
| `FrequentQueryTracker.getLowestK` | $O(\log n + m)$ |
| `ChainCreditTracker`, both inserts | $O(1 + d)$, where `max_levels` caps $d$ |
| `ChainCreditTracker.getLowestK` | $O(n \log(m + 1))$ |
| `chain_totals` | $O(n)$ |

Every tracker uses $O(n)$ space, and a query of the simple version uses $O(m)$ more.

**Variants:**

1. **Queries far outnumber inserts:** Use the sorted set from above. The order of the steps matters for a referral. Remove the referrer's old pair, then raise the total, then add the new pair. If the total changes first, the removal looks for a pair that is not in the set.
2. **Credit climbs the referral chain:** Store the referrer of each customer and walk up from the new customer. Add the revenue to everyone on the way, and stop at the top or after `max_levels` steps. No cycle can form, because a referrer is always an earlier customer. In example 1, the 50 of customer 2 goes to customer 1 and then to customer 0, so the totals are 90, 80 and 50.
3. **All customers known up front:** A referrer has a smaller id than the customer it referred. So go from the newest id to the oldest, and add each total to its referrer. Each total is final before it is passed up. One pass is enough, and it needs no recursion.

**Follow-ups:**

1. **Few queries or many queries:** I would show this table and ask about the load.

   | Design | Insert, with or without a referral | Query | Best for |
   |---|---|---|---|
   | List, then a heap of size $k$ | $O(1)$ | $O(n \log k)$ | few queries |
   | Saved sorted list, rebuilt when stale | $O(1)$ | $O(n \log n)$ first, then $O(\log n + k)$ | bursts of inserts, then bursts of queries |
   | Sorted set | $O(\log n)$ | $O(\log n + k)$ | a mixed load or many queries |

   In the first design, a referral is one addition in the list. In the last one, it is also one removal and one addition in the set.
2. **Direct credit or the whole chain:** The examples credit only the direct referrer, so I would build that first. If credit climbs the chain, an insert costs $O(1 + d)$ in the simple design and $O((1 + d) \log n)$ with the sorted set. The depth $d$ can reach $n - 1$ when the referrals form one long chain. If inserts dominate, I store only revenue and referrer, and I compute all totals with `chain_totals` on a query.
3. **Later changes:** More spending or a refund is another change of one total. The simple design changes one list entry. The sorted set removes the old pair and adds the new one. I would ask whether the referrer's credit changes too. If it does, the referrer of each customer must be stored.
4. **Largest totals at or below a limit:** In the simple design, flip the filter and keep the $k$ largest totals. Use the pair `(-total, id)`, so that the smaller id still wins a tie. In the sorted set, store the same pair and start at `(-limit, -1)`.
5. **Many threads:** One insert creates an id and changes two totals, and with the sorted set it also changes three entries there. These steps must look like one step, so one lock protects the whole insert. A query takes the same lock or a shared read lock. If queries are long, they can read an unchanging copy of the order that a writer replaces.
6. **More than one machine:** Split the customers by id. Each machine answers `getLowestK` for its own customers, and a coordinator merges the sorted lists and keeps $k$ ids. A referral can touch two machines. So the credit goes to the referrer's machine as a message with a unique id, and that machine applies each message once. Totals are then correct after a short delay, and I would ask whether that is acceptable.

**Pitfalls:**

- A referrer id of 0 is valid. The test `if referrerId:` loses the credit of customer 0, so test `is not None`.
- An id of -1 would silently read the last customer from a Python list. Validate the range before any change, so that a failed call leaves no half-added customer.
- Starting the search in the sorted set at `(minTotalRevenue, 1)`, or at the threshold plus 1, skips customers who tie with the threshold.
- Totals can grow to $10^4 \cdot 10^9 = 10^{13}$, although each revenue fits in 32 bits. Use 64-bit integers in Java or C++.
- A min-heap over all qualifying customers also works, but it holds up to $n$ pairs. A max-heap of size $k$ holds at most $k$.
- Returning the heap without a final sort breaks the required order.

**How to say it in the interview:**

1. "I will confirm the rules. Only the direct referrer gets credit, the threshold is inclusive, and the result is sorted by total and then by id. Or do you only need a set?"
2. "I store totals in a list, because ids are 0, 1, 2 and so on. An insert appends one number and may add to one other number."
3. "For the query, I filter by the threshold and keep the k smallest pairs of total and id in a heap. That is n log k."
4. "I trace your first example. The totals become 40, 80 and 50, so with a threshold of 45 the order is customer 2 and then customer 1."
5. "I test equal totals, fewer than k customers, referrer 0, and a referrer who gets credit several times."
6. "If queries dominate, I keep a sorted set of the same pairs. A referral removes the referrer's old pair and adds the new one, and a query jumps to the threshold and reads k entries."

**Practice:** Write the list and heap version and trace both source examples. Then explain the sorted-set version and its update steps aloud without code.
