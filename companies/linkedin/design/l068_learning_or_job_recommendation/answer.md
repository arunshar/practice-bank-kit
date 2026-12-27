# l068: design answer

**Short version:** Several retrieval sources, led by a two-tower model, find about 1,000 items. A multi-task ranker scores them for click, application and later outcome. A re-ranking step applies business value, fairness and diversity, and it attaches a reason that the system can prove. Features update within minutes, and the ranker updates about every 3 hours.

All traffic, catalog and rate numbers below are sizing assumptions made for this answer. They are not LinkedIn figures.

**Clarify:**

Ask these questions in the first five minutes, and state a default for each one.

1. Are we ranking jobs or courses? I take jobs first and mark the differences for courses.
2. What does success mean? I optimize qualified applications for jobs and learning progress for courses. A click is only a proxy.
3. Is 200 ms a p99 on the server? I assume yes.
4. Which events do we log today? I assume impressions with position, clicks, saves, dismissals, applications and course progress.
5. Do promoted items share the list? I assume yes, so the probabilities must be calibrated.
6. Which rules bind us? Jobs affect people's livelihoods, so I treat fairness and privacy as requirements from the start.

**Framing:** For a member u, an item i and a context c, estimate the chance of each outcome, and then sort by a blend of those chances. Retrieval is a "find the right 1,000" problem, so it is judged on recall. Ranking is a "get the first 10 right" problem, so it is judged on precision and NDCG.

| Aspect | Jobs | Courses |
|---|---|---|
| Catalog size | 20 million, and it changes hourly | 25,000, and it changes slowly |
| Item life | days or weeks | years |
| Strong label | application, then employer response | minutes learned, then completion |
| Strongest member signal | recent applications and title | skills that are missing for recently applied jobs |
| Hard limits | location, work authorization, expiry | language, subscription |
| Supply | one job can take only so many applicants | no limit on learners |

**Scale:**

Traffic:

- 50M members x 3 requests = 150M requests a day.
- 150M / 86,400 s = about 1,740 requests per second on average. A peak factor of 4 gives about 7,000 per second.
- 7,000 requests x 1,000 candidates = 7M item scores per second at peak.
- If the ranker spends 20 microseconds per item, one request costs 20 ms of CPU. The peak then needs 7,000 x 0.020 = 140 busy cores, or about 280 cores at 50% use.

Retrieval index:

- 20M jobs x 128 dimensions x 4 bytes = 10.24 GB of vectors.
- A graph index with 32 links of 4 bytes per node adds 20M x 128 bytes = 2.56 GB. The total is about 12.8 GB, so each replica fits on one machine.
- 25,000 courses x 512 bytes = 12.8 MB. An exact scan needs only 3.2M multiply-adds, so courses do not need an approximate index.

Feature stores:

- Item features: 100 numbers x 4 bytes x 20M jobs = 8 GB. Each ranker host keeps this in memory.
- Member features: 2 KB x 300M active members = 600 GB, or 1.8 TB with three replicas.

Training data:

- 150M requests x 10 shown items = 1.5B impressions a day.
- 300 logged features x 4 bytes = 1.2 KB per impression, which gives 1.8 TB a day before compression.
- A 3% click rate gives 45M clicks a day. If we keep 10% of the 1,455M negatives, we train on 145.5M + 45M = 190.5M rows a day.

Latency budget (p99, 200 ms in total):

| Step | Budget |
|---|---|
| Gateway, auth and experiment lookup | 10 ms |
| Member features and recent events | 20 ms |
| Member tower | 10 ms |
| Retrieval sources, in parallel | 30 ms |
| Merge, remove duplicates, check eligibility | 10 ms |
| Feature assembly and crosses for 1,000 items | 25 ms |
| Ranker, split over 4 threads or more | 50 ms |
| Re-rank and reasons | 10 ms |
| Margin | 35 ms |

The p99 values of separate steps do not simply add up, so this table is a budget and a load test must confirm it.

**API:**

```
GET /v1/recommendations?type=job|course&surface=home&limit=10&cursor=...
  The member ID comes from the session. It is never a URL parameter.
->
{
  "request_id": "r1",
  "items": [
    { "item_id": "j9", "position": 1,
      "promoted": false,
      "reason": { "code": "SKILL_FROM_RECENT_APPLY",
                  "params": { "skill": "Airflow", "matched": 2, "total": 3 } },
      "tracking_token": "signed" }
  ],
  "next_cursor": "c2"
}

POST /v1/recommendations/events
{ "event_id": "e7", "tracking_token": "signed",
  "type": "impression|click|save|dismiss|apply|progress", "ts": 0 }
```

- The signed token ties the event to the request, position, model version and propensity.
- The server drops a repeated event_id, so a client can retry safely.
- The cursor points to a ranked list that is cached for a few minutes. The member then sees no duplicates between pages.

**Data model:**

| Store | Key | Main fields | Freshness |
|---|---|---|---|
| Member features | member_id | title, skill IDs, seniority, region, long-term counts, embedding, version | daily, and on profile edit |
| Recent events | member_id | last 100 events with item, type and time | seconds |
| Item features | item_id | skill IDs with weights, level, region, remote flag, salary band, age, status, embedding, version | minutes |
| Item counters | item_id, window | impressions, clicks, applications, smoothed rates | minutes |
| ANN index | item_id | vector, plus region, level and status for filtering | minutes for adds, seconds for removals |
| Serving log | request_id, item_id | position, features as served, scores, source, propensity, model and feature versions | append only |
| Labels | request_id, item_id | click, save, apply, response, and the time of each | late events update it |

The serving log is the most important table. It stores the exact feature values that the model saw, so training uses the same values.

**Architecture:**

```
 member --> API --> Recommendation service ------------------> response
                     |  1 features   |  2 retrieve    |  3 rank  | 4 re-rank
                     v               v                v          v
              member store    two-tower ANN      multi-task   value blend,
              recent events   skill-gap index    ranker +     fairness,
                     ^        item-to-item       calibrator   diversity,
                     |        fresh + popular                 reasons
                     |               ^                ^
      seconds        |               | minutes        | about 3 hours
  events --> log --> stream job      |                |
              |                      |                |
              +--> label join --> training --> offline gate --> canary
                                     ^
  new job --> parse --> skills, level, region, salary --> item tower
```

Request path:

1. Load the member's features and the last events.
2. Compute the member vector now, so an application from one minute ago can change the results.
3. Query the retrieval sources in parallel. Take 600 items from the two-tower index, 300 from the skill index, 300 from items similar to recent applications, and 200 from fresh and locally popular items. These 1,400 items shrink to at most 1,000 after duplicates and ineligible items are removed.
4. Score the items with the ranker, and calibrate the scores.
5. Re-rank the best 100, attach reasons, log the request and return 10.

**Deep dives:**

**1. Labels and supervision:**

- The positive label for the click task is a click within 30 minutes of a real impression. An item counts as an impression only if at least half of it was on screen for one second.
- A quick return to the list is a weak click. I give it a lower weight, or I require a minimum time on the page.
- Applications arrive later. I use a 7-day window, and I correct the most recent days for labels that have not arrived yet.
- An employer response arrives after weeks, so a separate, slower model learns it.
- For courses, the labels are enrollment, at least 10 minutes watched in 7 days, and completion.
- An item that was never shown is unlabeled. The ranker does not treat it as a negative.

**2. Features, about ten for each side:**

| Member feature | Why it helps |
|---|---|
| Standard title and function | It is the strongest static sign of fit. |
| Skill IDs with confidence | They drive the match with requirements. |
| Seniority | It prevents junior and senior mismatches. |
| Region and remote preference | A job that is too far away is useless. |
| Skills required by recent applications | They show the current goal. |
| Skill gap | It lists required skills that the profile lacks, and it is the key course feature. |
| Embedding of the last 100 events | It captures short-term intent. |
| Days since last application | It separates active job seekers from casual visitors. |
| Click and apply rates by category | They capture stable tastes. |
| Recent dismissals | They stop the system from repeating mistakes. |

| Item feature | Why it helps |
|---|---|
| Required and preferred skill IDs | A missing required skill matters more than a missing preferred one. |
| Standard title and level | Raw titles differ across companies. |
| Region, remote flag and travel | They support filters and distance features. |
| Salary band and a "missing" flag | Pay affects applications, and absence is informative too. |
| Age and time to expiry | Old postings often receive no reply. |
| Smoothed click and apply rates | They measure appeal with a prior for small counts. |
| Applicant count at serve time | It shows crowding. |
| Company size and industry | They match past choices. |
| Text embedding of the description | It covers what the parser misses. |
| Course level, length and rating | They matter for the course version only. |

The crosses do most of the work. Examples are the weighted share of required skills that the member has, the level difference, the distance, the title similarity, the overlap with skills from recent applications, and the salary band against the usual band for that title and region.

The posting parser works in five steps:

1. Clean the text and split it into sections.
2. Tag the spans for skills, years, degree, pay and location with a fine-tuned token classifier.
3. Map each span to a standard ID through a dictionary and an embedding match.
4. Label each skill as required or preferred.
5. Store a confidence score with each field.

A low-confidence field becomes "unknown", and a wrong value is worse than an unknown one. The parser runs once per posting version, so it adds nothing to request latency. At 500,000 new jobs a day, it handles about 6 postings per second on average.

**3. Retrieval model and embeddings:**

- The member tower takes the profile, the skills and the recent event sequence. The item tower takes the title, skills, level, region, company and text embedding. Each tower outputs a unit vector of 128 numbers.
- The positive pairs are co-engagement pairs, with higher weight for applications.
- The loss is softmax over the other items in the batch. Popular items appear in batches more often, so I subtract the log of the sampling probability from each logit.
- The negatives are in-batch items, random catalog items and some hard ones, such as items that ranked between 200 and 500. Too many hard negatives add false negatives, so I keep their share small.
- Item vectors do not depend on the member, so they are computed in advance.
- The two towers must share a version. Each index build stores the tower version, and the service switches both together.
- For jobs, region and status filters run inside the index. Filtering only after the search could leave too few items.
- The two-tower model compresses each side before they meet, so it misses exact matches. The skill index covers that weakness.

**4. Ranker and its baselines:**

- **Baseline 0:** Sort by weighted skill overlap, with popularity in the same title and region as the tie-break. It needs no training, and it is also the fallback.
- **Baseline 1:** Train a gradient-boosted tree model for clicks on about 300 features. It is strong on mixed tabular data and quick to debug.
- **Target model:** Train a multi-task network with a shared base, feature crosses, attention over recent events, and heads for click, apply and response. I move to it only if it beats the trees offline and online, because it costs more to run.

The click loss is weighted cross-entropy:

```
L_click = - sum over impressions of w * [ y log p + (1 - y) log(1 - p) ]
```

Training the apply head on clicked items only creates selection bias, because serving scores all items. I train the product p(click) x p(apply | click) on all impressions.

**5. Position bias:** Members click the first slot more often even when the item is not better. I add position as an input to a small separate branch during training. I fix it to one constant at serving time. A small share of traffic with shuffled top slots measures the bias directly.

**6. Data leakage:**

- Use the features that were logged at serving time. If a feature is new, rebuild it with a point-in-time join that reads only data from before the impression.
- Split by time. Train on days 1 to 14, validate on day 15 and test on day 16. A random split puts the future in the training set.
- Exclude the current event from counters such as the item's click rate.
- Train the embeddings on data from before the ranker's training window starts.
- Remove fields that exist only after the click, such as time on the page.
- Keep all rows of one request in the same split.
- Wait until the 7-day application window has closed before scoring the apply head on a test day. Otherwise late applications look like negatives.
- Suspect any single feature that raises AUC sharply, and check when its value was written.

**7. Calibration:** Budgets and slot rules read the probability as a real rate. Dropping negatives inflates it, so I first undo the sampling. With keep rate r and model output q:

```
p = q / (q + (1 - q) / r)
Check: r = 0.1 and q = 0.2362 give p = 0.0300
```

Next I fit isotonic regression on a fresh holdout. It is flexible, but it needs many examples. For a small segment I use Platt scaling, which has only two parameters. I monitor predicted clicks divided by actual clicks for each segment, and I aim for 0.95 to 1.05. Both methods keep the order inside one segment, apart from ties that isotonic regression can create.

**8. Cold start:**

| Case | Approach |
|---|---|
| New member with a profile | The member tower uses profile fields, because it was trained with the history dropped at random. |
| New member with an empty profile | Show popular items for the region, vary the categories, and ask for a title or three skills. |
| New job | The item tower uses content only, so the job is retrievable minutes after parsing. |
| New course | Use the content vector, the skills taught and the author's past ratings. |
| New item with uncertain rates | Shrink its rate toward the average of its title and region group, and add an exploration bonus. |

Exploration has a known price. If each of 500,000 new jobs needs 100 impressions, that is 50M impressions, or about 3.3% of the daily 1.5B. One reserved slot in one third of the requests supplies them. A new item must still pass eligibility and a minimum relevance score.

**9. Learning loop within hours:**

| Loop | Delay | Content |
|---|---|---|
| Member intent | seconds | Recent events change the member vector and the crosses. |
| Item state | minutes | New jobs enter the index, and counters update. |
| Ranker | about 3 hours | A warm start on the newest data updates the model. |
| Towers | daily | Both towers are retrained, and the index is rebuilt. |

The ranker loop takes 30 minutes for the click window, 30 for the join and data checks, 45 for training, 30 for the offline gate and 60 for the canary. The total is 195 minutes, or 3 hours and 15 minutes. If the ranker is still a tree model, I refit the leaf values and the calibrator in this loop and rebuild the trees daily. Every update starts from a daily base model, so a bad batch cannot drift through many versions.

**10. Reasons:** A reason must be true, useful and safe to show.

1. Each candidate carries evidence from retrieval, such as "matches skill Airflow, required by 2 of 3 recent applications".
2. The system groups features by theme and computes how much each group moved the score.
3. It keeps the three strongest positive groups, and it picks the first one that has verified evidence and an approved template.
4. If nothing qualifies, it shows a plain reason, such as "Popular with data analysts near you", but only when that statement is true.

A perturbation method like LIME scores many altered copies of each item, and two runs can disagree. SHAP values on tree models are exact and much cheaper, so I use them offline to audit the reasons. In both cases the raw feature names mean little to a member, so a template is still needed. A language model could phrase the text, but it would add delay and could invent a fact.

**11. Offline metrics:**

- Retrieval uses recall@1000 against later applications, reported by source, region and item age.
- Ranking uses NDCG@10 and precision@10 for each request, plus log loss, AUC and calibration error.
- All results are split by new and established members, new and old items, and region.
- Logged clicks favor the old policy. I use the randomized slice with inverse propensity weights, normalized and clipped, to estimate the effect of a new policy. The estimate is valid only where the old policy had some chance of showing the item.

**12. Online metrics and the A/B test:**

- **Primary metric for jobs:** qualified applications per member per week.
- **Primary metric for courses:** members with at least 10 minutes of learning per week.
- **Proxies:** click rate, saves and time on the page.
- **Guardrails:** p99 latency, dismissals, reports of bad items, employer response rate, new-item exposure and fairness gaps.
- **Split:** Randomize by member, and log the assignment at the first exposure. Check that the group sizes match the plan.
- **Sample size:** Suppose 5% of members apply in a week, and we want to detect a 2% relative change. The absolute change is 0.001. Then n = 16 x 0.05 x 0.95 / 0.001^2 = 760,000 members per group. Two groups need 1.52M members, which is about 3% of the 50M daily members, so this is feasible.
- **Novelty:** Run for at least two full weeks, and plot the effect by days since first exposure. A small long-term holdout shows whether the gain lasts.
- **Interference:** Jobs are a shared resource. If treatment sends more applicants to one job, control members lose. I check a large launch with a split by region or labor market.
- **Proxy gap:** If clicks rise and qualified applications stay flat, I do not launch.

**Trade-offs:**

| Choice | Gain | Cost |
|---|---|---|
| Two stages | It meets the latency limit on 20M jobs. | An item missed in retrieval can never be shown. |
| Several retrieval sources | They cover exact skills and fresh items. | There are more parts to run and tune. |
| Member vector computed at request time | It reflects the last application. | It uses 10 ms of the budget. |
| Trees first, network later | It gives a fast and clear first launch. | A migration follows later. |
| Linear blend of objectives | Everyone can read and tune the weights. | One set of weights cannot fit every member. |
| Update every 3 hours | It satisfies the freshness goal and leaves time for checks. | It reacts more slowly than per-event updates. |
| Exploration slot | It gives new items data and reduces popularity bias. | It lowers short-term clicks. |
| Rule-based reasons | They are fast, stable and safe. | They simplify what the model did. |

I would skip the approximate index for courses. An exact scan is simple and gives full recall. I could even rank a large part of that catalog directly.

**Failure modes and monitoring:**

| Failure | How we notice | Response |
|---|---|---|
| A retrieval source times out | Source success rate falls. | Return the other sources, and log the gap. |
| The ranker is slow or down | p99 or the error rate rises. | Cut to 300 candidates, then use baseline 0. |
| The member store is down | Feature miss rate rises. | Use session data and regional popularity. |
| The two tower versions differ | Recall drops suddenly. | Block the switch unless the versions match. |
| Expired jobs are shown | Clicks land on closed jobs. | Check status again just before the response. |
| Training and serving features differ | Compare logged and rebuilt values on a sample. | Stop the update, and fix the feature. |
| The label stream breaks | Labels per impression leave the normal range. | Freeze the current model. |
| Calibration drifts | Predicted over actual clicks leaves 0.95 to 1.05. | Refit the calibrator, or roll back. |
| Click fraud or fake jobs | Unusual rates per item or employer. | Remove the item, and exclude its events from training. |

**Feedback loops:** The model learns from the items it chose to show. Popular items then gain more data and more exposure. Exploration, propensity logging and exposure caps limit this effect. I track the share of impressions that go to the top 1% of items, and the share of new jobs that reach 100 impressions in two days.

**Safety and privacy:**

- Fraud and quality checks run before a job can enter the index.
- The model does not use protected attributes. It also avoids close stand-ins, such as graduation year, which reveals age.
- The system never tells an employer that a member is looking for work. It also does not print a guess such as "because you lost your job".
- A member can hide a reason, dismiss an item, turn off the use of applications, and delete history. Deletion also reaches the training data.
- Logs hold a pseudonymous ID, have a retention limit and restrict access.

**Follow-ups:**

**Follow-up 1, item-side features:** Deep dive 2 gives the answer. Lead with the parser, the required and preferred labels, and the crosses. Then name the check on quality, which is a human-labeled sample with precision and recall for each field.

**Follow-up 2, several objectives:** Start with a linear blend of calibrated scores:

```
value = a * p(click)
      + b * p(click) * p(apply | click)
      + c * p(click) * p(apply | click) * p(response | apply)
      + d * business value
```

Suppose a = 1, b = 10, c = 30 and d = 0. Item A has probabilities 0.10, 0.05 and 0.10. Its value is 0.10 + 0.05 + 0.015 = 0.165. Item B has 0.06, 0.20 and 0.20. Its value is 0.06 + 0.12 + 0.072 = 0.252. B wins although A gets more clicks, and this is the behavior we want.

I search the weights offline on logged data, keep a few settings on the Pareto front, and test them online. I treat fairness as a constraint, because a weighted term can be outbid by engagement. The re-ranker checks that equally qualified groups receive similar exposure. The audit uses aggregate data that members gave voluntarily, and the ranking service cannot read it. Legal and policy partners must agree on the definition.

**Follow-up 3, calibration:** Deep dive 7 gives the answer. Add that each blend weight assumes calibrated inputs, so a drift in one head silently changes the balance between objectives.

**Follow-up 4, explanations:** Deep dive 10 gives the answer. Test the reasons online too, because a true reason can still feel intrusive.

**Follow-up 5, A/B testing:** Deep dives 11 and 12 give the answer. The usual order is an offline gate, a shadow run, a canary at 1%, the full test, and a long-term holdout.

**Phone screen variant in 20 minutes:**

| Minutes | Content |
|---|---|
| 0 to 2 | Define the task as p(click given member, job, context, shown). Ask who uses the score. |
| 2 to 6 | Name the data: impressions with position, clicks, profile, parsed job and the last 100 events. The label is a click within 30 minutes of a real impression. |
| 6 to 10 | Give the model: trees first, then a network with embeddings. The loss is cross-entropy, with a correction for sampled negatives. |
| 10 to 13 | Explain embeddings: use two towers trained on co-engagement, with content inputs for new jobs. |
| 13 to 16 | Prevent leakage: use logged features, a time split, counters without the current event and earlier embeddings. |
| 16 to 18 | Describe the parts: event log, label join, training, model registry, feature store and scoring service. |
| 18 to 20 | Cover log loss, AUC, calibration, position bias and the A/B test. |

This variant needs no retrieval stage, because the job is already on the screen. Say so early.

**What a strong answer shows at each level:**

| Level | Signals |
|---|---|
| Mid | The candidate gives the two stages, reasonable features, cross-entropy, a time split and basic metrics. Some prompting is fine. |
| Senior | The candidate raises labels, leakage, position bias, cold start and calibration alone. They show the latency budget and the arithmetic, and they name a baseline and a fallback. |
| Staff | The candidate questions the click objective and connects courses to the skill gap from applications. They handle crowding on jobs, interference in experiments, feedback loops and fairness as a constraint. They also plan across teams, such as taxonomy, trust, ads and legal, and they order the launches. |

The source does not tag a level, so this table is a coaching judgment. Candidate reports say that a design limited to one service caps a candidate at Senior.
