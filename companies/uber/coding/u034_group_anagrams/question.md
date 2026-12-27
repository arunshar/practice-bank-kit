# u034: Group anagrams

**Kind:** coding | **Topic:** arrays, hashing and prefix sums | **Roles:** Software Engineer (SWE), full time | **Level:** Senior | **Round:** phone interview | **Reported month:** Jun 2026 | **Difficulty:** not tagged | **Mentions:** 1

**Source:** a reported Uber interview (Jun 2026). The report itself is short. It asks for the grouping with the best running time, the space cost and a plan for large data. The input format, the output order, the limits and the example come from a problem card on the same page. The source gave no hint and no test cases. Part of the answer is adapted from the amazon bank (a023).

## Problem

You receive an array of strings `strs`. Two strings are anagrams when they hold the same characters and each character occurs the same number of times in both. Put the strings into groups so that two strings share a group exactly when they are anagrams, and return the groups. The solution should have the best running time that you can reach.

Write `group_anagrams(strs)`, which returns a list of groups. Each group is a list of strings. A string that occurs several times in the input occurs the same number of times in the output.

The problem card fixes the output so that a program can check it:

- Sort the strings inside each group in lexicographic order.
- Sort the groups by their first string.

## Examples

The first example comes from the source. The others are mine.

| `strs` | Result |
|---|---|
| `["eat", "tea", "tan", "ate", "nat", "bat"]` | `[["ate", "eat", "tea"], ["bat"], ["nat", "tan"]]` |
| `["", "x", "", "x", "y"]` | `[["", ""], ["x", "x"], ["y"]]` |
| `["bba", "aab", "ab", "abb", "baa"]` | `[["aab", "baa"], ["ab"], ["abb", "bba"]]` |
| `[]` | `[]` |

## Constraints

These limits come from the source:

- $1 \le n \le 100000$, where $n$ is the number of strings.
- Each string has 0 to 100 characters, so empty strings can occur.
- All strings together have at most 1000000 characters.
- Every string holds only lowercase English letters.

## Variants

1. **Text input and output (from the source):** The first line of the input is $n$, and each of the next $n$ lines holds one string. Print the groups as a JSON-style 2D array. The bank's name is `solve_text(text)`, which returns the line to print. For the first example, the input is `6`, `eat`, `tea`, `tan`, `ate`, `nat`, `bat` on separate lines. The output is `[["ate", "eat", "tea"], ["bat"], ["nat", "tan"]]`.
2. **Any characters (mine):** The strings may now hold any Unicode text. The bank's name is `group_anagrams_any_text(strs)`. For `["eat", "Tea", "én", "né", "b a", "ab", "a b"]`, the result is `[["Tea"], ["a b", "b a"], ["ab"], ["eat"], ["né", "én"]]`.
3. **Compare with a simple version (mine):** Write the simplest good version first, and compare its cost with your best one. The bank's name is `group_anagrams_baseline(strs)`, and it accepts any characters.

## Follow-ups

The first two come from the source. The source page gives no answer to the second one. The other two are mine.

1. **Space:** What is the space complexity of your solution?
2. **Very large data:** How would you handle a very large data set? The bank adds a coding task for the one-machine case, `group_large_file(input_path, output_path, work_folder, parts)`. The input file has the text format of variant 1. The output file gets one JSON group per line, and the function returns the number of groups.
3. **Live input:** Strings now arrive one at a time, and a caller may ask for the stored anagrams of a string at any moment. The bank's name is `LiveAnagramGroups` with `add(text)`, `group_of(text)` and `groups()`.
4. **Product of primes:** Someone proposes to give each letter its own prime and to identify a group by the product. What can go wrong?

## Assumptions

- **Output order:** The sorted order is a rule of the problem card, and the interview report does not mention it. This bank follows it in every function that returns groups. Order means Python string order, so a prefix comes before a longer string and characters compare by code point.
- **Ties:** Two groups cannot have the same first string, because equal strings share a group. The order is therefore unique.
- **Character set:** `group_anagrams`, `solve_text` and `group_large_file` accept only the letters a to z. Any other character raises `ValueError`. The other functions accept any string and compare characters exactly, by code point. Case and spaces count.
- **Empty strings:** All empty strings form one group. An empty collection returns `[]`, although the source starts at $n = 1$.
- **Duplicates:** A string is an anagram of itself, and every copy is kept.
- **Limits:** The code does not reject input that is larger than the stated limits.
- **Invalid input:** One bare string in place of a collection raises `ValueError`, and so does any item that is not a string.
- **First line of the text:** It holds only ASCII digits, without spaces or a sign. Anything else raises `ValueError`.
- **Number of lines:** Too few or too many strings raise `ValueError`. Extra blank lines at the end are ignored. The newline after the last string may be missing, so `2`, newline, `a`, newline means `a` and one empty string.
- **Large files:** The groups may be written in any order, but the strings inside each group are sorted. `parts` must be an int of at least 1, and a bool is rejected. When the input is invalid, the output file stays as it was.
- **Live input:** `add` returns the new size of the group. `group_of` returns every stored anagram, oldest first, with exact copies of the string included. It does not store the string that it is asked about.
