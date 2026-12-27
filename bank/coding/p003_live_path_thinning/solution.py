"""Live path thinning with an exact error bound and constant memory."""

from fractions import Fraction


class PathThinner:
    """Decides, one ping at a time, which pings to keep."""

    def __init__(self, eps):
        self.eps = eps
        self.anchor = None  # last kept ping
        self.previous = None  # last ping seen, if it is not kept yet
        self.box = None  # velocity limits: x low, x high, y low, y high

    def _velocity(self, ping):
        t0, x0, y0 = self.anchor
        dt = ping[0] - t0
        return Fraction(ping[1] - x0, dt), Fraction(ping[2] - y0, dt)

    def _fits(self, ping):
        if self.box is None:
            return True
        vx, vy = self._velocity(ping)
        x_low, x_high, y_low, y_high = self.box
        return x_low <= vx <= x_high and y_low <= vy <= y_high

    def _tighten(self, ping):
        vx, vy = self._velocity(ping)
        slack = Fraction(self.eps, ping[0] - self.anchor[0])
        limits = (vx - slack, vx + slack, vy - slack, vy + slack)
        if self.box is not None:
            limits = (
                max(self.box[0], limits[0]),
                min(self.box[1], limits[1]),
                max(self.box[2], limits[2]),
                min(self.box[3], limits[3]),
            )
        self.box = limits

    def push(self, t, x, y):
        """Handle one ping and return the ping that is now kept, or None."""
        ping = (t, x, y)
        if self.anchor is None:
            self.anchor = ping
            return ping
        kept = None
        if not self._fits(ping):
            kept = self.anchor = self.previous
            self.box = None
        self._tighten(ping)
        self.previous = ping
        return kept

    def finish(self):
        """Return the last ping if it still has to be kept, or None."""
        last, self.previous = self.previous, None
        return last


def thin_path(pings, eps):
    """Return the kept pings as a list."""
    thinner = PathThinner(eps)
    kept = [thinner.push(*ping) for ping in pings]
    kept.append(thinner.finish())
    return [ping for ping in kept if ping is not None]
