# a124: Valid Palindrome

**Metadata:** kind: coding | topic: two pointers and sliding window | roles: untagged | level: untagged | round: untagged | reported month: untagged | mentions: 1 (a default count) | difficulty: untagged

**Source:** a reported Amazon interview (undated). Only the title was available. The statement below follows the standard form of this well-known problem, and the source does not confirm any detail of it.

## Problem

You receive a string `text`. Look only at its letters and digits, and skip everything else, such as spaces and punctuation. Treat an uppercase letter and its lowercase form as the same character.

Return `True` when the characters that remain read the same from left to right and from right to left. Return `False` otherwise. If no characters remain, return `True`.

Write this function:

```text
is_palindrome(text: str) -> bool
```

## Examples

The source shows no examples. All of these are mine.

| `text` | Characters that count | Result |
|---|---|---|
| `"Was it a car or a cat I saw?"` | `wasitacaroracatisaw` | `True` |
| `"Pack my bag"` | `packmybag` | `False` |
| `"1a2, A1"` | `1a2a1` | `True` |
| `"0P"` | `0p` | `False` |
| `" .,!"` | none | `True` |
| `""` | none | `True` |

## Constraints

The source gives no limits. These are my working limits:

- The length of `text` is between 0 and 200,000 characters.
- In the base problem, letters are `A` to `Z` and `a` to `z`, and digits are `0` to `9`.
- The function only reads the input. It returns a Boolean and has no other effect.

## Variants

The source shows no variants. These two are mine, and both are common extensions of the problem.

1. **One removal allowed:** Write `is_palindrome_with_one_removal(text: str) -> bool`. The same characters count as in the base problem. Return `True` when they form a palindrome after you remove at most one of them. For example, `"Abc, a"` gives `True`, because removing `b` leaves `aca`. The text `"abcd"` gives `False`.
2. **International text:** Write `is_palindrome_unicode(text: str) -> bool`. Letters and digits of every script now count. For example, `"А роза упала на лапу Азора"` gives `True`, and `"été"` gives `True` whether each accent is stored inside its letter or as a separate mark.

## Follow-ups

The source shows no follow-ups. These are mine, and an interviewer could reasonably ask them.

1. How much extra memory does your solution use, and can you reduce it?
2. What changes if the text arrives as a stream that you can read only once?
3. What changes if the text is a huge file on disk?
4. What changes if up to $k$ characters can be removed?
5. How would you test this function?

## Assumptions

- **Letters and digits:** The base problem and the first variant count only the 62 ASCII letters and digits. An accented letter, a non-ASCII digit and an underscore are all skipped.
- **Order of the two rules:** A character is first checked against the 62, and only then is its case ignored. The Kelvin sign (U+212A) is therefore skipped, even though Python lowercases it to `k`.
- **Empty result:** Text with no counted characters is a palindrome.
- **Single character:** One counted character is a palindrome.
- **Middle character:** With an odd count, the middle character has no partner and cannot break the palindrome.
- **At most one removal:** Zero removals are allowed, so every base palindrome also passes the first variant. Removing a skipped character has no effect.
- **International text:** A character counts when Python's `str.isalnum` accepts it. Case is ignored with full Unicode case folding, so `ß` matches `ss`. The composed and decomposed spellings of one accented letter are equal. A mark that has no composed form with its letter is skipped, which also drops some vowel signs in Indic scripts.
- **Accents and digits:** In the second variant, `é` and `e` are different letters. Digits of two scripts are different characters, even when they stand for the same number.
- **Wrong type:** Every function raises `TypeError` when `text` is not a string.
