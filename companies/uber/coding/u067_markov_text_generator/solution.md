# u067: Generate text with a Markov model, solution

The source names only the topic, so this answer solves the standard form that `question.md` states.

**Clarifying questions:**

- Are the tokens words or characters, and who splits the text?
- What is the order `k`? Is it fixed when the model is created?
- What should happen at a state without a follower: stop, restart or use a shorter state?
- Does the training text come as one sequence or as many? This decides whether a state may cross a boundary.
- Must the draw follow the counts exactly, or is there a temperature?
- May I pass in a random generator, so that tests can be repeated?

**Brute force:** Keep the raw training tokens. For each new token, scan the whole text, collect every token that follows the current state, and pick one of them uniformly. With $n$ training tokens and $m$ new tokens, this costs $O(mnk)$ time and $O(n)$ memory. The tests use this scan to check the counts.

**Optimal approach:** The scan asks the same question again and again: what followed this state? One pass over the text can answer it for all states at once.

1. Slide a window of the last $k$ tokens over the text. For each next token, add one to `rows[state][token]`, where `state` is the window as a tuple.
2. To draw from a state, lay its counts side by side on a line from 0 to their sum $C$. Pick a uniform integer in $[0, C)$ and return the token whose interval holds it. A token with count $c$ owns $c$ of the $C$ integers, so its probability is exactly $c / C$.
3. Running sums of the counts mark the interval ends, and binary search finds the owner. The sums are built at the first draw from a state and are dropped when training adds to that state.
4. Append the token, slide the window, and repeat until the limit or a dead end.

There is a simpler version that I would mention first. Store the list of all followers of each state, with repeats, and call `rng.choice` on it. Repeats give the right proportions, and each draw takes constant time. It stores one entry per training position. I prefer counts because they are smaller when pairs repeat, and because temperature, smoothing and merging all need them.

**Why it is optimal:** Training must read all $n$ tokens, because a skipped token could change a count. Generation must write $m$ tokens. Any method therefore needs $\Omega(n + m)$ time. The version with follower lists reaches this bound in expected time when $k$ is a constant. The version with counts adds only the binary search, which costs $O(\log d)$ per draw for a state with $d$ different followers. An alias table would remove that factor for a frozen model.

**Complexity:** Let $n$ be the number of training tokens, $m$ the number of new tokens, and $d$ the largest number of different followers of one state. Hash table times are expected times.

| Step | Time | Memory |
|---|---|---|
| `train` | $O(nk)$ | $O(Sk + P)$ for $S$ states and $P$ different (state, token) pairs |
| First draw from a state after a change | $O(k + d)$ | $O(d)$ |
| Later draws from it | $O(k + \log d)$ | $O(1)$ |
| Draw with a temperature other than 1 | $O(k + d)$ | $O(d)$ |
| `perplexity` on $q$ tokens | $O(qk)$ | $O(q)$ |
| `FallbackMarkovModel.train` | $O(nk^2)$ | up to $k + 1$ entries per training token, each with a key of at most $k$ tokens |
| `FallbackMarkovModel` draw, sums built | $O(k^2 + \log d)$ | $O(k)$ |

Both $S$ and $P$ are at most $n$. The factor $k$ comes from building and hashing the state tuple.

**Variants:**

- **Temperature:** The weight of a follower is $c^{1/T}$. A small $T$ makes this overflow, so the code uses $\exp((\ln c - \ln c_{max}) / T)$ and then divides by the sum. The largest weight is then exactly 1. A low temperature favors the most common follower, and a high one makes all followers nearly equal. The code recomputes the weights at each draw. For a fixed temperature, I would cache them as running sums.
- **Score held-out text:** The perplexity is $\exp\left(-\frac{1}{q'} \sum \ln p_i\right)$ over the $q'$ scored tokens. The code adds logs, because the product of thousands of probabilities would round to zero. Without smoothing, one unseen pair makes the result infinite. Adding $\alpha$ to $V + 1$ slots keeps the probabilities of each state at a sum of 1.
- **No early stop:** `FallbackMarkovModel` stores the followers of every ending with 0 to $k$ tokens in one dict. A lookup starts at the longest ending and drops the oldest token until it finds a match. The empty ending has a follower as soon as one token was seen, so a trained model reaches the limit. This idea is called backoff. My version draws from the first match only. It does not discount the counts, so it is a sampler and not a smoothed language model such as Katz backoff.

**Follow-ups:**

1. **Streaming text:** `train` already reads any iterable once and keeps only a window of $k$ tokens besides the counts. Updates can mix with draws, but each update makes the running sums of one state stale. If one state with many followers is updated and drawn in turn, every draw costs $O(d)$. A Fenwick tree makes both steps $O(\log d)$. The follower list makes both constant time, and it uses more memory. If old text should matter less, I would keep counts per time bucket and drop old buckets. With several threads, I would train into a new table and swap it in, so that readers see one consistent version.
2. **Text larger than one machine:** Counts from different documents simply add up, so this is a word count job. Each worker counts (state, token) pairs in its documents and combines them locally. The pairs are then shuffled by state and summed. Splitting inside a document needs an overlap of $k$ tokens, so that no pair is lost or counted twice. To shrink the table, drop pairs below a minimum count or replace tokens with integer ids.
3. **Choosing the order:** A small $k$ gives loose text. A large $k$ gives states that were seen once, so the model copies the training text word for word. With vocabulary size $V$ there are up to $V^k$ states, and the data covers few of them. I would pick the $k$ and $\alpha$ with the lowest perplexity on a validation set, and report the result on a separate test set.
4. **Evaluation:** I would use held-out perplexity first, and compare only models that share one vocabulary. I would also measure the share of generated n-grams that appear word for word in the training text, because it shows copying. The number of different n-grams in the output shows variety. A small human rating covers fluency. For the code itself, I test the counts against a scan and check the draws against the exact shares.
5. **Sentence starts and ends:** Add $k$ start markers before each sentence and one end marker after it, then train on the padded sentence. Generation starts from the $k$ start markers and stops when it draws the end marker. The model then learns how likely a sentence is to end at each state. The plain dead-end rule cannot do this. If `cat` ends one sentence and continues in another, the plain model never stops at `cat`. The markers must be values that cannot appear as real tokens, such as private objects.
6. **Neural language model:** The count model is exact, fast to train and easy to inspect. It treats two different states as unrelated, even when they mean nearly the same thing. A neural model maps tokens to vectors, so similar contexts share what was learned, and it can use much longer contexts. It costs far more to train and serve. The generation loop is the same: get a distribution over the next token, apply a temperature, draw, append and repeat.

**Pitfalls:**

- Drawing uniformly from the different followers ignores the counts. This is the most common bug.
- Joining the state into one string merges `ab` + `c` with `a` + `bc`. A tuple keeps them apart.
- Indexing a `defaultdict` during generation creates empty rows for unseen states. Use `get`.
- Training on joined documents creates followers across a boundary that no document contains.
- `tokens[-k:]` returns the whole list when `k` is 0. This matters for the empty ending in the fallback variant.
- `bisect_left` gives the first ticket after an interval to the wrong token. The ends are exclusive, so the code needs `bisect_right`.
- Running sums that are not dropped after more training give draws from old counts.
- Recursion for the generation loop fails at about 1000 tokens in Python.

**How to say it in the interview:**

1. "I will assume that the text is already split into tokens, that the order is k, and that generation stops at a dead end. Does that match what you want?"
2. "Training is one pass with a window of the last k tokens. I count which token follows each state."
3. "To generate, I look up the current state, draw a follower in proportion to its count, append it and slide the window."
4. "The simplest draw is a random choice from a list with repeats. I will keep counts with running sums, because I can then add temperature and smoothing."
5. "Training takes O(nk) time. A draw takes O(k + log d) once the running sums exist. I pass in the random generator, so that my tests can be repeated."
6. "I will test a tiny text by hand, a dead end, a limit of zero and the shares over many draws. Next I would add a fallback to shorter states and measure perplexity on held-out text."
