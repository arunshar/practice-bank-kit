"""s040: Stable and unique column names across repeated calls."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Iterable


@dataclass
class _TableState:
    """Everything remembered about one table. Nothing here is ever removed."""

    # identity of an original column -> the effective name it owns
    assigned: dict[str, str] = field(default_factory=dict)
    # case-folded form of every effective name ever given out
    reserved: set[str] = field(default_factory=set)
    # case-folded base name -> smallest suffix number not yet ruled out
    next_suffix: dict[str, int] = field(default_factory=dict)


def _allocate(state: _TableState, name: str) -> str:
    """Pick a free effective name for a new column and reserve it."""
    base = name.replace(".", "_")
    base_key = base.casefold()
    if base_key not in state.reserved:
        state.reserved.add(base_key)
        return base

    # Reserved names are never released, so a suffix that failed once can be
    # skipped from then on. The full candidate still needs a check, because a
    # literal column name may already own it.
    number = state.next_suffix.get(base_key, 1)
    while f"{base_key}_{number}" in state.reserved:
        number += 1
    state.reserved.add(f"{base_key}_{number}")
    state.next_suffix[base_key] = number + 1
    return f"{base}_{number}"


def _checked_names(names: Iterable[str]) -> list[str]:
    """Copy the names into a list and reject anything that is not a string."""
    if isinstance(names, str):
        raise ValueError("expected a list of names, got a single string")
    result = list(names)
    for name in result:
        if not isinstance(name, str):
            raise ValueError(f"column name must be a string, got {name!r}")
    return result


class ColumnRenamer:
    """Give each column of each table one effective name that never changes.

    case_sensitive_identity: when True, input names that differ only in case
        are different columns. When False, they are the same column.
    literal_names_first: when True, a new column without a dot keeps its own
        name if that name is free, even when an earlier entry of the same call
        would also want it. When False, new columns are named in input order.
    """

    def __init__(
        self,
        *,
        case_sensitive_identity: bool = False,
        literal_names_first: bool = False,
    ) -> None:
        self._case_sensitive_identity = case_sensitive_identity
        self._literal_names_first = literal_names_first
        self._tables: dict[str, _TableState] = {}

    def rename_columns(self, table_name: str, column_names: Iterable[str]) -> list[str]:
        """Return the effective names of the given columns, in input order.

        column_names is the full current column list of the table.
        Raise ValueError, and change nothing, when the same column appears
        twice in the call or when a name is not a string.
        """
        if not isinstance(table_name, str):
            raise ValueError("table name must be a string")
        names = _checked_names(column_names)
        if self._case_sensitive_identity:
            identities = names
        else:
            identities = [name.casefold() for name in names]
        if len(set(identities)) != len(identities):
            raise ValueError("the same column appears twice in one call")

        # All checks are done, so the state can change from here on.
        state = self._tables.setdefault(table_name, _TableState())
        pending = [
            (identity, name)
            for identity, name in zip(identities, names)
            if identity not in state.assigned
        ]

        if self._literal_names_first:
            postponed = []
            for identity, name in pending:
                if "." not in name and name.casefold() not in state.reserved:
                    state.assigned[identity] = _allocate(state, name)
                else:
                    postponed.append((identity, name))
            pending = postponed

        for identity, name in pending:
            state.assigned[identity] = _allocate(state, name)
        return [state.assigned[identity] for identity in identities]


def make_unique_names(names: Iterable[str]) -> list[str]:
    """Return effective names for one list, with no memory between calls.

    Every position is its own column, so repeated input names are allowed.
    Raise ValueError when a name is not a string.
    """
    state = _TableState()
    return [_allocate(state, name) for name in _checked_names(names)]
