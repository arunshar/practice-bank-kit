# n006: Fix a cache key bug, then make an LRU cache survive crashes (solution)

**Clarifying questions:**

- Which argument types occur? JSON alone cannot write a set, and it turns a tuple into a list.
- Does "crash" mean that the process dies, or that the machine loses power? The first needs the data in the operating system. The second also needs `fsync`.
- Must a hit be durable too? The exact order of use requires it.
- Can the capacity change between runs?
- Are the cached functions pure, and can their code change between runs? A durable cache would return results from the old code.
- Does one process own the file?

**Brute force:** Write the whole dictionary to disk after every access. Recovery is simple, but each access costs $O(C)$ for a cache with $C$ entries. A crash in the middle of the rewrite can also destroy the only copy. The append-only variant forbids this approach.

**Optimal approach:**

*Part 1.* The stand-in key has two bugs. A tuple that contains a list is not hashable, and `kwargs.items()` keeps the order that the caller wrote. The fix is to turn the arguments into text in one fixed form. The short interview answer is this:

```python
key = (func_name, json.dumps(args), json.dumps(kwargs, sort_keys=True))
```

`sort_keys=True` also sorts the dictionaries nested inside the keyword arguments. It does not touch `args`, so two equal dictionaries passed by position can still give two keys. Pass `sort_keys=True` to both calls. Sorting also raises `TypeError` for a dictionary that mixes integer and string keys. The one-liner has another weakness, because JSON writes `(1, 2)` and `[1, 2]` the same way, and it writes `{1: "a"}` and `{"1": "a"}` the same way. Two different calls can then share one key, and the cache returns a wrong answer. The full solution puts a type name at the front of every container, so `(1, 2)` becomes `["tuple", 1, 2]`. The useful rule is that a false difference only costs an extra run, but a false match gives a wrong result.

*Part 2.* The contents of an LRU cache are the $C$ distinct keys with the most recent uses, in order of last use. The state is therefore fixed by the sequence of accesses. If the file holds that sequence, then the file holds the state.

1. On a miss, append a `set` record with the key and the value.
2. On a hit, append a `touch` record with only the key, because an earlier record already has the value.
3. End each record with a newline. JSON escapes a newline inside a string, so a raw newline byte can only be the end of a record.
4. Write and sync the record first, then change memory, then return.
5. At startup, replay the records in order. Move each key to the newest end, and trim to the capacity once at the end.

An `OrderedDict` gives the lookup, the move and the removal of the oldest entry in constant time each. A dictionary with a doubly linked list does the same, but it takes longer to write.

The source also names a second way to keep the order, which is to save an access time with each entry in a snapshot. A snapshot alone misses the hits that came after it. It therefore still needs a log of later accesses if the order must be exact.

**Why it is optimal:** Every access can change the order of use, and a later removal can show the difference. Suppose the cache holds A then B, and a hit on A writes nothing. The file is then the same as before the hit, so recovery cannot tell the two orders apart. One of the two recoveries must be wrong. An exact cache therefore needs at least one write for a hit that changes the order. The `touch` record is one small write, and its size does not depend on $C$. A hit on the entry that is already newest changes nothing, so its record could be skipped. The code writes it anyway, to keep the rule simple.

**Complexity:** Let $C$ be the capacity, $N$ the number of records in the file, and $s$ the size of the arguments and the result of one call.

| Operation | Time | Writes to disk |
|---|---|---|
| Key | $O(s)$ without dictionaries and sets. Sorting adds at most $O(s \log s)$ text comparisons | none |
| Hit | the key, plus a copy of the result | one record with the key |
| Miss | the key and the function, plus a copy of the result | one record with the key and the result |
| Recovery | linear in the bytes of the file | none, or one truncation |

The sort compares items by their JSON text, so nested dictionaries and sets write their inner text again at each level. A nesting depth of $d$ can add $O(sd)$ work, which matters only for very deep arguments.

In `DurableLRU`, no cost for one access depends on $C$, given average constant time for the hash table. Memory during recovery is proportional to the distinct keys in the file. This can be more than $C$ until the final trim.

**Variants:**

1. **Three-part key:** `simple_key` is the one-line version above. State its weaknesses aloud. It fails on values such as sets, it merges tuples with lists, and it can give two keys to equal dictionaries that are passed by position.
2. **Append-only log:** `AccessLogLRU` writes `{key, value}` on every access. A hit costs more bytes than a `touch` record, but each line can be understood alone. Recovery could therefore read the file backward and stop after $C$ distinct keys. The code reads forward, because that is shorter and the result is the same.
3. **Bounded file:** `BoundedLogLRU` rewrites the file when it has more than $M$ records, where $M$ is `max_records`. It writes one `set` record per entry, oldest first, into a temporary file. It syncs that file and then swaps the names with `os.replace`. A crash leaves either the old file or the new one, and both give the same state. A rewrite writes at most $C$ records and happens after at least $M - C$ further accesses. With $M \ge 2C$, this adds at most one extra record per access on average.

**Follow-ups:**

1. **CPU or input and output:** The answer depends on the path, so measure it. A miss costs whatever the wrapped function costs. A hit does little computing. Its cost is the write and the sync, so I expect it to wait mostly on the disk when each sync reaches the drive. A bank check timed 2,000 hits with a tiny argument on one Mac. A hit took about 2 microseconds in memory, 25 to 29 with an append and no sync, and 37 to 53 with `fsync`. The CPU time in the last case was 26 to 37 microseconds, so that run was mostly CPU work. The reason is that `fsync` on macOS does not force the drive to empty its own cache. A real flush needs `F_FULLFSYNC` there, and the check did not measure it. To raise throughput, keep the file open and sync a group of records together. Threads help only when the waiting dominates.
2. **Removals and the file:** The code does not record removals. Replay sees the same accesses and trims to the same capacity, so it finds the same entries. A lost entry would also only cost one extra run of the function. A removal record helps when recovery memory must stay bounded, because replay can then drop each entry at the point where it left the cache. It also helps when the removal rule depends on something outside the file, such as time or free memory. A removal record does not shorten the file. Only a rewrite does that.
3. **Several processes:** The code here does not support this. Appending under a lock keeps the records whole, but it is not enough, because each process has its own memory and its own order. I would offer three designs.
   - Each process gets its own file. This is the simplest choice, and the processes do not share results.
   - All processes share one file and one lock on a separate lock file. After taking the lock, a process reads the records that others added since its last offset, applies them, appends its own record and releases the lock. The lock must not be on the log itself, because a rewrite replaces that file. A process must also notice the replacement and reload. Do not hold the lock while the function runs. Check the key again before the append, because another process may have finished first.
   - One process owns the cache and serves the others. An embedded database such as SQLite is a similar choice, and it already handles locks and crashes.

   Threads inside one process need a `threading.Lock` around the lookup, the append and the memory change. Two threads that miss the same key may both run the function, unless each key keeps one pending result.
4. **File growth:** Rewrite the file from memory when it is long, as in Variant 3. The capacity limits the size of the snapshot, so the file length depends on $C$ and $M$ and no longer on the age of the cache. One rewrite still pauses one call for $O(C)$ work. If that pause is too long, write the snapshot in the background and send new records to a second file. After a rewrite, a larger capacity cannot bring back entries that were already removed.

**Pitfalls:**

- Assigning to an existing `OrderedDict` key keeps its old place. Without `move_to_end` during replay, the cache removes entries in order of insertion.
- Skipping a cut last line is only half of the fix. If the bytes stay in the file, the next append joins them, and that new record is lost at the next recovery.
- `json.loads` returns lists. Turn the key back into a tuple before using it.
- Python's `hash()` of a string changes between processes, so a key built from it does not match after a restart.
- A test such as `if cache.get(key)` treats a remembered `None`, `0` or empty list as a miss.
- A parameter of the cached function may itself be named `func` or `self`. The `/` in the signature of `call` prevents the clash.
- Raw `pickle` bytes can contain a newline byte, so pickle needs a length before each record. Loading a pickle can also run code, so the file must be trusted.
- JSON would turn a tuple result into a list after a restart. The code uses the same tagged form for results as for keys.
- `flush` hands the data to the operating system, and `fsync` asks for it to reach the disk. A new or renamed file also needs a sync of its folder on POSIX systems.
- JSON writes two lone surrogate code points exactly like the one character that they could form. It also refuses to write an integer with more than 4,300 decimal digits by default. The code gives both cases their own tagged form.
- The conversion is recursive, and reading a value back takes more stack than writing it. In one test, a result with 500 nested lists was saved and the cache then could not reopen. The code therefore rejects results nested more than 100 deep.
- Very deep arguments raise `RecursionError` while the key is built. Nothing is stored or written in that case.
- A file that holds one line of unrelated text looks like a cut record and is emptied. A header line with a format name would prevent that in production.

**How to say it in the interview:**

1. "The key must be hashable, must ignore keyword order, and must be the same after a restart. I will start with sorted JSON and then name what it merges."
2. "I will use an `OrderedDict` for the eviction, so that most of the time goes to durability."
3. "The state depends only on the order of accesses. I will log each access: a set with its value, and a touch with only its key."
4. "I choose the framing now. It is one JSON object per line, and a record counts only if its newline is there."
5. "I write to disk before I change memory. On startup I replay, move each key to the end, cut off a torn tail and trim."
6. "I will test it by cutting the file at every byte and comparing with a cache that never crashed. Then I can discuss compaction, sync cost and several processes."

**Preparation from the source:** Write the key function for four kinds of calls, which are positional only, keyword only, mixed, and keyword values that are lists or dictionaries. Know how `functools.lru_cache` behaves, because the task imitates it. Note that `lru_cache` needs hashable arguments and may treat a different keyword order as a different call. Practice the `OrderedDict` part until it is quick, because many candidates run out of time before the durable part.

**Notes on the source and the tests:** The source example agrees with the code. The hidden starter body is replaced by a stand-in, which is marked in question.md. No bank had this question. The ordinary LRU entries of other banks cover only the eviction, so this entry was written from scratch.
