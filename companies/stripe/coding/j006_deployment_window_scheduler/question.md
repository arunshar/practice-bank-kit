# j006: Weekly deployment window scheduler

**Kind:** coding | **Topic:** heaps, top-k, intervals and sweep line | **Roles:** SWE | **Level:** commonly about 3 to 5 years of experience | **Round:** online assessment on HackerRank, one problem, seven days to complete after the invite | **Reported month:** Nov 2026 | **Mentions:** 11 | **Difficulty:** medium

**Source:** a reported Stripe interview (Nov 2026). The question page gives the rules of both parts, one variant and one Part 1 example. It gives no Part 2 example, no size limits and no follow-ups, and its approach panel was collapsed. This bank filled those gaps, and each addition is marked.

**Round context:** Reports put about 11 tests on the two parts, split as four and seven or as five and six. The tests follow the part order. Some sessions show both parts at once and run every test together, so pass Part 1 before you start on time zones. Failing a few hidden tests did not always end the process.

## Problem

A team may deploy only at certain times of the week. The calendar repeats every week, and time is a minute number inside that week. Minute 0 is Monday 00:00, minute 10079 is Sunday 23:59, and a full week has 10080 minutes. Every interval is half open, so `[start, end)` contains `start` and does not contain `end`.

Write `solve(part, input_csv)`. The argument `part` is `"part1"` or `"part2"`, and `input_csv` is a list of comma-separated strings. Return a list of `[start, end]` pairs.

**Part 1:** Each row is `start,end,type`, and the type is `allowed` or `freeze`. A minute is deployable when at least one allowed interval contains it and no freeze interval contains it. Return every continuous deployable interval, sorted by start. Allowed intervals that overlap or touch act as one interval, and the same holds for freeze intervals. Two output intervals must never touch.

**Part 2:** The first row is `utc_now,lead_time_minutes,min_continuous_minutes,k`. Every later row is `start,end,type,timezone_offset_minutes`, where `start` and `end` are local times.

1. Convert each endpoint with UTC = local time minus offset. The result can be below 0 or above 10080.
2. The earliest allowed start is `utc_now + lead_time_minutes`. A deployable stretch that begins earlier loses the part before that minute.
3. A stretch shorter than `min_continuous_minutes` gives no result.
4. A long stretch can give several results. Take a window of exactly `min_continuous_minutes`, move forward by the same amount, and repeat while a full window fits.
5. Sort the windows by UTC start and return the first `k`.
6. The week repeats, so a stretch that runs from Sunday into Monday is one continuous stretch.

This bank names the two parts `deployable_intervals(rows)` and `next_deployment_windows(rows)`, and `solve` calls them.

## Examples

**Example 1 (from the source), Part 1:** The freeze splits the allowed interval.

```text
input_csv = ["540,600,allowed", "570,585,freeze"]
output    = [[540, 570], [585, 600]]
```

This bank wrote the other examples. They follow the rules under Constraints.

**Example 2, Part 1:** Touching and overlapping rows act as one, and a freeze outside them changes nothing.

```text
input_csv = ["100,200,allowed", "200,300,allowed", "250,400,allowed", "0,50,freeze"]
output    = [[100, 400]]
```

**Example 3, Part 2:** A negative offset moves the row later, to UTC 1020 to 1140. The stretch gives two windows.

```text
input_csv = ["0,0,60,5", "540,660,allowed,-480"]
output    = [[1020, 1080], [1080, 1140]]
```

**Example 4, Part 2:** A positive offset moves the row to UTC -30 to 90. This week's part starts at minute 0, and its last 30 minutes are too short. The next occurrence starts at 10050, and it is not cut.

```text
input_csv = ["0,0,60,5", "30,150,allowed,60"]
output    = [[0, 60], [10050, 10110]]
```

**Example 5, Part 2:** The earliest start is 10020. The second window crosses the week boundary, and the freeze then removes minutes 10110 to 10120.

```text
input_csv = ["10000,20,45,3", "9960,10080,allowed,0", "0,90,allowed,0", "30,40,freeze,0"]
output    = [[10020, 10065], [10065, 10110], [10120, 10165]]
```

## Constraints

The source gives no size limits. This bank fixes the rules below, and the Assumptions section explains the open ones.

- Row endpoints lie in 0 to 10080. A row with `start > end` runs past Sunday midnight. A row with `start == end` is empty.
- `utc_now` lies in 0 to 10079. The lead time and `k` are 0 or more. The minimum length lies in 1 to 10080. An offset can be any integer.
- Part 2 returns minutes counted from the Monday 00:00 UTC that opens the week of `utc_now`, so values can exceed 10080.
- A Part 2 window starts at the earliest start or later, and less than one week after it. The window may end after that week.
- Malformed input raises `ValueError`.

## Variants

1. **No crossing of the week boundary (from the source, minority version):** Everything past 10080 is cut off, and a clipped window counts only when it is strictly longer than `min_continuous_minutes`. The function is `next_windows_within_week(rows)`.
2. **Subtract freezes only (from the source, title only):** A title list shows a version that only subtracts freeze intervals. This bank reads it as Part 1 alone.
3. **Helper drill (from the source's practice advice):** Write union, subtract and intersect helpers from scratch in under 15 minutes for all three. The functions are `union_intervals`, `subtract_intervals` and `intersect_intervals`, and they work on `(start, end)` pairs.
4. **Results as minutes of the week (this bank's addition):** Move every start back into 0 to 10079 and keep each length. The function is `to_week_coordinates(windows)`.
5. **Longer search (this bank's addition):** Let the caller search several weeks. The argument is `search_weeks` in `next_deployment_windows`.

## Follow-ups

The source shows no follow-ups. This bank added these:

1. Which coordinates do you return when the earliest start falls in the next week? The source names this as a point to confirm.
2. One calendar now serves many Part 2 queries. What do you precompute?
3. Real time zones have daylight saving time. What breaks?
4. An emergency freeze applies to one date only. How do you add it?
5. How would you test this in the assessment, where a failed test does not show the expected output?

## Assumptions

1. **Touching rule:** Intervals that overlap or touch merge, so `[100,200)` and `[200,300)` become `[100,300)`. A freeze that only touches an allowed interval removes nothing.
2. **Zero-length rule:** A row with `start == end` covers no minute. A zero-length freeze does not split an interval, and no output has length zero.
3. **Rows with `start > end`:** The source does not describe them. This bank reads them as running past Sunday midnight, so `10000,60` covers 10000 to 10080 and 0 to 60. If the interviewer calls such rows invalid, raise an error.
4. **Part 1 at the boundary:** Part 1 reports inside 0 to 10080. An interval that crosses the boundary appears in two pieces, one at each end of the list.
5. **Repetition:** Every allowed row and every freeze row repeats each week.
6. **Coordinates in Part 2:** The source leaves this open. This bank returns minutes that keep growing past 10080, because sorting by start then matches real time and no window is split.
7. **Search range:** The source does not say how far to look. A window must start in `[earliest, earliest + 10080)`, so the search sees each minute of the week once as a start. Fewer than `k` windows come back when no more exist in that range.
8. **Minimum length:** The main version is inclusive, so a stretch equal to the minimum gives one window. The minority version is strict.
9. **Leftover:** A leftover shorter than the minimum is dropped. The windows of one stretch start at the clipped start of that stretch.
10. **Minority version details:** The strict test applies once to each cut stretch, and a stretch that passes gives fixed-length windows as in the main version. Rows still repeat weekly, so an offset can move a row to the other end of the week. The result is empty when the earliest start is 10080 or later.
11. **Fields:** Spaces around a field are ignored. Types must be lowercase. Numbers use the ten ASCII digits with an optional sign. A wrong field count, an empty row, an unknown type or an unknown part raises `ValueError`.
12. **Empty input:** Part 1 returns an empty list for no rows. Part 2 raises `ValueError` without a settings row, and it returns an empty list when only that row is present.
