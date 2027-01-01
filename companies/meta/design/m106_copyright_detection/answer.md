# m106 answer: Image and video copyright detection

**Short version:** Treat this as copy detection against a registry, followed by a rights decision. Catch exact and near-exact copies with hashes. Find edited copies with a contrastively trained embedding and approximate nearest neighbor (ANN) search. Confirm each candidate with a verifier that locates the copied region. Then let a rule layer check ownership and licenses before any action. For video, match frames and then align them in time.

**Plan for 45 minutes:** Spend 5 minutes on scope, 4 on arithmetic, 4 on framing and labels, 9 on the main diagram, 18 on adversarial edits and partial copies, and 5 on metrics and failures. The basic pipeline should be on the board by minute 22, because the source says that the second half of the round is about adversarial edits.

**The pipeline in one line:** The source expects this chain: an image embedding from a pretrained VLM, an ANN index over the registry, a similarity threshold, and a check of the uploader against the registry owner. Around it sit a registry update path, human review by model confidence, and thresholds per region. This answer keeps that chain and adds a hash stage before it and a verifier after it.

All sizes, throughputs and targets below are design assumptions unless a line says otherwise. The named public methods come from general knowledge, so check them before you quote details.

**Clarify:**

| Question | Choice here |
|---|---|
| Does "violates" mean a copy or a legal finding? | The model finds copies. Rules and people decide what is allowed. |
| Is there a registry of protected works? | Yes. Rights holders submit works with ownership and license terms. |
| Must the check block publishing? | Images are checked within 1 second at p95. Videos start with limited reach until the check ends. |
| Which edits count as a copy? | Crops, filters, text overlays, flips, borders, collages, screenshots and speed changes count. |
| Which types of copy are in scope? | All four below. I would agree on this list before I draw anything. |
| Is a new photo of the same scene a copy? | No. This is the most important negative case. |
| Which error is worse? | A false automatic block harms a creator directly, so precision is fixed first and recall is maximized under it. |

**Types of copy, and the part that finds each one:**

| Type | Example | Main part of the design |
|---|---|---|
| Exact | The same file, or the same pixels saved again | Hash lookup |
| Transformed | Crop, filter, mirror, text overlay | Copy-tuned embedding plus the verifier |
| Partial | One cell of a collage, a picture inside a picture | Region vectors and the copied region from the verifier |
| Re-captured | A phone photo of a screen or a print | Training on re-captured images, then straightening the picture before the check |

**Scale:**

**Uploads:**

- Images arrive at 500M / 86,400 = about 5,800 per second. The peak is 3 times that, or about 17,400 per second.
- Videos arrive at 50M / 86,400 = about 580 per second, with a peak of about 1,740 per second.
- Video content is 50M x 30 s = 1.5B seconds per day. One frame per second gives about 17,400 frames per second on average and 52,000 at peak.
- Dropping near-identical neighboring frames keeps about half, so about 26,000 frames per second need embeddings at peak.

**Embedding compute:**

- Each image gives 6 views: 1 full view and 5 regions. The peak is 17,400 x 6 = about 104,000 views per second.
- Adding video gives about 130,000 embeddings per second.
- One GPU is assumed to embed 2,000 views per second. The peak needs 65 GPUs, or about 109 at 60% utilization.

**Reference index:**

- Images give 100M x 6 = 600M vectors.
- Videos give 5M x 600 s = 3B sampled frames. Shot-based selection keeps about one third, or 1B vectors.
- The total is 1.6B vectors. At 256 dimensions in float16, one vector takes 512 bytes, so the raw set is about 819 GB.
- Product quantization stores each vector in 32 bytes, and an 8-byte id brings it to 40 bytes. The compressed index is 64 GB before overhead.
- Eight shards hold 200M vectors each, which is about 8 GB per shard.

**Search compute:** Memory is small here, and CPU sets the fleet size.

- Every query goes to all 8 shards, so the peak is about 1.04M shard queries per second.
- A shard has 65,536 inverted lists, so one list holds about 3,050 vectors. Probing 32 lists scans about 97,700 codes.
- The fleet scans about 1.0 x 10^11 codes per second. At an assumed 200M codes per second per core, that is about 510 cores, or 1,020 at 50% utilization.
- With 64-core machines, 8 shards x 2 replicas = 16 machines just covers the load. I would run 3 replicas, or 24 machines, to survive a failure. A benchmark must confirm the scan rate.

**What precision really demands:**

- There are 550M uploads per day, and 0.5% of them match, which is 2.75M.
- At 90% recall, the system finds 2.475M true matches.
- At 99.5% precision, it may make about 12,400 false matches per day.
- There are 547M non-matching uploads, so the false positive rate per upload must be about 2.3 in 100,000.

This number shapes the design. An embedding threshold alone is unlikely to reach it, because each upload is compared with 1.6B vectors. The verifier is there to close that gap.

**Human review:** If 0.02% of uploads fall in the uncertain band, reviewers see 110,000 cases per day. At 1 minute each, that is about 1,830 hours, or roughly 280 people with 6.5 productive hours per day. The width of the uncertain band is therefore a budget decision.

**API:**

```text
POST /v1/checks
  { upload_id, media_type, media_ref, uploader_id, regions[], idempotency_key }
  -> 200 { check_id, state: "DONE", decision }            (most images)
  -> 202 { check_id, state: "PENDING" }                   (videos, slow images)

GET /v1/checks/{check_id}
  -> { state, decision, matches: [ { reference_id, kind, upload_region,
       reference_region, upload_time, reference_time } ] }

POST /v1/references
  { owner_id, media_ref, ownership_proof, territories[], policy, licensees[] }
  -> 202 { reference_id, state: "VALIDATING" }

DELETE /v1/references/{reference_id}
POST /v1/disputes   { check_id, reason, evidence }
```

- `decision` is one of ALLOW, LIMIT, BLOCK, CLAIM or REVIEW. CLAIM means that the post stays up under the owner's chosen terms.
- The check API is internal. The uploader sees which work matched and how to dispute it, but never a score. A visible score would help an attacker tune edits.
- The idempotency key makes a retried upload return the first result.

**Data model:**

| Store | Key | Main fields | Notes |
|---|---|---|---|
| Reference registry | reference_id | owner, media pointer, policy, territories, licensees, state | Relational store. This is the source of truth for rights. |
| Reference vectors | (model_version, vector_id) | reference_id, region or timestamp, code | Sharded ANN index in memory, with full vectors on SSD. |
| Hash table | perceptual hash bucket | reference_id, full hash | Serves the exact and near-exact stage. |
| Upload vectors | (day, upload_id, view) | code, timestamp | Cheap SSD storage for later scans. |
| Decisions | check_id | versions, matches, scores, thresholds, action | Append-only, so that any action can be explained. |
| Labels | pair_id | verdict, label source, sampling weight | Feeds training and evaluation. |

Upload vectors take (500M x 6 + 750M) x 40 bytes = 150 GB per day, or about 55 TB per year. When a user deletes a post, its vectors are deleted too.

**Architecture:**

```text
 upload --> media store --> check orchestrator
                                 |
                      [1] hash lookup ----- strong hit ------+
                                 | no hit                    |
                      [2] frames / regions                   |
                                 |                           |
                      [3] embedding service (GPU)            |
                                 |                           |
                      [4] ANN index (8 shards x 3)           |
                                 | candidates                |
                      [5] verifier: region or time align <---+
                                 | match + coverage + probability
                      [6] rights rules (owner, license, region)
                                 |
              +---------+--------+--------+---------+
            ALLOW     LIMIT    CLAIM    BLOCK     REVIEW
                                 |                   |
                          notice + dispute ---> human decision
                                                     |
                                       label store --> training, thresholds

 rights holder --> reference intake --> validation --> hash + vectors
                                                     --> delta index --> main index
                                                     --> scan of past uploads
```

**Image latency budget at p95:**

| Step | Budget |
|---|---|
| Fetch and decode | 150 ms |
| Hash lookup | 10 ms |
| Region proposals and embedding, with batching | 150 ms |
| ANN search on all shards | 60 ms |
| Verification, only for uploads with candidates | 300 ms |
| Rights rules and write | 50 ms |
| Total | 720 ms |

Adding the p95 values gives a rough planning figure. The remaining 280 ms covers queues and retries.

**Verifier load:** Suppose 2% of images pass the loose retrieval floor with 10 candidates each. The peak is 17,400 x 0.02 x 10 = about 3,500 pairs per second. At an assumed 500 pairs per second per GPU, that needs 7 GPUs, or 12 at 60% utilization. This counts images only. Video verification runs in the queue and needs its own estimate.

**Deep dives:**

### 1. Framing

The task has three questions, and only the first two belong to a model.

1. **Retrieval:** Which registered works might this upload contain?
2. **Verification:** For one pair, is there a copied region, where is it, and how large is it?
3. **Rights:** Is this uploader allowed to use that work here? Rules answer this from the registry.

A single classifier that maps an image to "violation" would fail. Protection is a fact about ownership, and it cannot be seen in pixels. Such a model would also need retraining for every new work, while an index accepts a new work in minutes.

### 2. Labels

| Label source | Strength | Weakness |
|---|---|---|
| Synthetic edits of one image | Unlimited, exact regions are known | Edits may differ from real evasion |
| Reviewed pairs | Real behavior, trusted verdicts | Costly, and chosen by the current model |
| Upheld or rejected disputes | Real errors of the live system | Few people dispute, so the sample is biased |
| Random and score-stratified audits | Supports unbiased estimates with weights | Rare positives make it expensive |

- Labels are attached to pairs, and they record "copy" and "allowed" as separate fields. A licensed copy is still a positive for the model.
- Hard negatives matter most. Examples are two photos of one landmark, stock photos from one shoot, product shots, and memes on the same template.
- I split data by work, by owner and by time. A random split would put versions of one work on both sides and inflate the result.

### 3. Features and inputs

- **Retrieval inputs:** Pixels of the full image, regions from an object or picture-in-picture detector, and selected video frames.
- **Verifier inputs:** Both images, local descriptors, similarity, inlier count, and coverage of each side.
- **Decision context:** Ownership, license, territory and earlier dispute results are inputs to the rules.
- **Excluded inputs:** Uploader history does not change the match probability. It may only affect review priority, because the same pixels should get the same match result for everyone.

### 4. Baseline and models

1. **Baseline:** A cryptographic hash finds identical files, and a perceptual hash such as PDQ finds light edits. This is cheap and easy to explain, but large crops and overlays break it.
2. **Second baseline:** A frozen general vision encoder with ANN search. The source describes embeddings from a vision-language model (VLM) plus ANN lookup as the common approach.
3. **Proposed embedding:** Start from that vision encoder and fine-tune it for copies with a contrastive loss.

**Why fine-tune:** A VLM embedding is trained to match meaning. Two different photos of one bridge should be close for search, but they must be far apart for copy detection. The training goal has to change from "same subject" to "same source image".

**How to fine-tune the VLM:** A model such as CLIP was trained to match images with captions. I keep its vision encoder and drop the text encoder, because no caption is needed here.

1. **Start small:** Train a new projection head and low-rank adapters (LoRA) on the last blocks. Unfreeze more layers at a low learning rate only if the held-out recall still grows.
2. **Positives:** Two edited versions of one source image, with edits from the attack table in section 10. The mix gets harder during training, and two or three edits are stacked on one image.
3. **Negatives:** Other images in the batch, plus mined hard cases. The most useful hard cases are different photos of one scene, and different photos that carry the same text.
4. **Keep what already works:** A small penalty on the distance to the original embedding slows forgetting, since the registry covers many kinds of images.
5. **Stop on the right test:** I watch recall at the fixed false positive rate for each edit type. Average contrastive loss can improve while one attack gets worse.
6. **After training:** Calibrate again, embed the registry again, and switch with the plan in follow-up 8.

**Loss:** For an anchor q, its edited copy p, and negatives n, I use InfoNCE:

```text
L = -log( exp(q.p / t) / ( exp(q.p / t) + sum over n of exp(q.n / t) ) )
```

- Vectors have unit length, and t is a temperature such as 0.05.
- Negatives come from the batch and from mined hard cases. Known duplicates in the batch are masked, since they would be false negatives.
- An added spread term keeps vectors from crowding together, which makes one distance threshold more useful. Published copy-detection descriptors such as SSCD use this idea.

**Score normalization:** Some images, such as plain text or sky, are close to everything. I subtract a scaled average of the query's similarity to its nearest items in a fixed background set. A match must then stand out from the background.

### 5. ANN lookup

- The index uses inverted lists with product quantization. HNSW gives high recall, but its graph and larger vectors use far more memory at 1.6B items.
- The compressed search returns the top 100 per query. Re-scoring all of them would cost 13M SSD reads per second at peak, which is too many.
- Only results above a loose floor are re-scored with full vectors. If 2% of queries pass with 20 results each, that is 52,000 reads per second.
- New references enter a small delta index within 5 minutes. Every query searches both indexes, and a nightly job merges them.
- Retrieval recall is measured against exact search on a sample. This separates index loss from model loss.

### 6. Verification and partial images

A partial copy has two directions, and each needs a different view:

| Case | View that finds it |
|---|---|
| The upload is a crop of the reference | The full upload matches a reference region |
| The reference sits inside a collage | An upload region matches the full reference |
| A part of the reference sits inside the upload | An upload region matches a reference region |

The verifier then works on each candidate pair:

1. It matches local descriptors between the two images.
2. It fits a geometric transform with RANSAC, which ignores matches that do not agree on one transform.
3. It reports the number of agreeing points and the copied region on both sides.
4. A small pairwise network handles cases with few keypoints, such as smooth images or heavy filters.
5. A calibrated model combines the signals into one probability.

I report two coverage values. **Upload coverage** is the share of the upload that is copied. **Reference coverage** is the share of the protected work that is used. A full painting in the corner of a room photo has low upload coverage and high reference coverage. Policy needs both values.

Shared material needs a mask. A common logo, border or meme template can match thousands of references, so matches limited to such regions do not count.

**A 3 by 3 collage:** The six standard views are not enough for this case, because nine cells need nine region views. One cell covers 1/9 of the frame, or about 11%. In a 224-pixel input it is only about 75 pixels wide, so the full-image vector is a blend of nine pictures and is unlikely to match any one of them.

1. A cheap check looks for long straight seams that split the frame into a grid.
2. When it finds a grid, each cell is cut from the original file at full resolution and gets its own vector. If 2% of images are grids, this adds 0.02 x 9 = 0.18 views per image, which is 3% more than the 6 standard views.
3. One confirmed cell is enough to report a match. The result names the cell, with an upload coverage of about 11% and a reference coverage of up to 100%.
4. Nine tests give nine chances for a false match, so the threshold per cell is stricter. Section 7 gives the numbers.
5. The action applies to the whole post, because the platform acts on posts and not on cells. The notice shows the cell, so the user can replace it and post again.

Collages without clear seams go through the region detector or the region vectors of section 8.

### 7. Thresholds per region, review bands and registry updates

**Three bands:** The verifier returns one calibrated probability, and two thresholds split it. Above the upper one, the rights rules act without a person. Between the two, the case goes to review. Below the lower one, the post goes out, and a random sample is still audited.

**Region as a part of the image:** An upload with several views has several chances for a false match. The target is 2.3 false matches per 100,000 uploads. With 6 views, each view may use at most 2.3 / 6 = about 0.38 per 100,000, which is a safe bound even when the views are correlated. With 15 views for a 3 by 3 grid, the limit is about 0.15 per 100,000. Small regions also hold less evidence, so I set thresholds by region size on labeled data, and a small region needs more agreeing keypoints.

**Region as a country:** The match probability means the same thing everywhere. The thresholds and the actions can differ, because licenses, legal duties and reviewer capacity differ by country. Each country has a row in the configuration with its two thresholds and its allowed actions. A country with few labeled pairs starts with the global thresholds and a wider review band, until its own audits are large enough.

**Registry updates:**

| Change | What happens |
|---|---|
| New work | Validate ownership, compute hashes and vectors, and write to the delta index within 5 minutes. Then scan past uploads (follow-up 7). |
| New owner or license | Update only the registry row. The vectors do not change, and the next check uses the new terms. |
| Removed work | Mark the row as inactive at once, so the rules ignore its matches. The nightly merge then drops its vectors. |
| Wrong registration | Pause the reference, and review the actions that it caused. |

### 8. One model for everything

In one report, the candidate proposed a segmentation model followed by a similarity model, and the interviewer kept asking for one model. If I get this question, I offer the single model at once, and then I say what it costs.

**Design:** One vision transformer reads the image once and returns a fixed set of outputs.

```text
image --> shared encoder --> patch features --+--> 1 full-image vector
                                              +--> 5 to 16 region vectors, each with a box
                                              +--> 1 "pasted region" score per box
```

- The region vectors come from a small attention layer with learned queries. Each query gathers the patches of one region, so segmentation becomes a part of the encoder.
- **Training data:** I paste known images into other images, so the true box and the true source are known for free.
- **Training loss:** The contrastive loss runs on the full-image vector and on each region vector that is matched to a pasted source. A box loss and a pasted-region loss are added with weights.
- **Search:** All vectors share one space and one index, so a region of an upload can match a full reference or a region of it.
- **Check of a candidate pair:** The same patch features are compared between the two images, and a geometric fit tests whether the matches agree. The fit is arithmetic and not a second learned model.

**What it gains:** The image goes through the encoder once. The image peak of 17,400 passes per second needs about 9 GPUs at 2,000 passes per second, or about 15 at 60% utilization, where 104,000 views needed 52 and 87. There is one model to train, version and release. A detector cannot drop a region before the similarity step sees it, which is the main weakness of the two-model chain.

**What it costs:** The number of region vectors is fixed, so a busy collage can have more regions than outputs. A small cell covers few patches, so very small copies need a higher input resolution, and that raises the cost per pass. The losses compete, so a release can improve the boxes and hurt the matches. Errors are also harder to trace than in a chain.

**How I would decide:** My main design keeps the crops, because each part can be tested alone. I compare both designs on the same test set, by region size, and I move to the single model when it holds recall on cells of about 11%. If only the grid case misses the target, I keep the single model and add the grid route of section 6.

**Short reply for the room:** "Yes, one model works. I would fold the segmentation into the encoder, so it returns one vector for the image and one vector with a box for each region. I train it on pasted images, where I know the box and the source. I lose some recall on very small regions, and I would measure that first."

### 9. Video

1. Split the video into shots, sample at 1 frame per second, and drop near-identical neighbors.
2. Search each kept frame. Each hit is a triple of upload time, reference id and reference time.
3. Group hits by reference. A copied clip forms a line in the plane of upload time and reference time.
4. Find the best line with voting or dynamic programming. A slope of 1 is normal speed, and slopes from 0.5 to 2 cover speed changes.
5. Resample near the ends at 4 frames per second to locate the start and end.
6. Verify a few aligned frames with the image verifier.

**Very different lengths:** A single vector per video cannot work here. Take a 30-second upload copied from a 2-hour film. The copied part is 30 / 7,200 = about 0.4% of the film, so an average over the whole film hides it. The match must be made on segments.

- At 1 frame per second, the upload has 30 query frames and the film has 7,200 reference frames before neighbors are dropped.
- Each hit votes for an offset, which is the reference time minus the upload time. For a real copy at normal speed, up to 30 votes fall on one offset. Chance hits spread over thousands of offsets.
- Voting costs time proportional to the number of hits. With 100 hits per frame, that is 3,000 votes for this upload, and the length of the film does not matter after the index lookup.
- The score uses the number of matched seconds and the share of frames that agree inside the matched segment. It does not divide by the length of the longer video.
- I report both coverages. Here the upload coverage is close to 100% and the reference coverage is 0.4%. In the opposite case, a 2-hour upload holds a 12-second protected clip, and the reference coverage is the large one.
- Policy sets the shortest segment that counts, such as 5 seconds. Shorter hits go to review or are ignored.

Vectors for short windows are an alternative to single frames. Windows of 8 seconds with a step of 4 seconds give 5M x 600 / 4 = 750M reference vectors, compared with 1B frame vectors. They carry motion, but they locate the edges less exactly. I would keep frames first, because the image encoder already exists.

Time agreement is strong evidence. One matching frame may be a coincidence or a stock clip, but ten frames in the right order are very unlikely to be one. Case 5 in the question gives 12 aligned frames at 1 frame per second before duplicate frames are dropped.

Static video needs care, because one kept frame may stand for a long slide. Each kept frame therefore stores the duration that it covers. A mirrored clip is verified against a flipped frame. A reversed clip forms a line with a negative slope.

### 10. Adversarial edits

| Attack | Defense |
|---|---|
| Crop, border, filter, blur or stickers | Training edits, region views and local verification |
| Text placed over the image | Training with random text, a masked copy for the embedding, and local verification outside the text |
| Mirror or rotation | Train with flips and rotations, and let the verifier test both orientations. A flipped query for every view would double the search load above. |
| Picture-in-picture or collage | Region detector and region queries |
| Speed change, cuts or reordered clips | Several short line segments per reference |
| Phone photo or video of a screen or a print | Training data with perspective, glare and moire patterns, and straightening before the check |
| Small pixel noise built to move the embedding | Adversarial training, random resizing, and a second, different encoder in the verifier |
| Repeated uploads to probe the threshold | Rate limits, no visible scores, and grouping of near-identical attempts |
| Generated rework of an image | Search finds close copies only, and uncertain cases go to review |

**Text over the image:** The text does two kinds of harm. It hides pixels, and it can pull a VLM embedding toward the meaning of the words, because such models learned to read text in images.

- In training, one image with two different texts is a positive pair. Two different images with the same text are a negative pair. The second rule matters most, because it teaches the model that the words do not identify the picture.
- A text detector finds the text boxes. I embed the original image and a copy whose text patches are masked, and I search both when the text covers more than a set share of the frame.
- The verifier needs agreement only among keypoints outside the text boxes.
- Words such as "I own this" never change a decision. If a VLM writes a summary for reviewers, the text in the image is treated as data and never as an instruction.

**A phone photo of the original:** The photo adds perspective, glare, a color shift, a moire pattern and a background around the picture.

- A flat picture seen from an angle is related to the original by a homography, which is a transform with 8 free parameters. So the verifier fits a homography and not only a shift, rotation and scale.
- A detector for four-sided screens and prints proposes the picture area. I straighten that area and embed it as one more view.
- Resizing to the input size removes part of the moire pattern, and the training set includes real photos of screens and prints from several phones.
- The upload coverage may be low because of the background. The reference coverage is the value to use here.
- A new photo of a protected sculpture is another question. Its pixels were never in the registry, so this system does not find it, and I would say so.

**A one-minute pitch on contrastive training against attacks:** The source suggests preparing one. "I teach the encoder that two edited versions of one picture belong together and that everything else stays apart. The edits in training are the attacks that I expect: crops, text, collages, re-captures and small noise. I also add images that an attacker changed on purpose to fool the current model. Hard negatives, such as two photos of one landmark, stop the model from matching by subject. I then measure recall for each attack at one fixed false positive rate, and the weakest attack decides what I add next."

**Rules for the whole defense:**

- The defense is layered on purpose. One edit must fool the hash, the embedding, the regions and the verifier together.
- A red team keeps a fixed edit suite with several strengths per edit. I report recall for each edit, because an average hides the weak ones.
- Newly found evasions join training only after a copy is held out for testing.
- Some edits destroy so much of the work that a match is no longer useful. I agree on that limit with policy owners in advance.

### 11. Offline metrics

- **Retrieval:** Recall at 100 against labeled pairs, for each edit type and each region size.
- **Pair decision:** Recall at 99.5% precision is the main metric. Micro average precision over all pairs shows the whole curve.
- **Localization:** Overlap between predicted and true regions, or between time ranges.
- **Calibration:** Among pairs scored near 0.9, about 90% should be true copies.
- **Prevalence:** A test set with half positives overstates precision. I reweight results to the 0.5% live match rate.

**How much data a precision claim needs:** To show a false positive rate below 2.3 in 100,000 with 95% confidence and zero errors, the rule of three needs about 3 / 0.000023 = 130,000 clean negative uploads. Each one must run against the full index, because a small index hides false matches.

**Recall is harder:** A uniform sample of 10,000 uploads holds only about 50 true matches. I sample by score band and weight each case by its inverse sampling rate. I also upload seeded edited copies through the full path as a regular recall test.

### 12. Online metrics

| Metric | Purpose |
|---|---|
| Audited precision of automatic actions | Main safety limit |
| Views on matching content that had no action | Main harm metric, because views measure real exposure |
| Time from upload to decision | Checks the latency goal |
| Dispute rate and share of disputes upheld | Early sign of wrong blocks |
| Reviewer agreement and queue age | Health of the human step |
| Upload completion and creator retention | Guardrails |

A low dispute rate does not prove high precision, because many people never dispute. Random audits of actions give the trusted number.

**Launch order:** Run in shadow mode with no action, audit the results, act only through review, and then allow automatic action for the safest band. Each step has a rollback switch. An A/B test by uploader can miss effects between groups, since a blocked user may repost from another account. I would also compare matched regions or time periods.

### 13. Serving

- The GPU service uses small batches with a short wait limit. Exact re-uploads reuse cached vectors.
- The model runs in half precision, and I check recall per edit type after any quantization.
- Videos use a queue with priority by expected reach. Popular posts are checked first when the queue grows.
- Thresholds are configuration, with a version stored on every decision.

### 14. Feedback loops

- Reviewers see only what the model flagged. Training on that alone teaches the model its own blind spots, so random samples and seeded copies are always included.
- A blocked post produces no later engagement or reports. I log the sampling probability of each reviewed case and use it as a weight.
- Attackers adapt after each release. I watch recall by week on recent evasion cases and keep an old fixed test set for comparison.
- Reviewers see the matched regions but not the score, which reduces agreement by habit.

### 15. Safety and fairness

- **False claims:** A dishonest claimant could register public domain work. Intake requires proof, compares the work with existing references, and holds conflicts for review. New claimants begin with review-only actions.
- **Hot references:** A reference that suddenly matches thousands of unrelated accounts is paused and inspected.
- **Fair use:** Commentary, parody and news use depend on context. The system never decides these automatically. A VLM can summarize the context for a reviewer, but it does not take the action.
- **Due process:** Every action names the matched work and offers a dispute path. Legal counsel sets the notice and response rules for each country.
- **Privacy:** Vectors come from user content, so access is limited and deletion covers them.
- **Uneven errors:** I compare audited precision across regions, languages and content types.

**Trade-offs:**

| Choice | Gain | Cost | When I would switch |
|---|---|---|---|
| Registry matching, no violation classifier | Explainable, and new works need no training | Misses unregistered works | I would keep it, since rights are not visible in pixels |
| Copy-tuned embedding | Rejects same-scene photos | Needs its own training data | A frozen VLM is fine for a first launch with a strong verifier |
| Inverted lists with quantization | 64 GB of codes | Loses some retrieval recall | HNSW if the set were about 10M vectors |
| 6 views per image | Finds partial copies | 6 times the search cost | Fewer views if a detector shows no inner picture |
| Crops through a plain encoder | Simple parts that can be tested alone | 6 encoder passes per image, and a detector can miss a region | The single model of section 8, if it holds recall on small regions or if the interviewer asks for one model |
| Separate verifier | Precision and regions | Extra delay for 2% of images | Skip it only for exact file matches |
| Check before wide reach | Less exposure | Adds delay to posting | Asynchronous checks if creators see harmful delays |
| Review band | Fewer wrong actions | About 280 reviewers | Narrow it when audits show stable calibration |

**Failure modes and monitoring:**

| Failure | Detection | Response |
|---|---|---|
| ANN shard is down | Shard error rate, seeded copy recall | Use a replica. Mark checks as partial and run them again later. |
| Embedding service overload | Queue age, p95 delay | Keep the hash stage, limit reach, and finish the check later. |
| Query and index model versions differ | Version check on each query | Reject the query, because distances across versions have no meaning. |
| Bad threshold release | Action rate by hour, audit precision | Roll back the configuration and reverse affected actions. |
| One reference causes mass matches | Matches per reference | Pause the reference and send its cases to review. |
| Drift in upload style, such as a new filter | Score distribution, recall by edit | Add the edit to training and recalibrate. |
| Registry is unavailable | Rule lookup errors | Take no automatic block, and hold the match for a retry. |
| Decision log write fails | Missing check ids | Do not act until the record is stored. |

The default on failure is limited reach plus a later check. A full block without evidence would punish users for our outage. Unlimited reach without a check would make overload useful to attackers.

**Follow-ups:**

1. **Fine-tuning the VLM:** Keep the vision encoder, and train a new head and adapters with a contrastive loss. Positives are edited versions of one image, and hard negatives are different photos of one scene. Section 4 gives the six steps.
2. **A 3 by 3 collage with one bad cell:** Detect the grid, give each cell its own vector, and report the cell that matches. Use a stricter threshold per cell, because there are nine chances for a false match. The action covers the whole post, and the notice shows the cell. Section 6 has the details.
3. **Text over the image:** Train so that the words do not identify the picture, embed a copy with the text masked, and verify on the pixels outside the text. Section 10 has the details.
4. **A phone photo of the original:** Find the picture area, straighten it, embed it, and let the verifier fit a homography. Section 10 has the details.
5. **Videos of very different lengths:** Match frames or short windows, vote on the time offset, and score the matched segment. Never compare one vector per video. Section 9 works through a 30-second clip against a 2-hour film.
6. **One model only:** Offer one encoder that returns a full-image vector and region vectors with boxes. Name its cost on very small regions. Section 8 gives the design and a short reply.
7. **Work registered after copies exist:** Search stored upload vectors with the new reference. Suppose 200,000 references arrive daily with 20 vectors each, which is 4M queries. One year holds about 1.37 trillion upload vectors, or 6,844 partitions of 200M. The scan needs about 3,700 core-hours, or 155 cores all day. Reading 55 TB once per day needs about 630 MB per second. I would batch queries by list and scan recent and popular posts first.
8. **Model replacement:** Give each index a model version. Embed the 1.6B stored views again, which takes about 220 GPU-hours at 2,000 per second, plus decoding time. Run both indexes, compare them in shadow mode, recalibrate the thresholds, and then switch. Keep the old index until the rollback window ends. Upload history moves more slowly, with popular posts first.
9. **Licensed use, own posts and fair use:** The match result stays positive. The rule layer allows the owner, listed licensees and permitted territories. Possible fair use goes to a person.
10. **Recall with rare matches:** Use score-stratified samples with inverse weights, seeded edited copies, and an independent signal such as valid takedown notices that the system missed. Report confidence intervals.
11. **Dishonest claimants:** Ask for proof, detect conflicting ownership, limit new claimants to review-only actions, and suspend claimants with many rejected claims.

**What a strong answer shows at each level:**

One of the three related reports is for E5. The source does not say what it expects at each level, so the table is this bank's own judgment.

| Level | What the answer shows |
|---|---|
| E4 | The candidate gives a working path from embedding to ANN search to a threshold. The answer has a sensible contrastive setup, and it covers basic precision and recall with some help. |
| E5 | The candidate separates copying from rights without a hint. The answer adds a verifier, hard negatives, region views, a latency budget and arithmetic for the index. The candidate can defend a single model and has a concrete plan for clips of different lengths. |
| E6 | The candidate derives the needed false positive rate from the match rate. The answer covers unbiased audits, calibration, layered defenses, past-upload scans and index migration. |
| E7 | The answer also covers claimant abuse, policy across countries, review cost, a shared matching platform for other harms, and a staged launch with clear exit tests. |
| Research Scientist | The answer goes deeper on the loss, score normalization, adversarial evaluation, and an experiment that would show which part adds recall. |

A common weak answer is "embed, search, apply a threshold". It ignores same-scene photos, the rights question and the very low error rate that the scale requires.
