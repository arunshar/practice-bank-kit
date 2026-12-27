# s024 AI review card, answers

`ai_candidate.py` has three planted bugs. The existing tests catch two of them. The line numbers refer to the original file.

| Bug | Function | Line | Caught by an existing test |
|---|---|---|---|
| 1 | `_topological_sort`, seen through `order_status` | 67 | yes |
| 2 | `smallest_order` | 107 | yes |
| 3 | `is_sorted_under` | 165 | no |

**Bug 1:** `_topological_sort`, line 67, counts the ready letters after it has already removed one.

- **What is wrong:** A choice exists when two or more letters are ready at the same moment. The code calls `popleft()` first and then tests `len(ready) > 1`, so it needs three ready letters before it reports a choice. When exactly two letters are ready, `order_status` returns `"unique"` for an input with several valid orders. The order itself is still correct, so `find_order` and `alien_order` are not affected.
- **Minimal input:** `order_status(["hi"])` returns `"unique"`, and the right output is `"many"`, because both `"hi"` and `"ih"` are valid. The input `["xyz"]` hides the bug, because three letters are ready at the start.
- **Caught by:** `test_choice_that_appears_late` and `test_against_every_permutation`. The test `test_order_status` misses it, because its `"many"` example starts with three ready letters.
- **Fix:**

```diff
     while ready:
-        letter = ready.popleft()
         if len(ready) > 1:
             had_choice = True
+        letter = ready.popleft()
         order.append(letter)
```

- **Why an LLM makes this mistake:** The loop `while ready: letter = ready.popleft()` is a fixed pattern in the training data, so the model writes those two lines first. It then adds the extra check below them with the usual threshold of "more than one". Each line looks right alone, and only their order is wrong.

**Bug 2:** `smallest_order`, line 107, adds a new letter to the heap with a plain `append`.

- **What is wrong:** `heappop` gives the smallest item only when the list is a valid heap. `ready.append(follower)` puts the new letter at the end and does not move it to its place. A small letter that becomes ready late can then wait behind a larger one. The result is a valid order, but it is not always the smallest one.
- **Minimal input:** `smallest_order(["b", "a", "ac"])` returns `"bca"`, and the right output is `"bac"`. The only constraint is b < a. After b is taken, the list is `["c", "a"]`, and `heappop` returns c.
- **Caught by:** `test_smallest_order_uses_new_letters_at_once`, `test_only_first_difference_counts` and `test_against_every_permutation`.
- **Fix:**

```diff
             if indegree[follower] == 0:
-                ready.append(follower)
+                heapq.heappush(ready, follower)
     return "".join(order) if len(order) == len(followers) else ""
```

- **Why an LLM makes this mistake:** The model adapts the queue version of Kahn's algorithm that it wrote a few lines earlier. It changes the line that takes a letter out and forgets the line that puts one in. Python does not help, because a heap is an ordinary list and `append` raises no error.

**Bug 3:** `is_sorted_under`, lines 165 and 166, returns before it checks that the order covers every letter.

- **What is wrong:** The function returns `False` as soon as the list has a prefix conflict. The check for missing letters comes after that return, so it never runs for such a list. The assumption about a known order in `question.md` says that the function raises `ValueError` when `order` lacks a letter that some word uses. It makes no exception for a list with a conflict. The caller would read `False` as "the words are not sorted" and would not learn that the order is incomplete.
- **Minimal input:** `is_sorted_under(["ab", "a"], "a")` returns `False`, and the right result is a `ValueError`, because the order lacks the letter b. The reversed list `["a", "ab"]` with the same order does raise the error.
- **Caught by:** silent: no existing test catches it. `test_is_sorted_under_rejects_a_bad_order` uses only lists without a prefix conflict. `test_is_sorted_under` has a prefix conflict, but its order holds every letter. The random test always builds a complete order.
- **Fix:** Check the arguments first, and use the prefix conflict only in the final answer.

```diff
     followers, _, bad_pair = _build_graph(words)
-    if bad_pair is not None:
-        return False
-
     missing = [letter for letter in followers if letter not in rank]
     if missing:
         raise ValueError(f"the order lacks these letters: {missing!r}")

-    return all(
+    return bad_pair is None and all(
```

- **Why an LLM makes this mistake:** Every other function in the file handles `bad_pair` right after it builds the graph, and an early return is correct there. The model repeats the same lines here. This function also has to validate its second argument, and the early return skips that step.
- **Missing test:** Add this method to `VariantTests` in `test_solution.py`. It fails on the original candidate and passes on the reference solution.

```python
    def test_missing_letter_raises_even_with_a_prefix_conflict(self):
        for words, order in ((["ab", "a"], "a"), (["a", ""], ""), (["ab", "a", "c"], "ab")):
            with self.subTest(words=words, order=order):
                with self.assertRaises(ValueError):
                    is_sorted_under(words, order)
        self.assertFalse(is_sorted_under(["ab", "a"], "ab"))
```

**Correct code that can look wrong:** Do not count these as bugs.

- `smallest_order` starts with `sorted(...)` and never calls `heapify`. That is right, because a sorted list is already a valid heap.
- `_build_graph` keeps reading after it finds a prefix conflict. That is right, because the whole list must be checked for items that are not strings.
- `find_conflict` overwrites `predecessor[follower]` when a letter has several remaining predecessors. Any one of them works, because each remaining letter still has at least one remaining predecessor and the backward walk must repeat.
- `is_valid_answer` gives an unknown letter the rank -1. That is right, because the last line rejects any order that lacks a letter.
- `_topological_sort` starts with a plain queue and gives no special order. That is right, because the base problem accepts any valid order.

**Scoring:** Give up to 3 points for each of the 3 bugs, for a total of 9.

| Points | What the candidate did for one bug |
|---|---|
| 1 | Found the line and said what is wrong. |
| 1 | Proved it with a small input, the wrong output and the right output. |
| 1 | Fixed it with a small change that breaks nothing else. |

- **8 to 9 points:** This is a strong result. The candidate found the silent bug by comparing the code with the assumptions.
- **5 to 7 points:** This is a pass. The usual gap is Bug 3, because the test run gives no sign of it.
- **0 to 4 points:** This is not a pass yet. Practice reading each function against its assumption before you run the tests.
- **Bonus:** Add 1 point for a working test that catches Bug 3.
- **Penalty:** Take away 1 point for each correct line that the candidate reports as a bug without a failing input.
