# a105: Find anagrams of a word in a character stream

**Kind:** coding | **Topic:** two pointers and sliding window | **Roles:** SWE | **Level:** untagged | **Round:** untagged | **Reported:** month untagged | **Mentions:** 1 | **Difficulty:** untagged | **Frequency:** single report

**Source:** a reported Amazon interview (month untagged). Only a one-sentence summary was available. It gives the goal and names an approach, and solution.md covers that approach. The interface, the examples, the limits, the variants and the follow-ups below are mine.

## Problem

You are given one target word, and it never changes. Characters then arrive one at a time, and the stream may never end. Each time the most recent characters form an anagram of the target, report that occurrence right away, before the next character arrives.

An anagram uses exactly the same characters as the target, each the same number of times, in any order. An occurrence is a run of neighboring characters in the stream.

Write a class `AnagramStream(target)` with one method, `feed(char)`. The method takes the next character. It returns the start position of the occurrence that ends at this character, or `None` when there is none. The first character of the stream has position 0.

Also write `find_anagrams(target, stream)`. It takes any iterable of characters and yields the start positions as they are found.

## Examples

The source gives no example. All of these examples are mine.

**Example 1:** `target = "tea"`, `stream = "eatateas"` gives `[0, 3, 4]`.

| Position | Character | Last three characters | Result of `feed` |
|---|---|---|---|
| 0 | `e` | not enough yet | `None` |
| 1 | `a` | not enough yet | `None` |
| 2 | `t` | `eat` | `0` |
| 3 | `a` | `ata` | `None` |
| 4 | `t` | `tat` | `None` |
| 5 | `e` | `ate` | `3` |
| 6 | `a` | `tea` | `4` |
| 7 | `s` | `eas` | `None` |

**Example 2:** `target = "noon"`, `stream = "onnoonno"` gives `[0, 1, 2, 3, 4]`. Occurrences may overlap, and each one is reported.

**Example 3:** `target = "aab"`, `stream = "abbaa"` gives `[2]`. The run `abb` has the right letters in the wrong amounts.

**Example 4:** `target = "cab"`, `stream = "ca"` gives `[]`.

## Constraints

- The source gives no limits on the target length, the stream length or the alphabet.
- The stream may be endless, so you cannot store all of it or wait for its end.
- The target may be long, so the work per character should not grow with its length.

## Variants

The source lists no variants. All of these are mine.

1. **Text arrives in chunks:** A network reader delivers strings of any size. Add `feed_text(chunk)` to `AnagramStream`, and return the start positions of all occurrences that end inside this chunk.
2. **No shared characters:** Reported occurrences must not overlap. Scan from the left and take each occurrence as soon as it completes. Write `find_disjoint_anagrams(target, stream)`.
3. **Almost an anagram:** Report each run of the target's length that becomes an anagram after at most `max_changes` characters are replaced. Write `find_near_anagrams(target, stream, max_changes)`.
4. **Phrases:** Ignore letter case and skip every character that is not a letter. Yield the first and last stream positions of each occurrence. Write `find_phrase_anagrams(target, stream)`. For example, the target `"Dormitory"` and the stream `"My dirty room, again."` give `[(3, 12)]`.
5. **Many targets:** Watch for several words at once. Write `MultiAnagramStream(targets)`, whose `feed(char)` returns a list of `(start, target)` pairs. For example, the targets `["tea", "at", "tab"]` and the stream `"eatb"` give `[]`, `[]`, `[(1, "at"), (0, "tea")]` and `[(1, "tab")]`.

## Follow-ups

The source lists no follow-ups. All of these are mine.

1. How much memory do you need, and can you avoid keeping the recent characters?
2. The alphabet is only the letters `a` to `z`. What changes?
3. The whole text is on disk and not in a stream. Can you go faster or use several machines?
4. The process restarts in the middle of the stream. How do you continue without missing or repeating a report?
5. There are a million separate streams, one per user. How do you run this?
6. Characters can arrive late, twice or out of order. What do you do?
7. How would you test this?

## Assumptions

1. **Report format:** The report is the zero-based start position. The end is the position of the character just fed.
2. **Overlap:** The base problem reports overlapping occurrences. Only variant 2 forbids them, and two occurrences that touch without sharing a character are both allowed there.
3. **The target itself counts:** The exact target is an anagram of itself, so it is reported.
4. **Matching:** The base problem is exact. Case matters, and spaces and punctuation are ordinary characters.
5. **Character:** A character is one Python string element, which is one Unicode code point. No alphabet is assumed.
6. **Bad input:** An empty or non-string target raises `ValueError`. So does a fed item that is not a string of length 1. A rejected item does not count as a position and does not change later results.
7. **Early errors:** Every function checks its target and options when it is called, before it reads the stream.
8. **Chunks:** An empty chunk is valid and returns `[]`. Occurrences may cross chunk borders.
9. **Near anagrams:** `max_changes` is an integer of 0 or more, and a boolean is rejected. The value 0 gives the base problem. When it is at least the target length, every full run matches. No run shorter than the target is ever reported.
10. **Phrases:** A letter is a character for which `str.isalpha()` is true, and two letters match when their `casefold()` values are equal. Both reported positions are inclusive and count skipped characters. A target with no letters raises `ValueError`.
11. **Many targets:** The list must not be empty. A repeated target counts once. One call reports shorter targets first, and targets of equal length keep their input order.
