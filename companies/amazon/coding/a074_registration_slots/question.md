# a074: Schedule car registrations evenly across office slots

**Kind:** coding | **Topic:** heaps, top-k, intervals and sweep line | **Roles:** Software Engineer | **Level:** SDE II | **Round:** phone screen (about 30 minutes behavioral, then 30 minutes coding) | **Reported:** Sep 2026 | **Mentions:** 1 | **Difficulty:** not stated

**Source:** a reported Amazon interview (Sep 2026). Only a short summary was available. It states the rules in a few sentences and mentions one follow-up. It gives no input format, no examples and no definition of "evenly". The candidate discussed the problem for a long time and then wrote two helper functions, one for slots and one for the scheduler.

## Problem

Every car must be registered once in each six-month period. A registration office handles the cars under these rules.

- The office opens every day from 10am to 4pm, except on holidays, when it is closed.
- The day is divided into slots of one hour, and each car takes one slot.
- There are `n` cars waiting.

Assign the cars to slots so that the work is spread as evenly as possible.

The report leaves these points open. Settle the meaning of "evenly", the calendar input and the output with the interviewer first. The functions in this folder use the choices below, and all of them are mine.

- `open_slots(start, end, holidays, open_hour=10, close_hour=16)` returns the start time of every open slot from `start` up to, but not including, `end`.
- `even_loads(n_cars, n_slots)` returns how many cars each slot gets.
- `schedule(cars, slots)` returns a dictionary from each slot to the list of its cars.
- `plan_registrations(cars, start, holidays, open_hour=10, close_hour=16)` does the whole job for the six months that begin on `start`.

## Examples

The source shows no examples. All three are mine, and they follow the Assumptions section.

**Example 1:** The window is 24 Dec 2026 up to but not including 27 Dec 2026, and 25 Dec is a holiday.

- `open_slots` returns 12 slots. They start at 10, 11, 12, 13, 14 and 15 o'clock on 24 Dec, and at the same hours on 26 Dec.
- For 14 cars, `even_loads(14, 12)` returns `[2, 2, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1]`.
- `schedule` puts cars 1 and 2 at 10am on 24 Dec, cars 3 and 4 at 11am, and car 5 at noon.

**Example 2:** There are 3 cars and 5 slots, so `even_loads(3, 5)` returns `[1, 1, 1, 0, 0]`.

**Example 3:** The window is the six months from 1 Jan 2027, and the holidays are 1 Jan and 31 May 2027. The window has 181 days, so 179 are open and there are 1074 slots. With 1100 cars, the first 26 slots get 2 cars and the other 1048 get 1 car.

## Constraints

- The source gives no limits.
- Assume up to $10^6$ cars and a few hundred open days. This target is mine.
- Amazon phone screens usually use an editor that does not run code, so check your code by hand.

## Variants

The source lists no variants. These two are mine, and each one has a function in this folder.

1. **Even across days as well:** With fewer cars than slots, the base rule can fill the first days and leave later days empty. `spread_loads(n_cars, n_slots)` keeps the slot loads within one of each other. It also keeps the day totals within one of each other when all open days have equal hours. `schedule(cars, slots, spread=True)` uses it.
2. **Some slots already have bookings:** `top_up_loads(existing, n_cars)` receives the current number of cars in each slot. It returns the final loads after `n_cars` more are added as evenly as possible, and no booked car moves.

## Follow-ups

The first follow-up comes from the source. The others are mine.

1. The daily opening hours change to 11am to 3pm. What changes in your code?
2. The hours change after the cars were already booked. `move_closed_slots(plan, slots)` should rebook only the cars whose slots closed. How even is the result?
3. The new hours start on a certain date in the middle of the window. How do you handle that?
4. Each car has its own deadline. What is the smallest possible maximum load?
5. The office has a fixed number of counters, so a slot has a capacity. What do you do when the cars do not fit?
6. Many people book online at the same time. How do you keep the slots correct?

## Assumptions

- **Evenly:** The largest and the smallest slot load differ by at most one. Several cars may share a slot, because `n` can be larger than the number of slots.
- **One car per slot:** If the interviewer means that a slot holds only one car, then `n` must not exceed the number of slots, and "evenly" must be about days. Variant 1 covers that reading.
- **Extra cars:** When the cars do not divide equally, the earliest slots get one more car each. `spread_loads` is the exception, and it spaces the larger loads across the window. Its first slot gets a car whenever there is at least one car.
- **Order of cars:** `cars` is in waiting order. A car that is earlier in the list never gets a later slot than a car behind it.
- **Slot times:** A slot is named by its start. The last slot of a 10am to 4pm day starts at 3pm and ends exactly at closing time, so a day has 6 slots.
- **Hours:** Hours are whole numbers with `0 <= open_hour < close_hour <= 24`. Equal hours would give a day of zero length, and they raise `ValueError`.
- **Window:** The start day is included and the end day is not. `start == end` gives no slots, and `start > end` raises `ValueError`.
- **Six months:** The window ends on the same day number six calendar months later. If that month is shorter, the end is its last day. For example, a window from 31 Aug 2026 ends on 28 Feb 2027, which is not included.
- **Weekends:** The source says that the office opens daily, so weekends are open. List them as holidays if they are closed.
- **Holidays:** Repeated holidays and holidays outside the window have no effect.
- **Dates:** `start`, `end` and the holidays must be `date` objects. A `datetime` raises `ValueError`. Slot times are local office times without a time zone.
- **No slots:** Zero cars with zero slots gives an empty result. One or more cars with zero slots raises `ValueError`.
- **Bad input:** Negative counts, counts that are not integers, repeated cars, and slots that are not strictly increasing raise `ValueError`.
- **Empty slots:** The result of `schedule` contains every slot, and a slot without cars has an empty list.
- **Top-up ties:** When new cars could go to several equally loaded slots, the earliest slots get them.
- **Rebooking:** In `move_closed_slots`, cars in a surviving slot keep their place at the front of its list. Moved cars follow in their old order. New slots that were not in the old plan start with no cars.
