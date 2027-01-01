# u008: Minimize a convex function by probing it

**Metadata:** kind coding, topic linear algebra and optimization, roles MLE, Senior MLE, SWE and PhD ML intern, level mid to senior (difficulty medium), round phone screen or tech screen (60 min), reported May 2026 and Oct 2026 (last asked 18 Oct 2026), mentions 2.

**Source:** a reported Uber interview (Oct 2026). The source gave the task, the variants, the pitfalls and the follow-up titles. The worked approach, the solution and two follow-up answers were hidden, and the page had no numeric examples.

## Problem

You receive a function `F` as a callable. You cannot see its formula. You know that `F` is convex on the interval `[a, b]`, and you may evaluate it at any point of that interval.

Return a point `x_min` that is within `eps` of the true minimizer of `F` on `[a, b]`. Some interviewers give a maximum number of evaluations in place of `eps`.

Every evaluation of `F` is expensive. Your answer is judged by how many evaluations it needs, and it must do much better than trying many points.

```python
def minimize_convex(f, a, b, eps=1e-6) -> float: ...
def minimize_convex_with_budget(f, a, b, max_evaluations) -> float: ...
```

## Examples

The source gave no numeric examples. All of these are mine.

| F | Interval | eps | Valid answer |
|---|---|---|---|
| `(x - 2)^2 + 1` | `[0, 5]` | `1e-5` | within `1e-5` of `2` |
| `abs(x - 0.3)` | `[-1, 1]` | `1e-9` | within `1e-9` of `0.3` |
| `e^x` | `[1, 4]` | `1e-6` | within `1e-6` of `1`, the left end |
| `max(0, abs(x - 3) - 0.25)` | `[0, 10]` | `1e-6` | any point within `1e-6` of `[2.75, 3.25]` |
| anything | `[3, 3]` | any | `3`, with no evaluation |

Integer examples, also mine:

| Function | Range | Answer |
|---|---|---|
| `(x - 7)^2` | `-10..20` | `7` |
| `(2x - 5)^2` | `0..5` | `2` (2 and 3 tie) |
| `(x - 3)^2 + 2(y + 4)^2` | `x, y` in `-10..10` | `(3, -4)` |
| `100(x - 2y)^2 + (x - 6)^2` | `x` in `0..10`, `y` in `0..5` | `(6, 3)` |

## Constraints

- `F` is convex on `[a, b]`, and it returns a finite number everywhere on it.
- `F` may have corners, and it may be flat along its minimum.
- `a <= b`, and `a == b` is a legal input.
- `eps > 0`.
- The source gives no numeric limits.

## Variants

1. **Integer interval:** `g` is convex on the integers `lo..hi`, with both ends included. Return the minimizing integer. A harder version asks for as few calls as you can manage. The functions are `minimize_convex_integer(g, lo, hi)` and `minimize_convex_integer_few_calls(g, lo, hi)`.
2. **Integer rectangle:** `f(x, y)` is strictly convex. Return the integer point that minimizes it over `xlb <= x <= xub` and `ylb <= y <= yub`, with all bounds included. The source calls this minimizer unique. Interviewers often move from variant 1 to this one in the same round. The functions are `minimize_convex_rectangle(f, xlb, xub, ylb, yub)` and `minimize_convex_rectangle_fast` with the same arguments, and the Assumptions explain the difference.
3. **Derivative available:** you may call `F'(x)` in place of `F(x)`. The function is `minimize_convex_with_slope(slope, a, b, eps)`.
4. **Machine learning round (PhD ML intern):** discuss how to minimize a quadratic function and compare optimization algorithms. The reasoning matters more than the code. `minimize_quadratic(p, q, a, b)` is a small coded part of my own. It minimizes `p*x*x + q*x` on `[a, b]` with `p >= 0`. When `p` and `q` are both 0, every point is minimal, and this function must return `a`. A negative `p`, or a `p` or `q` that is not finite, raises `ValueError`.

## Follow-ups

1. How does your value-only method compare with Newton's method? The coded form is `minimize_convex_newton(slope, curvature, a, b, eps)`.
2. How do you extend the integer interval solution to the integer rectangle, and what must you assume?
3. How would you run SGD on a bounded domain? The coded form is `descend_in_box(gradient, start, lower, upper, step_size, steps)`. It makes `steps` steps with exact gradients and returns the last point, which must lie in the box. A `start` outside the box is replaced by the nearest point of the box before the first step, even when `steps` is 0. Lists of different lengths, a lower bound above its upper bound, a `step_size` that is not positive and finite, and a negative `steps` all raise `ValueError`.
4. How would you use your one-dimensional routine as the line search of a larger optimizer?
5. What happens when two probes return the same value? (This comes from the source's list of pitfalls.)

## Assumptions

- **Several minimizers:** if `F` is flat at its minimum, an answer within `eps` of any minimizer is valid.
- **Accuracy in x:** `eps` bounds the error in `x`. It does not bound the error in `F(x)`.
- **Equal ends:** when `a == b`, return `a` without a call.
- **Evaluation target:** the base tests accept at most 70 calls for an interval of width 1 and `eps = 1e-6`. The budget version must reach an error of `(b - a) * 1e-6` with 30 calls.
- **Integer ties:** return the smallest minimizing integer. In the rectangle, return the smallest `x` and then the smallest `y`.
- **Uniqueness on integers:** strict convexity gives a unique minimizer over the reals. Two integers can still tie, as `(2x - 5)^2` shows, so the tie rule is needed.
- **Rectangle function:** `f` is convex as a function of two real variables, but it is called only at integer points. `minimize_convex_rectangle` must be exact for every such `f`. `minimize_convex_rectangle_fast` may also assume that `h(x) = min over integer y of f(x, y)` is a convex sequence.
- **Bad input:** raise `ValueError` for `a > b`, a non-finite end or width, an `eps` that is not positive and finite, a non-integer bound (including a boolean) in the integer versions, or a function value that is NaN or infinite.
- **Trust:** convexity is a promise by the caller, and the code does not check it.
