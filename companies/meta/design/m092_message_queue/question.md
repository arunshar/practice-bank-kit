# m092: Distributed queue service like Kafka

**Kind:** system-design | **Topic:** ML system design | **Roles:** Software Engineer | **Level:** E5 | **Round:** system design in a virtual onsite | **Reported:** May 2026 | **Mentions:** 1

**Source:** a reported Meta interview (May 2026).

## Problem

Design a queue service in the style of Kafka. Many producer applications send messages to it, and many consumer applications read those messages later and at their own speed. The service runs on many machines and must keep working when some of them fail.

The reported prompt is only one line long, and it names Kafka as the example. The candidate has to ask for the requirements, pick a scope and defend it. The report does not state the length of the round, so plan for the usual 45 minutes.

The topic list for this question adds two hints about scope. It tags the question with message queues and with partitions, so expect to explain how data is split across machines.

## Examples

The report gives no examples. The small case below is my own, and it shows the behavior that the design should provide.

| Step | Action | Result |
|---|---|---|
| 1 | A producer sends A1, B1, A2 to topic `orders` with keys A, B, A | A1 and A2 go to partition 0 at offsets 0 and 1. B1 goes to partition 1 at offset 0. |
| 2 | Group `billing` reads partition 0 | It receives A1 and then A2. |
| 3 | Group `billing` commits position 1 on partition 0, processes A2, and crashes before the next commit | The replacement consumer starts at offset 1 and receives A2 a second time. |
| 4 | Group `analytics` starts from the earliest offset | It receives A1, A2 and B1, because the reads by `billing` removed nothing. |

A1 always comes before A2 for every reader. The order between A1 and B1 is not defined.

## Constraints

The report states no traffic, latency, retention or delivery numbers. Ask the interviewer for these values before you size anything:

- Message rate, average message size, and the ratio of peak to average traffic.
- Number of consumer groups that read each message.
- Retention time, and whether consumers must be able to replay old messages.
- Ordering scope, which can be global, per key, or none.
- Delivery guarantee, and whether an acknowledged message may ever be lost.
- Latency target from producer to consumer.
- Failure scope, which can be one machine, one zone or one region.

## Variants

The report shows no variants. These two are my own practice versions:

- **Task queue version:** Each message is one job. A worker acknowledges jobs one by one, and an unacknowledged job returns to the queue after a timeout.
- **Lowest-latency version:** The service carries small control messages, and the target is a few milliseconds from end to end with short retention.

## Follow-ups

The report shows no follow-ups. These are my own practice follow-ups for an E5 round:

1. One key receives a large share of the traffic. What happens, and what do you change?
2. A partition leader dies just after it acknowledges a write. Can the message be lost?
3. Can you offer exactly-once delivery? State where the guarantee ends.
4. A consumer group falls two days behind. How does it catch up without hurting other readers?
5. How do you add partitions to a live topic, and what happens to ordering?
6. How do you handle one message that crashes the consumer every time?
7. How would you serve consumers in a second region?
8. How would you support a message that must be delivered 30 minutes from now?

## Assumptions

Each item below is my choice for an open point, because the report leaves all of them open.

- **Product shape:** I choose a log with retention, where reading does not delete a message. The prompt names Kafka, and one reader of the report also took it as a message queue design, although nobody confirmed that.
- **Traffic:** I assume 1 million messages per second on average, a peak of 3 times that, and 1 KB per message as stored.
- **Fan-out:** I assume that 3 consumer groups read each message on average.
- **Retention:** I assume 7 days by default, set per topic.
- **Ordering:** I promise order inside one partition, and so per key while the partition count is fixed. I do not promise global order.
- **Delivery:** I choose at-least-once by default, with idempotent producers. Transactions inside the queue are an optional extension.
- **Durability:** An acknowledged message must survive the loss of any one broker or one zone. I assume three zones in one region.
- **Latency:** I target a p99 below 100 ms from producer to a consumer that is caught up.
- **Message size limit:** I set 1 MB. Larger payloads go to object storage, and the message holds a pointer.
- **Out of scope:** I leave out stream processing, a schema registry and active-active regions unless the interviewer asks.
- **Level and round:** The level, role and round come from one of the two sources. The other source is a trend table that gives only a title, keywords, a count of 1 and the month.
