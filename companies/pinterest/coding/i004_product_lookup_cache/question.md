# i004: AI-assisted round: add a read-through cache to a product lookup

**Kind:** coding (C01). **Roles:** SWE, general backend. **Level:** SDE2. **Round:** onsite AI-assisted coding, 45 minutes in the usual onsite format. **Reported month:** Sep 2026. **Difficulty:** untagged. **Mentions:** 4 for the wider topic of AI-assisted cache extension, which may also count question i015.

**Source:** a reported Pinterest interview (Sep 2026). The task, the interface and one example were available. The original project and its test cases were not, so the classes around the interface are modeled here. The trend report gave only a short summary. The round is new since August 2026, and some recruiters say that it counts less than the others. It still affects the result, because one candidate was rejected after it. In that report the interviewer said little during the round.

## Problem

You receive a small existing project and an AI assistant that can read it. The project has a product GET API, and every request reads the product from `ProductRepository`. Add a read-through cache so that the repository gets fewer calls. Then explain the whole change to the interviewer.

The project already has this interface:

```python
class ProductRepository:
    def get(self, product_id: str) -> Product | None: ...
```

Complete `ProductService.get_product(product_id)` with these rules:

1. Look in the cache first. If the product is there, return it and do not call the repository.
2. If it is not there, call `ProductRepository.get(product_id)`.
3. If the repository returns a product, store it in the cache and return it.
4. If the product does not exist, return `None`. You do not have to remember that it was missing.
5. The cache key depends on `product_id` and on nothing else, and two different ids never share a key.

Any cache call or repository call may fail. Explain what happens after an update, how callers avoid old data, and how production code should treat timeouts, cache failures and many misses at once.

**Names used by the tests (modeled here):**

- `Product(product_id, name)` is an immutable record.
- `Cache` has `get(key)`, `set(key, value, ttl_seconds)` and `delete(key)`. `get` returns `None` when the key is absent or expired.
- `InMemoryCache(clock)` is a `Cache` for one process. `clock` returns the current time in seconds.
- `cache_key(product_id)` returns the key text, which is `product:` followed by the id.
- `ProductService(repository, cache, ttl_seconds=300)` is the class to complete.
- `ProductService.stats()` returns the integer counts `hits`, `misses` and `cache_errors`.

## Examples

**Example 1 (from the source):** the repository holds product `p1`, and the cache starts empty.

| Call | Cache | Repository calls so far |
|---|---|---|
| `get_product("p1")` | miss, then the product is stored | 1 |
| `get_product("p1")` | hit | 1 |

**Example 2 (mine):** product `p9` does not exist.

| Call | Result | Repository calls so far |
|---|---|---|
| `get_product("p9")` | `None` | 1 |
| `get_product("p9")` | `None` | 2 |

**Example 3 (mine):** `cache.get` raises `ConnectionError` on every call, and `p1` exists. `get_product("p1")` still returns the product, and each call reads the repository once.

**Example 4 (mine):** the TTL is 10 seconds, and `p1` is stored at time 0. A lookup at time 9.9 is a hit. A lookup at time 10 is a miss.

## Constraints

- The source gives no sizes, traffic numbers or latency targets.
- `product_id` is a non-empty string, and `ttl_seconds` is a positive integer.
- Several threads may call one service at the same time.
- The candidate need not type the code by hand. The candidate must understand the project, review each change, run the tests and explain the design.

## Variants

- **Variant 1, updates and deletes:** Add `update_product(product)`, `delete_product(product_id)` and `invalidate_product(product_id)`. The repository now also has `save(product)` and `delete(product_id)`. A lookup that starts after a finished update must return the new product when the cache is healthy. The source asks for an explanation, and the method names are mine.
- **Variant 2, many misses at once:** Write `ConcurrentProductService(repository, cache, ttl_seconds=300, wait_timeout=2.0)`. When many threads miss on the same product together, the repository gets one call. Lookups of different products do not wait for each other. A caller never waits longer than `wait_timeout` for another caller's work, and it raises `ProductLoadTimeout` after that. The promise of Variant 1 must still hold when an update runs during a lookup. The source asks for an explanation, and the class is mine.

## Follow-ups

The first two come from the source. The others are likely next questions that I added.

1. How do invalidation and updates work, and how do you avoid stale data?
2. How do you handle timeouts, cache failures and concurrent misses?
3. What changes when the service runs on many servers with one shared cache?
4. Would you remember that a product is missing?
5. What would you measure after the launch?
6. How did you direct the AI assistant, and how did you check its work?

## Assumptions

- **Missing products:** They are not stored, because the source does not require it.
- **TTL value:** The default is 300 seconds, and the caller can change it. A `ttl_seconds` that is not a positive integer raises `ValueError`, and `True` is rejected too.
- **TTL boundary:** An entry is dead when its age equals the TTL. A read does not renew the TTL, and a new `set` does.
- **Ids:** An empty id or an id that is not a string raises `ValueError` before any cache or repository call. Ids are compared exactly, so case and spaces matter.
- **Cache failure:** An exception from the cache never reaches the caller. A failed read counts as a miss, and a failed write or delete is only counted.
- **Repository failure:** The exception reaches the caller unchanged, and nothing is stored. The service does not retry.
- **Counts:** Each lookup adds one hit or one miss, based on its first look in the cache. `cache_errors` adds one for each failed cache call.
- **Failed updates:** When `save` or `delete` raises, the cached copy is still removed, because the write may have reached the database.
- **Overlapping calls:** A lookup that overlaps an update may return either version. Only a lookup that starts after the update has returned must see the new one.
- **Failed cache delete:** The update still succeeds. The old copy may then be served until its TTL ends.
- **Direct database writes:** A write that skips the service is not seen until the TTL ends or someone calls `invalidate_product`.
- **Wait limit:** A `wait_timeout` that is not positive, not finite or longer than Python can wait (`threading.TIMEOUT_MAX`) raises `ValueError`.
- **Shared errors:** In Variant 2, callers that waited for a failed load receive the same error. The next lookup tries again.
- **Scope of Variant 2:** The one-call promise covers one service object in one process, with a working cache and no update during the load. A missing product is not stored, so a caller that comes too late to share a load reads the repository again.
- **Timeouts:** The cache client and the repository client enforce their own time limits and raise an error when a limit is passed.
