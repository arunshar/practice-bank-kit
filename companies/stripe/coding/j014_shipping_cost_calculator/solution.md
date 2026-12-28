# j014: Shipping cost calculator (solution)

Only a short summary of this question was available, so the rules and the examples are mine. Expect the interviewer's data shape and tier ends to differ, and ask about them first.

**Clarifying questions:**
- Does each unit pay the price of its own tier, or does the total quantity pick one price for all units? Parts 2 and 3 use the first reading, and Variant 1 uses the second.
- Are both ends of a tier inclusive, and does counting start at 0 or at 1? We use inclusive ends and count from 1.
- Does a fixed tier add to the tiers below it, or does it replace them? We add it once.
- Do two lines for the same product share their tiers? We add the lines together first.
- What happens with an unknown product, an unknown country, or a quantity above the last tier? We raise an error.
- Are the costs whole cents? We assume that they are.

**Brute force:** Walk through the units one at a time. For unit $u$, search the list for the tier that holds $u$ and add its price. Charge a fixed tier only on the first unit that lands in it. For total quantity $Q$ and $T$ tiers per product, this takes $O(Q \cdot T)$ time. It is easy to trust, so the tests use it as the reference. It is far too slow when $Q$ is $10^{12}$.

**Optimal approach:** All units inside one tier are treated the same way, so the code can price a whole tier in one step. For quantity $q$ and a tier from `min` to `max`, the number of units inside is

$$n = \min(q, \text{max}) - \text{min} + 1$$

when $q \ge \text{min}$, and it is 0 otherwise. An open tier simply uses $q$ as its top.

1. Add up the quantity of each product over the order lines.
2. Look up the country and then the product, and check the tier list.
3. Go through the tiers from the lowest. Stop at the first tier whose `min` is above $q$.
4. Add $n \cdot \text{cost}$ for an incremental tier, or `cost` once for a fixed tier.

Only step 4 changes between Part 2 and Part 3. The code keeps that decision in one small helper, `_tier_charge`, so the Part 3 change is one line.

**Why it is optimal:** Consider one order and rates that nobody has processed before. Every line can change the total, so all $L$ lines must be read. Every tier that holds at least one unit can also change the total, because its cost is an independent number. So the work is at least proportional to $L$ plus the number of tiers reached. The pricing loop does that amount of work. The sort and the check add $O(T \log T)$ per product, and they pay for tiers that arrive in any order.

**Complexity:** Let $L$ be the number of order lines, $P$ the number of different products in the order, and $T$ the largest number of tiers for one product. Dictionary lookups take expected constant time.

| Function | Time | Extra space |
|---|---|---|
| `flat_shipping_cost` | $O(L)$ | $O(P)$ |
| `tiered_shipping_cost`, `mixed_shipping_cost`, `volume_shipping_cost` | $O(L + P \cdot T \log T)$ | $O(P + T)$ |
| `ShippingQuoter(rates)` for $R$ tiers and $C$ countries in all | $O(C + R \log T)$ | $O(C + R)$ |
| `quote` | $O(L + P \log T)$ | $O(P)$ |

The time does not depend on the quantity, apart from the cost of arithmetic on large integers.

**Variants:**
- **Variant 1, one tier for the whole quantity:** Find the first sorted tier whose `max` is at least $q$, and price all $q$ units with it. A quantity of zero is handled first, because it belongs to no tier.
- **Variant 2, CSV rates:** Use the `csv` module, because a product name may hold a comma inside quotes. Group the rows by country and product, and then run the same tier check as the other functions.
- **Variant 3, many orders:** For each tier, store the full cost of all the tiers below it. A binary search on the `min` values finds the tier that holds unit $q$. The cost is the stored sum plus the charge for the units in that last tier.
- **Variant 4, CSV orders:** Group the rows by order ID, and quote each order with one shared quoter. A Python dictionary keeps insertion order, so the IDs come out in the order of first appearance.

**Follow-ups:**
1. **Two readings of a volume discount:** In the first reading, a unit keeps the price of its own tier. The total then never goes down as the quantity grows, because every extra unit adds zero or more. In the second reading, the total can drop at a boundary. With the mug rates, 6 mugs cost $6 \cdot 400 = 2400$ and 7 mugs cost $7 \cdot 300 = 2100$. I would tell the product owner about that drop before launch.
2. **Missing rates:** I raise an error that names the country or the product. A default of 0 would ship goods for free without anyone noticing. If the store wants a fallback country, I would make it an explicit setting.
3. **Showing the total:** I would return one record per tier reached, with the product, the unit range, the number of units, the tier type and the amount. The total is the sum of those records, so the receipt and the charge cannot disagree.
4. **Currencies and taxes:** I would store a currency with each country's rates and return an amount together with its currency. The function never adds amounts in different currencies. Tax belongs in a separate step after shipping, with its own rounding rule, because the rule depends on the place.
5. **Rates over time:** I would give each rate table a version and a start time, and never edit a published table. The order stores the version that priced it. Pricing it again with that version gives the same total.
6. **First tests:** I would test the last unit of a tier, the first unit of the next one, and quantities 0 and 1. Next come a split product line and a very large quantity. A random comparison with the unit-by-unit version then covers the mixes that I did not think of.
7. **A third tier type:** I would add one branch to `_tier_charge` and one name to the allowed types. This works for any type whose charge depends only on the number of units inside its own tier. A type that looks at other tiers, such as a cap on the total, needs a separate step.

**Pitfalls:**
- An inclusive tier holds `max - min + 1` units. Leaving out the 1 is the most common mistake.
- A tier list that counts from 0 with an exclusive end needs a different formula. Ask before you write it.
- A fixed tier must not charge when no unit reaches it, and a quantity of zero reaches none.
- Two lines of 2 mugs cost 1900 together. Pricing each line alone gives 2000.
- `if tier["max"]` treats 0 like a missing end. Compare with `None` instead.
- In Python `True` counts as the integer 1, so the number check refuses booleans on purpose.
- `str.isdigit` accepts digits from other scripts and superscripts, so the CSV reader compares with the ten ASCII digits.
- By default, the `csv` module accepts a quote that is never closed and joins the lines after it into one cell. With `strict=True` it raises `csv.Error`, which the code turns into a `ValueError`.
- Floats lose cents. Keep money in whole cents and format it only for display.

**How to say it in the interview:**
1. "I will confirm the rules first. Does each unit pay its own tier's price, and are both tier ends inclusive?"
2. "For Part 1, I add up the units per product, look up the country and product, and multiply. I raise an error for a missing rate, because free shipping by accident is worse."
3. "For Part 2, I count how many units fall inside each tier and multiply by that tier's cost. I will trace 4 mugs by hand, because that crosses the first boundary."
4. "For Part 3, only the charge for one tier changes, so I put it in a helper. A fixed tier adds its cost once if any unit reaches it."
5. "The time depends on the lines and the tiers, and it does not grow with the quantity."
6. "If we price many orders with the same rates, I would store the running cost below each tier and find the right tier with a binary search."
