"""Reference solution for k035: an amount card with validation, and a price ticker.

The React component lives in solution.md. This file models its behavior so tests can run.
"""
from __future__ import annotations

import re
from decimal import Decimal
from typing import Optional

REQUIRED = "Enter an amount."
BAD_FORMAT = "Use digits and at most one decimal point."
TOO_PRECISE = "Use at most 2 decimal places."
NOT_POSITIVE = "Amount must be more than 0."
OVER_BALANCE = "Amount is more than your balance."
SENT = "Sent."

SEND_LABEL = "Send"
SENDING_LABEL = "Sending..."
MESSAGE_ID = "amount-message"
MAX_DECIMALS = 2
FLASH_MS = 500

# [0-9] matches ASCII digits only. \d and str.isdigit also accept other scripts.
_NUMBER = re.compile(r"[0-9]+(?:\.[0-9]*)?|\.[0-9]+")


def _decimals(number: str) -> int:
    """Return how many digits follow the decimal point."""
    return len(number.partition(".")[2])


def _parse_balance(balance: object) -> Decimal:
    if (not isinstance(balance, str) or not _NUMBER.fullmatch(balance)
            or _decimals(balance) > MAX_DECIMALS):
        raise ValueError(f"bad balance: {balance!r}")
    return Decimal(balance)


def validate_amount(text: str, balance: str) -> Optional[str]:
    """Return None for a valid amount, else the message of the first rule that fails."""
    limit = _parse_balance(balance)
    number = text.strip(" ")
    if not number:
        return REQUIRED
    if not _NUMBER.fullmatch(number):
        return BAD_FORMAT
    if _decimals(number) > MAX_DECIMALS:
        return TOO_PRECISE
    # Decimal keeps every digit, and its comparisons are exact.
    value = Decimal(number)
    if value == 0:
        return NOT_POSITIVE
    if value > limit:
        return OVER_BALANCE
    return None


class AmountCard:
    """The state and the events of the amount card."""

    def __init__(self, balance: str, disabled: bool = False) -> None:
        _parse_balance(balance)  # fail early on a bad property
        self.balance = balance
        self.disabled = bool(disabled)
        self.value = ""
        self.status = "idle"
        self._touched = False
        self._server_error: Optional[str] = None
        self._requests = 0  # the id of the latest send

    def _locked(self) -> bool:
        return self.disabled or self.status == "submitting"

    def type_text(self, text: str) -> bool:
        """Return True when the card took the new text, else False."""
        if self._locked():
            return False
        self.value = text
        self._touched = True
        self.status = "idle"
        self._server_error = None
        return True

    def blur(self) -> None:
        if not self._locked():
            self._touched = True

    def set_disabled(self, flag: bool) -> None:
        self.disabled = bool(flag)

    def submit(self) -> Optional[int]:
        """Return the id of the send that started, else None."""
        if self._locked():
            return None
        self._touched = True
        # Check again here. Code can submit a form without using the disabled button.
        if validate_amount(self.value, self.balance) is not None:
            return None
        self.status = "submitting"
        self._server_error = None
        self._requests += 1
        return self._requests

    def _is_running(self, request_id: int) -> bool:
        # type() rejects True, which would otherwise count as id 1.
        if type(request_id) is not int or not 1 <= request_id <= self._requests:
            raise ValueError(f"unknown request id: {request_id!r}")
        return self.status == "submitting" and request_id == self._requests

    def succeed(self, request_id: int) -> bool:
        """Return True when the answer changed the card, else False."""
        if not self._is_running(request_id):
            return False
        self.status = "success"
        self.value = ""
        return True

    def fail(self, request_id: int, message: str) -> bool:
        """Return True when the answer changed the card, else False."""
        if not isinstance(message, str) or not message:
            raise ValueError("a failure needs a message")
        if not self._is_running(request_id):
            return False
        self.status = "error"
        self._server_error = message
        return True

    def view(self) -> dict:
        """Return what the screen shows, with the keys listed in the question."""
        busy = self.status == "submitting"
        problem = validate_amount(self.value, self.balance)
        message, role, invalid = None, None, False
        if self.status == "error":
            message, role = self._server_error, "alert"
        elif self.status == "success":
            message, role = SENT, "status"
        elif not busy and self._touched and not self.disabled and problem is not None:
            message, role, invalid = problem, "alert", True
        return {
            "value": self.value,
            "input_disabled": self._locked(),
            "button_disabled": self._locked() or problem is not None,
            "button_label": SENDING_LABEL if busy else SEND_LABEL,
            "spinner": busy,
            "message": message,
            "message_role": role,
            "aria_invalid": invalid,
            "aria_describedby": MESSAGE_ID if message is not None else None,
            "aria_busy": busy,
        }


# ------------------------------------------------- Variant: trading panel ticker


def _check_time(value: object, name: str) -> None:
    if type(value) is not int or value < 0:
        raise ValueError(f"{name} must be an integer of 0 or more, got {value!r}")


class PriceTicker:
    """Variant: the price line of the trading panel."""

    def __init__(self) -> None:
        self._seq = 0
        self._price: Optional[str] = None
        self._direction: Optional[str] = None
        self._at_ms = 0

    def apply(self, seq: int, price: str, at_ms: int) -> bool:
        """Return True when the update is now shown, else False for a stale update."""
        if type(seq) is not int or seq < 1:
            raise ValueError(f"seq must be a positive integer, got {seq!r}")
        if not isinstance(price, str) or not _NUMBER.fullmatch(price) or Decimal(price) == 0:
            raise ValueError(f"bad price: {price!r}")
        _check_time(at_ms, "at_ms")
        if seq <= self._seq:
            return False  # late or repeated messages must not move the price back
        if at_ms < self._at_ms:
            raise ValueError("the clock went backwards")
        if self._price is not None:
            old, new = Decimal(self._price), Decimal(price)
            self._direction = "up" if new > old else "down" if new < old else "flat"
        self._seq, self._price, self._at_ms = seq, price, at_ms
        return True

    def view(self, now_ms: int) -> dict:
        """Return the price, direction and flashing values that the screen shows."""
        _check_time(now_ms, "now_ms")
        if now_ms < self._at_ms:
            raise ValueError("the clock went backwards")
        moved = self._direction in ("up", "down")
        return {
            "price": self._price,
            "direction": self._direction,
            "flashing": moved and now_ms - self._at_ms < FLASH_MS,
        }
