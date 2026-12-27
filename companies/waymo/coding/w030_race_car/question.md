# w030: Race car with the fewest instructions

**Metadata:** kind: coding | topic: dynamic programming on 1-D arrays and grids | roles: SWE | level: not stated | round: phone screen | reported month: Jul 2026 | mentions: 1 | difficulty: hard

**Source:** This is a reported Waymo interview (Jul 2026). The source gives the rules and some notes, and it shows no example and no limits. It says that the question is LeetCode 818 in its standard form.

## Problem

A car drives on a straight line of whole-number positions. It begins at position `0`, and its speed is `+1`. The sign of the speed is the direction in which the car faces.

You control the car with a string of two kinds of instruction.

- **`A` (accelerate):** The car moves by its current speed, and then its speed doubles.
- **`R` (reverse):** The car stays where it is. It turns to face the other way, and its speed goes back to size 1. The new speed is `-1` if the old speed was positive, and `+1` if it was negative.

**Base task:** You are given a target position. Return the smallest number of instructions after which the car stands on the target.

**Function to write:** `min_instructions(target) -> int`

**Helper to write:** `run_program(program) -> (position, speed)` runs a string of instructions from the start state. It returns the final position and speed.

## Examples

The source shows no examples. All of these were written for this bank, and each answer was checked by running every short program.

| Example | target | Answer | One shortest program | Positions after each instruction |
|---|---|---|---|---|
| 1 | `3` | `2` | `AA` | 1, 3 |
| 2 | `6` | `5` | `AAARA` | 1, 3, 7, 7, 6 |
| 3 | `2` | `4` | `AARA` | 1, 3, 3, 2 |
| 4 | `4` | `5` | `AARRA` | 1, 3, 3, 3, 4 |
| 5 | `5` | `7` | `AARARAA` | 1, 3, 3, 2, 2, 3, 5 |
| 6 | `0` | `0` | the empty program | none |

For the helper, `run_program("AAR")` returns `(3, -1)`, and `run_program("AARR")` returns `(3, 1)`.

## Constraints

The source shows no limits. This bank uses $0 \le$ `target` $\le 10^4$ for practice. Ask for the real limit in the interview.

## Variants

The source reports no variants. These two were built for this bank. The second one follows a preparation tip in the source.

1. **Return a program:** Return one shortest program and not only its length. Write `shortest_program(target) -> str`. Any shortest program is accepted.
2. **Solve it twice:** Write a second function that finds the same minimum with a different method, `min_instructions_cross_check(target) -> int`. Then write `work_counts(target) -> (first, second)`, which returns how many distinct states each method stores. Compare the two counts as the target grows.

## Follow-ups

The first two come from the source. The others are likely ones, written for this bank.

1. Why does your method return the true minimum and not only the length of some valid program?
2. The car can drive as far as it likes in either direction. Which positions and speeds do you need to consider, and why is that enough?
3. What are the time and memory costs, and how do they grow for much larger targets?
4. What changes if the target can be negative?
5. What would you do if many targets had to be answered?

## Assumptions

- **Reaching the target:** The car must stand on the target after an instruction has finished. Driving over the target in the middle of an `A` does not count. This is why target 2 needs four instructions.
- **Final speed:** The speed and the direction at the end do not matter.
- **Target 0:** The car already stands there, so the answer is 0 and the program is empty.
- **Invalid targets:** A negative target, a bool or a value that is not an `int` raises `ValueError`.
- **Range of the road:** The road has no ends, so the car may go below 0 and past the target.
- **Ties:** Several shortest programs can exist, and any one of them is accepted.
- **Invalid programs:** Only the uppercase letters `A` and `R` are allowed. Any other character raises `ValueError`.
- **State counts:** The source does not define how to count states. Here each method counts every distinct state that it stores. The second count includes the start state and the state on the target.
