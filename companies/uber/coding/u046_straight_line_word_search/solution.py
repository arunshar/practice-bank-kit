"""u046: find a word along one straight line of a character grid."""

from typing import Dict, Iterable, Iterator, List, Optional, Sequence, Set, Tuple

Grid = Sequence[Sequence[str]]
Cell = Tuple[int, int]

_STEPS: Tuple[Cell, ...] = (
    (-1, -1), (-1, 0), (-1, 1),
    (0, -1), (0, 1),
    (1, -1), (1, 0), (1, 1),
)
_SIDE_STEPS: Tuple[Cell, ...] = ((-1, 0), (0, -1), (0, 1), (1, 0))


# ---------------------------------------------------------------------------
# Base problem
# ---------------------------------------------------------------------------

def word_on_line(grid: Grid, word: str) -> bool:
    """Return True when the word reads along one straight line of the grid.

    The line starts at any cell, keeps one of the 8 directions, and uses
    len(word) consecutive cells.
    Raise ValueError when the grid is empty, ragged, or holds a cell that is
    not a one-character string, or when the word is not a nonempty string.
    """
    _check_grid(grid)
    _check_word(word)
    return any(True for _ in _line_starts(grid, word))


def find_starts(grid: Grid, word: str) -> List[Cell]:
    """Return the (row, column) cells from which the word reads in a line.

    The list is sorted, and each cell appears once even when the word reads
    from it in several directions.
    Raise ValueError for the same inputs as word_on_line.
    """
    _check_grid(grid)
    _check_word(word)
    return sorted(set(_line_starts(grid, word)))


# ---------------------------------------------------------------------------
# Variant: extra letters between the characters of the word
# ---------------------------------------------------------------------------

def word_on_line_with_gaps(
    grid: Grid, word: str, max_gap: Optional[int] = None
) -> bool:
    """Return True when the word reads along a line that may skip cells.

    The characters of the word appear in order in one of the 8 directions.
    Between two neighboring characters, at most max_gap cells are skipped.
    None means that any number of cells may be skipped.
    Raise ValueError for the same inputs as word_on_line, and when max_gap is
    neither None nor an integer that is at least 0.
    """
    _check_grid(grid)
    _check_word(word)
    _check_gap(max_gap)
    return any(True for _ in _gap_starts(grid, word, max_gap))


def find_starts_with_gaps(
    grid: Grid, word: str, max_gap: Optional[int] = None
) -> List[Cell]:
    """Return the cells from which word_on_line_with_gaps can read the word.

    The start cell holds the first character of the word. The list is sorted
    and has no repeats.
    Raise ValueError for the same inputs as word_on_line_with_gaps.
    """
    _check_grid(grid)
    _check_word(word)
    _check_gap(max_gap)
    return sorted(set(_gap_starts(grid, word, max_gap)))


# ---------------------------------------------------------------------------
# Variant: turns allowed
# ---------------------------------------------------------------------------

def word_on_path(grid: Grid, word: str) -> bool:
    """Return True when a path that may turn spells the word.

    Each step goes up, down, left or right by one cell, and a path never uses
    the same cell twice.
    Raise ValueError for the same inputs as word_on_line.
    """
    _check_grid(grid)
    _check_word(word)
    rows, cols = len(grid), len(grid[0])
    if len(word) > rows * cols:
        return False

    def next_cells(cell: Cell) -> Iterator[Cell]:
        for dr, dc in _SIDE_STEPS:
            r, c = cell[0] + dr, cell[1] + dc
            if 0 <= r < rows and 0 <= c < cols:
                yield r, c

    for r in range(rows):
        for c in range(cols):
            if grid[r][c] != word[0]:
                continue
            # The stack is explicit, so a long word cannot hit the recursion
            # limit. untried[i] holds the untried neighbors of path[i].
            path = [(r, c)]
            used = {(r, c)}
            untried = [next_cells((r, c))]
            while path:
                if len(path) == len(word):
                    return True
                wanted = word[len(path)]
                for cell in untried[-1]:
                    if cell not in used and grid[cell[0]][cell[1]] == wanted:
                        path.append(cell)
                        used.add(cell)
                        untried.append(next_cells(cell))
                        break
                else:  # Dead end: free this cell and step back.
                    untried.pop()
                    used.remove(path.pop())
    return False


# ---------------------------------------------------------------------------
# Follow-up: many words on one grid
# ---------------------------------------------------------------------------

def find_words(grid: Grid, words: Iterable[str]) -> List[str]:
    """Return every listed word that reads along a straight line.

    Each word appears once, in the order of its first appearance in words.
    Raise ValueError for a bad grid, for a word that is not a nonempty string,
    or when words is itself a single string.
    """
    _check_grid(grid)
    if isinstance(words, str):
        raise ValueError("words must be a collection of strings, not one string")
    ordered = list(dict.fromkeys(_checked(word) for word in words))

    # A trie shares equal prefixes. Node 0 is the root.
    children: List[Dict[str, int]] = [{}]
    word_at: Dict[int, str] = {}
    for word in ordered:
        node = 0
        for ch in word:
            if ch not in children[node]:
                children[node][ch] = len(children)
                children.append({})
            node = children[node][ch]
        word_at[node] = word

    rows, cols = len(grid), len(grid[0])
    found: Set[str] = set()
    for row in range(rows):
        for col in range(cols):
            for dr, dc in _STEPS:
                r, c, node = row, col, 0
                while 0 <= r < rows and 0 <= c < cols:
                    following = children[node].get(grid[r][c])
                    if following is None:
                        break
                    node = following
                    if node in word_at:
                        found.add(word_at[node])
                    r, c = r + dr, c + dc
    return [word for word in ordered if word in found]


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _lines(rows: int, cols: int) -> Iterator[List[Cell]]:
    """Yield each maximal line once per reading direction, as a cell list."""
    for dr, dc in _STEPS:
        for row in range(rows):
            for col in range(cols):
                # A line begins where the previous cell is off the grid.
                if 0 <= row - dr < rows and 0 <= col - dc < cols:
                    continue
                line = []
                r, c = row, col
                while 0 <= r < rows and 0 <= c < cols:
                    line.append((r, c))
                    r, c = r + dr, c + dc
                yield line


def _line_starts(grid: Grid, word: str) -> Iterator[Cell]:
    """Run Knuth-Morris-Pratt on every line and yield the start of each match."""
    size = len(word)
    rows, cols = len(grid), len(grid[0])
    if size > max(rows, cols):
        return
    fallback = _prefix_function(word)
    for line in _lines(rows, cols):
        if len(line) < size:
            continue
        matched = 0  # Length of the longest word prefix that ends here.
        for i, (r, c) in enumerate(line):
            ch = grid[r][c]
            while matched and word[matched] != ch:
                matched = fallback[matched - 1]
            if word[matched] == ch:
                matched += 1
            if matched == size:
                yield line[i - size + 1]
                matched = fallback[matched - 1]  # Matches may overlap.


def _prefix_function(word: str) -> List[int]:
    """For each i, the longest proper prefix of word[:i+1] that is its suffix."""
    fallback = [0] * len(word)
    length = 0
    for i in range(1, len(word)):
        while length and word[length] != word[i]:
            length = fallback[length - 1]
        if word[length] == word[i]:
            length += 1
        fallback[i] = length
    return fallback


def _gap_starts(
    grid: Grid, word: str, max_gap: Optional[int]
) -> Iterator[Cell]:
    size = len(word)
    rows, cols = len(grid), len(grid[0])
    if size > max(rows, cols):
        return
    for line in _lines(rows, cols):
        if len(line) < size:
            continue
        letters = [grid[r][c] for r, c in line]
        if max_gap is None:
            starts = _free_gap_starts(letters, word)
        else:
            starts = _bounded_gap_starts(letters, word, max_gap)
        for i in starts:
            yield line[i]


def _free_gap_starts(letters: Sequence[str], word: str) -> Iterator[int]:
    """Match word[1:] greedily from the far end, then every word[0] works."""
    need = len(word) - 1  # Index of the next word character to place.
    for i in range(len(letters) - 1, -1, -1):
        if need == 0:
            if letters[i] == word[0]:
                yield i
        elif letters[i] == word[need]:
            need -= 1


def _bounded_gap_starts(
    letters: Sequence[str], word: str, max_gap: int
) -> Iterator[int]:
    """Yield each index that can start the word when gaps are limited.

    nearest[j] is the closest index to the right of i from which word[j:] can
    be read. The closest one leaves the smallest gap, so no other is needed.
    """
    last = len(word) - 1
    nearest: List[Optional[int]] = [None] * len(word)
    for i in range(len(letters) - 1, -1, -1):
        # j goes up, so nearest[j + 1] still describes indices beyond i.
        for j in range(last + 1):
            if letters[i] != word[j]:
                continue
            if j < last:
                following = nearest[j + 1]
                if following is None or following - i - 1 > max_gap:
                    continue
            nearest[j] = i
            if j == 0:
                yield i


def _check_grid(grid: Grid) -> None:
    if not isinstance(grid, (list, tuple)) or len(grid) == 0:
        raise ValueError("grid must be a nonempty list of rows")
    if not all(isinstance(row, (str, list, tuple)) for row in grid):
        raise ValueError("each row must be a string or a list")
    if len(grid[0]) == 0:
        raise ValueError("grid must have at least one column")
    for row in grid:
        if len(row) != len(grid[0]):
            raise ValueError("grid rows must have equal length")
        for ch in row:
            if not isinstance(ch, str) or len(ch) != 1:
                raise ValueError("each cell must be a one-character string")


def _check_word(word: str) -> None:
    if not isinstance(word, str) or word == "":
        raise ValueError("word must be a nonempty string")


def _checked(word: str) -> str:
    _check_word(word)
    return word


def _check_gap(max_gap: Optional[int]) -> None:
    if max_gap is None:
        return
    if isinstance(max_gap, bool) or not isinstance(max_gap, int) or max_gap < 0:
        raise ValueError("max_gap must be None or an integer that is at least 0")
