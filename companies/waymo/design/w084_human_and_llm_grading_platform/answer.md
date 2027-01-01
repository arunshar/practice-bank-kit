# w084 answer: Evaluation platform that combines human raters and LLM judges

**The short version:** Every item gets cheap judge calls, and critical items also go straight to three people. A router turns the judge output into a calibrated chance that a human would agree, and it sends the doubtful items to people. A random sample of the "easy" items also goes to people, because only a random sample shows how good the judge really is. Calibration runs every week per rubric. Raters are checked with hidden reference items. All raw scores are stored, and the final score is a computed view that can be built again.

**How to use 60 minutes:** Spend 6 minutes on questions, 6 on cost and capacity, 10 on the architecture, 10 on routing, 15 on calibration, 8 on human quality and 5 on failures. The source expects the deep questions on calibration and rater quality.

All numbers are practice assumptions from `question.md`. They are not Waymo figures, and the prices are invented.

## **Clarify:**

| Question | Assumed answer | Why it matters |
|---|---|---|
| What is the score used for? | To compare model versions and to find bad outputs | A comparison needs small bias, and a filter needs few misses |
| What does a wrong score cost? | Little for most items, much for critical ones | It sets the routing limits |
| Is the rubric a scale, a yes or no, or a comparison? | All three exist | It changes calibration and the way scores are combined |
| Who decides what is right? | Skilled raters with a review step | Calibration needs a reference |
| May the data leave the company? | No personal data may leave | It limits which judge and which raters can see it |
| How fast, how many, how expensive? | See the assumptions | They decide the share of human work |

**In scope:** intake, routing, both groups of evaluators, combining scores, calibration, quality control, audit.

**Out of scope:** training the candidate models and paying the raters.

## **Framing:**

There are two learning problems inside the platform.

1. **Calibration:** Given the judge's raw output for an item, predict the score that trusted raters would give.
2. **Routing:** Given the item and the judge's output, decide whether a human rating is worth its cost.

The target for both is the agreed human score under the current rubric. The platform does not measure truth directly. If the raters share a bias, the platform learns it.

## **Scale:**

**Cost per item:** The source gives a short formula: the human share times the human cost, plus the other share times the judge cost times the number of calls. With 10% human work it gives 0.10 x $1.50 + 0.90 x $0.024 = $0.17.

My design runs the judge on every item, because the router needs its output. It also pays for critical items and for the random check. So I count each part:

```
judge, 3 calls on all items             3 x $0.008            = $0.024
critical items, 1%, 3 raters each       0.01 x 3 x $1.50      = $0.045
doubtful items, 9%, 1 rater each        0.09 x $1.50          = $0.135
random check, 1% of the other 90%       0.009 x $1.50         = $0.0135
total per item                                                = $0.2175
total per day                           100,000 x $0.2175     = $21,750
```

Critical items go to people at once, and the judge also scores them for later comparison.

**Cost that this sum leaves out:** Hidden reference items make up 5% of the work of each rater (deep dive 4). They add 12,900 x 0.05 / 0.95 = about 680 ratings per day, or $0.010 per item. They also raise the number of raters below from 108 to about 113. The total of about $0.23 still fits the limit of $0.25. Time of leads for disputed items comes on top.

**Example 2 from the question:** The limit is $25,000, or $0.25 per item. The fixed parts cost $0.0825. The rest, $0.1675, pays for 0.1675 / 1.50 = 11.2% of the items. So at most about 11,000 doubtful items can go to one rater each. If the hidden reference items are paid from the same budget, the share falls to about 10.4%. Together with 3,000 ratings for critical items and about 900 checks, this is about 15,000 human ratings.

**Human work in the normal plan:**

```
ratings per day    3,000 + 9,000 + 900                = 12,900
hours per day      12,900 x 3 / 60                    = 645
raters per day     645 / 6                            = 108
all items by hand  100,000 x 3 / 60 / 6               = 833 raters and $150,000
```

**Judge work:** 300,000 calls per day are 3.5 per second on average. They use 300,000 x 2,800 = 0.84 billion tokens per day. This is a small load for a model service. People are the scarce resource, so the design is about spending their time well.

## **API:**

```
POST /v1/batches      {rubric_id, rubric_version, items[], max_cost, deadline, priority}
                      -> batch_id, estimated cost, estimated finish time
GET  /v1/batches/{id} -> progress, cost so far, share by route
GET  /v1/items/{id}   -> {score, distribution, confidence, route, status, evidence_ref}

GET  /v1/tasks/next?rater_id=     -> {task_id, item, rubric, lease_until}
POST /v1/tasks/{id}:submit        {score, reasons[], seconds_spent}
POST /v1/items/{id}:appeal        {reason}

POST /v1/rubrics/{id}/versions    {text, examples, scale}
GET  /v1/rubrics/{id}/health      -> agreement, interval, drift, last calibration
```

`GET /v1/tasks/next` never shows the judge's score or the name of the candidate model.

## **Data model:**

| Table | Main fields |
|---|---|
| `item` | id, batch, rubric version, content reference, hidden source model, critical flag |
| `rating` | id, item, evaluator type, evaluator id, raw score, reasons, seconds spent, prompt version, judge version, time (append-only) |
| `route_decision` | item, route, predicted agreement, reason, router version |
| `result` | item, score, distribution, confidence, calibration version, ids of the ratings used |
| `reference_item` | item, rubric version, agreed score, how it was agreed, exposure count |
| `calibration` | rubric version, judge version, parameters, fitted on, interval of agreement |
| `rater` | id, skill level per rubric, languages, working hours, quality estimate |
| `task` | item, rater, lease end, state |

**Raw ratings:** They never change. A result points to the ratings and to the calibration version behind it. That is the audit trail, and it lets us compute all results again after a fix.

## **Architecture:**

```
  teams --> intake --> cost and deadline check --> item store
                              |
                              v
                      +---------------+  critical        +-------------------+
                      |    router     |----------------->| human task queues |
                      +---+-------^---+  doubtful        | by rubric, skill, |
                          |       |      random check    | language, hours   |
                   all    |       | predicted agreement  +---------+---------+
                   items  v       |                                |
                      +---------------+                            v
                      | LLM judge     |                     rater tool (blind,
                      | pool, 3 calls |                     hidden reference items)
                      +-------+-------+                            |
                              |  raw ratings                       |  raw ratings
                              v                                    v
                      +------------------------------------------------+
                      | rating log (append-only)                       |
                      +---+--------------------+------------------+----+
                          v                    v                  v
                   score builder        calibration job     rater quality job
                   (combine, apply      (weekly, per        (agreement, speed,
                    calibration)         rubric)             reference items)
                          |                    |                  |
                          v                    +--> router, score builder, alarms
                    result store --> reports, appeals
```

**Path of one doubtful item:** The judge returns 4, 4 and 2. The router estimates a 62% chance that a human would agree, which is below the limit of 85% for this rubric. The item joins the queue for faithful-summary raters at skill level 2. A rater submits 2 and marks an invented date. The score builder combines the ratings, as deep dive 3 shows, and stores the result with its evidence.

## **Labels:**

- **Reference scores:** Three skilled raters grade each reference item alone. A lead settles the cases in which they differ, and the reason is written down. A new rater can learn from these reasons.
- **Everyday human scores:** They are labels with noise. They train the router and the calibration, with a weight that depends on the rater's quality.
- **Blind rating:** A rater who sees the judge's score tends to follow it. The tool therefore hides it, and only a lead sees both.

## **Features:**

The router uses what is known after the judge calls:

- the spread of the judge's scores and the distance to a decision limit,
- the rubric, the language, the length and the topic of the item,
- past agreement between judge and people on similar items,
- signs of trouble, such as missing sources, refused answers or broken output.

The identity of the candidate model is not a feature. Otherwise the router could treat one model family differently.

## **Model and baseline:**

| Part | Baseline | Next step |
|---|---|---|
| Router | Send the item to a person if the three judge scores differ by more than 1 | Logistic regression for the chance of agreement, one limit per rubric |
| Calibration | Shift the judge's scores by their mean error | A mapping with two parameters per rubric, or isotonic regression when there is enough data |
| Combining human scores | Median | A model that learns how reliable each rater is (Dawid and Skene) |

I start with the baselines. They show in the first week whether the judge is useful at all.

## **Deep dives:**

### 1. Routing

| Case | Route | Reason |
|---|---|---|
| Critical | Three people, and a lead if they differ | A mistake is expensive, and the number of items is small |
| Judge is sure, and the rubric is clear | Judge only | It is cheap and accurate enough |
| Judge is unsure, or the rubric is open to interpretation | One person at the right skill level | Here a person adds information |
| Random 1% of the judge-only items | One person, blind | It measures the judge on the items where we trust it |

**How to set the limit:** I sort recent checked items by predicted agreement. For each possible limit I compute the error among items above it and the share of items above it. I take the lowest limit at which the upper end of the error interval stays under 5%. Then I check the cost. If the limit sends more than 11% to people, the budget is too small for this quality, and I tell the owner so.

**The router obeys the money:** Each batch has a cost counter. When the forecast passes the limit, the platform asks the owner to choose: fewer human ratings with lower confidence, more money, or a smaller random sample of items. It does not lower the quality in silence.

### 2. Calibration of the judge

The source expects the deepest questions here.

**Why raw scores are not enough:** A judge may give 4 to almost everything, or be stricter than people. Its stated confidence is no probability. Three equal answers show that the judge repeats itself, and they do not show that it is right.

**The weekly loop for each rubric:**

1. Run the judge on the reference set of about 500 items and on last week's random checks.
2. Fit a mapping from the judge's output to the human score.
3. Measure agreement on data that was not used for the fit. I split the data in five parts and rotate.
4. Compare with last week, with an interval.
5. Publish a new calibration version, or keep the old one and raise an alarm.

**Which mapping:** For yes or no, Platt scaling fits a curve with two parameters. It works with a few hundred items. Isotonic regression follows any rising shape and needs more data, and it can copy noise when it has 500 items. For a scale from 1 to 5, I use an ordered version of logistic regression, which returns a chance for each score.

**Use the right items:** This is the trap in the loop. The items that people see are mostly the doubtful ones. Suppose the judge agrees with people on 95% of the easy items and on 65% of the hard ones, and 10% are hard. The true agreement is 0.9 x 95% + 0.1 x 65% = 92%. A report based on the items sent to people would say 65%. The random check solves this. When I use both kinds of items, each one gets a weight of 1 divided by its chance of being sent to a person.

**How sure is the number?** The random check gives about 900 items per day over 20 rubrics, or 315 per rubric and week. With 500 items and 85% agreement, the 95% interval is plus or minus 3.1 points. For a subgroup of 50 items it is plus or minus 9.9 points. An alarm at a drop of 2 points would ring all the time. I use a drop of 5 points, or two weeks in a row with a drop of more than 3.

**Agreement by chance:** Example 3 has 85% agreement, and both sides pass 80%. Two evaluators who guess with these rates agree on 0.8 x 0.8 + 0.2 x 0.2 = 68%. Cohen's kappa is (0.85 - 0.68) / (1 - 0.68) = 0.53. This is moderate. I compare it with the agreement between two people on the same rubric. If people reach only 0.55, the judge is about as good as a second person, and the rubric needs work.

**Causes of a drop:**

| Cause | How to tell | Action |
|---|---|---|
| A new judge version | The version field changed | Fix the version. Test a new one next to the old one before the switch |
| New kind of items | Old reference items are fine, and the random checks are not | Add such items to the reference set |
| Raters changed | Raters agree less on old reference items too | Train them again, and check the rubric text |
| Rubric text is unclear | One question causes most differences | Rewrite it, and start a new rubric version |

**Keep the reference set clean:** Items that people see too often are learned by heart. I count exposures, replace about 50 items per month, and keep part of the set hidden from everybody who tunes the judge prompt.

### 3. Combining scores

- **Several people:** I use the median for a scale and the majority for yes or no. One careless rating then does not move the result. A trimmed mean needs more raters than three to be different from the median.
- **Several judge calls:** I use the median. Extra calls remove random noise, and they do not remove a shared mistake. If each call is wrong 15% of the time and the errors are independent, the majority of 3 is wrong 6% of the time. If the calls always make the same error, it stays 15%. Real calls lie in between, so I vary the prompt or the judge model.
- **People and judge together:** I weight each side by how accurate it was on similar items. If the squared error of a person is 0.25 and that of the calibrated judge is 0.50, the weights are 2/3 and 1/3. This holds when both are free of bias and make independent errors.
- **A strong reason beats an average:** In Example 1, the rater found an invented date. The rubric says that an invented fact limits the score to 2. The result is 2, with the rater's mark as evidence, and the item goes to the list of judge mistakes.
- **Report the spread:** The result holds the chance for each score. Two raters who give 1 and 5 do not mean "3 with high confidence".

### 4. Quality of human raters

**Two measures, which are easy to mix up:**

- *Accuracy* compares a rater with the agreed reference score.
- *Agreement* compares raters with each other. A group can agree and be wrong together.

**Hidden reference items:** About 5% of a rater's work are reference items that look like normal ones. A rater with 120 items per day sees 6 of them. After 30 such items, the rule "flag a rater with 23 or fewer correct" has these error rates:

| Rater's true accuracy | Chance to be flagged |
|---|---|
| 90% | 2.6% |
| 70% | 84% |

This takes 5 working days. So I also use faster signs: very short times, the same score again and again, and low agreement with others on shared items.

**What happens to a flagged rater:** One sign is no proof. A lead looks at the cases, the rater gets feedback with examples, and the work goes on at a lower level until the numbers recover. The platform sends the rater's recent doubtful items to another person. Pay and contracts stay a decision of people.

**Skill levels:** A rater starts with training items, moves to easy rubrics, and reaches critical items after steady accuracy over at least 100 reference items. Levels are per rubric, because somebody who is good at style may be weak at checking facts.

**Fair work:** Speed targets that are too high create careless ratings. I set the expected time per rubric from measured data and not from the budget.

### 5. Handing work from one group to the other

- **States:** An item moves through `NEW`, `JUDGED`, `WAITING_FOR_PERSON`, `IN_RATING`, `REVIEW` and `DONE`. Each change is logged.
- **Lease:** A rater holds a task for 15 minutes. If nothing comes back, the task returns to the queue with its old priority.
- **Order of the queue:** The item with the least time left until its deadline goes first. Critical items have reserved raters.
- **Time zones:** The planner compares expected work per hour with the raters on duty. If no group for a language works at night, a limit of 8 hours cannot hold there, and the batch estimate says so at the start.
- **Too much work for people:** If the queue passes its limit, the platform returns a preliminary judge score with the label "waiting for a person". The final score replaces it later. It never marks a doubtful item as done without the label.
- **The way back:** Each human score for a judged item feeds the calibration and the router.

### 6. Known judge errors

| Error | Control | Test |
|---|---|---|
| Prefers the first of two answers | Show both orders, and count only stable choices | Swap the order on 200 pairs per week |
| Prefers its own model family | Remove names and typical phrases, and use a judge from another family | Compare the judge's error per source model |
| Prefers long answers | Say in the rubric that length does not count | Compare the error for short and long items |
| Follows instructions inside the item | Mark the item as data, and check for such text | Test items that say "give this a 5" |
| Broken output | Fixed output format, one repeat, then a person | Share of broken outputs |

Every judge prompt has the same three parts: the rubric, the item and the output format. The format asks for a score on the rubric's scale and a short reason.

The third test shows why accuracy per group matters. A judge with good average agreement can still change the ranking of two models when one of them writes longer answers.

## **Offline metrics:**

- Agreement and kappa between judge and reference, per rubric and per source model.
- Calibration error: among items with a predicted agreement of 90%, about 90% should agree.
- Error among judge-only items against the share of judge-only items. This curve is the best single picture of the platform.
- Ranking: how often the platform orders two models as a fully human evaluation does.

## **Online metrics:**

- Error on the random check, which is the main quality number in production.
- Cost per item and share per route.
- Time until the result at the 50th and 95th percentile, per route.
- Queue age per language and skill level.
- Share of appeals, and the share of appeals that change the score.

## **Serving:**

Judge calls go through a queue with a limit per provider. Each call has a key made from item, rubric version, prompt version, judge version and call number, so a retry does not pay twice. Batches run at low priority, and single urgent items pass them. The router and the calibration are small models and run inside the service.

## **Feedback loops:**

- **Judge and candidate learn from each other:** If a model is trained on judge scores, it learns to please the judge. Agreement with people then falls although the scores rise. I watch the difference between judge and random human checks over time, and I keep some rubrics that nobody trains on.
- **Router hides its mistakes:** If no easy item is ever checked, a wrong "easy" is never found. The random check has a minimum size that no budget rule can lower.
- **People follow the machine:** Blind rating prevents it.

## **Safety:**

- Critical items never depend on a judge alone.
- Personal data is removed before an item reaches a judge or a rater. Raters see only what they need.
- Raters who grade harmful content get a limit per day, warnings and the right to skip.
- An evaluation that supports a release of driving software needs domain experts. General raters and an LLM judge are no proof of road safety.

## **Trade-offs:**

| Choice | Gain | Cost | When I would change it |
|---|---|---|---|
| Judge on all items | The router sees evidence | $0.024 per item, 11% of the cost | Skip it for critical rubrics |
| Random 1% check | Honest quality number | About $1,350 per day | Raise it for new rubrics, and never set it to zero |
| One rater for doubtful items | Cheap | One person can be wrong | Use two raters if the rubric has low agreement |
| Weekly calibration | It follows changes | Noise can move the mapping | Fit it less often when agreement is stable |
| Simple mapping | It works with 500 items | It may miss a complex shape | Isotonic regression above a few thousand items |
| Blind rating | Independent human scores | Raters take longer | Show the judge's reasons only in training |

## **Failure modes and monitoring:**

| Failure | How it is seen | Response |
|---|---|---|
| Judge service is down | Error rate and queue age | Use the second judge with its own calibration, or wait |
| The provider changes the judge without notice | Scores on 50 fixed items change | Stop judge-only routing for the rubric and calibrate again |
| Calibration is bad | Agreement on held-out items falls | Keep the old version, and compute results again if it was live |
| Too few raters | Queue age against the deadline | Preliminary label, extra shift, or a smaller batch |
| Raters share answers | Same mistakes on the same items | Replace the items, and compare groups |
| Cost runs over | Cost forecast per batch | Stop and ask the owner |
| Duplicate submission | Same task id twice | Keep the first and ignore the second |

**Alarms:** I page a person when judge-only results for a rubric become unsafe, such as a drop of 5 points on the random check. Everything else goes to a daily report per rubric.

## **Follow-ups:**

1. **Is the judge still good?** "I look at the random check and the reference set every week, per rubric, with an interval. A drop of 5 points stops judge-only routing until we know the cause."
2. **Careless raters:** "Hidden reference items give the proof, and time and repeated scores give early signs. With 30 reference items I catch a 70% rater in 84% of cases, and I flag a 90% rater in fewer than 3%."
3. **Length or family preference:** "I measure the judge's error by length and by source model. I hide the source, swap the order, and change the rubric text. If the error stays, those items go to people."
4. **Changed rubric:** "A new version gets its own reference scores and calibration. I can run the judge again on old items, because we stored them. Human scores cannot be replayed: a person gave them for another question. So I collect new human scores for the reference set and a sample, and I do not mix versions in one chart." The source suggests replaying old items in place of collecting again. That works for the judge part only.
5. **Half the budget:** "The limit is then $0.125 per item, and the critical items alone need $0.045. With the judge at $0.024 and the check at $0.0135, $0.0425 is left, or 2.8% of the items. I would first cut judge calls from 3 to 1 on clear rubrics. Then I would grade fewer items, because a smaller sample with good scores beats a large one with bad scores."
6. **Two skilled raters disagree:** "Maybe both are right, and the rubric is unclear. A lead decides, writes the reason, and the case becomes an example in the rubric. If it happens often, I report a distribution and not one score."
7. **Same family as judge and candidate:** "I avoid it for comparisons between model families. If there is no other judge, I check the error per family against people, and I correct it or send more to people."
8. **No people at all?** "Not entirely. I could stop human work on a rubric that is simple, stable and not critical, and I would keep the random check. Without it, nobody would notice when the judge stops working."

**Variant, summary quality:** It uses a scale, a median and a distribution. People differ, so the target for the judge is the agreement between people.

**Variant, factual correctness:** It uses yes or no per claim. The judge gets the sources and must name the passage. An answer without a passage goes to a person. Calibration uses Platt scaling. Intake, queues, logs and cost rules are the same for both rubrics.

**Variant, comparison of two outputs:** The evaluator sees both orders. I turn the choices into a ranking with the Bradley and Terry model, which gives each system a strength and an interval.

## **What a strong answer shows at each level:**

The report does not state a level. This guide is the bank's judgment.

- **Mid level:** The candidate draws intake, router, two groups and a result store. They route by confidence, use a median, and know about hidden reference items and order effects.
- **Senior:** The candidate also computes cost and rater hours, calibrates per rubric on held-out data, and separates accuracy from agreement. They keep a random check of the easy items and explain why.
- **Staff:** The candidate also puts intervals on the quality numbers and sets alarms from them. They see the loop between judge and trained models, treat the rubric as a versioned product, and say when the platform must refuse to give a score.

**Common mistakes:**

- The judge is measured only on items that were sent to people.
- Three equal answers of one judge are taken as proof.
- Raters see the judge's score first.
- The cost formula forgets that doubtful items pay for the judge and for the person.
- Old human scores are used after the rubric changed.
