# d019: Validate a cart

**Kind:** coding | **Topic:** arrays, hashing and prefix sums | **Roles:** SWE | **Level:** untagged | **Round:** phone screen, 60 minutes | **Reported month:** Jun 2026 | **Mentions:** 1 | **Difficulty:** medium

The source is a reported DoorDash interview (Jun 2026). The source gives a short list of requirements and some advice. It has no starter code, no signatures and no worked examples. The names, error codes and exact rules below are choices made for this bank, except where a line says otherwise.

## Problem

A customer has a cart and wants to order it. Write code that decides whether the order can go ahead, and that explains every problem if it cannot.

The real prompt is loose on purpose. The interviewer expects you to settle the exact rules before you code. In a drill, ask your questions first, and then compare them with the Assumptions at the end of this file.

These parts come from the source:

- A cart is made of lines. A line has at least an item ID (or SKU) and a quantity.
- Stock and the smallest and largest allowed quantity belong to the item. They come with the item data or from a mock catalog or inventory service.
- You must cover at least three kinds of rule. The quantity must make sense, the item must be available, and the item's own minimum and maximum must hold.
- The answer is a boolean or a structured result with errors per item. You must ask which one is wanted. This bank asks for the structured result first.
- You should be ready to discuss the form of the rules, who owns the data and how the customer sees the errors.

Write these public names:

- `CartLine(item_id, quantity)` is one line of the cart.
- `ItemInfo(item_id, stock, min_quantity=1, max_quantity=None, available=True)` is the catalog's data for one item. `None` means that there is no maximum.
- `ValidationError(item_id, code, message)` is one problem. Its `item_id` is `None` when the problem concerns the whole cart.
- `ValidationResult(errors=(), retryable=False)` holds a tuple of errors, and its property `is_valid` is true when there are none.
- `check_cart(cart, items, extra_checks=())` returns a `ValidationResult`. Here `items` maps an item ID to its `ItemInfo`.
- `CartValidator(catalog, extra_checks=()).validate(cart)` does the same with item data from a service. The service has the method `fetch_items(item_ids)`. It returns a mapping without the IDs that it does not know, and it raises `CatalogUnavailableError` when it cannot answer.
- `MockCatalog(items, is_down=False)` is an in-memory service of that form.

| Code | Meaning |
|---|---|
| `EMPTY_CART` | The cart has no lines. |
| `INVALID_QUANTITY` | At least one line for this item asks for less than 1. |
| `UNKNOWN_ITEM` | The catalog has no such item. |
| `ITEM_UNAVAILABLE` | The item is turned off, or its stock is 0. |
| `BELOW_MINIMUM` | The requested quantity is under the item's minimum. |
| `ABOVE_MAXIMUM` | The requested quantity is over the item's maximum. |
| `INSUFFICIENT_STOCK` | The item can be ordered, but there is less stock than requested. |
| `CATALOG_UNAVAILABLE` | The item data could not be loaded. |

## Examples

The source shows no examples. All of these are ours. They use this catalog:

| Item | Stock | Minimum | Maximum | Available |
|---|---|---|---|---|
| `burger` | 10 | 1 | 5 | yes |
| `cookie` | 100 | 6 | 24 | yes |
| `soda` | 3 | 1 | none | yes |
| `salad` | 0 | 1 | none | yes |
| `soup` | 8 | 1 | none | no |

1. `[(burger, 2), (cookie, 6)]` is valid and has no errors.
2. `[(burger, 3), (soda, 1), (burger, 3)]` gives `(burger, ABOVE_MAXIMUM)`, because the cart asks for 6 burgers in total.
3. `[(cookie, 2), (salad, 1), (burger, 0), (pizza, 1), (soda, 4)]` gives five errors in this order: `(cookie, BELOW_MINIMUM)`, `(salad, ITEM_UNAVAILABLE)`, `(burger, INVALID_QUANTITY)`, `(pizza, UNKNOWN_ITEM)`, `(soda, INSUFFICIENT_STOCK)`.
4. `[]` gives `(None, EMPTY_CART)`.

## Constraints

The source states no limits. These are ours:

- An item ID is a string with at least one character that is not a space. A quantity is an `int`. `CartLine` raises `ValueError` for anything else, including `True`, `1.0` and `"2"`.
- A quantity of zero or less is allowed in a `CartLine`, and it is reported as an error in the result.
- In `ItemInfo`, stock is at least 0, the minimum is at least 1, and the maximum is `None` or at least the minimum. Other values raise `ValueError`.
- Aim to check a cart of 100,000 lines within about one second.
- `validate` calls the service at most once per cart. It asks for each ID once, in the order of first appearance. It makes no call for an empty cart.

## Variants

The source lists no separate variants. It does allow a boolean answer, and the other variant is ours.

1. **Boolean answer:** The interviewer only wants yes or no. Write `is_orderable_cart(cart, items)`.
2. **Extra checks (ours):** A merchant wants its own rule, such as cookies in packs of 6. The caller passes functions in `extra_checks`. Each one takes the `ItemInfo` and the total quantity, and it returns a `ValidationError` or `None`. They run after the standard checks, in the given order.

## Follow-ups

1. (From the source) The catalog or inventory service is down during checkout. What does the customer see, and what do you record?
2. (From the source) Who owns the stock and the limits, and where should loading that data happen?
3. (From the source) How should errors reach the customer?
4. (Ours) The cart passes, and the last item is sold one second later. What does your check guarantee?
5. (Ours) The rules now depend on the store, the time of day or the whole cart. What changes?
6. (Ours) Some items are sold by weight. What changes?

## Assumptions

1. **Empty cart:** It cannot be ordered, so it gives one `EMPTY_CART` error.
2. **Repeated lines:** Lines with the same ID are added together before the minimum, maximum and stock are checked.
3. **Quantity rule:** Each line must ask for at least 1. This is checked on each line and not on the sum, so 3 and -1 is an error.
4. **Bad quantity:** An item with a bad line gets one `INVALID_QUANTITY` error, however many of its lines are bad. Its minimum, maximum, stock and extra checks are skipped. An unknown or unavailable item is still reported.
5. **Exact limits:** A total equal to the minimum, the maximum or the stock is allowed.
6. **All errors:** The result lists every problem and does not stop at the first. Items come in the order of first appearance. For one item, the order is quantity, unknown, unavailable, minimum, maximum, stock and then extra checks.
7. **Unavailable item:** It gets `ITEM_UNAVAILABLE` and no `INSUFFICIENT_STOCK`. Its minimum, maximum and extra checks still run.
8. **Unknown item:** It gets `UNKNOWN_ITEM`, and no limit is checked. This is different from a service that is down.
9. **Service failure:** `validate` returns one `CATALOG_UNAVAILABLE` error with `item_id` set to `None` and `retryable` set to true. It logs one error that names the catalog, on the logger `cart_validation`. It does not retry by itself. Every other result has `retryable` set to false.
10. **Unexpected exceptions:** Any other exception from the service is a bug, and it reaches the caller.
11. **Item IDs:** They are compared exactly, so `Burger` and `burger` are different.
12. **Messages:** Every error has a message in plain words. A minimum, maximum or stock message contains the limit. Callers must branch on the code and never on the message.
13. **Wrong catalog entry:** If the entry for one ID describes another ID, the code raises `ValueError`.
