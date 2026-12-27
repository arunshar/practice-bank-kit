# n017: Solution

**What is reported and what is mine:** The four parts and the coin method come from the source. The source does not show the faulty routine or the formula. The routines, the distribution and every number below are mine.

**Clarifying questions:**

- What does the coin return, and are its calls independent with a fixed p?
- What should I do when both flips are equal? I assume that I drop the pair and flip again.
- Does the range 1 to n include both ends?
- In Part 3, what is one trial, and which number do I average?
- In Part 4, do you want real speed on this machine, or the correct threaded design? Does each thread get its own coin?

**Brute force:**

- **Part 2:** Make n fair flips. If exactly one is heads, return its position. Otherwise, start again. The result is uniform, but a round succeeds with probability $n/2^n$. The mean cost is $n \cdot 2^n / n = 2^n$ fair flips, so this works only for small n.
- **Part 3:** The practice distribution is small enough to add up exactly. For each K from 1 to n and each count h, add $\frac{1}{n}\binom{K}{h}2^{-K} \cdot \text{formula}(h)$. This takes $O(n^2)$ terms. The tests use it as the reference answer.

**Optimal approach:**

1. **Fair flip:** The results (heads, tails) and (tails, heads) both have probability $p(1-p)$. Keep those two and drop equal pairs. The interviewer gives you this method, so write it and move on. The source reports that candidates lost more than ten minutes on a proof that nobody asked for.
2. **Uniform integer:** Take the smallest k with $2^k \ge n$. Build a value from k fair flips, so all $2^k$ values are equally likely. If the value is below n, return value + 1. Otherwise, throw away all k flips and draw again. The key insight is that a rejected draw must disappear completely, because any reuse gives some results extra weight.
3. **Estimate:** Write one function for one trial. Then loop, add up `formula(X)` and divide by the number of trials.
4. **Several workers:** Split the trials into nearly equal shares. Each worker has its own coin and its own subtotal. The main thread adds the subtotals and divides once by the total number of trials.

**The bug in routine_a:** The last line wraps large values around with `% n`. For n = 3 the routine makes 2 flips, so the values 0, 1, 2, 3 each have probability 1/4. The value 3 wraps to 0, so the results 1, 2, 3 have probabilities 1/2, 1/4, 1/4. For n = 6 it makes 3 flips, and the values 6 and 7 wrap around. Results 1 and 2 then have probability 2/8 each, and the other four have 1/8 each. The fix is to redraw when the value is n or more. The fault does not show when n is a power of two, so a check with n = 4 passes. Trace n = 3 on paper instead.

**Why it is optimal:**

- **No fixed limit on coin calls exists for n of at least 2:** Suppose a method always stops within m calls. As p goes to 1, the sequence of all heads has a probability that goes to 1. The method returns one fixed result for that sequence, so the probability of that result also goes to 1. It must stay at 1/n for every p, which is a contradiction. The same argument with n = 2 covers `fair_flip`.
- **The number of fair flips has the right order:** Draw a method that uses only fair flips as a binary tree, where each flip picks a branch and each leaf holds a result. The mean number of flips is the mean depth of a leaf, and it is at least the entropy of the leaves. Results with probability 1/n each have entropy $\log_2 n$, so the method needs at least $\log_2 n$ fair flips on average. The method here uses fewer than $2k$ on average, where $k = \lceil \log_2 n \rceil$. It is within a constant factor for n of at least 2, and I do not claim that it is the exact minimum.
- **The loop is linear in the trials:** An average of T simulated results needs T simulations. With w workers the time can drop by a factor of at most w, because the total work stays the same.
- **Simulation is not the best way to get this number:** The exact sum above is better for the practice formula. Simulation is what the interviewer asks for, and it still works when no short sum is available.

**Complexity:**

| Piece | Mean cost |
|---|---|
| `fair_flip` | $\frac{1}{p(1-p)}$ coin calls, which is 4 at p = 1/2 |
| `uniform_1_to_n` | $k \cdot 2^k / n < 2k$ fair flips |
| One trial | $\frac{n+1}{2} + k \cdot 2^k / n$ fair flips |
| T trials | T times one trial, with O(1) extra memory for fixed-size numbers |
| w parallel workers | the same total work, plus O(w) memory |

For n = 6, one trial takes 3.5 + 4 = 7.5 fair flips on average. At p = 0.3 that is 7.5 / 0.21, or about 36 coin calls.

**Variants:**

1. **More routines to read:** `routine_b` adds up n - 1 fair flips, so middle results are too likely. It is correct for n = 1 and n = 2. For n = 3 the probabilities are 1/4, 1/2, 1/4, so n = 3 is the smallest n that fails. `routine_c` tests `value <= n` where it needs `value < n`, so it can return n + 1. It fails even at n = 1, where it returns 1 or 2. For n = 6, a draw of 6 returns 7. Its width `n.bit_length()` is only wasteful. The rejection step keeps the result fair with any width that is large enough.
2. **Estimate pi:** Pick a random row a and column b from 1 to g. The center of the cell is $\left(\frac{2a-1}{2g}, \frac{2b-1}{2g}\right)$. It lies in the quarter circle when $(2a-1)^2 + (2b-1)^2 \le (2g)^2$, and integers avoid rounding. The two sides are never equal. The left side is a sum of two odd squares, so it leaves remainder 2 when divided by 4, while the right side leaves 0. The grid adds an error that more trials do not remove. With g = 2 the target is exactly 3, and with g = 256 it is 3.14166.
3. **Report the error:** `estimate_with_error` updates the mean and the sum of squared distances after each trial (Welford's method). It needs no list of results. To combine workers, each one also returns its count and its sum of squared distances, and there is a standard formula to merge them.
4. **Processes in place of threads:** Pass `ProcessPoolExecutor` as `make_executor`. The formula and `make_coin` must then be functions at the top level of a module, because the pool sends them to other processes by name. A lambda does not work. The worker builds its coin itself, so no coin has to be sent. On macOS and Windows the calling script also needs the `if __name__ == "__main__":` guard.

**Follow-ups:**

1. **How many coin calls does a fair flip need?** A pair is useful with probability $2p(1-p)$, so the mean is $\frac{2}{2p(1-p)} = \frac{1}{p(1-p)}$ calls. That is 4 at p = 1/2 and about 101 at p = 0.01. If the coin is slow, the dropped pairs still hold some randomness, and more advanced methods recover part of it.
2. **Can there be a fixed limit?** No exact method has one, by the first proof above. If a hard time limit matters more, stop after R pairs and return a fallback side. The error is then at most half of the chance of reaching the fallback, which is $(1 - 2p(1-p))^R$.
3. **How many trials do I need?** The standard error is $\sigma/\sqrt{T}$, so half the error costs four times the trials. For a 95 percent interval of half-width e, use $T \approx (1.96\,\sigma/e)^2$. For the mean of X with n = 6, $\sigma^2 = 14/3 - 49/16 \approx 1.604$. A half-width of 0.01 needs about 61,600 trials. In practice, estimate $\sigma$ from a short first run.
4. **Do Python threads make it faster?** They do not help much on the standard build of CPython. The global interpreter lock lets one thread run Python bytecode at a time, and this loop is pure Python. I ran 400,000 trials with n = 6 on a 14-core machine with Python 3.14.6, three times per version in each of two sessions. The timings were noisy. The threaded version was a little slower than the serial one in one session (3.7 to 4.0 seconds against 3.3 to 3.5) and a little faster in another (3.5 to 3.7 against 4.4 to 5.7). Four processes took 1.1 to 1.3 seconds in the second session. Threads do help when the coin waits for a network or a device, when the work runs in native code that releases the lock, on a free-threaded Python build, or in a language such as C++ or Java.
5. **What goes wrong with shared state?** `total += value` reads, adds and writes in separate steps, so two threads can lose an update. A lock around it is correct, but every trial then waits for the lock. A shared coin must be safe to call from several threads. Even then, the order of its calls depends on timing, so a seeded run no longer repeats. One coin and one subtotal per worker avoid both problems. Give the workers different seeds, because equal seeds repeat the same trials and add no information.
6. **How do I test random code?** I use three kinds of tests. A scripted coin checks exact answers and the number of calls. For small n, a search over all short coin sequences gives exact probabilities as fractions, so a bias shows without any sampling. A seeded run checks counts and averages against exact values with a limit of five standard errors. The source also advises a plot of the counts, which shows an uneven result at a glance.
7. **What if the coin is broken?** The loop does not end. In production I would limit the number of equal pairs in a row and raise an error that names the coin. At p = 1/2, 100 equal pairs in a row have probability $2^{-100}$. The limit must be larger for a very unfair coin.

**Pitfalls:**

- Do not spend the round on why Part 1 is fair. The interviewer wants the code.
- Do not slide the window by one flip after an equal pair. In the sequence 1, 1, 0 the second flip belongs to the dropped pair.
- Do not keep part of a rejected draw in `uniform_1_to_n`. Set the value back to 0.
- Do not test the bug hunt only with powers of two.
- Do not average the averages of the workers. That is wrong when the shares differ in size.
- Do not lose the remainder when trials is not divisible by workers.
- Do not promise a speedup from Python threads before you name the interpreter lock.
- Keep Parts 1 and 3 short, because Part 4 needs the time.

**How to say it in the interview:**

1. "Let me repeat the goal of this part, so that I build the right thing." Do this at the start of each part.
2. "I flip in pairs, keep the two mixed results, and drop equal pairs." Write `fair_flip` and check it with one scripted sequence.
3. "I will trace this routine with n = 3. It makes four equally likely values, and two of them land on 1. I will redraw when the value is out of range."
4. "One trial is one function. The estimate is a loop that adds the formula and divides by the number of trials." Mention that the error falls as $1/\sqrt{T}$.
5. "Each worker gets its own coin, its own share and its own subtotal. I add the subtotals and divide once, so I need no lock."
6. "In standard Python the interpreter lock stops threads from speeding up this loop. The same design runs in a process pool, and I would measure both."
