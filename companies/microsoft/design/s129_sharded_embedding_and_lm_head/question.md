# s129: Shard an embedding matrix and an LM head across GPUs

**Kind:** ml-system-design | **Topic:** ML system design | **Roles:** Infrastructure Engineer (Microsoft AI) | **Level:** untagged | **Round:** onsite system design | **Difficulty:** untagged | **Reported frequency:** single report. The trend guide counts 1 report from May to November 2026 | **Reported month:** Sep 2026 | **Mentions:** 1

**Source:** a reported Microsoft interview (Sep 2026).

**Round format:** The interviewer keeps pressing on two points. The first is why you chose a split, and the second is the exact place where GPUs communicate. Name the tensor layout before and after every step.

## Problem

A large language model has an input embedding matrix of shape `[V, H]`. V is the vocabulary size, and H is the hidden size. The vocabulary is so large that one GPU cannot hold the matrix, so you must spread it over several GPU ranks. The model also has an output layer, the LM head, of shape `[H, V]`. Design the sharding for both.

1. **Lookup:** Any rank may own the row for a given input token. Explain how a request reaches the owner, and how the vectors reach the next computation.
2. **Embedding split:** Compare two ways to cut the matrix. A vocabulary split gives each rank whole rows for some tokens. A hidden split gives each rank a slice of every row. Cover the memory per GPU, the communication, and the layout that the next layers need.
3. **Keeping slices:** Say when hidden slices may stay on their ranks, and when they must be gathered.
4. **Load balance:** Some tokens appear far more often than others. Explain what this does to the shards and how you respond.
5. **LM head split:** The head turns hidden states into one logit per vocabulary entry. Compare the same two splits, and name the collective that completes each one.
6. **Selection:** Explain top-k and sampling when the logits are spread over ranks. Show how local candidates become one global answer without gathering every logit.

## Examples

The source gives no example. The small trace below was constructed for this bank. It uses V = 8, H = 4, P = 2 ranks, and input ids `[5, 1, 5]`.

| Layout | Rank 0 holds | Rank 1 holds | Local result for the 3 ids | Step that completes it |
|---|---|---|---|---|
| Embedding, vocabulary split | rows 0 to 3, all 4 columns | rows 4 to 7, all 4 columns | rank 0 finds id 1, and rank 1 finds id 5 twice | route the rows back, or sum the masked outputs, to get `[3, 4]` |
| Embedding, hidden split | all 8 rows, columns 0 and 1 | all 8 rows, columns 2 and 3 | each rank has `[3, 2]` | all-gather on the hidden axis gives `[3, 4]` |
| Head, vocabulary split | logits for ids 0 to 3 | logits for ids 4 to 7 | each rank has final logits `[3, 4]` | nothing is needed before local top-k |
| Head, hidden split | half of every dot product | the other half | each rank has partial logits `[3, 8]` | a sum over ranks is needed before top-k |

**Top-2 merge as data:** Rank 0 has logits `{0: 1.0, 1: 4.0, 2: 0.5, 3: 2.0}`, and rank 1 has `{4: 4.0, 5: 3.0, 6: -1.0, 7: 0.0}`. The local top-2 lists are `[(1, 4.0), (3, 2.0)]` and `[(4, 4.0), (5, 3.0)]`. The global top-2 is `[(1, 4.0), (4, 4.0)]`. The tie is ordered by the lower id.

## Constraints

- The report gives no values for V, H, the number of ranks P, or the GPU memory.
- The embedding matrix does not fit on one GPU.
- With T token positions, P ranks and b bytes per weight, an even split stores `V*H/P` weights, or `b*V*H/P` bytes, on each rank.
- That figure covers weights only. Activations, communication buffers and training state need their own budgets.
- Sizes that do not divide evenly need uneven shards or padding.

## Variants

The source shows no variants. These practice variants were added for this bank.

1. **Tied weights:** The head reuses the embedding matrix.
2. **Training:** The same layers must support a loss and a backward pass.
3. **Ordinary vocabulary:** V is 256,000, so the matrix would fit on one GPU.
4. **Different inputs per rank:** Each rank holds its own token positions.

## Follow-ups

The first two follow-ups are the reported ones. The others were added for this bank, and answer.md answers all of them.

1. Why did you choose this split?
2. Where exactly does communication happen, and what is the layout on each side of it?
3. How do you sample from the full distribution, with no top-k limit?
4. How does top-p work when no rank sees the whole distribution?
5. What changes when the weights are tied?
6. What changes for training?
7. How do you handle the hot tokens in a routed lookup?
8. What happens when one rank dies or runs slowly?
9. What if the group grows from 8 GPUs to 64 GPUs on several nodes?
10. How do you prove that the sharded version is correct?

## Assumptions

Every number here is my own choice, because the report gives none.

- **Workload:** The design is for serving first. Training is a follow-up.
- **Size:** V = 8,000,000, H = 8,192, and weights use 2 bytes. This vocabulary is unusually large, and I chose it so that the matrix does not fit.
- **Hardware:** One node has P = 8 GPUs with 80 GB each. I assume 200 GB/s of usable bandwidth in each direction per GPU, 500 TFLOP/s of usable matrix throughput, and 2.5 TB/s of memory bandwidth.
- **Model body:** It has 30 billion parameters and uses tensor parallelism over the same 8 GPUs. Each layer takes full hidden states `[T, H]` on every rank.
- **Inputs:** Every rank in the group receives the same token ids. The routed case is handled as a variant.
- **Weights:** The embedding and the head are separate matrices.
- **Batch:** A prefill step holds 8,192 tokens. A decode step holds 256 sequences with one new token each.
- **Tie rule:** The higher logit wins, and the lower token id breaks a tie.
- **Selection:** Exact results are required, so approximate search is only an option to mention.
