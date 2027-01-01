"""b076: find the dictionary words that can be traced on a letter board.

Base problem: findWords. Variant 2: find_word_paths. Variant 3: find_words_with_reuse.
Follow-up 2: words_worth_searching.

Shared rules:
  * Neighbors share a side. diagonal=True adds the cells that touch at a corner.
  * The board does not wrap around, and one trace uses each cell at most once.
  * Each word is reported once, in the order of its first appearance in the word list.
  * An empty board or an empty word list gives an empty result.
  * An empty word, a ragged board or a cell that is not one character raises ValueError.
"""
from __future__ import annotations

from collections import Counter
from collections.abc import Iterable, Iterator, Sequence
from dataclasses import dataclass

Cell = tuple[int, int]

_SIDES = ((-1, 0), (0, 1), (1, 0), (0, -1))
_CORNERS = ((-1, -1), (-1, 1), (1, 1), (1, -1))


class TrieNode:
    """One prefix. word holds the full word when a word that is still wanted ends here."""

    __slots__ = ("children", "word")

    def __init__(self) -> None:
        self.children: dict[str, TrieNode] = {}
        self.word: str | None = None


def build_trie(words: Iterable[str]) -> TrieNode:
    """Insert every word into a new trie and return the root."""
    root = TrieNode()
    for word in words:
        node = root
        for letter in word:
            node = node.children.setdefault(letter, TrieNode())
        node.word = word
    return root


def _checked_words(words: Iterable[str]) -> list[str]:
    """Return the distinct words in first-seen order. Reject empty words."""
    listed = list(words)
    if any(not isinstance(word, str) or not word for word in listed):
        raise ValueError("every word must be a non-empty string")
    return list(dict.fromkeys(listed))


def _checked_board(board: Sequence[Sequence[str]]) -> list[list[str | None]]:
    """Return a private copy of the board as lists. Reject ragged boards and bad cells."""
    grid: list[list[str | None]] = [list(row) for row in board]
    for row in grid:
        if len(row) != len(grid[0]):
            raise ValueError("all board rows must have the same length")
        if any(not isinstance(cell, str) or len(cell) != 1 for cell in row):
            raise ValueError("every board cell must hold exactly one character")
    return grid


def _neighbors(grid: list[list[str | None]], row: int, col: int, diagonal: bool) -> Iterator[Cell]:
    """Yield the cells that touch (row, col). The bounds check stops negative indices."""
    for d_row, d_col in _SIDES + _CORNERS if diagonal else _SIDES:
        r, c = row + d_row, col + d_col
        if 0 <= r < len(grid) and 0 <= c < len(grid[0]):
            yield r, c


@dataclass(slots=True)
class _Frame:
    """One cell of the current trace, with what is needed to undo the step."""

    parent: TrieNode
    letter: str
    node: TrieNode
    row: int
    col: int
    todo: Iterator[Cell]  # neighbors that have not been tried yet


def find_word_paths(
    board: Sequence[Sequence[str]], words: Iterable[str], diagonal: bool = False
) -> dict[str, list[Cell]]:
    """Variant 2: return a dictionary from each traceable word to the cells of one valid trace."""
    # The word list goes into a trie (a tree of prefixes). A depth-first search starts at every
    # cell and walks the board and the trie together, so it stops as soon as no word has the
    # current prefix. Found words leave the trie, so finished branches are not searched again.
    # The search uses an explicit stack, so long words do not hit Python's recursion limit.
    # For R x C cells, S letters in the word list and longest word length L, the time is
    # O(S + R * C * 3^L) with side moves and O(S + R * C * 7^L) with diagonals. The space is
    # O(S + R * C).
    wanted = _checked_words(words)
    grid = _checked_board(board)
    root = build_trie(wanted)
    found: dict[str, list[Cell]] = {}
    trace: list[_Frame] = []

    def enter(parent: TrieNode, row: int, col: int) -> None:
        """Extend the trace with this cell when its letter continues a wanted prefix."""
        letter = grid[row][col]
        if letter is None:  # the current trace already uses this cell
            return
        node = parent.children.get(letter)
        if node is None:  # no wanted word has this prefix
            return
        grid[row][col] = None
        trace.append(_Frame(parent, letter, node, row, col, _neighbors(grid, row, col, diagonal)))
        if node.word is not None:
            found[node.word] = [(frame.row, frame.col) for frame in trace]
            node.word = None  # report each word once, but keep going for longer words

    for start in [(row, col) for row, line in enumerate(grid) for col in range(len(line))]:
        if not root.children:  # every word was found, or there was none
            break
        enter(root, *start)
        while trace:
            frame = trace[-1]
            step = next(frame.todo, None)
            if step is not None:
                enter(frame.node, *step)
                continue
            # Every neighbor was tried, so undo this cell.
            trace.pop()
            grid[frame.row][frame.col] = frame.letter
            if not frame.node.children:
                # Its own word was taken on entry, so nothing is left to find here.
                del frame.parent.children[frame.letter]
    return {word: found[word] for word in wanted if word in found}


def findWords(
    board: Sequence[Sequence[str]], words: Iterable[str], diagonal: bool = False
) -> list[str]:
    """Base problem: return the traceable words, each once, in the order of the word list."""
    return list(find_word_paths(board, words, diagonal))


def find_words_with_reuse(
    board: Sequence[Sequence[str]], words: Iterable[str], diagonal: bool = False
) -> list[str]:
    """Variant 3: return the words that can be traced when a trace may come back to a cell."""
    # The past of a trace no longer matters, so each prefix needs only the set of cells where it
    # can end. The time is O(S * R * C) for S letters in the word list, with no exponential part.
    wanted = _checked_words(words)
    grid = _checked_board(board)
    found: set[str] = set()

    starts: dict[str, set[Cell]] = {}
    for row, letters in enumerate(grid):
        for col, letter in enumerate(letters):
            starts.setdefault(letter, set()).add((row, col))

    # Each entry is a trie node and, by letter, the cells that can extend its prefix.
    stack = [(build_trie(wanted), starts)]
    while stack:
        node, reachable = stack.pop()
        for letter, child in node.children.items():
            ends = reachable.get(letter)
            if not ends:
                continue
            if child.word is not None:
                found.add(child.word)
            following: dict[str, set[Cell]] = {}
            for cell in ends:
                for row, col in _neighbors(grid, *cell, diagonal):
                    following.setdefault(grid[row][col], set()).add((row, col))
            stack.append((child, following))
    return [word for word in wanted if word in found]


def words_worth_searching(board: Sequence[Sequence[str]], words: Iterable[str]) -> list[str]:
    """Follow-up 2: return the words that need no more copies of a character than the board has.

    A kept word may still have no trace. Do not use this filter before find_words_with_reuse,
    because it is safe only when a trace uses each cell at most once.
    """
    available = Counter(cell for row in _checked_board(board) for cell in row)
    return [
        word
        for word in _checked_words(words)
        if all(available[letter] >= need for letter, need in Counter(word).items())
    ]
