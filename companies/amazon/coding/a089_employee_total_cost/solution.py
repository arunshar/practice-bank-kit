"""Employer cost of an employee: salary, location, tax and benefits.

Money is a whole number of cents. Rates are whole basis points.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable, Mapping, Sequence

BASIS_POINTS = 10_000  # 10,000 basis points equal 100%.
GROUP_FIELDS = ("level", "title", "location")


class MissingEntryError(LookupError):
    """A table has no entry for the requested key."""


def _check_int(value: object, name: str, minimum: int | None = None) -> None:
    # bool is a subclass of int, so it needs its own test.
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError(f"{name} must be an integer, got {value!r}")
    if minimum is not None and value < minimum:
        raise ValueError(f"{name} must be at least {minimum}, got {value}")


def _check_name(value: object, name: str) -> None:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{name} must be a non-blank string, got {value!r}")


def _check_rate(value: object, name: str) -> None:
    _check_int(value, name, 0)
    if value > BASIS_POINTS:  # type: ignore[operator]
        raise ValueError(f"{name} must be at most {BASIS_POINTS}, got {value}")


def _round_half_up(scaled: int) -> int:
    """Turn cents times basis points (at least 0) into whole cents."""
    return (scaled + BASIS_POINTS // 2) // BASIS_POINTS


@dataclass(frozen=True)
class Employee:
    """One employee. Raise ValueError for a blank name or a bad salary."""

    employee_id: str
    base_salary_cents: int
    level: str
    title: str
    location: str

    def __post_init__(self) -> None:
        salary = self.base_salary_cents
        if isinstance(salary, bool) or not isinstance(salary, int) or salary < 0:
            raise ValueError(f"base_salary_cents must be an integer of 0 or more, got {salary!r}")
        for field in ("employee_id", "level", "title", "location"):
            value = getattr(self, field)
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{field} must be a non-blank string, got {value!r}")


@dataclass(frozen=True)
class CostBreakdown:
    """The parts of one employee's cost, in cents."""

    base_salary_cents: int
    tax_cents: int
    benefits_cents: int
    location_adjustment_cents: int
    extra_cents: int = 0

    @property
    def total_cents(self) -> int:
        """Return the sum of all the parts."""
        return (
            self.base_salary_cents
            + self.tax_cents
            + self.benefits_cents
            + self.location_adjustment_cents
            + self.extra_cents
        )


class BenefitsTable:
    """Benefits amounts in cents for each (level, title) pair."""

    def __init__(self, amounts: Mapping[tuple[str, str], int]) -> None:
        """Store the amounts. Raise ValueError for a bad key or amount."""
        for key, cents in amounts.items():
            if not isinstance(key, tuple) or len(key) != 2:
                raise ValueError(f"key must be (level, title), got {key!r}")
            _check_name(key[0], "level")
            _check_name(key[1], "title")
            _check_int(cents, "benefits", 0)
        self._amounts = dict(amounts)  # A copy, so later edits cannot leak in.

    def lookup(self, level: str, title: str) -> int:
        """Return the benefits in cents, or raise MissingEntryError."""
        try:
            return self._amounts[(level, title)]
        except KeyError:
            raise MissingEntryError(
                f"no benefits for level {level!r} and title {title!r}"
            ) from None


class NestedBenefitsTable:
    """Benefits amounts in cents, given as {level: {title: cents}}."""

    def __init__(self, amounts: Mapping[str, Mapping[str, int]]) -> None:
        """Store the amounts. Raise ValueError for a bad name or amount."""
        copied: dict[str, dict[str, int]] = {}
        for level, by_title in amounts.items():
            _check_name(level, "level")
            if not isinstance(by_title, Mapping):
                raise ValueError(f"level {level!r} needs a mapping of titles")
            for title, cents in by_title.items():
                _check_name(title, "title")
                _check_int(cents, "benefits", 0)
            copied[level] = dict(by_title)  # Copy the inner mappings too.
        self._amounts = copied

    def lookup(self, level: str, title: str) -> int:
        """Return the benefits in cents, or raise MissingEntryError."""
        try:
            return self._amounts[level][title]
        except KeyError:
            raise MissingEntryError(
                f"no benefits for level {level!r} and title {title!r}"
            ) from None


class LocationTable:
    """A signed amount in cents for each location."""

    def __init__(self, amounts_cents: Mapping[str, int]) -> None:
        """Store the amounts. Raise ValueError for a bad name or value."""
        for location, amount in amounts_cents.items():
            _check_name(location, "location")
            _check_int(amount, "amount")
        self._amounts = dict(amounts_cents)

    def adjustment(self, location: str, salary_cents: int) -> int:
        """Return the cents to add for the location, which may be negative.

        Raise MissingEntryError for an unknown location, and ValueError for a
        bad salary.
        """
        _check_int(salary_cents, "salary_cents", 0)
        try:
            return self._amounts[location]
        except KeyError:
            raise MissingEntryError(f"no entry for location {location!r}") from None


class PercentLocationTable:
    """A salary multiplier in basis points for each location."""

    def __init__(self, multipliers_bps: Mapping[str, int]) -> None:
        """Store the multipliers. Raise ValueError for a bad name or value."""
        for location, multiplier in multipliers_bps.items():
            _check_name(location, "location")
            _check_int(multiplier, "multiplier", 1)
        self._multipliers = dict(multipliers_bps)

    def adjustment(self, location: str, salary_cents: int) -> int:
        """Return the multiplied salary minus the salary, in cents.

        The multiplied salary is rounded first, with half a cent rounded up.
        Raise MissingEntryError for an unknown location, and ValueError for a
        bad salary.
        """
        _check_int(salary_cents, "salary_cents", 0)
        try:
            multiplier = self._multipliers[location]
        except KeyError:
            raise MissingEntryError(f"no entry for location {location!r}") from None
        return _round_half_up(salary_cents * multiplier) - salary_cents


class PercentageTax:
    """One tax rate, in basis points, for the whole salary."""

    def __init__(self, rate_bps: int) -> None:
        """Store the rate. Raise ValueError unless it is from 0 to 10,000."""
        _check_rate(rate_bps, "rate_bps")
        self._rate_bps = rate_bps

    def tax(self, salary_cents: int) -> int:
        """Return the tax in cents, with half a cent rounded up."""
        _check_int(salary_cents, "salary_cents", 0)
        return _round_half_up(salary_cents * self._rate_bps)


class BracketTax:
    """A tax whose rate depends on the part of the salary."""

    def __init__(self, brackets: Sequence[tuple[int, int]]) -> None:
        """Store (start_cents, rate_bps) pairs.

        Raise ValueError if there are no pairs, if the first start is not 0,
        if the starts do not strictly increase, or if a rate is out of range.
        """
        copied = list(brackets)
        if not copied:
            raise ValueError("at least one bracket is needed")
        previous = -1
        for start, rate in copied:
            _check_int(start, "start_cents", 0)
            _check_rate(rate, "rate_bps")
            if start <= previous:
                raise ValueError("bracket starts must strictly increase")
            previous = start
        if copied[0][0] != 0:
            raise ValueError("the first bracket must start at 0")
        self._brackets = copied

    def tax(self, salary_cents: int) -> int:
        """Return the tax in cents, with half a cent rounded up once."""
        _check_int(salary_cents, "salary_cents", 0)
        scaled = 0
        for i, (start, rate) in enumerate(self._brackets):
            if salary_cents <= start:
                break
            end = salary_cents
            if i + 1 < len(self._brackets):
                end = min(end, self._brackets[i + 1][0])
            scaled += (end - start) * rate
        return _round_half_up(scaled)


class CostCalculator:
    """Combine a tax policy, a benefits table and a location policy."""

    def __init__(
        self,
        tax_policy,
        benefits,
        locations,
        extra_parts: Sequence = (),
    ) -> None:
        """Store the parts.

        tax_policy is any object with tax(salary_cents). benefits is any object
        with lookup(level, title). locations is any object with
        adjustment(location, salary_cents). Each item of extra_parts is any
        object with amount(employee). All of these methods return cents.
        """
        self._tax_policy = tax_policy
        self._benefits = benefits
        self._locations = locations
        self._extra_parts = tuple(extra_parts)

    def _taxable_cents(self, salary_cents: int, adjustment_cents: int) -> int:
        """Return the amount that the tax applies to: the base salary."""
        return salary_cents

    def breakdown(self, employee: Employee) -> CostBreakdown:
        """Return every part of the employee's cost.

        Raise MissingEntryError if a table has no entry for the employee, and
        ValueError if the total would be below 0 or an extra part returns a
        value that is not an integer.
        """
        salary = employee.base_salary_cents
        adjustment = self._locations.adjustment(employee.location, salary)
        result = CostBreakdown(
            base_salary_cents=salary,
            tax_cents=self._tax_policy.tax(self._taxable_cents(salary, adjustment)),
            benefits_cents=self._benefits.lookup(employee.level, employee.title),
            location_adjustment_cents=adjustment,
            extra_cents=self._extra_cents(employee),
        )
        if result.total_cents < 0:
            raise ValueError(f"total cost is below 0 for {employee.employee_id!r}")
        return result

    def _extra_cents(self, employee: Employee) -> int:
        """Add up the extra parts, and refuse an amount that is not an integer."""
        total = 0
        for part in self._extra_parts:
            amount = part.amount(employee)
            _check_int(amount, "extra part amount")  # A float would leak in.
            total += amount
        return total

    def total_cost(self, employee: Employee) -> int:
        """Return the employer's total cost in cents."""
        return self.breakdown(employee).total_cents


class AdjustedSalaryTaxCalculator(CostCalculator):
    """A calculator that taxes the salary after the location adjustment."""

    def _taxable_cents(self, salary_cents: int, adjustment_cents: int) -> int:
        taxable = salary_cents + adjustment_cents
        if taxable < 0:
            raise ValueError("the adjusted salary is below 0")
        return taxable


def _costs(
    employees: Iterable[Employee], calculator: CostCalculator
) -> Iterable[tuple[Employee, int]]:
    """Yield each employee with a cost, and reject a repeated id."""
    seen: set[str] = set()
    for employee in employees:
        if employee.employee_id in seen:
            raise ValueError(f"repeated employee id {employee.employee_id!r}")
        seen.add(employee.employee_id)
        yield employee, calculator.total_cost(employee)


def payroll_total(
    employees: Iterable[Employee], calculator: CostCalculator
) -> int:
    """Return the cost of all employees in cents, or 0 if there are none.

    Raise ValueError if an employee id repeats.
    """
    return sum(cost for _, cost in _costs(employees, calculator))


def payroll_total_by(
    employees: Iterable[Employee], calculator: CostCalculator, field: str
) -> dict[str, int]:
    """Return the cost in cents for each value of field that occurs.

    The field is "level", "title" or "location". Raise ValueError for any
    other field, or if an employee id repeats.
    """
    if field not in GROUP_FIELDS:
        raise ValueError(f"field must be one of {GROUP_FIELDS}, got {field!r}")
    totals: dict[str, int] = {}
    for employee, cost in _costs(employees, calculator):
        group = getattr(employee, field)
        totals[group] = totals.get(group, 0) + cost
    return totals
