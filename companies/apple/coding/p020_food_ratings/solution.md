# p020: Food rating system, solution

**Clarifying questions:**

- Can two foods share a name, or can one food belong to two cuisines? The standard problem says no to both.
- Who wins a tie? The smaller name in dictionary order wins.
- Can a query name an unknown cuisine? The input promises that it cannot, and I raise an error if it does.
- Is the list of foods fixed after construction? It is fixed in the base problem.
- Are updates or queries more common? This decides whether a simple scan would be enough.

**Brute force:** Keep one map from food to cuisine and rating. An update costs $O(1)$. A query scans all $n$ foods, so it costs $O(n)$. With $2 \cdot 10^4$ foods and $2 \cdot 10^4$ queries, that is about $4 \cdot 10^8$ checks, which is too slow in Python.

**Optimal approach:** Keep two maps that hold the true cuisine and the true rating of each food. Also keep one min-heap per cuisine with entries `(-rating, food)`. Python compares tuples from left to right, so the smallest entry has the highest rating and then the smallest name.

The hard part is an update, because a heap cannot find an entry in its middle quickly. The key insight is that the old entry can stay there. An update writes the new rating to the map and pushes a new entry. A query looks at the top entry and compares it with the map. If the two ratings differ, the entry is out of date, so the query pops it and looks again. This technique is called lazy deletion.

The result is correct for two reasons:

1. Every food has at least one entry with its current rating. The constructor or the latest real change pushed that entry, and a query pops only entries that disagree with the map.
2. Suppose the top entry agrees with the map. Every other food also has a current entry in the heap, and that entry is not smaller than the top. So no food has a higher rating, or the same rating with a smaller name.

A rating can return to an old value, such as 5, then 9, then 5. The heap then holds two equal entries for the food. Both are true, so either one gives the right answer.

**Why it is optimal:** Consider solutions that learn about ratings only by comparing them. Take $n$ foods in one cuisine with different ratings above 1. Repeat this pair of calls $n$ times: ask for the best food, then set its rating to 1. The answers list the foods from best to worst, so the calls have sorted the ratings. Comparison sorting needs at least $\log_2(n!)$ comparisons in the worst case, which is $\Omega(n \log n)$. A constructor that takes $O(n)$ time therefore leaves $\Omega(\log n)$ amortized time for each query and update pair. The heap reaches this bound when $q$ is at most polynomial in $n$, because then $\log(n+q) = O(\log n)$. Methods that use the bits of integer ratings are outside this argument.

**Complexity:** There are $n$ foods, and $q$ counts the updates and queries together. Names have at most 10 letters, so one comparison counts as $O(1)$.

- The constructor takes $O(n)$ time, because `heapify` is linear.
- An update takes $O(\log(n+q))$ time.
- A query that pops $k$ old entries takes $O(1 + k \log(n+q))$ time. One query can be slow, but each entry is popped at most once.
- The total time is $O(n + q \log(n+q))$. Each food keeps a true entry in the heap, so the total number of pops is at most the number of updates.
- The space is $O(n+q)$, because old entries stay until they reach the top.

**Variants:**

- **Changing menu:** `removeFood` deletes the food from the map and leaves its heap entries alone. The check at the top must now compare the cuisine as well as the rating. Otherwise a food that moved to another cuisine with the same rating would still look valid in its old heap.
- **Top k:** Pop entries until $k$ different current foods are found, then push those back. Two equal entries leave the heap one after the other, so comparing with the last picked entry removes duplicates. With $s$ discarded entries, the cost is $O((k+s) \log m)$ for a heap of size $m$.
- **Limited memory:** Rebuild a heap from its current entries when its size passes twice the number of foods in the cuisine. A rebuild costs linear time and leaves one entry per food. At least a constant fraction of that many updates or removals must happen before the next rebuild, so the amortized cost of a rebuild is $O(1)$ per change. The total number of records is then at most $2n$.

**Follow-ups:**

1. **Which test cases matter most?** The page's hidden tests reportedly cover normal use, name ties, cleanup of old entries, a cuisine with one food, and separate cuisines. I add four more:
   - The best food drops, which catches code that never discards old entries.
   - A rating returns to an earlier value, which catches wrong handling of duplicates.
   - One name is the start of another in a tie.
   - A seeded random run is compared with a plain scan. Small rating ranges make ties and repeated values common.
2. **How would you do it in Java or C++?** I would use a map plus one ordered set per cuisine, `TreeSet` in Java or `std::set` in C++. An update removes the old `(rating, name)` pair and inserts the new one, so it takes $O(\log n)$ time in the worst case. The space is $O(n)$. In Java the removal must happen before the rating of a stored object changes, because the comparator would otherwise search in the wrong place. A Java `PriorityQueue` works with lazy deletion, but its `remove(Object)` is linear.
3. **What about many threads?** A query can pop entries, so it is also a write. A shared read lock around `highestRated` would be a bug. One mutex for each cuisine is enough here, because the foods and cuisines are fixed and the update of a rating and its heap can happen under the same lock. With an ordered set, queries only read, so a read-write lock becomes useful.
4. **What if the rating is an average of votes?** Store the sum and the count for each food, and push a new entry after each vote. Compare averages exactly, for example with `fractions.Fraction`, or accept rounding and say so. A food with one perfect vote would then beat a popular food, so I would ask whether to pull small samples toward the overall mean.
5. **How do you make the slowest query fast?** Lazy deletion gives a good amortized time, but one query may pop many entries. An ordered set makes a query $O(\log n)$, or $O(1)$ if the best entry is cached. Python's standard library has no ordered set. There I would write a heap that stores the position of each food and moves the food up or down on an update. It uses $O(n)$ space, updates in $O(\log n)$ and answers in $O(1)$.

**Pitfalls:**

- A max-heap on `(rating, food)` breaks ties toward the largest name. Negate only the rating and keep the name as it is.
- The heap entry must be compared with the current rating in the map. Checking only that the food exists returns old answers.
- Popping a valid top during a query loses the food. The query must look first and pop only entries that are out of date.
- Changing a tuple in the middle of the heap list and calling `heapify` costs $O(n)$ for each update.
- Mapping cuisines with `defaultdict` hides a wrong cuisine name, because the lookup creates an empty heap and the function returns `None`.
- The lazy heap grows with the number of updates. Say this before the interviewer asks.

**How to say it in the interview:**

1. "I will confirm the tie rule and whether the food list is fixed. Then I will write the class and its tests."
2. "A scan gives constant updates and linear queries. That is too slow for twenty thousand of each, so I want the best food of each cuisine ready at the top of a heap."
3. "A heap cannot remove an entry from the middle quickly. I will leave old entries in place, keep the true rating in a map, and discard an old entry only when it reaches the top."
4. "This is correct because each food always has one true entry in the heap. The first true entry at the top therefore beats every other food."
5. "The constructor is linear, an update is logarithmic, and a query is logarithmic when averaged over the updates. The cost is extra memory for old entries, and I can rebuild a heap when more than half of it is old."
6. "For tests I will run your example, a tie, a drop of the best food, a rating that returns to an old value, and a random comparison with the scan."
