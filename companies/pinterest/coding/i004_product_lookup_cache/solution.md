# i004: solution

**Clarifying questions:**

- Where does the existing code read products, and does any other path write them?
- Does the project already have a cache client, or do I add one behind a small interface?
- How old may a product be? This decides the TTL and how strict invalidation must be.
- Are missing ids common enough to store?
- Is the cache shared by all servers, or does each process have its own?
- When the cache is down, can the repository carry the full traffic?
- Which tests exist, and how do I run them?

**Brute force:** Call the repository on every request, which is what the project does today. For $n$ requests this makes $n$ repository calls. It never serves an old copy, and it uses no extra memory. The random test uses a different slow reference, which scans the full history of stores and drops to decide whether each lookup should be a hit.

**Optimal approach:** The service reads the cache, falls back to the repository, and stores what it found.

1. Build the key `product:{product_id}`. The prefix is fixed, so different ids give different keys, and other data in a shared cache does not collide.
2. Read the cache inside a `try` block. If the value `is not None`, return it.
3. Call the repository outside any `try` block, so its errors reach the caller.
4. If the result is `None`, return `None` and store nothing.
5. Store the product with a TTL inside a second `try` block, then return the product.

The key insight is that the two dependencies have different roles. The repository holds the truth, so its failure is a real failure. The cache only saves work, so its failure must cost time and never an error. Two small `try` blocks express this. One large `try` block around the whole method would hide repository errors, and that is a common flaw in generated code.

Strictly, this code is the cache-aside pattern, because the service fills the cache. In a strict read-through design, the cache library calls the repository itself. The caller of `get_product` sees the same behavior, and the source uses the name read-through for this code. I would mention the difference in one sentence.

**Why it is optimal:** Take one product that exists, a healthy cache, no updates and requests that do not overlap. The first request must reach the repository, because no other place has the data. When a copy may live for at most $T$ seconds, a request that finds the last loaded copy expired must also load again. The code calls the repository in exactly these cases, so under the same TTL rule no method that loads only on request makes fewer calls. For overlapping requests, Variant 2 reaches one call per group of misses.

**Complexity:** Let $m$ be the number of different products held in the cache.

| Operation | Time besides cache and repository calls | Cache calls | Repository calls |
|---|---|---|---|
| Hit | $O(1)$ average | 1 | 0 |
| Miss in `ProductService` | $O(1)$ average | 2 (1 when the product is missing) | 1 |
| Miss in `ConcurrentProductService`, first caller | $O(1)$ average | 3 (2 when missing) | 1 |
| Miss in `ConcurrentProductService`, waiting caller | $O(1)$ average | 1 | 0 |
| Update or delete | $O(1)$ average | 1 | 1 |

The key has the length of the id, and I treat that length as a constant. The cache holds $O(m)$ products. `InMemoryCache` removes an expired entry only when someone reads it, so it has no size limit. A real deployment needs a limit with eviction, which question i015 covers.

**Variants:**

- **Variant 1, updates and deletes:** Write the database first, then delete the key. Deleting before the write is worse, because a reader can load the old row and store it again before the write lands. The delete runs in a `finally` block. A `save` that raises a timeout may still have committed, and an extra delete costs only one more miss.
- **Why delete and not overwrite:** Two updates can finish in one order in the database and in the other order in the cache. An overwrite could then leave the older value in the cache. A delete leaves nothing behind, and the next lookup reads the database.
- **The race that remains in the simple service:** A reader misses and reads the old row. An update then writes the new row and deletes the key. The reader finally stores the old row, and it stays until the TTL ends. This race is the reason that Variant 2 also changes what `invalidate_product` does, by overriding its private helper `_drop_from_cache`.
- **Variant 2, many misses at once:** The service keeps a dict from key to a "flight", which is one load in progress. The first caller that misses registers a flight and does the load. Later callers find the flight and wait for its result. The dict lock is held only for the dict access, so slow products do not block other products.
- **The second look:** A caller can miss, pause, and register its flight after another flight has already finished. The first caller therefore looks in the cache once more before it calls the repository. Without this step, the late caller would make a second repository call. The step does not help when the product is missing, because nothing was stored, so the late caller then reads the repository again.
- **Updates during a load:** In Variant 2, `invalidate_product` cancels the current flight, deletes the key, and cancels again. A cancelled flight still answers the callers that joined it, but it must not store its product.
- **Why the flight has its own lock:** The store and the cancel both take the flight's lock. Either the store finishes before the cancel, and the delete then removes it, or the cancel comes first and the store is skipped.
- **Why it cancels twice:** A flight can start between the first cancel and the delete, and its second look can pick up the old copy. The second cancel removes that flight from the dict, so a caller that arrives after the update cannot join it.

**Follow-ups:**

1. **Invalidation and stale data:** I use three layers. The write path deletes the key after the database write. The flight rule stops an older load from storing its row after that delete. The TTL limits the damage when a delete is lost or when someone writes to the database directly. If old prices are not acceptable for checkout, that path should read the database and skip the cache.
2. **Timeouts, cache failures and concurrent misses:**
   - **Timeouts:** The cache client gets a short limit, well below a normal database read. The repository client gets a limit that fits the request deadline. The code expects each client to raise when its limit passes.
   - **Cache failures:** A failed read is a miss, and a failed store is ignored after it is counted. When the cache is fully down, a lookup of an existing product pays the cache timeout twice in the simple service, once for the read and once for the store. Variant 2 can pay it three times, because it reads the cache twice. A circuit breaker skips the cache for a short time after repeated errors.
   - **Protecting the database:** A dead cache sends all traffic to the database. I would limit concurrent repository reads and reject the excess quickly.
   - **Concurrent misses:** Variant 2 shares one load per product inside a process. Another option serves the expired copy while one worker refreshes it, which gives low latency but older data. Adding a small random amount to each TTL stops many keys from expiring together.
3. **Many servers with one shared cache:** The flight dict covers one process, so $S$ servers can make up to $S$ calls for one hot miss. That is often acceptable. If it is not, a short lock in the shared cache lets one server load while the others wait briefly or serve an old copy. The lock needs an expiry, because its owner can crash. The stale store race also returns between servers. A fix is to keep a version number in each row and let the cache accept a write only when its version is newer. After a delete, the cache must keep the version for a while as a marker, or it has nothing to compare with.
4. **Missing products:** I would start without storing them, because the task does not require it. If many requests ask for ids that do not exist, I would store a special marker with a short TTL. The marker must differ from `None`, because `None` already means a miss. Creating a product must then delete the marker, and `update_product` already deletes the key.
5. **Measurements:** I would track the hit rate, cache latency, cache errors by operation, how often a cache error sends a lookup to the repository, repository calls per second, time spent waiting for another caller, and reports of old data. The hit rate alone is not enough, because the goal is fewer repository calls. `stats()` shows where the first counters belong.
6. **Directing the assistant:** The reported candidate was rejected in this round. The feedback was that they prompted before they understood the project, and that the result did not solve the task. I would read the code first and write the five rules down. Then I would ask for one small change at a time and run the tests after each one.

**Pitfalls:**

- `if cached:` treats a product with a false truth value as a miss. Compare with `None`.
- One wide `try` block hides repository errors or calls the repository twice.
- Storing `None` looks harmless, but this cache interface cannot tell it from a miss.
- A global lock around the whole lookup does give one call per product, but every product then waits for the slowest one.
- Waiting callers need a time limit, and a failed load must wake them. The `finally` block does this.
- When an old flight finishes, it must remove only its own dict entry, because a newer flight may own the key.
- Mutable products are risky in an in-process cache, because one caller could change the copy that others receive. The record here is frozen.
- With a serialized cache, a new product format can break old entries. Put a format version in the value or the key, and treat an entry that cannot be read as a miss.

**How to say it in the interview:**

1. "Before I prompt, I want to read the service, the repository and the tests, and find every place that writes a product."
2. "These are the rules I will hold the change to. A hit makes no repository call, a missing product is not stored, and the key depends only on the id."
3. "The repository is the truth and the cache is a helper. Cache errors are absorbed and counted, and repository errors reach the caller."
4. "I will ask the assistant for the lookup first, then for tests that count repository calls, and I will review each diff before the next step."
5. "For updates I write the database, then delete the key, and the TTL is the backstop. There is one race with a slow reader, and I can close it inside a process by cancelling the older load."
6. "For many misses at once, one caller loads and the others wait with a limit. Across servers I would first measure, and then decide whether a shared lock or row versions are worth the added work."
