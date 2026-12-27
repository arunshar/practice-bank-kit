# r029: Product with the highest price per weight from a paginated API

**Kind:** coding | **Topic:** arrays, hashing and prefix sums | **Roles:** Software Engineer | **Level:** intern | **Round:** online assessment | **Reported:** Nov 2025 | **Mentions:** 1 | **Difficulty:** medium

**Source:** a reported Rippling interview (Nov 2025). Only a short summary was available. It gives the brand input, the pages, the variants, the `price / weight` ratio, the returned `productNumber` and the tie rule. The page format, the limits and the error rules below are practice assumptions written for this bank. The source calls the problem "Costliest Chocolate".

## Problem

A REST API lists the products of a brand, one page at a time. Each product has a product number and one or more variants. Each variant has a price and a weight.

Given a brand, read every page of its products. Return the `productNumber` of the product that has the variant with the highest `price / weight`. When products tie, return the smallest of their product numbers.

The network call is passed in, so your code and its tests run offline. This interface is a practice assumption.

```python
def costliest_product(brand, fetch_page) -> int | None: ...
```

`fetch_page(brand, page)` takes a page number that starts at 1 and returns a dictionary of this shape:

```python
{"total_pages": 2,
 "data": [{"productNumber": 7,
           "variants": [{"price": 300, "weight": 100}]}]}
```

Return `None` when the brand has no variant at all. Raise `ValueError` for malformed data.

## Examples

The source shows no example. Both examples below were written for this bank.

**Example 1:** The brand has two pages.

| Page | productNumber | Variants as (price, weight) | Best ratio |
|---|---|---|---|
| 1 | 7 | (300, 100), (500, 200) | 3 |
| 1 | 9 | (250, 100) | 2.5 |
| 2 | 4 | (600, 200) | 3 |

The answer is `4`. Products 7 and 4 tie at 3, and 4 is smaller.

**Example 2:** The only page is `{"total_pages": 0, "data": []}`. The answer is `None`.

## Constraints

The source gives no limits, endpoint, response schema or field types. These limits are practice assumptions.

- `total_pages` is an integer that is at least 0.
- `productNumber` is a positive integer.
- `price` is an integer that is at least 0.
- `weight` is a positive integer.
- The integers can be very large, and two ratios can differ by a very small amount.

## Variants

Read the variants and follow-ups after your first solution, because some of them point to pitfalls.

The source shows none. These variants were written for this bank.

1. **Top k:** Return the product numbers of the `k` costliest products, costliest first. Order ties by the smaller product number. Signature: `costliest_products(brand, fetch_page, k) -> list[int]`.
2. **Faster fetching:** Each call takes a long time. Allow several calls to be in flight at once, with at most `max_workers` of them. Signature: `costliest_product_concurrent(brand, fetch_page, max_workers=8) -> int | None`.
3. **Flaky API:** A call may raise `ConnectionError` or `TimeoutError`. Wrap `fetch_page` so that each page is tried up to `attempts` times. Wait `base_delay` seconds after the first failure, and double the wait after each later one. Signature: `with_retries(fetch_page, attempts=3, base_delay=0.5, sleep=time.sleep)`.
4. **Decimal values:** Prices and weights may also arrive as decimal strings such as `"12.50"`. Signature: `costliest_product_decimal(brand, fetch_page) -> int | None`.

## Follow-ups

The source shows none. These follow-ups were written for this bank.

1. Why might floating point division give a wrong answer here?
2. The catalog changes while you read it. What can go wrong, and what would you ask of the API?
3. The API limits you to a fixed number of calls per second. What do you change?
4. The same question is asked many times per second for many brands. How do you serve it?

## Assumptions

Each item resolves a point that the source leaves open.

- **Network:** `fetch_page` is passed in. Its errors reach the caller unchanged, unless variant 3 wraps it.
- **Pages:** Page numbers start at 1. Page 1 is always requested, and its `total_pages` fixes how many pages are read. A value of 0 means that page 1 is the only request.
- **Result type:** The function returns the product number as an integer. A smaller number wins a tie, compared as a number.
- **Exact ties:** Two ratios tie only when they are mathematically equal, so (1, 3) ties with (2, 6).
- **Zero price:** A price of 0 is valid. When every ratio is 0, the smallest product number that has a variant wins.
- **Empty cases:** A product with an empty variant list is ignored. A brand with no variant gives `None`.
- **Repeated product:** A product number that appears twice is one product, and all of its variants count.
- **Bad data:** A missing field, a wrong type, a boolean, a negative price or a weight that is not positive raises `ValueError`.
- **Decimal strings:** Variant 4 accepts integers and strings of ASCII digits with at most one decimal point between digits. It rejects floats, signs, exponents and spaces.
- **Top k:** `k` is an integer that is at least 0. A `k` larger than the number of products returns all of them.
- **Arguments:** `max_workers` and `attempts` are integers that are at least 1, and `base_delay` is at least 0.
