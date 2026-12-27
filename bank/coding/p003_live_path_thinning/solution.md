# Solution: live path thinning with a guaranteed error

## Clarifying questions

- Is the error measured at the same time or as a distance to the line? It is measured at the same time, so speed matters.
- Must the kept pings be a subset of the input? They must. The tag cannot invent positions.
- Do we need the fewest pings? We do not. The statement fixes a simple live rule, and Example 3 shows that it can keep more.
- Is an error of exactly `eps` fine? It is, so the comparisons include the limit.

## Brute force

Store every ping since the last kept one. For each new ping, check all the stored pings against the new segment. If a segment covers `m` pings, this takes O(m^2) time and O(m) memory. The tag does not have that memory. The tests use this version as the oracle.

## Key idea

Let the last kept ping be `(t0, x0, y0)`. A segment that starts there is described by its velocity `(vx, vy)`. A ping at time `t` with `dt = t - t0` is rebuilt well enough exactly when

```text
(x - x0 - eps) / dt <= vx <= (x - x0 + eps) / dt
(y - y0 - eps) / dt <= vy <= (y - y0 + eps) / dt
```

Each ping therefore allows a box of velocities. All pings since the last kept one are satisfied when the velocity lies in the intersection of their boxes. An intersection of boxes is again a box, so four numbers hold everything that the past can demand.

For a new ping `p`:

1. Compute the velocity from the last kept ping to `p`.
2. If it lies in the box, the segment is good. Shrink the box with the limits of `p`.
3. If it does not, keep the previous ping, start a new box there, and put the limits of `p` into the new box.

The first box after a kept ping has no limits, because there is no ping between.

## Correctness argument

**The check is exact:** The box after some pings is the set of velocities that rebuild all of them within `eps`. This is true for one ping by the inequalities above, and the intersection keeps it true for each further ping. The segment to `p` is good exactly when its velocity is in the box of the pings between.

**The output meets the limit:** When the check fails at `p`, the previous ping `q` becomes the end of the segment. The segment to `q` was checked when `q` arrived, and it was good. If `q` is the first ping after the last kept one, nothing lies between them, so the segment is good as well. The last segment ends at the last ping, and that ping also passed its check or started a new box. Every segment of the output is good.

**The numbers stay small:** Each limit is a fraction made from one ping and the last kept ping. The size of its numerator and denominator does not grow with the length of the path, so exact fractions use constant memory.

## Complexity

Each ping takes O(1) time, and the state has constant size. A kept ping is returned when the ping after it arrives, or in `finish`.

## Worked numbers

In Example 1 the limits on `vy` are `[0, 2]` after time 1, `[0, 0.5]` after time 2 and `[0, 0.333]` after time 3. The ping at time 4 needs `vy = 1`, which is outside, so the ping at time 3 is kept.

## Follow-up answers

1. **Fewest pings:** Treat each ping as a node and each good segment as an edge, then find the path with the fewest edges from the first ping to the last. Starting from each ping, one pass with a velocity box finds all good segments, so the total time is O(n^2). A box that becomes empty ends the pass early.
2. **Straight-line distance:** Each ping then allows a disk of velocities with radius `eps / dt`. An intersection of disks does not have a constant size. A simple safe choice keeps the box and uses `eps / sqrt(2)` for each axis, rounded down. The straight-line error is then at most `eps`, and the tag keeps some pings that it could have dropped.
3. **Distance to the line:** That measure ignores time. In Example 2 the three points lie on one line, so the distance is 0 for every ping. The rebuilt position at time 1 is still wrong by 4, because the animal did not move at a constant speed.
4. **Power loss:** Pings since the last kept one are lost if the tag stops before `finish`. Force the tag to keep a ping after a fixed time or a fixed number of pings. An extra kept ping never breaks the limit, because the segment up to the previous ping is always good. It only costs one more message.
5. **Noise:** The guarantee compares the rebuilt path with the recorded pings. If each recorded coordinate is wrong by at most `s`, the rebuilt coordinate is within `eps + s` of the truth at the recorded times. The guarantee says nothing about the time between two recorded pings. An `eps` far below `s` spends messages on noise.

## Pitfalls

- The ping that failed the check must also limit the new box. If it does not, it can be dropped with a large error.
- The allowed velocity error is `eps / dt`, so it shrinks as the segment gets longer.
- A path with one ping must produce one ping.
- Floating-point limits can reject an error of exactly `eps`.
- A later ping can fit the old box again after one failure. The rule does not wait for it, because waiting would need more memory and more delay.
