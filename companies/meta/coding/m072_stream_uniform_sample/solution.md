# m072 solution: Uniform random sample from a stream

**Clarifying questions:**

- Is the sample without replacement? I assume yes.
- What should I return when the stream has fewer than $k$ items? I assume all of them.
- Can someone ask for the sample before the stream ends? I assume yes, so it must be uniform after every item.
- Does the order of the returned items matter? I assume no.
- Do all items count equally, or do they carry weights?

**Brute force:** Store the whole stream, then call `rng.sample(items, k)`. This takes $O(n)$ time and $O(n)$ memory, so it fails when the stream is larger than memory.

**Optimal approach:** This is reservoir sampling (Algorithm R). When item number $t$ arrives, it must enter the sample with probability $k/t$, because that is its share in a uniform sample of $t$ items. If it enters, it must push out a uniformly chosen kept item.

1. Put the first $k$ items in a list.
2. For item number $t > k$, draw one integer $j$ uniformly from $0$ to $t - 1$.
3. If $j < k$, write the new item into slot $j$. Otherwise drop the new item.

One draw does both jobs. The event $j < k$ has probability $k/t$, and given that event, $j$ is uniform over the $k$ slots.

Here is one run with $k = 2$ on `a b c d`. The list starts as `[a, b]`. For `c`, suppose the draw from $\{0, 1, 2\}$ is 1, so the list becomes `[a, c]`. For `d`, suppose the draw from $\{0, 1, 2, 3\}$ is 3, so `d` is dropped. The result is `[a, c]`.

**Proof of uniformity:** The claim is that after $t \ge k$ items, each set of $k$ positions is held with probability $1/\binom{t}{k}$. I use induction on $t$.

- **Base case:** At $t = k$ there is one possible set, and the algorithm holds it with probability 1.
- **Step, set without the new item:** Let $S$ be a set of $k$ positions among the first $t + 1$ that leaves out item $t + 1$. The algorithm holds $S$ only if it held $S$ before and dropped the new item. The probability is
$$\frac{1}{\binom{t}{k}} \cdot \frac{t + 1 - k}{t + 1} = \frac{1}{\binom{t+1}{k}}.$$
- **Step, set with the new item:** Now let $S$ contain item $t + 1$. The old sample must have been the other $k - 1$ items of $S$ plus one more item $x$, and the new item must have replaced $x$. There are $t - k + 1$ choices of $x$. Each old sample has probability $1/\binom{t}{k}$, and the draw hits the slot of $x$ with probability $1/(t+1)$. The sum is
$$(t - k + 1) \cdot \frac{1}{\binom{t}{k}} \cdot \frac{1}{t + 1} = \frac{1}{\binom{t+1}{k}}.$$

Both cases give the same value, so the claim holds for $t + 1$.

**Why it is optimal:** The caller may ask for the sample at any time, and past items cannot be read again. The algorithm must therefore hold $k$ items once $k$ have arrived, so it needs $\Omega(k)$ item slots. It must also move past every item to learn where the stream ends, which takes $\Omega(n)$ steps. Algorithm R meets both bounds.

The number of writes is also the smallest possible on average. In any method that is uniform after every item, item $t > k$ must be in the sample with probability $k/t$ when it arrives. The expected number of insertions is then at least $k + \sum_{t=k+1}^{n} k/t$, which is about $k(1 + \ln(n/k))$. Algorithm R makes exactly that many on average.

**Complexity:** $n$ is the number of items, and one draw or one float operation counts as constant time.

| Function | Time | Memory | Random draws |
|---|---|---|---|
| `sample_stream` | $O(n)$ | $O(k)$ | $n - k$ when $n \ge k$ |
| `sample_stream_fewer_draws` | $O(n)$ to walk the stream | $O(k)$ | expected $O(k(1 + \ln(n/k)))$ |
| `merge_samples` | $O(k)$ | $O(k)$ | at most $2k$ |
| `sample_weighted_stream` | $O(n \log k)$ worst case | $O(k)$ | one per item with positive weight |

**Variants:**

- **Two streams:** Imagine drawing $k$ items one at a time from the combined stream. If stream A still has $r_a$ undrawn items and stream B has $r_b$, the next draw comes from A with probability $r_a/(r_a + r_b)$. The code makes that choice, then takes a random unused item from A's sample. This is valid because a random subset of a uniform sample is itself a uniform sample. A's sample cannot run out early, since it holds $\min(k, n_a)$ items. Joining the two samples and picking $k$ of them at random is wrong when the counts differ, because it favors the shorter stream.
- **Few random numbers:** This is Algorithm L. Give every item a hidden uniform key in $(0, 1)$ and keep the $k$ smallest keys. By symmetry that is a uniform sample. Let $w$ be the largest kept key. Each new item enters with probability $w$, so the number of items to skip has a geometric law, and one draw gives it. After an entry, all $k$ kept keys are uniform on $(0, w)$, so the new largest key is $w \cdot U^{1/k}$. The code uses three draws per entry: the threshold, the gap and the slot. It stores $\log w$ and uses `expm1` and `log1p`, so values of $w$ near 1 do not round to a division by zero. A plain iterator must still walk over skipped items. If the source can seek, the same code can jump over them.
- **Weights:** Give each item the key $E/w$, where $E$ is an exponential draw with rate 1, and keep the $k$ smallest keys in a heap. The key is an exponential variable with rate $w$. The smallest of several such variables belongs to item $i$ with probability $w_i / \sum w$. The exponential law has no memory, so the same rule holds for the remaining items. That is the law of successive weighted draws. This is the Efraimidis and Spirakis method, which is often written with the key $U^{1/w}$ and the largest keys kept. The code compares $\log E - \log w$, which keeps the same order and avoids overflow.

**Follow-ups:**

1. **Why the item-level claim is weaker:** Take $n = 4$ and $k = 2$, and return `ab` or `cd` with probability 1/2 each. Every item is kept with probability $1/2 = k/n$, but the pair `ac` never appears. The proof above covers whole sets, and it implies the item-level claim.
2. **Testing:** I use three kinds of checks. First, I test facts that hold in every run, such as the size and the membership of the result. Second, I replace the generator with one that walks through every possible outcome on a small input, and I add up exact fractions. Third, I run many seeded trials and compare the counts with the expected law, with a margin of several standard deviations. The seed is fixed, so the test does not fail at random.
3. **With replacement:** Run $k$ independent samplers of size 1 on the same stream. Each one replaces its item with probability $1/t$ at step $t$. The simple version costs $O(nk)$ time and $O(k)$ memory. Each slot can use the skip idea, with a heap of next entry times. The number of replacements is then about $k \ln n$ on average.
4. **Last $W$ items:** Plain reservoir sampling does not work, because a kept item can expire. Give each item a random key when it arrives. Store an item only while fewer than $k$ later items have smaller keys. The sample is the $k$ smallest keys among stored items that are still in the window. An item that is $i$ places from the end is stored with probability $\min(1, k/i)$, so the expected storage is about $k(1 + \ln(W/k))$. If $W$ items fit in memory, a ring buffer plus `rng.sample` is simpler.
5. **Shuffle buffer:** It is different. A shuffle buffer outputs every item, in an order that is only locally mixed. With a buffer of size $B$, the first output comes from the first $B$ items, so sorted data stays partly sorted. Reservoir sampling outputs $k$ items, and the chosen set is uniform over the whole stream. The kept list still needs a shuffle if its order matters.
6. **Shards and restarts:** Each shard saves its kept items, its count `seen`, and the generator state (`rng.getstate()` in Python) in one atomic checkpoint, together with its position in the input. Counts must be saved because the merge needs them. Give each shard its own seed that depends on the job seed and the shard id. If two shards share a seed, their choices are correlated and the merged sample is no longer uniform. Merge the shards in a fixed order to get the same result again.

**Pitfalls:**

- Drawing from $0$ to $t - 2$, or from $0$ to $t$, gives the new item the wrong probability. The range must have exactly $t$ values, and the new item counts.
- Always replacing slot 0, or replacing with a fixed probability, breaks uniformity.
- Computing `int(rng.random() * t)` is slightly biased for large $t$. `randrange` avoids that in Python.
- Returning the internal list lets the caller change the sampler.
- The first $k$ items can only sit in their own slots, so the list order is not random.
- Python's `random` module is not suitable when an opponent can gain from guessing the sample. Use `random.SystemRandom` there.

**How to say it in the interview:**

1. "I will confirm that the sample is without replacement, and that it must be valid at any moment because the length is unknown."
2. "The simple way stores everything and samples at the end. It needs $O(n)$ memory, so it breaks the limit."
3. "I keep the first $k$ items. Item $t$ must enter with probability $k/t$, so I draw a slot from $t$ values and replace that slot if it is below $k$."
4. "I prove it by induction on whole sets. A set without the new item and a set with it both get probability $1/\binom{t+1}{k}$."
5. "The time is $O(n)$ and the memory is $O(k)$. The memory is needed because I cannot read old items again."
6. "I would test it with an exact enumeration on tiny inputs and with seeded counts. If you want to go further, I can cover merging shards, skipping ahead or weights."
