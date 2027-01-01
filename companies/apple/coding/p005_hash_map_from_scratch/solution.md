# p005: solution

**Clarifying questions:**

- Are keys generic, or are they fixed integers? Generic keys need a hash function and an equality check that agree with each other.
- How many entries do you expect? A known size lets me choose the first capacity and skip most growth.
- May keys or values be null? If values may be null, `contains_key` cannot rely on `get`.
- Is one thread enough? I assume so and discuss locks later.
- Do you need iteration in insertion order? If so, this is a different design.
- Does the limit matter for average cost or for the slowest single call? The answer decides how I grow the table.

**Brute force:** Keep an unsorted list of pairs and scan it on each call. With $n$ keys, each call takes $O(n)$ time, and the space is $O(n)$. The tests use this version as the reference.

**Optimal approach:** Keep an array of buckets. The hash of a key picks one bucket, so a call looks at a few entries and skips all the others. The code has four parts:

1. **Hash and mix:** `hash(key)` gives an integer. `bucket_index` folds the high bits into the low bits and then keeps the low bits with a mask.
2. **Buckets:** Each bucket is a linked chain of nodes. A node stores the key, the value, the full hash and the next node. This design is called separate chaining.
3. **Search:** Walk the chain, compare the stored hash first, and then compare the keys. Two different keys can share a hash, so the key comparison is required.
4. **Growth:** When the size passes 0.75 of the capacity, double the table and move every node to its new bucket.

The key insight is the limit on the load. If the hash spreads keys evenly, the average chain length is at most 0.75, however many keys there are. The stored hash also means that growth never calls the key's hash function again.

**Why it is optimal:** Each call does at least constant work, so expected $O(1)$ time can only improve by a constant factor. The map must store all $n$ pairs, so $O(n)$ space is also tight. The $O(n)$ worst case has a reason too. Suppose that all keys share one hash and support only equality checks. A search for an absent key must then compare against each stored key, because a skipped key could have been the match.

**Complexity:** Let $n$ be the number of keys and $C$ the capacity. Averages assume that the hash spreads keys evenly.

| Class | Average call | Slowest single `put` with a good hash | Worst case with bad hashes | Space |
|---|---|---|---|---|
| `MyHashMap` | $O(1)$, amortized for `put` | $O(n)$ during growth | $O(n)$ | $O(n + C)$ |
| `SteadyHashMap` | $O(1)$, amortized for `put` because of the allocation | expected $O(1)$ entry work, plus one array allocation of size $2C$ | $O(n)$ | $O(n + C)$, with two tables during a move |
| `FlatHashMap` | $O(1)$, amortized for `put` | $O(C)$ during a rebuild | $O(C)$, because a search also passes tombstones | $O(C)$ |

The amortized cost of growth is constant because the capacities double. The moves from all growths form a geometric series, and its sum is proportional to the last term.

**Variants:**

- **Bounded delay, `SteadyHashMap`:** Keep the old table and the new table together during growth. New keys go only into the new table. Each `put` or `remove` first runs four small steps. One step moves one entry, or it skips one empty old bucket. A lookup checks the new table and then the old one. The old table is dropped when the last bucket is empty.
- **The move ends in time:** Suppose that growth starts at capacity $C \ge 4$. The old table holds $0.75C + 1$ entries and $C$ buckets, so the move needs at most $1.75C + 1$ steps. The next growth needs at least $0.75C$ more puts, and they supply $3C$ steps. Since $3C \ge 1.75C + 1$ here, the move is over by then. For $C = 1$ the move needs 2 steps and has at least 4. For $C = 2$ it needs 4 steps and has at least 8. Removes only help, because they add steps and lower the size. So there are never more than two tables.
- **A small limit is necessary:** Any design that must empty the old table before the next growth has about $0.75C$ puts in which to move $0.75C + 1$ entries. If no other calls arrive, some put must move at least two entries.
- **One entry at a time:** The code moves single entries and not whole buckets. A bucket can hold a long chain when hashes are bad, and moving it whole would break the limit.
- **Second collision design, `FlatHashMap`:** This is open addressing with linear probing. All entries sit in flat arrays. On a collision, the search steps to the next slot and wraps at the end. A lookup stops when it finds the key or reaches an empty slot. A removed entry leaves a marker called a tombstone, because an empty slot would cut off entries stored after it. An insert may reuse the first tombstone, but only after the search has proved that the key is absent.
- **Tombstone count:** The source notes that its own sample code watches only the live size. Repeated puts and removes can then fill every slot with live entries and tombstones, and a search never meets an empty slot. My code counts live entries plus tombstones and rebuilds before the count passes half the table. The rebuild keeps the same capacity when the live entries, with the new one counted, fill at most a quarter of it, and otherwise it doubles. Both choices leave at least a quarter of the old capacity free under the limit, apart from rounding, so rebuilds stay amortized $O(1)$.
- **Fixed integer map, `MyIntMap`:** It wraps the base map and checks the range. Because the keys are bounded by 1,000,000, a plain array with 1,000,001 cells also works. That array has a true $O(1)$ worst case, but it uses the full memory for even one key. I would mention it and ask which one the interviewer wants.
- **Spoken version:** Use the talk track below, and spend most of the time on growth.

**Follow-ups:** Item 2 also belongs to question 1, item 3 answers question 2, and item 4 answers question 3. The optimal approach and the complexity table above answer question 4. The other items match their question numbers.

2. **What still spikes:** The new array must be allocated and cleared, and the old array must be freed. That work still grows with $C$, although it is far cheaper per slot than moving entries. A stricter design builds the table from fixed-size segments and allocates each one on first use. Linear hashing goes further and splits one bucket at a time, so it never needs a second full table. Its directory of segments still grows, but it is much smaller than the table.
3. **Resize while the service runs:** Both tables serve traffic during the move, so no call waits for the whole job. Reads check both tables, writes of new keys go to the new table, and removes check both. In my version reads do not move entries, which lets reads share a lock. The source suggests moving entries on `get` too. That finishes the move sooner under read-heavy traffic, but every read then becomes a write. If traffic stops, a small background task can run the remaining steps.
4. **Compare the designs:**

   | Design | Throughput | Slowest call | Code | Memory |
   |---|---|---|---|---|
   | Full rehash in one call | best | long pause | simplest | two tables for a short time |
   | Move a few entries per call | slightly lower | short | medium, two tables to check | two tables for many calls |
   | Background thread copies | good | short if locks are small | hardest, needs safe handoff | two tables during the copy |
   | Many small independent maps | good | one small map's pause | easy | some unused room in each map |
   | Linear hashing | slightly lower | short | hard | no second full table |
   | Allocate the full size first | best | no growth pause | simplest | wasted when the guess is high |

   Many small maps reduce the pause by the number of maps, but the pause still grows with $n$. So this design lowers the spike and does not cap it.
5. **Pick a collision design:** I choose chaining for a general workload, many removes, or hashes I do not trust. It still works at a load above 1, and a remove only unlinks a node. Its costs are a pointer per entry and poor cache use. I choose open addressing for small keys, many reads and a known size limit. Its probes stay on nearby cache lines, and it allocates nothing per entry. It needs spare room, and long runs of full slots slow it down. Double hashing and Robin Hood hashing shorten those runs or even them out.
6. **Hash and capacity:** With $C = 2^k$, the modulo keeps only the low $k$ bits. Hashes that differ only in high bits then collide, as example 3 shows. The mix step `h ^ (h >> 16)` fixes that case. Python hashes can be 64 bits wide, so I also fold with a shift of 32. A power of two allows a fast mask in place of a division. A prime capacity spreads weak hashes better, but the modulo is slower. In Java, `%` can return a negative number, so use a mask or `Math.floorMod`.
7. **Threads and order:** The simplest safe version puts one lock around each call. Striped locks let calls on different groups of buckets run together, but growth needs care because it touches all groups. Java's `ConcurrentHashMap` moves buckets in pieces, leaves a forwarding node in each moved bucket, and lets writers help. For insertion order, add a doubly linked list through all entries, as `LinkedHashMap` does.
8. **Attacker-chosen keys:** Many keys with one hash turn each call into an $O(n)$ scan. A keyed hash with a random seed makes such keys hard to find. Java 8 and later turn long chains into balanced trees, which gives $O(\log n)$ when the keys can be ordered. My limit on moved entries still holds in this case, but the chain walk itself does not stay short.
9. **Shrink:** I leave it out unless memory matters after large deletes. If needed, halve the table when the load drops below about 0.2. That point is far from 0.75, so a few puts and removes near the edge cannot cause repeated resizing. The same step-by-step move works for shrinking.

**Pitfalls:**

- Writing `contains_key` as `get(key) is not None` gives the wrong answer for a stored `None`. The source sample has this limit and says so.
- Comparing only hashes merges different keys. In CPython, `hash(-1)` equals `hash(-2)`.
- Moving a node changes its `next` link, so save the next node before the move.
- Growing on an overwrite wastes memory, because the size did not change.
- In open addressing, clearing a removed slot to empty hides later keys.
- Reusing the first tombstone before the search ends can store the same key twice.
- During a slow move, forgetting the old table in `remove` or in the overwrite path brings old values back.
- A key must not change its hash while it is stored.

**Round tips:**

- Keep the code in a state that compiles, even after the interviewer edits the surrounding framework.
- Stop adding features early enough to run the edge cases, because the coding time can end without any extension.
- Say the null rule out loud. Java's `HashMap` allows one null key, Python's `dict` allows `None`, and Rust has no null.

**How to say it in the interview:**

1. "I will confirm the key types, the null rule, and that one thread uses the map. I will start with chaining because removes are simple."
2. "The hash picks a bucket, I compare keys inside it, and I keep the load at or below 0.75. That gives $O(1)$ on average and $O(n)$ if every key collides."
3. "I will write one find step first, because `put`, `get` and `contains_key` all use it. Then I will add `remove` and growth, and test overwrite, a missing key, a collision and the 13th insert."
4. "Open addressing is the other choice. It is better for the cache, but it needs tombstones and a lower load."
5. "One growth moves all entries, so one put is slow. I would keep both tables and move at most four entries per write. The move ends before the next growth because $3C$ steps are available and at most $1.75C + 1$ are needed."
6. "The array allocation is the remaining cost. If that also matters, I would allocate the table in segments or use linear hashing."
