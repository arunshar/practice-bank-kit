# c048: Solution

The standard name for this technique is reservoir sampling. The source suggests practicing the weighted form, which is variant 2 here.

This step ends a chain. The earlier steps keep the whole set of tickers in memory (c049, then c009 for weights). The stream step is different because the arrivals are no longer stored.

**Clarifying questions:**

- Do I keep one symbol or several? The base problem keeps one, and variant 1 keeps several.
- Do the weights from the previous step still apply? The base problem has none, and variant 2 adds them.
- Can a symbol be removed from the stream? Not here. Follow-up 9 explains what changes.
- Can I store every arrival? No. The stream is treated as too long to store.
- Does a symbol that arrives twice count twice? Here it does, because chances belong to arrivals.
- Can someone ask in the middle of the stream? Yes, so the answer must be ready after every arrival.
- What happens before the first arrival? `current()` raises `ValueError`.
- Do two questions in a row need independent answers? No. The same answer comes back until a new symbol arrives.

**Brute force:** Save every arrival in a list and return a random element when asked. Each `add` takes amortized $O(1)$ time, but memory grows to $O(n)$ symbols. A second idea counts the stream first, picks an index, and reads the stream again. It needs two passes, and a live feed gives only one.

**Optimal approach:** Keep one symbol and a counter. When arrival number $n$ comes in, replace the kept symbol with it with chance $1/n$. Otherwise leave the kept symbol alone.

The key insight is that the new arrival's fair share is $1/n$, and we give it exactly that. The old symbols then share the remaining $(n-1)/n$. They were equal before, and the step shrinks each of their chances by the same factor, so they stay equal.

The code draws `randrange(n)` and replaces when the result is 0. This uses integers only, so the chance is exactly $1/n$ when the generator is uniform. The first arrival draws `randrange(1)`, which is 0, so it needs no special case.

**Proof by induction:** After one arrival, that arrival is kept with chance 1. Suppose each of the first $n-1$ arrivals is kept with chance $1/(n-1)$. The draw at step $n$ is independent of the past. An old arrival survives with chance

$$\frac{1}{n-1}\cdot\left(1-\frac{1}{n}\right)=\frac{1}{n-1}\cdot\frac{n-1}{n}=\frac{1}{n}.$$

The new arrival is kept with chance $1/n$ too, so all $n$ arrivals are equal.

**Why it is optimal:**

- **Memory for symbols:** The sampler must be able to answer after the stream has passed. The answer has to come from memory, so at least one symbol must be stored. This method stores exactly one.
- **Time:** Every arrival must have a positive chance of being returned, so a method cannot skip an arrival that it has to hand back later. When the stream hands over one arrival per call, $n$ arrivals cost at least $n$ calls. This method does constant work in each.
- **The overall replacement chance:** With room for one symbol, the sampler either keeps the old symbol or takes the new arrival. The arrival must end with chance $1/n$. The overall chance of replacing at step $n$ is therefore $1/n$.

The number of random draws is not minimal. Follow-up 3 lowers it.

**Complexity:** Each `add` takes $O(1)$ time and one random draw, and `current()` takes $O(1)$ time. Memory is one symbol and one counter. The counter needs about $\log_2 n$ bits, so 64 bits are enough for any real feed. `random_symbol` takes $O(n)$ time in one pass.

**Variants:**

1. **Keep a group of $k$ symbols:** Fill the group with the first $k$ arrivals. For arrival $n > k$, draw `slot = randrange(n)`. When `slot < k`, the new arrival replaces the symbol in that slot. The arrival enters with chance $k/n$, and the member that leaves is uniform. To see that all groups are equal, take any group $G$ of size $k$ after $n$ arrivals.
   - If $G$ does not hold the new arrival, it was the group before and no slot was hit. The chance is $\frac{1}{\binom{n-1}{k}}\cdot\frac{n-k}{n}=\frac{1}{\binom{n}{k}}$.
   - If $G$ holds the new arrival, the old group was the other $k-1$ members plus one of $n-k$ other symbols, and that extra symbol was thrown out with chance $1/n$. The chance is $\frac{n-k}{n}\cdot\frac{1}{\binom{n-1}{k}}=\frac{1}{\binom{n}{k}}$.

   Each `add` takes $O(1)$ time, and memory is $O(k)$.
2. **Weighted arrivals:** Keep the total weight $T$, with the new weight $w$ included. Replace with chance $w/T$ by testing `randrange(T) < w`. An old arrival with weight $v$ goes from $\frac{v}{T-w}$ to $\frac{v}{T-w}\cdot\frac{T-w}{T}=\frac{v}{T}$. When every weight is 1, this is the base problem.

**Follow-ups:**

1. **Merge two samplers:** Let the sides have read $a$ and $b$ arrivals. Take the left symbol with chance $a/(a+b)$ and the right one otherwise. A left arrival ends with chance $\frac{1}{a}\cdot\frac{a}{a+b}=\frac{1}{a+b}$, and the right side works the same way. The new count is $a+b$, so the merged sampler can continue to read. A fair coin between the two sides is wrong unless $a=b$.
2. **Proof of equal chances:** Use the induction above. A direct product also works. Arrival $i$ is kept at step $i$ and then survives every later step, so its chance is $\frac{1}{i}\cdot\frac{i}{i+1}\cdots\frac{n-1}{n}=\frac{1}{n}$.
3. **Fewer random draws:** Draw the position of the next replacement directly. After $n$ arrivals, let $M$ be the position of the next arrival that replaces the kept one. Then $P(M>m)=\prod_{i=n+1}^{m}\frac{i-1}{i}=\frac{n}{m}$ for $m \ge n$. With $U$ uniform on $(0,1]$, set $M=\lfloor n/U\rfloor+1$ and ignore everything before it. Arrival $i$ causes a replacement with chance $1/i$, so the expected number of replacements is $1+\frac12+\dots+\frac1n\approx\ln n+0.58$. That is about 14 draws for a million arrivals. Two warnings apply. Python's `random()` can return 0, so use `1 - random()`. Floating-point rounding also makes the chances slightly inexact. The stream must still be counted, so time stays $O(n)$ unless the source can skip ahead.
4. **Merge two group samplers:** The merged group should look like $k$ draws without replacement from all $a+b$ arrivals. Repeat $k$ times, or until both sides are used up. Pick the left side with chance $a/(a+b)$, take a random unused member of its group, and lower $a$ by 1. The right side works the same way with $b$. A side can never run out of members early, because a group shorter than $k$ holds every arrival of its side.
5. **Only the last $W$ arrivals:** The base method fails here, because the kept symbol can leave the window and nothing is ready to replace it. Give each arrival an independent random number, and answer with the largest number in the window. Each arrival in the window is equally likely to hold it. Store only the arrivals whose number is larger than every later number, in a double-ended queue. That is the sliding-window maximum pattern. The $j$-th newest arrival is stored with chance $1/j$, so the expected size is about $\ln W+0.58$. Each `add` takes amortized $O(1)$ time.
6. **Equal chance for each different symbol:** Give each symbol a hash from a randomly seeded function, and keep the symbol with the smallest hash. Repeats have the same hash, so they change nothing. Memory stays at one symbol. The result is uniform if the hash behaves like an independent random number for each symbol, and a real hash only approximates that. A set of seen symbols gives the exact answer, but memory then grows with the number of different symbols.
7. **Weighted group:** Give each arrival the key $U^{1/w}$ with $U$ uniform on $(0,1)$, and keep the $k$ largest keys in a min-heap. This matches drawing $k$ symbols one after another, each time in proportion to the remaining weights. Each `add` takes $O(\log k)$ time. In code, compare $\ln(U)/w$, because the power can round to 1 for large weights.
8. **Testing a random function:** First make the randomness an input. For small streams, replay the code for every possible result of every draw, and add up exact fractions. The test file does this, so its small tests do not depend on luck. For long streams, use a fixed seed and a chi-square test on the counts. Looking at one run proves nothing.
9. **Removal from the stream:** Not with a few stored symbols, if `current()` must still be right after every removal. Suppose the arrivals are $n$ different symbols. Ask for the current symbol, remove it, and ask again. A correct sampler names a symbol that is still present each time. After $n$ rounds it has listed every symbol, so its saved state must have held the whole set. Memory therefore has to grow with $n$, and the right tool is the stored set of c049 (or c009 with weights). A weaker version keeps a group of $k$ and drops removed members. The rest is still a uniform sample if the removals do not depend on the answers. The group can run empty, and new arrivals after a removal need extra care.

**Pitfalls:**

- Counting after the draw gives the wrong chance. The counter must already include the new arrival.
- Replacing with chance $1/2$ every time favors recent symbols. The last arrival would then have chance $1/2$ for any length.
- `random() < 1 / n` is only close to $1/n$, because floats are rounded. `randrange(n) == 0` is exact for a uniform generator.
- In C or C++, `rand() % n` is biased when $n$ does not divide the size of the generator's range. Use `std::uniform_int_distribution`.
- Using `None` as the sign of an empty sampler breaks when `None` is a real symbol. Test the counter.
- In the group variant, a second independent draw for the slot also works. Reusing the first draw needs `slot < k`, and `slot <= k` causes an index error.
- Answers at different times are linked. Ten calls to `current()` do not give ten independent samples. For that, run ten samplers with independent draws.

**How to say it in the interview:**

1. "I will confirm the rules first. I keep one symbol, each arrival counts once with no weight, and someone may ask at any time. Unlike the earlier steps, I cannot store the set."
2. "Saving everything is easy and correct, but memory grows with the stream. Counting first needs a second pass, and a live feed does not allow one."
3. "I will keep one symbol and a count. When arrival $n$ comes, I replace the kept symbol with chance $1/n$."
4. "Here is the proof. The new one has $1/n$. An old one had $1/(n-1)$ and survives with chance $(n-1)/n$, which gives $1/n$."
5. "Each arrival takes constant time, and I store one symbol and a counter. I use an integer draw so that the chance is exact."
6. "This extends to a group of $k$, to weights, and to merging samplers from two machines. I test it by replaying every possible draw on short streams."
