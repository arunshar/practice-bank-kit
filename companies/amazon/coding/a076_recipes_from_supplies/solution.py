"""a076: Find all recipes that can be made from supplies."""

from __future__ import annotations

import json
import reprlib
from collections import defaultdict, deque
from typing import Sequence


def _check_names(names: Sequence[str], what: str) -> None:
    """Raise ValueError unless names is a list or tuple of distinct, non-empty strings."""
    # A plain string would be read letter by letter, so it is rejected here.
    if not isinstance(names, (list, tuple)):
        raise ValueError(f"{what} must be a list or tuple of names")
    seen: set[str] = set()
    for name in names:
        if not isinstance(name, str) or not name:
            raise ValueError(f"{what} holds a value that is not a name: {reprlib.repr(name)}")
        if name in seen:
            raise ValueError(f"{what} repeats {name!r}")
        seen.add(name)


def _check_recipes(recipes: Sequence[str], ingredients: Sequence[Sequence[str]]) -> None:
    """Raise ValueError when the recipe data breaks a promise of the problem."""
    _check_names(recipes, "recipes")
    if not isinstance(ingredients, (list, tuple)):
        raise ValueError("ingredients must be a list or tuple of lists")
    if len(ingredients) != len(recipes):
        raise ValueError("recipes and ingredients must have the same length")
    for name, items in zip(recipes, ingredients):
        _check_names(items, f"the ingredient list of {name!r}")


def _check_all(
    recipes: Sequence[str],
    ingredients: Sequence[Sequence[str]],
    supplies: Sequence[str],
) -> None:
    """Raise ValueError when any of the three inputs breaks a promise."""
    _check_recipes(recipes, ingredients)
    _check_names(supplies, "supplies")
    overlap = set(recipes).intersection(supplies)
    if overlap:
        raise ValueError(f"names are both recipe and supply: {sorted(overlap)}")


def _users_of_items(ingredients: Sequence[Sequence[str]]) -> dict[str, list[int]]:
    """Map each item to the indices of the recipes that need it."""
    users: dict[str, list[int]] = defaultdict(list)
    for index, items in enumerate(ingredients):
        for item in items:
            users[item].append(index)
    return users


def find_all_recipes(
    recipes: Sequence[str],
    ingredients: Sequence[Sequence[str]],
    supplies: Sequence[str],
) -> list[str]:
    """Return the names of all dishes that can be made, in the order of recipes.

    ingredients[i] lists everything that recipes[i] needs. A finished dish can
    serve as an item for other recipes, and nothing runs out.
    Raise ValueError when the input breaks a rule in the Assumptions list.
    """
    _check_all(recipes, ingredients, supplies)
    users = _users_of_items(ingredients)
    missing = [len(items) for items in ingredients]

    # The queue holds items that we have but whose users were not told yet.
    # Each item enters it at most once.
    queue = deque(supplies)
    queue.extend(name for name, count in zip(recipes, missing) if count == 0)
    while queue:
        item = queue.popleft()
        for index in users.get(item, ()):
            missing[index] -= 1
            if missing[index] == 0:
                queue.append(recipes[index])

    return [name for name, count in zip(recipes, missing) if count == 0]


def solve_json_line(line: str) -> str:
    """Return the answer for one JSON line as a JSON array without spaces.

    The line holds an object with the keys recipes, ingredients and supplies.
    Raise ValueError when the text is not such an object.
    """
    try:
        data = json.loads(line)  # JSONDecodeError is a kind of ValueError.
    except RecursionError:
        raise ValueError("the JSON text is nested too deeply") from None
    if not isinstance(data, dict):
        raise ValueError("the input must be a JSON object")
    for key in ("recipes", "ingredients", "supplies"):
        if key not in data:
            raise ValueError(f"the input lacks the key {key!r}")
    answer = find_all_recipes(data["recipes"], data["ingredients"], data["supplies"])
    return json.dumps(answer, separators=(",", ":"))


def preparation_stages(
    recipes: Sequence[str],
    ingredients: Sequence[Sequence[str]],
    supplies: Sequence[str],
) -> list[list[str]]:
    """Return the dishes that can be made, grouped by the earliest possible stage.

    Stage 1 needs only supplies. Every later stage holds the dishes that become
    possible only after the stage before it. Each stage follows the order of
    recipes. Dishes that cannot be made are left out.
    Raise ValueError when the input breaks a rule in the Assumptions list.
    """
    _check_all(recipes, ingredients, supplies)
    users = _users_of_items(ingredients)
    missing = [len(items) for items in ingredients]
    stage_of: list[int | None] = [1 if count == 0 else None for count in missing]

    # Supplies are ready at stage 0. A dish that needs nothing is ready at 1.
    queue = deque((item, 0) for item in supplies)
    queue.extend((name, 1) for name, stage in zip(recipes, stage_of) if stage)
    while queue:
        item, stage = queue.popleft()
        for index in users.get(item, ()):
            missing[index] -= 1
            if missing[index] == 0:
                # Items leave the queue in stage order, so this last item is
                # also the latest one that the dish waited for.
                stage_of[index] = stage + 1
                queue.append((recipes[index], stage + 1))

    last = max((stage for stage in stage_of if stage), default=0)
    stages: list[list[str]] = [[] for _ in range(last)]
    for name, stage in zip(recipes, stage_of):  # This keeps the input order.
        if stage:
            stages[stage - 1].append(name)
    return stages


def blocked_recipes(
    recipes: Sequence[str],
    ingredients: Sequence[Sequence[str]],
    supplies: Sequence[str],
) -> dict[str, list[str]]:
    """Return each dish that cannot be made with the items it never gets.

    The dictionary follows the order of recipes. Each value holds items from
    that dish's own list, in the order of that list.
    Raise ValueError when the input breaks a rule in the Assumptions list.
    """
    made = set(find_all_recipes(recipes, ingredients, supplies))
    have = made.union(supplies)
    return {
        name: [item for item in items if item not in have]
        for name, items in zip(recipes, ingredients)
        if name not in made
    }


class RecipeBook:
    """A fixed set of recipes whose supplies arrive one at a time."""

    def __init__(self, recipes: Sequence[str], ingredients: Sequence[Sequence[str]]) -> None:
        """Store the recipes, and start with no supplies.

        Raise ValueError when the recipes break a rule in the Assumptions list.
        """
        _check_recipes(recipes, ingredients)
        self._recipes = list(recipes)
        self._names = set(recipes)
        self._users = _users_of_items(ingredients)
        self._missing = [len(items) for items in ingredients]
        self._supplies: set[str] = set()
        # Dishes that need nothing are ready before any supply arrives.
        self._spread([n for n, count in zip(recipes, self._missing) if count == 0])

    def add_supply(self, item: str) -> list[str]:
        """Add one supply, and return the dishes that it has just made possible.

        The result follows the order of recipes. Adding the same supply again
        returns an empty list. Raise ValueError, and change nothing, when item
        is not a non-empty string or is the name of a recipe.
        """
        if not isinstance(item, str) or not item:
            raise ValueError(f"not a supply name: {reprlib.repr(item)}")
        if item in self._names:
            raise ValueError(f"{item!r} is a recipe, so it cannot be a supply")
        if item in self._supplies:
            return []
        self._supplies.add(item)
        return [self._recipes[index] for index in sorted(self._spread([item]))]

    def makeable(self) -> list[str]:
        """Return all dishes that can be made now, in the order of recipes."""
        return [n for n, count in zip(self._recipes, self._missing) if count == 0]

    def _spread(self, new_items: list[str]) -> list[int]:
        """Tell every user of the new items, and return the newly ready indices."""
        ready: list[int] = []
        queue = deque(new_items)
        while queue:
            for index in self._users.get(queue.popleft(), ()):
                self._missing[index] -= 1
                if self._missing[index] == 0:
                    ready.append(index)
                    queue.append(self._recipes[index])
        return ready


if __name__ == "__main__":
    import sys

    print(solve_json_line(sys.stdin.readline()))
