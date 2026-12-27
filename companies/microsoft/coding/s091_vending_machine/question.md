# s091: Vending machine class design

**Kind:** coding (object-oriented design) | **Topic:** arrays, hashing and prefix sums | **Roles:** Software Engineer | **Level:** untagged for this system (the family also covers an SDE loop, Azure IC4, and Senior or Principal loops) | **Round:** onsite coding and phone screen, 45 minutes | **Reported month:** Nov 2026 | **Difficulty:** medium | **Mentions:** 1

**Source:** a reported Microsoft interview (Nov 2026). Only a one-line summary of this system was available. It says that the machine has payment, inventory and state transitions. The source covers a family of object-oriented design prompts, and its 6 related discussions are not split by system. The interface, the examples, the limits and the variants below are mine.

## Problem

Design the classes for a small vending machine, and write enough code to run them. The interviewer expects working code as well as a diagram.

The machine has three concerns:

- **Payment:** A customer inserts coins. The machine sells an item when the coins cover the price, and it returns the change. A customer can also cancel and get the coins back.
- **Inventory:** Each slot holds one product and a number of items.
- **State transitions:** The machine is in one state at a time, and each state allows only some requests.

All money is in whole cents. A group of coins is a mapping from coin value to count, such as `{25: 2, 10: 1}`.

Implement this interface:

- `Product(name, price)` describes an item.
- `Dispenser` is an interface for the motor. `release(slot)` returns `True` only if an item dropped.
- `VendingMachine(slots, coins, dispenser)` builds a machine. `slots` maps a slot code to `(product, number of items)`. `coins` maps each accepted coin value to the number that the machine holds at the start.
- `insert(coin)` accepts one coin.
- `select(slot)` sells one item and returns `Receipt(slot, product, change)`.
- `cancel()` returns the customer's coins.
- `state`, `balance`, `stock(slot)` and `coins()` report the current situation. `coins()` leaves out the current customer's coins.
- `make_change(amount, available)` returns the smallest group of the available coins that adds up to the amount, or `None` when no group does.

The states and the requests that each one allows are:

| State | Allowed customer requests | Next state |
|---|---|---|
| `IDLE` | `insert`, `cancel` (returns nothing) | `HAS_MONEY` after `insert` |
| `HAS_MONEY` | `insert`, `select`, `cancel` | `IDLE` after a sale or a cancel |
| `DISPENSING` | none | `IDLE` after a drop, `OUT_OF_SERVICE` after a fault |
| `OUT_OF_SERVICE` | none | `IDLE` after `end_service` (Variant B) |

A request that the state does not allow raises `WrongState`. `select` can also raise `SoldOut`, `InsufficientFunds`, `CannotMakeChange` or `DispenseFailed`.

The interviewer judges these points, according to the source:

- where the boundaries between classes, interfaces and abstract classes sit
- when you choose inheritance and when you choose composition
- whether each class has one job and depends on interfaces, without a recital of principle names
- how you encode the state machine
- how well the design takes a new requirement in the middle of the round

## Examples

The source shows no example. I wrote all of these.

Examples 1 to 3 and Example 5 each start with this machine: `A1` is Cola at 150 with 1 item, `A2` is Chips at 125 with 2 items, `B1` is Gum at 30 with 0 items, and the coins are `{100: 2, 25: 4, 10: 5, 5: 2}`.

**Example 1, a sale with change:**

```text
insert(100), insert(100)   balance is 200, state is HAS_MONEY
select("A1")            -> Receipt("A1", Product("Cola", 150), {25: 2})
state is IDLE, stock("A1") is 0, coins() is {100: 4, 25: 2, 10: 5, 5: 2}
```

**Example 2, refusals that keep the money (continues Example 1):**

```text
insert(100)
select("A1")            -> raises SoldOut
select("A2")            -> raises InsufficientFunds with missing = 25
insert(25)
select("A2")            -> Receipt("A2", Product("Chips", 125), {})
```

**Example 3, cancel:**

```text
insert(25), insert(10), insert(25)
cancel()                -> {25: 2, 10: 1}
```

**Example 4, change from few coins:** The machine holds `{100: 0, 25: 1, 10: 3}`, and the customer inserts 100.

```text
price 70: select("C1")  -> change is {10: 3}
price 60: select("C1")  -> raises CannotMakeChange, and the balance stays 100
```

**Example 5, the motor fails:**

```text
insert(100), insert(100), and release("A1") returns False
select("A1")            -> raises DispenseFailed with refund = {100: 2}
state is OUT_OF_SERVICE, stock("A1") is still 1
```

## Constraints

The source gives no limits. These are mine.

- There are at most 100 slots and 10 accepted coin values.
- Change is at most 10,000 cents.
- Prices are at least 1 cent. Counts are at least 0.
- One customer uses the machine at a time.

## Variants

The source shows no variant of this system. The same source describes a spoken round on language fundamentals, and s133 holds it. I added two code variants that match likely new requirements.

**Variant A (mine), card payment:** `VendingMachine` takes an optional fourth argument, a `CardGateway` with `authorize(card_id, cents)`, `capture(token)` and `void(token)`. Implement `pay_by_card(slot, card_id)`. It is allowed only in `IDLE`, and it returns a receipt with no change. A refused card raises `PaymentDeclined`. The customer must not pay when the item does not drop.

**Variant B (mine), service mode:** Implement `begin_service()` (only from `IDLE`), `end_service()`, `restock(slot, count)` and `load_coins(coins)`. The last three work only in `OUT_OF_SERVICE`.

## Follow-ups

1. **From the source:** The interviewer adds a new requirement during the round. How does your design take it without edits all over the code?
2. **From the source:** The prompt turns into system design. How would you run a large fleet of these machines?
3. **From the source's grading list:** Would you write the states as objects, or as an enum with a switch? Why?
4. **Mine:** What must stay true after every request, and how would you test it?
5. **Mine:** What changes when two threads call the machine at the same time?
6. **Mine:** The network fails while the machine collects a card payment. What happens?

## Assumptions

- **Change rule:** The change uses the fewest coins possible. Among equally small groups, the one with more coins of the largest value wins, then of the next largest value, and so on.
- **Change source:** The coins that the customer just inserted may be part of the change.
- **No exact change:** The sale is refused, and the customer keeps the balance. The customer can add coins, choose another item or cancel.
- **Refund rule:** `cancel` returns exactly the coins that were inserted, with the same values and counts.
- **Exact price:** A balance equal to the price is enough, and the change is `{}`.
- **After a sale:** All change is returned at once, so the balance is 0 and the state is `IDLE`.
- **Order of checks:** `select` checks the state first, then the slot code, the stock, the balance and the change. The first failed check decides the error.
- **Cancel with no money:** In `IDLE`, `cancel` returns `{}` and changes nothing.
- **Motor fault:** Any result other than `True`, or an exception from the motor, counts as a fault. The customer gets a full refund, the stock does not change, and the machine goes out of service.
- **Invalid values:** An unknown slot, a coin value that is not accepted, an empty name and a number out of range raise `ValueError`. A `bool` is not accepted as a number.
- **Failed requests:** A request that raises any error other than `DispenseFailed` leaves the stock, coins, balance and state unchanged. An error from `capture` or `void` is the other exception, and Follow-up 6 covers it.
- **Card order:** The slot and the stock are checked before the card is contacted.
- **Batches:** `load_coins` adds nothing when any entry is invalid. A count of 0 is valid there, and `restock` needs a count of at least 1.
