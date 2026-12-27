# o014: Data labeling task scheduler

**Kind:** coding. **Topic:** arrays, hashing and prefix sums. **Roles:** SWE, RE, MLE. **Level:** not stated. **Round:** not stated, 60 minutes. **Reported month:** not shown. **Mentions:** 8 linked discussions. **Difficulty:** medium. **Frequency label:** high.

**Source:** a reported OpenAI interview (month not shown). Only a two-sentence summary was available. It names the inputs, the output tuples, and the words fairness and uniqueness. It also ranks this question level with one about infection spread as the most popular new question. The exact rules, the examples, the variants and the follow-ups below are my reconstruction, so ask the interviewer to confirm every rule.

## Problem

A data labeling platform has `t` tasks, `m` models and `h` human labelers. In one job, a human looks at the answer that one model gave to one task, and labels it. Build the schedule of jobs as a list of `(task, model, human)` tuples.

Write `build_schedule(t, m, h)`. Tasks, models and humans are numbered from 0. The schedule must follow these rules.

- **Uniqueness:** Every human labels every task exactly once. The list therefore has `t * h` tuples, and no (task, human) pair repeats.
- **Fair within a task:** For each task, count how many of its jobs use each model. The largest and smallest counts over all `m` models differ by at most 1.
- **Fair within a human:** For each human, count how many jobs use each model. These counts also differ by at most 1.
- **Fair overall:** Over the whole schedule, the model counts differ by at most 1.
- **Order:** Jobs are listed by increasing task, and then by increasing human.

A model that is never used has a count of 0, and it takes part in every comparison. Several schedules can be valid, and any valid one is accepted.

## Examples

The source gives no examples. All of these are mine, and each shows one valid answer.

**Example 1:** `build_schedule(2, 2, 2)` can return

```text
[(0, 0, 0), (0, 1, 1), (1, 1, 0), (1, 0, 1)]
```

Each task uses both models, each human sees both models, and each model has 2 jobs.

**Example 2:** `build_schedule(2, 4, 2)` can return

```text
[(0, 0, 0), (0, 1, 1), (1, 2, 0), (1, 3, 1)]
```

There are 4 jobs and 4 models, so the overall rule forces each model to appear exactly once.

**Example 3:** The list `[(0, 0, 0), (0, 1, 1), (1, 0, 0), (1, 1, 1)]` is not valid for `t = 2, m = 2, h = 2`. Human 0 sees only model 0, so the counts for that human are 2 and 0.

## Constraints

- `t >= 0`, `m >= 1` and `h >= 1`.
- The source states no limits. Plan for up to about one million jobs in the base problem, and for a few thousand jobs in Variants 2 and 3.

## Variants

All three are mine. The first is another natural reading of the summary, so ask which one the interviewer means.

1. **Every model answer is labeled once:** Write `schedule_every_answer(t, m, h)`. Every (task, model) pair appears exactly once, so there are `t * m` jobs. No human sees the same task twice. The total loads of the humans differ by at most 1. For each model, the numbers of its jobs given to each human differ by at most 1. Raise `ValueError` when no such schedule exists. Any order is accepted.
2. **A fixed number of labels per task:** Write `schedule_with_overlap(t, m, h, k)`. Each task needs labels from exactly `k` different humans, with `1 <= k <= h`. The total loads of the humans differ by at most 1, and the three model rules of the base problem still hold. Any order is accepted.
3. **The pairs are given:** Not every human is allowed to label every task. Write `assign_models(pairs, m)`, where `pairs` is a list of distinct `(task, human)` pairs. Return one `(task, model, human)` tuple per pair, in the same order as `pairs`, so that the three model rules hold. Only the tasks and humans that appear in `pairs` count.

## Follow-ups

These are also mine, because the source reports none.

1. The labeling budget may run out at any moment. Write `job_at(n, t, m, h)`, which returns job number `n` of a full valid schedule without building the others. After any number of jobs, the human loads must differ by at most 1, and so must the model counts within each human, within each task and overall.
2. Humans work at different speeds and ask for their next job when they are free. What changes?
3. A human leaves halfway, or new tasks arrive. How do you repair the schedule?
4. How would you test a scheduler that has many valid answers?
5. Is balance enough for a trustworthy comparison of the models?

## Assumptions

- **Meaning of uniqueness:** A (task, human) pair appears exactly once. The source does not define the word.
- **Meaning of fairness:** Two counts are fair when they differ by at most 1. They cannot all be equal when the number of jobs is not a multiple of the number of models.
- **Unused models:** They count as 0. With more models than humans, a task uses `h` different models once each.
- **Zero tasks:** The answer is an empty list, and an empty `pairs` list also gives an empty list.
- **Bad sizes:** A size that is not an integer, a negative `t`, or an `m` or `h` below 1 raises `ValueError`. A boolean is not accepted as an integer.
- **Impossible requests:** In Variant 1, `t >= 1` with `m > h` raises `ValueError`, because one task would need more humans than exist. In Variant 2, `k` outside `1..h` raises `ValueError`, even when `t` is 0.
- **Bad pairs:** A repeated pair, or a task or human number that is negative or not an integer, raises `ValueError`.
- **Job numbers:** `job_at` counts from 0. A number outside `0..t * h - 1` raises `ValueError`, so a negative number never means "from the end".
- **Time:** Jobs have no length and no start time. The list order is the only order.
