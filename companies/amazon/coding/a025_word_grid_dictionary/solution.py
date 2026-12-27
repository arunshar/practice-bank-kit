"""a025: find every listed word that can be traced through a letter grid."""

from collections import Counter
from typing import Dict, Iterable, Iterator, List, Optional, Sequence, Set, Tuple

Board = Sequence[Sequence[str]]
Cell = Tuple[int, int]


def find_words(board: Board, words: Iterable[str]) -> List[str]:
    """Return every listed word that some path on the board spells.

    A path moves between side-adjacent cells and never repeats a cell.
    Each word appears once, in the order of its first appearance in words.
    The board and the list are left unchanged.
    Raise ValueError when the board is empty, ragged, or holds a cell that is
    not a one-character string, when a word is not a nonempty string, or when
    words is itself a single string.
    """
    words = _word_list(words)
    paths = _search(board, words)
    # dict.fromkeys removes repeats and keeps the first position of each word.
    return [word for word in dict.fromkeys(words) if word in paths]


def word_exists(board: Board, word: str) -> bool:
    """Return True when some path on the board spells the one given word.

    The path rules and the ValueError cases are the same as in find_words.
    """
    return word in _search(board, [word])


def find_word_paths(board: Board, words: Iterable[str]) -> Dict[str, List[Cell]]:
    """Return one valid path of (row, column) cells for each found word.

    The keys follow the order of find_words, and missing words have no key.
    Any valid path is accepted when a word has several.
    Raise ValueError for the same inputs as find_words.
    """
    words = _word_list(words)
    paths = _search(board, words)
    return {word: paths[word] for word in dict.fromkeys(words) if word in paths}


def _word_list(words: Iterable[str]) -> List[str]:
    """Copy the words, because a generator can be read only once."""
    if isinstance(words, str):
        raise ValueError("words must be a collection of strings")
    return list(words)


class _TrieNode:
    """One prefix of the word list."""

    __slots__ = ("children", "word")

    def __init__(self) -> None:
        self.children: Dict[str, "_TrieNode"] = {}
        self.word: Optional[str] = None  # set only where a whole word ends


def _search(board: Board, words: Sequence[str]) -> Dict[str, List[Cell]]:
    """Map each word on the board to the first path that the search meets."""
    counts = _letter_counts(board)
    root = _build_trie(words, counts)
    found: Dict[str, List[Cell]] = {}
    for row in range(len(board)):
        for col in range(len(board[0])):
            if not root.children:
                return found  # every word that could match is settled
            if board[row][col] in root.children:
                _walk_from(board, (row, col), root, found)
    return found


def _build_trie(words: Sequence[str], counts: Dict[str, int]) -> _TrieNode:
    """Store the words that the board has enough letters to spell."""
    root = _TrieNode()
    for word in words:
        if not isinstance(word, str) or not word:
            raise ValueError("every word must be a nonempty string")
        need = Counter(word)
        if any(counts.get(letter, 0) < k for letter, k in need.items()):
            continue
        node = root
        for letter in word:
            if letter not in node.children:
                node.children[letter] = _TrieNode()
            node = node.children[letter]
        node.word = word
    return root


def _walk_from(
    board: Board, start: Cell, root: _TrieNode, found: Dict[str, List[Cell]]
) -> None:
    """Run one depth-first search with an explicit stack.

    path[i], nodes[i + 1] and pending[i] describe the same step. The entry
    nodes[0] is the root, so nodes[-2] is the parent of the current node.
    """
    path: List[Cell] = []
    used: Set[Cell] = set()
    nodes: List[_TrieNode] = [root]
    pending: List[Iterator[Cell]] = []

    def enter(cell: Cell) -> None:
        node = nodes[-1].children[board[cell[0]][cell[1]]]
        path.append(cell)
        used.add(cell)
        nodes.append(node)
        pending.append(_neighbors(board, cell))
        if node.word is not None:
            found[node.word] = list(path)
            node.word = None  # a second path need not record it again

    enter(start)
    while path:
        children = nodes[-1].children
        # When no child is left, the search below this cell can stop early.
        step = next(
            (
                cell
                for cell in pending[-1]
                if cell not in used and board[cell[0]][cell[1]] in children
            ),
            None,
        ) if children else None
        if step is not None:
            enter(step)
            continue
        # Leave the cell, and drop the trie node when no word remains below it.
        row, col = path.pop()
        used.remove((row, col))
        pending.pop()
        node = nodes.pop()
        if not node.children:
            del nodes[-1].children[board[row][col]]


def _neighbors(board: Board, cell: Cell) -> Iterator[Cell]:
    """Yield the cells that share a side with the given cell."""
    row, col = cell
    if row > 0:
        yield row - 1, col
    if row + 1 < len(board):
        yield row + 1, col
    if col > 0:
        yield row, col - 1
    if col + 1 < len(board[0]):
        yield row, col + 1


def _letter_counts(board: Board) -> Dict[str, int]:
    """Validate the board and count each character on it."""
    if len(board) == 0 or len(board[0]) == 0:
        raise ValueError("the board must have at least one cell")
    counts: Dict[str, int] = {}
    for row in board:
        if len(row) != len(board[0]):
            raise ValueError("the board must be rectangular")
        for letter in row:
            if not isinstance(letter, str) or len(letter) != 1:
                raise ValueError("every cell must hold one character")
            counts[letter] = counts.get(letter, 0) + 1
    return counts
