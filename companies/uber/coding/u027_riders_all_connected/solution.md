# u027 solution: Earliest time all riders become connected

**Clarifying questions:**

- Which riders must be connected? The statement says every rider named anywhere in the log, so a late rider delays the answer.
- Are the timestamps numbers written as strings, and are they already sorted? Can two entries share a timestamp?
- What should I return for an empty log?
- For blocks, does a block remove only the direct link? Can a later ride between the same two riders link them again?
- With blocks, do you want the first moment of full connection, or a moment after which it lasts?
- Is the whole log available up front, or must I answer after each event?

**Brute force:**

After each entry, rebuild the graph from all rides so far and run a breadth-first search from one rider. If the search reaches every rider, return that timestamp. With $E$ entries there are at most $2E$ riders, so each check costs $O(E)$ and the total is $O(E^2)$. For $E = 10^5$ that is about $10^{10}$ steps, which is too slow.

**Optimal approach:**

A ride can only join groups. It never splits one. So I only need the current groups, and union-find keeps them.

1. Read the log once and put every rider in a group of one. The group count starts at the number of distinct riders.
2. Read the log again in time order. For each ride, find the groups of both riders. If they differ, merge them and lower the count by one.
3. Return the timestamp of the ride that brings the count to 1. Return `"-1"` if the log ends first.

The first pass matters. Without it, a single pass that stops at one group would return `"1"` on Example 3, because it has not met C yet.

**Why it is optimal:**

- **Correctness:** After each ride, the union-find groups are exactly the connected groups of the rides so far. All riders are connected exactly when one group remains. The scan is in time order, so the first such ride is the earliest.
- **Lower bound:** Take a log with at least two entries whose answer is not `"-1"`. Suppose an algorithm skips one entry. An adversary can change that entry to name two brand-new riders, who then form a separate group, so the answer becomes `"-1"`. The algorithm cannot see the change, so a correct algorithm must read all $E$ entries. That gives $\Omega(E)$, and union-find is within the very small factor $\alpha(E)$ of it.

**Complexity:**

$E$ is the number of entries and $N \le 2E$ is the number of riders. Dictionary operations count as expected $O(1)$, because names have at most 20 characters.

| Part | Time | Space |
|---|---|---|
| Base problem | $O(E\,\alpha(N))$ | $O(N)$, plus $O(E)$ for the checked copy of the log |
| `RideStream` | $O(\alpha(N))$ amortized per ride, $O(1)$ per answer | $O(N)$ |
| Blocks, first or lasting | $O(E \log E \log N)$ | $O(N + E \log E)$ |

**Variants:**

1. **Rides arrive one at a time:** The full list of riders is unknown, so stopping early is not safe. Store the timestamp of the last ride that merged two groups. A ride that brings in a new rider always merges, because that rider was alone before it. If one group remains now, the last merge was the moment when all current riders became connected. Before that merge there were at least two groups, and no ride since then changed the groups. This also solves the base problem in one pass.

**Follow-ups:**

1. **Blocks:** Plain union-find cannot remove a link, because it does not remember which rides hold a group together. Since the whole log is known, I turn removals into lifetimes.
   - Replay the log and give each link a lifetime from the ride that created it to the block that removed it, or to the end of the log.
   - Build a segment tree over the entry positions. Store each lifetime on the $O(\log E)$ nodes that exactly cover it.
   - Walk the tree depth first. Join the links of a node on the way down, and undo those joins on the way up. At leaf $i$ the groups match the state right after entry $i$.
   - Return the timestamp of the first leaf with one group. If one group already remains at an inner node, every entry below it is connected, because deeper nodes only add links.

   The undo needs union by size without path compression. Each merge then changes one pointer, one size and the count, so one stack record restores it. Union by size alone keeps `find` at $O(\log N)$.

   The permanent rule changes only the lifetimes. A blocked pair goes into a set, and later rides between that pair create no link.

   A simpler answer is good enough for short logs or few blocks. Keep neighbor sets, and run a breadth-first search after each entry. It costs $O(E(N + E))$ in the worst case.

   If the answer must come after each event, the offline method does not apply. The structure of Holm, de Lichtenberg and Thorup supports adding and removing links in $O(\log^2 N)$ amortized time. I would name it and not code it in an interview. A practical choice is to search again only when a block removes a link that the current spanning forest uses.

2. **A connection that lasts:** The same walk gives a true or false value for each entry. Scan these values and restart the answer whenever one is false. Binary search over time is wrong here, because blocks can make the value change back and forth.

**Pitfalls:**

- Stopping at the first moment when the riders seen so far form one group. Riders who appear later also count.
- Comparing timestamps as text. As text, `"10"` sorts before `"9"`. The base problem needs no comparison because the log is sorted, and the code compares numbers only to check the order.
- Returning the number -1 instead of the string `"-1"`.
- Reading Boo as Bob. In Example 1, that mistake would connect everyone at time 4, and the expected answer is 5.
- Lowering the group count when both riders were already in one group.
- Counting repeated rides as separate links. One block would then leave a link behind.
- Using path compression in the version that must undo merges.
- Writing `find` recursively. A long chain without union by size can pass Python's default recursion limit of 1000, so the code uses loops.

**Example check:** Both source examples match the code. They give `"5"` and `"-1"`.

**How to say it in the interview:**

1. "Riders are nodes and shared rides are links. I need the first time the graph has one connected group, counting every rider in the log."
2. "Checking the whole graph after each ride is quadratic. Rides only merge groups, so union-find with a group counter does it in almost linear time."
3. "I collect all riders first, because someone who appears at the end still counts. Then I merge in time order and return when the counter reaches one."
4. "I will trace Example 1. There are six riders, so I need five merges, and the fifth merge happens at time 5."
5. "I will test one ride, a late rider, repeated rides, and a log that never connects."
6. "If blocks can remove links, I first ask what a block means. Then I give each link a lifetime, put the lifetimes on a segment tree over time, and walk it with a union-find that can undo merges."
