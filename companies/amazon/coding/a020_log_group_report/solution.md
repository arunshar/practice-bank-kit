# a020: solution

Here $n$ is the number of lines, $d$ is the number of distinct events, and $g$ is the number of distinct (category, user) pairs. $C$ is the number of categories, and $k$ is the number of users kept in each category. The costs treat each line as having constant length.

The source leaves the format vague on purpose, so an interviewer may use another line format or sort key. The three steps of parse, group and rank stay the same. In the variants, $n$ and $d$ keep their meanings. For `summarize_groups`, $g$ is the number of groups, which are users or categories.

**Clarifying questions:**

- What separates the fields, and can a field contain that separator?
- Is an event id unique over the whole log, or only for one user?
- When an id repeats with different fields, does the first line win, or is the later one a correction?
- Do I rank by number of events or by a summed amount? How do I break ties?
- Should a damaged line be skipped, counted, or treated as an error?
- Does the log fit in memory, and is it sorted by time?
- Do timestamps carry a time zone?
- Do you want a flat list or a nested map?
- Do you need old versions of an event, for rollback or audit?

**Brute force:** For each line, scan all earlier lines to see whether its id has appeared. Then rescan the remaining events once for each (category, user) pair, and sort the pairs. This takes $O(n^2 + g d + g \log g)$ time. The test file uses this method as its check.

**Optimal approach:** The key insight is that a report row needs only two running numbers, the event count and the total. After an event has been added to its pair, only its id matters, because the id lets us recognize a repeat. One pass is therefore enough.

1. Parse the line, and skip it if it is damaged. Keep the parsing in its own function.
2. Look up the id in a set. Skip a repeat, and otherwise add the id.
3. Add the event to `totals[category][user]`, which holds `[events, total]`.
4. After the pass, go through the categories in text order. Pick the best $k$ users of each one with a heap of size $k$, using the key `(-total, user)`.

The negative total puts the largest total first, and the user name settles ties. `heapq.nsmallest` keeps at most $k$ rows and returns them sorted, so no second sort is needed.

On the example, `e1` adds 5 for `ana`, its repeat is skipped, and `e3` adds 4. The search category then holds ana 9, bob 7 and cal 7. With $k = 2$ the keys `(-9, ana)` and `(-7, bob)` win.

**Why it is optimal:** A correct algorithm must read every line on some inputs. Suppose that $n \ge 2$ and all lines are valid, and the algorithm stops without reading one of them. That line could hold a new event in a category that no other line uses, and the report would then need an extra row. It could also repeat an event that was already read, and the report would then have no such row. The algorithm gives the same answer in both cases, so it is wrong in one. This proves an $\Omega(n)$ bound, and the pass over the lines meets it in expected time. I do not claim that the ranking step is the fastest one. Quickselect can pick the top $k$ of a category with $m$ users in $O(m + k \log k)$ expected time, but it is longer to write.

**Complexity:**

| Step | Expected time | Extra space |
|---|---|---|
| Parse, remove repeats, add up | $O(n)$ | $O(d + g)$ |
| Sort the categories | $O(C \log C)$ | $O(C)$ |
| Pick the top $k$ in each category | $O(g \log (k + 1))$ | $O(k)$ beyond the output |

The total is $O(n + C \log C + g \log (k + 1))$ expected time and $O(d + g)$ space. Sorting every category in full costs $O(g \log g)$ instead. That is fine to write first, because $g$ is often far below $n$.

**Variants:**

- **Aggregate and sort:** `summarize_groups` keeps a count and the newest timestamp per group, then sorts the groups once. It takes $O(n + g \log g)$ expected time for $g$ groups, plus $O(d)$ space for the ids. The sort dominates only when $g$ is close to $n$.
- **Counts per user:** `count_by_user` is a map from user to a map from action to count. It takes $O(n)$ expected time and holds one cell per distinct (user, action) pair.
- **Keep the latest entry:** `keep_latest` holds one best timestamp per id in one pass. It needs no sorting. For real records, keep the whole record and compare its timestamp.
- **Rollback and audit:** `EventHistory` keeps a stack of versions per id. Each stack item also stores the best version up to that point. `add`, `current` and `rollback` then take $O(1)$ expected time, because popping an item restores the earlier best. The space grows with every version. Sorting first and pushing in time order also works when the whole log is known. The stack is only worth it if someone needs the old versions.
- **Report per user:** `summarize_by_user` groups by user alone and sorts every row. It takes $O(n + u \log u)$ expected time for $u$ users.
- **Rank by activity:** `build_report_by_events` changes only the ranking key, to `(-events, user)`. This is the benefit of keeping ranking apart from grouping.
- **Corrections:** `build_report_latest` cannot add an event to the totals at once, because a later line may replace it. It stores the best entry for each id and builds the totals at the end. The comparison is `>=`, so the later line wins when timestamps tie. The space is $O(d)$ full entries.
- **Time range:** `build_report_between` removes repeats first and filters second. The order matters. If the original is at time 1 and its repeat is at time 4, a report for times 3 to 9 must not count the event.

**Follow-ups:**

1. **Input too large for one machine:** Send each line to a machine chosen by a hash of the group key. Each machine counts its own users, and no user is split, so the merge only joins the tables. This is the map, shuffle and reduce pattern. `split_counts` models it with `crc32` modulo the number of parts. That is plain hashing. Consistent hashing moves far fewer keys when machines join or leave, so name it for a long-running service. In Python, do not use the built-in `hash` of a string across processes, because it changes from run to run.
2. **One very busy key:** The machine that owns a hot user gets most of the work and becomes the slow one. Salting spreads that user's lines over several machines, and a second step adds the partial counts. `split_counts` deals the lines of a hot user in turn, and `merge_counts` is the second step. Counts and sums can be merged this way. A median cannot be rebuilt from partial medians. To find hot keys, sample the input first.
3. **Damaged input:** Skip the line, count it, and keep a sample for debugging. Missing fields make a line damaged. Ask whether any field has a safe default before you fill one in. `check_quality` reports the counts.
4. **Negative counts:** Ask what a negative number means. It may be a bug or a refund. My choice is to treat it as damaged and to count it in the quality report.
5. **Time zones:** Convert every timestamp to UTC seconds as soon as you parse it, and compare only those numbers. Comparing the text is wrong when the offsets differ. Reject a timestamp with no zone, or agree on a default zone with the owner of the log. Named zones with daylight saving need the `zoneinfo` module.
6. **Ties and output shape:** Say the full sort key aloud, such as the largest total and then the smallest name. A flat list of rows keeps the order visible. A nested map is handy for lookups, so convert to it at the edge if the caller wants it.
7. **Live stream:** `LiveReport` keeps the id set and the totals between calls. An `add` takes $O(1)$ expected time, and a `report` takes $O(C \log C + g \log (k + 1))$. If queries are far more common than lines, keep a sorted structure per category, and pay $O(\log m)$ for each update. If a slightly old answer is acceptable, compute the report on a timer and serve the saved copy.
8. **Limited memory for repeats:** `build_report_short_memory` keeps counted ids in a queue ordered by time, together with a set. Before each line it drops ids that are more than `window` old. Each id enters and leaves once per counted line, so the pass stays $O(n)$ expected. The ids in memory are only those counted in the last `window` time units. The cost is accuracy, because a repeat that arrives later is counted twice. Pick the window from the longest retry delay that the producer allows. A Bloom filter is another choice, but its false positives drop real events, so it changes the totals in the other direction.
9. **Data quality:** `check_quality` counts kept, repeated, damaged and blank lines, and the four numbers add up to the number of lines. In production I would publish these counts with every report and raise an alarm when the damaged share jumps. A sample of the damaged lines helps, because a new log format often shows up there first.
10. **A file larger than memory:** Split the file by a hash of the event id into parts whose ids fit in memory. All copies of one event land in the same part, so each part removes its repeats alone. "First line wins" also holds, because splitting keeps the order. Each part writes partial sums for each (category, user) pair. If the $g$ pairs fit in memory, add the partial sums there. Otherwise split them again by a hash of (category, user), add them up, and sort the results on disk by category and total.
11. **Many machines:** No, sending only the local top $k$ from raw data can give a wrong report. Take $k = 1$. Machine 1 has ana 5 and bob 4, and machine 2 has cal 5 and bob 4. The local winners are ana and cal, but bob wins overall with 8. The safe plan has two shuffles. The first sends lines by event id to remove repeats. The second sends partial sums by (category, user), so each pair ends up whole on one machine. After that, each machine may send its top $k$ rows per category, and a final merge picks the best $k$. "First line wins" now needs an agreed order, such as timestamp and then machine number.

**Pitfalls:**

- Adding the id to the set before the line is validated lets a damaged line block a good one.
- `if not amount` rejects a valid 0. Test for `None` instead.
- `str.isdigit` accepts digits from other scripts and characters such as a superscript two. The code also checks `isascii`.
- `sorted(..., reverse=True)` on `(total, user)` reverses the names as well, so ties come out in the wrong order.
- A single heap over the whole report gives the top $k$ overall. The question asks for $k$ in each category.
- Silent skipping hides lost data, so mention the quality counts even if nobody asks.
- Storing only the latest timestamp per id loses the rest of the record. Keep the whole record.
- Comparing timestamp text with different offsets gives the wrong winner.
- The source's example keeps the latest duplicate, and the base problem here keeps the first. State your rule before you code.

**How to say it in the interview:**

1. "I will first agree on the line format, the rule for repeated ids, the ranking and the ties." Write one sample line and its expected row on the board.
2. "The direct way compares every pair of lines, which is quadratic. I can do it in one pass."
3. "A set remembers the ids, and a nested map from category to user holds a count and a total."
4. "At the end I take the top $k$ in each category with the key negative total, then name."
5. Write the parser, the pass and the ranking as three short functions. Then trace the sample with one repeat, one tie and one damaged line.
6. "It takes linear expected time plus the ranking. The id set uses the most memory, so for an endless stream I would limit it to a time window."
