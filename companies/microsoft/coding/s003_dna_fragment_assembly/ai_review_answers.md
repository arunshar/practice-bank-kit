# s003 AI review card, answers

`ai_candidate.py` has three planted bugs. The existing tests catch two of them. The line numbers refer to the original file.

| Bug | Function | Line | Caught by an existing test |
|---|---|---|---|
| 1 | `assemble_directed_chains` | 111 | yes |
| 2 | `_euler_walk`, seen through `assemble_undirected` | 236 | yes |
| 3 | `analyze_fragments` | 136 | no |

**Bug 1:** `assemble_directed_chains`, lines 111 and 115, returns the chains in the order of their first links.

- **What is wrong:** The assumption about chains in `question.md` orders them by their earliest fragment in the input. The loop finds chains by their head, which is the fragment that nothing leads into. The head can sit late in the input while another fragment of the same chain sits first. The text of each chain is correct, and only the order of the list is wrong. `shotgun_sequence` is not affected, because it accepts one chain at most.
- **Minimal input:** `assemble_directed_chains([("B", "C", "2"), ("X", "Y", "9"), ("A", "B", "1")])` returns `["9", "12"]`, and the right output is `["12", "9"]`. The chain `"12"` owns the fragment at position 0, but its head is at position 2.
- **Caught by:** `test_order_follows_the_earliest_fragment` and `test_random_directed_chains`.
- **Fix:** Track the smallest input position in each chain, and sort by it.

```diff
-    chains: list[str] = []
+    position = {fragment: index for index, fragment in enumerate(fragments)}
+    chains: list[tuple[int, str]] = []
     visited = 0
     for head in fragments:
         if head.start_id in end_ids:
             continue
         pieces: list[str] = []
+        earliest = position[head]
         current: Sequence | None = head
         while current is not None:
             pieces.append(current.payload)
+            earliest = min(earliest, position[current])
             current = by_start.get(current.end_id)
         visited += len(pieces)
-        chains.append("".join(pieces))
+        chains.append((earliest, "".join(pieces)))

     if visited != len(fragments):
         raise ValueError("some fragments form a closed ring")
-    return chains
+    return [text for _, text in sorted(chains)]
```

- **Why an LLM makes this mistake:** The loop runs over the fragments in input order, so the result looks as if it is already in input order. The model does not separate "the order of the heads" from "the order of the earliest fragments". The two agree on most small examples.

**Bug 2:** `_euler_walk`, line 236, never checks that the walk used every fragment.

- **What is wrong:** The code relies on the count of odd tags in `_choose_start`. That count proves that a walk exists only when all the fragments are connected. `assemble_undirected` passes the whole input as one group, so the input can have separate parts. The walk then covers the part that holds the start tag, and the code drops the rest without an error. `question.md` asks for a `ValueError` when no walk uses every fragment. `assemble_chains` is not affected, because its groups are always connected.
- **Minimal input:** `assemble_undirected([("A", "A", "x"), ("B", "B", "y")])` returns `"x"`, and the right result is a `ValueError`. The input `[("A", "B", "x"), ("C", "D", "y")]` hides the bug, because it has four odd tags and the count rejects it.
- **Caught by:** `test_no_walk` (the subtests with two rings and with a line and a ring) and `Part2Tests.test_random_against_brute_force`.
- **Fix:** The list `pieces` holds one empty string for the start tag and one entry for each fragment that was used.

```diff
             stack.pop()
             pieces.append(piece)
+    if len(pieces) != len(group) + 1:
+        raise ValueError("the fragments are not all connected")
     return "".join(reversed(pieces))
```

- **Why an LLM makes this mistake:** The rule "zero or two odd vertices" is the famous half of Euler's theorem. The model repeats it and forgets the other half, which says that the graph must be connected. The docstring of `_choose_start` states only the famous half, and it sounds complete.

**Bug 3:** `analyze_fragments`, line 136, does not pass `read_backward` to the walk.

- **What is wrong:** The function accepts `read_backward`, but it calls `_euler_walk(fragments, group)` without it. The helper has a default value, so Python raises no error and the walk always uses `reverse_payload`. A caller who passes another rule, such as `reverse_complement`, gets the wrong text for every clean chain that has a fragment read backward. The `clean` flag and the `ambiguous` list are still correct.
- **Minimal input:** `analyze_fragments([("A", "B", "AC"), ("C", "B", "GT")], reverse_complement).chains` returns `["ACTG"]`, and the right output is `["ACAC"]`. The call `assemble_chains` with the same arguments does return `["ACAC"]`.
- **Caught by:** silent: no existing test catches it. `test_read_backward_is_passed_on` checks only `assemble_chains`, and every test of `analyze_fragments` uses the default rule.
- **Fix:**

```diff
         if loose_ends == 2 and max(degree.values()) <= 2:
-            chains.append(_euler_walk(fragments, group))
+            chains.append(_euler_walk(fragments, group, read_backward))
         else:
```

  A second good change is to remove the default value from `_euler_walk`. Python then raises a `TypeError` when a caller forgets the argument.

- **Why an LLM makes this mistake:** The model copies the public default into the private helper to be consistent. It then writes the variant last and puts its attention on the new rule for clean groups. The default value hides the missing argument, and the output looks right for the default rule.
- **Missing test:** Add this method to `ReportTests` in `test_solution.py`. It fails on the original candidate and passes on the reference solution.

```python
    def test_read_backward_is_used_in_the_report(self):
        records = [("A", "B", "AC"), ("C", "B", "GT")]
        report = analyze_fragments(records, reverse_complement)
        self.assertEqual(tuple(report), (True, ["ACAC"], []))
        report = analyze_fragments(records, lambda text: text)
        self.assertEqual(tuple(report), (True, ["ACGT"], []))
```

**Correct code that can look wrong:** Do not count these as bugs.

- `_euler_walk` adds the links in reversed input order. That is right, because `options.pop()` takes the last link, so the earliest fragment is tried first.
- `_euler_walk` adds only one link for a fragment with two equal tags. That is right, because such a fragment is always read as written.
- `max(odd, key=...)` has no explicit rule for a tie. That is right, because `max` keeps the first of equal items and `Counter` keeps the order in which the tags appeared.
- `_connected_groups` does not sort its groups. That is right, because the last loop reads the fragments in input order, so each group and the list of groups are already in order.
- `by_start` can lose a fragment when a `start_id` repeats. That is right, because the next check compares the sizes and raises an error.

**Scoring:** Give up to 3 points for each of the 3 bugs, for a total of 9.

| Points | What the candidate did for one bug |
|---|---|
| 1 | Found the line and said what is wrong. |
| 1 | Proved it with a small input, the wrong output and the right output. |
| 1 | Fixed it with a small change that breaks nothing else. |

- **8 to 9 points:** This is a strong result. The candidate found the silent bug by following each argument to the place where it is used.
- **5 to 7 points:** This is a pass. The usual gap is Bug 3, because the test run gives no sign of it.
- **0 to 4 points:** This is not a pass yet. Practice reading each function against its assumption before you run the tests.
- **Bonus:** Add 1 point for a working test that catches Bug 3.
- **Penalty:** Take away 1 point for each correct line that the candidate reports as a bug without a failing input.
