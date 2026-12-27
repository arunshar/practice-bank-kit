"""Candidate answer for the depot visits question, written by an assistant."""

INNER, BAND, OUTER = "inner", "band", "outer"


def zone_of(x, y, center, r_in, r_out):
    d_sq = (x - center[0]) ** 2 + (y - center[1]) ** 2
    if d_sq <= r_in * r_in:
        return INNER
    if d_sq >= r_out * r_out:
        return OUTER
    return BAND


def detect_visits(pings, center, r_in, r_out, enter_count, exit_count, max_gap):
    """Return the visits as (start, end, status) tuples in time order."""
    visits = []
    start = None        # start of the open visit
    first_inner = None  # first INNER ping of the entry count
    inner_seen = 0
    outer_seen = 0
    end = None          # last ping before the current OUTER run
    prev_t = None

    for t, x, y in pings:
        if prev_t is not None and t - prev_t > max_gap:
            # The signal was lost, so an open visit cannot continue.
            if start is not None:
                visits.append((start, prev_t, "lost"))
                start = None
                inner_seen = 0
            outer_seen = 0
        prev_t = t

        zone = zone_of(x, y, center, r_in, r_out)

        if start is None:
            if zone == INNER:
                if inner_seen == 0:
                    first_inner = t
                inner_seen += 1
                if inner_seen == enter_count:
                    start = first_inner
                    end = t
                    outer_seen = 0
            elif zone == OUTER:
                inner_seen = 0
        elif zone == OUTER:
            outer_seen += 1
            if outer_seen == exit_count:
                visits.append((start, end, "left"))
                start = None
                inner_seen = 0
                outer_seen = 0
        else:
            if zone == INNER:
                outer_seen = 0
            if outer_seen == 0:
                end = t

    if start is not None:
        visits.append((start, end, "open"))
    return visits
