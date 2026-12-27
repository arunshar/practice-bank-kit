# a088: Ticket reservation with expiring holds, solution

The source names the operations and the follow-ups but gives no signatures or examples. This solution therefore follows the choices listed under Assumptions in question.md.

**Clarifying questions:** Ask these before you write the class, because the prompt names only three operations.

- Are the tickets numbered seats, or is there only a count? I assume numbered seats first.
- Is a hold still valid at exactly 10 minutes? I assume it has just ended.
- Can a user buy without a hold? I assume not.
- Does a second `hold` by the same user restart the 10 minutes? I assume not, because a user could then keep a ticket forever without paying.
- Should a refused caller learn the reason? I assume yes, so the methods return an `Outcome`.
- Does `available()` return the ids or a count, and how often is it called?
- Is this one process, and can several threads call it at once?

**Brute force:** Store the holder and the start time on each ticket, and scan when a question needs many tickets. With $n$ tickets, `hold` and `buy` read one ticket and take $O(1)$. `available()`, `available_count()` and the check of the limit per user read every ticket and take $O(n)$. The space is $O(n)$. This version is correct and has no cleanup step, so it is a good first answer for a small venue.

**Optimal approach:** Keep each ticket in exactly one of three containers.

- `_free` is a set of ticket ids on sale.
- `_holds` maps a held ticket to its user and end time, in the order in which the holds were placed.
- `_sold` maps a sold ticket to its buyer.

The key insight is that all holds last equally long and time never goes backward. The hold placed first therefore ends first, so placement order is already expiry order. No sorting is needed.

1. Every public method starts by reading the clock and removing ended holds from the front of `_holds`. It stops at the first hold that is still current. Each removed ticket goes back into `_free`.
2. After that step the three containers describe the present moment, so the rest of the method contains no expiry logic.
3. `hold` checks sold, then held, then the limit. It then moves the ticket from `_free` to the back of `_holds`.
4. `buy` checks that the user has the hold, and then moves the ticket from `_holds` to `_sold`.

An `OrderedDict` fits `_holds` well. It gives $O(1)$ access to the front, and it also removes a bought ticket from the middle in $O(1)$. A counter per user makes the limit check $O(1)$.

**Why it is optimal:** Each `hold` places at most one entry, and each entry is removed once, by a purchase or by expiry. Over $m$ calls the cleanup therefore removes at most $m$ entries in total. Each call also inspects at most one entry that it keeps. Reading a call and giving its answer already takes $\Omega(1)$, so $O(1)$ expected amortized time matches that bound. `available()` must output all $k$ free ids, so $\Omega(k)$ is needed there, and the copy takes $O(k)$ beyond the cleanup.

**Complexity:** The table uses $n$ tickets, $h$ stored holds and $k$ free tickets.

| Operation | Time |
|---|---|
| `hold`, `buy`, `available_count` | $O(1)$ expected amortized, $O(h)$ in the worst single call |
| `available` | $O(k)$ plus the amortized cleanup |
| Constructor | $O(n)$ expected |

The space is $O(n)$, because each ticket is in one container and each stored user counter belongs to at least one stored hold.

**Variants:**

1. **Different hold lengths:** Placement order no longer matches expiry order, because a 30-second hold can end before an older 10-minute hold. `FlexibleHoldTicketOffice` keeps a min-heap of `(expires_at, ticket_id)`. The cleanup pops entries while the smallest end time has passed. A purchase leaves its entry in the heap, and the entry is ignored when it is popped later. Each ticket has at most one entry, so the heap has at most $n$ entries. Each push and pop costs $O(\log n)$, so `hold`, `buy` and `available_count` take $O(\log n)$ amortized time. If you add a cancel operation, a ticket can have several entries. The cleanup must then compare the stored end time, or a hold number, before it releases the ticket.
2. **Counted tickets:** `CountedTicketOffice` keeps one integer for the tickets on sale. Each hold gets a new id and stores its quantity. A user can have several holds with different end times, so `buy` needs the hold id. The costs are $O(1)$ expected amortized, including `available()`, which returns a number.

**Follow-ups:**

1. **At most 4 held tickets per user, in total:** Pass `max_held=4`. The office keeps a counter for each user, raises it on a new hold, and lowers it when a hold is bought or ends. The cleanup must run before the check, or ended holds would block the user. A bought ticket stops counting, so this rule does not limit total purchases. A purchase limit would need a second counter that never goes down.
2. **A ticket that another user holds:** Return `HELD_BY_OTHER` and change nothing. Do not raise an exception, because this is a normal event at a busy sale. The reply does not name the other user, which protects privacy. `SOLD` is a separate answer because a held ticket may come back and a sold ticket will not. To test it, check that the refusal leaves the first user's hold and end time unchanged. A useful extension is a waiting list per ticket, in which the first waiting user gets the ticket when the hold ends.
3. **What the interface shows and hides:** Callers see `hold`, `buy`, `available`, `available_count` and `Outcome`. They do not see end times, containers or the cleanup. Three details protect this boundary. `available()` returns a copy, so a caller cannot edit the stock. The clock is given once to the constructor, so a caller cannot send a false time with a request. All state changes go through a few private methods, so the expiry scheme can change without changes to callers. In a larger system I would name the interface with a `Protocol` or an abstract class, and give the in-memory and database versions the same methods.
4. **Other ways to manage expiry:** The choice depends on who needs to notice the end of a hold.

   | Scheme | Good for | Cost |
   |---|---|---|
   | Check the end time only when a ticket is read | Few tickets, or a database row per ticket | Counts and lists need a scan |
   | Clean up from the front of an ordered list on each call | One fixed hold length | One call can do a long cleanup |
   | Clean up from a heap on each call | Different hold lengths | $O(\log n)$ per hold |
   | One background thread that wakes at the next end time | Sending "your hold ended" messages | Needs a lock and a clean shutdown |
   | One timer per hold | Small systems | Many timers, and a timer can race with a purchase |
   | A key with a time to live in a store such as Redis | Many servers with short holds | The final sale still needs a durable record |

   A background job can run late. The `hold` and `buy` checks must therefore still compare the end time themselves, and the job should only do cleanup and messages.

   If the interviewer wants two contrasting designs, compare these:

   - **Release on demand:** Each call releases ended holds before it does its own work. It needs no extra thread, and a fake clock tests it fully. Nothing happens while no calls arrive, so it cannot send a message at the end time. One call after a quiet period can also pay for many releases.
   - **Release by a scheduler:** A background thread or job wakes at the next end time and releases the hold. It can notify users soon after the end time. It adds a thread, a shutdown step and a race with `buy`, so both sides must use the same lock.

   I would start with release on demand. I would add a scheduler only when something must happen at the end time without a request.
5. **The hold ends during payment:** Never charge first and check later. Add a state called `PAYING`. The checkout step moves a current hold into it and gives it a separate, longer deadline. A successful payment then finishes the purchase, and a failed payment or the deadline releases the ticket. The payment request carries an idempotency key, so a retry does not charge twice. If a payment still succeeds after the release, the system refunds it.
6. **Two users and one ticket:** In one process, a lock covers the whole check and change, as in the code. With many servers, the database makes the decision in one conditional statement. I have not run this PostgreSQL sketch:

   ```sql
   UPDATE tickets
   SET holder = :user_id,
       hold_ends_at = clock_timestamp() + interval '10 minutes'
   WHERE ticket_id = :ticket_id
     AND buyer IS NULL
     AND (holder IS NULL OR hold_ends_at <= clock_timestamp());
   ```

   One changed row means that this user got the hold. Zero changed rows means that the server should read the row and report the reason. A purchase uses the same shape, with `holder = :user_id AND buyer IS NULL AND hold_ends_at > clock_timestamp()` in the condition. The database clock is the only clock, so servers do not need to agree on the time. The limit per user needs more care. Two requests by one user for different tickets change different rows, and both could read a count of 3. Lock one row for that user before counting.
7. **Testing the 10 minutes:** Pass a fake clock to the constructor and set its time. Test 599 and 600 seconds, and make each public method the first call after the end time. Then run random operations against a simple version that stores the start times and scans.

**Pitfalls:**

- Every method must clean up first. If only `available()` does it, then `buy` accepts a hold that has ended.
- The comparison is `now < expires_at` for a current hold. Using `<=` gives the user one extra moment and fails the test at 600 seconds.
- Every member of a plain Python `Enum` is truthy. `if office.hold(...)` is true even for `SOLD`, so compare with `is Outcome.OK`.
- The counter per user must go down in both places, on purchase and on expiry. One private method does this for both.
- A plain `dict` also keeps insertion order. After many removals at its front, `next(iter(d))` has to walk past the empty slots, so `OrderedDict` is the safer choice for a queue.
- An error in the middle of a change can lose a ticket. If the code removes the ticket from `_free` and then fails to compute the end time, the ticket is in no container. The code validates the length and builds the hold record before it changes anything.
- `time.time()` can jump when the system clock is corrected. `time.monotonic()` does not go backward. It has no meaning after a restart or on another machine, so a database version needs the database clock.
- A repeated `hold` must not move the end time in this version. Moving it would also break the order of `_holds`, unless the entry moves to the back.

**How to say it in the interview:** Nothing runs in most live rounds, so finish with a dry run.

1. "I will confirm four rules first: numbered tickets, a hold that ends at exactly 10 minutes, no purchase without a hold, and no extension on a repeated hold."
2. "A ticket is free, held or sold, and it is in one state at a time. I will write the three methods and an outcome enum before the bodies."
3. "The simple version stores an end time on each ticket and scans to list the free ones. That is $O(n)$ for each listing."
4. "All holds last equally long, so the oldest hold ends first. I keep holds in placement order and remove ended ones from the front at the start of each call. Each hold is removed once, so the cost is constant on average over the calls."
5. "The limit of 4 is one counter per user, and it goes down on purchase and on expiry. The clock is passed in, so I can test 599 and 600 seconds."
6. "I will trace one ticket: Ann holds at 0, Bob is refused at 100, and at 600 Ann's purchase fails and Bob's hold succeeds. After that I can discuss heaps, background jobs and the database version."
