# k007: Crypto order system with pause, resume and cancel

The source gives only a title and keywords. The interface and the examples here follow my choices in `question.md`, so agree on them with the interviewer first.

**Clarifying questions:**

- What does one input line look like, and are ids text or numbers?
- Which statuses exist, and which of them are final?
- Can a paused order be canceled? Can it be filled?
- Do orders have fills? If so, can a partly filled order be canceled?
- Does an illegal action raise an error, return a message or get ignored?
- Is a second pause an error, or a harmless repeat?
- Can quantities be fractions?

**Brute force:** Keep a log of every accepted action. Replay the whole log to find the status of an order. One answer costs $O(n)$ after $n$ actions, so $n$ lines cost $O(n^2)$. The randomized test uses this version as its reference.

**Optimal approach:** Keep a dictionary from order id to a small record, and keep one table that lists the legal statuses of each action.

The key insight is to store facts and compute the status from them. The record holds the total quantity, the filled quantity, a paused flag and a canceled flag. The status is `CANCELED` if the canceled flag is set. Otherwise it is `COMPLETED` if the order is full, then `PAUSED` if the paused flag is set, then `IN_PROGRESS` if something is filled, and `NEW` in the remaining case.

This makes resume simple. A partly filled order that is paused must return to `IN_PROGRESS`, and an untouched one must return to `NEW`. A single stored status would lose that information when it is overwritten with `PAUSED`. With separate facts, resume only clears the flag, and the right status follows.

Every action follows the same steps:

1. Parse the line and check its shape.
2. Check the values, such as the side and the quantity.
3. Find the order.
4. Compare its status with the table.
5. Change the record only after every check has passed.

**Why it is optimal:** Any correct program must read every line, because each line needs its own reply and one changed character can change that reply. The work is therefore at least linear in the input size. This solution does expected constant work for each line beyond reading its text, so it matches that bound.

**Complexity:** Let $n$ be the number of lines and $L$ the total number of characters. The base problem takes expected $O(L)$ time, because dictionary operations take expected constant time for keys of bounded length. It uses memory linear in the text of the stored orders. A quantity has at most 28 digits, so its arithmetic takes constant time.

**Variants:**

1. **Fills:** Compare the new fill with `quantity - filled`, and then add it. `Decimal` keeps `0.1 + 0.2` equal to `0.3`, while binary floats do not. The limit of 28 digits matches the default `Decimal` precision, so every stored value is exact. The cancel rule must look at the filled quantity. A check for the status `IN_PROGRESS` would miss a paused order that is partly filled. Each fill takes $O(1)$ time.
2. **Retried requests:** Keep a dictionary from request id to the fields and the first reply. A repeat returns the stored reply. It takes expected $O(1)$ extra time and one stored entry for each request id.
3. **One action for a whole symbol:** Keep the open order ids for each symbol. A Python dictionary with empty values works as a set that remembers insertion order. An action takes $O(k)$ time for $k$ open orders of that symbol. Final orders leave the index, so they cost nothing later. The loop runs over a copy, because cancel removes entries.

**Follow-ups:**

1. **What must change before this runs in production?** The orders and the request ids need a durable database. The order change and the stored reply must commit in one transaction, or a crash between them could repeat an action. Old request ids need an expiry time that is longer than the retry window. I would also check that the user owns the order, and I would measure the rate of rejected actions by reason.
2. **A user cancels while the exchange is matching the same order. What should happen?** The matching engine decides which event came first. I would add the status `PENDING_CANCEL` and send the cancel request to the engine. The order becomes `CANCELED` when the engine confirms it. If the engine reports a fill first, that fill must count, because the trade is real. Pause needs the same care with a `PENDING_PAUSE` status.
3. **Two threads act on the same order. How do you keep it correct?** The check and the change must be one atomic step. Within one process, I would use one lock for each order, or send all actions for an id to the same worker. In a database, I would keep a version number and update the row only if the version is unchanged. A failed update reads the row again and repeats the check.
4. **The exchange halts BTC trading and later lifts the halt. Is variant 3 the right tool?** It is a poor fit, because resuming the symbol would also resume orders that their owners had paused. A halt should be its own fact, stored once for each symbol. An order can trade only if its own flag and the symbol's flag both allow it. The halt then takes $O(1)$ time, and lifting it leaves the users' choices alone.
5. **The messages can arrive out of order. How do you handle that?** Each message needs a sequence number for its order. The system applies the next expected number, holds later ones in a small buffer and drops numbers it has already applied. If a gap stays open past a time limit, it raises an alert or asks the sender for the missing message. Sending all messages of one order to one partition avoids most of these cases.
6. **Support asks how an order reached its status. What do you store?** I would append one event for each accepted action, with the time, the actor, the request id, the old status and the new status. Events are never edited. Rejected actions go to a separate log. The current record stays as a fast copy that a replay can rebuild.
7. **Which tests would you write first?** I would test every pair of status and action, because the table is small. Then I would test pause and resume around a partial fill, the exact fill and the fill that is one unit too large. After that come bad lines, and a random test against the replay version.

**Pitfalls:**

- Resume must not set the status to `NEW` in every case. A partly filled order must return to `IN_PROGRESS`.
- A paused order can hide a partial fill from the cancel rule.
- Turning ids into integers makes `0000` and `0` the same order.
- Binary floats leave a tiny remainder, so an order may never complete.
- `str.isdigit` accepts digits outside ASCII, so the code matches `[0-9]` with `fullmatch`.
- Changing the record before all checks pass leaves a half-applied action after a rejection.

**How to say it in the interview:**

1. "The prompt is open, so I will first fix the line format, the statuses and what an illegal action returns."
2. "I will draw the table of statuses and actions, and I will confirm the paused row with you."
3. "I store the facts about an order and compute its status, so resume returns to the right place."
4. "Every action finds the order, checks the table and only then changes the record. Each line takes expected constant time after parsing."
5. "I will write the table tests first, then the bad input, and then a short run through all actions."
6. "If you want fills, retries or an action for a whole symbol, each one adds a small piece, and the table keeps its shape."
