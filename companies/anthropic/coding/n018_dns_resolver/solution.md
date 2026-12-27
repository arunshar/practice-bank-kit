# n018: Simplified DNS resolver built in steps, solution

**Note:** This answer was written from scratch. Concurrent requests for the same name share one `Future`.

**Source advice:** The skill level is about a LeetCode medium, but the amount of code is closer to a small library. A clean structure from step 1 keeps the later steps from breaking it. To prepare, write a resolver over a fixed map with aliases and several record types in under 45 minutes. Then add the TTL cache, the loop check and the shared fetches. Also review `threading.Lock`, `concurrent.futures` and `functools.wraps`.

**Clarifying questions:**
- Does fallback mean another source for the same name, or another name? I assume another source.
- Which errors move to the next source? I assume only a source that could not answer.
- Is a record still valid at exactly its expiry time? I assume it is not.
- If a name has an `A` and a `CNAME` record, which one wins? I assume the asked type wins.
- Should simultaneous queries share work per whole query or per name? I assume per name, so different aliases share a common tail.

**Brute force:** Walk the chain from the start on every call, and ask the sources at every hop. With $k$ aliases and $s$ sources, each query makes up to $(k+1)s$ source calls. Then $q$ simultaneous queries make up to $q(k+1)s$ calls. If the visited names are kept in a list, the loop check also costs $O(k^2)$ comparisons.

**Optimal approach:** Split the work into two layers.
1. The outer layer is a loop over the hops of one query. It holds a local `visited` set and decides between an answer, the next alias and an error.
2. The inner layer returns the records for one name. It is the only place that knows about the cache, the running fetches and the fallback over sources.

The key insight is that the unit of caching and sharing is one name, and never the whole chain. The records of each name have their own TTL, so a chain can lose its last hop and keep the others. Queries that start from different aliases also meet at the shared names.

This choice removes a deadlock as well. The thread that fetches a name is called the leader, and it waits only for a source. It never waits for another shared `Future`, so threads cannot wait for each other in a circle.

The inner layer works in this order:
1. Take the lock. If the cache has a live answer, return it.
2. Under the same lock, look for a running fetch of the name. Join it if it exists, or register a new `Future` and become the leader.
3. Release the lock. A joining thread waits on the `Future`. The leader asks the sources in order.
4. On success, take the lock again, store the records and remove the `Future` in one step. Then set the result.
5. On any exception, remove the `Future` and pass the exception to the waiting threads.

Expiry is checked when an entry is read. No timer runs, so a test can move the clock and see the effect on the next call.

**Why it is optimal:** Take an empty cache and one working source, and suppose that a query must follow $k$ aliases. A correct resolver must ask for all $k+1$ names. If it skipped one, we could change the records of that name, and the correct answer would change while the resolver saw the same data. This solution asks once for each name, so it meets the bound of $k+1$ calls. Under fallback, a source is asked only after every earlier source failed, and the rules require those calls.

**Complexity:** Let $k$ be the number of aliases, $s$ the number of sources and $r$ the largest number of records at one name.
- A query makes at most $(k+1)s$ source calls. It makes none when every hop is alive in the cache.
- The local work is expected $O((k+1)(r+s))$, plus the length of the asked name for normalization.
- Simultaneous queries for one name share one round of at most $s$ calls.
- The cache holds the records of every name seen, or of at most `capacity` names. Each query adds $O(k)$ space for the visited names.

**Variants:**
- **Limited memory:** `solution.py` keeps the cache in an `OrderedDict`. A live read or a new answer moves the name to the end, and an overflow removes the name at the front. Each step is $O(1)$. An expired name still uses a slot until it is replaced or evicted.
- **Fallback over names:** `resolve_first` tries each name through the same resolver. It catches `DnsError` only, so a bad name and a programming error stay visible. It reports the first error, because the first name is the one that the user asked for.
- **Second assessment:** it is a separate debugging question, so nothing is built for it here.

**Follow-ups:**
1. **Sharing whole queries:** Let query 1 own the result of `a` and need `b`, while query 2 owns `b` and needs `a`. Each thread waits for the other, and neither visited set sees the loop. Sharing single-name fetches avoids this, and each query finds the loop with its own set. The test `test_queries_that_enter_one_loop_from_both_sides_all_end` covers this case.
2. **Caching a missing name:** Store a marker with its own short TTL. Real DNS takes this TTL from the `SOA` record of the zone. The marker for a missing name covers every type, but the marker for a missing type covers only that type. I would never store `SourceFailure` for long, because it describes the source and not the name.
3. **Serving old records:** Keep an expired entry for a limited extra time. When every source fails, return the old answer and report that it is old. The limit matters, because an address can move to another owner.
4. **Timeout:** Compute one deadline at the start of `resolve`, and pass the remaining time to each hop. A waiting thread calls `flight.result(timeout=remaining)`. Its timeout ends only its own wait, and the leader continues for the others. The leader needs a timeout inside the source call, because Python cannot safely stop a thread from outside.
5. **Next source after `NameNotFound`:** It is right when the sources hold different names, such as an internal zone and a public zone. It is wrong when they are copies of one zone. The answer is then final, and more calls only add load. I would make this a setting for each source.
6. **`asyncio`:** The structure stays the same, with one `asyncio.Task` per name. The check and the registration have no `await` between them, so they need no lock. Waiting callers use `asyncio.shield`, so that one cancelled caller does not cancel the shared fetch.
7. **Endless new aliases:** The visited set stops only when a name repeats. A hostile source can invent a new name each time. I would add a hop limit and raise a separate error when a query passes it.

**Pitfalls:**
- Checking the cache and the running fetches under two separate locks leaves a gap. A thread can miss the cache, and the leader can then finish before that thread looks for the fetch. The name is fetched twice.
- Holding the lock during a source call makes one slow name block every query.
- Forgetting to remove the `Future` after an exception makes the name unusable. Forgetting to set the exception makes the waiting threads hang.
- One visited set stored on the resolver reports loops that do not exist on the second query.
- Python's default recursion limit is 1000, so a recursive walk fails on a long chain. The loop here handles 5,000 aliases in the tests.
- Computing one TTL for the full chain either returns dead records or fetches live ones again.
- `except Exception: continue` around a source hides `NameNotFound` and real bugs.
- `str.lower` changes some non-ASCII text in surprising ways, so the character check comes first.
- `True` is an `int` in Python, so a plain `isinstance` check accepts it as a TTL.

**How to say it in the interview:** The real round is a proctored assessment with no interviewer, so use this as a plan for yourself or for a later discussion.
1. "I will keep two layers from step 1. One walks the chain, and one returns the records for a single name."
2. "For each error I will write down whether it is an answer or an outage. Only an outage moves to the next source."
3. "The walk is a loop with a visited set that belongs to one call, so long chains and repeated queries are safe."
4. "I cache per name with the arrival time, and I check the life on read with a clock that is passed in."
5. "For simultaneous queries, the cache check and the fetch registration happen under one lock, and the source call happens outside it."
6. "I share single-name fetches and not whole queries, because two queries in one loop could otherwise wait for each other. I test that case with a barrier."
