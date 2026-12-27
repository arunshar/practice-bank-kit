# f010 AI review answers

Read this file only after you finish the review. The line numbers refer to the original `ai_candidate.py`.

The original candidate passes 32 of the 34 existing tests. Bug 1 and Bug 2 cause one failure each, and the two failures are independent. Bug 3 causes none.

**Bug 1:** `_compile_functions`, line 115, called from `_evaluate`, line 151. The code compiles every function, even one that the main program never reaches.

- **What is wrong:** The contract says that a call cycle is an error only when the main program can reach it. The loop `for root in functions` starts a search from every definition, so it also finds harmless cycles and raises for them.
- **Second effect:** The loop also computes the exact effect of functions that never run. If `F0` holds `MUL 3` and each of `F1` to `F60` calls the previous function twice, the scale of `F60` is $3^{2^{60}}$. With no `INV` line in the main program, the answer is `0`, but `run_program` never gets there. The same fix removes this effect. Accept it as part of Bug 1, and do not count it as a separate bug.
- **Minimal input:** Call `run_program(["FUN A", "INV A", "END"])`.
- **Wrong output:** The call raises `ValueError: infinite recursion in 'A'`.
- **Right output:** `0`
- **Caught by:** `RunProgramTest.test_unreached_cycle_is_ignored`.
- **Fix:** Start the search only from the functions that the main lines call. The search already follows the calls inside their bodies.

```diff
 def _compile_functions(
-    functions: Dict[str, List[Command]], modulus: Optional[int]
+    functions: Dict[str, List[Command]],
+    roots: Sequence[str],
+    modulus: Optional[int],
 ) -> Dict[str, Affine]:
@@
-    for root in functions:
+    for root in roots:
@@
-    compiled = _compile_functions(functions, modulus)
+    roots = [command.name for command in main if command.kind == "INV"]
+    compiled = _compile_functions(functions, roots, modulus)
```

- **Why an LLM makes this mistake:** The standard template for cycle detection loops over every node of the graph, because the usual question is whether any cycle exists. The question here is narrower. Compiling everything first also looks tidy, and it gives the right answer whenever no cycle exists.

**Bug 2:** `run_program_int64`, line 177. The value $2^{63}$ is not converted to a negative number.

- **What is wrong:** A signed 64-bit integer covers $-2^{63}$ to $2^{63} - 1$. The remainder $2^{63}$ is therefore the first one that stands for a negative number. The comparison `>` leaves it positive, and the function returns a value that does not fit in 64 bits.
- **Minimal input:** Call `run_program_int64(["ADD 536870912", "MUL 536870912", "MUL 32"])`. The exact product is $2^{29} \cdot 2^{29} \cdot 2^{5} = 2^{63}$.
- **Wrong output:** `9223372036854775808`
- **Right output:** `-9223372036854775808`
- **Caught by:** `Int64Test.test_edges`. The test `Int64Test.test_random` passes, because its random programs never land on this one value.
- **Fix:** Include the boundary.

```diff
-    if word > 2**63:
+    if word >= 2**63:
```

- **Why an LLM makes this mistake:** The largest valid value is $2^{63} - 1$, so both `> 2**63 - 1` and `>= 2**63` are correct. The model mixes the two forms. The comment about the upper half is true, and it does not say on which side the boundary falls.

**Bug 3:** `_parse_line`, line 52, with the pattern `_LINE` on lines 16 to 20. The parser accepts a line that ends with a line break.

- **What is wrong:** In Python, `$` matches at the end of the text and also just before a final `\n`. The call `_LINE.match(line)` therefore accepts `"ADD 1\n"`, `"FUN F\n"` and `"END\n"`. The contract says that `Y` is an optional minus sign followed by ASCII digits, and that a name has no whitespace. All of these lines are invalid. The session uses the same parser, so it has the same fault.
- **Minimal input:** Call `run_program(["ADD 1\n"])`.
- **Wrong output:** `1`
- **Right output:** The call raises `ValueError`.
- **Caught by:** silent: no existing test catches it. The tests cover a trailing space, a double space and a tab inside a name, but they never use a line break.
- **Fix:** Require the pattern to cover the whole line. Replacing `$` with `\Z` in the pattern works too.

```diff
-    match = _LINE.match(line) if isinstance(line, str) else None
+    match = _LINE.fullmatch(line) if isinstance(line, str) else None
```

- **Why an LLM makes this mistake:** Many examples pair `match` with a final `$` and describe the result as a full match. The exception for a final line break is easy to forget. Lines that come from `splitlines()` never show it, but lines that come from iterating over a file do.

If your caller reads lines from a file, you may prefer to strip the line break. That is a change to the contract, so agree on it first and do it in the caller.

**Missing test:** This method goes in `RunProgramTest`. It fails on the original candidate and on a candidate with only Bug 1 and Bug 2 fixed. It passes on `solution.py` and on the fully fixed candidate.

```python
    def test_line_break_is_not_part_of_a_command(self):
        for program in (
            ["ADD 1\n"],
            ["MUL 2\n"],
            ["FUN F\n", "END"],
            ["FUN F", "END\n"],
            ["FUN F", "END", "INV F\n"],
        ):
            with self.subTest(program=program):
                with self.assertRaises(ValueError):
                    run_program(program)
                session = SnowCalSession()
                with self.assertRaises(ValueError):
                    for line in program:
                        session.execute(line)
```

**Scoring:** The card has 3 bugs. Give each bug up to 3 points, for a total of 9.

- Give 1 point for naming the faulty line and the rule that it breaks.
- Give 1 point for a small input with both the wrong output and the right output.
- Give 1 point for a correct fix that breaks no other test.

| Score | Meaning |
|---|---|
| 8 to 9 | This is a strong result. You found the silent bug and proved it. |
| 5 to 7 | This is a passing result. You handled most of the bugs, and you should practice looking past the tests. |
| 0 to 4 | Repeat the card on another day. Read the assumptions first and check each one against the code. |

Take away 1 point for each claimed bug that is not a real one. A correct remark about style costs nothing. Finding only the two bugs that the tests already show gives at most 6 points, because the round rewards reading as well as running.
