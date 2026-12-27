# k036: Solution

**Clarifying questions:**

1. Is a record one value, or a set of fields?
2. May anyone change a key that nobody has locked?
3. Can a user lock a key that does not exist yet?
4. What does a second `lock` by the holder return, and how many `unlock` calls does it need?
5. Does a delete remove the lock?
6. Should a busy `lock` fail at once, or wait?
7. Do locks expire, and is there one thread or many?

The answers we use are in the Assumptions section of `question.md`.

**Brute force:** Keep a log of every successful call. To answer a new call, replay the log and work out the value and the holder of the key. A call costs $O(n)$ after $n$ logged calls, and the log grows without limit. The test file uses this as its reference.

**Optimal approach:** Keep two maps. The first maps a key to its value. The second maps a key to the user who holds its lock, and it lists locked keys only. One rule then covers every change: a user is blocked when the key has a holder and the holder is someone else. `set_by_user`, `delete_by_user` and `lock` all apply that rule. `delete_by_user` and `lock` also require the record to exist. `unlock` requires the caller to be the holder. A delete removes the entry from both maps, so a lock never outlives its record.

Each key is in one of three states: missing, free or locked by one user. Say these states aloud and name the call that moves between each pair.

**Why it is optimal:** Each call does a fixed number of map lookups and writes, whatever the number of keys. No asymptotic improvement over a constant number of steps exists. The memory holds one entry per record and one per locked key, which is the data that later calls can ask about.

**Complexity:** Each call takes expected $O(1)$ time, ignoring the cost of hashing the strings. The space is $O(k)$ for $k$ records.

**Variants:**

1. **Re-entrant lock:** Add a count per locked key. `lock` by the holder raises it and `unlock` lowers it. The key is free at zero. Delete must clear the count, or an old count stays behind. Each call stays $O(1)$.
2. **Wait queue:** Keep an ordered set of waiting users per key. It gives $O(1)$ append, membership test and removal from the front. `unlock` hands the lock straight to the front user, so a newcomer cannot jump the line. Delete clears the line. `waiting` costs $O(w)$ for $w$ waiting users.
3. **Expiry:** Store the first time at which the lock is free. Check it when a call touches the key, and drop the lock then. No background timer is needed. Calls stay $O(1)$. A lock on a key that nobody touches again stays in memory until a sweep removes it. A heap of end times gives such a sweep at $O(\log n)$ per lock.
4. **Many threads:** Guard both maps with one mutex, so that the check and the write happen as one step.

**Follow-ups:**

1. **Missing key:** `set_by_user` creates it, and the other three calls return `False`. Locking a missing key to reserve a name is also reasonable. It would let a lock exist without a record, and then delete needs a rule of its own.
2. **Double lock:** We return `True` and change nothing, so a retry after a lost reply is harmless. A re-entrant lock counts instead. It helps nested code, but a retry then adds a count that nobody releases.
3. **Unlock by a non-holder:** We return `False`. An administrator override should be a separate call with its own permission check and a log entry.
4. **Queues, re-entry, expiry:** See the variants. With waiting, two users can each hold one key and wait for the other key. This is a deadlock. Common fixes are a fixed order for taking keys, a timeout, or a search for a cycle in the graph of who waits for whom. Expiry also frees the locks of a client that crashed.
5. **Many threads:** Without a guard, two threads can both see a free key and both report success. One mutex is simple and correct. If it becomes a bottleneck, split the keys into shards with one mutex each. A read and write lock can help when reads dominate.
6. **Several servers:** Give each key to one shard, and let that shard decide its lock. Replicate the shard with a consensus protocol so that a failover does not lose locks. Use leases with expiry. A paused client can wake up after its lease ended and still try to write. A fencing token stops this: each grant gets a larger number, and the store rejects a write with an older number. In Redis, `SET key user NX PX ttl` takes a lease, and the release must compare the owner and delete in one script.

**Topics named by the source:** system design, hash map, state machine, access control and locking. The hint in the source was not available, so its content is unknown.

**Pitfalls:**

- Writing `owners.get(key) != user` as the test for "blocked" rejects every change to a free key.
- Deleting a record but keeping its lock blocks other users from creating the key again.
- Treating an empty string value as a missing record is wrong. Test for membership, not for truth.
- Letting `unlock` pass for any user defeats the lock.
- Releasing all of a re-entrant lock on the first `unlock` is a common bug.
- With expiry, the end time itself must count as free.

**How to say it in the interview:**

1. Restate the task: a key to record store, where a lock limits changes to one user.
2. Ask about free keys, missing keys, double lock, delete and waiting. State your choices if the interviewer has none.
3. Draw the three states of a key and the calls that move between them.
4. Name the two maps and the one "blocked" rule, then write the code.
5. Walk through one example with two users, including a failed `unlock` and a delete.
6. Say that each call takes constant expected time, then offer expiry, a queue or thread safety as next steps.
