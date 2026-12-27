# a152: Core dump collection system

**Metadata:** kind: system-design | topic: ML system design | roles: Software Engineer | level: not stated | round: system design, 55 minutes | reported month: not stated | mentions: 1

**Source:** a reported Amazon interview (month not stated). Only a short listing summary was available, so the details marked as assumptions below are choices made for this bank.

## Problem

Design a platform that collects core dumps from a fleet of machines. A core dump is a file that holds the memory and thread state of a process at the moment it crashed. Engineers use it to find the cause of the crash.

The report names these requirements:

1. An agent on each machine sends crash artifacts to the platform.
2. The backend stores the artifacts, which are large binary files.
3. The backend also stores metadata about each crash, and engineers can search it.
4. Engineers can find a dump with a query and then download it.
5. The platform enforces a retention policy.
6. The platform controls who can access the dumps.
7. The platform enforces limits so that it keeps working at scale.

## Examples

The source shows no examples.

## Constraints

- The artifacts are large binaries, and the metadata is small and searchable.
- Retention, access control and scale limits are required parts of the design.
- The listing gives 55 minutes for the round.
- The source gives no fleet size, crash rate, dump size, retention period or latency target.

## Variants

The source shows no variants.

## Follow-ups

The source shows no follow-ups. The page tags are storage, distributed systems, debugging and scaling.

These likely follow-ups were written for practice and were not reported:

1. A bad release makes 50,000 machines crash within ten minutes. What happens?
2. The network drops halfway through a 50 GB upload. How does the agent continue?
3. A dump contains customer data or secret keys. How do you protect it?
4. How do you group crashes that share one cause?
5. An engineer pins a dump at the moment its retention period ends. Which action wins?
6. How does the design change across several regions?

## Assumptions

Each item resolves an open point. State these choices aloud and ask the interviewer to correct them.

1. **Fleet:** There are 200,000 Linux hosts, and each one has 0.5 crashes per day on average.
2. **Dump size:** An average dump is 2 GB raw and 400 MB after compression. The largest accepted dump is 256 GB raw.
3. **Artifacts:** One crash has one core file, a small metadata record, and optional recent logs.
4. **Which dumps are kept:** Every crash gets a metadata record. The platform keeps only a limited number of full dumps for each crash signature, because repeated copies add little.
5. **Retention:** Full dumps last 14 days and metadata lasts 400 days. An engineer can pin a dump for a longer period, within a quota.
6. **Freshness:** Crash metadata is searchable within one minute. An average admitted dump can be downloaded within five minutes when the system is not overloaded.
7. **Search:** Engineers filter by service, build, signature, host, signal and time. Full-text search over memory contents is out of scope.
8. **Access:** Only the owning team and approved responders can download a dump. All users are employees, and every download is audited.
9. **Delivery:** The platform makes a best effort to collect each dump. A host that dies permanently before the upload finishes can lose its dump.
10. **Scope:** An interactive debugger in the browser and automatic root-cause analysis are out of scope.
11. **Region:** The first version runs in one region across several availability zones.
