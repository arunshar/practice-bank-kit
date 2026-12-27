# a083: Restaurant waitlist and table assignment

- **Kind:** coding, filed by the listing as system design, with object-oriented design tags
- **Topic:** stacks, queues and monotonic structures
- **Difficulty:** not stated
- **Roles:** SWE
- **Level:** not stated, and the listing says only that the team was in AWS
- **Round:** phone screen, design and code
- **Reported month:** not stated
- **Mentions:** 1 related discussion, with a single-report badge
- **Source:** a reported Amazon interview

**What the source holds:** Only a two-line listing summary was available, and its last sentence was incomplete. The summary gives the arrival-order rule, the size rule, one example and the advice to ask for the table inventory. The page tags are object-oriented design, concurrency, race condition and queue. The interface, the limits and the remaining rules below are mine.

## Problem

Design and code the waitlist of a restaurant.

**From the source:**

- Parties wait in the order in which they arrived.
- When a table becomes free, it goes to the first waiting party that fits the size of that table.
- "Fits" means more than having enough chairs. A free table for 8 goes to the earliest party of 8, even when a party of 2 arrived before it.
- The prompt does not say which tables exist. The candidate has to ask.

**The size rule used here:** The table size of a party is the smallest number of seats in the restaurant's inventory that holds the party. With tables for 2, 4 and 8, a party of 3 has table size 4, and a party of 5 has table size 8. A party sits only at a table of its own table size.

**What to write here:** Implement `RestaurantWaitlist(tables)`, where `tables` maps each table id to its number of seats. Several host stations may call the same object at the same time.

| Call | Result |
|---|---|
| `join(party_id, size)` | the table id if the party sits down at once, otherwise `None` |
| `release_table(table_id, party_id)` | the id of the party that gets the table next, otherwise `None` |
| `leave(party_id)` | `True` if the party was waiting and is now removed, otherwise `False` |
| `table_of(party_id)` | the table where the party sits, otherwise `None` |
| `party_at(table_id)` | the party at that table, otherwise `None` |
| `waiting()` | the ids of all waiting parties in arrival order |

In `release_table`, `party_id` names the party that is leaving the table.

## Examples

**Example 1, the source's case:** The source says only that a freed table for 8 seats the earliest party of 8 ahead of an earlier party of 2. The table ids, the party names and the other calls are mine. The tables are T2 (2 seats) and T8 (8 seats).

| Action | Result |
|---|---|
| join A, size 2 | T2 |
| join B, size 8 | T8 |
| join C, size 2 | waits |
| join D, size 8 | waits |
| join E, size 8 | waits |
| release T8 from B | D gets T8, although C arrived earlier |
| waiting | [C, E] |

**Example 2, mine, a table that stays empty:** The tables are again T2 and T8.

| Action | Result |
|---|---|
| join A, size 2 | T2 |
| join B, size 2 | waits, although T8 is free |
| join C, size 5 | T8 |
| release T8 from C | nobody gets T8 |
| release T2 from A | B gets T2 |

**Example 3, mine, two hosts report the same departure:** There is one table, T4 (4 seats).

| Action | Result |
|---|---|
| join A, size 4 | T4 |
| join B, size 3 | waits |
| release T4 from A | B gets T4 |
| release T4 from A again | refused with `ValueError`, and B stays seated |

## Constraints

The source gives no limits. This entry uses the following ones.

- There are up to a few thousand tables, and there may be none.
- Up to $10^5$ parties may wait at the same time.
- Table ids and party ids are non-empty strings.
- Seats and party sizes are positive integers.
- `join`, `release_table` and `leave` should not look at every waiting party.
- Calls may come from several threads.

## Variants

The source shows no variants. This one is mine, and it follows from a question that the candidate should ask.

1. **A larger table may seat a smaller party:** A free table still goes first to the earliest party of its own table size. If no such party waits, it goes to the earliest waiting party that has enough seats there. A new party takes a free table with the fewest seats that hold it. Implement `FlexibleWaitlist` with the same calls.

## Follow-ups

The source shows no follow-ups. The tags point to the first two, and the others are natural next questions that I added.

1. Two host stations act at the same moment. What can go wrong, and how do you stop it?
2. The restaurant runs several servers with one database. What changes?
3. A party is called but does not come to the table. How do you handle the no-show?
4. How would you push two tables together for a large party?
5. How would you tell a party how long it will wait?
6. How would you support VIP parties or another seating rule?

## Assumptions

- **Inventory:** It is fixed when the object is created. Several tables may have the same number of seats.
- **Table size depends on the inventory:** If the only table has 8 seats, a party of 2 has table size 8 and waits in the same order as a party of 8. The source's example needs a smaller table in the inventory.
- **Exact fit:** A party whose size equals the number of seats fits.
- **Idle tables:** In the base problem, a large table stays empty while only smaller parties wait.
- **Ties between tables:** Among free tables with the same number of seats, the earliest in `tables` wins.
- **Ties between parties:** There are none, because the order of the `join` calls is the arrival order. With threads, it is the order in which the calls take effect.
- **Too large:** A party that no table can hold raises `PartyTooLarge`, which is a kind of `ValueError`. It does not enter the line.
- **Repeated party id:** An id that is waiting or seated raises `ValueError`. The id may join again after the party has left, and it then goes to the back.
- **Leaving the line:** `leave` returns `False` for a seated or unknown party and changes nothing. A seated party leaves through `release_table`.
- **Wrong release:** An unknown table, a free table or a table held by another party raises `ValueError` and changes nothing.
- **Queries:** `table_of` returns `None` for an unknown party. `party_at` raises `ValueError` for an unknown table.
- **Bad arguments:** Empty or non-string ids, sizes below 1, booleans and non-integers raise `ValueError`.
- **Seating is immediate:** A party that gets a table sits down at once. Follow-up 3 discusses a hold.
