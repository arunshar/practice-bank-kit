# a138: In-process publish and subscribe broker

**Kind:** system-design (object-oriented design) | **Topic:** ML system design | **Roles:** SWE | **Level:** untagged | **Round:** 60 min | **Reported month:** untagged | **Mentions:** 2 | **Frequency:** Low

**Source:** a reported Amazon interview (month untagged). Only a short summary was available.

## Problem

Design the classes for a message broker that lives inside one running program. Code in one part of the program publishes a message to a named topic. Other parts of the program subscribe to that topic. The broker must hand each published message to every subscriber of its topic, which is called fan-out delivery.

Explain the public interface, the main classes and how a message travels from the publisher to the subscribers.

## Examples

The report shows no examples. The two cases below were made up for practice.

**Example 1 (fan-out):**

```text
create_topic("orders")
subscribe("orders", billing)
subscribe("orders", shipping)
publish("orders", "order-17")

billing receives  "order-17"
shipping receives "order-17"
```

**Example 2 (separate topics):**

```text
create_topic("orders")
create_topic("refunds")
subscribe("orders", billing)
publish("refunds", "refund-3")

billing receives nothing
```

## Constraints

- The broker runs inside a single process, so no network protocol is needed.
- The design must include topics, subscribers and fan-out delivery.
- The round is listed at 60 minutes.
- The report gives no limits for topics, subscribers, message rate or message size. Ask about them.

## Variants

The report lists no variants.

## Follow-ups

**Reported:** The summary names two areas and does not give exact wording.

1. The interviewer asks about concurrency, where several threads use the broker at once.
2. The interviewer asks about the delivery guarantee.

**Likely probes (added for practice, not reported):**

3. One subscriber is far slower than the others. What happens to the publisher and to the other subscribers?
4. A handler throws an exception. Is the message retried, and where does it go after the last attempt?
5. In what order does each subscriber see the messages?
6. A subscriber leaves while a message is being published. Can it still receive that message?
7. How does the broker shut down without losing queued messages?
8. How would you support many thousands of subscribers without one thread for each?
9. How would you let several workers share the messages of one subscription?
10. What changes if messages must survive a process crash?
11. What changes if the broker must serve many machines?

## Assumptions

The report leaves these points open. The answer uses the choices below.

- **Delivery style:** The broker pushes messages by calling a handler function that the subscriber supplies.
- **Publish call:** Publishing is asynchronous. It returns once the message has been offered to every subscriber queue, before the handlers finish.
- **Topics:** A topic must be created before use. An unknown topic is an error, so a misspelled name fails at once.
- **History:** A new subscriber receives only messages published after its subscribe call returns. No replay exists in the base version.
- **Ordering:** All subscribers of one topic see messages in the same order. No order is promised across topics.
- **Slow subscribers:** Each subscription has its own bounded queue. The default action on a full queue is to refuse the new message and report the refusal.
- **Guarantee:** An accepted message is attempted at least once while the process lives, unless the subscriber leaves, shutdown times out, or its policy evicts old messages. A crash loses queued messages.
- **Failures:** A handler gets three attempts in total. The message then goes to a dead-letter hook.
- **Payloads:** Subscribers share one payload object and must treat it as read-only.
- **Scale:** The plan uses 100 topics, 10 subscribers per topic, 5,000 publishes per second in total and 1 KB payloads. These numbers are assumptions for the arithmetic.
