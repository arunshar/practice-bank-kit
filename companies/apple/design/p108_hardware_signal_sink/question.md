# p108: Sink service from hardware signals to object storage

**Kind:** system-design | **Topic:** ML system design | **Roles:** SWE, Infra Eng | **Level:** ICT4 | **Round:** virtual onsite system design, the design half of a round that also had a behavioral prompt | **Reported month:** Nov 2026 | **Mentions:** 1 | **Difficulty in the source:** medium

**Source:** a reported Apple interview (Nov 2026)

## Problem

Hardware devices keep sending signals. Design the sink service, the component at the receiving end of the stream, that takes these signals in and writes them to object storage efficiently.

The service must do five things:

1. **Receive:** It accepts a continuous stream of signals from the devices.
2. **Store:** It persists the data in object storage.
3. **Batch:** It groups incoming signals into batches asynchronously before it writes them.
4. **Buffer:** It holds data in memory between receipt and the write.
5. **Survive failures:** A failure must not lose any data that the service has accepted.

The stated ingest rate is about 100 requests per second, which is low.

## Examples

The report gives no worked example and no signal format.

## Constraints

- The ingest rate is about 100 QPS.
- Accepted data must not be lost.
- Data is buffered in memory and written in batches.
- The report gives no signal size, retention period, burst size or latency target.

## Variants

No variant was reported.

## Follow-ups

- Data is in the buffer and has not been written yet. How does it survive a crash of the process?
- What acknowledgment does a device receive, and at what moment?
- How do the object key names and the size of each batch file affect later reads?

## Assumptions

Each item below is a choice made for practice. The report does not confirm any of them.

- **Request shape:** One request carries one signal, so 100 QPS is 100 signals per second.
- **Signal size:** A signal is about 1 KB before compression.
- **Bursts and growth:** The service must handle 10 times the stated rate, so 1,000 signals per second.
- **Devices:** There are about 1,000 devices. Each one has a stable id and can resend a signal that was not confirmed.
- **Meaning of accepted:** A signal is accepted when the device receives a success reply. It must then survive the loss of one server, including its disk.
- **Delivery:** Delivery is at least once. A stored repeat is acceptable for a short time if it is removed later.
- **Ordering:** Signals need no global order. Each device numbers its own signals.
- **Freshness:** A signal is readable in object storage within 2 minutes in normal operation.
- **Reads:** Later readers scan by time range, and sometimes filter by device.
- **Retention:** Signals are kept for 1 year.
- **Compression:** The data compresses about 5 to 1.
- **Region:** One region with three availability zones is enough.
