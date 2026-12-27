# m015 AI review answers

The candidate has three planted bugs. Two of them make existing tests fail, and one is silent. Line numbers refer to the original `ai_candidate.py`.

**Bug 1:** `find_containing_string_v2`, line 65, stops too early and misses equal strings.

- **What is wrong:** The loop breaks when a candidate is as long as the entry. A candidate of the same length can still match when it is an equal string at another position, and the contract counts that as a match. Only strictly longer candidates can be skipped.
- **Minimal input:** `find_containing_string_v2(["ab", "ab"])` returns `None`. The right output is `"ab"`.
- **Caught by:** `ContainingStringTest.test_cases_for_every_approach` and `ContainingStringTest.test_random_against_brute_force`.
- **Fix:**

```diff
-            if len(words[j]) >= len(outer):
+            if len(words[j]) > len(outer):
                 break
```

- **Why an LLM makes this mistake:** The usual reasoning is that a container must be longer than what it contains. That is true for different strings, and the duplicate rule is easy to forget because it sits in the assumptions.

**Bug 2:** `_iter_pairs`, lines 219 and 220, breaks the tie rule for the inner index. The error shows in `find_containing_pair`.

- **What is wrong:** `best[node]` must hold the smallest index over the node and its whole chain of suffixes. The code looks at the chain only when no entry ends at the node itself. A longer entry therefore hides a shorter suffix that has a smaller index. The functions that return strings stay correct, because some match is still found.
- **Minimal input:** `find_containing_pair(["xab", "b", "ab"])` returns `(0, 2)`. The right output is `(0, 1)`, because `"b"` is also inside `"xab"` and has the smaller index.
- **Caught by:** `ContainingStringTest.test_random_against_brute_force`. That test stops at its first failure, which comes from Bug 1, so the message about the pair appears only after you fix Bug 1. The hand-written cases in `test_index_pairs` do not catch it.
- **Fix:**

```diff
-            if first[child] == missing:
-                best[child] = best[fail[child]]
+            best[child] = min(first[child], best[fail[child]])
```

- **Why an LLM makes this mistake:** Many Aho-Corasick programs report the longest match at each position, so "use the node's own entry, or else follow the link" is a familiar pattern. The rule here asks for the smallest index, which is a different order.

**Bug 3:** `find_containing_string_v3`, line 80, hides a scan of the whole list inside the main loop.

- **What is wrong:** `words.count(outer)` reads all $n$ entries, and the loop calls it for every entry. This adds about $n^2$ string comparisons, so the docstring's $O(T D L)$ expected time is false. All answers are still correct.
- **Minimal input:** Use `n` distinct strings of equal length, such as `[f"{i:06d}" for i in range(n)]`. The answer is `None` in both versions, so the cost is the evidence. In one run, the candidate took 0.21 s, 0.99 s and 4.35 s for `n` of 5,000, 10,000 and 20,000. The fixed version took 0.0007 s, 0.0012 s and 0.0024 s. For 500 such strings, the candidate makes 249,500 equality comparisons, and the right count is close to zero.
- **Caught by:** silent: no existing test catches it.
- **Fix:** Count all the entries once, before the loop. A `Counter` also works as the hash set.

```diff
-from collections import deque
+from collections import Counter, deque
...
-    vocabulary = set(words)
+    vocabulary = Counter(words)
...
-        if words.count(outer) > 1:
+        if vocabulary[outer] > 1:
             return outer
```

- **Why an LLM makes this mistake:** `words.count(outer) > 1` is short and reads like the rule in the prompt. The cost of the call does not show in the line, and small tests never reveal it.

This test catches Bug 3. It counts comparisons, so it does not depend on the speed of the machine. Add both classes to `test_solution.py`, which already imports what they need.

```python
class CountingWord(str):
    """A string that counts how often it is compared for equality."""

    comparisons = 0
    __hash__ = str.__hash__

    def __eq__(self, other):
        CountingWord.comparisons += 1
        return str.__eq__(self, other)

class HashSetCostTest(unittest.TestCase):
    def test_v3_does_not_scan_the_list_for_every_entry(self):
        words = [CountingWord(f"{number:04d}") for number in range(500)]
        CountingWord.comparisons = 0
        self.assertIsNone(find_containing_string_v3(words))
        self.assertLess(CountingWord.comparisons, 10 * len(words))
```

**Missing tests:** The suite needs the cost test above. It also needs a named case for the tie rule, such as `(["xab", "b", "ab"], "xab", (0, 1))` in `CASES`, so that Bug 2 does not depend on a random input.

**Scoring:** Give up to 3 points for each bug, for a total of 9.

- Give 1 point for finding the bug and naming the broken rule.
- Give 1 point for a proof. Bugs 1 and 2 need an input with the wrong and the right output. Bug 3 needs a measurement or a clear count of the comparisons.
- Give 1 point for a small, correct fix and a test that would have caught the bug.
- A score of 8 or 9 is strong. A score of 5 to 7 is a pass with gaps. A score of 4 or less means that you should repeat the card.
- Take away 1 point for each correct piece of code that you report as a bug without a failing input.
- Finding only the two bugs that the tests show gives at most 6 points. The third one needs a check of the stated complexity.
