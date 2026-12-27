# j012 AI review card: answer key

Read this only after your own attempt. The card has 3 planted bugs. Existing tests catch two of them, and one is silent.

**Bug 1:** `_base_fee`, line 87. The code builds `Fraction(rate)` from a float.

- **What is wrong:** `Fraction(0.019)` copies the exact binary value of the float, and that value is a little below 19/1000. `Fraction` arithmetic then keeps this small error. When the true fee is a whole number of cents, `int()` rounds it down to one cent less. The rates 0.019, 0.027, 0.03 and 0.036 are all stored slightly low, so this affects the real rate tables.
- **Minimal input:** `calculate_regional_fees` gets one completed `ie` card payment of 1000 cents. The exact fee is 19 + 20 = 39.

```text
id,reference,amount,currency,date,merchant_id,buyer_country,transaction_type,payment_provider,status
a,ref,1000,eur,2026-01-05,m_1,ie,payment,card,payment_completed

wrong: a,payment,card,38
right: a,payment,card,39
```

- **Caught by:** `SourceExamples.test_part_2`, `Rules.test_exact_arithmetic_at_a_whole_cent`, `StatusVariant.test_rate_per_status` and `Randomized.test_against_brute_force`. It also affects `Rules.test_fallback_to_default`, which still fails after Bug 2 alone is fixed, because 1000 cents at 3% plus 3 gives 32 where the test expects 33.
- **Fix:**

```diff
-    return amount * Fraction(rate) + Fraction(fixed)
+    return amount * Fraction(str(rate)) + Fraction(str(fixed))
```

- **Why an LLM makes this mistake:** The model knows that money code should avoid floats, so it uses `Fraction`. It does not notice that the error is already inside the float that it passes in. The word `Fraction` makes the line look safe to a reader too.

**Bug 2:** `_country_rule`, lines 147 and 148. The fallback to `"default"` works only for a missing country.

- **What is wrong:** The code picks one provider table, either the country's own or the default one. If the country is listed but lacks this provider, the code never looks in `"default"`. The statement says that a provider that is absent inside a listed country also uses the `"default"` entry.
- **Minimal input:** One completed `ie` klarna payment of 1000 cents, with this fee table. The right fee is 1000 at 2.9% plus 3, which is 32.

```text
country_fees = {"ie": {"card": (0.01, 1)}, "default": {"klarna": (0.029, 3)}}

wrong: ValueError: no fee rule for country 'ie' and provider 'klarna'
right: a,payment,klarna,32
```

- **Caught by:** `Rules.test_fallback_to_default`. No other test fails because of this bug, since every country in `COUNTRY_FEES` lists all three providers.
- **Fix:**

```diff
-    providers = country_fees.get(country) or country_fees.get("default", {})
-    rule = providers.get(provider)
+    rule = country_fees.get(country, {}).get(provider)
+    if rule is None:
+        rule = country_fees.get("default", {}).get(provider)
```

- **Why an LLM makes this mistake:** `table.get(key) or table["default"]` is a very common pattern, and it handles the first fallback sentence. The second sentence needs a fallback one level deeper, and the sample tables never use it.

**Bug 3:** `_count_key`, lines 157 to 160. The function returns early for `per_country`, so `reset_monthly` is ignored when both flags are on.

- **What is wrong:** Each flag works alone. With both flags on, the key is only `(merchant, country)`, so the count never resets at a new month. The date is not checked either, so a badly shaped date passes without an error. Each flag states its own rule, and nothing in the statement says that one switches the other off.
- **Minimal input for the fee:** One merchant has 10 completed `fr` bank transfers of 100000 cents on 2026-01-31, and an 11th on 2026-02-01. Call `calculate_discounted_fees` with `per_country=True, reset_monthly=True`. The February payment is the first of its month, so it has no discount.

```text
wrong: the last fee is 720
right: the last fee is 800
```

- **Shorter proof:** One completed `us` card payment of 1000 cents has the date `05/01/2026`. With both flags on, the candidate returns a fee of 59. The right result is a `ValueError`, as with `reset_monthly=True` alone.
- **Caught by:** silent: no existing test catches it. The tests use each flag alone and never together.
- **Fix:**

```diff
-    merchant = row["merchant_id"]
-    if per_country:
-        return merchant, row["buyer_country"]
-    if reset_monthly:
-        return merchant, *_parse_month(row["date"])
-    return (merchant,)
+    key: tuple = (row["merchant_id"],)
+    if per_country:
+        key += (row["buyer_country"],)
+    if reset_monthly:
+        key += _parse_month(row["date"])
+    return key
```

- **Test that catches it:** Add this method to `ClarifyingQuestions` in `test_solution.py`.

```python
    def test_per_country_and_monthly_reset_together(self):
        rows = [line(str(i), 100000, "bank_transfer", "fr", date="2026-01-31") for i in range(10)]
        data = table(*rows, line("jan", 100000, "bank_transfer", "fr", date="2026-01-31"),
                     line("us", 100000, "bank_transfer", "us", date="2026-01-31"),
                     line("feb", 100000, "bank_transfer", "fr", date="2026-02-01"))
        got = calculate_discounted_fees(data, COUNTRY_FEES, per_country=True, reset_monthly=True)
        self.assertEqual(fees_of(got)[-3:], [720, 800, 800])
```

- **Why an LLM makes this mistake:** The follow-up questions arrive one at a time, so the model writes one branch with an early return for each. Every branch passes its own test, and the model does not consider the flags together.

**Scoring:**

- **Finding, 3 points:** Give 1 point for each bug that you name with its function and its cause. A failing test name alone earns nothing.
- **Proof, 3 points:** Give 1 point for each bug that you prove with a concrete input, the wrong output and the right output.
- **Fix, 3 points:** Give 1 point for each fix that is correct and small, with the full test suite green at the end.
- **Missing tests, 1 point:** Give this point if you ask for a test that turns on `per_country` and `reset_monthly` together.
- **False alarms:** Take away 1 point for each correct part that you report as a bug and change.
- **Reading the total:** A total of 9 or 10 is a strong round. A total of 6 to 8 is a pass with a gap, and the gap is usually Bug 3. With 5 or less, repeat the card after a few days.
