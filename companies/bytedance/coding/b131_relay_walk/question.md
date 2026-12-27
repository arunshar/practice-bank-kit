# b131: Total walking distance when relay points carry a package 10 units

**Kind:** coding | **Topic:** arrays, hashing and prefix sums | **Roles:** SWE | **Level:** intern | **Round:** online assessment (4 problems, 70 minutes) | **Reported month:** Mar 2026 | **Mentions:** 2 | **Difficulty:** hard (a tag on the whole assessment) | **Frequency:** low

**Source:** a reported ByteDance interview (Mar 2026)

## Problem

You stand at position 0 on a line, and you need to get a package to the integer position `target`. Some positions are relay points. At a relay point a drone carries the package forward exactly 10 units, and you continue from where it lands.

You walk forward to the next relay point that you can still use, and the drone then moves you 10 units ahead. You repeat this until you reach or pass `target`. Only walking costs anything, and the cost equals the distance walked. Return the total walking distance.

The report gives this only as a short summary. It came as one of 4 problems in a CodeSignal assessment for SWE interns with hidden tests, and each problem had about 15 to 20 minutes. The same set was reported for winter 2025 and spring 2026.

## Examples

The source shows no examples. All of these are mine.

| relays | target | answer | what happens |
|---|---|---|---|
| `[3, 5, 20]` | 30 | 10 | Walk 3 and land on 13. Point 5 is behind you. Walk 7 to 20 and land on 30. |
| `[]` | 25 | 25 | No relay point exists, so you walk the whole way. |
| `[4]` | 9 | 4 | Walk 4, and the drone passes the target. |
| `[0, 10]` | 20 | 0 | Each relay point is exactly where you stand when you need it. |
| `[12]` | 12 | 12 | A relay point on the target does not help. |
| `[7]` | 0 | 0 | You are already there. |

## Constraints

The source gives no limits. For practice, assume up to $10^5$ relay points and a `target` up to $10^9$. The relay points are non-negative integers in any order, and they may repeat.

## Variants

1. **Charging stations:** The summary in the source calls the third problem a charging-station relay, while the body describes a drone relay. The source gives no separate rules for the charging-station name.
2. **Fewest steps (December 2025 set):** An earlier set for the same assessment listed one line: a minimum-jump task on an integer array, with jumps of at most 10, that returns the total steps to reach `target`. No other detail exists. My reconstruction: the array lists the positions you may land on. You start at 0, each step goes forward at most 10 units onto a listed position or onto `target`, and you return the fewest steps, or -1 when you cannot get there.

Examples for variant 2, all mine: `spots = [7, 9, 18]`, `target = 25` gives 3. `spots = [5, 16]`, `target = 20` gives -1.

## Follow-ups

The source shows no follow-ups. These are mine.

1. Suppose you may skip a relay point. Can that lower the total walking distance?
2. The drone carries you `jump` units, where `jump` is an input.
3. Return the relay points that you used, in order.
4. The relay points arrive already sorted, as a stream too large to store.
5. `target` is very large and there are few relay points. Does your running time depend on `target`?
6. Different relay points carry you different distances, and you may skip any of them.

## Assumptions

- **Input:** The source states no input format. The function takes a list of integers and the integer `target`.
- **Order:** The list may be unsorted and may hold repeats.
- **No further relay point:** When no usable relay point lies before `target`, you walk the rest of the way. This is a practice assumption.
- **Behind you:** A relay point behind your current position cannot be used. This is a practice assumption.
- **Touching:** A relay point exactly at your current position can be used, at zero walking cost. This includes position 0.
- **At or past the target:** A relay point at `target` or beyond it is never walked to.
- **Zero target:** The answer is 0.
- **Invalid input:** A negative `target`, a negative position, a non-integer value or a jump length below 1 raises `ValueError`.
