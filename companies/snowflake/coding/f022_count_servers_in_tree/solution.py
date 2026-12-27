"""f022: count the servers of a tree when they can only exchange messages.

Node            solves Part 1, where each message arrives exactly once, in any order.
RepeatSafeNode  solves Part 2, where a message can arrive more than once.
ReliableNode    solves Part 3, where a message can also be lost.
HostNode        solves the 2026 interface, where a server is not told who its parent is.
"""
from __future__ import annotations

import time
from dataclasses import dataclass
from threading import Lock
from typing import Any, Callable, Optional, Sequence
from uuid import uuid4

REQUEST_COUNT = "request_count"
REPLY_COUNT = "reply_count"


@dataclass
class Message:
    """One message: its kind, the id of the count that it belongs to, and its data."""

    kind: str
    request_id: str
    payload: dict[str, Any]


# The network gets (from_node_id, to_node_id, message) and later runs call() on the target.
Network = Callable[[str, str, Message], None]
PrintFunction = Callable[[int], None]


@dataclass
class _InFlight:
    """What a server remembers about a count while some children still owe a reply."""

    requester: Optional[str]
    pending: set[str]
    total: int = 1  # The server counts itself first.


def _is_name(value: object) -> bool:
    return isinstance(value, str) and value != ""


# ---------------------------------------------------------------- Part 1

class Node:
    """One server on a network that delivers every message exactly once, in any order."""

    def __init__(self, node_id: str, parent_id: Optional[str], children: Sequence[str],
                 network: Network, print_result: PrintFunction = print) -> None:
        """Store the wiring. Raise ValueError for an empty id, a repeated neighbor or a self link."""
        neighbors = list(children) + ([] if parent_id is None else [parent_id])
        if not all(_is_name(name) for name in [node_id, *neighbors]):
            raise ValueError("every id must be a nonempty string")
        if node_id in neighbors or len(set(neighbors)) != len(neighbors):
            raise ValueError(f"{node_id!r} lists itself or repeats a neighbor")
        self.node_id = node_id
        self.parent_id = parent_id
        self.children = list(children)
        self._network = network
        self._print = print_result
        self._lock = Lock()  # Guards the state below. It is never held during a send or a print.
        self._in_flight: dict[str, _InFlight] = {}

    def send_async(self, to_node_id: str, message: Message) -> None:
        """Hand a message to the network. This method is given, so do not change it."""
        self._network(self.node_id, to_node_id, message)

    def call(self, from_node_id: Optional[str], message: Message) -> None:
        """Handle one delivered message. from_node_id is None for a message from outside.

        Raise ValueError, and change nothing, for a malformed message or a wrong sender.
        """
        if not _is_name(message.request_id):
            raise ValueError(f"bad request id: {message.request_id!r}")
        if message.kind == REQUEST_COUNT:
            self._check_requester(from_node_id)
            self._on_request(from_node_id, message.request_id)
        elif message.kind == REPLY_COUNT:
            count = self._read_reply(from_node_id, message.payload)
            self._on_reply(from_node_id, message.request_id, count)
        else:
            raise ValueError(f"unknown message kind: {message.kind!r}")

    # ---- validation

    def _check_requester(self, sender: Optional[str]) -> None:
        # The root's parent is None, so this one test also covers the outside caller.
        if sender != self.parent_id:
            raise ValueError(f"{self.node_id!r} got a request from {sender!r}")

    def _read_reply(self, sender: Optional[str], payload: dict[str, Any]) -> int:
        if (sender not in self.children or not isinstance(payload, dict)
                or payload.get("child_id") != sender):
            raise ValueError(f"{self.node_id!r} got a reply from {sender!r} with {payload!r}")
        count = payload.get("count")
        if not isinstance(count, int) or isinstance(count, bool) or count < 1:
            raise ValueError(f"bad count: {count!r}")
        return count

    # ---- protocol

    def _on_request(self, sender: Optional[str], request_id: str) -> None:
        if not self.children:
            self._report(sender, request_id, 1)
            return
        # Record the state before the first send, because a reply can come back at once.
        with self._lock:
            self._in_flight[request_id] = _InFlight(sender, set(self.children))
        self._ask_children(request_id)

    def _on_reply(self, sender: str, request_id: str, count: int) -> None:
        with self._lock:
            state = self._in_flight.get(request_id)
            if state is None or sender not in state.pending:
                return  # No count is waiting for this child.
            state.pending.remove(sender)
            state.total += count
            if state.pending:
                return
            # Exactly one thread can reach this line for one count.
            del self._in_flight[request_id]
            self._remember(request_id, state.total)
        self._report(state.requester, request_id, state.total)

    def _remember(self, request_id: str, total: int) -> None:
        """Hook for Part 2. It runs while the lock is held."""

    def _deliver(self, to_node_id: str, message: Message) -> None:
        """Send one protocol message. This is a hook for Part 3."""
        self.send_async(to_node_id, message)

    def _ask_children(self, request_id: str) -> None:
        for child in self.children:
            self._deliver(child, Message(REQUEST_COUNT, request_id, {}))

    def _report(self, requester: Optional[str], request_id: str, total: int) -> None:
        if requester is None:
            self._print(total)
        else:
            payload = {"count": total, "child_id": self.node_id}
            self._deliver(requester, Message(REPLY_COUNT, request_id, payload))


# ---------------------------------------------------------------- Part 2

class RepeatSafeNode(Node):
    """One server on a network that can deliver a message several times, in any order."""

    def __init__(self, node_id: str, parent_id: Optional[str], children: Sequence[str],
                 network: Network, print_result: PrintFunction = print) -> None:
        """Take the same arguments as Node."""
        super().__init__(node_id, parent_id, children, network, print_result)
        self._completed: dict[str, int] = {}  # request id -> finished subtree total

    def _on_request(self, sender: Optional[str], request_id: str) -> None:
        # One lock block decides between finished, running and new. Two copies of a request
        # that arrive together therefore cannot both start the count.
        with self._lock:
            saved = self._completed.get(request_id)
            if saved is None:
                if request_id in self._in_flight:
                    return  # The running count will answer this copy too.
                if self.children:
                    self._in_flight[request_id] = _InFlight(sender, set(self.children))
                else:
                    self._completed[request_id] = 1
        if saved is not None:
            if sender is not None:  # The root has printed already, so it stays silent.
                self._report(sender, request_id, saved)
        elif self.children:
            self._ask_children(request_id)
        else:
            self._report(sender, request_id, 1)

    def _remember(self, request_id: str, total: int) -> None:
        self._completed[request_id] = total


# ---------------------------------------------------------------- Part 3

_TRANSPORT = "transport"


@dataclass
class _OutboxItem:
    """A message that the receiver has not confirmed yet."""

    to_node_id: str
    packet: Message
    due: float   # The clock time of the next retry.
    wait: float  # The wait that led to that time.


class ReliableNode(RepeatSafeNode):
    """One server on a network that can lose, repeat, delay and reorder messages.

    Every server in the tree must be a ReliableNode, because they share a message format.
    """

    _RETRY_BASE_SECONDS = 0.2
    _RETRY_CAP_SECONDS = 2.0

    def __init__(self, node_id: str, parent_id: Optional[str], children: Sequence[str],
                 network: Network, print_result: PrintFunction = print,
                 clock: Callable[[], float] = time.monotonic) -> None:
        """Take the same arguments as Node, plus a clock that returns seconds."""
        super().__init__(node_id, parent_id, children, network, print_result)
        self._clock = clock
        self._transport_lock = Lock()
        self._outbox: dict[str, _OutboxItem] = {}
        self._handled: set[str] = set()  # ids of the packets that were handled before

    def _deliver(self, to_node_id: str, message: Message) -> None:
        """Send a message to a neighbor so that it arrives even if the network loses copies."""
        message_id = str(uuid4())
        packet = Message(_TRANSPORT, message.request_id, {
            "type": "data", "message_id": message_id,
            "inner_kind": message.kind, "inner_payload": message.payload})
        wait = self._RETRY_BASE_SECONDS
        # Store first and send second, so a very fast ACK finds the entry.
        with self._transport_lock:
            self._outbox[message_id] = _OutboxItem(to_node_id, packet, self._clock() + wait, wait)
        self.send_async(to_node_id, packet)

    def on_timer_tick(self) -> None:
        """Do the work that is due at the current clock time. The harness calls this often."""
        now = self._clock()
        with self._transport_lock:
            due = [item for item in self._outbox.values() if item.due <= now]
            for item in due:
                # Doubling the stored wait avoids 2 ** attempts, which overflows a float.
                item.wait = min(item.wait * 2, self._RETRY_CAP_SECONDS)
                item.due = now + item.wait
        for item in due:
            self.send_async(item.to_node_id, item.packet)

    def is_idle(self) -> bool:
        """Return True when no message of this server still needs to be sent again."""
        with self._transport_lock:
            return not self._outbox

    def call(self, from_node_id: Optional[str], message: Message) -> None:
        """Handle one delivered message. from_node_id is None for a message from outside.

        Raise ValueError, and change nothing, for a malformed message or a wrong sender.
        """
        if from_node_id is None:
            super().call(None, message)  # The outside caller sends a plain request.
            return
        if from_node_id != self.parent_id and from_node_id not in self.children:
            raise ValueError(f"{from_node_id!r} is not a neighbor of {self.node_id!r}")
        packet = message.payload
        if (message.kind != _TRANSPORT or not isinstance(packet, dict)
                or packet.get("type") not in ("data", "ack")):
            raise ValueError(f"bad packet: {message!r}")
        message_id = packet.get("message_id")
        if not _is_name(message_id):
            # Packets without an id would all look like copies of the first one.
            raise ValueError(f"bad message id: {message_id!r}")
        if packet["type"] == "ack":
            with self._transport_lock:
                item = self._outbox.get(message_id)
                # Only the server that the message was sent to can confirm it.
                if item is not None and item.to_node_id == from_node_id:
                    del self._outbox[message_id]
            return
        with self._transport_lock:
            repeated = message_id in self._handled
        if not repeated:
            # Two copies can pass the test together. That is safe, because Part 2 ignores one.
            inner = Message(packet.get("inner_kind"), message.request_id, packet.get("inner_payload"))
            super().call(from_node_id, inner)
            with self._transport_lock:
                self._handled.add(message_id)
        # Confirm every copy, because the ACK for an earlier copy may be lost. Confirm only
        # after the work is done, so a failure in the handler leads to a retry.
        ack = Message(_TRANSPORT, message.request_id, {"type": "ack", "message_id": message_id})
        self.send_async(from_node_id, ack)


# ---------------------------------------------------------------- 2026 interface

class HostNode(RepeatSafeNode):
    """One server that knows only its own id and its children's ids. Messages can repeat."""

    def __init__(self, node_id: str, children: Sequence[str], network: Network,
                 print_result: PrintFunction = print) -> None:
        """Store the wiring. The server is not told who its parent is."""
        super().__init__(node_id, None, children, network, print_result)
        self._parent_known = False

    def sendAsync(self, to_node_id: str, message: Message) -> None:
        """Hand a message to the network. This method is given, so do not change it."""
        self.send_async(to_node_id, message)

    def receive(self, sender_id: Optional[str], message: Message) -> None:
        """Handle one delivered message. sender_id is None for a message from outside.

        Raise ValueError, and change nothing, for a malformed message or a wrong sender.
        """
        self.call(sender_id, message)

    def _check_requester(self, sender: Optional[str]) -> None:
        # The first request tells the server who its parent is, and None means "I am the root".
        with self._lock:
            if not self._parent_known:
                if sender is not None and (not _is_name(sender) or sender == self.node_id
                                           or sender in self.children):
                    raise ValueError(f"{self.node_id!r} got a request from {sender!r}")
                self.parent_id, self._parent_known = sender, True
        super()._check_requester(sender)
