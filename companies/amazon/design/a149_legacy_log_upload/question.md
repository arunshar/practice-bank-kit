# a149: Distributed log upload through a legacy API

**Metadata:** kind: system-design | topic: ML system design | roles: not stated | level: not stated | round: phone screen | reported month: Oct 2026 | mentions: 1

**Source:** a reported Amazon interview (Oct 2026). The report is one short comment, so the prompt below is thin. The Assumptions section fills the gaps, and those choices are mine.

## Problem

Design a system that collects logs from many machines and uploads them. The upload must go through an existing legacy API, so the new system cannot write to the final store directly.

The candidate reported only four technical facts:

1. The task resembled a distributed log upload service.
2. The service had to call a legacy API.
3. Kafka came up in the discussion. The report does not say whether the interviewer required it or the candidate proposed it.
4. The interviewer kept returning to one question, which was how the Kafka worker calls the API underneath.

**What to present:** Cover the path from a log line on a machine to a confirmed upload. Spend the most time on the worker that reads from Kafka and calls the legacy API.

## Examples

The source shows no examples.

## Constraints

- The upload must use the legacy API.
- The source gives no traffic, size, latency or retention numbers.
- The source does not describe the API's protocol, limits, error codes or duplicate handling. Ask about these first, because they decide the design.

## Variants

The source lists no variants.

## Follow-ups

- **Reported:** How does the Kafka worker call the underlying legacy API? The interviewer repeated this question and did not accept a request to finish the full design first.
- **Other follow-ups:** The source lists none. The answer file adds likely ones and marks them as practice questions.

**How the round went:** The recruiter had said that the screen would have a coding problem. The interviewer moved to system design about ten minutes in, after a self introduction. The candidate could speak freely for about the first 20 minutes, and frequent interruptions followed. A short question period closed the call.

## Assumptions

All numbers here are practice values. State them aloud and let the interviewer change them.

1. **Fleet:** There are 5,000 hosts. Each host writes 200 log lines per second on average, and a line is 250 bytes.
2. **Peak:** Peak traffic is three times the average.
3. **Compression:** Gzip shrinks these logs by a factor of five.
4. **Legacy call:** The API is synchronous HTTPS. One call uploads one named file of at most 5 MB, and it takes about 0.5 seconds for a 4 MB file.
5. **Legacy limit:** The API accepts 60 calls per second across all callers. We use at most 50, which leaves room for other callers.
6. **Legacy duplicates:** The API has no idempotency key. Two uploads with the same name create two stored files.
7. **Legacy lookup:** The API can list stored files by exact name. It finishes or drops every request within 60 seconds of the request's first byte.
8. **File content:** The API stores the file as opaque bytes. One file may hold logs from several hosts, and readers accept a gzip file with several members.
9. **Legacy changes:** We cannot change the API or its store during the first release.
10. **Kafka:** Kafka is allowed as the buffer, and we run it across three availability zones.
11. **Guarantee:** An accepted log chunk is never lost. Duplicates are rare, detectable and removable by readers.
12. **Order:** Order matters within one log stream on one host. No order is promised across hosts.
13. **Freshness:** In normal operation, 99% of lines reach the legacy store within two minutes.
14. **Scope:** Search, dashboards and alerting on log content are out of scope.
