# n024: solution

Only the title of this question was available, so ask the clarifying questions before you write code. The answer to the first one changes the behavior.

**Clarifying questions:**

- Does `commit` close the innermost transaction or all of them? I assume the innermost one.
- Does `count` see changes that are not committed yet? I assume it does, just like `get`.
- What do `get` on a missing key and `rollback` with nothing open return? I assume `None` and an error.
- Can `None` be a value? I assume it cannot, because it already means "missing".
- Is there one thread, and is memory enough? I assume yes to both.

**Brute force:** Copy the whole dictionary at each `begin`, and scan all values in `count`. Rollback puts the copy back, and commit drops it. With $n$ keys, `begin` and `count` cost $O(n)$ each, and $d$ open transactions use $O(nd)$ memory. This version is short and easy to trust, so the tests use it as the reference.

**Optimal approach:** Keep one dictionary with the current state, and write to it directly. Add two structures.

1. A second dictionary maps each value to the number of keys that hold it.
2. A stack holds one undo log per open transaction. A log maps a key to the value it had just before that transaction first changed it. A private marker records that the key was absent.

The key insight is that rollback needs only the first old value of each key. Later writes in the same transaction do not matter, because rollback jumps back to the start.

- **Rollback:** Pop the top log and restore each key in it.
- **Commit:** Pop the top log and merge it into the parent's log. When both logs hold a key, keep the parent's record, because it is older. With no parent, drop the log.
- **Counts:** One helper, `_replace`, makes every change to the data. It lowers the count of the old value and raises the count of the new one. Rollback uses the same helper, so the counts are restored without any log of their own.

The merge loops over the smaller of the two logs. This choice matters when a large log is committed upward through many levels.

**Why it is optimal:** `get`, `set`, `delete`, `count` and `begin` each do a constant number of dictionary or list steps, and no operation can do less than constant work. The cost of rollback is paid for by earlier writes, because each write adds at most one record and a rollback removes each record it reads.

Commit has a similar argument. Suppose a merge moves $s$ records and $t$ of them are duplicates.

- If $t > s/2$, the $t$ destroyed records pay for the merge, and each record is destroyed only once.
- Otherwise, the merged log has at least $1.5s$ records. A surviving record therefore sits in a log that is at least 1.5 times larger than its old one. This can happen $O(\log W)$ times per record when there are $W$ writes.

So $W$ writes cause $O(W \log W)$ merge work in total. I claim this as an upper bound, and I do not claim that it is the best possible for commit.

**Complexity:** Here $k$ is the number of distinct keys changed in the closing transaction, and $p$ is the number recorded in its parent. Dictionary costs are expected and amortized.

| Operation | Time |
|---|---|
| `get`, `set`, `delete`, `count`, `begin` | $O(1)$ |
| `rollback` | $O(k)$ |
| `commit` with a parent | $O(\min(k, p) + 1)$ |
| `commit` of the outermost transaction | $O(k)$, to free the log |
| `commit_all` | $O(d + r)$ for $d$ open transactions with $r$ records in total |

Memory is $O(n + d + r)$.

**Variants:**

- **Commit closes everything:** `commit_all` clears the stack of logs. The data and the counts are already right, so nothing else changes.
- **Text commands:** `run_commands` checks the command name and the number of arguments, calls the store, and turns `NoTransactionError` into the printed text. The rules stay in the class, and the text format stays in the function.
- **Another design, layers:** Each transaction can hold its own small dictionary of new values, with a marker for deletes. Each layer also needs a dictionary of count changes. Rollback then drops one layer, but `get` and `count` may search all $d$ layers. I prefer the undo log because reads are usually more common than rollbacks.

**Follow-ups:**

1. **Cost:** The table above gives the times. A transaction uses memory for the keys it changed, and the size of the store does not matter.
2. **Many threads:** The simplest correct answer is one lock held from the outermost `begin` to its end, so transactions run one at a time. A lock around each single call is not enough, because another thread could then read or change uncommitted data. It would also share the same stack of logs.
3. **Crash safety:** Append the changes of the outermost transaction to a log file, followed by a commit record, and call `fsync` before reporting success. On restart, replay only the transactions that have a commit record. Write a snapshot from time to time so that the log can be cut short. Inner commits need no disk write.
4. **Separate clients:** Give each client its own private layer of changes over the committed state. Store a version number for each key, and record the version of every key that a client reads. At commit time, take a lock, check that those versions are unchanged, and then apply the writes. A client whose check fails must retry. `count` needs care, because it reads many keys at once. A version number for each value's count can cover it.
5. **Listing keys:** Replace each count with a set of keys. `_replace` removes the key from one set and adds it to another. The count becomes the size of the set. The time per write stays $O(1)$, and the extra memory is $O(n)$.
6. **Testing:** Run random operations on this class and on the brute force version, and compare every `get` and every `count` after each step. Then add named tests for a new key, a deleted key, and a child commit followed by a parent rollback.

**Pitfalls:**

- A key created in a transaction must vanish on rollback. If the log stores `None` for "absent" and does not treat it specially, the key comes back with a `None` value.
- Logging every write, and then restoring in forward order, ends on a middle value. Logging only the first touch avoids this.
- Letting the child's record overwrite the parent's record during commit breaks a later rollback of the parent.
- Restoring the data but forgetting the counts is the most likely bug here. A single helper for all changes prevents it.
- A test such as `if old:` treats `0` and an empty string as missing. Compare with the marker by using `is`.
- An unhashable value can fail after the old value was already removed. The code checks both hashes first.
- Counts that reach zero should be removed, or the dictionary grows with every value ever seen.

**How to say it in the interview:**

1. "I want to settle the meaning first. I assume commit closes one level, and a parent rollback still undoes a committed child."
2. "The simple version copies the store at begin and scans for count. Both cost time in proportion to the store, so I will use it only as a test reference."
3. "I will keep one live dictionary, a dictionary of counts, and one undo log per transaction. Each log holds the first old value of each key."
4. "All changes go through one helper, so the counts stay correct during set, delete and rollback."
5. "On commit I merge the child's log into the parent's log, and the parent's record wins because it is older."
6. "I will trace a child commit followed by a parent rollback, with one new key and one changed key. Then I will state the costs and talk about threads and crash safety."
