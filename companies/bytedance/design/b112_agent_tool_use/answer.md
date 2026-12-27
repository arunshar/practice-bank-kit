# b112: Answer

**Short version:** The model proposes, and ordinary code decides and executes. A durable event log holds the true state of each task, and the context window is a small view that is rebuilt at every step. A retriever shows about 8 of 500 tools per step. Every call passes checks on schema, argument origin and policy before it runs. The final task outcome decides launches, and trajectory and tool-call scores explain the result.

**Two-minute sketch:** Say this aloud before you draw. The planner reads a compact state and proposes calls. The tool selector chooses the tools that the planner can see. The executor checks and runs each call. The state updater stores the result and shortens it for the next step. The terminator decides whether to continue, finish, ask the user or hand over to a person.

**Clarify:**

I would ask these questions first, and I would state a default for each one.

1. What do the tools do, and can they change data? I assume a mix of reads, reversible writes and irreversible writes.
2. Who is waiting? I assume a user who sees progress, with a typical task of about 20 seconds.
3. What is the worst error? I assume that a wrong or repeated write is much worse than a failed task.
4. Who owns the tools? I assume that many teams own them, so their quality and descriptions vary.
5. Can we read the final state of the outside systems? This matters because outcome evaluation depends on it.
6. Can we fine-tune the model, and can we use task logs for it? I assume yes, for tenants that agree.

**Problems that production adds:**

- Errors multiply over steps. If each of 12 calls succeeds 95% of the time, all 12 succeed only 54% of the time (0.95^12). At 99% per call, the figure is 89%.
- The context grows with every result, and model quality can fall when the context is long and full of old data.
- Tools fail, change their schemas and return text that nobody controls.
- A tool can act on the real world, so a retry can do harm.
- The same task can take a different path each time, which makes testing hard.

**Framing:**

- **Decision:** This is a sequential decision problem. At each step the system sees the state and picks an action. The actions are to call one or more tools with arguments, ask the user, answer, or hand over.
- **Goal:** Maximize task success, subject to hard limits on harm, cost and time. I treat safety as a constraint that code enforces, because a weighted penalty can be traded away.
- **Learned parts:** Four parts can learn: the tool retriever, the planner, the success estimator and the summarizer. The schema check, permissions, budgets and retries stay as plain code.

**Scale:**

The source gives only "hundreds of tools". The other inputs are my assumptions.

| Quantity | Arithmetic | Result |
|---|---|---|
| Tasks | 1M / 86,400 s, then x 3 | 12 per second, 35 at peak |
| Model calls | 8 x task rate | 93 per second, 278 at peak |
| Tool calls | 12 x task rate | 139 per second, 417 at peak |
| Active tasks at peak | 35 x 30 s, including slow tasks | about 1,050 |
| Full catalog in the prompt | 500 x 300 tokens | 150,000 tokens per step |
| Menu of 8 tools | 8 x 300 tokens | 2,400 tokens per step |
| Average prompt | 3,000 rules + 2,400 menu + 600 state + 4,000 recent steps | 10,000 tokens |
| Input tokens | 10,000 x 278 | 2.8M per second at peak |
| Output tokens | 250 x 278 | 69,500 per second at peak |
| Audit log | 12M calls x 4 KB | 48 GB per day, 4.3 TB for 90 days |

- **Catalog lesson:** With the full catalog, an average prompt would be about 157,600 tokens. That is almost 16 times larger than the 10,000-token prompt.
- **Serving lesson:** Suppose that one GPU handles 10,000 prompt tokens or 2,000 output tokens per second. These are placeholder rates that a load test must replace. Without prefix caching, prompts need 278 GPUs and output needs 35. If 60% of prompt tokens hit the prefix cache, prompts need 111 GPUs. Prompt processing is the main cost, so prompt layout matters.
- **State lesson:** At 50 KB per active task, live state is only about 53 MB. The state store is easy to size, and its difficulty is correctness.

**API:**

```text
POST /v1/tasks
  {goal, user_token, tool_scopes, budget{steps, tokens, usd, seconds}, idempotency_key}
  -> {task_id}
GET  /v1/tasks/{id}/events          (a stream of plan, tool_started, tool_done, answer)
POST /v1/tasks/{id}/approvals       {call_id, args_hash, decision}
POST /v1/tasks/{id}/input           {answer to a question from the agent}
POST /v1/tasks/{id}/cancel

POST /v1/tools                      register a new immutable version of a tool
  {name, version, description, input_schema, output_schema, risk, idempotent,
   timeout_ms, cache_ttl_s, cache_scope, scopes, owner, examples, status_tool}

Internal:
SelectTools(task_state, k)          -> [{tool, version, score}]
Execute(task_id, epoch, call_id, tool, version, args)
  -> {status: OK | INVALID_ARGS | DENIED | TIMEOUT | UNKNOWN | BAD_OUTPUT,
      result | result_ref, error{field, reason, allowed_values, retryable}}
```

The approval holds a hash of the exact arguments. The agent cannot get approval for one refund and then send a different one.

**Data model:**

| Record | Main fields | Store |
|---|---|---|
| `task` | task_id, tenant, user, goal, status, epoch, budget_left, config_version | relational or key-value |
| `event` | task_id, seq, type, payload or reference, time | append-only log, key (task_id, seq) |
| `tool_call` | call_id, tool@version, args, args_hash, args_origin, idempotency_key, status, attempt | key-value, indexed by task |
| `task_state` | goal, constraints, facts with the source call, open items, plan | key-value, a snapshot built from the log |
| `artifact` | reference, type, size, checksum, trust label | object store |
| `tool` | name, version, schemas, risk, embedding, health | registry with a vector index |
| `memory` | tenant, user, text, source, confidence, expires_at, embedding | vector index with a permission filter |

The event log is the source of truth, and the snapshot can always be rebuilt from it. The `config_version` pins the prompt, the model, the retriever and the tool versions, so that one task does not change behavior in the middle.

**Architecture:**

```text
 user -> API gateway -> task queue -> agent worker (lease + epoch, no local state)
                                          |
      +-----------------------------------+--------------------------------+
      v                                                                    |
 context builder <- task state, memory search, recent steps                |
      v                                                                    |
 tool selector  -> top 8 of 500 tools (+ search_tools, ask_user, finish)   |
      v                                                                    |
 planner LLM    -> proposed calls, or a final answer                       |
      v                                                                    |
 guard          -> schema -> argument origin -> permission -> budget -> risk
      |                 | invalid: structured error goes to the planner    |
      |                 | risky: wait for a person's approval              |
      v                                                                    |
 executor       -> cache, deadline, retry, breaker, sandbox -> tools       |
      v                                                                    |
 state updater  -> validate, append event, store artifact, shorten result  |
      v                                                                    |
 terminator     -> finished / budget used / loop / hand over  -- else -----+

 event log -> traces -> evaluation, labels, retriever training, alerts
```

**Path of one step:**

1. A worker takes a lease on the task and gets an epoch number. The log rejects writes that carry an older epoch, so a slow old worker cannot change the task record. The idempotency key covers a tool call that the old worker already sent.
2. The context builder and the selector prepare the prompt.
3. The planner proposes calls as structured output that follows the tool schemas.
4. The guard checks each call. The executor writes an intent event before it sends anything.
5. The updater writes the result event and the new snapshot. Any worker can continue from there after a crash.

**Labels, features and models:**

| Part | Label | Features or input | Baseline | Better model |
|---|---|---|---|---|
| Tool selector | tools used in verified successful tasks, plus human labels | goal, current subgoal, last tool, tool text, examples, tool health | BM25 over tool descriptions, plus a static menu of 20 common tools | two-tower embedding model, then a small cross-encoder on the top 50 |
| Planner | verified trajectories and corrected steps | compact state, recent steps, menu | hosted LLM with a ReAct-style prompt, which alternates reasoning and calls | supervised fine-tuning, then preference or outcome-based RL in a simulator |
| Success estimator | verified outcome of finished tasks | steps used, error counts, retriever scores, judge score | fixed rules | calibrated gradient-boosted trees |
| Summarizer | facts that later steps needed | long tool result and the goal | field selection by code | small LLM tuned to keep the needed facts |

- **Label bias:** Logs show only the tools that the menu offered. A useful tool that was never shown looks like a bad tool. I would show one random eligible read tool in about 1% of steps, log its probability, and have people label a sample against the whole catalog.
- **Hard negatives:** The retriever trains with similar tools as negatives, such as `get_refund` against `create_refund`. Random negatives are too easy.
- **Leakage:** I split data by task template, tenant and time. Near copies of one task must not appear in both training and test data.
- **RL caution:** The reward comes from the checked final state, because a reward from an LLM judge can be gamed. Training runs only against simulated tools. Hard safety rules stay in the guard and are never left to the reward.

**Deep dives:**

**1. State and memory:**

| Kept in the context | Kept outside |
|---|---|
| goal and user constraints, always word for word | full event log and full tool outputs |
| current plan and open items | older steps in detail |
| confirmed facts with the ID of the source call | long-term user memories |
| last 3 or 4 steps, shortened | large files, reached through a reference |

- **Two parts:** The scratchpad is short and lives in the prompt. The long-term store has a vector index for memories, a key-value store for task state and an audit log.
- **No direct reads:** The planner never reads the long-term store directly. A retrieval layer filters by permission, ranks, shortens and then inserts a few items with their sources.
- **Large results:** A table with 5,000 rows becomes a reference, a schema, a row count and 5 sample rows. The agent can call `read_artifact(ref, filter)` for more.
- **Compaction:** When the prompt passes a set size, old steps become structured facts. The goal, limits, IDs and approvals are copied by code and never rewritten by a model. Free summaries lose exact IDs, and that loss leads to invented arguments.
- **Memory write:** A write happens when the user states a lasting preference, when a tool confirms a reusable fact, or when a task ends with a checked lesson. Raw tool text never becomes a memory without a check.
- **Memory read:** A read happens at the start of a task, when the subgoal changes, after a failure, and when a required argument is missing.
- **Stale facts:** Each fact has a time. The system reads important facts again just before a write.

**2. Hundreds of tools:**

| Option | Strength | Weakness | Use |
|---|---|---|---|
| Retrieval over tools | simple, new tools work at once | misses tools with poor descriptions | main path |
| Menu in levels | clear, easy to control | extra model step, and a wrong branch hides the tool | category filter, or a fallback above a few hundred tools |
| Learned router | best use of logs | needs labels, weak on new tools | reranker, after there is enough data |

- **Pipeline:** The selector first filters by permission, tenant and health. It then takes the top 50 from BM25 and embeddings together, reranks them, and keeps 8.
- **Query:** The query is the current subgoal plus the last result type. The original goal alone would return the same tools at every step.
- **Recall matters most:** A hidden tool cannot be called. If each of 7 tool steps finds the needed tool 98% of the time, all 7 succeed 87% of the time (0.98^7). At 99.5% per step, the figure is 97%.
- **Escape path:** The menu always includes `search_tools(query)`, so the planner can recover from a bad menu. The rate of this call is also a live signal of weak retrieval.
- **Prefix cache:** A new menu at every step changes the prompt and breaks cached prefixes. I put the fixed rules first and the menu late, and I keep the menu unchanged while the subgoal is unchanged.
- **Descriptions:** Tool text is part of the system's quality. Registration requires example queries, a list of similar tools and a passing retrieval test.

**3. Evaluation:**

I use the final outcome as the main unit, because users pay for a finished task and several paths can be correct. An outcome alone does not show what broke, and it can hide a harmful step. The other two units cover those gaps.

| Layer | What it scores | When it runs |
|---|---|---|
| Regression tests per step | tool choice, argument match, recall at 8, error recovery | every change, minutes |
| Trajectory benchmark | final state in a sandbox, rule violations, steps, cost | every release |
| Human checks | flagged trajectories and a random sample | daily |
| Online A/B test | verified success, user corrections, handovers, harm | before full launch |

- **Outcome check:** Each benchmark task has a starting state, a goal and a checker that reads the final state of the simulated systems. For the refund example, the checker counts refunds and compares the amount. It does not compare the path with a reference path.
- **Hard fails:** Some events fail a trajectory even when the outcome is right. Examples are a write without approval and data sent to the wrong user.
- **Repeat runs:** I run each task 5 times. If a task succeeds 80% of the time and runs are independent, all 5 succeed only 33% of the time (0.8^5). I report both average success and all-5 success.
- **Error bars:** With 500 tasks and 70% success, the 95% interval is about plus or minus 4 points. Two versions run on the same tasks, and I compare them in pairs.
- **Judge model:** An LLM judge scores only what code cannot check, such as tone. I measure its agreement with people on a fixed set, and I repeat that when the judge changes.
- **Finding the broken step:** I replay the recorded trajectory up to step t, replace one decision and continue in the simulator. If success rises, step t was a cause. This is expensive, so it runs on a sample.
- **Online size:** Detecting a move from 70% to 72% needs about 16 x 0.7 x 0.3 / 0.02^2 = 8,400 tasks per arm. Detecting harm that doubles from 1 in 10,000 to 2 in 10,000 needs about 16 x 0.00015 / 0.0001^2 = 240,000 per arm, where 0.00015 is the average rate. I randomize by user, so a real test needs more tasks than this simple formula gives.

**4. Failure modes:**

| Failure | Detection | Recovery | Last resort |
|---|---|---|---|
| Malformed output | output schema, size limit, type check | safe parse, one retry for reads, then another tool | tell the planner that the data is missing |
| Timeout on a read | deadline per tool | retry once with a random delay, then a second source | open the circuit breaker and hide the tool |
| Timeout on a write | deadline, status becomes `UNKNOWN` | query by idempotency key, then retry with the same key | stop writes and hand over to a person |
| Endless loop | same call hash, repeated cycle, no new facts | tell the planner what repeats, then force a new plan | stop at the budget with a partial answer |
| Invented argument | schema check, then origin check | structured error with the field and the reason | ask the user |
| Instructions inside tool text | trust label, policy check outside the model | treat the text as data, block the new action | stop and alert |

- **Invented arguments:** A schema catches a wrong type or a missing field. It cannot catch `p_301` when the true ID is `p_310`, because both have a valid format. For IDs, amounts and addresses, the guard requires that the value appears in a user message, in an earlier result, or in a stated calculation on those values. The error names the field and lists known values, so the planner can fix it.
- **Limit of that check:** The origin check proves that a value was seen. It does not prove that it is the right one. For risky writes, the system reads the target again and shows it to the user.
- **Loops:** I hash the tool and its normalized arguments. Three equal calls with equal results trigger a warning, and so does a cycle such as A, B, A, B. A counter of steps without a new fact catches loops with small wording changes. Tools that are meant for polling have their own wait rule, so they do not trigger a false alarm.
- **Writes:** The key is built from the task, the step and the call, such as `t77-s4-c1`, and it is stored before dispatch. If a tool supports neither a key nor a status query, the platform never retries it automatically. If a tool has only a status query, "not found" can mean that the first request is still running, so the platform waits and asks again before it hands over.
- **Same write proposed twice:** The key contains the step, so it does not stop a planner that proposes the same refund again at a later step. The guard therefore also compares the tool, the target object and the argument hash with earlier writes in the task. If a match is `OK` or `UNKNOWN`, the guard returns that result and sends nothing.
- **Retry budget:** Only one layer retries. Retries in the client, executor and planner together would multiply the load on a failing tool.

**5. Latency against quality:**

Assume that a model call takes 1.5 s, an average tool takes 0.8 s, and the slowest call in a parallel group takes 1.0 s.

- **One call per turn:** The task has 12 tool calls and one final reply. The time is 13 x 1.5 + 12 x 0.8 = 29.1 s.
- **Grouped parallel calls:** The task has 8 model calls and 7 groups. The time is 8 x 1.5 + 7 x 1.0 = 19.0 s.
- **Where the gain comes from:** Fewer model turns save 7.5 s, and overlapping tool time saves 2.6 s. Good planning into groups matters more than the thread pool.
- **Parallel rule:** Calls run together only when they are reads, or writes to different objects, and no call needs the result of another. Writes to the same object stay in order.
- **Quality cost of parallel calls:** The planner commits to a whole group before it sees the first result. For uncertain or risky steps I use one call at a time.
- **Speculation:** The system guesses the next read and runs it while the model is still writing. With a 60% hit rate, the saving is up to 0.6 x 0.8 x 7 = 3.4 s per task. This is an upper bound, because a parallel group still waits for its slowest call. The cost is 0.4 x 7 = 2.8 wasted calls, which is 23% more tool traffic. I use it only for cheap reads with no side effects, and I stop it when tools are under load.
- **Caching:** The key holds the tool version, the normalized arguments, and the user or tenant scope. The owner sets the lifetime. Stable data such as a policy page can last for hours, while an account balance is not cached. A write clears the related entries. Errors and `UNKNOWN` results are never cached as answers.
- **Smaller model:** A small model can handle easy steps, such as filling arguments. The success estimator sends the hard steps to the large model.

**Offline and online metrics:**

- **Offline:** I track task success, all-5 success, recall at 8, argument accuracy, recovery rate after an injected fault, rule violations, cost per success and p95 steps.
- **Online primary:** The main metric is verified task success. When no system check exists, I use a delayed signal, such as whether the user reopens the issue within 7 days.
- **Online guardrails:** These are wrong writes, handover rate, p95 time, cost per successful task and tool error rate.
- **A metric trap:** Fewer handovers can look like progress while the agent finishes more tasks wrongly. I always read handover rate next to verified success.

**Serving and rollout:**

1. **Offline gate:** A new version must pass the step tests and the benchmark with no new hard fail.
2. **Shadow:** The new version plans on live tasks, but its writes are blocked. Its reads go through recorded results where possible.
3. **Canary:** It serves 1% of tasks, with extra approval on writes. It then grows to 10%, 50% and 100%.
4. **Rollback:** The config version switches back at once for new tasks. Running tasks keep their pinned version unless that version is unsafe, and unsafe tasks pause.

Tool versions follow the same path, because a changed description can lower quality as much as a changed model.

**Feedback loops:**

- Verified tasks become training data after privacy filtering. Failed tasks and human corrections become new tests first, and then training examples.
- The retriever learns from its own menus, so popular tools become more popular. Random exposure and labels from the whole catalog reduce this effect.
- User ratings are sparse and biased toward unhappy users. I use them to find cases, and I do not use them as the only label.
- I keep a fixed test set that never enters training, and I add a new set each month.

**Safety:**

- The executor uses the user's own limited credential. The model never sees a secret.
- Text from tools is untrusted data. After the agent reads outside text, a call that sends data to a new destination needs approval. A prompt that says "ignore bad instructions" helps, but it is not a security boundary.
- Irreversible writes need approval that shows the real target and amount. Too many approvals train people to click yes, so low-risk writes use limits and undo.
- Code tools run in a sandbox with no network by default.
- Logs remove personal data, keep tenants apart and follow deletion requests.

**Trade-offs:**

| Choice | Alternative | Reason, and when I would change it |
|---|---|---|
| Agent loop with code guards | fixed workflow graph | The tasks vary. For a frequent, stable task I would use a fixed workflow, because it is cheaper and easier to test. |
| One planner | several agents | One state is easier to keep correct. I would add sub-agents for separate reads that would fill the context. |
| 8 tools per step | 20 or more | It saves tokens and confusion. I would raise it if recall at 8 is weak. |
| Event log and snapshots | state in worker memory | It allows crash recovery and replay. It costs a few milliseconds per step. |
| Structured facts | free text summary | It keeps exact IDs. It needs a schema for facts. |
| Strict origin check | trust the model | It blocks some valid derived values. I would add allowed calculations over time. |
| Prompt first, tune later | fine-tune now | There are no good labels at the start. I would tune when failures repeat and labels exist. |

**Failure modes and monitoring:**

- **Per step:** I track invalid call rate, origin rejections, `search_tools` rate, tool errors by version, and tokens by prompt section.
- **Per task:** I track verified success, steps, cost, loop stops, budget stops and handovers. I split them by tenant, task type and config version.
- **Alerts for people at once:** These are any duplicate write, any write without approval, any cross-tenant read, and growth in the number of old `UNKNOWN` writes.
- **Drift:** I watch the mix of goals, retriever scores and the output schemas of tools. A daily run of the fixed benchmark separates a model change from a traffic change.
- **Model service down:** Tasks pause at their last event and resume later. A fallback model runs only after it passes the same tests, and it starts with reads only.
- **Selector down:** The system uses the static menu of common tools, filtered by permission.
- **Log store down:** The system stops new writes to tools. Without a stored intent, a crash could lead to a repeated action.
- **Traces:** One trace covers the task, with a span for each model call, retrieval, check and tool call. The trace has the cost of each span.

**Follow-ups:**

1. **What stays in the context?** The goal, limits, plan, confirmed facts and last few steps stay. Everything else is outside and comes back through retrieval or a reference.
2. **What triggers a memory write or read?** Lasting preferences, confirmed facts and checked lessons trigger a write. Task start, a new subgoal, a failure and a missing argument trigger a read.
3. **Which unit do you score?** The outcome decides the launch, the trajectory finds rule violations and waste, and the tool call gives a fast test and points to the cause.
4. **Retrieval, menu or router?** I start with retrieval plus a category filter. I add a learned reranker when verified logs exist. `search_tools` covers the misses.
5. **Malformed output?** I validate against the output schema, retry a read once, and then report missing data. The system never lets the model guess the missing field.
6. **Timeout on a write?** The outcome is unknown, so I query by idempotency key before any retry. A read can simply be retried within its budget.
7. **Endless loop?** I use hard budgets, repeated-call hashes and a no-progress counter. The agent gets one chance to change its plan, and then the task stops or goes to a person.
8. **Invented argument that fits the schema?** The origin check rejects a value that no user message or tool result contains. The planner gets a structured error, and it asks the user if it still lacks the value.
9. **Parallel or serial?** Independent reads run together. Dependent calls and writes to one object stay in order.
10. **When to speculate?** I speculate when the hit rate is high, the tool is a cheap read and the tool has spare capacity.
11. **What to cache?** I cache stable reads by version, arguments and permission scope. A write clears them, and live values are read again.
12. **What is still open?** I would name four problems and give today's limit for each.
    - **Credit assignment:** It is hard to know which of 12 steps caused a failure. Step replay on a sample gives a partial answer.
    - **Long contexts:** Quality can drop well before the context limit. Compact state helps, but it can remove a fact that matters later.
    - **Changing tools:** An agent tuned on one tool version can fail on the next. Pinned versions and tests per tool reduce the risk.
    - **Simulator gap:** A simulated tool is cleaner than the real one. Fault injection and shadow runs narrow the gap, and they do not close it.

**Answer to the example case:** Step 1 gives the true payment ID, `p_310`. The guard rejects `p_301` at step 3, because no message or result contains it. A refund is an irreversible write, so the user confirms the amount and the order before step 4. The table in `question.md` leaves that approval out to stay short. Step 4 times out and becomes `UNKNOWN`, and step 5 finds refund `r_9` by its key. The checker then sees one refund of 4599 cents, and the reply repeats the 5-day estimate from the tool.

**Background reading:** The source suggests that you read about LangChain, designs in the style of AutoGPT, and trajectories in the style of ReAct. Use them to explain the loop, and then spend your time on the guard, the state and the evaluation.

**A 60-minute plan:**

| Minutes | Topic |
|---|---|
| 0 to 8 | questions, problem list, target metric |
| 8 to 13 | scale and the catalog arithmetic |
| 13 to 25 | two-minute sketch, diagram, path of one step |
| 25 to 35 | state and tool selection |
| 35 to 45 | evaluation |
| 45 to 54 | failures, then latency |
| 54 to 60 | open problems and questions |

**What a strong answer shows at each level:**

The report is for a senior research scientist intern. The process guide of this bank gives only a rough level map, so treat the other rows as coaching advice.

- **Intern, the reported level:** The candidate explains the loop clearly and covers all five areas. The candidate gives one detection and one recovery for each failure, separates outcome from trajectory scores, and names at least two open problems with an experiment for one of them.
- **1-1 and 1-2 (new grad):** The candidate builds a correct loop with schema checks, step limits, timeouts and top K tool retrieval.
- **2-1 and 2-2:** The candidate also shows the token arithmetic, treats write timeouts as unknown outcomes, and keeps durable state outside the worker. The candidate knows that a schema check misses invented IDs that look valid.
- **3-1 and 3-2 (senior):** The candidate also links recall per step to task success, handles menu bias in the labels, puts error bars on the benchmark, and explains how a changing menu breaks the prefix cache. The candidate places safety in code outside the model.
- **4-1 and above:** The candidate also plans tool ownership, versioning, rollout and cost across many teams. The candidate says which tasks should not use an agent at all.

**Common mistakes:**

- The candidate lists frameworks and never explains who validates a call.
- The candidate says "retry on timeout" for a tool that moves money.
- The candidate scores the path against one reference path, which punishes other correct paths.
- The candidate relies on an LLM judge and never compares it with people.
- The candidate promises that a prompt will stop injected instructions.
