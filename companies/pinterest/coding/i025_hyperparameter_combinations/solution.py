"""Every configuration of a hyperparameter grid."""

from collections.abc import Iterator, Sequence
from typing import Any

Configuration = dict[str, Any]

# Largest number of names that append_combinations accepts.
MAX_APPEND_NAMES = 500


def _checked_grid(parameters: dict[str, Sequence[Any]]) -> tuple[list[str], list[list[Any]]]:
    """Validate the input and return private copies of the names and value lists."""
    if not isinstance(parameters, dict):
        raise ValueError("parameters must be a dictionary")
    names: list[str] = []
    value_lists: list[list[Any]] = []
    for name, values in parameters.items():
        if not isinstance(name, str):
            raise ValueError(f"name {name!r} must be a string")
        # A bare string is a sequence too, so only lists and tuples are allowed.
        if not isinstance(values, (list, tuple)):
            raise ValueError(f"values of {name!r} must be a list or a tuple")
        names.append(name)
        value_lists.append(list(values))
    return names, value_lists


def generate_combinations(parameters: dict[str, Sequence[Any]]) -> list[Configuration]:
    """Return a list of every configuration, with one value for each name.

    Names keep the input order, and the value of the last name changes fastest.
    An empty dictionary gives [{}]. An empty value list gives [].
    Raise ValueError when the input is not a dictionary from strings to lists or tuples.
    """
    return list(iter_combinations(parameters))


def count_combinations(parameters: dict[str, Sequence[Any]]) -> int:
    """Return how many configurations exist, without building them.

    Raise ValueError for the same bad inputs as generate_combinations.
    """
    _, value_lists = _checked_grid(parameters)
    total = 1
    for values in value_lists:
        total *= len(values)
    return total


def iter_combinations(parameters: dict[str, Sequence[Any]]) -> Iterator[Configuration]:
    """Return an iterator over the configurations, in the order of generate_combinations.

    Each item is a new dictionary. Bad input raises ValueError at the call, before
    the first read. Edits to the input after the call do not change the output.
    """
    # This outer function is not a generator, so the check runs right away.
    names, value_lists = _checked_grid(parameters)
    return _walk(names, value_lists)


def _walk(names: list[str], value_lists: list[list[Any]]) -> Iterator[Configuration]:
    """Step through the grid like an odometer whose last wheel turns fastest."""
    if any(not values for values in value_lists):
        return
    wheel = [0] * len(names)
    current = {name: values[0] for name, values in zip(names, value_lists)}
    while True:
        yield dict(current)  # A copy, because current changes below.
        position = len(names) - 1
        # Wheels that sit on their last value roll over to the first one.
        while position >= 0 and wheel[position] == len(value_lists[position]) - 1:
            wheel[position] = 0
            current[names[position]] = value_lists[position][0]
            position -= 1
        if position < 0:
            return  # Every wheel rolled over, so the grid is finished.
        wheel[position] += 1
        current[names[position]] = value_lists[position][wheel[position]]


def append_combinations(
    parameters: dict[str, Sequence[Any]],
    name_order: Sequence[str],
    results: list[Configuration],
) -> None:
    """Add every configuration to the end of results and return None.

    name_order holds every name exactly once and sets the order of the names. The
    value of its last name changes fastest. Items already in results stay in place.
    Raise ValueError, and leave results unchanged, for bad parameters, for a wrong
    name_order, or for more than MAX_APPEND_NAMES names.
    """
    names, value_lists = _checked_grid(parameters)
    if len(names) > MAX_APPEND_NAMES:
        raise ValueError(f"at most {MAX_APPEND_NAMES} names are supported")
    # A set has no order, and a string would be read letter by letter.
    if not isinstance(name_order, (list, tuple)):
        raise ValueError("name_order must be a list or a tuple")
    values_of = dict(zip(names, value_lists))
    order = list(name_order)
    if len(order) != len(names) or any(
        not isinstance(name, str) or name not in values_of for name in order
    ) or len(set(order)) != len(order):
        raise ValueError("name_order must hold every name exactly once")
    # Without this check, a late empty list costs a walk over every prefix.
    if any(not values for values in value_lists):
        return

    current: Configuration = {}

    def fill(depth: int) -> None:
        if depth == len(order):
            results.append(dict(current))
            return
        name = order[depth]
        for value in values_of[name]:
            current[name] = value  # Overwriting undoes the previous choice.
            fill(depth + 1)

    fill(0)


def combination_at(parameters: dict[str, Sequence[Any]], index: int) -> Configuration:
    """Return the configuration at the given position, counting from 0.

    The order is the order of generate_combinations. Raise ValueError when index is
    not a plain integer, is negative, or is not below count_combinations(parameters).
    """
    names, value_lists = _checked_grid(parameters)
    if isinstance(index, bool) or not isinstance(index, int):
        raise ValueError("index must be an integer")
    total = 1
    for values in value_lists:
        total *= len(values)
    if not 0 <= index < total:
        raise ValueError(f"index must be from 0 to {total - 1}" if total else "the grid is empty")
    picks: list[Any] = [None] * len(names)
    # Read the index as a number whose digits use a different base for each name.
    for position in range(len(names) - 1, -1, -1):
        index, digit = divmod(index, len(value_lists[position]))
        picks[position] = value_lists[position][digit]
    return dict(zip(names, picks))
