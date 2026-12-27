# s125: Metrics ingestion pipeline and where AI helps

**Metadata:** kind: system-design | topic: ML system design | roles: Software Engineer | level: Principal position in the dated report (the candidate did not know the exact level), and Senior or Principal in the general prompt list | round: AI fluency round of a two-day virtual onsite | reported: Jun 2026 | mentions: 1 | difficulty: untagged | source: a reported Microsoft interview (Jun 2026)

## Problem

The round starts with a talk about how you use AI in your normal work. It then turns to one system, and the interviewer asks how AI could help you design a pipeline that ingests metrics.

The pipeline receives a large stream of numbers from services, client apps and devices. Typical metrics are CPU use, latency, queries per second, error rate and business counters.

Explain these parts:

1. **Path in:** Say how metrics are collected, moved, accepted and checked.
2. **Load:** Say how the pipeline reaches high throughput and low latency, and how it grows by adding machines.
3. **Storage and reads:** Say how time-series data is stored, queried, aggregated and shown on dashboards.
4. **Messy data:** Say how you treat points that arrive out of order, twice or late, and how the schema can change.
5. **Trouble:** Say how the pipeline handles failures and retries, how it runs in a reduced mode, and how it backfills missing data.
6. **AI help:** Say how AI can help with the design, the development, the operation or the analysis of the pipeline.
7. **AI risk:** Say what can go wrong when AI is used here, and where its limits are.

**What is confirmed:** The candidate reported only the talk about AI use, the question of how AI could help design the pipeline, and later questions on failure modes. The seven-part list is a written-up version of the question, and no report confirms that the interviewer asked all of it.

## Examples

The source gives no example inputs or outputs.

## Constraints

- The source gives no traffic, latency, retention or cost numbers. The Assumptions section sets them.
- The named metric types are CPU use, latency, queries per second, error rate and business counters.
- The producers are services, clients and devices, so some of them are outside the company network.
- The round is a discussion. No report mentions code.

## Variants

1. **Short prompt for Senior and Principal candidates:** You are given a pipeline that ingests metrics. Say where AI would help, where it would be unsafe, and which failure modes you must still design for yourself.
2. **Full design version:** Design the whole pipeline first, and then discuss AI as the last two parts. This is the seven-part version above.

## Follow-ups

1. The reported round moved on to failure modes, and the candidate felt that those questions had little to do with AI. Expect to defend plain reliability design: what breaks, what is lost, and how the system recovers.
2. The interviewer may ask about your usual AI use before the design starts.

These likely probes are my own additions and are not reported:

3. How do you check a result that AI produced before you rely on it?
4. What happens to the pipeline when the AI service is down or wrong?
5. Which actions would you let an AI agent take without a person?

## Assumptions

1. **Scope:** The design covers ingestion, storage and a query API. Alert rules and dashboards are consumers, so they get a short treatment.
2. **Service load:** 50,000 hosts report 400 series each, once every 10 seconds.
3. **Device load:** 10 million active devices send one batch of 20 points each minute.
4. **Peak:** The peak is 3 times the average.
5. **Freshness:** A service point can be queried within 10 seconds of the send at p99. A device window gets its first value about 3 minutes after the window ends.
6. **Durability:** A batch that received a success reply survives the loss of one zone. A producer may lose data if its own local buffer overflows, and that loss must be counted.
7. **Accuracy:** Operational metrics may be corrected later. These counters are not billing records, because billing needs its own audited path.
8. **Late data:** The live path accepts points up to one hour late. Older points go through backfill.
9. **Retention:** Raw data stays 15 days, one-minute rollups stay 90 days, and one-hour rollups stay two years.
10. **Meaning of AI:** AI covers coding assistants, large language models that work on operational data, and classical anomaly detection models.
11. **Authority of AI:** AI may read and propose by default. A person or a fixed rule approves anything that changes production.
