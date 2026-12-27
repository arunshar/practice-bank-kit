# m001 AI review answers

The line numbers refer to the original `ai_candidate.py`.

**Bug 1:** `render_path`, line 74, protects the start and exit by their position in the path.

- **What is wrong:** The loop skips the first and last path cells and marks everything between them. The rule is about symbols, because `S` and `E` must stay visible wherever they occur in the path. A route that fetches a key can cross `S` again, and then the mark hides `S`. A path that stops before the exit also loses the mark on its last cell.
- **Minimal input:** `render_path(["aSAE"], find_route(["aSAE"]))`, where the route is (0,1), (0,0), (0,1), (0,2), (0,3).
- **Wrong output:** `["***E"]`
- **Right output:** `["*S*E"]`
- **Caught by:** `RenderTests.test_mark_covers_other_symbols_and_repeats`.
- **Fix:**

```diff
-    for row, col in path[1:-1]:
-        canvas[row][col] = PATH_MARK
+    for row, col in path:
+        if grid[row][col] not in (START, END):
+            canvas[row][col] = PATH_MARK
```

- **Why an LLM makes this mistake:** Slicing off both ends is a common idiom for drawing a path, and it is right for every simple path from `S` to `E`. The model writes the printer for part 1 and does not return to it when part 4 allows routes that visit a cell twice.

**Bug 2:** `min_energy`, line 332, treats a cell that costs 0 as a wall.

- **What is wrong:** `not costs[r][c]` is true for `None` and also for 0. Only `None` is a wall, and the statement allows a cost of 0. The search then misses free cells and returns -1 or a total that is too high.
- **Minimal input:** `min_energy([[1, 0, 1]], (0, 0), (0, 2))`
- **Wrong output:** -1
- **Right output:** 1
- **Caught by:** `EnergyTests.test_longer_route_can_be_cheaper`, `EnergyTests.test_edges` and `EnergyTests.test_random`.
- **Fix:**

```diff
-            if not (0 <= r < height and 0 <= c < width) or not costs[r][c]:
+            if not (0 <= r < height and 0 <= c < width) or costs[r][c] is None:
```

- **Why an LLM makes this mistake:** A truth test is the short Python idiom for a missing value, and it works for most optional types. It fails for optional numbers, where 0 is a real value. The same function checks `is None` correctly for the start and target, so the code looks careful.

**Bug 3:** `_assign_bits`, lines 216 and 242, can give a key and a bomb the same bit.

- **What is wrong:** A key gets the bit of its place in the alphabet, so `b` always gets bit 1. Bombs get bits that start at the number of useful keys. The two schemes agree only when the useful keys are `a`, `b`, `c` and so on with no gap. If the maze uses `b` and not `a`, the first bomb also gets bit 1. That bomb then opens door `B`, and key `b` opens the walls of that bomb.
- **Minimal input:** `min_steps_with_bombs(["S@B#Eb"])`. The key lies behind the exit, so the walker can never hold it before the door.
- **Wrong output:** 4
- **Right output:** -1
- **Second input:** `min_steps_with_bombs(["bSB.#E@"])` gives 6, and the right output is -1. Here the key opens a wall whose bomb was never reached.
- **Caught by:** silent: no existing test catches it. The random key test has several letters but no bombs. The random bomb test has bombs but only the pair `a` and `A`, which has no gap.
- **Fix:** Number the useful keys without gaps, so that the bomb bits start right after them.

```diff
-    key_bits = {
-        door.lower(): 1 << KEYS.index(door.lower())
-        for door in DOORS
-        if door in present and door.lower() in present
-    }
+    useful = [key for key in KEYS if key in present and key.upper() in DOORS and key.upper() in present]
+    key_bits = {key: 1 << i for i, key in enumerate(useful)}
```

- **Why an LLM makes this mistake:** The alphabet position is the standard bit for a key in this kind of problem, and `len(key_bits)` is the standard first free bit. Each line is right on its own. The model joins the two idioms and does not check that they share one numbering.
- **Missing test:** Add this method to `BombTests`. The last assertion is a control that also passes on the original candidate.

```python
    def test_key_bits_and_bomb_bits_do_not_overlap(self):
        # The only useful key is "b", so its alphabet position is not its rank among the keys.
        self.assertEqual(min_steps_with_bombs(["S@B#Eb"]), -1)
        self.assertEqual(min_steps_with_bombs(["bSB.#E@"]), -1)
        self.assertEqual(min_steps_with_bombs(["S@A#Ea"]), -1)
```

A stronger random test would draw from several key pairs and bombs together and compare with `slow_full`.

**Scoring:** Give each of the 3 bugs up to 3 points, for a total of 9.

- One point is for naming the wrong line and the rule that it breaks.
- One point is for a small failing input with the wrong and the right output.
- One point is for a correct fix that keeps the other tests green.

| Points | Reading |
| --- | --- |
| 8 to 9 | This is a strong result. You found the silent bug and proved it. |
| 6 to 7 | This is a passing result. You handled both bugs that the tests catch, and you may have seen the third. |
| 3 to 5 | This is a borderline result. You relied on the failing tests or left a proof or a fix incomplete. |
| 0 to 2 | Repeat the card after you review `solution.md`. |

Take away one point for each reported bug that is not real, and for each fix that breaks a passing test. Add one point, up to the total of 9, if you wrote the missing test for the silent bug.
