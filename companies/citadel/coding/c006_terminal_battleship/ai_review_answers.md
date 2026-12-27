# c006 AI review answers

The candidate has three planted bugs. Two of them make existing tests fail, and one is silent. The examples use the board of Example 1 in `question.md`, with 3 rows, 4 columns, Cutter of length 2 and Buoy of length 1. Line numbers refer to the original `ai_candidate.py`.

**Bug 1:** A rejected placement leaves part of the ship on the board. The bug is in `Board.place`, line 146.

- **What is wrong:** One loop both checks and writes. When a later cell overlaps or touches another ship, the earlier cells are already in `ship_at`. The statement says that a rejected action changes nothing.
- **Minimal input:** Ann places Buoy at (0, 1), and then tries Cutter at (0, 0) horizontally. The second call raises `GameError`, which is correct.
- **Wrong output:** Ann's own grid is `("SS..", "....", "....")`. A later attempt to place Cutter at (0, 0) vertically is also rejected as an overlap.
- **Right output:** Ann's own grid is `(".S..", "....", "....")`, and the vertical placement is accepted.
- **Caught by:** `test_failed_overlap_leaves_free_cells_free` and `test_random_games_match_the_reference`.
- **Fix:** Finish every check before the first write.

```diff
         for cell in cells:
             if cell in self.ship_at:
                 raise GameError("The ship overlaps another ship.")
             if not self.allow_touching and self._touches_other(cell, ship):
                 raise GameError("The ship touches another ship.")
+        for cell in cells:
             self.ship_at[cell] = ship
             ship.intact.add(cell)
```

- **Why an LLM makes this mistake:** A single loop looks shorter and cleaner. The path where every check passes gives the right board, so the error appears only after a rejection.

**Bug 2:** With `extra_turn_on_hit=True`, a hit that sinks a ship ends the turn. The bug is in `Game.attack`, line 313.

- **What is wrong:** The condition keeps the turn only for `Outcome.HIT`. Variant 3 says that a hit or a sunk ship lets the same player attack again.
- **Minimal input:** Both players hold Cutter at (0, 0) horizontally and Buoy at (2, 3), and the option is on. Ann attacks (0, 0) and then (0, 1). The second attack sinks Cutter.
- **Wrong output:** `current_player` is `"Bob"`.
- **Right output:** `current_player` is `"Ann"`.
- **Caught by:** `test_extra_turn_variant` and `test_random_games_match_the_reference`. The terminal test `test_extra_turn_needs_no_hand_over` still passes by luck, because the wrong hand-over reads one of the typed attacks as the Enter key and the script still ends with a win for Ann.
- **Fix:** Pass the turn after a miss, or after any attack when the option is off.

```diff
-        elif not (self._extra_turn_on_hit and result.outcome is Outcome.HIT):
+        elif result.outcome is Outcome.MISS or not self._extra_turn_on_hit:
             self._current = opponent
```

- **Why an LLM makes this mistake:** The option is named `extra_turn_on_hit`, and the enum has a member named `HIT`. Matching the two names looks right, but `SUNK` is also a hit.

**Bug 3:** The view lists sunk ships in the order in which they sank. The bug is in `Game.get_view`, line 329.

- **What is wrong:** `target.sunk` grows as ships sink, and the view copies it directly. The statement says that the names come in fleet order.
- **Minimal input:** Use the setup of Bug 2 with the option off. Ann attacks (2, 3), Bob misses at (1, 1), Ann attacks (0, 0), Bob misses at (1, 2), and Ann attacks (0, 1).
- **Wrong output:** Ann's `sunk_opponent_ships` is `("Buoy", "Cutter")`.
- **Right output:** Ann's `sunk_opponent_ships` is `("Cutter", "Buoy")`.
- **Caught by:** silent: no existing test catches it. `test_example_match` sinks the ships in fleet order, and the randomized test never compares this field.
- **Fix:** Walk through the fleet and keep the names that have sunk.

```diff
-            sunk_opponent_ships=tuple(target.sunk),
+            sunk_opponent_ships=tuple(
+                name for name, _ in self._fleet if name in target.sunk
+            ),
```

- **Why an LLM makes this mistake:** The list already exists because the win check needs its length. Reusing it is convenient, and the ordering rule is one short sentence far from the method table.

This test catches Bug 3. Add it to `AttackTest` in `test_solution.py`:

```python
    def test_sunk_ships_come_in_fleet_order(self):
        game = active_game()
        game.attack(A, Position(2, 3))
        game.attack(B, Position(1, 1))
        game.attack(A, Position(0, 0))
        game.attack(B, Position(1, 2))
        game.attack(A, Position(0, 1))
        self.assertEqual(game.get_view(A).sunk_opponent_ships, ("Cutter", "Buoy"))
```

**Scoring:** Give up to 3 points for each bug, for a total of 9. One point is for the correct location and cause, one is for a failing input with the expected output, and one is for a correct small fix.

- **8 to 9 points:** This is a strong result. You found the silent bug by checking the statement, and you named the missing test.
- **5 to 7 points:** This is a fair result. You probably fixed what the tests showed and missed part of the proof or the silent bug.
- **0 to 4 points:** Repeat the card later. Read the statement one rule at a time, and point to the line of code that enforces each rule.

Subtract 1 point for each reported problem that is not a real violation of the statement. Subtract 1 point if a fix breaks a test that passed before.
