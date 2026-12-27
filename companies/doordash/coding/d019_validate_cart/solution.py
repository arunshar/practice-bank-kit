"""Reference solution for d019: Validate a cart.

Layout: plain data types, then the pure checks, then the thin class that fetches
item data. The pure checks never see the catalog service.
"""

import logging
from dataclasses import dataclass
from typing import Callable, Dict, List, Mapping, Optional, Protocol, Sequence, Tuple

# Error codes. Callers branch on these, so they stay stable when a message changes.
EMPTY_CART = "EMPTY_CART"
INVALID_QUANTITY = "INVALID_QUANTITY"
UNKNOWN_ITEM = "UNKNOWN_ITEM"
ITEM_UNAVAILABLE = "ITEM_UNAVAILABLE"
BELOW_MINIMUM = "BELOW_MINIMUM"
ABOVE_MAXIMUM = "ABOVE_MAXIMUM"
INSUFFICIENT_STOCK = "INSUFFICIENT_STOCK"
CATALOG_UNAVAILABLE = "CATALOG_UNAVAILABLE"

LOGGER_NAME = "cart_validation"


# The type() checks below are exact, because bool is a subclass of int and True would
# otherwise pass as quantity 1.

@dataclass(frozen=True)
class CartLine:
    """One line of a cart. The quantity may be zero or negative, because users send that."""

    item_id: str
    quantity: int

    def __post_init__(self) -> None:
        if not isinstance(self.item_id, str) or not self.item_id.strip():
            raise ValueError("item_id must be a non-blank string")
        if type(self.quantity) is not int:
            raise ValueError("quantity must be an int")


@dataclass(frozen=True)
class ItemInfo:
    """What the catalog knows about one item. A max_quantity of None means no maximum."""

    item_id: str
    stock: int
    min_quantity: int = 1
    max_quantity: Optional[int] = None
    available: bool = True

    def __post_init__(self) -> None:
        if not isinstance(self.item_id, str) or not self.item_id.strip():
            raise ValueError("item_id must be a non-blank string")
        if type(self.stock) is not int or self.stock < 0:
            raise ValueError("stock must be an int of at least 0")
        if type(self.min_quantity) is not int or self.min_quantity < 1:
            raise ValueError("min_quantity must be an int of at least 1")
        if self.max_quantity is not None and (
            type(self.max_quantity) is not int or self.max_quantity < self.min_quantity
        ):
            raise ValueError("max_quantity must be None or an int of at least min_quantity")
        if not isinstance(self.available, bool):
            raise ValueError("available must be a bool")


@dataclass(frozen=True)
class ValidationError:
    """One problem with the cart. An item_id of None means the whole cart."""

    item_id: Optional[str]
    code: str
    message: str


@dataclass(frozen=True)
class ValidationResult:
    """Every problem that was found, and whether trying again unchanged could help."""

    errors: Tuple[ValidationError, ...] = ()
    retryable: bool = False

    @property
    def is_valid(self) -> bool:
        """Return True when there are no errors."""
        return not self.errors


class CatalogUnavailableError(Exception):
    """Raised by a catalog that could not answer."""


class ItemCatalog(Protocol):
    """What CartValidator needs from a catalog service."""

    def fetch_items(self, item_ids: Sequence[str]) -> Mapping[str, ItemInfo]:
        """Return the known items by ID. Unknown IDs are left out of the mapping."""
        ...


# A check gets the item and the total quantity requested. It returns a problem or None.
QuantityCheck = Callable[[ItemInfo, int], Optional[ValidationError]]


# ------------------------------------------------------------------- the rules

def _is_orderable(item: ItemInfo) -> bool:
    return item.available and item.stock > 0


def _check_minimum(item: ItemInfo, quantity: int) -> Optional[ValidationError]:
    if quantity >= item.min_quantity:
        return None
    return ValidationError(
        item.item_id, BELOW_MINIMUM, f"Order at least {item.min_quantity} of this item."
    )


def _check_maximum(item: ItemInfo, quantity: int) -> Optional[ValidationError]:
    if item.max_quantity is None or quantity <= item.max_quantity:
        return None
    return ValidationError(
        item.item_id, ABOVE_MAXIMUM, f"Order at most {item.max_quantity} of this item."
    )


def _check_stock(item: ItemInfo, quantity: int) -> Optional[ValidationError]:
    # An item that cannot be ordered at all already has ITEM_UNAVAILABLE.
    if not _is_orderable(item) or quantity <= item.stock:
        return None
    return ValidationError(
        item.item_id, INSUFFICIENT_STOCK, f"Only {item.stock} of this item are left."
    )


# The order here is the order in which one item's errors are reported.
_QUANTITY_CHECKS: Tuple[QuantityCheck, ...] = (_check_minimum, _check_maximum, _check_stock)


# ---------------------------------------------------------- the pure validation

def _group_quantities(cart: Sequence[CartLine]) -> Dict[str, List[int]]:
    """Collect the quantities of each item. A dict keeps first-appearance order."""
    grouped: Dict[str, List[int]] = {}
    for line in cart:
        grouped.setdefault(line.item_id, []).append(line.quantity)
    return grouped


def _check_item(
    item_id: str,
    quantities: Sequence[int],
    item: Optional[ItemInfo],
    checks: Sequence[QuantityCheck],
) -> List[ValidationError]:
    errors: List[ValidationError] = []
    # Test each line, not the sum: 3 and -1 add up to a harmless-looking 2.
    quantities_ok = all(quantity >= 1 for quantity in quantities)
    if not quantities_ok:
        errors.append(
            ValidationError(item_id, INVALID_QUANTITY, "The quantity must be at least 1.")
        )
    if item is None:
        errors.append(ValidationError(item_id, UNKNOWN_ITEM, "This item was not found."))
        return errors
    if item.item_id != item_id:
        raise ValueError(f"catalog entry for {item_id!r} describes {item.item_id!r}")
    if not _is_orderable(item):
        errors.append(
            ValidationError(item_id, ITEM_UNAVAILABLE, "This item is not available now.")
        )
    if quantities_ok:  # a total means nothing when one of its parts is invalid
        total = sum(quantities)
        for check in checks:
            error = check(item, total)
            if error is not None:
                errors.append(error)
    return errors


def check_cart(
    cart: Sequence[CartLine],
    items: Mapping[str, ItemInfo],
    extra_checks: Sequence[QuantityCheck] = (),
) -> ValidationResult:
    """Return every problem in the cart, given item data that is already loaded."""
    if not cart:
        return ValidationResult((ValidationError(None, EMPTY_CART, "Your cart is empty."),))
    checks = (*_QUANTITY_CHECKS, *extra_checks)
    errors: List[ValidationError] = []
    for item_id, quantities in _group_quantities(cart).items():
        errors.extend(_check_item(item_id, quantities, items.get(item_id), checks))
    return ValidationResult(tuple(errors))


def is_orderable_cart(cart: Sequence[CartLine], items: Mapping[str, ItemInfo]) -> bool:
    """Return True when the cart can be ordered, given item data that is already loaded."""
    return check_cart(cart, items).is_valid


# ------------------------------------------------------------- the service layer

class MockCatalog:
    """An in-memory catalog that can be told to fail."""

    def __init__(self, items: Sequence[ItemInfo], is_down: bool = False) -> None:
        self._items = {item.item_id: item for item in items}
        self.is_down = is_down

    def fetch_items(self, item_ids: Sequence[str]) -> Mapping[str, ItemInfo]:
        """Return the known items by ID, or raise CatalogUnavailableError when down."""
        if self.is_down:
            raise CatalogUnavailableError("mock catalog is down")
        return {i: self._items[i] for i in item_ids if i in self._items}


class CartValidator:
    """Validates carts with item data from a catalog service."""

    def __init__(
        self, catalog: ItemCatalog, extra_checks: Sequence[QuantityCheck] = ()
    ) -> None:
        self._catalog = catalog
        self._extra_checks = tuple(extra_checks)

    def validate(self, cart: Sequence[CartLine]) -> ValidationResult:
        """Return every problem in the cart, or one retryable error if the catalog is down."""
        if not cart:
            return check_cart(cart, {})
        # dict.fromkeys removes repeats and keeps the order of the cart.
        item_ids = list(dict.fromkeys(line.item_id for line in cart))
        try:
            items = self._catalog.fetch_items(item_ids)
        except CatalogUnavailableError as error:
            # Fail closed. Log the dependency and a count, but not the cart itself.
            logging.getLogger(LOGGER_NAME).error(
                "dependency=catalog failed for %d items: %s", len(item_ids), error
            )
            problem = ValidationError(
                None, CATALOG_UNAVAILABLE, "We could not check your cart. Please try again."
            )
            return ValidationResult((problem,), retryable=True)
        return check_cart(cart, items, self._extra_checks)
