# s053: Key-value store with snapshots and versioned reads (solution)

Only a one-sentence summary of this question was available, so the interface below is our reading of it. The source has no examples to check against. The listing also carries topic tags for multi-version concurrency control (MVCC) and versioning. MVCC means that a write adds a new version, so readers of an old version are not disturbed.

**Clarifying questions:**

1. How is a branch named? Does a write name a branch, or does it name a snapshot and return a new one? I support both styles.
2. Is a snapshot read-only? I assume that it is.
3. How often do snapshots happen compared with writes and reads? The answer decides how much work each call may do.
4. Can history really branch, or is one line of history enough? One line allows a simpler design.
5. What does a read return for an absent key, and can values change after they are stored? I return `None`, and I accept only strings, which cannot change.
6. Do I need deletes, release of old snapshots, a full view, or a difference between two snapshots?

**Brute force:** Copy the whole dictionary on every `snapshot` and every `branch_from`. Reads and writes take $O(1)$ expected time. Each copy takes $O(K)$ time and space for $K$ keys, so $S$ copies need $O(SK)$ space. With $10^5$ keys and $10^5$ snapshots, that is $10^{10}$ entries. The tests use this version as the reference model.

**A middle step:** Store only the changes since the parent snapshot, plus a pointer to the parent. A snapshot is then $O(1)$, but a read walks up the parent chain until it finds the key. A chain of $10^5$ branches makes one read cost up to $10^5$ steps. This version is worth naming in the interview, because its weakness leads to the final design.

**Optimal approach:** The key insight is that a snapshot needs no copy when the data under it can never change. So I keep each state as a tree of immutable nodes, and a state is just a pointer to a root.

- Each key gets a permanent number, called its slot, from one shared dictionary. The first key gets 1, the next gets 2, and so on.
- The tree is binary. To find slot 6, which is `110` in binary, read the bits from the lowest upward and stop at the leading 1. That gives the path 0, then 1. The node at the end holds the value.
- A write builds new nodes only along that path, and the new nodes point to the old subtrees everywhere else. The write returns a new root, and the old root still describes the old state. This technique is called path copying, and the structure is called persistent.
- A branch is one mutable root pointer. A snapshot saves the current pointer, and a new branch starts with a saved pointer.
- A delete writes `None` at the slot.

```text
slots: a=1, b=2, c=3        snapshot 0 = root R

    R (a)                   put("c", "9") on a branch
   /     \                       R' (a)
 (b)     (c)                    /      \
                       same (b) node   new (c="9")

Snapshot 0 still points at R, and the branch points at R'.
```

The invariant is that no node is ever changed after it is built. Earlier snapshots stay correct because nothing can write to them.

**Why it is optimal:** `snapshot` and `branch_from` take constant time, and no method can do asymptotically better than that. A read or write costs $O(\log K)$, and this cost does not depend on the number of snapshots or on the length of a branch chain. I do not claim that $O(\log K)$ is the smallest possible cost. The space is $O(\log K)$ nodes per write, while any correct store must keep at least the distinct values that its snapshots can still return.

**Complexity:** Let $K$ be the number of different keys ever written. Finding a slot in the dictionary adds $O(1)$ expected time.

| Operation | Time | New space |
|---|---|---|
| `put`, successful `delete` | $O(\log K)$ | $O(\log K)$ |
| `get`, `get_at` | $O(\log K)$ | none |
| `snapshot`, `branch_from` | $O(1)$, amortized for list and dictionary growth | $O(1)$ |
| `write_from` with $c$ changes | $O(c \log K)$ | $O(c \log K)$ |
| `items_at` | $O(K)$ | $O(K)$ |
| `diff` | $O(D)$ for $D$ positions that the two trees do not share | up to $O(D)$ |

With $10^5$ keys, a path has at most 17 nodes, because $2^{17} > 10^5$. A production version would use nodes with 32 children, which makes the path at most four nodes deep but copies wider nodes.

**Variants:**

1. **Write straight from a snapshot:** Start at the snapshot's root, apply each change, and save the final root under a new id. All input is checked first, so a bad change leaves nothing behind.
2. **Full view:** Walk the tree and turn each slot back into its key through a list. The walk also visits slots of deleted keys, so it is linear in keys ever written and not in keys present.
3. **Difference:** Walk both trees together. When both sides are the same node object, the whole subtree is equal and is skipped. After $w$ writes since a common snapshot, $D$ is $O(w \log K)$, so a small change gives a cheap difference.
4. **Release:** Remove the saved root. Python frees a node when nothing points to it any more. Nodes that another snapshot or branch shares stay alive.
5. **No branching:** Keep one list per key with pairs of (first snapshot id that sees the value, value). A write goes under the id of the next snapshot. A read at snapshot $s$ takes the last pair with an id of at most $s$, and binary search finds it. For $v$ stored versions of the key, `get_at` takes $O(\log v)$, and `put`, `get` and `snapshot` take $O(1)$ expected amortized time. This breaks with branches, because a smaller id is then not always an ancestor.

**Follow-ups:** The answers here are designs, and `solution.py` does not implement them.

1. **Threads:** Nodes never change, so a reader that holds a root needs no lock while it walks. Writers to one branch need a lock around "read root, build new root, store root", or a compare-and-swap on the root pointer with a retry. The slot dictionary and the id counter are shared by all branches, so they need their own small lock.
2. **Merge:** Remember the snapshot that the branch started from as the base. Compute `diff(base, ours)` and `diff(base, theirs)`. A key that only one side changed takes that side's value. A key that both sides changed to different values is a conflict, and the caller must choose a rule. For more complex histories, the base is a common ancestor of the two branches.
3. **Transactions:** Each transaction starts from the newest committed root and writes to a private branch. At commit, compare its written keys with the keys that others committed since its start. If they overlap, abort and retry. This rule is snapshot isolation, and it still allows write skew, where two transactions read the same data and write different keys. Serializable behavior also needs a check on what each transaction read.
4. **Cheaper writes:** Copy a node only once between snapshots. Give each node an owner tag, and let the branch change nodes with its own tag in place. A snapshot hands the branch a new tag, so later writes copy again. Another choice is a plain dictionary of recent writes that is folded into the tree at the next snapshot.
5. **Memory:** Each write keeps up to $\lfloor \log_2 K \rfloor + 1$ new nodes for as long as some root can reach them. Releasing snapshots frees them. Slots and key names are never freed here, so a workload with endless new keys grows forever. The fix is to rebuild with fresh slots, or to use a hash trie that removes empty nodes.
6. **Range scans:** Slots follow insertion order, so this tree cannot scan by key. Use a balanced search tree or a B-tree ordered by key with the same path copying. A scan of $r$ keys then takes $O(\log K + r)$.
7. **Disk:** Append each change to a write-ahead log before acknowledging it, and log snapshot and branch creation as well. Recovery replays the log. A copy-on-write B-tree on disk fits well, because new pages are written first and one root pointer is then switched.

**Pitfalls:**

- Copying a dictionary per snapshot passes small tests and fails on memory.
- A stored list or dictionary would let a caller change an old snapshot from outside. Accept immutable values, or copy them at the boundary.
- `if value:` treats the empty string as absent. Compare with `None`.
- A negative id reads from the end of a Python list, and `True` acts as 1. Check ids before use.
- Ids based on the number of stored snapshots repeat after a release. Use a counter that only grows.
- In the version with no branches, a write belongs to the next snapshot id and not to the last one.
- Using the per-key binary search with branches returns values from unrelated branches.

**How to say it in the interview:**

1. "Let me fix the interface first. I will have branches with a current state, and snapshots that are read-only."
2. "The simple version copies the dictionary at each snapshot. It is correct, but it costs all keys every time."
3. "If I only store changes and a parent pointer, snapshots are free, but reads walk a long chain."
4. "If the data under a snapshot never changes, a snapshot can be one pointer. So I use a tree with immutable nodes, and a write copies only one path."
5. "Reads and writes are logarithmic in the number of keys, and snapshot and branch are constant."
6. "I will test two branches from one snapshot, a delete, and an old read after many writes. If you never need branches, I would switch to a version list per key with binary search."
