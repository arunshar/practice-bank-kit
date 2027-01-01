# w085 answer: Predict the behavior of road users from sensor and camera data

All scene sizes, fleet sizes and hardware speeds below are the assumptions from `question.md` or are marked as guesses. A measurement on the real car must replace each guess.

**The answer in one paragraph:** Perception turns LiDAR, radar and camera data into tracks. An attention encoder reads the tracks, the lane graph and the traffic lights. A decoder returns 6 possible futures for each road user, and each future has a probability and a covariance at every step. Training pulls only the closest future toward the logged path and teaches the probabilities with cross-entropy. I calibrate the probabilities and the covariances on held-out drives. Open-loop metrics guide daily work, and closed-loop simulation with the planner decides a release. The predictor runs at 10 Hz with a 99th percentile target of 50 ms and a simple fallback when it is late.

## **Clarify:**

I would ask these questions first, and I would state a default if the interviewer has no preference.

1. **Starting point:** Do I start from raw sensor data or from tracked objects? I assume tracked objects plus optional perception embeddings.
2. **Consumer:** What does the planner read? I assume that it scores many candidate ego paths and wants probabilities and covariances inside that cost.
3. **Horizon and rate:** I assume 8 seconds of future at 10 Hz, refreshed 10 times per second.
4. **Scope:** Does one model serve all classes? I assume one shared encoder with an output head for each class, because a pedestrian and a truck move very differently.
5. **Interaction:** Does the planner need the effect of its own action? I start with unconditional predictions and add conditioned ones for the few road users that interact with the ego car.
6. **Safety case:** What protects the car if the predictor is wrong? I assume that the planner keeps an independent short-range collision check that does not use the learned model.

**ML framing:** The task is conditional density estimation. Given the scene $x$, estimate $p(s_{1:T} \mid x)$ for each road user, where $s_t$ is the position at step $t$. The density has several peaks, so the output must represent several futures.

## **Scale:**

### Step 1: tokens and attention cost

```
agent tokens           = 128 agents x 11 samples            = 1,408
map tokens             = 512 polylines, one token each      = 512
full self-attention    = (1,408 + 512)^2                    = 3,686,400 pairs

factorized attention:
  over time            = 128 x 11^2                         = 15,488
  over agents          = 11 x 128^2                         = 180,224
  agents to map        = 1,408 x 512                        = 720,896
  sum                                                       = 916,608 pairs (4.0x fewer)
  with the 64 nearest polylines for each agent              = 285,824 pairs (12.9x fewer)
```

With width 256, I estimate about 4.0 GFLOP per layer for the last form. That counts the agent tokens only. It includes the attention scores, the projections of three attention blocks and one feed-forward block. Six layers cost about 24 GFLOP. A device that sustains 10 TFLOP/s, which is a guess, would finish in about 2.4 ms.

The choice of coordinate frame matters more. If I encode the whole scene again in the frame of each of the 128 agents, the cost becomes 128 times larger, or about 0.31 s. That breaks the 100 ms limit. I therefore encode the scene once and give each attention pair its relative position and heading.

### Step 2: output size

```
128 agents x 6 futures x 80 steps x 6 numbers x 4 bytes = 1,474,560 bytes = 1.47 MB per cycle
at 10 Hz                                                = 14.7 MB/s on the car
```

The 6 numbers are the mean in x and y, two standard deviations, one correlation and the heading.

### Step 3: latency budget

| Step | P99 budget |
|---|---|
| Build features from tracks, map and lights | 8 ms |
| Encoder | 20 ms |
| Decoder for all agents | 10 ms |
| Calibration, checks and time alignment | 5 ms |
| Publish to the planner | 2 ms |
| Margin | 5 ms |
| Total | 50 ms |

The other 50 ms of the cycle belongs to perception hand-off and planning.

### Step 4: data volume

```
frames per day    = 1,000 cars x 10 h x 3,600 s x 10 Hz = 360M frames
raw sensor data   = 36M seconds x 1 GB/s (a guess)      = 36 PB per day
track data        = 360M frames x 50 agents x 40 bytes  = 0.72 TB per day
```

The raw data cannot all leave the cars, but the tracks can. So the cars upload tracks for every drive and raw sensor data only for chosen events. Most of those 360M frames are easy driving, so the choice of examples matters more than the count.

## **API:**

```
predict(scene) -> PredictionSet
  scene:  timestamp, ego_state, tracks[128], map_version, signal_states, optional ego_plans[]

PredictionSet
  input_timestamp, model_version, map_version, status: FRESH | STALE | FALLBACK
  agents[]: track_id, class, unfamiliar_flag
            futures[6]: probability, mean_xy[80], sigma_xy[80], rho[80], heading[80]
  groups[]: track_ids, joint_futures[]        (only for interacting road users)
  conditioned[]: ego_plan_id, track_id, futures[6]
```

- `input_timestamp` lets the planner shift each prediction to its own clock.
- `status` tells the planner when to drive more carefully.
- Arrays have fixed sizes and a mask, so the network's compute time barely changes with traffic.
- The runtime draws no random samples. The same input and version return the same output, up to the numeric settings that I pin.

## **Data model:**

| Record | Main fields | Use |
|---|---|---|
| Scene | scene id, time, ego state, map version, light states | Input to training and replay |
| AgentTrack | scene id, track id, class, position, velocity, yaw, size, validity mask | History and label |
| ScenarioTag | scene id, tag such as unprotected turn, interaction score, tag source | Sampling and metric slices |
| Prediction | scene id, track id, model version, futures, latency | Online label join and drift checks |
| ModelVersion | weights, data snapshot, calibration tables, evaluation report, state | Release and rollback |

**Labels:** The future of every track is its own label, because the log shows what happened next. An offline tracker that can see both past and future frames produces cleaner tracks than the onboard tracker. I use the offline future as the label and the onboard history as the input, so that training sees the same noise as the car. Human reviewers check a sample and the rare classes.

**Features:**

- **Road user history:** This holds position, velocity, yaw, class, size and a mask for missed detections. All values use a local frame.
- **Map:** This holds lane centerlines with direction and connectivity, crosswalks, stop lines and speed limits.
- **Signals:** This holds the state of each traffic light, tied to the lanes that it controls.
- **Camera and LiDAR cues:** These are turn signals, brake lights, head direction, gestures and a compact perception embedding. Cameras add the most here, because tracks alone do not show intent.

**Splits:** I split by time and by drive, and I hold out whole areas. Two windows from one drive must never fall on both sides.

## **Architecture:**

```
 LiDAR, radar, cameras (aligned in time)
        |
 [perception]  detect, track, classify, intent cues
        |  tracks with covariance, about 10 Hz
 [feature builder] <--- [map graph + traffic lights]
        |  tokens: 1,408 agent + 512 map
 [scene encoder]  attention over time, agents and map
        |  one embedding per road user
 [decoder]  6 learned queries per road user
        |
        +--> probabilities + mean + covariance per step
        +--> joint futures for interacting groups
        +--> futures conditioned on an ego plan
        |
 [calibration + checks]  temperature, spread factors, unfamiliar flag
        |
 [motion planner]  expected cost over futures, plus an independent collision check
        |
 [on-car logger] -> [offline tracker] -> [mining] -> [training] -> [simulation gate] -> [release]
```

Every arrow on the car carries named data and has a time limit. Detection losses train perception, the trajectory loss below trains the encoder and decoder, and the two parts meet at the track interface.

## **Model and baseline:**

1. **Baseline 1:** This one assumes constant velocity and constant turn rate. It is often strong in the first second, and it becomes the runtime fallback.
2. **Baseline 2:** A path follower moves each vehicle along every lane that it can legally reach.
3. **Baseline 3:** A small recurrent network reads the same history and map and returns one path. It shows how much the several futures add.
4. **Main model:** This is the attention encoder above with a decoder of 6 learned queries. Cross-attention lets each query read the lanes and neighbors that matter to its future.

This design follows a known family. VectorNet encodes map lines and tracks as vectors. SceneTransformer encodes a whole scene once with attention split over time and agents. Wayformer studies where to fuse history, map and lights, and it found that simple early fusion works well. MultiPath classifies over fixed anchor paths and regresses offsets from them.

**Output head choice:** One Gaussian per step cannot represent "left or straight". Its best mean lies between the two paths, where the car will probably not go. I therefore pick several futures with probabilities, and I keep a covariance inside each one for the smaller spread.

## **Evaluation:**

**Offline, open loop:** The model predicts from a log and nothing reacts to it.

- **minADE and minFDE at K:** These are the average and final distance of the closest of K futures. They ignore the probabilities. Adding one more future to a set can lower them or leave them equal, and it can never raise them.
- **Miss rate:** This is the share of road users for which no future ends close enough to the truth.
- **Maneuver recall:** This is the share of turns, stops and yields for which some future with enough probability shows the same maneuver.
- **Probability quality:** I report the negative log-likelihood, calibration curves, and minFDE plus $(1 - p)^2$, where $p$ is the probability of the closest future.

For example, suppose the closest future ends 0.5 m from the truth and has a probability of 0.02. Its minFDE is an excellent 0.5, but the combined score is $0.5 + 0.98^2 = 1.46$. A model that ends 0.9 m away with probability 0.6 scores 1.06, and the planner would prefer it.

**Closed loop:** The planner drives in simulation with the new predictor. I measure simulated collisions, time-to-collision, intervention rate, hard braking and trip progress. This result decides a release, because a small error on a distant parked car costs nothing and a small error on a merging truck can cost a lot.

**Slices:** I report each metric by class, horizon, speed, distance, occlusion, night, rain, construction and interaction tag. Pedestrians and cyclists each hold a veto.

**Online:** The car logs each prediction. The true path arrives a few seconds later, so the system scores itself on every drive. I track interventions linked to prediction errors, calibration, latency and the fallback rate.

## **Deep dives:**

### 1. The trajectory loss

**Why plain squared error fails:** The minimizer of $\mathbb{E}\lVert s - f(x) \rVert^2$ is $f(x) = \mathbb{E}[s \mid x]$. If a car ends at 0 m or at +4 m to the side with equal chance, the best single answer is +2 m. That point can be a median or an oncoming lane.

**Start from a mixture:** Let future $k$ have probability $\pi_k$, mean $\mu_{k,t}$ and covariance $\Sigma_{k,t}$.

$$
p(s_{1:T} \mid x) = \sum_{k} \pi_k \prod_{t} \mathcal{N}(s_t \mid \mu_{k,t}, \Sigma_{k,t}), \qquad
r_k = \frac{\pi_k \prod_t \mathcal{N}_{k,t}}{\sum_j \pi_j \prod_t \mathcal{N}_{j,t}}
$$

The product over $t$ assumes that the errors at different steps are independent once the future is chosen. The exact loss is $L = -\log p(s_{1:T} \mid x)$. With logits $z_k$ behind $\pi_k$, its gradients are:

$$
\frac{\partial L}{\partial \mu_{k,t}} = -\,r_k\, \Sigma_{k,t}^{-1} (s_t - \mu_{k,t}), \qquad
\frac{\partial L}{\partial z_k} = \pi_k - r_k
$$

**Make the assignment hard:** Let $k^*$ be the future that is closest to the true path. Set $r_{k^*} = 1$ and the others to 0.

$$
L_{\text{closest}} = -\log \pi_{k^*} - \sum_t \log \mathcal{N}(s_t \mid \mu_{k^*,t}, \Sigma_{k^*,t})
$$

The first term is cross-entropy on the probabilities. The second is regression on the winner only, so this is the winner-take-all loss. A sum of positive terms is at least as large as any one of them, so $L_{\text{closest}} \ge L$. The hard loss is an upper bound on the exact one.

**What I checked:** I ran a toy version with 4,000 samples at 0 m or 4 m and noise of 0.2 m. A single mean landed at 2.00 m with an error of 2.01 m. Two futures that started at 1 m and 3 m moved to about 0 m and 4 m. When the second future started at 30 m, it never won a sample and never moved. The first future then drifted near the average again.

**Fixes for futures that never win:**

- Start from anchors, such as clusters of real paths, and assign the winner by the nearest anchor.
- Update the best few futures early in training and shrink that number to one later.
- Use the soft responsibilities $r_k$ for the first epochs.

**Numerical care:** Predict log standard deviations with a floor, because the Gaussian term can otherwise go to minus infinity on a parked car. Weight classes and horizons so that parked cars do not dominate.

### 2. Two kinds of uncertainty

| | From the world (aleatoric) | From the model (epistemic) |
|---|---|---|
| Source | Sensor noise and the free choice of people | Too little training data of this kind |
| Does more data of the same kind reduce it? | No | Yes |
| Estimate | Probabilities and covariances in the output | Disagreement among several trained models, or dropout at test time |
| Cost on the car | Almost none | M full passes for M models |
| Main user | The planner, in every cycle | Data mining and review offline |

For one scalar output and an ensemble of models $m$, the total variance splits as follows:

$$
\mathrm{Var}[y] = \underbrace{\mathbb{E}_m[\sigma_m^2]}_{\text{from the world}} + \underbrace{\mathrm{Var}_m[\mu_m]}_{\text{from the model}}
$$

Five models would cost five times the encoder and decoder time. I therefore run the ensemble offline. On the car I keep one cheap signal, which is a small head trained to predict the ensemble's disagreement. It sets `unfamiliar_flag`, and the planner then adds distance and lowers speed.

**Futures do not line up across models:** Future 1 of one model may be future 4 of another. I compare the full densities, or I match futures by distance first.

### 3. Calibration

**Probabilities:** I fit a temperature on held-out drives, by class and horizon when data allow. I then check that futures given 30% happen about 30% of the time.

**Covariances:** For a correct two-dimensional Gaussian, the squared scaled distance $d^2 = (s-\mu)^\top \Sigma^{-1} (s-\mu)$ follows a chi-square law with 2 degrees of freedom. The 90% ellipse is $d^2 \le 4.605$. Suppose that ellipse holds only 80% of the true points, and that only the scale is wrong. Then

$$
e^{-4.605/(2c^2)} = 0.20 \;\Rightarrow\; c^2 = \frac{4.605}{2 \ln 5} = 1.43 \;\Rightarrow\; c = 1.20
$$

So I multiply each standard deviation by 1.20 for that class and horizon.

**Two traps:**

- Coverage measured only on the closest future is too optimistic, because the truth chose that future. I also check the coverage of the full mixture.
- The covariances are per step. Errors at neighboring steps are strongly related, so the planner must not multiply per-step collision chances as if they were independent.

### 4. Rare cases and labels

**Where they come from:**

1. **Large error:** I compare each old prediction with what happened, and I keep the cases with a high loss.
2. **Model disagreement:** The offline ensemble marks scenes that the model does not know.
3. **Interventions and hard brakes:** These events are few, and each one gets a human review.
4. **Simulation:** I change the timing or speed of a logged agent until the planner nearly fails, and I keep the cases that stay realistic.
5. **Scene tags:** I count conflicting paths in a scene and sample more from the dense ones.

A high error can also come from a bad label, such as two swapped tracks. A quick filter on impossible accelerations removes many of these before people look.

**Automatic interaction labels:** If two paths cross and the second road user reaches the crossing point within a few seconds of the first, the pair interacts. The rule marks the first one as the leader and the other as the one that yielded. It labels many scenes cheaply, and a human check on a sample measures its error rate. People label what the rule cannot see, such as a wave of the hand, the reason for a stop, or a pedestrian who decided not to cross.

**Sampling changes the probabilities:** If I show the model 20 times more jaywalking, it will expect too much jaywalking. I correct this with loss weights, or I calibrate again on drives sampled at their natural rate.

### 5. Predictions that depend on the ego plan

The planner asks, "If I go now, will the oncoming car slow down?" The model must estimate $p(s \mid x, \text{ego does } a)$. I encode the scene once and run only the decoder for each ego plan. With 50 plans and 8 interacting road users, that is 400 small decoder calls in one batch.

**The trap is cause and effect:** In a log, the ego car braked because a pedestrian stepped out. A model that reads the ego future may learn that ego braking makes pedestrians cross. I reduce this with three steps. I condition on short plan segments, I add simulated scenes with randomized ego actions, and I test the model on cases in which the ego action really changed.

**Joint futures:** Separate predictions can put two cars in the same gap. Eight road users with 6 futures each have $6^8 = 1{,}679{,}616$ combinations, so I cannot list them. I let one decoder query describe a whole group, and I return a few joint futures for it.

### 6. Training stages and the closed loop

1. **Imitation:** Train on logged futures with the loss above.
2. **Closed-loop fine-tuning:** Let the model drive the other road users in simulation with the planner in the loop. It then sees states that its own errors created, and it learns to recover from them.
3. **Conditioned prediction:** Add the ego plan as an input and train on simulated and logged interactions.

The second stage matters because small errors add up. In the standard analysis of imitation, the worst-case extra cost grows with the square of the horizon. Training on the states that the learned policy visits can bring this close to linear growth, under that analysis's assumptions. My decoder returns all 80 steps at once, so errors do not feed back inside one prediction. They do feed back when the planner acts on a prediction and changes the scene.

### 7. From simulation to the road

I trust a simulator for this model only after it passes three tests.

1. **Replay test:** I rebuild real scenes and compare the simulated outcome with the real one.
2. **Ranking test:** I take past releases with known road results. The simulator should rank them in the same order.
3. **Realism test:** I compare the distributions of speed, acceleration, gap and yielding time between simulated and real agents. A classifier that easily separates the two shows a gap that I must close.

I also train one model with simulated data and one without it, and I score both on real held-out drives. If the simulated data help only in simulation, I do not use them.

## **Trade-offs:**

| Choice | Benefit | Cost | My decision |
|---|---|---|---|
| Tracks or raw sensor input | Easy to test and replay | Loses cues and inherits tracking errors | Use tracks plus a small perception embedding |
| One frame for the scene or one per agent | Scene is encoded once | Harder to learn without relative positions | Use one scene pass with relative positions |
| Fixed anchors or learned queries | Stable training | Anchors miss unusual paths | Use learned queries that start from anchors |
| Few or many futures | Small output | Misses rare maneuvers | Return 6, and train with more before merging similar ones |
| Ensemble on the car or offline | Best view of model uncertainty | M times the compute | Keep it offline, with a small distilled head on the car |
| Separate or joint futures | Simple and fast | Can conflict with each other | Use joint futures only for interacting groups |
| Long or short history | More context | More tokens | Start with 1 second and test longer history offline |

## **Failure modes and monitoring:**

| Failure | Signal | Response |
|---|---|---|
| A prediction is late | P99 latency rises | Shift the last result forward in time, widen its spread and mark it STALE |
| Several late cycles in a row | Count of STALE results | Use constant velocity with wide spread, mark it FALLBACK, and let the planner slow down |
| Perception misses a road user | Object appears suddenly at close range | Predict possible hidden road users behind occlusions, and keep the planner's own collision check |
| A track ID changes | History resets to one sample | Use the mask and widen the spread |
| The likeliest future flips every cycle | Flip rate per track | Match futures with the last cycle and penalize needless flips in training |
| The map is out of date | Many cars leave the mapped lanes | Lower the trust in map tokens and report the change |
| Calibration drifts | Share of truths outside the 90% ellipse rises | Refit the calibration, then look for the cause |
| A bad release | Closed-loop safety or a class slice gets worse | Roll back to the last version |

**Feedback loops:** The ego car changes how others behave, and the next model learns from those logs. A timid car is cut off often, so the model learns that people cut in. I log the planner version with each scene, and I keep a fixed evaluation set from human driving. The mining step also finds only cases that the current system can see. So an offline detector and the intervention reports must add the missed ones.

**Safety:** The learned model never removes a safety rule. The planner keeps a short-range check based on how far each road user could possibly move. A release needs the offline gate, the closed-loop gate, a silent run on real cars, and then a small supervised rollout.

## **Follow-ups:**

**1. How do you derive the loss?** Deep dive 1 gives the steps. Say that squared error returns the average of the futures, write the mixture, show the responsibility $r_k$, and then make it hard.

**2. Which uncertainty is which?** Deep dive 2 gives the table. The planner uses the probabilities and covariances in each cycle. The disagreement among models is mainly for finding data, because it costs several passes.

**3. How do you calibrate?** Deep dive 3 covers temperature for the probabilities and a spread factor for the covariances. Both are fit on held-out drives and checked by class and horizon.

**4. How do you measure coverage of the futures?** I use minFDE at K and the miss rate at the same K, and I add maneuver recall. I compare models only at equal K. I also report a score that includes the probability, because a correct future with 2% probability gives the planner little help.

**5. Why read lines and agents directly and not a rendered image?** A 150 m square at 0.2 m per pixel has 750 x 750 = 562,500 pixels. Most of them are empty. The vector form here has 1,920 tokens. Rendering also blurs small offsets, turns history into image channels, and needs many layers to connect distant road users. Attention between road users connects distant ones in a single layer. The VectorNet abstract reports similar or better accuracy than a rendered baseline with over 70% fewer parameters. Read the paper again before you quote that figure. A rendered grid still helps for hidden areas and for objects that perception did not track.

**6. How do you find rare cases and label interactions?** Deep dive 4 lists five sources. Crossing paths and arrival times give automatic labels, and people label gestures and reasons.

**7. What breaks in the closed loop?** The model meets states that the logs never held. The planner also reacts to the model, which changes the data. I fine-tune with simulated rollouts and decide releases with closed-loop metrics.

**8. Which metrics for which decision?** Open-loop metrics are cheap and stable, so I use them to compare daily experiments. Closed-loop safety decides the release. If the two disagree, I trust the closed loop after I have checked the simulator on those scenes.

**9. The P99 is over budget. What do you change?** First I profile, because the cause may be feature building or a busy device. Then I act in this order: limit attention to the nearest lanes, cap the number of road users by relevance, cache the map encoding, and run the model in lower precision. Shorter history comes next. I check calibration again after each change, since lower precision can shift small probabilities. Larger batches help only inside one cycle, and waiting for more work would add delay.

**10. How do you detect drift?** Online, the truth arrives 8 seconds after each prediction, so each car can count how often it falls outside the 90% ellipse. The expected share is 10%. With 10,000 independent checks the standard error is 0.3 points, so a share of 11% is already 3.3 standard errors away. Neighboring checks are related, so I count drives and not frames. Offline, I rerun fixed scenes for each new version, which finds changes in the model. The online check finds changes in the world.

**11. How do you know the simulator helps on the road?** Deep dive 7 gives the three tests and the comparison with and without simulated data.

**Variant, emerging danger:** I add a head that predicts the chance of a conflict in the next few seconds. Labels come from hard brakes, near misses and interventions. An intervention hides what would have happened, so I continue the scene in simulation without it. Danger is rare, so I report recall at a fixed number of false alarms per hour, and I never report plain accuracy.

**Variant, predictions that depend on the ego plan:** Deep dive 5 covers it. The key risk is learning a correlation from logs and reading it as an effect of the ego action.

## **What a strong answer shows at each level:**

The source does not show a scoring sheet. The split below is our judgment.

- **Mid level:** The candidate draws the path from sensors to planner, chooses an attention encoder and explains why one average path is dangerous. They need prompts for calibration and latency.
- **Senior:** The candidate derives the loss, separates the two kinds of uncertainty, and gives a latency budget with a fallback. They split open-loop from closed-loop metrics without being asked.
- **Staff:** The candidate also treats the planner contract as the main design object. They raise joint futures, cause and effect in conditioned predictions, label bias from mining, and a real test of the simulator. They say what evidence would stop a release.

**Suggested pace for 60 minutes:** Spend 5 minutes on questions, 10 on the contract and the diagram, 10 on the model, 15 on the loss and uncertainty, 10 on data and evaluation, and 10 on follow-ups.

**Common mistakes:** Candidates spend 20 minutes on the encoder and never say what the planner reads. They report minADE and skip the probabilities. They call the covariance "model uncertainty". They also claim that simulation solves rare cases and do not say how they would check it.
