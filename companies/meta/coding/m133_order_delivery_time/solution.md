# m133: Estimated delivery time per order (solution)

**Source notes:** The source tags this problem as hash table, simulation and graph. The source gave no hint and no solution, so the approach below is mine.

**Clarifying questions:**

- Is each driver's log in time order, even though drivers are interleaved? The source says yes.
- Does the first `travel` of a driver cost anything? The source says no.
- Can a pickup come before the first `travel`? The source does not say. I assume yes, and that first `travel` still costs nothing.
- Do I use the listed time of a pair, or the quickest route through other places? I use the listed time.
- Can an order move to another driver? I assume no.
- Should a broken log raise an error, or should I skip the bad order and report it?

**Brute force:** Keep the set of held orders for each driver. On every drive, add the drive time to each order in the set. The cost is $O(M + N \cdot h)$, where $h$ is the largest number of orders held at once. In the worst case $h$ grows with $N$, so the cost is $O(M + N^2)$. With $N = 10^5$, a third of the log can be pickups and a third can be drives. That is about $33{,}000 \times 33{,}000 \approx 1.1 \times 10^9$ additions, which is far too slow in Python.

**Optimal approach:** Give each driver an odometer that counts driven minutes. A drive adds to the odometer only, so it costs one update however many orders are in the car. At pickup, store the driver's reading with the order. At dropoff, the answer is the current reading minus the stored reading. The difference is correct because the odometer grew by exactly the drives between those two events.

The steps are these:

1. Load the travel times into a dictionary keyed by the sorted pair, so that one entry serves both directions.
2. For each driver, keep the last location and the odometer. The solution also keeps a count of held orders.
3. On `travel`, add the pair's time if the driver has a previous location, the location changed and the driver holds an order. Then store the new location.
4. On `pickup`, save `(driver, reading)` under the order id.
5. On `dropoff`, subtract the saved reading from the current one.
6. Sort the order ids for the output.

The sums do not need the held-order count, because minutes added while the car is empty cancel in the subtraction. The count lets the code skip the lookup for an empty drive, so a missing pair does not matter there.

**Why it is optimal:** Any event can change the answer, so a correct program must read all $N$ events in the worst case. Any of the $M$ time lines can be the one that a drive needs, so it must read those too. The output lists $K$ orders in ascending id. With arbitrary ids and comparisons only, that ordering needs $\Omega(K \log K)$ time in the worst case, because it sorts the ids. The solution matches these bounds, with dictionary operations counted as expected constant time.

**Complexity:** The time is $O(N + M + K \log K)$ expected, where $K \le N/2$ is the number of orders. The space is $O(N + M)$.

**Variants:**

- **Live lookup:** The same state answers a live question. A delivered order returns its stored result. An open order returns its driver's current reading minus the saved one. Each event and each lookup costs $O(1)$ expected.
- **Roads with detours:** Only the drive time changes. Run Dijkstra's algorithm from a start location the first time it is needed, and cache the result. With $V$ locations, $M$ roads and $S$ distinct start locations, the cost is $O(S (V + M) \log V)$ plus the log scan. The cache holds up to $O(SV)$ entries. This can be too large when $S$ and $V$ are both large. Then I would ask how many distinct pairs really occur, and search once per pair with an early stop.

**Follow-ups:**

1. **Many held orders:** A drive updates one number, so the number of held orders does not affect its cost. Each order costs constant work at pickup and at dropoff.
2. **Log larger than memory:** One pass is enough. I keep the travel times, one small record per driver and one record per open order. I write each result out at its dropoff. Memory then follows the number of drivers and open orders. The check for a reused order id needs the set of closed ids, so I would move that check to a separate job. Sorted output needs an external sort at the end.
3. **Timestamps, late rows and repeats:** I drop repeats by an event id, or by the whole row. I group rows by driver and sort each group by timestamp. For a stream, I hold rows until a watermark (a promise that older rows are unlikely to arrive) has passed. A row that arrives after that must trigger a recomputation of the affected orders. I would also ask whether the business wants elapsed time from the timestamps, which includes waiting as well as driving.
4. **SQL or batch:** The same idea becomes a window query. Take the travel rows, use `LAG` per driver to get the previous location, and join to the travel times. Then take a running `SUM` of minutes per driver over all events. Each order's time is the sum at dropoff minus the sum at pickup. The log needs a sequence column, because a table has no row order. In Spark, the work partitions by driver, and one very busy driver causes skew.
5. **Bad inputs:** I check unknown actions, repeated pickups, a dropoff without a pickup, orders that stay open, missing pairs, conflicting times and negative values. In an interview I raise an error. In a production pipeline I would send the bad order to a reject table and keep processing the others.

A query for follow-up 4 follows. The tests in this folder do not run it. I ran it once in SQLite on Example 1.

```sql
-- events(seq, driver_id, action, value), times(a, b, t) with each pair once per direction
WITH prev AS (
  SELECT seq, value AS loc,
         LAG(value) OVER (PARTITION BY driver_id ORDER BY seq) AS from_loc
  FROM events WHERE action = 'travel'
),
drive AS (
  SELECT p.seq, CASE WHEN p.from_loc IS NULL OR p.from_loc = p.loc THEN 0
                     ELSE t.t END AS minutes
  FROM prev p LEFT JOIN times t ON t.a = p.from_loc AND t.b = p.loc
),
reading AS (
  SELECT e.action, e.value,
         SUM(COALESCE(d.minutes, 0))
           OVER (PARTITION BY e.driver_id ORDER BY e.seq) AS odometer
  FROM events e LEFT JOIN drive d ON d.seq = e.seq
)
SELECT value AS order_id,
       MAX(CASE WHEN action = 'dropoff' THEN odometer END)
     - MAX(CASE WHEN action = 'pickup' THEN odometer END) AS minutes
FROM reading WHERE action <> 'travel'
GROUP BY value ORDER BY value;
```

The query uses standard window functions, so I expect it to work in PostgreSQL, but I have not run it there. It assumes a clean log. A missing pair counts as 0 here, while the Python code raises an error when an order is on board.

**Pitfalls:**

- Looping over every held order on every drive is the quadratic trap.
- The first `travel` of a driver must cost nothing. Do not default the previous location to 0, because 0 is a real location.
- Test `previous is not None`, and not `if previous`, for the same reason.
- State is per driver. One shared position or total mixes the drivers.
- The pair is symmetric, so look it up in one fixed order.
- Sort order ids as numbers. As strings, `"10"` would come before `"9"`.
- An order with no drive still appears with time 0.
- A third location may give a quicker route than the listed pair. The base problem does not use it.

**How to say it in the interview:**

1. "Each driver is independent, so I keep separate state per driver and read the log once."
2. "The simple way adds every drive to every held order. That is quadratic when a driver holds many orders."
3. "I keep a running total of driven minutes per driver. An order's time is the total at dropoff minus the total at pickup."
4. "Before I code, I confirm the first travel, the same location and a missing pair."
5. "The time is linear in events and travel lines, plus sorting the order ids."
6. "I will trace the example. Order 101 starts at reading 0, one drive of 20 follows, and the result is 20."
