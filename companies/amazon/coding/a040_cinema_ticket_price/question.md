# a040: Extensible cinema ticket price calculator

**Kind:** coding | **Topic:** arrays, hashing and prefix sums | **Roles:** SWE | **Level:** untagged | **Round:** onsite coding | **Reported month:** Aug 2026 | **Mentions:** 1

**Source:** a reported Amazon interview (Aug 2026). The full question page was available. It gives the pricing formula and the kinds of input, but no prices, no worked examples and no class names.

## Problem

Design and write a small object model that works out the price of one cinema ticket. The interviewer will care about how easily the design accepts new kinds of input.

Four things decide the price:

- **Movie format:** It sets the base price. The formats today are standard, 3D and IMAX, and more will come.
- **Showtime:** It gives a multiplier. The slots today are morning, afternoon and night, and more will come.
- **Seat tier:** It gives a second multiplier. The tiers today are standard, premium and VIP, and more will come.
- **Add-ons:** A ticket has zero or more of them, and each one has a fixed price. Seat selection, extra legroom and a blanket are examples.

The price is:

```text
price = (base price + sum of add-on prices) x showtime multiplier x seat-tier multiplier
```

A new format, showtime, seat tier or add-on must not force you to rewrite the pricing logic that already works.

The tests use this interface. The names are mine, because the source leaves the interface to the candidate.

- `Ticket(movie_format, showtime, seat_tier, add_ons=())` describes one ticket by its labels.
- `PriceCatalog()` holds the prices and multipliers. Its methods are `add_format(name, price)`, `add_showtime(name, multiplier)`, `add_seat_tier(name, multiplier)` and `add_add_on(name, price)`.
- `PriceCalculator(catalog)` has the method `price(ticket)`, which returns a `Decimal`.

## Examples

The source gives no examples. The prices and the examples below are mine.

| Kind | Values |
|---|---|
| Formats | `standard` 10.00, `3D` 13.50, `IMAX` 18.00 |
| Showtimes | `morning` 0.80, `afternoon` 1.00, `night` 1.25 |
| Seat tiers | `standard` 1.00, `premium` 1.30, `VIP` 1.75 |
| Add-ons | `seat_selection` 2.00, `extra_legroom` 4.50, `blanket` 3.25 |

| Ticket | Exact value | Price |
|---|---|---|
| standard, afternoon, standard, no add-ons | 10.00 | `10.00` |
| IMAX, morning, VIP, no add-ons | 25.20 | `25.20` |
| 3D, night, premium, seat_selection and blanket | 30.46875 | `30.47` |
| IMAX, night, VIP, all three add-ons | 60.703125 | `60.70` |
| standard, night, standard, extra_legroom | 18.125 | `18.13` |

## Constraints

- The source gives no limits on the number of labels, the number of add-ons or the size of a price.
- The source does not state the currency precision or the rounding rule. It lists both as points to clarify.
- It also asks the candidate to clarify whether promotions and taxes are in scope.
- Prices are zero or more, and multipliers are above zero. This limit is my choice.

## Variants

The source lists no variants. These four are mine, and they turn its notes and likely next requests into code.

1. **Prices from configuration:** `catalog_from_config(config)` builds a catalog from a mapping with the keys `formats`, `showtimes`, `seat_tiers` and `add_ons`.
2. **A price that depends on the ticket:** Extra legroom should be free in a VIP seat. Every `add_...` method also accepts an instance of a `PriceRule` subclass, which implements the method `value_for(ticket)`.
3. **Showtime from the clock:** `ShowtimeSchedule(starts)` maps each slot name to its start time, and `slot_at(moment)` returns the slot name for a `datetime.time`.
4. **Promotions, taxes and orders:** `PriceCalculator(catalog, adjustments=(), places=2)` applies the adjustments in the given order after the formula. The adjustments are `PercentOff(percent)`, `AmountOff(amount)` and `SalesTax(percent)`. The method `order_total(tickets)` returns the price of several tickets.

## Follow-ups

The first two come from the preparation notes in the source. The others are mine.

1. Add one new movie format and one new add-on. Show that the calculator does not change.
2. How would you test this? Cover no add-ons, several add-ons, the boundary of each multiplier and currency rounding.
3. A new factor arrives, such as a weekend multiplier. What changes?
4. When would you write a class for a rule, and when is a configuration entry enough?
5. The business changes prices while customers are checking out. How do you keep a quoted price stable?
6. How would you support several currencies?

## Assumptions

- **Money type:** Prices and multipliers enter as `int`, `str` or `Decimal`. A `float` or a `bool` raises `ValueError`, because 0.1 has no exact binary form. A `Fraction` is accepted too, so a custom rule can return an exact share.
- **Number text:** A string holds ASCII digits with one optional decimal point between digits, such as `"10"` or `"0.80"`. Signs, spaces, exponents and digits from other scripts raise `ValueError`.
- **Precision and rounding:** The result has two decimal places by default. The calculation is exact, and it rounds once at the end. An exact half goes up, so 18.125 becomes 18.13.
- **Ranges:** A negative price raises `ValueError`. A multiplier of zero or less raises `ValueError`, because it is most likely a typing error. A free ticket belongs in a promotion. The same checks apply to the value that a custom rule returns.
- **Labels:** Labels are non-blank strings and must match exactly, including letter case. An unknown label in a ticket raises `ValueError` when the price is asked for.
- **Separate kinds:** The same label can exist in two kinds, such as the `standard` format and the `standard` tier.
- **Duplicate entries:** Adding a label twice within one kind raises `ValueError`, so a price is never replaced silently.
- **Repeated add-ons:** An add-on that appears twice on a ticket is charged twice. One plain string in place of a list of add-ons raises `ValueError`.
- **Late additions:** A calculator sees labels that are added to its catalog after the calculator was made.
- **Configuration:** All four keys must be present, and any other key raises `ValueError`. A kind may be empty.
- **Clock slots:** A slot includes its start time and ends just before the next start. The last slot of the day continues past midnight until the first start. Two slots with one start time raise `ValueError`, and so does an empty schedule. Times carry no time zone.
- **Promotions and taxes:** The base problem has neither. In Variant 4 a fixed discount stops at zero, a percentage discount lies between 0 and 100, and rounding still happens once, after the last adjustment.
- **Orders:** Each ticket is rounded first, and then the rounded prices are added. The total then equals the sum of the lines on the receipt. An empty order costs `0.00`.
