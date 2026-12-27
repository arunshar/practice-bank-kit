# Solution for x001: Order tasks that depend on each other

**Clarifying questions:**

- Does `u v` mean that `u` comes first? Many public versions use the opposite direction.
- Is any valid order fine, or do you want a specific one?
- Can the input hold repeated lines or a task that depends on itself?
- What should I return when there is a cycle? Do you also want to see the cycle?
- How large are $n$ and $m$, and how long can one chain be? The chain length decides whether recursion is safe.

**Brute force:** Try all $n!$ arrangements and check each one against the $m$ dependencies. This costs $O(n! \cdot (n + m))$. A simpler improvement scans for a task with no unfinished prerequisite, places it, and repeats. With a stored count for each task, that costs $O(n^2 + m)$, which is about $4 \times 10^{10}$ steps at the limit.

**Optimal approach:** This is Kahn's algorithm for topological sort.

The key insight is that a task can go next exactly when all of its prerequisites are already placed. So I keep one number for each task, which is the count of its prerequisites that are not placed yet (its indegree).

1. Build a list of successors for each task, and count the incoming edges of each task.
2. Put every task with count zero into a queue.
3. Take a task from the queue, append it to the order, and subtract one from the count of each successor. Add a successor to the queue when its count reaches zero.
4. If all $n$ tasks came out, return the order. Otherwise there is a cycle.

For the source example, the counts start as `[0, 1, 1, 1]`. Task 0 comes out and releases 1 and 3. Task 1 comes out and releases 2. Then 3 and 2 come out. The order is `0 1 3 2`, which matches the source.

**Why it is optimal:**

- **The order is valid:** A task enters the queue only after every edge into it was removed. Each edge is removed when its first task is placed, so every prerequisite is already in the order.
- **The cycle test is right:** Suppose the graph has a cycle. The first task of the cycle to be placed would need its predecessor on the cycle to be placed earlier, which is a contradiction. So the cycle never comes out. Now suppose some tasks never come out. Each of them waits for another task that never came out. Walking backwards inside this finite set must repeat a task, and that gives a cycle.
- **Linear time is needed:** Take an acyclic input and a deterministic method that skips one of the $m$ lines. Changing that line to a self-loop changes the answer to `IMPOSSIBLE`, but the method cannot notice. So a correct method reads all $m$ lines, and it also writes $n$ labels. That gives $\Omega(n + m)$, and the algorithm meets it.

**Complexity:** Time is $O(n + m)$. Each task enters and leaves the queue at most once, and each edge is looked at once. Space is $O(n + m)$ for the successor lists, the counts and the queue.

**Variants:**

Let $K$ be the number of valid orders.

| Function | Time | Extra space |
|---|---|---|
| `task_order` | $O(n + m)$ | $O(n + m)$ |
| `several_orders` with limit $k$ | $O((k + 1)(n + m))$ | $O(n + m)$ plus the output |
| `iter_orders`, all orders | $O((K + 1)(n + m))$ | $O(n + m)$, when orders are printed one by one |
| `smallest_order` | $O(m + n \log n)$ | $O(n + m)$ |
| `parallel_rounds` | $O(m + n \log n)$ with sorted rounds | $O(n + m)$ |
| `count_orders` | $O(m + 2^n \cdot n)$ | $O(2^n + m)$ |
| `is_valid_order`, `find_cycle` | $O(n + m)$ | $O(n + m)$ |

- **Every order:** Use backtracking. At each position, try every task that is ready now. After each choice, lower the counts of its successors, go on to the next position, and then undo the choice.
  - The ready tasks sit in one queue. A choice leaves from the front, and the tasks that it releases join at the back. To undo the choice, remove those tasks from the back, restore the counts, and put the chosen task at the back. After every choice has had its turn, the queue has turned once and looks as it did before. So one step costs only the number of successors of the task.
  - An acyclic graph has no dead ends, because the remaining graph is still acyclic and can be finished. So every partial order leads to at least one full order. The work between two printed orders is at most one walk up and one walk down, which costs $O(n + m)$.
  - With no edges, $K = n!$. Ten tasks already give 3,628,800 orders. Printing alone writes $K \cdot n$ labels, so no method can avoid factorial time in that case. Say this before you code.
  - Test for a cycle first. Without the test, 25 free tasks beside a two-task cycle would lead to about $25!$ useless partial orders.
- **Several orders:** Stop the same iterator after $k$ orders. The first order equals the Kahn order, so `several_orders` with limit 1 costs the same as the base problem up to a constant.
- **Parallel courses:** Take out the whole queue as one batch per round. The number of rounds equals the number of tasks on the longest chain. No schedule can use fewer rounds, because the tasks of that chain must run one after another. Entry x022 covers this variant in full.
- **Smallest order:** Replace the queue with a min-heap. Every ready task can legally go next, so the smallest ready label is the best choice at each position.
- **Count the orders:** Process sets of placed tasks. The number of ways to reach a set is the sum over the tasks that can be last in it. Counting is known to be #P-complete in general, so do not expect a polynomial method.
- **Check an order:** Store the position of each task, and test that every edge goes from a smaller position to a larger one.
- **Related public problems:** Course Schedule asks only whether an order exists. Course Schedule II is the base problem. Alien Dictionary first finds edges between letters by comparing neighboring words. Sort Items by Groups needs one sort over the groups and one sort over the items.

**Follow-ups:**

1. **Running time:** The base method is $O(n + m)$, because each task is queued once and each edge lowers one count once. The table above gives the other answers. The main point is that the time of "print all" depends on the output size $K$.
2. **Name the cycle:** Run the base method first. Each task that is left over still waits for another left-over task, so store one such task for each. Walk backwards until a task repeats. Keep only the part from the first visit of that task, and reverse it. The cut matters because the walk can start behind the cycle. Time is $O(n + m)$.
3. **A second way:** Use depth-first search with three colors. Append each task when its search is finished, and reverse the list at the end. An edge to a task whose search is still open shows a cycle. A recursive version fails in Python on a chain of $2 \times 10^5$ tasks, because the default recursion limit is 1000. Use an explicit stack there.
4. **Worker threads:** Keep a thread-safe queue of ready tasks. A worker takes a task and runs it outside the lock. Then it lowers the counts of the successors under a lock. The worker that lowers a count to zero adds that task, so each task is added once. Check for a cycle before the start, or the workers can wait forever. Also agree on what happens to the tasks that depend on a failed one.
5. **Dependencies one at a time:** Before adding `u v`, search forward from `v`. If the search reaches `u`, the new line closes a cycle, so reject it. That costs $O(n + m)$ per line in the worst case. The Pearce-Kelly algorithm keeps a current order and searches only the tasks placed between `v` and `u`.

**Pitfalls:**

- Reversing the direction of `u v` still passes symmetric tests. Trace one small example aloud.
- Removing repeated edges from the successor lists but not from the counts leaves some counts above zero. The code then reports a cycle that does not exist.
- Returning a partial order for a cyclic graph is wrong. Compare the length with $n$ at the end.
- Tasks without any dependency still belong in the answer.
- A one-line text such as `999999999999 0` asks for a huge list. Check `n` against its limit before you allocate memory.
- A label of -1 indexes the last task in Python and raises no error, so validate the labels.
- In the backtracking version, you must save a copy of the order. Otherwise every saved result is the same list.
- In the backtracking version, a forgotten restore of the counts loses orders without any error.

**How to say it in the interview:**

1. "I will confirm the direction of a dependency, whether any order is fine, and what to report for a cycle."
2. "A task can go next once all its prerequisites are placed, so I track how many are still missing for each task."
3. "I start a queue with the tasks that miss nothing. Each task that I place can release its successors."
4. "If fewer than n tasks come out, there is a cycle, and I print IMPOSSIBLE."
5. "Let me trace the four-task example, and then test a self-loop, a repeated line and a single task."
6. "Time and space are linear in n plus m. If you want every order, I backtrack over the ready tasks, and the time grows with the number of orders, which can be n factorial."
