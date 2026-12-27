# a040 solution: Extensible cinema ticket price calculator

**Clarifying questions:**

- How many decimal places does the currency have, and which way does an exact half round?
- Do we round once at the end, or after each step?
- Are promotions and taxes in scope?
- Can a ticket carry the same add-on twice?
- What should happen with an unknown label: an error or a default price?
- Where do the prices come from, and who changes them?
- Does the caller pass the showtime slot by name, or a clock time?

**Brute force:** Write one function with an `if` chain for each kind of input.

```python
if movie_format == "standard":
    base = 10.00
elif movie_format == "3D":
    base = 13.50
# and so on for every showtime, tier and add-on
```

With $n$ known labels and $k$ add-ons on the ticket, this costs $O((k + 1)\,n)$ comparisons in the worst case. Speed is a small problem here. The larger problem is that every new label edits the function that already works, so every price must be tested again. The prices are also hidden inside the code.

**Optimal approach:** Keep the formula in one place and the values in another.

- **Rule:** A `PriceRule` answers one question, which is the price or multiplier for this ticket. `_FixedValue` is the common case. This is the strategy pattern.
- **Catalog:** It holds four tables, one for each kind of input. Each table maps a label to a rule. This is a registry, and it is passed into the calculator, which is dependency injection. A factory is another way to register rules, as `catalog_from_config` shows by building the whole catalog from data.
- **Calculator:** It asks the catalog for four numbers, applies the formula and rounds. It never mentions a label such as `IMAX`.

The key insight is that the formula is stable and the labels are not. The formula needs a base price, a sum and two multipliers, and it does not need to know which label produced them. A new label is then one new entry, and no existing line changes.

This is the core to write on a whiteboard. It uses `Decimal`, which is enough for normal ticket prices.

```python
from decimal import Decimal, ROUND_HALF_UP

class PriceCalculator:
    def __init__(self, formats, showtimes, tiers, add_ons):
        self.formats, self.showtimes = formats, showtimes
        self.tiers, self.add_ons = tiers, add_ons

    def price(self, ticket):
        amount = self.formats[ticket.movie_format].value_for(ticket)
        amount += sum(self.add_ons[a].value_for(ticket) for a in ticket.add_ons)
        amount *= self.showtimes[ticket.showtime].value_for(ticket)
        amount *= self.tiers[ticket.seat_tier].value_for(ticket)
        return amount.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
```

`solution.py` computes with `Fraction`, so no step can lose digits. `Decimal` arithmetic keeps 28 digits by default and rounds silently beyond that. The final rounding computes $\lfloor 100x + 1/2 \rfloor$ cents, which rounds an exact half up because $x \ge 0$.

**Why it is optimal:** Take a ticket with $k$ add-ons and suppose that the code skips one of them. Two catalogs can agree on everything else and differ only in the price of the skipped add-on by a large amount. Both multipliers are above zero, so the two correct answers differ, but the code returns the same answer for both. Any correct method must therefore read every distinct add-on on the ticket. For $k$ distinct add-ons that takes $\Omega(k)$ time, and this design uses $O(k)$ expected time.

A table with a ready price for every combination is not a good trade. With $F$ formats, $S$ showtimes, $T$ tiers and $A$ add-ons it needs $F \cdot S \cdot T \cdot 2^A$ entries, even when each add-on is used at most once.

**Complexity:** These bounds treat one arithmetic step, one rule call and one label hash as constant work.

| Operation | Time | Space |
|---|---|---|
| `price` with $k$ add-ons and $j$ adjustments | $O(k + j)$ expected | $O(1)$ extra |
| Add one label | $O(1)$ expected, amortized | $O(1)$ |
| Catalog with $n$ labels | $O(n)$ expected to build | $O(n)$ |
| `slot_at` with $m$ slots | $O(\log m)$ | $O(1)$ extra |

**Variants:**

1. **Prices from configuration:** `catalog_from_config` feeds each section to the matching `add_...` method, so the same checks run. It rejects a missing or unknown section, because a misspelled section name would otherwise lose prices silently. If the source is JSON, load it with `parse_float=Decimal` or keep the numbers as strings.
2. **A price that depends on the ticket:** A subclass of `PriceRule` reads the ticket. For free legroom in VIP seats it returns 0 when `ticket.seat_tier == "VIP"`. The catalog checks the returned value each time, because a custom rule can be wrong.
3. **Showtime from the clock:** `ShowtimeSchedule` sorts the start times and uses binary search for the last start that is not after the moment. If no slot has started yet, the answer is the last slot, because night continues past midnight. Times stay outside the calculator, so the calculator still sees only a label.
4. **Promotions, taxes and orders:** Each adjustment takes an amount and returns a new amount. The calculator applies them in order, and the order matters. For 20.00, ten percent off and then 5.00 off gives 13.00, but the reverse order gives 13.50. `order_total` adds rounded prices. Two tickets of 18.125 then cost 36.26, which matches the two receipt lines of 18.13. Real tax rules may ask for rounding on the whole order, so confirm this with the business.

**Follow-ups:**

1. **Add a format and an add-on:** I call `catalog.add_format("4DX", "22.00")` and `catalog.add_add_on("popcorn", "6.75")`. The calculator is the same object before and after, and one test proves this. It also checks that an old ticket keeps its price.
2. **Testing:** I test no add-ons, one add-on, several add-ons and a repeated add-on. For multipliers I test 1, a value below 1, a value above 1, the smallest value and zero, which is rejected. For clock slots I test the exact start and the last microsecond before it. For rounding I test an exact half, a value just below a half and a case where early rounding gives another answer. A random test compares the result with separate integer arithmetic.
3. **A weekend multiplier:** This is a new kind of input, so the formula itself grows. The ticket needs a date, and the design needs one more factor. If I expect more of these, I give the calculator a list of multiplier rules and let it loop over them. The current showtime and tier rules become the first two items of that list. I would make this change when the second such request arrives, since the stated formula has exactly two multipliers.
4. **Class or configuration:** A plain number belongs in configuration, because a business user can change it without a release. A class is right when the value depends on the ticket. Logic in configuration soon becomes a small programming language that nobody tests.
5. **Prices that change during checkout:** I treat a published catalog as read-only and give it a version. A quote stores the version, the final price and an expiry time. Checkout honors the stored price until it expires. A price change publishes a new version and swaps one reference, so no request sees half of an update.
6. **Several currencies:** I keep one catalog per currency, because a ticket price is a business choice and not a converted number. Each calculator gets its own number of decimal places, such as 0 for yen and 2 for dollars. The result should become a `Money` value with an amount and a currency, so that adding two currencies raises an error. The preparation notes in the source place the final currency conversion in the calculator. If the business wants converted prices, I multiply by a stored exchange rate as the last step before the one rounding.

**Pitfalls:**

- Binary floats lose cents. In Python `round(1.005, 2)` gives 1.0, while the exact rule gives 1.01.
- Python's `round` sends exact halves to the even digit, and `Decimal` does the same by default. Then 18.125 becomes 18.12.
- Rounding after each step changes prices. A base of 0.05 with two multipliers of 0.5 is 0.0125, which rounds to 0.01. Early rounding gives 0.02.
- Applying the multipliers only to the base price breaks the formula. The add-ons are inside the brackets.
- A default for unknown labels hides spelling errors and sells tickets at the wrong price.
- A subclass for each combination, such as `ImaxNightVipTicket`, grows as the product of the kinds.
- An enum for the labels looks tidy, but every new label then edits the code.
- The string `"blanket"` passed as the add-on list is a sequence of seven letters, so the code rejects it.

**How to say it in the interview:**

1. "I will confirm the money rules first. I assume two decimals, one rounding at the end, halves go up, and no promotions or tax for now."
2. "The formula is stable and the labels change. I will keep the formula in a calculator and the values in a catalog."
3. "Each entry is a small rule with one method. Most entries are a fixed number, and a rule can also look at the ticket."
4. "Here is the calculator. It has no branch on a format or a tier. An unknown label is an error."
5. "I will trace 3D, night, premium with seat selection and a blanket. That is 18.75 times 1.25 times 1.30, which is 30.46875, so the price is 30.47."
6. "Now I add a 4DX format with one line and the calculator does not change. Next I would add promotions as an ordered list of steps after the formula."
