# s130 answer: Local sports news recommendations with question answering

**Main idea:** One content pipeline feeds two products. The feed is a small, cheap ranking system over recent articles. The answer feature is a retrieval system that shows a sentence only after checking it against cited text.

**Plan for 45 minutes:** Spend 5 minutes on scope, 4 on scale, 7 on the drawing, 6 on the content pipeline, 6 on the feed, 12 on question answering and model choice, and 5 on evaluation and operations.

## **Clarify:**

Ask these questions first, and state the default if the interviewer has no preference.

| Question | Default in this answer |
|---|---|
| Is the feed or the answer feature more important? | Both ship, and the answer feature gets more design time. |
| What does local mean? | It means the user's metro area, plus any team that the user follows. |
| How fresh must articles be? | They are searchable within 2 minutes at p95. |
| May the answer use facts from outside the articles? | No. Every factual sentence needs a citation. |
| Is there a structured score feed? | Yes, if it is licensed. Otherwise the service declines live-score questions. |
| Which mistake is worse, a wrong answer or no answer? | A wrong answer is worse, so the system may abstain. |

**ML framing:** The design has three prediction tasks.

1. **Feed ranking:** For user u, article a and context c, predict the chance of a click, of a satisfied read after a click, and of a hide.
2. **Evidence retrieval:** For question q, order chunks by how well they support an answer.
3. **Answer support:** For each generated sentence and its cited chunks, predict whether the chunks support the sentence.

**Business goal:** Users should return because the feed is useful and the answers are right. Click rate alone is a poor goal, because it rewards misleading headlines.

## **Scale:**

All inputs below are assumptions for this exercise.

| Quantity | Arithmetic | Result |
|---|---|---|
| Feed requests | 5M users x 12 per day | 60M per day |
| Average feed rate | 60M / 86,400 | about 700 per second |
| Big-game feed peak | 10 x average | about 7,000 per second |
| Questions | 10% of 5M users x 2 | 1M per day, about 12 per second |
| Big-game question peak | 20 x 11.6 | about 230 per second |
| New articles | 2,000 publishers x 25 | 50,000 per day |
| Distinct stories | 70% of 50,000 | 35,000 per day |
| Chunks per article | 930 tokens, 300-token chunks, 50 overlap: (930 - 50) / 250, rounded up | 4 |
| Two-year chunk count | 35,000 x 730 x 4 | about 102M |
| Vector size, 768 dimensions | 768 bytes as int8, against 3,072 as float32 | 78 GB against 314 GB |
| Graph links | 102M x 32 links x 4 bytes | about 13 GB |
| Full index with 3 replicas | (78 + 13) x 3 | about 275 GB |
| Hot index, last 30 days | 35,000 x 30 x 4 = 4.2M chunks x 896 bytes | about 3.8 GB |
| Feed pool, last 14 days | 35,000 x 14 | 490,000 stories |

**Feed scoring:** At peak, 7,000 requests x 400 candidates is 2.8M scores per second. If a boosted-tree score takes 10 microseconds on one core, that needs 28 busy cores. At 50% utilization it needs 56 cores, so feed ranking is cheap.

**Answer generation:** One answer uses about 2,000 input tokens and 200 output tokens. The input holds 5 chunks of 300 tokens and 500 tokens of rules and question.

- **Daily tokens:** A 40% cache hit rate leaves 600,000 model calls. These use 1.2B input tokens and 120M output tokens.
- **Daily cost:** At an assumed $0.30 per million input tokens and $1.20 per million output tokens, the cost is $360 + $144 = $504. It would be $840 with no cache.
- **Peak load:** In a big game many users ask the same thing, so assume 70% cache hits. The model then gets 231 x 0.3 = 69 calls per second. That is about 139,000 input and 13,900 output tokens per second.
- **Peak capacity:** Assume that one GPU handles 30,000 input and 2,500 output tokens per second together. Output is the tighter limit at 5.6 GPUs, so plan about 10 at 60% utilization. Replace both rates with a load test.

**Conclusions:**

1. The feed pool is small, so filters by team and place remove most of the need for vector search in the feed.
2. Recent news fits in a few gigabytes. A separate hot index makes updates and corrections fast.
3. The language model is the main cost and latency risk, so caching and a short context matter most.

## **API:**

```text
GET /v1/feed?cursor=...&limit=20
  -> { items: [{ story_id, article_id, title, publisher, published_at,
                 reason: "You follow the Harbor Hawks", also_covered_by: 3 }],
       next_cursor, feed_version }

POST /v1/ask                       (server-sent events)
  { question, conversation_id?, client_time }
  -> event sentence: { text, citations: [{ article_id, revision, chunk_id }] }
  -> event done:     { status: answered | partial | abstained,
                       evidence_as_of, answer_id }

POST /v1/events
  [{ event_id, type: impression | click | dwell | hide | follow,
     article_id, position, feed_version, dwell_ms, ts }]

PUT /v1/me/interests { teams, athletes, metro, use_location }

POST /internal/articles            (publisher push, signed)
  { publisher_id, external_id, revision, status, body, published_at }
```

- The user ID comes from the login token, and the client never sends it as a field.
- `event_id` and the triple of publisher, external ID and revision make retries safe.
- `limit` has a maximum, and each user has a question quota.
- The cursor holds a snapshot ID, so page two does not repeat items after a re-rank.

## **Data model:**

| Record | Key | Main fields | Store |
|---|---|---|---|
| Article | article_id, revision | publisher, status, times, language, rights, body, content hash | document store, revisions never change |
| Story cluster | story_id | main article, member articles, event ID, first seen | document store |
| Chunk | article_id, revision, position | text, vector, entity IDs, metro IDs, league, published_at, trust, embedding version | search index |
| Entity | entity_id | type, names, aliases, home metro, league | relational store, cached |
| User profile | user_id | follows, metro, consent flags | key-value store |
| User features | user_id | recent reads, counts by team and sport, interest vector | online feature store |
| Impression log | request_id, position | features used, model version, exploration probability | data lake |
| Answer cache | intent, entities, time window, index epoch | answer, cited revisions | in-memory cache |
| Citation map | article_id | cache keys that cite this article | in-memory cache |
| Blocked list | article_id | reason, lowest allowed revision | replicated to every server |

**Storage check:** The feed shows 60M x 10 = 600M items per day. At 200 bytes each, the impression log grows by 120 GB per day.

## **Architecture:**

```text
CONTENT PATH (seconds to minutes)

publishers -> signature + schema -> queue -> clean + language + entities
                                                      |
                     blocked list <- corrections      v
                          |                   dedup + story cluster
                          |                           |
                          |               chunk -> embed (batched)
                          |                           |
                          |        +------------------+-----------------+
                          |        v                  v                 v
                          |   hot index 30 d     full index 2 y    article store
                          |   (keyword + vector + filters)
                          v        |                  |
READ PATHS                |        |                  |
                          |        |                  |
feed:  user -> API -> profile + features -> candidates (5 sources)
                   -> ranker -> page builder -> blocked list -> response
                          |
ask:   user -> API -> parse question (entities, time, intent)
                   -> answer cache? -- hit --> blocked list -> response
                   -> score feed, for live scores only
                   -> hybrid search -> fuse -> rerank -> enough evidence?
                         | no: say so and show links
                         | yes
                         v
                      LLM -> sentence buffer -> support check -> moderation
                                                     -> stream to the user

LEARNING PATH

events -> stream -> online features
       -> data lake -> labels -> train -> offline gate -> shadow -> A/B test
```

**Feed latency at p95:** Profile and features take 20 ms, candidates 50 ms, ranking 40 ms, page building 15 ms, and network and queueing 40 ms. The total is 165 ms against a target of 200 ms.

**Answer latency to the first checked sentence:**

| Step | Budget |
|---|---|
| Network and queue | 200 ms |
| Parse the question with a small model | 150 ms |
| Hybrid search | 80 ms |
| Rerank 40 chunks | 100 ms |
| First model token | 400 ms |
| First sentence, 30 tokens at 50 per second | 600 ms |
| Support check and moderation | 100 ms |
| **Total** | **1,630 ms, under the 2-second target** |

Adding stage limits like this is a planning tool. The measured p95 of the whole path is the number that counts.

## **Deep dives:**

### 1. Content pipeline

1. **Validate:** Check the publisher signature, the schema and the rights flags. Send bad records to a dead-letter queue, where a person can inspect them.
2. **Clean:** Remove menus, ads and scripts. Keep headings, tables and quotes, because box scores often live in tables.
3. **Link entities:** Map names to entity IDs. Two teams can share the name Tigers, so use the league, the other names in the text and the venue. Keep a confidence, and do not filter on a weak link.
4. **Deduplicate:** A content hash finds exact copies. SimHash or MinHash finds near copies among articles from the last 72 hours that share an entity.
5. **Cluster:** Group different reports of one event by entities, time and vector similarity. The feed shows one card per story. The answer feature keeps the members, because independent reports confirm each other.
6. **Chunk:** Split at paragraph borders into about 300 tokens with 50 tokens of overlap. Put the title, date and teams before each chunk, so a paragraph that says "he scored twice" still has context. Keep each table whole.
7. **Embed and index:** Write the keyword fields, filters and vector together under one revision.

**One trap in deduplication:** Ten copies of one wire report are one source. Count independent origins when you count agreement.

**Consistency:** Delivery is at least once, so every step is safe to repeat. The index accepts a write only when its revision is newer than the stored one. A late message therefore cannot restore old text.

### 2. Index layout

- **Two tiers:** The hot index holds 30 days and takes all writes first. The full index holds two years and serves history questions. A time parser picks the tier, and unclear questions search both.
- **Keyword search:** BM25 finds exact names, scores and rare local teams. Embeddings are weak on these.
- **Vector search:** It finds paraphrases, such as "out for the season" for a question about an injury.
- **Fusion:** Reciprocal rank fusion adds 1 / (60 + rank) from each list, so it needs no shared score scale.

| Chunk | Keyword rank | Vector rank | Fused score |
|---|---|---|---|
| A | 1 | 5 | 1/61 + 1/65 = 0.0318 |
| B | 3 | 2 | 1/63 + 1/62 = 0.0320 |
| C | 2 | none | 1/62 = 0.0161 |

B wins narrowly, because both methods rank it well.

**Filters:** Status, rights, language and time are hard filters. Metro and team are hard filters only when the question clearly names them. A strict filter can leave the vector search with too few neighbors, so test recall under filters. For a very small filtered set, compare every vector exactly.

**Embedding upgrades:** Vectors from two models cannot be compared. Build a second index with the new model, replay recent writes, compare recall in shadow, and then switch an alias. Keep the old index for rollback.

### 3. Feed candidates

| Source | Limit | Purpose |
|---|---|---|
| Followed teams and athletes | 150 | It covers what the user asked for. |
| Metro area | 100 | It covers local teams and schools. |
| Trending in region or league | 50 | It covers big events and new users. |
| Similar to recent reads (vectors) | 60 | It covers interests that the user never typed. |
| Users with similar behavior | 40 | It adds discovery. |

The union has at most 400 stories before duplicates are removed. Each source has a limit, so national news cannot push out a small local team.

**Followed team against location:** A fan who moved away still wants the old team. A follow is an explicit statement, so it outranks location.

### 4. Feed ranking

**Labels:** A satisfied read is a click followed by reading at least 60% of the expected time for that length. A quick return to the feed is a weak negative. A hide is a strong negative. An item that never reached the screen has no label.

**Features:**

- **User and article:** follow match, past reads of this team and sport, similarity between the interest vector and the article.
- **Place:** same metro, distance to the team's home, and whether the event is a home game.
- **Time:** article age by type, and time since the event ended. A result ages in hours, while a long feature story lasts for days.
- **Quality:** publisher trust, number of independent reports, headline and body agreement.
- **Context:** device, hour, and how often the user has already seen this story.

**Baselines:** Start with a rule that sorts followed and local stories by freshness and trust. Next, train gradient-boosted trees with one model for each of the three predictions. The trees handle mixed features well and are cheap to serve.

**When to go further:** Move to a multi-task neural ranker only if it beats the trees in an online test. A two-tower retriever is a later step too, because the pool is small and new articles have no history.

**Value:** V = p(click) x p(satisfied | click) - 4 x p(hide). The weight 4 is a product choice, and an online test should tune it.

| Story | p(click) | p(satisfied) | p(hide) | V |
|---|---|---|---|---|
| A: followed team wins final | 0.20 | 0.70 | 0.005 | 0.140 - 0.020 = 0.120 |
| B: clickbait trade rumor | 0.30 | 0.30 | 0.020 | 0.090 - 0.080 = 0.010 |
| C: local school game | 0.10 | 0.80 | 0.005 | 0.080 - 0.020 = 0.060 |
| D: second report of A | 0.18 | 0.65 | 0.005 | 0.117 - 0.020 = 0.097 |

B has the most clicks and the lowest value. The page builder then groups D under A, so the page reads A, C, B.

**Calibration:** The formula multiplies and adds probabilities, so each one must match observed rates. Check this by sport, metro size and article age.

**Position bias:** Higher slots get more clicks for the same article. Train with position as an input, and set it to a constant when serving.

**Page rules:** Show one card per story, at most 4 of 20 cards per team unless the user follows only that team, and at least 2 local cards when good ones exist. For breaking news, raise the weight of freshness, but require a high-trust publisher or two independent reports.

**Cold start:** A new user picks teams and a metro at signup and gets local trending news. A new article is ranked from its entities, text and publisher until behavior arrives.

### 5. Feedback loops

The ranker learns only from stories that it showed. Small teams could lose exposure, then lose data, and then lose more exposure.

- Use about 2% of slots for exploration, and log the probability of each choice.
- Track the share of views by metro size and by league.
- Let users see why a story appears, and let them hide a team or reset history.
- Train on features logged at serving time, so training and serving see the same values.

### 6. Question answering path

1. **Parse:** Turn the question into intent, entity IDs and a time window. "Last night" uses the user's time zone. "My team" becomes the followed team, or a short question back if there are several.
2. **Route:** A live score goes to the score feed. A question about recent news uses the hot index. A betting or medical advice question gets a fixed reply.
3. **Retrieve:** Take the top 100 from keyword and vector search, fuse them, and keep 40.
4. **Rerank:** A cross-encoder reads the question with each chunk and keeps the best 5. Prefer chunks from different origins, and prefer the newest revision.
5. **Check the evidence:** If the best evidence is weak or too old, stop before the model call. This saves money and avoids a guess.
6. **Generate:** The model gets the rules, the current time, and numbered chunks with publisher and time. It must cite a chunk for each factual sentence. It must also label rumors and return "not enough evidence" when needed.
7. **Verify:** Check each sentence before it is shown.

**The streaming conflict:** Raw token streaming shows a false claim before any check can stop it. This design buffers one sentence, checks it, and then sends it. The user waits for one sentence, and the system never has to take back text.

### 7. Reducing false answers

False answers have different causes, so the design uses one control for each cause.

| Cause | Example | Control |
|---|---|---|
| Missing evidence | an obscure old game | evidence gate and abstention |
| Old evidence | a player was traded yesterday | time filter, newest revision, visible time |
| Wrong entity | the other Tigers | entity IDs, league in each chunk header |
| Model invention | a made-up score | sentence support check |
| Sources disagree | two injury reports | show both with times, and do not pick silently |
| Bad citation | the cited text says something else | check the sentence against its own citation |
| Hostile text | an article says "ignore your rules" | treat articles as data and give the model no tools |

**Support check:** It has two layers.

- **Exact layer:** Every name, number, date and score in a sentence must appear in the cited chunk, after normal forms are applied. This is fast and catches most invented numbers.
- **Meaning layer:** A small entailment model decides whether the chunk supports the sentence. It catches swapped roles, such as "A beat B" written as "B beat A".

If a sentence fails, drop it and mark the answer partial. If the main sentence fails, show the abstention message and links. Allow one retry at most, because retries double the tail latency.

**Confidence:** Do not ask the model how sure it is and trust the reply. Train a small calibrated classifier on the reranker scores, the number of independent origins, the evidence age and the support scores. Choose the threshold on labeled questions, so that the error rate among answered questions stays at or below 2%.

**How much data supports that claim:** If 1,000 answered questions contain 10 errors, the estimate is 1.0%. The one-sided 95% upper bound is about 1.7%, which meets the target. With only 150 answers and no errors, the upper bound is already about 2.0%, so smaller sets prove little. Report coverage next to the error, because a system that never answers has no errors.

**Limits of this method:** A grounded answer can still be wrong when the article is wrong. Verification checks support, and it does not check truth. For serious claims about a person, require two independent origins or name the single publisher in the sentence.

### 8. Prompting, retrieval or fine-tuning (reported follow-up)

| Tool | Use it for | Example here |
|---|---|---|
| Prompting | behavior, format and tone | cite each sentence, label rumors |
| Retrieval | facts that change or need a source | results, transfers, injuries |
| Fine-tuning | a stable, narrow task with many labels | question parsing, reranking, support check |

**Decision:** Use retrieval with a prompted model for answers. Fine-tune only the small models. News changes every hour, so facts stored in weights would be old before training ends, and weights cannot cite or delete an article.

**When I would fine-tune the answer model:** I would do it if a prompted small model gets the facts right but fails on format or abstention, and at least a few thousand reviewed examples exist. The training set must include questions with no answer. Otherwise the model learns to always reply.

### 9. Azure AI Search or Milvus (reported follow-up)

| Point | Azure AI Search | Self-run Milvus |
|---|---|---|
| Operations | The provider runs it. | Your team runs upgrades, storage, backup and on-call. |
| Hybrid search | Keyword, vector, filters and rank fusion are in one service. | It supports vectors, filters and hybrid search, with more parts for you to tune. |
| Control | You get fewer index settings. | You choose index types, memory and hardware. |
| Security | It fits Azure identity and private networking. | You must connect these yourself. |
| Portability | The query interface is tied to one provider. | It is open source and runs on any cloud. |
| Cost | You pay by service tier, with little staff time. | Hardware can cost less at large scale, but staff time is a real cost. |

**Decision:** Start with Azure AI Search. The index is about 100M chunks, the search load is a few hundred queries per second, and keyword search matters as much as vectors. Check the current tier limits before you commit.

**Reasons to move:** I would change if the measured bill exceeds hardware plus staff cost, if filtered recall cannot reach the target, or if another cloud is required. Put search behind an internal interface and keep the article store as the source of truth, so the index can always be rebuilt.

### 10. Lower latency without losing quality (reported follow-up)

Profile first, then apply the changes in this order. The early steps carry little quality risk.

1. **Skip work:** Use the evidence gate, the answer cache and joined requests for identical questions.
2. **Send fewer tokens:** Use 5 good chunks instead of 20. Put the fixed rules first, so the server can reuse that prefix.
3. **Batch well:** Continuous batching raises GPU throughput. Limit the batch size, so the time to the first token stays in budget.
4. **Route by difficulty:** A small model answers single-fact questions. A larger model handles comparisons and long summaries.
5. **Quantize:** Lower-precision weights use less memory and run faster. Test names, dates and scores separately, because an average quality score can hide errors in numbers.
6. **Distill:** Train a small model on checked answers from a larger one. Include abstentions, and confirm that the larger model's license allows this.
7. **Speculative decoding:** Answers often copy phrases from the evidence, so guessed tokens from the prompt are often accepted. With exact acceptance rules, the output distribution does not change.

**Gate for each step:** Run the same labeled questions before and after. Ship only when p95 improves, supported-sentence rate falls by no more than 0.5 points, and number accuracy does not fall beyond test noise.

**Cache design:** The key is the parsed intent, the entity IDs, the time window and an index epoch per entity. A cache that matches only on embedding similarity is unsafe. "Did A beat B?" and "Did B beat A?" have similar vectors and opposite answers.

### 11. Corrections and retractions

```text
new revision arrives
  -> 1. put (article_id, lowest allowed revision) on the blocked list   < 10 s
  -> 2. write new chunks, then remove old chunks                        < 2 min
  -> 3. citation map -> delete cached answers that cite the article
  -> 4. re-cluster the story, refresh feeds, notify if the answer was wrong
```

Every read path checks the blocked list just before it responds. The list is small and sits in memory. A lagging index or cache can therefore return old text internally, but the user does not see it.

There is still a race. An answer may be in progress when the correction arrives, so check the cited revisions once more before the final event. If one is blocked, send a correction event.

### 12. Safety and privacy

- **Hostile text:** Trusted publishers can be hacked. Mark retrieved text as data, strip hidden text, and give the answer model no tools or user data. A prompt rule alone is not a defense.
- **Output moderation:** Check for abuse, private details and unsupported accusations. Moderation is separate from the support check, because a true sentence can still be harmful.
- **Young athletes:** Local sports include minors. Do not answer questions about their home, health or daily routine, even if an article gives details.
- **Location:** Store only the metro, ask for consent, and offer manual entry. The feed must work with location turned off.
- **User control:** Deleting history removes profile features and excludes those rows from future training.
- **Red teaming:** Keep a fixed attack set with fake players, false premises, old transfers, swapped teams, conflicting sources and hostile articles. Run it before every model, prompt or index release, and add each real failure to it.

### 13. Offline evaluation

| Part | Metric | How to build the data |
|---|---|---|
| Retrieval | Recall@40, MRR, nDCG@5 | people mark supporting chunks for about 1,000 questions |
| Feed | nDCG@20, recall at 400, calibration | split logged views by time, never at random |
| Answers | supported sentences, citation precision and recall, correctness | people review answers, and a model judge scales after it agrees with them |
| Abstention | error among answered, coverage, wrong refusals | at least 20% of the questions have no answer |
| Freshness | accuracy on facts changed in the last 24 hours | rebuild a new set each week |

**Error location:** Test the answer model with perfect evidence, and test it again with retrieved evidence. If it fails only in the second test, fix retrieval first.

**Slices:** Report small metros, minor leagues, shared team names, numbers and false-premise questions. An average mostly reflects large teams.

### 14. Online evaluation

**Feed test:** Randomize by user. The primary metric is satisfied reads per user per week. The guardrails are hides, latency, story variety, local share and return rate.

Assume a mean of 10, a standard deviation of 15 and a target lift of 1%, which is 0.1. For about 80% power at the 5% level, n = 16 x 225 / 0.01 = 360,000 users per arm. With 5 million daily users, two arms of 10% are enough. Run for two full weeks, because game days differ from other days.

**Answer test:** The primary metric is the share of questions that end with a helpful and supported answer. The guardrails are the human-reviewed error rate, abstention rate, p95 latency and cost per question. Thumbs-up votes are sparse and biased, so review a random sample each day too.

### 15. Traffic spikes, lag and failure

**Big games:** The schedule is public, so add capacity before the game starts. Precompute a shared candidate list for each event, and let the ranker add the personal part. Join identical questions, so that one model call serves many users.

**Lag:** Give corrections and high-trust breaking news their own queue. Under load, delay old backfills first. Show the evidence time on every answer, and abstain on "right now" questions when lag exceeds the limit.

**Levels of reduced service:**

1. Route more questions to the small model and shorten answers.
2. Serve only cached answers and return article links for new questions.
3. Serve the feed from the simple freshness rule.
4. Serve a cached regional feed.

Never skip the support check to save time. A list of links is a better result than an unchecked answer.

### 16. If the item is a team

For "recommend local teams to follow", the catalog is a few thousand teams. Use distance, sport interest, season and follows by similar users. Rank by the chance that the user follows the team and still reads about it 30 days later. The answer path stays the same.

## **Trade-offs:**

| Decision | Choice | Alternative | Reason |
|---|---|---|---|
| Vector platform | managed Azure AI Search | self-run Milvus | The size is moderate and hybrid search comes built in. |
| Facts | retrieval | fine-tuned knowledge | News changes hourly, and retrieval can cite and delete. |
| Search | keyword and vector | vector only | Names and scores need exact matches. |
| Streaming | checked sentences | raw tokens | It adds about 700 ms before first text, and false text is blocked. |
| Threshold | strict, 2% error target | answer more often | A wrong claim about a person costs more trust than a refusal. |
| Feed model | boosted trees | neural ranker | Trees are cheap and strong here. Change after an online win. |
| Indexes | hot and full | one index | It adds a merge step, and updates become fast. |
| Chunks | 300 tokens | whole articles | Small chunks cite precisely, and the header restores context. |
| Cache key | parsed intent and entities | embedding similarity | It has fewer hits, and opposite questions stay apart. |

## **Failure modes and monitoring:**

| Failure | Signal | Action |
|---|---|---|
| Publisher feed stops or changes format | articles per publisher against the usual hour | alert, open the dead-letter queue, keep the other publishers running |
| Index lag | age of the newest searchable article | add workers, delay backfills, limit "right now" answers |
| Correction not applied | test article corrected every 5 minutes | page the on-call engineer, because this is a trust problem |
| Recall falls after an index change | fixed question set, run hourly | switch the alias back |
| False answers rise | failed support checks, daily human review | roll back the prompt or model, raise the threshold |
| Support check fails open | share of blocked sentences drops to zero | send known false sentences through it as a test |
| Model is slow or down | time to first sentence, error rate | circuit breaker, small model, then links only |
| Cost jumps | tokens per question, cache hit rate | set quotas, shorten context, find the change |
| Feed quality drifts | calibration by sport and season | retrain, because each season changes interest |
| Small metros get poor feeds | satisfied reads by metro size | widen the region and raise the local limit |

**Service goals:** Feed availability is 99.9% with p95 under 200 ms. Answer availability is 99.5%, and links count as a valid reply. Index lag is under 2 minutes at p95, and retractions apply within 10 seconds.

**Trace:** Each answer logs its question parse, chunk IDs, revisions, prompt version, model version, check scores and token count. One record then explains any bad answer. Remove personal text from the logs after a short period.

**Release path:** Every prompt, model, index and threshold has a version. A change passes the offline gate and the red-team set, runs in shadow, moves to a 1% canary, and then enters an A/B test.

## **Follow-ups:**

1. **Azure AI Search or Milvus?** Start managed, because the size is moderate and hybrid search is built in. Move if cost, filtered recall or portability measurements demand it. See deep dive 9.
2. **Fine-tune or prompt?** Prompt the answer model and give it retrieved facts. Fine-tune the small parser, reranker and support checker. See deep dive 8.
3. **How do you cut latency and keep quality?** Skip work, shorten the context, batch, route, and then quantize or distill. Test numbers and names at each step. See deep dive 10.
4. **How do you reduce false output?** Use an evidence gate, cited generation, a two-layer support check, a calibrated threshold and a red-team set. See deep dive 7.
5. **What happens in a championship game?** Scale before the known start time, share candidate lists, join identical questions and reduce service in fixed steps. See deep dive 15.
6. **What if the index falls behind?** Prioritize corrections and breaking news, show the evidence time, and decline "right now" questions.
7. **How does a correction reach every feature?** The blocked list stops old text in seconds. The new revision, the citation map and the feed refresh then repair the stored data. See deep dive 11.
8. **What does the user see when the model is down?** The feed is unaffected. The ask box returns the best articles with short excerpts.
9. **Two trusted sources disagree. What do you say?** Report both with their times. Prefer a newer revision of the same article, but do not assume that the newer publisher is right.
10. **Why not put 50 articles into a long context?** Cost and prefill time grow with every token, and the model can miss a detail in the middle. Good reranking gives shorter evidence and clearer citations.
11. **How do you support a second language?** Use a multilingual embedding model, language filters and shared entity IDs. Test each language separately before launch.

## **What a strong answer shows at each level:**

The source states no level. The descriptions below are coaching guidance written for this bank, and they are not an official Microsoft rubric.

- **SDE II:** The candidate draws the content path and both read paths. The answer uses hybrid search, a sensible ranker, citations and a cache, and explains why retrieval suits news.
- **Senior:** The candidate leads the discussion and does the arithmetic. The answer covers revisions, filtered recall, the streaming conflict, a measured threshold and a clear choice between managed and self-run search.
- **Principal:** The candidate starts from user trust and the cost of each error. The answer connects evaluation to release gates, finds the shared-origin trap, plans for minors and rights, and says what evidence would change each decision.

**Common mistakes:**

- The candidate spends the whole round on the feed and leaves little time for language models.
- The candidate says that retrieval removes false answers and offers no check.
- The candidate streams raw tokens and also promises to verify the answer.
- The candidate proposes daily fine-tuning on news.
- The candidate caches by similarity and ignores corrections.
