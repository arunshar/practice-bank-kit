# p044: Shortest unique word abbreviations (LC 527)

**Kind:** coding | **Topic:** arrays, hashing and prefix sums | **Roles:** untagged | **Level:** untagged | **Round:** coding round, stage untagged | **Difficulty:** untagged | **Reported:** Jun 2026 | **Mentions:** 1

**Source:** a reported Apple interview (Jun 2026). The report gives only the problem number and the keywords "string" and "abbreviation". The statement below is the standard form of that problem, restated from general knowledge.

## Problem

You get a list of distinct words. Return a list of the same length, where entry i is the abbreviation of word i.

An abbreviation has three parts in this order:

1. a prefix of the word, with at least one letter
2. the number of letters that are hidden, in decimal
3. the last letter of the word

For example, the word `internal` with a one-letter prefix becomes `i6l`, because six letters are hidden.

These rules fix the answer:

- Every word starts with a prefix of one letter.
- When two or more words have the same abbreviation, the prefix of each of those words grows by one letter. This repeats until no two words have the same abbreviation.
- When an abbreviation is not shorter than its word, the word itself is used.

## Examples

None of these examples appears in the report. Example 1 belongs to the standard form of the problem. Examples 2 to 5 are mine.

**Example 1:**

| Word | Abbreviation |
|---|---|
| like | l2e |
| god | god |
| internal | internal |
| me | me |
| internet | i6t |
| interval | interval |
| intension | inte4n |
| face | f2e |
| intrusion | intr4n |

**Example 2:** `["stainer", "stapler", "stamper", "sleeper"]` gives `["stai2r", "stap2r", "stam2r", "sl4r"]`. Words that collide at first can end with prefixes of different lengths.

**Example 3:** `["a", "to", "cat", "door"]` gives `["a", "to", "cat", "d2r"]`.

**Example 4:** `["banana", "bandna"]` gives `["banana", "bandna"]`. The four-letter prefix would give `bana1a`, which is no shorter than the word.

**Example 5:** `["abcdefghijkl"]` gives `["a10l"]`. The hidden count can have more than one digit.

## Constraints

The report gives no limits. The standard form, from memory, uses these:

- There are 1 to 400 words, and each has 2 to 400 lowercase English letters.
- All words are different.

Aim for a solution that also handles 100,000 words, or one word of 100,000 letters. That goal is mine.

## Variants

The report gives no variant. I added one for practice:

- **Live list (mine):** Words arrive one at a time. Write `LiveAbbreviator` with `add(word)` and `abbreviation(word)`. The second method returns the abbreviation that the word has among all words added so far.

## Follow-ups

The report gives no follow-up. These four are mine:

1. When one new word arrives, how many earlier words can change their abbreviation?
2. The list no longer fits on one machine. How do you compute the abbreviations?
3. How do you turn an abbreviation back into its word?
4. What changes if the rule only asks for different outputs with the smallest total length?

## Assumptions

- **Collisions:** Two words collide only when their full abbreviations are equal. The prefix, the count and the last letter must all match.
- **Not shorter:** Equal length counts as "not shorter", so the word is kept. An abbreviation that hides zero or one letter is never used.
- **Equal lengths among abbreviations:** The rule picks the shortest prefix that works. A longer prefix with the same total length does not replace it, so `abcdefghijkl` gives `a10l` and not `ab9l`.
- **Letters:** Words may hold any characters except the ten ASCII digits. A digit inside a word could make an abbreviation ambiguous, so it raises `ValueError`. Uppercase and lowercase letters are different.
- **Length:** Length means the number of Python characters. Words of length 1 are allowed and are kept.
- **Bad input:** An empty word, a repeated word or a value that is not a string raises `ValueError`.
- **Empty list:** The result is an empty list.
- **Live list:** A rejected `add` changes nothing. Asking for a word that was never added raises `KeyError`.
