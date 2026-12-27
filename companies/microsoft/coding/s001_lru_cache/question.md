# s001: LRU cache, with thread safety, expiry, LFU and sharding extensions

**Kind:** coding | **Topic:** trees, tries and linked lists | **Roles:** SWE, MLE | **Level:** untagged | **Round:** phone screen and onsite coding (45 min) | **Reported month:** Aug and Oct 2026 | **Difficulty:** medium | **Mentions:** 7

**Source:** a reported Microsoft interview (Oct 2026). Only a short statement of the base problem was available. The source calls it the most repeated cache question at the company. The follow-ups were available as titles only, so this file writes their exact rules and lists each choice under Assumptions. The answer builds on the one in the ByteDance bank.

## Problem

Write a class `LRUCache` that stores key and value pairs and never holds more than a fixed number of them.

- `LRUCache(capacity)` creates an empty cache that can hold `capacity` pairs.
- `get(key)` returns the value stored under `key`, and it counts as a use of that key. It returns `-1` when the key is absent.
- `put(key, value)` adds a new pair, or replaces the value of a key that is already there. It also counts as a use, and it returns nothing.
- When a new pair would push the cache over its capacity, the key that has gone unused for the longest time is removed.

Both calls must take $O(1)$ time. Write the data structure by hand. Several interviewers refused an answer that calls a library ordered map.

## Examples

The source shows no example. All examples in this file were written for this bank.

**Example 1:** The capacity is 2.

| Step | Call | Returns | Keys afterward, oldest use first |
|---|---|---|---|
| 1 | `put(1, 1)` | nothing | 1 |
| 2 | `put(2, 2)` | nothing | 1, 2 |
| 3 | `get(1)` | 1 | 2, 1 |
| 4 | `put(3, 3)` | nothing | 1, 3 |
| 5 | `get(2)` | -1 | 1, 3 |
| 6 | `put(4, 4)` | nothing | 3, 4 |
| 7 | `get(1)` | -1 | 3, 4 |
| 8 | `get(3)` | 3 | 4, 3 |
| 9 | `get(4)` | 4 | 3, 4 |

**Example 2:** An update refreshes the key and removes nothing. With capacity 2, run `put(1, 10)`, `put(2, 20)`, `put(1, 11)` and `put(3, 30)`. Then `get(2)` returns -1 and `get(1)` returns 11.

## Constraints

- Both calls take $O(1)$ time on average.
- The source gives no limits on the capacity, the keys, the values or the number of calls. The tests use up to 200,000 calls with a capacity of 3000.

## Variants

The source names four extensions, which are expiry, LFU, thread safety and operation across machines. The class names, the split into six parts and the examples are choices of this bank.

1. **Expiry on use:** `TTLCache(capacity, default_ttl, clock)` gives each entry a lifetime. `put(key, value, ttl)` can override the default. `get` returns `-1` for an expired entry. An expired entry must never cause the removal of a live one.
   - `sweep()` removes all expired entries and returns how many it removed.
   - `stored()` returns how many entries are held, with the expired ones that nobody has removed yet.
   - Example: with capacity 2 and a default lifetime of 100, run `put(1, 1)` and `put(2, 2, ttl=5)` at time 0. At time 5, `put(3, 3)` removes key 2, and key 1 stays.
2. **Expiry in the background:** `SweptTTLCache(capacity, default_ttl, interval, clock)` follows the same rules, and many threads can share it. It also removes expired entries when nobody calls it. `close()` stops this background work.
3. **Least frequently used:** `LFUCache(capacity)` removes the key with the lowest use count. Among keys with the same count, it removes the one that was used longest ago. Both calls stay at $O(1)$ average time. `use_count(key)` returns the count of a key, or 0 when the key is absent.
   - Example: with capacity 2, run `put(1, 1)`, `put(2, 2)`, `get(1)` and `put(3, 3)`. Key 2 leaves. After `get(3)`, keys 1 and 3 both have count 2, so `put(4, 4)` removes key 1.
4. **Many threads:** `LockedLRUCache(capacity)` can be shared by threads. It also offers `put_if_absent(key, value)`, which returns the value already stored, or stores `value` and returns it. When several threads call it for one absent key, they must all receive the same value.
5. **Many threads with less waiting:** `StripedLRUCache(capacity, stripes)` splits the keys over independent parts.
6. **Many machines:** `ClusterCache(servers, capacity_per_server)` models named servers in one process. `owner(key)` returns the server that is responsible for a key. `add_server(name)` and `remove_server(name)` change the set, and `sizes()` returns the number of keys on each server.
   - When a server joins, a key keeps its owner or moves to the new server.
   - When a server leaves, only its own keys get a new owner.

**Hiring manager version (from the source):** In one phone screen, the interviewer acted as if they knew nothing about the problem. The candidate had to draw out each requirement. Little code was written, and most of the time went to communication. To practice it, hide the Problem section and say your questions aloud for two minutes.

## Follow-ups

The first five come from the source as titles. The last two were added for this bank.

The source ties the thread question to Microsoft AI (MAI) interviews, and it reports the least frequently used version from one virtual onsite round.

1. Is your solution strictly $O(1)$? What about a library ordered map?
2. How do you make it safe when many threads call it?
3. How does the design change when the least frequently used key must leave?
4. How do you add an expiry time? Compare clean-up on use with a background sweeper.
5. How do you run the cache across several machines?
6. Many threads miss on the same key at once. How do you load the value only once?
7. One key on one server gets most of the traffic. What do you do?

## Assumptions

**Base cache:**

- A missing key returns `-1`. The source does not state the value, and this is the usual form.
- A stored value of `-1` therefore looks the same as a miss.
- An update through `put` counts as a use. The source states this only for `get`.
- A capacity of 0 is allowed, and such a cache stores nothing. A negative or non-integer capacity raises `ValueError`.
- Any integer key works, including 0 and negative keys.
- A `get` that misses changes nothing.
- `items()` returns a copy of the pairs from least to most recent, and it does not count as a use. `delete(key)` returns whether the key was there.

**Expiry:**

- An entry written at time $t$ with lifetime $d$ is live while $\text{now} < t + d$. It is expired at exactly $t + d$.
- A `put` restarts the lifetime of its key. A `get` leaves the expiry time alone.
- A lifetime must be greater than 0, and NaN is refused. Both raise `ValueError`. An infinite lifetime is allowed.
- The clock is a function passed to the constructor, and the default is `time.monotonic`. A reading that goes backward is treated as the latest earlier reading.
- `len` and `items()` cover live entries only, and both remove the expired ones.
- The interval of the background work must be positive and finite.

**LFU:**

- A new key starts with count 1. Each successful `get` and each update adds 1.
- The count is forgotten when the key leaves.
- The removal happens before the new key goes in, so the new key is never its own victim.

**Threads:**

- Key `k` belongs to part `hash(k) % stripes`, and recency is compared only inside a part.
- The one-value promise of `put_if_absent` needs a capacity of at least 1, and the key must not be evicted between the calls. A stored `-1` counts as absent there too, so do not store it.
- The part sizes sum to the capacity, and the first parts take the remainder. The number of stripes must be an integer between 1 and the capacity.

**Machines:**

- The capacity applies to each server, so a new server adds room.
- The owner depends only on the key and the set of server names. The order in which the servers joined does not matter.
- Data does not move when the set changes. A moved key is a miss until it is stored again, and its old copy is deleted.
- Server names are non-empty and different from each other. Adding a used name, removing an unknown name and removing the last server raise `ValueError`.
- The model leaves out network failures, timeouts and copies of the data. The follow-up answers discuss them.
