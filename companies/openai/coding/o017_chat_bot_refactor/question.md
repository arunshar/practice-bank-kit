# o017: Refactor a legacy chat service with slash-command bots

**Kind:** coding. **Topic:** arrays, hashing and prefix sums. **Roles:** SWE, EM. **Level:** untagged. **Round:** phone screen and onsite coding. **Reported:** Oct 2026. **Mentions:** 6 linked discussions, and 2 in the August to October 2026 trend count.

**Source:** a reported OpenAI interview (Oct 2026). The full question page was available. A management-track report (Aug 2026) adds details of the live version.

## Problem

You inherit a chat service that lives in one function. The function receives a sender name and a message, and it changes three global variables. `aways` maps a user to a status text, `tacos` maps a user to a count, and `messages` is the transcript. The code below follows the legacy rules exactly, but it is our own rewrite of them.

```python
aways, tacos, messages = {}, {}, []

def legacy_send(name, msg):
    messages.append(name + ": " + msg)
    for user, text in aways.items():                      # AwayBot replies
        if user in msg:
            messages.append("AwayBot: " + user + " is away: " + text)
    if msg[1:5] == "meet":                                # MeetBot
        messages.append("MeetBot: Google Meet with @" + name + ", and "
                        + msg[6:] + " starting at " + MEET_LINK)
        aways[name] = "@" + name + " may be in a meeting right now"
        aways[msg[7:]] = "@" + msg[7:] + " may be in a meeting right now"
    if msg[1:9] == "givetaco":                            # TacoBot
        count = len(msg.split(" ")[1])
        who = msg.split(" ")[2]
        tacos[who[1:]] = tacos.get(who[1:], 0) + count
        messages.append(f"TacoBot: @{name} gave @{who} {count} 🌮's. "
                        f"{who} now have {tacos[who[1:]]} 🌮s.")
    if msg[1:5] == "away":                                # /away
        aways[name] = msg[6:]
```

`MEET_LINK` stands for one fixed meeting address. The three commands are `/away <message>`, `/meet <username>` and `/givetaco <tacos> <@username>`.

**Part 1:** Refactor the function into classes, and keep the output the same.

- Define an interface `IBotService` with `should_activate(name, msg) -> bool` and `execute(name, msg) -> list[str]`. The second method returns the bot's reply lines.
- Write one class for each bot: `AwayBot`, `MeetBot` and `TacoBot`.
- Write a `ChatRoom` class with `register_bot(bot)` and `send_message(name, msg)`. It passes each message to every registered bot and keeps the transcript in `messages`.
- A new bot must not need a change to the room or to an unrelated bot.

Before you write code, name the problems that you see in the legacy function.

## Examples

The source gives this one example. The sender and the message appear in order.

| Sender | Message |
|---|---|
| Alice | `Hello` |
| Bob | `Hi` |
| Alice | `Nice job on your presentations` |
| Cindy | `/givetaco 🌮🌮 @justin` |
| Alice | `Bob let's meet` |
| Bob | `/meet Alice` |
| David | `/away out for lunch` |
| Emily | `Anyone around?` |
| Frank | `/meet David` |

The transcript must then be exactly this:

```text
Alice: Hello
Bob: Hi
Alice: Nice job on your presentations
Cindy: /givetaco 🌮🌮 @justin
TacoBot: @Cindy gave @@justin 2 🌮's. @justin now have 2 🌮s.
Alice: Bob let's meet
Bob: /meet Alice
MeetBot: Google Meet with @Bob, and Alice starting at MEET_LINK
David: /away out for lunch
Emily: Anyone around?
Frank: /meet David
AwayBot: David is away: out for lunch
MeetBot: Google Meet with @Frank, and David starting at MEET_LINK
```

The next two examples are ours, and both follow from the legacy code.

- David sends `/away lunch`, and then Bob sends `/away with David`. Bob's message gets the reply `AwayBot: David is away: lunch`.
- Two gifts to `@bob`, first 2 tacos and then 1, end with `@bob now have 3 🌮s.`

## Constraints

- The text and the order of the lines must match the legacy output exactly. The doubled `@` in the taco line is part of that text.
- The source gives no limits on the number of users, messages or bots.
- Two rooms must not share state.
- The reported live round used Python.

## Variants

1. **Part 2, events:** Passing one bot into another gets messy as bots are added. Bots now publish events to a central `EventBus` with `subscribe` and `publish`. Other bots subscribe, and no bot holds a reference to another bot. The source uses three event types:
   - `user_meeting_started` with `username`, published once per participant.
   - `user_away_status_changed` with `username` and `message`. Only `/away` publishes it. A meeting changes a status without this event.
   - `tacos_given` with `giver`, `recipient`, `count` and `total`.
2. **Onsite without tests:** You get no unit-test harness. You run the sample through the old and the new code and compare text and order. Some candidates found wrong expected values in the tests they were given, so check a failing assertion before you change the design.
3. **Several channels (live report, Aug 2026):** The candidate received a finished method and was asked to turn it into a design with many channels and many bots. The bots were the same three. The candidate was unsure whether an event bus was expected, and guessed that this point caused the rejection.
4. **Chatbot service (card on the same report):** This card is a different task from the live one. Design an extensible chatbot service with these features:
   - A user can own several conversations, and each one keeps its full history.
   - Reply sources plug in, for example a rule-based bot, an outside model and an in-house model.
   - A reply can arrive whole or as a stream.
   - Each conversation has its own system prompt, model parameters and optional tools.
   - Tool calls and tool results go into the history.
   - Moderation, rate limits, retries and storage can be added later.
   - You describe the objects, the interfaces and the path from message to reply. No real model or tool is needed.

## Follow-ups

1. Write unit tests for each bot and one integration test for the room.
2. Validate commands before they run. A malformed taco command returns `TacoBot: Invalid command. Usage: /givetaco <tacos> <@username>`.
3. Control the order of the bots with a `priority` property, where lower numbers run first.
4. Support slow database or API calls with async code.
5. Add middleware in front of the bots, for example logging and a rate limit that returns `Rate limit exceeded. Please wait.`
6. Compare an event bus with dependency injection, global state with classes, and sync with async code.
7. Say what should happen for `/meet` without a name, a user who mentions themselves while away, a message that mentions two away users, emoji or other Unicode in names, and `/MEET` in capitals.

## Assumptions

The source leaves these points open, and the tests follow the choices below.

1. **Exact output:** Part 1 and Part 2 match the legacy output for every message with a nonempty sender, including its odd cases. Behavior changes are opt-in.
2. **Guest name:** The legacy code prints `msg[6:]` but stores `msg[7:]`, so `/meet Alice` marks a user called `lice` as away. The default keeps this. `fix_guest_name=True` stores the full name, and then a `/meet` without a guest adds no line and no status.
3. **Command match:** By default a command is recognized as in the legacy code, by the characters right after the first one. `xmeet Bob` therefore counts as a command, and `/MEET Bob` does not.
4. **Missing taco arguments:** The legacy code raises `IndexError` after it has written the earlier lines. The refactored bot adds no line and raises nothing.
5. **Mentions:** A mention is a substring match. Replies follow the order in which users first became away, and a changed status keeps its place.
6. **Own command:** Replies use the statuses from before the message, so `/away` never triggers a reply to itself. A later self-mention does get a reply.
7. **Empty sender:** `send_message` raises `ValueError` for an empty name. An empty message is allowed.
8. **Return value:** `send_message` returns the lines that it added.
9. **Bot failure:** If a bot raises, the caller sees the error and no line of that message is recorded.
10. **Priority:** The default is 0, and equal values run in registration order. The room sorts its bots at each registration, so the priority of a registered bot must not change.
11. **Validated commands:** These bots ignore letter case in the command word. `/meet` and `/givetaco` need an exact argument count, and `/away` needs some text. A guest may have a leading `@`. The taco argument may hold only taco emojis, and the recipient must be `@` plus a name. An invalid command returns a usage line and changes no state. `/meeting` is not `/meet`. We wrote the `/away` and `/meet` usage lines to match the source's taco line.
12. **Rate limit:** The limit is per user. A message that is exactly one window old no longer counts, and a refused message never counts. The transcript records the notice in place of the refused message.
13. **Middleware order:** The first middleware in the list sees the message first.
14. **Async:** Handlers of one event run together. Bots inside a room run one at a time, and so do messages.
15. **Channels:** Every channel has its own transcript and its own bot state.
16. **Chatbot service:** A tool call that is disabled, has wrong arguments or raises an exception becomes an error text in the history, so the model can react. One reply asks for at most one tool. `send_message` returns only the final reply, while the stream also carries text that comes before a tool call. A request for more tool calls than the limit raises `RuntimeError`.
17. **Exact texts:** `LoggingMiddleware` sends `[LOG] name: msg` to its sink. The tool errors read `Error: tool <name> is not enabled`, `Error: bad arguments for tool <name>` and `Error: tool <name> failed: <exception class>`. The assistant entry that asks for a tool and the tool entry with the result both carry the `ToolCall`.
18. **Parsed command:** `Command.parse` needs `/` followed at once by a word. It returns the word in lower case, the argument words, and the rest of the text without spaces at its ends.
19. **Bus handlers:** A handler that subscribes to the `EventBus` while an event is being published first sees the next event. If one handler of the `AsyncEventBus` raises, the others still finish, and then `publish` raises the error.
20. **Bad arguments:** These cases raise `ValueError`: an empty channel name, a rate limit or window that is not positive, a negative count in `validate_format`, a negative `max_tool_calls`, an unknown provider or tool in `create_conversation`, and an unknown conversation id. `stream_message` raises it at the call itself.
