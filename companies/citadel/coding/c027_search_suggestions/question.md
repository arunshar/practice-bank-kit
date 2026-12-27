# c027: Product suggestions for each typed prefix

**Kind:** coding (topic trees, tries and linked lists). **Roles:** SWE. **Level:** intern, with a Master's tag. **Round:** onsite first round, interview 1 of 2. **Reported month:** Aug 2026. **Mentions:** 1. **Difficulty:** not stated. **Source:** a reported Citadel interview (Aug 2026).

## Problem

A shop has a list of product names. A shopper types a search word one character at a time.

After each character, the shop shows up to three product names that start with the text typed so far. The names appear in alphabetical order. When more than three names match, the shop shows the first three in that order. When no name matches, it shows an empty list.

Return one list for each non-empty prefix of the search word, from the shortest prefix to the full word.

Write `suggested_products(products, search_word, limit=3)`, which returns that list of lists. The `limit` argument is the largest number of names in one list. The source fixes it at three, and the argument is an addition for this bank.

## Examples

Example 1 comes from the source. The others are additions for this bank.

| # | products | search word | answer | origin |
|---|---|---|---|---|
| 1 | `mobile`, `mouse`, `moneypot`, `monitor`, `mousepad` | `mouse` | `[["mobile","moneypot","monitor"], ["mobile","moneypot","monitor"], ["mouse","mousepad"], ["mouse","mousepad"], ["mouse","mousepad"]]` | source |
| 2 | `havana` | `tatiana` | seven empty lists | added |
| 3 | `cat`, `car` | `cards` | `[["car","cat"], ["car","cat"], ["car"], [], []]` | added |
| 4 | `ab`, `a`, `abc`, `b` | `ab` | `[["a","ab","abc"], ["ab","abc"]]` | added |
| 5 | `pen`, `pen`, `pencil` | `pen` | `[["pen","pen","pencil"], ["pen","pen","pencil"], ["pen","pen","pencil"]]` | added |

In example 1, all five names start with `m` and with `mo`, so only the first three in alphabetical order appear. From `mou` onward, only two names match.

## Constraints

- `1 <= n <= 1000`, where `n` is the number of product names.
- `1 <= length of each product name <= 3000`
- `1 <= length of the search word <= 1000`
- Every string holds only lowercase English letters.

## Variants

1. **Text input (source):** The test gives `n` on the first line, then `n` lines with one product name each, then a line with the search word. The output is one line that holds a JSON-style list of lists. Example 1 prints `[["mobile", "moneypot", "monitor"], ["mobile", "moneypot", "monitor"], ["mouse", "mousepad"], ["mouse", "mousepad"], ["mouse", "mousepad"]]`. Write `solve(text)`, which returns that output line.
2. **Named data structure (source):** The reported statement also requires one specific data structure. Its name gives the approach away, so only `solution.md` states it.

## Follow-ups

The source shows no follow-ups. These are additions for practice.

1. **Many searches:** The product list stays fixed and thousands of search words arrive. Write the class `SuggestionIndex(products, limit=3)` with the method `suggest(search_word)`.
2. **Little memory:** Answer one search word with extra memory in proportion to `n + m * limit`, where `m` is the length of the search word. The names themselves do not count. Write `suggested_products_low_memory(products, search_word, limit=3)`.
3. **Popularity:** Each product now has a score. Show the highest scores first, and break equal scores alphabetically. Write `suggested_by_popularity(scores, search_word, limit=3)`, where `scores` maps each name to its score.
4. **Changing catalog:** Products are added and removed between searches. Write the class `LiveCatalog(products=(), limit=3)` with the methods `add(name)`, `remove(name)` and `suggest(search_word)`.
5. **Backspace:** The shopper can also delete the last character. How do you return the earlier list without searching again?
6. **Scale:** The catalog has 100 million names and must answer in a few milliseconds. What changes?

## Assumptions

- **Source detail:** One full report gave this statement, and a trend summary row describes the same interview. The candidate said that the real question was close to this one, so the exact wording is not confirmed. The hint and the test cases were not visible.
- **Dates:** The report was posted in Aug 2026. Its own tag places the interview between April and June 2026.
- **Round context:** The same interview also asked the candidate to explain a hard problem that they had solved recently.
- **Repeated names:** The source does not state a rule. Here each entry in the list counts on its own, so a name that appears twice can fill two places. The reported solution behaves the same way.
- **Exact match:** A name that equals the typed prefix is a match.
- **Order:** Names are compared by character code, as Python compares strings. A name comes before any longer name that starts with it, so `mouse` comes before `mousepad`.
- **Other characters:** The code also accepts characters outside `a` to `z`. Upper and lower case are different characters.
- **After a miss:** Once a prefix has no match, every longer prefix also gets an empty list.
- **Results:** The lists in a result are independent, so changing one does not change another list or a later answer. The input list is not changed.
- **Empty catalog:** The functions accept an empty product list and return only empty lists. `solve` follows the constraint, so it rejects `n = 0`.
- **Bad input:** An empty product name, an empty search word, or a `limit` below 1 raises `ValueError`. The upper size limits are not checked.
- **Bad text:** `solve` raises `ValueError` when `n` has a character other than the ASCII digits, when `n` is 0, or when the number of names does not agree with `n`. Any whitespace may separate the fields.
- **Scores:** Scores are integers and may be zero or negative.
- **Removing a name:** `remove` takes away one copy, and it raises `KeyError` when the catalog does not hold the name.
