"""Decide whether a speed-limited van could have stopped at a disk during a gap."""

from math import atan2, cos, hypot, pi, sin

TIME_TOLERANCE = 1e-7


def _distance_to_segment(px, py, ax, ay, bx, by):
    dx, dy = bx - ax, by - ay
    length_sq = dx * dx + dy * dy
    if length_sq == 0:
        return hypot(px - ax, py - ay)
    s = ((px - ax) * dx + (py - ay) * dy) / length_sq
    s = min(1.0, max(0.0, s))
    return hypot(px - (ax + s * dx), py - (ay + s * dy))


def shortest_path_via_disk(ax, ay, bx, by, cx, cy, r):
    """Return the length of the shortest path from A to B that touches the disk."""
    direct = hypot(bx - ax, by - ay)
    if _distance_to_segment(cx, cy, ax, ay, bx, by) <= r:
        return direct

    # Both fixes are outside the disk. The best point is on the shorter arc
    # between the direction of A and the direction of B, seen from the center.
    angle_a = atan2(ay - cy, ax - cx)
    turn = atan2(by - cy, bx - cx) - angle_a
    if turn > pi:
        turn -= 2 * pi
    elif turn < -pi:
        turn += 2 * pi

    def slope_and_length(s):
        angle = angle_a + s * turn
        ux, uy = cos(angle), sin(angle)
        px, py = cx + r * ux, cy + r * uy
        da = hypot(px - ax, py - ay)
        db = hypot(px - bx, py - by)
        slope = 0.0
        if da > 0:
            slope += ((py - ay) * ux - (px - ax) * uy) / da
        if db > 0:
            slope += ((py - by) * ux - (px - bx) * uy) / db
        return slope * turn, da + db

    low, high = 0.0, 1.0
    for _ in range(60):
        middle = (low + high) / 2
        if slope_and_length(middle)[0] < 0:
            low = middle
        else:
            high = middle
    return max(direct, slope_and_length((low + high) / 2)[1])


def longest_stay(fix_a, fix_b, vmax, site):
    """Return the longest stop at the site in seconds, or None for a broken gap."""
    ta, ax, ay = fix_a
    tb, bx, by = fix_b
    cx, cy, r = site
    duration = tb - ta
    if hypot(bx - ax, by - ay) / vmax > duration + TIME_TOLERANCE:
        return None
    return duration - shortest_path_via_disk(ax, ay, bx, by, cx, cy, r) / vmax


def classify_gap(fix_a, fix_b, vmax, site, min_stay):
    """Return "broken", "possible" or "ruled_out"."""
    stay = longest_stay(fix_a, fix_b, vmax, site)
    if stay is None:
        return "broken"
    if stay >= min_stay - TIME_TOLERANCE:
        return "possible"
    return "ruled_out"
