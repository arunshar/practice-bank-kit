# q046: Recommend games to a user (answer)

**Short answer:** Use a funnel with three stages. Several retrievers, led by a two-tower model, find about 600 games out of 500,000. A multi-task ranker then predicts the chance of a start, the active minutes, the chance of a return and the chance of a bad outcome. A re-ranker builds rows with variety, safety rules and a small share of exploration. The server logs the features it used, and that log trains the next model.

All traffic numbers are the assumptions in `question.md`. Figures marked "assumed" need a load test before anyone relies on them.

**One-page outline to rehearse in 15 minutes:**

| Stage | Model | Training label | Loss | Offline metric |
|---|---|---|---|---|
| Retrieval | two towers, plus item-to-item, friends and popular lists | a qualified play of a game | sampled softmax with a popularity correction | recall@300 on later plays |
| Ranking | multi-task network with attention over play history | start, minutes, 7-day return, quick exit, negative feedback | binary cross-entropy, plus a log-normal loss for minutes | normalized entropy, AUC per user, minutes calibration |
| Re-ranking | greedy rules first, a list model later | none for the rules | none for the rules | NDCG@10 with capped minutes as gain, creator variety |
| Whole system | not applicable | active days per user | not applicable | A/B test with guardrails |

**Plan for 60 minutes:** Spend 5 minutes on scope and the objective, 5 on scale, and 8 on the full drawing with serving included. Spend 22 on labels, features, models and losses, 8 on cold start, 8 on evaluation, and 4 on monitoring. Draw every stage before going deep on any of them.

**Clarify:**

1. **Which screen is this?** I choose the home page.
2. **Is replaying a known game a success?** It is, but the "Continue" row already serves it. I train and measure discovery separately, or replays would fill every row.
3. **What does the business want?** I choose long-term retention. Active minutes and returns are the short-term proxies.
4. **How large is the eligible catalog?** I assume 500,000 games. This number decides the retrieval design.
5. **How fresh must the page be?** I choose seconds for the user's own actions and 1 minute for popularity.
6. **Which rules are hard limits?** Age rating, parental settings, region, device support, blocks and policy removals always apply.

**ML framing:** For user u, game g and context c, predict several outcomes of showing g to u. Combine them into one expected value, and then build a page from the values. Prediction is pointwise, because calibrated outputs can be combined and monitored. The page step handles the list.

**Scale:**

| Quantity | Arithmetic | Result |
|---|---|---|
| Requests a day | 100M x 5 | 500M |
| Request rate | 500M / 86,400, then x 3 | about 5.8K/s, 17.4K/s at peak |
| Cards served and seen a day | 500M x 60, then x 0.4 | 30B served, 12B seen |
| Game embeddings | 500K x 128 floats x 4 bytes | 256 MB |
| Game features | 500K x 2 KB | 1 GB |
| Exact search at peak | 17.4K x 500K x 128 | about 1.1 trillion multiply-adds a second |
| Ranker scores at peak | 17.4K x 600 | about 10.4M/s |
| Ranker accelerators | 10.4M / 200K per device (assumed) / 0.6 target load | about 87 |
| Same, with 1,500 candidates | 87 x 1,500 / 600 | about 217 |
| Rows with a start | 12B x 3% (assumed) | 360M a day |
| Rows without a start, 5% kept | 11.64B x 0.05 | 582M a day |
| Training set | 942M rows x 1 KB | about 0.94 TB a day, 28 TB for 30 days |

Three conclusions follow:

- **The catalog is small:** Every retrieval host can hold all game vectors, and every ranking host can hold all game features. The ranker needs no network read for each game.
- **Exact search is possible:** A few accelerators could scan all 500,000 vectors. Approximate search on CPU is usually cheaper, and the exact scan is an easy way to measure its recall.
- **A pre-ranker can wait:** With 600 candidates the ranker is affordable. I would add a pre-ranker if the catalog or the candidate count grows.

**API:**

```
GET  /v1/home?cursor=...                      viewer comes from the auth token
     response: request_id, rows[{row_type, cards[{game_id, reason, tracking_token}]}],
               next_cursor, degraded

POST /v1/recommendation-events
     {events: [{event_id, tracking_token, type, client_ts}]}
     type: seen | tap | not_interested | dislike | report

POST /internal/play-sessions                  authenticated game servers only
     {session_id, user_id, game_id, seq, state, active_seconds, server_ts}
```

- The signed tracking token links an event to the request, row, column and model version.
- `event_id` makes a retry safe. For sessions, the pair (`session_id`, `seq`) does the same.
- Game servers report playtime, because a modified client could invent minutes.
- The internal calls are `retrieve(user, context, k)`, `score(user, games, version)` and `build_page(games, policy_version)`.

**Data model:**

Online keys:

| Key | Value | Freshness |
|---|---|---|
| `uf:{user_id}` | hash of long-term features and playtime sums | daily, plus stream updates |
| `uh:{user_id}` | last 100 plays and reactions | seconds |
| `seen:{user_id}` | games shown recently, with counts | seconds |
| `pop:{region}:{device}:{age_band}` | sorted set of game IDs by trend score | 1 minute |
| `cache:home:{user_id}` | last good page, used as a fallback | 1 day |

Game vectors and game features are not remote keys. Each host loads them as one versioned snapshot and applies small updates from a stream.

Offline tables:

```sql
play_sessions(session_id PRIMARY KEY, user_id, game_id, started_at, ended_at,
              active_seconds, close_reason)                 -- partition by day
impression_log(request_id, game_id, user_id, row_no, col_no, features, scores,
               model_version, show_probability, seen_at,
               PRIMARY KEY (request_id, game_id))           -- partition by day
labels(request_id, game_id, started, active_minutes, returned_7d, quick_exit,
       negative, minutes_closed_at, return_closed_at)       -- joined by request and game
user_play_totals(user_id PRIMARY KEY, active_seconds, sessions)
game_play_totals(game_id PRIMARY KEY, active_seconds, sessions)
```

User keys and user tables shard by `user_id`. A popular game never creates a hot shard on the read path, because game data sits in local memory.

**Architecture:**

```
ONLINE
 client -> home service -> user features, last 100 events
              |
              | parallel retrievers, each with a deadline
              +-> two-tower search ............ 300
              +-> similar to played games ..... 150
              +-> friends' recent games ....... 100
              +-> popular now, by segment ..... 100
              +-> new games, content match .... 100
              +-> already played games ........  50
              v
           merge, dedupe, hard filters          800 -> about 600
              v
           multi-task ranker                    600 scored
              v
           page builder (rows, variety, explore)  -> 60 cards
              v
           final safety check -> response
              |
              +-> impression log (features, scores, versions) --+
                                                                |
OFFLINE AND STREAM                                              v
 game servers -> play events -> session builder ----------> label join
                     |                                          |
                     v                                          v
             trend counts, user history                 training table
                     |                                          |
                     v                                          v
             online keys and snapshots        train -> offline gate -> shadow
                                                     -> canary -> A/B test
```

**Latency budget at p95:**

| Step | Budget |
|---|---|
| User features and history | 20 ms |
| Parallel retrieval | 35 ms |
| Merge and filters | 10 ms |
| Local game features | 5 ms |
| Ranker | 55 ms |
| Page builder | 15 ms |
| Final check and response | 20 ms |
| **Sum** | **160 ms, which leaves 40 ms** |

Percentiles do not add exactly, so I would measure the total. A retriever that misses its deadline is skipped.

**Deep dives:**

### 1. Objective and labels

A tap is a weak label. A misleading thumbnail earns taps, and the user leaves within a minute. I use these labels for each card that was seen:

| Label | Definition | Closes after |
|---|---|---|
| Start | The user tapped the card and joined the game. | 1 hour |
| Minutes | Active minutes in that game over the next 24 hours, capped at 60. | 1 day |
| Return | The user played that game again on a later day within 7 days. | 7 days |
| Quick exit | The user started the game and had under 1 active minute. | 1 day |
| Negative | The user chose "not interested", dislike or report. | 1 day |

A **qualified play** is a start with at least 5 active minutes. Retrieval uses it as its positive.

- **Unseen cards:** They are unknown, so they are not negatives.
- **Sampling:** I keep all rows with a start or negative feedback, and 5% of the rest. Each kept row from the rest gets weight 20, so base rates stay correct. The arithmetic above rounds away the rare rows that have negative feedback and no start.
- **Late labels:** The return label takes a week. That head trains only on rows older than 7 days, and its loss is masked on newer rows. The other heads use yesterday's data.

### 2. Features and preprocessing

| Group | Examples | Freshness |
|---|---|---|
| User, long term | genre shares, average session length, account age, language | 1 day |
| User, short term | last 100 plays with minutes and time gaps, last reactions | seconds |
| Game, content | thumbnail, title and description embeddings, genre, age rating | at each update |
| Game, behavior | start rate, average minutes, 7-day return rate, quick exit rate | minutes to 1 day |
| Social | friends who played recently, friends in the game now | seconds to minutes |
| Popularity | current players, growth against the same hour last week | 1 minute |
| Cross | user's minutes in this genre, gap between typical session lengths | mixed |
| Context | device, region, local hour, row and column | live |

- **Counts and minutes:** Apply log(1 + x), because a few games hold most of the play.
- **Rates:** Smooth each rate toward its genre average, so that a game with 2 views does not lead.
- **IDs:** Use embedding tables. Rare IDs share a hashed bucket.
- **Missing values:** Use a flag. A user with no friends differs from a failed friend lookup.
- **Point in time:** Log the features at serving time. A backfill must use only values known at the time of the request.
- **Friend privacy:** Use only activity that the friend allows the viewer to see.

### 3. Retrieval

**Baseline:** Start with popular games for each region, device and age band. Add item-to-item similarity from games played by the same users. Both remain as fallbacks.

**Two-tower model:** The user tower reads the play history, friends' genres and context. The game tower reads the game ID, content embeddings and creator. Each outputs a unit vector of 128 values, and the score is their dot product divided by a temperature.

**Loss:** For a user u and a positive game i, the other games in the batch act as negatives:

```
s'(u, j) = s(u, j) - log Q(j)          Q(j) = chance that game j appears in a batch
L(u, i)  = -log( exp s'(u, i) / sum over j in batch of exp s'(u, j) )
```

Popular games appear as negatives far more often than rare ones. The correction removes the unfair penalty. Take scores 2, 1 and 0 for the positive, a popular negative and a rare negative, with Q of 0.01, 0.1 and 0.001:

| | Positive | Popular negative | Rare negative | Loss |
|---|---|---|---|---|
| No correction | 0.665 | 0.245 | 0.090 | 0.408 |
| With correction | 0.418 | 0.015 | 0.566 | 0.871 |

The gradient on each negative score equals its probability. The popular game now gets a much smaller push, and the rare game gets a larger one. The correction applies only in training.

**Negatives:**

- Batch games are cheap negatives. Remove any that this user has also played.
- Add uniform random games, because search runs over the whole catalog.
- Add hard negatives later, such as games that ranked high and were seen without a start.

**Positives:** I use first qualified plays, and I limit the rows from each user. Otherwise very active players would dominate training. Already played games come from their own simple source.

**Release:** The user tower and the game vectors come from one training run. I switch them together, because vectors from two runs cannot be compared.

### 4. Ranking

**Baselines:** First use a popularity rule. Then use gradient-boosted trees on the dense features. The neural model must beat the trees by enough to pay for its cost.

**Model:**

1. Embedding tables encode IDs, and a small network encodes dense features.
2. A small Transformer encodes the last 100 plays once per request. The candidate game then attends to that output.
3. Cross layers learn feature interactions, such as genre with device.
4. A mixture of experts with one gate per task feeds five outputs.

**Loss:** Let y be 1 if the user started the game, and let m be the capped minutes. The model outputs p, a log-mean mu and a spread sigma.

```
L_start   = -[ y log p + (1 - y) log(1 - p) ]
L_minutes = y * [ log(m * sigma) + (log m - mu)^2 / (2 * sigma^2) ]     constant dropped
L_total   = w1 * L_start + w2 * L_minutes
          + w3 * BCE(return) + w4 * BCE(quick exit) + w5 * BCE(negative)

expected minutes = p * exp(mu + sigma^2 / 2)
```

This is a zero-inflated log-normal loss. A squared error on raw minutes would let a few long sessions control the gradient. A regression on log minutes that is simply exponentiated gives the median, which is too low. The term sigma^2 / 2 turns it into the mean. The 60 minute cap breaks the log-normal shape, so I fit a calibration curve on held-out data. I also set a floor of 0.1 minutes to keep the logarithm finite.

**Final value:**

```
value = expected minutes + 20 * P(return) - 5 * P(quick exit) - 100 * P(negative)
```

| Game | p | exp(mu), sigma | Expected minutes | Return | Quick exit | Negative | Value |
|---|---|---|---|---|---|---|---|
| A | 0.06 | 10, 1.0 | 0.06 x 16.49 = 0.989 | 0.020 | 0.010 | 0.001 | 0.989 + 0.40 - 0.05 - 0.10 = 1.239 |
| B | 0.10 | 4, 0.8 | 0.10 x 5.51 = 0.551 | 0.008 | 0.040 | 0.004 | 0.551 + 0.16 - 0.20 - 0.40 = 0.111 |

B would win on starts, but A wins on value. The weights are product decisions, so I keep them outside the model and tune them in A/B tests.

**Optimization:** Use Adagrad for sparse embeddings and Adam with warmup for dense layers. Train in time order, and stop early on the next day's normalized entropy. Models with large ID tables can overfit after one pass, so I check each extra pass. Before a full run, the model must overfit one small batch. That test finds label and loss bugs.

**Position bias:** The page has rows and columns, so both affect attention. A small side network takes the row, column and device during training, and it gets a fixed position when serving. A randomized slice checks the correction.

### 5. Playtime from sessions (reported variant)

**Building sessions:** Game servers send start, heartbeat and end events. The session builder removes duplicates by session ID and sequence number. A session without an end closes at its last heartbeat. Idle minutes are removed when the player gives no input for several minutes.

**Computing averages:** Store the sum and the count, and divide only when reading:

```sql
SELECT game_id, SUM(active_seconds) / 60.0 / COUNT(*) AS avg_minutes
FROM play_sessions
WHERE ended_at IS NOT NULL
GROUP BY game_id;          -- the user version groups by user_id
```

A new session updates both totals in constant time. A corrected session applies its difference. An average of daily averages would be wrong, because days hold different numbers of sessions.

**Smoothing:** The example has only 2 sessions for G2, and one of them lasted 60 minutes. With a prior of 20 sessions at the overall mean of 19.6, G2 becomes (63 + 392) / 22 = 20.7. G1 becomes (35 + 392) / 23 = 18.6. Most of the raw gap, 31.5 against 11.7, came from that one session.

**Matching:** There are two simple forms.

- **Predict minutes:** An additive rule for U2 and G1 gives 4 + 11.7 - 19.6 = -3.9 minutes, which is impossible. A ratio rule gives 4 x 11.7 / 19.6 = 2.4 minutes. Working in log minutes makes the ratio rule a linear model.
- **Compare lengths:** The feature |log(user average) - log(game average)| is small when typical lengths agree. U1 at 30.0 and G2 at 31.5 match well.

**Limits:** A lifetime average says nothing about genre, so it cannot personalize alone. It also changes slowly, and it favors games that keep people waiting. I use it as a baseline and as a feature, next to a 28-day average. The ranker then learns the user and game interaction.

### 6. Cold start and the long tail

**New games:**

- The game tower reads content features, so a new game has a vector before anyone plays it. During training I hide the game ID on about 15% of rows, which forces the tower to learn from content.
- A separate source and a page quota give each new game a first test.
- Exploration uses 1% of seen cards, which is 120M a day. At 1,000 views for each of 5,000 new games, the first test uses 5M. The rest goes to Thompson sampling over games with few views.
- With a 3% start rate, 1,000 views give a standard error of about 0.54 points. That is enough to remove weak games, but it cannot order close ones.

**Users with few plays:**

- The first page uses popular games for the region, device and age band, spread over many genres.
- Friends' games are a strong early source when the user has friends.
- Each action updates the history at once, so the second page already changes.
- Blend the scores as w x personal + (1 - w) x segment, with w = n / (n + 10) after n plays. A user with 5 plays gets w = 0.33.

**Long tail:** I report recall and calibration by game size. I also track how many games receive a fair share of views, because averages hide this group.

### 7. Page building

The builder fills rows greedily. At each slot it takes the highest value after penalties for a repeated genre, a repeated creator and a near-copy of a game already on the page. A creator can hold at most 2 of the first 10 cards. A game that the user saw many times without a start loses value for some days.

### 8. The Transformer part (reported follow-up)

| Part | How it is computed | Purpose |
|---|---|---|
| Embedding | table lookup of game, action and time gap | It turns each event into a vector. |
| Positional encoding | added sine or learned vectors, or rotation of Q and K | Attention ignores order without it. |
| Scaled dot-product attention | softmax(Q K^T / sqrt(d_k)) V | Each event gathers information from related events. The scaling keeps the softmax from saturating. |
| Multi-head attention | h smaller attentions, joined and projected | Heads can learn different relations, such as genre and recency. |
| Mask | set blocked scores to minus infinity | It hides padding, and future events in a causal model. |
| Residual connection | x + f(x) | Gradients pass through deep stacks. |
| Layer norm | normalize each vector, then scale and shift | It keeps activations stable, and it does not depend on the batch. |
| Feed-forward block | linear, nonlinearity, linear, often 4x wider | It transforms each position on its own. |

With d = 128 and 4 heads, each head has 32 dimensions. One block has 4 x 128^2 = 65,536 attention weights and 8 x 128^2 = 131,072 feed-forward weights, without biases. Attention over 100 events builds a 100 x 100 table per head, which is cheap here. Question q048 covers the code.

### 9. Offline evaluation

- **Split:** Train on days 1 to 28, validate on day 29 and test on day 30. The return label needs an older window. Random splits leak the future.
- **Retrieval:** Use recall@300 on first qualified plays, by source and by game size.
- **Ranking:** Use normalized entropy, AUC grouped by user, and predicted against actual minutes in ten buckets.
- **Page:** Use NDCG@10 with capped minutes as the gain.
- **Slices:** Report new users, new games, age band, region and device.
- **Bias:** Logs contain only games that the old system showed. Inverse propensity scoring on exploration traffic gives a second estimate, but its variance is high.

### 10. A/B test

1. **Unit:** Randomize by user.
2. **Primary metric:** Use days in the week with a qualified play. It rewards coming back, and it does not reward one very long session.
3. **Guardrails:** Track 7-day retention, quick exits, reports, very long daily play, views for small creators, latency and cost.
4. **Size:** Use n = 16 x variance / effect squared per arm, for about 80% power at the 5% level. Assume a mean of 3.5 days and a standard deviation of 2.4. A lift of 0.5% is 0.0175 days, so n = 16 x 5.76 / 0.0175^2, which is about 301,000 users.
5. **Variance reduction:** Earlier behavior with correlation 0.6 multiplies variance by 0.64. The need falls to about 193,000.
6. **Duration:** Run at least two full weeks. Check the sample ratio before reading any metric.
7. **Decision:** Ship if the primary metric improves and no guardrail crosses a limit that was set beforehand.
8. **Holdout:** Keep a small long-term holdout to measure many launches together.

### 11. Feedback loops and safety

- **Popularity loop:** Games that are shown gain plays, and those plays raise their rank. Logged exploration, smoothed rates and the correction for position reduce this effect.
- **Hard filters run twice:** They run after retrieval and again before the response. If the age rating or permission is unknown, the game is not shown.
- **Young users:** Many users may be minors. I cap the minutes that count, leave spending out of the objective, and limit how strongly the page pushes long sessions.
- **Manipulation:** Creators may use bots or idle rewards. Server-side active time, limits per account and anomaly checks protect the labels.
- **Privacy:** Collect only what this purpose needs. Deleted accounts must leave the training data too.

**Trade-offs:**

| Decision | Choice | Alternative | Reason |
|---|---|---|---|
| Stages | retrieval, ranker, page builder | add a pre-ranker | 600 candidates are affordable, and one stage less is easier to run. |
| Retrieval | two towers plus simple sources | one model for all | Friends, trends and new games each need their own path. |
| Search | approximate, checked by exact scan | exact scan only | Approximate search costs less. The small catalog keeps the exact scan as a real option. |
| Target | minutes, return and negatives | tap rate | Taps reward misleading thumbnails. |
| Minutes loss | zero-inflated log-normal | squared error | It handles many zeros and a long tail. |
| Popularity | fresh features | hourly model training | Fresh inputs react within a minute, and the model stays stable. |
| Replays | their own row and source | one mixed list | Replays would hide poor discovery. |
| Page | built at request time | computed ahead | The page must use the current session. The stored page is the fallback. |

**Failure modes and monitoring:**

| Failure | Signal | Response |
|---|---|---|
| Ranker is slow or down | p95 latency, timeouts | Score 300 games, then use retrieval order. |
| Friend lookup fails | games per source | Skip the source and set the missing flag. |
| Trend stream is late | age of counts | Use the last value for a short time, then the daily value. |
| Bad model | calibration, quick exits, canary results | Return to the previous version, which stays loaded. |
| Tower versions differ | version check | Refuse the pair and load the last matching one. |
| Session events are lost | sessions without an end, minutes per start | Stop training on that hour, repair it and replay. |
| One game goes viral | share of views for the top game | Local snapshots absorb reads, and the page rules limit repetition. |
| Slow drift | daily normalized entropy by slice | Retrain, and inspect the features that moved. |

The fallback order is the full pipeline, fewer candidates, retrieval order, the stored page and then popular games. Safety filters run at every level.

**Skew check:** I replay a sample of logged requests offline. The scores must match the online scores within a small tolerance.

**Release path:** A model passes the offline gate, runs in shadow, moves to a canary and then enters the A/B test. The ranker trains daily, and the towers train daily with a full index switch.

**Follow-ups:**

1. **Which model serves each stage, and how is it trained?** Two towers serve retrieval, and sampled softmax trains them on first qualified plays. A multi-task network serves ranking, and it trains on seen cards. Retrieval learns to separate good games from the whole catalog. Ranking learns to order games that were already plausible.
2. **How do you handle cold start?** Content features, ID hiding and a tested exploration budget serve new games. Segment popularity, friends and a blended score serve new users. Deep dive 6 has the numbers.
3. **What are the objective and the loss?** The objective is expected value per seen card. The losses are in deep dives 3 and 4, and I would write both on the board.
4. **How does each Transformer part work?** Deep dive 8 gives one line per part. I would then write attention code if asked.
5. **How does playing with friends affect the A/B test?** A treated user can pull a control friend into a game, so the arms affect each other and the measured gap is wrong. I would randomize friend clusters. With clusters of 50 and an intra-cluster correlation of 0.05, the design effect is 1 + 49 x 0.05 = 3.45. The need rises from 301,000 to about 1.04 million users per arm.
6. **How do you avoid rewarding idle or very long play?** Count active minutes only, cap them at 60, use active days as the primary metric, and set a guardrail on very long daily play.
7. **Offline improved, but online is flat. What do you check?** I check these causes in order:
   - The test may lack power, or the sample ratio may be wrong.
   - Online scores may differ from offline scores for the same request.
   - The page builder or the value weights may cancel the change.
   - The offline logs may favor the old system.
   - The offline metric may not predict active days. Past launches can test this.
8. **You have 15 minutes left and no serving yet. What do you say?** I say that I will finish the pipeline first. I give the latency budget, the fallback order, the logged features, the canary and three alerts. Then I return to the deep dive.

**How the other variants change the design:**

- **Real-time form:** Play events must reach the user history and trend counts within seconds. The model itself still trains daily. At 5 starts per user a day, peak load is about 17.4K starts a second, which a partitioned stream can carry.
- **YouTube home page:** The label becomes watch time relative to video length. The catalog is far larger and changes faster, so approximate search and a pre-ranker become necessary. Friends matter less, and channel subscriptions matter more.
- **Search box:** The candidates are query completions, recent searches and game titles that match the prefix. Each keystroke needs a reply in about 100 ms. The label is a chosen suggestion that leads to a qualified play. Unsafe suggestions must be blocked.
- **Modeling and fundamentals forms:** Use the one-page outline, then deep dives 1 to 6 and 8. Keep the serving part to two minutes.

**What a strong answer shows at each level:**

The source gives no rubric. This is coaching guidance written for this bank.

- **IC3:** The candidate draws all stages, picks sensible labels and features, and explains a two-tower model with some help. The candidate names a baseline and an A/B test.
- **IC4:** The candidate leads the hour and finishes it. The answer writes both losses, explains the popularity correction, handles new games and sizes the funnel.
- **IC5:** The candidate questions playtime as a goal. The answer covers late labels, calibration, position bias, skew and friend interference without prompting. It also gives key layouts and partition keys.
- **Principal:** The candidate treats discovery as an ecosystem of players and creators. The answer sets the order of delivery, the long-term holdout and the evidence that would change the plan.

**Common mistakes:**

- The candidate says "two towers and a ranker" and cannot say what each one optimizes.
- The candidate treats unseen cards as negatives.
- The candidate optimizes taps or raw minutes, and never mentions quick exits or returns.
- The candidate runs out of time before serving and monitoring.
