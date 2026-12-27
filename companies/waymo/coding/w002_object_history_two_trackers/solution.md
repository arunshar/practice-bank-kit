# Solution to w002: Merge object histories across two tracking systems

**Clarifying questions:**

- Are links one-to-one, or can they form chains? I assume chains, because that rule also covers the one-to-one case.
- Can links arrive after records? I assume yes, and a late link applies to old records too.
- What do unknown and unlinked IDs return? I assume an empty list and the ID's own records.
- How are ties ordered? I assume arrival order.
- Can records arrive out of time order? I assume yes.
- Do the two systems share one clock? I assume yes.

Ask these within two minutes. One reporter spent almost fifteen minutes on the link rules and had little time left for tests.

**Brute force:** Store all links in one list and all records in another list. For each query, build the graph of links, search it from the queried ID, collect the records of every ID that was reached, and sort them. With $m$ links, $n$ records and a history of size $k$, one query costs $O(m + n + k \log k)$. It is correct, but every query reads the whole input again.

**Optimal approach:** Treat every `(system, id)` pair as a node and every link as an edge. A physical object is then one connected component. Links are only added, so components only merge, and union-find handles that well.

1. Union-find maps each key to the root of its component.
2. A dict maps each root to one list of entries `(timestamp, arrival number, record)`.
3. `addObservation` finds the root and appends the entry to its list.
4. `addLink` joins the two components and moves the shorter list into the longer list.
5. `getHistory` finds the root, sorts its list and returns the records.

The key insight is that records belong to the component and not to a single ID. When two components join, their lists join too, so records from before the link stay in the history. The arrival number settles ties, because moving lists around destroys the original append order.

The code picks the root by the number of IDs and picks the longer list by the number of records. These are two separate choices. The first keeps `find` fast, and the second gives the bound on moves in the next section. Moving the list of the group with fewer IDs would also be bounded, because each move then at least doubles the number of IDs in the group that holds the record. The source suggests the shorter list, and it never copies more records than the other choice on a single link.

**Why it is optimal:** Each time a record moves, its new list is at least twice as long as its old one. No list is longer than $n$, so each record moves at most $\log_2 n$ times, and all moves together cost $O(n \log n)$. Consider $n$ records of one object followed by one query. The answer is the sorted order of $n$ timestamps, so any method that only compares timestamps needs $\Omega(n \log n)$ comparisons. Moving the records therefore stays within the cost of sorting them once. A query must also output $k$ records, so it needs $\Omega(k)$ time. The base version sorts again on every query, so it does not meet that bound when queries repeat. Variant 2 does, apart from the `find` step.

**Complexity:** Let $q$ be the total number of calls, $n$ the number of records, and $\alpha$ the inverse Ackermann function.

| Method | Base tracker | Variant 2 |
|---|---|---|
| `addObservation` | $O(\alpha(q))$ amortized | the same for a record in time order, up to $O(k)$ for a late one |
| `addLink` | $O(\alpha(q))$ amortized, plus $O(n \log n)$ for all moves together | $O(\alpha(q))$ amortized, plus $O(k_1 + k_2)$ for the two lists |
| `getHistory` | $O(\alpha(q))$ amortized, plus $O(k \log k)$ | $O(\alpha(q))$ amortized, plus $O(k)$ |

Space is $O(n + v)$, where $v$ is the number of distinct IDs. Dict operations are counted as $O(1)$ on average.

**Variants:**

1. **Batch input:** Nothing changes after the input is read, so union-find is not needed. A breadth-first search labels the components, and one stable sort orders all records. Handing the sorted records out to their components keeps each history in order. The total cost is $O(m + v + n \log n)$. All IDs of one object share one tuple, so a large object is not copied once per ID.
2. **Mostly queries:** Keep every list sorted at all times. A record in time order is appended, and a late record is placed with `insort`. That call finds the position in $O(\log k)$ steps and shifts up to $k$ entries. On a link, the code joins the two sorted lists and calls `sort`. Python's sort finds the two sorted runs and merges them in linear time. The weak case is a long list that takes in many tiny lists, because every link then reads the long list again. In that case the total can grow to $O(vn)$. A balanced search tree per component would fix it, and the standard library does not have one.
3. **Strict one-to-one links:** A partner dict in each direction is enough. The code checks both sides before it writes, so a rejected link leaves no trace. A query reads at most two lists and sorts them together.

**Follow-ups:**

1. **Link rule:** I would support chains by default. A tracker often loses an object and gives it a new ID, so A1 and A2 can both be the object that B calls B1. If the interviewer says links are strictly one-to-one, I would use variant 3 and raise an error on a conflict, because a conflict then shows a fault upstream.
2. **Late links:** Yes, they are supported. The lists move when the components join, so old records show up under both IDs. Example 1 tests this.
3. **Unknown and unlinked IDs:** An unknown ID returns an empty list, and an unlinked ID returns its own records. The query does not register the unknown ID, so wrong lookups do not use memory. If callers must tell "unknown" from "known with no records", I would raise `KeyError` for the first case.
4. **Equal timestamps:** They keep arrival order through a global counter. If results must be the same after a replay in a different order, I would sort ties by system, then by ID, then by a sequence number from the source.
5. **Removing a link:** Union-find cannot split a group. I would store the records under their own ID and keep the links in an adjacency map. After a removal, a search from both ends shows whether the component split, and I would rebuild only that component. The cost is proportional to the component's IDs, links and records. If removals are rare, this is good enough. Fully dynamic connectivity structures exist, but I would not write one in an interview.
6. **Bounded memory:** I would keep a time window for each object and drop or archive older records. With the sorted lists of variant 2, old records sit at the front, so a deque or a start offset makes the drop cheap. IDs also need a limit. I would remove a whole component once its newest record is older than the window. A link that arrives after that point would miss the dropped records, so the window must be longer than the longest expected link delay.
7. **Threads:** One lock around the three methods is the correct first version. Even `getHistory` writes, because `find` shortens paths, so a shared read lock is not safe with this code. To scale, a `find` that does not write allows shared readers. Splitting the data by object is harder, because a link can join two parts.

**Pitfalls:**

- Storing records only under the queried ID loses the other system's older records.
- Using the bare ID string as the key mixes A's `7` with B's `7`.
- Sorting on the timestamp alone gives a wrong tie order after the shorter list has moved.
- Sorting `(timestamp, record)` tuples fails on a tie, because Python then tries to compare the records.
- Leaving the absorbed list in the dict wastes memory and can hide a bug.
- Joining two IDs that are already in one component must do nothing. Without that check, many versions extend a list with itself or delete it. This code would only miscount the group size, so its tests cannot show the missing check.
- A recursive `find` without union by size can pass Python's default recursion limit of 1000 on a long chain. The code uses a loop.
- Every order comparison with `NaN` is false, so one such timestamp can spoil a sort without any error.

**How to say it in the interview:**

1. "Let me fix four rules first: chains of links are allowed, links can come late, an unknown ID gives an empty list, and ties keep arrival order."
2. "I see each system and ID pair as a node and each link as an edge, so a physical object is a connected component."
3. "Components only merge, so I will use union-find and keep one list of records per root. On a link I move the shorter list into the longer one."
4. "Each move at least doubles the list that a record is in, so all moves together cost $n \log n$. A query sorts its $k$ records."
5. "I will write the code first and keep time at the end. Then I will trace three cases: records before a link, a late link with both sides filled, and a chain of three IDs."
6. "If queries dominate, I would keep the lists sorted and merge them on a link. If links can be removed, I would keep the edges and rebuild the one component that changed."

**Practice target:** The source suggests writing the whole tracker in about 20 minutes and keeping the end of the round for traced cases.

**Note on the source:** The source has no sample output, so there is no example to disagree with. All example data in `question.md` is written for this bank.
