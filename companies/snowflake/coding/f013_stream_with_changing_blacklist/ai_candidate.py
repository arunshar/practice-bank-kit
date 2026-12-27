"""Blacklist-aware stream filters.

BlacklistStream sends each input that is not blocked. BlacklistUpdateStream also
reports when a filter edit changes the visibility of an earlier input, and
BlacklistCountStream adds the number of copies to every report. All state is held
in memory, and each class updates its state before it calls emit.
"""
from __future__ import annotations

from typing import Callable, List, Set


def _check_value(value: int) -> None:
    """Raise ValueError unless value is a plain int (bool is a subclass of int)."""
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError("value must be an integer")


def _check_flag(update_flag: bool) -> None:
    """Raise ValueError unless update_flag is a bool."""
    if not isinstance(update_flag, bool):
        raise ValueError("update_flag must be a boolean")


def _check_emit(emit: Callable[..., None]) -> None:
    """Raise ValueError unless emit can be called."""
    if not callable(emit):
        raise ValueError("emit must be callable")


class BlacklistStream:
    """Send out each input value that is not on the blacklist when it arrives."""

    def __init__(self, emit: Callable[[int], None]) -> None:
        """Start with an empty blacklist. Raise ValueError when emit is not callable."""
        _check_emit(emit)
        self._emit = emit
        self._blocked: Set[int] = set()

    def process_filter(self, value: int) -> None:
        """Put value on the blacklist, or take it off when it is already there.

        Never call emit. Raise ValueError when value is not an integer.
        """
        _check_value(value)
        if value in self._blocked:
            self._blocked.remove(value)
        else:
            self._blocked.add(value)

    def process_input(self, value: int) -> None:
        """Call emit(value) once when value is not on the blacklist now.

        Raise ValueError when value is not an integer.
        """
        _check_value(value)
        if value not in self._blocked:
            self._emit(value)


class BlacklistUpdateStream:
    """Send out visible inputs, and also report when a filter edit changes an earlier input."""

    def __init__(self, emit: Callable[[bool, int], None]) -> None:
        """Start with an empty blacklist. Raise ValueError when emit is not callable."""
        _check_emit(emit)
        self._emit = emit
        self._blocked: Set[int] = set()
        self._seen: Set[int] = set()

    def process_filter(self, update_flag: bool, value: int) -> None:
        """Add value to the blacklist when update_flag is True, and remove it when False.

        When the edit changes the blacklist and value has arrived before, call
        emit(False, value) if it is now blocked or emit(True, value) if it is now
        visible. Otherwise call nothing. Raise ValueError, and change nothing, when
        update_flag is not a boolean or value is not an integer.
        """
        _check_flag(update_flag)
        _check_value(value)
        if update_flag == (value in self._blocked):
            return
        if update_flag:
            self._blocked.add(value)
        else:
            self._blocked.remove(value)
        if value in self._seen:
            self._emit(not update_flag, value)

    def process_input(self, value: int) -> None:
        """Process one arrival of value, and call emit(True, value) when it is not blocked.

        Raise ValueError when value is not an integer.
        """
        _check_value(value)
        if value in self._blocked:
            return
        self._seen.add(value)
        self._emit(True, value)


class BlacklistCountStream:
    """Report visible inputs and filter effects together with the number of copies."""

    def __init__(self, emit: Callable[[bool, int, int], None]) -> None:
        """Start with an empty blacklist. Raise ValueError when emit is not callable."""
        _check_emit(emit)
        self._emit = emit
        self._blocked: Set[int] = set()
        self._arrivals: List[int] = []

    def process_filter(self, update_flag: bool, value: int) -> None:
        """Add value to the blacklist when update_flag is True, and remove it when False.

        When the edit changes the blacklist and value has arrived before, call
        emit(not update_flag, value, copies) once, where copies is the number of
        arrivals of value so far, blocked ones included. Otherwise call nothing.
        Raise ValueError, and change nothing, when update_flag is not a boolean or
        value is not an integer.
        """
        _check_flag(update_flag)
        _check_value(value)
        if update_flag:
            self._blocked.add(value)
        elif value in self._blocked:
            self._blocked.remove(value)
        else:
            return
        copies = self._arrivals.count(value)
        if copies:
            self._emit(not update_flag, value, copies)

    def process_input(self, value: int) -> None:
        """Record one copy of value, and call emit(True, value, 1) when it is not blocked.

        Raise ValueError when value is not an integer.
        """
        _check_value(value)
        self._arrivals.append(value)
        if value not in self._blocked:
            self._emit(True, value, 1)
