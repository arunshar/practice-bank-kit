"""g146: build a Huffman tree from symbol counts, then encode and decode with it."""

from __future__ import annotations

import heapq
from collections import deque
from collections.abc import Iterable, Mapping, Sequence


class HuffmanNode:
    """One node of the tree.

    A leaf has a symbol and no children. An inner node has two children and no symbol.
    The weight of a leaf is its count. The weight of an inner node is the sum of the
    weights of its two children.
    """

    __slots__ = ("weight", "symbol", "left", "right")

    def __init__(
        self,
        weight: int,
        symbol: str | None = None,
        left: HuffmanNode | None = None,
        right: HuffmanNode | None = None,
    ) -> None:
        self.weight = weight
        self.symbol = symbol
        self.left = left
        self.right = right

    def __repr__(self) -> str:
        return f"HuffmanNode(weight={self.weight}, symbol={self.symbol!r})"


def _require_count(count: int) -> None:
    """Raise ValueError unless count is an integer of at least 1."""
    if not isinstance(count, int) or count < 1:
        raise ValueError(f"a count must be an integer of at least 1, got {count!r}")


def build_huffman_tree(frequencies: Mapping[str, int]) -> HuffmanNode | None:
    """Return the root of an optimal code tree, or None when there are no symbols.

    Raise ValueError when a count is not an integer of at least 1.
    """
    heap: list[tuple[int, int, HuffmanNode]] = []
    for order, (symbol, count) in enumerate(frequencies.items()):
        _require_count(count)
        # order breaks ties, so the heap never has to compare two nodes.
        heap.append((count, order, HuffmanNode(count, symbol)))
    if not heap:
        return None
    heapq.heapify(heap)
    order = len(heap)
    while len(heap) > 1:
        light, _, left = heapq.heappop(heap)
        heavy, _, right = heapq.heappop(heap)
        parent = HuffmanNode(light + heavy, left=left, right=right)
        heapq.heappush(heap, (parent.weight, order, parent))
        order += 1
    return heap[0][2]


def code_table(root: HuffmanNode | None) -> dict[str, str]:
    """Return the bit string of each symbol, with 0 for left and 1 for right.

    A tree with a single leaf gives that symbol the code "0".
    """
    if root is None:
        return {}
    if root.left is None:
        return {root.symbol: "0"}
    codes: dict[str, str] = {}
    waiting = [(root, "")]  # an explicit stack, because the tree can be very deep
    while waiting:
        node, bits = waiting.pop()
        if node.left is None:
            codes[node.symbol] = bits
        else:
            waiting.append((node.right, bits + "1"))
            waiting.append((node.left, bits + "0"))
    return codes


def huffman_codes(frequencies: Mapping[str, int]) -> dict[str, str]:
    """Return an optimal prefix-code map for the counts.

    Raise ValueError when a count is not an integer of at least 1.
    """
    return code_table(build_huffman_tree(frequencies))


def encode(symbols: Iterable[str], codes: Mapping[str, str]) -> str:
    """Return the bits of all the symbols in order.

    Raise ValueError when a symbol has no code.
    """
    pieces = []
    for symbol in symbols:
        if symbol not in codes:
            raise ValueError(f"no code for symbol {symbol!r}")
        pieces.append(codes[symbol])
    return "".join(pieces)


def decode(bits: str, root: HuffmanNode | None) -> list[str]:
    """Return the symbols that the bits stand for.

    Raise ValueError when the bits cannot come from this tree.
    """
    symbols: list[str] = []
    node = root
    for bit in bits:
        if node is None or bit not in ("0", "1"):
            raise ValueError("the bits do not match this tree")
        if node.left is not None:
            node = node.left if bit == "0" else node.right
        elif bit != "0":  # the root is the only leaf, and its code is "0"
            raise ValueError("the bits do not match this tree")
        if node.left is None:
            symbols.append(node.symbol)
            node = root
    if node is not root:
        raise ValueError("the bits end in the middle of a code")
    return symbols


def canonical_codes(lengths: Mapping[str, int]) -> dict[str, str]:
    """Return a prefix-code map that depends only on the code length of each symbol.

    Shorter codes come first, and symbols with equal lengths follow alphabetical order.
    Raise ValueError when a length is below 1 or when no prefix code has these lengths.
    """
    codes: dict[str, str] = {}
    value = previous = 0
    for symbol, length in sorted(lengths.items(), key=lambda item: (item[1], item[0])):
        if length < 1:
            raise ValueError("a code length must be at least 1")
        value <<= length - previous
        if value >= 1 << length:
            raise ValueError("no prefix code has these lengths")
        codes[symbol] = format(value, f"0{length}b")
        value += 1
        previous = length
    return codes


def min_total_bits_sorted(counts: Sequence[int]) -> int:
    """Return the fewest bits for a text, given its counts from smallest to largest.

    Raise ValueError when a count is not an integer of at least 1, or when the counts
    are out of order. A single symbol needs one bit each time.
    """
    for i, count in enumerate(counts):
        _require_count(count)
        if i > 0 and counts[i - 1] > count:
            raise ValueError("the counts must be sorted")
    if len(counts) < 2:
        return sum(counts)
    merged: deque[int] = deque()  # sums of pairs, which are also made in sorted order
    used = 0

    def take_smallest() -> int:
        nonlocal used
        if merged and (used == len(counts) or merged[0] < counts[used]):
            return merged.popleft()
        used += 1
        return counts[used - 1]

    total = 0
    for _ in range(len(counts) - 1):
        pair = take_smallest() + take_smallest()
        total += pair
        merged.append(pair)
    return total
