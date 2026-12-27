"""State logic of an in-memory parking lot app, kept separate from any screen."""

from __future__ import annotations

import json
from dataclasses import dataclass, field, replace
from typing import Any, Iterator, Mapping, Optional, Union

MAX_PLATE_LENGTH = 10
MS_PER_HOUR = 3_600_000
HOURLY_RATE_CENTS: Mapping[str, int] = {"car": 300, "motorcycle": 150, "truck": 500}
VEHICLE_TYPES: tuple[str, ...] = tuple(HOURLY_RATE_CENTS)

INVALID_PLATE = "invalid_plate"
INVALID_TYPE = "invalid_type"
DUPLICATE_PLATE = "duplicate_plate"
LOT_FULL = "lot_full"
NOT_PARKED = "not_parked"

_SAVE_VERSION = 1


# ------------------------------------------------------------------- data


@dataclass(frozen=True)
class ParkedVehicle:
    """One parked vehicle, with its normalized plate and its entry time."""

    plate: str
    vehicle_type: str
    entered_at_ms: int


@dataclass(frozen=True)
class Receipt:
    """What a vehicle owes when it leaves."""

    plate: str
    spot_id: str
    duration_ms: int
    fee_cents: int


@dataclass(frozen=True)
class LotState:
    """The state that next_state receives and returns.

    vehicles maps a spot id to the vehicle in it, and a free spot has no entry.
    error, assigned_spot and receipt describe only the latest action.
    """

    floors: int
    spots_per_floor: int
    vehicles: Mapping[str, ParkedVehicle] = field(default_factory=dict)
    error: Optional[str] = None
    assigned_spot: Optional[str] = None
    receipt: Optional[Receipt] = None


@dataclass(frozen=True)
class Park:
    """The user clicked Park."""

    plate: str
    vehicle_type: str
    at_ms: int


@dataclass(frozen=True)
class Leave:
    """The user clicked Leave for this plate."""

    plate: str
    at_ms: int


@dataclass(frozen=True)
class Dismiss:
    """The user closed the message about the latest action."""


Action = Union[Park, Leave, Dismiss]


@dataclass(frozen=True)
class SpotRow:
    """One cell of the grid. plate and vehicle_type are None for a free spot."""

    spot_id: str
    floor: int
    number: int
    plate: Optional[str]
    vehicle_type: Optional[str]


@dataclass(frozen=True)
class FloorStats:
    """Counts for one floor. by_type has one entry for every vehicle type."""

    floor: int
    total: int
    occupied: int
    free: int
    by_type: Mapping[str, int]


# ---------------------------------------------------------------- helpers


def _is_int(value: Any, minimum: int) -> bool:
    # bool is a subclass of int, so compare the exact type.
    return type(value) is int and value >= minimum


def _is_vehicle_type(value: Any) -> bool:
    return isinstance(value, str) and value in HOURLY_RATE_CENTS


def _all_spots(state: LotState) -> Iterator[tuple[int, int, str]]:
    """Yield (floor, number, spot id) in allocation order."""
    for floor in range(1, state.floors + 1):
        for number in range(1, state.spots_per_floor + 1):
            yield floor, number, f"F{floor}-S{number}"


def _spot_of(state: LotState, plate: str) -> Optional[str]:
    for spot_id, vehicle in state.vehicles.items():
        if vehicle.plate == plate:
            return spot_id
    return None


# ------------------------------------------------------------ base problem


def create_lot(floors: int, spots_per_floor: int) -> LotState:
    """Return an empty lot. Raise ValueError unless both sizes are integers >= 1."""
    if not _is_int(floors, 1) or not _is_int(spots_per_floor, 1):
        raise ValueError("floors and spots_per_floor must be integers >= 1")
    return LotState(floors, spots_per_floor)


def normalize_plate(raw: str) -> Optional[str]:
    """Return the plate in its stored form, or None when it is not valid.

    Spaces and hyphens are removed and letters become upper case. The result
    must have 1 to MAX_PLATE_LENGTH characters, each a letter or a digit 0-9.
    """
    if not isinstance(raw, str):
        return None
    plate = raw.replace(" ", "").replace("-", "").upper()
    if not 1 <= len(plate) <= MAX_PLATE_LENGTH:
        return None
    # isalpha accepts letters of every script. isdigit would also accept
    # characters such as a superscript two, so name the ten digits.
    if not all(ch.isalpha() or ch in "0123456789" for ch in plate):
        return None
    return plate


def next_state(state: LotState, action: Action) -> LotState:
    """Return the state after the action, and leave the given state unchanged.

    A rejected Park or Leave keeps the same vehicles and sets error to one of
    the five error codes. Every accepted action clears error. assigned_spot is
    set only by an accepted Park, and receipt only by an accepted Leave.
    Raise ValueError for an unknown action or a bad time.
    """
    # Messages belong to the latest action only, so start without them.
    base = replace(state, error=None, assigned_spot=None, receipt=None)
    if isinstance(action, Dismiss):
        return base
    if not isinstance(action, (Park, Leave)):
        raise ValueError("unknown action")
    if not _is_int(action.at_ms, 0):
        raise ValueError("at_ms must be a non-negative integer")

    plate = normalize_plate(action.plate)
    if plate is None:
        return replace(base, error=INVALID_PLATE)
    if isinstance(action, Park):
        return _park(base, plate, action)
    return _leave(base, plate, action)


def _park(base: LotState, plate: str, action: Park) -> LotState:
    if not _is_vehicle_type(action.vehicle_type):
        return replace(base, error=INVALID_TYPE)
    if _spot_of(base, plate) is not None:
        return replace(base, error=DUPLICATE_PLATE)
    # The spot is chosen here, from the state that this very step replaces.
    # The scan passes only taken spots, so it takes at most vehicles + 1 steps.
    for _, _, spot_id in _all_spots(base):
        if spot_id not in base.vehicles:
            vehicle = ParkedVehicle(plate, action.vehicle_type, action.at_ms)
            return replace(
                base,
                vehicles={**base.vehicles, spot_id: vehicle},
                assigned_spot=spot_id,
            )
    return replace(base, error=LOT_FULL)


def _leave(base: LotState, plate: str, action: Leave) -> LotState:
    spot_id = _spot_of(base, plate)
    if spot_id is None:
        return replace(base, error=NOT_PARKED)
    vehicle = base.vehicles[spot_id]
    # A device clock can move backwards. That must not trap a vehicle.
    duration_ms = max(0, action.at_ms - vehicle.entered_at_ms)
    fee = fee_cents(vehicle.vehicle_type, duration_ms)
    remaining = {key: v for key, v in base.vehicles.items() if key != spot_id}
    return replace(
        base,
        vehicles=remaining,
        receipt=Receipt(plate, spot_id, duration_ms, fee),
    )


def spot_rows(state: LotState) -> list[SpotRow]:
    """Return one row for every spot, by floor and then by number."""
    rows = []
    for floor, number, spot_id in _all_spots(state):
        vehicle = state.vehicles.get(spot_id)
        rows.append(
            SpotRow(
                spot_id,
                floor,
                number,
                vehicle.plate if vehicle else None,
                vehicle.vehicle_type if vehicle else None,
            )
        )
    return rows


def floor_stats(state: LotState) -> list[FloorStats]:
    """Return the counts of every floor, in floor order."""
    by_type = [dict.fromkeys(VEHICLE_TYPES, 0) for _ in range(state.floors)]
    for floor, _, spot_id in _all_spots(state):
        vehicle = state.vehicles.get(spot_id)
        if vehicle is not None:
            by_type[floor - 1][vehicle.vehicle_type] += 1
    total = state.spots_per_floor
    return [
        FloorStats(i, total, sum(counts.values()), total - sum(counts.values()), counts)
        for i, counts in enumerate(by_type, start=1)
    ]


# ---------------------------------------------------------------- variants


def search_by_plate(state: LotState, query: str) -> list[SpotRow]:
    """Return the taken spots whose plate contains the query, in grid order.

    Spaces, hyphens and letter case in the query do not matter. A query that is
    empty after that cleaning matches every parked vehicle.
    """
    wanted = query.replace(" ", "").replace("-", "").upper()
    return [r for r in spot_rows(state) if r.plate is not None and wanted in r.plate]


def fee_cents(vehicle_type: str, duration_ms: int) -> int:
    """Return the price of a stay in cents. Every started hour is charged.

    Raise ValueError for an unknown type or a duration that is not an integer >= 0.
    """
    if not _is_vehicle_type(vehicle_type):
        raise ValueError("unknown vehicle type")
    if not _is_int(duration_ms, 0):
        raise ValueError("duration_ms must be a non-negative integer")
    started_hours = (duration_ms + MS_PER_HOUR - 1) // MS_PER_HOUR
    return started_hours * HOURLY_RATE_CENTS[vehicle_type]


def save_lot(state: LotState) -> str:
    """Return the lot as JSON text. Messages about the latest action are left out."""
    return json.dumps(
        {
            "version": _SAVE_VERSION,
            "floors": state.floors,
            "spotsPerFloor": state.spots_per_floor,
            "vehicles": {
                spot_id: {
                    "plate": v.plate,
                    "type": v.vehicle_type,
                    "enteredAt": v.entered_at_ms,
                }
                for spot_id, v in state.vehicles.items()
            },
        }
    )


def load_lot(text: Optional[str], floors: int, spots_per_floor: int) -> LotState:
    """Return the saved lot, or an empty lot when the text cannot be trusted.

    The text is rejected as a whole when it is None, is not valid JSON, has
    another version or lot size, or breaks a rule that next_state maintains.
    Raise ValueError when the requested sizes are not integers >= 1.
    """
    empty = create_lot(floors, spots_per_floor)
    if text is None:
        return empty
    try:
        data = json.loads(text)
    except (ValueError, RecursionError):
        return empty
    if not isinstance(data, dict):
        return empty
    header = (data.get("version"), data.get("floors"), data.get("spotsPerFloor"))
    if not all(_is_int(value, 1) for value in header):
        return empty
    if header != (_SAVE_VERSION, floors, spots_per_floor):
        return empty
    saved = data.get("vehicles")
    if not isinstance(saved, dict):
        return empty

    known_ids = {spot_id for _, _, spot_id in _all_spots(empty)}
    vehicles: dict[str, ParkedVehicle] = {}
    plates: set[str] = set()
    for spot_id, item in saved.items():
        if spot_id not in known_ids or not isinstance(item, dict):
            return empty
        plate, kind, entered = item.get("plate"), item.get("type"), item.get("enteredAt")
        if plate is None or normalize_plate(plate) != plate or plate in plates:
            return empty
        if not _is_vehicle_type(kind) or not _is_int(entered, 0):
            return empty
        plates.add(plate)
        vehicles[spot_id] = ParkedVehicle(plate, kind, entered)
    return replace(empty, vehicles=vehicles)
