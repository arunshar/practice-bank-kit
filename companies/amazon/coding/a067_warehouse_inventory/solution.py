"""a067: Warehouse inventory with growing requirements.

Stage 1 needs only Item and Warehouse. Later stages add Inventory, which owns the
warehouses and leaves the stage 1 methods unchanged.
"""
from __future__ import annotations

from collections import defaultdict
from collections.abc import Sequence
from dataclasses import dataclass


class InsufficientStockError(ValueError):
    """Raise when a removal asks for more units than the warehouse holds."""


def _check_name(value: object, what: str) -> None:
    if not isinstance(value, str) or not value:
        raise ValueError(f"{what} must be a non-empty string")


def _check_quantity(quantity: object) -> None:
    # bool is a subclass of int, so True must be rejected by name.
    if isinstance(quantity, bool) or not isinstance(quantity, int) or quantity <= 0:
        raise ValueError("quantity must be a positive integer")


@dataclass(frozen=True)
class Item:
    """A product. Several products can share one item type."""

    item_id: str
    item_type: str

    def __post_init__(self) -> None:
        for value in (self.item_id, self.item_type):
            if not isinstance(value, str) or not value:
                raise ValueError("item_id and item_type must be non-empty strings")


class Warehouse:
    """Stage 1: the stock of one warehouse."""

    # Invariant: for every type, the type count equals the sum of the counts of
    # its items. Counts that reach zero are deleted.

    def __init__(self, warehouse_id: str, region: str) -> None:
        _check_name(warehouse_id, "warehouse_id")
        _check_name(region, "region")
        self.warehouse_id = warehouse_id
        self.region = region
        self._type_of: dict[str, str] = {}  # kept after the stock reaches zero
        self._units_by_item: dict[str, int] = {}
        self._units_by_type: dict[str, int] = {}

    def add(self, item: Item, quantity: int = 1) -> None:
        """Add units of an item to this warehouse."""
        # Every check runs before the first write, so a failed call changes nothing.
        _check_quantity(quantity)
        if self._type_of.get(item.item_id, item.item_type) != item.item_type:
            raise ValueError("this item_id already has another item type")
        self._type_of[item.item_id] = item.item_type
        self._units_by_item[item.item_id] = self.lookup(item.item_id) + quantity
        self._units_by_type[item.item_type] = self.count_type(item.item_type) + quantity

    def remove(self, item_id: str, quantity: int = 1) -> None:
        """Remove units of an item, or raise and change nothing if there are too few."""
        _check_quantity(quantity)
        held = self.lookup(item_id)
        if quantity > held:
            raise InsufficientStockError(f"asked for {quantity} units but only {held} are held")
        item_type = self._type_of[item_id]
        self._units_by_item[item_id] = held - quantity
        self._units_by_type[item_type] -= quantity
        if self._units_by_item[item_id] == 0:
            del self._units_by_item[item_id]
        if self._units_by_type[item_type] == 0:
            del self._units_by_type[item_type]

    def lookup(self, item_id: str) -> int:
        """Return the units of this item held here, or 0 if there are none."""
        return self._units_by_item.get(item_id, 0)

    def count_type(self, item_type: str) -> int:
        """Return the units held here over all items of this type."""
        return self._units_by_type.get(item_type, 0)

    def type_counts(self) -> dict[str, int]:
        """Return a new dict from each item type in stock here to its units."""
        return dict(self._units_by_type)


class Inventory:
    """Later stages: all warehouses, with stock questions about regions."""

    # The warehouses stay private, because a write that skips this class would
    # leave the region counts wrong.

    def __init__(self) -> None:
        self._warehouses: dict[str, Warehouse] = {}
        self._type_of: dict[str, str] = {}  # one type per item_id, across all warehouses
        # region -> item type -> units. A region appears here once it is known.
        self._units_by_region: dict[str, defaultdict[str, int]] = {}

    def add_warehouse(self, warehouse_id: str, region: str) -> None:
        """Register an empty warehouse. A repeated warehouse_id raises ValueError."""
        warehouse = Warehouse(warehouse_id, region)  # validates both names
        if warehouse_id in self._warehouses:
            raise ValueError("this warehouse_id already exists")
        self._warehouses[warehouse_id] = warehouse
        self._units_by_region.setdefault(region, defaultdict(int))

    def add(self, warehouse_id: str, item: Item, quantity: int = 1) -> None:
        """Add units of an item to one warehouse."""
        warehouse = self._warehouse(warehouse_id)
        if self._type_of.get(item.item_id, item.item_type) != item.item_type:
            raise ValueError("this item_id already has another item type")
        warehouse.add(item, quantity)  # may raise, and then nothing has changed
        self._type_of[item.item_id] = item.item_type
        self._units_by_region[warehouse.region][item.item_type] += quantity

    def remove(self, warehouse_id: str, item_id: str, quantity: int = 1) -> None:
        """Remove units from one warehouse, or raise and change nothing."""
        warehouse = self._warehouse(warehouse_id)
        warehouse.remove(item_id, quantity)  # may raise, and then nothing has changed
        self._units_by_region[warehouse.region][self._type_of[item_id]] -= quantity

    def lookup(self, warehouse_id: str, item_id: str) -> int:
        """Return the units of this item in one warehouse, or 0 if there are none."""
        return self._warehouse(warehouse_id).lookup(item_id)

    def count(self, item_type: str, warehouse_id: str, region: str) -> int:
        """Follow-up 1: Return the units of a type in a warehouse that must be in this region."""
        self._region_counts(region)
        warehouse = self._warehouse(warehouse_id)
        if warehouse.region != region:
            raise ValueError("this warehouse is not in that region")
        return warehouse.count_type(item_type)

    def count_in_region(self, item_type: str, region: str) -> int:
        """Return the units of a type summed over every warehouse in the region."""
        # get() avoids creating an entry in the defaultdict during a read.
        return self._region_counts(region).get(item_type, 0)

    def lowest_stock_type(self, region: str, candidates: Sequence[str]) -> str:
        """Follow-up 2: Return the candidate with the fewest units in the region, earliest on a tie."""
        counts = self._region_counts(region)
        if isinstance(candidates, str):  # min would compare its letters
            raise ValueError("candidates must be a list of item types, not one string")
        if not candidates:
            raise ValueError("candidates must not be empty")
        # min keeps the first of equal keys, which is the stated tie rule.
        return min(candidates, key=lambda item_type: counts.get(item_type, 0))

    def transfer(self, item_id: str, source_id: str, target_id: str, quantity: int = 1) -> None:
        """Extension: move units between two different warehouses, or raise and change nothing."""
        self._warehouse(source_id)
        self._warehouse(target_id)
        if source_id == target_id:
            raise ValueError("source and target must differ")
        # remove is the only step that can fail. After it succeeds, the add uses a
        # known warehouse, a valid quantity and the recorded type.
        self.remove(source_id, item_id, quantity)
        self.add(target_id, Item(item_id, self._type_of[item_id]), quantity)

    def reassign_region(self, warehouse_id: str, new_region: str) -> None:
        """Extension: move a warehouse and all its stock to another region."""
        warehouse = self._warehouse(warehouse_id)
        _check_name(new_region, "region")
        old_counts = self._units_by_region[warehouse.region]
        new_counts = self._units_by_region.setdefault(new_region, defaultdict(int))
        for item_type, units in warehouse.type_counts().items():
            old_counts[item_type] -= units
            new_counts[item_type] += units
        warehouse.region = new_region

    def _warehouse(self, warehouse_id: str) -> Warehouse:
        if warehouse_id not in self._warehouses:
            raise ValueError("unknown warehouse_id")
        return self._warehouses[warehouse_id]

    def _region_counts(self, region: str) -> defaultdict[str, int]:
        if region not in self._units_by_region:
            raise ValueError("unknown region")
        return self._units_by_region[region]
