# i012: Prefix search and autocomplete

**Kind:** coding (topic trees, tries and linked lists). **Roles:** SWE and MLE. **Level:** not tagged. **Round:** phone screen and onsite coding, 60 minutes. **Reported month:** Jul and Aug 2026 (last asked Aug 2026). **Mentions:** 2. **Difficulty:** medium. **Source:** reported Pinterest interviews (Jul and Aug 2026).

## Problem

You have a dictionary of words. A user types the start of a word, and you must return the words that begin with that text.

Write the class `WordSuggester(words=())` with these methods:

- `insert(word)` adds one word to the dictionary.
- `search(word)` returns `True` when exactly this word is in the dictionary.
- `starts_with(prefix)` returns `True` when at least one word begins with `prefix`.
- `suggest(prefix)` returns every word that begins with `prefix`, in alphabetical order.

`suggest` is the reported question. The source lists the other three operations as preparation work, so they are part of this drill. The source also names the data structure that it expects, and only `solution.md` states it.

## Examples

Only example 4 comes from the source. The others are additions for this bank.

The dictionary for examples 1 to 3 is `pin`, `pinboard`, `pine`, `board`.

| # | Call | Answer | Origin |
|---|---|---|---|
| 1 | `suggest("pin")` | `["pin", "pinboard", "pine"]` | added |
| 2 | `suggest("bo")` | `["board"]` | added |
| 3 | `suggest("pint")` | `[]` | added |
| 4 | Variant 1 with words `["a", "apple", "appz", "b"]` and prefixes `["ap"]` | `[1]` | source |
| 5 | Variant 1 with words `["b", "apple", "ape", "apple"]` and prefixes `["ap", "ape", "c", "b"]` | `[1, 2, -1, 0]` | added |

In example 4, index 1 holds `apple`, which is the first word that begins with `ap`. The word `appz` also begins with `ap`, but it comes later in the list.

Example 6 is an addition for variant 2. The sentences are `red shoes` (5), `red sofa` (3), `recipes` (5) and `rug` (2), and `#` ends a sentence.

| Typed character | Answer |
|---|---|
| `r` | `["recipes", "red shoes", "red sofa"]` |
| `e` | `["recipes", "red shoes", "red sofa"]` |
| `d` | `["red shoes", "red sofa"]` |
| `#` | `[]`, and `red` is now stored with frequency 1 |

## Constraints

The source gives no size limits. Use these targets for practice:

- The dictionary holds up to $10^5$ words with up to $10^6$ characters in total.
- One word can have several thousand characters.
- There are up to $10^5$ queries.

## Variants

1. **First index with a prefix (source, phone screen):** You get a list of words and a list of query prefixes. For each prefix, return the index of the first word in the list that begins with it. Write `first_indices_with_prefix(words, prefixes)`, which returns one index for each prefix.
2. **Suggestions ranked by frequency (source, MLE phone screen):** You get two paired arrays, `sentences` and `times`, where `times[i]` is how often `sentences[i]` was used. The pairs come in no useful order. The user then types one character at a time. After each character, return at most three stored sentences that begin with the text typed so far. A higher frequency comes first, and equal frequencies are in alphabetical order. A special terminator character ends the sentence. The typed sentence is then saved, its frequency grows by one, and the next character starts a new sentence. The order of the input pairs must not change any answer. Write `AutocompleteSystem(sentences, times, limit=3, terminator="#")` with the method `input(char)`.
3. **Pin log moderation (source, phone screen):** The same source page lists a third form about users and banned phrases. It is a different problem, so question i026 covers it.

## Follow-ups

The source gives follow-ups 1 and 2. The others are additions for practice.

1. **Large dictionary:** Each query now needs only the best `limit` words. Make `suggest` fast even when a short prefix matches a huge number of words. Write `TopSuggester(limit=3)` with the methods `insert(word, frequency=1)` and `suggest(prefix)`, with the ranking of variant 2.
2. **Many prefix queries for variant 1:** The word list stays fixed and many prefixes arrive. Write `FirstIndexLookup(words)` with the method `first_index(prefix)`.
3. **Falling frequencies:** What changes in follow-up 1 when a frequency can go down or a word can be deleted?
4. **Memory:** The dictionary no longer fits comfortably in memory. How do you make it smaller?
5. **Testing:** How do you show that the order of the input pairs has no effect in variant 2?

## Assumptions

- **Source detail:** The source gives short descriptions of each form and one example. It does not give full signatures, so the class and function names are choices made for this bank. One of the two source pages holds only a title and two keywords.
- **Order and limit of `suggest`:** The source does not state either one. Here `suggest` in `WordSuggester` returns all matches in alphabetical order.
- **Alphabetical order:** Strings are compared by character code, as Python compares them. A word comes before any longer word that begins with it. Upper and lower case are different characters.
- **Exact match:** A word that equals the prefix is a match.
- **Repeated words:** `WordSuggester` keeps one copy of each word. In variant 1, a repeated word keeps all its positions, and the smallest one is the answer.
- **No match:** `suggest` returns an empty list, and variant 1 returns `-1`. The source does not state the value for variant 1.
- **Empty prefix:** Every word begins with the empty prefix. `suggest("")` returns all words, or the best `limit` words. `first_index("")` returns 0, or `-1` for an empty list. `starts_with("")` is `True` only when the dictionary has a word.
- **Empty words:** An empty word or sentence raises `ValueError` everywhere, and so does one that is not a string. `search("")` returns `False`.
- **Repeated sentences:** When a sentence appears twice in the input, its times are added. The total does not depend on the order of the pairs.
- **Inserting again:** `TopSuggester.insert` adds the given frequency to the total that the word already has.
- **Frequencies:** Each one is an integer of at least 1. Any other value raises `ValueError`, and `True` counts as a bad value.
- **Terminator:** The source does not name the character. The default is `#`, and the constructor accepts another single character. A stored sentence that contains it raises `ValueError`.
- **After the terminator:** The call returns an empty list. A terminator with no typed text saves nothing.
- **After a miss:** Later characters of the same sentence also return empty lists. The full sentence is still saved at the terminator.
- **Bad input:** Arrays of different lengths, a `limit` that is not an integer of at least 1, or an `input` that is not exactly one character raises `ValueError`. A rejected call changes nothing.
- **Results:** Each returned list is a new list, so changing it does not affect later answers.
