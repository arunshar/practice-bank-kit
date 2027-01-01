# m036 solution: Task manager: filter, dedupe and prioritize tasks

**Clarifying questions:** Ask them all before you code. The source points out that each answer decides one branch of the program.

- Does "first duplicate" mean first in input order or earliest created? The source says input order.
- Does a completed or assigned copy hide an open copy? I assume it does not, so I filter before I dedupe.
- Is priority a flag or a number? I assume a flag.
- What should I print for a task without a parent, and do I print a parent that is itself filtered out? The source says no suffix in the first case and the description in the second.
- Can a parent appear after its child in the input? I assume it can, so I build the full id map before I look anything up.
- What breaks a tie on date, priority and timestamp? I assume input order.
- For Part 2, what happens to a child whose parent is filtered out? The source suggests a hierarchy of listed tasks only, so the child becomes a top-level task.
- Can parent links form a cycle? The source says that this is invalid data, so I raise an error.
- How deep can the hierarchy be? It can have any depth, so I use an explicit stack.
- What if a child and its parent share a due date? The child is not earlier, so it comes after the parent.

**Brute force:** For each open task, scan all earlier open tasks for the same description and due date. Then pick the most urgent remaining task again and again. Both steps take $O(n^2)$ time for $n$ tasks.

**Optimal approach, Part 1:** One pass filters and dedupes, and one sort orders the result.

0. Put every task into a dictionary by id. A parent may come later in the input than its child.
1. Walk through the tasks in input order. Skip a task that is completed or assigned.
2. Look up the pair (description, due date) in a hash set. Skip the task if the pair is there, and otherwise add the pair and keep the task.
3. Sort the kept tasks by one tuple: `(due is None, due or date.max, not high_priority, created_at, sequence)`.
4. Print each task, and look up its parent in the dictionary of all tasks.

The key insight is that all five ordering rules fit into one tuple. Python compares tuples from left to right, so the first difference decides. `False` sorts before `True`, so dated tasks come before undated ones and high priority comes before normal. The first field also makes sure that `None` is never compared with a date.

**Optimal approach, Part 2:** The sorted list of Part 1 is the input, so Part 1 does not change.

1. Collect the ids of the listed tasks in a set.
2. Go through the sorted list and append each task to the list of its parent. A task whose parent is missing or not listed goes into the list of top-level tasks. The input is sorted, so every list of siblings is sorted too.
3. Walk the hierarchy depth first from the top-level tasks. At each task, split its children into early and late ones. An early child has a due date, and its parent has none or a later one.
4. Handle the early children with everything below them, then print the task, then handle the late children.

This is an in-order walk for a tree with any number of children. The recursive form is the one to write on a whiteboard:

```python
def visit(task):
    below = children.get(task.task_id, [])
    for child in below:
        if is_due_earlier(child, task):
            visit(child)
    result.append(task)
    for child in below:
        if not is_due_earlier(child, task):
            visit(child)
```

`solution.py` does the same walk with an explicit stack. An entry says either "open this task" or "print this task now". Opening a task pushes its late children, then the task itself marked as ready, then its early children, each list in reverse order. The stack returns the last entry first, so the order comes out right.

In example 3 of `question.md`, task 2 has only the late child 7. So task 2 is printed, and then task 7 opens. Its child 9 is early, so 9 is printed before 7.

**The visited set:** The source method also keeps a set of visited tasks. My code does not need one, because the constructor already rejects cycles and every listed task has exactly one place in the hierarchy. A visited set alone does not solve the cycle problem. If all tasks of a cycle are listed, none of them is a top-level task, so a walk from the top never reaches them and they vanish without an error. A check at load time, or a comparison of the number of printed tasks with the number of listed ones, finds this.

**Why it is optimal:** Every task must be read, because any unread task could be open and most urgent. That gives $\Omega(n)$. The order also needs $\Omega(m \log m)$ comparisons for $m$ kept tasks if the algorithm may only compare creation times. To see this, take undated tasks with normal priority, different descriptions and different creation times. The output is then the sorted order of arbitrary values, so the known lower bound for comparison sorting applies. A radix sort on bounded integer times could avoid that bound, but it is not worth the extra code here.

The text input is read once. Its parser checks the field count, the flags, the ASCII digits and the date shape, because `date.fromisoformat` also accepts other shapes.

**Complexity:** Here $n$ is the number of tasks and $m \le n$ is the number of kept tasks. Descriptions have bounded length, and hash operations take expected constant time.

| Method | Time | Extra space |
|---|---|---|
| `TaskManager(tasks)` | $O(n)$ | $O(n)$ |
| `prioritized_tasks`, `print_prioritized_tasks` | $O(n + m \log m)$ | $O(m)$ |
| `hierarchical_tasks`, `print_hierarchical_tasks` | $O(n + m \log m)$ | $O(m)$ |
| `top_prioritized_tasks(k)` | $O(n + m \log k)$ for $2 \le k \le m$ | $O(m)$ |
| `task_tree`, `task_tree_by_urgency` | $O(n + m \log m)$ | $O(n)$ |
| `ancestor_path` | $O(d)$ for depth $d$ | $O(d)$ |

`print_task_tree` also writes the indentation. A single chain of $m$ tasks therefore prints $O(m^2)$ spaces.

**Variants (the bank's own practice tasks):**

- **Nested list:** First find the nearest listed ancestor of every task. A parent may stand after its child, so I first build an order with parents before children. From each task I climb to the first ancestor that is already placed, and then I place that chain from the top down. One pass in this order is enough. A listed task passes its own id down, and an unlisted task passes down what it received from its parent. Next, sort all kept tasks once and append each one to its parent's list, which leaves every list of siblings sorted. Finally, walk the forest from the roots with an explicit stack. The code sorts in descending order because a stack returns the last item first.
- **Urgent groups first:** Give each task the smallest key in its group. Go through the tasks in the reverse of the parents-first order, so all descendants are finished before the task itself. Each task passes its smallest key up to its listed parent. The sort and the walk stay the same. Keys are unique and sibling groups do not overlap, so two siblings never tie.
- **Full parent path:** Follow the parent ids up to the top, and reverse the list.

**Follow-ups:**

1. **Confirming the Part 2 design:** Yes, with one addition. One dictionary maps every id to its task, and it holds the filtered tasks too, because a printed line may name a filtered parent. A second dictionary maps each listed parent to its sorted children, so checking the children of a task takes time proportional to their number. Scanning all tasks for the children of each task would cost $O(m^2)$. Before I print a task, I handle the children that are due earlier. After it, I handle the others.
2. **Cost of each step:** The id dictionary and the filter take $O(n)$ for $n$ tasks. The set of (description, due date) pairs takes $O(1)$ expected time per open task. The sort takes $O(m \log m)$ for $m$ kept tasks, and this is the largest term when most tasks are kept. The index of children and the walk take $O(m)$, because each task is opened once and printed once, and it is compared with its parent a fixed number of times. The space is $O(n)$ for the dictionary and $O(m)$ for the rest. A recursive walk also uses call stack space equal to the depth.
3. **Only the first tasks:** `heapq.nsmallest` keeps a heap of size $k$ and gives $O(m \log k)$ after the filter. It returns the tasks in sorted order. If $k$ is close to $m$, a full sort is just as good.
4. **Many reads and many changes:** The simple step is to cache the sorted list and drop it on every change. That works well when reads are far more common than changes. For frequent changes, keep a balanced tree of kept tasks by key, and keep one ordered set of open copies for each (description, due date) pair. When the first copy is completed or assigned, the next open copy takes its place in the tree. Each change then costs $O(\log n)$, and reading the first $k$ costs $O(\log n + k)$. Python has no balanced tree in its standard library, so I would say that out loud.
5. **Moving a task:** The code already accepts a parent that comes later in the input. A move adds one new risk, which is a cycle. Before a move I walk up from the new parent and reject the move if I meet the task itself. That check costs $O(d)$.
6. **Children before parents:** Print a task only after everything below it, which is a postorder walk. In Part 2 terms, every child then counts as early. Siblings keep the same order. If tasks can also depend on tasks outside their own tree, this becomes a topological sort with a heap that picks the most urgent ready task.
7. **SQL:** Filter in `WHERE`, and in the same subquery number the copies with `ROW_NUMBER() OVER (PARTITION BY description, due_date ORDER BY sequence)`. In the outer query, keep row number 1. `PARTITION BY` puts null dates into one group, which matches my rule. Then use `ORDER BY due_date ASC NULLS LAST, high_priority DESC, created_at, sequence` and a left join for the parent. Two details depend on the database: MySQL has no `NULLS LAST`, so sort by `due_date IS NULL` first, and a case-insensitive collation would merge descriptions that my code keeps apart. A recursive query handles several levels. I ran the single-level query on SQLite with 2,000 random task lists, and it gave the same order as the code. I have not run it on MySQL or PostgreSQL.
8. **Other priorities and orders:** Store priority as an integer and put its negative into the tuple. For an order per user, pass the key function as an argument. The filter and the duplicate check do not change.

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
- In Part 2, comparing full sort keys is wrong for the split. A high priority child with the same date as its parent would jump in front. Only the due dates decide the side.
- In Part 2, comparing a missing date with a real one raises `TypeError`, so check for an undated child and an undated parent first.
- Sorting the children again at each parent is extra work. The sorted list of Part 1 already gives every group in order.

**Practice target:** The source allows less than 15 minutes for Part 1, and Part 2 should then reuse that code unchanged. It advises a walk on three levels, and example 3 in `question.md` has three. It also wants you to say the edge cases aloud: undated tasks, duplicates, filtered parents, cycles and deep chains.

**How to say it in the interview:**

1. "I will confirm two rules first: the first copy in input order wins, and finished copies do not hide open ones."
2. "I make one pass that filters, and I use a set of description and due date to drop later copies."
3. "Then I sort by one tuple. Its first field says whether the date is missing, so undated tasks go last and I never compare a missing date with a real one."
4. "I look up parents in a dictionary of all tasks, because a parent may be assigned and still needs to be printed."
5. "The cost is linear work plus one sort of the kept tasks, and a comparison sort cannot do better on the ordering."
6. "For Part 2 I reuse the sorted list. I group it by listed parent, and I walk each group: earlier children, then the parent, then the other children."
7. "I see three gaps in the rules: a parent that is filtered out, a cycle of parent links, and a very deep hierarchy. I will treat the child as a top-level task, raise an error, and use an explicit stack. Is that fine?"
