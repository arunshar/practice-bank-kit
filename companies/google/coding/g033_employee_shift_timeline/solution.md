# g033 solution: Employee shift coverage timeline table

Notation: m is the number of shift records, E is the number of distinct event times (E <= 2m), and S is the total output size, the sum of roster lengths over all printed pieces. The bound on S is O(m^2) in the worst case, because m shifts can all overlap across m pieces.

**Clarifying questions:**

1. Is the interval half-open, so a shift ending at t and one starting at t do not overlap? (Yes, per the record.)
2. Should a piece be printed when nobody is on duty? (No, gaps print nothing.)
3. How do IDs sort: as strings or as numbers? I assume strings and accept a key function.
4. Can one employee appear in several shifts, and can those shifts touch? (Yes, they can touch but never overlap.)
5. Should touching pieces with the same roster merge? (Not in the base task, and V2 covers it.)
6. Is the input small enough to hold in memory? (Yes, m is at most 2 * 10^5.)

**Brute force:** Collect all event times and sort them. For each neighboring pair [a, b), scan all m shifts and keep those with start <= a and b <= end, then sort the roster. This costs $O(E \cdot m + S \log m)$, which is $O(m^2)$ and too slow at m = 2 * 10^5. Space is $O(m)$ beyond the output.

**Optimal approach:** Sweep the timeline once in time order and keep the current roster up to date.

1. Group events by time. For each time t, keep the list of employees who start at t and the set of IDs that end at t.
2. Sort the distinct event times.
3. At each time t, first drop every ID that ends at t, then add every employee who starts at t. Removals go first because the intervals are half-open.
4. If the roster is not empty and a next time exists, emit the piece [t, next_t) with the roster.

The key insight is that the roster only changes at event times, so each piece is fully described by the roster after processing its left endpoint.

To keep the roster sorted by ID cheaply, the code does not re-sort it at each piece. It filters out removed IDs in one linear pass, sorts only the new arrivals at t, and merges the two sorted lists. That step costs $O(k + r + a \log a)$, where k is the old roster size, r the removals and a the additions. The $O(k)$ term is at most the size of the piece printed just before t, so it folds into S.

The heap version (V5) sorts shifts by start and keeps a min-heap of (end, id). The next boundary is the smaller of the next start and the heap top. It pops every end equal to t, pushes every start equal to t, and updates the roster with the same filter-and-merge step. The interviewer expected a different solution than the heap. The record does not say which one, and the grouped sweep is only a guess. Both give identical output.

**Why it is optimal:** Any correct algorithm must print the output, so it needs $\Omega(S)$ time. Distinct event times must come out in sorted order, and sorting arbitrary integers in the comparison model needs $\Omega(m \log m)$ time, because the output order of the pieces reveals the sorted order of the endpoints. The sweep matches $O(m \log m + S)$, so it is optimal up to constants.

**Complexity:** Time is $O(m \log m + S)$. The $m \log m$ term covers sorting event times and sorting arrivals. The S term covers building and printing rosters. Extra space is $O(m)$ for the event maps and the roster, plus the output itself. In the heap version, each shift is pushed once and popped once, so there are exactly m pushes and m pops, each $O(\log m)$, for $O(m \log m)$ heap work in total. The heap never holds more than m entries.

**Variants:**

1. **V1 on-call consolidation:** Sort shifts by start and merge any shift whose start is at most the current span's end. Touching spans merge because coverage has no gap. This takes $O(m \log m)$ time and $O(m)$ space. See `merged_coverage`.
2. **V2 compressed timeline:** Run the base sweep, then merge neighboring pieces that touch and share an identical roster. This adds $O(S)$ time. See `compress_timeline`.
3. **V3 counts only:** Use a difference map with +1 at each start and -1 at each end, then sweep sorted times with a running sum. This takes $O(m \log m)$ time with no S term. The maximum running sum answers Meeting Rooms II. See `count_timeline` and `max_on_duty`.
4. **V4 point queries:** Build the piece list once, then binary search on piece starts for each query. Build costs $O(m \log m + S)$, and each query costs $O(\log m + k)$, where k is the answer size. See `OnDutyIndex`.
5. **V5 heap formulation:** See `coverage_timeline_heap` and the description above. It has the same bound and the same output.

**Follow-ups:**

1. **Complexity with every variable defined:** I say "O(m log m + S) time, where m is the number of records and S is the sum of roster sizes over printed pieces, and O(m) extra space." I add that S can reach $\Theta(m^2)$ when all shifts overlap, so no algorithm can beat quadratic output in that case.
2. **Heap pushes and pops:** Each shift causes one push when its start is reached and one pop when its end is reached. That gives m pushes and m pops, each $O(\log h)$ with h the heap size, and h is at most the peak number on duty. The peek at the heap top is $O(1)$. Total heap work is $O(m \log m)$.
3. **Removals before additions:** A shift ending at t is not on duty at t. If additions went first, a piece starting at t would wrongly include the leaving employee. Worse, a back-to-back handoff for one employee would add the new shift and then remove the same ID, dropping someone who is still on duty.
4. **Sorted roster without full re-sorts:** The filter pass keeps the old roster's order, so only the arrivals need sorting. A merge of two sorted lists is linear. A balanced tree or a sorted container would also work with $O(\log k)$ inserts, but Python's standard library lacks one, and the merge is cheaper overall because printing already costs $O(k)$ per piece.

**Pitfalls:**

1. Adding before removing at the same time breaks half-open semantics and breaks back-to-back shifts for one employee.
2. Printing a piece after the last event time leads to an index error or a fake piece.
3. Printing empty gaps violates the output rule.
4. Re-sorting the full roster at every piece adds a $\log$ factor to the S term.
5. Using `bisect.insort` and `list.remove` per event can cost $O(k^2)$ when many shifts end at the same time.
6. Comparing IDs as strings puts "E10" before "E2". Ask which order is wanted.
7. Keying the active set by name breaks when two employees share a name, so key it by ID.
8. Merging V1 spans with a strict less-than check leaves touching spans like [1, 3) and [3, 5) split, even though coverage is continuous.

**How to say it in the interview:**

1. "Each shift is [start, end), so the roster only changes at start and end times. I will sweep those times in sorted order."
2. "At each time I remove the shifts that end there before I add the shifts that start there, because the intervals are half-open."
3. "After updating, if anyone is on duty, I emit the piece from this time to the next event time with the count and the sorted roster."
4. "I keep the roster sorted by filtering out leavers and merging in the sorted arrivals, so I never re-sort the whole roster."
5. "Time is O(m log m + S), where m is the number of records and S is the total roster output. Space is O(m) extra. A heap of end times gives the same bound with m pushes and m pops."
6. "Then I test the example, a gap, a same-time handoff for one employee, and identical start times."

**Note on the source example:** The reported example checks out against the code exactly, so no correction was needed.
