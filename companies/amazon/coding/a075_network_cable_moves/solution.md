# a075: Solution

**Clarifying questions:**

- Can two cables join the same pair of computers? I assume yes, and each one can move.
- Can a cable join a computer to itself? The source says no, so I reject it.
- May a move use any cable, and may it land between any two computers? Yes to both.
- Do you want only the count, or also the list of moves? The base problem wants the count.

**Brute force:** Treat each layout of the cables as a state, and run a breadth-first search over moves until a connected layout appears. There are $P = n(n-1)/2$ possible pairs, so there are $\binom{P+m-1}{m}$ layouts with parallel cables allowed. Each layout has up to $mP$ moves. This works only for tiny inputs, and the tests use it as the reference answer.

A simpler polynomial method takes the cables one at a time. It unplugs a cable and searches the graph to see whether its two ends are still linked. If they are, the cable is spare and stays out, and otherwise it goes back in. The method then counts the groups, and the answer is that count minus 1 if there are enough spare cables. This costs $O((m+1)(n+m))$ time.

**Optimal approach:** Call a set of linked computers a group. The key insight is that only two numbers matter: the cable count $m$ and the group count $k$.

1. If $m < n - 1$, return $-1$, because connecting $n$ computers takes at least $n - 1$ cables.
2. Otherwise count the groups with union-find. Start with $n$ groups, and subtract one each time a cable joins two different groups.
3. Return $k - 1$. Each move can bring one more group into the network.

We never need to pick the spare cables to get the count. The cable count already proves that there are enough of them.

**Why it is optimal:**

- **Feasibility:** A move keeps the number of cables at $m$. A connected graph on $n$ nodes needs at least $n - 1$ edges, since each edge lowers the group count by at most one from its start at $n$. So $m < n - 1$ can never work.
- **Lower bound:** Unplugging a cable cannot lower the group count. Plugging it back in lowers the count by at most one. Going from $k$ groups to one therefore takes at least $k - 1$ moves.
- **Enough spare cables:** While scanning the list, exactly $n - k$ cables merge two groups. The other $m - (n - k)$ cables are spare, and unplugging all of them leaves the groups unchanged. When $m \ge n - 1$, the spare count is at least $(n - 1) - (n - k) = k - 1$. So $k - 1$ moves are enough, and the lower bound is met.

**Complexity:** The scan takes $O(m\,\alpha(n))$ time, where $\alpha$ is the inverse Ackermann function and is below 5 for any practical size. Setting up the arrays takes $O(n)$ time and space. The early return means that we build them only when $n \le m + 1$, so for $m \ge 1$ the total time stays $O(m\,\alpha(n))$. For $n \ge 3$ and $m \ge n - 1$, any correct method has to look at every cable in the worst case, since one unread cable can decide whether a group is joined.

A graph search also works in $O(n + m)$ time. It needs $O(n + m)$ space for the neighbor lists, while union-find needs only $O(n)$ beyond the input.

**Variants:** The source shows none. The function `min_cable_moves_from_text` handles the text format from the problem page.

**Follow-ups:** These are practice follow-ups, because the source shows none.

1. **Return the moves:** During the scan, save the position of every cable whose ends were already in one group. These are the spare cables. Then pick one computer from each group, choose one group as the hub, and send one spare cable from the hub to each other group. The function `plan_cable_moves` does this in $O(n + m\,\alpha(n))$ time. Do not move a cable that merged two groups during the scan, because the groups were counted with that cable in place.
2. **Cables arrive one at a time:** Union-find already handles additions. Keep the group count, and report $k - 1$ once at least $n - 1$ cables exist and $-1$ before that. Each arrival costs amortized $O(\alpha(n))$ time. The function is `running_cable_moves`.
3. **Cables fail in a known order:** Union-find has no cheap way to split a group, so I process time backwards. I add the cables that survive, then add the failed cables from last to first, and read the answers in reverse. A test does this with `running_cable_moves`. If the failures are not known in advance, the problem becomes fully dynamic connectivity. The Holm, de Lichtenberg and Thorup structure supports it in amortized $O(\log^2 n)$ time per update. In an interview I would describe it and not code it.
4. **The cable list does not fit in memory:** The scan reads each cable once and in any order, so I stream the file and keep two arrays of size $n$ and a cable counter. The $-1$ check then moves to the end, because $m$ may be unknown until the file ends. With several machines, each one can reduce its share to at most $n - 1$ merging cables. One machine then merges those short lists and adds up the raw cable counts.

**Pitfalls:**

- Returning $k - 1$ without the cable check is wrong. Example 3 has $k = 3$, but the answer is $-1$.
- Writing the check as $m \le n - 1$ is wrong. Exactly $n - 1$ cables can be enough.
- Removing duplicate cables first is wrong, because a parallel cable is a spare that can move.
- A negative label does not crash in Python. It reads from the end of the list and gives a wrong answer, so the code validates labels.
- A recursive find or a recursive graph search can pass Python's default recursion limit of 1000. Both the code and the tests use loops.
- The spare cables do not have to sit in one group. They can come from any group that has a cycle.

**How to say it in the interview:**

1. "First I will confirm that parallel cables are allowed and that I return only the count."
2. "A move never changes the number of cables. If there are fewer than $n - 1$, the answer is $-1$."
3. "One move can lower the number of groups by at most one, so I need at least $k - 1$ moves for $k$ groups."
4. "With at least $n - 1$ cables there are at least $k - 1$ spare ones, so $k - 1$ is also enough."
5. "I will count groups with union-find, using union by size and path halving. The time is nearly linear."
6. "Let me trace example 2. Five cables meet the limit of five, the groups are {0,1,2,3}, {4} and {5}, and the answer is 2."

Assume that nothing runs in the interview editor, so do the trace in step 6 by hand.
