# m015: Find a string that contains another string from the list

- **Kind:** coding
- **Topic:** trees, tries and linked lists
- **Roles:** SWE, MLE
- **Level:** not stated
- **Round:** AI-enabled coding at the onsite stage, 60 minutes
- **Reported month:** May 2026 and Jun 2026
- **Mentions:** 3
- **Difficulty:** medium, with a low reported frequency
- **Source:** a reported Meta interview (May and Jun 2026)

## Problem

You receive a list of strings `words`. Find an entry that has some other entry of the list inside it as a substring, and return that entry. A substring is a run of consecutive characters.

Start with the simplest correct solution. Then improve it in two or three steps, and state the time and space complexity of every step. In the reported round the idea for each step had to come from the candidate, and the AI assistant could write the code. The test cases were already in the prompt.

Write `find_containing_string(words)`, which returns the first such entry in list order, or `None`. Write your successive attempts as `find_containing_string_v1` to `find_containing_string_v4`. All of them return the same answer.

## Examples

This example comes from the source.

| `words` | Result | Reason |
|---|---|---|
| `["programming", "am", "pro"]` | `"programming"` | It contains both `"am"` and `"pro"`. |

These examples are mine.

| `words` | Result | Reason |
|---|---|---|
| `["cat", "dog", "bird"]` | `None` | No entry contains another one. |
| `["ab", "xaby", "zab"]` | `"xaby"` | `"zab"` also works, but `"xaby"` comes first in the list. |
| `["ace", "abcde"]` | `None` | The letters of `"ace"` are not consecutive in `"abcde"`. |
| `["ab", "ab"]` | `"ab"` | The two entries are at different positions. |

## Constraints

The source gives no limits. These are my choices for practice.

- The list has 0 to 100,000 entries.
- All entries together have at most 1,000,000 characters.
- An entry may be empty, and it may hold any Unicode characters.

## Variants

1. **Return the pair (the source mentions this output):** Return the two indices `(outer, inner)`, where `words[outer]` contains `words[inner]`. Write `find_containing_pair(words)`. The source example gives `(0, 1)`.
2. **Any shared substring (the source warns about this reading):** Two entries may match when they only have a common substring. Any common character would satisfy that rule, so I add a minimum length. Return indices `(i, j)` of two entries that share a substring of at least `min_length` characters. Write `find_pair_sharing_substring(words, min_length)`. For `["planet", "cranky", "lantern"]`, length 2 gives `(0, 1)`, length 3 gives `(0, 2)`, and length 4 gives `None`.
3. **Benchmark framing (from the source):** You receive a working simple solution and a benchmark harness. You propose optimizations, implement each one, and run them in the harness. My small version of the harness is `compare_approaches(approaches, words, repeats)`. It returns the answer, the best time and the peak memory of each approach. The container that some reports use in this framing has its own entry, m035.
4. **All entries (mine):** Return every entry that contains another one, in list order. Write `find_all_containing_strings(words)`. For example, `["mass", "as", "hero", "superhero"]` gives `["mass", "superhero"]`.

## Follow-ups

1. From the source: two of your improved versions run at about the same speed in the benchmark, and one uses more memory. Which one do you choose, and why?
2. From the source: explain in about 30 seconds per approach why it is correct and what time and space it takes.
3. Mine: what changes if equal strings must not count as containing each other?
4. Mine: what changes if the strings arrive one at a time and you must answer after each one?
5. Mine: what is the longest substring that any two entries share?

## Assumptions

- **Source coverage:** One source describes the question in short notes, and two others give only a summary. No original function signature was visible, so the names here are mine.
- **Meaning of the match:** One whole entry must sit inside another entry. The source example points to this reading. Variant 2 covers the other reading.
- **Which answer:** The source accepts any valid entry. I return the first one in list order, so that every approach can be tested against the same value.
- **Tie rule for pairs:** `find_containing_pair` picks the smallest `outer`, and then the smallest `inner` for it. `find_pair_sharing_substring` picks the smallest `j`, and then the smallest `i`, with `i < j`.
- **No match:** The functions return `None`, and `find_all_containing_strings` returns an empty list.
- **Equal strings:** Two equal strings at different positions contain each other. An entry never matches itself at its own position.
- **Empty string:** The empty string is inside every string. `["", "a"]` gives `"a"`, `["", ""]` gives `""`, and `[""]` gives `None`.
- **Shared substring length:** `min_length` must be at least 1, and a smaller value raises `ValueError`. A common substring of exactly `min_length` characters counts.
- **Character comparison:** Python characters are compared exactly, so upper and lower case differ. No alphabet is assumed.
- **Benchmark harness:** `repeats` must be at least 1. The harness raises `ValueError` for a smaller value, and also when two approaches return different answers.
