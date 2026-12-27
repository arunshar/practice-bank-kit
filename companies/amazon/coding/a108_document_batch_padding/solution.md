# a108 solution: Batch documents on GPUs to minimize padding

**Clarifying questions:**

- May I reorder the documents? I assume yes. The answer changes a lot if the order is fixed.
- Is `G` an exact number or an upper limit? Both give the same minimum when `G <= K`.
- Does a batch have a document limit or a token limit? The summary mentions none, so the base problem has none.
- Do I return only the padding, or the batches too? I return both.
- How large are `K` and `G`? This decides whether the quadratic version is enough.

**Brute force:** Assign each document to one of $G$ batches and compute the padding. There are $G^K$ assignments and each one costs $O(K)$ to score, so the time is $O(K \cdot G^K)$. This is useful only as a test oracle.

**Optimal approach:** The total padding equals the total padded size minus $\sum_i lengths[i]$. The sum is a constant, so it is enough to minimize the padded size.

The key insight is that some best split uses consecutive blocks of the sorted lengths. Short documents belong with short documents, so the only decision left is where to cut the sorted list. Dynamic programming finds the cuts.

Let $s_1 \le \dots \le s_K$ be the sorted lengths. Let $C_g(j)$ be the least padded size of the first $j$ documents with at most $g$ batches. The last batch holds documents $i+1$ to $j$ and pads to $s_j$, so

$$C_g(j) = \min_{0 \le i < j} \; C_{g-1}(i) + s_j (j - i), \qquad C_g(0) = 0.$$

The answer is $C_G(K) - \sum_i s_i$. A direct loop takes $O(G K^2)$ time. This version is the right first one to write in a 30-minute round:

```python
def simple(lengths, num_batches):
    docs = sorted(lengths)
    n = len(docs)
    cost = [0] + [docs[j - 1] * j for j in range(1, n + 1)]
    for _ in range(min(num_batches, n) - 1):
        cost = [0] + [
            min(cost[i] + docs[j - 1] * (j - i) for i in range(j))
            for j in range(1, n + 1)
        ]
    return cost[n] - sum(docs)
```

At the bank's limits of $K = 5000$ and $G = 100$, this loop does more than a billion steps, so it is too slow in Python. It is still useful as a check on small inputs.

The speedup comes from expanding the product. For a fixed $j$, the term $s_j \cdot j$ does not depend on $i$. The rest is $C_{g-1}(i) - i \cdot s_j$, which is a straight line in $x = s_j$ with slope $-i$. We need the lowest line at $x = s_j$.

New lines arrive with falling slopes, and the query points $s_j$ never fall. A deque can therefore hold the lower envelope, which is the set of lines that are lowest somewhere. Each line enters once and leaves at most once, so one layer costs $O(K)$. This technique is called the convex hull trick.

`solution.py` adds one more step. It merges documents of equal length into one group with a count, so the slope becomes minus the number of documents before the cut. Let $D$ be the number of distinct lengths. If $G \ge D$, each length gets its own batch and the padding is 0.

**Why it is optimal:** Three arguments cover the correctness of the method.

1. **Sorted blocks are enough:** Take any split, and order its batches from the largest maximum $M_1$ down to the smallest $M_m$. Let their sizes be $n_1, \dots, n_m$. Build a new split with the same sizes that gives the $n_1$ longest documents to batch 1, the next $n_2$ to batch 2, and so on. The new maximum of batch $t$ is the longest document after the first $n_1 + \dots + n_{t-1}$ documents in falling order. The old batches $1$ to $t-1$ hold only that many documents. At least one document that is this long or longer is therefore in an old batch $t$ or later, so $M_t$ is at least the new maximum. No maximum grows and no size changes, so the padded size does not grow.
2. **Equal lengths can share a batch:** Suppose a cut separates documents of the same length $v$. Move the copies of $v$ from the upper block into the lower block. The lower block already pads to $v$, so each moved copy now costs $v$, and it cost at least $v$ before. The upper maximum cannot grow.
3. **The recurrence tries every cut:** Every sorted split has a last block, and the part before it must itself be best for its prefix. If it were not, replacing it would give a smaller total.

These arguments prove the minimum padding. They do not prove that the running time is the smallest one. Follow-up 3 gives a method that is faster when $G$ is large.

**Complexity:** Let $g = \min(G, D)$. Sorting takes $O(K \log K)$ and the layers take $O(g D)$, so `min_total_padding` runs in $O(K \log K + g D)$ time with $O(K)$ memory. `plan_batches` also stores the cut positions, which takes $O(K + g D)$ memory.

**Variants:**

1. **Batch limits:** The proof in argument 1 keeps every batch size and never raises a maximum. A split that obeys a document limit or a padded-token limit still obeys it after the change, so sorted blocks are still enough. The inner loop now allows only legal block sizes. The time is $O(G K B)$ for a document limit $B$, and $O(G K^2)$ with no document limit. Equal lengths may have to separate here, so the code works on single documents. The plain deque is not safe with a limit on block size. A line may be dropped because of an older line, and it may be needed again once the older line falls out of the window.
2. **Fixed order:** Sorting is not allowed, so the last batch is `lengths[i:j]` and its maximum must be tracked while `i` moves left. This takes $O(G K^2)$ time and $O(K)$ memory. The deque method above does not apply directly, because the maximum of a block now depends on both of its ends.
3. **Padding budget:** The least padding never rises when another batch is allowed. The code adds one layer at a time and stops at the first count that fits the budget. It stops by $D$ batches, where the padding is 0. If the answer is $g$, the time is $O(K \log K + g D)$.

**Follow-ups:**

1. **Prove that sorted blocks are enough:** I give the exchange argument above. Keep the batch sizes, hand the longest documents to the batch with the largest maximum, and show that no maximum grows.
2. **Large `K`:** I use the line form and the deque, which removes one factor of $K$. Merging equal lengths also helps, because token counts have a cap in practice and $D$ can be far below $K$. If a small loss is acceptable, I can round lengths up into a few hundred buckets first.
3. **Large `G` too:** The block cost $w(i, j) = s_j (j - i)$ satisfies the quadrangle inequality. For $a \le b \le c \le d$, the value $w(a,c) + w(b,d) - w(a,d) - w(b,c)$ equals $(s_c - s_d)(b - a) \le 0$. A known result then says that the best cost is convex in the number of batches. I can charge a penalty $\lambda$ per batch, drop the batch-count dimension, and binary search over $\lambda$. This takes about $O(K \log K + K \log(K \cdot s_K))$ time. Ties need care, because several batch counts can be best for the same $\lambda$. I did not put this version in `solution.py`.
4. **The slowest GPU decides the step time:** I would minimize the largest padded size of any batch, if time grows with padded tokens. Binary search over a limit $T$. For each $T$, start at the longest remaining document $s$ and put the $\lfloor T / s \rfloor$ longest remaining documents into one batch. $T$ is feasible if at most $G$ batches are used and $T \ge s_K$. If $s = 0$, only empty documents remain, so one batch holds all of them. Minimum padding can be a bad plan here. For `[4, 4, 4, 4, 5]` and `G = 2`, it chooses `{4, 4, 4, 4}` and `{5}` with no padding, and the largest padded size is 16. The split `{4, 4, 4}` and `{4, 5}` adds one padding token, but its largest padded size is only 12. Attention cost also grows faster than linearly in length, so I would measure a real cost curve.
5. **Multiples of 8:** I replace the price $s_j$ by $s_j$ rounded up to a multiple of 8. The rounded price still never falls as $j$ grows, so the proof and the deque both hold. The padding is the rounded padded size minus the sum of the true lengths. A single document can now have padding, so I group documents by rounded length.
6. **Streaming documents:** I cannot sort data that I have not seen. I would keep a buffer of many batches' worth of documents, sort it, cut it into batches, and shuffle the order of those batches. A larger buffer lowers padding and raises latency and memory. A fixed set of length buckets with a token limit per batch is simpler, and a timeout flushes a bucket that fills slowly.
7. **Effect on training:** A batch of similar lengths is not a uniform random sample, so gradients can be biased by length within a step. Sorting inside a random buffer and shuffling the batches reduces this. Packing removes most padding in another way. It joins several documents into one row and uses an attention mask and reset positions, so that documents do not see each other.

**Pitfalls:**

- Equal-size chunks of the sorted list are not best. For `[1, 1, 1, 10]` and `G = 2` they cost 9, and the best split costs 0.
- Cutting at the largest gaps is not best either. For `[1, 1, 1, 1, 1, 3, 6]` and `G = 2`, the largest gap is between 3 and 6, and cutting there costs 10. Cutting between 1 and 3 costs 3.
- The price of a block is its last sorted length, `docs[j - 1]`. Using `docs[j]` is an easy off-by-one error.
- `C_g(0)` must be 0 in every layer, or the recurrence forces every batch to be used.
- Subtract the sum of the true lengths once at the end.
- Compare crossing points by cross-multiplication, because division brings rounding errors.
- When `G > K`, the loop over batches should stop at `K`.

**How to say it in the interview:**

1. "I first want to confirm that I can reorder documents and that batches have no size limit."
2. "Padding is padded size minus a constant, so I will minimize the sum of batch size times batch maximum."
3. "An exchange argument shows that sorted blocks are enough. I keep the sizes and give the longest documents to the batch with the largest maximum, and no maximum grows."
4. "Now I only choose cuts. My state is the best cost of the first `j` documents with `g` batches, and I try every start of the last batch. That is $O(G K^2)$, and I will code it first."
5. "I will trace `[1, 2, 10, 11]` with two batches. One batch costs 44, the best cut costs 4 + 22 = 26, and the lengths sum to 24, so the padding is 2."
6. "The transition is a minimum over lines with falling slopes and rising queries. A deque brings it to $O(K \log K + G K)$ if you want the faster version."
