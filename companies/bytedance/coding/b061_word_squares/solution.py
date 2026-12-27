"""b061: build every word square.

A word square of side L has L rows of L letters, and row k spells the same word as
column k. The search fills rows from the top. A prefix tree finds the words that can
go in the next row, and it also checks that every later column can still become a word.

Every function is iterative, so the word length is not limited by Python's recursion limit.
"""
from __future__ import annotations

import sys
from collections import Counter
from collections.abc import Iterable, Iterator
from itertools import islice

Square = list[str]


class _PrefixTree:
    """A prefix tree over sorted, distinct words of equal length. Node 0 is the root.

    In a sorted list, the words that share a prefix sit next to each other. A node
    therefore stores only the start and end of its slice, and it needs no word list.
    """

    def __init__(self, words: list[str]) -> None:
        self.children: list[dict[str, int]] = [{}]
        self.start: list[int] = [0]
        self.end: list[int] = [len(words)]
        for index, word in enumerate(words):
            node = 0
            for letter in word:
                child = self.children[node].get(letter)
                if child is None:
                    child = len(self.children)
                    self.children[node][letter] = child
                    self.children.append({})
                    self.start.append(index)
                    self.end.append(index)
                node = child
                self.end[node] = index + 1

    def positions(self, node: int) -> range:
        """Return the sorted positions of the words below this node."""
        return range(self.start[node], self.end[node])

    def advance(self, nodes: tuple[int, ...], word: str) -> tuple[int, ...] | None:
        """Place `word` in the next row and move every later column down one letter.

        nodes[0] is the column that this row mirrors, and nodes[j] is the column j
        places to its right. The result drops nodes[0], because that column is now
        complete. It is None when some later column has a prefix that no word has.
        """
        row = len(word) - len(nodes)
        moved = []
        for offset in range(1, len(nodes)):
            child = self.children[nodes[offset]].get(word[row + offset])
            if child is None:
                return None
            moved.append(child)
        return tuple(moved)


def _checked(words: Iterable[str], same_length: bool = True) -> list[str]:
    """Return the words as a list, or raise ValueError when the input is not valid."""
    if isinstance(words, str) or not isinstance(words, Iterable):
        raise ValueError("words must be a collection of strings")
    checked = list(words)
    for word in checked:
        if not isinstance(word, str) or not word:
            raise ValueError("every word must be a non-empty string")
        if same_length and len(word) != len(checked[0]):
            raise ValueError("all words must have the same length")
    return checked


def _search(
    words: list[str], supply: Counter[str] | None = None, top: str | None = None
) -> Iterator[Square]:
    """Yield squares in dictionary order. `words` must be sorted, distinct and valid.

    `supply` limits how often each word may be used, and None means no limit.
    `top` fixes the first row, and it must be in `words`.
    """
    if not words:
        return
    side = len(words[0])
    tree = _PrefixTree(words)
    square: Square = []
    # columns[k] describes columns k to side - 1 after k rows are placed.
    columns: list[tuple[int, ...]] = [(0,) * side]
    if top is None:
        choices = [iter(tree.positions(0))]
    else:
        choices = [iter([words.index(top)])]

    while choices:
        position = next(choices[-1], None)
        if position is None:  # This row has no choice left, so undo the row above.
            choices.pop()
            columns.pop()
            if square:
                removed = square.pop()
                if supply is not None:
                    supply[removed] += 1
            continue
        word = words[position]
        if supply is not None and supply[word] == 0:
            continue
        moved = tree.advance(columns[-1], word)
        if moved is None:
            continue
        if not moved:  # The last row is placed.
            yield [*square, word]
            continue
        square.append(word)
        if supply is not None:
            supply[word] -= 1
        columns.append(moved)
        choices.append(iter(tree.positions(moved[0])))


def word_squares(words: Iterable[str]) -> list[Square]:
    """Base problem: return every word square, and allow a word to fill many rows."""
    return list(_search(sorted(set(_checked(words)))))


def word_squares_no_reuse(words: Iterable[str]) -> list[Square]:
    """Variant 1: a word fills at most as many rows as it has copies in the input."""
    supply = Counter(_checked(words))
    return list(_search(sorted(supply), supply=supply))


def word_rectangles(
    row_words: Iterable[str], column_words: Iterable[str]
) -> list[Square]:
    """Variant 2: return every grid whose rows and columns come from two given lists.

    The grid has one row per letter of a column word and one column per letter of a
    row word. The search fills one cell at a time, and it tries only the letters that
    both the current row and the current column can take.
    """
    rows = sorted(set(_checked(row_words)))
    columns = sorted(set(_checked(column_words)))
    if not rows or not columns:
        return []
    width, height = len(rows[0]), len(columns[0])
    row_tree, column_tree = _PrefixTree(rows), _PrefixTree(columns)

    letters: list[str] = []  # The filled cells, from left to right and top to bottom.
    row_nodes = [0]  # row_nodes[i] is the row's node just before cell i is filled.
    column_nodes = [[0] for _ in range(width)]  # One stack of nodes per column.

    def cell_choices() -> Iterator[str]:
        in_row = row_tree.children[row_nodes[-1]]
        in_column = column_tree.children[column_nodes[len(letters) % width][-1]]
        return iter(sorted(in_row.keys() & in_column.keys()))

    found: list[Square] = []
    choices = [cell_choices()]
    while choices:
        letter = next(choices[-1], None)
        if letter is None:  # This cell has no choice left, so undo the cell before it.
            choices.pop()
            row_nodes.pop()
            if letters:
                letters.pop()
                column_nodes[len(letters) % width].pop()
            continue
        column = len(letters) % width
        if len(letters) + 1 == width * height:
            text = "".join(letters) + letter
            found.append([text[i : i + width] for i in range(0, len(text), width)])
            continue
        next_row_node = row_tree.children[row_nodes[-1]][letter]
        column_node = column_tree.children[column_nodes[column][-1]][letter]
        letters.append(letter)
        column_nodes[column].append(column_node)
        row_nodes.append(0 if column == width - 1 else next_row_node)
        choices.append(cell_choices())
    return found


def word_squares_mixed_lengths(words: Iterable[str]) -> list[Square]:
    """Variant 3: words may differ in length, and each square uses a single length."""
    groups: dict[int, set[str]] = {}
    for word in _checked(words, same_length=False):
        groups.setdefault(len(word), set()).add(word)
    return [sq for size in sorted(groups) for sq in _search(sorted(groups[size]))]


def word_squares_with_top(words: Iterable[str], top: str) -> list[Square]:
    """Variant 4: return the squares whose first row is `top`."""
    if not isinstance(top, str) or not top:
        raise ValueError("top must be a non-empty string")
    distinct = set(_checked(words))
    if top not in distinct:
        return []
    return list(_search(sorted(distinct), top=top))


def first_word_squares(words: Iterable[str], limit: int) -> list[Square]:
    """Variant 5: return the first `limit` squares in dictionary order, then stop."""
    if isinstance(limit, bool) or not isinstance(limit, int) or limit < 0:
        raise ValueError("limit must be a non-negative integer")
    squares = _search(sorted(set(_checked(words))))
    return list(islice(squares, min(limit, sys.maxsize)))  # islice refuses more


def count_word_squares(words: Iterable[str]) -> int:
    """Variant 6: return only the number of squares, with reuse allowed.

    The ways to finish a square depend only on the prefixes of the columns that are
    still open. Partial squares with the same open prefixes are counted together.
    """
    distinct = sorted(set(_checked(words)))
    if not distinct:
        return 0
    side = len(distinct[0])
    tree = _PrefixTree(distinct)
    layer: Counter[tuple[int, ...]] = Counter({(0,) * side: 1})
    for _ in range(side):
        next_layer: Counter[tuple[int, ...]] = Counter()
        for nodes, ways in layer.items():
            for position in tree.positions(nodes[0]):
                moved = tree.advance(nodes, distinct[position])
                if moved is not None:
                    next_layer[moved] += ways
        layer = next_layer
    return layer[()]


def is_word_square(rows: list[str]) -> bool:
    """Variant 7: check that row k and column k match, when rows may differ in length."""
    if not isinstance(rows, (list, tuple)):
        raise ValueError("rows must be a list of strings")
    if any(not isinstance(row, str) for row in rows):
        raise ValueError("every row must be a string")
    for r, row in enumerate(rows):
        for c, letter in enumerate(row):
            # The mirror cell (c, r) must exist and hold the same letter.
            if c >= len(rows) or r >= len(rows[c]) or rows[c][r] != letter:
                return False
    return True
