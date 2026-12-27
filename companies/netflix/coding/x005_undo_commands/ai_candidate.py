"""Command history with undo by tag.

CommandSystem covers the base problem, the error mode and undo_any. The other classes cover
limited history, redo, and commands that run real functions. Every command gets an increasing
id, and an index per tag gives fast access to the latest command with that tag.
"""

from __future__ import annotations

from collections import OrderedDict
from collections.abc import Callable, Sequence
from dataclasses import dataclass


def _validate_command(command: str) -> str:
    if not isinstance(command, str):
        raise ValueError("command must be a string")
    return command


def _validate_tag(tag: str | None) -> None:
    if tag is not None and not isinstance(tag, str):
        raise ValueError("tag must be a string or None")


def _validate_tags(tags: Sequence[str]) -> tuple[str, ...]:
    """Return the distinct tags in their original order."""
    if not isinstance(tags, (list, tuple)):
        raise ValueError("tags must be a list or a tuple of strings")
    if not all(isinstance(tag, str) for tag in tags):
        raise ValueError("every tag must be a string")
    return tuple(dict.fromkeys(tags))


class CommandSystem:
    """Record commands and undo the most recent one, optionally filtered by tag."""

    def __init__(self, raise_when_empty: bool = False) -> None:
        self._raise_when_empty = raise_when_empty
        self._commands: list[str] = []
        self._undone: list[bool] = []
        self._history: list[int] = []
        self._by_tag: dict[str, list[int]] = {}

    def execute(self, command: str, tags: Sequence[str] = ()) -> None:
        """Record a command together with its tags."""
        text = _validate_command(command)
        unique_tags = _validate_tags(tags)
        command_id = len(self._commands)
        self._commands.append(text)
        self._undone.append(False)
        self._history.append(command_id)
        for tag in unique_tags:
            self._by_tag.setdefault(tag, []).append(command_id)

    def undo(self, tag: str | None = None) -> str | None:
        """Undo the latest active command, or the latest active one that carries the tag."""
        _validate_tag(tag)
        stack = self._by_tag.get(tag, []) if tag else self._history
        return self._take_back(self._peek(stack))

    def undo_any(self, tags: Sequence[str]) -> str | None:
        """Undo the latest active command that carries at least one of the tags."""
        tops = [self._peek(self._by_tag.get(tag, [])) for tag in _validate_tags(tags)]
        return self._take_back(max((top for top in tops if top is not None), default=None))

    def _peek(self, stack: list[int]) -> int | None:
        """Return the newest active id of the stack, discarding undone ids above it."""
        while stack and self._undone[stack[-1]]:
            stack.pop()
        return stack[-1] if stack else None

    def _take_back(self, command_id: int | None) -> str | None:
        if command_id is None:
            if self._raise_when_empty:
                raise ValueError("no command to undo")
            return None
        self._undone[command_id] = True
        return self._commands[command_id]


class BoundedCommandSystem:
    """Command history that remembers at most max_history active commands."""

    def __init__(self, max_history: int | None = None) -> None:
        if max_history is not None:
            if isinstance(max_history, bool) or not isinstance(max_history, int) or max_history < 1:
                raise ValueError("max_history must be None or an integer of at least 1")
        self._max_history = max_history
        self._next_id = 0
        self._active: OrderedDict[int, tuple[str, tuple[str, ...]]] = OrderedDict()
        self._by_tag: dict[str, OrderedDict[int, None]] = {}

    def execute(self, command: str, tags: Sequence[str] = ()) -> None:
        """Record a command, forgetting the oldest active one when the history is full."""
        if self._max_history is not None and len(self._active) >= self._max_history:
            self._remove(next(iter(self._active)))
        entry = (_validate_command(command), _validate_tags(tags))
        command_id = self._next_id
        self._next_id += 1
        self._active[command_id] = entry
        for tag in entry[1]:
            self._by_tag.setdefault(tag, OrderedDict())[command_id] = None

    def undo(self, tag: str | None = None) -> str | None:
        """Undo the latest active command, or the latest active one that carries the tag."""
        _validate_tag(tag)
        ids = self._active if tag is None else self._by_tag.get(tag)
        if not ids:
            return None
        return self._remove(next(reversed(ids)))

    def _remove(self, command_id: int) -> str:
        """Drop a command from the history and from the index of each of its tags."""
        text, tags = self._active.pop(command_id)
        for tag in tags:
            ids = self._by_tag[tag]
            del ids[command_id]
            if not ids:
                del self._by_tag[tag]
        return text


class RedoCommandSystem:
    """Command history with undo by tag and redo."""

    def __init__(self) -> None:
        self._commands: list[tuple[str, tuple[str, ...]]] = []
        self._undone: list[bool] = []
        self._history: list[int] = []
        self._by_tag: dict[str, list[int]] = {}
        self._redo_stack: list[int] = []

    def execute(self, command: str, tags: Sequence[str] = ()) -> None:
        """Record a command and discard everything that waits for redo."""
        entry = (_validate_command(command), _validate_tags(tags))
        self._commands.append(entry)
        self._undone.append(False)
        self._redo_stack.clear()
        self._push(len(self._commands) - 1)

    def undo(self, tag: str | None = None) -> str | None:
        """Undo the latest active command, or the latest active one that carries the tag."""
        _validate_tag(tag)
        stack = self._history if tag is None else self._by_tag.get(tag, [])
        while stack and self._undone[stack[-1]]:
            stack.pop()
        if not stack:
            return None
        command_id = stack.pop()
        self._undone[command_id] = True
        self._redo_stack.append(command_id)
        return self._commands[command_id][0]

    def redo(self) -> str | None:
        """Reverse the latest undo and return the text of the restored command."""
        if not self._redo_stack:
            return None
        command_id = self._redo_stack.pop()
        self._undone[command_id] = False
        self._push(command_id)
        return self._commands[command_id][0]

    def _push(self, command_id: int) -> None:
        """Add the id to the history and to the index of each of its tags."""
        self._history.append(command_id)
        for tag in self._commands[command_id][1]:
            self._by_tag.setdefault(tag, []).append(command_id)


@dataclass(frozen=True)
class ReversibleCommand:
    """A command that can change some state and take the change back."""

    name: str
    apply: Callable[[], None]
    revert: Callable[[], None]


class CommandExecutor:
    """Run reversible commands and revert them by tag."""

    def __init__(self) -> None:
        self._commands: list[ReversibleCommand] = []
        self._undone: list[bool] = []
        self._history: list[int] = []
        self._by_tag: dict[str, list[int]] = {}

    def execute(self, command: ReversibleCommand, tags: Sequence[str] = ()) -> None:
        """Run the command and record it once it has succeeded."""
        unique_tags = _validate_tags(tags)
        command.apply()
        command_id = len(self._commands)
        self._commands.append(command)
        self._undone.append(False)
        self._history.append(command_id)
        for tag in unique_tags:
            self._by_tag.setdefault(tag, []).append(command_id)

    def undo(self, tag: str | None = None) -> str | None:
        """Revert the latest matching command and return its name."""
        _validate_tag(tag)
        stack = self._history if tag is None else self._by_tag.get(tag, [])
        while stack and self._undone[stack[-1]]:
            stack.pop()
        if not stack:
            return None
        command_id = stack[-1]
        command = self._commands[command_id]
        command.revert()
        self._undone[command_id] = True
        return command.name
