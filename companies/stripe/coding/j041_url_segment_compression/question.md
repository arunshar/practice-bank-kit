# j041: URL or path segment compression

**Metadata:** coding | topic arrays, hashing and prefix sums | roles: SWE | level: untagged | round: onsite coding, 60 minutes | reported month: untagged, counted in Q1 2026 | mentions: 1 | difficulty: medium

**Source:** a reported Stripe interview (counted in Q1 2026). Only a two-sentence summary was available. The source gives the count that replaces the inner characters, the two separators, and a Part 2 that caps the number of minor segments. A separate trend report adds the keywords "major/minor parts" and "length limit". The signatures, the exact rules, Variants 1 and 2 and all of the examples below are mine.

## Problem

You get a string that looks like a URL or a path. The character `/` splits it into **major segments**. Inside a major segment, the character `.` splits the text into **minor segments**.

**Part 1, compress every minor segment:** Replace the inner characters of each minor segment with their count. Keep the first character, write the number of characters between the first and the last in decimal, and keep the last character. For example, `invoices` becomes `i6s`. A segment with no inner characters stays as it is. Every `/` and every `.` stays in place.

```python
def compress_segment(segment: str) -> str
def compress_path(path: str) -> str
```

`compress_segment` handles one piece of text that holds no separator. `compress_path` handles the whole string.

**Part 2, cap the minor segments:** You also get an integer `max_minor`. After this step, no major segment may hold more than `max_minor` minor segments.

- A major segment that is within the cap is compressed as in Part 1.
- A major segment that is over the cap keeps its first `max_minor - 1` minor segments. All of the remaining minor segments are joined into one, and the dots between them are dropped.
- The joining happens first. Every minor segment that results is then compressed as in Part 1.

```python
def compress_path_capped(path: str, max_minor: int) -> str
```

A `max_minor` that is not an integer of at least 1 raises `ValueError`.

## Examples

The source shows no examples, so all of these are mine. The first four rows share one path.

| # | call | input | result |
|---|---|---|---|
| 1 | Part 1 | `docs.example.org/billing/invoices/draft.v2.final` | `d2s.e5e.o1g/b5g/i6s/d3t.v2.f3l` |
| 2 | Part 2, cap 3 | the same path | `d2s.e5e.o1g/b5g/i6s/d3t.v2.f3l` |
| 3 | Part 2, cap 2 | the same path | `d2s.e8g/b5g/i6s/d3t.v5l` |
| 4 | Part 2, cap 1 | the same path | `d12g/b5g/i6s/d10l` |
| 5 | Part 1 | `a/ab/abc/abcd` | `a/ab/a1c/a2d` |
| 6 | Part 1 | `/api//v1/` | `/a1i//v1/` |
| 7 | Part 1 | the empty string | the empty string |
| 8 | Part 2, cap 2 | `x.y.z/k` | `x.yz/k` |

In row 3, `example` and `org` join into `exampleorg`. It has 10 characters, so 8 of them are inner characters. In row 8, the joined segment `yz` has no inner characters.

## Constraints

The source gives no limits. These are my choices.

- The path has up to $10^6$ characters, and it may be empty.
- Any character may appear. Only `/` and `.` have a special meaning.
- `max_minor` is at least 1 and may be larger than the number of minor segments.

## Variants

The source names only Part 2. Both variants below are mine.

**Variant 1, a limit on the output length:** The trend report's keyword "length limit" may mean the cap in Part 2, or it may mean a limit on the result. This variant practices the second reading. You get `max_length`. Return the Part 2 result for the largest cap whose result has at most `max_length` characters. Return `None` when even a cap of 1 gives a result that is too long. A negative or non-integer `max_length` raises `ValueError`.

```python
def compress_to_length(path: str, max_length: int) -> Optional[str]
```

With the path of row 1, a limit of 30 gives the row 1 result, limits 23 to 29 give the row 3 result, limits 17 to 22 give the row 4 result, and a limit of 16 gives `None`.

**Variant 2, input that arrives one character at a time:** The path is too large to hold in memory. You get an iterable of single characters. Yield pieces of text that join into the Part 1 result. Output for a finished segment must be available before the rest of the input is read.

```python
def compress_stream(characters: Iterable[str]) -> Iterator[str]
```

## Follow-ups

The source lists none, so these are mine.

1. Can the original path be recovered from the compressed one?
2. Two different paths can give the same result. How would you find them and still give each path its own short form?
3. The cap is applied before the compression. What changes if you compress first and join afterwards?
4. What changes if the dropped dots should be included in the count?
5. How would you handle a full URL with a scheme, a port, a query string and percent escapes?
6. Which tests would you write first in the interview?

## Assumptions

1. **Short segments:** A segment of 0, 1 or 2 characters has no inner characters, so it stays as it is. We never write a count of 0, so `ab` does not become `a0b`.
2. **Length 3:** A segment of 3 characters becomes a string of the same length, so `abc` becomes `a1c`. We apply the rule even though nothing is saved.
3. **Empty segments:** Leading, trailing and doubled separators are kept. An empty minor segment counts toward the cap, so `a..b` has 3 minor segments.
4. **Joining in Part 2:** The dots between the joined segments are dropped and are not counted. The source does not say how the extra segments merge, so ask about this first.
5. **At the cap:** A major segment with exactly `max_minor` minor segments does not change in the joining step.
6. **Cap per major segment:** The cap applies to each major segment on its own. It does not limit the total over the path.
7. **Characters:** One character is one Python string element, which is a Unicode code point. Case is kept, and digits in the input get no special treatment.
8. **No URL parsing:** `scheme://a.com` is plain text here. Its first major segment is `scheme:`, and the next one is empty.
9. **Bad arguments:** `compress_segment` raises `ValueError` when its input holds `/` or `.`. `True` and `False` are rejected as integers.
10. **Limit touching:** In Variant 1, a result of exactly `max_length` characters fits. When several caps change nothing, they give the same string, so the result is still unique.
11. **Stream items:** Each item of the iterable in Variant 2 must be a string of length 1. Any other item raises `ValueError`.
