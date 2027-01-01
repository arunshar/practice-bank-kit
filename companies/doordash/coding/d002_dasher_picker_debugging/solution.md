# d002: Debugging round: dasher picker and load balancer (solution)

**Clarifying questions:**

1. Does a pick remove the dasher, or does the dasher stay in the pool? The reports contain both versions.
2. Which extension belongs to this version: consistent hashing, a weighted draw, or a pull request discussion?
3. What should an empty pool return?
4. Must every operation keep its current running time?
5. After a removal, may the rotation of the others change?
6. Is the class called from several threads?
7. For the ring, do you want virtual nodes in code or only in discussion? Ask this early, because one candidate got a mixed signal.

**Brute force:** Keep a plain list of dashers. `remove` searches the list and shifts the tail, which costs $O(n)$. This version is easy to trust, so the tests use a list with the same slot rule as their reference. For routing, `hash(key) % n` is the simple choice. It moves most keys whenever $n$ changes.

**Optimal approach:** Do not edit line by line. First write down the invariants, and then check each method against them.

1. The slots are exactly $0..n-1$.
2. `slot_of[d] == s` holds exactly when `dashers[s] == d`.
3. The cursor is a valid slot, or it is 0 when the pool is empty.

The key insight is that removal needs only one move. The last entry fills the gap, so the slots stay contiguous. That move changes two maps and may leave the cursor past the end. Check all three updates, because `adjust_key` in the starter file leaves out two of them.

The source names these typical planted bugs. The third column says how `buggy_starter.py` shows each one.

| Reported bug | Invariant or rule it breaks | In the starter file |
|---|---|---|
| Fields are used before they are set | All fields must exist before `add` runs | The constructor calls `add` before it creates `_slot_of` |
| `size` and `size - 1` are mixed up | The last slot is $n-1$ | `adjust_key` reads slot `len(...)`, which does not exist |
| The moved entry keeps its old index | Invariant 2 | `adjust_key` never updates `_slot_of` for the moved dasher |
| The index advances before the bound check | Invariant 3 | `pick` advances first and compares with `>` |
| The map has the wrong type or is immutable | The state must be mutable and private | The service keeps its map at class level, so all services share it |
| The random source is seeded in the loop | One generator per object | `DasherMap.pick` creates `Random(42)` on every call |

The starter file also holds bugs that this bank added:

- `adjust_key` does not repair the cursor when the last slot disappears.
- `slots()` returns the live map, so a caller can damage it.
- An unchecked empty pool raises `KeyError` or `ZeroDivisionError`.
- `randint(0, n)` includes `n`, which is not a slot.
- `take()` fails when the drawn dasher is already last. It writes the removed dasher back into the map.
- The service never clears `_available`, so a dasher can work only once.
- The service helper `_adjust_map` fails when the gap is the last slot. Its use of `len(...)` is correct there, because the entry was already popped. Replacing it with `len(...) - 1` by reflex adds a new bug.
- The service holds the lock during the remote call, records a delivery with no dasher, and loses the dasher when the call fails.
- `TrafficRouter` advances its cursor by one even when it skipped a pod. The neighbor of a dead pod then gets double traffic. It also returns a pod that is down when all are down.

**Task 2, the ring:** Hash every node to several points on a circle and sort the points. A key belongs to the first point at or after its own hash, and it wraps to the first point at the end. A binary search finds that point. A new node takes only the keys that fall just before its own points, so no key moves between two old nodes.

```python
def add_node(self, node):
    self.points.extend((h(f"{node}#{i}"), node) for i in range(self.virtual))
    self.points.sort()

def get_node(self, key):
    if not self.points:
        return None
    i = bisect_left(self.points, (h(key),))
    return self.points[i % len(self.points)][1]
```

These are the lines to practice until you can type them within five minutes.

**Why it is optimal:** Each operation of the picker does a constant number of dictionary steps. Any operation needs at least constant time, so $O(1)$ (expected, because of hashing) cannot be improved in growth rate.

For the ring, consider a balanced system that grows from $n$ to $n+1$ nodes. The new node must end with about $1/(n+1)$ of the keys, and it starts with none. So at least that share must move in any balanced scheme. The ring moves only keys that go to the new node, and the expected share is $1/(n+1)$. The ring therefore meets this bound in expectation.

**Complexity:** Let $n$ be the number of dashers or nodes and $v$ the virtual nodes per node.

| Part | Time | Space |
|---|---|---|
| `DasherPicker`, `DasherMap`, `FairDasherPicker`, service (each operation) | $O(1)$ expected | $O(n)$ |
| `WeightedDasherMap` (`add`, `remove`, `pick`) | $O(\log n)$ | $O(n)$ |
| `TrafficRouter.route` | $O(n)$ worst case, $O(1)$ when all pods are up | $O(1)$ extra |
| `HashRing.get_node` | $O(\log(nv))$ | $O(nv)$ |
| `HashRing.add_node` | $O(nv \log(nv))$ bound | $O(nv)$ |
| `HashRing.remove_node` | $O(nv)$ | $O(nv)$ |
| `assign_bounded` for $m$ keys | $O(m \cdot nv)$ worst case | $O(m + n)$ extra |

**Variants:**

1. **Traffic router:** Try each pod at most once, starting at the cursor. Then set the cursor to the pod after the one that was used. In part 2, the ring is keyed by user id. If the owner is down, walk clockwise to the next pod that is up. The points of the dead pod stay on the ring, so its users come back after recovery.
2. **Weighted draw:** Give each dasher as many tickets as its weight and draw one ticket. A Fenwick tree (an array of partial sums) finds the ticket's owner in $O(\log n)$ and allows updates. If membership never changes, prefix sums with a binary search are enough. For a pool of a few hundred dashers, `random.choices` with an $O(n)$ scan is acceptable, and I would say so.
3. **Draw and remove:** Draw a slot and call the same `adjust_key`. When the drawn slot is the last one, the move writes an entry onto itself. The deletes must come after the writes, or the removed dasher returns.
4. **Index map:** This is `DasherMap.pick()`, which leaves the pool unchanged.
5. **`DeliveryAssignmentService`:** Take the dasher under the lock, release the lock, and then call the remote service. Put the dasher back if the call fails.
6. **Backends or workers:** Only the names change.
7. **Random picker plus hashing:** `DasherMap` and `HashRing` together cover it. Write the ring with a `virtual_nodes` parameter from the start. It costs one extra loop, and the value 1 gives the simple form.

**Follow-ups:**

1. **A node joins or leaves:** A new node takes keys only from the nodes clockwise after its points. A leaving node passes its keys to those same neighbors. In the test setup, going from 9 to 10 nodes moved 564 of 6,000 keys (9.4%). The remainder method with a CRC32 hash moved 90.4% of the same keys. The moved users miss the session cache once, so add nodes one at a time and warm the caches if that load matters.
2. **Bounding the variance:** Virtual nodes come first. In one run with 10 nodes and 10,000 keys, the busiest node had 1.92 times the average load with 1 point per node. It had 1.09 times with 100 points and 1.15 times with 200, so the gain levels off and is noisy. Virtual nodes only make imbalance less likely. A hard limit needs bounded loads: set a cap a little above the average, and send a key onward when its node is full. `assign_bounded` does this. The price is that some keys leave their usual node. Neither method splits a single very hot key, which needs replicas of that key.
3. **Real deployment:** Every router builds the same ring from the same versioned member list, so a lookup needs no network call. A service registry with health checks publishes that list. Routers may disagree for a short time during a change. A session cache tolerates that, because a wrong pod only causes a miss. Dasher assignment does not tolerate it, so it needs an atomic claim in a shared store.
4. **Testing in production code:**
   - **Unit tests:** Cover an empty pool, one dasher, removal of the tail, removal from the middle, and a second removal of the moved dasher.
   - **Model test:** Run seeded random operations against a plain list, and check the invariants after each step.
   - **Ring tests:** Check that keys move only to the new node and that the moved share is small. Pin the tie and wrap rules with a fake hash.
   - **Concurrency test:** Many threads must never receive the same dasher.
   - **Rollout:** Run the new picker in shadow mode, compare its choices, and then send it a small share of traffic. Watch the load ratio (maximum over mean), the cache hit rate, the empty-pool count and the remote error rate.
5. **Lock scope:** Every read and write that must agree belongs in one critical section. For the picker, that is the whole body of `add`, `remove` and `pick`, so synchronized methods are fine there. `assign_delivery` is different, because it calls an outside service. A narrower block keeps one slow call from stopping every other operation. Two separate locked calls, such as `pick()` and then `remove()`, are not atomic together, so draw-and-remove must be one operation.
6. **Several processes:** A local lock no longer protects anything. Keep the pool in a shared store and claim a dasher atomically, for example with a conditional update from `free` to `assigned`. Give each claim a lease, so a crash returns the dasher after a timeout. A strict global round robin needs a shared counter. If approximate fairness is enough, each process can rotate alone from a random start. A timeout from the recording service is ambiguous, because the record may exist. Use the delivery id as an idempotency key, retry, and reconcile before the dasher is offered again. The simple code returns the dasher at once, and I would name that risk.
7. **Pull request comments:** Ask for private fields, type hints, docstrings that state the empty-pool rule, specific exceptions, an injected random generator, and one name for each concept. Suggest that the remote client has a timeout and that failures are logged with the delivery id. Ask for tests in the same change. Say these points aloud and leave the starter style alone.
8. **A rotation that removals cannot disturb:** In Example 5, d moves into a slot that was already served, so a gets a second order before d gets a first. `FairDasherPicker` keeps an `OrderedDict` in order of waiting time. `pick` takes the front and moves it to the back, and `remove` deletes one key. All three steps are $O(1)$, and the order of the others never changes. It drops the slot map, so propose it as a redesign after the repair.

**Pitfalls:**

- Editing lines before you understand the code is the most common reported failure.
- Changing input types or signatures broke the supplied tests for two candidates.
- A Python list hides a bad index: slot $-1$ silently returns the last entry. The dictionary fails loudly, and `adjust_key` also checks the range.
- Python's `hash()` of a string changes between processes, so two routers would disagree. Use a fixed hash such as SHA-256.
- `threading.Lock` is not reentrant. Calling `add_dasher` while the same thread holds the lock hangs forever.
- A cursor that depends on `% n` alone gives a valid slot after a removal, but it can jump to an unexpected dasher. State the cursor rule.
- An `OrderedDict` gives a fast front lookup. A plain `dict` can slow down when keys are deleted from the front again and again, because the lookup passes over the deleted entries.
- Running out of time before the ring weakens the round. Pseudocode for `add_node` and `get_node` is reported as acceptable, so write at least that.

**Round notes from the source:**

- Some interviewers push the pace, so talk while you type. Others stay muted and will not warn you about a wrong direction.
- Communication counts about as much as correctness, so name each bug and its repair aloud.
- **Practice plan:** Write a clean round-robin balancer in 10 minutes, add five bugs and ask a friend to repair them. Then rebuild the traffic router with an availability flag and tests, and replace its routing with a ring keyed by user id. One candidate who passed advised several rehearsals of both parts.

**How to say it in the interview:**

1. "I will read the whole class first and write down what must be true between calls. The slots are contiguous, the two maps agree, and the cursor is valid."
2. "Let me confirm the contract. Does a pick remove the dasher, and what should an empty pool return?"
3. "I will run four small cases: empty, one dasher, remove the last, and remove the middle and then the moved one. Each failure points to one broken rule."
4. "This bug is a stale index. The last entry moved, but its stored slot did not change. I will fix that line and rerun the test." Name every bug and its repair this way.
5. "For the redesign, I will put nodes on a sorted ring and find the owner with a binary search. I will add virtual nodes as a parameter, because one point per node gives uneven load."
6. "In production I would keep the remote call outside the lock, test with random operations against a simple model, and watch the load ratio after a gradual rollout."
