# j009 AI review answers

Finish your own review before you read this file. Line numbers refer to the original `ai_candidate.py`.

The candidate passes 28 of the 30 existing tests. Bugs 1 and 2 each make one test fail, and Bug 3 is silent.

**Bug 1:** `_fixed_cents`, lines 91 and 92. The scaled included amounts are rounded down to whole tokens.

- **What is wrong:** The statement scales the included tokens by the ratio, and the assumptions say that a fractional amount stays exact. The code uses `//` too early. The included amount becomes slightly too small, so the overage can reach a full block that the user does not owe.
- **Minimal input:** `calculate_monthly_billing(["u,0,0,payg", "u,0,0,payg", "u,13433,0,fixed"])`
- **Wrong output:** `["u: $5.03"]`
- **Right output:** `["u: $5.00"]`. The ratio is 1/3, so 13,333 and 1/3 input tokens are included. The overage is 99 and 2/3 tokens, which is not a whole block.
- **Caught by:** `TestProration.test_fractional_allowance`, in the case `used=13433`.
- **Fix:** Multiply the usage by the denominator first, and divide only after the subtraction.

```diff
-    included_input = FIXED_INCLUDED_INPUT * numerator // denominator
-    included_output = FIXED_INCLUDED_OUTPUT * numerator // denominator
-    extra_input = max(0, usage.input_tokens - included_input)
-    extra_output = max(0, usage.output_tokens - included_output)
+    scaled_input = usage.input_tokens * denominator - FIXED_INCLUDED_INPUT * numerator
+    scaled_output = usage.output_tokens * denominator - FIXED_INCLUDED_OUTPUT * numerator
+    extra_input = max(0, scaled_input) // denominator
+    extra_output = max(0, scaled_output) // denominator
```

- **Why an LLM makes this mistake:** The model knows that floats are risky for money, so it uses integer division everywhere. Tokens also look like whole things, so a whole included amount seems natural. The code then looks careful, although it rounds in the middle of the calculation.

**Bug 2:** `_format_bills`, line 100. The code sorts the finished lines and not the user ids.

- **What is wrong:** Each line has a colon after the id, so the colon takes part in the comparison. When one id is a prefix of another, the next character of the longer id is compared with the colon. Characters such as `!`, `-`, `.` and the digits sort before the colon, so the longer id wrongly comes first.
- **Minimal input:** `calculate_monthly_billing(["a!,0,0,payg", "a,0,0,payg"])`
- **Wrong output:** `["a!: $0.00", "a: $0.00"]`
- **Right output:** `["a: $0.00", "a!: $0.00"]`
- **Caught by:** `TestInputHandling.test_prefix_ids_are_sorted_by_id`.
- **Fix:** Sort the dictionary items before you format them. The ids are unique, so the amounts never affect the order.

```diff
-    return sorted(
+    return [
         f"{user_id}: ${cents // 100}.{cents % 100:02d}"
-        for user_id, cents in bills.items()
-    )
+        for user_id, cents in sorted(bills.items())
+    ]
```

- **Why an LLM makes this mistake:** The prompt asks for strings that are sorted alphabetically, and `sorted(...)` around the strings reads like a direct translation. The usual sample ids, such as `userA` and `userB`, have the same length, so the examples never show the difference.

**Bug 3:** `calculate_payg_billing`, line 110. The check for fixed sessions looks at tokens and not at the session count.

- **What is wrong:** Every session in Level 1 must be `payg`, and a `fixed` session must raise `ValueError`. A fixed session with zero tokens passes this check, so the function returns a bill without the monthly fee.
- **Minimal input:** `calculate_payg_billing(["u,100,0,payg", "u,0,0,fixed"])`
- **Wrong output:** `["u: $0.03"]`
- **Right output:** The function raises `ValueError`.
- **Caught by:** silent: no existing test catches it. `test_level_one_rejects_fixed` uses a fixed session with one input token and one output token, so it still passes.
- **Fix:** Test the session count.

```diff
-        if user.fixed.input_tokens or user.fixed.output_tokens:
+        if user.fixed.sessions:
```

- **Why an LLM makes this mistake:** The model treats "has usage" and "has a session" as the same thing. The main function handles the empty session correctly, so the rule seems to be covered. The smaller variant gets less attention, and it loses the rule without any visible sign.
- **Missing test:** Add this method to `TestInputHandling`.

```python
def test_level_one_rejects_a_fixed_session_without_tokens(self):
    with self.assertRaises(ValueError):
        calculate_payg_billing(["u,100,0,payg", "u,0,0,fixed"])
```

**Scoring:** Give yourself up to 4 points for each of the 3 bugs, for a total of 12.

- Finding the bug and naming the right line is worth 1 point.
- A failing input with the correct expected output is worth 1 point.
- A small fix that breaks no other test is worth 1 point.
- A clear reason, together with the test that catches the bug or should have caught it, is worth 1 point.

| Points | Meaning |
|---|---|
| 11 to 12 | This is a strong pass. You found the silent bug and proved it. |
| 8 to 10 | This is a pass. You probably found both bugs that the tests show. |
| 5 to 7 | This is borderline. Practice writing the failing input before the fix. |
| 0 to 4 | Repeat the card in a week, and compare each rule in `question.md` with the code. |

Subtract 1 point for each reported problem that is not a real bug, because false alarms cost time in this round. A comment about style is fine when you label it as style.
