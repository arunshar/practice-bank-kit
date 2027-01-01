# l073: ML hiring assistant for recruiters, full design answer

**Answer in brief:** I would build three features for one open role: a ranked shortlist with evidence, a pipeline view that finds stalled candidates, and editable message drafts. A retrieval and ranking system chooses the candidates. A language model only explains and drafts, and it must point to a source for each claim. Every action that reaches a candidate waits for the recruiter. The hardest ML problem is feedback bias, because we only learn about the people we chose to show.

**Plan for 20 minutes:**

| Minutes | What to say |
|---|---|
| 0 to 3 | Scope, the three features and what stays with people |
| 3 to 7 | Data, one training example and feedback bias |
| 7 to 12 | Retrieval, ranking, generation and the diagram |
| 12 to 16 | Offline metrics, the experiment and guardrails |
| 16 to 20 | Automatic and confirmed actions, then rollout |

## **Clarify:**

| Question | Default used here |
|---|---|
| Which stage hurts most? | Sourcing, prioritization and follow-up |
| Is the user a recruiter or a hiring manager? | A recruiter who runs several roles |
| May the assistant contact people alone? | No, each message needs approval |
| What may we read? | Fields that members show to recruiters, and customer hiring records that are authorized |
| How large and how fast? | 400,000 active recruiters a day, 300M profiles, 500 ms at p95 for a shortlist |
| What does success mean? | Less recruiter time for each qualified candidate, with no harm to candidates |

**Framing:** The product goal is saved effort at equal or better quality. I turn it into four smaller tasks.

| Task | ML framing | Output on the screen |
|---|---|---|
| Find people for a role | Retrieval over profiles | None directly |
| Decide whom to view first | Learning to rank within one role | Ordered shortlist |
| Explain and draft | Generation from cited sources | Evidence card and message draft |
| Find stuck work | A rule on time in stage, and later a model | Stalled list and next step |

The fourth task starts as a rule. A candidate is stalled when the time in the stage passes the 75th percentile for that stage and job family. A rule is easy to explain, and it needs no labels.

## **Scale:**

All inputs come from the Assumptions in question.md or are stated here as further assumptions.

**Requests:**

- Shortlist loads are 400,000 x 20 = 8M a day. That is 8M / 86,400 = about 93 a second on average.
- Peak is 5 times higher, or about 463 a second.

**Ranking work at peak, without a cache:**

- The light ranker scores 2,000 candidates per request, so it scores 463 x 2,000 = about 926,000 rows a second. At 50,000 rows a second per core, that is about 19 cores.
- Feature reads are the larger problem. At 1 KB per candidate, 926,000 rows need about 926 MB a second. I store the light ranker's features beside the search index to avoid that network traffic.
- The heavy ranker scores 200 pairs per request, or 92,600 pairs a second. At an assumed 2,000 pairs a second per GPU, that is about 47 GPUs.
- Most loads repeat a role that has not changed. If a cache serves 75% of loads, the heavy ranker needs about 12 GPUs, and I would provision 24.

**Vector index:**

- Vectors take 300M x 256 dimensions x 1 byte = 76.8 GB.
- Graph links take 300M x 32 links x 4 bytes = 38.4 GB, and filter fields take 300M x 64 bytes = 19.2 GB.
- The total is about 134 GB. Eight shards hold about 17 GB each, and three replicas make 24 nodes.
- Profile changes are 3M a day, or about 35 new embeddings a second.

**Generated text:**

- Suppose each open role gets 10 new evidence cards a day. That is 2M x 10 = 20M cards. At 1,500 input and 150 output tokens each, this is 30B input and 3B output tokens a day.
- At assumed prices of $0.25 and $1.25 per million tokens, cards cost $7,500 + $3,750 = $11,250 a day. That is about 2.8 cents per active recruiter.
- Generating 25 cards again on every page load would mean 8M x 25 = 200M cards, which costs 10 times more. I therefore cache each card by role version and profile version.
- Drafts add 400,000 x 10 = 4M a day.

**Feedback events:**

- Impressions are 200M a day. At 200 bytes each, that is 40 GB a day or about 14.6 TB a year.
- Suppose 4% of impressions are saved, 4M messages go out, 20% get a reply, and 10% of replies lead to an interview. The daily labels are 8M saves, 800,000 replies and 80,000 interviews.
- Interviews are 100 times rarer than saves. This is why one label is not enough.

## **API:**

```text
POST /v1/roles/{role_id}/requirements
  body: {must_have[], nice_to_have[], location, confirmed_by}
  -> {role_version}

GET  /v1/roles/{role_id}/shortlist?role_version=&cursor=&limit=25
  -> {ranking_id, model_version, items: [
       {candidate_id, rank, evidence: [
         {requirement, status: supported|partial|no_evidence, source_ids[]}],
        card_status}]}

GET  /v1/roles/{role_id}/pipeline
  -> {stage_counts, stalled[], tasks[]}

POST /v1/roles/{role_id}/feedback
  body: {ranking_id, candidate_id, action: save|dismiss, reason}

POST /v1/drafts            body: {role_id, candidate_id, tone}
  -> {draft_id, text, source_ids[]}

POST /v1/actions           body: {type, target_ids, payload}
  -> {action_id, risk, preview, payload_hash, expires_at}

POST /v1/actions/{action_id}/approve
  header: Idempotency-Key
  body: {payload_hash}
```

**Two contract choices:**

- The approval carries a hash of the exact recipient and text. If anything changes after the preview, the approval is no longer valid.
- `no_evidence` is a separate status. Silence in a profile does not mean that the person lacks the skill.

## **Data model:**

| Table | Key | Main fields |
|---|---|---|
| role | role_id, role_version | tenant_id, must_have, nice_to_have, location, confirmed_by |
| profile_snapshot | candidate_id, valid_from | visible fields, permission flags, embedding version |
| impression | ranking_id, candidate_id | tenant_id, recruiter_id, role_version, rank, show_probability, scores, model_version, shown_at, viewed |
| outcome | role_id, candidate_id, type, event_time | saved, dismissed with reason, messaged, replied, interviewed |
| evidence_card | role_version, candidate_id, profile_version | claims, source_ids, checker result |
| action | action_id | type, payload_hash, state, approver, idempotency_key, result |
| audit_log | append only | who read or changed what, when, and with which model |

**Storage choices:** Roles, actions and approvals need transactions, so they live in a relational store. Impressions and outcomes go to an event log and then to a columnar warehouse. Customer hiring records are partitioned by tenant, and one customer's records never appear in another customer's results.

**Labels:** One training example is a role, a candidate and a decision time. Features use only what was known at that time.

| Label | Window | What it means | Main weakness |
|---|---|---|---|
| Reviewer grade 0 to 3 | None | Evidence for the requirements | Costly and small |
| Saved, or dismissed as "not a fit" | 7 days | The recruiter's opinion | Follows past habits and rank |
| Replied | 14 days | The person showed interest | Says little about fit |
| Interviewed | 45 days | The role moved forward | Rare, late and filtered by people |

- **Late labels:** A reply label is final only after 14 days. I train each head only on examples whose window has closed, and I mark missing customer records as unknown and not as negative.
- **Leakage:** Suppose a hired person updates their profile with the new employer. A model that reads today's profile learns the answer. Dated profile snapshots prevent this.
- **Past hires:** They record earlier human choices, so I never treat them as the truth about quality.

**Features:**

| Group | Examples |
|---|---|
| Role and candidate match | Must-have coverage, skill overlap, title similarity, embedding similarity, location and work-mode fit |
| Candidate, permitted only | Relevant experience by skill, profile freshness, stated interest in new work |
| Role | Job family, number of must-haves, market size |
| Workflow | Already contacted for this role, recent contact count |

I exclude names, photos, age, gender, and fields that hint at them, such as graduation year. I also test the remaining features for proxy effects, because removing a protected field does not remove the bias.

## **Architecture:**

```text
 profiles     roles     hiring records     recruiter events
     \          |            |                  /
      +---- permission filter + event log -----+
                 |                    |
        +--------+--------+     +-----+-----------+
        | search index    |     | warehouse       |
        | text + vectors  |     | dated snapshots |
        | + light features|     | labels, logs    |
        +--------+--------+     +-----+-----------+
                 |                    | training, evaluation
   ONLINE        v                    v
 recruiter -> retrieve 2,000 -> light ranker -> heavy ranker
    ^          (filters first)     (to 200)      (order 200)
    |                                              |
    |        shortlist  <---- policy layer <-------+
    |                         (caps, exploration, logging)
    |
    |   ASYNC: evidence cards and drafts
    +-- LLM writer -> claim checker -> card cache
    |
    +-- preview -> approve -> action service -> message, stage
                               (permission, idempotency, audit)
```

**Latency budget at p95:**

| Step | ms |
|---|---|
| Permission check and role lookup | 40 |
| Retrieval | 100 |
| Light ranker with local features | 40 |
| Heavy ranker | 200 |
| Policy layer and logging | 30 |
| Network and spare | 90 |
| **Total** | **500** |

The language model is outside this budget. The shortlist appears first with matched profile text, and the generated cards fill in later. Generated text has its own target of 3 seconds at p95. I generate the missing cards of a page in parallel and show each one after it passes the checker. A card that is late keeps the matched profile text until it is ready.

## **Deep dives:**

### 1. Retrieval

1. A language model turns the job text into must-haves and nice-to-haves once per role. The recruiter confirms them, because one wrong must-have spoils every later step.
2. Hard filters run inside the index. They cover permission, location and prior contact.
3. Keyword search and vector search each return candidates, and I merge the two lists by rank. Keyword search finds exact terms such as a license name. Vector search finds related titles.
4. I keep 2,000 candidates. I measure recall against reviewer grades on a sample that includes people whom neither search returned.

### 2. The ranking model and its baseline

- **Baseline 0:** A weighted sum of must-have coverage, title similarity and freshness. It needs no training, and it is also the fallback.
- **Baseline 1:** Gradient-boosted trees with a LambdaMART loss, grouped by role. The target is the graded fit label. This is my version 1 model, because it trains quickly and its features can be inspected.
- **Version 2:** A cross-encoder reads the role and the profile together and scores the top 200. I ship it only if it beats the trees on reviewer grades and in an experiment.

I keep separate heads for fit, recruiter acceptance and reply. The order depends on fit. The reply estimate may only reorder people within the same fit band. If replies drove the ranking, the system would prefer people who answer messages over people who can do the job.

Any probability shown to a person is calibrated on a later time period. I would rather show the evidence than a match percentage, because a percentage looks like a hiring verdict.

### 3. Feedback bias

There are three separate problems, and each needs its own remedy.

| Problem | Example | Remedy |
|---|---|---|
| Position bias | Rank 1 is viewed more than rank 10 | Weight by one divided by the chance of being viewed |
| Selection bias | People never shown get no label | Small logged exploration and reviewer grades |
| Human bias | Recruiters repeat old choices | Labels defined by requirements, plus audits |

**Worked example:** Suppose recruiters view rank 1 with probability 0.8 and rank 10 with probability 0.2. A save at rank 1 gets weight 1 / 0.8 = 1.25. A save at rank 10 gets weight 1 / 0.2 = 5. I clip weights at 10 to limit the variance, and I accept a small bias in return.

**Exploration:** Three of the 25 places on a page, all below rank 10, take candidates sampled from ranks 26 to 200. Every sampled candidate must still pass the must-have check. A given candidate in that range has a chance of 3 / 175 = 1.7% if all 175 pass, so its weight is about 58. The clip at 10 is for position weights only. I therefore pool exploration data over many roles before I trust an estimate. I log the probability of each choice, and I use it later to compare a new ranker with inverse propensity or doubly robust estimates.

**Limit:** Weighting cannot repair a zero probability. If retrieval never returns a group of people, no weight brings them back. Reviewer grades on a random sample of the filtered pool are the only check for that case.

### 4. Generation with evidence

1. The writer receives the confirmed requirements and numbered pieces of permitted profile text.
2. It returns structured claims. Each claim names a requirement, a status and the source numbers.
3. Code checks that each source exists and belongs to this candidate. A second model checks that the source supports the claim.
4. A claim that fails is removed. If too few claims remain, the card shows the matched profile text.
5. The writer may not say that a person is available or interested unless the person said so.

**Release test:** If 300 independent sampled claims contain no unsupported claim, the 95% upper bound on the error rate is about 3 / 300 = 1%. I use this rule to size the check before each prompt or model change.

### 5. The tool-use agent

The recruiter may type "find five more people like this and draft messages." The model plans, and typed tools do the work.

| Tier | Tools | Rule |
|---|---|---|
| Read | search_candidates, get_pipeline, get_profile_evidence | Runs automatically with the recruiter's own permissions |
| Internal and reversible | save_note, create_task, write_draft, suggest_stage | Runs automatically, is logged and can be undone |
| Reaches a candidate or changes their status | send_message, change_stage, schedule_interview | Shows a preview and waits for approval |
| Not available | reject_candidate, make_offer | No such tool exists |

- **Bounded loop:** A plan has at most 8 tool calls and a token budget. The agent then stops and reports what it finished.
- **Server-side checks:** The model passes IDs only. The action service looks up the recipient, checks permission and contact caps, and validates the arguments against a schema.
- **Safe retries:** An idempotency key makes a repeated send return the first result, so a timeout does not create a second message.
- **Untrusted text:** Profile text is data. The step that reads profiles has no tools of the third tier, and only the recruiter's click can start such an action.

### 6. Safety, fairness and privacy

- **Fairness measurement:** I compare exposure and selection rates between groups among people who meet the must-haves. Group data is used only where law and consent allow it. It sits in a separate store that the ranker cannot read.
- **Example:** If 30 of 100 qualified people in one group and 20 of 100 in another reach the first page, the ratio is 0.20 / 0.30 = 0.67. A common screening level is 0.8, so I would investigate. The ratio is a warning, and it is not legal proof.
- **Privacy:** Each field has a stated purpose and a retention time. Raw messages do not enter training without permission.
- **Legal review:** Hiring tools face specific rules in several places, including audit and notice duties. I would involve legal staff before the launch and keep the logs that an audit needs.

### 7. Metrics

| Level | Metric |
|---|---|
| Retrieval | Recall at 2,000 on reviewer-graded people |
| Ranking | NDCG at 25 on reviewer grades, by job family and market |
| Probabilities | Calibration error for each head |
| Generation | Unsupported-claim rate, missing-requirement rate, edit distance of drafts |
| Agent | Task completion, wrong-tool rate, blocked-action rate |
| Online, primary | Recruiter minutes per qualified candidate |
| Online, secondary | Time to shortlist, interviews per role, share of suggestions accepted |
| Guardrails | Complaints, opt-outs, messages per candidate, duplicate actions, exposure ratio, privacy incidents |

Offline splits go by time, and all candidates of one role stay on the same side of the split.

**Experiment:** I randomize by recruiting team, because teammates share roles and habits.

- Suppose the primary metric has a mean of 60 minutes and a standard deviation of 90 minutes. To detect a 5% change, or 3 minutes, I need about 16 x (90 / 3)^2 = 14,400 recruiters per arm at 80% power.
- With teams of 5 and a correlation of 0.1 within a team, the design effect is 1 + 4 x 0.1 = 1.4. The need rises to 20,160 recruiters, or about 4,032 teams per arm.
- Adjusting for each recruiter's earlier behavior reduces the variance and the sample.
- Both arms contact the same candidate pool, so one arm can affect the other. I check the result with a smaller test that randomizes by job family and region.

## **Trade-offs:**

| Choice | Alternative | Why I chose it | When I would switch |
|---|---|---|---|
| Ranker chooses, LLM explains | LLM does everything | It is cheaper, faster, and easier to audit and test | An LLM ranks a very short list better in a blind test |
| Boosted trees first | Cross-encoder first | It gives a strong baseline from modest data | Reviewer grades show a clear gain |
| Fit decides the order | One blended score | Replies cannot push out qualified people | The recruiter explicitly asks to sort by interest |
| Approval for each message | Automatic sending | One bad batch harms many people | Error and complaint rates stay low, as in follow-up 8 |
| Cards computed when needed and cached | Cards for every candidate | It avoids 10 times the cost | Generation becomes much cheaper |
| Exploration below rank 10 | No exploration | It buys labels for unseen people at a small cost | A role has very few qualified people |

## **Failure modes and monitoring:**

| Failure | Signal | Response |
|---|---|---|
| The job text is parsed wrongly | Recruiters edit many must-haves | Ask for confirmation and improve the parser |
| The LLM is slow or down | Card latency, error rate | Show matched profile text and keep the shortlist working |
| The heavy ranker is down | Timeouts | Serve the light ranker's order |
| Training and serving features differ | Compare logged features with recomputed ones | Stop the release and fix the pipeline |
| The feedback loop narrows the results | Share of new people shown, exposure by group | Raise exploration and retrain with weights |
| Data or scores drift | Feature and score distributions, calibration by job family, override rate | Retrain on recent data, or return to the previous model |
| Recruiters approve without reading | Approval time under 2 seconds, zero edits | Limit the batch size and sample for review |
| Duplicate messages | Two sends for one key | The idempotency check blocks the send, and an alert fires |
| A deleted profile is still visible | Daily scan of indexes and caches | Remove it and open an incident |
| One tenant sees another tenant's data | Synthetic cross-tenant tests | Turn off the feature at once |

**Rollout:**

1. Launch read-only pipeline summaries and evidence cards.
2. Run the ranker in shadow mode, and then test it with 1% of teams.
3. Add drafts, and then add approved sending.
4. Keep a switch for each feature and each tenant. The normal manual workflow must always work.

## **Follow-ups:**

1. **New role with no feedback:** The features describe the match between a role and a person, so the model works without role history. I start from the confirmed must-haves and ask the recruiter to grade 5 to 10 varied examples. Those answers adjust the role's requirements and not the global model.
2. **Acceptance rises but interviews do not:** I first check whether the 45-day window has closed. Then I check whether recruiters accept without reading, whether reviewer grades moved, and whether an easier job mix explains the change. If grades are flat, the model learned habits and not fit. I would stop the launch.
3. **Too many recruiters contact one person:** I keep one contact budget per candidate across all recruiters, for example 3 messages a week. The action service enforces it with an atomic counter. The ranker also lowers people whose budget is almost used, so exposure spreads to other qualified people.
4. **Hidden instructions in a profile:** The text can spoil the card or the draft for that candidate. It could also cause a wrong internal note or stage suggestion, which is logged and can be undone. The claim checker removes unsupported claims from cards, and no draft is sent without the recruiter's approval. The reading step cannot send a message or change a stage. I also log the case and add it to a fixed set of attack tests.
5. **One group is shown less often:** I find the first step where the gap appears: the filter, retrieval, the light ranker or the heavy ranker. I check for a requirement with no job reason and for features that act as proxies. Fixes include a wider filter, better retrieval, or a reviewed ranking constraint. Legal staff review any fix that uses group data.
6. **An LLM as the whole ranker:** It cannot read 300M profiles for each query. Even for 200 people at 1,500 tokens each, one request reads 300,000 tokens. At the assumed price, that is 7.5 cents per request. The 8M requests in a day would cost $600,000. I use an LLM offline to help reviewers grade, and I measure its agreement with people first.
7. **Profile deletion:** The deletion event blocks serving at once through a deny list. The index drops the person within one hour. Cards, drafts and caches are cleared within 24 hours. Training data drops the person at the next build, and the audit log keeps only what the law requires.
8. **Sending without a click:** I would earn it in steps. First comes one approval for a small batch in which each message is visible. Next comes an opt-in rule for one role with a fixed template, a daily cap and a delay that allows cancelling. The gate is a low complaint rate and few edits over several weeks. Rejection stays with people at every step.

## **What a strong answer shows at each level:**

These levels are my own guide, because the report names no level.

| Level | What the interviewer should hear |
|---|---|
| Mid | A narrow scope, retrieval followed by ranking, a sensible label, and approval before sending |
| Senior | A baseline first, separate labels with windows, position and selection bias, grounded text with checks, and an experiment by team |
| Staff | A definition of "qualified" that does not depend on past choices, the limits of propensity weighting, effects on the shared candidate pool, fairness and privacy as system parts, and a staged path to more automation |

**Common mistakes:**

- The candidate describes only a chatbot and never explains how people are found and ordered.
- The candidate trains on past hires and calls them the truth.
- The candidate reports only the acceptance rate, which grows when recruiters stop reading.
- The candidate lists fairness as a final remark without a metric or an owner.
