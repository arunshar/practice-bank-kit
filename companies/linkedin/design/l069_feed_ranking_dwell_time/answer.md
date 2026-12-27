# l069: Personalized feed ranking that raises dwell time, full design answer

**Answer in brief:** Predict the full distribution of active time on each viewed item, and predict separately whether the member finds that time worthwhile. Combine them with contribution and negative-feedback predictions in one constrained score. Judge the launch on qualified active time per member in a randomized test. Say early that dwell is a proxy, because that sentence shapes the labels, the score and the experiment.

**Plan for the hour:** Spend 5 minutes on the goal, 5 on scale, 15 on metric and labels, 15 on the model and score, 10 on serving and 10 on bias and evaluation.

## **Clarify:**

| Question | Default used here |
|---|---|
| Is the goal time per item, time per session, or long-term time per member? | Qualified active minutes per eligible member over 14 days |
| Which surfaces count? | The home feed, including posts opened from it |
| What must not get worse? | Retention, survey satisfaction, hides, reports, contributions, creator reach and latency |
| May I change retrieval? | Not in the first version |
| Are ads in scope? | No, ad slots stay fixed |
| What ranks the feed today? | An engagement ranker that predicts clicks and reactions |

**ML framing:** The input is a member, a context and 1,000 candidates. The output is an ordered page of 20. The learning problem is multi-task prediction on viewed impressions, followed by a policy that combines the predictions.

**Why the goal needs care:** A confusing or upsetting post can hold attention for a long time. Three levels therefore stay separate throughout the design:

- **Item level:** The model learns active seconds on one viewed item.
- **Member level:** The experiment measures qualified minutes per member.
- **Value level:** Surveys and retention check that the minutes were welcome.

A gain at the item level may not appear at the member level. Members often have a fixed time budget, so one longer read can replace three short ones.

## **Scale:**

All inputs are assumptions from question.md, and none is a LinkedIn figure.

**Requests:**

- 200M members x 10 requests = 2B requests a day.
- 2B / 86,400 = about 23,000 a second on average, and x 3 = about 70,000 a second at peak.

**Scoring:**

- Light ranker: 70,000 x 1,000 = 70M items a second at peak.
- Heavy ranker: 70,000 x 200 = 14M items a second at peak.
- Assume one GPU scores 50,000 items a second with the heavy model. Then 14M / 50,000 = 280 GPUs.
- At 60 percent target use, 280 / 0.6 = about 470 GPUs. Two regions that can each carry the full load need about 940.
- Sending all 1,000 candidates to the heavy model would cost 5 times more. This is the reason for two stages.

**Events:**

- 2B requests x 10 viewed items = 20B viewed impressions a day.
- 20B / 86,400 = about 231,000 a second on average, and about 694,000 at peak.
- At 500 bytes each, the summaries take 10 TB a day, or 300 TB for 30 days.
- The client sends one summary per impression. Raw heartbeats stay on the device except for a small debug sample.

**Training data:**

- A 5 percent sample is 1B viewed impressions a day.
- A 4 KB feature snapshot per sampled row takes 4 TB a day.
- If 16 GPUs each train on 30,000 rows a second, a daily pass takes 1B / 480,000 = about 2,100 seconds, or 35 minutes.

**Item features in memory:**

- 50M posts x (256 bytes of int8 embedding + 256 bytes of features) = 25.6 GB.
- That fits in the memory of one ranking host. It avoids 70M remote reads a second for item features.

## **API:**

```text
POST /v1/feed/rank
  request:  { request_id, member_id, surface, device, session_id,
              candidates: [{ item_id, source, retrieval_score }], page_size }
  response: { request_id, model_version, policy_version,
              items: [{ item_id, position, impression_id }],
              fallback_used, next_cursor }

POST /v1/feed/events          (batched, safe to retry)
  { events: [{ impression_id, event_seq, type, client_ts, payload }] }
  type is one of: view_summary, open, close, react, comment, share,
                  hide, report, survey_answer
```

**Contract details:**

- The server creates `impression_id` and stores the exploration probability under it. The client never sees that probability.
- The pair (`impression_id`, `event_seq`) removes duplicates after a retry.
- `member_id` comes from the signed session, so a client cannot post events for another member.
- The cursor points to a stored ranked list for the session, so page two does not repeat page one.

## **Data model:**

| Record | Key | Main fields | Store |
|---|---|---|---|
| Served list | request_id | candidates, shown positions, model and policy versions, exploration probabilities | Log, then object storage |
| View summary | impression_id | active_ms, max_visible_share, position, end_reason, client_version | Stream, then columnar tables |
| Feature snapshot | impression_id | the exact feature values used for scoring | Columnar tables, 5 percent sample |
| Member state | member_id | last 200 actions, interest embedding, dwell habits | Online key-value store |
| Item state | item_id | content embedding, type, length, language, quality scores, smoothed counts | In-memory copy on ranking hosts |
| Training row | impression_id | snapshot, labels, label masks, sample weight | Columnar tables by day |

`end_reason` is one of scrolled_past, closed, app_lost, backgrounded, idle or capped. It tells the label job whether the end of the view was really observed. A scroll past the item or a deliberate close is an observed end. A lost app, a move to the background or the cap is a censored end, and an idle end is masked.

**Full candidate lists:** Store them for 1 percent of requests. That is 20M x 1,000 candidates x 50 bytes = 1 TB a day. They are needed to replay a new ranker on past requests.

## **Architecture:**

```text
 member opens feed
        |
        v
 +--------------+    +------------------+    +-----------------+
 | feed service |--->| retrieval (exists)|-->| eligibility and |
 +--------------+    | 1,000 candidates |    | safety filter   |
        ^            +------------------+    +--------+--------+
        |                                             v
 +------+---------+    +---------------+    +-----------------+
 | constrained    |<---| heavy ranker  |<---| light ranker    |
 | rerank, top 20 |    | 200, all heads|    | 1,000 -> 200    |
 +------+---------+    +-------+-------+    +--------+--------+
        |                      ^                     ^
        |                      +----- features ------+
        |                        member store, item memory
        v
 served-list log -----------+
 client view summaries -----+--> stream --> label job --> training tables
                                   |                            |
                                   v                            v
                            fresh member state         train, calibrate, gate
                                                                |
                                          shadow --> canary --> A/B test
```

**Latency budget at p99:**

| Step | Budget |
|---|---|
| Retrieval | 70 ms |
| Safety filter | 10 ms |
| Member features | 20 ms |
| Light ranker | 30 ms |
| Heavy ranker | 90 ms |
| Rerank and logging hand-off | 20 ms |
| Network and slack | 60 ms |
| Total | 300 ms |

Stage p99 values do not add exactly. The sum is a planning limit, and the end-to-end p99 is what we measure.

## **Deep dives:**

### 1. Metric and labels

**Measuring active time:**

- The client starts a timer when the view rule is met. It stops the timer when the item leaves view, the app goes to the background, or 30 seconds pass with no input.
- When two items are visible, each second goes to the item that covers more of the screen. This prevents double counting.
- Time in an opened article is recorded separately and added to the same impression.

**Labels for the trace in question.md:**

| Row | Label |
|---|---|
| A | It fails the 300 ms rule, so it is not a dwell example. |
| B | It is a fully observed 45-second dwell. |
| C | The timer stops at the 30-second idle limit, but attention may have ended at any point before that. Mask the row for dwell training, and count at most 30 seconds in the metric. Someone may read a long post without touching the screen, so track the masked share by length and raise the limit for long text if it is high. |
| D | It is censored at 20 seconds. The true dwell is at least 20 seconds. |
| E | Dwell is 70 seconds and the hide label is positive. The time does not count as qualified. |
| F | It was never viewed, so it is missing data and not a negative. |

**Is the label a threshold?** This is the reported follow-up. A threshold label is a good first model, because it is simple, stable and easy to calibrate. It has three weaknesses:

- It treats 31 seconds and 100 seconds as equal, and it creates a sharp jump at the cutoff.
- One global cutoff favors long posts and videos over short posts.
- It has no correct value for a view that was cut off before the threshold.

**The better label is a survival curve:** Split time into buckets that end at 2, 5, 15, 30, 60 and 120 seconds. For each bucket, predict the hazard, which is the probability that viewing ends in this bucket given that it reached the bucket.

- A fully observed view adds a "survived" example for each bucket it passed and an "ended" example for its last bucket.
- A censored view adds only the buckets that it passed completely.
- The survival curve is S(t_k) = (1 - h_1)(1 - h_2)...(1 - h_k).
- Expected dwell up to the 120-second cap is the area under S.

**Worked example:** Take hazards 0.5, 0.3, 0.4, 0.4, 0.5 and 0.6. The curve at the bucket ends is 0.5, 0.35, 0.21, 0.126, 0.063 and 0.0252. The trapezoid areas are 1.5, 1.275, 2.8, 2.52, 2.835 and 2.646. Expected capped dwell is about 13.6 seconds, and P(dwell > 15 s) is 0.21. The candidate's threshold label is one point on this curve.

**Two mistakes to avoid:**

- Independent "longer than t" heads that simply drop censored rows are biased downward. A long view has more chances to be cut off, so more long views get dropped. The hazard form fixes this when censoring does not depend on dwell after we account for the features.
- A model trained on log(1 + d) does not return expected seconds after exponentiation. For dwells of 1, 1 and 100 seconds the mean is 34. The exponential of the mean log, minus 1, is about 6.4.

**A simpler split:** For items that must be opened, define dwell as zero when the member does not open them. Expected dwell is then P(open) x E[time | open]. A post that is read inside the feed has no open event, so the view rule takes that role here.

**Fair comparison across formats:** Raw seconds reward length. Convert the prediction into a gain over the usual dwell for the same format, length bucket and device. Then mix this normalized gain with capped raw seconds, and tune the mix online.

### 2. Worthwhile time

- Show a short survey on a small random share of viewed posts, and ask whether the post was worth the member's time.
- Train a head for P(worthwhile | viewed, features) on those answers. Correct for uneven response with response-probability weights, because people who answer differ from people who do not.
- Survey labels are rare. The head shares the lower layers with the dense tasks, and it has a small tower of its own.
- Never use a survey answer or the realized dwell as an input. Neither exists at scoring time.

### 3. Features

| Group | Examples |
|---|---|
| Member | interest embedding, last 200 actions, language, usual dwell by format |
| Item | text and media embedding, format, length, age, quality score, smoothed hide rate |
| Author | past quality, topic mix, relation to the member |
| Pair | embedding match, past dwell on this author and topic, connection strength |
| Context | device, network speed, hour, session depth, items already seen |

- Counts are computed as of the request time and smoothed toward a group average.
- Sensitive traits are not inputs. Dwell on sensitive subjects, such as health, is not used to build interests.
- The ranking host logs the feature values it used. Training reads that log, so training and serving agree.

### 4. Model and baselines

Build these in order, and keep each one as a comparison:

1. **Current ranker:** It is the control.
2. **Threshold baseline:** Gradient-boosted trees predict P(dwell > a cutoff set per format and length bucket). This takes little work, and it tests whether dwell adds signal.
3. **Multi-task network:** This is the main proposal.

```text
 last 200 actions --> attention with the candidate as query --+
 member, author, context embeddings --------------------------+--> cross layers
 item content embedding, counts ------------------------------+         |
                                                                        v
                                                       shared experts with task gates
                                                                        |
       +------------+-------------+--------------+-------------+--------+
       v            v             v              v             v
  6 dwell       P(open)     P(contribute)  P(hide/report)  P(worthwhile)
  hazards
```

**Training:**

- The dense rows are viewed impressions, plus a separate head for P(viewed | position, context) on all shown items.
- The loss is a weighted sum of cross-entropies. Masks remove tasks whose label is missing or not mature.
- Task gates reduce conflict, for example between dwell and hides. Compare each task with its single-task model to find harm.
- A daily job continues from yesterday's weights. A weekly job retrains on 30 days and checks for drift.
- Calibrate each head on the latest full day. If negatives are kept at rate r, correct with p = p' / (p' + (1 - p') / r).

**Light ranker:** A small two-tower model with a few cross features learns to imitate the heavy score. Track how many of the heavy model's top 20 survive its cut to 200.

### 5. The ranking score

```text
score = w_d * G(expected capped dwell) * P(worthwhile)
      + w_c * P(contribute)
      + w_o * P(open)
      - w_n * P(hide or report)

G is increasing and flattens out, so the tenth extra second adds
less than the first.
```

- The product treats dwell and worth as independent once features are known. Check this on the survey sample by comparing the product with the measured share of worthwhile seconds.
- Items above a fixed P(hide or report) limit are removed, so high dwell cannot buy back a bad item.
- Tune the weights with small online tests. Offline data cannot set exchange rates between a comment and a second.
- Keep the weights in a versioned policy file. A change then needs a test and has a quick rollback.

**Reranking:** Build the page greedily with these rules:

- At most two posts from one author appear on a page.
- Similar posts are spaced apart, using embedding distance as a penalty.
- Posts that were already seen are dropped or pushed down.
- A few slots are reserved for exploration and new authors.

### 6. Exposure bias

- **Selection:** We observe outcomes only for shown items. Unshown items are unknown, and they never become negatives.
- **Position:** Position changes whether an item is viewed, and it also changes patience. Model P(viewed | position) separately. Give the dwell heads a small position input during training, and set it to one fixed value at serving.
- **Exploration:** On 1 percent of requests, randomize order within positions 5 to 15 and log the probability of the shown order. This gives clean data at a limited cost to members.
- **Reweighting:** Weight randomized data by 1 / probability, clip large weights, and report the effective sample size. Clipping lowers variance and adds some bias.
- **Limit:** Reweighting cannot help for items that had zero chance of being shown. Only exploration covers them.

### 7. Cold start and late feedback

- **New member:** Use onboarding topics, profile language, device and country with popular, diverse posts. Update the interest state after each session.
- **New post:** Use content and author features. Give each eligible new post a small number of exploration views, and stop early if hides are high.
- **Feature dropout:** Hide the ID and count features at random during training, so the model learns to work without them.
- **Late labels:** Dwell matures in minutes, while hides and surveys can take a day. Close the main training row after 24 hours. Send later answers as masked updates to their own heads.
- **Retention:** It arrives after weeks, so it is an experiment metric and not a row label.

### 8. Evaluation

**Offline, on a later time period:**

| Check | Metric |
|---|---|
| Dwell prediction | concordance index and error in capped mean seconds, both handling censored rows |
| Calibration | predicted against observed P(dwell > t) at each boundary |
| Ranking | NDCG with qualified dwell as gain, computed per request |
| Harm | AUC and calibration for hides and reports |
| Policy | clipped, self-normalized estimate on exploration traffic |
| Slices | format, length, language, new members, new posts, activity level |

Offline metrics decide what enters a test. They do not prove that members spend more time.

**Online test:**

- Randomize by member. Fix the primary metric, guardrail limits and duration before the start.
- Analyze every assigned member, including those who never came back.
- **Sample size:** Assume a standard deviation of 2 times the mean, and look for a 0.5 percent lift. With 80 percent power at the 5 percent level, n per arm = 16 x (2 / 0.005)^2 = 2.56M members.
- Pre-period adjustment that removes 40 percent of the variance lowers this to about 1.54M per arm.
- Run for 14 days, plot the effect by day since first exposure, and keep a 1 percent holdback for months.
- Members influence each other through posts and comments. Add a test randomized by network cluster, and measure creator outcomes there.

**Launch rule:** Launch when the interval for qualified minutes is above zero and no guardrail interval crosses its limit. If time rises while satisfaction or retention falls, do not launch.

### 9. Feedback loop and safety

- The safety filter runs before ranking and again on the final page, because a post's status can change.
- Watch topic and author concentration per member over time. A steady rise means that the loop is narrowing the feed.
- Compare the model on exploration traffic with the model on its own traffic. A growing gap shows that it is learning from its own choices.
- Reward the outcomes that authors cannot easily fake. Dwell can be inflated by padded text or slow reveals, so watch hides and survey scores by author.
- Give members a chronological view, a topic control and a hide button. Treat hides as strong evidence.

## **Trade-offs:**

| Choice | Alternative | Why this choice |
|---|---|---|
| Hazard buckets | One threshold | They keep more information and handle cut-off views, at the cost of six outputs. |
| Hazard buckets | Regression on log time | They fit odd shapes and give expected seconds directly. |
| Separate worthwhile head | Dwell alone | It separates welcome time from regretted time, but survey data is costly and sparse. |
| Weighted score | One end-to-end reward | Teams can read and adjust it. The weights need regular tuning. |
| Shared multi-task network | One model per task | It costs less to serve and helps rare labels, but tasks can harm each other. |
| Two ranking stages | Heavy model on all items | It costs one fifth as much, and it may drop a good item early. |
| 1 percent exploration | None | It costs some short-term time, and it keeps the training data honest. |
| Daily training | Continuous training | It is easier to check and roll back. Member state still updates within minutes. |

## **Failure modes and monitoring:**

| Failure | Effect | Response |
|---|---|---|
| Heavy ranker is slow or down | The page misses its deadline | Return the light ranker order after 90 ms and set fallback_used. |
| Member store is down | Personal features are missing | Use the cached state, then group averages. |
| New client changes the timer | Labels shift with no model change | Check dwell distribution by client version, and quarantine bad versions. |
| Event stream is late | Labels look short or missing | Hold the training job until the join rate recovers. |
| Feature differs between training and serving | Quality drops without errors | Recompute a sample of logged features and alert on differences. |
| Bad model release | Worse feed for many members | Use shadow, 1 percent canary, automatic rollback and the last good model. |
| Viral low-quality post | High dwell and many hides | Apply the hide limit within minutes through the item state. |

**Dashboards:**

- **Service:** p50 and p99 latency by stage, fallback rate, GPU use and error rate.
- **Data:** join rate, share of censored views, idle share, feature freshness and missing rate.
- **Model:** calibration by head and slice, score distribution and the light ranker's top-20 survival.
- **Product:** qualified minutes, hides, reports, survey score, retention, creator reach and concentration.

**Suggested alerts:** Page someone when fallback exceeds 1 percent for 5 minutes, or when p99 passes 300 ms for 10 minutes. Block training when the join rate drops 3 points below its weekly level.

## **Follow-ups:**

**1. What is the modeling label?** Start with a binary label, which is active dwell above a cutoff set per format and length. Then explain that the final label is a bucket sequence with a censoring flag. Expected capped dwell and any threshold probability both come from it.

**2. Why can long dwell be bad?** The member may be confused, angry or away from the phone. The idle rule removes the last case. The worthwhile head, the hide penalty and the cap handle the others.

**3. Item dwell rose but member time did not. Why?** Members probably replaced several short reads with one long read. Look at items viewed per session, sessions per member and time by format. Then lower the raw-seconds weight and give more weight to normalized gain and return visits.

**4. How do formats compete in one list?** Compare each prediction with the usual dwell for its format and length, then check calibration per format. Format diversity rules in reranking limit the remaining bias.

**5. How do you treat position bias for a duration?** Split it into P(viewed | position) and dwell given a view. Learn the position effect from the randomized slice, and score every candidate at the same fixed position.

**6. How do you keep the loop from narrowing the feed?** Keep exploration traffic, reserve slots for new authors, and track concentration per member. Judge new models on the randomized slice.

**7. The gain shrinks by week three. Do you launch?** Plot the effect by day since exposure for members who started on the same day. If it settles above zero with clean guardrails, launch on the settled value. If it is still falling, extend the test.

**Generic version with no dwell goal:** Ask for the objective first. The same architecture holds, and only the heads, weights and primary metric change.

## **What a strong answer shows at each level:**

These bars are this bank's judgment. They are not official LinkedIn criteria.

- **Mid level:** The candidate frames ranking as supervised learning, picks a threshold label, lists sensible features and names an A/B test. The two-stage path is clear.
- **Senior:** The candidate defines active time precisely, separates viewed from unshown items, and uses several tasks with calibration. Serving budgets, fallbacks and guardrails are concrete.
- **Staff:** The candidate questions dwell as a goal and links item, member and value levels. Censoring, exposure bias, weight setting, creator effects and the launch rule are all covered. The candidate also plans the order of delivery and says what evidence would stop the project.

**Delivery order for a Staff answer:**

1. Fix the client timer and the logs, because every later step depends on them.
2. Add a threshold dwell head to the current ranker and run a small test.
3. Add hazards, the survey head and exploration traffic.
4. Tune the weights under guardrails, and then improve retrieval for the same goal.

**Common mistakes:**

- Treating unshown items as negatives.
- Calling every short or interrupted view a zero.
- Optimizing raw seconds with no quality check.
- Claiming success from NDCG alone.
- Spending the hour on network layers and skipping the label.
