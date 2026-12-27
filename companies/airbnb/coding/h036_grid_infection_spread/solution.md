# h036 solution: Grid infection spread with a diagonal follow-up

**Clarifying questions:**

- What should I return: the number of rounds, the final grid, or a count of infected people? The report does not say, so ask this first. I assume the number of rounds, and -1 when somebody stays healthy.
- Do all infections of one round happen at once? I assume yes.
- Can a cell be empty, and does an empty cell block the infection? I assume yes to both.
- Can several people be infected at the start? I assume yes, and I accept zero of them too.
- May I change the grid? I leave it unchanged.

**Brute force:** Simulate each round with a full scan. Read from today's grid and write new infections into a copy, so that they do not help each other in the same round. Stop when a scan changes nothing. With $p$ rounds the time is $O(mnp)$ and the space is $O(mn)$. A long winding corridor makes $p$ grow in proportion to $mn$, so the worst case is $O((mn)^2)$.

**Optimal approach:** Use a breadth-first search that starts from all infected people at once.

The key insight is that a person can fall sick in this round only if a neighbor fell sick in the previous round. An older patient has already infected all of its healthy neighbors. The search therefore needs to look only at the newest patients, which form the frontier.

1. Put every infected person in the first frontier and give each one round 0.
2. For each new round, look at the neighbors of each person in the frontier.
3. Give each neighbor who is healthy and has no round yet the current round. Put that neighbor in the next frontier.
4. Stop when the frontier is empty.
5. If a healthy person still has no round, return -1. Otherwise return the largest round.

Keep the directions in one table. The base version uses 4 pairs, and the follow-up adds 4 more. The loop does not change at all.

**Why it is optimal:** The search is correct because it reaches people in order of distance from the nearest starting patient. That distance, counted in steps through people, equals the round of infection.

The time also matches a lower bound. Take a grid where everybody is infected, so the answer is 0. Suppose that an algorithm answers 0 without reading some cell. Change that cell to a healthy person. The algorithm sees the same values and still answers 0, but the right answer is now 1, or -1 when the grid has only that cell. The worst case therefore needs $\Omega(mn)$ reads.

**Complexity:** Each person enters the frontier at most once and looks at 4 or 8 neighbors. The time is $O(mn)$ for any number of rounds. The space is $O(mn)$ for the table and the frontier. If the interviewer lets you change the grid, you can mark patients in place and drop the table, but the frontier can still be large.

**Variants:**

- **Diagonal spread:** Pass `diagonal=True`, which adds the 4 corner pairs to the table. The time stays $O(mn)$, with 8 checks per person where there were 4. The answer can change from -1 to a number, because a corner may be the only link between two people.
- **The round of each infection:** This table is what the search already fills. The base function reads its answer from it.
- **The worst first patient:** Each straight or corner link works in both directions. If person A can infect person B in the end, then B can also infect A. The people therefore split into connected groups, and any first patient infects exactly their own group. So you need the biggest group, and one walk over the grid finds it in $O(mn)$ time. The brute force starts a new search from every person and costs $O((mn)^2)$.

**Follow-ups:**

1. **Diagonal spread:** Only the direction table changes, as shown above. Say this early, because the reported candidate had little time left for it. On a full grid with one patient, the round of a person is the row distance plus the column distance in the base version. With diagonal spread it is the larger of the two. This gives a quick check by hand.
2. **Blocked corners:** Before a diagonal step from $(r, c)$ to $(r', c')$, look at the two side cells $(r, c')$ and $(r', c)$. Skip the step when both are empty. The cost stays $O(mn)$. If one side cell holds a person, the infection could also take two straight steps through that person. So the set of people who are reached is the same as in the base version, and only the number of rounds can change. It can shrink, and it never grows.
3. **Different step times:** Plain layers no longer work, because a path with more steps can be faster. Use Dijkstra's algorithm with all patients at time 0, which costs $O(mn \log(mn))$. The step times are only 2 and 3, so 4 rotating buckets of cells can replace the heap. That brings the time back to $O(mn)$.
4. **A radius for each person:** This is the bomb chain problem. A link now has a direction, because A may reach B while B does not reach A. Connected groups are therefore wrong. Build a directed graph and search from every person. With $P$ people and $E$ links, comparing all pairs costs $O(P^2)$ and the searches cost $O(P(P + E))$, which is $O(P^3)$ in the worst case.
5. **Threshold of k neighbors:** Keep a counter for each healthy person. Each new patient adds 1 to the counters of its healthy neighbors. A person falls sick when the counter reaches exactly $k$. The time is still $O(mn)$ for $k \ge 1$. The case $k = 0$ needs its own line, because everyone falls sick in round 1 without any neighbor.
6. **A grid over many machines:** Give each machine a block of the grid. In each round, a machine processes its own frontier and sends new infections on its border to the machines beside it. With diagonal spread it must also send corner cells to the machines that touch at a corner. Every machine finishes a round before the next one starts. The process ends when no machine reports a new infection.

**Pitfalls:**

- Changing the grid in place during a scan lets one round's infections help each other. `[[2,1,1]]` would then give 1, and the right answer is 2.
- Mark a person when you add them to the frontier. If you mark them when you take them out, the same person can be added many times.
- Do not count the last quiet round. An empty next frontier infects nobody.
- Return 0 when nobody is healthy, even if nobody is infected. A test for "no patient" that runs first would return -1 by mistake.
- Do not start one search per patient and add the results. All patients spread at the same time.
- Python accepts negative indices, so a missing lower bound check connects opposite borders of the grid.
- A recursive walk for variant 3 fails on long paths, because Python's default recursion limit is 1000. The code uses a stack.

**How to say it in the interview:**

1. "First I want to confirm the output. Do you want the number of rounds, and what should I return if somebody is never reached?"
2. "I could rescan the grid each round, but that repeats work. Only the people who fell sick in the last round can infect anyone new."
3. "So I run a breadth-first search from all patients at once, and each layer is one round."
4. "I keep the directions in a table, because the rules for who touches whom may change." Then write the code within about 15 minutes.
5. "I will run three tests: a single row, a person who cannot be reached, and a grid with no healthy person."
6. "For diagonal spread I add four pairs to the table. The loop and the $O(mn)$ time stay the same, and I will run a test where a corner is the only link."

Keep the opening short. The reported candidate talked for too long and could not run the tests for the follow-up.
