# f015 AI review answers

This is the answer key for `ai_candidate.py`. Finish the review before you read it. The line numbers refer to the original file.

The unchanged candidate passes 32 of the 34 tests. Bugs 1 and 2 cause one failing test each, and Bug 3 is silent.

## The bugs

**Bug 1:** `encode_scheme_3`, line 118, accepts a string that is one character too long for the header.

- **What is wrong:** A header of `width` digits can hold lengths up to `10**width - 1`. The check uses `>`, so a length of exactly `10**width` passes. `zfill` does not shorten a number, so the header gets `width + 1` digits and the decoder reads the wrong length.
- **Minimal input:** `encode_scheme_3(["0" * 10], width=1)`
- **Wrong output:** `"100000000000"`. With `width=1`, `decode_scheme_3` turns this text into `["0"]` followed by ten empty strings, and it raises no error.
- **Right output:** The encoder raises `ValueError`.
- **Caught by:** `TestScheme3.test_longest_string_that_fits`
- **Fix:**

```diff
-        if len(text) > limit:
+        if len(text) >= limit:
```

- **Why an LLM makes this mistake:** The name `limit` suggests the largest allowed value, and "too long" is usually written with `>`. Here `limit` is the first value that does not fit.

**Bug 2:** `iter_decode`, lines 196 to 198 and 208, holds back an empty string until more input arrives.

- **What is wrong:** An empty string is complete as soon as its `#` has been read. After the mark, the code only stores `remaining = 0`. It yields the empty string when the next character arrives or when the input ends. The final list is right, so a round trip does not show the problem. On an open connection the reader can wait forever.
- **Minimal input:** Call `next(iter_decode(source()))`, where `source` yields `"0#"` and raises `AssertionError` if another chunk is requested.
- **Wrong output:** The decoder asks for another chunk, so the `AssertionError` is raised.
- **Right output:** `""`, with no request for another chunk.
- **Caught by:** `TestStream.test_last_empty_string_needs_no_more_input`
- **Fix:**

```diff
                     remaining, length = length, None
+                    if remaining == 0:
+                        yield ""
+                        remaining = None
```

After this change, the checks for `remaining == 0` at the top of the inner loop and after the outer loop are never true. You can delete them.

- **Why an LLM makes this mistake:** The model writes the completion check next to the code that takes content, and a zero length never reaches that code. It then patches the empty case so that the final list is right, and it does not ask when each string comes out.

**Bug 3:** `iter_decode`, lines 206 and 212, applies `max_length` only after the whole length has arrived.

- **What is wrong:** The limit is compared when the `#` arrives. Until then, `length` grows with every digit and nothing stops it. A sender that never sends a `#` keeps the decoder reading forever, and the number in memory keeps growing. Each step also multiplies a longer number, so the work is quadratic in the number of digits. The limit exists to stop such input, and the variant asks for bounded memory.
- **Minimal input:** `iter_decode(source(), max_length=20)`, where `source` yields the chunk `"9"` 1,000 times.
- **Wrong output:** The decoder reads all 1,000 chunks and then raises `ValueError` because the input is truncated. With an endless source it never stops.
- **Right output:** The decoder raises `ValueError` after 2 chunks, because 99 is already more than 20 and more digits can only make the number larger.
- **Caught by:** silent: no existing test catches it. `TestStream.test_limit_stops_reading_early` uses a real encoding with a header of only four digits, so its mark arrives soon. `TestAgainstBruteForce.test_huge_numbers_are_refused` checks only that an error is raised, and the candidate does raise one at the end.
- **Fix:**

```diff
                     length = (length or 0) * 10 + int(character)
+                    if length > max_length:
+                        raise ValueError("string exceeds max_length")
```

The older check at the mark can then never fire, because every length was already checked after its last digit. You can delete it.

- **Why an LLM makes this mistake:** The model treats the length as one value that is read first and validated afterwards. That is safe for text that is already in memory, but in a stream the header itself can be endless.

This test method catches Bug 3. Add it to `TestStream`:

```python
    def test_limit_applies_while_the_length_is_still_arriving(self):
        taken = []

        def source():
            for _ in range(1000):
                taken.append("9")
                yield "9"

        self.assertRaises(ValueError, list, iter_decode(source(), max_length=20))
        self.assertEqual(len(taken), 2)
```

**Missing tests:** The suite has no stream whose length prefix never ends. A good reviewer also says that a test on the final list cannot show when a string was yielded or how much input was read.

**Scoring:**

Give up to 3 points for each of the 3 bugs, for a total of 9.

- **Find:** 1 point for naming the right function and the reason.
- **Prove:** 1 point for a concrete failing input with the expected output.
- **Fix:** 1 point for a small fix that keeps all other tests green.

| Points | Reading |
|---|---|
| 8 to 9 | This is a strong review. The silent bug was found and proved. |
| 5 to 7 | This is a solid review. The usual gap is the silent bug or a missing proof. |
| 0 to 4 | Practice again. Start from the failing tests, and then compare each function with the assumptions in `question.md`. |

Take away 1 point for each reported problem that is not real.
