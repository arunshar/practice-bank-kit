# f002: Solution

**Clarifying questions:**

- Does `[a, b]` mean that `b` comes first?
- Can the pairs contain a cycle? If so, what should I return?
- Is there a batch boundary, or does each course start when its own prerequisites finish? The source example gives 20 with the boundary and 11 without it.
- Does a course wait for all its prerequisites, or is one enough?
- Do labels start at 0 or 1, and which entry of `times` belongs to the first course?
- Is there a limit on how many courses run at once? I assume that there is none.

**Brute force:** Try every arrangement of the $n$ courses and check each one against all $m$ pairs. This costs $O(n! \cdot (n + m))$ time and $O(n)$ extra space. A better simple method scans all the pairs again before each pick to find a course with no unfinished prerequisite. It costs $O(n \cdot (n + m))$ time.

**Optimal approach:** Use Kahn's algorithm, one wave at a time. Draw an arrow from each prerequisite to the course that needs it, and count the unfinished prerequisites of each course.

1. The first wave holds every course whose count is 0.
2. For each course in the wave, lower the count of each course that needs it.
3. A course whose count reaches 0 joins the next wave.
4. Stop when a wave is empty. If fewer than $n$ courses came out, a cycle exists.

The key insight is that a course is ready exactly when its count reaches 0. A course on a cycle waits for another course on the same cycle, so its count never reaches 0.

The converse also holds. Suppose that some courses never come out. Each of them still waits for a prerequisite that never came out. Walk from a stuck course to a stuck prerequisite again and again. The number of courses is finite, so the walk must repeat a course, and that repeat is a cycle.

A plain queue solves the base problem equally well. I keep the waves separate because the reported follow-ups need them.

**Dry run:** Take 4 courses and `[[1,0],[2,0],[3,1],[3,2]]`. The counts are `[0,1,1,2]`. The waves are `[0]`, `[1,2]` and `[3]`, so the order is `[0,1,2,3]`. For `[[1,0],[0,1]]` with 2 courses, the counts are `[1,1]`. The first wave is empty, so no course comes out and the answer is `False`.

**Practice target:** The source suggests writing this base solution from memory in less than five minutes.

**Why it is optimal:** The order form has to write $n$ labels, so it needs $\Omega(n)$ time. A correct method also has to read every pair of an input without a cycle. Suppose that it skips one pair. Replacing that pair with `[a, a]` creates a cycle, but the method would give the same answer, and that answer is now wrong. Together the order form needs $\Omega(n + m)$ time, and Kahn's algorithm matches it. The same argument about pairs covers `unit_total_time`, `batch_total_time` and `minimum_time`, because they must reject cycles. The two forms with durations also have to read all $n$ durations. The total is at least as large as any single duration, so an unread one could be raised above the answer.

**Complexity:** Each course joins one wave and each arrow is followed once. The total is $O(n + m)$ time and $O(n + m)$ space. With 2000 courses and no repeated pairs, a graph without a cycle has at most 1,999,000 pairs, so this is fast enough.

**Variants:**

1. **No batch boundary (`minimum_time`):** A course waits only for the prerequisite that finishes last. So $finish[v] = time[v] + \max(finish[p])$ over its prerequisites $p$, and the answer is the largest finish. I compute this in topological order with a queue, in $O(n + m)$ time.
   - No plan can be faster. By induction along the order, each course waits for all its prerequisites, and each of those ends no earlier than in our plan.
   - The answer is also the largest sum of durations along one chain of prerequisites. This chain is the critical path.
2. **Show a cycle (`find_cycle`):** After the waves end, every course that did not come out still waits for another such course. I store one of these for each stuck course and follow the links until a course repeats. The part from the first visit of that course is the cycle. The path reads "needs", so I reverse it to read "comes before". The time is $O(n + m)$. The stuck courses alone are not the answer, because some of them only come after a cycle.
3. **Course objects that can fail (`run_courses`):** I map ids to indices, check for a cycle first, and then run the queue. After each attempt I call `did_fail`. A failed course goes to the back of the queue and unlocks nothing.
   - The cycle check comes first because running a course can have side effects.
   - With $f$ failed attempts in total, the time is $O(n + m + f)$ plus the cost of the attempts.
   - For a class with `run() -> bool`, pass `did_fail=lambda course: not course.run()`.
   - In the source this class holds `id` and `prevCoursesList`. The Python names here are `course_id` and `prev_courses`.

**Follow-ups:**

1. **Unit durations (`unit_total_time`):** The answer is the number of waves. The wave number of a course equals the number of courses on its longest chain of prerequisites, itself included. A chain must run one course after another, so no plan beats the number of waves. The time is $O(n + m)$.
2. **Durations and batches (`batch_total_time`):** The waves do not change, because readiness depends only on finished batches. Each wave costs its longest duration, and the answer is the sum of these costs. In the source example, wave $\{2, 4\}$ costs $\max(10, 1) = 10$ and wave $\{1, 3\}$ costs $\max(1, 10) = 10$, so the total is 20. The time is $O(n + m)$.
3. **One prerequisite is enough (`any_prerequisite_time`):** Now $finish[v] = time[v] + \min(finish[p])$. This is a shortest path from the courses without prerequisites, where leaving course $p$ costs its duration. The answer is still the maximum finish over all courses.
   - **Method:** I use Dijkstra's algorithm with a heap ordered by finish time. Durations are not negative, so courses leave the heap in order of finish time. The first prerequisite that leaves is therefore the earliest one, and it fixes the start of the course.
   - **Cost:** Each course enters the heap only once, so the time is $O(m + n \log n)$ and the space is $O(n + m)$.
   - **Without a heap:** On a graph without cycles, I can take the minimum in topological order, which costs $O(n + m)$. I chose the heap version because it also handles a cycle that has a way in. Here `[[2,1],[2,3],[3,2]]` with durations `[2,3,4]` is fine. Course 2 starts at 2 after course 1, and course 3 starts at 5 and ends at 9.
   - **Why waves fail:** Take the pairs `[[3,1],[3,2],[4,2],[5,3]]` and the durations `[1,4,5,6,2]`. The heap version proceeds like this.

   | Course that ends | At time | Starts now | Its finish |
   |---|---|---|---|
   | 1 | 1 | 3 | 6 |
   | 2 | 4 | 4 | 10 |
   | 3 | 6 | 5 | 8 |
   | 5 | 8 | none | |
   | 4 | 10 | none | |

   The total is 10. Waves give $4 + 6 + 2 = 12$, because they hold course 3 back until course 2 ends. Waiting for all prerequisites without batches gives 11.
4. **Choose the batches (added for this bank):** Yes, the total can shrink. In the source example, the batches $\{4\}$, $\{2, 3\}$ and $\{1\}$ cost $1 + 10 + 1 = 12$, while the fixed rule gives 20. Long courses should share a batch.
   - For small $n$, I would search over sets of finished courses. Once I fix the longest duration of the next batch, I add every ready course that is no longer than that, because extra finished courses never hurt. This gives at most $2^n$ sets with at most $n$ choices each.
   - I do not know a polynomial method for the general case, and I would say so.
   - The total without batches is a lower bound, because the courses of one chain must sit in different batches.

**Pitfalls:**

- **Wrong timing model:** The two rules give 20 and 11 on the same input. Ask before you code, and repeat the example aloud.
- **Direction mistakes that stay hidden:** Reversing every pair keeps every chain, so `can_finish`, `unit_total_time` and `minimum_time` return the same answer. The source batch example also gives 20 both ways. Use an input such as `[[1,2]]` with durations `[5,1,4]`, where the batch total is 9 in one direction and 6 in the other.
- **Two numbering schemes:** The base form counts from 0 and the timed forms count from 1. A label of 0 in a timed form would read the last entry of a Python list, so the code checks labels first.
- **The last course taken:** In `minimum_time`, the last course to leave the queue does not have to be the last to finish. Keep the maximum over all courses.
- **A missing cycle check in the timed forms:** The loop still ends and returns a number that looks fine, but it leaves out the blocked courses.
- **Zero courses:** `find_order` returns `[]` both for a cycle and for zero courses. Call `can_finish` when that difference matters.
- **Repeated pairs:** A repeated pair raises the count twice and stores two arrows, so both sides stay in step. Removing duplicates on only one side breaks this.
- **Endless reruns:** A course that keeps failing would keep the queue busy forever. Agree on a limit.
- **Recursion:** A recursive search fails on a long chain, because Python's default recursion limit is 1000. Everything here is a loop, and a test runs a chain of 50,000 courses.

**How to say it in the interview:**

1. "Each course is a node, and `[a, b]` gives an arrow from b to a. Can the pairs contain a cycle, and should I reject it?"
2. "I count unfinished prerequisites and take all courses with count zero as one wave. If fewer than n courses come out, there is a cycle."
3. "Each course and each arrow is handled once, so this is O(n + m)." Then trace a chain of three courses and a cycle of two.
4. "For the timing part, does a batch have to finish before the next one starts? If so, I add the longest duration of each wave. On your example that gives 10 plus 10."
5. "Without the boundary, a course starts at the latest finish of its prerequisites, and the answer is the largest finish. The same example gives 11."
6. "If one prerequisite is enough, the latest finish becomes the earliest finish. That is a shortest path, so I use a heap ordered by finish time."
