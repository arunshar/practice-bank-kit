# l031: Class-balanced sampler from bucketed JSON

**Kind:** coding | **Topic:** ML coding from scratch | **Roles:** MLE | **Level:** untagged | **Round:** ML coding part of a phone screen with three tasks, about 20 minutes | **Reported month:** untagged | **Mentions:** 1

**Source:** a reported LinkedIn interview (month not given). Only a two-sentence summary was visible. The task itself comes from that summary. The interface, the examples, the limits, the variants and the follow-ups were added for this bank.

## Problem

A labeled dataset arrives as one JSON object. Each key is a class label, and its value is an array with the examples of that class. The classes can have very different sizes.

Build a sampler that treats the classes equally. Each request first picks a class, and every class has the same chance. It then picks one example from that class. The summary does not say how the example is picked, so this bank makes every example of the class equally likely.

Write these two pieces.

- `load_buckets(text)` parses the JSON text, checks it, and returns a dictionary from label to list of examples.
- `ClassBalancedSampler(buckets, rng=None)` takes such a dictionary. `rng` is an optional `random.Random` object, so a test can fix the seed.
  - `sample()` returns one pair `(label, example)`. Requests are independent, so the same example can come back.
  - `sample_batch(size)` returns a list of `size` independent pairs.
  - `labels` is the list of classes that can be returned, and `empty_labels` is the list of classes with no examples. Both follow the input order.

You have about 20 minutes, so aim for short and correct code, and explain how you would test it.

## Examples

The source shows no examples. All of these were added for this bank.

| Input | Result |
| --- | --- |
| `{"cat": ["c1", "c2", "c3", "c4"], "dog": ["d1"]}` | `("dog", "d1")` has probability 1/2, and each cat pair has probability 1/8 |
| `{"spam": ["x", "x", "y"]}` | `("spam", "x")` has probability 2/3, because equal entries still count separately |
| `{"a": [1, 2], "b": [], "c": [3]}` | `labels` is `["a", "c"]`, `empty_labels` is `["b"]`, and `("c", 3)` has probability 1/2 |
| `{"only": [{"id": 7}]}` | every request returns `("only", {"id": 7})` |
| `{"a": [], "b": []}` | `ValueError` from the sampler |
| `{"a": "text"}` | `ValueError`, because the value is not an array |

## Constraints

The source gives no limits. This bank uses the following ones.

- There are up to 100000 examples and up to 10000 classes.
- There can be 100000 requests after one setup, so a request must not go through the whole dataset.
- An example can be any JSON value, and the sampler never looks inside it.
- Labels are strings, as JSON requires. The empty string is a valid label.

## Variants

The source shows none. These were added for this bank.

1. **Even batch:** Write `balanced_batch(buckets, size, rng=None)`. It returns `size` pairs in random order, and the counts of any two classes differ by at most 1. When the classes cannot share the batch evenly, chance decides which classes get one more.
2. **No early repeats:** Write `NoRepeatSampler(buckets, rng=None)` with `sample()`. The class is still picked uniformly on each request. An example of a class may come back only after all the other examples of that class have been returned.
3. **Each example once:** Write `draw_each_once(buckets, rng=None)`, which returns an iterator over all pairs. Each step picks uniformly among the classes that still have unused examples, and then uniformly among the unused examples of that class.
4. **Partial balancing:** Write `class_probabilities(buckets, alpha)` and `TemperedSampler(buckets, alpha, rng=None)` with `sample()`. The probability of a class is proportional to its size raised to the power `alpha`, where `0 <= alpha <= 1`.
5. **Flat rows:** The data is now a list of rows with a parallel list of labels. Write `row_weights(labels)`. It returns one weight per row, the weights sum to 1, and drawing rows with these weights gives the same distribution as `ClassBalancedSampler`.
6. **Stream:** The data arrives as `(label, example)` records in any order, and it does not fit in memory. Write `pick_from_stream(records, rng=None)`. It reads the records once and returns one pair with the same distribution as `ClassBalancedSampler.sample()`. It may keep only a small amount of state for each class.

## Follow-ups

The source shows none. These were added for this bank.

1. **Testing:** How do you test a function whose result is random?
2. **Effect on the model:** What does class balancing do to the predicted probabilities, and how do you correct for it? Write `correction_weights(buckets)`. It returns a loss weight per class, so that the expected weighted loss under balanced sampling equals the plain average loss over the dataset.
3. **Tiny classes:** One class has 3 examples and another has 1000000. What goes wrong, and what do you do?
4. **Large file:** The JSON file is much larger than memory, and you need many samples. What do you change?
5. **Parallel workers:** Several data-loading workers use the sampler at once. What can go wrong?
6. **Changing data:** Examples are added and removed between requests. How do you keep requests fast?

## Assumptions

- **Replacement:** `sample()` draws with replacement. The summary does not say which one is meant, so ask first.
- **Empty class:** A class with no examples is never picked, and the other classes share the probability equally. `empty_labels` reports it, so the gap is visible. If no class has an example, every function that takes `buckets` raises `ValueError`.
- **Loading an empty class:** `load_buckets` accepts empty arrays and an empty object. The sampler is the part that rejects data with nothing to draw.
- **Equal entries:** Two equal entries in one array are two examples.
- **Invalid JSON:** Broken JSON, input that is not a string, a top level that is not an object, and a value that is not an array all raise `ValueError`. JSON that is nested too deeply for the parser also raises it, and so do the bare words `NaN` and `Infinity`, which JSON does not allow.
- **Repeated keys:** A key that appears twice in one JSON object raises `ValueError`, also inside an example. Python's parser would otherwise drop the first value without a message.
- **Python input:** Every function that takes `buckets` accepts a dictionary with string keys and list or tuple values. Anything else raises `ValueError`.
- **Copies:** Adding or removing entries in the input after the setup has no effect on a sampler. Changing the lists `labels` or `empty_labels` has no effect on later requests either. The examples themselves are returned as they are, without a copy.
- **Sizes:** `size` is an integer of at least 0, and 0 gives an empty list. A negative number, a boolean or a non-integer raises `ValueError`.
- **Pass boundary:** In `NoRepeatSampler`, each class runs through passes over its examples. The last example of one pass may equal the first example of the next pass, and a class with one example repeats each time it is picked.
- **Alpha:** 0 and 1 are both allowed. A value outside this range, NaN, a boolean or a non-number raises `ValueError`. Empty classes are left out of `class_probabilities`, also for `alpha = 0`.
- **Flat rows:** An empty list of labels or a label that is not a string raises `ValueError`.
- **Stream records:** A record is a tuple or list with exactly two entries and a string label. Anything else raises `ValueError`, and so does an empty stream. A class without records is unknown to the function.
- **Correction weights:** Empty classes are left out.
- **Seed:** The same seed and the same input order give the same results. The exact sequence depends on the implementation, so the tests do not fix it.
