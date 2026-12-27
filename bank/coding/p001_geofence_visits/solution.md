# Solution: depot visits from noisy pings

## Clarifying questions

- Is a ping on a radius inside or outside? The statement answers this: `r_in` is INNER and `r_out` is BAND.
- Does a BAND ping break a count? It does not. It is neutral in both states.
- Which time is the start of a visit? It is the first INNER ping of the count, and the ping that confirms the visit comes later.
- Are the pings sorted? They are, and no two share a timestamp.
- What happens to an open visit when the signal stops? It closes as `"lost"`, and a new visit needs a fresh count.

## Brute force

For every ping, look back over the earlier pings to find the last confirmed change of state, and recompute both counts. This takes O(n^2) time in the worst case. It repeats work, because the state after ping `i` depends only on the state after ping `i - 1` and on ping `i`.

## Key idea

The idea is hysteresis: the condition to enter is stricter than the condition to stay. Two radii handle errors in space, and two counts handle single bad pings. The machine has two states, closed and open. It stores one count, one start time, one end time and the time of the last ping.

The end time needs some care. While the OUTER count is zero, every ping moves the end forward. Once an OUTER run starts, the end is frozen. A BAND ping inside the run does not change the count, so it does not move the end either. An INNER ping clears the run and moves the end to its own time.

Distances are compared as squared integers, so no square root is needed and the result is exact.

## Correctness argument

The proof is by induction over the pings. The claim is that after each ping the stored fields match the definitions in the statement:

1. If no visit is open, `count` is the number of INNER pings since the last reset, and `start` is the time of the first one.
2. If a visit is open, `count` is the number of OUTER pings since the last INNER ping or since the opening. The field `end` is the last ping before the first of those OUTER pings, or the last ping when the count is zero.

Both claims hold before the first ping. Each branch of `push` changes the fields exactly as one rule says, so they hold after each ping. The silence branch reports the open visit and resets the state before it handles the new ping, which matches the rule that the new ping starts a new list. A visit is therefore reported exactly when a rule closes it, with the right start and end.

One ping can close at most one visit. A ping after a silence can close the old visit and add to a new count, but it is INNER in that case, so it cannot also close a new visit.

## Complexity

Time is O(n) with O(1) work for each ping. The extra memory is O(1), plus the output.

## Follow-up answers

1. **Streams:** `VisitTracker` already works one ping at a time. Each truck needs about five small fields. If one state takes 100 bytes, a million trucks need about 100 MB, so the state fits in memory or in a keyed state store. Partition by truck so that one worker sees all of a truck's pings in order. A timer must also close visits for a truck that goes silent forever, because no later ping will trigger the silence rule.
2. **Late pings:** Hold pings in a small heap for each truck and release them when a watermark passes. The wait trades delay for accuracy. A ping that arrives after the watermark can be dropped and counted, or the affected visit can be recomputed from stored pings.
3. **Choosing the parameters:** Measure the position error on trucks that are known to be parked. The band `r_out - r_in` should be wider than a typical error, so that a parked truck does not reach both sides. Higher counts remove more false visits and delay the confirmation. For example, with one ping every 30 seconds and `enter_count = 3`, the visit is confirmed 60 seconds after its first INNER ping. Tune the values on labeled visits, and report missed and false visits separately.
4. **Many depots:** Put the depots in a uniform grid with cells at least as wide as the largest `r_out`. A ping then only needs the depots in its own cell and the eight cells around it. Every open visit and every pending count must also receive the ping, even if the truck has moved far away. A small set of active depots for each truck covers this.
5. **Polygons:** Replace the distance with the signed distance to the polygon boundary. INNER becomes "inside by at least a margin", and OUTER becomes "outside by more than a margin". The state machine does not change.

## Pitfalls

- A single radius makes a parked truck flicker between inside and outside.
- The confirming ping is not the start of the visit.
- Silence must also clear a count that has not opened a visit yet.
- A visit that ends in silence can have a pending OUTER run, and that run must not be part of the visit.
- A square root in floating point can put a ping on the wrong side of a radius when coordinates are large.
