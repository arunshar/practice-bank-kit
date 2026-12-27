# f037: Fewest coins exchanged when change is allowed

**Metadata:** kind coding, topic dynamic programming on 1-D arrays and grids, role SWE, level not stated, round 45 minutes (stage not stated), difficulty medium, reported month not stated on the listing (a May 2026 trend guide counts it), 1 mention, reported frequency single report.

**Source:** a reported Snowflake interview (month untagged). Only a short listing summary was available. The coin values, the unlimited supply, the overpaying rule and the count to return come from the source. The function names, all examples, the limits, the variants and the follow-ups are mine.

## Problem

A shop uses six coins, worth 1, 5, 10, 50, 100 and 200. The payer and the shop both have as many of each coin as they need.

The payer owes an amount `n`. The payer may hand over more than `n`, and the shop then hands back the difference using the same six coins. After the exchange the shop must be ahead by exactly `n`.

Every coin that moves counts once, in either direction. Return the smallest possible count, which is the coins handed over plus the coins handed back.

Implement these two functions:

- `min_coins_exchanged(n)` returns the smallest count.
- `exchange_plan(n)` returns a pair `(paid, returned)` that reaches the smallest count. Each part maps a coin value to how many of that coin move, lists only the coins that are used, and goes from the largest value to the smallest. If several plans use the fewest coins, return the one that hands over the least money.

## Examples

The source page showed no examples, so all of these are mine.

**Example 1:** The payer hands over one 5 and gets one 1 back.

```text
min_coins_exchanged(4) -> 2
exchange_plan(4)       -> ({5: 1}, {1: 1})
```

**Example 2:** Paying three 1 coins ties with paying a 5 and getting two 1 coins back. The plan that hands over less money wins.

```text
min_coins_exchanged(3) -> 3
exchange_plan(3)       -> ({1: 3}, {})
```

**Example 3:** Paying exactly would take five coins, and overpaying takes two.

```text
min_coins_exchanged(45) -> 2
exchange_plan(45)       -> ({50: 1}, {5: 1})
```

**Example 4:** Several coins come back.

```text
min_coins_exchanged(388) -> 5
exchange_plan(388)       -> ({200: 2}, {10: 1, 1: 2})
```

**Example 5:** Nothing is owed.

```text
min_coins_exchanged(0) -> 0
exchange_plan(0)       -> ({}, {})
```

## Constraints

The source gives no limits. These are mine.

- `n` is an integer of at least 0.
- The two base functions must stay fast for very large `n`, such as $2 \times 10^{20}$.
- In Variant A, `n` and every coin are at most 10,000, and there are at most 20 different coins.

## Variants

The source shows no variants. I added these two.

**Variant A (mine), any set of coins:** The coin values are now an input. Implement `min_coins_exchanged_any(n, coins)`. It returns the smallest count, or `None` when no exchange can settle `n` exactly.

```text
min_coins_exchanged_any(1, [3, 5])     -> 3
min_coins_exchanged_any(6, [1, 7, 10]) -> 2
min_coins_exchanged_any(9, [4, 6])     -> None
```

**Variant B (mine), a payer with a real wallet:** The six standard coins are back. The payer now holds a fixed number of each coin, and the shop still has as many as it needs. Implement `min_coins_exchanged_wallet(n, wallet)`, where `wallet` maps a coin value to the number held. It returns the smallest count, or `None` when the payer cannot cover `n`.

```text
min_coins_exchanged_wallet(4, {1: 4, 5: 1}) -> 2
min_coins_exchanged_wallet(4, {1: 4})       -> 4
min_coins_exchanged_wallet(4, {200: 1})     -> 9
min_coins_exchanged_wallet(4, {1: 3})       -> None
```

## Follow-ups

The source shows no follow-ups for this question. These are mine. The third one reflects the trend guide, which says that streaming input, many threads and constant space are common extra questions.

1. Can you decide each coin by itself, by taking the closer of rounding down and rounding up?
2. How does the answer change when `n` grows by 200, and what can you do with that fact?
3. Amounts now arrive as a stream, and many threads ask for answers. What do you change?
4. A new coin worth 20 is added. Does your base method still work?
5. How would you test this without trusting your own formula?

## Assumptions

- **Net payment:** The money handed over minus the money handed back equals `n` exactly.
- **Counting:** A coin handed over and a coin handed back each count as 1.
- **One exchange:** The payer pays once and the shop answers once, so only the two totals matter.
- **Zero:** An amount of 0 needs 0 coins and gives two empty mappings.
- **Ties:** When several exchanges use the fewest coins, `exchange_plan` returns the one that hands over the least money. The solution shows that exactly one plan fits this rule.
- **Invalid amount:** All functions raise `ValueError` when `n` is negative or is not an integer. `True` and `False` do not count as integers.
- **Variant A input:** Each coin is an integer of at least 1, and anything else raises `ValueError`. Repeated coins have no effect. An empty list can settle only 0.
- **Variant B input:** Each key is one of the six values and each count is an integer of at least 0. Anything else raises `ValueError`. A missing key means that the payer holds none of that coin.
- **Variant B change:** The shop cannot run out of coins, and it may hand back a coin that the payer does not hold.
