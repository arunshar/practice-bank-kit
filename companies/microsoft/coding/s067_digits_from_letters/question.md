# s067: Rebuild sorted digits from the letters of number words

**Kind:** coding | **Topic:** arrays, hashing and prefix sums | **Roles:** Software Engineer | **Level:** untagged | **Round:** onsite round 1 | **Reported month:** Sep 2026 | **Mentions:** 1 | **Difficulty:** untagged

**Source:** a reported Microsoft interview (Sep 2026). The report gives a full statement, three examples and one follow-up. Its hidden test cases were not available. A trend table lists the same question by title only, as a discussion about strings and counting. In the reported round, the candidate first talked through the design of their most complex project.

## Problem

Ten English words stand for the ten digits: `zero`, `one`, `two`, `three`, `four`, `five`, `six`, `seven`, `eight` and `nine`.

Someone picked some of these words, with repeats allowed, joined them together and then mixed up all the letters. You receive only the resulting string `s`.

Write `digits_from_letters(s)`. It returns the digits of the chosen words as one string, sorted from smallest to largest. A word that was chosen three times gives its digit three times.

## Examples

The first three come from the source. The last three were written for this bank.

| `s` | Result | Origin |
|---|---|---|
| `owoztneoer` | `012` | source |
| `fviefuro` | `45` | source |
| `zerozero` | `00` | source |
| `nnei` | `9` | bank |
| `ninesevenone` | `179` | bank |
| `zeroonetwothreefourfivesixseveneightnine` | `0123456789` | bank |

## Constraints

- The length of `s` is from 1 to $10^5$.
- `s` holds only lowercase English letters.
- The source guarantees that `s` can be built from the ten words.
- The target running time is $O(|s|)$.

## Variants

1. **Unmixed or interleaved words (source):** The candidate's own account describes a string of joined digit words, with repeats, where several numbers may be interleaved. The output is still in ascending order.
2. **Client vocabulary (source follow-up, signature written for this bank):** `decode_with_words(letters, words)` does the same job when `words` maps each client word to a digit.
3. **Find a bad vocabulary (written for this bank):** `find_conflict(words)` returns two different digit strings whose words have exactly the same letters, or `None` when no such pair exists.
4. **List every reading (written for this bank):** `all_decodings(letters, words)` returns every sorted digit string that fits the letters.

## Follow-ups

The first one comes from the source, which shows no answer to it. The rest were written for this bank.

1. Does your method still work when a client supplies arbitrary words for the digits 0 to 9?
2. Can you tell a client, when they register a vocabulary, whether every input will have one answer?
3. What happens when the guarantee is broken and `s` cannot be built from the words?
4. Can you recover the original order of the digits?
5. How would you handle a stream of letters that is too large for memory?

## Assumptions

The source leaves these points open. This bank fixes them as follows.

- **Invalid input:** The functions check the guarantee. They raise `ValueError` when the letters cannot be built from the words.
- **Empty input:** The empty string means that no word was chosen, so the result is the empty string. The source starts at length 1.
- **Case and other characters:** Matching is exact. An uppercase letter, a space or a digit in `s` raises `ValueError` in the base problem.
- **Repeats:** Equal digits stay side by side in the output, so there is no tie to break.
- **Client words:** A vocabulary holds 1 to 10 words. Each word is a non-empty string of any characters, and two words that differ only in case are different words.
- **Client digits:** Each digit is an integer from 0 to 9, and no two words share a digit. Anything else raises `ValueError`. Some digits may have no word.
- **Ambiguous vocabulary:** `decode_with_words` raises `ValueError` when `find_conflict` finds a pair, even if the given letters happen to have one reading.
- **Conflict pair:** Any valid pair is accepted. Both strings are sorted by digit, and the smaller string comes first.
- **All readings:** `all_decodings` returns its strings in dictionary order, and the list is empty when nothing fits. It is meant for short inputs.
