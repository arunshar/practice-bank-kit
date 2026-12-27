# e008 solution: Resource reconciler

The source gave only a cut-off summary. Parts 1 and 2 follow it, and Parts 3 to 6 are a practice extension. The assumptions in `question.md` fix every open rule.

**Clarifying questions:**

1. Does `client.read` return `None` for a missing resource, or does it raise? I need to separate "gone" from "the call failed".
2. Should Part 1 report a live resource that differs from its spec? I assume that it reports only creates.
3. Is the address order plain string order, so that `vm.10` comes before `vm.2`?
4. If the third create fails, should the first two bindings stay saved? I assume yes, because those resources exist.
5. Will later parts add updates, deletes or dependencies? The answer affects the shape of `Change`.

**Brute force:** Keep the state as a list of pairs and search it for every desired address. Let $D$ be the number of desired addresses, $S$ the number of recorded ones and $B$ the number of desired addresses with a binding. This costs $O(D \cdot S + D \log D)$ local work and $B$ reads. A simple version of Part 5 rescans every remaining address to find the next one that is ready, and it costs $O(V(V + E))$ for $V$ addresses and $E$ dependency entries.

**Optimal approach:** The key insight is that each address needs one small decision, and that decision depends only on its spec, its binding and one read.

| Desired | Binding | Live | Change |
|---|---|---|---|
| yes | no | not read | CREATE |
| yes | yes | gone | CREATE, which replaces the old binding |
| yes | yes | differs | UPDATE (Part 3) |
| yes | yes | matches | none |
| no | yes | not read | DELETE (Part 4) |

Part 1 walks `sorted(desired)`, looks up the binding in the dictionary, and reads only when a binding exists.

Part 2 first checks the whole plan against the state. Then it creates one resource, saves its binding, and moves to the next. Saving at once matters because a later failure must not lose the id of a resource that already exists.

Each `Change` carries the recorded id that the planner saw. The apply step compares it with the current state. This catches a plan that is applied twice, which would otherwise create duplicates.

**Why it is optimal:**

- **Reads:** Part 1 reads each bound desired address once, which is $B$ reads. No correct planner can use fewer when `client.read` is the only way to look. Suppose it skips the read for some bound address. The resource could be live or gone, and the planner sees the same data in both cases. The correct plans differ, so its answer is wrong in one of them. This assumes that each address has its own remote id. Two addresses with one shared id could share a read.
- **Creates:** Part 2 makes one create call per planned resource. The client creates one resource per call, so fewer calls cannot be enough.
- **Local work:** when every address needs a CREATE, the output is the sorted list of addresses. A method that only compares addresses needs $\Omega(D \log D)$ comparisons for that, and the sort meets this bound.

**Complexity:** The table counts dictionary operations and string comparisons as $O(1)$. $V$ and $E$ cover both the desired and the recorded side, and $A$ is the number of desired attributes.

| Part | Local time | Remote calls | Extra space |
|---|---|---|---|
| 1 | $O(D \log D)$ | $B$ reads | $O(D)$ |
| 2 | $O(P + E)$ for $P$ changes | $P$ creates | $O(P)$ |
| 3 | $O(D \log D + A + E)$ | $B$ reads | $O(D + A + E)$ |
| 4 | $O(S \log S)$ | none | $O(S)$ |
| 5 | $O(V \log V + E + A)$ | $B$ reads | $O(V + E + A)$ |
| 6 | $O(V + E)$ | at most one per change | $O(V + E)$ |

**Variants:**

- **Part 3, drift:** For each live resource, collect the desired keys whose live value is missing or different. Extra live keys are ignored, because a provider often adds its own, such as an id or a timestamp. A change in dependencies alone gives an UPDATE with an empty `changed`, so that the recorded links stay correct for later deletes.
- **Part 4, removal:** The result is the set of recorded addresses minus the desired ones, in sorted order. No read is needed because `delete` accepts a missing id.
- **Part 5, one ordered plan:** This is a topological sort. I use Kahn's algorithm with a min-heap, so the smallest ready address goes next. It is a loop, so a chain of thousands of resources does not hit Python's recursion limit. The sort covers unchanged addresses too, because `a` may need a new `z` through an unchanged `m`. Deletes use the same function with the links reversed. They come last, so a kept resource can first move off a dependency that is about to go.
- **Part 6, partial failure:** One set, `blocked`, holds the creates and updates that failed or were skipped. A create or an update runs only when none of its direct dependencies is in that set. A delete uses a different test. It runs only when no other recorded binding still names the address. That test covers two cases: a user whose delete failed, and a kept resource whose update failed and which still uses the old dependency. An index from each address to its recorded users makes the test $O(1)$.

**Follow-ups:**

1. **Crash between create and save:** The remote resource exists, but the state does not know it, so the next run creates a second one. Writing an intent record before the call helps. The record holds a unique token, and the create call sends that token as an idempotency key. After a crash the tool repeats the call with the same token and gets the original id back. If the API has no such key, I would tag the resource with its address and search for the tag before creating. A timeout has the same problem, because the call may have succeeded.
2. **Two runs at once:** I would take a lock on the state for the whole plan and apply. The lock needs an expiry and a fencing token, so an old holder cannot write after it loses the lock. A version number on the state adds a second check, and a save succeeds only when the version is unchanged. The id check in `apply_plan` finds an outdated plan, but it does not replace a lock.
3. **Thousands of reads:** I would run the reads in a thread pool or with `asyncio`, with a limit on the number in flight. The results go into a dictionary, and the plan is still built in address order, so the output stays deterministic. A bulk list call is better when the API has one. Retries need backoff and jitter, because rate limits are likely.
4. **Replacement:** I would add a REPLACE action. The simple order is delete and then create, which causes downtime. The other order creates first, moves the users over, and then deletes the old one. It fails when names must be unique. In both cases the id changes, so every resource that uses the old id also needs an update.
5. **Removed attribute:** The current code does not notice, because it compares only the keys in the spec. The fix stores the last applied attributes in the binding. A key that is in the last applied set but not in the spec was removed by the user. A live key that is in neither set came from the provider and is left alone.
6. **Storing the state:** For a file, I would write a temporary file in the same folder, call `fsync`, and rename it over the old one. A reader then sees the old or the new version, never half of one. For a database, I would keep one row per address and use a version column. The save happens after every change, as in Part 2.

**Pitfalls:**

- Writing `if not client.read(...)` treats a live resource with empty attributes as missing. The test must be `is None`.
- Catching a read error and treating it as "gone" creates duplicates during an outage.
- Saving all bindings at the end loses the ids of finished creates when a later create fails.
- Reading an address that has no binding is an error, because there is no id to read.
- Changing the state inside the planner breaks the split between plan and apply.
- Ordering only the changed addresses loses a dependency that passes through an unchanged one.
- Deleting in create order removes a disk while a machine still uses it.

**How to say it in the interview:**

1. "I will restate the three views first. Desired is what the user wants, recorded is what we remember, and remote is what exists."
2. "For Part 1, no binding means CREATE with no call. A binding means one read, and `None` means CREATE. May I assume that a failed read raises?"
3. "I will sort the addresses, so the plan is the same on every run and easy to test."
4. "For Part 2, I save each binding right after its create. If the next call fails, we still know what exists."
5. "The change also carries the id that the planner saw, so applying an old plan fails before it touches the remote."
6. "The cost is one read for each bound address plus a sort. For later parts I would add actions to the same `Change` type and then order them by dependency."
