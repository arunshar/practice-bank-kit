# o066 answer: Mine novel data from a large unlabeled corpus

The report states only the core task and a medical variant, and it gives no expected answer. This page is an original design. Speeds, costs and thresholds are planning assumptions unless a line shows how they were computed.

**Answer in one minute:** I first write down what "novel" and "useful" mean, and I agree on that with you. An image is novel when it is valid, unlike what we own, and supported by similar images from other sources. A small reviewed lane holds single finds. It is useful when adding it improves the model that we care about. Every filter below comes from one of these conditions. I embed every image once, and both jobs share those vectors. For novelty, I remove copies, compare each image with the data we already own, and reject junk. I then choose a varied set. For objects, I use a funnel. A cheap search over image regions finds candidates, a detector checks them, and people label a small, well-chosen part. Those labels train a small classifier, and I repeat the loop. I keep separate random samples to measure precision and recall, because the labels from the loop are biased.

## **Clarify:**

| Question | Default |
|---|---|
| What will the mined data be used for? | It trains and tests vision models. |
| New compared with what? | It is compared with 500 million images that we own. |
| Does unique mean no copies, or varied content? | It means both. |
| Who names the objects, and how often do they change? | Users name them with text or example images, and new ones arrive weekly. |
| Does precision or recall matter more? | Precision must reach 95%. Then I raise recall. |
| How small can an object be? | It covers at least 32 x 32 pixels in an image 1,024 pixels wide. |
| How many labels and GPUs do we have? | We have 10,000 judgments per object and 200 GPUs. |

**From definition to pipeline:** The source says that this step is what the round tests, so show the link openly.

| Part of the definition | Filter or retrieval step | How I check it |
|---|---|---|
| Valid | Decode check and junk filter | Share of junk in a random audit |
| Unlike what we own | Distance to the owned set and missing topics | Novelty judgments beside the 5 nearest owned images |
| Supported by other sources | Support rule, with a reviewed lane of at most 5% for single finds | Number of separate sources per topic |
| Not repeated in the output | Copy groups and varied selection | Copy rate inside the output |
| Useful | The choice of output size and topics | Training test against random data |

**The central point:** The two jobs pull in opposite directions. Novelty looks for images that are far from known data. Object search looks for images that are close to a known query. They can share ingestion, vectors, labeling and audits, but they need different scores and different metrics.

## **Scale:**

**Storage and copies:**

- **Raw images:** 5 billion x 200 KB = 1 PB.
- **Hashes:** SHA-256 needs 5 billion x 32 bytes = 160 GB. A 64-bit perceptual hash needs 5 billion x 8 bytes = 40 GB.
- **After removing copies:** If 40% are copies, 3 billion unique images remain.

**Vectors:** Each vector has 512 numbers at 2 bytes each, which is 1,024 bytes. I keep 1 vector for the whole image and an average of 8 for regions.

- **Vector count:** 3 billion x 9 = 27 billion.
- **Full vectors on disk:** 27 billion x 1,024 bytes = 27.6 TB.
- **Compressed index:** A 64-byte code plus an 8-byte ID gives 27 billion x 72 bytes = 1.94 TB. That fits on about 10 machines with 200 GB of usable memory each, or 20 with one replica.

**Compute:**

| Step | Assumed speed per GPU | Images | GPU-hours |
|---|---|---|---|
| Whole-image vectors, corpus | 1,000 per second | 3 billion | 833 |
| Whole-image vectors, owned set | 1,000 per second | 500 million | 139 |
| Region proposals and vectors | 100 per second | 3 billion | 8,333 |
| Detector on everything | 50 per second | 3 billion | 16,667 per object group |
| Detector on candidates | 50 per second | 5 million | 28 |
| Vision-language model on everything | 2 per second | 3 billion | 416,667 |
| Vision-language model on unclear cases | 2 per second | 200,000 | 28 |

- **One-time encoding:** The first three rows add up to about 9,300 GPU-hours, or 47 hours on 200 GPUs. Every later request reuses the result.
- **Reading speed:** 200 GPUs x 1,000 images x 200 KB = 40 GB per second for whole-image encoding. Storage may limit this step before the GPUs do.
- **Daily growth:** 10 million images become about 6 million after copies are removed. Region encoding needs 6 million / 100 = 60,000 GPU-seconds, or 17 GPU-hours per day.

**Rarity and labels:**

- **Positives:** 3 billion / 100,000 = 30,000 images contain a typical target.
- **Random labeling:** 10,000 random images contain 0.1 positives on average, so random sampling cannot start the search.
- **People:** 10,000 judgments x 10 seconds = 28 hours per object.

## **API:**

```text
POST /v1/search            {text?, example_image_ids?, filters, limit}
    -> ranked (image_id, box, score)            quick, under 1 second

POST /v1/object-jobs       {name, definition, text?, examples?, label_budget, min_precision, request_key}
GET  /v1/object-jobs/{id}  -> state, round, labels used, precision and recall with intervals
GET  /v1/object-jobs/{id}/results?cursor=

POST /v1/novelty-jobs      {corpus_snapshot, reference_snapshot, output_size, request_key}
GET  /v1/novelty-jobs/{id}/results?cursor=   -> image_id, score, reason, nearest owned images

POST /v1/labels            {task_id, answer, box?, labeler_id, guideline_version}
```

The `request_key` makes a retry return the existing job. A job is tied to fixed snapshots, so its result can be reproduced.

## **Data model:**

- **image:** `image_id`, `uri`, `sha256`, `phash`, `source`, `license`, `caption`, `ingested_at`, `copy_group_id`, `state`
- **vector:** `image_id`, `region_id`, `box`, `encoder_version`, `cell_id`, `values`
- **concept:** `concept_id`, `version`, `definition`, `text_queries`, `example_ids`
- **label:** `concept_id`, `concept_version`, `image_id`, `box`, `answer`, `labeler_id`, `pick_reason`, `pick_probability`, `split`
- **job:** `job_id`, `kind`, `corpus_snapshot`, `reference_snapshot`, `model_versions`, `config`, `state`
- **result:** `job_id`, `image_id`, `score`, `reason`, `nearest_ids`

Images and full vectors live in object storage. Metadata lives in a columnar table that is partitioned by ingest date. The compressed vectors live in the search shards.

Two label fields matter most. `pick_reason` says why a person saw the image. `pick_probability` is filled only for random audit samples, and it lets us compute unbiased estimates.

## **Architecture:**

```text
 5B images
    |
 [1] safety check, decode, hashes, junk filter
    |
 [2] copy groups (one image per group) ------> 3B images
    |
 [3] frozen encoder: 1 image vector + ~8 region vectors
    |
    +--------------> vector store (27.6 TB) + compressed index (1.94 TB)
    |                                |
    | NOVELTY                        | OBJECTS
    v                                v
 [4] put corpus and owned set    [7] text, example, caption and region search
     into the same 1M cells          |
    |                            [8] small classifier scores all regions <--+
 [5] distance to owned data          |                                      |
     + support + quality         [9] detector on top 5M                     |
    |                                |                                      |
 [6] varied pick per cell        [10] vision-language model on unclear      |
    |                                |                                      |
    v                                v                                      |
 1M novel images                 results with boxes      labels, 5 rounds --+
    |                                |
    +-------> [11] random audits: precision, recall, value to training <----+
```

### ML framing

- **Novelty:** Estimate the probability that a person would say "this shows something our data lacks". Then choose a set, because the value of one image depends on the others already chosen.
- **Object search:** For each image and object, estimate the probability that at least one region shows the object. This is extreme class imbalance, with about 1 positive in 100,000.

### Labels

- **Novelty label:** Show a candidate beside its 5 nearest owned images. Ask whether it adds something new, repeats them, or is junk.
- **Object label:** Ask for yes, no or unclear, and a box for each yes. The definition lists hard cases, such as toys, drawings and partly hidden objects.
- **Quality:** Two people label every audit item, and a third settles disagreements. Hidden test items check each labeler.
- **Split:** Assign the split by copy group. Copies must never sit in both training and test data.

### Features

- **Visual:** Use the whole-image vector and the region vectors from one frozen encoder trained on images and text.
- **Novelty features:** Use similarity to the nearest owned image, mean similarity to the 10 nearest, the cell's share in each set, the number of corpus neighbors and a quality score.
- **Object features:** Use the region vector, the text similarity and the caption match. Captions are weak evidence, because they are often missing or wrong.

### Models and baselines

| Job | Baseline | First model | Later model |
|---|---|---|---|
| Novelty | Random images after copy removal | Distance to the nearest owned image | Logistic regression on the novelty features, then varied selection |
| Object | Caption keyword match | Text query against region vectors | Logistic regression on region vectors, then a detector |

## **Deep dives:**

### 1. Removing copies

I use three passes, from cheap to costly:

1. Equal SHA-256 values find identical files.
2. Equal perceptual hashes find many resized and recompressed copies. I compare small thumbnails before I group two images, because blank images often share one hash.
3. Vector similarity inside each cell finds cropped and edited copies.

The third pass is affordable because of the cells. With 1 million cells, an average cell holds 3,000 corpus images. All pairs inside cells come to 3 billion x 3,000 / 2 = 4.5 trillion comparisons, or 2.3 x 10^15 multiply-adds. At an assumed 10^13 useful multiply-adds per second, one GPU does the arithmetic in about 4 minutes. Real cells are uneven, so I split the largest ones. I also check a few neighboring cells to catch pairs near a border.

High similarity alone does not prove a copy. Two photos of different plain mugs can look very close. I therefore set the threshold from labeled pairs, and I keep the whole group in the metadata.

### 2. Scoring novelty

**Distance to owned data:** The owned set uses the same cells, with about 500 images per cell. Checking 8 cells per corpus image gives 3 billion x 8 x 500 = 12 trillion comparisons. That is also a small batch job once the vectors are loaded.

**Why distance is not enough:** The farthest images are often static, screenshots of errors or corrupted files. A useful new image has three properties:

1. It is far from owned data.
2. It has support, which means at least 5 similar images from different sources in the corpus.
3. It passes the quality filter.

Images that are far away and have no support go to a separate lane. This lane fills at most 5% of the output, and people review a sample of it. A truly unique image can therefore still be found, but junk cannot fill the result.

**Missing topics:** An image can be mildly new while its whole topic is rare in our data. For each cell I compute this ratio, with a small constant added to avoid division by zero:

```text
cell_gap = log( share of corpus in the cell / share of owned set in the cell )
```

A high value marks a topic that the corpus covers and we do not.

**From score to set:** A logistic regression turns the features into P(novel), using the 5,000 novelty judgments. The selector then picks greedily. Each pick lowers the value of similar images, so one new topic cannot take every place. Each cell also has a maximum share.

### 3. Finding the first positives

Text search over region vectors gives the first candidates. I run several phrases, the example images and the caption match, and then merge the lists. Merging protects against one weak phrase.

If the text query fails, the encoder may not know the object. I then ask for 20 example images, or I search for its usual surroundings. Generated images can serve as queries, but I never count them as found positives.

### 4. The label loop

The budget of 10,000 judgments is split into four parts. I spend 500 on first labels, 5,250 on 5 rounds of 1,050, and 4,000 on 2,000 audit images that two people judge. The last 250 pay for third opinions.

Each round does the following:

1. Train a logistic regression on the frozen region vectors. It trains in seconds and resists overfitting better than a large model.
2. Score all region vectors.
3. Choose 1,050 images: 40% with top scores, 40% near the decision boundary and 20% from regions of the space with few labels.
4. Limit each copy group and each cell, so the batch stays varied.

**Scoring everything is realistic:** A linear classifier needs 27 billion x 512 = 1.4 x 10^13 multiply-adds, which is seconds of GPU arithmetic. Reading 27.6 TB at 40 GB per second takes about 12 minutes. A full scan has no search-index error, so I use it for mining jobs. The approximate index serves quick searches.

Hard negatives matter most. A round that shows red posts teaches the classifier more than 1,000 random skies do.

### 5. Checking candidates

The scan sends the best 5 million images to an open-vocabulary detector, which accepts a text name and returns boxes. The detector and the classifier scores are combined and calibrated. About 200,000 unclear images go to a vision-language model with a fixed yes-or-no question. Its answer is one more feature. It is not treated as truth, because it can share the encoder's mistakes.

### 6. Measuring precision and recall honestly

Loop labels were chosen on purpose, so they cannot measure quality. I use the 2,000 audit images, which are random inside each score group of the 5 million candidates. This worked example uses invented counts:

| Group | Images | Audited | Positives found | Estimated positives |
|---|---|---|---|---|
| Accepted | 22,000 | 400 | 380 | 20,900 |
| Unclear but rejected | 200,000 | 1,000 | 20 | 4,000 |
| Other rejected candidates | 4,778,000 | 600 | 0 | unknown, near zero |

- **Precision:** 380 / 400 = 95%, with a 95% interval of about 2 points either way. The true value could be near 93%, so I raise the acceptance threshold until the lower end of the interval clears 95%.
- **Recall inside the first two groups:** 20,900 / (20,900 + 4,000) = 84%.
- **The weak spot:** Zero positives in 600 only shows that the rate is below about 0.5%. That limit still allows about 24,000 hidden positives among the rejected candidates. The audit also never samples the 2.995 billion images that the scan left out. The audit alone therefore cannot prove high recall.

I report three figures so that nobody trusts one weak number:

1. **Audit recall:** This is the 84% above, with its stated limit.
2. **Recall on known positives:** I hide positives that came from an independent source, and I count how many the system finds.
3. **Two-channel estimate:** Suppose captions find 8,000 true images, vision finds 20,000, and both find 6,400. The estimated total is 8,000 x 20,000 / 6,400 = 25,000. The union is 21,600, so estimated recall is 86%. This needs the channels to be independent. Easy images are found by both, so the true recall is probably lower.

### 7. Offline and online metrics

- **Novelty offline:** Track the share of picks that people call new, the share of junk, the copy rate inside the output, and the number of cells covered.
- **Object offline:** Track precision, the three recall figures, box overlap, and results by object size and by source.
- **The deciding test:** Train the same model on equal amounts of mined data and random data without copies. Use at least 3 seeds. Compare accuracy on fixed test sets, including rare slices and an unchanged general test.
- **In production:** Track accepted images per label hour, cost per accepted image, time per job, search p95 latency, and how often users reject results.

### 8. Serving and updates

- **Quick search:** The service encodes the query and visits 64 cells on 10 shards. A cell holds about 27,000 vectors, so this is 1.7 million codes in total. It reranks the best 2,000 with full vectors.
- **Daily batch:** New images pass through the same stages and enter a small fresh index. A nightly job merges it.
- **Standing requests:** Each saved object classifier scores the new images each day, so finished jobs keep improving.
- **Encoder change:** Vectors from two encoders cannot be compared. I build a second index, retrain the small classifiers from stored labels, compare on the audit sets, and then switch.

### 9. Feedback loops and safety

- **Moving reference:** Accepted images join the owned set. The next run then treats them as known, which is the behavior we want.
- **Blind spots:** The encoder hides what it cannot represent. I keep a small random sample in every labeling round, and I compare with a second encoder each quarter.
- **Harmful material:** Novelty mining favors unusual images, so it can bring up more harmful ones. Known illegal content is matched and handled under the legal process before any person sees the queue. Labelers can blur and skip images.
- **Privacy:** Requests for a named private person or for face identity are refused. Object requests are logged and reviewed.
- **Rights and removal:** License filters run before selection. A removal request deletes the image, its vectors, its labels and its place in future exports.
- **Test leakage:** Mined images are compared with every test set, and near copies are blocked from training.

## **Trade-offs:**

| Choice | Benefit | Cost | When to switch |
|---|---|---|---|
| Frozen shared encoder | One pass serves every request. | It misses details that it was not trained to see. | Fine-tune when several objects fail for the same reason. |
| Region vectors | Small objects are found. | They cost 9 times the storage and 10 times the encoding time per image. | Use whole-image vectors only when targets fill the frame. |
| Full scan for jobs | It has no index error. | It reads 27.6 TB. | Use the index for quick search or a much larger corpus. |
| Funnel | It needs 28 detector GPU-hours, compared with 16,667. | A positive lost early never returns. | Run a detector on everything for a fixed list of many objects. |
| Support rule | It removes junk. | It can hide a truly unique image. | Raise the 5% lane when rare events are the goal. |
| 2,000 audit images, judged twice | The quality claims can be defended. | Fewer labels train the classifier. | Cut the audit only for internal exploration. |

## **Failure modes and monitoring:**

| Failure | Signal | Response |
|---|---|---|
| Novel output fills with junk. | The junk share rises in the audit. | Retrain the quality filter and raise the support rule. |
| One website dominates the output. | One source holds a large share. | Limit each source, and count support by source. |
| The classifier learns the background. | It finds roads and misses hydrants indoors. | Add varied positives and negatives with the same background. |
| The object definition drifts. | Labelers disagree more often. | Version the definition and relabel the disputed images. |
| A shard is down. | Search returns fewer cells than planned. | Use the replica, and mark the result as partial if none exists. |
| A batch job stops halfway. | A partition has no completion marker. | Rerun that partition. Writes use the image ID and version, so repeats are safe. |
| Encoder versions mix. | Two versions appear in one cell. | Reject the write, because each index accepts one version. |
| New data changes in kind. | Cell shares move, and distances grow. | Rebuild the cells, and refresh the thresholds with new audits. |

## **Follow-ups:**

The source reports no follow-up questions. These answer the practice probes in `question.md`.

1. **Novel or broken?** A broken image has poor quality and no similar images from other sources. A new topic usually has several. The unsupported lane catches the exceptions, and people check it.
2. **First positives at 1 in 100,000?** Random sampling finds 0.1 positives in 10,000 labels. I start from text, captions and example images, and then let the loop widen the search.
3. **Recall with an unknown total?** I use random audits by score group, hidden known positives and the two-channel estimate. I state that rare misses in the huge low-score group stay hard to see.
4. **Why not run a large model on everything?** A detector would need 16,667 GPU-hours per object group, and a vision-language model would need 416,667. The funnel spends about 56 on both together.
5. **Tiny objects?** Whole-image vectors lose them. I encode overlapping crops at higher resolution, raise the number of regions, and report recall by object size.
6. **Is mined data worth it?** I compare models trained on equal amounts of mined and random data. If the mined set does not win on the rare slices, or if it hurts the general test, I do not ship it.
7. **New encoder?** I build a second index beside the first. Labels belong to images and boxes, so they survive, and the classifiers retrain in seconds.
8. **Daily growth?** Encoding needs about 17 GPU-hours per day. The fresh index makes new images searchable, and saved classifiers score only the new vectors.
9. **Only 500 labels?** I use 100 first labels, 2 rounds of 100 and 200 audit labels from one person each. Precision at 95% then has a margin of about 3 points if all 200 audits check accepted images. I would promise precision and make no strong recall claim.
10. **Training the miner on its own output?** It would find more of what it already finds. I train only on human labels, keep the random sample, and store why each image was shown.
11. **Hard or wrong, in the medical variant?** Both look surprising to the current model. A hard example becomes easy for a model that was trained on trusted medical data, and a wrong one does not. I use that gap as the score, and clinicians check a sample. The medical variant below gives the details.

### Reported variant: high-signal examples from a medical corpus

**The same skeleton, a new definition:** The source frames the same task on medical data, so I start again with the definition. I ask which model the data is for, which tasks it must do and which records we may use. My default is a language model that answers clinical questions, and a corpus of notes, reports and articles.

An example is high-signal when it meets all of these conditions:

1. **Allowed:** We have the right to use it, and no patient can be identified.
2. **Correct:** It agrees with trusted sources for its date.
3. **Relevant:** It carries clinical reasoning or facts, and it is more than a template or a billing line.
4. **Not known yet:** The current model does poorly on it.
5. **Not repeated:** It adds a case that the chosen set lacks, such as a rare disease or a patient group with little data.

**Scale, with my own numbers:**

| Step | Assumed speed per GPU | Documents | GPU-hours |
|---|---|---|---|
| Remove identifiers | 1,000 per second | 200 million | 56 |
| Vectors, after half are removed as copies | 1,000 per second | 100 million | 28 |
| Large-model score on everything | 5 per second | 100 million | 5,556 |
| Large-model score on the best 5 million | 5 per second | 5 million | 278 |

Clinician time is the scarce resource. A budget of 2,000 judgments at 60 seconds each is about 33 hours of expert work.

**What changes in the pipeline:**

- **Privacy comes first:** Remove names, addresses and record numbers, and keep only the year of each date, before any other step stores the text. Replace the patient number with a random key, because later steps must group records by patient. Audit a random sample by hand, because an automatic tool misses some identifiers. Keep the raw data in a separate, restricted store, and log each access.
- **Copies:** Clinical notes often repeat earlier notes of the same patient. Group records by patient and keep the parts that are new in each visit.
- **Weak labels:** Diagnosis and procedure codes, and matches to a medical vocabulary, give cheap topic labels. Codes are written for billing, so treat them as hints.
- **Negation:** "No sign of pneumonia" is not a pneumonia case. A keyword search gets this wrong, so the filter must read the sentence.
- **Correctness check:** Retrieve trusted guidelines for each claim, and ask a model whether the text agrees, conflicts or cannot be judged. Keep the date of the guideline, because advice changes.
- **Hard against wrong:** High loss under the current model marks both hard and broken text. I also score the text with a copy of the model that was trained on a small trusted set. The useful examples are hard for the first model and easier for the second.
- **Balance:** Common conditions would fill the output. Set a cap for each condition, age group, sex, language and hospital, and report what is still missing.

**Measurement:** Split the data by patient and by hospital, so that no patient is on both sides. Train on equal amounts of mined and random text, and compare on clinical test sets that clinicians wrote. Report rare conditions and patient groups apart from the average. Also test whether the model repeats text from a record, because that would leak private data.

**Safety:** The mined set can teach wrong care with great confidence. Clinicians approve the definition and the audit, and the trained model gets its own clinical safety review before any use with patients.

**If the corpus is medical images:** Keep the image design above. Use an encoder trained on medical images, split by patient, and watch for scanner marks or hospital labels that the model could learn in place of the disease.

### Practice variants

**Variant, text corpus:** Remove copies with shingles and MinHash. Split documents into short claims, retrieve similar claims from the owned set, and ask a model whether the new claim is already stated, conflicts or is new. New does not mean true, so keep the source and check important claims.

**Variant, no reference set:** Novelty then means rare or varied inside the corpus. Use copy removal, cells and varied selection, and drop the distance to owned data.

**Variant, closed list:** With 1,000 permanent objects, train one detector that covers them all. One full pass of 16,667 GPU-hours then costs about 17 GPU-hours per object, so the full pass becomes reasonable.

**Variant, video:** Split each video into shots and keep a few frames per shot. Remove similar frames inside a video first. Add a motion vector for targets that are actions, and return time ranges.

## **What a strong answer shows at each level:**

The source has no level tag. This guide is my own judgment.

- **Mid-level:** The candidate defines novelty before drawing boxes, removes copies, builds an embedding index and adds a human check. The candidate names precision and recall.
- **Senior:** The candidate separates the two jobs and shares the vectors. The candidate shows why random labeling fails, handles small objects with regions, runs a label loop with hard negatives, and keeps the audit apart from training.
- **Staff:** The candidate asks what the data is for and proves its value against random data. The candidate explains the limits of recall estimates, does the funnel cost arithmetic, notices that a full linear scan is cheap, and plans for encoder changes, removal requests and harmful content.

**Mistakes to avoid:**

- Do not draw the pipeline before you have a written definition of "novel" or "useful".
- Do not equate "far away" with "useful".
- Do not report precision on the labels that the loop selected.
- Do not run the largest model on every image without showing the cost.
- Do not spend the round on vector database brands.

**A 60-minute plan:** The report calls this an onsite system design round and gives no length, so confirm it. Use 8 minutes for the definitions, 5 for scale, 10 for the diagram, 12 for novelty, 15 for the object loop and 10 for measurement and safety.
