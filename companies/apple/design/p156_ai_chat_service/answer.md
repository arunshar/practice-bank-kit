# p156: Design answer

**Short version:** A chat service owns the conversation, and a separate inference service owns the GPUs. The chat service saves the message, builds a prompt of limited size and sends it to the GPU server that most likely still holds this conversation's earlier work. Tokens flow back through a short-lived numbered log, so a phone can reconnect and continue. Long histories are cut in large blocks between turns. Cutting a little on every turn would make the GPU read almost everything again.

**A 45-minute plan:** Use 4 minutes for questions, 6 for scale, 5 for the API and data, 8 for the overall path, 7 for streaming, 8 for context and 7 for failures and model quality. These match the three subjects in the report.

**Terms:** Prefill reads the prompt and is limited by computing power. Decode writes one token after another and is limited mostly by memory speed. The saved result of reading a token is its KV cache entry.

**Clarify:**

| Question | Assumption |
|---|---|
| How many users and messages? | 10M a day, with 10 messages each |
| Do we train the model? | No. The model exists, and I design the product and the serving around it. |
| What does "fast" mean? | First text in 1 s at p95, then a token about every 30 ms |
| Should an answer finish when the user's network drops? | Yes, because it belongs to the saved history |
| How long may a conversation get? | There is no limit for the user. The prompt is limited. |
| May we train on conversations? | Only with consent |

**ML framing:** For a conversation and a new message, the system produces a helpful, safe answer. Three things can be optimized apart from each other. They are the quality of the answer, the time to the first text, and the GPU time per answer. I keep one metric for each.

**Scale:**

Traffic and lengths are assumptions from `question.md`. I add two more. The GPU servers still hold the computed state of the earlier history for 70% of messages, and the fixed rules are held in every server. Deep dive 3 supports the 70%. I also assume that a GPU reaches 60% of its memory speed (3.35 TB/s) and 40% of its computing speed (989 trillion operations per second). A load test must replace both guesses.

| Quantity | Arithmetic | Result |
|---|---|---|
| Messages per second | 100M / 86,400 s, then x 3 | 1,160 on average, 3,470 at peak |
| Output tokens at peak | 3,472 x 300 | 1.04 million per second |
| Input tokens to read at peak | 3,472 x (200 + 30% x 1,300) | 2.05 million per second |
| Streams open at peak | 1.04M x 0.03 s | about 31,000 being written at one time |
| Stored text | 200M rows x 2 KB | 0.4 TB per day, or 146 TB per year before copies |

**GPU servers:** One server group of 4 GPUs needs 8.7 ms to read the 70 GB of weights once, and it does this for each step. A step also costs 0.088 ms for each token that it computes, and 0.088 ms for reading the KV entries of an average conversation of 2,150 tokens. I assume 328 KB of KV entries per token (80 layers, 8 key-value heads of 128 numbers, 2 bytes each).

```text
decode work    1.04M x (0.088 + 0.088) ms  = 183 groups
prefill work   2.05M x 0.088 ms            = 181 groups
step time      T = 8.7 ms / (1 - 365 / N)        N = number of groups

N = 400   T = 99 ms      too slow
N = 520   T = 29 ms      meets the 30 ms target
```

So the peak needs about 520 groups. To survive the loss of one of three zones, I run 261 in each zone. That makes 783 groups, or 3,132 GPUs. At an illustrative $3 per GPU-hour, this is about $225,000 per day, or 0.2 cents per message.

- **Cost:** The GPUs are nearly the whole cost. Storage, gateways and databases are small next to them.
- **Kept work:** Reuse matters more than any other number here. If every prompt were read from the start, the prefill work would rise from 181 to 614 groups. The peak fleet would then grow from about 520 to about 1,120. If only the fixed rules were reused, it would be about 910.
- **Spare room:** Speed falls sharply near the limit. At 520 groups a step takes 29 ms, and at 400 it takes 99 ms. Spare capacity protects speed.

**API:**

```text
POST /v1/conversations                         -> {conversation_id}
GET  /v1/conversations?cursor=...              list, newest first
GET  /v1/conversations/{id}/messages?cursor=...

POST /v1/conversations/{id}/messages
     Idempotency-Key: <id made by the client>
     {"parent_id": "m-41", "text": "make it shorter"}
  -> 200 text/event-stream
     event: started  {"message_id": "m-43", "model": "chat-v12"}
     id: 0           {"text": "Sure"}
     id: 1           {"text": ", here"}
     event: done     {"state": "complete", "tokens": 212}

GET  /v1/messages/{id}/stream     Last-Event-ID: 1      continue after piece 1
POST /v1/messages/{id}/stop
POST /v1/messages/{id}/feedback   {"rating": "down", "reason": "wrong"}
DELETE /v1/conversations/{id}
```

- I use server-sent events, because the text flows one way. They run over plain HTTP, and the format has a built-in ID for continuing. WebSocket is a fair choice if voice comes later.
- `parent_id` names the message that the user is replying to. Editing an old message or asking for a new answer then creates a branch, and nothing is overwritten.

**Data model:**

| Data | Key | Main fields | Store |
|---|---|---|---|
| Conversation | `user_id, conversation_id` | title, updated_at, current_leaf, deleted_at | replicated database |
| Message | `conversation_id, message_id` | parent_id, role, text, state, model version, token count | replicated database |
| Context state | `conversation_id, leaf_id` | start of the sent history, summary, prompt version | database and cache |
| Stream log | `message_id` | numbered pieces, state, expires after 10 minutes | memory store with a copy |
| Usage | `message_id` | tokens read, tokens reused, tokens written, times | append-only log |
| KV entries | hash of the prompt so far, model version, user | computed state | GPU and host memory |

`state` is `generating`, `complete`, `stopped`, `partial` or `blocked`. KV entries can be lost at any time without harm, because the messages can rebuild them.

**Architecture:**

```text
 phone / laptop
    |  HTTPS, server-sent events            ^
    v                                       |
 [Gateway: login, limits] <---- pieces -----+
    |                                       |
    v                                       |
 [Chat service]                        [Stream log]  numbered pieces, 10 min
    |   save message, build prompt          ^
    |-----> [Conversation database]         |
    |-----> [Context cache]                 |
    |                                       |
    +-----> [Answer worker] ----------------+
                |   ^        pieces after the safety check
   -------------|---|---------------- inference boundary ----
                v   |
           [Router: queue, load, who holds which history]
                |
      +---------+-----------+------------------+
      v                     v                  v
  zone A: 261 groups    zone B: 261        zone C: 261
  each group: 4 GPUs, batching at every step, KV entries in GPU and host memory

 Side paths: [Summary worker]  [Safety classifiers]  [Usage and quality logs]
```

**The path of one message:**

1. The gateway checks the login and the user's limit.
2. The chat service saves the user's message and an empty answer with the state `generating`. Both writes share one transaction, and the idempotency key stops a second copy.
3. It builds the prompt from the fixed rules, the summary, the recent messages and the new text.
4. An answer worker sends the prompt to the router. The router picks a GPU group.
5. Tokens come back and pass the safety check. The worker adds them to the stream log as numbered pieces.
6. The gateway reads the log and sends the pieces to the phone.
7. At the end, the worker saves the full text and sets the state to `complete`.

**Deep dives:**

**1. Where GPU inference sits**

The line between the chat service and the inference service is the most important one in the design.

- **Above the line:** Users, conversations, permissions, summaries and the stream. These parts are cheap and grow by adding servers.
- **Below the line:** Prompts, tokens, batches and GPU memory. This part is expensive and slow to grow. It knows nothing about users except an ID for limits and isolation.
- **The call between them:** It carries the prompt tokens, the maximum output, a priority, a deadline, a stop signal and a conversation key as a hint for placement. The reply is a stream of tokens, plus how many input tokens were reused.

**Batching:** A GPU group works on about 60 answers at once. After each step, finished answers leave and waiting ones join. A group reads new prompts in pieces of 256 tokens, so one long prompt does not freeze the other 60 streams. A step with such a piece takes about 42 ms.

**Placement:** The router prefers the group that holds the conversation's KV entries. It compares the expected wait of each candidate, and the wait includes the tokens that the group would have to read. A busy group therefore loses the request to an idle one, even when it holds the history.

**Overload:** A short queue with a deadline sits in the router. When the expected wait passes half a second, free users get shorter answers or a smaller model, and the product says so. After that, new requests get an honest "busy" reply. A long silent queue would waste GPU time on people who have left.

**2. The stream, end to end**

| Hop | What can go wrong | What I do |
|---|---|---|
| GPU to answer worker | The group fails | The worker has all tokens so far and continues elsewhere |
| Safety check | It needs more than one token to judge | Hold back 8 tokens, which costs 8 x 30 = 240 ms once |
| Worker to stream log | The worker dies | Another worker takes over after its 5-second lease ends, and starts from the log |
| Log to gateway | A proxy collects small pieces | Turn off buffering on this route, and send a comment line every 15 s to keep it open |
| Gateway to phone | The network changes from Wi-Fi to mobile | The phone asks again with the last number it has |
| Phone to screen | The text arrives in bursts | Draw it at a steady pace |

- **Number of events:** One event per token would mean about 1 million events per second. I group the tokens of about 60 ms into one piece, which cuts the number in half and is not visible.
- **Lost connection:** The answer continues. The worker writes to the log and does not know who is reading. The remaining seconds of GPU time are spent for a result that the user will probably read later.
- **Stop button:** A stop ends the work at once. It goes from the chat service to the worker and then to the GPU group, which frees the place in the batch at the next step. The text so far is saved as `stopped`.
- **No repeats:** Pieces have numbers, and the phone ignores a number that it already has.

**Time to first text at p95:**

| Step | Time |
|---|---|
| Network and gateway | 100 ms |
| Save the message and load the context | 15 ms |
| Build the prompt and count tokens | 10 ms |
| Router | 5 ms |
| Wait in the queue | 250 ms |
| Read 1,500 tokens when the history is not held, 6 steps of 42 ms | 250 ms |
| Hold-back for the safety check | 240 ms |
| **Total** | **870 ms, with 130 ms to spare** |

When the history is held, only 200 new tokens are read in one step, and the total falls to about 660 ms.

**3. Context at scale**

Each turn sends the earlier conversation again, so the cost of a turn grows with its length. Three rules keep it under control.

**Rule 1, keep the start of the prompt the same:** The GPU can reuse its work only up to the first token that differs. The prompt therefore begins with the fixed rules, then the summary, then the messages in order. Anything that changes each time, such as the clock, goes to the end.

**Rule 2, cut in blocks:** When the history passes 6,000 tokens, I drop the oldest part until 3,000 are left and put a summary of 200 tokens in its place. A common alternative drops a little on every turn. It moves the start of the history each time, so almost nothing can be reused. I compared the rules with a small simulation, `context_sim.py`, for questions of 200 tokens and answers of 300.

| Rule, in a conversation of 100 turns | Mean prompt | Mean tokens read per turn | Largest read after turn 1 |
|---|---|---|---|
| Send everything | 25,450 | 205 | 200 |
| Drop the oldest messages each turn | 6,134 | 5,309 | 6,000 |
| Cut in blocks, with a summary | 4,960 | 595 | 3,200 |

Reading 5,309 tokens takes a group's computing power for about 470 ms, and 595 tokens take about 53 ms. The simulation assumes that the GPU still holds the last prompt. Sending everything looks cheap under that assumption. If the state is lost, however, 25,450 tokens must be read again, which takes about 2.3 seconds of a group. Its KV entries also take 8.3 GB, against 1.6 GB for the block rule.

```python
def next_start(sizes: list[int], start: int, high: int, low: int) -> int:
    """Return the index of the first message to send."""
    total = sum(sizes[start:])
    if total <= high:
        return start                      # the prompt keeps its beginning
    while total > low and start < len(sizes) - 1:
        total -= sizes[start]
        start += 1
    return start
```

The file in the folder also checks its inputs, and four tests cover the file.

**Rule 3, do the expensive work between turns:** The cut and the summary run right after an answer is finished. The service then sends the new, shorter prompt to the GPU group at low priority, so the state is ready before the user writes again. Without this step, a turn after a cut would read about 3,200 tokens and miss the 1 second target.

**Where the kept work lives:**

- A group has 320 GB. The weights take 70 GB, and I leave 40 GB as working space. The other 210 GB hold about 640,000 tokens of KV entries. The 60 active answers use about 129,000 of them. The rest holds about 240 quiet conversations.
- Across 522 groups that is about 124,000 conversations. At 3,470 messages per second, a conversation stays in GPU memory for about 36 seconds. Many users need longer than that to read and reply.
- I therefore move older entries to host memory. With 512 GB per group, the total holding time grows to about 145 seconds. Bringing back 1,800 tokens takes about 6 ms at 100 GB/s, and reading them again takes about 160 ms.
- This is the support for the assumed 70%, and it is the first number that I would measure.

**What the summary loses:** A summary can drop a detail that matters later. I keep every message in the database. Each dropped block gets its own short summary, written once from the original text. When the summaries together pass 200 tokens, the oldest block is summarized again in fewer words, also from its original text. Errors then do not build up from one summary to the next. The user can pin a fact, and a search over the user's own old messages can bring back an exact passage.

**4. Model quality**

The model is given, but a product needs a way to choose and improve versions.

- **Labels:** People compare two answers to the same prompt. Experts write reference answers for hard topics. Ratings from users are weak labels, because few people rate and they are not typical.
- **Inputs:** The model sees the rules, the summary, the recent messages and the new text. A small router model also uses length, language and task type to choose between a small and a large model.
- **Baseline:** The first baseline is the existing model with a simple prompt. Each later change must beat it. Such changes are a better prompt, instruction tuning, preference tuning or a new base model.
- **Offline metrics:** I use task success on about 2,000 cases, pairwise preference, factual errors, wrong refusals and safety tests. I split them by language and by length of conversation. A special set checks whether the model remembers facts from before a cut.
- **A model as judge:** It can compare many pairs cheaply. I measure its agreement with people first, and I show each pair in both orders, because judges often prefer the first answer.
- **Online metrics:** The main ones are returning users over several weeks and tasks done without a repeated question. Guardrails are first-text time, stop rate, reports, cost per message and confirmed safety failures.
- **Releases:** A version is the weights, the prompt, the tokenizer and the settings together. It goes through offline tests, copied traffic, 1% and then an A/B test by user. A version change empties the kept KV entries, so I move users in steps to avoid a wave of full reads.
- **Feedback loops:** People may like long or flattering answers. I watch length and agreement with false claims as separate metrics. Text that the model wrote does not enter training without review.

**5. Safety and privacy**

- A classifier reads the input while the GPU reads the prompt, so a normal request loses no time. Another one reads the output in the 8-token window and again as the text grows.
- If a later part turns out to be harmful, the stream stops, and the text on the screen is replaced with a short notice. The saved message gets the state `blocked`. I say openly that the user may have seen some words.
- KV entries are shared only inside one user's account. Fast first text can reveal that someone else sent the same prompt, so sharing across users is limited to our own fixed rules.
- Deleting a conversation removes messages, summaries, stream logs, cached state and any copy in the quality logs. Backups expire on a fixed date, and the product states it.
- At Apple, I would ask whether a small model on the device can answer simple requests. Those prompts would then never leave the phone.

**Trade-offs:**

| Choice | Gain | Cost | When I would change it |
|---|---|---|---|
| Separate chat and inference services | Each grows by its own signal | One more network hop | A small product can start as one service with a hosted model |
| Stream log between them | Reconnect and failover | A store that must be fast and copied | Short answers without streaming |
| Finish after a lost connection | The answer is in the history | GPU time for some answers that nobody reads | GPU shortage, where I stop after 30 s without a reader |
| Cut in blocks with a summary | Mostly reused prompts | Some detail is lost | Very long prompts become cheap |
| Placement by held history | About 40% fewer GPU groups | Uneven load | A group is overloaded, and then load wins |
| 8-token hold-back | Fewer harmful words on screen | 240 ms | A larger window for sensitive topics |

**Failure modes and monitoring:**

| Failure | What the user sees | Response |
|---|---|---|
| A GPU group dies | A short pause | The worker sends the prompt plus the text so far to another group and continues with the next number |
| A zone dies | Slower text at peak for some minutes | 522 groups remain, which is the number needed at peak. One third of the held histories is gone, so the reused share falls from 70% to about 47%. A step then takes about 70 ms until the histories are held again. |
| The stream log is lost | The live text stops | The worker keeps the text and saves it. The phone loads the finished message. |
| The conversation database is down | New messages fail | Return an error before any GPU time is spent |
| The summary worker is behind | Nothing | Send a longer history for a while, up to a hard limit |
| A bad model version | Worse answers | Route back. The old version stays loaded for a day. |
| A safety classifier is down | Some requests are refused | Use a simpler filter, and refuse sensitive topics |

**Signals to watch:**

- **Speed:** I track time to first text and time between tokens at p50, p95 and p99, split by length of history.
- **Context:** I track the share of input tokens that were reused, tokens read per turn, and how often a cut happens on the user's time.
- **GPU:** I track expected wait, active answers per group, free KV space and evictions. I do not use GPU load as the alarm, because it looks high long before users notice anything.
- **Stream:** I track reconnects, answers that ended without `done`, and gaps in the numbers.
- **Cost:** I track GPU seconds per message, split by model version and by user tier.

**Follow-ups:**

1. **Who decides when a request reaches a GPU?** The router does, from expected wait and held history. The chat service needs only a stream, a stop signal and the count of reused tokens.
2. **Trace a token:** It is sampled on the GPU, waits in the 8-token window, gets a number in the log, passes the gateway and is drawn. The usual traps are a proxy that buffers and an idle timeout that closes the connection.
3. **200 turns:** I send the rules, a summary and the last 3,000 to 6,000 tokens. The full text stays in the database.
4. **The phone disconnects:** The worker goes on and saves the answer. The phone continues from its last number for 10 minutes, and later it loads the saved message.
5. **A GPU fails:** The worker has the tokens, so another group reads the prompt and the partial answer and goes on. The user sees a pause of a second or two.
6. **Traffic doubles in five minutes:** The zone reserve absorbs half of it, since 783 groups can carry about 1.5 times the peak. The rest comes from pausing background work, shorter answers for free users and a smaller model. I start new machines at once and keep some warm.
7. **Two devices:** Both messages name the same parent, so they create two branches. The app shows the newest one and offers the other. Nothing is lost.
8. **Is the new version better?** Offline tests and human comparison decide whether it may go online. An experiment by user decides whether it stays.
9. **Harmful text in the middle:** I stop the stream, replace the text, save the state and count it as a safety failure.
10. **Deletion:** The messages go, and so does everything made from them, including summaries, logs and cached state.
11. **Half the cost:** I raise the share of reused tokens first, then fill quiet hours with offline work, and then send easy requests to a smaller model. Each step needs a quality test.
12. **Document search:** The chat service searches before it builds the prompt and puts the passages after the history, so the reused part stays the same. Entry p077 covers search, citations and access rights.

**What a strong answer shows at each level:**

The report names no level, so these bars are this bank's own judgment.

- **ICT3:** The candidate separates the chat service from the GPU service, streams with server-sent events, saves messages and limits the history that is sent.
- **ICT4:** The candidate explains prefill, decode and batching, sizes the fleet from tokens, and makes the stream survive a lost connection. Requests go to the group that holds the history.
- **ICT5:** The candidate shows that trimming on every turn destroys reuse, moves the cut between turns, and computes how long GPU memory can hold a quiet conversation. The candidate covers version changes, overload and the limits of a summary without a prompt.

**Mistakes to avoid:**

- Do not draw one box named "LLM" and move on.
- Do not count requests where tokens decide the cost.
- Do not tie the answer to the life of one connection.
- Do not put the time or a random ID at the start of the prompt.
- Do not promise perfect memory when a summary replaces old text.
