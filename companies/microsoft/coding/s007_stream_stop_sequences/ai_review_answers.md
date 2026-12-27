# s007 AI review card, answers

`ai_candidate.py` has three planted bugs. The existing tests catch two of them. The line numbers refer to the original file.

| Bug | Function | Line | Caught by an existing test |
|---|---|---|---|
| 1 | `_Automaton.__init__` | 40 | yes |
| 2 | `_drive`, seen through `stream_until_stop` and `stream_bytes_until_stop` | 175 | yes |
| 3 | `_drive_ids`, seen through `stream_token_ids_until_stop` | 209 and 218 | no |

**Bug 1:** `_Automaton.__init__`, line 40, never passes the end mark along the failure links.

- **What is wrong:** A node must count as an end when its string has a complete stop as its ending. The code marks only the last node of each stop. When the text follows a longer stop, the automaton sits on that longer branch and does not see the shorter stop that has just ended. `_build_automaton` uses the same marks to drop the stops that can never win, so it also fails to drop `abcd` when `bc` is present.
- **Minimal input:** `list(stream_until_stop(["xabce"], ["abcd", "bc"]))` returns `["xabce"]`, and the right output is `["xa"]`. The stop `bc` is shown to the user, and the stream does not end.
- **Caught by:** `test_first_to_end_wins`, `test_stop_with_another_stop_inside_never_delays_text` and `test_against_brute_force`.
- **Fix:**

```diff
         while queue:
             node = queue.popleft()
+            if self.ends[self.fail[node]]:
+                self.ends[node] = True
             for symbol, child in self.children[node].items():
```

- **Why an LLM makes this mistake:** The trie and the failure links are the well-known part of Aho-Corasick, and the step that passes the end marks along is easy to leave out. The code still works for one stop, and for any list in which no stop lies inside another one. Most examples look like that.

**Bug 2:** `_drive`, line 175, checks `stopped` before it feeds a chunk, so it reads one chunk too many.

- **What is wrong:** The `for` statement reads the next chunk before the body runs. When a chunk completes the stop, the loop goes back to the source once more, and only then does the check end it. The text is correct, but the statement says that the generator must not read another chunk after the stop. With a live model, the extra read can block and wastes a generation step.
- **Minimal input:** Pass a source that records what it hands out, with the chunks `"a"`, `"<>"`, `"never"` and the stop `<>`. The output is `["a"]` in both versions. The buggy code reads all three chunks, and the right code reads only `"a"` and `"<>"`.
- **Caught by:** `test_source_is_not_read_after_the_stop`.
- **Fix:**

```diff
     for chunk in chunks:
-        if text_filter.stopped:
-            return
         piece = text_filter.feed(chunk)
         if piece:
             yield piece
+        if text_filter.stopped:
+            return
```

- **Why an LLM makes this mistake:** A guard at the top of a loop body is a common and tidy pattern. It is harmless when the input is a list. The model checks the returned text and does not think about when the iterator is read.

**Bug 3:** `_drive_ids`, lines 209 and 218, always holds back as many ids as the longest stop has, minus one.

- **What is wrong:** The second rule says that a symbol may wait only while some continuation could still remove it. The window delays every id by a fixed number of steps, even when that id cannot belong to any stop. The final list of ids is correct, but each id arrives late. The text version in the same file follows the rule. The window also compares every stop with its end for each id, so the work per id grows with the size of the stop list. The automaton keeps the whole scan linear.
- **Minimal input:** Use the ids `5, 1, 8, 9` and the stop `[1, 2, 3]`, and note how many ids were read when each one comes out. The buggy code gives `[(5, 3), (1, 4), (8, 4), (9, 4)]`. The right result is `[(5, 1), (1, 3), (8, 3), (9, 4)]`. The id 5 can be shown at once, and the id 1 has to wait only until 8 arrives.
- **Caught by:** silent: no existing test catches it. The token id tests and the random test compare only the final ids. The random test checks the timing for `StopSequenceFilter` alone.
- **Fix:** Use the automaton and the matcher that the text version already uses.

```diff
-    return _drive_ids(token_ids, list(dict.fromkeys(stops)))
+    return _drive_ids(token_ids, _Matcher(_build_automaton(stops)))

-def _drive_ids(token_ids: Iterable[int], stops: List[Tuple[int, ...]]) -> Iterator[int]:
-    """Slide a window over the ids. It is just long enough to hold any stop."""
-    longest = max(map(len, stops), default=1)
-    window: List[int] = []
+def _drive_ids(token_ids: Iterable[int], matcher: _Matcher) -> Iterator[int]:
     for token in token_ids:
         _check_token_id(token)
-        window.append(token)
-        matched = max((len(stop) for stop in stops if tuple(window[-len(stop):]) == stop), default=0)
-        if matched:
-            yield from window[:-matched]
+        yield from matcher.push(token)
+        if matcher.matched is not None:
             return
-        if len(window) >= longest:
-            yield window.pop(0)
-    yield from window
+    yield from matcher.flush()
```

- **Why an LLM makes this mistake:** Holding back the longest stop length minus one is the usual shortcut for this problem, and it always gives the right final text. The model treats the variant as a small extra and writes the short version. It does not carry the timing rule over from the main problem.
- **Missing test:** Add this method to `VariantTests` in `test_solution.py`. It fails on the original candidate and passes on the reference solution.

```python
    def test_token_ids_arrive_as_early_as_possible(self):
        read = []

        def source():
            for token in [5, 1, 8, 9]:
                read.append(token)
                yield token

        stream = stream_token_ids_until_stop(source(), [[1, 2, 3]])
        shown_after = [(token, len(read)) for token in stream]
        self.assertEqual(shown_after, [(5, 1), (1, 3), (8, 3), (9, 4)])
```

**Scoring:** Give up to three points for each bug, for a total of nine.

| Points | What earns them |
|---|---|
| 1 | You name the faulty line and say which rule it breaks. |
| 1 | You prove it with a small input, the wrong result and the right result. |
| 1 | Your fix is correct and small, and you name the test that covers it or write the missing one. |

- **8 to 9:** This is a strong review. You found the silent bug by checking the variant against the timing rule.
- **5 to 7:** This is a solid review. You probably followed the failing tests and stopped when they passed.
- **0 to 4:** Practice reading the statement line by line, and check each rule against each public function before you run the tests.

Take away one point for each correct line that you report as a bug without a failing input.
