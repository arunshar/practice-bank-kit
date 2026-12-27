# w006: Regular expression matching with dot and star

**Kind:** coding | **Topic:** dynamic programming on sequences, knapsack and intervals | **Roles:** SWE | **Level:** not stated for the role (the reporter calls themselves junior) | **Round:** onsite coding round 2, held orally | **Reported month:** Jun 2026 (a second candidate replied in Jul 2026) | **Mentions:** 2

**Source:** a reported Waymo interview (Jun 2026).

**Trend guide:** The Q4 2026 trend guide lists this problem once, for a Jul 2026 onsite. It says that one July onsite ran it back to back with w026 and w029. It lists the Jun 2026 dictated round, which mixed string dynamic programming with pattern matching, as a separate entry.

**What the source gives:** Only a short summary was available. The first candidate reported an oral round on matching a string against a pattern. A second candidate said they got the same question, and later called it the well-known regular expression matching problem. The statement below follows the standard form of that problem. The source shows no examples, limits, variants or follow-ups.

## Problem

You receive two strings, a text and a pattern. Write `is_full_match(text, pattern)`, which returns True when the pattern describes the entire text and False otherwise.

Two pattern symbols are special:

- A dot `.` stands for exactly one character, and that character can be anything.
- A star `*` belongs to the single element directly before it, which is a character or a dot. The pair stands for zero or more copies of that element.

Every other pattern symbol stands for itself. A pattern that describes only part of the text does not count as a match.

The round was oral, so be ready to explain your method, trace it by hand and state its cost before you write code.

## Examples

All of these examples are mine, because the source shows none.

| Text | Pattern | Result | Reason |
|---|---|---|---|
| `stop` | `st.p` | True | The dot stands for `o`. |
| `stop` | `sto` | False | The `p` is left over. |
| `goo` | `go*o` | True | The star covers one `o` and leaves the other for the last element. |
| `g` | `go*` | True | The star covers zero copies of `o`. |
| `left` | `x*le*f*t` | True | `x*` covers nothing, and `e*` and `f*` cover one character each. |
| `lane` | `.*` | True | The copies of a dot may be different characters. |
| `lane` | `.*x` | False | The text does not end in `x`. |
| (empty) | `a*b*` | True | Both elements cover nothing. |

## Constraints

The source gives no limits. For practice, aim for these:

- The text and the pattern can each be empty.
- A text of 400 characters with a pattern of 200 starred elements must finish well under a second.
- A pattern of 40,000 symbols must not crash the program when the text is short.
- A star with no element before it is an error, as the Assumptions state. Raise `ValueError` for it.

## Variants

The source reports no variants. These three are mine, for practice.

1. **More marks:** `is_full_match_extended(text, pattern)` also treats `+` as one or more copies and `?` as zero or one copy of the element before it. Text `goo` matches `go+`, text `g` does not, and both `color` and `colour` match `colou?r`.
2. **Match anywhere:** `contains_match(text, pattern)` uses the base rules and returns True when any contiguous piece of the text matches. Text `the lane ends` contains `l.ne`, and it does not contain `l.nd`.
3. **File-name patterns:** `is_glob_match(text, pattern)` uses different rules. Here `?` stands for exactly one character, and `*` stands on its own for any run of characters, including none. Text `run_07.log` matches `run_??.log` and `*.log`.

## Follow-ups

The source reports no follow-ups. These six are mine, for practice.

1. How much memory does your method need, and can you reduce it?
2. What happens to a plain try-every-choice solution on the text `aaaa...a` with the pattern `a*a*a*...b`?
3. How would you report which characters each pattern element covered?
4. How would you handle one pattern against a text that arrives one character at a time, or against millions of texts?
5. Can you make it faster for long patterns?
6. How would you test this function?

## Assumptions

- **Whole text:** The pattern must cover the text from its first character to its last. Only `contains_match` relaxes this.
- **Empty inputs:** An empty pattern matches only the empty text. The empty text matches a pattern only when every element can cover zero characters.
- **Zero-length pieces:** `contains_match` counts the empty piece. A pattern that can cover nothing is therefore found in every text, including the empty one.
- **Misplaced star:** A star at the start, or directly after another star, has no element to repeat. The code raises `ValueError`, even when the text alone would settle the answer. In Variant 1, the same rule covers `+` and `?`, so `a+?` is an error.
- **Repeated stars in Variant 3:** A star needs no element before it there, so `**` is valid and means the same as `*`.
- **Special symbols in the text:** The text has no special symbols. A `*` in the text is an ordinary character, and only a dot in the pattern can stand for it in the base problem.
- **Literals:** In the base problem, `+`, `?`, brackets and the backslash stand for themselves. There is no escape symbol, so a pattern cannot ask for a literal star or a dot that matches only a dot.
- **Characters:** Matching is case-sensitive. A dot also matches a newline. One character means one item of a Python string, and no alphabet is assumed.
- **Output:** The function returns only True or False. Follow-up 3 asks for more.
