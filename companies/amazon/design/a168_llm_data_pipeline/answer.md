# a168: Distributed preprocessing pipeline for LLM training data, design answer

**Short version:** Build one library of pure, versioned stages and run it in two modes. A batch mode processes a full snapshot on a Spark or Ray cluster, and a micro-batch mode processes streamed data every hour. Cheap filters run first so that the expensive stages see less data. Deduplication uses a content hash for exact copies and MinHash with locality-sensitive hashing (LSH) for near copies. A quality classifier runs as a cascade. The pipeline writes shuffled, checksummed token shards and publishes them through one atomic manifest, so every training run can name the exact data it used.

**Plan for the hour:** I would spend 5 minutes on scope, 7 on numbers, 10 on the stage flow and storage, 15 on deduplication and the quality model, and 5 on failures and reproducibility. The rest may go to Leadership Principles. If time runs short, I keep the scale arithmetic, the deduplication design and the manifest.

## **Clarify:**

I would ask these questions and offer a default for each one.

| Question | Default |
|---|---|
| How much data, and from where? | 20 billion web documents per snapshot from S3, plus about 200 million per day from streams |
| How fresh must the output be? | A snapshot within 24 hours, streamed data within one day |
| Is the tokenizer fixed? | Yes, pinned by version for the whole run |
| What counts as a duplicate? | Same normalized hash, or estimated Jaccard similarity of at least 0.8 |
| Who defines quality? | The research team, and the pipeline makes the threshold a config value |
| Who reads the output? | Large training jobs that read shards in parallel and shuffle by seed |
| What are the legal and safety rules? | Remove personal data, honor opt-outs, remove evaluation-set overlap, support deletion |

**Rules that must always hold:**

1. A published dataset version never changes. A fix produces a new version.
2. The same inputs, config, code version and seed produce byte-identical shards.
3. Every dropped document has a recorded reason, and the counts reconcile at every stage.
4. No evaluation test document and no opt-out document reaches a published shard.

**Out of scope:** I leave out the crawler, the training job itself and model evaluation, except where they feed back into the pipeline.

## **Scale:**

All inputs are my assumptions, and I would check them with the interviewer.

**Volume through the stages:**

| Stage | Documents | Text |
|---|---|---|
| Extracted input | 20 billion | 20e9 × 5 KB = 100 TB |
| After language and heuristic filters (keep 70%) | 14 billion | 70 TB |
| After exact and near dedup (remove 40%) | 8.4 billion | 42 TB |
| After the quality model (keep 50%) | 4.2 billion | 21 TB |

**Tokens and shards:** The kept text is 21 TB. At 4 bytes per token that is 21e12 / 4 = 5.25 trillion tokens. Stored as 4-byte ids, the tokens also take 21 TB. With 1 GB shards that is about 21,000 shards, and each shard holds about 250 million tokens.

**Compute, in core-hours:**

| Work | Arithmetic | Core-hours |
|---|---|---|
| HTML to text extraction | 20e9 docs × 2 ms = 4.0e7 s | 11,111 |
| Language ID and heuristics | 20e9 × 0.2 ms = 4.0e6 s | 1,111 |
| MinHash signatures | 14e9 × 1 ms = 1.4e7 s | 3,889 |
| Quality classifier (CPU fastText) | 8.4e9 × 0.2 ms = 1.68e6 s | 467 |
| Tokenization at 2 MB/s per core | 21e12 B / 2e6 B/s = 1.05e7 s | 2,917 |
| **Total** | | **about 19,500** |

On 2,000 cores the work takes 19,500 / 2,000 = 9.75 hours. With a 1.5 times allowance for shuffles, stragglers and retries, it takes about 15 hours, which fits the 24-hour target.

The table leaves out two smaller items. The safety stage at an assumed 1 ms per document adds 4.2e9 × 1 ms = 1,167 core-hours, which moves the estimate to about 15.5 hours. If 15% of the 8.4 billion documents need the small transformer and one GPU scores 1,000 documents per second, that is 1.26e9 / 1,000 = 1.26e6 s, or 350 GPU-hours. About 24 GPUs finish it in 15 hours.

**Deduplication state:** I use 112 MinHash values per document, split into 14 bands of 8 rows. The full signatures take 14e9 × 112 × 4 B = 6.3 TB. After dedup I keep only the signatures of the 8.4 billion kept documents, which take 3.8 TB, because later batches need them for verification. Each band record holds an 8-byte band hash and an 8-byte document id, so the shuffle moves 14e9 × 14 × 16 B = 3.1 TB. These figures use all 14 billion documents as an upper bound, because exact dedup removes some of them first. Exact hashes truncated to 16 bytes take 14e9 × 16 B = 224 GB.

**Read rate:** If the raw compressed crawl is 400 TB, reading it in 15 hours needs 400e12 / 54,000 s = 7.4 GB/s across the cluster. That is about 3.7 MB/s per core, which S3 handles with many parallel range reads.

**Streaming path:** 200 million documents per day is 200e6 / 86,400 = about 2,300 documents per second on average. An hourly micro-batch holds about 8.3 million documents.

**Trainer read rate:** A large run that consumes 10 million tokens per second reads 40 MB/s of shards. Reading is therefore cheap. The cost of the system sits in the preprocessing, so the design should spend its effort there.

## **API:**

The pipeline has three interfaces: one for operators, one for stage authors and one for training jobs.

**Run control (operators):**

```text
POST /datasets/{name}/runs
  body: { sources: [s3 prefixes or stream ids], config_uri, code_version, seed }
  returns: { run_id }

GET  /datasets/{name}/runs/{run_id}
  returns: { state, stage_progress, counts_by_stage, drop_reasons, cost_so_far }

POST /datasets/{name}/runs/{run_id}/publish     (gated on validation checks)
GET  /datasets/{name}/versions/{version}/manifest
POST /datasets/{name}/deletions  body: { doc_ids or url hashes }   (applies to the next version)
```

**Stage interface (stage authors):**

```python
class Stage:
    name: str
    version: str                      # part of every output path and cache key
    def process(self, batch: DocBatch) -> tuple[DocBatch, DropLog]: ...
```

A stage is a pure function of its input batch, its config and its version. It never reads the clock or global state, so a retry gives the same result.

**Shard reader (training jobs):**

```python
reader = ShardReader(manifest_uri, seed=17, rank=r, world_size=w)
for tokens in reader.sequences(seq_len=8192): ...
```

The reader picks shards by a seeded permutation, so each rank reads a disjoint set and a restart resumes from a recorded position.

## **Data model:**

**Document record:** This is a Parquet table, partitioned by snapshot, source and a hash bucket.

| Field | Meaning |
|---|---|
| `doc_id` | 64-bit hash of the normalized source key and content. About 11 collisions are expected among 20 billion ids, so ingest compares `content_hash` and `url_hash` and adds a fixed salt when they differ |
| `source`, `snapshot` | Where and when the document came from |
| `url_hash` | Hash of the source address, used for opt-outs and deletions |
| `lang`, `lang_score` | Language identification result |
| `text` | Normalized text (NFC Unicode, cleaned whitespace) |
| `content_hash` | 128-bit hash for exact dedup |
| `heuristic_flags` | Bit set of failed rules |
| `cluster_id` | Near-duplicate cluster, filled after dedup |
| `quality_score` | Classifier output from 0 to 1 |
| `pii_spans_removed` | Count of redactions |
| `stage_versions` | Map from stage name to version |

**Band index:** Streaming dedup uses rows of `(band_hash, doc_id)`, sorted by `band_hash` and split into 4,096 partitions by hash prefix. The band number is hashed into `band_hash`, so a row stays at 16 bytes.

**Signature table:** This table maps the `doc_id` of each kept document to its 112 MinHash values. The verification step reads it.

**Drop log:** rows of `(doc_id, stage, reason, score)`. It lets anyone count and sample what each stage removed.

**Shard files:** Each shard has a `.bin` file of 4-byte token ids with an end-of-document token between documents, and an `.idx` file of document offsets. A side table maps `doc_id` to `(shard, offset)` for deletions and audits.

**Manifest:** Each version has one JSON file, which is written last.

```json
{
  "dataset": "web-en", "version": "2026-12-23.1",
  "code_version": "git sha", "config_hash": "sha256", "tokenizer": "tok-v3", "seed": 17,
  "inputs": ["snapshot ids and stream offsets"],
  "shards": [{"path": "...", "tokens": 250112334, "docs": 201554, "sha256": "..."}],
  "totals": {"tokens": 5250000000000, "docs": 4200000000},
  "drop_counts": {"heuristics": 6000000000, "dedup": 5600000000, "quality": 4200000000}
}
```

The example uses the round numbers from the scale section. A real manifest also has a count for safety drops (opt-outs, harmful content and evaluation overlap), and the final total is smaller by that count.

## **Architecture:**

```text
 S3 snapshots ------------------+                  Kinesis or Kafka streams
 (WARC or JSON)                 |                            |
                                v                            v
                     +--------------------+       +----------------------+
                     | Orchestrator       |       | Landing writer       |
                     | (Step Functions or |       | hourly Parquet files |
                     |  Airflow DAG)      |       +----------+-----------+
                     +---------+----------+                  |
                               | same stage library, same versions
                               v                             v
  +-----------------------------------------------------------------------+
  | Compute cluster (Spark on EMR or Ray on EKS, spot instances)          |
  |                                                                       |
  |  1 extract + normalize -> 2 opt-out list + language ID + heuristics   |
  |      -> 3 exact dedup (content hash, shuffle by hash)                 |
  |      -> 4 near dedup (MinHash, LSH bands, components, keep one)       |
  |      -> 5 quality cascade (rules, fastText, small LM on GPU pool)     |
  |      -> 6 PII redaction + opt-out recheck + eval decontamination      |
  |      -> 7 tokenize -> 8 shuffle by hash(doc_id, seed) -> 9 write shards|
  +----------+----------------------+------------------------+------------+
             |                      |                        |
             v                      v                        v
   S3 intermediate Parquet   S3 drop log + stats     S3 staging shard prefix
   (keyed by stage version)  (Athena queries)                |
                                                             v
                                         validation gate (counts, checksums,
                                         sample review, contamination check)
                                                             |
                                                             v
                                           manifest written last = publish
                                                             |
                                                             v
                                           training jobs read shards by seed
```

**Why this shape:** Each stage writes its output to S3 under a path that includes the stage version. A failed run resumes from the last complete stage, and a change to one stage reruns only that stage and the stages after it. The batch and streaming paths share one code library, which prevents most drift between them. A daily check runs the same sample through both paths and compares the results.

## **Deep dives:**

### 1. Stage order and the cost cascade

The order follows one rule: run cheap stages that drop many documents before expensive stages. Extraction and normalization must come first. Language identification and heuristic rules cost about 0.2 ms per document and remove about 30%, so they run before MinHash. The opt-out list is a cheap lookup on `url_hash`, so it also runs here. If it ran only after dedup, a blocked page could be the kept copy of a cluster and an allowed copy would be lost. Exact dedup is a hash shuffle, so it runs before near dedup and shrinks its input. The quality model runs after dedup, so it never scores a copy twice. Tokenization runs last, because it touches only the 21 TB that survive.

Typical heuristic rules are a minimum and maximum word count, the fraction of lines that end in punctuation, the share of symbols and digits, the fraction of repeated lines and n-grams, and the presence of common words in the target language. Each rule writes its own reason into the drop log, so the team can tune one rule at a time.

### 2. Exact deduplication

I normalize the text (Unicode NFC, lowercase, collapsed whitespace) and compute a 128-bit hash. A shuffle groups documents by hash, and the pipeline keeps one document per group. The keeper is the one with the earliest snapshot, or the one from the most trusted source. The rule must be deterministic, so a rerun keeps the same document.

Line-level dedup is a cheap extra step. Lines that repeat across thousands of pages from one site are usually navigation or legal boilerplate, so the stage removes those lines and keeps the rest of the page.

### 3. Near deduplication with MinHash and LSH

**Shingles and signatures:** Each document becomes a set of word 5-gram shingles. For each of 112 hash functions, the signature keeps the minimum hash over the set. The chance that two documents agree on one MinHash value equals their Jaccard similarity `s`.

**Banding:** I split the 112 values into `b = 14` bands of `r = 8` rows. Two documents become candidates if they match on every row of at least one band. The chance is `P(s) = 1 - (1 - s^r)^b`.

| Similarity s | s^8 | P(candidate) |
|---|---|---|
| 0.8 | 0.168 | 1 - 0.832^14 = 1 - 0.076 = 0.92 |
| 0.5 | 0.0039 | 1 - 0.9961^14 = 1 - 0.947 = 0.05 |

The steepest part of the curve is near `(1/b)^(1/r) = (1/14)^(1/8) = 0.72`, where the chance is about 0.65. The chance reaches one half at a similarity of about 0.68. So 92% of pairs at 0.8 similarity are caught, and only 5% of pairs at 0.5 become candidates. More bands raise recall but also raise shuffle size and false candidates.

**Verification and clusters:** For each candidate pair, the stage estimates Jaccard from the full signatures and keeps the pair only if the estimate is at least 0.8. The kept pairs form a graph. A distributed connected-components job (union-find with path compression over a few rounds) labels each cluster. The stage keeps one document per cluster by the same deterministic rule as exact dedup.

**Hot buckets:** Some band values are shared by millions of templated pages. A bucket that large would create billions of pairs on one worker. I cap the bucket size, and an oversized bucket is handled by a separate job that compares each member to a few sampled anchors.

**Streaming:** Each hourly micro-batch is deduped within itself first. Then its band records join against the global band index on `band_hash`. Band hashes are random, so even one hourly batch touches all 4,096 partitions. About 5.8 million documents pass the filters each hour, which gives 81 million band records, or about 20,000 per partition. Each join therefore scans the whole 3.1 TB index. At 100 MB/s per core that is about 8.7 core-hours, which a pool of about 10 cores can finish within the hour, with little spare time. Candidates are then checked against the signature table. If a match already sits in a published version, the new document is the one that is dropped. New band records go into small delta files, and a daily job merges them into the index. I chose this over a key-value store, because a key-value store would hold 14e9 × 14 = 196 billion items for a workload that tolerates one hour of delay.

### 4. The quality model (the ML part)

**Framing:** Quality filtering is binary classification. The model outputs `p(high quality | document)`, and the pipeline keeps documents above a per-source threshold. The real goal is a better trained LLM, and the classifier is only a proxy for that goal.

**Labels:** I would combine three label sources.

1. **Reference positives:** Documents from curated sources that the research team trusts, with random crawl documents as negatives.
2. **Model-graded labels:** A strong LLM rates about 500,000 sampled documents on a short rubric (clear, informative, well formed). These ratings train a cheaper model.
3. **Human audit set:** About 5,000 documents rated by people, kept apart for evaluation only.

**Features:** The fast model uses word and character n-grams only. The second model reads the text and can also use the heuristic statistics from stage 2 and the perplexity of the text under a small reference language model.

**Baseline and model:** The baseline is the heuristic rules alone, because they are cheap and easy to explain. The main model is a fastText linear classifier, which scores a document in about 0.2 ms on a CPU. Borderline documents (scores from 0.4 to 0.6) go to a small transformer classifier on the GPU pool. This cascade spends GPU time only where the cheap model is unsure.

**Offline metrics:** I track precision, recall and AUC against the human audit set, and the agreement between the fast model and the LLM grader. The most important offline test is an ablation. I train small proxy models (for example 1 billion parameters on about 25 billion tokens) on data filtered with the old and new settings, and compare their scores on a fixed evaluation suite. A filter change ships only if the proxy model improves.

**Online metrics:** The "online" consumer is the real training run. I watch validation loss on held-out sets from each source, downstream evaluation at checkpoints, and the token count each source contributes. I also watch for data stalls, which means time the accelerators spend waiting for data.

**Serving:** The classifier runs as batch inference inside the pipeline workers. The model file is versioned and loaded once per worker. There is no request-time serving path.

**Feedback loops:** A classifier trained on "looks like the reference set" can narrow the data over time. It can remove dialects, informal writing or whole topics. I watch the language, domain and topic mix before and after the filter, and I keep a small random sample of rejected documents in the training mix for comparison runs. Each new classifier is trained on fresh labels, never only on the output of the old filter.

**Safety:** The safety stage redacts emails, phone numbers, IP addresses and similar personal data with pattern rules and a named-entity model. It drops documents that match known harmful-content hash lists and a toxicity classifier above a strict threshold. It removes documents from domains on the opt-out list. It removes any document that shares a long n-gram (for example 13 words) with an evaluation set, so benchmark scores stay honest.

### 5. Tokenization, shuffle and sharding

**Tokenization:** The tokenizer is pinned by version and its hash is written into the manifest. A Rust tokenizer library called from the workers reaches about 2 MB/s per core in my estimate. Each document ends with an end-of-document token.

**Global shuffle:** Each document gets a sort key `hash(doc_id, seed)`. The pipeline partitions and sorts by that key before writing, so each shard already holds a random mix of sites and dates within its source. The trainer then reads shards in a seeded order. This gives a good shuffle without a full in-memory shuffle at training time.

**Mixture:** I write separate shard sets per source (web, code, books, and so on). The trainer samples sources by weights from its config. This lets the research team change the mixture without rerunning the pipeline. The cost is that the trainer must handle several readers.

**Determinism:** GPU model scores can differ in the last digits between machines, and a borderline document could then switch sides of the threshold. I store each score under the document hash and model version, and a rerun reads the stored score. With that rule, deterministic keeper rules, seeded hashing, a sorted write order and pinned versions together make the shards byte-identical on a rerun. A test reruns a small sample snapshot on every code change and compares checksums.

### 6. Fault tolerance and publishing

Each task is idempotent. S3 general purpose buckets have no atomic rename, so I do not use the usual write-then-rename pattern. Each attempt writes under its own prefix, and an S3 object appears only when its upload completes. The driver then records the winning attempt for each `(input partition, stage version)` in a stage success file, and the next stage reads only the files listed there. A retry or a slow duplicate task therefore cannot mix partial output into the result. Spot instances fit well, because a lost worker only causes its tasks to retry.

A run publishes only after a validation gate passes. The gate checks that the counts reconcile (input equals output plus drops at every stage), that every shard checksum matches, that the token totals fall within the expected range, that a reviewer has looked at random samples, and that the decontamination check is clean. The manifest is the last file written, so a reader sees either the whole version or none of it.

### 7. Lineage and deletion

The side table from `doc_id` to `(shard, offset)` and the `url_hash` field make a deletion request traceable. A deletion goes into a deny list that the next version applies in stages 2 and 6. Published versions are never edited, so the team marks affected versions as superseded and moves future training runs to the new version. When the law requires erasure, the team also deletes the superseded shards and the intermediate copies by a set deadline. Whether models already trained on old data need action is a policy question for the legal team, and I would say so.

## **Trade-offs:**

| Choice | Option A | Option B | My pick and why |
|---|---|---|---|
| Engine | Spark (mature shuffles, SQL) | Ray Data (Python native, easy GPU stages) | Spark for dedup shuffles, with a Ray step or GPU pool for model scoring |
| Near dedup | MinHash with LSH | SimHash, or suffix arrays for exact substrings | MinHash, because it tunes recall with bands and scales by shuffle. Suffix arrays catch repeated passages but cost far more memory |
| Dedup scope | Within each snapshot | Across all snapshots | Across all, because repeats across years are common. It needs the global band index |
| Classifier | fastText on CPU | Small transformer on GPU | A cascade of both. fastText handles most documents, and the GPU sees only borderline ones |
| Tokenize when | In the pipeline | On the fly in the trainer | In the pipeline, because training accelerators are the most expensive resource and should not wait on CPU work |
| Mixture | Pre-mixed shards | Per-source shards mixed at load time | Per-source, because mixture weights change often |
| Streaming dedup | Key-value lookup per document | Hourly micro-batch join | Micro-batch, because one hour of delay is acceptable and storage is much cheaper |
| Thresholds | Global | Per source and language | Per source and language, because quality scores are not comparable across them |

## **Failure modes and monitoring:**

| Failure | Detection | Response |
|---|---|---|
| A stage silently drops too much | Counts by stage and reason compared with the last run | Block publishing above a set change, and sample the drop log |
| Hot LSH bucket stalls a worker | Task duration skew and bucket size histogram | Cap bucket size and route large buckets to the anchor job |
| Tokenizer version mismatch | Tokenizer hash in the manifest versus the trainer config | The reader refuses to start |
| Corrupt or partial shard | sha256 check at write time and at read time | Rewrite the shard, since the task is idempotent |
| Classifier drift after retraining | Score distribution and keep rate by source | Hold the old model until proxy ablations pass |
| Benchmark contamination | n-gram overlap scan in the validation gate | Fail the gate and remove the documents |
| Personal data leak | Sampled audits and pattern scans on the output | Redact, publish a new version and record the incident |
| Spot interruptions | Task retry counts | Retry automatically and cap the share of spot capacity for the final write |
| Trainer data stalls | Accelerator idle time waiting for input | Add reader prefetch and check shard placement and size |

**Dashboards:** I would show documents and tokens per stage, drop reasons, keep rate per source and language, cost per TB processed, job runtime against the 24-hour target, and a sample viewer that shows random kept and dropped documents side by side.

## **Follow-ups:**

1. **Scaling near dedup:** Banding turns an all-pairs problem into a shuffle on band hashes. Cost grows roughly linearly with documents, plus the candidate pairs. I control the pairs with the band shape and the bucket cap.
2. **New snapshot without a full rerun:** I process only the new snapshot. Its content hashes and bands join against the global indexes in stages 3 and 4, and the surviving documents go through stages 5 to 9. The manifest of the new version lists the old shards plus the new ones. Old shards are rewritten only when they hold deleted documents.
3. **Exact rerun:** Pinned versions, seeded hashing, stored model scores, deterministic keeper rules and a sorted write order make it exact. A checksum test on a sample snapshot guards it.
4. **Choosing the threshold:** I sweep thresholds, train proxy models on each, and pick the point where the evaluation suite stops improving or where token count falls below what the training plan needs.
5. **Evaluation sets:** The decontamination stage indexes all evaluation sets by long n-grams and drops overlapping documents. The list of evaluation sets is part of the config and the manifest.
6. **Deletion requests:** The deny list and the lineage table handle them in the next version, as in deep dive 7.
7. **Ten times more data:** The band shuffle and the global band index grow first. I would partition the index more finely, run dedup per language, and move signatures to a compact binary format.
8. **Proving a filter helps:** Proxy model ablations on a fixed evaluation suite with at least two seeds, because a single small run is noisy.

## **What a strong answer shows at each level:**

- **Mid-level (L5):** The candidate lists the stages in a sensible order, uses hashing for exact dedup, knows that near dedup needs MinHash or a similar method, and writes shards to S3. The numbers may be rough.
- **Senior (L6):** The candidate adds scale arithmetic, explains the LSH band math, plans for skewed buckets, makes stages idempotent, and treats the quality classifier as a model with labels, a baseline and metrics.
- **The staff-level bar that the listing names:** The candidate drives the scope and owns the trade-offs. They tie every filter to a measured effect on the trained model through proxy ablations. They make the dataset reproducible and versioned with an atomic manifest. They plan for contamination, personal data, opt-outs and deletion from the start. They name the feedback-loop risk of a classifier that narrows the data, and they say who should own each policy decision.
