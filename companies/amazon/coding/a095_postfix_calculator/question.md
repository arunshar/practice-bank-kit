# a095: Postfix notation calculator

**Kind:** coding | **Topic:** stacks, queues and monotonic structures | **Roles:** SWE | **Level:** not stated | **Round:** 45 minutes, and the stage is not stated | **Reported:** month not stated | **Mentions:** 1 | **Difficulty:** medium | **Frequency:** single report

**Source:** a reported Amazon interview (month not stated). Only a two-sentence summary was available. It asks for a basic calculator for postfix notation. It also warns that the operators, integer division, negative numbers and invalid tokens were barely described, so you must agree on the grammar before you code. The rest of this page is my completion of the standard problem. LeetCode 150 is the closest public problem, and that match is also mine.

## Problem

In postfix notation, an operator comes after the values it works on. The usual expression `3 + 4` becomes `3 4 +`, and `(3 + 4) * 2` becomes `3 4 + 2 *`. Postfix needs no parentheses and no precedence rules.

Write `evaluate_postfix(expression)`. The input is a string of tokens separated by whitespace, and the function returns the integer value of the expression.

- A number is one or more digits with an optional leading minus sign, such as `12` or `-7`.
- An operator is `+`, `-`, `*` or `/`. It uses the two closest values before it that have not been used yet. The earlier value is the left operand, so `7 2 -` is 5.
- Division gives an integer and drops the fractional part, so it rounds toward zero.
- An expression is valid when every operator has two values and exactly one value remains at the end.

Raise `ValueError` for an invalid expression and `ZeroDivisionError` for a division by zero.

## Examples

The source shows no examples. All of these are mine.

| Expression | Result | Reason |
|---|---|---|
| `3 4 + 2 *` | `14` | This is `(3 + 4) * 2`. |
| `7 2 -` | `5` | The earlier value is on the left. |
| `5 1 2 + 4 * + 3 -` | `14` | This is `5 + (1 + 2) * 4 - 3`. |
| `-7 2 /` | `-3` | The exact value is -3.5, and it rounds toward zero. |
| `42` | `42` | A single number is a valid expression. |
| `1 +` | `ValueError` | The operator has only one value. |
| `1 2` | `ValueError` | Two values remain at the end. |
| `4 0 /` | `ZeroDivisionError` | The divisor is zero. |

## Constraints

The source gives no limits. These limits are mine.

- The expression has up to 100,000 tokens.
- The values can grow past 64 bits, and the result must still be exact.
- Do not call `eval` or any other expression parser from a library.

## Variants

The source shows no variants. I added these because its summary leaves the same points open.

1. **Token list and rounding rule:** Write `evaluate_tokens(tokens, division)`. The tokens arrive already split. The `division` argument is `"truncate"` (round toward zero) or `"floor"` (round down). `evaluate_postfix` takes the same optional argument.
2. **Exact division:** Write `evaluate_exact(expression)`, which returns a `Fraction` and never rounds. For example, `1 3 / 3 *` is exactly 1.
3. **New operators:** Write `evaluate_with_operators(tokens, operators)`. The caller supplies a table from each operator's name to its number of operands and its function. This makes a unary negation such as `5 neg` possible.
4. **Interactive calculator:** Write a class `PostfixCalculator` that accepts one token at a time with `enter(token)` and shows the latest value. A rejected token must leave the calculator unchanged.
5. **Ordinary notation:** Write `infix_to_postfix(tokens)`, which converts a token list such as `( 3 + 4 ) * 2` into postfix.

## Follow-ups

The source shows no follow-ups. These are the ones I would expect.

1. How do you tell a negative number from a subtraction?
2. What changes if every value must fit in a signed 32-bit integer?
3. How would you report errors so that a user can fix the expression?
4. The expression is too long for memory and arrives as a stream. What can you still do?
5. The same expression has variables and must be evaluated for millions of inputs. What would you do?
6. How would you test this function?

## Assumptions

- **Separators:** Any run of whitespace that `str.split()` recognizes separates two tokens. Leading and trailing whitespace is ignored. `3 4+` is invalid, because `4+` is one unknown token.
- **Numbers:** Only the ten ASCII digits count as digits. Leading zeros are allowed, so `007` is 7. `-0` is 0. The forms `+5`, `--5`, `1.5` and `1_000` are invalid.
- **Minus sign:** The token `-` alone is a subtraction. A minus sign joined to digits is part of a number.
- **Division:** `"truncate"` is the default. The two rules differ only when the exact quotient is negative and not whole. Any other rule name raises `ValueError`.
- **Zero divisor:** A division by zero raises `ZeroDivisionError`, even when the numerator is also zero.
- **Empty input:** An empty expression, or one with only whitespace, raises `ValueError`.
- **Several errors:** The function reads from left to right and raises the first error that it meets. Leftover values are checked last.
- **Wrong types:** An expression that is not a string raises `ValueError`. A token that is not a string also raises `ValueError`. Passing one bare string as the token list raises `ValueError`, because Python would split it into characters.
- **Integer size:** Values are Python integers and do not overflow. Python's own limit rejects a single number with more than 4,300 digits by default, and that is also a `ValueError`.
- **Operator table:** An operand count is an integer of at least 1. A name must be a non-empty string with no whitespace, and it must not look like a number. The function must be callable. A bad table raises `ValueError`, even if the expression does not use the bad entry. The four basic operators exist there only if the caller supplies them.
- **Interactive calculator:** `enter` returns the most recent value after the token is applied. `result()` returns the value only when exactly one value is waiting. Otherwise it raises `ValueError`. `pending()` returns a new list of the waiting values, oldest first. Division truncates.
- **Ordinary notation:** `*` and `/` bind tighter than `+` and `-`, and operators of equal strength group from the left. The tokens are the same numbers, the four operators, `(` and `)`. A minus sign in front of a parenthesis is not supported. A bad expression raises `ValueError`. Number tokens are copied unchanged.
