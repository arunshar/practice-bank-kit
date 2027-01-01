# p155: Design answer

**Short version:** Two searches run side by side. A keyword index finds names and exact words, and an embedding index finds meaning. Their union of about 1,000 apps goes to a cheap tree model that keeps 100. A larger model then predicts a tap, an install, later use and a quick removal for each of the 100, and a weighted sum gives the order. Clear brand queries skip the larger model and the personal part. Training data is logged at serving time, and a launch is decided by an experiment on installs that last.

**A 45-minute plan:** Use 5 minutes for framing, 4 for scale, 6 for labels and features, 8 for finding candidates, 9 for ranking, 7 for evaluation and 6 for operation. The report lists the same subjects.

**Clarify:**

| Question | Assumption |
|---|---|
| What counts as success? | An install that the user keeps. A tap alone is weak evidence. |
| May revenue change the order? | Only between apps of similar relevance |
| Which personal signals may I use on the server? | Locale, device type and coarse groups. History stays on the phone. |
| How fast must new apps appear? | Within hours |
| Who can override the model? | Editors and policy teams, with a log entry for each change |
| Are ads part of this? | No |

**ML framing:** The input is a query, a locale, a context and the catalog. The output is an order. I split it into two problems with different goals.

| Stage | Question it answers | Goal |
|---|---|---|
| Find candidates | Which 1,000 of 2 million apps could be right? | Recall. A missed app can never be repaired later. |
| Rank | In which order do they help the user most? | Quality of the first page, measured by NDCG@10 |

**Scale:**

The first two rows use the source's figures. The source calls the peak 5 times the average, and its rounded numbers give 50,000 / 11,574, or about 4.3.

| Quantity | Arithmetic | Result |
|---|---|---|
| Average load | 1B / 86,400 s | about 11,600 per second |
| Pairs to score at peak without a cache | 50,000 x 1,000 | 50 million per second |
| Requests that miss the cache | 50,000 x 0.7 | 35,000 per second |
| First ranker | 35,000 x 1,000 x 5 microseconds | 175 busy cores, or 350 at 50% use |
| Requests that need the large model | 35,000 x 0.7 that are not brand queries | 24,500 per second |
| Large model | 24,500 x 100 | 2.45 million pairs per second |
| Accelerators at an assumed 50,000 pairs per second each | 2.45M / 50,000 | 49, or about 82 at 60% use |
| Same model on all 1,000 | 24,500 x 1,000 / 50,000 | 490 before headroom |

**Index memory for 10 million documents:**

- The vectors take 10M x 256 dimensions x 1 byte = 2.56 GB. The links of a graph index take about 10M x 64 x 4 bytes = 2.56 GB.
- The keyword index takes about 10M x 300 words x 3 bytes = 9 GB.
- App features take 10M x 1 KB = 10 GB.

All of this is about 24 GB, so one ordinary server can hold the whole catalog. I therefore copy the full index to many servers and do not split it. Splitting would make each query wait for the slowest part. The load needs many machines, but the data does not.

**API:**

```text
GET /v1/search?q=running+app&locale=en-US&limit=20&cursor=...
  header: coarse group id (optional), device type

200 {
  "request_id": "r-81",
  "intent": "open",
  "results": [ {"app_id": "a-17", "score": 0.213, "reason": "ranked"}, ... ],
  "rerank_pool": [ {"app_id": "a-17", "score": 0.213, "vector": "..."}, ... 100 entries ],
  "model_version": "rank-2026-04-01", "degraded": false }

POST /v1/search/events    impressions, taps, installs, with request_id and position
PUT  /v1/overrides/{app_id}   {type: hide | feature, query_set, locale, until, author, reason}
```

`rerank_pool` is sent only for open queries. The phone can use it to change the order with private history, as deep dive 6 explains.

**Data model:**

| Data | Key | Main fields |
|---|---|---|
| App document | `app_id, locale` | title, subtitle, keywords, description, category, price, developer, version |
| App features | `app_id, locale` | rating, review count, install rate, removal rate, age, quality scores, updated_at |
| Vectors | `app_id, locale, model_version` | 256 numbers of 1 byte |
| Query statistics | `normalized_query, locale` | volume, share of the top app, install rate per app |
| Rank log | `request_id` | query, candidates, features used, scores, positions, model version, exploration probability |
| Outcome | `request_id, app_id` | tap, install, removal within 7 days, use in week 1, kept at day 30 |
| Override | `override_id` | app, type, scope, author, reason, start, end |

The rank log stores the feature values that the model really used. Training reads those values, so the two sides cannot disagree.

**Architecture:**

```text
 phone --> [Edge + gateway] --> [Result cache: query, locale, region, model version]
                                      | miss
                                      v
                         [Query understanding: clean, language, intent, vector]
                                      |
                 +--------------------+--------------------+
                 v                                         v
        [Keyword index, BM25F]                 [Vector index + today's apps]
                 |  500                                    |  500
                 +--------------> union <------------------+
                                      |  up to 1,000
                                      v
                     [First ranker: trees, features in memory]
                                      |  100
                                      v
                     [Second ranker: several predictions per app]
                                      |
                                      v
                     [Overrides, policy filter, variety, trial slot]
                                      |
 phone <-- optional reorder on the phone <--+--> [Rank log] + [Outcomes]
                                                     |
                 [Training] <-- [Join, wait for late labels, remove fraud]
                     |
                 [Offline checks] -> [Shadow] -> [1%] -> [A/B test] -> all traffic
```

**Deep dives:**

**1. Labels**

| Event | Delay | Strength | Weakness |
|---|---|---|---|
| Tap on a result | Seconds | Plentiful | A bright icon also earns taps |
| Install | Minutes | The main business event | Says nothing about satisfaction |
| Removal within 7 days | Days | A clear bad sign | Rare |
| Opened 3 or more times in 7 days | A week | Shows real use | Known only for users who share analytics |
| Still installed after 30 days | A month | Closest to user value | Late and sparse |

- **Unseen results:** A result that nobody saw gets no label. An app at position 40 that never reached the screen is not a bad result.
- **Late labels:** The tap and install parts train on fresh data. The later parts train on data that is old enough for its label. I do not count a 3-day-old install as "not kept".
- **Position:** People look at the top more often, so a tap mixes quality with position. On 1% of searches I swap one neighboring pair at random. The difference in tap rates shows how much each position matters, and I weight the training examples by it with a cap of 10.
- **Human ratings:** Trained raters grade about 5,000 queries from 0 to 3. The sample covers common, medium and rare queries in the main languages. This set catches a model that wins taps with the wrong apps.

**2. Features**

| Group | Examples | Freshness |
|---|---|---|
| App text and media | Title, subtitle, category, icon and screenshot vectors | On each app update |
| App quality | Smoothed rating, install rate, removal rate, crash rate, age | Minutes for counters, daily for the rest |
| Query | Language, length, intent, vector, volume | Per request |
| Query with app | BM25F score per field, vector similarity, title match, past install rate for this pair | Per request, or stored for common queries |
| Context | Locale, device type, system version, hour | Per request |
| Group | A coarse interest group, where the user allows it | Daily |
| Integrity | Fraud score, keyword stuffing score | Hourly |

- **Small counts:** A new app with 3 installs in 20 impressions does not have a 15% install rate. I add a category average of 5% with the weight of 200 impressions. The result is (3 + 10) / (20 + 200) = 5.9%.
- **Hard limits:** An app that cannot run on the device or is not sold in the region is removed before ranking.
- **Time travel:** Each feature in training has the value from the moment of the search.

**3. Finding candidates**

- **Keyword search:** An inverted index covers title, subtitle, keywords and description. BM25F gives the title the largest weight and limits how much a repeated word can add. It is strong for names.
- **Embedding search:** One network turns the query into a vector, and another one turns the app's text, category and icon into a vector. A search for near vectors finds sleep and mindfulness apps for "meditation app".
- **Training the two networks:** A pair of a query and an installed app is a positive example. Other apps in the same batch are easy negatives. Apps that were shown and passed over are hard negatives, and I use them with care, because some of them are also good. Popular apps appear too often as batch negatives, so I lower each score in training by the log of how often that app is drawn.
- **Union:** Each side returns 500 apps. I remove repeats and do not try to compare the two scores here. Both scores become features, and the ranker learns when to trust which one.
- **Exact names:** An exact title match by the real developer is always added to the union. This rule protects brand queries when a model changes.

**Freshness:** The keyword index takes new and changed apps within minutes. The vector index is rebuilt every night. Apps from the current day go into a small extra list. Suppose 10,000 documents change in a day. Scanning 10,000 x 256 bytes = 2.56 MB for each query is trivial, so this list needs no special index.

**4. Ranking in two steps**

| Step | In | Out | Model | Why |
|---|---|---|---|---|
| First | 1,000 | 100 | Boosted trees on about 50 cheap features | It fits in 15 ms, and it is easy to inspect |
| Second | 100 | 20 per page | A network that reads query and app text together with all features | It understands meaning, but it costs 10 times more hardware on 1,000 apps |

The first step has one job, which is to keep the good apps. I measure how many of the second model's top 20 survive in its 100, and I aim for 99%.

**Several predictions:** The second model shares its lower layers and has one output for each event. The final value is a weighted sum.

```text
value = w_t x P(tap) + w_i x P(install)
      + w_k x P(install) x P(kept 30 days | install)
      - w_r x P(install) x P(removed in 7 days | install)
```

P(install) is trained on all impressions, because a user can install without a tap. The last two parts are trained on installs only, so they are multiplied by P(install).

**A worked example:** I use weights of 0.1 for a tap, 1 for an install and 2 for a kept install, and I leave out removals.

| App | P(tap) | P(install) | P(kept, given install) | Value |
|---|---|---|---|---|
| A, a flashy icon | 0.30 | 0.10 | 0.20 | 0.03 + 0.10 + 0.04 = 0.170 |
| B, a solid app | 0.15 | 0.09 | 0.60 | 0.015 + 0.09 + 0.108 = 0.213 |

A model of taps alone would put A first. The combined value puts B first.

**Losses:** Each output uses a simple yes or no loss, which gives calibrated probabilities. A second loss on the whole list, in the style of LambdaRank, improves the order on top of that. A pairwise loss sits between the two. I start with the simple one, because calibration matters for a weighted sum and errors are easy to find.

**Relevance first:** An app below a relevance limit from the human ratings cannot rank in the top 10, whatever its revenue. Revenue enters only as a small term among apps above that limit.

**5. Baselines**

1. BM25F with a boost for rating and installs is the first baseline. It needs no training, and it starts the logs.
2. Boosted trees alone, trained on installs, come next. They must beat the first one.
3. The two-step system must beat the trees by enough to pay for about 82 accelerators.

**6. Intent and personal signals**

- **Detecting a brand query:** For common queries I use behavior. If one app gets more than 80% of the installs for a query, it is a brand query. A small classifier trained on those examples handles rare queries.
- **What a brand query skips:** The tree order with the exact title match on top is good enough for a clear brand query. Such a query skips the large model, and this saves 30% of its load.
- **When the classifier is unsure:** I treat the query as open but keep the exact title match at the top. A wrong "brand" label hides choices, and a wrong "open" label only adds some. The errors are not equal, so I set a high limit for "brand".
- **Personal order on the phone:** The server ranks without personal history. For open queries it also sends the top 100 with a small vector for each app, which is about 100 x 64 bytes = 6.4 KB. The phone compares them with the apps that the user has, and it may move an app by a few places. The history never leaves the phone.
- **A useful side effect:** The server's answer is the same for everyone in a locale and region with the same kind of device, so it can be cached. Group-based features would split the cache, so I use them only after a cache miss and only if an experiment shows a gain.

**7. New apps**

- **Day one:** Text and icon give a vector, so the app can be found at once. Missing counters use the category average and a flag that says "new".
- **Trial slot:** On 1% of open searches, one place between positions 5 and 20 goes to a relevant new app. Thompson sampling picks it, which means that apps with uncertain but possibly high value get tried more often. Searches with a trial slot or a random swap skip the result cache, so one random choice is not shown to thousands of people.
- **Is 1% enough?** If 60% of searches are open, 1% gives 6 million trials a day. If 1,000 apps launch each day and each one needs 2,000 impressions, the need is 2 million. There is room to spare.
- **Fairness:** I track the share of impressions that goes to small and new developers among apps of equal judged relevance. A sudden drop after a launch stops the launch.

**8. Training**

| Part | How often | Reason |
|---|---|---|
| Keyword index | All the time | New names must be found quickly |
| App vectors | Nightly, and hourly for changed apps | Text changes slowly |
| Query network | Weekly | Language changes slowly. A new version needs a full new set of app vectors. |
| Tree model | Daily | It is cheap and follows trends |
| Large model | Two or three times a week | It is heavier, and its late labels change slowly |

I split data by time: older weeks for training, then one week for tuning and one week for testing. Before a run starts, checks cover missing values, label rates, repeated rows and known fraud. Query and app vectors must come from the same model version, so both change together.

**9. Evaluation**

**Offline:**

| Metric | Use |
|---|---|
| Recall@1,000 | The candidate stage |
| Survival of the top 20 | The first ranker |
| NDCG@10 on human ratings | Relevance, free of log bias |
| MRR | Brand queries, where one app is right |
| Calibration per output | The weighted sum |

**An NDCG example:** The shown order has grades 1, 3 and 0. With a gain of 2^grade - 1, DCG = 1 + 7/1.585 = 5.42. The best order gives 7 + 1/1.585 = 7.63. NDCG@3 is therefore 5.42 / 7.63 = 0.71.

**Old logs, new ranker:** The logs contain only what the old ranker showed, so a plain replay favors the old one or misleads in ways that are hard to see. Inverse propensity scoring corrects this. It weights each logged result by the chance that the new ranker would show it, divided by the chance that the old one did. It needs some randomness in the old system, because a result that could never be shown has no weight that helps. A doubly robust estimate adds a model of the reward and lowers the noise. I use both as a filter and never as the final word.

**Online:**

- **Main metric:** The share of searches that lead to an install that is still there after 7 days. The 30-day number follows later.
- **Supporting metrics:** Installs per search, revenue per search, repeated queries, and searches without any action.
- **Guardrails:** p99 latency, share of the catalog that gets shown, share of small developers, hides and reports, and the number of overrides.
- **Size:** If 20% of searches succeed, finding a change of 0.1 points needs about 16 x 0.2 x 0.8 / 0.001^2 = 2.56 million searches per group. Searches by one person are related, so I double that. One percent of traffic has 10 million searches a day.
- **Length:** The count is reached within a day, but I still run two weeks for weekly patterns. I then keep the groups in place until the 30-day label is complete.

**10. Serving**

| Step | Budget at p99 |
|---|---|
| Network and gateway | 40 ms |
| Query understanding | 10 ms |
| Both searches, in parallel | 30 ms |
| First ranker, features in memory | 15 ms |
| Extra features for 100 apps | 20 ms |
| Second ranker | 50 ms |
| Overrides, filters and variety | 5 ms |
| Build the answer | 10 ms |
| **Total** | **180 ms, with 120 ms to spare** |

- **Feature storage:** The features stay with the ranker. Reading 1,000 rows of 200 bytes over the network for 35,000 queries per second would move 7 GB per second. Features take only 10 GB in total, so each ranking server holds them all and receives changes as a stream.
- **Cache:** The key holds the cleaned query, locale, region, device type and model version. An entry lives for 5 minutes. An override removes the affected entries at once.
- **Deadline:** If less than 60 ms are left, the service skips the large model and returns the tree order, marked as degraded.
- **Batching:** The 100 pairs of one query form one batch.

**11. Abuse and safety**

- **Keyword stuffing:** BM25F limits repeated words, and a score for unnatural text lowers the app. A name that copies a known brand goes to review.
- **Fake installs and reviews:** I count an install only after fraud checks on the account and the device. Bursts from few networks, or reviewers who always act together, are removed from features and labels.
- **Overrides:** Hidden apps are filtered before and after ranking, and in the fallback path too. Each override has an author, a reason and an end date.
- **Feedback loop:** The ranker trains on what it chose to show. Random swaps, the trial slot and the human ratings bring in evidence that it did not choose.

**Trade-offs:**

| Choice | Gain | Cost | When I would change it |
|---|---|---|---|
| Both searches | Names and meaning are covered | Two indexes to run | I would keep both |
| Full copies of the index | No waiting for the slowest part | More memory in total | The catalog grows 10 times |
| Two ranking steps | A tenth of the accelerators | A good app can be dropped early | Survival falls below 99% |
| Personal order on the phone | Privacy and a shared cache | Weaker signals and older phones | Users agree to more, and a test shows a gain |
| Weighted sum of predictions | Clear and easy to tune | Weights need experiments | I would keep it |
| Trial slot | New apps get evidence | A small loss on 1% of open searches | The loss shows up in the main metric |

**Failure modes and monitoring:**

| Failure | Signal | Response |
|---|---|---|
| Large model slow or down | Time-outs, share of degraded answers | Tree order |
| Vector index missing or old | Share of results from embeddings, index age | Keyword results only |
| Counters stop updating | Age of the newest value | Freeze launches and repair the stream |
| Training and serving differ | Daily comparison of logged and recomputed values | Stop the launch and fix the shared code |
| Query mix changes, as on a holiday | Distance between today's and training data | Retrain the tree model the same day |
| Bad model | Guardrails at 1% of traffic | Automatic return to the old version |
| Brand query broken | 1,000 fixed brand queries checked every 10 minutes | Page someone, and fall back to the exact match rule |

I split every chart by locale, by query frequency and by intent. An average would hide a model that fails in one language.

**Follow-ups:**

1. **One model for all apps?** 50,000 queries x 2 million apps is 100 billion pairs per second. Even the tree model would need 500,000 busy cores.
2. **Keyword or embedding?** I use both. Names need exact words, and open queries need meaning.
3. **Clicks up, retention down:** I do not launch. The model probably learned to prefer flashy apps, so I would check the weights and the later outputs.
4. **First impression of a new app:** Its text makes it findable, the category average stands in for missing counters, and the trial slot collects evidence.
5. **Testing on old logs:** I correct for what the old ranker showed, keep some randomness in the logs, and confirm with an experiment.
6. **Offline gain, no online gain:** I check five things in this order. They are feature differences, extra latency and fallbacks, labels that favor the old order, gains below the visible page, and a test that is too small.
7. **Brand or open?** Behavior decides for common queries, and a classifier decides for rare ones. When in doubt, the exact match stays first and the rest is treated as open.
8. **Personal without sending history:** The phone reorders the top 100 by itself.
9. **50,000 fake installs:** Fraud checks remove most of them before they reach features or labels. Smoothing and the later-use signal weaken the rest. The app's fraud score rises, and a person reviews it.
10. **Ranking is down:** The user gets cached results, then the tree order, then the keyword order. Hidden apps stay hidden in each case.
11. **Japanese or Arabic:** Japanese has no spaces, so it needs its own word splitter and a match on reading as well as writing. Arabic needs normal forms for letters and word endings. One multilingual network serves both, and I check its quality per language.

**What a strong answer shows at each level:**

The report names no level, so these bars are this bank's own judgment.

- **ICT3:** The candidate separates finding from ranking, uses keyword and embedding search, names sensible features, and proposes NDCG and an A/B test.
- **ICT4:** The candidate has a latency budget and arithmetic for two ranking steps, and trains on installs and later use. Position bias and new apps are handled, and personal signals are off for brand queries.
- **ICT5:** The candidate shows that the index fits on one server and that computing is the real cost. The candidate moves personal ranking to the phone and explains why that also helps the cache. Testing on biased logs, attacks by developers and fairness to small developers come up without a prompt.

**Mistakes to avoid:**

- Do not choose between keyword and embedding search.
- Do not train on taps alone.
- Do not treat unseen apps as negatives.
- Do not personalize "instagram".
- Do not let a good offline number replace an experiment.
