# g090 answer: verify a smile-detection feature for launch

This answer is paced for a 45-minute round. In the reported phone screen the question came in a behavioral style, so the first two minutes should restate it as an evaluation plan and confirm that framing with the interviewer.

**Clarify:**

The candidate should ask four questions before designing anything.

1. Where does the output show up? I assume it powers search for "smiling photos" and best-shot picks in a burst of photos.
2. What is the unit of prediction? I assume one binary label per detected face, with a photo-level label derived from the faces.
3. Where does the model run? I assume server-side batch inference after upload, with on-device as a later option.
4. What does a mistake cost? A false positive shows a frowning photo under "smiling," which a user notices. A false negative hides a good photo, which a user rarely notices.

Requirements:

1. Report per-face precision and recall on a trusted evaluation set, with confidence intervals.
2. Show that no demographic, capture-condition or photo-type slice falls below the launch bar.
3. Run a staged launch with guardrail metrics and a fast rollback path.
4. Keep monitoring quality after launch, and close the loop on failures.

Non-goals: the face detector itself, face recognition or identity grouping, emotion classes beyond smiling, and any use of user photos for training without consent.

**Problem framing:**

Smile detection is a binary classification problem on face crops. The input is a face crop plus context, and the output is a probability that the person is smiling. A threshold turns that probability into a label, and the threshold is a product decision. I choose it to meet the precision target first and then maximize recall.

Correctness needs a written definition. I define a smile as a visible upturn of the mouth corners, with or without teeth, that a majority of three trained raters would call a smile. A smirk, a grimace and a laugh with closed eyes need explicit rules in the labeling guide. Faces whose mouth is hidden or too small to judge get an "unsure" label.

**Scale:**

These numbers are rough planning figures, and I state them as assumptions.

1. Uploads: about 4 billion photos per day across the product, which is roughly 4e9 / 86,400 ≈ 46,000 photos per second on average.
2. Faces: about 40 percent of photos contain faces, with an average of 2.5 faces each. That gives 4e9 × 0.4 × 2.5 = 4e9 faces per day, or about 46,000 face crops per second.
3. Compute: a small CNN on a 128 × 128 crop costs about 0.3 GFLOPs. So 46,000 × 0.3e9 ≈ 1.4e13 FLOPs per second, which is about 14 TFLOPs sustained. A few accelerators handle that, and batch inference at peak (about 3 times average) still needs only tens of them.
4. Evaluation set: to measure precision within ±1 point at 95 percent confidence near p = 0.95, I need n ≈ 1.96² × 0.95 × 0.05 / 0.01² ≈ 1,825 predicted positives per slice. With 20 slices, that is roughly 40,000 positive faces, and a balanced set near 100,000 labeled faces. Precision depends on how often smiles occur, so before I compute it I weight the sampled faces back to the production mix of smiling and not-smiling faces. I estimate that mix from a random sample.
5. Labeling cost: three raters per face at about 5 seconds each gives 100,000 × 3 × 5 = 1.5 million seconds, or about 420 rater-hours.

**API:**

The model sits behind an internal inference service, and the evaluation harness calls the same interface.

```
ClassifySmiles(request) -> response
  request:  photo_id, face_boxes[] (from the face detector), model_version
  response: per face: face_id, smile_prob (0..1), label (SMILING | NOT_SMILING | UNSURE)
            model_version, threshold_version

RunEval(eval_set_id, model_version, threshold) -> EvalReport
  EvalReport: overall precision, recall, PR-AUC with bootstrap CIs,
              per-slice metrics, calibration (ECE), confusion examples
```

The `UNSURE` label covers faces below a quality score, such as tiny or heavily blurred faces. Downstream features treat `UNSURE` as "not smiling" for display.

**Data model:**

1. `EvalFace`: face_id, source image id, box, consent and license tag, split (dev, test, holdout), capture tags (lighting, blur, pose, occlusion, face size), photo type (selfie, group, screenshot, artwork), rater-perceived skin tone (Monk scale), perceived age band and perceived gender presentation.
2. `Label`: face_id, rater_id, label (smile, no smile, unsure), guideline version, time taken.
3. `GoldLabel`: face_id, adjudicated label, agreement score, adjudicator id.
4. `PredictionLog`: face_id, model_version, smile_prob, threshold_version. This table holds evaluation runs only. Production logs keep aggregate counts, not per-photo predictions tied to users.
5. `SliceReport`: model_version, slice key, n, precision, recall, CI bounds, pass or fail against the bar.

**Architecture:**

```
  Consented / licensed images
            |
            v
  [Sampler + stratifier] --> [Rater tool: 3 raters + adjudication] --> Gold eval sets
                                                                        (dev / test / holdout)
                                                                              |
  Model registry --> [Offline eval harness] <---------------------------------+
                          |  overall + per-slice metrics, CIs, calibration
                          v
                     [Launch gate] --fail--> error analysis --> data / model fixes
                          | pass
                          v
  Upload --> Face detector --> [Smile classifier service] --> smile labels --> Search index,
                                       |                                       best-shot picker
                                       v
                          Shadow / A-B arms, guardrail metrics,
                          aggregate feedback ("not smiling" reports)
                                       |
                                       v
                          [Monitoring: score drift, slice canaries, rater audits]
```

Request path in production: a photo is uploaded, the face detector returns boxes, the smile service scores each crop in a batch job, and the labels flow into the search index. The evaluation path uses the same service binary so that offline and online scoring match.

**Labels:**

1. Write a labeling guide with photo examples for each hard case: smirk, laugh with closed eyes, open mouth while talking, braces, facial hair, masks, profile views, babies and pets.
2. Use three raters per face, and send disagreements to an adjudicator. Track inter-rater agreement with Krippendorff's alpha, and target at least 0.8 before trusting the set.
3. Plant gold questions in every rater batch, and drop raters whose gold accuracy falls below 90 percent.
4. Keep a holdout test set that no model team sees during development. Refresh it every quarter so it does not become a tuning target.

**Features, model choice and baseline:**

1. Baseline: a logistic regression on facial landmark geometry, such as the mouth-corner angle relative to the lip center. It is cheap, explainable, and gives a floor to beat.
2. Main model: a small CNN or a distilled ViT fine-tuned on aligned face crops, sharing a backbone with other face-attribute heads if one exists.
3. Inputs: the aligned crop, plus a face-quality score and a face size, so the model can learn when to be unsure.
4. Calibration: temperature scaling on the dev set, so a 0.9 score means about 90 percent of such faces are smiling. Overall calibration does not guarantee calibration inside each slice, and even a calibrated model gives different precision per slice when the score distributions differ. So I also report expected calibration error per slice, and the slice gate below still decides launch.

**Offline metrics:**

1. Precision and recall at the chosen threshold, each with a bootstrap 95 percent confidence interval.
2. PR-AUC to compare models independent of threshold. I avoid ROC-AUC as the main metric because smiling faces may be a minority, and ROC hides false-positive cost.
3. Expected calibration error, overall and per slice.
4. Photo-level precision for the "smiling photos" search, because that is what users see.
5. Best-shot agreement: how often the model's pick in a burst matches the rater's pick.

**Deep dives:**

Deep dive 1: building a trustworthy evaluation set.

The risk is that a random sample of photos underrepresents the hard cases. Most faces are frontal and well lit, so a random set can show 97 percent precision while backlit or dark-skinned faces fail.

1. Option A is a random sample. It estimates the true average well but has few hard examples.
2. Option B is a stratified sample. It sets minimum counts per slice, using capture tags and rater-perceived demographic tags.
3. Option C is adversarial collection. It targets known failure modes, such as masks, low light and tiny faces.

My choice is to combine all three. I keep a random set to estimate the production average, with reweighting to the real traffic mix. I keep a stratified set sized for ±1 point per slice, as computed above. I keep a growing "challenge set" of collected failures that never shrinks. Data leakage is a real risk, so I deduplicate near-identical photos by perceptual hash and split by photographer or event, never by individual photo.

Deep dive 2: choosing the threshold and the error trade-off.

For this product, false positives cost more than false negatives. A frowning child under "smiling photos" looks broken, while a missed smile simply does not appear. So I pick the threshold on the dev set that gives at least 0.95 precision, then check recall. If recall falls below 0.80, the model is not ready, and a threshold tweak will not fix it.

1. Option A uses one global threshold. It is simple, but calibration gaps can make slices behave differently.
2. Option B uses per-slice thresholds. That needs slice attributes at serving time, which means inferring demographics in production. I reject this option for privacy and policy reasons.
3. Option C uses one global threshold on a well-calibrated model, and fixes slice gaps through data and training.

My choice is C. I also tune for the use case. Best-shot selection compares faces within one burst, so it uses the ranking and not the threshold.

Deep dive 3: fairness and slice analysis.

1. Slice by perceived skin tone (Monk scale), age band (babies, children, adults, older adults), and gender presentation. Also slice by lighting, blur, pose, occlusion, face size, glasses, facial hair and photo type.
2. Report each slice's precision and recall with its confidence interval. A slice fails when its precision is more than 5 points below the overall value and the gap is statistically clear.
3. Look at intersections, such as dark skin and low light, because failures often hide where two hard conditions meet.
4. Remember that cultural norms around smiling differ, and closed-mouth smiles are common in many places. The labeling guide and rater pool must reflect that, with raters from several regions.
5. Fix failing slices with targeted data collection, augmentation (exposure and noise changes), and loss reweighting. Then re-run the full gate, because a fix for one slice can hurt another.

**Online metrics and launch plan:**

1. Shadow mode: run the model on production traffic without showing results. I compare its score distribution and positive rate with the offline expectation.
2. Dogfood: internal users with consented libraries try the feature, and they can report "this is not a smile."
3. A/B test at 1 percent, then 10 percent, then 50 percent. The primary metrics are the click-through rate on "smiling" search results and the acceptance rate of best-shot picks. Guardrails are "wrong result" reports per 1,000 views, search abandonment, and latency of the batch pipeline.
4. Human evaluation during the ramp: raters score a sample of consented, opted-in outputs each week, which gives a live precision estimate.
5. Launch only when the offline gate passes, the online primary metric improves with significance, and no guardrail regresses.

**Serving and latency:**

Server-side batch inference keeps latency off the user's critical path. A photo needs its smile labels within minutes of upload for search to feel complete, so the target is a p99 of under 10 minutes from upload to indexed label. If the model moves on-device, I quantize it to int8 and re-run the full offline gate, because quantization can shift scores unevenly across slices.

**Feedback loops:**

1. Users can say "not smiling" or remove a photo from a smiling album. These are useful signals, but they are biased toward false positives, because users rarely report missed smiles.
2. I never train directly on that feedback without rater review. Raw feedback can encode one user's taste or be gamed.
3. A consented sample of flagged cases goes to raters, and confirmed errors join the challenge set and the next training round.
4. Because the model's output decides which photos appear in "smiling" search, the clicks it gets are shaped by the model itself. I keep a small random-exploration slice so online metrics are not only measured on what the model chose to show.

**Fairness and safety checks:**

1. The slice gate above is a hard launch blocker, and it is reviewed by a responsible-AI reviewer before launch.
2. The production system never predicts or stores demographic attributes. Slicing happens only on the rater-annotated evaluation set.
3. Training and evaluation images carry consent or license tags, and the pipeline rejects untagged images.
4. Faces of children get extra review, because errors in family photos are sensitive, and the guide must handle babies' expressions.
5. The feature must not label non-faces, such as artwork, statues or screenshots, in a way that embarrasses users. Photo-type slices check that.

**Trade-offs:**

1. Precision versus recall: I favor precision for search and best-shot, and accept missed smiles. A future "find more smiles" mode could use a lower threshold.
2. Evaluation set size versus cost: about 420 rater-hours buys ±1 point per slice. Fewer slices would be cheaper but would hide fairness gaps.
3. One model versus per-slice tuning: a single calibrated model avoids demographic inference at serving time, and it costs more data work.
4. Server versus on-device: server is easier to update and monitor, while on-device is more private and works offline. I launch on server and move later.
5. Speed versus rigor: a staged launch takes weeks, but it catches problems that the offline set cannot show, such as new camera pipelines.

**Failure modes and monitoring:**

1. Data drift: a new phone camera, filter or HDR mode changes image statistics. I monitor the positive rate and the score histogram per device model and per region, and alert on a population stability index above 0.2.
2. Upstream change: a new face-detector version changes crop alignment. I pin the detector version in the evaluation harness and re-run the gate on every upstream release.
3. Silent slice regression: overall metrics stay flat while one slice drops. A weekly rater audit on a stratified, consented sample catches this, and each slice has its own alert.
4. Label drift: raters slowly change how they judge smiles. Gold questions and periodic re-labeling of an anchor set catch this.
5. Bad model push: every release goes through the offline gate, shadow mode and a canary, with one-click rollback to the last model and threshold version.

**Follow-ups:**

1. What counts as a smile? A smile is a visible upturn of the mouth corners that a majority of three trained raters agree on. The labeling guide decides edge cases with examples. Faces with hidden mouths or too few pixels get "unsure," and I report them apart from the main metrics.
2. How do you build and trust the evaluation set? I combine a random set for the true average, a stratified set sized for ±1 point per slice, and a challenge set of known failures. Three raters label each face, an adjudicator settles disagreements, and I require an agreement score of at least 0.8. I split by event or photographer to stop leakage.
3. Which metric, and which error matters more? I report precision and recall at the operating threshold, with PR-AUC for model comparison. False positives matter more for this product, so I fix precision at 0.95 and then require recall of at least 0.80.
4. How do you check fairness? I slice by rater-perceived skin tone, age band and gender presentation, plus capture conditions and photo type, with confidence intervals and intersections. A slice more than 5 points of precision below overall blocks launch, and the fix is more data and training. Per-group thresholds are not the fix.
5. How do you launch and monitor? I move through shadow mode, dogfood and a ramped A/B test with primary and guardrail metrics. After launch I watch score drift per device and region, run weekly rater audits on a consented sample, and keep rollback ready.
6. The model fails on dark, backlit photos. What next? First I confirm the gap with a sized slice and its confidence interval, and I check whether the face detector or the smile model causes it. Then I collect more consented low-light and backlit faces, add exposure augmentation, and retrain. Meanwhile, I can route low-quality faces to "unsure" so the feature stays quiet where it is weak. Then I re-run the full gate to make sure other slices did not regress.

Variant answer: for a newly built image-detection app, the same plan holds. I define the target and the ambiguous cases, build a stratified and labeled test set, pick the metric that matches the cost of each error, slice by conditions and user groups, run a staged launch, and monitor after launch. I would also add ordinary software tests: unit tests for preprocessing, golden-image tests that pin outputs, and load tests for the serving path.

**What a strong L4/L5 answer shows:**

1. It turns a vague "how do you verify it" into a concrete definition of correctness, with an explicit "unsure" class.
2. It sizes the evaluation set with arithmetic, and it explains why a random sample is not enough.
3. It ties the precision and recall trade-off to the product, and it states a launch bar with numbers.
4. It treats fairness as a launch blocker with slices, intersections and confidence intervals. It rejects demographic inference in production.
5. It separates offline gates from online validation, and it names guardrails and a rollback path.
6. It closes the loop: failures feed a challenge set, and every fix re-runs the whole gate.
7. At L5, the candidate also discusses upstream dependencies (the face detector), drift from new camera hardware, and feedback-loop bias. At L4, a clean offline-plus-online plan with fairness slices is enough to pass.
