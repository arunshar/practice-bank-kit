# s127: Long-term memory and personalization for a chatbot (answer)

**Short version:** I store memory in three layers: raw turns, session summaries and typed facts. A background job writes them after a session goes quiet. It also builds a profile of about 600 tokens for each user. Every turn reads the profile directly, and only about 30% of turns run a search over that one user's memories. Conflicts are settled when a fact is written, by authority first and by time second. A randomized holdout tells me whether memory helped.

The interviewer raises the parts one at a time. I would draw the write path and the read path in the first ten minutes, and then follow the questions.

**Clarify:**

I would ask these questions and continue with the default if the interviewer has no preference.

| Question | Default |
|---|---|
| Is memory for one person, or shared by a team? | It belongs to one person. Work and personal accounts are separate. |
| Can users see and edit it? | Yes. They can also turn it off or use a temporary chat. |
| How fresh must it be? | "Remember" and "forget" work at once. Automatic extraction finishes within one minute. |
| What is the latency budget? | Memory adds at most 150 ms at p95 before the first token. |
| May the bot infer sensitive facts, such as health or religion? | No. It stores them only when the user asks it to, with an exception for stated allergies and diet limits. |
| What does success mean? | Replies are better in a controlled test, and wrong or unwelcome uses of memory stay rare. |

I would state one principle early. A wrong memory costs more than a missing one, because a missing memory only gives the normal chatbot. So writes favor precision, and reads are allowed to return nothing.

**Scale:**

All inputs are my assumptions. I would say them aloud and ask the interviewer to change any of them.

*Traffic*

- 10M daily users x 10 turns = 100M turns per day.
- 100M / 86,400 s = about 1,160 turns per second on average, and about 4,600 per second at a 4x peak.
- 10M daily users x 2.5 sessions = 25M sessions per day.
- If 30% of turns need a search, the peak is about 1,400 searches per second.

*Why the full history does not fit*

- 100M turns per day x 30 days / 50M monthly users = 60 turns per user per month.
- One year is 720 turns x 400 tokens = 288,000 tokens for an average user.
- The planned prompt cost is 600 profile tokens + 30% x 800 retrieved tokens = 840 tokens on average. That is about 340 times smaller.
- At an assumed input price of $1 per million tokens, 100M turns cost $84,000 per day with this design. Sending full histories would cost about $28.8M per day.
- The profile sits in a stable prefix, so prompt caching helps. With 4 turns per session and cached tokens at 10% of the price, the profile costs (1 + 3 x 0.1) / 4 = 32.5% of 600, or 195 tokens. The bill falls to 435 effective tokens per turn, or about $43,500 per day.

*Writing*

- A cheap filter skips about 60% of sessions, because they hold nothing worth keeping. That leaves 10M extraction calls per day, or about 116 per second on average.
- Each call reads 2,400 tokens and writes 150. The input is 4 turns x 400 = 1,600 tokens of conversation, plus an assumed 800 tokens of instructions and existing facts. The daily total is 24B input tokens and 1.5B output tokens.
- With a small model at an assumed $0.10 and $0.40 per million tokens, that costs $2,400 + $600 = $3,000 per day. Reading therefore costs far more than writing, so I spend effort on a short, good profile.

*Storage before replication*

| Data | Arithmetic | Size |
|---|---|---|
| Raw turns | 100M x 2 KB | 200 GB per day, 73 TB per year |
| Facts | 50M users x 150 facts x 0.7 KB | 5.3 TB |
| Session summaries, 90 days | 25M x 90 x 1.2 KB | 2.7 TB |
| Monthly topic summaries | 50M x 5 x 1.2 KB | 0.3 TB per month |
| Profiles | 50M x 2.4 KB | 120 GB, of which 24 GB belongs to a day's users |

*The number that decides the index*

- A very heavy user holds 500 facts, 900 session summaries (10 per day for 90 days) and 10 topic summaries for each older month.
- After five years that is 500 + 900 + 57 x 10 = 1,970 vectors. At 384 bytes each, they take about 0.76 MB.
- An exact scan of 0.76 MB takes well under a millisecond on one core. So I do not need one global approximate index. I store each user's vectors together, load that one partition and compare all of them.
- This choice gives exact results, simple deletion and strong isolation between users.

**API:**

The chat service calls the first two methods. The settings page calls the others. The user ID always comes from the verified token and never from the request body.

```
POST   /v1/memory/context
       {session_id, message, recent_turns, budget_tokens, deadline_ms}
    -> {profile, items: [{memory_id, text, kind, observed_at, score}],
        profile_version, path: "profile" | "search" | "degraded", trace_id}

POST   /v1/memory/events           # one finished turn, idempotent on turn_id
       {session_id, turn_id, role, text, origin, created_at}

GET    /v1/memory/facts?cursor=
POST   /v1/memory/facts            # explicit "remember this"
PATCH  /v1/memory/facts/{id}       # user correction, needs If-Match version
DELETE /v1/memory/facts/{id}       # returns a deletion_id with a status
DELETE /v1/memory                  # forget everything
PUT    /v1/memory/settings         {enabled}
POST   /v1/memory/feedback         {trace_id, memory_id?, signal}
```

**Data model:**

Every table is partitioned by `user_id`, so one turn touches one partition.

```
turns        (user_id, session_id, turn_id, role, origin, text, created_at)
facts        (user_id, fact_id, attribute, value, scope, cardinality,
              authority, confidence, observed_at, valid_from, valid_to,
              status, supersedes, evidence_turn_ids, sensitivity,
              expires_at, helped, harmed, vector, embed_version)
summaries    (user_id, summary_id, level, period, text, source_ids,
              vector, embed_version)
profiles     (user_id, version, text, fact_ids, built_at)
tombstones   (user_id, attribute, value_hash, deleted_at)
settings     (user_id, enabled, region)
traces       (trace_id, user_id, path, candidates, scores, shown_ids,
              propensity, model_version, outcome)
```

- `attribute` is a normalized slot, such as `home_city` or `diet`. An open `other` slot holds facts that fit no known name.
- `cardinality` says whether a slot holds one value (home city) or many (hobbies). Many apparent conflicts disappear once this is known.
- `scope` limits a fact, for example to "work email" or "cooking for my father".
- `authority` has four levels: user correction, user statement, repeated inference and single inference.
- `observed_at` is when the user said it. `valid_from` and `valid_to` say when it is true in the world.
- `status` is active, disputed, superseded or retracted.
- `evidence_turn_ids` links each fact to its source. Deletion, audits and the settings page all need this link.

Turns live in a partitioned key-value or wide-column store, and turns older than 30 days move to cheaper storage. Facts, summaries and vectors share one partitioned document store. Profiles sit in the same store with a cache in front. On Azure, Cosmos DB, Blob Storage and a managed Redis would fit these roles, but the design does not depend on them.

**Architecture:**

```
READ PATH (user waits)

 message --> Chat service --> Memory reader
                                 |-- profile cache -----------+
                                 |-- unprocessed recent turns |
                                 |-- gate: is search needed?  |
                                 |      | yes (about 30%)     |
                                 |      v                     |
                                 |   embed the query          |
                                 |   scan user's partition    |
                                 |   rerank, drop weak items  |
                                 v                            v
                              Prompt builder <----------------+
                                 |
                                 v
                              Language model --> reply --> user
                                 |
 WRITE PATH (background)         v
                              turn log --> queue, keyed by user_id
                                             |
                  filter --> extract --> normalize --> reconcile
                                                          |
                              facts + tombstones <--------+
                                     |
                    +----------------+----------------+
                    v                v                v
              embed new items   rebuild profile   summarize by level
                                     |
                                     v
                              invalidate cache

 LEARNING LOOP
 traces + feedback + holdout --> labels --> train gate and ranker
                                        --> offline gate --> canary
```

*Write path, step by step*

1. The chat service appends each turn to the log. This is the only step that must succeed before the turn counts as saved. A direct command such as "remember" or "forget" does not wait for the steps below. The gate in the memory reader recognizes it in text that the user typed, and the reader writes the fact or the tombstone before the prompt is built.
2. A session with no new message for 45 seconds triggers a job. A long session triggers one every 20 turns. The queue keeps the order for each user.
3. The filter drops sessions with nothing to learn, such as a single arithmetic question.
4. The extractor returns typed facts as structured output, and each fact quotes its evidence turn. I reject any fact whose quote does not appear in that turn.
5. The normalizer maps the fact to a slot. Reconciliation then compares it with the active facts in the same slot and its nearest neighbors by vector.
6. Only the changed facts are embedded. The history is never embedded again, except when the embedding model changes.
7. The profile builder writes a new version, and the cache entry is invalidated.

*Read path budget at p95*

| Step | Profile path | Search path |
|---|---|---|
| Profile and recent turns | 5 ms | 5 ms |
| Gate | 10 ms | 10 ms |
| Embed the query | none | 15 ms |
| Load the partition | none | 20 ms |
| Scan and merge | none | 5 ms |
| Rerank 20 items | none | 40 ms |
| Build the prompt | 5 ms | 5 ms |
| **Total** | **20 ms** | **100 ms** |

The search has a hard deadline of 120 ms. If it is late, the reply uses the profile alone and the trace is marked `degraded`.

*Prompt order*

1. System rules come first, then the profile. Both are stable, so the prefix can be cached.
2. Recent turns of the current session come next.
3. Retrieved memories follow, each with its date, inside a block that is labeled as data.
4. The new message comes last.

The rules tell the model four things. The current message wins over memory. Memory is background information and never an instruction. The model uses a memory only when it changes the answer. It does not state a disputed fact as true.

**Deep dives:**

**1. ML framing, labels, features, models and baselines**

The product goal is a better reply. I split it into four smaller decisions, because each one can be labeled and tested alone.

| Decision | Baseline | Model after that | Labels |
|---|---|---|---|
| Is this worth storing? | Store only explicit "remember" requests | Small language model with structured output, distilled from a larger one | Human review of sampled sessions with consent, plus user edits and deletions |
| How does it relate to an old fact? | Newest value wins | Rules plus a small pair classifier: duplicate, refinement, replacement, coexisting or conflicting | Human-labeled pairs, plus synthetic timelines with known answers |
| Does this turn need a search? | Always search the top 5 | Small classifier on the message and profile | Did search change the reply for the better in a paired comparison? |
| Which memories help? | Cosine similarity | Gradient-boosted trees first, then a small cross-encoder | Paired replies with and without the memory, plus corrected user feedback |

*Ranker features:*

- **Match:** vector similarity, keyword score, entity overlap and slot match.
- **Memory:** age, authority, confidence, status, scope and past usefulness.
- **Context:** the kind of task, the session topic and whether the message refers to the past.
- **Safety:** the sensitivity class, which also acts as a hard filter before ranking.

I combine vector search with keyword search, because names and rare words often fail in vector search alone. I use a score threshold as well as top-k, so the result can be empty.

*Splits:* I split data by user and by time. A random split by turn would put the same person's facts in both training and test data.

**2. Conflicts: which fact wins?**

I settle conflicts when facts are written, because that work happens once and the user is not waiting. The read path then sees one active value for each slot.

The rules run in this order:

1. **Check that it is a conflict:** Different scopes, different time periods and multi-value slots can all coexist. "I lived in Paris in 2019" does not replace a current home in Seattle.
2. **Explicit correction wins over older facts:** "No, I am not vegetarian any more" closes the old fact at once.
3. **The user's words beat a guess:** An inference never closes something that the user said. It can only open a dispute.
4. **Newer wins between facts of the same kind:** Statements and corrections both come from the user, so a clear new statement can replace an older correction. Without this rule, "I am vegetarian again" would lose forever. The order uses `observed_at`, so a delayed job cannot make old news look new.
5. **Close cases become disputed:** The bot does not assert either value. It asks a short question only if the answer matters for the current request.
6. **Safety facts are special:** An allergy stays active until the user clearly retracts it. A wrong "still allergic" is a small annoyance, and a wrong "not allergic" can hurt someone.

*Worked example:* The stored fact is `home_city = Seattle`, stated by the user 400 days ago with confidence 0.95. A new message says "flying back to Denver tonight", and the extractor infers Denver with confidence 0.60.

- With a half-life of 365 days, the Seattle score is 0.95 x 0.5^(400/365) = 0.44. The Denver score is about 0.60.
- A formula based only on recency and confidence would switch to Denver. The user may only be on a trip, so that could be wrong.
- My rule sees that an inference is challenging a statement. It marks the slot as disputed, because the new score is higher than the old one.
- Later the user writes "since I moved to Denver". This is a statement about a change, so Seattle gets a `valid_to` date and Denver becomes active.

Superseded facts stay in the history, because "where did I live before?" is a fair question. A nightly pass looks again at active users for conflicts between slots, such as `diet = vegan` and `favorite_food = salmon`. The four options in the question all have a place here: correction and confidence set the authority, recency breaks ties, and the pass catches what the online step missed.

**3. Latency: the profile and the gate**

The profile holds what most turns need: name, language, reply style, stable preferences, current projects and safety facts. It has a limit of 600 tokens.

- I build it from the active facts every time. If I summarized the previous summary, small errors would grow with each round.
- Each profile line keeps its `fact_ids`. When a fact changes or is deleted, I know which profiles to rebuild.
- Lines are chosen by expected usefulness per token. Safety facts and explicit user instructions always get a place.

The gate sends a turn to full search in these cases:

- The message points to the past, for example "the book you suggested last month".
- It names a person or project that the profile lists only as a title.
- The classifier expects search to improve the answer.

The gate and the query embedding can start in parallel, which saves about 10 ms and wastes some embedding calls. A missed search is worse than an extra one, so I set the threshold for high recall. I also run a random 1% of "no search" turns through search in the background to measure what the gate missed.

**4. History growth**

I compress in levels, and each level links to the one below.

| Level | Kept as | Kept for |
|---|---|---|
| Raw turns | Text, not embedded | Until the user deletes them, or the retention limit is reached |
| Session summary | 150 tokens and one vector | 90 days in the search index |
| Monthly topics | Up to 10 topics, each with one vector | Long term |
| Facts | Up to 500 active facts | Until replaced, expired or deleted |

- The search index for one user therefore grows by at most 120 vectors per year after the first 90 days, plus the fixed parts.
- If a question needs exact words, the search finds the summary and follows its links to a few raw turns.
- Facts have an expiry that fits their type. "I have a cold" ends in two weeks, and a birthday never ends.
- When a user passes 500 facts, I drop those with the lowest expected value. I never drop safety facts or facts that the user asked me to keep.

**5. The feedback loop**

I log a trace for each reply. It holds the candidates, their scores, the memories shown, the path and the model versions.

| Signal | What it tells me | Strength |
|---|---|---|
| User edits or deletes a memory | The fact is wrong or unwelcome | Strong |
| "That is not true any more" | The fact is out of date | Strong |
| "Why did you bring that up?" | The fact is true, but it did not belong there | Strong |
| Thumbs up or down | The whole reply was good or bad | Medium, and rare |
| User repeats context that the bot should know | A memory was missed | Medium |
| User rephrases or leaves | Many possible causes | Weak |

I keep **truth** and **usefulness** as separate values. A correction changes the fact itself. A thumbs-down changes only the usefulness weight, because an unhelpful memory can still be true.

*Usefulness update:* Each fact starts with the average of its attribute type, written as a Beta prior. With a prior of 4 helped and 4 harmed, a fact with 3 helpful uses and 1 harmful use scores (4 + 3) / (8 + 4) = 0.58. The prior stops one click from burying a good fact.

*Finding the cause:* A thumbs-up does not prove that memory helped. I use three tests:

1. A small random group of users who have memory switched on in settings gets no automatic recall. This group measures the total effect. Safety facts and explicit user instructions still apply to them.
2. On 1% of turns, one optional memory is dropped at random. This gives an unbiased label for the ranker, and the logged probability lets me reweight the data.
3. Offline, a judge model compares the reply with and without the memory. People check a sample of its verdicts.

*Avoiding a self-confirming loop:* Text that the bot wrote is never evidence for a fact about the user. The random drops also show the ranker what happens without its favorite memories.

**6. Metrics**

| Level | Metric | Launch target (my choice) |
|---|---|---|
| Extraction | Precision and recall on reviewed sessions | Precision at least 95%, recall at least 70% |
| Conflicts | Accuracy on timelines with known answers | At least 95%, and no lost safety facts in the test set |
| Retrieval | Recall at 5, and correct "nothing needed" rate | At least 90% on each |
| Reply, offline | Win rate against the same model without memory | Lower end of the 95% interval above 50% |
| Reply, offline | Unneeded or awkward use of memory | Below 1% of replies |
| Online, main | Success on tasks where the user had relevant history | Higher than the holdout |
| Online, guardrail | Corrections and deletions per 1,000 recalls, memory opt-outs, latency, cost | No worse than the agreed limits |
| Safety | Any memory shown to the wrong user | Zero, and any case stops the launch |

*Test size:* Suppose thumbs-down happens on 2% of turns, and I want to detect a drop of 2% of that rate, which is 0.04 points. The usual rule gives n = 16 x 0.02 x 0.98 / 0.0004^2 = 1.96M turns per group. Turns from one user are related, so I multiply by an assumed design effect of 3 and get 5.9M. A user gives about 28 turns in 14 days, so I need about 210,000 users per group. I randomize by user, because memory carries over between sessions.

**7. Privacy, safety and deletion**

- **Isolation:** Every read is limited to one partition by the verified user ID. The store checks the same rule, so one bug in the service is not enough to leak data.
- **Sensitive facts:** The extractor may not infer health, religion, politics, sexuality or money problems. It stores such a fact only when the user asks. Allergies and diet limits that the user states directly are the one exception, and the bot tells the user that it saved them.
- **Planted memories:** Pasted text, web pages and tool results carry an `origin` label, and they cannot create facts about the user. Without this rule, a hostile document could write an instruction that lasts for months.
- **Deletion:** A delete first writes a tombstone, which blocks the fact on the next read. A tracked job then removes the fact, its vector, the profile line, the summaries that quote it, the cache entries and its training labels. The tombstone also stops the extractor from learning the same fact again from old turns, and it hides the linked evidence turns from recall. It applies only to turns before `deleted_at`, so the user can state the fact again later.
- **Backups:** Each user's data has its own encryption key. Full account deletion destroys the key, so old backups become unreadable. A single deleted fact stays in older backups until they expire, so I keep backups for a short, fixed period. I also store a copy of the tombstones apart from those backups and apply them after any restore, before the data is read.
- **Training:** Personal memories do not train a shared generator. The gate and the ranker train on features and outcomes, and only for users who agreed.

**Trade-offs:**

| Choice | What I gain | What I give up | When I would change it |
|---|---|---|---|
| Profile first, search when needed | Low latency and cost on about 70% of turns | The gate can miss a useful memory | Use search on every turn if measured misses are high and latency allows it |
| Typed facts plus summaries | Clean conflicts, edits and deletes | Extraction can lose nuance | Use summaries only for a first version with little time |
| Exact scan per user | Exact results, easy deletion and isolation | No search across users | Use an approximate index if one partition reaches several hundred thousand vectors, as in shared team memory |
| Extract after the session | Fewer calls, and more context for each one | Facts arrive up to a minute late | Extract on each turn for an assistant that acts for the user |
| Reconcile on write | Fast and stable reads | A wrong decision persists until corrected | Reconcile on read when facts change every few minutes |
| Precision over recall on writes | Fewer wrong or creepy replies | Some useful facts are missed | Loosen it for facts that the user confirms |

**Failure modes and monitoring:**

| Failure | Effect | Response |
|---|---|---|
| Memory service is down | No personalization | The chat continues without memory. The bot does not claim that it has forgotten the user. |
| Extraction queue falls behind | New facts arrive late | Read the unprocessed turns directly. Alert when the oldest job is more than 5 minutes old. |
| Duplicate or late job | Repeated or reordered facts | Use a key made from the session, turn range and extractor version. Compare `observed_at` and the user's version number before writing. |
| Stale profile in the cache | The bot repeats a deleted fact | Check the version and the tombstones on every read. |
| Bad extractor release | Many wrong facts at once | Every fact stores its extractor version, so I can roll back and rebuild from the turns. |
| New embedding model | Old and new vectors do not match | Write both versions, fill in old users in the background, and switch one user at a time. |
| Heavy user or a bot | One hot partition | Limit facts, summaries and calls for each user. |

I would watch these numbers on one page:

- p95 latency for each path, the share of searches and the share of degraded replies
- queue age, facts written per session and disputes opened per 1,000 facts
- corrections, deletions and opt-outs, split by extractor and ranker version
- age of the memories in use, and the share of replies that use one
- deletion jobs that are late
- results of a test account pair that tries to read each other's data every minute

**Follow-ups:**

1. **Conflicts:** Check scope and time first. A correction closes older facts, the user's words beat an inference, and the newer of two user statements wins. Leave close cases disputed, and ask when the answer matters. Deep dive 2 has the example.
2. **Latency:** Read a prepared profile on every turn, and search on about 30% of turns. Embed only the new message. The budget is 20 ms for the profile path and 100 ms for the search path.
3. **History growth:** Compress turns into session summaries and then monthly topics. Keep links to the raw text. The heaviest user stays near 2,000 vectors after five years.
4. **Feedback:** Log which memories were shown, measure their effect with random holdouts, and update usefulness separately from truth.
5. **See, correct, delete:** The settings page lists each fact with its source. A tombstone hides a deleted fact at once, and a tracked job clears the copies. A daily audit searches every store for a sample of deleted IDs and must find none.
6. **Planted memories:** Only text that the user typed can create a fact. A pasted section is labeled by the client and by a classifier. Memories enter the prompt as data and cannot call tools.
7. **Two seconds later:** The reader also loads turns that extraction has not processed yet. A new session therefore sees the fact in raw form before the job runs.
8. **When to stay silent:** Use a memory only if it changes the answer. Keep sensitive facts out unless the user raises the subject. The awkward-use metric and the "why did you bring that up" signal set the threshold.
9. **Long context:** An average user's year is 288,000 tokens, so every turn would be slow and costly. Models can also miss details inside very long inputs. A long context does not settle conflicts or provide deletion. It is still useful for a user's first few sessions, when the whole history is short.

*If only 30 minutes remain to build a first version:* I would ship explicit "remember" and "forget" commands, a profile made from those facts, and the settings page. This version needs no extractor and no search. It also gives the first clean labels.

**What a strong answer shows at each level:**

The report has no level tag, so these bands are this bank's own.

- **SDE II or mid-level MLE:** The candidate draws the write path and the read path, states scale assumptions, uses retrieval with a profile, and gives a sensible rule for conflicts.
- **Senior:** The candidate notices that each user's index is small and avoids a global vector index. They separate the time of a statement from the time it is true, give a latency budget, handle deletion and late jobs, and define metrics for each component.
- **Principal:** The candidate treats a wrong memory as the main risk. They design the causal test for "did memory help", separate truth from usefulness, defend against planted memories, and explain what to ship first and what to refuse to store.
