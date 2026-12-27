"""Food ratings: the base class, a JSON runner and a catalog whose menu can change."""
from __future__ import annotations

import heapq
import json
from collections.abc import Sequence
from typing import Any

MIN_RATING = 1
MAX_RATING = 10**8


def _check_name(label: str, name: object) -> None:
    if not isinstance(name, str) or not name:
        raise ValueError(f"{label} must be a non-empty string, got {name!r}")


def _check_rating(rating: object) -> None:
    # bool is a subclass of int, so it needs its own check.
    if isinstance(rating, bool) or not isinstance(rating, int):
        raise ValueError(f"rating must be an integer, got {rating!r}")
    if not MIN_RATING <= rating <= MAX_RATING:
        raise ValueError(f"rating {rating} is outside {MIN_RATING}..{MAX_RATING}")


def _check_lengths(foods: Sequence[str], cuisines: Sequence[str], ratings: Sequence[int]) -> None:
    if not len(foods) == len(cuisines) == len(ratings):
        raise ValueError("foods, cuisines and ratings must have equal lengths")


class FoodRatings:
    """Current ratings for a fixed set of foods, each in one cuisine."""

    def __init__(self, foods: Sequence[str], cuisines: Sequence[str], ratings: Sequence[int]) -> None:
        """Store foods[i] with cuisines[i] and ratings[i].

        Raise ValueError for unequal lengths, a repeated food, an empty name or a bad rating.
        """
        _check_lengths(foods, cuisines, ratings)
        # The two maps are the truth. A heap entry is only a claim to check against them.
        self._cuisine_of: dict[str, str] = {}
        self._rating_of: dict[str, int] = {}
        self._heaps: dict[str, list[tuple[int, str]]] = {}
        for food, cuisine, rating in zip(foods, cuisines, ratings):
            _check_name("food", food)
            _check_name("cuisine", cuisine)
            _check_rating(rating)
            if food in self._cuisine_of:
                raise ValueError(f"food {food!r} appears twice")
            self._cuisine_of[food] = cuisine
            self._rating_of[food] = rating
            # Negated rating: the smallest tuple has the top rating, then the smallest name.
            self._heaps.setdefault(cuisine, []).append((-rating, food))
        for heap in self._heaps.values():
            heapq.heapify(heap)  # linear, cheaper than n pushes

    def changeRating(self, food: str, newRating: int) -> None:
        """Replace the rating of food. Raise ValueError for an unknown food or a bad rating."""
        _check_name("food", food)
        _check_rating(newRating)
        if food not in self._rating_of:
            raise ValueError(f"unknown food {food!r}")
        if self._rating_of[food] == newRating:
            return  # the entry already in the heap is still right
        self._rating_of[food] = newRating
        # The old entry stays behind. highestRated drops it if it ever reaches the top.
        heapq.heappush(self._heaps[self._cuisine_of[food]], (-newRating, food))

    def highestRated(self, cuisine: str) -> str:
        """Return the top-rated food of cuisine, and the smallest name among equal ratings.

        Raise ValueError for a cuisine with no food.
        """
        _check_name("cuisine", cuisine)
        if cuisine not in self._heaps:
            raise ValueError(f"unknown cuisine {cuisine!r}")
        heap = self._heaps[cuisine]
        # Each food keeps one entry with its current rating, so the heap never runs empty here.
        while -heap[0][0] != self._rating_of[heap[0][1]]:
            heapq.heappop(heap)
        return heap[0][1]


def run_operations(
    foods: Sequence[str],
    cuisines: Sequence[str],
    ratings: Sequence[int],
    operations: Sequence[Sequence[Any]],
) -> list[str]:
    """Return the results of all highestRated operations in order.

    An operation is ["changeRating", food, newRating] or ["highestRated", cuisine].
    Raise ValueError for any other shape.
    """
    system = FoodRatings(foods, cuisines, ratings)
    results: list[str] = []
    for operation in operations:
        if not isinstance(operation, (list, tuple)):
            raise ValueError(f"bad operation {operation!r}")
        if len(operation) == 3 and operation[0] == "changeRating":
            system.changeRating(operation[1], operation[2])
        elif len(operation) == 2 and operation[0] == "highestRated":
            results.append(system.highestRated(operation[1]))
        else:
            raise ValueError(f"bad operation {operation!r}")
    return results


def run_json(text: str) -> str:
    """Return a JSON array of the highestRated results for one JSON test case.

    The input object has the keys foods, cuisines, ratings and operations, each an array.
    Raise ValueError for malformed input.
    """
    try:
        case = json.loads(text)  # JSONDecodeError is a ValueError
    except RecursionError:
        raise ValueError("the JSON text is nested too deeply") from None
    if not isinstance(case, dict):
        raise ValueError("the input must be a JSON object")
    fields = []
    for key in ("foods", "cuisines", "ratings", "operations"):
        if not isinstance(case.get(key), list):
            raise ValueError(f"{key} must be present and must be an array")
        fields.append(case[key])
    return json.dumps(run_operations(*fields))


class FoodCatalog:
    """Food ratings where foods can also be added and removed."""

    def __init__(
        self,
        foods: Sequence[str] = (),
        cuisines: Sequence[str] = (),
        ratings: Sequence[int] = (),
    ) -> None:
        """Store foods[i] with cuisines[i] and ratings[i], under the same rules as FoodRatings."""
        _check_lengths(foods, cuisines, ratings)
        self._info: dict[str, tuple[str, int]] = {}  # food -> (cuisine, rating)
        self._heaps: dict[str, list[tuple[int, str]]] = {}
        self._food_count: dict[str, int] = {}  # cuisine -> foods it has now
        for food, cuisine, rating in zip(foods, cuisines, ratings):
            self.addFood(food, cuisine, rating)

    def addFood(self, food: str, cuisine: str, rating: int) -> None:
        """Add a new food. Raise ValueError if it is already present or an argument is bad."""
        _check_name("food", food)
        _check_name("cuisine", cuisine)
        _check_rating(rating)
        if food in self._info:
            raise ValueError(f"food {food!r} is already present")
        self._info[food] = (cuisine, rating)
        self._food_count[cuisine] = self._food_count.get(cuisine, 0) + 1
        self._push(cuisine, food, rating)

    def removeFood(self, food: str) -> None:
        """Remove a food. Raise ValueError if it is not present."""
        cuisine, _ = self._lookup(food)
        del self._info[food]
        self._food_count[cuisine] -= 1
        if self._food_count[cuisine] == 0:
            del self._food_count[cuisine]
            del self._heaps[cuisine]
        else:
            self._compact_if_large(cuisine)

    def changeRating(self, food: str, newRating: int) -> None:
        """Replace the rating of food. Raise ValueError for an unknown food or a bad rating."""
        cuisine, old_rating = self._lookup(food)
        _check_rating(newRating)
        if newRating != old_rating:
            self._info[food] = (cuisine, newRating)
            self._push(cuisine, food, newRating)

    def highestRated(self, cuisine: str) -> str:
        """Return the top-rated food of cuisine, and the smallest name among equal ratings.

        Raise ValueError for a cuisine that has no food now.
        """
        return self.topRated(cuisine, 1)[0]

    def topRated(self, cuisine: str, k: int) -> list[str]:
        """Return up to k foods of cuisine, by falling rating and then by rising name.

        Return every food when k is larger than the cuisine.
        Raise ValueError for a cuisine that has no food now, or unless k is an integer of at least 1.
        """
        _check_name("cuisine", cuisine)
        if isinstance(k, bool) or not isinstance(k, int) or k < 1:
            raise ValueError(f"k must be an integer of at least 1, got {k!r}")
        if cuisine not in self._food_count:
            raise ValueError(f"no food in cuisine {cuisine!r}")
        heap = self._heaps[cuisine]
        wanted = min(k, self._food_count[cuisine])
        picked: list[tuple[int, str]] = []
        while len(picked) < wanted:
            entry = heapq.heappop(heap)
            # A rating that returns to an old value leaves two equal entries.
            # Equal entries come out next to each other, so one comparison finds them.
            if self._is_current(cuisine, entry) and (not picked or picked[-1] != entry):
                picked.append(entry)
        for entry in picked:
            heapq.heappush(heap, entry)
        return [food for _, food in picked]

    def recordCount(self) -> int:
        """Return the number of rating records kept for queries.

        The count must stay at most twice the number of foods present after every call.
        """
        return sum(len(heap) for heap in self._heaps.values())

    def _lookup(self, food: str) -> tuple[str, int]:
        _check_name("food", food)
        if food not in self._info:
            raise ValueError(f"unknown food {food!r}")
        return self._info[food]

    def _is_current(self, cuisine: str, entry: tuple[int, str]) -> bool:
        # The cuisine matters: a food can be removed and added again under another one.
        return self._info.get(entry[1]) == (cuisine, -entry[0])

    def _push(self, cuisine: str, food: str, rating: int) -> None:
        heapq.heappush(self._heaps.setdefault(cuisine, []), (-rating, food))
        self._compact_if_large(cuisine)

    def _compact_if_large(self, cuisine: str) -> None:
        """Rebuild a heap once more than half of it is out of date."""
        heap = self._heaps[cuisine]
        if len(heap) > 2 * self._food_count[cuisine]:
            fresh = list({entry for entry in heap if self._is_current(cuisine, entry)})
            heapq.heapify(fresh)
            self._heaps[cuisine] = fresh
