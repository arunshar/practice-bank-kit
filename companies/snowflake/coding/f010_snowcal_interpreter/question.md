# f010: SnowCal mini language interpreter

**Metadata:** kind coding | topic stacks, queues and monotonic structures | roles SWE | level untagged | round phone screen and onsite coding | last reported Aug 2026 (other reports in May and Jul 2026) | mentions 3 | difficulty medium | frequency low

**Source:** a reported Snowflake interview (Aug 2026). The full question page was available. It showed no variants and no follow-ups, so those below are practice additions and are marked as such.

## Problem

SnowCal is a tiny language whose memory is one integer, `X`. `X` is 0 when a program starts. A program is a list of text lines, and each line holds one command.

| Command | Meaning |
|---|---|
| `ADD Y` | Increase `X` by the integer `Y`. |
| `MUL Y` | Multiply `X` by the integer `Y`. |
| `FUN F` | Open the definition of a function called `F`. |
| `END` | Close the definition that is open. |
| `INV F` | Call the function `F`. |

These rules come from the source:

- No two functions share a name.
- A definition cannot sit inside another definition.
- A function may be defined and never called.
- Every function named by an `INV` line exists in the program.
- Lines between `FUN` and `END` have no effect when they are read. They act on `X` only when the function is called.

You receive the whole program at once. Return the value of `X` after the last line.

```python
def run_program(program: Sequence[str]) -> int
```

## Examples

Examples 1 to 3 come from the source. The step notes on examples 2 and 3, and all of examples 4 to 6, are additions.

1. `["MUL 2", "ADD 3"]` returns `3`. `X` goes 0, 0, 3.
2. `["FUN INCREMENT", "ADD 1", "END", "INV INCREMENT", "MUL 2", "ADD 3"]` returns `5`. `X` goes 0, 1, 2, 5.
3. `["FUN INCREMENT", "ADD 1", "END", "FUN INCREMENT2", "ADD 1", "MUL 2", "END", "MUL 2", "INV INCREMENT2", "ADD 3", "INV INCREMENT"]` returns `6`. `X` goes 0, 0, 2, 5, 6.
4. `["FUN F", "ADD 7", "END"]` returns `0`, because nothing calls `F`.
5. `["INV F", "MUL 3", "FUN F", "ADD 2", "END"]` returns `6`. The call comes before the definition, which Assumption 1 allows.
6. `["FUN A", "ADD 1", "END", "FUN B", "INV A", "MUL 2", "INV A", "END", "INV B"]` returns `3`. One function calls another, which Assumption 2 allows.

## Constraints

- The program has 1 to 10,000 lines.
- Every line is one of the five commands above.
- $-1{,}000{,}000{,}000 \le Y \le 1{,}000{,}000{,}000$.
- Definitions are not nested.
- Added for this bank: the tests of `run_program` use programs whose numbers fit in memory.
- Added for this bank: raise `ValueError` for a program that breaks a rule. The Assumptions list gives the details.

## Variants

The source shows no variants. These three are practice additions.

1. **Remainder answer:** Return the final `X` modulo a positive integer, in the range 0 to `modulus - 1`.
   `run_program_modulo(program: Sequence[str], modulus: int) -> int`
2. **Fixed-width memory:** `X` is a signed 64-bit integer that wraps around on overflow. Return its final value.
   `run_program_int64(program: Sequence[str]) -> int`
3. **One line at a time:** The lines arrive one by one, and the caller may ask for `X` between any two lines. The source says that the real input is a complete list, and it advises you to confirm this first.
   `SnowCalSession()` with `execute(line: str) -> None` and a read-only `value`.

## Follow-ups

The source shows no follow-ups. These are likely ones, added for practice.

1. Functions may call other functions. How long can your program take on 10,000 lines, and can you do better?
2. How large can `X` become, and what would you do in Java or C++?
3. What happens when a function calls itself, directly or through others?
4. What changes in your design when lines arrive one at a time?
5. Suppose the language gains a conditional command, such as "skip the next line when `X` is negative". Which parts of your solution survive?

## Assumptions

1. **Call before definition:** The source does not settle this. `run_program` and its two variants allow it, because the whole list is available. `SnowCalSession` rejects it, because it has not seen the definition yet.
2. **Calls inside a function:** The source only forbids nested definitions. A body may contain `INV` lines here.
3. **Recursion:** The language has no condition, so a call cycle can never finish. Raise `ValueError` when the main program can reach a cycle. A cycle among functions that are never reached is harmless and is ignored.
4. **Size of X:** `X` is an exact integer with no upper limit in `run_program`.
5. **Missing function:** Raise `ValueError` for any `INV` of an unknown name, even inside a function that is never called.
6. **Line format:** A command and its argument are separated by exactly one space, and commands are uppercase. `Y` is an optional minus sign followed by ASCII digits, so `+5` is invalid and `007` is 7. Both ends of the range of `Y` are valid, and a value outside the range raises `ValueError`.
7. **Names:** A name is any nonempty text without whitespace. It is case sensitive, and it may equal a command word, as in `FUN ADD`.
8. **Broken structure:** Raise `ValueError` for a repeated function name, a nested `FUN`, an `END` with nothing open, and a definition that is still open at the end.
9. **Empty cases:** An empty function body does nothing. An empty program is outside the constraints, and it returns 0.
10. **Session errors:** When `execute` raises `ValueError`, the session stays exactly as it was before that line. A body line may call only functions whose definitions are already closed. A definition may still be open when the caller reads `value`, and its lines have not changed `value`.
11. **Modulus:** `modulus` must be an `int` of at least 1. Any other value, booleans included, raises `ValueError`. A modulus of 1 gives 0.
