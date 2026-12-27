# q016: Experience with the highest running profit, solution

**Clarifying questions:**

- Can a delta be negative? I assume yes. If it cannot, the problem becomes much easier (see follow-up 1).
- Who wins a tie? I return the smaller name.
- What should a query return before any update? I return `None`.
- Is a delta a change or the new total? It is a change, so I add it.
- Are the amounts integers? I assume whole units, so that totals stay exact.
- How do the numbers of updates and queries compare? If queries are rare, a simple scan may be enough.

**Brute force:** Keep one map from name to total. An update costs $O(1)$ on average. A query scans all $n$ names, so it costs $O(n)$. With 100,000 names and 100,000 queries, that is $10^{10}$ checks, which is far too slow.

**Optimal approach:** Keep the map as the true record of every total. Also keep a heap with entries `(-total, name)`. Python's `heapq` puts the smallest tuple first, so the front entry has the largest total and then the smallest name.

An update changes a total whose entry may sit in the middle of the heap, and a heap cannot find that entry quickly. The key insight is that the old entry can stay there. An update writes the new total to the map and pushes a new entry. A query compares the front entry with the map. If they disagree, the entry is stale, so the query pops it and looks again. This technique is called lazy deletion, and the source names it as the expected pattern.

The answer is correct for two reasons:

1. Every name has at least one entry with its current total. The latest change pushed that entry, and a query pops only entries that disagree with the map.
2. Suppose the front entry agrees with the map. Every other name also has a current entry, and that entry is not smaller than the front. So no name has a larger total, or the same total with a smaller name.

A total can return to an old value, such as 5, then 9, then 5. The heap then holds two equal entries for that name. Both are true, so either one gives the right answer.

**Why it is optimal:** Consider solutions that learn about totals only by comparing them. Give $n$ names different totals between 0 and $M$. Then repeat this pair of calls $n$ times: ask for the leader, and update that leader by $-(M+1)$. Each updated name falls below every name that has not been reported yet, so the answers list the names from best to worst. These $3n$ calls have sorted the totals. Comparison sorting needs at least $\log_2(n!)$ comparisons in the worst case, which is $\Omega(n \log n)$. The average cost of a call in this sequence is therefore $\Omega(\log n)$. The heap matches this bound here, because it uses $O(n \log n)$ time for the same calls. Methods that use the bits of the integers are outside this argument.

**Complexity:** There are $u$ updates, $q$ queries and $n$ names. Comparing two names counts as $O(1)$.

- An update takes $O(\log u)$ time.
- A query that pops $s$ stale entries takes $O(1 + s \log u)$ time. One query can be slow, but each entry is popped at most once.
- The total time is $O(q + u \log u)$.
- The space is $O(u)$, because stale entries stay until they reach the front.

**Variants:**

1. **Top k and removal:** `remove` deletes the name from the map, and its heap entries become stale. `top_k` pops entries until it has $k$ different current names, and then it pushes those back. Two equal entries leave the heap one after the other, so a comparison with the last picked entry removes duplicates. With $s$ discarded entries, the cost is $O((\min(k, n)+s) \log m)$ for a heap of size $m$, plus $O(1)$ for the call itself.
2. **Limited memory:** Rebuild the heap from the map when its size passes twice the number of present names. A rebuild takes linear time and leaves one entry per name. The number of updates and removals before the next rebuild is at least a constant fraction of the work of that rebuild. The rebuild cost is therefore $O(1)$ per change when averaged over all changes, and the space is $O(n)$.
3. **No slow call:** `SteadyProfitTracker` keeps each name in the heap once and stores its position in a map. An update changes the total and moves the name up or down. An update takes $O(\log n)$ comparisons in the worst case, `top` takes $O(1)$, and the space is $O(n)$. The cost is more code, because `heapq` has no public function that moves an entry. Growing a Python list or dictionary can still cause a rare pause.
4. **Recent profit only:** Keep the updates of the window in a queue ordered by time. When an update expires, subtract its delta. Also count the live updates of each name, and remove the name when the count reaches 0. A total of 0 is not the same as no activity. Each update enters and leaves the queue once, so an update costs $O(\log m)$ time on average, where $m$ is the number of names in the window. The queue uses memory for every update in the window. For very long windows I would group updates into time buckets and accept a small error at the edge.

**Follow-ups:**

1. **No negative deltas:** Totals never fall, so the leader can lose its place only to the name that was just updated. One variable holds the current leader. Each update compares the updated name with it, and both operations take $O(1)$ time without a heap. A new name must also be compared, because a first delta of 0 can create or change a tie.
2. **Tie goes to the first to reach the total:** Store a sequence number with each name, and set it to the update counter at every real change of the total. The heap entry becomes `(-total, sequence, name)`, and an entry is current only when both the total and the sequence match. I would also ask what happens when an experience leaves the total and comes back. With this design it counts as arriving again.
3. **Many threads:** `top` can pop entries, so it is a write as well. A shared read lock around it would be a bug. I would start with one mutex around both operations, because each critical section is short. If queries dominate, `SteadyProfitTracker` has a `top` that only reads. The update can then also publish the leader's name for readers to load.
4. **Many machines:** Partition the stream by a hash of the name, so each experience lives on exactly one machine. Each machine reports its local leader with its total, and a small merge step picks the best one. This is correct because every total is complete on its machine. Splitting one name across machines would break this, because the global leader may lead on none of them. The merged answer can be slightly out of date, so I would agree on an acceptable delay.
5. **Repeated updates:** Give every update a unique id, and skip an id that was already applied. Ids can be forgotten after the longest time in which a repeat can arrive. If each source numbers its updates and delivers them in order, one last number per source is enough. The id and the new total must be saved together, or a crash between the two causes a double count.
6. **Testing:** I would cover an empty tracker, a tie, a leader that falls, negative totals and a total that returns to an old value. Then I would run random operations and compare every answer with a plain scan. Small deltas and few names make ties and repeated totals common.

**Pitfalls:**

- Starting the best value at 0 gives a wrong answer when every total is negative.
- A max-heap on `(total, name)` breaks ties toward the largest name. Negate only the total.
- Pushing the delta in place of the new total is an easy slip.
- Checking only that the name exists does not detect a stale entry. Compare the total as well.
- Popping a valid front entry during a query loses that experience.
- A cached leader without a heap fails when the leader's own total falls, because the second best is unknown.
- Floating-point totals can make the comparison with the stale entry or the tie rule unreliable. Use integer units.
- The basic heap grows with the number of updates. Say this before the interviewer asks.

**Source check:** The source shows no examples, so there is nothing to compare against. A different tie rule or empty answer in the real interview changes one line each.

**How to say it in the interview:**

1. "I want to confirm three rules: deltas can be negative, a tie goes to the smaller name, and an empty tracker returns nothing."
2. "A map with a scan gives fast updates and linear queries. Both operations are frequent, so I want the leader ready at the front of a heap."
3. "A heap cannot fix an entry in its middle quickly. I will push a new entry on each update, keep the true total in the map, and drop a stale entry only when it reaches the front."
4. "This is correct because each experience always has at least one true entry in the heap. A true entry at the front beats all the others."
5. "An update is logarithmic. A query is constant apart from the stale entries it pops, and each entry is popped at most once. Memory grows with updates, so I would rebuild the heap when it passes twice the number of experiences."
6. "I will test a falling leader, a tie, negative totals and a total that returns to an old value. Then I will compare random runs with the scan."
