# j063: Merchant payout reserve calculator with per-source policies

**Kind:** coding. **Topic:** arrays, hashing and prefix sums. **Roles:** untagged. **Level:** untagged. **Round:** phone screen. **Reported month:** Nov 2026. **Mentions:** 1.

**Source:** a reported Stripe interview (Nov 2026).

## Problem

A payout service keeps back part of a merchant's money as a reserve. The merchant's current processing volume is split by source. You get a map from each source name to the amount that came from it.

You also get a map of policies. Each policy has a reserve rate in percent and a maximum reserve. The policy named `default` is always there.

Compute the merchant's total reserve.

- The reserve of a source is its amount times the rate of its policy.
- Each source's reserve is limited to the maximum of its policy. This limit applies to each source on its own, before you add the sources together.
- A source without a policy of its own, such as `sales`, uses the `default` policy.

The policies shown with the question are these.

| Source | Rate | Maximum reserve |
|---|---|---|
| subscriptions | 3% | 750 |
| advertising | 6% | 1200 |
| charity | 0% | 0 |
| default | 5% | 1000 |

The program reads standard input. The first line holds `n`, the number of volume lines. The next `n` lines hold `source amount`. The following line holds `m`, the number of policy lines. The next `m` lines hold `source rate_percent max_reserve`. The program prints the total with two decimals.

This page was labeled part 2. The text of part 1 was not available.

**Signatures used by the tests (my naming):** A `policies` map goes from a source name to a pair `(rate_percent, max_reserve)`. A `volume` map goes from a source name to an amount.

- `solve(text: str) -> str` takes the whole input and returns the line to print.
- `parse_input(text: str)` returns `(volume, policies)`.
- `calculate_reserve(volume, policies) -> Decimal` returns the total with two decimals.
- Variants 1 to 3 are `single_reserve(amount, rate_percent, max_reserve)`, `reserve_by_source(volume, policies)` and `reserve_rounded_per_source(volume, policies)`.
- Variant 4 is a class `ReserveAccount(policies)` with `add_volume(source, amount)`, `refund(source, amount)`, `set_policy(source, rate_percent, max_reserve)` and `total()`.

## Examples

**Example 1 (from the source):**

```text
2
subscriptions 10000
charity 2000
4
subscriptions 3 750
advertising 6 1200
charity 0 0
default 5 1000
```

Output:

```text
300.00
```

Subscriptions give 300 and charity gives 0.

The next three examples are mine. They use the four policies in the table.

| Volume | Output | Reason |
|---|---|---|
| `sales 1000` | `50.00` | `sales` uses the default rate of 5%. |
| `subscriptions 100000`, `advertising 100000` | `1950.00` | The two sources stop at 750 and 1200. |
| `sales 30000`, `events 30000` | `2000.00` | Each source stops at 1000 separately. |

## Constraints

- `n` and `m` are at most 100000.
- Source names hold no spaces, and they are case sensitive.
- Amounts are not negative. Rates and maximums are not negative either. All three may have a decimal part.
- The total is computed exactly and rounded once, at the end, to the nearest cent. An exact half cent rounds up. This rule is my choice, because the source gives none.
- A source may appear on several volume lines. Its amounts are added, and the maximum applies to that sum. This rule is also my choice.

## Variants

The source shows no variants beyond its part number. All of these are mine.

1. **One volume value (a reconstruction of part 1):** The merchant has one amount, one rate and one maximum. Return the reserve. The part 2 wording suggests this, but it is not confirmed.
2. **Breakdown by source:** Return the reserve held for each source.
3. **Round each source:** Round each source's reserve to the cent, half up, and then add the rounded values.
4. **Running account:** Volume arrives one record at a time, and a policy can change later. Report the current total after each change. A refund lowers a source's volume, and a refund larger than that volume raises `ValueError`.

## Follow-ups

The source shows no follow-ups. All of these are mine.

1. Why should the program not use binary floating point for this money?
2. Where should rounding happen, and how much can the two choices differ?
3. Volume now arrives as a stream. How do you keep the total current?
4. The `default` policy changes. Which sources must be updated, and what does that cost?
5. The volume file does not fit in memory. What do you do?
6. Refunds lower the volume of a source. What changes in your design?

## Assumptions

- **Part 1:** Its text is missing, so variant 1 is a reconstruction.
- **Rounding:** The exact total is rounded once, half up, to two decimals. Variant 3 shows the other choice.
- **Repeated volume source:** The amounts add up before the maximum applies.
- **Repeated policy source:** The input is ambiguous, so the program raises `ValueError`.
- **Missing default:** The program raises `ValueError`, even when every source has its own policy.
- **Bad values:** A negative or non-numeric amount, rate or maximum raises `ValueError`. Text must be plain ASCII digits with at most one decimal point.
- **Rates above 100:** The source gives no upper limit, so the program accepts them.
- **Boundary at the maximum:** A raw reserve equal to the maximum is kept as it is.
- **A volume source named default:** It uses the `default` policy like any other source.
- **Empty volume:** `n = 0` is accepted, and the total is `0.00`.
- **Input shape:** Blank lines are ignored. Missing or extra lines raise `ValueError`. So does a count above 100000.
