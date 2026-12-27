"""Attack-path classes, plus functions that build, check and search for attack paths."""

from __future__ import annotations

import json
from collections import deque
from dataclasses import dataclass
from typing import Any, Sequence


def _require_count(value: Any, label: str) -> None:
    """Raise ValueError unless value is a real int (bool is refused) that is at least 0."""
    if type(value) is not int or value < 0:
        raise ValueError(f"{label} must be a non-negative integer, got {value!r}")


def _require_flag(value: Any, label: str) -> None:
    """Raise ValueError unless value is True or False."""
    if type(value) is not bool:
        raise ValueError(f"{label} must be True or False, got {value!r}")


@dataclass(frozen=True)
class Node:
    """A resource. ValueError for a bad id, name or criticality."""

    id: int
    name: str
    criticality: int

    def __post_init__(self) -> None:
        _require_count(self.id, "id")
        _require_count(self.criticality, "criticality")
        if not isinstance(self.name, str):
            raise ValueError(f"name must be a string, got {self.name!r}")


@dataclass(frozen=True)
class VirtualMachine(Node):
    """A Node that records whether the internet can reach it."""

    internet_connectivity: bool

    def __post_init__(self) -> None:
        super().__post_init__()
        _require_flag(self.internet_connectivity, "internet_connectivity")


@dataclass(frozen=True)
class Database(Node):
    """A Node that records whether it holds sensitive data."""

    sensitive_data: bool

    def __post_init__(self) -> None:
        super().__post_init__()
        _require_flag(self.sensitive_data, "sensitive_data")


@dataclass(frozen=True)
class Edge:
    """A directed step from the source node to the target node, with its own criticality."""

    source: Node
    target: Node
    criticality: int

    def __post_init__(self) -> None:
        if not isinstance(self.source, Node) or not isinstance(self.target, Node):
            raise ValueError("source and target must be Node objects")
        _require_count(self.criticality, "criticality")


@dataclass(frozen=True)
class AttackPath:
    """Nodes and edges in path order, with a severity. ValueError when they are not in path order."""

    nodes: tuple[Node, ...]
    edges: tuple[Edge, ...]
    severity: int

    def __post_init__(self) -> None:
        # Copy into tuples, so a caller who keeps the original list cannot change the path later.
        object.__setattr__(self, "nodes", tuple(self.nodes))
        object.__setattr__(self, "edges", tuple(self.edges))
        if not is_ordered_path(self.nodes, self.edges):
            raise ValueError("nodes and edges are not one path in path order")


def _max_severity(nodes: Sequence[Node], edges: Sequence[Edge]) -> int:
    """Return the largest criticality over all nodes and edges, with at least one node given."""
    return max([node.criticality for node in nodes] + [edge.criticality for edge in edges])


def build_attack_path(nodes: Sequence[Node], edges: Sequence[Edge]) -> AttackPath | None:
    """Return the AttackPath that uses every given node and edge once, or None when there is none.

    The inputs may arrive in any order, and they are not changed. The result is in path order.
    """
    node_by_id = {node.id: node for node in nodes}
    if not node_by_id or len(node_by_id) != len(nodes):
        return None  # no nodes at all, or two nodes share an id
    if len(edges) != len(nodes) - 1:
        return None

    outgoing: dict[int, Edge] = {}  # source id -> its only edge
    has_incoming: set[int] = set()
    for edge in edges:
        source_id, target_id = edge.source.id, edge.target.id
        if source_id not in node_by_id or target_id not in node_by_id:
            return None
        if source_id == target_id:
            return None
        if source_id in outgoing or target_id in has_incoming:
            return None  # a fork, a join, or a repeated edge
        outgoing[source_id] = edge
        has_incoming.add(target_id)

    # n - 1 edges with n - 1 different targets leave exactly one node with no incoming edge.
    current = next(node_id for node_id in node_by_id if node_id not in has_incoming)
    path_nodes = [node_by_id[current]]
    path_edges: list[Edge] = []
    while current in outgoing:
        edge = outgoing[current]
        path_edges.append(edge)
        current = edge.target.id
        path_nodes.append(node_by_id[current])

    if len(path_nodes) != len(nodes):
        return None  # a separate cycle holds the nodes that the walk did not reach
    return AttackPath(tuple(path_nodes), tuple(path_edges), _max_severity(path_nodes, path_edges))


def is_ordered_path(nodes: Sequence[Node], edges: Sequence[Edge]) -> bool:
    """Return True when nodes and edges, in the order given, are already one path with no repeated node.

    Edge i must go from node i to node i + 1. Nodes are matched by id.
    """
    if not nodes or len(edges) != len(nodes) - 1:
        return False
    if len({node.id for node in nodes}) != len(nodes):
        return False
    return all(
        edge.source.id == nodes[i].id and edge.target.id == nodes[i + 1].id
        for i, edge in enumerate(edges)
    )


def is_path_between(
    nodes: Sequence[Node], edges: Sequence[Edge], source_id: int, target_id: int
) -> bool:
    """Return True when all nodes and edges form one path that starts at source_id and ends at target_id."""
    path = build_attack_path(nodes, edges)
    return (
        path is not None
        and path.nodes[0].id == source_id
        and path.nodes[-1].id == target_id
    )


def find_attack_path(nodes: Sequence[Node], edges: Sequence[Edge]) -> AttackPath | None:
    """Return an attack path inside a general directed graph, or None when there is none.

    The path starts at a VirtualMachine with internet connectivity and ends at a Database with
    sensitive data. It has the fewest edges, and ties go to the smallest list of node ids, compared
    from the start. When several edges join the same pair, the one with the largest criticality is
    used, and the earliest one wins a tie. ValueError for a repeated id or an unknown endpoint.
    """
    node_by_id = {node.id: node for node in nodes}
    if len(node_by_id) != len(nodes):
        raise ValueError("two nodes share an id")

    neighbors: dict[int, dict[int, Edge]] = {node_id: {} for node_id in node_by_id}
    for edge in edges:
        source_id, target_id = edge.source.id, edge.target.id
        if source_id not in node_by_id or target_id not in node_by_id:
            raise ValueError("an edge names an unknown node")
        best = neighbors[source_id].get(target_id)
        if best is None or edge.criticality > best.criticality:
            neighbors[source_id][target_id] = edge

    # Breadth-first search from every entry point at once. Sorted starts and sorted neighbors make
    # each layer come out in the order of its smallest id list.
    starts = sorted(
        node.id for node in nodes
        if isinstance(node, VirtualMachine) and node.internet_connectivity
    )
    arrived_by: dict[int, Edge | None] = {node_id: None for node_id in starts}
    queue = deque(starts)
    while queue:
        current = queue.popleft()
        node = node_by_id[current]
        if isinstance(node, Database) and node.sensitive_data:
            path_nodes, path_edges = [node], []
            step = arrived_by[current]
            while step is not None:
                path_edges.append(step)
                path_nodes.append(node_by_id[step.source.id])
                step = arrived_by[step.source.id]
            path_nodes.reverse()
            path_edges.reverse()
            return AttackPath(
                tuple(path_nodes), tuple(path_edges), _max_severity(path_nodes, path_edges)
            )
        for next_id in sorted(neighbors[current]):
            if next_id not in arrived_by:
                arrived_by[next_id] = neighbors[current][next_id]
                queue.append(next_id)
    return None


def _node_from_record(record: dict[str, Any]) -> Node:
    base = (record["id"], record["name"], record["criticality"])
    kind = record["type"]
    if kind == "node":
        return Node(*base)
    if kind == "vm":
        return VirtualMachine(*base, record["internet_connectivity"])
    if kind == "database":
        return Database(*base, record["sensitive_data"])
    raise ValueError(f"unknown node type {kind!r}")


def solve_json(text: str) -> str:
    """Return the JSON answer, with no spaces, for a JSON object that holds nodes and edges.

    The answer holds valid, node_ids and severity for a path, and only valid when there is no path.
    ValueError for broken JSON, a missing field, an unknown type or a bad value.
    """
    try:
        data = json.loads(text)
    except RecursionError as error:  # The text nests far deeper than the format allows.
        raise ValueError("badly formed input: too many nested levels") from error
    invalid = '{"valid":false}'
    try:
        if not isinstance(data["nodes"], list) or not isinstance(data["edges"], list):
            raise ValueError("nodes and edges must be lists")
        nodes = [_node_from_record(record) for record in data["nodes"]]
        node_by_id = {node.id: node for node in nodes}
        edges: list[Edge] = []
        unknown_endpoint = False
        for record in data["edges"]:
            source_id, target_id = record["source"], record["target"]
            # Check before the lookup, because 1.0 and True both match the key 1 in a dict.
            _require_count(source_id, "source")
            _require_count(target_id, "target")
            _require_count(record["criticality"], "criticality")
            if source_id in node_by_id and target_id in node_by_id:
                edges.append(
                    Edge(node_by_id[source_id], node_by_id[target_id], record["criticality"])
                )
            else:
                unknown_endpoint = True
    except (KeyError, TypeError) as error:
        raise ValueError(f"badly formed input: {error!r}") from error

    path = None if unknown_endpoint else build_attack_path(nodes, edges)
    if path is None:
        return invalid
    answer = {
        "valid": True,
        "node_ids": [node.id for node in path.nodes],
        "severity": path.severity,
    }
    return json.dumps(answer, separators=(",", ":"))
