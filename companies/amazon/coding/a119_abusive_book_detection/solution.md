# a119: solution

Here $n$ is the number of events, $p$ is the number of distinct (user, book) pairs, and $b$ is the number of books. The source gives the rule and three short examples. The function names are the bank's own.

**Clarifying questions:**

- Is the 20% taken over events or over users? The source says both in different places, so this question comes first.
- Does a position of exactly 10% count as reached? What about exactly 95% and a share of exactly 20%?
- Do events arrive in time order? Can they be late or repeated?
- Does a repeated event count again in the total?
- Do you want one answer after all events, or an answer at any moment?
- Can the thresholds change, and do the durations of a book ever change?
- Does one small record per user and book fit in memory?

**Brute force:** For each event, scan all earlier events for the same user and book, and check whether one of them reached the 10% mark. Then count per book. This takes $O(n^2)$ time and keeps the whole event list.

**Optimal approach:** The key insight is that the rule asks only one yes or no question about the past: has this user already reached the 10% mark of this book? So we keep one set of users per book who have, and two counters per book.

1. Look at the event. It is abusive when `100 * position >= 95 * duration` and the user is not in the book's set.
2. Add 1 to the book's total, and add 1 to its abusive count when the event is abusive.
3. If `100 * position >= 10 * duration`, add the user to the set.
4. A book is abusive when `100 * abusive > 20 * total`.

The order of steps 1 and 3 matters. A first event in the last 5% must be judged before it adds the user to the set. The source suggests storing the largest position per user and book. That gives the same answers, and it helps if you want to log how far each user got.

Take the third example of the source. The events of u1 are at 0, 60 and 61, so none is abusive, and the event at 60 puts u1 in the set. The first events of u2 and u3 are at 115, so both are abusive. The book has 2 abusive events out of 5.

With the default thresholds, each pair can cause at most one abusive event. That event is itself past 10%, so every later event of the pair finds the user in the set.

All comparisons multiply whole numbers. Floating-point shares can round the wrong way exactly at a limit.

**Why it is optimal:** A correct algorithm needs $\Omega(n)$ time in the worst case. Take $n = 5k$ users with one event each, where $k$ events are in the last 5% and $4k$ are at position 0. The book is at exactly 20% and is not flagged. Suppose an algorithm answers without reading one of the events at position 0. Change that event to a position in the last 5%. The book must now be flagged, but the algorithm saw nothing different. So it must read all $4k$ such events. One pass with hash sets meets the bound in expected time.

**Complexity:**

| Version | Time | Extra space |
|---|---|---|
| Brute force | $O(n^2)$ | $O(n)$ |
| `abusive_books`, `EventMonitor.add` for all events | $O(n)$ expected, plus $O(b \log b)$ to sort the output | $O(p)$, and $O(n)$ with `dedupe` |
| `abusive_books_by_users` | $O(n + b \log b)$ expected | $O(p)$ |
| `abusive_books_in_order` | $O(n + b \log b)$ expected | $O(p)$ |
| `abusive_books_by_coverage` | $O(n \log n)$ | $O(n)$ |
| `AbuseMonitor.add` | $O(1)$ expected | $O(p)$ in total |

`EventMonitor.counts` and `is_abusive` take $O(1)$. `EventMonitor.abusive_books` looks at every book, so it takes $O(b + f \log f)$ for $f$ flagged books.

**Variants:**

1. **Share of users:** Keep two facts per user and book, which are "reached the end" and "visited the middle". The skippers are the users with the first fact and without the second. Order and repeats then have no effect.
2. **Users, with order:** The first event past 10% or in the last 5% decides the user's label for good. `abusive_books_in_order` keeps one label per user and book, which is undecided, skipper or not a skipper.
3. **Amount of audio heard:** Two facts are no longer enough, because we need the total length of the parts heard. Keep the distinct positions of each user and book. At the end, sort them and add only the part of each interval `[p, p + sample_sec)` that is not covered yet.
4. **Changed thresholds:** The rule lives in one place, `EventMonitor.add` and its limit test, so the change is three numbers. The source expects the change in the middle of the round, so name the constants from the start. The limits are computed from each event's duration. Do not cache them per book unless durations never change.

**Follow-ups:**

1. **Repeated events:** Without any handling, a repeat grows the total and can hide abuse. One skipper and 20 copies of an honest event give a low share. With `dedupe`, the monitor keeps a set of (user, position) per book and ignores a repeat completely. Real players send fractions of a second, so I would round the position down to a whole second or a small bucket before the lookup. A message id from the player is better, because it separates a network retry from a real second visit. The cost is memory that grows with the number of distinct events.
2. **Several threads:** Adding one event reads the set, changes two counters and changes the set. Two threads with events of the same user could both see the user as new and both count an abusive event. A reader could also see the new abusive count with the old total. So these steps must happen as one unit for a book. `EventMonitor` uses a fixed array of locks, and each book maps to one of them. This is called lock striping. Books on different locks do not wait for each other, and memory does not grow with a lock per book. The code keeps a separate dictionary under each lock, so no unprotected dictionary is shared.
    - **Atomic alternative:** The source suggests compare-and-set, which means "write only if the value is still what I read". "Raise the largest position and return the old one" works that way for the per-user value. The two counters still need to move together, for example as one packed value.
    - **Order:** When two events of one user are in flight at once, the lock picks an order. If the true order matters, send all events of a (user, book) pair through one queue.
    - **Python:** The interpreter lock does not make a sequence of several steps atomic, so explicit locks are still needed.
    - **Reporter:** `abusive_books` locks one stripe at a time. Each book's two numbers are consistent, but the list is not a snapshot of all books at one instant.
3. **Changing the rule while running:** A new limit share applies at once, because the counts are enough. A new 5% or 10% mark changes which past events were abusive, and the counters cannot answer that. I would keep the raw events in a log and replay them into a new monitor, then switch over. The other choice is to apply the new marks to new events only and to say so.
4. **Live answers by users:** One event can change the status of one user in one book. `AbuseMonitor.add` compares the status before and after, and moves the book's skipper count by $-1$, 0 or $+1$. It then updates a set of abusive books. A book can leave the set again, because honest readers arrive or a skipper later visits the middle.
5. **Very small books:** A floor on the number of users is simple and easy to explain. A better rule asks whether the data shows a share above 20% with confidence, for example with the lower end of a 95% Wilson interval. A book with 1 skipper out of 2 readers has a lower end near 9% and does not pass. A book with 1 out of 1 has a lower end near 20.7% and just passes, so keep a small floor as well.
6. **Late events:** Variants 1 and 3 and `AbuseMonitor` are safe, because their stored facts do not depend on order. The base version and variant 2 are not safe. A late low event does not remove an abusive verdict already counted. To fix this, I would attach an event time, keep for each pair the earliest time it reached 10% and its end events, and correct the count when an older event arrives. Waiting a fixed delay before processing is simpler, but it cannot cover a phone that is offline for days.
7. **Limited memory:** Here is the argument for a deterministic exact algorithm on one book under variant 1.
    - **Setup:** Let $m \ge 1$ users each send one event in the end zone. Then choose $s = \lfloor m/2 \rfloor$ of them, and let each chosen user send a middle event. Suppose two different sets $S$ and $T$ of size $s$ leave the same memory state, and let $x$ be in $T$ but not in $S$.
    - **Contradiction:** Now $x$ sends a middle event. After $S$ there are $m - s - 1$ skippers, and after $T$ there are still $m - s$. Then let $5(m - s) - m - 1$ new users send one event at position 0. This number is at least 0, because $m - s \ge m/2$. The book now has $5(m - s) - 1$ readers. It is abusive after $T$ and not after $S$, so one state cannot give both answers.
    - **Result:** The algorithm needs a separate state for each of the $\binom{m}{s} \ge 2^m / (m + 1)$ sets, which takes at least $m - \log_2(m + 1)$ bits.
    - **What I would do:** Sample users by a hash of the user name, and keep exact facts and exact event counts for the sampled users only. Keep all users of small books. With 1,000 sampled readers and a true user share near 20%, the standard error is about 1.3 percentage points. Sampling single events would be wrong, because it can drop the earlier event that clears a user. A Bloom filter for the set of users past 10% also saves memory. Its false positives hide some abusive events and never add one.
8. **Many machines:** Split by a hash of the pair (book, user). All events of one pair reach one worker in order, so each verdict is correct, and a bestseller is spread over the workers. Workers send count changes to the owner of the book, often in small batches. After a crash, count changes must not be applied twice, so the owner needs message numbers or full totals. Splitting by book alone is simpler, but one bestseller could overload its worker.
9. **Recent activity only:** Keep per book and per day the two counts, and add up the last 30 days. Keep for each pair the time it last reached 10%. You must also say whether an old visit still clears a user. I would let it clear the user for the same 30 days, and confirm that choice.
10. **Using the result:** A flag is a reason to look, and it is not proof. Some honest listeners read the text and jump to the last chapter, and a short book has a last 5% of only a few seconds. I would compare the share with similar books, look for shared devices or payment data among the accounts, and have a person review the case before money is held back.

**Pitfalls:**

- Counting users when the interviewer means events, or the other way round, changes the answer. One skipper and one honest user with 10 events give 1 of 11 events and 1 of 2 users.
- Adding the user to the set before judging the event means that nothing is ever abusive.
- Testing only the current event forgets that an earlier one cleared the user.
- `>= 0.95` and `> 0.20` differ in strictness. Get both right.
- Offering a top-K ranking goes beyond the question. The source says that interviewers cut this off.
- `0.2 * total` and similar products use rounded numbers. Compare whole numbers.
- In a live version, check the whole event before you change any state.

The source names LC 359 (Logger Rate Limiter) and LC 362 (Design Hit Counter) as practice for state kept per key.

**How to say it in the interview:**

1. "Before I code: is the 20% over events or over users? I will take events, as the detailed rule says, and exactly 20% is not abusive."
2. "The rule needs one fact from the past: did this user already reach 10% of this book? I keep that set and two counters per book."
3. "For each event I judge first, then count, then update the set. I compare whole numbers, and the rule sits in one place so that thresholds can change."
4. "I will trace a skipper, a normal listener, and exact hits on 10%, 95% and 20%. It is $O(n)$ expected time and $O(p)$ space."
5. "With threads, the check and the three updates for one book must be one unit. I would use a lock chosen by the book, or an atomic raise-and-return-old plus counters that move together."
6. "Repeats can dilute the share, so I would ignore a repeated (user, book, rounded position). Late events need an event time."
