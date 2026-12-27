# s008: Greedy and beam search decoding for a language model stub, solution

The answer is adapted from the meta bank (m079). The rules differ here: greedy comes first, a finished beam keeps competing for its place, and the whole ranked pool is returned.

**Clarifying questions:**

- Does the function return log probabilities or raw logits? The name says logits, but the statement says log probabilities. Raw logits would need a log-softmax first.
- Does the result include EOS and the prompt? I include EOS and exclude the prompt.
- Does a finished beam still use one of the K places? Yes, it stays in the pool and competes.
- Does the final ranking prefer finished beams? I rank by score alone.
- How are ties broken? I take the smaller token id, and for whole beams the smaller token tuple.

**Brute force:** Score every sequence that ends within $L$ tokens and sort them. With vocabulary size $V$, there are $(V-1)^{t-1}$ sequences that finish at length $t$, plus $(V-1)^{L}$ unfinished ones. The time therefore grows as $O(V^{L})$. The tests use this as a check on tiny inputs.

**Optimal approach:** Write greedy first, because it is a short loop: call the model, take the largest entry, append it, and stop at EOS or at the length limit. Beam search generalizes that loop. The key insight is that the pool of K beams is all the state you need, and a finished beam is simply a candidate that passes through unchanged.

1. Start the pool with one empty beam at total 0.
2. Call the model once for each unfinished beam. If no beam is unfinished, stop.
3. Generate candidates. A finished beam gives itself, and an unfinished beam gives one candidate for each possible token with total `log_prob + value`.
4. Push each candidate into a min-heap and pop the worst one when the heap holds more than K. The heap then holds the best K of the step.
5. Build the new pool from the heap. After the last step, sort the pool by score.

The candidate is a small triple (score, parent index, token). The code keeps the pool in lexicographic order, and no beam in the pool is a prefix of another one. The pair (parent index, token) therefore sorts like the full token tuple, so ties need no tuple for each of the $KV$ candidates.

**Why it is optimal:**

- **Selection work:** A step with $m$ unfinished beams must read all $mV$ entries in the worst case. Suppose all totals are equal and every entry is $-1$. An unread entry could be 0, which would put it first, so skipping it could give a wrong pool. The heap adds at most a factor of $\log K$ to that bound. Quickselect removes the factor on average, but it needs all candidates in memory.
- **Model calls:** Two beams in the pool are never equal, and prefixes grow by one token per step. So one run never scores the same prefix twice.
- **Result quality:** Beam search is a heuristic, and table A shows this for width 1. It is exact when the width is so large that nothing is cut, and the tests check that case against the brute force.

**Complexity:** Let $K$ be the width, $V$ the vocabulary size, $L$ the maximum length and $P$ the prompt length.

- **Greedy:** It makes at most $L$ model calls and does $O(LV)$ other work, plus $O(L(L+P))$ to build the prefix lists.
- **Beam search:** It makes at most $1 + K(L-1)$ model calls. Selection costs $O(KV \log K)$ per step and $O(LKV \log K)$ in total. Building prefixes adds $O(KL(L+P))$.
- **Space:** It is $O(KV)$ for the rows of one step plus $O(KL)$ for the tokens. Consuming each row before the next model call would lower the first term to $O(V)$.

**Variants:**

- **Phone-screen version:** Convert each probability to a logarithm, run the same search, and return `exp(log_prob)` as the sentence probability. Probability 0 needs its own branch, because `math.log(0)` raises an error. Return `log_prob` too, because the plain number rounds to 0.0 for long sentences.
- **Length normalization:** Divide the total by $\ell^{\alpha}$ for a beam of length $\ell$. Unfinished beams in one step share a length, so their order does not change. Only the contest between finished and longer beams changes. The code handles the base problem as the case $\alpha = 0$.
- **Shared model calls:** Wrap the function with a dictionary whose key is `tuple(prefix)`, because a list cannot be a key. The wrapper returns a fresh list, so a caller cannot damage the stored row. It helps when several runs share prefixes, and it costs $O(V)$ memory per stored prefix.

**Follow-ups:**

1. **How do you correct for length?** Every token adds a value that is at most 0, so the plain sum favors short outputs. Rank by `log_prob / length ** alpha`, where $\alpha = 0$ is the plain sum and $\alpha = 1$ is the mean per token. A value such as 0.7 lies between them, and I would tune it on held-out data. I keep the raw sum in the beam and compute the normalized score from it, because adding to a value that was already divided would be wrong. One more choice is where to apply it. My code uses it at every cut. A common alternative cuts by the raw sum and uses the normalized score only in the final ranking.
2. **Why add logs?** A product of many small probabilities underflows to 0. For example, 200 tokens at $e^{-10}$ give $e^{-2000}$, which a 64-bit float cannot hold. All long beams would then tie at 0. The logarithm is increasing, so the ranking stays the same.
3. **Can the same prefix be scored twice?** One run cannot do that, as shown above. A greedy run followed by a beam run does repeat prefixes, and the wrapper handles that case.
4. **Is the result the most probable sequence?** There is no guarantee. A prefix with a low total can be cut although its continuation is excellent. A wider beam often helps, but I would not claim that it helps on every input.
5. **How does one step run on a GPU?** Hold the totals as a vector of size $K$ and the log probabilities as a $K \times V$ matrix. Add them by broadcasting, flatten and call `topk`. The parent is `index // V` and the token is `index % V`. For a finished beam, replace its row by `-inf` everywhere except 0 at EOS or a padding token, so it passes through once with an unchanged score. The model scores all beams in one batched call.
6. **How is the cache reused?** Each new beam has a parent index. Reorder the cache along the beam dimension with that index, and feed only the new token. Copying whole caches is costly, so a better design shares blocks of the common prefix by reference count and copies a block only on a write.
7. **When is sampling better?** Beam search suits tasks with a narrow set of right answers, such as translation or speech recognition. Open-ended text often becomes dull or repetitive under it, so temperature or nucleus sampling usually fits better. Beam search also makes streaming hard, because the leading beam can change after text was shown. Question s007 covers stop sequences in a stream.

**Pitfalls:**

- Extending a finished beam gives text after EOS.
- Dropping finished beams from the pool, or giving them a protected place, breaks the competition rule. Table B tests this.
- Taking the best K tokens of each beam and stopping there leaves up to $K^2$ beams. The cut is over the whole step.
- Python's `heapq` is a min-heap, so its root is the worst kept candidate. That is the entry to pop.
- A negative EOS id would silently read from the end of a Python list, so the code rejects it.
- Passing one shared prefix list to the model is risky, because the model or the next beam may change it. The code builds a new list for each call.
- Some models return tiny positive log probabilities from rounding. This code rejects them, so clamp them to 0 in the model wrapper.

**How to say it in the interview:**

1. "I will confirm that the function returns log probabilities, whether the result includes EOS, and what the length limit counts."
2. "I start with greedy: call the model, take the largest entry, and stop at EOS or the limit. That gives a working baseline in a few lines."
3. "Greedy can fall into a trap, so I keep K partial sequences. At each step I score every beam and token pair and keep the best K with a size-K heap."
4. "A finished beam is a candidate that passes through with a frozen score, so it can still lose its place to longer beams."
5. "The cost is $O(KV \log K)$ per step plus one model call per unfinished beam. I add logs to avoid underflow."
6. "I will trace the table where width 1 gives 0.24 and width 2 gives 0.36. Then I will explain dividing by length to the power alpha."
