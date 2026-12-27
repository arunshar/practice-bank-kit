"""Parking lot with three vehicle types, three spot sizes and charging spots."""

from __future__ import annotations

import heapq
from dataclasses import dataclass
from enum import Enum, IntEnum
from typing import Iterable, Optional


class SpotSize(IntEnum):
    """Spot sizes. A larger value is a larger spot."""

    SMALL = 1
    MEDIUM = 2
    LARGE = 3


class VehicleType(Enum):
    """The three supported vehicle types."""

    MOTORCYCLE = "motorcycle"
    CAR = "car"
    TRUCK = "truck"


class Priority(Enum):
    """Which preference counts first when a vehicle chooses a spot."""

    CHARGER_FIRST = "charger_first"
    SIZE_FIRST = "size_first"


# The smallest size that each vehicle type fits in. Larger sizes also fit.
_MIN_SIZE = {
    VehicleType.MOTORCYCLE: SpotSize.SMALL,
    VehicleType.CAR: SpotSize.MEDIUM,
    VehicleType.TRUCK: SpotSize.LARGE,
}


@dataclass(frozen=True)
class Vehicle:
    """A vehicle. Raise ValueError for a blank plate or a wrong field type."""

    plate: str
    vehicle_type: VehicleType
    is_electric: bool = False

    def __post_init__(self) -> None:
        if not isinstance(self.plate, str) or not self.plate.strip():
            raise ValueError("plate must be a non-blank string")
        if not isinstance(self.vehicle_type, VehicleType):
            raise ValueError("vehicle_type must be a VehicleType")
        if not isinstance(self.is_electric, bool):
            raise ValueError("is_electric must be a bool")


@dataclass(frozen=True)
class Spot:
    """A spot. Raise ValueError for a non-positive id or a wrong field type."""

    spot_id: int
    size: SpotSize
    has_charger: bool = False

    def __post_init__(self) -> None:
        # bool is a subclass of int, so True would otherwise pass as id 1.
        if (
            not isinstance(self.spot_id, int)
            or isinstance(self.spot_id, bool)
            or self.spot_id <= 0
        ):
            raise ValueError("spot_id must be a positive integer")
        if not isinstance(self.size, SpotSize):
            raise ValueError("size must be a SpotSize")
        if not isinstance(self.has_charger, bool):
            raise ValueError("has_charger must be a bool")


class ParkingLot:
    """A lot that assigns each vehicle to its best free spot."""

    def __init__(
        self,
        spots: Iterable[Spot],
        priority: Priority = Priority.CHARGER_FIRST,
    ) -> None:
        """Create an empty lot. Raise ValueError for a duplicate spot id."""
        if not isinstance(priority, Priority):
            raise ValueError("priority must be a Priority")
        self._priority = priority
        # One min-heap of free spot ids for each (size, has_charger) group.
        self._free: dict[tuple[SpotSize, bool], list[int]] = {
            (size, charger): [] for size in SpotSize for charger in (False, True)
        }
        seen: set[int] = set()
        for spot in spots:
            if not isinstance(spot, Spot):
                raise ValueError("spots must contain Spot objects")
            if spot.spot_id in seen:
                raise ValueError(f"duplicate spot id {spot.spot_id}")
            seen.add(spot.spot_id)
            self._free[(spot.size, spot.has_charger)].append(spot.spot_id)
        for heap in self._free.values():
            heapq.heapify(heap)
        # plate -> the spot that it holds. This is the only record of occupancy.
        self._held: dict[str, Spot] = {}

    def park(self, vehicle: Vehicle) -> Optional[int]:
        """Assign the best free spot and return its id, or None if none fits.

        Raise ValueError if the vehicle is already parked.
        """
        if not isinstance(vehicle, Vehicle):
            raise ValueError("vehicle must be a Vehicle")
        if vehicle.plate in self._held:
            raise ValueError(f"{vehicle.plate} is already parked")
        for size, charger in self._groups_in_order(vehicle):
            heap = self._free[(size, charger)]
            if heap:
                spot = Spot(heapq.heappop(heap), size, charger)
                self._held[vehicle.plate] = spot
                return spot.spot_id
        return None

    def leave(self, plate: str) -> int:
        """Free the spot held by this plate and return the spot id.

        Raise ValueError if the plate is not parked.
        """
        if plate not in self._held:
            raise ValueError(f"{plate!r} is not parked")
        spot = self._held.pop(plate)
        heapq.heappush(self._free[(spot.size, spot.has_charger)], spot.spot_id)
        return spot.spot_id

    def spot_of(self, plate: str) -> Optional[int]:
        """Return the spot id held by this plate, or None if it is not parked."""
        spot = self._held.get(plate)
        return None if spot is None else spot.spot_id

    def free_count(self, size: SpotSize, has_charger: Optional[bool] = None) -> int:
        """Return the number of free spots of this size.

        When has_charger is given, count only the spots with that value.
        Raise ValueError for a wrong size or charger value.
        """
        if not isinstance(size, SpotSize):
            raise ValueError("size must be a SpotSize")
        if has_charger is None:
            return len(self._free[(size, False)]) + len(self._free[(size, True)])
        if not isinstance(has_charger, bool):
            raise ValueError("has_charger must be a bool or None")
        return len(self._free[(size, has_charger)])

    def _groups_in_order(self, vehicle: Vehicle) -> list[tuple[SpotSize, bool]]:
        """List the groups that fit this vehicle, best group first."""
        sizes = [s for s in SpotSize if s >= _MIN_SIZE[vehicle.vehicle_type]]
        chargers = (vehicle.is_electric, not vehicle.is_electric)
        if self._priority is Priority.CHARGER_FIRST:
            return [(size, charger) for charger in chargers for size in sizes]
        return [(size, charger) for size in sizes for charger in chargers]
