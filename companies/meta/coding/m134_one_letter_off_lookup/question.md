# m134: Fuzzy word lookup with exactly one wrong character

**Metadata:** kind coding | topic trees, tries and linked lists | role Software Engineer (FAIR) | level not stated | round not stated | reported Nov 2026 | mentions 1

**Source:** A reported Meta interview (Nov 2026). The source gives the full task, its limits and one example. The function names, the variants, most follow-ups and the extra examples were written for this bank.

## Problem

You receive a dictionary of words and then a series of query words. For each query, decide whether some dictionary word has the same length as the query and differs from it at exactly one character position.

Give a simple solution first. Then make each query faster, and analyze the cost of both versions.

**Functions to write:**

- `answer_queries(words, queries)` returns one `True` or `False` for each query, in query order.
- `FuzzyDictionary(words).has_one_off(query)` answers one query against words that were loaded once.
- `run_lookup(text)` reads the text format below and returns the output text.

**Text input:** Line 1 is `n`, the number of dictionary words. Line 2 holds the `n` words, separated by spaces. Line 3 is `q`, the number of queries. Each of the next `q` lines is one query.

**Text output:** One line for each query, which is `true` or `false`.

## Examples

This example comes from the source.

Input:

```
2
hello leetcode
4
hhllo
hell
leetcoded
hello
```

Output:

```
true
false
false
false
```

The examples below were written for this bank.

| Dictionary | Query | Result | Reason |
|---|---|---|---|
| `hello`, `hallo` | `hello` | `True` | The query is in the dictionary, and `hallo` also differs at one position. |
| `hello`, `hello` | `hello` | `False` | A repeated word counts once, and no other word is close. |
| `abc` | `xyc` | `False` | Two positions differ. |
| `abc` | `bca` | `False` | All three positions differ. |
| `a` | `b` | `True` | The only position differs. |
| `Cat` | `cat` | `True` | Case matters, so the first position differs. |

## Constraints

- The dictionary holds at most 10,000 words.
- A word has at most 20 characters.
- There are at most 10,000 queries.

## Variants

The source shows no variant. These were written for this bank.

1. **List the words:** `FuzzyDictionary.matches(query)` returns every word that qualifies, in sorted order.
2. **Changing dictionary:** `add(word)` and `remove(word)` change the dictionary between queries. Each returns `True` when the dictionary changed.
3. **One edit:** `has_one_edit(query)` also accepts a word that is one insertion or one deletion away from the query.
4. **Exactly k positions:** `ExactDistanceDictionary(words).has_exactly(query, k)` asks for a word of the same length that differs at exactly `k` positions.

## Follow-ups

1. How do you make queries faster than the simple solution, and what does each version cost? This one comes from the source. The rest were written for this bank.
2. The words can be thousands of characters long. Can a query cost grow only in proportion to its length?
3. The alphabet has only a few dozen characters. What other method does that allow?
4. The dictionary is too large for one machine. How do you split it?
5. Many threads query the dictionary while words are added. How do you keep the answers correct?

## Assumptions

- **Exactly one:** A query that equals a dictionary word gives `True` only when a different word also differs from it at one position.
- **Lengths:** A word of a different length never qualifies, except in the one-edit variant.
- **Characters:** Any character is allowed, and case matters. One character is one Unicode code point, and no text is normalized.
- **Repeated words:** The dictionary keeps each word once. Removing it once removes it.
- **Empty strings:** A dictionary word cannot be empty, and passing one raises `ValueError`. An empty query is allowed. It gives `False` in the base task, and `True` in the one-edit variant when the dictionary holds a one-character word.
- **Empty dictionary:** Every query gives `False`.
- **Bad input:** A single string in place of the word list, a word that is not a string, and a query that is not a string raise `ValueError`.
- **Text format:** Words and queries in the text form contain no spaces. The counts use the digits `0` to `9`. A count that disagrees with the data raises `ValueError`. Extra blank lines at the end are ignored.
- **Text format, edge counts:** When `n` is 0, line 2 is empty. When `q` is 0, the output is the empty string. The output has no final newline.
- **The k variant:** `k` is a whole number of at least 0. The value 0 asks whether the query itself is in the dictionary. A negative value raises `ValueError`.
