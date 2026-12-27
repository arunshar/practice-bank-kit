"""f049: Recipe as a contiguous ingredient run."""

from __future__ import annotations

from collections import deque
from collections.abc import Sequence
from concurrent.futures import ThreadPoolExecutor

__all__ = [
    "match_recipes",
    "RecipeStream",
    "match_recipes_tight_memory",
    "match_recipes_tight_memory_fast",
    "match_recipes_with_workers",
    "first_positions",
    "match_recipes_with_gaps",
]


# ---------------------------------------------------------------- validation


def _check_names(names: Sequence[str], label: str) -> None:
    """Raise ValueError unless names is a sequence of strings."""
    # A bare string is a sequence of characters, which is a common silent bug.
    if isinstance(names, (str, bytes)) or not isinstance(names, Sequence):
        raise ValueError(f"{label} must be a sequence of strings")
    for name in names:
        if not isinstance(name, str):
            raise ValueError(f"{label} must hold only strings")


def _check_recipes(recipes: Sequence[Sequence[str]]) -> None:
    if isinstance(recipes, (str, bytes)) or not isinstance(recipes, Sequence):
        raise ValueError("recipes must be a sequence of recipes")
    for recipe in recipes:
        _check_names(recipe, "each recipe")


# ------------------------------------------- all recipes at once, one pass


def match_recipes(
    ingredients: Sequence[str], recipes: Sequence[Sequence[str]]
) -> list[bool]:
    """Say for each recipe whether it is a contiguous run of ingredients.

    Return one bool per recipe, in input order. An empty recipe gives True.
    Raise ValueError when an argument is not a sequence of the right shape or
    when a name is not a string.
    """
    _check_names(ingredients, "ingredients")
    stream = RecipeStream(recipes)
    missing = stream.results().count(False)
    for name in ingredients:
        if missing == 0:
            break
        missing -= len(stream.feed(name))
    return stream.results()


class RecipeStream:
    """Checks a fixed list of recipes against ingredients that arrive one by one.

    recipes is a sequence of recipes, and each recipe is a sequence of strings.
    Raise ValueError for a wrong type.
    """

    def __init__(self, recipes: Sequence[Sequence[str]]) -> None:
        _check_recipes(recipes)
        # Node 0 is the root. A node stands for one prefix of some recipe.
        self._children: list[dict[str, int]] = [{}]
        self._ends_here: list[list[int]] = [[]]
        self._found: list[bool] = [False] * len(recipes)
        for index, recipe in enumerate(recipes):
            if len(recipe) == 0:
                self._found[index] = True  # the empty run is present already
                continue
            node = 0
            for name in recipe:
                following = self._children[node].get(name)
                if following is None:
                    following = len(self._children)
                    self._children[node][name] = following
                    self._children.append({})
                    self._ends_here.append([])
                node = following
            self._ends_here[node].append(index)
        self._link_nodes()
        self._reported: list[bool] = [False] * len(self._children)
        self._state = 0

    def _link_nodes(self) -> None:
        """Set the fallback link and the nearest shorter recipe end per node."""
        size = len(self._children)
        self._fallback = [0] * size  # longest proper suffix that is a node
        self._shorter_end = [0] * size  # nearest recipe end on that chain, or 0
        queue = deque(self._children[0].values())
        while queue:  # breadth first, so shorter prefixes are linked first
            node = queue.popleft()
            fallback = self._fallback[node]
            self._shorter_end[node] = (
                fallback if self._ends_here[fallback] else self._shorter_end[fallback]
            )
            for name, child in self._children[node].items():
                self._fallback[child] = self._step(fallback, name)
                queue.append(child)

    def _step(self, node: int, name: str) -> int:
        """Return the node of the longest known prefix after reading name."""
        while node and name not in self._children[node]:
            node = self._fallback[node]
        return self._children[node].get(name, 0)

    def feed(self, ingredient: str) -> list[int]:
        """Take the next ingredient and report the recipes that it completes.

        Return the indices, in increasing order, of the recipes whose first
        contiguous run ends at this ingredient. A recipe is reported at most
        once, and an empty recipe is never reported here. Raise ValueError when
        ingredient is not a string, and leave the stream unchanged.
        """
        if not isinstance(ingredient, str):
            raise ValueError("ingredient must be a string")
        self._state = self._step(self._state, ingredient)
        fresh: list[int] = []
        node = self._state
        if not self._ends_here[node]:
            node = self._shorter_end[node]
        # Once a node is reported, every shorter end behind it was reported too.
        while node and not self._reported[node]:
            self._reported[node] = True
            for index in self._ends_here[node]:
                self._found[index] = True
                fresh.append(index)
            node = self._shorter_end[node]
        fresh.sort()
        return fresh

    def results(self) -> list[bool]:
        """Return one bool per recipe, in input order, for the ingredients so far.

        An entry is True when the recipe has already appeared as a contiguous
        run. The list is a new one on every call.
        """
        return list(self._found)


# ------------------------------------------------- one recipe at a time


def _border_table(recipe: Sequence[str]) -> list[int]:
    """table[i] = longest proper prefix of recipe[:i+1] that is also its suffix."""
    table = [0] * len(recipe)
    length = 0
    for i in range(1, len(recipe)):
        while length and recipe[i] != recipe[length]:
            length = table[length - 1]
        if recipe[i] == recipe[length]:
            length += 1
        table[i] = length
    return table


def _find_from(
    ingredients: Sequence[str],
    recipe: Sequence[str],
    table: list[int],
    low: int,
    high: int,
) -> int:
    """First start in [low, high) where recipe occurs, or -1."""
    size = len(recipe)
    if size == 0:
        return low
    matched = 0
    # A run that starts at high - 1 ends at high + size - 2.
    for i in range(low, min(len(ingredients), high + size - 1)):
        while matched and ingredients[i] != recipe[matched]:
            matched = table[matched - 1]
        if ingredients[i] == recipe[matched]:
            matched += 1
        if matched == size:
            return i - size + 1
    return -1


def first_positions(
    ingredients: Sequence[str], recipes: Sequence[Sequence[str]]
) -> list[int]:
    """Say for each recipe where its first contiguous run starts.

    Return one zero-based position per recipe, in input order, or -1 when the
    recipe has no run. An empty recipe gives 0. Raise ValueError as
    match_recipes does.
    """
    _check_names(ingredients, "ingredients")
    _check_recipes(recipes)
    return [
        _find_from(ingredients, recipe, _border_table(recipe), 0, len(ingredients))
        for recipe in recipes
    ]


def match_recipes_with_workers(
    ingredients: Sequence[str], recipes: Sequence[Sequence[str]], workers: int
) -> list[bool]:
    """Give the match_recipes answer with the ingredient list split over workers.

    workers is the largest number of parts, and each part goes to one thread.
    Raise ValueError as match_recipes does, and when workers is not an integer
    of 1 or more.
    """
    _check_names(ingredients, "ingredients")
    _check_recipes(recipes)
    if isinstance(workers, bool) or not isinstance(workers, int) or workers < 1:
        raise ValueError("workers must be an integer of 1 or more")
    tables = [_border_table(recipe) for recipe in recipes]
    size = len(ingredients)
    part = max(1, -(-size // workers))  # round up

    def check_part(low: int) -> list[bool]:
        # This part owns the runs that START in [low, high). It may read past
        # high, so a run that crosses a border is still seen.
        high = min(size, low + part)
        return [
            _find_from(ingredients, recipe, table, low, high) >= 0
            for recipe, table in zip(recipes, tables)
        ]

    answer = [len(recipe) == 0 for recipe in recipes]
    with ThreadPoolExecutor(max_workers=workers) as pool:
        # Only this thread writes to answer, so no lock is needed.
        for found in pool.map(check_part, range(0, size, part)):
            answer = [old or new for old, new in zip(answer, found)]
    return answer


# --------------------------------------------- fixed number of extra variables


def _occurs_simple(ingredients: Sequence[str], recipe: Sequence[str]) -> bool:
    size = len(recipe)
    for start in range(len(ingredients) - size + 1):
        matched = 0
        while matched < size and ingredients[start + matched] == recipe[matched]:
            matched += 1
        if matched == size:
            return True
    return False


def match_recipes_tight_memory(
    ingredients: Sequence[str], recipes: Sequence[Sequence[str]]
) -> list[bool]:
    """Give the match_recipes answer with a fixed number of extra variables.

    The returned list does not count as extra memory. Do not copy or slice the
    inputs. Raise ValueError as match_recipes does.
    """
    _check_names(ingredients, "ingredients")
    _check_recipes(recipes)
    return [_occurs_simple(ingredients, recipe) for recipe in recipes]


def _largest_suffix(recipe: Sequence[str], reverse: bool) -> tuple[int, int]:
    """Return (start, period) of the largest suffix, in normal or reverse order."""
    start, other, offset, period = 0, 1, 0, 1
    while other + offset < len(recipe):
        challenger = recipe[other + offset]
        current = recipe[start + offset]
        if challenger == current:
            if offset + 1 == period:
                other += period
                offset = 0
            else:
                offset += 1
        elif (challenger < current) != reverse:
            # The challenger is smaller, so the current suffix stays.
            other += offset + 1
            offset = 0
            period = other - start
        else:
            start = other
            other = start + 1
            offset = 0
            period = 1
    return start, period


def _occurs_two_way(ingredients: Sequence[str], recipe: Sequence[str]) -> bool:
    """Two-way matching (Crochemore and Perrin): linear time, fixed memory."""
    size = len(recipe)
    if size == 0:
        return True
    # Cut the recipe at the later of the two largest-suffix starts.
    cut, period = max(_largest_suffix(recipe, False), _largest_suffix(recipe, True))
    # Does the left part repeat one period later? Then the whole recipe has
    # this period. If not, a longer shift is safe.
    i = 0
    while i < cut and recipe[i] == recipe[i + period]:
        i += 1
    if i < cut:
        period = max(cut, size - cut) + 1
    start = 0
    while start + size <= len(ingredients):
        i = cut
        while i < size and recipe[i] == ingredients[start + i]:
            i += 1
        if i < size:  # mismatch in the right part
            start += i - cut + 1
            continue
        i = cut
        while i > 0 and recipe[i - 1] == ingredients[start + i - 1]:
            i -= 1
        if i == 0:
            return True
        # Textbook versions also remember a matched prefix after this shift.
        # That is needed to list every run, but not to find the first one.
        start += period
    return False


def match_recipes_tight_memory_fast(
    ingredients: Sequence[str], recipes: Sequence[Sequence[str]]
) -> list[bool]:
    """Meet the match_recipes_tight_memory contract with far fewer reads.

    For each recipe, the number of names read must stay within a constant
    multiple of the two lengths added together, on every input. Raise
    ValueError as match_recipes does.
    """
    _check_names(ingredients, "ingredients")
    _check_recipes(recipes)
    return [_occurs_two_way(ingredients, recipe) for recipe in recipes]


# ------------------------------------------------------------ gaps allowed


def match_recipes_with_gaps(
    ingredients: Sequence[str], recipes: Sequence[Sequence[str]]
) -> list[bool]:
    """Say for each recipe whether its names appear in order, gaps allowed.

    Each ingredient serves at most one name of the same recipe. Return one bool
    per recipe, in input order. An empty recipe gives True. Raise ValueError as
    match_recipes does.
    """
    _check_names(ingredients, "ingredients")
    _check_recipes(recipes)
    answer = [len(recipe) == 0 for recipe in recipes]
    # waiting[name] holds (recipe index, position) pairs that need name next.
    waiting: dict[str, list[tuple[int, int]]] = {}
    for index, recipe in enumerate(recipes):
        if len(recipe):
            waiting.setdefault(recipe[0], []).append((index, 0))
    for name in ingredients:
        # pop first, so a recipe that needs the same name again waits for the
        # next ingredient.
        for index, position in waiting.pop(name, ()):
            position += 1
            if position == len(recipes[index]):
                answer[index] = True
            else:
                needed = recipes[index][position]
                waiting.setdefault(needed, []).append((index, position))
    return answer
