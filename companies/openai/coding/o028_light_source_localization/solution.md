# o028 solution: light source sampling and maximum-likelihood localization

**Clarifying questions:**

1. Is the angle uniform, and over which range? I assume uniform on $(-\pi/2, \pi/2)$ from straight down.
2. Is the plane the line $y = 0$, and does the detector cover all of it?
3. Is the height $p_y$ known? This matters a lot, because the two versions behave differently.
4. Can I use NumPy or SciPy, or do you want the optimizer by hand?
5. How many hits are there, and can some of them be noise?
6. What should count as a match between my histogram and the PDF? I suggest the largest CDF gap, with a limit that depends on the number of hits.

**Brute force:** Evaluate the log-likelihood on a grid of $G \times G$ candidate positions and keep the best. This costs $O(nG^2)$ time, and its accuracy is one grid cell. The far hits make the range of the grid hard to choose. It is still a good first check of a faster method, and the tests use a zooming version of it. Part 3 asks for this grid step on its own, as `best_grid_source`.

**Optimal approach:**

*Part 1.* A photon at angle $\theta$ moves sideways by $p_y \tan\theta$ while it falls by $p_y$. So $x = p_x + p_y \tan\theta$. Draw $u$ uniform on $(0, 1)$, set $\theta = \pi(u - \tfrac12)$, and return $x$. This is inverse transform sampling.

*Part 2.* The CDF is $F(x) = \tfrac12 + \tfrac1\pi \arctan\frac{x - p_x}{p_y}$. For bins, compare the observed fraction with $F(e_{k+1}) - F(e_k)$. The first and last bins must reach to infinity, because the tails are heavy. For a check without bins, sort the hits and take the largest gap between the step function and $F$. That number is the Kolmogorov–Smirnov statistic.

To judge the match, compare this gap with $1.63/\sqrt n$. Random hits from the right source exceed that limit in only about 1% of samples when $n$ is large, so a larger gap points to a real mismatch.

*Part 3.* We now know the hits and not the source. Turn the PDF around: fix the hits, and read the product of their densities as a score for a candidate position. The best candidate has the highest score. Add logarithms, because the product itself underflows. This step needs the idea that the inversion is a likelihood maximization. The source says that one candidate needed a hint to see it. `best_grid_source` scores every pair in the given lists.

*Part 4.* The hits follow a Cauchy distribution with location $p_x$ and scale $p_y$. With $m = p_x$ and $s = p_y$, the log-likelihood is

$$L(m, s) = n \ln s - \sum_i \ln\!\left(s^2 + (x_i - m)^2\right) - n \ln \pi$$

The key insight has a geometric meaning. For a guess $(m, s)$, compute the angle $\varphi_i = \arctan\frac{x_i - m}{s}$ at which each photon would have left. Setting both derivatives of $L$ to zero gives

$$\sum_i \sin 2\varphi_i = 0, \qquad \sum_i \cos 2\varphi_i = 0$$

So the best source is the point from which the doubled angles balance.

A short loop finds it. Weight every hit by its current density. Then replace $m$ with the weighted mean and $s$ with the weighted standard deviation:

$$w_i = \frac{1}{s^2 + (x_i - m)^2}, \qquad m' = \frac{\sum w_i x_i}{\sum w_i}, \qquad s'^2 = \frac{\sum w_i (x_i - m')^2}{\sum w_i}$$

Far hits get tiny weights, so outliers do little harm. This is the shortest version to write in the interview. If you do not remember it, use the grid and then the simple optimizer of variant 1, which needs no derivatives.

```python
def estimate_source_short(hits, rounds=200):
    xs = sorted(hits)
    m = xs[len(xs) // 2]                                   # median
    s = sorted(abs(x - m) for x in xs)[len(xs) // 2]       # median distance
    for _ in range(rounds):
        w = [1 / (s * s + (x - m) ** 2) for x in xs]
        total = sum(w)
        m = sum(a * x for a, x in zip(w, xs)) / total
        s = (sum(a * (x - m) ** 2 for a, x in zip(w, xs)) / total) ** 0.5
    return m, s
```

`solution.py` uses the same step as a safety net and adds a Newton step. The Newton step is used only when its likelihood is at least as high, up to rounding. For many random hits the short loop roughly halves its error in each round. It becomes very slow when the hits form two tight groups of equal size. In my run on `[0, 0.01, 1, 1.02]` it needed about 100,000 rounds until the change per round fell below $10^{-13}$, and the Newton version needed 4.

**Why it is optimal:** Three facts together show that the loop finds the global maximum.

1. *A step never lowers the likelihood.* Write $q_i(m, s) = (s^2 + (x_i - m)^2)/s$, so that $L = -\sum \ln q_i$ plus a constant. Since $\ln q \le \ln q_0 + q/q_0 - 1$, we get a lower bound on $L$ that touches it at the current guess. Its maximum over $(m, s)$ is exactly the weighted mean and the weighted standard deviation.
2. *There is only one stationary point.* On the vertical line $m = c$ with $s = e^t$, each term is $\ln q_i = \ln((x_i - c)^2 e^{-t} + e^t)$. This is a log of a sum of exponentials, so it is convex in $t$, and it is strictly convex when $x_i \ne c$. Any two points above the plane lie on one vertical line or on one half circle centered on the plane. A map $z \mapsto \frac{az + b}{cz + d}$ with real coefficients and $ad - bc = 1$ turns such a half circle into a vertical line, and it changes each $q_i$ only by a constant factor. So $-L$ is convex along all of these curves. The convexity is strict when there are at least three distinct hits. Therefore a stationary point is the unique global maximum.
3. *A maximum exists when no position holds half of the hits.* For two distinct hits, $q_i q_j \ge (x_i - x_j)^2$ at every point above the plane. Suppose the guess moves toward a point $(x_0, 0)$ on the plane, and $k < n/2$ hits sit at $x_0$. Pair each of them with a hit somewhere else, so each pair is bounded from below. At least one hit away from $x_0$ is left over, and its $q_i$ grows without limit. So $L$ falls to $-\infty$. When the guess moves far away, every $q_i$ grows without limit, and $L$ falls to $-\infty$ again.

By fact 3 the guesses stay in a closed bounded region above the plane. By fact 1 every limit point is a stationary point, and by fact 2 there is only one. The Newton steps keep this argument valid, because they are used only when they do at least as well as the safe step.

The failing cases are also real. If $k > n/2$, then $L$ goes to infinity as the source moves down onto the shared position. For exactly two distinct hits, every point on the half circle over them has the same likelihood. If exactly half of the hits coincide and the others are not all equal, the upper limit is approached at the plane but never reached.

For the cost, every hit must be read, because a change in any single hit can change the answer. So $\Omega(n)$ time is needed, and each round costs $O(n)$.

**Complexity:**

| Function | Time | Extra space |
|---|---|---|
| `sample_hits` | $O(n)$ expected | $O(n)$ |
| `compare_bins` with $b$ edges | $O(b + n \log b)$ | $O(b)$ |
| `max_cdf_gap` | $O(n \log n)$ | $O(n)$ |
| `log_likelihood` | $O(n)$ | $O(1)$ |
| `best_grid_source` with $G$ pairs | $O(nG)$ | $O(1)$ |
| `estimate_source` with $r$ rounds | $O(n \log n + rn)$ | $O(n)$ |
| `improve_source` with $t$ rounds | $O(tn)$ | $O(n)$ |
| `estimate_px_known_height` with $c$ cells | $O(n \log n + cn + c \log c)$ | $O(n + c)$ |

In my runs on 20,000 small random samples, $r$ was 11 or less, and it was 3 for 100,000 hits. The code gives up after 1,000 rounds. For `improve_source` I started from a grid on 200 random samples of 10 to 500 hits. It needed at most 50 rounds, and its largest error was about $1.1 \cdot 10^{-6}$ times the height.

**Variants:**

*1. Start from a guess.* `improve_source` is the simple optimizer that the source suggests after a grid search. From the current point it tries four moves: left, right, lower and higher. A sideways move is a share of the current height, and a height move is a factor, so the height stays positive. It takes the best move if the likelihood rises, and it halves the step if no move helps. It stops when the step is at most $10^{-6}$. With both coordinates unknown there is only one peak, as shown above, so a bad start costs rounds and does not lead to a wrong peak. When the hits form two very tight groups, the peak is a long narrow ridge, and the answer is less accurate.

*2. Known height.* This version looks easier, but it is not. The likelihood in $p_x$ alone can have many peaks. For hits at $-a$ and $a$ with $a > p_y$, there are two equal peaks at $\pm\sqrt{a^2 - p_y^2}$, and the middle is a low point. So one hill climb is not safe.

The code uses branch and bound. It starts with the interval from the smallest hit to the largest hit, which contains every maximum. For each cell it computes an upper bound on the log-likelihood in two ways and keeps the smaller one:

- Every hit is moved as close to the cell as possible.
- A Taylor bound uses the slope at the middle. With heights scaled to 1, the second derivative of $-\ln(1 + d^2)$ is at most $1/4$.

It splits the cell with the highest bound until no cell can beat the best value by more than 1e-9. This proves the result up to rounding, and a hill climb from random starts would not. In an interview, I would first offer the simple version: score every hit as a candidate, climb from the best few, and say that this is a heuristic.

**Follow-ups:**

1. *Derive the density.* The angle has density $1/\pi$. From $\theta = \arctan\frac{x - p_x}{p_y}$ we get $\frac{d\theta}{dx} = \frac{p_y}{(x - p_x)^2 + p_y^2}$. The product of the two is $f(x)$.
2. *Why not the average?* A Cauchy distribution has no mean. The average of $n$ hits has the same Cauchy distribution as a single hit, so more data does not help. The median works, and half of the distance between the quartiles estimates $p_y$. Both make good starting points.
3. *Accuracy.* The Fisher information per hit is $\frac{1}{2p_y^2}$ for $p_x$ and also for $p_y$, and the cross term is zero. For large $n$ the standard error of each is about $p_y\sqrt{2/n}$. In a simulation with 1,000 runs of $n = 200$, I measured $n$ times the mean squared error as 2.01 and 2.06 for $p_y = 1$. The theory says 2. The median has $\pi^2/4 \approx 2.47$ in place of 2.
4. *Agreement with the theory.* If the source is known, the hits fail the check at the 1% level when the CDF gap is above about $1.63/\sqrt n$. This is a large-sample value. If the source was estimated from the same hits, the gap is smaller on average, so that limit is wrong. In that case, simulate from the fitted source, fit again each time, and compare the gaps. A chi-squared test on the bins also works when each expected count is about 5 or more.
5. *A finite detector.* Divide the density by the probability of the window, so the log-likelihood gains the term $-n \ln(F(b) - F(a))$. The balance rule and the uniqueness proof no longer apply. Use a numerical optimizer on $(p_x, \ln p_y)$ with several starts. If the number of lost photons is known, add that count times $\ln(1 - F(b) + F(a))$ instead of dividing.
6. *A two-dimensional surface.* Take directions that are uniform over the lower half sphere, with $\rho$ the distance on the surface from the point under the source. The density is $\frac{p_y}{2\pi(\rho^2 + p_y^2)^{3/2}}$. If we integrate out one surface coordinate, the other one follows the same Cauchy density as before. So the one-dimensional solver still works on each coordinate, but it wastes some information.
7. *Noise or several sources.* Use a mixture density, for example $(1 - \varepsilon) f(x) + \varepsilon g(x)$ with a known background $g$. An EM loop fits it: compute the probability that each hit belongs to each part, multiply the weights by it, and repeat. A mixture can have several local maxima, and the likelihood is unbounded when a source sits on one hit. So use many starts and a lower limit on the height.
8. *A stream.* The Cauchy likelihood has no short summary that keeps all of the information. Keep a random sample for a first estimate. Then process each new batch with one scoring step: add $2p_y$ times the batch mean of $\sin 2\varphi$ to $p_x$, and subtract $2p_y$ times the batch mean of $\cos 2\varphi$ from $p_y$. Scale each step by the batch size over the total count so far.

**Pitfalls:**

- The formula needs $p_y \tan\theta$. Using $\sin\theta$ gives the wrong distribution.
- A histogram over the full range of the hits is useless, because a few extreme hits stretch it. Choose edges near the source and keep the two outer bins.
- Normalize by the total number of hits. Dividing by the hits inside the plotted window makes the observed values too high.
- A product of densities underflows to zero, so add logarithms.
- Testing with one sample size proves little. Plot the error against $n$ and expect it to fall like $1/\sqrt n$. The tests check that the mean squared error is near $4p_y^2/n$ for both coordinates together, at $n = 50$ and $n = 800$.
- `py` must stay positive. A generic optimizer should work on $\ln p_y$.
- Start from the median. The mean can be very far away.
- Subtract a nearby hit before the loop, or a large common offset destroys the accuracy. The code uses a hit inside the tightest half of the hits.
- Do not add up the cosines directly when half of the hits lie very close together. The terms are close to $+1$ and $-1$ and nearly cancel. For `[0, 1e-10, 1, 2]`, an earlier version of this code lost all useful digits that way and failed. The code now adds the whole numbers and the small rests separately.
- When two groups of hits are almost equal points, the position is badly determined. For `[0, 1e-6, 1, 1.000002]` the code returned $p_x = 0.333342$, and the exact value is $0.333334$. The likelihood of the two is the same up to rounding.

**How to say it in the interview:**

1. "I will take the angle as uniform over the lower half plane, so the hit is $p_x + p_y \tan\theta$. Is that the model you want, and is the height known?"
2. "Changing variables gives the density you showed, which is a Cauchy distribution. Its tails are heavy, so I will not use means anywhere."
3. "To compare, I use bins that cover the whole line, and I also check the largest gap between the two CDFs."
4. "To invert, I turn the PDF around. The hits are fixed, and the unknown is the source, so I look for the position that makes these hits most likely. I score a coarse grid first."
5. "Then I maximize the log-likelihood without a grid. The derivatives say that the doubled angles must balance around the source."
6. "My update takes the mean and the standard deviation of the hits, weighted by their current density. It never lowers the likelihood, and there is only one peak when both coordinates are unknown."
7. "I will test on simulated hits with a known source and expect an error near $p_y\sqrt{2/n}$, so it must shrink as I add hits. I also check $-1, 0, 1$, where the answer is $(0, 1/\sqrt 3)$."

**Practice plan:** The source gives two timed drills. In the first 15 minutes, write the sampler, draw the histogram against the density and put a number on the mismatch. In the next 20 minutes, simulate hits from a known source and recover it with a grid search and then a simple optimizer. Repeat with more hits and check that the estimate converges. The mix of geometry and probability can feel unfamiliar to someone who has practiced only model code.
