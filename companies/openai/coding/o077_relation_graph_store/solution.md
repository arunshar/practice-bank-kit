# o077: Solution

**Clarifying questions:**

- Does a `REVERSE` command apply to edges that already exist, or only to later calls?
- Does an edge update merge the properties or replace them?
- Can a relation be its own reverse, such as `friend`? Can an object point to itself?
- What happens when a relation is registered again with a new partner?
- Which operation runs most often, and how many targets can one object have?

**Brute force:** Keep one list of edge records. `connect`, `disconnect` and `hasEdge` scan the list, so each costs $O(E)$ for $E$ edges. `outgoing` scans and then sorts, which costs $O(E + k \log k)$. With $N = 10^5$ commands this can reach billions of record checks.

**Optimal approach:** Use three hash maps.

- The first map goes from an object id to its properties.
- The second map goes from `(source, relation)` to another map, which goes from target id to edge properties. Every edge operation names a source and a relation, so this key finds the right group in one step.
- The third map goes from a relation to its partner. Registration writes both directions.

`connect` checks both objects, merges the properties, and then writes the reverse edge if a partner exists. `disconnect` removes the edge and then the partner edge. The code writes the reverse edge directly and does not call `connect` again. A recursive call would need a guard against looping forever.

The key insight is that the reverse edge is an ordinary edge. Reads need no special case, because the work happens at write time.

**Deleted slots:** A Python dict does not shrink when a key is deleted, and iteration still walks over the empty slot. Suppose a group grows to $d$ targets and then loses all but one. Each later `outgoing` call would cost $O(d)$ for one result. The code counts removals for each group and rebuilds the inner map once they outnumber the live targets. A rebuild of $m$ targets follows more than $m$ removals, so the cost per removal stays amortized constant. A Python set has the same problem, so a set does not help.

**Why it is optimal:** Every command must read its own tokens, and `OUTGOING` must write $k$ ids. `upsert`, `hasEdge` and `disconnect` do expected constant work beyond reading their arguments, amortized for `disconnect`. `outgoing` sorts at query time. In the comparison model, no structure can give both amortized $O(1)$ inserts and $O(k)$ sorted reads. Otherwise $k$ inserts and one read would sort $k$ strings in $O(k)$, which breaks the $\Omega(k \log k)$ sorting bound. The bound counts string comparisons and treats each one as constant time.

**Complexity:**

| Operation | Expected time |
|---|---|
| `upsert` | $O(p)$ for $p$ given properties |
| `connect`, unpaired relation | $O(p)$ |
| `connect`, paired relation | $O(P)$, where $P$ counts the properties given and already stored on the edge |
| `disconnect` | amortized $O(1)$ |
| `has_edge`, `register_reverse` | $O(1)$ |
| `outgoing` | $O(k \log k)$ |

The space is linear in the number of objects, edges and stored properties. The paired `connect` copies all properties of the edge. This meets the amortized $O(1)$ target when an edge holds a bounded number of keys. If one edge could collect very many keys, both directions could share one record. That design must split the record again when the pairing changes.

**Variants:**

- **Basic store:** It is the same code with an empty partner map.
- **Reverse relations:** The partner map and a few lines in `connect` and `disconnect` add the feature.

**Follow-ups:**

1. **Apply a registration to old edges:** Keep a map from each relation to the source ids that use it. At registration time, walk the edges of both relations and create the missing mirrors. State a rule for two old edges whose properties differ. The cost is linear in the edges of the two relations.
2. **Find the sources of an object:** Keep a second index from `(target, relation)` to a set of sources. Update it in the same place as the forward index. Each edge write then does two index updates, and the memory grows by one entry per edge.
3. **Delete an object:** Remove its outgoing edges and its incoming edges. This needs the reverse index from follow-up 2 and a set of relation names per object. A full scan is the other choice. With the indexes, the cost is linear in the degree of the object.
4. **Many reads of a large group:** Cache the sorted list and drop the cache when the group changes. A balanced tree or a sorted container is another choice. It costs $O(\log d)$ per write for $d$ targets and reads in order.
5. **Threads:** Start with one lock around each public method, so the forward and reverse edges change together. If contention matters, use striped locks by object id. A write then takes the locks of both ends in a fixed order, which prevents deadlock between writers. The pairing map also needs protection, for example with a read-write lock.
6. **Restarts:** Append every change to a log before applying it, and replay the log on start. Take snapshots to keep the replay short. `REVERSE` must be logged too, because the order of commands changes the result.

**Pitfalls:**

- `connect` must ignore missing objects. It must not create them.
- Deleting many targets leaves a large, mostly empty dict that is slow to iterate.
- The reverse edge must not trigger another reverse step.
- Both edges should not share one property dictionary by accident, because a later pairing change would leave them linked.
- Registering a relation again must also remove the stale entry of its old partner.
- A self-reverse self-loop writes the same slot twice, and the code must tolerate that.
- `OUTGOING` sorts strings, so `n10` comes before `n2`.
- A property value can contain `=`, so split at the first one only.

**How to say it in the interview:**

1. "I will confirm the open rules first: old edges, merge or replace, and self-reverse."
2. "Every edge operation names a source and a relation, so I will key the edges by that pair and store targets inside."
3. "I will write Part 1 and test the example, including a call with a missing object."
4. "For Part 2, I keep a relation-to-partner map in both directions and write the mirror edge at connect time."
5. "Then I check self-loops, self-reverse and a second registration."
6. "Point reads are expected constant time, removals are amortized constant time, and `outgoing` costs $k \log k$ because I compact sparse dicts."
