# d026: Five-minute time codes between two day-times

**Metadata:** kind coding | topic arrays, hashing and prefix sums | roles SWE | level untagged | round phone screen, Code Craft coding, 60 minutes, tagged easy | reported month Dec 2025 | mentions 1, a single report

**Source:** a reported DoorDash interview (Dec 2025). A full question page was available. It gives the task, the code format, a few sample values and one sample range with no output. The function names, limits, variants, follow-ups and other items marked as mine are my additions.

## Problem

You receive two strings, a start and an end. Each one names a day of the week and a 12-hour clock time, such as `Mon 10:00 AM`.

Return a list of integers with one entry for every five-minute mark in the range, in time order. Each entry has the form `DHHMM`:

- `D` is the day, from `1` for Monday to `7` for Sunday.
- `HHMM` is the time on a 24-hour clock, with two digits for the hour and two for the minute.

Both ends of the range are included, unless the interviewer sets another rule.

Write these two functions. The split into two is mine.

- `encode_day_time(text)` returns the `DHHMM` integer for one day-time.
- `five_minute_codes(start, end)` returns the full list for a range.

The prompt leaves several rules open. Ask about them before you code.

## Examples

The source gives these values. The code `11000` means Monday 10:00, and `11005` means Monday 10:05. On the clock, `12:00 AM` is `00:00`, `12:30 PM` is `12:30` and `1:00 PM` is `13:00`.

The range in the first row also comes from the source, which shows no output for it. I worked out that output from the format. All other rows are mine.

| `start` | `end` | Result |
|---|---|---|
| `"Mon 10:00 AM"` | `"Tue 11:00 PM"` | 445 codes, from `11000, 11005, 11010` to `22250, 22255, 22300` |
| `"Mon 10:50 AM"` | `"Mon 11:05 AM"` | `[11050, 11055, 11100, 11105]` |
| `"Wed 11:55 PM"` | `"Thu 12:05 AM"` | `[32355, 40000, 40005]` |
| `"Fri 9:00 AM"` | `"Fri 9:00 AM"` | `[50900]` |

These examples of `encode_day_time` use the clock readings from the source in the first rows. The day names there, and the other rows, are mine.

| `text` | Result |
|---|---|
| `"Mon 12:00 AM"` | `10000` |
| `"Mon 12:30 PM"` | `11230` |
| `"Mon 1:00 PM"` | `11300` |
| `"Mon 12:00 PM"` | `11200` |
| `"Sun 11:59 PM"` | `72359` |

## Constraints

The source gives the input form by example and the day numbers from Monday to Sunday. It states no other limits. These are my working limits.

- Days are written `Mon`, `Tue`, `Wed`, `Thu`, `Fri`, `Sat` and `Sun`.
- The hour is from 1 to 12, and the minute is from 00 to 59.
- A range is shorter than one week.
- Text in any other form is an input error.

## Variants

The first variant comes from the source. When the end is earlier in the week than the start, the source says to ask whether to continue into the next Monday or to stop. The base problem continues. The other three variants are mine.

1. **Stop at Sunday:** Write `five_minute_codes_without_wrap(start, end)`. It never continues into the next Monday. When the end is earlier in the week than the start, the list stops at the last mark on Sunday. For example, `"Sun 11:50 PM"` to `"Mon 12:05 AM"` gives `[72350, 72355]`. This example is mine.
2. **Count only:** Write `count_five_minute_codes(start, end)`, which returns the length of the list without building it. The source range gives `445`.
3. **Steps from the start:** Write `codes_every(start, end, step_minutes)`. The first entry is the start itself, and each later entry is `step_minutes` after the one before it. For example, `"Mon 10:02 AM"` to `"Mon 10:15 AM"` with a step of 5 gives `[11002, 11007, 11012]`.
4. **Membership:** Write `is_code_in_range(code, start, end)`, which says whether `code` would appear in `five_minute_codes(start, end)`. Do not build the list.

## Follow-ups

The source lists no follow-ups beyond the edge cases. These are likely ones that I added.

1. What changes if the end must be left out?
2. The caller wants one code at a time. How do you avoid holding the whole list?
3. A store has opening hours in this format, and you must check millions of orders against them. What do you store?
4. The range may last longer than a week. What must change in the input and the output?
5. What happens when the clocks change for daylight saving time?
6. How would you test this function?

## Assumptions

1. **Both ends count:** A mark that falls exactly on the start or the end is in the list.
2. **Marks sit on the clock:** The marks are the minutes 00, 05, 10 and so on up to 55. A start of `10:02` therefore gives a first code at `10:05`, and an end of `10:14` gives a last code at `10:10`. The third variant covers the other reading.
3. **Wrap past Sunday:** An end that comes earlier in the week than the start belongs to the next week. `"Sun 11:55 PM"` to `"Mon 12:05 AM"` gives `[72355, 10000, 10005]`. The source leaves this choice to the interviewer, and the first variant covers stopping.
4. **Equal start and end:** The range is a single moment and not a full week. It gives one code when that minute is a mark, and an empty list otherwise.
5. **No mark inside:** The result is an empty list. An example is `"Mon 10:01 AM"` to `"Mon 10:04 AM"`.
6. **Input form:** The text is the day, one space, the hour, a colon, a two-digit minute, one space, and `AM` or `PM`. The hour may have one or two digits, so `9:00` and `09:00` are equal. Case matters, and extra spaces are errors.
7. **Bad text:** Anything outside that form raises `ValueError`. Hour 0, hour 13, minute 60 and digits outside the ten ASCII digits are all errors.
8. **Exact minutes:** `encode_day_time` does not round, so `"Mon 10:02 AM"` gives `11002`.
9. **Step:** `step_minutes` must be an integer of at least 1, or the function raises `ValueError`. The end appears in the list only when a step lands on it.
10. **Code to look up:** `is_code_in_range` raises `ValueError` when the code is not a real day and time, such as `11060`, `80000` or `-11000`. A real time that is not a mark, such as `11002`, returns `False`.
11. **Clock:** Each day has 24 hours. Time zones and daylight saving time are ignored.
12. **Meaning of stop:** The source does not say what stopping returns. I return the marks from the start to the end of Sunday. An empty list is another possible reading, so ask.
13. **Where the week ends:** The source page places the rollover at `7:55 PM` on Sunday. This looks like an error, because Sunday still has marks until `11:55 PM`. I end the week after `Sun 11:59 PM`.
