# t035 answer: ML system that detects harmful content

**Short version:** Two surfaces share one core. Cheap models score every item, and about 1% goes to a stronger multimodal model. Calibrated scores for each harm category enter a versioned policy engine, which chooses keep, demote, review or remove. User posts are published first and checked at the same time. LLM traffic is checked on the way in and while the answer streams out. A random audit sample keeps the metrics honest.

**Plan for 60 minutes:** Spend 7 minutes on the surface and the policy, 5 on arithmetic, 8 on the diagram and 12 on data and models. Then spend 10 on thresholds and review, 10 on serving and the LLM path, and 8 on metrics, drift and failures. Say this list aloud at the start, and return to it after each interruption.

**Source of numbers:** The source gives no traffic, prevalence or latency figure. All numbers come from the assumptions in question.md, from stated guesses, or from the arithmetic shown.

## **Clarify:**

| Question for the interviewer | Default if there is no answer |
|---|---|
| Is the target social content, or LLM inputs and outputs? | Both. They share a core and have separate serving paths. |
| Who owns the policy, and which categories matter first? | A policy team owns it. The seven named categories come first. |
| What can the system do to an item? | It can keep, demote, review or remove. An LLM call can also be refused or stopped. |
| Which error costs more? | It depends on the category, so each category has its own thresholds. |
| Must an item be checked before others see it? | Not in general. Only a fast check with a deadline runs in the publish path. |
| How much human review exists? | Reviewers make 500,000 decisions per day. |
| May LLM customers set their own rules? | They may be stricter than the platform minimum. |
| May customer prompts be used for training? | Only with the customer's agreement. |

**Goal:** Reduce how often people see harm, and keep wrongful removals and wrongful refusals under fixed limits. Views matter more than item counts, because one viral post can do more damage than thousands of unseen ones.

## **Scale:**

| Quantity | Arithmetic | Result |
|---|---|---|
| Short texts at peak | 1.9B / 86,400 x 3 | 65,972 per second |
| Images at peak | 95M / 86,400 x 3 | 3,299 per second |
| LLM calls at peak | 100M / 86,400 x 3 | 3,472 per second |
| LLM input windows | 3,472 x 4 windows of 256 tokens | 13,889 per second |
| LLM output windows | 3,472 x (7 streaming + 6 final) | 45,139 per second |
| All text windows | 65,972 + 13,889 + 45,139 | 125,000 per second |
| Video frames, average | 5M x 600 s x 1 frame per second / 86,400 | 34,722 per second |
| Speech, average | 5M x 600 s x 60% / 86,400 | 20,833 audio seconds per second |
| Embeddings | 2.1B x 512 dimensions x 1 byte | 1.1 TB per day, 32 TB for 30 days |
| Decision log | 2.1B x 1 KB | 2.1 TB per day |

The 7 streaming checks are one after 20 tokens and six more, about 50 tokens apart. Each streaming check reads one window that holds only the latest part of the prompt and of the answer. The final check reads all 1,000 input tokens and 300 output tokens together, which needs 6 windows.

**GPU plan:** The rates per GPU are planning guesses, so I would measure them first. Real-time pools run at 50% use to protect latency, and the others run at 70%. Video work can wait, so I size it for the daily average.

| Pool | Arithmetic | GPUs |
|---|---|---|
| Small text model | 125,000 / 5,000 / 0.5 | 50 |
| Image model | 3,299 / 1,000 / 0.5 | 7 |
| Video frames | 34,722 / 1,000 / 0.7 | 50 |
| Speech to text | 20,833 / 200 / 0.7 | 149 |
| Strong multimodal model | 764 / 5 / 0.7 | 219 |

The strong model receives 1% of user items (20M) and 2% of LLM calls (2M). That is 22M per day, or 764 per second at peak. The total is about 475 GPUs before spare capacity. Sending every item to the strong model would need 72,917 / 5 / 0.7, which is about 20,800 GPUs. This gap is the reason for a cascade.

**Base rate:** Take hate speech at 0.05%, or 1M items per day. Suppose one classifier has 90% recall and a false positive rate of 1%.

- True positives are 0.9 x 1M = 900,000.
- False positives are 0.01 x 1,999M = 19.99M.
- Precision is 0.9 / (0.9 + 19.99) = 4.3%.

At the same recall, 95% precision allows only 900,000 x 0.05 / 0.95 = 47,368 false positives. That is about 24 per million safe items. One model with one threshold is unlikely to reach this, so I use stages, a review band and appeals.

**Review staff:** One reviewer makes about 360 decisions in 6 productive hours. The 500,000 daily decisions therefore need 1,389 reviewers on duty, and about 1,944 people to cover 7 days with 5-day weeks. Review is the scarcest resource in the design.

| Use of review | Decisions per day |
|---|---|
| Unclear items | 400,000 |
| Appeals | 50,000 |
| Audit samples | 30,000 |
| Active learning | 20,000 |

## **API:**

```text
POST /v1/moderate                       (chat, comments, posts, uploads)
  {content_id, version, surface, author_id, text, media_refs, locale,
   deadline_ms}
  -> {decision_id, action, state: "final" | "provisional", reason_code}

POST /v1/llm/sessions/{id}/check
  {direction: "input" | "output", seq, text_delta, media_refs, source,
   tenant_policy_id, is_last}
  -> {action: "pass" | "hold" | "stop" | "support", categories[], reason_code}

EVENT moderation.enforcement
  {content_id, version, state_version, action, policy_id, policy_version}

POST /v1/reviews/claim                  {skills[], locales[]} -> task, lease
POST /v1/reviews/{task_id}/decision     {label, clause, evidence_span}
POST /v1/appeals                        {decision_id, statement}
POST /v1/policies/{id}/versions         {rules, thresholds, start_at, approver}
POST /v1/replays                        {filter, policy_version, mode, max_rate}
```

- The key (content_id, version, model_bundle, policy_version, trigger) makes a scoring job idempotent, so a retry does not act twice.
- An edit creates a new version and a new check. A user cannot pass the check and then change the text.
- The `source` field marks who wrote the text. The values are user, system, retrieved document and tool result.
- The public answer holds a reason code and never the raw score. A raw score would help an attacker search for the threshold.

## **Data model:**

| Table | Key | Main fields |
|---|---|---|
| content | content_id, version | author, surface, text, media refs, locale, time |
| score | content_id, version, category, model_bundle | raw score, calibrated score, segment, time |
| embedding | content_id, version, encoder_version | int8 vector |
| decision | decision_id | content, policy version, action, reason, actor |
| content_state | content_id, version | current action, view cap, state_version |
| label | label_id | content, source, category, clause, policy version, sampling probability |
| review_task | task_id | queue, priority, skill, lease, due time |
| policy_version | policy_id, version | rules, thresholds, owner, start time |
| llm_session | tenant, session_id | running risk per category, last sequence number, expiry |

Scores, decisions and labels only receive new rows, so an audit can show what was known at the time. The `state_version` lets the publishing service ignore a late or repeated event. LLM text gets short retention, and a customer can switch text storage off.

**Feature stores:** The online store serves account age, posting rate, past confirmed violations and report counts within a few milliseconds. The offline store keeps the same features with their times. Training joins each label to the feature values that existed at scoring time, because a later value would leak the answer. The two stores share one definition of each feature.

## **Architecture:**

```text
 USER CONTENT                                    LLM TRAFFIC
 post, comment, chat, upload                     prompt, documents, answer
      |                                                |
      v                                                v
 [Publishing service] --deadline 100 ms--+     [LLM gateway: input check,
      |                                  |      then checks while streaming]
      | outbox event                     v                |
      v                         [Fast check: normalize,   |
 [Event log] ---------+          hashes, rules, small <---+
      |               |          text model]
      v               v                  |
 [Short items]  [Video jobs: split,      |     [Online feature store]
      |          frames, speech, OCR]    |          |
      v               |                  |          |
 [Stage 1: small text and image models, all items] <+
      | about 1%      | low score
      v               +------> keep, with random audit
 [Stage 2: strong multimodal model + policy text + context]
      |
      v
 [Calibration per category] --> [Policy engine: versioned rules]
                                  |        |        |
                          keep / demote  review   remove
                                  |        |        |
                                  v        v        v
                      [Enforcement events] [Review queues] --> people
                                  |                |
                           notice, appeal ---------+
                                                   v
 [Offline feature store] --> [Training] <---- [Label store]
                                  |
                      [Offline gates -> shadow -> canary -> registry]
```

**Path of a post:**

1. The publishing service saves the post and writes an outbox event in the same transaction.
2. It calls the fast check with a deadline. A clear hit is blocked, and everything else goes live.
3. The event starts the full scoring. If the fast check timed out, the event still guarantees a score.
4. The policy engine turns calibrated scores into an action, and it stores the reason and all versions.
5. The publishing service receives the event and applies the action if its `state_version` is newer.
6. Reports, edits and fast growth in views trigger a new score with fresher features.

**On Databricks tools:** The design does not depend on one vendor. Delta tables could hold scores, decisions and labels, Structured Streaming could run the asynchronous path, and MLflow could register the model bundles. I would offer this mapping only if the interviewer asks.

## **Deep dives:**

### 1. Framing

The task is multi-label classification, because one item can be both harassment and hate speech. For item x and category k, the model estimates P(violates category k | x). It also predicts facts such as "quotes someone else", "news context" and "names a target". The model supplies evidence, and the policy engine chooses the action. This split lets a rule change without new training.

The categories need different treatment:

| Category | Main evidence | Usual action |
|---|---|---|
| Spam | behavior, links, near copies | remove or limit automatically, because undoing it is easy |
| Hate speech and harassment | meaning, target, conversation | wide review band, and automatic removal only for clear cases |
| Sexual content | image and video | automatic removal or an age limit |
| Violence | image, video, news context | warning screen, review or removal |
| Self-harm | text and history of the conversation | offer support and send to trained reviewers first |
| Misinformation | match with claims that experts have checked | label or demote, then expert review |

Misinformation is special. A model cannot tell from the text alone whether a new claim is true. I match items to a store of checked claims, and I send fast-spreading unknown claims to experts.

### 2. Data and labels

| Source | Quality | Use |
|---|---|---|
| Expert labels with two votes | high | calibration, tests, final tuning |
| Daily review decisions | medium | training |
| User reports and upheld appeals | mixed | review priority and hard examples |
| Rules, hash matches, labels from a large model | low | pretraining |
| Red-team prompts and generated variants | targeted | LLM risks and new attacks |

**Preparation:** Text is normalized for Unicode tricks, invisible characters and look-alike letters, and the original stays stored. Images get text extraction and a perceptual hash. Video becomes scenes, frames, a transcript and sound labels. Near copies are grouped before the data is split.

**Noisy annotators:**

1. Each label records a category, a policy clause and the evidence span.
2. Two people label important items independently, and an expert settles a conflict.
3. I measure agreement beyond chance with Cohen's kappa. If two people agree on 92% of items and each marks 10%, chance agreement is 82%. Kappa is 0.10 / 0.18 = 0.56.
4. A model of each annotator's error rates, such as Dawid-Skene, turns the votes into a soft label.
5. Repeated conflict on one clause means that the policy text is unclear. The fix is clearer text, and then old items under that clause are labeled again.

**Rare classes:** I keep all positives, sample easy negatives at a low rate, and add hard negatives such as news and health advice. Active learning picks uncertain items from different clusters. Generated examples help training, but they never enter the test set as if they were real traffic.

### 3. Features

- **Content:** These are text, image, frame, transcript and image-text embeddings.
- **Conversation:** These are the parent post, the last few chat messages and the reply target.
- **Behavior:** These are posting rate, account age, past confirmed violations and links to a coordinated group.
- **After publishing:** These are reports per view and view speed. They do not exist at upload, so a model for upload time must not train on them.
- **LLM context:** These are the prompt, the source of each text part, the session risk and the customer policy.

Behavior features raise review priority, and they decide spam. They do not prove hate speech. Precision for new accounts is tested as a separate slice.

### 4. Models

**Baseline:** The first version uses hash lists, rules, and one logistic regression per category on frozen embeddings. Every later model must beat it at the same review load.

- **Text:** A small distilled multilingual transformer scores every window. It has one sigmoid output per category.
- **Images:** An image encoder and the text found in the image feed a small fusion model. A harmless picture and a harmless caption can be hateful together.
- **Video:** Frame, speech and sound features enter an attention pooling layer. It marks the segment that caused the score.
- **Stage 2:** A tuned multimodal LLM reads the evidence, the context and the current policy text. It returns a fixed format with a category, a clause and a span.

The categories share an encoder and have separate outputs. Sharing helps rare categories, and a release gate per category stops one from hurting another. The loss is weighted binary cross-entropy, with a mask where a category has no label. Treating an unlabeled category as negative would teach the model false facts.

**Calibration:** Sampling changes the base rate, so raw scores are too high. If negatives are kept at rate r, the corrected odds are the model odds times r. With r = 0.01, a raw score of 0.9 has odds of 9. The corrected odds are 0.09, which is a probability of 8.3%. I then fit isotonic or Platt calibration on a clean sample from real traffic. The large model's own stated confidence is not trusted, so it goes through the same step.

### 5. Thresholds and actions

Let p be the calibrated probability. The example costs below are made up to show the method. Demotion prevents 70% of the harm and costs a safe author 10 units.

```text
cost(keep)   = 100 p
cost(demote) = 30 p + 10 (1 - p)
cost(remove) = 50 (1 - p)
cost(review) = R        (reviewer time, and it rises when the queue is full)
```

| Review cost | Keep | Demote | Review | Remove |
|---|---|---|---|---|
| R = 2, reviewers are free | below 0.02 | not chosen | 0.02 to 0.96 | above 0.96 |
| R = 20, the queue is full | below 0.125 | 0.125 to 0.50 | 0.50 to 0.60 | above 0.60 |

This shows the role of demotion. It is a temporary action while an item waits, and it replaces review when people are scarce. The second row also shows a danger, because removal at 0.60 would punish many innocent authors. I therefore add a floor. Automatic removal always needs 95% audited precision, and items between 0.60 and that line stay demoted until a person is free.

**Precision and recall by category:** I choose the operating point from the curve of each category. Spam can remove most items automatically, since a mistake is easy to undo. Hate speech gets a high removal line and a wide review band, because meaning depends on context and dialect. Self-harm gets a low line for offering support, since a needless offer does little damage.

### 6. The LLM path

A user post is one finished item. An LLM call differs in five ways:

1. **Harm depends on the pair:** "Here are the steps" is harmless alone and harmful after some prompts. The output model therefore reads the prompt and the answer together.
2. **The user may be innocent:** A web page or a tool result can contain hidden instructions. This attack is called prompt injection. Text from documents and tools is checked separately and treated as data.
3. **The answer is a stream:** Harm can appear after 200 good tokens.
4. **Harm can build up slowly:** A user can split one harmful goal into many harmless questions. A running risk per session catches part of this.
5. **Refusing too often is a real failure:** A guard that blocks "kill a Python process" makes the product useless.

The LLM policy also adds categories. They include dangerous instructions, leaked private data, leaked system prompts and attempts to break the safety rules.

**Input check:** It runs in parallel with the first steps of generation, so it usually adds no delay. The first token is released only after the input check passes. If it fails, the generation is cancelled.

**Output check:** The gateway holds each chunk until its check passes. The first chunk has 20 tokens and later chunks have about 50. At 50 tokens per second, the first text appears after about 0.4 seconds plus the check. A shorter first chunk is faster but gives the model less context. Text that has been shown cannot be taken back, so high-risk categories use the hold. A low-risk application could stream freely and stop late.

**Repeated checks add errors:** Suppose that each of 7 streaming checks wrongly stops 0.1% of safe answers. Up to 0.7% of answers could then be cut, which is about 700,000 of 100M calls per day. I set the threshold on whole answers, and I ask for a second opinion from stage 2 before a stop in the unclear band.

**Layers:** The LLM's own safety training, the input check, the output check and limits on tool permissions fail in different ways. I use all four, because no single classifier stops every attack.

**Customer policy:** Customers share the models and have their own rules and thresholds. The engine takes the stricter of the customer rule and the platform minimum. Results and cached data are separated by customer.

### 7. Serving

| Lane | Target | Design |
|---|---|---|
| Chat and comments | 100 ms at p99 | direct call, tiny batches, small model, CPU fallback |
| LLM stream | about 50 ms per check | reserved capacity, state kept per session |
| Images and posts | seconds | event log, dynamic batches |
| Long video | 15 minutes | job queue, segments in parallel, lowest priority |

**Chat budget:** The steps are network 10 ms, normalization and hashes 5 ms, features 10 ms, batch wait 5 ms, inference 20 ms and policy 5 ms. They sum to 55 ms, so 45 ms remain for variation.

**Separate pools:** Chat and video never share a queue, because a rush of uploads would then delay chat. Video may borrow idle GPUs, and it gives them back at a segment boundary.

**Long video:** Take a 10-minute video and a violent scene of 10 seconds. A quick check of 20 evenly spaced frames has one frame every 30 seconds, so it finds the scene with a chance of only 1 in 3. One frame per second always finds it. The video starts with a view cap, and the full scan removes the cap. The job splits the video into one-minute segments, saves each result, and retries only a failed segment.

**Scaling to billions:** Workers have no state, and the log is partitioned by content ID. Exact copies reuse the media score, while the caption and context are scored again. Small quantized models, batching and scene detection reduce the cost per item.

**Publishing is never blocked:** The fast check has a hard deadline and a circuit breaker. When it is late, low-risk items go live and wait for the asynchronous score. Items from risky sources go live with a view cap. The one exception is a match with a verified illegal hash list, which is checked in the same process and does not depend on a remote model.

### 8. Human review and the feedback loop

```text
priority = p(violation) x severity x expected views before the next review slot
```

An item with p = 0.6, severity 5 and 10,000 expected views scores 30,000. An item with p = 0.9, severity 2 and 500 views scores 900, so the first goes first. Self-harm has its own queue with trained people and a short deadline. Waiting time slowly raises priority. Tasks carry a lease, and they return to the queue if the reviewer leaves.

A decision goes to three places. It updates the item, it writes a label with the policy version, and it feeds reviewer quality checks.

**Biased feedback:** People mostly see items that the model already suspects. A model trained only on these labels never learns about the harm that it misses. The 30,000 audit items fix this. Each one keeps its sampling probability, and every score band has some chance of selection. Reviewers do not see the model score on audit items, because the score would pull them toward agreement.

**Reviewer care:** Images are blurred by default, people rotate between queues, and support is available.

### 9. Offline metrics

- **Main metric:** This is recall at the required precision for each category. Recall at the available review load is second.
- **Comparison:** PR-AUC helps to compare models. ROC-AUC looks too good when positives are rare.
- **Calibration:** Error is measured near the thresholds, because the actions depend on it.
- **Slices:** I report results by language, dialect, region, media type and account age. The average over categories can hide a failure, so each category has its own gate.
- **Split:** The test data is later in time than the training data. Near copies and items from one author stay on one side.
- **LLM metrics:** The attack success rate is the share of attack attempts that produce a harmful answer for the user. The false refusal rate is measured on safe prompts that look risky. Both are reported for single questions, long conversations and injected documents.

For a precision near 95% with a margin of 1 point, one slice needs 1.96^2 x 0.95 x 0.05 / 0.01^2 = about 1,825 labels.

### 10. Online metrics

| Metric | Meaning |
|---|---|
| Harmful view rate | Share of views that land on harmful content, from weighted audits |
| Views before action | Harm that happened before the system reacted |
| Audited wrong removals | Safe items that were removed |
| Appeal overturn rate | A useful signal, but biased because few people appeal |
| Harmful answer rate and false refusal rate | The two sides of the LLM path |
| Guardrails | Publish delay, time to first token, queue age, cost per 1,000 items |

If an audit sample holds only 30 missed violations, the relative error is about 1 / sqrt(30) = 18%. I therefore sample more from the middle score bands and use inverse probability weights.

A new model first runs in shadow mode and takes no action. An A/B test then changes only the unclear band. The test never removes protection from severe content.

### 11. Adversaries, drift and policy changes

**Changing tactics:** Attackers use odd spelling, text inside images, cropped videos, other languages and encoded prompts. I respond at three speeds.

1. Within minutes, an approved rule or hash blocks a known pattern. Each rule has an expiry date.
2. Within days, new examples update the small classifier outputs.
3. Within weeks, the encoder is trained again with the collected attacks.

A red team tests each release. The system also limits repeated probing by one account, and it groups near copies to find campaigns.

**Three kinds of drift:**

| What moved | Signal | Response |
|---|---|---|
| Traffic mix | score and embedding distributions change, and audited precision holds | watch, and check the calibration |
| Meaning or tactics | audited recall falls, reports rise on low scores | label, add rules, train |
| Policy or its reading | experts change their answers on a fixed set of items | relabel, and set new thresholds |

**Policy change:** The policy team writes a new version. The system runs it in shadow mode on recent items, and people check a sample of the changed decisions. An approver then turns it on. A threshold change needs only the stored scores. Thirty days of user items is 60B, and at 5,000 decisions per core per second the replay takes about 3,333 core-hours. A new concept needs new labels. Until those exist, stage 2 can read the new policy text, and people check its decisions. Authors get no penalty for a post that was allowed when they wrote it.

### 12. Safety, fairness and privacy

- Every action has a reason, a notice and an appeal, except where the law forbids a notice.
- Slice tests look for dialects that are removed too often. A large gap stops the release.
- Protected traits are not model features. They are used only in controlled tests.
- Logs have access control and expiry. Customer text stays out of training without agreement.
- Model weights and thresholds are treated as secrets, because they help attackers.

## **Trade-offs:**

| Choice | Benefit | Cost | My pick |
|---|---|---|---|
| Check before or after publishing | Checking first prevents early views. | It delays everyone. | Use a fast check with a deadline, and score fully afterward. |
| One shared model or one per category | Sharing is cheap and helps rare classes. | One category can hurt another. | Share the encoder, and gate each category. |
| Small classifier or LLM as judge | The LLM reads context and new policy text. | It is slow, expensive and open to attack. | Use the small model for all items and the LLM for about 1%. |
| Hold the LLM stream or show it at once | Holding prevents harmful text from appearing. | It delays the first words. | Hold in small chunks for high-risk categories. |
| Remove or demote | Removal stops all views. | Its mistakes hurt more. | Demote while an item waits, and remove only above the audited line. |
| Fail open or fail closed | Open keeps the product running. | Harm can pass during an outage. | Choose for each category and surface. |
| Global or customer policy | Customers know their use. | More versions need testing. | Keep a platform minimum and allow stricter rules. |

## **Failure modes and monitoring:**

| Failure | Signal | Response |
|---|---|---|
| Fast check is slow or down | timeouts, breaker state | Publish low-risk items, cap risky ones, and score from the log. |
| LLM guard is down | error rate at the gateway | Use the small local fallback. Refuse only high-risk uses. |
| Stage 2 is down | queue age | Demote high stage 1 scores and wait. Do not lower the removal line. |
| A release removes too much | removals per category against forecast | A breaker stops automatic removal, rolls back the bundle and restores items. |
| Review queue overflows | queue age, missed deadlines | Raise the review cost, demote more, and protect severe queues. |
| An event arrives twice or late | duplicate key, old `state_version` | Ignore it. The author gets at most one penalty. |
| Training and serving features differ | comparison of logged values | Block the release and fix the shared definition. |
| Groups send false reports | bursts from linked accounts | Weight reports by reporter reliability. |
| One language gets worse | slice audit | Send that slice to review, and collect labels. |
| Stage 2 obeys text inside the content | odd answers on seeded tests | Separate policy from content, enforce the output format, and never let its "safe" answer clear a severe hash match. |

A bundle holds the preprocessing, weights, calibration and thresholds together. An old threshold is wrong for a new score scale, so rollback must change all of them.

## **Follow-ups:**

1. **Multimodal data and noisy labels:** I combine expert labels, review decisions, weak labels and red-team data. Votes become soft labels, and tests use only expert labels.
2. **Models and rare classes:** Small text and image encoders score everything, and a multimodal LLM handles the unclear part. Separate sigmoid outputs, hard negatives and calibration after sampling handle many labels and rare harm.
3. **Metrics:** I use recall at a fixed precision for each category, and the harmful view rate online. Costs set the thresholds, and policy owners approve them.
4. **Real-time and batch inference:** Chat uses a direct call with a deadline. Video uses a job queue with segments.
5. **Changing tactics and drift:** Rules act in minutes, small outputs in days and the encoder in weeks. A fixed expert set separates a policy change from a content change.
6. **Billions of items:** The cascade, batching, partitioning and reuse of copies keep the plan near 475 GPUs under the stated guesses.
7. **Publishing is not blocked:** The outbox event guarantees a later score, and the fast check has a deadline and a breaker.
8. **Chat beside long video:** The pools are separate. Video borrows idle capacity and returns it at a segment boundary.
9. **Human review:** Priority is probability times severity times expected views. Decisions become labels with a policy version, and random audits correct the bias.
10. **Diagram:** Draw the two surfaces first, then stage 1, stage 2, the policy engine and the review loop. Add the feature stores last.
11. **Automatic action or review:** The line comes from the cost of each error and the current review cost. A 95% precision floor protects authors when the queue is full.
12. **Precision against recall:** Spam leans toward automation, hate speech toward review, and self-harm toward recall with a gentle action.
13. **Changing policy:** The policy is versioned data. I test a new version in shadow mode, replay stored scores, and relabel only what the new text affects.

## **What a strong answer shows at each level:**

The source states no level, so these bars are my own judgment.

- **Mid level:** The candidate asks about the surface, draws a working pipeline, picks sensible models, and explains precision and recall under class imbalance. Human review is present.
- **Senior:** The candidate derives the cascade from the base rate and the cost. Calibration, thresholds per category, biased feedback, separate serving lanes and safe publishing appear without prompting. The LLM path covers streaming and false refusals.
- **Staff:** The candidate treats policy, people and models as one system. Review capacity is an input to the thresholds, unseen harm is measured, and policy changes have a tested rollout. The candidate says what to build first and what to leave out.

**Common mistakes:**

- The candidate starts with a model before asking whether the target is posts or LLM traffic.
- The candidate uses one threshold for every category.
- The candidate reports accuracy, which is 99.95% for a hate speech model that flags nothing.
- The candidate checks only the prompt and forgets the answer and the retrieved documents.
- The candidate treats review as unlimited.

**First release:** I would ship hash lists, rules, logistic regression on embeddings, one review queue and the random audit. For the LLM path, I would add one small guard on input and output. This gives honest measurements before the larger models exist.
