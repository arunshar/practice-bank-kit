# d020: Assign chefs to dishes for the most profit

**Kind:** coding. **Topic:** two pointers and sliding window. **Roles:** SWE. **Level:** untagged. **Round:** phone screen, 60 minutes, medium difficulty. **Reported month:** May 2026. **Mentions:** 1.

**Source:** a reported DoorDash interview (May 2026). The source gives a short list of requirements and one follow-up. It shows no examples, no limits and no function signature.

## Problem

A kitchen has a group of chefs and a menu of dishes. You get three lists of whole numbers:

- `chefs[i]` is the skill level of chef `i`.
- `difficulties[j]` is the difficulty of dish `j`.
- `profits[j]` is the money earned each time a chef cooks dish `j`.

A chef can cook a dish only when the difficulty of the dish is no higher than the skill of the chef. Each chef cooks one dish at most. Any number of chefs may cook the same dish, and each of them earns its full profit.

Return the largest total profit that the whole group can earn.

Write `max_total_profit(chefs, difficulties, profits)`.

## Examples

The source shows no examples. All of these are mine.

| chefs | difficulties | profits | result | reason |
|---|---|---|---|---|
| `[3, 7, 5]` | `[2, 5, 8]` | `[10, 40, 90]` | 90 | The chefs earn 10, 40 and 40. Nobody can cook the last dish. |
| `[5, 9]` | `[1, 6, 4]` | `[50, 20, 30]` | 100 | The easiest dish pays the most, so both chefs cook it. |
| `[1, 4]` | `[2, 4]` | `[10, 15]` | 15 | The first chef can cook nothing. The second chef has exactly the skill needed. |
| `[6, 6]` | `[3, 3]` | `[5, 8]` | 16 | Two dishes share a difficulty, and both chefs cook the better one. |
| `[4]` | `[1]` | `[-5]` | 0 | The only dish loses money, so the chef cooks nothing. |

## Constraints

The source gives no limits. These are my working limits.

- There are up to 200,000 chefs and up to 200,000 dishes. Either list may be empty.
- Skills and difficulties are whole numbers of at least 0, and they can be as large as $10^9$.
- Profits are whole numbers and may be negative.
- `difficulties` and `profits` have the same length.

## Variants

1. **Profits looked up by difficulty (from the source):** The source also describes `profits` as a list indexed by difficulty. Dish `j` then earns `level_profits[difficulties[j]]`. Write `max_total_profit_by_level(chefs, difficulties, level_profits)`.
2. **Ready-made table (from the source follow-up):** You get one list in which entry `d` is the most that a chef of skill `d` can earn. Write `max_total_profit_from_table(chefs, table)`.
3. **Return the assignment (mine):** Return the dish index for each chef, in the original order of the chefs, with `None` for a chef who cooks nothing. Write `assign_dishes(chefs, difficulties, profits)`.
4. **Each dish cooked once (mine):** At most one chef may cook each dish. Return the largest total. Write `max_total_profit_one_chef_per_dish(chefs, difficulties, profits)`.

## Follow-ups

1. **From the source:** Suppose you want a single `profits` list whose index is the difficulty, as in variant 2. How would you generate it from the raw dishes? Write `build_profit_table(difficulties, profits)`.
2. **Mine:** What changes when difficulties go up to $10^9$ but there are few dishes?
3. **Mine:** Chefs now arrive one at a time and each needs an answer at once. How do you serve them? Write a class `ProfitLookup(difficulties, profits)` with a method `best_for(skill)`.
4. **Mine:** The menu also changes during the day. How do you handle new dishes, and why are removed dishes harder?
5. **Mine:** How would you test this code?

## Assumptions

- **Touching rule:** A chef whose skill equals the difficulty can cook the dish.
- **Idle chefs:** A chef with no reachable dish adds 0. A chef also stays idle when every reachable dish has a profit of 0 or less.
- **Empty input:** The total is 0 when there are no chefs or no dishes.
- **Main reading of `profits`:** The base problem matches `profits[j]` with `difficulties[j]`. Variant 1 covers the other reading.
- **Order:** The input lists may be in any order, and the functions do not change them.
- **Level 0:** Skill 0 and difficulty 0 are valid. A chef of skill 0 can cook a dish of difficulty 0.
- **Lookup range (variant 1):** Every difficulty must be a valid index of `level_profits`. Any other difficulty raises `ValueError`. Levels that no dish uses are ignored.
- **Table shape (variant 2 and follow-up 1):** The table runs from level 0 to the highest difficulty. Its entries are at least 0 and never fall. A skill beyond the end uses the last entry. An empty menu gives an empty table, and every chef then earns 0. A table that breaks the shape raises `ValueError`.
- **Ties (variant 3):** When several reachable dishes share the best profit, the chef gets the one with the lowest index.
- **Bad input:** A negative skill or difficulty, a value that is not a whole number, or two dish lists of different lengths raises `ValueError`. Booleans do not count as whole numbers.
