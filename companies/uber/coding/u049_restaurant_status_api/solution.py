"""Restaurant open status and delivery zone APIs (u049)."""

from bisect import bisect_left, bisect_right, insort


def _check_int(value: int, name: str) -> None:
    # bool is a subclass of int, so it needs its own check.
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError(f"{name} must be an integer")


def _check_reach(reach: int) -> None:
    _check_int(reach, "reach")
    if reach < 0:
        raise ValueError("reach must not be negative")


def _check_range(left: int, right: int) -> None:
    _check_int(left, "left")
    _check_int(right, "right")
    if left > right:
        raise ValueError("left must not be greater than right")


class RestaurantMap:
    """Open restaurants on a street, with one delivery stretch for each."""

    def __init__(self) -> None:
        self._positions: list[int] = []  # open positions, sorted
        # Disjoint merged zones. Zone i covers _starts[i].._ends[i], and both
        # lists are sorted because the zones do not overlap.
        self._starts: list[int] = []
        self._ends: list[int] = []

    def openRestaurant(self, position: int, reach: int = 0) -> bool:
        """Open the restaurant at position, which delivers up to reach away.

        Return True if it was closed before. Return False and change nothing
        if it was already open. Raise ValueError for a non-integer argument or
        a negative reach.
        """
        _check_int(position, "position")
        _check_reach(reach)
        index = bisect_left(self._positions, position)
        if index < len(self._positions) and self._positions[index] == position:
            return False
        self._positions.insert(index, position)
        self._add_stretch(position - reach, position + reach)
        return True

    def _add_stretch(self, low: int, high: int) -> None:
        # Zones first..last-1 are the ones that share a point with low..high:
        # they do not end before low, and they do not start after high.
        first = bisect_left(self._ends, low)
        last = bisect_right(self._starts, high)
        if first < last:
            low = min(low, self._starts[first])
            high = max(high, self._ends[last - 1])
        # When first == last, this inserts a new zone and removes nothing.
        self._starts[first:last] = [low]
        self._ends[first:last] = [high]

    def countOpenRestaurant(self, left: int, right: int) -> int:
        """Return how many open restaurants stand from left to right.

        Both ends are included. Raise ValueError if left > right or if an
        argument is not an integer.
        """
        _check_range(left, right)
        return bisect_right(self._positions, right) - bisect_left(self._positions, left)

    def hasOpenRestaurant(self, left: int, right: int) -> bool:
        """Return whether any open restaurant stands from left to right.

        Both ends are included. Raise ValueError if left > right or if an
        argument is not an integer.
        """
        _check_range(left, right)
        index = bisect_left(self._positions, left)
        return index < len(self._positions) and self._positions[index] <= right

    def countDeliveryZone(self) -> int:
        """Return the number of separate delivery zones.

        Stretches that share at least one point belong to one zone.
        """
        return len(self._starts)


class ClosableRestaurantMap:
    """Restaurants on a street that open and close, all with the same reach."""

    def __init__(self, reach: int) -> None:
        """Set the shared reach. Raise ValueError unless it is an integer >= 0."""
        _check_reach(reach)
        self._reach = reach
        self._positions: list[int] = []  # open positions, sorted
        self._links = 0  # neighboring open pairs whose stretches share a point

    def _link(self, left_index: int, right_index: int) -> int:
        """Return 1 if both indices exist and their stretches share a point."""
        if left_index < 0 or right_index >= len(self._positions):
            return 0
        gap = self._positions[right_index] - self._positions[left_index]
        return int(gap <= 2 * self._reach)

    def openRestaurant(self, position: int) -> bool:
        """Open the restaurant at position.

        Return True if it was closed before, and False if it was already open.
        Raise ValueError if position is not an integer.
        """
        _check_int(position, "position")
        i = bisect_left(self._positions, position)
        if i < len(self._positions) and self._positions[i] == position:
            return False
        self._links -= self._link(i - 1, i)  # these two stop being neighbors
        self._positions.insert(i, position)
        self._links += self._link(i - 1, i) + self._link(i, i + 1)
        return True

    def closeRestaurant(self, position: int) -> bool:
        """Close the restaurant at position.

        Return True if it was open before, and False if it was already closed.
        Raise ValueError if position is not an integer.
        """
        _check_int(position, "position")
        i = bisect_left(self._positions, position)
        if i == len(self._positions) or self._positions[i] != position:
            return False
        self._links -= self._link(i - 1, i) + self._link(i, i + 1)
        self._positions.pop(i)
        self._links += self._link(i - 1, i)  # these two become neighbors
        return True

    def countOpenRestaurant(self, left: int, right: int) -> int:
        """Return how many open restaurants stand from left to right, inclusive.

        Raise ValueError if left > right or if an argument is not an integer.
        """
        _check_range(left, right)
        return bisect_right(self._positions, right) - bisect_left(self._positions, left)

    def hasOpenRestaurant(self, left: int, right: int) -> bool:
        """Return whether any open restaurant stands from left to right, inclusive.

        Raise ValueError if left > right or if an argument is not an integer.
        """
        return self.countOpenRestaurant(left, right) > 0

    def countDeliveryZone(self) -> int:
        """Return the number of separate delivery zones."""
        return len(self._positions) - self._links


class RestaurantHours:
    """Restaurants with opening hours, counted by the minute."""

    def __init__(self) -> None:
        self._starts: list[int] = []  # sorted
        self._ends: list[int] = []  # sorted on its own, not paired with starts

    def openRestaurant(self, start: int, end: int) -> None:
        """Add one restaurant that is open from start up to, not including, end.

        Raise ValueError if start >= end or if an argument is not an integer.
        """
        _check_int(start, "start")
        _check_int(end, "end")
        if start >= end:
            raise ValueError("start must be before end")
        insort(self._starts, start)
        insort(self._ends, end)

    def countOpenRestaurant(self, time: int) -> int:
        """Return how many restaurants are open at minute time.

        Raise ValueError if time is not an integer.
        """
        _check_int(time, "time")
        return bisect_right(self._starts, time) - bisect_right(self._ends, time)

    def hasOpenRestaurant(self, time: int) -> bool:
        """Return whether any restaurant is open at minute time.

        Raise ValueError if time is not an integer.
        """
        return self.countOpenRestaurant(time) > 0


class RestaurantGrid:
    """City blocks on a grid, where each block holds one restaurant."""

    def __init__(self, rows: int, cols: int) -> None:
        """Start with every block closed. Raise ValueError for a size below 1."""
        _check_int(rows, "rows")
        _check_int(cols, "cols")
        if rows < 1 or cols < 1:
            raise ValueError("rows and cols must be at least 1")
        self._rows = rows
        self._cols = cols
        self._parent: dict[tuple[int, int], tuple[int, int]] = {}  # open blocks
        self._size: dict[tuple[int, int], int] = {}  # group size at each root
        self._zones = 0

    def _check_block(self, row: int, col: int) -> None:
        _check_int(row, "row")
        _check_int(col, "col")
        if not (0 <= row < self._rows and 0 <= col < self._cols):
            raise ValueError("the block is outside the grid")

    def _find(self, block: tuple[int, int]) -> tuple[int, int]:
        while self._parent[block] != block:
            self._parent[block] = self._parent[self._parent[block]]
            block = self._parent[block]
        return block

    def openRestaurant(self, row: int, col: int) -> bool:
        """Open one block.

        Return True if it was closed before, and False if it was already open.
        Raise ValueError if the block is outside the grid.
        """
        self._check_block(row, col)
        block = (row, col)
        if block in self._parent:
            return False
        self._parent[block] = block
        self._size[block] = 1
        self._zones += 1
        for near in ((row - 1, col), (row + 1, col), (row, col - 1), (row, col + 1)):
            if near not in self._parent:  # closed, or outside the grid
                continue
            a, b = self._find(block), self._find(near)
            if a != b:
                if self._size[a] < self._size[b]:
                    a, b = b, a
                self._parent[b] = a
                self._size[a] += self._size.pop(b)
                self._zones -= 1
        return True

    def countOpenRestaurant(self) -> int:
        """Return the number of open blocks."""
        return len(self._parent)

    def hasOpenRestaurant(self, row: int, col: int) -> bool:
        """Return whether this block is open.

        Raise ValueError if the block is outside the grid.
        """
        self._check_block(row, col)
        return (row, col) in self._parent

    def countDeliveryZone(self) -> int:
        """Return the number of groups of open blocks that share sides."""
        return self._zones
