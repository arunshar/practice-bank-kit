# g034: FDE string cleanup and transformation round (normalize, backspace, dedupe, dictionary replace, identifier case)

**Metadata:** kind coding, topic arrays, hashing and prefix sums, roles Forward Deployed Engineer (Staff SWE), level Staff, round onsite coding (one of two 60-minute rounds), reported Jul to Sep 2026, mentions 1.

**Source:** A reported Google interview (Aug 2026). The other round in the same loop was agent design (g077).

## What the report says

The candidate described the coding round as different from a typical LeetCode problem. It still tested data structures and algorithms, but the tasks were about cleaning up and transforming strings. The candidate was under an NDA and gave no exact task text. The interviewer was hard to understand, so the candidate asked for clarification several times.

Because the exact tasks are unknown, this entry builds a realistic round from the reported theme. An FDE works with messy customer data, so each part below is a cleanup step that such a role would write. The interviewer would likely give one base task and then add parts as time allows.

## Problem (base task): normalize a raw text field

You receive one raw string from a customer data export. Return a cleaned version that follows these rules.

1. Remove every control character (Unicode category `Cc`, such as `\x00` or `\x07`) that is not whitespace.
2. Treat every whitespace character (space, tab, newline, carriage return, non-breaking space and so on) as a separator.
3. Replace each run of separators with one space, and remove separators at the start and the end.
4. Convert all letters to lower case.

The function must run in one left-to-right pass in $O(n)$ time.

### Examples (base)

| Input | Output |
|---|---|
| `"  Hello,   World!  "` | `"hello, world!"` |
| `"Line1\n\tLine2"` | `"line1 line2"` |
| `"a\x00b"` | `"ab"` |
| `"a \x07 b"` | `"a b"` |
| `""` | `""` |
| `"   \t\n "` | `""` |
| `"ACME Corp"` | `"acme corp"` |

## Variants

### Variant A: apply backspace markers

The export comes from a keystroke log. A marker character (default `#`) deletes the closest kept character to its left. A marker with nothing to delete does nothing.

| Input | Output |
|---|---|
| `"abc#d"` | `"abd"` |
| `"ab##c"` | `"c"` |
| `"#a#"` | `""` |
| `"a##b#c"` | `"c"` |

### Variant B: remove runs of k equal adjacent characters

Remove every block of exactly `k` equal adjacent characters. Removing one block can join two neighbors into a new block, so repeat until no block of `k` remains. The final string is unique no matter which block you remove first.

| Input | k | Output |
|---|---|---|
| `"abcd"` | 2 | `"abcd"` |
| `"deeedbbcccbdaa"` | 3 | `"aa"` |
| `"pbbcggttciiippooaais"` | 2 | `"ps"` |
| `"aaaa"` | 2 | `""` |

### Variant C: dictionary replacement with longest match

You receive a replacement table, such as abbreviations to expand (`"st"` to `"street"`). Scan the text from left to right. At each position, if one or more table keys start there, replace the longest such key and continue right after it. Otherwise copy one character. Replaced output is never scanned again, so the replacements do not chain.

| Text | Table | Output |
|---|---|---|
| `"123 main st apt 4"` | `{"st": "street", "apt": "apartment"}` | `"123 main street apartment 4"` |
| `"abcd"` | `{"a": "1", "ab": "2", "abc": "3"}` | `"3d"` |
| `"aaa"` | `{"a": "aa"}` | `"aaaaaa"` |
| `"hello"` | `{}` | `"hello"` |

### Variant D: convert column names to snake_case

Customer column headers arrive in mixed styles. Convert any header to `snake_case` and also to `camelCase`.

Word boundaries follow these rules.

1. Every character that is not a letter or digit separates words, and it is dropped.
2. A lower-case letter or digit followed by an upper-case letter starts a new word (`fooBar` becomes `foo`, `Bar`).
3. In a run of capitals, the last capital starts a new word when a lower-case letter follows it (`HTTPServer` becomes `HTTP`, `Server`).
4. A digit stays attached to the word before it (`version2Beta` becomes `version2`, `Beta`).

| Input | snake_case | camelCase |
|---|---|---|
| `"firstName"` | `"first_name"` | `"firstName"` |
| `"HTTPServerError"` | `"http_server_error"` | `"httpServerError"` |
| `"  Customer ID  "` | `"customer_id"` | `"customerId"` |
| `"order-total_USD"` | `"order_total_usd"` | `"orderTotalUsd"` |
| `"version2Beta"` | `"version2_beta"` | `"version2Beta"` |
| `"__"` | `""` | `""` |

### Variant E: streaming normalization

The file is too large to hold in memory, and it arrives in chunks of any size. Build a normalizer object with `feed(chunk)` that returns the cleaned text it can safely emit so far, and `finish()` that returns any remainder. The concatenated output must equal the base normalization of the full input, even when a whitespace run is split across chunks.

## Follow-ups

1. How do you handle Unicode properly, such as accents, full-width digits, and the German sharp s?
2. Why should you build the output with a list and `"".join` instead of `+=` in Python?
3. Would you use regular expressions here? When are they fine and when are they risky?
4. The replacement table in Variant C has 100,000 keys. How do you make the scan fast?
5. Is the base normalization idempotent? Why does that matter for a data pipeline?
6. How would you compose these steps into a configurable pipeline, and does the order matter?
7. How do you test this code with confidence when the rules came from a customer email?

## Assumptions

- **Unknown task text:** The report gives only the theme, so this entry chooses five common cleanup tasks. They are labeled as a reconstruction and not as the exact questions.
- **Control characters:** Only Unicode category `Cc` counts as a control character. Format characters such as zero-width space (`Cf`) are kept unless the interviewer says otherwise.
- **Whitespace:** Python `str.isspace()` defines whitespace, so tabs, newlines and non-breaking spaces all collapse to one space.
- **Lower case:** The base task uses `str.lower()`. Follow-up 1 discusses `casefold()` and NFKC normalization.
- **Backspace marker:** The marker is a single character chosen by the caller, and it never appears in the output.
- **k-duplicates:** `k` is at least 2. A value of 1 would delete everything, so the code rejects it.
- **Replacement keys:** Keys are non-empty strings. An empty key would match everywhere, so the code rejects it.
- **Case conversion:** Only ASCII and Unicode letters and digits count as word characters. Acronyms are lower-cased as one word (`HTTP` becomes `http`).
- **Streaming:** Output may lag by one pending space, because the normalizer cannot know whether a whitespace run is trailing until the next real character arrives.
