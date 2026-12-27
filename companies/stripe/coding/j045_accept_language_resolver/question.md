# j045: HTTP Accept-Language resolver

**Metadata:** kind coding | topic arrays, hashing and prefix sums | roles SWE | level untagged | round untagged | reported month not shown | mentions 1 (single report)

**Source:** a reported Stripe interview (month not shown). Only a two-sentence summary was available. It gives the goal and the names of the four parts. The signatures, the detailed rules, the examples, the variants and the follow-ups are mine.

## Problem

A server holds localized versions of its content. A browser sends an `Accept-Language` header that says which languages the user wants. Resolve that header against the list of languages that the server supports. The problem grows over four parts.

- **Part 1, exact matches:** The header is a comma-separated list of language tags, such as `fr-FR, en-US`. Return the supported languages that the header names, in header order.
- **Part 2, prefix matching:** A header entry also matches every supported tag that extends it with more subtags. The entry `fr` matches `fr`, `fr-CA` and `fr-FR`. The entry `fr-FR` does not match `fr`. When one entry matches several languages, they keep the server's order. A language appears once, at the first entry that matches it.
- **Part 3, wildcards:** The entry `*` matches every supported language. Languages that an earlier entry already placed do not move.
- **Part 4, quality scores:** An entry may carry a score from 0 to 1 with up to three decimals, such as `fr;q=0.5`. A missing score means 1. A language takes its score from the most specific entry that matches it, and `*` is the least specific entry. Return the languages from the highest score to the lowest. A score of 0 means that the user refuses the language, so leave it out.

Write these names:

```python
class Preference(NamedTuple):
    tag: str       # lower case, or "*"
    quality: int   # thousandths, from 0 to 1000

def parse_header(header): ...                   # list of Preference, in header order
def match_exact(header, supported): ...         # Part 1
def match_prefix(header, supported): ...        # Part 2
def match_wildcard(header, supported): ...      # Part 3
def match_quality(header, supported, keep_refused=False): ...  # Part 4

def best_language(header, supported, default): ...    # Variant 2
def lookup_language(header, supported, default): ...  # Variant 3
```

The four `match_` functions return a list of supported tags in the server's own spelling. Malformed input raises `ValueError`.

## Examples

The source shows no examples, so all of these are mine. The server supports `["en-US", "fr-CA", "fr-FR", "de"]` in each one.

| Part | Header | Result |
|---|---|---|
| 1 | `fr-FR, en-US` | `["fr-FR", "en-US"]` |
| 1 | `es, de` | `["de"]` |
| 1 | `fr` | `[]` |
| 2 | `fr` | `["fr-CA", "fr-FR"]` |
| 2 | `fr-FR, fr` | `["fr-FR", "fr-CA"]` |
| 2 | `de-AT` | `[]` |
| 3 | `fr-FR, *` | `["fr-FR", "en-US", "fr-CA", "de"]` |
| 3 | `*, de` | `["en-US", "fr-CA", "fr-FR", "de"]` |
| 4 | `fr;q=0.5, en-US;q=0.8, fr-FR` | `["fr-FR", "en-US", "fr-CA"]` |
| 4 | `fr-CA;q=0.2, fr;q=0.9` | `["fr-FR", "fr-CA"]` |
| 4 | `de;q=0, *;q=0.3` | `["en-US", "fr-CA", "fr-FR"]` |
| 4 | `*;q=0.5, fr;q=0` | `["en-US", "de"]` |

`parse_header("fr-CH, fr;q=0.9, *;q=0.05")` returns `[("fr-ch", 1000), ("fr", 900), ("*", 50)]` as `Preference` values.

## Constraints

The source states no limits. These are my choices:

- The header has up to $10^3$ entries, and the server supports up to $10^4$ languages.
- Each subtag has 1 to 8 characters, and a normal tag has at most a few subtags.
- Use only the standard library.

## Variants

All of the variants are mine.

1. **Refused languages last:** An interviewer may treat 0 as the lowest score and not as a refusal. With `keep_refused=True`, a language with score 0 stays in the result, after all the others. The header `de;q=0, *;q=0.3` then gives `["en-US", "fr-CA", "fr-FR", "de"]`.
2. **One language to serve:** `best_language` returns the first language of Part 4. It returns the default when nothing matches, or when the header is missing or malformed. The header `fr;q=0.5, de;q=0.8` gives `de`, and `es` gives the default.
3. **Fall back to a shorter tag:** A user asks for `fr-CH`, and the server has only `fr`. `lookup_language` tries `fr-CH` and then `fr`. With the server list `["en", "fr", "zh-Hant", "de"]` and the default `en`, the header `fr-CH, de;q=0.9` gives `fr`, and `zh-Hant-TW` gives `zh-Hant`.

## Follow-ups

All of the follow-ups are mine.

1. The same server list is used for every request. What would you prepare in advance?
2. What should a real server do with a malformed header?
3. How does this choice interact with HTTP caches and CDNs?
4. A client sends a header with a million entries. What do you do?
5. The user picked a language in the account settings. Which choice wins?
6. How would you test this function beyond the examples?

## Assumptions

- **Letter case:** Tags match in any case, as in the HTTP standard. Results use the server's spelling.
- **Prefix boundary:** A prefix ends at a hyphen or at the end of the tag. The entry `en` does not match `eng`.
- **Score of zero:** A score of 0 refuses the language, even when `*` or a shorter entry would allow it.
- **Most specific entry:** The entry with the most matching subtags sets the score. It wins even when its score is lower, as in `fr-CA;q=0.2, fr;q=0.9`.
- **Equal scores:** The language whose place comes earlier in the header goes first. Its place is the first matching entry that has the same score as the language. Languages with the same place keep the server's order. With every score equal to 1, Part 4 therefore gives the Part 3 result.
- **Repeated header entries:** The first one counts, and later copies are ignored. This also holds in Variant 3.
- **Repeated server tags:** They collapse to the first spelling.
- **Early parts:** Parts 1 to 3 raise `ValueError` when the header has a semicolon. Parts 1 and 2 give `*` no meaning, so it matches nothing.
- **Tag format:** The first subtag has 1 to 8 ASCII letters. Later subtags have 1 to 8 ASCII letters or digits. `*` stands alone, so `*-US` is malformed. The server list cannot hold `*`.
- **Score format:** The forms are `0` or `1`, then an optional point with up to three ASCII digits, and only zeros may follow `1.`. Both `q` and `Q` work. `.5`, `1.1`, `0.1234` and any other parameter are malformed.
- **Spaces:** Spaces and tabs may surround commas and semicolons. They may not surround `=`.
- **Empty inputs:** Empty entries between commas are skipped. An empty header or an empty server list gives an empty list.
- **Malformed headers:** The four parts and `parse_header` raise `ValueError`. `best_language` and `lookup_language` return the default, because a page should still load.
- **Default language:** It must be in the server list, or `ValueError` is raised. It is the last resort, so it is returned even when the header refuses it.
- **Shortened tags:** Variant 3 removes one trailing subtag at a time. A one-character subtag left at the end goes too, so `zh-x-abc` is followed by `zh`. It skips `*` and entries with score 0, and it does not choose a language that Part 4 refuses.
