# a005: Amazon Locker package assignment and pickup

- **Kind:** coding, also asked as a low-level design round
- **Topic:** trees, tries and linked lists
- **Difficulty:** medium
- **Roles:** SWE in the listing summary, Software Engineer (SDE II) in the interview report
- **Level:** the listing gives no level, and the report is for SDE II
- **Round:** onsite round 4 in the report, and no round in the listing
- **Reported month:** Aug 2026 and Oct 2026
- **Mentions:** 5 related discussions, with a Medium frequency badge
- **Source:** a reported Amazon interview (Aug 2026, Oct 2026)

**What the source holds:** Only a short listing summary was available for the coding version, and its last sentence was incomplete. The interview report gave only the name of the classic problem. The page then added a standard design scope, and this file marks that scope as added.

## Problem

Build an in-memory system that runs one parcel locker site.

**Core version, from the listing summary:**

- Packages and compartments are Small, Medium or Large.
- When a package arrives, put it in the smallest compartment that fits it.
- Create a 6-digit pickup code for each stored package.
- Let the recipient collect the package with that code.
- Handle codes that expire.

**Added design scope, from the page around the interview report:**

- A compartment holds at most one package. A small package may use a larger compartment.
- A courier first reserves a compartment and then completes the delivery.
- A completed delivery creates a pickup code that expires, and the recipient gets a notification.
- The compartment becomes free only after someone confirms that the package was removed.
- A reservation that is not completed in time must be released.
- An overdue package stays in its compartment. The compartment must not be given away, and the package moves to an overdue process.
- Describe the classes, their duties, their interfaces and the state changes. In the design round, diagrams or pseudocode were enough.

**What to write here:** Implement `LockerSystem` for the core version with these calls. Every call that can change the site takes the time `now` in integer seconds.

| Call | Result |
|---|---|
| `deposit(package, now)` | a ticket with the compartment, the code and the expiry time |
| `pick_up(code, now)` | the id of the package that was handed over |
| `mark_overdue(now)` | ids of packages that are newly overdue |
| `remove_overdue(package_id, now)` | the compartment that staff emptied |
| `state_of(compartment_id)` | FREE, OCCUPIED or OVERDUE |
| `free_counts()` | free compartments of each size |

`LockerWorkflow` covers the added design scope. It splits delivery into `reserve`, `begin_deposit` and `confirm_deposit`, and it splits pickup into `begin_pickup` and `confirm_pickup`. It also has `abort_operation`, `expire_reservations`, `mark_overdue` and `confirm_overdue_removal`.

## Examples

The source shows no examples. All three examples below are mine. The site has compartments S1 (Small), M1 (Medium) and L1 (Large), and a code lasts 100 seconds.

**Example 1, placement:**

| Time | Action | Result |
|---|---|---|
| 0 | deposit A (Small) | S1, code expires at 100 |
| 1 | deposit B (Small) | M1, because S1 is taken |
| 2 | deposit C (Medium) | L1 |
| 3 | deposit D (Small) | refused, because no compartment is free |

**Example 2, pickup and expiry:** Start again with A at time 0 and B at time 1.

| Time | Action | Result |
|---|---|---|
| 50 | pick up with the code of B | B, and M1 is free |
| 100 | pick up with the code of A | refused, because the code has expired |
| 100 | mark overdue | [A], and S1 is OVERDUE |
| 101 | deposit D (Small) | M1, because A is still inside S1 |
| 110 | staff remove A | S1 is free |

**Example 3, a lost door reply:** This site has only S1. A reservation lasts 10 seconds.

| Time | Action | Result |
|---|---|---|
| 0 | reserve for A, request r1 | S1, held until 10 |
| 5 | begin deposit, request d1, and the door reply is lost | operation with status UNKNOWN |
| 6 | begin deposit, request d1 again | the same operation, and no second door command |
| 20 | expire reservations | nothing is released, because a package may be inside |
| 21 | confirm the deposit | ticket that expires at 121 |

## Constraints

The source gives no limits. This entry uses the following ones.

- A site has up to a few thousand compartments, and it may have none.
- Compartment ids and package ids are non-empty strings, and compartment ids are unique.
- Times are non-negative integers that never go backwards. The pickup window is a positive integer.
- A code has exactly six ASCII digits, and leading zeros count.
- `deposit` and `pick_up` should not scan every compartment.

## Variants

The first variant is known only from a title, so its rules here are mine.

1. **Re-queuing:** A package that does not fit now waits in line. When a compartment becomes free, a waiting package gets it. Implement `WaitlistLockerSystem`.
2. **Reserve, deliver and collect in steps:** This is the added design scope above. Implement `LockerWorkflow`.

## Follow-ups

**From the listing summary:**

1. Allow several small packages in one large compartment. Implement `SharedLockerSystem`.
2. Support VIP reservations. Implement `VipLockerSystem`.

**From the added design scope:**

3. How do you choose a compartment?
4. How do you stop two requests from getting the same compartment?
5. How do you handle a repeated delivery request, a repeated pickup request and an expired code?
6. How do you keep the database state, the door hardware and the notifications apart?
7. What happens when a door fails to open?
8. What happens when a door opens but the confirmation fails?

## Assumptions

**Core rules:**

- **Expiry instant:** A code works while `now < expires_at`. At `now == expires_at` it is expired.
- **Expired packages:** The source asks for "expiry" in one place and keeps the overdue package inside in the other. This entry follows the second rule, so only a staff removal frees the compartment.
- **Overdue without a report:** Staff may remove a package as soon as it has expired, even if `mark_overdue` did not run. The state shows OVERDUE only after `mark_overdue` reported it.
- **No room:** `deposit` raises `NoCompartmentAvailable` and changes nothing.
- **Ties:** Among free compartments of the same size, the earliest in the constructor list wins.
- **Codes:** No two packages at the site share a code at the same time, and overdue packages count. A code may be used again after its package has left.
- **Bad codes:** A malformed, unknown or used code gives `InvalidCode`. An expired code gives `CodeExpired`.
- **Bad arguments:** Empty ids, plain integers as sizes, duplicate compartments, windows of zero and times that go backwards raise `ValueError`.
- **Repeated package id:** An id that is still at the site raises `DuplicatePackage`. The id may return after the package has left.

**Variant rules:**

- **Sharing:** Only Small packages of the same recipient share a Large compartment, up to a set limit. This keeps strangers away from each other's packages. A Small package joins such a compartment before it takes a new one. Nothing joins a compartment that holds an expired package, because that door now waits for staff. Each package has its own code.
- **VIP:** The site holds back a set number of free compartments of each size. A regular package may take a size only if more than that number are free. A VIP package may take any free compartment that fits.
- **Re-queuing:** A freed compartment goes to the longest-waiting package that fits it. The pickup window starts at that moment. A large waiting package does not block a later small one that fits.

**Workflow rules:**

- **Reservation expiry:** A deposit may begin while `now < expires_at`. An unsettled deposit keeps the compartment held past that time.
- **Late confirmation:** A pickup that began in time may be confirmed after the code expired.
- **Doors:** The hardware reports OPENED, FAILED or UNKNOWN. FAILED means that the door certainly stayed closed. An exception or an unreadable reply counts as UNKNOWN.
- **Request ids:** The same id with the same arguments returns the first operation in its current status. The same id with other arguments raises `ValueError`. A new attempt after FAILED needs a new id.
