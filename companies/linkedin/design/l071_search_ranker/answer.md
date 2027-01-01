# l071: Machine learning search ranker, full design answer

**Answer in brief:** Retrieval sends 1,000 candidates. A small tree model cuts them to 100, and a distilled cross-encoder with structured features orders those 100. Both stages train on logged outcomes that are corrected for position bias, and human judgments check them. A model launches only when successful searches rise and the latency and safety guardrails hold.

**Plan for a short round:** This question came at the end of a phone screen, so I would aim for about 15 to 20 minutes.

| Minutes | Content |
|---|---|
| 0 to 3 | Domain, success metric, traffic and latency budget |
| 3 to 6 | Draw the online path and the logging loop |
| 6 to 10 | Features, labels, baseline and the second model |
| 10 to 14 | Serving budget, fallback, offline and online tests |
| 14 to 20 | Trade-offs that the interviewer picks |

## **Clarify:**

| Question | Default used here |
|---|---|
| What are we searching? | People on a professional network |
| What does relevant mean? | The result satisfies the query's intent. A click is only weak evidence. |
| Who supplies candidates? | Retrieval returns up to 1,000 for each query |
| How much traffic is there? | 100 million searches a day, with a peak of 3 times the average |
| What is the latency budget? | 200 ms at p95 for the search, with 120 ms for ranking |
| May I personalize? | Yes, with permitted fields and the connection graph |
| May I randomize a little? | Yes, on 1% of traffic, with small order changes |

**Framing:** This is learning to rank within one query. The input is a query, a user, a context and a candidate list. The output is an order, so only comparisons inside one list matter.

**Two intents:** A name query has one right answer, and speed matters most. An exploratory query such as "data engineer chicago" has many good answers, so fit and variety matter. I report every metric separately for these two groups.

## **Scale:**

All inputs are assumptions from question.md. The per-core and per-GPU speeds are planning values that a load test must confirm.

**Request rate:**

- 100M / 86,400 = about 1,160 searches a second on average.
- The peak is 3 x 1,160 = about 3,500 a second.

**First stage, light ranker:**

- 3,500 x 1,000 candidates = 3.5M scores a second at peak.
- At 5 microseconds a row on one core, that is 17.5 busy cores. At 50% use I need 35 cores.
- Moving the features is also a real cost. The light ranker reads up to 50 features, and sending 50 x 4 bytes for 1,000 candidates is 200 KB a query, or 0.7 GB a second at peak.
- The fix is to keep static candidate features in memory beside the light ranker, so only IDs and scores cross the network.

**Candidate feature memory:**

- One profile needs a 128-byte embedding (128 values in int8) and about 128 bytes of packed features, which is 256 bytes.
- 1B profiles x 256 bytes = 256 GB. With 16 shards, each shard holds 16 GB before replicas.

**Second stage, heavy ranker:**

- 3,500 x 100 candidates = 350,000 pairs a second at peak.
- If one GPU scores 20,000 pairs a second, I need 17.5 GPUs. At 60% use this becomes about 30.
- Two regions that can each carry the full peak need 60.
- If 40% of queries are name queries that skip this stage, the need falls to 210,000 pairs a second, or 18 GPUs a region.

**Ranking latency budget:**

| Step | p95 budget |
|---|---|
| Query understanding and embedding | 15 ms |
| Online feature reads, in one batch | 20 ms |
| Light ranker over 1,000 | 15 ms |
| Heavy ranker over 100 | 50 ms |
| Filters, business rules and logging handoff | 10 ms |
| Reserve | 10 ms |
| **Total** | **120 ms** |

Retrieval gets 60 ms and the network gets 20 ms, so the search totals 200 ms. Percentiles do not add exactly, so I would check the full path with traces.

**Logging:**

- Shown results need 100M x 10 x 800 bytes = 0.8 TB a day.
- Full candidate lists for 1% of searches need 1M x 1,000 x 800 bytes = 0.8 TB a day.
- The total is 1.6 TB a day, or 144 TB for 90 days before compression.

## **API:**

```
POST /v1/rank
{
  "request_id": "r-81",
  "viewer_id": "m-17",
  "query": {"text": "data engineer chicago", "locale": "en-US"},
  "context": {"device": "mobile", "session_id": "s-5"},
  "candidates": [{"id": "m-901", "retrieval_score": 12.4, "source": "lexical"}],
  "k": 10,
  "deadline_ms": 120
}

200 OK
{
  "request_id": "r-81",
  "results": [{"id": "m-901", "score": 2.31, "position": 1}],
  "model_version": "l2-2026-12-01",
  "ranker_used": "heavy",
  "degraded": false
}
```

- The caller passes its deadline, so the ranker can skip the heavy stage when little time is left.
- `ranker_used` and `degraded` go into the log. Training and analysis can then separate fallback traffic.
- A repeated `request_id` is safe because ranking changes no user state. The log removes duplicates by that ID.

## **Data model:**

| Record | Key | Main fields |
|---|---|---|
| Candidate features | member_id | embedding, title, skills, location, quality, updated_at |
| Viewer features | member_id | industry, location, recent search topics, activity counts |
| Pair features | viewer_id, candidate_id | connection distance, shared connections, past views |
| Rank log | request_id | query, candidates, features used, positions, scores, model version, experiment arm, swap probability |
| Outcome log | request_id, candidate_id | impression, view, dwell time, message, request, reply, time |
| Judgment | query_id, candidate_id | grade 0 to 3, rater type, guideline version |
| Model registry | model_version | data snapshot, feature list, code version, metrics, approval |

The rank log stores the feature values that the model used at serving time. Training reads those values directly, so training and serving cannot disagree about them.

## **Architecture:**

```
 user query
     |
     v
 [Search gateway] ---> [Query understanding: tokens, language, intent, embedding]
     |
     v
 [Retrieval: keyword + vector] ---- up to 1,000 IDs
     |
     v
 [Hard filters: blocked, hidden, removed]
     |
     v
 [Light ranker, beside sharded candidate features]
     |  top 100                          ^
     v                                   | stream + daily batch
 [Online feature store] <----------------+---- profile edits, activity
     |  one batched read
     v
 [Heavy ranker on GPU] --- timeout ---> [use the light ranker's order]
     |
     v
 [Final rules + filter recheck] ---> page of 10
     |
     v
 [Rank log] + [Outcome log]
     |  join by request_id, then wait for late outcomes
     v
 [Training data] -> [Train] -> [Offline gate] -> [Registry]
                                                    |
              shadow -> canary -> A/B test -> full traffic
```

## **Deep dives:**

### 1. Features

| Group | Examples | Source and freshness |
|---|---|---|
| Query | tokens, language, intent, detected title, place and company, embedding | computed for each request, cached for common queries |
| Candidate | title, skills, location, profile completeness, embedding, popularity | batch each day, with edits streamed within 10 minutes |
| Viewer | industry, location, recent searches | batch, plus session events within seconds |
| Pair | connection distance, shared connections, same company or school | graph service, read for the top 100 only |
| Match | BM25 for each field, embedding similarity, title match, place match | computed for each request |
| Context | device, time, entry point | taken from the request |

- **Popularity needs care:** I use a smoothed rate, (clicks + a) / (impressions + b), and I correct impressions for position. Raw counts favor profiles that were already shown often.
- **Missing values:** I pass an explicit missing flag and a default. The model sees the same flag in training.
- **Position:** Shown position is not a ranking feature here, because the propensity weights in deep dive 3 already correct for it. A model that takes position as a training input, with one fixed value at serving time, is the alternative. Using both would correct the same bias twice.
- **Leakage:** Every feature is joined as of the time of the query. A view count that includes the clicked view would leak the label.

### 2. Labels

I turn each shown result into a graded label.

| Grade | Evidence |
|---|---|
| 3 | A message or request that the other person accepts or answers within 7 days |
| 2 | A message, follow or connection request |
| 1 | A profile view of at least 15 seconds |
| 0 | Shown and seen, then passed over for another result, or opened with a quick return |

- **Unseen results:** A candidate that never entered the screen has no label. It is not a negative.
- **Late outcomes:** Grade 3 can take 7 days. I train on data that is at least 7 days old, or I start at grade 2 and correct the label later.
- **No click:** The user may have found the answer in the preview. I treat a search with no action as unknown and leave it out. If the user quickly rewrites the query, its shown results get grade 0.
- **Human judgments:** I keep about 5,000 queries, sampled across common, middle and rare queries, with graded results. This set catches a model that wins clicks and loses relevance.
- **LLM judges:** A language model can grade more pairs. I would first measure its agreement with trained raters, and I would keep the human set as the reference.

### 3. Position bias

Users look at the top more often, so clicks mix relevance with position. A common simple model is P(click) = P(seen at position k) x P(relevant).

1. On 1% of traffic, swap one adjacent pair at random and log the swap probability.
2. Compare click rates for the same positions across swaps. This gives the relative chance that each position is seen.
3. Weight each clicked result by 1 / propensity. For example, if position 5 is seen 0.25 times as often as position 1, a click there gets weight 4.
4. Cap the weight at 10. The cap adds a little bias and removes a large amount of variance.

This method does not repair results that were never shown at all. A small exploration slot can show a few of them, with a quality floor. Users also trust top results more than they should, so I check the correction against human judgments.

### 4. Baseline

I launch in this order:

1. **Rule baseline:** Order by BM25 and connection distance. It needs no training data, and it starts the logs.
2. **Learned baseline:** Train gradient-boosted trees with LambdaMART on about 50 features. LambdaMART learns from pairs and weights each pair by how much a swap changes NDCG.

**Choosing the loss:** A pointwise loss predicts each label alone, so it suits calibrated probabilities. A pairwise loss learns which of two results is better. A listwise loss scores the whole order, which is closest to NDCG. I start with the pairwise form because clicks compare results within one list.

The tree model handles mixed feature types, trains quickly and shows which features matter. Its weak point is text, because it sees only match scores that I designed.

### 5. The two-stage model

**Light ranker:** It is a small tree model over 30 to 50 cheap features and one embedding similarity. Its job is to keep good candidates. I measure how many of the heavy ranker's top 10 survive in its top 100, and I aim for 99%.

- Its training data must include candidates from the full list of 1,000, because that is what it sees at serving time.
- The heavy ranker scores the logged 1% of full lists offline, and those scores teach the light ranker.

**Heavy ranker:** It is a small transformer that reads the query with the candidate's title, headline and skills. I join its output with structured features in a few dense layers.

- A large teacher model scores pairs offline, and the small model learns from it.
- The training loss is a listwise softmax over the shown results, with propensity weights. A second head predicts grade 2 or better.
- The softmax loss ignores a constant added to every score in a list. Its scores are therefore good for ordering and are not probabilities. The second head supplies a calibrated probability if a threshold is needed.

**Why two stages:** Scoring all 1,000 candidates with the heavy model needs 10 times the GPUs, or about 300 a region. One light stage alone loses the text understanding that helps exploratory queries.

### 6. Training pipeline

1. Join rank logs with outcomes by `request_id`, and wait for the label window to close.
2. Check schema, ranges, missing rates, duplicates and label rates. A failed check stops the run.
3. Remove bots, internal traffic and degraded requests.
4. Sample. If 30% of searches have an action, 14 days give 100M x 0.3 x 14 = 420M groups. I start with 50M groups, or about 500M rows, and I keep extra rare queries with sampling weights.
5. Split by time. I train on days 1 to 14, validate on day 15 and test on days 16 and 17. All 17 days must already be past the 7-day label window.
6. Train, compare with the live model on the same test days, and store everything in the registry.
7. Retrain the light model each day and the heavy model each week. Both cadences are starting points, and I would measure how fast quality decays with age.

### 7. Serving

- **Batching:** The heavy ranker scores the 100 pairs of one query in one batch. It may wait up to 3 ms to add other queries.
- **Speed:** I use int8 or half precision, short text fields and length buckets.
- **Caching:** Query embeddings cache well. Final orders are personal, so I cache them only for a session and a short time.
- **Scaling:** Both rankers add replicas when queue time or utilization rises. New GPU replicas start slowly, so I keep spare capacity for the daily peak.
- **Deadline:** Each dependency has a timeout. When less than 50 ms remain, the service returns the light ranker's order.
- **Fallback chain:** The order is heavy ranker, light ranker, then retrieval score. Hard filters run in every case.
- **Consistency:** One feature definition feeds both the batch job and the online path. A daily job recomputes a sample and compares it with the logged values.

### 8. Offline evaluation

| Metric | Purpose |
|---|---|
| NDCG@10 | Main measure of order for graded labels |
| MRR | Name queries, where one result is right |
| Precision@5 on human judgments | Protection against clickbait and bias in the logs |
| Recall@1,000 | Quality of retrieval, reported separately |
| Survival of the top 10 | Quality of the light ranker |

**Worked example:** The shown order has grades 3, 0 and 2. The gain is 2^grade - 1, so the gains are 7, 0 and 3.

- DCG = 7/log2(2) + 0/log2(3) + 3/log2(4) = 7 + 0 + 1.5 = 8.5.
- The ideal order has gains 7, 3 and 0, so its DCG = 7 + 3/1.585 = 8.893.
- NDCG@3 = 8.5 / 8.893 = 0.956.

I break every metric down by query frequency, intent, language, new against returning viewers, and device. An average can hide a loss on rare queries.

### 9. Online evaluation

- **Primary metric:** The rate of successful searches, as defined in the assumptions.
- **Supporting metrics:** Time to success, query rewrites, and messages that get an answer.
- **Guardrails:** p95 latency, errors, empty pages, reports, blocks, and connection requests that recipients ignore.
- **Unit:** I randomize by user, because one user's searches are related.

**Sample size:** Suppose the success rate is 40%, and I want to detect a change of 0.2 points.

- n = 16 x 0.4 x 0.6 / 0.002^2 = 960,000 searches in each arm, for 80% power at the 5% level.
- Searches from one user are related, so I double this to about 1.9M.
- With 1% of traffic in each arm, each arm gets 1M searches a day, so two days reach the count. I still run two weeks to cover weekly patterns and early novelty effects.

**Interleaving:** I can first mix the results of two rankers in one page and count which ranker's results win. This often needs far less traffic. It compares relevance only, so the A/B test still decides the launch.

### 10. Feedback loop, fairness and safety

- **Feedback loop:** The model decides what is shown, and the shown results become training data. Randomized swaps, a small exploration slot and human judgments break part of this loop.
- **Protected traits:** I do not use them as features. Names, schools and places can stand in for them, so removing the fields is not enough.
- **Fairness checks:** I compare exposure in the top 10 with the share among equally relevant candidates, using aggregated data that privacy and legal teams approve.
- **Recipient harm:** A ranker tuned for messages can flood popular people. I cap the exposure of overloaded recipients and watch their ignore and report rates.
- **Abuse:** Fake profiles and stuffed keywords can win on text match. An integrity score filters clear cases before ranking and lowers doubtful ones.
- **Privacy:** Logs have a retention limit, and deletion requests reach training data. A blocked member never appears, even in the fallback path.

## **Trade-offs:**

| Choice | Benefit | Cost | When I would change it |
|---|---|---|---|
| Tree baseline first | Fast to build, cheap and easy to explain | Weak on text and meaning | When rare or exploratory queries trail in the slices |
| Two stages | Heavy model at one tenth of the cost | The light stage can drop a good result | When top-10 survival falls below 99% |
| 100 heavy candidates | Room for good results from deep positions | 30 GPUs a region | When 50 give the same NDCG, because that halves the cost |
| Cross-encoder | Reads query and candidate together | Cannot be computed in advance | When the budget allows only dot products |
| Listwise loss | Matches the goal of ordering a list | Scores are not calibrated | When a threshold or a blend with ads needs probabilities |
| Click labels | Large and fresh | Biased by position and presentation | When I need truth, I use judgments |
| Logged features | No skew between training and serving | 1.6 TB a day | When storage is tight, I sample frequent queries |
| Personalization | Better for name and network queries | Privacy risk and narrower results | When the query is clear without the viewer |

## **Failure modes and monitoring:**

| Failure | How I notice | Response |
|---|---|---|
| Heavy ranker is slow or down | p95 latency, timeout rate, share of degraded requests | Serve the light ranker's order, then add capacity |
| Feature store is slow | Dependency latency, missing rate for each feature | Use defaults, and skip the pair features |
| A feature stops updating | Age of the newest value | Freeze promotion and repair the stream |
| Training and serving disagree | Daily comparison of recomputed and logged values | Block the launch and fix the shared definition |
| Quality drifts | Score distribution, NDCG on fresh data, success rate by slice | Retrain, or return to the previous model |
| Bad model launch | Canary guardrails | Automatic rollback to the last approved version |
| Outcome events are lost | Ratio of outcomes to impressions | Stop training on those days |
| Light ranker drops good results | Survival on the 1% of full lists | Retrain it, or pass more candidates |
| Hidden profile appears | Audit query over final pages | Treat it as an incident, because filters run twice |

**Launch steps:** A new model runs in shadow on copied traffic first. It then takes 1% as a canary, enters the A/B test, and finally takes all traffic. The previous model stays loaded for fast rollback.

## **Follow-ups:**

1. **Baseline, scalability against performance:** The rules and trees scale well, because 35 cores score every candidate at peak. Their quality stops improving when a query needs meaning beyond shared words. The baseline still does two important jobs. It creates logged data, and it tests whether learned ranking beats a plain text score.

2. **Complex design, latency against performance:** I plot NDCG against p95 latency for 25, 50, 100 and 200 heavy candidates, and for two model sizes. I choose the cheapest point where more time gives no useful gain. Distillation, lower precision and skipping name queries move the curve before I buy hardware.

3. **What data collection with the baseline means:** It serves all three purposes, and each needs its own step. The rule ranker solves cold start for the system, because it creates the first impressions and outcomes. The logs carry that ranker's exposure bias, so I add randomized swaps from the first day. The simple model then shows which features and labels hold signal.

4. **Clicks rise but successful searches stay flat:** I do not launch on clicks. The likely cause is attractive results that do not satisfy the query. I check short visits, rewrites and human precision. I would launch only for a separate proven benefit, such as lower cost.

5. **Offline gain without an online gain:** I check these causes in order:
   - The logged features and the live features may differ.
   - The new model may have been slower, or it may have fallen back often.
   - The offline labels may favor the old ranker's exposure.
   - The gain may sit below the positions that users see.
   - The test may have had too little power.

6. **New member and new profile:** For a new viewer, the ranker uses the query, the location and the declared profile, and missing flags are set. For a new profile, content features and the embedding work from the first minute. The smoothed popularity rate starts at the average, so the profile is not punished for having no history. A small exploration slot collects its first impressions.

7. **Half the latency budget:** Ranking has 60 ms, and query understanding, feature reads and the light ranker alone take 50 ms today. I would set new targets of 10 ms for query understanding, 10 ms for feature reads, 10 ms for the light ranker, 20 ms for the heavy ranker, 5 ms for rules and 5 ms of reserve. To reach them, I cache common queries, drop the slowest pair features after an ablation test, and use a smaller light model. I also cut the heavy list from 100 to 50 and use a smaller distilled model there. Name queries go straight to the light result, and the fallback cutoff falls from 50 ms to 25 ms. I keep the filters and the logging, and a load test must confirm the targets.

8. **Adding a large language model:** I start offline, where it grades pairs, teaches the small ranker and labels query intent. Online use would come last, for a few hard queries over about 10 results, with a strict timeout. Profile text is untrusted input, so it must never act as an instruction to that model.

9. **Unfair treatment of groups:** I compare exposure and success for groups at equal judged relevance, with approved aggregated data. If a gap appears, I look at retrieval, labels and features in that order. A fix can be better labels, removal of a proxy feature or an exposure constraint in the final step. I report the cost of the fix in the primary metric.

10. **Another domain:**

| Part | People search | Job search | Post search |
|---|---|---|---|
| Strong outcome | Accepted request or reply | Completed application, recruiter reply | Long read, save or share |
| Key features | Name, title, connection distance | Skill, seniority, place and pay match | Freshness, author authority, topic |
| Freshness need | Minutes | Minutes, with closed jobs removed at once | Seconds to minutes |
| Main risk | Unwanted contact, unfair exposure | Biased access to jobs, expired jobs | Misinformation, clickbait |

## **What a strong answer shows at each level:**

- **Mid-level:** The candidate names features in clear groups, picks a sensible model, uses NDCG and proposes an A/B test. The candidate needs prompts on bias and fallback.
- **Senior:** The candidate sets a latency budget, explains two stages with numbers, avoids treating unseen results as negatives, and prevents leakage. The design has a fallback path and a rollback.
- **Staff:** The candidate defines success before choosing a model, and gives the baseline a clear purpose. The design covers retrieval, logging, experiments and other teams' needs. The candidate prices the heavy model, names the evidence that would change each choice, and raises recipient harm without a prompt.
- **Warning from the reports:** Reports say that a design which stays inside one service limits the candidate to Senior. I would therefore show the full loop from logs to launch early.
