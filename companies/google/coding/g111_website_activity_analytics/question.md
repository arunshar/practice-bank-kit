# g111: Website activity analytics: unique users per activity and average time on site

**Metadata:** kind coding | topic arrays, hashing and prefix sums | roles not stated | level not stated | round phone screen (60 minutes) with a lighter SQL section | reported Jun 2026 (last asked 2026-06-26) | difficulty medium | mentions 1

**Source note:** This is a reported Google interview (Jun 2026).

## Problem

You receive a collection of records from a website. Each record describes one action by one user and has three fields.

- `user_id`: a number that identifies the user.
- `timestamp`: a string such as `2024-07-26 10:00:00`.
- `activity`: the name of the action, such as `login`, `view`, `purchase` or `logout`.

Implement two analytics.

1. Return a map from each activity to the number of different users who did it.
2. Return the average time a user spends on the website, in seconds.

Agree on the session rules with the interviewer before you write code. The rules must cover users who never log out, users with several sessions and records that arrive out of time order. The report says the screen gave more weight to the discussion of edge cases than to perfect final code.

## Examples

**Records from the source:** All are dated 2024-07-26. Each row is (user_id, time, activity).

```
(1, 10:00:00, login)
(2, 10:05:00, login)
(1, 10:10:00, view)
(1, 10:15:00, purchase)
(2, 10:20:00, view)
(3, 10:25:00, login)
(1, 10:30:00, logout)
```

The list ends with a trailing comma, so it may be incomplete. The source shows no expected output.

**Expected results (written for this bank, derived from the records above):**

- The unique users are login 3, view 2, purchase 1 and logout 1.
- The average over users with a finished session is 1800 seconds, because only user 1 has one.
- The average over all three users is 600 seconds.

**Two sessions (added for practice):** One user logs in at 09:00:00, out at 09:10:00, in at 12:00:00 and out at 12:05:00. That user spent 900 seconds on the site.

**Messy log (added for practice):** The records arrive as (7, 10:20:00, logout), (7, 10:05:00, login) and (7, 10:00:00, login). User 7 spent 1200 seconds on the site.

## Constraints

The source states none. These are practice assumptions. In the interview, propose the session rules yourself.

- There are at most about 10^6 records, and they fit in memory.
- A timestamp has the exact form `YYYY-MM-DD HH:MM:SS`, and all timestamps share one time zone.
- Records can arrive in any order, and exact duplicates can occur.
- A session runs from a login to the next logout. A repeated login and a logout with no open session are ignored. A login with no later logout adds no time.
- In one second, an open session ends before a new login starts one. With no open session, a login and a logout in the same second form a session of length zero.
- A user's time is the sum of that user's finished sessions. The default average divides by the users with a finished session, and it is 0.0 when there are none.
- Malformed records raise `ValueError`.

## Variants

- Average over every user who appears in the records.
- Average over only the users who have at least one finished session.

## Follow-ups

The source shows no follow-up questions. These were added for practice.

1. A user closes the browser and never logs out. How would you still count that visit?
2. The log is too large for one machine. How would you compute both results?
3. The records arrive as a live stream, sometimes late. What changes?
4. The same screen had a SQL section. Write both analytics in SQL over a table `events(user_id, ts, activity)`.

## Assumptions

The source leaves these points open. Each line states the choice used in this bank.

- **Names and formats:** The source gives no function names. A record is a dictionary with the keys `user_id`, `timestamp` and `activity`.
- **Bad input:** A missing key, a non-integer `user_id` (booleans included), an empty or non-string activity, or a malformed or impossible timestamp raises `ValueError`. Zero and negative ids are ordinary ids.
- **Activity names:** They are case-sensitive, and any non-empty name is allowed. Only `login` and `logout` affect time on site.
- **Order:** Time order comes from the timestamps, never from the position of a record in the input.
- **Session:** A login starts a session when the user has none open. The next logout ends it.
- **Repeated events:** A login during an open session is ignored, so the earliest login counts. A logout with no open session is ignored.
- **Unfinished session:** A login with no later logout adds no time.
- **Same second:** If a session is open, a logout at that second ends it first, and then a login at that second starts a new one. If no session is open, the login counts first, and a logout at that second ends a session of length zero.
- **Other activity:** A `view` or `purchase` neither starts nor extends a session.
- **Several sessions:** A user's time is the sum of that user's finished sessions.
- **Zero-length session:** It is a finished session, so its user counts in the average.
- **Average:** The default divides by the users with at least one finished session. The other variant divides by every user in the records.
- **Empty case:** The average is 0.0 when the divisor would be zero. Empty input gives an empty map.
- **SQL:** The real SQL prompt is unknown. The SQL practice here assumes that the table holds valid values.
