# m103 answer: LLM agent system for ticket triage or code review

**Short version:** Put one ReAct loop inside a deterministic workflow. Plain code groups alerts, finds the owner, enforces budgets and runs every write. The LLM only investigates and writes a proposal that cites evidence. A validator checks each citation, and a human approves each production change. This costs about $0.08 per investigated ticket under the stated prices.

**Plan for 45 minutes:** Spend 5 minutes on scope and agent shape, 5 on arithmetic, 5 on the API and data, 10 on the main diagram, 15 on deep dives, and 5 on evaluation and failures.

**One-page template:** Tools, memory, planning loop, validators, cost and guardrails. Write these six words in a corner of the board and cover each one.

---

**Clarify:**

I would ask these questions first, and I would state a default for each one.

| Question | Default |
|---|---|
| Which task do we automate? | Ticket triage for on-call engineers |
| Do you prefer one loop or several agents? | One ReAct loop, with a pipeline as the alternative |
| May the agent change production? | It proposes, and a human approves |
| How fast must it answer? | A proposal within 2 minutes at p95 |
| What is the goal? | Less time to mitigate an incident, without wrong actions |
| What data exists? | One year of resolved tickets, runbooks, metrics, logs and deploy history |

**Functional scope:** The system ingests an alert, groups duplicates, assigns severity and owner, investigates, and posts a proposal with evidence. It can run an approved action. It records what the engineer did next.

**Out of scope:** The system does not replace paging. The normal page goes out at once, so a broken agent never delays an engineer.

---

**Scale:**

**Tickets:** 100,000 alert events per day become 20,000 tickets after grouping. Assume that known runbooks or an open duplicate settle 40% of them without an agent. The agent then handles 12,000 tickets per day.

**Rate:** 12,000 / 86,400 s = 0.14 runs per second on average. The peak at 10 times is 1.4 runs per second.

**Concurrency:** A typical run has 6 model steps. Each step takes about 5 s for the model and 2 s for tools, so a run takes about 42 s. At peak, 1.4 x 42 = about 59 runs are active. This is a small service, and the model quota is the real limit.

**Tokens for one run:** The system prompt and tool descriptions take 5,000 tokens, and the ticket takes 1,000. Each step adds 300 output tokens and 1,200 tokens of tool result, which is 1,500 tokens of history. The final proposal adds 500 output tokens.

```text
input  = 6 steps x 6,000  +  1,500 x (0+1+2+3+4+5)
       = 36,000 + 22,500  = 58,500 tokens
output = 6 x 300 + 500    =  2,300 tokens
```

History is sent again at every step, so input cost grows with the square of the step count. This fact drives the step cap and the use of prompt caching.

**Cost for one run:** The formula is input tokens x input rate + output tokens x output rate.

| Case | Arithmetic | Cost |
|---|---|---|
| No caching | 58,500 x $3/M + 2,300 x $15/M | $0.176 + $0.035 = $0.21 |
| With prompt caching | 8,500 new x $3/M + 50,000 cached x $0.30/M + 2,300 x $15/M | $0.026 + $0.015 + $0.035 = $0.075 |
| Long run of 12 steps, cached | 17,500 new, 153,500 cached, 4,100 output | $0.16 |

The new tokens are the 1,000 ticket tokens plus 5 x 1,500 tokens of history. The arithmetic ignores any extra price for cache writes.

**Small model calls:** The severity classifier uses 1,500 input and 100 output tokens, which costs $0.0005. The evidence check uses 4,000 and 300 tokens, which costs $0.0014.

**Daily cost:** 12,000 x ($0.075 + $0.0014 + $0.0005) = about $923 per day. Without caching it would be about $2,540. I set a hard cap of $0.25 per ticket, which is above the cached 12-step run.

**Model throughput:** Input averages 12,000 x 58,500 / 86,400 = 8,100 tokens per second, and about 81,000 at peak. Only about 15% of those tokens miss the cache. Output peaks at about 3,200 tokens per second. I reserve quota for the peak and queue low-severity tickets first.

**Storage:** A trace is about 50 KB, so 12,000 runs make 0.6 GB per day. Raw tool results of about 1 MB per run make 12 GB per day, and 30 days of them take 360 GB. One million past tickets with 768-dimension float vectors need 1M x 768 x 4 bytes = 3 GB.

---

**API:**

```text
POST /v1/tickets
  {source, alert_id, service, title, body, started_at}
  header Idempotency-Key: source + alert_id
  -> 202 {ticket_id, run_id}

GET  /v1/runs/{run_id}
  -> {status, severity, owner, proposal, evidence[], cost_usd, steps_used}

POST /v1/actions/{action_id}/decision
  {decision: approve | reject, action_hash, reason}
  -> 200 {status}

POST /v1/runs/{run_id}/feedback
  {cause_correct, action_used, edited_text}

POST /v1/runs/{run_id}/cancel
```

The approval carries a hash of the exact action and its arguments. If the agent changes any argument later, the old approval no longer matches.

**Proposal schema:** The model must fill this structure, and code rejects anything else.

```text
{severity, owner_team, cause, confidence: low|medium|high,
 evidence: [{evidence_id, quoted_value}],
 action: {tool, args} | null,
 open_questions: [text]}
```

The value `action = null` is a valid result. An agent that can say "I do not know" is safer than one that must always act.

---

**Data model:**

| Store | Key | Main fields | Notes |
|---|---|---|---|
| tickets (SQL) | ticket_id | fingerprint, service, severity, owner, status | unique on (source, alert_id) |
| runs (SQL) | run_id | ticket_id, state, step, spent_usd, prompt_version, model_version | versions make a run reproducible |
| steps (append-only log) | (run_id, step_no) | tool, args, result_ref, tokens, latency | the source for resume and replay |
| evidence (object store) | evidence_id | raw tool output, query, time range, access label | the model sees a short extract |
| actions (SQL) | action_id | idempotency_key, args_hash, state, approver | unique on idempotency_key |
| tools (SQL) | (tool, version) | schema, owner, risk class, limits | the tool registry |
| memory (vector index) | memory_id | embedding, service, text, source ticket, verified, expires_at | long-term memory |
| feedback (SQL) | run_id | labels from the engineer | joined to later outcomes |

A run moves through `queued, running, waiting_approval, acting, done, escalated, failed`. The state lives in the database, so a worker crash loses at most one step.

---

**Architecture:**

```text
 alerts / tickets
       |
       v
 [Ingest + dedupe] ---> normal page to on-call (never blocked)
       |
       v
 [Rules: owner, known runbook, open duplicate] --match--> [link or runbook]
       | no match
       v
 [Small classifier: severity] --> [Priority queue]
                                      |
                                      v
 +---------------- Durable orchestrator (plain code) ----------------+
 |  load state -> build context -> LLM step -> tool call -> save     |
 |      ^                                            |               |
 |      +---- until proposal, step cap or budget ----+               |
 +----|------------------|--------------------|----------------------+
      v                  v                    v
 [LLM gateway]     [Tool gateway]        [Memory service]
  quota, cache,     auth, schema,         scratchpad +
  fallback          limits, audit         vector index
                         |
        metrics, logs, deploys, code, runbooks (read only)

 proposal -> [Validators] -> [Human approval] -> [Action executor]
                  |                                     |
               reject once,                     verify effect,
               then escalate                    undo if needed

 every step -> [Traces] -> [Eval sets, dashboards, feedback labels]
```

**LLM or plain code:** Each model call needs a reason. The table is the answer to that follow-up.

| Step | Choice | Reason |
|---|---|---|
| Group duplicate alerts | Code | A fingerprint of service, alert name and time window is exact and free |
| Find the owner | Code | The service catalog already knows the owner |
| Assign severity | Rules, then a small model | Rules cover clear cases, and free text needs a classifier |
| Choose the next query | LLM | The next step depends on what the last result showed |
| Run the query | Code | A tool must be exact and auditable |
| Explain the cause | LLM | It joins logs, diffs and text from many formats |
| Check schema, limits and citations | Code | The check must give the same answer each time |
| Check that evidence supports the claim | Small model | The comparison needs language understanding |
| Execute and verify the action | Code | A write must be predictable |

---

**Deep dives:**

**1. Agent shape:**

I start with one ReAct loop because an investigation has no fixed path. The agent may look at a deploy, find nothing, and then turn to the database. A single loop keeps all evidence in one context and gives one trace to debug.

The pipeline alternative has a triage agent, an investigation agent and a resolution agent. The table compares them with the same task and prices.

| Point | One ReAct loop | Three-stage pipeline |
|---|---|---|
| Input tokens | 58,500 | 39,000 |
| Output tokens | 2,300 | 3,600 |
| Cost without cache | $0.21 | $0.17 |
| Cost with cache | $0.075 | $0.096 |
| Context | everything is visible | details can be lost at each handoff |
| Permissions | one tool set per run | each stage gets only its tools |
| Testing | whole run | each stage alone |
| Wrong early guess | can turn back | needs an edge back to an earlier stage |

The pipeline row assumes 3,000 prompt tokens per agent, 1 triage step, 4 investigation steps, 1 resolution step, and two handoffs of 800 tokens. The resolution stage also reads 2,000 tokens of evidence. Its narrow prompts reduce input, but its extra summaries raise the more expensive output.

I would switch to several agents in three cases. The first is when subtasks are independent and can run in parallel. The second is when stages need different permissions. The third is when the tool list grows so long that tool choice gets worse in the evaluation. If the interviewer prefers the pipeline, the orchestrator, the tool gateway and the validators stay the same.

**2. Tools:**

- **Registration:** A team registers a tool with a name, version, input schema, output schema, owner and risk class. The registry runs contract tests before the tool goes live.
- **Description:** The text says when to use the tool, when to avoid it, the units and one example. I test descriptions in the golden set, because a small wording change can alter tool choice.
- **Selection:** The run loads about 10 tools for the service type. All of them sit in the fixed prompt prefix, so the cache still works.
- **Authorization:** The agent has its own identity and a short-lived token for each run. Its access is the intersection of the agent role and the ticket team's rights. The model never sees a credential.
- **Rate limits:** Limits apply per run, per tool and per backend. An outage must not make the agent overload the logging system that engineers need.
- **Results:** The tool returns a short extract and an evidence id. Long logs stay in the object store, and the agent can ask for one more slice.
- **Errors:** The tool returns a type such as `retryable`, `bad_arguments` or `not_permitted`. The orchestrator handles the first type, and the model can repair the second.

**3. Planning loop, retries and caps:**

```text
while state == running:
    if steps >= 12 or spent + reserve > 0.25 or time > 120 s:
        finish(partial_report); escalate; break
    ctx  = prefix + ticket + scratchpad
    out  = llm(ctx)                      # thought + one tool call, or a proposal
    save(out)
    if out is proposal: validate; break
    if same (tool, args) was already called:
        res = stored result + note       # no second tool call
    else:
        res = tool_gateway(out.call)     # retry transient errors up to 3 times
    save(res); update scratchpad
```

- **Reserve:** I estimate the cost of the next call and hold it back before the call. The run can then always afford a final report.
- **Retries:** Only code retries transient errors, with exponential backoff and jitter. The model does not spend tokens on a timeout.
- **Loop detection:** A repeated call returns the stored result. After 3 steps without new evidence, the run ends with a partial report.
- **Validator failure:** The model gets the error once and may repair the proposal. A second failure goes to a human.
- **Durability:** The step is saved before the next one starts. After a crash, a new worker takes the lease and continues from the log.

**4. Memory:**

| Layer | Content | Lifetime | Eviction |
|---|---|---|---|
| Scratchpad | ticket, open hypotheses, evidence ids, steps so far | one run | old tool text is replaced by a summary with its evidence id |
| Long-term vector store | verified past incidents and runbook sections | months | expiry date, deleted source, or low use |
| Structured facts | owner, dependencies, deploys | live system | never copied into the vector store |

Old tool text is compacted once, at about 30,000 tokens. A normal run never reaches that size, because the last call of a 12-step run reads about 22,500 tokens. The rule protects runs with unusually long tool results. Editing the history at every step would break the cached prefix and raise the cost.

Retrieval uses keyword search and vector search together, because error codes match exactly and descriptions do not. A filter on service and access label runs before ranking. The top 20 results go to a reranker, and the best 3 enter the context.

Only incidents that an engineer confirmed enter long-term memory. An unverified guess would come back later as evidence, and the same error would then reinforce itself. When a runbook changes, its old entries are removed at once.

**5. Validation and human approval:**

The checks run from cheap to expensive.

1. **Schema:** The proposal parses, the owner exists and the tool is registered.
2. **Citations:** Every evidence id belongs to this run, and the quoted value appears in the stored output.
3. **Policy:** The action is allowed for this service, and its arguments are inside limits.
4. **Support:** A small model judges whether the evidence supports the stated cause.
5. **Human:** An engineer sees the cause, the evidence, the exact action and the expected effect.

Risk classes decide who approves. Read tools need no approval. Low-risk writes, such as adding a label, run with an audit entry. A rollback or a restart needs one engineer, and a data deletion is never offered as a tool.

An action type may earn automatic execution later. It needs a long record of approvals without edits and a tested undo. Zero errors in 300 approved actions still allow a true error rate of about 1% at 95% confidence (3 / 300), so I would say that number aloud.

**6. Idempotent actions:**

The key is a hash of the ticket id, tool, target, arguments and approval id. The executor writes the intent row first, then calls the backend with the key, then records the result.

A timeout leaves the result unknown. The executor reads the real state before it tries again, for example by asking which deploy is live. If the backend supports neither keys nor a state read, the action goes to a human. The target state is written as "set version to 4710", because repeating it is safe. "Go back one version" is not safe to repeat.

**7. Hallucination detection:**

A confident tone is not evidence. I look for claims without a citation, quotes that do not match the stored output, names that do not exist in the catalog, and causes that happened after the symptom. Code catches all four. The support judge covers the remaining cases, and I measure the judge against human labels before I trust it.

---

**ML framing and evaluation:**

**Framing:** Triage is a classification task, and owner search is mostly a lookup. Investigation is a sequence of decisions under a budget. The final proposal is grounded text generation with a constrained structure.

**Labels:** Past tickets give the final owner, final severity, the action that was run and the written cause. These labels are noisy, because some tickets were closed without a real cause. Two engineers relabel a golden set of 500 tickets, and a third settles disagreements.

**Features:** The classifier uses alert text, service tier, error rate change, recent deploy count, dependency health and past severity for the same alert. Every feature is computed as of the alert time. Using the final ticket text would leak the answer.

**Baselines:** The first baseline is rules plus the most similar past ticket. The second is one LLM call with fixed context and no loop. The agent must beat both, since otherwise the loop only adds cost.

**Model choice:** A strong hosted model runs the loop, and small models run the classifier and the judge. I start with prompting and retrieval. Fine-tuning comes later, when a few thousand accepted traces exist and the errors are about style or tool choice.

**Offline metrics:**

| Part | Metric |
|---|---|
| Severity | recall on high severity, macro F1 |
| Owner | top-1 accuracy |
| Investigation | cause correct, evidence recall, steps used |
| Proposal | unsupported claim rate, correct abstention rate |
| Action | precision, and count of unsafe proposals |
| System | cost and latency per ticket at p50 and p95 |

**Golden set replay:** The replay serves stored tool results from the time of the incident, so the test is repeatable and cannot touch production. The new agent may ask for a query that was never stored. The harness then uses a snapshot, or marks the case as unscored. I report the unscored share, because hiding it would inflate the result.

**Sample size:** At 80% accuracy on 500 tickets, the 95% interval is about plus or minus 3.5 points. I compare versions on the same tickets with a paired test, and I run each ticket several times because the model is not deterministic.

**Online metrics:** The main metric is time to mitigation. Supporting metrics are proposal acceptance rate, edit rate, reassignment rate and cost per resolved ticket. Guardrails are harmful actions, wrong high-confidence causes and engineer overrides.

**Rollout:** The agent first runs in shadow mode, where nobody sees the output. It then posts suggestions to a few teams. An experiment randomizes by team or service, since engineers in one team share what they learn. Approved actions come last.

**Feedback loops:** Engineers may accept a proposal because it looks convincing. I keep a small holdout of tickets without proposals and audit a random sample of accepted ones. Acceptance alone never becomes a training label. The label also needs a good outcome, such as recovery without a reopened ticket.

---

**Safety:** Ticket text, logs and code are untrusted input. A log line can hold text that tells the agent to run a command. I mark tool output as data, but I do not rely on the prompt for protection. The real protection is that the model holds no credentials, the gateway checks every call, and a person approves writes. Secrets and personal data are removed before text reaches the model or a trace. Outbound tools can only reach an allowed list, which limits data leaks.

---

**What changes for code review:**

| Point | Ticket triage | Code review |
|---|---|---|
| Trigger | alert | pull request opened or updated |
| Shape | open-ended ReAct loop | mostly fixed pipeline with small retrieval steps |
| Context | metrics, logs, deploys | diff, callers, tests, style rules |
| Plain code | grouping, owner lookup | linters, type checks, tests, line mapping |
| Main risk | wrong action | too many false comments |
| Human control | approve the write | the author accepts or dismisses each comment |
| Main metric | time to mitigation | share of comments that lead to a fix |

**Flow:** Code splits the diff by file and gathers the definitions and callers of changed symbols. The LLM lists candidate problems. A second pass tries to disprove each candidate with the surrounding code. Code then checks that the line exists in the diff, removes duplicates of linter output, and posts at most 5 comments.

**Cost:** One review call has 4,000 cached and 8,000 new input tokens and 1,000 output tokens, which costs $0.040. Each of five checks on the small model uses 2,000 input and 240 output tokens, which costs $0.0008, so they cost $0.004 in total. That gives about $0.044 per pull request, or $1,320 per day for an assumed 30,000 pull requests.

**Details:** The key (repository, pull request, commit, comment fingerprint) prevents repeated comments after a retry or a new push. A very large diff gets a review of the riskiest files, and the summary says which files were skipped. The agent comments but never approves a merge. Code from the pull request runs only in a sandbox without secrets.

**Labels:** A fix in the commented lines after the comment is a weak positive label. A dismissed comment is a weak negative one. Changes that were later reverted show what the agent missed, so they measure recall.

---

**Trade-offs:**

| Choice | Gain | Price | When I would change it |
|---|---|---|---|
| One loop | full context, one trace | quadratic input growth | parallel subtasks or strict permission split |
| Human approval | wrong actions are stopped | slower mitigation | low-risk action with a proven record and undo |
| Append-only history | high cache hit rate | context grows | compact at 30,000 tokens |
| Large model in the loop | better tool choice | higher price | the small model matches it on the golden set |
| Verified memory only | less error reinforcement | slower growth | never for causes |
| Live data as evidence | current facts | load on backends | cached extracts during an outage |

**Consistency or availability:** Reads can be a little stale, and each result shows its timestamp. Actions need the opposite choice. If the action store is down, no write happens.

---

**Failure modes and monitoring:**

| Failure | Detection | Response |
|---|---|---|
| Model provider is down or slow | error rate and p95 latency | switch to a fallback model that passed the same golden set, else use rules only |
| Tool backend times out | typed error count | retry in code, open a circuit breaker, report the missing evidence |
| Agent repeats itself | same call hash, no new evidence | stop and send a partial report |
| Alert storm | queue age, tickets per fingerprint | group harder, investigate one parent ticket, serve high severity first |
| Worker crash | expired lease | resume from the step log |
| Action timed out | intent row without a result | read the real state before any retry |
| Quality drops after a prompt or model change | canary against the old version | roll back the version |
| Stale runbook in memory | age and source hash | drop the entry and reindex |
| Injected instruction | denied calls at the gateway | block, flag the run, alert security |

**Budget steps:** At 60% of the ticket budget, the agent stops optional searches. At 80%, it must write its report. If the daily budget runs low, low-severity tickets get the classifier and similar tickets only. High-severity tickets keep a reserved share.

**Observability:** One trace covers the whole run. Each span stores the prompt version, model version, tokens, cost, latency, tool arguments and evidence ids. Dashboards show steps per run, tool error rate, cache hit rate, validator rejections, unsupported claims and cost per ticket. Alerts fire on unsafe proposals and on a jump in cost. An engineer can replay any run from its stored steps.

**Kill switch:** One flag turns off all writes, and another turns off the agent. The normal page still works in both cases.

---

**Follow-ups:**

1. **One loop or a pipeline?** I use one loop because the path depends on the evidence. I change to a pipeline for parallel work, separate permissions or measured gains on the golden set.
2. **Which parts need an LLM?** The model picks the next query, explains the cause and judges support. Code does grouping, ownership, limits, citations and actions.
3. **How are tools managed?** A versioned registry holds the schema and risk class. The gateway checks identity, arguments and limits on every call.
4. **What is kept in memory?** The scratchpad holds one run and compacts at 30,000 tokens. The vector store holds verified incidents and runbooks with an expiry date.
5. **How does the orchestrator limit a run?** It allows 12 steps, $0.25 and 120 seconds. It reserves enough budget for a final report.
6. **How are outputs validated?** The order is schema, citations, policy, support judge and human approval. The golden set gates every release.
7. **What does it cost?** A typical cached ticket costs about $0.077 with the small checks. A pull request costs about $0.044.
8. **How are hallucinations found?** Code compares each quoted value with stored evidence. A judge handles the claims that code cannot check.
9. **How are retries made safe?** Each write has a stable key and an intent row. An unknown result leads to a state read before any retry.
10. **What is logged?** Every step stores its versions, inputs, outputs, tokens and cost, so a run can be replayed.

**If the interviewer pushes back on the shape:** Say what stays the same first, and then move. For example: "The tool gateway, validators and budget do not change. I would replace the pipeline with one loop, and I would lose stage-level permissions, so I would enforce them per tool." This shows that the design does not depend on one pattern.

**Reading that the source suggests:** ReAct, Reflexion, AutoGen and Anthropic's tool use patterns. ReAct explains the basic loop. Reflexion adds written self-feedback between attempts, and AutoGen shows conversation between several agents.

---

**What a strong answer shows at each level:**

The source does not state a level for this question. The table is our guide.

| Level | Signals |
|---|---|
| E4 | Builds a working loop with typed tools, a step cap, saved state and human approval. Gets the cost formula right. |
| E5 | Justifies each LLM call, defends both shapes with numbers, and designs idempotent writes. Has a golden set, simple baselines and a staged rollout. |
| E6 and above | Treats the tool gateway, evaluation and budgets as a shared platform for many agents. Covers injected instructions, automation bias, permission policy and the rule for granting more autonomy. |

**Common mistakes:** Candidates wrap every step in an LLM call, or add agents without a reason. Others skip evaluation, trust the prompt as a security control, or multiply input tokens by output tokens in the cost formula.
