"""Exact closest approach of two piecewise-linear tracks."""

from fractions import Fraction


def _positions(track, times):
    """Yield the exact (x, y) of the track at each time of a sorted list.

    Every time must lie inside the span of the track.
    """
    i = 0
    last = len(track) - 1
    for t in times:
        while i < last and track[i + 1][0] <= t:
            i += 1
        t0, x0, y0 = track[i]
        if t == t0:
            yield Fraction(x0), Fraction(y0)
        else:
            t1, x1, y1 = track[i + 1]
            u = Fraction(t - t0, t1 - t0)
            yield x0 + (x1 - x0) * u, y0 + (y1 - y0) * u


def closest_approach(track_a, track_b):
    start = max(track_a[0][0], track_b[0][0])
    end = min(track_a[-1][0], track_b[-1][0])
    if start > end:
        return None

    times = {start, end}
    for track in (track_a, track_b):
        times.update(t for t, _, _ in track if start < t < end)
    times = sorted(times)

    # The position of drone B relative to drone A at each breakpoint.
    relative = [
        (bx - ax, by - ay)
        for (ax, ay), (bx, by) in zip(
            _positions(track_a, times), _positions(track_b, times)
        )
    ]

    rx, ry = relative[0]
    best_time = Fraction(start)
    best = rx * rx + ry * ry

    for i in range(len(times) - 1):
        rx, ry = relative[i]
        wx = relative[i + 1][0] - rx
        wy = relative[i + 1][1] - ry
        speed = wx * wx + wy * wy
        if speed == 0:
            continue  # The distance is constant, and its start was checked.
        u = -(rx * wx + ry * wy) / speed
        u = max(Fraction(0), min(Fraction(1), u))
        dx = rx + u * wx
        dy = ry + u * wy
        d2 = dx * dx + dy * dy
        if d2 < best:
            best = d2
            best_time = times[i] + u * (times[i + 1] - times[i])

    return best_time, best
