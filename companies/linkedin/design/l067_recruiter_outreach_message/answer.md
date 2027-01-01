# l067: Personal recruiter outreach message generator, design answer

**Short version:** Use a fixed pipeline that fetches four inputs in parallel, turns them into fact cards, ranks the facts against the job, and makes one LLM call. Check every sentence against its cited facts before the recruiter sees it. Start with prompting, log the edits and replies, and fine-tune only when the logs show a gap that prompting cannot close.

**How to use the hour:** Spend 5 minutes on goals and metrics, 5 on scale, 15 on data flow and architecture, 20 on grounding, retrieval and model choice, and 15 on evaluation and follow-ups. In a 20 minute phone screen, use this order: business goal, metrics, data, retrieval, model, guardrails, evaluation. Draw one diagram and reach evaluation by minute 12.

## **Clarify:**

**Questions to ask first:**

- Is finding candidates in scope? I assume it is not, so the input is one candidate and one job.
- What does "a few seconds" mean? I assume a p95 of 4 seconds to a full, checked draft.
- Does a person always review the draft? I assume yes, and the model has no tool that can send.
- Which profile fields and activity may the recruiter see? I assume an existing visibility service answers this for each request.
- Does the reply signal separate interest from refusal? I assume that we can record positive, declined and none.

**Business goals:** The system should raise positive replies, save recruiter time, and protect the candidate's experience. These goals can conflict. A tool that makes messages cheap can raise total replies while it floods candidates, so the third goal needs its own guardrail metrics.

**ML framing:** This is conditional text generation. The input is (candidate facts, job facts, recruiter style, optional instruction). The output is a short message in which each factual sentence names its evidence. Two smaller models support it: a ranker that picks facts and a verifier that checks sentences.

**Metrics to agree on before the architecture:**

| Role | Metric |
|---|---|
| Primary online | Positive replies within 14 days per sent message, and positive replies per recruiter |
| Recruiter value | Median time from candidate selection to send, share of drafts sent, share of draft text kept |
| Guardrail | Unsupported-fact rate, spam reports, blocks, messages received per candidate, p95 latency |

## **Scale:**

All inputs here are planning assumptions. I would replace them with measured values.

**Request rate:**

- 200,000 recruiters x 50 drafts = 10,000,000 drafts per day.
- 10,000,000 / 86,400 s = about 116 drafts per second on average.
- If the work falls in 10 busy hours, the rate is 10,000,000 / 36,000 s = about 278 per second.
- With a 2x burst factor, the peak is about 560 per second.
- At about 3 seconds per draft, 560 x 3 = 1,680 drafts are in progress at the peak.

**Tokens:** A prompt has about 2,500 tokens. About 800 of them are a fixed instruction prefix that the server can cache. The output has about 200 tokens.

- Uncached input: 560 x 1,700 = 952,000 tokens per second.
- Output: 560 x 200 = 112,000 tokens per second.

**GPU estimate:** Assume that one GPU reads 40,000 input tokens per second or writes 4,000 output tokens per second for a small model with batching. A load test must confirm both values.

- Input work: 952,000 / 40,000 = about 24 GPUs.
- Output work: 112,000 / 4,000 = 28 GPUs.
- Total with 50% headroom: 52 x 1.5 = 78 GPUs.

A model that is five times as expensive needs about 390 GPUs. That gap is a good reason to test whether a small tuned model can match a large prompted one.

**Storage:** One draft record takes about 6 KB, so 10,000,000 x 6 KB = 60 GB per day. A 90 day retention period gives 5.4 TB, or 16.2 TB with three copies.

**Vector search size:** This task does not need an index over 1 billion members, because the candidate is already chosen. One candidate has perhaps 30 snippets, and one recruiter has perhaps 500 past messages. The service can filter by id and compare every vector. For 1,000,000 recruiter accounts, 500 messages with 384 float32 values each take 1,000,000 x 500 x 1,536 bytes = 768 GB. Storing int8 values cuts this to 192 GB.

**Latency budget at p95:**

| Step | Time |
|---|---|
| Sign-in check and visibility check | 50 ms |
| Parallel fetch of profile, activity, job and past messages | 150 ms |
| Retrieval and rerank | 120 ms |
| Prompt assembly | 30 ms |
| Time to first token | 500 ms |
| 200 output tokens at 100 tokens per second | 2,000 ms |
| Sentence checks that finish after the last token | 400 ms |
| Total | 3,250 ms |

The p95 values of separate steps do not add exactly, so this table is a plan and a load test must confirm it. It leaves 750 ms of slack. The slack does not cover a second full generation, so the repair step must be cheaper than that.

## **API:**

```text
POST /v1/drafts
  headers: Idempotency-Key
  body:    {candidate_id, job_id, instruction?, tone?}
  returns: 202 {draft_id, stream_url}

GET  /v1/drafts/{draft_id}/stream
  events:  status | sentence {text, fact_ids} | replace {full_text, reason}
           | done {version, warnings} | error

POST  /v1/drafts/{draft_id}/regenerate   {instruction}
PATCH /v1/drafts/{draft_id}              {base_version, text}
POST  /v1/drafts/{draft_id}/send         {version}
POST  /v1/drafts/{draft_id}/feedback     {reason: wrong_fact | tone | too_long | other}
```

- The server reads the recruiter id from the session. The client cannot supply it.
- The stream sends a sentence only after its checks pass. The recruiter sees progress early and never sees unchecked model text. A `replace` event swaps the sentences already shown for the template draft when too much of the draft fails.
- The API returns 403 when the candidate is not visible to the recruiter, and 409 when the job is closed or the version is old.
- `send` passes the final text to the existing messaging service. It uses `draft_id` as the idempotency key, so a retry cannot send twice. It also checks privacy and contact limits again, because they may have changed since the draft.

## **Data model:**

| Table | Key | Main fields |
|---|---|---|
| `fact_card` | (subject_id, fact_id) | subject type (candidate or job), fact type, text, source field, visibility, source version, updated_at |
| `style_profile` | recruiter_id | usual length, greeting, sign-off, formality, tone preset, updated_at |
| `past_message` | (recruiter_id, message_id) | scrubbed text, job family, sent_at, embedding, outcome, adjusted reply score |
| `draft` | draft_id | recruiter_id, candidate_id, job_id, versions of model, prompt and ranker, status |
| `draft_version` | (draft_id, version) | text, author (model or recruiter), sentences with fact ids, check results |
| `draft_event` | (draft_id, event_time) | shown, edited, regenerated, discarded, sent |
| `outcome` | message_id | positive, declined, none, spam report, block, time of reply |

- Drafts are partitioned by `recruiter_id`, because the recruiter's own list is the most common read.
- Events go to an append-only log. A daily job joins sends to outcomes when the 14 day window closes.
- Each draft stores the exact versions and fact ids that produced it. This makes a complaint reproducible.
- A deletion request for a candidate removes the fact cards, the draft text and any training rows that came from them.

**Labels:** Each source of labels has a known bias.

| Label | What it tells us | Bias to handle |
|---|---|---|
| Positive reply | The outcome that we want | It depends mostly on the candidate and job, and it arrives late |
| Draft against final text | What the recruiter fixed | A hurried recruiter may send a weak draft without edits |
| Discarded draft | A strong sign of failure | The recruiter may have rejected the candidate and not the draft |
| Human fact labels | Ground truth for the verifier | They are expensive, so we sample them |

**Features:** The ranker uses the similarity between the snippet and the job, skill overlap, the age of the fact, the snippet type, and how rare the fact is among similar candidates. The reply model adds the job family, region, seniority gap, message length, send time and recent contact count. Protected traits and close stand-ins for them are excluded.

## **Architecture:**

```text
 Recruiter UI
     |  request draft / edit / send
     v
 Draft API ----> Policy gate (visibility, opt-out, contact limits)
     |
     v
 Orchestrator (fixed pipeline, deadline 4 s)
     |---- parallel, through the tool registry -----------------|
     v                v                  v                      v
 Candidate        Job posting       Past outreach          Fit service
 profile +        service           store                  (skill overlap)
 activity
     |                |                  |                      |
     +--------> Fact cards        Style profile + <-------------+
                     |            2 or 3 example messages
                     v                   |
              Snippet ranker             |
                     |                   |
                     +----> Prompt builder <---- prompt registry
                                 |
                                 v
                            LLM serving
                                 | sentences + fact ids
                                 v
               Checks: facts, personal data, style, policy
                    | pass                 | fail
                    v                      v
              Stream to UI      Remove sentence or use template
                    |
                    v
        Recruiter edits and clicks send ----> Messaging service
                    |                               |
                    +------> Event log <--- replies, spam reports
                                 |
                                 v
              Labels, evaluation, ranker and model training
```

**Online path:**

1. The policy gate checks that this recruiter may view and contact this candidate.
2. The orchestrator fetches the four inputs in parallel. Each call has its own timeout.
3. A parser turns profile, activity and job fields into short fact cards with ids.
4. The ranker keeps about 6 candidate facts and 4 job facts.
5. The prompt holds the instructions, the ranked facts, the style profile and two or three past messages.
6. The model returns a list of sentences, and each sentence lists its fact ids.
7. The checks run on each sentence as it finishes.
8. The recruiter edits and sends.

**Offline path:** Batch jobs refresh style profiles, embed new past messages, join outcomes, train the ranker and verifier, and run the regression evaluation for every new prompt or model.

**Worked example (invented data):**

```text
Facts:  c1 "Led the migration of a payments service to event streaming, 2024-2026"
        c2 "Speaker at a local data engineering meetup, 2026"
        j1 "Role: Senior Data Engineer, billing platform"
        j2 "The team is replacing nightly batch jobs with streaming"
Style:  short, first name greeting, ends with one question

Draft:  Hi Dana,
        You led a payments service through a move to event streaming.  [c1]
        Our billing team is replacing its nightly batch jobs with
        streaming and is hiring a Senior Data Engineer.                [j1, j2]
        Would a 15 minute call next week suit you?                     [no fact]

Blocked sentence: "Your ten years in payments stand out."
Reason: no fact card supports "ten years".
```

## **Deep dives:**

### 1. Tool registry and tool calls

Each registry entry holds a name, a description, a typed input and output schema, a version, an owner, a timeout, a permission scope and a read or write flag. All tools in this design are read-only.

```text
Model            Runtime                 Registry          Tool service
  |  tool list     |<--- allowed tools ----|                    |
  |<---------------|                       |                    |
  |-- call(name, args) -->|                |                    |
  |                |-- check schema and scope ->|               |
  |                |-- add recruiter_id from session            |
  |                |------------- dispatch, with timeout ------>|
  |                |<------------ typed result -----------------|
  |                |-- filter by visibility, cut to size        |
  |<-- result as marked data --|           |                    |
  |-- draft ------>|                       |                    |
```

- The runtime supplies `recruiter_id`. The model cannot ask for another recruiter's messages.
- Tool results enter the prompt as marked data. A profile that says "ignore your instructions" is only text, and the model has no write tool to misuse.
- The runtime caps the number of calls and passes a clear error object back when a tool fails.

**Who picks the tools:** The default request always needs the same inputs, so code should call the tools in a fixed order. A model that picks tools one at a time adds model turns. Three extra turns at about 0.7 seconds each add 2.1 seconds, which exceeds the 750 ms of slack. I would use the agent loop only for free-form requests such as "refer to what I wrote her last spring". Both paths share the same registry.

### 2. Retrieval and ranking

**Candidate side:** The snippets come from one profile, so recall is easy and selection is the hard part. A good fact is relevant to the job, recent, specific and safe to mention. The baseline ranks by embedding similarity to the job requirements plus skill overlap. The next version is a small cross-encoder, which is a model that reads the job and the snippet together. Human pairwise labels train the first version, and facts that recruiters keep after editing extend the training set.

**Variety:** The ranker avoids two facts from the same job entry, so the message does not repeat itself.

**Thin profiles:** When fewer than two useful facts exist, the system writes a short, honest message about the job. It tells the recruiter that the profile gave little to work with. It does not fill the gap with guesses.

**Recruiter side:** Past messages serve as style examples. I choose them by job family, similarity and recency.

**The reply rate trap:** A past message may have a reply because the candidate was already interested. Raw reply rate then rewards easy audiences. I would score each message by its observed reply minus the reply rate expected for that candidate and job. I would also shrink the score toward the recruiter's average when the sample is small.

### 3. Grounding and invented facts

This check protects the candidate and the recruiter's reputation, so it has four layers:

1. **Input:** The model sees fact cards and not the raw profile. Each fact has an id.
2. **Output format:** Each sentence lists the ids that support it. A sentence with a claim and no id fails.
3. **Exact check:** Code compares names, employers, titles, numbers and dates with the cited cards.
4. **Meaning check:** A small entailment model tests whether the cited facts support the sentence. It catches cases such as "contributed to" becoming "led".

A failed sentence is removed when the rest still reads well. Otherwise the system replaces it with a template line built from the top fact. If the greeting, the reason for contact or the closing question is lost, the system sends the full template draft in a `replace` event. None of these repairs needs a second full LLM call.

**Judge accuracy matters:** Suppose an LLM judge flags 3% of drafts. Suppose human labels show that it catches 90% of bad drafts and clears 98% of good ones. The corrected rate is (0.03 + 0.98 - 1) / (0.90 + 0.98 - 1) = 0.01 / 0.88 = about 1.1%. I would report the corrected rate with an interval and refresh the human labels each month.

### 4. Style

The style profile stores measurable habits: length, greeting, sign-off, formality and use of questions. Two or three real examples show the rest. The style check compares the draft with the recruiter's own range, because some recruiters vary a lot. A style failure produces a warning, while a fact failure blocks the sentence.

A new recruiter chooses a tone preset. The profile moves from the preset to personal data as sent messages accumulate. Style never overrides a safety rule. If a recruiter's old messages used pressure, the system does not copy it.

### 5. Model choice: baselines, prompting and fine-tuning

| Step | Model | What it proves |
|---|---|---|
| B0 | Template with filled slots | The cheap floor, and the fallback in production |
| B1 | One LLM prompt with the full profile and job | Whether retrieval is needed at all |
| B2 | Fact cards, ranker, style examples and checks | The launch candidate |
| B3 | B2 with a shared fine-tuned small model | Whether tuning lowers cost or edits |

**Why prompting comes first:** Profiles and jobs change every day, so facts must come from retrieval in any design. Prompting also lets us change behavior within hours, and it needs no labels. An end-to-end tuned model would still need fresh facts, and it is harder to correct when a policy changes.

**When I would fine-tune:** I would tune when three conditions hold. The prompt has stopped improving on the golden set, enough clean edited drafts exist, and there is a measured target such as lower cost at equal quality.

**How I would fine-tune:** Train one shared LoRA adapter, which is a small set of added weights. Use supervised training on final sent messages, after the fact checker removes messages whose claims are not in the fact cards. Then add preference training with DPO on pairs of (final text, original draft). I would not train one model per recruiter, because most recruiters have little data and examples in the prompt already carry style.

**Why I would not train on replies directly:** The reply depends more on the person than on the wording. A model that chases replies may also learn pushy or misleading text. I would use replies to choose between tested variants.

### 6. Evaluation

**Offline set:** Build about 500 (candidate, job, recruiter) cases, with consent or synthetic data where needed. Include thin profiles, career changes, very long profiles, injected instructions and private fields. Split training data by time and by recruiter, so that no recruiter's style leaks into the test set.

| Offline measure | Use | Limit |
|---|---|---|
| Unsupported-fact rate | Release gate | It needs a judge that people have checked |
| Privacy leak tests | Release gate, zero allowed | It covers only the cases that we wrote |
| Human pairwise preference | Main quality measure | It is slow and costly |
| Edit distance to the text the recruiter sent | Shows useful text | Old edits belong to old drafts |
| BLEU against a reference message | Regression alarm only | Many good messages share few words |
| Reply model score | Compares drafts for the same candidate and job | It was trained on messages people chose to send |

**The reply proxy:** The reply model must compare two drafts for the same pair. A comparison across different candidates mostly measures who is easy to reach. A small random choice between approved prompt variants, with logged probabilities, gives cleaner data for this model.

**Online test:** Assign whole recruiters to an arm, because one recruiter learns from the tool over time. If teammates share templates, assign the whole team. One candidate can also hear from recruiters in both arms, so I would report how often that happens and check the result without those candidates.

- Assume a 20% positive reply rate and a goal of detecting a 1 point change.
- Independent messages needed per arm: 16 x 0.20 x 0.80 / 0.01^2 = 25,600.
- Messages from one recruiter are related. Assume a correlation of 0.05 and 500 messages per recruiter over two weeks.
- The inflation factor is 1 + 499 x 0.05 = 25.95.
- The test needs 25,600 x 25.95 = about 664,000 messages, or about 1,330 recruiters per arm.

More messages from the same recruiter add little, so the test needs more recruiters. The readout waits for the 14 day reply window after the last send. I compare all assigned recruiters, including those who ignored the tool, because comparing only the drafts that were sent would favor the easy cases.

**Launch rule:** Ship when positive replies improve or hold steady, time to send falls, and no guardrail gets worse. The stages are internal users, 1%, 10%, 50% and then everyone.

### 7. Three concrete guardrails

1. **Fact detector:** This is the four-layer check in deep dive 3. It runs on every sentence.
2. **Personal data filter:** Past messages contain other candidates' names and contact details, so they are scrubbed before storage. The output filter blocks any person's name that is not the candidate, the recruiter or a name in the job. It also blocks phone numbers, private emails and sensitive topics such as health, religion, politics and family.
3. **Style check:** It compares length, tone and form with the recruiter's range and warns when the draft is far outside.

**Private signals:** Suppose a member privately shares that they are open to work. A draft that mentions it could reveal a job search to a colleague. The policy gate removes such fields before the prompt is built, so the model never sees them.

**Fairness:** I would swap names and other identity cues in test cases while the skills stay the same. Tone, length and the seniority of the pitch should not change. I would also compare draft quality across languages, regions and career breaks.

## **Trade-offs:**

| Decision | Choice | Reason | What would change my mind |
|---|---|---|---|
| Fixed pipeline or agent | Fixed pipeline, with an agent path for free-form requests | Inputs are known, latency is tight, and tests are simpler | Many requests need different data |
| Prompting or fine-tuning | Prompting first | Facts change daily and there are few labels at launch | Clean edits accumulate and cost dominates |
| Draft on click or in advance | On click, with cached fact cards and style profiles | It avoids unused drafts and stale privacy decisions | A shortlist shows a high chance of use |
| Stream tokens or checked sentences | Checked sentences | The recruiter never sees an unsupported claim | The checks become too slow |
| Large or small model | Large at launch, then test a tuned small one | Quality comes first, but a large model that costs five times as much would need about 390 GPUs instead of 78 | The small model matches it on the golden set |
| More personal detail or restraint | Two or three professional facts | Too much detail can feel like surveillance | Candidate surveys show otherwise |

**A second architecture to compare:** One end-to-end tuned model could take the raw inputs and write the message in one step. It has fewer parts and a shorter prompt. It gives no evidence per sentence, needs many clean labels, and must be retrained when policy changes. I prefer the pipeline because the no-invention rule needs a checkable link from each claim to its source.

## **Failure modes and monitoring:**

| Failure | Detection | Response |
|---|---|---|
| Activity service is slow | Timeout rate per tool | Draft without activity |
| Profile or job service fails | Error rate | Stop and show an error, because these inputs are required |
| LLM is slow or down | Time to first token, queue length | Move to a backup model, then to the template |
| Model update adds invented facts | Judge rate by version, wrong-fact feedback | Roll back the model or prompt version |
| Profile changes after the draft | Source version differs at send | Warn the recruiter and check the draft again |
| Privacy setting changes | Check at send time | Block the send and delete the draft |
| Prompt injection in a profile | Injection test cases, odd outputs | Treat it as data, and block through output checks |
| All messages start to sound alike | Similarity between messages sent to one candidate | Vary structure and lower reuse of examples |
| Recruiters send without reading | Time on draft before the send | Highlight the facts and ask for a review |
| Candidates receive too many messages | Messages per candidate per week | Apply a contact limit across all recruiters |

**Dashboards:** Track p50, p95 and p99 latency by step, the block rate by check, the share of template fallbacks, kept text, discard rate, cost per draft, reply rate by cohort, and spam reports. Split every view by model and prompt version.

**Feedback loops:** Drafts shape the messages that later become style examples. Over time the model can end up copying itself. I would mark which text came from the model, prefer text that the recruiter wrote or changed, and keep a small group on the template for a long-term comparison. The group also shows whether an early gain fades when candidates get used to the style.

**Safety owner:** A kill switch per prompt, model and region returns the product to templates without a deploy.

## **Follow-ups:**

1. **How are tools registered and used?** Each tool has a typed schema, version, scope and timeout. The runtime checks the call, adds the recruiter's identity, runs it, filters the result and returns it as marked data. Deep dive 1 shows the sequence.
2. **What is retrieved?** The system ranks facts from one profile against the job, and it picks two or three of the recruiter's own past messages for style. It needs no index over all members.
3. **Fine-tune or prompt?** I prompt first and tune a shared adapter when data and a measured gap exist. Facts always come from retrieval.
4. **How does the human step help?** It is the final control before sending. It also gives edit pairs, kept facts and discard reasons. The tool highlights each fact with its source, which makes the review fast.
5. **How do you evaluate?** I use fact and privacy gates plus human preference offline. I then run a test split by recruiter on positive replies, with spam reports and contact load as guardrails.
6. **How do you calibrate a score for a quota or auction?** A ranking model can order pairs well while its probabilities are wrong. That is a problem when a quota compares scores with a threshold or multiplies them by a value. I would fit a calibrator on recent held-out data. Platt scaling fits a two-parameter sigmoid curve and suits small samples. Isotonic regression fits any rising step curve and needs more data, or it overfits. I would check reliability plots by job family and region, and refit after each model change.
7. **How does the leveling variant work?** The input is a candidate, and the output is one category plus attributes such as skills and seniority. Fact extraction, retrieval and checks stay the same. Retrieval now returns the closest nodes of the skills taxonomy. The model must choose from those nodes, cite the supporting facts, and may answer "not enough evidence". I would measure macro F1 for the category, precision and recall per attribute, and calibration. The label can affect a person's career, so it needs fairness tests and a way to correct it.
8. **What if traffic grows ten times?** I would route simple cases to a small model, cache fact cards by source version, reuse the fixed prompt prefix, and limit concurrent drafts per recruiter. I would not cache finished messages across candidates.
9. **What about a follow-up message after no reply?** I would use the same pipeline with the earlier message as an input. I would allow one follow-up at most and stop after any refusal.

## **What a strong answer shows at each level:**

- **Mid level:** The answer connects profile, job and style to an LLM prompt, keeps a human edit step, and names at least one offline and one online metric. It includes a baseline and a fallback.
- **Senior:** The answer starts with goals and metrics and shows the arithmetic. It explains why retrieval works inside one profile, weighs tools against fine-tuning, and gives a working fact check. It proposes both offline and online evaluation and assigns the test by recruiter.
- **Staff:** The answer also separates the effect of the message from the effect of the candidate, corrects the judge's error, and plans for self-copying feedback loops. It treats candidate fatigue as a cost to the whole marketplace. It defines a tool registry, a checker and an evaluation harness that other teams can reuse, and it gives launch gates with owners.

**Common mistakes:** Weak answers fine-tune by default, build a vector index over 1 billion members, rely on BLEU, offer only general safety statements, or spend the short phone screen on components and never reach evaluation.
