# a039 solution: Checkout price engine with discounts

**Clarifying questions:**

1. Can several discounts apply to one line, or does the best one win? I assume that they add up on the full line price.
2. If they stack, does each one see the full price or the reduced price? The order matters only in the second case.
3. Does the tier limit which discounts qualify? I let each discount list the tiers it accepts.
4. Can a fixed discount push a line below zero? I stop the line at zero.
5. Is a fixed discount per unit, per line or per cart? I choose per line.
6. With buy 2 get 2 and three units in the cart, is the third unit free? I choose no, and I keep a flag for the other answer.
7. Are prices in whole cents, and how do you round? I use integer cents and round half a cent up.

**Brute force:** One function holds nested `if` statements for every discount kind and tier, and it walks over the units one by one to find the free ones. With $n$ lines, $d$ discounts and at most $q$ units per line, it costs $O(n \cdot d \cdot q)$ time. Its larger problem is that each new discount kind changes the pricing function.

**Optimal approach:** Say the main flow first. For each line, the engine asks every discount whether it is eligible, collects the amounts from the eligible ones, and subtracts them from the line price.

- `Discount` answers two separate questions. `is_eligible(item, customer)` says whether the rule may be used, and `apply(item)` says how many cents it takes off.
- `PercentOff`, `FixedOff` and `BuyXGetY` each hold one formula.
- `PriceEngine` holds the loop, the stacking rule and the floor at zero. It never asks which kind of discount it has.

The key insight is that all three kinds can return the same thing, which is an amount in cents. Buy-X-get-Y looks different because it talks about items. Its value is still money, namely the number of free units times the unit price. Once every kind returns cents, the engine can add, compare and cap them in one place.

The free units need no loop. A group has $x + y$ units, and $y$ of them are free. So the count is

$$\text{free}(q) = \left\lfloor \frac{q}{x+y} \right\rfloor \cdot y .$$

**Why it is optimal:** The engine treats a discount as an unknown rule. If it skipped one pair of a line and a discount, that pair could be the one that takes a cent off, and the total would be wrong. So in the worst case, an engine that knows nothing more about its rules must check all $n \cdot d$ pairs. Each check here takes constant time, so the running time matches that bound.

An engine that does know more can do better. If most discounts name specific products, a map from product to its discounts leaves only the relevant pairs. I would add that map when the catalog has thousands of promotions.

**Complexity:** Let $n$ be the number of lines and $d$ the number of discounts.

| Step | Time | Space |
|---|---|---|
| `is_eligible` | $O(1)$ expected | $O(1)$ |
| `apply`, every kind | $O(1)$ | $O(1)$ |
| `compute_total` | $O(n \cdot d)$ | $O(n \cdot d)$ for the breakdown |

A version that returns only the total needs $O(n)$ space for the duplicate check, and $O(1)$ if the cart guarantees unique products. These bounds count arithmetic on ordinary amounts as one step.

**Variants:**

1. **Stacking rules:**
   - `ADD` sums the amounts on the full price and stops at zero. The order cannot change the total, because it is $\max(0, S - \sum a_i)$ for line price $S$ and amounts $a_i$.
   - `BEST` keeps the largest amount. A strict comparison makes the earliest discount win a tie.
   - `SEQUENTIAL` gives each discount the price that is still owed. The order matters here. On 1000 cents, 10 percent and then 200 off gives 700, and the reverse order gives 720. Without rounding, percent first is never worse for the customer, because $(1-p)S - F \le (1-p)(S - F)$ for $0 \le p \le 1$ and $F \ge 0$. The floor at zero keeps that order.
2. **Partial groups:** The last incomplete group has $r = q \bmod (x+y)$ units. The first $x$ of them are paid, so $\max(0, r - x)$ more units are free. The two rules agree when $y = 1$, because then $r \le x$.
3. **A fourth, tier-only kind:** `TierUnitPrice` is a new subclass. It passes one tier to the shared eligibility check and has one line of math. No line of `PriceEngine` changes.

**Follow-ups:**

1. **How do the classes work together:** `PriceEngine` owns a list of `Discount` objects. `LineItem` and `Customer` are plain values that do not change. `compute_total` loops over the lines, asks each discount if it is eligible, calls `apply` on those that are, combines the amounts and subtracts them. The dependency goes one way, so discounts know nothing about the engine.
2. **How is `isEligible` used:** The engine calls it once per line and discount, before `apply`. It returns true or false and has no side effects. It covers who the customer is and which product this is. The amount of money stays in `apply`. A quantity that is too small for buy-X-get-Y therefore gives an amount of 0, and it needs no special case.
3. **Which function applies a discount:** `Discount.apply` computes the amount, and it changes nothing. The subtraction happens in exactly one place, the engine's line-pricing helper `_price_line`, which `compute_total` reaches through `quote`. This is why the floor at zero and the stacking rule live in one function.
4. **`isEligible` for the percentage discount:** Take 10 percent off books for premium customers.

   ```python
   def is_eligible(self, item, customer):
       return item.product_id in self.product_ids and customer.tier in self.tiers
   ```

   In `solution.py` this check sits in the base class, because all kinds share it. There, `None` means that the limit is not set. A subclass can override it, for example to ask for a minimum line price.
5. **`apply` for the percentage discount:**

   ```python
   def apply(self, item):
       return (item.unit_price * item.quantity * self.percent + 50) // 100
   ```

   The `+ 50` rounds half a cent up. The code multiplies before it divides, so no cents are lost early.
6. **Buy-X-get-Y:**

   ```python
   def apply(self, item):
       free = item.quantity // (self.x + self.y) * self.y
       return free * item.unit_price
   ```

   For buy 2 get 1, I check quantity 1 (0 free), 2 (0 free), 3 (1 free) and 6 (2 free).
7. **Stacking and order:** I ask first, because it is a business rule. The engine takes the rule as a setting, and the discounts do not know about it. For `SEQUENTIAL` I pass the amount still owed to `apply`.
8. **Tier:** The tier is data on the discount, such as `tiers=[Tier.PREMIUM]`. The engine has no `if premium` branch.
9. **Negative lines:** `FixedOff` returns at most what is owed. The engine also caps the sum, because two valid discounts can exceed the line price together. If a discount returns a negative amount, the engine raises an error, because that would raise the price.
10. **A fourth type:** Write one subclass and add its object to the list. If the new type needs the whole cart, such as "10 off orders above 50", this interface is too narrow. I would add a second step for cart discounts that runs after the line step.

**Pitfalls:**

- Dividing by $x$ gives too many free units. For buy 2 get 1, a group is three units.
- Floats can give wrong cents. Integer cents avoid the problem.
- Python's `round` sends a half to the even neighbor, so `round(0.5)` is 0. The code uses integer math to round a half up.
- `ADD` also takes the percentage from units that are already free. Three units at 100 with buy 2 get 1 and 10 percent off cost 170 under `ADD` and 180 under `SEQUENTIAL`. Say this aloud, because a store may not want it.
- Capping only inside `FixedOff` is not enough. The sum of several discounts also needs a cap.
- One product on two lines loses free units, so the cart should merge the lines first.
- If `apply` changes the item, the next discount sees a wrong price. The items here cannot change.

**How to say it in the interview:**

1. "For each line, I ask each discount if it is eligible, add up the amounts it returns, and subtract them from the line price." I say this before I name any class.
2. I ask about stacking, order, tier limits and negative lines. I write my assumptions on the board.
3. I sketch `Discount` with `is_eligible` and `apply`, the three kinds, and `PriceEngine`. I point to the one place where the subtraction happens.
4. I write percentage-off in integer cents and explain the rounding.
5. I write buy-X-get-Y and explain that free units times unit price turns items into money. I dry-run quantities below X, exactly X + Y and twice X + Y.
6. I close with the member price as a fourth kind, and I show that the engine does not change. The behavioral part comes first, so I keep the design talk under two minutes.
