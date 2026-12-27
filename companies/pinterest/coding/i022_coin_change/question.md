# i022: Minimum coins to make an amount (Coin Change, LC 322)

**Kind:** coding | **Topic:** dynamic programming on 1-D arrays and grids | **Roles:** untagged | **Level:** untagged | **Round:** onsite coding | **Reported:** Sep 2026 on the trend report, untagged on the question page | **Mentions:** 1 | **Difficulty:** medium | **Frequency:** single report

**Source:** a reported Pinterest interview (Sep 2026). Only the topic was reported. The page gives the usual practice rules and says that the exact onsite rules are unknown. The answer to Variant B is reused from the Amazon bank (a102), and the base function grew out of the same entry.

## Problem

You get a list of coin values, `coins`, and a target, `amount`. Each value is a positive whole number, and the target is a whole number of at least 0. You may use every value as many times as you like.

Implement `coin_change(coins, amount)`. It returns the smallest number of coins whose values add up to exactly `amount`. It returns `-1` when no choice of coins adds up to `amount`.

## Examples

The source gives no worked examples. All of these are mine.

**Example 1:** Two 5s and one 1 make 11.

```text
coin_change([1, 2, 5], 11) -> 3
```

**Example 2:** A single 2 cannot make 3.

```text
coin_change([2], 3) -> -1
```

**Example 3:** An amount of 0 needs no coins.

```text
coin_change([1], 0) -> 0
```

**Example 4:** One value is used several times.

```text
coin_change([7], 28) -> 4
```

**Example 5:** Two 3s make 6.

```text
coin_change([1, 3, 4], 6) -> 2
```

## Constraints

The source says only that the values are positive and the target is not negative. These limits are mine.

- There are at most 20 different coin values.
- The target is at most 10,000, except in Variant D.
- In Variant D the target can be as large as $10^{18}$, and every coin value is at most 100.

## Variants

The source says that the onsite version may have had changes, but it names none. I added these four because they are natural next steps.

**Variant A (mine), return the coins:** Implement `coins_used(coins, amount)`. It returns one smallest set of coins as a list from the largest value to the smallest. It returns `None` when the amount cannot be made. When several smallest sets exist, it returns the list that is largest in Python's list order.

```text
coins_used([1, 2, 5], 11)   -> [5, 5, 1]
coins_used([1, 3, 4, 5], 8) -> [5, 3]
coins_used([2], 3)          -> None
coins_used([2], 0)          -> []
```

In the second example, `[4, 4]` also has two coins, but `[5, 3]` is larger in list order.

**Variant B (mine), limited stock:** Each value has a fixed number of coins. Implement `coin_change_limited(stock, amount)`, where `stock` maps a value to the number available. It returns the smallest number of coins, or `-1`.

```text
coin_change_limited({25: 1, 10: 3}, 30)       -> 3
coin_change_limited({25: 1, 10: 2}, 30)       -> -1
coin_change_limited({25: 1, 10: 2, 1: 5}, 30) -> 6
```

**Variant C (mine), count the ways:** Implement `count_ways(coins, amount)`. It returns how many different sets of coins add up to the amount. The order of the coins does not matter, so 1 + 2 and 2 + 1 are the same way.

```text
count_ways([1, 2, 5], 5) -> 4
count_ways([2], 3)       -> 0
count_ways([2], 0)       -> 1
```

**Variant D (mine), a huge target:** Implement `coin_change_huge(coins, amount)`. It follows the base rules and must stay fast for the Variant D limits above.

```text
coin_change_huge([1, 3, 4], 10**18 + 2)  -> 250000000000000001
coin_change_huge([6, 10], 10**18 + 1)    -> -1
```

## Follow-ups

1. **From the source:** Explain why taking the largest coin first can give a wrong minimum.
2. **From the source:** Check your answer for small targets with a second, independent method. Which method would you use?
3. **From the source:** State the time and space cost. Is it polynomial in the size of the input?
4. **Mine:** Many targets arrive for one fixed set of coins. What do you change?
5. **Mine:** For which coin sets is taking the largest coin first correct, and how would you test a given set?
6. **Mine:** What happens if a coin may have the value 0 or a negative value?

## Assumptions

- **Rules:** I use the public practice rules, because the exact onsite rules are not known.
- **Exact total:** The coins must add up to the amount exactly.
- **Zero amount:** An amount of 0 needs 0 coins, even when `coins` is empty. It has exactly one way, which is the empty set.
- **Empty coin list:** It can make only the amount 0.
- **Repeated values:** A value that appears twice in `coins` counts once. This matters in Variant C.
- **Order of the input:** `coins` can arrive in any order, and the functions do not change it.
- **Ties:** The base problem returns only a count, so ties do not matter. Variant A states its own tie rule.
- **Stock:** In Variant B, a count of 0 means that the value is not available.
- **Invalid input:** A coin value below 1, a negative amount, a negative stock count or a number that is not an `int` raises `ValueError`. `True` and `False` do not count as integers. The checks also run when the amount is 0.
