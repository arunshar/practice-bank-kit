# j012: Transaction fee calculator

**Kind:** coding | **Topic:** arrays, hashing and prefix sums | **Difficulty:** easy | **Roles:** SWE | **Level:** untagged | **Round:** phone screen or technical screen, 45 minutes | **Reported:** Oct 2026 (last asked 21 Oct 2026), also Aug 2026 | **Mentions:** 5

**Source:** a reported Stripe interview (Oct 2026). The page gives the rules and rate tables of all three parts, the expected outputs and the function signatures. It does not print the input rows, so the input table below is rebuilt from the amounts, countries and statuses that its explanations name.

## Problem

You receive payments as one CSV string. The first row is a header, and every later row is one payment. The columns are:

`id, reference, amount, currency, date, merchant_id, buyer_country, transaction_type, payment_provider, status`

- `amount` is a whole number of cents, so `1000` means 10.00.
- `payment_provider` is `card`, `klarna` or `bank_transfer`.
- `status` is a value such as `payment_completed`, `payment_failed` or `payment_pending`.

Work out Stripe's fee for each payment. Return a CSV string with the header `id,transaction_type,payment_provider,fee` and one line per payment, in input order. A fee rule is a percent rate plus a fixed number of cents. Every final fee is rounded down to a whole cent.

The problem arrives in three parts. The source uses the name `calculate_fees` for Parts 1 and 3. This bank gives each part its own name so that all three can live in one file.

**Part 1:** Write `calculate_basic_fees(csv_data) -> str`. The fee is `amount * rate + fixed`, rounded down. The rule depends on the provider only.

| provider | rate | fixed (cents) |
|---|---|---|
| card | 2.9% | 30 |
| klarna | 3.5% | 50 |
| bank_transfer | 0.8% | 0 |

**Part 2:** Write `get_fee_config(country, provider) -> (rate, fixed)` and `calculate_regional_fees(csv_data) -> str`. Only a `payment_completed` row is charged, and any other row gets a fee of 0. Buyers in Ireland (`ie`) get the cheaper rules below. Every other case uses the Part 1 table.

| provider in `ie` | rate | fixed (cents) |
|---|---|---|
| card | 1.9% | 20 |
| klarna | 2.5% | 40 |

**Part 3:** Write `calculate_discounted_fees(csv_data, country_fees) -> str`. Merchants now earn a discount as their number of completed payments grows, and the rate table is an argument.

- Rows are handled in input order. If a merchant has `c` completed payments before this row, a completed row is its payment number `c + 1`, and that number picks the discount. Failed and pending rows cost 0 and do not change `c`.
- The fee is `(amount * rate + fixed) * (1 - discount)`, rounded down once at the end.
- `country_fees` maps a country to its providers, and each provider to a `(rate, fixed)` pair. A country that is absent uses the `"default"` entry. A provider that is absent inside a listed country also uses the `"default"` entry.

Also write `discount_percent(position) -> int`, which returns the percent in this table and raises `ValueError` for a position below 1. This helper is our addition.

| completed payment number | discount |
|---|---|
| 1 to 10 | 0% |
| 11 to 50 | 10% |
| 51 to 100 | 15% |
| 101 and above | 20% |

```python
country_fees = {
    "ie":      {"card": (0.019, 20), "klarna": (0.025, 40), "bank_transfer": (0.006, 0)},
    "de":      {"card": (0.025, 25), "klarna": (0.030, 45), "bank_transfer": (0.007, 0)},
    "fr":      {"card": (0.027, 28), "klarna": (0.032, 48), "bank_transfer": (0.008, 0)},
    "default": {"card": (0.029, 30), "klarna": (0.035, 50), "bank_transfer": (0.008, 0)},
}
```

The same tables are ready to use as `STANDARD_FEES`, `REGIONAL_FEES` and `COUNTRY_FEES`.

## Examples

The expected outputs of Examples 1 to 3 come from the source. In the shared input, the references, currencies, dates and merchant ids are ours. The country of `py_2` is also ours, because the source does not give it.

```text
id,reference,amount,currency,date,merchant_id,buyer_country,transaction_type,payment_provider,status
py_1,ref_1,1000,eur,2026-01-05,m_1,ie,payment,card,payment_completed
py_2,ref_2,2500,usd,2026-01-05,m_1,us,payment,card,payment_failed
py_3,ref_3,3400,eur,2026-01-06,m_2,ie,payment,klarna,payment_completed
py_4,ref_4,5000,eur,2026-01-06,m_2,fr,payment,bank_transfer,payment_completed
```

**Example 1 (Part 1):** The second fee is 102.5 before it is rounded down.

```text
id,transaction_type,payment_provider,fee
py_1,payment,card,59
py_2,payment,card,102
py_3,payment,klarna,169
py_4,payment,bank_transfer,40
```

**Example 2 (Part 2):** The input gains a fifth row, a pending `ie` card payment `py_5` of 2000 cents.

```text
id,transaction_type,payment_provider,fee
py_1,payment,card,39
py_2,payment,card,0
py_3,payment,klarna,125
py_4,payment,bank_transfer,40
py_5,payment,card,0
```

**Example 3 (Part 3):** A completed `ie` card payment of 1500 cents is the merchant's 11th. The base fee is 48.5, the discounted fee is 43.65, and the answer is 43.

**Example 4 (Part 3, ours):** One merchant has 102 completed `fr` bank transfers of 100000 cents each. The fee is 800 for the first 10, 720 for the next 40, 680 for the next 50, and 640 for the last 2.

## Constraints

- The source gives no size limits. It expects the standard library only, with no pandas.
- The source names three edge cases to guard: an empty input string, a provider that is missing from the fee table, and a malformed or short row.
- The output format must match exactly, including the end of the last line.

## Variants

1. **Rule by status:** A minority of candidates report a rule table that also depends on the status, with smaller fees such as 51 for a card payment and 101 for a klarna payment. The source gives no rates for it. Write `calculate_status_fees(csv_data, rules) -> str`, where `rules` maps `(country, provider, status)` to `(rate, fixed)`. The function signature and its fallback rule are ours.

## Follow-ups

The first three are questions that the source tells candidates to ask about Part 3. The last three are ours.

1. Is the discount applied before or after rounding? Support the other choice with `round_first=True`, which rounds the base fee down before the discount and rounds down again after it.
2. Do sales in several countries count toward one total for the merchant? Support a separate count for each merchant and buyer country with `per_country=True`.
3. Does the count ever reset, for example each month? Support a calendar-month reset with `reset_monthly=True`.
4. Is it safe to compute the fee with binary floats and `int()`?
5. How would you process a file that is too large for memory, or several files in parallel?
6. How would you add new pricing rules without editing the function each time?

## Assumptions

- **Rounding:** Every fee rounds toward zero. All terms are non-negative, so this equals the floor. The arithmetic is exact on the decimal rate as written, so a fee that is exactly 27 cents stays 27.
- **Discount order:** The discount comes first and the rounding comes last, as the source's formula shows.
- **Tier edges:** Payment 10 has no discount and payment 11 has 10%. Payment 50 has 10% and payment 51 has 15%. Payment 100 has 15% and payment 101 has 20%.
- **Tier table heading:** The source labels the tier column as the count so far, but its worked example gives the 11th payment 10%. We follow the example, so the number includes the current payment.
- **Count scope:** One count per merchant covers all countries and never resets, unless a flag says otherwise. A merchant is identified by its exact `merchant_id`.
- **Rule key:** The source says that rules are keyed by country, provider and status. Its tables vary by country and provider only, and the status decides whether a fee applies.
- **Ireland bank transfer:** Part 2 lists no `ie` rule for `bank_transfer`, so it uses the standard 0.8%. Part 3 uses 0.6% from the passed table.
- **Transaction type:** The listing says that the fee depends on the payment type, but the page gives no such rule. The type is only copied to the output.
- **Status:** Part 1 charges every row. In Parts 2 and 3 any status other than exactly `payment_completed` costs 0, and this includes a status that the page does not list.
- **Zero amount:** A completed payment of 0 cents still pays the fixed fee.
- **Empty input:** An empty or blank string, or a header alone, returns the output header alone.
- **Output ending:** Lines are joined with `\n`, and no newline follows the last line.
- **Header:** Columns are found by name, so their order may change and extra columns are ignored. A missing or repeated column raises `ValueError`.
- **Rows:** Blank lines are skipped, and spaces around a cell are removed. A row with too few or too many cells raises `ValueError`. A quoted cell may hold a comma, and the output quotes it again. A comma or the end of the line must directly follow a closing quote, so a space there raises `ValueError`.
- **Amount:** It must be ASCII digits only. A negative, fractional, empty or non-ASCII amount raises `ValueError` on every row, paid or not.
- **Unknown provider:** It raises `ValueError` when a rule is needed. Part 1 needs a rule on every row. Parts 2 and 3 need one only on completed rows.
- **Blank merchant:** In Part 3 a completed row with an empty `merchant_id` raises `ValueError`.
- **Fee table:** A negative rate or fixed fee raises `ValueError` when it is used. Country and provider names match exactly, so `IE` is not `ie`.
- **Status variant:** The lookup tries the row's country and then `"default"`, with the same provider and status. A missing rule raises `ValueError`, so a free status needs an explicit `(0, 0)` rule.
- **Dates:** The source shows no date format. We use `YYYY-MM-DD` with ASCII digits and leading zeros. The date is read only for a completed row when `reset_monthly` is on, and any other shape raises `ValueError`.
