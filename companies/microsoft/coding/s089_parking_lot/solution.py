"""Parking lot with vehicle types, spot tiers, tickets and replaceable rules."""

from __future__ import annotations

import heapq
from abc import ABC, abstractmethod
from dataclasses import dataclass, replace
from enum import Enum, IntEnum
from typing import Iterable, Mapping, Optional, Sequence

MINUTES_PER_HOUR = 60
MINUTES_PER_DAY = 24 * MINUTES_PER_HOUR


class SpotTier(IntEnum):
    """Spot tiers. A larger value is a larger spot."""

    SMALL = 1
    MEDIUM = 2
    LARGE = 3


class VehicleType(Enum):
    """The three supported vehicle types."""

    MOTORCYCLE = "motorcycle"
    CAR = "car"
    TRUCK = "truck"


class TicketState(Enum):
    """The two states of an open ticket at a pay station."""

    UNPAID = "unpaid"
    PAID = "paid"


# The tier that each vehicle type is made for.
_OWN_TIER = {
    VehicleType.MOTORCYCLE: SpotTier.SMALL,
    VehicleType.CAR: SpotTier.MEDIUM,
    VehicleType.TRUCK: SpotTier.LARGE,
}


def _require_whole(value: object, name: str, minimum: int = 0) -> None:
    """Reject anything but an int of at least minimum. bool is a subclass of int."""
    if not isinstance(value, int) or isinstance(value, bool) or value < minimum:
        raise ValueError(f"{name} must be an integer of at least {minimum}")


# ---------------------------------------------------------------- data objects


@dataclass(frozen=True)
class Vehicle:
    """A vehicle. Raise ValueError for a blank plate or a wrong type."""

    plate: str
    vehicle_type: VehicleType

    def __post_init__(self) -> None:
        if not isinstance(self.plate, str) or not self.plate.strip():
            raise ValueError("plate must be a non-blank string")
        if not isinstance(self.vehicle_type, VehicleType):
            raise ValueError("vehicle_type must be a VehicleType")


@dataclass(frozen=True)
class Spot:
    """A spot. Raise ValueError for a non-positive id or a wrong tier."""

    spot_id: int
    tier: SpotTier

    def __post_init__(self) -> None:
        # bool is a subclass of int, so True would otherwise pass as id 1.
        if (
            not isinstance(self.spot_id, int)
            or isinstance(self.spot_id, bool)
            or self.spot_id <= 0
        ):
            raise ValueError("spot_id must be a positive integer")
        if not isinstance(self.tier, SpotTier):
            raise ValueError("tier must be a SpotTier")


@dataclass(frozen=True)
class Ticket:
    """The record of one stay: which vehicle holds which spot, and since when."""

    ticket_id: int
    vehicle: Vehicle
    spot: Spot
    entry_minute: int


@dataclass(frozen=True)
class Receipt:
    """The result of a finished stay."""

    ticket: Ticket
    exit_minute: int
    fee_cents: int


# ------------------------------------------------- rule 1: which tiers to offer


class SpotPolicy(ABC):
    """The interface for the rule that matches vehicles to tiers."""

    @abstractmethod
    def tiers_for(self, vehicle: Vehicle) -> Sequence[SpotTier]:
        """Return the tiers this vehicle may use, best one first."""


class SmallestFitPolicy(SpotPolicy):
    """A vehicle may use its own tier or any larger one, smallest first."""

    def tiers_for(self, vehicle: Vehicle) -> Sequence[SpotTier]:
        """Return the vehicle's own tier and then each larger tier."""
        own = _OWN_TIER[vehicle.vehicle_type]
        return [tier for tier in SpotTier if tier >= own]


class OwnTierPolicy(SpotPolicy):
    """Variant 1: a vehicle may use its own tier only."""

    def tiers_for(self, vehicle: Vehicle) -> Sequence[SpotTier]:
        """Return a list that holds only the vehicle's own tier."""
        return [_OWN_TIER[vehicle.vehicle_type]]


# --------------------------------------------------- rule 2: what a stay costs


class PricingPolicy(ABC):
    """The interface for the rule that prices a stay."""

    @abstractmethod
    def fee(self, ticket: Ticket, minutes: int) -> int:
        """Return the price in cents of a stay of this many minutes."""


def _checked_rates(rates: Mapping, keys: type[Enum]) -> dict:
    """Copy a rate table after checking that it has one valid rate for each key."""
    copy = dict(rates)
    if set(copy) != set(keys):
        raise ValueError(f"rates need exactly one entry for each {keys.__name__}")
    for key, rate in copy.items():
        _require_whole(rate, f"rate of {key.name}")
    return copy


def _started_hours(minutes: int) -> int:
    """Round up to whole hours, with a minimum of one hour."""
    _require_whole(minutes, "minutes")
    return max(1, -(-minutes // MINUTES_PER_HOUR))


class HourlyByTierPricing(PricingPolicy):
    """Every started hour costs the hourly rate of the spot's tier."""

    def __init__(self, cents_per_hour: Mapping[SpotTier, int]) -> None:
        self._rates = _checked_rates(cents_per_hour, SpotTier)

    def fee(self, ticket: Ticket, minutes: int) -> int:
        """Return the started hours times the rate of the spot that was used."""
        return _started_hours(minutes) * self._rates[ticket.spot.tier]


class HourlyByVehiclePricing(PricingPolicy):
    """Variant 2: every started hour costs the hourly rate of the vehicle type."""

    def __init__(self, cents_per_hour: Mapping[VehicleType, int]) -> None:
        self._rates = _checked_rates(cents_per_hour, VehicleType)

    def fee(self, ticket: Ticket, minutes: int) -> int:
        """Return the started hours times the rate of the vehicle type."""
        return _started_hours(minutes) * self._rates[ticket.vehicle.vehicle_type]


class DailyCapPricing(PricingPolicy):
    """Variant 3: another pricing rule with a maximum for each 24-hour block."""

    def __init__(self, base: PricingPolicy, cap_cents: int) -> None:
        if not isinstance(base, PricingPolicy):
            raise ValueError("base must be a PricingPolicy")
        _require_whole(cap_cents, "cap_cents")
        self._base = base
        self._cap = cap_cents

    def fee(self, ticket: Ticket, minutes: int) -> int:
        """Return the sum of the capped fees of the 24-hour blocks of the stay."""
        _require_whole(minutes, "minutes")
        days, rest = divmod(minutes, MINUTES_PER_DAY)
        total = 0
        if days:
            total += days * min(self._cap, self._base.fee(ticket, MINUTES_PER_DAY))
        # An empty last block is free, but a stay of zero minutes is still a stay.
        if rest or not days:
            total += min(self._cap, self._base.fee(ticket, rest))
        return total


# ------------------------------------------------------------------- the lot


class ParkingLot:
    """The only owner of the spots and the open tickets."""

    def __init__(
        self,
        spots: Iterable[Spot],
        pricing: PricingPolicy,
        spot_policy: Optional[SpotPolicy] = None,
    ) -> None:
        """Create an empty lot. Raise ValueError for a duplicate spot id."""
        if not isinstance(pricing, PricingPolicy):
            raise ValueError("pricing must be a PricingPolicy")
        if spot_policy is None:
            spot_policy = SmallestFitPolicy()
        if not isinstance(spot_policy, SpotPolicy):
            raise ValueError("spot_policy must be a SpotPolicy")
        self._pricing = pricing
        self._spot_policy = spot_policy
        # One min-heap of free spot ids for each tier.
        self._free: dict[SpotTier, list[int]] = {tier: [] for tier in SpotTier}
        seen: set[int] = set()
        for spot in spots:
            if not isinstance(spot, Spot):
                raise ValueError("spots must contain Spot objects")
            if spot.spot_id in seen:
                raise ValueError(f"duplicate spot id {spot.spot_id}")
            seen.add(spot.spot_id)
            self._free[spot.tier].append(spot.spot_id)
        for heap in self._free.values():
            heapq.heapify(heap)
        # Invariant: a spot is in one heap or on one open ticket, never both.
        self._open: dict[int, Ticket] = {}
        self._ticket_of_plate: dict[str, int] = {}
        self._next_ticket_id = 1

    def park(self, vehicle: Vehicle, now: int) -> Optional[Ticket]:
        """Return a ticket for the assigned spot, or None if no free spot fits.

        Raise ValueError for a bad argument or a vehicle that is already inside.
        """
        if not isinstance(vehicle, Vehicle):
            raise ValueError("vehicle must be a Vehicle")
        _require_whole(now, "now")
        if vehicle.plate in self._ticket_of_plate:
            raise ValueError(f"{vehicle.plate!r} is already parked")
        for tier in self._spot_policy.tiers_for(vehicle):
            if self._free[tier]:
                spot = Spot(heapq.heappop(self._free[tier]), tier)
                ticket = Ticket(self._next_ticket_id, vehicle, spot, now)
                self._next_ticket_id += 1
                self._open[ticket.ticket_id] = ticket
                self._ticket_of_plate[vehicle.plate] = ticket.ticket_id
                return ticket
        return None

    def fee_due(self, ticket_id: int, now: int) -> int:
        """Return the price in cents if this stay ended now. Nothing changes.

        Raise ValueError if the ticket is not open or now is before the entry.
        """
        ticket = self._open_ticket(ticket_id)
        _require_whole(now, "now")
        if now < ticket.entry_minute:
            raise ValueError("a stay cannot end before it starts")
        return self._pricing.fee(ticket, now - ticket.entry_minute)

    def leave(self, ticket_id: int, now: int) -> Receipt:
        """Return the receipt of this stay and make its spot free again.

        Raise ValueError if the ticket is not open or now is before the entry.
        """
        # Everything that can fail runs before the first change of state.
        fee = self.fee_due(ticket_id, now)
        ticket = self._open.pop(ticket_id)
        del self._ticket_of_plate[ticket.vehicle.plate]
        heapq.heappush(self._free[ticket.spot.tier], ticket.spot.spot_id)
        return Receipt(ticket, now, fee)

    def find_ticket(self, plate: str) -> Optional[Ticket]:
        """Return the open ticket of this plate, or None if it is not inside.

        Raise ValueError if the plate is not a string.
        """
        if not isinstance(plate, str):
            raise ValueError("plate must be a string")
        ticket_id = self._ticket_of_plate.get(plate)
        return None if ticket_id is None else self._open[ticket_id]

    def free_count(self, tier: SpotTier) -> int:
        """Return the number of free spots of this tier."""
        if not isinstance(tier, SpotTier):
            raise ValueError("tier must be a SpotTier")
        return len(self._free[tier])

    def _open_ticket(self, ticket_id: int) -> Ticket:
        # True == 1 in Python, so a bool would otherwise find ticket 1.
        _require_whole(ticket_id, "ticket_id", 1)
        if ticket_id not in self._open:
            raise ValueError(f"ticket {ticket_id} is not open")
        return self._open[ticket_id]


# ------------------------------------------------- variant 4: pay before exit


@dataclass(frozen=True)
class _Payment:
    total_cents: int
    minute: int


class PayStation:
    """Variant 4: drivers pay first, then have a few minutes to drive out."""

    def __init__(self, lot: ParkingLot, exit_minutes: int = 15) -> None:
        """Wrap a lot. From then on, vehicles leave only through this object."""
        if not isinstance(lot, ParkingLot):
            raise ValueError("lot must be a ParkingLot")
        _require_whole(exit_minutes, "exit_minutes")
        self._lot = lot
        self._exit_minutes = exit_minutes
        self._payments: dict[int, _Payment] = {}

    def state(self, ticket_id: int, now: int) -> TicketState:
        """Return the state of an open ticket at this minute."""
        self._lot.fee_due(ticket_id, now)  # rejects a closed ticket or a bad time
        payment = self._payments.get(ticket_id)
        if payment is None:
            return TicketState.UNPAID
        if now < payment.minute:
            raise ValueError("now is before the last payment")
        if now - payment.minute <= self._exit_minutes:
            return TicketState.PAID
        return TicketState.UNPAID  # the exit time ran out

    def amount_due(self, ticket_id: int, now: int) -> int:
        """Return the cents still owed at this minute, or 0 for a paid ticket."""
        if self.state(ticket_id, now) is TicketState.PAID:
            return 0
        payment = self._payments.get(ticket_id)
        already = payment.total_cents if payment else 0
        return max(0, self._lot.fee_due(ticket_id, now) - already)

    def pay(self, ticket_id: int, now: int) -> int:
        """Return the cents collected and mark the ticket as paid.

        Raise ValueError if the ticket is already paid at this minute.
        """
        if self.state(ticket_id, now) is TicketState.PAID:
            raise ValueError(f"ticket {ticket_id} is already paid")
        amount = self.amount_due(ticket_id, now)
        payment = self._payments.get(ticket_id)
        already = payment.total_cents if payment else 0
        self._payments[ticket_id] = _Payment(already + amount, now)
        return amount

    def leave(self, ticket_id: int, now: int) -> Receipt:
        """Return a receipt with the total that was paid, and free the spot.

        Raise ValueError if the ticket is unpaid at this minute.
        """
        if self.state(ticket_id, now) is not TicketState.PAID:
            raise ValueError(f"ticket {ticket_id} is not paid")
        receipt = self._lot.leave(ticket_id, now)
        return replace(receipt, fee_cents=self._payments.pop(ticket_id).total_cents)
