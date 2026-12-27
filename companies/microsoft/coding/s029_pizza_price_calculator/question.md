# s029: Pizza price calculator and how to grow it into a real shop

**Metadata:** kind coding, topic arrays, hashing and prefix sums, roles SWE (Software Engineer), level untagged, round onsite coding, reported month Oct 2026, mentions 1, difficulty easy, frequency single report.

**Source:** a reported Microsoft interview (Oct 2026). The task, the prices, three examples and two follow-up questions were available. The source's own approach and its follow-up answers were not available, so the answers in this folder are ours.

## Problem

Write a function that returns the price of one pizza in dollars.

```python
def calculate_pizza_price(size: str, toppings: list, premium_crust: bool) -> float | None
```

- The size sets the base price. A small costs 5, a medium costs 10, and a large costs 15.
- Every topping adds 2, whatever it is.
- A premium crust adds 5.
- The function returns `None` when the size is not one of the three.
- The list of toppings can be empty.

The function is only the start of the round. The interviewer then asks how it would grow into real software, so leave time for that discussion.

## Examples

The source gives the first three rows and names only the number of toppings. The topping names and the last two rows were added for this bank.

| `size` | `toppings` | `premium_crust` | Sum | Result |
| --- | --- | --- | --- | --- |
| `"medium"` | `["ham", "olive"]` | `True` | 10 + 4 + 5 | `19.0` |
| `"small"` | `["ham"]` | `False` | 5 + 2 | `7.0` |
| `"large"` | `["ham", "olive", "basil", "corn"]` | `True` | 15 + 8 + 5 | `28.0` |
| `"small"` | `[]` | `False` | 5 | `5.0` |
| `"xl"` | `["ham"]` | `True` | none | `None` |

## Constraints

The source states no limits. The number of toppings is assumed to fit in memory.

## Variants

The source shows no variants. The one below was added for this bank, and it turns the ideas named in the first follow-up into code.

**Configurable, itemized quote:** The shop wants to change prices without a code change, and it wants a receipt. Money is held in whole cents.

- `load_price_book(text)` reads a JSON document into a `PriceBook`. The document has the keys `version`, `sizes`, `toppings`, `crusts` and `tax_basis_points`. The three menus map a name to a price in cents.
- `quote_order(pizzas, book)` returns a `Quote` for a list of `Pizza` values. The quote holds the price version, one line per charge, the subtotal, the tax and the total.
- `format_cents(cents)` returns a string such as `"$19.00"`.

Example, added for this bank: ham costs 200, olive costs 150, a medium costs 1000, a premium crust costs 500, and tax is 825 basis points (8.25 percent). A medium pizza with ham, olive and a premium crust has a subtotal of 1850, a tax of 153 and a total of 2003.

## Follow-ups

The first two come from the source. The others were added for this bank.

1. Now imagine employees at a shop typing in customer orders through a screen. What would you change before they rely on this code? The source expects you to cover the split between screen and pricing, tests, configurable rules, and how money is stored.
2. Would you build a small microservice for pricing?
3. How would you add deals, such as "two for one on Tuesdays"?
4. The price changes while a customer is ordering. Which price applies?
5. Is `None` a good way to report an invalid size?

## Assumptions

- **Size matching:** The match is exact, so `"Medium"` and `" small"` are invalid. The source does not settle this. A size that is not a string also returns `None`.
- **Order of checks:** The size is checked first. An invalid size returns `None` even when another argument is also wrong.
- **Topping names:** The base function does not check names, because the source gives no topping menu. The quote does check them.
- **Repeated toppings:** Each entry in the list is charged, so double ham costs two toppings.
- **Wrong types:** With a valid size, `toppings` must be a list or tuple and `premium_crust` must be a `bool`. Anything else raises `ValueError`.
- **Quote errors:** An empty order raises `ValueError`. So does a size, topping or crust that the price book does not hold.
- **Quote lines:** Each pizza gives a size line, then its topping lines in the given order, then a crust line. A free item keeps its line with 0 cents.
- **Tax:** Tax is computed once on the order subtotal, and exactly half a cent rounds up. A real shop must follow its local tax rule.
- **Price book rules:** Prices and tax are whole numbers of at least 0. The sizes and crusts cannot be empty, but the toppings can. A missing, extra or repeated key raises `ValueError`.
