# a023: Group anagrams

**Kind:** coding | **Topic:** arrays, hashing and prefix sums | **Roles:** Software Engineer (SWE), with one note about a new-graduate SDE loop | **Level:** not tagged, although the notes mention new grad | **Round:** onsite coding | **Reported months:** Aug 2026, Oct 2026 | **Difficulty:** medium | **Mentions:** 2

**Source:** a reported Amazon interview (Aug 2026, Oct 2026). The full question page was available. It is short, and it gives no examples and no size limits. The public version is LeetCode 49.

## Problem

You get a collection of strings. Two strings are anagrams when one is a rearrangement of the other, so both hold the same characters the same number of times. Split the collection into groups so that two strings share a group exactly when they are anagrams.

Write `group_anagrams(strings)`, which returns a list of groups. Each group is a list of strings. A string that occurs several times in the input occurs the same number of times in the output.

The real prompt leaves the character set and the output order open, and the source tells you to settle both before you code. This bank's choices are under Constraints and Assumptions.

## Examples

The source shows no examples, so all of these are mine.

| Input | Output |
|---|---|
| `["part", "stone", "trap", "notes", "rapt", "cube"]` | `[["part", "trap", "rapt"], ["stone", "notes"], ["cube"]]` |
| `["", "x", "", "x", "y"]` | `[["", ""], ["x", "x"], ["y"]]` |
| `["aab", "abb", "ab", "bba", "baa"]` | `[["aab", "baa"], ["abb", "bba"], ["ab"]]` |
| `[]` | `[]` |
| `["Tea", "eat", "né", "én", "a b", "b a", "ab"]` | `[["Tea"], ["eat"], ["né", "én"], ["a b", "b a"], ["ab"]]` |

## Constraints

- The source states no limits. Plan for $n$ up to about $10^4$ strings, and for single strings of up to about $10^5$ characters. These numbers are mine.
- The base function accepts any characters.
- Groups come out in the order of their first member in the input. Strings inside a group keep their input order.
- The source tells you to test empty strings, duplicates, strings of one character, and inputs whose groups appear in different orders.

## Variants

1. **Compare two versions:** The source suggests this as practice. Write a simple version and a faster one, and compare their costs by string length and alphabet size. The bank's name for the simple one is `group_anagrams_baseline(strings)`.
2. **New-graduate loop:** The interviewer rules out sorting each string from the start, because that costs $O(nk \log k)$ for $n$ strings of length $k$. Words hold only the letters a to z. The bank's name is `group_anagrams_lowercase(words)`.
3. **One integer as the key:** In the same loop, you may identify each group by a single integer. The bank's names are `integer_key(word, longest)`, where no word has more than `longest` letters, and `group_anagrams_integer(words)`. The function signatures are mine.

## Follow-ups

1. **No sorting:** How do you improve on sorting every string?
2. **Product of primes:** Someone proposes to give each letter its own prime and to use the product as the key. Why is this a bad key? The bank's name for a demonstration is `prime_product(word, modulus)`, where a to z stand for the primes 2 to 101 in order.
3. **Other character sets:** What changes when the strings hold arbitrary Unicode text? The source raises this as a point to clarify.
4. **Live input:** Strings now arrive one at a time, and a caller may ask for the stored anagrams of a string at any moment. This follow-up is mine. The bank's name is `LiveAnagramGroups` with `add(text)`, `group_of(text)` and `groups()`.
5. **Too much data for one machine:** How do you group the strings across many machines? This follow-up is mine.

## Assumptions

- **Character set:** `group_anagrams`, `group_anagrams_baseline` and `LiveAnagramGroups` accept any Python string. The other functions accept only the 26 letters a to z, and any other character raises `ValueError`.
- **Equality of characters:** Characters are Python code points. Case, spaces and punctuation count, so `Tea` and `eat` are not anagrams. A composed accent and its decomposed form are different.
- **Output order:** All versions use the order stated under Constraints, and the tests check it exactly.
- **Empty strings:** All empty strings form one group. An empty collection returns an empty list.
- **Duplicates:** A string is an anagram of itself, and every copy is kept.
- **Invalid input:** One bare string in place of a collection raises `ValueError`, and so does any item that is not a string.
- **Integer key limits:** `longest` must be an int of at least 0, and a bool is rejected. A word with exactly `longest` letters is fine, and a longer one raises `ValueError`. Keys are comparable only when they use the same `longest`.
- **Prime product:** `modulus` must be an int of at least 1. The empty word has product 1 before the reduction.
- **Live input:** `add` returns the new size of the group. `group_of` returns every stored anagram, with exact copies of the string included. It does not store the string that it is asked about.
