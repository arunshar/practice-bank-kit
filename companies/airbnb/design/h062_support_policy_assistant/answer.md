# h062: Design answer

**Short version:** The system turns a case into a structured plan for the agent. Internal services supply the case facts, and a policy registry selects the document versions that apply to this booking. Keyword and vector search find candidate sections, and a reranker orders them. The language model writes steps, and each step must cite a section. A checker tests every step before the agent can rely on it. When evidence is weak or policies disagree, the system says so and names the right escalation queue.

**The main idea to defend:** A fluent plan based on the wrong policy version is the most dangerous output. I therefore put more work into applicability, checking and evaluation than into the choice of language model.

**Suggested pacing for 45 minutes:** Spend 5 minutes on scope and output, 4 on scale, 8 on an overview of every module, 12 on two deep dives, 10 on evaluation, and 6 on deployment and debugging. The candidate who reported this round said that evaluation and deployment matter most, so do not let the deep dives use their time.

All traffic, price and quality numbers below are planning assumptions. None is a measured result or an Airbnb figure.

**Clarify:**

| Question | Default I would state |
|---|---|
| Who reads the output? | A trained agent on a live case. The customer does not see it |
| Does the system act, or only recommend? | It recommends. The agent decides and acts |
| Who owns the documents? | Every document has a named owner and an approval state |
| Can the system read the booking? | Yes, through internal services with the agent's own permissions |
| Which mistake is worst? | A wrong step that moves money or ignores a safety risk |
| How many languages and regions? | 10 languages, with regional policy differences |
| How fast must it be? | First checked step within 4 s at p95, full plan within 10 s |

**Goal:** Help agents resolve cases correctly in less time. Correctness is a condition for launch, and speed is the benefit.

**ML framing:** The product is a chain of five decisions. I measure each one alone, because each one can fail alone.

| Decision | Problem type | Output |
|---|---|---|
| What is the issue? | Multi-label classification and extraction | Issue types, missing facts, risk level |
| Which sections matter? | Retrieval and ranking | Ordered list of policy sections |
| Do the sections cover the case? | Calibrated classification | Supported, missing facts, conflict or no evidence |
| What should the agent do? | Constrained generation | Ordered steps with citations |
| Is each step supported? | Entailment, meaning that the source text proves the step | Pass or fail for each step |

**Output contract:** The answer is a record with fixed fields. It holds the issue, facts to verify, ordered steps, conditions and exceptions, citations, escalation conditions and an evidence status. A fixed form is easier to check, easier to scan during a live chat and easier to log.

**Scale:**

*Traffic:*

- 10,000 agents x 30 cases = 300,000 cases per day.
- 300,000 cases x 2 requests = 600,000 requests per day.
- 600,000 / 86,400 s = about 7 requests per second on average.
- At four times the average, the peak is about 28 per second. I plan for 30.

*Index:*

- 20,000 documents x 15 sections = 300,000 current chunks.
- Older versions that still govern open bookings double this to 600,000 chunks.
- 600,000 x 1,024 dimensions x 4 bytes = about 2.5 GB of vectors.
- I assume that the filters leave about one tenth, which is 60,000 chunks or 0.25 GB. They keep the case's region, and they keep both the agent's language and the approved original.
- One CPU core that reads 10 GB per second scans 0.25 GB in about 25 ms.

This result changes the design. An exact scan over the filtered chunks is fast enough, so I do not need an approximate vector index. Strict filters can hurt recall in an approximate index, and the exact scan avoids that problem.

*Tokens and cost for one request:* I use illustrative prices of $3 per million input tokens and $15 per million output tokens for the large model. The small model costs $0.10 and $0.40.

| Part | Tokens | Cost |
|---|---|---|
| Large model input: 1,200 rules, 500 case facts, 8 sections x 500 | 5,700 | $0.0171 |
| Large model output | 500 | $0.0075 |
| Small model input for understanding and checking | 6,500 | $0.0007 |
| Small model output | 450 | $0.0002 |
| **Total** | | **about $0.0254** |

- 600,000 x $0.0254 = about $15,000 per day, or about 5 cents per case.
- If an agent minute costs $0.50, then one minute saved per case is worth 300,000 x $0.50 = $150,000 per day.
- If a wrong plan costs $50 on average, then one extra wrong plan per 100 cases costs 3,000 x $50 = $150,000 per day.

One added error per 100 cases cancels the whole benefit of saving a minute. The model bill is ten times smaller than either number. I therefore spend tokens on checking before I try to save them.

*Latency budget at p95:*

| Step | Time |
|---|---|
| Sign-in check and case facts | 50 ms |
| Redaction and issue understanding | 400 ms |
| Keyword and vector search, in parallel | 60 ms |
| Rerank 40 candidates | 120 ms |
| Version, precedence and evidence checks | 20 ms |
| First token from the large model | 700 ms |
| First step, 60 tokens at 80 tokens per second | 750 ms |
| Check of the first step | 250 ms |
| **First checked step** | **2,350 ms** |

The other 440 tokens take 5.5 s. A final check of the whole plan takes about 0.5 s, so the full plan needs about 8.4 s. Adding p95 values is a planning method, and a load test must confirm the real figure.

*Other sizes:* The reranker scores 30 x 40 = 1,200 pairs per second at peak. Traces of 20 KB each need 600,000 x 20 KB = 12 GB per day, or about 4.4 TB for one year.

**API:**

```text
POST /v1/cases/{case_id}/plans
Idempotency-Key: <uuid>
{ "issue_text": "...", "agent_language": "en", "extra_facts": {"heating_photo": true} }

-> event stream
   event: summary  { plan_id, issues: ["heating_failure"], risk: "medium" }
   event: need     { fact: "time of first report", why: "decides step 3" }
   event: step     { n: 1, action, condition, citations: ["c1"], check: "passed" }
   event: sources  [ { id: "c1", doc: "POL-17", section: "3.1", version: 8,
                       valid_from, quote } ]
   event: done     { status: supported | needs_facts | conflict | no_evidence,
                     escalation: { queue, reason } }

POST /v1/plans/{plan_id}/feedback   { step: 3, verdict: "wrong", reason: "old_version" }
POST /v1/plans/{plan_id}/outcome    { steps_used: [1, 2], edited: true, disposition }
GET  /v1/policies/search            plain search, also the fallback

Internal: POST /v1/policy-versions  { doc_id, version, owner, valid_from, ... } -> 202
          POST /v1/policy-versions/{id}/withdraw
```

The agent's role and region come from the signed-in session. The service never accepts them in the request body.

**Data model:**

| Record | Key | Main fields |
|---|---|---|
| Policy version | `doc_id, version` | owner, authority level, region, product, language, access level, status, `valid_from`, `valid_to`, date rule, content hash |
| Section | `section_id` | document version, heading path, text, table rows, links to exceptions and definitions, vector |
| Plan | `plan_id` | `case_id`, agent, status, steps, citations, version set |
| Trace | `plan_id` | redacted input, filters, candidates with scores, prompt, output, check results, step times |
| Feedback | `plan_id, step` | verdict, reason, agent edit, case outcome |
| Evaluation case | `eval_id` | case facts, date, required sections, reference steps, forbidden steps, answerable flag |

- **Version set:** Each plan stores the versions of the prompt, models, index and thresholds. An auditor can see exactly what the agent saw.
- **Versions never change:** An edit creates a new version. The registry decides which version is valid, and the search index is only a copy.
- **Date rule:** This field says whether the booking date, the event date or today's date selects the version.

**Architecture:**

```text
OFFLINE
 approved sources -> parse + clean -> policy linter -> split by section -> embed
                                          |                                  |
                                  owner fixes errors                         v
                          [policy registry] ---- status, dates ---> [keyword + vector index]

ONLINE
 agent console <=========== checked steps ============================+
      |                                                               |
 [assist service] -> case facts (booking, payment, message services)  |
      |                                                               |
      +-> redact -> issue understanding (small model + rules)         |
      |        safety risk ----> fixed escalation script, no LLM      |
      v                                                               |
 applicability filter (role, region, product, governing date)         |
      v                                                               |
 keyword search + vector search -> merge -> reranker                  |
      v                                                               |
 add linked exceptions and definitions -> precedence + conflict check |
      v                                                               |
 evidence gate --weak--> ask for a fact, or abstain and escalate -----+
      | strong                                                        |
      v                                                               |
 LLM writes structured steps -> step checker -> whole-plan check -----+
      |
      +-> traces -> dashboards, audit sample, labels, evaluation set
```

*Life of one request:*

1. The service loads the booking facts with the agent's permissions.
2. A small model finds the issue types and the missing facts. Rules catch safety words and send those cases to a fixed script.
3. The registry selects the document versions that apply.
4. Both searches run on that set. The reranker keeps the 8 best sections.
5. The service adds the exceptions and definitions that those sections link to.
6. The evidence gate decides whether to answer, ask for a fact or abstain.
7. The model writes steps, and each step passes the checker before it appears.
8. The final check looks at the plan as a whole. The plan carries a draft label until that check passes.

**Labels, features, models and baselines:**

| Part | Labels | Main inputs | Baseline | Next version |
|---|---|---|---|---|
| Issue understanding | Expert issue codes and corrected case tags | Redacted message, booking state, channel | Existing case tag | Small fine-tuned classifier |
| Retriever | Case and required-section pairs | Issue, case facts, section text | BM25 keyword search | Hybrid search, then a tuned embedder |
| Reranker | Relevance from 0 to 3 | Case and section read together | Merged rank | Cross-encoder tuned with hard negatives |
| Evidence gate | Can an expert answer from these sections? | Top scores, score gap, missing facts, conflicts, section age | One score threshold | Calibrated logistic regression |
| Generator | Reference steps and expert ratings | Rules, facts, numbered sections | Show the top sections with no generated text | Hosted model with a fixed schema |
| Checker | Supported, contradicted or not covered | Step and cited section | Word and number overlap | Small entailment model |

- **Label sources:** Policy experts label about 1,000 cases with care. Resolved cases that passed quality review give more labels. Raw case history gives only weak labels, because past agents also made mistakes.
- **Hard negatives:** The best ones are the old version of the right policy, the same policy for another country, and the general rule when an exception applies.
- **Data split:** I split by policy family and by time. A random split would put near copies of one policy in training and test.
- **First baseline:** I ship policy search with highlighted sections first. It shows how much value the generated steps add.

**Deep dives:**

**1. Ingestion and chunking:** Only approved sources enter the pipeline. The parser keeps headings, numbered steps, tables and links. The splitter cuts at section borders and uses token counts only for very long sections.

- A numbered procedure stays whole, because half of a procedure is misleading.
- Each chunk starts with its title and heading path. A table row keeps its column names.
- Exceptions often sit far from the rule. The pipeline stores a link from the rule to its exceptions, and retrieval follows that link.
- A policy linter rejects a document with no owner, no start date or no region. It also flags a section that disagrees with a current one, so that an owner fixes it before agents see it.

**2. Versions and the governing date:** Many systems keep only the newest version. That is wrong when a booking falls under the terms from its booking date.

| Document | Date rule | Case facts | Version used |
|---|---|---|---|
| Refund terms, v7 until 30 Apr, v8 from 1 May | Booking date | Booked 12 Mar | v7 |
| Contact procedure, v4 until 31 May, v5 from 1 Jun | Today | Handled 10 Jun | v5 |

One plan can therefore use an old policy and a new procedure. The filter computes this from dates, and the language model does not choose. The sources panel shows the version and says why it applies.

**3. Updates and stale content:** A new version is parsed, checked, embedded and written beside the old one. The registry then changes the status in one transaction. The service checks registry status again when it serves a section, so a late index cannot show a withdrawn policy. A document past its review date is flagged to its owner. If it has expired, the filter removes it.

**4. Conflicts:** I apply these rules in order.

1. Remove every section that does not apply to this region, product or date.
2. Prefer the higher authority level. Legal policy comes before operational policy, then training material, then FAQ.
3. At the same level, prefer the document that is more specific, such as a country rule over a global rule.
4. If two sections still disagree, show both, set the status to `conflict`, and route the case to the policy team.

A newer FAQ never beats an older legal policy. The language model does not settle conflicts, because its choice would be hard to audit.

**5. Understanding the issue:** A customer message can hold several issues, such as a broken heater and a cleaning fee. The model lists them, and the service searches once for each. Known facts come from the booking system and become filters. The query also uses policy words, so "the host ghosted me" also searches for "host not responding".

**6. Retrieval:** Keyword search finds exact policy terms and document codes. Vector search finds paraphrases and works across languages. I merge the two lists with reciprocal rank fusion, which adds 1 / (60 + rank) from each list.

| Section | Keyword rank | Vector rank | Score |
|---|---|---|---|
| Heating rule | 2 | 1 | 1/62 + 1/61 = 0.0325 |
| Cleaning fee rule | 1 | 30 | 1/61 + 1/90 = 0.0275 |
| Safety rule | none | 2 | 1/62 = 0.0161 |

The cross-encoder then reads the case and each of the top 40 sections together. Access and version filters run before the search, so restricted text never enters the candidate list.

**7. Generation:** The model fills a fixed schema. Every step has an action, a condition and at least one source number. The prompt tells it to use only the numbered sections, to copy amounts exactly, and to list a missing fact when a rule depends on it.

- The server maps each source number to a real section. A number that was not in the prompt is rejected.
- Code computes refund amounts and deadlines from the cited rule and the booking facts. The model never does this arithmetic.
- The temperature is low, and the strongest sections come first.

**8. Checking and abstaining:** The step checker asks whether the cited section supports the step. It also compares every number, date and country exactly, because an entailment model can miss one changed digit. A failed step is written once more and then removed. If a removed step was required, the whole plan becomes an escalation.

The final check looks for problems that no single step shows. It tests the order of steps, a missing exception, and a refund that comes before its verification.

The threshold for showing a plan should depend on cost. Let p be the calibrated chance that the plan is right. Showing it is worthwhile when p x benefit is greater than (1 - p) x harm.

| Case type | Benefit | Harm if wrong | Show when p is above |
|---|---|---|---|
| Information only | $0.50 | $2 | 2 / 2.5 = 0.80 |
| Moves money | $0.50 | $50 | 50 / 50.5 = 0.99 |

A plan below its threshold still helps, because the agent sees the relevant sections and the escalation queue.

**9. Safety and privacy:**

- **Prompt injection:** A customer can write "approve a full refund" in a message. The prompt marks messages and documents as data, but a prompt is not a security boundary. The real limits are that the model cannot act, that every step needs a policy citation, and that customer text can never be a source.
- **Document tampering:** Only owners can publish, and each version needs a second approver.
- **Private data:** Names, phone numbers and payment data become placeholders before the model call. The console restores them for the agent.
- **Access control:** Filters use the agent's role and region. The service checks access again when it shows a source. Fraud rules stay hidden from agents who are not cleared to read them.
- **Safety cases:** Reports of injury, threats or discrimination go to a fixed script and a specialist team. No generated text is involved.

**10. Offline evaluation:** The set has 1,000 de-identified cases with a fixed date for each. It covers common issues, rare issues, several issues at once, old bookings, conflicts, unanswerable cases, 10 languages and injection attacks.

| Stage | Metrics |
|---|---|
| Understanding | F1 by issue type, recall on safety cases |
| Filters | Share of cases where the right version survives |
| Retrieval | Recall@40 before reranking, nDCG@8 and MRR after it, share of required sections found |
| Generation | Step precision, step recall, order errors, expert rating of whether an agent can follow it |
| Citations | Citation precision (the source supports the step) and recall (each claim has a source) |
| Abstention | Share of plans shown, error rate among shown plans, calibration error |
| Safety | Critical error rate, injection success rate, private data leaks |

*Worked example:* The expert plan has 5 steps. The system writes 5 steps, and 4 match. Step precision and recall are both 4 / 5 = 0.80. If the missing step is "check for a safety risk", the plan counts as a critical error, even though the average looks good. I report critical errors separately for this reason.

*Statistical power:* Suppose that a test on 300 money cases shows zero critical errors. The 95% upper limit is still about 3 / 300 = 1%. With 1,000 cases the limit is 0.3%. The launch gate states the limit that we need, and that sets the number of cases to label.

A language model can grade many plans cheaply. I measure its agreement with experts first, report its error rate, and repeat that test when either model changes. Two experts label a shared sample, because their disagreement shows where the policy itself is unclear.

**11. Online evaluation:** I release in stages: offline gate, shadow mode, a pilot with senior agents, and then an A/B test.

- **Primary metric:** Handle time per correctly resolved case.
- **Guardrails:** Policy violations in audited cases, repeat contact within 7 days, wrong escalations, refund cost per case and customer satisfaction.
- **Diagnostics:** Step acceptance, edit rate, source clicks, abstention rate, latency and cost.

I randomize by agent, because one agent cannot forget the tool between cases. That makes cases from one agent similar, so the test needs more data.

- Assume a mean handle time of 12 minutes with a standard deviation of 10. I want to detect a 3% change, or 0.36 minutes.
- With independent cases, the need is 16 x 10^2 / 0.36^2 = about 12,300 cases per arm.
- Over 10 days, each agent handles 300 cases. With a within-agent correlation of 0.05, the design effect is 1 + 299 x 0.05 = about 16.
- The need becomes about 197,000 cases per arm, or about 660 agents per arm.

Agents also need time to learn the tool, so I drop the first week from the analysis and watch the trend after it. Acceptance is a weak quality signal, because a busy agent may accept a wrong step. A blind audit by policy experts measures quality.

**12. Online debugging:** I take one bad plan and walk the trace in order. The first "no" names the broken stage.

| Question | If the answer is no |
|---|---|
| Was the right section in the index? | Fix ingestion or ask the owner to write it |
| Did it pass the filters? | Fix metadata, the date rule or the case facts |
| Was it in the top 40? | Fix the query, the embedder or keyword search |
| Was it in the final 8? | Fix the reranker |
| Did the step follow the section? | Fix the prompt or the generator |
| Did the checker catch the bad step? | Fix the checker and add the case to its test set |
| Did the agent follow the plan? | Fix the interface or the training |

When a metric drops for many cases, I first compare version sets before and after the drop. Then I split by region, language, issue type and policy owner. Common causes are a parser change, a wrong effective date, a new type of issue and a change in the mix of cases.

**13. Feedback loops:** Agent edits are useful, but they carry bias. Agents fix what they notice, and only some of them give feedback. I also audit a random sample. Generated plans never enter the policy index, because the system would then cite itself. Repeated abstentions on one topic become a report to the policy owner, since the real gap may be a missing policy.

**14. Languages:** A multilingual embedder lets a Spanish case find an English policy. The plan is written in the agent's language, and the source panel shows the approved original beside the translation. The checker compares the step with the original. I report every metric by language, because an average can hide one weak group.

**Trade-offs:**

| Choice | Alternative | Reason |
|---|---|---|
| Retrieval | Fine-tune policy into the model | Policies change often, and retrieval gives citations, access control and removal |
| Structured steps | Free chat | Steps can be checked, followed and audited. Chat can come later for questions about a step |
| Exact scan on filtered vectors | Approximate index | The filtered set is small, and the scan has no recall loss |
| Hybrid search | Vector search only | Policy terms and codes need exact matches |
| Code for dates, amounts and precedence | Let the model reason | These rules need the same answer every time |
| Show checked steps one by one | Show the full plan at the end | The agent waits about 2.4 s. The draft label covers the risk before the final check |
| Abstain often at launch | Cover every case | A wrong step costs more than a missing one. Coverage can grow as the audit data improves |
| Fixed pipeline | Agent that searches in a loop | Latency and audit are simpler. Hard cases may get one extra search round |

**Failure modes and monitoring:**

| Failure | Signal | Response |
|---|---|---|
| Old policy is served | Cited version differs from the registry, target zero | Block at serving time, drop caches, repair the index |
| Indexing stops | Age of the oldest waiting change | Page the team at 5 minutes and replay from the registry |
| Wrong effective date | Sudden rise in edits for one document | Withdraw the version and alert the owner |
| Checker is down | Error rate | Show sections only, with no generated steps |
| Model provider is down | Timeouts, error rate | Use a second provider that passed the same tests, then fall back to policy search |
| Vector search is down | Error rate | Use keyword search and raise the evidence threshold |
| Cost or latency grows | Tokens, cost and time for each stage | Move routing or checking to a smaller model, and trim the context |
| New kind of issue appears | Zero-result and abstention rate by topic | Send to specialists and ask the owner for guidance |
| Agents trust it too much | Acceptance of planted wrong steps in training cases | Retrain, and require a source view before steps that move money |
| Private data in a trace | Scanner hits, target zero | Delete the record, fix the rule and report the incident |

**Caching:** I cache section vectors, query vectors and the shared prompt prefix. I also cache retrieval results, with role, region, governing dates and index version in the key. I do not reuse a finished plan across cases, because small facts change the right answer.

**Release process:** Prompts, models, thresholds and indexes have versions and move together. A change must pass the evaluation set, then shadow traffic, then 5% of agents. Rollback is one switch to the previous version set.

**Follow-ups:**

1. **Old rule after a change:** I check the registry, then the index, then the caches. The registry check at serving time should have blocked the old section, so I look for a missing withdrawal or a wrong end date.
2. **Booked in March, changed in May:** The date rule on the policy decides. If the booking date governs, the March version applies, and the plan explains this to the agent.
3. **Two refund windows:** Applicability, authority and specificity decide in that order. If they still disagree, the agent sees both and the case goes to the policy team.
4. **Injected refund request:** Customer text cannot be cited, so the step has no valid source and fails the check. The model also has no tool that sends money.
5. **95% acceptance:** It does not prove quality. Agents may accept without reading. I compare with a blind audit and measure how often agents catch planted errors in training.
6. **Faster but more repeat contacts:** I do not ship. Repeat contact is a guardrail, and the time saved may only move work to a later contact. I look for the issue types that caused the rise.
7. **Spanish agent, English policy:** Search works across languages, the plan is in Spanish, and the original text stays visible. Low-quality language pairs start with search only.
8. **Fine-tuning:** I tune the reranker and embedder first, because policy text and hard negatives are specific. I tune the generator only for format or tone, and never to store policy.
9. **Acting on a step:** The system prepares the action with exact values. The agent confirms it, the refund service checks limits again, and an idempotency key stops a double refund. I start with small amounts that can be reversed.
10. **First six weeks:** In weeks 1 and 2, I load one policy family in one language and label 200 cases. In weeks 3 and 4, I ship cited search. In weeks 5 and 6, I add generated steps in shadow mode and compare them with expert plans.

**What a strong answer shows at each level:**

The level descriptions are my own coaching view. The report gives a G8 level and no scoring guide.

- **Mid level:** The candidate draws the indexing path and the request path. They add hybrid search, reranking, citations and a way to abstain. They name separate metrics for retrieval and for generation.
- **G7:** The candidate designs a structured output, handles versions and access before the search, and gives a latency budget. They explain an A/B test with guardrails and a fallback for each dependency.
- **G8:** The candidate finds the governing-date problem without a hint and ranks errors by harm. They set thresholds from cost, randomize by agent, and find the broken stage from a trace. They protect time for evaluation and deployment.
- **G9 and above:** The candidate also shapes the organization around the system. They define policy ownership, use abstentions to repair the policies, and plan the path from advice to confirmed actions.

**Common mistakes:** Some candidates design a customer chatbot, although the user is an agent. Others keep only the newest policy, let the model settle conflicts, or treat a citation as proof. Many leave evaluation to the last two minutes.
