# i001 AI review answers

The candidate has 3 planted bugs. Existing tests catch two of them, and one is silent. Line numbers refer to the original `ai_candidate.py`.

**Bug 1:** `Game.getTop`, lines 136 to 138, reads whole rooms and then cuts the list.

- **What is wrong:** The loop copies every player of a room before it checks `k` again. The answer is correct, but the time depends on the size of the rooms that it reads. The call can take $O(m)$ time for $m$ players, even when `k` is 1. This breaks the $O(k)$ bound, and it breaks the onsite bound where $N$ counts only occupied rooms. It also contradicts the module docstring.
- **Minimal input:** Call `Game(2, 200_000).getTop(1)`. One room is occupied and `k` is 1.
- **Wrong output:** The call returns `[0]`, but it visits 200,000 player nodes to do so.
- **Right output:** The call returns `[0]` after it visits 1 player node.
- **Caught by:** silent: no existing test catches it. `test_empty_rooms_do_not_slow_the_leaderboard` uses only 2 players, and `test_moves_from_a_crowded_room_stay_fast` calls `getTop` after its timer has been checked.
- **Fix:**

```diff
         while room is not self._edge and len(top) < k:
-            top.extend(room.players())
+            node = room.sentinel.next
+            while node is not room.sentinel and len(top) < k:
+                top.append(node.player)
+                node = node.next
             room = room.below
-        return top[:k]
+        return top
```

- **Why an LLM makes this mistake:** A helper that returns a whole room looks clean, and a final slice makes the output correct. The model checks the result and does not count the work inside the helper.
- **Missing test:** Add this method to `TestScale` in `test_solution.py`.

```python
    def test_small_k_does_not_read_a_crowded_room(self):
        n = 200_000
        for cls in (Game, GameSecondDesign):
            with self.subTest(cls=cls.__name__):
                game = cls(2, n)
                start = time.perf_counter()
                for _ in range(1_000):
                    self.assertEqual(game.getTop(1), [0])
                self.assertLess(time.perf_counter() - start, 1.0)
```

**Bug 2:** `GameThirdDesign.proceedToNextRoom`, lines 221 to 226, gives a new arrival stamp to a player who is already in the last room.

- **What is wrong:** `min` keeps the room number inside the game, and the headcount goes down and up by one, so both stay correct. The code still writes a new stamp. The player then falls behind everyone else in the last room, although the assumptions say that this move changes nothing.
- **Minimal input:** Create `GameThirdDesign(1, 2)`, call `proceedToNextRoom(0)`, and then call `getTop(2)`.
- **Wrong output:** `[1, 0]`
- **Right output:** `[0, 1]`
- **Caught by:** `test_move_in_last_room_changes_nothing`, `test_every_short_game` and `test_against_brute_force`. The test `test_single_room` misses it, because it moves only player 1, who already ranks last.
- **Fix:**

```diff
         current = self._room[playerId]
-        target = min(current + 1, self._last_room)
+        if current == self._last_room:
+            return
+        target = current + 1
```

- **Why an LLM makes this mistake:** Clamping with `min` is a common short way to handle a boundary. It protects the index, so the model treats the edge case as done and forgets the other state that the function updates.

**Bug 3:** `RaceTracker.__init__`, line 259, builds the inner game with one room too few.

- **What is wrong:** Positions run from 0 to `last_room` inclusive, so the inner `Game` needs `last_room + 1` rooms. With one room fewer, the inner game ignores the final move of every player. `get_room` still looks right because the tracker stores positions itself, but the leaderboard uses the old room. A race with `last_room=0` cannot be created at all.
- **Minimal input:** Create `RaceTracker(["A", "B"], last_room=1)`, call `advance("B")`, and then call `leaderboard(2)`.
- **Wrong output:** `["A", "B"]`, while `get_room("B")` returns 1.
- **Right output:** `["B", "A"]`
- **Caught by:** `test_tracker_with_only_room_zero`, which gets a `ValueError`, and `test_against_brute_force`. The test `test_tracker_last_room_is_inclusive` misses it, because the players enter the last two rooms in the same order.
- **Fix:**

```diff
-        self._game = Game(last_room, len(self._names))
+        self._game = Game(last_room + 1, len(self._names))
```

- **Why an LLM makes this mistake:** One class takes a count of rooms and the other takes the number of the last room. Both are integers with similar names, so the model passes one as the other. The correct value from `get_room` then hides the error.

**Scoring:** Give up to 3 points for each bug, for a total of 9.

- Give 1 point for naming the function and the broken rule.
- Give 1 point for a failing input with the actual and the expected result. For Bug 1, accept an input size with a count of the nodes visited or a timing.
- Give 1 point for a small and correct fix that keeps the other tests green.

A score of 8 or 9 is strong, and it needs the silent bug. A score of 5 to 7 is a pass with gaps. A score of 4 or less means that you should repeat the card. A candidate who stops when the tests turn green finds only Bug 2 and Bug 3, and scores at most 6. Take away 1 point for each correct piece of code that the candidate reports as a bug without a failing input.
