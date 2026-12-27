"""f044: decide whether one word can be traced through a letter grid."""

from collections import Counter
from typing import Dict, Iterable, Iterator, List, Optional, Sequence, Set, Tuple

Board = Sequence[Sequence[str]]
Cell = Tuple[int, int]


def word_exists(board: Board, word: str, *, diagonal: bool = False) -> bool:
    """Return True when some path of side-adjacent cells spells the word.

    With diagonal=True, cells that share only a corner are adjacent too.
    A path never uses the same cell twice, and the board is left unchanged.
    Raise ValueError when the board is empty, ragged, or holds a cell that is
    not a one-character string, or when the word is not a nonempty string.
    """
    counts = _letter_counts(board)
    _validate_word(word)
    if not _has_enough_letters(counts, word):
        return False
    # A path read backward is also a path, so start from the rarer end.
    if counts[word[-1]] < counts[word[0]]:
        word = word[::-1]
    return _first_path(board, word, diagonal) is not None


def find_word_path(
    board: Board, word: str, *, diagonal: bool = False
) -> Optional[List[Cell]]:
    """Return the (row, column) cells of a path that spells the word.

    When several paths work, return the smallest one in Python list order.
    Return None when no path works. The diagonal flag works as in word_exists.
    Raise ValueError for the same inputs as word_exists.
    """
    counts = _letter_counts(board)
    _validate_word(word)
    if not _has_enough_letters(counts, word):
        return None
    return _first_path(board, word, diagonal)


def find_words(board: Board, words: Iterable[str]) -> List[str]:
    """Return every listed word that a path of side-adjacent cells spells.

    Each word appears once, in the order of its first appearance in words.
    The no-reuse rule applies inside one word, so two words may share cells.
    Raise ValueError for a bad board, for a word that is not a nonempty
    string, or when words is itself a single string.
    """
    counts = _letter_counts(board)
    if isinstance(words, str):
        raise ValueError("words must be a collection of strings, not one string")
    words = list(words)  # The words are read several times, so keep a copy.
    for word in words:
        _validate_word(word)

    root = _TrieNode()
    for word in words:
        if _has_enough_letters(counts, word):
            root.insert(word)

    found: Set[str] = set()
    for start in _cells(board):
        _collect_from(board, start, root, found)
    # dict.fromkeys removes repeats and keeps the first position of each word.
    return [word for word in dict.fromkeys(words) if word in found]


class _TrieNode:
    """One prefix of the word list."""

    __slots__ = ("children", "word")

    def __init__(self) -> None:
        self.children: Dict[str, "_TrieNode"] = {}
        self.word: Optional[str] = None  # Set only where a word ends.

    def insert(self, word: str) -> None:
        node = self
        for letter in word:
            node = node.children.setdefault(letter, _TrieNode())
        node.word = word


def _first_path(
    board: Board, word: str, diagonal: bool
) -> Optional[List[Cell]]:
    """Depth-first search with an explicit stack, so long words are safe."""
    for start in _cells(board):
        if board[start[0]][start[1]] != word[0]:
            continue
        path = [start]
        used = {start}
        # untried[i] yields the neighbors of path[i] that are not tried yet.
        untried = [_neighbors(board, start, diagonal)]
        while path:
            if len(path) == len(word):
                return path
            wanted = word[len(path)]
            for cell in untried[-1]:
                if cell not in used and board[cell[0]][cell[1]] == wanted:
                    path.append(cell)
                    used.add(cell)
                    untried.append(_neighbors(board, cell, diagonal))
                    break
            else:  # This cell is a dead end, so undo its mark and step back.
                untried.pop()
                used.remove(path.pop())
    return None


def _collect_from(
    board: Board, start: Cell, root: _TrieNode, found: Set[str]
) -> None:
    """Add to found every word that begins at start, and trim used-up nodes."""
    first = root.children.get(board[start[0]][start[1]])
    if first is None:
        return
    path = [start]
    used = {start}
    nodes = [root, first]  # nodes[i + 1] is the prefix that path[:i + 1] spells.
    untried = [_neighbors(board, start)]
    while path:
        node = nodes[-1]
        if node.word is not None:
            found.add(node.word)
            node.word = None  # One report is enough.
        for cell in untried[-1]:
            child = node.children.get(board[cell[0]][cell[1]])
            if child is not None and cell not in used:
                path.append(cell)
                used.add(cell)
                nodes.append(child)
                untried.append(_neighbors(board, cell))
                break
        else:
            untried.pop()
            nodes.pop()
            row, col = path.pop()
            used.remove((row, col))
            if not node.children:  # No unfound word lies below this prefix.
                del nodes[-1].children[board[row][col]]


def _cells(board: Board) -> Iterator[Cell]:
    for row in range(len(board)):
        for col in range(len(board[0])):
            yield row, col


def _neighbors(
    board: Board, cell: Cell, diagonal: bool = False
) -> Iterator[Cell]:
    """Yield the neighbors in increasing (row, column) order."""
    row, col = cell
    # Clamp the ranges, because index -1 would silently read the far border.
    for r in range(max(row - 1, 0), min(row + 2, len(board))):
        for c in range(max(col - 1, 0), min(col + 2, len(board[0]))):
            steps = abs(r - row) + abs(c - col)
            if steps == 1 or (diagonal and steps == 2):
                yield r, c


def _has_enough_letters(counts: Dict[str, int], word: str) -> bool:
    """A path uses distinct cells, so each letter needs that many cells."""
    return all(
        counts.get(letter, 0) >= need for letter, need in Counter(word).items()
    )


def _letter_counts(board: Board) -> Dict[str, int]:
    """Validate the board and count its letters in the same pass."""
    if isinstance(board, str) or len(board) == 0 or len(board[0]) == 0:
        raise ValueError("board must have at least one row and one column")
    counts: Dict[str, int] = {}
    for row in board:
        if len(row) != len(board[0]):
            raise ValueError("board rows must have equal length")
        for letter in row:
            if not isinstance(letter, str) or len(letter) != 1:
                raise ValueError("each cell must be a one-character string")
            counts[letter] = counts.get(letter, 0) + 1
    return counts


def _validate_word(word: str) -> None:
    if not isinstance(word, str) or word == "":
        raise ValueError("word must be a nonempty string")
