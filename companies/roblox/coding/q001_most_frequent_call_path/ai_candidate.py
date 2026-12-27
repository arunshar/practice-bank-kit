"""Call path statistics for function trace logs.

Every distinct call path is a node in a trie, so entering or leaving a function
costs one dictionary lookup, however deep the stack is. Each thread is followed
by a CallPathTracker, and the single-thread functions are thin wrappers over it.
"""

import re
from typing import Dict, List, Tuple

TIE_RULES = ("first", "deeper", "shallower")

_WHITESPACE = " \t\r\n"
_NAME = re.compile(r"[A-Za-z0-9_]+")
_TRACE_LINE = re.compile(r"(->|<-)[ \t]*([A-Za-z0-9_]+)")
_THREAD_TRACE_LINE = re.compile(r"([0-9]+)[ \t]+(->|<-)[ \t]*([A-Za-z0-9_]+)")
_LOG_LINE = re.compile(r"([<>])[ \t]*([A-Za-z0-9_]+)")


def _match(pattern: "re.Pattern[str]", line: str) -> Tuple[str, ...]:
    """Return the fields of one line, or raise ValueError when it is malformed."""
    match = pattern.fullmatch(line.strip(_WHITESPACE))
    if match is None:
        raise ValueError(f"malformed line: {line!r}")
    return match.groups()


class _CallTree:
    """A trie of call paths. Node 0 is the empty root."""

    def __init__(self) -> None:
        self.parents: List[int] = [0]
        self.names: List[str] = [""]
        self.depths: List[int] = [0]
        self.counts: List[int] = [0]
        self._children: Dict[Tuple[int, str], int] = {}

    def enter(self, node: int, name: str) -> int:
        """Count the path that extends node by name, and return its node."""
        child = self._children.get((node, name))
        if child is None:
            child = len(self.names)
            self._children[(node, name)] = child
            self.parents.append(node)
            self.names.append(name)
            self.depths.append(self.depths[node] + 1)
            self.counts.append(0)
        self.counts[child] += 1
        return child

    def leave(self, node: int, name: str) -> int:
        """Return the caller of node after checking that name is active there."""
        if node == 0 or self.names[node] != name:
            raise ValueError(f"unexpected return from {name!r}")
        return self.parents[node]

    def path(self, node: int) -> str:
        """Return the names from the root to node, joined by "->"."""
        names: List[str] = []
        while node:
            names.append(self.names[node])
            node = self.parents[node]
        return "->".join(reversed(names))

    def smallest_top_node(self) -> int:
        """Return the node of the lexicographically smallest path with the top count."""
        top = max(self.counts)
        if top == 0:
            return 0
        # Children always have larger ids than their parents, so a reverse scan
        # handles each subtree before its root. best_child[v] leads to the
        # smallest name under v that still reaches a path with the top count.
        best_child = [0] * len(self.names)
        for node in range(len(self.names) - 1, 0, -1):
            if self.counts[node] == top or best_child[node]:
                parent = self.parents[node]
                current = best_child[parent]
                if not current or self.names[node] < self.names[current]:
                    best_child[parent] = node
        node = best_child[0]
        while best_child[node]:
            node = best_child[node]
        return node


class CallPathTracker:
    """Follows one thread and keeps its most frequent call path up to date.

    Ties on the count are resolved by tie_rule: "first" keeps the path that
    reached the count first, while "deeper" and "shallower" compare the depth
    before they fall back to the same rule.
    """

    def __init__(self, tie_rule: str = "first") -> None:
        if tie_rule not in TIE_RULES:
            raise ValueError(f"unknown tie rule: {tie_rule!r}")
        self._depth_sign = {"first": 0, "deeper": 1, "shallower": -1}[tie_rule]
        self._tree = _CallTree()
        self._active = 0
        self._best = 0

    def enter(self, name: str) -> None:
        """Record a call to name."""
        if not _NAME.fullmatch(name):
            raise ValueError(f"invalid function name: {name!r}")
        self._active = self._tree.enter(self._active, name)
        if self._rank(self._active) > self._rank(self._best):
            self._best = self._active

    def exit(self, name: str) -> None:
        """Record a return from name, which must be the active function."""
        self._active = self._tree.leave(self._active, name)

    def best_path(self) -> str:
        """Return the winning path so far, or "" before the first call."""
        return self._tree.path(self._best)

    def best_count(self) -> int:
        """Return the count of the winning path, or 0 before the first call."""
        return self._tree.counts[self._best]

    def _rank(self, node: int) -> Tuple[int, int]:
        return self._tree.counts[node], self._depth_sign * self._tree.depths[node]


def _track(traces: List[str], tie_rule: str) -> CallPathTracker:
    """Feed a single-thread trace to a new tracker."""
    tracker = CallPathTracker(tie_rule)
    for line in traces:
        arrow, name = _match(_TRACE_LINE, line)
        if arrow == "->":
            tracker.enter(name)
        else:
            tracker.exit(name)
    return tracker


def most_frequent_call_path(traces: List[str]) -> str:
    """Part 1: the most frequent path, where the first to reach the count wins a tie."""
    return _track(traces, "first").best_path()


def most_frequent_call_path_deepest_tie(traces: List[str]) -> str:
    """Part 2: the most frequent path, where the deeper path wins a tie."""
    return _track(traces, "deeper").best_path()


def most_frequent_call_path_by_thread(traces: List[str]) -> Dict[str, str]:
    """Part 3: the Part 2 answer for each prompt ID."""
    trackers: Dict[str, CallPathTracker] = {}
    for line in traces:
        thread_id, arrow, name = _match(_THREAD_TRACE_LINE, line)
        tracker = trackers.get(thread_id)
        if tracker is None:
            tracker = trackers[thread_id] = CallPathTracker("deeper")
        if arrow == "->":
            tracker.enter(name)
        else:
            tracker.exit(name)
    return {thread_id: tracker.best_path() for thread_id, tracker in trackers.items()}


def most_frequent_call_path_shallowest_tie(traces: List[str]) -> str:
    """The most frequent path, where the shallower path wins a tie."""
    return _track(traces, "shallower").best_path()


def most_frequent_call_path_with_count(traces: List[str]) -> Tuple[str, int]:
    """The Part 2 answer together with its count, or ("", 0) for an empty trace."""
    tracker = _track(traces, "deeper")
    return tracker.best_path(), tracker.best_count()


def longest_call_stack(traces: List[str]) -> str:
    """The deepest path that was ever active."""
    tree = _CallTree()
    active = deepest = 0
    for line in traces:
        arrow, name = _match(_TRACE_LINE, line)
        if arrow == "->":
            active = tree.enter(active, name)
            if tree.depths[active] > tree.depths[deepest]:
                deepest = active
        else:
            active = tree.leave(active, name)
    return tree.path(deepest)


def most_frequent_function_by_thread(traces: List[str]) -> Dict[str, str]:
    """The most frequently entered function for each prompt ID."""
    open_calls: Dict[str, int] = {}
    counts: Dict[str, Dict[str, int]] = {}
    best: Dict[str, str] = {}
    for line in traces:
        thread_id, arrow, name = _match(_THREAD_TRACE_LINE, line)
        if arrow == "<-":
            if not open_calls.get(thread_id):
                raise ValueError(f"thread {thread_id}: unexpected return from {name!r}")
            open_calls[thread_id] -= 1
            continue
        open_calls[thread_id] = open_calls.get(thread_id, 0) + 1
        thread_counts = counts.setdefault(thread_id, {})
        thread_counts[name] = thread_counts.get(name, 0) + 1
        if thread_id not in best or thread_counts[name] > thread_counts[best[thread_id]]:
            best[thread_id] = name
    return best


def most_called(logs: List[str]) -> str:
    """The function that was entered most often, or "" when nothing was entered."""
    counts: Dict[str, int] = {}
    best = ""
    for line in logs:
        arrow, name = _match(_LOG_LINE, line)
        if arrow == ">":
            counts[name] = counts.get(name, 0) + 1
            if counts[name] > counts.get(best, 0):
                best = name
    return best


def _entries(text: str) -> List[List[str]]:
    """Split the text form into one list of fields per entry, and check the entry count."""
    lines = text.rstrip(_WHITESPACE).split("\n")
    header = lines[0].strip(_WHITESPACE)
    if not re.fullmatch(r"[0-9]+", header):
        raise ValueError(f"invalid entry count: {header!r}")
    if int(header) != len(lines) - 1:
        raise ValueError(f"expected {header} entries, found {len(lines) - 1}")
    return [re.findall(r"[^ \t\r]+", line) for line in lines[1:]]


def _step(tree: _CallTree, node: int, event: str, name: str) -> int:
    """Apply one START or END event and return the new active node."""
    if event == "START":
        return tree.enter(node, name)
    if event == "END":
        return tree.leave(node, name)
    raise ValueError(f"unknown event: {event!r}")


def smallest_most_frequent_path(text: str) -> str:
    """START and END form, one thread. The lexicographically smallest path wins a tie."""
    tree = _CallTree()
    active = 0
    for fields in _entries(text):
        if len(fields) != 2 or not _NAME.fullmatch(fields[1]):
            raise ValueError(f"malformed entry: {fields!r}")
        active = _step(tree, active, fields[0], fields[1])
    return tree.path(tree.smallest_top_node())


def smallest_most_frequent_path_all_threads(text: str) -> str:
    """START and END form, many threads. Equal paths in different threads add up."""
    tree = _CallTree()
    active: Dict[str, int] = {}
    for fields in _entries(text):
        if len(fields) != 3:
            raise ValueError(f"malformed entry: {fields!r}")
        event, thread_id, name = fields
        active[thread_id] = _step(tree, active.get(thread_id, 0), event, name)
    return tree.path(tree.smallest_top_node())
