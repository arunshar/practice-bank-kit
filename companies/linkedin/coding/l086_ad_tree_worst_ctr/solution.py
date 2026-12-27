"""Ad hierarchy with per-date click and impression statistics."""

from __future__ import annotations

from bisect import bisect_left, insort
from heapq import nsmallest

ROOT_PARENT = "-"
CLICK = "CLICK"
IMPRESSION = "IMPRESSION"

_DIGITS = frozenset("0123456789")


class AdTree:
    """A forest of Campaigns, AdGroups and Ads. A node with no children is an Ad."""

    def __init__(self) -> None:
        self._parent: dict[str, str | None] = {}
        self._children: dict[str, list[str]] = {}
        # node id -> date -> [clicks, impressions], including all descendants
        self._counts: dict[str, dict[str, list[int]]] = {}

    def add_ad_entity(self, node_id: str, parent_id: str) -> None:
        """Register node_id under parent_id, or as a root when parent_id is "-".

        Raise ValueError for an empty or reserved id, a repeated node, an
        unknown parent, or a parent that already has events of its own.
        """
        if not node_id or node_id == ROOT_PARENT:
            raise ValueError(f"invalid node id: {node_id!r}")
        if node_id in self._parent:
            raise ValueError(f"node already registered: {node_id!r}")
        parent: str | None = None
        if parent_id != ROOT_PARENT:
            self._require(parent_id)
            # A childless node with counts received those events as an Ad.
            if not self._children[parent_id] and self._counts[parent_id]:
                raise ValueError(f"an Ad with events cannot get a child: {parent_id!r}")
            parent = parent_id
            self._children[parent_id].append(node_id)
        self._parent[node_id] = parent
        self._children[node_id] = []
        self._counts[node_id] = {}

    def consume_event(self, node_id: str, date: str, event_type: str) -> None:
        """Record one CLICK or IMPRESSION on an Ad and on all of its ancestors.

        Raise ValueError for an unknown node, a node with children, an empty
        date or an unknown event type.
        """
        self._require(node_id)
        if self._children[node_id]:
            raise ValueError(f"events are only accepted on Ads: {node_id!r}")
        if not date:
            raise ValueError("date must not be empty")
        if event_type not in (CLICK, IMPRESSION):
            raise ValueError(f"unknown event type: {event_type!r}")
        slot = 0 if event_type == CLICK else 1
        current: str | None = node_id
        while current is not None:  # a loop, so depth is not limited by recursion
            self._counts[current].setdefault(date, [0, 0])[slot] += 1
            current = self._parent[current]

    def get_stats(self, node_id: str, date: str) -> tuple[int, int]:
        """Return (clicks, impressions) of a node and its descendants on a date."""
        self._require(node_id)
        clicks, impressions = self._counts[node_id].get(date, (0, 0))
        return clicks, impressions

    def get_worst_k(self, node_id: str, date: str, k: int) -> list[str]:
        """Return ids of up to k Ads under node_id with the lowest CTR on date.

        Order by CTR ascending, then id ascending. An Ad with no impressions
        has CTR 0. Raise ValueError for an unknown node or a negative k.
        """
        self._require(node_id)
        if k < 0:
            raise ValueError("k must not be negative")
        ranked: list[tuple[float, str]] = []
        stack = [node_id]
        while stack:
            current = stack.pop()
            if self._children[current]:
                stack.extend(self._children[current])
            else:
                ranked.append((self._ctr(current, date), current))
        return [ad for _, ad in nsmallest(k, ranked)]

    def _require(self, node_id: str) -> None:
        if node_id not in self._parent:
            raise ValueError(f"unknown node: {node_id!r}")

    def _ctr(self, node_id: str, date: str) -> float:
        # Python rounds int / int correctly, so equal fractions give equal
        # floats. Unequal fractions with counts this small stay unequal.
        clicks, impressions = self._counts[node_id].get(date, (0, 0))
        return clicks / impressions if impressions else 0.0


class ReadHeavyAdTree(AdTree):
    """Same behavior as AdTree, for workloads where queries far outnumber events.

    Intended for a shallow hierarchy such as Campaign, AdGroup, Ad.
    """

    def __init__(self) -> None:
        super().__init__()
        # node id -> ids of all Ads under it, sorted
        self._ads: dict[str, list[str]] = {}
        # (node id, date) -> sorted (ctr, ad id) for Ads with a CTR above 0
        self._ranked: dict[tuple[str, str], list[tuple[float, str]]] = {}

    def add_ad_entity(self, node_id: str, parent_id: str) -> None:
        """Register node_id under parent_id, or as a root when parent_id is "-".

        Raise ValueError in the same cases as AdTree.add_ad_entity.
        """
        was_ad = parent_id in self._children and not self._children[parent_id]
        super().add_ad_entity(node_id, parent_id)
        self._ads[node_id] = [node_id]
        for ancestor in self._ancestors(node_id):
            ads = self._ads[ancestor]
            if was_ad:  # the parent stops being an Ad; it never had events
                del ads[bisect_left(ads, parent_id)]
            insort(ads, node_id)

    def consume_event(self, node_id: str, date: str, event_type: str) -> None:
        """Record one CLICK or IMPRESSION on an Ad and on all of its ancestors.

        Raise ValueError in the same cases as AdTree.consume_event.
        """
        self._require(node_id)
        old = self._ctr(node_id, date)
        super().consume_event(node_id, date, event_type)  # validates the rest
        new = self._ctr(node_id, date)
        if new == old:
            return
        for holder in (node_id, *self._ancestors(node_id)):
            ranked = self._ranked.setdefault((holder, date), [])
            if old > 0:
                del ranked[bisect_left(ranked, (old, node_id))]
            if new > 0:
                insort(ranked, (new, node_id))

    def get_worst_k(self, node_id: str, date: str, k: int) -> list[str]:
        """Return ids of up to k Ads under node_id with the lowest CTR on date.

        Same order and errors as AdTree.get_worst_k.
        """
        self._require(node_id)
        if k < 0:
            raise ValueError("k must not be negative")
        result: list[str] = []
        for ad in self._ads[node_id]:  # first the Ads with CTR 0, in id order
            if len(result) == k:
                return result
            if self._ctr(ad, date) == 0:
                result.append(ad)
        ranked = self._ranked.get((node_id, date), [])
        result.extend(ad for _, ad in ranked[: k - len(result)])
        return result

    def _ancestors(self, node_id: str) -> list[str]:
        chain: list[str] = []
        current = self._parent[node_id]
        while current is not None:
            chain.append(current)
            current = self._parent[current]
        return chain


def _parse_count(token: str) -> int:
    if not token or not set(token) <= _DIGITS:
        raise ValueError(f"not a non-negative integer: {token!r}")
    return int(token)


def run_commands(text: str) -> str:
    """Run the program form of the problem and return its standard output.

    The first line of text is n, followed by n lines of ADD, EVENT or WORST.
    The result holds one comma-separated line of ids per WORST, joined with
    newlines and without a final newline. Raise ValueError for bad input.
    """
    lines = text.rstrip().split("\n")
    count = _parse_count(lines[0].strip())
    if len(lines) - 1 != count:
        raise ValueError(f"expected {count} operations, found {len(lines) - 1}")
    tree = AdTree()
    output: list[str] = []
    for line in lines[1:]:
        parts = line.split()
        if len(parts) == 3 and parts[0] == "ADD":
            tree.add_ad_entity(parts[1], parts[2])
        elif len(parts) == 4 and parts[0] == "EVENT":
            tree.consume_event(parts[1], parts[2], parts[3])
        elif len(parts) == 4 and parts[0] == "WORST":
            worst = tree.get_worst_k(parts[1], parts[2], _parse_count(parts[3]))
            output.append(",".join(worst))
        else:
            raise ValueError(f"bad operation: {line!r}")
    return "\n".join(output)


if __name__ == "__main__":
    import sys

    data = sys.stdin.read()
    result = run_commands(data)
    # One WORST with k = 0 must still print its empty line.
    if any(line.split()[:1] == ["WORST"] for line in data.split("\n")):
        print(result)
