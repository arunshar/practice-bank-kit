"""x005: Command system with undo by tag."""

# The base class keeps one stack of command ids for the whole history and one stack per
# tag. An undo marks the command as undone, and the other stacks drop the marked id later,
# when it reaches their top. The later classes cover the variants in question.md.

from __future__ import annotations

import heapq
from collections import OrderedDict
from collections.abc import Callable, Sequence
from dataclasses import dataclass


def _checked_command(command: str) -> str:
    if not isinstance(command, str):
        raise ValueError("command must be a string")
    return command


def _checked_tag(tag: str | None) -> str | None:
    if tag is not None and not isinstance(tag, str):
        raise ValueError("tag must be a string or None")
    return tag


def _checked_tags(tags: Sequence[str]) -> tuple[str, ...]:
    """Validate the tags and drop repeats, keeping the first of each."""
    # A bare string is a sequence too, and "ab" would silently become the tags "a" and "b".
    if not isinstance(tags, (list, tuple)):
        raise ValueError("tags must be a list or a tuple of strings")
    if any(not isinstance(tag, str) for tag in tags):
        raise ValueError("every tag must be a string")
    return tuple(dict.fromkeys(tags))


class CommandSystem:
    """Base problem: record commands and undo the latest one, with an optional tag."""

    def __init__(self, raise_when_empty: bool = False) -> None:
        self._raise_when_empty = raise_when_empty
        self._commands: list[str] = []          # id -> command text
        self._undone: list[bool] = []           # id -> was it undone?
        self._all_ids: list[int] = []           # stack of ids, newest on top
        self._ids_by_tag: dict[str, list[int]] = {}

    def execute(self, command: str, tags: Sequence[str] = ()) -> None:
        """Record the command as the most recent one."""
        _checked_command(command)
        clean_tags = _checked_tags(tags)        # validate before any change
        command_id = len(self._commands)
        self._commands.append(command)
        self._undone.append(False)
        self._all_ids.append(command_id)
        for tag in clean_tags:
            self._ids_by_tag.setdefault(tag, []).append(command_id)

    def undo(self, tag: str | None = None) -> str | None:
        """Return the text of the command that was undone, or None when nothing matches.

        With raise_when_empty, a call that matches nothing raises ValueError (variant 1).
        """
        _checked_tag(tag)
        # "is None" matters here, because the empty string is a legal tag.
        # get() does not create an entry for a tag that was never used.
        stack = self._all_ids if tag is None else self._ids_by_tag.get(tag, [])
        return self._finish(self._newest(stack))

    def undo_any(self, tags: Sequence[str]) -> str | None:
        """Return the text of the undone command, the latest one with at least one of the tags.

        This is variant 5. The empty case follows the same rule as undo.
        """
        newest_id: int | None = None
        for tag in _checked_tags(tags):
            candidate = self._newest(self._ids_by_tag.get(tag, []))
            if candidate is not None and (newest_id is None or candidate > newest_id):
                newest_id = candidate
        return self._finish(newest_id)

    def _newest(self, stack: list[int]) -> int | None:
        """Drop undone ids from the top, then return the top id without removing it."""
        while stack and self._undone[stack[-1]]:
            stack.pop()
        return stack[-1] if stack else None

    def _finish(self, command_id: int | None) -> str | None:
        if command_id is None:
            if self._raise_when_empty:
                raise ValueError("no command to undo")
            return None
        # Every stack that holds this id drops it on a later visit.
        self._undone[command_id] = True
        return self._commands[command_id]


class BoundedCommandSystem:
    """Variant 3: keep only active commands, and at most max_history of them."""

    def __init__(self, max_history: int | None = None) -> None:
        if max_history is not None and (
            not isinstance(max_history, int) or isinstance(max_history, bool) or max_history < 1
        ):
            raise ValueError("max_history must be None or an integer of at least 1")
        self._max_history = max_history
        self._next_id = 0
        # OrderedDict removes the oldest, the newest or any given key in O(1).
        self._active: OrderedDict[int, tuple[str, tuple[str, ...]]] = OrderedDict()
        self._ids_by_tag: dict[str, OrderedDict[int, None]] = {}

    def execute(self, command: str, tags: Sequence[str] = ()) -> None:
        """Record the command as the most recent one and forget the oldest one if needed."""
        _checked_command(command)
        clean_tags = _checked_tags(tags)
        command_id = self._next_id
        self._next_id += 1
        self._active[command_id] = (command, clean_tags)
        for tag in clean_tags:
            self._ids_by_tag.setdefault(tag, OrderedDict())[command_id] = None
        if self._max_history is not None and len(self._active) > self._max_history:
            self._remove(next(iter(self._active)))

    def undo(self, tag: str | None = None) -> str | None:
        """Return the text of the command that was undone, or None when nothing matches."""
        _checked_tag(tag)
        ids = self._active if tag is None else self._ids_by_tag.get(tag)
        if not ids:
            return None
        return self._remove(next(reversed(ids)))

    def _remove(self, command_id: int) -> str:
        """Delete the command from the history and from every tag that it carries."""
        command, tags = self._active.pop(command_id)
        for tag in tags:
            ids = self._ids_by_tag[tag]
            del ids[command_id]
            if not ids:                         # do not keep empty tags forever
                del self._ids_by_tag[tag]
        return command


class RedoCommandSystem:
    """Variant 4: undo with a tag, plus redo into the original place in the history."""

    def __init__(self) -> None:
        self._commands: list[tuple[str, tuple[str, ...]]] = []
        self._undone: list[bool] = []
        # Heaps of negated ids, so the newest id is at the front. A plain stack fails
        # here, because a redo can bring back an id that is older than the active top.
        self._all_ids: list[int] = []
        self._ids_by_tag: dict[str, list[int]] = {}
        self._redo_ids: list[int] = []

    def execute(self, command: str, tags: Sequence[str] = ()) -> None:
        """Record the command as the most recent one and drop everything that waits for redo."""
        _checked_command(command)
        clean_tags = _checked_tags(tags)
        self._commands.append((command, clean_tags))
        self._undone.append(False)
        self._redo_ids.clear()
        self._push(len(self._commands) - 1)

    def undo(self, tag: str | None = None) -> str | None:
        """Return the text of the command that was undone, or None when nothing matches."""
        _checked_tag(tag)
        heap = self._all_ids if tag is None else self._ids_by_tag.get(tag, [])
        while heap and self._undone[-heap[0]]:
            heapq.heappop(heap)
        if not heap:
            return None
        command_id = -heap[0]
        self._undone[command_id] = True
        self._redo_ids.append(command_id)
        return self._commands[command_id][0]

    def redo(self) -> str | None:
        """Return the text of the command that was put back, or None when nothing waits for redo."""
        if not self._redo_ids:
            return None
        command_id = self._redo_ids.pop()
        self._undone[command_id] = False
        # Some heaps may still hold the id. A second copy is harmless, because both
        # copies share one flag.
        self._push(command_id)
        return self._commands[command_id][0]

    def _push(self, command_id: int) -> None:
        heapq.heappush(self._all_ids, -command_id)
        for tag in self._commands[command_id][1]:
            heapq.heappush(self._ids_by_tag.setdefault(tag, []), -command_id)


@dataclass(frozen=True)
class ReversibleCommand:
    """A command that can change some state and take the change back."""

    name: str
    apply: Callable[[], None]
    revert: Callable[[], None]


class CommandExecutor:
    """Variant 2: run real command objects and revert them by tag."""

    def __init__(self) -> None:
        self._commands: list[ReversibleCommand] = []
        self._undone: list[bool] = []
        self._all_ids: list[int] = []
        self._ids_by_tag: dict[str, list[int]] = {}

    def execute(self, command: ReversibleCommand, tags: Sequence[str] = ()) -> None:
        """Run the command, then record it. A command that fails is not recorded."""
        clean_tags = _checked_tags(tags)
        command.apply()                         # an exception leaves the history unchanged
        command_id = len(self._commands)
        self._commands.append(command)
        self._undone.append(False)
        self._all_ids.append(command_id)
        for tag in clean_tags:
            self._ids_by_tag.setdefault(tag, []).append(command_id)

    def undo(self, tag: str | None = None) -> str | None:
        """Return the name of the command that was reverted, or None when nothing matches."""
        _checked_tag(tag)
        stack = self._all_ids if tag is None else self._ids_by_tag.get(tag, [])
        while stack and self._undone[stack[-1]]:
            stack.pop()
        if not stack:
            return None
        command_id = stack[-1]
        command = self._commands[command_id]
        command.revert()                        # an exception keeps the command active
        self._undone[command_id] = True
        return command.name
