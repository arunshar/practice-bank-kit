"""Word search on a letter grid.

word_exists and find_word_path trace one word with depth-first search and
backtracking. find_words traces many words at once with a shared trie. All
searches keep an explicit stack, so long words do not hit the recursion limit,
and none of them writes to the board.
"""

from collections import Counter
from typing import Any, Dict, Iterable, Iterator, List, Optional, Sequence, Set, Tuple

Board = Sequence[Sequence[str]]
Cell = Tuple[int, int]
Trie = Dict[str, Any]

_END = "$"


def word_exists(board: Board, word: str) -> bool:
    """Return True when a path of side-adjacent, distinct cells spells word."""
    return find_word_path(board, word) is not None


def find_word_path(board: Board, word: str) -> Optional[List[Cell]]:
    """Return the smallest path that spells word, or None when there is none.

    Paths are compared as lists of (row, column) pairs.
    """
    counts = _count_letters(board)
    _check_word(word)
    if not _has_letters(counts, word):
        return None
    # Fewer starting cells match when the search begins at the rarer end.
    if counts[word[-1]] < counts[word[0]]:
        path = _trace(board, word[::-1])
        return path[::-1] if path is not None else None
    return _trace(board, word)


def find_words(board: Board, words: Iterable[str]) -> List[str]:
    """Return each word the board can spell, once, in first-appearance order."""
    counts = _count_letters(board)
    if isinstance(words, str):
        raise ValueError("words must be a collection of strings")
    unique = []
    seen: Set[str] = set()
    for word in words:
        _check_word(word)
        if word not in seen:
            seen.add(word)
            unique.append(word)

    trie: Trie = {}
    for word in unique:
        if _has_letters(counts, word):
            node = trie
            for letter in word:
                node = node.setdefault(letter, {})
            node[_END] = word

    found = _search_trie(board, trie)
    return [word for word in unique if word in found]


def _trace(board: Board, word: str) -> Optional[List[Cell]]:
    """Return the first path that spells word, scanning cells in row order."""
    for start in _all_cells(board):
        if board[start[0]][start[1]] != word[0]:
            continue
        path = [start]
        on_path = {start}
        pending = [_neighbors(board, start)]
        while path:
            if len(path) == len(word):
                return path
            for cell in pending[-1]:
                if cell not in on_path and board[cell[0]][cell[1]] == word[len(path)]:
                    path.append(cell)
                    on_path.add(cell)
                    pending.append(_neighbors(board, cell))
                    break
            else:
                pending.pop()
                on_path.remove(path.pop())
    return None


def _search_trie(board: Board, trie: Trie, found: Set[str] = set()) -> Set[str]:
    """Walk the board and the trie together and return the words reached."""
    for start in _all_cells(board):
        letter = board[start[0]][start[1]]
        if letter not in trie:
            continue
        path = [start]
        on_path = {start}
        nodes = [trie, trie[letter]]
        pending = [_neighbors(board, start)]
        while path:
            node = nodes[-1]
            word = node.pop(_END, None)
            if word is not None:
                found.add(word)
            for cell in pending[-1]:
                letter = board[cell[0]][cell[1]]
                if cell not in on_path and letter in node:
                    path.append(cell)
                    on_path.add(cell)
                    nodes.append(node[letter])
                    pending.append(_neighbors(board, cell))
                    break
            else:
                pending.pop()
                nodes.pop()
                row, col = path.pop()
                on_path.remove((row, col))
                # Drop finished branches so later starts skip them.
                if not node:
                    del nodes[-1][board[row][col]]
    return found


def _all_cells(board: Board) -> Iterator[Cell]:
    for row in range(len(board)):
        for col in range(len(board[0])):
            yield row, col


def _neighbors(board: Board, cell: Cell) -> Iterator[Cell]:
    """Yield the side neighbors in the order up, left, right, down."""
    row, col = cell
    for r, c in ((row - 1, col), (row, col - 1), (row, col + 1), (row + 1, col)):
        if 0 <= r < len(board) and 0 <= c < len(board[0]):
            yield r, c


def _has_letters(counts: Dict[str, int], word: str) -> bool:
    """Return True when the board holds enough copies of every letter."""
    return all(counts.get(letter, 0) >= n for letter, n in Counter(word).items())


def _count_letters(board: Board) -> Dict[str, int]:
    """Validate the board and return how often each character appears."""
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


def _check_word(word: str) -> None:
    if not isinstance(word, str) or word == "":
        raise ValueError("word must be a nonempty string")
