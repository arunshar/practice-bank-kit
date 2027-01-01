# u016: solution

**Clarifying questions:**

1. In which order do promotions, surge, membership and fees apply? The answer changes the total, so I write it down before coding.
2. Can several coupon codes stack, and can one stack with buy-one-get-one?
3. Does the free unit cover its add-ons, or only the base price?
4. Is the delivery tier based on the subtotal before or after discounts?
5. How is money rounded, and is each row rounded or only the total?
6. Does an open cart follow menu price changes, or does it keep the price from the moment of adding?
7. Do two devices share one cart for the same customer and merchant?

**Brute force:** One `checkout` function holds a chain of `if` statements for surge, membership and coupons, and it edits the cart total in place. It expands each line into single units to find the free ones. For $U$ units this takes $O(U \log U)$ time and $O(U)$ space. Speed is a small problem here. The larger problems are that every new rule edits the same function, that the receipt cannot explain the total, and that two devices overwrite each other.

**Optimal approach:** The design separates three jobs.

1. **Cart state:** A `Cart` stores choices only: item id, option ids, quantity, coupon codes, status and version. It holds no prices and no pricing logic.
2. **Pricing:** Each rule is a `PricingStrategy` with a `stage` and an `apply(context)` method. The context is read-only. The method returns a `PricingDelta`, which holds receipt rows and notes. `PricingEngine` sorts the rules by stage, runs them, and adds each row to the running amount.
3. **Shared updates:** `CartService` compares `expected_version` with the stored version and writes in one atomic step. This is optimistic locking, which means that nobody holds a lock while a customer thinks.

The key insight is that a rule returns a row and never edits the cart. The receipt is then the list of rows, and the total is the subtotal plus their sum. The explanation and the total cannot disagree.

The source suggests `apply(Cart)`. I pass a small context, because a percent rule also needs the running amount, the membership flag and the time.

**Where the source's claim needs care:** The source says that a percent coupon before or after surge gives a different total. For a pure percent this is not true, apart from rounding, because $S(1-p)m = Sm(1-p)$. The order matters for flat coupons, buy-one-get-one, caps at zero and rounding. With $S = 2000$, 500 off and $m = 1.2$, coupon first gives $1500 \times 1.2 = 1800$. Surge first gives $2400 - 500 = 1900$. I would say this in the room, because it shows that I checked the arithmetic.

**Checkout steps:**

1. Under the lock, compare the version, price the cart, and compare the total with `seen_total`.
2. Freeze the receipt in an order record and set the status to `LOCKED`.
3. Release the lock, and call the payment provider with the token `cart_id:version`.
4. Take the lock again. Set `CHECKED_OUT` if the payment succeeded, or reopen the cart at a new version if it was declined.

**Why it is optimal:** Let $L$ be the number of lines, $C$ the number of coupon codes and $R$ the number of rules. A correct quote has to read every line, because a change to any one price can change the total. That gives a lower bound of $\Omega(L)$. This solution adds only the sorting of the lines of one promoted item and of the coupon codes. A quantity is handled by arithmetic, so the time does not depend on the number of units. The free units could be found in linear time with a selection algorithm, but a cart is far too small for that to matter.

**Complexity:** A quote takes $O(L \log L + C \log C + R)$ time for the usual single buy-one-get-one offer, and $O(L + C + R)$ space. Each further offer adds one pass over the lines. A change to a line takes $O(L)$, because it copies the line map to keep old views unchanged. A coupon change takes $O(C)$, because it rebuilds only the tuple of codes. These bounds treat the number of options per item as a constant. If an item allows up to $A$ options and a line has up to $k$ chosen ones, a quote spends an extra $O(L(A + k))$ time, because it looks up the options of every line again. The strategies are sorted once, when the engine is built.

**Variants:**

1. **Per-line versions:** Each `CartLine` has its own version. `set_line_quantity` compares only that version, so edits to different lines both succeed. The cart version still goes up. A checkout that started from the older view therefore still fails, and no edit is lost at checkout.
2. **System design round:** Use the same three parts, and move to the data model and scale in follow-ups 7 and 8. Question u083 covers that round.

**Follow-ups:**

1. **Two devices add items at once:** Both send version 5. One write succeeds and creates version 6. The other gets `VersionConflict`, reads the cart again and repeats the add, because an add still makes sense on the newer cart. A quantity edit on the same line is different. The app should show the new value and let the customer decide. If the reply to an add is lost, a repeat with the old version is refused, so the item is not added twice. The app must then read the cart before it tries again. A request id per add would tell the app exactly what happened.
2. **A price changes in an open cart:** The cart stores no price, so the next quote uses the new one. Checkout receives the total that the customer saw. If it differs, checkout raises `PriceChanged` with the new receipt, and the customer confirms again. A product team may prefer to honor the old price for some minutes. That needs a stored quote with an expiry time.
3. **A promotion expires before checkout:** This is the same path. Checkout prices the cart with the server clock, finds no discount, and returns the new receipt with the note "SOON: expired". The customer is never charged a total that they did not confirm.
4. **Fixing the price:** The order stores the full receipt, not a reference to live prices. The receipt is frozen before the payment call. Later menu changes do not affect the order, and a refund can use the same rows.
5. **Retried checkout:** The token `(cart_id, version)` names one attempt. A finished attempt returns the stored order. An attempt with an unknown payment result stays locked, and the retry sends the same token. The payment provider must treat a repeated token as the same charge. A decline moves the cart to a new version, because the old token would keep returning the old answer.
6. **Pricing order:** Promotions, surge, membership, delivery, tax. The engine sorts by `Stage`, so the caller cannot run rules in the wrong order. Membership and surge are both pure percents, so swapping those two changes the total only through rounding. Fees come after the discounts, so a percent coupon does not reduce the delivery fee. This order is a product decision, and finance should own it.
7. **Tables:** Use one row per cart and one row per line, as below. The source calls the lookup by `(user_id, merchant_id, status)` $O(1)$. An ordinary B-tree index takes $O(\log n)$, and a hash index or a key-value store gives expected $O(1)$. I make the index partial and unique, so the database itself prevents two active carts.
8. **Scale:** Partition carts by `cart_id` or `user_id`, so that each write touches one partition. Give each cart one home region, near the merchant, and send its writes there. Version checks need one place that decides, and two regions that both accept writes would break them. Menus, offers and surge values can be cached in every region, because checkout prices the cart again with authoritative values. Store the order and an outbox row in one transaction, and let a worker publish the event. Correctness matters more than latency at checkout, so I would accept one trip between regions there. If 10 million orders each made one cart write per minute, the load would be about 167,000 writes per second. That rate is my assumption, and I would ask for the real one.

```sql
CREATE TABLE cart (
  cart_id     TEXT PRIMARY KEY,
  user_id     TEXT NOT NULL,
  merchant_id TEXT NOT NULL,
  status      TEXT NOT NULL CHECK (status IN ('open', 'locked', 'checked_out')),
  version     INTEGER NOT NULL,
  pricing_snapshot_ref TEXT
);
CREATE UNIQUE INDEX one_active_cart ON cart (user_id, merchant_id)
  WHERE status <> 'checked_out';
CREATE TABLE cart_item (
  cart_id  TEXT NOT NULL REFERENCES cart (cart_id),
  line_id  INTEGER NOT NULL,
  item_id  TEXT NOT NULL,
  selected_options TEXT NOT NULL,
  quantity INTEGER NOT NULL CHECK (quantity > 0),
  version  INTEGER NOT NULL,
  price_snapshot INTEGER,
  PRIMARY KEY (cart_id, line_id)
);
-- Every change starts with this statement, in one transaction with the line write.
UPDATE cart SET version = version + 1
 WHERE cart_id = :cart_id AND version = :expected_version AND status = 'open';
-- Zero updated rows means a conflict, so roll back.
```

I ran these statements in SQLite, and I did not run them in PostgreSQL. PostgreSQL accepts the same table and partial index syntax. Its drivers use another style for named parameters, and `selected_options` would usually be `JSONB` there. The Python service in `solution.py` models the same rules in memory.

**Pitfalls:**

- Floats for money drift. Integer cents and integer basis points keep every row exact until its one rounding step.
- A rule that edits the cart makes the result depend on hidden order, and it breaks the receipt.
- A version check outside the atomic step still loses updates. The check and the write must be one step.
- Holding the lock during the payment call blocks every other cart in this in-memory version.
- Reopening the cart after a payment timeout can charge twice, because the first charge may have succeeded.
- A cheaper option can bring a unit below its base price. A free unit must then credit only what the unit costs.
- Sorting options before comparing them prevents two lines for the same burger.
- The in-memory service uses one lock for all carts. A real service locks one cart row.
- `set_price` can run between two lines of one quote. A real menu would be read at one version.

**How to say it in the interview:**

1. "I will start with classes: item, customization, line, cart, pricing rule, engine and receipt. Then I will cover shared edits and checkout."
2. "I want to fix the pricing order first. I propose promotions, surge, membership, delivery, tax. Is that right for you?"
3. "Each rule reads a context and returns receipt rows. The engine adds them up, so the receipt always explains the total."
4. "Here is example 1 by hand: 3300, minus 330, plus 594, minus 178, no delivery fee, plus 271 tax. That is 3657."
5. "Every change carries the version that the device saw. An old version is refused, and the device reads again and retries."
6. "Checkout checks the version and the seen total, freezes the receipt, and charges with the cart id and version as a token. A retry returns the same order."
