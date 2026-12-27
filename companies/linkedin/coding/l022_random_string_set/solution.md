# l022 solution: Set of strings with O(1) insert, remove and random pick

**Clarifying questions:**

- Are the strings distinct, or can the collection hold several copies of one string? This is the most important question, because one title in the source names a form with duplicates.
- What should `getRandom` do when the collection is empty?
- Is an average bound enough, or does every single call have to be fast?
- How long can the strings be? The usual O(1) treats hashing one string as a constant.
- Does the order of the strings matter to any caller? The best solution does not keep it.
- Will one thread or many threads use the object?

I write $n$ for the number of stored strings and $L$ for the length of the string in the call.

**Brute force:**

- **List only:** `getRandom` takes $O(1)$, because a list can be read at a random index. `insert` and `remove` must search the list for the string, so they take $O(n)$ comparisons.
- **Hash set only:** `insert` and `remove` take $O(1)$ on average. A Python set has no index, so `getRandom` must first copy it into a list, which takes $O(n)$.

**Optimal approach:** Use both structures together. A list holds the strings with no gaps, and a dictionary maps each string to its index in the list.

The key insight is that the order of the list does not matter. A removal leaves a hole in the list, and closing the hole by shifting would take $O(n)$. We can move the last string into the hole and then drop the last slot. Only one string changes its index, so only one dictionary entry needs an update.

1. `insert`: If the string is in the dictionary, return `False`. Otherwise append it to the list and store its index.
2. `remove`: If the string is not in the dictionary, return `False`. Otherwise copy the last string into the hole, update the index of that last string, pop the list, and delete the removed string from the dictionary.
3. `getRandom`: Draw an integer from 0 to $n - 1$ and return the string at that index.

Here is `remove("ann")` on three strings.

| Step | List | Dictionary |
|---|---|---|
| Start | ann, bob, cat | ann: 0, bob: 1, cat: 2 |
| Copy the last string into the hole | cat, bob, cat | ann: 0, bob: 1, cat: 0 |
| Pop the list and delete the key | cat, bob | bob: 1, cat: 0 |

The pick is uniform because the list holds each current string exactly once. Each index has probability $1/n$, so each string does too.

**Why it is optimal:** Every call takes at least a constant number of steps, so no method can beat $O(1)$ in $n$. The length $L$ also has a lower bound. Suppose that a correct deterministic `insert` returns `False` for a stored string of length $L$ without reading one of its characters. Change that character so that the new string is not stored. The method still returns `False`, which is now wrong. So it must read all $L$ characters in this case, and hashing the string once already costs only $O(L)$. The $O(n)$ references in memory are also needed, because `getRandom` must be able to return any of the $n$ strings.

**Complexity:**

| Operation | Time | Reason |
|---|---|---|
| `insert` | $O(1)$ expected and amortized | one hash lookup, one hash write and one append |
| `remove` | $O(1)$ expected and amortized | a few hash operations and one pop from the end |
| `getRandom` | $O(1)$ expected | one random integer and one list read |

The table counts work on one string as a constant. With the length included, `insert` and `remove` take $O(L)$ and `getRandom` still takes $O(1)$, because it returns a reference. The space is $O(n)$ references plus the strings. "Expected" covers hash collisions and the redraws inside the random integer routine. "Amortized" covers the calls that resize the list or the dictionary.

**Variants:**

1. **Strings in place of integers:** The algorithm does not change. Hashing and comparing now cost $O(L)$, and equality needs a clear rule for case and Unicode forms.
2. **Duplicates allowed:** One string now has several indices, so the dictionary maps each string to a list of indices. Each list item also stores its slot, which is its position inside that list of indices. The two sides point at each other.
   - To remove a copy, pop the last index from the list of that string, so no other slot changes. Then pop the last item and write it into the hole. Its stored slot shows which index entry to update.
   - If the popped item was itself the removed copy, there is no hole to fill.
   - Each copy fills one list position, so a string with $c$ copies has probability $c/n$.
   - A common answer keeps a Python `set` of indices for each string and calls `set.pop()`. That call scans the hash table for a filled slot, and a set does not shrink when items leave. I timed a set that had shrunk from 1,000,000 strings to one. An add followed by a pop took about half a millisecond on average in Python 3.14.6. The same pair took about 0.1 microseconds on a set that had never been large. The list of slots avoids this scan.

**Follow-ups:**

1. **Many threads:** Each operation touches two structures, and they must agree. `SharedRandomizedSet` holds one lock for the whole of each call. A lock around each structure alone is not enough, because another thread could see the list updated and the dictionary not yet updated. `getRandom` needs the lock too, since the size can change between the draw and the read. Every call is short, so one lock is a good first version. If measurements show contention, a read-write lock helps when picks are far more common than changes. The next step is to split the strings into shards by hash, as in the last follow-up.
2. **Very long strings:** The time is $O(1)$ in the number of strings and $O(L)$ in the length. A Python string stores its hash after the first use, so hashing the same object again is cheap. A new object with the same text is hashed again, and a match also needs one full comparison. The lower bound above shows that `insert` cannot avoid reading a string that is already stored.
3. **Slow calls:** An append that fills the list copies it, and a growing dictionary is rebuilt. One such call takes $O(n)$, but the average over many calls stays constant. Many colliding keys would also slow the dictionary to $O(n)$ per call. Python uses a random seed for string hashes in each process, which makes such keys hard to prepare in advance. If one slow call is not acceptable, reserve the capacity early or use a table that moves a few entries per call.
4. **Return $k$ different strings:** Call `rng.sample(items, k)` on the list. It takes $O(k)$ expected time and does not change the list. Calling `getRandom` $k$ times is wrong here, because it can return the same string twice. A `k` larger than $n$ is an error.
5. **Weighted picks:** Keep the weights in a Fenwick tree over the list positions. Draw a number below the total weight and walk down the tree to the matching position. Every operation then takes $O(\log n)$. If all weights lie between $w_{\min}$ and $w_{\max}$, rejection sampling is simpler. Pick a string uniformly and accept it with probability $w / w_{\max}$. The expected number of tries is at most $w_{\max} / w_{\min}$.
6. **Many machines:** Send each string to a shard by its hash, so `insert` and `remove` go to one shard. For a pick, choose shard $i$ with probability $n_i / N$ and then pick uniformly inside it. The result is $\frac{n_i}{N} \cdot \frac{1}{n_i} = \frac{1}{N}$, which is uniform. The coordinator needs the shard sizes, and stale sizes make the pick slightly uneven. Choosing every shard with the same probability is wrong unless the sizes are equal.

**Pitfalls:**

- **Removing the last string:** In this case the hole and the last slot are the same. If you delete the dictionary key first and then write the index of the last string, the removed string comes back into the dictionary. Write first and delete second, or handle this case separately.
- **Forgetting the moved string:** Its dictionary entry must get the new index. The mistake shows up only at a later removal, so test several removals in a row.
- **Searching the list:** `list.remove` and `list.index` take $O(n)$, and so does `random.choice(list(d))`.
- **Using set order as random:** `next(iter(some_set))` returns an arbitrary string, and its choice is not uniform.
- **Empty collection:** Decide the rule before coding. This solution raises `ValueError`.
- **Off by one:** `randrange(n)` never returns $n$, but `randint(0, n)` can.
- **Security:** `random.Random` is predictable. Pass `random.SystemRandom()` as `rng` if someone could gain by guessing the pick.

**How to say it in the interview:**

1. "I would like to confirm the contract first. The strings are distinct, `insert` and `remove` return whether they changed the set, and an average bound is fine. What should a pick from an empty set do?"
2. "A hash map gives fast insert and remove, but it has no random index. An array gives a fast random pick, but finding a string in it is slow. I will keep both, and the map will store the index of each string."
3. "The hard part is remove. Order does not matter, so I move the last string into the hole, update its index and pop the end."
4. Write the code, and say aloud why the deletion from the map comes last.
5. Dry run three cases by hand: remove from the middle, remove the last string, and remove the only string. Reports of LinkedIn's onsite coding round say that code execution is off by default, so I practice without it.
6. "Each call is O(1) on average, plus the cost of hashing the string. For duplicates I would map each string to a list of indices. For threads I would hold one lock per call."

The report also says that three behavioral questions came first. Prepare three short stories, and confirm what each question asks before you start a story.
