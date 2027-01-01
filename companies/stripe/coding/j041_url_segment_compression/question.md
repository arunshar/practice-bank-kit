# j041: URL or path segment compression

**Metadata:** coding | topic arrays, hashing and prefix sums | roles: SWE | level: untagged | round: onsite coding, 60 minutes | reported month: Apr 2026 (last asked 3 Apr 2026), also counted in Q1 2026 | mentions: 1 (a single report) | difficulty: medium

**Source:** a reported Stripe interview (Apr 2026). The two functions, both rules, Examples 1 to 4 and the streaming follow-up come from the source. Examples 5 to 8, Variants 2 and 3 and the other follow-ups are mine.

## Problem

You get a string that looks like a URL or a path. The character `/` splits it into **major parts**. Inside a major part, the character `.` splits the text into **minor parts**.

**Part 1, compress every minor part:** Keep the first character, write the number of characters between the first and the last in decimal, and keep the last character. A minor part of length $L \ge 2$ becomes its first character, the number $L - 2$ and its last character. For example, `erfgsh` becomes `e4h`, and `ab` becomes `a0b`. Every `/` and every `.` stays in place.

```python
def compress(s: str) -> str
```

**Part 2, cap the minor parts:** You also get an integer `m` of at least 1. After this step, no major part may hold more than `m` minor parts.

- A major part with at most `m` minor parts gives the same result as in Part 1.
- A major part with more than `m` minor parts keeps its first `m - 1` compressed minor parts. All of the remaining minor parts become one part. Join their **original** characters without the dots, and apply the Part 1 rule once to the joined text.

```python
def compress_bounded(s: str, m: int) -> str
```

**Part 3:** A third part exists, but the source does not describe it. Interviewers often tell candidates to skip it and to write tests or clean up the code. The source says that two parts done cleanly go over well.

## Examples

Examples 1 to 4 come from the source, and they use the input `abcd/erfgsh/google.com.abc`. The others are mine.

| # | call | result | why |
|---|---|---|---|
| 1 | `compress(s)` | `a2d/e4h/g4e.c1m.a1c` | each minor part is compressed |
| 2 | `compress_bounded(s, 2)` | `a2d/e4h/g4e.c4c` | `com` and `abc` join into `comabc` |
| 3 | `compress_bounded(s, 1)` | `a2d/e4h/g10c` | `googlecomabc` has 12 characters |
| 4 | `compress_bounded(s, 5)` | `a2d/e4h/g4e.c1m.a1c` | no major part is over the cap |
| 5 | `compress("a/ab/abc/abcd")` | `a/a0b/a1c/a2d` | a single character stays as it is |
| 6 | `compress("/api//v1/")` | `/a1i//v01/` | empty parts stay empty |
| 7 | `compress("")` | the empty string | there is nothing to compress |
| 8 | `compress_bounded("aa.bb.cc", 2)` | `a0a.b2c` | `bb` and `cc` join into `bbcc` |

## Constraints

The source gives no limits. These are my choices.

- The string has up to $10^6$ characters, and it may be empty.
- Any character may appear. Only `/` and `.` have a special meaning.
- `m` may be larger than the number of minor parts.

## Variants

**Variant 1, input that arrives one character at a time (from the source):** The string is too large to hold in memory. You get an iterable of single characters. Yield pieces of text that join into the Part 1 result, or into the Part 2 result when `m` is given. Use one pass and a constant amount of working state. Output for a finished part must be available before the rest of the input is read.

```python
def compress_stream(characters: Iterable[str], m: Optional[int] = None) -> Iterator[str]
```

**Variant 2, a limit on the output length (the bank's own):** You get `max_length`. Return the Part 2 result for the largest `m` whose result has at most `max_length` characters. Return `None` when even `m = 1` gives a result that is too long. A negative or non-integer `max_length` raises `ValueError`.

```python
def compress_to_length(s: str, max_length: int) -> Optional[str]
```

With the source input, a limit of 19 or more gives the result of Example 1. Limits 15 to 18 give Example 2, limits 12 to 14 give Example 3, and a limit of 11 gives `None`.

**Variant 3, no zero counts (the bank's own):** This is an earlier rule from this bank. A minor part of one or two characters stays unchanged, so `ab` stays `ab`. Everything else follows Parts 1 and 2.

```python
def compress_without_zero(s: str, m: Optional[int] = None) -> str
```

**A minor part of one character:** The source assumes that it does not occur, and it lists three ways to treat it if it does. Write a helper for one part that supports all three.

```python
def compress_word(word: str, single: str = "keep") -> str
```

With `single="keep"`, the word `c` stays `c`. With `single="zero"`, it becomes `c0c`. With `single="reject"`, it raises `ValueError`.

## Follow-ups

The source asks for the streaming version, which is Variant 1. The others are mine.

1. Which of the three choices for a one-character part would you pick, and why?
2. Can the original string be recovered from the compressed one?
3. Two different strings can give the same result. How would you find them and still give each string its own short form?
4. What changes if you compress first and join the compressed parts afterwards?
5. What changes if the dropped dots should be included in the count?
6. How would you handle a full URL with a scheme, a port, a query string and percent escapes?
7. Which tests would you write in the time that is left after Part 2?

## Assumptions

1. **One character:** `compress`, `compress_bounded` and `compress_stream` keep a part of one character as it is.
2. **Empty parts:** The source assumes that they do not occur. Here leading, trailing and doubled separators are kept, and an empty part stays empty. An empty minor part counts toward the cap, so `a..b` has 3 minor parts.
3. **Joined part:** The dots between the joined parts are dropped and are not counted. A joined part of one character stays as it is, and so does an empty one.
4. **At the cap:** A major part with exactly `m` minor parts does not change in the joining step.
5. **Cap per major part:** The cap applies to each major part on its own. It does not limit the total over the string.
6. **Characters:** One character is one Python string element, which is a Unicode code point. Case is kept, and digits in the input get no special treatment.
7. **No URL parsing:** `scheme://a.com` is plain text here. Its first major part is `scheme:`, and the next one is empty.
8. **Bad arguments:** An `m` that is not an integer of at least 1 raises `ValueError`, and `True` counts as a bad value. In Variants 1 and 3, `None` means that there is no cap. `compress_word` raises `ValueError` when its input holds `/` or `.`, or when `single` has another value.
9. **Limit touching:** In Variant 2, a result of exactly `max_length` characters fits. When several values of `m` change nothing, they give the same string, so the result is still unique.
10. **Stream items:** Each item of the iterable in Variant 1 must be a string of length 1. Any other item raises `ValueError`. The function is a generator, so an error appears when the caller reads from it.
