# u085 answer: Where ML and LLMs help in a task and evidence workflow

**Short version:** I split the flow into three jobs and keep them apart. An LLM **generates** a structured task and the driver's checklist. Rules and vision models **verify** the evidence. A small policy layer **decides**, and it uses calibrated risk, the value of the task and human reviewers. The task record from intake is the contract for all three. I would build evidence checking first, because human review is the largest cost and a wrong acceptance hurts the customer directly.

**Plan for 15 minutes:** Spend 2 minutes on scope and the goal, 2 on the flow, 6 on the three stages, 4 on the evidence deep dive and 1 on what to build first. The sections below hold more than fits, so that you can answer follow-ups.

**The sentence to say aloud:** "The LLM can write and it can point at evidence, but it never makes the final compliance decision alone."

## **Clarify:**

| Question | Answer that I assume |
|---|---|
| What does the business want most? | It wants more tasks finished correctly the first time, at a lower cost per task. |
| Who is hurt by an error? | A wrong acceptance hurts the customer. A wrong rejection takes pay from an honest driver. |
| Are tasks one-off or in large batches? | Both exist. A batch shares one template. |
| Is evidence captured in our app? | Yes, by default. |
| How fast must a decision be? | Quality feedback takes about 2 seconds, while the driver is still on site. The final decision may take minutes. |
| Do we have past reviewer decisions? | I assume some exist, and I cover a launch without them. |

**Framing as ML problems:**

| Stage | ML problem | Output |
|---|---|---|
| Intake | information extraction, missing-field detection, risk classification | a typed task record with a confidence per field |
| Guidance | grounded generation and translation | ordered steps and an evidence checklist |
| Evidence | multimodal classification, matching against a checklist, anomaly detection | a result per checklist item, a quality score, a fraud score |
| Decision | cost-sensitive decision with a human option | accept, resubmit, review or reject |

**Where I do not use ML:** Payment, deadlines, access rights, the list of banned tasks and required-file checks stay as plain code. They are exact, cheap and easy to explain.

## **Scale:**

All inputs are my assumptions. I would ask for real numbers.

**Traffic:**

- 1M tasks per day / 86,400 s = 11.6 per second on average, or about 46 per second at a 4x peak.
- Photos are 4 x 3 MB = 12 MB per task. Video adds 10% x 30 MB = 3 MB. The total is 15 MB per task, or **15 TB per day**.
- Peak upload is 15 TB / 86,400 s x 4 = about 700 MB/s, so clients upload straight to object storage.
- Keeping evidence for 90 days takes 15 TB x 90 = 1.35 PB.

**Vision models:**

- Each video gives 10 sampled frames. The daily load is 4M photos + 100,000 x 10 frames = 5M images.
- That is 58 images per second on average and 231 at peak.
- If one GPU handles 200 small-model images per second and we run it at 50% load, we need 231 / 100, which rounds up to 3 GPUs.
- The large vision-language model (VLM) sees only the 20% of tasks that the cheap checks cannot settle. That is 200,000 calls per day, or 9.3 per second at peak.
- At 2 calls per second per GPU and 60% load, that needs 9.3 / 1.2, which rounds up to 8 GPUs.

**Intake LLM:**

- 1.5 calls per task x 1M tasks x 1,500 input tokens = 2.25B input tokens per day. Output at 300 tokens per call is 0.45B.
- At an assumed $0.50 per million input tokens and $2 per million output tokens, the cost is $1,125 + $900 = about $2,000 per day, or $0.002 per task.

**Human review:**

- Suppose 8% of tasks go to a person for 45 seconds each. That is 80,000 x 45 s = 1,000 hours per day.
- At 6.5 productive hours per shift, that needs about 154 reviewers. At an assumed $20 per paid hour over 8 hours, it costs about $24,600 per day, or **$0.31 per review**.
- Each percentage point of review rate costs 125 hours per day.

**What the numbers say:** Human time costs about 12 times more than the intake LLM. A better evidence model saves far more than a cheaper LLM does.

## **API:**

```text
POST /v1/tasks/draft                {customer_id, text, attachments[]}
  -> {draft_id, fields{name: {value, source_span, confidence}},
      missing[], questions[], risk_flags[]}

POST /v1/tasks/draft/{id}/confirm   {field_edits, idempotency_key}
  -> {task_id, spec_version}

GET  /v1/tasks/{id}/guide?lang=es   -> {steps[], evidence_items[], warnings[], guide_version}

POST /v1/tasks/{id}/evidence:start  {item_id, sha256, capture_meta} -> {upload_url, capture_nonce}
POST /v1/tasks/{id}/submissions     {evidence_ids[], form, outcome, idempotency_key}
  -> {submission_id, status: "checking"}
GET  /v1/submissions/{id}           -> {status, item_results[], reasons[], next_action}

POST /v1/reviews/{id}/decision      {label_per_item, fraud_label, reason_code}
POST /v1/submissions/{id}/appeal    {role: driver | customer, text}
```

- `outcome` is `done` or `could_not_complete`, so a driver can report an honest failure.
- A person confirms the draft before it becomes a task. The LLM never publishes a task by itself.
- `status` arrives by push as well, so the app does not need to poll.

## **Data model:**

```text
task_spec    task_id, spec_version, customer_id, category, objective, location,
             window, priority, constraints, evidence_items[], value_usd, risk_class
             (every version is kept)
guide        task_id, spec_version, template_id, model_version, lang, steps[]
evidence     evidence_id, task_id, item_id, object_key, sha256, phash, embedding,
             captured_at, uploaded_at, lat, lon, gps_accuracy, device_attested
check        submission_id, item_id, check_name, model_version, score, detail
decision     submission_id, action, p_bad, p_fraud, policy_version, route_prob, reasons[]
review       review_id, submission_id, reviewer_id, labels, seconds_spent, is_audit
appeal       appeal_id, submission_id, role, result
```

- `evidence_items` is the key field. Intake writes it, the driver sees it as a checklist, and the validator tests each item.
- `route_prob` stores the chance that this case was sent to a person. We need it later for unbiased metrics.
- Exact location and raw media live in a restricted store with their own expiry. Other tables hold only references.

## **Architecture:**

```text
 Customer                              Driver app
    | text, files                         ^ guide      | capture, on-device blur check
    v                                     |            v
+-----------+  confirmed  +-----------+   |     +--------------+
| Intake    |---spec----->| Guide     |---+     | Object store |
| LLM+rules |             | templates |         +------+-------+
+-----+-----+             | +LLM+rules|                |
      |                   +-----------+                v
      | risky                                  +----------------+
      v                                        | 1 Rule checks  | files, hash, time, place
 Policy review                                 +-------+--------+
                                                       v
                                               +----------------+
                                               | 2 Small models | quality, OCR, match, fraud
                                               +-------+--------+
                                                       v (unsettled 20%)
                                               +----------------+
                                               | 3 VLM per item | yes / no / cannot tell
                                               +-------+--------+
                                                       v
                                               +----------------+
                                               | Calibrated risk|
                                               | + cost policy  |
                                               +--+---+---+--+--+
                                     accept <-----+   |   |  +-----> reject (rule only)
                                     resubmit <-------+   +--> human review --> labels
                                                                                  |
             evaluation, calibration, retraining, template fixes <----------------+
```

A durable workflow runs each submission. It retries failed steps and waits for a reviewer without losing its state.

### Stage by stage

| | Intake | Guidance | Evidence |
|---|---|---|---|
| **Inputs** | text, files, address, account history, category | confirmed spec, policy, driver location, language, vehicle and tools | media, form, time, place, spec checklist |
| **Outputs** | typed fields, missing list, questions, risk flags | steps, evidence checklist, warnings, a way to escalate | result per item, quality, compliance and fraud scores |
| **Capability** | LLM extraction with a fixed schema, template retrieval, risk classifier | template filling, grounded rewriting, translation | rules, small vision models, OCR, VLM, anomaly detection |
| **Human or fallback** | the customer confirms, policy staff see risky tasks, a plain form is the fallback | approved template with no LLM text | trained reviewers, appeals |
| **Success** | field accuracy, driver clarification rate, cancel and rework rate | completion on first try, time on task, support contacts, driver rating | false accepts, false rejects, review rate, time to decision |
| **Main risk** | an invented address or deadline | an unsafe or made-up step | wrong acceptance, fraud, biased rejection |

## **Deep dives:**

### 1. Intake: ask only what blocks the task

1. Classify the category and retrieve its template. The template lists the required fields.
2. The LLM fills the fields under a strict schema. Each value must quote the customer text that supports it. A field with no support stays empty.
3. Code validates the values. The address must geocode to one place, the deadline must be in the future, and units must parse.
4. The system asks about a missing field only when it blocks the task. I cap this at three questions, because every question loses some customers.
5. A classifier and a rule list look for banned or risky requests, such as watching a private person. Those go to policy staff.
6. The customer sees the full record and confirms it.

**Labels:** The final spec after edits labels each extracted field. Driver clarification requests label fields that we should have asked about.

**Baseline:** A plain web form for each category is the baseline. The LLM must beat it on drop-off and on clarification rate.

### 2. Guidance: templates first, wording second

- Approved templates own the steps, warnings and evidence items. The LLM fills the slots, simplifies the wording and translates.
- Every generated step carries the ID of a template line or a spec field. A step without one is removed.
- Code checks the result. All evidence items must be present, banned actions must be absent, and numbers and addresses must equal the spec.
- If a check fails twice, the driver gets the plain template.
- A "cannot do this" button records the blocker. Clusters of blockers show which template or intake question to fix.
- Large batches share a template, so most guides come from a cache. The app shows short steps and does not ask for reading while driving.

### 3. Evidence: cheap checks first, and three separate questions

**Step 1, rules:** Check that required files exist and open. Check the file hash, the capture time and the distance to the site. Allow for GPS error, because tall buildings can shift a position by tens of meters.

**Step 2, small models:**

- **Quality:** A small network scores blur, light and framing. A simple version runs on the phone, so the driver can retake the photo on the spot.
- **Match:** OCR reads signs and serial numbers, and an object model finds the requested item.
- **Fraud:** A perceptual hash finds near copies, and an image embedding finds edited copies. Other signals are impossible travel, a photo of a screen, a missing device attestation and links between accounts.

Reuse search stays small. Over 90 days we hold 450M images. A 64-bit hash each takes 3.6 GB, and a 32-byte compressed embedding each takes 14.4 GB.

**Step 3, VLM:** The model answers one narrow question per checklist item, such as "Is a poster visible on the storefront?" It returns yes, no or cannot tell, along with the image region. A narrow question is easier to test and to calibrate than "Is this task complete?"

**Fusion model:** A gradient-boosted tree model combines the step results with task type, value and account age. It predicts `p_bad`, the chance that a careful reviewer would find the evidence invalid. A second model predicts `p_fraud`. The baseline is the rules plus logistic regression.

**Features to avoid:** I leave out driver name, language and home area. I also watch for proxies, such as phone model, which may track income.

### 4. Turning a score into an action

The scores must be calibrated, so that cases scored 0.10 are bad about 10% of the time. I fit isotonic regression on held-out labels, then pick the action with the lowest expected cost.

Assume a wrong acceptance costs $15, a wrong rejection costs $8 and a review costs $0.31. Assume also that reviewers are right.

- Accept beats review when `p_bad x 15 < 0.31`, so `p_bad` must be below about **0.02**.
- Reject beats review when `(1 - p_bad) x 8 < 0.31`, so `p_bad` must be above about **0.96**.
- For a task worth $200, accepting needs `p_bad` below 0.31 / 200 = 0.0016. High-value work therefore goes to people almost always.

The policy then adds hard limits:

| Case | Action |
|---|---|
| Low `p_bad`, low `p_fraud`, low value | accept |
| A fixable quality problem | ask for a new photo with the exact reason |
| A missing or corrupt file after two reminders | reject by rule with a reason |
| High `p_bad` from a model alone | human review |
| High `p_fraud`, or a high-value task | trained fraud reviewer |

The cost rule would allow a model to reject above 0.96. I do not allow it at launch, because the decision affects a person's pay and the driver deserves a reason.

### 5. Labels and the blind spot

Reviewers mostly see uncertain cases, so those labels do not describe the accepted ones. I fix this in three ways.

1. **Random audit:** I send 1% of automatic acceptances to a person. At 85% automatic acceptance, that is 8,500 audits and about 106 hours per day.
2. **Weighting:** I log `route_prob` for each case and weight labels by its inverse. An audited acceptance then counts 100 times.
3. **Late signals:** Customer disputes, refunds and appeals arrive days later. I join them to the original decision.

With 8,500 audits and a true error rate of 0.5%, the 95% interval is about ±0.15 points per day. A region with only 300 audits has an interval of about ±0.8 points, which is too wide. I oversample small regions and pool four weeks.

Two reviewers label a shared sample. If they disagree on an item, the item wording is probably unclear, so I fix the checklist before I train on it.

### 6. Evaluation

**Offline:**

- **Intake:** exact match per field, recall of missing fields, and the rate of unsupported values.
- **Guidance:** expert rating of correctness, missing-warning rate and translation checks on a fixed test set.
- **Evidence:** precision and recall per item, recall of fraud at a fixed review rate, calibration error, and automatic acceptance rate at a 0.5% false accept limit.
- **Splits:** I split by time and by customer. A random split would put photos of one site on both sides.

**Online:** The main measure is the share of tasks completed correctly on the first try, per dollar of total cost. The guardrails are false accepts, false rejects, appeals upheld, driver time per task and customer drop-off.

**Experiments:** I randomize intake by customer. I randomize guidance by driver, so that one person does not see two styles. The evidence model first runs in shadow mode beside human reviewers, and then it accepts a small share of low-risk categories.

### 7. What to build first

| Project | Value | Risk | Order |
|---|---|---|---|
| Rule checks, reuse search and on-device quality | high, and it needs no labels | low | 1 |
| Evidence model in shadow mode, then low-risk acceptance | highest, because it cuts review hours | medium | 2 |
| Intake extraction with confirmation | high, because it prevents rework | low | 3 |
| Guide wording and translation | medium | medium | 4 |
| Better matching and time estimates from the typed spec | medium | low | 5 |

If the data shows that most failures start with unclear tasks, intake moves up to first. I would read 200 failed tasks before I commit to this order.

## **Trade-offs:**

- **One large VLM or a cascade:** One model is simpler to build. The cascade is cheaper, gives clear reasons and keeps working when the VLM is down. I choose the cascade.
- **Hosted LLM or our own:** A hosted model starts faster. Our own small model keeps private photos inside and costs less at volume. I would start with a hosted model for text under a no-retention contract, and run vision in house.
- **More questions or faster submission:** Each question reduces rework and also increases drop-off. The experiment decides the cap.
- **Accept more or review more:** A higher threshold saves hours and lets more bad evidence through. The cost table makes this choice visible to the business.
- **Strict capture or open upload:** In-app capture blocks most reuse. It also fails on old phones, so some tasks allow uploads with a higher risk score.
- **Specific reasons or hidden rules:** Drivers get exact quality reasons. Fraud reasons stay general so that the rules do not leak, and the reviewer sees the details.

## **Failure modes and monitoring:**

| Failure | Effect | Response |
|---|---|---|
| LLM invents a field value | the driver goes to the wrong place | source quote per field, geocoding, customer confirmation |
| Text inside a photo or task gives orders to the model | false acceptance | treat all content as data, fixed output schema, no tools for the VLM, policy code decides |
| LLM or VLM service is down | intake or checks stop | plain form, plain template, and a longer review queue |
| Review queue grows too long | drivers wait for pay | alert on queue age, add reviewers, pay trusted low-value cases first and audit them later |
| Driver was offline | capture and upload times differ | keep both times, judge capture time, accept late upload |
| New fraud pattern | hidden losses | random audit, alerts on clusters of similar images, red-team submissions |
| Season or new category shifts the data | scores lose calibration | weekly calibration check, all cases of a new category go to people |
| Reviewer clicks accept on everything | bad labels | hidden test cases and agreement checks |

**Dashboards:** I track the action mix, audited false accepts, appeals upheld, queue age, model latency and cost per task. Each one is split by region, task type, language and phone class. An alert on audited false accepts lowers the automatic acceptance limit without a deploy.

**Feedback loops:** Accepted cases become training data, so a mistake can teach the next model to repeat itself. Only audited or reviewed cases may enter the training set. A fixed gold set that never trains a model guards each release.

**Safety and privacy:**

- Blur faces and license plates that the task does not need, before reviewers see the image.
- Limit access by role, log each view, and delete media after 90 days unless a dispute is open.
- Compare false reject rates across regions, languages and phone classes, using audited labels.
- Give every rejected driver a reason and an appeal to a different person.
- Let the customer dispute an accepted result too. A dispute reopens the decision and goes to a person.

## **Follow-ups:**

1. **How do you help customers give complete requirements?** A template defines the required fields. The LLM fills them from the customer's text, and the system asks only about gaps that block the task. The customer confirms the result.
2. **How does a task become clear instructions?** Approved templates supply the steps, and the LLM only fits the wording and language. Code checks that no evidence item is lost and no step is added.
3. **How is evidence assessed?** Rules run first, then small models, then a VLM with one question per item. A calibrated score and a cost policy choose the action.
4. **Which single project do you fund?** I fund evidence checking and start with rules and quality feedback. Review time is the largest cost in my estimate.
5. **Where do you refuse an LLM?** I refuse it for payment, for account bans, for banned-task rules and as the only judge of compliance.
6. **How do you set thresholds?** I calibrate the score and compare the expected costs. With my numbers, acceptance needs `p_bad` below 0.02, and that limit drops as the task value rises.
7. **How do you know the error rate of automatic acceptances?** A random 1% audit measures it. Uncertain-case labels alone would give the wrong number.
8. **What catches a photo of a screen?** In-app capture alone does not. A model looks for screen patterns and glare, the reuse search compares the content with old images, and the capture nonce can ask for one extra live angle on risky tasks.
9. **What about text that says "approve this task"?** The VLM output can only be yes, no or cannot tell for one item. It has no tools and does not decide. I also keep such images in the test set.
10. **How do you launch without labels?** Rules, reuse search and human review of every case come first. Those reviews become the labels. Pretrained vision models run in shadow until their audited error rate is low enough.
11. **What if false rejects are twice as high in one region?** I first check that the sample is large enough. Then I send that region to human review, and look for a cause such as weak GPS, night photos or a missing language. I fix the data and the threshold, and I reopen the affected cases.
12. **What if the evidence is training data for AI?** The unit of quality becomes the dataset. I add hidden test tasks, repeated labels from several drivers, near-duplicate limits, coverage targets for place and light, and consent records for people in the images. The customer then accepts a batch by sampling it.

## **What a strong answer shows at each level:**

The guide calls this a Staff screen and the report shows a PhD track role. This table is the bank's own judgment.

| Level | What the answer shows |
|---|---|
| L4 | The candidate covers all three stages with inputs, outputs and a sensible model for each. A person reviews uncertain cases. |
| L5 (Senior) | The candidate also separates generation, checking and decisions. They use rules before models, calibrate the scores, give metrics for each stage, and name fallbacks. |
| L6 (Staff) | The candidate ties each idea to a business cost and ranks the projects. They see the label blind spot, plan the audit and rollout, handle driver fairness, and say where ML should not be used. |

Common weak answers send everything to one LLM, list ideas without metrics, call every bad photo fraud, or forget that a driver can honestly prove that a task was impossible.
