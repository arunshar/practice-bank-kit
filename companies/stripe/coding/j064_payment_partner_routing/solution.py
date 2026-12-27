"""Choose a partner bank for each payment request, one request at a time."""
from __future__ import annotations

import json
import math
import sys
from collections.abc import Iterable, Mapping, Sequence

ROUND_ROBIN = "round_robin"
PERCENTAGE = "percentage"
NO_BANK = "NONE"

Group = tuple[str, str]  # (country, currency)


def route_requests(
    partners: Mapping[str, Mapping[str, Sequence[str]]],
    availability: Mapping[str, bool],
    requests: Iterable[Sequence[str]],
    mode: str = ROUND_ROBIN,
    weights: Mapping[str, Mapping[str, int]] | None = None,
) -> list[str]:
    """Return the chosen bank, or "NONE", for each [country, currency] request.

    Availability stays fixed for the whole call. Raise ValueError for bad input.
    """
    _check_mode(mode)
    groups = _check_partners(partners)
    flags = _check_availability(availability)
    table = _check_weights(weights)
    if not isinstance(requests, Iterable) or isinstance(requests, (str, bytes, Mapping)):
        raise ValueError("requests must be a list of [country, currency] pairs")

    # With fixed availability, the picks of one group repeat after `period`
    # requests (proof in solution.md). So each group is computed for at most one
    # period and then read back by position.
    cycles: dict[Group, _Cycle] = {}
    chosen: list[str] = []
    for request in requests:
        group = _check_request(request)
        cycle = cycles.get(group)
        if cycle is None:
            banks = [b for b in groups.get(group, ()) if flags.get(b, True)]
            shares = _shares(banks, group, mode, table)
            cycle = cycles[group] = _Cycle(banks, shares)
        chosen.append(cycle.next_bank())
    return chosen


def run(text: str) -> str:
    """Return the output line for one JSON input document, as a single string."""
    try:
        data = json.loads(text)
    except RecursionError as error:  # very deep nesting on some Python versions
        raise ValueError("the input is nested too deeply") from error
    if not isinstance(data, dict):
        raise ValueError("the input must be a JSON object")
    missing = [key for key in ("partners", "requests", "mode") if key not in data]
    if missing:
        raise ValueError(f"missing keys: {missing}")
    chosen = route_requests(
        data["partners"],
        data.get("availability", {}),
        data["requests"],
        data["mode"],
        data.get("weights", {}),
    )
    return " ".join(chosen)


class PartnerRouter:
    """Route one request at a time while bank availability can change."""

    def __init__(
        self,
        partners: Mapping[str, Mapping[str, Sequence[str]]],
        availability: Mapping[str, bool] | None = None,
        mode: str = ROUND_ROBIN,
        weights: Mapping[str, Mapping[str, int]] | None = None,
    ) -> None:
        """Store the setup. Raise ValueError for bad input."""
        _check_mode(mode)
        self._groups = _check_partners(partners)
        self._flags = _check_availability({} if availability is None else availability)
        self._mode = mode
        self._weights = _check_weights(weights)
        self._counts: dict[Group, dict[str, int]] = {}

    def set_available(self, bank: str, available: bool) -> None:
        """Mark a bank as available or not for the requests that follow."""
        _check_flag(bank, available)
        self._flags[bank] = available

    def route(self, country: str, currency: str) -> str:
        """Return the bank for the next request of this country and currency."""
        group = _check_request((country, currency))
        banks = [b for b in self._groups.get(group, ()) if self._flags.get(b, True)]
        if not banks:
            return NO_BANK
        counts = self._counts.setdefault(group, {})
        shares = _shares(banks, group, self._mode, self._weights)
        bank = _pick(banks, shares, counts, sum(counts.values()) + 1)
        counts[bank] = counts.get(bank, 0) + 1
        return bank


class ResetOnChangeRouter(PartnerRouter):
    """A PartnerRouter that forgets a group's history when its bank set changes."""

    def set_available(self, bank: str, available: bool) -> None:
        """Mark a bank, and restart the counting of every group that it changes."""
        _check_flag(bank, available)
        if self._flags.get(bank, True) != available:
            for group, banks in self._groups.items():
                if bank in banks:
                    self._counts.pop(group, None)
        super().set_available(bank, available)


class RotatingRouter:
    """Banks of a group take turns in list order, skipping unavailable ones."""

    def __init__(
        self,
        partners: Mapping[str, Mapping[str, Sequence[str]]],
        availability: Mapping[str, bool] | None = None,
    ) -> None:
        """Store the setup. Raise ValueError for bad input."""
        self._groups = _check_partners(partners)
        self._flags = _check_availability({} if availability is None else availability)
        self._next: dict[Group, int] = {}

    def set_available(self, bank: str, available: bool) -> None:
        """Mark a bank as available or not for the requests that follow."""
        _check_flag(bank, available)
        self._flags[bank] = available

    def route(self, country: str, currency: str) -> str:
        """Return the first available bank at or after the group's next turn."""
        group = _check_request((country, currency))
        banks = self._groups.get(group, ())
        start = self._next.get(group, 0)
        for step in range(len(banks)):
            position = (start + step) % len(banks)
            if self._flags.get(banks[position], True):
                self._next[group] = position + 1
                return banks[position]
        return NO_BANK


class _Cycle:
    """The repeating pick sequence of one group with a fixed set of banks."""

    def __init__(self, banks: list[str], shares: list[int]) -> None:
        self.banks = banks
        self.shares = shares
        total = sum(shares)
        # Equal turns repeat after one pass. Weighted picks repeat after the
        # total weight divided by the greatest common divisor of the weights.
        self.period = total // math.gcd(*shares) if total else len(banks)
        self.picks: list[str] = []
        self.counts: dict[str, int] = {}
        self.served = 0

    def next_bank(self) -> str:
        if not self.banks:
            return NO_BANK
        position = self.served % self.period
        self.served += 1
        if position == len(self.picks):
            bank = _pick(self.banks, self.shares, self.counts, position + 1)
            self.counts[bank] = self.counts.get(bank, 0) + 1
            self.picks.append(bank)
        return self.picks[position]


def _pick(banks: list[str], shares: list[int], counts: Mapping[str, int], n: int) -> str:
    """Apply the selection rule. `banks` is non-empty and keeps list order."""
    total = sum(shares)
    if total == 0:
        # min keeps the first of equal keys, which is the earlier bank.
        return min(banks, key=lambda bank: counts.get(bank, 0))
    scores = [w * n - counts.get(b, 0) * total for b, w in zip(banks, shares)]
    return banks[scores.index(max(scores))]


def _shares(
    banks: list[str],
    group: Group,
    mode: str,
    table: Mapping[str, Mapping[str, int]],
) -> list[int]:
    """Weights of the given banks. All zeros means "use the fewest requests"."""
    if mode == ROUND_ROBIN:
        return [0] * len(banks)
    wanted = table.get(f"{group[0]}:{group[1]}", {})
    return [wanted.get(bank, 0) for bank in banks]


def _check_mode(mode: str) -> None:
    if mode not in (ROUND_ROBIN, PERCENTAGE):
        raise ValueError(f"unknown mode: {mode!r}")


def _check_code(code: object) -> None:
    if not isinstance(code, str) or not code or ":" in code:
        raise ValueError(f"bad country or currency: {code!r}")


def _check_request(request: Sequence[str]) -> Group:
    if not isinstance(request, (list, tuple)) or len(request) != 2:
        raise ValueError(f"a request is a [country, currency] pair: {request!r}")
    country, currency = request
    _check_code(country)
    _check_code(currency)
    return country, currency


def _check_partners(
    partners: Mapping[str, Mapping[str, Sequence[str]]],
) -> dict[Group, tuple[str, ...]]:
    if not isinstance(partners, Mapping):
        raise ValueError("partners must be a mapping")
    groups: dict[Group, tuple[str, ...]] = {}
    for country, currencies in partners.items():
        _check_code(country)
        if not isinstance(currencies, Mapping):
            raise ValueError(f"currencies of {country!r} must be a mapping")
        for currency, banks in currencies.items():
            _check_code(currency)
            if not isinstance(banks, (list, tuple)):
                raise ValueError(f"banks of {country}:{currency} must be a list")
            for bank in banks:
                # A space would break the output line, and NONE is reserved.
                if not isinstance(bank, str) or bank.split() != [bank] or bank == NO_BANK:
                    raise ValueError(f"bad bank name: {bank!r}")
            if len(set(banks)) != len(banks):
                raise ValueError(f"a bank is listed twice in {country}:{currency}")
            groups[country, currency] = tuple(banks)
    return groups


def _check_flag(bank: str, available: bool) -> None:
    if not isinstance(available, bool):
        raise ValueError(f"availability of {bank!r} must be true or false")


def _check_availability(availability: Mapping[str, bool]) -> dict[str, bool]:
    if not isinstance(availability, Mapping):
        raise ValueError("availability must be a mapping")
    for bank, available in availability.items():
        _check_flag(bank, available)
    return dict(availability)


def _check_weights(
    weights: Mapping[str, Mapping[str, int]] | None,
) -> dict[str, dict[str, int]]:
    if weights is None:
        return {}
    if not isinstance(weights, Mapping):
        raise ValueError("weights must be a mapping")
    table: dict[str, dict[str, int]] = {}
    for key, per_bank in weights.items():
        if not isinstance(per_bank, Mapping):
            raise ValueError(f"weights of {key!r} must be a mapping")
        for bank, weight in per_bank.items():
            # bool is a subclass of int, so it needs its own test.
            if isinstance(weight, bool) or not isinstance(weight, int) or weight < 0:
                raise ValueError(f"weight of {bank!r} must be an integer >= 0")
        table[key] = dict(per_bank)
    return table


if __name__ == "__main__":
    print(run(sys.stdin.read()))
