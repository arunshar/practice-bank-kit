# n027: Copy a model checkpoint to hundreds of hosts as fast as possible

**Kind:** system-design | **Topic:** ML system design | **Roles:** MLE, Infra Eng, SWE | **Level:** not stated in the source | **Round:** phone screen and onsite system design, 55 minutes | **Reported month:** Aug 2026 (last asked 21 Aug 2026) | **Mentions:** 13 related discussions | **Difficulty:** medium

**Source:** a reported Anthropic interview (Aug 2026).

## Problem

A model repository holds one new checkpoint, and its size is several hundred GB. Every host in a serving cluster needs a complete copy before it can serve that model. Design a system that gets the checkpoint onto all of the hosts in the least total time.

Hosts may copy data from the repository, and they may also copy data from each other. Estimate how long your design takes, and explain why no design could be much faster. Then explain what happens when hosts fail during the copy.

## Examples

| Input | Value |
|---|---|
| Checkpoint size | 500 GB |
| Workers | 100 at first, then argue for 1000 or more |
| Speed of each worker's network card | 10 Gbps up and 10 Gbps down at the same time |
| Repository egress into the cluster | 10 Gbps in total |

The source gives no expected output. A useful first check is that 500 GB is 4000 gigabits, so one link needs 400 seconds to carry one copy.

## Constraints

- The cluster has 100 to 1000 hosts.
- Each host has a 10 Gbps full-duplex network card, so its upload does not slow its download.
- The repository is a single source with 10 Gbps of egress.
- The checkpoint is 500 GB in the usual prompt. A follow-up may raise it to TB scale.
- Workers can send to each other at the full speed of their network cards.
- Between 1% and 5% of the workers may go down during one deployment. The system must finish without help from an operator.

## Variants

- **Bytes instead of bits:** A minority of reports remember the link speed as 10 GB/s, which is 80 Gbps. Confirm the unit before any arithmetic, because it changes every time estimate by a factor of 8.
- **Shared link budget:** One phone screen version gives each worker a single 10 Gbps budget that upload and download share. Ask whether the budget is per direction or combined. This version then moves to the rollout: how operators observe it, and how traffic reaches only the workers that are ready.
- **Larger checkpoint:** The size grows to TB scale. Say which parts of the design change and which only take longer.
- **Larger cluster:** The host count grows from 100 to 1000 or more. Show how the total time depends on the host count.

## Follow-ups

1. Some hosts have bad network links. How do you keep them from slowing the others?
2. A host dies in the middle of the transfer. How do the other hosts recover?
3. The central coordinator is taken away. How do peers notice a dead peer, and how do they fetch the chunks that it still owed them?
4. How do you verify the data, and what do you do with a host that holds or sends corrupted chunks?
5. A new model version arrives every N hours. Do you load it onto the hosts ahead of time?
6. How do operators tell capacity that is missing for an unknown reason apart from a rollout that has stalled? How do they find workers that are stuck while loading?
7. Requests may only reach workers that have fully loaded and verified the intended version. What is the readiness signal, and how does the router use it?

## Assumptions

- **Unit:** The link speed is 10 gigabits per second. The answer also gives the time for 10 GB/s.
- **Duplex:** Upload and download each get 10 Gbps. The answer works out the shared budget separately.
- **Size units:** 500 GB means 500 x 10^9 bytes. Protocol overhead is left out of the bounds and added in the target.
- **Who needs what:** Every host needs the whole checkpoint, so this is a broadcast. If each host needed only its own shard, the lower bound would change.
- **Finish line:** The copy is complete when every healthy host holds all verified chunks. A host that joins late has its own clock.
- **Network core:** The switches between hosts are not a bottleneck in the base case. The answer covers racks with limited uplinks as a deep dive.
- **Local storage:** Each host has NVMe storage that can write 1.25 GB/s or more and can hold at least two checkpoint versions.
- **Trust:** All hosts belong to one operator, so peers do not need incentives to upload. The weights are still secret, so transfers are authenticated and encrypted.
- **Failures:** A failed host stops and may come back later. Silent data corruption is possible, but hosts do not attack each other on purpose.
- **Shorthand formula:** The source gives a rough time formula that multiplies bandwidth, link count and size over chunk size. Its units do not give a time, so the answer derives its own formulas.
- **Mentions:** The listing shows 13 related discussions, and a trend guide counts 9 mentions for May to Oct 2026. The two counts overlap, so they are not added.
