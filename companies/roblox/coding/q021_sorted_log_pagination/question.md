# q021: Cursor pagination over sorted logs

**Metadata:** kind: coding | topic: binary search on index and on answer | roles: SWE | level: untagged | round: untagged | reported month: untagged | mentions: 1 (single report) | difficulty: medium

**Source:** This is a reported Roblox interview (month not given). Only a one-sentence summary was available. It asks for cursor-based pages over sorted logs, with a stable order and a correct continuation. Its tags are sorting, streaming and backend. The signature, the examples, the limits, the variants and the follow-ups below were written for this bank.

## Problem

A service keeps a log in memory. Each entry has an integer `timestamp`, an integer `id` that is unique across the log, and a text `message`. The log is sorted by `timestamp`, and entries with the same timestamp are sorted by `id`. Many entries can share one timestamp.

A client reads the log one page at a time. It sends a page size and the cursor from its previous call. The service answers with the next entries and a new cursor.

`get_page(logs: Sequence[LogEntry], limit: int, cursor: Optional[str] = None) -> Page`

- `LogEntry` has the fields `timestamp`, `id` and `message`.
- `Page` has the fields `entries` and `next_cursor`.
- A cursor of `None` asks for the first page.
- `next_cursor` is `None` when no entry follows the page.

You decide what the cursor text holds. The client stores it and sends it back without reading it. The service keeps no memory of the client between calls.

Two rules must hold:

1. **Stable order:** The same call on the same log returns the same page, and pages follow the log order.
2. **Correct continuation:** Each call continues exactly where the previous page stopped. It repeats no entry and skips no entry that was already in the log and is still there. This must hold when entries are added or deleted between calls.

Also write a small helper that the tests and one variant use:

`cursor_for(entry: LogEntry) -> str` returns the cursor that marks the position of the given entry.

## Examples

Every example was written for this bank. They all use this log, shown as `(timestamp, id, message)`:

```text
(10, 4, "boot")
(20, 1, "login")
(20, 3, "error")
(20, 7, "retry")
(30, 2, "error")
```

| Call | Ids returned | `next_cursor` |
|---|---|---|
| `get_page(logs, 2)` | 4, 1 | a cursor A |
| `get_page(logs, 2, A)` | 3, 7 | a cursor B |
| `get_page(logs, 2, B)` | 2 | `None` |
| `get_page(logs, 5)` | 4, 1, 3, 7, 2 | `None` |
| `get_page([], 3)` | none | `None` |

**Deleted entry:** The client holds cursor A, and then entry 1 is deleted. `get_page(logs, 2, A)` still returns ids 3 and 7.

**Added entries:** The client reads three entries and stops after id 3. Then `(20, 2, "late")` and `(20, 5, "new")` join the log. The next call with limit 5 returns ids 5, 7 and 2. Entry `(20, 2)` sorts before the stopping point, so this client does not see it.

## Constraints

The source gives no limits. This bank uses these working limits.

- The log holds between 0 and 1,000,000 entries.
- Timestamps and ids are integers of any sign.
- `limit` is at least 1, and it can be larger than the log.
- A call deep in the log should read far fewer entries than the whole log.

## Variants

All of these were added for this bank.

1. **Polling a growing log:** `tail_page(logs, limit, cursor)` returns the same entries as `get_page`. Its cursor stays usable at the end of the log, so a reader can poll for new entries.
2. **Paging backward:** `get_previous_page(logs, limit, cursor)` returns the entries just before the cursor, oldest first. `get_page_newest_first(logs, limit, cursor)` returns them newest first. A cursor of `None` starts from the end of the log. With the example log and limit 2, newest first gives ids 2, 7, then 3, 1, then 4.
3. **Filter with a work limit:** `get_matching_page(logs, limit, matches, max_examined, cursor)` returns only the entries that pass `matches`. One call may look at no more than `max_examined` entries. For errors with limit 2 and a budget of 2, the calls return no entry, then id 3, then id 2.
4. **Several sorted logs:** `get_page_from_shards(shards, limit, cursor)` pages over many sorted logs as if they were one.
5. **No ids:** `get_page_without_ids(logs, limit, cursor)` works on `(timestamp, message)` pairs. Equal pairs may repeat, and new pairs only join at the end. For `(1, a), (2, b), (2, b), (2, b), (3, c)` with limit 2, the page sizes are 2, 2 and 1.
6. **Database table:** `get_page_sql(connection, limit, cursor)` returns the `get_page` result from a SQLite table `logs(timestamp, id, message)`.

## Follow-ups

All of these were added for this bank.

1. Why not use a page number or an offset?
2. What does a client see when new entries arrive between its calls, and what if one arrives late with an old timestamp?
3. How would you give a client a fixed view of the log for its whole walk?
4. A client edits the cursor, or changes its filter in the middle of a walk. What should happen?
5. How would you serve this from a database, and which index do you need?
6. The logs come from many servers as a stream. When is it safe to show an entry?

## Assumptions

- **Order:** The full sort key is `(timestamp, id)`, ascending. The id breaks every timestamp tie, and no two entries share an id.
- **Sorted input:** The caller guarantees the order. The functions do not check it, because a check would read the whole log.
- **Cursor boundary:** A cursor is exclusive. The entry that it marks never appears in the next page, forward or backward.
- **Missing entry:** A cursor stays valid after its entry is deleted. The next page starts at the first remaining entry past that position.
- **End of the log:** `next_cursor` is `None` when the page reaches the end, even when the page is exactly full. No extra empty page is needed.
- **Cursor at or past the end:** The page is empty and `next_cursor` is `None`.
- **Tail reader:** An empty page returns the cursor that came in. That is `None` when the log has never shown an entry.
- **Late entries:** An entry that lands before the cursor is not shown to that client.
- **Filtered pages:** A page can be short or empty while its cursor is not `None`. Only `None` means the end. A page that fills up before the end also returns a cursor, so the last page can be empty.
- **Examined entries:** The next filtered call starts after the last entry examined, so a full walk tests each entry once.
- **No ids:** Old entries may be removed from the front in whole timestamp groups. A removal that cuts into the group at the cursor breaks the count, so the client can miss entries of that group. It still gets every entry with a later timestamp.
- **Bad limit:** A limit or budget that is not an integer of at least 1 raises `ValueError`. A boolean also raises it.
- **Bad cursor:** Text that the service could not have issued raises `ValueError`, also on an empty log. The one exception is `get_page_from_shards` with an empty list of shards, which returns an empty page without checking the cursor. The empty string is such a text. A cursor from the version without ids is not valid in the versions with ids, and the reverse holds too.
- **Input:** The functions do not change the log.
