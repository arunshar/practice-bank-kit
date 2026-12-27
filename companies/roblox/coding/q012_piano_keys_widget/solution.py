"""Held-state model of six piano keys that a mouse and a keyboard control."""
from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass

NOTES: tuple[str, ...] = ("C", "D", "E", "F", "G", "A")


@dataclass(frozen=True)
class Event:
    """One browser event, reduced to the fields that this question needs."""

    kind: str        # keydown, keyup, mousedown, mouseup, mousemove or blur
    value: str = ""  # the key name, or the note under the pointer ("" when there is none)
    button: int = 0  # the mouse button of mousedown and mouseup (0 is the left button)


_KEY_KINDS = ("keydown", "keyup")
_BUTTON_KINDS = ("mousedown", "mouseup")
_MOUSE_KINDS = _BUTTON_KINDS + ("mousemove",)

# An explicit table accepts both cases, so Shift or Caps Lock cannot strand a held key.
_KEY_TO_NOTE = {name: note for note in NOTES for name in (note, note.lower())}


def _check(event: Event) -> None:
    """Raise ValueError for an event that the page could not have produced."""
    if event.kind not in _KEY_KINDS + _MOUSE_KINDS + ("blur",):
        raise ValueError(f"unknown event kind: {event.kind!r}")
    if not isinstance(event.value, str):
        raise ValueError(f"event value must be text: {event.value!r}")
    if event.kind in _MOUSE_KINDS and event.value != "" and event.value not in NOTES:
        raise ValueError(f"unknown note: {event.value!r}")
    if event.kind in _BUTTON_KINDS and (type(event.button) is not int or event.button < 0):
        raise ValueError(f"bad mouse button: {event.button!r}")


class PianoKeys:
    """The state of the six keys. Set slide to True for Variant 1."""

    def __init__(self, slide: bool = False) -> None:
        self._slide = slide
        # Each input source owns its own holds, so one source cannot clear the other.
        self._keyboard_held: set[str] = set()
        self._mouse_held: set[str] = set()
        # True from a left press on a key until the release. Only sliding reads it.
        self._pressing = False

    def active(self) -> list[str]:
        """Return the active notes from left to right."""
        return [n for n in NOTES if n in self._keyboard_held or n in self._mouse_held]

    def handle(self, event: Event) -> list[str]:
        """Return the active notes from left to right after this event."""
        _check(event)  # Check first, so a rejected event changes nothing.
        if event.kind in _KEY_KINDS:
            note = _KEY_TO_NOTE.get(event.value)
            if note is not None:
                if event.kind == "keydown":
                    self._keyboard_held.add(note)  # A repeated keydown changes nothing.
                else:
                    self._keyboard_held.discard(note)
        elif event.kind == "mousedown":
            if event.button == 0:
                self._point_at(event.value)
                self._pressing = event.value != ""
        elif event.kind == "mouseup":
            if event.button == 0:  # The place of the release does not matter.
                self._point_at("")
                self._pressing = False
        elif event.kind == "mousemove":
            if self._slide and self._pressing:
                self._point_at(event.value)
        else:  # blur: the page will not see the releases that happen from now on.
            self._keyboard_held.clear()
            self._point_at("")
            self._pressing = False
        return self.active()

    def _point_at(self, note: str) -> None:
        """Make note the only note that the mouse holds. An empty note means none."""
        self._mouse_held.clear()
        if note:
            self._mouse_held.add(note)


def active_after_each(events: Iterable[Event], slide: bool = False) -> list[list[str]]:
    """Return one list of active notes, from left to right, for each event."""
    piano = PianoKeys(slide)
    return [piano.handle(event) for event in events]


def sound_changes(events: Iterable[Event], slide: bool = False) -> list[list[tuple[str, str]]]:
    """Variant 2: Return, for each event, the ("stop", note) pairs and then the ("start", note) pairs."""
    piano = PianoKeys(slide)
    before: list[str] = []
    result: list[list[tuple[str, str]]] = []
    for event in events:
        after = piano.handle(event)
        stops = [("stop", note) for note in before if note not in after]
        starts = [("start", note) for note in after if note not in before]
        result.append(stops + starts)
        before = after
    return result
