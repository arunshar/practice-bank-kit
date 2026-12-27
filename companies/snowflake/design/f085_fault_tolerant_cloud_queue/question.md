# f085: Fault-tolerant cloud queue

**Kind:** system-design | **Topic:** ML system design | **Roles:** not stated | **Level:** not stated | **Round:** not stated (Snowflake design rounds usually last 60 minutes) | **Reported:** Aug 2026 | **Mentions:** 1

**Source:** a reported Snowflake interview (Aug 2026). The source gives only the title and two keywords, "queue" and "fault tolerance". The problem below is the standard form of this question, so confirm it with the interviewer.

## Problem

Design a message queue that runs as a shared service in the cloud. Producer applications send messages to a named queue. Consumer applications receive messages, do some work, and then acknowledge each message so that the queue can remove it.

The service runs on many machines, and any of them can fail at any time. The main requirement is fault tolerance:

- Once the service accepts a message, a machine failure must not lose it.
- When a consumer crashes before it acknowledges a message, another consumer must receive that message.
- Producers and consumers can keep working while the service recovers from a failure.

## Examples

The source gives no examples. The small case below is my own, and it shows the behavior that the design should provide. The lease is the time for which a received message stays hidden from other consumers. It is 30 seconds here.

| Time | Action | Result |
|---|---|---|
| 0 s | A producer sends M1 to the queue `thumbnails` | The service replies OK after the message is stored on more than one machine. |
| 1 s | Consumer A receives | A gets M1 with receipt 1. M1 is now hidden. |
| 2 s | Consumer B receives | B gets nothing. |
| 5 s | Consumer A crashes | Nothing changes yet, because the queue cannot see the crash. |
| 10 s | The machine that leads this part of the queue fails | Another machine takes over, and M1 is still there. |
| About 43 s | The lease ends, and consumer B receives again | B gets M1 with receipt 2. The lease would have ended at 31 s, but the new machine took over at about 12 s and restarted the 30 seconds. |
| 50 s | A restarts and acknowledges with receipt 1 | The service rejects the old receipt. |
| 55 s | B acknowledges with receipt 2 | M1 is removed. |

## Constraints

The source states no traffic, latency, retention, ordering or delivery numbers. Ask for these values before you size anything:

- Message rate, average and maximum message size, and the ratio of peak to average traffic.
- Number of queues, and the share of traffic that the largest queue takes.
- Delivery guarantee, and whether duplicates are acceptable.
- Ordering, which can be none, per key, or for the whole queue.
- Time that an unread message is kept.
- Failure scope, which can be one machine, one zone or one region.

## Variants

The source shows no variants. These three are my own practice versions:

- **Replayable log version:** Many independent groups read the same messages, and reading does not remove them. This is the Kafka style of queue.
- **Ordered version:** Messages that share a key must be processed one at a time, in the order in which they were sent.
- **Small version:** One team needs a queue for 500 messages per second and already runs a relational database.

## Follow-ups

The source shows no follow-ups. These are my own practice follow-ups. Reports about other Snowflake design rounds mention locks, backpressure and sharding, so I included those subjects.

1. The leader stores a message and dies before it replies. What does the producer do, and can the message appear twice?
2. A consumer pauses for a minute, and then finishes its work after its lease has ended. What goes wrong, and how do you protect the result?
3. Can you offer exactly-once processing?
4. Write pseudocode for taking a lease on a message and for releasing it. Where is the lock contention?
5. One message crashes every consumer that reads it. What do you do?
6. All consumers of a queue are down for an hour. What happens during the outage and after it?
7. A whole zone fails. What still works?
8. One queue suddenly takes a large share of the traffic. How do you protect the other queues?
9. How would you add strict order per key?
10. How would you deliver a message 30 minutes from now?
11. How would you survive the loss of a region?

## Assumptions

Each item below is my choice, because the source leaves every point open.

- **Product shape:** I choose a work queue where each message is acknowledged on its own and is then removed. The words "cloud queue" fit this shape better than a replayable log.
- **Traffic:** I assume 100,000 messages per second on average across all queues, with a peak of 3 times that.
- **Message size:** I assume 4 KB on average and a limit of 256 KB. A larger payload goes to object storage, and the message holds a pointer.
- **Tenants:** I assume 100,000 queues. Most of them are small, and a few are very large.
- **Delivery:** I choose at-least-once delivery, so consumers must tolerate a duplicate.
- **Ordering:** I promise no strict order by default. Order per key is an option.
- **Durability:** An accepted message must survive the loss of any one machine or one zone. I assume three zones in one region.
- **Retention:** I keep an unacknowledged message for 4 days by default.
- **Latency:** I target a p99 below 50 ms for a send, and below 100 ms from send to receive when a consumer is waiting.
- **Lease:** I use 30 seconds by default. A consumer can extend it.
- **Out of scope:** I leave out billing, stream processing and active-active regions unless the interviewer asks.
