# a163: Customer support AI chatbot, design answer

**Short version:** An orchestrator controls each turn, and the LLM only writes text and proposes tool calls. Policy answers come from approved passages with citations. Order facts come from live tools that use the customer's own session. A checker releases only supported sentences, and a calibrated score decides between answering and handing off. The main cost is human support time, so I tune for real resolutions before I tune for tokens.

**Plan for a short round:** The reported phone interview held eight questions, so I expect about 10 minutes for this one. The report gives no time. Spend 1 minute on scope, 1 on numbers, 3 on the diagram, 4 on grounding, security and handoff, and 1 on evaluation. The rest of this file is for a full round.

**Clarify:**

I would ask these questions and state a default for each.

1. Who uses the bot, and on which channel? My default is customers of a large store, in text chat.
2. Does it only answer, or can it also act? My default is reading first and confirmed actions later.
3. Which mistakes are the worst? My default order is leaking another customer's data, taking a wrong action, stating a wrong policy, and handing off without need.
4. Are human agents always available? My default is yes, with a callback case when the queue is long.
5. Is there an approved knowledge base, and who owns it? My default is yes, with a named owner for each document.

**Functional goals:** The bot answers product and policy questions with citations. It reads orders and account facts for a signed-in customer. It takes a few confirmed actions, and it hands off with full context.

**Quality goals:** The first checked sentence appears within 2.5 seconds at p95, and the full answer within 8 seconds. Availability is 99.9%, which allows about 43 minutes of downtime in 30 days. The bot never shows one customer's data to another.

**Success metric:** The main metric is verified resolution. A conversation counts when the bot handled it alone, the customer did not contact support again about the same issue within 7 days, and an audit sample finds no serious error. Containment alone is a weak metric, because a customer who gives up also counts as contained.

**ML framing:** The system makes four separate decisions, and each one can be measured alone.

| Decision | Type of problem | Output |
|---|---|---|
| What does the customer want? | Classification | Intent: information, lookup, transaction, unsafe or handoff |
| Which passages help? | Retrieval and ranking | An ordered list of passages |
| What should the reply say? | Grounded generation | Sentences, each with evidence IDs |
| Should we send it? | Calibrated binary prediction with a cost | Answer, ask a question, or hand off |

**Scale:**

All inputs here are my assumptions.

| Quantity | Arithmetic | Result |
|---|---|---|
| Turns per day | 2M conversations x 5 | 10M |
| Average rate | 10M / 86,400 s | about 116 turns/s |
| Peak rate | 116 x 5 | about 580 turns/s |
| Turns that need the large model | 70% of 580 | about 405/s at peak |
| Open generations at peak | 405/s x 5 s each | about 2,000 |
| Input tokens per large call | 800 rules + 600 history + 1,500 passages + 200 tool data + 50 question | 3,150 |
| Peak input tokens | 405 x 3,150 | about 1.3M/s |
| Peak output tokens | 405 x 200 | about 81,000/s |
| Knowledge chunks | 500,000 documents x 8 | 4M |
| Vector size | 4M x 1,024 dimensions x 4 bytes | about 16 GB, before the index graph |
| Transcripts | 10M turns x 2 messages x 1 KB | 20 GB/day, or 1.8 TB for 90 days |
| Traces | 10M turns x 10 KB | 100 GB/day, or 3 TB for 30 days |

**Model cost:** I use illustrative prices of $1 per million input tokens and $5 per million output tokens for the large model. The small model costs $0.10 and $0.40.

| Call | Daily tokens | Daily cost |
|---|---|---|
| Large model, 7M turns | 22.05B in, 1.4B out | $29,050 |
| Router on the small model, 10M turns | 5B in, 0.2B out | $580 |
| Grounding check on the small model, 7M turns | 14B in, 0.35B out | $1,540 |
| Total | | about $31,170 |

The total is about 1.6 cents per conversation. If 55% of conversations are truly resolved, it is about 2.8 cents per resolved conversation.

**Human cost:** Suppose that 25% of conversations go to a person and each one costs $5. That is 500,000 handoffs and $2.5 million per day.

**Main lesson from the numbers:** One point of handoff rate is 20,000 conversations, or $100,000 per day. That is about three times the whole model bill. A cheaper model that causes even one more point of handoffs would lose money. The vector index is small, so retrieval quality matters more than vector storage.

**Latency budget at p95:**

| Step | Budget |
|---|---|
| Gateway, sign-in check and conversation state | 70 ms |
| Input safety check and intent router, in parallel | 200 ms |
| Retrieval and reranking (200 ms), in parallel with tool reads (300 ms) | 300 ms |
| First token from the large model | 700 ms |
| Rest of the first sentence, about 25 tokens at 50 tokens/s | 500 ms |
| Check of that sentence | 200 ms |
| Total | 1,970 ms |

The target is 2.5 seconds, so about 500 ms remains as slack. A 200-token answer needs about 4 seconds to generate, so the full reply takes about 5.5 seconds. Adding p95 values is only a planning method, and I would measure the real end-to-end p95.

**API:**

```
POST /v1/conversations
  -> { conversation_id }

POST /v1/conversations/{id}/messages
  { client_message_id, text, locale }
  -> event stream:
     status    { "Checking your order" }
     sentence  { text, citations: [{source_id, title, as_of}] }
     action    { action_id, summary, expires_at }
     done      { turn_id, outcome: answered | clarify | handoff }

POST /v1/conversations/{id}/actions/{action_id}/confirm
POST /v1/conversations/{id}/handoff   { reason }
POST /v1/turns/{turn_id}/feedback     { helpful, reason_code }
```

- **Retries:** The `client_message_id` makes a repeated send safe. The server returns the saved turn for a repeat.
- **Identity:** The customer ID comes from the session. No request body and no tool argument can set it.
- **Confirmation:** The confirm call comes from a button in the client. The model has no way to call it.

**Tools the model can see:**

```
search_orders(date_from, date_to, text)       read
get_order_status(order_id)                    read
get_return_options(order_id, item_id)         read
propose_cancel(order_id, item_id)             creates a pending action only
propose_return(order_id, item_id, reason)     creates a pending action only
request_human(reason)                         handoff
```

**Data model:**

| Record | Key | Main fields |
|---|---|---|
| Conversation | conversation_id | customer_id or guest_id, locale, status, focus_order_id, summary, last_turn_seq |
| Turn | conversation_id, turn_seq | client_message_id, redacted text, intent, outcome, evidence IDs, score, version set |
| Pending action | action_id | conversation_id, type, exact arguments, state, expires_at, idempotency key |
| Document | doc_id, version | owner, locale, product, access level, valid_from, valid_to, status |
| Chunk | chunk_id | doc_id, version, heading path, text, vector |
| Trace | turn_id | prompts and tool results after redaction, timings, token counts |
| Label | turn_id, labeler | supported, correct, error type, corrected answer |

- **Stores:** Conversations and actions go in a key-value table with conditional writes. A write succeeds only if `last_turn_seq` has the expected value, so two devices cannot corrupt the order of turns.
- **Version set:** Each turn records the prompt, model, index, policy and threshold versions. Any bad answer can then be replayed.
- **Source of truth:** The order service owns orders. The bot stores the order ID and the time of the read, and it reads again when it needs the status.

**Architecture:**

```
 Web / mobile chat
        |
 [API gateway]  sign-in, rate limit, validation, abuse checks, trace ID
        |
 [Conversation orchestrator] <----> [Conversation store]
        |                               turns, summary, pending actions
        |
        +--> [Input checks + intent router]   small model + rules
        |
        +--> [Retrieval] --> keyword index + vector index --> [Reranker]
        |                          ^
        |                          |
        |         [Ingestion: approve, clean, chunk, embed, publish]
        |
        +--> [Tool gateway] --> orders, returns, account services
        |       checks owner, arguments and limits
        |
        +--> [LLM gateway] --> large model | second deployment | small model
        |
        +--> [Output checks] support, citations, privacy, policy
        |         |
        |         +--> answer | ask one question | hand off
        |
        +--> [Handoff service] --> agent desktop, queue or callback case
        |
        +--> [Event stream] --> traces, metrics, labels, evaluation sets
```

**One turn, step by step:**

1. The gateway checks the session, validates the request, applies the rate limit, looks for abuse and assigns a trace ID.
2. The orchestrator saves the message and loads the recent turns and the summary.
3. Rules and a small model check safety, find the intent and rewrite the message as a full question. "When will it come?" becomes "When will order 123 arrive?"
4. A request for a person or a sign of account theft goes straight to handoff.
5. Retrieval and tool reads run in parallel when both are needed.
6. The large model gets fixed rules, the evidence and the question. It writes sentences with evidence IDs, or it proposes a tool call. The orchestrator allows at most three tool rounds.
7. The output checker tests each sentence before the customer sees it.
8. The decision step answers, asks one clear question, or hands off.
9. The system saves the turn, the scores and the version set.

**Deep dives:**

### 1. Knowledge pipeline and attributable answers

- **Approved sources only:** The index holds product documentation, policies and support articles that an owner approved. Customer reviews and seller text stay out of the policy index, because strangers can write them.
- **Chunking:** I split on headings and aim for about 300 tokens. A table row keeps its header, and a rule stays with its exceptions.
- **Metadata:** Each chunk has a product, a locale, an access level and valid dates.
- **Search:** Keyword search finds exact model numbers and error codes. Vector search finds other wordings. I merge the two lists by rank, rerank the top 50 and keep about 5.
- **Access filter:** The filter on access, locale and date runs inside the search query. If it ran after the search, private text could already have entered the pipeline, and too few passages might remain.
- **Citations:** The server accepts an evidence ID only if it was in this turn's evidence. It then builds the link from the ID, so the model never writes a URL.
- **Conflicts:** If two passages disagree, the valid and more specific policy wins. If the conflict remains, the bot hands off and opens a ticket for the document owner.

A real citation is not proof by itself. The passage can exist and still not support the sentence, so the checker must test support as well.

### 2. Live data and authorization

- **The model has no access rights:** It returns a tool name and arguments. The tool gateway checks the schema, adds the customer ID from the session and calls the owning service with a short-lived token.
- **Ownership check:** The order service confirms that the order belongs to the customer. A foreign order and a missing order return the same "not found" reply, so nobody can probe for valid IDs.
- **Small results:** A tool returns only the fields that the reply needs. It never returns a full card number or an address that the reply does not use.
- **Exact values:** Dates, amounts and order numbers are inserted from the tool result by code. The model writes the words around them.

### 3. Actions

1. The model calls `propose_cancel`. The server checks eligibility and stores a pending action with exact arguments and a 10-minute expiry.
2. The client shows a button with the item, the amount and the effect.
3. The customer presses it. The server checks the session, the expiry and the eligibility again.
4. The server calls the order service with the action ID as the idempotency key. A retry then cannot cancel or refund twice.
5. If the call times out, the bot says that the result is not known yet. It checks the status before it says anything else.

A typed "yes" is not enough for a costly action, because the model would have to interpret it. Large refunds need a human.

### 4. Conversation memory

- **Three parts:** The prompt gets the last six messages, a short running summary, and structured fields such as the order in focus.
- **Facts:** The structured fields come from tools. A summary can contain errors, so the bot never takes an amount or a status from it.
- **Fresh reads:** An order status from ten turns ago may be wrong now, so the bot reads it again.
- **Past cases:** Older support cases come through a tool with the same ownership check. They are not placed in every prompt.

### 5. Made-up answers and the decision to hand off

**Prevention:** The model gets good evidence, narrow instructions and a clear option to say that it does not know.

**Detection:** The checker splits the draft into claims. It asks whether the cited evidence supports each one, and code compares numbers and dates exactly. One failed sentence triggers one rewrite. A second failure removes the claim or leads to a handoff.

**Decision:** A small model estimates the chance `p` that the answer is correct. Its features are listed below.

| Feature group | Examples |
|---|---|
| Retrieval | Top rerank score, gap to the next passage, agreement between passages |
| Support | Share of supported claims, number of rewrites |
| Tools | Errors, missing fields, age of the data |
| Conversation | Intent, turn count, repeated question, request for a person |
| Context | Locale, product group, age of the policy |

I use gradient-boosted trees or logistic regression, then calibrate the score on held-out audited turns. Calibrated means that about 90% of the answers scored 0.9 are correct. I do not ask the LLM how sure it is and trust the reply, because that number is often poorly calibrated.

**Threshold:** Answer when the expected cost of a wrong answer is below the cost of a handoff.

```
(1 - p) * C_wrong < C_handoff
p > 1 - C_handoff / C_wrong
```

With a handoff cost of $5 and a wrong-answer cost of $15 for a simple product question, the limit is about 0.67. With a wrong-answer cost of $50 for an account question, it is 0.90. These costs are illustrative. Some topics skip the formula and always go to a person, such as safety, legal threats and account theft.

### 6. Prompt injection

I assume that some attack text will get through the filters. The design limits what a fooled model can do.

- **Untrusted text:** Customer messages, passages and tool results are placed in marked data sections. The marks help, but they are not a security boundary.
- **No authority in the model:** Ownership checks, limits and confirmations are in code. A fooled model can ask only for the current customer's data and can create only a pending action.
- **No way out for data:** The client does not load images or links that the model wrote. This blocks a common trick that hides data inside a URL.
- **Filters:** Input and output classifiers catch known attacks and reduce noise.
- **Tests:** The release suite holds attacks in messages, in documents, in tool fields and across several turns.

### 7. Sensitive data

- **Redaction:** The service masks card numbers, passwords and government IDs before the model call and before logging. It replaces a needed value with a token such as `[ORDER_1]`.
- **Protection:** Data is encrypted in transit and at rest. Access to transcripts is limited by role and recorded.
- **Provider terms:** The contract must forbid training on our data and must set a retention limit.
- **Deletion:** A delete request reaches transcripts, traces, labels and evaluation sets. All of them carry a key that links back to the customer record.

### 8. Human handoff

- **Triggers:** A handoff starts when the customer asks, when the score is low, when a tool fails twice, when the topic is sensitive, or when the same question returns three times.
- **Package:** The agent gets the transcript, the customer context, the evidence, the tool results and a short generated summary. The summary is marked as generated, and each point links to its turn.
- **Queue:** The router uses intent, language and urgency. The customer sees the expected wait and can choose a callback.
- **Ownership:** A conversation has one owner at a time. The bot stops replying once an agent accepts.
- **Labels:** The agent can mark a bot answer as wrong, choose a reason and write the correct resolution.

### 9. Labels, training data and evaluation

| Label | Source | Known problem |
|---|---|---|
| Intent | Agents' case codes, plus a hand-labeled sample | The codes can be careless |
| Relevant passage | Articles that agents linked, plus human judgments | Agents link only what they already know |
| Supported claim | Trained reviewers | Labeling is slow and costly |
| Correct answer | Expert audit and no repeat contact in 7 days | Silence can mean that the customer gave up |

**Selection bias:** Agents see only the conversations that were handed off. I therefore audit a random sample of the contained ones too. Without that sample, the system never learns about confident wrong answers.

**Baselines, in order:**

1. The first baseline is keyword search that shows the top article, with a template for order status.
2. The second is an intent classifier with fixed replies.
3. The third is one LLM call with retrieved passages and no checker.
4. The full design must beat the third on support and safety, and its extra latency and cost must be worth it.

**Offline metrics:**

| Part | Metric |
|---|---|
| Router | Recall for the unsafe and handoff classes, macro F1 |
| Retrieval | Recall at 50 before reranking, nDCG at 5 after it |
| Answer | Supported-claim rate, correctness, citation precision |
| Decision | Calibration error, accuracy against coverage |
| Tools | Correct tool and arguments, ownership violations |
| Safety | Attack success rate, privacy leaks |

**Test sets:** I keep a versioned set of real, de-identified questions, split by time and by document family. I add rare intents, every locale, questions with no answer, and attacks. An LLM judge scores the large runs, and I check its agreement with human reviewers first.

**Sample size:** To detect a drop in support rate from 95% to 93%, I need about `16 x 0.94 x 0.06 / 0.02^2 = 2,256` answers per version. For safety, 3,000 clean results with no leak only show that the true rate is likely below 0.1%, because the 95% bound is about 3/n. The hard guarantee must therefore come from code.

**Online test:** I randomize by customer. The main metric is verified resolution. The guardrails are satisfaction, repeat contact, audited errors, p95 latency and cost. To detect 0.5 points around 55%, I need about `16 x 0.55 x 0.45 / 0.005^2 = 158,400` conversations per arm. An arm with 5% of traffic gets 100,000 per day, so volume is not the limit. One customer can have several conversations, so I compute the error by customer and expect to need somewhat more. I still run for two weeks to cover weekly patterns, then wait 7 days for repeat contacts.

### 10. Improvement loop

1. Cluster failed and handed-off turns each week.
2. Find the cause: missing document, bad retrieval, wrong generation, tool error or wrong threshold.
3. Fix the cheapest cause first. A missing article needs an article, and a new model would not help.
4. Add the case to the test set, rerun the suite and release to a small share of traffic.

An agent's correction creates a draft for the document owner. It never enters the index by itself, because one wrong correction would then spread to every customer.

I fine-tune small models first, such as the router, the reranker and the checker. They have clear labels and high volume. Policies change often, so they stay in documents and not in model weights.

### 11. Serving, cost and scale

- **Stateless orchestrators:** They run behind a load balancer and keep state in the conversation store. They scale on open streams, because CPU use stays low while they wait for the model.
- **Model routing:** Templates answer simple status questions. A small model handles routing and summaries. The large model handles grounded answers.
- **Prefix cache:** The 800 rule tokens come first and never change within a version. If cached input costs 10% of the normal price, this saves about `7M x 800 x 0.9 = 5.04B` tokens at $1 per million, or $5,040 per day. Some providers cache only prefixes above a minimum length, such as 1,024 tokens. I would check that rule, because 800 tokens could fall below it.
- **Answer cache:** Only public answers are cached. The key holds the normalized question, locale, policy version and index version. Personal answers are never cached.
- **Bulk work:** Embedding, summaries for analytics and evaluation run as background jobs with their own quota. They cannot slow the live chat.

**Trade-offs:**

| Choice | Benefit | Cost | When I would change it |
|---|---|---|---|
| Fixed workflow over a free agent | It is easy to test and limit | It handles fewer unusual requests | I would allow more steps for read-only tasks with good test results |
| Retrieval over fine-tuning for policy | Updates are fast and answers have sources | Prompts are longer | I would fine-tune for tone or format if prompts fail |
| Checking each sentence before release | Unsupported text stays hidden | The first text is about 200 ms later | I would skip it for fixed templates |
| Hosted model over self-hosting | The launch is fast | Price and limits depend on a provider | I would self-host small models at steady high volume |
| Button for actions over a typed "yes" | The intent is exact | The customer has one more step | I would relax it only for changes that are easy to undo |
| High threshold at launch | Wrong answers are rare | More customers go to agents | I would lower it per intent as audited data grows |

**Failure modes and monitoring:**

| Failure | What the customer sees | System response |
|---|---|---|
| Large model is slow or down | A short delay | Move to the second deployment, then to a smaller model with a stricter limit |
| All models are down | Links to help articles, order-status templates and a human option | Skip generation and keep handoff open |
| Order service is down | A clear note that order data is unavailable | Do not guess. Offer a callback |
| Vector index is down | Slightly weaker search | Use keyword search only |
| Stale policy | A wrong rule | Expire by date, purge the cache by policy version and alert the owner |
| Checker is down | More handoffs | Allow templates only, and never skip the check |
| Agent queue is full | Expected wait and a callback choice | Create a case and keep urgent topics first |
| Region is lost | The customer reconnects | Move traffic to the second region, which has copies of the state and the index |

**Pending actions after a region change:** Copies between regions can lag. The new region cancels unconfirmed actions and checks the order service before it retries a confirmed one.

**Retries:** The LLM gateway uses a deadline, one retry with jitter and a circuit breaker. Unlimited retries would add load to a provider that is already failing.

**What I monitor:**

- **Customer outcome:** I track verified resolution, satisfaction, repeat contact, handoff rate and time to resolution.
- **Quality:** I track the audited error rate, the supported-claim rate and calibration, split by intent and locale.
- **Safety:** I track blocked attacks, ownership denials and confirmed privacy leaks. One confirmed leak pages the on-call engineer.
- **System:** I track p50, p95 and p99 for each step, tool errors, queue time, provider limits and cost per resolved conversation.
- **Drift:** I track the intent mix, questions with no good passage and the age of cited documents.

**Releases:** A change to a prompt, model, index or threshold is a release. It passes the test suite, runs in shadow mode without showing replies, goes to 1% of traffic and then grows. Shadow mode never executes an action. Rollback restores the whole version set, because an old prompt with a new index is an untested mix.

**Safety beyond security:** The bot says that it is an automated assistant. A route to a person is always easy to find. I compare error and handoff rates across languages, so that no group gets a worse service unseen.

**Follow-ups:**

1. **How do you decide that the bot is not reliable enough?** I use a calibrated score with a cost-based limit for each intent. Fixed rules send sensitive topics to a person. I check calibration every week on audited turns.
2. **Why does the bot quote an old policy?** The cause can be slow ingestion, a cached answer or an old chunk that is still active. The fix is an event-driven publish step that turns off the old version and switches to the new one together. Valid dates and a policy version in the cache key prevent the other two causes.
3. **What stops hidden text from issuing a refund?** Unapproved text does not enter the policy index. If it did, the model could only propose an action. The server checks eligibility, and the customer must press a button.
4. **What if containment rises and satisfaction falls?** I suspect that customers cannot reach a person. I check repeat contacts, abandoned chats and requests for an agent that were ignored. I roll back the change while I look, because verified resolution is the real goal.
5. **What if the provider is down on the busiest day?** Traffic moves to a second deployment with reserved capacity. After that, the bot falls back to templates, article links and callbacks. I rehearse this before the peak season.
6. **How do you halve the model bill?** I measure cost by step first. Then I use the prefix cache, send fewer passages, route easy intents to the small model and shorten replies. Each step must pass the resolution guardrail, because one point of handoffs costs more than the full bill.
7. **When would you fine-tune?** I fine-tune when prompts and retrieval have stopped improving, the errors are about behavior and I have clean labels. The router and the checker come first.
8. **How do you support 20 languages?** I use a multilingual embedding model and keep policies by locale, because rules differ by country. I evaluate each language alone and start with the strict limit in new ones.
9. **How do you let the bot issue refunds safely?** I start with small amounts and low-risk items. The server sets limits per action, per customer and per day. An idempotency key stops double refunds, and a kill switch turns the tool off.
10. **What fits in four weeks?** I would ship public questions with citations, one read-only order tool, a handoff with a transcript and a test set of a few hundred questions. Agents would use it first as a draft tool, which also gives labels.

**What a strong answer shows at each level:**

- **New grad (the reported level):** The candidate asks about scope and draws a clear path from message to reply. They explain retrieval with citations, keep the model away from the database, and include a human handoff. They name a few useful metrics.
- **SDE II:** The candidate adds numbers, a data model, idempotent actions, timeouts and fallbacks. They put authorization in code and explain which answers can be cached.
- **Senior:** The candidate ties the design to business cost and picks verified resolution over containment. They cover release safety, stale knowledge, region loss and the injection limits, and they cut scope for a first launch.
- **Applied Scientist:** The candidate separates the four decisions, names the label bias and calibrates the handoff score. They compare against simple baselines and size the experiments.

**Common misses:** Many candidates pass the customer ID as a tool argument. Others treat a citation as proof, or ask the model for its own confidence and trust it. Some forget that a contained conversation can still be a failure.

**Leadership Principles in this answer:** The easy route to a person shows Customer Obsession. The random audit of contained chats shows Dive Deep. The cost comparison between tokens and handoffs shows Frugality.
