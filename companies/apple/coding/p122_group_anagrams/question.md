# p122: Group words that are anagrams of each other

**Kind:** coding | **Topic:** arrays, hashing and prefix sums | **Roles:** SWE | **Level:** not stated | **Round:** phone screen | **Difficulty:** medium | **Reported:** Jan 2026 | **Mentions:** 1 (the page calls it a single report)

**Source:** a reported Apple interview (Jan 2026). The full question page was read. It gives the statement, three examples and the limits. The answer starts from the amazon bank (a023).

## Problem

You receive a list of words. Two words are anagrams when they use the same characters, each the same number of times, in any order. Put the words into groups so that two words share a group exactly when they are anagrams.

Write `group_anagrams(strings)`, which returns a list of groups, and each group is a list of words. You may return the groups in any order, and the words inside a group may also come in any order.

A word that occurs several times in the input occurs the same number of times in the output.

## Examples

The first three examples come from the source. The others are mine. Any order of the groups and of the words inside them is also correct.

| Input | Output |
|---|---|
| `["act", "pots", "tops", "cat", "stop", "hat"]` | `[["hat"], ["act", "cat"], ["stop", "pots", "tops"]]` |
| `["x"]` | `[["x"]]` |
| `[""]` | `[[""]]` |
| `["", "x", "", "x", "y"]` | `[["", ""], ["x", "x"], ["y"]]` |
| `["aab", "abb", "ab", "bba", "baa"]` | `[["aab", "baa"], ["abb", "bba"], ["ab"]]` |
| `[]` | `[]` |
| `["Tea", "eat", "né", "én", "a b", "b a", "ab"]` | `[["Tea"], ["eat"], ["né", "én"], ["a b", "b a"], ["ab"]]` |

## Constraints

These limits come from the source.

- The list holds 1 to 1000 words.
- Each word holds 0 to 100 characters, so a word can be empty.
- Every character is a lowercase English letter.

The last two examples above go beyond these limits on purpose. The Assumptions say what this bank does there.

## Variants

The source states no variants. These are this bank's own practice variants.

1. **Compare two versions:** Write a simple version and a faster one, and compare their costs by word length and alphabet size. The simple one is `group_anagrams_baseline(strings)`.
2. **No sorting allowed:** The interviewer rules out sorting each word. Words hold only the letters a to z. The name is `group_anagrams_lowercase(words)`.
3. **One integer as the key:** You may identify each group by a single integer. The names are `integer_key(word, longest)`, where no word has more than `longest` letters, and `group_anagrams_integer(words)`.

## Follow-ups

The source states no follow-ups. These are mine.

1. **No sorting:** How do you improve on sorting every word?
2. **Product of primes:** Someone proposes to give each letter its own prime and to use the product as the key. Why is this a bad key? A demonstration is `prime_product(word, modulus)`, where a to z stand for the primes 2 to 101 in order.
3. **Other character sets:** What changes when the strings hold arbitrary Unicode text?
4. **Live input:** Strings now arrive one at a time, and a caller may ask for the stored anagrams of a string at any moment. The name is `LiveAnagramGroups` with `add(text)`, `group_of(text)` and `groups()`.
5. **Too much data for one machine:** How do you group the strings across many machines?

## Assumptions

- **Character set:** `group_anagrams`, `group_anagrams_baseline` and `LiveAnagramGroups` accept any Python string, which is more than the source asks. The other functions accept only the 26 letters a to z, and any other character raises `ValueError`.
- **Equality of characters:** Characters are Python code points. Case, spaces and punctuation count, so `Tea` and `eat` are not anagrams. A composed accent and its decomposed form are different.
- **Output order:** The tests ignore order for every function that takes the whole list. Only `LiveAnagramGroups` has a fixed order. Its `groups()` lists groups by their first stored member, and the strings in a group come oldest first.
- **Empty strings:** All empty strings form one group. An empty list returns an empty list, although the source promises at least one word.
- **Duplicates:** A string is an anagram of itself, and every copy is kept.
- **Beyond the limits:** The code does not enforce the limits of 1000 words and 100 characters. This bank also asks that `group_anagrams` takes time in line with the total number of characters, even for a long string with many distinct characters.
- **Invalid input:** One bare string in place of a collection raises `ValueError`, and so does any item that is not a string.
- **Integer key limits:** `longest` must be an int of at least 0, and a bool is rejected. A word with exactly `longest` letters is fine, and a longer one raises `ValueError`. Keys are comparable only when they use the same `longest`.
- **Prime product:** `modulus` must be an int of at least 1, and a bool is rejected. The empty word has product 1 before the reduction.
- **Live input:** `add` returns the new size of the group. `group_of` returns every stored anagram, with exact copies of the string included. It does not store the string that it is asked about.
