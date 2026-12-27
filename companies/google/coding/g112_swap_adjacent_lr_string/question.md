# g112: Swap Adjacent in LR String (LC 777)

**Metadata:** kind coding, topic two pointers and sliding window, roles not stated, level not stated, round not stated, reported month not stated, mentions 1.

## Problem

Only a title was available for this question. It appears in a list of further Google problems. The statement below is the standard form of the problem, restated for this bank. It is not a report of what an interviewer asked.

You get two strings, `start` and `result`. They have the same length and use only the letters `L`, `R` and `X`.

One move changes the current string in one of two ways:

- It replaces one adjacent pair `XL` with `LX`.
- It replaces one adjacent pair `RX` with `XR`.

You may make any number of moves, including none. Return `True` if the moves can turn `start` into `result`, and `False` otherwise.

## Examples

Examples 1 and 2 are the standard form examples. Examples 3 to 6 were written for this bank. No example comes from a source.

| # | start | result | output |
|---|-------|--------|--------|
| 1 | `RXXLRXRXL` | `XRLXXRRLX` | `True` |
| 2 | `X` | `L` | `False` |
| 3 | `XXL` | `LXX` | `True` |
| 4 | `LXX` | `XXL` | `False` |
| 5 | `RL` | `LR` | `False` |
| 6 | `RXXL` | `XRLX` | `True` |

## Constraints

These are the standard form constraints, not reported ones.

- `1 <= len(start) <= 10^4`
- `len(start) == len(result)`
- Both strings contain only `L`, `R` and `X`.

## Variants

The source shows no variant. These two were added for practice.

- **Fewest moves:** Return the smallest number of moves that turns `start` into `result`, or `None` when it cannot be done.
- **Show the moves:** Return one shortest list of moves, or `None` when it cannot be done. Each move is the 0-based index of the left letter of the pair it changes.

## Follow-ups

The source shows no follow-up. These were added for practice.

1. Prove that your test for `True` is enough, and not only needed.
2. What changes if each move may also be undone, so `LX` can become `XL` and `XR` can become `RX`?
3. The two strings arrive as streams, one letter at a time. How much memory do you need?
4. How long can the list of moves be for strings of length $n$?

## Assumptions

- **Source strength:** A title in a related list is weak evidence, so this question has low priority.
- **Zero moves:** Equal strings give `True`, with a fewest-move count of 0 and an empty list of moves.
- **Empty input:** Two empty strings give `True`. The standard constraints start at length 1, but the empty case has a clear answer.
- **Bad input:** Strings of different lengths raise `ValueError`. Any letter other than uppercase `L`, `R` or `X` also raises `ValueError`.
- **Move direction:** Moves work only as written. `LX` never becomes `XL` in the base problem.
- **Which shortest list:** Several shortest lists can exist, and any one of them is accepted.
