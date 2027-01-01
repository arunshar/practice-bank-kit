# o014 solution: Data labeling task scheduler

The two signatures, the Part 2 construction and its three short proofs are reported. The code for the three variants, the strict meaning of balance and the practice variants are mine.

**Clarifying questions:**

- Does Part 1 need any balance, or only enough work and no repeats? Reports differ on this.
- Does balance hold after every job, or only at the end of each day? Reports differ on this too.
- Is balance checked inside each task, or over all (task, model) pairs of the whole platform?
- Must every task get at least one label? The written rules do not ask for it.
- What do I return when no schedule exists, and what when `k` is 0?
- May I return any valid schedule, and do you want the shortest one?

**Brute force:** Keep one counter for (task, model) and one for (task, human). At each step, give the next human the unused (task, model) choice with the lowest counts. A scan over all choices costs $O(tm)$ per job, so the schedule costs $O(hktm)$. The source encourages this answer. The tests use a different brute force. They try every set of (task, human) pairs on small sizes, which confirms when a schedule exists and how short it can be.

**Optimal approach:**

- **Part 1:** Human $u$ labels tasks $0$ to $k - 1$, always with model 0. This needs $k \le t$ and nothing else.
- **Part 2:** Work in $k$ rounds, and let every human do one job per round. In round $r$, human $u$ gets task $(u + r) \bmod t$. Keep one counter per task. A task that has $c$ jobs so far gets model $c \bmod m$ next. For $t = 3, m = 2, h = 4, k = 2$ this gives exactly the list in Example 1.

**Why it is correct:**

- **No repeats:** Human $u$ meets tasks $u, u + 1, \ldots, u + k - 1$ modulo $t$. They are all different because $k \le t$.
- **(task, human) balance:** Each pair appears at most once, so each count is 0 or 1. The gap is at most 1 at every prefix, and no bookkeeping is needed.
- **(task, model) balance:** A task uses models $0, 1, \ldots, m - 1, 0, 1, \ldots$ in turn. After $c$ jobs, each model has $\lfloor c / m \rfloor$ or $\lceil c / m \rceil$ jobs. These two numbers differ by at most 1, and this holds for every $c$.
- **Feasibility:** A human can label at most $t$ tasks, so $k > t$ is impossible. When $k \le t$ and the sizes are positive, the construction above always works. The only condition is therefore $k \le t$.

**Why it is optimal:** Each tuple adds 1 to the work of exactly one human. All $h$ humans must reach $k$, so every valid schedule has at least $hk$ tuples. The construction has exactly $hk$. Writing the output already takes $\Omega(hk)$ time.

**Complexity:** Arithmetic operations count as $O(1)$. My grid helper computes one gcd for each cell to stay short. The bounds below assume that the gcd is moved out of the loop.

| Function | Time | Extra space beyond the output |
|---|---|---|
| `build_basic_schedule` | $O(hk)$ | $O(1)$ |
| `build_balanced_schedule` | $O(t + hk)$ | $O(t)$ |
| `build_pairwise_schedule` with $E = hk$ | $O(E(E + m))$ worst case | $O(E + m)$ |
| `next_day` with $n$ new tasks | $O((n + h(1 + s)) \log T)$ | $O(T + h + J)$ for the whole object |
| `assign_annotators` | $O(n)$ plus one gcd | $O(1)$ |
| `build_schedule` | $O(th)$ plus one gcd | $O(1)$ |
| `schedule_every_answer` | $O(tm)$ plus one gcd | $O(1)$ |
| `job_at` | $O(\log m)$ | $O(1)$ |
| `assign_models` with $E$ pairs | $O(E(E + m))$ worst case | $O(E + m)$ |
| `schedule_with_overlap` | the same, with $E = tk$ | $O(E + m)$ |

In `next_day`, $T \ge 2$ is the number of tasks so far, $J$ is the number of jobs so far, and $s$ is the largest number of tasks that one human has labeled. The $O(t)$ term in Part 2 comes from the list of counters. A dictionary removes it and gives the reported $O(hk)$.

**Variants:**

1. **All pairs are balanced:** I split the work into two steps.
   - **Choose the (task, human) pairs:** In the reported construction, the numbers of jobs per task can drift apart. For $t = 4, h = 2, k = 2$ the tasks get 1, 2, 1 and 0 jobs. I replace $(u + r) \bmod t$ with the grid formula of practice variant A, where rounds are rows, humans are columns and tasks are the labels. Task loads and human loads then stay within 1 at every prefix, and a human still meets $k$ different tasks.
   - **Choose the models:** Cut the jobs of each task, in list order, into groups of $m$. Do the same for each human. The counts of a row stay within 1 at every prefix exactly when no full or partial group repeats a model. This is edge coloring of a bipartite graph. Groups are nodes, jobs are edges and models are colors, and a node has at most $m$ edges. König's theorem says that $m$ colors are enough, and practice variant D finds such a coloring.
   - **From rows to the whole table:** Task loads are $c$ or $c + 1$ at any prefix. Let $f = \lfloor c / m \rfloor$. Then $c + 1 \le (f + 1)m$, so every (task, model) count is $f$ or $f + 1$. The same argument works for humans.
   - **A shortcut for the looser reading:** If balance is checked only inside each task and inside each human, `build_schedule(k, m, h)` already works in linear time. It uses only tasks $0$ to $k - 1$ and leaves the other tasks without labels, so say this aloud and ask.
2. **New tasks arrive each day:** I keep a heap of (labels so far, task). For each human, I pop the tasks that this human has done, take the first one that is left, and push the others back. The next model is the label count modulo $m$, so the argument of Part 2 covers every prefix over all days. Past jobs never change. The daily rule does not promise (model, human) balance. An early choice can even make it impossible. Take $m = 2$ and day 1 with the jobs $(0, 0, 0)$ and $(1, 1, 1)$. If no new task arrives on day 2, human 0 must do task 1. This human needs model 1 next, but the task needs model 0.
3. **Annotators, models and questions:** I deal the jobs in blocks of $m$. A block has one annotator and one question, and it runs through all $m$ models. Each annotator therefore sees full sets of models plus at most one partial set. The blocks go to the annotators in turn, and the grid formula picks the question. Question loads stay within 1 after each block, so the next question always has the lowest count, and all pair counts stay within 1. Annotator loads can differ by up to $m$. If they must stay within 1, I would fix even (question, annotator) pairs and color them as in variant 1.

**Practice variants (the bank's own):**

- **A, `build_schedule`:** View the schedule as a grid with one row per task and one column per human. I read it row by row and count models $0, 1, 2, \ldots$ with wrap-around. This makes every row and the total fair. The columns are the difficulty, because the row pattern repeats after $L = m / \gcd(h, m)$ rows. The fix skips one extra model each time $L$ rows are finished:

$$\text{model}(i, j) = \left(i \cdot h + j + \lfloor i / L \rfloor\right) \bmod m$$

  Let $g = \gcd(h, m)$, so $L = m / g$.
  - **Task:** One row is a run of $h$ consecutive numbers modulo $m$, so its counts differ by at most 1.
  - **Total:** A block of $L$ rows is a run of $Lh$ consecutive numbers. This is a multiple of $m$, so each full block uses all models equally. The last partial block is one run, so the total counts differ by at most 1.
  - **Human:** Look at rows $0$ to $m - 1$ in column $j$. The part $ih \bmod m$ takes only multiples of $g$, and it takes each one once per block. The skip takes the values $0$ to $g - 1$. Together they give $m$ different models. Moving down by $m$ rows adds $g$ to every model in the column, so each group of $m$ rows is again a full set. The last partial group has no repeats.
- **B, `schedule_every_answer`:** The same grid has one row per task and one column per model, and each cell needs a human. When $m \le h$, a row is a run of at most $h$ numbers, so it has no repeated human. When $m > h$, a task has more answers than there are humans, so two answers would reach the same human and no schedule exists.
- **C, `schedule_with_overlap`:** I deal the $tk$ label slots to the humans in turn, so slot $s$ goes to human $s \bmod h$. The $k$ slots of a task are consecutive and $k \le h$, so they reach different humans. The pairs are now fixed, and D adds the models.
- **D, `assign_models`:**
  - **Split:** I cut the edges of each task and each human into groups of $m$ in input order, and the last group may be smaller. No group may repeat a model.
  - **Color:** For each new edge I find a model $a$ that is free at the task group and a model $b$ that is free at the human group. If $a$ is taken at the human group, I follow the path that starts there and alternates $a, b, a, \ldots$, and I exchange the two models along it. The path can enter a task group only through an $a$ edge. The task group of the new edge has no $a$ edge, so the path never reaches it, and $a$ becomes free at both ends.
  - **Balance the total:** Suppose that model $p$ has at least 2 more edges than model $q$. The edges of these two models form paths and even cycles. Some path must have one more $p$ edge than $q$ edges. Exchanging the models on that path moves one unit from $p$ to $q$, and every group stays valid. Repeating this ends with a gap of at most 1.
- **E, `job_at`:** It uses `divmod(n, h)` to find the cell and then the formula of A. Workers without shared state can each compute their own jobs.

**Follow-ups:**

1. **(task, human) balance:** A pair appears at most once, so its count is 0 or 1. Two such numbers cannot differ by more than 1.
2. **Floor or ceiling:** Write $c = qm + r$ with $0 \le r < m$. The task has gone through all models $q$ times, and the first $r$ models have one extra job. The counts are $q + 1$ for those models and $q$ for the others.
3. **Shorter list:** No. One tuple raises the total of one human by 1, and $h$ humans each need $k$.
4. **Does greedy hold, and can it get stuck:**
   - **One kind of pair:** If I always raise a count that equals the minimum of its row, a gap of at most 1 stays at most 1. Part 2 needs only this, so greedy is safe there.
   - **Two kinds of pairs with annotators:** The greedy choice needs a pair (model, question) with the lowest count and an annotator for whom that model is also lowest. Such a choice always exists when jobs may repeat. Let $S$ be the models that still have a question at the lowest count. Suppose that no annotator has a model of $S$ at the annotator's minimum. Then each annotator has one more job for every model in $S$ than for the annotator's lowest model, and no model has more. So a model in $S$ has at least as many jobs in total as any other model. But a model outside $S$ has strictly more jobs than a model in $S$, because all its questions are one step ahead. This is a contradiction. The case where $S$ holds all models is immediate, because each annotator has some lowest model.
   - **The harder follow-up:** Here a human cannot repeat a task, and greedy can get stuck. Take $t = 2, m = 3, h = 3, k = 2$. Humans take turns, and each picks the free (task, model) choice with the lowest sum of its two counts, with ties to the lowest numbers. The first five jobs are $(0,0,0), (0,1,1), (0,2,2), (1,1,0), (1,0,1)$. Human 2 must now do task 1. The task needs model 2, and human 2 has already used model 2. I found this case by running that greedy rule. The exchange along a path in variant D repairs such cases.
5. **Does every task get labels:** Not always. With $h = 1, k = 1$ and $t = 5$, four tasks get no label, and the written rules allow it. If the platform wants even coverage, I use the pairs of variant 1, which keep the task loads within 1.
6. **A human leaves:** Finished jobs are fixed. I give the open pairs to the humans with the smallest loads who have not seen those tasks, and I keep the counter of each task. The (task, model) balance holds if the models are chosen when each job starts. If the plan also balances humans, I color only the open pairs again. The gap over old and new jobs together can then exceed 1. Each handed-out job also needs a lease with a timeout, so that an abandoned job returns to the pool.
7. **Testing:** I test the rules and not one fixed list. A checker walks over the list, updates the counts after each job, and includes models and humans with a count of 0. I first test the checker on known bad lists. Then I run all small sizes, compare the length with a brute force, and add random larger sizes. In an interview I would also check five to ten small cases by hand.
8. **Is balance enough:** Balance stops a strict human from hurting one model much more than another. It does not remove other bias. I would hide the model name, shuffle the task and model numbers before scheduling, and add some tasks with known answers to measure each human.

**Pitfalls:**

- The model $(u + r) \bmod m$ depends on the human and the round only. For $t = 3, m = 2, h = 4, k = 2$ it gives task 2 model 0 twice and never model 1. Count per task instead.
- A checker that reads counts only for the models that appear will miss an unused model.
- A check at the end of the list does not prove balance at every prefix.
- Check the sizes before `k == 0`, and keep `None` and `[]` as two different answers. A caller that writes `if not schedule` mixes them up.
- Do not promise equal counts. A gap of 1 is forced when the number of jobs is not a multiple of $m$.

**How to say it in the interview:**

1. "Let me first confirm two things. Does Part 1 need balance, and is balance checked after every job or once per day?"
2. "A human can do at most `t` tasks, so `k <= t` is the only condition. Each tuple helps one human, so the shortest list has `h * k` jobs."
3. "I go in `k` rounds. In each round every human moves to the next task, so nobody repeats a task."
4. "The (task, human) counts are 0 or 1, so they are balanced for free. For the models, each task cycles through them with its own counter."
5. "Let me write a small checker that looks at every prefix, and run your example through it."
6. "If (model, human) must be balanced too, a greedy choice can get stuck. I would treat it as coloring the edges of a bipartite graph and repair conflicts along an alternating path."
