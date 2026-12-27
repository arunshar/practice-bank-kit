"""a099: Domain score accumulation. Reference solution, standard library only."""
from __future__ import annotations

from collections.abc import Iterator, Mapping


def _parse(name: object) -> tuple[str, list[str]]:
    """Return the lower-case name and its labels from last to first."""
    if not isinstance(name, str):
        raise ValueError(f"a domain must be a string, got {name!r}")
    clean = name.lower()
    labels = clean.split(".")
    if not all(labels) or any(ch.isspace() for ch in clean):
        raise ValueError(f"bad domain name: {name!r}")
    labels.reverse()
    return clean, labels


class _Node:
    """One label in the reversed-label trie. `name` is None when it is not listed."""

    __slots__ = ("children", "name", "score")

    def __init__(self) -> None:
        self.children: dict[str, _Node] = {}
        self.name: str | None = None
        self.score = 0  # an unlisted node adds nothing to a total


def leaf_scores(scores: Mapping[str, int]) -> dict[str, int]:
    """Return a dictionary from each leaf of the table (in lower case) to its total.

    Raise ValueError for a bad name or score, or a name listed twice."""
    return DomainScores(scores).leaf_totals()


def total_score(scores: Mapping[str, int], hostname: str) -> int:
    """Return the score of `hostname` plus the scores of all its parents.

    Unlisted names add 0. Raise ValueError for a bad table or a bad hostname."""
    return DomainScores(scores).total(hostname)


class DomainScores:
    """A table of domain scores that can change between questions."""

    def __init__(self, scores: Mapping[str, int] | None = None) -> None:
        """Start with the given table, or empty. Raise ValueError for a bad name or
        score, or when two names are equal in lower case."""
        self._root = _Node()
        for domain, score in (scores or {}).items():
            self._store(domain, score, allow_replace=False)

    def set_score(self, domain: str, score: int) -> None:
        """List `domain` with `score`, replacing any earlier score.

        Raise ValueError for a bad name or score."""
        self._store(domain, score, allow_replace=True)

    def _store(self, domain: str, score: int, allow_replace: bool) -> None:
        # Validate everything first, so a bad call leaves the table unchanged.
        name, labels = _parse(domain)
        if isinstance(score, bool) or not isinstance(score, int):
            raise ValueError(f"a score must be an int, got {score!r}")
        node = self._root
        for label in labels:
            child = node.children.get(label)
            if child is None:
                child = node.children[label] = _Node()
            node = child
        if node.name is not None and not allow_replace:
            raise ValueError(f"domain listed twice: {name!r}")
        node.name = name
        node.score = score

    def remove(self, domain: str) -> None:
        """Take `domain` off the table and keep every name below it.

        Raise KeyError when it is not listed and ValueError for a bad name."""
        name, labels = _parse(domain)
        path = [self._root]
        for label in labels:
            child = path[-1].children.get(label)
            if child is None:
                raise KeyError(name)
            path.append(child)
        if path[-1].name is None:
            raise KeyError(name)
        path[-1].name = None
        path[-1].score = 0
        # Drop dead ends, so that a childless node is always a listed leaf.
        for depth in range(len(labels), 0, -1):
            node = path[depth]
            if node.children or node.name is not None:
                break
            del path[depth - 1].children[labels[depth - 1]]

    def total(self, hostname: str) -> int:
        """Return the score of `hostname` plus the scores of all its parents.

        Unlisted names add 0. Raise ValueError for a bad name."""
        _, labels = _parse(hostname)
        node = self._root
        running = 0
        for label in labels:
            child = node.children.get(label)
            if child is None:
                break  # nothing listed can lie further along this name
            node = child
            running += node.score
        return running

    def _iter_leaves(self) -> Iterator[tuple[str, int]]:
        # An explicit stack avoids the recursion limit on very deep names.
        stack = [(child, 0) for child in self._root.children.values()]
        while stack:
            node, above = stack.pop()
            running = above + node.score
            if node.children:
                stack.extend((child, running) for child in node.children.values())
            elif node.name is not None:
                yield node.name, running

    def leaf_totals(self) -> dict[str, int]:
        """Return a dictionary from each leaf (in lower case) to its total."""
        return dict(self._iter_leaves())


def best_leaf(scores: Mapping[str, int]) -> tuple[str, int] | None:
    """Return (name, total) for the leaf with the largest total.

    The first name in string order wins a tie. Return None for an empty table."""
    leaves = leaf_scores(scores).items()
    return min(leaves, key=lambda item: (-item[1], item[0]), default=None)
