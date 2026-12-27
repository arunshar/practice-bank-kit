# d052: Storefront with product management and a shopping cart

**Kind:** coding | **Topic:** arrays, hashing and prefix sums | **Roles:** untagged | **Level:** untagged | **Round:** phone interview, about 45 minutes | **Reported month:** untagged | **Mentions:** 1

**Source:** a reported DoorDash interview (month not given). The page gives a short list of requirements. It adds practice assumptions that it says were not reported from the interview. Its hint and solution panels were not open.

## Problem

Build a small online storefront. In the interview this is a browser exercise in React, using function components and Hooks. It does not read standard input or write standard output.

The reported requirements are these.

1. A user can add, update and delete products, and each product is found by its id.
2. The page shows the quantity and the price of each product.
3. A user can put products into a shopping cart.
4. You discuss how the page performs when the catalog holds thousands of products.

**What to write for Python practice:** Model the state behind the page, so that tests can check it. A product is a dict `{"id", "name", "price", "quantity"}`. The `price` is a whole number of cents, and the `quantity` is the stock on hand. Implement these calls (the names are mine).

| Call | Result |
|---|---|
| `Storefront()` | an empty store with an empty cart |
| `add_product(product)` | stores a new product |
| `update_product(product_id, changes)` | changes `name`, `price` or `quantity` |
| `delete_product(product_id)` | removes the product |
| `add_to_cart(product_id)` | puts one more unit in the cart |
| `cart_quantity(product_id)` | units of that product in the cart |
| `cart_count`, `cart_total` | total units and total cents in the cart |
| `snapshot()` | `{"products": [...], "cartCount": int, "cartTotal": int}` |
| `dispatch(action)` | applies one action, returns None or an error message |
| `run_actions(actions)` | applies a list of actions to a new store and returns its snapshot |

A call that breaks a rule raises `ValueError` and changes nothing.

The four action shapes are below. The shape of `addProduct` comes from the source, and the other three are mine.

| Action | Fields |
|---|---|
| `addProduct` | `product` |
| `updateProduct` | `id`, `changes` |
| `deleteProduct` | `id` |
| `addToCart` | `id` |

## Examples

**Example 1, from the source:**

Input:

```json
{"actions":[{"type":"addProduct","product":{"id":"p1","name":"Apple","price":250,"quantity":2}}]}
```

Output:

```json
{"products":[{"id":"p1","name":"Apple","price":250,"quantity":2}],"cartCount":0,"cartTotal":0}
```

**Example 2, from the source (acceptance case):** Add the product `p1` above, then add it to the cart twice. The cart holds two units and the total is 500 cents. A third add to the cart is rejected.

**Example 3, mine:** Continue from example 2.

| Step | Result |
|---|---|
| Change the price of `p1` to 300. | The total becomes 600. |
| Change the stock of `p1` to 1. | The cart holds one unit and the total is 300. |
| Delete `p1`. | The cart is empty. |

## Constraints

These rules are needed to write the code. The page offers rules 1 to 5 as practice assumptions, so they are not confirmed interview requirements. Rules 6 onward are mine.

1. Ids are unique. Adding an id that exists is an error, and the old product stays.
2. An update may change the name, price and stock. Deleting an unknown id does nothing.
3. Adding to the cart raises that product's cart quantity by one, and never above the stock.
4. Deleting a product also removes it from the cart.
5. The page shows the cart item count and total price. Checkout is not required.
6. When the stock drops below the cart quantity, the cart quantity drops to the new stock. A stock of 0 removes the cart line.
7. `cartCount` counts units, and `cartTotal` uses current prices.
8. Price and stock are whole numbers of 0 or more. The id and name are strings that are not blank.
9. Updating an unknown id, changing an id, naming an unknown field or adding an unknown id to the cart is an error.
10. Products are listed in the order they were added.
11. `dispatch` returns a message when a rule rejects an action. It raises `ValueError` for an unknown action type or a missing field. `run_actions` skips rejected actions.

Functional tests use a small catalog. The performance talk assumes about 5,000 products, and the report gives no upper bound.

## Variants

No variants were reported.

## Follow-ups

1. How does the page perform when the catalog holds thousands of products? (reported)

## Assumptions

Items 1 to 6 restate the page's practice assumptions, so they are **not confirmed**. Items 7 onward are my choices.

1. A product is `{id, name, price, quantity}`. The quantity is the stock on hand, and the price is in integer cents.
2. Ids are unique. Adding an id that exists is an error, and the old product stays as it was.
3. An update may change the name, price and stock. Deleting an unknown id does nothing and is not an error.
4. Adding to the cart raises that product's cart quantity by one, and never above the stock.
5. Deleting a product also removes it from the cart.
6. The page shows the cart item count and total price, and there is no checkout.
7. **Stock lowered below the cart:** The cart quantity drops to the new stock. A new stock of 0 removes the cart line. Raising the stock later does not restore dropped units.
8. **Stock and the cart:** Adding to the cart does not lower the displayed stock. A cart quantity equal to the stock is allowed, and the next add is rejected.
9. **Item count:** `cartCount` counts units, so two apples count as 2.
10. **Price changes:** The cart total uses the current price.
11. **Zero values:** A price of 0 is valid. A stock of 0 is valid, and such a product cannot be added to the cart.
12. **Valid fields:** The id and name are strings that are not blank. A new product has exactly the four fields. Booleans and floats are not whole numbers here. Ids are compared exactly, so `p1` and `P1` differ.
13. **Bad updates:** Updating an unknown id, changing the id or naming an unknown field is an error. An update applies all of its fields or none. An empty update changes nothing.
14. **Unknown product in the cart:** Adding an unknown id to the cart is an error.
15. **Order:** Products are listed in the order they were added. An update keeps the position. A product that is deleted and added again goes to the end.
16. **Actions:** `dispatch` returns a message when a rule rejects a well-formed action. It raises `ValueError` for an unknown action type or a missing field. `run_actions` skips rejected actions and continues.
17. **Copies:** Changing a dict after you pass it in, or changing a returned snapshot, does not change the store.
