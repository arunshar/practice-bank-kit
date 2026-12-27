"""State model for a small storefront with a shopping cart.

Money is a whole number of cents. A call that breaks a rule raises ValueError
and leaves the store unchanged.
"""

from typing import Any, Dict, Iterable, Mapping, Optional

Product = Dict[str, Any]

_EDITABLE = ("name", "price", "quantity")
_FIELDS = ("id",) + _EDITABLE
_REQUIRED = {
    "addProduct": ("product",),
    "updateProduct": ("id", "changes"),
    "deleteProduct": ("id",),
    "addToCart": ("id",),
}


def _check_field(field: str, value: Any) -> None:
    if field in ("id", "name"):
        if not isinstance(value, str) or not value.strip():
            raise ValueError(f"{field} must be a string that is not blank")
    # type() is used on purpose: isinstance would accept True as 1.
    elif type(value) is not int or value < 0:
        raise ValueError(f"{field} must be a whole number of 0 or more")


class Storefront:
    """A product list and one shopping cart."""

    def __init__(self) -> None:
        # A dict keeps insertion order, so it is also the display order.
        self._products: Dict[str, Product] = {}
        self._cart: Dict[str, int] = {}  # holds positive counts only
        self._count = 0
        self._total = 0

    @property
    def cart_count(self) -> int:
        """Return the number of units in the cart."""
        return self._count

    @property
    def cart_total(self) -> int:
        """Return the price of the cart in cents, at current prices."""
        return self._total

    def cart_quantity(self, product_id: str) -> int:
        """Return the units of one product in the cart, or 0."""
        return self._cart.get(product_id, 0)

    def add_product(self, product: Mapping[str, Any]) -> None:
        """Store a new product. Raise ValueError for bad fields or a used id."""
        if not isinstance(product, Mapping) or set(product) != set(_FIELDS):
            raise ValueError("a product needs exactly id, name, price, quantity")
        for field in _FIELDS:
            _check_field(field, product[field])
        if product["id"] in self._products:
            raise ValueError(f"product {product['id']!r} already exists")
        self._products[product["id"]] = {f: product[f] for f in _FIELDS}

    def update_product(self, product_id: str, changes: Mapping[str, Any]) -> None:
        """Change name, price or quantity of a product.

        The cart never keeps more units than the new quantity. Raise ValueError
        for an unknown id, an unknown field or a bad value.
        """
        old = self._find(product_id)
        if not isinstance(changes, Mapping):
            raise ValueError("changes must be a mapping")
        # Validate everything first, so that a bad update changes nothing.
        for field, value in changes.items():
            if field not in _EDITABLE:
                raise ValueError(f"field {field!r} cannot be changed")
            _check_field(field, value)
        new = {**old, **changes}
        held = self.cart_quantity(product_id)
        self._set_held(product_id, 0)  # priced at the old price
        self._products[product_id] = new
        self._set_held(product_id, min(held, new["quantity"]))

    def delete_product(self, product_id: str) -> None:
        """Remove a product and its cart units. An unknown id does nothing."""
        if isinstance(product_id, str) and product_id in self._products:
            self._set_held(product_id, 0)
            del self._products[product_id]

    def add_to_cart(self, product_id: str) -> None:
        """Put one more unit in the cart.

        Raise ValueError for an unknown id or when no further unit is in stock.
        """
        product = self._find(product_id)
        held = self.cart_quantity(product_id)
        if held >= product["quantity"]:
            raise ValueError(f"no more stock of {product_id!r}")
        self._set_held(product_id, held + 1)

    def snapshot(self) -> Dict[str, Any]:
        """Return the products in display order, the cart count and total."""
        return {
            "products": [dict(p) for p in self._products.values()],
            "cartCount": self._count,
            "cartTotal": self._total,
        }

    def dispatch(self, action: Mapping[str, Any]) -> Optional[str]:
        """Apply one action.

        Return None on success, or a message when a rule rejects the action.
        Raise ValueError for a non-mapping, an unknown type or a missing field.
        """
        if not isinstance(action, Mapping):
            raise ValueError("an action must be a mapping")
        kind = action.get("type")
        if not isinstance(kind, str) or kind not in _REQUIRED:
            raise ValueError(f"unknown action type: {kind!r}")
        missing = [name for name in _REQUIRED[kind] if name not in action]
        if missing:
            raise ValueError(f"{kind} is missing {missing}")
        try:
            if kind == "addProduct":
                self.add_product(action["product"])
            elif kind == "updateProduct":
                self.update_product(action["id"], action["changes"])
            elif kind == "deleteProduct":
                self.delete_product(action["id"])
            else:
                self.add_to_cart(action["id"])
        except ValueError as error:
            return str(error)
        return None

    def _find(self, product_id: str) -> Product:
        # An unhashable id, such as a list, is unknown and must not raise TypeError.
        if not isinstance(product_id, str) or product_id not in self._products:
            raise ValueError(f"unknown product: {product_id!r}")
        return self._products[product_id]

    def _set_held(self, product_id: str, units: int) -> None:
        """The only place that changes the cart, so the totals stay correct."""
        difference = units - self._cart.get(product_id, 0)
        self._count += difference
        self._total += difference * self._products[product_id]["price"]
        if units:
            self._cart[product_id] = units
        else:
            self._cart.pop(product_id, None)


def run_actions(actions: Iterable[Mapping[str, Any]]) -> Dict[str, Any]:
    """Apply actions to a new store and return its snapshot.

    An action that a rule rejects is skipped.
    """
    store = Storefront()
    for action in actions:
        store.dispatch(action)
    return store.snapshot()
