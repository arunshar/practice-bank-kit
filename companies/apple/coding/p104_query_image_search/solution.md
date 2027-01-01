# p104 solution: query image similarity search

**Clarifying questions:**

- Does the extractor take one image or a batch? I would prefer the batched form.
- Is there one query or many?
- Which similarity do you want? I would default to cosine similarity.
- How large is the corpus, and does it change between queries?
- How should ties, a zero embedding and a `top_k` above $N$ behave?

**Brute force:** Loop over the corpus. For each image, run the extractor on that image and on the query, compute the cosine similarity, and sort all scores. This costs $N$ extractor calls on the corpus, $N$ more on the query, $O(ND)$ for the scores and $O(N \log N)$ for the sort. The repeated model calls are the main waste.

**Optimal approach:** Run the extractor on the whole corpus in batches, once. Divide each embedding by its length. The cosine similarity of two vectors is then just their dot product:

$$\cos(q, c) = \frac{q \cdot c}{\lVert q \rVert \, \lVert c \rVert} = \hat q \cdot \hat c$$

For a query, embed it, take one matrix product with the stored $(N, D)$ matrix and keep the $k$ best scores. There is no need to sort the other $N - k$ scores.

**Why it is optimal:** For a single query with no stored index, an exact method must run the extractor on every corpus image. An image that was never embedded could be the best match. So at least $N$ extractor evaluations on the corpus are needed. This method runs the extractor once on each corpus image and once on the query. I do not claim a lower bound for a query against an index that was prepared in advance. Approximate indexes give up exactness to look at fewer vectors.

**Complexity:** Let $T$ be the extractor cost for one image.

- Building the index takes $O(NT + ND)$ time and $O(ND)$ memory.
- One query takes $O(T + ND + N \log k)$ time with a heap.
- $Q$ queries take $O(QT + QND + QN \log k)$ time.

The source states $O(N \log k)$ for `torch.topk` in one place and $O(N)$ in another. The Python code here uses a heap of size $k$, so $O(N \log k)$ is the bound that applies to it. I did not check which algorithm `torch.topk` uses.

**The PyTorch version you would write in the room:** I did not run this code. It does not follow the tie rule in Assumptions, since `torch.topk` is not documented to order ties by index.

```python
import torch
import torch.nn.functional as F

class ImageIndex:
    def __init__(self, corpus, extract_features, batch_size=256):
        self.extract = extract_features
        with torch.inference_mode():
            parts = [extract_features(b) for b in corpus.split(batch_size)]
            self.emb = F.normalize(torch.cat(parts), dim=1)        # (N, D)

    def search_batched(self, queries, top_k=1):                    # (Q, 3, H, W)
        with torch.inference_mode():
            q = F.normalize(self.extract(queries), dim=1)          # (Q, D)
            scores = q @ self.emb.T                                # (Q, N)
            k = min(top_k, scores.shape[1])
            return scores.topk(k, dim=1).indices                   # (Q, k)

    def search(self, query, top_k=1):                              # (3, H, W)
        return self.search_batched(query.unsqueeze(0), top_k)[0].tolist()

def most_similar(query, corpus, extract_features, top_k=1):
    return ImageIndex(corpus, extract_features).search(query, top_k)
```

Call `model.eval()` on the backbone first, so that dropout is off and batch normalization uses its stored statistics. The images also need the same resizing and normalization that the model was trained with.

**Variants:**

- **One query:** `most_similar` builds an index and searches it once.
- **Many queries:** `most_similar_batched` embeds all queries together. In PyTorch the scores form one $(Q, N)$ matrix. At $Q = 100$ and $N = 50{,}000$ that is 5 million 32-bit floats, or about 20 MB.
- **Stored index:** `ImageIndex` embeds the corpus in its constructor. `search` embeds only the query.
- **Limited batch:** `batch_size` caps the images in each extractor call. The order of the embeddings stays the same.

**Follow-ups:**

1. **Many queries at once?** Embed them as one batch and compute $\hat Q \hat C^{\top}$, which has shape $(Q, N)$. Take the top $k$ along the corpus axis. If $QN$ does not fit in memory, process the queries in blocks.
2. **Precompute or embed again?** Precompute, because the corpus embeddings do not depend on the query. Store them with the model version. A new model or a new preprocessing step makes the old vectors incompatible, so the whole index must be rebuilt. New images can be appended, and deleted ones need to be removed or masked.
3. **Millions of images?** First do the arithmetic. One million vectors with $D = 512$ take about 2 GB as 32-bit floats. An exact scan on a GPU can still be reasonable at that size, so I would measure latency against the target first. If it is too slow, I would use an approximate index such as FAISS or ScaNN. An inverted file (IVF) index clusters the vectors and scans only the nearest clusters. HNSW walks a layered neighbor graph. Product quantization shrinks each stored vector. I would report recall at $k$ against the exact search and tune the index to the latency budget. A larger corpus can also be split into shards, where each shard returns its own top $k$ and a merge step keeps the best $k$.

**Pitfalls:**

- Calling the extractor once per image in a Python loop.
- Forgetting the batch axis on the single query.
- Ranking by a raw dot product, which favors long vectors.
- Sorting L2 distance in the wrong direction. On unit vectors $\lVert a - b \rVert^2 = 2 - 2\,a \cdot b$, so the smallest distance is the largest similarity.
- Passing a `top_k` above $N$ to `torch.topk`, which raises an error. The batched and index code on the source page do not cap it.
- Sending the whole corpus through the model in one pass and running out of memory.
- Leaving the model in training mode or keeping gradients on.
- Comparing floats for ties. The embeddings `[1, 3, 3]` and `[3, 9, 9]` point the same way, yet their computed scores against `[1, 2, 3]` differ in the last digit. The Python code rounds to 12 places for this reason. Rounding can still split two equal scores that sit on a rounding boundary, so it lowers this risk and does not remove it.

**How to say it in the interview:**

1. "Let me confirm the shapes, the metric, one query or many, and the corpus size."
2. "I will embed the corpus in batches, once, and normalize each row."
3. "After that, cosine similarity is a dot product, so one matrix product scores everything."
4. "I will take the top k and cap k at the corpus size."
5. "I will check it on a tiny case where I know the answer, such as a query that is also in the corpus."
6. "In production the index is built offline. If the corpus reaches millions, I would measure and then consider an approximate index."
