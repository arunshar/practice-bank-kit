# p105: Linked list with concurrent insert, delete and read, solution

**Clarifying questions:**

- What are the signatures? Does `insert` take a position, or is the list sorted?
- Does `delete` remove one match or all matches?
- What does `read` return: one item, or the whole list at one moment?
- Must each call look atomic, or is a slightly stale traversal acceptable for `read`?
- What is the mix of reads and writes, how long is the list and how many threads are there?

**Brute force:** Put one lock around the whole list and hold it for the full call (`OneLockList`). It is correct, because calls run one at a time. An `insert` at position $i$ costs $O(i)$, and `delete` and `read` cost $O(n)$. All of that time is spent under the one lock, so no two calls overlap. Start here, say that it is correct, and then ask whether finer locking is wanted.

**Optimal approach:** Give every node its own lock and walk hand over hand (`SharedList`). A thread takes the lock of the next node before it releases the lock it holds. A head sentinel means that the first real node needs no special case, and a tail sentinel removes the `None` tests.

The key insight is that a thread always holds at least one lock while it moves, so no thread can pass another. Calls therefore take effect in the order in which they take the head lock. This order is the proof that each call looks atomic:

1. A call that took the head lock before a `read` stays ahead of it, so the `read` sees its change.
2. A call that took the head lock after the `read` stays behind it, so the `read` does not see its change.
3. The moment of taking the head lock lies inside the call, so the order also respects real time.

**Why it is optimal:** The work per call is as low as a plain singly linked list allows. Reaching position $i$ means following $i$ links, and `read` must output all $n$ values, so it needs $\Omega(n)$ time. Finding a value in an unsorted list can require looking at all $n$ items. The concurrency is not the best possible. Lazy and lock-free lists let threads pass each other, at the price of harder proofs. Hand over hand is a sound choice for a 45 minute round, because its correctness fits in a few sentences.

**Complexity:** `insert(value, i)` takes $O(i)$ time and $i+1$ lock acquisitions. `delete` and `read` take $O(n)$ time and $O(n)$ lock acquisitions, not counting waiting. The list uses $O(n)$ space with one lock per node. `read` also returns $O(n)$ space.

**Variants:**

- **One lock for the whole list:** `OneLockList` is shorter and easier to check. It pays for one lock per call, and `SharedList` pays for one per node visited. Every call waits for every other call, even two inserts at the front and at a far position.
- **One lock per node:** A call that is busy far down the list does not stop a call that finishes before that place, as long as no other call is waiting between them. It does stop every later call that needs to get past it. Each waiting call holds the lock behind it, so a queue of `read` calls grows back toward the head and can then block inserts at the front too. The list behaves like a single-lane road, so one slow `read` at the front delays everyone behind it.
- **Which is faster:** It depends on the workload. On standard CPython only one thread runs Python code at a time, so extra locks are mostly overhead. Per-node locks can help when comparisons wait on something, or in C++ and Java on many cores. Measure before you claim a speedup.

**Follow-ups:**

1. **Why does each insert or delete hold these locks?** A node's lock guards its `next` pointer. `insert` changes only the predecessor's pointer, so it needs only the predecessor's lock. Nobody else can change that pointer, because every change to it needs the same lock. `delete` needs the predecessor, whose pointer it changes, and the victim. The victim's lock shows that no thread is standing on it. Without it, another thread could insert after the victim, and that insert would be lost when the victim is unlinked.
2. **Contention and safety under load:** Safety does not depend on the number of threads, because the rules above do not use timing. Contention is concentrated at the head, since every call starts there. `threading.Lock` promises no waiting order, so a thread could in theory wait a very long time. A long list with many writers may need a different structure, such as a hash map beside the list or several separate lists.
3. **One lock compared with per-node locks:** See the variants above. I would ship the single lock unless a measurement showed that threads spend real time waiting for it.
4. **Why is there no deadlock?** Every thread takes locks from front to back. Nodes never change their relative order, and a new node goes between two neighbors. A cycle of waiting threads would need some thread to wait for a lock that lies behind one it holds.
5. **How would you test it?** First, compare single-threaded runs with a Python list. Second, run small random concurrent histories and search for a one-at-a-time order that explains every result. Third, stress it with many threads and check the invariants afterwards: no lost value, no duplicate and no stuck thread. Slow comparisons widen the race windows. Fourth, pause a comparison inside one call and check what other calls can do. Passing tests do not prove that there is no race, so the lock argument still matters.
6. **Mostly reads:** Use copy-on-write. Writers take one lock, build a new copy of the data and then publish it with a single reference assignment. Readers load the reference and walk an unchanging structure with no lock. A read still costs $O(n)$, and a write now costs $O(n)$ too. Read-write locks per node are another option, but writers still queue along the chain.
7. **Without locks:** Harris's list uses compare-and-swap. A delete first marks the victim's `next` pointer, which stops inserts after it, and then unlinks the node. Python has no public compare-and-swap. In C++ the hard part is deciding when a node may be freed, which needs hazard pointers or epoch-based reclamation.

**Pitfalls:**

- Releasing the current lock before taking the next one. Another thread can then change the link in between.
- Locking only the predecessor in `delete`.
- Forgetting to release locks when a comparison raises or an index is out of range. Use `try` and `finally`.
- Checking the length first and inserting later. The length can change between the two steps.
- Reading without locks and calling the result a snapshot.
- Calling back into the list from `__eq__`, which can deadlock because the locks are not reentrant.
- In C++, destroying a mutex that is still locked. Unlock the victim before you free it.

**How to say it in the interview:**

1. "I will fix the interface first: insert at a position, delete the first match, and read a snapshot, each atomic."
2. "The simplest correct design is one lock. Here it is, and its cost is that calls never overlap."
3. "To let calls overlap, I lock each node and move hand over hand, taking the next lock before I drop the current one."
4. "Insert holds the predecessor. Delete holds the predecessor and the victim. Here is the lost update that happens otherwise."
5. "Locks are always taken front to back, so there is no deadlock. Threads cannot pass each other, so the head lock gives the order of calls."
6. "I would test with a model, small concurrent histories and a stress run, and I would measure before choosing this over one lock."
