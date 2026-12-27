# a030: Cheapest one-direction redistribution on a ring

**Kind:** coding | **Topic:** arrays, hashing and prefix sums | **Roles:** SWE, MLE | **Level:** not given | **Round:** online assessment | **Reported month:** Jun 2026 | **Difficulty:** medium | **Frequency:** low | **Mentions:** 2

**Source:** a reported Amazon interview (Jun 2026). A full page was available with the statement, one example and a warm-up version. A note on it says that a second online assessment in the same period opened with this problem. The function names, the limits and most variants and follow-ups below are mine.

## Problem

A company runs `n` warehouses that sit on a circle. The list `counts` gives the number of products in each one, and the source calls this list `products`. The numbers can differ.

You may move one product from a warehouse to its neighbor for a cost of 1. You choose one direction for the whole plan, clockwise or anti-clockwise, and every move must follow it. The two directions cannot be mixed.

Return the smallest total cost that leaves every warehouse with the same number of products. The source promises that the total divides evenly by `n`. Return -1 if it does not, which is a rule that I added.

Write `min_cost_best_direction(counts)`.

## Examples

Example 1 comes from the source. Examples 2 to 7 are mine.

| # | counts | Answer | Reason |
|---|---|---|---|
| 1 | `[1, 11, 1, 1, 1]` | 20 | The average is 3. The second warehouse sends 2 products to each of the next four, which costs 2 + 4 + 6 + 8. |
| 2 | `[1, 0, 5]` | 4 | Toward lower positions, warehouse 2 sends 3 products to warehouse 1, which keeps 2 and sends 1 on to warehouse 0. The other direction costs 5. |
| 3 | `[4, 0, 0, 0]` | 6 | Three products travel 1, 2 and 3 edges. |
| 4 | `[2, 6, 1, 3]` | 5 | Toward higher positions, warehouse 1 sends 3 products, warehouse 2 sends 1 and warehouse 3 sends 1. |
| 5 | `[3, 3, 3]` | 0 | The counts are already equal. |
| 6 | `[7]` | 0 | A single warehouse is already equal. |
| 7 | `[1, 2]` | -1 | Three products cannot be split evenly between two warehouses. |

## Constraints

The source gives no limits. These limits are mine:

- The ring has 1 to 100,000 warehouses.
- Each count is an integer from 0 to 1,000,000,000.

## Variants

Variant 5 comes from the source, which shows it as a warm-up. Variants 1 to 4 are mine.

1. **The direction is given:** Every move goes from warehouse `i` to warehouse `i + 1`, and the last warehouse sends to warehouse 0. You have no choice. Write `min_cost_one_way(counts)`. The answer for `[1, 0, 5]` is 5.
2. **Return the plan:** The direction is given as in Variant 1. Return how many products cross each edge in the cheapest plan. Entry `i` is the number that leaves warehouse `i`. Write `edge_transfers(counts)`, which returns `None` when equal counts are not possible. The answer for `[1, 0, 5]` is `[2, 0, 3]`, and for `[1, 11, 1, 1, 1]` it is `[0, 8, 6, 4, 2]`.
3. **Edges with different costs:** The direction is given as in Variant 1. Crossing edge `i`, which leaves warehouse `i`, costs `edge_costs[i]` for each product. Write `min_cost_weighted(counts, edge_costs)`. The answer for `[1, 0, 5]` with costs `[2, 1, 3]` is 13.
4. **Both directions allowed:** Each single move may go either way. Write `min_cost_two_way(counts)`. The answer for `[1, 0, 5]` is 3, and for `[1, 11, 1, 1, 1]` it is 12.
5. **Warehouses on a line:** The first and last warehouses are not neighbors, and each move may go either way. Return the smallest number of moves that makes all counts equal, or -1. Write `min_moves_line(counts)`. The answer for `[1, 0, 5]` is 4, and for `[1, 11, 1, 1, 1]` it is 14.

## Follow-ups

Follow-ups 1 and 2 come from short remarks in the source. Follow-ups 3 to 7 are ones that I added.

1. Why is it wrong to let each product take its own shortest path around the circle?
2. Do the two directions give the same cost on Example 1, and will they always agree?
3. Can the plan be carried out if a warehouse may never send a product that it does not hold yet?
4. What would you do if the total does not divide evenly and final counts may differ by at most 1?
5. What changes if each edge can carry only a limited number of products?
6. How would you keep the answer up to date if products are transferred between warehouses by some outside process?
7. Could the answer overflow in Java or C++?

## Assumptions

- **Direction:** The base problem lets you choose one direction. Clockwise means toward higher positions, and the last warehouse then sends to warehouse 0. Only the cost is returned, so a tie between the directions needs no rule.
- **Positions:** The source counts positions from 1 in its example. The code counts from 0, so the source's position 2 is index 1.
- **Uneven total:** The source promises an even split. The functions still return -1 (or `None` for the plan) when the total is not a multiple of `n`.
- **Cost:** A product that crosses `k` edges costs `k`. Products are identical.
- **Stock rule:** A warehouse can send only products that it holds at that moment.
- **One warehouse:** The ring is already equal, so the cost is 0 and the plan is `[0]`.
- **Two warehouses:** The ring has two separate edges, one from 0 to 1 and one from 1 to 0. The line has one edge.
- **Zero values:** A count of 0 is legal, and so is an edge cost of 0. When some edge costs are 0, several plans can tie, and only the cost is returned.
- **Invalid input:** An empty list, a negative value, a boolean or a value that is not an integer raises `ValueError`. A cost list of the wrong length also raises `ValueError`.
