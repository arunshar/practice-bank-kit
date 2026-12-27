# a017 solution: Install packages with dependencies or return the build order

**Clarifying questions:**

- Does the map go from a package to what it needs, or from a package to what needs it?
- When there is a cycle, should I raise an error, return an error value, or stop at once?
- Does every package have its own entry in the map, even when it needs nothing?
- Do independent packages have a required order, or is any valid order fine?
- Should I report a cycle that the target never reaches?
- For the install version, may the same package be installed twice across calls?

The source tells you to settle the cycle behavior before coding, because handling cycles is part of the prompt.

**Brute force:** First collect the target and everything it needs. Then scan that set again and again. In each scan, append every package whose needs are all in the list already. If a scan adds nothing while packages remain, there is a cycle. Each useful scan adds at least one package, so the time is $O(V(V + E))$ and the extra space is $O(V)$. A long chain that is scanned in the worst order reaches that bound.

**Optimal approach:** The key insight is that a package can be written down at the moment when all of its needs are finished. A depth-first search reaches that moment for each package exactly once. This is called postorder.

The search keeps two sets with different meanings:

- `visiting` holds the packages on the active path. We have started them, and we are still working through their needs.
- `visited` holds the finished packages. They are already in the output.

The steps for one package are:

1. Mark it as visiting before looking at its needs.
2. Look at each need. If the need is visiting, the path has returned to itself, so raise an error. If it is visited, skip it. Otherwise, explore it now.
3. When all needs are finished, move the package from visiting to visited and append it to the output.

The code keeps its own stack of `(package, iterator over its needs)`. The iterator remembers where each package stopped, so the search continues from there after a need is finished. A recursive version is shorter, but Python's default limit is 1000 nested calls, and a long chain would break it.

**Trace of the diamond, target `app`:**

| Step | Event | Visiting after | Output after |
|---|---|---|---|
| 1 | start app | app | empty |
| 2 | start lib | app, lib | empty |
| 3 | start core | app, lib, core | empty |
| 4 | finish core | app, lib | core |
| 5 | finish lib | app | core, lib |
| 6 | start log | app, log | core, lib |
| 7 | core is visited, so skip it | app, log | core, lib |
| 8 | finish log | app | core, lib, log |
| 9 | finish app | empty | core, lib, log, app |

**Trace of the graph that points back:** The search starts `app`, then `lib`, then `core`. It then sees that `core` needs `lib`, and `lib` is still visiting. The error reports the cycle lib, core, lib.

**Why it is correct:** A package is appended only after each of its needs was either finished earlier or finished during its own turn. So every need comes first. If the search meets a visiting package, the active path from that package to the current one, plus this last edge, forms a cycle. For the other direction, suppose that the reachable part has a cycle and the search finishes without an error. The first package on the cycle to finish needs the next package on the cycle. That next package was not finished yet, so the search would have found it visiting or explored it to the end first. Both cases contradict the assumption.

**Why it is optimal:** Let $V$ and $E$ count the packages and dependencies that the target can reach. Take an input without a cycle, and suppose that a correct algorithm never reads one entry in the list of a reachable package $u$. Some path leads from the target to $u$. That path never uses an entry from $u$'s own list, because the graph has no cycle. Now replace the unread entry with the target. The path to $u$ still exists, and $u$ now needs the target, so the target can reach a cycle. The algorithm saw nothing new, so it returns the same order as before, which is wrong. Every entry must therefore be read, which costs $\Omega(E)$. The output has $V$ names, which costs $\Omega(V)$. The search matches the sum of the two.

**Complexity:**

- **Time:** $O(V + E)$ in expectation, because the code uses hash tables and treats a name comparison as constant time.
- **Extra space:** $O(V)$ for the two sets, the stack and the output.
- **Total space:** $O(V + E)$ when the input map is counted. State both numbers, because the interviewer asks for the distinction.

**Variants:**

1. **Install version (`PackageInstaller`):** The search is the same, and only the output changes. The simplest answer calls `install()` at the point where the base version appends. This bank first builds the whole plan and then installs. A cycle therefore leaves the machine untouched, and the cost is one list of $O(V)$. The installer remembers finished packages and starts the next search with them already visited. That is safe because a package counts as installed only after all of its needs. Each call copies that memory, which costs time proportional to the packages installed so far.
2. **Task execution (`task_order`):** There is no target, so run the same search from every task that is not visited yet. The two costs become $O(V + E)$ time and $O(V)$ extra space over the whole map. Another choice is Kahn's algorithm, which repeatedly takes a task with no unfinished prerequisites. It needs the reversed edges, so it uses $O(V + E)$ extra space on this input. Its cycle check is a count: some tasks are left over at the end.

**Follow-ups:**

1. **Rerun after a change (`tasks_to_rerun`):** A change moves from a prerequisite to the tasks that use it, so the input edges point the wrong way. I reverse them, and then walk outward from all changed tasks at once. The changed tasks are part of the result. Then I compute a valid order for the whole map, which also rejects any cycle, and keep only the affected tasks. Removing items from a valid order keeps the rest valid. The time is $O(V + E)$. The reversed map and a copy of the input lists need $O(V + E)$ extra space, while the single-target search needs only $O(V)$. A common mistake is to walk from a changed task to its prerequisites, which finds tasks that did not need to run again.
2. **Skipped prerequisites:** It is safe only when the earlier result of that prerequisite is still valid and still available. A prerequisite that never ran, failed, or lost its output must be scheduled too. The simple fix adds such tasks to the changed set, and then everything after them also runs again. That can be more work than needed. If tasks give the same output for the same input, a build system can compare output hashes and stop when a rebuilt result is identical.
3. **Stopping on an error:** With the plan-first design, a cycle is found before any install, so the state does not change. A failing `install()` is different, because some needs are already installed. Those installs are complete and in a valid order, so the installer remembers them, and a retry continues from the failed package. If the caller needs all or nothing, each package also needs an uninstall step, and I would undo the finished ones in reverse order.
4. **Parallel installs:** Keep a count of unfinished needs for each package. Put every package with a count of zero in a ready queue, and let workers take packages from it. When one finishes, lower the count of each package that needs it, and add those that reach zero. The updates to the counts need a lock or a single coordinator. With enough workers, the total time is the longest chain of needs when each step is weighted by its install time. The plan-first cycle check still runs before any worker starts.

**Pitfalls:**

- One `visited` set is not enough. With a single set, the diamond looks like a cycle, or a real cycle is silently skipped.
- Appending a package when it is first seen gives a wrong order. Reversing that list can also fail. If a needs c and b, and b needs c, the reversed list is b, c, a.
- A search without `visited` still gives a correct answer after duplicates are removed, but it can take exponential time on stacked diamonds.
- Installing during the search can leave a half-installed machine when a cycle appears late.
- Marking a package as installed before `install()` returns hides a failure from the next call.
- A bare string is iterable in Python, so `"bc"` would be read as the two packages `b` and `c`.
- The rerun result must follow a valid order. The order in which the outward walk finds the tasks can be wrong.

**How to say it in the interview:**

1. "I will confirm the edge direction and what to do on a cycle. I plan to raise an error that names the cycle."
2. "A package is ready when all of its needs are finished, so I want a depth-first search that writes a package down as it finishes."
3. "I keep two sets. Visiting means that the package is on my current path, and visited means that it is finished. Meeting a visiting package proves a cycle, and meeting a visited one means that I can skip it."
4. "I will use my own stack, because a long chain would exceed Python's recursion limit." Then write the code.
5. "Let me run the diamond, where the shared package is skipped the second time, and then a graph with one edge that points back."
6. "The time is linear in packages plus dependencies. The extra space is linear in packages, and the total includes the map. For the install version, I run this plan and call install on each item."
