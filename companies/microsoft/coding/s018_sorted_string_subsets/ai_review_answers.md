# s018 AI review card, answers

`ai_candidate.py` has three planted bugs. The existing tests catch two of them. The line numbers refer to the original file.

| Bug | Function | Line | Caught by an existing test |
|---|---|---|---|
| 1 | `sorted_subsets` (with the cache on `_walk`) | 60 | no |
| 2 | `sorted_unique_subsets` | 138 | yes |
| 3 | `kth_subset` | 169 | yes |

**Bug 1:** `sorted_subsets`, line 60, returns the list that the cache holds.

- **What is wrong:** `_walk` has an `lru_cache`, and `sorted_subsets` hands its cached list straight to the caller. All callers with the same string then share one list. When one caller changes it, every later call with that string returns the changed list. `format_subsets` and `buildSubsequences` read the same list, so they become wrong too.
- **Minimal input:** Run `sorted_subsets("a").clear()` and then call `sorted_subsets("a")`. The second call returns `[]`, and the right output is `["", "a"]`.
- **Caught by:** silent: no existing test catches it. The tests compare results, but they never change a returned list and call again.
- **Fix:** Return a copy. Removing the cache also works.
- **Related cost:** The cache also keeps up to 8 full lists alive. One string of 20 characters holds about 60 MB after the caller drops the result. Results stay correct, so this is not a fourth bug, but a candidate who reports it is right. Removing the cache fixes both problems, and returning a copy fixes only the shared list.

```diff
-    return _walk(s)
+    return list(_walk(s))
```

- **Why an LLM makes this mistake:** Adding `lru_cache` looks like a free speed gain, because three functions use the same walk. The pattern is safe for functions that return strings or numbers. The model does not check that this one returns a mutable list.
- **Missing test:** Add this method to `SortedSubsetsTest` in `test_solution.py`. It fails on the original candidate and passes on the reference solution.

```python
    def test_result_belongs_to_the_caller(self):
        first = sorted_subsets("qr")
        first.clear()
        self.assertEqual(sorted_subsets("qr"), ["", "q", "qr", "r"])
        self.assertEqual(format_subsets("qr"), "\nq\nqr\nr\n")
        self.assertEqual(buildSubsequences("qr"), ["q", "qr", "r"])
```

**Bug 2:** `sorted_unique_subsets`, line 138, skips a repeated character even when the earlier copy is already used.

- **What is wrong:** The check should skip a position only when the previous copy of the same character is also available at this step. The code never compares the previous copy with `start`. Only the first copy of each character in the whole string can ever be used, so results that need a later copy are lost.
- **Minimal input:** `sorted_unique_subsets("aa")` returns `["", "a"]`, and the right output is `["", "a", "aa"]`. For `"aba"`, the code loses `"aa"`, `"aba"` and `"ba"`.
- **Caught by:** `SortedUniqueSubsetsTest.test_examples`, `SortedUniqueSubsetsTest.test_limits`, `SortedUniqueSubsetsTest.test_few_repeats_at_the_length_limit` and `SortedUniqueSubsetsTest.test_random_against_brute_force`.
- **Fix:**

```diff
-            if index > 0 and s[order[index - 1]] == s[position]:
+            if index > 0 and order[index - 1] >= start and s[order[index - 1]] == s[position]:
                 continue
```

- **Why an LLM makes this mistake:** The known solution for subsets with duplicates skips equal neighbors with `i > start and nums[i] == nums[i - 1]`. The model remembers the comparison of neighbors and weakens the first half to `index > 0`. The comment above the line is true, so the code reads as if it were finished.

**Bug 3:** `kth_subset`, line 169, uses `<=` where the block needs `<`.

- **What is wrong:** A block of size `block` covers the offsets 0 to `block - 1`. When `k` equals `block`, the wanted item is the first one of the next block. The code enters the current block and returns a wrong string.
- **Minimal input:** `kth_subset("ab", 3)` returns `"ab"`, and the right output is `"b"`.
- **Caught by:** `KthSubsetTest.test_examples`, `KthSubsetTest.test_long_string`, `KthSubsetTest.test_edges_of_blocks`, `KthSubsetTest.test_index_round_trip_on_50_letters` and `KthSubsetTest.test_random_against_brute_force`.
- **Fix:**

```diff
-            if k <= block:
+            if k < block:
```

- **Why an LLM makes this mistake:** Many k-th item problems count `k` from 1, and `k <= block` is right there. This question counts from 0. The model mixes the two conventions, and the first results of a string such as `"cab"` still look right.

**Correct code that can look wrong:** Do not count these as bugs.

- `buildSubsequences` returns a slice of the shared list. The slice is a new list, so its own result is safe to change.
- `_walk` is recursive. The depth is at most 21, because `sorted_subsets` checks the length first.
- `iter_sorted_subsets` checks its input and then returns another generator. That is right, because a check inside a generator would run only at the first `next`.
- `_iterate` pops from `path` only when `path` is not empty. The last frame belongs to the empty prefix, which has no character to remove.
- `kth_subset` tests for `bool` before `int`. That is right, because `bool` is a subclass of `int` in Python.

**Scoring:** Give up to 3 points for each of the 3 bugs, for a total of 9.

| Points | What the candidate did for one bug |
|---|---|
| 1 | Found the line and said what is wrong. |
| 1 | Proved it with an input, the wrong result and the right result. For Bug 1, the proof needs two calls. |
| 1 | Fixed it with a small change that breaks nothing else. |

- **8 to 9 points:** This is a strong result. The candidate found the silent bug by asking who owns the returned list.
- **5 to 7 points:** This is a pass. The usual gap is Bug 1, because the test run gives no sign of it.
- **0 to 4 points:** This is not a pass yet. Practice tracing the block edges and the repeated characters by hand on strings of two characters.
- **Bonus:** Add 1 point for a working test that catches Bug 1.
- **Penalty:** Take away 1 point for each correct line that the candidate reports as a bug without a failing input.
