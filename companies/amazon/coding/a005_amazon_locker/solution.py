"""Package locker site: deposits, pickup codes, expiry, and the reported extensions.

All times are integer seconds that the caller passes in as `now`.
"""

from __future__ import annotations

import heapq
import secrets
import threading
from collections import OrderedDict, deque
from dataclasses import dataclass, replace
from enum import Enum, IntEnum
from typing import Callable, Deque, Dict, List, Mapping, Optional, Sequence, Set, Tuple, Union

CODE_LENGTH = 6
_ASCII_DIGITS = frozenset("0123456789")
_MAX_CODE_ATTEMPTS = 100


# ----------------------------------------------------------------------------
# Public values and errors
# ----------------------------------------------------------------------------


class Size(IntEnum):
    """Size of a package or a compartment. A package fits an equal or larger size."""

    SMALL = 1
    MEDIUM = 2
    LARGE = 3


class CompartmentState(Enum):
    """What a compartment is doing now. OVERDUE still means that a package is inside."""

    FREE = "FREE"
    RESERVED = "RESERVED"
    OCCUPIED = "OCCUPIED"
    OVERDUE = "OVERDUE"


class LockerError(Exception):
    """Base class for refusals that a caller is expected to handle."""


class NoCompartmentAvailable(LockerError):
    """No compartment that this package may use is free."""


class DuplicatePackage(LockerError):
    """The package id is already active at this site."""


class InvalidCode(LockerError):
    """The pickup code is malformed, unknown, or already used."""


class CodeExpired(LockerError):
    """The pickup code is real, but its pickup window is over."""


class NotOverdue(LockerError):
    """Staff tried to remove a package that is absent or not overdue."""


class ReservationExpired(LockerError):
    """The reservation ended before the deposit began."""


class OperationInProgress(LockerError):
    """Another door operation on the same item is not settled yet."""


class OperationNotActive(LockerError):
    """The door operation already ended in a way that conflicts with this call."""


class NotFound(LockerError):
    """The reservation, operation or notification id is unknown."""


@dataclass(frozen=True)
class Package:
    """A package. Raise ValueError for an empty id, an empty recipient or a bad size."""

    package_id: str
    size: Size
    recipient_id: str
    is_vip: bool = False

    def __post_init__(self) -> None:
        for name in ("package_id", "recipient_id"):
            value = getattr(self, name)
            if not isinstance(value, str) or not value:
                raise ValueError(f"{name} must be a non-empty string")
        if not isinstance(self.size, Size):
            raise ValueError("size must be a Size")


@dataclass(frozen=True)
class Ticket:
    """Result of a deposit. The code works while now < expires_at."""

    package_id: str
    compartment_id: str
    code: str
    expires_at: int


# ----------------------------------------------------------------------------
# Private helpers shared by both systems
# ----------------------------------------------------------------------------


def _require_id(value: object, name: str) -> None:
    if not isinstance(value, str) or not value:
        raise ValueError(f"{name} must be a non-empty string")


def _require_positive(value: object, name: str) -> None:
    # bool is a subclass of int, so it needs its own check.
    if isinstance(value, bool) or not isinstance(value, int) or value <= 0:
        raise ValueError(f"{name} must be a positive integer")


def _random_code() -> str:
    return f"{secrets.randbelow(10 ** CODE_LENGTH):0{CODE_LENGTH}d}"


class _FreePool:
    """Free compartments, grouped by size, earliest listed first."""

    def __init__(self, compartments: Sequence[Tuple[str, Size]]) -> None:
        self.size_of: Dict[str, Size] = {}
        self.rank: Dict[str, int] = {}
        self.heaps: Dict[Size, List[Tuple[int, str]]] = {size: [] for size in Size}
        for rank, (compartment_id, size) in enumerate(compartments):
            _require_id(compartment_id, "compartment id")
            if not isinstance(size, Size):
                raise ValueError("compartment size must be a Size")
            if compartment_id in self.size_of:
                raise ValueError(f"duplicate compartment id {compartment_id!r}")
            self.size_of[compartment_id] = size
            self.rank[compartment_id] = rank
            # Ranks only grow, so appending keeps each list a valid heap.
            self.heaps[size].append((rank, compartment_id))

    def claim(self, size: Size, keep_back: Mapping[Size, int]) -> Optional[str]:
        """Take a compartment from the smallest usable size, or return None."""
        for candidate in Size:
            if candidate < size:
                continue
            heap = self.heaps[candidate]
            if len(heap) > keep_back.get(candidate, 0):
                return heapq.heappop(heap)[1]
        return None

    def release(self, compartment_id: str) -> None:
        heap = self.heaps[self.size_of[compartment_id]]
        heapq.heappush(heap, (self.rank[compartment_id], compartment_id))

    def counts(self) -> Dict[Size, int]:
        return {size: len(heap) for size, heap in self.heaps.items()}


class _SiteCore:
    """Lock, free compartments, clock check and code creation. Each public system owns one."""

    def __init__(
        self,
        compartments: Sequence[Tuple[str, Size]],
        code_source: Optional[Callable[[], str]],
    ) -> None:
        self.lock = threading.RLock()
        self.pool = _FreePool(compartments)
        self._code_source = code_source or _random_code
        self.last_now = 0

    def advance(self, now: int) -> None:
        if isinstance(now, bool) or not isinstance(now, int) or now < 0:
            raise ValueError("now must be a non-negative integer")
        if now < self.last_now:
            raise ValueError("now must not go backwards")
        self.last_now = now

    def new_code(self, live: Mapping[str, object]) -> str:
        for _ in range(_MAX_CODE_ATTEMPTS):
            code = self._code_source()
            if (
                not isinstance(code, str)
                or len(code) != CODE_LENGTH
                or not set(code) <= _ASCII_DIGITS
            ):
                raise ValueError("code_source must return six ASCII digits")
            if code not in live:
                return code
        raise RuntimeError("could not find an unused pickup code")


# ----------------------------------------------------------------------------
# Base problem
# ----------------------------------------------------------------------------


@dataclass
class _Stored:
    package: Package
    compartment_id: str
    code: str
    expires_at: int


class LockerSystem:
    """One locker site where a deposit is a single step.

    `compartments` lists (compartment id, size) pairs. `pickup_window` is how many
    seconds a code stays valid. `code_source` returns a candidate six-digit code, and
    the default is random. Raise ValueError for duplicate or empty ids, bad sizes or a
    window that is not a positive integer.
    """

    def __init__(
        self,
        compartments: Sequence[Tuple[str, Size]],
        pickup_window: int,
        code_source: Optional[Callable[[], str]] = None,
    ) -> None:
        self._site = _SiteCore(compartments, code_source)
        _require_positive(pickup_window, "pickup_window")
        self._pickup_window = pickup_window
        self._by_code: Dict[str, _Stored] = {}
        self._code_of: Dict[str, str] = {}  # package id -> code
        # The window is constant and time never goes back, so insertion order is also
        # expiry order. OrderedDict gives O(1) removal from any position.
        self._unexpired: "OrderedDict[str, None]" = OrderedDict()
        self._inside: Dict[str, Set[str]] = {}  # compartment id -> codes inside
        self._overdue: Set[str] = set()  # codes that were reported as overdue

    # Public operations ------------------------------------------------------

    def deposit(self, package: Package, now: int) -> Ticket:
        """Store the package and return its ticket.

        Raise DuplicatePackage if the id is already active here, and
        NoCompartmentAvailable if the package cannot be placed.
        """
        with self._site.lock:
            self._site.advance(now)
            self._check_new(package)
            ticket = self._try_store(package, now)
            if ticket is None:
                raise NoCompartmentAvailable(package.package_id)
            return ticket

    def pick_up(self, code: str, now: int) -> str:
        """Hand over the package for this code and return the package id.

        Raise InvalidCode for a malformed, unknown or used code. Raise CodeExpired once
        now >= expires_at, and leave the package in its compartment.
        """
        with self._site.lock:
            self._site.advance(now)
            stored = self._by_code.get(code) if isinstance(code, str) else None
            if stored is None:
                raise InvalidCode("unknown pickup code")
            if now >= stored.expires_at:
                raise CodeExpired(stored.package.package_id)
            self._remove(stored, now)
            return stored.package.package_id

    def mark_overdue(self, now: int) -> List[str]:
        """Return ids of packages that became overdue and were not reported before.

        The order is the deposit order. The compartments stay unavailable.
        """
        with self._site.lock:
            self._site.advance(now)
            newly_overdue: List[str] = []
            while self._unexpired:
                code = next(iter(self._unexpired))
                stored = self._by_code[code]
                if now < stored.expires_at:
                    break
                del self._unexpired[code]
                self._overdue.add(code)
                newly_overdue.append(stored.package.package_id)
            return newly_overdue

    def remove_overdue(self, package_id: str, now: int) -> str:
        """Record that staff removed an overdue package. Return its compartment id.

        A package counts as overdue once now >= expires_at, whether or not it was
        reported. Raise NotOverdue in every other case.
        """
        with self._site.lock:
            self._site.advance(now)
            code = self._code_of.get(package_id)
            if code is None or now < self._by_code[code].expires_at:
                raise NotOverdue(package_id)
            stored = self._by_code[code]
            self._remove(stored, now)
            return stored.compartment_id

    def state_of(self, compartment_id: str) -> CompartmentState:
        """Return the state of a compartment. Raise ValueError for an unknown id.

        The state is OVERDUE when mark_overdue has reported a package that is inside.
        """
        with self._site.lock:
            if compartment_id not in self._site.pool.size_of:
                raise ValueError(f"unknown compartment {compartment_id!r}")
            codes = self._inside.get(compartment_id)
            if not codes:
                return CompartmentState.FREE
            if codes & self._overdue:
                return CompartmentState.OVERDUE
            return CompartmentState.OCCUPIED

    def free_counts(self) -> Dict[Size, int]:
        """Return the number of free compartments of each size."""
        with self._site.lock:
            return self._site.pool.counts()

    # Hooks that the variants override ---------------------------------------

    def _choose(self, package: Package) -> Optional[str]:
        return self._site.pool.claim(package.size, {})

    def _on_removed(self, stored: _Stored, emptied: bool, now: int) -> None:
        """Called after a package left. `emptied` tells if the compartment is free."""

    # Shared private steps ---------------------------------------------------

    def _check_new(self, package: Package) -> None:
        if not isinstance(package, Package):
            raise ValueError("package must be a Package")
        if package.package_id in self._code_of:
            raise DuplicatePackage(package.package_id)

    def _try_store(self, package: Package, now: int) -> Optional[Ticket]:
        # Create the code first. If that fails, no compartment has been claimed.
        code = self._site.new_code(self._by_code)
        compartment_id = self._choose(package)
        if compartment_id is None:
            return None
        stored = _Stored(package, compartment_id, code, now + self._pickup_window)
        self._by_code[code] = stored
        self._code_of[package.package_id] = code
        self._unexpired[code] = None
        self._inside.setdefault(compartment_id, set()).add(code)
        return Ticket(package.package_id, compartment_id, code, stored.expires_at)

    def _remove(self, stored: _Stored, now: int) -> None:
        del self._by_code[stored.code]
        del self._code_of[stored.package.package_id]
        self._unexpired.pop(stored.code, None)
        self._overdue.discard(stored.code)
        codes = self._inside[stored.compartment_id]
        codes.remove(stored.code)
        emptied = not codes
        if emptied:
            del self._inside[stored.compartment_id]
            self._site.pool.release(stored.compartment_id)
        self._on_removed(stored, emptied, now)


# ----------------------------------------------------------------------------
# Follow-up: several small packages in one large compartment
# ----------------------------------------------------------------------------


class SharedLockerSystem(LockerSystem):
    """A site where one LARGE compartment may hold several SMALL packages.

    Up to `small_per_large` SMALL packages of the same recipient may share a LARGE
    compartment. A SMALL package first joins such a compartment if one has room, and the
    earliest listed one wins. Nothing joins a compartment that holds an expired package.
    Otherwise the base rule applies. Each package has its own code, and the compartment is
    free again when the last package leaves.
    """

    def __init__(
        self,
        compartments: Sequence[Tuple[str, Size]],
        pickup_window: int,
        small_per_large: int,
        code_source: Optional[Callable[[], str]] = None,
    ) -> None:
        super().__init__(compartments, pickup_window, code_source)
        _require_positive(small_per_large, "small_per_large")
        self._limit = small_per_large
        # recipient id -> LARGE compartments that hold only their SMALL packages
        self._shared: Dict[str, Set[str]] = {}

    def _choose(self, package: Package) -> Optional[str]:
        if package.size is not Size.SMALL:
            return super()._choose(package)
        with_room = [
            compartment_id
            for compartment_id in self._shared.get(package.recipient_id, ())
            if self._can_join(compartment_id)
        ]
        if with_room:
            return min(with_room, key=self._site.pool.rank.__getitem__)
        chosen = super()._choose(package)
        if chosen is not None and self._site.pool.size_of[chosen] is Size.LARGE:
            self._shared.setdefault(package.recipient_id, set()).add(chosen)
        return chosen

    def _can_join(self, compartment_id: str) -> bool:
        codes = self._inside[compartment_id]
        # An expired package waits for staff, so its door must not get a new valid code.
        return len(codes) < self._limit and all(
            self._site.last_now < self._by_code[code].expires_at for code in codes
        )

    def _on_removed(self, stored: _Stored, emptied: bool, now: int) -> None:
        recipient = stored.package.recipient_id
        if emptied and recipient in self._shared:
            self._shared[recipient].discard(stored.compartment_id)
            if not self._shared[recipient]:
                del self._shared[recipient]


# ----------------------------------------------------------------------------
# Follow-up: VIP reservations
# ----------------------------------------------------------------------------


class VipLockerSystem(LockerSystem):
    """A site that holds some free compartments back for VIP packages.

    `vip_holdback` maps a size to a count. A regular package may take a compartment of a
    size only if more than that many of the size are free. A VIP package may take any
    free compartment that fits. Raise ValueError for a bad size or a negative count.
    """

    def __init__(
        self,
        compartments: Sequence[Tuple[str, Size]],
        pickup_window: int,
        vip_holdback: Mapping[Size, int],
        code_source: Optional[Callable[[], str]] = None,
    ) -> None:
        super().__init__(compartments, pickup_window, code_source)
        for size, count in vip_holdback.items():
            if not isinstance(size, Size):
                raise ValueError("vip_holdback keys must be Size values")
            if isinstance(count, bool) or not isinstance(count, int) or count < 0:
                raise ValueError("vip_holdback counts must be non-negative integers")
        self._holdback = dict(vip_holdback)

    def _choose(self, package: Package) -> Optional[str]:
        return self._site.pool.claim(package.size, {} if package.is_vip else self._holdback)


# ----------------------------------------------------------------------------
# Variant: re-queuing packages that do not fit yet
# ----------------------------------------------------------------------------


class WaitlistLockerSystem(LockerSystem):
    """A site where a package that cannot be placed waits for a compartment.

    When a compartment becomes free, it goes at once to the longest-waiting package that
    fits it. The pickup window of that package starts at that moment.
    """

    def __init__(
        self,
        compartments: Sequence[Tuple[str, Size]],
        pickup_window: int,
        code_source: Optional[Callable[[], str]] = None,
    ) -> None:
        super().__init__(compartments, pickup_window, code_source)
        self._queues: Dict[Size, Deque[Tuple[int, Package]]] = {s: deque() for s in Size}
        self._waiting_ids: Set[str] = set()
        self._arrivals = 0
        self._assigned: List[Ticket] = []

    def deposit_or_wait(self, package: Package, now: int) -> Optional[Ticket]:
        """Store the package and return its ticket, or queue it and return None.

        Raise DuplicatePackage if the id is already stored or already waiting.
        """
        with self._site.lock:
            self._site.advance(now)
            self._check_new(package)
            ticket = self._try_store(package, now)
            if ticket is None:
                self._queues[package.size].append((self._arrivals, package))
                self._arrivals += 1
                self._waiting_ids.add(package.package_id)
            return ticket

    def take_assignments(self) -> List[Ticket]:
        """Return tickets given to waiting packages since the last call, oldest first."""
        with self._site.lock:
            assigned, self._assigned = self._assigned, []
            return assigned

    def waiting(self) -> List[str]:
        """Return the ids of the waiting packages, longest-waiting first."""
        with self._site.lock:
            entries = [entry for queue in self._queues.values() for entry in queue]
            return [pkg.package_id for _, pkg in sorted(entries, key=lambda e: e[0])]

    def _check_new(self, package: Package) -> None:
        super()._check_new(package)
        if package.package_id in self._waiting_ids:
            raise DuplicatePackage(package.package_id)

    def _on_removed(self, stored: _Stored, emptied: bool, now: int) -> None:
        # Before this removal, no waiting package fitted any free compartment. So only
        # the compartment that was just freed can serve the queue, and only once.
        freed_size = self._site.pool.size_of[stored.compartment_id]
        fitting = [q for size, q in self._queues.items() if size <= freed_size and q]
        if not fitting:
            return
        queue = min(fitting, key=lambda q: q[0][0])
        ticket = self._try_store(queue[0][1], now)
        assert ticket is not None
        queue.popleft()
        self._waiting_ids.remove(ticket.package_id)
        self._assigned.append(ticket)


# ----------------------------------------------------------------------------
# Detailed scope: reservations, doors that can fail, and safe retries
# ----------------------------------------------------------------------------


class DoorResult(Enum):
    """What the hardware reported after an open command."""

    OPENED = "OPENED"
    FAILED = "FAILED"  # The door certainly stayed closed.
    UNKNOWN = "UNKNOWN"  # A timeout or lost reply. The door may have opened.


class OperationStatus(Enum):
    """Life cycle of one door operation."""

    PENDING = "PENDING"  # The command was recorded and no result is known yet.
    OPEN = "OPEN"
    UNKNOWN = "UNKNOWN"
    FAILED = "FAILED"
    ABORTED = "ABORTED"
    COMPLETED = "COMPLETED"


@dataclass(frozen=True)
class Reservation:
    """A compartment held for one package. A deposit may begin while now < expires_at."""

    reservation_id: str
    package_id: str
    compartment_id: str
    expires_at: int


@dataclass(frozen=True)
class Operation:
    """A snapshot of one deposit or pickup at the door."""

    operation_id: str
    compartment_id: str
    status: OperationStatus


@dataclass(frozen=True)
class Receipt:
    """Proof that a package was collected."""

    package_id: str
    compartment_id: str
    picked_up_at: int


@dataclass(frozen=True)
class Notification:
    """A message that still has to reach the recipient."""

    notification_id: str
    recipient_id: str
    package_id: str
    code: str


@dataclass
class _Held:
    """One package's hold on a compartment, first as a reservation, then as a delivery."""

    package: Package
    compartment_id: str
    expires_at: int
    reservation: Reservation
    state: CompartmentState = CompartmentState.RESERVED
    code: str = ""
    active_operation: Optional[str] = None


@dataclass
class _OperationRecord:
    view: Operation
    is_deposit: bool
    held: _Held
    outcome: Union[Ticket, Receipt, None] = None


_UNSETTLED = frozenset(
    {OperationStatus.PENDING, OperationStatus.OPEN, OperationStatus.UNKNOWN}
)
_STATUS_AFTER_DOOR = {
    DoorResult.OPENED: OperationStatus.OPEN,
    DoorResult.FAILED: OperationStatus.FAILED,
    DoorResult.UNKNOWN: OperationStatus.UNKNOWN,
}


class LockerWorkflow:
    """One locker site with reservations, door operations and safe retries.

    `open_door(compartment_id, operation_id)` asks the hardware to open a door and
    returns a DoorResult. An exception or any other value counts as UNKNOWN. A repeated call with
    the same request id returns the first outcome and never opens a door again. The same
    request id with different arguments raises ValueError.
    """

    def __init__(
        self,
        compartments: Sequence[Tuple[str, Size]],
        reservation_window: int,
        pickup_window: int,
        open_door: Callable[[str, str], DoorResult],
        code_source: Optional[Callable[[], str]] = None,
    ) -> None:
        self._site = _SiteCore(compartments, code_source)
        _require_positive(reservation_window, "reservation_window")
        _require_positive(pickup_window, "pickup_window")
        self._reservation_window = reservation_window
        self._pickup_window = pickup_window
        self._open_door = open_door
        self._by_compartment: Dict[str, _Held] = {}
        self._by_package: Dict[str, _Held] = {}
        self._by_code: Dict[str, _Held] = {}
        self._reservations: Dict[str, _Held] = {}
        self._operations: Dict[str, _OperationRecord] = {}
        # (method, request id) -> (arguments, id of the reservation or operation)
        self._requests: Dict[Tuple[str, str], Tuple[object, str]] = {}
        self._outbox: "OrderedDict[str, Notification]" = OrderedDict()
        self._next_id = 0

    # Delivery ---------------------------------------------------------------

    def reserve(self, package: Package, request_id: str, now: int) -> Reservation:
        """Hold a fitting compartment for the package and return the reservation.

        Reservations that have run out are released first. Raise DuplicatePackage or
        NoCompartmentAvailable. A refused request is not remembered, so the same request
        id may be tried again later.
        """
        with self._site.lock:
            self._site.advance(now)
            if not isinstance(package, Package):
                raise ValueError("package must be a Package")
            known = self._replay("reserve", request_id, package)
            if known is not None:
                return self._reservations[known].reservation
            self._release_stale(now)
            if package.package_id in self._by_package:
                raise DuplicatePackage(package.package_id)
            compartment_id = self._site.pool.claim(package.size, {})
            if compartment_id is None:
                raise NoCompartmentAvailable(package.package_id)
            reservation = Reservation(
                self._make_id("R"),
                package.package_id,
                compartment_id,
                now + self._reservation_window,
            )
            held = _Held(package, compartment_id, reservation.expires_at, reservation)
            self._reservations[reservation.reservation_id] = held
            self._by_compartment[compartment_id] = held
            self._by_package[package.package_id] = held
            self._requests[("reserve", request_id)] = (package, reservation.reservation_id)
            return reservation

    def begin_deposit(self, reservation_id: str, request_id: str, now: int) -> Operation:
        """Open the door for the courier and return the operation.

        Raise NotFound for an unknown reservation, ReservationExpired if it ran out,
        OperationNotActive if the deposit is already complete, and OperationInProgress
        if another attempt is unsettled. After FAILED, a new request id may try again.
        """
        with self._site.lock:
            self._site.advance(now)
            known = self._replay("begin_deposit", request_id, reservation_id)
            if known is not None:
                return self._operations[known].view
            held = self._reservations.get(reservation_id)
            if held is None:
                raise NotFound(reservation_id)
            if held.code:
                raise OperationNotActive("the deposit is already complete")
            if held.active_operation is not None:
                raise OperationInProgress(held.active_operation)
            if now >= held.expires_at:
                raise ReservationExpired(reservation_id)
            record = self._start(held, True, "begin_deposit", request_id, reservation_id)
        return self._drive_door(record)

    def confirm_deposit(self, operation_id: str, now: int) -> Ticket:
        """Record that the package is inside and the door is closed. Return the ticket.

        This creates the pickup code and one notification. A repeated call returns the
        same ticket. Raise NotFound, or OperationNotActive if it failed or was aborted.
        """
        with self._site.lock:
            self._site.advance(now)
            record = self._operation(operation_id, is_deposit=True)
            if isinstance(record.outcome, Ticket):
                return record.outcome
            self._require_unsettled(record)
            held = record.held
            held.code = self._site.new_code(self._by_code)
            held.state = CompartmentState.OCCUPIED
            held.expires_at = now + self._pickup_window
            self._by_code[held.code] = held
            ticket = Ticket(
                held.package.package_id, held.compartment_id, held.code, held.expires_at
            )
            self._settle(record, OperationStatus.COMPLETED)
            record.outcome = ticket
            notification = Notification(
                self._make_id("N"),
                held.package.recipient_id,
                held.package.package_id,
                held.code,
            )
            self._outbox[notification.notification_id] = notification
            return ticket

    # Pickup -----------------------------------------------------------------

    def begin_pickup(self, code: str, request_id: str, now: int) -> Operation:
        """Open the door for the recipient and return the operation.

        Raise InvalidCode for an unknown or used code, OperationInProgress if another
        pickup with this code is unsettled, and CodeExpired once now >= expires_at.
        """
        with self._site.lock:
            self._site.advance(now)
            known = self._replay("begin_pickup", request_id, code)
            if known is not None:
                return self._operations[known].view
            held = self._by_code.get(code) if isinstance(code, str) else None
            if held is None:
                raise InvalidCode("unknown pickup code")
            if held.active_operation is not None:
                raise OperationInProgress(held.active_operation)
            if now >= held.expires_at:
                raise CodeExpired(held.package.package_id)
            record = self._start(held, False, "begin_pickup", request_id, code)
        return self._drive_door(record)

    def confirm_pickup(self, operation_id: str, now: int) -> Receipt:
        """Record that the package is out and the door is closed. Return the receipt.

        This uses up the code and frees the compartment. A repeated call returns the same
        receipt. Raise NotFound, or OperationNotActive if it failed or was aborted.
        """
        with self._site.lock:
            self._site.advance(now)
            record = self._operation(operation_id, is_deposit=False)
            if isinstance(record.outcome, Receipt):
                return record.outcome
            self._require_unsettled(record)
            held = record.held
            receipt = Receipt(held.package.package_id, held.compartment_id, now)
            self._settle(record, OperationStatus.COMPLETED)
            record.outcome = receipt
            self._free(held)
            return receipt

    # Repair, expiry and staff work --------------------------------------------

    def abort_operation(self, operation_id: str, now: int) -> Operation:
        """Record a check that the package did not move and the door is closed.

        The reservation or code is usable again if it has not run out. A repeated call
        returns the same operation. Raise NotFound for an unknown id, OperationInProgress
        while the door command has no result, and OperationNotActive after COMPLETED or
        FAILED.
        """
        with self._site.lock:
            self._site.advance(now)
            record = self._operations.get(operation_id)
            if record is None:
                raise NotFound(operation_id)
            if record.view.status is OperationStatus.PENDING:
                raise OperationInProgress(operation_id)
            if record.view.status is not OperationStatus.ABORTED:
                self._require_unsettled(record)
                self._settle(record, OperationStatus.ABORTED)
            return record.view

    def expire_reservations(self, now: int) -> List[str]:
        """Free compartments whose reservation ran out. Return those reservation ids.

        A reservation with an unsettled deposit is kept. The order is reservation order.
        """
        with self._site.lock:
            self._site.advance(now)
            return self._release_stale(now)

    def mark_overdue(self, now: int) -> List[str]:
        """Move packages past their window to OVERDUE. Return the newly moved ids.

        A package with an unsettled pickup is skipped. The order is by expiry time, then
        by package id.
        """
        with self._site.lock:
            self._site.advance(now)
            late = [
                held
                for held in self._by_code.values()
                if held.state is CompartmentState.OCCUPIED
                and held.active_operation is None
                and now >= held.expires_at
            ]
            late.sort(key=lambda held: (held.expires_at, held.package.package_id))
            for held in late:
                held.state = CompartmentState.OVERDUE
            return [held.package.package_id for held in late]

    def confirm_overdue_removal(self, package_id: str, now: int) -> str:
        """Record that staff removed a package marked OVERDUE. Return its compartment id.

        Raise NotOverdue if the package is absent or was not marked.
        """
        with self._site.lock:
            self._site.advance(now)
            held = self._by_package.get(package_id)
            if held is None or held.state is not CompartmentState.OVERDUE:
                raise NotOverdue(package_id)
            self._free(held)
            return held.compartment_id

    # Queries and notifications ----------------------------------------------

    def pending_notifications(self) -> List[Notification]:
        """Return the messages that were not acknowledged yet, oldest first."""
        with self._site.lock:
            return list(self._outbox.values())

    def acknowledge_notification(self, notification_id: str) -> None:
        """Drop a message after it was sent. Raise NotFound if it is not pending."""
        with self._site.lock:
            if self._outbox.pop(notification_id, None) is None:
                raise NotFound(notification_id)

    def state_of(self, compartment_id: str) -> CompartmentState:
        """Return the state of a compartment. Raise ValueError for an unknown id."""
        with self._site.lock:
            if compartment_id not in self._site.pool.size_of:
                raise ValueError(f"unknown compartment {compartment_id!r}")
            held = self._by_compartment.get(compartment_id)
            return CompartmentState.FREE if held is None else held.state

    # Private steps ----------------------------------------------------------

    def _make_id(self, prefix: str) -> str:
        self._next_id += 1
        return f"{prefix}{self._next_id}"

    def _replay(self, method: str, request_id: str, arguments: object) -> Optional[str]:
        _require_id(request_id, "request_id")
        seen = self._requests.get((method, request_id))
        if seen is None:
            return None
        if seen[0] != arguments:
            raise ValueError("request id was already used with different arguments")
        return seen[1]

    def _start(
        self, held: _Held, is_deposit: bool, method: str, request_id: str, arguments: object
    ) -> _OperationRecord:
        """Record the operation before any hardware is touched."""
        view = Operation(self._make_id("O"), held.compartment_id, OperationStatus.PENDING)
        record = _OperationRecord(view, is_deposit, held)
        self._operations[view.operation_id] = record
        self._requests[(method, request_id)] = (arguments, view.operation_id)
        held.active_operation = view.operation_id
        return record

    def _drive_door(self, record: _OperationRecord) -> Operation:
        # The slow hardware call runs without the lock. The PENDING record already
        # stops every other request from using this compartment.
        try:
            result = self._open_door(record.view.compartment_id, record.view.operation_id)
        except Exception:
            result = DoorResult.UNKNOWN
        if not isinstance(result, DoorResult):
            result = DoorResult.UNKNOWN  # An unreadable reply proves nothing.
        with self._site.lock:
            # A sensor may have confirmed the operation before the reply arrived.
            if record.view.status is OperationStatus.PENDING:
                status = _STATUS_AFTER_DOOR[result]
                if status is OperationStatus.FAILED:
                    self._settle(record, status)
                else:
                    record.view = replace(record.view, status=status)
            return record.view

    def _operation(self, operation_id: str, is_deposit: bool) -> _OperationRecord:
        record = self._operations.get(operation_id)
        if record is None or record.is_deposit is not is_deposit:
            raise NotFound(operation_id)
        return record

    @staticmethod
    def _require_unsettled(record: _OperationRecord) -> None:
        if record.view.status not in _UNSETTLED:
            raise OperationNotActive(record.view.operation_id)

    @staticmethod
    def _settle(record: _OperationRecord, status: OperationStatus) -> None:
        record.view = replace(record.view, status=status)
        record.held.active_operation = None

    def _release_stale(self, now: int) -> List[str]:
        # Dict order is reservation order. Each compartment has at most one entry, so this
        # scan costs at most one step per compartment.
        stale = [
            held
            for held in self._by_compartment.values()
            if held.state is CompartmentState.RESERVED
            and held.active_operation is None
            and now >= held.expires_at
        ]
        for held in stale:
            self._free(held)
        return [held.reservation.reservation_id for held in stale]

    def _free(self, held: _Held) -> None:
        del self._by_compartment[held.compartment_id]
        del self._by_package[held.package.package_id]
        if held.code:
            del self._by_code[held.code]
        self._site.pool.release(held.compartment_id)
