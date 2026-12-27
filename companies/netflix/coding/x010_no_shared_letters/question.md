# x010: Count pairs of names that share no letters

**Kind:** coding. **Topic:** arrays, hashing and prefix sums. **Roles:** Software Engineer, Member, Commerce and Games. **Level:** L4 and L5, and one report does not state a level. **Round:** phone screen coding round, part 3 of 3. **Difficulty:** untagged. **Reported month:** Feb 2026 and Mar 2026, with comments on a Jan 2026 report and a trend guide from Apr 2026. **Mentions:** 2 in the trend guide, and three full reports describe it.

**Source:** reported Netflix interviews (Jan 2026 to Apr 2026).

## Problem

You receive a list of show names. Two names are compatible when no letter occurs in both of them.

Count the compatible pairs. A pair is two positions `i < j` in the list. Two equal names at different positions are two different elements, so each of them can form its own pairs.

The program form of the task has this input and output:

- Line 1 holds the integer `N`.
- Line 2 holds `N` names with spaces between them.
- The output is one integer, which is the number of compatible pairs.

Function names that the tests of this bank use:

- `count_disjoint_pairs(names)` returns the count for a list of names.
- `solve_text(text)` takes the whole input text and returns the answer as a string.

## Examples

These examples come from the source:

| Names | Answer | Compatible pairs |
|---|---|---|
| `apple banana peach kiwi` | 3 | (apple, kiwi), (banana, kiwi), (peach, kiwi) |
| `ab cd a bcd` | 3 | (ab, cd), (cd, a), (a, bcd) |
| `a aa aaa` | 0 | Every name uses the letter a. |
| `a b c d e` | 10 | All pairs work. |
| `abc def ghi jkl` | 6 | All pairs work. |
| `ab ac ad ae af ag` | 0 | Every name uses the letter a. |

The source prints 2 for `ab cd a bcd`. That value is wrong under its own rules, because the three listed pairs are all valid.

These examples are mine:

| Names | Answer | Reason |
|---|---|---|
| (empty list) | 0 | There is no pair. |
| `a a b b b` | 6 | Each of the two a names pairs with each of the three b names. |
| `ab ba aabb c` | 3 | Only the name c is compatible with the others. |

## Constraints

- $1 \le N \le 2 \cdot 10^5$. One report says that a discussion of this size is enough.
- Each name has 1 to 50 letters.
- Names use only the lowercase letters a to z.

## Variants

The first variant comes from the wording of the reports. The other two turn the source's follow-ups into code.

1. **Unique pairs:** Two reports ask for the number of unique pairs, and one of them lists the pairs. A comment on another report speaks of pairs of unique titles. Under this reading, a repeated name counts once. `count_unique_name_pairs(names)` returns the count, and `list_unique_name_pairs(names)` returns the pairs.
2. **Any characters:** `count_pairs_any_characters(names)` accepts every character. It must also finish within several seconds in Python for 200,000 names with mostly different letter sets, when the names use at most a few hundred different characters in total.
3. **Small alphabet:** `count_pairs_small_alphabet(names, alphabet)` receives the allowed characters as one string. It must be fast when there are at most about 16 of them, even when `N` is large.

## Follow-ups

The first three come from the source, and the last three are mine:

1. The direct comparison works. How do you make the check of two names much cheaper? (Mar 2026)
2. Can you reach about $O(n \log n)$? (Feb 2026)
3. What changes when the names use characters beyond a to z?
4. What changes when you must print every pair?
5. Names arrive one at a time. How do you keep the count current?
6. How do you test this in the shared editor?

## Assumptions

- **Pair rule:** The base problem counts index pairs. The reports also use the word unique, so the unique reading is variant 1. Both readings give 3 on the first example, so that example does not settle the question.
- **Unique means equal text:** Variant 1 compares names as text. The names `ab` and `ba` are different names, even though they use the same letters.
- **Order of the listed pairs:** The source gives no order. I order the pairs by the first position of the first name, and then by the first position of the second name.
- **Equal letter sets:** Two names with the same letters never form a pair in the base problem, because every name has at least one letter.
- **Empty names:** The base problem and variant 1 raise `ValueError` for an empty name. Variants 2 and 3 allow an empty name, and it is compatible with every other name, including another empty one.
- **Empty list:** The functions return 0 or an empty list. The text format needs `N` of at least 1, so `solve_text` raises `ValueError` for `N = 0`.
- **Other characters:** The base problem raises `ValueError` for any character outside a to z, including upper case. Variant 2 treats each code point as its own character, so `A` and `a` differ.
- **Alphabet argument:** Variant 3 raises `ValueError` when the alphabet repeats a character or when a name uses a character outside it.
- **Limits:** The code does not reject a list or a name that is longer than the stated limits.
- **Bad text input:** `solve_text` raises `ValueError` when `N` does not match the number of names, when `N` is not written in ASCII digits, or when more text follows line 2. Only the space separates names, and several spaces in a row count as one. A tab or any other character outside a to z is an error. Both `\n` and `\r\n` end a line, and blank lines at the end are allowed.
- **The comments on the Jan 2026 report:** They describe a third part that compares the characters of every two titles, but they do not state the pair rule. I treat it as this question, and that match is likely but not confirmed.
- **Collapsed panels:** The hint and test case panels were closed in the source pages, so there may be source tests that I have not seen.
