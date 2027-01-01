# p118: Cache whose entries each expire after their own lifetime, with an exact live count

**Kind:** coding | **Topic:** arrays, hashing and prefix sums | **Roles:** SWE | **Level:** not stated | **Round:** phone screen and onsite system design (as tagged) | **Difficulty:** not stated | **Reported:** Jan 2026 | **Frequency:** single report | **Mentions:** 1

**Source:** a reported Apple interview (Jan 2026). The source files it under system design, but it asks for a class with exact rules, so the bank treats it as coding. The page shows no variant and no follow-up.

## Problem

Write a class `TTLCache` that maps string keys to integers. Each entry lives for a limited time. TTL means time to live, and every `put` chooses its own. The caller passes the current time into every method.

| Method | Behavior |
|---|---|
| `TTLCache()` | Creates an empty cache. |
| `put(current_time, key, value, ttl)` | Stores the value. The entry expires at `current_time + ttl`. If the key already exists, both its value and its expiry time are replaced. |
| `get(current_time, key)` | Returns the value if the key is present and has not expired. Otherwise it returns -1. |
| `size(current_time)` | Returns the exact number of entries that are alive at this time. |

The source spells the first argument `currentTime`.

**Expiry rule:** The moment of expiry no longer belongs to the life of an entry. So an entry is alive while `t < expiry`, and it is gone at `t == expiry`. The source stresses that the interviewer will test this edge.

**Cost rules from the source:**

- `put` and `get` should take $O(1)$ time on average.
- `get` must never return an expired value. It may remove the expired entry at once or leave it for `size`.
- `size` must be exact, so the expired entries must be gone before it answers.

## Examples

All four examples come from the source.

**Example 1:** The entry expires at 6, so it is gone at 7.

```
ops:    ["TTLCache","put","get","get"]
args:   [[],[1,"a",100,5],[2,"a"],[7,"a"]]
output: [null,null,100,-1]
```

**Example 2:** At time 3, `a` expires at 4 and `b` expires at 12, so both are alive. The `put` at 5 gives `a` the value 30 and the expiry 10. Both are still alive at 7.

```
ops:    ["TTLCache","put","put","size","put","get","size"]
args:   [[],[1,"a",10,3],[2,"b",20,10],[3],[5,"a",30,5],[6,"a"],[7]]
output: [null,null,null,2,null,30,2]
```

**Example 3:** `a` expires at 3 and `b` expires at 6. Only `b` is alive at 4, and nothing is alive at 10.

```
ops:    ["TTLCache","put","put","size","get","size"]
args:   [[],[1,"a",100,2],[1,"b",200,5],[4],[4,"a"],[10]]
output: [null,null,null,1,-1,0]
```

**Example 4:** The second `put` happens at 4, before the first entry expires at 5. It moves the expiry to 7, so the key is gone at exactly 7.

```
ops:    ["TTLCache","put","get","put","get","get"]
args:   [[],[1,"k",7,4],[4,"k"],[4,"k",9,3],[5,"k"],[7,"k"]]
output: [null,null,7,null,9,-1]
```

## Constraints

These come from the source.

- There are at most $10^5$ calls in total.
- `0 <= current_time <= 10^9`, and the time never decreases from one call to the next.
- A key has 1 to 20 characters, which are lowercase letters and digits.
- `0 <= value <= 10^9`.
- `1 <= ttl <= 10^6`.

## Variants

The source shows none. Both of these are my own practice extensions.

1. **Limited capacity:** Write `BoundedTTLCache(capacity)` with the same three methods. It never holds more than `capacity` live entries. When a `put` of a new key finds no room, expired entries leave first. If all stored entries are alive, the least recently used one leaves. A `put` and a successful `get` each count as a use.
   - Example: the capacity is 2. After `put(0,"a",1,100)` and `put(0,"b",2,5)`, the call `put(5,"c",3,100)` removes `b`, because `b` has expired. After `get(5,"a")`, the call `put(6,"d",4,100)` removes `c`.
2. **Many threads and a real clock:** Write `SharedTTLCache(clock)` with `put(key, value, ttl)`, `get(key)` and `size()`. The cache reads the time itself by calling `clock()`. Many threads may call it at once, and the result must match some one-at-a-time order of the calls.

## Follow-ups

The source shows none. These are my own practice questions.

1. Every entry now has the same ttl. What becomes simpler?
2. Nobody calls `size`, and most keys are never read again. What happens to memory?
3. A successful `get` should now extend the life of the entry. What changes?
4. How do you make the cache faster under many threads?
5. The round turns into system design. How do you run this cache on many servers?
6. Many popular keys expire at the same moment. What goes wrong, and how do you prevent it?
7. What breaks if the clock can go backwards?

## Assumptions

- **Time order:** A time lower than that of an earlier accepted call raises `ValueError`. Equal times are fine. The order applies across all three methods.
- **Reading:** A `get` does not extend a life.
- **Replacing:** A new `put` can also shorten a life, because the new expiry replaces the old one.
- **Bad input:** A negative time, a negative value, a `ttl` below 1, or any number that is not an integer raises `ValueError`. Booleans are not accepted. A key that is not a nonempty string also raises it.
- **Rejected calls:** A call that raises changes nothing, so its time does not count.
- **Limits that the code does not check:** It accepts larger times, values and ttls, longer keys, other characters in keys, and more than $10^5$ calls.
- **Meaning of -1:** A stored value is never negative, so -1 always means that there is no live entry.
- **Capacity:** It is an integer of at least 1, and anything else raises `ValueError`. Replacing the value of a stored key never removes another key.
- **Clock in variant 2:** `clock()` returns an integer of at least 0 that never decreases. Without an argument the unit is one millisecond, and `ttl` uses the same unit.
