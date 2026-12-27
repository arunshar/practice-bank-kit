"""Count pairs of names that share no letters: base problem and variants."""

from __future__ import annotations

from collections import Counter
from collections.abc import Iterable, Sequence

_LOWERCASE = "abcdefghijklmnopqrstuvwxyz"
_ASCII_DIGITS = frozenset("0123456789")


def _name_mask(name: str, bit_of: dict[str, int]) -> int:
    """Return an integer whose set bits are the characters of the name."""
    mask = 0
    for char in name:
        bit = bit_of.get(char)
        if bit is None:
            raise ValueError(f"character {char!r} is outside the alphabet")
        mask |= bit
    return mask


def _bits(alphabet: str) -> dict[str, int]:
    return {char: 1 << i for i, char in enumerate(alphabet)}


def count_disjoint_pairs(names: Iterable[str]) -> int:
    """Return the number of index pairs i < j whose names share no letter.

    Equal names at different positions are different elements.
    Raise ValueError when a name is empty or holds a character outside a to z.
    """
    bit_of = _bits(_LOWERCASE)
    group_size: Counter[int] = Counter()
    for name in names:
        if not name:
            raise ValueError("a name must hold at least one letter")
        group_size[_name_mask(name, bit_of)] += 1

    # Two names in one group share all their letters, so only pairs of
    # different groups can count.
    groups = list(group_size.items())
    total = 0
    for i, (mask_a, size_a) in enumerate(groups):
        for j in range(i + 1, len(groups)):
            mask_b, size_b = groups[j]
            if mask_a & mask_b == 0:
                total += size_a * size_b
    return total


def _unique_names(names: Iterable[str]) -> list[str]:
    unique = list(dict.fromkeys(names))
    if "" in unique:
        raise ValueError("a name must hold at least one letter")
    return unique


def count_unique_name_pairs(names: Iterable[str]) -> int:
    """Return the number of unordered pairs of different names, compared as
    text, that share no letter. A repeated name counts once.

    Raise ValueError when a name is empty or holds a character outside a to z.
    """
    return count_disjoint_pairs(_unique_names(names))


def list_unique_name_pairs(names: Iterable[str]) -> list[tuple[str, str]]:
    """Return the unordered pairs of different names that share no letter.

    A repeated name is used once, at its first position. In each pair the name
    that appears first comes first. The pairs are ordered by the first position
    of their first name, and then by the first position of their second name.
    Raise ValueError when a name is empty or holds a character outside a to z.
    """
    unique = _unique_names(names)
    bit_of = _bits(_LOWERCASE)
    masks = [_name_mask(name, bit_of) for name in unique]
    pairs: list[tuple[str, str]] = []
    for i, mask in enumerate(masks):
        for j in range(i + 1, len(masks)):
            if mask & masks[j] == 0:
                pairs.append((unique[i], unique[j]))
    return pairs


def count_pairs_any_characters(names: Iterable[str]) -> int:
    """Return the number of index pairs i < j whose names share no character.

    Any character is allowed, and two characters match only when they are the
    same code point. An empty name shares nothing with any other name.
    Memory grows with the number of different characters in use.
    """
    # 1. Group the names by their set of characters.
    group_size = Counter(frozenset(name) for name in names)
    total_names = sum(group_size.values())

    # 2. Give every name a position, with the names of one group side by side.
    #    holders[c] has bit p set when the name at position p contains c.
    holders: dict[str, int] = {}
    # Digits are collected per character first, because setting one bit at a
    # time in a large integer would copy the integer each time.
    buffers: dict[str, bytearray] = {}
    position = 0
    byte_count = (total_names + 7) // 8
    for chars, size in group_size.items():
        for char in chars:
            buffer = buffers.get(char)
            if buffer is None:
                buffer = buffers[char] = bytearray(byte_count)
            for p in range(position, position + size):
                buffer[p >> 3] |= 1 << (p & 7)
        position += size
    for char, buffer in buffers.items():
        holders[char] = int.from_bytes(buffer, "little")

    # 3. The union of the holders of a group's characters marks every name
    #    that conflicts with the group. All other names are partners.
    ordered = 0
    for chars, size in group_size.items():
        conflicts = 0
        for char in chars:
            conflicts |= holders[char]
        ordered += size * (total_names - conflicts.bit_count())

    # 4. An empty name does not conflict with itself, so remove self pairs.
    #    Each real pair was seen from both sides.
    ordered -= group_size[frozenset()]
    return ordered // 2


def count_pairs_small_alphabet(names: Sequence[str], alphabet: str) -> int:
    """Return the number of index pairs i < j whose names share no character.

    An empty name shares nothing with any other name. The result must be fast
    for many different names when the alphabet has at most about 16 characters.
    Raise ValueError when the alphabet repeats a character, or when a name
    holds a character outside the alphabet.
    """
    if len(set(alphabet)) != len(alphabet):
        raise ValueError("the alphabet repeats a character")
    used = set().union(*names)
    if not used <= set(alphabet):
        raise ValueError("a name holds a character outside the alphabet")

    # Characters that no name uses would only double the table.
    kept = "".join(char for char in alphabet if char in used)
    bit_of = _bits(kept)
    masks = Counter(_name_mask(name, bit_of) for name in names)

    # within[s] starts as the number of names whose character set is s. After
    # the passes it is the number of names whose character set lies inside s.
    within = [0] * (1 << len(kept))
    for mask, size in masks.items():
        within[mask] = size
    for bit in bit_of.values():
        for s in range(len(within)):
            if s & bit:
                within[s] += within[s ^ bit]

    # The partners of a name are the names inside its complement.
    full = len(within) - 1
    ordered = sum(size * within[full ^ mask] for mask, size in masks.items())
    ordered -= masks[0]  # An empty name was paired with itself.
    return ordered // 2


def solve_text(text: str) -> str:
    """Return the answer line for the text input format, without a line break.

    Line 1 holds N, and line 2 holds N names. Only the space separates names.
    Raise ValueError when N is not a positive whole number in ASCII digits,
    when the number of names differs from N, when there is extra text after
    line 2, or when a name holds a character outside a to z.
    """
    # splitlines() and split() would also break on Unicode separators.
    lines = [line.removesuffix("\r") for line in text.split("\n")]
    header = lines[0].strip(" ")
    if not header or not set(header) <= _ASCII_DIGITS or int(header) < 1:
        raise ValueError("line 1 must hold a positive whole number")
    names = [name for name in lines[1].split(" ") if name] if len(lines) > 1 else []
    if any(line.strip(" ") for line in lines[2:]):
        raise ValueError("unexpected text after line 2")
    if len(names) != int(header):
        raise ValueError("the number of names differs from N")
    return str(count_disjoint_pairs(names))


if __name__ == "__main__":
    import sys

    print(solve_text(sys.stdin.read()))
