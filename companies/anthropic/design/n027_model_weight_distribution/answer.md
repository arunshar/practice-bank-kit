# n027: Answer

**Short version:** One copy over one 10 Gbps link takes 400 seconds, so no design can beat 400 seconds. Split the file into 64 MB chunks and let every host forward each chunk as soon as it has verified it. The time then becomes about 400 seconds plus a small tail that barely grows with the host count. A plan for 100 hosts should promise less than 9 minutes. Direct pulls from the repository would take 11 hours.

**How to use the 55 minutes:** Spend 5 minutes on questions and the lower bound. Spend 15 minutes on the path from direct pulls to a tree to chunks. Spend 20 minutes on failure, verification and slow links. Use the last 15 minutes for rollout and readiness. Do not open with the word BitTorrent, because the derivation is what earns credit. Do not drift into consistent hashing or sharding, because every host needs every byte.

**Clarify:**

- **Is the link 10 gigabits or 10 gigabytes per second?** I assume gigabits.
- **Are upload and download separate budgets?** I assume full duplex, and I will redo the bound if they share one budget.
- **Does every host need the whole file?** I assume yes. If a model is split across a group of hosts, each host may need only its own shard, and I would build one swarm per shard.
- **What counts as finished?** I use "every healthy host has a verified copy" and I report the 50th, 95th and 100th percentile hosts.
- **Is the network core a bottleneck?** I assume no at first, and then I handle rack uplinks.
- **Are the hosts serving traffic during the copy?** If they are, the copy needs a bandwidth cap and the bound grows in proportion.

**Scale:**

Let F be the file size, B the link speed, N the host count, M the number of chunks and c the time to send one chunk.

- F = 500 GB x 8 = 4000 gigabits.
- F / B = 4000 / 10 = 400 seconds.
- With 64 MB chunks, M = 500 GB / 64 MB = 7812.5, which rounds up to 7813.
- c = 64 MB x 8 / 10 Gbps = 0.0512 seconds.

**Lower bound:** Three limits apply, and the largest one wins.

1. Every host must download F at speed B, which takes 400 seconds.
2. The source must upload each byte at least once, which takes 400 seconds.
3. The hosts need N x F bytes in total. The source and the hosts can upload (N + 1) x B at most. This gives 400 x N / (N + 1), which is just under 400 seconds.

Chunks add one more term. The source cannot start sending its last new chunk before round M. In each round, the number of nodes that hold that chunk can at most double. So the bound is M - 1 + ceil(log2(N + 1)) rounds. For N = 100 that is (7812 + 7) x 0.0512 = 400.3 seconds. For N = 1000 it is (7812 + 10) x 0.0512 = 400.5 seconds. The host count almost disappears from the bound, and that is the argument for 1000 hosts and beyond.

**Time for each design:**

| Design | Formula | N = 100 | N = 1000 |
|---|---|---|---|
| Every host pulls from the source | N x F/B | 40,000 s (11.1 hours) | 400,000 s (4.6 days) |
| Whole-file tree, 2 children, one host at the root | F/B + 2 x levels x F/B | 5200 s (6 levels) | 7600 s (9 levels) |
| Whole-file doubling, every holder keeps sending | ceil(log2(N+1)) x F/B | 2800 s | 4000 s |
| Chunked binary tree | about 2 x F/B + tail | about 800 s | about 800 s |
| Chunked chain | (M - 1 + N) x c | 405 s | 451 s |
| Lower bound | (M - 1 + ceil(log2(N+1))) x c | 400.3 s | 400.5 s |

Three points in this table are worth saying aloud.

- The whole-file tree wastes links, because a host uploads nothing until its own download ends. At the start of the copy almost every upload link is idle.
- Chunks alone are not enough. A host with two children must upload two copies through one 10 Gbps link, so a chunked binary tree needs 800 seconds. The leaves, which are about half of the hosts, never upload.
- A chain has no leaves except the last host, so it nearly meets the bound. Its weakness is that one slow host slows every host behind it.

The swarm keeps the good property of the chain, because each host uploads about one full copy. It drops the fixed order, so one slow host has little effect on the rest.

**A check by simulation:** `swarm_sim.py` in this folder runs a round-based toy swarm. Each host has about 16 neighbors, sees only their bitmaps and picks the rarest chunk. For 100 hosts and the real 7813 chunks, the worst of three seeds took 13% more rounds than the bound. The larger runs use 500 chunks to stay fast. For 1000 hosts the worst seed took 20% more. When 5% of the hosts died, the worst seed took 16% more at 100 hosts and 23% more at 1000 hosts. The model ignores packet loss, protocol cost, disks and the time to notice a dead host.

**Target:** For 100 hosts with failures, 400 s x 1.16 = 464 seconds, and I add about 5% for protocol overhead. That gives about 490 seconds, so I would promise less than 9 minutes and then measure it. For 1000 hosts, 400 s x 1.23 x 1.05 is about 517 seconds, so I would promise 10 minutes.

**Other inputs:**

- **10 GB/s links:** The bound falls to 500 / 10 = 50 seconds. The disk must now write 10 GB/s, so I would receive into memory and expect storage or hashing to be the bottleneck.
- **Shared 10 Gbps budget:** Each delivered byte uses budget at the sender and at the receiver. The hosts and the source have (N + 1) x B in total, and the job needs 2 x N x F. The bound is 800 x N / (N + 1), which is 792 seconds for 100 hosts. A chain in which each host receives at 5 Gbps and sends at 5 Gbps takes about 810 seconds, so it is close to optimal.
- **1 TB and 5 TB files:** The bounds are 800 and 4000 seconds. The design stays the same, and I would use larger chunks to keep the manifest and bitmaps small.

**API:**

```
Control plane
  POST /deployments      {model, manifest_digest, host_group, max_rate, deadline} -> deployment_id
  GET  /deployments/{id} -> counts by state, percentiles of progress, stuck hosts, ETA
  POST /deployments/{id}:pause | :resume | :abort

Tracker (used only to find peers)
  Announce(deployment_id, host_id, rack, address, chunk_count) -> up to 16 peers + source address

Peer to peer (mutual TLS)
  Handshake(manifest_digest, host_id) -> bitmap
  Have(chunk_ids)                      # sent in small batches as chunks are verified
  GetChunk(chunk_id, offset) -> bytes  # the offset lets a broken transfer resume
  Cancel(chunk_id)

Worker, local
  GET /ready -> {manifest_digest, state, epoch}
```

All calls are safe to repeat. A chunk is named by its position in a manifest that never changes, so fetching it twice gives the same bytes.

**Data model:**

- **Manifest:** It holds the model name, version, total size, chunk size and one SHA-256 hash per chunk. The hashes take 7813 x 32 bytes, which is about 250 KB. The hash of the manifest is the version identity. The publisher signs it.
- **Host progress, on local disk:** It holds the manifest digest and a bitmap of verified chunks. The bitmap is 7813 bits, or about 1 KB. A chunk's bit is written only after its data is flushed to disk, so a restart never trusts a half-written chunk.
- **Peer table, in memory:** It holds each neighbor's bitmap, recent speed, error count, open requests and last contact time.
- **Deployment record, in a small replicated store:** It holds the desired version, an epoch number that rises with each change, the host group and the rollout settings.
- **Worker status, with a lease:** It holds the host, state, loaded digest, bytes done, load step, last progress time and last error.

**Architecture:**

```
   publisher --> model repository (manifest + chunks)
                      |
                      | 10 Gbps, each chunk sent once before any repeat
                      v
   +---------------------- swarm -----------------------+
   |  host A <----> host B <----> host C <----> host D   |
   |    ^             ^             ^             ^      |
   |    +-------------+---- ~16 neighbors each ---+      |
   +-----------------------------------------------------+
        |  agent: fetch -> verify -> NVMe -> serve peers
        v
   loader --> GPU memory --> warm-up --> READY
        |                                  |
        | status with lease                | digest + epoch
        v                                  v
   deployment controller  ------------>  router --> requests
   tracker (peer lists only)
```

The bytes never pass through the controller or the tracker. If either one stops, peers that already know each other keep copying.

**Path of one chunk:**

1. The source picks a chunk that it has not sent yet and gives it to a host.
2. The host checks the hash, stores the chunk and tells its neighbors that it has it.
3. Neighbors that lack the chunk request it. Each host requests the chunk that is rarest among its neighbors first.
4. Every host keeps two or more requests open so that its download link stays full.
5. When the bitmap is full, the host marks the version as verified and goes on uploading until the deployment ends.

**Deep dives:**

**1. Chunk size:** A chunk can be forwarded only after its hash is checked, so each hop adds at least one chunk time. Small chunks shorten the tail and increase the bookkeeping. At 64 MB, a hop costs 51 ms and the whole bitmap is 1 KB. At 1 GB, a hop costs 0.8 seconds and a failed transfer wastes much more. At 1 MB there would be 500,000 chunks and a 16 MB hash list. I would start at 64 MB and test 16 MB and 128 MB.

**2. Which chunk goes first:** If every host fetched chunks in file order, neighbors would all hold the same chunks and would have little to trade. Rarest-first spreads the copies, and it also protects chunks that only one host holds. The source has a separate rule. It sends every chunk once before it repeats any, because a repeat delays the last new chunk. After about 400 seconds the healthy swarm normally holds a full copy without the source.

**3. The last few chunks:** A host can sit at 99% while it waits for a slow sender. For the last few chunks it asks two peers for the same chunk and cancels the slower one. The extra traffic is limited to those chunks.

**4. Racks:** Suppose that each rack has a limited uplink. One incoming copy per rack is enough, because hosts in the rack can share it. Each host gets about 12 neighbors in its rack and 4 outside it. Agents avoid fetching a chunk across racks when a rack neighbor already has it or is fetching it. If the uplink of a rack is only 10 Gbps, the rack can still finish near the bound, but duplicate cross-rack fetches would hurt it directly.

**5. Local speed:** The network delivers 1.25 GB/s. The agent must hash, write and also read at that rate for its peers. Recent chunks stay in memory, because most requests ask for them. I would measure the hash speed on the real hosts and spread hashing over several cores.

**6. Rollout time:** The copy is only part of a deployment. As an example, assume that NVMe reads at 5 GB/s. Loading 500 GB then takes 100 seconds per host. Add 60 seconds to drain and 30 seconds to warm up, which makes 190 seconds per batch. Ten batches of 10% take 1900 seconds, or about 32 minutes. This is longer than the copy, so I would copy first while the old version serves, and I would speed up the rollout next.

**Trade-offs:**

| Choice | Benefit | Cost | When I would choose it |
|---|---|---|---|
| Swarm | It survives slow and dead hosts without a plan. | It ran 13% to 23% over the bound in the toy model. | It is my default at 100 to 1000 hosts. |
| Chunked chain with repair | It is simple and nearly optimal, at 405 s for 100 hosts. | One slow host limits every host behind it. | I would use it for a small and uniform cluster, or as a first version. |
| Several chunked trees, each host interior in one | It has high link use and short paths. | Repair after failures is complex. | I would use it when the swarm overhead matters. |
| More source replicas | They remove a single point of failure. | Seconds saved are few, because each host still needs 400 s to download. | I would use two for availability. |
| Network multicast | The source sends each packet once. | Many networks do not support it, and lost packets need a repair protocol. | I would use it only on a network that I control. |
| Central assignment of chunks | It can make better global choices. | It is a single point of failure and sees every chunk event. | I would use a tracker for peer lists only. |

I would ship the swarm. A chain wins by about 30 to 50 seconds when nothing goes wrong, but the prompt promises failures and slow links.

**Failure modes and monitoring:**

| Failure | Detection | Response |
|---|---|---|
| A host dies | Its neighbors see closed connections or 3 seconds of silence. | They request its open chunks from other holders and ask for a new neighbor. |
| A host restarts | It reads its bitmap from disk. | It spot-checks stored chunks and fetches only the missing ones. |
| A link is slow | Chunk speed stays far below the median of the neighbors. | Requests move to other peers, and the slow peer is tried again later. |
| The source dies early | The source stops answering, and some chunks have no holder. | A second source replica takes over. Without one, the swarm waits and raises an alert. |
| The source dies late | The source stops answering. | Nothing is needed if the live peers together hold every chunk. |
| The swarm splits into two groups | Some chunks have no holder among the neighbors. | The tracker adds random peers, and the source fills the gap. |
| A bad checkpoint is published | The first few hosts fail their test prompts. | The controller stops the rollout, and the old version keeps serving. |
| The disk is full | The agent checks free space before it starts. | It removes the oldest unused version, or it reports a clear error. |

A dead host costs little. If each host has two chunks open per link at full speed, the loss is about 0.1 seconds of transfer plus the time to notice. A replacement host needs at least 400 seconds from the moment that it joins. The deployment should therefore not wait for replacements.

**Metrics:** I would chart bytes received per host, upload use per host, the copy count of the rarest chunk, duplicate bytes, hash failures by sender, and the time for the 50th, 95th and 100th percentile host. The most useful single figure is total time divided by the 400-second bound. I would alert when it passes 1.3.

**Safety of the weights:** Peers use mutual TLS, and only hosts in the deployment group can join. The signed manifest stops a host from spreading altered weights. Every download is logged with the host and the digest.

**Follow-ups:**

**1. Some hosts have bad networks:** Each agent keeps a moving average of speed and errors for every neighbor. A peer that is far below the median gets fewer requests. After repeated timeouts the agent waits 1, 2, 4 and then 8 seconds, with random jitter, before it tries again. It also replaces its slowest neighbor every 30 seconds with a random one. If a host is slow with every neighbor, the fault is probably its own link. That host then stops being chosen as a sender, and the deployment does not wait for it. In a chain, one 1 Gbps host would stretch the copy to 4000 seconds for everyone behind it.

**2. A host dies partway:** Other hosts already hold most of its chunks, so they send them. A chunk that only the dead host had is fetched again from the source. The source keeps running until the live peers hold at least three copies of every chunk.

**3. No coordinator:** Each host starts with a few seed addresses and learns more peers through gossip, which means that hosts pass their peer lists on to each other. Three mechanisms then replace the coordinator.

- **Availability:** Neighbors exchange bitmaps when they connect, and they send short updates afterward. With 16 neighbors this is about 16 KB of state per host.
- **Death:** A host that stays silent for 3 seconds is suspected. The observer asks two other peers to probe it, so one broken link does not condemn a healthy host. No global agreement is needed, because a wrong guess only costs a duplicate download.
- **Recovery:** Open requests belong to the receiver and not to the sender. When a sender disappears, the receiver marks those chunks as missing and asks another holder, rarest first. Nobody has to reassign work.

The random neighbor graph must stay connected. About 16 neighbors per host makes a split unlikely with 5% failures, and the 30-second random replacement repairs one if it happens.

**4. Verification and corrupted hosts:** The receiver hashes every chunk before it stores or forwards it, so bad data travels at most one hop. It then fetches the chunk from another peer and records who sent the bad one. One mismatch may be a random fault. When three different receivers report the same sender, that sender is quarantined. If one receiver reports many senders, the receiver itself is the likely fault, and it is quarantined for a memory or disk check. A quarantined host does not upload and does not serve requests. The loader also checks the data on its way to the GPU, because a disk can corrupt a chunk after the first check.

**5. A new version every N hours:** Yes, I would copy ahead of time. The agent downloads the new version to NVMe while the old one serves. A cap of 5 Gbps protects live traffic and raises the bound to 800 seconds. This fits easily when N is one hour or more. A host needs room for the current and next versions, which is 1 TB. If the disk has 1.5 TB free, it also keeps the previous version, so a rollback needs no copy. Chunks with the same hash as an old chunk are not copied again. That helps when only some tensors change, but full training changes nearly all of them. If the next version arrives before the last copy ends, the controller cancels the older one. New hosts join with the same protocol and find many complete peers.

**6. Missing capacity or a stalled rollout:** Every host is always in exactly one state, and the counts must add up to the size of the group.

`ABSENT -> FETCHING -> VERIFIED -> DRAINING -> LOADING -> WARMING -> READY`, plus `FAILED` and `UNKNOWN`

`UNKNOWN` means that the lease has expired and nobody can say what the host is doing. This state makes unexplained capacity visible. The dashboard then separates three cases.

| What operators see | Meaning | Action |
|---|---|---|
| `UNKNOWN` count is high | The hosts or their agents are not reporting. | Check the machines and the network, and replace the hosts. |
| Hosts report, but for 2 minutes no host has changed state, gained bytes or finished a load step | The rollout has stalled. | Look at the state where hosts are piling up. |
| Hosts report and progress continues | The rollout is only slow. | Compare its rate with the plan. |

To find a stuck loader, the loader reports a step count such as "tensor 812 of 2400" with the time of its last step. A separate thread sends the lease, so a hung loader still reports that the host is alive while its step count stays still. The page lists hosts that have been in one state longer than three times the median for that state. Each entry shows the last step and the last error. The controller restarts such a loader once and then replaces the host.

**7. Readiness:** A live process is not a ready worker. A worker is `READY` only when all five conditions hold.

1. Every chunk matches the manifest.
2. The weights are in GPU memory, and the loaded digest equals the desired digest.
3. All hosts in the model group are loaded with the same digest, if the model spans several hosts.
4. A warm-up request has run, and a fixed test prompt has given an acceptable result.
5. The worker holds a current lease with the latest epoch.

The router sends a request for version V only to workers whose lease says `READY` with the digest of V. A router's view can be a few seconds old, so each request also carries the digest. A worker with a different digest rejects it, and the router tries another worker. This second check closes the gap that a stale router would leave. During the rollout the controller keeps enough old workers in service, and it moves the share of traffic step by step after the first new workers pass.

**What a strong answer shows at each level:**

The source gives no levels for this question, so this guide is my own judgment.

- **Mid level:** The candidate converts units correctly, computes 40,000 seconds for direct pulls and 400 seconds for one copy, and reaches chunked sharing. The candidate adds chunk hashes and retries.
- **Senior level:** The candidate states the lower bound early and explains why whole-file trees waste links. The candidate notices that a chunked binary tree still needs 800 seconds, and handles slow peers, dead peers, restarts and the shared budget with numbers.
- **Staff level:** The candidate removes the coordinator without losing safety, separates copying from activation, and shows that the rollout may take longer than the copy. The candidate defines readiness precisely, limits the damage of a bad checkpoint, and says when a simple chain would be enough.

**Common mistakes:** Candidates mix up GB and Gbps. They count a k-way fan-out as if each child got the full upload speed. They spend the round on sharding. They add source replicas and expect a large speedup, although each host's own download link sets the limit.
