# o052: Distributed crossword puzzle solver, model answer

**Short version:** A task is a piece of the search tree that nobody else owns. Workers run DFS inside a task, save their position every few seconds, and give away part of the tree when other workers are idle. The database counts the open tasks. If the count reaches zero with no fill, the puzzle has no solution.

**Suggested use of 60 minutes:** The report shows no round length, so 60 minutes is an assumption. Spend 5 on questions, 5 on the proof that one machine fails, 8 on the API and tables, 12 on the main flow, 22 on deep dives, and 8 on failures and trade-offs. Give the solver algorithm at most 5 minutes. The most common way to fail is to spend the round on a perfect single-machine solver.

**First sentence to say:** "This looks like a backtracking problem, but the size makes it a job scheduler problem, so let me confirm the size first."

**Clarify:**

| Question | Default if the interviewer has no view |
|---|---|
| How large is the board? | It is 50 x 50 with about 100 slots. |
| Do we need one fill or all fills? | One fill is enough. |
| May the method miss a fill that exists? | No. This rules out a purely random method. |
| Must we prove that no fill exists? | Yes. We return `unsolvable`. |
| How long may a solve take? | Minutes are fine. We aim for 10 minutes on typical boards. |
| May a word appear twice? | Yes, unless the request forbids it. |
| Do clues matter? | No. We store them and ignore them. |
| How many puzzles run at once? | At most 20 share the pool. |

**Scale:**

**One machine cannot enumerate the space:**

```text
fills to try        = 1,000 words ^ 100 slots          = 10^300
one core            = 10^5 nodes/s (assumed)
pool of 1,000 cores = 10^8 nodes/s
time to enumerate   = 10^300 / 10^8                    = 10^292 s
```

This number needs an honest second sentence. More machines alone do not fix 10^292 seconds, because ten times the machines removes only one zero. **Pruning gives the exponential saving, and workers give the linear saving.** We need both. With perfect sharing, 1,000 cores turn a pruned search of 7 days on one core into about 10 minutes.

**Some boards are much harder than others:** Two random English letters match with a chance of about 0.065. Each crossing therefore removes a factor of about 15, or 1.19 zeros. This is a rough estimate that treats crossings as independent.

| Crossings | Expected legal fills | What to expect |
|---|---|---|
| 150 | 10^(300 - 178) = 10^122 | Many fills exist, and DFS often finds one quickly. |
| about 253 | about 1 | These boards are the hardest. |
| 300 | 10^(300 - 356) = 10^-56 | A fill is unlikely, and we must prove it. |

Task sizes will therefore vary widely, and nobody can predict them. That fact drives the load balancing design.

**The dictionary fits on every worker:**

```text
word text  = 1M words x about 10 bytes                 = 10 MB
bit index  = 1M words x 9 letters x 26 bits / 8        = 29 MB
```

**The queue must not hold single nodes:**

```text
nodes per second        = 1,000 cores x 10^5           = 100,000,000/s
10-second work slices   = 1,000 cores / 10 s           = 100 commits/s
live tasks              = 1,000 running + 4,000 queued = 5,000
size of live tasks      = 5,000 x 2 KB                 = 10 MB
```

A queue cannot take 100 million messages per second, but any database can take 100 small commits per second. The unit of work must therefore be a large branch that we can divide later.

**API:**

Public calls:

```text
POST /v1/puzzles                      Idempotency-Key: <key>
  {width, height, slots[], dictionary_id, allow_repeats?: true}
  202 {puzzle_id, status: "pending"}
  400 if a slot leaves the board or two slots in one direction overlap

GET /v1/puzzles/{id}
  200 {puzzle_id, status, progress: {explored_states, active_workers, open_tasks}}

GET /v1/puzzles/{id}/solution
  200 {puzzle_id, status: "solved", solution: [{slot_id, word, direction, position}]}
  409 {status} if the puzzle is not solved

DELETE /v1/puzzles/{id}               cancels the search
```

The status is `pending`, `solving`, `solved`, `unsolvable`, `failed` or `cancelled`. We do not show a percentage, because the size of the remaining tree is unknown and the number would mislead.

Internal calls from a worker to the coordinator:

```text
Claim(worker_id)                       -> task, lease_token, slice_ms, want_children
Checkpoint(task_id, lease_token, checkpoint_id,
           stack, children[], done)    -> ok | stale | stop, slice_ms, want_children
ReportSolution(puzzle_id, words[])     -> accepted | already_solved | invalid
```

**Data model:** I choose PostgreSQL. One transaction can save a worker's position, add new tasks and change the open count. That property makes the `unsolvable` answer safe.

```text
puzzles
  id, owner_id, idempotency_key        UNIQUE (owner_id, idempotency_key)
  parent_puzzle_id                     set when the board was split into separate parts
  dictionary_version, slots, allow_repeats
  status, generation
  open_tasks                           tasks that are not finished
  solution, created_at, finished_at

tasks
  id, puzzle_id, generation
  stack                                the branch this task owns
  state                                pending | leased | done | poisoned
  priority, expiries                   lease expiries since the last checkpoint
  lease_token                          random UUID, new for every claim
  lease_expires_at, explored_states
  last_checkpoint_id                   makes a repeated checkpoint safe
  INDEX (puzzle_id, priority) WHERE state = 'pending'
  INDEX (lease_expires_at)    WHERE state = 'leased'
```

**The stack is the main idea:** A stack is a list of frames. Each frame has four fields: `slot_id`, `word_id`, `next_id` and `end_id`. The frame says, "This slot now holds `word_id`, and the words from `next_id` up to `end_id` are still untried." A frame needs 13 bytes, so 100 frames need 1.3 KB.

One stack does three jobs. It is the DFS position, the checkpoint and the unit that we divide. The ranges use word ids and not list positions, so a newer worker version can continue an old stack.

**Dictionary files:** Object storage holds one read-only file per version. Each worker loads the file at start and keeps it in memory. The index has one bitset for each length, position and letter.

**Architecture:**

```text
 client
   |  submit, status, solution
   v
+-------------+      +------------------------------+
| API gateway |----->| Coordinator (3+ replicas)    |
+-------------+      |  - validates puzzles         |
                     |  - hands out leases          |
                     |  - commits checkpoints       |
                     |  - checks solutions          |
                     |  - recovers expired leases   |
                     +--+----------------^-------+--+
                        |                |       |
            transactions|     claim and  |       | stop message
                        v     checkpoint |       v
              +--------------+     +-----+----------------+
              | PostgreSQL   |     | Workers, 1,000 cores |
              | puzzles,tasks|     |  - local DFS         |
              | sync standby |     |  - dictionary in RAM |
              +--------------+     +-----^----------------+
                                         | load at start
                                   +-----+----------+
                                   | Object storage |
                                   | dictionaries   |
                                   +----------------+
```

**Main flow:**

1. The coordinator validates the board and computes the crossings. One transaction writes the puzzle and one root task, and sets `open_tasks = 1`. The client gets its id.
2. A worker claims the root task and receives a 30-second lease.
3. The worker runs DFS in memory for one time slice. It makes no network call during the slice.
4. At the end of the slice, the worker sends its stack. If the reply to its last call asked for children, it also sends new tasks that it cut from its own stack.
5. The coordinator commits the checkpoint and renews the lease. Idle workers claim the new tasks.
6. A worker that finds a fill reports it. The coordinator checks the fill, marks the puzzle solved and tells everyone to stop.
7. If `open_tasks` reaches zero first, the coordinator marks the puzzle `unsolvable`.

**Fast start:** One root task cannot feed 1,000 cores, so slices last only 0.2 seconds while the queue is short. Each checkpoint can create up to 64 children. Two rounds can give 1 x 65 x 65 = 4,225 tasks, so the pool can fill in a few seconds. Slices then grow to 10 seconds.

**Worker loop:**

```text
while true:
    task = Claim()                        # waits when there is no work
    stack = task.stack
    loop:
        run DFS on stack until the slice ends, the stack is empty, or a fill is found
        if fill found:
            ReportSolution(fill); break
        children = cut(stack, want_children)
        reply = Checkpoint(task, stack, children, done = stack is empty)
        if reply is stale or stop, or stack is empty: break

DFS step:
    f = top frame
    w = next word in [f.next_id, f.end_id) that fits the letters on the board
    if no such w: pop f and return        # this frame is exhausted
    f.word_id = w; f.next_id = w + 1
    if some crossing slot now has no candidate: return      # dead end
    if every slot is filled: report the fill
    else: push a frame for the open slot with the fewest candidates, with the full range
```

This loop closes a task only through a checkpoint, and it always returns to claim more work. A simpler loop often forgets to close the parent after it creates children. The open count then never reaches zero, and the system can never report `unsolvable`.

**Deep dives:**

**1. Dividing the tree:** `cut` finds the shallowest frame that still has untried words. It keeps the first part of the range and gives the rest away. A shallow cut gives away large branches, so workers ask for new work less often.

```text
before:  slot 7 = HELLO, untried [5,000, 9,000)   -> deeper frames ...
keep:    slot 7 = HELLO, untried [5,000, 7,000)   -> deeper frames ...
child:   slot 7 = ?,     untried [7,000, 9,000)
```

A child also stores the words of the frames above the cut, and it marks those frames as closed. It can never walk back into its owner's part.

The simple rule is a fixed threshold. A worker splits when a slot has more than about 10 candidates and the depth is below a limit. This rule is easy to explain, so start with it. It has one weakness: the number of candidates does not predict the size of a branch. I therefore let demand decide. The coordinator asks for children when the queue holds fewer than 4 tasks per worker, and it asks for none when the queue is full.

**2. Duplicate work:** Ask which meaning the interviewer has in mind, because there are three.

| Meaning | Mechanism | Cost |
|---|---|---|
| Two tasks cover the same branch | It cannot happen, because every cut makes separate ranges. | None |
| One task runs twice after a lost lease | Both may run, but the lease token lets only one commit. | At most a few wasted slices |
| Two branches leave the same remaining problem | Each worker keeps a small cache of proven dead ends. | Memory, and it is optional |

The first row deserves a short proof. Take two different positions in the tree where neither contains the other. Their paths separate at one frame, and that frame gives the same slot two different words. The positions therefore differ, even when the slot order changes from branch to branch. A shared "visited" set adds nothing here, and it would need 100 million lookups per second.

The third row is a real saving. Suppose the open slots see the same letters in two branches. If the first branch was fully searched and failed, the second must fail too. The cache key is the set of open slots plus the letters that they see. A key may enter the cache only after its whole branch is exhausted by one worker. If repeats are forbidden, the key must also include the used words. Losing a cache entry costs time and never changes the answer.

**3. Choosing the next slot:** Take the open slot with the fewest candidates. This is the "most constrained variable" rule. A slot with 2 words creates 2 branches, while a slot with 5,000 creates 5,000. The rule also reaches contradictions near the top of the tree, where they remove the most work. Ties go to the slot with more open crossings. For the order of words, sort each length once by how common its letters are. Common letters leave more choices for crossing slots, so the first fill tends to come sooner.

**4. Finding dead ends early:** After each word, the worker updates every crossing slot:

```text
candidates[crossing] = candidates[crossing] AND index[length][position][letter]
```

If a result is empty, the word is rejected at once. This is forward checking. With 50,000 words of one length, a bitset has 6.25 KB, so eight crossings touch about 50 KB. That fits the budget of 10 microseconds per node, subject to a benchmark.

A stronger check repeats the step until nothing changes, so an effect can travel across several slots. It costs more per node, so I run it only on the top frames, where one cut saves the most. Both checks are safe, because they remove only words that cannot be part of any fill under the current choices.

**5. Separate parts of the board:** The crossings form a graph of slots. If the graph has separate parts and repeats are allowed, each part is its own puzzle. Two parts of 50 slots cost 10^150 + 10^150 and not 10^300. The coordinator checks this at submit time and creates one sub-puzzle per part. If one part is `unsolvable`, the whole puzzle is. If repeats are forbidden, the parts affect each other and must stay together.

**6. Leases and crashes:** A checkpoint is accepted only from the current lease holder. One transaction does the following work:

```sql
BEGIN;
SELECT status, open_tasks FROM puzzles WHERE id = :p;  -- FOR UPDATE if tasks are added or closed
-- if the puzzle is no longer 'solving': roll back and reply stop
SELECT last_checkpoint_id FROM tasks WHERE id = :t FOR UPDATE;
-- if it equals :checkpoint_id, this is a repeat: roll back and reply ok
UPDATE tasks
   SET stack = :stack, state = :new_state, expiries = 0,
       last_checkpoint_id = :checkpoint_id,
       lease_expires_at = now() + interval '30 seconds'
 WHERE id = :t AND state = 'leased' AND lease_token = :token;
-- 0 rows means the lease is stale: roll back and tell the worker to drop the task
INSERT INTO tasks ... ;                                           -- the k children
UPDATE puzzles
   SET open_tasks = open_tasks + :k - :closed,
       status = CASE WHEN open_tasks + :k - :closed = 0 AND status = 'solving'
                     THEN 'unsolvable' ELSE status END
 WHERE id = :p;
COMMIT;
```

- **Worker crash:** The lease expires within 30 seconds, and the task returns to `pending` with its last stack. We lose at most one slice of work, which is 10 seconds.
- **Slow worker:** A paused worker may wake up after someone else took its task. Its token is old, so its commit changes no rows.
- **Lost reply:** The worker sends the same checkpoint again. The `last_checkpoint_id` on the task lets the coordinator return the first result, so children are not created twice.
- **Coordinator crash:** Replicas keep no state of their own, so a worker calls another one. Correctness does not need an elected leader. If the interviewer wants one coordinator, ZooKeeper can elect it, and the new leader reads all state from the database.

**7. Stopping early:** The coordinator does not trust a reported fill. It checks all 100 words and every crossing, which takes well under a second. It then changes the status from `solving` to `solved` with a conditional update, so the first valid report wins.

The same transaction raises the puzzle's `generation`. Claims skip tasks with an older generation, so nobody has to clear the queue first. A stop message goes to all workers, and each worker checks a local flag every 1,000 nodes, or about 10 milliseconds. If the message is lost, the next checkpoint returns `stop`. In the worst case, 1,000 cores waste 10 seconds each, which is about 2.8 core-hours.

**8. Proving that no fill exists:** The proof rests on one rule that always holds. Every branch is either exhausted or belongs to exactly one open task. The root task owns the whole tree. A cut moves a branch from one task to another in one transaction. A task closes only when its stack is empty. If `open_tasks` is zero, every branch was exhausted, so no fill exists for this dictionary version.

An empty queue proves nothing, because a running worker may be about to create children. The counter includes running tasks, and that is why it works.

**Poison tasks need care:** A task that crashes five workers in a row must never count as a dead end. It moves to `poisoned`, stays in `open_tasks` and raises an alert. The puzzle can still be solved by another branch, but it cannot become `unsolvable` until someone fixes and finishes that task.

**9. Simulated annealing:** Start with a random word in every slot, and count the crossings that disagree. Change one word at a time. Keep a change that reduces the count. Keep a worse one with probability `exp((old - new) / temperature)`, and lower the temperature slowly.

- **Correct:** Yes, if the coordinator checks every fill. A wrong fill cannot be returned.
- **Complete:** No. A run that finds nothing says nothing about whether a fill exists.
- **Where it helps:** It is easy to run in parallel, and it can be fast on boards with many fills.

I would give it at most 5 percent of the pool, next to the DFS. Its workers never touch `open_tasks`. If the interviewer lets me lead with annealing, DFS still supplies the guarantee.

**10. Sharing the pool:** The coordinator first picks a puzzle by fair share and then picks a task inside it. One hard puzzle can use the whole pool when it is alone, and it gives cores back at the next checkpoint when others arrive. After 10 minutes, a puzzle drops to a lower priority but keeps running. After 24 hours it becomes `failed` with the reason `budget_exhausted`. Its tasks stay for 7 days, so a client can resume it.

**Trade-offs:**

| Choice | Gain | Cost | When I would change it |
|---|---|---|---|
| DFS inside a task | Memory stays at one short stack | It gives less parallel work than BFS | BFS keeps a whole level: two levels at 1,000 words is already 10^6 states |
| Large tasks with checkpoints | 100 commits/s and not 10^8 | A crash loses up to 10 s | Use shorter slices on machines that are often reclaimed |
| Split on demand | It adapts to uneven branches | It needs feedback from the coordinator | A fixed threshold is enough for a first version |
| PostgreSQL as the queue | State, tasks and the count commit together | One primary limits the write rate | Above a few thousand commits/s, split by `puzzle_id` or put Redis in front |
| Dictionary on every worker | No network call per node | 40 MB per machine and a slower start | Keep it, because the size is small |
| No shared dead-end cache | Workers stay independent | Some work is repeated | Add one if a trace shows many equal remainders |

**Redis version:** Many answers use Redis for the queue and PostgreSQL for the state. That works, but the two stores can disagree after a crash. The database row must then be the truth, and the Redis entry is only a hint. A sweeper adds a hint again for every `pending` row that has waited too long.

**Failure modes and monitoring:**

| Failure | Effect | Response |
|---|---|---|
| Worker dies | Its task waits up to 30 s | The lease expires and another worker continues from the stack |
| Many workers vanish together | Solves slow down | Tasks are safe in the database, and the autoscaler adds workers |
| Database primary fails | Checkpoints pause | Workers keep searching and retry. A synchronous standby takes over, so no committed cut is lost |
| Stop message is lost | Some cores waste one slice | The next checkpoint returns `stop` |
| Bug in pruning | A false `unsolvable` answer | Run known solvable boards all day, and compare a sample with a simple solver |
| Bad dictionary file | Wrong candidates | Verify the checksum at load, and refuse to claim tasks for that version |
| One puzzle floods the queue | Others wait | Fair share and a cap on queued tasks per puzzle |

The false `unsolvable` answer is the most dangerous failure, because no client can notice it. A wrong fill is easy to catch, since the coordinator checks every fill.

**Metrics to watch:**

- **Results:** time to first fill at p50 and p95, and the share of puzzles that end as `solved`, `unsolvable` or `failed`.
- **Use of the pool:** the share of idle cores and the number of queued tasks per worker. Idle cores with an empty queue mean that splitting is too slow.
- **Task size:** the share of tasks that finish in under 0.1 seconds. A high share means that splitting is too eager.
- **Search quality:** nodes per second per core, and the average depth of dead ends.
- **Safety:** expired leases, stale commits, poisoned tasks and rejected fills. One rejected fill should raise an alert, because it means that the solver has a bug.

**Follow-ups:**

1. **How do you stop workers from exploring the same state?** Cuts make separate ranges, so live tasks never overlap. A lease token makes a repeated run harmless. A local cache handles equal remainders. Deep dive 2 has the proof.
2. **Which slot comes next?** The slot with the fewest candidates comes next, because it creates the fewest branches and exposes contradictions early.
3. **How do you balance the load?** Workers give away their shallowest untried range when the queue is short. Nobody has to guess the size of a task.
4. **How do you find dead ends early?** Forward checking rejects a word as soon as a crossing slot has no candidate.
5. **How does everyone stop?** The status changes once, the generation goes up, a message goes out, and the next checkpoint is the backup.
6. **What happens in a crash?** A task continues from its last saved stack. Coordinators hold no state, so any replica can take over.
7. **How do you know that no fill exists?** The count of open tasks reaches zero, and cuts and closes are transactional.
8. **Why DFS and not BFS?** We need any fill and not the shortest path. DFS stores one path, while BFS stores a whole level.
9. **Is annealing complete?** No. It can find a fill, but it cannot prove that none exists.
10. **What changes with 10 times more workers?** At 10,000 cores, 10-second slices give 1,000 commits/s. I would use 30-second slices with longer leases, which gives about 333. A puzzle's counter row could become busy, so I would split it into several rows. Two closing transactions cannot see each other's uncommitted changes, so the coordinator sums the rows in one new snapshot after each commit that closes a task. A periodic sweeper repeats the check in case the coordinator dies first. Zero is final, because no open task is left to create more.

**What a strong answer shows at each level:** The report gives no level or rubric, so this table is a coaching estimate.

| Level | Signal |
|---|---|
| Mid | Shows the 10^300 estimate, moves quickly to workers and a queue, and explains DFS, dead ends and early stop. |
| Senior | Keeps nodes out of the queue, sizes the tasks, fences stale workers, and closes parent tasks so that `unsolvable` is correct. |
| Staff | Separates the exponential gain from the linear gain, states the rule behind the proof, asks which duplicate semantics matter, and treats a false `unsolvable` as the main risk. |

**Common mistakes:**

- Do not spend 30 minutes on tries, bitsets or a perfect solver.
- Do not present a generic web service template. The design must follow the search loop.
- Do not put one message in the queue for every word that you try.
- Do not treat an empty queue as proof that no fill exists.
- Do not claim that more machines alone can beat 10^300.
