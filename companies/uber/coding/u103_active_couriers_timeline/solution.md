# u103 solution: Timeline of how many couriers are active

**Clarifying questions:**

- Does a courier that stops at 3 overlap one that starts at 3? The pairs are half-open, so they do not overlap.
- When one courier replaces another at the same moment, do you want one segment or two? The rule about count changes gives one.
- Should stretches with no courier appear with a count of 0? The source leaves them out.
- Are the pairs sorted, and can the list be empty?
- Do you need only the count, or also which couriers are active?

**Brute force:** Collect all start and end times and sort them. For each pair of neighboring times, count the couriers that cover the whole stretch. Then join neighbors with the same count. There are up to $2n - 1$ stretches and $n$ couriers, so this takes $O(n^2)$ time. With $n = 10^5$ that is about $2 \cdot 10^{10}$ checks.

**Optimal approach:** The count can change only at a start or an end. So we do not need to look at the couriers again for each stretch. We only need the net change at each time.

1. Keep a dictionary from time to net change. Each courier adds 1 at `start` and subtracts 1 at `end`.
2. Sort the times and walk through them. Keep `running`, which is the current count, and `since`, which is the start of the open segment.
3. If the net change at a time is 0, skip that time. The open segment goes on.
4. Otherwise, close the open segment as `[since, time, running]` if `running` is above 0. Then add the change to `running` and set `since` to this time.

This trace uses `[[1,3],[3,5],[3,6]]`:

| Time | Net change | Segment closed | `running` after | `since` after |
|---|---|---|---|---|
| 1 | +1 | none | 1 | 1 |
| 3 | -1 + 2 = +1 | `[1,3,1]` | 2 | 3 |
| 5 | -1 | `[3,5,2]` | 1 | 5 |
| 6 | -1 | `[5,6,1]` | 0 | 6 |

**Why it is optimal:** The result is correct for two reasons. Between two neighboring times in the dictionary nobody starts or stops, so the count is constant there. A segment closes only at a time with a net change that is not 0, so two touching segments have different counts.

For the running time, suppose that an algorithm may only compare times. Take $n$ different integers $x_1, \dots, x_n$ in any order, and use the shifts $[2x_i, 2x_i + 1)$. No two of them touch, so the output lists all of them in sorted order. There are $n!$ possible orders, so some input needs at least $\log_2(n!)$ comparisons, which is $\Omega(n \log n)$. Integer times could also be sorted with a radix sort, which does not have to obey this bound. I would mention that and use the built-in sort.

**Complexity:** Here $n$ is the number of shifts, $p$ is the largest number of couriers active at one moment, and $S$ is the total number of ids in the output of variant 2.

| Function | Time | Space beyond the input |
|---|---|---|
| `active_couriers_timeline`, `capacity_timeline` | $O(n \log n)$ | $O(n)$, and the output has at most $2n - 1$ segments |
| `active_groups_timeline` | $O((n + S) \log n)$ | $O(n + S)$ with the output |
| `timeline_from_ordered_shifts` | $O(n \log (p + 1))$ in total | $O(p)$ |
| `CourierTimeline` | $O(n \log n)$ to build, $O(\log n)$ per `count_at` | $O(n)$ |

Dictionary operations count as expected constant time.

**Variants:**

1. **Vehicle capacity:** Add `capacity` in place of 1. The skip rule still works, because one courier with capacity 2 can be replaced by two couriers with capacity 1.
2. **Who is active:** Keep the ids that start and stop at each time, and keep a set of active ids. A shift never starts and stops at the same time, so the group changes at every time in the list. That is why no time is skipped here. The output can be large. With $n$ nested shifts it holds $n^2$ ids.
3. **Too many shifts for memory:** Keep a min-heap with the end of each open shift. When the next start is `s`, no later shift can change the count before `s`. So report every end at or before `s` first, and then report the start. Changes at the same time follow each other in this stream, so a small helper adds them up before the segment rule runs. The heap holds only the shifts that are still open, so its size never goes above $p$.
4. **Many lookups:** Store the segments and their starts. A binary search finds the last segment that has begun. If `time` is at or past its end, the time lies in a gap, and the answer is 0.

**Follow-ups:**

1. **The moment `end` also counts:** With integer times, the closed pair `[start, end]` covers the same moments as the half-open pair `[start, end + 1)`. I add 1 to each end, run the same code, and subtract 1 from each segment end before I return it. Two closed shifts `[1,5]` and `[5,7]` then overlap at 5, and the result is `[1,4,1]`, `[5,5,2]`, `[6,7,1]`.
2. **Minutes of one day:** Use an array of 1,441 net changes, one for each minute from 0 to 1,440. One pass adds the changes and one pass walks the array. The time is $O(n + T)$ for $T$ possible times, and no sort is needed. This is worse than sorting when $T$ is $10^9$.
3. **Shifts on many machines:** Each machine builds its own dictionary of net changes. Net changes can be added in any order, so a reducer sums them by time and then walks the sorted times once. If the walk is too large for one machine, split the time line into ranges. Each range also needs the count at its left border, which is the sum of all changes before it.
4. **One courier with overlapping shifts:** The base code would count that courier twice. Group the shifts by courier id, merge the overlapping or touching shifts of each courier, and then run the base code on the merged shifts. The time stays $O(n \log n)$.
5. **New shifts during reads:** Store the net changes in a sorted map. A new shift changes two entries in $O(\log n)$ time, and a full read walks the map in $O(n)$ time. If people ask only for the count at one time, use a balanced tree that stores the sum of changes in each subtree. Both an update and a lookup then take $O(\log n)$ time.
6. **The busiest time:** Return the segment with the largest count, and take the first one on a tie. The largest count is also the fewest vehicles that could serve all shifts, which is the room count in u002.

**Pitfalls:**

- Opening a segment at every event time splits `[1,5,1]` into two pieces for back-to-back shifts. Skip a time whose net change is 0.
- Sorting single events and closing a segment after each one creates segments of length 0 when several events share a time.
- Forgetting the check `running > 0` adds segments for the gaps.
- Setting `since` at a skipped time cuts off the first part of the segment.
- Reading `end` as inclusive makes the count 3 at time 3 in the second example.

**How to say it in the interview:**

1. "The pairs are half-open, so a courier that stops at 3 and one that starts at 3 do not overlap. If the count stays the same at 3, I keep one segment. Is that right?"
2. "I could count the couriers for each stretch between event times, but that is quadratic."
3. "The count changes only at starts and ends, so I store the net change per time. That also handles several events at one moment."
4. "I walk the sorted times. When the net change is not zero, I close the open segment if somebody was active, and then I update the count."
5. "Let me trace `[1,3]`, `[3,5]`, `[3,6]`. Then I will test back-to-back shifts and a gap."
6. "This takes n log n time for the sort and linear space. If the shifts arrive in start order, a heap of end times lets me produce the timeline as a stream."

**Practice:** Write the base function and trace both source examples by hand. Then test back-to-back shifts, which must give one segment, and a gap with nobody active.
