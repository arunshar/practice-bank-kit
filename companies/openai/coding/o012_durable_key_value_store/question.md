# o012: Durable key-value store with custom serialization

- **Kind:** coding
- **Topic:** arrays, hashing and prefix sums
- **Roles:** SWE, Infra Eng, MLE
- **Level:** untagged
- **Round:** onsite coding and phone screen (60 minutes in one report)
- **Reported month:** Oct 2026 (last reported)
- **Mentions:** 8 linked discussions, and 3 reports from Aug to Oct 2026
- **Difficulty:** medium
- **Source:** a reported OpenAI interview (Oct 2026)

**Source coverage:** A full question page covers the base problem and the 1 KB variant. The log recovery variant has only a two-sentence summary. An ML phone screen report (Aug 2026) confirms only an in-memory key-value cache with serialize and deserialize. An SWE phone screen report (Sep 2026) gives only the name "KV store" and says that it has two parts.

## Problem

Build a store of string pairs that can outlive the program. The pairs live in memory while the program runs. The store can write all of them to a file system, and a new store object can read them back with no change.

The interviewer hands you a mock file system that holds one blob of bytes.

```python
class FileSystem:
    def save_blob(self, data: bytes) -> None: ...
    def get_blob(self) -> bytes: ...
```

You also get four helpers: `serialize_int(int) -> bytes`, `deserialize_int(bytes) -> int`, `serialize_str(str) -> bytes` and `deserialize_str(bytes) -> str`.

Write the class `KVStore(file_system)` with these methods.

- `put(key, value)` keeps a pair in memory.
- `get(key)` returns the value of the key.
- `shutdown()` turns the whole store into bytes and saves them.
- `restore()` loads the saved bytes and rebuilds the store.

You must design the byte format yourself. JSON and pickle are not allowed.

## Examples

Examples 1 to 3 come from the source. Example 4 is mine.

**Example 1 (source):** The data holds characters that often serve as separators.

```python
store = KVStore(fs)
store.put("name", "John:Doe")
store.put("city", "New,York")
store.put("key\nwith\nnewlines", "value=with=equals")
store.shutdown()

restored = KVStore(fs)
restored.restore()
restored.get("name")                  # "John:Doe"
restored.get("city")                  # "New,York"
restored.get("key\nwith\nnewlines")   # "value=with=equals"
```

**Example 2 (source):** These pairs must also survive: `("key:with:colons", "value,with,commas")`, `("", "empty key")` and `("empty value", "")`.

**Example 3 (source, for variant 1):** There are 15 pairs for `i` from 0 to 14. The key is `f"key_{i}_" + "x" * 80` and the value is `f"value_{i}_" + "y" * 80`. This data does not fit in one 1 KB file, and every pair must come back.

**Example 4 (mine):** A restore replaces what is in memory.

```python
store.put("a", "1")
store.shutdown()
store.put("a", "2")
store.put("b", "3")
store.restore()
store.get("a")   # "1"
store.get("b")   # None
```

The source also shows a small encoding example. It is in solution.md, because it gives the format away.

## Constraints

- Keys and values may hold any character. The source names newlines, emojis, commas, colons, equals signs, quotes and null bytes.
- Keys and values may be empty, and they may be very long.
- The store may be empty, and it may be saved and loaded many times.
- The source gives no limit on the number of pairs.

## Variants

Variants 1 and 3 come from the source. Variant 2 is mine. The source has only a title for variant 4, so I chose its rules.

1. **1 KB files (`KVStoreChunked`, source part 2):** Each file now holds at most 1024 bytes, and the data can be larger. The file system changes to `save_blob(filename, data)`, `get_blob(filename)` and `list_files() -> List[str]`. The last call is there to help with debugging. A user of the store must notice no difference.
2. **Safe save (`KVStoreCrashSafe`, mine):** The program can stop between any two writes of `shutdown`. After that, `restore` must return either all of the previous save or all of the new one. A changed byte in a file must never produce wrong data without an error. Many saves of similar size must not keep adding files.
3. **Log recovery (`KVStoreLog`, source summary only):** Rebuild the in-memory store from a log file after the system was disconnected. There is no `shutdown` call to rely on. The log offers `append(data)`, `read()` and `truncate(size)`. I also added `delete(key)`. The candidate who reported this variant used all of the coding time on it and had no time for tests or a follow-up.
4. **Log in 1 KB files (`SizeLimitedLog`, source title only):** Offer the same `append`, `read` and `truncate` on top of the file system of variant 1. `KVStoreLog(SizeLimitedLog(files))` must then work.

## Follow-ups

The first follow-up comes from the source. The others are mine.

1. Each file can hold only 1 KB and the data is larger. How do you change the code?
2. In which order do you write the files, and what happens if the program stops in the middle?
3. What if `serialize_int` does not return a fixed number of bytes?
4. How do you detect damaged data?
5. The log grows forever. What do you do?
6. The data does not fit in memory. What changes?
7. Several threads call `put` and `shutdown`. What changes?
8. How do you change the file format later without losing old data?
9. The store becomes a cache with a size limit. What do you add? (A trend table lists a separate title with the keywords "KV cache" and "eviction". No report confirms that it belongs to this question.)

## Assumptions

- **Missing key:** `get` returns `None`. The source declares `str` as the return type, but its own code returns `None` here. An empty string is a real value and is different from a missing key.
- **Repeated put:** The last value wins.
- **Restore:** It replaces the pairs in memory. Pairs that were never saved are lost.
- **Nothing saved yet:** `restore` gives an empty store. The one-blob file system then returns `b""`, and the file systems with names raise `FileNotFoundError` for an unknown file.
- **After shutdown:** The store object still works, and `shutdown` can be called again.
- **Integer width:** `serialize_int` returns exactly 4 bytes, unsigned, with the most significant byte first. The source only suggests this width, so I confirm it. A value outside 0 to $2^{32}-1$ raises `ValueError`.
- **Strings:** `serialize_str` uses UTF-8. Text is not normalized, so two different spellings of an accented letter are different keys.
- **Bad input:** `put`, `get` and `delete` raise `ValueError` for anything that is not a `str`. They also refuse half of a surrogate pair, because UTF-8 cannot express it.
- **Damaged data:** When the saved bytes end inside a pair, or a key appears twice, `restore` raises `ValueError` and leaves the memory as it was. A missing chunk file has the same result.
- **File limit:** A file may hold exactly 1024 bytes. Data of exactly 1024 bytes may fill one file, and 1025 bytes need two.
- **One write:** `save_blob` replaces one file completely or not at all. The file systems have no call to delete or rename a file.
- **Log truncate:** `truncate(size)` keeps the first `size` bytes. In `SizeLimitedLog`, a size below 0 or above the current size raises `ValueError`.
- **Log writes:** An interrupted `append` leaves some first part of the new bytes, and it can be all of them or none.
- **Log recovery:** An unfinished last record is dropped and removed from the log. A changed byte in a complete record raises `ValueError`. The constructor of `KVStoreLog` recovers by itself, and `restore` does it again.
- **Failed put in the log:** When `append` raises, `get` still returns the old value. If the same object goes on with another `put`, the failed change is gone. If the program stops or `restore` runs first, the change survives only when its whole record reached the log.
- **Delete:** `delete` returns `True` when the key was present. A missing key adds nothing to the log.
- **Threads:** One thread uses a store at a time.
