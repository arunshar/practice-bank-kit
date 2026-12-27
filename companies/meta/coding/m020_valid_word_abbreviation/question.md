# m020: Check whether an abbreviation matches a word

**Metadata:** kind coding | topic two pointers and sliding window | difficulty easy | roles SWE | level E6 | round phone screen (second question in one report, first in another) | reported Sep 2026 and Oct 2026 | mentions 3

**Source:** a reported Meta interview (Sep 2026 and Oct 2026). One October report has a full statement with three examples. It gave no hint and no test cases. The trend guide counts three mentions, and it gives only a title, a problem number (LeetCode 408) and keywords. It ranks the problem seventh among its top topics and calls it new, because all three mentions fall in September and October.

## Problem

You can shorten a word by picking some pieces of it and writing the length of each piece in place of its letters. The pieces cannot be empty, and they cannot overlap. For example, you can shorten `planet` to `p4t`, because four letters sit between `p` and `t`.

You receive a word and a candidate short form `abbr`. Write `valid_word_abbreviation(word, abbr)`, which returns `True` when `abbr` is a correct short form of the whole word and `False` otherwise. These rules apply:

- Digits that stand next to each other form one decimal number. `12` means twelve letters. It does not mean one letter and then two letters.
- A number is positive and never starts with `0`.
- Every letter in `abbr` must equal the letter at the matching position in the word.
- The short form must account for every letter of the word, with none missing and none left over.

The report also gives a program format. The input is one JSON object with the keys `word` and `abbr`, and the output is the JSON value `true` or `false`. Write `solve_json(text)` for that format. It takes the input text and returns the output text.

## Examples

The first three examples come from the source. The others are mine.

| `word` | `abbr` | Result | Reason |
|---|---|---|---|
| `internationalization` | `i12iz4n` | `True` | 1 + 12 + 2 + 4 + 1 covers all 20 letters, and the kept letters match. |
| `apple` | `a2e` | `False` | After `a` and two letters, the next letter is `l`, and it is not `e`. |
| `apple` | `5` | `True` | One number may cover the whole word. |
| `apple` | `a04` | `False` | The number starts with `0`. |
| `apple` | `a3` | `False` | The last letter is not covered. |
| `apple` | `a5` | `False` | The number runs past the end of the word. |
| `apple` | `apple` | `True` | Replacing nothing is allowed. |

For the program format, the source shows the input `{"word":"apple","abbr":"5"}`. By the third example, its output is `true`.

## Constraints

- $1 \le |word| \le 20$ and $1 \le |abbr| \le 10$.
- `word` holds lowercase English letters only.
- `abbr` holds lowercase English letters and digits only.

## Variants

The source shows no variants. These two are mine, and they are common next steps for this problem.

1. **List every short form:** Write `all_abbreviations(word)`, which returns every valid short form of `word` in sorted order without repeats. For `ab`, the result is `["1b", "2", "a1", "ab"]`.
2. **One short form, many words:** Write `words_matching(words, abbr)`, which returns the words that `abbr` can stand for. It keeps the input order and any repeated words. For `["apple", "ample", "maple", "angle"]` and `a3e`, the result is `["apple", "ample", "angle"]`.

## Follow-ups

The source shows no follow-ups to this problem. In the full report, the first question of the screen was the shortest unique prefix problem (m023). Another E6 screen asked this problem first and then moved to a rolling event counter (m024). These follow-ups are mine.

1. What happens if `abbr` can be very long, for example a run of 100,000 digits?
2. What changes if `abbr` arrives one character at a time?
3. What changes if the word itself may contain digits?
4. How would you find the shortest short form of a word that no other word in a dictionary shares?
5. Which tests would you run by hand before you say that the code is finished?

## Assumptions

- **Neighboring pieces:** Two replaced pieces that touch cannot be written as two numbers, because their digits would join. `11` always means eleven.
- **Zero:** `0` alone is invalid, and so is any number that starts with `0`. A zero inside a number, as in `10`, is fine.
- **Exact end:** A number may end exactly at the end of the word. A number that goes even one letter further makes the answer `False`.
- **Empty strings:** The constraints exclude them. The code still gives the natural answer: an empty `abbr` matches only an empty word.
- **Which characters are digits:** Only the ten ASCII digits `0` to `9` form numbers. Any other character in `abbr` is compared as it is, so case matters.
- **Digits in the word:** The constraints exclude them. In the base function a digit in `abbr` always belongs to a number, so it never matches a digit in the word. `all_abbreviations` raises `ValueError` for such a word, because its results would be ambiguous.
- **Bad program input:** `solve_json` raises `ValueError` when the text is not a JSON object with string values for both keys. It ignores extra keys. Text that is nested too deeply for the JSON parser also raises `ValueError`.
- **Size of the list:** `all_abbreviations` is for short words only, because a word of $n$ letters has $2^n$ short forms.
