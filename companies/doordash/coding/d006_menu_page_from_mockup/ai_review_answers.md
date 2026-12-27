# d006 AI review answers

This file is the answer key for [ai_review.md](ai_review.md). Line numbers refer to the original `ai_candidate.py`. The original passes 42 of the 45 existing tests.

**Bug 1:** An empty time window is treated as a window that lasts all day.

- **Where:** `is_open`, line 252.
- **What is wrong:** The test `start < end` sends the case `start == end` to the branch for windows that pass midnight. That branch returns `now_minute >= start or now_minute < end`, which is true for every minute when the two values are equal. The assumptions in question.md say that such a window is empty, so the category is never shown.
- **Minimal input:** `is_open(Category("c", "C", (600, 600)), 600)`
- **Wrong output:** `True`
- **Right output:** `False`
- **Caught by:** `IsOpenTest.test_windows`, in the cases `(600, 600)` and `(0, 0)`, and `BuildSectionsTest.test_random_against_brute_force`.
- **Why an LLM makes this mistake:** The usual pattern has one branch for normal windows and one for windows that pass midnight. Both `<` and `<=` look natural there, and typical examples never use equal ends. Many real systems also read equal ends as "open 24 hours", so the model can follow that habit and miss the stated rule.

```diff
-    if start < end:
+    if start <= end:
         return start <= now_minute < end
```

**Bug 2:** A successful reload keeps expanded ids that no longer exist.

- **Where:** `MenuPage.finish_load`, line 359. The missing line belongs right after it.
- **What is wrong:** The method drops pressed tags that the new menu lacks, but it does not do the same for expanded categories. The old id stays in `_expanded` without any visible effect. If a later menu brings the category back, its section opens although the user never expanded it there. The rule in question.md says that a reload drops both kinds of state.
- **Minimal input:** Use `MenuPage(limit=1)` and a menu with category `a` and two items. Load it and call `toggle_category("a")`. Load `{"categories": [], "items": []}`, then load the first menu again and call `view()`.
- **Wrong output:** Section `a` shows 2 items with the control `"See less"`.
- **Right output:** Section `a` shows 1 item with the control `"See more"`.
- **Caught by:** `MenuPageTest.test_reload_drops_state_that_no_longer_exists`, in its last assertion.
- **Why an LLM makes this mistake:** The rule names two sets in one sentence, and the model handles only the first one. A stale id is harmless in `build_sections`, so the page looks right after a single reload. The error needs a sequence of three loads to appear.

```diff
         self._active.intersection_update(filter_tags(menu))
+        self._expanded.intersection_update(c.id for c in menu.categories)
         self._status = STATUS_READY
```

**Bug 3:** The page shows no message when it is empty and no filter is pressed.

- **Where:** `MenuPage._message`, line 410.
- **What is wrong:** The extra condition `self._active` limits the empty message to pages with a pressed filter. The docstring of `view` says that the message is `EMPTY_MESSAGE` whenever the page is ready and has no section. An empty menu and a menu whose categories are all closed also have no section, and the user then sees a blank page.
- **Minimal input:** Create `page = MenuPage()`, call `page.finish_load(page.start_load(), {"categories": [], "items": []})`, and read `page.view().message`.
- **Wrong output:** `""`
- **Right output:** `"No items match"`
- **Caught by:** silent: no existing test catches it. `test_no_match_message` presses two filters first, so the extra condition is true there.
- **Why an LLM makes this mistake:** The text "No items match" sounds like the result of a filter, so the model adds a condition that seems sensible. It forgets that opening hours and an empty menu can also remove every section.

```diff
-        if self._status == STATUS_READY and self._active and not sections:
+        if self._status == STATUS_READY and not sections:
             return EMPTY_MESSAGE
```

This test method catches the silent bug. Add it to `MenuPageTest` in `test_solution.py`, where the `item` helper and the imports already exist.

```python
    def test_empty_message_without_a_pressed_filter(self):
        closed = {"categories": [{"id": "b", "name": "Breakfast", "hours": [420, 660]}],
                  "items": [item("b1", "b")]}
        for payload in ({"categories": [], "items": []}, closed):
            with self.subTest(payload=payload):
                page = MenuPage()
                page.finish_load(page.start_load(), payload)
                view = page.view(720)
                self.assertEqual((view.status, view.message, view.sections),
                                 (STATUS_READY, EMPTY_MESSAGE, ()))
```

**Scoring:** The card has 3 bugs. Give each bug up to 3 points, for a total of 9.

- Give 1 point for finding the bug and naming the rule that it breaks.
- Give 1 point for a small failing input with the wrong output and the right output.
- Give 1 point for a correct fix that breaks no other test.

| Points | Meaning |
|---|---|
| 8 to 9 | This is a strong review. It includes the silent bug and a test for it. |
| 5 to 7 | This is a fair review. The candidate probably relied on the failing tests and missed the silent bug. |
| 0 to 4 | Practice again. Check each assumption in question.md against the code, one at a time. |

Take away 1 point for each false alarm that the candidate defends as a bug after checking it. For example, `(container_width + gap) // (min_card_width + gap)` is correct, and so is the check for a single string in `build_sections`.
