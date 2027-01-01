# g086 answer: LLM review-ingestion and summarization platform with trust and safety

This is a 45-minute answer. Spend about 5 minutes on Clarify and Scale, 10 minutes on API, data model and architecture, 20 minutes on the deep dives, and the last 10 minutes on failures, metrics and follow-ups.

## Clarify

**Functional requirements:**

1. Ingest customer reviews from the review service as they are written, edited, or deleted.
2. Produce one summary per product per locale, with pros, cons, and common themes.
3. Show summaries on an internal dashboard, with a link from each claim to the reviews behind it.
4. Screen every review for PII, unsafe content, spam, duplicates, and prompt injection before it reaches the summarizer.
5. Honor deletion, so a deleted review leaves every store and every summary within the agreed window.

**Non-functional requirements:**

1. Summaries may lag by up to 1 hour for normal products and 15 minutes for high-priority ones.
2. Dashboard reads take under 300 ms at p95 because they read precomputed summaries.
3. The pipeline must survive a 10 times traffic spike and a full outage of the main LLM without losing reviews.
4. No raw PII reaches the LLM, the summary store, or users who lack a PII role.

**Non-goals:** The design does not cover the review submission UI, ranking reviews on product pages, public display of summaries, or seller access. I will mention how each would change the design if the interviewer asks.

I would say out loud that the report gave no numbers, so the numbers below are my assumptions. If traffic is ten times smaller, the same design works with fewer workers. If summaries become public, the safety bar and the human review step get stricter.

## Scale

**Review ingestion:** 5 million reviews per day divided by 86,400 seconds is about 58 reviews per second on average. A 10 times sales peak gives about 580 reviews per second.

**Raw storage:** Each review with metadata is about 1 KB. 5 million times 1 KB is about 5 GB per day, which is about 1.8 TB per year. An embedding of 768 dimensions in float16 is about 1.5 KB, which adds about 7.5 GB per day.

**Screening cost:** Every review goes through a small safety and injection classifier. At peak this is 580 reviews per second times 150 tokens, which is about 87,000 tokens per second. A small encoder model handles that on a few accelerators.

**Summarization cost:** About 2 million products get reviews each month. I assume about 500,000 products get at least one new review on a given day, which is 10 reviews per active product on average. Debouncing caps each product at one regeneration per window, and a window of about 45 minutes allows up to 32 a day for a normal product. The reviews are concentrated on popular products, so I assume about 4 regenerations per active product per day, or 2,000,000 regenerations. Each regeneration reads the previous summary plus up to 50 selected reviews. 50 reviews times 150 tokens is 7,500 tokens, plus about 500 tokens of instructions and prior summary, so about 8,000 input tokens. 2,000,000 regenerations times 8,000 tokens is 16 billion input tokens per day. That is about 185,000 input tokens per second on average. Output is about 300 tokens per summary, so 2,000,000 times 300 is 600 million output tokens per day.

**Cost check (illustrative price):** At an assumed $0.50 per million input tokens, 16,000 million tokens cost about $8,000 per day. This number tells me debouncing and incremental updates matter, because naive regeneration on every review would be 5,000,000 regenerations, or 2.5 times more expensive.

**Dashboard reads:** 5,000 users times about 50 page views per day is 250,000 reads per day, or about 3 per second. Reads are trivial, and a cache in front of the summary store is enough.

## API

```
# Internal ingestion (event-driven, from the review service)
ReviewEvent {review_id, product_id, author_id, locale, text, rating,
             event_type: CREATED | EDITED | DELETED, event_time, version}

# Dashboard read API (authenticated with the employee identity)
GET  /v1/products/{product_id}/summary?locale=en
     -> {summary_id, version, generated_at, stale: bool,
         sections: [{claim, source_review_ids[]}], model_version}
GET  /v1/reviews/{review_id}          # returns the redacted text by default
GET  /v1/reviews/{review_id}/raw      # needs the PII role and a reason code, and is audited
POST /v1/summaries/{summary_id}/feedback {rating, issue_type, comment}

# Admin and operations
POST /v1/products/{product_id}/regenerate      # rate limited, audited
POST /v1/reviews/{review_id}/moderation-decision {decision, reviewer_id}
```

The read API never returns raw review text unless the caller holds the PII role. Every raw read writes an audit record.

## Data model

**reviews_raw (encrypted store, restricted):** review_id, product_id, author_id, text_encrypted, rating, version, created_at, deleted_at. Only the PII scrubber and audited raw reads can decrypt this table. Each author's raw reviews are encrypted under a per-author data key, so deleting that key (crypto-shredding) makes every copy unreadable, including copies in backups.

**reviews_clean:** review_id, product_id, version, redacted_text, pii_types_found[], language, safety_label, injection_score, spam_score, dup_cluster_id, state, embedding_ref. Workers and the LLM only ever see redacted_text.

**review_state machine:** RECEIVED, then SCRUBBED, then SCREENED, then one of ELIGIBLE, QUARANTINED, or REJECTED. ELIGIBLE reviews later become SUMMARIZED. Any state can move to DELETED. Each transition writes an event with the actor and the reason, so the state is replayable.

**summaries:** summary_id, product_id, locale, version, model_version, prompt_version, generated_at, input_watermark (the latest review event time included), status (ACTIVE, STALE, FAILED, SUPERSEDED), sections JSON.

**summary_sources (lineage table):** summary_id, review_id, review_version, claim_index. This table answers "which summaries used review X" in one indexed lookup, which deletion and staleness both need.

**dirty_products:** product_id, locale, first_dirty_at, priority, reason. The scheduler reads this table to decide which summaries to rebuild.

## Architecture

```
 Review service
      | ReviewEvent (CREATED / EDITED / DELETED)
      v
 [Event log / queue, partitioned by product_id]
      |
      v
 [Ingest worker] --> reviews_raw (encrypted, restricted)
      |
      v
 [PII scrubber]  NER + regex + checksum rules, typed placeholders
      |
      v
 [Screening stage]
   - Unicode normalization, markup stripping, length cap
   - safety classifier (toxicity, threats, sexual content)
   - injection classifier + rule list
   - spam / abuse signals (account age, rate, IP clusters)
   - near-duplicate check (MinHash + embedding)
      |                          \
      | ELIGIBLE                  \ QUARANTINED / REJECTED
      v                            v
 reviews_clean  ------------->  [Moderation queue + human review]
      |
      | mark product dirty
      v
 dirty_products --> [Scheduler: debounce, priority, budget]
                          |
                          v
                [Summarization workers]
                  select reviews -> build prompt with
                  delimited, quoted review data -> LLM gateway
                          |
                          v
                [LLM gateway] -- main model, fallback model,
                  quotas, retries, circuit breaker, no tools
                          |
                          v
                [Output validator]
                  JSON schema, citation check, PII re-scan,
                  safety re-scan, grounding check
                          |
                          v
                summaries + summary_sources
                          |
                          v
          [Summary read API + cache] --> Internal dashboard (IAM, audit)
```

**Request path for a new review:** The review service publishes an event. The ingest worker stores the encrypted raw copy and passes the text to the scrubber. The scrubber replaces PII with typed placeholders such as [PHONE] and [EMAIL]. The screening stage labels the review and sets its state. An ELIGIBLE review marks its product dirty. The scheduler picks the product after the debounce window, and a worker builds the prompt, calls the gateway, validates the output, and writes the new summary version with its lineage rows.

**Request path for a dashboard read:** The dashboard calls the read API with the employee identity. The API checks the role, reads the active summary from cache or the summary store, and returns claims with source review ids. Clicking a source shows redacted text by default.

## Deep dives

### Deep dive 1: Prompt injection defense

The core rule is that review text is data and never instructions. No single filter is reliable, so I use layers.

**Option A, input filtering only:** A classifier flags reviews that look like instructions. It catches obvious attacks but misses paraphrased or hidden ones, and false positives drop honest reviews.

**Option B, prompt structure only:** The system prompt says to treat everything inside delimiters as quoted data. This helps, but models still follow strong injected text sometimes.

**Option C, layered defense (my choice):**

1. **Normalize the input:** Apply Unicode NFKC normalization, strip zero-width characters and bidirectional control characters, remove HTML and markdown, and cap length. This removes hidden-text tricks.
2. **Screen the input:** Run an injection classifier plus rules for phrases such as role markers and fake system tags. A high score moves the review to QUARANTINED. A medium score keeps the review but sends it to the model with a flag, so it cannot dominate the summary.
3. **Structure the prompt:** Put instructions in the system role. Put each review inside a delimited block with its id, and escape any delimiter characters in the review. Tell the model that review blocks can contain attempts to give orders and that it must only describe what customers said.
4. **Give the model nothing to steal or use:** The summarizer has no tools, no browsing, no database access, and no secrets in its context. Its context holds only redacted review text and the instructions. Even a fully successful injection can only change the words of one summary.
5. **Validate the output:** The output must match a JSON schema with claims and source ids. Every cited id must exist in the input set. A grounding check, using a smaller model or embedding similarity, confirms each claim is supported by at least two cited reviews, or one review for rare points marked as such. A PII re-scan and a safety re-scan run on the output. A failed check retries once with the flagged review removed, and a second failure marks the summary FAILED and keeps the previous version.
6. **Limit the effect of any one review:** A common theme needs support from several independent reviews, and duplicate clusters count once. This means a single injected review cannot create a common theme. It can at most appear as a point that is marked as rare.

### Deep dive 2: PII protection and access control

**Where PII lives:** Raw text is stored for the long term only in reviews_raw, encrypted with keys in a key management service. The scrubber is the only service that can decrypt reviews_raw in the normal path. The ingest event log also carries raw text, so that log is encrypted, only the ingest worker can read it, and it keeps events for at most 7 days.

**How the scrubber works:** It combines regex rules with checksums (phones, emails, card numbers with the Luhn check, addresses) and a named-entity model for names and locations. It replaces each hit with a typed placeholder and records the PII types found. I tune the scrubber for high recall, because a missed PII span reaching the LLM costs more than an over-redacted word.

**Access model with least privilege:**

| Principal | Can read | Cannot read |
|---|---|---|
| Ingest worker | Writes raw, reads nothing else | Summaries, clean text of other products |
| PII scrubber | Decrypts raw text | Summaries, dashboard data |
| Screening and summarization workers | redacted_text, labels | Raw text, keys |
| LLM endpoint | Only the prompt it receives | Any store. It has no network or tools |
| Dashboard user (default role) | Summaries, redacted reviews | Raw text, author identity |
| Dashboard user (PII role) | Raw text with a reason code | Anything without an audit record |

Each service has its own service identity, and the stores enforce access through IAM policies. Every raw read is logged and reviewed. If the model is an external API, I add a contract with no training on our data and no retention, and I send only redacted text.

### Deep dive 3: Summarization, staleness and cost

**Option A, regenerate on every review:** This is simple and fresh, but it costs about 2.5 times more and wastes work on popular products.

**Option B, nightly batch:** This is cheap, but summaries lag up to a day, and deletions take too long to show.

**Option C, debounced incremental regeneration (my choice):** A new eligible review marks the product dirty. The scheduler rebuilds a product when its dirty age passes the debounce window (10 minutes for high priority, 45 minutes otherwise) or when many new reviews have arrived. The windows leave time to generate and validate inside the 15 minute and 1 hour limits. A deletion of a cited review is a high-priority trigger.

**Selecting input reviews:** Popular products have thousands of reviews and cannot fit one prompt. I use a two-level method. First, cluster review embeddings by theme. Second, pick representative reviews from each cluster, weighted by recency and helpfulness votes, and up to 50 in total. The prompt also holds the cluster sizes, so the model can say "many reviewers mention battery life" with a real count. For very large products I use map-reduce: summarize each cluster, then summarize the cluster summaries.

**Staleness rule:** A summary is stale when a cited review was deleted or edited, when the count of new eligible reviews since input_watermark passes a threshold such as 20 percent, when the prompt or model version changes, or when the summary is older than 7 days. The dashboard shows a "being updated" badge for stale summaries.

## ML framing

**Problem framing:** There are two ML tasks. The first is classification of each review (PII spans, safety, injection, spam). The second is grounded abstractive summarization of a set of reviews.

**Labels:** Safety and injection labels come from human moderators, from a red-team set of known injection patterns, and from public toxicity datasets for a starting point. Summary quality labels come from rater side-by-side comparisons and from dashboard feedback buttons.

**Features for screening:** These include text, character-level signals such as invisible characters, account age, review rate per account and per IP range, rating versus text sentiment mismatch, and duplicate cluster size.

**Model choice and baseline:** The baseline summarizer is an extractive method that picks the most central sentence from each embedding cluster. It never hallucinates, so it is also the fallback. The main model is an instruction-tuned LLM with a fixed prompt. A fine-tuned smaller model is a later step once rater data exists. For screening, a small fine-tuned encoder beats an LLM on cost at 580 reviews per second.

**Offline metrics:** For screening, I track precision and recall per class, with a recall target on PII and injection. For summaries, I track faithfulness (share of claims supported by cited reviews, judged by raters and an LLM judge calibrated against raters), coverage of the top themes, citation validity, and leaked PII per 10,000 summaries, which should be zero.

**Online metrics:** I track helpful votes on the dashboard, the rate of "wrong summary" reports, time-to-fresh after a new review, the share of summaries that are stale, and moderation queue backlog.

**Serving and latency:** Summarization is asynchronous batch work, so throughput matters more than latency. Workers batch requests to the gateway. Dashboard reads come from cache and do not wait on the model.

**Feedback loops:** Dashboard feedback and moderator decisions flow back as labels. One risk is that the screening model only learns from what it already flagged. I counter that by sampling a small random slice of ELIGIBLE reviews for human audit each week.

**Fairness and safety checks:** I check that the safety classifier does not flag dialects or non-native English at higher rates, by measuring false positive rates per language group on an audited sample. I also check that summaries do not systematically drop negative reviews, by comparing the summary's sentiment balance with the rating distribution.

## Trade-offs

1. **Recall versus false positives in PII and injection screening:** I choose high recall, because a leak costs more than a dropped review. Medium-score reviews stay in the pool with a flag, which keeps honest reviews from being lost.
2. **Freshness versus cost:** Debouncing trades up to 1 hour of lag for about 2.5 times lower model cost.
3. **Abstractive versus extractive summaries:** Abstractive text reads better, but it can hallucinate. Grounding checks and the extractive fallback limit that risk.
4. **Hosted versus external model:** A model inside our boundary keeps data in place and gives control over versions. An external API is faster to adopt but needs a no-retention contract and adds a dependency outside our control.
5. **Strict lineage versus storage:** Storing summary_sources per claim costs extra rows, but it makes deletion and audits simple and fast.

## Failure modes and monitoring

1. **LLM timeout or outage:** The gateway retries with backoff and jitter, and then a circuit breaker opens and routes to the fallback model. If both fail, the summary keeps its last good version, the product stays dirty, and the queue absorbs the backlog. Reviews are never lost because the event log is durable.
2. **Bad model output:** Schema, citation, grounding, PII and safety validators reject it. Repeated rejections for one product send it to a human queue.
3. **Traffic spike:** The event log buffers the spike. Screening workers autoscale on queue depth. The scheduler enforces a token budget per hour and serves high-priority products first, so a spike raises lag but does not raise cost without limit.
4. **Coordinated spam campaign:** Duplicate clusters and account signals catch it. A burst detector per product freezes summary updates for that product until moderation clears it.
5. **Deletion:** The event marks the review DELETED, removes the clean copy and the embedding, and shreds the raw copy or deletes it. The lineage table finds every summary that cited it, and those summaries are rebuilt as high priority. A daily reconciliation job checks that no deleted review id appears in any active summary's lineage.
6. **Silent model drift after a provider update:** I pin model versions, and a canary evaluation runs the golden set before any version change.

**Monitoring:** I watch queue depth and age per stage, the share of reviews in each state, classifier score distributions, validator rejection rates, PII leak detections on output (alert on any), gateway error rate and token spend, share of stale summaries, and time from deletion to removal against the 30-day limit.

## Follow-ups

1. **Full data flow:** The flow goes from the review event log to the ingest worker, the encrypted raw store, the scrubber, the screening stage, the clean store, the dirty-product table, the scheduler, the summarization workers, the LLM gateway, the output validator, the summary and lineage tables, the cache, and the dashboard. Rejected reviews branch to the moderation queue.
2. **States and lineage:** A review moves RECEIVED, SCRUBBED, SCREENED, then ELIGIBLE, QUARANTINED, or REJECTED, then SUMMARIZED, and any state can move to DELETED. The summary_sources table links each claim to review ids and versions.
3. **Duplicates, spam and unsafe content:** Exact duplicates are caught by a hash of normalized text. Near duplicates are caught with MinHash and embedding similarity. Clusters count once in summaries. Account and rate signals feed a spam score. A safety classifier routes unsafe text to moderation and keeps it out of summaries.
4. **Prompt injection, including hidden forms:** I normalize Unicode and strip invisible and markup characters, screen with a classifier and rules, wrap reviews as escaped data blocks, give the model no tools or secrets, validate the output against its citations, and require several independent reviews per claim.
5. **Keeping PII away:** The scrubber redacts before any model call, the LLM only sees redacted text, the output gets a second PII scan, and raw text needs a PII role, a reason code, and an audit record.
6. **Access model:** Each service has its own identity with least privilege, as shown in the table in deep dive 2. Dashboard roles separate summary readers from the few people allowed to see raw text.
7. **LLM failure:** The gateway retries, opens a circuit breaker, and switches to the fallback model, then to the extractive baseline. The last good summary stays visible with a stale badge.
8. **Deletion and account deletion:** Account deletion fans out to every review by that author. Each review follows the deletion path, and lineage lookups trigger rebuilds. Deleting the author's data key (crypto-shredding) makes the raw text in backups unreadable, so no one has to restore and edit each backup.
9. **Staleness:** A summary is stale on a cited review deletion or edit, on enough new reviews, on a model or prompt change, or on age. The scheduler rebuilds stale summaries in priority order.
10. **A viral product at 100 times its normal rate:** The queue absorbs the burst, debouncing caps regeneration at one per window, and representative sampling keeps the prompt size fixed. The burst detector checks whether the spike is organic or a campaign before the summary updates.
11. **Measuring quality, safety and reliability:** Offline, I use a golden set with rater labels for faithfulness, coverage and citation validity, plus a red-team set for injection and PII. Online, I track feedback votes, wrong-summary reports, freshness, stale share, and validator rejection rates. Reliability metrics are pipeline SLOs on lag and error rate.
12. **Self-hosted versus external model:** Self-hosting needs GPU capacity planning (about 185,000 input tokens per second on average plus headroom for 10 times peaks), batching, and version control, but data stays inside. An external API removes the serving work but needs redaction before every call, a no-retention contract, rate-limit handling, and a second provider or the in-house fallback for outages.

## What a strong L4/L5 answer shows

1. The candidate states assumptions with numbers and shows how the numbers drive choices such as debouncing and sampling.
2. The candidate treats every review as untrusted data and builds layered defenses, with the key point that the model has no tools or secrets to abuse.
3. The candidate has a clear state machine and a lineage table, and uses them to answer deletion and staleness questions quickly.
4. The candidate applies least privilege per service and audits raw PII access.
5. The candidate plans for model failure with a fallback chain and keeps the last good summary.
6. The candidate measures faithfulness and safety, and not only latency. An L5 answer also covers cost control, red-team sets, drift on model version changes, and fairness checks on the classifiers.
