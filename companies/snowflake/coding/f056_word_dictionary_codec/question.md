# f056: Serialize and deserialize a dictionary trie

**Metadata:** kind coding | topic trees, tries and linked lists | roles SWE | level not stated | round not stated | reported month not stated | mentions 1

**Source:** a reported Snowflake interview. Only a one-sentence summary and four tags (trie, compression, parsing, data-structure) were available. The task below keeps to that summary. The signatures, limits, examples, variants and follow-ups are mine.

## Problem

You have a dictionary, which is a list of unique lowercase words. Put the words into a trie, and write two functions.

- `serialize(words)` builds the trie and packs it into one string. You design the format of that string.
- `deserialize(text)` takes such a string and returns the original words as a sorted list.

The round trip must lose nothing. The string must be enough on its own, so `deserialize` cannot use any data saved by `serialize`.

The string must also benefit from the trie. A prefix that many words share must not be written once per word. Let $P$ be the number of different non-empty prefixes over all words, where a whole word counts as a prefix of itself. The string may hold at most $3P + 1$ characters.

Two small helpers are part of the exercise. `TrieNode` has a dictionary `children` and a boolean `is_word`. `build_trie(words)` returns the root of the trie.

## Examples

The source shows no examples. All of these are mine. The format is your choice, so the table shows the result of `deserialize(serialize(words))` and the size limit.

| `words` | Result | $P$ | Size limit |
|---|---|---|---|
| `["dog", "cart", "car", "care"]` | `["car", "care", "cart", "dog"]` | 8 | 25 |
| `["snow"]` | `["snow"]` | 4 | 13 |
| `["b", "ab", "a"]` | `["a", "ab", "b"]` | 3 | 10 |
| `["to", "tea", "ted", "ten", "i", "in", "inn"]` | `["i", "in", "inn", "tea", "ted", "ten", "to"]` | 9 | 28 |
| `[]` | `[]` | 0 | 1 |
| `[""]` | `[""]` | 0 | 1 |

In the first example the prefixes are `c`, `ca`, `car`, `care`, `cart`, `d`, `do` and `dog`.

## Constraints

- The source gives no limits. I use up to $10^6$ letters in total as a working size.
- One word can have 100,000 letters.
- Words use only the letters `a` to `z`.
- Do not use JSON, pickle or another ready-made serializer.

## Variants

The source names no variants. All of these are mine.

1. **Arrival in chunks:** Write `iter_words(chunks)`. The string from `serialize` arrives in pieces that can be cut anywhere, and a piece can be empty. Yield the words in sorted order. When the dictionary has at least two words, yield the first one before you read the whole input.
2. **Smaller string:** Write `serialize_compact(words)` and `deserialize_compact(text)`. The string may hold at most $P + W \cdot D$ characters. Here $W$ is the number of words, and $D$ is the number of decimal digits in the length of the longest word. It must also never be longer than your `serialize` string for the same words. For the first example the limit is 12.
3. **Any characters:** Write `serialize_any(words)` and `deserialize_any(text)`. A word may now hold any characters, including the ones that your format uses as marks. Sort by code point, as Python does.
4. **Lookup on the string:** Write `contains(text, word)`. It says whether the word is in the dictionary, given only the string from `serialize`. Do not rebuild the trie, and use only a constant number of extra variables.

## Follow-ups

The source names no follow-ups. These are the ones that I would expect.

1. Why not sort the words and join them with commas?
2. Many words also share endings, such as `ing`. Can the format use that?
3. The dictionary is far too large to read in full for one lookup. How do you change the format?
4. How do you merge two serialized dictionaries that do not fit in memory?
5. How do you detect a damaged file, and how do you change the format later without breaking old files?

## Assumptions

- **Input to `serialize`:** It takes the list of words and builds the trie itself. The summary does not say whether it takes the list or the trie.
- **Empty word:** The source leaves this open. I allow it, so `[""]` and `[]` must give different strings.
- **Compact size:** The source has a compression tag but no size goal. The limit $3P + 1$ in the base problem is my choice, and variant 2 asks for more.
- **Order:** The result is in the order of Python's `sorted`, so a word comes before its own extensions. The order of the input list does not change the string.
- **Repeated words:** The input promises unique words, so a repeated word raises `ValueError`.
- **Bad words:** An item that is not a string raises `ValueError`. So does a single string passed in place of the list. In `serialize` and `serialize_compact`, a word with a character outside `a` to `z` raises it too.
- **Bad text:** Each decoder raises `ValueError` for a text that its encoder can never produce. A damaged text that happens to be a valid encoding of other words is accepted.
- **Bad chunks:** `iter_words` may yield some words before it finds the damage and raises `ValueError`.
- **`contains`:** It trusts that the text is valid. A word with characters outside `a` to `z` is simply absent, so the result is `False`. An argument that is not a string raises `ValueError`.
