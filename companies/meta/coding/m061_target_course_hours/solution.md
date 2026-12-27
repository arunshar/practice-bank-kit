# m061 solution: Minimum hours to finish target courses

The source gives a short summary and no examples, so there is no source example to dispute. It also leaves open whether courses can run at the same time. The base solution allows that, and the first variant covers one course at a time.

**Clarifying questions:**

- Can I study several courses at the same time? This is the most important question. I assume yes, with no limit.
- Do courses start at any hour, or only when a shared term starts? I assume any hour.
- Does a pair `(a, b)` mean that `b` comes before `a`? I assume yes.
- What do I return when needed courses form a cycle? I return `-1`.
- Can a target be a prerequisite of another target, and can targets repeat? I allow both.
- Can a course take zero hours? I allow it.

**Brute force:** Start at each target and follow every prerequisite chain backward by recursion, without storing results. The answer is the largest total of hours on any chain. A graph with $n$ courses in layers of two, where each course needs both courses in the layer before, has about $2^{n/2}$ chains. The time is therefore exponential in the worst case.

**Optimal approach:** Keep only the courses that the targets need, and then compute the earliest finish time of each one in prerequisite order.

1. Store the direct prerequisites of each course.
2. Put all targets on one stack and walk backward through prerequisites. Mark each course once. The marked courses are exactly the needed ones.
3. Run a topological sort (Kahn's algorithm) on the marked courses. It outputs a course only after all its prerequisites. If some marked course is never output, there is a cycle, so return `-1`.
4. Go through that order and compute $\text{finish}(c) = \text{hours}(c) + \max_{p} \text{finish}(p)$, where $p$ ranges over the direct prerequisites of $c$. The maximum is 0 when there are none.
5. Return the largest finish time, or 0 when there are no targets.

The key insight is that a course waits only for its slowest prerequisite. Its earliest finish time is therefore the heaviest chain that ends at it. Each course needs one stored number, even when many chains pass through it.

**Example trace:** Take hours `[3, 2, 4, 1, 9]`, pairs `(2, 0), (2, 1), (3, 2)` and target 3. The backward walk marks 3, 2, 1 and 0, and it never reaches course 4. Courses 0 and 1 finish at hours 3 and 2. Course 2 finishes at $\max(3, 2) + 4 = 7$, and course 3 finishes at $7 + 1 = 8$.

**Why it is optimal:** The proof has two parts.

- **The answer is right:** Every plan must include all needed courses. The courses on one chain must run one after another, so no plan can finish a target before the total hours of any chain that ends at it. The finish times above meet that bound, because each course starts as soon as its slowest prerequisite ends. Extra courses cannot shorten any chain.
- **The time is right:** Let $E$ be the number of pairs. Take one chain through all $n$ courses, with every course a target. The answer is the sum of all hours, so a method that skips one hour value would miss a change to it. A method that skips one pair would miss a change of that pair to `(c, c)`, which makes the answer `-1`. So $\Omega(n + E)$ reads are needed in the worst case, and the method matches this up to a constant factor.

**Complexity:** Let $T$ be the length of the target list and $D$ the length of the completed list. All four functions take $O(n + E + T + D)$ time and $O(n + E)$ extra memory. Dictionary operations count as expected constant time. $D$ is 0 except in the third variant.

**Variants:**

- **One course at a time:** Every needed course must be taken, and no two can overlap. The answer is the sum of the needed hours, and a topological order reaches it without gaps. The sort is still needed to detect a cycle.
- **Earliest schedule:** Return `(finish - hours, finish)` for each needed course from the same calculation. No valid plan can start a course earlier than this.
- **Some courses are already finished:** Drop every pair whose prerequisite is completed, and drop completed targets. The backward walk then never reaches a completed course. The rest is the base problem. A prerequisite of a completed course can still be needed through another course, and the backward walk finds it there.

**Follow-ups:**

1. **Disconnected graph:** The code needs no special case. The backward walk starts from all targets at once, so it reaches the needed courses in every part. Kahn's algorithm starts from every course with no prerequisites, wherever it sits. Separate parts run side by side, so the answer is the largest finish time over all parts. With one course at a time, the parts add up. The candidate suggested splitting the graph and sorting each part, which also works but adds code. The interviewer accepted the idea in words and did not ask for code.
2. **Courses that force the total:** For each course, remember the prerequisite with the largest finish time. Start at a target with the largest finish time and follow those links back. This gives a critical chain, and its hours add up to the answer. Shortening a course outside this chain does not reduce the total.
3. **At most `k` courses at once:** The problem becomes NP-hard. With $k = 2$ and no prerequisites, asking whether everything fits in half of the total hours is the Partition problem. The answer is at least the heaviest chain, and it is also at least the total hours divided by $k$. A practical method starts a ready course whenever a slot is free, and it prefers the course with the heaviest chain after it. Graham's known result says that any such greedy schedule takes at most $2 - 1/k$ times the best time. Small inputs can use an exact search.
4. **The hours of one course go up:** Store the heaviest chain that ends at each course and the heaviest chain that starts at it, among needed courses. Their sum minus the course's own hours is the heaviest chain through it. If course $c$ grows by $d$ hours, the new answer is the larger of the old answer and that chain plus $d$. This takes $O(1)$ time for one change. Several changes in a row need updated chain values. A decrease can move the critical chain elsewhere, so I would rerun the linear method.
5. **Reporting a cycle:** Kahn's algorithm leaves some courses unprocessed, and each of them has an unprocessed prerequisite. Start at any one and keep stepping to an unprocessed prerequisite until a course repeats. The steps between the two visits form a cycle, and I would show those courses.

**Pitfalls:**

- **Adding the longest course of each level:** This is wrong when courses can start at any hour. For hours `[1, 10, 10, 1]` with chains 0 then 1 and 2 then 3, the level method gives $10 + 10 = 20$. The right answer is 11. The level method fits a different rule, where nobody starts the next level until the current level ends.
- **Including courses on the same level:** A course that shares a prerequisite with a target is not needed. The candidate said that a search level by level is needed to leave such courses out. The levels are not needed. Any backward walk from the targets leaves them out, because it follows only prerequisites.
- **Checking the whole graph for cycles:** A cycle among courses that are not needed must not change the result.
- **Setting the finish time on the first visit:** A plain breadth-first search may reach a course by a short chain first. Wait until all its prerequisites are done.
- **Reversing the pairs:** Say the direction aloud, and check it on a two-course example.
- **Using recursion:** A chain of 200,000 courses exceeds Python's default recursion limit of 1000. The code uses loops.
- **Accepting negative course numbers:** Python would read them from the end of a list without an error, so the code raises `ValueError`.

**How to say it in the interview:**

1. "First, can I study several courses at the same time? If only one at a time, the answer is the sum of the needed hours. If there is no limit, it is the heaviest prerequisite chain."
2. "I walk backward from all the targets together. This keeps only the courses I need, and it covers targets in separate parts of the graph."
3. "I sort those courses so that prerequisites come first. If the sort cannot finish, there is a cycle and I return -1."
4. "Each course finishes at its own hours plus the latest finish among its prerequisites. The answer is the largest finish time."
5. "I will trace a small case with two separate chains, because adding up levels would give the wrong answer there."
6. "Time and memory are linear in the courses and pairs. If you limit me to `k` courses at once, the problem becomes NP-hard, and I would use a greedy schedule."
