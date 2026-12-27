# a075: Minimum cable moves to connect a network

**Kind:** coding | **Topic:** graph traversal, topological order and union-find | **Roles:** Software Engineer (AI infrastructure) | **Level:** untagged | **Round:** onsite coding round | **Reported month:** Sep 2026 | **Mentions:** 1 | **Difficulty:** untagged

**Source:** a reported Amazon interview (Sep 2026). The candidate described this round in one line. The full statement, limits and examples come from the problem page attached to that report, so the live wording may have differed.

## Problem

An office has `n` computers, labeled 0 to `n - 1`. You also get a list of `m` cables. Each cable `(u, v)` joins computers `u` and `v`, and data can travel both ways along it.

Two computers can talk when some chain of cables links them. In one move, you unplug any one cable and plug it back in between any two computers you choose. You cannot buy new cables.

Return the smallest number of moves after which every computer can talk to every other computer. Return `-1` when no sequence of moves can achieve this.

**Text format:** The first line holds `n m`. Each of the next `m` lines holds `u v`. The program prints one integer.

## Examples

Examples 1 to 3 come from the source. Examples 4 to 7 are mine.

| # | n | cables | Answer | Reason |
|---|---|---|---|---|
| 1 | 4 | `(0,1) (0,2) (1,2)` | 1 | Computer 3 is alone, and cable `(1,2)` can move to reach it. |
| 2 | 6 | `(0,1) (0,2) (0,3) (1,2) (1,3)` | 2 | Computers 4 and 5 are both alone. |
| 3 | 6 | `(0,1) (0,2) (0,3) (1,2)` | -1 | No sequence of moves links all six computers. |
| 4 | 1 | none | 0 | One computer is already connected. |
| 5 | 2 | none | -1 | There is no cable to move. |
| 6 | 3 | `(0,1) (0,1)` | 1 | One of the two parallel cables can move to computer 2. |
| 7 | 4 | `(0,1) (1,2) (2,3)` | 0 | Every computer is already linked. |

Example 1 as text input is:

```text
4 3
0 1
0 2
1 2
```

## Constraints

These limits come from the source:

- `1 <= n <= 200000`
- `0 <= m <= 200000`
- `0 <= u, v < n`
- `u != v`

## Variants

The source shows no variants.

## Follow-ups

The source shows no follow-ups. These practice follow-ups are mine:

1. Return the moves themselves: which cable moves, and where it goes.
2. Cables are installed one at a time. Report the answer before the first cable and after each new one.
3. Cables fail one at a time in a known order. Report the answer after each failure.
4. The cable list is too large for memory, but `n` integers fit. What changes?

## Assumptions

1. **Parallel cables:** The source does not forbid two cables between the same pair. I accept them, and each one counts as a separate cable that can move.
2. **Self-loops:** The source rules out `u == v`, so such a cable raises `ValueError`.
3. **Bad labels:** A label that is negative, at least `n`, or not an integer raises `ValueError`. So does `n < 1`. Booleans do not count as integers.
4. **Order of checks:** Every cable is checked before the answer is computed, so bad input raises an error even when the answer would be `-1`.
5. **Already connected:** The answer is 0. This includes `n = 1` with no cables.
6. **Destination of a move:** The new endpoints must be two different computers. They may already share a cable.
7. **Several best plans:** In follow-up 1, any plan with the smallest number of moves is accepted. Cables are named by their position in the input, counting from 0. An empty plan means that no move is needed, and `None` means that the task cannot be done.
8. **Text format:** Numbers use ASCII digits and may be separated by any whitespace. A missing number, an extra number or any other token raises `ValueError`.
9. **Input limits:** The code does not enforce the upper limits on `n` and `m`.
