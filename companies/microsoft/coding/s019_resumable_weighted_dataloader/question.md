# s019: Resumable batch dataloader with weighted sources

**Kind:** coding | **Topic:** ML coding from scratch | **Difficulty:** hard (the listing tag is cut off in the source) | **Roles:** MLE | **Level:** not reported | **Round:** 60 minutes, stage not reported | **Reported:** month not given (it did not reappear from May to Oct 2026) | **Mentions:** 2

**Source:** a reported Microsoft interview (month not given). Only a one-sentence listing summary was available. It asks for an iterator over several sources, a checkpoint that can be resumed, batches mixed by source weight, and weights that do not divide the batch size. The names, the exact rules and the examples below are mine.

## Problem

A training job reads examples from several data sources, such as web text, code and books. Each source has a weight that says how large its part of the training mix should be. The job can crash at any time, and it must then go on from its last checkpoint without repeating or skipping an example.

Write these two pieces:

- `mix_counts(weights, batch_size, num_batches)` works on the mix alone, with no data. It returns one row per batch, and each row says how many items every source gives to that batch.
- `WeightedBatchLoader(sources, weights, batch_size)` is an iterator. Each source is a sequence with a length and with indexing. `next(loader)` returns a list of `(source_index, item)` pairs. `state_dict()` returns the current place as a dict that `json.dumps` accepts. `load_state_dict(state)` moves a loader with the same setup to that place.

Five rules define a correct result:

1. **Balance:** Let $w_i$ be the weight of source $i$ and $W$ the sum of the weights. After any $k$ items, source $i$ has given $k w_i / W$ items, rounded down or rounded up. When that share is a whole number, the count equals it exactly. The rule holds inside a batch too.
2. **Order:** The items of one source come out in their own order, and each item comes out once.
3. **A source runs out:** It leaves the mix right after its last item. The other sources go on with their own weights, and the balance rule starts again from zero for them.
4. **The end:** Only the last batch may be short. After it, `next` raises `StopIteration`.
5. **Resume:** A loader that loads a saved state returns exactly the batches that the first loader would have returned next.

## Examples

The source shows no examples. All of these are mine.

**Counts per batch:**

| Weights | Batch size | Batches | A correct result | Reason |
| --- | --- | --- | --- | --- |
| 3, 1 | 4 | 3 | `[3, 1]`, `[3, 1]`, `[3, 1]` | the weights divide the batch evenly |
| 2, 1 | 4 | 3 | `[3, 1]`, `[3, 1]`, `[2, 2]` | after 12 items the totals must be 8 and 4 |
| 9, 1 | 4 | 5 | `[4, 0]`, `[4, 0]`, `[3, 1]`, `[4, 0]`, `[3, 1]` | after 20 items the totals must be 18 and 2 |

The last two rows have other correct answers, and the tests accept every table that keeps the balance rule.

**Batches:** The sources are `["a", "b", "c", "d", "e"]` and `["x"]`, the weights are 1 and 1, and the batch size is 2.

| Batch | Result |
| --- | --- |
| 1 | `[(0, "a"), (1, "x")]` |
| 2 | `[(0, "b"), (0, "c")]` |
| 3 | `[(0, "d"), (0, "e")]` |

Source 1 leaves after `"x"`. If the state is saved after batch 1, a new loader that loads it returns batches 2 and 3.

## Constraints

- The source gives no size limits.
- Plan for a small number of sources (up to a few hundred), long sources, and any batch size of at least 1.
- The saved state must not grow with the number of items already read.

## Variants

The source shows none. These are mine, and each one is an option of the constructor.

1. **Stop early:** With `on_exhausted="stop"`, the stream ends when it is the turn of a source that has no items left. The items already placed in that batch are returned as a short last batch.
2. **Repeat:** With `on_exhausted="repeat"`, a source starts again from its beginning, and the stream never ends.
3. **Shuffle:** With `shuffle=True`, each pass over a source uses its own order, which depends only on `seed`, the source and the pass number.
4. **Random mix:** With `selection="random"`, the source of each item is drawn with a chance in proportion to its weight. The balance rule no longer applies, but the resume rule still does.

## Follow-ups

The source shows none. These are natural next questions of my own.

1. Background workers fetch batches ahead of the training loop. Which state do you save?
2. The job runs on many ranks. How do they share one stream, and can you resume with another number of ranks?
3. What changes when a source is a stream that cannot be indexed?
4. Can the job change the batch size or the weights when it resumes?
5. How would you handle thousands of sources?
6. When is a random mix better than a balanced one?
7. A source has far more tokens per item than another. What does the weight mean then?
8. How do you test that a resume is correct?

## Assumptions

1. **Meaning of a weight:** A weight is a share of items. Only the ratios matter, so 2 and 1 mean the same as 0.6 and 0.3.
2. **Allowed weights:** A weight is a positive `int`, `float` or `Fraction`. A float means the decimal that is written, so 0.1 is exactly 1/10. Zero, negative, infinite and NaN weights raise `ValueError`.
3. **Ties:** Several orders can satisfy the balance rule, and any of them is accepted. When all weights are equal, the sources take turns in index order, starting with index 0. In my solution, the lower index wins every tie.
4. **Repeatable:** Two loaders with the same arguments return the same batches.
5. **Empty source:** With `"continue"` it is never in the mix. With `"repeat"` it raises `ValueError`, because it has nothing to repeat. With `"stop"` it keeps its turn, and the stream ends when that turn comes.
6. **Short batch:** The last batch is returned even when it is short. An empty batch is never returned.
7. **Matching setup:** `load_state_dict` raises `ValueError` when the lengths, the weight ratios, the options or the seed differ. It does not look at the items themselves, so the caller must keep the data unchanged.
8. **Batch size:** The batch size only cuts one fixed item sequence into pieces. A state may therefore be loaded with another batch size.
9. **Bad state:** A state that is not a dict, lacks a key, or holds a number far out of range raises `ValueError`. The loader then keeps its old place.
10. **Snapshot:** A saved state does not change when the loader moves on, and changing the dict does not move the loader.
11. **Failed read:** When reading an item raises an error, the loader stays before that batch, so `next` can be tried again.
12. **Bad arguments:** A batch size below 1, a wrong option name, a seed that is not an integer, no sources, and lists of different lengths raise `ValueError`.
