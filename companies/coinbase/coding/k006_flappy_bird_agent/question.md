# k006: Flappy Bird agent that decides when to jump

**Kind:** coding | **Topic:** backtracking and recursion | **Roles:** SWE | **Level:** PhD tag | **Round:** CodeSignal online assessment (the report title also says tech phone screen) | **Reported month:** Apr 2026, for interviews from Jan to Mar 2026 | **Mentions:** 2

**Source:** a reported Coinbase interview (Apr 2026). A summary of the task was available, together with one candidate's own code and some comments. The original task text and its simulator were not available.

## Problem

You control the bird in a Flappy Bird game. In every frame, the game calls your method `shouldJump(state) -> bool`. Return `True` to jump in this frame and `False` to do nothing.

The state describes the current frame. The source says that these field names are examples, and that the real assessment may use others.

| Field | Meaning |
|---|---|
| `bird_x` | Horizontal position of the bird, which may stay fixed |
| `bird_y` | Height of the bird, where a larger value is lower on the screen |
| `bird_v` | Vertical velocity, where a positive value means that the bird falls |
| `screen_height` | Height of the screen |
| `next_pipe` | The next pipe, with the four fields `x`, `width`, `gap_top` and `gap_bottom` |

In a pipe, `x` is the left edge. `gap_top` and `gap_bottom` are the heights of the two edges of the opening.

After your answer, the game updates the bird with gravity and the jump impulse. The bird dies when it hits the top of the screen, the bottom of the screen or a pipe. Survive as long as possible, or reach the highest score.

For this bank entry, also write these helpers. They make the task testable without the real simulator.

- `Physics(gravity, jump_velocity, pipe_speed, bird_radius, jump_adds)` holds the constants of the game.
- `is_alive(state, physics)` and `advance(state, jump, physics)` apply the rules to one frame.
- `longest_survival(state, horizon, physics)` returns the most frames, up to `horizon`, that any choice of jumps can survive.
- `FlappyAgent(physics, horizon, safety_margin, max_states).shouldJump(state)` makes the decision. The optional `max_states` limits the work per decision, and `None` means no limit. The function `shouldJump(state)` uses the default settings.
- `play(decide, pipes, max_frames, ...)` runs a whole game and returns `GameResult(frames, pipes_passed, alive)`.

## Examples

The source has no input and output pairs, because an interactive simulator grades the task. All the examples below were written for this bank. They use the default constants from the Assumptions: gravity 1, jump velocity -8, pipe speed 1, and a bird that is a point. The screen height is 100 and `bird_x` is 20.

| `bird_y` | `bird_v` | `next_pipe` (x, width, gap_top, gap_bottom) | Answer | Reason |
|---|---|---|---|---|
| 98 | 2 | none | `True` | Without a jump, the bird reaches 100 and hits the floor. |
| 6 | -1 | none | `False` | A jump moves the bird to -2, above the screen. |
| 50 | 0 | (22, 10, 40, 80) | `False` | After a jump, the bird is at 42 and then at 35 or 34. The pipe arrives in that second frame. |
| 90 | 0 | (24, 6, 20, 60) | `True` | The bird must be above 60 in frame 4. Jumps in all four frames give 82, 74, 66 and 58. |
| 5 | -7 | none | `False` | Both answers hit the ceiling, so `longest_survival` is 0. |

One whole game uses the pipes (40, 10, 30, 80) and (80, 10, 15, 65), a start at height 50 with velocity 0, and 120 frames.

| Agent | Result |
|---|---|
| The finished agent | `GameResult(120, 2, True)` |
| An agent that never jumps | `GameResult(10, 0, False)` |
| An agent that jumps in every frame | `GameResult(6, 0, False)` |

## Constraints

- A game can last for many frames, so each decision must be fast. The source asks for nearly constant time or a short, fixed amount of simulation.
- The candidate counted 20 test cases, and a strategy has to clear them.
- The source gives no numeric limits.

## Variants

- **Second pipe:** The state may also show the pipe after the next one. Here that is the optional field `second_pipe`.
- **Jump that adds:** The source does not say whether a jump sets the velocity or adds to it. `jump_adds=True` selects the second reading.
- **Single press (from the candidate's code):** `single_press_decision` compares a jump now with no jump now, and it assumes that no later jump ever happens. It returns `True` when a jump survives more of the next `horizon` frames. On a tie, it adds up the distance from the bird to the middle of the next gap over the survived frames, and it returns `True` only when a jump gives the smaller sum. Without a next pipe, it uses the middle of the screen.
- **Line rule (from the source):** One person planned to use only rules on the positions of the bird and the pipe. `line_rule_decision` is the smallest version of that idea. It jumps when the bird, without a jump, would reach a fixed line in this frame, and reaching it exactly counts. The line lies `bird_radius + safety_margin` above the bottom of the next gap. Without a next pipe, it is the middle of the screen. That person liked rules because they are easy to extend and to adjust after a failed test.
- **Assisted format:** A recruiter email described a game with physics, one source file and an AI assistant in the editor. It said that good use of the assistant matters but does not pass the test alone. A later email placed the assistant in a chat panel of the editor and suggested four uses: questions about the task, edge cases, error messages and review of the code.

## Follow-ups

The first question comes from the source. The other four were written for this bank.

1. Does a simulation of the future need to return the final height and the smallest clearance, or only survival and a score?
2. What do you do when the game does not tell you gravity, the jump velocity or the pipe speed?
3. How do you keep the slowest decision inside a strict time limit?
4. How would you test the agent when the real test cases are hidden?
5. How would you use the AI assistant well in this round?

## Assumptions

- **Frame order:** A jump changes the velocity first. Then `y += v`, then `v += gravity`, then every pipe moves left, and then the game checks for death. The candidate's code uses the same order for the bird.
- **Pipe movement:** The pipe has already moved by one step at the end of the first frame. The candidate's code moves it one frame later. If the bird itself moves right, `pipe_speed` is the closing speed.
- **Constants:** Gravity 1, jump velocity -8 and pipe speed 1 are the candidate's guesses. They are parameters here.
- **Jump:** A jump sets the velocity to `jump_velocity`, as in the candidate's code, unless `jump_adds` is true.
- **Touching:** Touching is death. A height equal to 0, `screen_height`, `gap_top` or `gap_bottom` kills the bird, and so does contact with the left or right side of a pipe outside the gap.
- **Zero width:** A pipe with width 0 still kills in the one frame when its `x` equals `bird_x`. Collision is checked only at whole frames, so a fast pipe can skip over the bird.
- **Bird size:** The bird is a point by default. `bird_radius` extends it by the same distance in all four directions, so the body is a square.
- **Passing a pipe:** The bird has passed a pipe when the right edge plus the radius is strictly left of `bird_x`.
- **No pipe:** `next_pipe` is `None` when no pipe is ahead. The field itself is required, and `second_pipe` is optional.
- **Unseen pipes:** `longest_survival` and `shouldJump` count only the pipes in the state.
- **Ties:** When both answers survive equally long, either one is correct. The answer is `False` when the bird is dead already or dies in the next frame anyway.
- **Bad input:** A missing field, a value that is not a finite number, an empty gap, a gap outside the screen or a horizon that is too small raises `ValueError`. The same holds for a screen height that is not positive, a negative pipe width, a negative `safety_margin`, a horizon that is not an integer, and a `max_states` that is neither `None` nor an integer of at least 1. The pipes given to `play` must be ordered from left to right by `x`, or `play` raises `ValueError`.
