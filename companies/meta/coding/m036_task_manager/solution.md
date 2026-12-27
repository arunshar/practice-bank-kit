# m036 solution: Task manager: filter, dedupe and prioritize tasks

**Clarifying questions:**

- Does "first duplicate" mean first in input order or earliest created? The source says input order.
- Does a completed or assigned copy hide an open copy? I assume it does not, so I filter before I dedupe.
- Is priority a flag or a number? I assume a flag.
- What should I print for a task without a parent, and do I print a parent that is itself filtered out? The source says no suffix in the first case and the description in the second.
- Can a parent appear after its child in the input? I assume it can, so I build the full id map before I look anything up.
- What breaks a tie on date, priority and timestamp? I assume input order.
- For part 2, do you want children nested under parents, whole groups ordered by urgency, or the full path? I start with nesting.

**Brute force:** For each open task, scan all earlier open tasks for the same description and due date. Then pick the most urgent remaining task again and again. Both steps take $O(n^2)$ time for $n$ tasks.

**Optimal approach:** One pass filters and dedupes, and one sort orders the result.

0. Put every task into a dictionary by id. A parent may come later in the input than its child.
1. Walk through the tasks in input order. Skip a task that is completed or assigned.
2. Look up the pair (description, due date) in a hash set. Skip the task if the pair is there, and otherwise add the pair and keep the task.
3. Sort the kept tasks by one tuple: `(due is None, due or date.max, not high_priority, created_at, sequence)`.
4. Print each task, and look up its parent in the dictionary of all tasks.

The key insight is that all five ordering rules fit into one tuple. Python compares tuples from left to right, so the first difference decides. `False` sorts before `True`, so dated tasks come before undated ones and high priority comes before normal. The first field also makes sure that `None` is never compared with a date.

**Why it is optimal:** Every task must be read, because any unread task could be open and most urgent. That gives $\Omega(n)$. The order also needs $\Omega(m \log m)$ comparisons for $m$ kept tasks if the algorithm may only compare creation times. To see this, take undated tasks with normal priority, different descriptions and different creation times. The output is then the sorted order of arbitrary values, so the known lower bound for comparison sorting applies. A radix sort on bounded integer times could avoid that bound, but it is not worth the extra code here.

The text input is read once. Its parser checks the field count, the flags, the ASCII digits and the date shape, because `date.fromisoformat` also accepts other shapes.

**Complexity:** Here $n$ is the number of tasks and $m \le n$ is the number of kept tasks. Descriptions have bounded length, and hash operations take expected constant time.

| Method | Time | Extra space |
|---|---|---|
| `TaskManager(tasks)` | $O(n)$ | $O(n)$ |
| `prioritized_tasks`, `print_prioritized_tasks` | $O(n + m \log m)$ | $O(m)$ |
| `top_prioritized_tasks(k)` | $O(n + m \log k)$ for $2 \le k \le m$ | $O(m)$ |
| `task_tree`, `task_tree_by_urgency` | $O(n + m \log m)$ | $O(n)$ |
| `ancestor_path` | $O(d)$ for depth $d$ | $O(d)$ |

`print_task_tree` also writes the indentation. A single chain of $m$ tasks therefore prints $O(m^2)$ spaces.

**Variants:**

- **Nested list:** First find the nearest listed ancestor of every task. A parent may stand after its child, so I first build an order with parents before children. From each task I climb to the first ancestor that is already placed, and then I place that chain from the top down. One pass in this order is enough. A listed task passes its own id down, and an unlisted task passes down what it received from its parent. Next, sort all kept tasks once and append each one to its parent's list, which leaves every list of siblings sorted. Finally, walk the forest from the roots with an explicit stack. The code sorts in descending order because a stack returns the last item first.
- **Urgent groups first:** Give each task the smallest key in its group. Go through the tasks in the reverse of the parents-first order, so all descendants are finished before the task itself. Each task passes its smallest key up to its listed parent. The sort and the walk stay the same. Keys are unique and sibling groups do not overlap, so two siblings never tie.
- **Full parent path:** Follow the parent ids up to the top, and reverse the list.

**Follow-ups:**

1. **Only the first tasks:** `heapq.nsmallest` keeps a heap of size $k$ and gives $O(m \log k)$ after the filter. It returns the tasks in sorted order. If $k$ is close to $m$, a full sort is just as good.
2. **Many reads and many changes:** The simple step is to cache the sorted list and drop it on every change. That works well when reads are far more common than changes. For frequent changes, keep a balanced tree of kept tasks by key, and keep one ordered set of open copies for each (description, due date) pair. When the first copy is completed or assigned, the next open copy takes its place in the tree. Each change then costs $O(\log n)$, and reading the first $k$ costs $O(\log n + k)$. Python has no balanced tree in its standard library, so I would say that out loud.
3. **Moving a task:** The code already accepts a parent that comes later in the input. A move adds one new risk, which is a cycle. Before a move I walk up from the new parent and reject the move if I meet the task itself. That check costs $O(d)$.
4. **Children before parents:** Print a task only after everything below it, which is a postorder walk. Siblings keep the same order. If tasks can also depend on tasks outside their own tree, this becomes a topological sort with a heap that picks the most urgent ready task.
5. **SQL:** Filter in `WHERE`, and in the same subquery number the copies with `ROW_NUMBER() OVER (PARTITION BY description, due_date ORDER BY sequence)`. In the outer query, keep row number 1. `PARTITION BY` puts null dates into one group, which matches my rule. Then use `ORDER BY due_date ASC NULLS LAST, high_priority DESC, created_at, sequence` and a left join for the parent. Two details depend on the database: MySQL has no `NULLS LAST`, so sort by `due_date IS NULL` first, and a case-insensitive collation would merge descriptions that my code keeps apart. A recursive query handles several levels. I have not run this query.
6. **Other priorities and orders:** Store priority as an integer and put its negative into the tuple. For an order per user, pass the key function as an argument. The filter and the duplicate check do not change.

**Pitfalls:**

- A sort key with a bare `None` raises `TypeError` as soon as Python compares it with a date.
- `date.max` alone is not enough for undated tasks, because a real task may have that date. The first field of the tuple separates them.
- Deduping before filtering loses an open task when its earlier copy is already finished.
- Deduping after sorting keeps the most urgent copy. The rule asks for the first one.
- Testing `if task.parent_id:` loses the parent with id 0.
- Resolving parents while the tasks are still loading fails when a child comes first.
- Looking up a parent among the kept tasks fails when the parent is assigned or completed. Look it up among all tasks.
- A recursive walk fails on a chain deeper than about 1000 tasks in Python.
- A child of a filtered parent disappears if the walk starts only from tasks that have no parent id.

**How to say it in the interview:**

1. "I will confirm two rules first: the first copy in input order wins, and finished copies do not hide open ones."
2. "I make one pass that filters, and I use a set of description and due date to drop later copies."
3. "Then I sort by one tuple. Its first field says whether the date is missing, so undated tasks go last and I never compare a missing date with a real one."
4. "I look up parents in a dictionary of all tasks, because a parent may be assigned and still needs to be printed."
5. "The cost is linear work plus one sort of the kept tasks, and a comparison sort cannot do better on the ordering."
6. "For several levels, I attach each task to its nearest listed ancestor and walk the forest with a stack. Should a parent with an urgent child move up? If so, I pass the smallest key up first."
