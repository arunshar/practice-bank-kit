# c022: Solution

The source is a short summary from memory. The code interface, the examples and the exact merge rules are choices for this bank, and the Assumptions list in `question.md` states them.

**Clarifying questions:**

- Is the time spent in `start`, in `work`, or in waiting for a free worker? The trace answers this for the small case.
- May a parent with several children absorb all of them? That removes parallel work, so the answer changes the design.
- Do we count parents once in the given graph, or again after each merge?
- Do other jobs or users read the output of an inner job by name? Here they do, so every output keeps its name.
- Do the jobs need different machines, memory limits or retry rules? Such jobs may not be safe to merge.

**Part 1, the cause:** The trace shows 6 seconds per job, but `work` takes 1 second. The other 5 seconds are spent in `await start(...)`. The runner itself already runs independent jobs at the same time, so more `asyncio` in the runner would not help this chain. To confirm it, record a timestamp before `start`, after `start` and after the last step of each job. Then sum the startup time along the longest path. We cannot make `start` faster, so we must call it fewer times.

**Brute force:** For each job, climb from parent to parent while the current job has exactly one parent. The job where the climb stops is the head of the group. A chain of $n$ jobs costs $O(n^2)$ steps. The members also still need a safe order.

**Optimal approach:** Visit the jobs with every parent before its children, which is a topological order. When a job has exactly one parent, copy the parent's group head. Otherwise the job becomes the head of a new group. The parent's head is already final when the child is visited, so one lookup replaces the whole climb. Appending each job to its group during this visit also gives a safe order inside the group.

`merge_jobs` then builds each new job in two steps.

1. It joins the steps of the members in group order.
2. It maps the parents of the head to their group heads and drops repeats. In example 3, `D` had the parents `B` and `C`. Both now live in `A`, so `D` lists `A` once.

The key insight is that a group has one entrance. Every member except the head has all its parents inside the group. So only the head can wait for outside work, and the new job needs only the head's parents.

**Why the merged graph is safe:** Suppose the groups formed a cycle. Every edge into a group enters at its head, and the head is an ancestor of every other member. So we could follow original edges from one head to the next, all the way around the cycle, and return to the first head. The original graph would then have a cycle, which contradicts the input. The same argument explains why `merge_jobs` rejects a later member that has no parent or has a parent outside the group.

**Why it is optimal:** Any correct method must read all $n$ jobs and all $m$ parent links, because one unread link can change a group or reveal a cycle. That needs $\Omega(n + m)$ time, and the method meets it. The number of starts is also fixed by the rule. A job with zero parents or with two or more parents may not join a parent, so it needs its own start. The method starts exactly those jobs. This is the fewest starts under the base rule only. Putting everything into one job would use one start, but it would remove all parallel work.

**Complexity:** `group_jobs` takes $O(n + m)$ time and space. `merge_jobs` takes $O(n + m + s)$ for $s$ steps when each input job holds a constant number of steps with a constant number of inputs. The given `check_jobs` looks at every step of every parent when a job reads data. On jobs that are already merged, that check can cost the number of links times the steps per parent.

**Variants:**

1. **Repeat the rule:** One pass is still enough. Visit the jobs in the same order and collect the group heads of all parents. If there is exactly one distinct head, the job joins it. Otherwise it starts a group. At the end, every head has no parents or has parents in at least two groups, so no further merge is legal. No other order of merges can go further. Take the first merge that would leave our groups, and call the absorbed head $v$. All parents of $v$ would lie in one of our groups, but then our pass had already put $v$ there. The cost stays $O(n + m)$. On the diamond this rule leaves one job, and at 5 seconds of startup and 1 second of work the finish time goes from 18 to 14 to 9.
2. **Keep the parallel work:** Count the children first. A job joins its parent only when it is the one child of its one parent. This merges straight chains only. With unlimited workers it never delays the finish. The child would have started right after its parent anyway, and now it skips one startup. The parent had no other child that could be kept waiting.

**Follow-ups:**

1. **Predict the run time:** With unlimited workers a job ends at the latest parent's end, plus `startup`, plus its own steps. One pass in dependency order fills in all the ends, and the answer is the largest one. This is a longest path computation. It is useful for judging a plan, but the merge itself does not need it. One reader of the report guessed that the question was a longest path problem, and nothing confirms that. The tests compare this formula with the real runner on a fake clock.
2. **Pick a rule:** Build the three plans, compute `finish_time` for each merged graph, and take the smallest pair of finish time and group count. The code adds exact fractions here. Float sums depend on the order of the additions, so two equal finish times could look different. This picks the best of three rules. It does not search all possible groupings, so a mixed plan can be better. For example, take the diamond and give `D` two children `E` and `F` that need 10 seconds each. All other steps need 1 second, and startup is 5 seconds. The three rules finish at 33, 34 and 29. The groups `{A, B, C, D}`, `{E}` and `{F}` finish at 24.
3. **Can merging make the run slower?** Yes. Take `A -> B` and `A -> C` with 1 second of startup, 1 second for `A`, and 10 seconds for each child. Unmerged, the run ends at 13, because `B` and `C` overlap. Merged by the base rule, it ends at 22. In a fork where the parent absorbs everything, merging wins when the saved startup is larger than the lost overlap. At a startup of 10 seconds both plans end at 31.
4. **Limited workers:** With $W$ workers, no plan can finish before the larger of two numbers. The first is the longest path. The second is the total work divided by $W$, where total work includes all startups. When $W$ is small, the second number dominates, and merging helps more because each merge removes one startup from the total. The claim that variant 2 never delays the run was shown only for unlimited workers. I would simulate the real scheduler before I promise it here.
5. **Parallel steps inside a merged job:** Then a merged job can run siblings at the same time after one startup, and the fork no longer loses its overlap. The job needs an inner dependency graph, so its steps can no longer be a plain list. Real parallel speed also depends on the work. Coroutines overlap well while they wait for input and output. Python code that keeps the CPU busy needs processes or a library that releases the interpreter lock.
6. **Failures:** A merged job is retried as a whole, so one late failure repeats all the earlier steps. Saving each step's output lets a retry resume at the failed step. The merged job must also reserve the largest memory and time limit of its members. I would cap the total duration of a group and refuse to merge jobs with different resource needs.

**Pitfalls:**

- Joining the direct parent instead of the parent's group head breaks chains of three or more jobs.
- Keeping the old parent names makes a merged job point at jobs that no longer exist.
- Keeping repeated parents makes the runner wait for the same job twice, or makes validation fail.
- Returning only the last output of a group breaks jobs that read an inner step.
- A recursive climb passes Python's default limit of 1000 frames on a long chain. The code here uses loops.
- A cycle such as `A -> B -> A` gives every job one parent, so a climb without a cycle check never ends.
- Wall-clock tests are slow and unreliable. A fake clock or a count of `start` calls is better.

**How to say it in the interview:**

1. "I will read the runner first and measure each job in three parts: waiting, starting and working."
2. "The trace shows 5 seconds of startup for 1 second of work, and the runner already overlaps independent jobs. So the number of starts is the problem."
3. "A job with one parent can never start before that parent ends, so it can run inside the same started job. I need to ask whether siblings may be merged, because they would lose their overlap."
4. "The first function visits parents before children and copies the parent's group. The second joins the steps and rewrites the parents by group, without repeats."
5. "A group has one entrance, so the merged graph has no cycle. Both functions are linear in jobs plus links."
6. "I will test that the outputs match, that the start count drops, and that a fork with long children shows the trade-off. If that case matters, I will merge only children that have no siblings."
