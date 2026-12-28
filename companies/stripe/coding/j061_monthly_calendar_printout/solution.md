# j061: Solution

**Clarifying questions:**

- Which day starts a week, and what is the exact width of a cell?
- Should lines keep trailing spaces, and how is the title centered?
- What should the weekday function return: a name or a number?
- How should I treat a date that does not exist, such as 29 February 2023?
- May I use any standard helper, or is every date module banned?

**Brute force:** Start at 1 January 1900 with the value Monday. Step forward one day at a time, and update the day, month, year and weekday until you reach the target. This takes $O(D)$ time, where $D$ is the number of days since 1900. $D$ is about 3 million at the end of the range. The space is $O(1)$.

A middle step adds 365 or 366 for each earlier year. That takes $O(Y)$ time for $Y$ years since 1900, which is at most 8,099 additions.

**Optimal approach:** A weekday is the number of elapsed days taken modulo 7. You can count the elapsed days without visiting them.

1. Add 365 for every whole year since 1900.
2. Add one day for every leap year among those years. The function $L(n) = \lfloor n/4 \rfloor - \lfloor n/100 \rfloor + \lfloor n/400 \rfloor$ counts the leap years from 1 to $n$. The leap days you need are $L(year - 1) - L(1899)$.
3. Add the lengths of the earlier months of the target year, then add $day - 1$.
4. Number the days with Sunday as 0. Monday is then 1, so the weekday is $(1 + elapsed) \bmod 7$.

For the layout, make a list that starts with one blank cell for each column before day 1. Append every day as a 3-character string. Cut the list into groups of 7, and join each group with one space. Do not add blank cells after the last day, and then no week line ends with a space. The title does need its right side stripped.

**Why it is optimal:** At most 11 months come before the target month, and a month has at most 31 days. So every loop has a fixed bound. The output has at most 8 lines of at most 27 characters. The running time is therefore constant, and no method can do asymptotically better than constant time.

**Complexity:** $O(1)$ time and $O(1)$ space. This treats arithmetic on numbers up to 9999 as constant time. The function `calendar_from_line` also reads its input line, so it needs $O(L)$ time and space for a line of $L$ characters.

**Variants:**

- **Online assessment form:** `calendar_from_line` parses the line and calls `month_calendar`.
- **Phone screen Part 1:** `day_of_week` returns the day name.
- **Phone screen Part 2:** `is_leap_year` holds the rule, and `days_in_month` uses it for February. Writing these two functions first makes Part 2 a very small change.
- **Phone screen Part 3:** `month_calendar` builds the layout on top of the weekday of day 1.

**Follow-ups:**

1. **Choose the leftmost column:** Let $s$ be the index of the first column, with Sunday as 0. The number of blank cells becomes $(w - s) \bmod 7$, where $w$ is the weekday of day 1. Rotate the header by $s$. `month_calendar_starting` does this.
2. **Weekday without a loop over years:** The leap-year count $L(n)$ above already does this. Sakamoto's method and Zeller's congruence are two known closed formulas. In an interview I would keep the elapsed-day count, because I can derive it and check it against the anchor.
3. **Dates before 1900 (likely question, mine):** The count works with a negative difference, because Python's `%` returns a value from 0 to 6 for a positive divisor. C and Java can return a negative remainder, so you would add 7 there. Old dates also raise a question about which calendar system applies.
4. **How to test it (likely question, mine):** Check the anchor, 1900 (not leap), 2000 (leap), a month that starts on Sunday and a month that needs six week lines. Then compare against a day-by-day walk.

**Pitfalls:**

- The title padding is not symmetric when it is odd. For `May 2023`, `center(27)` puts 10 spaces on the left and 9 on the right. A hand-written `(27 - len(title)) // 2` gives 9 on the left, which is wrong.
- The anchor is a Monday, but the first column is Sunday. You need the offset of 1.
- 1900 is not a leap year, and 2000 is.
- The leap count must stop at $year - 1$. The leap day of the target year belongs to the month lengths.
- `center(27)` leaves spaces after the title, so strip them. If you pad the last week to 7 cells, you must strip that line too.
- A month that starts on Sunday has no blank cells. February 2026 then fills exactly four week lines.
- Python accepts a negative list index without an error. A month of 0 would silently read December, so validate the labels first.
- `str.isdigit` accepts digits outside ASCII, so the parser compares against the ten ASCII digits.

**How to say it in the interview:**

1. "I will restate the format: a centered title, a fixed header, and Sunday-first weeks with 3-character cells."
2. "I cannot use date libraries, so I will count the days since Monday, 1 January 1900, and take that modulo 7."
3. "I will write the leap-year rule and the month length first, because both the weekday and the layout need them."
4. "A year-by-year loop is fine at this size. I can also count leap years with three divisions, which makes it constant time."
5. "For the layout, I will pad with blank cells, slice into weeks of 7 and keep every line free of trailing spaces."
6. "I will test the anchor, the century years, a Sunday start and a six-week month."
