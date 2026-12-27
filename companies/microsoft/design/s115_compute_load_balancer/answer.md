# s115 answer: Load balancer for a compute layer

**Short version:** Routers advertise one virtual IP and spread flows over a fleet of identical layer 4 nodes with ECMP. Each node picks a backend with a consistent hash and forwards the packet in a tunnel. Replies go straight from the backend to the client. A separate control plane tracks membership and health, and it publishes versioned configuration. The nodes keep forwarding on the last good version when the control plane is down.

**How to deliver it:** The candidate described a design round as a spoken discussion with no diagram, and it may have been this one. Practice the packet path as a story of about 60 seconds, and then let the interviewer choose where to go deeper.

**A 60-second version to say aloud:**

> "A client connects to a virtual IP. Several routers know that address, and each router hashes the connection to one of about 20 balancer nodes. That node hashes the same connection again to pick a healthy backend, and wraps the packet to send it there. The host unwraps it, and the reply skips the balancer. Every node computes the same answer from the same table, so losing a node rarely breaks a connection. A control plane updates the table, but it is never on the packet path."

## **Clarify:**

| Question to ask | Why it matters | My assumption |
|---|---|---|
| Is the traffic raw TCP and UDP, or HTTP? | It decides between layer 4 and layer 7. | TCP and UDP, with an optional HTTP tier |
| Are connections short or long? | Long connections make draining and rebalancing hard. | 20 seconds on average, with a long tail |
| Are requests even in cost? | Uneven cost makes plain hashing weak. | Fairly even at layer 4 |
| What are the peak bandwidth and connection rate? | They set the node count. | 200 Gbps in, 500,000 new connections per second |
| May a failure reset connections? | It decides how much flow state we must share. | Planned changes: no. Crashes: very few |
| Do we control the routers and hosts? | Tunnels and direct replies need both. | Yes |
| Is it for one region or for the world? | Global routing is a separate layer. | One region with three zones |

**Terms:** A flow is the set of packets that share a 5-tuple: source IP, source port, destination IP, destination port and protocol. A VIP is the virtual IP that clients see. ECMP (equal-cost multi-path) lets a router spread flows over several next hops.

## **Scale:**

All inputs are assumptions from question.md. The per-node limits are planning figures, and I would replace them with a load test.

- **Open flows:** 500,000 new flows per second x 20 seconds = 10 million open flows.
- **Inbound packets:** 200 Gbps / (8 x 500 bytes) = 50 million packets per second.
- **Tunnel overhead:** 50 million x 20 extra bytes x 8 = 8 Gbps, so a node fleet sends 208 Gbps toward the backends.
- **Outbound traffic:** 10 x 200 Gbps = 2 Tbps. Direct replies keep this off the balancer. Without them the fleet would carry 2.2 Tbps, or about 11 times as much traffic.

**Node count:** I assume that one node can handle 10 million packets per second and 40 Gbps. I plan for half of that, so one node carries 5 million packets per second and 20 Gbps.

- By packets, I need 50 / 5 = 10 nodes.
- By bandwidth, I need 208 / 20 = 10.4, which rounds up to 11 nodes.
- Two zones must carry the peak when the third is lost. That takes 6 nodes per zone.
- I add one node per zone for rolling updates. The total is 7 x 3 = 21 nodes.

**Worst case check:** One zone is lost, and one node is out in each remaining zone. Then 12 nodes carry 208 Gbps, which is 17.3 Gbps each, or 43% of the tested limit.

**Flow memory:** 10 million flows / 12 nodes = 833,000 flows per node. At 128 bytes each, this takes about 107 MB. Memory does not set the node count. Bandwidth does.

**Lookup tables:** Each pool gets about 100 slots per member. For 10,000 members this is 1 million slots. With an 8-byte slot (current and previous backend) it takes 8 MB per node.

**Health probes:** If all 21 nodes probed all 10,000 backends every 2 seconds, that would be 105,000 probes per second. With three probers per backend it is 15,000 per second. The second plan stays the same when the balancer fleet grows.

## **API:**

**Control API (operators and the compute control plane):**

```
PUT  /v1/vips/{vip}                      {ports, protocol, pool_id, limits, idle_timeout_s}
PUT  /v1/pools/{pool}                    {health_check, drain_timeout_s, zone_policy}
PUT  /v1/pools/{pool}/members/{id}       {host_ip, vm_ip, port, zone, weight}
POST /v1/pools/{pool}/members/{id}:drain
GET  /v1/pools/{pool}/health             -> state, reason and last change for each member
GET  /v1/operations/{op_id}              -> share of nodes that run the new version
```

- Every write carries an idempotency key, so a retry cannot apply a change twice.
- Every update carries an `If-Match` version, so two operators cannot silently overwrite each other.
- A write returns an operation ID, because the change is live only after the nodes have loaded it.

**Node API (control plane to balancer nodes):**

```
WatchConfig(node_id, last_version) -> stream of {version, checksum, delta or full snapshot}
AckConfig(node_id, version, status)
```

**Data path interface:** The clients see only the VIP and the port. They need no library.

## **Data model:**

| Record | Fields | Where it lives |
|---|---|---|
| Vip | address, ports, protocol, pool, tenant, rate limits | config store |
| Pool | health check policy, drain timeout, zone policy, version | config store |
| Member | host IP, VM IP, port, zone, weight, desired state (active, draining, removed) | config store |
| Health | member, observed state, reason, time of last change | health service, in memory with a replicated copy |
| Slot table | slot -> current member, previous member, time of change | built by the control plane, held by every node |
| Flow entry | 5-tuple -> member, last seen | local memory of one node |

**Why desired state and health are separate:** An operator's intent is durable and needs strong consistency. Health changes often and can be measured again. Mixing them would let a probe storm overload the store that holds the intent.

**Config store:** I use a small store with five replicas over three zones and Raft consensus. It holds about 10,000 members at 200 bytes each, so the full snapshot is near 2 MB.

## **Architecture:**

```
                 clients
                    |
          +---------+---------+
          | edge / region     |   every router knows the VIP (BGP)
          | routers, ECMP     |   and hashes each flow to one node
          +--+------+------+--+
             |      |      |
        zone 1   zone 2   zone 3
        7 nodes  7 nodes  7 nodes      layer 4 balancer fleet
             \      |      /           hash -> slot -> backend
              \     |     /            IP-in-IP tunnel
           +---+----+----+---+
           | host agent      |  unwraps, rewrites VIP -> VM address
           | backend VM      |  replies DIRECTLY to the client
           +-----------------+

  control plane (never on the packet path)
  API -> config store (Raft) -> table builder -> versioned snapshots -> nodes, agents
                                    ^
  health probers (3 per backend, in different zones) + host agent signals
```

**Packet path, step by step:**

1. Each balancer node announces the VIP to its routers over BGP.
2. A router hashes the 5-tuple of the packet and picks one node.
3. The node looks in its flow table. If it finds an entry, it uses that backend.
4. If it finds none, it hashes the 5-tuple to a slot and reads the backend for that slot.
5. The node wraps the packet in an outer IP header that is addressed to the backend's host, and it sends the packet.
6. The host agent removes the outer header and rewrites the VIP to the VM's own address.
7. The VM answers. The host agent rewrites the source address back to the VIP and sends the reply straight to the client. This is called direct server return.

**Backend discovery:** The compute control plane already knows when a VM starts or stops, so it registers and drains members through the API. A new member receives traffic only after three steps: the host agent confirms its rule, the probes pass, and the new table is published.

**Packet size:** The outer header adds 20 bytes. I raise the MTU inside the data center, or lower the TCP segment size at setup, so full packets do not fragment.

**Public prior art:** Microsoft's Ananta paper (SIGCOMM 2013) describes a design of this shape with router ECMP, software multiplexers, host agents and direct replies. Google's Maglev paper (NSDI 2016) describes the slot table hashing. An Azure Compute interviewer may know both, so read them before the round.

## **Deep dives:**

### 1. Spreading load

**The slot table:** Each pool has a table whose size is a prime number near 100 times the member count. Every member has its own order of preferred slots, and the members take turns claiming slots. A member with double weight takes two turns.

I ran a small version with 100 equal members and 10,007 slots.

- Each member owned 100 or 101 slots, so the spread was nearly even.
- Removing one member changed about 2.7% of the slots on average. The exact share depends on the hash functions, and a second run gave 2.6%. The removed member's own share was 1.0%, and the other 1.7% moved between healthy members.

That extra 1.7% matters, because an open flow in one of those slots would go to the wrong backend. Dive 2 covers the fix.

**When flows are uneven:** Hashing spreads flow counts, and it does not see cost. Host agents report CPU load, and the control plane lowers the weight of a hot member. I change a weight by at most 10% every 30 seconds, because fast reactions make load swing back and forth.

**Why nodes do not pick the least-loaded backend:** Such a choice depends on the moment it was made, so no other node could compute it again. The layer 7 tier can use it, because that tier owns its connections.

**Very large flows:** One flow always uses one node. A single 10 Gbps flow takes half of a node's planned load, so I cap the bandwidth per flow.

### 2. Keeping connections when the fleet changes

This is the core of the question. A flow survives when its packets keep reaching the same backend. Two separate mappings can change.

- **Router to node:** This mapping changes when a balancer node joins or leaves.
- **Node to backend:** This mapping changes when the pool changes.

**Layer A, the same table everywhere:** All nodes hold the same slot table. If a flow moves to another node, that node usually computes the same backend.

**Layer B, local flow entries:** A node remembers the backend of each flow it carries. A pool change then does not move the flows that stay on that node.

**Layer C, resilient hashing on the routers:** Simple modulo hashing moves almost everything. Going from 21 to 20 nodes keeps only 1 flow in 21 in place. Resilient hashing uses fixed buckets and moves only the buckets of the lost node.

**What still breaks:** A flow breaks when its node changes after its slot has changed. Suppose all 10 million flows use one pool of 100 members. One member died a moment ago, and then one of the 21 nodes dies.

| Router hashing | Flows that move | Moved flows in a changed slot (1.7%) |
|---|---|---|
| Modulo | about 9.5 million | about 162,000 broken |
| Resilient | about 476,000 | about 8,100 broken |

If the member was drained and is still alive, its own 1.0% of slots also changed. The share at risk is then 2.7%, and layer D matters even more.

**Layer D, the previous owner:** Each slot also stores its previous backend. The node puts that address in the outer header. If a backend's host agent gets a packet that is not a SYN, and it does not know the flow, it forwards the packet to the previous owner. This saves most of the remaining flows without any shared flow state.

**Dead hosts:** When a host is confirmed dead, the table builder clears it from the previous-owner field. Otherwise the agents would forward packets to a machine that cannot answer.

**Limits of layer D:** It remembers one previous owner. If a slot changes twice while an old flow is still open, that flow can break. I group changes for a pool into batches to make this rare. The rule also relies on the TCP SYN flag, so it does not work for plain UDP. UDP flows depend on layers A to C.

**Alternative:** Nodes could copy flow state to each other. At 500,000 new flows per second, each flow costs at least one more message and a wait. I would do this only for a tenant that cannot accept any reset.

### 3. What each event does to connections

| Event | Existing connections | New connections |
|---|---|---|
| Backend process fails its probe, host is alive | They continue until they end, because the VM may still be serving them | They go to other backends after about 8 seconds |
| Backend host is dead | They are lost. Nodes delete the flow entries, the next packet reaches a live backend, and that backend sends a reset, so the client learns quickly | They go to other backends |
| Pool grows | They stay in place | The new member starts at 10% weight and reaches full weight in 2 minutes |
| Pool shrinks on purpose | They stay for the drain time, 10 minutes by default, and are then reset | They stop going to the member at once |
| Weight or probe policy changes | They stay in place | They follow the new table |
| VIP is deleted | They are closed after a grace period | They are refused |
| Balancer node crashes | Most continue through another node after a short loss of packets | The same |
| Balancer node is removed on purpose | The node withdraws its route and keeps forwarding for 30 seconds | They go to other nodes |

### 4. Health checks

**Active probes:** Three probers in different zones check each backend every 2 seconds with a 1-second timeout. The probe uses the same path and port as real traffic. An HTTP probe tests more than a TCP handshake does.

**Decision rule:** A prober marks a backend down after 3 failures in a row. The backend is down when 2 of the 3 probers agree. It returns after 5 successes in a row. The larger number for recovery stops a weak backend from flapping.

**Detection time:** A failure waits up to 2 seconds for the first probe. The third probe comes 4 seconds later and can take 1 second to time out. The table update takes about 1 more second. The total is about 8 seconds in the worst case.

**Passive signals:** Replies skip the balancer, so a node cannot see failed responses. The host agent can. It reports SYN packets with no answer and a rise in resets. A sudden rise triggers an early probe.

**Too many failures:** If more than half of a pool looks unhealthy, the probe itself may be wrong. I then stop removing members and send traffic to all of them, except hosts that are known to be dead. I also raise an alert.

### 5. Failure of a balancer node or a zone

- Routers and nodes exchange a fast liveness message (BFD) every 100 ms. After 3 misses the router drops the node, which takes about 300 ms.
- During that time about 1 in 21 flows loses packets. TCP sends them again.
- A node also checks itself. It withdraws its route if its forwarding loop stalls or if its configuration fails the checksum.
- A guard limits automatic withdrawal, so a bad health rule cannot remove the whole fleet. At least two thirds of the nodes stay in service, which still allows for the loss of one zone.
- When a zone dies, the routers in the other zones still announce the VIP. The remaining 14 nodes carry the peak at about 15 Gbps each.

### 6. Growing the fleet

- I add a node when packet rate, bandwidth, CPU or flow count passes 50% of the tested limit for 5 minutes.
- A new node loads the full table, checks its version, and only then announces the VIP.
- Growth takes minutes, and a spike takes seconds. The spare capacity must therefore absorb the spike by itself.
- Routers support a limited number of next hops, often 64 or more depending on the model. Before we reach that limit, I split the VIPs over several independent clusters. This also limits the damage of one bad cluster.

### 7. Configuration rollout

1. The API writes the change to the config store with a new version number.
2. The table builder computes the slot table once, so every node receives identical bytes.
3. Nodes receive a delta, check the checksum, build the new table beside the old one, and swap one pointer.
4. Each node reports its version. The target is 99% of nodes within 2 seconds.
5. Policy changes go to one node first, then to one zone, then to the region. Health changes skip the slow stages, because they are urgent.

For a short time the nodes disagree on the version. That is acceptable, because the previous-owner rule covers a flow that sees two versions.

### 8. Overload protection

- **Per VIP:** Each VIP has a limit on packets per second and on new connections per second. The node drops excess packets early, before the table lookup.
- **SYN floods:** 10 million SYN packets per second at 84 bytes on the wire is 6.7 Gbps, so bandwidth is not the problem. The flow table is. A node keeps one-packet flows in a small separate table, and moves a flow to the main table after its second packet.
- **Full flow table:** The node falls back to the slot table without adding an entry. It keeps forwarding, and it loses only layer B for those flows.
- **Backends:** Each backend has a connection cap and a short bounded queue. It rejects extra work early, because a long queue only produces answers that arrive after the client has given up.
- **Retries:** The layer 4 tier never retries. The layer 7 tier retries only requests that are safe to repeat, and only within a budget of 10% of traffic. Load then grows to at most 1.1 times. Three attempts at each of three layers could grow it to 27 times.

### 9. The optional layer 7 tier

HTTP routing and TLS termination need a proxy that ends the client connection. I run that proxy as a normal pool behind the layer 4 fleet.

- **CPU:** I assume 20% of new connections need a full TLS handshake, which is 100,000 per second. At an assumed 2,000 handshakes per core per second, this takes 50 cores before any other work.
- **Memory:** Each proxied client also needs a backend connection. At an assumed 30 KB per pair, 10 million connections take 300 GB across the tier.
- **Benefit:** The proxy sees each request, so it can pick two backends at random and use the less busy one. It also sees response codes, so passive health checks work well.
- **Cost:** Replies now pass through the proxy, so this tier must carry the 2 Tbps of outbound traffic.

## **Trade-offs:**

| Decision | Choice | Gain | Price | When I would change it |
|---|---|---|---|---|
| Layer | Layer 4 core | Cheap, fast, works for any protocol | No view of requests | HTTP routing is a requirement |
| Reply path | Direct from the backend | Keeps 2 Tbps off the fleet | Needs a host agent, and the balancer cannot see replies | We do not control the hosts |
| Backend choice | Weighted consistent hash | Any node can compute it again | Weak for uneven flows | Requests differ greatly in cost |
| Flow state | Local table plus previous owner | No copying between nodes | A few flows can still break | A tenant cannot accept resets |
| Health checks | Shared probers | Probe load does not grow with the fleet | One more service, and news arrives later | The fleet is small, so nodes can probe directly |
| Zones | Spread over all zones | Even load, simple failover | Traffic between zones adds latency and cost | Cost matters more, so prefer the local zone and spill over |
| Node role | All nodes active | Every node does useful work | Needs consistent hashing | The load is tiny, so an active and standby pair is enough |

**If we do not control the routers:** DNS can spread clients over several addresses, and each address can belong to an active and standby pair. Failover is then slower, because clients cache DNS answers.

## **Failure modes and monitoring:**

| Failure | What users see | How the system responds |
|---|---|---|
| Balancer node crash | About 300 ms of lost packets for 1 in 21 flows | Routers drop the node, and other nodes compute the same backend |
| Zone loss | Loss of the backends in that zone | Two zones carry the peak, and probes remove the dead members |
| Control plane down | Nothing at first | Nodes keep the last good table. New members cannot join, and dead hosts cannot be removed. |
| Health service down | Nothing at first | Nodes freeze the last health state, and host agent signals still raise alerts |
| Bad configuration | One canary node misbehaves | The rollout stops, and the node returns to the earlier version |
| Backend is slow but passes probes | Slow replies for a share of flows | Host agent load reports lower its weight |
| Mass probe failure | Little change | The half-pool rule keeps traffic flowing |

**Metrics:**

- **Traffic:** packets, bits, new flows and open flows, per node and per VIP
- **Errors:** dropped packets by reason, SYN packets without an answer, resets, and packets sent to a previous owner
- **Balance:** the busiest member's load divided by the pool average
- **Control:** configuration age per node, share of nodes on the latest version, and health changes per minute
- **Latency:** time added by a node, plus connect time from test clients outside the region

**Alerts:** I page when test clients fail to connect from two places, when a node's configuration is more than 60 seconds behind, or when the drop rate passes 0.1% for 5 minutes. I also page when the remaining capacity cannot survive the loss of a zone.

**Error budget:** 99.99% over 30 days allows 4.3 minutes of downtime. A bad global rollout could use all of that at once, so staged rollout matters more than fast crash recovery.

## **Follow-ups:**

**1. Why is ECMP alone not enough?** ECMP only picks a node. When the node set changes, the router sends many flows to nodes that have never seen them. Those nodes must find the same backend. That takes an identical slot table, and it takes the previous owner when the pool has changed too.

**2. What if every backend fails its check at once?** The likely cause is the probe, a shared dependency or the network. I stop removing members once half of the pool looks unhealthy. Sending traffic to a doubtful backend is better than refusing all of it.

**3. What if the control plane is down for an hour?** Forwarding continues on the last good table. The probers may still work, but no new table can be published. Host agents therefore keep a small local rule: the agent refuses new connections for a dead VM, so clients fail fast and try again. If a whole host dies during the outage, new flows that hash to it fail until the control plane returns. New backends wait. This is why I keep spare backend capacity.

**4. How do you isolate tenants?** Each VIP has packet and connection limits. Large tenants get their own cluster. For the others, I place each VIP on a small subset of clusters, so two tenants rarely share all of them.

**5. How do you upgrade the nodes?** I take out one node per zone at a time. The node withdraws its route, forwards for 30 more seconds, upgrades, loads the table and rejoins. The node count already includes this spare node.

**6. What if a new backend stays idle?** The balancer cannot move an open TCP connection. I ask the servers to close connections after a maximum age with some random spread, so that clients reconnect over time. HTTP/2 has a GOAWAY message for this purpose.

**7. How do you add HTTP routing?** I add the layer 7 pool from dive 9 behind the same VIPs. The layer 4 fleet does not change.

**8. How do you test the claims?** I open many long connections with checksummed data and then cause one failure at a time.

- I kill a node, a zone and the control plane in separate tests.
- I kill a node just after a pool change, because that pair is the hard case.
- I compare the count of broken flows with the estimate in dive 2.

**9. How does the global variant work?** A DNS or anycast layer sends each user to a healthy nearby region. Each region runs this design by itself, so a regional fault stays inside its region.

## **What a strong answer shows at each level:**

The report gives no level, so this ladder is coaching advice from this bank.

- **SWE II:** The candidate asks about layer 4 or layer 7, describes the full path, and covers health checks with thresholds. The candidate removes the single point of failure in the balancer itself.
- **Senior:** The candidate sizes the fleet with arithmetic and includes the loss of a zone. The candidate separates the control plane from the data path, and explains what each event does to old and new connections without being asked.
- **Principal:** The candidate explains why ECMP alone breaks sessions and estimates how many flows break. The candidate names the limits of each fix, plans for bad configuration as the largest risk, and says when a simpler design is enough.

**Common mistakes:**

- The candidate draws one balancer box and never says what happens when it fails.
- The candidate promises that no connection is ever lost.
- The candidate lets every node probe every backend at large scale.
- The candidate reads backend state from a database for each packet.
