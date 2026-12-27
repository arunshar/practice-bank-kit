# g012: Robot status message deduplication window and logger rate limiter with out-of-order timestamps

**Metadata:** kind coding, topic arrays, hashing and prefix sums, roles SWE, level L4 (logger version), round onsite coding of 45 minutes (the logger version was the third coding round of an L4 loop), reported Jul to Sep 2026, mentions 2.

Sources: a reported Google interview (Sep 2026) and one earlier report of the robot version from the same window.

## Problem

A robot sends a stream of status events. Each event is a pair of an integer time in seconds and a text message. A screen shows these events to an operator, and it should not flood the operator with repeats.

When an event arrives, check whether the same message was already shown on the screen during the last 10 seconds. If it was, hide the new event. If it was not, show the event and remember the time at which that message was shown.

The remembered time is the time of the last display. A hidden event does not count as a display, so a hidden duplicate does not restart the 10-second window. In the base version, events arrive in time order.

Write a function or class that takes the events one at a time and returns, for each event, whether it is shown.

## Examples

1. Events (10, "solar panel activated"), (13, "solar panel activated"), (21, "solar panel activated") give shown, hidden, shown. The event at 21 is compared with the display at 10, so the gap is 11 seconds. The hidden arrival at 13 does not matter.
2. Events (1, "a"), (2, "b"), (3, "a"), (11, "a") give shown, shown, hidden, shown under the default boundary rule below. The gap from 1 to 11 is exactly 10 seconds.
3. Logger version: calls (12, "foo") and then (10, "foo") both return true. The record at 12 lies in the future of 10, so it does not block it.

## Variants

1. **Robot stream (base):** Events arrive in time order. Keep one last-display time per message.
2. **Boundary rule:** The interviewer may say that an event exactly 10 seconds after the last display is allowed, or that it is blocked. The code must take either rule.
3. **Logger rate limiter with out-of-order timestamps (L4 onsite):** Implement `shouldPrintMessage(timestamp, message)`. Logs can arrive out of order because of network delay, so timestamp 12 may arrive before timestamp 10. The exact contract is as follows.
   - Return true when no earlier allowed record of the same message has a timestamp in the range $[t - 10, t)$. Return false otherwise, where $t$ is the new timestamp.
   - A record with a later timestamp never blocks a record with an earlier timestamp.
   - For the same message and the same timestamp, the first allowed call wins and every later call returns false. So an equal timestamp also blocks.
   - Only allowed calls are recorded. A blocked call leaves no trace.
   - Input format: a count Q, then Q lines of the form `timestamp message`, where the message has no spaces. Output one line `true` or `false` per call.
   - Constraints: $1 \le Q \le 2 \cdot 10^5$ and $0 \le$ timestamp $\le 10^9$. Timestamps may be out of order.

## Follow-ups

1. What is the time and space complexity of each version?
2. The stream runs forever with many distinct messages. How do you keep memory bounded?
3. In the robot version, how should a late event be handled, and may an earlier decision be revisited?
4. Why should state change only on a displayed event? What breaks if you update on every arrival?
5. How would you make the logger safe when many threads call it at once?
6. How would you test this code by hand before running it?

## Assumptions

- **Time unit:** Times are integer seconds. The window is 10 seconds by default, and the code takes the window length as a parameter.
- **Robot boundary:** The default robot rule shows an event exactly 10 seconds after the last display, so a duplicate is hidden only when the gap is under 10. A flag switches to the strict rule that also hides a gap of exactly 10.
- **Robot ordering:** The base robot stream is in time order, and the robot filter raises an error when time goes backward. A caller that expects late events uses the logger class from variant 3, because the robot report does not say how late events behave.
- **Logger window:** The logger follows its stated contract exactly. A prior allowed record at $s$ blocks a new call at $t$ when $t - 10 \le s \le t$. This makes the logger boundary inclusive at both ends, which differs from the robot default, and the solution notes this mismatch.
- **Decisions are final:** A returned answer is never revised when a later call arrives.
- **Messages:** Messages are compared as exact strings, with case and spaces kept.
