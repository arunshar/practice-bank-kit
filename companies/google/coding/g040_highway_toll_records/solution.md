# g040 solution: Highway toll record processing

**Clarifying questions:**

- Are the records guaranteed to be in time order, or must I sort them first?
- Is the fare table directed, so fare[a][b] can differ from fare[b][a]?
- If a plate shows up twice in a row at the same checkpoint, does it pay fare[c][c]?
- Do you want one total, or a bill per vehicle?
- How large can the total get, and do I need to worry about overflow?
- Should I validate checkpoint IDs and malformed lines, or can I trust the input?

**Brute force:**

For each record, scan backward through the earlier records until you find the same plate, and then add the fare from that checkpoint. In the worst case each scan walks the whole prefix, so the time is $O(M^2)$ with $O(1)$ extra space. With $M = 200{,}000$ that is about $2 \times 10^{10}$ steps, which is far too slow.

**Optimal approach:**

The only fact a record needs about the past is the plate's most recent checkpoint. So keep a hash map from plate to last checkpoint. For each record, look up the plate. If it is missing, the record is free. If it is present, add fare[prev][current]. In both cases, write the current checkpoint back into the map. The fare table lookup is a constant-time array index.

**Why it is optimal:**

Any correct algorithm must read every one of the $M$ records, because changing any single record can change the answer. That gives a lower bound of $\Omega(M)$, and the hash-map pass meets it with $O(1)$ expected work per record. Reading the $N \times N$ table costs $O(N^2)$, which is at most 40,000 numbers and is also required to parse the input.

**Complexity:**

Time is $O(N^2 + M)$ expected, counting input parsing. Extra space is $O(P)$, where $P$ is the number of distinct plates, plus the $O(N^2)$ table itself. The text parser `parse_and_solve` also holds every input token at once, so it uses $O(N^2 + M)$ space. The total can reach $(M-1) \cdot 10^6 \approx 2 \times 10^{11}$, so in C++ or Java the accumulator must be a 64-bit integer (long long or long). Python integers never overflow.

**Variants:**

- **Per-vehicle bill:** keep a second map from plate to running bill and add each charge there. The time and space stay the same. See `per_vehicle_toll`.
- **Streaming processor:** wrap the map and the running total in a class with a `process(plate, checkpoint)` method that returns the charge. This is the same loop body, called once per arriving record. See `TollProcessor`.
- **Raw text input:** split the whole input into tokens once, read N and M, read $N^2$ fares, and then read M plate and checkpoint pairs. Reading all tokens at once is much faster than reading line by line in Python. See `parse_and_solve`.
- **Multi-day log:** clear the map whenever the day number changes. Memory is then bounded by the distinct plates in one day. See `total_toll_multiday`.

**Follow-ups:**

1. **Total size:** the worst case is about $2 \times 10^{11}$, which exceeds the 32-bit limit of about $2.1 \times 10^9$. Use a 64-bit signed integer, which holds up to about $9.2 \times 10^{18}$, so there is a large safety margin.
2. **Unbounded stream:** a plate's entry only matters until the next free point. With a daily reset, clear the map at midnight. Without one, evict plates that have not been seen for a set time window, using an LRU or a time-bucketed structure. If eviction is allowed, the business must decide what an evicted plate pays when it returns, and the usual answer is to treat it as a new trip.
3. **Slightly out-of-order records:** buffer records in a min-heap keyed by timestamp, and release a record only when the watermark (the newest timestamp minus the allowed lateness) passes it. Records later than the allowed lateness go to a correction path that recomputes that plate's charges.
4. **Many machines:** partition the records by a hash of the plate. Every record for one plate then lands on the same worker, and each worker keeps its own map in time order. The global total is the sum of the per-worker totals. Partitioning by checkpoint would break correctness, because one plate's consecutive records would sit on different workers.
5. **Bad input:** reject a checkpoint outside $[0, N-1]$, a non-square table, or a truncated record list with a clear error. In a production system, send bad records to a dead-letter queue and keep processing, so one bad line does not stop billing.
6. **Object-oriented design:** a `FareTable` class owns the matrix and its lookups. A `VehicleState` store owns the plate to last checkpoint map. A `TollProcessor` uses both and emits a `Charge` event per record. Billing, persistence and payment become separate services that consume those events (see g088).

**Pitfalls:**

- Using a 32-bit accumulator in C++ or Java overflows silently on large inputs.
- Swapping the index order, so the code reads fare[current][prev], gives wrong answers because the table is directed.
- Forgetting to update the last checkpoint after charging means every later record charges from the first checkpoint.
- Charging the first record of a plate, for example by defaulting the previous checkpoint to 0, adds fare[0][c] by mistake.
- Treating a repeat at the same checkpoint as free is wrong when fare[c][c] is nonzero, so read it from the table.
- Reading 200,000 lines with `input()` in Python can be slow, so read all of standard input at once.

**How to say it in the interview:**

1. Restate the rule: the first record per plate is free, and each later record costs fare[previous][current] in the directed table.
2. Mention the brute force of scanning backward for each record, and say it is $O(M^2)$ and too slow for 200,000 records.
3. Point out that each record needs only the plate's last checkpoint, so a hash map from plate to last checkpoint gives one $O(M)$ pass.
4. Call out the overflow risk early, show that the total can reach about $2 \times 10^{11}$, and choose a 64-bit accumulator.
5. Walk through the 18-toll example by hand, including the directed lookup and the free first records.
6. Close with the extensions: per-plate bills, a streaming class, a daily reset, and partitioning by plate across machines.

**Note on the source examples:**

The record gives the rules, the constraints and the input format, but it does not include a numeric sample. The examples in question.md are constructed from the stated rules, so no source example needed correction.
