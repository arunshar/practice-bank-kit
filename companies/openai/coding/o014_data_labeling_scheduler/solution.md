# o014 solution: Data labeling task scheduler

The source gave only a short summary, so the exact rules here are my reading of it. The first minutes of the real round should go to the questions below.

**Clarifying questions:**

- What must be unique: the (task, human) pair, the (task, model) pair, or only the whole tuple?
- What must be fair: the load of each human, the use of each model, or both? Is a difference of 1 allowed?
- Must fairness hold inside each task and inside each human, or only in total?
- Does every human label every task, or does a task need only `k` labels?
- Does the order of the list matter, and may I return any valid schedule?
- What should happen when no valid schedule exists?

**Brute force:** Fix the $t \cdot h$ pairs (task, human), try all $m^{t \cdot h}$ ways to add a model, and keep the first fair one. Each check costs $O(th + (t + h + 1)m)$. The tests use this as the judge on small inputs.

A greedy rule is the next idea. It walks over the pairs and picks the least used model for this task, this human and the whole schedule. I ran it with lexicographic priorities in all six orders, with ties going to the lowest model number. Each order fails for $t = 2, m = 3, h = 3$. With the order human, task, total, it gives human 2 model 0 in the second task, where model 0 was already used and model 2 was not. An early choice can remove every good choice for a later pair.

**Optimal approach:** View the schedule as a grid with one row per task and one column per human. Each cell needs a model. I read the grid row by row and count models $0, 1, 2, \ldots$ with wrap-around. This makes every row fair and the total fair, because any run of consecutive numbers uses the models evenly.

The columns are the difficulty. With $t = m = h = 2$, plain counting gives every row the models $0, 1$, so human 0 sees only model 0. The row pattern repeats after $L = m / \gcd(h, m)$ rows. The fix is to skip one extra model each time $L$ rows are finished:

$$\text{model}(i, j) = \left(i \cdot h + j + \lfloor i / L \rfloor\right) \bmod m$$

**Why it is correct:** Let $g = \gcd(h, m)$, so $L = m / g$.

- **Task:** One row is a run of $h$ consecutive numbers modulo $m$, so its counts differ by at most 1.
- **Total:** A block of $L$ rows is a run of $L h$ consecutive numbers. This is a multiple of $m$, so each full block uses all models equally. The last partial block is one run, so the total counts differ by at most 1.
- **Human:** Look at rows $0$ to $m - 1$ in column $j$. The part $i h \bmod m$ takes only multiples of $g$, and it takes each one once per block. The skip $\lfloor i / L \rfloor$ takes the values $0$ to $g - 1$. Together they give $m$ different models. Moving down by $m$ rows adds $g$ to every model in the column, so each group of $m$ rows is again a full set. The last partial group has no repeats. The human counts therefore differ by at most 1.

**Why it is optimal:** The output has $t \cdot h$ tuples, so any method that writes it needs at least that much time. The formula spends $O(1)$ on each tuple after one gcd. A gap of 1 is also the smallest possible gap when the number of jobs is not a multiple of $m$, because equal counts would add up to a multiple of $m$.

**Complexity:** Arithmetic operations count as $O(1)$. The gcd costs $O(\log m)$. My code recomputes it for each cell to stay short, and moving it out of the loop gives the bounds below.

| Function | Time | Extra space beyond the output |
|---|---|---|
| `build_schedule` | $O(th + \log m)$ | $O(1)$ |
| `job_at` | $O(\log m)$ | $O(1)$ |
| `schedule_every_answer` | $O(tm + \log h)$ | $O(1)$ |
| `assign_models` with $E$ pairs | $O(E(E + m))$ worst case | $O(E + m)$ |
| `schedule_with_overlap` | the same, with $E = tk$ | $O(E + m)$ |

**Variants:**

1. **Every model answer is labeled once:** The grid now has one row per task and one column per model, and each cell needs a human. The same formula works with the roles of models and humans exchanged. When $m \le h$, a row is a run of at most $h$ numbers, so it has no repeated human. When $m > h$, a task has more answers than there are humans, so two answers would reach the same human and no schedule exists.
2. **A fixed number of labels per task:** I deal the $t k$ label slots to the humans in turn, so slot $s$ goes to human $s \bmod h$. The loads differ by at most 1. The $k$ slots of a task are consecutive and $k \le h$, so they reach different humans. The pairs are now fixed, and Variant 3 adds the models.
3. **The pairs are given:** This is edge coloring of a bipartite graph. Tasks and humans are the nodes, pairs are the edges, and models are the colors.
   - **Split:** I cut the edges of each task and each human into groups of $m$, and the last group may be smaller. If a group has no repeated model, a full group uses each model once. The counts at that task or human then differ by at most 1.
   - **Color:** For each new edge I find a model $a$ that is free at the task group and a model $b$ that is free at the human group. If $a$ is taken at the human group, I follow the path that starts there and alternates $a, b, a, \ldots$, and I exchange the two models along it. The path can enter a task group only through an $a$ edge. The task group of the new edge has no $a$ edge, so the path never reaches it, and $a$ becomes free at both ends.
   - **Balance the total:** Suppose that model $p$ has at least 2 more edges than model $q$. The edges of these two models form paths and even cycles. Some path must have one more $p$ edge than $q$ edges. Exchanging the models on that path moves one unit from $p$ to $q$, and every group stays valid. Repeating this ends with a gap of at most 1. It also proves that a fair schedule exists for every set of pairs.

**Follow-ups:**

1. **The budget may run out:** The formula already covers this. After any number of jobs, the total is some full blocks plus one run, the current row is one run, and each column prefix is some full groups plus rows without a repeat. All the counts stay within 1. `job_at` uses `divmod(n, h)` to find the cell, so workers without shared state can each compute their own jobs. The loads stay even in the number of jobs, not in the hours worked.
2. **Humans ask for work when free:** A fixed list would make fast humans wait or leave slow humans behind. I would keep the plan of which model each (task, human) pair gets, and let each human walk through their own column at their own speed. The rules for each human then hold at every moment. If the platform must choose tasks live, I would pick the open task with the fewest labels that this human has not seen, and then the model with the smallest counts. This greedy choice carries no promise of a gap of 1, so I would monitor the gap. Each handed-out job also needs a lease with a timeout, so that an abandoned job returns to the pool.
3. **A human leaves or tasks arrive:** Finished jobs are fixed. When every human labels every task, new tasks are simply more rows, and the formula continues with no change. When a human leaves under the overlap rule, I would give the open pairs to the humans with the smallest loads who have not seen those tasks. I would then color only the open pairs. That balances only the new part. The finished jobs can already have a gap above 1, because a Variant 2 schedule is fair as a whole and its first jobs may not be. The gap over old and new jobs together can therefore reach 3 or more. If that matters, I would run the exchange step on paths that contain only open jobs.
4. **Testing:** I would test the rules and not one fixed list. A checker counts jobs per task, per human and per model, and it includes models with a count of 0. I would test the checker on known bad schedules first. Then I would run all small sizes, compare tiny inputs with the brute force, and add random larger sizes.
5. **Is balance enough:** Balance stops a strict human from hurting one model more than another, up to a gap of one job. It does not remove other bias. I would hide the model name, shuffle the task numbers and model numbers before scheduling, and shuffle the order in which each human sees the tasks. The formula has a regular pattern that people could notice. I would also add some tasks with known answers to measure the quality of each human. In the base problem, one human sees one answer per task, so a direct comparison of two answers by the same human needs a different job type.

**Pitfalls:**

- `(i + j) % m` is fair for each task and each human, but it can fail in total. For $t = 2, m = 4, h = 2$ it uses the models $0, 1, 1, 2$, so model 3 is never used.
- `(i * h + j) % m` is fair for each task and in total, but it fails for the humans whenever $h$ and $m$ share a factor and there are enough rows.
- A checker that reads counts only for the models that appear will miss an unused model.
- Do not promise equal counts. A gap of 1 is forced when the division has a remainder.
- In Python, a negative job number would give a wrong tuple without an error, so check the range first.

**How to say it in the interview:**

1. "The words fairness and uniqueness can mean several things, so let me write the rules down and confirm them with you."
2. "I will fix the (task, human) pairs first, because uniqueness decides them. Only the model of each cell is left."
3. "I will write a small checker now, because many schedules are valid and I want to test the rules directly."
4. "Counting models row by row makes each task and the total fair. It can repeat the same pattern for a human, so I shift by one after each full cycle."
5. "The cycle has $m / \gcd(h, m)$ rows. Let me trace two tasks, two models and two humans, and then explain why each column is fair."
6. "The time is linear in the output. If humans can label only some tasks, the formula no longer applies, and I would use bipartite edge coloring."
