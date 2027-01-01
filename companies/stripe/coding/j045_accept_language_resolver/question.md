# j045: HTTP Accept-Language resolver

**Metadata:** kind coding | topic arrays, hashing and prefix sums | difficulty medium | roles SWE | level untagged | round phone screen | reported Oct 2025 (last asked 22 Oct 2025) | mentions 1, which the source labels as a single report

**Source:** a reported Stripe interview (Oct 2025). The source gives the full task in four parts, the function name, the rules and twelve examples. The `part` and `drop_refused` arguments, the input checks, Variants 2 to 4 and the follow-ups are mine.

**Practice target:** Write all four parts in 40 minutes, and run every earlier example again after each part.

## Problem

A server holds localized versions of its content. A browser sends an `Accept-Language` header that says which languages the user wants. Write one function that compares the header with the languages that the server supports, and returns the supported languages that suit the user, in the user's order of preference.

```python
def parse_accept_language(accept_header, supported_languages, part=4, drop_refused=False) -> list[str]
```

The task grows over four parts, and you extend the same function each time. In the interview the function has only the first two arguments. In this bank, `part` selects the rules of one part, so that the tests can check every stage.

- **Part 1, exact matches:** The header is a comma-separated list of language tags, such as `en-US, fr-CA, fr-FR`. Return the supported languages that the header names, in header order. Here `en-US` does not match `en`.
- **Part 2, short codes:** A tag usually looks like `language-REGION`. A header tag with no hyphen, such as `en`, is generic. It matches every supported tag of that language, such as `en-US` and `en-GB`, and also a plain `en`. For each entry, the exact match comes first. A language never appears twice.
- **Part 3, wildcard:** The entry `*` stands for every supported language that no earlier entry has matched. Those languages take the place of the `*` in the result.
- **Part 4, scores:** An entry may carry a score from 0 to 1, such as `en-US;q=0.8`. A missing score means 1, and `*` may have a score too. A language takes its score from the most specific entry that matches it. An exact entry is more specific than a short code, and a short code is more specific than `*`. Return the languages from the highest score to the lowest. A score of 0 means that the user does not want the language, and such a language goes to the end.

Languages with equal scores follow the header position of the entry that gave them their score. Languages with the same entry follow the server's order.

## Examples

These examples come from the source, with its data. Every example also holds in all later parts.

| Part | Header | Server | Result |
|---|---|---|---|
| 1 | `en-US, fr-CA, fr-FR` | `["fr-FR", "en-US"]` | `["en-US", "fr-FR"]` |
| 1 | `fr-CA, fr-FR` | `["en-US", "fr-FR"]` | `["fr-FR"]` |
| 1 | `en-US` | `["en-US", "fr-CA"]` | `["en-US"]` |
| 2 | `en` | `["en-US", "fr-CA", "fr-FR"]` | `["en-US"]` |
| 2 | `fr` | `["en-US", "fr-CA", "fr-FR"]` | `["fr-CA", "fr-FR"]` |
| 2 | `fr-FR, fr` | `["en-US", "fr-CA", "fr-FR"]` | `["fr-FR", "fr-CA"]` |
| 3 | `en-US, *` | `["en-US", "fr-CA", "fr-FR"]` | `["en-US", "fr-CA", "fr-FR"]` |
| 3 | `fr-FR, fr, *` | `["en-US", "fr-CA", "fr-FR"]` | `["fr-FR", "fr-CA", "en-US"]` |
| 3 | `*` | `["en-US", "fr-FR", "es-ES"]` | `["en-US", "fr-FR", "es-ES"]` |
| 4 | `fr-FR;q=1, fr-CA;q=0, fr;q=0.5` | `["fr-FR", "fr-CA", "fr-BG"]` | `["fr-FR", "fr-BG", "fr-CA"]` |
| 4 | `fr-FR;q=1, fr-CA;q=0, *;q=0.5` | `["fr-FR", "fr-CA", "fr-BG", "en-US"]` | `["fr-FR", "fr-BG", "en-US", "fr-CA"]` |
| 4 | `en;q=0.8, fr;q=0.9, de;q=0.7` | `["en-US", "fr-FR", "de-DE"]` | `["fr-FR", "en-US", "de-DE"]` |

These examples are mine:

| Part | Header | Server | Result |
|---|---|---|---|
| 1 | `fr` | `["fr-CA", "fr-FR"]` | `[]` |
| 2 | `en` | `["en-US", "en"]` | `["en", "en-US"]` |
| 4 | `*;q=0.5, fr-CA;q=0` | `["fr-CA", "fr-FR", "en-US"]` | `["fr-FR", "en-US", "fr-CA"]` |

This bank also names the header parser. `parse_header("fr-CH, fr;q=0.9, *;q=0.05")` returns `[("fr-ch", 1000), ("fr", 900), ("*", 50)]` as `Preference` values. A `Preference` has a lower-case `tag` and a `quality` in thousandths.

## Constraints

The source states no limits. These are my choices:

- The header has up to $10^3$ entries, and the server supports up to $10^4$ languages.
- Each subtag has 1 to 8 characters, and a normal tag has at most a few subtags.
- A score has at most three decimals.
- Use only the standard library.

## Variants

Variant 1 is the other reading that the source allows. Variants 2 to 4 are mine.

1. **Refused languages left out:** The source says that a language with score 0 goes last or is ignored. With `drop_refused=True` it is left out. The header `fr-FR;q=1, fr-CA;q=0, fr;q=0.5` with the server `["fr-FR", "fr-CA", "fr-BG"]` then gives `["fr-FR", "fr-BG"]`.
2. **Closer to the HTTP rules (this bank's own older version):** `match_quality(header, supported, keep_refused=False)` lets an entry of any length match a longer tag, so `zh-Hant` matches `zh-Hant-TW`. It leaves out a language with score 0, unless `keep_refused=True` puts it last. Among the entries that match a language with the same score as its own, the earliest one gives its place.
3. **One language to serve:** `best_language(header, supported, default)` returns the first language of Variant 2. It returns the default when nothing matches, or when the header is missing or malformed.
4. **Fall back to a shorter tag:** A user asks for `fr-CH`, and the server has only `fr`. `lookup_language(header, supported, default)` tries `fr-CH` and then `fr`. With the server list `["en", "fr", "zh-Hant", "de"]` and the default `en`, the header `fr-CH, de;q=0.9` gives `fr`, and `zh-Hant-TW` gives `zh-Hant`.

Examples for Variants 2 and 3 with the server `["en-US", "fr-CA", "fr-FR", "de"]` and the default `en-US`:

| Header | Variant 2 | Variant 3 |
|---|---|---|
| `fr-CA;q=0.2, fr;q=0.9` | `["fr-FR", "fr-CA"]` | `fr-FR` |
| `de;q=0, *;q=0.3` | `["en-US", "fr-CA", "fr-FR"]` | `en-US` |
| `*;q=0.5, fr;q=0` | `["en-US", "de"]` | `en-US` |
| `fr;q=0.5, de;q=0.8` | `["de", "fr-CA", "fr-FR"]` | `de` |
| `es` | `[]` | `en-US` |

## Follow-ups

All of the follow-ups are mine.

1. The same server list is used for every request. What would you prepare in advance?
2. What should a real server do with a malformed header?
3. How does this choice interact with HTTP caches and CDNs?
4. A client sends a header with a million entries. What do you do?
5. The user picked a language in the account settings. Which choice wins?
6. How would you test this function beyond the examples?

## Assumptions

The source lists several open points as questions to ask. They are letter case, broken headers, spaces, an empty result, the order of `en-US` and `en-GB` under `en`, tags such as `zh-Hans-CN`, a score of 0, the number of decimals, and an invalid score such as 5. These are my answers:

- **Letter case:** Tags match in any case, as in the HTTP standard. Results use the server's spelling.
- **No match:** The result is an empty list.
- **Order under a short code:** The server's order decides, after the exact match.
- **Longer tags:** The code `zh` matches `zh-Hans-CN`. Only a header tag without a hyphen is generic, so `zh-Hans` does not match `zh-Hans-CN` in the base problem.
- **Code boundary:** The entry `en` does not match `eng`.
- **Order in Part 4:** The tie rule of Part 4 is not the same as the rule of Parts 2 and 3, and I follow the source in each part. In Part 4, `fr, en, fr-FR` puts `fr-FR` after `en`, because its own entry stands last. In Part 3, `fr` has already placed it. Under the header `en`, Parts 2 and 3 put `en` before `en-US`, while Part 4 uses the server's order.
- **Repeated header entries:** The first one counts, and later copies are ignored. This also holds in Variant 4.
- **Repeated server tags:** They collapse to the first spelling.
- **Early parts:** Parts 1 to 3 raise `ValueError` when the header has a semicolon. Parts 1 and 2 give `*` no meaning, so it matches nothing.
- **Tag format:** The first subtag has 1 to 8 ASCII letters. Later subtags have 1 to 8 ASCII letters or digits. `*` stands alone, so `*-US` is malformed. The server list cannot hold `*`.
- **Score format:** The forms are `0` or `1`, then an optional point with up to three ASCII digits, and only zeros may follow `1.`. Both `q` and `Q` work. `5`, `.5`, `1.1`, `0.1234` and any other parameter are malformed.
- **Spaces:** Spaces and tabs may surround commas and semicolons. They may not surround `=`.
- **Empty inputs:** Empty entries between commas are skipped. An empty header or an empty server list gives an empty list.
- **Malformed input:** `parse_accept_language`, `parse_header` and `match_quality` raise `ValueError`, also for a `part` outside 1 to 4. `best_language` and `lookup_language` return the default for a malformed header, because a page should still load.
- **Server collection:** Pass a list. The source also allows a set, but a set has no fixed order, so ties would be unpredictable.
- **Default language:** It must be in the server list, or `ValueError` is raised. It is the last resort, so it is returned even when the header refuses it.
- **Shortened tags:** Variant 4 removes one trailing subtag at a time. A one-character subtag left at the end goes too, so `zh-x-abc` is followed by `zh`. It skips `*` and entries with score 0, and it does not choose a language that Variant 2 refuses.
