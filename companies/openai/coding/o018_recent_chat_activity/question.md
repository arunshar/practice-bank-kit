# o018: Recent message counts and active chats from an event stream

**Kind:** coding | **Topic:** two pointers and sliding window | **Roles:** SWE | **Level:** untagged | **Round:** phone screen and tech screen, 60 minutes | **Difficulty:** medium | **Reported month:** Oct 2026 | **Mentions:** 5 linked discussions, with a count of 3 in the Aug to Oct 2026 trend report

**Source:** a reported OpenAI interview (Oct 2026). The listing marks it medium frequency.

**Detail level:** Parts 1 and 2 come with full rules and one worked example each. Part 3 is a single sentence in the source. The source says that a Part 4 exists and gives no details about it.

## Problem

A chat product writes one log entry for every message. An entry holds a user id, a chat id and a timestamp in whole minutes. Build a component that reads the entries as a stream and answers questions about recent activity. Memory is limited, so it must not grow with the length of the stream or with the number of chats that have ever existed.

The parts arrive one after another.

1. **Part 1, recent messages:** `process_event(user_id, chat_id, timestamp)` takes in one message. `get_count(user_id, chat_id)` returns how many recent messages that user has in that chat. A message is recent when it is at most 15 minutes older than the newest timestamp that the system has received from anyone. The clock on the wall does not matter. Entries arrive in time order.
2. **Part 2, active chats:** Every entry now also has an `event_type`, which is `"interact"` or `"end"`. `process_event(user_id, chat_id, timestamp, event_type)` takes in one event. `get_active_chat_cnt(user_id)` returns how many chats of that user are active. A chat is active when it has at least one recent `"interact"` and no `"end"`. An `"end"` event also moves the newest timestamp forward.
3. **Part 3, late events:** Entries no longer arrive in time order. Give the same two answers.

One report names the Part 1 methods `process` and `get_recent_message`. This bank uses the following interface:

```python
DEFAULT_WINDOW_MINUTES = 15
INTERACT = "interact"
END = "end"

RecentMessageCounter(window_minutes=15)      # Part 1: process_event, get_count
ActiveChatTracker(window_minutes=15, allow_reopen=True)
                                             # Part 2: process_event, get_active_chat_cnt
LateMessageCounter(window_minutes=15)        # Part 3 for the message count
LateActiveChatTracker(window_minutes=15)     # Part 3 for the active chats
PairAnchoredCounter(window_minutes=15)       # Variant 2: process_event, get_count

run_message_operations(text) -> list[int]    # Part 1 as a JSON document
run_chat_operations(text) -> list[int]       # Part 2 as a JSON document
```

A JSON document is an object with an `operations` array. Part 1 uses `["process", user_id, chat_id, timestamp]` and `["get_recent_message", user_id, chat_id]`. Part 2 uses `["process_event", user_id, chat_id, timestamp, event_type]` and `["get_active_chat_cnt", user_id]`. The result lists the answers of the queries in order.

## Examples

Examples 1 to 3 come from the source. Examples 4 and 5 are mine.

**Example 1, one log entry:** `{user_id: 123, chat_id: 235, timestamp: 12}`

**Example 2, Part 1:**

```text
Input:  {"operations":[["process",1,10,0],["process",1,10,15],["get_recent_message",1,10],["process",2,20,16],["get_recent_message",1,10]]}
Output: [2,1]
```

The message at minute 0 is exactly 15 minutes old at the first query, so it still counts. The message of user 2 moves the newest time to 16, and then the message at minute 0 is too old.

**Example 3, Part 2:**

```text
Input:  {"operations":[["process_event",1,10,0,"interact"],["process_event",1,11,1,"interact"],["get_active_chat_cnt",1],["process_event",1,10,2,"end"],["get_active_chat_cnt",1],["process_event",2,20,17,"interact"],["get_active_chat_cnt",1]]}
Output: [2,1,0]
```

**Example 4, Part 3 message count:** User 1 sends messages in chat 1 with timestamps 30, then 15, then 14. The count is 1, then 2, and it stays 2, because minute 14 is too old on arrival.

**Example 5, Part 3 active chats:** An `"interact"` at minute 10 arrives first, and an `"end"` at minute 8 for the same chat arrives second. The chat stays active, because it was used after it ended.

## Constraints

- One practice version allows at most 200000 operations in one document. The original report gave no limits.
- Ids are integers of at least 0.
- Timestamps are integers with 0 <= timestamp <= 10^9.
- Parts 1 and 2 receive timestamps that never decrease. Equal timestamps are allowed.
- Every entry counts. Two identical entries are two messages.
- The full history must not be kept. The interviewer called this constant space in the sense that old entries have to leave.

## Variants

1. **Other window lengths:** A few reports use 5 or 14 minutes, so the window is a constructor argument.
2. **Other anchor:** In one version the window ends at the newest message of the same user and chat, and other pairs have no effect. Write `PairAnchoredCounter`.
3. **Ended for good:** The report does not settle whether an ended chat can become active again. `ActiveChatTracker(allow_reopen=False)` covers the reading in which it cannot.

## Follow-ups

Follow-ups 1 to 6 come from the reports. Follow-ups 7 and 8 are mine.

1. Your first version stores the whole log and passes the tests. Why is this not good enough?
2. What does it cost to drop old entries with `list.pop(0)`?
3. What does it cost to check every user and chat for old entries each time an event arrives?
4. Does your memory grow with the number of chats?
5. Are the timestamps in order over the whole system, per user, or per chat? What changes in each case?
6. Can an ended chat become active again?
7. What would you do with a hard memory limit that does not depend on the traffic?
8. How would you run this on many threads or many machines?

## Assumptions

- **Window edge:** The window is the closed range [newest - window, newest]. A message exactly 15 minutes old counts, and a message 16 minutes old does not. One report leaves the edge open, and its reconstructed version uses this rule.
- **Window size:** Any integer of at least 0 is allowed. A window of 0 covers only the newest minute.
- **Equal timestamps:** The question page says that each entry is later than the one before, and a report allows ties. I allow ties, which covers both.
- **Unknown ids:** A query for an unknown user or chat returns 0, and so does a query before any event.
- **Queries and time:** A query does not move time forward. Only events do.
- **Reopening:** An `"interact"` after an `"end"` makes the chat active again by default. Events with equal timestamps take effect in arrival order.
- **Order errors:** In Parts 1 and 2, a timestamp below the newest one raises `ValueError`. In Variant 2 the order holds only within one user and chat.
- **Late events:** There is no limit on how late an event may be. The newest timestamp is the largest one received so far. An event that is already outside the window on arrival has no effect on any answer. In Part 3, events of one chat take effect by timestamp and not by arrival.
- **Same chat id, two users:** The pair of user and chat is the key, so an `"end"` from one user does not close the chat of another user.
- **Bad input:** A negative number, a boolean, a non-integer or an unknown event type raises `ValueError`, and the rejected call changes nothing. A malformed JSON document also raises `ValueError`.
- **Upper limit:** The code does not reject timestamps above 10^9.
- **Part 4:** The source gives no details, so this entry does not invent one.
