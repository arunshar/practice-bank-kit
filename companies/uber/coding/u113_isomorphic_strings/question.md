# u113: Check whether two strings match under a one-to-one letter swap

**Kind:** coding | **Topic:** arrays, hashing and prefix sums | **Roles:** SWE | **Level:** not stated | **Round:** phone screen | **Reported month:** Jan 2026 | **Mentions:** 1, marked as a single report | **Difficulty:** easy

**Source:** a reported Uber interview (Jan 2026). The page gives a full statement with two examples.

## Problem

You receive two strings `s` and `t` of equal length. Decide whether `s` can be turned into `t` by replacing characters under one fixed rule.

- Each character of `s` has one replacement, and every copy of that character gets the same replacement.
- Two different characters of `s` never have the same replacement.
- A character may be its own replacement.
- The order of the characters does not change.

Strings that are related in this way are called isomorphic. Write `is_isomorphic(s, t)`, which returns `True` or `False`. The source gives no function name, so this name is mine.

## Examples

Examples 1 and 2 come from the source, and the strings of example 3 come from its notes. The other examples are mine.

| # | `s` | `t` | Result | Reason |
|---|---|---|---|---|
| 1 | `egg` | `add` | `True` | `e` becomes `a`, and `g` becomes `d`. |
| 2 | `foo` | `bar` | `False` | `o` would need two replacements, `a` and `r`. |
| 3 | `ab` | `aa` | `False` | `a` and `b` would share the replacement `a`. |
| 4 | `ab` | `ba` | `True` | `a` and `b` replace each other. |
| 5 | `a1 a1` | `b b b` | `False` | `1` would become a space, and the space would become `b`, which is already the replacement of `a`. |

## Constraints

These limits come from the source.

- `1 <= len(s) <= 5 * 10^4`
- `len(t) == len(s)`
- Both strings may hold any valid ASCII character.

## Variants

- **Second build:** The practice notes of the source ask for two versions that work in different ways. Write `is_isomorphic_alternative(s, t)` with the same results as `is_isomorphic`.

The source shows no other variant. I added these two for practice.

- **Variant 1, many words:** You receive a list of words. Put two words in the same group exactly when they are isomorphic. Write `group_isomorphic(words)`, which returns a list of groups. For `["egg", "foo", "bar", "add", "car"]` the result is `[["egg", "foo", "add"], ["bar", "car"]]`.
- **Variant 2, letters and words:** You receive a string `pattern` and a list `words`. Decide whether each character of the pattern stands for one word, with different characters standing for different words. Write `matches_pattern(pattern, words)`. For `"abba"` and `["go", "stop", "stop", "go"]` the result is `True`. For `"abba"` and `["go", "go", "go", "go"]` it is `False`.

## Follow-ups

The source shows no follow-up question. Its practice notes ask for tests in which two characters meet at one character, in both directions. I added these questions.

1. Is the relation symmetric? If `s` can be turned into `t`, can `t` be turned into `s`?
2. The strings may hold any Unicode text. What changes?
3. Both strings are far larger than memory. Does your method still work?
4. The order of the characters no longer matters, so you may also rearrange `s`. How do you decide now?

## Assumptions

- **Unequal lengths:** The source promises equal lengths. The code returns `False` when the lengths differ. `matches_pattern` does the same when the pattern and the list have different lengths.
- **Empty input:** The source promises at least one character. Two empty strings give `True`, and so does an empty pattern with an empty list.
- **Characters:** Characters are compared exactly. Upper and lower case differ, and spaces and digits are ordinary characters. The code does not reject characters outside ASCII.
- **Order of groups:** In variant 1, groups come in the order of their first word. Inside a group, words keep their input order, and repeated words stay. An empty list gives an empty list, and empty words form a group of their own.
- **Types:** The code does not check the types of its arguments.
