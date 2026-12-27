# b100 answer: Score batches of videos against keywords

**Short answer:** Keep uploads in a mutable draft, and turn a finished draft into an immutable version. Score each version with an asynchronous pipeline that encodes each video once, compares all pairs cheaply with embeddings, and reranks only the best candidates with a heavier model. Cache every expensive result by content, so that an edit pays only for what changed. Move a pointer to the new version only after its results are complete.

**Plan for 60 minutes:** Spend 5 minutes on questions, 5 on scale, 15 on the entities and versions, 10 on the upload and scoring flow, 20 on deep dives, and 5 on failures. Settle the entities before the workers, because version ownership decides how everything else is written.

## **Clarify:**

I would ask these questions, and I would continue with the stated choice if the interviewer has no preference.

| Question | Choice |
|---|---|
| Is the output a score per pair or one score per video? | The service returns both. |
| Is scoring interactive or in the background? | It runs in the background, with a p95 of 10 minutes for a new submission and 2 minutes for a typical edit. |
| How large are the videos? | The average is 60 seconds and 20 MB. The limit is 10 minutes and 2 GB. |
| Does an edit change the old version? | An edit creates a new version, and the old one stays readable. |
| What does the user see while a new version is scored? | The user sees the previous active version and a progress bar for the new one. |
| Does a person act on the scores? | A reviewer uses them to accept or reject matches. |

**Functional scope:** The service covers resumable upload, versioned submissions, scoring, results by video and by keyword, and comparison of two versions.

**Out of scope:** Public search over all videos, video editing and advertising delivery are separate systems.

**Correctness rules:** I would type these four rules early and check every later choice against them.

1. A sealed version never changes.
2. A version is created only when every file in it is uploaded and verified.
3. The active pointer names only a version with published results, and it never moves backward.
4. An incremental run gives the same scores as a full run with the same models.

## **Scale:**

All traffic and model speeds here are planning assumptions. I would measure the model speeds before buying hardware.

**Pairs:**

```
one version             50 videos x 1,000 keywords  = 50,000 pairs
versions per day        10,000 new + 20,000 edits   = 30,000
pairs per day           30,000 x 50,000             = 1.5 billion
average pair rate       1.5 billion / 86,400        = about 17,400 per second
```

**Cheap comparison:** Each video has about 20 segment vectors with 512 dimensions.

```
one version   50 x 20 x 1,000 x 512 = 512 million multiply-adds
```

One CPU core does this in roughly 0.1 seconds at 5 billion multiply-adds per second. The full cross product is therefore cheap when it uses stored embeddings. It is expensive only when a heavy model reads every pair.

**Heavy reranker:** Assume 5 ms of GPU time per pair when requests are batched, and keep the best 50 keywords for each video.

A typical edit replaces 5 videos and 50 keywords. The changed pairs are 5 x 1,000 + 45 x 50 = 7,250, which is 14.5% of the version. With candidates, the 5 new videos need 5 x 50 = 250 pairs. Each of the other 45 videos gets about 3 new candidates, because 5% of the keywords changed. That adds 135 pairs, for a total of 385.

| Strategy | Pairs reranked per day | Average GPUs |
|---|---|---|
| All pairs, full recompute | 30,000 x 50,000 = 1.5 billion | 86.8 |
| All pairs, only changed pairs | 10,000 x 50,000 + 20,000 x 7,250 = 645 million | 37.3 |
| Top 50 candidates, full recompute | 30,000 x 2,500 = 75 million | 4.3 |
| Top 50 candidates, only missing pairs | 10,000 x 2,500 + 20,000 x 385 = 32.7 million | 1.9 |

At five times the average load and 60% utilization, the last strategy needs 1.89 x 5 / 0.6, or about 16 GPUs.

**Video encoding:** Sampling one frame per second gives 60 frames, which take 0.1 GPU seconds at 600 frames per second. Speech recognition at 50 times real time takes 1.2 GPU seconds. The total is about 1.3 GPU seconds per video. This leaves out the cost of reading on-screen text, which I would measure and add.

```
videos encoded per day    10,000 x 50 + 20,000 x 5 = 600,000
average GPUs              600,000 x 1.3 / 86,400   = about 9
average if every edit encoded all 50 videos again  = about 23
```

Encoding costs more than reranking once candidates are used, so reusing video features matters most.

These figures cover the encoding pool only. A pool of 30 GPUs serves twice the average encoding load at 60% utilization. A one-hour burst at five times the average needs 45 busy GPUs. The pool must grow to about 75 GPUs to hold the latency target at 60% utilization. A fixed pool of 30 would build up 15 GPU hours of work, and it would need about 43 minutes to clear it. With the 16 reranking GPUs, the whole fleet at peak is about 91 GPUs.

**Storage and network:**

```
raw video        600,000 x 20 MB             = 12 TB per day, about 4.4 PB per year
ingress          12 TB / 86,400              = 139 MB/s average, about 5.6 Gbit/s at peak
embeddings       600,000 x 20 KB             = 12 GB per day
score matrix     50,000 x 2 bytes            = 100 KB per version, 3 GB per day
same as rows     50,000 x 100 bytes          = 5 MB per version, 150 GB per day
reranked pairs   32.7 million x 100 bytes    = 3.3 GB per day
```

Video bytes must go directly to object storage, because the application servers should not carry this traffic. The score matrix belongs in one compact file per version, because one database row per pair would take 50 times more space.

**Database load:** Versions arrive at 0.35 per second. Upload parts arrive at about 21 per second with 3 parts per file. Reads are about 7 per second if each version is viewed 20 times. One relational primary with replicas can carry this load. I would partition large tables by month, and I would shard by owner only when measurements ask for it.

## **API:**

Every write call takes an idempotency key, so a retry returns the first result.

```
POST /submissions
  -> {submission_id, draft_id}

POST /submissions/{id}/drafts          {base_version_no}
  -> {draft_id}                        copies the lists of the base version

PATCH /drafts/{id}                     {add_videos, remove_videos,
                                        add_keywords, remove_keywords, revision}
  -> {revision}                        409 if the revision is stale

POST /drafts/{id}/uploads              {client_file_id, size, sha256, content_type}
  -> {upload_id, part_size, status}    status is COMPLETE if this owner already has the file

GET /uploads/{id}
  -> {status, received_parts[]}        the resume call

POST /uploads/{id}/part-urls           {part_numbers[]}
  -> {signed_urls[]}                   the client sends bytes to object storage

POST /uploads/{id}/complete            {parts: [{number, etag}]}
  -> {status: VERIFYING}

POST /drafts/{id}/submit
  -> 202 {version_id, version_no, run_id}
     409 with the missing files if an upload is incomplete
     409 if a newer version was created after base_version_no

GET /versions/{id}/status              -> {state, videos_done, videos_failed, videos_total}
GET /versions/{id}/results?video_id=   -> ranked keywords for one video, with cursor
GET /versions/{id}/results?keyword_id= -> ranked videos for one keyword, with cursor
GET /submissions/{id}/diff?from=4&to=5 -> added, removed and changed scores
POST /submissions/{id}/restore         {version_no} -> a new version with the old content
```

The server checks ownership on every ID in every call. Signed URLs expire after a short time and allow one part only.

## **Data model:**

This is the text I would type when no canvas is available.

```
submission
  id PK, owner_id, title, created_at
  latest_version_no        newest sealed version
  active_version_id FK     newest version with published results, can be null
  active_version_no

draft                      the only mutable copy of the lists
  id PK, submission_id FK, base_version_no, revision
  state OPEN | SUBMITTED | EXPIRED, expires_at

draft_video
  draft_id FK, client_file_id, upload_id FK null, asset_id FK null, title, position
  PK (draft_id, client_file_id)

draft_keywords
  draft_id PK, entries     compressed list of {keyword_id, weight}

upload_session
  id PK, owner_id, storage_upload_id, object_key, size, client_sha256, part_size
  state UPLOADING | VERIFYING | COMPLETE | REJECTED | EXPIRED, expires_at

video_asset                immutable bytes, reused by many versions
  id PK, owner_id, sha256, object_key, duration_ms
  state VERIFIED | DELETED
  UNIQUE (owner_id, sha256) where state = VERIFIED, so a deleted file can return

submission_version         immutable content
  id PK, submission_id FK, version_no, base_version_no
  keyword_set_id FK, created_by, created_at
  published_run_id FK null
  UNIQUE (submission_id, version_no)

version_video              immutable
  version_id FK, asset_id FK, title, video_fp, position
  PK (version_id, position)

keyword
  id PK, owner_id, normalized_text, language, description, description_hash
  UNIQUE (owner_id, normalized_text, language, description_hash)

keyword_set                immutable, shared by versions with equal content
  id PK, owner_id, content_hash, count, entries
  UNIQUE (owner_id, content_hash)

model_bundle               encoder, reranker, calibration and settings as one unit
  id PK, encoder_version, reranker_version, calibration_version, top_k

video_feature
  asset_id FK, encoder_version, vectors_key, transcript_key, state
  PK (asset_id, encoder_version)

evaluation_run
  id PK, version_id FK, bundle_id FK, tasks_total, tasks_left
  state QUEUED | ENCODING | MATCHING | RERANKING | PUBLISHED | PARTIAL | FAILED | CANCELLED
  UNIQUE (version_id, bundle_id)

evaluation_task
  run_id FK, stage, item_id, state, attempt, lease_until, error_code
  PK (run_id, stage, item_id)

pair_score                 cache of reranked pairs
  owner_id, video_fp, keyword_id, bundle_id, score, evidence_ms
  PK (owner_id, video_fp, keyword_id, bundle_id)

video_result               one row per video in a run
  run_id FK, video_position, overall_score, ranked_keywords
  PK (run_id, video_position)

run_artifact
  run_id PK, matrix_key    dense matrix of first-stage scores in object storage

review_label
  run_id, video_position, keyword_id, reviewer_id, label, created_at

outbox
  id PK, topic, payload, created_at, sent_at
```

**Relationships:** A submission has many versions and at most one active version. A version has many videos and one keyword set. Many versions can share an asset or a keyword set. A version has one run for each model bundle, and it publishes one of them.

**Content and status are separate:** The content columns of a version never change. `published_run_id` is the one field that can change, because a new model may later replace the published run. The results of the old run stay in place.

**Video fingerprint:** `video_fp` is a hash of the owner, the file hash, and the title or other text that the model reads. A title change must invalidate the pair scores even when the bytes are the same. The table `video_feature` uses the asset ID instead, because frame and speech features depend only on the bytes.

**Keyword identity:** The model also reads the optional description of a keyword. A changed description therefore creates a new `keyword_id`, and old pair scores cannot be reused by mistake.

**Keyword sets as one compressed value:** A set of 1,000 entries takes about 20 KB. Separate rows would add 1,000 rows for every version with a changed set. The service always reads the full set, so one value fits the access pattern. The cost is that finding every version with a given keyword needs a separate index.

## **Architecture:**

```
 client
   |  1. create draft, ask for part URLs            2. send parts directly
   |-----------------> API service                  ------------------> object storage
   |                     |                                                  |
   |                     v                                                  |
   |              relational database <----- verify worker <---------------+
   |              drafts, versions, runs     (size, hash, decode probe)
   |                     |
   |                     |  3. submit: version + run + outbox in one transaction
   |                     v
   |                outbox relay ---> queue ---> run coordinator
   |                                                 |
   |                 +-------------------------------+-----------------------+
   |                 v                               v                       v
   |          encode workers (GPU)          match worker (CPU)      rerank workers (GPU)
   |          frames, speech, text          all pairs with          only pairs that are
   |          skip if feature exists        stored vectors,         missing in the cache
   |                 |                      choose top 50                    |
   |                 v                               |                       v
   |          video_feature                          v                 pair_score
   |                                            matrix file                  |
   |                                                                         v
   |  5. read results  <---- results API <---- 4. publisher: aggregate, write rows,
   |                                              move the active pointer
```

**Data flow in words:**

1. The client opens a draft and sends file parts to object storage. The database records the upload sessions.
2. A verify worker checks each finished file and creates a `video_asset` row.
3. Submit creates an immutable version, an evaluation run and an outbox message in one transaction.
4. Encode tasks run once for each asset that has no features for this encoder.
5. One match task compares all videos with all keywords and picks the candidates.
6. Rerank tasks score the candidate pairs that the cache does not hold.
7. The publisher calculates overall scores, writes the results and moves the pointer in one transaction.

## **Deep dives:**

### 1. Resumable upload and draft isolation

**Upload state:** The object store is the authority on which parts it received. The database holds the session, the owner, the object key and the expected hash. When a client returns, `GET /uploads/{id}` lists the stored parts, and the client sends only the missing ones.

**Two levels of resume:** A 20 MB file has three parts of up to 8 MB, so part-level resume saves little for small files. Resume at the batch level matters more. The draft shows that 37 of 50 files are complete, and the client continues with the other 13. A 2 GB file uses larger parts of 16 MB, which gives about 125 parts.

**Verification:** The verify worker calculates the file hash, compares it with the declared hash, and runs a short decode probe in a sandbox. Only then does the asset become usable.

**Isolation:** An unfinished batch has no `submission_version` row at all. Queries for versions and results therefore cannot see it, and no reader needs to remember a status filter. This is safer than a version row with an `is_complete` flag.

**Submit transaction:**

```
BEGIN
  lock the submission row
  check draft.state = OPEN
  check submission.latest_version_no = draft.base_version_no
  check every draft_video has a VERIFIED asset
  insert the keyword_set if its hash is new
  insert submission_version with version_no = latest_version_no + 1
  insert the version_video rows
  insert evaluation_run and the outbox message
  set latest_version_no, set draft.state = SUBMITTED
COMMIT
```

**Cleanup:** A daily job expires old drafts and aborts their multipart uploads. It deletes an object only when no draft and no version refers to it.

### 2. Which pairs to score

| Option | Cost for one new version | Strength | Weakness |
|---|---|---|---|
| Heavy model on all pairs | 50,000 x 5 ms = 250 GPU seconds | It misses nothing. | It costs 20 times more than option 3. |
| Embeddings only | About 0.1 CPU seconds after encoding | It is fast and gives every pair a score. | It is weaker on fine detail, names and negation. |
| Embeddings, then rerank the top 50 | 2,500 x 5 ms = 12.5 GPU seconds | It gives good quality where users look. | A pair missed in the first stage is never reranked. |

I choose the third option. The first stage scores all pairs exactly, because 50,000 comparisons are cheap. An approximate nearest neighbor index is not needed at this size. It becomes useful for the variant with one shared set of 100,000 keywords.

**Candidate set:** The first stage combines two signals. One is the maximum embedding similarity over the video segments. The other is a text match against the transcript, on-screen text and title. The text match protects names and rare words, which embeddings often miss.

**Honest output:** Each score carries a `stage` field with the value `coarse` or `reranked`. A user can request a rerank of any single pair. The service must not present a first-stage score as a checked result.

**Keyword side:** A keyword can have its best video outside every video's top 50. If keyword reports matter, I would also rerank the best video for each keyword. That adds at most 1,000 pairs, or 5 GPU seconds, to a new version.

### 3. Incremental recompute

An edit still creates a full version and a full run. The run finds most of its work already done in the cache.

| Change | Work |
|---|---|
| A video is added | Encode it, score its row, and rerank its 50 candidates. |
| A video is removed | Run no model. Leave it out of the new results. |
| A keyword is added | Encode its text, score its column, and rerank it only for videos where it enters the top 50. |
| A keyword is removed | Choose the top 50 again. A keyword from rank 51 may enter and need a rerank. |
| Only a weight changes | Calculate the overall scores again. No model runs. |
| A title changes | The fingerprint changes. Score that row again and rerank its candidates, but reuse the frame and speech features. |
| The model bundle changes | Create a new run. Old scores are not mixed with new ones. |

**Rule for the plan:** The run calculates the full candidate list for the new version, and then it subtracts the pairs that exist in `pair_score`. I would not try to patch the old result list, because a removal can bring in a pair that was never reranked.

**Condition for reuse:** The score of a pair must depend only on that video, that keyword and the model bundle. A softmax over the keyword set would break this rule, because one new keyword would change every score. The model therefore uses an independent sigmoid score for each pair.

**Check:** A background job recomputes 1% of the edited versions from nothing and compares the scores. Any difference above a small numeric tolerance raises an alert, because it means that a cache key lacks an input.

### 4. Job execution and publication

**Delivery:** The queue delivers a message at least once. Tasks are therefore safe to repeat, and each output has a natural key such as `(asset_id, encoder_version)`.

**Leases:** A worker takes a task with a lease and an attempt number. The write is accepted only if the attempt number is still current. A slow worker that lost its lease cannot overwrite the newer attempt.

**Counting:** The worker changes a task from RUNNING to DONE and lowers `tasks_left` in one transaction. The counter changes only when the task state changes, so a duplicate message cannot lower it twice.

**Publication:**

```
BEGIN
  insert the video_result rows and the run_artifact row
  set evaluation_run.state = PUBLISHED
  set submission_version.published_run_id = run
  update submission
     set active_version_id = v5, active_version_no = 5
   where id = s and (active_version_no is null or active_version_no < 5)
COMMIT
```

The condition on the version number handles out-of-order completion. Suppose the last tasks of version 4 were already running when the user submitted version 5. If version 5 finishes first, version 4 can still publish its own results, but it cannot take the pointer back.

**Fairness:** One owner with 200 submissions should not block the others. The coordinator limits running tasks per owner and uses a separate priority queue for edits, because an edit is small and its user is waiting.

### 5. Machine learning design

**Framing:** The task is to estimate the probability that a human reviewer would call a keyword relevant to a video. It supports two outputs, which are a ranked keyword list for each video and one overall score for each video.

**Overall score:** I take the pair scores above the display threshold and use the weighted mean of the best five. If fewer than five pass, I use those that pass. If none passes, I use the best single score. In the example, video A gets (0.93 + 0.83) / 2 = 0.88 with equal weights. A mean over all 1,000 keywords would punish a video that matches one topic very well. This rule has one weakness, because an extra weak match can lower the mean. The service therefore shows the number of matches beside the score.

**Labels:**

- Trained raters grade pairs from 0 (unrelated) to 3 (main subject). Three raters grade a shared sample so that agreement can be measured.
- Creator hashtags and titles give weak labels for pretraining. They are noisy, because creators add popular tags that do not fit.
- Reviewer accept and reject actions add labels after launch.
- Hard negatives are pairs with a high first-stage score and a rater grade of 0.
- The data split is by creator and by time, so near copies of a video cannot appear in both training and test data.

**Features:** The video side uses sampled frames, speech transcript, on-screen text and title. The keyword side uses normalized text, language and an optional short description. The description helps with ambiguous words such as "apple".

**Baseline:** The first version uses BM25 text ranking over transcript, on-screen text and title. The second uses a pretrained image and text encoder without training. A trained model must beat both before it ships.

**First-stage model:** Two encoders map video segments and keywords into one vector space. A contrastive loss trains them. I would mask known positives inside a batch, because two videos can share a true keyword.

**Second-stage model:** A cross-encoder reads the keyword together with the best segments of the video. Grades 2 and 3 count as relevant, and the model trains with a binary loss on that label. Calibration on a held-out set turns its raw output into a probability. The first stage has its own calibration.

**Offline metrics:** I would track recall of relevant keywords in the top 50, NDCG at 10, precision and recall at the display threshold, and expected calibration error. Each metric is reported by language, video length, and rare or common keyword. The recall target is at least 95%, because later stages cannot repair a missed candidate.

**Online metrics:** The main metric is the share of shown matches that reviewers accept. Supporting metrics are review time per video, the number of manual additions, and the p95 time to results. An A/B test assigns whole owners to one model, so one user does not see two scoring behaviors.

**Serving:** Rerank workers group pairs by video and compute the video part once per group. Quantized weights can lower the cost, but they need the same offline tests as a new model.

**Feedback loop:** Reviewers label only what the system shows, so the training data would slowly confirm the model's own choices. I would send a small random sample of pairs from outside the top 50 to raters. This sample also gives an unbiased estimate of missed matches.

**Safety:**

- Uploaded files are untrusted input. Decoding runs in a sandbox without network access.
- Text inside a video is data. If a vision-language model is used for reranking, on-screen text must never act as an instruction to it.
- A policy check blocks illegal content before the scoring stage.
- Keywords about sensitive personal traits need a policy, because the system would otherwise guess such traits from appearance.
- A score supports a human decision. It should not reject a creator automatically.

**Model release:** A new bundle runs in shadow on recent active versions first. After approval, new versions use it. A background job creates new runs for active versions only. Older versions keep their original run, so a user can always see which model produced a score.

## **Trade-offs:**

| Decision | Choice | Alternative | Reason |
|---|---|---|---|
| Version storage | Full manifest per version | Store only the changes | A full read is simple, and 50 rows plus one shared keyword set are small. |
| Unfinished work | Separate draft tables | A flag on the version | No reader can see an unfinished batch by mistake. |
| Pointer move | After results are published | At submit time | The user always sees complete results, at the cost of seeing older ones for a few minutes. |
| Pair scores | One matrix file plus a table for reranked pairs | One row for every pair | The file takes 3 GB per day, and rows would take 150 GB. |
| Orchestration | A database task table with a queue | A workflow engine | The pipeline has few steps. I would use a workflow engine if the team already runs one. |
| Cache scope | One owner | All owners | A global cache saves more compute, but it can reveal that another user has the same file. |
| Candidate count | 50 per video | 20 or 200 | It is a setting that I would choose from the recall curve and the GPU cost. |

**When traffic is low:** At 100 submissions per day, I would keep the immutable versions, the drafts and the resumable upload. I would remove the pair cache and the priority queues, and I would rerank the top 50 again on every edit. The version model is hard to add later, but caching is easy to add later.

## **Failure modes and monitoring:**

| Failure | Response |
|---|---|
| The client disconnects during upload | The session stays open for 7 days, and the client sends only the missing parts. |
| The service stops after the submit transaction | The outbox row is already stored, so the relay sends the message after restart. |
| A worker stops during a task | The lease expires and another worker repeats the task. |
| One video cannot be decoded | Its task fails with a reason after a fixed number of attempts. The run becomes PARTIAL and shows the other videos. The pointer moves only if the user accepts the partial result. |
| The rerank model is down | First-stage scores are shown as a preview marked `coarse`. The run stays unpublished until reranking finishes. |
| Two tabs submit from version 4 | The first submit creates version 5. The second gets a 409 and a comparison, so the user can move the changes to a draft based on version 5. |
| A user submits version 6 while version 5 is running | Tasks of version 5 that have not started are cancelled. Its content stays, its finished work stays in the cache, and it can be scored on request. |
| A bad model is released | Point `published_run_id` back to the earlier run, which was never deleted. |

**Metrics to watch:**

- **Upload:** The share of drafts that reach submit, the resume rate and the verification failure rate.
- **Pipeline:** The age of the oldest task in each stage, the retry rate, and p50 and p95 time from submit to publication.
- **Cost:** GPU seconds per version, the feature cache hit rate and the pair cache hit rate.
- **Correctness:** Runs with `tasks_left` above zero and no active task, and differences found by the full-recompute check.
- **Model:** Score distribution by language, reviewer acceptance rate and calibration drift.

**Alerts:** I would page a person when the oldest task age threatens the latency target, or when the recompute check finds a difference. A slow drift in the score distribution should open a ticket.

## **Follow-ups:**

1. **What data model covers everything?** Separate the mutable draft, the immutable version, the reusable asset and the evaluation run. The version owns the content, and the run owns the scores. The submission holds only the pointer.
2. **All pairs at once, or retrieval first?** Do both at different cost levels. Compare all pairs with stored embeddings, and send only the best 50 keywords per video to the heavy model.
3. **How is upload state stored?** The object store knows the parts, and the database knows the session and the draft. A version row does not exist until every file is verified.
4. **How do partial changes work?** Build the full candidate list for the new version and subtract the cached pairs. A typical edit reranks 385 pairs, compared with 2,500 for a new submission.
5. **What if two tabs edit the same submission?** Each draft records its base version. The submit transaction rejects a draft whose base is no longer the latest version.
6. **What if version 5 finishes before version 4?** Version 5 becomes active. The guarded update stops version 4 from replacing it.
7. **What happens when a new model is released?** Each model bundle gets its own run. Recompute the active versions in the background and leave the history alone.
8. **Does one bad video fail the version?** The version survives. The run is partial, it names the failed video, and the user decides whether to publish it or replace the file.
9. **How does deletion work with immutable versions?** Delete the bytes, the features, the transcript and the cached scores. Remove the video's rows from results and its row from each stored matrix. Keep a manifest entry that says the asset was deleted. Immutability protects against accidental edits, and it does not outrank a valid deletion request.

**Practice variants:**

- **Live editing:** Encoding one keyword and scoring one column takes little time. Show first-stage scores at once and rerank in the background. Create a version only when the user saves, so typing does not create hundreds of versions.
- **Shared set of 100,000 keywords:** Build one approximate nearest neighbor index per keyword set and encoder version. Query it with the segment vectors of each video. Measure its recall against an exact scan.
- **Generated videos:** The question changes from "is this keyword related" to "did the video show what was requested". Each video then has its own required keywords, and a missing keyword is an error. Add a report of missing items for each video.

## **What a strong answer shows at each level:**

The level names below follow a rough map, and the source does not tag this question with a level.

- **New grad (1-1 to 1-2):** The candidate separates submissions, versions, videos, keywords and results. The candidate uses object storage for files and a background queue for scoring, and explains why an edit must create a new version.
- **Mid level (2-1 to 2-2):** The candidate adds multipart resume, idempotent tasks and a correct submit transaction. The candidate calculates the 50,000 pairs and proposes embeddings before a heavy model.
- **Senior (3-1 to 3-2):** The candidate states the correctness rules without a prompt and handles out-of-order completion and concurrent edits. The candidate defines cache keys that contain every input, and sees that encoding costs more than reranking after pruning.
- **Staff (4-1 and above):** The candidate connects the score definition to the user's decision and designs labels that avoid the feedback loop. The candidate plans model releases without rewriting history, covers deletion and cost, and says what to leave out of the first release.

**Common mistakes:** Weak answers draw workers before the entities, update rows in place, or move the active pointer at submit time. Another common error is to call the cross product impossible without calculating it.
