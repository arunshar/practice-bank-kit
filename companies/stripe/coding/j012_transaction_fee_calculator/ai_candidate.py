"""Transaction fee calculator.

Reads payments from a CSV string and returns a CSV string with one fee per payment.
Covers the flat provider table, the regional table, the volume discount per merchant,
and the variant whose rules also depend on the payment status.
"""
from __future__ import annotations

import csv
import io
from collections import defaultdict
from collections.abc import Iterable, Mapping
from datetime import datetime
from fractions import Fraction

FeeRule = tuple[float, int]  # (rate, fixed fee in cents)
CountryFees = Mapping[str, Mapping[str, FeeRule]]
StatusRules = Mapping[tuple[str, str, str], FeeRule]

COLUMNS = ("id", "reference", "amount", "currency", "date", "merchant_id",
           "buyer_country", "transaction_type", "payment_provider", "status")
OUTPUT_COLUMNS = ("id", "transaction_type", "payment_provider", "fee")
COMPLETED = "payment_completed"

STANDARD_FEES: dict[str, FeeRule] = {
    "card": (0.029, 30), "klarna": (0.035, 50), "bank_transfer": (0.008, 0)}
REGIONAL_FEES: dict[tuple[str, str], FeeRule] = {
    ("ie", "card"): (0.019, 20), ("ie", "klarna"): (0.025, 40)}
COUNTRY_FEES: dict[str, dict[str, FeeRule]] = {
    "ie": {"card": (0.019, 20), "klarna": (0.025, 40), "bank_transfer": (0.006, 0)},
    "de": {"card": (0.025, 25), "klarna": (0.030, 45), "bank_transfer": (0.007, 0)},
    "fr": {"card": (0.027, 28), "klarna": (0.032, 48), "bank_transfer": (0.008, 0)},
    "default": {"card": (0.029, 30), "klarna": (0.035, 50), "bank_transfer": (0.008, 0)},
}

# (last payment number in the tier, discount in percent)
DISCOUNT_TIERS = ((10, 0), (50, 10), (100, 15))
TOP_DISCOUNT = 20


def _read_rows(csv_data: str) -> list[dict[str, str]]:
    """Parse the CSV text into one dict per payment, keyed by column name."""
    reader = csv.reader(io.StringIO(csv_data, newline=""), skipinitialspace=True, strict=True)
    try:
        lines = [(reader.line_num, [cell.strip() for cell in raw]) for raw in reader]
    except csv.Error as error:
        raise ValueError(f"line {reader.line_num}: {error}") from error
    lines = [(number, cells) for number, cells in lines if cells not in ([], [""])]
    if not lines:
        return []

    _, header = lines[0]
    missing = [name for name in COLUMNS if name not in header]
    if missing:
        raise ValueError(f"missing columns: {', '.join(missing)}")
    if len(set(header)) != len(header):
        raise ValueError("the header repeats a column")

    rows = []
    for number, cells in lines[1:]:
        if len(cells) != len(header):
            raise ValueError(f"line {number}: expected {len(header)} cells, got {len(cells)}")
        rows.append(dict(zip(header, cells)))
    return rows


def _parse_amount(text: str) -> int:
    """Return the amount in cents."""
    if not (text.isascii() and text.isdigit()):
        raise ValueError(f"amount must be a whole number of cents, got {text!r}")
    return int(text)


def _parse_month(text: str) -> tuple[int, int]:
    """Return (year, month) of a YYYY-MM-DD date."""
    if len(text) != 10 or not text.isascii():
        raise ValueError(f"date must look like YYYY-MM-DD, got {text!r}")
    day = datetime.strptime(text, "%Y-%m-%d")
    return day.year, day.month


def _base_fee(amount: int, rule: FeeRule) -> Fraction:
    """Return amount * rate + fixed as a fraction of a cent, before any rounding."""
    rate, fixed = rule
    if rate < 0 or fixed < 0:
        raise ValueError(f"a fee rule must not be negative, got {rule!r}")
    return amount * Fraction(rate) + Fraction(fixed)


def _write_rows(rows: Iterable[dict[str, str]], fees: Iterable[int]) -> str:
    """Build the output CSV without a trailing newline."""
    out = io.StringIO()
    writer = csv.writer(out, lineterminator="\n")
    writer.writerow(OUTPUT_COLUMNS)
    for row, fee in zip(rows, fees):
        writer.writerow([row["id"], row["transaction_type"], row["payment_provider"], fee])
    return out.getvalue().removesuffix("\n")


def calculate_basic_fees(csv_data: str) -> str:
    """Part 1: charge every payment the standard fee of its provider."""
    rows = _read_rows(csv_data)
    fees = []
    for row in rows:
        amount = _parse_amount(row["amount"])
        provider = row["payment_provider"]
        if provider not in STANDARD_FEES:
            raise ValueError(f"unknown payment_provider {provider!r}")
        fees.append(int(_base_fee(amount, STANDARD_FEES[provider])))
    return _write_rows(rows, fees)


def get_fee_config(country: str, provider: str) -> FeeRule:
    """Return the regional rule if there is one, and the standard rule otherwise."""
    rule = REGIONAL_FEES.get((country, provider)) or STANDARD_FEES.get(provider)
    if rule is None:
        raise ValueError(f"unknown payment_provider {provider!r}")
    return rule


def calculate_regional_fees(csv_data: str) -> str:
    """Part 2: charge completed payments the regional fee, and all others nothing."""
    rows = _read_rows(csv_data)
    fees = []
    for row in rows:
        amount = _parse_amount(row["amount"])
        if row["status"] == COMPLETED:
            rule = get_fee_config(row["buyer_country"], row["payment_provider"])
            fees.append(int(_base_fee(amount, rule)))
        else:
            fees.append(0)
    return _write_rows(rows, fees)


def discount_percent(position: int) -> int:
    """Return the discount in percent for a merchant's completed payment number `position`."""
    if position < 1:
        raise ValueError("position counts from 1")
    for last, percent in DISCOUNT_TIERS:
        if position <= last:
            return percent
    return TOP_DISCOUNT


def _country_rule(country_fees: CountryFees, country: str, provider: str) -> FeeRule:
    """Return the rule for this country and provider, using the default entry as a fallback."""
    providers = country_fees.get(country) or country_fees.get("default", {})
    rule = providers.get(provider)
    if rule is None:
        raise ValueError(f"no fee rule for country {country!r} and provider {provider!r}")
    return rule


def _count_key(row: dict[str, str], per_country: bool, reset_monthly: bool) -> tuple:
    """Return the key of the counter that this payment belongs to."""
    merchant = row["merchant_id"]
    if per_country:
        return merchant, row["buyer_country"]
    if reset_monthly:
        return merchant, *_parse_month(row["date"])
    return (merchant,)


def calculate_discounted_fees(csv_data: str, country_fees: CountryFees, *,
                              per_country: bool = False, reset_monthly: bool = False,
                              round_first: bool = False) -> str:
    """Part 3: charge completed payments with a volume discount per merchant.

    per_country keeps a separate count for each buyer country.
    reset_monthly starts the count again in each calendar month.
    round_first rounds the base fee down before the discount is applied.
    """
    rows = _read_rows(csv_data)
    completed: defaultdict[tuple, int] = defaultdict(int)
    fees = []
    for row in rows:
        amount = _parse_amount(row["amount"])
        if row["status"] != COMPLETED:
            fees.append(0)
            continue
        if not row["merchant_id"]:
            raise ValueError(f"completed payment {row['id']!r} has no merchant_id")

        rule = _country_rule(country_fees, row["buyer_country"], row["payment_provider"])
        fee = _base_fee(amount, rule)
        if round_first:
            fee = Fraction(int(fee))

        key = _count_key(row, per_country, reset_monthly)
        completed[key] += 1
        fees.append(int(fee * (100 - discount_percent(completed[key])) / 100))
    return _write_rows(rows, fees)


def calculate_status_fees(csv_data: str, rules: StatusRules) -> str:
    """Variant: take each fee from the (country, provider, status) rule."""
    rows = _read_rows(csv_data)
    fees = []
    for row in rows:
        amount = _parse_amount(row["amount"])
        provider, status = row["payment_provider"], row["status"]
        rule = rules.get((row["buyer_country"], provider, status))
        if rule is None:
            rule = rules.get(("default", provider, status))
        if rule is None:
            raise ValueError(f"no fee rule for {(row['buyer_country'], provider, status)}")
        fees.append(int(_base_fee(amount, rule)))
    return _write_rows(rows, fees)
