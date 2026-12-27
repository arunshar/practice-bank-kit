# a069: Valid parentheses

**Kind:** coding | **Topic:** stacks, queues and monotonic structures | **Roles:** SDE | **Level:** new grad | **Round:** phone interview | **Reported:** Aug 2026 | **Mentions:** 1 | **Difficulty:** not tagged | **Frequency:** not tagged

**Source:** a reported Amazon interview (Aug 2026). The candidate's own report gives only a one-line description. The full statement, one example and a worked solution come from the question card on the same page. The hints and test cases were not available.

## Problem

You receive a string `s` made of three kinds of brackets: round `()`, square `[]` and curly `{}`. Decide whether the brackets match up properly. The string is valid when all three rules hold:

- Every opening bracket is closed later by a closing bracket of the same kind.
- Brackets close in the right order, so a pair that opens inside another pair also closes inside it.
- Every closing bracket has its own opening bracket.

The input is one line that holds `s`. Print `true` when `s` is valid and `false` when it is not.

The base function is `is_valid(s)`, which returns a `bool`. The function `answer_line(line)` turns one input line into the text to print.

The same phone interview also had three behavioral questions, two questions about generative AI and two other coding questions. Practice this problem with a 10-minute timer, which is my suggestion.

## Examples

Example 1 comes from the source. I wrote the others.

| Example | Input | Output | Reason |
|---|---|---|---|
| 1 (source) | `()[]{}` | `true` | Three separate pairs each close correctly. |
| 2 (mine) | `{[()]()}` | `true` | Every inner pair closes before the pair around it. |
| 3 (mine) | `(]` | `false` | The kinds differ. |
| 4 (mine) | `([)]` | `false` | The counts are equal, but the pairs cross. |
| 5 (mine) | `((` | `false` | Two brackets never close. |
| 6 (mine) | `)(` | `false` | The first bracket closes nothing. |
| 7 (mine) | empty line | `true` | No bracket breaks a rule. |

## Constraints

The source states both limits:

- `0 <= len(s) <= 10^4`
- `s` holds only the six characters `(`, `)`, `[`, `]`, `{` and `}`.

## Variants

The source shows no variants. I added these five for practice.

1. **Report the problem:** `first_problem_index(s)` returns the 0-based index of the first closing bracket that breaks the rules. If no closing bracket does, it returns the index of the leftmost opening bracket that never closes. It returns `-1` for a valid string. For example, `([)]` gives 2, `()(()` gives 2 and `((` gives 0.
2. **Brackets inside other text:** `is_valid_in_text(text)` skips every character that is not one of the six brackets. For example, `f(a[0], {1: 2})` is valid and `f(a[0)]` is not.
3. **Round brackets only:** `is_valid_round(s)` accepts only `(` and `)`. Use a fixed number of integer variables.
4. **Three kinds with fixed memory:** `is_valid_fixed_memory(s)` gives the same answers as `is_valid`. It may read `s` as often as it likes, but it may keep only a fixed number of simple variables.
5. **Input in pieces:** `BracketStream` receives the string in chunks. `feed(chunk)` returns whether the text so far could still be completed into a valid string. `is_complete()` returns whether the text so far is already valid.

## Follow-ups

The source shows no follow-ups. These are likely ones that I added.

1. Why are three counters, one for each kind, not enough?
2. How would you support a new pair such as `<` and `>`?
3. How would you test this when the editor cannot run code?
4. Can a very large string be checked in parallel?
5. What would a real code editor need beyond this function?

## Assumptions

- **Empty string:** It is valid. The source allows length 0 but does not state the answer.
- **Other characters:** `is_valid`, `first_problem_index`, `is_valid_round` and `is_valid_fixed_memory` raise `ValueError` for any character outside their allowed set. They raise it even when an earlier bracket already breaks the rules. Spaces and non-ASCII brackets count as other characters.
- **Input type:** Anything that is not a `str` raises `ValueError`.
- **Length:** The functions do not enforce the limit of `10^4`, so longer strings also work.
- **Input line:** `answer_line` removes one line ending (`\n` or `\r\n`) and nothing else.
- **Two problems at once:** In `first_problem_index`, a bad closing bracket wins over an unclosed opening bracket, even when the opening bracket is further left. For example, `([)` gives 2.
- **Text variant:** `is_valid_in_text` does not understand quotes or comments, so a bracket inside a quoted string still counts.
- **Stream:** Once the text is broken, it stays broken. An empty chunk changes nothing. A bad chunk raises `ValueError` and leaves the state unchanged.
