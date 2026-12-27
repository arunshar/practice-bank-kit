"""w054: Count same-color squares in an unbounded grid."""

from collections.abc import Mapping

Cell = tuple[int, int]

_STEPS = ((1, 0), (-1, 0), (0, 1), (0, -1))


def _check(cell: object, color: object) -> None:
    """Raise ValueError unless cell is a pair of ints and color is a non-empty string."""
    if not (
        isinstance(cell, tuple)
        and len(cell) == 2
        and all(isinstance(v, int) and not isinstance(v, bool) for v in cell)
    ):
        raise ValueError(f"cell must be a tuple of two integers, got {cell!r}")
    if not isinstance(color, str) or not color:
        raise ValueError(f"color must be a non-empty string, got {color!r}")


def _is_square(size: int, min_x: int, max_x: int, min_y: int, max_y: int) -> bool:
    """A group fills a square when its bounding box is square and has no gaps."""
    width = max_x - min_x + 1
    return width == max_y - min_y + 1 and size == width * width


def count_square_regions(cells: Mapping[Cell, str]) -> int:
    """Return how many maximal same-color side-connected regions are filled squares."""
    for cell, color in cells.items():
        _check(cell, color)

    seen: set[Cell] = set()
    squares = 0
    for start, color in cells.items():
        if start in seen:
            continue
        seen.add(start)
        stack = [start]  # explicit stack, so a long region cannot overflow recursion
        size = 0
        min_x = max_x = start[0]
        min_y = max_y = start[1]
        while stack:
            x, y = stack.pop()
            size += 1
            min_x, max_x = min(min_x, x), max(max_x, x)
            min_y, max_y = min(min_y, y), max(max_y, y)
            for dx, dy in _STEPS:
                nxt = (x + dx, y + dy)
                # cells.get returns None for an empty cell, which never equals a color.
                if nxt not in seen and cells.get(nxt) == color:
                    seen.add(nxt)
                    stack.append(nxt)
        squares += _is_square(size, min_x, max_x, min_y, max_y)
    return squares


def count_all_squares(cells: Mapping[Cell, str]) -> int:
    """Return how many k by k blocks, for every k >= 1, are filled with one color."""
    for cell, color in cells.items():
        _check(cell, color)

    # side[c] is the side of the largest one-color square whose largest-x,
    # largest-y corner is c. There is exactly one square of each smaller side
    # at the same corner, so the answer is the sum of all sides.
    side: dict[Cell, int] = {}
    for start in cells:
        stack = [start]  # explicit stack instead of recursion or a sort
        while stack:
            x, y = cell = stack[-1]
            if cell in side:
                stack.pop()
                continue
            color = cells[cell]
            before = ((x - 1, y), (x, y - 1), (x - 1, y - 1))
            if not all(cells.get(c) == color for c in before):
                side[cell] = 1
                continue
            missing = [c for c in before if c not in side]
            if missing:
                stack.extend(missing)  # come back to this cell afterwards
            else:
                side[cell] = 1 + min(side[c] for c in before)
    return sum(side.values())


class SquareRegionTracker:
    """Keep the number of square regions while cells are filled one at a time."""

    def __init__(self) -> None:
        """Start with an empty grid."""
        self._color: dict[Cell, str] = {}
        self._parent: dict[Cell, Cell] = {}
        # For each root: (size, min_x, max_x, min_y, max_y).
        self._box: dict[Cell, tuple[int, int, int, int, int]] = {}
        self._squares = 0

    def _find(self, cell: Cell) -> Cell:
        parent = self._parent
        while parent[cell] != cell:
            parent[cell] = parent[parent[cell]]  # path halving
            cell = parent[cell]
        return cell

    def add(self, x: int, y: int, color: str) -> None:
        """Fill cell (x, y). Raise ValueError if it already has a different color."""
        cell = (x, y)
        _check(cell, color)
        if cell in self._color:
            if self._color[cell] != color:
                raise ValueError(f"cell {cell} already has color {self._color[cell]!r}")
            return

        self._color[cell] = color
        self._parent[cell] = cell
        self._box[cell] = (1, x, x, y, y)
        self._squares += 1  # a new cell starts as a 1 by 1 square

        for dx, dy in _STEPS:
            nxt = (x + dx, y + dy)
            if self._color.get(nxt) != color:
                continue
            a, b = self._find(cell), self._find(nxt)
            if a == b:
                continue
            if self._box[a][0] < self._box[b][0]:
                a, b = b, a
            box_a, box_b = self._box[a], self._box.pop(b)
            self._squares -= _is_square(*box_a) + _is_square(*box_b)
            merged = (
                box_a[0] + box_b[0],
                min(box_a[1], box_b[1]),
                max(box_a[2], box_b[2]),
                min(box_a[3], box_b[3]),
                max(box_a[4], box_b[4]),
            )
            self._parent[b] = a
            self._box[a] = merged
            self._squares += _is_square(*merged)

    def count(self) -> int:
        """Return the number of square regions among the cells added so far."""
        return self._squares
