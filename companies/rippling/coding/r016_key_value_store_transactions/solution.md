# r016: solution

The source gives only a short summary, and part 3 is my guess for its missing end. The summary itself names a tombstone for deleted keys, so part 2 follows the approach that the summary describes.

**Clarifying questions:**

1. Can only one transaction be open at a time, or can they nest? I build the single version first and then nest.
2. What does "isolated" mean here? I assume that the permanent data does not change before `commit`.
3. What do `commit` and `rollback` do when nothing is open? I raise an error. Some versions print a message instead.
4. Is deleting a missing key an error? I treat it as no change.
5. Can a stored value be `None`? I allow it, and I use a private marker for "deleted" so the two never mix inside the store.
6. When transactions nest, does a child commit become permanent, or does it only reach the parent? I assume it only reaches the parent.

**Brute force:** `begin` copies the whole store, `rollback` puts the copy back, and `commit` drops the copy. Reads and writes stay $O(1)$ on average. However, `begin` costs $O(n)$ time and memory for $n$ keys, even when the transaction changes one key. The test file uses this version as its model.

**Optimal approach:** The key insight is that a transaction needs to store only what it changed. A deletion is also a change, so it needs an entry of its own.

- **Part 1 (`PlainStore`):** One dict holds the data. `delete` uses `pop(key, None)`, so a missing key raises nothing.
- **Part 2 (`SingleTransactionStore`):** A second dict holds the changes of the open transaction.
  - `set` writes into the change dict.
  - `delete` writes a tombstone there. A tombstone is a marker that says "this key is gone". Without it, `get` would continue to the permanent dict and find the old value.
  - `get` looks in the change dict first and then in the permanent dict. A tombstone counts as found, and it means `None`.
  - `commit` applies the change dict to the permanent dict, and a tombstone removes the key there. `rollback` drops the change dict.
- **Part 3 (`KeyValueStore`):** The single change dict becomes a list of change dicts, one for each open transaction.
  - `get` looks from the newest dict to the oldest one, and then in the permanent dict. The first hit decides.
  - `commit` merges the newest dict into the one below, and the newer entry wins. Tombstones move up too, because the parent must still hide older values.
  - `rollback` removes the newest dict.

**Why it is optimal:** In part 2, `get` looks into at most two dicts, and `set` and `delete` touch one. Every call needs at least constant time, so expected $O(1)$ cannot be improved by more than a constant factor. `commit` costs $O(k)$ for $k$ changed keys. At least one earlier `set` or `delete` paid for each changed key, so a run of $m$ calls without nesting takes $O(m)$ expected time in total. I do not claim that the nested version is optimal, because its reads get slower with depth. Variant 2 fixes that.

**Complexity:** Let $d$ be the number of open transactions and $k$ the number of keys that the closing transaction changed. All dict costs are averages.

| Operation | `SingleTransactionStore` | `KeyValueStore` | `DeepNestingKeyValueStore` |
|---|---|---|---|
| `get` | $O(1)$ | $O(1 + d)$ | $O(1)$ |
| `set`, `delete` | $O(1)$ | $O(1)$ | $O(1)$ |
| `begin` | $O(1)$ | $O(1)$ | $O(1)$ |
| `commit` | $O(k)$ | $O(k)$ | $O(\min(k, k_p))$, where $k_p$ is the parent's count |
| `rollback` | $O(1)$ plus freeing the dict | $O(1)$ plus freeing the dict | $O(k)$ |

Extra memory is one entry per changed key per open transaction. CPython frees a dropped dict in $O(k)$, so the $O(1)$ for `rollback` counts only our own steps. The outermost `commit` of the last class has the same freeing cost.

**Variants:**

1. **One commit closes everything (`commit_all`):** Apply the change dicts to the permanent dict from the oldest to the newest, and then clear the list. The newest change of a key is applied last, so it wins. The cost is the total number of entries in all open change dicts. Ask which rule the interviewer wants, because the two commit rules give different results after a later `rollback`.
2. **Reads under deep nesting (`DeepNestingKeyValueStore`):** One dict always holds the current view, so `get` is a single lookup. Each transaction keeps an undo log, which maps a key to the value it had when the transaction began. The log records only the first change of a key. `rollback` writes the old values back. `commit` merges the child's log into the parent's log, and the parent's entry wins because it is older. The code copies the smaller log into the larger one.
3. **Many threads (`ThreadSafeKeyValueStore`):** Each thread has its own list of change dicts through `threading.local`. Those dicts are private, so they need no lock. One lock protects the permanent dict, and a thread holds it only for one base read or for the final merge. A global lock from `begin` to `commit` would also be correct, but then only one transaction could run at a time.
   - **Conflicts:** With `detect_conflicts=True`, each transaction remembers the version of every key that it read from the shared store. The outermost `commit` checks those versions and publishes under the same lock hold. If a version moved, it raises `ConflictError` and the caller retries.
   - **Why the undo log does not fit here:** It writes uncommitted values into the shared view, so other threads would see them.

**Follow-ups:**

1. **Cost of each operation:** The table above gives the costs. The nested `get` checks every open transaction in the worst case. A key that moves up through $d$ levels is copied $d$ times by the commits. If reads matter more than rollbacks, I switch to the undo log of variant 2.
2. **Why not copy the store at `begin`:** The copy costs $O(n)$ even for a transaction that changes one key, and each nested level holds one more full copy. It is still a good choice for a tiny store, because it needs no tombstone. It is also a good test model.
3. **Isolation level:** The threaded version gives read committed. Other threads see a commit all at once, and they never see open changes.
   - **Lost update:** By default, two threads can both read `n = 1`, both write 2, and lose one update.
   - **Changing reads:** Two reads of one key in the same transaction can differ when another thread commits in between.
   - **With conflict detection:** A transaction that commits behaves as if it ran alone at its commit moment, because all its reads were still current. A transaction that will fail can still see a mixed state before it fails.
4. **Surviving a crash:** I would add a write-ahead log. The outermost `commit` first appends one record with all its changes and a checksum to a file, and then calls `fsync`. Only then does it change the dict in memory and report success. On restart, the store replays the complete records in order and ignores a broken record at the end. A snapshot from time to time keeps the log short. I did not code this.
5. **Several transactions in one thread:** I would let `begin()` return a transaction object that owns its change dict and has its own `get`, `set`, `delete`, `commit` and `rollback`. The state then belongs to the client's object and not to the thread. This also works for `asyncio`, where many tasks share one thread. The conflict check of variant 3 stays the same. I did not code this.
6. **Testing:** I run random scripts of calls against the full-copy model and compare every key after every step. I add fixed cases for a delete inside a transaction, a parent rollback after a child commit, falsy values and a close with nothing open. For threads, I choose the order of the steps from the test, so that a failure repeats.

**Pitfalls:**

- Many candidates forget the tombstone. The deleted key then reappears from the permanent dict.
- `if value:` or `if value is None:` is a wrong test for "found". Use `in`, because 0, the empty string and `None` are real values.
- `if self._changes:` is a wrong test for "a transaction is open", because an open transaction with no changes has an empty dict. Use `is not None`.
- `None` as the tombstone fails when a caller stores `None`. A private `object()` compared with `is` is safe.
- A tombstone must never be written into the permanent dict. It would stay there forever and use memory.
- A child commit must go to the parent. If it goes to the permanent store, the parent can no longer undo it.
- With undo logs, the parent's older entry wins. With change dicts, the child's newer entry wins. It is easy to swap the two.
- A recursive `get` would hit Python's default limit of 1000 frames under deep nesting. The code uses a loop.
- `threading.local` follows threads. Tasks of `asyncio` share one thread, so they would share one transaction.
- A thread that ends with an open transaction loses its changes silently.
- Conflict detection keeps a version number for every key ever written, and deleted keys keep theirs. A long-running store needs a rule for removing old versions.

**How to say it in the interview:**

1. "I will start with the plain store, run it, and then add one transaction. First, what should commit do when nothing is open?"
2. "Copying the store at `begin` is correct but costs $O(n)$. I will store only the changes of the transaction."
3. "A delete needs a marker, because a missing entry means 'look in the permanent data'." I write part 2 and run a delete, a rollback and a commit.
4. "For nesting, the one change dict becomes a list. A child commit merges into its parent, and only the outermost commit is permanent."
5. I run a parent rollback after a child commit, because that case catches a common bug.
6. "Reads now cost $O(1 + d)$. An undo log makes them $O(1)$, and rollback then costs $O(k)$. For threads, each thread keeps its own changes, and one lock guards the final merge."

**What the tests cover:** All four examples pass. The single-transaction store runs 300 random scripts against the full-copy model, and the three nested stores run the same 250 scripts. The threaded store also runs random two-thread interleavings against a replay model. Costs are checked by counting hash calls, so no test measures time.
