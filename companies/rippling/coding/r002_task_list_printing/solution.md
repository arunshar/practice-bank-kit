# r002 solution: Task manager that deduplicates, filters, sorts and prints tasks

**Clarifying questions:**

- Do I drop duplicates before or after the filter? This decides whether a finished copy hides an open one. I follow the statement and drop them first.
- Does the "first" duplicate mean input order or creation time? I assume input order.
- Can the due date be missing, and where does such a task go? I put it last.
- Does a filtered parent also remove its children from the plain list of part 1? I assume that it does so only in part 2.
- How do I order several children of one parent? I use the same comparator as in part 1.
- What do I do with an unknown parent id? I raise an error.
- Is this the AI or the no-AI version, and may I choose? I settle this before I read the rules.
- In the JSON variant, what happens to the child of a removed task? The reported rule makes it a top task, which differs from part 2.
- In the JSON variant, do ids compare as text or as numbers? The reported rule says text order.

**Brute force:** For each task, scan all earlier tasks for the same description and due date. Then pick the most urgent remaining task again and again. For part 2, climb the whole ancestor chain of every task. Each step takes $O(n^2)$ time in the worst case for $n$ tasks. The tests use this version as the reference.

**Optimal approach:** I split the work into five small stages, which are normalize, dedupe, filter, sort and format.

1. Normalize the input once. Strip the descriptions, check every field, and build a dictionary from id to task.
2. Walk through the tasks in input order with a hash set of (description, due date). Keep a task only when its pair is new.
3. Keep the tasks that are not done and have no assignee.
4. Sort by the tuple `(due is None, due or "", not high_priority, created_at)`.
5. Format each line, and look up the parent in the dictionary of all tasks.

The key insight for part 1 is that one tuple holds all the ordering rules. Python compares tuples from left to right, and `False` sorts before `True`. The sort is stable, so full ties keep their input order. Dates in `YYYY-MM-DD` form also sort correctly as text.

The key insight for part 2 is that a task lives only if its parent lives. I visit parents before children, so I check only the direct parent, and the rule still covers every ancestor. Then I sort once, append each task to the list of its parent, and walk the forest depth first with my own stack.

**Why it is optimal:** Every task must be read, because any unread task could be open and most urgent. That gives $\Omega(n)$. The ordering step needs $\Omega(m \log m)$ comparisons in the worst case for $m$ printed tasks, if the algorithm may only compare creation times. To see this, take tasks with equal due dates, equal priority, different descriptions and different creation times. The output is then the sorted order of arbitrary values, so the known bound for comparison sorting applies. A radix sort on bounded integers could avoid this bound.

**Complexity:** Here $n$ is the number of tasks, $m \le n$ is the number of tasks after the filter, and $h$ is the longest parent chain. Descriptions have bounded length, and hash operations take expected constant time.

| Function | Time | Extra space |
|---|---|---|
| `select_tasks`, `task_lines`, `execution_order`, `execution_lines` | $O(n + m \log m)$ | $O(n)$ |
| `scheduler_order` | $O(n + m \log m + m \log h)$ | $O(n)$ |
| `display_order` | $O(n \log n)$ | $O(n)$ |
| `TaskBoard.add_task`, `complete_task`, `assign_task` | $O(\log n)$ comparisons and $O(n)$ list shifting | $O(1)$ amortized |
| `TaskBoard.task_lines`, `nested_task_lines` | $O(p)$ for $p$ printed lines | $O(p)$ |

**Variants:**

1. **Record form:** The board keeps the open tasks in a list that stays sorted by the same tuple. It also keeps one such list for the open children of each task. `add_task` inserts one key with binary search, and completing or assigning a task removes its key. Part 2 walks these lists from the tasks without a parent. A hidden task is missing from its parent's list, so the walk never reaches its descendants, and the descendant rule needs no extra code. In Java I would write the comparator once and use it for both parts. I have not run this Java code:

   ```java
   record Task(int id, String description, int dueDate, boolean isPriorityTask,
               int createdDate, String assignee, boolean isDone, int parentTaskId) {}

   static final Comparator<Task> TASK_ORDER =
       Comparator.comparing((Task t) -> t.dueDate() == -1)      // false first, so -1 goes last
           .thenComparingInt(Task::dueDate)
           .thenComparing(t -> !t.isPriorityTask())
           .thenComparingInt(Task::createdDate);
   ```

   A `TreeSet` with this comparator needs a last tie-break by the order of adding, so the board must keep a counter value for each task. Without a tie-break, the set treats two tied tasks as equal and loses one. A tie-break by id keeps both tasks, but it can print them in the wrong order.

2. **Scheduler:** I visit parents before children and give each running task a new parent. If the direct parent is done, a child that is due later is skipped, and any other child becomes a root. If the parent is assigned or does not run, the child does not run either. Next, the task climbs while the task above it is due strictly later. The climb follows the new parents, and due dates never get later on the way up. A step-by-step climb is correct, but it takes $O(mh)$ time when many urgent tasks hang below one long chain. The code therefore keeps one leap pointer per task. If the far task is still due later, the climb leaps to it. Otherwise it moves up one step. Each climb then takes $O(\log h)$ steps. In an interview I would write the simple loop first and mention the leap. In the reported chain T4 climbs past T3 and stops at T2. T3 and T4 are now siblings, and the comparator puts T4 first. The same walk as in part 2 gives the final order.

3. **JSON display order:** I parse and check the input once. Then one dictionary keyed by (description, due date) holds the copy with the smallest id, and I drop the completed winners. I sort the remaining tasks once by (rank, description, due date, id). I append each task to the list of its parent, or to the top list when the parent is not among the remaining tasks. One depth first walk with my own stack gives the output. A recursive walk would fail on the allowed chain of 200,000 tasks, because Python stops near 1000 levels. A cycle is never reached from a top task, so I compare the two counts to detect it. The argument for the sort cost is the same as above, because the order of the descriptions can be arbitrary. The source's example gives `["4","1","3","2"]`, which agrees with the rules.

**Follow-ups:**

1. **Many reads:** Move the work from the read to the change. `TaskBoard` keeps the sorted list, so a read only formats the lines. Inserting into a Python list still shifts memory, which is a fast block copy but takes $O(n)$. A balanced tree makes each change $O(\log n)$, and Java has one in `TreeSet`. A simpler step is to cache the lines and clear the cache on every change. That is enough when changes are rare, and I would offer it first if time is short.
2. **Every depth:** `nested_task_lines` prints all levels with the same comparator and filter. It uses a stack, because Python stops recursion near 1000 levels.
3. **Child due earlier than an ancestor:** Part 2 keeps the parent first, so the child can be late. The scheduler version moves the child above every ancestor that is due later. This breaks the rule that a parent runs before its child, so I would confirm that the interviewer accepts it. The alternative keeps the rule and gives each parent the earliest due date in its group. The whole group then moves forward.
4. **Child of a done parent:** The versions disagree. In the list form a done parent is filtered, so all descendants disappear. In the scheduler version a child that is due after the done parent is skipped, and I let any other child run as a root. In a real product I would expect the opposite, because a done parent normally unblocks its child. I would ask which rule the interviewer wants.
5. **Testing AI code:** I write the rules as a checklist before I prompt, and I ask for one small stage at a time. Then I test the cases that such code can miss. These are a grandchild below an assigned grandparent, a duplicate whose first copy is done, mixed dated and undated tasks, full ties, an unknown parent, and a child listed before its parent. A slow version with pairwise comparison is a good second check on random input.
6. **SQL:** Number the copies with `ROW_NUMBER() OVER (PARTITION BY description, due_date ORDER BY input_position)` in a subquery. In the outer query keep number 1, then apply `is_done = false AND assignee = ''`. The order is `due_date ASC NULLS LAST, is_high_priority DESC, created_at, input_position`, and a left join gives the parent description. For part 2, a recursive query starts at the surviving roots and joins the surviving children. I have not run this SQL.

**Pitfalls:**

- Checking only whether the direct parent is assigned lets a grandchild through. Example 1 catches this mistake.
- A bare `None` in the sort key raises `TypeError` as soon as Python compares it with text. A bare `-1` puts undated tasks first.
- Looking up the parent among the printed tasks fails in part 1 when the parent is filtered. Use the dictionary of all tasks.
- Deduping after the sort keeps the most urgent copy. The rule asks for the first copy.
- Dropping a duplicate also drops its children in part 2 under my rule. If the kept copy sits below the dropped one, both disappear. Moving the children to the kept copy is an alternative, but it can create a cycle in exactly that case.
- A walk that starts at the roots never reaches a cycle, so those tasks vanish without an error. The code compares the counts and raises an error.
- In the JSON variant, comparing ids as numbers keeps the wrong copy. As text, `"10"` comes before `"2"`.
- Reusing the part 2 rule in the JSON variant loses tasks. There the child of a removed task stays and moves to the top.
- A switch to AI late in the round is risky. The source reports a candidate who did this and failed, so choose the mode at the start.
- One no-AI interviewer asked for duplicates to be handled although the prompt did not mention them. If this happens, state the assumption in a comment, add the small hash set, and move on.

**How to say it in the interview:**

1. "I will write the rules down as a checklist first. My main question is whether a finished copy hides an open duplicate."
2. "I split the work into normalize, dedupe, filter, sort and format, so I can test each stage alone."
3. "One tuple holds the whole order. Its first field says whether the date is missing, so undated tasks go last."
4. "For part 2, a task lives only if its parent lives. I visit parents first, so one check per task covers the whole chain."
5. "Then I group the sorted tasks by parent and walk them depth first with a stack, which also handles very deep chains."
6. "The cost is linear work plus one sort. If reads dominate, I keep the sorted lists up to date on each change, and a read only prints."
