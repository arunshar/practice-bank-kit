# q047: Classify every game into a genre, starting from nothing, answer

**Short answer:** Write a labeling guide, then buy a small trusted test set before any modeling. Create a large noisy training set from a language model, creator hints and simple rules, and correct it with human labels. Train a small fusion model on frozen text, image, structure and behavior features. Let it abstain when it is unsure. Publish versioned probabilities, so each consumer can choose its own threshold.

**Plan for 60 minutes:** Spend 6 minutes on questions, 5 on scale, 5 on the API and data, 8 on the diagram, 12 on labels, 10 on the model, 7 on evaluation, and 7 on refresh and downstream use.

The source gives only a summary. Every number below is an assumption or a target, so say so in the room.

**Clarify:**

| Question to ask | Choice used here |
|---|---|
| Who uses the genre? | Search filters, browse pages, recommendations, analytics and creators use it. |
| Can a game have several genres? | It has one primary genre and up to two secondary genres. |
| How large is the taxonomy? | It has 15 genres and 60 subgenres. |
| How large is the catalog? | It has 10 million public games, and 2 million were played in the last 30 days. |
| How fast must a new game be labeled? | A first prediction arrives within one hour. |
| Which mistake costs more? | A wrong visible label costs more than a missing one. |
| Do any hints exist? | Creators suggest a genre, but the hint is noisy. |

**Framing:** The product goal is to help players find games that they enjoy. The ML task is hierarchical classification with an option to abstain. The input is one game at one point in time. The output is a probability for each genre and subgenre.

**Non-goals:** Age ratings, content moderation and the ranking model are separate systems.

**Scale:**

- **Backfill, images:** 10M games x 6 images = 60M images. At 500 images per second per GPU, this takes 120,000 seconds, or about 33 GPU hours.
- **Backfill, text:** 10M descriptions at 1,000 per second take 10,000 seconds, or about 2.8 GPU hours.
- **Daily change:** 20K new games + 100K updates = 120K games. This is 720K images, or 24 minutes on one GPU.
- **Embedding storage:** 512 text values + 512 image values = 1,024 values. At 2 bytes each, this is about 2 KB per game and 20.5 GB for the catalog.
- **Label storage:** 10M records x 200 bytes = 2 GB. Every serving machine can hold a full copy.
- **Read load:** 50K home page requests per second x 500 candidates = 25M lookups per second. This is too many remote calls, so rankers read a local copy.
- **Human labels before launch:** The trusted set has 4,500 games x 3 people = 13,500 labels. The training set has 12,000 games, and 20% get a second label, which makes 14,400 labels. At 2 minutes each, 27,900 labels take 930 hours. The pilot adds 600 labels and 20 hours, so 50 of the 1,000 hours remain for expert decisions.
- **Language model labels:** 500K games x 2,000 tokens = 1 billion tokens. At an assumed $1 per million tokens, this costs $1,000. The full catalog would cost $20,000 per pass.

The numbers show that compute is cheap here. Trusted labels are the scarce resource, so the design spends most of its care on them.

**API:**

```text
GET  /v1/games/{id}/genre?taxonomy_version=1
POST /v1/games/genre:batchGet        {game_ids: [...]}      up to 500 ids
POST /v1/games/{id}/genre-appeals    {requested, reason}    creator only
PUT  /v1/games/{id}/genre-override   {primary, reason}      reviewer only

topic  game.published, game.updated      input events
topic  genre.changed                     {game_id, old, new, versions, ts}
table  genre_snapshot/date=...           full daily copy for analytics and rankers
```

The response holds the primary genre, the secondary genres, the full probability vector, a status and the versions. The status is `confident`, `low_confidence`, `unclassified` or `human_verified`.

**Data model:**

| Table | Key | Main fields |
|---|---|---|
| `taxonomy` | version, genre_id | parent_id, name, definition, examples |
| `game_content` | game_id, content_hash | title, description, language, image refs, structure counts |
| `game_features` | game_id, feature_version, as_of | embeddings, behavior totals, mask of missing inputs |
| `weak_votes` | game_id, source_id, content_hash | genre or abstain, source version |
| `human_labels` | game_id, annotator_id, content_hash | primary, secondary, guide version, sampling probability |
| `predictions` | game_id, model_version, content_hash | probabilities, status, created_at |
| `published_genre` | game_id, taxonomy_version | primary, secondary, source, expires_at |

- **Point in time:** Every label stores the content hash that the annotator saw. A label for an old version of a game must never train against new features.
- **Sampling probability:** Each human label stores the chance that its game was picked. Evaluation needs this number to undo the sampling.

**Architecture:**

```text
 publish / update events          play logs (daily totals)
          |                               |
          v                               v
 +------------------+            +------------------+
 | content features |            | behavior features|
 | text, image,     |            | session length,  |
 | structure        |            | co-play vectors  |
 +--------+---------+            +---------+--------+
          |                                |
          +---------> feature store <------+
                      |          |
        training path |          | scoring path
                      v          v
 weak sources --> label model   scorer --> calibrate --> decide
 human labels --------|          ^                         |
                      v          |            +------------+-----------+
                 train + gate ---+            |            |           |
                      |                   confident    uncertain   conflict
                 model registry               |            |           |
                                              v            v           v
                                       published_genre  mark low   review queue
                                              |         confidence     |
                       +----------------------+                        |
                       v          v           v                        |
                    search    rankers    analytics      human_labels <-+
```

**Walk through one game:** Game B is published, and an event starts the content features. The scorer runs within the hour with the behavior inputs marked as missing. The model gives Tycoon 0.78, which is under the threshold of 0.85, so the status is `low_confidence`. After three days, long sessions and co-play with other tycoon games arrive. The score rises to 0.91, the label becomes confident, and a `genre.changed` event goes out.

**Labels:**

1. **Guide:** Write one page per genre with a definition, clear examples and near misses. The rule for the primary genre is the activity that fills most of the play time.
2. **Pilot:** Three people label the same 200 games. Measure Krippendorff's alpha, which is agreement corrected for chance. If it is under about 0.7, fix the guide or merge genres before buying more labels.
3. **Trusted set:** Label 4,500 games with three people each, and let an expert settle conflicts. Lock 3,000 as the test set, and use 1,500 for calibration and thresholds.
4. **Weak labels:** Label 500,000 games with several noisy sources, and combine the votes. Deep dive 1 covers this step.
5. **Training labels:** Give 12,000 games a direct human label. Pick half at random within strata. Pick the other half where the sources disagree or the model is unsure.

**Features:**

| Group | Examples | Weak point |
|---|---|---|
| Text | multilingual embedding of title and description | It can be empty or stuffed with keywords. |
| Image | embeddings of the icon and thumbnails, averaged | It can be clickbait. |
| Structure | counts of vehicles, tools, checkpoints, shops and terrain | Copied templates look alike. |
| Behavior | session length, return rate, server size, co-play vector | It is missing for new games. |
| Context | device mix, age of the game, language | It is a weak signal and can add bias. |

- **Co-play vector:** Games played by the same people get similar vectors, as words do in word2vec. Use a game only after it has at least 100 distinct players.
- **Creator hint:** The hint is one voter for weak labels. It is not a model input, because the student would learn to copy it.

**Model and baseline:**

- **Baseline 0:** Publish the creator hint, with keywords as the fallback. Every later model must beat this.
- **Baseline 1:** Ask a language model for a zero-shot genre from the title, description and thumbnails.
- **Baseline 2:** Join the frozen embeddings and the counts, then train logistic regression or gradient boosted trees.
- **Target model:** Train a gated fusion network on the frozen embeddings. Deep dive 2 describes it.

I would launch baseline 2 if it passes the gate. The fusion network has to earn its place with a measured gain, mainly on games with missing inputs.

**Offline metrics:**

- **Play-weighted accuracy:** This is the chance that a minute of play has the right primary genre. It reflects what players see.
- **Macro F1:** This averages F1 over genres, so rare genres count as much as common ones.
- **Precision at coverage:** This is the precision among confident labels, reported with the share of games that receive one.
- **Calibration error:** Predictions near 0.9 should be right about 90% of the time.
- **Slices:** Report results by language, play tier, game age and missing input.
- **Human ceiling:** Compare the model with the agreement between one person and the expert decision.

**Worked example of weighting:** Suppose the test set holds 1,000 of the top 50,000 games and 2,000 of the other 9.95 million. Accuracy is 92% on the first part and 74% on the second.

```text
plain test average    (920 + 1480) / 3000        = 80.0%
catalog-weighted      0.005 x 92% + 0.995 x 74%  = 74.1%
play-weighted         0.95  x 92% + 0.05  x 74%  = 91.1%
```

The plain average describes neither the catalog nor the players, so I report the two weighted numbers. The play-weighted line assumes that accuracy inside each part does not depend on play time. If it does, I also weight each game inside its part by its play time.

**How precise the test is:** With 3,000 games over 15 genres, each genre has about 200 games. If precision is 85%, the 95% margin is 1.96 x sqrt(0.85 x 0.15 / 200) = 4.9 points. A subgenre has only about 50 games, and the margin is 9.9 points. The weights widen both margins. I would therefore gate on genres and only watch subgenres.

**Launch gate:** These are example targets. Play-weighted accuracy is at least 90%, macro F1 is at least 0.80, and confident labels reach 90% precision. No genre falls below 75% precision, and the model beats baselines 0 and 1.

**Online metrics:**

- **Primary:** Measure qualified plays per user from search and browse. A qualified play lasts at least 5 minutes.
- **Guardrails:** Watch overall play time, seven-day return rate, page latency, appeal rate and the traffic share of small creators.
- **Tests:** Run one user-level A/B test on browse and search with the new labels. Run another that adds the genre vector to the ranker.
- **Limit of the test:** A user-level test shows the effect on players. It cannot show how creators react to new labels, so watch creators over a longer period.

**Serving:** Scoring is a batch and event job, because a genre changes slowly. The published table is copied to the serving machines once a day, and `genre.changed` events patch the copies between snapshots. If the scorer is down, consumers keep the last published label.

**Deep dives:**

**Deep dive 1, labels from zero:**

Each weak source votes for a genre or abstains.

| Source | What it reads | Typical error |
|---|---|---|
| Creator hint | the creator's choice | It may be careless or chosen to win traffic. |
| Keyword rules | title and description | "Not a tycoon" contains "tycoon". |
| Language model | text and thumbnails | It trusts clickbait and drifts between versions. |
| Structure rules | checkpoints, plots, vehicles | It misses unusual builds. |
| Co-play neighbors | genres of trusted neighbors | It needs plays and copies popular genres. |

A label model turns the votes into one soft label. A simple version estimates the accuracy `a` of each source on human-labeled games that are outside the test set. It then assumes that sources err independently, that they spread their errors evenly, and that all genres are equally likely before any vote. With K = 15 genres, a vote multiplies the odds of its genre by `a x (K - 1) / (1 - a)`.

```text
source           accuracy   factor
language model   0.85       0.85 x 14 / 0.15 = 79.3
keyword rules    0.75       0.75 x 14 / 0.25 = 42.0
co-play          0.70       0.70 x 14 / 0.30 = 32.7
creator hint     0.60       0.60 x 14 / 0.40 = 21.0

case 1: language model and co-play say Obby, creator says Simulation
  Obby = 79.3 x 32.7 = 2,592   Simulation = 21   13 other genres = 1 each
  P(Obby) = 2,592 / (2,592 + 21 + 13) = 0.987

case 2: keywords and creator say Simulation, language model says Obby
  Simulation = 42 x 21 = 882   Obby = 79.3       13 other genres = 1 each
  P(Simulation) = 882 / (882 + 79.3 + 13) = 0.905
```

Case 2 shows the danger. The creator wrote the title and also chose the hint, so these two votes are not independent. The formula counts one opinion twice. I would group sources that share an input, let each group cast one vote, and check the result on human labels.

- **Sampling:** Embed all games and cluster them. Sample across clusters, play tiers and languages, so rare genres appear. For a rare genre, search near known examples to find more.
- **Test set safety:** Test games never tune prompts, rules or source accuracies. Otherwise the test score only shows how well we copied it.
- **Mixing labels:** Human labels get a weight of 1.0, and weak labels start at 0.2. The weight is chosen on the development data.

**Deep dive 2, the fusion model:**

```text
text  (512)  -> linear 256 --+
image (512)  -> linear 256 --+--> gate weights over    --> genre head     (15)
struct (100) -> linear 256 --+    the inputs present   --> subgenre head  (60)
behavior(128)-> linear 256 --+    then weighted sum    --> secondary head (15)
mask of present inputs ------+
```

- **Gate:** The network gives each present input a weight, and a softmax makes the weights sum to 1. A missing input gets no weight.
- **Input dropout:** During training, hide each input at random and hide behavior more often. This teaches the model to handle a new game, which has no behavior data.
- **Hierarchy:** The subgenre head predicts the child given its parent. The final subgenre score is `P(parent) x P(child | parent)`, so the two levels never contradict each other.
- **Loss:** The formula below uses soft label `q`, prediction `p`, sample weight `w` and secondary tags `t`. Drop the second term when the subgenre is unknown.

```text
L = sum_i w_i x [ CE(q_genre, p_genre) + CE(q_sub, p_sub | parent)
                  + 0.5 x BCE(t_secondary, p_secondary) ]
```

- **Imbalance:** Start with the natural class mix and set a threshold for each genre. Try class weights only if rare genres still have poor recall, because weights distort the probabilities.
- **Splits:** Keep all games of one creator on the same side of the split. Do the same for near copies, because the platform has many clones. Also keep a later month as a time test.
- **Frozen encoders:** With 12,000 human labels, frozen encoders are cheap and hard to overfit. Fine-tune an encoder only when the error analysis shows that its features are the limit.
- **Calibration:** Fit one temperature for each head on the 1,500 calibration games. Do it separately for games with and without behavior data. Then choose a threshold for each genre that meets the precision target.
- **Low support:** The calibration set has about 100 games per genre. Pool rare genres or label more of them before trusting their thresholds.

**Deep dive 3, refresh and stable labels:**

| Job | Cadence | Reason |
|---|---|---|
| Content scoring | on publish, or when the content hash changes | The game itself changed. |
| Behavior scoring | days 1, 3, 7 and 28, then weekly while active | Early play data is thin. |
| Human labels | 1,000 per week, about 33 hours in total | They feed training, the test set refresh, the review queue and drift checks. |
| Head training | monthly, or sooner when drift is found | Styles and trends change. |
| Test set refresh | 300 new games per month, or 900 of the labels above | An old test set stops matching the catalog. |
| Encoder upgrade | about twice a year | It needs a full backfill and a new model. |

- **Stability rule:** A confident label changes only when the new genre leads the old one by 0.15 in two runs in a row. A major content update skips the wait. This stops a game from jumping between browse pages.
- **Versions:** An embedding from one encoder version must only meet a model trained on that version. The registry stores the two together.
- **New genre:** Publish taxonomy version 2 beside version 1. Relabel only the affected parents, retrain, and give consumers a period with both versions. Then retire version 1.

**Deep dive 4, how other systems use the output:**

| Consumer | What it reads | Rule |
|---|---|---|
| Browse and search filters | primary and confident secondary genres | It shows only confident labels. |
| Recommendations | the full probability vector | It handles uncertainty itself and pins a model version. |
| Analytics | the dated snapshot | Old reports keep the label of their day. |
| Creators | the label and a plain reason | They can appeal. |

- **Precedence:** A reviewer decision beats the model. It expires for re-review after a major update, so an old decision cannot stay on a changed game.
- **Contract:** A probability means something only with its model version. Announce a model change before the ranker sees it, because the ranker learned from the old scores.

**Feedback loops and safety:**

- **Loop:** A label changes who sees a game, and those players change its behavior features. A wrong label can then confirm itself. Compare a content-only model with the full model, and send strong conflicts to review.
- **Training data:** Never train on the model's own published labels. Random human samples keep the picture honest.
- **Gaming the system:** Creators may stuff keywords or use misleading thumbnails. Large gaps between text and behavior go to review, and repeated abuse lowers the trust in that creator's hint.
- **Fairness to creators:** Watch precision by language and by creator size. An unclassified game must still appear in search and recommendations.
- **Child safety:** Genre is not an age rating. A game in a gentle genre can still hold unsafe content, so the maturity and moderation systems decide who may see it.
- **Privacy:** Use totals per game with a minimum player count. Do not read chat.

**Trade-offs:**

| Choice | Gain | Cost |
|---|---|---|
| Own model over a language model for everything | It uses behavior data and gives stable, calibrated scores. | It needs labels and a training pipeline. |
| Abstaining over always answering | Visible labels are more precise. | Some games wait for a genre. |
| One primary plus secondary genres | It serves both browse pages and mixed games. | Annotation is slower. |
| Batch scoring over request-time scoring | It is cheap and survives outages. | A label can be up to an hour old. |
| Frozen encoders over fine-tuning | It trains fast on few labels. | It may miss platform-specific style. |
| Stability rule over the freshest score | Pages and reports do not flicker. | A real change shows up later. |

**Failure modes and monitoring:**

| Failure | Signal | Action |
|---|---|---|
| A feature job stops | The share of missing inputs jumps. | Hold publishing and keep the old labels. |
| An encoder changes silently | Embedding averages move at once. | Block scoring on a version mismatch. |
| The genre mix drifts | Daily shares move beyond a set limit. | Check a random sample before retraining. |
| A new trend appears | The unclassified rate rises in one cluster. | Label that cluster and review the taxonomy. |
| Weak labels go wrong | Agreement with human labels falls for one source. | Turn that source off and rebuild the labels. |
| A bad model ships | Appeals or label changes jump. | Return to the previous model and snapshot. |
| The review queue grows | The oldest item passes its time limit. | Order the queue by plays and widen the unsure band. |

Before a model goes live, score the full catalog in shadow and compare it with the current labels. Have people check 300 of the changed games, with more weight on popular ones. Then release to 1%, 10% and 100% of traffic.

**Follow-ups:**

1. **First week:** Write the guide, run the 200-game pilot and measure agreement. Start labeling the trusted set, and test baselines 0 and 1 on the part that is ready.
2. **Why not only a language model:** It is a strong first version, and I would ship it if it passes the gate. At the assumed price, it costs $20,000 per full pass and $240 per day for updates. My own model still helps, because it can learn from play behavior, gives stable scores and does not change when a vendor updates a model.
3. **People disagree:** Three people vote, and an expert settles conflicts. If people often confuse two genres, the definitions are unclear. A mixed game can keep a split soft label in training.
4. **Creators mislabel games:** Treat the hint as a weak vote only. Compare it with structure and play, and send large gaps to review.
5. **No plays yet:** Use text, images and structure with the behavior input masked. Mark the result as low confidence if it misses the threshold, and score it again on days 1, 3 and 7.
6. **Signals conflict:** The gate learns which input to trust from human labels. Conflicts on popular games also go to a person, because these mistakes reach many players.
7. **91% on popular games and 74% on the rest:** I would launch confident labels only. Search and browse see precise labels, and the weaker games stay unclassified. Then I would spend new labels on the weak group.
8. **The game changes type:** The content hash changes, so the game is scored at once with its old behavior data masked. A major update skips the two-run wait.
9. **Two teams with different needs:** One record serves both. Search reads the confident hard label, and recommendations read the probabilities.
10. **Proof of value:** Run the A/B tests above on qualified plays. Also compare a ranker with and without the genre vector, because the ranker may already know the genre from co-play.
11. **Use for child safety:** I would refuse this use. The model was never trained or tested to find unsafe content, and a mistake there could harm a child.

**Variant changes:**

- **Exactly one genre:** Remove the secondary head, and ask annotators for the main activity only.
- **No taxonomy given:** Cluster the embeddings, name the clusters with a designer, and test each name with the agreement pilot. A cluster becomes a genre only when people can label it reliably.
- **Clothes or videos:** Keep the label process and the serving contract. Replace the structure and behavior features with ones that fit the item.
- **One minute after publishing:** Score the content features from the publish event with a small GPU pool. The daily load is 120K games, or about 1.4 per second on average, so latency is easy to meet.

**What a strong answer shows at each level:**

- **IC3:** The candidate frames the task, collects a clean test set, starts with a simple baseline, and names useful features and metrics.
- **IC4:** The candidate also handles missing inputs, weights the metrics correctly, avoids leakage between clones, and sets thresholds with a reason.
- **IC5:** The candidate treats labels as the main problem and shows where weak labels fail. The design covers versions, refresh, consumers, feedback loops and abuse without being asked.
- **Staff and above:** The candidate questions the taxonomy itself and asks which decision each consumer makes. The plan ships value in steps and says when a custom model is not worth building.

**Common mistakes:**

- The candidate assumes that labels exist, or trusts the creator hint as truth.
- The candidate names a large multimodal model without a baseline or a test set.
- The candidate reports plain accuracy on a sample that favors popular games.
- The candidate forgets new games, which have no behavior data.
- The candidate stops at the model and never says who reads the output.
