# m076: Top N frequent words in a file

**Metadata:** kind coding | topic heaps, top-k, intervals and sweep line | difficulty medium | roles Production Engineer, Infra Eng | level not stated | round phone screen and onsite coding | reported Aug 2026 | mentions 1

**Source:** a reported Meta interview (Aug 2026). Only a one-line mention was available. The source for the dinosaur speed question (m018) names this problem as its usual partner in Production Engineer phone screens. The rounds and month above come from that source. Its text names Production Engineer, and its role tags are Infra Eng and Perf Eng. The source gives no statement, examples, limits, variants or follow-ups, so the details below are my standard version of the problem.

## Problem

You get the path of a text file and a number `n`. Find the `n` words that appear most often in the file, and report how many times each one appears.

Write `top_words_in_file(path, n)`:

- A word is a run of letters and digits. Uppercase and lowercase forms count as the same word, and the result shows the lowercase form.
- A straight apostrophe stays in the word when it has a letter or digit on both sides, as in `don't`. Every other character separates words.
- Return a list of `(word, count)` tuples with the largest count first. Words with equal counts go in alphabetical order.
- When the file has fewer than `n` different words, return all of them.

## Examples

The source has no examples, so all of these are mine. `\n` marks a line break.

| File content | `n` | Result |
|---|---|---|
| `The cat saw the dog.\nThe dog ran.` | 2 | `("the", 3), ("dog", 2)` |
| `b a c b a` | 2 | `("a", 2), ("b", 2)` |
| `pear fig pear kiwi` | 2 | `("pear", 2), ("fig", 1)` |
| `Don't stop, don't! 'Stop'` | 5 | `("don't", 2), ("stop", 2)` |
| `error_404 error-404` | 3 | `("404", 2), ("error", 2)` |
| an empty file | 3 | no words |

In the third row, `fig` and `kiwi` tie for the last place, and `fig` comes first in the alphabet.

## Constraints

- The source gives no limits. I use a file of up to about 1 GB as a working size, so do not load the whole file at once.
- In the base problem, the different words and their counts fit in memory.
- The base problem may assume that each line fits in memory.

## Variants

All three are mine.

1. **Ignored words:** Write `top_words_except(path, n, ignored)`. It gives the same result as the base function after every word in `ignored` is removed from the file.
2. **Text in pieces:** Write `top_words_in_chunks(chunks, n)`. The text arrives as a series of strings, and a cut can fall in the middle of a word. For the pieces `["to", "day to", " day"]` and `n = 3`, the result is `("day", 1), ("to", 1), ("today", 1)`. This also covers a file that is one very long line.
3. **Too many different words:** Write `top_words_in_large_file(path, n, parts)`. The different words no longer fit in memory together, but the disk has room. The function may use up to `parts` temporary files, and it must remove them at the end. The answer must still be exact.

## Follow-ups

All of these are mine.

1. How would you do this with standard Linux commands?
2. The text is spread over 1,000 machines. How do you get the exact top `n`?
3. The words arrive as a live stream that never ends, and memory is fixed. What can you promise?
4. How would you use several cores on one machine?
5. What breaks when the text is not English?
6. What would you change if every word that ties with the last place had to be returned?

## Assumptions

- **Characters:** Letters and digits are the characters for which Python's `str.isalnum` is true, so `café` is one word. An underscore and a hyphen both separate words.
- **Apostrophes:** Only the straight apostrophe `'` can join. An apostrophe at the edge of a word is dropped, and two in a row separate words. A curly apostrophe always separates.
- **Case:** Words are lowercased with `str.lower`.
- **Tie order:** Alphabetical order means Python's string order, which compares code points. Digits come before letters.
- **Cut at the last place:** The result never has more than `n` words, even when more words tie with the last one.
- **Line breaks:** A line break ends a word, even after a hyphen.
- **Value of `n`:** `n` must be an `int` of zero or more, and `True` and `False` do not count. Anything else raises `ValueError`. When `n` is 0, the result is empty.
- **Encoding:** The file is UTF-8. A byte sequence that is not valid UTF-8 raises `UnicodeDecodeError`, because a silent repair could change words.
- **Missing file:** The normal `FileNotFoundError` reaches the caller, even when `n` is 0.
- **Ignored words:** `ignored` is a collection of strings, and case does not matter. Each entry must be exactly one word under the rules above. A bare string or an invalid entry raises `ValueError`.
- **Pieces:** Empty pieces are allowed. The end of one piece does not end a word, but the end of the last piece does. A piece that is not a string raises `ValueError`.
- **Value of `parts`:** `parts` must be an `int` of at least 1, with the same rule for `True` and `False`.
