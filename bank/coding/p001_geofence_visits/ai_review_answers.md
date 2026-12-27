# Review answers: depot visits

The candidate has three planted bugs. Each input below fails because of one bug only. If you fix that bug and leave the others, the input passes.

All inputs use `center = (0, 0)`, `r_in = 10`, `r_out = 15`, `enter_count = 2`, `exit_count = 2` and `max_gap = 60`.

## Bug 1: the outer radius belongs to the wrong zone

`zone_of` tests `d_sq >= r_out * r_out`. The rule says that a ping is OUTER only when `d > r_out`, so a ping exactly on the outer radius is BAND.

```text
pings    = [(0, 0, 0), (10, 0, 0), (20, 15, 0), (30, 15, 0)]
expected = [(0, 30, "open")]
actual   = [(0, 10, "left")]
```

**Fix:** Change `>=` to `>`.

## Bug 2: silence does not clear the entry count

The line `inner_seen = 0` sits inside `if start is not None`. When no visit is open, one INNER ping before the silence still counts after it. The code then reports a visit that covers a period with no signal.

```text
pings    = [(0, 0, 0), (100, 0, 0)]
expected = []
actual   = [(0, 100, "open")]
```

**Fix:** Move `inner_seen = 0` out of the inner `if`, next to `outer_seen = 0`.

## Bug 3: a lost visit gets the wrong end time

The silence branch reports `prev_t`, the time of the last ping. If that ping was OUTER, the end must be the last ping before the OUTER run.

```text
pings    = [(0, 0, 0), (10, 0, 0), (20, 40, 0), (100, 40, 0)]
expected = [(0, 10, "lost")]
actual   = [(0, 20, "lost")]
```

**Fix:** Append `(start, end, "lost")`.

## What a strong review also says

- The three exits from a visit should share one end time rule. The candidate writes the rule in two different ways, and that is how Bug 3 got in.
- The tests should place pings exactly on both radii, use a gap of exactly `max_gap`, and put a silence in every state of the machine.
- The squared integer distance is a good choice, because it avoids rounding on the radius.
