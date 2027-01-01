# u130: Letter order of an unknown alphabet

**Metadata:** kind: coding | topic: graph traversal, topological order and union-find | roles: SWE | level: not tagged, but the titles of related reports name senior and L5a roles | round: phone screen and onsite coding, 60 minutes | reported month: Mar 2026 (last asked 2026-03-04) | mentions: 3 | difficulty: hard | listed frequency: low

**Source:** a reported Uber interview (Mar 2026). The full question page was available, with the signatures, the limits, one follow-up and one variant. It says that the problem repeats a well-known public practice problem word for word. Parts of the answer are reused from the ByteDance bank (b017), which has the same base problem.

## Problem

You receive a list of words from a language that uses the letters `a` to `z` in an unfamiliar order. Somebody has already sorted the list by that language's own dictionary order. You do not know the order of the letters, and the word list is your only evidence.

Return a string that holds every letter of the input exactly once, in an order that is consistent with the sorted list. Any consistent order is accepted when more than one exists. Return the empty string when no letter order can explain the list.

```python
def alien_order(words: list[str]) -> str: ...
```

The language compares two words `s` and `t` as follows:

- At the first position where they differ, the word with the earlier letter comes first.
- If they do not differ and `s` is shorter, `s` comes first, because it is a strict prefix of `t`.

## Examples

Example 4 uses data from the source. The other examples are mine.

| # | `words` | Answer | Reason |
|---|---|---|---|
| 1 | `["mq", "md", "qd", "qk", "dm", "kk"]` | `"mqdk"` | The pairs give q < d, m < q, d < k, q < d and d < k. Only one order fits. |
| 2 | `["gt", "gtoo", "p"]` | any order of g, t, o, p with g before p, such as `"gtpo"` | The letters t and o have no constraint, and they must still appear. |
| 3 | `["rs", "rt", "rs"]` | `""` | The pairs demand s < t and t < s. |
| 4 | `["abc", "ab"]` | `""` | A longer word stands before its own prefix. |
| 5 | `["c", "c"]` | `"c"` | Equal neighbors are allowed. |
| 6 | `["hi"]` | `"hi"` or `"ih"` | One word gives no constraint. |

## Constraints

These limits come from the source.

- `1 <= len(words) <= 100`
- `1 <= len(words[i]) <= 100`, so the source has no empty word.
- All letters are lowercase, from `a` to `z`.

## Variants

Variant 1 comes from the source. The source's preparation notes ask for variant 2. I added the other four for practice.

1. **Check a known order (source):** The order of the alphabet is now given, and you only check whether the words are sorted under it. Some senior phone screens ask this first as a warm-up and then ask the base problem. In the source, `order` has 26 characters and holds every lowercase letter once. There are 1 to 100 words, and each word has 1 to 20 letters. For example, `["apple", "app"]` is not sorted under any order.

   ```python
   def is_alien_sorted(words: list[str], order: str) -> bool: ...
   ```

2. **A second method (source preparation):** Have two different methods for the base problem ready. Write the other one as `alien_order_alternative(words)`.
3. **Smallest order (bank):** `smallest_order(words)` returns the valid order that is smallest by character code, or the empty string on failure.
4. **Number of answers (bank):** `order_status(words)` returns `"none"`, `"unique"` or `"many"`.
5. **Explain the failure (bank):** `find_conflict(words)` returns `None` when a valid order exists. It returns `("prefix", [longer, shorter])` for the first word that stands directly before its own prefix. Otherwise it returns `("cycle", letters)`, where each letter must come before the next one and the last must come before the first.
6. **Separate failure value (bank):** `find_order(words)` works like `alien_order`, but it returns `None` on failure. An input without letters then returns `""` without any confusion.

## Follow-ups

The first follow-up comes from the source, which calls it common. The others are mine.

1. What do you do with a letter that no constraint mentions?
2. Which pairs of words does your code read, and how far into each pair? Why is that enough?
3. The words arrive as a stream that does not fit in memory. What do you keep?
4. The list has billions of words on many machines. How do you split the work?
5. New words are appended at the end, and you must report the first word that breaks consistency. How do you do that?
6. A few rows are in the wrong place because of dirty data. Can you still recover an order?

## Assumptions

- **No letters:** The source rules out empty inputs and empty words. This bank accepts `[]`, `[""]` and `["", ""]`. The answer is `""`, and `order_status` returns `"unique"` because the empty order is the only one.
- **Ties between orders:** The base problem accepts any valid order. The variant `smallest_order` breaks ties by code point.
- **Equal words:** Equal neighbors are valid and give no constraint.
- **Zero-length words:** The empty word is a prefix of every word, so `["", "a"]` is valid and `["a", ""]` is invalid.
- **Alphabet:** The code accepts any character as a letter, so it does not reject input outside `a` to `z`. A letter is one Python character (one code point), and upper and lower case differ.
- **Size limits:** The code does not enforce the upper limits on the number and the length of the words.
- **Two conflicts at once:** `find_conflict` reports the prefix conflict before any cycle.
- **Bad input:** A `words` argument that is itself one string, or a word that is not a string, raises `ValueError`. The whole list is checked, even after a conflict was found.
- **Known order:** `is_alien_sorted` raises `ValueError` when `order` repeats a letter or lacks a letter that some word uses. It raises the error even when the words are also not sorted. Extra letters in `order` are allowed, and `order` may have fewer than 26 letters.
