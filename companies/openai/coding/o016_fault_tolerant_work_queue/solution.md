# o016 solution: Fault-tolerant work queue with retries and a dead-letter queue

**Clarifying questions:**

- Does `max_retry` count retries after the first try, or all tries?
- Does a timeout use a retry, the same as an explicit failure?
- Is a `pass_` at the exact deadline accepted?
- How do I tell the first worker from the second one, when `pass_` takes only a job id? Can `reserve` return a receipt?
- Does a worker reserve a named job or the next ready job?
- Where does the time come from? Can I pass in a clock?
- Does a job that comes back keep its original place?
- Does a preemption use a retry?
- What happens to jobs that depend on a dead job?

**Brute force:** Keep one record per job. On every call, look at all $n$ jobs and expire the reservations and cooldowns that are over. To reserve the next job, scan all jobs again and take the smallest `(enqueue time, job_id)` whose prerequisites are all done. A call costs $O(n + E)$ time, where $E$ is the number of dependency edges, and the space is $O(n + E)$. The randomized test uses a model like this.

**Optimal approach:** Treat each job as a small state machine and write the transitions first.

| From | Event | To |
|---|---|---|
| blocked | the last prerequisite passes | ready |
| ready | reserve | reserved |
| reserved | pass | done |
| reserved | fail or timeout, tries left | ready |
| reserved | fail or timeout, no tries left | dead |
| reserved | preempt | cooling |
| cooling | the cooldown ends | ready |

Three structures support these transitions.

1. A dictionary maps each id to its job record.
2. A min-heap holds the ready jobs by `(enqueue time, job_id)`.
3. A min-heap holds the timers. A timer is the end of a reservation or the end of a cooldown.

The key insight is that no background thread is needed. Nobody can see the state between two calls, so each public call first applies every timer that is due. After that step the state is exactly right for the current time.

The second insight is about old entries. A heap cannot cheaply delete from the middle, so a finished reservation leaves its timer behind. Every timer therefore has its own number, and the job stores the number of its one live timer. A timer whose number does not match is skipped. Without this check, an old deadline can end a new reservation or wake a cooling job too early.

The third insight is that the ready key never changes. If a job is reserved by name, its ready entry stays in the heap. When the job comes back, that entry is still correct, so I do not push a second one. The ready heap then holds at most one entry per job.

Dependencies use a counter. Each job knows how many prerequisites are not done, and each job lists its dependents. Only an accepted `pass_` lowers the counters. A duplicate `pass_`, a retry or a dead prerequisite never reaches that code.

**Why it is optimal:** Suppose that $n$ jobs are all enqueued at the same time. Then $n$ calls of `reserve_next` return the ids in sorted order. Sorting by comparisons needs $\Omega(n \log n)$ steps in the worst case, so these $2n$ calls cannot cost less than $\Omega(\log n)$ each on average in that model. The heaps reach that bound. The argument does not cover a queue that breaks ties by arrival, or one that uses a different model such as integer time buckets.

**Complexity:** Let $n$ be the number of jobs, $E$ the number of dependency edges and $T$ the number of timers in the heap.

| Call | Time |
|---|---|
| `enqueue` | $O(\log n + d)$ for $d$ prerequisites |
| `reserve` | $O(\log T)$ |
| `reserve_next` | $O(\log n + \log T)$ amortized |
| `pass_` | $O(1 + u \log n)$, where $u$ is the number of dependents |
| `fail`, `preempt` | $O(\log n + \log T)$ |
| `status` | $O(1)$ |
| `get_dlq` | $O(k)$ for $k$ dead jobs, because it copies the list |

Each call also pays for the timers that are due. A timer is pushed once and popped once, so this adds $O(\log n + \log T)$ amortized per reservation or preemption. Space is $O(n + E + T)$. A stale timer stays until its time comes, so $T$ can exceed $n$ when jobs are reserved again and again within one long timeout. If that matters, rebuild the timer heap when more than half of it is stale.

**Variants:**

- **Part 1 only:** With `reserve(job_id)` as the only way to reserve, a dictionary is enough at first. Check the deadline of the named job on access, and scan the reserved jobs inside `get_dlq`. This passes a small test suite quickly. The heaps matter once there is a "next" job.
- **`complete` or `pass`:** One method calls the other.
- **Meaning of `max_retry`:** The job stores `allowed_failures`. It is `max_retry + 1` in the default reading and `max_retry` in the other one. The rest of the code does not change.
- **Part 2:** Dependencies start a job in the blocked state. A preemption moves it to the cooling state with a timer at `preempted_at + cooldown`.

**Follow-ups:**

1. **Place of a returning job:** It keeps its original place. The question page says so, and it reports that this one rule has failed whole rounds. A plain first-in, first-out deque cannot do this, because it adds the job at the end. The cost of the rule is that an old job that keeps failing is tried again before newer jobs. The retry limit bounds this.
2. **Removing duplicates:** Two kinds of duplicates exist. For a repeated `enqueue`, use the job id as the key and reject or ignore the second call. My version rejects it and remembers ids forever, so a real system needs a time window or a cleanup rule. For a repeated run of the same job, the worker needs an idempotent action, for example a database write keyed by the job id.
3. **Dependents of a dead job:** I leave them blocked, so `get_dlq` holds exactly the jobs that ran out of tries. An operator can fix the cause and send the dead job back, and the dependents then continue. The other choice is to cancel all descendants with a breadth-first walk and report them in a separate list. I would ask which one the product wants, because silent waiting needs an alert.
4. **Prerequisites that are not enqueued yet:** Keep a map from each missing id to the jobs that wait for it, and count the missing id as not done. A cycle becomes possible, so each `enqueue` must check whether the new job can reach itself through known edges. That check costs $O(n + E)$ in the worst case. For a whole batch, one topological sort checks all jobs at once.
5. **Many threads:** Put one lock around each public method. The critical sections are short, and workers run the jobs outside the lock. To let workers wait for a job, use a condition variable. A waiting worker sleeps until the next timer is due or until a new job is ready.
6. **Crash safety and exactly once:** Write each accepted transition to a durable log before you answer, and rebuild the state from the log after a restart. Use wall-clock deadlines there, because a monotonic clock does not survive a reboot. The queue alone cannot give exactly-once effects. A worker can finish the work and crash before `pass_`, and the queue cannot tell this case from a crash before the work. At-least-once delivery plus idempotent work gives the effect that people want. The receipt also helps outside the queue, because a storage system can refuse a write that carries an older receipt.
7. **Growing delay between retries:** Reuse the cooling state. After a failure, set a timer at `failed_at + base * 2 ** (failures - 1)`, with an upper limit and some random spread. For a `fail` call, `failed_at` is the current time. For a timeout, it is the deadline, because the queue may notice the timeout only at a later call. The spread stops many jobs from returning at the same moment.

**Pitfalls:**

- Rushing into part 2 is a poor trade. The question page rates a clean part 1 above a hurried part 2.
- Most lost tests are in part 2, and the timing rules cause them. Draw the blocked, ready, reserved and cooling states before you change the part 1 code.
- A late `pass_` from the first worker can finish the second worker's reservation. A job id alone cannot separate the two workers, so return a receipt.
- An old deadline can end a newer reservation. Give every timer a number and check it.
- `get_dlq` can miss a job that timed out when no other call happened since. Apply the due timers in every public call.
- Pushing a returning job with the current time breaks the order rule.
- The cooldown starts at the preempt timestamp. Starting it when the call is processed makes the job wait too long.
- Counting reservations as tries makes a preemption use up a retry. Count failures instead.
- Lowering a dependency counter on a rejected or duplicate `pass_` unlocks a job too early.
- `pass_(job, reserve(job))` with a failed reserve sends `None`. If `None` meant "do not check", a worker could finish another worker's job.
- Calling `time.time()` inside the class forces the tests to sleep. Pass the clock in.

**How to say it in the interview:**

1. "Let me fix the rules first. I read `max_retry=1` as two tries, a timeout uses a try, and a pass at the exact deadline is too late. Is that right?"
2. "I will draw the states and the transitions, and then each method is one transition."
3. "Every public call first applies the timeouts that are due. That way I need no background thread, and I can test with a fake clock."
4. "`reserve` returns a receipt, so a late answer from a worker that lost the job is rejected. If the test suite calls `pass_` with only an id, that still works."
5. "I will get part 1 green on your tests before I touch part 2. Part 2 then adds two states, blocked and cooling."
6. "Returning jobs keep their original enqueue time as the key. I will test the diamond, a duplicate pass, a cooldown edge and a dead prerequisite."
