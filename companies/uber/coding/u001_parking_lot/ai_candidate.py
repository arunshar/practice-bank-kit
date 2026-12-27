"""Multi-level parking lot with slot ids, license plates or tickets as the key.

Each level keeps a min-heap of free positions per slot type, so parking a car or
a motorcycle does not scan the level. Larger vehicles use a linear scan for a run
of consecutive slots. Billing rules are strategies that the garage calls at exit.
"""

from __future__ import annotations

import heapq
from abc import ABC, abstractmethod
from dataclasses import dataclass
from enum import Enum
from typing import Mapping, Optional, Sequence


class ParkingError(ValueError):
    """A request that the current state of the lot does not allow."""


class SlotType(Enum):
    """The two slot types. The plate-keyed loops call them MOTORCYCLE and REGULAR."""

    BIKE = "bike"
    CAR = "car"
    MOTORCYCLE = "bike"  # the same member as BIKE
    REGULAR = "car"  # the same member as CAR


# ---------------------------------------------------------------- vehicles


class Vehicle(ABC):
    """A vehicle with a license plate. Raise ValueError for a blank plate."""

    def __init__(self, license_plate: str) -> None:
        if not isinstance(license_plate, str) or not license_plate.strip():
            raise ValueError("license_plate must be a non-blank string")
        self._license_plate = license_plate

    @property
    def license_plate(self) -> str:
        """The plate, which is read-only because the lot uses it as a key."""
        return self._license_plate

    @property
    @abstractmethod
    def slot_preference(self) -> tuple[SlotType, ...]:
        """The slot types that this vehicle may use, best type first."""

    @property
    @abstractmethod
    def slots_needed(self) -> int:
        """The number of consecutive slots that this vehicle takes on one level."""


class Motorcycle(Vehicle):
    """Uses one bike slot, or one car slot when no bike slot is free."""

    slot_preference = (SlotType.BIKE, SlotType.CAR)
    slots_needed = 1


class Car(Vehicle):
    """Uses one car slot."""

    slot_preference = (SlotType.CAR,)
    slots_needed = 1


class Bus(Vehicle):
    """Uses five consecutive car slots on one level."""

    slot_preference = (SlotType.CAR,)
    slots_needed = 5


# ------------------------------------------------------------------ levels


@dataclass
class _Slot:
    """One physical slot and the vehicle that currently holds it."""

    slot_id: str
    slot_type: SlotType
    position: int
    vehicle: Optional[Vehicle] = None

    @property
    def is_free(self) -> bool:
        return self.vehicle is None


class _Level:
    """One row of slots with free positions and free counts by type."""

    def __init__(self, slots: Sequence[tuple[str, SlotType]]) -> None:
        self.slots: list[_Slot] = []
        self._free_count: dict[SlotType, int] = {t: 0 for t in SlotType}
        self._heaps: dict[SlotType, list[int]] = {t: [] for t in SlotType}
        self._in_heap: list[bool] = []
        for position, (slot_id, slot_type) in enumerate(slots):
            if not isinstance(slot_id, str) or not slot_id.strip():
                raise ValueError("slot_id must be a non-blank string")
            if not isinstance(slot_type, SlotType):
                raise ValueError("slot type must be a SlotType")
            self.slots.append(_Slot(slot_id, slot_type, position))
            self._free_count[slot_type] += 1
            self._heaps[slot_type].append(position)
            self._in_heap.append(True)

    def free_count(self, slot_type: SlotType) -> int:
        """Return the number of free slots of this type."""
        return self._free_count[slot_type]

    def find(self, slot_type: SlotType, count: int) -> list[_Slot]:
        """Return the first consecutive free slots for a vehicle, or an empty list."""
        if self._free_count[slot_type] < count:
            return []
        if count == 1:
            return [self._lowest_free(slot_type)]
        return self._find_run(count)

    def occupy(self, slots: Sequence[_Slot], vehicle: Vehicle) -> None:
        """Assign the slots to the vehicle."""
        for slot in slots:
            slot.vehicle = vehicle
            self._free_count[slot.slot_type] -= 1

    def release(self, slots: Sequence[_Slot]) -> None:
        """Mark the slots as free and make them available for reuse."""
        for slot in slots:
            slot.vehicle = None
            self._free_count[slot.slot_type] += 1
            if not self._in_heap[slot.position]:
                self._in_heap[slot.position] = True
                heapq.heappush(self._heaps[slot.slot_type], slot.position)

    def _lowest_free(self, slot_type: SlotType) -> _Slot:
        """Return the free slot with the lowest position, dropping stale entries."""
        heap = self._heaps[slot_type]
        while not self.slots[heap[0]].is_free:
            self._in_heap[heapq.heappop(heap)] = False
        return self.slots[heap[0]]

    def _find_run(self, count: int) -> list[_Slot]:
        """Return the first run of consecutive free slots with this length."""
        run_length = 0
        for slot in self.slots:
            if slot.is_free and slot.slot_type is SlotType.CAR:
                run_length += 1
                if run_length == count:
                    end = slot.position + 1
                    return self.slots[end - count : end]
            else:
                run_length = 0
        return []


# -------------------------------------------------------------- slot-keyed lot


class ParkingLot:
    """A lot with levels numbered from 0. Vehicles leave by slot id."""

    def __init__(self, levels: Sequence[Sequence[tuple[str, SlotType]]]) -> None:
        """Create an empty lot from one list of (slot id, slot type) per level.

        Raise ValueError for a blank or repeated slot id or a wrong slot type.
        """
        self._levels = [_Level(slots) for slots in levels]
        self._index: dict[str, tuple[_Level, _Slot]] = {}
        for level in self._levels:
            for slot in level.slots:
                if slot.slot_id in self._index:
                    raise ValueError(f"duplicate slot id {slot.slot_id!r}")
                self._index[slot.slot_id] = (level, slot)
        self._slots_by_plate: dict[str, list[_Slot]] = {}

    def park(self, vehicle: Vehicle) -> Optional[str]:
        """Park the vehicle and return its first slot id, or None when nothing fits.

        Raise ParkingError if the plate is already parked.
        """
        if not isinstance(vehicle, Vehicle):
            raise ValueError("vehicle must be a Vehicle")
        plate = vehicle.license_plate
        if plate in self._slots_by_plate:
            raise ParkingError(f"{plate!r} is already parked")
        for level in self._levels:
            for slot_type in vehicle.slot_preference:
                slots = level.find(slot_type, vehicle.slots_needed)
                if slots:
                    level.occupy(slots, vehicle)
                    self._slots_by_plate[plate] = slots
                    return slots[0].slot_id
        return None

    def unpark(self, slot_id: str) -> None:
        """Remove the vehicle in this slot and free every slot that it holds.

        Raise ValueError for an unknown slot id and ParkingError for a free slot.
        """
        if not isinstance(slot_id, str) or slot_id not in self._index:
            raise ValueError(f"unknown slot id {slot_id!r}")
        level, slot = self._index[slot_id]
        if slot.vehicle is None:
            raise ParkingError(f"slot {slot_id!r} is already free")
        level.release(self._slots_by_plate.pop(slot.vehicle.license_plate))

    def available_slots(self, level: int, slot_type: SlotType) -> int:
        """Return the number of free slots of this type on this level.

        Raise ValueError for a level that does not exist or a wrong slot type.
        """
        if not isinstance(level, int) or isinstance(level, bool):
            raise ValueError("level must be an integer")
        if not 0 <= level < len(self._levels):
            raise ValueError(f"no level {level}")
        if not isinstance(slot_type, SlotType):
            raise ValueError("slot_type must be a SlotType")
        return self._levels[level].free_count(slot_type)

    def slots_of(self, license_plate: str) -> tuple[str, ...]:
        """Return the slot ids that this plate holds, or () if it is not parked."""
        if not isinstance(license_plate, str):
            raise ValueError("license_plate must be a string")
        return tuple(s.slot_id for s in self._slots_by_plate.get(license_plate, ()))


# ------------------------------------------------------------- plate-keyed lot


@dataclass(frozen=True)
class ParkingAssignment:
    """One parked vehicle and the spot that it holds."""

    license_plate: str
    spot_id: str


class PlateParkingLot:
    """A lot without levels. Operations are keyed on license plates."""

    def __init__(self, spots: Sequence[tuple[str, SlotType]]) -> None:
        """Create an empty lot. Raise ValueError for a repeated or blank spot id."""
        self._lot = ParkingLot([spots])

    def park(self, vehicle: Vehicle) -> ParkingAssignment:
        """Park the vehicle and return its assignment.

        Raise ParkingError if the plate is already parked or no spot fits, and
        ValueError for a vehicle that needs more than one spot.
        """
        if not isinstance(vehicle, Vehicle) or vehicle.slots_needed != 1:
            raise ValueError("vehicle must be a Vehicle that uses one spot")
        spot_id = self._lot.park(vehicle)
        if spot_id is None:
            raise ParkingError("no compatible spot is free")
        return ParkingAssignment(vehicle.license_plate, spot_id)

    def unpark(self, license_plate: str) -> ParkingAssignment:
        """Free the spot of this plate and return the assignment that ended.

        Raise ParkingError if the plate is not parked.
        """
        assignment = self.check_car(license_plate)
        if assignment is None:
            raise ParkingError(f"{license_plate!r} is not parked")
        self._lot.unpark(assignment.spot_id)
        return assignment

    def check_car(self, license_plate: str) -> Optional[ParkingAssignment]:
        """Return the assignment of this plate, or None if it is not parked."""
        held = self._lot.slots_of(license_plate)
        return ParkingAssignment(license_plate, held[0]) if held else None


# --------------------------------------------------- billing, tickets and log


def _check_whole_number(value: int, name: str) -> None:
    if not isinstance(value, int) or isinstance(value, bool) or value < 0:
        raise ValueError(f"{name} must be a whole number that is not negative")


class Billing(ABC):
    """A rule that prices one stay."""

    @abstractmethod
    def fee(self, vehicle: Vehicle, minutes: int) -> int:
        """Return the price in cents for a stay of this many minutes."""


class HourlyRate(Billing):
    """Charge every started hour at the rate of the vehicle class."""

    def __init__(self, cents_per_hour: Mapping[type[Vehicle], int]) -> None:
        for rate in cents_per_hour.values():
            _check_whole_number(rate, "rate")
        self._rates = dict(cents_per_hour)

    def fee(self, vehicle: Vehicle, minutes: int) -> int:
        """Return the price in cents. Raise ValueError for a class with no rate."""
        _check_whole_number(minutes, "minutes")
        if type(vehicle) not in self._rates:
            raise ValueError(f"no rate for {type(vehicle).__name__}")
        started_hours = minutes // 60 + 1
        return started_hours * self._rates[type(vehicle)]


class FlatRate(Billing):
    """Charge the same price for every stay."""

    def __init__(self, cents: int) -> None:
        _check_whole_number(cents, "cents")
        self._cents = cents

    def fee(self, vehicle: Vehicle, minutes: int) -> int:
        """Return the fixed price in cents."""
        _check_whole_number(minutes, "minutes")
        return self._cents


class MembershipRate(Billing):
    """Let member plates park free and price all others by a second rule."""

    def __init__(self, member_plates: Sequence[str], others: Billing) -> None:
        self._members = frozenset(member_plates)
        self._others = others

    def fee(self, vehicle: Vehicle, minutes: int) -> int:
        """Return 0 for a member and the price from others otherwise."""
        _check_whole_number(minutes, "minutes")
        if vehicle.license_plate in self._members:
            return 0
        return self._others.fee(vehicle, minutes)


@dataclass(frozen=True)
class Ticket:
    """Proof of one check-in."""

    ticket_id: str
    vehicle: Vehicle
    slot_ids: tuple[str, ...]
    entry_minute: int


@dataclass(frozen=True)
class Receipt:
    """The result of one check-out."""

    ticket_id: str
    exit_minute: int
    fee_cents: int


@dataclass(frozen=True)
class ParkingEvent:
    """One log line. The action is "enter" or "exit"."""

    minute: int
    action: str
    license_plate: str
    slot_ids: tuple[str, ...]


class ParkingGarage:
    """A multi-level lot with tickets, fees and an entry and exit log."""

    def __init__(
        self,
        levels: Sequence[Sequence[tuple[str, SlotType]]],
        billing: Billing,
    ) -> None:
        """Create an empty garage with the same level format as ParkingLot."""
        self._lot = ParkingLot(levels)
        self._billing = billing
        self._open: dict[str, Ticket] = {}
        self._issued = 0
        self._events: list[ParkingEvent] = []

    def check_in(self, vehicle: Vehicle, minute: int) -> Optional[Ticket]:
        """Park the vehicle and return a new ticket, or None when nothing fits.

        Raise ParkingError if the plate is already parked.
        """
        _check_whole_number(minute, "minute")
        if self._lot.park(vehicle) is None:
            return None
        self._issued += 1
        slot_ids = self._lot.slots_of(vehicle.license_plate)
        ticket = Ticket(f"T{self._issued}", vehicle, slot_ids, minute)
        self._open[ticket.ticket_id] = ticket
        self._events.append(
            ParkingEvent(minute, "enter", vehicle.license_plate, slot_ids)
        )
        return ticket

    def check_out(self, ticket_id: str, minute: int) -> Receipt:
        """End the stay of this ticket, free its slots and return the receipt.

        Raise ParkingError for an unknown or used ticket, and ValueError for an
        exit before the entry. A failed call changes nothing.
        """
        _check_whole_number(minute, "minute")
        if not isinstance(ticket_id, str):
            raise ValueError("ticket_id must be a string")
        ticket = self._open.get(ticket_id)
        if ticket is None:
            raise ParkingError(f"ticket {ticket_id!r} is unknown or already used")
        if minute < ticket.entry_minute:
            raise ValueError("exit is before entry")
        fee = self._billing.fee(ticket.vehicle, minute - ticket.entry_minute)
        self._lot.unpark(ticket.slot_ids[0])
        del self._open[ticket_id]
        self._events.append(
            ParkingEvent(minute, "exit", ticket.vehicle.license_plate, ticket.slot_ids)
        )
        return Receipt(ticket_id, minute, fee)

    def available_slots(self, level: int, slot_type: SlotType) -> int:
        """Return the number of free slots of this type on this level."""
        return self._lot.available_slots(level, slot_type)

    def events(self) -> tuple[ParkingEvent, ...]:
        """Return every entry and exit so far, oldest first."""
        return tuple(self._events)
