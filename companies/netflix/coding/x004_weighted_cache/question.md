# x004: Cache with a total weight limit

**Metadata:** kind: coding | topic: heaps, top-k, intervals and sweep line | roles: Software Engineer, Data Platform | level: not stated | round: technical phone screen (version A) and onsite (version B) | reported month: Mar 2026 and Apr 2026 | mentions: 4 | difficulty: not tagged

**Source:** a reported Netflix interview (Apr 2026) for version A and a reported Netflix interview (Mar 2026) for version B. Both reports date the interviews themselves to October to December 2025. The rules of both versions, the first two examples and the command format come from the source. The remaining examples were written for this bank.

## Problem

An ordinary cache limits how many keys it holds. This cache limits the sum of the weights of its entries. Every entry has a key, a value and a positive integer weight.

Write `WeightedCache(capacity)` with two operations:

- `get(key)` returns the stored value, or `-1` when the key is not stored.
- `put(key, value, weight)` inserts a new entry. When the key is already stored, it replaces both the value and the weight.

After every `put`, the sum of the stored weights must be at most `capacity`. When the sum is larger, remove the entry with the largest weight, and repeat until the sum fits. When several entries share the largest weight, any rule is fine as long as it is deterministic.

An item that weighs more than `capacity` can never fit, so the suggested behavior is to ignore that `put`.

For the tests, also write these methods:

- `total_weight()` returns the sum of the stored weights.
- `entries()` returns a dict from each stored key to `(value, weight)`.
- `len(cache)` and `key in cache` work as usual.

## Examples

**Example 1 (source):** The capacity is 10.

| Call | Result | Stored weights afterwards |
|---|---|---|
| `put("A", 1, 6)` | | A: 6, total 6 |
| `put("B", 2, 5)` | the total reaches 11, so A leaves | B: 5, total 5 |
| `get("A")` | `-1` | |
| `get("B")` | `2` | |

**Example 2 (source, version B):** The limit is 10. After `put("a", 1, 6)` and `put("b", 2, 5)` the total would be 11, so entries leave until the total is at most 10. The source does not say which entry stays, because the policy is your choice.

**Example 3 (this bank):** The capacity is 10. After `put("a", 1, 5)` and `put("b", 2, 6)`, only `a` is stored, because the new entry is the heaviest one.

**Example 4 (this bank):** The capacity is 10. After `put("a", 1, 6)`, `put("b", 2, 4)` and `put("a", 3, 5)`, both keys are stored and the total is 9.

**Example 5 (this bank):** The capacity is 10. After `put("a", 1, 3)` and `put("a", 9, 11)`, `get("a")` returns `1`.

## Constraints

- `capacity >= 1` and `weight >= 1`, and both are integers.
- Version A asks for about $O(\log n)$ per operation, where $n$ is the number of stored entries.
- Version B states a limit of at most $10^9$ and up to $10^5$ operations.

## Variants

Variants 1 to 3 come from the source. Variant 3 is only a short phrase there, so its exact rule is ours. Variants 4 and 5 were added for this bank.

1. **Choose your own policy (version B, onsite):** Build a generic cache where `get` returns `None` (null) for a missing key. You pick the eviction policy, for example LRU, LFU or your own rule. Explain the policy, explain how an update changes the total, and state the time complexity. Write `WeightedLRUCache(max_weight)`, which removes the least recently used entry first.
2. **Text input:** Write `run_commands(text)`. Line 1 is the capacity and line 2 is the number of commands. Each later line is `PUT key value weight` or `GET key`. Return one output line per `GET`. For Example 1 the script is `10`, `4`, `PUT A 1 6`, `PUT B 2 5`, `GET A`, `GET B`, and the result is `-1` and `2` on two lines.
3. **LFU with weights:** The trend guide describes the question as a kind of LFU cache whose eviction depends on weight. Write `ScoredWeightedCache(max_weight, score)`. It removes the entry with the lowest score first, and `score` receives an `Entry` with `key`, `value`, `weight` and `use_count`. Also write the score functions `fewest_uses` and `fewest_uses_per_weight`.
4. **The other tie rule:** `WeightedCache(capacity, newest_first=False)` removes the entry that was written earliest among equal weights.
5. **Several threads:** Write `ThreadSafeCache(cache)`, which lets several threads share one of the caches above. One commenter asked whether the onsite version needed this, and the page shows no answer. The phone screen candidate said that the screen was not a concurrency round.

The source also tags four public problems as related: LRU Cache, LFU Cache, Design In-Memory File System and Implement Trie.

## Follow-ups

The guide names a scale follow-up for this question. It also says that Netflix coding questions often add lazy cleanup, capacity and scale. The source gives no exact wording, so the questions below are ours.

1. **Lazy cleanup:** How do you handle outdated bookkeeping after an update, and how much memory can it use?
2. **Capacity:** What should happen when an operator lowers the capacity while the cache is running?
3. **Scale:** One machine or one lock is no longer enough. How do you split the cache, and what breaks?
4. **Policy:** Is it a good idea to remove the heaviest entry first? When would you choose another rule?
5. **Oversized update:** A key is stored, and a new value for it is too heavy. Should the old value stay?
6. **Expiry:** How would you add a time to live for each entry?
7. **Testing:** How would you test this cache?

## Assumptions

1. **Limit:** The limit is inclusive. A total equal to the capacity evicts nothing, and an item as heavy as the capacity can be stored.
2. **Ties in `WeightedCache`:** Among equal weights, the entry written last leaves first. An update counts as a new write, even when the weight stays the same. This matches the sample solution in the source.
3. **The entry just written:** In `WeightedCache` it competes with all the others, so it can leave in the same call. In `WeightedLRUCache` and `ScoredWeightedCache` it always stays, because a weight above the limit was already refused.
4. **Oversized put:** The call is ignored completely. An older entry of the same key stays, and the call does not count as a use.
5. **Reads:** `get` does not change the eviction order in `WeightedCache`. In the other two caches a successful `get` counts as one use. A miss, `in`, `len` and `entries` never count.
6. **Use counts:** The `put` that inserts a key gives it a count of 1. Each later stored `put` and each successful `get` adds 1. A key that was evicted starts again at 1.
7. **Ties in `ScoredWeightedCache`:** Among equal scores, the least recently used entry leaves first. The score may depend only on the entry it receives. A NaN score raises `ValueError`.
8. **Invalid numbers:** A capacity or a weight that is not an `int`, is a `bool`, or is below 1 raises `ValueError`, and the cache does not change.
9. **Missing values:** `-1` from `WeightedCache` can also be a stored value, and `None` can be a stored value in the other caches. Use `key in cache` to tell the cases apart.
10. **Keys:** Any hashable key works. Keys do not have to be comparable with each other.
11. **Text input:** Commands are uppercase, keys are strings without spaces, and values and weights use ASCII digits with an optional minus sign. Blank lines are skipped. Any other line, or a wrong command count, raises `ValueError`.
12. **Threads:** Only `ThreadSafeCache` is safe to share between threads.
