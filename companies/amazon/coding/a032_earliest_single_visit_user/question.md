# a032: Earliest user who visited exactly once

**Kind:** coding | **Topic:** arrays, hashing and prefix sums | **Roles:** SWE | **Level:** not stated | **Round:** a 30-minute coding problem, and the stage is not stated | **Reported:** month not stated | **Mentions:** 2 | **Difficulty:** medium | **Frequency:** low

**Source:** a reported Amazon interview (month not stated). Only a two-sentence summary was available. The task and the first follow-up come from that summary. The interface, the examples, the edge-case rules and the extra practice items are mine.

## Problem

A website sends you its user logins one at a time, in the order they happen. Write a class `VisitLog` that takes in these logins. At any moment it must be able to name the user who logged in earliest among the users who have logged in exactly once so far.

- `record_login(user)` stores one login by `user`.
- `earliest_single_visit_user()` returns the user described above. It returns `None` when no user has exactly one login.

Logins and queries can be mixed in any order. A query does not change the log, so asking twice in a row gives the same answer.

## Examples

The source shows no examples. Both examples below are mine.

**Example 1:** This run mixes logins and queries.

| Call | Returns | Users with exactly one login, earliest first |
|---|---|---|
| `earliest_single_visit_user()` | `None` | none |
| `record_login("ana")` | nothing | `ana` |
| `record_login("bo")` | nothing | `ana, bo` |
| `record_login("cy")` | nothing | `ana, bo, cy` |
| `earliest_single_visit_user()` | `"ana"` | `ana, bo, cy` |
| `record_login("ana")` | nothing | `bo, cy` |
| `earliest_single_visit_user()` | `"bo"` | `bo, cy` |
| `record_login("cy")` | nothing | `bo` |
| `record_login("bo")` | nothing | none |
| `earliest_single_visit_user()` | `None` | none |

**Example 2:** A third login does not bring a user back. After the logins `ana, ana, ana, bo`, the answer is `"bo"`.

## Constraints

The source gives no limits. I use these.

- There can be up to about $10^6$ logins and $10^6$ queries, so a query must not reread the whole log.
- A user ID is a non-empty string.

## Variants

The source lists no variants. This one is mine.

- **Late events:** Each login carries an integer timestamp, and logins can arrive out of time order. Write `TimestampedVisitLog` with `record_login(user, timestamp)` and the same queries. "Earliest" now means the smallest timestamp.

## Follow-ups

1. **From the source:** Return the first $X$ users with exactly one login, earliest first. The method here is `earliest_single_visit_users(count)`.
2. **Mine:** Suppose that you may not use any special-purpose library container. How would you build this from basic parts?
3. **Mine:** What changes if only the logins of the last $W$ seconds count?
4. **Mine:** What changes if the logins are spread over many machines?
5. **Mine:** What happens when several threads call the class?

## Assumptions

- **No answer:** The single query returns `None`, and the list query returns an empty list.
- **Meaning of exactly once:** The count covers every login since the object was created. A user with two or more logins never qualifies again.
- **Meaning of earliest:** In `VisitLog`, the order of the `record_login` calls is the time order.
- **Equal timestamps:** In `TimestampedVisitLog`, the login that was recorded first wins the tie. Two logins by one user at the same timestamp still count as two logins.
- **Timestamps:** Any integer is valid, including zero and negative values. Anything else, including a `bool`, raises `ValueError`.
- **User IDs:** IDs are compared exactly, so `"Ana"` and `"ana"` are two users. An empty string or a value that is not a string raises `ValueError`.
- **Count for the list query:** A count of 0 gives an empty list. A count above the number of qualifying users gives all of them. A negative count, a `bool` or a value that is not an integer raises `ValueError`.
- **Failed calls:** A call that raises `ValueError` leaves the log unchanged.
- **Threads:** One thread calls the class. Follow-up 5 covers the other case.
