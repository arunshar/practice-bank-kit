# p104: Find the corpus images most similar to a query image

**Metadata:** kind coding | topic ML coding from scratch | roles MLE | level not stated | round ML coding, onsite round 4 in the page intro and phone screen in its stage field | difficulty medium | reported month Mar 2026 | mentions 1

**Source:** This is a reported Apple interview (Mar 2026). The source gave a full problem page, but it showed no sample inputs or outputs.

## Problem

You get a few building blocks: an image loader, a pretrained feature extractor and a collection of candidate images, called the corpus. Write the code that finds the corpus images that are most similar to a query image.

The source works with PyTorch tensors:

- `extract_features(images)` takes a `(B, 3, H, W)` tensor and returns a `(B, D)` tensor with one embedding per image.
- `corpus` has shape `(N, 3, H, W)`.
- `query` has shape `(3, H, W)`.

Implement `most_similar(query, corpus, top_k=1)`. It returns a list of `top_k` corpus indices, ordered from the most similar image to the least similar one. Similarity is the cosine similarity of the two embeddings.

The interviewer checks that you can turn these parts into clean code within a few minutes.

This bank uses plain Python in place of tensors. An image is any value that the extractor understands. The corpus is a list of images. The extractor is a function that you receive as an argument. It takes a list of images and returns one list of `D` numbers per image.

The tests call these functions:

- `most_similar(query, corpus, extract_features, top_k=1, *, batch_size=None)` returns a list of corpus indices.
- `most_similar_batched(queries, corpus, extract_features, top_k=1, *, batch_size=None)` returns one list of corpus indices per query, in query order.
- `ImageIndex(corpus, extract_features, *, batch_size=None)` has a method `search(query, top_k=1)` that returns a list of corpus indices.

When `batch_size` is a number, no single call to `extract_features` may receive more images than that.

## Examples

The source gave no input and output pair. Both examples below are mine.

**Example 1 (mine):** Each image is already a list of numbers, and the extractor returns it unchanged.

```text
query  = [1, 0]
corpus = [[0, 1], [1, 0], [1, 1], [-1, 0]]
most_similar(query, corpus, extract_features, top_k=3)  ->  [1, 2, 0]
```

The cosine similarities are 0, 1, about 0.707 and -1.

**Example 2 (mine):** Each image has three color channels of 1 by 2 pixels. The extractor returns the mean of each channel.

```text
red    = [[[9, 9]], [[0, 0]], [[0, 0]]]
green  = [[[0, 0]], [[9, 9]], [[0, 0]]]
orange = [[[8, 8]], [[4, 4]], [[0, 0]]]
dark_red = [[[2, 4]], [[0, 0]], [[0, 0]]]

most_similar(red, [green, orange, dark_red], extract_features, top_k=3)  ->  [2, 1, 0]
most_similar_batched([red, green], [green, orange, dark_red], extract_features, top_k=2)  ->  [[2, 1], [0, 1]]
```

## Constraints

The source gave no limits. It mentioned these sizes in passing:

- 100 queries against 50,000 corpus images
- `top_k = 50` over a million items
- a corpus of about a million images as the point where the design has to change

## Variants

1. **One query (from the source):** `most_similar`.
2. **Many queries at once (from the source):** `queries` has shape `(Q, 3, H, W)`. The source returns a `(Q, top_k)` tensor of indices.
3. **Stored index (from the source):** A class processes the corpus once in its constructor. Its `search` method runs the extractor on the query only.
4. **Limited extractor batch (mine):** The extractor can take only `batch_size` images in one call.

## Follow-ups

1. How would you handle many queries at once?
2. Would you compute the corpus embeddings ahead of time, or compute them again for each query?
3. What changes when the corpus grows to millions of images?

## Assumptions

The source left these points open. Each choice below is mine unless it says otherwise.

- **Order among ties:** A score is the cosine similarity rounded to 12 decimal places. Images with equal scores are listed by lower corpus index first.
- **Zero embedding:** An embedding of all zeros, on either side, has score 0.
- **Large top_k:** A `top_k` above the corpus size returns every index. The source does this for one query only, and this bank does it everywhere.
- **Bad top_k:** A `top_k` that is below 1 or is not an integer raises `ValueError`. A boolean counts as not an integer.
- **Bad batch_size:** A `batch_size` other than `None` or a positive integer raises `ValueError`.
- **Empty inputs:** An empty corpus gives an empty result for each query. An empty query list gives `[]`.
- **Bad extractor output:** A wrong number of embeddings, an empty embedding, unequal lengths, or a value that is NaN or infinite raises `ValueError`. So does a length too large for a float.
- **Stored index:** The index keeps what it computed in the constructor. Later changes to the corpus list do not affect it.
- **Which round:** The page names two different rounds. I record both and do not pick one.
