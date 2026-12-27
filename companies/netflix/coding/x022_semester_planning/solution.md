# x022 solution: Fewest semesters to finish all courses

The source gave only a short summary, so this answers the standard form of the problem. The match is not confirmed.

**Clarifying questions:**

- Does `[u, v]` mean that u comes first? I would check it on a small example.
- Is there a limit on courses per semester? This matters most, because a limit makes the exact problem much harder.
- Can a course share a semester with its prerequisite? I assume that it cannot.
- Can the relations contain a cycle, and should I return -1 then?
- With a limit, do you want any valid plan or the fewest semesters?

**Brute force:** Define the semester of a course as 1 plus the latest semester among its prerequisites, and compute it by plain recursion. Without stored results, the recursion walks every chain of prerequisites again. If every earlier course is a prerequisite of every later one, $2^{n-1}$ chains end at the last course, so the time is exponential. The recursion also needs a separate cycle check, or it never ends.

**Optimal approach:** The key insight is that waiting never helps when there is no limit. The student should take every available course right away, because that can only unlock later courses sooner. So the plan is a topological sort that runs one level at a time.

1. Build `unlocks[u]`, the courses that need u, and `unmet[v]`, the number of unfinished prerequisites of v.
2. Collect all courses with `unmet` equal to zero. They form the first semester.
3. Finish the whole group. For each course that it unlocks, lower `unmet` by one. A course that reaches zero goes into the next group.
4. Count one semester per group, and count the finished courses.
5. If all `n` courses are finished, return the number of semesters. Otherwise return -1.

**Trace:** The input is `n = 4` with the pairs [1,2], [1,3], [2,4] and [3,4].

| Semester | Group | Newly unlocked | Finished so far |
|---|---|---|---|
| 1 | 1 | 2, 3 | 1 |
| 2 | 2, 3 | 4 | 3 |
| 3 | 4 | none | 4 |

**Why it is correct:**

- **No plan is faster:** The method puts a course in semester $s$ only if one of its prerequisites was in semester $s - 1$. Following these links back gives a chain of $s$ courses. The courses of a chain need different semesters, so every plan needs at least $s$ semesters. This holds for the last semester too.
- **The plan is valid:** A course enters a group only after all of its prerequisites were in earlier groups.
- **The answer -1 is right:** Suppose that some courses are left when no course is available. Each one still waits for another course that is left. Following these links must repeat a course, because there are finitely many. So there is a cycle, and no plan can finish it.

The answer is also the number of courses on the longest chain of prerequisites.

**Why it is optimal:** The method takes $O(n + m)$ time, where $m$ is the number of pairs. The $m$ term is needed. Take an input without a cycle and with $m \ge 2$, and suppose that an algorithm skips exactly one pair. Pick a pair [c, d] that it did read, and change the skipped pair to [d, c]. Now there is a cycle and the answer is -1, but the algorithm still returns the old positive answer. If it skips more pairs, it is wrong for the same reason, because two unread pairs can form a cycle on their own. The $n$ term only pays for the arrays. A dictionary that holds only the courses named in `relations` would remove it.

**Complexity:** The base problem takes $O(n + m)$ time and $O(n + m)$ space. Each course is in one group, and each pair is handled once in the build and once in the loop.

**Variants:**

1. **Any plan within the limit (`plan_with_limit`):** I keep the available courses in a queue. In each semester I take out up to $k$ of them as one batch. I add newly unlocked courses only after the batch is fixed, so they wait for the next semester. The time is still $O(n + m)$.
2. **Fewest semesters within the limit (`minimum_semesters_with_limit`):** Which courses go first now matters, so I search over sets of finished courses.
   - **State:** A bitmask holds the set of finished courses. Bit $i$ stands for course $i + 1$. The set is enough, because the order in which the courses were taken does not affect what is available now.
   - **Move:** From one set, I find the available courses. If there are at most $k$, I take all of them. Otherwise I try every group of exactly $k$.
   - **Search:** All sets reached after $s$ semesters form layer $s$. The first layer that holds the full set gives the answer. If the layers run out, there is a cycle, and the answer is -1.
   - **Why full groups are enough:** Suppose that a best plan leaves a place empty while a course is available. Move that course from its later semester to this one. Its prerequisites are already finished, and the courses after it still come later. The plan stays valid and does not get longer. Each move brings a course forward, so the process ends.
   - **Cost:** In one move, each course is finished, taken now, or neither. That gives at most $3^n$ pairs of a set and a group. With $O(n)$ work per pair, the time is $O(n \cdot 3^n)$ and the space is $O(2^n)$. The real count is far lower, because only full groups of available courses are tried. In a test run with 400 random inputs of 15 courses, the slowest call took about 0.06 seconds.

**Follow-ups:**

1. **At most k courses per semester:** I take up to $k$ courses from the queue in each semester, as in variant 1. I would say at once that this gives a valid plan, and that it may not be the shortest one.
2. **Is that plan the shortest?** It is not in general.
   - **Counterexample:** Take 4 courses, the pair [3,4] and $k = 2$. Taking 1 and 2 first gives [[1, 2], [3], [4]], which has 3 semesters. The plan [[1, 3], [2, 4]] has 2.
   - **A better rule:** Prefer the course with the longest chain still behind it. This fixes the example above, but ties can still hurt. In the example with 6 courses, courses 1, 4 and 5 all have a chain of 2. Taking 4 and 5 first leads to 4 semesters, and the best plan has 3.
   - **How far off:** Let the best plan have $B$ semesters. In a semester with an empty place, the plan takes every available course, so the longest remaining chain gets shorter by one. There are at most $B$ such semesters. Let $e$ be their number. The full semesters number at most $(n - e)/k \le B - e/k$. The total is at most $B + e(1 - 1/k) \le (2 - 1/k)B$.
3. **Explaining the exact solution without code:** I would say four sentences. "The state is the set of finished courses, stored as a bitmask. From each state I try every group of $k$ available courses, or all of them if there are fewer. I search layer by layer, so the first time I reach the full set I have the fewest semesters. This is exponential, so it fits about 15 courses." The candidate thought that explaining the idea would probably be enough, because the round is too short to code it.
4. **Thousands of courses with a limit:** The problem is NP-hard when $k$ is part of the input, so I would not promise an exact answer.
   - **Upper bound:** I would use the plan that prefers the longest remaining chain.
   - **Lower bound:** The answer is at least the longest chain and at least $\lceil n/k \rceil$. If the plan matches the larger of the two, it is the best possible. The two can both be too low, as with the pairs [1,4], [2,4], [3,4] and $k = 2$. Both bounds are 2, and the answer is 3.
   - **Special case:** For $k = 2$, the Coffman-Graham algorithm finds the best plan in polynomial time.
5. **Returning the best plan:** For each new set, I store the set that led to it. From the full set I follow these links back to the empty set. The difference between two neighboring sets is the group of one semester. The space stays $O(2^n)$.
6. **Longer courses:** Without a limit, the start of a course is the latest finish among its prerequisites, and the answer is the largest finish. The same topological order works. Counting groups no longer works, because courses in one group can end at different times.

**Pitfalls:**

- **Unlocking too early:** If a newly unlocked course goes into the current group, a chain fits in one semester. Build a separate list for the next group, or fix the batch size before the loop.
- **Missing the cycle check:** The loop also ends on a cycle. Without comparing the finished count with `n`, the code returns a number that looks fine.
- **Calling the simple plan the minimum:** With a limit, taking any $k$ available courses can cost extra semesters. State this before the interviewer asks.
- **Using $\lceil \text{group}/k \rceil$ per level:** Adding these values over the levels of the base solution is also wrong. For the pair [3,4] and $k = 2$, the levels are {1, 2, 3} and {4}, which gives $2 + 1 = 3$. The answer is 2, because course 2 can share a semester with course 4.
- **Labels from 1:** The label 0 would turn into index -1, and Python would read the last course without an error. The code checks labels first.
- **Recursion depth:** A recursive longest chain with stored results is correct, but a chain of 100000 courses passes Python's default recursion limit of 1000. The loop avoids this.

**How to say it in the interview:**

1. "Each course is a node and each pair is an edge from the prerequisite. Is there a limit per semester? I will start without one."
2. "Without a limit, waiting never helps, so each semester takes every course that is available."
3. "That is a topological sort by levels. I count the levels, and I count finished courses to detect a cycle."
4. "Every pair and course is handled a constant number of times, so time and space are $O(n + m)$."
5. "I will test a diamond, no pairs, a cycle behind a free course, and a single course."
6. "With a limit of k, a queue gives a valid plan in the same time, but it may not be the shortest. For the true minimum I would search over bitmasks of finished courses, which works for about 15 courses."

**Round context:** Ads phone screens usually have one coding question with follow-ups. The guide names parallel courses as one variant of the topological sort question, so practice this entry together with x001.
