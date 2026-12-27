"""Candidate answer for the live path thinning question, written by an assistant."""

from fractions import Fraction


class PathThinner:
    def __init__(self, eps):
        self.eps = eps
        self.anchor = None
        self.previous = None
        self.x_range = None
        self.y_range = None

    def _limits(self, ping):
        """Velocities that pass close enough to this ping, for each axis."""
        dt = ping[0] - self.anchor[0]
        vx = Fraction(ping[1] - self.anchor[1], dt)
        vy = Fraction(ping[2] - self.anchor[2], dt)
        return (vx - self.eps, vx + self.eps), (vy - self.eps, vy + self.eps)

    def _fits(self, ping):
        if self.x_range is None:
            return True
        dt = ping[0] - self.anchor[0]
        vx = Fraction(ping[1] - self.anchor[1], dt)
        vy = Fraction(ping[2] - self.anchor[2], dt)
        return (
            self.x_range[0] <= vx <= self.x_range[1]
            and self.y_range[0] <= vy <= self.y_range[1]
        )

    def push(self, t, x, y):
        """Handle one ping and return the ping that is now kept, or None."""
        ping = (t, x, y)
        if self.anchor is None:
            self.anchor = self.previous = ping
            return ping

        if not self._fits(ping):
            # The old segment ends at the previous ping, so start a new one.
            self.anchor = self.previous
            self.x_range = self.y_range = None
            self.previous = ping
            return self.anchor

        new_x, new_y = self._limits(ping)
        if self.x_range is None:
            self.x_range, self.y_range = new_x, new_y
        else:
            self.x_range = (
                max(self.x_range[0], new_x[0]),
                min(self.x_range[1], new_x[1]),
            )
            self.y_range = (
                max(self.y_range[0], new_y[0]),
                min(self.y_range[1], new_y[1]),
            )
        self.previous = ping
        return None

    def finish(self):
        """Return the last ping of the path."""
        return self.previous


def thin_path(pings, eps):
    """Return the kept pings as a list."""
    thinner = PathThinner(eps)
    kept = []
    for ping in pings:
        result = thinner.push(*ping)
        if result is not None:
            kept.append(result)
    last = thinner.finish()
    if last is not None:
        kept.append(last)
    return kept
