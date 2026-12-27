# s013: Suppress repeated messages inside a K-second window

**Metadata:** kind coding, topic arrays, hashing and prefix sums, roles SWE (Software Engineer), level untagged, round onsite coding (third of three questions in a data structures and algorithms round, and also a standalone Hiring Event coding round), reported month Oct 2026, mentions 2, difficulty easy, frequency Low.

**Source:** a reported Microsoft interview (Oct 2026). The candidate's report gives the two rules in short form. A practice version adds the ordering rule, the boundary rule and the limits.

## Problem

You receive a list of messages in arrival order. Message `i` has a time `timestamps[i]` in seconds and a text `messages[i]`. You also receive a window length `k` in seconds.

Decide for each message whether it is accepted or suppressed, and return all the decisions as one list of booleans. `True` means accepted, and `False` means suppressed.

- The first message with a given text is accepted.
- A later message is suppressed when the same text was accepted less than `k` seconds before it. Otherwise it is accepted.
- Only an accepted message starts a new window for its text. A suppressed message changes nothing.
- Different texts do not affect each other.

Implement `accept_messages(timestamps, messages, k)`.

## Examples

**Example 1 (from the source):**

- Input: `timestamps = [1, 2, 3, 8, 11]`, `messages = ["foo", "bar", "foo", "foo", "foo"]`, `k = 10`
- Output: `[True, True, False, False, True]`
- The last "foo" comes exactly 10 seconds after the accepted "foo" at time 1, so it is accepted.

**Example 2 (added for this bank):** a text repeats every `k - 1` seconds.

- Input: `timestamps = [0, 9, 18, 27, 36]`, `messages = ["a", "a", "a", "a", "a"]`, `k = 10`
- Output: `[True, False, True, False, True]`

**Example 3 (added for this bank):** two messages share a time.

- Input: `timestamps = [5, 5, 5]`, `messages = ["a", "a", "b"]`, `k = 1`
- Output: `[True, False, True]`

## Constraints

These limits come from the practice version in the source.

- The number of messages is between 0 and 100,000, and the two lists have equal length.
- Each timestamp is between 0 and $10^9$, and timestamps never decrease.
- `k` is between 1 and $10^9$.
- Each text has between 1 and 100 characters.
- The practice version passes `timestamps`, `messages` and `k` as one JSON object and expects a JSON array of booleans. This bank uses plain function arguments.

## Variants

1. **Suppressed messages refresh the window (from the source):** Every arrival restarts the window for its text, including a suppressed one. Implement `accept_messages_with_refresh(timestamps, messages, k)`. For Example 2 the output becomes `[True, False, False, False, False]`.
2. **Blocked boundary (added for this bank):** A message exactly `k` seconds after the last acceptance is suppressed too. Pass `block_at_k=True` to either function. For Example 1 the output becomes `[True, True, False, False, False]`.
3. **One call at a time (the similar public problem, LeetCode 359):** Messages arrive as a stream, and each call must answer at once. Implement the class `MessageGate(k)` with the method `allow(timestamp, text)`. Add `remembered_texts()`, which returns how many texts were accepted less than `k` seconds before the latest call.

## Follow-ups

The source shows no follow-up questions. These are likely ones, added for this bank.

1. The stream never ends and most texts are new. How do you keep memory bounded?
2. What changes when messages can arrive out of time order?
3. Many threads call `allow` at once. How do you keep the answers correct?
4. Many servers must share one decision per text. What do you build?
5. When would you choose the refresh rule from variant 1?

## Assumptions

- **Refresh rule:** Only an accepted message updates the stored time. The report states this rule, and it is still the first thing to ask the interviewer.
- **Boundary rule:** A gap of exactly `k` seconds is accepted. A gap of `k - 1` seconds is suppressed. The report does not settle this point, so the practice version's choice is used here.
- **Ordering:** Timestamps never decrease. The report does not settle this either. The code raises `ValueError` when time goes backward.
- **Equal times:** Messages with the same time are handled in list order. A second copy of a text at the same time has a gap of 0, so it is suppressed because `k` is at least 1.
- **Text matching:** Texts match only when they are exactly equal. Case and spaces count.
- **Invalid input:** Lists of different lengths, a negative timestamp, or a `k` below 1 raise `ValueError`. The upper limits and the text length are not checked, because the code works beyond them.
- **Rejected calls:** A `MessageGate` call that raises an error leaves the gate unchanged.
- **Empty input:** Empty lists return an empty list.
