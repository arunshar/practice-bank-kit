"""Vending machine class design (s091).

All money is in whole cents. A group of coins is a dict {value: count}.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from enum import Enum
from typing import Dict, List, Mapping, NoReturn, Optional, Tuple

Coins = Dict[int, int]


# ---------------------------------------------------------------- public types

class State(Enum):
    """What the machine is doing now."""

    IDLE = "idle"
    HAS_MONEY = "has money"
    DISPENSING = "dispensing"
    OUT_OF_SERVICE = "out of service"


class VendingError(Exception):
    """Base class for every request that the machine refuses or fails."""


class WrongState(VendingError):
    """The request is not allowed in the current state."""


class SoldOut(VendingError):
    """The chosen slot is empty."""


class InsufficientFunds(VendingError):
    """The inserted coins do not cover the price. missing holds the shortfall."""

    def __init__(self, missing: int) -> None:
        super().__init__(f"{missing} more cents are needed")
        self.missing = missing


class CannotMakeChange(VendingError):
    """The machine does not hold coins that add up to the change."""


class PaymentDeclined(VendingError):
    """The card was refused, or the machine takes no cards."""


class DispenseFailed(VendingError):
    """The item did not drop. refund holds the coins that were given back."""

    def __init__(self, slot: str, refund: Coins) -> None:
        super().__init__(f"slot {slot} did not release its item")
        self.slot = slot
        self.refund = refund


@dataclass(frozen=True)
class Product:
    """An item for sale. price is a whole number of cents, at least 1."""

    name: str
    price: int

    def __post_init__(self) -> None:
        if not isinstance(self.name, str) or not self.name:
            raise ValueError("a product needs a name")
        _require_int(self.price, 1, "price")


@dataclass(frozen=True)
class Receipt:
    """The result of a sale: the slot, the product and the change returned."""

    slot: str
    product: Product
    change: Coins = field(default_factory=dict)


class Dispenser(ABC):
    """The motor that drops an item."""

    @abstractmethod
    def release(self, slot: str) -> bool:
        """Try to drop one item from slot. Return True only if it dropped."""


class CardGateway(ABC):
    """The outside service that charges cards."""

    @abstractmethod
    def authorize(self, card_id: str, cents: int) -> Optional[str]:
        """Hold cents on the card. Return a token, or None when refused."""

    @abstractmethod
    def capture(self, token: str) -> None:
        """Collect the money that was held under token."""

    @abstractmethod
    def void(self, token: str) -> None:
        """Release the hold under token without collecting money."""


# --------------------------------------------------------------------- helpers

def _require_int(number: object, minimum: int, name: str) -> None:
    # bool is a subclass of int, so it needs its own check.
    if isinstance(number, bool) or not isinstance(number, int) or number < minimum:
        raise ValueError(f"{name} must be an integer of at least {minimum}: {number!r}")


def make_change(amount: int, available: Mapping[int, int]) -> Optional[Coins]:
    """Return coins from available that add up to amount exactly, or None.

    available maps a coin value to the number of such coins. The result uses
    as few coins as possible. Among equally small results it has the most
    coins of the largest value, then of the next largest value, and so on.
    Only coins that are used appear. Raise ValueError when amount or a count
    is not an integer >= 0, or when a value is not an integer >= 1.
    """
    _require_int(amount, 0, "amount")
    for value, count in available.items():
        _require_int(value, 1, "coin value")
        _require_int(count, 0, "coin count")
    if amount > sum(value * count for value, count in available.items()):
        return None

    values = sorted(available)
    unreachable = amount + 1  # More coins than any real answer can need.
    # layers[i][t]: fewest coins that total t with only the i smallest values.
    layers: List[List[int]] = [[0] + [unreachable] * amount]
    for value in values:
        best = layers[-1][:]
        left = min(available[value], amount // value)
        size = 1
        while left > 0:
            # Bundles of 1, 2, 4, ... and a remainder form every count.
            bundle = min(size, left)
            weight = bundle * value
            for total in range(amount, weight - 1, -1):
                best[total] = min(best[total], best[total - weight] + bundle)
            left -= bundle
            size *= 2
        layers.append(best)
    if layers[-1][amount] >= unreachable:
        return None

    # Walk back from the largest value and keep as many of it as stay optimal.
    change: Coins = {}
    rest = amount
    for index in range(len(values) - 1, -1, -1):
        value = values[index]
        target = layers[index + 1][rest]
        count = min(available[value], rest // value)
        while layers[index][rest - count * value] + count != target:
            count -= 1
        if count:
            change[value] = count
            rest -= count * value
    return change


# --------------------------------------------- owners of stock and of coins

class _Inventory:
    """The only owner of slot contents."""

    def __init__(self, slots: Mapping[str, Tuple[Product, int]]) -> None:
        self._products: Dict[str, Product] = {}
        self._counts: Dict[str, int] = {}
        for slot, (product, count) in slots.items():
            if not isinstance(slot, str) or not slot:
                raise ValueError(f"not a slot code: {slot!r}")
            if not isinstance(product, Product):
                raise ValueError(f"not a product: {product!r}")
            _require_int(count, 0, "stock")
            self._products[slot] = product
            self._counts[slot] = count

    def count(self, slot: str) -> int:
        if not isinstance(slot, str) or slot not in self._counts:
            raise ValueError(f"unknown slot: {slot!r}")
        return self._counts[slot]

    def peek(self, slot: str) -> Product:
        if self.count(slot) == 0:
            raise SoldOut(f"slot {slot} is empty")
        return self._products[slot]

    def take(self, slot: str) -> Product:
        product = self.peek(slot)
        self._counts[slot] -= 1
        return product

    def add(self, slot: str, count: int) -> None:
        self.count(slot)  # Reject an unknown slot.
        _require_int(count, 1, "restock count")
        self._counts[slot] += count


class _CoinBox:
    """The only owner of the coins that belong to the machine."""

    def __init__(self, coins: Mapping[int, int]) -> None:
        for value, count in coins.items():
            _require_int(value, 1, "coin value")
            _require_int(count, 0, "coin count")
        self._counts: Coins = dict(coins)

    def require_accepted(self, coin: object) -> None:
        _require_int(coin, 1, "coin")
        if coin not in self._counts:
            raise ValueError(f"coin not accepted: {coin!r}")

    def snapshot(self) -> Coins:
        return dict(self._counts)

    def add(self, coins: Mapping[int, int]) -> None:
        # Check everything first, so a bad entry changes nothing.
        for value, count in coins.items():
            self.require_accepted(value)
            _require_int(count, 0, "coin count")
        for value, count in coins.items():
            self._counts[value] += count

    def remove(self, coins: Mapping[int, int]) -> None:
        for value, count in coins.items():
            self._counts[value] -= count


# ------------------------------------------------------------ ways of paying

class _Payment(ABC):
    """One way to pay. prepare may refuse. commit or rollback ends it."""

    @abstractmethod
    def prepare(self, price: int) -> None:
        """Secure the price, or raise a VendingError and change nothing."""

    @abstractmethod
    def commit(self) -> Coins:
        """Keep the price and return the change."""

    @abstractmethod
    def rollback(self) -> Coins:
        """Give everything back and return the coins handed over."""


class _CashPayment(_Payment):
    """Holds the customer's coins apart from the machine's own coins."""

    def __init__(self, box: _CoinBox) -> None:
        self._box = box
        self._inserted: Coins = {}
        self._change: Coins = {}

    @property
    def balance(self) -> int:
        return sum(value * count for value, count in self._inserted.items())

    def insert(self, coin: int) -> None:
        self._box.require_accepted(coin)
        self._inserted[coin] = self._inserted.get(coin, 0) + 1

    def prepare(self, price: int) -> None:
        if self.balance < price:
            raise InsufficientFunds(price - self.balance)
        # The customer's own coins may be part of the change.
        pool = self._box.snapshot()
        for value, count in self._inserted.items():
            pool[value] += count
        change = make_change(self.balance - price, pool)
        if change is None:
            raise CannotMakeChange("exact change is needed for this item")
        self._change = change

    def commit(self) -> Coins:
        self._box.add(self._inserted)
        self._box.remove(self._change)
        change, self._change, self._inserted = self._change, {}, {}
        return change

    def rollback(self) -> Coins:
        refund, self._change, self._inserted = self._inserted, {}, {}
        return refund


class _CardPayment(_Payment):
    def __init__(self, gateway: CardGateway, card_id: str) -> None:
        self._gateway = gateway
        self._card_id = card_id
        self._token = ""

    def prepare(self, price: int) -> None:
        token = self._gateway.authorize(self._card_id, price)
        if token is None:
            raise PaymentDeclined("the card was refused")
        self._token = token

    def commit(self) -> Coins:
        self._gateway.capture(self._token)
        return {}

    def rollback(self) -> Coins:
        self._gateway.void(self._token)
        return {}


# -------------------------------------------------------------- state objects

class _Mode:
    """Behavior of one state. Every request is refused unless overridden."""

    state: State
    exits: Tuple[State, ...] = ()

    def _refuse(self, request: str) -> NoReturn:
        raise WrongState(f"cannot {request} while {self.state.value}")

    def insert(self, machine: "VendingMachine", coin: int) -> None:
        self._refuse("insert a coin")

    def select(self, machine: "VendingMachine", slot: str) -> Receipt:
        self._refuse("select an item")

    def cancel(self, machine: "VendingMachine") -> Coins:
        self._refuse("cancel")

    def pay_by_card(self, machine: "VendingMachine", slot: str, card_id: str) -> Receipt:
        self._refuse("pay by card")

    def begin_service(self, machine: "VendingMachine") -> None:
        self._refuse("begin service")

    def end_service(self, machine: "VendingMachine") -> None:
        self._refuse("end service")

    def restock(self, machine: "VendingMachine", slot: str, count: int) -> None:
        self._refuse("restock")

    def load_coins(self, machine: "VendingMachine", coins: Mapping[int, int]) -> None:
        self._refuse("load coins")


class _Idle(_Mode):
    state = State.IDLE
    exits = (State.HAS_MONEY, State.DISPENSING, State.OUT_OF_SERVICE)

    def insert(self, machine: "VendingMachine", coin: int) -> None:
        machine._cash.insert(coin)
        machine._transition(State.HAS_MONEY)

    def cancel(self, machine: "VendingMachine") -> Coins:
        return {}

    def pay_by_card(self, machine: "VendingMachine", slot: str, card_id: str) -> Receipt:
        if not isinstance(card_id, str) or not card_id:
            raise ValueError("a card needs an id")
        if machine._gateway is None:
            raise PaymentDeclined("this machine takes no cards")
        return machine._sell(slot, _CardPayment(machine._gateway, card_id))

    def begin_service(self, machine: "VendingMachine") -> None:
        machine._transition(State.OUT_OF_SERVICE)


class _HasMoney(_Mode):
    state = State.HAS_MONEY
    exits = (State.IDLE, State.DISPENSING)

    def insert(self, machine: "VendingMachine", coin: int) -> None:
        machine._cash.insert(coin)

    def select(self, machine: "VendingMachine", slot: str) -> Receipt:
        return machine._sell(slot, machine._cash)

    def cancel(self, machine: "VendingMachine") -> Coins:
        refund = machine._cash.rollback()
        machine._transition(State.IDLE)
        return refund


class _Dispensing(_Mode):
    """The motor is running, so every request is refused."""

    state = State.DISPENSING
    exits = (State.IDLE, State.OUT_OF_SERVICE)


class _OutOfService(_Mode):
    state = State.OUT_OF_SERVICE
    exits = (State.IDLE,)

    def end_service(self, machine: "VendingMachine") -> None:
        machine._transition(State.IDLE)

    def restock(self, machine: "VendingMachine", slot: str, count: int) -> None:
        machine._inventory.add(slot, count)

    def load_coins(self, machine: "VendingMachine", coins: Mapping[int, int]) -> None:
        machine._box.add(coins)


_MODES: Dict[State, _Mode] = {
    mode.state: mode for mode in (_Idle(), _HasMoney(), _Dispensing(), _OutOfService())
}


# ----------------------------------------------------------------- the machine

class VendingMachine:
    """Sells products from numbered slots and starts in State.IDLE.

    slots maps a slot code to (product, number of items). coins maps every
    accepted coin value to the number that the machine holds at the start, and
    a count may be 0. Raise ValueError for a malformed slot, product or coin.
    """

    def __init__(
        self,
        slots: Mapping[str, Tuple[Product, int]],
        coins: Mapping[int, int],
        dispenser: Dispenser,
        gateway: Optional[CardGateway] = None,
    ) -> None:
        self._inventory = _Inventory(slots)
        self._box = _CoinBox(coins)
        self._dispenser = dispenser
        self._gateway = gateway
        self._cash = _CashPayment(self._box)
        self._mode = _MODES[State.IDLE]

    # Read-only views.

    @property
    def state(self) -> State:
        """Return the current state."""
        return self._mode.state

    @property
    def balance(self) -> int:
        """Return the cents inserted by the current customer."""
        return self._cash.balance

    def stock(self, slot: str) -> int:
        """Return the items left in slot. Raise ValueError if it is unknown."""
        return self._inventory.count(slot)

    def coins(self) -> Coins:
        """Return a copy of the machine's own coins, without the balance."""
        return self._box.snapshot()

    # Customer requests.

    def insert(self, coin: int) -> None:
        """Accept one coin. Raise ValueError if its value is not accepted."""
        self._mode.insert(self, coin)

    def select(self, slot: str) -> Receipt:
        """Sell one item from slot for the inserted coins.

        Check in this order and raise WrongState, ValueError (unknown slot),
        SoldOut, InsufficientFunds or CannotMakeChange. These change nothing.
        Raise DispenseFailed when the item does not drop.
        """
        return self._mode.select(self, slot)

    def cancel(self) -> Coins:
        """Give back the coins that were inserted, as {value: count}."""
        return self._mode.cancel(self)

    def pay_by_card(self, slot: str, card_id: str) -> Receipt:
        """Sell one item from slot to a card, with no change.

        Raise WrongState, ValueError, SoldOut or PaymentDeclined and change
        nothing. Raise DispenseFailed when the item does not drop.
        """
        return self._mode.pay_by_card(self, slot, card_id)

    # Technician requests.

    def begin_service(self) -> None:
        """Take an idle machine out of service."""
        self._mode.begin_service(self)

    def end_service(self) -> None:
        """Put the machine back to idle."""
        self._mode.end_service(self)

    def restock(self, slot: str, count: int) -> None:
        """Add count items, at least 1, to a known slot."""
        self._mode.restock(self, slot, count)

    def load_coins(self, coins: Mapping[int, int]) -> None:
        """Add coins of accepted values. A bad entry means nothing is added."""
        self._mode.load_coins(self, coins)

    # Steps shared by the state objects.

    def _transition(self, target: State) -> None:
        if target not in self._mode.exits:
            raise AssertionError(f"illegal move {self.state} -> {target}")
        self._mode = _MODES[target]

    def _sell(self, slot: str, payment: _Payment) -> Receipt:
        product = self._inventory.peek(slot)
        payment.prepare(product.price)  # The last step that may refuse.
        self._transition(State.DISPENSING)
        if not self._drop(slot):
            self._transition(State.OUT_OF_SERVICE)
            raise DispenseFailed(slot, payment.rollback())
        self._inventory.take(slot)
        # Leave DISPENSING first, so a failing capture cannot lock the machine.
        self._transition(State.IDLE)
        return Receipt(slot, product, payment.commit())

    def _drop(self, slot: str) -> bool:
        try:
            return self._dispenser.release(slot) is True
        except Exception:  # A broken motor must still lead to a refund.
            return False
