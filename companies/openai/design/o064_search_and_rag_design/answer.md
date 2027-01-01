# o064: Design answer

**Short version:** I train a two-tower embedding model with a contrastive loss and mined hard negatives. Each query runs keyword search and vector search in parallel, and rank fusion merges the two lists. A cheap ranker cuts the merged list to 50, and a cross-encoder orders those 50. For an assistant answer, the best 6 chunks go to a language model that must cite them, and the system abstains when the evidence is weak. I measure each stage alone, because a ranker cannot repair a document that retrieval missed.

**Suggested pacing for 60 minutes:** Spend 5 minutes on scope and framing, 5 on scale, and 10 on one spoken pass through the full query path. Spend 30 on the deep dives that the interviewer picks. Use the last 10 for evaluation, failures and launch.

**How to speak it without a diagram:** Name the stages with a count at each one. "One billion chunks become 400 candidates, then 50, then 10 results, and 6 chunks reach the language model." The interviewer can then point at any number and go deeper.

All traffic, throughput and quality numbers below are planning assumptions. Nothing here is a measured result.

**Clarify:**

| Question | Assumption |
|---|---|
| Is the output a ranked list, a written answer, or both? | Both, from one retrieval service |
| How large is the corpus, and how fast does it change? | 1 billion chunks, with 2% changing each day |
| How much traffic is there? | 50 million searches a day |
| What is the latency target? | 250 ms for results, and 1.5 s for the first checked sentence, both at p95 |
| What training data exists? | Consented click logs, public question sets and a small expert set |
| What do queries look like? | A mix of short keywords, exact names or codes, and full questions |
| Is a missed document worse than a noisy one? | Yes at retrieval. At ranking, the top few results must be precise. |

**ML framing:** The system makes four predictions, and each has its own label and metric.

1. **Retrieval** finds the chunks that could be relevant. Its goal is recall.
2. **Ranking** orders the candidates for this query. Its goal is precision at the top.
3. **The evidence gate** predicts whether the top chunks are enough to answer.
4. **Generation** writes an answer that the chunks support.

The product goal is a satisfied search. That means a useful click or an accepted answer, with no quick rewrite of the query.

**Scale:**

*Traffic:*

- 50,000,000 / 86,400 = about 579 searches a second on average.
- 579 x 4 = 2,316, which I round up to 2,400 a second at peak.
- The assistant answers 60% of them, or 1,440 a second.

*Vector index:*

- Float32 vectors with 768 dimensions need 1B x 3,072 B = 3.07 TB.
- 8-bit vectors need 1B x 768 B = 768 GB.
- An HNSW graph over 8-bit vectors adds about 128 B of links per chunk, so one copy needs 896 GB of memory.
- Product quantization (PQ) stores each vector in 96 B. With an 8 B ID, one copy needs 104 GB of memory.
- I choose PQ codes inside an inverted-file index (IVF-PQ), with the 8-bit vectors on SSD for rescoring. Three copies need 312 GB of memory. Three HNSW copies would need about 2.7 TB.

*Search work:*

- 8 shards hold 125 million chunks each. With 3 replicas, that is 24 nodes, and one node serves 800 queries a second.
- With 65,536 clusters per shard, one cluster holds about 1,900 chunks. Probing 64 clusters scans about 122,000 codes.
- That is 122,000 x 96 B = 11.7 MB per query, or about 9.4 GB a second on each node.
- Each shard rescores its best 125 chunks, so one node makes 800 x 125 = 100,000 SSD reads a second. A load test must confirm that the drives sustain it.

*Keyword index and text:*

- About 200 distinct terms per chunk at 2 B each gives 1B x 400 B = 400 GB, or 50 GB for each of 8 shards.
- The chunk text needs 1B x 1.2 KB = 1.2 TB.

*Embedding the corpus:*

- At an assumed 1,500 chunks a second per GPU, one GPU needs about 667,000 s, or 7.7 days. With 64 GPUs, the job takes about 2.9 hours.
- Daily changes are 20 million chunks, or about 231 a second on average.

*Ranking:*

- The cheap ranker scores 2,400 x 400 = 960,000 rows a second. At 5 microseconds a row, that is 4.8 busy cores, or 10 cores at 50% use.
- The cross-encoder scores 2,400 x 50 = 120,000 pairs a second. At an assumed 4,000 pairs a second per GPU, that is 30 GPUs, or 50 at 60% use.
- Scoring all 400 candidates would need 8 times as many, or 400 GPUs. This is the reason for the cheap stage.

*Generation:*

- One prompt has 6 chunks x 300 tokens plus 400 tokens of rules and question, or 2,200 tokens. One answer has 250 tokens.
- Peak load is 1,440 x 2,200 = 3.17 million input tokens a second, and 1,440 x 250 = 360,000 output tokens a second.
- I assume that one model replica sustains 40,000 input and 4,000 output tokens a second together. The input needs 80 replicas and the output needs 90. At 60% use, that is 150 replicas.

Generation is the largest compute cost, and the cross-encoder is second. Vector search is cheap after compression.

*Latency budget at p95:*

| Step | Time |
|---|---|
| Query understanding | 20 ms |
| Query embedding | 15 ms |
| Keyword and vector search, in parallel | 60 ms |
| Fusion and cheap ranker | 10 ms |
| Cross-encoder on 50 candidates | 60 ms |
| Final rules, access recheck and text fetch | 20 ms |
| Network | 30 ms |
| **Ranked results** | **215 ms** |
| Evidence gate and prompt | 10 ms |
| Model queue and first token | 500 ms |
| First sentence, 30 tokens at 60 a second | 500 ms |
| Citation check | 40 ms |
| **First checked sentence** | **1,265 ms** |

The results have 35 ms in reserve, and the answer has 235 ms. Tail values do not add exactly, so traces must check the end-to-end figure.

**API:**

```text
POST /v1/search
{"query": "...", "filters": {"lang": "en"}, "k": 10, "deadline_ms": 250}
200 {"request_id": "r1",
     "results": [{"chunk_id", "doc_id", "title", "snippet", "score", "sources": ["keyword","vector"]}],
     "index_version": "v12", "degraded": false}

POST /v1/answer          -> text/event-stream
event: results   the same list as above, sent first
event: sentence  {"text": "...", "citations": [2]}
event: done      {"outcome": "answered" | "abstained" | "blocked"}

POST   /v1/feedback                {"request_id", "chunk_id", "action"}
PUT    /internal/documents/{id}    {"version", "body", "access_label"}   -> 202
DELETE /internal/documents/{id}
```

Identity and access groups come from the session token and never from the request body. The caller does not name a model, so the team can change models without a client change.

**Data model:**

| Record | Key | Main fields |
|---|---|---|
| Document | `doc_id, version` | title, source, hash, access label, language, dates, status |
| Chunk | `chunk_id` | `doc_id`, version, section path, span, text, access label |
| Vector | `chunk_id, index_version` | PQ code, 8-bit vector |
| Index version | `index_version` | encoder version, dimensions, chunker version, search settings, state |
| Search log | `request_id` | query, candidates with ranks and features, shown order, model versions, experiment arm |
| Outcome log | `request_id, chunk_id` | seen, click, dwell time, citation opened, next query |
| Training pair | `pair_id` | query, positive, negatives with their source, weight, split |
| Judgment | `query_id, chunk_id` | grade 0 to 3, judge, guideline version |

The search log stores the feature values that the ranker used. Training reads those values, so training and serving see the same features.

**Architecture:**

```text
INDEXING
 documents -> parse -> chunk -> hash check --> keyword index
                                    \-> encoder (document side) -> vector index vN
                                                              \-> shadow index vN+1

SERVING
 query -> understand -+-> keyword search (top 200) --\
 (fix, filters)       |                                -> fusion -> cheap ranker -> cross-encoder
                      +-> encoder -> vector (top 200)-/   (<=400)     (50)              |
                                                                                 rules + access recheck
                                                                                 /               \
                                                                        10 results        evidence gate
                                                                                          /            \
                                                                                    abstain    LLM -> citation check

LEARNING
 logs + judgments -> debias -> pairs -> train encoder -> mine hard negatives -+
                                             ^                                |
                                             +--------------------------------+
                                  \-> train rankers -> offline gate -> shadow -> canary -> A/B test
```

**Labels, features, models and baselines:**

| Part | Labels | Inputs | Baseline | Next step |
|---|---|---|---|---|
| Retriever | Query and relevant chunk pairs | Query text, chunk text | BM25 | Pretrained encoder, then contrastive fine-tuning |
| Cheap ranker | Debiased clicks and judgments | BM25, vector score, both ranks, age, source quality, title match | Fused rank | Boosted trees with a LambdaMART loss |
| Cross-encoder | Grades 0 to 3 | Query and chunk read together | Cheap ranker order | Fine-tuned transformer, distilled from a larger one |
| Evidence gate | Answerable or not | Top scores, score gap, agreement of the two searches | One threshold | Calibrated logistic regression |
| Generator | Expert ratings | Numbered chunks and the question | Show the top passage | Instruction-tuned model |

I ship BM25 with the judged query set first. Each later model must beat the previous stage on that set. I split data by time and by query group, so near copies of one query never sit in both training and test.

**Deep dives:**

### 1. Training the embedding model

**Structure:** Two towers share one transformer. One pass encodes the query and another encodes the chunk, each with its own short prefix. I average the token outputs and scale the vector to unit length, so the dot product equals cosine similarity. Documents can be encoded offline because the towers never see each other's text.

**Loss:** For query i with positive chunk d_i, the InfoNCE loss is a softmax over candidates. This is the formula to write on the whiteboard.

```text
L_i = -log( exp(s(q_i, d_i) / t) / sum over j of exp(s(q_i, d_j) / t) )
```

Here s is the cosine similarity of the two unit vectors, and t is the temperature. The sum covers the positive, the positives of the other queries in the batch, and the mined hard negatives. In plain words, the model must pick the right chunk out of the batch. I can add the same loss in the other direction, from chunk to query.

**Which term changes:** In both cases the numerator stays the same, and only the sum in the denominator grows.

| Change | Effect on the denominator | Extra encoding |
|---|---|---|
| Batch size from B to 2B | The in-batch negatives of each query grow from B - 1 to 2B - 1. Most of the new terms are easy and small. | None per pair, because the other chunks are encoded anyway |
| One mined hard negative for each query | Each query gets one more term that is close to the positive. If the batch shares the mined chunks, it gets B more terms. | One more chunk per query |

Here is a small example with t = 0.1, a positive at 0.8, easy negatives at 0.3 and a hard negative at 0.7.

| Batch | Negatives | Probability of the positive | Loss |
|---|---|---|---|
| B = 4 | 3 easy | 0.980 | 0.020 |
| B = 8 | 7 easy | 0.955 | 0.046 |
| B = 4 | 3 easy and 1 hard | 0.720 | 0.328 |

One hard negative raises the loss more than doubling the batch does. In the last row it also receives about 95% of the gradient on the negatives.

**How many negatives:** I would start with 4,096 queries in a batch across all GPUs. Each query brings one positive and one mined negative, and the batch shares all chunks. Each query then sees 8,192 candidates, which are 1 positive and 8,191 negatives. I would test two to four mined negatives per query afterward, because each one adds encoding cost and a risk of false negatives.

**Where positive pairs come from:** The choice depends on the labels.

- **No labels:** Run one sentence through the encoder two times, with a new dropout mask each time. The results differ a little, and they form a positive pair. The other sentences in the batch are the negatives. SimCSE made this method well known.
- **Inference labels:** Data sets for natural language inference mark sentence pairs as entailment, neutral or contradiction. An entailment pair is a positive, and a contradiction pair is a hard negative. Neutral pairs get no special role and appear only as in-batch negatives.
- **Search data:** Real queries with relevant chunks are the best match for this product. The data table below lists them in order of quality.

The dropout method teaches similarity between sentences. Search needs a short question to match a long chunk, so I would use it only to warm up the encoder on our text.

**Triplet loss as an alternative:** It uses one positive and one negative at a time.

```text
L = max(0, margin + s(q, d_neg) - s(q, d_pos))
```

The gradient is zero once the positive leads by the margin, so most random triplets teach nothing and mining matters a lot. InfoNCE compares the positive with all negatives at once and weights the hard ones by itself. With a single negative, InfoNCE is a smooth form of the triplet loss with margin 0. I choose InfoNCE because it uses the whole batch.

**Temperature:** Common values lie between 0.05 and 0.1. The value t controls how strongly the loss focuses on the hardest negatives. Take a positive with score 0.8 and two negatives with scores 0.6 and 0.3.

| t | Probability of the positive | Loss | Share of the negative gradient on the 0.6 negative |
|---|---|---|---|
| 1.0 | 0.412 | 0.886 | 57% |
| 0.1 | 0.876 | 0.133 | 95% |
| 0.05 | 0.982 | 0.018 | 99.8% |

The gradient on a negative is its softmax probability divided by t. A low t therefore pushes almost only on the closest negative. That helps fine distinctions, but it also gives false negatives more weight. When t is too low, easy examples have almost no loss left, and the model stops learning from them. When t is too high, all negatives count almost the same, and the model does not learn to separate near copies. I start near 0.05, and I tune it on validation recall or learn it with a lower limit.

**Batch size:** In-batch negatives are free, because the other chunks are already encoded. With batch size B, each query gets B - 1 of them. A larger batch is more likely to hold a difficult one. I gather vectors from all GPUs before the loss. If memory is short, I use gradient caching. It encodes in small pieces without gradients, computes the loss gradient on the vectors, and then encodes again to backpropagate. Plain gradient accumulation does not help, because each small piece sees only its own negatives.

**Sampling bias:** A popular chunk appears as an in-batch negative more often than a rare one, so the model learns to push popular chunks down. I subtract log Q(d) from each scaled score during training, where Q(d) is the chance that chunk d is in the batch.

**Hard negatives:** Random negatives soon become too easy. I mine harder ones in rounds.

1. Take top BM25 results that are not labeled relevant. They share words but miss the meaning.
2. Train the encoder, index a large sample of the corpus with it, and take its own wrong top results.
3. Repeat the second step with the new encoder for one or two rounds, and stop when validation recall stops rising.

**False negatives:** Many mined negatives are really relevant, because nobody labeled them. Training on them teaches the wrong thing. I use a cross-encoder to score each mined chunk and drop those above a threshold. I also remove near duplicates of the positive, and I mask in-batch chunks that are known positives for the same query. I sample from about rank 30 to 200 at first, because the top few ranks hold the most unlabeled positives.

**Data in order of quality:**

| Stage | Pairs | Purpose |
|---|---|---|
| 1 | Title and body, question and answer pages | It teaches broad matching from large, noisy data. |
| 2 | Queries and clicked chunks with long dwell time | It teaches our users' language, with position correction. |
| 3 | Questions that a language model writes for a chunk, filtered by checking that search can find that chunk | It covers new or rare topics. |
| 4 | Expert pairs with mined hard negatives | It sharpens the final model. |

**Distillation:** The cross-encoder is the better judge. I can train the encoder to match the teacher's score gap between a positive and a negative. This also softens the false negative problem, because the teacher gives a relevant negative a small gap.

**Shorter vectors:** I apply the loss to the first 256 dimensions as well as all 768. The index can then use shorter vectors with a smaller loss of recall, and I measure that loss before I use them.

**Training checks:**

- The first loss of a model that cannot tell candidates apart should be near ln(number of candidates). With 8,192 candidates, that is 9.01. Doubling the candidates adds ln 2, or about 0.69, so losses from different batch sizes are not comparable.
- The model must overfit one small batch. If it cannot, the code has a bug.
- Accuracy inside the batch is not recall over the corpus. I track recall@200 against a fixed sample of several million chunks and all hard negatives.
- I watch the average similarity of random pairs. If it rises toward 1, the vectors are collapsing into one direction.

**Reading list from the page:** Check the details in the papers before you quote them.

- **SimCSE:** It trains sentence vectors with InfoNCE at a temperature of 0.05. It has the dropout version and the inference-label version described above.
- **DPR:** It trains separate question and passage encoders with the dot product. Its best setting uses the positives of the other questions in the batch plus one BM25 hard negative per question.
- **ColBERT:** It keeps one vector per token and scores with the best match for each query token. The first version trains on triples of a query, a positive and a negative with a softmax over the two scores.

### 2. Retrieval flow and the approximate index

1. Clean the query, detect its language and pull out filters such as a date. Keep the original text, because a bad rewrite can lose the meaning.
2. Encode the query. A cache holds common queries, with the encoder version in the key.
3. Send the query to all shards of both indexes. The access filter runs inside each search. A filter that runs afterward could remove most of the results.
4. In each vector shard, probe the nearest clusters, score the PQ codes, and rescore the best 125 with 8-bit vectors.
5. Merge the shards into the top 200 for each method.

**Finding the cause of low recall:** I run exact search over the same vectors on a sample.

- If exact search also misses the chunk, the encoder or the chunking is at fault.
- If exact search finds it, the approximate index is at fault. I probe more clusters or rescore more candidates.

For example, encoder recall of 0.92 and index recall of 0.97 give about 0.92 x 0.97 = 0.89 end to end, if the two kinds of miss are independent.

**Chunking:** I split on headings and paragraphs, and I put the document title and section path at the start of each chunk. A chunk that is too large makes one vector cover several topics. A chunk that is too small loses its context. I test sizes at an equal number of prompt tokens.

**Late interaction as an option:** A ColBERT-style model keeps one vector per token and matches each query token to its best chunk token. It is more precise than one vector, but the index is many times larger. I would test it as a middle ranking stage.

### 3. Hybrid retrieval

The two methods fail in different ways. Keyword search misses paraphrases. Vector search blurs rare names, codes and new words that the encoder has never seen. Running both raises recall because their misses overlap only in part.

**Merging:** BM25 scores have no fixed range, and cosine scores sit in a narrow band. Adding them directly is unsafe. Reciprocal rank fusion (RRF) uses only ranks, with 1 / (60 + rank) from each list.

| Chunk | Keyword rank | Vector rank | Fused score |
|---|---|---|---|
| A | 1 | 3 | 0.0323 |
| B | 2 | 10 | 0.0304 |
| C | none | 1 | 0.0164 |

- RRF is my first choice because it needs no training data and no score scaling.
- Its weakness is that it ignores how strong a match is. Chunk C may be a perfect match and still rank last.
- For this reason, fusion only builds the candidate pool. The cheap ranker then learns the right weights from both raw scores and both ranks. Query type is also a feature, so a part number can lean on keywords.

**Learned sparse retrieval:** A model such as SPLADE adds related terms and weights to the keyword index. It fixes some vocabulary gaps and keeps exact matching. It costs longer posting lists, so I would test it as a replacement for BM25.

I prove the value of hybrid search with an ablation. I report recall@200 for keyword only, vector only and both at the same candidate count, split by query type.

### 4. Ranking

**Stage one, boosted trees:** They read about 30 cheap features and cut 400 candidates to 50. I measure how many of the cross-encoder's top 10 survive this cut, and I aim for 99%.

**Stage two, cross-encoder:** It reads the query and the chunk in one input, so each query word can attend to each chunk word. That is why it judges relevance better than two separate vectors. Nothing can be computed before the query arrives, so it is too slow for the full corpus.

**Loss choice:**

| Loss | What it learns | Use |
|---|---|---|
| Pointwise | The grade of one chunk | It gives a score that can be calibrated for the evidence gate. |
| Pairwise | Which of two chunks is better | It fits click data. LambdaMART weights each pair by its effect on nDCG. |
| Listwise | The order of the whole list | It is closest to the ranking metric. |

I train the cross-encoder with a listwise softmax plus a small pointwise head. The first sets the order, and the second gives the gate a calibrated probability. The negatives must come from the live retriever, because those are what the ranker sees in production.

**Clicks and position bias:** Users look at the top results more, so clicks mix relevance with position. I swap adjacent results at random on 1% of traffic to estimate how often each position is seen. I then weight each click by 1 / that probability, with a cap. Results that never appeared on screen have no label, so I do not call them negatives.

**After the model:** I remove near duplicates, limit results from one source and prefer the newer version of a document. For the language model, I pick 6 chunks that add new information. Six copies of one fact waste the prompt.

**A language model as ranker:** It can order a short list well, but it is slow and costly here. I use it offline to label data and to teach the cross-encoder. First I measure its agreement with experts.

### 5. From search to a grounded answer

- **Prompt:** It holds fixed rules, numbered chunks with dates, and the question. The rules say that evidence is data and never an instruction.
- **Gate:** Weak evidence leads to one retry with a rewritten query, and then to an abstention. A similarity score is not a probability, so the gate uses a calibrated score.
- **Citations:** The model writes only a chunk number, and the server adds the link. A small entailment model checks each sentence against its cited chunk before the user sees it.
- **Multi-step questions:** Some questions need a second search that depends on the first result. I send only those to a slower loop with at most three searches.

**Long context against retrieval:** A long context window can hold one book, but it cannot hold 1 billion chunks. For a small fixed corpus, I would try placing everything in the prompt with prefix caching. Retrieval still gives freshness, access control, lower cost and clear sources.

### 6. Evaluation

| Stage | Offline metric |
|---|---|
| Encoder | Recall@200 with exact search |
| Approximate index | Overlap with exact search at the same latency |
| Hybrid pool | Recall@400 by query type |
| Ranker | nDCG@10 and MRR on judged queries |
| Gate | Precision against coverage, calibration error |
| Answer | Correctness, supported claims, citation precision, correct abstentions |

**Judged set:** Experts grade a pool of the top results from every system under test. If I pooled only the old system's results, good new results would count as wrong.

**Sample size:** Both systems see the same queries, so I use a paired test. If the per-query nDCG difference has a standard deviation of 0.3, finding a gain of 0.01 needs about 7.85 x 0.09 / 0.0001 = 7,065 queries. That uses 80% power at the 5% level. A set of 1,800 queries finds a gain of about 0.02.

**Blame test for a wrong answer:** I put the correct chunks into the prompt by hand. If the answer becomes right, retrieval or ranking failed. If it stays wrong, generation failed.

**Online:** The main metric is the rate of satisfied searches. Guardrails are p95 latency, audited unsupported claims, abstentions, complaints and cost. With a base rate of 60%, finding a change of 0.5 points needs about 16 x 0.24 / 0.005^2 = 153,600 users in each arm. Interleaving two rankers on one page needs less traffic, so I use it to choose which ranker goes to the A/B test.

An assistant that answers well can lower clicks. I therefore do not use click rate alone as the success metric.

### 7. Serving and changing models

**Model replacement:** Two encoders place text in unrelated spaces, so a new query vector cannot search old chunk vectors. I build a shadow index with the new encoder, send new edits to both, and compare them on the judged set. Then I move traffic in steps and keep the old index for rollback. The query encoder and its index always switch together.

**Updates:** New chunks go to a small in-memory index that is searched beside the main one, and a job merges it. A deletion writes a tombstone that serving checks at once.

**Caching:** Query vectors and result lists are cached with the index version and access scope in the key. Every hit still passes the deletion and access check.

### 8. Feedback loops and safety

- **Loop:** The model learns only from what it chose to show. A small exploration slot with a quality floor gives new documents a chance to earn labels.
- **Self-citation:** Generated answers never enter the corpus, because the system would then cite itself.
- **Prompt injection:** A document can contain hostile instructions. The answering model has no tools that write and no secrets in its prompt, so a successful attack has little reach.
- **Poisoned content:** Pages can be written to match many queries. I use source quality as a ranking feature and limit results per source.
- **Privacy:** Logs drop personal details, expire on a schedule and support deletion. Rare queries can identify a person, so they stay out of the training data.

**Trade-offs:**

| Choice | Alternative | Reason |
|---|---|---|
| Two towers, then a cross-encoder | One model for both jobs | Search over 1 billion chunks needs stored vectors, and the final order needs joint reading. |
| IVF-PQ with rescoring | HNSW over 8-bit vectors | It uses about one ninth of the memory. HNSW is simpler and often better at high recall, so I would choose it for a corpus of tens of millions. |
| Hybrid search | Vector search only | Names, codes and new terms need exact matches. It costs a second index. |
| RRF first, then a learned ranker | Tuned score weights | RRF works on the first day without labels. |
| Mined hard negatives with filtering | Random negatives only | They improve fine distinctions, but they need a cross-encoder pass to remove false negatives. |
| Fine-tuned open encoder | Hosted embedding API | Training on our own queries is the main reason. A hosted API is the faster start. |
| Check each sentence | Stream raw tokens | It delays the first text by about 540 ms and stops many unsupported claims. |

**Failure modes and monitoring:**

| Failure | Signal | Response |
|---|---|---|
| Vector search is down | Timeouts | Serve keyword results and mark the reply as degraded |
| One shard is slow | Shard p99 | Send a second request to another replica, and return without the shard at the deadline |
| Cross-encoder is overloaded | Queue time | Rank 20 candidates, then fall back to the cheap ranker's order |
| Language model is overloaded | Time to first token | Show the ranked results without a written answer |
| Query encoder and index versions differ | Fixed test queries with known results | Block the release and roll back both together |
| Indexing falls behind | Age of the oldest waiting change | Alert at 15 minutes and add workers |
| Deleted text appears | Audit of deleted IDs, with a target of zero | Block it at serving, then repair the index |
| Query mix drifts | Empty results, abstentions, vector score distribution | Sample and label new queries, then retrain |
| Training data goes wrong | Share of negatives that the cross-encoder calls relevant | Stop the run and check the mining job |

I run a fixed set of judged queries against production each hour. I split every dashboard by query type and language, because an average hides a failing group.

**Follow-ups:**

*Reported questions:*

- **How do you train the embedding model?** I take a pretrained encoder and fine-tune it as two towers with a contrastive loss. The data goes from large noisy pairs to real queries and then to expert pairs.
- **Which loss?** I use InfoNCE, which is a softmax that must pick the true chunk among the negatives. Triplet loss is the older alternative with one negative at a time.
- **Which positives and negatives, and how many?** Positives are relevant chunks from logs, labels or generated questions. Each query has one positive, one mined hard negative and thousands of in-batch negatives.
- **What changes in the formula?** The numerator stays the same. A doubled batch adds many mostly easy terms to the denominator for free. A mined negative adds one large term and costs one more encoding.
- **Retrieval flow, hybrid search and ranking?** One billion chunks become at most 400 candidates from keyword and vector search. Rank fusion merges them, boosted trees keep 50, and a cross-encoder orders those.

*This bank's questions:*

1. **Temperature:** A lower value puts more of the gradient on the closest negatives. When it is too low, easy examples stop teaching and false negatives do more harm. When it is too high, near copies stay mixed.
2. **No labels:** Encode each sentence twice with different dropout masks, or let a language model write a question for each chunk.
3. **Triplet loss:** It sees one negative at a time, and it gives no gradient once the margin holds. InfoNCE uses the whole batch.
4. **Hard negatives:** They come from BM25 and from the current encoder's own mistakes. Unlabeled relevant chunks give wrong gradients, so a cross-encoder filters them.
5. **Batch size:** A larger batch holds more difficult negatives. Gathering vectors across GPUs and gradient caching both enlarge it.
6. **Weak model or weak index:** Compare with exact search over the same vectors.
7. **Why keep keywords:** Exact names and new terms need them. RRF merges the lists by rank, and the cheap ranker then learns the weights.
8. **Why not cross-encode everything:** One query over 1 billion chunks at 4,000 pairs a second would take 250,000 s on one GPU, or about 2.9 days.
9. **Clicks:** Estimate how often each position is seen from small random swaps, weight clicks by the inverse, and check the result against expert grades.
10. **Wrong answer:** Place the correct chunks in the prompt. The change in the answer shows which half failed.
11. **Encoder replacement:** Build a second index, write to both, shift traffic slowly and keep the old pair for rollback.
12. **Long context:** It can replace retrieval for a small, stable corpus. It does not replace search over a large or access-controlled one.

**What a strong answer shows at each level:**

- **Entry level:** The candidate draws the path from query to answer. They explain embeddings, contrastive pairs, top-k search and one retrieval metric.
- **Mid level:** The candidate writes the InfoNCE loss, uses hard negatives, adds keyword search and a cross-encoder, and gives a latency budget.
- **Senior level:** The candidate raises false negatives, sampling bias and position bias without a prompt. They separate encoder recall from index recall and size each stage.
- **Staff level:** The candidate decides what to build first and which measured gain would justify each later model. They plan model replacement, labeling cost and feedback loops, and they name what the first release leaves out.

**Common mistakes:** Candidates often spend the round on the prompt and the vector database product, although this interviewer asks about training and ranking. Others treat every unlabeled chunk as irrelevant, or report ranking metrics without checking retrieval recall.
