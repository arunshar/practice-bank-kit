"""Pickup screen logic: live state, currency text and small redraws."""

from __future__ import annotations

from dataclasses import dataclass, replace
from decimal import Decimal
from fractions import Fraction
from typing import Callable, Generic, Iterable, Sequence, TypeVar

T = TypeVar("T")

NBSP = "\u00a0"
NARROW_NBSP = "\u202f"

_NOTHING = object()  # Marks an observer that has not received any value yet.


# ---------------------------------------------------------------- live value


class Subscription(Generic[T]):
    """Link between one observer and an ObservableValue."""

    def __init__(
        self, owner: ObservableValue[T], callback: Callable[[T], None], active: bool
    ) -> None:
        self._owner = owner
        self._callback = callback
        self._active = active
        self._cancelled = False
        self._last: object = _NOTHING

    def set_active(self, flag: bool) -> None:
        """Pause or resume delivery. Resuming delivers the newest value if it is unseen."""
        self._active = flag
        if flag:
            self._owner._deliver()

    def cancel(self) -> None:
        """End delivery for good. A second call does nothing."""
        self._cancelled = True
        self._owner._forget(self)

    def _offer(self, value: T) -> None:
        if self._cancelled or not self._active:
            return
        if self._last is not _NOTHING and self._last == value:
            return
        # Record first, so that a nested set() sees this delivery as done.
        self._last = value
        self._callback(value)


class ObservableValue(Generic[T]):
    """One value that tells its active observers when it changes."""

    def __init__(self, initial: T) -> None:
        self._value = initial
        self._subscriptions: list[Subscription[T]] = []
        self._delivering = False
        self._deliver_again = False

    @property
    def value(self) -> T:
        """Return the current value."""
        return self._value

    def set(self, new_value: T) -> bool:
        """Store a value. Return True if it differs from the current one, else False."""
        if new_value == self._value:
            return False
        self._value = new_value
        self._deliver()
        return True

    def observe(self, callback: Callable[[T], None], active: bool = True) -> Subscription[T]:
        """Register a callback and return its Subscription. An active one is called at once."""
        subscription = Subscription(self, callback, active)
        self._subscriptions.append(subscription)
        try:
            self._deliver()
        except BaseException:
            # The caller gets no handle, so nobody could cancel this observer later.
            subscription.cancel()
            raise
        return subscription

    def _forget(self, subscription: Subscription[T]) -> None:
        self._subscriptions = [s for s in self._subscriptions if s is not subscription]

    def _deliver(self) -> None:
        # A nested call only asks the outer loop for one more pass. This keeps
        # the call stack flat and stops an old value from following a new one.
        if self._delivering:
            self._deliver_again = True
            return
        self._delivering = True
        try:
            self._deliver_again = True
            while self._deliver_again:
                self._deliver_again = False
                for subscription in list(self._subscriptions):
                    # Read self._value each time, because a callback may set it.
                    subscription._offer(self._value)
        finally:
            self._delivering = False


# ---------------------------------------------------------- money and labels


@dataclass(frozen=True)
class _NumberStyle:
    group: str
    decimal: str
    symbol_first: bool
    later_group_size: int  # The group next to the decimal mark has 3 digits.


_COMMA = _NumberStyle(",", ".", True, 3)
_INDIAN = _NumberStyle(",", ".", True, 2)
_STYLES = {
    "en-US": _COMMA,
    "en-GB": _COMMA,
    "ja-JP": _COMMA,
    "en-IN": _INDIAN,
    "hi-IN": _INDIAN,
    "de-DE": _NumberStyle(".", ",", False, 3),
    "fr-FR": _NumberStyle(NARROW_NBSP, ",", False, 3),
}

# Currency code -> (symbol, digits after the decimal mark).
_CURRENCIES = {
    "USD": ("$", 2),
    "EUR": ("€", 2),
    "GBP": ("£", 2),
    "INR": ("₹", 2),
    "JPY": ("¥", 0),
    "KWD": ("KWD", 3),
}

_LABELS = {
    "en": {"eta": "{minutes} min", "arriving": "Arriving now"},
    "de": {"eta": "{minutes} Min.", "arriving": "Kommt jetzt an"},
    "fr": {"eta": "{minutes} min", "arriving": "Arrive maintenant"},
    "ja": {"eta": "{minutes}分", "arriving": "まもなく到着"},
}


def _require_int(name: str, value: object) -> None:
    # bool is a subclass of int, so it needs its own check.
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError(f"{name} must be an integer")


def _currency(code: str) -> tuple[str, int]:
    if code not in _CURRENCIES:
        raise ValueError(f"unknown currency: {code!r}")
    return _CURRENCIES[code]


def _number_style(locale: str) -> _NumberStyle:
    if locale not in _STYLES:
        raise ValueError(f"unknown locale: {locale!r}")
    return _STYLES[locale]


def format_money(minor_units: int, currency: str, locale: str) -> str:
    """Return the display text of an amount given in the currency's smallest unit."""
    _require_int("minor_units", minor_units)
    symbol, places = _currency(currency)
    style = _number_style(locale)

    # Integer arithmetic keeps every digit, which a float would not.
    whole, fraction = divmod(abs(minor_units), 10**places)
    digits = str(whole)
    groups = [digits[-3:]]
    end = len(digits) - 3
    while end > 0:
        groups.append(digits[max(0, end - style.later_group_size) : end])
        end -= style.later_group_size
    number = style.group.join(reversed(groups))
    if places:
        number += style.decimal + str(fraction).zfill(places)

    if style.symbol_first:
        text = symbol + (NBSP if symbol.isalpha() else "") + number
    else:
        text = number + NBSP + symbol
    return ("-" if minor_units < 0 else "") + text


def localized_text(key: str, locale: str) -> str:
    """Return the label for the locale's language, or the English label if it has none."""
    if key not in _LABELS["en"]:
        raise ValueError(f"unknown label: {key!r}")
    if not locale:
        raise ValueError("locale must not be empty")
    language = locale.split("-")[0]
    return _LABELS.get(language, {}).get(key, _LABELS["en"][key])


def convert_money(minor_units: int, source: str, target: str, rate: Decimal) -> int:
    """Return the amount in the target's smallest unit. Exact halves go to the even neighbor."""
    _require_int("minor_units", minor_units)
    _, source_places = _currency(source)
    _, target_places = _currency(target)
    if not isinstance(rate, Decimal) or not rate.is_finite() or rate <= 0:
        raise ValueError("rate must be a finite Decimal above zero")
    if source == target and rate != 1:
        raise ValueError("the rate between equal currencies must be 1")
    # Fraction is exact, so the one and only rounding step is the last one.
    exact = minor_units * Fraction(rate) * Fraction(10**target_places, 10**source_places)
    return round(exact)


# -------------------------------------------------------- state and its rows


@dataclass(frozen=True)
class PickupItem:
    """One entry of the pickup list. The fare is in the currency's smallest unit."""

    item_id: str
    title: str
    eta_minutes: int
    fare_minor: int
    currency: str

    def __post_init__(self) -> None:
        if not isinstance(self.item_id, str) or not self.item_id:
            raise ValueError("item_id must be a non-empty string")
        for amount in (self.eta_minutes, self.fare_minor):
            if isinstance(amount, bool) or not isinstance(amount, int):
                raise ValueError("eta_minutes and fare_minor must be integers")
        if self.eta_minutes < 0:
            raise ValueError("eta_minutes must not be negative")
        if self.currency not in ("USD", "EUR", "GBP", "INR", "JPY", "KWD"):
            raise ValueError(f"unknown currency: {self.currency!r}")


@dataclass(frozen=True)
class PickupState:
    """Everything that the screen needs to know."""

    locale: str
    items: tuple[PickupItem, ...] = ()
    selected_id: str | None = None


@dataclass(frozen=True)
class PickupRow:
    """The content of one row as the user sees it."""

    item_id: str
    title: str
    eta_text: str
    fare_text: str
    selected: bool


def render_rows(state: PickupState) -> list[PickupRow]:
    """Return one PickupRow for each item, in list order."""
    rows = []
    for item in state.items:
        key = "arriving" if item.eta_minutes == 0 else "eta"
        rows.append(
            PickupRow(
                item_id=item.item_id,
                title=item.title,
                eta_text=localized_text(key, state.locale).format(minutes=item.eta_minutes),
                fare_text=format_money(item.fare_minor, item.currency, state.locale),
                selected=item.item_id == state.selected_id,
            )
        )
    return rows


def _index_by_id(rows: Sequence[PickupRow]) -> dict[str, PickupRow]:
    by_id = {row.item_id: row for row in rows}
    if len(by_id) != len(rows):
        raise ValueError("row ids must be unique")
    return by_id


def rows_to_redraw(old_rows: Sequence[PickupRow], new_rows: Sequence[PickupRow]) -> list[str]:
    """Return ids of rows that are new or have new content, in the order of new_rows."""
    old_by_id = _index_by_id(old_rows)
    _index_by_id(new_rows)  # Checks for duplicates.
    return [row.item_id for row in new_rows if old_by_id.get(row.item_id) != row]


class PickupViewModel:
    """Owner of the screen state. Every change goes through its methods."""

    def __init__(self, locale: str, items: Iterable[PickupItem] = ()) -> None:
        _number_style(locale)
        self._live = ObservableValue(PickupState(locale, self._checked(items)))

    @staticmethod
    def _checked(items: Iterable[PickupItem]) -> tuple[PickupItem, ...]:
        result = tuple(items)
        if len({item.item_id for item in result}) != len(result):
            raise ValueError("item ids must be unique")
        return result

    @property
    def state(self) -> PickupState:
        """Return the current state."""
        return self._live.value

    def observe(
        self, callback: Callable[[PickupState], None], active: bool = True
    ) -> Subscription[PickupState]:
        """Register a callback for the state and return its Subscription."""
        return self._live.observe(callback, active)

    def replace_items(self, items: Iterable[PickupItem]) -> None:
        """Show a new list. Clear the selection if the selected item is gone."""
        checked = self._checked(items)
        selected = self.state.selected_id
        if selected not in {item.item_id for item in checked}:
            selected = None
        self._live.set(replace(self.state, items=checked, selected_id=selected))

    def update_item(self, item: PickupItem) -> None:
        """Replace the item that has the same id and keep its position."""
        self._require_known(item.item_id)
        items = tuple(item if old.item_id == item.item_id else old for old in self.state.items)
        self._live.set(replace(self.state, items=items))

    def select(self, item_id: str | None) -> None:
        """Select one item, or clear the selection with None."""
        if item_id is not None:
            self._require_known(item_id)
        self._live.set(replace(self.state, selected_id=item_id))

    def change_locale(self, locale: str) -> None:
        """Show the same data with the texts of another locale."""
        _number_style(locale)
        self._live.set(replace(self.state, locale=locale))

    def _require_known(self, item_id: str) -> None:
        if all(item.item_id != item_id for item in self.state.items):
            raise ValueError(f"unknown item id: {item_id!r}")


class PickupScreen:
    """The visible screen. It holds the rows and counts how often each id was drawn."""

    def __init__(self, view_model: PickupViewModel) -> None:
        self.rows: list[PickupRow] = []
        self.draw_counts: dict[str, int] = {}
        self._subscription = view_model.observe(self._show)

    def set_visible(self, flag: bool) -> None:
        """Pause updates while the screen is hidden, or resume them."""
        self._subscription.set_active(flag)

    def close(self) -> None:
        """Stop following the view model."""
        self._subscription.cancel()

    def _show(self, state: PickupState) -> None:
        new_rows = render_rows(state)
        for item_id in rows_to_redraw(self.rows, new_rows):
            self.draw_counts[item_id] = self.draw_counts.get(item_id, 0) + 1
        self.rows = new_rows
