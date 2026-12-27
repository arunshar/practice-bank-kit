# d019 solution: Validate a cart

**Clarifying questions:**

1. Do you want a boolean or a list of errors? I would suggest a list of `{item_id, code, message}`, because the customer needs to know what to fix.
2. Should I report every problem or stop at the first one? This solution reports all of them.
3. Are repeated lines for one item added together before the limits apply? This solution adds them.
4. Is an empty cart an error? This solution says that it is.
5. Are the minimum and maximum inclusive, and can an item have no maximum? This solution says yes to both.
6. Does the item data come with the cart or from a service? If it is a service, what should happen when it is down?

Say your choice with each question. The interviewer then only has to correct you, and you keep the pace.

**Brute force:** For each line, call the catalog for its item and scan the whole cart to add up that item's quantity. With $n$ lines, this takes $O(n^2)$ time and $n$ service calls. The calls hurt first in practice, because each one is a network round trip. The randomized test uses the scan as its reference.

**Optimal approach:** Split the work into three steps.

1. Group the lines by item ID in a dictionary. It keeps the order of first appearance.
2. Load the data for all distinct IDs in one call.
3. For each item, run a list of small checks on the item data and the total quantity, and collect the errors.

The key insight is that the limits belong to an item and not to a line. Two lines of 3 burgers each pass a maximum of 5, but the order holds 6. After grouping, each check is a function of one item and one number. It needs no loop and no service, so it is easy to test.

One rule must run before the sum. A line of 3 and a line of -1 add up to 2, which looks fine. The code therefore tests each line's quantity, and it uses the total only when every line is good.

The limit checks sit in one tuple. A new rule is a new function and one more entry, and the loop does not change. I would not build classes, a registry or a configuration format in a 60-minute round. If the interviewer prefers rule objects, each function becomes a class with one method.

Trace for `[(burger, 3), (soda, 1), (burger, 3)]`:

| Item | Quantities | Total | Limits | Error |
|---|---|---|---|---|
| burger | 3, 3 | 6 | 1 to 5, stock 10 | `ABOVE_MAXIMUM` |
| soda | 1 | 1 | from 1, stock 3 | none |

**Why it is optimal:** A correct method must read all $n$ lines of a valid cart. If it skipped one, that line could hold a quantity of 0, and the method would give the same wrong answer. This gives a lower bound of $\Omega(n)$. The grouping matches it in expected time. A nonempty cart also needs at least one service call when the data lives only in the service, and this solution makes exactly one.

**Complexity:** Let $n$ be the number of lines, $d$ the number of distinct items and $r$ the number of limit checks. The time is $O(n + d \cdot r)$ in expectation, because dictionaries have expected constant-time access. With a fixed set of constant-time checks this is $O(n)$. The space is $O(n)$, because the code keeps the quantities of each item. Keeping a running total and one flag per item would reduce this to $O(d)$. The list is easier to read, and it is small for a real cart.

**Variants:**

*Boolean answer.* `is_orderable_cart` returns `check_cart(...).is_valid`. It could stop at the first error, but the worst case stays the same. Reusing the full check means that the two answers can never disagree.

*Extra checks.* The caller's functions are added after the standard tuple. They have the same signature as the standard checks, so the loop treats them the same way. They run only when the item is known and every quantity is good, so their authors need no defensive code for those cases. They also run for an unavailable item, just as the minimum and maximum checks do.

**Follow-ups:**

1. *The catalog is down.* Checkout fails closed, which means that an unchecked cart is never called valid. The customer sees one message that asks them to try again, and the cart is kept. The result has `retryable` set to true, so the client can show a retry button and an API can answer 503. The log names the failed dependency and the number of items, and it leaves out the cart contents. I would also add a short timeout, a metric and perhaps one quick retry with jitter inside the catalog client. On the cart page, which commits nothing, showing slightly old data with a warning is a fair choice. The final checkout must not do that.
2. *Data ownership.* The catalog owns the minimum and maximum. The inventory service owns the stock, which changes much faster. The cart owns only IDs and quantities. The server must never trust limits or stock sent by the client. `CartValidator` does the loading, and `check_cart` works on plain data. If the two services are separate, an adapter calls both at the same time and builds the `ItemInfo` values.
3. *Showing errors.* The code is for programs and the message is for people. The client puts each error next to its item and shows errors with no item at the top. It can translate from the code. For translation I would add fields such as `limit`, so that no program has to read a number out of the message. An invalid cart is a normal answer, so I return it and raise no exception.
4. *The last item is sold.* The check only says that the cart was fine when the data was read. It reserves nothing. Order placement must check again in the same step that takes the stock, for example with `UPDATE inventory SET stock = stock - :q WHERE item_id = :id AND stock >= :q`. If no row changes, the order fails with `INSUFFICIENT_STOCK`. An order with several items does this in one transaction, or it uses short holds that expire.
5. *Rules with more context.* I would pass one context object with the store, the current time and the customer to each check. The time is an input, so tests stay repeatable. Rules about the whole cart, such as a minimum order value, become a second list of functions that take the grouped cart. Limits that merchants change often should be data in the catalog. Code is for new kinds of rule.
6. *Items sold by weight.* I would keep integers and use a small unit such as grams, with the unit stored on the item. The checks then stay the same, and they avoid float comparisons at the limits. The rule "at least 1" becomes "at least one step", and a new check tests that the quantity is a multiple of the step.

**Pitfalls:**

- Checking the maximum on each line lets a customer pass the limit with two lines.
- Checking only the sum hides a negative line.
- Treating an unknown item and a failed service as the same thing is wrong. The first is final, and the second can be retried.
- Catching every exception from the service hides real bugs. This code catches one named exception, so the real client must turn timeouts and connection errors into it.
- `True` is an `int` in Python, so a type check must exclude `bool`.
- An item with a minimum of 5 and a stock of 2 cannot be ordered in any quantity. A request for 3 gets both errors here. Reporting only the first would send the customer to 5 and then to a second error.
- `ItemInfo` rejects a maximum under the minimum. In production, one bad record should make that one item unavailable and raise an alert. It should not break every cart that holds the item.

**How to say it in the interview:**

1. "The prompt is open, so let me agree on the rules first." Ask about the output, repeated lines, the empty cart and the exact limits, and offer a default for each.
2. "I will return every error with an item ID, a code and a message. The code is for the client, and the message is for the customer."
3. "I will keep loading separate from checking. The checks get plain data, so I can test them with no mock."
4. Write the data types, the grouping and the three limit checks. Then run the valid cart and the cart with repeated burgers.
5. Add a table of cases and read it aloud: empty, zero, negative, unknown, sold out, one step on each side of every limit, and several errors at once.
6. Close with failure: "If the catalog is down I fail closed, return a retryable error and log the dependency. This check reserves nothing, so placing the order must check the stock again."

**Practice:** The source suggests a drill of 25 minutes. Write the small set of rules from a blank file, and cover the edge cases with a table of tests.
