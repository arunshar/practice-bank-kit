"""Find every listed word that can be traced through a letter grid.

All words go into one trie, and an iterative depth-first search walks the grid
and the trie together. Finished trie branches are pruned as the search runs.
"""

from typing import Any, Dict, Iterable, Iterator, List, Sequence, Set, Tuple

Board = Sequence[Sequence[str]]
Cell = Tuple[int, int]
Trie = Dict[str, Any]

END = "$"
STEPS = ((-1, 0), (1, 0), (0, -1), (0, 1))


def find_words(board: Board, words: Iterable[str]) -> List[str]:
    """Return each word found on the board once, in order of first appearance."""
    return list(find_word_paths(board, words))


def word_exists(board: Board, word: str) -> bool:
    """Return True when some path on the board spells the word."""
    return word in _search(board, [word])


def find_word_paths(board: Board, words: Iterable[str]) -> Dict[str, List[Cell]]:
    """Map each found word to one valid path of (row, column) cells."""
    if isinstance(words, str):
        raise ValueError("words must be a collection of strings, not one string")
    words = list(words)
    found = _search(board, words)
    return {word: found[word] for word in dict.fromkeys(words) if word in found}


def _validate_board(board: Board) -> None:
    """Raise ValueError unless the board is a nonempty rectangle of characters."""
    if len(board) == 0 or len(board[0]) == 0:
        raise ValueError("board must contain at least one cell")
    width = len(board[0])
    for row in board:
        if len(row) != width:
            raise ValueError("board rows must all have the same length")
        for letter in row:
            if not isinstance(letter, str) or len(letter) != 1:
                raise ValueError("each cell must be a one-character string")


def _build_trie(words: Iterable[str], cell_count: int) -> Trie:
    """Build a nested-dict trie, where node[END] holds the completed word."""
    root: Trie = {}
    for word in words:
        if not isinstance(word, str) or not word:
            raise ValueError("each word must be a nonempty string")
        # A path never repeats a cell, so overly long words cannot match.
        if len(word) >= cell_count:
            continue
        node = root
        for letter in word:
            node = node.setdefault(letter, {})
        node[END] = word
    return root


def _search(board: Board, words: Iterable[str]) -> Dict[str, List[Cell]]:
    """Return one path for every word that appears on the board."""
    _validate_board(board)
    rows, cols = len(board), len(board[0])
    root = _build_trie(words, rows * cols)
    found: Dict[str, List[Cell]] = {}
    for row in range(rows):
        for col in range(cols):
            if not root:
                return found
            if board[row][col] in root:
                _explore(board, (row, col), root, found)
    return found


def _explore(
    board: Board, start: Cell, root: Trie, found: Dict[str, List[Cell]]
) -> None:
    """Search from one start cell with an explicit stack, so long words are safe."""
    path: List[Cell] = []
    visited: Set[Cell] = set()
    stack: List[Tuple[Trie, Trie, Iterator[Cell]]] = []

    def enter(cell: Cell, parent: Trie) -> None:
        node = parent[board[cell[0]][cell[1]]]
        path.append(cell)
        visited.add(cell)
        if END in node and node[END] not in found:
            found[node[END]] = list(path)
        stack.append((parent, node, _neighbors(board, cell)))

    enter(start, root)
    while stack:
        parent, node, neighbors = stack[-1]
        for cell in neighbors:
            if cell not in visited and board[cell[0]][cell[1]] in node:
                enter(cell, node)
                break
        else:
            stack.pop()
            row, col = path.pop()
            visited.remove((row, col))
            # Prune completed branches so later starts do not repeat the work.
            if not node or node.get(END) in found:
                del parent[board[row][col]]


def _neighbors(board: Board, cell: Cell) -> Iterator[Cell]:
    """Yield the in-bounds cells directly above, below, left and right."""
    row, col = cell
    for d_row, d_col in STEPS:
        r, c = row + d_row, col + d_col
        if 0 <= r < len(board) and 0 <= c < len(board[0]):
            yield r, c
