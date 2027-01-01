# f006: solution

**Clarifying questions:**

1. Does a child commit become permanent, or does it only reach the parent? I assume it only reaches the parent.
2. What do `commit` and `rollback` do when nothing is open? I raise an error.
3. Is deleting a missing key an error? I treat it as no change.
4. Can a stored value be `None`? I allow it, and I use a private marker for "deleted" so the two never mix inside the store.
5. Is there one caller or many threads? I start with one caller.

**Brute force:** `begin` copies the whole store, `rollback` puts the copy back, and `commit` drops the copy. Reads and writes stay $O(1)$. However, `begin` costs $O(n)$ time and memory for $n$ keys, even when the transaction changes one key. The test file uses this version as its model.

**Optimal approach:** Keep one permanent dict and a list of small dicts, one for each open transaction.

- `set` writes into the newest dict.
- `delete` writes a tombstone into the newest dict. A tombstone is a marker that says "this key is gone here".
- `get` looks from the newest dict to the oldest one, and then in the permanent dict. The first hit decides the answer. A tombstone is a hit, and it means `None`.
- `commit` removes the newest dict and merges it into the one below. The newer entry wins. When the target is the permanent dict, a tombstone removes the key.
- `rollback` removes the newest dict.

The key insight is that a transaction needs to store only what it changed. A deletion is also a change, so it needs an entry of its own. Without that entry, the search would continue and find the old value below.

**Why it is optimal:** With one open transaction, `get` looks into at most two dicts, and `set` and `delete` touch one. Every call needs at least constant time, so expected $O(1)$ cannot be improved by more than a constant factor. `commit` costs $O(k)$ for $k$ changed keys. At least one earlier `set` or `delete` paid for each changed key, so a run of $m$ calls without nesting takes $O(m)$ expected time in total. I do not claim that the nested version is optimal, because its reads get slower with depth. The first variant fixes that.

**Complexity:** Let $d$ be the number of open transactions and $k$ the number of keys that the closing transaction changed. All dict costs are averages.

| Operation | `KeyValueStore` | `DeepNestingKeyValueStore` |
|---|---|---|
| `get` | $O(1 + d)$ | $O(1)$ |
| `set`, `delete` | $O(1)$ | $O(1)$ |
| `begin` | $O(1)$ | $O(1)$ |
| `commit` | $O(k)$ | $O(\min(k, k_p))$, where $k_p$ is the parent's count |
| `rollback` | $O(1)$ plus freeing the dict | $O(k)$ |

Extra memory is one entry per changed key per open transaction. CPython frees a dropped dict in $O(k)$, so the $O(1)$ for `rollback` counts only our own steps. The outermost `commit` of the second class has the same freeing cost.

**Variants:**

1. **Reads under deep nesting (`DeepNestingKeyValueStore`):** One dict always holds the current view, so `get` is a single lookup. Each transaction keeps an undo log, which maps a key to the value it had when the transaction began. The log records only the first change of a key. `rollback` writes the old values back. `commit` merges the child's log into the parent's log, and the parent's entry wins because it is older. The code copies the smaller log into the larger one.
2. **Large values on disk (`DiskKeyValueStore`):** Each key has a read-write lock. The lock covers the read, the change and the write together. If it covered each step alone, two writers could both read the old value, and one update would be lost. The pseudocode for the interview is short:

```text
update(key, change):
    acquire write_lock(key)
    try:
        old = read file(key)
        new = change(old)
        write new to a temporary file, then fsync
        log the plan, then rename the file into place
    finally:
        release write_lock(key)
```

   **Read amplification:** This is the number of bytes read from disk divided by the number of bytes the caller wanted. A blob in one file has low amplification for a full read. It is bad when the caller wants or changes 1 KB of a 1 GB blob. Fixed-size chunks with a small index fix this, because a read then loads only the chunks it needs. In a log-structured merge tree, one key can sit in several files, so a read may check each of them. Bloom filters and compaction reduce those checks. It also helps to keep the key index and the open transactions' entries in memory, and to store a file reference in them instead of the blob.

**Follow-ups:**

1. **Many threads:** `ThreadSafeKeyValueStore` gives each thread its own list of dicts through `threading.local`. Those dicts are private, so they need no lock. One lock protects the permanent dict. A thread holds it only for one base read, for one write outside a transaction, or for the final merge. A global lock from `begin` to `commit` would also be correct, but then only one transaction could run at a time.
   - **What this guarantees:** Other threads see a commit all at once, and they never see open changes. This is the read committed level.
   - **What it does not guarantee:** Two threads can read `n = 1`, both write 2, and lose one update.
   - **The fix:** With `detect_conflicts=True`, each transaction remembers the version of every key that it read from the shared store. The outermost `commit` checks those versions and publishes under the same lock hold. If a version moved, it raises `ConflictError` and the caller retries. A transaction that commits then behaves as if it ran alone at its commit moment, because all its reads were still current. A transaction that will fail can still see a mixed state before it fails.
   - **Why the undo log does not fit here:** It writes uncommitted values into the shared view, so other threads would see them.
2. **Cost of nesting:** The simple `get` costs $O(1 + d)$, and `commit` costs $O(k)$ at each level. A key that moves up through $d$ levels is copied $d$ times. There are three ways to keep reads $O(1)$.
   - **Flatten at `begin`:** Copy all open changes into the new dict. Reads check two dicts, but `begin` costs as much as the number of open changes.
   - **Version stack per key:** Each key holds a list of (depth, value) pairs, and the last pair is the current value. Rollback pops one pair for each changed key.
   - **Undo log:** It keeps the same old values, grouped by transaction. I coded this one because it is the shortest.
3. **Per-key locks or a global lock:** A global lock is simple, and for memory-only work the merge is short, so I would start there. A commit changes many keys at once. With per-key locks it must hold all of their locks until the last key is written, or a reader could see half of the commit. It must also take them in one fixed order, or two commits could wait for each other forever. That costs $O(k \log k)$ for the sort and $k$ lock operations, and one popular key delays the whole commit. Per-key locks pay off when the work under the lock is slow, as with disk writes. A middle way is a fixed number of locks, where a hash of the key picks one.
4. **A write that fails mid-commit:** Without extra care, some keys are new and some are old. The code prevents this in three steps. It first writes all new blobs to a staging folder. It then renames a small plan file into the log folder, and this single rename is the commit point. Last, it moves the blobs into place. A failure before the commit point deletes the staged files and keeps the old state. A failure after it marks the object as broken, and the next open finishes the plan.
5. **Write-ahead log:** The rule is to make the plan durable before touching the real data. After a crash, recovery finishes every plan in the log and deletes staged files that no plan needs. Redoing a plan twice must give the same result, so a staged file that is already gone counts as moved. The plan must also be removed durably before the locks are released. An old plan that came back could delete a key that a later commit had set.

**Pitfalls:**

- Many candidates forget the tombstone. The deleted key then reappears from a lower level.
- `if value:` or `if value is None:` is a wrong test for "found". Use `in`, because 0, the empty string and `None` are real values.
- A child commit must go to the parent. If it goes to the permanent store, the parent can no longer undo it.
- Tombstones must survive a merge into a parent, and they must vanish in a merge into the permanent dict.
- With undo logs, the parent's older entry wins. With change dicts, the child's newer entry wins. It is easy to swap the two.
- A recursive `get` would hit Python's default limit of 1000 frames under deep nesting. The code uses a loop.
- `threading.local` follows threads. Tasks of `asyncio` share one thread, so they would share one transaction. An explicit transaction object or a `ContextVar` fits better there.
- A thread that ends with an open transaction loses its changes silently.
- Conflict detection keeps a version number for every key ever written, and deleted keys keep theirs. A long-running store needs a rule for removing old versions.
- A shared "broken" flag may only be set, never cleared, by a failing commit. Otherwise an early failure in one thread hides a half-finished commit in another.
- On macOS, `fsync` does not force the drive to empty its own cache. A real product would use `F_FULLFSYNC` there.

**How to say it in the interview:**

1. "Let me confirm the rules. A child commit goes to its parent, and an error is raised when nothing is open."
2. "Copying the store at `begin` is correct but costs $O(n)$. I will store only the changes of each transaction."
3. "Deletes need a marker, because a missing entry means 'look further down'." I write the class in about 15 minutes.
4. I run the given example, a delete inside a nested transaction, and a parent rollback after a child commit.
5. "Reads cost $O(1 + d)$ here. An undo log makes them $O(1)$, and rollback then costs $O(k)$."
6. "For threads, each thread keeps its own open changes, and one lock guards the final merge. For blobs on disk, I move to per-key locks in sorted order and a write-ahead log."

**What the tests cover:** The source example passes as given. All three in-memory classes run the same 250 random scripts against the full-copy model, and the threaded class also runs random two-thread interleavings against a replay model. For the disk class, the tests fail every rename, `fsync` and file removal of one commit in turn, once as an I/O error and once as a simulated crash. They cannot check a real power loss. They also do not check that two readers of one key overlap.
