# a119: Detect abusive books in a reading event stream

**Kind:** coding | **Topic:** arrays, hashing and prefix sums | **Roles:** Software Engineer | **Level:** not given (the team is Audible, part of Amazon) | **Round:** phone screen, 60 minutes (the report also mentions a 25 minute coding window) | **Reported month:** Feb 2026 | **Difficulty:** medium | **Mentions:** 1

**Source:** a reported Amazon interview (Feb 2026). A full question page was available. It gives the event fields, the rule, three short examples, the thread-safety discussion, the threshold change and the repeated-event question. The function names, the limits, most of the examples and several variants and follow-ups are mine.

## Problem

An audiobook service receives a stream of reading events, `readBook(user_id, book_id, current_pos_sec, book_duration_sec)`. Each one says that the user is at second `current_pos_sec` of the book, whose audio lasts `book_duration_sec` seconds.

An event is **abusive** when both of these statements hold:

- Its position is at least 95% of the duration, so it is in the last 5%.
- The same user had no earlier event on the same book at or beyond 10% of the duration.

A book is **abusive** when more than 20% of its events are abusive, that is, `abusive_events / total_events > 0.20`. Find the abusive books. Design what you need to store, write the detection logic, and discuss what happens when several threads deliver events. Writing the thread-safe code is optional.

This is a yes or no decision for each book. You are not asked to rank books.

The events are in time order. Write `abusive_books(events)`, where each event is a tuple `(user, book, position_sec, duration_sec)`. It returns the abusive book names in ascending order.

## Examples

The first three rows restate the examples of the source. The exact events in them are my choice.

| Book and events, in order | Output | Reason |
|---|---|---|
| `b1` (120 s): u1 at 0, u1 at 60 | `[]` | Neither event is in the last 5%. |
| `b1` (120 s): u2 at 115 | `["b1"]` | u2 jumped without reaching second 12, so 1 of 1 events is abusive. |
| `b1` (120 s): u1 at 0, u1 at 60, u2 at 115, u1 at 61, u3 at 115 | `["b1"]` | 2 of 5 events are abusive, which is 0.40. |

The next rows are mine. Every book in them lasts 1000 seconds.

| Events for book `B1`, in order | Output | Reason |
|---|---|---|
| ann at 99, ann at 950 | `["B1"]` | Second 99 is below the 10% mark, and second 950 is in the last 5%. |
| ann at 100, ann at 950 | `[]` | Ann reached the 10% mark exactly. |
| ann at 960, bob at 10, 11, 12, 13 | `[]` | 1 of 5 events is exactly 20%, which is not more than 20%. |
| ann at 960, ann at 500 | `["B1"]` | The later visit does not change the earlier event. |
| ann at 500, ann at 960 | `[]` | Ann had passed the 10% mark before. |

As raw data, the first row of this table is `[("ann", "B1", 99, 1000), ("ann", "B1", 950, 1000)]`.

## Constraints

The source gives no limits. These are my choices for practice.

- There are $0 \le n \le 10^6$ events, and `events` can be read only once.
- Positions and durations are whole seconds with $1 \le$ `duration_sec` and $0 \le$ `position_sec` $\le$ `duration_sec`.
- Every event for the same book carries the same duration.

## Variants

1. **Share of users (from the summary line of the source):** The summary speaks of more than 20% of **users** who reach the last 5% without ever passing 10%. Call such a user a **skipper**. A skipper has at least one event in the last 5% and no event strictly between the 10% mark and the start of the last 5%, in any order. A book is abusive when more than 20% of its users are skippers. Write `abusive_books_by_users(events)`.
2. **Users, with order (mine):** A user becomes a skipper at the moment of first reaching the last 5%, if no earlier event was past the 10% mark. What the user does afterwards changes nothing. Write `abusive_books_in_order(events)`.
3. **Amount of audio heard (mine):** The player sends one event at the start of every `sample_sec` seconds of listening. An event at position `p` therefore means that the user heard the audio from `p` to `p + sample_sec`, cut off at the end of the book. A skipper has an event in the last 5% and has heard at most 10% of the audio in total, where a replayed part counts once. The 20% rule counts users. Write `abusive_books_by_coverage(events, sample_sec)`.
4. **Changed thresholds (from the source):** In the middle of the round, the last 5% becomes the last 10%, and 20% becomes 25%. Make `abusive_books` accept `start_percent=10`, `last_percent=5` and `limit_percent=20` as keyword arguments.

Examples for variant 1, all mine, with books of 1000 seconds:

| Events for book `B1`, as user: positions | Output | Reason |
|---|---|---|
| `ann: 50, 960`, `bob: 100, 500, 990`, `cal: 20` | `["B1"]` | Only ann is a skipper, and 1 of 3 users is more than 20%. |
| `ann: 960`, `bob: 10`, `cal: 10`, `dee: 10`, `eve: 10` | `[]` | 1 of 5 users is exactly 20%, which is not more than 20%. |
| `ann: 100, 950` | `["B1"]` | Both positions sit exactly on a limit, and ann is still a skipper. |
| `ann: 101, 950` | `[]` | Second 101 is past the 10% mark. |
| `ann: 960, 500` | `[]` | Ann visited the middle later, and the base version ignores order. |

For variant 3, take `sample_sec = 30` and a book of 1000 seconds.

| Events, as user: positions | Variant 1 | Variant 3 | Seconds heard in variant 3 |
|---|---|---|---|
| `ann: 300, 330, 970` | `[]` | `["B1"]` | 90 |
| `ann: 0, 30, 60, 950, 980` | `["B1"]` | `[]` | 140 |

## Follow-ups

The first three come from the source. The others are mine.

1. **Repeated events:** What if the same user sends the same event again and again? Add a keyword argument `dedupe=False` to `abusive_books`. With `dedupe=True`, an event that repeats the user, book and position of an earlier one is ignored.
2. **Several threads:** Events arrive from many threads, and a reporter reads the results at the same time. What can go wrong, and what do you protect? Write `EventMonitor(start_percent=10, last_percent=5, limit_percent=20, dedupe=False)`, all keyword arguments, with `add(user, book, position_sec, duration_sec)`, `counts(book)` (abusive events, all events), `is_abusive(book)` and `abusive_books()`.
3. **Changing the rule while running:** The thresholds change while the service is live. What happens to the counts that you already have?
4. **Live answers by users:** Do variant 1 as a live service. Write `AbuseMonitor(min_readers=1)` with `add`, `is_abusive(book)` and `abusive_books()`.
5. **Very small books:** A book with one user who skipped is at 100%. How do you avoid flagging it? Support `min_readers`, the fewest users that a book needs before it can be abusive, in `abusive_books_by_users(events, min_readers=1)` and `AbuseMonitor`.
6. **Late events:** Phones go offline and send events hours later, sometimes twice. Which versions still give the right answer?
7. **Limited memory:** There are too many listeners to remember all of them. What can you still promise?
8. **Many machines:** One machine cannot take all the events, and one bestseller gets a large share of them. How do you split the work?
9. **Recent activity only:** Report the books that are abusive over the last 30 days.
10. **Using the result:** What would you check before the company acts against a publisher?

## Assumptions

- **Events or users:** The source conflicts with itself. Its detailed rule counts events, and its summary line counts users. The base version counts events, and variant 1 counts users. Ask the interviewer which one is meant.
- **Exactly 10%:** In the base version, a position of exactly 10% counts as reached, because the rule says "never reached". In variants 1 and 2, a position of exactly 10% has not **passed** the mark, because the summary says "passing".
- **Other limits:** A position at exactly 95% is in the last 5%. A share of exactly 20% is not abusive. In variant 3, hearing exactly 10% still makes a skipper.
- **No rounding:** Limits that fall between two whole seconds are compared exactly. For a book of 30 seconds, the last 5% starts at 28.5, so second 29 is inside and second 28 is not.
- **Earlier means earlier in the input:** The base version and variant 2 take the given order as the time order. An event is never its own earlier event. Variants 1 and 3 and `AbuseMonitor` do not depend on order.
- **Threshold arguments:** Each one is an int from 0 to 100. With `start_percent=0`, a user's first event on a book has still reached nothing before it.
- **Repeated events:** In the base version a repeat is a new event and counts, unless `dedupe=True`. A repeat has no effect in the other versions.
- **Names:** Users and books are non-empty strings. The output uses Python's string order. Histories are kept separately for each book.
- **Bad input:** An empty name, a duration below 1, a position outside 0 to the duration, a number that is not an int (a bool is also rejected), or two durations for one book raises `ValueError`. `sample_sec` and `min_readers` must be ints of at least 1.
- **Bad event in a monitor:** `add` raises `ValueError` and leaves the monitor unchanged.
- **Unknown book:** `counts` returns `(0, 0)` and `is_abusive` returns `False`.
- **Empty input:** No events gives an empty list.
