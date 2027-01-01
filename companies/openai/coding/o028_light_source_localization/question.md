# o028: Light source sampling and maximum-likelihood localization

- **Kind:** coding
- **Topic:** probability and statistics
- **Roles:** Research scientist
- **Level:** not stated
- **Round:** onsite research
- **Reported month:** Nov 2026 (last asked)
- **Mentions:** 2 linked discussions, from October and November 2026
- **Difficulty and frequency:** difficulty hard, frequency low
- **Source:** a reported OpenAI interview (Nov 2026)

**What the source gave:** The full page describes four parts. Part 1 samples hits, part 2 compares them with a supplied PDF, and parts 3 and 4 both recover the source position $(p_x, p_y)$. The page says that the last part is the hardest, and its title names maximum likelihood. It gives no formula, no signatures, no examples and no word on how part 3 differs from part 4. The angle model, the formula, the signatures, the split between parts 3 and 4, the examples and the edge rules below were written for this bank.

**About the round:** The recruiter may announce ML coding, and the interviewer may then add that it includes math reasoning. You need almost no physics. One candidate got this problem soon after it first appeared and reached only part 2.

**Time targets for practice:** The source suggests 15 minutes for parts 1 and 2, and 20 minutes for parts 3 and 4.

## Problem

A point light source sits at $(p_x, p_y)$ above a flat one-dimensional plane, which is the line $y = 0$. The height $p_y$ is positive. The source sends particles down in random directions. I call them photons. Let $\theta$ be the angle of a photon from straight down, with positive angles to the right. It is uniform on $(-\pi/2, \pi/2)$. A detector records the position $x$ where each photon hits the plane.

The theoretical density of a hit is given:

$$f(x) = \frac{1}{\pi}\,\frac{p_y}{(x - p_x)^2 + p_y^2}$$

**Part 1, sample hits:**

```python
hit_position(px, py, angle) -> float
sample_hits(px, py, n, rng) -> list[float]     # rng is a random.Random
```

`hit_position` returns the landing point of one photon. `sample_hits` returns `n` independent random hits.

**Part 2, compare the hits with the theory:**

```python
hit_pdf(x, px, py) -> float
hit_cdf(x, px, py) -> float                    # P(hit <= x)
compare_bins(hits, px, py, edges) -> list[(observed_fraction, expected_probability)]
max_cdf_gap(hits, px, py) -> float
```

- `compare_bins` uses the bins $x < e_0$, then $e_0 \le x < e_1$, and so on, and last $x \ge e_m$. It returns `len(edges) + 1` pairs.
- `max_cdf_gap` returns the largest vertical distance between the observed CDF and the theoretical CDF, over all real $x$.

Then say whether the two curves match, and give a number that supports your answer.

**Part 3, compare candidate positions:** The source position is now unknown, and only the hits are given.

```python
log_likelihood(hits, px, py) -> float          # natural log of the joint density
best_grid_source(hits, px_values, py_values) -> (px, py)
```

`best_grid_source` pairs every given $p_x$ with every given $p_y$. It returns the pair under which the recorded hits are most likely.

**Part 4, locate the source:**

```python
estimate_source(hits) -> (px, py)
```

No candidates are given now. `estimate_source` returns the position with $p_y > 0$ under which the recorded hits are most likely. Check that the estimate gets closer to the true source as the number of hits grows.

## Examples

All of these examples are mine, because the source gave none. Values are rounded.

| Call | Result | What it checks |
|---|---|---|
| `hit_position(3, 2, 0)` | 3 | A photon that goes straight down lands under the source. |
| `hit_position(0, 1, pi/4)` | 1 | The photon moves right by one height. |
| `hit_pdf(0, 0, 1)` | 0.318310 | The peak is $1/\pi$. |
| `hit_cdf(1, 0, 1)` | 0.75 | Three quarters of the hits land at or left of 1. |
| `compare_bins([-3, -1, -0.5, 0, 0.5, 1, 1, 8], 0, 1, [-1, 0, 1])` | observed 0.125, 0.25, 0.25, 0.375 and expected 0.25 each | A hit on an edge goes to the bin on its right. |
| `max_cdf_gap([-1, 1], 0, 1)` | 0.25 | The gap just before a jump counts too. |
| `log_likelihood([0], 0, 1)` | -1.144730 | This is $-\ln \pi$. |
| `best_grid_source([0, 1, 2, 5], [0, 1, 2], [0.5, 1, 2])` | (1, 1) | The best of nine candidates. |
| `best_grid_source([-1, 1], [-3, 3], [1])` | (-3, 1) | A tie goes to the earlier value. |
| `estimate_source([-1, 0, 1])` | (0, 0.577350) | The height is $1/\sqrt 3$. |
| `estimate_source([0, 1, 2, 5])` | (1.25, 0.968246) | The four hits are not symmetric. |
| `estimate_source([0, 1, 2, 1000])` | (1.001001, 1.000000) | One far hit barely moves the answer. |
| `estimate_source([1, 2])` | `ValueError` | Two hits do not fix the source. |

## Constraints

- The source states no limits.
- The tests use up to 20,000 hits for the full estimate and up to 9 hits for the known-height variant.
- For `estimate_source`, the tests accept errors from 1e-9 to 1e-5 times the height, depending on the case. Cases whose expected value is itself an approximation get wider limits.
- Use the standard library only.

## Variants

The source reports no variants. Its practice advice suggests the first one, and the second one is mine:

1. **Start from a guess:** `improve_source(hits, start)` takes a first guess `(px, py)`, for example from part 3. It returns the most likely position, and it may use nothing except values of the log-likelihood. An error of 1e-5 times the height is accepted for hits that are well spread.
2. **Known height:** `estimate_px_known_height(hits, py)` returns the $p_x$ under which the hits are most likely when `py` is given. Its log-likelihood must be within 1e-9 of the best possible value.

## Follow-ups

The source reports no follow-ups. These are mine:

1. Derive the given density from the uniform angle.
2. Why not use the average of the hits as the estimate of $p_x$?
3. How accurate is the estimate with $n$ hits?
4. How do you decide whether the observed hits agree with the theory?
5. What changes if the detector only covers a window $[a, b]$?
6. What changes if the plane is a real two-dimensional surface in three-dimensional space?
7. What if a share of the hits is background noise, or if there are several sources?
8. How would you handle a stream of hits that is too long to store?

## Assumptions

- **Plane:** The plane is $y = 0$, and it has no ends.
- **Angle:** Only photons that go down are counted, and their angle is uniform on the open interval. An angle at or beyond $\pm\pi/2$ raises `ValueError`.
- **Unknowns:** Both $p_x$ and $p_y$ are unknown in parts 3 and 4. Variant 2 covers a known height.
- **Randomness:** All randomness comes from the `rng` argument. The same seed gives the same list. A negative `n` raises `ValueError`, and `n = 0` returns an empty list.
- **Bins:** A hit equal to an edge belongs to the bin on the right of that edge. The edges must be finite and strictly increasing, and at least one is needed. Otherwise the call raises `ValueError`.
- **Observed CDF:** Its value at $x$ is the fraction of hits at or left of $x$. Both sides of each jump count for the gap.
- **Ties in `best_grid_source`:** When two pairs have the same computed log-likelihood, the earlier $p_x$ wins, and then the earlier $p_y$. An empty list of values raises `ValueError`.
- **Equal hits in `estimate_source` and `improve_source`:** If one position holds half or more of the hits, no unique best source exists, and the call raises `ValueError`. This covers one hit and two hits. Repeats below half are fine.
- **Nearly equal groups in `estimate_source`:** If the hits form two very tight groups of equal size, the position is badly determined in double precision. The returned point then has a likelihood that is best up to rounding, but its position can be inaccurate. If the search cannot settle, the call raises `RuntimeError`. One very tight group with other hits spread around it is not such a case, and it must work.
- **Ties in variant 2:** Two positions can be equally good. Any position within 1e-9 of the best log-likelihood is accepted. One hit is enough here.
- **Valid numbers:** Hits and $p_x$ must be finite and at most 1e100 in size, and $p_y$ must be from 1e-100 to 1e100. An empty list of hits raises `ValueError` in every function that takes hits.
