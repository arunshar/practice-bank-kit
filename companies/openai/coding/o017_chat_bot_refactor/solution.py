"""o017: refactor a legacy chat service with slash-command bots.

Layout of this file:
  1. Part 1, one class per bot behind a shared interface, plus the room.
  2. Part 2, the same bots talking through an event bus.
  3. Extensions: validated commands, middleware, async delivery, channels.
  4. The management-track variant: a chatbot service with providers and tools.

Parts 1 and 2 keep the legacy text exactly, including its odd cases. Behavior
changes live in separate classes or behind an explicit flag.
"""

from __future__ import annotations

import asyncio
import time
from abc import ABC, abstractmethod
from collections import deque
from dataclasses import dataclass, field
from typing import Any, Awaitable, Callable, Iterable, Iterator, Mapping

MEET_LINK = "MEET_LINK"  # stands for the fixed meeting address
TACO = "\N{TACO}"

USER_MEETING_STARTED = "user_meeting_started"
USER_AWAY_STATUS_CHANGED = "user_away_status_changed"
TACOS_GIVEN = "tacos_given"

RATE_LIMIT_NOTICE = "Rate limit exceeded. Please wait."
AWAY_USAGE = "AwayBot: Invalid command. Usage: /away <message>"
MEET_USAGE = "MeetBot: Invalid command. Usage: /meet <username>"
TACO_USAGE = "TacoBot: Invalid command. Usage: /givetaco <tacos> <@username>"


# ---------------------------------------------------------------------------
# Part 1: one class per bot
# ---------------------------------------------------------------------------


def _has_legacy_command(msg: str, word: str) -> bool:
    """The legacy test: `word` sits right after the first character."""
    return msg[1 : 1 + len(word)] == word


def _meeting_status(username: str) -> str:
    return f"@{username} may be in a meeting right now"


class IBotService(ABC):
    """What the room needs from every bot."""

    @property
    def priority(self) -> int:
        """Return the run order. Lower runs first, and the default is 0."""
        return 0

    @abstractmethod
    def should_activate(self, name: str, msg: str) -> bool:
        """Return True when this bot has work to do for the message."""

    @abstractmethod
    def execute(self, name: str, msg: str) -> list[str]:
        """Do the bot's work and return its reply lines, possibly none."""


class AwayBot(IBotService):
    """Replies for away users and handles /away.

    `away_statuses` maps each away user to the status text.
    """

    def __init__(self) -> None:
        self.away_statuses: dict[str, str] = {}

    def _set_away(self, username: str, status: str) -> None:
        """Store or replace the status text of one user."""
        self.away_statuses[username] = status

    def should_activate(self, name: str, msg: str) -> bool:
        """Return True for /away or when the message mentions an away user."""
        return _has_legacy_command(msg, "away") or any(
            user in msg for user in self.away_statuses
        )

    def execute(self, name: str, msg: str) -> list[str]:
        """Return one line per mentioned away user. /away adds no line itself."""
        # The scan comes first, so a new status never answers its own command.
        replies = [
            f"AwayBot: {user} is away: {status}"
            for user, status in self.away_statuses.items()
            if user in msg
        ]
        if _has_legacy_command(msg, "away"):
            self._set_away(name, msg[6:])
            self._status_changed(name, msg[6:])
        return replies

    def _status_changed(self, username: str, status: str) -> None:
        """Hook for the event version."""


def _run_meet(
    name: str, msg: str, fix_guest_name: bool, mark_busy: Callable[[str], None]
) -> list[str]:
    """The /meet rules. `mark_busy` decides how a person gets marked as busy.

    With fix_guest_name=False the guest is stored exactly as the legacy code
    stores it. With True the full guest name is stored, and a /meet without a
    guest does nothing.
    """
    guest = msg[6:]
    if fix_guest_name and not guest:
        return []
    mark_busy(name)
    # Legacy quirk: it cut one character too many from the guest's name.
    mark_busy(guest if fix_guest_name else guest[1:])
    return [f"MeetBot: Google Meet with @{name}, and {guest} starting at {MEET_LINK}"]


class MeetBot(IBotService):
    """MeetBot that marks both people as busy through the given AwayBot."""

    def __init__(self, away_bot: AwayBot, fix_guest_name: bool = False) -> None:
        self._away_bot = away_bot
        self._fix_guest_name = fix_guest_name

    def should_activate(self, name: str, msg: str) -> bool:
        """Return True for the /meet command."""
        return _has_legacy_command(msg, "meet")

    def execute(self, name: str, msg: str) -> list[str]:
        """Return the meeting line. Mark the sender as busy, then the guest."""
        return _run_meet(name, msg, self._fix_guest_name, self._mark_busy)

    def _mark_busy(self, username: str) -> None:
        self._away_bot._set_away(username, _meeting_status(username))


class TacoBot(IBotService):
    """Handles /givetaco. `taco_counts` maps each user to a running total."""

    def __init__(self) -> None:
        self.taco_counts: dict[str, int] = {}

    def should_activate(self, name: str, msg: str) -> bool:
        """Return True for the /givetaco command."""
        return _has_legacy_command(msg, "givetaco")

    def execute(self, name: str, msg: str) -> list[str]:
        """Return the gift line, or nothing when an argument is missing."""
        parts = msg.split(" ")
        if len(parts) < 3:
            return []  # the legacy code raised IndexError here
        return [self._give(name, len(parts[1]), parts[2])]

    def _give(self, giver: str, count: int, recipient: str) -> str:
        username = recipient[1:]  # drop the leading "@"
        total = self.taco_counts.get(username, 0) + count
        self.taco_counts[username] = total
        self._tacos_given(giver, username, count, total)
        return (
            f"TacoBot: @{giver} gave @{recipient} {count} {TACO}'s. "
            f"{recipient} now have {total} {TACO}s."
        )

    def _tacos_given(self, giver: str, recipient: str, count: int, total: int) -> None:
        """Hook for the event version."""


NextHandler = Callable[[str, str], list[str]]


class Middleware(ABC):
    """A step that sees every message before the room records it."""

    @abstractmethod
    def process_message(
        self, name: str, msg: str, next_handler: NextHandler
    ) -> list[str]:
        """Return next_handler(name, msg), or other lines to stop the message."""


class ChatRoom:
    """Keeps the transcript in `messages` and passes each message to the bots.

    The first middleware in the list is the outermost one.
    """

    def __init__(self, middlewares: Iterable[Middleware] = ()) -> None:
        self.messages: list[str] = []
        self._bots: list[IBotService] = []
        self._handler: NextHandler = self._deliver
        for middleware in reversed(list(middlewares)):
            self._handler = self._wrap(middleware, self._handler)

    @staticmethod
    def _wrap(middleware: Middleware, inner: NextHandler) -> NextHandler:
        # A separate function gives each layer its own `middleware` and `inner`.
        return lambda name, msg: middleware.process_message(name, msg, inner)

    def register_bot(self, bot: IBotService) -> None:
        """Add a bot. Equal priorities run in registration order.

        Each call reads the priorities of all bots and sorts them again, so the
        priority of a registered bot must not change.
        """
        self._bots.append(bot)
        self._bots.sort(key=lambda each: each.priority)  # stable sort

    def send_message(self, name: str, msg: str) -> list[str]:
        """Process one message and return the lines added to `messages`.

        Raises ValueError for an empty name. If a bot raises, the error goes to
        the caller and no line of this message is recorded.
        """
        if not name:
            raise ValueError("name must not be empty")
        lines = self._handler(name, msg)
        self.messages.extend(lines)
        return lines

    def _deliver(self, name: str, msg: str) -> list[str]:
        lines = [f"{name}: {msg}"]
        for bot in self._bots:
            if bot.should_activate(name, msg):
                lines.extend(bot.execute(name, msg))
        return lines


def build_direct_room(fix_guest_name: bool = False) -> ChatRoom:
    """Return a fresh room with AwayBot, MeetBot and TacoBot in legacy order."""
    room = ChatRoom()
    away_bot = AwayBot()
    room.register_bot(away_bot)
    room.register_bot(MeetBot(away_bot, fix_guest_name))
    room.register_bot(TacoBot())
    return room


# ---------------------------------------------------------------------------
# Part 2: the bots talk through events
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class Event:
    """Something that happened: a type name and its data."""

    event_type: str
    data: Mapping[str, Any]


class EventBus:
    """Passes events from publishers to subscribers."""

    def __init__(self) -> None:
        self._handlers: dict[str, list[Callable[[Event], None]]] = {}

    def subscribe(self, event_type: str, handler: Callable[[Event], None]) -> None:
        """Call `handler` for every later event of this type."""
        self._handlers.setdefault(event_type, []).append(handler)

    def publish(self, event: Event) -> None:
        """Run every handler of the event's type, in subscription order.

        All handlers have finished when this returns. A handler added during
        the call first sees the next event.
        """
        for handler in tuple(self._handlers.get(event.event_type, ())):
            handler(event)


class EventAwayBot(AwayBot):
    """AwayBot that listens for meetings and announces /away changes."""

    def __init__(self, bus: EventBus) -> None:
        super().__init__()
        self._bus = bus
        bus.subscribe(USER_MEETING_STARTED, self._meeting_started)

    def _meeting_started(self, event: Event) -> None:
        """Mark event.data["username"] as being in a meeting."""
        username = event.data["username"]
        self._set_away(username, _meeting_status(username))

    def _status_changed(self, username: str, status: str) -> None:
        self._bus.publish(
            Event(USER_AWAY_STATUS_CHANGED, {"username": username, "message": status})
        )


class EventMeetBot(IBotService):
    """MeetBot that announces each participant and knows no other bot."""

    def __init__(self, bus: EventBus, fix_guest_name: bool = False) -> None:
        self._bus = bus
        self._fix_guest_name = fix_guest_name

    def should_activate(self, name: str, msg: str) -> bool:
        """Return True for the /meet command."""
        return _has_legacy_command(msg, "meet")

    def execute(self, name: str, msg: str) -> list[str]:
        """Return the meeting line. Announce the sender, then the guest."""
        return _run_meet(name, msg, self._fix_guest_name, self._mark_busy)

    def _mark_busy(self, username: str) -> None:
        self._bus.publish(Event(USER_MEETING_STARTED, {"username": username}))


class EventTacoBot(TacoBot):
    """TacoBot that announces each gift: giver, recipient, count and total."""

    def __init__(self, bus: EventBus) -> None:
        super().__init__()
        self._bus = bus

    def _tacos_given(self, giver: str, recipient: str, count: int, total: int) -> None:
        self._bus.publish(
            Event(
                TACOS_GIVEN,
                {
                    "giver": giver,
                    "recipient": recipient,
                    "count": count,
                    "total": total,
                },
            )
        )


def build_event_room(bus: EventBus, fix_guest_name: bool = False) -> ChatRoom:
    """Return a fresh room whose three bots share only the given bus."""
    room = ChatRoom()
    room.register_bot(EventAwayBot(bus))
    room.register_bot(EventMeetBot(bus, fix_guest_name))
    room.register_bot(EventTacoBot(bus))
    return room


# ---------------------------------------------------------------------------
# Extension 1: validated commands (a deliberate behavior change)
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class Command:
    """A parsed slash command: lower-case name, argument words, raw rest."""

    name: str
    args: tuple[str, ...]
    rest: str

    @staticmethod
    def parse(msg: str) -> Command | None:
        """Return the command, or None when the message is not a command.

        A command starts with "/" followed at once by a word.
        """
        if not msg.startswith("/") or not msg[1:2].strip():
            return None
        pieces = msg[1:].split(None, 1)
        rest = pieces[1].strip() if len(pieces) == 2 else ""
        return Command(pieces[0].lower(), tuple(rest.split()), rest)

    def validate_format(self, expected_arg_count: int) -> bool:
        """Return True when there are exactly that many argument words.

        Raises ValueError for a negative count.
        """
        if expected_arg_count < 0:
            raise ValueError("expected_arg_count must not be negative")
        return len(self.args) == expected_arg_count


def _is_command(msg: str, name: str) -> bool:
    command = Command.parse(msg)
    return command is not None and command.name == name


class ValidatedAwayBot(AwayBot):
    """AwayBot that answers a bare /away with AWAY_USAGE."""

    def should_activate(self, name: str, msg: str) -> bool:
        """Return True for /away or when the message mentions an away user."""
        return _is_command(msg, "away") or any(
            user in msg for user in self.away_statuses
        )

    def execute(self, name: str, msg: str) -> list[str]:
        """Return the mention lines, then the usage line if /away has no text."""
        replies = [
            f"AwayBot: {user} is away: {status}"
            for user, status in self.away_statuses.items()
            if user in msg
        ]
        command = Command.parse(msg)
        if command is not None and command.name == "away":
            if command.rest:
                self._set_away(name, command.rest)
                self._status_changed(name, command.rest)
            else:
                replies.append(AWAY_USAGE)
        return replies


class ValidatedMeetBot(MeetBot):
    """MeetBot that wants exactly one guest, with or without a leading "@"."""

    def __init__(self, away_bot: AwayBot) -> None:
        super().__init__(away_bot, fix_guest_name=True)

    def should_activate(self, name: str, msg: str) -> bool:
        """Return True for the /meet command."""
        return _is_command(msg, "meet")

    def execute(self, name: str, msg: str) -> list[str]:
        """Return the meeting line, or MEET_USAGE without any state change."""
        command = Command.parse(msg)
        if command is None or not command.validate_format(1):
            return [MEET_USAGE]
        guest = command.args[0].removeprefix("@")
        if not guest:
            return [MEET_USAGE]
        return super().execute(name, f"/meet {guest}")


class ValidatedTacoBot(TacoBot):
    """TacoBot that wants a run of taco emojis and then "@username"."""

    def should_activate(self, name: str, msg: str) -> bool:
        """Return True for the /givetaco command."""
        return _is_command(msg, "givetaco")

    def execute(self, name: str, msg: str) -> list[str]:
        """Return the gift line, or TACO_USAGE without any state change."""
        command = Command.parse(msg)
        if command is None or not command.validate_format(2):
            return [TACO_USAGE]
        tacos, recipient = command.args
        if set(tacos) != {TACO} or not recipient.startswith("@") or len(recipient) < 2:
            return [TACO_USAGE]
        return [self._give(name, len(tacos), recipient)]


def build_validated_room(middlewares: Iterable[Middleware] = ()) -> ChatRoom:
    """Return a fresh room with the three validated bots."""
    room = ChatRoom(middlewares)
    away_bot = ValidatedAwayBot()
    room.register_bot(away_bot)
    room.register_bot(ValidatedMeetBot(away_bot))
    room.register_bot(ValidatedTacoBot())
    return room


# ---------------------------------------------------------------------------
# Extension 2: middleware
# ---------------------------------------------------------------------------


class LoggingMiddleware(Middleware):
    """Sends "[LOG] name: msg" to `sink`, then lets the message through."""

    def __init__(self, sink: Callable[[str], None] = print) -> None:
        self._sink = sink

    def process_message(
        self, name: str, msg: str, next_handler: NextHandler
    ) -> list[str]:
        """Log the message and return what the next step returns."""
        self._sink(f"[LOG] {name}: {msg}")
        return next_handler(name, msg)


class RateLimitMiddleware(Middleware):
    """Allows `max_messages` per user in any `window_seconds`.

    A message that is exactly `window_seconds` old no longer counts, and a
    refused message never counts. Raises ValueError unless both are positive.
    """

    def __init__(
        self,
        max_messages: int,
        window_seconds: float,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        if max_messages <= 0 or window_seconds <= 0:
            raise ValueError("max_messages and window_seconds must be positive")
        self._max_messages = max_messages
        self._window = window_seconds
        self._clock = clock
        self._accepted: dict[str, deque[float]] = {}

    def process_message(
        self, name: str, msg: str, next_handler: NextHandler
    ) -> list[str]:
        """Return [RATE_LIMIT_NOTICE] for a user over the limit."""
        now = self._clock()
        accepted = self._accepted.setdefault(name, deque())
        while accepted and now - accepted[0] >= self._window:
            accepted.popleft()
        if len(accepted) >= self._max_messages:
            return [RATE_LIMIT_NOTICE]
        accepted.append(now)
        return next_handler(name, msg)


# ---------------------------------------------------------------------------
# Extension 3: async delivery
# ---------------------------------------------------------------------------


class AsyncEventBus:
    """An event bus whose handlers are coroutine functions."""

    def __init__(self) -> None:
        self._handlers: dict[str, list[Callable[[Event], Awaitable[None]]]] = {}

    def subscribe(
        self, event_type: str, handler: Callable[[Event], Awaitable[None]]
    ) -> None:
        """Call `handler` for every later event of this type."""
        self._handlers.setdefault(event_type, []).append(handler)

    async def publish(self, event: Event) -> None:
        """Run the event's handlers at the same time and wait for all of them.

        If some fail, the others still finish, and then the first failure in
        subscription order is raised.
        """
        handlers = tuple(self._handlers.get(event.event_type, ()))
        results = await asyncio.gather(
            *(handler(event) for handler in handlers), return_exceptions=True
        )
        for result in results:
            if isinstance(result, BaseException):
                raise result


class IAsyncBotService(ABC):
    """A bot whose work may wait on a database or a remote call."""

    @abstractmethod
    def should_activate(self, name: str, msg: str) -> bool:
        """Return True when this bot has work to do for the message."""

    @abstractmethod
    async def execute(self, name: str, msg: str) -> list[str]:
        """Do the bot's work and return its reply lines, possibly none."""


class AsyncChatRoom:
    """A room for async bots that keeps the same line order as ChatRoom."""

    def __init__(self) -> None:
        self.messages: list[str] = []
        self._bots: list[IAsyncBotService] = []
        self._lock = asyncio.Lock()

    def register_bot(self, bot: IAsyncBotService) -> None:
        """Add a bot. Bots run in registration order."""
        self._bots.append(bot)

    async def send_message(self, name: str, msg: str) -> list[str]:
        """Process one message and return the lines added to `messages`.

        Messages sent at the same time are handled one after another, so their
        lines never mix. Raises ValueError for an empty name.
        """
        if not name:
            raise ValueError("name must not be empty")
        async with self._lock:
            lines = [f"{name}: {msg}"]
            for bot in self._bots:
                # One bot at a time: a later bot may change what an earlier reads.
                if bot.should_activate(name, msg):
                    lines.extend(await bot.execute(name, msg))
            self.messages.extend(lines)
            return lines


# ---------------------------------------------------------------------------
# Live variant: several channels
# ---------------------------------------------------------------------------


class ChannelHub:
    """Several channels, each with its own room made by `room_factory`."""

    def __init__(self, room_factory: Callable[[], ChatRoom]) -> None:
        self._room_factory = room_factory
        self._rooms: dict[str, ChatRoom] = {}

    def send_message(self, channel: str, name: str, msg: str) -> list[str]:
        """Send to a channel, which is created on first use.

        Returns the new lines. Raises ValueError for an empty channel or name.
        """
        if not channel or not name:
            raise ValueError("channel and name must not be empty")
        if channel not in self._rooms:
            self._rooms[channel] = self._room_factory()
        return self._rooms[channel].send_message(name, msg)

    def messages(self, channel: str) -> list[str]:
        """Return a copy of the transcript, empty for an unknown channel."""
        room = self._rooms.get(channel)
        return list(room.messages) if room else []


# ---------------------------------------------------------------------------
# Management-track variant: a chatbot service with providers and tools
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class ToolCall:
    """A model's request to run one tool."""

    tool_name: str
    arguments: Mapping[str, Any]


@dataclass(frozen=True)
class ChatMessage:
    """One history entry. Roles: "user", "assistant" and "tool"."""

    role: str
    content: str
    tool_call: ToolCall | None = None


@dataclass(frozen=True)
class ChatSessionConfig:
    """The settings of one conversation."""

    provider: str
    system_prompt: str = ""
    parameters: Mapping[str, Any] = field(default_factory=dict)
    tools: tuple[str, ...] = ()


@dataclass(frozen=True)
class ModelRequest:
    """Everything that a provider may look at for one reply."""

    system_prompt: str
    messages: tuple[ChatMessage, ...]
    parameters: Mapping[str, Any]
    tool_schemas: Mapping[str, Mapping[str, type]]


@dataclass(frozen=True)
class ModelReply:
    """A reply or a piece of one. `tool_call` is set to ask for a tool.

    A reply asks for at most one tool, and the piece with the request is the last.
    """

    content: str = ""
    tool_call: ToolCall | None = None


class ModelProvider(ABC):
    """A source of replies: rules, an outside model or an in-house model."""

    @abstractmethod
    def generate(self, request: ModelRequest) -> ModelReply:
        """Return the whole reply."""

    def stream(self, request: ModelRequest) -> Iterator[ModelReply]:
        """Yield the reply in pieces. The default yields it as one piece."""
        yield self.generate(request)


class Tool(ABC):
    """Something that a model may ask the service to run."""

    @property
    @abstractmethod
    def name(self) -> str:
        """Return the unique tool name."""

    @abstractmethod
    def schema(self) -> Mapping[str, type]:
        """Return the required arguments and their Python types."""

    @abstractmethod
    def execute(self, arguments: Mapping[str, Any]) -> str:
        """Run the tool and return its result as text."""


@dataclass
class _Conversation:
    user_id: str
    config: ChatSessionConfig
    history: list[ChatMessage] = field(default_factory=list)


class ChatService:
    """Runs conversations over pluggable providers and tools.

    One user message may use at most `max_tool_calls` tool calls.
    """

    def __init__(
        self,
        providers: Mapping[str, ModelProvider],
        tools: Iterable[Tool] = (),
        max_tool_calls: int = 5,
    ) -> None:
        if max_tool_calls < 0:
            raise ValueError("max_tool_calls must not be negative")
        self._providers = dict(providers)
        self._tools = {tool.name: tool for tool in tools}
        self._max_tool_calls = max_tool_calls
        self._conversations: dict[int, _Conversation] = {}

    def create_conversation(self, user_id: str, config: ChatSessionConfig) -> int:
        """Return a new conversation id, counting up from 1.

        Raises ValueError for an unknown provider or tool.
        """
        if config.provider not in self._providers:
            raise ValueError(f"unknown provider: {config.provider}")
        for tool_name in config.tools:
            if tool_name not in self._tools:
                raise ValueError(f"unknown tool: {tool_name}")
        conversation_id = len(self._conversations) + 1
        self._conversations[conversation_id] = _Conversation(user_id, config)
        return conversation_id

    def list_conversations(self, user_id: str) -> list[int]:
        """Return the user's conversation ids, oldest first."""
        return [
            key for key, value in self._conversations.items() if value.user_id == user_id
        ]

    def history(self, conversation_id: int) -> list[ChatMessage]:
        """Return a copy of the history. Raises ValueError for an unknown id."""
        return list(self._get(conversation_id).history)

    def send_message(self, conversation_id: int, content: str) -> str:
        """Store the message, run any tools, and return the final reply text.

        Text that the model wrote next to a tool call is only in the history.
        Raises ValueError for an unknown id and RuntimeError when the model
        asks for more than `max_tool_calls` tool calls.
        """
        conversation = self._get(conversation_id)
        provider = self._providers[conversation.config.provider]
        # The whole reply is treated as a stream with a single piece.
        for _ in self._run(conversation, content, lambda req: iter((provider.generate(req),))):
            pass
        return conversation.history[-1].content  # the run ends with the final reply

    def stream_message(self, conversation_id: int, content: str) -> Iterator[str]:
        """Like send_message, but yield the text pieces as they arrive.

        This includes text that the model writes before it asks for a tool.
        The work happens while the caller iterates. An unknown id raises at
        the call itself.
        """
        conversation = self._get(conversation_id)
        provider = self._providers[conversation.config.provider]
        return self._run(conversation, content, provider.stream)

    def _get(self, conversation_id: int) -> _Conversation:
        if conversation_id not in self._conversations:
            raise ValueError(f"unknown conversation: {conversation_id}")
        return self._conversations[conversation_id]

    def _run(
        self,
        conversation: _Conversation,
        content: str,
        ask: Callable[[ModelRequest], Iterator[ModelReply]],
    ) -> Iterator[str]:
        history = conversation.history
        history.append(ChatMessage("user", content))
        calls_made = 0
        while True:
            pieces: list[str] = []
            tool_call: ToolCall | None = None
            for piece in ask(self._build_request(conversation)):
                if piece.content:
                    pieces.append(piece.content)
                    yield piece.content
                if piece.tool_call is not None:
                    tool_call = piece.tool_call
                    break
            if tool_call is None:
                history.append(ChatMessage("assistant", "".join(pieces)))
                return
            if calls_made == self._max_tool_calls:
                raise RuntimeError("too many tool calls for one message")
            calls_made += 1
            history.append(ChatMessage("assistant", "".join(pieces), tool_call))
            result = self._run_tool(conversation.config, tool_call)
            history.append(ChatMessage("tool", result, tool_call))

    def _build_request(self, conversation: _Conversation) -> ModelRequest:
        config = conversation.config
        return ModelRequest(
            config.system_prompt,
            tuple(conversation.history),
            config.parameters,
            {name: self._tools[name].schema() for name in config.tools},
        )

    def _run_tool(self, config: ChatSessionConfig, call: ToolCall) -> str:
        """Check the call at run time. A bad call becomes text for the model."""
        if call.tool_name not in config.tools:
            return f"Error: tool {call.tool_name} is not enabled"
        tool = self._tools[call.tool_name]
        schema = tool.schema()
        if set(call.arguments) != set(schema) or not all(
            isinstance(call.arguments[key], kind) for key, kind in schema.items()
        ):
            return f"Error: bad arguments for tool {call.tool_name}"
        try:
            return tool.execute(call.arguments)
        except Exception as error:  # the history must not keep a call without a result
            return f"Error: tool {call.tool_name} failed: {type(error).__name__}"
