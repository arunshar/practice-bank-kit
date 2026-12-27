# k005: Solution

**Clarifying questions:**

- What should I return for an unknown id and for a canceled order?
- Can a message arrive twice, late or out of order? If it can arrive twice, does it carry a unique message id?
- What should happen when the fills pass the order size?
- Are quantities whole numbers? Crypto amounts usually have decimals, so I would plan for them.
- Is the id a number or text? The sample id `0000` suggests text.
- Does a bad line stop the stream, or do I report it and continue?

**Brute force:** Append every line to a log. For each status query, reread the log and add up the lines for that order. With $M$ messages, storing costs $O(1)$ per line and one query costs $O(M)$. The randomized test uses this method as its reference.

**Optimal approach:** The full history of an order is not needed to answer a query. Three values are enough: the total quantity, the filled quantity and a canceled flag. Keep one record per order in a dictionary keyed by order id, and update it as each line arrives.

The status is a function of those three values, so the code computes it on demand and never stores it:

| Condition | Status |
|---|---|
| The canceled flag is set | `CANCELED` |
| filled $= 0$ | `NEW` |
| $0 <$ filled $<$ total | `IN_PROGRESS` |
| filled $=$ total | `COMPLETED` |

Each line passes its checks before any field changes. A refused line therefore leaves the order as it was. Refusing overfills also keeps the invariant $0 \le \text{filled} \le \text{total}$, so the four rows cover every case.

The checks run in this order for `FILLED` and `CANCEL`: the order exists, and the operation and symbol match. A cancel must also repeat the original quantity. The rule for that type comes last.

**Why it is optimal:** Any correct method must read every well-formed line. Suppose that it skips one line. That line could be the fill that completes an order, or it could belong to a different order, and the correct answers differ. So $\Omega(M)$ line reads are needed, and this solution reads each line once. A query does one expected constant-time lookup.

**Complexity:** Let $M$ be the number of messages and $K$ the number of orders. Field lengths are treated as bounded.

| Operation | Time | Extra space |
|---|---|---|
| Consume one line | $O(1)$ expected | $O(1)$, only for a `NEW` line |
| Consume all lines | $O(M)$ expected | $O(K)$ stored, plus $O(M)$ for the returned outcomes |
| Status or details | $O(1)$ expected | $O(1)$ |
| One page of $L$ orders | $O(L)$ | $O(L)$ |
| Idempotency keys | $O(1)$ expected per line | One stored message per applied line |

**Variants:**

- **Cancel:** The cancel checks that filled is zero and then sets the flag. The solution shown in the source deletes the record, so a later lookup says that the order is missing. We keep the record because a customer will ask what happened to it. Deletion also lets a late duplicate `NEW` line bring the order back.
- **Idempotency key:** `KeyedOrderConsumer` stores each applied key with its parsed message. A repeat with equal fields is a `DUPLICATE`. A repeat with different fields is a `KEY_CONFLICT`, which points to a bug in the producer. A refused line does not use up its key, because it changed nothing. If a fill was refused only because its order was unknown, a later retry can then succeed.
- **Pause and resume:** See k007. The change here would be a paused flag and one more check in the fill step.

**Follow-ups:**

1. **What would you consider before production?**
   - **Durability:** Memory is lost on a restart. I would store orders and message ids in a database.
   - **Delivery:** Kafka consumers commonly run with at-least-once delivery, so a message can come twice. I would write the message id and the order change in one database transaction, and commit the Kafka offset only after that. A crash between the two steps causes a repeat, and a unique constraint on the message id makes the repeat harmless.
   - **Ordering:** Kafka keeps order within one partition. I would use the order id as the message key, so that all lines of one order share a partition.
   - **Bad messages:** Malformed and refused lines go to a separate dead letter topic with the reason, and they raise an alert.
   - **Schema:** A typed and versioned schema should replace comma-separated text.
   - **Monitoring:** I would watch consumer lag, the count of each outcome and the age of the oldest open order. A regular job would compare our filled totals with the trading engine.
   - **Access:** The status call must check that the caller owns the order.
2. **Offset or cursor pagination?** Offset asks for rows 21 to 40, so it is simple and allows a jump to any page. The database still walks past the skipped rows, so deep pages are slow. When new orders arrive at the top, the rows shift and the reader sees some of them again. A cursor asks for orders older than the last one seen. With an index it starts at the right place at any depth, and new arrivals do not shift it. It cannot jump straight to page 50. For an order history I would use a cursor. `list_orders` uses the order number, which is unique. When sorting by time in a database, the cursor needs both the time and the id, because two orders can share a time. If the list is filtered by status, an order can still leave the filter between two pages.
3. **What if a fill arrives before its `NEW` line?** With the order id as the partition key and one ordered producer, this should be rare. If it can happen, I would park the early lines in a small table by order id and replay them when the `NEW` line arrives. The parked lines need a time limit and an alert, so that they cannot wait unnoticed. Replay needs a sequence number from the producer when the order between fills and cancels matters.
4. **How would you run several consumers?** One consumer group gives each partition to one consumer, so two consumers do not normally handle the same order. During a rebalance an old consumer may still be writing, so the database must also protect the row. A row lock works. A conditional update also works, such as adding the fill only where `canceled` is false and `filled + quantity <= total`. If no row changes, the fill was refused.
5. **How long do you keep the keys?** They must outlive the longest possible replay, which is at least the retention time of the topic. A cheaper option is one last-applied sequence number per order, if the producer numbers the messages of each order. Then any line with a number at or below it is a repeat.

**Pitfalls:**

- Converting the id to an integer turns `0000` into `0`, and the lookup for `"0000"` fails.
- Binary floats break the completion test, because `0.1 + 0.2` is not equal to `0.3`. Python's `Decimal` fixes that. Its default context rounds to 28 digits, so the code adds with a wider context.
- Splitting on the exact text `", "` fails on a line without spaces. Split on the comma and strip each field.
- Dropping a line because its text repeats is wrong. Order 5678 in the source sample has two equal fills of 10, and both count. Only a message id can separate a repeat from a second fill.
- Creating a record for an unknown id gives it a total of 0. The solution in the source does this, so a fill without a `NEW` line is reported as `COMPLETED`.
- Allowing a cancel whenever the order is not completed is wrong. One partial fill is enough to refuse it.

**How to say it in the interview:**

1. "Each line is an event about one order. I will parse it, update that order, and answer status from the stored state."
2. "I will settle some rules first: ids are text, amounts are exact decimals, overfills are refused, and canceled orders stay visible."
3. "I store total, filled and a canceled flag for each order. I compute the status from them, so the two cannot disagree."
4. "I check everything before I change anything, so a refused line has no side effect." Then write the parser, the three handlers and the lookup.
5. "I will run the sample, and then test an exact fill, an overfill, an unknown id and a cancel after a partial fill."
6. "Each message and each lookup takes expected constant time. For production I would add message ids, a database transaction, partitioning by order id, and cursor pagination for the order list."
