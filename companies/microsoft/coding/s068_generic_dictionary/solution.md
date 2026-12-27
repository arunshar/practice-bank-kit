# s068: Dictionary with arbitrary key and value types: hashing and storage (solution)

In the report this was a short talk with under 10 minutes left. Steps 1 to 4 of the talk track fit that time. The code is this bank's own model of the same answer.

**Clarifying questions:**

- Does "any type" mean the built-in types, or also classes that the caller writes? I assume built-in types for the base answer and custom types for the variant.
- Does the table own a copy of the data, or does it hold references? I assume it owns bytes, because the question about different lengths matters most there.
- Is `1` the same key as `1.0`? I assume that keys of different types are different.
- May a key be mutable? I assume not.
- Is the table in memory, and does one thread use it? I assume yes to both.

**Brute force:** Keep one unsorted list of pairs and compare the wanted key with each stored key. With $n$ entries, a lookup makes $O(n)$ key comparisons. The list handles any type that has an equality test, but it gets slow as it grows.

**Optimal approach:** Reduce both questions to bytes, and then keep the parts of fixed size apart from the parts of variable size.

1. **Turn each key into bytes in one standard way:** The bytes start with a tag for the type. Text, `bytes` objects and integers then store their length, and tuples store their item count. Two keys are equal exactly when their bytes are equal.
2. **Hash the bytes:** One function for bytes now covers every type.
3. **Store records of any length in one growing block:** Each record is a 32-byte header, then the key bytes, then the value bytes. The header holds the two lengths, so a reader knows where each part ends.
4. **Keep a small table of fixed-size slots:** Slot $i$ holds the position of the first record in bucket $i$. The header of each record holds the position of the next record in the same bucket, which gives separate chaining.

The key insight is the split in steps 3 and 4. A bucket index needs slots of equal size, because the slot address is the base plus index times size. A position in the block has a fixed size, so records may have any length.

| Record field | Size | Purpose |
|---|---|---|
| next | 8 bytes | position of the next record in the bucket, or a mark for "end" or "removed" |
| hash | 8 bytes | lets a search skip most keys and lets growth reuse the hash |
| key length | 8 bytes | where the value starts |
| value length | 8 bytes | where the record ends |
| key, value | any | the encoded bytes |

**Why the tags and lengths are needed:** Without a tag, the text `"1"` and the bytes `b"1"` would look the same. Without lengths, the tuples `("ab", "c")` and `("a", "bc")` would both become `abc`. With both, the encoding can be read back without doubt, so different keys never share the same bytes. Two float rules need care: `-0.0` becomes `0.0` and every NaN becomes one bit pattern before hashing. The rule applies to keys only.

**Hash function:** I read the bytes in groups of seven, so each group is a number below $2^{56}$. The length and the groups are the coefficients of a polynomial, which I evaluate at a random point $r$ modulo the prime $p = 2^{61} - 1$. Then $h = (a x + b) \bmod p$ with random $a \ne 0$ and $b$ scrambles the result $x$, and $h \bmod m$ is the bucket.

The collision bound is short. Take two different keys whose encodings have at most $k$ groups each. Their polynomials differ, because the length is the leading coefficient and it is never zero. The difference has degree at most $k$, so at most $k$ values of $r$ make the two results equal. The last step sends two different results to the same one of $m$ buckets with probability at most $1/m$. The total probability of a shared bucket is at most $k/p + 1/m$.

**Replacing and removing:** A new value may be longer than the old one, so it cannot always go in the old place. I unlink the old record, mark it as removed and append a new record. When the block is longer than twice the live bytes plus 1024, I copy the live records into a new block. The copy reuses the stored hashes, and it clears only the buckets that hold live records. Resetting the whole slot table would cost too much when the table was once large and few keys are left.

**Why it is optimal:** A lookup must read the whole key in the worst case. Suppose a correct method answers "present" for a stored `bytes` key without reading one of its content bytes. Changing that byte gives a key that may be absent, and the method would still answer "present", which is wrong. Returning a value also takes time linear in its size. The expected lookup time below matches both bounds up to a constant factor.

The storage is linear too. The block has at most $2S + 1024$ bytes after each call, where $S$ is the number of live bytes. The slot table has $O(1 + N)$ slots, where $N$ is the largest number of keys held so far, because it does not shrink.

**Complexity:** Let $K$ be the size of the encoded key, $V$ the size of the encoded value, $n$ the number of keys, and $S$ the live bytes.

| Call | Expected time | Worst single call |
|---|---|---|
| `get` | $O(K + V)$ | $O(nK + V)$ when all hashes match |
| `contains` | $O(K)$ | $O(nK)$ |
| `put` | $O(K + V)$ amortized | $O(nK + V + S)$ with growth and compaction |
| `remove` | $O(K)$, plus the copy that is charged to earlier puts | $O(nK + S)$ |
| `items` | linear in the block size | the same |

The expected bounds hold for calls chosen without knowledge of the random hash. The load is at most $3/4$, so a search meets at most $3/4 + nk/p$ other records on average, and $nk/p$ is tiny for any table that fits in memory. A copy of the block costs $O(S)$ plus a scan of the old block. It happens only after more than $S + 1024$ bytes became waste, and each written byte becomes waste at most once. The puts that wrote those bytes therefore pay for the copy. Growth moves no key or value bytes, because it only rewrites the links.

These bounds count machine operations on bytes. Python's conversion between a huge `int` and its bytes is inside `int.to_bytes`, and I treat it as linear.

**Variants:**

- **Caller's own types:** `ComparerDictionary` cannot encode an unknown class, so it asks for a hash function and an equality test. It keeps references in parallel arrays, and a reference has a fixed size for every type. The lengths are then the memory manager's problem, because each object lives in its own heap block. A chain links entries by index, and a removed entry goes on a free list for later use. The code clears the references on removal, or the objects would stay in memory. As far as I know, .NET's `Dictionary<TKey, TValue>` has the same shape, with an array of bucket heads and an array of entries that hold the hash, the next index, the key and the value.

In C#, "any type" is `Dictionary<object, object>`. Value types such as `int` get boxed, which means that each one is copied into its own heap object. A custom key supplies the contract like this. I have not run this code.

```csharp
public sealed class CellKey : IEquatable<CellKey>
{
    public string Sheet { get; }
    public int Row { get; }
    public CellKey(string sheet, int row) { Sheet = sheet; Row = row; }

    public bool Equals(CellKey other) =>
        other != null && Sheet == other.Sheet && Row == other.Row;
    public override bool Equals(object obj) => Equals(obj as CellKey);
    public override int GetHashCode() => HashCode.Combine(Sheet, Row);
}
```

A common trap in C# is a `byte[]` key. Arrays compare by reference by default, so two arrays with the same bytes are different keys unless I pass an `IEqualityComparer<byte[]>`.

**Follow-ups:**

1. **A key that changes:** Its hash changes, but the entry stays in the old bucket. A search then looks in the wrong bucket, or finds the bucket and fails the comparison. The base class avoids this, because it copies the key. The variant holds references, so keys must be immutable or left alone while they are stored.
2. **Hash and equality:** Equal keys must have equal hashes. The reverse is not needed, because the search compares keys after the hashes match. Equality must also be reflexive, symmetric and transitive. If a class overrides equality, it must override the hash with the same fields.
3. **`1` and `1.0`:** Both choices work if the hash agrees with the equality. Python treats them as one key and gives equal numbers equal hashes. C# with `object` keys treats a boxed `int` and a boxed `double` as different. I chose strict types, because the type tag then follows directly from the rule.
4. **Chosen collisions:** A fixed public hash has many keys that collide, and an attacker can compute them. I draw a random hash for each table, so keys picked in advance do not help. The polynomial hash is not a cryptographic one, so I would use SipHash when an attacker can measure response times or see hash values. A balanced tree in long buckets is another defense when keys can be ordered.
5. **Space of removed entries:** My code wastes a bounded amount and copies the live records when it passes the limit. The copy needs both blocks in memory for a moment, and one call pays for it. Another way is free lists by size class, for example 32, 64 and 128 bytes. A removed record goes to the list of its class and is reused at once, but rounding up wastes some space inside each record. A new value that fits in the old space could also be written in place.
6. **Very large values:** I would keep values above a limit, such as 4 KB, in their own allocations and store only a pointer and a length in the record. A copy of the block then moves the pointer only. Small values stay inline, which saves a memory access.
7. **On disk:** The block is already an append-only log. I would write each record with a checksum, keep the slot table in memory, and rebuild it by scanning the log after a restart. A removal must append its own record, because an in-place mark is not safe if the process stops in the middle of the write. The hash seed must be saved, or the hashes must be computed again.
8. **Many threads:** One reader-writer lock is the simplest correct answer. If threads wait too long, I would split the table into shards by some bits of the hash, each with its own lock and block. Readers must hold the lock too, because growth and copying change the links and positions.
9. **Ready-made serializers:** They are fine for values from a trusted source. For keys, equal objects must give equal bytes, and `pickle` does not promise that. It can also run code when it reads untrusted data. JSON turns tuples into lists and has no form for `bytes`. A dictionary as a key would also need its entries put in a standard order first.

**Pitfalls:**

- **Hashing the memory address:** Two equal strings at different addresses would become different keys.
- **Joining parts without lengths:** `("ab", "c")` and `("a", "bc")` would become one key.
- **Trusting the hash alone:** Two different keys can have the same hash, so the bytes must be compared.
- **Testing `bool` with `isinstance`:** `True` is an instance of `int` in Python. The code compares exact types.
- **Changing the table before the checks end:** An unsupported value must not remove the old entry. The code encodes both parts first.
- **Losing the chain on removal:** The previous record must point past the removed one, and the first record in a bucket is a special case.
- **Recursion:** A recursive encoder fails near 1000 levels in Python. The code uses its own stack, and it detects a list that contains itself.

The source shows no example, so there was none to check for errors. The Python code models the byte layout and does not show C# or C++ speed. The growth rule and the random `ax + b` step follow the ByteDance bank's answer for a hash map with integer keys.

**How to say it in the interview:**

1. "I will split this into two problems, which are how to hash any key and how to store entries whose sizes differ."
2. "For hashing, each type gives a hash and an equality test that agree. For built-in types, I turn the key into bytes with a type tag and lengths, and I hash those bytes with a random seed."
3. "For storage, I keep a table of fixed-size slots, and each slot holds a position. The records live in a separate block, and each one starts with its key length and value length."
4. "A lookup hashes the key, follows the short chain in its bucket, compares the stored hash first and then compares the key bytes. The expected cost is linear in the key size and does not depend on the number of entries."
5. "A longer value goes to the end of the block, and the old record becomes waste. When more than about half of the block is waste, I copy the live records, so the shared cost stays linear in what was written."
6. "In C# I would store references, so every entry has the same size and the heap handles the lengths. Next I can discuss mutable keys, collisions chosen by an attacker, or locks."
