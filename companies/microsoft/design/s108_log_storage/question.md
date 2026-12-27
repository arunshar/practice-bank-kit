# s108: Massive write-heavy log storage with live tailing

**Kind:** system-design | **Topic:** ML system design | **Roles:** SWE | **Level:** untagged, and the interviewer was at Principal level | **Round:** onsite system design, 60 minutes | **Reported month:** Oct 2026 | **Mentions:** 1 | **Frequency:** single report | **Difficulty:** untagged

**Source:** a reported Microsoft interview (Oct 2026). The source's own approach and follow-up answers were not available, so the answer in this folder is original work.

## Problem

Many machines produce log records all the time. Design a system that stores this very large stream of writes and lets people read the logs back.

The interviewer does not give the full problem at the start. The requirements arrive one at a time, and each one puts pressure on the design you have so far.

1. The system must absorb a very high rate of writes.
2. A reader asks for one log file and receives all of it. Nobody asks for a time range or a key range.
3. The data no longer fits on one machine, so it is spread over many data nodes. A reader must still be able to find the file it wants.
4. The write path must become more efficient when the load is heavy.
5. A file can still be growing while someone reads it. That reader must see new records soon after they are written.
6. Many readers can follow live files at the same time. The load that they put on the servers must stay under control.
7. The system must then grow further.

## Examples

The source shows no examples. The trace below was made up for practice. It treats positions as byte offsets in the uncompressed file.

| Step | Event | Result |
|---|---|---|
| 1 | A producer creates file `F` and appends 100 bytes. | The committed end of `F` is 100. |
| 2 | Reader R1 opens `F` with follow turned on. | R1 receives bytes 0 to 99 and stays connected. |
| 3 | The producer appends 40 bytes. | R1 receives bytes 100 to 139, and its next offset is 140. |
| 4 | R1 loses its connection, and the producer appends 10 bytes. | The committed end of `F` is 150. |
| 5 | R1 reconnects and says that its next offset is 140. | R1 receives bytes 140 to 149, with no gap and no repeat. |
| 6 | The producer retries the append from step 4 because the reply was lost. | The committed end stays at 150. |
| 7 | The producer seals `F`. | R1 receives an end event, and the server closes the stream. |

## Constraints

- The source gives no numbers for traffic, file count, retention or delay. The assumptions below supply them.
- Writes dominate the workload.
- A read covers a whole file, and range queries are out of scope.
- The round lasts 60 minutes, and the interviewer keeps adding requirements.

## Variants

The source shows no variants.

## Follow-ups

1. How does the server know which data to send to each reader next?
2. Does one long-lived connection for each reader overload the server?
3. How do you scale the system further?

**Preparation drills from the report:**

- Draw the write path and the read path on one diagram within 10 minutes.
- Explain how offsets drive incremental delivery over server-sent events (SSE), and then explain how a broker such as Kafka takes over the fan-out to readers.

**Traps that the report describes:**

- Leave room to extend the first design, because an oversized first answer is hard to change.
- Ask how the data is read before you choose a partition scheme. The answer about range queries decides between hash and range partitioning.
- Explain the reader's offset as soon as you propose a long-lived connection.

## Assumptions

Every number here is a choice of this bank.

1. **Write rate:** Producers send 10 million records per second at an average of 1 KB, which is 10 GB per second before compression.
2. **Producers and files:** About 50,000 hosts each write about 20 files at once, so 1 million files are open. A file stays open for about one hour.
3. **What a file is:** A file is an append-only sequence of records with one unique id, such as the output of one job run. Records never change after they are written.
4. **Order:** Records from one producer to one file stay in order. There is no order across files.
5. **Durability:** An acknowledged append survives the loss of any one data node. The logs of a producer host that dies before sending can be lost.
6. **Freshness:** A following reader sees a record within 1 second at the 99th percentile.
7. **Duplicates:** Producers may retry, and the system removes repeated batches. A reader may receive an event again after a reconnect, and its offset lets the client discard it.
8. **Reads:** There are 200 whole-file reads per second and 200,000 live followers. One popular file can have 100,000 followers.
9. **Retention:** Logs stay for 90 days, with the first 7 days on fast nodes.
10. **Compression:** Stored extents compress 5 to 1. Small batches in the write-ahead log compress 3 to 1.
11. **Out of scope:** Full-text search, metrics from logs and queries over time ranges are separate systems.
12. **Regions:** The first design runs in one region across three availability zones.
