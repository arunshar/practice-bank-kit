"""Tree cluster protocol: count the machines and map the topology by message passing.

Every machine answers for its whole subtree. A request travels down from the root, each
machine waits for its children, and one combined answer travels back up.

Machine          runs on a network that delivers each message once, in any order.
ReliableMachine  runs on a network that can lose, repeat, delay and reorder messages.
"""
from __future__ import annotations

import json
from dataclasses import dataclass, field
from typing import Callable, Iterable, Optional

COUNT = "count"
TOPOLOGY = "topology"
TOPOLOGY_JSON = "topologyJson"
KINDS = frozenset({COUNT, TOPOLOGY, TOPOLOGY_JSON})
RESERVED = frozenset("|(),[]")
DIGITS = frozenset("0123456789")

Send = Callable[[str, str], None]
Output = Callable[[str], None]


def _validate_node(node_id: str, children: tuple[str, ...], parent: Optional[str]) -> None:
    """Raise ValueError for a bad id, a repeated neighbor or a self link."""
    names = [node_id, *children]
    if parent is not None:
        names.append(parent)
    for name in names:
        if not isinstance(name, str) or not name or RESERVED & set(name):
            raise ValueError(f"invalid machine id: {name!r}")
    if len(set(names)) != len(names):
        raise ValueError(f"machine {node_id!r} has a duplicate neighbor or a self link")


def _to_count(text: str) -> int:
    """Parse a positive decimal written in ASCII digits."""
    if not text or not DIGITS.issuperset(text) or int(text) == 0:
        raise ValueError(f"invalid count: {text!r}")
    return int(text)


def _merge(kind: str, node_id: str, replies: dict[str, str]) -> str:
    """Combine the children's answers into the answer for this machine's subtree.

    A "topology" answer holds only the text that follows the machine's own id.
    """
    if kind == COUNT:
        return str(1 + sum(_to_count(text) for text in replies.values()))
    parts = list(replies.items())
    if kind == TOPOLOGY:
        if not parts:
            return "[]"
        return "(" + ",".join(child + text for child, text in parts) + ")"
    fragments = ",".join(text for _, text in parts)
    return f'{{"node":{json.dumps(node_id)},"children":[{fragments}]}}'


def _render(kind: str, node_id: str, is_alone: bool, answer: str) -> str:
    """Format the root's answer for printing."""
    if kind != TOPOLOGY:
        return answer
    return node_id if is_alone else node_id + answer


class Machine:
    """A machine on a network that delivers every message exactly once.

    A request is the bare kind. A count reply is a bare number, and a map reply is
    "<kind>Response|<sender id>|<subtree>".
    """

    def __init__(self, node_id: str, children: Iterable[str], parent: Optional[str],
                 send_async_message: Send, print_result: Output = print) -> None:
        self.node_id = node_id
        self.children = tuple(children)
        self.parent = parent
        _validate_node(node_id, self.children, parent)
        self._child_set = frozenset(self.children)
        self.sendAsyncMessage = send_async_message
        self._output = print_result
        self._pending: dict[str, dict[str, str]] = {}

    def receiveMessage(self, fromNodeId: Optional[str], message: str) -> None:
        """Handle one delivered message. fromNodeId is None for an outside caller."""
        if message in KINDS:
            self._handle_request(fromNodeId, message)
        else:
            self._handle_reply(fromNodeId, message)

    def _handle_request(self, sender: Optional[str], kind: str) -> None:
        if sender != self.parent:
            raise ValueError(f"{self.node_id!r} cannot take a request from {sender!r}")
        if kind in self._pending:
            return
        self._pending[kind] = {}
        if not self.children:
            self._complete(kind)
            return
        for child in self.children:
            self.sendAsyncMessage(child, kind)

    def _handle_reply(self, sender: Optional[str], message: str) -> None:
        if sender not in self._child_set:
            raise ValueError(f"{self.node_id!r} cannot take a reply from {sender!r}")
        kind, body = self._parse_reply(sender, message)
        replies = self._pending.get(kind)
        if replies is None or sender in replies:
            return
        replies[sender] = body
        if len(replies) == len(self.children):
            self._complete(kind)

    def _complete(self, kind: str) -> None:
        replies = self._pending.pop(kind)
        answer = _merge(kind, self.node_id, replies)
        if self.parent is None:
            self._output(_render(kind, self.node_id, not self.children, answer))
        elif kind == COUNT:
            self.sendAsyncMessage(self.parent, answer)
        else:
            self.sendAsyncMessage(self.parent, f"{kind}Response|{self.node_id}|{answer}")

    @staticmethod
    def _parse_reply(sender: str, message: str) -> tuple[str, str]:
        for kind in (TOPOLOGY, TOPOLOGY_JSON):
            prefix = f"{kind}Response|{sender}|"
            if message.startswith(prefix):
                return kind, message[len(prefix):]
        _to_count(message)
        return COUNT, message


@dataclass
class _Request:
    """The progress of one request on one machine."""

    replies: dict[str, str] = field(default_factory=dict)
    answer: Optional[str] = None


class ReliableMachine:
    """A machine on a network that can lose, repeat, delay and reorder messages.

    Messages are "request|<kind>|<request id>" and "reply|<kind>|<request id>|<answer>".
    Each request is tracked under its (kind, request id) pair, so every machine is counted
    exactly once. Lost messages are repaired by the retries in on_timer.
    """

    def __init__(self, node_id: str, children: Iterable[str], parent: Optional[str],
                 send_async_message: Send, print_result: Output = print) -> None:
        self.node_id = node_id
        self.children = tuple(children)
        self.parent = parent
        _validate_node(node_id, self.children, parent)
        self.sendAsyncMessage = send_async_message
        self._output = print_result
        self._requests: dict[tuple[str, str], _Request] = {}

    def start(self, kind: str, request_id: str) -> None:
        """Deliver a request from outside the cluster to the root."""
        self.receiveMessage(None, f"request|{kind}|{request_id}")

    def receiveMessage(self, fromNodeId: Optional[str], message: str) -> None:
        """Handle one delivered message, which may be late or repeated."""
        fields = message.split("|")
        shape = (fields[0], len(fields))
        if shape not in (("request", 3), ("reply", 4)):
            raise ValueError(f"malformed message: {message!r}")
        kind, request_id = fields[1], fields[2]
        if kind not in KINDS or not request_id:
            raise ValueError(f"malformed message: {message!r}")
        if fields[0] == "request":
            self._handle_request(fromNodeId, (kind, request_id))
        else:
            self._handle_reply(fromNodeId, (kind, request_id), fields[3])

    def on_timer(self) -> None:
        """Ask again every child that has not answered an open request."""
        for key, request in list(self._requests.items()):
            if request.answer is None:
                self._ask_children(key, request)

    def _ask_children(self, key: tuple[str, str], request: _Request) -> None:
        kind, request_id = key
        for child in self.children:
            if child not in request.replies:
                self.sendAsyncMessage(child, f"request|{kind}|{request_id}")

    def _handle_request(self, sender: Optional[str], key: tuple[str, str]) -> None:
        if sender != self.parent:
            raise ValueError(f"{self.node_id!r} cannot take a request from {sender!r}")
        if key in self._requests:
            return
        request = self._requests[key] = _Request()
        if self.children:
            self._ask_children(key, request)
        else:
            self._complete(key, request)

    def _handle_reply(self, sender: Optional[str], key: tuple[str, str], body: str) -> None:
        if key[0] == COUNT:
            _to_count(body)
        request = self._requests.get(key)
        if request is None or sender in request.replies:
            return
        request.replies[sender] = body
        if len(request.replies) == len(self.children):
            self._complete(key, request)

    def _complete(self, key: tuple[str, str], request: _Request) -> None:
        kind, request_id = key
        request.answer = _merge(kind, self.node_id, request.replies)
        if self.parent is None:
            self._output(_render(kind, self.node_id, not self.children, request.answer))
        else:
            self.sendAsyncMessage(self.parent, f"reply|{kind}|{request_id}|{request.answer}")
