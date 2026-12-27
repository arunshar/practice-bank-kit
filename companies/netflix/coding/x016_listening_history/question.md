# x016: Listening history with add, remove and clear

**Metadata:** kind: coding | topic: trees, tries and linked lists | roles: Software Engineer, content organization | level: not stated | round: technical phone screen with live coding | reported month: Jan 2026 | mentions: 1 | difficulty: not hard, in the candidate's view

**Source:** This is a reported Netflix interview (Jan 2026). The page tags the interview itself as Oct to Dec 2025. Only short summaries were available. The candidate first described a playlist with a shuffle, and later corrected this to the listening history below. The correction gives the four operations in a few words, so the signatures and the exact rules are this bank's. A trend guide lists the topic with a count of 2, in a row that it shares with x015.

## Problem

Build the listening history of one user. Each record says which song was heard and at what time. The history must support four operations:

- Add a song together with the time when it was heard.
- Return all records in time order.
- Remove a song's listening record.
- Delete all records.

You write the code live, and it must pass tests on the spot.

**Class to write:** `ListeningHistory()` with these methods.

- `add(song, listened_at) -> bool` stores one record. It returns `False` when the same song is already stored at the same time.
- `history() -> list[Listen]` returns every record, earliest first. A `Listen` is a named tuple `(song, listened_at)`.
- `remove(song) -> int` deletes every record of that song and returns how many were deleted.
- `clear() -> int` deletes all records and returns how many were deleted.
- `len(history)` gives the number of stored records.

## Examples

The source gives no example for the history. These examples were written for this bank.

**Example 1:** The calls run from top to bottom on one object.

| Call | Result |
|---|---|
| `add("Blue", 30)` | `True` |
| `add("Red", 10)` | `True` |
| `add("Blue", 20)` | `True` |
| `history()` | `[("Red", 10), ("Blue", 20), ("Blue", 30)]` |
| `remove("Blue")` | `2` |
| `history()` | `[("Red", 10)]` |
| `clear()` | `1` |
| `history()` | `[]` |

**Example 2:** Add `("Zoo", 5)`, `("Ant", 5)` and `("Mid", 4)` in this sequence. Then `history()` returns `[("Mid", 4), ("Zoo", 5), ("Ant", 5)]`, because equal times keep the sequence of the add calls.

**Example 3:** Add `("Red", 10)` twice. The second call returns `False`, and the history holds one record.

## Constraints

- The source gives no size limits. Aim for a history with $10^5$ records or more.
- Records can arrive in any time order.
- A time is a non-negative integer number of seconds, and a song is a non-empty string.

## Variants

1. **Remove one listen:** Delete a single record and keep the other listens of that song. Write `remove_listen(song, listened_at) -> bool`. With `("Blue", 20)` and `("Blue", 30)` stored, `remove_listen("Blue", 20)` leaves `[("Blue", 30)]`. This is the second way to read the reported remove operation, and the example is this bank's.
2. **Playlist with shuffle:** This is the first version of the report. The candidate later said that the shuffle was probably a memory mistake. Write `MusicPlaylist(rng=None)` with `add(song)`, `remove(song)`, `shuffle()` and `songs()`. The shuffle puts the songs in a random order.
   - Example from the source: add `"Song1"`, add `"Song2"`, remove `"Song1"`, and shuffle. The page prints the playlist without showing the result, which must be `["Song2"]`.
3. **Group the history:** The guide mentions grouping of viewing history but gives no details. This bank asks for two groupings.
   - `by_day()` returns `(day, records)` pairs, where day 0 covers the seconds 0 to 86,399.
   - `by_song()` returns `(song, times)` pairs.
   - Example from this bank: the records are `("Red", 0)`, `("Blue", 86399)`, `("Red", 86400)` and `("Blue", 200000)`. By day, the groups are day 0 with the first two records, day 1 with the third and day 2 with the last. By song, the result is `[("Red", [0, 86400]), ("Blue", [86399, 200000])]`.

## Follow-ups

The report itself names no follow-ups. The trend guide says that follow-ups on object design questions of this kind often turn to system design, with a focus on lasting storage and scale. Question 4 covers that direction. The wording of all six questions is this bank's.

1. What does each operation cost, and what changes when records almost always arrive in time order?
2. The screen shows the newest records first, 20 at a time. How do you serve one page?
3. Several threads use the same history. What do you protect?
4. The service has millions of users, and the data must survive a restart. How do you store it?
5. How do you group by day for a user in another time zone?
6. Which tests do you write live, before the interviewer asks for them?

## Assumptions

- **Several listens:** One song can have many records with different times. The source leaves this open.
- **Meaning of remove:** The report can mean all records of a song or one single listen. `remove(song)` deletes all of them, and `remove_listen` deletes one.
- **Repeated add:** The pair of song and time identifies a record. A repeated add changes nothing, so the record keeps its place.
- **Equal times:** Different songs may share a time. They appear in the sequence of their add calls. A record that was removed and added again counts as a new add.
- **Missing records:** Removing something that is not stored is not an error. The result is `0` or `False`.
- **After a clear:** The object can be used again at once. A later add may carry a time from before the clear.
- **Returned lists:** The caller gets a new list, so changing it does not change the history.
- **Names:** Songs match exactly, including letter case and spaces.
- **Bad input:** A song that is not a string or is empty raises `ValueError`. A time that is negative, a boolean or not an integer also raises `ValueError`. The stored records do not change.
- **Days:** A day has 86,400 seconds and starts at a multiple of 86,400, which is midnight UTC for Unix times. Days without records are left out.
- **Sequence of groups:** Days ascend. Songs follow their first record in `history()`, and the times of each song ascend.
- **Playlist rules:** Each song appears once, as in the source's own code. A new song goes to the end, and a removal keeps the sequence of the others. `add` and `remove` return `False` when they change nothing.
- **Shuffle rule:** Every arrangement is equally likely, including the current one. The optional `rng` is a `random.Random` object that makes tests repeatable.
