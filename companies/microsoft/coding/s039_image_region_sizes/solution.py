"""Reference solution for s039: sizes of connected foreground regions in a binary image."""
from __future__ import annotations

from typing import Iterable, List, Sequence, Tuple

Image = Sequence[Sequence[int]]

SMALL_IMAGE_PIXELS = 400

_SIDES = ((-1, 0), (1, 0), (0, -1), (0, 1))
_SIDES_AND_CORNERS = _SIDES + ((-1, -1), (-1, 1), (1, -1), (1, 1))


def _check_row(row: Sequence[int], width: int) -> None:
    if len(row) != width:
        raise ValueError("every row must have the same length")
    for value in row:
        # type() is used because True == 1 and 1.0 == 1 in Python.
        if type(value) is not int or value not in (0, 1):
            raise ValueError("every pixel must be the integer 0 or 1")


def _check_image(image: Image) -> Tuple[int, int]:
    """Validate the image and return (rows, columns)."""
    if len(image) == 0:
        return 0, 0
    width = len(image[0])
    for row in image:
        _check_row(row, width)
    return len(image), width


def _sizes(image: Image, steps: Sequence[Tuple[int, int]]) -> List[int]:
    rows, cols = _check_image(image)
    seen = [bytearray(cols) for _ in range(rows)]
    sizes: List[int] = []
    for start_row in range(rows):
        for start_col in range(cols):
            if image[start_row][start_col] == 0 or seen[start_row][start_col]:
                continue
            # First pixel of a new region. Finish the region before scanning on.
            seen[start_row][start_col] = 1
            queue = [(start_row, start_col)]
            # The loop also visits the pixels that are appended while it runs.
            for row, col in queue:
                for d_row, d_col in steps:
                    r, c = row + d_row, col + d_col
                    if (
                        0 <= r < rows
                        and 0 <= c < cols
                        and image[r][c] == 1
                        and not seen[r][c]
                    ):
                        # Mark on entry, so no pixel can enter twice.
                        seen[r][c] = 1
                        queue.append((r, c))
            sizes.append(len(queue))
    return sizes


def get_region_sizes(image: Image) -> List[int]:
    """Return the pixel count of every foreground region.

    Pixels join through shared sides only. The counts follow the order in which
    a top-to-bottom, left-to-right reading first meets each region. Return []
    when there is no foreground. The image is not changed. Raise ValueError for
    rows of different lengths or a value that is not the integer 0 or 1.
    """
    return _sizes(image, _SIDES)


def get_region_sizes_small(image: Image) -> List[int]:
    """Return the same list as get_region_sizes, for a small image.

    Raise ValueError for input that get_region_sizes rejects, and for an image
    with more than SMALL_IMAGE_PIXELS pixels.
    """
    rows, cols = _check_image(image)
    if rows * cols > SMALL_IMAGE_PIXELS:
        raise ValueError(f"the image may hold at most {SMALL_IMAGE_PIXELS} pixels")
    seen = [bytearray(cols) for _ in range(rows)]

    def explore(row: int, col: int) -> int:
        """Count the unvisited foreground pixels that are reachable from here."""
        if not (0 <= row < rows and 0 <= col < cols):
            return 0
        if image[row][col] == 0 or seen[row][col]:
            return 0
        seen[row][col] = 1
        # The depth can reach the region size, which is why a limit is needed.
        size = 1
        for d_row, d_col in _SIDES:
            size += explore(row + d_row, col + d_col)
        return size

    sizes: List[int] = []
    for row in range(rows):
        for col in range(cols):
            size = explore(row, col)
            if size:
                sizes.append(size)
    return sizes


def get_region_sizes_with_corners(image: Image) -> List[int]:
    """Return the region sizes when a shared side or a shared corner joins pixels.

    The order, the empty cases and the errors are the same as in get_region_sizes.
    """
    return _sizes(image, _SIDES_AND_CORNERS)


def _find(parent: List[int], node: int) -> int:
    while parent[node] != node:
        parent[node] = parent[parent[node]]
        node = parent[node]
    return node


def get_region_sizes_from_rows(rows: Iterable[Sequence[int]]) -> List[int]:
    """Return the same list as get_region_sizes for rows that arrive one by one.

    `rows` yields the image from top to bottom and is read once. Earlier rows
    must not be stored. Raise ValueError for a bad row, as in get_region_sizes.
    """
    # Labels are handed out in reading order. A joined group keeps its smallest
    # label, so label order is the order in which the regions are first met.
    parent: List[int] = []
    size: List[int] = []
    above: List[int] = []  # label of each column in the previous row, -1 for 0
    width = -1
    for row in rows:
        if width == -1:
            width = len(row)
            above = [-1] * width
        _check_row(row, width)
        current = [-1] * width
        for col, value in enumerate(row):
            if value == 0:
                continue
            up = above[col]
            left = current[col - 1] if col > 0 else -1
            if up == -1 and left == -1:
                label = len(parent)
                parent.append(label)
                size.append(0)
            elif up == -1 or left == -1:
                label = _find(parent, max(up, left))
            else:
                a, b = _find(parent, up), _find(parent, left)
                label = min(a, b)
                if a != b:
                    other = max(a, b)
                    parent[other] = label
                    size[label] += size[other]
            size[label] += 1
            current[col] = label
        above = current
    return [size[k] for k in range(len(parent)) if parent[k] == k]
