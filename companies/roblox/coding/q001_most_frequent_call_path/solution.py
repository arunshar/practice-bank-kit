"""q001: Most frequent call path in function trace logs."""

import re
from typing import Dict, Iterable, List, Tuple

TIE_RULES = ("first", "deeper", "shallower")

# fullmatch is used with these patterns, because "$" would accept a trailing newline.
_SINGLE_LINE = re.compile(r"(->|<-)[ \t]*([A-Za-z0-9_]+)")
_THREAD_LINE = re.compile(r"([0-9]+)[ \t]+(->|<-)[ \t]*([A-Za-z0-9_]+)")
_SHORT_LINE = re.compile(r"([<>])[ \t]*([A-Za-z0-9_]+)")
_NAME = re.compile(r"[A-Za-z0-9_]+")


class _PathTree:
    """A trie of call paths. Node 0 is an empty root, and every other node is one path.

    A path is stored once as (parent node, last name), so entering a function
    costs one dictionary lookup, however deep the stack is.
    """

    def __init__(self) -> None:
        self.parent: List[int] = [-1]
        self.name: List[str] = [""]
        self.depth: List[int] = [0]
        self.count: List[int] = [0]
        self._child: Dict[Tuple[int, str], int] = {}

    def enter(self, node: int, name: str) -> int:
        """Move from node to its child called name, count that path, return the child."""
        key = (node, name)
        child = self._child.get(key)
        if child is None:
            child = len(self.parent)
            self._child[key] = child
            self.parent.append(node)
            self.name.append(name)
            self.depth.append(self.depth[node] + 1)
            self.count.append(0)
        self.count[child] += 1
        return child

    def leave(self, node: int, name: str) -> int:
        """Check that name is the active function at node, and return the caller's node."""
        if node == 0:
            raise ValueError(f"return from {name!r}, but no function is active")
        if self.name[node] != name:
            raise ValueError(f"return from {name!r}, but {self.name[node]!r} is active")
        return self.parent[node]

    def path(self, node: int) -> str:
        """Build the text of one path by walking up to the root."""
        names = []
        while node != 0:
            names.append(self.name[node])
            node = self.parent[node]
        return "->".join(reversed(names))

    def smallest_most_frequent(self) -> int:
        """Return the node with the top count whose list of names is smallest."""
        top = max(self.count)
        if top == 0:
            return 0
        size = len(self.parent)
        # next_step[v] is the child of v with the smallest name among the children
        # whose subtree holds a path with the top count. It is 0 when there is none.
        next_step = [0] * size
        # A child always has a larger id than its parent, so a backward scan
        # finishes every subtree before it reaches the node above it.
        for node in range(size - 1, 0, -1):
            if self.count[node] == top or next_step[node]:
                above = self.parent[node]
                rival = next_step[above]
                if rival == 0 or self.name[node] < self.name[rival]:
                    next_step[above] = node
        # A path comes before every longer path that starts with it, so stop at
        # the first node that has the top count.
        node = next_step[0]
        while self.count[node] != top:
            node = next_step[node]
        return node


def _parse(pattern: "re.Pattern[str]", line: str) -> Tuple[str, ...]:
    match = pattern.fullmatch(line.strip(" \t\r\n"))
    if match is None:
        raise ValueError(f"bad trace line: {line!r}")
    return match.groups()


def _track(traces: Iterable[str], tie_rule: str) -> "CallPathTracker":
    tracker = CallPathTracker(tie_rule)
    for line in traces:
        arrow, name = _parse(_SINGLE_LINE, line)
        if arrow == "->":
            tracker.enter(name)
        else:
            tracker.exit(name)
    return tracker


def most_frequent_call_path(traces: List[str]) -> str:
    """Part 1. Return the most frequent path. A tie goes to the first to reach that count."""
    return _track(traces, "first").best_path()


def most_frequent_call_path_deepest_tie(traces: List[str]) -> str:
    """Part 2. Return the most frequent path. A tie goes to the deeper path, then as in Part 1."""
    return _track(traces, "deeper").best_path()


def most_frequent_call_path_by_thread(traces: List[str]) -> Dict[str, str]:
    """Part 3. Return the Part 2 answer for each ID, with the IDs as they were written."""
    trackers: Dict[str, CallPathTracker] = {}
    for line in traces:
        thread_id, arrow, name = _parse(_THREAD_LINE, line)
        if thread_id not in trackers:
            trackers[thread_id] = CallPathTracker("deeper")
        if arrow == "->":
            trackers[thread_id].enter(name)
        else:
            trackers[thread_id].exit(name)
    return {thread_id: tracker.best_path() for thread_id, tracker in trackers.items()}


def most_frequent_call_path_shallowest_tie(traces: List[str]) -> str:
    """Return the most frequent path. A tie goes to the shallower path, then as in Part 1."""
    return _track(traces, "shallower").best_path()


def most_frequent_call_path_with_count(traces: List[str]) -> Tuple[str, int]:
    """Return (path, count) under the Part 2 rules, or ("", 0) for an empty trace."""
    tracker = _track(traces, "deeper")
    return tracker.best_path(), tracker.best_count()


def longest_call_stack(traces: List[str]) -> str:
    """Return the deepest path seen. A tie goes to the path that was active first."""
    tree = _PathTree()
    active = deepest = 0
    for line in traces:
        arrow, name = _parse(_SINGLE_LINE, line)
        if arrow == "->":
            active = tree.enter(active, name)
            if tree.depth[active] > tree.depth[deepest]:
                deepest = active
        else:
            active = tree.leave(active, name)
    return tree.path(deepest)


def most_frequent_function_by_thread(traces: List[str]) -> Dict[str, str]:
    """Return the most entered function for each ID. A tie goes to the first to reach that count."""
    stacks: Dict[str, List[str]] = {}
    counts: Dict[str, Dict[str, int]] = {}
    best: Dict[str, str] = {}
    for line in traces:
        thread_id, arrow, name = _parse(_THREAD_LINE, line)
        stack = stacks.setdefault(thread_id, [])
        if arrow == "<-":
            if not stack or stack[-1] != name:
                raise ValueError(f"thread {thread_id}: unexpected return from {name!r}")
            stack.pop()
            continue
        stack.append(name)
        count = counts.setdefault(thread_id, {})
        count[name] = count.get(name, 0) + 1
        if thread_id not in best or count[name] > count[best[thread_id]]:
            best[thread_id] = name
    return best


def most_called(logs: List[str]) -> str:
    """Return the most entered function for "> name" and "< name" lines, or "" if there is none.

    A tie goes to the function whose first enter comes earliest in the log.
    """
    counts: Dict[str, int] = {}
    for line in logs:
        arrow, name = _parse(_SHORT_LINE, line)
        if arrow == ">":
            counts[name] = counts.get(name, 0) + 1
    # A dict keeps insertion order and max returns the first maximum, so a tie
    # goes to the function that was entered first.
    return max(counts, key=counts.__getitem__, default="")


def _read_entries(text: str) -> List[List[str]]:
    """Split "N, then N lines" input into fields, and check N."""
    # Only the listed characters separate fields, so a name may hold any other one.
    lines = text.rstrip(" \t\r\n").split("\n")
    header = lines[0].strip(" \t\r")
    if not re.fullmatch(r"[0-9]+", header):
        raise ValueError(f"bad entry count: {header!r}")
    if int(header) != len(lines) - 1:
        raise ValueError(f"expected {header} entries, found {len(lines) - 1}")
    return [re.findall(r"[^ \t\r]+", line) for line in lines[1:]]


def smallest_most_frequent_path(text: str) -> str:
    """Solve the START/END form for one thread. text holds N and then N entries.

    Return the most frequent path. A tie goes to the lexicographically smallest path.
    """
    tree = _PathTree()
    active = 0
    for fields in _read_entries(text):
        if len(fields) != 2 or not _NAME.fullmatch(fields[1]):
            raise ValueError(f"bad entry: {fields!r}")
        event, name = fields
        if event == "START":
            active = tree.enter(active, name)
        elif event == "END":
            active = tree.leave(active, name)
        else:
            raise ValueError(f"bad event: {event!r}")
    return tree.path(tree.smallest_most_frequent())


def smallest_most_frequent_path_all_threads(text: str) -> str:
    """Solve the START/END form for interleaved threads. text holds N and then N entries.

    Return the one path that is most frequent over all threads together. A tie goes
    to the lexicographically smallest path, compared name by name.
    """
    tree = _PathTree()  # Shared, so equal paths in different threads add up.
    active: Dict[str, int] = {}  # Each thread has its own position in the tree.
    for fields in _read_entries(text):
        if len(fields) != 3:
            raise ValueError(f"bad entry: {fields!r}")
        event, thread_id, name = fields
        node = active.get(thread_id, 0)
        if event == "START":
            active[thread_id] = tree.enter(node, name)
        elif event == "END":
            active[thread_id] = tree.leave(node, name)
        else:
            raise ValueError(f"bad event: {event!r}")
    return tree.path(tree.smallest_most_frequent())


class CallPathTracker:
    """Follows the calls of one thread and reports its most frequent call path.

    tie_rule decides between paths with the same count. "first" picks the path that
    reached that count first. "deeper" and "shallower" compare the depth, and then
    pick the path that reached that count first. Another rule raises ValueError.
    """

    def __init__(self, tie_rule: str = "first") -> None:
        if tie_rule not in TIE_RULES:
            raise ValueError(f"unknown tie rule: {tie_rule!r}")
        self._tie_rule = tie_rule
        self._tree = _PathTree()
        self._active = 0
        self._best = 0

    def enter(self, name: str) -> None:
        """Record a call to name. Raise ValueError when name is not a valid function name."""
        if not _NAME.fullmatch(name):
            raise ValueError(f"bad function name: {name!r}")
        self._active = self._tree.enter(self._active, name)
        if self._beats_best(self._active):
            self._best = self._active

    def exit(self, name: str) -> None:
        """Record a return from name. Raise ValueError when name is not the active function."""
        self._active = self._tree.leave(self._active, name)

    def best_path(self) -> str:
        """Return the winning path so far, or "" when nothing was entered."""
        return self._tree.path(self._best)

    def best_count(self) -> int:
        """Return how often the winning path occurred, or 0 when nothing was entered."""
        return self._tree.count[self._best]

    def _beats_best(self, node: int) -> bool:
        count, depth = self._tree.count, self._tree.depth
        if count[node] != count[self._best]:
            return count[node] > count[self._best]
        # The comparisons are strict, so an equal path never replaces an earlier one.
        if self._tie_rule == "deeper":
            return depth[node] > depth[self._best]
        if self._tie_rule == "shallower":
            return depth[node] < depth[self._best]
        return False
