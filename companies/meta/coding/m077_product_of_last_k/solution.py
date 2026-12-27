"""Products over the most recent values of an integer stream."""

from __future__ import annotations


def _require_int(value: object, name: str) -> int:
    """Return value if it is a real integer, otherwise raise ValueError."""
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError(f"{name} must be an integer")
    return value


def _require_positive(value: object, name: str) -> int:
    """Return value if it is an integer of at least 1, otherwise raise ValueError."""
    number = _require_int(value, name)
    if number < 1:
        raise ValueError(f"{name} must be at least 1")
    return number


class LastKProduct:
    """A stream of integers that reports the product of its k latest values."""

    def __init__(self) -> None:
        """Start with an empty stream."""
        self._count = 0  # every value ever added, zeros included
        # _prefix[i] is the product of the first i values after the latest zero.
        # The leading 1 is the empty product, so the list is never empty.
        self._prefix: list[int] = [1]

    def add(self, num: int) -> None:
        """Append num. Raise ValueError if num is not an integer."""
        _require_int(num, "num")
        self._count += 1
        if num == 0:
            # Any range that reaches back past this point has product 0,
            # so the older prefix products are no longer needed.
            self._prefix = [1]
        else:
            self._prefix.append(self._prefix[-1] * num)

    def get_product(self, k: int) -> int:
        """Return the product of the k latest values.

        Raise ValueError unless k is an integer from 1 to the number of values added.
        """
        _require_positive(k, "k")
        if k > self._count:
            raise ValueError("k is larger than the number of values added")
        nonzero_run = len(self._prefix) - 1
        if k > nonzero_run:
            return 0
        # The division is exact, so // is also correct for negative products.
        return self._prefix[-1] // self._prefix[-1 - k]


class WindowProduct:
    """Variant A: a stream that reports the product of its last k values, k fixed."""

    def __init__(self, k: int) -> None:
        """Start empty. Raise ValueError unless k is an integer of at least 1."""
        self._k = _require_positive(k, "k")
        self._ring: list[int] = []  # grows to k values, then is overwritten in place
        self._oldest = 0  # index of the oldest value once the ring is full
        self._zeros = 0  # zeros inside the window
        self._nonzero_product = 1  # product of the nonzero values inside the window

    def add(self, num: int) -> None:
        """Append num. Raise ValueError if num is not an integer."""
        _require_int(num, "num")
        if len(self._ring) < self._k:
            self._ring.append(num)
        else:
            evicted = self._ring[self._oldest]
            self._ring[self._oldest] = num
            self._oldest = (self._oldest + 1) % self._k
            if evicted == 0:
                self._zeros -= 1
            else:
                self._nonzero_product //= evicted  # exact division
        if num == 0:
            self._zeros += 1
        else:
            self._nonzero_product *= num

    def product(self) -> int:
        """Return the product of the last k values, or of all values if fewer exist.

        Raise ValueError if no value has been added.
        """
        if not self._ring:
            raise ValueError("no value has been added")
        return 0 if self._zeros else self._nonzero_product


class WindowProductModulo:
    """Variant B: like WindowProduct, with results reduced modulo a positive integer."""

    def __init__(self, k: int, modulus: int) -> None:
        """Start empty. Raise ValueError unless both arguments are integers >= 1."""
        self._k = _require_positive(k, "k")
        self._modulus = _require_positive(modulus, "modulus")
        # A queue made of two stacks. No step divides, so any modulus works.
        self._newer: list[int] = []  # raw values, newest on top
        self._newer_product = 1 % self._modulus
        # Each entry is the product of one older value and all older-half values
        # that came after it. The oldest value is on top.
        self._older: list[int] = []

    def add(self, num: int) -> None:
        """Append num. Raise ValueError if num is not an integer."""
        _require_int(num, "num")
        if len(self._newer) + len(self._older) == self._k:
            self._drop_oldest()
        self._newer.append(num % self._modulus)
        self._newer_product = self._newer_product * num % self._modulus

    def _drop_oldest(self) -> None:
        if not self._older:
            running = 1 % self._modulus
            while self._newer:
                running = running * self._newer.pop() % self._modulus
                self._older.append(running)
            self._newer_product = 1 % self._modulus
        self._older.pop()

    def product(self) -> int:
        """Return the window product modulo modulus, from 0 to modulus - 1.

        The window is the last k values, or all values if fewer exist.
        Raise ValueError if no value has been added.
        """
        if not self._newer and not self._older:
            raise ValueError("no value has been added")
        older_product = self._older[-1] if self._older else 1
        return older_product * self._newer_product % self._modulus


class RecentProduct:
    """Variant C: like LastKProduct, for queries with k no larger than max_k."""

    def __init__(self, max_k: int) -> None:
        """Start empty. Raise ValueError unless max_k is an integer of at least 1."""
        self._max_k = _require_positive(max_k, "max_k")
        self._count = 0
        self._prefix: list[int] = [1]

    def add(self, num: int) -> None:
        """Append num. Raise ValueError if num is not an integer."""
        _require_int(num, "num")
        self._count += 1
        if num == 0:
            self._prefix = [1]
            return
        self._prefix.append(self._prefix[-1] * num)
        if len(self._prefix) > 2 * self._max_k + 1:
            # Keep the last max_k values (max_k + 1 prefixes) and divide out the
            # common factor, so that neither the list nor the integers keep growing.
            kept = self._prefix[-(self._max_k + 1):]
            base = kept[0]
            self._prefix = [value // base for value in kept]

    def get_product(self, k: int) -> int:
        """Return the product of the k latest values.

        Raise ValueError unless k is an integer from 1 to max_k that is also at
        most the number of values added.
        """
        _require_positive(k, "k")
        if k > self._max_k:
            raise ValueError("k is larger than max_k")
        if k > self._count:
            raise ValueError("k is larger than the number of values added")
        if k > len(self._prefix) - 1:
            return 0
        return self._prefix[-1] // self._prefix[-1 - k]
