# u012 AI review answers

Line numbers refer to the original `ai_candidate.py`. The untouched candidate passes 22 of the 28 tests.

**Bug 1:** The default rule gives a tie to the wrong player. It is in `_larger_rank_wins`, line 86, which `play_bracket` and `solve_text` use.

- **What is wrong:** The rule returns `rank_a > rank_b`. On equal ranks it returns `False`, so the second player wins. The statement says that the player listed first wins a tie.
- **Minimal input:** `play_bracket([4, 4])`
- **Wrong output:** `(1, 4, [[(0, 1, 1)]])`
- **Right output:** `(0, 4, [[(0, 1, 0)]])`
- **Caught by:** `test_first_player_wins_tie`, `test_equal_best_ranks_report_the_first_index`, `test_random_against_leftmost_best` and `test_largest_size`.
- **Why an LLM makes this mistake:** "The larger rank wins" translates directly to `>`. The tie rule is in a separate list of assumptions, and the examples have no ties. The printed ranks also stay correct on a tie, so only the indices show the error.

```diff
-    return rank_a > rank_b
+    return rank_a >= rank_b
```

**Bug 2:** The balanced order is off by one in every odd round. It is in `balanced_seeding_order`, line 174.

- **What is wrong:** The code uses `size + 1` as the sum of the two ranks in a match. That is right for an even round. In an odd round rank 1 has the bye, so the other ranks `2..size` pair up and their sum is `size + 2`. The code then repeats some ranks and drops others.
- **Minimal input:** `balanced_seeding_order(3)`
- **Wrong output:** `[2, 2, 1]`
- **Right output:** `[2, 3, 1]`
- **A second input:** `balanced_seeding_order(6)` returns `[2, 5, 2, 5, 6, 1]`, but `[2, 5, 3, 4, 6, 1]` is right. The size 6 is even, and the odd round of 3 players comes later.
- **Caught by:** `test_every_small_size` and `test_balanced_pairs`. The test `test_balanced_eight` still passes, because a power of two has no odd round above the final player.
- **Why an LLM makes this mistake:** The well-known version of this problem has a power of two players, and there the sum is always `size + 1`. The model keeps that formula and adds the bye as a special case, but it does not derive the sum again.

```diff
-        pair_sum = size + 1
+        pair_sum = 2 * len(order) + 1
```

Here `len(order)` is the number of survivors, so the new sum is `size + 1` for an even size and `size + 2` for an odd size.

**Bug 3:** A made-up opponent can beat a real player who has a bye. It is in `tournament_rounds`, line 70, and the value is used on line 75.

- **What is wrong:** The code fills the empty place in an odd round with `-1`, or with `MAX_RANK + 1` when the smaller number wins. These values were chosen for ranks from 0 to 10^9. That limit belongs to Form 2. Form 1 accepts every integer, and the statement says that negative ranks are legal. A last player with a rank below `-1` loses to the filler, and a number that no player holds enters the results.
- **Minimal input:** `tournament_rounds([-3, -1, -5], allow_byes=True)`
- **Wrong output:** `[[-3, -1, -5], [-1, -1], [-1]]`
- **Right output:** `[[-3, -1, -5], [-1, -5], [-1]]`
- **The other direction:** `tournament_rounds([4, 6, 2000000000], higher_wins=False, allow_byes=True)` gives `[4, 1000000001]` as its second list, but `[4, 2000000000]` is right.
- **Caught by:** silent: no existing test catches it. The bye tests use only small positive ranks, and the tests with negative ranks use only power-of-two sizes, which have no bye.
- **Why an LLM makes this mistake:** A filler value removes a special case and makes the loop short. The model takes its range from the limits that it sees in the statement, and it does not notice that they cover only the text form.

```diff
-    # A bye is a match against an opponent who always loses.
-    bye = -1 if higher_wins else MAX_RANK + 1
-
...
-        pairs = zip_longest(current[0::2], current[1::2], fillvalue=bye)
-        rounds.append([pick(a, b) for a, b in pairs])
+        rounds.append(
+            [pick(current[i : i + 2]) for i in range(0, len(current), 2)]
+        )
```

The last slice of an odd round has one element, so the last player advances and no filler is needed. The import of `zip_longest` is then unused, and you can delete it.

This test method catches the bug. Add it to `TournamentRoundsTest`.

```python
    def test_bye_keeps_any_integer_rank(self):
        self.assertEqual(
            tournament_rounds([-3, -1, -5], allow_byes=True),
            [[-3, -1, -5], [-1, -5], [-1]],
        )
        big = 2 * 10**9
        self.assertEqual(
            tournament_rounds([4, 6, big], higher_wins=False, allow_byes=True),
            [[4, 6, big], [4, big], [4]],
        )
```

**What the tests show:** The four failing tests for Bug 1 and the two for Bug 2 do not overlap. If you fix only Bugs 1 and 2, all 28 tests pass and Bug 3 is still there.

**Scoring:** Give up to 3 points for each of the 3 bugs, for a total of 9.

- Give 1 point for finding the bug and naming the rule that it breaks.
- Give 1 point for a small failing input with the correct expected output.
- Give 1 point for a correct fix that breaks nothing else.

A score of 8 or 9 is strong, and it must include Bug 3. A score of 5 to 7 is a pass if the candidate also names the missing test for byes with negative ranks. A score below 5 means that the candidate relied on the test run and should practice reading the code against the statement. Take off 1 point for each reported problem that is not a real bug, and do not go below zero.
