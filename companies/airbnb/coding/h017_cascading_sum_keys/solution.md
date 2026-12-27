# h017: Key store with cascading sum keys, solution

**Clarifying questions:**

- Does `set_value` on a sum key remove the sum? I assume yes.
- Can a sum name a key that does not exist yet? I raise `KeyError`. The other choice is to treat it as 0.
- What should a cycle do? I refuse the write and leave the store unchanged.
- Which is more common, reads or writes? This decides the design. I start with cheap reads.
- May a key be deleted while a sum still uses it? I refuse that.

**Brute force:** Store each number and each list of refs, and expand every ref again on each read. A write is cheap. A read walks every route from the key down to the numbers. If each sum lists the previous sum twice, a chain of $n$ sums has $2^n$ routes, so a read takes exponential time.

**Optimal approach:** Keep the current value of every key ready, and push each change forward when it happens. The store holds three maps.

- `values[k]` is the current value of `k`.
- `terms[k]` maps each ref of a sum key to its repeat count, so `["C", "C", "A"]` becomes `{C: 2, A: 1}`.
- `dependents[k]` is the reverse index. It maps each sum that lists `k` directly to the repeat count.

The key insight is that a sum only needs the difference. If C grows by 95 and D lists C twice, then D grows by 190 from that link. The store never has to add up the whole sum again.

Order matters, because D may be reached both from A directly and through C. D must wait until both changes have arrived. Kahn's algorithm gives this order in two steps.

1. Walk `dependents` from the changed key to find every affected key. Count how many affected inputs each one has.
2. Start with the changed key. Finish a key, send `times * change` to each dependent, and lower the waiting count of that dependent. A dependent is ready when its count reaches 0.

In Example 1, A changes by 95. C has one affected input, and D has two (A and C). A sends 95 to C and 95 to D. C is then ready, and it sends $2 \cdot 95 = 190$ to D. D changes by 285, from 35 to 320.

`set_sum` uses the same update. It checks the refs, checks for a cycle, swaps the links, computes the new sum, and pushes the difference forward.

**Why it is optimal:** A read is one dictionary lookup. For writes, consider any design that stores the current value of every key. All repeat counts are positive, so a nonzero change at the root changes every downstream key in the same direction, and no change cancels out. Such a design must therefore rewrite all $V_a$ affected values. The algorithm rewrites each of them exactly once and looks at each affected link a constant number of times. This argument covers only designs that keep every value up to date. The variant below drops that condition.

**Complexity:** Let $V_a$ and $E_a$ be the affected keys and the links between them, and let $r$ be the number of refs in the formula involved. Integers are treated as constant size.

| Operation | `KeyStore` | `FastWriteKeyStore` |
|---|---|---|
| `get_value` | $O(1)$ | $O(V_f + E_f)$ after a write, $O(1)$ if already computed since the last write |
| `set_value` | $O(V_a + E_a)$, plus $O(r)$ if it replaces a sum | $O(1)$, plus $O(r)$ if it replaces a sum |
| `set_sum` | $O(r + V_a + E_a)$ | $O(r)$ when no sum uses the key, otherwise $O(r + V_f + E_f)$ for the cycle check |
| `delete_key` | $O(r)$ | $O(r)$ |

$V_f$ and $E_f$ are the keys and links below the key in its formula. Both stores use $O(V + E)$ space. The $O(r)$ to remove an old formula was already paid for once by the `set_sum` that created it, so `set_value` in the fast store is $O(1)$ amortized. The bounds are expected time, because they rely on hash maps.

**Variants:**

- **Many writes, few reads:** `FastWriteKeyStore` stores only numbers and formulas. A read runs a depth-first search with an explicit stack and remembers each sum, so a shared key is added up once. Each remembered sum carries the version number of the store at that time. A write raises the version by 1, which makes every remembered sum out of date in one step.
- **A caution about the usual claim:** People often say that the lazy design has $O(1)$ writes because `set_value` invalidates the memo. That is not automatic. If the write walks the dependents and clears each one, it costs up to $O(V_a + E_a)$. The version number gives the $O(1)$ write. Its price is that a write to an unrelated key also makes the remembered sums out of date.
- **A middle design:** Mark the dependents as stale on a write, and stop at keys that are already stale. Repeated writes to one key are then cheap until the next read, and unrelated sums stay valid. It needs the reverse index again.
- **Deletion:** `KeyStore` refuses when `dependents[key]` is not empty. `FastWriteKeyStore` has no reverse index, so it keeps a count of the sums that list each key.

**Follow-ups:**

1. **Reads are rare:** Switch to `FastWriteKeyStore`. `set_value` records the number and raises the version. A read costs time linear in the part of the formula graph below the key. If both reads and writes are frequent, I would ask for the real ratio and the typical number of dependents before I choose.
2. **Cycle detection:** The old graph has no cycle, so a new one must pass through `key`. It appears exactly when `key` lists itself or lists a key that already depends on it. `KeyStore` finds everything downstream of `key` and checks whether any ref is in that set. The check runs before any change, so a refused call needs no rollback. The source page suggests Kahn's algorithm on the graph with the proposed links. That also works: if some keys never reach a waiting count of 0, there is a cycle. The reachability check gives the same answer and visits only the affected part.
3. **`set_value` on a sum key:** I remove the formula and also remove `key` from the reverse index of each old ref. If the second step is missing, a later change to an old ref still moves the key.
4. **Unknown refs and deletion:** I raise `KeyError` for an unknown ref, because a typing mistake should not count as 0. If the interviewer wants forward references, unknown refs can read as 0 and `set_value` can fill them in later. Cycle detection stays the same. For deletion, refusing is the safe default. The alternatives are to treat the deleted key as 0 or to delete the dependent sums too.
5. **Stopping early:** When a key already holds the new number, `set_value` has nothing to push. It must still remove an old formula first. A check further along does not help here, because all repeat counts are positive and every downstream key really changes. It would help if formulas allowed subtraction, `max` or several changes at once.
6. **A batch of writes:** Collect the difference for each changed key, find everything downstream of all of them, and run Kahn's algorithm once from all of them. Each affected key is then updated once per batch. Differences from several roots can cancel, so a zero change can skip its arithmetic, but it must still lower the waiting counts.
7. **Threads:** One lock around each call is correct and simple. A plain read-write lock suits `KeyStore`, because its reads change nothing. A read in `FastWriteKeyStore` writes to the memo, so it needs the exclusive lock or a separate lock for the memo.

**Pitfalls:**

- A set of refs loses the repeat counts, so D would become C + A.
- A plain depth-first or breadth-first push can update D before C is final. It can also walk an exponential number of routes.
- Changing the links before the cycle check leaves a damaged store after an error.
- The early return for an equal value must come after the old formula is removed. `set_value("C", 15)` on a sum that is already 15 must still cut its links.
- Recursion fails on long chains, because Python's default limit is 1000. Both classes use loops.
- `set_sum("S", "AB")` would be read as the two keys A and B, so a bare string is refused.

**Time plan:** The source suggests writing the `KeyStore` design in 20 minutes and practicing the lazy design on paper. It also reports that many candidates have drilled this question, and that interviewers interrupt during the coding. Practice saying aloud how a change moves forward while you write that part.

**How to say it in the interview:**

1. "A key is either a number or a sum with repeat counts. Let me confirm the rules for unknown keys, cycles, and `set_value` on a sum."
2. "I will keep every value ready, so reads are one lookup. A reverse index tells me which sums use a key."
3. "On a write I find the affected keys and update them in dependency order. Each key waits until all of its affected inputs are final."
4. "I push only the difference times the repeat count. Let me trace A from 5 to 100: C gains 95, and D gains 95 plus 190, which makes 320."
5. "For cycles, a new sum is bad exactly when it reads the key itself or something downstream of it. I check that before I change anything."
6. "If writes dominate, I store only formulas and compute on read. A version number makes the old results invalid in one step."
