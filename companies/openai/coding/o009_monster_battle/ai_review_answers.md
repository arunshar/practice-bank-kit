# o009 AI review answers

This file is the answer key for `ai_candidate.py`. Line numbers refer to the original file.

**Bug 1:** `Team.get_best_attacker`, lines 145 and 146, breaks ties the wrong way.

- **What is wrong:** The code sorts by damage from low to high and then reverses the list. The sort is stable, so equal monsters are in team order before the reversal and in the opposite order after it. The last monster of a tie attacks, but the question says that the earliest one must attack.
- **Minimal input:** `Team("A", [Monster("x", 5, 20), Monster("z", 5, 20)]).get_best_attacker(Monster("t", 5, 1)).name`
- **Wrong output:** `"z"`
- **Right output:** `"x"`
- **Caught by:** `test_tie_goes_to_the_earlier_monster` fails because of this bug alone. `test_best_attacker_after_deaths_in_any_order`, `test_against_direct_simulation` and `test_long_battles_that_open_with_zero_damage` also catch it.
- **Fix:**

```diff
-            ranking = sorted(self._monsters, key=lambda m: m.calculate_damage(defender))
-            ranking.reverse()
+            ranking = sorted(
+                self._monsters, key=lambda m: m.calculate_damage(defender), reverse=True
+            )
```

- **Why an LLM makes this mistake:** Sorting and then reversing looks the same as `reverse=True`, and the two agree when all values differ. Python keeps equal items in their original order under `reverse=True`, and `list.reverse()` does not. The docstring also leaves out the tie rule, which shows that the rule was dropped.

**Bug 2:** `Team.__init__`, line 112, and `Team.get_best_attacker`, lines 148 to 152, share one position across all rankings.

- **What is wrong:** The team keeps a separate ranking for each defender type, but `_best_alive` is a single position for all of them. When dead monsters move the position forward in one ranking, the code skips the same number of places in every other ranking. Living monsters can sit in those places. The method then returns a weaker monster, or it returns `None` while the team still has a living monster.
- **Minimal input:**

```python
p = Monster("p", 1, 10, MonsterType.FIRE)
q = Monster("q", 5, 10, MonsterType.WATER)
team = Team("A", [p, q])
p.take_damage(1)
team.get_best_attacker(Monster("g", 9, 1, MonsterType.GRASS))  # returns q, which is right
team.get_best_attacker(Monster("f", 9, 1, MonsterType.FIRE))
```

- **Wrong output:** The last call returns `None`. The Grass ranking is `[p, q]`, so the first call moves the position to 1. The Fire ranking is `[q, p]`, and place 1 holds the dead `p`.
- **Right output:** The last call returns `q`.
- **Effect on a full battle:** Give team A the monsters `p` (1, 10, FIRE) and `q` (5, 10, WATER). Give team B the monsters `g` (25, 2, GRASS) and `f` (20, 2, FIRE). Then `smart_battle` raises `AttributeError`, because the attacker is `None`. The right log ends with `Battle ends: A wins!`.
- **Caught by:** `test_many_monsters` fails because of this bug alone. `test_best_attacker_after_deaths_in_any_order`, `test_against_direct_simulation` and `test_long_battles_that_open_with_zero_damage` also catch it.
- **Fix:**

```diff
-        self._best_alive = 0
+        self._best_alive: dict[MonsterType | None, int] = {}
```

```diff
-        while self._best_alive < len(ranking):
-            monster = ranking[self._best_alive]
-            if monster.is_alive():
-                return monster
-            self._best_alive += 1
-        return None
+        kind = defender.monster_type
+        position = self._best_alive.get(kind, 0)
+        while position < len(ranking) and not ranking[position].is_alive():
+            position += 1
+        self._best_alive[kind] = position
+        return ranking[position] if position < len(ranking) else None
```

- **Why an LLM makes this mistake:** The method copies the pattern of `get_first_alive`, where one list needs one position. The model added a cache with one list per type and did not notice that the position must be stored per type too. The examples in the question all pass, because none of them needs a second ranking after a monster on the attacking team has died.

**Bug 3:** `_simulate`, line 173, checks for empty teams when it should check for defeated teams.

- **What is wrong:** The question says that both battle functions raise `ValueError` if neither team has a living monster. The code tests only whether both teams have no monsters at all. Two teams whose monsters are all eliminated pass the check, and the code then names team A as the winner. If one team is empty and the other has only eliminated monsters, the same problem appears.
- **Minimal input:**

```python
a, b = Monster("a", 1, 1), Monster("b", 1, 1)
a.take_damage(1)
b.take_damage(1)
battle(Team("A", [a]), Team("B", [b]))
```

- **Wrong output:** `["Battle begins: A vs B", "Battle ends: A wins!"]`
- **Right output:** `ValueError`
- **Caught by:** silent: no existing test catches it. `test_no_living_monster_on_either_side` uses only two empty teams.
- **Fix:**

```diff
-    if not team_a.monsters and not team_b.monsters:
+    if team_a.is_defeated() and team_b.is_defeated():
```

- **Why an LLM makes this mistake:** Models often reduce "no living monster" to "empty list", because an empty input is the edge case that they see most. Battles change the monsters that they receive, so a caller can easily pass in a team that has already lost. The error message says "living monster", which makes the check look right at a glance.
- **Missing test:** Add this method to `EdgeAndErrorTests`.

```python
    def test_two_teams_of_eliminated_monsters_are_an_error(self):
        for run in (battle, smart_battle):
            first, second = Monster("a", 1, 1), Monster("b", 1, 1)
            first.take_damage(1)
            second.take_damage(1)
            with self.assertRaises(ValueError):
                run(Team("A", [first]), Team("B", [second]))
```

**Scoring:** Give up to 3 points for each of the 3 bugs, for a total of 9.

- Give 1 point for naming the faulty line and the rule that it breaks.
- Give 1 point for a small failing input with the wrong output and the right output.
- Give 1 point for a correct fix that breaks nothing else.

A score of 8 or 9 is a strong result, 5 to 7 is a pass that needs more practice, and 4 or less means that you should repeat the card. A candidate who stops when the tests turn green finds Bugs 1 and 2 only and scores at most 6. Take away 1 point for each reported bug that is not real. For example, integer division by 2 is the required rounding, and an attack that deals 0 damage is allowed.
