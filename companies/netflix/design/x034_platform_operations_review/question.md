# x034: Operations review of a data platform

**Kind:** system-design | **Topic:** ML system design | **Roles:** Software Engineer, Data Platform | **Level:** not stated | **Round:** onsite operations round | **Reported month:** Mar 2026 | **Mentions:** 1

**Source:** a reported Netflix interview (Mar 2026).

## Problem

You are given a distributed data platform that already exists. As the example, it uses Kafka to carry events, Spark to process them, and a job scheduler to start and order the work. Review its architecture as the engineer who must keep it running.

The discussion covers operations, reliability, capacity planning and incident response. Your review should answer four questions.

1. **Bottlenecks:** Where can the platform run out of room? Consider CPU, memory, network, disk, partitions that receive too much traffic, and the services that the platform depends on.
2. **Balance:** How do you trade consistency, availability and scalability against each other?
3. **Tools:** Where does each of these ideas fit, and where does it not fit?
   - A CDN
   - Consistent hashing
   - Sharding
   - Rate limiting
   - Backpressure
   - Retries and circuit breaking
   - Failover
4. **Failures:** Walk through each case below, and explain how you would reduce the damage and fix the cause.
   - A Kafka broker is down.
   - The network between regions is partitioned.
   - Consumers fall behind and lag grows.
   - Jobs pile up in the scheduler.
   - The data is skewed toward a few keys.

## Examples

The report shows no examples. The five snapshots below were constructed for this bank. For each one, name the likely cause, the first action and the lasting fix.

| Case | What the dashboard shows |
|---|---|
| A | Lag grows at the same rate on all 600 partitions. Consumer CPU is at 35%. The write latency of the output store went from 40 ms to 900 ms. |
| B | Partition 17 has a lag of 4,200,000 records. Every other partition has a lag near 10,000. |
| C | A Spark stage has finished 3,999 of 4,000 tasks. The median task took 30 seconds. The last task has run for 70 minutes. |
| D | The scheduler has 1,400 runs in its queue. All cores are allocated, but the measured CPU use is 40%. |
| E | Every broker disk is filling steadily. Producer traffic is normal. The queue of log segments that wait for upload to object storage is growing. |

## Constraints

The report gives no traffic figures, targets or time limit. State your own scale and confirm it with the interviewer. The figures that `answer.md` uses are in the Assumptions list.

## Variants

The report lists no variant. It describes the round in two ways, and you should be ready for both.

1. **Architecture review:** You review one named platform from end to end, as in the problem above.
2. **Open discussion:** The interviewer moves between bottlenecks, the consistency balance, CDNs, consistent hashing and sharding, without one fixed system.

## Follow-ups

The report lists no follow-ups. The candidate only advises others to prepare bottleneck and failover cases for Kafka, Spark jobs and job schedulers. The questions below were constructed for this bank.

1. You can fix only one thing this quarter. How do you choose it?
2. Lag is growing. Why not simply add consumers?
3. When would you increase the partition count, and what can break?
4. Can the platform promise exactly-once results?
5. The two regions cannot see each other. Who decides to fail over?
6. How do you stop retries from making an outage worse?
7. How do you prove that the failover plan works?
8. Traffic will double in six months. What do you change first?
9. The bill must fall by 30%. What do you cut, and what do you protect?
10. How do you set alerts that do not wake people without a reason?

## Assumptions

All numbers here are planning choices made for this bank. None of them comes from the report.

1. **Scope:** The platform exists, so the task is a review with ranked fixes. It is not a design from an empty page.
2. **Traffic:** The platform receives 1 million events per second on average and 2.5 million at peak. An event is 1 KB on the wire after compression.
3. **Readers:** Four consumer groups read every event.
4. **Log:** Kafka keeps three copies in three zones. It holds 72 hours of data, with the last 12 hours on broker disks and the rest in object storage.
5. **Batch work:** The scheduler starts 20,000 Spark runs per day. A run uses 20 core-hours on average. The cluster has 30,000 cores.
6. **Schedule shape:** 40% of the daily batch work becomes ready evenly between 00:00 and 04:00 UTC.
7. **Freshness:** Live tables are at most 5 minutes old at p95. Certified daily tables are due at 06:00 UTC.
8. **Availability:** Ingest accepts 99.95% of requests over 30 days.
9. **Tiers:** Tier 0 is 20% of traffic, for example billing and playback health. Tier 1 is normal analytics. Tier 2 is debug data that may be dropped.
10. **Regions:** One primary region runs everything. A second region is a warm standby for tier 0 only. For tier 0, the target loss (RPO) is 1 minute and the target recovery time (RTO) is 30 minutes.
11. **Delivery:** Producers may send an event twice. Each event has a unique `event_id`, so consumers can remove repeats.
12. **Time:** The round lasts about 60 minutes.
13. **Netflix facts:** The answer does not claim to describe the real Netflix platform.
