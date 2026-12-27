# s091 solution: Vending machine class design

**Clarifying questions:**

- Does the machine take coins only, or cards too? I start with coins and keep payment behind an interface.
- What happens when the machine cannot give exact change? I refuse the sale and keep the customer's balance.
- Does cancel return the same coins? I return exactly the inserted coins.
- Can the motor fail? I assume that it can, so it reports whether an item dropped.
- Does the balance carry over to a second purchase? I return all change after each sale.
- Do we need several customers at once? One keypad serves one customer, so I leave locks for a follow-up.

**Brute force:** One `VendingMachine` class holds every field, with flags such as `has_money` and `is_dispensing`. Each method starts with a chain of `if` tests. This works for the first version. With $k$ flags there are $2^k$ combinations, and most of them have no meaning. Every new requirement also edits every method. For change, the direct method tries every count of every coin, which costs $\prod_i (c_i + 1)$ combinations for coin counts $c_i$.

**Optimal approach:** The key insight is that a sale has two halves. The first half may refuse and changes nothing. The second half changes things and cannot refuse. The motor sits between them.

1. **Give each piece of data one owner.** `_Inventory` owns the stock. `_CoinBox` owns the machine's coins. `_CashPayment` owns the customer's coins until the sale completes. The machine only coordinates them.
2. **Put interfaces where the outside world begins.** `Dispenser` hides the motor and `CardGateway` hides the card network. Tests pass in fakes.
3. **Give payment three steps.** `prepare(price)` secures the money or refuses. `commit()` keeps it and returns change. `rollback()` gives everything back.
4. **Write each state as an object.** The base class `_Mode` refuses every request, and each state overrides only what it allows. Each state lists its legal exits, and `_transition()` checks that list.
5. **Keep one sale routine.** `_sell` checks the stock, prepares the payment, moves to `DISPENSING` and runs the motor. Then it either commits or rolls back.

The class sketch is:

```text
VendingMachine
  has one  _Inventory      slot -> product, count
  has one  _CoinBox        value -> count
  has one  _Mode           _Idle | _HasMoney | _Dispensing | _OutOfService
  uses     Dispenser       (interface)
  uses     CardGateway     (interface, optional)
  uses     _Payment        _CashPayment | _CardPayment
```

Inheritance is one level deep, and I use it only where several classes answer the same call. Everything else is composition.

**Making change:** The machine holds a limited number of each coin, so taking the largest coin first can fail. For 30 cents from one 25 and three 10s, that method takes the 25 and gets stuck, while three 10s work. I use dynamic programming. Let $B_i(t)$ be the fewest coins that total $t$ with the $i$ smallest values. Then

$$B_i(t) = \min_{0 \le k \le c_i,\; k v_i \le t} \bigl( B_{i-1}(t - k v_i) + k \bigr).$$

The code groups the coins of one value into bundles of 1, 2, 4 and so on, plus a remainder. Those bundles can form every count from 0 to $c_i$, so each bundle is simply used or not used. A walk back from the largest value picks the highest count that keeps the total minimal, and this gives the stated tie rule. I reused the bundle table from entry a102 of the Amazon bank, and I added the walk back that finds the actual coins.

**Why it is optimal:** The table is correct by induction on $i$. An optimal group uses some count $k$ of the value $v_i$. The rest of the group must be optimal for $t - k v_i$ with the smaller values, because a better rest would improve the whole group. On speed, exact change from limited coins contains the subset sum problem, which is the case where every count is 1. So no method is polynomial in the number of digits of the amount unless P equals NP. A table over the amount is a reasonable choice, because change is a small number of cents. I do not claim that its running time is the best possible.

**Complexity:** Let $D$ be the number of coin values, $A$ the change in cents and $c_i$ the count of coin $i$.

- `insert`, `stock` and `state` take $O(1)$ time. `balance`, `cancel` and `coins` take $O(D)$ time.
- `make_change` takes $O(D \log D + A \sum_i \log(c_i + 2) + \sum_i c_i)$ time and $O(D A)$ memory.
- `select` costs one `make_change`, plus the motor.
- If every coin value is a multiple of 5, dividing all amounts by 5 makes the table five times smaller. The code skips this step.

**Variants:**

- **Variant A, card payment:** `_CardPayment` implements the same three steps. `prepare` places a hold on the card, `commit` captures it and `rollback` voids it. `_sell` does not change. The rest of the change is a `pay_by_card` method that only `_Idle` allows.
- **Variant B, service mode:** The `_OutOfService` state allows `restock`, `load_coins` and `end_service`. A motor fault leads to the same state, so a technician must look at the machine before it sells again.

**Follow-ups:**

1. **A new requirement:** First I name the class that should absorb it. A new way to pay is a new `_Payment` class. New hardware is a new `Dispenser`. A new phase, such as an age check, is a new state and an entry in the exits of its neighbors. A discount is a small `PriceRule` object that `_sell` asks for the price. If the requirement needs edits in many classes, I say so and move the boundary.
2. **System design:** The machine keeps selling cash items without a network, so it stays the owner of its own stock and coins. It writes each event to a local log and sends the log to a cloud service when it can. Each event has a machine id and a sequence number, so the service ignores repeats. The class boundaries become service boundaries: telemetry and inventory, payments, and a catalog with prices. The inventory service plans restock trips and raises alerts for faults and low coins. Prices flow down with a version number, and the machine applies them only in `IDLE`.
3. **State objects or an enum:** With state objects, one class shows everything that one state allows, and a request that nobody thought about is refused. An enum with a switch is shorter and fits a machine with three states and two requests. The switch spreads each state over all methods, so it gets harder to check as states are added. I keep a public `State` enum for display and logging, and I keep the behavior in the objects.
4. **Invariants and tests:** The stock of a slot never goes below 0. The coins put in equal the coins kept plus the coins given back. The state is `HAS_MONEY` exactly when the balance is above 0 and no sale is running. A refused request changes nothing. My tests replay random sessions against a small separate model and compare the stock, coins, balance and state after every step. They also call every request in every state.
5. **Threads:** One lock around each public method protects the fields. The motor may take seconds, so I would not hold the lock while it runs. I would move to `DISPENSING` under the lock, release the lock, run the motor, and take the lock again to finish. Other calls then see `DISPENSING` and get `WrongState` at once. The present code has no lock and is not safe for threads.
6. **A network failure during capture:** The item has already dropped, so the sale must stand. The code moves to `IDLE` and records the stock before it calls `capture`, so an error reaches the caller but does not block the machine. In production I would save the token to disk before the motor runs and retry the capture later. The retry carries the same idempotency key, so the bank charges the card once. If `void` fails, the same retry queue handles it, and an unused hold normally expires.

**Pitfalls:**

- Adding inserted coins to the coin box too early mixes two owners. A cancel might then return different coins.
- Reducing the stock before the motor reports success loses an item on every jam.
- Taking the largest coin first is wrong when coins are limited.
- Checking for change after the item drops leaves no fair way to refuse.
- Floating-point dollars cause rounding errors, so I use whole cents.
- A deep product tree, such as `Snack` under `Food` under `Item`, adds classes with no new behavior.
- Python has no `interface` keyword. An abstract base class plays that role, and it rejects a subclass that lacks a method when you create the object.
- `True` is an `int` in Python, so number checks must reject it.

**Advice from the source:**

- **Code:** Working code is part of the grade, and this also holds in Senior and Principal loops.
- **Weak answers:** They mirror the real world in a deep class tree, let several classes change the same data, or name only concrete classes.
- **Principal level:** A friendly interviewer is not proof that the code is right. Say the design, the invariants and the test plan yourself.
- **Room for the next step:** Draw class boundaries where a service could later be split off, and keep the model small enough to code against.
- **Language:** The source finds Java, Kotlin, C# and TypeScript easier for this round than Python or Go.
- **Practice:** Write this class skeleton in 20 minutes, and keep state objects with a `transition()` method ready.
- **Gap:** The source also names a six-step framework, but its steps were not available, so they are not recorded here.

**How to say it in the interview:**

1. "I will confirm the rules for change, refunds and motor faults, and then list the four states and what each one allows."
2. "Stock, machine coins and customer coins each get one owner. The motor and the card network sit behind interfaces."
3. "A sale prepares the payment, runs the motor, and then commits or rolls back. Nothing can refuse after the motor starts."
4. "I will code the state objects and the sale routine first, because they hold the design. Then I will write the change function."
5. "Coins are limited, so largest-first can fail. Here is a small example, and here is the table that fixes it."
6. "These are my invariants, and this is how I would test them. A card payment is one new payment class and one new request."
