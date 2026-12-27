# s092 solution: Online shopping class design with order status transitions

**Clarifying questions:**

- Which statuses exist, and which moves are legal? When can a customer still cancel?
- Does an order hold stock when it is placed, or only when it is paid?
- If one product is short, should the whole order fail, or should the rest go through?
- Can a customer retry after a declined payment? Which payment methods come first?
- Is the cart part of the task, and do we need discounts or tax? I propose to leave them out.
- Do several threads call the shop, and should I plan for several servers later?

**Brute force:** One `Shop` class holds a list of orders and a status string on each order. Every method starts with its own chain of `if` checks. To find the available units, it scans all $n$ orders and subtracts what they hold, so each stock check costs $O(n)$. The logic can be correct, and the randomized test uses the same recount as its reference. The design is weak because the status rules are spread over many methods. A new payment type also means editing the shop.

**Optimal approach:** The key insight is that each fact needs one owner, and each action needs one safe order of steps.

| Class | What it owns | Why it is separate |
|---|---|---|
| `Catalog` | current prices | marketing changes prices, and the warehouse does not |
| `Inventory` | units on hand and units held | it alone protects the rule $0 \le \text{held} \le \text{on hand}$ |
| `PaymentMethod` | the contract for charge and refund | the shop depends on this contract and never on a concrete card |
| `next_status` | the legal moves | the rules sit in one table that can be read and tested as data |
| `_Order` | lines, fixed prices, status, history | only the service can change it |
| `ShoppingService` | the workflow | it connects the parts and contains no payment or stock rules |

1. The status rules are a dictionary from (status, event) to the next status. A missing pair is an illegal move, so a new status is refused by default until someone adds its moves.
2. `Inventory` keeps two counts for each product, and available units are the difference. `hold` checks every product before it changes any count, so a failure needs no undo.
3. Every action in the service uses the same order. It checks the status, moves the money, and then records the stock change and the new status. The payment call can fail for outside reasons, so it comes before the changes that would need an undo.
4. An order copies its prices when it is placed. Callers receive a frozen `OrderView`, so nobody outside can edit a status.

I use composition almost everywhere. Inheritance appears for payment methods and state objects, where the subclasses share a contract and the caller treats them alike. I do not create `PaidOrder` and `ShippedOrder` subclasses, because an object cannot change its class cleanly during its life.

**Why it is optimal:** Let $k$ be the number of distinct products in an order. Placing an order must read all $k$ quantities, because an unread quantity could be the one that is too large. This gives a lower bound of $\Omega(k)$ time, and the code uses $O(k)$ expected time. A status move changes one record in $O(1)$ time, apart from the $k$ stock counts that `ship`, `cancel` and `return_order` must update.

The design also keeps three facts true after every call:

- For each product, the held units equal the sum over PENDING and PAID orders. Units are held only in `place_order`, and each move out of those two statuses to SHIPPED or CANCELLED ends the hold once.
- An order is charged at most once. `pay` checks the status first, and only a PENDING order passes.
- An order is refunded at most once. Only a PAID or DELIVERED order can be refunded, and both moves lead to a final status.

**Complexity:**

- `place_order`, `ship`, `cancel` and `return_order` take $O(k)$ expected time. The expiry work inside `place_order` and `pay` is extra, as described below.
- `next_status`, `available` and `price` take $O(1)$ expected time. `pay` and `deliver` do $O(1)$ work plus the copy of the short history into the view.
- `expire_unpaid` looks at each order at most once over the whole run, plus one check per call. Orders enter the queue in time order, so the scan stops at the first one that is young enough. The total cost over $n$ orders is $O(n)$ plus the stock updates.
- The memory is $O(L)$, where $L$ is the total number of order lines. The bounds treat arithmetic on the integers as constant time.

**Variants:**

- **Table or state objects:** The code has both, and a test checks that they agree on all 30 pairs of status and event. The table is shorter, it can be printed for a product manager, and the status is easy to store in a database. I choose it here. State objects are better when each status has real behavior of its own, such as different timeouts or different screens. The service would then ask the state object to do the work. The cost is one class per status, and the full picture is spread over six classes.
- **Spoken version:** These are answers to practice. Say the first two sentences of each one, and keep the rest for a follow-up question.
  - *Abstract class against interface:* An interface states what a type can do and holds no object state. An abstract class can also share fields and code, and in Java or C# a class can extend only one. `PaymentMethod` plays the interface role here, and `_RecordedPayment` is the abstract class that shares the receipt code.
  - *Polymorphism:* The caller uses the base type, and the object's real type decides which method runs. The service calls `method.charge(...)` and never asks which kind of payment it has.
  - *Memory layout and vtable cost:* A typical C++ compiler gives each class with virtual functions one table of function pointers, and each object holds one hidden pointer to it. That is 8 bytes per object with single inheritance on a 64-bit system. A virtual call adds a couple of loads and an indirect jump, and the larger cost is often that the compiler cannot inline it. Python looks the name up in dictionaries at run time instead.
  - *Idempotency:* Doing the same request twice has the same effect as doing it once. The server gets this by storing a request key with the first result. It does not promise that the network delivers a message only once.

**Follow-ups:**

1. **A new requirement during the round:** I first name the class that owns the change. A new payment type is one new subclass, and the shop stays the same. A new status is one enum value and a few table entries, plus one service method if it has side effects. If a request touches many classes, I say that the boundary is wrong and move it.
2. **From classes to a system design:**
   - The classes become an order service, an inventory service, a payment service and a catalog service. Each one owns its data, just as each class does now.
   - The lock no longer works across servers. Stock changes become one conditional update, such as "add 2 to held where on hand minus held is at least 2". If no row changes, the order fails. A status change uses the same idea and updates the row only if the old status still matches.
   - One transaction cannot cover all services, so the order runs as a saga. A saga is a chain of local steps, and each step has an undo step. For example, a failed payment is followed by a release of the held units.
   - The order service writes its status change and an outgoing event in one local transaction, which is the outbox pattern. Other services may receive an event twice, so they skip event ids that they have seen.
   - A very popular product makes one hot row. I would split its stock into several rows, or queue the requests for that product. I would cache catalog reads, because browsing is far more common than buying.
3. **Expiry of unpaid orders:** `hold_seconds` sets the limit, and overdue orders are cancelled through the normal `cancel` path. This keeps the stock rule in one place. `place_order` runs the expiry first, so an abandoned order cannot block a real buyer. `pay` does the same, so a late customer is refused before any charge. On several servers, a scheduled job would do this with the same conditional update.
4. **The same order sent twice:** The client creates a `request_id` and reuses it on each retry. The service stores it with the customer, the items and the order id. A match returns the existing order in its current status. Different content under the same id is a client bug, so the service raises an error. In a database, a unique index on the id closes the race between two copies.
5. **The payment result is unknown:** A timeout is not a decline, so the shop must not guess. The order id serves as the idempotency key, and a retry with the same method returns the first receipt. I would add a status such as PAYMENT_PENDING and save it before the call. A background job then asks the provider for the result and moves the order forward or back. The customer must not switch to another method while the status is unknown, because that could charge twice.
6. **Notices and several parcels:** For notices, the service would publish an event after the status change, and an email class would listen. A failed email must not undo a paid order. For several parcels, the status belongs to each shipment. I would add a `Shipment` class with its own lines and status, and the order status would be computed from its shipments.

**Pitfalls:**

- Charging before the status check takes money twice when a customer double-clicks. The test counts the calls to the payment method.
- Holding products one by one, without a full check first, leaves units stuck after a partial failure.
- Changing the status or the stock before the refund leaves a cancelled order with no refund when the provider is down.
- Returning the live order object lets any caller write to `order.status` and skip the rules.
- Reading the price from the catalog at payment time charges a price that the customer never saw.
- Floats for money cause rounding errors, so all amounts are whole cents.
- The code holds one lock during the payment call. This is simple and safe in memory, but a slow provider would block every customer. The PAYMENT_PENDING status in follow-up 5 removes this problem, because the lock is then released before the call.
- A deep class tree such as `DigitalProduct` under `Product` adds names without behavior. I add a subclass only when it changes what a method does.

**Advice from the source:**

- **Code:** The interviewer grades running code, and Senior and Principal loops are no exception.
- **Weak answers:** They build class trees that copy reality, leave shared data without an owner, or skip the interfaces.
- **Principal level:** The interviewer may sound pleased although the code has small bugs. Explain the design, the invariants and the test plan without being asked.
- **Boundaries:** This prompt did turn into a system design talk, so each class should be a believable service. The model should also stay small enough to code quickly.
- **Language:** The source finds Java, Kotlin, C# and TypeScript easier for this round than Python or Go.
- **Practice:** Rehearse abstract class against interface in your own language, and keep state objects with a `transition()` method ready.
- **Gap:** The source also names a six-step framework, but its steps were not available, so they are not recorded here.

**How to say it in the interview:**

1. "I will cover catalog, inventory, payment and orders, and I will leave out the cart and discounts. May I first agree on the statuses with you?" I then draw the six statuses and the six arrows.
2. "Each class owns one kind of fact. The service joins them and depends on a payment contract, so a new way to pay does not change it."
3. "I start with the status table, because it is short and the whole design depends on it. Any pair that is not in the table is refused."
4. "Now I write the inventory with an all-or-nothing hold, and then `place_order` and `pay`. Every action checks the status, moves the money, and then records the result."
5. "My tests cover every status and event pair, a short product in a mixed order, a declined payment, a failed refund and two threads that want the last unit."
6. "For many servers, these classes become services. The lock becomes a conditional update, and the workflow becomes a saga with a request id on each step."
