# w012 AI review answers

Read this file only after you finish the review. The candidate has 3 planted bugs. The existing tests catch two of them, and one is silent. Line numbers refer to the original `ai_candidate.py`.

**Bug 1:** `format_hexdump_table`, line 84, rounds the number of groups down.

**What is wrong:** The width of a full row needs one space between neighboring groups, so it depends on the number of groups in the row. The code uses `bytes_per_row // group_size`, which does not count a shorter last group. The width is one character too small whenever the group size does not divide the row length. The preview of a short last row then starts one column too early.

**Minimal input:** `format_hexdump_table(b"abcd", bytes_per_row=3, group_size=2, align=True)`

```text
Wrong output:
00000000  6162 63  abc
00000003  64      d

Right output:
00000000  6162 63  abc
00000003  64       d
```

**Caught by:** `TableTest.test_group_that_does_not_divide_the_row`, `TableTest.test_group_larger_than_the_row` and `TableTest.test_random_against_brute_force`.

**Fix:** Round the number of groups up.

```diff
-    full_width = 2 * bytes_per_row + bytes_per_row // group_size - 1
+    group_count = (bytes_per_row + group_size - 1) // group_size
+    full_width = 2 * bytes_per_row + group_count - 1
```

**Why an LLM makes this mistake:** The formula is right for the common settings, such as 16 bytes in groups of 1, 2, 4 or 8. A model tends to write the formula for the common layout and does not check the case where the division has a remainder. The statement says that the group size does not have to divide the row length.

**Bug 2:** `iter_hexdump`, line 111, keeps a reference to the caller's chunk.

**What is wrong:** When `pending` is empty, the code stores the chunk object itself and makes no copy. A reader may fill the same buffer again for the next chunk, as `readinto` loops do. The leftover bytes in `pending` then change before they are printed.

**Minimal input:** The source below yields one buffer twice, with the byte 41 and then with the byte 42.

```python
def source():
    buffer = bytearray(1)
    for value in (0x41, 0x42):
        buffer[0] = value
        yield buffer

list(iter_hexdump(source()))
```

```text
Wrong output:
00000000  42 42  BB

Right output:
00000000  41 42  AB
```

**Caught by:** `StreamTest.test_reused_buffer`. The other stream tests pass new or immutable chunks, so they do not see the bug.

**Fix:** Always copy the bytes of the chunk.

```diff
-        pending = [*pending, *chunk] if pending else chunk
+        pending = [*pending, *chunk]
```

**Why an LLM makes this mistake:** The conditional looks like a harmless way to avoid a copy. Most sample code passes `bytes` objects, which cannot change, so the shared reference has no effect there. The bug needs a mutable chunk and a caller that reuses it, and the function body shows neither.

**Bug 3:** `parse_hexdump`, in the row loop at lines 131 to 142, accepts a short row before the end. The missing check belongs just before line 140.

**What is wrong:** Only the last row of a dump may have fewer than 16 bytes. The code checks each row alone, and it computes the expected offset from the row number. A short row in the middle therefore passes when the next offset is a multiple of 16. The function returns bytes for a dump that `format_hexdump` can never produce, and the bytes after the gap land at the wrong positions.

**Minimal input:** `parse_hexdump(["00000000  61  a", "00000010  62  b"])`

```text
Wrong output:
b'ab'

Right output:
ValueError
```

**Caught by:** silent: no existing test catches it. `test_rejects_rows_that_are_not_a_dump` has a short row that is not last, but its second offset is `00000001`. The offset check rejects that dump, so the test passes for a different reason.

**Fix:** Reject a short row unless it is the last one.

```diff
+        if len(row) < BYTES_PER_ROW and index < len(lines) - 1:
+            raise ValueError(f"short row before the end: {line!r}")
         if _format_row(index * BYTES_PER_ROW, row) != line:
             raise ValueError(f"inconsistent row: {line!r}")
```

A second correct fix compares the whole dump once, as `solution.py` does: `if format_hexdump(values) != list(lines)`.

**Test that catches it:** Add this method to `ParseTest`.

```python
    def test_rejects_short_row_before_an_aligned_offset(self):
        for size in (1, 15):
            lines = [brute_rows(b"a" * size)[0], "00000010  62  b"]
            with self.subTest(size=size), self.assertRaises(ValueError):
                parse_hexdump(lines)
```

**Why an LLM makes this mistake:** Checking each row by formatting it again looks complete, and the docstring says so with confidence. The rule about short rows relates one row to the rows after it, so a check of single rows cannot see it. Models often drop a rule of this kind in a follow-up function.

**Scoring:** Give up to 3 points per bug, for a total of 9.

- Give 1 point for finding the bug and naming the line or the missing check.
- Give 1 point for a concrete failing input with both the wrong and the right output.
- Give 1 point for a correct small fix that keeps every other test green.

A score of 8 or 9 is strong. A score of 6 or 7 is a pass if the candidate explains each cause clearly. A score of 5 or less means that the card is worth repeating. For Bug 3, the fix point also requires a new test. Take away 1 point for each reported bug that is not real and that the candidate does not withdraw after checking it.
