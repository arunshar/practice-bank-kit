"""Print an organization's reporting forest from (employee, manager) pairs."""

import sys
from typing import Dict, Iterable, Iterator, List, Optional, TextIO, Tuple

Pair = Tuple[str, str]

_INDENT = "  "
_DIGITS = frozenset("0123456789")


def _check_name(name: str) -> None:
    # split() returns [name] only for a non-empty string without whitespace.
    if name.split() != [name]:
        raise ValueError(f"invalid name: {name!r}")


def _build(pairs: Iterable[Pair]) -> Tuple[List[str], Dict[str, List[str]]]:
    """Validate the pairs and return (ordered roots, ordered reports)."""
    manager_of: Dict[str, str] = {}
    reports: Dict[str, List[str]] = {}
    for employee, manager in pairs:
        _check_name(employee)
        _check_name(manager)
        known = manager_of.get(employee)
        if known is not None:
            if known != manager:
                raise ValueError(f"{employee!r} has two managers")
            continue
        manager_of[employee] = manager
        reports.setdefault(manager, []).append(employee)

    roots = sorted(name for name in reports if name not in manager_of)
    for group in reports.values():
        group.sort()

    # Each person has at most one manager, so a walk from the roots meets
    # nobody twice. Anyone it misses sits on a cycle or below one.
    reached = 0
    todo = list(roots)
    while todo:
        person = todo.pop()
        reached += 1
        todo.extend(reports.get(person, ()))
    if reached != len(set(reports) | set(manager_of)):
        raise ValueError("the pairs contain a reporting cycle")
    return roots, reports


def _walk(tops: List[str], reports: Dict[str, List[str]]) -> Iterator[str]:
    # Explicit stack: a chain can be far deeper than the recursion limit.
    # Pushing in reverse order makes the smallest name come off first.
    stack = [(name, 0) for name in reversed(tops)]
    while stack:
        name, depth = stack.pop()
        yield _INDENT * depth + name
        for report in reversed(reports.get(name, ())):
            stack.append((report, depth + 1))


def iter_forest_lines(pairs: Iterable[Pair]) -> Iterator[str]:
    """Return an iterator over the lines of the organization chart.

    Raise ValueError, at the call itself, for invalid pairs.
    """
    roots, reports = _build(pairs)
    return _walk(roots, reports)


def reporting_forest(pairs: Iterable[Pair]) -> List[str]:
    """Return the lines of the organization chart, without newlines.

    Each pair is (employee, manager). Raise ValueError for invalid pairs.
    """
    return list(iter_forest_lines(pairs))


def reports_under(pairs: Iterable[Pair], name: str) -> List[str]:
    """Return the chart lines for `name` and everyone below that person.

    The line for `name` has no indentation. Raise ValueError for invalid
    pairs or for a name that appears in no pair.
    """
    pairs = list(pairs)
    _, reports = _build(pairs)
    if not any(name in pair for pair in pairs):
        raise ValueError(f"unknown person: {name!r}")
    return list(_walk([name], reports))


def parse_pairs(text: str) -> List[Pair]:
    """Return the (employee, manager) pairs written in the program input.

    The first line is the count, and each later line holds two names. Raise
    ValueError when the text does not have this shape.
    """
    lines = text.split("\n")
    while lines and not lines[-1].strip():
        lines.pop()
    if not lines:
        raise ValueError("missing count line")
    head = lines[0].strip()
    # str.isdigit would also accept non-ASCII digits.
    if not head or not set(head) <= _DIGITS:
        raise ValueError(f"invalid count: {head!r}")
    if int(head) != len(lines) - 1:
        raise ValueError("the count does not match the number of pair lines")
    pairs: List[Pair] = []
    for line in lines[1:]:
        parts = line.split()
        if len(parts) != 2:
            raise ValueError(f"expected two names: {line!r}")
        pairs.append((parts[0], parts[1]))
    return pairs


def run(text: str) -> str:
    """Return the program output for the program input.

    Every output line ends with a newline. Empty charts give "".
    """
    return "".join(line + "\n" for line in iter_forest_lines(parse_pairs(text)))


def main(source: Optional[TextIO] = None, sink: Optional[TextIO] = None) -> None:
    """Read the program input from `source` and write the chart to `sink`.

    The defaults are standard input and standard output.
    """
    source = sys.stdin if source is None else source
    sink = sys.stdout if sink is None else sink
    # Write line by line so that the whole output is never held in memory.
    for line in iter_forest_lines(parse_pairs(source.read())):
        sink.write(line + "\n")


if __name__ == "__main__":
    main()
