"""Library catalog with checkouts, holds and overdue fines.

Days are plain non-negative integers and money is integer cents. The caller
passes the current day to every operation that depends on time, so the whole
catalog is deterministic and easy to test.
"""

from __future__ import annotations

import heapq
from abc import ABC, abstractmethod
from collections import OrderedDict
from dataclasses import dataclass, replace
from enum import Enum
from typing import Mapping, Optional


class RuleViolation(Exception):
    """The request is well formed, but a library rule refuses it."""


class CopyState(Enum):
    """The place of one physical copy in the lending process."""

    AVAILABLE = "available"
    ON_LOAN = "on loan"
    RESERVED = "reserved"


# ---------------------------------------------------------------- policies


class LoanPolicy(ABC):
    """Lending rules for one kind of item."""

    @abstractmethod
    def due_day(self, start_day: int) -> Optional[int]:
        """Return the last day of a loan that starts on start_day.

        Return None when this kind of item never leaves the library.
        """

    @abstractmethod
    def fine_cents(self, days_late: int) -> int:
        """Return the fine for a return that is days_late days late (>= 0)."""

    @abstractmethod
    def max_renewals(self) -> int:
        """Return how many times one loan may be renewed."""


@dataclass(frozen=True)
class StandardPolicy(LoanPolicy):
    """A fixed loan length, a daily fine with a cap, and a renewal limit."""

    loan_days: int = 14
    cents_per_day: int = 25
    max_fine_cents: int = 1000
    renewals: int = 2

    def __post_init__(self) -> None:
        _check_int("loan_days", self.loan_days, 1)
        _check_int("cents_per_day", self.cents_per_day, 0)
        _check_int("max_fine_cents", self.max_fine_cents, 0)
        _check_int("renewals", self.renewals, 0)

    def due_day(self, start_day: int) -> Optional[int]:
        """Return start_day plus the loan length."""
        return start_day + self.loan_days

    def fine_cents(self, days_late: int) -> int:
        """Return the daily fine times days_late, limited by the cap."""
        return min(self.max_fine_cents, self.cents_per_day * days_late)

    def max_renewals(self) -> int:
        """Return the renewal limit."""
        return self.renewals


class ReferencePolicy(LoanPolicy):
    """Items that members may read only inside the library."""

    def due_day(self, start_day: int) -> Optional[int]:
        """Return None, because these items are never lent."""
        return None

    def fine_cents(self, days_late: int) -> int:
        """Return 0."""
        return 0

    def max_renewals(self) -> int:
        """Return 0."""
        return 0


# ------------------------------------------------------------ value objects


@dataclass(frozen=True)
class Title:
    """A work in the catalog. The library may own many copies of it."""

    title_id: str
    name: str
    author: str
    kind: str = "book"


@dataclass(frozen=True)
class Loan:
    """One member borrowing one copy."""

    copy_id: int
    title_id: str
    member_id: str
    start_day: int
    due_day: int
    renewals: int = 0


@dataclass(frozen=True)
class ReturnReceipt:
    """The result of a return: the fine, and who the copy now waits for."""

    fine_cents: int
    held_for: Optional[str]


@dataclass(frozen=True)
class ReadyNotice:
    """Tells a member that a copy waits for them through last_pickup_day."""

    member_id: str
    title_id: str
    copy_id: int
    last_pickup_day: int


class Copy:
    """One physical copy. It guards the legal order of its own states."""

    _ALLOWED = {
        CopyState.AVAILABLE: {CopyState.ON_LOAN, CopyState.RESERVED},
        CopyState.ON_LOAN: {CopyState.AVAILABLE, CopyState.RESERVED},
        # A reserved copy may pass straight to the next waiting member.
        CopyState.RESERVED: {
            CopyState.ON_LOAN,
            CopyState.AVAILABLE,
            CopyState.RESERVED,
        },
    }

    def __init__(self, copy_id: int, title_id: str) -> None:
        self.copy_id = copy_id
        self.title_id = title_id
        self.state = CopyState.AVAILABLE

    def transition(self, new_state: CopyState) -> None:
        """Move to new_state, or raise RuleViolation if the move is illegal."""
        if new_state not in self._ALLOWED[self.state]:
            raise RuleViolation(
                f"copy {self.copy_id} cannot go from "
                f"{self.state.value} to {new_state.value}"
            )
        self.state = new_state


# ------------------------------------------------------------------ helpers


def _check_int(label: str, value: int, minimum: int) -> None:
    # bool is a subclass of int, so it is rejected by name.
    if isinstance(value, bool) or not isinstance(value, int) or value < minimum:
        raise ValueError(f"{label} must be an integer >= {minimum}")


def _check_text(label: str, value: str) -> None:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{label} must be a non-empty string")


class _Shelf:
    """Everything that belongs to one title: free copies and waiting members.

    Invariant: free and waiting are never both non-empty.
    """

    def __init__(self, title: Title, policy: LoanPolicy) -> None:
        self.title = title
        self.policy = policy
        self.free: list[int] = []  # min-heap of available copy ids
        self.waiting: OrderedDict[str, None] = OrderedDict()  # arrival order
        self.ready: dict[str, ReadyNotice] = {}  # member -> reserved copy


# ------------------------------------------------------------------ catalog


class LibraryCatalog:
    """Owns all titles, copies, members, loans and holds of one library.

    Bad input (a malformed value, an unknown id or a day that goes backwards)
    raises ValueError and changes nothing. A refused request raises
    RuleViolation. It still moves the current day forward and applies the
    deadlines that passed, and it changes nothing else.
    """

    def __init__(
        self,
        policies: Optional[Mapping[str, LoanPolicy]] = None,
        pickup_days: int = 3,
        max_loans: int = 5,
    ) -> None:
        """Create an empty library. policies maps an item kind to its rules."""
        _check_int("pickup_days", pickup_days, 0)
        _check_int("max_loans", max_loans, 1)
        self._policies = (
            {"book": StandardPolicy()} if policies is None else dict(policies)
        )
        for kind, policy in self._policies.items():
            _check_text("kind", kind)
            if not isinstance(policy, LoanPolicy):
                raise ValueError(f"the rules of {kind!r} must be a LoanPolicy")
        self._pickup_days = pickup_days
        self._max_loans = max_loans
        self._today = 0
        self._shelves: dict[str, _Shelf] = {}
        self._copies: dict[int, Copy] = {}
        self._loans: dict[int, Loan] = {}  # copy id -> active loan
        self._member_loans: dict[str, set[int]] = {}
        self._balances: dict[str, int] = {}
        # Both heaps may hold stale entries. They are checked when popped.
        self._pickup_heap: list[tuple[int, int, str]] = []
        self._due_heap: list[tuple[int, int]] = []
        self._overdue: set[int] = set()  # copy ids of overdue loans
        self._notices: list[ReadyNotice] = []

    # ---- set-up

    def add_title(self, title: Title) -> None:
        """Register a title. Its kind must have a policy."""
        if not isinstance(title, Title):
            raise ValueError("title must be a Title")
        _check_text("title_id", title.title_id)
        _check_text("name", title.name)
        _check_text("author", title.author)
        _check_text("kind", title.kind)
        if title.title_id in self._shelves:
            raise ValueError(f"duplicate title {title.title_id!r}")
        if title.kind not in self._policies:
            raise ValueError(f"no policy for kind {title.kind!r}")
        self._shelves[title.title_id] = _Shelf(title, self._policies[title.kind])

    def add_member(self, member_id: str) -> None:
        """Register a member with no loans and no fines."""
        _check_text("member_id", member_id)
        if member_id in self._balances:
            raise ValueError(f"duplicate member {member_id!r}")
        self._balances[member_id] = 0
        self._member_loans[member_id] = set()

    def add_copy(self, copy_id: int, title_id: str, today: int) -> None:
        """Add a new copy. It serves the first waiting member, if any."""
        _check_int("copy_id", copy_id, 1)
        if copy_id in self._copies:
            raise ValueError(f"duplicate copy {copy_id}")
        shelf = self._shelf(title_id)
        self._advance(today)
        copy = Copy(copy_id, title_id)
        self._copies[copy_id] = copy
        if shelf.waiting:
            self._reserve_for_next(shelf, copy, today)
        else:
            heapq.heappush(shelf.free, copy_id)

    # ---- lending

    def checkout(self, member_id: str, title_id: str, today: int) -> Loan:
        """Lend the member a copy of the title and return the new loan.

        A copy reserved for this member is used first. Otherwise the available
        copy with the lowest id is used.
        """
        self._check_member(member_id)
        shelf = self._shelf(title_id)
        self._advance(today)
        due_day = shelf.policy.due_day(today)
        if due_day is None:
            raise RuleViolation("this item is never lent")
        loans = [self._loans[c] for c in self._member_loans[member_id]]
        if any(loan.title_id == title_id for loan in loans):
            raise RuleViolation("the member already has this title")
        if any(loan.due_day < today for loan in loans):
            raise RuleViolation("the member has an overdue loan")
        if len(loans) >= self._max_loans:
            raise RuleViolation("the member is at the loan limit")

        notice = shelf.ready.pop(member_id, None)
        if notice is not None:
            copy_id = notice.copy_id
        elif shelf.free:
            copy_id = heapq.heappop(shelf.free)
        else:
            raise RuleViolation("no copy is available for this member")

        self._copies[copy_id].transition(CopyState.ON_LOAN)
        loan = Loan(copy_id, title_id, member_id, today, due_day)
        self._loans[copy_id] = loan
        self._member_loans[member_id].add(copy_id)
        heapq.heappush(self._due_heap, (due_day, copy_id))
        return loan

    def return_copy(self, copy_id: int, today: int) -> ReturnReceipt:
        """End the loan, charge any fine and pass the copy on."""
        copy = self._copy(copy_id)
        self._advance(today)
        loan = self._active_loan(copy_id)
        shelf = self._shelves[loan.title_id]
        days_late = max(0, today - loan.due_day)
        fine = shelf.policy.fine_cents(days_late) if days_late else 0

        del self._loans[copy_id]
        self._member_loans[loan.member_id].remove(copy_id)
        self._overdue.discard(copy_id)
        self._balances[loan.member_id] += fine
        return ReturnReceipt(fine, self._release(shelf, copy, today))

    def renew(self, copy_id: int, today: int) -> Loan:
        """Restart the loan period from today and return the updated loan."""
        self._copy(copy_id)
        self._advance(today)
        loan = self._active_loan(copy_id)
        shelf = self._shelves[loan.title_id]
        if loan.due_day < today:
            raise RuleViolation("an overdue loan cannot be renewed")
        if shelf.waiting:
            raise RuleViolation("another member is waiting for this title")
        if loan.renewals >= shelf.policy.max_renewals():
            raise RuleViolation("the renewal limit is reached")
        due_day = shelf.policy.due_day(today)
        if due_day is None:
            raise RuleViolation("this item is no longer lent")
        renewed = replace(loan, due_day=due_day, renewals=loan.renewals + 1)
        self._loans[copy_id] = renewed
        heapq.heappush(self._due_heap, (due_day, copy_id))
        return renewed

    # ---- holds

    def place_hold(self, member_id: str, title_id: str, today: int) -> int:
        """Ask for a title. Return 0 if a copy is reserved at once.

        Otherwise return the member's place in line, counted from 1.
        """
        self._check_member(member_id)
        shelf = self._shelf(title_id)
        self._advance(today)
        if shelf.policy.due_day(today) is None:
            raise RuleViolation("this item is never lent")
        if member_id in shelf.waiting or member_id in shelf.ready:
            raise RuleViolation("the member already has a hold on this title")
        if any(
            self._loans[c].title_id == title_id
            for c in self._member_loans[member_id]
        ):
            raise RuleViolation("the member already has this title")
        shelf.waiting[member_id] = None
        if shelf.free:
            copy = self._copies[heapq.heappop(shelf.free)]
            self._reserve_for_next(shelf, copy, today)
            return 0
        return len(shelf.waiting)

    def cancel_hold(self, member_id: str, title_id: str, today: int) -> None:
        """Drop the member's hold. A reserved copy passes to the next member."""
        self._check_member(member_id)
        shelf = self._shelf(title_id)
        self._advance(today)
        if member_id in shelf.waiting:
            del shelf.waiting[member_id]
        elif member_id in shelf.ready:
            copy = self._copies[shelf.ready.pop(member_id).copy_id]
            self._release(shelf, copy, today)
        else:
            raise RuleViolation("the member has no hold on this title")

    def drain_notices(self) -> list[ReadyNotice]:
        """Return the pickup notices created since the last call, in order."""
        notices, self._notices = self._notices, []
        return notices

    # ---- fines and overdue loans

    def overdue_loans(self, today: int) -> list[Loan]:
        """Return the loans past their due day, by due day and then copy id."""
        self._advance(today)
        return sorted(
            (self._loans[c] for c in self._overdue),
            key=lambda loan: (loan.due_day, loan.copy_id),
        )

    def balance_cents(self, member_id: str) -> int:
        """Return the unpaid fines of the member."""
        self._check_member(member_id)
        return self._balances[member_id]

    def pay_fine(self, member_id: str, cents: int) -> int:
        """Pay part or all of the balance and return what remains."""
        self._check_member(member_id)
        _check_int("cents", cents, 1)
        if cents > self._balances[member_id]:
            raise ValueError("the payment is larger than the balance")
        self._balances[member_id] -= cents
        return self._balances[member_id]

    # ---- reads, as of the latest day that the catalog has seen

    def copy_state(self, copy_id: int) -> CopyState:
        """Return the state of one copy."""
        return self._copy(copy_id).state

    def available_count(self, title_id: str) -> int:
        """Return how many copies of the title anyone may borrow now."""
        return len(self._shelf(title_id).free)

    def hold_position(self, member_id: str, title_id: str) -> Optional[int]:
        """Return 0 for a reserved copy, a place in line from 1, or None."""
        self._check_member(member_id)
        shelf = self._shelf(title_id)
        if member_id in shelf.ready:
            return 0
        for position, waiting_member in enumerate(shelf.waiting, start=1):
            if waiting_member == member_id:
                return position
        return None

    def search(self, text: str) -> list[str]:
        """Return sorted ids of titles whose name or author contains text.

        Letter case and outer spaces of text are ignored.
        """
        _check_text("text", text)
        needle = text.strip().casefold()
        return sorted(
            title_id
            for title_id, shelf in self._shelves.items()
            if needle in shelf.title.name.casefold()
            or needle in shelf.title.author.casefold()
        )

    # ---- internals

    def _check_member(self, member_id: str) -> None:
        _check_text("member_id", member_id)
        if member_id not in self._balances:
            raise ValueError(f"unknown member {member_id!r}")

    def _shelf(self, title_id: str) -> _Shelf:
        _check_text("title_id", title_id)
        if title_id not in self._shelves:
            raise ValueError(f"unknown title {title_id!r}")
        return self._shelves[title_id]

    def _copy(self, copy_id: int) -> Copy:
        _check_int("copy_id", copy_id, 1)
        if copy_id not in self._copies:
            raise ValueError(f"unknown copy {copy_id}")
        return self._copies[copy_id]

    def _active_loan(self, copy_id: int) -> Loan:
        if copy_id not in self._loans:
            raise RuleViolation("this copy is not on loan")
        return self._loans[copy_id]

    def _advance(self, today: int) -> None:
        """Move the clock to today and apply every deadline that passed."""
        _check_int("today", today, 0)
        if today < self._today:
            raise ValueError("the day cannot go backwards")
        self._today = today

        # A reservation ends on the day after its last pickup day. The next
        # member's window starts on that day, even if nobody called us then,
        # so one long gap can expire several members in a row.
        while self._pickup_heap and self._pickup_heap[0][0] < today:
            last_day, copy_id, member_id = heapq.heappop(self._pickup_heap)
            copy = self._copies[copy_id]
            shelf = self._shelves[copy.title_id]
            current = shelf.ready.get(member_id)
            if (
                current is None
                or current.copy_id != copy_id
                or current.last_pickup_day != last_day
            ):
                continue  # picked up or cancelled earlier
            del shelf.ready[member_id]
            self._release(shelf, copy, last_day + 1)

        while self._due_heap and self._due_heap[0][0] < today:
            due_day, copy_id = heapq.heappop(self._due_heap)
            loan = self._loans.get(copy_id)
            if loan is not None and loan.due_day == due_day:
                self._overdue.add(copy_id)

    def _release(self, shelf: _Shelf, copy: Copy, day: int) -> Optional[str]:
        """Give the copy to the next waiting member, or make it available."""
        if shelf.waiting:
            return self._reserve_for_next(shelf, copy, day)
        copy.transition(CopyState.AVAILABLE)
        heapq.heappush(shelf.free, copy.copy_id)
        return None

    def _reserve_for_next(self, shelf: _Shelf, copy: Copy, day: int) -> str:
        member_id, _ = shelf.waiting.popitem(last=False)
        copy.transition(CopyState.RESERVED)
        last_day = day + self._pickup_days
        notice = ReadyNotice(member_id, copy.title_id, copy.copy_id, last_day)
        shelf.ready[member_id] = notice
        heapq.heappush(self._pickup_heap, (last_day, copy.copy_id, member_id))
        self._notices.append(notice)
        return member_id
