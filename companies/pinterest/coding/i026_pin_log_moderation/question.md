# i026: Pin log moderation alerts

**Metadata:** kind coding | topic trees, tries and linked lists | difficulty medium | roles SWE and MLE | level untagged | round phone screen, 60 minutes | reported Aug 2026 | mentions 1

**Source:** a reported Pinterest interview (Aug 2026). Only a short summary was available. It gives the task in two sentences and some solution notes. It shows no examples, no limits, no function signature and no follow-ups for this form. The month, the length and the difficulty belong to a page that this form shares with the prefix search questions (i012), and the mention count is a minimum.

## Problem

Pins produce a stream of log entries. Each entry holds a `user` and a `text`. A moderation team also gives you two sets:

- `userset` holds the users that the team watches.
- `textset` holds the banned phrases.

Raise an alert for an entry when both conditions hold:

1. The user of the entry is in `userset`.
2. The text of the entry contains at least one phrase from `textset`.

Both sets stay fixed while the stream runs, and the stream can be very long. Each alert must come out before you read the next entry.

Write a class `PinLogMonitor(userset, textset)` with these methods. The names and signatures are mine.

- `has_banned_phrase(text)` returns whether the text contains a banned phrase. It ignores the user.
- `check(user, text)` returns whether this one entry needs an alert.
- `alerts(entries)` returns an iterator over the alerts, in stream order. An entry is a `LogEntry(user, text)`, and an alert is an `Alert(index, user, text)`. The index is the position of the entry in the stream, counted from 0.

## Examples

The source gives no examples. All of these are mine. They use `userset = {"ana", "ben"}` and `textset = {"free money", "click here"}`.

| Index | User | Text | Alert | Reason |
|---|---|---|---|---|
| 0 | `"ana"` | `"get free money now"` | yes | The user is watched, and the text has a banned phrase. |
| 1 | `"cat"` | `"get free money now"` | no | The user is not watched. |
| 2 | `"ben"` | `"garden ideas"` | no | The text has no banned phrase. |
| 3 | `"ben"` | `"click here for free money"` | yes | Two phrases match, and the entry still gives one alert. |
| 4 | `"ana"` | `"free  money"` | no | The text has two spaces, so it differs from the phrase. |
| 5 | `"ana"` | `"Free money"` | no | Upper and lower case differ in the base problem. |

The alerts are therefore `Alert(0, "ana", "get free money now")` and `Alert(3, "ben", "click here for free money")`.

## Constraints

The source gives no limits. These practice limits are mine:

- `textset` holds up to 100,000 phrases with up to 1,000,000 characters in total.
- One text has up to 200,000 characters.
- The stream may have no end, so you cannot store it.
- Phrases may overlap each other, and one phrase may sit inside another one.

## Variants

The source gives no variants for this form. These three are mine.

1. **Explain the alert:** A moderator wants to know which phrases matched. Write `matched_phrases(text)`, which returns every banned phrase that occurs in the text. Each phrase appears once, and the list is sorted. For `"click here for free money"` the answer is `["click here", "free money"]`.
2. **Ignore case:** `PinLogMonitor(userset, textset, ignore_case=True)` treats upper and lower case as equal. `"FREE Money"` then matches `"free money"`. `matched_phrases` returns the phrases as the team wrote them.
3. **Whole words only:** `PinLogMonitor(userset, textset, whole_words=True)` accepts a match only when no word character touches it on either side. The phrase `"spam"` then matches `"no spam!"` and does not match `"spammer"`. This option also works together with `ignore_case`.

## Follow-ups

The source gives no follow-ups for this form. These are mine.

1. When is a plain loop over the phrases good enough?
2. The team adds and removes phrases while the stream runs. What changes?
3. One text arrives in several chunks, and a phrase can cross a chunk border. What changes?
4. The stream has far more entries than one machine can handle. How do you split the work?
5. People write `"fr3e m0ney"` to avoid the filter. What would you do?
6. How would you test this code?

## Assumptions

- **Contains:** The base problem uses plain substring matching. A phrase may match inside a longer word, and variant 3 changes this rule.
- **Case:** The base problem compares characters exactly. Variant 2 compares the results of Python's `str.casefold`. With this rule `"ß"` equals `"ss"`.
- **Spaces and accents:** Every space counts. Two different Unicode spellings of one accented letter are different.
- **Alert format:** One entry gives at most one alert, however many phrases match. Two equal entries give two alerts.
- **Index:** Every entry moves the index forward, including entries of users who are not watched.
- **Word character:** Variant 3 treats letters, digits and the underscore as word characters. The start and the end of the text never block a match. Only the two neighbors of the match are checked, so a phrase may itself start or end with punctuation. With `ignore_case`, the check uses the folded text.
- **Empty sets:** An empty `userset` or `textset` gives no alerts.
- **Empty text:** It contains no phrase.
- **Empty phrase:** It would match every text, so it raises `ValueError`. A phrase made only of spaces is allowed.
- **Repeated values:** `userset` and `textset` may be any collections of strings, and repeats have no effect.
- **Bad input:** Users, texts and phrases must be strings. A single string in place of a collection raises `ValueError`, because Python would read it as separate characters. An entry that is not a pair in a tuple also raises `ValueError`, at the moment when the stream reaches it.
- **Fixed sets:** The monitor copies both sets, so later changes by the caller have no effect.
