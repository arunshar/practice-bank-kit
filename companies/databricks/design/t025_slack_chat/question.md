# t025: Slack-like chat system with message and conversation deletion

**Metadata:** kind system-design | topic ML system design | roles SWE, MLE | level untagged | round phone screen and onsite system design | round length not shown | reported month Oct 2026 | difficulty medium | mentions 7, up from 0 in the six months before | frequency medium

**Tags shown:** chat, messaging, system design

**Source:** a reported Databricks interview (Oct 2026).

## Problem

Design a workplace chat service in the style of Slack, and cover it from the API down to storage. People exchange messages in channels and in smaller conversations.

The usual chat features must work, but deletion is the main subject of the round. The design must meet these requirements:

1. **Chat:** A user can send and receive messages in a conversation or a channel.
2. **Delete a message:** A user can remove one chosen message.
3. **Delete a conversation:** A user can remove a whole conversation. It must then vanish for every participant.
4. **Online and offline users:** Both features must be correct for people who are connected now and for people who come back later.

Present the API, the data model and the main flows. Then go deep on how a delete reaches each kind of user, and on how a cache behaves around deletes.

## Examples

The source gives no examples. The cases below were made for this bank, and they fix the expected behavior.

| Case | Event | Expected result |
|---|---|---|
| Online delete | Ana deletes message 12 while Ben has the channel open. | Message 12 leaves Ben's screen within a few seconds, and he does not refresh. |
| Offline delete | Ben's phone has changes up to 40 and goes offline. Ana deletes message 12, which becomes change 41. | On reconnect the phone asks for changes after 40, receives the tombstone and removes its local copy. |
| Conversation delete | Ana deletes a group chat with Ben (online) and Chen (offline). | Ben's client drops it within seconds. Chen's client drops it at the next sync. Nobody can load its history. |
| Delete, then send | Ana's delete commits first, and Ben's send arrives next. | Ben's send fails with "conversation deleted", and his text stays on his device as a draft. |
| Send, then delete | Ben's send commits first, and Ana's delete commits next. | Ben's send succeeds, and then the whole conversation disappears, including his message. |
| Stale cache fill | A server reads a page, a delete commits, and the server then writes the old page to the cache. | No later reader sees the deleted message. |

## Constraints

- **Scale:** The source gives no numbers. The Assumptions section sets the ones that the answer uses.
- **Latency:** The source gives no target. Ask for it first, because the answer decides whether polling is enough.
- **Visibility of a conversation delete:** It applies to all participants. Hiding the conversation only for the person who deleted it is not enough.
- **Time:** The page shows no round length. The design questions in this bank that do show a length list 60 minutes.

## Variants

1. **Core flows only:** Some onsite interviewers want the API, the database design and the basic chat flows, and they spend little time on scaling. Ask what matters to the interviewer before you do capacity math.
2. **Messaging app (first technical screen):** The prompt lists three features. A user sends a new message to one or more recipients, reads the chat history and deletes a chat. The app must keep all messages in its own storage. MLE candidates get this same software design prompt. Deletion still counts, and the message schema and the history read path become part of the main discussion.

## Follow-ups

1. Ana deletes a conversation while Ben is sending a message to it. Which write wins, and what does each client show?
2. How does a client that was offline learn about deletions when it reconnects?
3. How does a delete reach a user who is online now?
4. Where does the cache sit, and how is it partitioned?
5. What happens on a cache miss?
6. When do you keep data in application memory, and when do you use a shared cache?

## Assumptions

The source leaves these points open. Each line states the choice that the answer makes.

1. **Who may delete a message:** The author or a workspace admin may delete it.
2. **Who may delete a conversation:** Any participant may delete a direct message (DM) or a group DM. Only an owner or an admin may delete a channel.
3. **Finality:** A delete is final for users. An admin can restore a conversation for 7 days, and then a job erases the content.
4. **What others see:** A deleted message disappears. If it has thread replies, a "message deleted" line stays in its place.
5. **Race rule:** The database gives one order to all changes in a conversation. A send that comes after the conversation delete is refused.
6. **Meaning of "gone":** One second after the delete is acknowledged, no server read returns the message content. A file link that was issued before the delete can work for up to 5 more minutes. An online client removes it within 5 seconds if the conversation is open. An offline client removes it at its next successful sync. A device that never reconnects cannot be cleaned from the server.
7. **Latency:** A few seconds are acceptable, so polling is enough at launch. The answer shows when to add a push channel.
8. **Scale:** There are 10 million daily users, and each sends 40 messages per day. Peak traffic is 5 times the average, and 3 million users are online at peak with 1.5 devices each.
9. **Membership:** A user belongs to 200 conversations on average, and the largest channel has 100,000 members.
10. **Deletes:** Users delete 1% of messages, and 100,000 conversations are deleted per day.
11. **Several recipients:** A message to several recipients goes to one group conversation with those members. It does not create separate private copies.
12. **Clarifying questions:** The source mentions five clarifying questions, but the panel that held them was closed. The answer uses its own list.
13. **Out of scope:** Calls, reactions and end-to-end encryption are out of scope. Search, files and phone alerts appear only where a delete must reach them.
