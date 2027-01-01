# o014: Data labeling task scheduler

**Kind:** coding. **Topic:** arrays, hashing and prefix sums. **Roles:** SWE, RE, MLE. **Level:** not stated. **Round:** phone screen and onsite coding, 60 minutes. **Reported month:** last asked Jul 2026, with linked reports from Mar to Jul 2026. **Mentions:** 8 linked discussions. **Difficulty:** medium. **Frequency label:** high.

**Source:** a reported OpenAI interview (Jul 2026). The source gives the two function signatures, the rules, one example, a harder follow-up, a streaming part and a second wording. It ranks this question level with one about infection spread as the most popular new question. An earlier version of this entry was rebuilt from a two-sentence summary. Its rules were different, and they remain only as practice variants at the end.

## Problem

A data labeling platform has `t` tasks, `m` models and `h` human labelers. In one job, a human labels the answer that one model gave to one task. Build a schedule, which is a list of `(task, model, human)` tuples. All numbers start at 0.

**Part 1:** Write `build_basic_schedule(t, m, h, k)`. The schedule follows two rules.

- **Enough work:** Every human labels at least `k` tasks in total.
- **No repeats:** A human labels the same task at most once, whatever the model.

Part 1 has no rule about balance, so it may use the models in any way.

**Part 2:** Write `build_balanced_schedule(t, m, h, k)`. The rules of Part 1 still hold, and two more are added.

- **Balance at every prefix:** Cut the list after any number of jobs and look at one task. Count how many of its jobs so far used each model. The largest and smallest counts over all `m` models differ by at most 1. The counts of its jobs over all `h` humans also differ by at most 1. This holds for every task and for every cut.
- **Minimum length:** The list has exactly `h * k` jobs.

Both functions return `None` when no schedule can exist, which means that `k > t` or that `t`, `m` or `h` is 0 or less. Both return `[]` when `k` is 0. A model or a human with no job for a task counts as 0. Many schedules can be valid, and any valid one is accepted.

## Examples

**Example 1 (from the source):** For `t = 3, m = 2, h = 4, k = 2`, this list is valid for Part 2, and therefore also for Part 1.

```text
[(0, 0, 0), (1, 0, 1), (2, 0, 2), (0, 1, 3),
 (1, 1, 0), (2, 1, 1), (0, 0, 2), (1, 0, 3)]
```

Every human has 2 jobs on different tasks. The counts of models 0 and 1 for task 0 go from (1, 0) to (1, 1) to (2, 1), so they never differ by more than 1. Tasks 1 and 2 behave in the same way.

**Example 2 (mine):** Change the fourth tuple of Example 1 to `(0, 0, 3)`. Task 0 has then used model 0 twice and model 1 never, so the list breaks Part 2. It is still valid for Part 1.

**Example 3 (mine):** `build_balanced_schedule(2, 2, 3, 3)` returns `None`, because a human would need 3 different tasks and only 2 exist. `build_balanced_schedule(2, 2, 3, 0)` returns `[]`.

## Constraints

- The source states no limits and no target complexity. It says that brute force is encouraged.
- For practice, plan for up to about one million jobs in Parts 1 and 2 and in Variant 3. Plan for a few thousand jobs in Variant 1, in practice variants C and D, and per day in Variant 2.

## Variants

The source reports these three. It gives no signatures for them, so the names and the exact contracts are mine.

1. **All pairs are balanced (the harder follow-up):** The (model, human) pairs must be balanced too. Write `build_pairwise_schedule(t, m, h, k)` with the rules of Part 2 and the same `None` and `[]` cases. I use the strict meaning of balance here. After any number of jobs, the counts of all `t * m` (task, model) pairs differ by at most 1. The same is true for all `m * h` (model, human) pairs and for all `t * h` (task, human) pairs.
2. **New tasks arrive each day (the streaming part):** The schedule grows day by day and is never restarted, so past jobs are fixed. Each human does at most one job per day. Write a class `DailyScheduler(m, h)` with a method `next_day(new_tasks)`.
   - The method first adds `new_tasks` tasks, which take the next free numbers. It then returns the jobs of that day in order of human.
   - Each human in turn gets the task with the fewest labels so far among the tasks that this human has not labeled. Ties go to the lowest task number. A human with no such task gets no job that day.
   - For each task, the model counts over all days so far differ by at most 1 after every job. To make the output unique, each job uses the lowest numbered model with the smallest count for its task.
3. **Annotators, models and questions (the second wording):** There are `a` annotators, `m` candidate models and `q` questions. Write `assign_annotators(a, m, q, n)`, which returns `n` different `(annotator, model, question)` jobs. The counts of all (model, question) pairs differ by at most 1. For each annotator, the counts over the models differ by at most 1. My version asks for both rules after any number of jobs. Any valid list is accepted.

**Practice variants (the bank's own):** These come from the earlier reconstruction of this entry, and no report mentions them. In these five, fair means that model counts differ by at most 1.

- **A:** Write `build_schedule(t, m, h)`. Every human labels every task exactly once, and jobs are listed by task and then by human. The model counts are fair within each task, within each human and over the whole list.
- **B:** Write `schedule_every_answer(t, m, h)`. Every (task, model) pair appears exactly once, and no human sees the same task twice. The total loads of the humans differ by at most 1. For each model, the numbers of its jobs given to each human also differ by at most 1. Raise `ValueError` when no such schedule exists. Any order is accepted.
- **C:** Write `schedule_with_overlap(t, m, h, k)`. Here `k` has another meaning: each task needs labels from exactly `k` different humans, with `1 <= k <= h`. The total loads of the humans differ by at most 1, and the three model rules of variant A hold. Any order is accepted.
- **D:** Write `assign_models(pairs, m)`, where `pairs` is a list of distinct `(task, human)` pairs. Return one tuple per pair in the same order. The model counts are fair within each task and each human after any number of jobs, and fair in total over the whole list. Only the tasks and humans in `pairs` count.
- **E:** Write `job_at(n, t, m, h)`, which returns job number `n` of a full schedule of `t * h` jobs without building the others. After any number of jobs, the human loads differ by at most 1, and the model counts are fair within each human, within each task and overall.

## Follow-ups

The first three are likely questions according to the source. The source also says that a quick greedy answer may be challenged, which leads to the fourth. The last four are mine.

1. Why does the (task, human) balance need no extra work?
2. Why are the model counts of a task always the floor or the ceiling of `c / m` after `c` jobs?
3. Can the list be shorter than `h * k`?
4. A greedy choice always takes the combination with the lowest counts. Why does the balance hold, and can the choice get stuck?
5. Does every task get labels?
6. A human leaves halfway. How do you repair the schedule?
7. How would you test a scheduler that has many valid answers?
8. Is balance enough for a trustworthy comparison of the models?

## Assumptions

- **Loops differ:** The source says that interviewers disagree on two points. One is whether Part 1 needs (task, human) balance. The other is whether balance holds at every prefix or only at the end of each day. Ask about both before you write code. This entry uses every prefix.
- **Order of the checks:** A bad size returns `None` even when `k` is 0. The source does not rank the two rules.
- **Bad values:** A negative `k`, or a value that is not an integer, raises `ValueError`. A boolean is not accepted as an integer. This is my choice.
- **Variant 2:** `m` and `h` are at least 1 and `new_tasks` is at least 0. Any other value raises `ValueError` and changes nothing.
- **Variant 3:** One annotator may judge the same question for several models, but the same triple never repeats. Sizes below 1 and an `n` outside `0..a * m * q` raise `ValueError`.
- **Practice variants:** `t >= 0`, `m >= 1` and `h >= 1`, and any other size raises `ValueError`.
  - In B, `t >= 1` with `m > h` also raises it. In C, `k` outside `1..h` raises it, even when `t` is 0.
  - In D, a repeated pair or a number that is negative or not an integer raises it. In E, a job number outside `0..t * h - 1` raises it.
  - Zero tasks or an empty `pairs` list gives an empty list.
- **Time:** Jobs have no length. The list order is the only order, except for the days in Variant 2.
