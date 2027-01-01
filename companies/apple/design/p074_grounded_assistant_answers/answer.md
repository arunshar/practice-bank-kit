# p074 answer: Grounded spoken answers for a voice assistant

**Short version:** I split the system into five stages: tool execution, evidence selection, generation, verification and voice formatting. Code decides which facts must be said, and the model only decides how to say them. Numbers, times and names enter the reply through slots, so the model never retypes them. A verifier checks each sentence before it is spoken, and a template reply is always available as a fallback.

All traffic, speed and error figures below are my interview assumptions. None of them is an Apple figure.

## **Clarify:**

I would ask these questions first, and I state the default that I use if the interviewer has no preference.

| Question | Default |
|---|---|
| Do the tools and the speech models already exist? | They exist, and I own the path from request to reply text. |
| May the model answer from its own knowledge? | It may not. World facts need a search tool result. |
| How long may a reply be? | The target is 25 words, and the hard cap is 45 words. |
| How fast must speech start? | The target is 0.8 s at the median and 1.5 s at the 95th percentile. |
| Can tools change things? | Some can, so they need confirmation and a success receipt. |
| Which error is worse, a false reply or a refusal? | A false reply is worse, but I track both. |

**ML framing:** This is conditional text generation with a hard support constraint. The input is the request, a small set of typed evidence and a list of required facts. The output is one or two spoken sentences, a clarifying question, or an honest statement that the answer is unavailable. Two smaller learned tasks support it, which are evidence ranking and claim verification.

**Goal:** I maximize the share of requests that are solved in one turn. The unsupported claim rate, the latency and the reply length are guardrails.

## **Scale:**

**Traffic:**

- 100M users x 5 requests = 500M requests per day.
- 500M / 86,400 s = about 5,800 requests per second on average.
- A peak factor of 3 gives about 17,400 requests per second.
- I assume that 40% of requests fit a fixed template, such as a timer or a simple alarm. The remaining 60% reach the generator, which is about 10,400 per second at peak.

**Speech length:**

- Normal speech runs at about 150 words per minute, or 2.5 words per second.
- 25 words take 10 s, and 45 words take 18 s.
- At about 1.33 tokens per word, the 45-word cap is about 60 output tokens.

**Prompt size:**

| Part | Tokens |
|---|---|
| Fixed instructions, cached as a prefix | 400 |
| Selected evidence | 600 |
| Recent turns and summary | 300 |
| User state | 200 |
| Total | 1,500 (1,100 not cached) |

**Accelerators, if every generated reply ran on servers:**

- I assume a small model that handles 60,000 prompt tokens per second or 10,000 output tokens per second on one accelerator under batching.
- One request needs 1,100 / 60,000 + 60 / 10,000 = 18.3 ms + 6 ms = 24.3 ms of accelerator time.
- 10,400 x 0.0243 = about 253 busy accelerators. At 60% utilization, that means about 420.
- If raw payloads of 8,000 tokens replaced the 600 selected tokens, one request would need 8,500 / 60,000 s + 6 ms = 148 ms. The fleet would be about 6 times larger. Evidence selection therefore pays for itself in cost as well as accuracy.

**Latency budget at the 95th percentile:**

| Step | Time |
|---|---|
| Detect end of speech and finalize the transcript | 200 ms |
| Resolve intent and plan the tool call | 150 ms |
| Run the tool | 500 ms |
| Select evidence and required facts | 40 ms |
| Produce the first token | 150 ms |
| Finish a 20-token first sentence at 100 tokens per second | 200 ms |
| Verify that sentence | 60 ms |
| Start speech synthesis | 100 ms |
| Total | 1,400 ms |

The total leaves 100 ms of slack. Adding the 95th percentile of each step usually overstates the true total, so this budget is cautious.

**Trace storage:** A 1% sample from users who opted in gives 5M traces per day. At 6 KB each, that is 30 GB per day and 2.7 TB for 90 days.

## **API:**

The reply service has one main call. Tool execution happens before it.

```
POST /v1/reply                      (streams sentences)
{
  "turn_id": "t-81",
  "request": {"text": "Is my flight tonight on time?", "asr_confidence": 0.94},
  "intent": {"name": "flight_status", "slots": {"date": "today"}},
  "tool_results": [ToolResult, ...],
  "context_ref": "session-12",
  "limits": {"target_words": 25, "max_words": 45, "deadline_ms": 900},
  "surface": {"screen": false, "locale": "en-US"}
}

each streamed event
{
  "sentence": "No, it's delayed 75 minutes.",
  "fact_ids": ["f1", "f2"],
  "kind": "answer | clarify | unavailable | template",
  "verified": true
}
```

- `turn_id` makes a retry safe, because the service returns the stored result for a repeated turn.
- Each tool registers a schema. The schema marks the type, unit, sensitivity and trust level of every field, and it names the fields that must be spoken in each state.
- `POST /v1/feedback` records signals such as an interruption, a correction or a repeated request for the same `turn_id`.

## **Data model:**

```
ToolResult    {call_id, tool, schema_version, status: ok|empty|error|timeout,
               as_of, expires_at, payload}

EvidenceFact  {fact_id, call_id, json_path, type, value, unit,
               spoken_form, as_of, trust: typed|free_text,
               derived_from: [fact_id], required: bool, priority}

TurnState     {turn_id, user_text, reply_text, fact_ids_used, created_at}

Memory        {key, value, source: user_said|tool|setting, as_of, expires_at}

ReplyTrace    {turn_id, model_version, prompt_version, facts_offered,
               facts_used, verifier_scores, decision, word_count, latencies}
```

- An `EvidenceFact` is the unit of grounding. It points to an exact field in an exact tool result, so every spoken claim can be traced.
- Code computes derived facts. In the flight example, code subtracts 17:05 from 18:20 to get 75 minutes and stores both source ids.
- `spoken_form` holds text that is ready to be read aloud, such as "6:20 PM" for `18:20`.
- `Memory` always has a source and an age. An old value is never presented as current.

## **Architecture:**

```
 speech -> ASR -> intent + tool planner ----clarify?----> ask one question
                        |
                        v
                  tool executor  (schema check, timeout, freshness)
                        |
                        v
   history --+   evidence builder
   memory  --+-> (extract, derive, rank, mark required facts)
                        |
          +-------------+-----------------+
          | simple or high-risk intent    | all other intents
          v                               v
     template reply              grounded generator (slots only,
          |                      no tool access, one or two sentences)
          |                               |
          |                               v
          |                      verifier: 1. rules  2. support model
          |                         | pass       | fail
          |                         |            v
          |                         |      one retry, then template
          v                         v            |
          +-----------> voice formatter <--------+
                        (length, units, SSML)
                              |
                              v
                        speech synthesis -> user
                              |
                              v
                  traces, feedback, evaluation
```

**Walk through the flight example:**

1. The planner calls `flight_status` for tonight's flight.
2. The evidence builder extracts the status, the new time and both gates, and it derives the 75-minute delay. The schema marks the status, the new time and a changed gate as required.
3. The field `delay_reason` is null. The builder records it as unknown, so the prompt states that no reason is available.
4. The generator writes: "No, it's delayed {f_delay}. It now leaves at {f_new_time} from gate {f_gate}, which changed from {f_old_gate}."
5. The rules confirm that every slot exists and that all required facts appear. Code then fills the slots, and the support model confirms that each filled sentence follows from the facts.
6. The formatter adds pronunciation marks and counts 18 words. The speech engine starts on the first sentence.

## **Deep dives:**

### 1. Grounding in tool output

- **Typed evidence:** The generator sees extracted facts with ids. It does not see the raw payload.
- **Slots for exact values:** The model writes `{f_new_time}` and code inserts the value. The model cannot change a digit that it never writes.
- **Limited wording around slots:** A slot does not stop a false claim such as "because of weather". The support model checks the words between the slots.
- **A closed instruction:** The prompt says that anything absent from the evidence is unknown. It offers two valid exits, which are a clarifying question and a statement that the information is unavailable.
- **Training against memory:** I fine-tune on examples where the evidence contradicts common knowledge. The model learns to follow the evidence, because memory gives the wrong answer in those examples.

### 2. Model, features and baseline

- **Baseline:** Templates per intent are the first release. They are fast and almost never false, but they read poorly on unusual requests and cover few combinations. This baseline shows how much the model really adds.
- **Second baseline:** I run a prompted general model on the raw payload. It shows how much the evidence stage adds.
- **Chosen generator:** I use a small instruction-tuned model, adapted by supervised fine-tuning and then by preference tuning. A small model is enough because the task is rewriting given facts, and it meets the latency budget.
- **Evidence ranker:** Most fields are chosen by schema rules. A small cross-encoder ranks items only for list results and free text. Its features are the request, the field name, the value, the age of the fact, the trust level and the conversation focus.
- **Verifier:** Rules run first, and a small entailment classifier runs second. Its input is one sentence with its cited facts, and its output is the probability of support.

**Labels:**

| Task | Label source |
|---|---|
| Reply text | Human writers draft replies from evidence, and reviewers check them. Model drafts are used only after they pass the verifier and a human sample. |
| Claim support | Annotators mark each claim as supported, contradicted or not covered. |
| Hard negatives | Code swaps a number, a name, a unit or a negation in a good reply. |
| Required facts | Domain owners mark them by intent and state, and annotators review ambiguous cases. |
| Preference | Raters listen to audio pairs and choose one. They must reject a false reply even when it sounds better. |

I split data by user, tool and time so that similar requests do not leak between training and test. I also hold out some tools completely, which tests how well the system handles a new tool.

### 3. Why hallucination happens, and the guardrails

| Cause | Example | Guardrail |
|---|---|---|
| Evidence is absent | The delay reason is null, and the model supplies one. | The builder marks the field unknown, and the verifier rejects uncovered claims. |
| Memory is out of date | The model recalls an old store closing time. | World facts need a tool result with an `as_of` time. |
| The tool output is ambiguous | Two contacts are named Sam. | The planner asks which one before it answers. |
| Text carries injected instructions | A calendar note tells the assistant to reveal data. | Free text is quoted as data, and the generator cannot call tools. |
| Compression removes too much | "Not refundable" becomes "refundable". | Negations and conditions are stored in the same fact as the value. |
| Training rewards confidence | The model always answers, even with no evidence. | Training includes unanswerable cases with an honest reply as the target. |

**Product guardrails:** The assistant states uncertainty in a few words, such as "as of 3:42". It asks one short question when two readings are likely. Medical, payment and safety intents use reviewed templates only.

**A reward penalty is not a substitute for a check:** Preference tuning lowers the rate of false claims, but it gives no guarantee for a single reply. The verifier runs on every generated reply for this reason.

### 4. Verifier threshold

I work through one operating point. The generator makes an unsupported claim in 3% of replies. The verifier catches 90% of those, and it wrongly flags 2% of good replies.

- True alarms are 3% x 0.90 = 2.7% of replies.
- False alarms are 97% x 0.02 = 1.94% of replies.
- The verifier rejects about 4.6% of first drafts, and 58% of those alarms are correct. Each rejected draft gets one retry, so the template fallback rate from this check is at most 4.6%.
- Missed errors are 3% x 0.10 = 0.3% of replies. With 300M generated replies per day, that is still 900,000 false replies.

This arithmetic drives the design. Slots remove most errors in values before verification. Template-only handling covers intents where even 0.3% is too high. I tune the threshold per intent, because the cost of an error differs by intent.

### 5. Long context

- **History:** I keep the last 3 turns in full. Older turns become a short structured summary, and each summary line keeps the ids of the facts behind it.
- **Resolving references:** A rewrite step turns "what about tomorrow?" into a complete request before planning. The generator then needs very little history.
- **User state:** The state is a table of keys with sources and ages. Only keys that the intent declares are loaded. This rule saves tokens and also limits exposure of private data.
- **Tool payloads:** Schema paths extract fields first. Lists are filtered, sorted and counted by code, so the model never counts 200 items.
- **Trust order:** Fresh tool results come first, then what the user said in this session, then stored memory. A summary can help find a fact, but it cannot support a claim by itself.
- **Overflow:** Each section has its own token limit. Required facts are never cut. If the required facts alone exceed the limit, the assistant asks the user to narrow the request.
- **Testing growth:** I run the same test cases with 0, 10, 30 and 100 added distractor turns, and with payloads padded to 1x, 5x and 20x. I plot factuality against context size. A falling curve points to the selection stage.

### 6. Short replies that keep required facts

- **Plan before writing:** Code sets the required list and the order. The direct answer comes first, then any change that affects the user's next action, then optional details.
- **Coverage check:** The formatter compares used fact ids with required ids. If one is missing, it appends a reviewed template sentence for that fact.
- **Urgent facts go first:** A cancellation must appear in the first sentence. Audio starts before the second sentence is checked, so a late correction would come too late.
- **Length in seconds:** The limit applies to expanded speech. "B14" and "6:20 PM" take longer to say than their written length suggests.
- **Lists:** The assistant gives the count and the top 2 or 3 items, and then it offers more. A screen shows the full list when one exists.
- **Conflict between the two goals:** Required facts win over the 25-word target. If they do not fit within 45 words, the reply gives the most important ones and says that more remain.

### 7. Evaluation

**Offline:**

| Quality | Measure | Release gate |
|---|---|---|
| Factuality | The share of replies with an unsupported claim, judged by annotators | At most 0.5% overall and no failure in the high-risk set |
| Value accuracy | An exact match of times, amounts and names with the tool result | At least 99.9% |
| Required facts | Recall of the required fact ids | At least 99% |
| Usefulness | A task success rating and a pairwise preference on audio | No loss against the live version |
| Honest behavior | Precision and recall of "unavailable" and clarifying replies | Both are tracked, so refusing everything cannot win |
| Length | Median and 95th percentile of spoken seconds | At most 10 s and 18 s |
| Latency | Time to first audio | 0.8 s at the median and 1.5 s at the 95th percentile |

- **Sample size:** To measure a 1% error rate within 0.3 points at 95% confidence, I need 1.96² x 0.01 x 0.99 / 0.003² = about 4,200 replies.
- **High-risk set:** Zero failures in 3,000 independent cases suggest a rate below about 0.1%, by the rule of three.
- **Adversarial set:** It contains null fields, conflicting tools, injected text, false premises, near-duplicate names, old data and unit changes.
- **Counterfactual test:** I change one value in the evidence and rerun. The reply must change to match. This test exposes answers that come from memory.
- **Model as judge:** A judge model scores large volumes. I trust it only after I measure its agreement with human labels, and I recheck it after each model change.
- **Error attribution:** Every failure is tagged as planner, tool, evidence, generator, verifier or formatter. The team then fixes the right stage.

**Online:**

- **Primary metric:** I use the share of requests that are resolved in one turn. A resolved request has no repeat, correction or abandonment within 60 seconds.
- **Diagnostic metrics:** I track the correction rate, repeat rate, interruption rate, abandonment, fallback rate and spoken seconds.
- **Reading the signals:** An interruption can mean that the reply was too long, or that the user already heard enough. I read it together with repeats and corrections.
- **Silent errors:** A user who believes a false reply will not correct it. Online metrics therefore cannot replace audits, and I check a daily sample of consented traces against the tool results.
- **Test size:** With a repeat rate of 8%, detecting a change of 0.2 points needs about 16 x 0.08 x 0.92 / 0.002² = 294,000 requests per arm. I randomize by user and assume a design effect of 2, so I plan for about 590,000.

### 8. Serving and rollout

- **Device or server:** Personal tools and simple intents run on the device. Larger evidence sets go to a server that does not retain the content.
- **On-device limits:** At an assumed 30 tokens per second, a 12-token first clause takes 0.4 s and a 60-token reply takes 2 s. On-device prompts must stay near 500 tokens, because reading a long prompt is also slow there.
- **Speed:** I cache the fixed prefix, stream one sentence at a time and batch requests on the server. Constrained decoding allows only slot ids that exist.
- **Slow tools:** After about 700 ms, the assistant says "Checking that now". The phrase carries no facts, so it needs no support.
- **Rollout:** A new version runs in shadow first, and then it goes to 1%, 10% and 50% of users. The model, prompt, schemas and verifier threshold ship as one version, so a rollback restores all of them.

### 9. Feedback loops and safety

- **Selection bias:** Corrections show only the errors that users notice. I mix in random samples and low-margin verifier cases when I choose items to label.
- **Self-training risk:** Training on the system's own accepted replies would teach the generator the blind spots of the verifier. Human-labeled data stays in every training round, and the test set never comes from accepted replies.
- **Short-reply drift:** Users interrupt less when replies are shorter, so optimizing that signal alone would remove facts. Required-fact recall is a hard gate for this reason.
- **Privacy:** The assistant checks who is speaking and whether the device is locked before it reads personal facts aloud. Traces are redacted, access-controlled and deleted on schedule.
- **Fair quality:** I report results by locale, accent group and speech recognition confidence. A low-confidence transcript leads to a clarifying question.

## **Trade-offs:**

| Choice | Benefit | Cost | When I would switch |
|---|---|---|---|
| Slots over free copying | Values cannot be altered. | Some sentences sound stiff, and grammar around slots needs care. | I would allow free text for low-risk summaries. |
| A separate verifier over self-checking | Its errors differ more from the generator's errors. | It adds 60 ms and another model to maintain. | I would use rules only on very small devices. |
| Sentence streaming over whole-reply checks | Speech starts sooner. | A later sentence cannot fix an earlier one. | I would check the whole reply for high-risk intents. |
| A small tuned model over a large prompted one | It is faster and cheaper, and it can run on a device. | It needs labeled data and handles rare requests less well. | I would route rare, complex requests to a larger model. |
| Templates for risky intents | The wording is reviewed. | Coverage is narrow. | I would move an intent only after a long clean audit. |
| Strict honesty over coverage | Fewer replies are false. | More replies say that data is unavailable. | I would relax the threshold where an error costs little. |

## **Failure modes and monitoring:**

| Failure | Signal | Response |
|---|---|---|
| A tool changes its schema | The validation failure rate rises for one tool. | The system blocks the new version and uses the template for "unavailable". |
| A tool returns old data | The age of `as_of` grows. | The reply states the time, or the system refuses expired data. |
| The verifier drifts | Human audits disagree with its decisions. | The team recalibrates it and rolls back if needed. |
| The verifier is down | Its error or timeout rate rises. | Generated text is not spoken unverified, so templates take over. |
| Fallbacks rise suddenly | The fallback rate exceeds twice its weekly norm. | An alert fires by intent, tool and version. |
| Replies grow longer | The 95th percentile of spoken seconds rises. | The release gate blocks the version. |
| Injection attempts increase | The detector and the rule for untrusted text fire more often. | The source is quarantined, and the cases join the adversarial set. |
| Latency rises | Time to first audio exceeds the target. | The system shortens optional evidence and sends more intents to templates. |

I alert on per-intent values, because a serious failure in one small intent disappears in a global average.

## **Follow-ups:**

1. **Two tools disagree:** Code compares the freshness and the declared authority of the sources. If one clearly wins, the reply uses it. If neither wins, the reply states both briefly: "The airline says 6:20, but the airport says 6:45."
2. **A tool times out or is empty:** These are different states. An empty calendar means "You have no meetings today". A timeout means "I can't reach your calendar right now". The builder passes the status as a fact, so the model cannot confuse them.
3. **Injected text in a calendar note:** The note is marked as free text and enters the prompt only as quoted data. The generator has no tools and receives no passcode, so it has nothing to reveal. Any action that follows still needs the user's own confirmation.
4. **The verifier rejects 5% of good replies:** I first group the rejections by cause. Many usually come from paraphrases, units and derived values. I add those cases as positives, normalize units before the check and let code confirm derived facts. I then compare thresholds at a fixed recall on unsupported claims, so the miss rate does not rise.
5. **"What about tomorrow?" after 30 turns:** The rewrite step finds the last active topic and produces a full request, such as "weather in Chicago tomorrow". The prompt then holds that request, the last 3 turns, the linked summary lines and new tool results. Old tool results are not reused, because they describe another day.
6. **Used evidence or lucky memory:** The counterfactual test answers this. I replace a true value with a different plausible one and check that the reply follows the evidence. I also remove the evidence and check that the model says it does not know.
7. **Device or server:** Intent handling, personal data access, templates and the rule checks run on the device. A small generator also runs there when the hardware allows it. Long lists and web results go to the server, with only the selected facts attached.
8. **A stronger prompt or a larger model:** Both reduce the error rate, and I would test both as baselines. Neither provides a per-reply guarantee, and neither fixes missing or old evidence. A larger model also uses more of the latency budget.

## **What a strong answer shows at each level:**

The report states no level, so these descriptions are coaching guidance.

- **Mid-level MLE:** The candidate draws the five stages and treats the tool result as the source of truth. They name several causes of hallucination, and they give sensible offline metrics and a length limit.
- **Senior MLE:** The candidate adds typed facts with ids, required-fact coverage, a verifier with a threshold calculation and a latency budget. They separate the failures of each stage and explain why online signals miss silent errors.
- **Staff MLE:** The candidate decides which intents should not use a model at all. They set release gates across teams, define the schema contract for tool owners and plan for feedback bias, privacy and new languages. They also say which part they would ship first and why.

**Ten-minute whiteboard plan:** Spend 1 minute on clarifying questions and 2 minutes on the diagram. Spend 2 minutes on the flight example, 2 on the verifier, 2 on evaluation and 1 on risks.
