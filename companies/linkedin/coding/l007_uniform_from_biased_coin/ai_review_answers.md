# l007 AI review card: answer key

The candidate has three planted bugs. The existing tests catch the first two, and the third is silent. Line numbers refer to the original `ai_candidate.py`.

`test_source_worked_table` is skipped for the candidate, because it checks labels that only the reference must follow. The summary line counts a skipped test as a pass.

**Bug 1:** `_fair_bit`, lines 31 to 36. The pairs of flips overlap.

- **What is wrong:** After two equal flips, the code keeps the second flip as the first flip of the next pair. The loop then stops at the first change, and every flip before the change equals the very first flip. So the function always returns the first flip, which is 0 with probability p. No bias is removed. The error is invisible at p = 1/2, because the first flip is already fair there.
- **Minimal input:** Call `get_random_06_uniform` with a coin of p = 3/10. The three bits are now three biased flips. The value 0 needs three 0 flips, with probability 0.3^3 = 0.027. The value 7 is rejected with probability 0.7^3 = 0.343, so the accepted share is 0.657.
- **Wrong output:** The value 0 comes out with probability 0.027 / 0.657 = 3/73, which is about 0.041.
- **Right output:** The value 0 comes out with probability 1/7, which is about 0.143.
- **Caught by:** `TestBelow.test_exact_for_small_n`, `TestBelow.test_random_n_and_p` and `TestUniform06.test_frequencies_against_brute_force`. The exact tests for 0 to 6 do not catch it. They stop at 16 flips, and the share of unfinished runs is still too large to separate the wrong probabilities from 1/7.

```diff
-    first = _flip(coin)
     while True:
-        second = _flip(coin)
+        first, second = _flip(coin), _flip(coin)
         if first != second:
             return first
-        first = second
```

- **Why an LLM makes this mistake:** Carrying the last item forward is a common and correct pattern when code compares neighbors in a list. It also looks like a saving of one flip per retry. The proof needs two fresh flips in every pair, and the code gives no sign that this condition is gone.

**Bug 2:** `_uniform_below`, line 41. The bit width is off by one when n is a power of 2.

- **What is wrong:** `n.bit_length()` is the width of n, but the largest value needed is n - 1. When n is a power of 2, the code draws one extra bit and rejects half of all batches. The output is still uniform, so this bug breaks the cost and the promise about n = 1. Both `get_random_below` and `get_random_01_biased` use this helper.
- **Minimal input:** Call `get_random_below(1, coin)` with a coin that raises an error when it is called.
- **Wrong output:** The code calls the coin, so the error is raised.
- **Right output:** The function returns 0 and does not call the coin.
- **Second input:** Call `get_random_01_biased(Fraction(1, 2), coin)` with a coin that has one flip, 0. The right answer is 0 after that flip, but the code asks for a second flip.
- **Cost:** For n = 8 and p = 1/2, the mean is 32 coin calls when this is the only bug. The right mean is 12.
- **Caught by:** `TestBelow.test_one_needs_no_flips`, `TestBelow.test_mean_calls`, `TestReverse.test_exact_for_every_small_fraction`, `TestReverse.test_float_is_taken_exactly`, `TestReverse.test_tiny_float_is_not_rounded_to_zero`, `TestReverse.test_mean_calls`, `TestAdversarial.test_power_of_two_denominator_always_finishes` and `TestAdversarial.test_probability_next_to_one`.

```diff
-    width = n.bit_length()
+    width = (n - 1).bit_length()
```

- **Why an LLM makes this mistake:** "The number of bits of n" is the phrase that comes to mind, and it gives the right width for the headline case n = 7. The two formulas differ only at powers of 2, and the results stay uniform there, so a quick histogram looks fine.

**Bug 3:** `get_random_01_biased_few_calls`, line 103, with the constant on line 18. The digit loop stops after 64 digits.

- **What is wrong:** The code compares at most 64 binary digits of p and then returns 1. The contract says that the probability is exact and that nothing is rounded. The cap rounds p down to a multiple of 2^-64. Any p below 2^-64 is treated as 0, and this includes ordinary floats such as 1e-30.
- **Minimal input:** Call the function with p = Fraction(1, 2**70) and a coin that returns seventy 0 flips.
- **Wrong output:** The code returns 1 after 64 flips. It can never return 0 for this p.
- **Right output:** The function returns 0 after 70 flips, because the flips are below p at digit 70.
- **Caught by:** silent: no existing test catches it. The smallest value that the tests check with scripted flips is 2^-60, which fits inside the cap. The test with p = 1/10^20 measures only the mean number of calls, and the cap does not raise that number.

```diff
-MAX_DIGITS = 64
...
-    for _ in range(MAX_DIGITS):
-        if remainder == 0:
-            break
+    while remainder:
         digit, remainder = divmod(remainder * 2, denominator)
```

- **Why an LLM makes this mistake:** A `while` loop over an endless expansion such as 1/3 looks unsafe, so a model adds a round number as a guard. The number 64 also seems large enough for a float. The guard is not needed, because each flip ends the loop with probability 1/2.

This test method catches the bug. Add it to `TestReverse`:

```python
    def test_digits_past_64_still_count(self):
        p = Fraction(1, 2**70)
        zeros = scripted([0] * 70)
        self.assertEqual(get_random_01_biased_few_calls(p, zeros), 0)
        last_is_one = scripted([0] * 69 + [1])
        self.assertEqual(get_random_01_biased_few_calls(p, last_is_one), 1)
```

**Other tests worth adding:** A good answer also names these two gaps.

- `test_exact_for_many_p` should list runs of up to 18 flips. At p = 3/10 the probability of 3 then passes 1/7, so the main function's own exact test finds Bug 1.
- A test that counts the coin calls of `get_random_01_biased` for a large power-of-2 denominator protects the cost of the shared helper.

**Scoring:** Give up to 3 points per bug, for a total of 9. Give 1 point for finding it, 1 point for a failing input with the wrong and right outputs, and 1 point for a correct small fix.

- **8 to 9 points:** This is a strong result. All three bugs are found, and the silent one has a test.
- **5 to 7 points:** This is a pass. Both bugs that the tests catch are found, proved and fixed.
- **3 to 4 points:** This is borderline. The failing tests were made green, but the reasons were not explained.
- **0 to 2 points:** Repeat the card after you review `solution.md`.

Take away 1 point for each false alarm that the candidate defends after a counterexample. For example, the square root in `random_point_in_disk` is correct, and so are the early returns for p = 0 and p = 1.
