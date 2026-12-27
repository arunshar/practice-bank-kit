"""m039: container with insert and uniform random removal."""

from __future__ import annotations

import random
from typing import Dict, Generic, Hashable, List, Optional, TypeVar

H = TypeVar("H", bound=Hashable)
T = TypeVar("T")

MAX_OPERATIONS = 200_000


class UniqueRandomContainer(Generic[H]):
    """Holds distinct elements and removes a uniformly random one on request.

    ``rng`` supplies the randomness. A fresh generator is used when it is None.
    """

    def __init__(self, rng: Optional[random.Random] = None) -> None:
        self._rng = rng if rng is not None else random.Random()
        # Invariant: _values has no gaps, and _position[_values[i]] == i for all i.
        self._values: List[H] = []
        self._position: Dict[H, int] = {}

    def __len__(self) -> int:
        """Return the number of stored elements."""
        return len(self._values)

    def __contains__(self, element: object) -> bool:
        """Return True when an equal element is stored."""
        return element in self._position

    def insert(self, element: H) -> bool:
        """Store element and return True, or return False if it is already stored.

        Raises ValueError when element is None.
        """
        if element is None:
            raise ValueError("None cannot be stored")
        if element in self._position:
            return False
        self._position[element] = len(self._values)
        self._values.append(element)
        return True

    def pop_random(self) -> Optional[H]:
        """Remove and return one stored element, each equally likely.

        Returns None when nothing is stored.
        """
        if not self._values:
            return None
        return self._remove_at(self._rng.randrange(len(self._values)))

    def discard(self, element: H) -> bool:
        """Remove the given element and return True, or return False if absent."""
        slot = self._position.get(element)
        if slot is None:
            return False
        self._remove_at(slot)
        return True

    def _remove_at(self, slot: int) -> H:
        """Remove and return the value in one slot, filling it from the end."""
        chosen = self._values[slot]
        last = self._values[-1]
        self._values[slot] = last
        self._position[last] = slot
        self._values.pop()
        # Delete last: when chosen is the final value, the line above rewrote its entry.
        del self._position[chosen]
        return chosen


class RepeatingRandomContainer(Generic[T]):
    """Holds elements, repeats included, and removes a uniformly random copy.

    ``rng`` supplies the randomness. A fresh generator is used when it is None.
    """

    def __init__(self, rng: Optional[random.Random] = None) -> None:
        self._rng = rng if rng is not None else random.Random()
        self._values: List[T] = []

    def __len__(self) -> int:
        """Return the number of stored copies."""
        return len(self._values)

    def insert(self, element: T) -> None:
        """Store one more copy of element. Raises ValueError when it is None."""
        if element is None:
            raise ValueError("None cannot be stored")
        self._values.append(element)

    def pop_random(self) -> Optional[T]:
        """Remove and return one stored copy, each copy equally likely.

        Returns None when nothing is stored.
        """
        if not self._values:
            return None
        slot = self._rng.randrange(len(self._values))
        chosen = self._values[slot]
        self._values[slot] = self._values[-1]
        self._values.pop()
        return chosen


def _parse_count(token: str) -> int:
    """Return the operation count, or raise ValueError when it is not valid."""
    if not token or any(ch not in "0123456789" for ch in token):
        raise ValueError(f"bad operation count: {token!r}")
    count = int(token)
    if not 1 <= count <= MAX_OPERATIONS:
        raise ValueError(f"operation count out of range: {count}")
    return count


def run_operations(text: str, seed: int = 0) -> str:
    """Run the text form of the problem on distinct elements.

    The first line holds q, and each of the next q lines is "insert x" or
    "popRandom". Returns the result of every popRandom, one per line, with
    "None" for an empty container. Returns "" when there is no popRandom.
    ``seed`` seeds the random generator. Raises ValueError on malformed input.
    """
    lines = [line.split() for line in text.splitlines() if line.strip()]
    if not lines or len(lines[0]) != 1:
        raise ValueError("the first line must hold the operation count")
    count = _parse_count(lines[0][0])
    if len(lines) - 1 != count:
        raise ValueError(f"expected {count} operations, got {len(lines) - 1}")

    container: UniqueRandomContainer[str] = UniqueRandomContainer(random.Random(seed))
    output: List[str] = []
    for parts in lines[1:]:
        if len(parts) == 2 and parts[0] == "insert":
            container.insert(parts[1])
        elif parts == ["popRandom"]:
            output.append(str(container.pop_random()))
        else:
            raise ValueError(f"bad operation: {' '.join(parts)!r}")
    return "\n".join(output)
