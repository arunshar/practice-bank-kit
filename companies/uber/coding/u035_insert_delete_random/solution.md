# u035 solution: Insert, delete and get random in O(1)

**Clarifying questions:**

- Are the values distinct, or can the collection hold several copies of one value?
- What should `getRandom` do when the collection is empty?
- Is an average bound enough, or does every single call have to be fast?
- Does the order of the values matter to any caller? The best solution does not keep it.
- Will one thread or many threads use the object?

I write $n$ for the number of stored values.

**Brute force:**

- **List only:** `getRandom` takes $O(1)$, because a list can be read at a random index. `insert` and `remove` must search the list for the value, so they take $O(n)$ comparisons.
- **Hash set only:** `insert` and `remove` take $O(1)$ on average. A Python set has no index, so `getRandom` must first copy it into a list, which takes $O(n)$.

**Optimal approach:** Use both structures together. A list holds the values with no gaps, and a dictionary maps each value to its index in the list.

The key insight is that the order of the list does not matter. A removal leaves a hole in the list, and closing the hole by shifting would take $O(n)$. We can move the last value into the hole and then drop the last slot. Only one value changes its index, so only one dictionary entry needs an update.

1. `insert`: If the value is in the dictionary, return `False`. Otherwise store the current list length as its index and append it to the list.
2. `remove`: If the value is not in the dictionary, return `False`. Otherwise copy the last value into the hole, update the index of that last value, pop the list, and delete the removed value from the dictionary.
3. `getRandom`: Draw an integer from 0 to $n - 1$ and return the value at that index.

Here is `remove(10)` on three values.

| Step | List | Dictionary |
|---|---|---|
| Start | 10, 20, 30 | 10: 0, 20: 1, 30: 2 |
| Copy the last value into the hole | 30, 20, 30 | 10: 0, 20: 1, 30: 0 |
| Pop the list and delete the key | 30, 20 | 20: 1, 30: 0 |

The pick is uniform because the list holds each current value exactly once. Each index has probability $1/n$, so each value does too.

**Why it is optimal:** Every call takes at least a constant number of steps, so no method can beat $O(1)$ in $n$. The memory is also optimal up to a constant factor when each value takes at least one word of its own. The collection must be able to return any of the $n$ values later, so it stores $n$ of them.

**Complexity:**

| Operation | Time | Reason |
|---|---|---|
| `insert` | $O(1)$ expected and amortized | one hash lookup, one hash write and one append |
| `remove` | $O(1)$ expected and amortized | a few hash operations and one pop from the end |
| `getRandom` | $O(1)$ expected | one random integer and one list read |

The space is $O(n)$. "Expected" covers hash collisions and the redraws inside the random integer routine. "Amortized" covers the calls that resize the list or the dictionary. The table treats an integer as fixed in size. Hashing a Python integer with $d$ digits takes $O(d)$.

**Variants:**

1. **Duplicates allowed:** One value now has several indices, so the dictionary maps each value to a list of indices. Each list item also stores its slot, which is its position inside that list of indices. The two sides point at each other.
   - To remove a copy, pop the last index from the index list of that value, so no other slot changes. Then pop the last item and write it into the hole. Its stored slot shows which index entry to update.
   - If the popped item was itself the removed copy, there is no hole to fill.
   - Each copy fills one list position, so a value with $c$ copies has probability $c/n$.
   - A common answer keeps a Python `set` of indices for each value and calls `set.pop()`. That call scans the hash table for a filled slot, and a set does not shrink when items leave. I timed an add followed by a pop on a set that had shrunk from 1,000,000 integers to one. The pair took between 0.3 and 4.4 milliseconds on average in Python 3.14.6, depending on the value that was added. It took about 0.05 microseconds on a set that had never been large. The list of slots avoids this scan.

**Follow-ups:**

1. **Many threads:** Each operation touches two structures, and they must agree. `SharedRandomizedSet` holds one lock for the whole of each call. A lock around each structure alone is not enough, because another thread could see the list updated and the dictionary not yet updated. `getRandom` needs the lock too, since the size can change between the draw and the read. Every call is short, so one lock is a good first version. If measurements show contention, a read-write lock can help when picks are far more common than changes. The random generator must then be safe to share, or each thread needs its own.
2. **Slow calls:** An append that fills the list may copy it, and a growing dictionary is rebuilt. One such call takes $O(n)$, but the average over many calls stays constant. Many colliding keys would also slow the dictionary to $O(n)$ per call. Python does not randomize integer hashes. On a 64-bit build, every multiple of $2^{61} - 1$ has hash 0, so a hostile caller can prepare such keys. If that matters, use a keyed hash or a balanced tree for the index. If one slow resize is not acceptable, use a table that moves a few entries per call.
3. **Return $k$ different values:** Call `rng.sample(items, k)` on the list. It takes $O(k)$ expected time and does not change the list. Calling `getRandom` $k$ times is wrong here, because it can return the same value twice. A `k` larger than $n$ is an error.
4. **Weighted picks:** Keep the weights in a Fenwick tree over the list positions. Draw a number below the total weight and walk down the tree to the matching position. Every operation then takes $O(\log n)$. If all weights lie between $w_{\min} > 0$ and $w_{\max}$, rejection sampling is simpler. Pick a value uniformly and accept it with probability $w / w_{\max}$. The expected number of tries is at most $w_{\max} / w_{\min}$.
5. **Many machines:** Send each value to a shard by its hash, so `insert` and `remove` go to one shard. For a pick, choose shard $i$ with probability $n_i / N$, where $n_i$ is its size and $N$ is the total size. Then pick uniformly inside it. The result is $\frac{n_i}{N} \cdot \frac{1}{n_i} = \frac{1}{N}$, which is uniform. The coordinator needs the shard sizes, and stale sizes make the pick slightly uneven. Choosing every shard with the same probability is wrong unless the sizes are equal.
6. **JavaScript:** Use an array and a `Map`. A plain object turns its keys into strings, so the number `1` and the string `"1"` would collide. Test membership with `map.has(val)`, because index 0 is falsy and `if (map.get(val))` misses the first value. Pick with `arr[Math.floor(Math.random() * arr.length)]`. An empty array then gives `undefined`, so check for that case first. I did not run these JavaScript lines.

**Pitfalls:**

- **Removing the last value:** In this case the hole and the last slot are the same. If you delete the dictionary key first and then write the index of the last value, the removed value comes back into the dictionary. Write first and delete second, or handle this case separately.
- **Forgetting the moved value:** Its dictionary entry must get the new index. The mistake shows up only at a later removal, so test several removals in a row.
- **Searching the list:** `list.remove` and `list.index` take $O(n)$, and so does `random.choice(list(d))`.
- **Using set order as random:** `next(iter(some_set))` returns an arbitrary value, and its choice is not uniform.
- **Empty collection:** Decide the rule before coding. The source's own code calls `random.choice` on the list, which raises `IndexError` when it is empty. This solution raises `ValueError`.
- **Off by one:** `randrange(n)` never returns $n$, but `randint(0, n)` can.
- **Booleans:** `True == 1` in Python, so an unchecked `insert(True)` would block a later `insert(1)`.
- **Security:** `random.Random` is predictable. Pass `random.SystemRandom()` as `rng` if someone could gain by guessing the pick.

**How to say it in the interview:**

1. "I would like to confirm the contract first. The values are distinct, `insert` and `remove` return whether they changed the set, and an average bound is fine. What should a pick from an empty set do?"
2. "A hash map gives fast insert and remove, but it has no random index. An array gives a fast random pick, but finding a value in it is slow. I will keep both, and the map will store the index of each value."
3. "The hard part is remove. Order does not matter, so I move the last value into the hole, update its index and pop the end."
4. Write the code, and say aloud why the deletion from the map comes last.
5. Dry run three cases by hand: remove from the middle, remove the last value, and remove the only value. Many Uber coding rounds reportedly do not run code, so practice this without an editor that executes.
6. "Each call is O(1) on average. For duplicates I would map each value to a list of indices. For threads I would hold one lock per call." Aim to reach this point in about 15 minutes, because reports say that new requirements fill the rest of the round.
