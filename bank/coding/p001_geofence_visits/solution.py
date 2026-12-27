"""Depot visits from noisy pings: a two-state machine with hysteresis."""


class VisitTracker:
    """Holds the state for one truck and one depot. The state has a fixed size."""

    def __init__(self, center, r_in, r_out, enter_count, exit_count, max_gap):
        self.cx, self.cy = center
        self.in_sq = r_in * r_in
        self.out_sq = r_out * r_out
        self.enter_count = enter_count
        self.exit_count = exit_count
        self.max_gap = max_gap
        self.last_t = None
        self._reset()

    def _reset(self):
        self.is_open = False
        self.count = 0  # INNER pings while closed, OUTER pings while open
        self.start = None  # first INNER ping of the count, or the visit start
        self.end = None  # last ping before the current run of OUTER pings

    def push(self, t, x, y):
        """Handle one ping and return the visit it closes, or None."""
        closed = None
        if self.last_t is not None and t - self.last_t > self.max_gap:
            if self.is_open:
                closed = (self.start, self.end, "lost")
            self._reset()
        self.last_t = t

        d_sq = (x - self.cx) ** 2 + (y - self.cy) ** 2
        inner = d_sq <= self.in_sq
        outer = d_sq > self.out_sq

        if not self.is_open:
            if inner:
                if self.count == 0:
                    self.start = t
                self.count += 1
                if self.count == self.enter_count:
                    self.is_open = True
                    self.count = 0
                    self.end = t
            elif outer:
                self.count = 0
            return closed

        if outer:
            self.count += 1
            if self.count == self.exit_count:
                closed = (self.start, self.end, "left")
                self._reset()
            return closed
        if inner:
            self.count = 0
        if self.count == 0:
            self.end = t
        return closed

    def finish(self):
        """Return the visit that is still open, or None."""
        if self.is_open:
            return (self.start, self.end, "open")
        return None


def detect_visits(pings, center, r_in, r_out, enter_count, exit_count, max_gap):
    """Return the visits as (start, end, status) tuples in time order."""
    tracker = VisitTracker(center, r_in, r_out, enter_count, exit_count, max_gap)
    visits = []
    for t, x, y in pings:
        closed = tracker.push(t, x, y)
        if closed is not None:
            visits.append(closed)
    still_open = tracker.finish()
    if still_open is not None:
        visits.append(still_open)
    return visits
