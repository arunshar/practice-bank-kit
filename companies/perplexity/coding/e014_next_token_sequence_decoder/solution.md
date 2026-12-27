# e014: Sequence decoder that keeps the best partial sequences, solution

Only a short summary was available, so this solution answers the standard form that `question.md` states. The core search is adapted from my earlier answers to the same question for two other companies. The pair interface and the adapters are new here.

**Clarifying questions:**

- What does `next_token_fn` return? It could give probabilities, log probabilities or logits, and it could cover the whole vocabulary or only some tokens. I assume pairs of a token and a log probability.
- Does a finished sequence keep its place in the beam? In the base version it stays and competes.
- How many sequences do I return, and may unfinished ones appear? I return the whole beam, ranked by score.
- Does the result include the stop token and the start tokens? I include the first and exclude the second.
- Is the score normalized by length? The base version uses the plain sum.
- Can the model score several sequences in one call? The supplied function takes one, so I call it once per unfinished sequence.

**Brute force:** Score every sequence that ends within $L$ tokens and sort them. With vocabulary size $V$, there are $(V-1)^{t-1}$ sequences that finish at length $t$, plus $(V-1)^{L}$ unfinished ones. The time therefore grows as $O(V^{L})$. The tests use this as a check on tiny inputs.

**Optimal approach:** The key insight is that the beam of $K$ sequences is all the state you need. A finished sequence is simply a candidate that passes through a step unchanged.

1. Start the beam with one empty sequence at total 0.
2. If every sequence in the beam is finished, stop.
3. Generate the candidates. A finished sequence gives itself. An unfinished one calls the model once and gives one candidate per offered token, with total `log_prob + value`.
4. Push the candidates through a min-heap that never holds more than $K$ entries. When the heap is full, a better candidate replaces the root, which is the worst kept entry.
5. Build the next beam from the heap. After the last step, sort the beam by score.

A candidate is a small tuple with the score, the parent index, the token and the total. The code keeps the beam in lexicographic token order, and no beam entry is a prefix of another one. The pair (parent index, token) therefore sorts exactly like the full token tuple. Ties are resolved without building a token tuple for each of the $KV$ candidates.

**Why it is optimal:**

- **Selection work:** A step with $m$ unfinished sequences must read all $mV$ values in the worst case. Suppose all totals are equal and every value is $-1$. An unread value could be 0, which would put its candidate first, so skipping it could give a wrong beam. The heap adds at most a factor of $\log K$ to that bound. Quickselect removes the factor on average. It can run on a buffer of $2K$ candidates that is cut back to $K$ whenever it fills, so it does not need all $KV$ candidates in memory. For a small $K$ the heap is simpler.
- **Model calls:** Two sequences in the beam are never equal, and the unfinished ones grow by one token per step. One run therefore never scores the same sequence twice.
- **Result quality:** Beam search is a heuristic, and table A shows this for beam size 1. It is exact when the beam is so large that nothing is cut. The tests check that case against the brute force.

**Complexity:** Let $K$ be the beam size, $V$ the number of tokens offered per call, $L$ the token limit and $S$ the number of start tokens.

- **Model calls:** There are at most $1 + K(L-1)$ calls.
- **Time outside the model:** Selection costs $O(KV \log K)$ per step in the worst case and $O(LKV \log K)$ in total. Building the input lists adds $O(KL(L+S))$.
- **Space:** It is $O(V + KL + S)$. One answer of size $V$ is in use at a time, because each answer is consumed before the next call. The beam holds $O(KL)$ tokens, and one input list holds at most $S + L$ tokens.

**Variants:**

- **Finished sequences set aside:** Split the kept candidates into a finished list and a live list, and extend only the live ones. A log probability is at most 0, so a total never rises. Once the last of `num_results` finished scores is strictly above every live total, no descendant can enter the answer. The code stops there. On an exact tie it continues, because a descendant could win on the tie rule.
- **Length normalization:** Divide the total by $\ell^{\alpha}$ for a sequence of length $\ell$. Unfinished candidates in one step share a length, so their order does not change. The division matters when they compete with finished sequences and in the final ranking. The base function is the case $\alpha = 0$.
- **Probabilities:** Take the logarithm of each value. Probability 0 needs its own branch, because `math.log(0)` raises an error.
- **Logits:** The log softmax is $x_t - m - \log \sum_j e^{x_j - m}$, where $m$ is the largest logit. Subtracting $m$ first keeps `exp` from overflowing. The sum is then at least 1, so no result is above 0.

**Follow-ups:**

1. **Does it return the most probable sequence?** It does not promise that. A prefix with a low total can be cut although its continuation is excellent. In table A, beam size 1 returns 0.24 while 0.36 exists. A wider beam often finds a better total, but I would not claim that for every input.
2. **Why add logs?** A product of many small probabilities underflows to 0. For example, 200 tokens at $e^{-10}$ give $e^{-2000}$, which a 64-bit float cannot hold. The logarithm is increasing, so the order of the sequences stays the same.
3. **When can it stop early?** The base version returns the whole beam, so it stops when every kept sequence is finished. If only the best $n$ finished sequences matter, compare the $n$-th best finished score with the best live total. With normalization, a live total $s \le 0$ can reach at most $s / L^{\alpha}$, so the comparison must use that bound.
4. **What changes with a batched model?** Collect all unfinished sequences first and make one call per step. That gives at most $L$ calls, and the selection stays the same. All answers of a step are then in memory together, so the space becomes $O(KV)$.
5. **How does one step run on a GPU?** Hold the totals as a vector of size $K$ and the log probabilities as a $K \times V$ matrix. Add them by broadcasting, flatten the result and call `topk`. The parent is `index // V` and the token is `index % V`. For a finished sequence, mask its row so that one column carries the frozen score and the others hold `-inf`.
6. **How is the cache reused?** Each kept sequence has a parent index. Reorder the cache along the beam dimension with that index, and then feed only the new token. Copying the whole cache at every step is costly. A better design shares blocks of the common prefix by reference count and copies a block only when it is written.
7. **When is sampling better?** Beam search suits tasks with a narrow set of right answers, such as translation or speech recognition. Open-ended text often becomes repetitive under it, so temperature or nucleus sampling usually fits better. Streaming is also hard with a beam, because the leading sequence can change after its text was shown. Only the prefix that all kept sequences share is safe to show. An answer engine that streams would usually run one sampled or greedy sequence.
8. **Several stop tokens or a stop string?** For several stop tokens, replace the equality test with membership in a set. For a stop string, decode the new text of each sequence and search it together with the last few characters before it, because the string can cross a token border. The kept tail needs one character less than the stop string.

**Pitfalls:**

- Extending a finished sequence gives text after the stop token.
- Taking the best $K$ tokens of each parent and stopping there leaves up to $K^2$ sequences. The cut must run over all parents together.
- Taking only the single best token of each parent is also wrong, because one strong parent may deserve several children.
- An off-by-one loop can lose a stop token that arrives exactly at `max_tokens`.
- A min-heap on (score, tokens) drops the wrong entry on ties. The tie part must be reversed, because the root has to be the worst entry.
- Dividing a running score by the length again at each step corrupts normalization. Keep the raw total beside the score.
- Some models return tiny positive log probabilities from rounding. This code rejects them, so clamp them to 0 in the wrapper around the model.
- A NaN compares as false with every number, so the test `value > 0` lets it through. The code uses `not value <= 0`.

**How to say it in the interview:**

1. "I will first read the supplied code, and confirm what `next_token_fn` returns and whether finished sequences keep their place."
2. "Greedy search keeps one sequence and can fall into a trap. Exhaustive search is exponential. Beam search keeps the best $K$, and it is a heuristic."
3. "At each step, finished sequences pass through, unfinished ones are extended, and a heap of size $K$ keeps the best over all parents."
4. "I stop when everything in the beam has finished or when I reach the token limit. Then I sort by score."
5. "The cost is $O(LKV \log K)$ plus at most $1 + K(L-1)$ model calls, and a batched model would cut that to one call per step."
6. "I will trace table A, where beam size 1 returns 0.24 and beam size 2 returns 0.36. After that I can add length normalization."
