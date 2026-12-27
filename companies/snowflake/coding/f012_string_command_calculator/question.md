# f012: Calculator driven by string commands, with user functions

**Metadata:** kind coding | topic stacks, queues and monotonic structures | roles SWE (one variant is General Backend) | level untagged | round phone screen and onsite coding, 45 minutes | reported Oct 2026 | difficulty medium | mentions 2

**Source note:** This is a reported Snowflake interview (Oct 2026). The source shows the base task and the order of the function stages. Its follow-up panels were closed, so only their titles were available. It shows no outputs and no syntax for nesting or for functions. The syntax below is therefore a choice made for this bank.

## Problem

You are building a small calculator that reads text commands. Each command holds an operator and a number, separated by blanks. The operators are `ADD`, `SUB`, `MULT` and `DIV`.

The calculator keeps one running total, which starts at 0 unless the caller gives another start value. Each command changes the total, in the order in which the commands arrive. No operator binds tighter than another.

Implement `running_totals(commands, start=0)`. It returns a list with the total after each command.

## Examples

The four commands in the first row come from the source. The source gave no outputs, so every output and every other row was worked out for this bank.

| Commands | Start | Result |
|---|---|---|
| `ADD 2`, `SUB 5`, `MULT 3`, `DIV 4` | 0 | `[2, -3, -9, -9/4]` |
| `ADD 2`, `ADD 3`, `MULT 4` | 0 | `[2, 5, 20]` |
| `MULT 3`, `MULT 4` | 0 | `[0, 0]` |
| `MULT 3`, `MULT 4` | 1 | `[3, 12]` |
| no commands | 0 | `[]` |
| `ADD 1`, `DIV 0` | 0 | raises `ZeroDivisionError` |
| `POW 2` | 0 | raises `ValueError` |

## Constraints

The source gives no size limits. This bank uses these limits:

- A program can hold tens of thousands of commands.
- Brackets and call chains in the variants can be 20,000 levels deep.
- Results are exact, so `ADD 1`, `DIV 3`, `MULT 3` ends at exactly 1. The code returns `fractions.Fraction` values, which compare equal to integers.

## Variants

The source describes variants 2 to 5 as stages of one General Backend phone screen, in this order. They use the class `Calculator(start=0)`. Its method `execute(command)` runs one command and returns the total. Its method `run(commands)` runs several commands and returns the total. Its property `total` gives the current total, and `evaluate(name, value)` applies one function to a value without changing the total.

1. **Nested operand:** The operand can be a bracketed list of commands with `;` between them. The calculator works out the list first, starting from 0, and then uses the result as the operand. For example, `ADD 4` and then `MULT (ADD 2; ADD 3)` gives 20.
2. **Named functions:** `DEF step (ADD 1; MULT 2)` defines a function, and `CALL step` applies its body to the current total. From 0, one call gives 2 and a second call gives 6. The interviewer said at the start that definitions inside definitions were not needed.
3. **Functions that call functions:** A body may contain `CALL`. With `DEF inc (ADD 1)`, `DEF twice (CALL inc; CALL inc)` and `DEF mix (CALL twice; MULT 10)`, calling `mix` from 3 gives 50.
4. **Complexity, then a faster version:** State the cost of expanding every nested call again each time. The source puts it at roughly $O(2^N)$ for one evaluation with input length $N$, and $O(M \cdot 2^N)$ for $M$ outer evaluations. Then make it fast.
5. **Definitions inside definitions:** A body may contain `DEF`. With `DEF outer (DEF inner (MULT 3); CALL inner; ADD 1; CALL inner)`, calling `outer` from 2 gives 21, and `inner` is unknown outside `outer`. Little time was left in the reported round, and a spoken design was accepted.
6. **Precedence:** The source warns that a precedence rule would turn the task into a full expression evaluator. Implement the flat case as `total_with_precedence(commands, start=0)`, which returns one final value. `ADD 2`, `ADD 3`, `MULT 4` then gives 14.

## Follow-ups

The first four come from titles in the source. The rest were added for this bank.

1. How do you evaluate an operand that is itself a list of commands?
2. How do functions call other functions, and what goes wrong with undefined names and cycles?
3. What does nested calling cost, and how do you bring the cost down?
4. How would you support a function defined inside another function?
5. What changes if `DIV` must return an integer?
6. What changes if a function can be redefined?
7. What changes if a nested operand can read the current total?
8. How would you handle a very long command stream, or several threads?

## Assumptions

1. **Start value:** The total starts at 0. The caller passes 1 for a sequence that only multiplies.
2. **Order:** Commands apply from left to right with no precedence, except in variant 6.
3. **Division:** Division is exact. A zero divisor raises `ZeroDivisionError`, also when a nested operand works out to 0. A function that divides by zero fails when it is called. Defining it is allowed.
4. **Unknown or malformed input:** The code raises `ValueError`. The source leaves open whether to raise or to keep the total. A failed command leaves the total and the functions as they were, and earlier commands stay applied.
5. **Numbers:** A number is an optional sign, ASCII digits, and an optional point with more ASCII digits. `.5`, `1.`, `1e3` and `1/2` are malformed. The tests use no number with more than 4300 digits, which is Python's default conversion limit.
6. **Start and `evaluate` values:** They must be `int` or `Fraction`. Booleans, floats and strings raise `ValueError`.
7. **Text layout:** Tokens are separated by spaces, tabs or line breaks. Brackets and `;` need no blanks around them. Operators are upper case, and each string holds exactly one command.
8. **Empty lists:** An empty program leaves the start value. An empty operand `()` is 0, and an empty function body leaves the total unchanged. A leading or trailing `;` is malformed.
9. **Nested operand start:** A nested operand starts from 0 even when the calculator started from another value. It may contain `CALL`, but it may not contain `DEF`.
10. **Function names:** A name is an ASCII letter or underscore, then letters, digits or underscores. The six command words are reserved.
11. **When names are resolved:** A body may name a function that is defined later. The name must exist when the call runs, or the call raises `ValueError`.
12. **Redefinition and recursion:** A second definition of a name in the same scope raises `ValueError`. A function that reaches itself raises `ValueError` when it is called, because no command can stop the recursion.
13. **Scope:** A name refers to the nearest definition around the place where the `CALL` is written. Inner functions can hide outer ones. The definitions in a body take effect before its first command.
14. **Non-numeric nested result:** The grammar cannot produce one, because every operand is a number or a list of commands on a number.
