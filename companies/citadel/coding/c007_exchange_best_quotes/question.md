# c007: Best bid and ask per exchange and across all exchanges

- **Kind:** coding
- **Topic:** heaps, top-k, intervals and sweep line
- **Roles:** SWE at Citadel Securities, and SWE intern for one variant
- **Level:** not stated for the main version, intern for the variant
- **Round:** phone screen of 40 minutes, and a second round for interns
- **Difficulty:** medium
- **Reported month:** Sep 2026
- **Mentions:** 2 (the listing shows 2 related discussions, and the trend guide counts 1 in its own window)
- **Source:** a reported Citadel interview (Sep 2026)

## Problem

The same stock can trade on many exchanges at once. Each exchange has its own resting orders. A **bid** is an offer to buy, and an **ask** is an offer to sell.

You receive a list of orders, `data = [(exchange_id, price, quantity, order_type), ...]`. The last field is `"bid"` or `"ask"`. Write a class that takes this list and answers two queries:

- `get_exchange_bbo(exchange_id)` returns `(best_bid, best_ask)` for one exchange. The best bid is the highest price that someone on that exchange will pay. The best ask is the lowest price at which someone there will sell.
- `get_nbbo()` returns `(best_bid, best_ask)` over every exchange seen so far. The two prices can come from different exchanges.

Orders on the same exchange, side and price add up to one total quantity. The interviewer hints that updates and queries both arrive at a high rate, but gives no numbers. You are expected to ask about that before you choose a design. You are also expected to talk while you think, because long silences are reportedly not welcome.

The class in this bank is named `MultiExchangeBook`. The practice tests also cover its `add`, `set_level` and `get_quantity` methods. `add` comes from the intern version, and the other two are additions of this bank. The Variants section describes them, and the rules below apply to all of them.

- `add(exchange, price, quantity, side)` changes the total at one price by `quantity`. A negative quantity takes shares away.
- `set_level(exchange, price, quantity, side)` replaces the total at one price with `quantity`.
- `get_quantity(exchange, price, side)` returns the current total at one price, or 0 when nothing rests there.
- A price whose total is zero is not a quote, so no query may report it.
- A side with no quote is reported as `None`.

## Examples

The source shows only the shape of the input tuple. It gives no worked example, so every example here was written for this bank. Prices are whole cents.

**Example 1:** a list of orders on two exchanges

```text
data = [("NYSE",   10000, 200, "bid"),
        ("NYSE",   10003, 100, "ask"),
        ("NASDAQ", 10001, 300, "bid"),
        ("NASDAQ", 10004, 500, "ask"),
        ("NYSE",    9999, 700, "bid")]

get_exchange_bbo("NYSE")   -> (10000, 10003)
get_exchange_bbo("NASDAQ") -> (10001, 10004)
get_nbbo()                 -> (10001, 10003)
```

The overall bid comes from NASDAQ, and the overall ask comes from NYSE.

**Example 2:** a level that empties, continuing from Example 1

```text
add("NASDAQ", 10001, -300, "bid")
get_exchange_bbo("NASDAQ") -> (None, 10004)
get_nbbo()                 -> (10000, 10003)
```

**Example 3:** a level that only shrinks, on a new object

```text
add("ARCA", 500, 40, "ask")
add("ARCA", 500, 60, "ask")
add("ARCA", 500, -70, "ask")
get_quantity("ARCA", 500, "ask") -> 30
get_exchange_bbo("ARCA")         -> (None, 500)
```

**Example 4:** no orders

```text
data = []
get_exchange_bbo("NYSE") -> (None, None)
get_nbbo()               -> (None, None)
```

## Constraints

The source states no limits. These are the choices of this bank.

- The feed can hold up to 200,000 updates over up to 50 exchanges, and one side can hold many thousands of prices.
- Queries are as frequent as updates, so neither query should walk through every price.
- `exchange_id` is a non-empty string, and `price` is a positive integer number of cents.
- `quantity` is an integer. It can be negative in `add` and in the input list, but not in `set_level`.
- An invalid argument raises `ValueError`, and the failed call changes nothing.

## Variants

1. **Intern second round (source):** Orders arrive one at a time through `add(exchange, price, quantity, side)`. Keep the total quantity current for each exchange, side and price. A price with zero quantity is no longer an active quote. Both queries stay the same, and the overall answer must not keep an old best price of an exchange after that exchange changes.
2. **Replacement feed (this bank):** Some feeds send the new total at a price and not the change. Support this with `set_level`, where a quantity of zero removes the price. The source raises the difference between adding and replacing as a point to clarify, and does not ask for this method.

## Follow-ups

The first three come from the source. The rest were written for this bank.

1. What must happen when the quantity at a price reaches zero, and what goes wrong if you skip it? This is reported as the most common follow-up.
2. What does NBBO mean in US equity markets?
3. How does your design change when updates and queries are both very frequent?
4. The prompt does not separate a new order, a replacement and a cancellation. How would you support all three?
5. What should the class do when the overall best bid is equal to or above the overall best ask?
6. One exchange loses its connection. How do you take its quotes out of the overall answer?

## Assumptions

- **Meaning of a tuple:** Each tuple adds its quantity to the total at that exchange, side and price. The source suggests this simple model and asks the candidate to say it aloud.
- **Taking shares away:** A negative quantity reduces the total. The source says that quantities can fall to zero, but it does not say how a reduction is sent.
- **Removing too much:** A reduction below zero raises `ValueError` and leaves the total as it was.
- **Quantity of zero:** `add` with zero changes nothing and creates no quote. `set_level` with zero removes the price, and it does nothing when the price is absent.
- **Empty side:** The missing price is `None`. The other side is still reported.
- **Unknown exchange:** `get_exchange_bbo` returns `(None, None)` for a valid name that has not been seen, and `get_quantity` returns 0.
- **Ties:** Two exchanges can show the same best price. The queries return prices only, so no tie rule is needed. The price stays the overall best until the last exchange leaves it.
- **Touching prices:** The best bid may equal the best ask or be higher. The class reports what rests and does not match orders, on one exchange or across them.
- **Price type:** Prices are whole cents, so two equal prices compare as equal. Floats and booleans are rejected.
- **Names:** Exchange names are case-sensitive. The side must be exactly `"bid"` or `"ask"`.
- **Bad input list:** The constructor applies tuples in order and raises `ValueError` at the first bad one, so no object is returned.
- **One stock, one thread:** The object holds one stock and is used by one thread.
