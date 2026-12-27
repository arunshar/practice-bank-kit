# a010: Allocate inventory by bid priority

**Metadata:** kind coding | topic heaps, top-k, intervals and sweep line | roles SWE | level untagged | round online assessment | reported Aug 2026 | mentions 4 | difficulty medium

**Source:** a reported Amazon interview (Aug 2026). The full question page was available.

## Problem

A seller has a fixed number of identical units, `total_inventory`. Customers have placed requests for those units. Each request is a row `[customer_id, quantity, bid_amount, timestamp]`.

The seller hands out units under these rules:

1. A customer with a higher bid is served before any customer with a lower bid.
2. Customers with the same bid take turns. The turn order follows the timestamp, and the earliest timestamp goes first.
3. A customer gets at most one unit in each round of turns. Rounds repeat until every customer in the group has the full quantity or the stock is gone. A customer whose quantity is met takes no more turns.
4. A lower bid is looked at only after every customer with a higher bid has received the full quantity.

Return the ids of the customers who end up with zero units.

Write `customers_without_items(requests, total_inventory)`.

## Examples

**Example 1 (from the source):**

```
requests = [[1, 5, 5, 0], [2, 7, 8, 1], [3, 7, 5, 1], [4, 10, 3, 3]]
total_inventory = 18
output = [4]
```

Customer 2 has the top bid and gets 7 units, which leaves 11. Customers 1 and 3 share the next bid and take turns, so they end with 5 and 6 units. The stock is then empty and customer 4 gets nothing.

**Example 2 (added for this bank):**

```
requests = [[10, 3, 5, 2], [11, 3, 5, 1], [12, 2, 5, 3], [13, 1, 4, 0]]
total_inventory = 3
output = [13]
```

Customers 11, 10 and 12 each get one unit in the first round, and the stock is then empty.

**Example 3 (added for this bank):** The requests are those of Example 2 and `total_inventory = 2`. The output is `[12, 13]`.

**Example 4 (added for this bank):** The requests are those of Example 2 and `total_inventory = 100`. The output is `[]`.

## Constraints

The source gives no size limits. Work with these limits, which were chosen for this bank:

- There are up to $2 \times 10^5$ requests.
- Quantities, bids, timestamps and `total_inventory` can be as large as $10^{12}$.
- Input that breaks the rules in the Assumptions list raises `ValueError`.

## Variants

The source shows no variants. These two were added for this bank, and `solution.py` implements both.

1. **Full allocation:** Return how many units every customer receives. Write `allocate_units(requests, total_inventory)`, which returns a dictionary from customer id to units. Example 1 gives `{1: 5, 2: 7, 3: 6, 4: 0}`.
2. **Smallest sufficient stock:** Return the smallest inventory for which every customer who asked for at least one unit receives at least one. Write `minimum_inventory_to_reach_everyone(requests)`. Example 1 gives 20 and Example 2 gives 9.

## Follow-ups

The source shows no follow-ups. These were added for this bank as likely next questions.

1. What changes if stock and quantities reach $10^{12}$?
2. How would you answer many different inventory values for the same set of requests?
3. What if one customer may send several requests?
4. What if requests arrive over time while stock is being handed out?
5. Is this rule fair, and how could a customer game it?

## Assumptions

The source page names zero quantity, surplus stock and equal (bid, timestamp) pairs as points to clarify. It answers only the surplus case.

- **Output order:** The source does not state it. The answer lists ids in increasing order.
- **Quantity of zero:** The customer receives no units, so the id is in the answer. The customer takes no turn and uses no stock.
- **Surplus stock:** When the stock covers all demand, only customers who asked for zero are in the answer. The answer is empty if there are none.
- **Equal bid and timestamp:** The smaller customer id goes first.
- **Exact exhaustion:** If the stock reaches zero exactly when a bid group is complete, every lower bid group gets nothing.
- **Zero stock:** Every customer is in the answer.
- **No requests:** The answer is an empty list, the allocation is an empty dictionary, and the smallest sufficient stock is 0.
- **Repeated customer id:** Each customer sends one request. A repeated id raises `ValueError`.
- **Valid values:** Every field is an integer. Booleans and other types raise `ValueError`, and so does a row that does not have four fields. A negative quantity or a negative inventory also raises `ValueError`.
- **Ids, bids and timestamps:** They may be any integers, including zero and negative numbers, because they are only compared.
- **Input:** The function does not change the input rows.
