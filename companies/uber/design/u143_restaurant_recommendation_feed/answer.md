# u143 answer: Restaurant recommendation and feed ranking for a delivery app

**Short version:** Location comes first, because it cuts 1 million restaurants to at most about 3,000 that can deliver. Several cheap sources then pick about 300 candidates, and a stronger model scores them for orders and cancellations. A page step adds variety and a little exploration. The system logs what the user saw and the exact features it used. Those logs feed training, monitoring and the next experiment.

**Opening point:** "I will fix the goal first and then walk through the whole loop, from the candidate search to the feedback. Please stop me where you want more depth." The source says that interviewers care most about a clean system from end to end.

**Plan for 60 minutes:** I would use 6 minutes for the goal and questions, 4 for arithmetic, and 5 for the full diagram. I would use 12 for candidates and ranking, 12 for features and serving, and 12 for evaluation and experiments. I would keep 9 for feedback loops and failures.

**The eight stages that the source says graders look for, in order:**

| Stage | My answer in one line |
|---|---|
| 1. Objective | Completed orders per user, with limits on delivery time and cancellations |
| 2. Candidates | Location cells, then five sources, for about 300 restaurants |
| 3. Ranking | Boosted trees for orders and cancellations, combined by a value formula |
| 4. Serving | 100 ms at p99, with restaurant features in local memory |
| 5. Logging | Views, clicks, orders and the served features |
| 6. Training data | Logged features joined with late labels, with care for position and selection |
| 7. Evaluation | NDCG and calibration offline, then an A/B test or a switchback test |
| 8. Feedback | Exploration, logged chances and exposure limits |

All numbers that are not in the question's Constraints section are my assumptions.

**Clarify:**

| Question | Default |
|---|---|
| Which surface is it? | The home page without a search text |
| What does "relevant" mean here? | The user orders, and the order arrives without a problem |
| Which limits are hard? | Delivery area, opening status, and legal rules such as age limits |
| Which limits are soft? | Variety, exposure of small restaurants and delivery time |
| Does one page make one request or one for each shelf? | One for each shelf, which explains the high request rate |
| Who owns the ETA and the ads? | Other teams. I read the ETA and leave places for ads. |

**Problem framing:** This is a ranking problem over a set that changes with place and time. For each user, moment and restaurant, the models estimate the chance of an order and the chance of a cancellation.

Clicks alone are a weak goal, because they reward attractive photos. Order value alone favors expensive restaurants. Long-term retention matters most, but it is slow to measure, so I check it with a small group that keeps the old system for months.

**Scale:**

**Is 100,000 requests per second plausible?** 20 million users x 5 pages = 100 million pages per day, or 1,157 per second. The peak is ten times that, which is 11,574. With 8 shelves for each page, the rate is about 92,600. So the number in the prompt fits if each shelf sends its own request.

| Quantity | Arithmetic | Result |
|---|---|---|
| Scores | 100,000 x 300 candidates | 30 million per second |
| Boosted trees | 30M x 5 microseconds | 150 busy cores, or 375 at 40% use |
| Neural ranker on CPU | 30M x 20 microseconds | 600 busy cores, or 1,500 at 40% use |
| Restaurant features over the network | 100,000 x 300 x 1 KB | 30 GB per second |
| Restaurant features in memory | 1M x 1 KB | 1 GB on each ranking server |
| User features over the network | 100,000 x 4 KB | 400 MB per second |
| User feature store | 100M x 4 KB x 3 copies | 1.2 TB |
| Restaurant vectors | 1M x 64 numbers x 4 bytes | 256 MB |
| Views | 100M pages x 20 restaurants | 2 billion per day |
| Log of served features | 2B x 1 KB | 2 TB per day before compression |
| Training rows | 4M orders + 1% of the other views | 24 million per day |
| Training set | 28 days x 24M x 300 features x 4 bytes | about 805 GB |

**What the numbers say:**

1. **Restaurant features must be local:** Reading 300 remote records for each request would need 30 GB per second. One copy takes 1 GB of memory.
2. **Score once for each page:** The 8 shelves mostly share the same restaurants. One scoring call for each page cuts the work by a factor of 8, so the trees need about 47 cores at 40% use. I would propose this early.
3. **The model is not the hard part:** Feature reads, slow cases and honest labels are harder.

**API:**

```
POST /v1/recommendations
  { "surface": "home", "address_id": "ad-1", "shelf": "for_you",
    "page_size": 20, "cursor": null }
  200 { "request_id": "rq-1", "list_id": "ls-9", "model_version": "gbdt-31",
        "degraded": false,
        "results": [ { "restaurant_id": "r-5", "position": 1, "eta_range": [20, 30],
                       "fee_minor": 199, "is_ad": false, "token": "..." } ],
        "next_cursor": "..." }

POST /v1/events         a batch of view, click, cart and order events, each with an ID
```

- **User:** The user ID comes from the session.
- **Cursor:** It points to a saved list with a short life, so page 2 repeats nothing. The opening status is checked again for each page.
- **Token:** It carries the request, the position and the model version. An order can then be joined to the view that led to it.

**Data model:**

| Data | Key | Store | Freshness |
|---|---|---|---|
| Restaurant catalog | restaurant_id | Relational database with a change stream | Seconds |
| Delivery cells | H3 cell to restaurant IDs | Memory of the candidate servers | About a minute |
| Live state: open, ETA, fee, kitchen load | restaurant_id | Key-value store, pushed to ranking servers | Up to a minute |
| Slow restaurant features | restaurant_id | Offline table, copied online | Daily |
| Slow user features and vector | user_id | Offline table, copied online | Daily |
| Session features | user_id | Stream to the online store | Seconds |
| Past orders by restaurant | user_id | One online record | Minutes |
| View log | request_id, restaurant_id | Event log, then a table by day | Minutes |

The source names Hive or Pinot for the offline store and Cassandra or Redis for the online store.

**Architecture:**

```
 App --> Gateway --> Recommendation service ---------> fallback: popular by cell
                        |
      1 user features   |--> [Online feature store]
      2 location        |--> [H3 cell -> restaurants]   1M -> about 3,000
      3 candidates      |--> vectors | past orders | cuisine | popular | new
      4 merge, filter   |        -> about 300 open restaurants
      5 rank            |--> [Ranking servers: model + restaurant features]
      6 page rules      |    variety, exploration, ad places
                        v
                     response
                        |
                        v
        [Event log: views, clicks, orders, served features]
              |                                 |
              v seconds                         v hours
        [Stream jobs]                   [Warehouse tables]
              |                                 |
              v      one feature definition     v
        [Online feature store] <======> [Training data at the view time]
                                                |
                                                v
        [Training] --> [Offline gate] --> [Registry] --> shadow
                                                            |
        [Monitoring: age, drift, skew] <-- all traffic <-- small share
```

**Time budget at p99:**

| Step | Budget |
|---|---|
| Gateway and session | 5 ms |
| User features | 10 ms |
| Location and candidate sources, in parallel | 20 ms |
| Merge and hard limits | 5 ms |
| Building the features | 10 ms |
| Scoring | 20 ms |
| Page rules | 5 ms |
| Names, photos and fees | 10 ms |
| Reserve | 15 ms |
| **Total** | **100 ms** |

Each call has its own time limit. If one candidate source is late, the service continues without it.

**Deep dives:**

**1. Candidates and ranking do different jobs**

| | Candidate stage | Ranking stage |
|---|---|---|
| Goal | Do not miss a good restaurant | Put the best ones first |
| Input | All restaurants in reach | About 300 |
| Model | Dot product of two vectors, counts, lists | Trees or a neural network with many crossed features |
| Metric | Recall at 300 | NDCG at 10 and calibration |

A two-tower model computes one vector for the user and one for the restaurant. The two parts meet only in the final dot product, so the model cannot use a feature such as "past orders of this user at this restaurant". That makes it cheap for the candidate stage and weaker as a ranker.

**2. Location comes first**

- **Index:** Each delivery area is covered with H3 cells at resolution 8, which are about 0.74 square km each. A radius of 5 km covers 78.5 / 0.74 = about 106 cells.
- **Size:** 1 million restaurants x 106 cells x 8 bytes = about 850 MB. Every candidate server can hold its region.
- **Lookup:** The address gives one cell, and the cell gives the restaurants. Cells at the edge are only partly inside, so an exact check of the radius or the polygon follows.
- **Shrinking areas:** When couriers are scarce, operations can reduce a radius. This is a live limit that is checked at the request, so the index does not change.
- **Exact vector search:** The largest list has about 3,000 vectors of 64 numbers, which is 192,000 multiplications. An exact scan is fast enough and misses nothing. Approximate search is useful for dishes or for a feed with no location limit.

**3. Candidate sources**

| Source | Number | Purpose |
|---|---|---|
| Two-tower vectors | 200 | General taste |
| Past restaurants | 50 | Repeat orders |
| Favorite cuisines | 50 | Clear interests |
| Popular now in this cell | 50 | New users and the time of day |
| New restaurants | 25 | Exploration |

These 375 become about 300 after repeats are removed. The opening status is applied inside each source. If it were applied afterward, a late evening could leave a nearly empty page.

**Training the towers:** Positives are orders. Negatives are other restaurants in the same training batch, with a correction for popular ones. I add negatives from the same area, or the model only learns to separate cities.

**4. Ranking model**

1. **Baseline:** Order by smoothed local popularity at this hour, with a penalty for distance. It is also the fallback.
2. **First model:** Boosted trees, with one model for an order and one for a cancellation after an order. They train daily and run fast on a CPU.
3. **Next model:** A wide-and-deep network or a Transformer over the last actions, with several outputs. I switch only after a gain in an online test, because it needs about four times the compute in my estimate.

**Value formula:** The models predict, and a formula decides:

$$\text{value} = p_{order} \cdot \left(v - c_{eta} \cdot \max(0, ETA - 30) - c_{cancel} \cdot p_{cancel}\right)$$

Here $v$ is the value of an order, $9 in this example. A cancellation costs $12.

| Restaurant | p(order) | p(cancel) | ETA | Value with c_eta = 0 | Value with c_eta = $0.10 per minute |
|---|---|---|---|---|---|
| A | 0.06 | 0.03 | 25 min | 0.518 | 0.518 |
| B | 0.07 | 0.10 | 48 min | 0.546 | 0.420 |

B wins when late minutes are free, and A wins when each late minute costs 10 cents. The business can change this weight without a new model. Real chances are far lower, at about 0.2% for each view.

The formula needs calibrated chances, so I check calibration for each market. I also correct for the dropped negatives. With a keep rate of $w = 0.01$, the corrected chance is $p / (p + (1 - p) / w)$.

**5. Labels and training data**

- **Order:** The label is 1 if the user orders from the restaurant within 24 hours of the view. If several views fit, the last one gets the credit.
- **Cancellation:** It is trained on placed orders only.
- **Real views only:** A restaurant counts as seen only if it was on the screen. Restaurants below the visible part are not negatives.
- **Waiting:** A row is complete after 24 hours. Cancellations and refunds can correct it later.
- **Position:** Users click more at the top. The position is an input in training, and it is fixed to one value in serving. A small share of traffic with swapped neighbors shows how large the effect is.
- **Selection:** The log holds only restaurants that the old system chose. Exploration supplies some others.

**6. Features and their freshness**

| Group | Examples | Freshness |
|---|---|---|
| User | cuisine shares, usual price, order frequency, vector | Daily |
| Session | clicks in the last minutes, cuisine seen now | Seconds |
| Restaurant, slow | rating with its count, smoothed order rate, price level | Daily |
| Restaurant, live | ETA, kitchen load, fee, paused or open | Up to a minute |
| Crossed | past orders at this restaurant, time since the last one, distance, vector similarity | At the request |
| Context | hour, weekday, weather, device | At the request |

**Rule for streaming:** A feature gets a streaming job only if its value changes within a day and the change matters to the order of the list. Kitchen load passes this test, and the average rating does not. Each streaming feature costs a job, an alert and a backfill.

**7. The same features in training and serving**

1. **One definition:** A feature is defined once, and the system creates the batch job and the stream job from it.
2. **Logged values:** The ranking server logs the values that it used, and training reads them. This is the strongest protection.
3. **Values at the right time:** A new feature has no log. I build it with a join that uses only data known at the time of the view.
4. **Daily check:** A job recomputes a sample from offline data and compares it with the log. An alert names the feature that differs.
5. **Release check:** The same saved requests must give the same scores in the training code and on the serving host.

**8. New users and new restaurants**

- **New user:** The page uses popular restaurants for the cell and the hour. Clicks in the session change the order within seconds.
- **New restaurant:** The restaurant tower reads the menu, cuisine, price and area. The restaurant ID is hidden at random in training, so the tower also works without it. Rates start at the average of the cuisine in that area.
- **Budget for exploration:** 1% of the 2 billion views is 20 million per day. If 5,000 restaurants join each week and each one needs 1,000 views, that is 5 million per week. The total is enough, but I track it by city, because small cities have few views.

**9. Experiments**

**User-level A/B test:** It fits changes that hardly affect couriers and kitchens, such as a new order of shelves. Suppose 20% of users order during the test. To detect 0.2 percentage points, each arm needs about 16 x 0.2 x 0.8 / 0.002^2 = 640,000 users, for 80% power at the 5% level.

**Switchback test:** A ranker that moves orders to other restaurants also moves couriers. Both arms share them, so a user-level test is biased. I assign each city and time window to one ranker at random. With 100 cities, 14 days and 8 windows per day, there are 11,200 units. I drop the first part of each window, because old orders are still on the way. The details are in u087.

**Confidence interval for a ratio:** Take orders per session. The test assigns users, and one user has many sessions, so sessions are not independent. With $x$ sessions and $y$ orders for each user, $R = \bar{y} / \bar{x}$ and $n$ users, the delta method gives

$$Var(R) \approx \frac{1}{n \bar{x}^2} \left(s_y^2 - 2 R s_{xy} + R^2 s_x^2\right)$$

An example with 200,000 users for each arm shows why this matters. The mean is 5 sessions and 1 order, so $R = 0.20$. Suppose that $s_x^2 = 16$, $s_y^2 = 2.25$ and $s_{xy} = 3.5$.

| Method | Standard error of one arm | 95% interval for a measured gain of 0.0015 |
|---|---|---|
| Treat 1 million sessions as independent | 0.00040 | 0.0004 to 0.0026 |
| Delta method by user | 0.00055 | -0.00001 to 0.0030 |

The wrong method reports a win, and the right one does not. A bootstrap also works if it draws whole users. I would stop the test only at the planned size or with a method that allows early looks.

**Offline metrics:**

- **Candidates:** Recall at 300 against later orders, also for new users and new restaurants.
- **Ranking:** NDCG at 10, and AUC computed inside each request.
- **Chances:** Log loss and calibration by city.
- **Split by time:** I train on 28 days and test on the next complete day.

**Online metrics:**

- **Main:** Completed orders per user.
- **Support:** Order rate per session, repeat orders and retention after 28 days.
- **Limits:** Delivery time, cancellations, refunds, p99 delay, courier use and the share of views for small restaurants.

**Serving and cost:**

- **Order of steps under load:** I cut candidates from 300 to 150, then use the smaller model, and then the popular list.
- **Cache:** The popular list for a cell and hour is shared by many users. A personal list is kept only for paging, because opening status and ETA change.
- **Slow copies:** If a feature read is slow, the service asks a second copy after a few milliseconds. The number of such extra reads has a cap.
- **Peaks:** Lunch and dinner are predictable, so I add servers before them.
- **Warm start:** A ranking server loads 1 GB of features before it accepts traffic.

**Feedback loops:**

The model learns from lists that it made itself. This creates three effects, and each has a remedy:

| Effect | Example | Remedy |
|---|---|---|
| Popular gets more popular | A chain holds the top places and collects most orders | Smoothed rates, limits on repeats and a check of exposure |
| Unseen stays unseen | A good small restaurant has no data | 1% exploration with a quality floor |
| The top looks better than it is | Position brings clicks | Position as an input, and measured swaps |

For each explored place, I log the chance with which it was chosen. These chances let me weight the data later and estimate a new ranker offline. This estimate is noisy, so it only filters ideas before an A/B test.

**Drift and training again:**

| Part | How often | Trigger for an extra run |
|---|---|---|
| Live features | Each minute | An alert when they are older than 3 minutes |
| Ranker | Daily | Calibration off by more than 10% in a large city |
| Two towers and all vectors | Weekly | Recall at 300 drops |
| Value weights | After an experiment | A change in business goals |

I compare the distribution of each important feature with the training data every hour. Order labels take a day, so clicks and score distributions give the first warning. A new model must pass the offline gate, a shadow run and a small share of traffic. If the vectors change, the user tower and the restaurant vectors switch together.

**Trade-offs:**

| Choice | Gain | Cost | When I would change it |
|---|---|---|---|
| Boosted trees first | Fast, clear and strong on tables | Weak on long action sequences | A neural ranker wins online |
| Exact search after the location filter | Misses nothing | Cost grows with density | The list grows far beyond 3,000 |
| Separate predictions and a formula | Weights change in minutes | A joint model might score a little better | The weights have been stable for months |
| Restaurant features in memory | Removes 30 GB per second of reads | Values can be a minute old | The table no longer fits |
| One scoring call for each page | 8 times less work | Shelves share one score | A shelf needs its own goal |
| Daily training | Easy to check and to undo | Slow reaction to a sudden change | Live features are not enough |

**Failure modes and monitoring:**

| Failure | What the user sees | Response |
|---|---|---|
| Ranking is down | Popular open restaurants nearby | Mark the answer as degraded, and keep it out of training |
| User features are missing | A less personal page | Defaults that also appeared in training |
| The live state is old | Wider ETA ranges | Use typical values for the hour, and raise an alert after 3 minutes |
| Towers and vectors do not match | Poor suggestions from one source | Refuse the pair at the start, and switch that source off |
| The view log breaks after an app release | Nothing | Stop training on that app version |
| A bad model | Fewer orders | Stop at the small share, and return to the last model |

I watch four kinds of signals:

- **System:** delay by step, error rate and the share of fallback answers
- **Data:** feature age, missing values and differences between training and serving
- **Model:** predicted against real orders by city and hour
- **Marketplace:** views by size and age of the restaurant, courier use and cancellations

**Safety, privacy and fairness:**

- Allergy and diet filters use only data from the restaurant, and the app never guesses that a dish is safe.
- Alcohol follows age and local rules before any ranking.
- Food orders can hint at religion or health, so I do not build features for such traits.
- I compare quality between neighborhoods, because location can stand in for income.
- Exact positions are kept for a short time, and training uses the cell.

**Follow-ups:**

1. **Location in the candidate search:** The address maps to an H3 cell, the cell lists the restaurants that can deliver, and an exact check handles the edge. Only then do taste vectors matter.
2. **Metrics and test type:** Offline, I use recall, NDCG, AUC and calibration. Online, I use a user-level test for changes of the page and a switchback test when couriers and kitchens are affected.
3. **Interval for a ratio:** I use the delta method or a bootstrap over users. The example above shows a false win when sessions are treated as independent.
4. **Drift and training:** The ranker trains daily and the towers weekly. Live features cover most sudden changes, and alerts on calibration trigger an extra run.
5. **Learning from its own lists:** I log the chance of each explored place, correct for position and watch the share of views.
6. **Offline gain without more orders:** I check these causes in order. The served features may differ from training. The offline set may favor the old ranker. The gain may sit in rare cases. The test may be too small. A limit, such as delivery time, may have moved against us.
7. **Order chance against delivery time:** The value formula holds both, and the weight of a late minute is set by an experiment. I do not subtract a fixed amount from every score, because the customer feels the delay only after an order.
8. **Lower cost:** I score once for each page, keep restaurant features in memory, and use trees. I can also drop weak candidates with a very small first model.
9. **Small restaurants:** They get a candidate source, smoothed rates and a share of exploration. I also compare views between restaurants of similar quality, and I correct a large gap with a small limited bonus.

**If the interviewer narrows the prompt:**

- **Feed ranking:** There is no delivery area, so the first cut needs an approximate vector index over all items. Age of the item becomes a strong feature. The value formula mixes several actions, such as a click, a save and a hide.
- **ETA prediction:** The output is a time, so the metrics are MAPE and RMSE, and the limit is 500 ms. A routing engine gives the baseline, and the model corrects it. See u086.
- **Matching:** The choice for one rider changes the options for others, so a switchback test is the default. See u071.

**Practice tasks that the source names:**

1. Draw the whole loop from the event source to the monitoring within 3 minutes.
2. Keep two or three numbers ready for each prompt, such as the p99 limit, the number of candidates and the daily volume of training data.
3. For a Scientist II loop, prepare a talk of 5 minutes on experiment design. Entry u087 covers it.

**What a strong answer shows at each level:**

The source gives no level, so this table is my own coaching guide.

| Level | What the interviewer should hear |
|---|---|
| L4 | You draw location, candidates, ranking and page rules. You name labels, features, metrics and a fallback. |
| L5 (Senior) | You question the 100,000 requests per second, find that feature reads cost more than the model, and protect training from different feature values. You choose the right experiment and compute the interval by user. |
| L6 (Staff) | You price a late minute, explain how the ranker moves couriers, plan the order of delivery, and say what you would not build yet. |

**Common mistakes:**

- The candidate starts with a neural network and has no baseline.
- The candidate runs a global vector search and then removes restaurants that cannot deliver.
- The candidate forgets to log the served features.
- The candidate reports AUC only, although the formula needs calibrated chances.
- The candidate treats sessions as independent in the test.

**Link to u084:** Search has a text that results must match. This page has none, so taste, time and place carry the ranking.
