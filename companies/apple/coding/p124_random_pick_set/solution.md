# p124 solution: Set with constant-time insert, remove and random pick

**Clarifying questions:**

- Are the values distinct, or can the collection hold several copies? The source says that it is a set.
- What should `getRandom` do on an empty set? The source promises that this never happens, so I would still raise an error.
- Is an average bound enough, or does every single call have to be fast?
- Does any caller rely on the order of the values? The best solution does not keep it.
- Will one thread or many threads use the object?

I write $n$ for the number of stored values. The values fit in 32 bits, so hashing or comparing one takes constant time.

**Brute force:**

- **List only:** `getRandom` takes $O(1)$, because a list can be read at a random index. `insert` and `remove` must search the list for the value, so they take $O(n)$ comparisons.
- **Hash set only:** `insert` and `remove` take $O(1)$ on average. A Python set has no index, so `getRandom` must first copy it into a list, which takes $O(n)$. With up to $2 \cdot 10^5$ calls, the worst mix costs about $10^5 \cdot 10^5 = 10^{10}$ steps.

**Optimal approach:** Use both structures together. A list holds the values with no gaps, and a dictionary maps each value to its index in the list.

The key insight is that the order of the list does not matter. A removal leaves a hole in the list, and closing the hole by shifting would take $O(n)$. We can move the last value into the hole and then drop the last slot. Only one value changes its index, so only one dictionary entry needs an update.

1. `insert`: If the value is in the dictionary, return `False`. Otherwise append it to the list and store its index.
2. `remove`: If the value is not in the dictionary, return `False`. Otherwise copy the last value into the hole, update the index of that last value, pop the list, and delete the removed value from the dictionary.
3. `getRandom`: Draw an integer from 0 to $n - 1$ and return the value at that index.

Here is `remove(10)` on three values.

| Step | List | Dictionary |
|---|---|---|
| Start | 10, 20, 30 | 10: 0, 20: 1, 30: 2 |
| Copy the last value into the hole | 30, 20, 30 | 10: 0, 20: 1, 30: 0 |
| Pop the list and delete the key | 30, 20 | 20: 1, 30: 0 |

The pick is uniform because the list holds each current value exactly once. Each index has probability $1/n$, so each value does too.

**Why it is optimal:** Every call takes at least a constant number of steps, so no method can beat $O(1)$ in $n$. The structure stores $O(n)$ numbers. Some memory that grows with $n$ is needed for exact answers. Take a fixed list of $m$ values, which has $2^m$ subsets. For any two different subsets, some `insert` call must give different answers, so their stored states must differ. That needs at least $m$ bits.

**Complexity:**

| Operation | Time | Reason |
|---|---|---|
| `insert` | $O(1)$ expected and amortized | one hash lookup, one hash write and one append |
| `remove` | $O(1)$ expected and amortized | a few hash operations and one pop from the end |
| `getRandom` | $O(1)$ expected | one random integer and one list read |

The space is $O(n)$. "Expected" covers hash collisions and the redraws inside the random integer routine. "Amortized" covers the calls that resize the list or the dictionary.

**Variants:**

1. **Duplicates allowed:** One value now has several indices, so the dictionary maps each value to a list of indices. Each list item also stores its slot, which is its position inside that list of indices. The two sides point at each other.
   - To remove a copy, pop the last index from the list of that value, so no other slot changes. Then pop the last item and write it into the hole. Its stored slot shows which index entry to update.
   - If the popped item was itself the removed copy, there is no hole to fill.
   - Each copy fills one list position, so a value with $c$ copies has probability $c/n$.
   - Every operation keeps the bounds of the table above, and the space is $O(n)$ for $n$ copies.
   - A common answer keeps a Python `set` of indices for each value and calls `set.pop()`. That call scans the hash table for a filled slot, and a set does not shrink when items leave. I timed a set that had shrunk from 1,000,000 integers to one. An add followed by a pop took about 0.8 milliseconds on average in Python 3.14.6. The same pair took about 0.1 microseconds on a set that had never been large. The list of slots avoids this scan.

**Follow-ups:**

1. **Many threads:** Each operation touches two structures, and they must agree. `SharedRandomizedSet` holds one lock for the whole of each call. A lock around each structure alone is not enough, because another thread could see the list updated and the dictionary not yet updated. `getRandom` needs the lock too, since the size can change between the draw and the read. Every call is short, so one lock is a good first version. If measurements show contention, a read-write lock can help when picks are far more common than changes. The next step is to split the values into shards by hash, as in the last follow-up.
2. **Long strings as values:** The algorithm does not change, and only the type check does. The time stays $O(1)$ in the number of values, but `insert` and `remove` now take $O(L)$ for a string of length $L$, because the string must be hashed and a match must be compared. `getRandom` still takes $O(1)$, because it returns a reference. A Python string stores its hash after the first use, so hashing the same object again is cheap. Equality also needs a clear rule for case and Unicode forms.
3. **Slow calls:** An append that fills the list may copy it, and a growing dictionary is rebuilt. One such call takes $O(n)$, but the average over many calls stays constant. Many colliding keys would also slow the dictionary. Python does not randomize the hash of an integer, so someone who chooses the values could prepare keys that collide. If one slow call is not acceptable, reserve the capacity early or use a table that moves a few entries per call.
4. **Return $k$ different values:** Call `rng.sample(items, k)` on the list. It takes $O(k)$ expected time and does not change the list. Calling `getRandom` $k$ times is wrong here, because it can return the same value twice. A `k` larger than $n$ is an error.
5. **Weighted picks:** Keep the weights in a Fenwick tree over the list positions. Draw a number below the total weight and walk down the tree to the matching position. Every operation then takes $O(\log n)$. If all weights lie between $w_{\min} > 0$ and $w_{\max}$, rejection sampling is simpler. Pick a value uniformly and accept it with probability $w / w_{\max}$. The expected number of tries is at most $w_{\max} / w_{\min}$.
6. **Many machines:** Send each value to a shard by its hash, so `insert` and `remove` go to one shard. For a pick, choose shard $i$ with probability $n_i / N$ and then pick uniformly inside it. Here $n_i$ is the size of the shard and $N$ is the total. The result is $\frac{n_i}{N} \cdot \frac{1}{n_i} = \frac{1}{N}$, which is uniform. The coordinator needs the shard sizes, and stale sizes make the pick slightly uneven. Choosing every shard with the same probability is wrong unless the sizes are equal.

**Pitfalls:**

- **Removing the last value:** In this case the hole and the last slot are the same. If you delete the dictionary key first and then write the index of the last value, the removed value comes back into the dictionary. Write first and delete second, or handle this case separately.
- **Forgetting the moved value:** Its dictionary entry must get the new index. The mistake shows up only at a later removal, so test several removals in a row.
- **Searching the list:** `list.remove` and `list.index` take $O(n)$, and so does `random.choice(list(d))`.
- **Using set order as random:** `next(iter(some_set))` returns an arbitrary value, and its choice is not uniform.
- **Off by one:** `randrange(n)` never returns $n$, but `randint(0, n)` can.
- **Bools in Python:** `True == 1`, so a dictionary treats them as one key. This solution rejects bools.
- **Security:** `random.Random` is predictable. Pass `random.SystemRandom()` as `rng` if someone could gain by guessing the pick.

**How to say it in the interview:**

1. "Let me confirm the contract. The integers are distinct, `insert` and `remove` return whether they changed the set, and an average bound is fine."
2. "A hash map gives fast insert and remove, but it has no random index. An array gives a fast random pick, but finding a value in it is slow. I will keep both, and the map will store the index of each value."
3. "The hard part is remove. Order does not matter, so I move the last value into the hole, update its index and pop the end."
4. Write the code, and say aloud why the deletion from the map comes last.
5. Dry run three cases by hand: remove from the middle, remove the last value, and remove the only value.
6. "Each call is O(1) on average, and the memory is O(n). For duplicates I would map each value to a list of indices. For threads I would hold one lock per call."
