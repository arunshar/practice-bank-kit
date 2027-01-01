# k001: Filter transaction history and return it in pages

**Kind:** coding. **Topic:** binary search on index and on answer. **Roles:** SWE. **Level:** a candidate with a master's degree. **Round:** onsite coding, reported once as the second half of the order message round (k005). **Reported month:** Dec 2025 (interviews held Apr to Jun 2025), and a May 2026 trend guide. **Mentions:** 10, the most frequent topic in that guide.

**Source:** a reported Coinbase interview (Dec 2025). The report gives the data and a short description of the task. It does not give a signature or an expected output.

## Problem

You run a service that stores money movements. Each record has a time, a unique id, a user id, a currency and an amount. The currency is an integer code, and the amount may be negative.

A screen in the app shows a user their transaction history. Build the endpoint behind that screen.

1. **Filter:** Return the records that match a time range, a user and a currency.
2. **Page:** Return the matching records one page at a time. Compare paging by offset with paging by cursor, and write the code.

No real server is needed. Write a typed interface in your language, as if it were the boundary of a service. No database is needed either. The reported candidate looped over the sample data and explained how a version with a real database would differ.

The interviewer leaves out the function signature on purpose, because the object design is part of what is judged. Design your own first. The tests in this bank need fixed names, so they use this interface:

- `Transaction(time, id, user_id, currency, amount)` is one record.
- `TransactionFilter(start_time=None, end_time=None, user_id=None, currency=None)` holds the conditions, and `matches(row)` applies them to one record.
- `list_transactions(rows, where, newest_first=False)` returns every matching record.
- `InMemoryTransactionHistory(rows)` stores records and has `add(row)`.
- `page_by_offset(where, limit, offset, newest_first)` returns `OffsetPage(items, offset, limit, total)`.
- `page_by_cursor(where, limit, after, before, newest_first)` returns `CursorPage(items, next_cursor, prev_cursor)`.
- `SqlTransactionHistory(connection, rows)` is the database variant with the same methods.

## Examples

These 15 records come from the source, written as `(time, id, user_id, currency, amount)`:

```
(1,11,1,1,10)
(2,12,1,3,11)
(3,13,2,2,-10)
(4,14,2,2,12)
(5,15,1,1,10)
(6,16,1,2,13)
(7,17,1,2,13)
(8,18,1,2,10)
(9,19,1,1,15)
(10,20,1,1,15)
(10,21,1,1,16)
(11,22,1,1,5)
(11,23,1,2,5)
(12,24,1,2,6)
(13,25,1,1,10)
```

The source shows no expected outputs. The requests and results below were written for this bank, and they show record ids only.

| Request | Result |
|---|---|
| user 2 | 13, 14 |
| time from 10 up to but not including 12 | 20, 21, 22, 23 |
| user 1, currency 1, time from 5 up to but not including 11 | 15, 19, 20, 21 |
| user 1, currency 1, pages of 3 | [11, 15, 19], then [20, 21, 22], then [25] |
| the page before [25] in that listing | [20, 21, 22] |
| all records, newest first, first page of 3 | 25, 24, 23 |

## Constraints

- The source states no numeric limits.
- This bank accepts a page size from 1 to 100 and integers that fit in a signed 64-bit column.
- Ids, user ids and currency codes are positive integers. A record or a filter with a value outside these limits, or with a value that is not an integer, raises `ValueError`. A filter field may also be `None`.
- Records may arrive in any order, and several records may share one time.

## Variants

- **Object design version:** The trend guide describes the same task as filtering plus paging with an object-oriented design and no given signature.
- **Data shape:** The report shows the records once as JSON objects and once as Java integer arrays in the order time, id, user_id, currency, amount.
- **Newest first:** This variant was added because a history screen usually shows the latest record at the top.
- **Database version:** The report asks how a real database changes the solution. This bank asks you to write that version too, with SQLite standing in for the database.

## Follow-ups

1. Support paging both forward and backward. The guide calls this a common follow-up.
2. What are the strengths and weaknesses of offset paging and cursor paging?
3. How does the design change when a real database holds the records?
4. What happens when a new record arrives between two page requests? (This one was written for this bank.)
5. What must be ready before this endpoint goes to production? (The source raises production concerns in general, and the wording was written for this bank.)

## Assumptions

The source leaves these points open, and this entry chooses one answer for each.

- **Time range:** The start is included and the end is excluded. A record at exactly the end time is left out. A range whose start equals its end is valid and matches nothing. A start after the end raises `ValueError`.
- **Optional filters:** Every filter is optional, and the filters that are present must all hold. An unknown user or currency gives an empty result.
- **Order:** Records are sorted by time and then by id, oldest first, as in the sample. `newest_first` reverses the whole order, so ids at one time are also reversed.
- **Page size:** The default is 20 and the maximum is 100. A value outside 1 to 100 raises `ValueError`.
- **Offset:** A negative offset raises `ValueError`. An offset at or past the end gives an empty page with the correct total.
- **Cursor format:** The client treats a cursor as an opaque string. A cursor is valid only for the same filter and the same direction. The page size may change between requests.
- **Invalid cursor:** A malformed cursor or one from a different query raises `InvalidCursorError`, which is a kind of `ValueError`. Passing both `after` and `before` also raises `ValueError`.
- **Ends of the list:** `next_cursor` is `None` when no later record exists, and `prev_cursor` is `None` when no earlier record exists. An empty page has neither cursor.
- **Going back:** `before` returns the records just ahead of the cursor in display order. The first page can be shorter than the page size when the page size changed on the way.
- **Changes:** Records are added but never edited or deleted. A repeated id raises `ValueError` and changes nothing. A constructor that receives a repeated id stores none of its rows.
