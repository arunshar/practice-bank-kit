# m003 AI review answers

This file is the answer key for `ai_candidate.py`. Line numbers refer to the original candidate. The inputs below use `make(...)` from `test_solution.py`, which turns values into cards and gives the n-th copy of a value the suit n, counted from 0.

The unchanged candidate fails 6 of the existing tests. With only Bugs 1 and 2 fixed, every existing test passes and Bug 3 is still there.

**Bug 1:** `CardGame.draw_cards`, line 170, skips the last deal when fewer than three cards are left.

- **What is wrong:** The rules say that each deal adds three cards, or all the remaining cards when fewer than three are left. The candidate deals only when at least three cards remain. With 16 starting cards the deck holds 20 more, so the last two cards never reach the table and no game can be perfect.
- **Minimal input:** `game = CardGame(make(1, 5, 9, 2, 8), table_size=3)` and then `game.draw_cards(make(1, 5, 9))`.
- **Wrong output:** `game.table` is `()`, and `game.undealt` still holds the 2 and the 8.
- **Right output:** `game.table` holds the 2 and the 8, and `game.undealt` is `()`.
- **Caught by:** `test_short_final_deal` catches it directly. It also breaks `test_perfect_game_scores_180_and_table_sizes`, `test_benchmark_on_2000_games`, `test_never_below_the_other_strategies` and `test_against_brute_force_on_short_decks`.
- **Fix:** A Python slice already stops at the end of the list, so the guard is not needed.

```diff
-        if len(self._stock) >= TRIPLE_SIZE:
-            self._table.extend(self._stock[:TRIPLE_SIZE])
-            self._stock = self._stock[TRIPLE_SIZE:]
+        self._table.extend(self._stock[:TRIPLE_SIZE])
+        self._stock = self._stock[TRIPLE_SIZE:]
```

- **Why an LLM makes this mistake:** The prompt says that the game "deals three cards", and a length check before a slice looks like careful code. The short last deal appears only in the assumptions, and the usual example has plenty of cards left.

**Bug 2:** `_most_triples`, line 101, tries only the triples that contain the lowest remaining value.

- **What is wrong:** This shortcut is valid when every card must be used, because the lowest card then has to belong to some triple. The function must return the largest number of triples, and the best answer may leave the lowest card unused. When no triple contains the lowest value, the function returns 0 even if other triples exist. Both `improved_strategy` and `best_plan_known_order` rely on this count.
- **Minimal input:** `best_plan_known_order(make(1, 5, 5, 5), table_size=4)`.
- **Wrong output:** `[]`, which earns 0 points.
- **Right output:** One draw with the three 5s, which earns 15 points.
- **Second input:** `play_game(make(1, 2, 2, 4, 5, 8, 9), improved_strategy, table_size=7)` scores 15. The right score is 30, from the draws 2, 4, 9 and 2, 5, 8.
- **Caught by:** `test_is_optimal_once_everything_is_dealt` and `test_against_brute_force_on_short_decks`. The second test also fails because of Bug 1, so it stays red until both bugs are fixed.
- **Fix:** Try every legal triple. The memo and the early stop at `limit` keep the search fast. The line that computes `lowest` is then unused, so remove it too.

```diff
-    lowest = next(value for value in range(1, MAX_VALUE + 1) if counts[value - 1])
     best = 0
     for values in _legal_triples(counts):
-        if values[0] != lowest:
-            continue
         best = max(best, 1 + _most_triples(_remove(counts, values)))
```

- **Why an LLM makes this mistake:** Branching on the lowest item is a standard step in exact-cover and partition problems. An LLM copies the pattern and does not check that this problem allows leftover cards. The benchmark hides the error, because full decks usually do split completely. The 2,000-game benchmark passes with this bug once Bug 1 is fixed.

**Bug 3:** `evaluate_strategy`, line 251, accepts `table_size` and never uses it.

- **What is wrong:** The call to `play_game` leaves out `table_size`, so every game starts with 16 cards. A report for the 15-card variant is really a report for the 16-card game. An impossible table size raises no error.
- **Minimal input:** `evaluate_strategy(naive_strategy, 1, seed=1, table_size=37)`.
- **Wrong output:** The function returns a `Report` for one game.
- **Right output:** It raises `ValueError`, because the table cannot be larger than the deck. With `table_size=15`, the strategy must first see 15 table cards and 21 undealt cards, but the candidate shows it 16 and 20.
- **Caught by:** silent: no existing test catches it. `test_benchmark_on_2000_games` does pass `table_size=15`, but it checks only thresholds and comparisons, and the 16-card game meets them all.
- **Fix:** Pass the argument on.

```diff
-    games = [play_game(deck, strategy) for deck in shuffled_decks(num_games, seed)]
+    games = [play_game(deck, strategy, table_size) for deck in shuffled_decks(num_games, seed)]
```

- **Why an LLM makes this mistake:** The parameter is in the signature, and `play_game` has a default for it. The call therefore runs without an error, and the numbers look believable.
- **Missing test:** Add this method to the `Simulation` class in `test_solution.py`. It fails on the candidate and passes after the fix.

```python
def test_evaluate_strategy_uses_the_table_size(self):
    sizes = []

    def spy(table, undealt):
        sizes.append((len(table), len(undealt)))
        return naive_strategy(table, undealt)

    evaluate_strategy(spy, 1, seed=1, table_size=15)
    self.assertEqual(sizes[0], (15, 21))
    with self.assertRaises(ValueError):
        evaluate_strategy(naive_strategy, 1, seed=1, table_size=37)
```

**Scoring:** Give up to 3 points for each bug, for a total of 9.

- Give 1 point for finding the bug and naming the rule that it breaks.
- Give 1 point for a small failing input with the expected and the actual output.
- Give 1 point for a correct fix that keeps the other tests green. For Bug 3, this point also needs a new test.

| Points | Reading |
|---|---|
| 8 to 9 | This is a strong result. You found the silent bug and proved every claim. |
| 5 to 7 | This is a fair result. You fixed what the tests showed, and you should next compare each parameter with its uses. |
| 0 to 4 | Repeat the card in a few days. Start from the assumptions in `question.md` and check each one against the code. |

Take away 1 point for each reported problem that is not a real bug, down to a minimum of 0.
