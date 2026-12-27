# q022: Word dictionary with insert, search and prefix search

**Kind:** coding | **Topic:** trees, tries and linked lists | **Roles:** SWE | **Level:** not tagged | **Round:** not tagged | **Reported month:** not tagged | **Difficulty:** medium | **Mentions:** 1

**Source:** a reported Roblox interview (month not shown). Only a title and a one-line summary were available. They name the three operations and nothing else, so the signatures, limits, examples, variants and follow-ups were written for this bank. The summary also names a structure. This file leaves the name out so that you can practice the choice, and `solution.md` states it.

## Problem

Build a dictionary of words that starts empty and supports three operations. Expect many calls to each one, in any order.

1. `insert(word)` stores a word. It returns nothing.
2. `search(word)` returns `True` when exactly this word was stored, and `False` otherwise.
3. `starts_with(prefix)` returns `True` when at least one stored word begins with this text, and `False` otherwise.

Write them as methods of a class `WordDictionary`. The class may also take a collection of starting words.

A lookup should stay fast when the dictionary holds many words.

## Examples

The source gives no examples. All of the examples below are mine.

**Example 1, calls in order:**

| Call | Result | Reason |
|---|---|---|
| `insert("robux")` | | |
| `search("robux")` | `True` | The word is stored. |
| `search("rob")` | `False` | It only begins a stored word. |
| `starts_with("rob")` | `True` | `robux` begins with it. |
| `insert("rob")` | | |
| `search("rob")` | `True` | It is now a word too. |
| `starts_with("robuxx")` | `False` | The text is longer than every match. |
| `starts_with("obu")` | `False` | It is inside a word, but not at the start. |

**Example 2, lookups after storing `car`, `card`, `care`, `cat`, `dog` and `do`:**

| Text | `search` | `starts_with` |
|---|---|---|
| `car` | `True` | `True` |
| `ca` | `False` | `True` |
| `cards` | `False` | `False` |
| `do` | `True` | `True` |
| `Dog` | `False` | `False` |
| (empty) | `False` | `True` |

## Constraints

The source states no limits. This bank uses the following ones.

- The dictionary holds up to 100,000 words, and most words have at most 20 characters.
- Some words may be much longer, so the code must not fail on a word of several thousand characters.
- Words may hold any Unicode characters, so do not assume the letters a to z.

## Variants

The source describes no variant. All of these are mine. Variants 1 to 4 are extra methods of `WordDictionary`.

1. **Remove a word:** `remove(word)` deletes one word and leaves every other answer correct. It returns `True` if the word was stored and `False` if it was not.
2. **Complete a prefix:** `words_with_prefix(prefix, limit=None)` lists the stored words that start with a prefix, in sorted order. It stops after `limit` words when a limit is given.
3. **Wildcard:** `matches(pattern)` says whether a stored word fits the pattern. A `.` stands for exactly one character of any kind.
4. **Longest match:** `longest_word_starting(text)` returns the longest stored word that the text starts with, or `None`.
5. **Repeated words:** A second class, `CountedWords`, keeps every copy of a word. It has `insert(word)`, `count_word(word)`, `count_prefix(prefix)` and `erase(word)`, which deletes one copy. After storing `sword` twice, `swordfish` and `shield`, `count_word("sword")` is 2 and `count_prefix("sword")` is 3.

## Follow-ups

The source describes no follow-up. All of these are mine.

1. A built-in hash set also answers the exact lookup. When is it the better choice?
2. The words use only the letters a to z. What would you change, and what would you gain?
3. The dictionary takes too much memory. What do you change?
4. Many threads read the dictionary while a few updates arrive. How do you keep it correct?
5. The dictionary has a billion words and does not fit on one machine. What do you do?
6. How would you return the ten most popular words for a prefix quickly?
7. How would you support search with one typing mistake?

## Assumptions

- **Case and characters:** Case matters. One character is one Unicode code point, and no text is normalized. The well-known form of this problem uses only lowercase English letters, and this version accepts those inputs too.
- **Empty word:** An empty string cannot be stored, and trying raises `ValueError`. A search for the empty string gives `False`.
- **Empty prefix:** Every word starts with the empty string. The answer is therefore `True` when the dictionary holds a word and `False` when it holds none.
- **A word and its own prefix:** A word counts as a start of itself.
- **Repeated words:** In `WordDictionary`, storing a word again changes nothing. In `CountedWords`, each copy counts.
- **Size:** `len(dictionary)` gives the number of different words stored.
- **Removal:** Removing or erasing an absent word changes nothing and returns `False`.
- **Sorted order:** Sorted order means Python string order, which compares code points. A word comes before its own extensions.
- **Limit:** The limit is a whole number of at least 0. The value 0 gives an empty list, and a negative value raises `ValueError`.
- **Wildcard:** The `.` matches one character and never zero characters. The whole pattern must match the whole word. A real dot in a word can be matched only through the wildcard, which also accepts other characters.
- **Bad input:** A value that is not a string raises `ValueError`. A single string in place of the collection of starting words also raises `ValueError`.
