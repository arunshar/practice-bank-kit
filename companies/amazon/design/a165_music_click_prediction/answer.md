# a165 answer: Music recommendation and click-through-rate modeling

**Short version:** I define the impression and the click first. I start with a sparse logistic regression, and then compare it with a deep model that learns embeddings for listeners, songs and context. A song vector combines content, listening behavior and an ID, so a new song has a vector on its first day. Offline I judge ranking within each request and check calibration. Online I run a test randomized by listener. I treat a 2% CTR gain as a claim to check before I launch anything.

**Note on numbers:** Every number below is an assumption for practice, or arithmetic from those assumptions. The source gave none.

**Plan for a short phone screen (about 25 minutes):** Spend 3 minutes on definitions, 5 on the baseline and main model, 5 on song embeddings, 4 on sparse features, 4 on metrics and 4 on the 2% question. Bring up system details only when the interviewer asks.

**Clarify:**

| Question | Choice if the interviewer has no preference |
|---|---|
| Where do the songs appear? | They appear as a ranked list of cards on the home page. |
| What counts as an impression? | Half of the card is visible for at least one second. |
| What counts as a click? | The listener taps the card within 30 minutes. Autoplay does not count. |
| Is the score used only for order, or also as a probability? | It is used as both, because the final score multiplies it by other predictions. |
| What does the business want? | It wants satisfied listening over time. CTR is an early signal of that. |
| Which songs may be shown? | Only songs that are licensed in the listener's region and pass the listener's content settings. |

**Framing:** This is binary classification on impressions. The model estimates P(click | listener, song, context). It sits inside a larger pipeline that retrieves candidates, ranks them and then applies page rules.

**Why CTR alone is not enough:** A striking cover image can win a click and then lose the listener after five seconds. I therefore predict the click and also track whether the song played for at least 30 seconds.

**Scale:**

| Quantity | Arithmetic | Result |
|---|---|---|
| Home requests per day | 50M listeners x 4 | 200M |
| Average request rate | 200M / 86,400 s | about 2,300 per second |
| Peak request rate | 4 x average | about 9,300 per second |
| Songs scored at peak | 9,300 x 500 candidates | about 4.6M per second |
| Impressions per day | 200M x 10 cards seen | 2B |
| Clicks per day | 2B x 5% | 100M |
| Raw log per day | 2B x 1 KB | 2 TB |
| Training rows per day | 100M clicks + 10% of 1.9B non-clicks | 290M |
| Training rows in 28 days | 290M x 28 | about 8.1B |
| Full song ID table | 100M x 64 dimensions x 4 bytes | 25.6 GB |
| Full listener ID table | 200M x 64 x 4 bytes | 51.2 GB |

**Main lesson from the numbers:** The network layers are small, and the ID tables hold nearly all the memory. With Adam, training keeps two more values per weight, so the song table alone needs about 77 GB. This is why rare IDs need special care.

**Ranker fleet:** Suppose that a load test shows 200,000 scores per second on one GPU host. The peak then needs 4.6M / 200,000 = 23 hosts. I would run about 46, so the service survives the loss of a zone. The per-host rate must be measured.

**Labels:**

- **Positive:** An impression with a tap inside the 30-minute window is a positive.
- **Negative:** A visible card with no tap inside the window is a negative. A card that never became visible is dropped, because the listener never judged it.
- **Waiting for the label:** A row is final only after 30 minutes. Training earlier would mark late clicks as negatives.
- **Cleaning:** I remove bots, duplicate events and accidental taps that are cancelled at once.
- **Second label:** A clicked song that plays for at least 30 seconds is a good listen.
- **Downsampling:** I keep all clicks and 10% of non-clicks, which changes the base rate. If the model outputs q and the keep rate is w, the corrected value is p = q / (q + (1 - q) / w).
- **Check of that formula:** A true rate of 5% has sampled odds of 0.05 / (0.95 x 0.1) = 0.526, so q is 0.345. The formula gives 0.345 / (0.345 + 6.55) = 0.05, which is correct.

**Features:**

| Group | Examples | Encoding |
|---|---|---|
| Listener | ID, region, plan type, favorite genres, activity in the last 7 days | embeddings, buckets, log counts |
| Listener history | last 50 songs with play time and skip flags | song vectors pooled by attention |
| Song | ID, artist, album, genre, language, tempo, audio vector, age, smoothed CTR | embeddings and scaled numbers |
| Context | hour, weekday, device, network, previous song | small embeddings |
| Cross | listener plays of this artist, similarity between listener and song vectors | log counts and dot products |
| Exposure | card position, surface, how the candidate was found | used in training to model bias |

**Smoothed song CTR:** A song with 1 click in 2 impressions should not get a 50% rate. I use (clicks + a) / (impressions + a + b), with a = 5 and b = 95. The song then gets 6 / 102 = 5.9%, which is close to the 5% base rate.

**Song embeddings:**

1. **Content vector:** An audio encoder reads the sound. A text encoder reads the title, tags and lyrics when the license allows it. Artist, genre and language are small embeddings. This vector exists before the first play.
2. **Behavior vector:** I treat a listening session as a sentence and a song as a word. A skip-gram model, or a two-tower model with a contrastive loss, places songs that are played together near each other. Popular songs appear too often as negatives, so I correct for sampling frequency.
3. **ID vector:** The ranker learns this vector directly from clicks. It captures appeal that content cannot explain, but it needs data.
4. **Combination:** I project the content and behavior vectors to 64 dimensions and combine them with the ID vector.

```text
g(n) = n / (n + k)            n = impressions of the song, k = 100 (tuned)
song = project(content) + g(n) * (id_vector + project(behavior))
```

**Cold start for a song:** A new song has n = 0, so g is 0 and only the content vector is used. At 100 impressions g is 0.5, and at 900 it is 0.9. During training I drop the ID and behavior vectors at random on some rows, so the content path learns to work alone. A small exploration budget gives new songs their first impressions.

**Cold start for a listener:** I use region, device, time and any artists chosen at sign-up. The vector moves toward the listener's own history after a few plays, because history features do not need a trained listener ID.

**Duplicates:** One recording can appear on a single, an album and a compilation. I map all copies to one recording ID, so their signals add up.

**How I check the vectors:** I look at nearest neighbors for known songs. I measure whether they recover held-out songs that were played in the same session. The final test is an ablation in the ranker.

**Extremely sparse features:**

- **Never build the one-hot vector:** I store only the active indexes. Multiplying a one-hot vector by a weight matrix is the same as reading one row, so an embedding lookup does the same work cheaply.
- **Rare values:** I require a minimum count, such as 20 impressions in the training window, before a value gets its own row. Rarer values share a bucket. A rare song also falls back to its artist, genre and content.
- **Hashing:** A hash gives a fixed table size and accepts values never seen before. Its cost is that unrelated values can share a row.
- **Two hashes for the tail:** Suppose that 80M rare songs go into tables of 8M rows. One hash puts about 10 songs on each row. With two independent hashes, I add one row from each table. The expected number of other songs that match on both is 80M / (8M x 8M), which is about 0.000001. Two such tables take 8M x 2 x 64 x 4 bytes = 4.1 GB, and a full table for these songs would take 20.5 GB.
- **Limit of two hashes:** The sums are still not fully independent, because songs share parts of their vectors. I check the loss on tail songs before I accept it.
- **Regularization:** I use L2 only on rows active in the batch, plus early stopping. The linear baseline uses FTRL with L1, which sets useless weights to exactly zero.
- **Optimizer:** Adagrad or lazy Adam gives rare rows larger steps and does not touch inactive rows.
- **Missing values:** "Unknown" is its own category, and a numeric feature gets a flag for missing. A zero would wrongly mean a real count of zero.
- **Usefulness:** Some sparse features add nothing. I remove a feature group, retrain, and keep the group only if the loss gets worse by more than the seed noise.

**The model and its baseline:**

- **Simplest baseline:** I rank by smoothed song CTR within region. Any model must beat this rule.
- **Learned baseline:** I train a logistic regression on sparse features with a few manual crosses, such as listener region with genre. It trains fast, gives good probabilities and exposes data bugs early.
- **Main model:** I use a deep and cross network. It has embeddings for each field, attention over listening history, cross layers for feature interactions and a small feed-forward network. The loss is binary cross-entropy.
- **Extra output:** A second head predicts a good listen given a click. I train the product P(click) x P(good listen | click) over all impressions. Training that head only on clicked rows would create selection bias.

**Comparison with other algorithms:**

| Model | Strength | Weakness | When I choose it |
|---|---|---|---|
| Logistic regression | It is fast, clear and usually well calibrated. | It needs manual crosses. | It is the first baseline or a fallback. |
| Boosted trees | They are strong on dense counts and need little tuning. | They handle very large ID sets poorly and do not learn vectors. | The features are mostly dense and data is limited. |
| Factorization machine | It learns pairwise interactions, even for rare pairs. | It covers only second-order interactions. | I need a small step up from the linear model. |
| Two-tower model | Song vectors can be indexed, so search is fast. | The two sides meet only in a dot product. | I retrieve candidates from the full catalog. |
| Deep and cross network | It learns interactions and uses IDs, content and history. | It costs more, and it needs more care with calibration. | It is my main ranker. |
| Full sequence transformer | It models the order of listening well. | It has the highest latency and training cost. | History order proves its value in an ablation. |

**Rule for choosing:** I move to a more complex model only if it beats the simpler one on the same time split, with a confidence interval that excludes zero and a latency that fits.

**API:**

```text
POST /v1/recommendations
  request:  { listener_id, surface, device, limit, request_id }
  response: { request_id, model_version, items: [ { song_id, position, reason } ], next_cursor }

POST /v1/events            (batched, safe to retry because event_id is unique)
  { event_id, request_id, song_id, type: impression | click | play_time | skip | dislike,
    position, client_time, play_ms }

internal Rank(listener_features, song_ids[], context) -> [ { song_id, p_click, p_good_listen } ]
```

**Identity:** The service takes the listener from the login token and rejects a listener_id that does not match it.

**Data model:**

| Store | Key | Main fields |
|---|---|---|
| Song catalog | song_id | recording_id, artist, genre, language, regions, explicit flag, release time |
| Song vectors | song_id, vector_version | content, behavior, ID row or hash rows |
| Online features | listener_id or song_id | feature values, event time, feature version |
| Served-request log | request_id | candidates, scores, positions, model version, features used |
| Event log | event_id | request_id, song_id, type, times |
| Training rows | request_id, song_id | logged features, label, position, sampling weight |

**Key choice:** I log the feature values at the moment of serving. Training reads the same values, which removes most mismatch between training and serving.

**Architecture:**

```text
 Listener app
     |  request                                   events
     v                                              |
 +---------+   +----------------+                   v
 | Gateway |-->| Recommendation |            +--------------+
 +---------+   | service        |            | Event stream |
               +-------+--------+            +------+-------+
                       |                            |
     +-----------------+---------------+            +--> online features
     v                 v               v            |
 Candidates         Feature         Ranker          v
 two-tower index    store           (GPU batch) +-------------------+
 favorites, new        ^               ^        | Join with served   |
 songs, popular        |               |        | log after 30 min   |
     |                 |               |        +---------+---------+
     +--> filter --> 500 songs --> scores               |
                                     |                  v
                          Page rules (diversity,   Training rows
                          explicit content,             |
                          exploration)                  v
                                     |          Train -> offline gates
                                     v          -> model registry -> canary
                               10 or more songs
```

**One request:** The service reads listener features, collects about 500 candidates, filters them, scores them in one batch and applies the page rules. It logs what it served without blocking the reply.

**Final order:** I use score = P(click) x (0.3 + 0.7 x P(good listen | click)) as a starting point. The weights are product choices, and I tune them with online tests.

**Serving:**

| Step | p99 budget |
|---|---|
| Gateway and login check | 10 ms |
| Listener features | 15 ms |
| Candidate search, in parallel | 25 ms |
| Song features, mostly from local memory | 15 ms |
| Ranking 500 songs in one batch | 40 ms |
| Page rules | 10 ms |
| Reserve | 35 ms |
| Total | 150 ms |

The p99 values of separate steps do not strictly add up, so this table is a planning limit. A full load test decides.

**Training schedule:** A daily job continues from the last model, and a weekly job trains from scratch to remove drift. At an assumed 100,000 rows per second on one GPU, one day of rows takes 290M / 100,000 = 2,900 seconds, or about 48 minutes. Song vectors for new releases are computed as soon as the audio arrives.

**Version safety:** The ranker and the song vectors ship as one bundle. Mixing a new model with old vectors gives wrong scores and raises no error.

**Offline metrics:**

- **Main offline metric:** I use AUC within each request, averaged over requests with at least one click and one non-click. The product orders songs for one listener at one time, so this matches the task. A global AUC can rise just by learning that some listeners click more often.
- **Probability quality:** I use log loss divided by the entropy of the base rate, called normalized entropy. At a 5% CTR that entropy is 0.199 nats. A log loss of 0.170 gives 0.856, and any value below 1 beats a constant prediction.
- **Calibration:** I compare mean predicted CTR with observed CTR, overall and in ten score bins. I repeat this for new songs, new listeners and each region.
- **Secondary metrics:** I report NDCG at 10, recall at 500 for retrieval, catalog coverage and artist diversity.
- **Accuracy is a poor choice:** A model that always predicts "no click" is 95% accurate here.
- **Split by time:** I train on 28 days, leave a one-day gap, validate on the next day and test on the three days after that. A random split would let the model learn from the future.

**Leakage checks:**

1. **Time check:** For every training row, each feature's event time must be earlier than the impression time. The job fails if one row breaks this rule.
2. **Label inside a feature:** Song CTR must not count the current click. I compute it from earlier data only, and I look closely at any single feature with a surprisingly high AUC.
3. **Preprocessing:** Vocabularies, scales and count thresholds come from the training days only.
4. **Availability:** I replay a sample of live requests and confirm that every feature existed at serving time. Play time is a good example of a value that arrives too late.

**Online metrics:**

- **Primary:** CTR per visible impression, compared between listeners in the two arms.
- **Quality check:** I count good listens per listener, so a rise in empty clicks cannot pass as success.
- **Guardrails:** I watch skip rate, dislikes, total listening time, seven-day return rate, p99 latency, error rate and the share of impressions given to new songs.
- **Unit:** I randomize by listener. Randomizing by request would show one person both models and mix their effects.

**Deep dives:**

### 1. Position and exposure bias

A song at the top gets more clicks because it is seen first. The model can learn position and mistake it for taste. I log the position and feed it to a small separate part of the model during training. At serving time I set the position to one fixed value for all candidates. A small share of traffic swaps neighboring cards at random, and those swaps let me estimate the position effect. I can also use that estimate to weight training rows, with a cap so that a few rows do not dominate.

### 2. Feedback loops

The model trains on songs that an earlier model chose to show. Unseen songs then stay unseen. I reserve about 2% of impressions for exploration and log the chance that each explored song was shown. Those logs support a fairer offline comparison. Thompson sampling is a good next step after simple random exploration works.

### 3. Sample size for a 2% gain

I use the rule n = 16 x p x (1 - p) / d^2 per arm, which gives about 80% power at the 5% level.

| Reading | New CTR | d | Independent impressions per arm |
|---|---|---|---|
| 2% relative | 5.1% | 0.001 | 16 x 0.0475 / 0.000001 = 760,000 |
| 2 percentage points | 7.0% | 0.02 | 16 x 0.0475 / 0.0004 = 1,900 |

The rule uses the variance at the 5% baseline. That is accurate for the small change. For the change to 7%, the average variance of the two arms gives about 2,250.

Impressions from one listener are related, so 760,000 is too few. In a 14-day test one listener sees about 40 x 14 = 560 cards. With an assumed correlation of 0.02, the inflation is 1 + 559 x 0.02 = 12.2. The test then needs about 9.3M impressions, or about 16,500 listeners per arm. Small segments and rare guardrails need many more listeners, so I would run a larger test.

### 4. Reading the interval

With 9.3M impressions per arm and that inflation, the standard error of the difference is about 0.035 percentage points. An observed gain of 0.10 points has a 95% interval of about 0.03 to 0.17 points. As a relative gain, that is roughly 0.6% to 3.4%. I would report this range, because "2%" alone hides it. CTR is a ratio of two totals, so I compute its error with the delta method or a bootstrap over listeners.

**Trade-offs:**

| Choice | Gain | Cost |
|---|---|---|
| Deep ranker over linear model | It learns interactions and uses history. | It is harder to debug and costs more to serve. |
| Shared hash rows for rare songs | Memory drops from 20.5 GB to 4.1 GB for the tail. | Some tail songs share parts of a vector. |
| Content plus ID vectors | New songs work on day one. | The audio pipeline is one more system to run. |
| Downsampling non-clicks | Training data shrinks by almost 7 times. | Scores need the correction formula. |
| Exploration at 2% | New songs get data and logs are less biased. | Some impressions are worse for the listener. |
| Daily training over streaming training | It is simpler and easier to roll back. | The model reacts to a new hit within a day, though live counts react sooner. |

**Failure modes and monitoring:**

| Failure | How I notice | What the system does |
|---|---|---|
| Ranker is slow or down | p99 and timeout rate | It ranks with the linear model, then with a cached popular list. |
| Feature store is stale | age of the newest value | It uses the "missing" value, which the model saw in training. |
| Training and serving differ | replayed scores do not match logged scores | It blocks promotion of the new model. |
| Click events are lost | click-to-impression ratio by app version | It stops training on that window. |
| Calibration drifts | predicted over observed CTR leaves 0.95 to 1.05 | It refits the calibration step and alerts the owner. |
| Wrong vector version | version check at load time | It refuses to start and keeps the old bundle. |
| Bots inflate a song | unusual click rate from few accounts | It drops the events and freezes the song's counts. |
| Popular songs take over | falling coverage and artist diversity | It enforces the page rules and the exploration share. |

**Safety and fairness:**

- **Hard filters:** Explicit content, child accounts, blocked artists and region rights are filters outside the model. A high score can never override them.
- **Sensitive guesses:** Music can hint at religion, health or mood. I do not build features that name such traits.
- **Privacy:** I keep raw events for a fixed time and honor deletion requests. A deleted listener's row is removed, and the next full training run excludes that data.
- **Artists:** I report exposure for new and small artists, because CTR training tends to favor songs that are already popular.

**Follow-ups:**

**1. CTR improves by 2%. What is your next step?**

I do not launch yet. I work through these steps in order:

1. **Define the number:** I ask for the baseline, the denominator and whether the gain is relative. At a 5% baseline, a relative gain gives 5.1%, while a gain in points gives 7.0%.
2. **Judge how likely it is:** Seven percent would be a 40% relative rise. A gain that large often comes from a logging error, so I check impressions first. CTR also rises if the new arm simply logs fewer impressions.
3. **Check the source:** An offline or before-and-after result is not proof. I need a randomized test.
4. **Check the test:** I confirm that the arm sizes match the plan, an A/A test looked normal, and the test ran for its planned length and full weeks. I do not stop on the first good day.
5. **Check the uncertainty:** I read the interval and compare its lower end with the smallest gain worth the cost.
6. **Check quality:** Good listens, skips, return rate and latency must not get worse.
7. **Check segments:** I look at a short list chosen before the test, such as new listeners, regions, devices and new songs. I correct for multiple comparisons.
8. **Decide:** I use the table below.

| Result | Decision |
|---|---|
| The interval is above zero and the guardrails hold | Start a staged rollout. |
| The interval includes zero | Extend only if the plan allowed it, or run a larger new test. |
| CTR rises and good listens fall | Hold the launch and raise the weight of the good-listen output. |
| One important segment is clearly harmed | Hold that segment on the old model and find the cause. |
| Arm sizes do not match the plan | Discard the result, fix the cause and rerun. |

**2. The result is a success. What do you do after that?**

1. **Roll out in stages:** I go to 5%, 25%, 50% and 100% of listeners, with at least a full day at each stage. Rollback triggers are written before the start, and the old model stays loaded.
2. **Keep a holdout:** About 1% of listeners stay on the old model for several weeks. This shows whether the gain was only novelty.
3. **Watch the loop:** The new model now creates its own training data, so I recheck calibration, coverage and diversity after the first retraining.
4. **Learn why it worked:** An ablation shows which part produced the gain. I remove the parts that did not help.
5. **Write it up:** I record the hypothesis, the interval, the harmed or unchanged groups and the cost. I update the baseline for the next test.
6. **Pick the next problem:** I look at the largest remaining error group, which may be new listeners or tail songs. I also ask whether CTR is still the right goal.

**3. How do you define the impression, the click, the horizon and the unit?** An impression needs half of the card visible for one second. A click is a tap within 30 minutes. Ranking is scored within a request, and online tests assign whole listeners.

**4. How does a new song get a vector?** The gate g is 0 at zero impressions, so the vector comes only from audio, text, artist and genre.

**5. How do you avoid one-hot vectors, and what do collisions cost?** I store active indexes and look up rows. A collision makes unrelated songs share a row, which blurs both. Two hashes make a full match very rare.

**6. How much memory do the tables use?** Full tables take 25.6 GB for songs and 51.2 GB for listeners. Training with Adam needs three times as much.

**7. How do you rule out information from the future?** I run the four leakage checks above. The strictest one fails the job if a feature is newer than its impression.

**8. How do you separate a better model from a better product?** AUC within a request, log loss and calibration judge the model. Only a randomized test on listeners judges the product.

**9. What do you check beyond CTR?** I check position bias, good listens, skips, return rate, latency and the exposure of new songs.

**10. Does an average gain mean that everyone gained?** It does not. A large gain for heavy listeners can hide a loss for new ones. I report the segments, and I say when a segment is too small to judge.

The last three questions are extra practice that I added.

**11. Offline AUC rises, but online CTR does not. Why?** The offline data came from the old model's choices, so it says little about songs that model never showed. Other causes are feature mismatch, added latency, stale features or a gain in requests where the order did not change. I replay logged requests first, because that test is quick.

**12. Why not use only the audio?** Two songs can sound alike and differ greatly in appeal. Behavior captures culture, artist and moment. Audio matters most when behavior is missing.

**13. How would you add listening time to the objective?** I would add an output for good listens, as above, and choose the weights with online tests. Raw minutes favor long songs, so I would use the share of the song played or a capped time.

**What a strong answer shows at each level:**

The report did not tag a level, so this table is my own guide.

| Level | Signals |
|---|---|
| L4 | The candidate defines the label, trains a linear baseline, explains embeddings and names AUC and log loss. |
| L5 | The candidate also handles cold start, hashing, time splits and calibration, and asks whether 2% is relative. The candidate designs a valid test by listener. |
| L6 | The candidate also questions CTR as the goal, handles position bias and feedback loops, and sizes memory and the experiment. The candidate gives clear launch and hold rules. |

**Common misses:** Many candidates name a deep model before they define a click. Others say "launch it" after hearing 2%. Some give a song an ID vector and forget that a new song has no history.

**Leadership Principles in this answer:** Good listens as a check on CTR show Customer Obsession. Questions about the 2% show Dive Deep. A simple baseline shows Frugality. Written launch rules show Deliver Results.
