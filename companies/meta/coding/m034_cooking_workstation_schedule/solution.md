# m034: Solution

The source has no solution. Its tags are topological sort, directed acyclic graph, scheduling, priority queue and simulation. The rest of this page is my own work.

**Clarifying questions:**

1. Do you need the exact minimum at full size, or is a good schedule with a known quality limit enough?
2. Can a step be interrupted, or does it keep its workstation until it ends?
3. Can prerequisites point into another dish, and how are steps numbered?
4. Can a step start at the same moment when another step ends on that workstation?
5. Does "contiguous" mean that one step runs without a break, or that two steps follow each other without a gap?
6. What should happen when a type has no workstation?
7. May I use the AI assistant for every part?

**Brute force:** Try every start moment and every workstation for each step, and raise the time limit $T$ from 0 until a plan fits. With $N$ steps and at most $m$ workstations per type, one limit costs up to $(T \cdot m)^N$ placements. This is correct, and the test file uses it on small inputs. The last limit to try is the total work $W$. If nothing runs at some moment, then all later steps can move one unit earlier without breaking a rule, so a best plan has no such moment.

**Optimal approach:** The key insight is that the parts have very different difficulty. Parts 1 and 3 have fast exact answers. Part 2 is NP-hard, so I combine a fast schedule, a lower bound and a small exact search.

| Part | Method |
| --- | --- |
| 1 | The plan is feasible when every used type has a workstation and the prerequisites have no cycle. A topological sort checks the cycle. |
| 3 | An event simulation gives each idle workstation the waiting step with the longest remaining chain. |
| 2 | If the fast schedule reaches the lower bound, it is proved to be a minimum at any size. Otherwise a branch and bound search runs. |
| 4 | A second search branches on workstation choices and on the order of two steps that collide. |

*Part 1.* If both conditions hold, run the steps one at a time in topological order. This finishes everything, so the conditions are enough. Each one is also necessary, because a step without a workstation cannot run and a cycle has no step that can go first.

*Part 3.* The tail of a step is its duration plus the longest tail among the steps that wait for it. The simulation keeps one heap of waiting steps and one heap of idle workstations per type, plus a heap of end moments. At each event it first releases everything that ends now and then starts new steps.

*Part 2.* The lower bound is $L = \max(\text{longest chain}, \max_t \lceil W_t / m_t \rceil)$, where $W_t$ is the work of type $t$ and $m_t$ is its number of workstations. The search builds a schedule by choosing which step to place next. The step starts at the first moment allowed by its prerequisites and by the workstation of its type that is free first. A branch stops when its own bound is not better than the best schedule found so far. A set of visited pictures removes orders that lead to the same position.

*Part 4.* A back-to-back pair is two inequalities: $s_b \ge s_a + d_a$ and $s_a \ge s_b - d_a$. All rules then have the form "start $b$ is at least start $a$ plus a gap". The code repeatedly raises the starts until all gaps hold, which is the Bellman-Ford longest path idea. If the values still grow after $N + 1$ rounds, the gaps contradict each other. The search assigns a workstation to each group and then splits on two steps that overlap on one workstation, because one of them must go first.

**Why it is optimal:**

- **Limit of the fast schedule:** It can miss the minimum. In my example with steps A 10, B 1, A 1 and B 10, the simulation starts the long A step at 0 and finishes at 21. The minimum is 12, and it leaves station A idle for one unit. With durations 3, 3, 2, 2, 2 on two stations the simulation gives 7, and the minimum is 6.
- **Part 2 search:** It is exact. Take a best schedule and place its steps in order of start time with the rule above. By induction no step starts later than before. The prerequisites end no later, and the sorted list of free moments of the type is no later in any position. So one order that the search can try gives a makespan that is no larger. A cut branch cannot improve the best result, because its bound is valid.
- **Part 4 search:** It is exact. At each state the starts are the earliest ones that satisfy the current gaps, so their makespan is a lower bound for the branch. Two overlapping steps on one workstation must have an order, so the two branches cover every valid schedule. Unused workstations of one type are interchangeable, so one new workstation is enough to try.
- **Hardness:** The exact problem is NP-hard. Take one type with two workstations and no prerequisites. A schedule of length $W/2$ exists exactly when the durations split into two groups with equal sums, which is the PARTITION problem. So no polynomial exact method is known, and one would imply P = NP.

**Complexity:** Let $N$ be the number of steps, $E$ the number of prerequisite links and $K$ the number of types that are used.

| Function | Time | Space |
| --- | --- | --- |
| `can_finish`, `makespan_lower_bound` | $O(N + E)$ | $O(N + E)$ |
| `build_schedule` | $O(N \log N + E)$ | $O(N + E)$ |
| `minimum_makespan` when the fast schedule meets the bound | $O(N \log N + E)$ | $O(N + E)$ |
| exact search of part 2 | exponential in the worst case, limited by `max_states` and 40 steps | up to $O(N)$ per stored state |
| exact search of part 4 | exponential in the worst case, limited by `max_states` and 40 steps | up to $O(N^2)$ gaps per state |

Any correct feasibility test must read all links in the worst case, because one unread link could close a cycle. So $O(N + E)$ cannot be improved in general.

**Variants:**

- **No interruption:** Every function already obeys this rule.
- **Same workstation only:** Feasibility stays easy. The plan is feasible exactly when the base plan is feasible and each group has one type, because all steps can still run one at a time. The minimum is still NP-hard, because the base problem is the case with no groups.
- **Back to back:** Feasibility itself can now fail in new ways. One B step followed back to back by two A steps needs two A workstations. The code finds this by search.
- **Large constrained inputs:** The exact function refuses more than 40 steps. For a big input with groups, I would pin each group to a workstation and run the same simulation with one waiting heap per pinned workstation. I did not code that version.

**Follow-ups:**

1. **Exact minimum for 20,000 steps:** I cannot promise it, because the problem is NP-hard. I return the fast schedule together with the lower bound, so the reader sees the largest possible gap. When the two numbers are equal, the schedule is a proved minimum.
2. **Quality of the fast schedule:** Its makespan is at most $(K + 1)$ times the minimum. Start from the last step that ends and walk back through the prerequisite that ended last. At each moment, either a step of this chain runs, or its next step waits while all workstations of that type are busy. The chain takes at most the minimum. The waiting for type $t$ takes at most $W_t / m_t$, which is also at most the minimum. The sum over $K$ types gives the result.
3. **Interruptions allowed:** For one type without prerequisites, the minimum becomes $\max(\max_i d_i, \lceil W/m \rceil)$. You fill the workstations one after another and wrap a step onto the next one when the limit is reached. Its two pieces cannot overlap in time, because no step is longer than the limit. Prerequisites and several types make the problem harder, so I would ask before I go there. The output also needs several rows per step.
4. **Workstations that serve several types:** The simulation must now choose which idle workstation to use. A simple rule gives a step to the least flexible idle workstation that can serve it. The load bound also changes, because work can move between types. The $(K+1)$ limit no longer follows from my proof.
5. **New dishes during service:** Keep the running steps fixed, add the new steps with their tails, and continue the simulation from the current moment. Longest tail first can delay a small dish for a long time, so I would add waiting time to the priority.
6. **Checking AI code:** I write the checker first, because it is short and does not depend on the method. Then I compare the makespan with a brute force on inputs of up to 5 steps with a fixed seed. Finally I run one full-size input with a time limit and compare the result with the lower bound.

**Pitfalls:**

- Presenting the priority queue schedule as the minimum is the main mistake. The three source examples do not expose it, because the simple schedule is right on all of them.
- A negative step number reads from the end of a Python list without an error, so the code checks the range first.
- Release every step that ends at the current moment before you start new ones. Otherwise the simulation may pick a less urgent step.
- A cycle can hide in a plan that has many free steps. Compare the number of sorted steps with $N$.
- Start moments must respect prerequisites in other dishes, so do not schedule dish by dish.
- A recursive longest path fails on a chain of 20,000 steps, because the default recursion limit in Python is 1000. The code uses the topological order. The recursive search is safe, because it accepts at most 40 steps.
- A huge workstation count should not create a huge list. A type never needs more workstations than it has steps.

**How to say it in the interview:**

1. "I will first fix the rules: no interruption, touching times are allowed, and prerequisites can cross dishes."
2. "Feasibility needs a workstation for each used type and no cycle, so a topological sort answers part 1 in linear time."
3. "The exact minimum is NP-hard, because two equal stations already give the partition problem. Is a good schedule with a lower bound acceptable at full size?"
4. "I will build the schedule with an event simulation that prefers the longest remaining chain. I will ask the assistant for this piece and read it line by line."
5. "For small inputs I add an exact branch and bound search, and I check both against a brute force and an independent checker."
6. "For the extra rules, groups restrict the workstation choice, and back-to-back pairs become two inequalities on the start times."
