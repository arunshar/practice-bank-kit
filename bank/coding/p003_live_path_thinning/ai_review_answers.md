# Review answers: live path thinning

The candidate has three planted bugs. Each input below fails because of one bug only. If you fix that bug and leave the others, the input passes.

## Bug 1: the failing ping does not limit the new segment

When the check fails, `push` starts a new segment and returns at once. The new ping never reaches `_limits`, so nothing stops the code from dropping it later.

```text
eps      = 1
pings    = [(0, 0, 0), (1, 0, 0), (2, 5, 0), (3, 0, 0)]
expected = [(0, 0, 0), (1, 0, 0), (2, 5, 0), (3, 0, 0)]
actual   = [(0, 0, 0), (1, 0, 0), (3, 0, 0)]
```

The base station rebuilds `x = 0` at time 2, and the true value is 5.

**Fix:** After the failure, set `self.x_range, self.y_range = self._limits(ping)` in place of `None`. The anchor must be updated first.

## Bug 2: the velocity limits ignore the elapsed time

`_limits` uses `vx - self.eps` and `vx + self.eps`. A velocity error grows into a position error over time, so the allowed velocity error is `eps / dt`. The bug stays hidden while `dt` is 1.

```text
eps      = 1
pings    = [(0, 0, 0), (10, 0, 0), (20, 6, 0)]
expected = [(0, 0, 0), (10, 0, 0), (20, 6, 0)]
actual   = [(0, 0, 0), (20, 6, 0)]
```

The rebuilt value at time 10 is 3, and the true value is 0.

**Fix:** Compute `slack = Fraction(self.eps, dt)` and use it in all four limits.

## Bug 3: a path with one ping is sent twice

`push` stores the first ping as `previous`, and `finish` returns `previous` without asking whether it was already kept.

```text
eps      = 1
pings    = [(5, 1, 1)]
expected = [(5, 1, 1)]
actual   = [(5, 1, 1), (5, 1, 1)]
```

The same defect shows when a caller uses `finish` twice, because the second call must return `None`.

**Fix:** Replace the body of `finish` with these two lines:

```python
last, self.previous = self.previous, self.anchor
return None if last is self.anchor else last
```

## What a strong review also says

- A property test finds the first two bugs without any expected output. It thins a random path, rebuilds the position at every recorded time and checks that no error is larger than `eps`.
- That property test needs uneven time steps. With a step of 1 and short segments, the second bug is easy to miss.
- The property test does not find the third bug, because a repeated ping does not change the rebuilt path. A test that compares the output with a simple oracle does find it.
- The function `_fits` repeats the velocity computation of `_limits`. One shared helper would make both easier to check.
