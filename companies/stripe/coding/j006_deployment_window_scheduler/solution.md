# j006: Weekly deployment window scheduler, solution

**Clarifying questions:**

1. Does a stretch that runs from Sunday into Monday stay whole, or is it cut at 10080? Reported versions differ, so ask this first.
2. Is a stretch exactly equal to the minimum long enough? The main version says yes, and the minority version says no.
3. Do results grow past 10080, or do they go back to minutes of the week?
4. How far ahead should the search look when fewer than `k` windows exist this week?
5. Can a row have `start > end`, and does it then wrap past Sunday midnight?
6. Is the output a list of integer pairs? Reports say that the type can differ, so follow the statement on screen.

**Brute force:** Keep one flag for each of the $W = 10080$ minutes. Each row marks up to $W$ minutes, so marking costs $O(nW)$ for $n$ rows. Then walk forward from the earliest start. Emit a window when the next $L$ minutes are all deployable, and move forward by one minute otherwise. A plain check of each window adds up to $O(WL)$ time, where $L$ is the minimum length. The tests use this method as the oracle, with a precomputed run length for each minute.

**Optimal approach:** Set arithmetic on sorted intervals gives the answer without visiting single minutes.

1. **Union:** Sort by start. Extend the last interval when the next start is at or before its end, and otherwise open a new one. The comparison is `<=`, because touching half-open intervals leave no minute between them.
2. **Subtract:** Walk the allowed union and the freeze union together. Keep a cursor at the first minute not yet handled. Emit the piece before each freeze, then move the cursor to the end of that freeze.
3. **Shift to UTC:** Compute the length first. Reduce only the start modulo $W$, and set the end to start plus length.
4. **Unroll:** Copy the weekly rows into nearby weeks, then run union and subtract once on the long timeline. A Sunday copy touches the next Monday copy, so the union joins them.
5. **Cut into windows:** Clip each stretch at the earliest start. Emit windows of length $L$ while one fits, its start is inside the search range, and fewer than $k$ are stored.

The key insight is about the order of steps. The week is a circle, and intervals on a circle are awkward. Laying a few weeks on a line first removes the special cases, and modulo is applied only to starts.

The source suggests three weeks: previous, current and next. This code moves the earliest start $e$ into $0 \le e < W$ and searches starts below $e + W$. A window can then end as late as $e + W - 1 + L \le 3W - 2$. The code uses weeks $-1$ to $2$, which is four copies. Three copies stop at minute $2W$, so they can lose a window that crosses that line.

**Why it is optimal:** A minute is in the result of the subtraction exactly when it is in an allowed row and in no freeze row, so Part 1 is correct by definition. In Part 2, suppose no window fits at the current cursor. Any later start in the same stretch has even less room, so the code can move to the next stretch.

For arbitrary integer endpoints, comparison sorting reduces to Part 1. Map each distinct integer $x$ to the allowed row $[2x, 2x+1)$. These rows never touch, so the sorted output gives the sorted integers. This proves an $\Omega(n \log n)$ bound for comparison-based methods on unbounded endpoints. The bound does not apply to a fixed week. A difference array over the week runs in $O(n + W)$ time, and it can win when $n$ is much larger than $W$. The interval method has no dependence on the time unit, so it also works for seconds.

**Complexity:** Let $r$ be the number of windows returned, so $r \le k$. Part 1 takes $O(n \log n)$ time and $O(n)$ space. Part 2 takes $O(n \log n + r)$ time and $O(n + r)$ space, because the number of week copies is constant. With `search_weeks` equal to $s$, replace $n$ by $ns$. A very large lead time costs nothing extra, because the code skips whole weeks with `divmod`.

**Variants:**

1. **No crossing of the week boundary:** `next_windows_within_week` intersects the stretches with `[earliest, 10080)`. It then keeps a stretch only when its length is strictly greater than the minimum. On Example 5 the result is `[[10020, 10065]]`. In the assessment, keep both rules in one place so that you can switch them quickly.
2. **Subtract freezes only:** This is Part 1, and `deployable_intervals` answers it.
3. **Helper drill:** `union_intervals`, `subtract_intervals` and `intersect_intervals` are independent of the week. The intersect helper moves the pointer whose interval ends first.
4. **Minutes of the week:** `to_week_coordinates` reduces each start and keeps the length. The end can pass 10080, and this is deliberate, because reducing it would produce pairs such as `[10065, 30]`.
5. **Longer search:** `search_weeks` widens the range of starts, and the code adds one copy for each extra week.

**Follow-ups:**

1. **Coordinates after a late cutoff:** I return minutes counted from the Monday that opens the week of `utc_now`. With `utc_now` at 10000 and a lead of 200, results start at 10200 or later. The order then matches real time, and the caller can recover the week number as `start // 10080`. If the statement wants minutes of the week, I convert once at the end and keep the chronological order.
2. **Many queries on one calendar:** I build the unrolled stretches once in $O(n \log n)$ time. Each query then uses binary search to find the first stretch that ends after its earliest start. It walks forward from there, so it costs $O(\log n)$ plus the stretches visited and the windows returned. I would rebuild the list when a row changes.
3. **Daylight saving time:** A fixed offset is correct only between two clock changes. I would store local times with a named zone and convert each occurrence on its real date. The UTC pattern then stops repeating exactly around a clock change, so I would generate real dates for the search range. Some local times do not exist and others occur twice, so the product needs a rule for both cases.
4. **One-time freeze:** I would unroll the weekly rows first and then add the dated freeze once, as an absolute interval. The subtraction stays the same. The freeze must not go through the weekly copy step, or it would repeat every week.
5. **Testing without expected output:** I would write the minute-by-minute version and compare both on random rows. Then I would add named cases: touching endpoints, a freeze that covers a window, a freeze outside every window, offsets of both signs across the boundary, a stretch that ends at 10080, and a clipped length equal to the minimum.

**Pitfalls:**

- Applying `% 10080` to both endpoints turns `[10050, 10110)` into `[10050, 30)`. Reduce the start only, and add the length back.
- The offset sign is easy to reverse. A zone at +60 has clocks ahead of UTC, so UTC is the smaller number.
- Applying the freeze before every row is in UTC gives wrong results when rows have different offsets.
- Checking the minimum length before the clip accepts stretches that are too short afterwards.
- One freeze can cover several allowed intervals, so the subtract pointer must not move past a freeze that still reaches forward.
- An end of 10080 is valid, although 10080 is not a minute of the week.
- In Example 4 the stretch appears twice. The first copy is clipped by the earliest start, and the second is the full occurrence one week later. A version that cuts every stretch at 10080 returns just the first window.
- The source example is consistent with the rules, so no correction was needed. Examples 3 to 5 depend on this bank's assumptions, and a real test may use another coordinate or search rule.

**How to say it in the interview:**

1. "Time is a repeating week with half-open intervals, so touching intervals merge and no minute counts twice."
2. "I will write union and subtract helpers first. Part 1 is the allowed union minus the freeze union, and I will pass it before I add time zones."
3. "I dispatch on `part` from the first line, because both parts share the same helpers."
4. "For Part 2 I convert to UTC and lay several weeks on one line. This keeps a Sunday-to-Monday stretch whole."
5. "Then I clip at the earliest start, drop short stretches, and step by the minimum length until I have `k` windows."
6. "The cost is $O(n \log n)$ plus the output. I will test equal lengths, an end at 10080, and offsets of both signs."

The assessment has no live interviewer, so use these steps to plan the code. They also serve as a short summary if a later round asks about it.
