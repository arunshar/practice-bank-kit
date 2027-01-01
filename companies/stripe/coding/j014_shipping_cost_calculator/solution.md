# j014: Shipping cost calculator (solution)

The source statement gives the data shapes and six worked totals, but it leaves the edge cases open. Ask about them before you write Step 2, because the tier ends decide the formula.

**Clarifying questions:**
- Does `maxQuantity` belong to the tier? The examples say yes, since 5 laptops split into 2 and 3. Some versions of the statement say `[min, max)`, and Variant 1 covers that reading.
- Are the tiers sorted, and can they leave gaps or overlap? We sort them and refuse gaps and overlaps.
- Does each unit pay the price of its own tier, or does the total quantity pick one price for all units? The examples use the first reading, and Variant 2 uses the second.
- What should a zero quantity, a negative quantity and an empty order do? We return 0, raise an error, and return 0.
- What should happen with a missing product, a missing country, or a quantity above the last tier? We raise an error.
- Can one product appear on two lines? We add the lines together first. Pricing each line alone is a one-line change, and it gives a different total when the product has tiers.

**Brute force:** Walk through the units one at a time. For unit $u$, search the sorted list for the first tier that ends at or after $u$, and add its price. Charge a fixed tier only on the first unit that lands in it. For total quantity $Q$ and $T$ tiers per product, this takes $O(Q \cdot T)$ time. It is easy to trust, so the tests use it as the reference. It is far too slow when $Q$ is $10^{12}$.

**Optimal approach:** All units inside one tier are treated the same way, so the code prices a whole tier in one step. The number of units that a tier can hold is its `maxQuantity` minus the `maxQuantity` of the tier before it, and the tier before the first one ends at 0. Let $e$ be that earlier end and $m$ the tier's own `maxQuantity`. For quantity $q > e$, the number of units inside the tier is

$$n = \min(q, m) - e$$

and an open tier simply uses $q$ as its top. The code stores `first` $= e + 1$ and `last` $= m$, so the same count reads `top - first + 1`.

1. Turn the country's list into a dictionary from product to entry.
2. Add up the quantity of each product over the order lines.
3. Read a single `cost` as one open incremental tier. Steps 1, 2 and 3 then share one path.
4. Go through the tiers from the lowest. Stop at the first tier whose first unit is above $q$.
5. Add $n \cdot \text{cost}$ for an incremental tier, or `cost` once for a fixed tier.

Only the last line changes between Step 2 and Step 3. The code keeps that decision in one small helper, `_tier_charge`.

**Why it is optimal:** Consider one order and costs that nobody has processed before. Every line can change the total, so all $L$ lines must be read. Every tier that holds at least one unit can also change the total, because its cost is an independent number. So the work is at least proportional to $L$ plus the number of tiers reached. The pricing loop does that amount of work. The dictionary adds one step for each entry of the country, and the sort and the check add $O(T \log T)$ per product. That extra work pays for a list with no index and for tiers that arrive in any order.

**Complexity:** Let $L$ be the number of order lines, $E$ the number of entries for the country, $P$ the number of different products in the order, and $T$ the largest number of tiers for one product. Names are short, so a dictionary lookup takes expected constant time. Arithmetic on the totals counts as constant time.

| Function | Time | Extra space |
|---|---|---|
| `calculate_shipping_cost`, Step 1 entries | $O(E + L)$ | $O(E + P)$ |
| `calculate_shipping_cost`, Steps 2 and 3, and Variants 1 and 2 | $O(E + L + P \cdot T \log T)$ | $O(E + P + T)$ |
| `ShippingQuoter(shipping_cost)` for $R$ tiers and $C$ countries in all | $O(C + R \log T)$ | $O(C + R)$ |
| `quote` | $O(L + P \log T)$ | $O(P)$ |
| `parse_shipping_cost_csv` for $n$ characters of text | $O(n + R \log T)$ | $O(n)$ |
| `quote_orders_csv` for $n$ characters in both texts | $O(n + n \log T)$ | $O(n)$ |
| `nested_shipping_cost` for $R_c$ tiers in the country | $O(E + R_c + L + P \cdot T \log T)$ | $O(E + R_c + P)$ |

An entry with one `cost` counts as one tier in $R$. The time does not depend on the quantity.

**Variants:**
- **Variant 1, exclusive upper ends:** The last unit inside a tier is `maxQuantity - 1`, so the reader subtracts 1 and the rest of the code stays the same. The start check gets stricter, because a start of 3 after an exclusive end of 2 would leave unit 2 without a price.
- **Variant 2, one tier for the whole quantity:** Find the first sorted tier whose end is at least $q$, and price all $q$ units with it. A quantity of zero is handled first, because it belongs to no tier.
- **Variant 3, many orders:** For each tier, store the full cost of all the tiers below it. A binary search on the first units finds the tier that holds unit $q$. The cost is the stored sum plus the charge for the units in that last tier.
- **Variant 4, costs in CSV:** Use the `csv` module, because a product name may hold a comma inside quotes. Group the rows by country and product, and then run the same tier check as the other functions.
- **Variant 5, orders in CSV:** Group the rows by order ID, and quote each order with one shared quoter. A Python dictionary keeps insertion order, so the IDs come out in the order of first appearance.
- **Variant 6, nested dictionaries:** Convert the country's table to the main shape, and call the main function. An adapter like this keeps the pricing rules in one place.

**Follow-ups:**
1. **Production code:** I would split the work into small functions, as `solution.py` does: one reads and checks the tiers, one charges a single tier, and one prices a product. I would add type hints and a small typed record for a tier, so a misspelled key fails at the edge of the system. Missing data gets a clear error that names the product and the country. I would add tests for the boundaries and a log line with the version of the price table.
2. **Unsorted tiers:** I sort by `minQuantity` before pricing, which costs $O(T \log T)$ per product. When the same table prices many orders, I sort and check it once at load time, as Variant 3 does. Without the sort, a tier list in the wrong order gives a wrong total and no error.
3. **Two readings of a volume discount:** In the first reading, a unit keeps the price of its own tier. The total then never goes down as the quantity grows, because every extra unit adds zero or more. In the second reading, the total can drop at a boundary. With the keyboard tiers, 5 units cost $5 \cdot 400 = 2000$ and 6 units cost $6 \cdot 300 = 1800$. I would tell the product owner about that drop before launch.
4. **Missing prices:** I raise an error that names the country or the product. A default of 0 would ship goods for free without anyone noticing. If the store wants a fallback country, I would make it an explicit setting.
5. **Showing the total:** I would return one record per tier reached, with the product, the unit range, the number of units, the tier type and the amount. The total is the sum of those records, so the receipt and the charge cannot disagree.
6. **Currencies and taxes:** I would store a currency with each country's costs and return an amount together with its currency. The function never adds amounts in different currencies. Tax belongs in a separate step after shipping, with its own rounding rule, because the rule depends on the place.
7. **Prices over time:** I would give each cost table a version and a start time, and never edit a published table. The order stores the version that priced it. Pricing it again with that version gives the same total.
8. **First tests:** I would take the three keyboard tiers of Examples 7 to 11 and test both sides of each boundary. Next come the quantities 0 and 1, an unsorted list, an unknown product, and a very large quantity. A random comparison with the unit-by-unit version then covers the mixes that I did not think of.
9. **A third tier type:** I would add one branch to `_tier_charge` and one name to the allowed types. This works for any type whose charge depends only on the number of units inside its own tier. A type that looks at other tiers, such as a cap on the total, needs a separate step.

**Pitfalls:**
- The formula `maxQuantity - minQuantity` is wrong for the size of a tier. It gives the tier 3 to 5 two units, but the tier holds three. With the keyboard tiers, 5 units then cost 1000 + 800 + 300 = 2100 instead of 2200.
- The source examples do not show that bug. Their first tier starts at 0, so the wrong formula still gives 2, and their second tier has no end. Three tiers are needed to see it.
- The formula `maxQuantity - minQuantity + 1` also fails. It gives the first tier 0 to 2 three units.
- A fixed tier must not charge when no unit reaches it, and a quantity of zero reaches none.
- Code that stops after the last tier without a check ships the remaining units for free when that tier has a limit.
- Two lines of 2 keyboards cost 1800 together. Pricing each line alone gives 2000.
- `if tier["maxQuantity"]` treats 0 like a missing end. Compare with `None` instead.
- In Python `True` counts as the integer 1, so the number check refuses booleans on purpose.
- `str.isdigit` accepts digits from other scripts and superscripts, so the CSV reader compares with the ten ASCII digits.
- By default, the `csv` module accepts a quote that is never closed and joins the lines after it into one cell. With `strict=True` it raises `csv.Error`, which the code turns into a `ValueError`.

**How to say it in the interview:**
1. "I will confirm the tier rules first. Five laptops split into 2 and 3, so I read `maxQuantity` as the last unit in the tier. Is that right, and are the tiers sorted with no gaps?"
2. "For Step 1, I index the country's list by product, multiply and add. I raise an error for a missing price, because free shipping by accident is worse."
3. "For Step 2, the room in a tier is its end minus the end of the tier before it. I will not use max minus min, because that loses one unit in a middle tier."
4. "I will trace three tiers with 5 and 6 units by hand, because two tiers would not show a mistake there."
5. "For Step 3, only the charge for one tier changes, so I put it in a helper. A fixed tier adds its cost once if any unit reaches it."
6. "The time depends on the lines, the entries and the tiers, and it does not grow with the quantity."
7. "If we price many orders with the same costs, I would store the running cost below each tier and find the right tier with a binary search."
