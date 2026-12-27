# m077: Product of the last K values in a stream

**Kind:** coding | **Topic:** arrays, hashing and prefix sums | **Difficulty:** medium | **Roles:** SWE, MLE | **Level:** L6 | **Round:** onsite coding (the source also lists the phone screen) | **Reported:** Aug 2026 | **Mentions:** 1

**Source:** a reported Meta interview (Aug 2026). Only a one-line mention was available. It says that one L6 onsite paired the range sum over a binary search tree with a streaming interface for the product of the last K values. The full statement below follows the well-known public form of this problem (LeetCode 1352), written in my own words. The class names, the examples and the variants are mine.

## Problem

Numbers arrive one at a time. Design a class that stores the stream and answers questions about its most recent part.

- `LastKProduct()` starts with an empty stream.
- `add(num)` appends the integer `num` to the end of the stream.
- `get_product(k)` returns the product of the `k` most recent numbers. The value of `k` can change from one call to the next.

Calls to `add` and `get_product` can come in any order. A query does not change the stream.

## Examples

The source gives no examples, so all of these are mine.

**Example 1:** A zero sits inside the stream.

| Call | Stream after the call | Result |
| --- | --- | --- |
| `add(6)`, `add(0)`, `add(2)`, `add(7)`, `add(3)` | 6, 0, 2, 7, 3 | none |
| `get_product(2)` | unchanged | 21, from 7 * 3 |
| `get_product(3)` | unchanged | 42, from 2 * 7 * 3 |
| `get_product(4)` | unchanged | 0, because the zero is included |
| `add(5)` | 6, 0, 2, 7, 3, 5 | none |
| `get_product(2)` | unchanged | 15, from 3 * 5 |

**Example 2:** The stream holds negative numbers -2, 3, -4. Then `get_product(1)` is -4, `get_product(2)` is -12, and `get_product(3)` is 24.

**Example 3:** The stream holds only 0. Then `get_product(1)` is 0. After `add(9)`, `get_product(1)` is 9 and `get_product(2)` is 0.

## Constraints

These limits are my choices, because the source gives none.

- There are up to 40,000 calls in total.
- Each number is an integer from -100 to 100.
- `k` is at least 1 and at most the number of values added so far.
- The product of every contiguous part of the stream fits in a signed 32-bit integer.
- A solution that scans `k` values on every query is too slow for the target.

## Variants

The source lists no variants. These three are mine, and each one is a natural next step.

**Variant A, fixed window:** `WindowProduct(k)` receives `k` once. `add(num)` appends a value, and `product()` returns the product of the last `k` values. The memory may depend on `k` but not on the length of the stream.
Example with `k = 3`: after 2, 5 the product is 10. After 0 it is 0. After 4, 3 it is 0. After 6 it is 72.

**Variant B, fixed window with a modulus:** `WindowProductModulo(k, modulus)` has the same methods, but `product()` returns the product modulo `modulus`. The modulus can be any positive integer, and it does not need to be prime.
Example with `k = 2` and `modulus = 12`: after 4, 6 the result is 0. After 5 it is 6. After 7 it is 11.

**Variant C, changing k with a cap:** `RecentProduct(max_k)` has the methods `add(num)` and `get_product(k)`. Every query satisfies `k <= max_k`. The memory may depend on `max_k` but not on the length of the stream.
Example with `max_k = 2`: after 3, 5, 7, `get_product(1)` is 7 and `get_product(2)` is 35. `get_product(3)` is an error.

## Follow-ups

The source lists no follow-ups for this problem. These are likely ones that I wrote.

1. What changes when the stream is endless and memory must stay bounded?
2. What happens when products overflow, or when the interviewer asks for the answer modulo a number?
3. How expensive are zeros in the worst case for a single call?
4. What changes when the values are floating-point numbers?
5. How would you support changing a value that was added earlier?
6. How would you return the product of the values from the last T seconds?
7. How would you make the class safe for several threads?

## Assumptions

- **Meaning of k:** The source does not say whether `k` is fixed or given per query. The base problem gives it per query, and Variant A fixes it.
- **Bad k in a query:** `get_product` raises `ValueError` when `k` is less than 1 or greater than the number of values added. In Variant C it also raises when `k` is greater than `max_k`.
- **Bad constructor arguments:** `k`, `max_k` and `modulus` must be integers of at least 1. Anything else raises `ValueError`.
- **Types:** `num` and `k` must be integers. Floats, strings and booleans raise `ValueError`, and a rejected `add` leaves the stream unchanged.
- **Window that is not full:** `product()` uses all the values seen so far when there are fewer than `k`.
- **Empty window:** `product()` raises `ValueError` before the first `add`. This is the zero-length rule, and no method returns the empty product 1.
- **Boundary with zero:** A zero counts only while it is among the last `k` values. A query that starts just after the zero ignores it.
- **Negative results with a modulus:** The result is in the range 0 to `modulus - 1`, so -3 modulo 5 is 2. A modulus of 1 gives 0.
- **Large values:** The Python code does not enforce the value range or the 32-bit limit, and it stays exact beyond them.
