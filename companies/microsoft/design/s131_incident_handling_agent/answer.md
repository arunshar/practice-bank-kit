# s131 answer: Incident-handling agent for different roles

**Short version:** Investigate each incident once, and store the result as facts with access labels. For each role, plain code first removes the facts that the role may not read. A model then writes that role's view from the remaining facts. Views are cached per role, so the model cost does not grow with the number of readers. The agent only proposes, and people approve production changes and public messages.

**Plan for 45 minutes:** Spend 5 minutes on scope, 5 on arithmetic, 5 on the API and data, 10 on the diagram, 15 on roles, scale and abuse, and 5 on evaluation and failures.

## **Clarify:**

| Question | Default if the interviewer has no preference |
|---|---|
| Which roles need content? | Engineer, commander, support agent, executive and customer |
| Do roles differ in access, in style, or in both? | In both, and access is the hard requirement |
| May the agent change production? | It proposes, and a person approves |
| May it write to customers? | It drafts, and a communications owner approves |
| What does abuse mean here? | Floods, role escalation, hidden instructions, misuse of actions and false reports |
| How fast must it answer? | A basic card in 10 seconds and a proposal in 2 minutes at p95 |

**In scope:** The system takes in alerts and reports, groups them, investigates, writes role views, answers questions and runs approved actions.

**Out of scope:** The pager and the monitoring tools already exist. The page goes out directly, so the agent can fail without delaying an engineer.

**ML framing:** The system holds three different tasks. Grouping and severity are classification tasks. Investigation is a sequence of tool calls under a budget. View writing is text generation that must stay within given facts.

## **Scale:**

**Alerts:** 1,000,000 / 86,400 is about 11.6 events per second. A storm at 50 times gives about 580 per second. A queue and a stateless grouping service handle this without a model.

**Investigations:** Suppose known runbooks and open duplicates settle 40% of the 20,000 incidents. The agent then investigates 12,000 per day.

```text
average rate   12,000 / 86,400          = 0.14 per second
peak rate      0.139 x 10               = 1.4 per second
active runs    1.39 x 42 s per run      = about 58
```

A run has 6 steps. Each step takes about 5 seconds for the model and 2 seconds for tools, which gives 42 seconds.

**Cost of one investigation:** Each call sends a fixed prefix of 5,000 tokens and 1,000 tokens of incident text. Each step adds 1,500 tokens of history.

```text
input    6 x 6,000 + 1,500 x (0+1+2+3+4+5)  = 58,500 tokens
output   6 x 300 + 500                      =  2,300 tokens
cached   8,500 x $3/M + 50,000 x $0.30/M + 2,300 x $15/M
         = $0.0255 + $0.0150 + $0.0345      = $0.075
```

**View writing:** One view uses 2,000 input and 400 output tokens on the small model, which costs $0.0010. The support check uses 2,500 and 100 tokens, which costs $0.00075. One checked view therefore costs $0.00175.

- A major incident lasts about 2 hours and refreshes every 15 minutes. That gives 9 versions x 5 roles = 45 views, for one language and one shared support view. Each extra language or account scope adds its own views.
- 200 major incidents need 200 x 45 = 9,000 views.
- The other 11,800 investigated incidents need only an engineer view at the start and at the end, which is 23,600 views.
- The total is 32,600 views per day.

**The key comparison:** Suppose 5,000 people read one major incident. Writing a view for each person needs 5,000 x 9 = 45,000 model calls and costs about $79. Writing a view for each role needs 45 calls and costs about $0.08. This factor of 1,000 is why views belong to roles.

**Daily model cost:**

| Work | Arithmetic | Cost per day |
|---|---|---|
| Investigations | 12,000 x $0.075 | $900 |
| Refresh runs for major incidents | 200 x 8 x $0.0705 | $113 |
| Views with checks | 32,600 x $0.00175 | $57 |
| Questions | 20,000 x $0.0705 | $1,410 |
| **Total** | | **about $2,480** |

A refresh or a question takes two large-model calls with 19,500 input and 800 output tokens in total. Without caching, that costs $0.0585 + $0.0120 = $0.0705. Questions are the largest cost, so they get the first quota and the first cache.

**Model throughput at peak:** Investigations need 1.39 x 58,500 = about 81,000 input tokens per second. Questions need 2.31 x 19,500 = about 45,000. I reserve quota for both and serve major incidents first.

**Reads:** If 20,000 people refresh a page every 10 seconds, the page gets 2,000 requests per second. The cache answers them, and no request reaches a model.

**Push messages:** 50,000 subscribers within 60 seconds need about 830 sends per second. The notification service does this work from a queue.

**Storage:** Raw tool results of 1 MB for each of 12,000 runs take 12 GB per day. Thirty days take 360 GB. Traces of 50 KB for 33,600 runs and questions take about 1.7 GB per day.

## **API:**

```text
POST /v1/reports                      {source, external_id, service, text, started_at}
     Idempotency-Key: source + external_id
     -> 202 {report_id, incident_id}

GET  /v1/incidents/{id}/view?as=support&lang=en
     -> {view_id, state_version, text, facts[], next_update_at}
     The server checks that the caller holds the role in "as".

POST /v1/incidents/{id}/questions     {text}
     -> {answer, fact_ids[], state_version}

POST /v1/incidents/{id}/subscriptions {channel, role}

POST /v1/facts/{fact_id}/release      {new_label, reason}      release owner only
POST /v1/views/{view_id}/publish      {content_hash}           communications owner only
POST /v1/actions/{action_id}/decision {approve | reject, args_hash, reason}
POST /v1/views/{view_id}/feedback     {useful, wrong_fact_id, comment}
```

- The caller cannot send a trusted role in the body. The `as` value only chooses among roles that the caller already holds.
- An approval holds a hash of the exact text or arguments. A later change makes the approval invalid.
- An incident that the caller may not know about returns the same "not found" answer as one that does not exist.

## **Data model:**

| Store | Key | Main fields |
|---|---|---|
| incident (SQL) | incident_id | fingerprint, service, severity, status, commander, state_version |
| report (SQL) | (source, external_id) | reporter, text, incident_id |
| fact (SQL, append-only) | (fact_id, version) | incident_id, type, typed value, status, label, scope, evidence_ids |
| evidence (object store) | evidence_id | raw tool output, query, time range, source label |
| role_policy (SQL, versioned) | (role, policy_version) | allowed labels, fact types, template, length, approval rule |
| view (SQL and cache) | view_id | incident_id, audience key, visible-fact hash, text, status |
| action (SQL) | action_id | args_hash, risk, requester, approver, state, idempotency key |
| audit (append-only) | event_id | actor, role, operation, fact ids, decision, time |

**Fact status:** A fact is `proposed`, `confirmed` or `withdrawn`. A cause from the agent starts as proposed, and an engineer confirms it.

**Fact label:** The labels are `public`, `internal`, `engineering` and `restricted`. A new fact takes the strictest label among its evidence. Only a person may lower a label. A model must not do it, because one mistake would publish the content.

**Fact scope:** A scope limits a fact to a region, a team or one customer account. Fact f5 in the example has the scope "Contoso".

**Audience key:** The key holds the role, the allowed scopes, the language and the policy version. Two readers of one incident share a cached view only when all four values match and the visible facts are the same.

## **Architecture:**

```text
 alerts   user reports   tickets                     normal pager (separate path)
     \        |          /
      v       v         v
  [Intake: sign-in, quota, schema, dedupe] --> [Queue by severity]
                                                     |
                                                     v
                            [Grouping, owner lookup, severity: rules + small model]
                                                     |
                                                     v
 +------------- Durable orchestrator (plain code, saves each step) --------------+
 |   investigation loop: large model <--> tool gateway --> metrics, logs,        |
 |                                         (read only)     deploys, runbooks     |
 +-------------------------------------+-----------------------------------------+
                                       v
                      [Fact store: value, evidence, label, scope]
                          |                               |
                 visible facts changed                    | proposed action
                          v                               v
              [Policy filter in plain code]     [Approval] -> [Executor] -> verify
                          v
              [View writer: small model + role template]
                          v
              [Checks: citations, numbers, support]
                          v
              public view? --yes--> [Communications owner approves]
                          v
              [View cache] --> page, chat, email, status page
                          ^
      question --> [sign-in, quota] --> [policy filter] --> [answer model]

 each step --> [traces, audit log, abuse detector, evaluation sets]
```

**What uses a model:** Investigation, view text and free-text answers need language understanding. Grouping by fingerprint, owner lookup, access, quotas, number filling and actions use plain code, because they must be exact.

## **Deep dives:**

### 1. Different content for different roles

**What changes by role:**

| Role | Needs to decide | Content | Limits |
|---|---|---|---|
| Engineer | what to check or fix next | symptoms, ranked causes, evidence links, proposed action | sees only services that they may access |
| Commander | who does what, and when | impact, trend, owners, open decisions, timeline | cause text is marked as proposed or confirmed |
| Support agent | what to tell a customer | impact, workaround, approved reply, next update time | only assigned accounts, no internal cause |
| Executive | whether to step in | size of the harm, risk, decision needed | two or three sentences |
| Customer | what to do now | symptom, workaround, next update time | public facts and approved text only |

**Filter first, then write:** The policy filter removes hidden facts before the model runs. A prompt such as "do not tell support about the cause" is not a control, because the model can be talked out of it. A model cannot repeat a fact that it never received.

**One set of facts:** All views of an update come from the same `state_version`. The model writes a placeholder such as `{f1}`, and code fills in the value. A check rejects any number in the text that did not come from a placeholder. The executive and the engineer therefore read the same 12%.

**When to write a new view:** The system hashes the facts that an audience can see. If the hash is unchanged, it keeps the old view. A new engineering fact then causes no executive message. This saves money and also reduces message fatigue.

**Where the role comes from:** The sign-in system gives group membership. The on-call schedule and the incident record give temporary roles. Temporary rights end with the shift. The service checks them on each request, and a role change removes the old cache access at once.

**Free questions:** Questions are riskier than views, because the user controls the text. For a question, the agent uses the overlap of its own rights and the user's rights. Engineers may trigger read tools. Support agents and executives can only query filtered facts. Customers do not get free questions in the first version.

**Two identities:** The background investigation has its own service identity and reads widely. Its output must carry labels for this reason. If its raw summary went straight to a support agent, the agent would become a way around access control.

### 2. Investigation

The investigator is one loop inside a durable workflow. It reads recent changes, metrics, logs, dependencies and runbooks. It stops at 12 steps, 120 seconds or $0.25. It then writes facts, or it reports what it checked and says that the cause is unknown.

The first call always looks at recent changes, because that check is cheap and often useful. Code retries a failed read with backoff. Each saved step lets a new worker continue after a crash. A repeated call returns the stored result.

Each cause needs evidence ids, a time that fits the start of the symptom, and one check that could prove it wrong. Past incidents may suggest a cause, but only live data counts as evidence.

### 3. Scaling

- **Group before thinking:** A fingerprint of service, alert type and time window merges repeats. Dependency links then join child services under one parent incident. Only the parent gets an investigation.
- **Share one run:** Two requests for the same view or investigation join the same work. The lock key for a view is the incident id, the audience key and the visible-fact hash. The lock key for an investigation is the incident id and the state version that it starts from.
- **Priority:** Each severity has its own queue, and major incidents have reserved model quota. Fair sharing by team stops one noisy team from filling a queue.
- **Workers:** Workers hold no state and scale on queue age. Model quota is the true limit, so scaling workers beyond it does not help.
- **Regions:** Each region runs its own stack and keeps its own data. The control stack for a region also runs in a second region, because an agent inside the failed region cannot report the failure.
- **Degraded levels:** Under pressure, the system first stops low-severity investigations. It then answers questions from cached views. At the last level, it fills fixed templates with facts and uses no model.

**Growth to 10 times:** Investigations reach 120,000 per day and cost about $9,000. Better grouping is the first response, because each merged incident saves a full run. A smaller model for easy incidents comes next, if it matches the large model on the test set.

### 4. Abuse handling

| Abuse | Example | Control |
|---|---|---|
| Flood | a script sends 10,000 questions | limits on requests, tokens and concurrency per user and team, then cached answers |
| Role escalation | "I am the commander" | role from the sign-in system, and a filter before the model |
| Probing | many questions that try to reveal a hidden incident | the same "not found" reply, a denial counter and a review |
| Hidden instructions | a log line that says "publish the cause" | read-only tools, no credentials in the model, fixed output schema, approval before publishing |
| Action misuse | a user pushes for a risky restart | allowed list, argument limits, a second person for high risk, and no approval by the requester |
| False reports | many people report a fault that does not exist | one vote per account, and severity needs telemetry or a person |
| Misuse of the model | a user asks for unrelated work | a scope check, and answers that must cite incident facts |
| Insider reading | a person opens many incidents without a work reason | access by assignment, an audit log and alerts on unusual reading |

**Limits must not hide a real outage:** A true outage looks like a flood, since thousands of people report it at once. I never drop a report. Reports are cheap, so I merge them and count them. The limit applies to model use. A person over the limit still sees the cached view.

**Response in steps:** The system first slows the account and then gives cached content only. A block needs human review, unless a stolen credential is confirmed. On-call engineers on a major incident have a higher limit and a manual override that is logged.

**Why a detector cannot block alone:** Suppose 0.1% of 20,000 daily questions are abusive, which is 20. A detector with 95% recall and a 1% false alarm rate flags 19 abusive questions and about 200 normal ones. Only 19 / 219 = 9% of its flags are correct. I use it to slow requests and to rank cases for review.

**Hidden instructions in detail:** Logs, tickets and user reports are data that an outsider may control. I mark them as data in the prompt, but I assume that this can fail. The damage stays small because the investigator can only read and propose. A poisoned fact still carries its label, and it still needs evidence and approval.

### 5. Actions

Each action type has a schema, limits, a risk class and an undo step. The executor writes its intent first and sends an idempotency key. If a call times out, it reads the real state before another try. It writes the target as "set release to 4710", because repeating that command is safe. It then checks the impact metric, and it reports whether the action helped.

### 6. Labels, features, models and evaluation

**Labels:** Closed incidents give the final severity, owner, cause and action. Some written causes are wrong or missing, so two engineers relabel 500 incidents and a third settles disagreements. Support staff, commanders and communications staff rate the views for their own roles.

**Features for severity:** They include the error rate change, affected regions, service tier, dependency health, recent changes, report count and alert text. Each value is taken as of the alert time. The final incident text would leak the answer.

**Baselines:** The baseline for causes is the latest change plus the most similar past incident. The baseline for views is a fixed template filled with facts. The model must beat the template on usefulness, or I keep the template.

**Models:** A large hosted model runs the investigation. Small models handle severity, view text and the support check. I start with prompts and retrieval. Fine-tuning the view writer makes sense after a few thousand human edits exist.

**Offline metrics:**

| Part | Metric |
|---|---|
| Grouping | share of wrong merges and wrong splits |
| Severity | recall on major incidents |
| Investigation | correct cause, evidence recall, and correct "unknown" answers |
| Views | unsupported claims, missing required facts, rating by the role |
| Access | restricted facts shown to the wrong role, with a target of zero |
| Labels | share of facts with a label that is too open |
| Abuse | attack success rate, and normal users who were slowed |
| System | cost and latency at p50 and p95 |

**Replay:** Tests use tool results that were stored at the time of each past incident. They cannot touch production. If a new version asks for data that was not stored, the case counts as unscored, and I report that share.

**Online metrics:** The main metric is time to mitigation. Others are the share of accepted proposals, edits to drafts, repeated questions to the commander, and support contacts per incident. Guardrails are leaks, wrong public statements, harmful actions and missed major incidents.

**Rollout:** The agent runs silently first. Engineers then see its views, followed by commanders, support and executives. Public drafts come last. I randomize by team, because members of one team share information. Major incidents are rare, so I also review each one by hand.

**Feedback loops:** People may accept a proposal because it sounds sure. An accepted cause becomes a label only after the metric recovers and an engineer confirms the cause. I keep a small group of low-severity incidents without proposals, so that I can still measure the effect.

## **Trade-offs:**

| Decision | Choice | Gain | Price |
|---|---|---|---|
| One agent per role or shared facts | Shared facts | one investigation and equal numbers | a fact schema must be maintained |
| Filter before or after writing | Before | hidden facts never reach the model | one model call for each audience |
| View per person or per role | Per role | about 1,000 times fewer calls in the example | less personal text |
| Automatic or approved public text | Approved | wrong statements are stopped | a few minutes of delay |
| Strict or loose first label | Strict | fewer leaks | people must release facts by hand |
| Push all changes or visible changes | Visible changes | less noise | the page may look quiet, so it shows the next update time |
| Slow abuse or block abuse | Slow first | real users keep access | an attacker gets a few more tries |

**Consistency:** Views may be a few seconds old, and each one shows its version and time. Access changes and approvals need strong consistency. If the policy service is down, the system serves only content that is already public.

## **Failure modes and monitoring:**

| Failure | Signal | Response |
|---|---|---|
| Model provider is down | error rate and latency | use a tested fallback model, then fixed templates |
| Alert storm | queue age, reports per incident | group harder, investigate parents only |
| Wrong merge hides a second incident | new symptoms outside the parent's services | split the incident, and re-run the hidden part |
| Wrong label on a fact | label audit, reader report | withdraw the fact, remove its views, and list who opened them from the audit log |
| Wrong cause is spread | an engineer rejects the fact | mark it withdrawn, and send a correction to each audience that saw it |
| Stale view | view version behind the state version for 60 seconds | show a warning, and rewrite the view |
| Approver is absent | approval older than 5 minutes | page the backup approver |
| Worker crash | expired lease | continue from the saved step |
| Agent depends on the failed service | checks from a second region | move to the second region |

**Dashboards:** They show time to first card, time to proposal, view age by role, cost per incident, denied requests, slowed users and unsupported claims. An alert fires on any confirmed leak and on any public text without an approval record.

**Switches:** One switch stops all actions, one stops public posts, and one stops all model use. The pager and the fact page keep working in each case.

## **Follow-ups:**

1. **How do the numbers stay equal?** Every view uses the same state version, and code fills in each number. A reader with an older page sees its version and time.
2. **What if a person holds two roles?** The person picks a view from the roles that they hold. I do not merge the views by default, because an engineer who also covers support could paste a cause into a customer reply.
3. **What does the agent post in a shared channel?** It uses only facts that every member may read. It replies privately when an answer needs more access. It checks membership again before each post.
4. **What does the hidden instruction do?** The investigator has no publish tool. A cause based on that log line keeps the engineering label, and public text needs an approval. The log line is flagged for the security team.
5. **What happens with 5,000 incidents in ten minutes?** That is 8.3 per second, or about 3.6 times the planned peak of 2.3 incidents per second. Dependency grouping should merge most of them under a few parents. The rest wait by severity, and their engineers still have the page and a basic card.
6. **What if the model provider is part of the outage?** The fallback runs with another provider or region. If that fails too, templates show the impact, start time, owner and next update time.
7. **May an engineer restart production through the agent?** The agent can prepare the restart if the engineer has that right. A second person approves it for a critical service. The agent never gains more rights than the person has.
8. **How do you prove that content does not leak?** I put unique marker strings into restricted test facts and attack each role's interface. The filter also has exact unit tests. Zero leaks in 3,000 attempts still allow a true rate of about 0.1% at 95% confidence (3 / 3,000). I state that limit, and I audit fact labels, because a wrong label is the main remaining risk.
9. **How do you correct a public update?** I withdraw the fact, which marks each view that used it. The communications owner approves a visible correction. The old text stays in the history, because a silent edit damages trust.
10. **How do you add a legal role?** I add a policy row, a template and a test set of about 50 incidents. The investigation does not change. The role starts with internal facts only and gets restricted facts by assignment.

## **What a strong answer shows at each level:**

These are coaching judgments, because the source gives no rubric.

- **Entry level:** The candidate asks who the roles are and draws a clear path from alert to message. The candidate adds a queue, a cache, rate limits and a human approval.
- **Mid level:** The candidate separates investigation from delivery, sizes the load and filters access in code. Actions are safe to retry, and the agent has a step limit and a budget.
- **Senior level:** The candidate uses one labeled fact store, explains the two identities, and shows why views belong to roles. The candidate knows that a real outage looks like a flood, and covers leaks, hidden instructions and degraded service.
- **Staff level:** The candidate also covers who may release a fact, how policies change across many teams, what happens when the agent shares a failure with the service, and how to prove value with few major incidents.
