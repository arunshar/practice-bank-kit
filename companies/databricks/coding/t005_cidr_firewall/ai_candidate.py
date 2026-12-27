"""Ordered ALLOW and DENY firewall rules over IPv4 addresses and CIDR blocks.

The first rule that covers an address decides it, and an uncovered address is denied.

check_firewall and first_matching_rule scan the rules in order: O(n) per call.
IpFirewall parses its rules once and then scans them: O(n) per query.
check_firewall_cidr sweeps over the rule boundaries: O(n log n) per call.
PreparedFirewall runs the same sweep once: O(n log n) to build, O(log n) per query.
"""

from __future__ import annotations

from bisect import bisect_right
from collections.abc import Mapping, Sequence

ALLOW = "ALLOW"
DENY = "DENY"

_ASCII_DIGITS = frozenset("0123456789")

# A parsed rule is (is_allow, first address, last address), with both ends included.
_ParsedRule = tuple[bool, int, int]


# ---------- rules ----------

def _parse_rule(action: object, cidr: str) -> _ParsedRule:
    if action not in (ALLOW, DENY):
        raise ValueError(f"unknown action: {action!r}")
    start, end = cidr_to_range(cidr)
    return action == ALLOW, start, end


def _parse_dict_rules(rules: Sequence[Mapping[str, str]]) -> list[_ParsedRule]:
    parsed = []
    for rule in rules:
        if "action" not in rule or "cidr" not in rule:
            raise ValueError(f"a rule needs an action and a cidr: {rule!r}")
        parsed.append(_parse_rule(rule["action"], rule["cidr"]))
    return parsed


# ---------- base problem: one address ----------

def _first_match(parsed: list[_ParsedRule], address: int) -> int | None:
    for position, (_, start, end) in enumerate(parsed):
        if start <= address <= end:
            return position  # later rules cannot change the answer
    return None


def first_matching_rule(rules: Sequence[Mapping[str, str]], ip: str) -> int | None:
    """Return the zero-based position of the first rule that covers ip, or None."""
    return _first_match(_parse_dict_rules(rules), ip_to_int(ip))


def check_firewall(rules: Sequence[Mapping[str, str]], ip: str) -> str:
    """Return "ALLOW" or "DENY" for one address. No matching rule means "DENY"."""
    position = first_matching_rule(rules, ip)
    return DENY if position is None else rules[position]["action"]


class IpFirewall:
    """Class form of the base problem, with ordered [action, cidr] rules."""

    def __init__(self, rules: Sequence[Sequence[str]]) -> None:
        self._rules: list[_ParsedRule] = []
        for rule in rules:
            if len(rule) != 2:
                raise ValueError(f"a rule needs an action and a cidr: {rule!r}")
            self._rules.append(_parse_rule(rule[0], rule[1]))

    def allowAccess(self, ip: str) -> bool:  # the name comes from the question
        """Return True when the first matching rule allows ip, and False otherwise."""
        position = _first_match(self._rules, ip_to_int(ip))
        return position is not None and self._rules[position][0]


# ---------- follow-ups: a whole block, and many rules ----------

def _decided_segments(parsed: list[_ParsedRule]) -> list[tuple[int, int, bool]]:
    """Cut the covered addresses into sorted (first, last, is_allow) segments.

    One rule decides each segment, and both ends are included.
    """
    by_start = sorted(range(len(parsed)), key=lambda position: parsed[position][1])
    points = sorted({point for _, start, end in parsed for point in (start, end + 1)})
    active: list[int] = []
    segments: list[tuple[int, int, bool]] = []
    next_rule = 0
    for low, following in zip(points, points[1:]):
        active = [position for position in active if parsed[position][2] >= low]
        while next_rule < len(by_start) and parsed[by_start[next_rule]][1] == low:
            active.append(by_start[next_rule])
            next_rule += 1
        if active:
            segments.append((low, following - 1, parsed[min(active)][0]))
    return segments


def _merge_allowed(segments: list[tuple[int, int, bool]]) -> list[tuple[int, int]]:
    """Join neighboring allowed segments into sorted ranges."""
    merged: list[tuple[int, int]] = []
    for low, high, is_allow in segments:
        if not is_allow:
            continue
        if merged and merged[-1][1] == low:
            merged[-1] = (merged[-1][0], high)
        else:
            merged.append((low, high))
    return merged


def check_firewall_cidr(rules: Sequence[Mapping[str, str]], query_cidr: str) -> str:
    """Return "ALLOW" when every address of the query block is allowed, else "DENY"."""
    query_start, query_end = cidr_to_range(query_cidr)
    clipped = [
        (is_allow, max(start, query_start), min(end, query_end))
        for is_allow, start, end in _parse_dict_rules(rules)
        if start <= query_end and end >= query_start
    ]
    if any(not is_allow for is_allow, _, _ in clipped):
        return DENY
    expected = query_start
    for low, high, is_allow in _decided_segments(clipped):
        if low != expected or not is_allow:
            return DENY
        expected = high + 1
    return ALLOW if expected > query_end else DENY


class PreparedFirewall:
    """Answers many queries against one large, fixed list of dict rules."""

    def __init__(self, rules: Sequence[Mapping[str, str]]) -> None:
        ranges = _merge_allowed(_decided_segments(_parse_dict_rules(rules)))
        self._starts = [start for start, _ in ranges]
        self._ends = [end for _, end in ranges]

    def _covers(self, start: int, end: int) -> bool:
        slot = bisect_right(self._starts, start) - 1
        return slot >= 0 and end <= self._ends[slot]

    def check(self, ip: str) -> str:
        """Return "ALLOW" or "DENY" for one address."""
        address = ip_to_int(ip)
        return ALLOW if self._covers(address, address) else DENY

    def check_cidr(self, query_cidr: str) -> str:
        """Return "ALLOW" when every address of the query block is allowed, else "DENY"."""
        return ALLOW if self._covers(*cidr_to_range(query_cidr)) else DENY


# ---------- helpers that read an address or a block ----------

def _parse_decimal(text: str, largest: int) -> int:
    """Read a plain decimal number in [0, largest] with no leading zero."""
    # int() alone would accept " 1", "+1", "1_0" and non-ASCII digits.
    if not 1 <= len(text) <= 3 or not _ASCII_DIGITS.issuperset(text):
        raise ValueError(f"not a plain decimal number: {text!r}")
    if len(text) > 1 and text[0] == "0":
        raise ValueError(f"leading zero: {text!r}")
    value = int(text)
    if value > largest:
        raise ValueError(f"{value} is above {largest}")
    return value


def ip_to_int(ip: str) -> int:
    """Return the IPv4 address as a number from 0 to 2**32 - 1.

    Raise ValueError when the text is not a valid address.
    """
    if not isinstance(ip, str):
        raise ValueError(f"an address must be text: {ip!r}")
    octets = ip.split(".")
    if len(octets) != 4:
        raise ValueError(f"an IPv4 address needs four numbers: {ip!r}")
    value = 0
    for octet in octets:
        value = (value << 8) | _parse_decimal(octet, 255)
    return value


def cidr_to_range(cidr: str) -> tuple[int, int]:
    """Return the first and last address of a block as numbers, both included.

    An address without a slash is a range of one address.
    Raise ValueError when the text is not valid.
    """
    if not isinstance(cidr, str):
        raise ValueError(f"a block must be text: {cidr!r}")
    address_text, slash, prefix_text = cidr.partition("/")
    address = ip_to_int(address_text)
    prefix = _parse_decimal(prefix_text, 32) if slash else 32
    host_mask = (1 << (32 - prefix)) - 1  # ones in the bits that may vary
    start = address & ~host_mask          # clear the host bits
    return start, start | host_mask       # set the host bits
