# a002 solution: Services made unavailable by a shutdown

**Clarifying questions:**

- Does an edge point from the consumer to the dependency, or the other way? I would restate it with the example: "A needs B, so losing B breaks A."
- Is the graph guaranteed to have no cycle?
- Should the services that were shut down appear in the output?
- Can pairs or names repeat, and can the shut-down set be empty?
- Does losing one dependency break a service, or are there backups?
- Do you want a set of affected services, an order, or a cycle check?

**Brute force:** Keep a set of services that are down. Scan every pair, and add the consumer whenever its dependency is down. Repeat the scan until nothing changes. Each scan that continues adds at least one service, so there are at most $V$ useful scans and one final scan. The time is $O(V \cdot E)$ and the extra space is $O(V)$. A long chain listed in the worst order reaches that bound.

**Optimal approach:** The key insight is that failure moves in the opposite direction to the arrows in the input. The pair `(A, B)` says that A needs B, but the failure travels from B to A. So I build a map from each dependency to its consumers. The answer is every node that the shut-down services can reach in that map.

1. Build `dependents[dependency]`, the list of its direct consumers.
2. Put all shut-down services in a queue and in a `seen` set.
3. Take a service from the front of the queue. Add each consumer that is not in `seen` to both the set and the queue.
4. When the queue is empty, return `seen` without the shut-down services.

All the seeds start together, so one pass covers the whole set. A separate search per seed would repeat work wherever their consumers overlap.

**Trace of the source example:** The map is `B: [A, C]` and `C: [D]`.

| Step | Taken | Newly marked | Queue after |
|---|---|---|---|
| start | | B | B |
| 1 | B | A, C | A, C |
| 2 | A | none | C |
| 3 | C | D | D |
| 4 | D | none | empty |

The marked set is {B, A, C, D}. Removing the seed B leaves {A, C, D}.

**Why it is correct:** Every marked service has a chain of dependencies back to a seed, because each one was added through a direct dependency that was already marked. For the other direction, take any affected service and its chain from a seed. The seed is marked. Whenever one service on the chain is marked, it is later taken from the queue, and then the next one is marked. So the whole chain is marked.

**Why it is optimal:** With an unsorted list of pairs, any correct algorithm must read every pair in the worst case. Suppose that it skips one pair while the seed set is {S} and no pair it read mentions S. Changing the skipped pair to `(X, S)`, with a new name X, adds X to the answer, but the algorithm would return the same output as before. It must also read every seed, by a similar argument. That gives a lower bound of $\Omega(E + S)$ for $S$ seeds, and the algorithm matches it. Here $V$ counts the names that appear, so $V \le 2E + S$.

**Complexity:** The time is $O(V + E)$ in expectation, because the code uses hash tables and treats a name comparison as constant time. Each service enters the queue at most once, and each pair is looked at once in the build and at most once in the search. The space is $O(V + E)$ for the map, the set and the queue.

**Topological sort is not required here:** The source labels this question as a topological sort, but the base problem needs only reachability. A service fails when any one dependency fails, so the first failed dependency settles it. Kahn's algorithm is needed when a node must wait for all of its inputs, as in the course and recipe variants. It would also be the right tool if a service had backups and failed only after losing all of them. A plain search has another advantage, because a cycle in bad data does not break it.

**Variants:**

1. **Map input (`affected_from_dependents`):** The map already has the direction we need, so the build step disappears. The search itself then touches only the affected part of the graph. This implementation also checks the whole map for bad names, which costs $O(V + E)$. If the map went from each service to its own dependencies, I would reverse it first.
2. **Class version (`ServiceRegistry`):** The constructor builds the reversed map once in $O(V + E)$. Each `shutdown` call then costs time proportional to the seeds, the affected services and their outgoing edges. This is the better design when the operations team asks many what-if questions.
3. **Courses (`can_finish_courses`):** Count the unmet prerequisites of each course, and queue every course with a count of zero. Taking a course lowers the count of each course that needs it. All courses can be finished exactly when all $n$ come out of the queue. Any course on a cycle waits for another course on the cycle, so none of them reaches zero. The cost is $O(n + E)$.
4. **Recipes (`makeable_items`):** This is the same counting idea with supplies as the starting queue. An item is ready when its count of missing ingredients reaches zero. The code counts distinct ingredients, and it queues each name once, even when an item is also a supply. The cost is linear in the total size of the ingredient lists and the supplies.
5. **Parallel courses (`minimum_months`):** A course can start when its slowest prerequisite ends. Processing courses in a valid order means that each start value is final when we read it. The answer is the largest finish value, which is the heaviest path in the graph. The cost is $O(n + E)$.

**Follow-ups:**

1. **Return one valid course order:** The order in which Kahn's algorithm releases courses is already valid, because a course is released only after all its prerequisites. `course_order` returns that list, or `None` when fewer than $n$ courses come out. If the smallest valid order were wanted, I would replace the queue with a min-heap, and the time would become $O(n \log n + E)$.
2. **Return the courses on a cycle:** The courses left over after Kahn's algorithm are not the answer by themselves. They also include courses that merely wait for a cycle. Every left-over course still has a left-over prerequisite, so I keep one such prerequisite for each. I start at any left-over course and follow those links. There are finitely many courses, so one must repeat, and the part of the walk from its first visit is a cycle. I reverse it to get prerequisite order. The cost stays $O(n + E)$. A DFS with "visiting" and "visited" marks also works, because an edge into a "visiting" course closes a cycle.
3. **Another approach:** Depth-first search over the same reversed map gives the same set with the same time bound. `affected_services_alternative` uses an explicit stack, because Python's default recursion limit of 1000 would break a recursive version on a long chain. A third option works through the services in topological order and marks each one that has a failed dependency. It needs the full graph and the no-cycle guarantee, so I prefer the search.
4. **BFS or DFS:** The main solution is BFS. It takes services from the front of a first-in, first-out queue, so it finishes all services at one distance from the seeds before the next distance. I would give that reason and keep the answer when asked again. The alternative takes from the end of a stack and marks each service when it is popped, so it is DFS.
5. **Costs and a trace:** The time and space are both $O(V + E)$, and the table above is the trace to do by hand.

**Pitfalls:**

- Building the map in the wrong direction is the most common bug. With the source example, the wrong map returns the empty set for {B}, so one quick trace catches it.
- Marking a service only when it leaves the queue lets a shared consumer enter the queue many times.
- Returning the seeds, or returning a seed because it depends on another seed, breaks the agreed output rule.
- Iterating over a bare string such as `"DB"` treats it as two services, D and B.
- A negative course label indexes from the end of a Python list and gives a wrong answer with no error.
- Reporting all left-over courses as "the cycle" is wrong when other courses only depend on the cycle.
- Some interviewers mainly use another language, such as Java. Write plain Python, and explain each idiom as you use it.

**Practice plan:** The source suggests these drills.

1. Solve LC 207 and LC 210 with Kahn's algorithm and with DFS. Then solve LC 2115 and LC 2050.
2. Write Kahn's algorithm on a graph with four nodes in 5 minutes.
3. Write the recursive DFS with "visiting" and "visited" marks, and then the search from the shut-down services.
4. Practice the clarifying questions until you can ask them all in one minute.

**How to say it in the interview:**

1. "Let me confirm the direction. A needs B, so shutting down B breaks A. Can I assume no cycles, and should I leave out the services you shut down?"
2. "Failure travels from a dependency to its consumers, so I will store the edges in that direction."
3. "The answer is everything reachable from the shut-down set. I will start one BFS from all of them together."
4. Write the build loop and the queue loop. Say aloud that you mark a service when you add it to the queue.
5. "On the example, B reaches A and C, and C reaches D. I remove B and return A, C and D."
6. "Each service and each pair is handled a constant number of times, so time and space are O(V + E). If you want an order or a cycle check, I would switch to Kahn's algorithm."
