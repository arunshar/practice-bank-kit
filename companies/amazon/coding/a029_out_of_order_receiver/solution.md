# a029: solution

**Clarifying questions:**

- Is the first value the end of the run from 0, or the largest id received? One report uses the second wording, but the example returns 3 when 100 has arrived. I follow the example.
- What should an empty receiver return? I return `(-1, [])`.
- Should the missing list include every gap below the largest id, or only the first gap? I include every gap, in increasing order.
- Can an id arrive twice? I treat a duplicate as having no effect.
- How large are the ids, and how often is `query` called compared with `receive_package`? The answer decides which structure fits.

**Notation:** $A$ is the number of arrivals, with duplicates included. $n$ is the number of distinct ids received, $L$ is the largest one, and $p$ is the prefix end. $M$ is the number of missing ids below $L$. $k$ is the number of runs, where a run is a longest block of consecutive received ids.

**Brute force:** Append each id to a list. A query puts the ids in a set, walks up from 0 to find the prefix end, and then checks every id up to $L$. A receipt costs $O(1)$ amortized, and each query costs $O(A + L)$ expected, because the list also holds the duplicates. The waste is that every query walks the same prefix again.

**Optimal approach:** The prefix can only grow, because a received id never becomes missing again. So we keep the prefix end between calls and move it forward when we can.

The state has three parts:

- `prefix_end` starts at -1.
- `largest` starts at -1.
- `ahead` is a hash set of the ids that arrived beyond the first gap.

A receipt does this:

1. It ignores an id that is at most `prefix_end`, because that id is a duplicate.
2. It adds the id to `ahead` and updates `largest`.
3. While `prefix_end + 1` is in `ahead`, it removes that id from the set and moves `prefix_end` up by one.

A query lists the ids from `prefix_end + 1` to `largest - 1` that are not in `ahead`.

The loop in step 3 can run many times in one call, but each step moves the prefix over one received id for good. All the loops together therefore take at most $n$ steps. The set also stays small, because ids inside the prefix are dropped. When packages arrive in order, the set is empty after every call.

Here is the source example. After ids 0 to 3, `prefix_end` is 3 and `ahead` is empty. Id 100 enters `ahead` and `largest` becomes 100. Id 4 is not in the set, so the prefix stays at 3. The query lists 4 to 99, which is 96 ids.

**Why it is optimal:** A receipt costs $O(1)$ expected amortized time, and no method can do less than constant work per call. A query must write $M$ ids, so it needs $\Omega(1 + M)$ time. The set version spends $O(1 + L - p)$, which matches that bound when most ids after the prefix are missing. It does not match when one early id is missing and many later ids have arrived. The sparse variant below closes this gap, and its query takes $O(1 + M)$ time.

**Complexity:**

| Version | Receipt | `query` | `missing_ranges` | Memory |
|---|---|---|---|---|
| Brute force | $O(1)$ amortized | $O(A + L)$ expected | not offered | $O(A)$, one entry per arrival |
| `PackageReceiver` | $O(1)$ expected amortized | $O(1 + L - p)$ expected | not offered | $O(n)$, only ids beyond the first gap |
| `SparsePackageReceiver` | $O(\log k)$ search plus $O(k)$ list shift | $O(1 + M)$ | $O(1 + k)$ | $O(k)$ |

**Variants:**

1. **Largest id version:** `query_with_largest` returns `largest` in place of `prefix_end`. The missing list is the same, because both readings ask for the gaps below the largest id.
2. **Sparse ids:** `SparsePackageReceiver` stores the runs as two sorted lists, `starts` and `ends`. A binary search finds the runs on both sides of a new id. There are five cases:
   - The id is inside a run, so it is a duplicate and nothing changes.
   - The id touches both neighbors, so the two runs merge into one.
   - The id touches only the left run, so that run's end moves up.
   - The id touches only the right run, so that run's start moves down.
   - The id touches neither run, so it becomes a new run of length one.

   The gaps between the runs are the missing ranges. The query takes $O(1 + M)$ time for a simple reason. Two neighboring runs have at least one missing id between them, so $k \le M + 1$. Walking all the runs therefore costs no more than the output does. `missing_ranges` is also as fast as its output allows, because there are at least $k - 1$ ranges to write.

**Follow-ups:**

1. **How do intervals change the costs?**
   - Memory falls from one entry per waiting id to one entry per run.
   - A receipt becomes slower. It needs a binary search in $O(\log k)$, and an insert or a merge shifts up to $k$ list entries. That shift is a fast memory move in Python. A balanced tree or a skip list brings the whole receipt down to $O(\log k)$.
   - A query in range form costs $O(1 + k)$ and does not depend on the size of the gaps. This matters most for sparse ids. With ids 0 and $10^{18}$, the answer is one pair, while a full list of about $10^{18}$ ids would not fit in memory.
   - Intervals help little when every second id arrives, because then $k$ is close to $n$.
   - There is a middle option when queries need the full list and memory is not a problem. Keep a set of received ids plus two hash maps, from run start to run end and from run end to run start. A receipt is then $O(1)$ expected. A query walks the missing ids and jumps over a run when it reaches a run start, so it takes $O(1 + M)$ expected time.
2. **What if a package never arrives?** The prefix then stays fixed and the set of waiting ids grows without limit. Runs fix this when the rest of the stream is dense, because all later ids form one run. Otherwise the system needs a policy. For example, it can declare an id lost after a timeout, report it, and let the prefix move past it. A late arrival must then be handled on purpose. TCP faces the same problem, and its receive window limits how far ahead the sender may go.
3. **What if the list is too long?** I would return ranges first. If the list of ranges is still long, I would add pages with a cursor, as in `missing_ranges(after_id, limit)`. A binary search finds the first run after the cursor. The state can change between pages, so the contract must say that a page shows the state at the time of its own call.
4. **What about several threads?** One receipt changes several fields, so a lock must cover the whole receipt and the whole query. Otherwise a query could see a new largest id with an old prefix end. To keep the lock short, the query can copy the runs under the lock and build its list after releasing it. If one receiver becomes a bottleneck, split the ids into fixed blocks and give each block its own runs and lock. A query then joins the block results, and it needs a rule for a consistent view across blocks.
5. **How does it recover after a crash?** Write each id to a durable log before confirming the arrival, and save a snapshot of the runs from time to time. Recovery loads the snapshot and replays the log after it. Replaying an id twice is safe, because duplicates have no effect.

**Pitfalls:**

- Returning the largest id as the first value contradicts the example, which returns 3.
- Moving the prefix by only one step is wrong. After 0, 2, 3 and 4, the arrival of 1 must move it from 0 to 4.
- Dropping prefix ids from the set without the `package_id <= prefix_end` check lets a late duplicate back into the set. The answers stay correct, but the entry is never removed, so memory leaks. The tests cannot see this bug through the public calls.
- The largest id has arrived, so it does not belong in the missing list. In `PackageReceiver` the set check would hide a range that runs one id too far. In a version that builds ranges directly, the same mistake gives a wrong answer.
- Starting `prefix_end` at 0 makes an empty receiver look as if id 0 had arrived.
- Forgetting the gap before the first run is easy in the interval version. If only id 4 has arrived, ids 0 to 3 are missing.
- Python treats `True` as the integer 1, so the type check rejects booleans on purpose.

**How to say it in the interview:**

1. "The example returns 3 and not 100, so I read the first value as the end of the run from 0. Is that right?" Then settle the empty state, duplicates and the order of the list.
2. "The simple way rebuilds the answer on every query. The prefix only grows, so I can keep its end between calls."
3. "I keep the prefix end, the largest id, and a set of ids beyond the first gap. When the first gap closes, I move the prefix forward over the waiting ids."
4. "One receipt can move the prefix far, but each id is passed once. So the cost is constant on average over all receipts."
5. Dry-run 0, 1, 2, 3, 100, then try an empty receiver, a first arrival above 0, a duplicate, and an arrival that closes the first gap.
6. "If ids are sparse, I store runs and return ranges. Receipts then need a binary search, and the range query depends only on the number of runs."
