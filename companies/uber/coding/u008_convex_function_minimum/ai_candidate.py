"""Minimize a convex function while calling it as rarely as possible.

The continuous versions use golden-section search, which reuses one probe per
round. The integer versions use neighbor bisection and Fibonacci search. The
derivative versions keep a bracket around the minimizer at all times.
"""

from __future__ import annotations

import math
from typing import Callable, Sequence

INV_PHI = (math.sqrt(5.0) - 1.0) / 2.0


def _validate_interval(a: float, b: float) -> None:
    if not (math.isfinite(a) and math.isfinite(b) and math.isfinite(b - a)):
        raise ValueError("interval ends and width must be finite")
    if a > b:
        raise ValueError("a must not exceed b")


def _validate_eps(eps: float) -> None:
    if not math.isfinite(eps) or eps <= 0:
        raise ValueError("eps must be a positive finite number")


def _validate_range(lo: int, hi: int) -> None:
    for bound in (lo, hi):
        if isinstance(bound, bool) or not isinstance(bound, int):
            raise ValueError("bounds must be integers")
    if lo > hi:
        raise ValueError("lo must not exceed hi")


def _checked(value: float) -> float:
    """Return value unchanged, or raise ValueError if it is NaN or infinite."""
    if value != value or value in (math.inf, -math.inf):
        raise ValueError("the function returned a non-finite value")
    return value


def _midpoint(lo: float, hi: float) -> float:
    return lo + (hi - lo) / 2.0


def _golden_section(
    f: Callable[[float], float],
    lo: float,
    hi: float,
    target_width: float,
    max_calls: float,
) -> float:
    """Shrink [lo, hi] to target_width, or until max_calls calls are spent."""
    if hi - lo <= target_width or max_calls < 2:
        return _midpoint(lo, hi)
    x1 = hi - INV_PHI * (hi - lo)
    x2 = lo + INV_PHI * (hi - lo)
    if not lo < x1 < x2 < hi:
        return _midpoint(lo, hi)
    f1 = _checked(f(x1))
    f2 = _checked(f(x2))
    calls = 2
    while True:
        keep_left = f1 <= f2
        if keep_left:
            hi, x2, f2 = x2, x1, f1
            x1 = hi - INV_PHI * (hi - lo)
        else:
            lo, x1, f1 = x1, x2, f2
            x2 = lo + INV_PHI * (hi - lo)
        # Stop at the requested width, at the call limit, or at float resolution.
        if hi - lo <= target_width or calls > max_calls or not lo < x1 < x2 < hi:
            return _midpoint(lo, hi)
        if keep_left:
            f1 = _checked(f(x1))
        else:
            f2 = _checked(f(x2))
        calls += 1


def minimize_convex(
    f: Callable[[float], float], a: float, b: float, eps: float = 1e-6
) -> float:
    """Return a point of [a, b] that is within eps of a minimizer of f."""
    _validate_interval(a, b)
    _validate_eps(eps)
    return _golden_section(f, a, b, 2.0 * eps, math.inf)


def minimize_convex_with_budget(
    f: Callable[[float], float], a: float, b: float, max_evaluations: int
) -> float:
    """Return a point near a minimizer of f, using at most max_evaluations calls."""
    _validate_interval(a, b)
    if isinstance(max_evaluations, bool) or not isinstance(max_evaluations, int):
        raise ValueError("max_evaluations must be an integer")
    if max_evaluations < 0:
        raise ValueError("max_evaluations must not be negative")
    return _golden_section(f, a, b, 0.0, max_evaluations)


def minimize_convex_with_slope(
    slope: Callable[[float], float], a: float, b: float, eps: float = 1e-6
) -> float:
    """Return a point within eps of a minimizer by bisecting on the sign of f'."""
    _validate_interval(a, b)
    _validate_eps(eps)
    lo, hi = a, b
    while hi - lo > 2.0 * eps:
        mid = _midpoint(lo, hi)
        if not lo < mid < hi:
            break
        s = _checked(slope(mid))
        if s == 0:
            return mid
        if s > 0:
            hi = mid
        else:
            lo = mid
    return _midpoint(lo, hi)


def minimize_convex_newton(
    slope: Callable[[float], float],
    curvature: Callable[[float], float],
    a: float,
    b: float,
    eps: float = 1e-6,
) -> float:
    """Return a point within eps of a minimizer, by Newton steps inside a bracket.

    A Newton step is taken only when it stays inside the bracket and at least
    halves the previous step. Otherwise the search bisects.
    """
    _validate_interval(a, b)
    _validate_eps(eps)
    lo, hi = a, b
    x = _midpoint(lo, hi)
    last_step = hi - lo
    while hi - lo > 2.0 * eps and lo < x < hi:
        s = _checked(slope(x))
        if s == 0:
            return x
        if s > 0:
            hi = x
        else:
            lo = x
        c = _checked(curvature(x))
        step = -s / c if c > 0 else math.inf
        if abs(step) <= last_step / 2.0 and lo < x + step < hi:
            if abs(step) <= eps:
                # Overshoot a little so that the other end of the bracket moves too.
                step = math.copysign(1.5 * eps, step)
                last_step = 0.0
            else:
                last_step = abs(step)
            x += step
            if not lo < x < hi:
                x = _midpoint(lo, hi)
        else:
            x = _midpoint(lo, hi)
            last_step = hi - lo
    return _midpoint(lo, hi)


def minimize_convex_integer(g: Callable[[int], float], lo: int, hi: int) -> int:
    """Return the smallest minimizer of g on the integers lo..hi, ends included."""
    _validate_range(lo, hi)
    while lo < hi:
        mid = (lo + hi) // 2
        if _checked(g(mid)) <= _checked(g(mid + 1)):
            hi = mid
        else:
            lo = mid + 1
    return lo


def minimize_convex_integer_few_calls(
    g: Callable[[int], float], lo: int, hi: int
) -> int:
    """Return the smallest minimizer of g on lo..hi by Fibonacci search.

    Each round after the first needs one new call, because the other probe is
    already in the cache.
    """
    _validate_range(lo, hi)
    small, middle, big = 1, 1, 2
    while big - 1 < hi - lo + 1:
        small, middle, big = middle, big, middle + big

    cache: dict[int, float] = {}

    def probe(position: int) -> float:
        if position > hi:
            return math.inf
        if position not in cache:
            cache[position] = _checked(g(position))
        return cache[position]

    offset = lo - 1
    while big > 2:
        if probe(offset + small) > probe(offset + middle):
            offset += small
        small, middle, big = middle - small, small, middle
    return offset + 1


def minimize_convex_rectangle(
    f: Callable[[int, int], float], xlb: int, xub: int, ylb: int, yub: int
) -> tuple[int, int]:
    """Return the integer point of the rectangle at which the convex f is minimal.

    Every row and every column of f is convex, so the code scans the shorter
    side and searches along the longer one. Ties go to the smallest x and then
    to the smallest y.
    """
    _validate_range(xlb, xub)
    _validate_range(ylb, yub)
    best_value = math.inf
    best_point = (xlb, ylb)
    if xub - xlb <= yub - ylb:
        for x in range(xlb, xub + 1):
            y = minimize_convex_integer(lambda t: f(x, t), ylb, yub)
            value = _checked(f(x, y))
            if value < best_value:
                best_value, best_point = value, (x, y)
    else:
        for y in range(ylb, yub + 1):
            x = minimize_convex_integer(lambda t: f(t, y), xlb, xub)
            value = _checked(f(x, y))
            if value < best_value:
                best_value, best_point = value, (x, y)
    return best_point


def minimize_convex_rectangle_fast(
    f: Callable[[int, int], float], xlb: int, xub: int, ylb: int, yub: int
) -> tuple[int, int]:
    """Return the minimizing integer point with nested searches.

    The caller promises that h(x) = min over integer y of f(x, y) is a convex
    sequence in x.
    """
    _validate_range(xlb, xub)
    _validate_range(ylb, yub)

    def best_y(x: int) -> int:
        return minimize_convex_integer(lambda y: f(x, y), ylb, yub)

    x = minimize_convex_integer(lambda t: f(t, best_y(t)), xlb, xub)
    return x, best_y(x)


def minimize_quadratic(p: float, q: float, a: float, b: float) -> float:
    """Return the minimizer of p*x*x + q*x on [a, b], where p >= 0."""
    _validate_interval(a, b)
    if not (math.isfinite(p) and math.isfinite(q)):
        raise ValueError("p and q must be finite")
    if p < 0:
        raise ValueError("p must not be negative")
    if p == 0:
        return b if q < 0 else a
    return min(max(-q / (2.0 * p), a), b)


def descend_in_box(
    gradient: Callable[[Sequence[float]], Sequence[float]],
    start: Sequence[float],
    lower: Sequence[float],
    upper: Sequence[float],
    step_size: float,
    steps: int,
) -> list[float]:
    """Run projected gradient descent inside the box lower <= x <= upper.

    The start is moved into the box first. Every step subtracts step_size times
    the gradient and clips each coordinate back to its bounds.
    """
    if not len(start) == len(lower) == len(upper):
        raise ValueError("start, lower and upper must have the same length")
    if any(not low <= high for low, high in zip(lower, upper)):
        raise ValueError("a lower bound exceeds its upper bound")
    if not math.isfinite(step_size) or step_size <= 0:
        raise ValueError("step_size must be a positive finite number")
    if steps < 0:
        raise ValueError("steps must not be negative")

    x = [min(max(v, low), high) for v, low, high in zip(start, lower, upper)]
    for _ in range(steps):
        for i, (low, high) in enumerate(zip(lower, upper)):
            g = gradient(x)
            if len(g) != len(x):
                raise ValueError("the gradient has the wrong length")
            x[i] = min(max(x[i] - step_size * _checked(g[i]), low), high)
    return x
