"""b093: word search on a letter board where cells can be used again.

The base answer is ``word_exists``. It keeps one set, the frontier, which holds
each cell where a trace of the letters read so far can end. Nothing here uses
recursion, so a long word does not hit Python's recursion limit.
"""

from __future__ import annotations

from collections import Counter
from typing import Iterable, Optional, Sequence

Cell = tuple[int, int]
Board = Sequence[Sequence[str]]

SIDE_STEPS: tuple[Cell, ...] = ((-1, 0), (0, -1), (0, 1), (1, 0))
CORNER_STEPS: tuple[Cell, ...] = ((-1, -1), (-1, 1), (1, -1), (1, 1))


# ---------------------------------------------------------------------------
# Input checks and the neighbor table
# ---------------------------------------------------------------------------

def _read_board(board: Board) -> tuple[list[str], int, int]:
    """Check the board and return (letters in row order, rows, columns)."""
    if isinstance(board, str):
        raise ValueError("the board must be a sequence of rows, not one string")
    rows = len(board)
    cols = len(board[0]) if rows else 0
    letters: list[str] = []
    for row in board:
        if len(row) != cols:
            raise ValueError("all rows must have the same length")
        for value in row:
            if not isinstance(value, str) or len(value) != 1:
                raise ValueError("each cell must hold exactly one character")
            letters.append(value)
    return letters, rows, cols


def _check_word(word: str) -> None:
    if not isinstance(word, str):
        raise ValueError("the word must be a string")


def _neighbor_table(
    rows: int, cols: int, diagonal: bool, allow_stay: bool
) -> list[list[int]]:
    """List, for each cell id, the ids that one move can reach.

    The id of (r, c) is r * cols + c, so id order equals (row, column) order.
    """
    steps = SIDE_STEPS + (CORNER_STEPS if diagonal else ())
    if allow_stay:
        steps += ((0, 0),)
    table: list[list[int]] = []
    for r in range(rows):
        for c in range(cols):
            table.append([
                (r + dr) * cols + (c + dc)
                for dr, dc in steps
                if 0 <= r + dr < rows and 0 <= c + dc < cols
            ])
    return table


# ---------------------------------------------------------------------------
# Base problem, and variant 1 through its two flags
# ---------------------------------------------------------------------------

def word_exists(
    board: Board, word: str, *, diagonal: bool = False, allow_stay: bool = False
) -> bool:
    """Return True when the word can be traced and cells may be used again.

    Each letter after the first needs one move to a side neighbor. The flag
    ``diagonal`` adds the corner neighbors. The flag ``allow_stay`` lets the
    trace use the same cell for the next letter.
    Time O(L * m * n) and extra space O(m * n).
    """
    letters, rows, cols = _read_board(board)
    _check_word(word)
    if not word:
        return True
    neighbors = _neighbor_table(rows, cols, diagonal, allow_stay)
    # Invariant: frontier = cells where a trace of the prefix read so far ends.
    rest = iter(word)  # a slice word[1:] would copy L - 1 letters
    first = next(rest)
    frontier = {cell for cell, ch in enumerate(letters) if ch == first}
    for wanted in rest:
        if not frontier:
            return False
        frontier = {
            nxt
            for cell in frontier
            for nxt in neighbors[cell]
            if letters[nxt] == wanted
        }
    return bool(frontier)


# ---------------------------------------------------------------------------
# Variant 2: the same frontier stored as the bits of one integer
# ---------------------------------------------------------------------------

def word_exists_bitset(
    board: Board, word: str, *, diagonal: bool = False, allow_stay: bool = False
) -> bool:
    """Solve the base problem with shifts and masks.

    Each row gets one extra gutter bit that no letter mask contains. A sideways
    move off the edge lands in a gutter bit, and the mask then clears it.
    """
    letters, _, cols = _read_board(board)
    _check_word(word)
    if not word:
        return True
    stride = cols + 1
    mask: dict[str, int] = {}
    for cell, ch in enumerate(letters):
        r, c = divmod(cell, cols)
        mask[ch] = mask.get(ch, 0) | (1 << (r * stride + c))
    shifts = [1, stride] + ([stride - 1, stride + 1] if diagonal else [])

    rest = iter(word)
    frontier = mask.get(next(rest), 0)
    for wanted in rest:
        if not frontier:
            return False
        reached = frontier if allow_stay else 0
        for shift in shifts:
            reached |= (frontier << shift) | (frontier >> shift)
        frontier = reached & mask.get(wanted, 0)
    return frontier != 0


# ---------------------------------------------------------------------------
# Variant 3: return one trace
# ---------------------------------------------------------------------------

def find_trace(
    board: Board, word: str, *, diagonal: bool = False, allow_stay: bool = False
) -> Optional[list[Cell]]:
    """Return the smallest trace in (row, column) order, or None.

    The backward pass finds the cells from which the rest of the word can be
    finished. The forward pass then takes the smallest such cell at each step,
    so it never has to undo a choice. Time and space are O(L * m * n).
    """
    letters, rows, cols = _read_board(board)
    _check_word(word)
    if not word:
        return []
    neighbors = _neighbor_table(rows, cols, diagonal, allow_stay)
    cells_of: dict[str, list[int]] = {}
    for cell, ch in enumerate(letters):
        cells_of.setdefault(ch, []).append(cell)

    # can_finish[i] = cells with letter word[i] that can trace word[i:].
    can_finish: list[set[int]] = [set() for _ in word]
    can_finish[-1] = set(cells_of.get(word[-1], ()))
    for i in range(len(word) - 2, -1, -1):
        later = can_finish[i + 1]
        if not later:
            return None
        can_finish[i] = {
            cell
            for cell in cells_of.get(word[i], ())
            if any(nxt in later for nxt in neighbors[cell])
        }
    if not can_finish[0]:
        return None

    cell = min(can_finish[0])
    trace = [cell]
    for i in range(1, len(word)):
        cell = min(nxt for nxt in neighbors[cell] if nxt in can_finish[i])
        trace.append(cell)
    return [divmod(cell, cols) for cell in trace]


# ---------------------------------------------------------------------------
# Variant 4: count the traces
# ---------------------------------------------------------------------------

def count_traces(
    board: Board, word: str, *, diagonal: bool = False, allow_stay: bool = False
) -> int:
    """Count the cell sequences that spell the word.

    Two traces differ when they differ in at least one position. The empty word
    has one trace, the empty one.
    """
    letters, rows, cols = _read_board(board)
    _check_word(word)
    if not word:
        return 1
    neighbors = _neighbor_table(rows, cols, diagonal, allow_stay)
    # ways[cell] = number of traces of the current prefix that end at cell.
    rest = iter(word)
    first = next(rest)
    ways = {cell: 1 for cell, ch in enumerate(letters) if ch == first}
    for wanted in rest:
        following: dict[int, int] = {}
        for cell, amount in ways.items():
            for nxt in neighbors[cell]:
                if letters[nxt] == wanted:
                    following[nxt] = following.get(nxt, 0) + amount
        ways = following
        if not ways:
            return 0
    return sum(ways.values())


# ---------------------------------------------------------------------------
# Variant 5: many words on one board
# ---------------------------------------------------------------------------

def find_words(
    board: Board,
    words: Iterable[str],
    *,
    diagonal: bool = False,
    allow_stay: bool = False,
) -> list[str]:
    """Return the words that can be traced, in input order, each one once.

    A trie merges equal prefixes, so each different prefix needs one frontier.
    """
    letters, rows, cols = _read_board(board)
    if isinstance(words, str):
        raise ValueError("words must be a collection of strings, not one string")
    ordered: list[str] = []
    for word in words:
        _check_word(word)
        ordered.append(word)
    ordered = list(dict.fromkeys(ordered))  # drop repeats and keep the order

    children: list[dict[str, int]] = [{}]
    end_word: dict[int, str] = {}  # trie node -> the word that ends there
    for word in ordered:
        node = 0
        for ch in word:
            if ch not in children[node]:
                children[node][ch] = len(children)
                children.append({})
            node = children[node][ch]
        end_word[node] = word

    neighbors = _neighbor_table(rows, cols, diagonal, allow_stay)
    cells_of: dict[str, set[int]] = {}
    for cell, ch in enumerate(letters):
        cells_of.setdefault(ch, set()).add(cell)

    found: set[str] = set()
    if 0 in end_word:
        found.add("")
    stack: list[tuple[int, set[int]]] = [
        (child, cells_of.get(ch, set())) for ch, child in children[0].items()
    ]
    while stack:
        node, frontier = stack.pop()
        if not frontier:
            continue  # no longer word with this prefix can be traced
        if node in end_word:
            found.add(end_word[node])
        if children[node]:
            reached = {nxt for cell in frontier for nxt in neighbors[cell]}
            for ch, child in children[node].items():
                stack.append((child, reached & cells_of.get(ch, set())))
    return [word for word in ordered if word in found]


# ---------------------------------------------------------------------------
# Variant 6: the usual rule, where a cell is used at most once
# ---------------------------------------------------------------------------

def word_exists_no_reuse(
    board: Board, word: str, *, diagonal: bool = False
) -> bool:
    """Return True when the word can be traced with no cell used twice.

    The rest of the search now depends on the cells already used, so this is
    backtracking with exponential worst-case time. The stack is explicit.
    """
    letters, rows, cols = _read_board(board)
    _check_word(word)
    if not word:
        return True
    if Counter(word) - Counter(letters):
        return False  # the word needs more copies of a letter than exist
    neighbors = _neighbor_table(rows, cols, diagonal, False)
    for start, ch in enumerate(letters):
        if ch != word[0]:
            continue
        path = [start]
        used = {start}
        choices = [iter(neighbors[start])]
        while path:
            if len(path) == len(word):
                return True
            for nxt in choices[-1]:
                if nxt not in used and letters[nxt] == word[len(path)]:
                    path.append(nxt)
                    used.add(nxt)
                    choices.append(iter(neighbors[nxt]))
                    break
            else:  # no choice is left here, so step back
                choices.pop()
                used.remove(path.pop())
    return False
