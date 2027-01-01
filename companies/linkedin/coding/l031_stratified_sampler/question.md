# l031: Class-balanced sampler from bucketed JSON

**Kind:** coding | **Topic:** ML coding from scratch | **Roles:** MLE | **Level:** Staff in the one report | **Round:** ML coding part of a 60-minute phone screen, about 20 minutes | **Reported month:** Mar 2026 (last asked 18 Mar 2026) | **Mentions:** 1, marked as a single report | **Difficulty:** easy

**Source:** a reported LinkedIn interview (Mar 2026). The source gives the function signature, the two rules for the draw, one follow-up about shards and no worked example. The same phone screen also held behavioral questions and a system design part, so time was short.

## Problem

A labeled dataset arrives as one JSON object. Each key is a class label, and its value is an array with the examples of that class. An input could have the keys `cat`, `dog` and `fox`. The classes can have very different sizes.

**Main version:** Write `stratified_sample(training)`. It returns one pair `(class_label, sampled_example)`.

- Every class has the same chance, whatever the size of its array.
- Every example of the chosen class has the same chance.

**Second version:** The rule can change in the middle of the round, so prepare the other reading too. Write `uniform_sample(training)`, which returns one pair such that every example of the whole dataset has the same chance. Be ready to explain the difference between the two versions in less than 30 seconds.

In this bank both functions take an optional second argument `rng`, a `random.Random` object, so that a test can fix the seed. You have about 20 minutes. Aim for short and correct code, explain how you would test it, and do not spend time on tiny speed gains.

## Examples

The source shows no examples. All of these were added for this bank.

| Input | Result of `stratified_sample` |
| --- | --- |
| `{"cat": ["c1", "c2", "c3", "c4"], "dog": ["d1"]}` | `("dog", "d1")` has probability 1/2, and each cat pair has probability 1/8 |
| `{"spam": ["x", "x", "y"]}` | `("spam", "x")` has probability 2/3, because equal entries still count separately |
| `{"a": [1, 2], "b": [], "c": [3]}` | `("c", 3)` has probability 1/2, and the empty class never comes up |
| `{"only": [{"id": 7}]}` | every request returns `("only", {"id": 7})` |
| `{"a": [], "b": []}` | `ValueError` |
| `{"a": "text"}` | `ValueError`, because the value is not an array |

For the first input, `uniform_sample` gives each of the five pairs the probability 1/5, so a cat comes up four times out of five.

## Constraints

The source gives no limits. This bank uses the following ones.

- There are up to 100000 examples and up to 10000 classes.
- A single draw may look at every class once, but it should not build a copy of the whole dataset.
- The reusable sampler of variant 7 must serve 100000 requests after one setup, so a request there must not go through all classes.
- An example can be any JSON value, and the sampler never looks inside it.
- Labels are strings, as JSON requires. The empty string is a valid label.

## Variants

All of these are practice variants from this bank.

1. **Even batch:** Write `balanced_batch(buckets, size, rng=None)`. It returns `size` pairs in random order, and the counts of any two classes differ by at most 1. When the classes cannot share the batch evenly, chance decides which classes get one more.
2. **No early repeats:** Write `NoRepeatSampler(buckets, rng=None)` with `sample()`. The class is still picked uniformly on each request. An example of a class may come back only after all the other examples of that class have been returned.
3. **Each example once:** Write `draw_each_once(buckets, rng=None)`, which returns an iterator over all pairs. Each step picks uniformly among the classes that still have unused examples, and then uniformly among the unused examples of that class.
4. **Partial balancing:** Write `class_probabilities(buckets, alpha)` and `TemperedSampler(buckets, alpha, rng=None)` with `sample()`. The probability of a class is proportional to its size raised to the power `alpha`, where `0 <= alpha <= 1`.
5. **Flat rows:** The data is now a list of rows with a parallel list of labels. Write `row_weights(labels)`. It returns one weight per row, the weights sum to 1, and drawing rows with these weights gives the same distribution as `stratified_sample`.
6. **Stream:** The data arrives as `(label, example)` records in any order, and it does not fit in memory. Write `pick_from_stream(records, rng=None)`. It reads the records once and returns one pair with the same distribution as `stratified_sample`. It may keep only a small amount of state for each class.
7. **Reusable sampler:** One load of the data must now serve many requests. Write two pieces.
   - `load_buckets(text)` parses the JSON text, checks it, and returns a dictionary from label to list of examples.
   - `ClassBalancedSampler(buckets, rng=None)` prepares the data once. `sample()` returns one pair with the same distribution as `stratified_sample`. `sample_batch(size)` returns a list of `size` independent pairs. `labels` is the list of classes that can be returned, and `empty_labels` is the list of classes with no examples. Both lists follow the input order. For `{"a": [1, 2], "b": [], "c": [3]}`, they are `["a", "c"]` and `["b"]`.

## Follow-ups

1. **Shards on disk (from the source):** The examples of a class are spread over several shards or files, and they do not fit in memory. How do you draw one pair with the same distribution? Write two pieces, so that each shard can be read by its own worker.
   - `summarize_shard(records, rng=None)` reads the `(label, example)` records of one shard once. It returns a dictionary from label to `(count, example)`, where `example` is a uniform choice among the `count` records of that class.
   - `pick_from_shards(summaries, rng=None)` combines the summaries and returns one pair.

   My example: shard 1 holds 1 cat, shard 2 holds 9 cats and shard 3 holds 1 dog. Each cat must have probability 1/20, and the dog must have probability 1/2.
2. **Testing (added):** How do you test a function whose result is random?
3. **Effect on the model (added):** What does class balancing do to the predicted probabilities, and how do you correct for it? Write `correction_weights(buckets)`. It returns a loss weight per class, so that the expected weighted loss under balanced sampling equals the plain average loss over the dataset.
4. **Tiny classes (added):** One class has 3 examples and another has 1000000. What goes wrong, and what do you do?
5. **Large file (added):** The JSON file is much larger than memory, and you need many samples. What do you change?
6. **Parallel workers (added):** Several data-loading workers use the sampler at once. What can go wrong?
7. **Changing data (added):** Examples are added and removed between requests. How do you keep requests fast?

## Assumptions

- **Which rule:** The main version is uniform over classes, as the source states. Teams use the word "stratified" in different ways, so ask first whether the draw should be uniform over classes or proportional to class size.
- **Replacement:** Each call is independent, so the same example can come back.
- **Empty class:** The source asks for a uniform choice over the keys and does not mention an empty array. Here a class with no examples is never picked, and the other classes share the probability equally. In variant 7, `empty_labels` reports it, so the gap is visible. If no class has an example, every function that takes `training` or `buckets` raises `ValueError`.
- **Loading an empty class:** `load_buckets` accepts empty arrays and an empty object. The sampler is the part that rejects data with nothing to draw.
- **Equal entries:** Two equal entries in one array are two examples.
- **Invalid JSON:** Broken JSON, input that is not a string, a top level that is not an object, and a value that is not an array all raise `ValueError`. JSON that is nested too deeply for the parser also raises it, and so do the bare words `NaN` and `Infinity`, which JSON does not allow.
- **Repeated keys:** A key that appears twice in one JSON object raises `ValueError`, also inside an example. Python's parser would otherwise drop the first value without a message.
- **Python input:** Every function that takes `training` or `buckets` accepts a dictionary with string keys and list or tuple values. Anything else raises `ValueError`.
- **Copies:** Adding or removing entries in the input after the setup has no effect on a sampler. Changing the lists `labels` or `empty_labels` has no effect on later requests either. The examples themselves are returned as they are, without a copy.
- **Sizes:** `size` is an integer of at least 0, and 0 gives an empty list. A negative number, a boolean or a non-integer raises `ValueError`.
- **Pass boundary:** In `NoRepeatSampler`, each class runs through passes over its examples. The last example of one pass may equal the first example of the next pass, and a class with one example repeats each time it is picked.
- **Alpha:** 0 and 1 are both allowed. A value outside this range, NaN, a boolean or a non-number raises `ValueError`. Empty classes are left out of `class_probabilities`, also for `alpha = 0`.
- **Flat rows:** An empty list of labels or a label that is not a string raises `ValueError`.
- **Shard summaries:** `pick_from_shards` expects the results of `summarize_shard` and does not check their shape. An empty shard gives an empty dictionary. No records in any shard raises `ValueError`.
- **Stream records:** A record is a tuple or list with exactly two entries and a string label. Anything else raises `ValueError`, and so does an empty stream. A class without records is unknown to the function.
- **Correction weights:** Empty classes are left out.
- **Seed:** The same seed and the same input order give the same results. The exact sequence depends on the implementation, so the tests do not fix it.
