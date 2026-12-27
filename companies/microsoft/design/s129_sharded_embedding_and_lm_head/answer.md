# s129 answer: Shard an embedding matrix and an LM head across GPUs

**Short version:** I split the embedding by hidden dimension and the LM head by vocabulary. The embedding split gives every rank equal work for any token mix, and one all-gather completes it. The head split gives each rank final logits for its own tokens, so ranks exchange only a few candidates. If the two matrices are tied, I split both by vocabulary, because one shard then serves both jobs.

**A 60-second version to say aloud:**

> "The next layer wants full hidden vectors on every rank. If I cut the embedding by columns, each rank looks up its slice of every token, and an all-gather joins the slices. Hot tokens cost every rank the same. At the output I cut by vocabulary. Each rank multiplies the full hidden state by its own columns, so its logits are already final. It sends its best k with global ids, and every rank merges them and picks the same token. Cutting the head by columns would mean summing eight million partial logits per position, and that is about 10,000 times more traffic here."

## **Clarify:**

| Question to ask | Why it matters | My assumption |
|---|---|---|
| Is this for serving or training? | Training adds gradients and optimizer state. | Serving first |
| What are V, H, P and the memory per GPU? | They decide whether the matrix fits. | 8,000,000, 8,192, 8 and 80 GB |
| Does every rank see the same token ids? | It decides between a collective and routing. | Yes |
| What layout does the first layer take? | It decides whether slices must be gathered. | Full `[T, H]` on every rank |
| Are the embedding and head tied? | A tied shard must serve both jobs. | No |
| Which selection modes are needed? | Full sampling needs more than the top k. | Greedy, top-k, top-p and full sampling |

**Terms:** A rank is one GPU process. An all-gather gives every rank the joined slices. An all-reduce gives every rank the sum. A reduce-scatter computes the same sum but leaves each rank with one slice of it.

**Framing as an ML system:** The model predicts the next token, so the label is the next token id and the input feature is the current token id. Sharding must not change the model. The baseline is the same computation on one device with a small matrix, and success means matching outputs at lower memory and acceptable latency.

## **Scale:**

All inputs are assumptions from question.md. Times are data size over bandwidth, and they leave out start-up latency.

**Weights:**

- One matrix takes 8,000,000 x 8,192 x 2 bytes = 131 GB, so it does not fit in 80 GB.
- One shard takes 131 / 8 = 16.4 GB under either split.
- Both matrices take 32.8 GB per rank, and the body takes 30 billion x 2 / 8 = 7.5 GB.
- The total is 40.3 GB per rank. That leaves about 40 GB for the KV cache, logits and buffers.

**Embedding traffic received per rank, with ring collectives:**

| Step | Full output `T x H x 2` | Hidden split, all-gather (7/8 of it) | Vocabulary split, all-reduce (14/8 of it) |
|---|---|---|---|
| Prefill, T = 8,192 | 134 MB | 117 MB, 0.59 ms | 235 MB, 1.17 ms |
| Decode, T = 256 | 4.2 MB | 3.7 MB, 18 us | 7.3 MB, 37 us |

**Head cost for one decode step, T = 256:**

- **Compute per rank:** 2 x 256 x 8,192 x 1,000,000 = 4.2 trillion operations, or about 8.4 ms. Both splits cost the same here.
- **Memory floor:** Reading the 16.4 GB shard once takes about 6.6 ms, so a smaller batch does not make this step much faster.
- **Logits:** The full table is 256 x 8,000,000 x 4 bytes = 8.2 GB. One vocabulary slice is 1.02 GB.

| Head plan | Logit buffer per rank | Traffic received per rank | Time |
|---|---|---|---|
| Vocabulary split, merge top 50 | 1.02 GB | 7 x 256 x 50 x 8 bytes = 717 KB | about 4 us |
| Vocabulary split, gather all logits | 8.2 GB | 7.2 GB | 36 ms |
| Hidden split, reduce-scatter | 8.2 GB | 7.2 GB | 36 ms |
| Hidden split, all-reduce | 8.2 GB | 14.3 GB | 72 ms |

The result is clear. The embedding choice moves less than a millisecond, and the head choice moves tens of milliseconds on every generated token.

## **API:**

```
embed(token_ids [T]) -> hidden [T, H], the same on every rank
head(hidden [T, H]) -> local_logits [T, V/P], final values for owned ids
select(local_logits, params, seed, step) -> token_ids [T], the same on every rank

params = {temperature, top_k, top_p, banned_ids, penalties}
```

Each call is collective, so every rank must call it in the same order. The body never sees which split sits behind `embed`.

## **Data model:**

- **Shard manifest:** It stores V, H, P, the split axis, the padded size, the data type, a checksum per shard and the model version.
- **Ownership:** With padded size `V' = P * ceil(V / P)`, the owner of id i is `i // (V'/P)` and the local index is `i % (V'/P)`. The arithmetic needs no lookup table.
- **Padding:** Padded ids do not exist. Their logits are set to minus infinity before any selection.
- **Request state:** It holds the seed, the step number, the sampling parameters and the counts for repetition penalties. Every rank holds an identical copy.
- **Token traffic counters:** They count ids per shard over time, and they matter only for a routed lookup.

## **Architecture:**

```
 token ids [T], broadcast to all ranks
      |
 rank r: lookup in E[:, slice r]         -> [T, H/P]      no communication
      |
 ALL-GATHER on the hidden axis           -> [T, H]        communication 1
      |
 transformer body, tensor parallel       -> [T, H]        its own collectives
      |
 keep the last position of each sequence -> [B, H]
      |
 rank r: hidden x W[:, vocab slice r]    -> [B, V/P]      no communication
      |
 mask, penalties, temperature, local top-k                no communication
      |
 ALL-GATHER of (logit, global id)        -> [B, P*k]      communication 2
      |
 same merge and same seed on every rank  -> token ids [B] -> next step
```

The prefill step needs logits only at the last position of each prompt. Computing them at all 8,192 positions would need 32.8 GB of logits per rank, so I slice the hidden states first.

## **Deep dives:**

### 1. The embedding under a vocabulary split

There are two ways to run it, and the input layout decides between them.

**Masked sum:** This works when every rank has the same ids. Each rank fills in the rows that it owns and writes zeros elsewhere. An all-reduce then leaves `[T, H]` on every rank. A reduce-scatter over positions would leave `[T/P, H]` instead, which suits a layout split by sequence position.

**Routed lookup:** This works when each rank has its own positions.

1. Remove duplicate ids, and keep the inverse map from positions to unique ids.
2. Group the unique ids by owner, and exchange the counts.
3. Send the ids with an all-to-all call. Each owner subtracts its range start and reads the rows.
4. A second all-to-all call returns the rows in the order of the request, so positions need not travel.
5. Use the inverse map to restore the order and the repeats.

**Owned rows only:** When every rank has the same ids, the owners can also share just the rows they hold through a variable-size all-gather. The total traffic then drops to 7/8 of the output, which matches the hidden split. The parts are uneven when tokens are skewed, and each rank must put the rows back in order. The hidden split has the same traffic with equal parts, so I still prefer it.

**Cost of routing:** With 1,024 positions per rank and no duplicates, a rank receives about 7/8 x 1,024 x 16 KB = 14.7 MB. That is far less than 235 MB, but each rank ends with only its own positions.

### 2. The embedding under a hidden split

Every rank reads `H/P` = 1,024 numbers for every token. The output `[T, H/P]` may stay split only when the next operation uses the same cut. An elementwise operation such as dropout or adding a sliced position embedding qualifies. A linear layer whose weights are cut along its input also qualifies, because each rank multiplies its slice and the partial results are summed later.

A usual attention block needs the full vector. Its query, key and value projections are cut along the output, so each rank needs all of H as input. Layer normalization also needs statistics over all of H. I therefore gather once, right after the lookup.

### 3. Hot tokens

**What skew does:** I modeled token frequency with a Zipf law of exponent 1 over 8 million ids. The most common token gets 6.1% of the traffic. If ids are ordered by frequency and cut into ranges, rank 0 receives 87% of the lookups. The fair share is 12.5%.

**Where it hurts:** It hurts a routed lookup, because one rank reads and sends most of the rows. It does not change the traffic of a masked sum, since that buffer has a fixed size. It has no effect on a hidden split. It has no effect on the head either, because every rank scores its whole slice for every position.

**Responses for a routed lookup, in order:**

1. Remove duplicates within a batch. This is free and exact.
2. Interleave ids over ranks. In the same model the busiest rank falls from 87% to 17%.
3. Copy the hottest rows to every rank. The top 65,536 rows take 1.07 GB per rank and absorb 71% of lookups. The rest is then almost even.
4. Measure traffic per rank, and refresh the hot set when the traffic changes.

Copies are simple in serving because the weights never change. In training every copy must receive the same update, so I would copy fewer rows. Interleaving also changes the ownership function, so the head must return global ids through the same function.

### 4. The LM head under both splits

**Vocabulary split:** Rank r holds `[H, V/P]` and needs the full hidden state. Its product `[T, V/P]` is final. Gathering all logits is a separate choice, and I avoid it.

**Hidden split:** Rank r multiplies `[T, H/P]` by `[H/P, V]`. Every entry of the resulting `[T, V]` is only one part of a dot product. The weights are small, but this buffer has the full vocabulary width. A local top-k on partial logits is wrong, because a token can look weak on each rank and still win after the sum. So the sum must come first.

### 5. Exact top-k

Each rank takes its best k, attaches global ids, and shares them. Every rank merges P*k candidates and takes k again. This is exact. If a token misses its local top k, then k tokens on that shard already beat it, so it cannot be in the global top k.

The proof needs one tie order everywhere: higher logit first, then lower id. Each rank applies bans and penalties before its local top-k. Otherwise banned tokens could fill the candidate list. A shard with fewer than k allowed ids fills its fixed-size message with minus infinity, and the merge drops those entries.

### 6. Exact sampling from the full distribution

Top-k candidates are not enough here, because the tail still has probability. I use two stages.

1. Rank r computes `L_r = logsumexp(z_i / temperature)` over its slice. An all-gather shares these P numbers.
2. Every rank uses the shared seed to pick a shard with probability `softmax(L)_r`.
3. That shard samples a token from its own softmax and broadcasts the id.

The two probabilities multiply to the global softmax probability. An equal form first shares the global maximum logit `m`. Each shard then computes its mass as `sum(exp(z_i - m))`, and subtracting `m` prevents overflow. An empty or fully masked shard has `L_r` equal to minus infinity, so it is never picked. If every shard is masked, the request returns an error before normalization.

**One-round alternative:** Each rank adds independent Gumbel noise to its scaled logits and shares its best value and id. The global maximum is an exact sample. I would key the noise by seed, step and global id, so the result does not depend on P.

**Top-p:** Share the top m candidates and the `L_r` values. The global total turns candidate logits into true probabilities. If the first m merged tokens reach mass p, the cut is exact. If they do not, double m and repeat.

### 7. A runnable check

This compact version checks each layout against the unsharded result. I also ran a longer version with cross-shard ties, repeated ids and shard edges.

```python
import numpy as np

rng = np.random.default_rng(0)
V, H, P, K = 24, 8, 4, 5
E, W = rng.normal(size=(V, H)), rng.normal(size=(H, V))
ids = np.array([5, 23, 5, 0, 6, 11, 12])      # repeats and shard edges
vs, hs = V // P, H // P
want, full = E[ids], E[ids] @ W

# Embedding: masked sum over vocabulary shards, then joined hidden slices.
masked = sum(np.where((ids // vs == r)[:, None], E[r*vs + ids % vs], 0) for r in range(P))
joined = np.concatenate([E[:, r*hs:(r+1)*hs][ids] for r in range(P)], axis=1)
assert np.array_equal(masked, want) and np.array_equal(joined, want)

# Head: vocabulary slices are final, and hidden slices need a sum.
logits = [want @ W[:, r*vs:(r+1)*vs] for r in range(P)]
partial = [want[:, r*hs:(r+1)*hs] @ W[r*hs:(r+1)*hs] for r in range(P)]
assert np.allclose(np.concatenate(logits, axis=1), full)
assert np.allclose(sum(partial), full)

def topk(pairs, k):                            # logit down, then id up
    return sorted(pairs, key=lambda p: (-p[0], p[1]))[:k]

row = [list(zip(logits[r][0], range(r*vs, (r+1)*vs))) for r in range(P)]
merged = topk([c for shard in row for c in topk(shard, K)], K)
assert merged == topk([c for shard in row for c in shard], K)

# Two-stage sampling has the same probabilities as one global softmax.
mass = np.array([np.exp(l[0]).sum() for l in logits])
two = np.concatenate([mass[r] / mass.sum() * np.exp(logits[r][0]) / mass[r] for r in range(P)])
assert np.allclose(two, np.exp(full[0]) / np.exp(full[0]).sum())
print("ok")
```

## **Trade-offs:**

| Choice | Gain | Cost | When I would switch |
|---|---|---|---|
| Embedding by hidden, not vocabulary | Even load, and half the traffic of an all-reduce | Each lookup touches all ranks | Tied weights, or different ids on each rank |
| Head by vocabulary, not hidden | Final logits, small buffers, tiny merge | Needs the full hidden state on each rank | I would keep it in almost every case |
| Same ids on all ranks | No routing code | Every rank stores all positions | Layouts split by sequence position |
| Exact scoring of all V tokens | Correct sampling | About 8.4 ms per decode step | A shortlist model, if quality tests allow it |
| Sharding at all | The matrix fits | Ranks fail together | A factorized embedding, if retraining is allowed |

**Factorized embedding:** `[V, r]` times `[r, H]` with r = 1,024 needs about 16.4 GB in total, so it fits on one GPU. It changes the model and needs new training. I would raise it, because a vocabulary of 8 million is itself a modeling choice.

**Ordinary vocabulary:** With V = 256,000 the matrix takes 4.2 GB and fits. I would still split it when the body is already tensor parallel, because each rank saves about 3.7 GB per matrix for the KV cache.

## **Failure modes and monitoring:**

| Failure | What users see | Response |
|---|---|---|
| A rank dies | The other ranks wait inside a collective | Time out, stop the whole group, send traffic to another replica, and reload |
| A rank is slow | Every step slows down | Alert on time spent waiting per rank, and drain the group |
| Ranks pick different tokens | Later output is corrupted with no error | Compare a hash of the chosen ids every N steps, or let rank 0 broadcast the choice |
| Wrong shard loaded | Output is fluent but wrong | Check checksums and the manifest, then run fixed prompts before taking traffic |
| Padded or invalid id chosen | Lookup reads a bad row | Mask padding, and check that `0 <= id < V` |
| Logits become NaN | The merge order is undefined | Detect it, fail that request, and count it |
| All tokens masked | Normalization divides by zero | Return a clear error before sampling |

**Offline metrics:** I check logit error against the baseline, exact match of greedy tokens, and a goodness-of-fit test for sampling. The baseline must use the same data type. Summing in a different order changes the last bits, so a hidden-split head may flip near ties.

**Online metrics:** I track time to first token, time per output token, time in each collective, bytes per collective, memory per rank, lookups per rank, and hash mismatches.

**Serving and rollout:** One group of 8 GPUs is the unit of scheduling, failure and release. A new version starts as a new group, passes the fixed prompts, and takes a small share of traffic first.

**Feedback loop:** The set of popular tokens changes with users and languages, so the hot-row set is rebuilt from recent counts. This affects speed only, and it never affects results.

**Safety:** Token bans and grammar masks run on each shard before local selection. If a shard cannot load its mask, the request fails. It must not continue without the mask.

## **Follow-ups:**

1. **Why this split?** The embedding needs a full vector at the end, and an all-gather is the cheapest way to build it with even load. The head produces a very wide output, so I cut along that width and avoid moving it.
2. **Where is the communication?** There are two places outside the body. The first turns `[T, H/P]` into `[T, H]` after the lookup. The second shares `[B, k]` candidates after local top-k.
3. **Full sampling:** Pick a shard by its probability mass, and then pick a token inside it. The Gumbel method does the same in one round.
4. **Top-p:** Use the global mass from the shared `L_r` values, and extend the candidate list until it covers p.
5. **Tied weights:** Row i of the embedding is column i of the head, so a vocabulary shard serves both. I accept the all-reduce at the input, about 0.6 ms more per prefill, and save 16.4 GB per rank. In a pipeline-parallel model the first and last stages both need the matrix, so they need copies whose gradients are summed.
6. **Training:** For the loss, ranks share `L_r` to get the global normalizer, and the owner of the target supplies its logit. The gradient `softmax - target` stays local to each slice. The gradient for the hidden state is summed over ranks. Adam with 2-byte weights, 2-byte gradients, a 4-byte master copy and 8 bytes of moments needs 16 bytes per weight. That is 131 GB per rank for one matrix at P = 8, so I would need about 32 ranks, at 33 GB each.
7. **Hot tokens:** Remove duplicates, interleave ids, and copy the hottest rows. The numbers are in deep dive 3.
8. **A dead or slow rank:** The group fails as one unit. I keep spare replicas, because one missing shard makes every answer wrong.
9. **From 8 to 64 GPUs:** Links between nodes are slower, so I keep each sharding group inside one node when it fits. If it cannot fit, I merge top-k inside each node first and then between nodes. The merge stays exact, because top-k of top-k lists is still exact.
10. **Proof of correctness:** I compare every layout with one device on small matrices. The cases include repeated ids, ids at shard edges, ties across shards, padding, and a V that P does not divide. I also check that the two-stage probabilities equal the global softmax.

## **What a strong answer shows at each level:**

The report gives no level, so these are my own expectations.

- **Mid-level:** The candidate computes memory per rank, describes both splits with correct shapes, and names the right collective for each. The top-k merge uses global ids.
- **Senior:** The candidate also picks a different split for each matrix with traffic numbers. They explain why partial logits cannot be ranked, restore order after routing, and handle hot tokens and sampling from the tail.
- **Principal:** The candidate also questions the 8 million vocabulary, sees that the head compute sets the decode time, and covers tied weights, training state and failure of the whole group. They define how to prove parity before release.
