# s026 AI review card, answers

`ai_candidate.py` has three planted bugs. The existing tests catch two of them. The line numbers refer to the original file.

| Bug | Function | Line | Caught by an existing test |
|---|---|---|---|
| 1 | `_prime_exponents`, seen through three public functions | 33 | yes |
| 2 | `longest_special_subarray` | 88 | yes |
| 3 | `count_power_subarrays` | 16, 107 and 115 | no |

**Bug 1:** `_prime_exponents`, line 33, stops the trial division one step too early.

- **What is wrong:** The loop condition is `divisor * divisor < value`, so the loop ends when the rest of the value is exactly the square of a prime. Line 39 then records that square as if it were one prime with exponent 1. The value 4 becomes `{4: 1}` when it should be `{2: 2}`, and 18 becomes `{2: 1, 9: 1}` when it should be `{2: 1, 3: 2}`. This happens for 18 of the values from 1 to 200, such as 4, 9, 25, 50 and 196. The functions `countSpecialSubarrays`, `longest_special_subarray` and `count_power_subarrays` all use this helper. `count_special_subarrays_large` has its own sieve, so it is not affected.
- **Minimal input:** `countSpecialSubarrays([4])` returns `0`, and the right output is `1`.
- **Caught by:** In `BaseTask`, the tests `test_examples`, `test_divisor_counts_in_the_source_examples`, `test_ones_create_separate_subarrays`, `test_empty_and_single_values`, `test_every_pair_of_values`, `test_matches_divisor_definition`, `test_random_against_brute_force`, `test_random_values_at_the_length_limit` and `test_odd_powers_differ_from_prime_support` catch it. In `PowerVariant`, `test_example`, `test_power_two_is_the_base_task` and `test_random_against_brute_force` catch it. `LongestVariant.test_random_against_brute_force` also catches it.
- **Fix:**

```diff
-    while divisor * divisor < value:
+    while divisor * divisor <= value:
```

- **Why an LLM makes this mistake:** The strict and the closed form of this loop look almost the same, and both appear in published code. The strict form is right for most inputs, including 8, 12 and every prime. Only a leftover square of a prime shows the difference.

**Bug 2:** `longest_special_subarray`, line 88, stores the latest position of each mask when it must keep the first one.

- **What is wrong:** The longest subarray that ends at a given place starts at the earliest prefix with the same mask. The code overwrites the stored position at every step, so it measures only the distance to the most recent equal prefix. It returns the largest gap between neighboring equal prefixes.
- **Minimal input:** `longest_special_subarray([1, 1])` returns `1`, and the right output is `2`. The input `[2, 2, 2, 2]` returns `2`, and the right output is `4`.
- **Caught by:** `LongestVariant.test_examples_and_edges`, `LongestVariant.test_long_block_of_squares_between_two_primes` and `LongestVariant.test_random_against_brute_force`. The random test also fails because of Bug 1, so it stays red until both are fixed.
- **Fix:**

```diff
         if prefix in position:
             best = max(best, length - position[prefix])
-        position[prefix] = length
+        else:
+            position[prefix] = length
```

- **Why an LLM makes this mistake:** The counting function updates its dictionary at every step, and the model copies that shape into the variant. Many other scans, such as the longest substring without repeats, do need the latest position. The example in the statement, `[7, 2, 8, 3, 12]`, still fails here, but only a run or a careful trace shows it.

**Bug 3:** `count_power_subarrays` packs each remainder into 3 bits (line 16), which is too narrow when `power` is greater than 8.

- **What is wrong:** The digit of a prime is its exponent modulo `power`, so it can be as large as `power - 1`. Three bits hold only 0 to 7. A single value up to 200 has an exponent of at most 7, because $2^7 = 128$, but the digit belongs to the whole prefix and can grow past that. A digit of 8 or more spills into the bits of the next prime. The mask on line 115 then reads back a wrong digit, and the state no longer matches the product.
- **Minimal input:** `count_power_subarrays([2, 128, 2], 9)` returns `0`, and the right output is `1`, because the product is $512 = 2^9$. The digit of the prime 2 goes from 1 to 8. The next read gives `8 & 7`, which is 0, so the state ends at 9 when it should return to 0.
- **Caught by:** silent: no existing test catches it. The random test uses `power` from 1 to 5, and no other test uses a valid `power` above 3.
- **Fix:** Compute the width from `power`, and delete the two module constants.

```diff
-DIGIT_BITS = 3
-DIGIT_MASK = (1 << DIGIT_BITS) - 1
```

```diff
+    digit_bits = power.bit_length()
+    digit_mask = (1 << digit_bits) - 1
     shift_of_prime: dict[int, int] = {}
```

```diff
-            (shift_of_prime.setdefault(prime, DIGIT_BITS * len(shift_of_prime)), exponent)
+            (shift_of_prime.setdefault(prime, digit_bits * len(shift_of_prime)), exponent)
```

```diff
-            old_digit = (state >> shift) & DIGIT_MASK
+            old_digit = (state >> shift) & digit_mask
```

- **Why an LLM makes this mistake:** Fixed-width packing is a common speed trick, and 3 bits do fit the exponent of any single value. The model checks the width against the values and forgets that the remainder of a prefix depends on `power`. The statement sets no upper limit on `power`, and its example uses 3.
- **Missing test:** Add this method to `PowerVariant` in `test_solution.py`. It fails on the original candidate and passes on the reference solution. It also fails when only Bugs 1 and 2 are fixed.

```python
    def test_powers_above_eight(self):
        self.assertEqual(count_power_subarrays([2, 128, 2], 9), 1)
        rng = random.Random(9)
        for _ in range(200):
            power = rng.randint(6, 20)
            arr = [rng.choice([1, 2, 3, 6, 64, 128]) for _ in range(rng.randint(0, 12))]
            expected = sum(is_power(p, power) for _, p in products(arr))
            self.assertEqual(count_power_subarrays(arr, power), expected, (arr, power))
```

**Correct code that can look wrong:** Do not count these as bugs.

- `_parity_masks` gives bits to primes in the order of a set. That is right, because any fixed one-to-one choice of bits gives the same answer.
- `countSpecialSubarrays` adds the matches before it stores the new count. That is right, because the other order would count the empty subarray.
- `_prime_exponents` also tries divisors that are not prime. That is right, because their prime factors are already divided out.
- `state += (new_digit - old_digit) << shift` can add a negative number. That is right, because Python shifts negative integers as an exact multiplication by a power of 2.
- `count_special_subarrays_large` uses random tokens. That is acceptable, because 128 bits keep the chance of any wrong match below $10^{-27}$ for 200000 values.
- `some_prime` is overwritten by larger primes. That is right, because any prime factor of the value is enough to continue the division.

**Scoring:** Give up to 3 points for each of the 3 bugs, for a total of 9.

| Points | What the candidate did for one bug |
|---|---|
| 1 | Found the line and said what is wrong. |
| 1 | Proved it with a small input, the wrong output and the right output. |
| 1 | Fixed it with a small change that breaks nothing else. |

- **8 to 9 points:** This is a strong result. The candidate kept looking after the tests turned green.
- **5 to 7 points:** This is a pass. The usual gap is Bug 3, because the test run gives no sign of it.
- **0 to 4 points:** This is not a pass yet. Practice checking each helper at its boundary values before you run the tests.
- **Bonus:** Add 1 point for a working test that catches Bug 3.
- **Penalty:** Take away 1 point for each correct line that the candidate reports as a bug without a failing input.
