# m079: Implement beam search, solution

Only the title came from the source, so this solution answers the standard form that `question.md` states.

**Clarifying questions:**

- Does the scorer return log probabilities or raw logits? I assume log probabilities, and logits would need a log-softmax first.
- Does a finished sequence keep its place in the beam? I let it use a place only in the step where it finishes.
- Does `max_length` include the end token and the prompt? I include the end token and exclude the prompt.
- What should I return when nothing finishes? I return the best unfinished sequence and mark it.
- Is the final score normalized by length? The base version uses the plain sum.
- Can the model score several prefixes in one call? If it can, I make one call per step.

**Brute force:** Score every sequence that ends within $L$ tokens and take the best. With vocabulary size $V$ there are $\sum_{t=1}^{L}(V-1)^{t-1}$ such sequences, so the time grows as $O(V^{L})$. This finds the true best sequence, but it is only practical for tiny inputs. The tests use it as a check.

**Optimal approach:** The key insight is that all live sequences have the same length, so their totals can be compared directly, and a few of them are enough to continue.

1. Keep a list of live sequences with their totals. It starts with the empty sequence at total 0.
2. Get one row of $V$ log probabilities for each live sequence.
3. Stream all candidates `(-(total + value), parent index, token)` through a heap of size $B$ and keep the best $B$.
4. Move the kept candidates that end in the end token to the finished list. The others become the new live list.
5. Stop when no live sequence can beat the best finished one, when the live list is empty, or at length $L$.

The code keeps the live list in lexicographic order. The pair (parent index, token) then sorts exactly like the full token tuple, so ties are resolved without building a tuple for each of the $B \cdot V$ candidates.

**Why it is optimal:** Two separate claims need care here.

- **Result quality:** Beam search is a heuristic, so it can miss the most probable sequence. The first example shows this for width 1. It is exact when nothing is pruned. Step $t$ has at most $V(V-1)^{t-1}$ candidates, so for $V \ge 2$ a width of $V(V-1)^{L-1}$ is enough.
- **Selection work:** Given the search rules, a step with $m$ live sequences must read all $mV$ entries in the worst case. Suppose that all live totals are equal and every entry is $-1$. An unread entry could be 0, which would make it the largest one, and the kept set would be wrong. The heap adds at most a factor of $\log B$ to that bound. Quickselect removes the factor on average. Unequal totals can allow a shortcut. An extension never scores above its parent, so a parent whose total is below the $B$-th best extension found so far needs no model call. The code leaves this out, because a batched model scores all parents in one call anyway.
- **Early stop:** Every log probability is at most 0, so a total never rises. If the best finished total is strictly greater than every live total, no descendant can win. On an exact tie the search continues, because a descendant could win on the tie rule.

**Complexity:** Let $B$ be the width, $V$ the vocabulary size and $L$ the maximum length.

- **Model calls:** There are at most $1 + B(L-1)$ prefix evaluations, or $L$ batched calls.
- **Time outside the model:** It is $O(L \cdot B V \log B)$ for selection in the worst case. Building the prefix tuples adds $O(B L \cdot (L + P))$ for a prompt of length $P$.
- **Space:** It is $O(BV)$ for the rows of one step plus $O(B(L + P))$ for the live tokens and the prefixes that are passed to the model. The top-$n$ version also stores $O(nL)$ finished tokens, and it sorts its list of at most $n + B$ finished sequences again at each step.

**Variants:**

- **Length normalization:** Within one step all candidates have the same length, so the cut does not change. Only the final ranking and the stop test change. The score is $s / \ell^{\alpha}$ for total $s$ and length $\ell$. The code handles the base problem as the case $\alpha = 0$.
- **Top n results:** Keep the $n$ best finished sequences. Stop when the $n$-th best is strictly better than the bound for every live sequence. The result can hold fewer than $n$ entries.
- **Batched model:** The search already collects all live prefixes before it scores them, so it makes one call per step. The single-prefix version is a thin wrapper around it.

**Follow-ups:**

1. **Does it return the most probable sequence?** It does not promise that. A prefix with a low total can be cut although its continuation is excellent. It is exact when the width is large enough that no candidate is cut. A wider beam finds a total at least as good in many cases, but I would not claim that for every input. In translation, wider beams have also produced worse text under the plain sum, because the sum favors short outputs.
2. **Why add logs?** A product of many small probabilities underflows to 0 in floating point. For example, 200 tokens at $e^{-10}$ give $e^{-2000}$, which a 64-bit float cannot hold. The logarithm is increasing, so the order of sequences stays the same.
3. **When may it stop?** With plain sums, stop when the best finished total is above every live total. With normalization, a live total $s \le 0$ can reach at most $s / L^{\alpha}$, because the total cannot rise and the length cannot pass $L$. Stop when the best finished score is above that bound for the best live total. The common shortcut that stops once $B$ sequences have finished is cheaper, but it can miss a better one.
4. **How does selection run on a GPU?** Hold the totals as a vector of size $B$ and the log probabilities as a $B \times V$ matrix. Add them by broadcasting, flatten to $BV$ and call `topk`. The parent is `index // V` and the token is `index % V`. Asking for $2B$ entries is common in designs where finished sequences do not use a place. If each prefix has one end token, those $2B$ entries hold at least $B$ unfinished ones whenever that many exist.
5. **How is the cache reused?** Each kept sequence has a parent index. Reorder the cache along the beam dimension with that index, then feed only the new token. Copying the whole cache at each step is costly, so a better design shares blocks of the common prefix by reference count and copies a block only on a write. The prompt is processed once and shared by all beams.
6. **When is sampling better?** Beam search suits tasks with a narrow set of right answers, such as translation or speech recognition. Open-ended writing often becomes dull and repetitive under it, so temperature or nucleus sampling usually fits better. Beam search also keeps $B$ caches per request, and it makes token streaming hard because the leading sequence can change.
7. **How do I get more variety?** Diverse beam search splits the beam into groups and penalizes tokens that earlier groups chose at the same step. Other options are a cap on children per parent, a block on repeated n-grams, or sampling several outputs and reranking them.

**Pitfalls:**

- Extending a finished sequence gives text after the end token.
- Comparing the best finished sequence with live ones by `>=` breaks the tie rule.
- Using the plain-sum stop test with length normalization stops too early. The bound must divide by $L^{\alpha}$.
- Taking the top $B$ over the whole step differs from taking the top token of each parent. The second method never lets one strong parent keep two children.
- A negative end token would silently read from the end of a Python list, so the code rejects it.
- Reading the end token at `max_length` is easy to lose with an off-by-one loop.
- Some models return tiny positive log probabilities from rounding. This code rejects them, so clamp them to 0 in the scorer.

**How to say it in the interview:**

1. "I will confirm the scorer interface, what the length limit counts, and what to return when nothing finishes."
2. "Greedy search keeps one prefix and can fall into a trap. Exhaustive search is exponential. Beam search keeps the best $B$ prefixes, and it is a heuristic."
3. "At each step I add each live total to its row, take the best $B$ over all parents and tokens, and split the kept ones into finished and live."
4. "I stop early when the best finished total is strictly above every live total, because log probabilities only lower a total."
5. "The cost is $O(LBV \log B)$ plus the model calls, and I batch the calls so there is one per step."
6. "I will trace the example where width 1 returns 0.24 and width 2 returns 0.36, and then add length normalization."
