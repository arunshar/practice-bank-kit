# d016: First unique restaurant in an order stream, solution

**Clarifying questions:**

- What should `showFirstUnique()` return when no restaurant has exactly one order? I will use -1 unless you prefer something else.
- What type is a restaurant ID, and can it be negative? A negative ID could be confused with -1.
- Does unique mean one order since the start, or one order inside a recent time window?
- Does reading the answer remove it from the structure?
- Is every `add` a new order, or can the same order be delivered twice?
- Will several threads call these methods, and will the stream ever end?

**Brute force:** Keep the whole history in a list. To answer, take each ID in arrival order, count it across the history, and return the first one with a count of one. With $n$ orders so far, `add` takes $O(1)$ and `showFirstUnique()` takes $O(n^2)$. A map of counts lowers the read to $O(n)$, because one pass over the arrivals is enough. That is still slow when reads are frequent.

**Optimal approach:** Each restaurant is in one of three states: never seen, seen once, or repeated. It moves forward through these states and never moves back. The only IDs that matter for the answer are those in the middle state.

Keep those IDs in a doubly linked list in arrival order, so the answer is the head of the list. A map goes from each ID to its record:

- A missing key means that no order has arrived.
- A list node means exactly one order.
- `None` means two or more orders.

The first order appends a node at the tail. The second order finds the node through the map, removes it, and stores `None`. Later orders change nothing. Removal from the middle of a doubly linked list takes constant time because the node knows both neighbors. It also leaves the other nodes in their original order.

The key insight is that the exact count is not needed. One map with three states replaces a count map plus a separate node map.

The code uses a sentinel, which is one extra node that joins the tail to the head. It removes the special cases for an empty list and for the first and last nodes.

**Why it is optimal:** Both operations take constant expected time, and no operation can take less than constant time. Memory also cannot shrink in general. Suppose that IDs come from a set of $U$ restaurants and that answers must be exact.

- Any combination of the three states can be reached, so there are $3^U$ combinations.
- To learn the state of one ID $x$, give every other ID two more orders and then read the answer. It is $x$ only if $x$ was seen once.
- If the answer is -1, add $x$ once and read again. The answer is $x$ only if $x$ was never seen.
- So two different combinations give different answers for some future calls, and they need different memory contents.

An exact structure therefore needs at least $U \log_2 3$ bits, which grows linearly with $U$. The map also uses linear space, although it spends many more bits per ID.

**Complexity:** `add` takes $O(1)$ expected time, because it uses a hash map. `showFirstUnique()` takes $O(1)$ time in the worst case. The space is $O(d)$ for $d$ distinct IDs, and it does not depend on the number of orders.

**Variants:**

1. **One lock (`ThreadSafeFirstUnique`):** Every method holds the same lock from start to end. The calls then run one after another, so the single-thread argument still applies. The time bounds stay the same, apart from the wait for the lock.
2. **Striped locks with lazy removal (`LowContentionFirstUnique`):** The IDs are divided over 16 stripes, and each stripe has its own lock and map. The first order creates an entry with a flag `is_unique` and appends it to a shared queue under a short queue lock. The second order only sets the flag to `False`. A reader holds the queue lock and drops repeated entries from the head until it finds a unique one. Each entry is dropped at most once, so a read takes $O(1)$ amortized time, but a single read can take $O(d)$.
3. **Freeing records (`ReclaimableFirstUnique`):** `retire` deletes the `None` mark of a repeated ID after the caller promises that the ID will not return. It takes $O(1)$ expected time. It refuses to delete a restaurant that still has one order, because that restaurant can still be the answer.

**Follow-ups:**

1. **Does the stored information grow without limit, and what can be freed?** It grows with the number of distinct IDs, and it does not grow with the number of orders.
   - The list node can be freed at the second order, and the code does that.
   - The mark for a repeated ID must stay in an endless stream. If I drop it, the next order for that ID looks like a first order, and the structure reports a wrong answer.
   - I can drop the mark only when the contract says that the ID will not come back. A closed restaurant whose ID is never reused is one example.
   - Restaurant IDs form a fairly small set, so the full map may simply fit in memory. If IDs are dense integers, two bits per ID can hold the state, and only the unique IDs need nodes.
   - If the product accepts a changed question, such as unique in the last 24 hours, old orders can expire. That needs the recent orders or their timestamps, and an ID can then become unique again.
   - A Bloom filter for the repeated IDs saves memory but gives up exact answers. A false positive hides a restaurant that is really unique.
2. **How do you support concurrent `add` calls?** I start with one lock, because the check and the update must happen as one step. Without it, two threads can both see a new ID, and both append it.
   - One lock is easy to prove correct, and its critical section is a few pointer changes. I would measure it before I replace it.
   - If the lock is a bottleneck, I use variant 2. Two orders for the same ID meet at the same stripe lock, so exactly one of them is first. Repeated orders never touch the queue lock.
   - Arrival order is the order of the appends to the queue. If two first orders overlap in time, either order is valid.
   - A read is correct at the moment it sees `is_unique` as true. Every earlier entry was already repeated, and a repeated ID never becomes unique again.
   - The lock order is stripe first and queue second. A reader takes only the queue lock, so there is no cycle and no deadlock.
   - The cost is that repeated entries stay in the queue behind a unique head. The queue still holds at most one entry per distinct ID.
   - In standard CPython, the global interpreter lock lets one thread run Python code at a time, so striping gives little speedup there. The design matters in Java or C++. In those languages the flag must be a volatile or atomic field, because it is written under one lock and read under another.
   - Across several machines, I would send all orders for one ID to the same partition. A global first then needs a sequence number per order, and a merge step takes the smallest sequence number among the partition heads.

**Pitfalls:**

- Do not delete the map entry at the second order. The third order would then look like a first order.
- Do not use a singly linked list with a pointer to the node itself. Removal needs the previous node.
- An ordered map is a fair shortcut. In Python, `OrderedDict` can hold the unique IDs, and `next(iter(d))` gives the head. A plain `dict` also keeps insertion order, but reading its first key after many deletions at the front skips the deleted slots again. In my run, 40,000 rounds of read and delete took 0.227 seconds with `dict` and 0.006 seconds with `OrderedDict`. Doubling the size made the `dict` about four times slower.
- With a queue and lazy removal, use a loop to drop repeated heads. A single `if` fails when two repeated IDs are next to each other.
- Reject negative IDs, because -1 already means that there is no answer. In Python, `True` is also an `int`, so check for it.
- Test a head that becomes repeated, an empty structure, a tail that is removed before the next append, and a third order.
- Passing thread tests do not prove that locking is right. I removed the reader's lock in variant 2 as an experiment, and the tests still passed on CPython 3.14. Two readers could still drop two entries after checking only one, so the lock is needed and the argument above has to carry the proof.

**How to say it in the interview:**

1. "I want to confirm three points. I return -1 when nothing is unique, unique means one order since the start, and reading does not remove the answer."
2. "I could recount the history on each read, but that gets slower as the stream grows."
3. "A restaurant is new, seen once or repeated, and it only moves forward. I need arrival order only for those seen once."
4. "I keep those in a doubly linked list, and a map takes me from an ID to its node. The first order appends, the second removes, and later orders do nothing."
5. "Both operations take constant time. I will trace 7, 4, 7, 4, 7 and check the empty case."
6. "The mark for a repeated ID has to stay unless the ID can never return. For threads I start with one lock, and then I can describe striped locks with lazy removal."

**Practice:** The source names LeetCode 1429 (First Unique Number) as the same problem.
