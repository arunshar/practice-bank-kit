# m133: Estimated delivery time per order from driver events

**Metadata:** kind coding | topic arrays, hashing and prefix sums | difficulty not tagged | roles Data Engineer | level not stated | round onsite | reported month Dec 2026 | mentions 1

**Source:** a reported Meta interview (Dec 2026). The statement, input and output formats, limits and one example were available. The source gave no hint, no solution, no variants and no follow-ups.

## Problem

A delivery service logs what its drivers do. You get the log as a list, `order_steps`. The events of different drivers are interleaved. The events of any one driver appear in the order in which they happened.

Each event is a tuple `(driver_id, action, value)`. The `driver_id` is a string.

| `action` | `value` | Meaning |
|---|---|---|
| `"travel"` | a location id | the driver drives to that location |
| `"pickup"` | an order id | the driver collects that order at the restaurant |
| `"dropoff"` | an order id | the driver delivers that order |

Only a `travel` event names a location. You also get `travel_times`, a list of tuples `(a, b, t)`. Each one says that locations `a` and `b` are `t` minutes apart, in either direction.

The rules for time are these:

- A drive goes from the location of the driver's previous `travel` event to the location of the current one. It takes the listed time for that pair.
- A drive that starts and ends at the same location takes 0 minutes.
- A driver's first `travel` event only says where the driver starts. It takes no time.
- A driver may hold several orders at once. The time of a drive counts for every order that the driver holds during it.

The estimated delivery time of an order is the total time of the drives between its pickup and its dropoff.

Write `estimate_delivery_times(order_steps, travel_times)`. It returns a dictionary from each order id to its estimated delivery time, with the keys in ascending order.

The source also defines a text form. Write `estimate_from_text(text)`, which reads it and returns the output text:

- The input has a line `N`, then `N` lines `driver_id action value`, then a line `M`, then `M` lines `a b t`.
- The output has one line `order_id time` for each order, in ascending order id. Lines are joined with a newline, with no newline at the end.

## Examples

**Example 1 (from the source):**

Input:

```
8
A travel 2
A pickup 101
A travel 0
A dropoff 101
B travel 1
B pickup 102
B travel 0
B dropoff 102
3
0 1 10
1 2 30
0 2 20
```

Output:

```
101 20
102 10
```

**Example 2 (mine):** One driver holds two orders for part of the way.

```python
order_steps = [
    ("A", "travel", 0),
    ("A", "pickup", 7),
    ("A", "travel", 1),   # 10 minutes, order 7 is held
    ("A", "pickup", 3),
    ("A", "travel", 2),   # 30 minutes, orders 7 and 3 are held
    ("A", "dropoff", 7),
    ("A", "travel", 2),   # same location, 0 minutes
    ("A", "travel", 0),   # 20 minutes, order 3 is held
    ("A", "dropoff", 3),
]
travel_times = [(0, 1, 10), (1, 2, 30), (0, 2, 20)]
# result: {3: 50, 7: 40}
```

**Example 3 (mine):** The driver holds an order before the first `travel` event.

```python
order_steps = [
    ("A", "pickup", 5),
    ("A", "travel", 4),   # first travel, takes no time
    ("A", "travel", 9),   # 6 minutes
    ("A", "dropoff", 5),
]
travel_times = [(9, 4, 6)]
# result: {5: 6}
```

## Constraints

From the source:

- $1 \le N \le 10^5$ events.
- $M \le 10^5$ travel time lines.
- Each order is picked up once and dropped off once.
- Every location pair that is needed is provided.

Mine:

- Location ids, order ids and travel times are non-negative integers.
- A solution should finish comfortably at these limits, including a log in which one driver holds tens of thousands of orders.

## Variants

The source shows no variants. Both of these are mine.

1. **Live lookup:** Events now arrive one at a time, and a support screen may ask about any order at any moment. Write a class `LiveDeliveryBoard(travel_times)`. Its method `record(driver_id, action, value)` takes the next event. Its method `minutes_so_far(order_id)` returns the drive time of that order up to now, or its final time after the dropoff. Its method `finished()` returns a dictionary of the delivered orders and their times, with the keys in ascending order.
2. **Roads with detours:** Each tuple `(a, b, t)` is now one road, and a drive takes the quickest route, which may pass through other locations. Write `estimate_delivery_times_by_roads(order_steps, roads)`.

## Follow-ups

The source shows no follow-ups. These are mine.

1. One driver holds very many orders and drives many times. How does your running time behave?
2. The log does not fit in memory. What do you keep while you read it once?
3. The log has one row per event with a timestamp, and rows can arrive late or twice. What changes?
4. The log is a table in a warehouse. How would you compute the result in SQL or a batch job?
5. Which bad inputs would you check for, and what should happen to them?

## Assumptions

1. **Pickup before the first travel:** It is allowed. The first `travel` event still takes no time, because the earlier position is unknown.
2. **Same location:** The drive takes 0 minutes, even if a line `a a t` lists another value.
3. **Which time counts:** The base problem uses the listed time of the pair itself. It does not look for a quicker route through a third location.
4. **Needed pairs:** A pair is needed only when the driver holds at least one order during that drive. A missing needed pair raises `ValueError`. A missing pair for an empty drive is ignored.
5. **Repeated pairs:** The same pair may be listed twice, in either order, with the same time. Two different times raise `ValueError`. In the roads variant, the quicker of two roads wins.
6. **Zero time:** A travel time of 0 is valid.
7. **No drive between pickup and dropoff:** The order's time is 0, and the order still appears in the output.
8. **Broken log:** These cases raise `ValueError`: an unknown action, a second pickup of an order id (also after its dropoff), a dropoff of an order that this driver does not hold, and an order with no dropoff at the end of a batch run. The live class allows open orders.
9. **Bad values:** A negative or non-integer location id, order id or travel time raises `ValueError`. An empty or non-string driver id raises `ValueError`.
10. **Rejected events:** When `record` raises, the board keeps the state that it had before the call.
11. **Unknown order:** `minutes_so_far` raises `ValueError` for an order id that was never picked up.
12. **Empty input:** A log with no orders gives `{}`, and the text form gives an empty string.
13. **Text form:** Numbers use the ASCII digits only. Blank lines are skipped. Extra or missing lines raise `ValueError`. Driver ids hold no spaces.
