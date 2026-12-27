# j039: Time slot generator from weekly working hours

**Kind:** coding | **Topic:** heaps, top-k, intervals and sweep line | **Roles:** SWE | **Level:** untagged | **Round:** phone screen, 45 minutes | **Reported month:** untagged | **Mentions:** 1 (single report) | **Difficulty:** easy | **Tags:** interval

**Source:** a reported Stripe interview (month untagged). Only a two-line summary on a listing page was available. It gives the three inputs, the 30-minute slot length, the weekly repetition and the strict rule for the first and last day. This bank wrote the exact interface, all examples, all variants and all follow-ups.

## Problem

A business keeps the same opening hours every week. You receive a start, an end and those weekly hours. List every 30-minute slot that lies inside the opening hours and also inside the range from the start to the end.

Write `generate_slots(start_date, end_date, working_hours)`.

- `start_date` and `end_date` are `datetime` values, so they can fall in the middle of a working day.
- `working_hours` is a dictionary. Each key is a lowercase English day name, such as `"monday"`. Each value is a list of `(open, close)` pairs, and each time is a 24-hour `"HH:MM"` string.
- A day that is missing, or that has an empty list, is closed.
- The first slot of an opening window starts when the window opens. Each later slot starts when the previous one ends.
- A slot counts only if all 30 minutes fit inside its window.
- The first and last day are strict. A slot may not start before `start_date`, and it may not end after `end_date`.

Return a list of `(slot_start, slot_end)` pairs of `datetime` values, sorted by start.

## Examples

The source shows no examples. All of these were written for this bank. 4 January 2027 is a Monday.

**Example 1 (both end days are cut):**

```text
working_hours = {"monday": [("09:00", "11:00")], "tuesday": [("14:00", "15:00")]}
start_date    = 2027-01-04 09:10
end_date      = 2027-01-05 14:45

Mon 09:30-10:00
Mon 10:00-10:30
Mon 10:30-11:00
Tue 14:00-14:30
```

The Monday slot at 09:00 begins too early. The Tuesday slot at 14:30 would end at 15:00, which is too late.

**Example 2 (slots that touch the limits exactly):**

```text
working_hours = {"monday": [("09:00", "17:00")]}
start_date    = 2027-01-04 10:00
end_date      = 2027-01-04 11:00

Mon 10:00-10:30
Mon 10:30-11:00
```

**Example 3 (a window that does not divide evenly):**

```text
working_hours = {"monday": [("09:15", "10:20")]}
start_date    = 2027-01-04 00:00
end_date      = 2027-01-05 00:00

Mon 09:15-09:45
Mon 09:45-10:15
```

**Example 4 (two windows in a day, and the week repeats):**

```text
working_hours = {"monday": [("12:00", "12:30"), ("09:00", "09:30")]}
start_date    = 2027-01-04 00:00
end_date      = 2027-01-12 00:00

Mon 4 Jan  09:00-09:30
Mon 4 Jan  12:00-12:30
Mon 11 Jan 09:00-09:30
Mon 11 Jan 12:00-12:30
```

**Example 5 (no slot fits):**

```text
working_hours = {"monday": [("09:00", "17:00")]}
start_date    = 2027-01-04 10:05
end_date      = 2027-01-04 10:55

(empty list)
```

## Constraints

- The source gives no limits. This bank assumes a range of up to a few years.
- Windows on one day may arrive in any order, but they may not overlap.
- A window opens before it closes. A close of `"24:00"` means the end of the day.
- The base problem uses one local clock with no time zone.
- Bad input raises `ValueError`. The function must not change its input.

## Variants

The source shows no variants. These were added for this bank.

1. **Whole dates:** The inputs are plain dates, and both days count in full. Write `generate_slots_for_dates(first_day, last_day, working_hours)`.
2. **Other lengths, steps and alignment:** Write `generate_custom_slots(start_date, end_date, working_hours, slot_minutes, step_minutes, align)`. A new slot may start every `step_minutes`. With `align="window"` the steps count from the opening time. With `align="clock"` they count from midnight, so a 30-minute step gives starts at `:00` and `:30` only.
3. **Bookings and holidays:** Write `generate_free_slots(start_date, end_date, working_hours, busy)`. `busy` is a list of `(start, end)` `datetime` pairs in any order, and they may overlap. Return only the base slots that overlap no busy period.
4. **Night shifts:** A window such as `("22:00", "02:00")` ends on the next day. Write `generate_overnight_slots(start_date, end_date, working_hours)`.
5. **Time zones:** The hours are wall-clock times in a named zone, and the range is given in time-zone-aware `datetime` values. Write `generate_zoned_slots(start_date, end_date, working_hours, zone_name)`, which returns slots in UTC. Every slot must last 30 real minutes, even on a day when the clocks change.

## Follow-ups

The source shows no follow-ups. These were added for this bank.

1. **Counting only:** Return just the number of base slots, for a range that may cover thousands of years. Write `count_slots(start_date, end_date, working_hours)`.
2. **Paging:** A client shows 20 slots at a time. How do you serve the next page?
3. **Booking a slot:** Two customers pick the same slot at the same moment. How do you prevent a double booking?
4. **Changing hours:** The business changes its weekly hours from next month. What happens to stored slots and to bookings?
5. **Testing:** Which tests would you write first in a 45-minute screen?

## Assumptions

1. **Meaning of the dates:** The inputs are `datetime` values, because a strict rule for the first and last day matters most when they carry a time. An `end_date` at 00:00 leaves out that whole day. Variant 1 covers the reading with plain dates.
2. **Alignment:** Slots line up with the opening time of their window. A late `start_date` drops early slots and does not move the others. Variant 2 covers alignment to the clock.
3. **Partial slots:** A slot that does not fit in full is dropped. It is never shortened.
4. **Ties:** A slot may start exactly at `start_date` or at the opening time. It may end exactly at `end_date` or at the closing time.
5. **Empty range:** Equal start and end give an empty list. A start after the end raises `ValueError`.
6. **Windows that touch:** Two windows such as 09:00 to 09:45 and 09:45 to 10:30 are allowed. Each keeps its own slots, so no slot crosses from one window into the next. The same holds at midnight.
7. **Windows that overlap or are empty:** Overlapping windows raise `ValueError`, and so does a window of zero length. In the night-shift variant, this check also covers a window that runs into the next day, including Sunday into Monday.
8. **Night windows in the base problem:** A close at or before the opening raises `ValueError` outside Variant 4.
9. **Time format:** Each time is exactly two ASCII digits, a colon and two ASCII digits. `"24:00"` is valid only as a close. An unknown day name raises `ValueError`, even if the range never reaches that day.
10. **Seconds:** `start_date` and `end_date` may carry seconds. A start of 10:00:01 therefore rules out the slot at 10:00.
11. **Time zones:** The base problem and Variants 2 to 4 reject aware `datetime` values, and Variant 5 rejects naive ones.
12. **Busy periods:** A busy period contains its start and not its end, so a slot may touch it. A busy period of zero length blocks nothing.
13. **Clock changes in Variant 5:** An opening or closing time that the clocks skip moves to the moment of the change. A time that happens twice means its first occurrence.
14. **Calendar limits:** Ranges that touch year 1 or year 9999 are out of scope, because Python dates end there.
