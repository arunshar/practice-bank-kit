# a088: Ticket reservation with expiring holds

**Kind:** coding | **Topic:** heaps, top-k, intervals and sweep line | **Roles:** SWE | **Level:** SDE I | **Round:** round 4 of a loop in Canada, onsite coding in a low-level design style, after two Leadership Principle questions | **Reported:** Nov 2026 | **Mentions:** 1 | **Difficulty:** medium

**Source:** a reported Amazon interview (Nov 2026). It is a single report, last asked on 6 Nov 2026. A full page was available. It names the three operations, the 10-minute expiry and four follow-ups. It gives no signatures, return values, examples or limits, so those below are mine. Its approach section was not available, so nothing here comes from it.

## Problem

You are building the part of a ticket site that decides who gets which ticket. A user first holds a ticket, which reserves it for a short time while the user pays. The user then buys it. A hold that is not turned into a purchase ends by itself after 10 minutes, and the ticket goes back on sale.

Write a class `TicketOffice(ticket_ids, *, hold_seconds=600, max_held=None, clock=time.monotonic)` with these methods:

- `hold(user_id, ticket_id)` tries to reserve one ticket for one user and returns an `Outcome`.
- `buy(user_id, ticket_id)` tries to turn that user's current hold into a purchase and returns an `Outcome`.
- `available()` returns the set of ticket ids that a user could hold right now, ignoring any limit per user.
- `available_count()` returns the size of that set.

`Outcome` is an enum with five members:

- `OK` means that the request succeeded.
- `HELD_BY_OTHER` means that a different user has a current hold on the ticket.
- `SOLD` means that the ticket has been bought.
- `NOT_HELD` means that a buyer has no current hold on a ticket that is on sale.
- `LIMIT_REACHED` means that one more hold would put the user over `max_held`.

`clock` is a function with no arguments that returns the current time in seconds. A test can pass its own function and move time by hand.

## Examples

The source gave no examples, so all of these are mine. Times are in seconds.

```text
tickets A1, A2, no limit per user

time    call                 result
0       hold("ann","A1")     OK
0       available()          {"A2"}
100     hold("bob","A1")     HELD_BY_OTHER
100     buy("bob","A1")      HELD_BY_OTHER
100     buy("bob","A2")      NOT_HELD
599     buy("ann","A1")      OK
599     hold("bob","A1")     SOLD
5000    available()          {"A2"}
```

```text
ticket A1, the hold runs out

0       hold("ann","A1")     OK
599     available()          set()
600     available()          {"A1"}
600     buy("ann","A1")      NOT_HELD
600     hold("bob","A1")     OK
```

```text
tickets T1 to T6, max_held = 4

0       ann holds T1, T2, T3, T4     OK each time
0       hold("ann","T5")             LIMIT_REACHED
0       hold("bob","T5")             OK
1       buy("ann","T1")              OK
1       hold("ann","T6")             OK
```

## Constraints

The source gave no limits. These are my working sizes:

- There are 0 to 200000 tickets, and their ids are distinct nonempty strings.
- There are up to 200000 calls in total.
- User ids are nonempty strings.
- `available_count()` is polled often, so it should not read through every ticket on each call.
- Several threads may call the same object at once.

## Variants

The source listed no variants. These two are mine, and each one settles a point that the source leaves open.

1. **Different hold lengths:** `FlexibleHoldTicketOffice` has the same methods, but `hold(user_id, ticket_id, hold_seconds=None)` accepts a length for that one hold. `None` means the default length of the office.
2. **Counted tickets:** General admission tickets have no numbers. `CountedTicketOffice(total, *, hold_seconds=600, max_held=None, clock=time.monotonic)` has three methods.
   - `hold(user_id, quantity)` reserves that many tickets and returns a new integer hold id. It returns `None` when there are not enough tickets or when the user would go over `max_held`.
   - `buy(user_id, hold_id)` buys the whole hold and returns `True`. It returns `False` when the id is not a current hold of that user.
   - `available()` returns the number of tickets on sale.

## Follow-ups

The source names these four:

1. Let each user hold at most 4 tickets in total.
2. Handle a request for a ticket that another user already holds.
3. Keep the interface cleanly encapsulated, and explain what it shows to callers and what it hides.
4. Describe other ways to manage expiry. The source's preparation notes suggest two contrasting designs with their trade-offs.

The preparation notes also ask you to test two cases: a purchase after the hold has ended, and a hold on a ticket that someone else holds.

These three are mine:

5. A user is paying when the hold runs out. What should happen?
6. How do you keep two users from getting the same ticket, first with threads and then with many servers?
7. How would you test the 10-minute rule without waiting 10 minutes?

## Assumptions

- **Numbered tickets:** Each ticket in the base problem has its own id. The counted form is variant 2.
- **Expiry boundary:** A hold placed at time $t$ is current while the time is less than $t + 600$. At exactly $t + 600$ it has ended, so a purchase fails and another user may hold the ticket.
- **Valid hold length:** `hold_seconds` must be a positive finite `int` or `float`. Zero, negative, infinite and NaN values raise `ValueError`, and so do booleans, text and other number types.
- **Buying needs a hold:** `buy` never succeeds on a ticket that the user does not currently hold.
- **Repeated hold:** A second `hold` by the current holder returns `OK` and leaves the original end time unchanged. It does not use more of the limit.
- **Repeated purchase:** `buy` by the user who already bought the ticket returns `OK` and changes nothing. A `hold` on any sold ticket returns `SOLD`, even for its owner.
- **What the limit counts:** The source says "in total" and does not say whether purchases count. I assume that `max_held` counts all current holds of one user together, however far apart they were placed. Bought tickets and ended holds do not count. It must be an integer of at least 1, or `None` for no limit.
- **The limit is optional:** The limit of 4 is a follow-up, so `max_held` defaults to `None`. Pass `max_held=4` for that follow-up.
- **Which reason wins:** When a hold fails for two reasons, the state of the ticket (`SOLD` or `HELD_BY_OTHER`) is reported before `LIMIT_REACHED`.
- **Bad input:** An unknown ticket id, an empty id, a duplicate ticket id or a non-string id raises `ValueError`.
- **Time going backward:** If the clock returns an earlier value than before, the office uses the latest value it has seen. An ended hold never becomes current again.
- **Returned set:** Changing the set from `available()` does not change the office.
- **Counted holds:** A counted hold is all or nothing. A second purchase with the same hold id returns `False`, because that hold has finished. A hold id that is not an integer also returns `False`. `quantity` must be an integer of at least 1, and `total` must be an integer of at least 0.
- **Storage:** Everything lives in the memory of one process. Follow-up 6 covers several servers.
