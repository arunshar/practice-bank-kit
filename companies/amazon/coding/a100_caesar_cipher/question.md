# a100: Caesar cipher that keeps letter case

**Kind:** coding | **Topic:** arrays, hashing and prefix sums | **Roles:** Software Engineer | **Level:** not given | **Round:** onsite coding | **Reported month:** not given | **Difficulty:** easy | **Mentions:** 1

**Source:** a reported Amazon interview (month not given). Only a two-line summary was available, and its last sentence was incomplete. The function names, the examples and the limits are mine.

## Problem

You get a string `text` and an integer `shift`. Return a new string in which every English letter has moved `shift` places forward in the alphabet.

The capital letters `A` to `Z` form one circle, and the small letters `a` to `z` form another. A letter that moves past the end of its circle continues from the start of the same circle, so a capital letter stays a capital letter and a small letter stays small. Digits, symbols and every other character that is not a letter stay as they are.

Write `caesar_shift(text, shift)`.

## Examples

The source shows no examples. All of these are mine.

| Text | Shift | Output |
|---|---|---|
| `Hello, World!` | 3 | `Khoor, Zruog!` |
| `xyz XYZ` | 3 | `abc ABC` |
| `abc` | -1 | `zab` |
| `Route 66` | 29 | `Urxwh 66` |
| `Az` | 26 | `Az` |
| (empty string) | 5 | (empty string) |

## Constraints

- The source gives no limits, apart from a follow-up about strings with thousands of characters.
- The bank uses $0 \le n \le 10^6$, where $n$ is the length of the text.
- The shift is any integer. It may be zero, negative, or far larger than 26.

## Variants

The source shows no variants. This one is mine.

1. **Undo the shift:** Given the shifted text and the same `shift`, return the original text. The bank's name is `caesar_unshift(text, shift)`.

## Follow-ups

1. **Long strings:** The text now has thousands of characters or more. Discuss what the `% 26` on each character costs, and what you would change. The source ends in the middle of this follow-up, so the rest of its wording is unknown. The bank's name for the version meant for long text is `caesar_shift_long(text, shift)`, and it returns the same result as `caesar_shift`.
2. **Text that does not fit in memory:** The text arrives as a series of pieces. Produce the shifted pieces one by one. This follow-up is mine. The bank's name is `caesar_shift_chunks(chunks, shift)`.
3. **Other alphabets:** What changes if the text has letters such as `é` or Greek letters? This follow-up is mine, and it needs no code.
4. **Security:** Would you use this to protect customer data? This follow-up is mine, and it needs no code.

## Assumptions

- **Letters:** A letter means one of the 52 ASCII letters, because the source names A-Z and a-z. Every other character stays unchanged, including `é`, `ß`, Greek letters and full-width letters.
- **Direction:** A positive shift moves forward, so `a` with shift 1 becomes `b`. A negative shift moves backward, so `a` with shift -1 becomes `z`.
- **Wrap rule:** `z` with shift 1 becomes `a`, and `Z` with shift 1 becomes `A`. A shift of 25 takes `a` exactly to `z` without wrapping.
- **Full turns:** A shift of 0 or of any multiple of 26 returns text equal to the input.
- **Invalid shift:** A shift that is not an int raises `ValueError`. A bool is also rejected.
- **Text type:** The caller passes a Python string, and the function does not check this.
- **Empty text:** An empty string returns an empty string. An invalid shift still raises `ValueError`.
- **Pieces:** `caesar_shift_chunks` yields one output piece for each input piece, in the same order, and an empty piece stays empty. It checks the shift when it is called, before anyone asks for the first piece. It reads an input piece only when the matching output piece is requested.
