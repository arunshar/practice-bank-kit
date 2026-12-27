# j011 solution: Task and subtask CSV hierarchy printer

The source gives no expected output for its two input rows, and it leaves the format open. Example 1's outputs therefore follow the assumptions in `question.md`. The source's two rows raise a `ValueError` under the default column order, because `T1` would then be both a task and a subtask. That is correct behavior, since those rows use the parent-first order.

**Clarifying questions:**

1. Which column comes first in a subtask row, the subtask ID or the parent ID? Could I see one real row?
2. Do siblings keep input order, or do we sort them?
3. What is the exact text of a task line and a subtask line, including the dash, the colon and the spaces?
4. What does the last child look like, and does an only child count as last?
5. Are IDs unique across tasks and subtasks?
6. What should happen when a parent is missing?
7. Can a name contain a comma, and can columns follow the name?

**Brute force:** For each row, scan all rows to find its children, print them, and repeat for each child. This takes $O(n^2)$ time for $n$ rows. The randomized test uses this method as its reference.

**Optimal approach:** Split the work into parsing, linking and printing.

1. Parse each line into a `TaskRow`. The column order matters only in this step.
2. Make one pass to index every row by ID. Make a second pass to append each subtask to its parent's list of children. The index is complete before the second pass starts, so a child may come before its parent. Lists keep the input order.
3. Print in preorder, which means a parent first and then each child's whole subtree. Carry two strings down: the text before this row's own label, and the text that every line below it starts with.

The key insight is that a line's prefix depends on its ancestors. An ancestor that has a later sibling adds `│  `, because its parent's line continues downward. An ancestor that is a last child adds three spaces. The row itself adds `├─ ` or `└─ `. Each child can build its two strings from its parent's string, so the code never climbs back up the tree.

A root has no connector and adds nothing to the prefix. Its children start in column 0.

Part 3 is Part 4 with one level, so the same function serves both. In the interview, I would write Part 3 with a prefix argument from the start, and Part 4 then needs only the recursion or the stack.

**Why it is optimal:** Let $C$ be the number of input characters and $P$ the number of output characters. Any correct program must read the input, because a change in one ID or name can change the output, and it must write all $P$ characters. That gives a lower bound of $\Omega(C + P)$ on inputs without ignored columns. The method matches this bound in expected time, because dictionary operations take expected constant time for IDs of bounded length.

**Complexity:** Parsing and linking take $O(C)$ expected time. Printing takes $O(P)$ time. $P$ can be much larger than $C$, because a chain of $n$ rows has prefixes that add up to about $3n^2/2$ characters. Memory is $O(C + P)$, because `tree_lines` returns all the lines.

**Variants:**

1. **Parent ID first:** Only the unpacking of the two ID columns changes. All later code uses named fields.
2. **Unknown column order:** Both orders have five columns, so the column count does not help. In a valid file, following parents upward from any subtask ends at a task. So if the file has a subtask, at least one subtask has a task as its direct parent. A task ID never appears in the subtask ID column, because IDs are unique. The column that holds a task ID is therefore the parent column. This check takes one pass.
3. **Another drawing style:** The four strings form one tuple, `style`. The walk does not change. For aligned output, all four strings should have the same width.
4. **Missing parents allowed:** The subtask goes into the list of roots. A loop is still an error, because rows in a loop do have parents in the file.

**Follow-ups:**

1. **Sort the siblings:** Sort the list of roots and each list of children with a key before printing. Sorting must happen before you choose the last child. The total cost is $O(n \log n)$ comparisons. For dates, I would first ask whether `01/02/2025` means January or February, and then parse it. Dates in this form do not sort correctly as text.
2. **Very deep nesting:** Python's default recursion limit is 1000, so a recursive printer fails on a deep chain. This solution uses an explicit stack, and the tests run a chain of 3,000 rows. The output itself still grows with the square of the depth, so I would write lines as they are made for very deep trees.
3. **A comma in a name:** `line.split(",")` cuts the name, and the rest looks like an extra column. If the file quotes such names, the standard `csv` module reads them correctly. If it does not quote them, extra columns make the row ambiguous, so the producer of the file has to fix it.
4. **Bad links:** Report each one with the ID. For loops, compare the number of printed rows with the number of input rows. Each row has at most one parent, so a row that no root reaches must lie on a loop or below one. Without this check, the rows in a loop would silently disappear from the output.
5. **A file larger than memory:** Part 1 needs one pass and only the set of seen task IDs. For Part 2, an external sort by task position and then row position puts each group together. For deep trees, I would load the rows into a database with an index on the parent ID, and read the children of one parent at a time.
6. **New rows keep arriving:** Keep the index and the lists of children in memory. Append a new child to its parent, and hold a child whose parent is unknown in a waiting list under that parent ID. A new last child also changes the previous last sibling's connector and every line below that sibling, so that part must be drawn again.
7. **Testing:** Test the links apart from the format. My order is a child before its parent, several roots, no children, one child, several children, and a grandchild under a child that is not last. The grandchild case is the one that shows whether the `│` is right.

**Pitfalls:**

- Coding before you confirm the column order. The wrong order can look like duplicate IDs or a loop.
- Linking in a single pass that assumes the parent was already read.
- Choosing the connector from the depth. It depends on the position among siblings.
- Using `│` below a last child, or spaces below a child that is not last.
- Adding an indent for the root, so every line moves three columns to the right.
- Forgetting tasks that have no subtasks.
- Reading only one line from standard input. `sys.stdin.read()` or `for line in sys.stdin` reads everything.
- Printing box characters to a terminal that does not use UTF-8. `sys.stdout.reconfigure(encoding="utf-8")` fixes that in Python.
- Spending too long on the prompt. One reported candidate finished only two parts because of reading and formatting. Three finished parts plus an explanation of the fourth did not guarantee that a candidate advanced. Another candidate finished three large parts, or about five smaller questions, in around 42 minutes and moved on to the onsite without the small last part.
- Losing minutes on standard input. Practice the loop that reads, strips and splits each line until you can write it in under a minute.

**How to say it in the interview:**

1. "I will confirm four things first: the order of the two ID columns, the order of siblings, the exact line format, and what to do with a missing parent."
2. "I will keep parsing, linking and printing separate. If the format changes in a later part, only the printer changes."
3. "I will run Part 1 now on your sample, so we know that reading standard input works."
4. "For linking I make two passes, because a subtask can come before its parent. The first pass indexes the rows, and the second one fills each parent's list."
5. "For the tree, each call gets the prefix from its parent. A child that is not last passes down a vertical bar, and a last child passes down spaces."
6. "The time is linear in the input plus the output. I will test a child before its parent and a grandchild under a middle child, and then I will show how a loop is caught."

**Running it:** `python3 solution.py parent_first < tasks.csv` prints the tree. Leave out the argument for the subtask-first order.

This short version is enough for the interview. It handles valid input with no quoted commas, and it relies on recursion, so say aloud that depth is limited:

```python
import sys
from collections import defaultdict

roots, children = [], defaultdict(list)
for line in sys.stdin:
    if not line.strip():
        continue
    cells = [cell.strip() for cell in line.split(",")]
    if cells[1] == "task":
        roots.append((cells[2], cells[3]))
    else:
        row_id, parent_id, name = cells[2:5]   # swap the first two for parent-first
        children[parent_id].append((row_id, name))

def show(row_id, prefix):
    kids = children[row_id]
    for i, (kid_id, name) in enumerate(kids):
        last = i == len(kids) - 1
        print(f"{prefix}{'└─' if last else '├─'} {kid_id} - {name}")
        show(kid_id, prefix + ("   " if last else "│  "))

for task_id, name in roots:
    print(f"{task_id} - {name}")
    show(task_id, "")
```
