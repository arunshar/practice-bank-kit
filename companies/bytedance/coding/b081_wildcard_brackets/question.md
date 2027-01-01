# b081: Valid parentheses with a wildcard

**Kind:** coding | **Topic:** stacks, queues and monotonic structures | **Roles:** SWE | **Level:** not stated (the one linked report is about a full-time role) | **Round:** phone screen or onsite coding, 60 minutes | **Reported month:** Jan 2026 | **Mentions:** 1 | **Frequency:** single report | **Difficulty:** medium

**Source:** a reported ByteDance interview (Jan 2026). This entry uses the full page. The page gives both function signatures, the meaning of the wildcard and one follow-up. The page does not name LeetCode 678, but the base task is the same.

**Shape of the round:** The candidate had to write their own test cases and run them in the chosen editor, which was Lark in the reported round.

## Problem

You get a string `s` that holds only `(`, `)` and `*`. Each `*` is a wildcard, and you choose its meaning separately from the other wildcards. It can act as `(`, it can act as `)`, or it can act as nothing at all.

Return `True` when at least one set of choices turns `s` into a valid parenthesis string. Return `False` when no set of choices does.

A parenthesis string is valid when both of these rules hold:

1. Every `)` closes a `(` that comes before it, and each `(` is closed at most once.
2. No `(` is still open at the end.

```python
def checkValidString(s: str) -> bool: ...
def allValidStrings(s: str) -> List[str]: ...
```

The first function is the base task. The second one belongs to follow-up 1. Both signatures come from the source.

## Examples

The source gives no pairs of input and output. Its notes name `"(*))"` as an input that shows a common bug. All the results and reasons below were written for this bank.

| Input | Output | Reason |
|---|---|---|
| `""` | `True` | There is nothing to match. |
| `"()"` | `True` | One pair opens and closes. |
| `"*"` | `True` | The wildcard acts as nothing. |
| `"(*)"` | `True` | The wildcard acts as nothing, which gives `()`. |
| `"(*))"` | `True` | The wildcard acts as `(`, which gives `(())`. |
| `"((*)"` | `True` | The wildcard acts as `)`, which gives `(())`. |
| `"*("` | `False` | Only a character on the right can close the last `(`. |
| `"*)("` | `False` | The wildcard can fix the `)`, but the last `(` stays open. |
| `"())*"` | `False` | The second `)` has nothing before it to close. |

## Constraints

The source gives no limits. This bank uses these limits for practice:

- The length $n$ of the input is between 0 and 200,000 for the base problem.
- The nesting can be deep, and Python's default recursion limit is 1000.
- For the version with several bracket types, $n$ is at most 200.
- When all valid strings are listed, the size of the output is the practical limit.

## Variants

The source shows no variant. These four were written for this bank.

1. **Return one string:** Return a valid string of the smallest possible length, or `None` when there is none. Write `shortest_valid_string(text)`.
2. **Count the choices:** Return how many sets of choices make the string valid. Write `count_assignments(text)`. For `"***"` the answer is 4, although those choices give only two different strings.
3. **Several bracket types:** The string also holds `[`, `]`, `{` and `}`, and a wildcard can act as any one of the six brackets or as nothing. Write `can_be_valid_multi_type(text)`. For example, `"([*)"` gives `True` and `"(*]"` gives `False`.
4. **Input in chunks:** The text arrives in pieces and does not fit in memory. Write `can_be_valid_stream(chunks)`.

## Follow-ups

The first follow-up comes from the source. Number 5 comes from the way in which the reported round was run, and number 2 comes from its notes. The other two were written for this bank.

1. **List every valid string (from the source):** Return every distinct valid string that the input can produce when each wildcard is replaced. Write `allValidStrings(s)`. In the examples of this bank, `"(*)*"` gives `["(())", "()"]`, `"****"` gives `["", "(())", "()", "()()"]`, and `"*("` gives `[]`. Also write a simple version, `list_valid_strings_backtracking(text)`, which returns the same list and may use recursion.
2. **Output size (from the source notes):** How does the number of strings grow with the number of wildcards, and how can the search avoid useless work? How many strings can the list hold, and what do you do when it is too large to store? Write `iter_valid_strings(text)`.
3. **The low value:** The one-pass solution raises its low value back to zero. Why is that correct, and which input breaks the code without it?
4. **Two stacks:** Can you solve the base problem with stacks, and why is it safe to match a `)` with a real `(` first? Write `can_be_valid_two_stacks(text)`.
5. **Testing (from the source):** Write four or five test cases of your own, and run them in the editor. Which cases do you choose, and how do you check a long list of results?

## Assumptions

1. **Wildcard meaning:** One `*` stands for at most one character. It never stands for two or more brackets.
2. **Empty string:** The empty string is valid. The source does not state it.
3. **Other characters:** The source promises only the three characters. In this bank, every character outside the stated set raises `ValueError`. This covers letters, spaces, line breaks and full-width brackets. In the base problem, square and curly brackets raise it too.
4. **Order of the checks:** The functions that take a whole string check all characters first. So `"))x"` raises `ValueError` and does not return `False`.
5. **Chunks:** `can_be_valid_stream` stops reading once the answer is certain to be `False`, so it does not report a bad character after that point. A chunk can be empty, and no chunks at all count as the empty string.
6. **Equal strings:** The source asks for distinct strings, so each different string is reported once.
7. **Output order:** The source does not give an order. This bank uses sorted order, where `(` comes before `)` and a prefix comes before a longer string.
8. **No answer and the empty answer:** `allValidStrings` returns `[]` when nothing is valid and `[""]` when only the empty string is valid. In the same way, `shortest_valid_string` returns `None` or `""`.
9. **Ties for the shortest string:** Any valid string of the smallest length is accepted.
10. **Counting:** `count_assignments` counts choices, so two choices that give equal strings count twice.
