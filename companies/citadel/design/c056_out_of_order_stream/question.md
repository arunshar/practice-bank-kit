# c056: Data stream whose items arrive out of order

**Metadata:** Kind: system-design | Topic: ML system design | Roles: SWE, quant developer | Level: experienced hire, Bachelor's tag | Round: second question of the interview, after c016 | Reported month: Aug 2026 | Mentions: 1 | Difficulty: not stated

**Source:** This is a reported Citadel interview (Aug 2026).

## Problem

A component reads a continuous stream of items. Some items reach it late, and some reach it after items that were created later. Design the component so that its consumers still get a correct and usable result.

The reported prompt stops there. It gives no inputs, outputs, scale or interface, so you must define them. You lead the session: choose the scope, propose a design and raise the trade-offs yourself. The interviewer told the candidate twice to drive the session without waiting for prompts.

Be ready for two readings of the prompt:

1. **Out-of-order stream system:** Design the ordering, the waiting rule, the storage and the recovery.
2. **Object-oriented design over a stream:** Design a small set of classes that ingest items, buffer them and hand them to consumers.

## Examples

The report shows no examples. The two examples below were written for this bank, so that a drill has concrete data.

**Example A, items with gapless sequence numbers:**

```
arrivals: 1  2  4  5  3  3  6

arrive 1 -> emit 1
arrive 2 -> emit 2
arrive 4 -> hold (3 is missing)
arrive 5 -> hold
arrive 3 -> emit 3, 4, 5
arrive 3 -> drop as a duplicate
arrive 6 -> emit 6
```

**Example B, items with event times only, and an allowed delay of 3 ticks:**

The watermark is the largest event time seen minus 3. An item is released when its time is below the watermark. An item that arrives with a time below the watermark is late.

```
arrivals: 10  12  11  15  9  13  18

arrive 10 -> watermark  7, hold 10
arrive 12 -> watermark  9, hold 10 12
arrive 11 -> watermark  9, hold 10 11 12
arrive 15 -> watermark 12, emit 10 11, hold 12 15
arrive 9  -> late, send to the late path
arrive 13 -> watermark 12, hold 12 13 15
arrive 18 -> watermark 15, emit 12 13, hold 15 18
end       -> flush 15 18
```

## Constraints

- The report states no numeric limits. Ask for the rate, the item size, the usual and worst delay, and the latency target.
- Memory is finite, so the component cannot wait forever for a missing item.
- The report describes a discussion with a strong focus on trade-offs. The candidate only talked through the first question of the round and wrote no code for it. The report does not say whether this second question needed code.

## Variants

The report shows no variants. The two readings in the Problem section are the only recorded ambiguity:

- The trend guide and the question page label the task as object-oriented design over a data stream.
- The full report, which is a translation, expands the same letters as out-of-order.

## Follow-ups

The report records no follow-ups. These practice follow-ups were written for this bank:

1. How do you choose how long to wait?
2. What do you do with an item that arrives after its result was published?
3. One of ten sources goes silent. What happens to the output?
4. One item arrives with a timestamp one hour in the future. What breaks?
5. The buffer fills up. Can you simply stop reading?
6. The process crashes with items in the buffer. How do you recover without loss or double output?
7. What changes if the consumer is an order book and every message matters?
8. How do you give one global order across all partitions, and what does it cost?
9. How would you test this component?

## Assumptions

Each open point below has a stated choice. Say these choices aloud and invite a correction.

- **Meaning of the prompt:** The main reading is out-of-order data. The answer also includes a class design, so it covers the object-oriented reading.
- **Round type:** The question page says phone screen and the full report says onsite. Prepare for a live discussion that may need a short class sketch.
- **Domain:** The items are market events such as trades and quotes. The report does not name a domain.
- **Item fields:** Each item has a source id, a per-source sequence number, an event time in integer nanoseconds and a payload.
- **Required order:** Order is needed within one key, such as one instrument. A global order is an extra feature.
- **Outputs:** The component emits items in order, plus explicit records for late items, gaps and rejected items. It never drops an item silently.
- **Scale:** The average is 1 million items per second and the peak is 5 million per second. An item is 64 bytes on the wire and 128 bytes in memory.
- **Delay:** Most items arrive within 200 ms, and a few arrive up to 60 seconds late.
- **Latency:** An ordered analytics consumer accepts about 200 ms of added delay. A trading consumer needs a separate path that adds no fixed delay.
- **Delivery:** The input can repeat items. The output must have the same effect as delivering each item once.
