# o028: Light source sampling and maximum-likelihood localization

- **Kind:** coding
- **Topic:** probability and statistics
- **Roles:** Research scientist
- **Level:** untagged
- **Round:** untagged
- **Reported month:** not shown
- **Mentions:** 2 linked discussions
- **Difficulty and frequency:** difficulty untagged, frequency low
- **Source:** a reported OpenAI interview (month not shown)

**What the source gave:** Only a one-sentence summary and one matching problem title were available. They give the three parts, the unknown pair $(p_x, p_y)$, the fact that the PDF is supplied, and the hint that the last part maximizes the log-likelihood. The angle model, the formula, the signatures, the examples and the edge rules below were written for this bank from the standard form of the problem.

## Problem

A point light source sits at $(p_x, p_y)$ above a flat one-dimensional plane, which is the line $y = 0$. The height $p_y$ is positive. The source sends photons down in random directions. Let $\theta$ be the angle of a photon from straight down, with positive angles to the right. It is uniform on $(-\pi/2, \pi/2)$. A detector records the position $x$ where each photon hits the plane.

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

**Part 3, locate the source:**

```python
log_likelihood(hits, px, py) -> float          # natural log of the joint density
estimate_source(hits) -> (px, py)
```

The source position is now unknown. `estimate_source` returns the position with $p_y > 0$ under which the recorded hits are most likely.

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
| `estimate_source([-1, 0, 1])` | (0, 0.577350) | The height is $1/\sqrt 3$. |
| `estimate_source([0, 1, 2, 5])` | (1.25, 0.968246) | The four hits are not symmetric. |
| `estimate_source([0, 1, 2, 1000])` | (1.001001, 1.000000) | One far hit barely moves the answer. |
| `estimate_source([1, 2])` | `ValueError` | Two hits do not fix the source. |

## Constraints

- The source states no limits.
- The tests use up to 20,000 hits for the full estimate and up to 9 hits for the known-height variant.
- The tests accept a relative error of 1e-8 on simple fixed cases. The random and nearly tied cases get wider limits, from 1e-7 to 1e-5.
- Use the standard library only.

## Variants

The source reports no variants. This one is mine, because the summary leaves open whether the height is known:

1. **Known height:** `estimate_px_known_height(hits, py)` returns the $p_x$ under which the hits are most likely when `py` is given. Its log-likelihood must be within 1e-9 of the best possible value.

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
- **Unknowns:** Both $p_x$ and $p_y$ are unknown in Part 3. The variant covers a known height.
- **Randomness:** All randomness comes from the `rng` argument. The same seed gives the same list. A negative `n` raises `ValueError`, and `n = 0` returns an empty list.
- **Bins:** A hit equal to an edge belongs to the bin on the right of that edge. The edges must be finite and strictly increasing, and at least one is needed. Otherwise the call raises `ValueError`.
- **Observed CDF:** Its value at $x$ is the fraction of hits at or left of $x$. Both sides of each jump count for the gap.
- **Equal hits in Part 3:** If one position holds half or more of the hits, no unique best source exists, and the call raises `ValueError`. This covers one hit and two hits. Repeats below half are fine.
- **Nearly equal groups:** If the hits form two very tight groups of equal size, the position is badly determined in double precision. The returned point then has a likelihood that is best up to rounding, but its position can be inaccurate. If the search cannot settle, the call raises `RuntimeError`. One very tight group with other hits spread around it is not such a case, and it must work.
- **Ties in the variant:** Two positions can be equally good. Any position within 1e-9 of the best log-likelihood is accepted. One hit is enough here.
- **Valid numbers:** Hits and $p_x$ must be finite and at most 1e100 in size, and $p_y$ must be from 1e-100 to 1e100. An empty list of hits raises `ValueError` in every function that takes hits.
