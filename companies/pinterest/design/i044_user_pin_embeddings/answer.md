# i044 answer: Embeddings for users and Pins

**Main idea:** Train two networks that meet in one vector space. The Pin tower reads the content and the engagement record of a Pin. The user tower reads the user's recent actions and the request context. A dot product scores the pair, so Pin vectors can be computed ahead of time and searched with an approximate nearest neighbor (ANN) index. Most of the difficulty is in the negatives, the time cutoffs, cold start and version control.

**Time plan for 45 minutes:** Spend 5 minutes on questions, 4 on scale, 8 on data and labels, 10 on the model and loss, 4 on cold start, 7 on serving, 5 on evaluation and 2 on monitoring. The reported prompt is one sentence long, so you must bring this structure yourself.

**Clarify:** Ask these questions first, and state a default for each one.

| Question | Default | Why it matters |
|---|---|---|
| Which consumer comes first? | Home feed retrieval | Retrieval needs a separable score, while features do not. |
| What outcome do we want? | Saves, long clicks and conversions over the coming days | A click-only goal rewards misleading images. |
| Are ads included? | They share the space, with their own index | Conversions are too rare to train a space alone. |
| How big is the collection? | 300 million organic Pins and 10 million ads | This sets the index memory and the negative sampling. |
| How fresh must the user vector be? | 1 minute after a strong action | This decides between daily batch and online encoding. |
| How long is the history? | The last 100 meaningful events | A far longer history needs the design in i046. |
| Do image and text encoders exist? | Yes | Without them, new Pins have no good input. |

**Framing:** The task is next-action retrieval. Given user `u` with history up to time `t` and context `c`, predict which Pin the user will act on after `t`. The score is `s(u, c, p) = f(u, c) · g(p)`. This form is a limit that we accept on purpose. The model cannot cross user and Pin features before the last step, but it can search 300 million Pins in milliseconds. A later ranking model adds the crossed features.

**Scale:** All inputs are assumptions from `question.md`.

| Quantity | Arithmetic | Result |
|---|---|---|
| Impressions per day | 200M users x 100 | 20 billion |
| Event rate | 20B / 86,400 s, then x 2.5 | 231,000/s average, 579,000/s peak |
| Log size | 20B x 100 bytes | 2 TB/day, or 180 TB for 90 days |
| Positives | 20B x 3% | 600 million/day, or 18 billion in 30 days |
| Feed requests | 200M x 10 / 86,400 s, then x 3 | 23,000/s average, 69,000/s peak |
| Organic index | 300M x (256 B vector + 256 B graph links) x 1.3 overhead | about 200 GB, or 8 shards of 25 GB |
| Ads index | 10M x 512 B | about 5 GB, which fits on one machine |
| All Pin vectors | 5B x 256 dims x 2 B | 2.56 TB per copy |
| Recent sequences | 600M x 100 events x 16 B | 0.96 TB per copy |

The graph links assume 64 neighbors of 4 bytes each per Pin.

**Search capacity:** Every query goes to all 8 shards, so the peak is 69,000 x 8 = 556,000 shard searches per second. Assume one core handles 1,000 searches per second. That needs 556 cores, or about 1,100 at 50 percent load. With 32-core machines this is about 35 machines, so I plan 5 replicas of the 8 shards, or 40 machines. Three query vectors per user would triple this cost. I would measure the per-core rate before trusting the plan.

**User encoder cost:** A 4-layer Transformer with width 256 over 128 tokens needs about 0.9 billion operations per request. At the peak this is about 60 trillion operations per second. If one GPU delivers 2 trillion useful operations per second, we need about 30 GPUs at full load and 60 at half load. This is affordable, so online encoding is a real option.

**Training cost:** We do not need all 18 billion positives. We cap each user's rows and sample down to 3 billion. With batches of 8,192, one pass is 366,000 steps. At 100,000 rows per second, one pass takes 8.3 hours.

**API:** The consumers need three calls. Every response names the model version, for a reason explained in deep dive 7.

```
POST /v1/candidates
  {user_id, surface, context, index: "organic" | "ads", k, filters}
  -> {space_version, candidates: [{pin_id, score, source}], degraded: false}

POST /v1/user_embedding
  {user_id, surface, context, space_version}
  -> {vector[256], space_version, computed_at, history_as_of}

POST /v1/pin_embeddings:batchGet
  {pin_ids[], space_version}
  -> {vectors, computed_at, missing[]}
```

The call for candidates is the common one. The `missing` list lets a consumer tell an absent vector from a zero vector.

**Data model:**

| Store | Key | Contents | Kind of store |
|---|---|---|---|
| Event log | date, hour | event_id, user, Pin or query, action, surface, position, dwell, time, request_id, policy version | Columnar files, append only |
| Served features | request_id | history snapshot and context that the model used | Columnar files |
| User sequence | user_id | last 100 events as (Pin, action, surface, dwell bucket, time) | In-memory key-value store |
| Pin content | pin_id | image vector, text vector, category, language, creator, price | Key-value store |
| Pin statistics | pin_id | smoothed save and click rates, age, impression count | Key-value store, updated by a stream |
| Pin vectors | space_version, pin_id | vector, computed_at, input versions | Key-value store |
| ANN index | space_version, shard | graph, vectors, filter fields | Memory on search machines |
| Consent and deletion | user_id | opt-outs, deleted events, deletion time | Durable database |

**Architecture:** The upper half trains and publishes Pin vectors. The lower half answers a request.

```
 events --> log stream --> event log ----> example builder --> trainer
               |                           (history cut at t)     |
               |                                                  v
               |                                        eval gate + registry
               |                                          |              |
               |    new or edited Pin --> content     Pin tower      user tower
               |                          encoders -->  jobs         (same version)
               |                                          |              |
               |                                 Pin vectors + ANN       |
               v                                 (full build + delta)    |
        user sequence store                               ^              |
               |                                          |              |
 request --> gateway --> fetch sequence --> user encoder -+--------------+
                                                 |
                                                 v
                              ANN search (organic, ads) --> filters, merge
                                                 |
                                                 v
                              early ranking --> full ranking --> page
                                                 |
                                                 +--> impressions return to events
```

**One request, step by step:** This is the path for user u1 on day 11.

1. The gateway reads the last 100 events in about 5 ms. They include the save of p10 and the purchase of p31.
2. It reads the 8-bit content vectors of those Pins from a cache near the encoder. These are the frozen inputs from deep dive 5, reduced to 256 dimensions, and not the output of the Pin tower. This is 100 x 256 B = 25.6 KB per request, or 1.8 GB/s at the peak.
3. The encoder adds the surface and time of day, and returns a user vector in about 15 ms.
4. The ANN search runs on all shards and returns the best 1,000 Pins in about 15 ms.
5. Filters remove hidden, blocked, already saved and policy-restricted Pins. The purchased table p31 also leaves, while related balcony items stay.
6. The merged list goes to early ranking. The typical total is about 40 ms, which leaves 20 ms for slow calls.

**Deep dives:** The interviewer will probably choose two or three.

### 1. Signals and labels

| Group | Events | Use |
|---|---|---|
| Strong positive | Purchase or conversion, save | Positive target with weight 5 or 3 |
| Medium positive | Long click, long dwell | Positive target with weight 2 or 1 |
| Weak | Short click, short dwell, search text | Input to the history only |
| Exposure | Impression with no action | Small share of the negatives, with care |
| Strong negative | Hide, report, quick return from the site | Explicit negative, and an input to the history |

The weights are starting guesses. I would set them by an online test, because offline metrics change their own meaning when the weights change.

**Dwell needs a scale:** Ten seconds is long for a photo and short for a video. We mark a dwell as long when it passes the 70th percentile for that Pin type.

**Heavy users:** One very active user can produce thousands of positives. We cap the rows per user per week, so that the model does not fit a small group of people.

**Late labels:** A purchase may arrive days after the click. We create the click row now, and add the purchase row when it arrives. The purchase row still uses the history as it was at the time of the ad click.

### 2. Building one training row without leakage

Each row is `(history before t, context at t, target Pin, action, weight)`. Take the save of p10 by u1 on day 1 at 09:01. The history may hold the search at 09:00. It must not hold the save itself or anything after it.

Three rules prevent leakage:

1. **Use what serving saw:** We log the history that the live system used and train on that copy. If we rebuild it later, we subtract the usual pipeline delay from `t`. Otherwise training sees events that serving would still be waiting for.
2. **Cut the Pin statistics too:** A save rate computed today includes the label. We use the rate as it was before `t`.
3. **Split by time:** We train on 30 days, validate on the next day, and test on the following 7 days. A random split would let the model learn from the user's future.

**Next action or later actions:** Predicting only the very next event teaches the model about the current session. I sample positives from the coming 7 days as well. A positive must still fall inside the 30 training days, or it would leak into the validation period. This gives a steadier vector, which matters when the vector is cached or reused as a feature.

### 3. Negatives

A retrieval model must separate good Pins from all other Pins. Its negatives should therefore look like the whole collection.

- **In-batch negatives:** Each row uses the positive Pins of the other rows as negatives. They are free, because their vectors are already computed. Popular Pins appear too often, so they are punished too much.
- **Uniform random negatives:** We add 8,192 Pins drawn evenly from the index. They cover rare Pins that never appear as positives.
- **Hard negatives:** We add a few Pins that rank around position 200 to 1,000 for the user. The very top is avoided, because many of those Pins are good ones that the user has not seen.
- **Skipped impressions:** They were already chosen by the old system, so they are similar to the positives. They also depend on position, since the user may never have looked. I use them for the ranker, and only as a small share here.

**Why skipped impressions alone fail:** The model would never see a clearly wrong Pin. At serving time it must reject hundreds of millions of them, and it would have no training for that.

### 4. The loss

I use a softmax over the batch and the random Pins. The correction term removes the sampling bias. It is the log of the expected number of times that a Pin appears among the candidates.

```python
# U: user vectors [B, d], P: positive Pin vectors [B, d], N: random Pins [M, d]
# All vectors have unit length. q_pos is the share of each Pin among positives.
C = concat(P, N)                                  # [B + M, d]
logits = (U @ C.T) / tau                          # [B, B + M]

expected = B * q_pos[ids_of(C)] + M / num_index_pins
logits = logits - log(expected)                   # sampling correction

# The same Pin may be a positive in another row, so hide the duplicates.
dup = (ids_of(C)[None, :] == pos_ids[:, None])
dup[arange(B), arange(B)] = False                 # keep the true positive
logits = where(dup, -inf, logits)

loss = weighted_mean(cross_entropy(logits, arange(B)), weight)
```

**What the correction does:** Compare a popular Pin with a share of 1 in 1,000 and a rare Pin with 1 in 1,000,000. If uniform draws are ignored, their corrections differ by ln(1,000) = 6.9. With a temperature of 0.05, this equals a cosine gap of 0.35. Without the correction, the model pushes popular Pins down by that amount. With it, the score follows the chance that the user acts on the Pin, popularity included.

A partial correction is also legal. Multiplying the term by 0.7, for example, gives rare Pins some extra help. I would choose that number by online results and coverage.

**The correction is only for training:** Serving uses the plain dot product.

**Explicit negatives:** A hide or a report enters as a separate binary loss on that pair, with a small weight. The softmax alone would never see it.

**Several actions:** Saves and purchases mean different things. I give the user tower an input token that names the desired action. The Pin vector stays the same for all actions, so one index serves them all. An ads query uses the conversion token, and a home feed query uses the save token.

### 5. The two towers

**Baselines come first:** Each one shows whether the next step is worth its cost.

1. Rank by popular Pins per country and language.
2. Average the content vectors of the user's history, with no training. The weight of an event is its action strength times `2^(-age / half-life)`. With a half-life of 7 days, a save of strength 3 from 14 days ago weighs 0.75. A long dwell of strength 1 from today weighs 1.0.
3. Train two towers with this same weighted average as the user input.
4. Replace the average with a Transformer. This is the main model.

**Pin tower inputs:**

- The image vector and the text vector from the existing encoders.
- A learned vector for the Pin ID. We hash 5 billion IDs into 100 million rows with two hash functions. A table with 64 dimensions of 4 bytes needs 25.6 GB.
- Category, language, creator, price range and age.
- Smoothed engagement rates.
- The average content vector of boards that hold the Pin. People group Pins by meaning, so boards say things that the image does not.

A small network of three layers combines these inputs and returns 256 numbers of unit length.

**User tower inputs:** Each event becomes one token. The token is the sum of the Pin's content and ID vectors, the action type, the surface, the dwell bucket and the time gap. Searches enter as text vectors. Extra tokens carry the country, language, device, time of day, chosen interests and desired action. A Transformer with 4 layers and width 256 reads up to 128 tokens, and the output at a summary token becomes the user vector.

**Why the action type is an input:** A hide of a car and a save of a car are opposite facts about the same Pin. Without the action type, both would pull the user toward cars. This is a common mistake with simple averages.

**Pin vectors inside the history:** The history tokens use content vectors from the frozen encoders plus the shared ID vector. They do not use the output of the current Pin tower. This avoids a loop in which each new model depends on the vectors of the previous one.

**One vector or several:** A single vector for weddings and motorcycles can land between the two, where neither is found. A good fix is to let the model output 3 vectors and train each row only on the best-matching one. We search with each and merge. This triples the search cost, so I would ship one vector first and measure recall for users with several interests.

**Known published work:** Pinterest has published related systems, including PinSage for Pins on a graph, PinnerSage for several vectors per user, PinnerFormer for user sequences, and TransAct for real-time actions in ranking. I name these from memory, so check the papers before quoting a detail. In the interview, say "this resembles" and then explain the reason for your own choice.

### 6. Cold start

| Case | What is missing | Answer |
|---|---|---|
| New Pin | ID vector and engagement | The Pin tower uses content, creator and category. During training we hide the ID and the engagement inputs in 30% of rows, so the model learns to work without them. |
| Rare Pin | Reliable ID vector | We scale the ID vector by `n / (n + 50)`, where `n` is the number of engagements. With 5 engagements the scale is 0.09, and with 500 it is 0.91. |
| New user | History | The tower uses interests chosen at sign-up, country, language, device, the referring page and session actions. Popular and varied Pins fill the rest of the page. |
| Returning user | Recent events | The age of the last event is an input, so the model can trust old events less. |

**Exploration:** A good content vector does not guarantee any exposure. We keep about 2 percent of the feed for new Pins that match the user but have few impressions. That is 400 million impressions per day. With 10 million new Pins per day, each could get 40 impressions on average. We record the chance of showing each Pin, so later training can correct for it.

**A new user after three actions:** The online encoder reads events within a minute, so the vector changes during the first session. This is the strongest reason for encoding online.

### 7. Serving and versions

**User side:** We choose between three designs.

| Design | Freshness | Cost | Use |
|---|---|---|---|
| Daily batch | Up to 1 day | Low | Features for offline models, and the fallback |
| Recompute after each strong action | About 1 minute | About 7,000/s on average | Email, notifications and other surfaces with no context |
| Encode at request time | Seconds, with context | 69,000/s at the peak | Home feed and ads |

I choose request-time encoding for the feed. If it times out, we use the last cached vector. If that is absent too, we use popular Pins for the country.

**Pin side:** A new or edited Pin goes through the content encoders and the Pin tower within minutes. It enters a small delta index that we search together with the main index. A full index build runs every day and absorbs the delta. Removed Pins go into a block list at once, because removal from a graph index is slow.

**The version rule:** User and Pin vectors are only comparable when the same training run made them. A new run may rotate the whole space, even when its quality is the same. A new user tower with old Pin vectors therefore returns nonsense, and no error appears.

A release follows these steps:

1. Recompute the 300 million indexed Pins under a new `space_version`. With 8 GPUs at 2,000 Pins per second each, this takes 5.2 hours.
2. Build the new index beside the old one. This doubles the index memory for a while.
3. Move traffic by user from 1 percent upward. One request uses one version from start to end.
4. Keep the old index for a week, so that rollback is only a routing change.

**Consumers that use the vectors as features:** A ranking model trained on version 5 breaks when it receives version 6. We publish both versions for a fixed period, such as 60 days, and each consumer retrains in that time. We can also add a loss that keeps the new Pin vectors close to the old ones. This makes changes smoother and costs some quality.

**Early ranking:** The search shards already hold the vectors, so they return the scores with the IDs. If the ranker fetched 2,000 vectors per request itself, the traffic would be 2,000 x 256 B x 69,000 = 36 GB/s. Returning the scores avoids that.

**Ads:** An ad needs more than similarity.

- **Eligibility:** Targeting, budget and dates remove many ads. If 10 percent of ads pass and we want 500, we must search for about 5,000. When the pass rate is very low, we search the eligible list exactly, because it is short.
- **Value:** The auction needs a probability, and a cosine is not one. We fit a small calibration model that maps the score, the surface and the ad type to a click or conversion rate. Early ranking then orders by bid times calibrated rate, plus a quality term.
- **Privacy:** A user who opted out of ad personalization gets an ads query built only from the current request, such as the surface, the search text, the country and the language. The user's history and stored vector do not enter that query. We do not use sensitive traits as inputs.

### 8. Offline evaluation

**Main metric:** Recall@K asks what share of the user's future positive Pins appears in the top K. For retrieval I use K = 1,000, because the next stage reads that many. NDCG@K also rewards a good order, so it fits early ranking.

**Worked case:** A user has 3 future saves. The model places them at ranks 2, 7 and 4,000, and K is 10.

- Recall@10 is 2/3 = 0.67.
- DCG is 1/log2(3) + 1/log2(8) = 0.631 + 0.333 = 0.964.
- The ideal DCG is 1 + 0.631 + 0.5 = 2.131, so NDCG@10 is 0.45.

**Two different recalls:** Model recall uses exact search and measures the vectors. ANN recall compares approximate results with exact results and measures the index. I report both, because a drop in live quality can come from either.

**Rank against the full index:** Ranking against 100 sampled Pins makes every model look strong, and it can even reverse the order of two models. We take 100,000 test users and compute exact scores on GPUs.

**Segments:** Report new, light and heavy users, new and rare Pins, countries, languages, and organic against ads. A model can win on average and lose for every new user.

**Other checks:** Coverage is the share of the index that appears in any top 1,000. Diversity is the number of categories in one user's list. AUC and log loss apply only when the vectors feed a prediction model, so I train that model with and without them.

**The bias in these numbers:** The logs hold positives only for Pins that the old system showed. A new model gets no credit for good Pins that nobody saw. The exploration traffic gives a smaller and fairer test set, and I report it beside the main one.

**Ablations:** Remove the ID vector, the action types, the board input and the sampling correction, one at a time. Keep an input only when it helps the segments that it was built for.

### 9. Online evaluation

**Design:** Split by user, and change only the retrieval source at first. The rankers stay the same in both groups.

| Kind | Metrics |
|---|---|
| Primary for the feed | Share of daily users who save or long-click |
| Primary for ads | Conversions and advertiser value at equal spend |
| Long term | Days active in 28 days, and saves that are visited again |
| Guardrails | Hides, reports, ad load, creator coverage, p99 latency, serving cost |

Click rate and revenue are secondary. Both can rise for a short time while the user experience gets worse.

**Sample size:** Assume 10 percent of daily users save. We want to detect a relative change of 0.5 percent, which is 0.0005 in absolute terms. The usual rule gives 16 x 0.1 x 0.9 / 0.0005^2 = 5.8 million users per group. This is 2.9 percent of daily users per group.

**The test may understate the gain:** The ranker was trained on candidates from the old source, so it may score new candidates poorly. I check how many new candidates reach the page. If few do, I retrain the ranker on mixed data and test both changes together.

**Ads interference:** Both groups spend the same advertiser budgets, so one group can take money from the other. For the final ads decision, I split each budget between the groups.

### 10. Feedback loops and safety

**Loop:** The model picks what users see, and then learns from it. Popular Pins gain more data, and a user's interests become narrow. The defenses are the exploration traffic, the sampling correction, limits per category on the page, and a 1 percent group that stays on an older system for months.

**Safety:** Two points matter most on a platform with strong visual content.

- A user who lingers on self-harm or eating disorder content must not receive more of it. Dwell on such topics is never a positive label, and those Pins cannot enter the index for recommendations.
- Policy filters run twice, before the index build and again on the final list. A Pin that breaks the rules after the build then disappears within minutes.

**Deletion:** When a user deletes events, we remove them from the sequence store and recompute the vector. The event log and later training sets drop them on the next scheduled pass. We state that schedule openly, because a trained model cannot forget one event at once.

**Trade-offs:**

| Choice | Gain | Cost | When I would switch |
|---|---|---|---|
| Two towers over a joint model | Search over 300M Pins in about 15 ms | No crossed features | If a joint model can search the collection within the latency budget. Until then, the ranker uses crosses. |
| Transformer over average | Uses order, action type and time | About 60 GPUs | If recall gains are under 2 percent, keep the average. |
| Online over daily encoding | New interests count at once | A new critical service | For email, the daily vector is enough. |
| One vector over several | One search per request | Mixed interests blur | When recall is low for users with several interests. |
| Shared space over separate ads space | Ads learn from organic saves | Ads goals can be diluted | When ads have enough conversions to train alone. |
| ID vector over content only | Better for well-known Pins | 25.6 GB table, weak for new Pins | If the ablation shows no gain. |
| 256 dimensions over 64 | Higher recall | About 4 times the vector memory | If the index cost blocks growth. |

**Failure modes and monitoring:**

| Failure | How we see it | Response |
|---|---|---|
| User and Pin versions differ | Canary users with known results fail, and the mean top score falls | Reject the request path that mixes versions, and roll back |
| Event stream is late | Age of the newest event per user passes 5 minutes at p95 | Use cached vectors, mark the response as degraded, and alert |
| Content encoder fails for new Pins | Share of missing inputs passes 1 percent | Hold those Pins out of the index and retry |
| Vectors collapse to a small region | Average cosine between random Pins rises, and variance per dimension falls | Block the release and check the temperature and negatives |
| Index quality drops | ANN recall@1,000 on sampled queries falls under 95 percent | Search more nodes, then rebuild the index |
| One popular Pin floods results | Share of impressions held by the top 0.1 percent of Pins | Check the sampling correction and apply limits |
| Spam creators copy good images | Many new accounts with near-identical content vectors | Lower creator trust and remove duplicates |
| Search machine is lost | Shard timeouts | Another replica answers. Without one, return partial results from 7 of 8 shards. |

**Quality checks each day:** Compute recall on yesterday's engagements with the live version. Compare the distribution of vectors with last week. Follow a fixed set of 1,000 Pins and check that their neighbors still make sense. Split the online save, click and conversion rates by country, user age and Pin age.

**Release gate:** A new version ships only if exact recall improves, no main segment loses more than 1 percent, ANN recall passes 95 percent, and p99 latency stays under 60 ms.

**Follow-ups:**

1. **Skipped impressions as the only negatives:** They are all Pins that an earlier system already liked, and the user may not have seen them. The model would never learn to reject the rest of the collection. I use them mostly in the ranker.
2. **In-batch negatives:** Popular Pins appear as negatives too often, so their scores fall. I subtract the log of the expected count during training. I also hide duplicates of the positive Pin and add uniform negatives.
3. **Deploying only the new user tower:** Two training runs give two different spaces. The scores would be meaningless without any error message. Both sides must move together, so each vector carries a version.
4. **Offline gain and flat A/B test:** First check that new candidates reach the page, since an old ranker may reject them. Then check ANN recall, differences between logged and served histories, and leakage. The gain may also come from easy popular Pins that other sources already return, so I measure the unique useful candidates.
5. **Wedding and motorcycles:** One vector may fail there. I would output 3 vectors and train each row on the best match. The cost is 3 times the search load, so I first measure how many users need it.
6. **Bids in early ranking:** Calibrate the score into a click or conversion rate, and multiply by the bid. Check calibration for each ad type and for new ads, because an error there changes the auction.
7. **160,000 events:** Attention cost grows with the square of the length. Going from 100 to 160,000 events multiplies it by 2.56 million. I keep recent events in full, compress older ones into a few interest vectors computed offline, and let the encoder read those as extra tokens. The full design is in i046.
8. **Deleted history:** The sequence store and cached vectors change within minutes. The logs and training sets follow on a stated schedule. The same event must not return from a backup or a late batch job.
9. **First quarter:** Build the leakage-safe examples, the averaged user history with a trained Pin tower, one index and the version rule. Test that as a new source in the home feed. The Transformer comes next, because the pipeline decides whether any model works.
10. **Value of the ID vector:** Train with and without it, and compare recall by Pin engagement count. I expect a gain for well-known Pins and none for new ones. If new Pins lose, the ID is hidden too rarely in training.

**Answers to the example rows:**

- **Training rows:** The save of p10 and the click on p31 are positives. The purchase adds a stronger row for p31 with the history as it was at the click. The hide of p55 is an explicit negative. The skipped p77 is not a main negative.
- **Knowledge at each moment:** For the click on day 9, the model knows the search and the save. The skipped car is in the log, but it is not one of the meaningful events that the model reads. The model does not know the hide or the purchase, because both happen later.
- **Vector on day 11:** It should sit near balcony and small-space items, and away from weight loss ads. The bought table should be filtered by a rule, since the vector alone would pull it back.

**Common mistakes to avoid:**

- The candidate draws two towers and never says where the negatives come from.
- The candidate uses a random split, so the history contains the future.
- The candidate treats a hide as one more interaction in the history.
- The candidate gives new Pins a content vector but no traffic.
- The candidate forgets that a retrained model needs a new index.

**What a strong answer shows at each level:** The report was for E4. The other rows are this bank's own judgment.

| Level | What the interviewer should see |
|---|---|
| E4 | A clear two-tower design with sensible positives and negatives, a time split, a content path for new Pins, an ANN index, Recall@K, and an A/B test with guardrails. The candidate starts with a baseline and answers follow-ups without contradiction. |
| Senior | All of the above, plus the sampling correction with its reason, leakage through delays and statistics, the version rule, exact against approximate recall, and cost arithmetic that drives the choice of online encoding. |
| Staff | All of the above, plus a plan for many consumer teams, the effect of old rankers on the test, budget interference in ads, the feedback loop, and an ordered roadmap that says what not to build yet. |
