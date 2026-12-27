# c008 AI review answers

The candidate passes 14 of the 19 tests. Line numbers refer to the original `ai_candidate.py`.

**Bug 1:** `print_reversed`, lines 45 to 57, keeps the unfinished line in memory and copies it again for every block.

- **What is wrong:** `tail` holds the part of a line that was already scanned, and line 48 joins it to each new block. The output is correct, but memory grows with the longest line. The question allows memory to depend on `buffer_size` only. Each join also copies the whole tail, so one line that fills a file of $F$ bytes costs $O(F^2 / C)$ time for a buffer of $C$ bytes.
- **Minimal input:** The file is `b"x" * 2_000_000` and `buffer_size` is 4096.
- **Wrong result:** `tracemalloc` reports a peak of about 4,000,000 bytes, which is twice the file size. The peak doubles again when the file doubles.
- **Right result:** The printed bytes are the same, and the peak stays near 10,000 bytes for every file size.
- **Caught by:** `TestResources.test_memory_does_not_grow_with_the_file`, in the subtest with the shape "one huge line" and the function "reversed". No other test catches it.
- **Fix:** Keep only the offset where the line ends, and read the dropped part from the file again.

```diff
-        tail = b""
+        line_end = block_end
         while block_end > 0:
             block_start = max(0, block_end - buffer_size)
-            block = _read_at(source, block_start, block_end - block_start) + tail
+            block = _read_at(source, block_start, block_end - block_start)
             cut = len(block)
             while (newline := block.rfind(NEWLINE, 0, cut)) != -1:
                 out.write(block[newline + 1:cut])
+                _copy_range(source, out, block_end, line_end, buffer_size)
                 out.write(NEWLINE)
                 cut = newline
-            tail = block[:cut]
+                line_end = block_start + newline
             block_end = block_start
         # The first line of the file has no newline before it.
-        out.write(tail)
+        _copy_range(source, out, 0, line_end, buffer_size)
         out.write(NEWLINE)
```

The fix needs this helper, and the fix for Bug 3 uses it too.

```python
def _copy_range(
    source: BinaryIO, out: BinaryIO, start: int, end: int, buffer_size: int
) -> None:
    """Copy the file bytes [start, end) to out in bounded pieces."""
    while start < end:
        piece = _read_at(source, start, min(buffer_size, end - start))
        out.write(piece)
        start += len(piece)
```

- **Why an LLM makes this mistake:** Saving the partial line is the common published answer to this problem. It looks like constant memory because the file is read in blocks, and small examples never contain a line longer than a block.

**Bug 2:** `print_reversed_alternative`, line 75, stops too early when the first line of the file is empty.

- **What is wrong:** `end` is the offset where the current line ends. The value 0 is valid, and it means that an empty first line is still waiting to be printed. The loop condition `end > 0` treats that value as "finished".
- **Minimal input:** The file is `b"\n"`. A second example is `b"\na"`.
- **Wrong output:** The function prints `b""` for the first file and `b"a\n"` for the second.
- **Right output:** It should print `b"\n"` for the first file and `b"a\n\n"` for the second.
- **Caught by:** `TestReversed.test_question_examples`, `TestReversed.test_empty_lines_at_both_ends`, `TestReversed.test_newline_on_every_block_edge` and `TestRandom.test_against_brute_force`.
- **Fix:** `rfind` returns -1 after the first line, so -1 is the correct stop value.

```diff
-                while end > 0:
+                while end >= 0:
```

- **Why an LLM makes this mistake:** `while end > 0` is the usual shape of a backward scan over blocks, where offset 0 really does mean that nothing is left. Here the variable marks the end of a line, so the same condition has a different meaning.

**Bug 3:** `print_last_lines`, lines 100 to 104, copies to the live end of the file and ignores the size it measured at the start.

- **What is wrong:** The assumptions say that bytes appended after the start are ignored. The function takes `size` once and uses it to find the start point, but line 101 then reads until the file returns no data. If another process appends during the copy, the new bytes are printed too, and the function prints more than `n` lines. When the file had no final newline, line 104 also adds a newline after the wrong bytes.
- **Minimal input:** The file is `b"a\nb\n"`, `n` is 2 and `buffer_size` is 2. Another writer appends `b"c\n"` just after the first piece is written.
- **Wrong output:** The function prints `b"a\nb\nc\n"`, which is three lines.
- **Right output:** It should print `b"a\nb\n"`.
- **Caught by:** silent: no existing test catches it.
- **Fix:** Copy exactly the range that was measured, with the `_copy_range` helper from Bug 1.

```diff
-        source.seek(_start_of_last_lines(source, content_end, n, buffer_size))
-        while piece := source.read(buffer_size):
-            out.write(piece)
-        if content_end == size:
-            out.write(NEWLINE)
+        start = _start_of_last_lines(source, content_end, n, buffer_size)
+        _copy_range(source, out, start, content_end, buffer_size)
+        out.write(NEWLINE)
```

- **Why an LLM makes this mistake:** Reading until an empty result is the standard way to copy a file. The rule about appended bytes appears only in the assumptions, and no example shows it, so it is easy to drop.
- **Missing test:** Add this method to `TestLastLines`. It uses an output stream that appends to the input file during the first write, so the test needs no threads and always gives the same result.

```python
    def test_bytes_appended_during_the_copy_are_ignored(self):
        path = self.path

        class AppendingSink(io.BytesIO):
            grown = False

            def write(self, data):
                if not self.grown:
                    self.grown = True
                    with open(path, "ab") as target:
                        target.write(b"c\n")
                return super().write(data)

        for data in (b"a\nb\n", b"a\nb"):
            with self.subTest(data=data):
                self.store(data)
                out = AppendingSink()
                print_last_lines(path, 2, out, 2)
                self.assertEqual(out.getvalue(), b"a\nb\n")
```

**Scoring:** Give up to 3 points for each of the 3 bugs, and 1 point for the missing test, for a total of 10.

- **Find:** Give 1 point when the reviewer names the function and explains the cause.
- **Prove:** Give 1 point for a concrete input with the wrong result and the right result. Bug 1 needs a memory or time measurement, because its output is correct.
- **Fix:** Give 1 point for a small fix that keeps every other test green.
- **Missing test:** Give 1 point for a repeatable test that catches Bug 3.
- **Strong result:** A score of 8 or more is strong. Nobody can reach it without finding Bug 3, which the tests do not show.
- **Passing result:** A score of 5 to 7 is a pass. The reviewer fixed the visible failures and missed part of the contract.
- **Weak result:** A score below 5 means that the reviewer relied on the test output and did not compare the code with the question.
- **False alarms:** Take away 1 point for each claimed bug that the reviewer cannot prove.
