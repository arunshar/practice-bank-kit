"""Tests for o017. They import only from the module `solution`."""

import asyncio
import random
import unittest

from solution import (
    AWAY_USAGE,
    MEET_LINK,
    MEET_USAGE,
    RATE_LIMIT_NOTICE,
    TACO_USAGE,
    AsyncChatRoom,
    AsyncEventBus,
    AwayBot,
    ChannelHub,
    ChatMessage,
    ChatRoom,
    ChatService,
    ChatSessionConfig,
    Command,
    Event,
    EventAwayBot,
    EventBus,
    EventMeetBot,
    EventTacoBot,
    IAsyncBotService,
    IBotService,
    LoggingMiddleware,
    MeetBot,
    Middleware,
    ModelProvider,
    ModelReply,
    RateLimitMiddleware,
    TacoBot,
    Tool,
    ToolCall,
    build_direct_room,
    build_event_room,
    build_validated_room,
)

T = "\N{TACO}"

SAMPLE_INPUT = [
    ("Alice", "Hello"),
    ("Bob", "Hi"),
    ("Alice", "Nice job on your presentations"),
    ("Cindy", f"/givetaco {T}{T} @justin"),
    ("Alice", "Bob let's meet"),
    ("Bob", "/meet Alice"),
    ("David", "/away out for lunch"),
    ("Emily", "Anyone around?"),
    ("Frank", "/meet David"),
]
SAMPLE_OUTPUT = [
    "Alice: Hello",
    "Bob: Hi",
    "Alice: Nice job on your presentations",
    f"Cindy: /givetaco {T}{T} @justin",
    f"TacoBot: @Cindy gave @@justin 2 {T}'s. @justin now have 2 {T}s.",
    "Alice: Bob let's meet",
    "Bob: /meet Alice",
    f"MeetBot: Google Meet with @Bob, and Alice starting at {MEET_LINK}",
    "David: /away out for lunch",
    "Emily: Anyone around?",
    "Frank: /meet David",
    "AwayBot: David is away: out for lunch",
    f"MeetBot: Google Meet with @Frank, and David starting at {MEET_LINK}",
]


class LegacyOracle:
    """The legacy rules in one block, used as the reference."""

    def __init__(self):
        self.aways, self.tacos, self.messages = {}, {}, []

    def send(self, name, msg):
        out = self.messages
        out.append(name + ": " + msg)
        for user, text in self.aways.items():
            if user in msg:
                out.append("AwayBot: " + user + " is away: " + text)
        if msg[1:5] == "meet":
            out.append(
                "MeetBot: Google Meet with @" + name + ", and " + msg[6:]
                + " starting at " + MEET_LINK
            )
            for user in (name, msg[7:]):
                self.aways[user] = "@" + user + " may be in a meeting right now"
        if msg[1:9] == "givetaco":
            words = msg.split(" ")
            count, who = len(words[1]), words[2]
            self.tacos[who[1:]] = self.tacos.get(who[1:], 0) + count
            out.append(
                f"TacoBot: @{name} gave @{who} {count} {T}'s. "
                f"{who} now have {self.tacos[who[1:]]} {T}s."
            )
        if msg[1:5] == "away":
            self.aways[name] = msg[6:]


def play(room, script):
    for name, msg in script:
        room.send_message(name, msg)
    return room.messages


def both_rooms(**kwargs):
    return [build_direct_room(**kwargs), build_event_room(EventBus(), **kwargs)]


class TestLegacyOutput(unittest.TestCase):
    def test_sample(self):
        oracle = LegacyOracle()
        for name, msg in SAMPLE_INPUT:
            oracle.send(name, msg)
        self.assertEqual(oracle.messages, SAMPLE_OUTPUT)
        for fixed in (False, True):
            for room in both_rooms(fix_guest_name=fixed):
                self.assertEqual(play(room, SAMPLE_INPUT), SAMPLE_OUTPUT)

    def test_returns_only_the_new_lines(self):
        for room in both_rooms():
            self.assertEqual(room.send_message("A1", "x"), ["A1: x"])
            self.assertEqual(room.send_message("B1", "y"), ["B1: y"])

    def test_empty_name(self):
        for room in both_rooms():
            with self.assertRaises(ValueError):
                room.send_message("", "hello")
            self.assertEqual(room.messages, [])

    def test_empty_message(self):
        for room in both_rooms():
            self.assertEqual(room.send_message("Ann", ""), ["Ann: "])

    def test_guest_name_quirk_and_fix(self):
        script = [("Bob", "/meet Alice"), ("Eve", "Alice?")]
        for room in both_rooms():
            self.assertEqual(
                play(room, script)[-1],
                "AwayBot: lice is away: @lice may be in a meeting right now",
            )
        for room in both_rooms(fix_guest_name=True):
            self.assertEqual(
                play(room, script)[-1],
                "AwayBot: Alice is away: @Alice may be in a meeting right now",
            )

    def test_meet_without_guest(self):
        for room in both_rooms():
            play(room, [("Bob", "/meet")])
            self.assertEqual(
                room.messages[-1],
                f"MeetBot: Google Meet with @Bob, and  starting at {MEET_LINK}",
            )
            # The empty stored name is part of every later message.
            self.assertEqual(
                room.send_message("Eve", "hi"),
                ["Eve: hi", "AwayBot:  is away: @ may be in a meeting right now"],
            )
        for room in both_rooms(fix_guest_name=True):
            play(room, [("Bob", "/meet"), ("Bob", "/meet "), ("Eve", "Bob")])
            self.assertEqual(room.messages, ["Bob: /meet", "Bob: /meet ", "Eve: Bob"])

    def test_away_command_still_reports_mentions(self):
        for room in both_rooms():
            room.send_message("Dan", "/away lunch")
            self.assertEqual(
                room.send_message("Bob", "/away with Dan"),
                ["Bob: /away with Dan", "AwayBot: Dan is away: lunch"],
            )

    def test_own_command_does_not_answer_itself(self):
        for room in both_rooms():
            self.assertEqual(
                room.send_message("Dan", "/away Dan sleeps"), ["Dan: /away Dan sleeps"]
            )
            # A self-mention afterwards does get the reply.
            self.assertEqual(
                room.send_message("Dan", "Dan here"),
                ["Dan: Dan here", "AwayBot: Dan is away: Dan sleeps"],
            )

    def test_two_away_users_keep_first_away_order(self):
        for room in both_rooms():
            play(room, [("Zed", "/away z"), ("Amy", "/away a"), ("Zed", "/away z2")])
            self.assertEqual(
                room.send_message("Bob", "Amy and Zed?")[1:],
                ["AwayBot: Zed is away: z2", "AwayBot: Amy is away: a"],
            )

    def test_missing_taco_argument_adds_no_line(self):
        for room in both_rooms():
            for msg in ("/givetaco", f"/givetaco {T}"):
                self.assertEqual(room.send_message("Bob", msg), [f"Bob: {msg}"])

    def test_only_one_character_is_cut_from_the_recipient(self):
        for room in both_rooms():
            play(room, [("Al", f"/givetaco {T} @@bob"), ("Al", f"/givetaco {T} @bob")])
            self.assertIn("@@bob now have 1 ", room.messages[1])
            self.assertIn("@bob now have 1 ", room.messages[3])

    def test_double_space_gives_zero_tacos(self):
        # Splitting on one space makes an empty second word, as in the legacy code.
        for room in both_rooms():
            self.assertEqual(
                room.send_message("Al", f"/givetaco  {T} @bob")[1],
                f"TacoBot: @Al gave @{T} 0 {T}'s. {T} now have 0 {T}s.",
            )

    def test_upper_case_is_not_a_command(self):
        for room in both_rooms():
            self.assertEqual(room.send_message("Bob", "/MEET Al"), ["Bob: /MEET Al"])

    def test_rooms_share_no_state(self):
        for make in (build_direct_room, lambda: build_event_room(EventBus())):
            first, second = make(), make()
            play(first, [("Dan", "/away x"), ("Bob", f"/givetaco {T} @amy")])
            self.assertEqual(second.send_message("Eve", "Dan?"), ["Eve: Dan?"])
            self.assertIn("now have 1 ", second.send_message("Eve", f"/givetaco {T} @amy")[1])

    def test_random_against_legacy(self):
        rng = random.Random(17)
        names = ["A", "Al", "Alice", "lice", "Bob", "Zo\u00eb", T, "\u674e"]
        prefixes = ["/meet", "/away", "/givetaco", "xmeet", " away", "/meeting", "/MEET", "meet", ""]
        words = names + ["@" + n for n in names] + ["", "hi", T, T * 3, "/", "@"]
        for _ in range(1500):
            oracle, rooms = LegacyOracle(), both_rooms()
            for _ in range(rng.randint(1, 12)):
                name = rng.choice(names)
                parts = [rng.choice(prefixes)]
                parts += [rng.choice(words) for _ in range(rng.randint(0, 3))]
                msg = " ".join(parts)
                try:
                    oracle.send(name, msg)
                except IndexError:
                    pass  # legacy crash: the lines before it were already written
                for room in rooms:
                    room.send_message(name, msg)
            for room in rooms:
                self.assertEqual(room.messages, oracle.messages)


class TestSingleBots(unittest.TestCase):
    def test_taco_bot(self):
        for bot in (TacoBot(), EventTacoBot(EventBus())):
            self.assertTrue(bot.should_activate("Al", f"/givetaco {T} @bob"))
            self.assertFalse(bot.should_activate("Al", "Hello"))
            bot.execute("Al", f"/givetaco {T}{T} @bob")
            self.assertEqual(
                bot.execute("Cy", f"/givetaco {T} @bob"),
                [f"TacoBot: @Cy gave @@bob 1 {T}'s. @bob now have 3 {T}s."],
            )
            self.assertEqual(
                bot.execute("Cy", f"/givetaco {T} @Al"),
                [f"TacoBot: @Cy gave @@Al 1 {T}'s. @Al now have 1 {T}s."],
            )

    def test_away_bot(self):
        bot = AwayBot()
        self.assertFalse(bot.should_activate("Al", "Dan?"))
        self.assertTrue(bot.should_activate("Dan", "/away lunch"))
        self.assertEqual(bot.execute("Dan", "/away lunch"), [])
        self.assertTrue(bot.should_activate("Al", "Dan?"))
        self.assertEqual(bot.execute("Al", "Dan?"), ["AwayBot: Dan is away: lunch"])

    def test_meet_bot_marks_both(self):
        away = AwayBot()
        MeetBot(away, fix_guest_name=True).execute("Al", "/meet Bob")
        self.assertEqual(
            away.execute("Cy", "Al and Bob?"),
            [
                "AwayBot: Al is away: @Al may be in a meeting right now",
                "AwayBot: Bob is away: @Bob may be in a meeting right now",
            ],
        )

    def test_priority_changes_the_order(self):
        def room_with(meet_priority):
            class RankedMeetBot(MeetBot):
                @property
                def priority(self):
                    return meet_priority

            room, away = ChatRoom(), AwayBot()
            room.register_bot(away)
            room.register_bot(RankedMeetBot(away, fix_guest_name=True))
            return room

        same = room_with(0).send_message("Al", "/meet Bob")
        self.assertEqual(len(same), 2)
        first = room_with(-1).send_message("Al", "/meet Bob")
        self.assertTrue(first[1].startswith("MeetBot"))
        self.assertEqual(
            first[2:], ["AwayBot: Bob is away: @Bob may be in a meeting right now"]
        )

    def test_equal_priorities_keep_registration_order(self):
        class Echo(IBotService):
            def __init__(self, tag, rank):
                self.tag, self.rank = tag, rank

            @property
            def priority(self):
                return self.rank

            def should_activate(self, name, msg):
                return True

            def execute(self, name, msg):
                return [self.tag]

        room = ChatRoom()
        for tag, rank in [("c", 2), ("a", 1), ("d", 2), ("b", 1)]:
            room.register_bot(Echo(tag, rank))
        self.assertEqual(room.send_message("Al", "x"), ["Al: x", "a", "b", "c", "d"])

    def test_failing_bot_records_nothing(self):
        class Broken(IBotService):
            def should_activate(self, name, msg):
                return True

            def execute(self, name, msg):
                raise KeyError("boom")

        room = ChatRoom()
        room.register_bot(Broken())
        with self.assertRaises(KeyError):
            room.send_message("Al", "x")
        self.assertEqual(room.messages, [])


class TestEvents(unittest.TestCase):
    def record(self, bus, event_type):
        seen = []
        bus.subscribe(event_type, seen.append)
        return seen

    def test_meeting_events(self):
        for fixed, guest in ((True, "Bob"), (False, "ob")):
            bus = EventBus()
            seen = self.record(bus, "user_meeting_started")
            EventMeetBot(bus, fix_guest_name=fixed).execute("Alice", "/meet Bob")
            self.assertEqual([e.data["username"] for e in seen], ["Alice", guest])

    def test_away_bot_hears_meeting(self):
        bus = EventBus()
        bot = EventAwayBot(bus)
        bus.publish(Event("user_meeting_started", {"username": "Alice"}))
        self.assertEqual(
            bot.execute("Cy", "Alice?"),
            ["AwayBot: Alice is away: @Alice may be in a meeting right now"],
        )

    def test_away_and_taco_events(self):
        bus = EventBus()
        away = self.record(bus, "user_away_status_changed")
        tacos = self.record(bus, "tacos_given")
        room = build_event_room(bus)
        play(room, [("Dan", "/away lunch"), ("Al", f"/givetaco {T}{T} @bob"), ("Al", "/meet Bo")])
        self.assertEqual(away, [Event("user_away_status_changed", {"username": "Dan", "message": "lunch"})])
        self.assertEqual(
            tacos,
            [Event("tacos_given", {"giver": "Al", "recipient": "bob", "count": 2, "total": 2})],
        )

    def test_bus_order_and_late_subscriber(self):
        bus, seen = EventBus(), []

        def first(event):
            seen.append("first")
            bus.subscribe("x", lambda e: seen.append("late"))

        bus.subscribe("x", first)
        bus.subscribe("x", lambda e: seen.append("second"))
        bus.publish(Event("nobody listens", {}))
        bus.publish(Event("x", {}))
        self.assertEqual(seen, ["first", "second"])
        bus.publish(Event("x", {}))
        self.assertEqual(seen, ["first", "second", "first", "second", "late"])


class TestValidation(unittest.TestCase):
    def test_parse(self):
        self.assertEqual(Command.parse("/MEET  @Bo "), Command("meet", ("@Bo",), "@Bo"))
        self.assertEqual(Command.parse("/away"), Command("away", (), ""))
        for msg in ("", "/", "/ meet x", "meet x", " /meet x"):
            self.assertIsNone(Command.parse(msg))

    def test_validate_format(self):
        command = Command.parse("/x a b")
        self.assertEqual([command.validate_format(n) for n in (1, 2, 3)], [False, True, False])
        with self.assertRaises(ValueError):
            command.validate_format(-1)

    def test_sample_is_unchanged(self):
        self.assertEqual(play(build_validated_room(), SAMPLE_INPUT), SAMPLE_OUTPUT)

    def test_usage_lines_change_no_state(self):
        cases = [
            ("/meet", MEET_USAGE),
            ("/meet @", MEET_USAGE),
            ("/meet Bob Cy", MEET_USAGE),
            ("/away", AWAY_USAGE),
            ("/away   ", AWAY_USAGE),
            ("/givetaco", TACO_USAGE),
            (f"/givetaco {T}", TACO_USAGE),
            (f"/givetaco {T} bob", TACO_USAGE),
            (f"/givetaco {T} @", TACO_USAGE),
            ("/givetaco 5 @bob", TACO_USAGE),
            (f"/givetaco {T}x @bob", TACO_USAGE),
            (f"/givetaco {T} @bob now", TACO_USAGE),
        ]
        room = build_validated_room()
        for msg, usage in cases:
            self.assertEqual(room.send_message("Al", msg), [f"Al: {msg}", usage])
        self.assertEqual(room.send_message("Cy", "Al bob Bob"), ["Cy: Al bob Bob"])
        self.assertIn("now have 1 ", room.send_message("Al", f"/givetaco {T} @bob")[1])

    def test_at_sign_and_similar_words(self):
        room = build_validated_room()
        self.assertEqual(
            room.send_message("Al", "/Meet @Bob")[1],
            f"MeetBot: Google Meet with @Al, and Bob starting at {MEET_LINK}",
        )
        self.assertEqual(
            room.send_message("Cy", "Bob?")[1],
            "AwayBot: Bob is away: @Bob may be in a meeting right now",
        )
        for msg in ("/meeting now", "xmeet now", "/awaycheck"):
            self.assertEqual(room.send_message("Cy", msg), [f"Cy: {msg}"])


class TestMiddleware(unittest.TestCase):
    def test_rate_limit_window(self):
        now = [0.0]
        room = ChatRoom([RateLimitMiddleware(2, 10, clock=lambda: now[0])])
        self.assertEqual(room.send_message("Al", "1"), ["Al: 1"])
        now[0] = 4.0
        self.assertEqual(room.send_message("Al", "2"), ["Al: 2"])
        self.assertEqual(room.send_message("Al", "3"), [RATE_LIMIT_NOTICE])
        self.assertEqual(room.send_message("Bo", "1"), ["Bo: 1"])
        now[0] = 9.99
        self.assertEqual(room.send_message("Al", "4"), [RATE_LIMIT_NOTICE])
        now[0] = 10.0
        self.assertEqual(room.send_message("Al", "5"), ["Al: 5"])
        self.assertEqual(room.send_message("Al", "6"), [RATE_LIMIT_NOTICE])
        self.assertEqual(room.messages.count(RATE_LIMIT_NOTICE), 3)
        self.assertNotIn("Al: 3", room.messages)

    def test_refused_command_has_no_effect(self):
        room = build_validated_room([RateLimitMiddleware(1, 10, clock=lambda: 0.0)])
        play(room, [("Al", "hi"), ("Al", "/away x"), ("Bo", "Al?")])
        self.assertEqual(room.messages, ["Al: hi", RATE_LIMIT_NOTICE, "Bo: Al?"])

    def test_bad_limits(self):
        for limit, window in ((0, 1), (-1, 1), (1, 0), (1, -5)):
            with self.assertRaises(ValueError):
                RateLimitMiddleware(limit, window)

    def test_first_middleware_is_outermost(self):
        class Tag(Middleware):
            def __init__(self, tag):
                self.tag = tag

            def process_message(self, name, msg, next_handler):
                return next_handler(name, msg + self.tag)

        log = []
        room = ChatRoom([Tag("1"), LoggingMiddleware(log.append), Tag("2")])
        self.assertEqual(room.send_message("Al", "x"), ["Al: x12"])
        self.assertEqual(log, ["[LOG] Al: x1"])


class TestAsync(unittest.TestCase):
    def test_bus_runs_handlers_together(self):
        async def scenario():
            bus, gate, seen = AsyncEventBus(), asyncio.Event(), []

            async def waits(event):
                await gate.wait()
                seen.append("waits")

            async def opens(event):
                gate.set()
                seen.append("opens")

            bus.subscribe("x", waits)
            bus.subscribe("x", opens)
            await asyncio.wait_for(bus.publish(Event("x", {})), 2)
            await bus.publish(Event("nobody", {}))
            return seen

        self.assertEqual(asyncio.run(scenario()), ["opens", "waits"])

    def test_bus_failure_waits_for_the_rest(self):
        async def scenario():
            bus, seen = AsyncEventBus(), []

            async def fails(event):
                raise KeyError("boom")

            async def slow(event):
                await asyncio.sleep(0.01)
                seen.append("done")

            bus.subscribe("x", fails)
            bus.subscribe("x", slow)
            with self.assertRaises(KeyError):
                await bus.publish(Event("x", {}))
            return seen

        self.assertEqual(asyncio.run(scenario()), ["done"])

    def test_room_keeps_order(self):
        class SlowEcho(IAsyncBotService):
            def __init__(self, tag, delay):
                self.tag, self.delay = tag, delay

            def should_activate(self, name, msg):
                return msg != "quiet"

            async def execute(self, name, msg):
                await asyncio.sleep(self.delay if msg == "one" else 0)
                return [self.tag + msg]

        async def scenario():
            room = AsyncChatRoom()
            room.register_bot(SlowEcho("a-", 0.02))
            room.register_bot(SlowEcho("b-", 0))
            await asyncio.gather(
                room.send_message("Al", "one"),
                room.send_message("Bo", "two"),
                room.send_message("Cy", "quiet"),
            )
            with self.assertRaises(ValueError):
                await room.send_message("", "x")
            return room.messages

        self.assertEqual(
            asyncio.run(scenario()),
            ["Al: one", "a-one", "b-one", "Bo: two", "a-two", "b-two", "Cy: quiet"],
        )


class TestChannels(unittest.TestCase):
    def test_channels_are_separate(self):
        hub = ChannelHub(build_direct_room)
        hub.send_message("dev", "Dan", "/away lunch")
        self.assertEqual(hub.send_message("ops", "Al", "Dan?"), ["Al: Dan?"])
        self.assertEqual(
            hub.send_message("dev", "Al", "Dan?"),
            ["Al: Dan?", "AwayBot: Dan is away: lunch"],
        )
        self.assertEqual(hub.messages("ops"), ["Al: Dan?"])
        self.assertEqual(hub.messages("none"), [])
        hub.messages("ops").append("x")
        self.assertEqual(hub.messages("ops"), ["Al: Dan?"])
        for channel, name in (("", "Al"), ("dev", "")):
            with self.assertRaises(ValueError):
                hub.send_message(channel, name, "x")


class TestChatService(unittest.TestCase):
    def setUp(self):
        class Weather(Tool):
            @property
            def name(self):
                return "weather"

            def schema(self):
                return {"city": str}

            def execute(self, arguments):
                return "sunny in " + arguments["city"]

        class Scripted(ModelProvider):
            """Replays fixed replies and remembers the requests."""

            def __init__(self):
                self.replies, self.requests = [], []

            def generate(self, request):
                self.requests.append(request)
                return self.replies.pop(0)

        class Pieces(ModelProvider):
            def generate(self, request):
                return ModelReply("abc")

            def stream(self, request):
                for letter in "abc":
                    yield ModelReply(letter)

        self.scripted = Scripted()
        self.service = ChatService(
            {"scripted": self.scripted, "pieces": Pieces()}, [Weather()], max_tool_calls=2
        )

    def test_plain_and_streamed_reply(self):
        chat = self.service.create_conversation("u1", ChatSessionConfig("pieces"))
        self.assertEqual(self.service.send_message(chat, "hi"), "abc")
        self.assertEqual(list(self.service.stream_message(chat, "yo")), ["a", "b", "c"])
        self.assertEqual(
            self.service.history(chat),
            [
                ChatMessage("user", "hi"),
                ChatMessage("assistant", "abc"),
                ChatMessage("user", "yo"),
                ChatMessage("assistant", "abc"),
            ],
        )

    def test_tool_round(self):
        config = ChatSessionConfig("scripted", "Be brief.", {"temperature": 0}, ("weather",))
        for send in (
            self.service.send_message,
            lambda chat, text: "".join(self.service.stream_message(chat, text)),
        ):
            chat = self.service.create_conversation("u1", config)
            call = ToolCall("weather", {"city": "Oslo"})
            self.scripted.replies = [ModelReply(tool_call=call), ModelReply("It is sunny.")]
            self.assertEqual(send(chat, "Weather?"), "It is sunny.")
            history = self.service.history(chat)
            self.assertEqual(
                history,
                [
                    ChatMessage("user", "Weather?"),
                    ChatMessage("assistant", "", call),
                    ChatMessage("tool", "sunny in Oslo", call),
                    ChatMessage("assistant", "It is sunny."),
                ],
            )
            request = self.scripted.requests[-1]
            self.assertEqual(request.system_prompt, "Be brief.")
            self.assertEqual(request.parameters, {"temperature": 0})
            self.assertEqual(request.tool_schemas, {"weather": {"city": str}})
            self.assertEqual(list(request.messages), history[:3])

    def test_bad_tool_calls_become_results(self):
        cases = [
            ((), {"city": "Oslo"}, "Error: tool weather is not enabled"),
            (("weather",), {}, "Error: bad arguments for tool weather"),
            (("weather",), {"city": 3}, "Error: bad arguments for tool weather"),
            (("weather",), {"city": "x", "y": 1}, "Error: bad arguments for tool weather"),
        ]
        for tools, arguments, expected in cases:
            chat = self.service.create_conversation(
                "u1", ChatSessionConfig("scripted", tools=tools)
            )
            self.scripted.replies = [
                ModelReply(tool_call=ToolCall("weather", arguments)),
                ModelReply("sorry"),
            ]
            self.assertEqual(self.service.send_message(chat, "?"), "sorry")
            self.assertEqual(self.service.history(chat)[2].content, expected)

    def test_text_before_a_tool_call(self):
        config = ChatSessionConfig("scripted", tools=("weather",))
        call = ToolCall("weather", {"city": "Oslo"})
        replies = [ModelReply("Let me look. ", call), ModelReply("Sunny.")]
        chat = self.service.create_conversation("u1", config)
        self.scripted.replies = list(replies)
        self.assertEqual(self.service.send_message(chat, "?"), "Sunny.")
        self.assertEqual(self.service.history(chat)[1], ChatMessage("assistant", "Let me look. ", call))
        self.scripted.replies = list(replies)
        self.assertEqual(
            list(self.service.stream_message(chat, "?")), ["Let me look. ", "Sunny."]
        )

    def test_failing_tool_leaves_a_result(self):
        class Broken(Tool):
            name = "broken"

            def schema(self):
                return {}

            def execute(self, arguments):
                raise KeyError("boom")

        service = ChatService({"scripted": self.scripted}, [Broken()])
        chat = service.create_conversation("u1", ChatSessionConfig("scripted", tools=("broken",)))
        self.scripted.replies = [ModelReply(tool_call=ToolCall("broken", {})), ModelReply("sorry")]
        self.assertEqual(service.send_message(chat, "?"), "sorry")
        self.assertEqual(service.history(chat)[2].content, "Error: tool broken failed: KeyError")

    def test_tool_limit(self):
        config = ChatSessionConfig("scripted", tools=("weather",))
        ask = ModelReply(tool_call=ToolCall("weather", {"city": "Oslo"}))
        chat = self.service.create_conversation("u1", config)
        self.scripted.replies = [ask, ask, ModelReply("ok")]
        self.assertEqual(self.service.send_message(chat, "?"), "ok")
        self.scripted.replies = [ask, ask, ask, ModelReply("ok")]
        with self.assertRaises(RuntimeError):
            self.service.send_message(chat, "?")

    def test_conversations_and_errors(self):
        config = ChatSessionConfig("pieces")
        ids = [self.service.create_conversation(user, config) for user in ("a", "b", "a")]
        self.assertEqual(ids, [1, 2, 3])
        self.assertEqual(self.service.list_conversations("a"), [1, 3])
        self.assertEqual(self.service.list_conversations("z"), [])
        self.service.send_message(1, "hi")
        self.assertEqual(self.service.history(3), [])
        for bad in (ChatSessionConfig("nope"), ChatSessionConfig("pieces", tools=("nope",))):
            with self.assertRaises(ValueError):
                self.service.create_conversation("a", bad)
        for bad_id in (0, -1, 4):
            with self.assertRaises(ValueError):
                self.service.send_message(bad_id, "x")
            with self.assertRaises(ValueError):
                self.service.stream_message(bad_id, "x")
            with self.assertRaises(ValueError):
                self.service.history(bad_id)
        with self.assertRaises(ValueError):
            ChatService({}, max_tool_calls=-1)


if __name__ == "__main__":
    unittest.main()
