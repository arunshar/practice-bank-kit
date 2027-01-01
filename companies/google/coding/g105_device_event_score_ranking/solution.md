# g105 solution: device event deduplication and ranking

**Clarifying questions:**

- When are two events the same? Here all three fields must match.
- Does `duplicates` count extra copies or repeated keys? Here it counts extra copies.
- Is the window half-open? Can it start anywhere, or only at an event?
- Can values be negative? The answer decides which shortcuts are valid.
- Does all the input arrive before the answer is needed?
- How are equal scores ordered, and are ids compared as text or as numbers?
- The reported outline had no scoring formula, so ask for it first in a real interview.

**Brute force:** Remove copies with a set. For every event of a device, scan all events of that device and add the values inside the window. One device with $m$ events costs $O(m^2)$, so the worst case is $O(n^2)$. With $n = 10^6$ that is about $10^{12}$ steps.

**Optimal approach:**

1. Keep a set of `(device_id, timestamp, value)` tuples. An event already in the set is a duplicate.
2. Group the unique events by device and sort each group by time.
3. Walk the window start from left to right. A second pointer marks the first event outside the window, and it only moves forward.
4. Keep a running sum. Add an event when the right pointer passes it, and subtract it when the start leaves it.
5. Sort the devices by the key `(-score, device_id)`.

The key insight is that both edges of the window only move forward in time. Each event is added once and subtracted once.

Two events can share a timestamp. The second of them is then scored as a start after the first one has been subtracted. That partial sum is never larger than the full window because values are not negative, so the maximum stays correct.

**Why it is optimal:** Any correct program has to read all $n$ events. The output is also a sorted list. Suppose every event belongs to a different device and all values are equal. The output is then the ids in sorted order, so a comparison-based method needs $\Omega(n \log n)$ comparisons. This bound does not cover methods that sort by digits or characters.

**Complexity:** Let $D$ be the number of devices and $m$ the largest group. Removing copies takes $O(n)$ expected time. Sorting the groups takes $O(n \log m)$, the window walk takes $O(n)$ and the ranking takes $O(D \log D)$. The total is $O(n \log n)$ time and $O(n)$ space. These counts treat the length of an id as a constant.

**Variants:**

- **Live board:** Keep, per device, a sorted list of distinct timestamps, the sum at each one and the best score. A new event at time $x$ changes only windows that start in $(x - 300, x]$. Values are not negative, so no window shrinks and the old best stays valid. Recompute only those windows. Timestamps are whole seconds, so this walk visits fewer than 600 distinct times. Inserting into a Python list still shifts up to $O(m)$ entries, and a balanced tree removes that cost. `ranking()` sorts on demand in $O(D \log D)$.
- **Shorter windows and negative values:** Add the values per second first. Let $P$ be the running total over the sorted times. The best window that ends at time $j$ is $P_{j+1} - \min P_i$ over the starts $i$ still within 300 seconds. A deque holds the candidate starts with increasing $P_i$, so the pass is $O(m)$ after sorting. This is the sliding window minimum idea.
- **Top k only:** Compute every score, then keep the best $k$ with `heapq.nsmallest`. The ranking step drops from $O(D \log D)$ to $O(D \log k)$.

**Follow-ups:**

1. **Why event timestamps are enough:** Take any window that holds at least one event. Move its start right to the first event inside it. No event is lost, and the right edge moves later, so events can only be added. With values of 0 or more the sum does not drop. With negative values an added event can lower the sum. The question's definition still fixes the starts, but code must then score a start only before removing any event at that second.
2. **Where the best window starts:** Store the start whenever the running sum is strictly larger than the best so far. That keeps the earliest best start. State the tie rule aloud.
3. **Input larger than memory:** Sort the file on disk by `(device_id, timestamp, value)` with an external merge sort. Copies become neighbors, so no set is needed. Then stream one device at a time and keep only the events in the current window. A burst inside one window can still be large, so add the values per second to keep at most 300 entries. Write `(device_id, score)` pairs and sort them in a second external pass. The counts line is printed first, so hold it until the first pass ends.
4. **Many machines:** Partition events by a hash of the device id. All copies of an event then reach the same machine, so each one can remove copies and score alone. Sum the three counts and merge the ranked lists. One very busy device can overload a machine. Split it by time range, and let each range also read the next 299 seconds. A range starts windows and counts events only for its own seconds, so the overlap is not counted twice. The score of a split device is the largest of its range scores, so take that maximum before you merge the ranked lists.
5. **Limited lateness:** Suppose an event arrives at most one hour behind the newest timestamp seen. Keys older than that can be dropped, because no accepted event can match them. Store keys in buckets by time and delete whole buckets. Events that are later than the limit need a stated rule, such as counting them separately.
6. **Checking AI-written code:** Run the source example first. Then check the edges at 299 and 300 seconds, copies, ties and empty input. Compare with a brute force on many small random inputs. Read the loop to confirm that the right pointer never moves back, and time it on one device with $10^6$ events.

**Pitfalls:**

- Using `<=` at the right edge includes the event at `t+300`.
- Removing copies by `(device_id, timestamp)` drops real events that have different values.
- Restarting the sum for each start gives a quadratic running time.
- Sorting with `reverse=True` on `(score, id)` also reverses the tie order.
- Comparing ids as numbers changes the order of `d10` and `d2`.
- Assuming the input is sorted by time breaks on the first late event.
- Starting the best score at 0 is wrong in the negative variant.

**How to say it in the interview:**

1. Restate the four rules and ask about copies, window edges, negative values and ties.
2. Give the quadratic method and its cost on $10^6$ events.
3. Say that the window edges only move forward, so one pass per sorted group is enough.
4. Code the set, the grouping, the pass and the ranking key in that order.
5. Trace the source example and the 299 and 300 second edges.
6. State the cost, then offer the live or disk-based version.
