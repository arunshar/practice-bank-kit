# d055: The two warehouse orders to pack first by courier arrival time

**Metadata:** kind coding | topic heaps, top-k, intervals and sweep line | roles Senior Backend SWE | level Senior (from a linked report title) | round phone screen | reported Dec 2026 | mentions 1

**Source:** This is a reported DoorDash interview (Dec 2026). The source gives the input format, one example, the limits and the follow-up topics. Its hint and solution panels were collapsed, so neither was read.

## Problem

A warehouse has orders waiting to be packed. Each order has a courier who is on the way, and each courier has an estimated arrival time (ETA) in minutes. You return the two orders to pack first. These are the orders whose couriers arrive soonest.

In the original interview form, you write an API that takes a warehouse ID. It calls outside services for the warehouse's orders and for each order's ETA. In the simplified form, those calls are replaced by standard input:

| Line | Content |
|---|---|
| 1 | The warehouse ID, a string |
| 2 | `n`, the number of orders |
| next `n` lines | `order_id eta`, where `eta` is a whole number of minutes |

An `eta` of `-1` means that the lookup for that order failed.

Print one line with at most two order IDs, separated by a space. List them by ETA from smallest to largest. When two ETAs are equal, list the smaller `order_id` first in lexicographic order. Leave out orders whose lookup failed. Print an empty line when no order can be used.

**Interface for this drill:** These names are my choice, so that the tests can run.

- `pack_first(orders, limit=2)` takes `(order_id, eta)` pairs and returns a list of order IDs.
- `solve(text)` takes the whole standard input as one string and returns the output line without a newline.
- `main()` reads standard input and prints the line.
- `pack_first_serial(warehouse_id, list_orders, fetch_eta, limit=2)` is the service form. It returns a `PackPlan`.
- `pack_first_within_deadline(warehouse_id, list_orders, fetch_eta, pool, deadline_s, max_in_flight, limit=2)` is the last follow-up.

## Examples

Example 1 comes from the source.

```text
input
W1
5
A 30
B 10
C 20
D 40
E 15

output
B E
```

The other examples are mine.

Example 2 has a tie and a failed lookup.

```text
input
W2
4
o9 12
o10 12
o1 -1
o3 50

output
o10 o9
```

`o10` comes before `o9` because text is compared one character at a time.

Example 3 has only one usable order.

```text
input
W3
2
A -1
B 0

output
B
```

Example 4 has no usable order, so the output is an empty line.

```text
input
W4
1
A -1
```

## Constraints

- $1 \le n \le 10^5$.
- $0 \le eta \le 10^6$, and `-1` marks a failed lookup.

## Variants

1. **Service form:** `list_orders(warehouse_id)` returns the order IDs. `fetch_eta(order_id)` returns the ETA of one order. A lookup fails when it raises an exception or returns `-1` or `None`. Return the orders to pack and also the orders whose ETA is unknown.
2. **Standard input form:** This is the form described under Problem.

## Follow-ups

1. How do you handle orders whose ETA lookup fails?
2. How do you make this faster in engineering terms, and what risks does caching bring?
3. When you query ETAs concurrently, how do you manage the thread pool and the timeouts?
4. How do you lower P99 and P99.9 latency further?
5. Rewrite the serial ETA lookup as a concurrent version.

## Assumptions

- **Number of results:** The answer holds at most 2 IDs. The `limit` argument is my addition, and it must be a positive integer.
- **Order of text:** Lexicographic order means Python's string order, which compares code points. So `A10` comes before `A2`, and `Z` comes before `a`.
- **Order IDs:** An ID is a non-empty string with no white space. Each ID appears once. A repeated ID raises `ValueError`.
- **Bad ETAs in direct input:** An ETA below `-1`, above $10^6$, or not an integer raises `ValueError`.
- **Bad ETAs from a service:** The same bad value returned by `fetch_eta` counts as a failed lookup, so one bad reply does not fail the request.
- **Malformed standard input:** A wrong line count, a wrong field count or a number that is not written in ASCII digits raises `ValueError`. Blank lines at the end are ignored.
- **Order list failure:** If `list_orders` raises, the exception reaches the caller. There is nothing to rank without the list.
- **Deadline:** `deadline_s` is a time budget in seconds for the ETA lookups. It does not cover `list_orders`. A lookup with no answer in time counts as unknown.
- **In-flight limit:** `max_in_flight` is the most lookups that one request may have handed to the pool at once.
- **Unknown IDs:** The service form returns them in the order in which `list_orders` gave them.
