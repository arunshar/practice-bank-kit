"""Monthly bills for a chat product with a pay-as-you-go plan and a fixed plan."""

from __future__ import annotations

from dataclasses import dataclass

# Money is kept in whole cents, so no price is ever a binary fraction.
_BLOCK_TOKENS = 100
_INPUT_BLOCK_CENTS = 3
_OUTPUT_BLOCK_CENTS = 4
_FIXED_FEE_CENTS = 1500
_INCLUDED_INPUT = 40_000
_INCLUDED_OUTPUT = 20_000

_PAYG = "payg"
_FIXED = "fixed"
_ASCII_DIGITS = frozenset("0123456789")


@dataclass
class _PlanUsage:
    """Token totals and the session count of one user on one plan."""

    input_tokens: int = 0
    output_tokens: int = 0
    sessions: int = 0

    def add(self, input_tokens: int, output_tokens: int) -> None:
        self.input_tokens += input_tokens
        self.output_tokens += output_tokens
        self.sessions += 1


def _parse_tokens(text: str) -> int:
    # str.isdigit() also accepts non-ASCII digits, so compare with the ten digits.
    if not text or not _ASCII_DIGITS.issuperset(text):
        raise ValueError(f"token count must be a non-negative integer: {text!r}")
    return int(text)


def _parse_session(record: str) -> tuple[str, int, int, str]:
    fields = [field.strip() for field in record.split(",")]
    if len(fields) != 4:
        raise ValueError(f"expected 4 fields: {record!r}")
    user_id, input_text, output_text, plan = fields
    if not user_id:
        raise ValueError(f"empty user id: {record!r}")
    if plan not in (_PAYG, _FIXED):
        raise ValueError(f"unknown plan: {plan!r}")
    return user_id, _parse_tokens(input_text), _parse_tokens(output_text), plan


def _collect_usage(sessions: list[str]) -> dict[str, dict[str, _PlanUsage]]:
    """Return user id -> plan name -> usage, with both plans always present."""
    usage: dict[str, dict[str, _PlanUsage]] = {}
    for record in sessions:
        user_id, input_tokens, output_tokens, plan = _parse_session(record)
        if user_id not in usage:
            usage[user_id] = {_PAYG: _PlanUsage(), _FIXED: _PlanUsage()}
        usage[user_id][plan].add(input_tokens, output_tokens)
    return usage


def _billable_blocks(tokens: int, included: int, share: int, whole: int) -> int:
    """Whole blocks in tokens - included * share / whole, or 0 if that is negative.

    Multiplying through by `whole` keeps every number an integer:
    floor((tokens - included * share / whole) / 100)
        == (tokens * whole - included * share) // (100 * whole).
    """
    excess = max(0, tokens * whole - included * share)
    return excess // (_BLOCK_TOKENS * whole)


def _usage_cents(
    usage: _PlanUsage,
    included_input: int = 0,
    included_output: int = 0,
    share: int = 1,
    whole: int = 1,
) -> int:
    """Block charges after the included amounts, scaled by share / whole."""
    input_blocks = _billable_blocks(usage.input_tokens, included_input, share, whole)
    output_blocks = _billable_blocks(usage.output_tokens, included_output, share, whole)
    return input_blocks * _INPUT_BLOCK_CENTS + output_blocks * _OUTPUT_BLOCK_CENTS


def _fixed_plan_cents(usage: _PlanUsage, share: int, whole: int) -> int:
    """Fee plus overage. The fee is rounded to a cent, and a half cent goes up."""
    if usage.sessions == 0:
        return 0
    # Block charges are whole cents, so rounding the fee also rounds the total.
    fee = (2 * _FIXED_FEE_CENTS * share + whole) // (2 * whole)
    overage = _usage_cents(usage, _INCLUDED_INPUT, _INCLUDED_OUTPUT, share, whole)
    return fee + overage


def _format_bills(cents_by_user: dict[str, int]) -> list[str]:
    return [
        f"{user_id}: ${cents // 100}.{cents % 100:02d}"
        for user_id, cents in sorted(cents_by_user.items())
    ]


def calculate_payg_billing(sessions: list[str]) -> list[str]:
    """Level 1: return "user_id: $xx.xx" per user, sorted by user id.

    Every session must be on the payg plan. Raise ValueError for a fixed
    session or for a malformed record.
    """
    bills: dict[str, int] = {}
    for user_id, plans in _collect_usage(sessions).items():
        if plans[_FIXED].sessions:
            raise ValueError(f"{user_id!r} has a fixed session")
        bills[user_id] = _usage_cents(plans[_PAYG])
    return _format_bills(bills)


def calculate_unprorated_billing(sessions: list[str]) -> list[str]:
    """Levels 1 and 2: return "user_id: $xx.xx" per user, sorted by user id.

    A user with any fixed session pays the full fee and gets the full included
    amounts. Raise ValueError for a malformed record.
    """
    bills = {
        user_id: _usage_cents(plans[_PAYG]) + _fixed_plan_cents(plans[_FIXED], 1, 1)
        for user_id, plans in _collect_usage(sessions).items()
    }
    return _format_bills(bills)


def calculate_monthly_billing(sessions: list[str]) -> list[str]:
    """All levels: return "user_id: $xx.xx" per user, sorted by user id.

    The fixed fee and the included amounts are scaled by the user's fixed
    sessions divided by all of the user's sessions. Raise ValueError for a
    malformed record.
    """
    bills: dict[str, int] = {}
    for user_id, plans in _collect_usage(sessions).items():
        payg, fixed = plans[_PAYG], plans[_FIXED]
        all_sessions = payg.sessions + fixed.sessions
        bills[user_id] = _usage_cents(payg) + _fixed_plan_cents(
            fixed, fixed.sessions, all_sessions
        )
    return _format_bills(bills)
