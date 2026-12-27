# s115: Load balancer for a compute layer

**Kind:** system-design | **Topic:** ML system design | **Roles:** Software Engineer (Azure Compute) | **Level:** untagged | **Round:** onsite round 1 | **Difficulty:** untagged | **Reported frequency:** untagged. The trend guide counts 1 report from May to October 2026 | **Reported month:** Oct 2026, for an interview held between July and September 2026 | **Mentions:** 1

**Source:** a reported Microsoft interview (Oct 2026). The candidate gave only a one-line prompt. The source then expanded it into the task list below.

**Round format:** In a reply, the candidate said that a design round was a spoken discussion and that nobody drew a diagram. The interviewer was a vice president with a strong technical background. The reply does not say which design round it was, so it may be this one or the phone screen. The same loop used a control plane design (s114) in the phone screen.

## Problem

Design the load balancing system that sits in front of a compute layer. The system must keep scaling when traffic is heavy, and it must keep working when parts of it fail.

Begin with questions. Find out what kind of traffic arrives, how its connections behave, and how much capacity is needed. Then cover these points.

1. Trace the whole path of the traffic, from a client to a compute node.
2. Explain how the balancer finds its backends, how it spreads load over them, and how it checks their health.
3. Explain how the fleet of balancer nodes grows, and how service goes on after one of those nodes dies.
4. Explain what happens to open connections and to new connections in three cases: a backend fails, the pool grows or shrinks, and the configuration changes.
5. Explain how the system protects itself from overload, what you monitor, and which trade-offs matter most.

## Examples

The source gives no example. The trace below was constructed for this bank, and it shows the behavior that point 4 asks about.

A pool has backends A, B and C. Flow 1 is open on A, and flow 2 is open on B.

| Event | Open flow 1 (on A) | Open flow 2 (on B) | New flows |
|---|---|---|---|
| D joins the pool | stays on A | stays on B | go to A, B, C or D |
| One balancer node dies | stays on A, through another node | stays on B, through another node | go through the remaining balancer nodes |
| An operator drains A | stays on A until it ends or the drain timer expires | stays on B | go to B, C or D |
| The machine under B loses power | ends when the drain finishes | is lost, and the client must reconnect | go to C or D after detection |

## Constraints

- The report does not say whether the balancer works at layer 4 or at layer 7.
- The report gives no request rate, bandwidth or latency target. You must state your own numbers and defend them.
- The two stated goals are scale under heavy load and fault tolerance.

## Variants

The source shows no variants. These practice variants were added for this bank.

1. **Layer 7:** The service needs HTTP path routing and TLS termination.
2. **Internal only:** Both the clients and the backends are virtual machines inside one region.
3. **Global:** Users connect from several continents, and a whole region can fail.
4. **Long-lived connections:** Most clients hold one connection open for hours.

## Follow-ups

The source shows no follow-ups. These practice follow-ups were added for this bank, and answer.md answers them.

1. Why is ECMP alone not enough to keep TCP sessions alive when a balancer node leaves?
2. What happens if every backend fails its health check at the same moment?
3. What happens if the control plane is down for an hour?
4. How do you stop one tenant from hurting the others?
5. How do you roll out new balancer software with no visible outage?
6. A new backend joins, but it stays idle because the clients hold long connections. What do you do?
7. How would you change the design to add HTTP routing?
8. How would you test the fault tolerance claims?

## Assumptions

Each open point is settled here with a stated choice.

- **Layer:** The core is a regional layer 4 balancer for TCP and UDP. An optional layer 7 proxy tier sits behind it.
- **Load:** The design targets 200 Gbps of inbound traffic, 500,000 new connections per second, and 10 million open flows at peak.
- **Packets:** The average inbound packet is 500 bytes. Outbound traffic is 10 times the inbound traffic.
- **Backends:** The region has 10,000 backends in 1,000 pools across three zones. The largest pool has 1,000 members.
- **Latency:** The balancer may add at most 0.5 ms at the 99th percentile.
- **Availability:** The target is 99.99% per month, and the design must survive the loss of one full zone at peak.
- **Connection guarantee:** Planned changes should not break open connections. A balancer node crash should break very few. A dead backend loses its own connections.
- **Network control:** We own the routers and the host agents, as a cloud provider does. The trade-off section covers the case where we do not.
- **Out of scope:** Outbound address translation for virtual machines and the autoscaler for the backends are separate systems.
