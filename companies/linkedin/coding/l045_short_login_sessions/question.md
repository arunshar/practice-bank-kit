# l045: Users with a short login session

**Kind:** coding | **Topic:** arrays, hashing and prefix sums | **Roles:** SWE | **Level:** untagged | **Round:** onsite coding | **Reported month:** Sep 2026 | **Mentions:** 1

**Source:** a reported LinkedIn interview (Sep 2026). A trends report also lists the question, but only by title and keywords. The hint and the test cases were collapsed, so only one example was available. The candidate wrote the code and ran test cases of their own.

## Problem

A service writes one log record each time a user signs in or signs out. You receive these records in time order, together with a limit `max_time`.

Each record has three fields.

| Field | Meaning |
|---|---|
| timestamp | an integer time |
| user ID | a string that names the user |
| action | `"signin"` or `"signout"` |

A session starts at a sign-in and ends at the sign-out that matches it. The length of a session is the sign-out time minus the sign-in time.

Return every user who has at least one finished session of length at most `max_time`. List the user IDs in lexicographic order. A sign-in that has no sign-out does not make a finished session, so ignore it.

The function is `users_with_short_session(records, max_time)`. Each record is a tuple `(timestamp, user_id, action)`.

## Examples

The first example comes from the source, and `max_time` is 10.

| Timestamp | User | Action |
|---|---|---|
| 1 | alice | signin |
| 3 | bob | signin |
| 8 | alice | signout |
| 15 | bob | signout |
| 20 | carol | signin |
| 35 | carol | signout |

The output is `["alice"]`. The sessions have lengths 7 for alice, 12 for bob and 15 for carol.

These examples are mine.

| Records | `max_time` | Output |
|---|---|---|
| `(0, "bob", "signin"), (5, "bob", "signout")` | 5 | `["bob"]` |
| `(0, "bob", "signin"), (6, "bob", "signout")` | 5 | `[]` |
| `(4, "ann", "signin"), (4, "ann", "signout")` | 0 | `["ann"]` |
| `(0, "eve", "signin")` | 100 | `[]` |
| `(0, "bob", "signin"), (90, "bob", "signout"), (91, "bob", "signin"), (92, "bob", "signout")` | 5 | `["bob"]` |

## Constraints

- There are 1 to 200,000 records.
- `max_time` and every timestamp are integers from 0 to 1,000,000,000.
- Timestamps never decrease from one record to the next, and equal timestamps can occur.
- For any one user, sign-ins and sign-outs alternate. No user starts a new session while the old one is still open.

## Variants

The source shows one function-level problem and one text format. The second variant is mine.

1. **Text input and output:** The first line is `n maxTime`. Each of the next `n` lines is `timestamp userId action`. Print the user IDs on one line with single spaces between them, or print an empty line when no user qualifies. The function here is `answer_text(text)`, and it returns that line without a line break.
2. **Many limits (mine):** The log stays fixed and many values of `max_time` arrive. Build `SessionLog(records)` once, then call `users_within(max_time)` for each value.

## Follow-ups

The source reports no follow-ups. These are mine, and they are for practice.

1. What changes when records arrive as an endless live stream?
2. What changes when the log is not sorted by time?
3. What would you do with broken data, such as two sign-ins in a row or a sign-out with no sign-in?
4. How would you run this on a log that is too large for one machine?
5. What changes when one user can have several sessions open at once, for example on a phone and a laptop?

## Assumptions

- A session whose length equals `max_time` qualifies.
- A session of length 0 is a finished session, and it qualifies for every valid `max_time`, including 0.
- Records with equal timestamps happened in the order in which they are listed. A user can sign out and sign in again at the same timestamp.
- One short session is enough. Other long sessions of the same user do not matter, and each user appears once in the output.
- Lexicographic order means the default string order of Python, which compares code points. Therefore `"Zed"` comes before `"adam"`, and `"u10"` comes before `"u2"`.
- A sign-out with no open sign-in is ignored, because the log may begin after that user signed in. The stated constraints exclude this case, so the choice is mine.
- A second sign-in while a session is open raises `ValueError`, because the matching rule would be unclear.
- A timestamp that is lower than the one before it, a negative number, an unknown action or an empty user ID raises `ValueError`.
- An empty list of records returns an empty list, although the source starts at one record.
- In the text form, numbers use only the ten ASCII digits, and user IDs contain no whitespace. A wrong number of record lines raises `ValueError`. Blank lines at the end are allowed.
