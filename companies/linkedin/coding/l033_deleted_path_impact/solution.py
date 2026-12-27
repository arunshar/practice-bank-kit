"""l033: Services affected by deleted paths.

A manifest maps a service name to the paths that it reads and writes:

    {"ingest": {"read_from": "/raw/events", "write_to": ["/clean/events"]}}

The value of "read_from" or "write_to" is one path string or a list of them.
Every public function raises ValueError for a malformed manifest or path.
"""

from __future__ import annotations

import heapq
import json
from collections import deque
from typing import Collection, Iterable, Mapping, Optional, Sequence, Union

Manifest = Mapping[str, Mapping[str, Union[str, Sequence[str]]]]
READ_KEY = "read_from"
WRITE_KEY = "write_to"

_Parts = tuple[str, ...]


# --------------------------------------------------------------------------
# Input handling
# --------------------------------------------------------------------------

def parse_manifest(text: str) -> dict[str, dict[str, list[str]]]:
    """Return the manifest stored in a JSON string.

    Every service in the result has both keys with list values. A single path
    becomes a list of one, and a missing key becomes an empty list. Raise
    ValueError for invalid JSON, a repeated key, an unknown key or a malformed
    path. The path strings are returned as written.
    """
    # json.loads keeps the last of two equal keys, which would drop a service.
    if not isinstance(text, str):
        raise ValueError("the manifest text must be a string")
    try:
        raw = json.loads(text, object_pairs_hook=_object_without_repeats)
    except RecursionError as exc:
        raise ValueError("the JSON is nested too deeply") from exc
    _check_manifest(raw)
    return {
        name: {key: list(_as_list(entry.get(key, []))) for key in (READ_KEY, WRITE_KEY)}
        for name, entry in raw.items()
    }


def _object_without_repeats(pairs: list[tuple[str, object]]) -> dict[str, object]:
    result: dict[str, object] = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"repeated key in JSON object: {key!r}")
        result[key] = value
    return result


def _as_list(value: object) -> object:
    """Wrap one path string in a list, and leave every other value alone."""
    return [value] if isinstance(value, str) else value


def _split(path: str) -> _Parts:
    """Turn "/a/b" or "/a/b/" into ("a", "b"), and "/" into ()."""
    if not isinstance(path, str) or not path.startswith("/"):
        raise ValueError(f"path must be an absolute string: {path!r}")
    if path == "/":
        return ()
    body = path[1:-1] if path.endswith("/") else path[1:]
    parts = tuple(body.split("/"))
    if any(part in ("", ".", "..") for part in parts):
        raise ValueError(f"path has an empty, '.' or '..' part: {path!r}")
    return parts


def _split_all(paths: Iterable[str], label: str) -> list[_Parts]:
    # A bare string is iterable too, and it would be read letter by letter.
    if not isinstance(paths, (list, tuple, set, frozenset)):
        raise ValueError(f"{label} must be a collection of paths")
    return [_split(path) for path in paths]


def _check_manifest(
    manifest: Manifest,
) -> tuple[dict[str, list[_Parts]], dict[str, list[_Parts]]]:
    """Validate the manifest and return (reads, writes) with split paths."""
    if not isinstance(manifest, Mapping):
        raise ValueError("manifest must map service names to entries")
    reads: dict[str, list[_Parts]] = {}
    writes: dict[str, list[_Parts]] = {}
    for name, entry in manifest.items():
        if not isinstance(name, str) or not name:
            raise ValueError(f"service name must be a non-empty string: {name!r}")
        if not isinstance(entry, Mapping):
            raise ValueError(f"entry of {name!r} must be a mapping")
        unknown = [key for key in entry if key not in (READ_KEY, WRITE_KEY)]
        if unknown:
            raise ValueError(f"unknown keys for {name!r}: {unknown!r}")
        reads[name] = _split_all(_as_list(entry.get(READ_KEY, [])), f"{name}.{READ_KEY}")
        writes[name] = _split_all(_as_list(entry.get(WRITE_KEY, [])), f"{name}.{WRITE_KEY}")
    return reads, writes


# --------------------------------------------------------------------------
# A prefix tree over path parts
# --------------------------------------------------------------------------

class _Node:
    __slots__ = ("children", "services")

    def __init__(self) -> None:
        self.children: dict[str, _Node] = {}
        self.services: set[str] = set()


class _PathIndex:
    """Finds the services listed at a path, below it, and optionally above it."""

    def __init__(self, paths_by_service: Mapping[str, Iterable[_Parts]]) -> None:
        self._root = _Node()
        for service, paths in paths_by_service.items():
            for path in paths:
                node = self._root
                for part in path:
                    child = node.children.get(part)
                    if child is None:
                        child = node.children[part] = _Node()
                    node = child
                node.services.add(service)

    def _trail(self, path: _Parts) -> list[_Node]:
        """Nodes from the root along the path, as far as they exist."""
        trail = [self._root]
        for part in path:
            child = trail[-1].children.get(part)
            if child is None:
                break
            trail.append(child)
        return trail

    def find(self, path: _Parts, either_direction: bool) -> set[str]:
        """Return the matching services and leave the index unchanged."""
        trail = self._trail(path)
        found: set[str] = set()
        if either_direction:
            for node in trail:
                found |= node.services
        if len(trail) == len(path) + 1:  # The whole path exists.
            stack = [trail[-1]]  # An explicit stack is safe for deep trees.
            while stack:
                node = stack.pop()
                found |= node.services
                stack.extend(node.children.values())
        return found

    def take(self, path: _Parts, either_direction: bool) -> set[str]:
        """Return the matching services and remove what was scanned.

        Removal means that no part of the tree is scanned twice.
        """
        found = self.find(path, either_direction)
        trail = self._trail(path)
        if either_direction:
            for node in trail:
                node.services = set()
        if len(trail) == len(path) + 1:
            if path:
                del trail[-2].children[path[-1]]
            else:
                self._root = _Node()
        return found


# --------------------------------------------------------------------------
# Part 1: exact matches
# --------------------------------------------------------------------------

def affected_exact(manifest: Manifest, deleted: Collection[str]) -> list[str]:
    """Return the sorted services that read or write a deleted path itself."""
    reads, writes = _check_manifest(manifest)
    gone = set(_split_all(deleted, "deleted"))
    return sorted(
        name
        for name in reads
        if not gone.isdisjoint(reads[name]) or not gone.isdisjoint(writes[name])
    )


# --------------------------------------------------------------------------
# Part 2: directories
# --------------------------------------------------------------------------

def affected_in_tree(
    manifest: Manifest, deleted: Collection[str], either_direction: bool = False
) -> list[str]:
    """Return the sorted services with a listed path at or below a deleted path.

    With either_direction=True, a listed path above a deleted path counts too.
    """
    reads, writes = _check_manifest(manifest)
    gone = _split_all(deleted, "deleted")
    return sorted(
        _direct_hits(_PathIndex(reads), _PathIndex(writes), gone, either_direction)
    )


def _direct_hits(
    read_index: _PathIndex,
    write_index: _PathIndex,
    gone: Iterable[_Parts],
    either_direction: bool,
) -> set[str]:
    hits: set[str] = set()
    for path in gone:
        hits |= read_index.take(path, either_direction)
        hits |= write_index.take(path, either_direction)
    return hits


def tree_view(manifest: Manifest, deleted: Collection[str]) -> list[str]:
    """Return the manifest's paths as the lines of an indented directory tree.

    The first line is "/". Each level adds two spaces, and siblings are sorted
    by name. A line ends with " [deleted]" when it is at or below a deleted
    path. A deleted path that contains no manifest path does not appear.
    """
    reads, writes = _check_manifest(manifest)
    gone = set(_split_all(deleted, "deleted"))
    nodes: set[_Parts] = {()}
    for paths in (*reads.values(), *writes.values()):
        for path in paths:
            # Stop at the first known prefix, because its parents are known too.
            end = len(path)
            while path[:end] not in nodes:
                nodes.add(path[:end])
                end -= 1
    lines: list[str] = []
    is_gone: dict[_Parts, bool] = {}
    # Tuple order puts a parent right before its children, sorted by name.
    for node in sorted(nodes):
        is_gone[node] = node in gone or (bool(node) and is_gone[node[:-1]])
        label = "  " * len(node) + (node[-1] if node else "/")
        lines.append(label + (" [deleted]" if is_gone[node] else ""))
    return lines


# --------------------------------------------------------------------------
# Part 3: chains of services
# --------------------------------------------------------------------------

def _spread(
    reads: Mapping[str, list[_Parts]],
    writes: Mapping[str, list[_Parts]],
    gone: Iterable[_Parts],
    either_direction: bool,
) -> dict[str, Optional[str]]:
    """Breadth-first search. Map each affected service to the one before it."""
    read_index = _PathIndex(reads)
    direct = _direct_hits(read_index, _PathIndex(writes), gone, either_direction)
    before: dict[str, Optional[str]] = {name: None for name in sorted(direct)}
    queue = deque(before)
    while queue:
        service = queue.popleft()
        for path in writes[service]:
            # Only readers suffer from a bad output. Other writers do not.
            for reader in sorted(read_index.take(path, either_direction)):
                if reader not in before:
                    before[reader] = service
                    queue.append(reader)
    return before


def affected_with_chain(
    manifest: Manifest, deleted: Collection[str], either_direction: bool = False
) -> list[str]:
    """Return the sorted services that are affected directly or through others.

    A service is affected directly under the rule of affected_in_tree. It is
    also affected when it reads a path at or below a path that an affected
    service writes. With either_direction=True, reading a path above that
    written path counts too.
    """
    reads, writes = _check_manifest(manifest)
    gone = _split_all(deleted, "deleted")
    return sorted(_spread(reads, writes, gone, either_direction))


def impact_chains(
    manifest: Manifest, deleted: Collection[str], either_direction: bool = False
) -> dict[str, list[str]]:
    """Return one shortest explanation for every affected service.

    Each value lists service names. It starts with a directly affected service
    and ends with the key, and each service reads an output of the one before.
    A directly affected service maps to a list that holds only itself.
    """
    reads, writes = _check_manifest(manifest)
    gone = _split_all(deleted, "deleted")
    before = _spread(reads, writes, gone, either_direction)
    chains: dict[str, list[str]] = {}
    for name, previous in before.items():  # A predecessor always comes first.
        chains[name] = [name] if previous is None else [*chains[previous], name]
    return chains


def impact_per_path(
    manifest: Manifest, deleted: Collection[str], either_direction: bool = False
) -> dict[str, list[str]]:
    """Return a dictionary from each deleted path to the services it affects.

    Each deleted path is judged alone, under the rule of affected_with_chain.
    Its list puts a producer before the services that read its output, and the
    smallest name comes first whenever several services could come next. The
    keys are the deleted path strings as written. Raise ValueError when the
    services affected by one path depend on each other in a cycle.
    """
    reads, writes = _check_manifest(manifest)
    gone = _split_all(deleted, "deleted")
    result: dict[str, list[str]] = {}
    for text, path in zip(deleted, gone):
        if text not in result:
            affected = _spread(reads, writes, [path], either_direction)
            result[text] = _producers_first(reads, writes, affected, either_direction)
    return result


def repair_order(
    manifest: Manifest, deleted: Collection[str], either_direction: bool = False
) -> list[str]:
    """Return the affected services in the order in which they must run again.

    A producer comes before the services that read its output.

    Whenever several services could come next, the smallest name comes first.
    A service that reads its own output does not wait for itself. Raise
    ValueError when affected services depend on each other in a cycle.
    """
    reads, writes = _check_manifest(manifest)
    gone = _split_all(deleted, "deleted")
    affected = _spread(reads, writes, gone, either_direction)

    return _producers_first(reads, writes, affected, either_direction)


def _producers_first(
    reads: Mapping[str, list[_Parts]],
    writes: Mapping[str, list[_Parts]],
    affected: Collection[str],
    either_direction: bool,
) -> list[str]:
    """Kahn's topological sort of the affected services, smallest name first."""
    index = _PathIndex({name: reads[name] for name in affected})
    # Writers of the same path share one reader set. A reader waits once for
    # each (writer, path) pair, so it can wait for one writer several times.
    outputs = {name: set(writes[name]) for name in affected}
    readers = {
        path: index.find(path, either_direction)
        for path in set().union(*outputs.values())
    }
    waiting_for = dict.fromkeys(affected, 0)
    for name in affected:
        for path in outputs[name]:
            for reader in readers[path]:
                if reader != name:
                    waiting_for[reader] += 1

    ready = [name for name, count in waiting_for.items() if count == 0]
    heapq.heapify(ready)
    order: list[str] = []
    while ready:
        name = heapq.heappop(ready)
        order.append(name)
        for path in outputs[name]:
            for reader in readers[path]:
                if reader != name:
                    waiting_for[reader] -= 1
                    if waiting_for[reader] == 0:
                        heapq.heappush(ready, reader)
    if len(order) < len(affected):
        stuck = sorted(set(affected) - set(order))
        raise ValueError(f"a cycle blocks these services: {stuck}")
    return order
