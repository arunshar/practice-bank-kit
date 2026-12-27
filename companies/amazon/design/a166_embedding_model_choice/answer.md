# a166 answer: Choose between a small and a large embedding model

**Short version:** I start with the small model plus hybrid search as the baseline. I move to the large model only when a paired offline test shows a real recall gain, and that gain is worth its cost per query. I treat the model and the stored vector size as two separate choices, because vectors can be shortened and compressed. In my example workload, the large model with compressed 1,024-dimension vectors costs less in total than the small model with full-precision vectors.

**Two-minute spoken answer:**

> The large model usually separates close meanings better, and it helps most on ambiguous, multilingual or domain-specific queries. It costs more per token, and its default vector is twice as long, so the index needs about twice the memory. The small model fits high volume, tight latency, or simple topic matching, especially when a reranker follows. I would choose with data. I would embed the same corpus with both models, compare Recall@K and nDCG@K on held-out queries with hard negatives, and then run an A/B test with latency and cost guardrails. If large wins but costs too much, I first shorten and quantize its vectors, because memory is often the biggest bill. Then I try hybrid search, better chunks, a reranker, and a fine-tuned open model.

**Clarify:**

- **Product:** Do people read the results, or does an LLM read them? I assume both.
- **Cost of a miss:** Is a missed document a small annoyance or a serious error? This question matters most, because it sets the value of extra recall.
- **Queries:** How many are multilingual, ambiguous or full of codes such as part numbers?
- **Scale:** I assume 100 million chunks, 500 queries per second on average and 1,500 at peak.
- **Latency:** I assume a p95 of 200 ms for retrieval.
- **Data policy:** May this text leave our account? If it may not, both candidates are out, and I run the same test on models that we can host.

**Framing:** This is a constrained choice. I maximize answer success subject to limits on p95 latency and monthly cost. The unit I compare is a full configuration (model, dimensions, precision, index settings and reranker), because the model name alone does not fix quality or cost.

**Compare the two models:**

| Point | Small | Large |
|---|---|---|
| Retrieval quality | It is a strong baseline. | It is usually better, and the gain depends on the domain. |
| Default dimensions | 1,536 (check) | 3,072 (check) |
| Price per million tokens | $0.02 (check) | $0.13, or 6.5 times more (check) |
| Raw float32 vector | 6.1 KB | 12.3 KB |
| Search work per distance | The work is 1x, and more vectors fit in the CPU cache. | The work is about 2x at full size. |
| Query embedding latency | I must measure it. | I must measure it. Network time and queueing can hide the model difference. |
| Best fit | High volume, tight memory and simple topic matching | Costly misses, fine distinctions, and multilingual or specialist text |

Both models accept a parameter that returns a shorter vector, as I remember. They were trained so that the first dimensions carry most of the meaning, so a shortened vector still works. A shortened vector must be scaled back to unit length if I cut it myself.

**Scale:** All prices here are planning numbers. I use decimal units and a 30-day month.

**First embedding of the corpus:** 100M chunks x 400 tokens = 40 billion tokens. Small costs 40,000 x $0.02 = $800. Large costs 40,000 x $0.13 = $5,200. At a rate limit of 10 million tokens per minute, the job takes 4,000 minutes, or about 2.8 days.

**Monthly tokens:**

- Queries use 500 x 86,400 x 20 = 864 million tokens per day, or 25.92 billion per month.
- Updates use 2M chunks x 400 = 800 million tokens per day, or 24 billion per month.

**Index memory:** Raw size is chunks x dimensions x bytes per dimension. An HNSW graph with M = 16 adds about 32 links x 4 bytes = 128 bytes per chunk, or 12.8 GB. I keep 3 copies with 25% headroom, so I multiply by 3.75. I assume $4 per GB of memory per month. The int8 rows also keep float32 vectors of the same length on disk in 3 copies at $0.10 per GB per month, for a second scoring pass.

| Configuration | One copy | Query tokens | Update tokens | Memory | Disk | Total per month |
|---|---|---|---|---|---|---|
| Small, 1,536, float32 | 627 GB | $518 | $480 | $9,408 | $0 | $10,406 |
| Large, 3,072, float32 | 1,242 GB | $3,370 | $3,120 | $18,624 | $0 | $25,114 |
| Small, 1,536, int8 | 166 GB | $518 | $480 | $2,496 | $184 | $3,679 |
| Large, 1,024, int8 | 115 GB | $3,370 | $3,120 | $1,728 | $123 | $8,340 |

**Main lessons from the numbers:**

- Memory is the largest cost at full precision. Compression matters more than the model choice there.
- After compression, large costs $4,661 more per month than small. That is about $3.60 per million queries.
- If large finds the right document for 2 more queries in every 100, it recovers 20,000 queries per million. Each recovered query then costs about $0.00018. A business owner can judge that number.
- For RAG, 3,000 context tokens at an assumed $1 per million cost $0.003 per answer. The embedding gap of $0.0000036 per query is about 0.1% of that.

**Latency budget (p95 targets, to be measured):** I give 60 ms to the query embedding, 30 ms to vector and keyword search in parallel, 70 ms to the reranker and 20 ms to merging and network. The sum is 180 ms, which leaves 20 ms spare. Tail values do not add exactly, so I check the end-to-end p95 directly.

**API:**

```text
POST /v1/retrieve
  { query, tenant_id, filters, top_k, mode: "search" | "rag" }
  -> { results: [ { chunk_id, doc_id, score, source } ],
       index_version, degraded: bool, request_id }

POST /v1/documents            # upsert, idempotent on (doc_id, doc_version)
DELETE /v1/documents/{doc_id}

POST /internal/eval-runs
  { config_a, config_b, query_set_id, cutoffs: [5, 10, 50] }
  -> { run_id }
```

The caller never names a model. The service maps the request to an index version, so I can change the model without a client change.

**Data model:**

| Record | Fields |
|---|---|
| Chunk | chunk_id, doc_id, doc_version, tenant_id, text, language, metadata, content_hash |
| Vector | chunk_id, index_version, vector, access labels for filtering |
| Index version | index_version, model, model_version, dimensions, precision, chunker_version, ANN settings, state |
| Judgment | query_id, chunk_id, grade 0 to 3, judge, guideline_version |
| Retrieval log | request_id, experiment arm, index_version, candidate ids with ranks, latency by stage |

One index version holds vectors from one model configuration only. Two models place text in unrelated spaces, so a score between them means nothing. The `content_hash` lets me skip text that has not changed. That saves money on every update.

**Architecture:**

```text
INDEXING
documents -> chunker -> content hash check -> embed (batch) --> vector index vN
                    \                                      \--> shadow index vN+1
                     \-> keyword index (BM25)

SERVING
query -> cache -> embed query --> ANN search (vN) --\
             \                                       merge (RRF) -> reranker -> top K
              \-> keyword search (BM25) ------------/   (gated)       |
                                                             search page or LLM
                                                                      |
EVALUATION                                                            v
judged queries -> exact search -> ANN search -> full pipeline    logs and feedback
        ^                                                             |
        \----------------- sampled and labeled queries <--------------/
```

**Deep dives:**

### 1. Labels and the evaluation set

- I sample real queries by traffic, and I add extra queries from slices such as rare, multilingual, long and code-like queries. I report the slices separately and weight them back for the overall number.
- I split by time and by query group, so that near copies of one query do not sit on both sides of a tuning split.
- I pool the top 50 results from small, large and BM25, and judge the pool blind. If I judged only the small model's results, unseen good results from large would count as wrong.
- Human judges grade 0 to 3 with a written guide. An LLM judge can extend coverage after I measure its agreement with humans on a shared sample.
- Hard negatives are passages that look right but do not answer the query. They show whether the large model really separates close meanings.
- Clicks are weak labels. They favor documents that the current system already shows near the top.

### 2. A fair offline comparison

I run three stages, because each one isolates a different cause.

1. **Exact search:** I use the same chunks and filters, and I score every vector. Any difference comes from the embeddings.
2. **ANN search:** I first use identical settings for both, which shows the direct swap. The same settings can give different ANN recall at different vector sizes. I therefore also tune each index to the same ANN recall against exact search, and I compare latency and memory there.
3. **Full pipeline:** I add keyword search and the reranker. A gain at stage 1 can vanish here, and this stage decides the choice.

The baselines are BM25 alone and hybrid search with the small model. I test small and large at several sizes, such as 512, 1,024 and full, in float32 and int8.

| Question | Metric |
|---|---|
| Did we find the evidence? | Recall@50 before reranking, and the share of queries with an answer-bearing chunk in the top K |
| Is the order good? | nDCG@10 for graded labels, and MRR when one right answer is enough |
| Is the RAG answer good? | Grounded correctness, citation accuracy and hallucination rate |
| Can we run it? | p50 and p95 latency, index size, and cost per thousand queries |

**Sample size:** Both models see the same queries, so I use a paired test. If the per-query difference in Recall@10 has a standard deviation of 0.3, I need about 7.85 x 0.09 / 0.0004 = 1,766 queries to detect a 2-point gain. That uses 80% power and a 5% two-sided test. I report a bootstrap interval over queries, both overall and by slice.

**Decision rule:** I write the rule before I see results. I ship large if the lower end of the interval is above zero, the gain is worth its cost per recovered query, no key slice gets worse, and p95 stays within budget.

### 3. When I pick each one

| Pick small | Pick large |
|---|---|
| Volume or corpus size makes cost the main limit. | A miss is expensive, as in legal, support or high-value ad matching. |
| Queries need broad topic matching. | Queries need fine distinctions, several languages or specialist terms. |
| A light reranker recovers most of the lost quality. | The right document is often missing from the top 50, so a reranker cannot help. |
| Memory or latency limits are tight, even after compression. | The measured gain survives the full pipeline. |

### 4. Large wins but costs too much

I look at which part of the bill is too high first. Then I try these steps in order of effort.

1. **Shorten and quantize the vectors:** This cuts memory and leaves the token bill alone. I search int8 vectors in memory, then rescore the top 200 with the float32 vectors from disk.
2. **Avoid repeated work:** I skip unchanged chunks, cache common queries and use a batch price where the provider offers one.
3. **Use hybrid search:** BM25 catches exact names and codes that vectors blur. I merge the lists with reciprocal rank fusion, which uses ranks and needs no score calibration.
4. **Improve chunks and queries:** I split on headings, add the document title to each chunk, use metadata filters, and rewrite vague queries.
5. **Rerank the small model's candidates:** A cross-encoder reads the query and passage together, so it judges order well. An LLM can also rerank, but it usually costs more and adds more delay. It cannot recover a document that never entered the candidate list, so I check Recall@50 first.
6. **Fine-tune an open encoder:** I train with a contrastive loss on query and passage pairs, with mined hard negatives. The pairs can come from human labels or from weak labels such as clicks. I assume that the two API models cannot be fine-tuned by us. If I want to learn from the large model's outputs, I check the provider's terms first.

**The reranker is not free:** At 1,500 queries per second and 50 candidates, it scores 75,000 pairs per second. If one GPU scores 2,500 pairs per second, I need 30 GPUs. At $1 per GPU hour, that is $21,600 per month, which is far above the $4,661 gap. If I rerank only the least certain 20% of queries, I need 6 GPUs and $4,320. I measure the real throughput before I trust either number.

### 5. Sending only hard queries to the large model

This idea sounds cheap, but it has a hidden cost. A large-model query vector can search only large-model document vectors. I must therefore embed the whole corpus twice and keep two indexes.

For my workload, sending 20% of queries to large costs $3,679 + $674 (hard queries) + $3,120 (second update stream) + $1,851 (second index) = about $9,324. Sending every query to large costs $8,340, so routing loses here. Routing wins when query tokens dominate the bill and the corpus is small or rarely changes.

One cheaper form keeps large document vectors only on disk. The small index finds 200 candidates, and hard queries rescore them with the large vectors. It costs about $7,596, and it cannot find documents that the small index missed.

I define a hard query with a small classifier or a low-confidence signal, such as a tiny gap between the top scores. I set that threshold on judged data, because score ranges differ between models.

### 6. Online experiment

- **Before the test:** I run the new index in shadow mode on copied traffic to check latency, errors and result overlap. Users see no change.
- **Unit:** I randomize by user, so one person sees one system. I analyze by user too.
- **Arms:** The control is the current full pipeline. The treatment changes only the embedding configuration.
- **Primary metric:** For search, I use the share of sessions with a successful result and no quick reformulation. For RAG, I use the rate of resolved questions.
- **Guardrails:** I watch p95 latency, error rate, empty results, cost per query, user satisfaction ratings, complaint rate and the main business metric. For ads, I also watch ad relevance and advertiser return.
- **Size:** For a 30% baseline and a gain of 0.5 points, I need about 16 x 0.3 x 0.7 / 0.005^2 = 134,400 users per arm, counting one outcome per user.
- **Length:** I run at least one or two full weeks, and I check for a sample ratio mismatch before I read the results.
- **Interleaving:** For ranked search, I can mix both lists on one page first. It needs fewer users to detect a preference, but it does not measure long-term effects.

### 7. Features, serving and migration

- **Features:** The embedding input is the chunk text plus its title. Language, date and access labels stay as filters. The reranker can also use the BM25 score, the vector score and freshness.
- **Serving:** I pool connections and set a short timeout on the embedding call. If the call fails, I return BM25 results and mark the response as degraded.
- **Migration:** I build the new index beside the old one and write each update to both. I backfill, compare counts and judged queries, then move traffic from 1% to 100%. The old index stays warm for rollback. Query model and index version switch together in one routing record.

**Trade-offs:**

| Choice | Gain | Cost |
|---|---|---|
| Large over small | It usually improves recall on hard queries. | It charges 6.5 times more per token at my assumed prices. |
| Shorter or int8 vectors | They cut memory sharply. | They lose some recall, which rescoring partly restores. |
| Reranker | It improves the order at the top. | It adds latency and GPU cost, and it cannot fix missing candidates. |
| Hybrid search | It handles exact terms. | It adds a second index and a merge step. |
| Fine-tuned open encoder | It fits our domain and keeps data in our account. | It needs labels, training, hosting and retraining. |
| API model | It needs no model hosting. | It adds a network call, a vendor dependency and a data policy review. |

**Failure modes and monitoring:**

| Failure | Signal | Response |
|---|---|---|
| Query and index use different models | Judged canary queries drop to near-random recall | Reject any request whose model does not match the index version |
| The provider changes or retires a model | The vectors of fixed canary texts move | Pin the version and keep a tested replacement index |
| The embedding API slows or fails | Timeouts and p95 rise | Use the query cache, then BM25 only |
| Updates fall behind | The age of the oldest pending update grows | Scale the workers and alert the owner |
| ANN recall drops after many deletes | Sampled ANN results differ from exact results | Rebuild or compact the index |
| Queries drift to new topics | Slice metrics drop and low-confidence queries rise | Sample and label new queries, then test again |
| Cost rises | Tokens per request or cache misses rise | Apply per-tenant limits and check for repeated embedding |

**Feedback loops:** The system logs clicks only on what it shows, so training on raw clicks makes the current model look better than it is. I give a small share of traffic light exploration, correct for position, and keep a judged set that does not depend on clicks.

**Safety:**

- Access filters run inside the search, before any text reaches the reranker or the LLM.
- Vectors can leak information about their source text, so I encrypt them and delete them with the document.
- Retrieved text is data, and the LLM prompt must not treat it as instructions.
- I compare recall by language and customer group, so an average gain cannot hide harm to one group.

**Follow-ups:**

1. **Large is over budget. How do you narrow the gap?** I shorten and quantize first if memory is the main cost. I then test hybrid search, chunking, a gated reranker and a fine-tuned open encoder. I add one step at a time and keep only the steps that pay for themselves.
2. **Can documents use small and hard queries use large?** They cannot share one index, because the two spaces do not match. I need a second set of large document vectors, or a learned mapping that I would have to train and test.
3. **Does large still cost more after shortening?** Its token price stays the same, so it costs more than small at equal compression. It can still cost less than small at full precision.
4. **The offline gain is real but the A/B test is flat. Why?** I check whether the arms really returned different results. I then check whether the reranker or LLM hid the gain, whether added latency cancelled it, whether the test had enough users, and whether the judged queries match live traffic.
5. **How do you change models with no downtime?** I use a shadow index, double writes, a gradual traffic shift and a warm rollback index.
6. **When does small plus a reranker cost more than large?** It costs more when query volume is high and every query is reranked. My example gives $21,600 for full reranking against a $4,661 model gap.

**What a strong answer shows at each level:**

- **L4:** The candidate explains quality against cost, names Recall@K and nDCG@K, and picks a model for a stated use case.
- **L5:** The candidate also builds a fair paired test with pooled labels and hard negatives. They size the index with arithmetic, and they design an A/B test with guardrails.
- **L6:** The candidate also separates the model from the vector size, and prices the full pipeline. They notice that routing needs two indexes and that a reranker cannot fix missing candidates. They set the decision rule before the test and connect it to the cost of a miss. They commit to a choice, and they say which evidence would change it.
