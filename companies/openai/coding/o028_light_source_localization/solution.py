"""o028: light source sampling and maximum-likelihood localization.

The source sits at (px, py) with py > 0, and the plane is the x axis. A photon
that leaves at angle t from straight down lands at x = px + py * tan(t).
With t uniform on (-pi/2, pi/2), the hits follow a Cauchy distribution with
location px and scale py.
"""

from __future__ import annotations

import heapq
import math
import random
from bisect import bisect_right
from collections import Counter
from collections.abc import Sequence

_LIMIT = 1e100  # larger inputs are rejected, so squares and ratios stay safe


# ---------------------------------------------------------------- validation

def _check_source(px: float, py: float) -> None:
    if not (math.isfinite(px) and abs(px) <= _LIMIT):
        raise ValueError("px must be finite and at most 1e100 in size")
    if not 1 / _LIMIT <= py <= _LIMIT:  # this also rejects NaN
        raise ValueError("py must be between 1e-100 and 1e100")


def _check_hits(hits: Sequence[float]) -> None:
    if len(hits) == 0:
        raise ValueError("at least one hit is needed")
    if not all(math.isfinite(x) and abs(x) <= _LIMIT for x in hits):
        raise ValueError("every hit must be finite and at most 1e100 in size")


# ------------------------------------------------------------ part 1: sample

def hit_position(px: float, py: float, angle: float) -> float:
    """Return where a photon lands when it leaves (px, py) at `angle`.

    The angle is in radians, measured from straight down, and positive angles
    point to the right. Raise ValueError unless -pi/2 < angle < pi/2.
    """
    _check_source(px, py)
    if not -math.pi / 2 < angle < math.pi / 2:
        raise ValueError("the angle must be strictly between -pi/2 and pi/2")
    return px + py * math.tan(angle)


def sample_hits(px: float, py: float, n: int, rng: random.Random) -> list[float]:
    """Return n independent random hit positions for a source at (px, py).

    All randomness comes from `rng`. Raise ValueError when n is negative.
    """
    _check_source(px, py)
    if n < 0:
        raise ValueError("n must not be negative")
    hits = []
    while len(hits) < n:
        u = rng.random()  # in [0, 1)
        if u == 0.0:      # would be a photon that runs parallel to the plane
            continue
        hits.append(hit_position(px, py, math.pi * (u - 0.5)))
    return hits


# ----------------------------------------------------------- part 2: compare

def hit_pdf(x: float, px: float, py: float) -> float:
    """Return the theoretical probability density of a hit at x."""
    _check_source(px, py)
    cosine = py / math.hypot(x - px, py)
    return cosine * cosine / (math.pi * py)


def hit_cdf(x: float, px: float, py: float) -> float:
    """Return the theoretical probability that a hit lands at or left of x."""
    _check_source(px, py)
    # This equals 1/2 + atan((x - px) / py) / pi, but it keeps its accuracy
    # far to the left, where the plain formula subtracts two close numbers.
    return math.atan2(py, px - x) / math.pi


def compare_bins(
    hits: Sequence[float], px: float, py: float, edges: Sequence[float]
) -> list[tuple[float, float]]:
    """Return one (observed fraction, expected probability) pair per bin.

    With edges e0 < e1 < ... < em the bins are x < e0, then e0 <= x < e1, and
    so on, and finally x >= em. There are len(edges) + 1 bins in total.
    Raise ValueError when edges is empty or not strictly increasing.
    """
    _check_source(px, py)
    _check_hits(hits)
    if len(edges) == 0 or not all(math.isfinite(e) for e in edges):
        raise ValueError("at least one finite edge is needed")
    if any(a >= b for a, b in zip(edges, edges[1:])):
        raise ValueError("edges must be strictly increasing")

    counts = [0] * (len(edges) + 1)
    for x in hits:
        counts[bisect_right(edges, x)] += 1
    cumulative = [0.0] + [hit_cdf(e, px, py) for e in edges] + [1.0]
    return [
        (count / len(hits), right - left)
        for count, left, right in zip(counts, cumulative, cumulative[1:])
    ]


def max_cdf_gap(hits: Sequence[float], px: float, py: float) -> float:
    """Return the largest vertical gap between observed and theoretical CDF.

    The observed CDF at x is the fraction of hits at or left of x. The gap is
    the supremum over all real x, so both sides of every jump count.
    """
    _check_source(px, py)
    _check_hits(hits)
    n = len(hits)
    gap = 0.0
    for i, x in enumerate(sorted(hits)):
        f = hit_cdf(x, px, py)
        gap = max(gap, f - i / n, (i + 1) / n - f)
    return gap


# ------------------------------------------------- part 3: score and compare

def log_likelihood(hits: Sequence[float], px: float, py: float) -> float:
    """Return the natural log of the joint density of all hits."""
    _check_source(px, py)
    _check_hits(hits)
    spread = math.fsum(math.log(math.hypot(x - px, py)) for x in hits)
    return len(hits) * math.log(py / math.pi) - 2.0 * spread


def best_grid_source(
    hits: Sequence[float], px_values: Sequence[float], py_values: Sequence[float]
) -> tuple[float, float]:
    """Return the pair (px, py) from the given values that makes the hits most likely.

    Every px is paired with every py. When two pairs have the same computed
    log-likelihood, the earlier px wins, and then the earlier py. Raise
    ValueError when either list is empty.
    """
    _check_hits(hits)
    if len(px_values) == 0 or len(py_values) == 0:
        raise ValueError("at least one px and one py are needed")
    best, best_value = None, 0.0
    for px in px_values:
        for py in py_values:
            value = log_likelihood(hits, px, py)
            if best is None or value > best_value:
                best, best_value = (px, py), value
    return best


# ---------------------------------------------------------- part 4: localize

def _check_unique(hits: Sequence[float]) -> None:
    if 2 * max(Counter(hits).values()) >= len(hits):
        raise ValueError("no unique answer: half or more of the hits coincide")


def estimate_source(hits: Sequence[float]) -> tuple[float, float]:
    """Return the (px, py) with py > 0 under which the hits are most likely.

    Raise ValueError when half or more of the hits share one position, because
    then no single best source exists. Fewer than three hits also raise it.
    """
    _check_hits(hits)
    _check_unique(hits)
    n = len(hits)

    # Work relative to a hit inside the tightest half of the hits. A large common
    # offset, or a very tight group, then costs no accuracy.
    ordered = sorted(hits)
    size = (n + 1) // 2
    start = min(range(n - size + 1), key=lambda i: ordered[i + size - 1] - ordered[i])
    center = ordered[start + size // 2]
    offsets = [x - center for x in ordered]
    m, s = 0.0, sorted(map(abs, offsets))[n // 2]  # positive by the check above

    for _ in range(1000):
        # The angle at which each photon left, if the source were at (m, s).
        # The right answer makes the doubled angles balance to zero.
        sines, cosines, cos_sum = _doubled_angles(offsets, m, s)
        sin_sum = math.fsum(sines)

        # Safe step: mean and standard deviation of the hits, each weighted by
        # its current density. It never lowers the likelihood.
        room = max(0.0, n * n - sin_sum * sin_sum - cos_sum * cos_sum)
        best = (m + s * sin_sum / (n + cos_sum),
                s * math.sqrt(room) / (n + cos_sum))

        # Fast step: Newton. Use it only when it beats the safe step. The slack
        # covers rounding in the two scores.
        newton = _newton_step(sines, cosines, sin_sum, cos_sum)
        if newton is not None:
            move, step = newton
            fast = (m + s * move.real, s * move.imag)
            if step <= 1e-10:
                return center + fast[0], fast[1]
            if best[1] <= 0 or (_score(offsets, *fast)
                                >= _score(offsets, *best) - 1e-13 * n):
                best = fast
        m, s = best

    # Two tight groups of equal size leave the position almost undetermined,
    # and rounding then keeps the last digits moving. Accept a balanced point.
    if math.hypot(sin_sum, cos_sum) <= 1e-12 * n:
        return center + m, s
    raise RuntimeError("the estimate did not settle")


def _doubled_angles(
    offsets: Sequence[float], m: float, s: float
) -> tuple[list[float], list[float], float]:
    """Return the sines and cosines of the doubled angles, and the cosine sum.

    A cosine near 1 or -1 is summed as that whole number plus a small rest. The
    whole numbers cancel exactly, so the sum keeps its small digits.
    """
    sines, cosines, parts = [], [], []
    for x in offsets:
        r = math.hypot(x - m, s)
        a, b = (x - m) / r, s / r
        whole, rest = (1.0, -2.0 * a * a) if abs(a) < b else (-1.0, 2.0 * b * b)
        sines.append(2.0 * a * b)
        cosines.append(whole + rest)
        parts += (whole, rest)
    return sines, cosines, math.fsum(parts)


def _score(offsets: Sequence[float], m: float, s: float) -> float:
    """Log-likelihood without its constant term."""
    spread = math.fsum(math.log(math.hypot(x - m, s)) for x in offsets)
    return len(offsets) * math.log(s) - 2.0 * spread


def _newton_step(
    sines: Sequence[float], cosines: Sequence[float], sin_sum: float, cos_sum: float
) -> tuple[complex, float] | None:
    """Newton step from the source at i = (0, 1), as (new point, step size).

    The step follows a vertical line or a circle centered on the plane. Along
    these curves the negative log-likelihood is convex, so the 2 x 2 matrix
    below is positive definite, except when rounding spoils it.
    """
    n = len(sines)
    ss = math.fsum(a * a for a in sines)
    sc = math.fsum(a * b for a, b in zip(sines, cosines))
    # Gradient (sin_sum, -cos_sum), matrix [[n - ss, sc], [sc, ss]].
    det = (n - ss) * ss - sc * sc
    if det <= 0:
        return None
    right = (ss * sin_sum + sc * cos_sum) / det
    up = (-(n - ss) * cos_sum - sc * sin_sum) / det
    size = math.hypot(right, up)
    if size == 0:
        return 1j, 0.0
    w = math.tanh(min(size, 1.0) / 2) / size * complex(up, -right)
    return 1j * (1 + w) / (1 - w), size


# ------------------------------------------------- variant 1: simple optimizer

def improve_source(
    hits: Sequence[float], start: tuple[float, float]
) -> tuple[float, float]:
    """Return the most likely (px, py), given a first guess.

    The accuracy is about 1e-5 * py for hits that are well spread. Raise
    ValueError in the same cases as estimate_source, and for a bad start.
    """
    _check_hits(hits)
    _check_unique(hits)
    m, s = start
    _check_source(m, s)
    value, step = _score(hits, m, s), 1.0
    for _ in range(10_000):
        if step <= 1e-6:
            return m, s
        # Move sideways by a share of the height, or change the height by a factor.
        factor = math.exp(step)
        points = ((m - step * s, s), (m + step * s, s), (m, s / factor), (m, s * factor))
        best_value, best_m, best_s = max((_score(hits, a, b), a, b) for a, b in points)
        if best_value > value:
            value, m, s = best_value, best_m, best_s
        else:
            step /= 2
    raise RuntimeError("the search did not settle")


# ---------------------------------------------------- variant 2: known height

def estimate_px_known_height(hits: Sequence[float], py: float) -> float:
    """Return the px under which the hits are most likely when py is known.

    The log-likelihood at the answer is within 1e-9 of the largest possible
    value. When several positions tie within that margin, return any of them.
    """
    _check_source(0.0, py)
    _check_hits(hits)
    n = len(hits)
    center = sorted(hits)[n // 2]
    units = [(x - center) / py for x in hits]  # now the height is 1

    def value(m: float) -> float:
        return -2.0 * math.fsum(math.log(math.hypot(1.0, u - m)) for u in units)

    def cell(low: float, high: float) -> tuple[float, float, float, float, float]:
        """(-upper bound, value at the middle, middle, low, high)."""
        mid = low + (high - low) / 2
        half = max(high - mid, mid - low)
        at_mid = value(mid)
        # Bound A: move every hit as close as the cell allows.
        near = -2.0 * math.fsum(
            math.log(math.hypot(1.0, max(0.0, abs(u - mid) - half))) for u in units)
        # Bound B: Taylor. The second derivative is at most n / 4.
        slope = 2.0 * math.fsum((u - mid) / (1.0 + (u - mid) * (u - mid)) for u in units)
        taylor = at_mid + abs(slope) * half + n * half * half / 8.0
        return -min(near, taylor), at_mid, mid, low, high

    # Every maximum lies between the outermost hits. Split the cell with the
    # highest bound until no cell can beat the best value by more than 1e-9.
    heap = [cell(min(units), max(units))]
    best_value, best = heap[0][1], heap[0][2]
    while heap and -heap[0][0] > best_value + 1e-9:
        _, _, mid, low, high = heapq.heappop(heap)
        if not low < mid < high:
            continue  # the cell is down to neighboring floats
        for part in (cell(low, mid), cell(mid, high)):
            if part[1] > best_value:
                best_value, best = part[1], part[2]
            heapq.heappush(heap, part)

    # Polish with the density-weighted mean, which never lowers the value.
    for _ in range(200):
        weights = [1.0 / (1.0 + (u - best) * (u - best)) for u in units]
        step = math.fsum(w * (u - best) for w, u in zip(weights, units))
        step /= math.fsum(weights)
        best += step
        if abs(step) <= 1e-13:
            break
    return center + py * best
