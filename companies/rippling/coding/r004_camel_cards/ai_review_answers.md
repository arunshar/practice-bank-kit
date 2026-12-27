# r004 AI review answers

Read this page only after you finish the card. The candidate has three planted bugs. The existing tests catch two of them, and one is silent.

## Bugs

**Bug 1:** `GroupType.can_become`, the line `return all(have <= want for have, want in zip(known, self.sizes))`.

- **What is wrong:** `zip` stops at the shorter sequence. When the known cards have more different labels than the type has groups, the extra labels are never checked. The code then accepts a type that the hand cannot reach. It also fills the lost cards with labels that do not fit the type.
- **Minimal input:** `best_hand("123", four_card_rules())` returns `"1239"`, which is a high card. The right output is `"1233"`, which is one pair. With five cards, `best_hand("2334")` returns `"23349"`, and the right output is `"23344"`.
- **Caught by:** `Completion.test_two_pair_is_better_than_repeating_one_label`, `Completion.test_every_partial_with_at_most_three_lost` and `Completion.test_every_four_card_mask_on_three_labels`. `LostCards.test_random_against_brute_force` also fails, because `evaluate_partial` uses the completions.
- **Fix:**

```diff
-        return all(have <= want for have, want in zip(known, self.sizes))
+        return len(known) <= len(self.sizes) and all(
+            have <= want for have, want in zip(known, self.sizes))
```

- **Why an LLM makes this mistake:** The `all(... zip(...))` pattern is short and common, and it reads like a full comparison. It works for the source example `"99"`, because one known label never exceeds the number of groups.

**Bug 2:** `evaluate_partial`, the two lines that compare a worst hand with a best hand by using `>= 0`.

- **What is wrong:** A result of 0 means that the worst completion of one hand equals the best completion of the other. A tie is then still possible, so the known cards do not prove a win. The statement asks for `"UNKNOWN"` in that case.
- **Minimal input:** `evaluate_partial("999?", "9991")` returns `"HAND_1"`. The right output is `"UNKNOWN"`, because the lost card may be a 1. The second line has the same error: `evaluate_partial("9991", "999?")` returns `"HAND_2"`, and the right output is `"UNKNOWN"`.
- **Caught by:** `LostCards.test_possible_tie_is_unknown`, `LostCards.test_random_against_brute_force` and `Completion.test_smallest_and_largest_hand_size`.
- **Fix:** Change both lines.

```diff
-    if rules.compare(worst1, best2) >= 0:
+    if rules.compare(worst1, best2) > 0:
         return HAND_1
-    if rules.compare(worst2, best1) >= 0:
+    if rules.compare(worst2, best1) > 0:
         return HAND_2
```

- **Why an LLM makes this mistake:** The phrase "the worst case is at least as good as the best case" sounds like a proof of a win. It proves only that the hand does not lose. The model treats a boundary value as part of the win and does not check the tie rule.

**Bug 3:** `Hand.compare`, the line `if self.rules.hand_size != other.rules.hand_size:`.

- **What is wrong:** The statement says that comparing two `Hand` objects with different rules raises `ValueError`. The code checks only the hand size. Two rulesets of the same size can have different rankings, for example after `with_type`. The code then silently uses the ranking of the left hand.
- **Minimal input:** Let `base = four_card_rules()` and `extended = base.with_type(Straight(), above="one pair")`, with the `Straight` class from `test_solution.py`. The call `Hand("1234", base).compare(Hand("3211", extended))` returns `-1`. The right output is a `ValueError`. The reversed call `Hand("3211", extended).compare(Hand("1234", base))` also returns `-1`, so each hand claims that it loses to the other.
- **Caught by:** silent: no existing test catches it. `HandObject.test_invalid` compares a four-card hand with a five-card hand only, and the size check handles that case.
- **Fix:**

```diff
-        if self.rules.hand_size != other.rules.hand_size:
+        if self.rules.type_names() != other.rules.type_names():
```

- **Why an LLM makes this mistake:** The two built-in rulesets differ in size, so the size looks like a good stand-in for the rules. The error message states the full rule, and this makes the weak check look complete. The model does not connect the check with `with_type`, which creates a second ranking of the same size.

This test catches the silent bug. Add it to the `HandObject` class in `test_solution.py`:

```python
    def test_same_size_with_another_ranking_is_rejected(self):
        base = four_card_rules()
        extended = base.with_type(Straight(), above="one pair")
        with self.assertRaises(ValueError):
            Hand("1234", base).compare(Hand("3211", extended))
        with self.assertRaises(ValueError):
            Hand("3211", extended).compare(Hand("1234", base))
```

## Scoring

**Scoring:** Give up to three points for each bug, for a total of nine.

- One point is for finding the bug and naming the line.
- One point is for a failing input with both the wrong output and the right output.
- One point is for a correct fix that breaks no other test.

| Points | Meaning |
|---|---|
| 8 to 9 | This is a strong result. You found all three bugs, including the silent one. |
| 6 to 7 | This is a good result. You probably fixed both tested bugs and missed the silent one. |
| 3 to 5 | You relied on the failing tests or left a proof or a fix incomplete. Repeat the card in a week. |
| 0 to 2 | Review `solution.md` first, and then repeat the card. |

Take away one point for each correct line that you reported as a bug without a failing input. If you fixed only one of the two lines in Bug 2, do not count the point for the fix.
