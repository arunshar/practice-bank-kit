# d016: First unique restaurant in an order stream

**Metadata:** kind coding, topic trees, tries and linked lists, roles SWE, level untagged, round onsite coding (length untagged), reported Aug 2026, medium difficulty, single report, 1 mention. The source is a reported DoorDash interview (Aug 2026).

## Problem

Orders arrive one at a time, and each order carries the ID of one restaurant. The full stream is never available in advance. Build a class that supports two operations at any moment:

- `add(restaurant_id)` records one new order for that restaurant.
- `showFirstUnique()` looks at everything recorded so far and considers only the restaurants with exactly one order. Among those, it returns the ID that arrived first.

Restaurants that still have one order keep the order in which they first arrived. A restaurant leaves that group when its second order arrives.

The reference class is `FirstUniqueRestaurant()`. When no restaurant has exactly one order, `showFirstUnique()` returns the constant `NO_UNIQUE`, which is -1.

The source describes the task as LeetCode 1429 (First Unique Number) in a delivery setting.

## Examples

The source shows no worked example. Both examples below are my own.

**Example 1:** The first restaurant stops being unique.

| Call | Result | Reason |
| --- | --- | --- |
| `showFirstUnique()` | -1 | No order has arrived. |
| `add(7)`, `add(4)` | | |
| `showFirstUnique()` | 7 | Both have one order, and 7 came first. |
| `add(7)` | | |
| `showFirstUnique()` | 4 | Restaurant 7 has two orders. |
| `add(4)` | | |
| `showFirstUnique()` | -1 | No restaurant has exactly one order. |
| `add(7)` | | |
| `showFirstUnique()` | -1 | A third order does not make 7 unique again. |
| `add(9)` | | |
| `showFirstUnique()` | 9 | Restaurant 9 has one order. |

**Example 2:** A restaurant in the middle stops being unique.

| Call | Result |
| --- | --- |
| `add(1)`, `add(2)`, `add(3)`, `add(2)` | |
| `showFirstUnique()` | 1 |
| `add(1)` | |
| `showFirstUnique()` | 3 |

## Constraints

- The source gives no numeric limits. Assume a long stream with many calls of both kinds, mixed in any way.
- A restaurant ID is an integer that is 0 or larger.
- Both operations should stay fast as the stream grows.

## Variants

The source lists no separate variant. These three are my own coded versions of its follow-ups:

1. **Safe calls from many threads:** `ThreadSafeFirstUnique` has the same two operations, and several threads may call them at once.
2. **Less waiting between threads:** `LowContentionFirstUnique` has the same contract. Threads that add orders for different restaurants should rarely wait for each other.
3. **Freeing records:** `ReclaimableFirstUnique` adds `retire(restaurant_id)` and `records_held()`. A call to `retire` is a promise that no later order will carry that ID. It frees the record of a restaurant with two or more orders and returns `True`. For any other ID it changes nothing and returns `False`. `records_held()` returns the number of restaurants that the object still has a record for.

## Follow-ups

Both follow-ups come from the source.

1. Does the stored information grow without limit in an endless stream? Which parts can you free safely?
2. How do you support concurrent `add` calls so that uniqueness and arrival order both stay correct?

## Assumptions

- **No unique restaurant:** The source does not give a return value. `showFirstUnique()` returns -1, as LeetCode 1429 does. An empty stream follows the same rule.
- **Valid IDs:** An ID is an `int` that is 0 or larger, so -1 can never be a real ID. A negative number, a `bool`, a string, a float or `None` raises `ValueError`, and the object does not change. `retire` checks its argument in the same way.
- **Meaning of unique:** Unique means exactly one order since the object was created. A restaurant never becomes unique again after its second order.
- **Ties:** Calls to `add` happen one after another, so two restaurants never share an arrival position.
- **Reading:** `showFirstUnique()` does not remove the ID. Two calls in a row return the same value.
- **Repeated events:** Each `add` call is a separate order. A retried message for the same order would need an order ID, and this contract does not have one.
- **Concurrent calls:** Each call acts as if it happened at one instant between its start and its return. When two first orders overlap in time, either one may count as earlier.
- **Retiring a unique restaurant:** It has one order and stays a correct answer, so its record stays.
- **Broken promise:** If an order arrives for a retired ID, the object treats it as a first order. The caller is responsible for avoiding this.
