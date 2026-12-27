"""o015: walk over IPv4 and IPv6 addresses, alone or inside a CIDR block.

IPV4Iterator    Parts 1 to 4: forward, reverse, CIDR block, step and batch
IPV6Iterator    the same walk for IPv6
expand_ipv6     the full eight-group form of an IPv6 address
cidr_bounds     first and last address of an IPv4 block
cidr_contains   is an address in a block
cidrs_overlap   do two blocks share an address
range_to_cidrs  the shortest list of blocks that covers a range exactly
"""

from __future__ import annotations

from collections.abc import Callable

_ASCII_DIGITS = frozenset("0123456789")
_HEX_DIGITS = frozenset("0123456789abcdefABCDEF")


# ---------- text to integer and back ----------

def _parse_decimal(text: str, largest: int) -> int:
    """Read a plain decimal number in [0, largest] with no leading zero."""
    # The length test comes first, so a huge string is never converted.
    if not 1 <= len(text) <= 3 or not _ASCII_DIGITS.issuperset(text):
        raise ValueError(f"not a plain decimal number: {text!r}")
    if len(text) > 1 and text[0] == "0":
        raise ValueError(f"leading zero: {text!r}")
    value = int(text)
    if value > largest:
        raise ValueError(f"{value} is above {largest}")
    return value


def _parse_ipv4(text: str) -> int:
    parts = text.split(".")
    if len(parts) != 4:
        raise ValueError(f"an IPv4 address needs four numbers: {text!r}")
    value = 0
    for part in parts:
        value = (value << 8) | _parse_decimal(part, 255)
    return value


def _format_ipv4(value: int) -> str:
    return ".".join(str((value >> shift) & 255) for shift in (24, 16, 8, 0))


def _parse_groups(text: str) -> list[int]:
    """Read hex groups separated by single colons. Empty text has no groups."""
    if not text:
        return []
    groups = []
    for part in text.split(":"):
        if not 1 <= len(part) <= 4 or not _HEX_DIGITS.issuperset(part):
            raise ValueError(f"bad IPv6 group: {part!r}")
        groups.append(int(part, 16))
    return groups


def _parse_ipv6(text: str) -> int:
    head, gap, tail = text.partition("::")
    left, right = _parse_groups(head), _parse_groups(tail)
    missing = 8 - len(left) - len(right)
    # With "::" at least one group is missing. Without it none may be missing.
    if (missing < 1) if gap else (missing != 0):
        raise ValueError(f"wrong number of IPv6 groups: {text!r}")
    value = 0
    for group in left + [0] * missing + right:
        value = (value << 16) | group
    return value


def _ipv6_groups(value: int) -> list[int]:
    return [(value >> shift) & 0xFFFF for shift in range(112, -1, -16)]


def _format_ipv6(value: int) -> str:
    groups = _ipv6_groups(value)
    best_start, best_length = 0, 0
    run = 0
    for index, group in enumerate(groups):
        run = run + 1 if group == 0 else 0
        if run > best_length:  # strict, so the leftmost longest run wins
            best_start, best_length = index - run + 1, run
    words = [format(group, "x") for group in groups]
    if best_length < 2:
        return ":".join(words)
    return (":".join(words[:best_start]) + "::"
            + ":".join(words[best_start + best_length:]))


def _block(seed: int, prefix: int, width: int) -> tuple[int, int]:
    """Lowest and highest address that share the first prefix bits of seed."""
    host_bits = width - prefix
    low = (seed >> host_bits) << host_bits
    return low, low + (1 << host_bits) - 1


def _whole_number(value: object, smallest: int, name: str) -> int:
    if isinstance(value, bool) or not isinstance(value, int) or value < smallest:
        raise ValueError(f"{name} must be an integer of at least {smallest}")
    return value


# ---------- Parts 1 to 4 ----------

class _Walk:
    """The walk itself, on integers. The caller supplies the width and the text format."""

    def __init__(self, ip_or_cidr: str, reverse: bool, step: int, width: int,
                 parse: Callable[[str], int], format_address: Callable[[int], str]) -> None:
        step = _whole_number(step, 1, "step")
        address, slash, prefix_text = ip_or_cidr.partition("/")
        self._cursor = parse(address)
        # A bare address walks the whole space, which is the block of prefix 0.
        prefix = _parse_decimal(prefix_text, width) if slash else 0
        self._low, self._high = _block(self._cursor, prefix, width)
        self._move = -step if reverse else step
        self._format = format_address

    def advance(self) -> str:
        """Return the next address as text, or raise StopIteration at the end."""
        # The cursor stays outside the range once it leaves, so the end is final.
        if not self._low <= self._cursor <= self._high:
            raise StopIteration
        current = self._cursor
        self._cursor += self._move
        return self._format(current)

    def take(self, size: int) -> list[str]:
        """Return up to size further addresses."""
        size = _whole_number(size, 0, "size")
        batch: list[str] = []
        while len(batch) < size:
            try:
                batch.append(self.advance())
            except StopIteration:
                break
        return batch


class IPV4Iterator:
    """Return IPv4 addresses as text, starting with the given one.

    The input is "a.b.c.d" or "a.b.c.d/prefix". The walk goes up, or down when
    reverse is true, moves by step, and ends at the edge of the block. A bare
    address uses the whole IPv4 space. Bad input raises ValueError.
    """

    def __init__(self, ip_or_cidr: str, reverse: bool = False, step: int = 1) -> None:
        self._walk = _Walk(ip_or_cidr, reverse, step, 32, _parse_ipv4, _format_ipv4)

    def __iter__(self) -> "IPV4Iterator":
        """Return the iterator itself."""
        return self

    def __next__(self) -> str:
        """Return the next address as text, or raise StopIteration at the end."""
        return self._walk.advance()

    def next_batch(self, size: int) -> list[str]:
        """Return up to size further addresses, or [] when none are left.

        Raise ValueError when size is not an integer of at least 0.
        """
        return self._walk.take(size)


class IPV6Iterator:
    """Return IPv6 addresses as short lowercase text, starting with the given one.

    The input is an IPv6 address with an optional "/prefix" from 0 to 128. The
    other rules match IPV4Iterator. Bad input raises ValueError.
    """

    def __init__(self, ip_or_cidr: str, reverse: bool = False, step: int = 1) -> None:
        self._walk = _Walk(ip_or_cidr, reverse, step, 128, _parse_ipv6, _format_ipv6)

    def __iter__(self) -> "IPV6Iterator":
        """Return the iterator itself."""
        return self

    def __next__(self) -> str:
        """Return the next address as text, or raise StopIteration at the end."""
        return self._walk.advance()

    def next_batch(self, size: int) -> list[str]:
        """Return up to size further addresses, or [] when none are left.

        Raise ValueError when size is not an integer of at least 0.
        """
        return self._walk.take(size)


def expand_ipv6(text: str) -> str:
    """Return the address as eight groups of four lowercase hex digits.

    Raise ValueError when the text is not a valid IPv6 address.
    """
    return ":".join(format(group, "04x") for group in _ipv6_groups(_parse_ipv6(text)))


# ---------- containment, overlap, range to blocks ----------

def _cidr_interval(cidr: str) -> tuple[int, int]:
    address, slash, prefix_text = cidr.partition("/")
    if not slash:
        raise ValueError(f"a CIDR block needs a prefix: {cidr!r}")
    return _block(_parse_ipv4(address), _parse_decimal(prefix_text, 32), 32)


def cidr_bounds(cidr: str) -> tuple[str, str]:
    """Return the first and the last address of an IPv4 block as text.

    Raise ValueError on bad input or a missing prefix.
    """
    low, high = _cidr_interval(cidr)
    return _format_ipv4(low), _format_ipv4(high)


def cidr_contains(cidr: str, ip: str) -> bool:
    """Return True when the IPv4 address ip is in the block cidr.

    Raise ValueError on bad input.
    """
    low, high = _cidr_interval(cidr)
    return low <= _parse_ipv4(ip) <= high


def cidrs_overlap(first: str, second: str) -> bool:
    """Return True when the two IPv4 blocks share at least one address.

    Raise ValueError on bad input.
    """
    first_low, first_high = _cidr_interval(first)
    second_low, second_high = _cidr_interval(second)
    return first_low <= second_high and second_low <= first_high


def range_to_cidrs(first_ip: str, last_ip: str) -> list[str]:
    """Return the shortest ascending list of blocks that covers the range exactly.

    Both ends are included. Raise ValueError on bad input, or when first_ip is
    above last_ip.
    """
    start, last = _parse_ipv4(first_ip), _parse_ipv4(last_ip)
    if start > last:
        raise ValueError("the first address is above the last address")
    blocks: list[str] = []
    while start <= last:
        # Double the block while it stays aligned at start and fits the range.
        # A start of 0 is aligned to every size, and the range check stops it.
        size, prefix = 1, 32
        while start % (2 * size) == 0 and start + 2 * size - 1 <= last:
            size *= 2
            prefix -= 1
        blocks.append(f"{_format_ipv4(start)}/{prefix}")
        start += size
    return blocks
