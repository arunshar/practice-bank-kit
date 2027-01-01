# w006: Regular expression matching with dot and star

**Kind:** coding | **Topic:** dynamic programming on sequences, knapsack and intervals | **Roles:** SWE | **Level:** not stated for the role (the Jun 2026 reporter calls themselves junior) | **Round:** onsite coding (round 2 and held orally in Jun 2026, and one of two hard coding rounds of a virtual onsite in Jul 2026) | **Reported month:** Jun 2026 and Jul 2026 (last asked on 31 Jul 2026) | **Difficulty:** hard | **Mentions:** 2 (the question page labels it a single report)

**Source:** two reported Waymo interviews (Jun 2026 and Jul 2026).

**What the source gives:**

- **Jul 2026 question page:** It gives the full rules, three examples, solving notes and preparation advice. It gives no input limits, variants or follow-ups. It says that the interview named the problem as LeetCode 10, and it states no Waymo change.
- **Jun 2026 report:** It gives only a short summary of an oral round on matching a string against a pattern. A second candidate replied in Jul 2026 that they got the same question, and later called it the well-known regular expression matching problem.

The mention count stays at 2, because the source does not show whether the Jul 2026 reply and the Jul 2026 page describe the same interview.

**Trend guide:** The Q4 2026 trend guide lists this problem once, for a Jul 2026 onsite. It says that one July onsite ran it back to back with w026 and w029. The question page counts two hard coding rounds, and the w029 page says the same. The w026 entry records a conflict about its own round. The guide lists the Jun 2026 dictated round, which mixed a string problem with pattern matching, as a separate entry.

## Problem

You receive two strings, a text and a pattern. The source calls them `s` and `p`, and it gives no function name. Write `is_full_match(text, pattern)`, which returns True when the pattern describes the entire text and False otherwise.

Two pattern symbols are special:

- A dot `.` stands for exactly one character, and that character can be anything.
- A star `*` belongs to the single element directly before it, which is a character or a dot. The pair stands for zero or more copies of that element.

Every other pattern symbol stands for itself. A pattern that describes only part of the text does not count as a match.

The Jun 2026 round was oral, so be ready to explain your method, trace it by hand and state its cost before you write code.

## Examples

The first three examples come from the source. The other examples are mine.

| Text | Pattern | Result | Reason |
|---|---|---|---|
| `aa` (source) | `a` | False | The pattern describes one `a`, and the second `a` is left over. |
| `aa` (source) | `a*` | True | The star covers both copies of `a`. |
| `ab` (source) | `.*` | True | The star repeats the dot, and the two copies stand for `a` and `b`. |
| `stop` | `st.p` | True | The dot stands for `o`. |
| `stop` | `sto` | False | The `p` is left over. |
| `goo` | `go*o` | True | The star covers one `o` and leaves the other for the last element. |
| `g` | `go*` | True | The star covers zero copies of `o`. |
| `left` | `x*le*f*t` | True | `x*` covers nothing, and `e*` and `f*` cover one character each. |
| `lane` | `.*` | True | The copies of a dot may be different characters. |
| `lane` | `.*x` | False | The text does not end in `x`. |
| (empty) | `a*b*` | True | Both elements cover nothing. |

The preparation advice in the source names four kinds of case to drill. The cases below are mine, one group for each kind.

| Kind | Text | Pattern | Result | Reason |
|---|---|---|---|---|
| Empty strings | (empty) | (empty) | True | Nothing is left over on either side. |
| Empty strings | `a` | (empty) | False | The `a` is left over. |
| Empty strings | (empty) | `.` | False | A dot needs one character. |
| Zero copies | `b` | `a*b` | True | `a*` covers nothing. |
| Zero copies | `go` | `gx*o` | True | `x*` covers nothing in the middle. |
| Zero copies | `a` | `aa*` | True | The plain `a` takes the only character, and `a*` covers nothing. |
| Repeated starred elements | `aaa` | `a*a*` | True | The two elements can share the three copies in any way. |
| Repeated starred elements | `aba` | `a*b*a*` | True | Each element covers one character. |
| Repeated starred elements | `abab` | `a*b*a*` | False | The last `b` is left over. |
| Prefix only | `aab` | `a*` | False | The pattern describes `aa`, and the `b` is left over. |
| Prefix only | `stops` | `st.p` | False | The pattern describes `stop`, and the last `s` is left over. |

## Constraints

The source gives no limits. For practice, aim for these:

- The text and the pattern can each be empty.
- A text of 400 characters with a pattern of 200 starred elements must finish well under a second.
- A pattern of 40,000 symbols must not crash the program when the text is short.
- In Variant 2, a text of 3,000 copies of `a` with the pattern `a*b` must give its answer in under one second.
- The source does not discuss a star with no element before it. This bank treats it as an error, as the Assumptions state. Raise `ValueError` for it.

## Variants

The source reports no variants. These three are mine, for practice.

1. **More marks:** `is_full_match_extended(text, pattern)` also treats `+` as one or more copies and `?` as zero or one copy of the element before it. Text `goo` matches `go+`, text `g` does not, and both `color` and `colour` match `colou?r`.
2. **Match anywhere:** `contains_match(text, pattern)` uses the base rules and returns True when any contiguous piece of the text matches. Text `the lane ends` contains `l.ne`, and it does not contain `l.nd`.
3. **File-name patterns:** `is_glob_match(text, pattern)` uses different rules. Here `?` stands for exactly one character, and `*` stands on its own for any run of characters, including none. Text `run_07.log` matches `run_??.log` and `*.log`.

## Follow-ups

The source reports no interviewer follow-ups. The first six are mine, for practice. The seventh comes from the preparation advice in the source.

1. How much memory does your method need, and can you reduce it?
2. What happens to a plain try-every-choice solution on the text `aaaa...a` with the pattern `a*a*a*...b`?
3. How would you report which characters each pattern element covered?
4. How would you handle one pattern against a text that arrives one character at a time, or against millions of texts?
5. Can you make it faster for long patterns?
6. How would you test this function?
7. Before you write any code, can you say in one sentence what each intermediate result in your method means?

## Assumptions

- **Whole text:** The source states that the pattern must cover the text from its first character to its last. Only `contains_match` relaxes this.
- **Empty inputs:** An empty pattern matches only the empty text. The empty text matches a pattern only when every element can cover zero characters.
- **Zero-length pieces:** `contains_match` counts the empty piece. A pattern that can cover nothing is therefore found in every text, including the empty one.
- **Misplaced star:** A star at the start, or directly after another star, has no element to repeat. The code raises `ValueError`, even when the text alone would settle the answer. In Variant 1, the same rule covers `+` and `?`, so `a+?` is an error.
- **Repeated stars in Variant 3:** A star needs no element before it there, so `**` is valid and means the same as `*`.
- **Other symbols in Variant 3:** Every pattern symbol except `?` and `*` stands for itself there. A dot therefore matches only a dot.
- **Special symbols in the text:** The text has no special symbols. A `*` in the text is an ordinary character, and only a dot in the pattern can stand for it in the base problem. In Variant 3, `?` and `*` can stand for it.
- **Literals:** In the base problem, `+`, `?`, brackets and the backslash stand for themselves. There is no escape symbol, so a pattern cannot ask for a literal star or a dot that matches only a dot.
- **Characters:** Matching is case-sensitive. A dot also matches a newline. One character means one item of a Python string, and no alphabet is assumed.
- **Output:** The function returns only True or False. Follow-up 3 asks for more.
