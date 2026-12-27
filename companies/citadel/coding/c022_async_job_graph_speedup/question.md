# c022: Speed up an asynchronous Python job graph

**Kind:** coding (topic graph traversal, topological order and union-find). **Roles:** SWE and quant finance on EQR. **Level:** experienced hire with a Master's degree. **Round:** EQR interview, round not stated. **Reported month:** Oct 2026, for an interview in Nov 2025. **Mentions:** 1. **Source:** a reported Citadel interview (Oct 2026).

**What the source gives:** Only a short summary from memory was available. It describes the slow codebase, the cause that was found, the idea of the fix, and the fact that two functions had to be written. The candidate did not remember the merge rules or the two function signatures. All code, names and examples below are additions for this bank.

## Problem

You receive an asynchronous Python codebase that runs jobs on a platform. Some jobs must wait for other jobs, and the dependencies contain no cycle. The results are right, but a run takes much longer than expected. In the interview the codebase was fairly large. Here it is reduced to the parts that matter.

**The data:**

- A `Step` has a `name`, a tuple of `inputs`, and an async function `work`. The inputs are names of steps. `work` receives a dict from each input name to that step's output.
- A `Job` has a `name`, a tuple of `parents`, and a tuple of `steps`. The platform starts a job once, after all its parents have finished. The steps of a job then run one after another.
- In the slow system every job holds exactly one step, and that step has the job's name.

**The runner:**

```python
async def run_jobs(jobs, start):
    """Return the output of every step, keyed by step name."""
    check_jobs(jobs)    # raises ValueError on bad names, parents or step inputs
    children = {job.name: [] for job in jobs}
    unfinished_parents = {job.name: len(job.parents) for job in jobs}
    for job in jobs:
        for parent in job.parents:
            children[parent].append(job)
    outputs = {}
    finished = 0

    async def run_one(job):
        nonlocal finished
        await start(job.name)    # the platform prepares a place for this job
        for step in job.steps:
            outputs[step.name] = await step.work({name: outputs[name] for name in step.inputs})
        finished += 1
        for child in children[job.name]:
            unfinished_parents[child.name] -= 1
            if unfinished_parents[child.name] == 0:
                group.create_task(run_one(child))

    async with asyncio.TaskGroup() as group:
        for job in jobs:
            if not job.parents:
                group.create_task(run_one(job))
    if finished != len(jobs):
        raise ValueError("the jobs contain a cycle")
    return outputs
```

**Part 1:** Read the code and the trace in the first example. Say where the time goes and how you would confirm it. You may not change `start` or any `work` function. Answer this part before you read Part 2.

**Part 2:** The interviewer agrees that the platform should start fewer jobs. A job with exactly one parent should become part of that parent. Write the two missing functions.

1. `group_jobs(jobs)` returns a dict of groups. Every job that has exactly one parent in the given graph joins the group of that parent. Each key is the group's first job, and each value lists the group's job names in an order that is safe to run.
2. `merge_jobs(jobs, groups)` returns a new list with one `Job` per group. The new job takes the name of the group's first job and holds all the steps of the group. `run_jobs` must accept the new list without any change, and it must return the same outputs as before.

## Examples

All examples are additions for this bank. The source gives none. In each one, `X -> Y` means that `X` is a parent of `Y`.

**A trace of the slow system:** The graph is `A -> B -> C`. Each `work` call takes 1 second.

| Job | started at | finished at |
|---|---|---|
| `A` | 0 | 6 |
| `B` | 6 | 12 |
| `C` | 12 | 18 |

**Groups for Part 2:**

| # | Graph | `group_jobs` | jobs started before | jobs started after |
|---|---|---|---|---|
| 1 | `A -> B`, `B -> C` | `{A: [A, B, C]}` | 3 | 1 |
| 2 | `A -> B`, `A -> C` | `{A: [A, B, C]}` | 3 | 1 |
| 3 | `A -> B`, `A -> C`, `B -> D`, `C -> D` | `{A: [A, B, C], D: [D]}` | 4 | 2 |
| 4 | `X -> Z`, `Y -> Z`, `Z -> W` | `{X: [X], Y: [Y], Z: [Z, W]}` | 4 | 3 |

In examples 2 and 3, `C` may also come before `B` inside the group.

In example 3, `merge_jobs` returns two jobs. Job `A` has no parents and holds the steps `A`, `B` and `C`. Job `D` has the parents `(A,)` and holds the step `D`.

## Constraints

The source states no limits. These are choices for this bank.

- There are 0 to 20,000 jobs, and a chain of dependencies can be that long.
- Jobs can arrive in any order, so a child may be listed before its parent.
- Every output must stay available under its own step name.
- The code needs Python 3.11 or newer, because the runner uses `asyncio.TaskGroup`.

## Variants

The source shows no variants. These are additions for practice.

1. **Repeat the rule:** In example 3, `D` has only one parent after the merge. Apply the rule again and again until no job has exactly one parent. Write `group_jobs_repeatedly(jobs)`. Example 3 then gives `{A: [A, B, C, D]}`, and the other three examples do not change.
2. **Keep the parallel work:** A job may join its parent only when it has exactly one parent and that parent has exactly one child. Write `group_only_children(jobs)`. Example 1 gives one group, examples 2 and 3 merge nothing, and example 4 joins `Z` and `W`.

## Follow-ups

The source shows no follow-ups. These are additions for practice.

1. **Predict the run time:** Any number of jobs may run at once. Each start takes `startup` seconds, and `seconds` maps each step name to its duration. Write `finish_time(jobs, startup, seconds)`, which returns when the last job ends. The slow trace above gives 18, and its merged form gives 8.
2. **Pick a rule:** Write `fastest_groups(jobs, startup, seconds)`. It returns the groups of the base rule, variant 1 or variant 2, whichever finishes first.
3. **Can merging make the run slower?** Give an example.
4. **Limited workers:** What changes when only `W` jobs can run at the same time?
5. **Parallel steps inside a merged job:** What if a merged job could run independent steps at the same time?
6. **Failures:** What does merging do to retries and to resource limits?

## Assumptions

- **Signatures:** The original signatures are unknown. This bank uses one function that plans the groups and one that builds the merged jobs.
- **One parent:** The base rule counts parents in the graph as given. It does not count again after a merge. Variant 1 does that.
- **Several children:** A parent with several children absorbs each child that has no other parent. The report does not say whether that was allowed, so ask.
- **No parents:** A job with no parents stays the first job of its own group. Two such jobs never share a group.
- **Order:** Any order inside a group is legal when each job comes after its parents. The order of the dict keys, the merged jobs and their parents is free.
- **Merged parents:** When several old parents end up in one group, the new job lists that group once.
- **Dependencies without data:** A job can wait for a parent and read nothing from it. The merged graph must still respect that wait.
- **Merged finish:** Jobs outside a group wait for the whole group to finish, even when they need only one step of it.
- **Failure:** An exception in `work` ends the whole run. The runner raises an `ExceptionGroup`, and later steps do not run.
- **Bad graphs:** A repeated job or step name, a repeated or unknown parent, a job that is its own parent, a job without steps, an input that the job cannot see, or a cycle raises `ValueError`.
- **Bad groups:** `merge_jobs` raises `ValueError` when a group is empty or does not start with its key. It does the same when a job is missing, unknown or repeated. Every later member must have at least one parent, and all its parents must come earlier in the same group.
- **Times:** `startup` and all durations are finite numbers that are not negative, and zero is allowed. Anything else, including a boolean or a missing duration, raises `ValueError`. An empty graph finishes at 0.
- **Ties:** When several rules finish at the same time, `fastest_groups` prefers fewer groups. If that also ties, any of the tied results is right. Float rounding during the additions must not break a tie.
