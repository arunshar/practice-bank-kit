# p021 AI review answers

The candidate has three planted bugs. The existing tests catch two of them, and one is silent. Line numbers refer to the original `ai_candidate.py`.

**Bug 1:** A renewed token keeps its old place in the order, in `AuthenticationManager.renew`, line 57.

- **What is wrong:** The code writes the new expiry but does not move the token to the end of the `OrderedDict`. Writing to an existing key keeps its old position, so the map is no longer sorted by expiry. `_remove_expired` stops at the first valid token, and a renewed token at the front hides expired tokens behind it. The count is then too high, and a hidden expired token can even be renewed.
- **Minimal input:** With `timeToLive = 10`, call `generate("a", 1)`, `generate("b", 2)`, `renew("a", 3)` and `countUnexpiredTokens(12)`.
- **Wrong output:** 2
- **Right output:** 1, because "b" expires at 12 and "a" expires at 13.
- **Caught by:** `FixedLifetimeTests.test_example_4_renewal_changes_which_token_expires_first` and `FixedLifetimeTests.test_random_against_brute_force` catch it. With only this bug present, exactly these two tests fail.
- **Fix:**

```diff
         if tokenId in self._tokens:
             self._tokens[tokenId] = currentTime + self._time_to_live
+            self._tokens.move_to_end(tokenId)
```

- **Why an LLM makes it:** The class docstring states the right idea, and the model trusts its own statement. The name `OrderedDict` also suggests that the order looks after itself. The assignment reads as a complete update, and the usual example of the problem passes without the missing line.

**Bug 2:** A renewal can shorten a token's life, in `FlexibleAuthenticationManager.renew`, lines 136 and 137.

- **What is wrong:** The variant says that a renewal never moves an expiry time earlier. The code always schedules `currentTime + timeToLive`, even when the token already has a later expiry.
- **Minimal input:** Call `generate("a", 1, 10)`, `renew("a", 2, 3)` and `countUnexpiredTokens(5)`.
- **Wrong output:** 0, because the renewal moved the expiry from 11 back to 5.
- **Right output:** 1, because "a" is valid until second 11.
- **Caught by:** `FlexibleLifetimeTests.test_renewal_never_shortens` and `FlexibleLifetimeTests.test_random_against_brute_force` catch it. With only this bug present, exactly these two tests fail.
- **Fix:**

```diff
-        if tokenId in self._expires_at:
-            self._schedule(tokenId, currentTime + timeToLive)
+        new_expiry = currentTime + timeToLive
+        if tokenId in self._expires_at and new_expiry > self._expires_at[tokenId]:
+            self._schedule(tokenId, new_expiry)
```

- **Why an LLM makes it:** The model adapts the `renew` method of the main build. With one fixed lifetime a renewal always moves the expiry later, so that method needs no such check. The extra rule is one sentence in the variant, and the docstring that the model wrote leaves it out.

**Bug 3:** Each renewal of a valid token rebuilds the whole heap, in `FlexibleAuthenticationManager._compact`, line 157.

- **What is wrong:** The code rebuilds the heap as soon as it holds one outdated entry. A renewal always leaves one outdated entry behind, so each renewal costs $O(v)$ time for $v$ valid tokens. The class docstring promises amortized $O(\log v)$. With $n$ tokens and $n$ renewals the total work is quadratic, which misses the practice goal of 100,000 calls. All the returned counts stay correct.
- **Minimal input:** Generate tokens "t1" to "t1000" at seconds 1 to 1000 with a lifetime of 1,000,000. Then renew each one once at seconds 1001 to 2000 with the same lifetime. Count the calls to `heapq.heapify`.
- **Wrong output:** The heap is rebuilt 1000 times, and each rebuild handles 1000 tokens. With 10,000 tokens and 10,000 renewals, the renewals took about 6.4 seconds in one run on a laptop.
- **Right output:** The heap is not rebuilt at all for this input. The larger run took less than 0.01 seconds with the fix.
- **Caught by:** silent: no existing test catches it. `MemoryTests.test_flexible_lifetime_mass_expiry_drops_old_entries` does renew one token while about 3000 are valid, but it checks only the counts and the number of stored entries. The speed test covers only `AuthenticationManager`.
- **Fix:**

```diff
-        if len(self._heap) > len(self._expires_at):
+        if len(self._heap) > 2 * len(self._expires_at) + 8:
```

  The outdated entries must now outnumber the valid tokens before a rebuild. The renewals that created those entries pay for the rebuild, and memory still follows the number of valid tokens.

- **Why an LLM makes it:** The model knows that outdated entries must be removed to keep memory small, and the strictest condition looks the cleanest. The cost sits in a helper with a harmless name, two calls away from `renew`. The model then writes the usual complexity claim without checking how often the helper does its work.

This test method catches the silent bug. The limit of 2 seconds leaves a wide gap on both sides of the measured times. Add it to `FlexibleLifetimeTests`.

```python
    def test_renewals_stay_fast_with_many_valid_tokens(self):
        m = FlexibleAuthenticationManager()
        tokens = 10_000
        for now in range(1, tokens + 1):
            m.generate(f"t{now}", now, 10**6)
        start = time.perf_counter()
        for i in range(1, tokens + 1):
            m.renew(f"t{i}", tokens + i, 10**6)
        elapsed = time.perf_counter() - start
        self.assertEqual(m.countUnexpiredTokens(2 * tokens + 1), tokens)
        self.assertLess(elapsed, 2)
```

**Scoring:** Give up to three points for each bug, for a total of nine. One point is for finding it, one is for a failing input with the expected output, and one is for a correct small fix. For Bug 3, a timing or a count of rebuilds is a valid proof.

- **8 to 9 points:** This is a strong result. You found all three bugs, including the silent one, and proved them.
- **5 to 7 points:** This is a passing result. You fixed the two bugs that the tests show, and you may have suspected the third.
- **0 to 4 points:** Practice again. Trace Example 4 through the ordered map, then read the variant one rule at a time, and then ask what each renewal costs when many tokens are valid.

Take away one point for each correct piece of code that you reported as a bug without a failing input. Naming the missing tests decides a close score.
