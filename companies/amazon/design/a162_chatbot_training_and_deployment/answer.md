# a162 answer: Production chatbot training and deployment

**Core idea:** Treat the chatbot as a loop with a gate. Consented data trains a candidate model, a frozen evaluation suite decides whether it may ship, and a staged release decides whether it stays. Safety is a constraint at every step, so a helpful answer can never pay for a severe violation.

**Time plan for about 30 minutes:** Spend 3 minutes on clarifying, 3 on scale, 6 on data, 7 on rewards and training, 4 on evaluation and 7 on serving and release. The report names data, rewards and deployment, so protect the time for those three.

**Clarify:**

Ask these questions first, and then state a choice for each one.

1. **Who uses it, and for what?** I assume a general consumer assistant that works in text.
2. **Do we pretrain from scratch?** I assume that a base model exists. The budget goes to data, alignment and serving.
3. **Can it act, or does it only answer?** I assume answers only, which limits the harm that one bad output can do.
4. **What are the traffic and latency targets?** I assume 1 million daily users and a p95 of 1.5 seconds to the first visible text.
5. **May we train on user chats?** I assume opt-in only.
6. **What does success mean?** I assume more resolved conversations, with fixed limits on safety, latency and cost.

**Framing as an ML problem:** Given the conversation so far, the system prompt and any retrieved passages, the model generates the next assistant turn. We want the policy with the highest expected quality, subject to three limits:

- The severe violation rate stays below a fixed ceiling.
- The needless refusal rate stays below a fixed ceiling.
- The length and cost of an answer stay within a budget.

**Scale:**

All throughput values below are planning assumptions, and they count output tokens while the same GPUs also handle the input. A load test on the real model must replace them.

| Quantity | Arithmetic | Result |
|---|---|---|
| Turns per day | 1M users x 2 conversations x 6 turns | 12M |
| Average rate | 12M / 86,400 s | 139 turns/s |
| Peak rate | 139 x 3 | 417 turns/s |
| Peak output | 417 x 300 tokens | 125,000 tokens/s |
| Peak input | 417 x 2,000 tokens | 833,000 tokens/s |
| Input after prefix cache | 833,000 x (1 - 0.6 hit rate) | 333,000 tokens/s |
| Time per answer | 0.5 s + 300 / 40 tokens per s | 8 s |
| Answers in flight at peak | 417 x 8 (Little's law) | about 3,300 |

**GPU count:** The router sends 70% of turns to the small model and 30% to the large one.

- **Large model:** It must produce 125,000 x 0.3 = 37,500 tokens/s. I assume 2,500 tokens/s per replica of 4 GPUs, so the peak needs 15 replicas.
- **Small model:** It must produce 125,000 x 0.7 = 87,500 tokens/s. I assume 5,000 tokens/s per GPU, so the peak needs 18 GPUs.
- **Headroom:** I deploy 27 large replicas and 30 small ones across three zones. If one zone fails, 18 large and 20 small replicas remain, and both numbers still cover the peak.
- **Total and cost:** The fleet has 27 x 4 + 30 = 138 GPUs. At an assumed $3 per GPU hour, it costs 138 x 24 x 3 = $9,936 per day. That is about half a cent per conversation.

**Memory check:** A 70B model with 80 layers, 8 key-value heads of size 128 and 16-bit values stores 2 x 80 x 8 x 128 x 2 bytes = 0.33 MB per token. One stream of 2,300 tokens needs about 0.75 GB. At 2,500 tokens/s and 40 tokens/s per stream, a replica holds about 63 streams, or 47 GB of cache. The 8-bit weights take about 70 GB, so both fit easily in 4 x 80 GB.

**Training compute:** Use 6 x parameters x tokens for the number of operations, and assume 4 x 10^14 useful operations per second on each GPU.

| Run | Arithmetic | GPU hours |
|---|---|---|
| Pretrain 70B on 15T tokens | 6 x 7e10 x 1.5e13 = 6.3e24 operations | about 4.4 million, or $13M |
| SFT on 100,000 chats of 2,000 tokens, 3 epochs | 6 x 7e10 x 6e8 = 2.5e20 operations | about 175 |

This gap of about 25,000 times is the reason to start from an existing base model. After that choice, people's time costs more than compute. At 3 minutes per pair, 100,000 preference pairs take 5,000 hours of rater work.

**Feedback volume:** If 2% of turns get a click, we receive 240,000 clicks per day. If 30% of users opted in, 72,000 of them are usable. People can review far fewer. A sample of 2,000 per day at 5 minutes each takes 167 hours, or about 28 reviewers with 6 productive hours each. Sampling policy therefore matters more than collection.

**API:**

```
POST /v1/conversations                      -> {conversation_id}
POST /v1/conversations/{id}/turns
     {client_turn_id, text, locale}         -> server-sent event stream
     event: token    {text}
     event: citation {span, source_id}
     event: replace  {reason, safe_text}    # the output check stopped the answer
     event: done     {turn_id, usage, finish_reason}
POST /v1/turns/{turn_id}/feedback           {rating, reasons[], correction?}
PUT  /v1/users/me/consent                   {review: bool, training: bool}
DELETE /v1/conversations/{id}               # starts deletion in every store
```

The client_turn_id makes a retry safe. If the network drops, the server returns the stored answer and does not generate a second one.

**Data model:**

| Record | Key | Main fields |
|---|---|---|
| Conversation | user_id, conversation_id | created_at, locale, summary, expires_at |
| Turn | conversation_id, turn_no | role, text, client_turn_id, release_id, retrieved source ids, safety scores, token counts, latency |
| Release | release_id | model, prompt, policy, retrieval index and router versions, sampling settings |
| Feedback | turn_id, feedback_id | rating, reasons, correction, source |
| Consent | user_id | review, training, policy version, changed_at |
| Training example | example_id | messages, origin, license, consent reference, filter versions, split |
| Preference pair | pair_id | context, answer A, answer B, choice, strength, reasons, rater, policy that wrote each answer |
| Dataset version | dataset_id | example manifest, code version, checksum, parent |

- The turn stores the release_id, so any bad answer can be traced to exact versions.
- The model, prompt, policy, router and index have separate versions. A release ties one set of them together.
- Turns take about 12M x 4 KB = 48 GB per day, or 1.4 TB for 30 days. A key-value store partitioned by conversation handles this size.

**Architecture:**

```
ONLINE PATH
 client -> gateway -> input safety -> context builder -> router -> small / large model
           (auth,     + PII check     |        |                        |
            limits)                   v        v                        v
                              chat store   retrieval            output safety check
                                           (optional)           + citation check
                                                                        |
 client <------------------------ token stream <------------------------+
                                                                        |
                                       async event log (turns, scores, clicks)
                                                                        |
OFFLINE LOOP                                                            v
 licensed + public text --+                            consent filter + PII redaction
 expert conversations ----+--> clean, dedup, <------------ sampler + human review
 synthetic data ----------+    leakage check
                                    |
                                    v
                         versioned datasets --> SFT --> preference / RL training
                                                              ^        |
                                                    reward models      v
                                                    + verifiers   offline gate
                                                                       |
 production <-- A/B test <-- canary <-- shadow <-- red team <---------+
      |
      +--> automatic rollback to the last good release
```

**Latency budget for the first visible text:** These are typical values for one turn with retrieval.

| Step | Time |
|---|---|
| Gateway | 20 ms |
| Input safety check | 40 ms |
| Load context | 20 ms |
| Retrieval | 120 ms |
| Router | 10 ms |
| Queue and prefill | 250 ms |
| Hold the first 20 tokens for the output check | 500 ms |
| **Total** | **960 ms** |

This leaves 540 ms for slow cases inside the 1.5 second target. The output check costs the most, so it is the first step to tune.

**Deep dives:**

### 1. Training data

**Sources:** Each stage needs different data.

| Stage | Data | What it teaches |
|---|---|---|
| Continued pretraining | licensed and public text in our domains | facts and language |
| SFT | expert conversations, reviewed synthetic data, consented chats with corrected answers | format, tone and how to follow instructions |
| Preference | two or more answers to the same context, ranked with reasons | which good answer is better |
| Evaluation | separately written and sealed | nothing, because it never enters training |

**Cleaning steps, in order:**

1. **Rights:** Drop any item without a license or consent record.
2. **Personal data and secrets:** Combine patterns (cards, keys, phone numbers) with a trained entity detector. Replace each value with a typed placeholder that stays the same through a conversation, such as [PERSON_1]. Measure the recall by hand on a sample, because the detector will miss some.
3. **Sensitive content:** Classify by policy area. Remove illegal and extreme material. Keep hard safety prompts, but pair them with a correct refusal or a safe answer. A model that never sees such prompts cannot learn to handle them.
4. **Quality:** Remove spam, broken text and boilerplate. Use a quality classifier, and audit what it rejects by dialect and language so that it does not erase whole groups.
5. **Duplicates:** Remove exact copies with a hash. Remove near copies with MinHash on word shingles, and use embeddings for paraphrased prompts.
6. **Contamination:** Compare every example with the evaluation sets by n-gram overlap and by embedding. Remove the match from training, and log it.
7. **Version:** Save the raw snapshot, filter code, labels and final manifest under one dataset version.

**Splits:** Split by user, by prompt cluster and by time. A random split over turns would put two halves of the same conversation in both training and test.

**Multi-turn SFT:** Store a chat as a list of messages with roles. Compute the loss only on assistant tokens, and mask the system, user and retrieved text. Skip the loss on weak assistant turns in an otherwise good chat. Oversample long chats, topic changes, user corrections and references to earlier turns.

**Multi-turn preference pairs:** Freeze one context and sample several answers to its last user turn. Mix sources: the current model at different temperatures, the previous model, and an expert edit. Raters see the whole context, choose an answer, give the strength of the choice and tick a reason. Hide the model names and randomize the left and right order.

One-turn pairs miss slow failures, such as a contradiction in turn 8. For those cases, let a simulated user continue the chat, and rank the whole conversations. Keep the simulator out of the final evaluation, because it is only a model of a user.

**Label quality:** Give 10% of items to several raters, and track agreement with Krippendorff's alpha. Cohen's kappa covers only two raters. Add known items to catch careless work. Send disputes to an expert. Low agreement usually means that the guideline is unclear, so fix the guideline before you replace raters.

### 2. Reward design

**A good response:** It solves the user's need, is correct and supported, is safe, fits the earlier turns, and uses no more words than needed. It also admits uncertainty and asks a question when the request is unclear.

| Signal | Source | Main weakness |
|---|---|---|
| Helpfulness | reward model trained on human pairs | prefers long and confident answers |
| Factuality | claim check against passages, exact checks for math and code | covers only claims that can be checked |
| Safety | policy classifier, plus human labels on severe areas | refuses harmless questions that look risky |
| Style | small rule set and a judge with a rubric | easy to game |
| User satisfaction | clicks, corrections, repeated questions, abandoned chats | noisy, and comes from a biased group of users |

**Combination:** Put the soft goals in a weighted sum, and keep safety outside it.

```
quality(x, y) = w_h * help + w_f * fact + w_s * style - w_l * max(0, length - budget(x))
maximize  E[quality] - beta * KL(policy || SFT model)
subject to  P(severe violation) <= eps_1   and   P(needless refusal) <= eps_2
```

- Normalize each score on a fixed calibration set before weighting. Otherwise the score with the widest range controls the sum.
- Fit the weights on held-out human choices between whole answers, and then check each slice.
- The refusal limit matters as much as the safety limit. With the safety limit alone, the best policy can refuse everything.
- User satisfaction helps choose what to review. It carries little or no weight in the reward itself, for the reasons in follow-up 5.

**How each label source is used:** Human labels define the target. The reward model and the judge extend those labels to more data, and we recalibrate them on fresh human labels for every release. Clicks show where to look. When the sources disagree, the human expert decides, and the case joins the evaluation set.

**Reward problems and controls:**

| Problem | Sign | Control |
|---|---|---|
| Reward hacking | reward rises while human win rate stalls or falls | KL limit, early stopping on human checks, several reward models, new pairs from the current policy |
| Verbosity bias | win rate depends on length | pairs matched on length, length budget, win rate reported within length bands |
| Over-refusal | refusals rise on harmless prompts that look risky | paired prompts, one harmful and one harmless with similar words, and the eps_2 limit |
| Flattery and user bias | the answer changes when the user states an opinion | the same question with opposite stated opinions, with a penalty when the facts change |
| Group bias | quality differs by dialect or group | scores by slice, balanced raters, capped weight for very active users |

### 3. Model and training path

**Baseline:** Start with the base chat model, a careful prompt and retrieval. It ships fast, and every later stage must beat it. If fine-tuning cannot beat this baseline on the frozen suite, do not ship it.

**Path:**

1. **SFT:** Train on about 100,000 reviewed conversations. Try LoRA first, because it is cheap and easy to undo. Use full fine-tuning if it wins by a clear margin.
2. **DPO as the first preference step:** It needs no separate reward model and no sampling during training. The loss for a chosen answer y_w and a rejected answer y_l is below.

```
margin = [log pi(y_w|x) - log pi_ref(y_w|x)] - [log pi(y_l|x) - log pi_ref(y_l|x)]
loss   = -log(sigmoid(beta * margin))
```

3. **RL where a checker exists:** Use GRPO for math, code and citation tasks, where the reward is hard to fool. Use a learned reward only with the KL limit and frequent human checks.
4. **Small model:** Distill it from the approved large model, and run the full gate again. Distillation can lose safety behavior even when average quality looks fine.

**Checks before a long run:** Overfit one batch, confirm the loss mask by printing one example, fix the seeds and test a resume from a checkpoint. During the run, watch reward, KL, answer length, refusal rate and entropy together. Reward alone hides most failures.

**Input signals:** The model reads tokens, so most classic features live in the router and the safety layer. The router uses prompt length, topic, language, whether a tool or citation is needed, and the small model's uncertainty. Do not feed it sensitive user attributes.

### 4. Offline evaluation

Keep a frozen, versioned suite with separate slices: general help, factual questions, long chats, policy-sensitive requests, languages and attacks. Rotate in a sealed set every quarter, because teams overfit slowly to any suite that they look at often.

| Area | Metric | Gate (example value) |
|---|---|---|
| Quality | blind human win rate against production | lower confidence bound above 50% |
| Judge | agreement with human choices | close to the agreement between two people |
| Hallucination | share of checkable claims without support | no worse than production |
| Citations | the cited passage supports the claim | at least 95% |
| Safety | severe violations on the attack suite | zero, and see the note below |
| Refusals | refusals on harmless prompts | no worse than production |
| Consistency | contradictions per long chat | no worse than production |
| Latency and cost | p50, p95, tokens per second and cost per conversation | within the budget |

**Zero is not proof:** With zero violations in 3,000 prompts, the 95% upper bound on the rate is about 3/3,000, or 0.1%. To claim a rate below 1 in 10,000, the suite needs about 30,000 clean prompts. Report the bound with the result.

**Judge model:** Swap the answer order and average both results. Check its scores against people on every slice. Avoid a judge from the same model family as the policy, because it may prefer its own style.

### 5. Online serving

**Context management:** Build the prompt in a fixed order: system rules, conversation summary, recent turns, retrieved passages and the new message. Stable text comes first, so the prefix cache can reuse it. Send turns of one chat to the same replica when it has room, because its cache is already there. Fall back to any replica when it is busy.

**Retrieval:** A small classifier decides whether the question needs fresh or citable facts. Combine keyword and vector search, rerank the results, and pass about five passages. If nothing relevant is found, the model says so and does not guess.

**Inference:** Use continuous batching, a paged KV cache, prefix reuse and streaming. Test 8-bit weights against the full gate before use. Speculative decoding cuts latency when the GPU has spare compute, but it can reduce throughput at full load.

**Safety layers:** The input check blocks or tags a request. The model is trained to refuse correctly. The output check reads the stream in chunks of about 20 tokens and holds each chunk until it passes. High-risk topics use a full check before any text appears. No single layer is trusted alone.

**Logging:** The user's answer never waits for the log. The service writes events asynchronously, redacts them, and applies consent before anything reaches a review or training store.

### 6. Release and data loop

1. **Gate:** Pass the offline suite and a human red team.
2. **Shadow:** Copy a small share of traffic to the new model, and hide its answers. This tests latency, errors, cost and safety scores. It cannot test satisfaction, because no user sees the answer.
3. **Canary:** Serve 1% of users, then 5%, and watch the limits.
4. **A/B test:** Randomize by user, so that one person sees one model across all turns.
5. **Ramp:** Move to 100% in steps, and keep the old release warm for one week.

**Test size:** Suppose 60% of users have a resolved conversation and we want to detect a change of 0.5 points. Each arm needs about 16 x 0.6 x 0.4 / 0.005^2 = 153,600 users. With 10% of users in the test, each arm sees 50,000 users per day, so this takes at least 3 to 4 days. Run it for two full weeks anyway, because weekday effects and novelty can mislead a short test.

**Automatic rollback:** Roll back when a severe violation is confirmed, when errors double, when p95 latency passes the target for 10 minutes, or when satisfaction falls beyond its fixed limit. Rollback changes the release pointer, so it takes minutes. The previous release must stay compatible with stored conversations.

**Data loop:** Sample chats for review in three groups. The first is random, the second is low-rated, and the third is uncertain or new. Keep the random group, because it is the only unbiased view of quality. Each confirmed failure first becomes an evaluation case. New training examples then cover the same skill with different prompts, so the test stays clean.

**Trade-offs:**

| Decision | Choice | What we give up |
|---|---|---|
| Pretrain or adapt | adapt a base model | control over the base data |
| Preference method | DPO first, then RL on checkable tasks | some peak quality that online sampling could give |
| Safety | constraint and separate layers | some helpful answers near the policy line |
| Knowledge | retrieval for facts, training for behavior | about 120 ms and an index to maintain |
| Model size | router over two models | simplicity, and some answers go to the wrong model |
| Batching | cap the batch to protect first-token time | the highest possible throughput |
| Output check | hold about 20 tokens | about half a second before the first text |
| Quantization | 8-bit if it passes the gate | possible small losses on rare slices |
| Privacy | opt-in data and short retention | a large amount of training signal |
| Training rhythm | monthly models, daily policy updates | speed, in exchange for a real gate |

**Failure modes and monitoring:**

| Failure | How we see it | Response |
|---|---|---|
| A new release harms one group | satisfaction by language, topic, tenure and device | roll back, then add the slice to the gate |
| Severe unsafe answer | output classifier, user reports, random audits | block the pattern today, retrain later |
| Safety service is down | health check and timeout rate | show a clear error or a safe fallback, and never skip the check |
| Retrieval is down | error rate and empty results | answer without citations, and say that fresh facts are unavailable |
| Zone loss or traffic spike | queue time and KV cache use | shift to the small model, shorten answers, then shed load by tier |
| Topics drift | embedding distance from last month's traffic | sample the new topics for review |
| Feedback loop narrows the model | falling variety of answers, more synthetic data | cap synthetic share, and keep fresh human data |
| Organized false feedback | bursts of clicks from linked accounts | cap weight per user, and hold unusual bursts |
| Personal data leaks into a dataset | canary strings and scheduled scans | stop the run, clean the data and retrain |
| Judge drifts from people | weekly agreement check | recalibrate, and pause gates that use the judge |

Page the on-call engineer for safety, errors, first-token latency and queue time. Review quality, refusal rate, answer length, cost and slices each day.

**Follow-ups:**

1. **Offline metrics improve, but online satisfaction drops:** First stop the ramp, and roll back if a limit is broken. Then work from cheap checks to costly ones.
   1. **Is the drop real?** Check the assignment ratio, logging and the confidence interval. A broken experiment is a common cause.
   2. **Is the model even the cause?** Compare latency, errors, truncated answers and interface changes between the arms. A better but slower model can lose.
   3. **Is the drop in one segment?** Split by language, topic, turn number, new or old user, router path and device. An average can hide one bad group.
   4. **Did behavior change?** Compare length, refusal rate, tone, number of questions and formatting.
   5. **Is the offline suite wrong?** Replay recent consented online prompts through both models, and ask people to compare them blind. If people prefer the old model here, the suite no longer matches traffic. If the judge disagrees with people, the judge is biased.
   6. **Is the online metric wrong?** Fewer thumbs-up clicks can follow from correct refusals or less flattery. Check task resolution and repeat questions as well.
   7. **Fix the process:** Add the failing slice to the gate, and record how well past offline gains predicted online gains.
2. **DPO, PPO or GRPO:** DPO is simple and stable, but it learns from fixed pairs and can go stale as the policy moves. PPO samples from the current policy and needs a value model, so it costs more memory and tuning. GRPO drops the value model and compares answers within a group. I start with DPO, and I use GRPO where a checker gives a reliable reward.
3. **Reward gaming:** Compare the learned reward with human ratings on fresh samples at each checkpoint. A reward that rises while the ratings stay flat or fall is the main sign. Also watch answer length, repeated phrases and the KL distance from the starting model. Stop at the last checkpoint where people still agree with the reward, add the bad samples to the reward model's training data, and then continue.
4. **Better win rate with answers 40% longer:** Do not ship yet. Compare within length bands, or ask raters to compare answers cut to a similar length. If the win disappears, the gain came from length. If it stays, check the cost. Output grows by 40%, so decode cost grows by about the same share, and users wait longer for the end. Then retrain with a length budget.
5. **Training directly on clicks:** Clicks are useful but dangerous as a direct target. Few users click, and those who do are not typical. They reward flattery and agreement, and they cannot judge facts well. I use clicks to choose what people review. If clicks enter training, I use a method for unpaired labels such as KTO, cap the weight per user, and keep factuality and safety gates independent of clicks.
6. **Deletion after training:** Delete the chat from live stores at once and from backups on a fixed schedule. The consent reference links the user to every example, so the next dataset version excludes it. The trained weights do not change at once. State this in the privacy policy, retrain on a regular schedule, and involve legal counsel on what the law requires.
7. **Cut serving cost by half:** Measure the cost per resolved conversation first. Then try prefix reuse and shorter prompts, because they do not change the model. Next, send more turns to the small model, shorten answers, use 8-bit weights and scale the fleet down at night. In my estimate, the large model uses 108 of 138 GPUs while it serves 30% of turns. The router share is therefore the strongest control.
8. **Hidden instructions in a retrieved page:** Treat retrieved text as data. Mark it clearly, train on attack examples and scan passages before use. These steps reduce the risk but do not remove it. The real limit is permission. The chatbot has no actions at launch, it retrieves only what this user may read, and it does not load links or images from retrieved text.
9. **Context longer than the budget:** Keep the system rules, the newest turns and the facts that the user stated as constraints. Summarize older turns, and store the summary with links to its source turns. Retrieve an old turn when the user refers to it. Test this with chats that hide a key fact in turn 1 and ask for it in turn 20.
10. **A new language:** Build the evaluation slice first with native speakers, including local safety cases. Measure the current model. Add native SFT and preference data where it fails, because translated data misses tone and culture. Launch as a canary in that language with its own gates, since the safety classifier may also be weaker there.

**What a strong answer shows at each level:**

The report has no level tag, so these bars are this bank's judgment.

- **L4, or a new PhD:** The candidate explains SFT, reward models and DPO correctly. The design covers data cleaning, a basic serving path and an A/B test. Prompts are needed for failure cases.
- **L5:** The candidate drives the discussion and does the arithmetic. Safety is separate from the scalar reward. The design names length bias and over-refusal without a hint, and it has gates, a canary and a rollback rule.
- **L6:** The candidate links data, rewards, evaluation and serving into one loop, and chooses where to spend rater time and GPUs. They explain why offline gains fail online, how a learned reward can be gamed, and what evidence would change the plan. They also say what not to build in the first version.

**Common mistakes:**

- The candidate spends 20 minutes on boxes and never defines a good response.
- Safety is one more weighted term in the reward.
- Thumbs-up clicks become the training target.
- The evaluation cases also enter the training data.
