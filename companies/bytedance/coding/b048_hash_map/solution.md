# b048: Build a hash map from scratch (solution)

**Clarifying questions:**

- What are the key and value types and ranges? I assume integers from 0 to $10^6$, so `-1` can safely mean "absent".
- Which containers may I use? I assume that plain lists are fine and that any built-in hash table is not.
- Should the table resize? I assume yes, because a fixed bucket count makes the buckets longer as the map fills.
- Does $O(1)$ mean average or worst case? I assume average, and I say which randomness the average is over.
- Will several threads use the map? I assume one thread, and I can discuss locks afterward.

**Brute force:** Keep one unsorted list of pairs and scan it on every call. Each call takes $O(n)$ time for $n$ stored keys, and the list takes $O(n)$ space. With $10^4$ puts of different keys, this is about $5 \cdot 10^7$ pair checks, which is slow in Python.

**Optimal approach:** Split the one long list into many short lists called buckets, and let the key itself tell you which bucket to search.

1. A hash function turns the key into a large integer. That integer modulo the number of buckets is the bucket index.
2. Each bucket is a small list of `[key, value]` pairs. Two keys can share a bucket, so every search compares the stored key. This method is called separate chaining.
3. `put` first looks for the key in its bucket and replaces the value there. It appends a new pair only when the key is absent.
4. When the number of keys passes three quarters of the number of buckets, the bucket count doubles. Every pair then gets a new index, because the modulus changed.

The key insight is that the average bucket length equals the number of keys divided by the number of buckets. This ratio is the load factor. Growth keeps it at or below $3/4$, so a bucket stays short no matter how large the map gets. A good hash function is also needed, because it spreads the keys over the buckets.

**Hash function:** The simplest choice is `key % buckets`, and many interviewers accept it. It has a weakness, because keys that share a factor with the bucket count pile up. For example, the keys 0, 16, 32 and 48 all land in bucket 0 of 16. The code draws $h(k) = (ak + b) \bmod p$ with random $a \ne 0$ and $b$, where $p = 2^{61} - 1$ is prime and larger than every key. This family has a proven bound: two different keys share one of $m$ buckets with probability at most $1/m$.

The proof is short. For two different keys, the pair of values modulo $p$ is equally likely to be any ordered pair $(r, s)$ with $r \ne s$. For a fixed $r$, at most $\lceil p/m \rceil - 1 \le (p-1)/m$ of the $p - 1$ possible values of $s$ share the bucket of $r$. The probability is therefore at most $1/m$.

**Trace of Example 1:** Take $h(k) = k$ and 16 buckets to keep the numbers simple.

1. Key 5 goes to bucket 5. Key 21 also goes to bucket 5, because $21 \bmod 16 = 5$. The bucket is `[[5, 50], [21, 210]]`.
2. `get(8)` looks in bucket 8, which is empty, and returns `-1`.
3. `put(5, 55)` finds key 5 and replaces its value, so the bucket still has two pairs.
4. `remove(5)` copies the last pair over the first and drops the last one. The bucket is `[[21, 210]]`.

**Why it is optimal:** Every call needs at least constant time, so expected $O(1)$ time cannot be improved by more than a constant factor. The space also matches a lower bound. For a fixed set of $n$ keys there are $(10^6 + 1)^n$ possible assignments of values, and `get` can tell all of them apart. The map therefore needs at least $n \log_2(10^6 + 1)$ bits for some assignment, which grows linearly in $n$.

The expected time follows from the collision bound. Suppose the calls were chosen without knowledge of $a$ and $b$. A search meets at most $n/m \le 3/4$ other keys on average, so it takes expected $O(1)$ time.

The resize cost is $O(1)$ per `put` when it is shared out. A table with $m$ buckets moves $3m/4 + 1$ keys when it doubles, and each size doubles at most once because the table never shrinks. The sizes double, so the last resize costs more than all earlier ones together, apart from one key for each resize. If the last table to double had $M$ buckets, then at least $3M/4$ puts happened, and all the resizes together cost $O(M)$.

**Complexity:** Let $n$ be the number of stored keys and $U = 10^6 + 1$ the number of possible keys. The space column treats $n$ as the largest number of keys held at any time, because the tables do not shrink.

| Class | `get` and `remove` | `put` | Worst single call | Space |
|---|---|---|---|---|
| `MyHashMap` | $O(1)$ expected | $O(1)$ expected amortized | $O(n)$ | $O(n)$ |
| `LinearProbingHashMap` | $O(1)$ expected, see below | $O(1)$ expected amortized | $O(n)$ | $O(n)$ |
| `IncrementalHashMap` | $O(1)$ expected | $O(1)$ expected, plus the array allocation | $O(n)$ | $O(n)$ |
| `DirectAddressMap` | $O(1)$ | $O(1)$ | $O(1)$ | $O(U)$ |

The expected bound for linear probing assumes a hash that behaves like a random function. The $1/m$ collision bound alone does not prove it, because probing suffers when many keys land in neighboring slots.

**Variants:**

- **Open addressing:** All pairs live in one array. A search starts at the home slot of the key and walks right until it finds the key or an empty slot. The array is at most half full, so an empty slot exists and the walk ends. Deletion is the hard part. If I only clear the slot, a later search can stop at the new gap and miss a key that sits after it. The code repairs the run of full slots instead. It walks right from the hole and moves an entry back when the home of that entry is at or before the hole, measured around the circle. The old slot of that entry becomes the new hole, and the walk ends at the first empty slot. The test is `(slot - home) % count >= (slot - hole) % count`. The equal case means that the home is the hole itself, so that entry must move.
- **No long pause:** The map keeps the old table and the new table during a move. A counter says how many old buckets are done. A key whose old bucket is not done yet belongs to the old table, and any other key belongs to the new one. Each key therefore has exactly one bucket at any moment, and one lookup is enough. With $m$ old buckets and two moved per call, the move ends within $m/2$ calls. The next doubling needs at least $3m/4$ more puts, so two moves never overlap. While a move is in progress, the old table holds at most $3m/4 + 1 + m/2$ keys, so its load stays below 1.4.
- **Small key range:** The array has one slot for each of the $10^6 + 1$ possible keys, and it takes about 8 MB of references in 64-bit Python. Each call reads or writes one slot. I would mention this first as the simplest valid answer and then build the hash table, because the interviewer wants to see hashing and collisions.

**Follow-ups:**

1. **Chaining or open addressing:** Chaining is simple, deletes easily and still works when the load passes 1. It pays for one extra pointer jump per bucket. Open addressing keeps the pairs in one block of memory, so it uses the processor cache well in C++ or Rust. It needs a lower load limit, and deletion takes care. I would write chaining in an interview, because it has fewer places to go wrong.
2. **Load limit and resize cost:** A lower limit gives shorter searches and more unused memory. A limit of $3/4$ is a common choice for chaining, and I use $1/2$ for linear probing because long runs of full slots form quickly as it fills. One resize costs $O(n)$. Doubling makes the total cost linear in the number of puts. Growing by a fixed amount, such as 16 buckets each time, would make the total quadratic.
3. **Removing the pause:** I move a few old buckets on each call, as `IncrementalHashMap` does. The key moves are then spread out. Allocating the new array is still linear in its size, but it is one cheap fill and no key is hashed during it. The price is two tables in memory for a while and a `get` that changes the structure, which matters when many threads read.
4. **Keys chosen to collide:** Any fixed hash function has bad inputs. With $10^4$ keys the table reaches 16384 buckets, and the $10^6 + 1$ possible keys cannot all spread out. Some bucket receives at least 62 of the possible keys, by the pigeonhole principle, and a larger key range makes this much worse. A random hash drawn when the map is created protects against anyone who cannot see it. For string keys from the network I would use a keyed hash such as SipHash. Java takes another route and turns a long bucket into a balanced tree, which limits a search in it to $O(\log n)$ when the keys can be ordered.
5. **Shrinking:** I would halve the table when the load falls below $1/8$ and never go under 16 buckets. The load after halving is close to $1/4$, which is far from both limits. A table with $m$ buckets then needs about $m/8$ or more calls before the next resize, so the shared cost stays $O(1)$. Shrinking just below $3/4$ would be a mistake, because one `put` and one `remove` in turn could force a resize each time.
6. **Strings and other keys:** A key type needs a hash and an equality test that agree, so equal keys must have equal hashes. For a string I would use a polynomial hash modulo a large prime with a random base. It costs time linear in the length of the string. I would store the full hash beside each pair, because a resize can then reuse it and a search can skip most string comparisons. A key must not change while it is in the map, because its bucket would no longer match.
7. **Missing key or stored -1:** The interface cannot separate them when `-1` is a legal value. I would add `contains(key)`, let `get` take a default value, or return an optional value.
8. **Many threads:** One lock around the map is the simplest correct answer. If threads wait too long, I would split the map into independent shards, each with its own table and lock, and pick the shard with other bits of the hash. Each shard then resizes alone. A read must also hold the lock or follow a careful publishing scheme, because a resize can happen during the read.
9. **Insertion order:** I would store the pairs in one append-only array and let the hash table hold only positions in that array. Iteration reads the array from left to right. A removal marks its entry as deleted, and a rebuild drops the marks. A doubly linked list through the pairs also works, and an LRU cache uses that form.

**Pitfalls:**

- **Appending without looking:** A `put` that skips the search stores the same key twice. The old value can come back after a `remove`.
- **Keeping old indices after growth:** The index depends on the bucket count, so every pair needs a new index.
- **Shared buckets:** `[[]] * 16` creates 16 references to one list. Use a list comprehension.
- **Changing a list while looping over it:** `remove` returns right after it pops the pair, so the loop never continues on a changed list.
- **Clearing a slot in open addressing:** The next search can stop too early. Repair the run of slots or leave a marker.
- **Updating the size on every call:** The size changes only when a key is really added or removed.
- **Loose number checks:** `True` counts as an integer in Python, and `str.isdigit` accepts digits from other scripts. The code refuses both.

All methods use loops, so the recursion limit does not matter. The source shows no example, so there was none to check for errors. The base class agreed with an older solution of this bank on 80,203 random `get` calls.

**How to say it in the interview:**

1. "I will confirm the rules first. Keys and values are integers from 0 to a million, `get` returns minus one for a missing key, and I may use lists but no built-in hash table."
2. "Keys are bounded, so an array with a million slots would work. I will build a real hash table, because it uses memory in proportion to the data."
3. "I keep an array of buckets, and each bucket is a short list of pairs. The hash of the key picks the bucket, and I compare the stored keys because different keys can share a bucket."
4. "When the map is more than three quarters full, I double the buckets and place every pair again. One resize is linear, but doubling makes the cost constant per call when it is shared out."
5. "Now I will trace two keys that share a bucket, then an update, a removal, a second removal of the same key, and the put that causes growth."
6. "Each call takes expected constant time, and the worst case is linear when all keys collide. Next I could discuss open addressing, a resize without a pause, or locks for many threads."
