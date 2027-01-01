# p148: Daily quota per tenant with reserve, commit and query

**Kind:** coding | **Topic:** arrays, hashing and prefix sums | **Roles:** Software Engineer | **Level:** not stated | **Round:** coding phone screen | **Difficulty:** not stated | **Reported frequency:** not shown | **Reported:** Dec 2026 | **Mentions:** 1

**Source:** a reported Apple interview (Dec 2026). The page gives a full statement, one example, constraints and one follow-up. It warns that the real round came with starter code and tests that could not be recovered. The page therefore rebuilt the task as a program that reads text input.

## Problem

Many tenants share a service. Every tenant may use the same amount `Q` per day, and each day starts fresh. Usage is not known in advance, so a caller works in two steps. It first reserves an amount. Later it reports the amount that the work really used, and this step is called a commit. The unused part of the reservation becomes free again. A tenant without enough quota left must wait for another day.

Process a list of operations and print one line for each.

**Input:**

- Line 1 holds the integer `Q`, the daily quota of every tenant.
- Line 2 holds the integer `N`, the number of operations.
- Each of the next `N` lines holds one operation.

**Operations:**

| Operation | Meaning | Output |
|---|---|---|
| `RESERVE tenant day amount` | Hold `amount` for this tenant on this day. | `OK id` if the remaining quota is at least `amount`, otherwise `DENIED` |
| `COMMIT id actual` | Report the real usage of reservation `id`. | `OK remaining` or `ERROR` |
| `QUERY tenant day` | Show the remaining quota. | The remaining quota as a plain number |

**Rules:**

- The remaining quota of a tenant on a day is `Q`, minus the committed usage, minus the amounts that are reserved and not committed yet.
- Reservation ids start at 1 and grow by 1 with each successful reservation. A denied request uses no id.
- `COMMIT` prints `ERROR` and changes nothing in three cases: the id does not exist, the reservation is already committed, or `actual` is larger than the reserved amount.
- A successful `COMMIT` frees the reserved amount minus `actual`. It then prints the remaining quota of the tenant and day that the reservation belongs to.

For practice, write a class `QuotaEnforcer(quota)` with these methods:

- `reserve(tenant, day, amount)` returns the new id, or `None` when the request is denied.
- `commit(reservation_id, actual)` returns the remaining quota, or `None` for an error.
- `remaining(tenant, day)` returns the remaining quota.

Then write `run_commands(text) -> str`, which takes the whole input and returns all output lines joined by newlines.

## Examples

**Example 1:** This one comes from the source, where the input has no comments.

| Input | Output | Why (my note) |
|---|---|---|
| `100` | | The quota is 100. |
| `5` | | Five operations follow. |
| `RESERVE a 1 60` | `OK 1` | 40 remain. |
| `RESERVE a 1 50` | `DENIED` | 50 is more than 40. |
| `COMMIT 1 30` | `OK 70` | The unused 30 comes back. |
| `RESERVE a 1 70` | `OK 2` | The denied request used no id. |
| `QUERY a 1` | `0` | 30 are used and 70 are held. |

**Example 2 (mine):** The quota is 10. The operations `RESERVE a 1 10`, `RESERVE a 2 10`, `RESERVE b 1 4`, `COMMIT 1 11`, `COMMIT 1 0`, `COMMIT 1 0`, `COMMIT 0 0`, `QUERY a 1` and `QUERY a 2` print `OK 1`, `OK 2`, `OK 3`, `ERROR`, `OK 10`, `ERROR`, `ERROR`, `10` and `0`.

## Constraints

These limits come from the source.

- `1 <= N <= 100,000`.
- `0 <= Q, amount, actual <= 1,000,000,000`.
- The name of a tenant contains no space.
- A day is an integer.

## Variants

This variant is my own. The source shows none.

1. **Reservations that expire:** A caller may crash and never commit. Write `ExpiringQuotaEnforcer(quota, lifetime)`. Its methods are `reserve(tenant, day, amount, now)`, `commit(reservation_id, actual, now)` and `remaining(tenant, day, now)`. The time `now` never goes down. A reservation made at time `s` expires at `s + lifetime`. From that moment its whole amount is free again, and a commit for it is an error. Committed usage never expires.

## Follow-ups

The first one comes from the source. The others are mine.

1. Several threads call the enforcer at the same time. What must you take care of? For practice, write `SharedQuotaEnforcer(quota)` with the same three methods as the base class. It must be safe under concurrent calls.
2. The service runs on many servers that share one database. How do you keep the limit exact?
3. A caller sends `RESERVE`, loses the reply and sends it again. How do you avoid holding the amount twice?
4. The real usage turns out to be larger than the reservation. Is `ERROR` the right answer?
5. The service runs for years. How do you stop the memory from growing?
6. How would you give each tenant its own quota, and let operators change it during the day?

## Assumptions

- **Days:** Each day is a separate budget, and days may come in any order. A commit counts for the day of its reservation, no matter when it arrives.
- **Zero amounts:** A reservation of 0 fits even when nothing remains, and it uses an id.
- **Wrong ids:** An id below 1 does not exist, so a commit for it is an error.
- **Failed commit:** After an `ERROR` for a too large `actual`, the reservation is still open. The caller may commit it again with a valid amount.
- **Negative numbers:** The source rules them out. In the classes, a negative quota, amount or actual usage raises `ValueError`. The code does not check the upper limits.
- **Malformed text:** `run_commands` ignores blank lines, and `N = 0` gives an empty output. It raises `ValueError` for an unknown operation, a wrong number of fields, a field that should be an integer and is not, or a number of operations that differs from `N`. Python's `int` decides what counts as an integer.
- **Expiring version:** `lifetime` must be at least 1, and a time `now` below an earlier one raises `ValueError`. A call that raises an error changes nothing.
