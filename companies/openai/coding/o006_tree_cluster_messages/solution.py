"""o006: count the machines of a tree cluster and map its topology with messages.

Machine          solves Tasks 1 and 2 on a network that delivers each message once.
ReliableMachine  solves Task 3, where a message can be lost, repeated or reordered.
"""
from __future__ import annotations

import json
from typing import Callable, Iterable, Optional

COUNT = "count"
TOPOLOGY = "topology"
TOPOLOGY_JSON = "topologyJson"
KINDS = (COUNT, TOPOLOGY, TOPOLOGY_JSON)

SendFunction = Callable[[str, str], None]
PrintFunction = Callable[[str], None]

_ID_DELIMITERS = set("|(),[]")
_ASCII_DIGITS = set("0123456789")


# ---------------------------------------------------------------- shared helpers

def _check_wiring(node_id: str, children: tuple[str, ...], parent: Optional[str]) -> None:
    """Reject ids that would make a message or the printed map ambiguous."""
    neighbors = children if parent is None else children + (parent,)
    for name in (node_id,) + neighbors:
        if not isinstance(name, str) or not name or _ID_DELIMITERS & set(name):
            raise ValueError(f"bad machine id: {name!r}")
    if node_id in neighbors or len(set(neighbors)) != len(neighbors):
        raise ValueError(f"machine {node_id!r} has a repeated neighbor or lists itself")


def _parse_count(text: str) -> int:
    """Read a positive decimal. str.isdigit would also accept non-ASCII digits."""
    if not text or not set(text) <= _ASCII_DIGITS or int(text) == 0:
        raise ValueError(f"bad count: {text!r}")
    return int(text)


def _combine(kind: str, node_id: str, children: tuple[str, ...], replies: dict[str, str]) -> str:
    """Build the answer for a whole subtree from the children's answers.

    Children appear in their listed order, so arrival order never shows. A leaf needs no
    special case here, because its child list is empty.
    """
    if kind == COUNT:
        return str(1 + sum(_parse_count(replies[child]) for child in children))
    if kind == TOPOLOGY:
        # The parent writes the child's id, so a machine sends only what follows its id.
        if not children:
            return "[]"
        return "(" + ",".join(child + replies[child] for child in children) + ")"
    # Joining finished fragments avoids json.dumps on a deep object, which recurses.
    inner = ",".join(replies[child] for child in children)
    return f'{{"node":{json.dumps(node_id)},"children":[{inner}]}}'


def _final_text(kind: str, node_id: str, children: tuple[str, ...], answer: str) -> str:
    """Turn the root's own answer into the line that it prints."""
    if kind == TOPOLOGY:
        return node_id + answer if children else node_id
    return answer


# ---------------------------------------------------------------- Tasks 1 and 2

class Machine:
    """One machine on a network that delivers every message exactly once, in any order.

    Requests are the bare words "count", "topology" and "topologyJson". A count reply is a
    bare number. A map reply is "<kind>Response|<sender id>|<subtree>".
    """

    def __init__(self, node_id: str, children: Iterable[str], parent: Optional[str],
                 send_async_message: SendFunction, print_result: PrintFunction = print) -> None:
        self.node_id = node_id
        self.children = tuple(children)
        self.parent = parent
        _check_wiring(node_id, self.children, parent)
        self.sendAsyncMessage = send_async_message
        self._print = print_result
        # kind -> answers so far. A kind is a key only while its round is running.
        self._replies: dict[str, dict[str, str]] = {}

    def receiveMessage(self, fromNodeId: Optional[str], message: str) -> None:
        """Handle one delivered message. fromNodeId is None for a message from outside."""
        if message in KINDS:
            self._on_request(fromNodeId, message)
        else:
            self._on_reply(fromNodeId, message)

    def _on_request(self, sender: Optional[str], kind: str) -> None:
        # The root's parent is None, so this one test covers the outside caller too.
        if sender != self.parent:
            raise ValueError(f"{self.node_id!r} got a request from {sender!r}")
        if kind in self._replies:
            return  # The running round will answer this request as well.
        self._replies[kind] = {}
        for child in self.children:
            self.sendAsyncMessage(child, kind)
        if not self.children:
            self._finish(kind)

    def _on_reply(self, sender: Optional[str], message: str) -> None:
        if sender not in self.children:
            raise ValueError(f"{self.node_id!r} got a reply from {sender!r}")
        kind, body = self._decode_reply(sender, message)
        replies = self._replies.get(kind)
        if replies is None or sender in replies:
            return  # No round is waiting for this child.
        replies[sender] = body
        if len(replies) == len(self.children):
            self._finish(kind)

    def _finish(self, kind: str) -> None:
        # Clear the state first, so the machine is ready for a new round at once.
        answer = _combine(kind, self.node_id, self.children, self._replies.pop(kind))
        if self.parent is None:
            self._print(_final_text(kind, self.node_id, self.children, answer))
        elif kind == COUNT:
            self.sendAsyncMessage(self.parent, answer)
        else:
            self.sendAsyncMessage(self.parent, f"{kind}Response|{self.node_id}|{answer}")

    @staticmethod
    def _decode_reply(sender: str, message: str) -> tuple[str, str]:
        for kind in (TOPOLOGY, TOPOLOGY_JSON):
            header = f"{kind}Response|{sender}|"
            if message.startswith(header):
                return kind, message[len(header):]
        _parse_count(message)  # Raises ValueError when the message is not a count either.
        return COUNT, message


# ---------------------------------------------------------------- Task 3

class _Round:
    """What one machine knows about one request."""

    def __init__(self) -> None:
        self.replies: dict[str, str] = {}
        self.answer: Optional[str] = None  # Set once, then kept for repeated requests.


class ReliableMachine:
    """Task 3: one machine on a network that can lose, repeat, delay and reorder messages.

    Messages are "request|<kind>|<request id>" and "reply|<kind>|<request id>|<answer>".
    """

    def __init__(self, node_id: str, children: Iterable[str], parent: Optional[str],
                 send_async_message: SendFunction, print_result: PrintFunction = print) -> None:
        self.node_id = node_id
        self.children = tuple(children)
        self.parent = parent
        _check_wiring(node_id, self.children, parent)
        self.sendAsyncMessage = send_async_message
        self._print = print_result
        self._rounds: dict[tuple[str, str], _Round] = {}

    def start(self, kind: str, request_id: str) -> None:
        """Deliver a request from outside the cluster to this machine, which must be the root."""
        self.receiveMessage(None, f"request|{kind}|{request_id}")

    def receiveMessage(self, fromNodeId: Optional[str], message: str) -> None:
        """Handle one delivered message, which may be a repeat or may be very late."""
        parts = message.split("|", 3)
        well_formed = (len(parts) >= 3 and parts[1] in KINDS and parts[2] != ""
                       and (parts[0], len(parts)) in (("request", 3), ("reply", 4)))
        if not well_formed:
            raise ValueError(f"bad message: {message!r}")
        key = (parts[1], parts[2])
        if parts[0] == "request":
            self._on_request(fromNodeId, key)
        else:
            self._on_reply(fromNodeId, key, parts[3])

    def on_timer(self) -> None:
        """Ask again every child that still owes an answer. The harness calls this repeatedly."""
        for key, state in list(self._rounds.items()):
            if state.answer is None:
                self._ask_missing(key, state)

    def _ask_missing(self, key: tuple[str, str], state: _Round) -> None:
        for child in self.children:
            if child not in state.replies:
                self.sendAsyncMessage(child, f"request|{key[0]}|{key[1]}")

    def _on_request(self, sender: Optional[str], key: tuple[str, str]) -> None:
        if sender != self.parent:
            raise ValueError(f"{self.node_id!r} got a request from {sender!r}")
        state = self._rounds.get(key)
        if state is None:
            state = self._rounds[key] = _Round()
            self._ask_missing(key, state)
            if not self.children:
                self._finish(key, state)
        elif state.answer is not None and self.parent is not None:
            # The parent asked again, so the first reply may be lost. Send the saved one.
            self._send_answer(key, state.answer)

    def _on_reply(self, sender: Optional[str], key: tuple[str, str], body: str) -> None:
        if sender not in self.children:
            raise ValueError(f"{self.node_id!r} got a reply from {sender!r}")
        if key[0] == COUNT:
            _parse_count(body)
        state = self._rounds.get(key)
        if state is None or sender in state.replies:
            return  # Unknown request, or this child has been counted already.
        state.replies[sender] = body
        if len(state.replies) == len(self.children):
            self._finish(key, state)

    def _finish(self, key: tuple[str, str], state: _Round) -> None:
        kind = key[0]
        state.answer = _combine(kind, self.node_id, self.children, state.replies)
        if self.parent is None:
            self._print(_final_text(kind, self.node_id, self.children, state.answer))
        else:
            self._send_answer(key, state.answer)

    def _send_answer(self, key: tuple[str, str], answer: str) -> None:
        self.sendAsyncMessage(self.parent, f"reply|{key[0]}|{key[1]}|{answer}")
