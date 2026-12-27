"""Recipe manager: storage, search, listing, users, and three practice variants."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class _Recipe:
    """One stored recipe. It never changes, so an edit swaps in a new object."""

    recipe_id: str
    number: int  # the n in "recipe" + n
    name: str
    ingredients: tuple[str, ...]
    steps: tuple[str, ...]
    folded_ingredients: frozenset[str]  # for matching that ignores case

    def as_strings(self) -> list[str]:
        return [self.name, ",".join(self.ingredients), ",".join(self.steps)]


class RecipeManager:
    """An in-memory recipe service, Levels 1 to 3."""

    def __init__(self, id_order: str = "numeric", name_order: str = "exact") -> None:
        """Create an empty service.

        id_order is "numeric" (recipe2 before recipe10) or "string" (recipe10
        before recipe2). name_order is "exact" or "ignore_case". Raise
        ValueError for any other value.
        """
        if id_order not in ("numeric", "string"):
            raise ValueError(f"unknown id_order: {id_order!r}")
        if name_order not in ("exact", "ignore_case"):
            raise ValueError(f"unknown name_order: {name_order!r}")
        self._id_order = id_order
        self._name_order = name_order
        self._recipes_by_id: dict[str, _Recipe] = {}
        self._name_to_id: dict[str, str] = {}  # casefolded name -> recipe ID
        self._last_number = 0
        self._users: set[str] = set()

    # ----- Level 1 -----

    def add_recipe(
        self, name: str, ingredients: list[str], steps: list[str]
    ) -> str | None:
        """Store a recipe and return its ID, or None when the name is taken."""
        number = self._last_number + 1
        recipe_id = f"recipe{number}"
        if not self._save(recipe_id, number, name, ingredients, steps):
            return None
        self._last_number = number  # only a successful add uses up a number
        return recipe_id

    def get_recipe(self, recipe_id: str) -> list[str]:
        """Return [name, ingredients, steps] as strings, or [] when missing."""
        recipe = self._recipes_by_id.get(recipe_id)
        return recipe.as_strings() if recipe is not None else []

    def update_recipe(
        self, recipe_id: str, name: str, ingredients: list[str], steps: list[str]
    ) -> bool:
        """Replace a recipe. Return False when it is missing or the name is taken."""
        current = self._recipes_by_id.get(recipe_id)
        if current is None:
            return False
        return self._save(recipe_id, current.number, name, ingredients, steps)

    def delete_recipe(self, recipe_id: str) -> bool:
        """Remove a recipe. Return False when it is missing."""
        recipe = self._recipes_by_id.pop(recipe_id, None)
        if recipe is None:
            return False
        del self._name_to_id[recipe.name.casefold()]
        self._after_change(recipe, None)
        return True

    # ----- Level 2 -----

    def search_recipes_by_ingredient(self, ingredient: str) -> list[str]:
        """Return IDs of recipes with the ingredient, by ingredient count, then ID."""
        return self._ids_by_count(self._matching(ingredient.casefold()))

    def list_recipes(self, sort_by: str) -> list[str]:
        """Return all IDs by "ingredient_count" or by name, then ID.

        Any value other than "ingredient_count" means name order.
        """
        recipes = list(self._recipes_by_id.values())
        if sort_by == "ingredient_count":
            return self._ids_by_count(recipes)
        recipes.sort(key=lambda r: (self._name_key(r), self._id_key(r)))
        return [recipe.recipe_id for recipe in recipes]

    # ----- Level 3 -----

    def add_user(self, user_id: str) -> bool:
        """Register a user. Return False when the user already exists."""
        if user_id in self._users:
            return False
        self._users.add(user_id)
        return True

    def edit_recipe(
        self,
        user_id: str,
        recipe_id: str,
        new_name: str,
        new_ingredients: list[str],
        new_steps: list[str],
    ) -> bool:
        """Replace a recipe on behalf of a user.

        Return False when the user or recipe is missing or the name is taken.
        """
        if user_id not in self._users:
            return False
        return self.update_recipe(recipe_id, new_name, new_ingredients, new_steps)

    # ----- Shared helpers -----

    def _save(
        self,
        recipe_id: str,
        number: int,
        name: str,
        ingredients: list[str],
        steps: list[str],
    ) -> bool:
        """Write a new or changed recipe. All checks run before any write."""
        folded_name = name.casefold()
        if self._name_to_id.get(folded_name, recipe_id) != recipe_id:
            return False  # a different recipe has this name

        new = _Recipe(
            recipe_id,
            number,
            name,
            tuple(ingredients),
            tuple(steps),
            frozenset(item.casefold() for item in ingredients),
        )
        old = self._recipes_by_id.get(recipe_id)
        if old is not None:
            del self._name_to_id[old.name.casefold()]
        self._name_to_id[folded_name] = recipe_id
        self._recipes_by_id[recipe_id] = new
        self._after_change(old, new)
        return True

    def _after_change(self, old: _Recipe | None, new: _Recipe | None) -> None:
        """Hook for subclasses. old is None for an add, new is None for a delete."""

    def _matching(self, folded_ingredient: str) -> list[_Recipe]:
        return [
            recipe
            for recipe in self._recipes_by_id.values()
            if folded_ingredient in recipe.folded_ingredients
        ]

    def _ids_by_count(self, recipes: list[_Recipe]) -> list[str]:
        ordered = sorted(recipes, key=lambda r: (len(r.ingredients), self._id_key(r)))
        return [recipe.recipe_id for recipe in ordered]

    def _id_key(self, recipe: _Recipe) -> int | str:
        return recipe.number if self._id_order == "numeric" else recipe.recipe_id

    def _name_key(self, recipe: _Recipe) -> str:
        return recipe.name if self._name_order == "exact" else recipe.name.casefold()


class FrequentSearchRecipeManager(RecipeManager):
    """The same contract as RecipeManager, for stores with many searches."""

    def __init__(self, id_order: str = "numeric", name_order: str = "exact") -> None:
        """Create an empty service with the same options as RecipeManager."""
        super().__init__(id_order, name_order)
        self._ids_by_ingredient: dict[str, set[str]] = {}

    def _after_change(self, old: _Recipe | None, new: _Recipe | None) -> None:
        super()._after_change(old, new)
        if old is not None:
            for item in old.folded_ingredients:
                ids = self._ids_by_ingredient[item]
                ids.remove(old.recipe_id)
                if not ids:  # do not keep empty sets for unused ingredients
                    del self._ids_by_ingredient[item]
        if new is not None:
            for item in new.folded_ingredients:
                self._ids_by_ingredient.setdefault(item, set()).add(new.recipe_id)

    def _matching(self, folded_ingredient: str) -> list[_Recipe]:
        ids = self._ids_by_ingredient.get(folded_ingredient, ())
        return [self._recipes_by_id[recipe_id] for recipe_id in ids]


class VersionedRecipeManager(RecipeManager):
    """RecipeManager plus a version history. This is a practice Level 4."""

    def __init__(self, id_order: str = "numeric", name_order: str = "exact") -> None:
        """Create an empty service with the same options as RecipeManager."""
        super().__init__(id_order, name_order)
        self._history: dict[str, list[_Recipe]] = {}

    def version_count(self, recipe_id: str) -> int:
        """Return how many versions the recipe has, or 0 when it is missing."""
        return len(self._history.get(recipe_id, ()))

    def get_version(self, recipe_id: str, version: int) -> list[str]:
        """Return one version in the format of get_recipe, or [] when missing.

        Raise ValueError when version is not an integer or is below 1.
        """
        old = self._find_version(recipe_id, version)
        return old.as_strings() if old is not None else []

    def restore_version(self, user_id: str, recipe_id: str, version: int) -> bool:
        """Make an old version current again, as a new version.

        Return False when the user, recipe or version is missing, or when a
        different recipe now has the old name. Raise ValueError when version is
        not an integer or is below 1.
        """
        old = self._find_version(recipe_id, version)
        if old is None:
            return False
        return self.edit_recipe(
            user_id, recipe_id, old.name, list(old.ingredients), list(old.steps)
        )

    def _find_version(self, recipe_id: str, version: int) -> _Recipe | None:
        # Without this check, version 0 would read index -1, the newest version.
        if isinstance(version, bool) or not isinstance(version, int) or version < 1:
            raise ValueError("version must be an integer of at least 1")
        versions = self._history.get(recipe_id, [])
        return versions[version - 1] if version <= len(versions) else None

    def _after_change(self, old: _Recipe | None, new: _Recipe | None) -> None:
        super()._after_change(old, new)
        if new is not None:
            self._history.setdefault(new.recipe_id, []).append(new)
        elif old is not None:
            del self._history[old.recipe_id]
