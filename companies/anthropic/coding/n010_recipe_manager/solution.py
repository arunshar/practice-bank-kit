"""Recipe manager: storage, search, users and history, plus two practice variants."""

from __future__ import annotations

from dataclasses import dataclass
from fractions import Fraction
from typing import Any

_ASCII_DIGITS = frozenset("0123456789")


@dataclass(frozen=True)
class _Version:
    """One saved state of a recipe. It never changes after it is created."""

    name: str
    lowered_name: str
    ingredients: tuple[str, ...]


def _id_sort_key(recipe_id: str) -> tuple[int, int, str, str]:
    """Order digit-only IDs by value first, then all other IDs as plain strings.

    The value is compared as (length, digits) without leading zeros. This gives
    numeric order and avoids Python's limit on converting very long digit strings.
    """
    if recipe_id and all(ch in _ASCII_DIGITS for ch in recipe_id):
        digits = recipe_id.lstrip("0")
        return (0, len(digits), digits, recipe_id)
    return (1, 0, "", recipe_id)


class RecipeManager:
    """An in-memory recipe service, Levels 1 to 4."""

    def __init__(self) -> None:
        """Create a service with no recipes and no users."""
        # recipe ID -> its versions, oldest first. The last one is current.
        self._versions: dict[str, list[_Version]] = {}
        # lower-cased CURRENT name -> recipe ID. Old names are not kept here.
        self._id_by_name: dict[str, str] = {}
        self._usernames: dict[str, str] = {}

    # ----- Level 1 -----

    def add_recipe(self, recipe_id: str, name: str, ingredients: list[str]) -> bool:
        """Create a recipe. Return False when the ID or the name is taken."""
        if recipe_id in self._versions:
            return False
        return self._append(recipe_id, _make_version(name, ingredients))

    def get_recipe(self, recipe_id: str) -> dict[str, Any] | None:
        """Return the current {"id", "name", "ingredients"}, or None when missing."""
        if recipe_id not in self._versions:
            return None
        return self._as_dict(recipe_id)

    def update_recipe(self, recipe_id: str, name: str, ingredients: list[str]) -> bool:
        """Replace the name and the ingredients.

        Return False when the recipe is missing or a different recipe has the name.
        """
        if recipe_id not in self._versions:
            return False
        return self._append(recipe_id, _make_version(name, ingredients))

    def delete_recipe(self, recipe_id: str) -> bool:
        """Remove a recipe and its history. Return False when it is missing."""
        versions = self._versions.pop(recipe_id, None)
        if versions is None:
            return False
        del self._id_by_name[versions[-1].lowered_name]
        self._after_delete(recipe_id)
        return True

    def _after_delete(self, recipe_id: str) -> None:
        """Hook for a subclass that keeps more data about a recipe."""

    # ----- Level 2 -----

    def search_recipes(self, query: str) -> list[dict[str, Any]]:
        """Return recipes whose current name contains query, ignoring case.

        The order is ingredient count ascending, then recipe ID ascending.
        """
        lowered_query = query.lower()
        return self._sorted_dicts(
            recipe_id
            for recipe_id, versions in self._versions.items()
            if lowered_query in versions[-1].lowered_name
        )

    def get_all_recipes(self) -> list[dict[str, Any]]:
        """Return every recipe in the same order as search_recipes."""
        return self._sorted_dicts(self._versions)

    # ----- Level 3 -----

    def add_user(self, user_id: str, username: str) -> bool:
        """Register a user. Return False when the user ID is taken."""
        if user_id in self._usernames:
            return False
        self._usernames[user_id] = username
        return True

    def edit_recipe(
        self, user_id: str, recipe_id: str, name: str, ingredients: list[str]
    ) -> bool:
        """Replace a recipe on behalf of a user.

        Return False when the user or the recipe is missing, when the user may not
        edit it, or when a different recipe has the name.
        """
        if not self._can_edit(user_id, recipe_id):
            return False
        return self._append(recipe_id, _make_version(name, ingredients))

    # ----- Level 4 -----

    def get_recipe_history(self, recipe_id: str) -> list[dict[str, Any]] | None:
        """Return every {"version", "name", "ingredients"}, oldest first.

        Return None when the recipe is missing. The first version is number 1.
        """
        versions = self._versions.get(recipe_id)
        if versions is None:
            return None
        return [
            {"version": number, "name": v.name, "ingredients": list(v.ingredients)}
            for number, v in enumerate(versions, start=1)
        ]

    def rollback_recipe(self, user_id: str, recipe_id: str, version: int) -> bool:
        """Make a copy of an old version the newest version. Keep all history.

        Return False when the user or the recipe is missing, when the user may not
        edit it, when the version does not exist, or when a different recipe now has
        the old name. Raise ValueError when version is not an integer.
        """
        if isinstance(version, bool) or not isinstance(version, int):
            raise ValueError("version must be an integer")
        if not self._can_edit(user_id, recipe_id):
            return False
        versions = self._versions[recipe_id]
        # Without the lower bound, version 0 would read index -1, the newest one.
        if not 1 <= version <= len(versions):
            return False
        return self._append(recipe_id, versions[version - 1])

    # ----- Shared helpers -----

    def _can_edit(self, user_id: str, recipe_id: str) -> bool:
        return user_id in self._usernames and recipe_id in self._versions

    def _append(self, recipe_id: str, new: _Version) -> bool:
        """The only place that saves a version. The check runs before any write."""
        if self._id_by_name.get(new.lowered_name, recipe_id) != recipe_id:
            return False  # a different current recipe has this name
        versions = self._versions.setdefault(recipe_id, [])
        if versions:
            del self._id_by_name[versions[-1].lowered_name]
        self._id_by_name[new.lowered_name] = recipe_id
        versions.append(new)
        return True

    def _as_dict(self, recipe_id: str) -> dict[str, Any]:
        current = self._versions[recipe_id][-1]
        return {
            "id": recipe_id,
            "name": current.name,
            "ingredients": list(current.ingredients),  # callers get their own list
        }

    def _sorted_dicts(self, recipe_ids: Any) -> list[dict[str, Any]]:
        ordered = sorted(
            recipe_ids,
            key=lambda rid: (len(self._versions[rid][-1].ingredients), _id_sort_key(rid)),
        )
        return [self._as_dict(recipe_id) for recipe_id in ordered]


def _make_version(name: str, ingredients: list[str]) -> _Version:
    return _Version(name, name.lower(), tuple(ingredients))


class OwnedRecipeManager(RecipeManager):
    """RecipeManager in which an owned recipe needs permission to change (V1)."""

    def __init__(self) -> None:
        """Create a service with no recipes, no users and no permissions."""
        super().__init__()
        self._owner: dict[str, str] = {}
        self._editors: dict[str, set[str]] = {}

    def add_owned_recipe(
        self, user_id: str, recipe_id: str, name: str, ingredients: list[str]
    ) -> bool:
        """Create a recipe that the user owns.

        Return False when the user is missing, or when the ID or the name is taken.
        """
        if user_id not in self._usernames:
            return False
        if not self.add_recipe(recipe_id, name, ingredients):
            return False
        self._owner[recipe_id] = user_id
        self._editors[recipe_id] = set()
        return True

    def grant_edit(self, owner_id: str, recipe_id: str, user_id: str) -> bool:
        """Let a user edit a recipe.

        Return False when owner_id does not own the recipe, when user_id is missing,
        or when user_id may already edit it.
        """
        if recipe_id not in self._owner or self._owner[recipe_id] != owner_id:
            return False
        if user_id not in self._usernames or self._can_edit(user_id, recipe_id):
            return False
        self._editors[recipe_id].add(user_id)
        return True

    def revoke_edit(self, owner_id: str, recipe_id: str, user_id: str) -> bool:
        """Take back a grant.

        Return False when owner_id does not own the recipe or user_id has no grant.
        """
        if recipe_id not in self._owner or self._owner[recipe_id] != owner_id:
            return False
        if user_id not in self._editors[recipe_id]:
            return False
        self._editors[recipe_id].remove(user_id)
        return True

    def _after_delete(self, recipe_id: str) -> None:
        self._owner.pop(recipe_id, None)
        self._editors.pop(recipe_id, None)

    def _can_edit(self, user_id: str, recipe_id: str) -> bool:
        if not super()._can_edit(user_id, recipe_id):
            return False
        if recipe_id not in self._owner:
            return True  # a recipe from add_recipe has no owner, so it stays open
        return user_id == self._owner[recipe_id] or user_id in self._editors[recipe_id]


class ChefRecipeManager:
    """Recipes with chefs, ratings and meal orders (V2, practice rules)."""

    def __init__(self, chef_order: str = "count") -> None:
        """Create an empty service.

        chef_order is "count" (most ratings first, then higher average) or
        "average" (higher average first, then most ratings). Raise ValueError for
        any other value.
        """
        if chef_order not in ("count", "average"):
            raise ValueError(f"unknown chef_order: {chef_order!r}")
        self._chef_order = chef_order
        self._chef_by_recipe: dict[str, str] = {}
        self._ratings: dict[str, dict[str, int]] = {}  # recipe -> user -> rating
        self._chef_totals: dict[str, list[int]] = {}  # chef -> [count, sum]
        self._orders: list[tuple[str, str]] = []  # (user, recipe), oldest first

    def create_recipe(self, recipe_id: str, chef_id: str, name: str) -> bool:
        """Create a recipe by a chef. Return False when the recipe ID is taken."""
        # The practice rules never read the name back, so it is not stored.
        if recipe_id in self._chef_by_recipe:
            return False
        self._chef_by_recipe[recipe_id] = chef_id
        self._ratings[recipe_id] = {}
        self._chef_totals.setdefault(chef_id, [0, 0])
        return True

    def rate_recipe(self, user_id: str, recipe_id: str, rating: int) -> bool:
        """Set the user's rating of a recipe, replacing an earlier one.

        Return False when the recipe is missing. Raise ValueError when rating is not
        an integer from 1 to 5.
        """
        if isinstance(rating, bool) or not isinstance(rating, int) or not 1 <= rating <= 5:
            raise ValueError("rating must be an integer from 1 to 5")
        if recipe_id not in self._chef_by_recipe:
            return False
        ratings = self._ratings[recipe_id]
        totals = self._chef_totals[self._chef_by_recipe[recipe_id]]
        if user_id not in ratings:
            totals[0] += 1
        totals[1] += rating - ratings.get(user_id, 0)
        ratings[user_id] = rating
        return True

    def get_recipe_rate(self, recipe_id: str) -> float | None:
        """Return the average rating, or None when missing or not yet rated."""
        ratings = self._ratings.get(recipe_id)
        if not ratings:
            return None
        return sum(ratings.values()) / len(ratings)

    def rank_chefs(self) -> list[str]:
        """Return the chefs that have a rating, best first.

        Chefs that are equal on both measures are ordered by chef ID ascending.
        """

        def key(chef_id: str) -> tuple[Any, Any, str]:
            count, total = self._chef_totals[chef_id]
            average = Fraction(total, count)  # exact, so ties are real ties
            if self._chef_order == "count":
                return (-count, -average, chef_id)
            return (-average, -count, chef_id)

        return sorted((c for c, (n, _) in self._chef_totals.items() if n), key=key)

    def get_most_rated_chef(self) -> str | None:
        """Return the first chef of rank_chefs, or None when nobody has a rating."""
        ranking = self.rank_chefs()
        return ranking[0] if ranking else None

    def order_meal(self, user_id: str, recipe_id: str) -> str | None:
        """Record an order and return "order1", "order2", and so on.

        Return None when the recipe is missing. A failed call uses up no number.
        """
        if recipe_id not in self._chef_by_recipe:
            return None
        self._orders.append((user_id, recipe_id))
        return f"order{len(self._orders)}"

    def get_user_orders(self, user_id: str) -> list[str]:
        """Return the recipe IDs that the user ordered, oldest first."""
        return [recipe_id for user, recipe_id in self._orders if user == user_id]
