"""A chat system for many threads inside one process.

Clients connect to a ChatServer, join channels, send text and receive messages.
"""

from __future__ import annotations

import math
import threading
from collections import deque
from dataclasses import dataclass

DROP_OLDEST = "drop_oldest"
DROP_NEWEST = "drop_newest"
DISCONNECT = "disconnect"

# Locks, in the only order in which one thread may nest them:
#     client state lock  ->  channel lock  ->  inbox lock
#     client state lock  ->  server registry lock
# A thread that holds the registry lock or an inbox lock takes no other lock.


class ChatError(Exception):
    """Base class of every chat-specific error."""


class DuplicateNameError(ChatError):
    """The client name is already connected."""


class NotMemberError(ChatError):
    """The client is not a member of the channel."""


class ClosedError(ChatError):
    """The client is disconnected or the server is closed."""


@dataclass(frozen=True)
class Message:
    """One chat message. `seq` counts 1, 2, 3, ... inside its channel."""

    channel: str
    sender: str
    seq: int
    text: str


def _check_text(value: object, what: str) -> None:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{what} must be a string that is not blank")


def _check_count(value: object, what: str, minimum: int) -> None:
    # bool is a subclass of int, so it needs its own test.
    if not isinstance(value, int) or isinstance(value, bool) or value < minimum:
        raise ValueError(f"{what} must be an integer of at least {minimum}")


class _Inbox:
    """The queue of one client. Many threads may offer and take."""

    def __init__(self, capacity: int | None, when_full: str) -> None:
        self._capacity = capacity
        self._when_full = when_full
        self._items: deque[Message] = deque()
        self._ready = threading.Condition(threading.Lock())
        self._closed = False
        self._dropped = 0

    def offer(self, message: Message) -> bool:
        """Add a message without waiting. Return False if this call closed the inbox."""
        with self._ready:
            if self._closed:
                return True  # Another thread already closed it.
            if self._capacity is not None and len(self._items) >= self._capacity:
                self._dropped += 1
                if self._when_full == DROP_NEWEST:
                    return True
                if self._when_full == DISCONNECT:
                    self._closed = True
                    self._ready.notify_all()
                    return False
                self._items.popleft()
            self._items.append(message)
            self._ready.notify()
            return True

    def take(self, timeout: float | None) -> Message | None:
        with self._ready:
            # wait_for tests the condition again after every wake-up.
            self._ready.wait_for(lambda: self._items or self._closed, timeout)
            if self._items:
                return self._items.popleft()
            if self._closed:
                raise ClosedError("the client is disconnected")
            return None

    def close(self) -> None:
        with self._ready:
            self._closed = True
            self._ready.notify_all()

    def pending(self) -> int:
        with self._ready:
            return len(self._items)

    def dropped(self) -> int:
        with self._ready:
            return self._dropped


class _Channel:
    """Members, message numbers and recent messages, all guarded by one lock."""

    def __init__(self, name: str, history_size: int) -> None:
        self.name = name
        self._lock = threading.Lock()
        self._members: set[ChatClient] = set()
        self._last_seq = 0
        self._recent: deque[Message] = deque(maxlen=history_size)

    def add(self, client: ChatClient) -> list[Message]:
        # The copy and the add share one lock hold, so no message can fall
        # between the returned history and the first live message.
        with self._lock:
            self._members.add(client)
            return list(self._recent)

    def remove(self, client: ChatClient) -> None:
        with self._lock:
            self._members.discard(client)

    def names(self) -> list[str]:
        with self._lock:
            return sorted(member.name for member in self._members)

    def publish(
        self, sender: ChatClient, text: str, echo: bool
    ) -> tuple[Message, list[ChatClient]] | None:
        """Number and deliver one message, or return None if sender is not a member."""
        overflowed: list[ChatClient] = []
        # Numbering and delivery share one lock hold. Every inbox therefore
        # gets the messages of this channel in number order.
        with self._lock:
            if sender not in self._members:
                return None
            self._last_seq += 1
            message = Message(self.name, sender.name, self._last_seq, text)
            self._recent.append(message)
            for member in self._members:
                if member is sender and not echo:
                    continue
                if not member._inbox.offer(message):
                    overflowed.append(member)
        return message, overflowed


class ChatClient:
    """One connected session. Get it from ChatServer.connect.

    Every method may be called from any thread.
    """

    def __init__(self, server: ChatServer, name: str) -> None:
        self.name = name
        self._server = server
        self._inbox = _Inbox(server._inbox_capacity, server._when_full)
        self._state_lock = threading.Lock()
        self._joined: dict[str, _Channel] = {}
        self._closed = False

    def join(self, channel: str) -> list[Message]:
        """Become a member of the channel, which is created when it is new.

        Return the most recent messages sent before the join, oldest first, up
        to the server's history_size. Return [] if already a member. Raise
        ValueError for a blank name and ClosedError after a disconnect.
        """
        _check_text(channel, "channel")
        # Holding the state lock for the whole join stops a concurrent
        # disconnect from leaving a dead client in the member set.
        with self._state_lock:
            self._require_open()
            if channel in self._joined:
                return []
            target = self._server._get_or_create_channel(channel)
            self._joined[channel] = target
            return target.add(self)

    def leave(self, channel: str) -> bool:
        """Stop being a member. Return True if the client was a member.

        Messages that were already delivered can still be received. Raise
        ValueError for a blank name and ClosedError after a disconnect.
        """
        _check_text(channel, "channel")
        with self._state_lock:
            self._require_open()
            target = self._joined.pop(channel, None)
            if target is None:
                return False
            target.remove(self)
            return True

    def send(self, channel: str, text: str) -> Message:
        """Deliver text to every current member and return the message.

        Delivery is finished when this returns, and it never waits for a
        receiver to read. Raise ValueError for a blank channel or text,
        NotMemberError for a non-member and ClosedError after a disconnect.
        """
        _check_text(channel, "channel")
        _check_text(text, "text")
        with self._state_lock:
            self._require_open()
            target = self._joined.get(channel)
        result = None
        if target is not None:
            result = target.publish(self, text, self._server._echo)
        if result is None:
            # Either it never joined, or a leave or disconnect won the race.
            with self._state_lock:
                self._require_open()
            raise NotMemberError(f"{self.name!r} is not in {channel!r}")
        message, overflowed = result
        # No lock is held here, so taking each client's state lock is safe.
        for client in overflowed:
            client.disconnect()
        return message

    def receive(self, timeout: float | None = None) -> Message | None:
        """Remove and return the oldest waiting message.

        Wait up to `timeout` seconds, or without limit when it is None. Return
        None when the time runs out. After a disconnect, return the messages
        that are left and then raise ClosedError. Raise ValueError when timeout
        is negative or is not a finite number.
        """
        if timeout is not None:
            if isinstance(timeout, bool) or not isinstance(timeout, (int, float)):
                raise ValueError("timeout must be a number or None")
            # This form also refuses NaN, and it accepts integers of any size.
            if not 0 <= timeout < math.inf:
                raise ValueError("timeout must be finite and at least 0")
            timeout = min(timeout, threading.TIMEOUT_MAX)
        return self._inbox.take(timeout)

    def disconnect(self) -> None:
        """Leave every channel, wake blocked receivers and free the name.

        Calling it again has no effect.
        """
        with self._state_lock:
            if self._closed:
                return
            self._closed = True
            self._inbox.close()
            for channel in self._joined.values():
                channel.remove(self)
            self._joined.clear()
            self._server._forget(self)

    @property
    def pending(self) -> int:
        """Return how many messages wait to be received."""
        return self._inbox.pending()

    @property
    def dropped(self) -> int:
        """Return how many messages this client lost because its inbox was full."""
        return self._inbox.dropped()

    def _require_open(self) -> None:
        if self._closed:
            raise ClosedError(f"{self.name!r} is disconnected")


class ChatServer:
    """The shared entry point that connects clients and owns the channels."""

    def __init__(
        self,
        inbox_capacity: int | None = None,
        when_full: str = DROP_OLDEST,
        history_size: int = 0,
        echo: bool = True,
    ) -> None:
        """Create a server.

        inbox_capacity: most messages one client may have waiting, None for no limit.
        when_full: DROP_OLDEST, DROP_NEWEST or DISCONNECT, for a full inbox.
        history_size: how many recent messages a channel shows to a new member.
        echo: whether a sender also receives its own message.
        Raise ValueError for a bad setting.
        """
        if inbox_capacity is not None:
            _check_count(inbox_capacity, "inbox_capacity", 1)
        if when_full not in (DROP_OLDEST, DROP_NEWEST, DISCONNECT):
            raise ValueError(f"unknown when_full rule: {when_full!r}")
        _check_count(history_size, "history_size", 0)
        if not isinstance(echo, bool):
            raise ValueError("echo must be True or False")
        self._inbox_capacity = inbox_capacity
        self._when_full = when_full
        self._history_size = history_size
        self._echo = echo
        self._lock = threading.Lock()  # Guards the three fields below.
        self._clients: dict[str, ChatClient] = {}
        self._channels: dict[str, _Channel] = {}
        self._closed = False

    def connect(self, name: str) -> ChatClient:
        """Return a new client session with this name.

        Raise ValueError for a blank name, DuplicateNameError if the name is
        connected now, and ClosedError after close.
        """
        _check_text(name, "name")
        client = ChatClient(self, name)
        with self._lock:
            if self._closed:
                raise ClosedError("the server is closed")
            if name in self._clients:
                raise DuplicateNameError(f"{name!r} is already connected")
            self._clients[name] = client
        return client

    def members(self, channel: str) -> list[str]:
        """Return the member names in sorted order, or [] for an unknown channel."""
        _check_text(channel, "channel")
        with self._lock:
            target = self._channels.get(channel)
        return target.names() if target is not None else []

    def close(self) -> None:
        """Refuse new clients and disconnect every current one."""
        with self._lock:
            self._closed = True
            clients = list(self._clients.values())
        for client in clients:
            client.disconnect()

    def _get_or_create_channel(self, name: str) -> _Channel:
        with self._lock:
            channel = self._channels.get(name)
            if channel is None:
                channel = _Channel(name, self._history_size)
                self._channels[name] = channel
            return channel

    def _forget(self, client: ChatClient) -> None:
        with self._lock:
            del self._clients[client.name]
