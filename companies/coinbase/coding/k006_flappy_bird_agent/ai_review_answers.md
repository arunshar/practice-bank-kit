# k006 AI review answers

This is the answer key for `ai_candidate.py`. Line numbers refer to the original file. Read it only after your own attempt.

The inputs below use these two helpers, which match the ones in `test_solution.py`.

```python
def pipe(x, width, gap_top, gap_bottom):
    return {"x": x, "width": width, "gap_top": gap_top, "gap_bottom": gap_bottom}

def make(y, v, next_pipe=None):
    return {"bird_x": 20, "bird_y": y, "bird_v": v, "screen_height": 100,
            "next_pipe": next_pipe}
```

**Bug 1:** `_safe_band`, line 133. Contact with the right side of a pipe does not kill the bird.

- **What is wrong:** The horizontal check includes the left side of the pipe and leaves out the right side. The Touching assumption says that contact with either side is death. The Zero width assumption also fails, because a pipe of width 0 gives an empty interval and never kills a point bird. The planner, the simulator and `single_press_decision` all use this function, so they share the error.
- **Minimal input:**

```python
is_alive(make(10, 0, pipe(10, 10, 40, 80)))   # the right side is at 20, like the bird
```

- **Wrong output:** `True`
- **Right output:** `False`
- **Caught by:** `test_both_vertical_sides_of_a_pipe_count` and `test_zero_width_pipe_still_kills` are the direct tests. `test_default_physics`, `test_adding_jump`, `test_single_press` and `test_constants_without_a_common_step` also fail. `test_other_physics` passes, because its radius of 1.5 and its whole-number positions never put the bird exactly on the right side.
- **Fix:**

```diff
-        if left - radius <= bird_x < right + radius:
+        if left - radius <= bird_x <= right + radius:
```

- **Why an LLM makes this mistake:** Half-open ranges are the normal habit in Python, and `start <= x < end` appears in a great deal of code. The rule here is a closed interval, and only one line in the assumptions says so.

**Bug 2:** `_plan`, line 215. The set of visited states leaves out the frame number.

- **What is wrong:** The search skips a pair of height and velocity that it has seen in any earlier or later frame. The pipes are elsewhere in another frame, so the same pair can have a different future. The search then drops plans that would survive. `longest_survival` returns a value that is too small, and `shouldJump` can choose the action that dies first.
- **Minimal input:**

```python
state = make(50, 0, pipe(22, 10, 30, 50))
longest_survival(state, 3)
FlappyAgent(horizon=3).shouldJump(state)
```

- **Wrong output:** `2` and `True`
- **Right output:** `3` and `False`
- **Trace:** The search tries a jump first and reaches height 42 with velocity -7 in frame 1. The bird is then too high, and it hits the edge of the gap at 30 in frame 3. The better plan waits for one frame and then jumps. It also reaches height 42 with velocity -7, but in frame 2. The code takes this for a repeated state and drops it.
- **Caught by:** `test_default_physics` and `test_tight_courses_with_the_second_pipe_in_view`. The other tests against brute force pass, because their samples do not contain a case where the dropped plan matters.
- **Fix:**

```diff
-    visited: set[tuple[float, float]] = set()
+    visited: set[tuple[int, float, float]] = set()
...
-            key = (round(y, 9), round(v, 9))
+            key = (frame, round(y, 9), round(v, 9))
```

- **Why an LLM makes this mistake:** In most grid searches, the position alone is the state, and the usual code stores only that. The height and the velocity look like the full state of the bird. The moving pipes make time a part of the state as well.

**Bug 3:** `play`, inner function `is_passed`, line 371. The simulator ignores the bird radius when it decides that a pipe is passed.

- **What is wrong:** The Passing a pipe assumption says that the right edge plus the radius must be strictly left of `bird_x`. The code compares only the right edge. With a positive radius, `pipes_passed` goes up too early. The pipe also disappears from the state while the body of the bird can still hit it, so the agent plans without it.
- **Minimal input:**

```python
play(lambda s: s["bird_y"] >= 50, [pipe(21, 1, 10, 90)], 3,
     bird_y=50, bird_x=20, physics=Physics(bird_radius=2))
```

- **Wrong output:** `GameResult(frames=3, pipes_passed=1, alive=True)`
- **Right output:** `GameResult(frames=3, pipes_passed=0, alive=True)`
- **A game that is lost because of it:** This input uses the planner. The other two bugs are fixed here, so that only this one matters.

```python
wide = Physics(bird_radius=4)
play(FlappyAgent(wide).shouldJump, [pipe(40, 5, 25, 55)], 32,
     bird_y=50, bird_x=20, physics=wide)
# wrong: GameResult(frames=27, pipes_passed=1, alive=False)
# right: GameResult(frames=32, pipes_passed=1, alive=True)
```

- **Caught by:** silent: no existing test catches it. Every test that calls `play` uses the default radius of 0, where both comparisons are the same.
- **Fix:**

```diff
-        return pipe["x"] + pipe["width"] < bird_x
+        return pipe["x"] + pipe["width"] + physics.bird_radius < bird_x
```

- **Why an LLM makes this mistake:** The default bird is a point, so the short form is right in all the examples. The model remembers the radius in the collision check, where the word "radius" is expected, and forgets it in the bookkeeping of the simulator.
- **Missing test:** Add this method to the class `Games` in `test_solution.py`.

```python
def test_radius_delays_the_pass(self):
    wide = Physics(bird_radius=2)
    seen = []

    def record(state):
        seen.append(state["next_pipe"])
        return state["bird_y"] >= 50

    for frames, passed in ((4, 0), (5, 1)):
        with self.subTest(frames=frames):
            seen.clear()
            result = play(record, [pipe(21, 1, 10, 90)], frames,
                          bird_y=50, bird_x=20, physics=wide)
            self.assertEqual(result, GameResult(frames, passed, True))
            self.assertNotIn(None, seen)
```

**Scoring:** There are 3 bugs. Give each bug up to 3 points, for a total of 9.

- Give 1 point for naming the function and the reason for the error.
- Give 1 point for a failing input with both the wrong and the right output.
- Give 1 point for a correct small fix, together with the name of the test that catches it or a new test.

| Points | Meaning |
|---|---|
| 8 to 9 | This is a strong review. You found the silent bug and proved it. |
| 6 to 7 | This is a solid review. You handled both bugs that the tests show, and you may have seen the third. |
| 3 to 5 | You relied on the test output. Practice reading the code against the assumptions first. |
| 0 to 2 | Work through the reference solution again, and then repeat the card. |

Take away 1 point for each reported problem that is not a real bug and that you did not test. A comment on style is fine when you label it as style.
