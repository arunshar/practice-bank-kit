# a038 solution: Shopping cart with pricing rules

The source gave only a title and keywords. The scope, the examples, the variants and the follow-ups are mine, so expect the interviewer to choose different rules. The class structure should still carry over.

**Clarifying questions:**

1. Which operations do you need: add, remove, set a quantity, show a total?
2. Which pricing rules exist today, and which ones do you expect next?
3. Can two rules apply to the same line, or does the best one win? I assume that the best one wins.
4. Is there an order-level promotion, and does it look at the amount before or after item promotions? I assume after.
5. If a price changes while the product is in the cart, which price counts? I assume the current one.
6. May I keep money in whole cents, and how should I round a percentage?
7. Is this one process in memory, or do I also need storage and several users?

**Brute force:** Keep a list with one entry per unit, and put every promotion in one long `if` chain inside `Cart.total()`. For $U$ units and $R$ rules, pricing scans the list once for each rule, so it costs $O(U \cdot R)$ time. Removing a product also scans the list. The design problem is worse than the speed, because each new promotion means editing and retesting the cart.

**Optimal approach:** The key insight is that a cart and a price are separate things. The cart stores only how many units of each product it holds. A price is computed from those counts, the catalog and the rules when someone asks.

- **`Product` and `Catalog`:** They own names and current prices.
- **`ItemRule`:** It is an interface with one method, `line_total(unit_price, quantity)`. `PackPrice`, `BuyXGetY` and `VolumePercent` each implement it. This is the Strategy pattern.
- **`OrderRule`:** It has one method, `discount(subtotal)`. `SpendAndSave` implements it.
- **`Cart`:** It holds a dictionary from SKU to quantity. It also groups the item rules by SKU, so a line looks only at its own rules.
- **`Receipt`:** It is an immutable result. It names the rule that each line used, so a customer can see the reason for a price.

`receipt()` prices each line as the lowest of the regular price and its rules. It adds the lines, and then it takes the largest order discount.

Every rule is simple arithmetic. For buy $x$ get $y$, a group has $x + y$ units. With $g$ full groups and $r$ leftover units, the customer pays for $g x + \min(r, x)$ units.

**Why it is optimal:** A receipt has $L$ lines, so writing it takes at least $L$ steps. Any rule for a product in the cart may be the cheapest one, so without extra knowledge about the rules, each of the $K$ relevant rules must be evaluated. The code does each of these things once, which gives $O(L + K)$ before the order rules.

The subtotal is also the lowest one that the policy allows. Each line picks one option on its own, and no choice affects another line. The minimum of the sum is therefore the sum of the minimums.

This argument covers the subtotal and does not cover the final total. Suppose that two units cost 500 each, a pack of two costs 900, and orders from 1000 get 50% off. The pack gives a total of 900, but the regular price would reach the threshold and give 500. Our stated policy settles lines first, so it charges 900. I would point this out and ask whether the store accepts it. Finding the lowest final total would mean searching over combinations of line options.

**Complexity:** $L$ is the number of lines, $R$ is the number of item rules, $K \le R$ is the number of those rules for products in the cart, and $M$ is the number of order rules.

| Operation | Time |
|---|---|
| `add`, `remove`, `set_quantity`, `quantity_of` | $O(1)$ expected |
| `clear` | $O(L)$ |
| `receipt`, `total` | $O(L + K + M)$ when each rule takes constant time |
| Space | $O(L + R + M)$ |

**Variants:**

1. **Several pack sizes:** Let $c(n)$ be the lowest cost of exactly $n$ units. The last purchase is a single unit or one of the packs, so $c(n) = \min(c(n-1) + u, \min_{s \le n}(c(n-s) + p_s))$ with $c(0) = 0$. This costs $O(Q \cdot P)$ time and $O(Q)$ space for quantity $Q$ and $P$ packs. Simple greedy choices fail. With unit price 200 and packs 3 for 450 and 4 for 620, taking the largest pack first gives 1020 for 6 units, while two packs of 3 cost 900. Taking the best price per unit first gives 1300 for 8 units, while two packs of 4 cost 1240. `PackMix` wraps this function as an `ItemRule`, so the cart does not change.
2. **Undo:** Every change goes through one internal method that writes final quantities. `UndoableCart` overrides that method and saves the old quantity of each product that changes. `undo()` pops the last saved step and writes the old values back. A step for one product takes $O(1)$ time, and undoing `clear()` takes time proportional to the lines it removed. The history grows with the number of changes, so a real cart would cap it.

**Follow-ups:**

1. **A new kind of promotion:** I add one subclass of `ItemRule` or `OrderRule` and pass an instance to the cart. A test does this with a "second unit half price" rule and a flat discount. Neither one touches `Cart`.
2. **Stacking:** The result then depends on the order, so the business must define it. Taking 10% off 1000 and then 100 off gives 800, but the reverse order gives 810. I would give each rule a priority and a flag that says whether it can combine. The rules would become steps that take the current line amount and return a new one, and each step would stop at zero.
3. **Bundles across products:** `ItemRule` sees only one line, so it is the wrong interface for this. I would add a `CartRule` that receives all quantities and returns the units it used and their price. The remaining units then go through the item rules. Overlapping bundles compete for units, and the best choice becomes a search over how many of each bundle to use. That is fine for a few bundles, and a large store would use a fixed priority.
4. **Price changes:** The cart reads the current price, so the next receipt shows the new one. At checkout I would save the receipt with the order, because a paid order must never change. I would also compare it with the last total the customer saw, and ask for confirmation if it went up.
5. **Stock limits:** An `Inventory` service owns stock. The cart may show a warning, but a cart should not hold stock, because many carts are never paid. Checkout reserves the units in one atomic step, with a time limit on the reservation.
6. **Many users and devices:** I would store each cart as rows keyed by cart id and SKU, and keep the pricing code stateless. Two devices can change the same cart at once, so each write carries a version number and retries if the version moved. A request id on each `add` stops a network retry from adding the units twice. In one process with threads, a lock per cart is enough.
7. **Total after every click:** I would cache each line total and the subtotal. A click changes one line, so I reprice only that line and apply the difference, and then I run the order rules. A price change must also refresh the cached lines for that product. For a cart of a few hundred lines I would keep the simple version, because it has no cache to get wrong.
8. **Returning one unit of a pack:** There are two common policies. The first one spreads the paid line total over the units and refunds that share, with leftover cents given to fixed units so that all refunds add up to the amount paid. The second one prices the remaining units again and refunds the difference. Under the second one, returning one of three apples bought for 120 refunds 20, because two apples cost 100. I would ask which policy the store has published.

**Pitfalls:**

- A new promotion may return a float or a negative amount by mistake. The cart checks each returned value, so the error shows at once.
- Floats cannot store most decimal amounts exactly. Use integer cents, and round once per line. Rounding per unit gives a different answer: 1% off three 50-cent items is 148 by line and 147 by unit.
- Check the exact boundaries. A quantity equal to the minimum and a subtotal equal to the threshold both qualify here.
- `BuyXGetY` needs the partial group. With buy 2 get 2, three units cost two unit prices.
- A bad promotion can cost more than the regular price. Keeping the regular price among the choices protects the customer.
- Validate before you change anything, so a failed call leaves the cart as it was. A negative quantity in `add` would otherwise act as a removal.
- The total can go down when a product is added, because the order threshold may be reached. Do not write a test that says otherwise.
- Do not start with a deep class tree. Two small interfaces are enough here.

**How to say it in the interview:**

1. "I will first agree on the operations and on how promotions combine, because the prompt leaves both open."
2. "The cart stores only quantities. Prices come from the catalog and the rules when I ask for a receipt."
3. "Each promotion is a small class with one method that returns the cost of a line. The cart takes the cheapest option, and the regular price is one of them."
4. "I will write the cart and the pack rule first, then buy-X-get-Y, and then the order promotion."
5. "Let me trace four apples at 50 with three for 120. That is one pack and one single, so 170." The source does not say whether the code is run, so I practice this check by hand.
6. "A receipt costs one step per line and per matching rule. To add a promotion, I write a new class and leave the cart alone."
