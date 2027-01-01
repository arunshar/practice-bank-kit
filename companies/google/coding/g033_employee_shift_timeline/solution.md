# g033 solution: Employee shift coverage timeline table

Notation: m is the number of shift records, E is the number of distinct event times (E <= 2m), and S is the total output size, the sum of roster lengths over all reported pieces. The bound on S is O(m^2) in the worst case, because m shifts can all overlap across m pieces. I treat IDs and names as short, so comparing or copying one counts as one step.

Version A prints only the covered pieces, with counts and IDs. Version B returns the full timeline with gaps, and its rows hold only a name, a start and an end.

**Clarifying questions:**

1. Is the interval half-open, so a shift ending at t and one starting at t do not overlap? (Yes, per the source.)
2. Should a piece be reported when nobody is on duty? (Version A prints nothing for a gap. Version B reports the gap with an empty list.)
3. In what order do the people inside one piece appear? (Version A sorts by employee ID. I assume string order and accept a key function. The example for version B uses start order, and it does not show what happens when two shifts start together, so I ask. I keep input order in that case.)
4. Can one employee appear in several shifts, and can those shifts touch? (Yes, they can touch but never overlap.)
5. Should touching pieces with the same roster merge? (Not in the base task, and V2 covers it.)
6. Is the input small enough to hold in memory? (Yes, m is at most 2 * 10^5.)

**Brute force:** Collect all event times and sort them. For each neighboring pair [a, b), scan all m shifts and keep those with start <= a and b <= end, then sort the roster. This costs $O(E \cdot m + S \log m)$. The first term alone is about $8 \cdot 10^{10}$ checks when m = 2 * 10^5 and E = 2m, which is too slow. Space is $O(m)$ beyond the output.

**Optimal approach:** Sweep the timeline once in time order and keep the current roster up to date. The steps below describe version A, and the changes for version B follow them.

1. Group events by time. For each time t, keep the list of employees who start at t and the set of IDs that end at t.
2. Sort the distinct event times.
3. At each time t, first drop every ID that ends at t, then add every employee who starts at t. Removals go first because the intervals are half-open.
4. If the roster is not empty and a next time exists, emit the piece [t, next_t) with the roster.

The key insight is that the roster only changes at event times, so each piece is fully described by the roster after processing its left endpoint.

To keep the roster sorted by ID cheaply, the code does not re-sort it at each piece. It filters out removed IDs in one linear pass, sorts only the new arrivals at t, and merges the two sorted lists. That step costs $O(k + r + a \log a)$, where k is the old roster size, r the removals and a the additions. The $O(k)$ term is at most the size of the piece printed just before t, so it folds into S.

**Version B:** The sweep is the same, and three details change.

1. Emit a segment for every pair of neighboring times, even when the list of people is empty. This produces the gap `[80, 100, []]` in the source example.
2. Keep the list in start order. New arrivals have the latest start so far, so they go at the end of the list and no merge is needed.
3. Store each person's end time beside the name. At time t, the people who stay are the ones whose end is greater than t. So the code needs no table of leavers.

```python
on_shift = []
for left, right in zip(times, times[1:]):
    on_shift = [(name, end) for name, end in on_shift if end > left]
    on_shift += joins.get(left, [])
    timeline.append([left, right, [name for name, _end in on_shift]])
```

The times are distinct after sorting, so a segment of length zero cannot appear. When John ends at 50 and Peter starts at 50, the filter drops John before Peter joins. See `roster_timeline`.

**The heap version:** V5 sorts shifts by start and keeps a min-heap of (end, id). The next boundary is the smaller of the next start and the heap top. It pops every end equal to t, pushes every start equal to t, and updates the roster with the same filter-and-merge step. The interviewer expected a different solution than the heap. The source does not say which one, and the grouped sweep is only a guess. Both give identical output for version A.

**Why it is optimal:** Any correct algorithm must print the output, so it needs $\Omega(S)$ time. Distinct event times must come out in sorted order, and sorting arbitrary integers in the comparison model needs $\Omega(m \log m)$ time, because the output order of the pieces reveals the sorted order of the endpoints. The sweep matches $O(m \log m + S)$, so it is optimal up to constants.

**Complexity:** Time is $O(m \log m + S)$ for both versions. The $m \log m$ term covers sorting event times and, in version A, sorting arrivals. The S term covers building and printing rosters. In version B the filter at time t reads the list that was just reported, so its total cost is also at most S. There are at most $2m - 1$ segments, so the empty ones add only $O(m)$. Extra space is $O(m)$ for the event maps and the roster, plus the output itself. In the heap version, each shift is pushed once and popped once, so there are exactly m pushes and m pops, each $O(\log m)$, for $O(m \log m)$ heap work in total. The heap never holds more than m entries.

**Variants:**

These belong to version A.

1. **V1 on-call consolidation:** Sort shifts by start and merge any shift whose start is at most the current span's end. Touching spans merge because coverage has no gap. This takes $O(m \log m)$ time and $O(m)$ space. See `merged_coverage`.
2. **V2 compressed timeline:** Run the base sweep, then merge neighboring pieces that touch and share an identical roster. This adds $O(S)$ time. See `compress_timeline`.
3. **V3 counts only:** Use a difference map with +1 at each start and -1 at each end, then sweep sorted times with a running sum. This takes $O(m \log m)$ time with no S term. The maximum running sum answers Meeting Rooms II. See `count_timeline` and `max_on_duty`.
4. **V4 point queries:** Build the piece list once, then binary search on piece starts for each query. Build costs $O(m \log m + S)$, and each query costs $O(\log m + k)$, where k is the answer size. See `OnDutyIndex`.
5. **V5 heap formulation:** See `coverage_timeline_heap` and the description above. It has the same bound and the same output.

**Follow-ups:**

1. **Complexity with every variable defined:** I say "O(m log m + S) time, where m is the number of records and S is the sum of roster sizes over printed pieces, and O(m) extra space." I add that S can reach $\Theta(m^2)$ when all shifts overlap and their times are distinct, so no algorithm can beat quadratic output in that case.
2. **Heap pushes and pops:** Each shift causes one push when its start is reached and one pop when its end is reached. That gives m pushes and m pops, each $O(\log h)$ with h the heap size, and h is at most the peak number on duty. The peek at the heap top is $O(1)$. Total heap work is $O(m \log m)$.
3. **Removals before additions:** A shift ending at t is not on duty at t. If additions went first, a piece starting at t would wrongly include the leaving employee. Worse, a back-to-back handoff for one employee would add the new shift and then remove the same ID, dropping someone who is still on duty.
4. **Sorted roster without full re-sorts:** The filter pass keeps the old roster's order, so only the arrivals need sorting. A merge of two sorted lists is linear. A balanced tree or a sorted container would also work with $O(\log k)$ inserts, but Python's standard library lacks one, and the merge is cheaper overall because printing already costs $O(k)$ per piece.
5. **Order of names in version B:** I ask, because the statement does not say. The example matches start order, and it does not match alphabetical order, since Mary comes before John. Start order is also the cheapest, because arrivals go at the end of the list. For alphabetical order or ID order, I would merge the arrivals in as version A does.
6. **Compared with Meeting Rooms:** Both problems use the same start and end events, and in both the ends are handled before the starts at equal times. Meeting Rooms needs only a running count and its maximum, so it costs $O(m \log m)$ with no S term. Here the output is the whole timeline with names, so the code must keep the people and not only how many there are.

**Pitfalls:**

1. Adding before removing at the same time breaks half-open semantics and breaks back-to-back shifts for one employee.
2. Printing a piece after the last event time leads to an index error or a fake piece.
3. The two versions treat gaps in opposite ways. Version A must print nothing for a gap, and version B must return the gap with an empty list.
4. Re-sorting the full roster at every piece adds a $\log$ factor to the S term.
5. Using `bisect.insort` and `list.remove` per event can cost $O(k^2)$ when many shifts end at the same time.
6. Comparing IDs as strings puts "E10" before "E2". Ask which order is wanted.
7. Keying the active set by name breaks when two employees share a name. Version A has IDs, so key it by ID. Version B has no IDs, so keep one entry per row.
8. In version B, appending the same list object to every segment is a bug. Later changes to that list would change earlier segments, so build a new list each time.
9. Merging V1 spans with a strict less-than check leaves touching spans like [1, 3) and [3, 5) split, even though coverage is continuous.

**How to say it in the interview:**

1. "Each shift is [start, end), so the roster only changes at start and end times. I will sweep those times in sorted order."
2. "At each time I remove the shifts that end there before I add the shifts that start there, because the intervals are half-open."
3. "Do you want the gaps where nobody works? If yes, I emit every piece, and a gap has an empty list. If not, I skip a piece when the roster is empty."
4. "I keep the roster sorted by filtering out leavers and merging in the sorted arrivals, so I never re-sort the whole roster."
5. "Time is O(m log m + S), where m is the number of records and S is the total roster output. Space is O(m) extra. A heap of end times gives the same bound with m pushes and m pops."
6. "Then I test the example, a gap, a same-time handoff for one employee, and identical start times."

**Note on the source examples:** The code reproduces both reported examples exactly, so neither needed a correction.
