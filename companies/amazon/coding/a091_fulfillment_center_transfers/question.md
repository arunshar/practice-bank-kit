# a091: Fulfillment centers that can transfer inventory

**Metadata:** kind: coding | topic: graph traversal, topological order and union-find | roles: SWE | level: untagged | round: untagged | reported month: untagged | mentions: 1 | difficulty: medium | listed frequency: single report

**Source:** a reported Amazon interview. Only a short listing summary was available. The summary gives the two-way routes, the destination, the hop limit, the inventory and the rule for which centers to return. The interface, the examples, the limits, the variants and the follow-ups below are mine.

## Problem

A company runs $n$ fulfillment centers, numbered from 0 to $n - 1$. Some pairs of centers are joined by a route, and goods can move along a route in both directions. Moving along one route counts as one hop.

One center, the destination, needs stock from the others. A center can help only if both of these conditions hold:

- It has positive inventory.
- The shortest path from it to the destination uses at most `max_hops` routes.

Return every center that can help. Leave the destination itself out of the answer, even when it has stock.

Implement `eligible_centers(routes, destination, max_hops, inventory)`:

- `routes` is a list of pairs `(a, b)`.
- `destination` is a center number.
- `max_hops` is a whole number.
- `inventory[c]` is the stock at center `c`, so its length is $n$.

Return the center numbers in ascending order.

## Examples

The source showed no examples. All of these are mine.

**Example 1:** The answer is `[2, 4]`. Center 4 is 1 hop away. Center 2 is 2 hops away, and its goods pass through center 1, which is empty. Center 3 is 3 hops away, and center 5 has no route.

```text
routes = [(0, 1), (1, 2), (2, 3), (0, 4)]
destination = 0
max_hops = 2
inventory = [5, 0, 7, 3, 4, 9]
```

**Example 2:** The answer is `[1, 2, 3]`. Center 3 is 2 hops away through center 2.

```text
routes = [(0, 1), (1, 2), (0, 2), (2, 3)]
destination = 0
max_hops = 2
inventory = [1, 1, 1, 1]
```

**Example 3:** The answer is `[]`, because no other center is within 0 hops.

```text
routes = [(0, 1)]
destination = 0
max_hops = 0
inventory = [8, 8]
```

## Constraints

The source gave no limits. These are mine.

- $1 \le n \le 10^5$
- There are at most $2 \cdot 10^5$ routes.
- `max_hops` is at least 0 and may be much larger than $n$.
- The network may be disconnected, and it may be one long chain.

## Variants

The source listed no variants. These four are mine, for practice.

1. **Report the hop counts:** Implement `eligible_centers_by_distance(routes, destination, max_hops, inventory)`. Return pairs `(center, hops)`, nearest first. Equal hop counts go in ascending center order. Example 1 gives `[(4, 1), (2, 2)]`.
2. **One-way routes:** Implement `eligible_centers_one_way(routes, destination, max_hops, inventory)`. A route `(a, b)` now carries goods only from `a` to `b`. With routes `[(1, 0), (0, 2), (3, 1)]`, destination 0, a limit of 2 and inventory `[0, 1, 1, 1]`, the answer is `[1, 3]`.
3. **Routes with costs:** Implement `eligible_centers_within_cost(routes, destination, max_cost, inventory)`. Each two-way route is `(a, b, cost)`, and the limit applies to the cheapest total cost. With routes `[(0, 1, 10), (0, 2, 3), (2, 1, 4)]`, destination 0 and inventory `[0, 1, 1]`, a limit of 7 gives `[1, 2]` and a limit of 6 gives `[2]`.
4. **Plan the shipment:** Implement `transfer_plan(routes, destination, max_hops, inventory, needed)`. The destination needs `needed` units from the eligible centers. Return pairs `(center, units)` that minimize the sum of units times hops, or `None` if the eligible stock is too small. In Example 1, a need of 6 gives `[(4, 4), (2, 2)]` and a need of 12 gives `None`.

## Follow-ups

The source listed no follow-ups. These are mine.

1. The routes stay fixed, but many queries arrive with different destinations and limits. What do you precompute?
2. Inventory changes every second and routes rarely change. How do you keep the answer for one destination current?
3. A route opens or closes. What must you recompute?
4. The network does not fit on one machine. How does the search change?
5. The destination wants stock from as few centers as possible. How does the plan change?
6. How would you also return the path that each shipment takes?

## Assumptions

1. **Labels:** Centers are the integers 0 to $n - 1$, and $n$ is the length of `inventory`. A label outside this range raises `ValueError`, even on a route that the answer does not depend on. A negative label or a label that is not an integer also raises it.
2. **Hop limit:** The limit is inclusive, so a center at exactly `max_hops` hops counts. A limit that is negative or not an integer raises `ValueError`.
3. **Zero limit:** With `max_hops = 0` only the destination is in range, so the answer is empty.
4. **Zero inventory:** A center with 0 units is never returned, but goods may pass through it.
5. **Negative inventory:** A negative value means a backlog of orders. It is legal input, and it counts as not positive.
6. **The destination:** It is never returned. In the shipment plan, its own stock does not reduce `needed`.
7. **Unreachable centers:** They are left out, whatever the limit is.
8. **Repeated routes and self-routes:** Both are legal, and neither changes any shortest path.
9. **Order:** The source gives no output order. I return ascending center numbers so that the tests are exact.
10. **Costs:** They are integers of at least 0, and the cost limit is inclusive. A route may cost 0. A negative cost or limit raises `ValueError`.
11. **Shipment plan:** Nearer centers come first, and equal hop counts go in ascending center order. Each listed center sends at least 1 unit. A need of 0 gives `[]`, and a negative need raises `ValueError`. Routes have no capacity limit.
12. **Input safety:** The functions do not change their inputs.
