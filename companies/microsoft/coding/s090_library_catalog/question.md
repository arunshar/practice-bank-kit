# s090: Library catalog class design

- **Kind:** coding, asked as an object-oriented design exercise
- **Topic:** arrays, hashing and prefix sums
- **Difficulty:** medium
- **Roles:** Software Engineer
- **Level:** The report gives no level for this system. The source says that Senior and Principal loops can also include a round of this type.
- **Round:** onsite coding or phone screen, 45 minutes
- **Reported month:** Nov 2026
- **Mentions:** 1. The source counts 6 related discussions for the whole object-oriented design family, and it does not split them by system.
- **Source:** a reported Microsoft interview (Nov 2026)

**What the source holds:** The source gives this system one line, which names a library catalog with checkout, hold and overdue behavior. It shows no interface, no example and no limits. The interface, the rules, the numbers and all the examples below are mine.

## Problem

Design the classes for a small library, and write enough code to run its main operations. The library must support three behaviors:

- **Checkout:** A member borrows a physical copy of a title and later returns it.
- **Hold:** A member asks for a title and receives a copy when their turn comes.
- **Overdue:** The library knows which loans are late, and lateness has a consequence.

Working code is expected. A diagram alone is not enough. The interviewer looks at these points:

- where you draw the lines between classes, interfaces and abstract classes
- when you use inheritance and when you use composition
- whether each class has one job and depends on interfaces, shown in the code without reciting principle names
- how you represent states and the legal moves between them
- how well the design takes a new requirement in the middle of the round

This file uses the following concrete version. A day is an integer, and money is an integer number of cents.

| Call | Result |
|---|---|
| `LibraryCatalog(policies, pickup_days, max_loans)` | Creates an empty library. `policies` maps an item kind to a `LoanPolicy`. |
| `add_title(title)`, `add_member(member_id)` | Register a `Title(title_id, name, author, kind)` or a member. |
| `add_copy(copy_id, title_id, today)` | Adds a physical copy of a title. |
| `checkout(member_id, title_id, today)` | Returns a `Loan(copy_id, title_id, member_id, start_day, due_day, renewals)`. |
| `return_copy(copy_id, today)` | Returns a `ReturnReceipt(fine_cents, held_for)`. |
| `place_hold(member_id, title_id, today)` | Returns 0 if a copy is reserved at once, or else the place in line from 1. |
| `cancel_hold(member_id, title_id, today)` | Removes the hold. |
| `overdue_loans(today)` | Returns late loans, sorted by due day and then copy id. |
| `drain_notices()` | Returns the `ReadyNotice(member_id, title_id, copy_id, last_pickup_day)` objects created since the last call. |
| `balance_cents(member_id)`, `pay_fine(member_id, cents)` | Read or reduce the unpaid fines. |
| `copy_state`, `available_count`, `hold_position`, `search` | Read the current state, or find titles by name or author. |

A copy is available, on loan, or reserved for one member. `Copy.transition(new_state)` performs a legal move and refuses an illegal one.

## Examples

All examples are mine, because the source shows none. Each one uses the default rules: a loan of 14 days, a fine of 25 cents per late day with a cap of 1000 cents, and 3 pickup days. The title `dune` has one copy, number 10.

**Example 1, a late return and a missed pickup:**

| Day | Call | Result |
|---|---|---|
| 0 | ana checks out dune | copy 10, due day 14 |
| 1 | ben places a hold | 1 |
| 2 | cy places a hold | 2 |
| 16 | copy 10 is returned | fine 50, held for ben |
| 17 | cy checks out dune | refused, because the copy waits for ben |
| 20 | cy checks out dune | copy 10, due day 34 |

Ben could pick up the copy through day 19. The two notices are (ben, dune, 10, 19) and (cy, dune, 10, 23).

**Example 2, nobody calls the library for a while:** Ana checks out dune on day 0, and ben and cy place holds on day 1. Ana returns the copy on day 14. The next call is `overdue_loans(22)`.

- The result is an empty list, and dune now has 1 available copy.
- Ben's last pickup day was 17. Cy's window then started on day 18, and it ended after day 21.

**Example 3, overdue:** The library also has the title `emma` with copy 20. Ana checks out dune on day 0.

| Day | Call | Result |
|---|---|---|
| 14 | overdue loans | none |
| 15 | overdue loans | the loan of copy 10 |
| 15 | ana checks out emma | refused, because she has an overdue loan |
| 15 | copy 10 is returned | fine 25 |
| 15 | ana checks out emma | copy 20, due day 29 |

## Constraints

The source gives no limits. This file uses these.

- There are up to 100,000 titles, copies and members in total.
- There are up to 200,000 calls, and their days never decrease.
- Calls arrive one at a time from one thread.

## Variants

The source shows no variant of the library itself. It reports one spoken variant of the whole round, at Azure IC4. That interviewer asks for short definitions of an abstract class and an interface, polymorphism, memory layout and virtual table cost, and idempotency.

I added two code variants, because the source says that the interviewer adds a requirement during the round.

1. **Item kinds:** DVDs have a shorter loan and a larger fine. Reference books never leave the library.
2. **Renewal:** `renew(copy_id, today)` restarts the loan period from today. It is refused when the loan is overdue, when another member is waiting, or when the renewal limit is reached.

## Follow-ups

The source reports the first two in general form. The others are mine.

1. The interviewer adds a new requirement during the round. How much of your code changes?
2. The prompt turns into a system design question. How do these classes become services?
3. Two members try to check out the last copy at the same moment. What stops a double loan?
4. A client retries a checkout after a timeout. How do you avoid a second effect?
5. How do you tell a member that a copy is ready if the message service is down?
6. Would you use state objects or an enum for the copy states?

## Assumptions

- **Hold target:** A hold is on a title, and any copy can satisfy it. Holds are served in the order they were placed.
- **Hold on an available copy:** The copy is reserved at once, and the call returns 0.
- **No skipping the line:** A copy that comes back goes to the first waiting member before anyone else can borrow it. A new copy does the same.
- **Choice of copy:** A member's reserved copy is used first. Otherwise the available copy with the lowest id is used.
- **Pickup window:** A copy reserved on day $d$ can be picked up through day $d + 3$, inclusive. On day $d + 4$ the hold is gone and the next member's window starts. With 0 pickup days, only the same day works.
- **Several windows ending on one day:** They are processed in order of copy id, before the call that arrives on that day.
- **Due day:** A return on the due day is on time. A loan is overdue from the next day.
- **Consequence of lateness:** A late return adds a fine to the member's balance. A member with an overdue loan cannot check out anything, but can still place holds. An unpaid balance alone blocks nothing.
- **Limits per member:** A member has at most 5 loans, at most one copy of a title, and at most one hold on a title. A member who has a title on loan cannot place a hold on it.
- **Refused pickup:** The reservation stays until its window ends.
- **Holds without copies:** A member may place a hold on a title that has no copy yet.
- **Renewal:** The new due day counts from today. A renewal on the due day is allowed, and the default limit is 2.
- **Errors:** Bad input raises `ValueError` and changes nothing. This covers unknown ids, copy ids below 1, booleans used as numbers and a day that goes backwards. A refused request raises `RuleViolation`. The current day still moves forward and passed deadlines still take effect, but nothing else changes.
- **Reads:** Calls without a day report the state as of the latest day that the library has seen.
- **Search:** It ignores letter case and matches any part of the name or the author. A blank search is an error.
