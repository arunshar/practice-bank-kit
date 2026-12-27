"""Parcel tracker in four levels.

BasicParcelTracker covers levels 1 and 2, CourierTracker adds level 3, and ParcelTracker adds level 4.
GlobalUndoTracker covers the variant with one undo order for the whole system.
"""

from __future__ import annotations

import heapq

RANK_BY_COUNT = "count"
RANK_BY_TYPES = "types"


def _check_name(value: object, label: str) -> None:
    if not isinstance(value, str) or not value:
        raise ValueError(f"{label} must be a non-empty string, got {value!r}")


def _check_int(value: object, label: str, minimum: int) -> None:
    """Reject anything that is not an int of at least `minimum`. A bool is not a number here."""
    if isinstance(value, bool) or not isinstance(value, int) or value < minimum:
        raise ValueError(f"{label} must be an integer of at least {minimum}, got {value!r}")


class _Parcel:
    """All state of one parcel. Deleting the object deletes its courier data too."""

    __slots__ = ("parcel_id", "counts", "total", "shares", "courier", "history")

    def __init__(self, parcel_id: str) -> None:
        self.parcel_id = parcel_id
        self.counts: dict[str, int] = {}  # event type -> running total
        self.total = 0  # sum of counts.values(), kept up to date
        self.shares: dict[str, dict[str, int]] = {}  # event type -> courier -> part of the total
        self.courier: str | None = None
        self.history: list[str | None] = []  # courier before each assignment that can be undone


# ---------------------------------------------------------------------------
# Levels 1 and 2
# ---------------------------------------------------------------------------


class BasicParcelTracker:
    """Event counts for parcels, and a ranking of the parcels."""

    def __init__(self) -> None:
        self._parcels: dict[str, _Parcel] = {}

    def record_event(self, parcel_id: str, event_type: str, count: int) -> int:
        """Add count to the total of this event type on this parcel, and return the new total.

        A missing parcel or event type is created. An empty or non-string name, or a count that is
        not an integer of at least 1, raises ValueError.
        """
        _check_name(parcel_id, "parcel_id")
        _check_name(event_type, "event_type")
        _check_int(count, "count", 1)
        parcel = self._parcels.get(parcel_id)
        if parcel is None:
            parcel = self._parcels[parcel_id] = _Parcel(parcel_id)
        parcel.counts[event_type] = parcel.counts.get(event_type, 0) + count
        parcel.total += count
        return parcel.counts[event_type]

    def get_event_count(self, parcel_id: str, event_type: str) -> int | None:
        """Return the total, or None when the parcel or the event type does not exist."""
        _check_name(parcel_id, "parcel_id")
        _check_name(event_type, "event_type")
        parcel = self._parcels.get(parcel_id)
        return None if parcel is None else parcel.counts.get(event_type)

    def remove_event(self, parcel_id: str, event_type: str) -> bool:
        """Remove the event type from the parcel. Return True if it existed, and False otherwise.

        A parcel with no event types left is deleted.
        """
        _check_name(parcel_id, "parcel_id")
        _check_name(event_type, "event_type")
        parcel = self._parcels.get(parcel_id)
        if parcel is None or event_type not in parcel.counts:
            return False
        parcel.total -= parcel.counts.pop(event_type)
        parcel.shares.pop(event_type, None)  # stays empty before level 3
        if not parcel.counts:
            self._delete_parcel(parcel)
        return True

    def top_parcels(self, limit: int, rank_by: str = RANK_BY_COUNT) -> list[tuple[str, int]]:
        """Return up to limit pairs (parcel_id, score), highest score first, then smallest id.

        With RANK_BY_COUNT the score is the sum of all event totals of the parcel. With
        RANK_BY_TYPES it is the number of event types. A limit that is not an integer of at least
        0, or an unknown rank_by, raises ValueError.
        """
        _check_int(limit, "limit", 0)
        if rank_by == RANK_BY_COUNT:
            scored = ((p.parcel_id, p.total) for p in self._parcels.values())
        elif rank_by == RANK_BY_TYPES:
            scored = ((p.parcel_id, len(p.counts)) for p in self._parcels.values())
        else:
            raise ValueError(f"unknown rank_by {rank_by!r}")
        return heapq.nsmallest(limit, scored, key=lambda pair: (-pair[1], pair[0]))

    def _delete_parcel(self, parcel: _Parcel) -> None:
        del self._parcels[parcel.parcel_id]


# ---------------------------------------------------------------------------
# Level 3
# ---------------------------------------------------------------------------


class CourierTracker(BasicParcelTracker):
    """Adds couriers. A parcel has at most one courier, and a courier can have many parcels."""

    def __init__(self) -> None:
        super().__init__()
        self._held: dict[str, set[str]] = {}  # courier -> ids of the parcels held now

    def assign_courier(self, parcel_id: str, courier_id: str) -> bool:
        """Make this courier the parcel's courier, in place of any other one, and return True.

        Return False and change nothing when the parcel does not exist or already has this courier.
        """
        _check_name(parcel_id, "parcel_id")
        _check_name(courier_id, "courier_id")
        parcel = self._parcels.get(parcel_id)
        if parcel is None or parcel.courier == courier_id:
            return False
        self._remember_assignment(parcel, courier_id)
        self._set_courier(parcel, courier_id)
        return True

    def get_courier(self, parcel_id: str) -> str | None:
        """Return the parcel's courier, or None when it has none or does not exist."""
        _check_name(parcel_id, "parcel_id")
        parcel = self._parcels.get(parcel_id)
        return None if parcel is None else parcel.courier

    def get_courier_parcels(self, courier_id: str) -> list[str]:
        """Return the ids of the parcels that the courier has now, in ascending order."""
        _check_name(courier_id, "courier_id")
        return sorted(self._held.get(courier_id, ()))

    def record_courier_event(
        self, courier_id: str, parcel_id: str, event_type: str, count: int
    ) -> int | None:
        """Record an event as this courier, and return the parcel's new total for the event type.

        Return None and change nothing when the parcel does not exist or its courier is another
        one or nobody. Bad arguments raise ValueError, as in record_event.
        """
        _check_name(courier_id, "courier_id")
        _check_name(parcel_id, "parcel_id")
        _check_name(event_type, "event_type")
        _check_int(count, "count", 1)
        parcel = self._parcels.get(parcel_id)
        if parcel is None or parcel.courier != courier_id:
            return None
        share = parcel.shares.setdefault(event_type, {})
        share[courier_id] = share.get(courier_id, 0) + count
        return self.record_event(parcel_id, event_type, count)

    def get_courier_event_count(
        self, courier_id: str, parcel_id: str, event_type: str
    ) -> int | None:
        """Return the part of the parcel's total that this courier recorded.

        Return None when the courier recorded nothing there. The answer does not depend on who the
        parcel's courier is now.
        """
        _check_name(courier_id, "courier_id")
        _check_name(parcel_id, "parcel_id")
        _check_name(event_type, "event_type")
        parcel = self._parcels.get(parcel_id)
        return None if parcel is None else parcel.shares.get(event_type, {}).get(courier_id)

    def _remember_assignment(self, parcel: _Parcel, new_courier: str) -> None:
        """Hook for level 4. It runs just before the courier changes."""

    def _set_courier(self, parcel: _Parcel, courier_id: str | None) -> None:
        """The only place that changes a courier, so both directions of the link stay equal."""
        if parcel.courier is not None:
            held = self._held[parcel.courier]
            held.remove(parcel.parcel_id)
            if not held:
                del self._held[parcel.courier]
        parcel.courier = courier_id
        if courier_id is not None:
            self._held.setdefault(courier_id, set()).add(parcel.parcel_id)

    def _delete_parcel(self, parcel: _Parcel) -> None:
        self._set_courier(parcel, None)
        super()._delete_parcel(parcel)


# ---------------------------------------------------------------------------
# Level 4
# ---------------------------------------------------------------------------


class ParcelTracker(CourierTracker):
    """Adds undo of the courier assignments of one parcel, and courier sign-out."""

    def __init__(self) -> None:
        super().__init__()
        self._signed_in: set[str] = set()

    def undo_courier_change(self, parcel_id: str) -> bool:
        """Undo the parcel's latest assignment that is not yet undone, and return True.

        The parcel gets the courier from just before that assignment. It gets no courier when it
        had none then, or when that courier is not signed in now. Return False when the parcel does
        not exist or has no assignment left to undo.
        """
        _check_name(parcel_id, "parcel_id")
        parcel = self._parcels.get(parcel_id)
        if parcel is None or not parcel.history:
            return False
        previous = parcel.history.pop()
        # The check happens here, so sign_out never has to search the histories.
        self._set_courier(parcel, previous if previous in self._signed_in else None)
        return True

    def sign_out(self, courier_id: str) -> list[str] | None:
        """Sign the courier out, and return the ids of the released parcels in ascending order.

        The released parcels have no courier. Return None when the courier is not signed in. An
        assignment signs a courier in. A sign-out is not a change that undo_courier_change undoes.
        """
        _check_name(courier_id, "courier_id")
        if courier_id not in self._signed_in:
            return None
        self._signed_in.remove(courier_id)
        released = self.get_courier_parcels(courier_id)
        for parcel_id in released:
            self._set_courier(self._parcels[parcel_id], None)
        return released

    def _remember_assignment(self, parcel: _Parcel, new_courier: str) -> None:
        parcel.history.append(parcel.courier)
        self._signed_in.add(new_courier)


# ---------------------------------------------------------------------------
# Variant: one undo order for the whole system
# ---------------------------------------------------------------------------


class GlobalUndoTracker(CourierTracker):
    """Level 4 variant. One undo reverses the latest courier change anywhere, sign-outs included."""

    def __init__(self) -> None:
        super().__init__()
        self._signed_in: set[str] = set()
        # Each entry is (is_sign_out, courier before the change, changed parcels).
        self._journal: list[tuple[bool, str | None, list[_Parcel]]] = []

    def sign_out(self, courier_id: str) -> list[str] | None:
        """Sign the courier out, and return the ids of the released parcels in ascending order.

        Return None when the courier is not signed in. An assignment signs a courier in.
        """
        _check_name(courier_id, "courier_id")
        if courier_id not in self._signed_in:
            return None
        self._signed_in.remove(courier_id)
        released = self.get_courier_parcels(courier_id)
        parcels = [self._parcels[parcel_id] for parcel_id in released]
        for parcel in parcels:
            self._set_courier(parcel, None)
        self._journal.append((True, courier_id, parcels))
        return released

    def undo_last_change(self) -> bool:
        """Undo the latest assignment or sign-out that is not yet undone, and return True.

        Undoing a sign-out signs the courier in and gives back the released parcels. Parcels that
        were deleted since the change stay deleted, and an assignment of a deleted parcel is
        skipped. Return False when nothing is left to undo.
        """
        while self._journal:
            is_sign_out, before, parcels = self._journal.pop()
            # An identity test: a new parcel with a reused id is a different parcel.
            alive = [p for p in parcels if self._parcels.get(p.parcel_id) is p]
            for parcel in alive:
                self._set_courier(parcel, before)
            if is_sign_out:
                self._signed_in.add(before)
            if alive or is_sign_out:
                return True
        return False

    def _remember_assignment(self, parcel: _Parcel, new_courier: str) -> None:
        self._journal.append((False, parcel.courier, [parcel]))
        self._signed_in.add(new_courier)
