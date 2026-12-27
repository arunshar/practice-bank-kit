# t022: Multi-threaded chat system on one machine

**Kind:** coding | **Topic:** stacks, queues and monotonic structures | **Roles:** SWE | **Level:** untagged | **Round:** not shown | **Reported month:** not shown | **Mentions:** 1 (single report) | **Difficulty:** medium

**Source:** a reported Databricks interview (month not shown). Only a one-sentence summary was available, with the tags concurrency, threading and chat. The report asks for a thread-safe chat system on one machine in which several clients talk through channels. The interface, the rules and the examples below were added for practice.

## Problem

Build a chat system that runs inside one process. Many threads use it at the same time. Clients talk to each other through named channels.

Write two classes.

```python
class ChatServer:
    def __init__(self, inbox_capacity=None, when_full=DROP_OLDEST,
                 history_size=0, echo=True): ...
    def connect(self, name: str) -> ChatClient: ...
    def members(self, channel: str) -> list[str]: ...      # sorted names
    def close(self) -> None: ...

class ChatClient:
    name: str
    pending: int                                           # messages waiting
    dropped: int                                           # messages lost
    def join(self, channel: str) -> list[Message]: ...
    def leave(self, channel: str) -> bool: ...
    def send(self, channel: str, text: str) -> Message: ...
    def receive(self, timeout: float | None = None) -> Message | None: ...
    def disconnect(self) -> None: ...
```

A `Message` is an immutable record with the fields `channel`, `sender`, `seq` and `text`. The number `seq` counts 1, 2, 3 and so on inside one channel.

The system must keep these promises, whatever the timing of the threads:

1. A send reaches every client that is a member of the channel at that moment. It reaches no one else.
2. All members of a channel see its messages in the same order, which is the order of `seq`.
3. A client that joins gets every later message. A client gets nothing new from a channel after `leave` returns.
4. `send` never waits for another client to read its messages.
5. `receive` waits without using the processor while no message is available.
6. A disconnect wakes every thread that waits in `receive` for that client.
7. No sequence of calls can deadlock the system.

The base problem uses the default settings. The other settings belong to the variants.

## Examples

The report shows no examples. All four were made up for this bank.

**Example 1 (every member receives):**

```text
ana joins "general", bo joins "general", cy joins "random"
ana.send("general", "hello")   -> Message("general", "ana", 1, "hello")
ana.receive(timeout=0)         -> the same message
bo.receive(timeout=0)          -> the same message
cy.receive(timeout=0)          -> None
```

**Example 2 (join and leave):**

```text
ana joins "general" and sends "one"
bo joins "general"             -> []
ana sends "two"
bo.leave("general")            -> True
ana sends "three"
bo now holds only "two", with seq 2
bo.send("general", "four")     -> NotMemberError
```

**Example 3 (a full inbox, capacity 2, echo off):** Client ana sends "a", "b" and "c", and bo reads nothing until the end.

```text
when_full      bo then reads   bo.dropped   bo still a member?
DROP_OLDEST    b, c            1            yes
DROP_NEWEST    a, b            1            yes
DISCONNECT     a, b            1            no
```

**Example 4 (history_size 2):**

```text
ana joins "x" and sends "a", "b", "c"
bo.join("x")                   -> messages "b" and "c"
ana sends "d"
bo.receive(timeout=0)          -> "d", with seq 4
```

## Constraints

- Everything runs on one machine in one process, so no network protocol is needed.
- Any thread may call any method at any time. Several threads may share one client.
- Use only the standard threading tools of the language.
- The report gives no limits for clients, channels, message rate or message size. Ask about them.

## Variants

The report lists no variants. These three were added for practice, and each one is a server setting.

1. **Slow clients:** `inbox_capacity` limits how many messages may wait for one client. The setting `when_full` says what happens to the next message. The choices are to drop the oldest, to drop the new one, or to disconnect the slow client.
2. **History for late joiners:** `join` returns the last `history_size` messages that were sent before the join. No message may be missing or repeated between that list and the first live message.
3. **No echo:** With `echo=False` a sender does not receive its own messages.

## Follow-ups

The report lists no follow-ups. These are likely probes, added for practice.

1. Why not protect the whole system with one lock?
2. How do you argue that the design cannot deadlock?
3. What would go wrong if a send waited for a full inbox to get space?
4. What happens when a channel has 100,000 members?
5. How would you push messages to a callback, so that clients do not call `receive`?
6. How would you remove empty channels without losing messages?
7. How would you test code like this?
8. Does Python's global interpreter lock make the locks unnecessary?
9. What changes if messages must survive a crash, or if the system must span several machines?

## Assumptions

The report leaves these points open. The code uses the choices below.

- **Identity:** `connect` returns a session object. A name can belong to one connected client at a time, and a second use raises `DuplicateNameError`. The name is free again after a disconnect.
- **Channels:** The first join creates a channel. An empty channel stays, so its numbers and history continue.
- **Sending:** Only a member may send. Any other client gets `NotMemberError`.
- **Echo:** A sender receives its own message by default, so all members see the same list.
- **Meaning of a finished send:** The message is already in the inbox of each member when `send` returns, unless the full-inbox rule refused it.
- **Order:** Order is promised inside one channel only. Messages from different channels may mix in any order in an inbox.
- **Repeated calls:** Joining twice returns `[]` and does not deliver messages twice. Leaving a channel that the client is not in returns `False`. A second `disconnect` or `close` has no effect.
- **Leaving:** Messages that were delivered before the leave can still be received.
- **Timeouts:** `None` waits without a limit, and 0 only checks. Running out of time returns `None`. A negative, infinite or non-numeric timeout raises `ValueError`.
- **After a disconnect:** `receive` first returns the messages that are left and then raises `ClosedError`. The calls `join`, `leave` and `send` raise `ClosedError` at once.
- **Full inbox:** An inbox that holds exactly `inbox_capacity` messages is full but has lost nothing. The rule applies to the next message, and `dropped` counts each lost message. The message that triggers `DISCONNECT` counts as one lost message.
- **Sender that overflows:** With `DISCONNECT`, a sender can overflow its own inbox through echo. The send still succeeds, and the sender is then disconnected.
- **History:** The returned history does not enter the inbox, so it does not use capacity.
- **Bad input:** Names, channels and texts must be strings with at least one character that is not white space. Anything else raises `ValueError`. Capacity must be an integer of at least 1, or `None`. History size must be an integer of at least 0. The `echo` setting must be `True` or `False`.
- **Lifetime:** Messages live only in memory.
