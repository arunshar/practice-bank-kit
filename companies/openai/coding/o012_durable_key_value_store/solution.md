# o012: Durable key-value store with custom serialization (solution)

**Clarifying questions:**

- May I use JSON or pickle? The usual answer is no, but the question shows that I know the standard tools.
- Does `serialize_int` return a fixed number of bytes? I assume 4.
- What should `get` return for a missing key? I assume `None`.
- Does `restore` replace the memory or merge into it? I assume that it replaces it.
- Can the program stop in the middle of a save? This decides how careful the write order must be.
- Is one `save_blob` call atomic, and can I delete files?

**Brute force:** The first idea is to join pairs with separators, such as `key:value,`. It is wrong, because the data can hold the separator. The pair `("time:now", "x")` and the pair `("time", "now:x")` both become `time:now:x`.

A correct version escapes each separator with a backslash. It takes linear time too, but the decoder must look at every character for its meaning, and the escape rules are easy to get wrong. A slow version of the length idea cuts the front off the data after each string. Each cut copies the rest, so $n$ pairs in $L$ bytes cost $O(nL)$.

**Optimal approach:** Write the length of each string before the string, and move one position through the data.

The key insight is that the decoder knows where a string ends before it looks at the content. It reads 4 bytes, gets a length $k$, and takes the next $k$ bytes. A colon, a newline or a null byte inside those bytes is never examined, so nothing needs escaping. The source notes that Redis uses the same idea.

The source shows the idea as text.

| Data | Text form |
|---|---|
| `"a:b"` | `3:a:b` |
| `"hello"` | `5:hello` |
| `{"ab": "xyz"}` | `2:ab3:xyz` |
| `{"key:1": "val=ue"}` | `5:key:16:val=ue` |

In the last row, the `1` ends the key and `6:` starts the value. My code writes each length as 4 binary bytes, so `{"ab": "xyz"}` becomes `00 00 00 02 a b 00 00 00 03 x y z`.

The length must count bytes. The string `"é"` has 1 character and 2 bytes in UTF-8, so I encode first and measure after.

**Why the round trip is exact:** The encoder and the decoder both start at position 0. Suppose they agree on the position before a string. The decoder reads the same 4 bytes that the encoder wrote, so it gets the right length and takes the right bytes. Both then agree on the next position. By induction, every string comes back.

**Why it is optimal:** Let $T$ be the total number of bytes in all keys and values. The encoder must read all of them. If it skipped one, two stores that differ only there would give the same output, and no decoder could tell them apart. The decoder must produce $T$ bytes of content. Both directions therefore need $\Omega(T)$ time, and this solution uses $O(T + n)$ for $n$ pairs. For a blob of $L$ bytes, any split needs at least $\lceil L/1024 \rceil$ data files, and variant 1 uses exactly that many.

**Complexity:** Here $n$ is the number of pairs, $T$ is the content size, $L = T + 8n$ is the encoded size, $r$ is the size of one log record, and $G$ is the size of the log. Dictionary operations take expected time.

| Operation | Time | Extra space |
|---|---|---|
| `put`, `get` | linear in the key and value | the stored pair |
| `shutdown` | $O(L)$ | $O(L)$ |
| `restore` | $O(L)$ | $O(L)$ |
| `KVStoreLog.put` | $O(r)$ | $O(r)$ |
| `KVStoreLog.restore` | $O(G)$ | $O(G)$ |
| `SizeLimitedLog.append` | $O(r + 1024)$ | $O(r + 1024)$ |

**Variants:**

1. **1 KB files (`KVStoreChunked`):** I encode the whole store as before and cut the bytes every 1024 bytes. The pieces go to `chunk_0`, `chunk_1` and so on, and `_metadata` holds the number of pieces. A cut in the middle of a string or of a character is harmless, because `restore` joins the pieces before it decodes. The count matters when a small save follows a large one, because old chunk files are still there. The 15 pairs of the source take 2740 bytes, so they fill files of 1024, 1024 and 692 bytes. The source says about 2730, because it uses 182 bytes for every pair, while the pairs from `key_10` on take 184.
2. **Safe save (`KVStoreCrashSafe`):** Variant 1 writes over the chunks of the previous save. If the program stops halfway, the files mix old and new data. The order of the metadata write cannot repair that. I therefore keep two sets of chunk files. A save writes the set that is not in use, and then a single metadata write switches to it. Before that write, `restore` sees the old save, and after it, the new one. The metadata also holds the total size and a CRC-32 checksum. Two sets are enough, so the number of files stays bounded without a delete call.
3. **Log recovery (`KVStoreLog`):** Each `put` or `delete` appends one record and changes the memory only after the append succeeds. Recovery replays the records in order. The last record can be unfinished, and then I drop it and cut it off the log. Without the cut, the next append would land behind the broken bytes and recovery would misread it. The header has its own checksum. A damaged length could otherwise point past the end of the log, look like an unfinished record, and hide every record after it.
4. **Log in 1 KB files (`SizeLimitedLog`):** The log is one stream of bytes cut into `log_0`, `log_1` and so on. An append fills the last file first and then starts new ones, from front to back. An interruption then leaves a prefix, which variant 3 already handles. There is no delete call, so `truncate` writes empty files from back to front. A file that is not full marks the end of the log. After a failed append, the caller must call `truncate` or `read` before it appends again, and `KVStoreLog` does this.

**Follow-ups:**

1. **1 KB files:** I keep the encoder and the decoder, and I change only how bytes reach the files. This is variant 1.
2. **Write order:** The source page says to write the metadata last or first for safety, and its code writes it first. Metadata first is unsafe, because it can promise chunks that do not exist yet. Metadata last is better, and it is enough only when the new chunks do not replace the old ones. Variant 2 gives the full answer. On a real disk, I would also call `fsync` on the chunks before I write the metadata. I would write the metadata to a temporary file, call `fsync` on it, rename it, and then call `fsync` on the folder.
3. **Integers without a fixed width:** The decoder would not know how many bytes to read. I would write one byte that holds the size of the encoded integer, and then the integer. I could also use a variable-length code in which one bit of each byte says whether more bytes follow.
4. **Damaged data:** The base format notices data that ends inside a string, but it misses a changed character, and it misses a cut that falls exactly between two pairs. I add the total size and a checksum, as in variant 2. A CRC finds accidental damage only. Against a person who changes files on purpose, I would use a keyed hash such as HMAC.
5. **Growing log:** I write a snapshot of the current pairs to a new set of files and switch to it with one metadata write. The log then restarts empty. Recovery loads the snapshot and replays the newer log. The metadata must name both the snapshot and its log, so that a stop in the middle never pairs the wrong two. I would do this when the log is, for example, twice as large as the live data.
6. **Data larger than memory:** I keep only the keys and the position of each value in memory, and I read a value from the file when it is needed. If even the keys do not fit, I write sorted files with a small index and merge them in the background, which is the log-structured merge tree design. For a plain save and load, both directions can also work as a stream, because the decoder needs only one string at a time.
7. **Threads:** I put one lock around the dictionary. `shutdown` copies the dictionary under the lock and encodes the copy outside it, so writers wait only for the copy. A second lock allows one save at a time. In the log variant, the append and the memory change must happen under the same lock, or the log order could differ from the memory order.
8. **Format changes:** I start the metadata with a fixed marker and a version number. New code reads old versions and writes the new one. Old code stops with a clear error when it meets an unknown version.
9. **Eviction:** I would first ask for the rule and for what the limit counts, entries or bytes. For least recently used, an ordered dictionary moves a key to the end on each `get` and `put` and removes from the front, in expected $O(1)$ per step. In Python this is `OrderedDict` with `move_to_end` and `popitem(last=False)`. If the order must survive a restart, I save the pairs in that order. The snapshot format already keeps the order of the dictionary.

**Pitfalls:**

- Measuring the string before encoding works in ASCII tests and fails on the first emoji.
- A Python slice past the end is silently short, so check the bounds before the slice.
- `if not value` treats an empty string as missing.
- The source code skips the load when the blob is empty. A store that already holds pairs would then keep them after it restores an empty save.
- Listing the chunk files and sorting the names puts `chunk_10` before `chunk_2`. Use the count and build each name.
- Decoding each chunk to text before joining fails when the cut falls inside a character.
- Assigning to the store while decoding leaves a half-filled store after an error. Build a new dictionary and assign it at the end.
- A failed append can stop before the first write to a new log file. The repair must not read that file, because it may not exist.
- Adding to a `bytes` value in a loop can copy the data again and again. Collect the parts and join them once.

**How to say it in the interview:**

1. "I will confirm three things: no JSON or pickle, integers are always 4 bytes, and a missing key returns `None`."
2. "Separators fail because the data can hold them. I will write the length in bytes before each string, so the decoder never searches the content."
3. "I will write one helper that reads a length and a string and returns the new position. The encoder and the decoder are then short." Then write part 1 and run the example, an empty string and an emoji.
4. "For 1 KB files I keep the format and cut the final bytes. A metadata file holds the number of chunks." Test a save that is smaller than the one before it.
5. "Writing over old chunks is not safe if we stop halfway. With two sets of files and one final metadata write, the old save stays readable."
6. "Everything is linear in the data size." If the question starts with a log, say early that an unfinished last record needs a rule, and write that test first.
