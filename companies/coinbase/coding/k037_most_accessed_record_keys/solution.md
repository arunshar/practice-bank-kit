# k037: solution

**Clarifying questions:**

- Which operations exist, and what does each one return?
- Does a `get` or `delete` that finds nothing still count?
- Does a key keep its count after its record is deleted?
- How are equal counts ordered?
- Does the query itself count? It targets no single key, so I would say no.
- How many keys are there, how large is `n`, and how often is the query called compared with the other operations?

**Brute force:** Keep a log of every targeted key. For each query, count the whole log and sort the keys. With $m$ operations and $K$ distinct keys, a query costs expected $O(m + K \log K)$ and the log takes $O(m)$ space. The log grows without limit, which is the main problem.

**Optimal approach:** Keep two hash maps. One maps a key to its record, and the other maps a key to its count. Each operation adds 1 to the count in expected $O(1)$ time. The counts are separate from the records, so a count survives when the record is removed.

For the query, pick the best $n$ entries ordered by the pair (negated count, key). `heapq.nsmallest` does this with a heap that never holds more than $n$ entries. The query then costs $O(K \log n)$, and the operations stay cheap. This is a good choice when queries are rare.

When queries are frequent, keep a list of (negated count, key) pairs sorted at all times. An operation removes the old pair and inserts the new one. A query reads the first $n$ pairs.

**Why it is optimal:**

- **Operations in the base design:** Each one does a constant number of hash map steps, in expected time. No method can do less than constant work.
- **Queries in the base design:** The base design keeps no order among the counts. Any key that a query skipped could hold the highest count, so the query must look at all $K$ keys. That is $\Omega(K)$ for this design. The heap adds a factor of $\log n$. A selection method such as quickselect can reach expected $O(K + n \log n)$.
- **Queries in the sorted design:** A query does work in proportion to the $\min(n, K)$ keys that it returns. It cannot return them with less work.
- **Limit of the claim:** Neither design is best for every mix of calls. The first favors operations and the second favors queries.

**Complexity:** $K$ is the number of counted keys and $F$ is the number of stored fields. Times exclude the cost of hashing and comparing the key text.

| Design | `set`, `get`, `delete` | `top_n` | Space |
|---|---|---|---|
| `Database` | expected $O(1)$ | $O(K \log n)$ | $O(K + F)$ |
| `FrequentQueryDatabase` | $O(\log K)$ comparisons plus $O(K)$ element shifts | $O(\min(n, K))$ | $O(K + F)$ |

The shifts in a Python list are one fast memory move. A balanced search tree or a skip list makes an update $O(\log K)$, and a query becomes $O(\log K + n)$. Python's standard library has neither.

**Variants:**

- **Frequent queries:** `FrequentQueryDatabase` overrides only the counting step and the query. The other methods are inherited, so the two designs share one set of counting rules.
- **Stored keys only:** `StoredKeyDatabase` counts a `get` or `delete` only when the field exists. It drops the count when the record empties. An empty string is a stored value, so the test is `is not None`.
- **Command list:** `run_commands` maps each command name to its argument count and method. It checks `n` character by character, because `int()` accepts digits outside ASCII, as well as spaces and signs.
- **Constant time updates:** A count only goes up by 1. You can keep one group of keys for each count, and link the groups in count order. A key then moves to the neighbor group in $O(1)$. This is direct when any order among tied keys is acceptable. Ordering the ties by key needs a sorted structure inside each group. This variant is not coded here.

**Follow-ups:**

- **Millions of keys and a small `n`:** The base query reads every key, which is too slow if it runs often. I would keep the keys ordered as counts change, using a balanced tree or the count groups above. If some delay is allowed, I would recompute the list on a timer and serve the cached copy.
- **Many threads:** The read, add and write of a count is not atomic, so updates can be lost. One lock around each method is correct and simple. If the lock is contended, I would split the keys into shards with one lock each. A query then merges the best $n$ of every shard. It is not a view of one point in time unless it takes all the locks.
- **Many servers:** Route each key to one server by its hash. Each key's full count then lives in one place, so the global Top N is inside the union of the local Top N lists. If one key's traffic is spread over servers, merging local lists can miss a key, so the counts must be summed first. If exact counts do not fit in memory, I would use an approximate method such as Space-Saving or a Count-Min sketch with a heap. I would say that the answer is approximate.
- **Last hour only:** Keep a queue of (time, key) events. Drop events older than one hour and subtract them from the counts, both on writes and before a query. Counts now go down too. To save memory, group the events into one bucket per minute and accept an error of one minute at the edge.

**Topics named by the source:** hash map, sorting, top k and data structure design. The hint in the source was not available, so its content is unknown.

**Pitfalls:**

- Storing the count inside the record loses it when the record is deleted.
- Counting once per field breaks the rule that the count belongs to the key.
- Calling the public `get` from inside `delete` or `set` counts one operation twice.
- `Counter.most_common(n)` orders ties by first insertion, which is not the tie rule chosen here.
- A negative `n` in a slice such as `keys[:n]` returns a wrong list without an error, so check `n`.
- A heap that gets a new entry on every operation must skip old entries, or it returns the same key more than once.

**How to say it in the interview:**

1. "I will first confirm what counts, how ties are ordered and whether a deleted key keeps its count."
2. "I keep records and counts in two maps, so every operation updates the count in one place."
3. "For the query I select the best n by count and key, which costs K log n."
4. "I will code that and test a tie, a miss, a deleted record and an n larger than the key count."
5. "If queries are frequent, I move the cost to updates by keeping the keys sorted."
6. "For threads or several servers, I would lock or shard by key, and merge the lists from each shard."
