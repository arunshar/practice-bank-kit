# a108: Batch documents on GPUs to minimize padding

**Kind:** coding | **Topic:** dynamic programming on sequences, knapsack and intervals | **Roles:** RS, MLE | **Level:** Applied Scientist | **Round:** phone screen, 30 minutes | **Reported:** month not tagged | **Mentions:** 1 | **Difficulty:** hard

**Source:** a reported Amazon interview (month not tagged). Only a two-sentence summary was available. It gives the task and the padding rule, and it says that interviewers describe a low pass rate. The examples, constraints, variants, follow-ups and exact interface below were written for this bank.

## Problem

You have `K` documents, and document `i` holds `lengths[i]` tokens. You must split them into `G` batches, and each batch runs on one GPU.

A GPU needs a rectangular input. Every document in a batch is therefore padded up to the length of the longest document in that batch. A document of length 3 in a batch whose longest document has length 7 adds 4 padding tokens.

Choose the batches so that the total number of padding tokens over all batches is as small as possible. Return that number. Then return the batches themselves, as lists of document indices.

## Examples

All of these examples were written for this bank. The source shows none.

| `lengths` | `G` | Minimum padding | One best split, shown by length |
|---|---|---|---|
| `[1, 2, 10, 11]` | 2 | 2 | `{1, 2}`, `{10, 11}` |
| `[5, 1, 9, 5, 2]` | 2 | 7 | `{1, 2, 5, 5}`, `{9}` |
| `[5, 1, 9, 5, 2]` | 3 | 1 | `{1, 2}`, `{5, 5}`, `{9}` |
| `[1, 1, 1, 10]` | 2 | 0 | `{1, 1, 1}`, `{10}` |
| `[1, 1, 1, 1, 1, 3, 6]` | 2 | 3 | `{1, 1, 1, 1, 1}`, `{3, 6}` |
| `[4, 7]` | 5 | 0 | `{4}`, `{7}` |

In the second row, the batch `{1, 2, 5, 5}` pads to 5 and adds 4 + 3 = 7 tokens. The batch `{9}` adds none.

## Constraints

The source gives no limits. This bank uses the following ones.

- `0 <= K <= 5000`
- `1 <= G <= 100`
- `0 <= lengths[i] <= 10^6`

## Variants

These variants were written for this bank.

1. **Batch limits:** A batch may hold at most `max_batch_size` documents, and its padded size (document count times longest length) may be at most `max_batch_tokens`. Either limit may be absent. Return the minimum padding, or `None` when no split obeys the limits.
   - `[1, 1, 1, 10]`, `G = 2`, at most 2 documents per batch: the answer is 9.
   - `[4, 4, 4, 5]`, `G = 2`, at most 10 padded tokens per batch: the answer is 1.
   - `[1, 2, 3]`, `G = 1`, at most 2 documents per batch: the answer is `None`.
2. **Fixed order:** The documents must stay in their input order, so each batch is a run of neighbors. For `[1, 10, 1, 10]` and `G = 2` the answer is 9. The free-order answer is 0.
3. **Padding budget:** You are given the largest total padding that you accept. Return the smallest number of batches that meets it. For `[1, 2, 10, 11]` a budget of 2 needs 2 batches, a budget of 1 needs 3, and a budget of 0 needs 4.

## Follow-ups

These follow-ups were written for this bank.

1. Prove that your way of forming the batches cannot miss a better split.
2. Can you make it faster when `K` is large?
3. What changes when `G` is also large?
4. The batches run in parallel, and the step ends when the slowest GPU ends. What would you minimize then?
5. The hardware wants padded lengths that are multiples of 8. What changes?
6. Documents arrive as a stream during training. How would you batch them?
7. Does batching by length harm training, and what else could remove the padding?

## Assumptions

- Documents may be reordered and grouped freely in the base problem. A document is never cut or truncated.
- `G` is an upper limit on the number of batches. An unused GPU costs nothing. When `G <= K`, a rule of exactly `G` nonempty batches gives the same minimum, because removing a document from a batch never adds padding.
- The returned plan holds no empty batch. It uses the smallest number of batches that reaches the minimum.
- Several splits can tie. Any split with the minimum padding and that number of batches is accepted, in any order.
- The plan uses positions in the input list, so two documents of equal length stay distinct.
- A document of length 0 is allowed, and it is padded like any other document. A negative, boolean or non-integer length raises `ValueError`.
- `G` must be an integer of at least 1, even when there are no documents. Any other value raises `ValueError`.
- With no documents, the minimum padding is 0, the plan is an empty list, and the padding-budget variant returns 0 batches.
- A limit is inclusive, so a batch that exactly reaches `max_batch_size` or `max_batch_tokens` is legal. The size limit must be at least 1, and the token limit must be at least 0.
- The padding budget is inclusive and must be an integer of at least 0.
