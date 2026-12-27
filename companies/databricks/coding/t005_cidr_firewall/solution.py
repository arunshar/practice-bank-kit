"""t005: ordered ALLOW and DENY rules over IPv4 addresses and CIDR blocks.

check_firewall       base problem, dict rules, returns "ALLOW" or "DENY"
IpFirewall           class form, pair rules, returns a boolean
first_matching_rule  position of the deciding rule
check_firewall_cidr  range follow-up, one query block
PreparedFirewall     many rules and many queries
ip_to_int            an IPv4 address as a number
cidr_to_range        first and last address of a rule target
"""

from __future__ import annotations

from bisect import bisect_right
from collections.abc import Mapping, Sequence
from heapq import heappop, heappush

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

def _allowed_ranges(parsed: list[_ParsedRule]) -> list[tuple[int, int]]:
    """List the allowed addresses as sorted ranges that never touch each other.

    A sweep visits every point where the set of active rules can change. The heap
    holds the positions of the active rules, so its top is the deciding rule.
    """
    by_start = sorted(range(len(parsed)), key=lambda position: parsed[position][1])
    points = sorted({point for _, start, end in parsed for point in (start, end + 1)})
    active: list[int] = []
    allowed: list[tuple[int, int]] = []
    next_rule = 0
    for low, following in zip(points, points[1:]):
        while next_rule < len(by_start) and parsed[by_start[next_rule]][1] == low:
            heappush(active, by_start[next_rule])
            next_rule += 1
        # Only the top matters, so an expired rule below it may wait there.
        while active and parsed[active[0]][2] < low:
            heappop(active)
        if not active or not parsed[active[0]][0]:
            continue  # a gap, or a DENY rule decides this segment
        high = following - 1
        if allowed and allowed[-1][1] + 1 == low:
            allowed[-1] = (allowed[-1][0], high)  # join two touching segments
        else:
            allowed.append((low, high))
    return allowed


def check_firewall_cidr(rules: Sequence[Mapping[str, str]], query_cidr: str) -> str:
    """Return "ALLOW" when every address of the query block is allowed, else "DENY"."""
    query_start, query_end = cidr_to_range(query_cidr)
    clipped = [
        (is_allow, max(start, query_start), min(end, query_end))
        for is_allow, start, end in _parse_dict_rules(rules)
        if start <= query_end and end >= query_start
    ]
    whole_query = [(query_start, query_end)]
    return ALLOW if _allowed_ranges(clipped) == whole_query else DENY


class PreparedFirewall:
    """Answers many queries against one large, fixed list of dict rules."""

    def __init__(self, rules: Sequence[Mapping[str, str]]) -> None:
        ranges = _allowed_ranges(_parse_dict_rules(rules))
        self._starts = [start for start, _ in ranges]
        self._ends = [end for _, end in ranges]

    def _covers(self, start: int, end: int) -> bool:
        # Allowed ranges never touch, so one of them must hold the whole query.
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
