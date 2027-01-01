# a200: Set whose elements expire, and how to test it

**Clarifying questions:**

- Is the element present or absent exactly at $t + ttl$? The source says it is absent.
- Does a second `ADD` replace the expiry, even with a sooner one? The source says that it overwrites the expiry.
- Are timestamps non-decreasing? The source says yes, and this allows old entries to be deleted.
- Must expired elements be freed from memory, or only reported as absent?
- Can `ttl` be zero or negative? Will several threads share the object?

**Brute force:** Keep a list of every command. To answer `CONTAINS x t`, scan backwards for the last `ADD` or `REMOVE` of `x`. An `ADD` gives the answer $t < \text{expiry}$. One query costs $O(q)$, so the whole run costs $O(q^2)$ time and $O(q)$ space. With $q = 10^5$, that can reach billions of steps.

**Optimal approach:**

1. Keep a dictionary from each element to its expiry time. This alone answers the judged problem, because `CONTAINS` checks whether the stored expiry is greater than $t$.
2. To free memory, also keep a min-heap of `(expiry, element)` pairs. The pair that expires first is on top.
3. Before each command, pop every pair with $\text{expiry} \le t$. Delete the element only if the dictionary still holds that same expiry.
4. A heap cannot cheaply delete a pair from its middle. An overwrite or a remove therefore leaves a stale pair behind, and step 3 ignores it.
5. When the heap holds more than $2n + 8$ pairs, rebuild it from the dictionary. Here $n$ is the number of live elements.

The key insight is that the dictionary holds the truth. The heap only says which element to check next, so it is allowed to hold old information.

**Why it is optimal:** Every command must be read, so any solution needs $\Omega(q)$ time. The dictionary-only version reaches $O(q)$ expected time, but it never frees an element that nobody asks about again. The heap adds a logarithmic cost to get that cleanup. I do not claim that the logarithm is necessary. Fixed or small lifetimes allow other structures, such as a queue or a timing wheel.

**Complexity:**

- `add`, `contains`, `remove` and `size` cost amortized $O(\log q)$ time. Each pair is pushed once and leaves the heap once.
- A rebuild costs time linear in the heap size. It happens only when more than half of the pairs are stale, so the stale pairs that it discards pay for it. A second copy of a current pair also counts as stale here.
- The number of stored entries is $O(n + 1)$, where $n$ is the number of live elements, because the heap never exceeds $2n + 8$ pairs after a call. The bytes in use can be higher in CPython. Deleting keys does not shrink a dictionary's table, so the table can stay at its largest size until later inserts make Python rebuild it. Copying the live entries into a new dictionary after a large expiry releases that space sooner.
- The whole run costs $O(q \log q)$ time.

**Variants:**

- **Injected clock:** `ExpiringSet` takes a function that returns the time. Production code can pass `time.monotonic_ns`, so lifetimes are then in nanoseconds. A monotonic clock does not jump backwards when the wall clock is corrected.
- **LeetCode 981:** Keep, for each key, a list of timestamps and a list of values. The timestamps arrive in increasing order, so the lists stay sorted. `get` runs a binary search with `bisect_right` in $O(\log m)$ time for $m$ entries of that key. Nothing expires in this problem, so no heap is needed.

**Follow-ups:**

1. **Testing without the real clock:** The class should never read the system time itself. It either takes `t` as an argument or takes a clock function in its constructor. A test passes a fake clock, which is a small object that returns a number the test sets. The test then moves time forward instantly and checks exact boundaries. I would not use `sleep`, because it makes tests slow and unreliable.
   - **Boundaries:** Check the element at $t$, at $t + ttl - 1$ and at $t + ttl$.
   - **Overwrite:** Check a longer and a shorter second `ADD`. The old expiry must have no effect.
   - **Remove:** Check a missing element, an expired element, and add, remove, add.
   - **Edge values:** Check `ttl = 0`, equal timestamps, large times and invalid input.
   - **Memory:** Add many elements, move past their expiry, and check the stored count.
   - **Randomized:** Compare against the brute force with a fixed seed.
2. **Elements that nobody asks about:** The heap removes them on the next call that carries a time. If no calls arrive, they stay until one does. A background thread can sweep on a timer when that matters.
3. **Repeated adds:** Each add pushes a pair, so without cleanup the heap grows with the number of adds. The rebuild rule keeps it within $2n + 8$ pairs.
4. **Count of live elements:** After popping everything expired, the dictionary holds only live elements. `size` returns its length.
5. **Out-of-order timestamps:** A later command may then ask about an earlier time, so deleting expired data is no longer safe. I would ask what such a query means. One answer is to keep the history of each element in time order and binary search it. Inserting late events into the middle then needs a sorted structure.
6. **Threads:** Every method that takes a time can delete entries, including `contains`, so a shared read lock is not enough. One mutex around each method is the simple correct choice. With `ExpiringSet`, the lock must also cover the clock read, or a slower thread can arrive with an older time. For more throughput, split the elements by hash into shards, each with its own lock, dictionary and heap. A global `size` then has to visit every shard.
7. **Several machines:** Partition elements by hash and replicate each partition. A store such as Redis already offers per-key expiry. Clocks differ between machines, so the node that owns a key should assign its expiry time.

**Pitfalls:**

- Using `>` where `>=` is needed at the expiry boundary.
- Deleting an element when its old, stale heap pair comes due.
- Letting stale pairs grow without limit.
- Checking the arguments after the current time has already moved, so a rejected call still changes state.
- Testing with `sleep` and the real clock.

**How to say it in the interview:**

1. "An element is present for times in $[t, t + ttl)$, and a new add replaces the expiry. Is that right?"
2. "A dictionary from element to expiry answers every query. Expired entries would stay in memory, though."
3. "I will add a min-heap ordered by expiry, and pop what is due before each command."
4. "Overwrites leave stale pairs, so I compare each popped pair with the dictionary. I rebuild when stale pairs dominate."
5. "Each command is amortized $O(\log q)$, and the number of stored entries is proportional to the live elements, plus a small constant."
6. "To test it, I control the time from the test. I check the exact boundary, overwrites, removes, and a randomized comparison with a simple model."
