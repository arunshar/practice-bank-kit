# m029 AI review answers

Read this file only after you finish the review card. Line numbers refer to the original `ai_candidate.py`.

**Bug 1:** `_build_graph`, lines 32 and 33. The code counts a repeated rule twice but stores it once.

- **What is wrong:** `followers[a]` is a set, so a second copy of the rule `a -> b` changes nothing there. The line `in_degree[b] += 1` still runs for the second copy. The sort later lowers the count of `b` only once, so `b` never becomes ready. A valid list then looks like a contradiction. Four functions read these counts, so `letter_order`, `smallest_letter_order`, `has_unique_order` and `all_letter_orders` all inherit the error. `letter_order_alternative` reads only the follower sets, so it still gives the right answer.
- **Minimal input:** `letter_order(["aa", "ab", "b"])` returns `""`. The right output is `"ab"`, because both neighboring pairs give the same rule that a comes before b. For the same list, `has_unique_order` returns `False` and `all_letter_orders` returns `[]`. The right outputs are `True` and `["ab"]`.
- **Caught by:** `EdgeTests.test_same_rule_seen_twice`, `RandomTests.test_against_all_permutations` and `SizeTests.test_many_words` catch it. The first two also fail because of Bug 2, so they stay red until you fix both bugs. `SizeTests.test_many_words` turns green as soon as you fix Bug 1.
- **Fix:** Raise the count only when the rule is new.

```diff
-                followers[a].add(b)
-                in_degree[b] += 1
+                if b not in followers[a]:
+                    followers[a].add(b)
+                    in_degree[b] += 1
```

- **Why an LLM makes this mistake:** Adding the edge and raising the count are the two standard lines of Kahn's algorithm, and they are correct when the followers are stored in a list. The model switches to a set to remove duplicates and keeps the second line unchanged. The usual short examples never repeat a rule, so the code passes them.

**Bug 2:** `smallest_letter_order`, lines 76 to 84. The code uses a first-in, first-out queue where it needs a min-heap.

- **What is wrong:** The code sorts the starting letters and sorts the followers of each letter. A letter that becomes ready later still goes to the back of the queue, even when it is smaller than the letters that already wait there. The result is a valid order, but it may not be the smallest one.
- **Minimal input:** `smallest_letter_order(["ac", "b"])` returns `"acb"`. The right output is `"abc"`. The only rule is that a comes before b, so b is ready after a, and b is smaller than c.
- **Caught by:** `ExampleTests.test_smallest_examples`, `EdgeTests.test_only_first_difference_counts`, `EdgeTests.test_same_rule_seen_twice` and `RandomTests.test_against_all_permutations` catch it. The first two turn green as soon as you fix Bug 2. The other two also need the fix for Bug 1.
- **Fix:** Keep the ready letters in a heap, and take the smallest one at each step. The followers no longer need sorting.

```diff
+from heapq import heapify, heappop, heappush
...
-    ready = deque(sorted(ch for ch, degree in in_degree.items() if degree == 0))
+    ready = [ch for ch, degree in in_degree.items() if degree == 0]
+    heapify(ready)
...
-        letter = ready.popleft()
+        letter = heappop(ready)
...
-        for follower in sorted(followers[letter]):
+        for follower in followers[letter]:
...
-                ready.append(follower)
+                heappush(ready, follower)
```

- **Why an LLM makes this mistake:** The base function is already written, and adding `sorted` in two places is the smallest edit that looks like an answer. Sorting the neighbors is a familiar way to get a smallest traversal in other graph problems. The docstring claims sorted order at every step, which makes the claim easy to accept without a check.

**Bug 3:** `is_sorted_by`, lines 119 to 124. The code checks only the letters that a comparison reaches.

- **What is wrong:** `question.md` says that `order` must contain every letter in the words, and that anything else raises `ValueError`. The candidate checks membership inside the comparison loop. The loop stops at the first difference and at the end of the shorter word, and it never runs for a list with one word. Unknown letters in all the other positions pass without an error.
- **Minimal input:** `is_sorted_by(["z"], "a")` returns `True`. The right behavior is a `ValueError`. The calls `is_sorted_by(["az", "b"], "ab")` and `is_sorted_by(["a", "ab"], "a")` also return `True`, and both must raise `ValueError`.
- **Caught by:** only `ValidationTests.test_missing_letter_that_no_comparison_reaches` catches it. The two older validation tests, `test_bad_alphabet` and `test_missing_letter_after_an_early_failure`, use only one-letter words in lists of at least two words, so the loop reaches every letter. `RandomTests.test_known_alphabet` always passes a complete alphabet.
- **Fix:** Check every letter before the comparisons start.

```diff
+    if any(ch not in rank for word in words for ch in word):
+        raise ValueError("order must contain every letter in the words")
     in_order = True
     for first, second in zip(words, words[1:]):
         for a, b in zip(first, second):
-            if a not in rank or b not in rank:
-                raise ValueError("order must contain every letter in the words")
             if a != b:
```

- **Why an LLM makes this mistake:** Joining the check with the comparison saves a pass over the words, and it looks efficient. The code even avoids an early return so that a bad letter in a later pair is still reported. That care makes the check look complete, but it covers later pairs and misses later positions in a word.

This is the test method in `ValidationTests` that catches Bug 3. Without it, the whole suite stays green on this bug, so the three inputs in it are the point to remember.

```python
    def test_missing_letter_that_no_comparison_reaches(self):
        for words, order in ((["z"], "a"), (["az", "b"], "ab"), (["a", "ab"], "a")):
            with self.subTest(words=words, order=order):
                with self.assertRaises(ValueError):
                    is_sorted_by(words, order)
```

**Code that is correct:** The body of `letter_order` has no bug of its own, and it detects cycles correctly once Bug 1 is fixed. The same is true of `all_letter_orders`. The depth-first search in `letter_order_alternative` is correct as it stands. The prefix rule in `_build_graph` is correct. The direct-rule check in `has_unique_order` is also correct. That function builds the graph twice, which costs a constant factor and does not change the stated complexity.

**Scoring:** Give up to 3 points for each of the 3 bugs, for a total of 9.

- **One point for finding it:** The candidate names the function and explains the cause.
- **One point for proving it:** The candidate gives a concrete input with the wrong and right outputs.
- **One point for fixing it:** The fix is correct, and the candidate names or writes a test that covers it.

A score of 8 or 9 is strong, and it requires finding Bug 3 by reading, before you run the tests. A score of 5 to 7 is a pass with gaps. A score of 4 or less means that you should repeat the card on another day. Subtract one point for each correct piece of code that the candidate reports as a bug and does not withdraw after testing.
