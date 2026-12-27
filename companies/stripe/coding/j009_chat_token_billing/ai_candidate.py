"""Monthly billing for an AI chat product with payg and fixed plans.

Sessions are aggregated per user and per plan in one pass. All amounts are
integer cents, so the results do not depend on floating point.
"""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass, field

BLOCK_SIZE = 100
INPUT_CENTS_PER_BLOCK = 3
OUTPUT_CENTS_PER_BLOCK = 4

FIXED_FEE_CENTS = 1500
FIXED_INCLUDED_INPUT = 40_000
FIXED_INCLUDED_OUTPUT = 20_000

PLANS = ("payg", "fixed")


@dataclass
class Usage:
    """Monthly totals for one user on one plan."""

    input_tokens: int = 0
    output_tokens: int = 0
    sessions: int = 0


@dataclass
class UserUsage:
    """Monthly totals for one user, split by plan."""

    payg: Usage = field(default_factory=Usage)
    fixed: Usage = field(default_factory=Usage)

    def for_plan(self, plan: str) -> Usage:
        return self.payg if plan == "payg" else self.fixed


def _parse_count(text: str) -> int:
    if not (text.isascii() and text.isdigit()):
        raise ValueError(f"invalid token count: {text!r}")
    return int(text)


def _parse_session(session: str) -> tuple[str, int, int, str]:
    parts = [part.strip() for part in session.split(",")]
    if len(parts) != 4:
        raise ValueError(f"expected 4 comma-separated fields, got {session!r}")
    user_id, input_text, output_text, plan = parts
    if not user_id:
        raise ValueError(f"missing user id in {session!r}")
    if plan not in PLANS:
        raise ValueError(f"unknown plan {plan!r}")
    return user_id, _parse_count(input_text), _parse_count(output_text), plan


def _aggregate(sessions: list[str]) -> dict[str, UserUsage]:
    """Sum tokens and count sessions for every user and plan."""
    users: defaultdict[str, UserUsage] = defaultdict(UserUsage)
    for session in sessions:
        user_id, input_tokens, output_tokens, plan = _parse_session(session)
        usage = users[user_id].for_plan(plan)
        usage.input_tokens += input_tokens
        usage.output_tokens += output_tokens
        usage.sessions += 1
    return users


def _token_cents(input_tokens: int, output_tokens: int) -> int:
    """Price whole blocks of input and output tokens."""
    return (
        input_tokens // BLOCK_SIZE * INPUT_CENTS_PER_BLOCK
        + output_tokens // BLOCK_SIZE * OUTPUT_CENTS_PER_BLOCK
    )


def _payg_cents(usage: Usage) -> int:
    return _token_cents(usage.input_tokens, usage.output_tokens)


def _fixed_cents(usage: Usage, numerator: int, denominator: int) -> int:
    """Fee plus overage, with the plan scaled by numerator / denominator."""
    if usage.sessions == 0:
        return 0
    # Round half a cent up.
    fee = (2 * FIXED_FEE_CENTS * numerator + denominator) // (2 * denominator)
    included_input = FIXED_INCLUDED_INPUT * numerator // denominator
    included_output = FIXED_INCLUDED_OUTPUT * numerator // denominator
    extra_input = max(0, usage.input_tokens - included_input)
    extra_output = max(0, usage.output_tokens - included_output)
    return fee + _token_cents(extra_input, extra_output)


def _format_bills(bills: dict[str, int]) -> list[str]:
    """Render the bills in alphabetical order."""
    return sorted(
        f"{user_id}: ${cents // 100}.{cents % 100:02d}"
        for user_id, cents in bills.items()
    )


def calculate_payg_billing(sessions: list[str]) -> list[str]:
    """Level 1: bill payg sessions only. Raise ValueError for fixed sessions."""
    bills: dict[str, int] = {}
    for user_id, user in _aggregate(sessions).items():
        if user.fixed.input_tokens or user.fixed.output_tokens:
            raise ValueError(f"user {user_id!r} has fixed plan usage")
        bills[user_id] = _payg_cents(user.payg)
    return _format_bills(bills)


def calculate_unprorated_billing(sessions: list[str]) -> list[str]:
    """Levels 1 and 2: bill both plans with the full fee and included amounts."""
    bills = {
        user_id: _payg_cents(user.payg) + _fixed_cents(user.fixed, 1, 1)
        for user_id, user in _aggregate(sessions).items()
    }
    return _format_bills(bills)


def calculate_monthly_billing(sessions: list[str]) -> list[str]:
    """All levels: scale the fixed plan by the user's share of fixed sessions."""
    bills: dict[str, int] = {}
    for user_id, user in _aggregate(sessions).items():
        total_sessions = user.payg.sessions + user.fixed.sessions
        bills[user_id] = _payg_cents(user.payg) + _fixed_cents(
            user.fixed, user.fixed.sessions, total_sessions
        )
    return _format_bills(bills)
