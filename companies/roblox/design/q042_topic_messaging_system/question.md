# q042: Topic messaging system in the style of ROS

**Kind:** system-design | **Topic:** ML system design | **Roles:** SWE, Infra Eng | **Level:** untagged | **Round:** system design, stage untagged | **Reported month:** untagged | **Mentions:** 1 | **Difficulty:** untagged

**Source:** a reported Roblox interview (month untagged). Only a one-line summary was available.

## Problem

ROS, the Robot Operating System, is a set of tools for building robot software. A robot program is split into many small processes called nodes. The nodes exchange typed messages over named topics, and a publisher does not need to know who is listening.

Design a messaging system that works in this way. The reported summary names five areas that the design must cover:

1. **Topics:** They are the named channels that carry the messages.
2. **Publishers:** They send messages to a topic.
3. **Subscribers:** They receive the messages of the topics that they choose.
4. **Delivery guarantees:** You must say what the system promises about loss, repeats and order.
5. **Scaling:** You must explain how the system grows with more nodes, topics, data and machines.

The listing also tags the question with messaging, distributed systems and backend work. Expect to discuss several machines and a network between them.

## Examples

The report shows no examples. The three cases below were made up for practice.

**Example 1 (fan-out by topic):**

```text
camera_node   publishes  /front/image   type Image
detector      subscribes /front/image
recorder      subscribes /front/image
planner       subscribes /odom

camera_node sends image 41
result: detector and recorder each receive image 41, and planner receives nothing
```

**Example 2 (a late subscriber):**

```text
09:00:00  map_server publishes map_v1 on /map, with "keep the last message for late readers"
09:00:30  planner starts and subscribes to /map with the same setting
result:   planner receives map_v1 at once, although it was published 30 seconds earlier
```

**Example 3 (a slow subscriber):**

```text
/scan is published 10 times per second and keeps only the last 2 messages
messages 1 to 6 are published while a slow reader is still busy with message 1
result: the reader next receives 5 and then 6, and its lost count rises by 3
```

## Constraints

- All five areas listed above are required, so an answer that leaves one out is incomplete.
- The report gives no node count, message rate, message size, latency target or retention time. Ask about them.
- The report does not say whether the system runs on one robot, across several machines or as a cloud service. Ask about this first.
- The report gives no rule for message order.
- The round length is untagged. Reports about the Roblox process give 60 minutes for system design in general.

## Variants

The report lists no variants. These three are practice versions that follow from its open points.

- **One machine:** All nodes run on one computer. Shared memory and process failures become the main subjects.
- **Cloud service:** Many game servers publish and subscribe through a shared backend, so clients and brokers are separate fleets.
- **Durable log:** Subscribers must be able to replay old messages, which moves the design toward a system like Kafka.

## Follow-ups

**Reported:** The report shows no follow-up questions.

**Likely probes (added for practice, not reported):**

1. How do a publisher and a subscriber find each other, and what happens when that lookup service is down?
2. Do messages pass through a broker or go directly between nodes? Why?
3. One subscriber is much slower than the others. What happens to the publisher and to the other subscribers?
4. A publisher offers weaker delivery than a subscriber asks for. What should the system do?
5. A subscriber starts late and needs the last value. How does it get that value without a gap or a repeat?
6. Two publishers write to one topic. In what order do the subscribers see the messages?
7. How do you send a 2 MB camera image to three readers on the same machine?
8. Can you offer exactly-once delivery?
9. A publisher crashes and restarts. How do the subscribers tell its new messages from the old ones?
10. A message type changes. How do old and new nodes work together?
11. One topic gains 2,000 subscribers. What changes?
12. How would you connect 1,000 robots, or 1,000 groups of servers, to the cloud?
13. How would you record all traffic and play it back for debugging?
14. When would you use a normal broker instead?

## Assumptions

The report leaves these points open. The answer uses the choices below.

- **Where it runs:** The base unit is a domain, which is a group of about 100 nodes on 10 machines in one local network. The scaling part then links many domains through the cloud.
- **Meaning of "in the style of ROS":** Nodes, typed messages, named topics, direct data links between nodes and a quality setting per topic are all in scope.
- **Out of scope:** Request and reply calls, long-running actions and real-time operating system tuning are left out.
- **Scale of one domain:** It has 480 small topics at 50 messages per second with 1 KB payloads and 4 subscribers each. It also has 20 large topics at 30 messages per second with 2 MB payloads and 3 subscribers each. These numbers are assumptions for the arithmetic.
- **Latency:** The target is a p99 below 5 ms for small messages inside a domain.
- **Order:** Each subscriber sees the messages of one publisher on one topic in publish order. No order is promised between publishers or between topics.
- **Guarantee:** Each topic endpoint chooses its own guarantee. The choices are best effort with possible loss, or reliable with resending inside a limited history.
- **Repeats:** The library removes repeated copies from the same run of a publisher. A handler that crashes halfway may still need to repeat work.
- **History:** A publisher keeps the last few messages in memory. Long storage is the job of a separate recorder or cloud log.
- **Slow subscribers:** By default, a slow subscriber loses old messages and sees a count of them. It does not slow the publisher.
- **Trust:** All nodes belong to one organization, but each node still has an identity and a list of allowed topics.
