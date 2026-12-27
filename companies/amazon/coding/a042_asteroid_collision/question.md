# a042: Asteroid collision

**Kind:** coding | **Topic:** stacks, queues and monotonic structures | **Roles:** SWE | **Level:** not tagged | **Round:** onsite coding, reported as round 2 of a five-round virtual onsite | **Reported:** Aug 2026 | **Mentions:** 1 | **Difficulty:** medium | **Frequency:** single report

**Source:** a reported Amazon interview (Aug 2026). The full question page and the full interview report were available. August is the date of the report, and its header places the interview between April and June 2026. The problem is LeetCode 735.

## Problem

A row of asteroids drifts along a straight line. You get them as a list of nonzero integers, in order from left to right. Each integer tells you two facts:

- The absolute value is the size of the asteroid.
- The sign is its direction. A positive asteroid moves right, and a negative asteroid moves left.

Two asteroids collide only when they move toward each other. The smaller one is destroyed, and the larger one continues unchanged. If the sizes are equal, both are destroyed.

Return the asteroids that are left after every collision has happened, in their original order from left to right.

The base function is `asteroid_collision(asteroids)`.

In the reported round, 20 to 30 minutes of Leadership Principles questions came before the coding. The candidate made up test cases and traced them without being asked, and the interviewer praised that.

## Examples

The source gives all four inputs below. It states an output only for the first one. I worked out the other three outputs from the rules.

| Input | Output | Output from |
|---|---|---|
| `[5, 10, -5]` | `[5, 10]` | source |
| `[8, -8]` | `[]` | mine |
| `[10, 2, -5]` | `[10]` | mine |
| `[-2, -1, 1, 2]` | `[-2, -1, 1, 2]` | mine |

These extra examples are mine.

| Input | Output | Reason |
|---|---|---|
| `[1, 2, 3, -9]` | `[-9]` | One asteroid destroys three others. |
| `[5, 5, -5]` | `[5]` | The tie removes only the pair that meets. |
| `[4, -4, -4]` | `[-4]` | The second left-mover finds an empty line. |
| `[]` | `[]` | There is nothing to move. |

## Constraints

- Every value is a nonzero integer.
- The source gives no limit on the length of the list or on the sizes.
- Other reports in this bank say that Amazon interviewers often do not run the code, so trace your cases by hand.

## Variants

The first variant comes from the source, which suggests writing the solution both ways. The other three are mine.

1. **Separate collision helper:** Move the rule for one meeting into `collide(right_mover, left_mover)`, which returns the survivor or `None`. Then write `asteroid_collision_with_helper(asteroids)` on top of it, and decide which version is easier to explain.
2. **Damage:** The larger asteroid survives, but it shrinks by the size of the one it destroyed. Write `asteroid_collision_with_damage(asteroids)`.
3. **Who destroyed whom:** For each asteroid, report the index of the asteroid that destroyed it, or `None` for a survivor. Write `destroyed_by(asteroids)`.
4. **Reuse the input list:** Leave the survivors in the list that you were given, and use only a constant amount of extra working memory. Write `settle_in_place(asteroids)`.

## Follow-ups

The source lists no follow-ups. All of these are mine.

1. Your code has a loop inside a loop. What is its running time, and why?
2. The list gives no positions, so you do not know which collision happens first. Why is the answer still well defined?
3. New asteroids keep arriving at the right end. How do you keep the answer current? Write `AsteroidStream` with `add(asteroid)` and `survivors()`.
4. The list is too long for one machine. How do you split the work? Write `merge_survivors(left, right)`, which joins the answers of two neighboring parts.
5. What changes if the asteroids have different speeds?
6. Which cases do you trace by hand before you say that you are done?

## Assumptions

1. **Order:** The list order is the order on the line, and all asteroids move at the same speed. Two asteroids that move the same way therefore never meet.
2. **Who can meet:** A right-mover can meet only a left-mover that starts somewhere to its right. A left-mover followed by a right-mover drifts apart.
3. **Ties:** Equal sizes destroy exactly the two asteroids that meet. Other asteroids of the same size are not affected.
4. **Size after a win:** The winner keeps its full size. Only variant 2 changes this. There, a win by 3 leaves an asteroid of size 3 that moves in the same direction, and equal sizes still destroy both.
5. **Zero:** A zero has no direction, so it raises `ValueError`.
6. **Bad entries:** An entry that is not an integer raises `ValueError`. `True` and `False` count as bad entries.
7. **Empty input:** An empty list gives an empty list.
8. **Input is kept:** The functions do not change their input. `settle_in_place` is the exception, and it leaves the list untouched when it raises.
9. **Helper arguments:** `collide` needs a positive first argument and a negative second argument. Anything else raises `ValueError`.
10. **Indices:** `destroyed_by` uses zero-based indices. In a tie, each of the two asteroids names the other.
11. **Merging:** Both arguments of `merge_survivors` must already be settled, which means that no collision is left inside either one. Otherwise it raises `ValueError`.
