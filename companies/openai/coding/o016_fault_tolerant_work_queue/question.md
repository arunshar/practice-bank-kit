# o016: Fault-tolerant work queue with retries and a dead-letter queue

- **Kind:** coding
- **Topic:** stacks, queues and monotonic structures
- **Roles:** Infra Eng, SWE
- **Level:** untagged
- **Round:** phone screen and onsite coding, 60 minutes
- **Reported month:** Oct 2026
- **Mentions:** 6 linked discussions, trend count 6 from Aug to Oct 2026, frequency label "medium", difficulty "medium"
- **Source:** a reported OpenAI interview (Oct 2026)

The source describes the interface and the main rules. It gives no example, no return values and no error rules. One separate interview report gives only the title and says that the round had two parts.

## Problem

Workers take jobs from a queue, and any worker can crash or become slow. Build an in-memory queue that hands a lost job out again and sets a job aside when it has failed too often. Delivery is **at least once**, so a job may run more than once.

**Part 1: reservations, retries and the dead-letter queue**

Write a class `WorkQueue(clock)`. The function `clock()` returns the current time in seconds.

| Call | Meaning |
|---|---|
| `enqueue(job_id, timeout, max_retry)` | Add a job. A worker may hold it for `timeout` seconds at a time. |
| `reserve(job_id)` | Reserve this job for a worker. Return a receipt number, or `None` when the job cannot be reserved now. |
| `reserve_next()` | Reserve the first ready job. Return `(job_id, receipt)`, or `None` when no job is ready. |
| `pass_(job_id, receipt=0)` | The work succeeded, and the job is finished. Return whether the call was accepted. `complete` is a second name for it. |
| `fail(job_id, receipt=0)` | The work failed. The job returns to the queue, or it moves to the dead-letter queue (DLQ) when no retry is left. Return whether the call was accepted. |
| `get_dlq()` | Return the ids of the jobs that ran out of tries. |
| `status(job_id)` | Return `blocked`, `ready`, `reserved`, `cooling`, `done` or `dead`. |

A worker that does not answer before its timeout loses the job. The queue then treats the try as failed.

The interviewer says `pass(jobId)` aloud, but `pass` is a Python keyword, so the method is `pass_`. The five calls `enqueue`, `reserve(job_id)`, `pass_`, `fail` and `get_dlq` come from the source. I added the receipts, `reserve_next` and `status`.

**Part 2: dependencies and cooldowns**

- `enqueue(job_id, timeout, max_retry, depends_on)` takes a list of prerequisite job ids. The dependencies form a directed acyclic graph (DAG). A job can be reserved only after all its prerequisites are done.
- `preempt(job_id, cooldown, receipt=0, preempted_at=None)` takes a reserved job away from its worker. The job cannot be reserved during its cooldown. You are given the moment of the preemption and the length of the cooldown, and you must work out the end yourself. The exact signature is mine.
- A job that returns to the queue takes its place by its **original enqueue time**. The time of its return does not matter.

In the interview, a supplied unit test suite does the grading, and every test must pass. One version of the suite had seven tests. One candidate lost a long time to a small bug in part 1 and could not run part 2. The interviewer still judged the unfinished part to be nearly right.

## Examples

The source shows no example. All four below are mine. Examples 1 to 3 follow the practice drills that the source suggests. Every example starts at time 0.

**Example 1: `max_retry=1` allows two tries**

| Call | Result |
|---|---|
| `enqueue("a", 10, 1)` | |
| `reserve("a")` | `1` |
| `fail("a")` | `True` |
| `get_dlq()` | `[]` |
| `reserve("a")` | `2` |
| `fail("a")` | `True` |
| `get_dlq()` | `["a"]` |
| `fail("a")` | `False` |
| `reserve("a")` | `None` |
| `get_dlq()` | `["a"]` |

**Example 2: a late worker is rejected**

| Time | Call | Result |
|---|---|---|
| 0 | `enqueue("a", 10, 1)` | |
| 0 | `reserve("a")` | `1` |
| 9 | `reserve("a")` | `None` |
| 10 | `reserve("a")` | `2` |
| 12 | `pass_("a", 1)` | `False` |
| 12 | `pass_("a", 2)` | `True` |
| 12 | `get_dlq()` | `[]` |

**Example 3: a diamond of dependencies**

`left` and `right` depend on `root`, and `join` depends on both `left` and `right`.

1. At first only `root` can be reserved.
2. After `root` passes, `left` and `right` can be reserved.
3. `left` passes. A second `pass_("left")` returns `False`, and `join` stays blocked.
4. `right` fails with one retry left, and `join` stays blocked.
5. `right` is reserved again and passes. Now `reserve("join")` returns `1`.

**Example 4: a cooldown and the original order**

Jobs `a`, `b` and `c` are enqueued at times 0, 1 and 2, each with a timeout of 100.

| Time | Call | Result |
|---|---|---|
| 2 | `reserve_next()` | `("a", 1)` |
| 5 | `preempt("a", 3)` | `True` |
| 7 | `reserve_next()` | `("b", 1)` |
| 8 | `reserve_next()` | `("a", 2)` |
| 8 | `reserve_next()` | `("c", 1)` |

## Constraints

- The source states no size limits and no required complexity.
- Plan for many jobs, and avoid looking at every job on each call.
- The clock is passed in, so the tests never sleep.

## Variants

1. **Method name:** Some versions say `complete` and others say `pass`.
2. **Which job to reserve:** The phone screen form reserves a job by its id. The short description only says "reserve", which can also mean the next ready job. Support both.
3. **Meaning of `max_retry`:** It may count the retries after the first try, or it may count all tries. Support both with `max_retry_is_total`.
4. **Part 2:** Dependencies, cooldowns and the original order, as described above.

## Follow-ups

The source shows no follow-up beyond part 2. Two readers of the interview report raised the first two questions, and the page does not answer them. The rest are mine.

1. Does a job that returns to the queue keep its place, or does it go to the end?
2. Could a second part ask for retries plus removal of duplicates? How would you remove duplicates?
3. What should happen to the dependents of a job that reaches the DLQ?
4. How would you accept a prerequisite that has not been enqueued yet?
5. How would you make the queue safe for many threads?
6. How would you make the queue survive a crash, and can delivery be exactly once?
7. How would you add a growing delay between retries?

## Assumptions

These choices are mine wherever the source is silent. The source itself says that the payload, the clock and the meaning of `max_retry` are open.

1. **Retry budget:** `max_retry` counts retries after the first try, so `max_retry=1` allows two tries. With `max_retry_is_total=True` it counts all tries and must be at least 1.
2. **What uses a try:** A `fail` and a timeout each use one. A preemption uses none, because the job did nothing wrong.
3. **Deadline edge:** A reservation made at time $t$ covers $t$ up to, but not including, $t$ + `timeout`. At exactly $t$ + `timeout` the job is lost, and `pass_` returns `False`, even if no other worker has taken it.
4. **Cooldown edge:** The job can be reserved at exactly `preempted_at + cooldown`. A cooldown of 0 is legal and makes the job ready at once. A cooldown that is negative, or that is not a finite number that fits in a float, raises `ValueError`. If the cooldown is already over when the call arrives, the job is ready at once.
5. **Preempt timestamp:** `preempted_at` defaults to the current time. A value in the future or before the reservation raises `ValueError`. If the reservation has already timed out when the call arrives, the call returns `False`.
6. **Receipts:** The receipts of one job are 1, 2, 3 and so on. A receipt of 0 means "whoever holds the job now", which keeps the five-method form working. A receipt of `None` is rejected, because a failed `reserve` returns `None`.
7. **Rejected calls:** `pass_`, `fail` and `preempt` return `False` and change nothing when the job is not reserved or the receipt is old.
8. **Order:** Ready jobs are ordered by enqueue time, then by `job_id` as a string. The second key follows the source. It means that `"10"` comes before `"9"` at equal times.
9. **Blocked jobs:** Their place also comes from their own enqueue time, and the moment of unblocking does not matter.
10. **DLQ order:** Jobs appear in the order in which they died, and each one appears once. Equal deadlines use the order of rule 8. The returned list is a copy.
11. **Dead prerequisite:** Its dependents stay blocked. They do not enter the DLQ, because `get_dlq` must hold exactly the jobs that ran out of tries.
12. **Prerequisites:** Each one must already be enqueued, so a cycle cannot appear. A repeated id counts once. A finished prerequisite counts as satisfied.
13. **Bad input:** `enqueue` raises `ValueError` and adds nothing for a used id, an id that is not a non-empty string, a timeout that is not a positive finite number that fits in a float, a `max_retry` that is negative or not an integer, a `depends_on` that is a plain string, or an unknown prerequisite. A boolean does not count as a number, here or as a cooldown. Ids stay used after a job finishes.
14. **Unknown job:** Every other call raises `KeyError`.
15. **Clock:** It must not go backward. The queue raises `ValueError` if it does.
