# p013 solution: Is the store open: four growing steps

**Clarifying questions:**

- Is the store open at the exact closing time? The source does not say. I count the opening minute as open and the closing minute as closed.
- Does Friday 22:00 to 02:00 belong to Friday only? I assume that a window belongs to the day it starts on, so it covers early Saturday.
- Do all open days share the same windows? The source says yes in step 3. I ask whether that may change later.
- May I pass the time as an hour and a minute? The source allows a change of input shape after the interviewer agrees.
- What does a window from 09:00 to 09:00 mean? It could be zero hours or 24 hours, so I reject it and write a full day as 00:00 to 24:00.

**Brute force:** Walk through every window minute by minute and put each open minute of the week in a set. A query is then a set lookup. With $w$ windows on each of $d$ open days, the build takes $O(w \cdot d \cdot 1440)$ time and the set holds at most $10080$ minutes. The method is simple and correct, so the tests use it as the independent check. It is a lot of work for one query, and it grows 60 times larger if the unit becomes a second.

**Optimal approach:** Turn each time into minutes since midnight, and keep a list of windows for each day. A window crosses midnight exactly when its closing minute is smaller than its opening minute.

The key insight is that a window lasts at most 24 hours, so only two days can matter. If the store is open now, the window started today or it started yesterday.

- **Today's windows:** The store is open if $opens \le now$ and either the window ends tomorrow or $now < closes$.
- **Yesterday's windows:** The store is open if the window crosses midnight and $now < closes$.

Yesterday is `(today - 1) % 7`, so the day before Monday is Sunday. That one expression handles the end of the week.

Take Friday and Saturday, 22:00 to 02:00, and a query on Sunday at 01:00. Sunday has no windows. Saturday has one that crosses midnight, and 60 is less than 120, so the store is open.

The steps grow one model:

| Step | What changes in the class |
|---|---|
| 1 | One window, one comparison |
| 2 | A set of open days, and a day in the query |
| 3 | A list of windows, and `any` over the list |
| 4 | A second check for yesterday's windows |

**Why it is optimal:** Suppose that the windows arrive as an unsorted list, and that we answer one query. When the answer is "closed", every window of the two relevant days must be read, because a window that we skipped could contain the query time. So one query needs $\Omega(w)$ time, and the scan matches that bound. If many queries share one schedule, work done in advance makes each query cheaper. Follow-up 2 covers that case.

**Complexity:** Let $w$ be the largest number of windows on a day.

- `is_open` takes $O(w)$ time and $O(1)$ extra space.
- The constructor sorts the windows of each of the 7 days, so it takes $O(w \log w)$ time. The schedule uses $O(w)$ space.
- `next_open_time` takes $O(w)$ time and space, because the 7 days are a constant.
- `open_intervals` sorts the pieces of the week, so it takes $O(w \log w)$ time.

**Variants:**

- **Different hours on each day:** The class already stores one list for each day. The constructor copies the same list to every open day, and `from_day_windows` fills the lists separately. `is_open` does not change.
- **Next opening:** Return the query time if the store is open. Otherwise the next open minute must be the start of some window. Compute $(start - now) \bmod 10080$ for every window of the week and take the smallest wait. The modulo handles a wait that runs into next week.
- **Printed week:** Place every window on a line from 0 to 10080 minutes. Cut a window that passes 10080, and move the rest to the start of Monday. Then sort the pieces and merge those that overlap or touch.

**Follow-ups:**

1. **How readable is your code?** The hidden answer was not in the source page, so this answer is ours. "I think it reads well, because there is one class, one rule for boundaries, and one place that knows about midnight. The two checks have names that say which day they are for. I would still improve one thing. The day is optional only because step 1 has no day, and I would make it required once all callers pass it." Give one honest weakness and show the fix. The reported candidate kept each old function and added overloads, and the interviewer then asked this question. The source advises growing one schedule model instead.
2. **Costs and millions of queries:** One query costs $O(w)$, which is tiny for a real store. For many queries, call `open_intervals` once and use binary search on the start values, which gives $O(\log m)$ for $m$ merged pairs. At one-minute precision, a table of 10080 bits also works. It needs 1260 bytes and answers in $O(1)$ time.
3. **Holidays and special dates:** Add a map from a calendar date to a list of windows, and let it replace the weekly list for that date. The query must then carry a date. Look up both today and yesterday through the same function, so that a late window from the day before still counts. Ask whether a holiday also cuts off the late window from the evening before, because that is a business rule.
4. **Timestamps and time zones:** Store a time zone name with each store, such as `America/Chicago`. Convert the timestamp to local time in that zone, and read the weekday, hour and minute from it. The schedule stays in wall-clock time. On the two days when the clocks change, a window that spans the change lasts an hour more or less, and that matches what the sign on the door says.
5. **Testing:** Test the opening minute, the minute before closing and the closing minute. Then test both sides of midnight, Sunday into Monday, and an open day after a closed day. Add bad input and an empty schedule. Finally, compare all 10080 minutes of random schedules with the minute-by-minute brute force.

**Pitfalls:**

- Checking only today's windows. Saturday at 01:00 then looks closed, although the Friday window is still running.
- Applying the after-midnight part to today. Friday at 01:00 then looks open for a window that starts on Friday at 22:00.
- Computing yesterday as `day - 1` in Java. Monday gives -1 and an array access fails. In Python the same index silently reads Sunday, which happens to be right here but hides a bad day in other places.
- Mixing `<` and `<=` at the closing time. One rule in one place prevents this.
- Comparing the hour and the minute separately, as in `hour >= openHour && min >= openMin`. This says that 10:00 is before 09:30.
- Writing a new overload for each step. The code runs, but the reader must then compare four similar functions. Aim for under 40 minutes for all four steps, because the reported round took about 50.
- Changing the input shape without asking first.

**Java version for the interview:** The reported round accepted only Java. This code covers all four steps. It was not compiled or run. The tested version is `solution.py`.

```java
import java.time.DayOfWeek;
import java.time.LocalTime;
import java.util.EnumSet;
import java.util.List;
import java.util.Set;

/** One opening window. It belongs to the day on which it starts. */
record Window(LocalTime opens, LocalTime closes) {
    Window {
        if (opens.equals(closes)) {
            throw new IllegalArgumentException("window must not open and close at the same time");
        }
    }

    boolean endsNextDay() {
        return closes.isBefore(opens);
    }

    boolean coversOnStartDay(LocalTime now) {
        return !now.isBefore(opens) && (endsNextDay() || now.isBefore(closes));
    }

    boolean coversOnNextDay(LocalTime now) {
        return endsNextDay() && now.isBefore(closes);
    }
}

class StoreSchedule {
    private final List<Window> windows;
    private final Set<DayOfWeek> openDays;

    StoreSchedule(List<Window> windows, Set<DayOfWeek> openDays) {
        this.windows = List.copyOf(windows);
        this.openDays = Set.copyOf(openDays);
    }

    boolean isOpen(DayOfWeek day, int hour, int min) {
        LocalTime now = LocalTime.of(hour, min);  // rejects 24:00 and 9:60
        DayOfWeek yesterday = day.minus(1);       // MONDAY.minus(1) is SUNDAY
        return (openDays.contains(day)
                    && windows.stream().anyMatch(w -> w.coversOnStartDay(now)))
            || (openDays.contains(yesterday)
                    && windows.stream().anyMatch(w -> w.coversOnNextDay(now)));
    }
}

class Main {
    public static void main(String[] args) {
        StoreSchedule store = new StoreSchedule(
            List.of(new Window(LocalTime.of(22, 0), LocalTime.of(2, 0))),
            EnumSet.of(DayOfWeek.FRIDAY, DayOfWeek.SATURDAY));
        System.out.println(store.isOpen(DayOfWeek.SUNDAY, 1, 0));   // expected: true
        System.out.println(store.isOpen(DayOfWeek.FRIDAY, 1, 0));   // expected: false
        System.out.println(store.isOpen(DayOfWeek.SUNDAY, 2, 0));   // expected: false
    }
}
```

`LocalTime` has no 24:00, so this version writes a midnight closing time as `LocalTime.MIDNIGHT`. A window from 22:00 to 00:00 then counts as crossing midnight and covers nothing on the next day. A full 24-hour day has no form in this version. Split it into 00:00 to 12:00 and 12:00 to 00:00, or store minutes as integers, as the Python version does. Records need Java 16 or later, so use a small final class if the editor runs an older version.

**How to say it in the interview:**

1. "I will start with one window and agree on the boundary. I count the opening minute as open and the closing minute as closed."
2. "I will put this in a small schedule class now, because I expect the hours to get more complex. I will compare times as one value and not as separate hours and minutes."
3. "For weekdays I add a set of open days, and for several windows I add a list. The query method keeps its shape, and I run the earlier tests again after each step."
4. "For late nights, a window belongs to the day it starts on. The store is open if one of today's windows covers now, or if one of yesterday's windows crossed midnight and has not closed yet."
5. "Yesterday wraps around, so Monday looks back at Sunday. I will test Friday at 01:00, Saturday at 01:59 and 02:00, and Sunday night into Monday."
6. "A query is linear in the windows of two days. If you want many queries, I can merge the week once and use binary search. I would also like your view on the names, because readability matters here."
