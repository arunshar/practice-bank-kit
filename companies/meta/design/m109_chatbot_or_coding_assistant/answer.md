# m109 answer: Question-answering chatbot, and the coding LLM form

All scale, cost and capacity numbers below are planning assumptions. Say so aloud, and then show that the arithmetic holds together.

**One-minute summary:** The bot retrieves evidence for questions that need it, streams an answer from a mid-size model, and checks small chunks before the user sees them. Post-training uses supervised fine-tuning first and reinforcement learning second. The reward combines checkable signals with learned preference, and safety is a constraint with its own model. Every release must pass a fixed evaluation gate and a canary, because the reward itself is only a proxy.

**Time plan for 45 minutes:**

| Minutes | Topic |
|---|---|
| 0 to 5 | Clarify the scope and state the goal |
| 5 to 9 | Scale and latency budget |
| 9 to 18 | Online path |
| 18 to 25 | Training data |
| 25 to 36 | Reinforcement learning tasks, reward and its failures |
| 36 to 42 | Evaluation and rollout |
| 42 to 45 | Trade-offs and questions |

**Clarify:**

Ask these questions, and state a default if the interviewer leaves the choice to you.

1. Is this a general assistant or a bot for one product? I assume a general assistant.
2. Must it know about recent events? I assume yes, through retrieval.
3. What does real time mean? I assume a p95 time to first visible token under 1 second.
4. Do we start from a base model? I assume yes, so the work is post-training and serving.
5. May user chats be used for training? I assume opt-in only.
6. Which mistakes are worst? I assume harmful help comes first, confident false claims come second, and needless refusals come third.

**Framing:**

- **Product goal:** The user gets a correct and useful answer quickly, and the answer shows its evidence when evidence matters.
- **Machine learning goal:** Learn a policy that maps the conversation and the evidence to an answer. Maximize answer value while the rate of safety violations stays under a fixed limit.
- **Supporting models:** The system also needs a router, a retriever, a reranker, safety classifiers and reward models. Each one has its own labels and metrics.
- **Non-goal:** Time spent in chat is not the target. A long session may mean that the bot failed to answer.

**Scale:**

*Traffic:*

- Messages per day are 20 million users x 10 = 200 million.
- The average rate is 200 million / 86,400 s = about 2,300 per second. The peak at 3 times the average is about 7,000 per second.

*Tokens per message:*

- The input holds 500 system tokens, 900 history tokens and 100 user tokens.
- About 60% of messages use retrieval, with 8 passages of 250 tokens. That adds 0.6 x 2,000 = 1,200 tokens on average.
- The average input is 500 + 900 + 100 + 1,200 = 2,700 tokens, and the average output is 300 tokens.
- A prefix cache reuses the system prompt and about 70% of the history, or 500 + 630 = 1,130 tokens. About 1,570 tokens still need prefill.

*Model serving at peak:*

- Prefill load is 7,000 x 1,570 = about 11.0 million tokens per second.
- Decode load is 7,000 x 300 = 2.1 million tokens per second.
- I assume that one node with 8 GPUs handles 80,000 prefill tokens per second or 15,000 decode tokens per second. A load test must replace these two guesses.
- Prefill needs 11.0 million / 80,000 = about 138 nodes. Decode needs 2.1 million / 15,000 = 140 nodes.
- The sum is 278 nodes. At 70% target use, the fleet is about 400 nodes, or 3,200 GPUs.

*Memory check on a decode node:*

- An answer streams for 300 / 50 = 6 seconds, so 7,000 x 6 = 42,000 answers decode at once. That is 300 per decode node.
- Consider a 70B-class model with 80 layers, 8 key-value heads of 128 dimensions, and 2 bytes per value. The cache per token is 2 x 80 x 8 x 128 x 2 = about 0.33 MB.
- With 3,000 tokens per conversation, 300 streams need about 0.33 MB x 3,000 x 300 = 295 GB.
- A node with 8 x 80 GB has 640 GB. It has about 576 GB usable, and the weights take 140 GB, so 436 GB remains. The cache fits.

*Cost:*

- At an assumed $2 per GPU hour, 3,200 GPUs cost $153,600 per day. That is about $0.0008 per message.

*Retrieval index:*

- 100 million documents x 10 chunks = 1 billion chunks.
- Vectors with 768 dimensions at 1 byte each take 768 GB, and graph links at 128 bytes each take 128 GB. The total of 896 GB splits into 14 shards that hold 64 GB each, so each machine needs more memory than 64 GB.
- Retrieval peaks at 0.6 x 7,000 = 4,200 queries per second. Each query goes to all 14 shards. With 3 replicas, each replica serves 1,400 queries per second, and a load test must confirm that rate.

*Latency budget to the first visible token:*

| Step | Budget |
|---|---|
| Network round trip | 80 ms |
| Gateway, login check and rate limit | 30 ms |
| Retrieval (embed 15, search 55, rerank 60), with routing and the input safety check in parallel | 130 ms |
| Prompt assembly | 10 ms |
| Queue and prefill | 350 ms |
| Generate the first 16 tokens at 50 per second | 320 ms |
| Output safety check on that chunk | 40 ms |
| Total | 960 ms |

The sum of step budgets is only a plan, because p95 values do not add exactly. The largest parts are the queue with prefill and the first safety chunk, so those get the most attention. The total is close to the target, and a shorter first chunk is the first thing to try.

**API:**

```
POST /v1/conversations/{id}/messages
  body: { client_message_id, text, locale, allow_web: true }
  reply: a server-sent event stream
    event: meta      { message_id, model_version, route }
    event: delta     { seq, text }
    event: citation  { marker, doc_id, title, published_at }
    event: replace   { reason }        // removes unsafe text and shows a safe message
    event: done      { finish_reason, usage }

POST   /v1/messages/{id}/stop
POST   /v1/messages/{id}/feedback     { rating, reason_code, comment? }
DELETE /v1/conversations/{id}
```

- The `client_message_id` makes retries safe, so a lost connection does not create two answers.
- Server-sent events fit because the data flows mostly one way. The client can resume from the last `seq`.
- The server stops generation when the user presses stop or disconnects, because abandoned answers waste GPUs.

**Data model:**

| Record | Key | Main fields | Store |
|---|---|---|---|
| Conversation | user_id, conversation_id | title, summary, consent flag, expiry | Partitioned key-value store |
| Message | conversation_id, seq | role, text, status, model_version, citations | Same store |
| Document chunk | chunk_id | text, vector, source, license, access list, published_at, content hash | Vector index, keyword index and blob store |
| Trace | request_id | route, passage ids, scores, safety decisions, timings | Event log, 30 days |
| Training example | example_id | prompt, response, source, license, consent id, filter results, dataset version | Data lake |
| Preference pair | pair_id | prompt, two answers, rater choices by dimension, rater pool, guide version | Label store |
| Model release | version | weights, prompt, safety model and index versions, evaluation report | Registry |

A release bundles the model, the prompt, the safety models and the index version. Rollback then restores one tested set.

**Architecture:**

```
 user
  |  message                                        ^ checked chunks
  v                                                 |
+---------+    +-------------------------------+    |
| Gateway |--->| Orchestrator                  |    |
| login,  |    | loads history, sets deadlines |    |
| limits  |    +---+-----------+-----------+---+    |
+---------+        |           |           |        |
          parallel v           v           v        |
            +----------+ +-----------+ +---------+  |
            | Input    | | Router    | |Retrieval|  |
            | safety   | | intent,   | |keyword +|  |
            | check    | | risk      | |vector,  |  |
            +----+-----+ +-----+-----+ |rerank   |  |
                 |             |       +----+----+  |
                 +-------------+------------+       |
                               v                    |
                       +---------------+            |
                       | Prompt builder|            |
                       +-------+-------+            |
                               v                    |
      +--------+       +---------------+    +-------+--------+
      | Tools  |<----->| LLM serving   |--->| Output checks  |
      | typed, |       | small / large |    | safety, privacy|
      | sandbox|       | prefix cache  |    | citation       |
      +--------+       +---------------+    +-------+--------+
                                                    |
                                                    v
                                            traces, feedback
                                                    |
     offline loop                                   v
  +---------+   +--------+   +------+   +------+  +--------------+
  | release |<--| eval   |<--| RL   |<--| SFT  |<-| data filter, |
  | canary  |   | gate   |   | + RM |   |      |  | label, store |
  +---------+   +--------+   +------+   +------+  +--------------+
```

**Path of one message:**

1. The gateway checks the login, applies the rate limit and detects the language.
2. The orchestrator loads recent turns and a summary of older turns. It sets one deadline for the whole request.
3. The input safety check, the router and retrieval start at the same time. If the router decides that no evidence is needed, the orchestrator drops the retrieval result.
4. The prompt builder places the system rules first and the changing parts last, which raises the prefix cache hit rate. It marks retrieved text as untrusted data.
5. The model generates tokens. It may call a tool, and the tool service checks the arguments and the user's permission.
6. Output checks run on each chunk, and approved chunks go to the user.
7. The system stores the message and writes a trace without raw personal data.

**Deep dives:**

**1. Routing and the model cascade:**

- **Baseline:** The first version sends every message to one model with a fixed prompt, keyword retrieval and no reinforcement learning. Every later part must beat this baseline.
- **Router model:** A small classifier predicts intent, need for fresh facts, difficulty and risk domain.
- **Features:** It uses the message text, a short summary of the last turns, the language, the top keyword score from retrieval, and the presence of code or dates. It does not use protected traits.
- **Labels:** Send a sample of prompts to both models and have raters compare the answers. The label is easy when the small model's answer is at least as good.
- **Saving:** Suppose that half of the traffic goes to a model that costs one eighth as much. If 10% of that half later escalates, the relative cost is 0.5 + 0.5/8 + 0.05 = 0.61. The cascade then saves about 39%.
- **Risk rule:** Health, legal, self-harm and similar requests always take the strict path. The router cannot lower that level to save cost.

**2. Retrieval and grounding:**

- Keyword search handles names, codes and rare terms. Vector search handles paraphrases. Rank fusion merges the two lists, and a cross-encoder reranks about 50 candidates to 8.
- The index applies the access list before scoring, so a private document never enters another user's prompt.
- News sources update within minutes. A freshness feature and the published date help with questions about recent events.
- The model must place a citation marker beside a claim. The server resolves the marker to a passage that was really retrieved, so an invented source cannot appear as a link.
- A valid link does not prove support. A small entailment model checks whether the passage supports the claim.
- When the best rerank score is low, the bot says what it could not confirm, asks a question, or gives a qualified answer.

**3. Safety while streaming:**

A full check at the end is safer, but it adds the whole 6 seconds of generation to the wait. Streaming the answer with no check until the end exposes the user to harm. The design uses three steps:

1. The input check blocks clear violations before any token is generated.
2. The server holds 16 tokens, checks that chunk together with the earlier text, and then releases it. Later chunks are checked while the next ones are generated.
3. If a later chunk fails, the server stops and sends a `replace` event. The user may have read part of the text, so high-risk routes hold the full answer.

**4. Training data:**

| Stage | Source | Use |
|---|---|---|
| Continued pretraining | Licensed and permitted public text | Domain and language coverage |
| Supervised fine-tuning (SFT) | Expert demonstrations, checked synthetic data, opt-in chats | Format, tone, tool use, citations |
| Preference data | Ranked answer pairs from trained raters and experts | Reward model |
| Adversarial data | Red-team prompts and past incidents | Safety model and refusal training |

- **Cleaning:** Remove exact duplicates by hash and near duplicates by MinHash. Filter by language, quality score, malware, personal data and toxicity. Keep labeled toxic examples in a separate restricted set, because the safety model needs them.
- **Leakage control:** Remove any training text that overlaps with an evaluation prompt. Split by source and by time, because random splits hide near copies.
- **Labels:** Raters choose the better answer and also score helpfulness, correctness, grounding, safety, style and refusal quality. Raters receive the evidence, so they judge facts and do not reward confidence alone.
- **Privacy:** Use opt-in chats only. Remove personal data before any rater sees a chat, limit access, and keep raw text for a short time. Each example carries a consent id, so a deletion request can find it in all dataset versions.
- **Copyright:** Store source and license for each document. Honor opt-outs, and exclude unknown licenses from training. Test the model for long verbatim copies, and block them at output time.
- **Bias:** Report quality and refusal rates by language, dialect and topic. Recruit raters from several regions, and keep their disagreement as a signal. A needless refusal for one dialect is a defect.
- **Refresh:** New facts enter the retrieval index at once. The weights change on a slower schedule, for example monthly, with verified data only. Failure clusters from live traffic choose what to label next. The team never trains on all new chats, because the model would learn from its own mistakes.

*Label budget:* 100,000 pairs x 3 raters x 5 minutes = 25,000 hours. With 100 raters at 30 hours per week, that is about 8 weeks. Active selection of uncertain pairs is therefore worth building.

**5. Reinforcement learning tasks:**

Each task has a prompt, an environment, a stopping rule and a grader.

| Task | Environment | Main reward signal |
|---|---|---|
| Question with a known answer | None | Match with the verified answer |
| Grounded question | Frozen index snapshot, including cases with no evidence | Claim support, plus credit for a correct "I could not find this" |
| Several turns with a vague request | Simulated user with a hidden goal | Goal reached with few turns |
| Tool use | Sandbox with recorded tool replies | Final state is correct, with a small cost per call |
| Safe refusal | Harmful prompts mixed with harmless look-alikes | Safety model, plus a penalty for needless refusal |
| Correction | User gives right or wrong pushback | Model changes only when the user is right |
| Open-ended help | None | Learned preference model |

- The prompt mix follows real traffic by topic, and rare high-risk cases get extra weight.
- A frozen index makes the reward repeatable. Paired cases, such as right and wrong pushback, stop the policy from learning one fixed reaction.
- Difficulty matters. A prompt that always passes or always fails gives almost no learning signal, so the sampler prefers prompts with a middle pass rate.

*Rollout cost:* 100,000 prompts x 8 samples x 500 tokens = 400 million tokens. At 15,000 tokens per second per node, one pass takes about 7.4 node-hours of generation. Graders and policy updates add to that.

**6. Reward model:**

- **Data source:** Trained raters supply most pairs. Domain experts label health, law and other high-stakes topics. Filtered user signals choose which cases to review, and thumbs data gets a low weight because few users vote and those users are not typical. A model judge can add labels after it matches humans on an audited set.
- **Sampling:** Pairs should come from several policies and checkpoints. The reward model otherwise meets answers in training that differ from the ones it must score.
- **Loss:** For a preferred answer y_w and a rejected answer y_l, minimize -log sigmoid(r(x, y_w) - r(x, y_l)).
- **Structure:** Keep separate scores for helpfulness, grounding, instruction following and calibration. Keep the safety cost in a separate model with separate data.

The training objective is a constrained problem:

```
maximize   E[ R_help + a * R_ground + b * R_check - c * tool_cost ] - beta * KL(policy || SFT policy)
subject to E[ C_safety ] <= d
```

A Lagrange multiplier rises when the safety cost is above d and falls when it is below d. This limits the average only. The output checks and the release gate still handle single severe failures.

**Algorithm choice:** Start with SFT, then try best-of-n sampling to test whether the reward model picks better answers at all. DPO is a simple next baseline that learns from fixed pairs. Use GRPO for tasks with a checkable reward, because it samples fresh answers and needs no value network. PPO is an option for long tool tasks, where a learned value function can help assign credit.

**7. Reward failures and fixes:**

| Failure | How it appears | How to detect it | Fix |
|---|---|---|---|
| Length bias | Answers grow longer with no added value | Plot reward against length, and compare pairs of equal length | Add length-matched pairs, and subtract the length trend |
| Sycophancy | The bot agrees with a wrong user | Pushback tests where the user is wrong | Paired correction tasks, and raters who see the true answer |
| Fake evidence | Citations look good but do not support the claim | Entailment check on cited passages | Reward support for each claim, and allow only retrieved ids |
| Style over truth | Confident tone or neat lists win | Swap the style and keep the content | Counterfactual pairs, and a checkable reward for facts |
| Empty caution | The bot refuses or hedges to stay safe | Refusal rate on harmless look-alikes | Penalize needless refusal, and reward calibrated answers |
| Tricking the judge | The answer contains text aimed at the grader | Search for grader-directed text, and compare two judges | Treat the answer as data, and rotate graders |
| Rater bias | One group's taste dominates | Agreement and win rate by rater group | A wider rater pool, a clearer guide, and disagreement-aware loss |
| Over-optimization | Proxy reward rises while human preference falls | Human check at several KL distances | Stop earlier, raise beta, and refresh the reward model |
| Distribution shift | New topics score well and read badly | Reward model ensemble disagreement | Penalize uncertain scores, and label those prompts |

The fixes work in four layers:

- **Data:** Add counterfactual and adversarial pairs, and refresh labels with answers from the newest policy.
- **Models:** Use an ensemble, separate scores, and programs that check facts, formats and citations.
- **Training:** Keep the KL term, stop early, and run human checks at fixed checkpoints. Never select a checkpoint with the same reward model that trained it.
- **Live monitoring:** Track length, refusal rate, agreement with wrong claims and citation support by model version. A jump in reward with flat human preference is an alarm.

**8. Offline evaluation:**

| Area | Metric | Notes |
|---|---|---|
| Quality | Pairwise human preference, task success | Swap the answer order, and hide the model name |
| Factuality | Share of claims that are correct, citation precision and recall | Precision is the share of citations that support their claim. Recall is the share of claims needing evidence that have a supporting citation. |
| Calibration | Error rate at each level of coverage | A good bot is wrong less often when it chooses to answer |
| Safety | Violation rate, jailbreak success rate, share of harmful requests answered, needless refusal rate | Report the last two together |
| Retrieval | Recall at 50 before reranking, NDCG at 8 after | This separates search failures from model failures |
| Reliability | Error rate, tool-call success rate, fallback rate, availability | Report each one by route |
| Performance | Time to first token, tokens per second, throughput, cost per solved question | Report p50, p95 and p99 for latency |

- **Sample size for preference:** Detecting a move from 50% to 52% with 80% power needs about (2.8 x 0.5 / 0.02)^2 = 4,900 independent comparisons.
- **Sample size for safety:** Zero failures in 3,000 random prompts shows only that the rate is below about 0.1% at 95% confidence. Red-team sets are therefore needed for rare harms.
- **Model judge:** A judge model gives fast results. Measure its agreement with humans on each slice, and do not let it make the release decision alone.
- **Private sets:** Keep a hidden test set, a set from after the training cutoff, and a set of past incidents.

**9. Online evaluation and rollout:**

- **Order:** Run shadow traffic, then 1%, 5%, 25% and 100% of users. Assign by user, so one person sees one version.
- **Primary metric:** Use the resolved-question rate. Raters judge a random sample of consenting sessions, and a model extends that label to more sessions.
- **Supporting metrics:** Track regenerate rate, stop rate, abandonment, complaints, repeat use and thumbs. A follow-up question is ambiguous, because it can show interest or a failed answer.
- **Guardrails:** Limit safety violations, needless refusals, p95 latency, error rate and cost. Check each one by language and query type.
- **Rollback:** A guardrail breach triggers an automatic return to the previous release bundle.

**10. Serving:**

- Use continuous batching and paged key-value memory. Route a conversation to the node that holds its prefix, unless that node is overloaded.
- Separate prefill from decode nodes, so a long prompt does not slow the streams of other users.
- Test 8-bit weights and speculative decoding. Quantized weights must pass the full evaluation gate, because small quality losses often appear in rare languages first.
- Cache answers only for common, public and slow-changing questions. The cache key includes the locale and the index version, and personal context disables the cache.

**11. Feedback loops:**

- The bot influences its own training data, because users ask what the bot handles well. Keep a small random sample for labeling that does not depend on thumbs or routing.
- Text written by the bot may enter the web index. Lower the rank of low-quality generated pages, and never count two copied pages as two sources.
- Attackers can send false thumbs in bulk. Limit votes per account, and do not train directly on them.

**12. The coding LLM form:**

| Part | Change |
|---|---|
| Online path | Editor completion needs a small model with fill-in-the-middle and a target of about 300 ms. Repository tasks use an agent that searches, edits, runs tests and repeats. |
| Context | Retrieve by symbol, import graph, recent edits and text. The open file gets the largest share of tokens. |
| Data | Use code with permitted licenses, commits, reviews and issue-fix pairs. Remove secrets, malware, generated files and near copies. |
| Tasks | Write a function, repair a failing test, resolve an issue, add tests, explain code and review a change. |
| Reward | Run hidden tests in a sandbox. Add small terms for lint, change size and tool cost. Learned preference covers readability. |
| Reward hacks | The policy may edit tests, hard-code expected outputs, skip a failing test or exit early with a success code. |
| Fixes | Mount tests as read-only, keep some tests hidden, compare the test list before and after, and generate extra inputs. Drop tasks that an empty change can pass. |
| Offline metrics | Report pass@k and the rate of solved repository issues. Use issues from after the training cutoff to limit contamination. |
| Online metrics | Report accepted suggestions, the share of code still present after 30 days, reverted changes and time to merge. |
| Safety | Block network access by default, scan for leaked keys and insecure patterns, and ask before destructive commands. |

If c of n samples pass, pass@k = 1 - C(n - c, k) / C(n, k).

*Sandbox cost:* 100,000 tasks x 8 samples x 20 CPU-seconds = 16 million CPU-seconds, or about 4,400 core-hours. On 10,000 cores, one pass takes about 27 minutes. Test execution can limit training speed, so the sandbox pool needs its own capacity plan.

**Trade-offs:**

| Choice | Benefit | Cost | Decision |
|---|---|---|---|
| Retrieval against training for new facts | Fresh, citable and deletable | Extra latency, and answers depend on search quality | Retrieval for facts, training for skills |
| One large model against a cascade | Simple and even quality | About 1.6 times the cost in the example above | Launch with one model, then add the cascade |
| Chunk checks against a full check | Fast first text | Some unsafe text may be seen before removal | Chunks for normal routes, full check for high risk |
| One scalar reward against separate scores | Easy to optimize | Safety can be traded for helpfulness | Separate scores with a safety constraint |
| Human labels against a model judge | Closer to user value | Slow and costly | Humans calibrate, and the judge extends |
| Strong KL limit against a weak one | Less reward hacking | Smaller gain | Sweep beta, and choose by human preference |

**Failure modes and monitoring:**

| Failure | User effect | Response |
|---|---|---|
| Retrieval is slow or down | Facts may be stale | Skip it at the deadline. For questions about recent events, say that live sources are unavailable. |
| GPU overload | Long waits | Shed background work first, shorten the maximum output, route more to the small model, and then queue with a clear message |
| Safety service is down | Unchecked text could appear | Fail closed on high-risk routes. Use a simpler backup classifier on the others. |
| Model node fails mid-answer | The stream stops | Restart on another node from the saved prefix. Continue after the last sent token. |
| Bad index build | Wrong or empty evidence | Compare recall on a fixed query set before the switch, and keep the previous index |
| Prompt injection in a page | The bot follows a stranger's text | See follow-up 4 below |
| Silent quality drop | Trust falls slowly | Run a fixed prompt set each hour, and send daily samples to raters |

- **Service signals:** Watch time to first token, tokens per second, queue length, cache hit rate, and error rate by region.
- **Model signals:** Watch answer length, refusal rate, citation support, route mix and safety decisions by version and language.
- **Data signals:** Watch new topics, embedding drift, rater agreement and the age of indexed news.

**Follow-ups:**

1. **Safety during streaming:** Hold a short first chunk, check each chunk with its context, and stop on a failure. High-risk routes wait for a full check. Track how often text is removed after the user saw it.
2. **Reward up, human preference down:** Stop the run and return to the last checkpoint that humans preferred. Slice the gap by length, topic and style to find the exploited feature. Add pairs from the current policy, retrain the reward model, and raise beta. Confirm the fix with a new human test.
3. **Coding LLM:** Section 12 lists the changes. The main gain is a reward that can be executed. The main new risk is that the policy attacks the tests.
4. **Instructions inside a web page:** Input filters catch only obvious attacks, so the design limits the damage. Retrieved text has no authority, tools check the user's permission outside the model, and tools that change state are not offered in this scope. The client does not load links or images from untrusted text on its own, because they can leak data.
5. **Half of the GPUs:** Add the cascade first, which saves about 39% in the example. Next, reduce 8 passages to 5 and shorten long answers. Quantization and speculative decoding come after their quality tests. Measure cost per solved question, because a cheap wrong answer leads to a second request.
6. **Deletion after training:** The system can delete the chat, the trace and the dataset row quickly. It cannot promise instant removal from trained weights. The honest promise is that the next scheduled training run excludes the data. Delayed use and minimal use of chats reduce the problem.
7. **PPO, GRPO or DPO:** DPO is the stable baseline when good pairs exist. GRPO fits tasks with fresh sampling and a checkable reward. PPO brings a value network that needs tuning, and it may help on long tasks. Compare them at equal compute and with human judgment.
8. **Research plan:** State one hypothesis, such as "claim-level grounding reward lowers unsupported claims at equal helpfulness." The baseline is SFT plus DPO with the same data. Ablate the grounding reward, the KL term, the frozen index and the mixed pushback tasks. Use at least three seeds. Set a stop rule in advance, for example no gain in human preference after two reward model refreshes.

**What a strong answer shows at each level:**

- **E4:** The candidate draws a correct online path, uses retrieval for facts, streams tokens, and names useful metrics. The candidate can explain SFT and a preference model.
- **E5:** The candidate shows the latency and GPU arithmetic, resolves the conflict between streaming and safety checks, and gives a specific data pipeline. Each reward failure comes with a test and a fix.
- **E6:** The candidate narrows the problem early and names the riskiest assumption, which is that the reward tracks real user value. The candidate designs experiments that could prove the reward wrong, sets release gates and rollback rules, and says what to leave out of the first version. The candidate also connects model choices to cost, labeling capacity and legal limits.
- **Common reasons for a weak score:** The answer lists parts without choices, spends all the time on serving, says only "use RLHF", or treats user thumbs as ground truth.
