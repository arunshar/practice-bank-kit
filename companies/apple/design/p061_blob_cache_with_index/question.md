# p061: Distributed cache with index metadata in a database

**Kind:** system-design | **Topic:** ML system design | **Roles:** Software Engineer, storage infrastructure | **Level:** not stated | **Round:** second phone screen with a tech lead, 45 minutes shared with behavioral questions | **Difficulty:** untagged | **Frequency:** untagged | **Reported:** Oct 2026 | **Mentions:** 1

**Source:** a reported Apple interview (Oct 2026). The report gives the prompt in two sentences. The wider scope below comes from a practice write-up of the same prompt, and nobody claims that the interviewer asked for each item.

## Problem

Design a caching service that runs on many machines. The service splits each entry into two parts:

- A database holds the index metadata, which says what is cached and how to find it.
- A distributed cache holds the data blobs, which are the cached bytes.

This split is the unusual part of the question, and it is the only requirement that the candidate reported.

A full practice answer should cover six areas:

1. **Interface:** Define the public calls to read, write and delete an entry, and say exactly what each call promises.
2. **Index record:** Define the metadata fields and explain how a record points to its blob.
3. **Flows:** Walk through a read and a write. Include the case where the index lists an entry but the blob is gone, because it expired, was evicted or was on a machine that failed.
4. **Agreement between the two stores:** Explain how the index and the blobs stay consistent when writers race, when an entry is deleted, and when an operation stops halfway.
5. **Growth and cleanup:** Cover partitioning, replication, scaling, expiry and garbage collection.
6. **Load and operations:** Cover hot keys, cache stampedes, limits of the database, and what you would monitor.

## Examples

The report shows no examples.

## Constraints

The report gives no numbers. The candidate has to ask about each item below and then state an assumption.

| Item | What the report says |
|---|---|
| Capacity (entries and blob sizes) | Not given |
| Read and write throughput | Not given |
| Latency target | Not given |
| Consistency requirement | Not given |
| Durable source for the blobs | Not given, so ask whether a lost blob can be rebuilt |
| Index metadata location | A database |
| Blob location | A distributed cache |

## Variants

The report shows no variants.

## Follow-ups

The report shows no follow-ups. These practice follow-ups are written for this bank, and answer.md answers each one:

1. Why not keep the metadata in the cache next to the blob?
2. The database is now on every read path. How do you stop it from becoming the bottleneck?
3. Can a slow reload bring back a value that someone has already deleted?
4. A server crashes between the blob write and the metadata commit. What does the next reader see?
5. What changes if the cache holds the only copy of the data?
6. How would you support blobs of several GB?
7. How would you add a second region?

## Assumptions

Each choice below settles a point that the report leaves open. The numbers are practice values and do not describe an Apple system.

1. **Durability:** This is a cache. A blob may disappear at any time, and the caller can rebuild it from a durable source.
2. **Capacity:** The cache holds 200 million live entries. The average blob is 64 KB, and the maximum is 4 MB.
3. **Throughput:** The peak is 200,000 reads per second with a 90% hit rate. The 20,000 misses per second each cause one reload. Explicit writes other than reloads are included in that 20,000, and explicit deletes add 1,000 per second.
4. **Latency:** A hit should finish within 15 ms at p99 inside one region.
5. **Consistency:** After a write or delete succeeds, every later read of that key sees it or something newer. A read that overlaps a write may return either version.
6. **Expiry:** Every entry has a time to live (TTL), with a maximum of 24 hours. An expired entry is never returned unless the caller opts in to stale data.
7. **Availability:** If the index is unreachable, a read returns an error by default. The service does not guess.
8. **Region:** The service runs in one region with three zones.
9. **Callers:** Callers are trusted internal services. Each one has its own namespace, quota and access rule.
