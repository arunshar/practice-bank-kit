# e002 solution: Dependency-aware ToDo list for AI agents

**Clarifying questions:**

- Are status transitions enforced? The Part 2 test moves a task from READY straight to SUCCEEDED, so a strict table would break it.
- Must every parent exist before its child is added? I assume yes.
- What is the status of a new task whose parent has already FAILED? The written rule gives BLOCKED.
- Can a FAILED or SUCCEEDED task be reopened, for example for a retry?
- How should READY tasks with equal priority be ordered? I keep the order in which they were added.
- Will several threads or agents call the object at once?

**Brute force:** Store only the parents of each task. After every status change, scan all tasks to find children, and check all of their parents. One success costs $O(N + E)$ for $N$ tasks and $E$ dependency links. A failure needs repeated scans until nothing changes, which can take $N$ rounds on a long chain, or $O(N(N + E))$ in total.

**Optimal approach:** Store each link in both directions, and keep one number per task.

- `_tasks` maps an ID to its `Task`, and the task holds its parent IDs.
- `_children` maps an ID to its child IDs. A status change can then go straight to the tasks that it affects.
- `_pending` holds how many parents of a task are not SUCCEEDED right now.

The key insight is that a child does not need to look at all of its parents again. It only needs to know when the last unfinished parent succeeds, and that is the moment when `_pending` reaches zero.

1. **Add:** validate every argument first. Then create the task, link it to each parent, and count the unfinished parents. The task is READY if the count is zero and BLOCKED otherwise.
2. **Success:** subtract one from the count of each child. A BLOCKED child whose count is now zero becomes READY.
3. **Failure:** walk down `_children` with an explicit stack and a visited set, and mark every task reached as FAILED.
4. **Order:** use Kahn's algorithm. Emit the tasks with no parents, lower the count of their children, and emit each child when its count reaches zero. If some task is never emitted, the graph has a cycle.

All status writes after creation that can enter or leave SUCCEEDED go through `_set_status`. That one function keeps the counts correct even if a caller reopens a finished task.

Here is Example 3. After the three adds, `_pending["t3"]` is 2. When t1 succeeds it becomes 1, so t3 stays BLOCKED. When t2 succeeds it becomes 0, so t3 becomes READY.

**Why it is optimal:** With adjacency lists and explicit statuses, the operations below do work close to the size of what they must read or change. The status and tag queries do not, because they scan all $N$ tasks even when few of them match.

- `add_task` must read all $D$ parent IDs, so $\Omega(D)$ is needed. It uses $O(D)$.
- A success can unblock all $C$ children, and then $C$ statuses must be written. The method uses $O(C)$, which matches this worst case. The reference code checks every parent of every child again, which costs $O(C \cdot D)$.
- A failure must write the status of each affected descendant. The walk also reads the links among them, so its cost is linear in that part of the graph.
- A topological order of an arbitrary graph must read all the links, because an unread link could contradict the answer. This gives $\Omega(N + E)$, and Kahn's algorithm meets it.

There is one shortcut. If every parent must exist before its child, the order of creation is already a valid topological order, so $O(N)$ is enough. The shortcut stops working once `add_dependency` or a bulk load exists. I would mention it and still write Kahn's algorithm.

**Complexity:** $D$ is the number of parents of a task and $C$ is the number of its children. $N'$ and $E'$ count the descendants of the task in the call and the links that leave it or its descendants. $R$ is the number of READY tasks. Hash lookups count as $O(1)$ on average.

| Operation | Time |
|---|---|
| `add_task` | $O(D)$, plus the number of tags |
| `get_task` | $O(1)$ |
| `update_status` to SUCCEEDED, or away from it | $O(C)$ |
| `update_status` to FAILED | $O(N' + E')$ |
| queries by status or tag | $O(N)$ |
| `get_ready_tasks_sorted_by_priority` | $O(N + R \log R)$ |
| `get_task_dependencies_info` | $O(D \log D + C \log C)$, because both ID lists are sorted |
| `get_topological_order`, `execution_order` | $O(N + E)$ |
| `add_dependency` | $O(D + N' + E')$ |

The space is $O(N + E)$, plus the tags. The source gives $O(N)$ for the failure cascade. That counts tasks only, and the links must be counted as well.

**Variants:**

- **Enforced transitions:** pass `STRICT_TRANSITIONS`. The check runs before any write, so a rejected call changes nothing. Automatic changes skip the table, because the rules of Part 2 require them.
- **Relaxed table:** `RELAXED_TRANSITIONS` adds READY to SUCCEEDED, and the source examples pass under it.
- **Failed parent at creation:** `inherit_failure=True` starts the task as FAILED. The default leaves it BLOCKED. Without retries such a task can never run, so I would recommend FAILED for that product. With retries, BLOCKED is useful because the parent may still succeed.

**Follow-ups:**

1. **Empty parent list:** no parent is unfinished, so the count is zero and the task starts READY. `None` and `[]` behave the same.
2. **No children:** every task gets an empty child list when it is created, so both loops run zero times. The short cascade snippet in the source indexes the child map directly. With a plain dictionary, it would raise KeyError on a task without children.
3. **Several parents finish at the same time:** in one thread the calls run one after another. The last call brings the count to zero and unblocks the child exactly once. With several threads, `count -= 1` is a read and a write, so an update can be lost. I would hold one lock for each whole public call, which also stops a reader from seeing a half-finished cascade. With several processes, I would keep the counts in a database and make each change in one transaction. A worker should also claim a READY task with a compare-and-set to IN_PROGRESS, so that two agents never take the same task.
4. **Circular dependencies:** a cycle cannot form through `add_task`, because all parents exist before the child and a new task has no children. A cycle can appear when links are added later or when a whole plan is loaded at once. `add_dependency` searches down from the task and refuses the link if it reaches the new parent. `execution_order` checks a whole plan, and it reports a cycle when some tasks are never emitted.
5. **Old calls keep working:** each new argument goes at the end and has a default value. The defaults for collections are `None`, because a mutable default would be shared between calls. I also run the tests of all earlier parts after each part.

If the interviewer asks for faster queries, keep one collection of IDs per status and one per tag, each sorted by the order in which the tasks were added. In a balanced tree, moving one ID costs $O(\log N)$, and a query then costs only the size of its answer. A plain dictionary per status would list the tasks in the order in which they entered that status, and this breaks the list order rule. To pop the most important READY task many times, add a heap and skip entries that are no longer READY.

The source names three related practice problems: cycle detection, topological order and the design of a task scheduler.

**Pitfalls:**

- A recursive cascade fails on a long chain, because Python's default recursion limit is 1000. The tests use a chain of 5,000 tasks.
- A cascade that stops at a FAILED child can miss tasks. A BLOCKED task may have been added below that child after it failed.
- Setting SUCCEEDED twice must not lower the counts twice. `_set_status` changes them only when the task enters or leaves SUCCEEDED.
- `set("task1")` splits the string into characters, so a bare string must be rejected.
- Linking parents before all checks pass leaves a half-added task after an error.
- `list.pop(0)` costs $O(N)$ per call. A deque pops from the left in $O(1)$.
- The strict table lets a caller move a task from BLOCKED to READY by hand, even with unfinished parents. I follow the reported table. In a real product I would reserve that change for the system.
- Code that writes `task.status` directly skips the rules and the counts. Changes must go through `update_status`.

**How to say it in the interview:**

1. "I will start with a dictionary from ID to task, and I will raise ValueError for duplicates and unknown IDs. May I confirm whether transitions are enforced?"
2. "For Part 2 I store the links in both directions, and I keep a count of unfinished parents for each task. A success lowers the counts of the children, and a child becomes READY at zero."
3. "A failure walks down all descendants. I use a stack because a deep chain would break recursion."
4. "The queries are simple filters. I would add an index per status if they became a hot path."
5. "For Part 4 the new arguments have defaults, so the old calls still work. The order is Kahn's algorithm, and tasks that are never emitted reveal a cycle."
6. "I will rerun the tests of Parts 1 to 3 now. Then I can discuss threads, retries and links that are added later."
