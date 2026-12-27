"""j012: Transaction fee calculator.

Three parts share one CSV reader, one exact fee formula and one CSV writer:
  Part 1  calculate_basic_fees        one rate per provider
  Part 2  calculate_regional_fees     completed rows only, cheaper rates for Ireland
  Part 3  calculate_discounted_fees   fee table as an argument, volume discount per merchant
The variant calculate_status_fees looks up a rule by country, provider and status.
"""
from __future__ import annotations

import csv
import io
from collections import defaultdict
from collections.abc import Iterable, Mapping
from datetime import datetime
from fractions import Fraction

FeeRule = tuple[float, int]  # (rate, fixed fee in cents), so 2.9% + 30 is (0.029, 30)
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


# ---------- shared helpers: read, price, write ----------

def _read_rows(csv_data: str) -> list[dict[str, str]]:
    """Turn the CSV text into one dict per data row, keyed by column name."""
    # newline="" leaves line endings to the csv module, so "\r\n" input works too.
    reader = csv.reader(io.StringIO(csv_data, newline=""), skipinitialspace=True, strict=True)
    header: list[str] | None = None
    rows: list[dict[str, str]] = []
    try:
        for raw in reader:
            cells = [cell.strip() for cell in raw]
            if cells in ([], [""]):  # a blank line carries no transaction
                continue
            if header is None:
                header = cells
                missing = [name for name in COLUMNS if name not in header]
                if missing or len(set(header)) != len(header):
                    raise ValueError(f"bad header: missing {missing} or a repeated column")
                continue
            if len(cells) != len(header):
                raise ValueError(f"line {reader.line_num}: expected {len(header)} cells, got {len(cells)}")
            rows.append(dict(zip(header, cells)))
    except csv.Error as error:
        raise ValueError(f"line {reader.line_num}: {error}") from error
    return rows


def _parse_amount(text: str) -> int:
    """Read a whole number of cents made of ASCII digits only."""
    if not text or any(ch not in "0123456789" for ch in text):
        raise ValueError(f"amount must be a non-negative whole number of cents, got {text!r}")
    return int(text)


def _parse_month(text: str) -> tuple[int, int]:
    """Return (year, month) of a YYYY-MM-DD date made of ASCII digits."""
    # strptime alone accepts "2026-1-5" and digits from other scripts.
    if len(text) != 10 or not text.isascii():
        raise ValueError(f"date must look like YYYY-MM-DD, got {text!r}")
    day = datetime.strptime(text, "%Y-%m-%d")
    return day.year, day.month


def _base_fee(amount: int, rule: FeeRule) -> Fraction:
    """amount * rate + fixed, with no rounding error."""
    rate, fixed = rule
    # str(0.029) is "0.029", so the fraction is exactly 29/1000. Fraction(0.029)
    # would copy the tiny binary error of the float instead.
    exact_rate, exact_fixed = Fraction(str(rate)), Fraction(str(fixed))
    if exact_rate < 0 or exact_fixed < 0:
        raise ValueError(f"a fee rule must not be negative, got {rule!r}")
    return amount * exact_rate + exact_fixed


def _write_rows(rows: Iterable[dict[str, str]], fees: Iterable[int]) -> str:
    """Build the output CSV. Lines are joined by a newline and none trails."""
    out = io.StringIO()
    writer = csv.writer(out, lineterminator="\n")
    writer.writerow(OUTPUT_COLUMNS)
    for row, fee in zip(rows, fees, strict=True):
        writer.writerow([row["id"], row["transaction_type"], row["payment_provider"], fee])
    return out.getvalue().removesuffix("\n")


# ---------- Part 1 ----------

def calculate_basic_fees(csv_data: str) -> str:
    """Part 1: Return the output CSV with the standard provider fee on every row."""
    rows = _read_rows(csv_data)
    fees = []
    for row in rows:
        provider = row["payment_provider"]
        if provider not in STANDARD_FEES:
            raise ValueError(f"unknown payment_provider {provider!r}")
        # All terms are non-negative, so int() is the floor.
        fees.append(int(_base_fee(_parse_amount(row["amount"]), STANDARD_FEES[provider])))
    return _write_rows(rows, fees)


# ---------- Part 2 ----------

def get_fee_config(country: str, provider: str) -> FeeRule:
    """Part 2: Return the (rate, fixed) pair for this country and provider."""
    if (country, provider) in REGIONAL_FEES:
        return REGIONAL_FEES[country, provider]
    if provider in STANDARD_FEES:
        return STANDARD_FEES[provider]
    raise ValueError(f"unknown payment_provider {provider!r}")


def calculate_regional_fees(csv_data: str) -> str:
    """Part 2: Return the output CSV with regional fees, and 0 for a payment that is not completed."""
    rows = _read_rows(csv_data)
    fees = []
    for row in rows:
        amount = _parse_amount(row["amount"])
        if row["status"] != COMPLETED:
            fees.append(0)
            continue
        rule = get_fee_config(row["buyer_country"], row["payment_provider"])
        fees.append(int(_base_fee(amount, rule)))
    return _write_rows(rows, fees)


# ---------- Part 3 ----------

def discount_percent(position: int) -> int:
    """Part 3: Return the discount in percent for a merchant's completed payment number `position`, counted from 1."""
    if position < 1:
        raise ValueError("position counts from 1")
    if position <= 10:
        return 0
    if position <= 50:
        return 10
    if position <= 100:
        return 15
    return 20


def _country_rule(country_fees: CountryFees, country: str, provider: str) -> FeeRule:
    """Use the country's own rule, then the default country's rule."""
    for key in (country, "default"):
        rule = country_fees.get(key, {}).get(provider)
        if rule is not None:
            return rule
    raise ValueError(f"no fee rule for country {country!r} and provider {provider!r}")


def calculate_discounted_fees(csv_data: str, country_fees: CountryFees, *,
                              per_country: bool = False, reset_monthly: bool = False,
                              round_first: bool = False) -> str:
    """Part 3: Return the output CSV with the volume discount of each merchant applied.

    The three flags answer the clarifying questions and are off in the base problem.
    per_country keeps one count per merchant and buyer country. reset_monthly starts
    a new count each calendar month. round_first floors the fee before the discount too.
    """
    rows = _read_rows(csv_data)
    completed_before: defaultdict[tuple, int] = defaultdict(int)
    fees = []
    for row in rows:
        amount = _parse_amount(row["amount"])
        if row["status"] != COMPLETED:
            fees.append(0)  # no fee, and the merchant's count does not move
            continue
        if not row["merchant_id"]:
            raise ValueError(f"completed transaction {row['id']!r} has no merchant_id")
        key: tuple = (row["merchant_id"],)
        if per_country:
            key += (row["buyer_country"],)
        if reset_monthly:
            key += _parse_month(row["date"])

        base = _base_fee(amount, _country_rule(country_fees, row["buyer_country"], row["payment_provider"]))
        if round_first:
            base = Fraction(int(base))
        # This row is payment number completed_before + 1.
        discount = discount_percent(completed_before[key] + 1)
        fees.append(int(base * (100 - discount) / 100))
        completed_before[key] += 1
    return _write_rows(rows, fees)


# ---------- Variant: the rule also depends on the status ----------

def calculate_status_fees(csv_data: str, rules: StatusRules) -> str:
    """Variant: Return the output CSV with each fee taken from the (country, provider, status) rule."""
    rows = _read_rows(csv_data)
    fees = []
    for row in rows:
        provider, status = row["payment_provider"], row["status"]
        for country in (row["buyer_country"], "default"):
            rule = rules.get((country, provider, status))
            if rule is not None:
                break
        else:
            raise ValueError(f"no fee rule for {(row['buyer_country'], provider, status)}")
        fees.append(int(_base_fee(_parse_amount(row["amount"]), rule)))
    return _write_rows(rows, fees)


if __name__ == "__main__":
    demo = (",".join(COLUMNS) + "\n"
            "py_1,ref_1,1000,eur,2026-01-05,m_1,ie,payment,card,payment_completed\n"
            "py_2,ref_2,2500,usd,2026-01-05,m_1,us,payment,card,payment_failed\n")
    print(calculate_basic_fees(demo))
    print(calculate_regional_fees(demo))
    print(calculate_discounted_fees(demo, COUNTRY_FEES))
