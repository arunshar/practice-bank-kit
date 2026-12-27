# a034: Morse code encoder and decoder

**Kind:** coding | **Topic:** backtracking and recursion | **Roles:** MLE, RS, RE | **Level:** not tagged | **Round:** 60 minutes, stage not tagged | **Reported:** month not tagged | **Mentions:** 2 | **Difficulty:** not tagged | **Frequency:** low

**Source:** a reported Amazon interview (month not tagged). Only a two-line summary was available. It names four parts and says that they combine LeetCode 804 with LeetCode 139 and 140. The function names, the message format, the examples and the edge rules below are mine.

## Problem

Morse code writes each letter and digit as a short string of dots and dashes. For example, `A` is `.-` and `N` is `-.`. The interview builds up in four parts.

1. **Encode:** Turn a text into Morse code. Put one space between letters and `" / "` between words. Write `encode_text(text)`.
2. **Decode with gaps:** Turn a message in that format back into text. Write `decode_text(morse)`.
3. **Decode without gaps:** All the gaps are now lost, so the message is one unbroken string of dots and dashes. You also get a dictionary of allowed words. Decide whether the signal can be read as a run of dictionary words. Write `can_decode(signal, dictionary)`.
4. **List every reading:** Return every list of dictionary words whose Morse code, joined with no gaps, is exactly the signal. Write `all_decodings(signal, dictionary, limit=None)`.

A dictionary word may be used many times. The Morse table is given to you as `MORSE_CODE`, with the letters `A` to `Z` and the digits `0` to `9`.

## Examples

The source gives no examples. All of these are mine.

**Example 1:** `encode_text("Hi Bob")` returns `".... .. / -... --- -..."`.

**Example 2:** `decode_text("-- . . - / .- - / -. --- --- -.")` returns `"MEET AT NOON"`.

**Example 3:** The dictionary is `["ten", "te", "n", "net"]`.

| Signal | `can_decode` | Reason |
|---|---|---|
| `-.-.` | `True` | `TEN` fits the whole signal. |
| `-.-` | `False` | `N` and `TE` both cover `-.`, and no word is a single dash. |

**Example 4:** `all_decodings("-.-.", ["ten", "te", "n", "net"])` returns five lists.

```
[["N", "N"], ["N", "TE"], ["TE", "N"], ["TE", "TE"], ["TEN"]]
```

**Example 5:** `all_decodings("...---...", ["vms", "sos", "tea"])` returns `[["SOS"], ["VMS"]]`. The two words have the same code when the gaps are gone.

## Constraints

- The source gives no limits on the text, the signal or the dictionary.
- The number of readings can grow exponentially with the length of the signal, so state the cost of part 4 in terms of its output.
- The interview editor may not run code. Be ready to trace Example 4 by hand.

## Variants

The first variant comes from LeetCode 804, which the source names. The other three are mine.

1. **Distinct codes:** Count how many different gap-free codes a list of words has. Write `count_distinct_encodings(words)`.
2. **Count only:** Return how many readings a signal has without listing them. Write `count_decodings(signal, dictionary)`.
3. **No dictionary:** Count the character strings that a gap-free signal could stand for. Write `count_letter_readings(signal)`.
4. **Fewest words:** Return the reading with the fewest words. Write `fewest_words_decoding(signal, dictionary)`.

## Follow-ups

The source lists no follow-ups beyond parts 3 and 4. These are mine.

1. What does part 4 cost, and why can no method avoid that growth?
2. Why is it wrong to take the longest matching word first?
3. The letter gaps survive, but the word gaps are lost. What changes?
4. The signal arrives one symbol at a time. Can you keep the answer to part 3 up to date?
5. Many readings are legal. How would you pick the most likely one?
6. The channel may flip a few symbols. How would you still decode?
7. The dictionary is fixed and millions of signals arrive. What do you compute once?

## Assumptions

- **Code table:** The default is `MORSE_CODE`, with 26 letters and 10 digits. Every function also takes an optional `table` for another alphabet. A table must be non-empty, map single non-space characters to codes of dots and dashes, and give each character its own code. Any other table raises `ValueError`.
- **Case:** Morse code has no case. ASCII letters match in either case, and results use the spelling in the table, which is upper case by default. If a custom table holds both cases of a letter, the exact match wins. Non-ASCII characters must be in the table exactly.
- **Unknown characters:** Punctuation or any other character outside the table raises `ValueError`.
- **Spacing in text:** A run of whitespace is one word gap, and outer whitespace is ignored. A blank text encodes to `""`.
- **Spacing in Morse:** Extra whitespace is allowed, and a blank message decodes to `""`. A `/` without a word on each side raises `ValueError`, and so does an unknown code.
- **Signal without gaps:** It may hold only `.` and `-`. A space or a slash raises `ValueError`.
- **Zero length:** The empty signal has exactly one reading, the empty list. So `can_decode` gives `True`, `all_decodings` gives `[[]]` and the count is 1, even for an empty dictionary.
- **Dictionary:** Repeated words count once, also when they differ only in case. An empty word raises `ValueError`. A single string in place of a collection also raises `ValueError`. The word list of `count_distinct_encodings` follows the same rules.
- **Words with the same code:** They are different words, so each one gives its own reading.
- **Order:** The readings are in alphabetical order, as Python compares lists. With a `limit`, only the first `limit` readings are returned. A limit of 0 gives `[]`, and a negative limit raises `ValueError`.
- **Ties for the fewest words:** The alphabetically first list wins. The result is `None` when no reading exists.
