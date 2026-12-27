# d027 solution: best promotion for a cart

The source page gives the two promotion types and the edge cases, but no examples. The answers below follow the choices in the Assumptions list of question.md.

**Clarifying questions:**

1. Do you want the final price alone, or the price and the promotion? I return both.
2. Can a fixed promotion pay for shipping? I assume yes, because only the percentage type excludes shipping.
3. Must the customer use exactly one promotion, or may they use none? I assume one at most, and `best_required_promotion` covers the strict reading.
4. Which promotion wins a tie? I keep the earlier one.
5. How do we round a percentage of a cent? I round the discount once per cart, with halves going up.
6. Can a promotion have a condition, such as a minimum purchase? I check it before pricing the offer.
7. Which promotion types are planned next? The answer decides how open the design must be.

**Brute force:** Write one function with an `if` for each promotion type. For every promotion, add up all $m$ items again and compute the payment. Store every payment and sort the list. This costs $O(nm + n \log n)$ time for $n$ promotions, and each new type means editing the same function.

**Optimal approach:** Each promotion answers one question, which is how many cents it saves on this cart. The selection code asks that question of every promotion and keeps the largest saving.

- The total before discounts is the same for every promotion. The lowest payment therefore comes from the largest saving.
- `Promotion` is the shared interface. `PercentagePromotion` and `FixedPromotion` each hold their own rule, and `best_promotion` never checks the type.
- The cart computes its item total once. Each promotion then costs constant time.
- The best saving starts at 0 with no promotion. A strict `>` comparison keeps the earlier promotion in a tie and ignores offers that save nothing.
- Each promotion also says whether it applies to the cart, and the loop asks that first.

The source page suggests a method `apply(subtotal, shipping)` that returns the new total. That design works too, and you then keep the smallest total. I return the saving from the whole cart, so a new rule can read the items without a change to the signature. Its advice to grow the design step by step is sound: write one type, test it, add the second, then eligibility and ties.

We cannot pick the type in advance. With item total $S$, a percentage $p$ beats a fixed amount $F$ only when $pS > F$ (ignoring rounding and the floor at zero). The answer depends on the cart.

**Why it is optimal:** The loop compares every allowed choice, including no promotion, so it finds the minimum. For a single cart, any correct method must read each promotion. Suppose that it skipped one while the best payment so far was above zero. That promotion could be a fixed amount that covers the whole bill, and the answer would be wrong. It must also read each item price, because a price that it skipped could change the total. The time is therefore at least proportional to $n + m$ in the worst case.

**Complexity:** `best_promotion` takes $O(n + m)$ time for the built-in types. It uses $O(1)$ extra space besides the cart. A wrapped promotion also costs work for its depth $d$. A minimum-spend wrapper checks eligibility again inside `discount_cents`, so $d$ nested minimum-spend wrappers cost $O(d^2)$ time. Real offers nest only a few.

**Variants:**

1. **Empty cart:** No special branch is needed. The item total is 0, so a percentage saves 0, and a fixed amount saves at most the shipping fee.
2. **Fixed amount above the bill:** `min(amount, covered)` limits the saving to the part of the bill that the offer covers. The payment then cannot be negative.
3. **Minimum spend:** The class wraps another promotion. Its `applies_to` is false when the item total is below the minimum, and its discount is then 0. It works for a percentage and for a fixed amount, so we do not need a class for each combination. This is the decorator pattern.
4. **Ties:** The strict comparison keeps the earlier offer. The order of the input list is the rule, so say that out loud.
5. **Exactly one promotion:** The loop takes the first usable offer even when it saves 0, and then applies the same strict comparison. The payment matches `best_promotion`, and only the reported offer can differ. It stays $O(n + m)$ time.
6. **Fixed amount for items only:** One flag changes the limit from the full total to the item total. The selection code does not change.
7. **Largest saving:** The cap is a second wrapper that takes the smaller of the cap and the inner discount. It passes `applies_to` through to the inner offer. The two wrappers can be nested in either order with the same result, because neither one changes the cart.
8. **One of each type:** Trying every pair costs $O(PF)$ for $P$ percentages and $F$ fixed promotions. We can choose them one after the other in $O(n + m)$. Let $s$ be the item total after the percentage, $h$ the shipping fee and $a$ the fixed amount. The payment is $\max(0, s + h - a)$ or $\max(0, s - a) + h$. Neither formula ever grows when $s$ gets smaller. The smallest $s$ is therefore at least as good for every fixed promotion, so we take the best percentage first. We then choose the best fixed promotion for the reduced cart.
9. **Many carts:** `PromotionCatalog` is explained in follow-up 5.

**Follow-ups:**

1. **Empty cart:** The customer pays the shipping fee minus the best fixed amount that covers shipping, and never less than 0. With no such offer, the payment is the fee.
2. **Oversized fixed amount:** The payment is 0, and the unused value is lost. I would confirm that no credit or refund is expected.
3. **Eligibility:** Each promotion owns its condition in `applies_to`. The selection loop asks before it reads the discount, so it needs no type checks.
4. **Ties:** I return the earlier offer in the list, so the same input gives the same result. If the business prefers another rule, such as the offer that expires first, I would compare a pair of values: the saving, then that rule.
5. **Millions of carts:** Among percentages, the largest one saves at least as much on every cart. The same is true for fixed amounts with the same shipping rule. `PromotionCatalog` keeps at most three promotions, so building it costs $O(n)$ and each cart costs $O(m)$. It returns only the payment. The earliest tied promotion can differ from the largest one. For example, 10% and 11% both save 1 cent on a 10-cent cart. Minimum-spend offers need more work, because the best offer changes with the item total. I would sort them by minimum. For each position I would store the strongest percentage so far, and the strongest fixed amount so far for each shipping rule. A binary search then finds the right entry. Caps break this shortcut, because a smaller percentage with a higher cap can win on a large cart.
6. **Free shipping:** I add one class whose discount is `cart.shipping_cents`. The cart and `best_promotion` stay as they are, and a test proves it. `best_pair` needs a product decision first, because it must know which group the new type belongs to.
7. **Whole cents:** Binary floats cannot store most decimal amounts exactly, so 0.1 + 0.2 is not equal to 0.3. Small errors can change a tie or a displayed price. Integers stay exact, and Python integers do not overflow. Rounding happens in one place, which is the percentage discount. Rounding each line separately can give a different total. Three lines of 5 cents at 10% save 3 cents by line and 2 cents by cart. The source page also allows `decimal.Decimal` in Python. It is a good choice when prices arrive as decimal strings, and you must then name the rounding mode.
8. **Fixed amount first:** For a fixed amount $a \le S$, the payment is $(S - a)(1 - p) + h$. With the percentage first it is $S(1 - p) - a + h$ when that is not negative. The difference is $pa$, so the customer pays more when the fixed amount comes first. On items of 3000 cents with 20% and 800 cents off, the item part is 1760 against 1600. The order is a business rule, so I would write it in the contract.
9. **Expiry and single use:** I pass the current time into a filter that runs before the selection. Passing the time in keeps the tests repeatable. A quote must not use up a coupon. At checkout, the service prices the cart again and marks the coupon as used in the same database transaction as the order. A unique key on the coupon and the customer stops two parallel checkouts from both using it. An idempotency key on the order makes a retry safe.
10. **Testing:** I test each promotion class alone at its boundaries. I test the selection for ties, no savings and an empty list. A seeded random test then compares the results with a brute force that uses exact fractions.

**Pitfalls:**

- Applying the percentage to the total with shipping gives a saving that is too large.
- Type checks with `isinstance` in the selection loop make every new offer a change to old code. The source page calls this a bad sign. `best_pair` and `PromotionCatalog` do group by type, because their rules are about the two types.
- A fixed amount above the bill produces a negative payment when the limit is missing.
- Comparing the raw numbers of the promotions is wrong, because 20 percent and 20 dollars have different units.
- Using `>=` in the comparison gives the tie to the last promotion and reports offers that save nothing.
- Python's `round` sends an exact half to the even neighbor, so `round(0.5)` is 0. The integer formula rounds halves up.
- `True` passes an `isinstance(value, int)` check, so the validation compares the exact type.
- Each wrapper calls the promotion inside it. A chain of about 1,000 wrappers would reach Python's default recursion limit, and real offers use only a few.

**How to say it in the interview:**

1. "I will first confirm three rules: whether using no promotion is allowed, that percentages skip shipping, and that a fixed amount covers shipping."
2. "I will keep money in whole cents, and I will round only the percentage discount."
3. "Every promotion will have one method that returns its saving for a cart. The selection code will not know the types."
4. "The full price is the same for every offer, so I keep the largest saving in one pass. That takes time proportional to the items plus the promotions."
5. "I will run a case where the percentage wins, a case where shipping makes the fixed amount win, a tie, and a coupon larger than the bill."
6. "To show that the design is open, I will add a minimum spend as a wrapper without touching the selection code."
