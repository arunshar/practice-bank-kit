# q015: Group words that use the same letters

**Metadata:** kind: coding | topic: arrays, hashing and prefix sums | roles: SWE, full time | level: new grad | round: online assessment, one coding task | reported month: Aug 2026 | mentions: 1 | difficulty: untagged, and the reporter found it easy

**Source:** This is a reported Roblox interview (Aug 2026). The reporter says that the real task was an applied problem with a long description, and compares it to LeetCode 49, Group Anagrams. The long description is not available. The statement below follows a clean problem card on the same page, which may be a reconstruction. The hint and test case panels of that card were closed. Part of the answer is reused from the amazon bank (a023).

## Problem

You get $n$ words made of lowercase English letters. Two words are anagrams when they use the same letters, and each letter occurs the same number of times in both. Split the words into groups so that two words share a group exactly when they are anagrams.

Write two functions:

- `group_anagrams(words)` returns a list of groups, and each group is a list of words.
- `solve_text(text)` takes the whole input text and returns the text to print.

**Input format:** The first line holds $n$. Each of the next $n$ lines holds one word.

**Output format:** Print one line per group, with spaces between the words of the group. Any order of the groups is accepted, and so is any order inside a group.

## Examples

The first example comes from the source. The others are mine.

**Example 1:** The input text is

```
6
eat
tea
tan
ate
nat
bat
```

One valid output is

```
eat tea ate
tan nat
bat
```

**More examples for `group_anagrams`:**

| `words` | Result |
|---|---|
| `["", "x", "", "x", "y"]` | `[["", ""], ["x", "x"], ["y"]]` |
| `["aab", "abb", "ab", "bba", "baa"]` | `[["aab", "baa"], ["abb", "bba"], ["ab"]]` |
| `[]` | `[]` |

**Text with empty words:** `solve_text("4\nab\n\nba\n\n")` returns `"ab ba\n "`. The second output line is one space, because it joins two empty words.

## Constraints

These limits come from the source:

- $1 \le n \le 10^4$.
- Each word has 0 to 100 letters, so a word can be empty.
- Words hold only the letters a to z.

## Variants

1. **Applied version:** The real task wrapped the grouping in a longer story, and the story is not known. This stand-in is mine. Each player record is a pair of a name and a list of avatar items, and an item can occur more than once. Group the players who wear the same items the same number of times, in any order. The bank's name is `group_by_contents(records)`. For the records `("ana", ["hat", "cape", "hat"])`, `("bo", ["cape", "hat"])`, `("cy", ["hat", "hat", "cape"])`, `("di", [])` and `("eli", ["hat", "cape"])`, the result is `[["ana", "cy"], ["bo", "eli"], ["di"]]`.
2. **Any characters:** Strings may now hold any text, with capitals, spaces and accents. This variant is mine. The bank's names are `group_anagrams_baseline(strings)` for the simplest practical version and `group_anagrams_any_text(strings)` for the better one. For `["Tea", "eat", "né", "én", "a b", "b a", "ab"]` the result is `[["Tea"], ["eat"], ["né", "én"], ["a b", "b a"], ["ab"]]`.

## Follow-ups

The source reports no follow-up. These are mine.

1. **Live input:** Words arrive one at a time, and a caller may ask for the stored anagrams of a word at any moment. The bank's name is `LiveAnagramGroups` with `add(text)`, `group_of(text)` and `groups()`.
2. **Product of primes:** Someone gives each letter its own prime number and compares the products. When does this fail?
3. **Real Unicode text:** What does "the same letters" mean for accents and emoji?
4. **Too much data for one machine:** How do you group the words across many machines?

## Assumptions

- **Output order:** The source accepts any order. This bank fixes one, so that the tests can check it exactly. Groups come in the order of their first member in the input, and words inside a group keep their input order. This gives the output shown in Example 1.
- **Empty words:** All empty words form one group. In the input text, an empty line among the $n$ word lines is an empty word. A group of $m$ empty words prints as $m - 1$ spaces.
- **Duplicates:** Every copy of a word is kept, and copies share a group.
- **Size limits:** The code does not enforce the upper limits. `group_anagrams([])` returns `[]`, but `solve_text` raises `ValueError` when $n$ is 0, because the source says that $n$ is at least 1.
- **Input text:** The first line must hold only the ASCII digits 0 to 9. Windows line ends count as plain newlines. The newline after the last word may be missing. Extra blank lines at the end are ignored. Any other mismatch between $n$ and the number of words raises `ValueError`.
- **Output text:** `solve_text` returns no final newline.
- **Invalid words:** `group_anagrams` raises `ValueError` for any character outside a to z. Every version raises it for an item that is not a string, and for one bare string in place of a collection.
- **Any characters:** Characters are Python code points and are compared exactly. Case, spaces and punctuation count.
- **Records:** Names are unique, and a repeated name raises `ValueError`. Items are compared as whole strings, so `["ab", "c"]` and `["a", "bc"]` differ. An empty item list is valid and matches only other empty lists.
- **Live input:** `add` returns the new size of the group. `group_of` returns every stored anagram, with exact copies included, and it does not store the word that it is asked about.
