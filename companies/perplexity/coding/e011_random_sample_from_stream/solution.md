# e011 solution: Uniform random sample from a stream, with an empirical check

**Clarifying questions:**

- Is the sample without replacement? I assume yes.
- What should I return when the stream has fewer than $k$ items? I assume all of them.
- Can someone ask for the sample before the stream ends? I assume yes, so it must be uniform after every item.
- Does the order of the returned items matter? I assume no.
- Do all items count equally, or do they carry weights?
- What does "close to uniform" mean for the simulation? I propose a fixed false alarm rate, and I also report the largest relative gap.

**Brute force:** Store the whole stream, then call `rng.sample(items, k)`. This takes $O(n)$ time and $O(n)$ memory, so it fails when the stream is larger than memory. The brute-force check prints the counts and looks at them, but that gives no rule for how much variation is normal.

**Optimal approach:** This is reservoir sampling (Algorithm R). When item number $t$ arrives, it must enter the sample with probability $k/t$, because that is its share in a uniform sample of $t$ items. If it enters, it must push out a uniformly chosen kept item.

1. Put the first $k$ items in a list.
2. For item number $t > k$, draw one integer $j$ uniformly from $0$ to $t - 1$.
3. If $j < k$, write the new item into slot $j$. Otherwise drop the new item.

One draw does both jobs. The event $j < k$ has probability $k/t$, and given that event, $j$ is uniform over the $k$ slots.

Here is one run with $k = 2$ on `a b c d`. The list starts as `[a, b]`. For `c`, suppose the draw from $\{0, 1, 2\}$ is 1, so the list becomes `[a, c]`. For `d`, suppose the draw from $\{0, 1, 2, 3\}$ is 3, so `d` is dropped. The result is `[a, c]`.

**The empirical check:** Run the sampler $T$ times on the positions $0$ to $n - 1$ and count how often each position is kept. Let $p = k/n$. Each count $O_i$ has mean $E = Tp$ if the sampler is uniform.

The usual Pearson statistic is $\sum (O_i - E)^2 / E$. It assumes that each trial picks one outcome, but here each trial picks $k$ different positions. The key step is to correct for that. The indicators of two positions in one trial have covariance $-p(1-p)/(n-1)$, because their sum is fixed at $k$. The covariance matrix of the counts is therefore
$$T\,p(1-p)\,\frac{n}{n-1}\left(I - \frac{1}{n}J\right),$$
where $J$ is the matrix of ones. The matrix in brackets is a projection of rank $n - 1$. By the central limit theorem,
$$X = \frac{n-1}{n-k}\sum_{i} \frac{(O_i - E)^2}{E}$$
approaches a chi-square law with $n - 1$ degrees of freedom. The factor is 1 when $k = 1$. Without the factor, the statistic is too small when $k > 1$, so the check misses real bias.

The p-value is the chi-square tail at $X$. For whole degrees of freedom the tail is a finite sum, so the code needs only `math.erfc` and `math.lgamma`. In an interview I would call `scipy.stats.chi2.sf(x, n - 1)` if SciPy is allowed.

Even counts per position do not prove that whole sets are uniform. The option `by="set"` counts each of the $\binom{n}{k}$ samples and applies the ordinary Pearson test to them. It needs an input small enough that every set is expected at least 5 times.

**Proof of uniformity:** The claim is that after $t \ge k$ items, each set of $k$ positions is held with probability $1/\binom{t}{k}$. I use induction on $t$.

- **Base case:** At $t = k$ there is one possible set, and the algorithm holds it with probability 1.
- **Step, set without the new item:** Let $S$ be a set of $k$ positions among the first $t + 1$ that leaves out item $t + 1$. The algorithm holds $S$ only if it held $S$ before and dropped the new item. The probability is
$$\frac{1}{\binom{t}{k}} \cdot \frac{t + 1 - k}{t + 1} = \frac{1}{\binom{t+1}{k}}.$$
- **Step, set with the new item:** Now let $S$ contain item $t + 1$. The old sample must have been the other $k - 1$ items of $S$ plus one more item $x$, and the new item must have replaced $x$. There are $t - k + 1$ choices of $x$. Each old sample has probability $1/\binom{t}{k}$, and the draw hits the slot of $x$ with probability $1/(t+1)$. The sum is
$$(t - k + 1) \cdot \frac{1}{\binom{t}{k}} \cdot \frac{1}{t + 1} = \frac{1}{\binom{t+1}{k}}.$$

Both cases give the same value, so the claim holds for $t + 1$.

**Why it is optimal:** The caller may ask for the sample at any time, and past items cannot be read again. The algorithm must therefore hold $k$ items once $k$ have arrived, so it needs $\Omega(k)$ item slots. It must also move past every item to learn where the stream ends, which takes $\Omega(n)$ steps. Algorithm R meets both bounds.

The number of writes is also the smallest possible on average. In any method that is uniform after every item, item $t > k$ must be in the sample with probability $k/t$ when it arrives. The expected number of insertions is then at least $k + \sum_{t=k+1}^{n} k/t$, which is about $k(1 + \ln(n/k))$. Algorithm R makes exactly that many on average.

**Complexity:** $n$ is the number of items, $T$ is the number of trials, and one draw or one float operation counts as constant time.

| Function | Time | Memory | Random draws |
|---|---|---|---|
| `sample_stream` | $O(n)$ | $O(k)$ | $n - k$ when $n \ge k$ |
| `check_uniformity`, by item | $O(Tn)$ plus $O(n)$ for the tail | $O(n)$ | $T$ times the sampler's draws |
| `check_uniformity`, by set | $O(T(n + k \log k) + k\binom{n}{k})$ | $O(k\binom{n}{k})$ | $T$ times the sampler's draws |
| `sample_stream_fewer_draws` | $O(n)$ to walk the stream | $O(k)$ | expected $O(k(1 + \ln(n/k)))$ |
| `merge_samples` | $O(k)$ | $O(k)$ | at most $2k$ |
| `sample_weighted_stream` | $O(n \log k)$ worst case | $O(k)$ | one per item with positive weight |

**Variants:**

- **Two streams:** Imagine drawing $k$ items one at a time from the combined stream. If stream A still has $r_a$ undrawn items and stream B has $r_b$, the next draw comes from A with probability $r_a/(r_a + r_b)$. The code makes that choice, then takes a random unused item from A's sample. This is valid because a random subset of a uniform sample is itself a uniform sample. A's sample cannot run out early, since it holds $\min(k, n_a)$ items. Joining the two samples and picking $k$ of them at random is wrong when the counts differ, because it favors the shorter stream.
- **Few random numbers:** This is Algorithm L. Give every item a hidden uniform key in $(0, 1)$ and keep the $k$ smallest keys. By symmetry that is a uniform sample. Let $w$ be the largest kept key. Each new item enters with probability $w$, so the number of items to skip has a geometric law, and one draw gives it. After an entry, all $k$ kept keys are uniform on $(0, w)$, so the new largest key is $w \cdot U^{1/k}$. The code uses three draws per entry: the threshold, the gap and the slot. It stores $\log w$ and uses `expm1` and `log1p`, so values of $w$ near 1 do not round to a division by zero. A plain iterator must still walk over skipped items. If the source can seek, the same code can jump over them.
- **Weights:** Give each item the key $E/w$, where $E$ is an exponential draw with rate 1, and keep the $k$ smallest keys in a heap. The key is an exponential variable with rate $w$. The smallest of several such variables belongs to item $i$ with probability $w_i / \sum w$. The exponential law has no memory, so the same rule holds for the remaining items. That is the law of successive weighted draws. This is the Efraimidis and Spirakis method, which is often written with the key $U^{1/w}$ and the largest keys kept. The code compares $\log E - \log w$, which keeps the same order and avoids overflow.

**Follow-ups:**

1. **Repeated trials:** I run `check_uniformity(sample_stream, 10, 3, 20000, rng)` and then the same call with `by="set"`. I also run it on samplers that I broke on purpose, because a check that never fails proves nothing. In one run with seed 1, the correct sampler had a p-value of 0.41 and a largest gap of 2.2%. A sampler that draws from $t - 1$ values had a gap of 26.5%, one that draws from $t + 1$ values had a gap of 21.4%, and both p-values were below $10^{-300}$. A pass means that the trials found no evidence of bias. It does not prove uniformity, so I pair it with the proof.
2. **Number of trials and tolerance:** A count has standard deviation $\sqrt{Tp(1-p)}$. A relative bias $\delta$ on one item shifts its count by $Tp\delta$. To make that shift $z$ standard deviations, I need $T \approx z^2 (1-p)/(p\,\delta^2)$. For $n = 10$, $k = 3$, $\delta = 5\%$ and $z = 4$, this gives about 15,000 trials. I set the tolerance through the false alarm rate `alpha`. A fixed tolerance such as 5% is too strict for small $T$ and too loose for large $T$. With a very large $T$ the test can flag a bias too small to matter, so I also read `largest_gap`.
3. **Sets against items:** Take $n = 4$ and $k = 2$, and return `ab` or `cd` with probability 1/2 each. Every item is kept with probability $1/2 = k/n$, but the pair `ac` never appears. The proof above covers whole sets, and it implies the item-level claim. The check by item passes this sampler, and the check by set rejects it.
4. **Stable automated tests:** I use three kinds of checks. First, I test facts that hold in every run, such as the size and the membership of the result. Second, I replace the generator with one that walks through every possible outcome on a small input, and I add up exact fractions. Third, I run seeded trials with a small `alpha`. The seed is fixed, so the result is the same in every run. If a suite runs $m$ checks with fresh seeds, I use `alpha / m` for each one.
5. **With replacement:** Run $k$ independent samplers of size 1 on the same stream. Each one replaces its item with probability $1/t$ at step $t$. The simple version costs $O(nk)$ time and $O(k)$ memory. Each slot can use the skip idea, with a heap of next entry times. The number of replacements is then about $k \ln n$ on average.
6. **Last $W$ items:** Plain reservoir sampling does not work, because a kept item can expire. Give each item a random key when it arrives. Store an item only while fewer than $k$ later items have smaller keys. The sample is the $k$ smallest keys among stored items that are still in the window. An item that is $i$ places from the end is stored with probability $\min(1, k/i)$, so the expected storage is about $k(1 + \ln(W/k))$. If $W$ items fit in memory, a ring buffer plus `rng.sample` is simpler.
7. **Shuffle buffer:** It is different. A shuffle buffer outputs every item, in an order that is only locally mixed. With a buffer of size $B$, the first output comes from the first $B$ items, so sorted data stays partly sorted. Reservoir sampling outputs $k$ items, and the chosen set is uniform over the whole stream. The kept list still needs a shuffle if its order matters.
8. **Shards and restarts:** Each shard saves its kept items, its count `seen`, and the generator state (`rng.getstate()` in Python) in one atomic checkpoint, together with its position in the input. Counts must be saved because the merge needs them. Give each shard its own seed that depends on the job seed and the shard id. If two shards share a seed, their choices are correlated and the merged sample is no longer uniform. Merge the shards in a fixed order to get the same result again.

**Pitfalls:**

- Using the Pearson statistic without the factor $(n-1)/(n-k)$ makes the check too lenient when $k > 1$.
- Counting only the items that appeared hides an item that was never chosen. The counts must start from all $n$ positions.
- Rerunning a failed check with new seeds until it passes defeats the check.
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
6. "For the simulation I count how often each position is kept over many seeded trials. I compare the counts with $Tk/n$ through a chi-square test, corrected because each trial picks $k$ items. Then I show that it rejects an off-by-one sampler, and I count whole sets on a small input."
