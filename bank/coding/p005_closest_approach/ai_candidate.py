"""Candidate solution written by an assistant. Review it before you trust it."""

from fractions import Fraction


def _position(track, t):
    lo, hi = 0, len(track) - 1
    while lo < hi:
        mid = (lo + hi + 1) // 2
        if track[mid][0] <= t:
            lo = mid
        else:
            hi = mid - 1
    t0, x0, y0 = track[lo]
    if t == t0:
        return Fraction(x0), Fraction(y0)
    t1, x1, y1 = track[lo + 1]
    u = Fraction(t - t0, t1 - t0)
    return x0 + (x1 - x0) * u, y0 + (y1 - y0) * u


def closest_approach(track_a, track_b):
    start = max(track_a[0][0], track_b[0][0])
    end = min(track_a[-1][0], track_b[-1][0])
    if start >= end:
        return None

    # Split the shared time span wherever the motion can change.
    times = {start, end}
    times.update(t for t, _, _ in track_a if start < t < end)
    times = sorted(times)

    relative = []
    for t in times:
        ax, ay = _position(track_a, t)
        bx, by = _position(track_b, t)
        relative.append((bx - ax, by - ay))

    rx, ry = relative[0]
    best_time, best = Fraction(start), rx * rx + ry * ry

    for i in range(len(times) - 1):
        rx, ry = relative[i]
        wx = relative[i + 1][0] - rx
        wy = relative[i + 1][1] - ry
        speed = wx * wx + wy * wy
        if speed == 0:
            continue
        # Find the minimum of the quadratic on this interval.
        u = max(Fraction(0), -(rx * wx + ry * wy) / speed)
        dx, dy = rx + u * wx, ry + u * wy
        d2 = dx * dx + dy * dy
        if d2 < best:
            best = d2
            best_time = times[i] + u * (times[i + 1] - times[i])

    return best_time, best
