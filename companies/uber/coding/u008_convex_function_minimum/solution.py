"""Minimize a convex function through as few calls as possible (u008)."""

from __future__ import annotations

import math
from typing import Callable, Sequence

# Each golden-section step keeps this share of the interval (about 0.618).
_KEEP = (math.sqrt(5.0) - 1.0) / 2.0


def _check_interval(a: float, b: float) -> None:
    if not (math.isfinite(a) and math.isfinite(b) and math.isfinite(b - a)):
        raise ValueError("interval ends and width must be finite")
    if a > b:
        raise ValueError("the interval is empty because a > b")


def _check_eps(eps: float) -> None:
    if not (math.isfinite(eps) and eps > 0):
        raise ValueError("eps must be a positive finite number")


def _check_integer_range(lo: int, hi: int) -> None:
    for end in (lo, hi):
        if isinstance(end, bool) or not isinstance(end, int):
            raise ValueError("bounds must be integers")
    if lo > hi:
        raise ValueError("the range is empty because lo > hi")


def _finite(value: float) -> float:
    """Reject NaN and infinity, because a comparison with them can mislead the search."""
    if value != value or value in (math.inf, -math.inf):
        raise ValueError("the function returned a value that is not finite")
    return value


def _golden(
    f: Callable[[float], float], lo: float, hi: float, width: float, budget: float
) -> float:
    """Shrink [lo, hi] until it is no wider than width or the budget is spent."""
    if hi - lo <= width or budget < 2:
        return lo + (hi - lo) / 2.0
    x1 = hi - _KEEP * (hi - lo)
    x2 = lo + _KEEP * (hi - lo)
    if not lo < x1 < x2 < hi:  # The interval is already at float resolution.
        return lo + (hi - lo) / 2.0
    f1, f2 = _finite(f(x1)), _finite(f(x2))
    used = 2
    while True:
        # Invariant: some minimizer lies in [lo, hi].
        # On a tie a minimizer lies in [x1, x2], and both branches keep that part.
        if f1 <= f2:
            hi, x2, f2 = x2, x1, f1
            fresh_is_left = True
            x1 = hi - _KEEP * (hi - lo)
        else:
            lo, x1, f1 = x1, x2, f2
            fresh_is_left = False
            x2 = lo + _KEEP * (hi - lo)
        if hi - lo <= width or used >= budget or not lo < x1 < x2 < hi:
            return lo + (hi - lo) / 2.0
        if fresh_is_left:
            f1 = _finite(f(x1))
        else:
            f2 = _finite(f(x2))
        used += 1


def minimize_convex(
    f: Callable[[float], float], a: float, b: float, eps: float = 1e-6
) -> float:
    """Return a point of [a, b] that is within eps of a minimizer of the convex f.

    f may be called only at points of [a, b], and each call is expensive.
    When a == b, return a without calling f.
    Raise ValueError when a > b, when an end is not finite, when eps is not a
    positive finite number, or when f returns NaN or an infinity.
    """
    _check_interval(a, b)
    _check_eps(eps)
    # The midpoint of an interval of width 2 * eps is within eps of all of it.
    return _golden(f, a, b, 2.0 * eps, math.inf)


def minimize_convex_with_budget(
    f: Callable[[float], float], a: float, b: float, max_evaluations: int
) -> float:
    """Return a point of [a, b] near a minimizer, with at most max_evaluations calls.

    With 30 calls the result must be within (b - a) * 1e-6 of a minimizer, up to
    floating-point resolution. With a budget of 0 any point of [a, b] is valid.
    Raise ValueError for a bad interval, or for a budget that is negative or is
    not an integer.
    """
    _check_interval(a, b)
    if (
        isinstance(max_evaluations, bool)
        or not isinstance(max_evaluations, int)
        or max_evaluations < 0
    ):
        raise ValueError("max_evaluations must be a non-negative integer")
    return _golden(f, a, b, 0.0, max_evaluations)


def minimize_convex_with_slope(
    slope: Callable[[float], float], a: float, b: float, eps: float = 1e-6
) -> float:
    """Return a point of [a, b] within eps of a minimizer, given only f'(x).

    At a kink, slope may return any value between the left and right slopes.
    Raise ValueError under the same rules as minimize_convex.
    """
    _check_interval(a, b)
    _check_eps(eps)
    lo, hi = a, b
    while hi - lo > 2.0 * eps:
        mid = lo + (hi - lo) / 2.0
        if not lo < mid < hi:
            break
        s = _finite(slope(mid))
        if s == 0:
            return mid
        if s > 0:  # f rises here, so a minimizer lies to the left.
            hi = mid
        else:
            lo = mid
    return lo + (hi - lo) / 2.0


def minimize_convex_newton(
    slope: Callable[[float], float],
    curvature: Callable[[float], float],
    a: float,
    b: float,
    eps: float = 1e-6,
) -> float:
    """Return a point of [a, b] within eps of a minimizer, by Newton's method.

    slope is f'(x) and curvature is f''(x). The search must stay inside [a, b]
    and must finish even when a plain Newton step would diverge or when
    curvature is 0. Raise ValueError under the same rules as minimize_convex.
    """
    _check_interval(a, b)
    _check_eps(eps)
    lo, hi = a, b
    x = lo + (hi - lo) / 2.0
    previous = hi - lo
    while hi - lo > 2.0 * eps and lo < x < hi:
        s = _finite(slope(x))
        if s == 0:
            return x
        if s > 0:
            hi = x
        else:
            lo = x
        c = _finite(curvature(x))
        step = -s / c if c > 0 else math.inf
        # Accept a Newton step only if it at least halves the previous step.
        if abs(step) <= previous / 2.0 and lo < x + step < hi:
            if abs(step) <= eps:
                # Step slightly past the target. If the slope changes sign there,
                # the bracket is 1.5 * eps wide and the answer is certified.
                step = math.copysign(1.5 * eps, step)
                previous = 0.0  # The next step must be a bisection.
            else:
                previous = abs(step)
            x += step
            if not lo < x < hi:
                x = lo + (hi - lo) / 2.0
        else:
            x = lo + (hi - lo) / 2.0
            previous = hi - lo
    return lo + (hi - lo) / 2.0


def minimize_convex_integer(g: Callable[[int], float], lo: int, hi: int) -> int:
    """Return the smallest integer in [lo, hi] at which the convex g is minimal.

    Both ends are included. When lo == hi, return lo without calling g.
    Raise ValueError when lo > hi, when a bound is not an integer, or when g
    returns NaN or an infinity.
    """
    _check_integer_range(lo, hi)
    while lo < hi:
        mid = (lo + hi) // 2
        # A tie between neighbors means that both are minimal, so keep the left one.
        if _finite(g(mid)) <= _finite(g(mid + 1)):
            hi = mid
        else:
            lo = mid + 1
    return lo


def minimize_convex_integer_few_calls(
    g: Callable[[int], float], lo: int, hi: int
) -> int:
    """Return the same answer as minimize_convex_integer with fewer calls.

    For a range of 1,000,000 integers, at most 30 calls to g are allowed.
    """
    _check_integer_range(lo, hi)
    # Fibonacci search. Candidates are base + 1 .. base + big - 1, where
    # small, middle, big are consecutive Fibonacci numbers.
    small, middle, big = 1, 1, 2
    while big - 1 < hi - lo + 1:
        small, middle, big = middle, big, middle + big
    base = lo - 1

    def value(position: int) -> float:
        # Padding on the right costs no call and never wins.
        return math.inf if position > hi else _finite(g(position))

    if big == 2:
        return lo
    left, right = value(base + small), value(base + middle)
    while True:
        go_left = left <= right
        if not go_left:
            base += small
        small, middle, big = middle - small, small, middle
        if big == 2:
            return base + 1
        if go_left:
            right = left
            left = value(base + small)
        else:
            left = right
            right = value(base + middle)


def minimize_convex_rectangle(
    f: Callable[[int, int], float], xlb: int, xub: int, ylb: int, yub: int
) -> tuple[int, int]:
    """Return the integer point (x, y) of the rectangle at which f is minimal.

    f is any convex function of two real variables, sampled at integer points.
    All four bounds are included. If several points tie, return the one with
    the smallest x and then the smallest y. The answer must be exact even when
    x and y interact strongly. Raise ValueError for an empty or non-integer range.
    """
    _check_integer_range(xlb, xub)
    _check_integer_range(ylb, yub)
    best: tuple[float, int, int] | None = None
    # A row or a column of a convex function is convex, so one line is safe to
    # search. Scan every line along the shorter side.
    if xub - xlb <= yub - ylb:
        for x in range(xlb, xub + 1):
            y = minimize_convex_integer(lambda t: f(x, t), ylb, yub)
            candidate = (_finite(f(x, y)), x, y)
            best = candidate if best is None else min(best, candidate)
    else:
        for y in range(ylb, yub + 1):
            x = minimize_convex_integer(lambda t: f(t, y), xlb, xub)
            candidate = (_finite(f(x, y)), x, y)
            best = candidate if best is None else min(best, candidate)
    assert best is not None
    return best[1], best[2]


def minimize_convex_rectangle_fast(
    f: Callable[[int, int], float], xlb: int, xub: int, ylb: int, yub: int
) -> tuple[int, int]:
    """Return the same answer as minimize_convex_rectangle, for a friendlier f.

    The caller promises that h(x) = min over integer y of f(x, y) is itself a
    convex sequence in x. For a 1,000,000 by 1,000,000 rectangle, at most 2,000
    calls to f are allowed. The result is unspecified when the promise is broken.
    """
    _check_integer_range(xlb, xub)
    _check_integer_range(ylb, yub)

    def best_y(x: int) -> int:
        return minimize_convex_integer(lambda y: f(x, y), ylb, yub)

    x = minimize_convex_integer(lambda t: f(t, best_y(t)), xlb, xub)
    return x, best_y(x)


def minimize_quadratic(p: float, q: float, a: float, b: float) -> float:
    """Return the minimizer of p*x*x + q*x on [a, b], where p >= 0.

    If every point of [a, b] is minimal (p == q == 0), return a.
    Raise ValueError when p < 0, when p or q is not finite, or when the
    interval is bad.
    """
    _check_interval(a, b)
    if not (math.isfinite(p) and math.isfinite(q)) or p < 0:
        raise ValueError("p must be finite and non-negative, and q must be finite")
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
    """Run gradient steps that never leave the box lower <= x <= upper.

    Move start into the box first. Then, for each step, subtract step_size times
    the gradient and move every coordinate back to the nearest allowed value.
    Return the final point. Raise ValueError when the lengths differ, when a
    lower bound exceeds its upper bound, when step_size is not a positive finite
    number, or when steps is negative.
    """
    if not len(start) == len(lower) == len(upper):
        raise ValueError("start, lower and upper must have the same length")
    if any(not low <= high for low, high in zip(lower, upper)):
        raise ValueError("a lower bound exceeds its upper bound")
    if not (math.isfinite(step_size) and step_size > 0) or steps < 0:
        raise ValueError("step_size must be positive and steps must not be negative")

    def clip(point: Sequence[float]) -> list[float]:
        return [min(max(v, low), high) for v, low, high in zip(point, lower, upper)]

    x = clip(start)
    for _ in range(steps):
        g = gradient(x)
        if len(g) != len(x):
            raise ValueError("the gradient has the wrong length")
        x = clip([v - step_size * _finite(d) for v, d in zip(x, g)])
    return x
