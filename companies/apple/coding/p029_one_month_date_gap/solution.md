# p029: Solution

**Clarifying questions:** This round mainly tests whether you define the problem before you code. The first five questions are the ones that the candidate asked.

- What is the input format? (Fixed `YYYY-MM-DD` strings.)
- Do time zones or times of day matter? (No.)
- Do leap years matter? (No.)
- Can the two dates fall in different years? (Yes, so December to January must work.)
- Is one month a calendar month or a fixed 30 days? (A calendar month.)
- What should January 31 to February 28 return? (The interviewer did not care. State your choice.)
- Is the first date never later than the second? (Yes.)
- Is the input always valid? (Yes.)

**Brute force:** Start at `date1` and step one day at a time until `date2`. Count how many times a new month starts, then compare the day numbers if the count is 1. This takes $O(D)$ time for a gap of $D$ days and $O(1)$ space. The tests use it as the independent check.

**Optimal approach:** The key idea is to number the months on one line. Month $m$ of year $y$ gets the number $12y + m$. December 2025 and January 2026 then get neighboring numbers, so a year boundary needs no special case.

The month difference is $g = 12(y_2 - y_1) + (m_2 - m_1)$. There are three cases:

1. If $g = 0$, return `WITHIN_ONE_MONTH`.
2. If $g \ge 2$, return `OVER_ONE_MONTH`.
3. If $g = 1$, compare the day numbers. An equal day is exact, a smaller second day is within, and a larger one is over.

These cases are the same as one comparison of two pairs. Compare $(12y_2 + m_2,\ d_2)$ with the target $(12y_1 + m_1 + 1,\ d_1)$. Python compares the first items and looks at the second items only on a tie. `solution.py` uses this form because it extends to $n$ months by changing 1 to $n$. In the interview, the three explicit cases are easier to read, and either form is fine.

**Why it is optimal:** The input has a fixed size of 20 characters. The method does a fixed number of steps, and any method needs at least one step, so no method is faster by more than a constant factor. The result is correct because the three cases cover every $g \ge 0$. The condition `date1 <= date2` rules out a negative $g$.

**Complexity:** `classify` takes $O(1)$ time and $O(1)$ space. This also holds for all the variants.

**Variants:**

- **Fixed length:** `classify_fixed_days` subtracts the two dates and compares the number of days with 30. January 31 to March 2, 2026 is exactly 30 days, but the calendar rule calls it over one month. March 15 to April 15 is 31 days, so this variant calls it over one month.
- **Month-end rule:** `classify_month_end` builds the target date in the next month and uses day $\min(d_1, L)$, where $L$ is the length of that month. It then compares full dates. This rule needs leap years, because $L$ is 28 or 29 for February. It differs from the base rule only when $d_1 > L$ and `date2` is the last day of that next month. The base rule says within, and this rule says exact.
- **Either order:** `classify_any_order` puts the earlier date first and calls the base function. The swap belongs in its own function, so the base function can still report a wrong order.
- **Several months:** `compare_to_months` adds $n$ to the month number of the target. Nothing else changes.

**Follow-ups:**

1. **Built-in libraries:** Yes, I would use one in production. Parsing and calendar checks are easy to get wrong, and a library has already been tested. I would write my own only if a dependency or a measured speed problem ruled it out. The interviewer accepted this answer. The library still does not choose the business rule, so I keep the three cases in my own small function. In Python, `datetime.date` parses and validates but has no "add one month" operation. `classify_with_library` shows this split. Many libraries that do add months fall back to the last day of a short month, which is the month-end variant. I would read the documentation before I rely on that.
2. **Start dates with no exact partner:** They are the dates whose day number does not exist in the next month. In a year with a 28-day February these are January 29, 30 and 31, March 31, May 31, August 31 and October 31. That makes 7 dates, and a leap year has 6. For these dates the label moves from within to over with no exact day between them. This is fine for a rough label. It is a bug if some action must run on the exact day.
3. **Invalid input:** I check the shape, the ASCII digits, the month range and the day range, including February 29. Then I check the order. I raise a clear error and do not return one of the three labels, because a wrong label hides the problem from the caller.
4. **Time zones:** A timestamp has no single calendar date until someone picks a zone. I would ask whose calendar counts, such as the user's or the store's. I would convert both timestamps to that zone, take the dates, and call the same function. The core rule does not change.
5. **Testing:** I test every row of the rule table, with days just below, equal and just above. I add December to January, the same month in different years, the same date twice, and January 31 with late February and March 1. Then I compare against the day-by-day brute force on random pairs, with many starts at the end of a month.
6. **Monthly renewals:** The base rule is not good enough. A subscription that starts on January 31 would have no exact renewal day in February. I would use the month-end rule and compute each renewal from the original start date. If I chain from the last renewal, January 31 becomes February 28 and then March 28, so the customer loses the 31st. I would confirm the rule with the billing team.

**Pitfalls:**

- Starting to code before you define one month is the main risk in this round.
- Comparing only `m2 - m1` breaks from December to January. It also treats April 2025 and April 2026 as the same month.
- Checking only for equal day numbers is wrong, because January 15 and March 15 also match.
- Using 30 days changes the answer for most pairs of neighboring months.
- Calling January 31 to February 28 exact contradicts the agreed rule. If you prefer that answer, say so and change the rule first.
- Building the target as a real date can fail. February 31 does not exist, and the month after December 9999 is outside the range of Python's `datetime.date`.
- A lenient parser accepts more than the stated format. On Python 3.14, `date.fromisoformat` accepts `20260115` and `strptime` with `%Y-%m-%d` accepts `2026-1-5`.
- `int` accepts digits from other scripts, so the parser checks for the ten ASCII digits.

**How to say it in the interview:**

1. "Before I code, I want to define one month. Do you mean a calendar month or 30 days? Do time zones, leap years or times of day matter?"
2. "Here is my rule. I count the month difference from year and month. Zero is within, and two or more is over. If it is one, the day numbers decide."
3. "Under this rule, January 31 to February 28 is within one month. Is that acceptable, or do you want the month-end rule?"
4. "I turn year and month into one number, so December to January needs no special case." Write the function with the three explicit cases.
5. "I will trace March 15 to April 14, 15 and 16, and then December 20 to January 20." Run these if the editor allows it.
6. "It takes constant time and space. In production I would let a date library parse and validate, and keep this rule in a small tested function."
