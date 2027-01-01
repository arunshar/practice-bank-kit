# k006: Flappy Bird agent, solution

**Clarifying questions:**

- Does a jump set the velocity or add to it?
- In which order does a frame apply the jump, the movement, gravity and the collision check?
- What are gravity, the jump velocity, the pipe speed and the size of the bird?
- Does touching an edge kill the bird?
- Can I see one pipe or two pipes?
- Is the grade the number of frames, the number of pipes, or a pass or fail per case?
- What is the time limit for one decision?

**Brute force:** Try all $2^T$ jump patterns for the next $T$ frames, and take the first action of a pattern that survives longest. This costs $O(T \cdot 2^T)$ time. It is correct but unusable at $T = 80$, so it serves as the oracle in the tests with $T = 8$.

**Optimal approach:** Search over future positions, and never expand the same position twice.

1. The pipes move on a fixed schedule. For each future frame, we can compute in advance the open range of heights where the bird is alive.
2. The future depends only on the frame number, the height and the velocity. Two jump patterns that reach the same triple have the same future, so one of them is enough. This is the key insight.
3. Run a depth-first search on these triples with an explicit stack. Stop at the first plan that reaches the horizon, and return its first action.
4. Try the more promising action first. The search jumps when the bird would fall below a press line, which is placed so that one hop is centered on the next gap. The line also stays a small margin above the bottom of the gap. An easy frame then costs about one step per frame of the horizon.
5. Search first with a safety margin of 3 from the top and bottom edges of the screen and of each gap. The left and right sides of a pipe get no margin. If no such plan reaches the horizon, search again with the true edges.
6. If no plan reaches the horizon, return the first action of a plan that lives longest.

The agent plans again in every frame, so the order in step 4 affects speed and flight style. It does not affect how many frames of the horizon the plan survives.

**Why it is optimal:** The claim covers the visible pipes and the next $T$ frames. Every jump pattern is a path in the graph of (frame, height, velocity) triples. The search visits every live triple that it can reach, unless it stops early at the horizon, which is the largest possible value. Skipping a repeated triple loses nothing, because its future was already on the stack once. The deepest frame found is therefore the longest survival of any pattern. The code rounds heights to 9 decimals before it compares them, so the argument is exact for integer constants and holds up to that rounding for others.

The claim does not cover a pipe that the state does not show. A plan can leave the first gap at a height from which the hidden pipe cannot be reached.

**Complexity:** Let $H$ be the screen height, $g$ the gravity and $T$ the horizon.

- If a jump sets the velocity, a state after the first jump is fixed by three numbers. They are the frame of the first jump, the frames since the last jump, and a whole multiple of $g$ in the height. At most $H/g + 1$ multiples keep the bird on the screen. So there are $O(T^2 (H/g + 1))$ states per frame and $O(T^3 (H/g + 1))$ in total.
- That is a loose bound on time and memory. With integer constants the height is an integer, which gives at most $O(T^2 H)$ states in total.
- If a jump adds to the velocity $j$, there are at most $T + 1$ velocities and $H/|j| + 1$ heights for each of them. The total is $O(T^2 (H/|j| + 1))$.
- An easy decision takes $O(T)$ steps.

We measured the default agent on one laptop, on the courses of the table below. The mean decision took 0.1 to 0.8 ms. The slowest one took 16 ms in one run and 91 ms in another. A hopeless position is much slower, because the search must visit every reachable state. We put a gap of height 1 in the middle of the screen, 75 units ahead of the bird. One decision then took about 110 ms at $H = 100$ and 1.4 s at $H = 500$.

Constants that share no simple common step are the worst case, because few heights repeat. With gravity 0.35, jump velocity -5.3, pipe speed 1.7 and $H = 500$, one hopeless decision took about 10 s. The option `max_states` stops such a search early. Follow-up 3 explains its price.

**Variants:**

- **Second pipe:** The range of live heights uses both pipes, and nothing else changes. The table below shows why the second pipe matters.
- **Jump that adds:** Only the velocity update changes.
- **Single press:** This is the core of the candidate's method. It costs $O(T)$, and it is wrong in a clear way. With gravity 1 and jump velocity -8, a bird that jumps once is 100 units lower after 25 frames. On a screen of height 100, both branches usually die, so the choice depends on which death comes later.
- **Line rule:** This costs $O(1)$ and is a strong first version when the gaps are tall. One hop rises 36 units with the default constants. The rule fails when a gap has little room above a hop.

We compared the policies on 20 random courses per row. Each course has 10 pipes of width 12, a screen of height 100 and seed 6. An exact search first confirmed that each course can be cleared. The entries count cleared courses.

| Gap height | Pipe spacing | Line rule | Single press | Agent, one pipe shown | Agent, two pipes shown |
|---|---|---|---|---|---|
| 50 | 60 | 20 | 0 | 20 | 20 |
| 45 | 40 | 2 | 0 | 20 | 20 |
| 40 | 40 | 0 | 0 | 17 | 20 |
| 30 | 40 | 0 | 0 | 7 | 20 |

The horizon matters as well. With two pipes shown and gaps of 30, a horizon of 40 frames cleared 11 courses, and a horizon of 80 frames cleared all 20. These numbers describe our simulator. They do not predict the score in the real assessment. The single press column also leaves out the emergency rules, the margins and the exact scoring of the candidate, who reported a pass.

**The candidate's method:** The source shows one full strategy, and its author reported a pass. All its numbers are guesses for tuning.

1. **Settings:** It looks 25 frames ahead. It keeps 3 units from every horizontal edge and 1 unit from the sides of a pipe.
2. **Emergency jump:** It jumps at once when the bird falls within 8 units of the floor. It also jumps when the pipe is at most 18 units ahead, the bird is more than 3 units below the middle of the gap, and the bird is not rising.
3. **Two simulations:** Otherwise it simulates one flight that jumps now and one that does not. Neither flight jumps later. A flight that survives beats one that dies. In all other cases the higher score wins, and a tie means no jump.
4. **Score of a death:** The score is -1000 plus the number of survived frames.
5. **Score of a survival:** Let $d$ be the distance to the middle of the gap, and let $c$ be the distance to the nearer gap edge. A frame inside the pipe adds $20 - d + 0.3c$, and any other frame adds $5 - 0.15d$. At the end, half of the smallest $c$ is added.

**Follow-ups:**

1. **Final height and clearance:** Neither value is needed. Survival and a score decide the action. The candidate gave the same answer, and said that the extra values help to prefer a flight through the middle over a flight along a pipe. Our agent gets that preference from the safety margin. Clearance is still useful in a debug log.
2. **Unknown constants:** Measure them from the states. If no jump happened, gravity is the change in `bird_v` between two frames. The value of `bird_v` after a first jump gives the jump velocity, and a second jump at another speed shows whether a jump sets or adds. The change in the pipe's `x` gives the speed. Use the line rule until these values are known, and compare each predicted state with the real one.
3. **Strict time limit:** Keep the plan from the last frame and follow it while the real state matches the prediction. Search again only when a new pipe appears, when the prediction fails or when the plan is about to run out. Also cap the number of states with `max_states`, and return the first action of the deepest plan at the cap. The cap applies to each of the two searches. The result is then no longer guaranteed to be the longest plan. A bitset of heights per velocity is another option when all values are integers.
4. **Hidden tests:** Write a small simulator, as `play` does. Compare the planner with brute force on short horizons. Then run it on random courses that an exact search has marked as clearable, so that each failure is the agent's fault. Save the first failing state and replay it. In the assessment, use the visible runs to correct the physics first and the settings second.
5. **AI assistant:** Ask it to list unclear rules, to draft the simulator and to review the collision code. Keep the state model and the search design in your own hands. Check its code with a brute force test, and be ready to explain every line.

**Pitfalls:**

- The search must allow later jumps. A single jump followed by a long fall predicts death almost everywhere.
- An emergency rule that returns `True` before the simulation can jump into the top edge of a gap. Put such rules after the collision check.
- The pipe must move in the same frame as the bird. The candidate's loop uses `pipe_x - step` with `step` starting at 0, so its pipe lags one frame behind our rules. Check this against the real game.
- The candidate replaces the clearance by 999 when the flight never enters a pipe. This looks like a bias, but it cannot change a choice between two surviving branches. Pipe entry depends only on the frame number, so both branches get the same constant.
- Up is negative. A wrong sign makes the bird dive.
- The repeated-state check must include the frame number, because the pipes are elsewhere in another frame.
- A safety margin must be a preference. If it is a hard rule, the agent gives up in gaps that it could pass.

**How to say it in the interview:**

1. "I will first fix the rules of one frame: jump, move, gravity, pipe, collision. I will write them once and use them in both the simulator and the agent."
2. "My first version is one rule. The bird jumps when it would fall below a line near the bottom of the gap. That gives me a working baseline."
3. "The rule ignores the ceiling of the gap and the next climb, so I look ahead. Looking at only one jump is misleading, because the bird can jump again."
4. "Trying all patterns is exponential. The future depends only on frame, height and velocity, so I skip repeated states, and the search becomes polynomial."
5. "I try the rule's action first, which makes normal frames cheap. I look for a plan with a safety margin first, and then for one without it."
6. "I test it against brute force on short horizons and on random courses that can be cleared. Then I adjust the constants to the real game."
