# h035: Document redaction with a replacement dictionary

**Kind:** coding | **Topic:** arrays, hashing and prefix sums | **Roles:** MLE | **Level:** G8 | **Round:** onsite coding, the coding part of a virtual onsite, length not shown | **Reported:** Sep 2026, last asked 19 Sep 2026 | **Mentions:** 1 | **Difficulty:** not tagged | **Frequency:** single report

**Source:** a reported Airbnb interview (Sep 2026). The question page was available in full, but the report behind it is only a short summary. It gives the task and one replacement pair, and it does not give the matching rules.

## Problem

You receive two inputs:

- `document` is a string.
- `replacements` is a dictionary. Each key is a piece of text to hide, and its value is the string to put in its place.

Return the document with the listed text replaced. A key can hold several words, such as a full name.

The report does not say how to treat letter case, word boundaries or keys that overlap. Asking about these rules is part of the round. For practice, use this contract:

- Matching is literal and case sensitive.
- All replacements apply to the original document at once, so inserted text is never searched.
- The match that starts first wins. Among keys that match at the same start, the longest one wins.
- Keys are not empty.

The source page suggests this contract for practice. It is not a confirmed rule of the interview.

Write `redact(document, replacements)`.

## Examples

**Example 1:** The source gives only the pair `John Smith` to `name`. The sentence around it is mine.

```
document = "John Smith booked a room. Please call John Smith."
replacements = {"John Smith": "name"}
output = "name booked a room. Please call name."
```

All the other examples are mine.

**Example 2:** Two keys match at the same start.

```
document = "John Smith met John."
replacements = {"John": "first", "John Smith": "name"}
output = "name met first."
```

**Example 3:** Each replacement is also a key.

```
document = "cat dog"
replacements = {"cat": "dog", "dog": "cat"}
output = "dog cat"
```

**Example 4:** Two matches overlap and start at different positions.

```
document = "Mary Ann Lee"
replacements = {"Mary Ann": "A", "Ann Lee": "B"}
output = "A Lee"
```

**Example 5:** The key also occurs inside a longer word.

```
document = "John Smithson"
replacements = {"John Smith": "name"}
output = "nameson"
```

## Constraints

- The source gives no limits on the length of the document or the number of keys.
- The source suggests 15 minutes for the first version, 10 minutes for tests, and 10 minutes to compare the variants.

## Variants

The first two come from the source, which names them as rules to clarify. The third one is mine.

1. **Whole words, any letter case, or both:** Write `redact_with_options(document, replacements, whole_words=False, ignore_case=False)`. With `whole_words`, a match may not cut a word in two, so Example 5 stays unchanged. With `ignore_case`, the key `John Smith` also matches `JOHN SMITH`.
2. **One key after another:** Apply the keys in dictionary order, each one to the output of the step before. Write `redact_in_sequence(document, replacements)`. Example 3 then gives `cat cat`.
3. **Many long keys:** The dictionary is very large, and some keys are long and almost match in many places. Return the same result as `redact`. Write `redact_many_keys(document, replacements)`.

## Follow-ups

The report lists no follow-ups. The first three come from the source's practice notes, and the rest are mine.

1. How do the results of simultaneous and sequential replacement differ?
2. How do whole-word matching and case-insensitive matching change your matcher?
3. Which cases do you test?
4. Example 4 leaves `Lee` in the output. Is that acceptable for a redaction tool, and what would you change?
5. The document is too large for memory and arrives in chunks. What changes?
6. Most names are not in the dictionary. How would you find them, and how would you measure the result?

## Assumptions

1. **Same start:** The longest key that matches wins. The order of the dictionary has no effect, except in variant 2.
2. **Overlap with different starts:** The match that starts first wins, even when a later one is longer. The search continues right after the end of the chosen match.
3. **Touching matches:** Two matches may touch. With the key `aa`, the text `aaaa` gives two matches, and `aaa` gives one match followed by a plain `a`.
4. **Inside a longer word:** The base function replaces a key wherever it occurs, as in Example 5.
5. **Whitespace and punctuation:** Both must match exactly. The key `John Smith` does not match a name that is split by two spaces or a line break. Accents must be stored in the same way too, so `é` as one character does not match `e` followed by a separate accent character.
6. **Empty replacement:** It is allowed, and it deletes the matched text. The spaces around the match stay.
7. **Bad input:** An empty key, and a document, key or value that is not a string, raise `ValueError`.
8. **Empty cases:** An empty document returns an empty string. An empty dictionary returns the document unchanged. Keys are still checked when the document is empty.
9. **Word characters:** Letters, digits, the underscore and combining marks (accents stored as separate characters) are word characters. With `whole_words`, a match is refused when the characters on both sides of its start, or of its end, are word characters. If the longest key is refused, a shorter key at the same start may still win.
10. **Letter case:** With `ignore_case`, characters are compared one at a time with their case removed. A character is never expanded, so `ß` does not match `ss`. The replacement is inserted exactly as given.
11. **Keys that become equal:** With `ignore_case`, two keys may differ only in case. They are accepted when their replacements agree, and they raise `ValueError` when the replacements differ.
12. **Inputs stay unchanged:** No function modifies the dictionary.
