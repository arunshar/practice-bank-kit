# j007: Email subscription scheduler with plan changes and renewals

**Clarifying questions:**

- Are the schedule keys only `"start"`, `"end"` and negative integers? The code accepts any integer offset and rejects every other key.
- What happens when an offset day falls before the user joined? The default skips the email, and a clamp option sends it on the account date.
- Does the order inside one day matter? The code uses plan changes, then renewals, then scheduled emails, with input order inside each group.
- What happens on the renewal day itself? No end-based email goes out that day, because the new schedule starts strictly after the renewal.
- Can a change arrive for an expired subscription? The prompt assumes that it cannot, so the code skips such a change. I would confirm this choice.
- Does the output need padded day labels? The stated format has one space, but the printed example is padded.

**Brute force:** Walk through every day from 0 to the last possible day $D$. On each day, apply the changes of that day, then check every user against every schedule rule with the current end date. This costs $O(D \cdot (U S + C))$ time, where $U$ is users, $S$ is schedule entries and $C$ is changes. It is easy to get right, so the test file uses it as the reference. It is slow when the days are far apart, because it visits empty days.

**Optimal approach:** Simulate events instead of days. Every change and every scheduled email is one event, and a min-heap returns the events in the order `(day, priority, input order)`. The priority is 0 for a plan change, 1 for a renewal and 2 for a scheduled email.

The key insight is that the plan and the end date can only change at an event. If the events run in time order, the user's stored state is already correct when an email is popped. The email therefore reads the plan at pop time and never stores it earlier.

A renewal makes the user's pending end-based emails wrong. Deleting them from the middle of a heap is awkward, so each user has a version number:

1. Each end-based email stores the version that was current when it was created.
2. A renewal adds the extension to the current end date and raises the version by one.
3. It then pushes new end-based emails, but only those strictly after the renewal day.
4. When an email is popped with an old version, the loop drops it.

A `"start"` email does not depend on the end date, so it carries a marker that never goes stale.

**Check on example 1:** Alice ends on day 16, so her first `Upcoming expiration` goes out on day 1. Her renewal on day 3 moves the end to $16 + 15 = 31$. The old day 16 `Expired` event becomes stale, and the new events are day 16 (`Upcoming expiration`) and day 31 (`Expired`). This matches the source output.

**Why it is optimal:** Task 1 contains sorting. Give $U$ users different account dates and use the schedule `{"start": "Welcome"}`. The output then lists the dates in sorted order, so any comparison-based method needs $\Omega(U \log U)$ comparisons in the worst case. The heap meets this bound when $S$ is constant and there are no changes. Printing $K$ emails also takes $\Omega(K)$ time. With many renewals the heap can create stale events that are never printed, so follow-up 5 gives a tighter method for that case. Bucketing by day can avoid comparison sorting when the day range is small.

**Complexity:** Let $R$ be the number of renewals and $N = U S + C + R S$ the number of events that are ever created. The time is $O(U + S + N \log(N + 1))$, because the code reads each user and each schedule rule once, and each event enters and leaves the heap once. The space is $O(U + S + N)$. Building the first heap takes linear time.

**Variants:**

1. **Early emails moved to the start:** With `early="clamp"`, an end-based email whose day is before the account date is moved to the account date. This applies only to the first schedule, because emails created by a renewal are dated after the renewal day.
2. **Aligned columns:** `format_timeline(emails, aligned=True)` pads each `<day>:` label to the longest one. The source example matches exactly in this mode.
3. **Shorter session:** With 45 minutes, finish Task 1 and Task 2 cleanly first. Use the event list from the start, so that Task 3 only adds the version check.

**Follow-ups:**

1. **How would you test this?** I would start with the example and compare output lines. Then I would add one test per rule:
   - Several changes on one day: two plan changes, two renewals, and one of each.
   - A change on the end date, which counts, and a change one day later, which does not.
   - An extension that keeps the subscription active for a later change. In the tests, a plan change on day 20 is valid only because a renewal moved the end from 16 to 31.
   - An offset day exactly on the account date and one day before it.
   - A renewal on the end date, where `Expired` must not go out.

   Finally, I would compare random small inputs with the day-by-day brute force.
2. **Which questions would you ask first?** I would ask about the key types, a date before the join date, and same-day order. I would also ask about changes after expiry and about an email that falls on the renewal day.
3. **Why these data structures?** For Task 1, a `defaultdict(list)` from day to emails works well. It costs $O(U S)$ to fill plus a sort of the distinct days. A single sorted list is just as good for Task 2, because the events are known before the loop starts. Task 3 creates events during the loop. A heap inserts each one in $O(\log N)$, while a full new sort after each renewal costs $O(N \log N)$ in the worst case.
4. **How do you keep the order stable?** Python's `sort` is stable, so equal keys keep their input order. A heap is not stable, so the input position must be part of the key. Each event is a tuple of integers that includes the change index, or the user index and rule index. This also stops Python from comparing dictionaries, which raises `TypeError`.
5. **What does a long chain of renewals cost?** Filtering and sorting the whole list again for each renewal costs $O(R \cdot N \log N)$. The heap version costs $O(N \log N)$ with $N$ including $R S$. For a tighter method, handle each user alone. Sort the offsets once and sort the user's changes by day. Between two renewals the end date is fixed, so the emails that go out are those with days strictly between the renewals. Two binary searches on the offsets find them. The work is then $O(S \log S + C \log C + (U + R) \log S + K)$, plus $O(K \log K)$ to merge and sort the $K$ emails.
6. **How would you run this as a live service?** I would store each subscription with its plan, end date and version. A table of pending emails would hold the send time and version, with an index on the send time. A renewal updates the subscription and inserts the new rows in one transaction. A worker picks up due rows, compares the version, and marks the row as sent. The email provider call can be retried, so each email needs an idempotency key such as subscription, rule and version. Real dates also need a time zone rule for "15 days before".

**Pitfalls:**

- Computing all lines in advance freezes the old plan name and the old end date.
- Adding the extension to the change date is wrong. It must be added to the current end date.
- Subtracting a negative offset moves the email after the end date. The correct day is `end + offset`.
- Keeping emails on the renewal day after a renewal breaks the strictly-after rule.
- Looking up the literal key `-15` fails on any other schedule.
- A default argument of `[]` is shared between calls. The solution uses an empty tuple and never modifies its inputs.
- `True` counts as an integer in Python, so the validation compares the exact type.

**How to say it in the interview:**

1. "I will restate the rules first: end date is account date plus duration, and the schedule keys are data. May I confirm the same-day order and what happens to dates before the join date?"
2. "For Task 1, I create one event per user and rule, sort by day, and print. I keep a function that returns records apart from the printing, so I can test it."
3. "For Task 2, a plan change becomes an event with a higher priority on the same day. The email reads the plan when it goes out, so later emails are correct without extra work."
4. "For Task 3, a renewal creates new events during the loop, so I move from a sorted list to a heap. A version number on each user lets me drop old emails when they are popped."
5. "Now I run the example and a few edge cases: a renewal on the end date, two changes on one day, and a short plan with a long offset."
6. "The cost is $O(N \log N)$ for $N$ events. If renewals were very frequent, I would handle each user alone and send only the emails between two renewals."
