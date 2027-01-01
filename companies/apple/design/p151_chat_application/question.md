# p151: Chat application with direct and group messages, sign-up and offline delivery

**Kind:** system-design | **Topic:** ML system design | **Roles:** SWE | **Level:** not stated | **Round:** phone screen in the report, and the source also tags the question for the onsite system design round | **Difficulty:** untagged | **Frequency:** single report | **Reported month:** Feb 2026 (last asked 3 Feb 2026) | **Mentions:** 1

**Source:** a reported Apple interview (Feb 2026). Parts of the answer are reused from the Airbnb bank (h049). The sections on sign-up, regions and failover are new.

## Problem

Design a chat product. People create an account, and then they talk to one person or to a group.

The product needs four things:

1. **Accounts:** A new user can register and then sign in.
2. **Messages:** A user can write in a direct chat or in a group chat.
3. **Live delivery:** A connected recipient sees a new message in real time.
4. **Offline support:** The product still works for a person who is not connected.

**What the interviewer pressed on:** A security engineer ran the round. The report names four subjects that got the most attention.

- **Registration:** The service must never keep a password in its raw form.
- **Several regions:** The design must run in more than one region.
- **Failures:** The candidate had to talk through what happens when parts of the system break.
- **Growth:** The candidate had to show how the design scales.

## Examples

The report shows no example. These cases were written for this bank to fix the expected behavior.

| Case | Event | Expected result |
|---|---|---|
| Direct message | Ana sends "hi" to Ben, and both are connected. | Ben sees it in real time, and Ana's phone marks it as sent. |
| Recipient offline | Ben's phone is off for two days while 30 messages arrive. | The phone shows all 30, in order and without repeats, after it reconnects. |
| Sender offline | Ana writes two messages in a tunnel. | They wait on her phone and go out once when the network returns. |
| Lost reply | The server stores a message, but the reply is lost, so the phone sends it again. | The chat holds one copy. |
| Stolen database | An attacker copies the account table. | The table holds no password, and testing each guess is slow. |
| Region lost | The region that stores a chat goes down. | The chat becomes usable again from another region, and no one sees two different orders for it afterward. |

## Constraints

The report gives no numbers. Ask for the number of users, the message rate, the largest group, the retention period, the latency target and the number of regions, or propose your own.

## Variants

The report describes no variant. The source tags the question for both a phone screen and an onsite round, and it gives one prompt for both.

## Follow-ups

The report names subjects and gives no exact follow-up question. These practice questions were written for this bank, and the first five match the subjects above.

1. What exactly do you store when a user picks a password, and what does an attacker gain from a full copy of the database?
2. How do you stop a stranger from finding out who has an account, or from guessing passwords?
3. Two people on different continents register the same name at the same second. What happens?
4. A whole region disappears. Which writes can you lose, and how do you stop the old region from accepting writes when it returns?
5. What limits the design first as traffic grows 10 times?
6. A user reports a stolen phone. How fast does that phone stop receiving messages?
7. How do you keep messages in order when the participants connect to different regions?
8. How do you add end-to-end encryption, and what does the product lose?
9. The message server is healthy, but push notifications fail. What does the user see?
10. A user signs in on a new phone. How does the chat history get there?

## Assumptions

Each item settles a point that the report leaves open. All numbers are planning figures for this bank.

1. **Users:** 50 million people use the product each day, and each one sends 40 messages a day.
2. **Peak:** Peak traffic is 4 times the daily average. Sign-up and sign-in traffic can rise to 10 times its average.
3. **Connections:** 30 million sockets are open at the busiest time. A user has two devices on average.
4. **Traffic mix:** 80% of messages go to direct chats, and 20% go to groups. An average group has 10 members, and the largest allowed group has 250.
5. **Message size:** A stored message takes 500 bytes with its metadata. Photos and videos live in an object store.
6. **Latency:** A connected recipient sees a message within 1 second at p95, including chats that cross regions.
7. **Retention:** The service keeps history for 1 year, and a user can delete it sooner.
8. **Sign-up:** A person registers with an email address or a phone number, proves control of it with a code, and then picks a password or a passkey. 1 million accounts are created and 5 million password sign-ins happen on a busy day.
9. **Regions:** Three regions are active. The service must survive the loss of any one of them.
10. **Order:** Every member sees one order inside a chat. There is no order between chats.
11. **Delivery:** The user sees each message once, even when the network repeats it.
12. **Encryption:** The first version uses TLS and encryption at rest. End-to-end encryption is a follow-up.
13. **Out of scope:** Calls, payments, bots and public channels are left out.
14. **Round length:** The report gives no length, so the plan in the answer assumes 45 minutes.
