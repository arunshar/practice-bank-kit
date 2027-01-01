# s050: solution

The source shows only a one-sentence summary. The rules answered here are the ones that question.md fixes under Problem and Assumptions.

**Clarifying questions:**

- May a pair be split across rows? I assume that it may not.
- What happens to a pair that is longer than `seq_len`? I drop it and report it, and I offer to trim the prompt.
- Is the number of rows free, or is the batch size fixed? The base problem leaves it free, and Variant 1 fixes it.
- What does "balanced" mean? I use the gap between the fullest and the emptiest row, and I do not add rows to improve it.
- Does the model shift labels itself? This decides whether the mask describes the token at $t$ or the token at $t+1$.
- Are the end-of-text tokens already in the answer? I assume that they are.

**Brute force:** Sort the pairs by length. For each pair, scan all open rows for the lowest one with room, and later scan all rows for the emptiest one. With $n$ pairs and $K$ rows this costs $O(nK)$ time for placement, which is $O(n^2)$ when most rows hold one pair. The test file uses this version as its reference.

**Optimal approach:** Both plans repeat one question many times, so each plan gets a structure that answers its question quickly.

- **First plan:** The question is "which is the lowest row with at least $\ell$ free tokens?" I keep a binary tree over the rows, and each node stores the largest free room below it. From the root I go left when the left half has enough room, and right otherwise. The search and the update each take $O(\log n)$ time. I start with $n$ empty rows, so opening a row needs no special case.
- **Second plan:** The question is "which is the emptiest row?" A heap of `(fill, row)` answers it, and the row number breaks ties. All rows have the same capacity, so the emptiest row also has the most room. If a pair does not fit there, it fits in no row.
- **Choice:** The second plan replaces the first only when it places every pair and has a strictly smaller gap. The result therefore never uses more rows than the first plan and never has a larger gap.
- **Writing the rows:** One pass over each row writes the tokens, the mask, the positions and the segment ids together. Every list grows by the same length at each step, so the fields stay aligned.

The key insight is that packing and balancing pull in different directions. The first plan fixes how many rows are needed. The second plan spreads the same pairs over that many rows.

**Why it is optimal:** Let $T$ be the total number of tokens, $S$ be `seq_len` and $n$ be the number of pairs.

- **Time bound:** Any correct program must read the $T$ tokens and write $K \cdot S$ cells per output field. This solution takes $O(T + n \log n + KS)$ time. Each pair has at least one token, so $n \le T$, and the running time is within a logarithmic factor of that lower bound.
- **Row count:** The row count is not guaranteed to be the minimum. Finding the minimum is the bin packing problem, which is NP-hard. No packing can use fewer than $\lceil T/S \rceil$ rows. A known theorem says that the longest-first, lowest-row rule uses at most $\frac{11}{9}\,\mathrm{OPT} + \frac{6}{9}$ rows. I cite that theorem and do not prove it here, and the tests check it on small random inputs.
- **A bound that is easy to prove:** At most one row of the first plan is half full or less. Suppose two rows ended with at most $S/2$ tokens. The first pair of the later row had at most $S/2$ tokens, and the earlier row had at least $S/2$ free at that time. The pair would have gone to the earlier row, which is a contradiction.
- **Gap of the second plan:** Take the last pair placed in the row that ends fullest. That row was the emptiest one just before, and fills never shrink. The gap is therefore at most the length of that pair.

**Complexity:** Planning takes $O(n \log n)$ time and $O(n)$ space. Validation and output take $O(T + KS)$ time and space. For $T > 0$, the half-full argument gives $KS < 2T + S$, so the output is never much larger than the input.

**Variants:**

1. **Fixed number of rows:** `pack_into_rows` runs the second plan with the given row count. A pair that does not fit goes to `leftover`, and shorter pairs are still tried. The caller can carry the leftovers into the next batch. Planning takes $O(n \log n + R)$ time for $R$ rows. Validation and output take $O(T + RS)$ time, because every row is padded to $S$ cells even when it is empty.
2. **Trim instead of drop:** `trim_prompt` keeps the end of the prompt, because the text nearest to the answer usually matters most. That is a modeling choice, and a chat template with a system message at the start would need another rule. The time is linear in the pair length.
3. **Targets and attention:** `next_token_targets` moves the mask one step to the left. The last prompt token predicts the first answer token, so it has a target. The last token of a pair has none, because the next token belongs to another pair. The segment check matters when a pair has an empty prompt. `attention_allowed` costs $O(S^2)$ per row. A padding position sees itself, because a row of the table with no allowed entry turns a softmax into NaN values.
4. **Stream of pairs:** `StreamPacker` keeps at most $M$ = `max_open` rows in memory and scans them in $O(M)$ time per pair. It picks the fullest row that has room, so nearly full rows finish early. A larger $M$ wastes less padding and uses more memory. Use a balanced tree keyed by fill if $M$ is large.

The step to PyTorch is short. I did not run this snippet, because PyTorch is not installed here.

```python
import torch

batch = pack_pairs(pairs, seq_len, pad_id)
input_ids = torch.tensor([r.input_ids for r in batch.rows])
position_ids = torch.tensor([r.position_ids for r in batch.rows])
segment_ids = torch.tensor([r.segment_ids for r in batch.rows])
targets = torch.tensor([next_token_targets(r) for r in batch.rows])

# Shape (rows, 1, S, S). True means that attention is allowed.
same = segment_ids[:, None, :, None] == segment_ids[:, None, None, :]
real = (segment_ids != 0)[:, None, :, None]
size = input_ids.shape[1]
causal = torch.ones(size, size, dtype=torch.bool).tril()
allowed = (same & real & causal) | torch.eye(size, dtype=torch.bool)

logits = model(input_ids, position_ids, allowed)  # A model of your own.
total = torch.nn.functional.cross_entropy(
    logits.flatten(0, 1), targets.flatten(), ignore_index=-100, reduction="sum")
loss = total / (targets != -100).sum().clamp(min=1)
```

If the model shifts labels itself, pass `input_ids` with -100 wherever `loss_mask` is 0. Also put -100 on the first token of any pair with an empty prompt, or the previous pair in the row would be trained to predict it. Shifting twice trains the model to skip a token, and nothing crashes.

**Follow-ups:**

1. **Leakage between pairs:** Use a mask that is causal inside each segment and closed between segments, and restart the position ids at each pair. A dense mask needs $S^2$ entries per row. Attention kernels that accept segment lengths avoid the dense mask, and their work grows with $\sum_i \ell_i^2$ instead of $S^2$. Without the mask, a later answer can read an earlier pair, so the model trains on context that it will not see in use.
2. **Averaging the loss:** Sum the loss over all answer tokens and divide by their count. A mean of row means gives more weight to tokens in rows with few answer tokens. On several GPUs, add up the answer-token counts from all workers first. Data-parallel training usually averages gradients, so each worker should use its local sum times the number of workers, divided by the global count. This choice weights long answers more. Weight each pair by one over its answer length if pairs should count equally.
3. **Sorting and shuffling:** Sorting the whole data set would put long pairs together in training order. Shuffle the data first, cut it into chunks of a few thousand pairs, pack each chunk, and then shuffle the finished rows. The sort then changes only which pairs share a row. Change the seed at each epoch.
4. **Balance across GPUs:** Every row has the same shape, so give each worker the same number of rows. Drop or carry over the last incomplete group, because a worker with fewer steps can make the others wait forever. Dense attention costs the same for each row. With segment-aware kernels, balance $\sum_i \ell_i^2$ too. Answer tokens may still differ between workers, and the global count in answer 2 corrects for that.
5. **Quality of the row count:** Compare $K$ with $\lceil T/S \rceil$, which costs nothing to compute. If they are equal, the packing is optimal. If many pairs are longer than half a row, then no two of them can share a row, and the bound is loose. Report the padding share $1 - T/(KS)$ as a metric.
6. **Tests before a long run:**
   - Check that each kept pair appears exactly once and that the mask sum equals the number of answer tokens.
   - Decode the tokens under the mask and read a few of them.
   - Run a small model on a packed row and on its separate pairs. The logits must agree within floating-point error when dropout is off.
   - Change a token in pair 1 and check that the logits of pair 2 do not move.
   - Overfit one batch.

**Pitfalls:**

- The mask must not be found by comparing tokens with `pad_id`. Many tokenizers reuse the end token as padding, and that comparison would hide the real end token from the loss.
- `prompt[-room:]` returns the whole prompt when `room` is 0. The `None` rule already covers that case here, and the code computes the start index so that it stays safe if the rule changes.
- The even second plan can fail even though the first plan fits, as Example 2 shows. It can also be less even, as Example 3 shows.
- The shift must be applied exactly once, in the data code or in the model.
- A pair with an empty answer adds no loss and wastes room, so the code rejects it.
- Dropped pairs need a counter in the logs. A silent drop removes the longest examples and changes the data.

**How to say it in the interview:**

1. "I will confirm the rules first. Pairs are not split, the loss covers answer tokens only, and balance means a small gap between the fullest and the emptiest row."
2. "Minimum-row packing is bin packing, which is NP-hard, so I use a greedy rule. I place the longest pairs first, each into the lowest row with room. That fixes the row count."
3. "Then I deal the same pairs again over that many rows, always into the emptiest one. I keep the result only if everything fits and the gap is smaller."
4. "A plain scan is quadratic. A tree of free room and a heap of fills bring placement down to $O(n \log n)$."
5. "I write tokens, mask, positions and segment ids in one pass, so they stay aligned. I walk through a small example and point at the last prompt token, which predicts the first answer token."
6. "Before training I would check that a packed row gives the same logits as its separate pairs. I would also divide the loss by the global count of answer tokens."
