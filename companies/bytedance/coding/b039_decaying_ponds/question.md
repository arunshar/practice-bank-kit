# b039: Best total catch from ponds that shrink each hour

**Kind:** coding | **Topic:** heaps, top-k, intervals and sweep line | **Roles:** RS | **Level:** untagged | **Round:** technical screen | **Reported month:** Oct 2026 | **Mentions:** 1 | **Difficulty:** medium

**Source:** a reported ByteDance interview (Oct 2026). The statement was available, but the approach and the solution in the source were not available. The source gives one example, no input limits and no variant. This bank wrote the other examples, the size guide, the variants and the edge rules.

## Problem

You have `N` fishing ponds and `K` hours. The list `M` holds the current yield of each pond, so pond `i` gives `M[i]` fish in the next hour that you spend there.

In each hour you choose one pond and collect its current yield. That pond then gives one fish fewer the next time you fish it. The other ponds keep their yields. You can return to a pond as often as you like, and moving between ponds takes no time.

Return the largest total number of fish that you can catch.

A simulation that picks the best pond hour by hour is a correct start. The interviewer asked for a faster method, with a target cost of $O(N \log N)$ that does not depend on `K`.

Write `max_fish(yields, hours)`, where `yields` is `M` and `hours` is `K`.

## Examples

**Example 1 (from the source):**

| `M` | `K` | Answer |
|---|---|---|
| `[90, 100]` | 100 | 7075 |

This bank worked out the hourly catches. They are 100, 99, and so on down to 91 from the second pond, and then 90, 90, 89, 89, and so on down to 46, 46 from both ponds.

**Example 2 (written for this bank):**

| `M` | `K` | Answer | Catches in order |
|---|---|---|---|
| `[3, 1, 2]` | 4 | 8 | 3, 2, 2, 1 |

**Example 3 (written for this bank):**

| `M` | `K` | Answer | Catches in order |
|---|---|---|---|
| `[4, 1]` | 10 | 11 | 4, 3, 2, 1, 1, and then nothing for 5 hours |

## Constraints

The source gives no limits. This bank uses the following guide for practice:

- `N` is between 0 and $10^5$.
- Each yield is an integer from 0 to $10^9$.
- `K` is an integer from 0 to $10^{14}$, so a loop over the hours is too slow.

## Variants

The source describes no variant. This bank adds three.

1. **Return a plan:** `fishing_plan(yields, hours)` returns how many hours to spend at each pond in a best plan. It leaves out hours that would catch nothing. When several ponds tie for the last hours, the ponds with lower indices get them.
2. **No floor at zero:** `max_fish_must_fish(yields, hours)` lets a yield go below zero, and every hour must be used. A pond at 0 gives 0, then -1, then -2. This variant covers the other reading of the open rule about zero.
3. **Different drops:** `max_fish_with_drops(yields, drops, hours)` gives each pond its own drop. Pond `i` loses `drops[i]` fish per visit, and its yield stops at zero. For example, `M = [10, 9]` with drops `[4, 1]` and `K = 4` gives 10 + 9 + 8 + 7 = 34.

## Follow-ups

The first one comes from the source. This bank added the others.

1. The max-heap solution costs $O(K \log N)$. How do you reach $O(N \log N)$ with sorting and arithmetic series?
2. Why is it correct to take the best pond in every hour?
3. Can you avoid the sort?
4. What can overflow in C++ or Java, and what changes if the answer is wanted modulo $10^9 + 7$?
5. What changes if new ponds arrive while you are fishing?

## Assumptions

**The two open rules:**

- A yield never goes below zero in the base problem. A pond at zero stays at zero. Variant 2 uses the other rule.
- `K` can be larger than the number of useful hours, which is the sum of the yields. The extra hours catch nothing.

**Other choices:**

- Only the pond that was fished loses a fish. Example 1 confirms this reading. If every pond lost one fish in every hour, the answer would be 100 + 99 + ... + 1 = 5050.
- Ponds with equal yields give the same total in any order. Only `fishing_plan` needs a tie rule, and it prefers lower indices.
- The result is 0 when there are no ponds or no hours. In variant 2, a positive `K` with no ponds raises `ValueError`, because the hours cannot be used.
- Yields and hours are integers. A negative value, a Boolean or any other type raises `ValueError`.
- Each drop in variant 3 is an integer of at least 1. A list of drops with the wrong length raises `ValueError`.
- The input list is not changed.
