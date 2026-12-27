"""State model and placement rule for three numbered buttons with data popovers.

The interview task is front-end code, and its HTML, CSS and JavaScript are in
solution.md. This module holds the logic that does not need a browser.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict, Iterable, List, Optional, Sequence, Tuple

IDLE = "idle"
LOADING = "loading"
LOADED = "loaded"
FAILED = "failed"

BELOW = "below"
ABOVE = "above"


@dataclass(frozen=True)
class PanelView:
    """What the user sees for one panel.

    status is IDLE, LOADING, LOADED or FAILED. data is set only when the
    status is LOADED, and error is set only when the status is FAILED.
    """

    status: str = IDLE
    data: Any = None
    error: Optional[str] = None


@dataclass(frozen=True)
class Rect:
    """A rectangle in whole pixels, measured from the viewport's top left."""

    left: int
    top: int
    width: int
    height: int


@dataclass(frozen=True)
class Placement:
    """The top left corner of a panel and its side, BELOW or ABOVE."""

    left: int
    top: int
    side: str


def _is_int(value: object) -> bool:
    """True for a real int. bool is a subclass of int, so it is excluded."""
    return isinstance(value, int) and not isinstance(value, bool)


class PopoverController:
    """Tracks which panels are open and what each one shows.

    panel_ids are distinct positive integers. With allow_multiple=False, at
    most one panel is open. With reuse_loaded=True, a panel that has loaded
    once shows the same data when it opens again, without a new request.
    Bad arguments raise ValueError here and in every method.
    """

    def __init__(
        self,
        panel_ids: Iterable[int] = (1, 2, 3),
        allow_multiple: bool = False,
        reuse_loaded: bool = False,
    ) -> None:
        ids = list(panel_ids)
        if not ids:
            raise ValueError("at least one panel is required")
        if any(not _is_int(p) or p <= 0 for p in ids):
            raise ValueError("panel ids must be positive integers")
        if len(set(ids)) != len(ids):
            raise ValueError("panel ids must be distinct")
        self._panel_ids = frozenset(ids)
        self._allow_multiple = allow_multiple
        self._reuse_loaded = reuse_loaded
        # Open panels only. A dict keeps insertion order, so the last key is
        # the panel that opened most recently.
        self._open: Dict[int, PanelView] = {}
        # Live requests only, in both directions. A request leaves both maps
        # when it is answered or when its panel closes.
        self._request_of_panel: Dict[int, int] = {}
        self._panel_of_request: Dict[int, int] = {}
        self._saved: Dict[int, Any] = {}
        self._last_request = 0

    def click(self, panel_id: int) -> Optional[int]:
        """Handle a click on a numbered button.

        A closed panel opens, and an open panel closes. Return the id of the
        request that the page must now send, or None when it must send none.
        Request ids are 1, 2, 3 and so on, in the order they are started.
        """
        self._check_panel(panel_id)
        if panel_id in self._open:
            self.close(panel_id)
            return None
        if not self._allow_multiple:
            for other in list(self._open):  # at most one entry
                self.close(other)
        if self._reuse_loaded and panel_id in self._saved:
            self._open[panel_id] = PanelView(LOADED, data=self._saved[panel_id])
            return None
        return self._start_request(panel_id)

    def close(self, panel_id: int) -> bool:
        """Close one panel. Return False when it was already closed."""
        self._check_panel(panel_id)
        if panel_id not in self._open:
            return False
        del self._open[panel_id]
        self._forget_request(panel_id)
        return True

    def escape(self) -> Optional[int]:
        """Close the open panel that opened last and return its id.

        Return None when no panel is open.
        """
        if not self._open:
            return None
        # popitem removes the last key. Reading the last key and deleting it by
        # name would rescan the slots of earlier deletions on every call.
        panel_id, _ = self._open.popitem()
        self._forget_request(panel_id)
        return panel_id

    def retry(self, panel_id: int) -> Optional[int]:
        """Ask again for an open panel whose status is FAILED.

        Return the new request id. Return None, and change nothing, when the
        panel is closed or has another status.
        """
        self._check_panel(panel_id)
        view = self._open.get(panel_id)
        if view is None or view.status != FAILED:
            return None
        return self._start_request(panel_id)

    def resolve(self, request_id: int, data: Any) -> bool:
        """Deliver a successful answer. Return True when it is shown.

        An answer that no longer matters changes nothing and returns False.
        An id that was never started raises ValueError.
        """
        panel_id = self._settle(request_id)
        if panel_id is None:
            return False
        self._open[panel_id] = PanelView(LOADED, data=data)
        if self._reuse_loaded:
            self._saved[panel_id] = data
        return True

    def reject(self, request_id: int, message: str) -> bool:
        """Deliver a failed answer. The return value follows resolve."""
        panel_id = self._settle(request_id)
        if panel_id is None:
            return False
        self._open[panel_id] = PanelView(FAILED, error=message)
        return True

    def view(self, panel_id: int) -> PanelView:
        """Return what one panel shows. A closed panel is PanelView(IDLE)."""
        self._check_panel(panel_id)
        return self._open.get(panel_id, PanelView())

    def open_panels(self) -> List[int]:
        """Return the ids of the open panels, in the order they opened."""
        return list(self._open)

    def pending_requests(self) -> List[int]:
        """Return, in increasing order, the requests the page still needs.

        The page may cancel every other request that is in flight.
        """
        return sorted(self._panel_of_request)

    def _check_panel(self, panel_id: int) -> None:
        # The type test comes first, because True == 1 would pass as panel 1.
        if not _is_int(panel_id) or panel_id not in self._panel_ids:
            raise ValueError(f"unknown panel id: {panel_id!r}")

    def _forget_request(self, panel_id: int) -> None:
        # Forgetting the request is what makes a late answer harmless.
        request_id = self._request_of_panel.pop(panel_id, None)
        if request_id is not None:
            del self._panel_of_request[request_id]

    def _start_request(self, panel_id: int) -> int:
        self._last_request += 1
        request_id = self._last_request
        # On a retry the key exists already, so the opening order is kept.
        self._open[panel_id] = PanelView(LOADING)
        self._request_of_panel[panel_id] = request_id
        self._panel_of_request[request_id] = panel_id
        return request_id

    def _settle(self, request_id: int) -> Optional[int]:
        """Retire a live request and return its panel, or None if stale."""
        if not _is_int(request_id) or not 1 <= request_id <= self._last_request:
            raise ValueError(f"request was never started: {request_id!r}")
        panel_id = self._panel_of_request.pop(request_id, None)
        if panel_id is not None:
            del self._request_of_panel[panel_id]
        return panel_id


def run_events(
    events: Sequence[Sequence[Any]],
    panel_ids: Iterable[int] = (1, 2, 3),
    allow_multiple: bool = False,
    reuse_loaded: bool = False,
) -> List[List[List[Any]]]:
    """Play events on a fresh page and return what is visible after each one.

    Events are ["click", panel], ["close", panel], ["escape"],
    ["retry", panel], ["resolve", request, data] and
    ["reject", request, message]. Each snapshot lists the open panels in
    opening order as [panel, status, detail]. The detail is the data, the
    error message, or None while loading. An event that is not a list or tuple,
    an unknown event name or a wrong number of arguments raises ValueError.
    """
    page = PopoverController(panel_ids, allow_multiple, reuse_loaded)
    handlers = {
        "click": (page.click, 1),
        "close": (page.close, 1),
        "escape": (page.escape, 0),
        "retry": (page.retry, 1),
        "resolve": (page.resolve, 2),
        "reject": (page.reject, 2),
    }
    snapshots: List[List[List[Any]]] = []
    for event in events:
        if (
            not isinstance(event, (list, tuple))
            or not event
            or not isinstance(event[0], str)
            or event[0] not in handlers
        ):
            raise ValueError(f"unknown event: {event!r}")
        handler, arity = handlers[event[0]]
        if len(event) - 1 != arity:
            raise ValueError(f"wrong number of arguments: {event!r}")
        handler(*event[1:])
        snapshot = []
        for panel_id in page.open_panels():
            shown = page.view(panel_id)
            detail = shown.error if shown.status == FAILED else shown.data
            snapshot.append([panel_id, shown.status, detail])
        snapshots.append(snapshot)
    return snapshots


def place_panel(
    button: Rect,
    panel_size: Tuple[int, int],
    viewport_size: Tuple[int, int],
    gap: int = 8,
) -> Placement:
    """Return where a panel of (width, height) goes for a button.

    question.md states the placement rule. A width or height that is not
    positive, or a negative gap, raises ValueError.
    """
    panel_w, panel_h = panel_size
    view_w, view_h = viewport_size
    if min(button.width, button.height, panel_w, panel_h, view_w, view_h) <= 0:
        raise ValueError("widths and heights must be positive")
    if gap < 0:
        raise ValueError("gap must not be negative")

    centered = button.left + (button.width - panel_w) // 2
    # The outer max wins when the panel is wider than the viewport.
    left = max(0, min(centered, view_w - panel_w))

    below_top = button.top + button.height + gap
    above_top = button.top - gap - panel_h
    room_below = view_h - below_top
    room_above = button.top - gap
    if room_below >= panel_h:
        side = BELOW
    elif room_above >= panel_h:
        side = ABOVE
    else:
        side = BELOW if room_below >= room_above else ABOVE
    top = below_top if side == BELOW else above_top
    return Placement(left, max(0, min(top, view_h - panel_h)), side)
