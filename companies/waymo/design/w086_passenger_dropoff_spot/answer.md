# w086 answer: Choose where the car stops to drop off a passenger

All traffic, timing and cost values below are the assumptions from `question.md` or are marked as guesses. They are not facts about Waymo.

**The answer in one paragraph:** The system works in three steps. It lists possible stopping poses along the curb. It removes every pose that breaks a law or a safety limit, and no score can bring one back. A learned model then orders the poses that remain. The model predicts the chance of a successful stop, the delay to traffic and the time to merge back, and an explicit cost in seconds combines them with the walk. It also predicts the rider's satisfaction, which I use to check the weights of that cost. The planner takes the best pose that it can reach, and it can still refuse. A rule-based order takes over when the model is missing or unsure.

## **Clarify:**

I would ask these questions first, and I would state a default if the interviewer has no preference.

1. **Ownership:** Who has the final word on the stop? I assume that the planner does, and that it reports every refusal with a reason.
2. **Time of decision:** Do we choose once or keep choosing? I assume a first choice before arrival and live updates until the car commits.
3. **Source of the rules:** Who maintains the parking rules by city and hour? I assume a map layer with versions and an owner.
4. **Rider input:** Can a rider ask for another place? I assume yes, but the request is checked by the same filters.
5. **Accessibility:** Is a need such as a wheelchair ramp a preference or a requirement? I assume that it is a requirement when the rider has declared it.
6. **Goal:** What does the business want to improve first? I assume fewer failed or repeated stops, at equal or better safety.

**ML framing:** This is ranking inside a feasible set. The query is one arrival, the items are poses, and the outcome is seen only for the pose that was used. So it is also a problem of learning from partial feedback.

## **Scale:**

### Step 1: candidates per arrival

```
poses per block face       = 100 m / 0.5 m           = 200
three blocks, one side     = 3 x 200                 = 600 poses
after the hard filters     = 10% (a guess)           = 60 poses
overlap of neighbors       = 5 m car / 0.5 m step    = 10 poses cover almost the same place
```

The short list must therefore contain different places. I take the best pose, drop every pose within 5 m of it, and repeat until I have 5.

### Step 2: compute

```
one tree model  = 500 trees x depth 6                = 3,000 node visits per pose
four outputs    = 4 x 3,000 x 60 poses               = 720,000 node visits
time            = 720,000 / 200M visits per s (guess) = 3.6 ms on one CPU core
```

Scoring all 600 poses would take ten times as long, or 36 ms. Filtering first is safer, and it is also cheaper.

### Step 3: how much history each place has

```
rides per month             = 100,000 x 30           = 3M
mean per destination        = 3M / 500,000           = 6 per month
```

Six stops spread over several curb positions say little about any single one. I shrink each local rate toward a wider average. Suppose the average success rate in the area is 0.90 and I give it the weight of 20 stops. A place with 3 successes in 4 stops then scores $(18 + 3) / (20 + 4) = 0.875$. The raw rate of 0.75 would punish it too hard for one failure.

### Step 4: the last-moment deadline

```
approach speed              = 5 m/s
travel during a 2 s replan  = 5 x 2                  = 10 m
comfortable stop            = 5^2 / (2 x 1.5)        = 8.3 m
nearest usable pose         = 10 + 8.3               = 18.3 m ahead
```

A replan can use only poses at least 18.3 m ahead, or about 37 grid steps. Every closer pose must be dropped, even if it has the best score. This assumes that the car keeps its speed for the full 2 seconds. If it eases off as soon as the place is blocked, closer poses stay reachable, and a faster replan helps in the same way.

## **API:**

```
rank_stops(trip_id, ego_state, time, max_results=5) -> StopList

StopList
  status: RANKED | RULE_DEFAULT | NONE_FEASIBLE
  model_version, rule_version, map_version, valid_until
  stops[]: pose, block_id, expected_cost_s, p_success,
           walk_s, traffic_delay_s, merge_s, checks_passed[]

report_outcome(trip_id, stop_id, result, reason)
  result: USED | REFUSED_BY_PLANNER | MOVED_AGAIN | RIDER_CHANGED
```

- `valid_until` is short, because a free curb can fill within seconds.
- `checks_passed` records each filter and its version, so that a reviewer can see why a pose was allowed.
- `report_outcome` runs for every trip, including refusals. Without it the model would see only its successes.

## **Data model:**

| Record | Main fields | Use |
|---|---|---|
| CurbSegment | segment id, geometry, rules by hour, entrance links, ramp, lighting, map version | Candidate list and legal filter |
| StopAttempt | trip id, pose, all offered poses, scores, chance of being chosen, result, reason | Training, bias correction and audit |
| CurbHistory | segment, time of week, success count, smoothed rate | Features |
| RiderSettings | preferred side, walking limit, declared access needs | Features and filters, with short access lists |
| ReviewCase | trip id, trigger, cause label, better pose, reviewer | Rare-case training and regression tests |

**Labels:**

- **Success:** The car used the pose and did not have to stop a second time, and the rider left without help.
- **Traffic delay:** This is the extra time lost by vehicles behind the stopped car, measured from tracks.
- **Merge time:** This is the wait before the car could rejoin the lane.
- **Satisfaction:** This is a rating of 4 or 5. Few riders answer and the unhappy ones may answer more often, so I treat it as a weak label and correct for the chance of answering.

**Features:**

- **Place:** These are walking distance to the door, side of the street, slope, lighting, curb ramp and distance to the next intersection.
- **History:** These are the smoothed success rate at this place for this time of week and the number of earlier stops.
- **Live scene:** These are free length, gap to parked cars, traffic flow, approaching cyclists and pedestrians on the sidewalk.
- **Rider:** These are the preferred side and the walking limit, and I use them only if the rider set them.

## **Architecture:**

```
 before arrival                                 near the curb
 [map + curb rules] ---+                        [cameras, LiDAR, radar]
 [smoothed history] ---+                                 |
                       v                                 v
               [candidate generator] ------> [hard filters: law, then safety]
                 every 0.5 m, plus                       |  feasible poses only
                 known good entrances                    v
                                              [learned model, 4 outputs]
                                                         |
                                              [calibration -> cost in seconds]
                                                         |
                                              [distinct top 5]  or  [rule default]
                                                         |
                                              [motion planner: reach, check, stop]
                                                         |
                                              refusal or success -> [outcome log]
                                                         |
                                   [review queue] -> [training set] -> [release gate]
```

1. About a minute before arrival, the system ranks places from the map and history.
2. When the sensors see the curb, the safety filters run with live data and the list is ranked again.
3. The choice changes only if a new pose is better by a clear margin, such as 5 seconds of cost. This stops the car from wavering.
4. The planner commits when it starts to brake. After that point only a refusal or a new hazard changes the plan.

## **Model and baseline:**

1. **Baseline:** Take the feasible pose with the shortest walk. Break ties by the larger gap to other cars. This rule is easy to explain, and it stays in the product as the fallback.
2. **Main model:** Use gradient-boosted trees with four outputs: success, traffic delay, merge time and satisfaction. Trees suit mixed tabular features and small data per place, and they are fast to inspect.
3. **Later model:** Add an embedding of the live scene if error review shows that the tabular features miss visible causes.

**The ranking objective:** I convert everything into seconds of expected cost.

$$
C = w \cdot \frac{d}{v} + (1 - p) \cdot F + D + M + B
$$

Here $d$ is the walk, $v = 1.3$ m/s is walking speed, $w$ is the rider's walking weight, $p$ is the chance of success, $F = 180$ s is the cost of a failed stop, and $D$ is the delay to traffic. $M$ is the time to merge back, and $B$ is a fixed penalty for poor light or for the side of the street that the rider did not want. The values of $v$, $w$, $F$ and $B$ are product choices that people can read and debate. The example in the question gives no value for $M$ and $B$, so the table sets both to 0.

| Candidate | Walk | Failure | Traffic | Cost at $w = 1$ | Cost at $w = 3$ |
|---|---|---|---|---|---|
| A, 10 m away | 7.7 s | 0.10 x 180 = 18.0 s | 20 s | 45.7 s | 61.1 s |
| B, 45 m away | 34.6 s | 0.03 x 180 = 5.4 s | 3 s | 43.0 s | 112.2 s |

A typical rider gets B, but only by 2.7 s, so I would call it close to a tie. A rider who walks with difficulty gets A by a wide margin.

**Where satisfaction goes:** A rating has no unit of seconds, and few riders answer, so it stays outside the sum. I use it as a test of the weights. If stops with a low cost do not get better ratings, then $w$, $F$ or $B$ is wrong.

**Why not train one score end to end?** A single learned score hides the trade between the rider and the street. Separate outputs let me calibrate each part, explain a choice and change a weight without training again.

## **Evaluation:**

**Offline:**

- **Prediction quality:** I report log loss and calibration for each output, on later weeks and on areas that were held out.
- **Walking distance:** I compare the mean and the 95th percentile with the rule.
- **Override rate:** I count how often a planner, a rider or support changed the choice.
- **Agreement with the rule:** I count how often the model and the rule pick the same place. This number shows where the model matters, and it does not show who is right. People review the cases in which the two disagree.
- **Replay value:** I estimate the result of a new policy from logged choices. I weight each ride by the new chance over the old chance of that choice, and I cap the weights because rare choices make them large.

**Online:**

- **Rider:** I track satisfaction on the 1 to 5 scale and support contacts at trip end.
- **Operation:** I track planner refusals, time spent looking for another place, and the rate of second pull-overs.
- **Safety:** I track hard brakes near the stop, conflicts with cyclists and doors, and any illegal stop. These are limits on a release, and a gain elsewhere cannot pay for a loss here.

## **Deep dives:**

### 1. Hard limits stay outside the score

Suppose the model scores a place at a hydrant at 0.95 and the best legal place at 0.70. With a penalty of 0.20, the illegal place still wins with 0.75. Any finite penalty can lose to a large enough advantage. So law and safety run before the model, and the model never sees a banned pose.

| Group | Examples | Missing data means |
|---|---|---|
| Law | No-stopping zone, hydrant, bus stop, crosswalk, rule by hour | Not allowed |
| Safety | Too close to an intersection, blocked view, too little free length, cyclist in the door path | Not allowed |
| Declared access need | No room for a ramp | Not allowed for this rider |
| Comfort and operations | Long walk, poor light, hard merge | Allowed, with a higher cost |

- The distance to keep from a hydrant or a crosswalk differs by place, so it lives in the rule layer and not in code.
- Live perception can add a ban, such as a temporary sign. It cannot remove a mapped ban without a map review.
- Hard filters can also be wrong. I use margins, I let the planner check again, and I audit a sample of allowed stops.

### 2. Calibrating the scores

Calibration means that among stops with a predicted success of 0.9, about 90% succeed.

**Temperature scaling:** For a raw score $z$, use $p = \sigma(z / T)$ and choose $T$ to minimize log loss on held-out rides. A raw score of 1.5 gives 0.82. With $T = 2$ it gives 0.68. One number cannot overfit much, but it can only make all scores softer or sharper.

**Isotonic regression:** Fit the best non-decreasing step function from score to outcome. Suppose four score groups of 100 rides have success rates of 0.50, 0.62, 0.58 and 0.80. The middle two are out of order, so the method pools them at 0.60. It is flexible, and it needs more data. I can fit it to the rate of ratings of 4 or 5, after I correct for who answers.

**What calibration changes:** Both methods keep the order of a single score, except that isotonic regression can create ties. So calibration does not fix a bad ranking. It matters here because I add several outputs into one cost, and because I compare the best cost with a threshold for the fallback.

**A common mistake:** A softmax over the candidates gives the chance that a pose is the best of the list. It does not give the chance that the stop succeeds. If every pose is bad, the softmax still sums to 1.

### 3. Learning from partial feedback

We see the result only where the car stopped. Old choices favored short walks, so the data hold few long ones. I do three things.

1. I log every offered pose and the chance that each one would be chosen.
2. I allow a small amount of random choice among feasible poses that are within 5 seconds of the best cost.
3. I weight rare choices up in training and in replay, and I cap the weights.

Suppose that 5% of rides choose evenly among the best pose and 4 others of similar cost. The best pose is then used with a chance of 0.96, and each other one with 0.01. A weight of 1 / 0.01 = 100 is noisy, so the cap matters.

### 4. Trying new candidate generators

I treat each way of proposing poses as one option of a multi-armed bandit. The options are the plain grid, poses near mapped entrances, and clusters of earlier good stops. Thompson sampling sends more rides to the option that looks better and keeps testing the others.

- Every option passes the same hard filters, so exploration never reaches an illegal or unsafe pose.
- Safety events stop an option at once. They are never part of the reward.
- A bandit splits traffic unevenly over time, so its simple averages can be biased. I use a fixed-split test for the final launch decision.

**Size of a test:** To see a drop in failed stops from 5.0% to 4.5% with 80% power and a 5% two-sided test, I need about 28,400 rides per group when both groups have the same size. If 5% of rides explore, that is 5,000 per day, and two new options get 2,500 each. The current generator keeps the other 95,000 rides, so its own noise hardly counts. Each new option then needs only about 13,900 rides, or about 6 days. A comparison of the two new options with each other needs the full 28,400 each, or about 11 days.

### 5. Rare cases and the review queue

1. **Triggers:** A planner refusal, a second pull-over, a rider change, a support call, or a low rating with a comment opens a case.
2. **Review:** If 2% of rides trigger, that is 2,000 cases per day. People review a sample of 200 and always review every safety case.
3. **Labels:** The reviewer picks a cause, such as construction, event, wrong entrance or blocked curb. The reviewer also marks a better pose in the recorded scene.
4. **Training:** I give the rare causes more weight and then calibrate again at natural rates.
5. **Regression set:** Each fixed failure becomes a replay test that every new version must pass.

Construction zones and special events also need a fast path. Operations staff can close a curb segment for the whole fleet, and the filter reads that change within minutes.

## **Trade-offs:**

| Choice | Benefit | Cost | My decision |
|---|---|---|---|
| Rules only or a learned model | Simple to explain | Weak at trading walk, traffic and success | Use rules for limits and a model for the order |
| One score or several outputs | Simple training | Hard to explain and tune | Use several outputs and a written cost |
| Trees or a neural scene model | Small data, fast, easy to inspect | Misses visual details | Start with trees |
| Fine or coarse grid | Finds tight places | More near-duplicates | Use 0.5 m and drop neighbors |
| Early or late choice | Smooth driving and rider notice | The curb may change | Choose early, then confirm with live data |
| More or less personalization | Better fit for the rider | Privacy and fairness risk | Keep three settings that the rider controls |

## **Failure modes and monitoring:**

| Failure | Signal | Response |
|---|---|---|
| The place fills at arrival | Live free length drops | Rank again among poses at least 18.3 m ahead |
| No feasible pose in the block | Status NONE_FEASIBLE | Use the next legal block and tell the rider the walk |
| Model or features are missing | Timeout or missing inputs | Use the shortest-walk rule and mark RULE_DEFAULT |
| Curb rules are out of date | Illegal stop reports, or signs that differ from the map | Ban the segment until a review |
| The entrance is wrong | Riders walk in another direction after the stop | Correct the entrance link |
| The choice changes back and forth | Changes per arrival | Raise the margin for switching |
| The model drifts | Calibration error by week and area | Fit the calibration again, then train again |

**Feedback loops:** The model sends cars to places with good history, and those places gain more history. New or quiet streets stay unknown. Smoothing and a little exploration reduce this effect. Many cars at one popular curb also make that curb worse, so the dispatcher must reserve curb space for each car.

**Safety:** The planner can refuse any pose. The learned part changes only the order of poses that already passed the filters. A new version runs silently beside the old one, then serves a few areas, and then grows.

## **Follow-ups:**

**1. Why not just write rules?** Rules are right for law and safety, and I keep them there. In the remaining set, a rule must trade a 35 m walk against a 7-point gain in success and 17 seconds of traffic delay. That trade changes with the place, the hour and the rider, and the data can estimate it. I would still launch the rule first. If the model does not reduce failed stops in a fixed-split test, I keep the rule.

**2. Should law and safety be penalties?** No. Deep dive 1 shows that a finite penalty can be outscored. A hard filter also gives an auditor a clear answer about why a stop was allowed.

**3. What if the place is taken at arrival?** The car already holds 5 distinct poses. It drops the ones that are blocked or closer than 18.3 m, checks the rest with live data and takes the best one. If none is left, it continues slowly in the lane and ranks the next block. It does not brake hard for a parking place.

**4. What if an oncoming vehicle blocks it?** I ask whether the block is short. The behavior predictor (w085) estimates when the place will clear. If waiting is legal and safe and takes only a few seconds, the car waits. Otherwise the planner refuses the pose, and the next one is used.

**5. What if the block has no legal place?** The system widens the search to the closest legal blocks and compares the walks. It tells the rider the distance and lets the rider choose between walking and one more loop. A rider with a declared access need gets a place that meets that need, even if it takes longer. If a time limit passes, human support joins the trip.

**6. How do the scores become meaningful?** Deep dive 2 covers temperature scaling and isotonic regression. The planner receives a success chance and a cost in seconds for each pose, so it can compare the second choice with the first.

**7. How do you handle rare cases?** A rider's unusual request becomes a new candidate that must pass the filters. Construction and events close curb segments. If the system is not sure, it uses the rule default. Deep dive 5 shows how these rides reach training.

**8. Which metrics do you use?** The evaluation section lists them. I would lead with the rate of second pull-overs, and I would hold safety events, illegal stops and refusals as limits.

**9. How do you explore without risk?** Deep dive 4 covers it. Exploration happens only after the filters, only among poses of similar cost, and never for a rider with a declared access need.

**10. How far do you personalize?** I store three settings: side of the street, walking limit and access needs. The rider sets them and can delete them. I do not infer a disability from behavior, because that is sensitive and can be wrong. I compare walking distance and failed stops across areas and across riders with access needs, since an average can hide a worse service for a group. The cost is that some useful patterns stay unused, and I accept that.

**11. Which system have you put into a safety-critical loop?** Answer this honestly with a system that you have worked on, and say so if you have none.

**Practice variant, pickup:** The rider is now outside and moving. The walk starts from the rider's position, which is uncertain, and the waiting time of the car becomes a cost. The legal limit on waiting may also differ from the limit on a short stop.

## **What a strong answer shows at each level:**

The report names L6 and warns that mixing law and safety into the ranker counts against a candidate there. The rest of this split is our judgment.

- **Mid level:** The candidate lists good features and proposes a ranker. They need a prompt to separate hard limits from preferences.
- **Senior:** The candidate draws generator, filter and ranker at once, calibrates the scores and gives a fallback for each failure.
- **Staff (L6):** The candidate also defends the use of ML against a rules-only view, writes the objective in units that others can debate, and handles the partial feedback. They name owners for the curb rules and the release limits.

**Suggested pace for 60 minutes:** Spend 5 minutes on questions, 10 on the three-step diagram, 10 on filters, 15 on the model and calibration, 10 on evaluation and exploration, and 10 on failures and your own experience.

**Common mistakes:** Candidates start with a neural network before they state the limits. They optimize walking distance alone. They read a softmax share as a success chance. They also promise exploration without saying what stays off limits.
