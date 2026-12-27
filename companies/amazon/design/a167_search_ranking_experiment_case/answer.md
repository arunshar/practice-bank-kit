# a167 answer: Search, ranking and experimentation case study

**Short version:** For search, I retrieve about 1,500 candidates with keyword and embedding search, then score them in two stages. The baseline is a gradient-boosted ranker trained on clicks and purchases with a correction for position bias. I check relevance offline with human grades, compare rankers quickly with interleaving, and decide the launch with a user-level A/B test. The launch rule is written before the test starts. For brand-ad images, I place the brand name from a vetted file and do not let the image model draw it. I then check the rendered pixels before anyone sees the ad.

**Note on the source:** The report names the areas, two usual domains and two recent prompts. The business case, the examples and the numbers here are my practice assumptions.

**Plan for 60 minutes:** Spend 5 minutes on questions, 5 on framing and scale, 10 on the architecture, 12 on labels and the model, 8 on offline evaluation, 13 on the A/B test, and 7 on serving and failures. If the round opens with behavioral questions, shorten the architecture and keep the A/B test.

**Open with the funnel:** Draw retrieval, light ranker, heavy ranker and rules before you name any model. Then pick one area to take five levels deep. My choice is online experimentation.

**Clarify:**

| Question | Answer that I assume |
|---|---|
| Which surface do we rank? | We rank organic results on the product search page. |
| What does the business want? | More shoppers should find and buy something that they keep. |
| What runs today? | A keyword score mixed with popularity runs today. |
| What data exists? | We have impressions, positions, clicks, carts, purchases and returns. |
| What is the latency limit? | The backend has 250 ms at p99. |
| What must never happen? | We must never show unsafe or restricted items, or a wrong final price. |

**Framing:** The input is a query, a shopper context and a catalog. The output is an ordered list. This is a learning-to-rank problem with a retrieval stage in front, because no model can score 200 million products per query. Relevance comes first and expected value comes second. A popular product that does not match the query should never win.

**Scale:**

| Quantity | Arithmetic | Result |
|---|---|---|
| Average load | 300M / 86,400 s | about 3,470 queries per second |
| Peak load | 3,470 x 3 | about 10,400 queries per second |
| Vectors | 200M x 256 dimensions x 1 byte | 51.2 GB |
| Graph links for the vector index | 200M x 64 links x 4 bytes | 51.2 GB |
| Vector index, one copy | 51.2 + 51.2 | 102.4 GB, or 12.8 GB on each of 8 shards |
| First-stage scoring | 10,400 x 1,500 x 2 microseconds | about 31 busy cores |
| Tree ranker | 10,400 x 200 x 20 microseconds | about 42 busy cores |
| Impression log | 300M x 20 results x 100 bytes | 600 GB per day, or 54 TB for 90 days |

**Cost of a cross-encoder:** This model reads the query and product text together. Scoring the top 50 at peak needs 10,400 x 50 = 520,000 pairs per second. A 60% cache hit rate leaves 208,000. If one GPU scores 20,000 pairs per second and runs at 60% load, I need about 18 GPUs. The tree ranker costs far less, so I add the cross-encoder only if a test shows a gain that is worth its cost.

**Main lesson from the numbers:** Storage is small. The cost comes from the number of items that each stage scores, so the design is a funnel.

**Latency budget:**

| Step | p99 budget |
|---|---|
| Query understanding | 15 ms |
| Retrieval, sources in parallel | 45 ms |
| Feature lookup | 20 ms |
| First-stage scoring | 10 ms |
| Second-stage ranking | 50 ms |
| Page rules and diversity | 10 ms |
| Live price and stock check | 20 ms |
| Network and overhead | 30 ms |
| **Total** | **200 ms, which leaves 50 ms of margin** |

**API:**

```
POST /v1/search
  { query, filters, page_cursor, user_or_device_id, session_id, locale }
  -> { search_id, results: [{product_id, position}], next_cursor }

POST /v1/events            (batched, and event_id makes retries safe)
  { event_id, search_id, product_id, type: impression|click|cart|purchase, ts }

GET /v1/assignment?unit_id=...&layer=search_ranking
  -> { experiment_id, variant, config_version }
```

The server logs the position, the variant and the model version under `search_id`. Every later event joins back through that ID.

**Data model:**

| Table | Key | Main fields |
|---|---|---|
| search_log | search_id | query, unit_id, time, variant, model version, retrieval sources |
| impression_log | search_id, product_id | position, features used at serving time, scores, seen on screen or not |
| outcome | event_id | search_id, product_id, type, time, value, later cancellation or return |
| judgment | query, product_id, guideline version | grade 0 to 3, rater count, agreement |
| feature_store | product_id, or query and product_id | value, computed time, version |
| experiment | experiment_id | hypothesis, salt, layer, allocation, metrics, minimum effect, launch rule |
| exposure | experiment_id, unit_id | variant, first exposure time |

I log the features at serving time. Training then uses the same values that the model saw, which prevents training and serving skew. It also prevents leakage from the future.

**Architecture:**

```
 shopper -> search service -> query understanding (spelling, category, intent)
                |                      |
                |        +-------------+--------------+
                |        v             v              v
                |     keyword 800   embedding 500   past behavior 200
                |        +-------------+--------------+
                |                      v
                |     merge, remove duplicates, apply filters (up to 1,500)
                |                      v
                |          first stage: small model -> 200
                |                      v
                |          second stage: tree ranker -> 50
                |                      v
                |     page rules: safety, diversity, exploration
                |                      v
                +<--- live price and stock check ---- page of 20
                |
                v
      event stream -> join with outcomes -> training data -> train -> gates
                |                                               |
                v                                               v
      experiment analysis                       registry -> canary -> live
      assignment service --(variant and config)--> search service
```

**Deep dives:**

### 1. Retrieval

- **Keyword search:** An inverted index with BM25 handles exact words, brands and model numbers.
- **Embedding search:** A two-tower model puts queries and products in one vector space. It finds products that match the meaning with different words. I train it on purchased pairs, with random negatives and hard negatives.
- **Past behavior:** A table lists products that shoppers bought after the same query. It is very strong for common queries and empty for rare ones.
- **Metric:** I measure recall@1,500 against purchased and highly graded products. The ranker cannot recover a product that retrieval missed.

**The two-tower loss:** One tower encodes the query and shopper as a vector u. The other encodes the product as a vector v. The score is s(u, v) = u . v / t, where t is a temperature. In a batch of B purchased pairs, every other product in the batch serves as a negative.

```
s'(j, k) = s(u_j, v_k) - log Q(k)
L        = -(1/B) * sum_j log( exp(s'(j, j)) / sum_k exp(s'(j, k)) )
```

Q(k) is the chance that product k lands in a batch. Popular products appear as negatives more often, so subtracting log Q(k) stops the model from punishing them too hard. The gradient for row j raises the score of the true pair by 1 - p(j, j) and lowers each negative k by p(j, k). Here p is the softmax over the row. A triplet loss, max(0, margin - s(u, v+) + s(u, v-)), is the simpler alternative and compares one negative at a time.

**Why a single-tower model cannot retrieve:** It reads the query and the product together, so nothing about a product can be computed in advance. It would need one forward pass per product at request time. At peak, that is 10,400 x 200M = about 2.1 trillion passes per second. Two towers let me compute every product vector offline, index them with an approximate nearest neighbor library such as Faiss or ScaNN, and compute only the query vector live.

**The three tiers:**

| Tier | Input to output | Model and features | When |
|---|---|---|---|
| Retrieval | 200M to 1,500 | two-tower with ANN, plus keywords and past behavior | launch and later |
| Light ranker | 1,500 to 200 | launch: a small model. Later: gradient-boosted trees (GBDT) on cheap features | tens of microseconds per item or less |
| Heavy ranker | 200 to 50 | launch: LambdaMART. Later: deep multi-task model on all features | the richest model |
| Re-ranking and rules | 50 to a page of 20 | diversity, safety, exploration | after the models |

The textbook target is GBDT as the light ranker and a deep model as the heavy ranker. I launch with trees in the heavy slot because they are a strong, cheap baseline. A deep ranker must beat them first. Scoring 200 items at peak is 2.08M items per second. If one GPU scores 200,000 items per second and runs at 60% load, the deep ranker needs 18 GPUs.

### 2. Labels

- **Behavior labels:** I set purchase to 3, cart to 2, click to 1 and seen without a click to 0. I tune these grades, because they encode a business choice.
- **Position bias:** Shoppers click high positions partly because they are high. I weight each click by 1 / P(look at that position), and I cap the weight to limit variance. In Example 2, this gives B 0.20 and A 0.12.
- **Other fixes:** I can feed position to the model and set it to a constant at serving. I can also keep a small randomized holdout whose order does not depend on the model, and train or check on it.
- **Estimating the look rate:** I swap neighboring results at random on about 1% of traffic. The change in clicks for the same product shows the effect of position.
- **Human grades:** Raters grade a sample of pairs from common, medium and rare queries. These grades measure pure relevance and do not depend on what the old ranker showed.
- **Late labels:** I wait 7 days for purchases before training. Returns take longer, so I model them separately.

### 3. Features

| Group | Examples |
|---|---|
| Query and product | BM25 by field, embedding similarity, category match, brand match |
| Product | smoothed conversion rate, rating, review count, price against its category, delivery speed |
| Query | length, frequency, intent, category spread |
| Shopper | recent categories, size or brand preference, used only with permission |
| Context | device, hour, locale |

**Training and serving parity:** One feature store holds one definition of each feature, and both the trainer and the online ranker read it. Ad hoc code in the serving path drifts from the training code, through a different time window, default value or tokenizer. The model then sees inputs that it never learned from. I log the served values, join with point-in-time rules, and recompute a sample offline each day. An alert fires when the two values differ too often.

Position is known in training and unknown in serving. If I use it as a feature, I set it to a fixed value at serving time. I use either this method or inverse weighting, so that I do not correct twice.

### 4. Model and baseline

1. **Baseline 0:** This is the live ranker, BM25 with popularity. Every claim of a gain is against this system.
2. **Baseline 1:** LambdaMART is a gradient-boosted tree model that optimizes the order of a list. It trains quickly, handles mixed features and is cheap to serve. I launch this first.
3. **Next model:** A neural ranker has a shared body with separate heads for click, dwell time, cart and purchase. Clicks are dense and purchases are sparse, so the shared body learns more than a purchase head could alone. The extra tasks also act as a regularizer, and the re-ranker gets several signals to combine. The source's own example heads are click, dwell time, share and completion, which suit a content feed. A store swaps the last two for cart and purchase. If the tasks hurt each other, I move to task-specific experts (MMoE).
4. **Heavier model:** A cross-encoder scores the top 50, or teaches a smaller model offline. I add it only when it beats Baseline 1 on rare queries.

**Final score:** I first drop items below a relevance threshold. LambdaMART gives one score that is good only for ordering, so Baseline 1 sorts by that score directly. The neural ranker predicts separate outcomes, so there I calibrate the predictions for click, cart and purchase and rank by their weighted sum. Using price in the score would push expensive items up, so I leave it out until an experiment supports it.

**Training split:** I train on older weeks, validate on the next week and test on the week after that. I also hold out some queries completely, which tests how the model handles new queries.

### 5. Offline evaluation

- **Main metric:** NDCG@10 on human grades is the main metric, because the top of the page matters most.
- **Definition:** DCG@k is the sum over positions i = 1 to k of (2^grade_i - 1) / log2(i + 1). NDCG@k divides it by the DCG@k of the ideal order.
- **MRR:** Mean reciprocal rank is the average over queries of 1 / (position of the first relevant result). In Example 1, with grade 2 or more counted as relevant, the reciprocal rank is 1/2. MRR suits queries with one right product, and it ignores everything after the first hit.
- **Worked check:** Grades of 1, 3 and 2 give 1/1 + 7/1.585 + 3/2 = 6.92. The ideal order gives 7 + 3/1.585 + 1/2 = 9.39. NDCG@3 is 0.74.
- **Slices:** I report common, medium and rare queries, new products, categories and devices. An average can hide a loss on rare queries.
- **Uncertainty:** I resample queries with the bootstrap to get an interval on the NDCG difference.
- **Logged data:** Old logs favor the old ranker, because only shown products have outcomes. Importance weighting helps only where the old system could have shown the new order.
- **Gates:** A model moves on if NDCG rises, no key slice drops beyond a set limit, and latency fits the budget.

### 6. Interleaving before the A/B test

Interleaving mixes two rankers in one page. In team-draft interleaving, the rankers take turns picking their next best product, and a coin decides who picks first each round. A click gives credit to the ranker that picked that product.

**Why it is fast:** The same shopper compares both rankers, so differences between shoppers cancel. To detect a 50.5% win share with 80% power, I need about 7.85 x 0.25 / 0.005^2 = 78,500 users with a clear preference.

**Its limit:** Interleaving shows a relative preference. It does not measure revenue, latency or long-term effects. I use it to choose the best candidate for the A/B test.

### 7. The A/B test

**Hypothesis:** The new ranker raises the share of searching users who buy through search, because relevant products appear higher.

**Unit:** I randomize by user, because one shopper should see one ranker. The variant is `hash(experiment_salt + unit_id) mod 10000`. Device cookies cover shoppers who are signed out, and I analyze signed-in users separately as a check.

| Metric type | Metrics |
|---|---|
| Primary | Share of searching users with a purchase from search, net of cancellations |
| Secondary | Revenue per user, searches before a purchase, clicks in the top 3 |
| Guardrail | p99 latency, errors, empty results, returns, ad revenue, unsafe item rate, exposure of new sellers |
| Diagnostic | Query rewrite rate, results by query frequency, share from each retrieval source |

**Metric order:** The north star is long-term revenue per shopper. The proxies are CTR, conversion and purchase share. The guardrails are latency and the brand-safety pass rate, together with the others in the table. Purchase share decides the test, because the north star moves too slowly for a two-week window.

**Sample size:** The usual formula at 5% significance and 80% power is n = 2 x 7.85 x variance / effect^2 for each group.

| Metric | Assumed baseline | Smallest relative effect | Users per group |
|---|---|---|---|
| Buying share | 10% | 1% | about 1.41 million |
| Buying share | 10% | 2% | about 353,000 |
| Revenue per user | mean $8, standard deviation $40 | 1% | about 3.92 million |
| Revenue, with 30% less variance | the same | 1% | about 2.75 million |

Half the effect needs four times the users. The last row uses CUPED, which subtracts the part of the outcome that past behavior predicts. A 30% cut in variance means a correlation of about 0.55 with the earlier period.

```
Y_adj = Y - theta * (X - mean(X))        X = the same user's value before the test
theta = cov(X, Y) / var(X)
var(Y_adj) = (1 - corr(X, Y)^2) * var(Y)
```

X must come from before assignment, so the treatment cannot change it. New users have no X and keep their raw value.

**Traffic and duration:** The revenue test needs 7.85 million users in total. That is about 5% of the 150 million two-week searchers. I still run for two full weeks, because weekdays and weekends differ and early novelty can fade.

**Ramp:**

1. An A/A test checks that the platform finds no difference between equal groups.
2. Shadow traffic checks latency and errors without changing the page.
3. A 1% canary runs for a day and looks only for harm.
4. The main test runs at equal, fixed allocation for two weeks. I exclude the ramp days from the analysis.
5. After launch, 1% of users stay on the old ranker for a few months.

**Validity checks:** I test the split first. In Example 3, chi-square is 2 x 10,000^2 / 5,000,000 = 40, and p is far below 0.001. I then stop and look for a cause, such as lost logs, bots or a redirect. I also analyze by user, because searches from one user are not independent. Metrics per search need the delta method or a user-level bootstrap.

**Pitfalls, one fix each:**

| Pitfall | What happens | Fix |
|---|---|---|
| Interference (a SUTVA violation) | One group changes what the other gets, so the measured gap is wrong. | Randomize whole clusters, regions or time blocks. |
| Novelty effect | Users try the new thing because it is new, and the gain fades. | Run longer and plot the effect by days since first exposure. |
| Primacy effect | Users are used to the old order, so the new one looks worse at first. | Read later days, and check users who are new to the site. |
| Segment differences | A positive average hides a loss for one group. | Fix the segments in advance and correct for multiple tests. |
| Sample ratio mismatch | The split differs from the plan, so the groups are not comparable. | Run a chi-square test first and do not read results until the cause is fixed. |

**Keeping network effects out:** SUTVA is the assumption that one unit's treatment does not change another unit's outcome. On a social graph, friends influence each other, so I randomize graph clusters. In a store, the links are shared stock, sellers, ad budgets and a model that learns from both groups' clicks. I use product or region clusters for stock, time blocks (switchback) for marketplace effects, split budgets for ads, and a separate training log or a frozen model per group for the learning loop.

**Five levels deep on experimentation:**

1. **What do you randomize?** I randomize users, so each shopper sees one ranker.
2. **What if users affect each other?** Shared stock links them, so I measure how often an item sells out. If that is common, I move to cluster or switchback designs.
3. **What does that cost?** There are fewer independent units, so variance rises. The design effect for equal clusters is 1 + (m - 1) x r, where m is the cluster size and r is the correlation inside a cluster. With m = 100 and r = 0.02, it is 2.98.
4. **How do you win back power?** I use CUPED, match clusters in pairs before assignment, and analyze only triggered traffic.
5. **How do you trust the variance?** I compute it at the level of randomization. I then run many A/A splits on past data and check that about 5% come out significant.

**Many metrics:** Ten independent metrics at 5% give a 1 - 0.95^10 = 40% chance of at least one false alarm. One primary metric decides, and I correct the secondary metrics.

**Launch rule, written in advance:**

| Primary metric | Guardrails | Decision |
|---|---|---|
| The interval is above zero | All are within limits | Launch. |
| The interval is above zero | One is broken | Hold, fix the cause and test again. |
| The interval includes zero but is narrow | All are within limits | Do not launch for impact. Launch only if it cuts cost and harm is ruled out. |
| The interval is wide | Any | The test is inconclusive. Run a larger test. |
| The interval is below zero | Any | Stop and study the slices. |

**Serving:** The ranker runs as a stateless service with the model in memory. Product features sit in a key-value store with a small local cache. Common queries can reuse cached retrieval results, but price and stock are always checked live. The cache key includes the variant and model version, so one group never sees the other group's page.

**Feedback loops:** The ranker creates its own training data. Products that it hides never get clicks, so it keeps hiding them. I reserve one lower slot on about 1% of pages for exploration, and I log the probability of each choice. Conversion rates are smoothed toward the category average, which keeps one lucky sale from pushing a product up.

**Safety:** A rule layer after the ranker removes restricted, recalled and unsafe products, and the model cannot override it. Sponsored items stay labeled. I detect click fraud from sellers and remove those events before training. Sensitive shopper traits are not features, and logs have access control and a deletion process.

### 8. Variant: image generation for brand ads

**Framing:** The input is a brand, a product and a brief. The output is a few approved ad images. The same funnel applies: retrieve brand material, generate candidates, filter them with hard checks, rank the survivors and apply business rules.

**Scale:** I assume 100,000 requests per day, 4 images each and 5 GPU seconds per image.

| Quantity | Arithmetic | Result |
|---|---|---|
| Images per day | 100,000 x 4 | 400,000 |
| Generation | 400,000 x 5 s / 86,400 s | about 23 busy GPUs, or 39 at 60% load |
| Text and safety checks | 400,000 x 0.2 s / 86,400 s | about 1 busy GPU |
| Human review of 2% of requests | 2,000 x 30 s | about 17 rater hours per day |

**API:**

```
POST /v1/ad-creatives   { request_id, brand_id, product_id, brief, size, n }  -> { job_id }
GET  /v1/ad-creatives/{job_id}  -> { status, creatives: [{id, url, check_results}] }
POST /v1/creatives/{id}/review  { decision, reason_codes }
```

**Data model:**

| Table | Key | Main fields |
|---|---|---|
| brand_asset | brand_id, version | exact name, logo files, fonts, colors, allowed and banned claims |
| creative | creative_id | job, brand version, prompt, seed, model version, image path |
| check_result | creative_id, check, version | score, pass or fail, evidence crop |
| rating | creative_id, rater_id | rubric scores, preference, reason |

**Architecture:**

```
 brief -> retrieve brand record (by brand_id) -- no record --> stop, ask for assets
              |
              v
   image model draws scene and product, with no text
              |
              v
   compositor places the licensed logo or name from vector files
              |
              v
   gates: OCR of all text, name crop vs reference render, safety
              |                                   |
            pass                                fail -> retry (capped) -> human
              v
   rank by quality score -> advertiser approval -> serve -> CTR, conversion
```

**Brand-name fidelity:**

1. **Ground the request:** I retrieve the exact name, logo and rules from the vetted corpus by brand ID. This is retrieval-augmented generation with an exact key, so a similar brand cannot be returned.
2. **Do not draw the name:** A compositor renders it from the official file. This removes most spelling errors by construction. If the name must sit on a curved or lit surface, I use a text-conditioned model and rely more on the checks.
3. **Verify the pixels:** OCR reads all text in the image and compares the name exactly. It also flags stray or garbled text that the image model added to the background.
4. **Catch look-alikes:** OCR tends to read a near match as the expected word. I therefore compare the name crop with a reference render by shape, or ask a vision model that reads letter by letter. I also normalize the input string and reject mixed scripts, such as a Cyrillic letter inside a Latin name.
5. **Cover the rest with people:** Raters judge the cases that the checks are unsure about. Their preferences train a reward model that ranks candidates or fine-tunes the generator. The reward never overrides a hard gate.

**Retrieval miss on a rare brand:** The system must not guess. It asks the advertiser to upload assets, or it produces an image with no name and no logo. I track the miss rate by brand size.

**Judging generation quality:**

| Layer | Images | Text |
|---|---|---|
| Hard checks | name exact, logo intact, safety | required terms present, banned claims absent, length |
| Fit to the prompt | a per-prompt rubric answered by a vision model, image and text similarity | a per-prompt rubric answered by a model judge, support in the brand record |
| Human | paired preference, defect tags, rater agreement | the same |
| Set level | diversity, and Frechet Inception Distance (FID) for drift | repetition, topic spread |
| Online | CTR, conversion, advertiser acceptance and edit rate, brand-safety pass rate | the same |

FID compares two sets of images, so it cannot accept or reject one ad. A model judge needs calibration against human labels on a fixed set, and it is checked again after every judge change.

**The number that matters for the gate:** It is the share of passed images that are still wrong. If raters audit 3,000 passed images and find no error, the 95% upper bound is about 3 / 3,000 = 0.1%.

**Baseline, training and feedback:** The baseline is a fixed template with the product photo and logo. Generation must beat it on acceptance and conversion. I do not train on clicks alone, because a misleading image can win clicks. Each new model passes a frozen set of hard prompts, including rare brands and look-alike names.

**A/B test:** I randomize by advertiser or split budgets, so both arms do not spend from one budget. The primary metric is conversion per impression. The guardrails are the brand-safety pass rate and complaints.

**90-second answer:** "I treat the brand name as data and not as something to generate. I fetch the exact name and logo from a vetted record by brand ID. The model draws the scene, and a compositor places the name. Then I check the final pixels. OCR compares all text, and a shape comparison catches look-alike letters that OCR would forgive. Anything that fails is retried a few times and then goes to a person. If the brand has no record, I draw no name and ask for assets. Raters review the uncertain cases, and their preferences improve ranking. I measure the share of passed images that are still wrong, because that error reaches customers."

### 9. The five-minute ranking pitch

| Minute | Step | One line to say |
|---|---|---|
| 0.0 to 0.5 | Framing | Rank relevant products first, then expected value. |
| 0.5 to 1.0 | Data and labels | Graded clicks, carts and purchases, corrected for position, plus human grades. |
| 1.0 to 1.5 | Retrieval | Keywords, two-tower vectors and past behavior give 1,500 candidates. |
| 1.5 to 2.0 | Features | One feature store serves training and live ranking. |
| 2.0 to 2.5 | Model | A trees baseline comes first, then a deep multi-task ranker. |
| 2.5 to 3.0 | Training | Weekly time-split training with data checks and a registry. |
| 3.0 to 3.5 | Offline | NDCG@10 and MRR by slice, then interleaving. |
| 3.5 to 4.5 | Online | User-level A/B test with CUPED, guardrails, ramp and holdback. |
| 4.5 to 5.0 | Serving | A 200 ms budget inside a 250 ms limit, with fallbacks. |

Say that this is a system you studied, unless you have shipped one.

**Trade-offs:**

| Choice | Gain | Cost | When I would switch |
|---|---|---|---|
| Two ranking stages | It fits the latency budget | The first stage can drop good items | The candidate set becomes small |
| Trees before a neural model | Launch is fast and cheap | It uses raw text poorly | Rare queries stay weak |
| Purchase share as the primary metric | It is less noisy than revenue | It ignores order size | Order size becomes the goal |
| User-level randomization | Each shopper has one experience | It needs more traffic than search-level tests | The change is invisible to shoppers |
| Exploration on 1% of pages | It gives cleaner data and helps new items | It costs a little relevance | Regret grows beyond a set limit |
| Composite the brand name | Spelling is correct by construction | The text can look pasted on | The name must be part of the scene |
| Strict gates on ad images | Few wrong ads get through | More retries and human review | Never for the brand name itself |

**Failure modes and monitoring:**

| Failure | Signal | Response |
|---|---|---|
| Ranker is slow or down | Timeouts rise | Serve the first-stage order, then the keyword order. |
| Vector index is stale | Recall on fixed queries drops | Use keyword results and rebuild the index. |
| Feature pipeline breaks | Null rate or distribution moves | Use the last good values and block retraining. |
| Model gets worse over time | Online NDCG on fresh grades falls | Retrain, or roll back to the previous model. |
| Event logging fails for one variant | The split check fails | Pause the analysis and repair the logs. |
| The image model misspells or alters a brand name | Gate failures or advertiser rejections rise | Block the image, fall back to a template and pin the last good model. |
| Brand record is missing or stale | Lookup misses or old logos appear | Draw no name and ask the advertiser for assets. |
| The model judge drifts | Agreement with the human set falls | Pin the judge version and calibrate again. |
| Holiday traffic shifts | Slices move together in both groups | Keep the test but avoid general claims from that period. |

**Retraining:** I retrain weekly on a sliding window. Each new model passes data checks, offline gates and a canary. The registry keeps the previous version ready, so a rollback is only a configuration change.

**Follow-ups:**

Numbers 1 to 9 below match the practice follow-ups. The source follow-ups are covered by numbers 10 to 12 and by deep dives 2 (position bias), 5 (NDCG), 7 (metrics, CUPED, pitfalls), 8 (generated ads) and 9 (the pitch).

1. **Which primary metric:** Clicks are sensitive but can reward misleading items. Revenue is close to the goal but noisy. Purchase share is the best middle point, with revenue as a secondary metric.
2. **How many users and how long:** The first row of the table needs 1.41 million users per group. I run for two full weeks even when I reach that number earlier.
3. **Daily looks:** Repeated looks at a fixed 5% threshold raise the false alarm rate. I use a group sequential plan with set looks, or intervals that stay valid at any time. Stopping early for harm is always allowed.
4. **Better but 40 ms slower:** The A/B result already includes the effect of the delay on users. I launch only if the total stays under 250 ms and the guardrail holds. I would also test a distilled model that keeps the gain and removes the delay.
5. **A change to 5% of queries:** I analyze only users who issued a query where the two rankers differ. I compute both orders for both groups, so the trigger is the same on each side. If 25% of users trigger with a 1% effect, the overall effect is 0.25%. Using all users then needs 16 times the base sample. The triggered analysis needs 4 times, because only one user in four counts. Both figures assume that triggered users have the same baseline rate and variance as everyone else.
6. **Shared stock:** Treatment can buy the last item and make control look worse. I check how often low-stock items appear. If the effect is large, I randomize by region or by product cluster, or switch the whole market between rankers by time block. These designs have fewer units, so they need longer tests.
7. **New products:** Text, image, brand and category features give a first score. Exploration slots then collect real outcomes.
8. **Large language models:** I use one offline to grade query and product pairs, after checking its agreement with human raters. It can also rewrite rare queries, with cached results. I would not call a large model for every live query at this latency.
9. **Lasting gain:** I plot the effect by days since first exposure. The 1% holdback then shows whether the gain remains after some months.

10. **Single tower, ad hoc features, loss and heads:** Deep dives 1, 3 and 4 answer these.
11. **A 250 ms budget:** The table above gives 45 ms to retrieval, 10 ms to the light ranker and 50 ms to the heavy ranker. The other steps take 95 ms, and 50 ms stays free.
12. **Generated content and brand names:** Deep dive 8 answers these, including the look-alike letter and the rare brand.

**Offline up, online flat:** I check causes in this order.

1. The test had too little power, so I read the interval before I say "no effect".
2. The feature values differ between training and serving.
3. The two rankers show nearly the same top results.
4. The labels reward clicks or graded relevance, while price or delivery drives purchases.
5. Added latency cancels the gain.
6. The gain sits in rare queries that hold little traffic.

**What a strong answer shows at each level:**

- **L4:** The candidate describes retrieval and ranking, picks a sensible model, and names NDCG and a basic A/B test.
- **L5:** The candidate opens with the funnel, takes one area five levels deep, and handles position bias, late labels and leakage. They set one primary metric with guardrails, compute the sample size and write the launch rule first. The reported round is at this level.
- **L6:** The candidate links the metric to long-term customer value. They handle interference, triggered analysis and feedback loops, and plan the order of launches across teams.

**Common misses:** Many candidates spend the whole round on the model. Others randomize by search, treat a purchase as pure relevance or skip the split check.

**Leadership Principles in this answer:** Relevance before value and the return guardrail show Customer Obsession. The split check shows Dive Deep. Launching trees first shows Frugality and Bias for Action.
