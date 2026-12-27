# e003 AI review answers

Do not read this file before you try the card in `ai_review.md`. Line numbers refer to the original `ai_candidate.py`.

**Bug 1:** The search window in `text_before_stop` is too short (line 38).

- **What is wrong:** After a match at `cut`, the code searches for the next stop sequence with `text.find(stop, 0, cut)`. The third argument of `find` limits where the match must end. A stop sequence that begins before `cut` and ends after it is therefore missed. The result then depends on the order of the list. The final step of `stream_before_stop_relaxed` calls this function, so that variant inherits the bug.
- **Minimal input:** `text_before_stop("ab", ["b", "ab"])`
- **Wrong output:** `"a"`
- **Right output:** `""`, because `ab` begins at position 0.
- **Caught by:** `WholeTextTests.test_examples` (the `xabcd` case) and `RandomTests.test_against_brute_force`.
- **Fix:**

```diff
-        start = text.find(stop, 0, cut)
+        start = text.find(stop, 0, cut + len(stop) - 1)
```

- **Why an LLM makes this mistake:** The idea "only an earlier start can help" is correct, and `cut` looks like the natural bound for it. The model mixes up a bound on the start of a match with a bound on its end.

**Bug 2:** The trie in `_StopTrie._link` never passes matches along the failure links (line 72).

- **What is wrong:** `match[node]` is set only where a whole pattern ends in the trie. A shorter stop sequence can also end at a node that lies inside a longer one. The failure link of that node leads to the shorter stop sequence, but `match` is never copied from there. The stream then misses the shorter stop sequence. The first-to-finish option has the same fault, because `_reachable_patterns` and `push` both read `match`.
- **Minimal input:** `list(stream_before_stop(["abd"], ["b", "abc"]))`
- **Wrong output:** `["abd"]`
- **Right output:** `["a"]`, because `abc` fails at `d` and `b` then counts.
- **Caught by:** `StreamExampleTests.test_earlier_start_fails`, `StreamExampleTests.test_first_to_end`, `StreamEdgeTests.test_waiting_stop_is_settled_by_the_end_of_the_stream`, `StreamEdgeTests.test_waiting_stop_is_replaced_twice`, `VariantTests.test_first_to_end_does_not_wait_for_a_beaten_stop` and `RandomTests.test_against_brute_force`.
- **Fix:** Breadth-first order finishes the shallower failure target first, so one copy for each node is enough.

```diff
             node = queue.popleft()
+            if self.match[node] is None:
+                self.match[node] = self.match[self.fail[node]]
             for symbol, child in self.children[node].items():
```

- **Why an LLM makes this mistake:** Building the failure links is the well-known part of Aho-Corasick. The step that passes on the matches is short and easy to leave out. The code still works whenever no stop sequence lies inside another one, so simple examples look right.

**Bug 3:** `stream_before_stop_relaxed` reads `stop_sequences` twice (line 235).

- **What is wrong:** The signature accepts any iterable. `_validate_stops` copies it into the list `stops`, which uses up a generator or an iterator. The next line reads `stop_sequences` again to find the longest length. It finds nothing and falls back to the default of 1. The code then holds nothing back between chunks, so it misses each stop sequence that crosses a chunk boundary. No error is raised, and a stop sequence inside one chunk still works.
- **Minimal input:** `list(stream_before_stop_relaxed(["a", "b"], iter(["ab"])))`
- **Wrong output:** `["a", "b"]`
- **Right output:** `[]`
- **Caught by:** silent: no existing test catches it. The suite passes an iterator only to `text_before_stop`, and it passes lists to every streaming function.
- **Fix:**

```diff
-    longest = max((len(stop) for stop in stop_sequences), default=1)
+    longest = max((len(stop) for stop in stops), default=1)
```

- **Why an LLM makes this mistake:** The parameter name is still in scope and describes the data well, so the model uses it again after the copy. Most examples pass a list, where both names give the same answer. The `default=1` is needed for an empty stop list, and here it also hides the failure.
- **Missing test:** Add this method to `StreamEdgeTests`. It fails on the original candidate and passes after the fix.

```python
def test_stop_sequences_may_be_a_one_shot_iterator(self):
    for stream in (stream_before_stop, stream_before_stop_relaxed):
        with self.subTest(stream=stream.__name__):
            got = "".join(stream(["x<e", "nd>y"], iter(["<end>"])))
            self.assertEqual(got, "x")
```

**Scoring:** There are 3 bugs. Give up to 3 points for each one, for a total of 9.

- Give 1 point for naming the faulty line and the rule that it breaks.
- Give 1 point for a small failing input with both the wrong output and the right output.
- Give 1 point for a correct fix that breaks nothing else. For Bug 3, this point also needs a test that catches the bug.

A score of 8 or 9 is strong. A score of 5 to 7 is a pass with gaps. A score of 4 or less means that you should repeat the card. The existing tests show Bugs 1 and 2, so finding Bug 3 is the best sign that you read the code against the statement. Take off 1 point for each reported problem that is not real, such as a claim that waiting after a complete stop sequence is wrong under the first-to-begin rule.
