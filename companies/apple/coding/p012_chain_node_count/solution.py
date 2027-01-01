"""Count the nodes in a chain from any node, by messages or by neighbor links."""

from __future__ import annotations

import queue
import threading
from dataclasses import dataclass
from typing import Optional, Sequence

# ---------------------------------------------------------------------------
# Form 1: nodes that can only send messages to their direct neighbors
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class Message:
    """One message between two neighbors."""

    value: int  # Nodes on the sender's side of the link, with the sender included.


class NetworkNode:
    """One node of a chain. It reaches other nodes only through messages.

    The camel-case methods up to receiveMessageFromRight have the names that the
    source gives. Only one thread at a time may call begin, handle_next and the
    receive methods of a node. Any thread may call requestNodeCount at any time.
    """

    def __init__(self) -> None:
        """Create a node with no neighbors."""
        self._left: Optional[NetworkNode] = None
        self._right: Optional[NetworkNode] = None
        # Each entry is (came_from_left, message). None tells the thread to stop.
        self._inbox: queue.SimpleQueue[Optional[tuple[bool, Message]]] = (
            queue.SimpleQueue()
        )
        self._on_left: Optional[int] = None  # Nodes to the left, once known.
        self._on_right: Optional[int] = None  # Nodes to the right, once known.
        self._total: Optional[int] = None
        # Set when the total is known, or when the network has stopped.
        self._settled = threading.Event()

    def isLeftMost(self) -> bool:
        """Return True if this node has no left neighbor."""
        return self._left is None

    def isRightMost(self) -> bool:
        """Return True if this node has no right neighbor."""
        return self._right is None

    def sendMessageToLeft(self, message: Message) -> None:
        """Deliver message to the left neighbor. Raise RuntimeError if there is none."""
        if self._left is None:
            raise RuntimeError("this node has no left neighbor")
        self._left._inbox.put((False, message))

    def sendMessageToRight(self, message: Message) -> None:
        """Deliver message to the right neighbor. Raise RuntimeError if there is none."""
        if self._right is None:
            raise RuntimeError("this node has no right neighbor")
        self._right._inbox.put((True, message))

    def receiveMessageFromLeft(self, message: Message) -> None:
        """Handle a message that came from the left neighbor."""
        self._on_left = message.value
        if not self.isRightMost():
            self.sendMessageToRight(Message(message.value + 1))
        self._finish_if_ready()

    def receiveMessageFromRight(self, message: Message) -> None:
        """Handle a message that came from the right neighbor."""
        self._on_right = message.value
        if not self.isLeftMost():
            self.sendMessageToLeft(Message(message.value + 1))
        self._finish_if_ready()

    def begin(self) -> None:
        """Do the work that needs no message from a neighbor. Call it once."""
        # An end acts as if an empty side had reported zero nodes.
        if self.isLeftMost():
            self.receiveMessageFromLeft(Message(0))
        if self.isRightMost():
            self.receiveMessageFromRight(Message(0))

    def handle_next(self, wait: bool = False) -> bool:
        """Handle the oldest waiting message and return True.

        Return False when no message is waiting. With wait=True, block until a
        message arrives, and return False only when the network stops.
        """
        try:
            entry = self._inbox.get(block=wait)
        except queue.Empty:
            return False
        if entry is None:
            return False
        came_from_left, message = entry
        if came_from_left:
            self.receiveMessageFromLeft(message)
        else:
            self.receiveMessageFromRight(message)
        return True

    def requestNodeCount(self, timeout: Optional[float] = None) -> int:
        """Return the number of nodes in the whole chain.

        Wait until the count is known, for at most timeout seconds, or without a
        limit when timeout is None. Raise TimeoutError when that time is over.
        Raise RuntimeError when the network stopped before the count was known.
        """
        if not self._settled.wait(timeout):
            raise TimeoutError("the node count is not known yet")
        if self._total is None:
            raise RuntimeError("the network stopped before the count was known")
        return self._total

    def _finish_if_ready(self) -> None:
        if self._on_left is not None and self._on_right is not None:
            self._total = self._on_left + 1 + self._on_right
            self._settled.set()  # Set it last, so that a woken reader sees the total.


class ChainNetwork:
    """A chain of NetworkNode objects in one process, with one thread per node.

    A with statement calls start() and stop().
    """

    def __init__(self, size: int) -> None:
        """Build size nodes, listed from left to right in nodes.

        Raise ValueError unless size is an integer of at least 1.
        """
        if isinstance(size, bool) or not isinstance(size, int) or size < 1:
            raise ValueError("size must be an integer of at least 1")
        self.nodes = [NetworkNode() for _ in range(size)]
        for a, b in zip(self.nodes, self.nodes[1:]):
            a._right = b
            b._left = a
        self._threads: list[threading.Thread] = []
        self._stopped = False

    def start(self) -> None:
        """Start the nodes. Raise RuntimeError if the network ever started or stopped."""
        if self._threads or self._stopped:
            raise RuntimeError("a network can start only once")
        self._threads = [
            threading.Thread(target=self._run, args=(node,), daemon=True)
            for node in self.nodes
        ]
        for thread in self._threads:
            thread.start()

    def stop(self) -> None:
        """Stop every node and wake the requests that still wait.

        A count that is already known stays available. A second call does nothing.
        """
        if self._stopped:
            return
        self._stopped = True
        for node in self.nodes:
            node._inbox.put(None)
        for thread in self._threads:
            thread.join()
        for node in self.nodes:
            node._settled.set()

    def __enter__(self) -> ChainNetwork:
        self.start()
        return self

    def __exit__(self, *exc_info: object) -> None:
        self.stop()

    @staticmethod
    def _run(node: NetworkNode) -> None:
        # Only this thread touches the counts of the node, so they need no lock.
        node.begin()
        while node.handle_next(wait=True):
            pass


# ---------------------------------------------------------------------------
# Form 2: nodes whose neighbor links you can follow yourself
# ---------------------------------------------------------------------------

NULL_ID = -1  # The ID that means "no node" in the array form.


# eq=False keeps comparison by identity. repr=False avoids printing the chain.
@dataclass(eq=False, repr=False)
class Node:
    """One node of a chain. A missing neighbor is None."""

    left: Optional[Node] = None
    right: Optional[Node] = None


def count_nodes(start: Optional[Node]) -> int:
    """Return the number of nodes in the chain that contains start.

    The start node may be anywhere in the chain. Return 0 when start is None.
    The chain has no ring, and it must not be changed.
    """
    if start is None:
        return 0

    total = 1  # The start node itself.

    node = start.left
    while node is not None:
        total += 1
        node = node.left

    # Begin again next to the start node, so that it is not counted twice.
    node = start.right
    while node is not None:
        total += 1
        node = node.right

    return total


def count_chain_or_ring(start: Optional[Node]) -> int:
    """Return the number of nodes in the chain or ring that contains start.

    Return 0 when start is None. Raise ValueError when a followed link is not
    returned by the neighbor. The nodes must not be changed.
    """
    if start is None:
        return 0

    total = 1
    node = start
    while node.right is not None:
        following = node.right
        if following.left is not node:
            raise ValueError("a right link is not returned by its neighbor")
        if following is start:
            return total  # A full lap has seen every node of the ring.
        total += 1
        node = following

    # The right side ended, so this is a chain. Count the left side.
    node = start
    while node.left is not None:
        following = node.left
        if following.right is not node:
            raise ValueError("a left link is not returned by its neighbor")
        total += 1
        node = following

    return total


def _check_id(node_id: int, size: int) -> None:
    """Raise ValueError unless node_id is NULL_ID or an index below size."""
    if isinstance(node_id, bool) or not isinstance(node_id, int):
        raise ValueError(f"node ID must be an integer, got {node_id!r}")
    # Without this check, -2 would silently read from the end of the list.
    if not NULL_ID <= node_id < size:
        raise ValueError(f"node ID {node_id} is out of range")


def _count_one_side(
    links: Sequence[int], back_links: Sequence[int], start: int
) -> int:
    """Count the nodes strictly on one side of start, following links."""
    size = len(links)
    count = 0
    node = start
    while True:
        following = links[node]
        _check_id(following, size)
        if following == NULL_ID:
            return count
        # Check the type first, because True == 1 and 1.0 == 1 in Python.
        _check_id(back_links[following], size)
        if back_links[following] != node:
            raise ValueError(f"nodes {node} and {following} disagree on a link")
        if following == start:
            raise ValueError("the nodes form a ring")
        count += 1
        node = following


def count_nodes_from_arrays(
    left: Sequence[int], right: Sequence[int], start: int
) -> int:
    """Return the number of nodes in the chain that contains node ID start.

    left[i] and right[i] are the neighbor IDs of node i, or NULL_ID. Return 0
    when start is NULL_ID. IDs that start cannot reach are not counted. Raise
    ValueError for arrays of different lengths, a bad ID, a followed link that
    the neighbor does not return, or a ring.
    """
    if len(left) != len(right):
        raise ValueError("left and right must have the same length")
    _check_id(start, len(left))  # The length is used only to check IDs.
    if start == NULL_ID:
        return 0
    return (
        1
        + _count_one_side(left, right, start)
        + _count_one_side(right, left, start)
    )
