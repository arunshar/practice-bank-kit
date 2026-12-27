# a086: Longest consecutive login streak

**Kind:** coding | **Topic:** arrays, hashing and prefix sums | **Roles:** SWE | **Level:** SDE I | **Round:** loop, paired with the leadership principle block about GenAI use | **Reported:** month not stated | **Mentions:** 1 (single report) | **Difficulty:** easy

**Source:** a reported Amazon interview (month not stated). Only a two-line summary was available. It gave the record shape, the goal and the reset rule. The function signatures, worked examples, limits, variants and follow-ups below were written for this bank.

## Problem

A service keeps a log of logins. Each record holds a user id and the calendar date of the login, written as text such as `"2026-05-03"`.

Find the length of the longest run of consecutive days on which a user logged in. A run continues when the next login day is the very next calendar day. A larger gap ends the run, and the next login starts a new run of length 1.

A run belongs to one user. Return the best length over all users.

```python
def longest_login_streak(records: Iterable[tuple[str, str]]) -> int: ...
```

The report says that the code was checked by a dry run and was not executed. Practice tracing it by hand on a small input.

## Examples

**From the source:** The summary showed only the shape of the input, `[{user_id, "2026-05-03"}, ...]`. It gave no expected output.

**Added for this bank:** Each record is a `(user_id, date)` pair.

Example 1:

```text
records = [("ana", "2026-05-03"), ("ana", "2026-05-01"), ("ana", "2026-05-02"),
           ("ana", "2026-05-05"), ("ben", "2026-05-04"), ("ben", "2026-05-05")]
result  = 3
```

Ana logged in on 1, 2 and 3 May. She missed 4 May, so 5 May starts a new run. Ben's login on 4 May does not fill Ana's gap.

| Example | Records | Result | Reason |
|---|---|---|---|
| 2 | ana on 2026-05-03, twice | 1 | Two logins on one day count as one day. |
| 3 | ana on 2028-02-28, 2028-02-29, 2028-03-01 | 3 | 2028 is a leap year. |
| 4 | ana on 2027-02-28, 2027-03-01 | 2 | 2027 has no 29 February. |
| 5 | ana on 2026-12-31, 2027-01-01 | 2 | A run can cross a year boundary. |
| 6 | none | 0 | There are no logins. |

## Constraints

The source gave no limits. This entry assumes the following limits.

- There are up to $10^6$ records, in any order.
- A user id is a non-empty string.
- A date is a real calendar date written as `YYYY-MM-DD` with ASCII digits.

## Variants

The source listed no variants. These were added for this bank.

1. **One answer per user:** Return a dictionary from each user id to that user's longest run.

   ```python
   def longest_streak_by_user(records) -> dict[str, int]: ...
   ```

2. **Report the run itself:** Return the user, first day, last day and length of the best run, or `None` when there are no records.

   ```python
   def longest_streak_details(records) -> Optional[Streak]: ...
   ```

3. **Forgive missed days:** Two neighboring login days stay in one run when at most `allowed_missed_days` days were missed between them. The result counts only the days with a login.

   ```python
   def longest_streak_with_missed_days(records, allowed_missed_days: int) -> int: ...
   ```

4. **Current streak:** Return the length of one user's run that is still alive on the date `today`.

   ```python
   def current_streak(records, user_id: str, today: str) -> int: ...
   ```

5. **Live log:** Records arrive one at a time and in any date order. After each record, report the longest run seen so far.

   ```python
   class StreakTracker:
       def record(self, user_id: str, login_date: str) -> int: ...
       def longest(self) -> int: ...
   ```

## Follow-ups

The source listed no follow-ups. These are likely ones, added for this bank.

1. What changes if the records already arrive in date order?
2. How would you handle raw timestamps from users in different time zones?
3. The log does not fit in the memory of one machine. What do you do?
4. How would you answer this in SQL?
5. How would you test this function, given that you cannot run it in the interview?

## Assumptions

1. **Scope of a run:** The summary does not say whether the answer is per user or overall. The base function computes runs per user and returns one overall maximum. Variant 1 returns every user's answer.
2. **Gap rule:** The source says that a gap of more than one day resets the run. This entry reads the gap as the difference between two dates. A difference of 1 continues the run, and a difference of 2 or more resets it. Under the other reading, one missed day is forgiven, and Variant 3 with `allowed_missed_days = 1` covers that.
3. **Duplicates:** Several logins by one user on one day count as one day.
4. **Order:** The records can arrive in any order.
5. **Record form:** The source shows an object with a user id and a date but does not name the date field. This entry uses a `(user_id, date)` pair.
6. **Empty input:** The base function returns 0, Variant 1 returns an empty dictionary and Variant 2 returns `None`.
7. **Smallest run:** A single login day is a run of length 1, and its first and last days are the same.
8. **Ties in Variant 2:** The run with the earliest first day wins. If that also ties, the smallest user id in string order wins.
9. **Current streak:** A run is alive when its last day is `today` or the day before, because the user can still log in today. Logins after `today` are ignored. A user with no live run gets 0.
10. **Bad input:** A malformed or unreal date, an empty or non-string user id, and a negative or non-integer `allowed_missed_days` each raise `ValueError`.
11. **User ids:** Ids are compared exactly, so `"Ana"` and `"ana"` are two users.
