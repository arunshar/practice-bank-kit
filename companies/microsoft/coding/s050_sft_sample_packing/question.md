# s050: Pack prompt and answer pairs into fixed-length training sequences

**Kind:** coding | **Topic:** ML coding from scratch | **Roles:** MLE | **Level:** untagged | **Round:** coding, 60 min | **Reported month:** untagged | **Difficulty:** hard | **Mentions:** 1

**Source:** a reported Microsoft interview (month untagged). Only a one-sentence summary and its tags (PyTorch, data engineering, batching) were available. The source asks for three things, which are greedy packing, a loss mask on the answer tokens only, and balanced use of the sequences. This file supplies the interface, the exact rules, the examples, the variants and the follow-ups.

## Problem

Supervised fine-tuning (SFT) trains a language model on pairs of a prompt and an answer. The pairs have different lengths, but a training batch is a rectangle in which every row holds `seq_len` tokens. One pair per row wastes most of the rectangle on padding, so several pairs should share a row.

Write `pack_pairs(pairs, seq_len, pad_id=0)`. Each pair is `(prompt, answer)`, and both parts are lists of token ids. The length of a pair is the length of its prompt plus the length of its answer.

**Placement rules:**

1. A pair is never split. A pair longer than `seq_len` is left out, and its index is reported in `dropped`.
2. Pairs are placed from longest to shortest. Pairs of equal length keep their input order.
3. In the first plan, each pair goes to the lowest-numbered row that still has room for it. A new row is opened only when no open row has room. Let $K$ be the number of rows that this plan uses.
4. In the second plan, the same pairs are dealt again in the same order over exactly $K$ rows. Each pair goes to the row with the fewest tokens so far, and the lowest-numbered row wins a tie. The plan fails if a pair does not fit in that row.
5. The gap of a plan is the token count of its fullest row minus the token count of its emptiest row, without padding. Use the second plan if it succeeds and its gap is strictly smaller. Otherwise use the first plan.

**Output:** Return a `PackedBatch` with `rows`, `dropped` (ascending indices) and `leftover` (used only by Variant 1, and empty here). Each `PackedRow` has these fields:

| Field | Content |
|---|---|
| `input_ids` | The pairs in placement order, each one as prompt then answer, followed by `pad_id` up to `seq_len` |
| `loss_mask` | 1 at each answer token, and 0 at each prompt or padding token |
| `position_ids` | 0, 1, 2 and so on, restarting at the first token of each pair, with 0 at padding |
| `segment_ids` | 1 for the first pair in the row, 2 for the second and so on, with 0 at padding |
| `pair_indices` | The input indices of the pairs in the row, in placement order |
| `fill` | The number of tokens in the row that are not padding |

## Examples

The source shows no example. All examples in this file were written for this bank.

**Example 1:** `seq_len = 8`, `pad_id = 0`, and the pairs have lengths 5, 3, 4 and 2.

```text
pairs = [([11, 12, 13], [14, 15]),
         ([21],         [22, 23]),
         ([31, 32],     [33, 34]),
         ([41],         [42])]
```

The first plan fills two rows with 8 and 6 tokens. The second plan fills them with 7 and 7, so it wins.

| Row | Field | Value |
|---|---|---|
| 0 | `pair_indices` | 0, 3 |
| 0 | `input_ids` | 11 12 13 14 15 41 42 0 |
| 0 | `loss_mask` | 0 0 0 1 1 0 1 0 |
| 0 | `position_ids` | 0 1 2 3 4 0 1 0 |
| 0 | `segment_ids` | 1 1 1 1 1 2 2 0 |
| 1 | `pair_indices` | 2, 1 |
| 1 | `input_ids` | 31 32 33 34 21 22 23 0 |
| 1 | `loss_mask` | 0 0 1 1 0 1 1 0 |
| 1 | `position_ids` | 0 1 2 3 0 1 2 0 |
| 1 | `segment_ids` | 1 1 1 1 2 2 2 0 |

**Example 2:** The lengths are 5, 5, 4, 3 and 3 with `seq_len = 10`. The first plan gives rows `[0, 1]` and `[2, 3, 4]`, which are both full. The second plan reaches 9 and 8 tokens and has no room for the last pair, so it fails. The first plan is the answer.

**Example 3:** The lengths are 3, 3, 2, 2 and 2 with `seq_len = 7`. The first plan gives 6 and 6 tokens. The second plan gives 7 and 5, so the first plan stays.

**Example 4:** The lengths are 9, 8 and 1 with `seq_len = 8`. Pair 0 is dropped. The rows are `[1]` and `[2]`.

## Constraints

- The source gives no limits. The tests go up to 30,000 pairs with `seq_len = 512`, and the whole call must finish within 6 seconds.
- `seq_len` is a positive integer. Token ids and `pad_id` are integers of 0 or more.

## Variants

The source shows no variants. These four are choices of this bank, because each one is a natural next request.

1. **Fixed number of rows:** `pack_into_rows(pairs, seq_len, num_rows, pad_id=0)` must return exactly `num_rows` rows. Pairs are placed from longest to shortest into the row with the fewest tokens, and the lowest-numbered row wins a tie. A pair that does not fit there goes to `leftover` (ascending indices), and later pairs are still tried. A row may stay empty.
2. **Trim instead of drop:** `trim_prompt(prompt, answer, seq_len)` returns a pair that fits. It keeps the whole answer and removes tokens from the start of the prompt. It returns `None` when the answer would not fit, or when a prompt that had tokens would lose all of them.
3. **Targets and attention:** `next_token_targets(row, ignore_id=-100)` returns one target per position for a model that does not shift labels itself. The target at position $t$ is the token at $t+1$ if that token is an answer token of the same pair, and `ignore_id` otherwise. `attention_allowed(segment_ids)` returns a square table of booleans. Entry `[i][j]` says whether position $i$ may look at position $j$. A token sees itself and earlier tokens of its own pair, and a padding position sees only itself.
4. **Stream of pairs:** `StreamPacker(seq_len, max_open, pad_id=0)` packs a stream that does not fit in memory.
   - `add(prompt, answer)` returns the list of rows that this call finished. The pair goes to the fullest open row that has room, and the row opened first wins a tie. If no row has room and `max_open` rows are open, the fullest open row is finished first, with the same tie rule. A new row is then opened.
   - A row that becomes exactly full is finished at once.
   - `flush()` finishes all open rows and returns them in the order in which they were opened.
   - Pairs are numbered from 0 in the order of the `add` calls. A call that raises `ValueError` uses no number and changes nothing. Pairs that are too long appear in the list `dropped`.

## Follow-ups

The source shows no follow-ups. These are likely ones.

1. How do you stop a pair from attending to another pair in its row, and what does it cost?
2. How should the loss be averaged when rows hold different numbers of answer tokens, and when training runs on several GPUs?
3. Does sorting by length harm training, and how do you keep the data shuffled?
4. How would you balance the work across GPUs?
5. How good is the greedy row count compared with the best possible one?
6. How would you test this code before a long training run?

## Assumptions

1. **Special tokens:** The caller has already added any chat template and end-of-text tokens. The end token belongs to the answer, so it is trained. The packer inserts no separator.
2. **Too long:** The source gives no rule, so the base problem drops the pair and reports its index. A pair of exactly `seq_len` tokens fits.
3. **Balance:** The source gives no measure, so the gap between the fullest and the emptiest row is used. Balance never adds a row.
4. **Ties:** Equal lengths keep input order. Equal rows go to the lowest number. Equal gaps keep the first plan.
5. **Empty parts:** An empty prompt is allowed. An empty answer raises `ValueError`, because it would add no loss.
6. **Empty input:** No pairs, or only dropped pairs, gives an empty `rows` list.
7. **Mask alignment:** `loss_mask[t]` describes the token at position $t$. Variant 3 converts it to the shifted form.
8. **Padding id:** `pad_id` may equal a real token id. The mask and the segment ids tell padding apart, never the token value.
9. **Bad input:** `ValueError` is raised for a `seq_len`, `num_rows` or `max_open` that is not a positive integer, and for a token id, segment id or `pad_id` that is negative or not an integer. Booleans do not count as integers.
10. **Output type:** The function returns plain lists. The solution shows the step to PyTorch tensors.
