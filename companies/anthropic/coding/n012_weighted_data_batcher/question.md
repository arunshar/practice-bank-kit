# n012: Weighted data batcher with resumable state

- **Kind:** coding (with a design discussion)
- **Topic:** ML coding from scratch
- **Roles:** MLE, RE, RS
- **Level:** not shown
- **Round:** phone screen, tech screen or onsite coding, 55 minutes, in Colab with the registry supplied
- **Difficulty tag:** hard
- **Reported month:** May 2026
- **Mentions:** 5 related discussions, with a medium frequency label
- **Source:** a reported Anthropic interview (May 2026)

This is one of several coding and design problems that the research track can assign. The source gives the interface, the three parts and the follow-ups. It shows no examples, so all the examples below are mine. The rules marked "bank rule" are also mine, because the tests need one exact answer.

## Problem

A training run mixes several datasets. You receive a `DataRegistry` object that can open any dataset at any position:

```python
registry.get_iterator(name: str, offset: int = 0) -> Iterator[Example]
```

The iterator starts at example number `offset`, counted from 0. Write this class:

```python
DataBatcher(registry, weights: dict[str, int], batch_size: int)
```

**Part 1, weighted batches:** `next_batch()` returns a list of `batch_size` examples. The number from each dataset follows `weights`. For now, `batch_size` is a multiple of `sum(weights)`. Choose an order inside the batch, write it down and keep to it, so that two runs give the same lists.

**Part 2, save and resume:** Add `state_dict()` and `load_state_dict(state)`. A run that stops and resumes must return exactly the batches that an unbroken run would return. Resume through the `offset` argument. Resuming must not read again the examples that were already used.

**Part 3, any batch size:** `batch_size` no longer has to be a multiple of `sum(weights)`. The source accepts two designs, and it asks you to compare them on variance, determinism and exposure bias.

- **Exact shares:** `DataBatcher` carries the rounding error from batch to batch and hands out the leftover slots in a fixed order.
- **Random names:** `StochasticDataBatcher(registry, weights, batch_size, seed)` draws a dataset name for each slot, with probability proportional to its weight.

**Bank rules for the public interface:**

- Inside a `DataBatcher` batch, the datasets appear in sorted name order, and all examples of one dataset stand together. A `StochasticDataBatcher` batch keeps the order of the draws.
- Both classes take `on_exhausted="stop"` (the default) or `on_exhausted="wrap"`. With `"stop"`, a dataset that runs out makes `next_batch()` raise `DatasetExhausted`, and its `name` attribute holds the dataset name. With `"wrap"`, the dataset starts again at offset 0.
- `set_weights(weights)` changes the weights from the next batch on.
- `ShardedRegistry(registry, rank, world_size)` has the same `get_iterator` method. It shows examples `rank`, `rank + world_size`, `rank + 2 * world_size` and so on. Its `offset` counts only the examples of this rank.

## Examples

All of these examples are mine. Dataset `A` holds `A0, A1, A2, ...`, and the other datasets follow the same pattern.

**Example 1, Part 1:**

```text
weights = {"A": 2, "B": 1}, batch_size = 6
next_batch() -> [A0, A1, A2, A3, B0, B1]
next_batch() -> [A4, A5, A6, A7, B2, B3]
```

**Example 2, Part 2:**

```text
weights = {"A": 2, "B": 1}, batch_size = 3
first.next_batch()            -> [A0, A1, B0]
state = first.state_dict()
second = a new DataBatcher with the same arguments
second.load_state_dict(state)
second.next_batch()           -> [A2, A3, B1]
the second registry saw only get_iterator("A", 2) and get_iterator("B", 1)
```

**Example 3, Part 3 with exact shares:**

```text
weights = {"A": 1, "B": 1, "C": 1}, batch_size = 4
next_batch() -> [A0, A1, B0, C0]
next_batch() -> [A2, B1, B2, C1]
next_batch() -> [A3, B3, C2, C3]      (each dataset has now given 4)
```

**Example 4, a dataset that runs out:**

```text
A has 9 examples and B has 3, weights = {"A": 1, "B": 1}, batch_size = 4
next_batch() -> [A0, A1, B0, B1]
next_batch() -> DatasetExhausted with name "B"    (on_exhausted = "stop")
next_batch() -> [A2, A3, B2, B0]                  (on_exhausted = "wrap")
```

**Example 5, changed weights:**

```text
weights = {"A": 1, "B": 1}, batch_size = 4
next_batch() -> [A0, A1, B0, B1]
set_weights({"A": 3, "C": 1})
next_batch() -> [A2, A3, A4, C0]
```

**Example 6, two of three ranks over a dataset with 7 examples:**

```text
ShardedRegistry(registry, 0, 3).get_iterator("A")            -> A0, A3, A6
ShardedRegistry(registry, 2, 3).get_iterator("A", offset=1)  -> A5
```

## Constraints

- The source states no size limits. Assume tens of datasets, batches of up to a few thousand examples, and datasets far too large to hold in memory.
- After a resume, each dataset is opened at most once at its saved position, as long as it does not run out.
- **Bank rule for exact shares:** After any number of batches, the count from each dataset differs from its ideal share by less than one example. The ideal share after $n$ batches is $n \cdot \text{batch\_size} \cdot w / \sum w$. When several datasets have an equal claim to a leftover slot, the first name in sorted order gets it.
- The state must survive `json.dumps` and `json.loads`. It is a dict with at least the keys `batch_size`, `weights` and `positions`. `positions` maps each dataset name to the number of examples used in the current pass over it.
- Use only the Python standard library.

## Variants

1. **Random names per slot:** This is the second design of Part 3. The state must also make the future draws repeat.
2. **Older wording:** An earlier report put the offset on a sampling API. The source corrects this, and the offset belongs to `get_iterator`.

## Follow-ups

1. A dataset holds fewer examples than its weight asks for. What should happen?
2. The weights change in the middle of training. What happens to the positions and to the rounding error?
3. The run uses several GPUs. How do you split the iterator between them, and what happens on resume?
4. Which tests would you write before this code feeds a real training run?
5. When would you choose exact shares, and when would you choose random names?

## Assumptions

1. Weights are positive integers and names are strings. An empty dict, a zero, a negative number, a float or a bool raises `ValueError`. To pause a dataset, leave it out of the weights.
2. `batch_size` is a positive integer, and any other value raises `ValueError`.
3. The order of the `weights` dict has no effect, because names are sorted.
4. The registry returns the same examples in the same order every time. An `offset` at or past the end gives an iterator with no examples.
5. A batch that uses the last example of a dataset is a normal batch. Only the next request for that dataset finds it exhausted.
6. A batch is all or nothing. When `next_batch()` raises any error, the batcher stays where it was, and a later call can try the same batch again.
7. With `"wrap"`, one batch can pass over a short dataset several times. An empty dataset raises `DatasetExhausted` under both settings.
8. `state_dict()` returns a separate snapshot. Later calls do not change it, and it can be loaded more than once.
9. `load_state_dict` raises `ValueError` for a missing key, a bad value, a different `batch_size`, a different `on_exhausted` value, or a state from the other class. The batcher then keeps its old state.
10. The weights in a loaded state replace the weights of the constructor, because the weights may have changed before the save.
11. `set_weights` keeps the position of every dataset, including a dataset that leaves and comes back later. A new dataset starts at 0. The count for the exact share starts again at that point.
12. The `seed` is an integer, and any other value raises `ValueError`. The same `seed` gives the same `StochasticDataBatcher` run on the same Python version. Other code that uses the `random` module has no effect on it.
13. A `rank` outside `[0, world_size)`, a `world_size` below 1 or a negative `offset` raises `ValueError` in `ShardedRegistry`.
