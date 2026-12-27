# s029 solution: Pizza price calculator and how to grow it into a real shop

**Clarifying questions:**

1. Does size matching ignore case and spaces? I assume an exact match, and the screen can offer fixed buttons.
2. Is a repeated topping charged twice? I assume yes.
3. Should unknown toppings be rejected? The task gives no topping menu, so the base function accepts any name.
4. Can the return type change later? A float is fine for these whole-dollar prices, but a shop should store cents.
5. Is this a one-off function, or the start of a product? The answer decides how much structure is worth adding.

**Brute force:**

The direct version uses an `if` chain for the sizes and a loop that adds 2 for each topping. It takes $O(t)$ time for $t$ toppings and $O(1)$ space. It is correct, but every new size needs another branch and the prices are buried in the code.

**Optimal approach:**

Put the prices in named constants, with the sizes in a dictionary. Check the size first and return `None` if it is missing. Every topping costs the same, so the topping charge is 2 times the length of the list. Add 5 for a premium crust.

The arithmetic is trivial, so the interviewer looks at the habits around it. Those are clear names, checks before the calculation, and a short set of tests.

**Why it is optimal:**

The price depends on the size, the number of toppings and the crust. The code reads each of these once. Python stores a list's length, so reading it takes constant time. No solution can do better than constant time.

**Complexity:**

| Code | Time | Extra space |
| --- | --- | --- |
| `calculate_pizza_price` | $O(1)$ expected | $O(1)$ |
| `load_price_book` | $O(b)$ expected for a document of length $b$ | $O(b)$ |
| `quote_order` | $O(c)$ expected for $c$ charges | $O(c)$ for the lines |

These bounds treat names and amounts as short, so hashing and adding them takes constant time.

**Variants:**

1. **Configurable, itemized quote:** The prices move into a `PriceBook` value, and `quote_order` receives it as an argument. The function reads no file, clock or global state, so a test can pass any prices it wants. The loader rejects a bad document before any order uses it. Each quote carries the version of the prices, so an old receipt can be explained later.

   In the example, the tax is $1850 \times 0.0825 = 152.625$ cents, which rounds to 153. The code does this with whole numbers: `(subtotal * basis_points + 5000) // 10000`. Adding half of the divisor before the floor division gives half-up rounding for amounts that are not negative.

**Follow-ups:**

1. **A real shop with a screen:** I would make five changes, in this order.
   - **Separate the screen from the pricing:** The screen collects choices and shows results. The pricing module is a plain function with no screen code. The till, a website and the tests can then share it.
   - **Store money exactly:** Binary floats cannot hold 0.10 exactly, so `0.1 + 0.2` is not equal to `0.3`. Use integer cents, or `Decimal` with a stated rounding rule. Convert to a dollar string only for display.
   - **Make prices data:** Keep sizes, toppings and crusts in a versioned table or file, and check it when it loads. A manager can then change a price without a release.
   - **Prevent and explain errors:** Use buttons for sizes and toppings so that staff cannot mistype them. Validate again in the pricing code, and return a message that names the bad field.
   - **Test the rules:** Use a table of examples for the pricing function, tests for the price loader, and a few tests of the whole order screen.

   I would also save the itemized lines, the total and the price version with each order. A later price change must not alter an old receipt.
2. **A pricing microservice:** I would not start with one. A single shop with one application needs a module inside that application. A function call is fast, and it cannot fail because of the network. A separate service adds deployment, monitoring, timeouts, version compatibility and a new way for the till to stop working.

   I would split it out when a real need appears. Examples are several clients in different languages that must agree on prices, a separate team that owns pricing and releases on its own schedule, or a pricing load that must scale separately. If the clients only need the same data, a shared price file or table may be enough. The clean `quote_order` boundary keeps the later move small, because its input and output can become the request and the response.

   If we did split it, the call would be `POST /quotes`, with the order in the body and the itemized quote in the reply. The shop must keep selling during an outage, so each till would keep the last valid price book. The order service must also price the order itself, because it cannot trust a total sent by a client.
3. **Deals:** Add a step after the item lines. Each deal is a rule that looks at the order and returns discount lines with negative cents. The team must decide whether deals can combine and in what order they apply. I would start with one simple policy, such as "apply the single best deal". The order time is passed in as an argument, so a Tuesday deal can be tested on any day. The code here does not implement deals.
4. **A price change during an order:** Tie each quote to a price version and an expiry time. Honor the quote until it expires, and then ask the customer to accept a new one. Publish a new version as a whole and never edit an old one, so no order mixes two sets of prices.
5. **Reporting an invalid size:** The task asks for `None`, so I return it. Its weakness is that a caller can forget the check, and the failure then appears later in other code. It also cannot say what was wrong. In the larger version I raise `ValueError` with the bad name, and an API would turn that into a 400 response.

**Pitfalls:**

- Stopping when the function works. The source says that the follow-ups decide this round.
- Testing the result with `if not price`. A free pizza would cost 0 and look invalid, so use `if price is None`.
- Accepting a string for the toppings. `len("ham")` is 3, so the price would be wrong without any error.
- Accepting text for the crust flag. The string `"no"` counts as true in Python.
- Using Python's `round` for money. It sends exact halves to the even neighbor, so `round(0.5)` is 0.
- Rounding tax per pizza in one place and per order in another. The two totals can differ by a cent.
- Building classes and services before anyone asks. Write the short function first, and then discuss growth.

**Practice plan:** The source suggests finishing the function in less than 5 minutes and then running the three examples. Prepare an answer of about two minutes on taking it to production. For the service question, begin with the simplest design that works today, and then name the conditions that would justify a split.

**How to say it in the interview:**

1. "I will confirm the rules first. Size names match exactly, and each topping in the list is charged."
2. "I keep the prices in named constants, check the size, and then add three numbers."
3. "I will run the three examples, then an empty topping list and an unknown size."
4. "For a real shop I would first separate pricing from the screen and switch to integer cents. Then I would move the prices into checked, versioned data."
5. "I would keep pricing as a module for now. I would split it into a service when several clients or teams need to share it, and the function boundary makes that move easy."
6. "The first thing I would test is money. That means rounding, tax on the whole order, and old receipts after a price change."
