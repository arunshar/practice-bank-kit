# j039: Time slot generator from weekly working hours

**Kind:** coding | **Topic:** heaps, top-k, intervals and sweep line | **Roles:** SWE | **Level:** untagged | **Round:** phone screen, 45 minutes | **Reported month:** Apr 2026 (last asked 30 Apr 2026) | **Mentions:** 1 (single report) | **Difficulty:** easy | **Tags:** interval

**Source:** a reported Stripe interview (Apr 2026). The function, its rules, Example 1 and the boundary cases under it come from the source. Examples 2 to 6, the variants and most follow-ups were written for this bank. Parts 2 and 3 of the round exist, but the source does not know them fully. It names time zones, daylight saving time and recurring exceptions as likely topics.

## Problem

A business keeps the same opening hours every week. You receive a start, an end and those weekly hours. List every 30-minute slot that lies inside the opening hours and also inside the range from the start to the end.

```python
def generate_time_slots(start_date: str, end_date: str, working_hours: list[dict]) -> list[tuple[str, str]]
```

- `start_date` and `end_date` have the format `"YYYY-MM-DD HH:MM"`, so they can fall in the middle of a working day.
- Each row of `working_hours` is `{"day_of_week": 0, "start_time": "09:00", "end_time": "12:00"}`. The day 0 is Monday and the day 6 is Sunday. A weekday may have several rows or none, and a weekday with no row is closed.
- Return a list of `(slot_start, slot_end)` pairs in the same text format as the dates, sorted by start.
- All times use one time zone, and no clock changes happen.

**Slot rules:**

- A slot is exactly 30 minutes long. The first slot of an interval starts at its `start_time`, and each later slot starts 30 minutes after the one before it.
- The whole slot must fit inside the interval. It may end exactly at `end_time`.
- The first and last day are strict, so compare the full date and time. A slot may not start before `start_date`, and it may not end after `end_date`. It may end exactly at `end_date`.
- Rows of the same weekday that overlap or touch are merged into one interval first, so no slot appears twice.
- When `start_date` is at or after `end_date`, return an empty list.

**Bad rows:** A `day_of_week` outside 0 to 6 raises `ValueError`. So does a row whose `start_time` is not strictly before its `end_time`.

**Your own tests:** The round asks you to write the test cases yourself, and you run them in front of the interviewer.

## Examples

**Example 1 (from the source, both end days are cut):** 2 March 2026 is a Monday.

```text
start_date = "2026-03-02 10:15"
end_date   = "2026-03-04 11:45"
hours      = Monday 09:00 to 12:00, Tuesday 13:00 to 14:00, Wednesday 10:00 to 12:00

("2026-03-02 10:30", "2026-03-02 11:00")
("2026-03-02 11:00", "2026-03-02 11:30")
("2026-03-02 11:30", "2026-03-02 12:00")
("2026-03-03 13:00", "2026-03-03 13:30")
("2026-03-03 13:30", "2026-03-03 14:00")
("2026-03-04 10:00", "2026-03-04 10:30")
("2026-03-04 10:30", "2026-03-04 11:00")
("2026-03-04 11:00", "2026-03-04 11:30")
```

The Monday slot at 10:00 begins too early. The Wednesday slot at 11:30 would end at 12:00, which is too late.

**Boundary cases from the source:** The hours are 09:00 to 10:00 on one day.

| range on that day | slots |
|---|---|
| starts at 09:01 | only 09:30 to 10:00 |
| ends at 09:59 | only 09:00 to 09:30 |
| covers only weekdays that have no row | an empty list |

All examples below are ours. 4 January 2027 is a Monday, and the range covers that whole day unless the text says otherwise.

**Example 2 (merged rows):**

| Monday rows | slot starts |
|---|---|
| 09:00 to 09:45, and 09:45 to 10:30 | 09:00, 09:30, 10:00 |
| 09:00 to 10:00, and 09:15 to 11:00 | 09:00, 09:30, 10:00, 10:30 |
| 09:00 to 09:45, and 09:46 to 10:30 | 09:00, 09:46 |

**Example 3 (an interval that does not divide evenly):** The row 09:15 to 10:20 gives the slots 09:15 to 09:45 and 09:45 to 10:15.

**Example 4 (the week repeats):** The Monday rows are 12:00 to 12:30 and 09:00 to 09:30, and the range runs from `"2027-01-04 00:00"` to `"2027-01-12 00:00"`. The slots start at 09:00 and 12:00 on 4 January, and at 09:00 and 12:00 on 11 January.

## Constraints

- The source gives no limits. This bank assumes a range of up to a few years.
- The rows may arrive in any order, and the function must not change them.
- A close of `"24:00"` means the end of the day.

## Variants

Variants 1 and 2 cover topics that the source names as likely. The exact tasks are ours, and so are Variants 3 to 6. All functions use the text formats of the base problem.

1. **Time zones and clock changes:** `generate_zoned_slots(start_utc, end_utc, working_hours, zone_name)` takes the range in UTC and returns slots in UTC. The working hours are wall-clock times in the named zone. Every slot must last 30 real minutes, even on a day when the clocks change.
2. **Recurring exceptions:** `generate_slots_with_exceptions(start_date, end_date, working_hours, exceptions)` takes a dictionary of special days. A key is `"YYYY-MM-DD"` for one date or `"MM-DD"` for that date in every year. The value is a list of rows with `start_time` and `end_time`, which replaces the weekly hours of that date. An empty list closes the day.
3. **Whole dates:** `generate_slots_for_dates(first_day, last_day, working_hours)` takes two `"YYYY-MM-DD"` dates, and both days count in full.
4. **Other lengths, steps and alignment:** `generate_custom_slots(start_date, end_date, working_hours, slot_minutes, step_minutes, align)` allows a new slot start every `step_minutes`. With `align="window"` the steps count from the opening time of the merged interval. With `align="clock"` they count from midnight, so a 30-minute step gives starts at `:00` and `:30` only.
5. **Bookings:** `generate_free_slots(start_date, end_date, working_hours, busy)` takes a list of busy `(start, end)` pairs in any order, and they may overlap. Return only the base slots that overlap no busy period.
6. **Separate shifts, also at night:** `generate_shift_slots(start_date, end_date, working_hours)` keeps an earlier rule of this bank. Every row is a shift with its own slots, so touching rows are not merged, and overlapping rows raise `ValueError`. A row whose `end_time` is earlier than its `start_time` ends on the next day.

**Example 5 (Variant 1):** The hours are Sunday 01:00 to 04:00 in `"America/New_York"`. On 14 March 2027 the clocks jump from 02:00 to 03:00 there. The range from `"2027-03-14 05:00"` to `"2027-03-15 04:00"` in UTC gives slots that start at 06:00, 06:30, 07:00 and 07:30 UTC.

**Example 6 (Variant 2):** Every weekday has the hours 09:00 to 10:00. The exceptions are `{"12-25": [], "2026-12-24": [{"start_time": "09:00", "end_time": "09:30"}]}`. The range from `"2026-12-24 00:00"` to `"2026-12-27 00:00"` gives one slot at 09:00 on 24 December. It gives no slot on 25 December, and two slots on 26 December.

## Follow-ups

The source names the first topic and asks for your own tests. The other follow-ups were added for this bank.

1. **Exceptions in a real product:** How would you store holidays and one-time changes, such as "closed on the first Monday of each month"?
2. **Counting only:** Return just the number of base slots, for a range that may cover thousands of years. Write `count_slots(start_date, end_date, working_hours)`.
3. **Paging:** A client shows 20 slots at a time. How do you serve the next page?
4. **Booking a slot:** Two customers pick the same slot at the same moment. How do you prevent a double booking?
5. **Changing hours:** The business changes its weekly hours from next month. What happens to stored slots and to bookings?
6. **Testing:** Which tests would you write first in a 45-minute screen?

## Assumptions

1. **Alignment after a merge:** The slots count from the start of the merged interval. Example 2 shows that this can remove a slot start that one of the original rows would give.
2. **Partial slots:** A slot that does not fit in full is dropped. It is never shortened.
3. **Midnight:** Rows merge only within one weekday. A Monday row that ends at 24:00 and a Tuesday row that starts at 00:00 stay apart, so no slot crosses midnight in the base problem.
4. **An end at 00:00:** An `end_date` at midnight leaves out that whole day.
5. **Text format:** Dates and times use the exact formats with leading zeros and ASCII digits. A date that does not exist, another format or a value that is not text raises `ValueError`. `"24:00"` is valid only as an `end_time`. `day_of_week` is an integer, and a boolean raises `ValueError`.
6. **Order of checks:** All arguments are checked before the empty range is handled. A bad row therefore raises `ValueError` even when the result would be empty.
7. **Missing keys:** Every row has the keys shown above. The functions do not promise a certain error for a missing key.
8. **Clock changes in Variant 1:** An opening or closing time that the clocks skip moves to the moment of the change. A time that happens twice means its first occurrence. An unknown zone name raises `ValueError`.
9. **Exceptions in Variant 2:** A full date wins over a yearly date. The rows of an exception merge like weekly rows. The key `"02-29"` is valid and applies only in leap years. Any other key raises `ValueError`.
10. **Busy periods:** A busy period contains its start and not its end, so a slot may touch it. A period of zero length blocks nothing, and a period that ends before it starts raises `ValueError`.
11. **Shifts in Variant 6:** Equal start and end times raise `ValueError`. The overlap check also covers a shift that runs into the next day, including Sunday into Monday.
12. **Custom lengths:** `slot_minutes` and `step_minutes` are whole numbers of at least 1. Another value, or an unknown `align`, raises `ValueError`.
13. **Calendar limits:** Ranges that touch year 1 or year 9999 are out of scope, because Python dates end there.
