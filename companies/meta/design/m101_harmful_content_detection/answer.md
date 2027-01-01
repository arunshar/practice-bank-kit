# m101 answer: Detect harmful content and weapon sales

**Short version:** Score every item with a cheap shared model, and send about 1% to a stronger multimodal model with one output per policy. Map calibrated scores to actions through versioned policy rules. Remove only at very high confidence, and send the uncertain band to people. Train on a large weak set and a small clean set, and choose new labels with active learning.

**Plan for 45 minutes:** Spend 5 minutes on scope and policy, 5 on arithmetic, 10 on labels, 10 on the model and thresholds, 8 on review and active learning, and 7 on metrics and failures. Leave short gaps for ML fundamentals questions.

**Source of numbers:** The source gives no traffic, prevalence or latency figure. All numbers below come from the assumptions in question.md or from the arithmetic shown.

**Clarify:**

| Question for the interviewer | Default if there is no answer |
|---|---|
| Which policy comes first? | Weapon sales come first, and the design must accept more policies. |
| Does the policy ban the weapon or the sale? | It bans the offer to sell. News, sport and toys are allowed. |
| Do posts and ads follow the same path? | They share the models. Ads wait for a decision, and posts are published first. |
| What can the system do to an item? | It can allow, demote, review, remove or reject. |
| Which error costs more? | It depends on the policy, so each policy has its own threshold. |
| How much human review exists? | The review band holds 100,000 items per day for this policy. |

**Goal:** Reduce the number of times people see violating content, and keep wrongful removals under a fixed limit. Views matter more than item counts, because one viral post can do more harm than thousands of unseen ones.

**Scale:**

| Quantity | Arithmetic | Result |
|---|---|---|
| Posts, average | 1B / 86,400 s | about 11,600 per second |
| Posts, peak | 3 x 11,600 | about 35,000 per second |
| Ads, peak | 3 x 10M / 86,400 s | about 350 per second |
| Violating posts per day | 1B x 0.0001 | 100,000 |
| Stage 1 output | 1% of 1B | 10M per day, 116 per second, 350 at peak |
| Stage 1 GPUs | 35,000 / 1,000 per GPU / 0.6 use | about 58 |
| Stage 2 GPUs | 350 / 20 per GPU / 0.6 use | about 30 |
| Embeddings | 1B x 512 dimensions x 1 byte | 512 GB per day, 46 TB for 90 days |
| Decision log | 1B x 1 KB | 1 TB per day |

The GPU throughputs are planning guesses, so I would measure them first. The stage 2 figure covers posts for one policy. Ads, other policies and retries add load.

**Base rate:** This calculation drives the whole design. Suppose one classifier has 80% recall and a false positive rate of only 0.1%.

- True positives are 0.8 x 100,000 = 80,000.
- False positives are 0.001 x 999,900,000 = 999,900.
- Precision is 80,000 / 1,079,900 = 7.4%.

At the same recall, 95% precision allows only 80,000 x 0.05 / 0.95 = 4,210 false positives. That is a false positive rate of about 4 in 1 million. A single model with one threshold is unlikely to reach this, so I use stages, a review band and appeals.

**Target funnel for weapon sales in posts:** These are design targets, and they are not measured results.

| Step | Items per day | Violations inside |
|---|---|---|
| All posts | 1,000,000,000 | 100,000 |
| Passed by stage 1 at 95% recall | 10,000,000 | 95,000 |
| Removed automatically at 95% precision | 52,632 | 50,000 |
| Sent to review at 35% precision | 100,000 | 35,000 |
| Missed by stage 1 or below the review line | the rest | 15,000 |

Total recall is (50,000 + 35,000) / 100,000 = 85%, if reviewers decide correctly. Automatic removal still makes about 2,632 mistakes per day, so appeals and audits are part of the product.

**Reviewer load:** The band needs 100,000 decisions. Learning and audits add 20,000, second opinions on the 10,000 active learning items add 10,000, and appeals on 10% of automatic removals add 5,263. The total is 135,263 decisions of 60 seconds, or 2,254 hours. At 6 productive hours per shift, that is 376 reviewers each day. Covering 7 days with 5-day weeks needs about 526 people.

**API:**

```text
POST /v1/score
  {content_id, content_version, surface, author_id, text, media_refs, locale, trigger}
  -> {request_id, status: "done" | "pending", fast_action}

GET  /v1/decisions/{content_id}?version=3
  -> {policy_id, policy_version, action, score, model_version, reason_code}

POST /v1/reports          {content_id, reporter_id, reason}
POST /v1/reviews/claim    {reviewer_id, skills[], locale} -> {task_id, lease_until}
POST /v1/reviews/{task_id}/decision
  {label, policy_clause, attributes, confidence}
POST /v1/appeals          {decision_id, statement}
```

- The key (content_id, content_version, trigger, model_version) makes a scoring request idempotent, so a retry does not act twice.
- An edit creates a new content version and a new score. This stops a seller from adding the offer after approval.
- A review task has a lease, so it returns to the queue when a reviewer leaves.

**Data model:**

| Table | Key | Main fields |
|---|---|---|
| content | content_id, version | author, surface, text, media refs, locale, created_at |
| embedding | content_id, version, encoder_version | int8 vector |
| score | content_id, version, policy_id, model_version | raw score, calibrated score, scored_at |
| decision | decision_id | content, policy version, action, reason, actor type |
| label | label_id | content, source, value, clause, policy version, labeler, time |
| review_task | task_id | queue, priority, lease, required skill, state |
| appeal | appeal_id | decision, outcome, second reviewer |
| advertiser | advertiser_id | account age, payment signals, past rejections |

The label table only receives new rows. It keeps every vote with its policy version, because a corrected label must not erase the old one. Decisions are also kept as a history for audits.

**Architecture:**

```text
 post or ad (new, edited, reported, going viral)
        |
        v
 [Fast check: hash bank + block rules] -- known match --> [Policy engine]
        |                                                     ^   |
        v                                                     |   |
 [Event queue] -> [Stage 1: small encoder, all items]         |   |
        |                | about 1%          | low score      |   |
        |                v                   v                |   |
        |        [Stage 2: multimodal     [allow, and         |   |
        |         model + context          sample some        |   |
        |         features]                for audit]         |   |
        |                |                                    |   |
        |                v                                    |   |
        |        [Calibration per policy] --------------------+   |
        |                                                         |
        |      allow / demote / remove / reject <-----------------+
        |                    |                                    |
        |                    v                                    v
        |            [Notice + appeal] ----------------> [Review queue]
        |                                                         |
        v                                                         v
 [Feature store] <---- [Training: weak labels + clean set] <-- [Label store]
                                    |
                                    v
                     [Offline gates -> shadow -> canary]
```

**Flow of a post:**

1. The fast check compares the media with hashes of confirmed violations and runs in the publish path. For weapon sales, an image match alone is only evidence, because a news post can reuse a seller's photo. Automatic removal at this step needs the matching offer text too.
2. The post goes live, and an event starts the full scoring.
3. Stage 1 scores every post and drops the clear negatives.
4. Stage 2 reads text, image, text in the image and context, and returns one score per policy.
5. The policy engine turns the calibrated scores into an action and stores the reason.
6. A new report, an edit or a jump in views triggers a new score with fresher features.

**Flow of an ad:** The ad stays on hold until the policy engine clears it. The system also reads the landing page and checks it again later, because an advertiser can change the page after approval.

**Deep dives:**

**Framing:** This is multi-label classification, because one post can break several policies. For each item x and policy k, the model estimates P(violates policy k | x). I also predict attributes, such as "item is a firearm", "there is an offer to sell", "news context" and "toy". The policy engine combines them. A pure harmful or safe label is simpler, but it cannot explain an action or support different thresholds.

**Policy mapping:** The model learns facts that change slowly, and the rules hold decisions that change often.

```text
policy weapons_sale v7:
  if offer_to_sell and item in {firearm, firearm_part, ammunition}
     and not toy:
       p >= T_remove  -> remove
       p >= T_review  -> review
       otherwise      -> allow
  else if p >= T_review -> review      (score and attributes disagree)
  else                  -> allow
```

A change such as "ammunition is now included" can then ship as a rule version, if the attribute already exists. Here p is the calibrated score of the policy output. The attributes explain the result and catch exceptions, and I do not multiply them as if they were independent. If p is high but the attributes disagree, the item goes to review.

**Labels:** I use three sources with different trust levels.

| Source | Size | Quality | Use |
|---|---|---|---|
| Expert review with two votes | tens of thousands | high | calibration, tests, final tuning |
| Normal review decisions | hundreds of thousands | medium | training |
| Weak labels from rules and reports | tens of millions | low | pretraining the policy outputs |

The clean set is split into separate parts for tuning, calibration and testing. No item, near duplicate or seller appears in two parts.

**Weak supervision pipeline:**

1. Write labeling functions that vote violation, safe or abstain. Examples are a weapon term beside a price, a match with removed media, several independent user reports, and a trusted news page.
2. Estimate how accurate each function is. A label model can use their agreements, and the clean set checks the estimate.
3. Combine the votes into a probability for each item.
4. Train the classifier with a noise-aware loss.
5. Tune on reviewed labels, and then calibrate on a small untouched clean set.

**Worked example:** Assume a weak pool where 1% of items violate. Function A fires on 60% of violations and 2% of safe items, so its likelihood ratio is 30. Function B fires on 30% and 1%, so its ratio is also 30.

- One vote gives odds of (0.01 / 0.99) x 30 = 0.303, which is a probability of 0.23.
- Two independent votes give odds of 9.09, which is a probability of 0.90.

The second result holds only if the errors are independent given the true class. Two keyword rules often fail together, so I group related functions or model their dependence.

**Noise-aware loss:** With q as the soft label and f as the prediction, the loss is -[q log f + (1 - q) log(1 - f)]. I weight clean labels more. If the noise rates are known, I can also pass f through the noise matrix before the loss. A rule can teach the model to copy the rule, so I hide the trigger words in some training examples. I also test on violations where no rule fired.

**Features:**

- **Content:** These are text, image, text in the image, language, price patterns, contact details and links.
- **Context:** These are the group or page type, comments such as "is it still available", and the product category.
- **Behavior:** These are past confirmed violations, posting bursts, and similar items from linked accounts.
- **Advertiser:** These are account age, enforcement history, payment method changes and failures, and landing page age.
- **After publishing:** These are reports and view speed. They do not exist at upload, so training uses only values known at the scoring time.

Account features add risk evidence, but they cannot remove a post alone. A new advertiser is not guilty because the account is new. I test precision for new accounts as a separate slice.

**Baseline:** The first baseline uses hash matching and rules. The second is logistic regression on frozen text and image embeddings. Both are quick to build, and they show how much a larger model adds.

**Model:**

- **Stage 1:** A small distilled encoder scores every item. Its threshold is set for 95% recall for each policy, and it never removes content alone.
- **Stage 2:** A text encoder and an image encoder feed a fusion transformer with cross-attention. Shared layers feed one output per policy and one per attribute.
- **Rare classes:** I downsample easy negatives, keep hard negatives such as news and toys, and weight the loss.
- **Large vision-language model:** It can propose labels, write a short explanation for reviewers and judge a small ambiguous band. It is too slow for every item, and its output is not treated as ground truth.

**Calibration:** Downsampling changes the class prior, so raw scores are too high. If negatives are kept at rate r, the corrected odds are the model odds times r. With r = 0.001, a raw score of 0.9 has odds of 9, and the corrected probability is only 0.9%. I then fit isotonic or Platt calibration on a clean sample from the real stage 2 traffic. That sample has known selection weights.

**Thresholds:** Remove an item when the expected cost of leaving it is higher than the cost of a wrong removal. This gives p > C_fp / (C_fp + C_fn). If a wrong removal costs 19 times a miss, the line is 0.95. Precision over all removed items is an average, so it is at least as high as the calibrated line. A strict per-item line can therefore cost recall that an average target would keep.

| Policy | My starting choice | Reason |
|---|---|---|
| Weapon sales in ads | Hold the ad, reject at a moderate line, review the middle | A delay costs little, and the platform profits from the ad. |
| Weapon sales in posts | Remove at 95% audited precision | The harm is high, and an offer to sell is fairly clear. |
| Hate speech | Set a higher bar for automatic removal and a wide review band | Meaning depends on context, dialect and reclaimed words. |
| Spam | Automate most actions with demotion and limits | Volume is large, and these actions are easy to undo. |

Policy and legal owners approve these targets. The ML team shows them the precision and recall curve and the number of people affected at each point.

**Review queue:** Priority is the expected harm that a fast decision can prevent.

```text
priority = p(violation) x severity x predicted views before the next review slot
```

A post with p = 0.6, severity 5 and 10,000 expected views scores 30,000. A post with p = 0.9, severity 2 and 500 views scores 900, so the first goes first. Waiting time raises priority slowly, so that low-view items are not ignored forever. Routing also uses language and policy skill. A viral item can be shown less while it waits.

**Active learning:** The 20,000 extra decisions per day have fixed parts.

| Part | Items | Purpose |
|---|---|---|
| Active learning | 10,000 | improve the model |
| Audit of automatic removals | 5,000 | measure precision |
| Random and stratified sample of the rest | 5,000 | find misses and estimate recall |

I choose active learning items in three steps. First, I take items near a threshold or items where models disagree. Second, I cluster their embeddings and take a few from each cluster, because uncertainty alone returns many copies of one trend. Third, I reserve places for rare languages and new slang. Reviewers rotate between queues on a schedule, and some items go to two people without telling them. The chosen items are biased, so they never enter the test set without selection weights.

**Reviewer disagreement:**

1. Each reviewer records a label, a policy clause and the evidence.
2. Two reviewers vote independently on high-impact items, and a policy expert settles a conflict.
3. The team measures agreement beyond chance with Cohen's kappa. If two people agree on 92% of items and each marks 10% as violations, chance agreement is 82%. Kappa is 0.10 / 0.18 = 0.56.
4. The votes feed a model of each reviewer's error rates, such as Dawid-Skene. The soft label keeps the real uncertainty.
5. Repeated conflicts on one clause mean that the policy text is unclear. The fix is a better rule and new examples, and then old items under that clause are labeled again.

**Offline metrics:** The main metric is recall at the required precision for each policy, and I also report precision at a fixed recall and AUC-PR. ROC AUC looks strong even when precision is poor, because negatives are so common. I report calibration error, stage 1 recall, and precision by language, region, account age and content type. Splits use time and seller, because a random split leaks copies of the same offer.

**Audit size:** For precision near 95% with a margin of 1 point, the sample is 1.96^2 x 0.95 x 0.05 / 0.01^2 = about 1,825 items. The 5,000 daily audits cover the total well, but small languages need several days of data.

**Recall is hard to measure:** Recall depends on how many violations the system misses. At a prevalence of 0.01%, a plain random sample needs about 3.8 million labels just to estimate the violation rate within a 10% relative margin. I sample more heavily from high score bands and weight each item by the inverse of its selection probability. Every band keeps a nonzero chance, so unknown violations can still appear.

**Online metrics:**

- **Main metric:** This is the share of content views that go to violating content, estimated from weighted samples.
- **Speed:** This is the time to action and the number of views before action.
- **Creator harm:** These are the audited false positive count, the appeal rate and the overturn rate.
- **Operations:** These are queue age, review time and agreement.

The overturn rate alone is biased, because many creators never appeal. A new model first runs in shadow mode, where it takes no action. A small rollout by author then compares it with the old model. Sellers can react or move between groups, so I also check for spillover.

**Serving:** Embeddings are computed once and shared by all policies. Stage 1 and stage 2 use dynamic batches and quantized weights. Each model release includes its calibration and thresholds, because an old threshold is wrong for a new score scale.

**Feedback loops:** The model decides what people review, so later labels describe only what it already suspects. The random sample breaks this loop. Removed posts also collect no more views or reports, so I do not treat missing reports as proof of safety. Groups can report a rival together, so reports count by independent and reliable reporters.

**Safety and fairness:** Creators receive a reason and can appeal to a different person. The logs limit access to personal data, and old content is deleted on a schedule. Protected traits are not model features, and slice tests look for uneven errors between dialects. Reviewers get blurred images, rotation and support, because this work can harm them.

**Trade-offs:**

| Choice | Benefit | Cost | My pick |
|---|---|---|---|
| Check posts before or after publishing | Checking first prevents early views. | It delays every creator. | Use a fast check first and full scoring after. |
| One shared model or one model per policy | Sharing saves compute and helps rare policies. | One policy's change can hurt another. | Share the encoder, separate the outputs, and gate each policy. |
| Many weak labels or few clean labels | Weak labels give coverage. | They carry systematic errors. | Train on both, and calibrate and test only on clean data. |
| Automatic removal or review | Automation is fast. | Its mistakes scale. | Automate only above the audited precision line. |
| Rules or learned policy decision | Rules are clear and quick to change. | They miss new wording. | Learn the evidence, and keep the final mapping in rules. |

**Failure modes and monitoring:**

| Failure | Signal | Response |
|---|---|---|
| Stage 2 is down | error rate, queue age | Posts use the fast check and stage 1, and high scores go to review. Ads stay on hold. |
| A bad release removes too much | removals per policy against forecast | A circuit breaker stops automatic removal, rolls back and restores posts. |
| Sellers use new code words | rising reports with low scores | Add examples and rules quickly, and then retrain. |
| Sellers alter an image to avoid the hash | near matches in embedding space | Use perceptual hashes and similarity search with review. |
| The review queue overflows | queue age, share past the deadline | Raise the review line for low-harm items and move trained staff. |
| Features go missing or change | null rate, distribution distance | Use a model version that does not need the feature. |
| One language gets worse | slice precision and appeals | Send that slice to review until the model is fixed. |

**Follow-ups:**

1. **Label noise:** I estimate the accuracy of each source, train on soft labels and trust clean labels more. Calibration and tests use only clean data.
2. **Policy nuance:** I predict attributes and exceptions, and a versioned rule makes the decision. Hard negatives teach the difference between a sale and a news photo.
3. **Reviewer disagreement:** Two independent votes and an expert decision settle the item. Repeated conflict on one clause starts a policy fix.
4. **Thresholds by policy:** Each threshold follows the cost of both errors and how easily the action can be undone. Hate speech needs more context and review, while spam can use automatic but reversible limits.
5. **Policy drift:** I keep a fixed expert set and label it again under each policy version, so I can count the decisions that changed. I also seed items with known answers into the queues, and I track agreement and overturns by clause and week. If labels change on the same items, the policy or its interpretation moved, and if only the traffic mix or scores change, the content moved.
6. **Weak supervision:** The path is rules, a label model, soft labels, a noise-aware loss, tuning on reviewed data and calibration on clean data.
7. **Active learning:** I mix uncertainty, diversity and random items, rotate reviewers, and keep the evaluation sample separate.
8. **Queue and routing:** Priority is probability times severity times expected views. High scores act automatically, middle scores go to people, and low scores are sampled.
9. **Harmful ads:** I add advertiser history, payment and account age, and I hold the ad before delivery. These features raise the review priority and never replace evidence in the ad.

**ML fundamentals that may appear:**

- **Precision and recall:** Precision is the share of flagged items that truly violate. Recall is the share of violations that were flagged.
- **AUC-PR and ROC AUC:** The baseline of AUC-PR equals the prevalence, so 0.0001 is the random level here. The random level of ROC AUC is always 0.5.
- **Cross-entropy gradient:** For a sigmoid output, the gradient with respect to the logit is f - q.
- **Focal loss:** It gives easy examples less weight. It can also distort probabilities, so calibration is needed afterwards.
- **Overfitting:** The signs are a falling training loss and a rising validation loss. The remedies are more varied data, weight decay, dropout and early stopping.
- **Sigmoid or softmax:** Sigmoid outputs fit multi-label data. Softmax forces the classes to compete.

**What a strong answer shows at each level:**

The source states no level, so these bars are my own judgment.

- **Mid level (E4):** The candidate draws a working pipeline, chooses a sensible model, and explains precision, recall and class imbalance. Review and appeals are present.
- **Senior (E5):** The candidate starts from the base rate and derives the stages from it. Weak labels, calibration, per-policy thresholds, active learning and biased feedback are explained without prompting.
- **Staff (E6):** The candidate treats policy, review and models as one system. The answer sets error budgets with policy owners, measures violations that nobody flagged, plans for attackers, and says what to build first.

**First release:** I would ship hash matching, rules, logistic regression on embeddings, a review queue and the random audit sample. This gives honest measurements before the larger model exists.
