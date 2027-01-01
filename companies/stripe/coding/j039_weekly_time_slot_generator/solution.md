# j039: Solution

**Clarifying questions:**

1. Do slots line up with the opening time or with the clock half hour? They line up with the opening time.
2. Suppose the range starts at 10:15. Is the first slot 10:15 or 10:30? It is 10:30, because the range never moves the slots.
3. Can a slot end exactly at the close or exactly at `end_date`? Yes.
4. What happens when two rows of one day overlap or touch? They are merged, and the slots count from the start of the merged interval.
5. What should a start after the end return? It returns an empty list.
6. Can an interval pass midnight, and how do I write a close at midnight? I assume no, and I accept `"24:00"` as a close.
7. Which time zone do the times use? One shared zone with no clock changes.

Questions 2 and 4 change the output in ways that a quick reading misses, so ask them before you write code.

**Brute force:** Test every minute of the range as a slot start. Mark the open minutes of each day, and check that 30 open minutes follow and that the distance from the start of the open stretch is a multiple of 30. For a range of $M$ minutes and at most $H$ rows per weekday, this takes $O(M \cdot H)$ time. It is easy to trust, so the test file uses it as the reference.

**Optimal approach:** Parse the two bounds, and group the rows by weekday. Then clean the rows and walk through the calendar days.

1. Check each row. The day must be 0 to 6, and the start must be before the end.
2. Merge the rows of each weekday. Sort them by start. Open a new interval when the next start is greater than the last end. Otherwise, extend the last end to the larger of the two ends.
3. For each day from the start date to the end date, turn its merged intervals into real `datetime` values.
4. Clip the limits. Let `lower = max(open, start_date)` and `upper = min(close, end_date)`.
5. Jump to the first slot boundary at or after `lower`, and add slots while `slot_start + 30 min <= upper`.

The key insight is that the clip and the grid are separate. The clip changes which slots are allowed, but it never moves the grid. One pair of `max` and `min` calls then covers the first day, the last day and a range that begins and ends on the same day. No special case is needed.

The jump uses a ceiling division: $k = \max(0, \lceil (\text{lower} - \text{open}) / 30 \rceil)$. In Python, `-((open - lower) // step)` gives that ceiling exactly on `timedelta` values, so no floating-point number appears. The code therefore does not step through the skipped slots one by one.

The comparison in step 2 is strict on purpose. With `>` as the test for a new interval, touching rows join. With `>=`, the rows 09:00 to 09:45 and 09:45 to 10:30 would stay apart, and the slots would start at 09:00 and 09:45.

**Why it is optimal:** Let $S$ be the number of slots returned. Any method that builds the list must write $S$ slots, so $\Omega(S)$ time is needed. It must also read all rows, because any row can add a slot. The walk adds a small cost for each day, and closed days also cost one step. Visiting only the open weekdays would remove most of that cost, but a day is a very small unit of work.

**Complexity:** Let $D$ be the number of calendar days, $H$ the largest number of rows for one weekday, $R$ the number of rows and $S$ the number of slots.

| step | time | space |
|---|---|---|
| check, sort and merge the rows | $O(R \log R)$ | $O(R)$ |
| walk the days and write the slots | $O(D \cdot H + S)$ | $O(S)$ |

`count_slots` takes $O(R \log R)$ time in total, and it does not depend on $D$.

**Variants:**

1. **Time zones and clock changes:** Convert the open and close of each interval from wall time to UTC, and then step in UTC. Every slot then lasts 30 real minutes. In New York on 14 March 2027, a 01:00 to 04:00 interval holds only two real hours, so it gives four slots. On 7 November 2027, a 01:00 to 02:00 interval holds two real hours and also gives four slots. Use `zoneinfo` in Python or `java.time` in Java, because a fixed offset is wrong for half of the year.
2. **Recurring exceptions:** Put one small function between the calendar and the hours. It returns the hours of a date: the exact date first, then the yearly date, then the weekday. The rest of the code does not change. With $X$ exception rows, this adds $O(X \log X)$ time to read them and expected constant time per day.
3. **Whole dates:** Convert the first date to its midnight, and convert the last date to the midnight after it. Then run the base code.
4. **Other lengths, steps and alignment:** Separate the slot length from the step between starts. For clock alignment, count the steps from midnight and leave the limits alone. A 09:10 to 10:40 interval then gives 09:30 and 10:00. A step shorter than the slot gives overlapping slots.
5. **Bookings:** A slot $[s, e)$ and a busy period $[a, b)$ overlap when $a < e$ and $s < b$. Sort the busy periods by start and sweep them next to the slots. Keep the latest busy end among the periods that start before the slot ends. The slot is free when that latest end is at most $s$. With $B$ busy periods, this takes $O(B \log B)$ extra time and $O(B)$ space.
6. **Separate shifts, also at night:** Skip the merge. Add 1440 minutes to a close that is earlier than its open. Start the walk one day before `start_date`, because the shift from the evening before may still be open. The overlap check places all shifts on one weekly line and also compares Sunday with Monday.

**Follow-ups:**

1. **Exceptions in a real product:** I would store the weekly hours, and store each exception as its own record with a date or a repeat rule. "The first Monday of each month" is such a rule, and the iCalendar format has a standard way to write it. A lookup for one date asks the most specific source first. I would keep the time zone with the business, and not with the customer.
2. **Counting only:** Every day strictly between the first and the last is a full day. A full interval of $m$ minutes always holds $\lfloor m / 30 \rfloor$ slots. Count how many times each weekday occurs with one division by 7, multiply, and then handle the first and last day with the clip.
3. **Paging:** Use the start of the last slot shown as the cursor. The next request asks for slots that start after it. The ceiling jump finds the place directly, so the server does not rebuild earlier pages. A page number is weaker, because a new booking shifts every later page. Make the function a generator, so that it stops after 20 slots.
4. **Booking a slot:** The list is only a view, so the write must make the decision. For fixed slots, put a unique constraint on `(resource_id, slot_start)` and let the second insert fail. For flexible lengths, PostgreSQL can reject overlapping ranges with an exclusion constraint. Give each request an idempotency key, so a retry after a timeout does not create a second booking.
5. **Changing hours:** Store the weekly hours with the date from which they apply, and generate slots on demand. Free slots then follow the new rule without a migration. Bookings are stored facts, so keep them and report the ones that now fall outside the hours. A person or a product rule must decide what happens to those.
6. **Testing:** I keep a short list ready, because this round asks for my own tests. It holds a range within one day, a range over several days, a start in the middle of a slot, and an end in the middle of a slot. Then I add limits that touch a slot exactly, a weekday with no row, two rows that overlap, two rows that touch, and a bad row. With time left, I compare random inputs with the minute-by-minute method.

**Pitfalls:**

- Comparing only the dates on the first and last day adds slots before `start_date` or after `end_date`.
- Starting the grid at `start_date` gives 10:15, 10:45 and so on. The slots must stay tied to the opening time.
- Using `<` where the rule needs `<=` loses a slot that ends exactly at the close. The last slot of the day is the most likely place for a mistake.
- Extending a merged interval with `end = next_end` shrinks it when the next row lies inside. Use the larger end.
- Generating slots per row and removing duplicates with a set does not replace the merge. The rows 09:00 to 10:00 and 09:15 to 11:00 would also give slots at 09:15, 09:45 and 10:15.
- An `end_date` at midnight contains no time on that day. Say this aloud, because an interviewer may expect the last day to count.
- `datetime.weekday()` returns 0 for Monday, which matches the rows here. `isoweekday()` returns 1 for Monday and would shift the schedule by one day.
- `datetime` has no hour 24, so `"24:00"` must be handled as an offset from midnight.
- `strptime` accepts a time such as `9:00` without the leading zero, so it does not check the exact format.

**How to say it in the interview:**

1. "I will first confirm three rules: slots count from the opening time, partial slots are dropped, and rows that touch are merged."
2. "I parse the bounds, check every row, group the rows by weekday and merge them once."
3. "Then I walk day by day. For each interval I clip the limits to the range, but I keep the slot grid tied to the opening time. That covers the first day, the last day and a one-day range with the same code."
4. "I jump to the first boundary inside the limits with a ceiling division, and I add slots while the end still fits."
5. "My tests cover a start at 09:01, an end at 09:59, an exact fit, a closed weekday, two touching rows and a bad row."
6. "The cost is the number of days and intervals plus the size of the output. For the next part, I would add time zones by converting each interval to UTC before I step."
