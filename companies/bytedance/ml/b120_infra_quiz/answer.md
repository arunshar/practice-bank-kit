# b120 answer bank: Kubernetes networking, DNS and HTTP

**How to answer:** Give the one-breath answer first, and then stop. Add the mechanism only when the interviewer asks for more. Go layer by layer, from the name to the network, the connection, the proxy, the Service and the pod. This order keeps an English answer short and easy to follow.

**The example cluster:** The practice values from `question.md` appear throughout. The Service `web` has ClusterIP `10.96.40.7`, port 80, targetPort 8080 and nodePort 30080. Three ready pods sit behind it, one on each of three nodes.

**The base idea:** Most questions here are about one of three things. A name or address points to something else, a cache holds an old answer, or a queue makes one item wait for another.

## 1. Service IP, ClusterIP and NodePort

**One breath:** Pods come and go, so a Service gives clients one stable address. ClusterIP is the default type, and its virtual address works only inside the cluster network. NodePort keeps that ClusterIP and also opens one port on the nodes, so a client that can reach a node can reach the Service.

**Three addresses:**

| Address | Example | Who owns it | How long it lasts |
|---|---|---|---|
| Pod IP | `10.244.1.5` | One pod's network namespace | As long as that pod |
| ClusterIP | `10.96.40.7` | No machine, only a rule in the data plane | As long as the Service |
| Node IP | `10.0.1.11` | A real or virtual machine | As long as the node |

**Path of a ClusterIP request:**

1. A client pod resolves `web.default.svc.cluster.local` through the cluster DNS and gets `10.96.40.7`.
2. It sends a TCP SYN to `10.96.40.7:80`.
3. Rules on the client's own node pick a ready endpoint. They rewrite the destination to a pod, such as `10.244.2.9:8080`. This rewrite is called DNAT.
4. The pod network (the CNI plugin) carries the packet to the node that hosts the pod.
5. Connection tracking remembers the choice, so later packets of this connection go to the same pod. It also restores the Service address on the replies.

**Control path:** The EndpointSlice controller watches the pods that match the selector and records which ones are ready. kube-proxy on each node watches Services and EndpointSlices and writes the rules. The API server is therefore part of the setup, and it never carries the requests.

**Path of a NodePort request:** The client connects to `10.0.1.11:30080`. The node rewrites the destination to a pod, which may be on another node. The usual port range is 30000 to 32767. Routes and firewalls must still allow the client to reach the node on that port. A `LoadBalancer` Service normally builds on this by placing an external load balancer in front, although some load balancers send traffic straight to pods.

**Math:** In iptables mode, the rules are tried in order. With $n$ endpoints, rule $i$ matches with probability $1/(n-i+1)$. Every endpoint then gets an equal share:

$$
P(\text{endpoint } i) = \left(\prod_{j=1}^{i-1} \frac{n-j}{n-j+1}\right)\cdot\frac{1}{n-i+1} = \frac{1}{n}
$$

With three pods, the rules use $1/3$, then $1/2$, then $1$. The choice is made once per connection and not once per request.

**Intuition:** A ClusterIP is like a company's main phone number. No desk owns that number. The switchboard sends each call to a free person, and the call stays with that person until it ends.

**Next follow-up:** Why does ping to a ClusterIP often fail while the Service works?

**Answer:** In iptables mode, the rules match only the Service's protocol and port, such as TCP 80. An ICMP ping matches no rule, and no machine owns the address, so nothing replies. In IPVS mode the address is bound to a dummy interface, so ping can succeed. I test a Service with `curl` or `nc` on its port.

**Next follow-up:** What does `externalTrafficPolicy: Local` change?

**Answer:** With the default `Cluster`, any node accepts the traffic and may forward it to a pod on another node. The node usually replaces the source address, so the pod loses the client IP. With `Local`, a node sends traffic only to its own pods and keeps the client IP. Traffic to a node without a ready pod is dropped, so the load balancer must health check the nodes. Load can also become uneven. If the load balancer splits traffic equally over $M$ nodes and node $i$ has $m_i$ pods, each pod there gets

$$
\text{share} = \frac{1}{M \, m_i}
$$

**Next follow-up:** What is a headless Service?

**Answer:** It sets `clusterIP: None`. DNS then returns the pod addresses directly, and the client chooses among them. StatefulSets use this to give each pod a stable name.

## 2. Nodes and pods

**One breath:** A node is a machine that supplies CPU, memory, storage and network. A pod is the smallest unit that Kubernetes schedules, and it holds one or more containers that run together. One node can run many pods, but one pod always lives on exactly one node.

**What each one owns:**

- **Node:** It runs the kubelet, a container runtime, and usually kube-proxy and a CNI agent. It has a node IP and a fixed capacity.
- **Pod:** Its containers share one IP address and one port space, so they reach each other on `localhost`. They can share declared volumes. Each container still has its own root filesystem, and process namespaces are separate by default.

**Placement:** The scheduler weighs resource requests, affinity, taints and tolerations, and topology rules. The kubelet on the chosen node then runs the pod.

**Math:** The scheduler counts resource requests, not live usage. For equal pods, the number that fit on a node is

$$
k = \min\left(\left\lfloor\frac{C_{\text{alloc}}}{c_{\text{req}}}\right\rfloor,\ \left\lfloor\frac{M_{\text{alloc}}}{m_{\text{req}}}\right\rfloor,\ P_{\max}\right)
$$

Take a node with 15.5 allocatable cores and 60 GiB, pods that request 1 core and 2 GiB, and the common limit of 110 pods. The answer is $\min(15, 30, 110) = 15$. To survive the loss of one of $N$ equal nodes, keep the total at or below $(N-1)k$ pods.

**Who recovers what:**

| Failure | Who acts | Result |
|---|---|---|
| A container crashes | The kubelet on that node | The container restarts in the same pod, with a growing back-off delay |
| A pod is deleted or evicted | A ReplicaSet (through a Deployment) or a StatefulSet | A new pod object appears, usually with a new IP |
| A node is lost | The node controller, then the workload controllers | Pods are evicted, and replacements start on other nodes |
| A standalone pod is lost | Nobody | The pod is gone |

**Intuition:** A node is a building and a pod is an apartment. The rooms of one apartment cannot be in two buildings. When a building closes, the tenant gets a new apartment with a new address, and the old apartment does not move.

**Next follow-up:** How long does replacement take after a node dies?

**Answer:** The control plane marks the node unhealthy after a grace period, which is about 40 to 50 seconds by default. Pods then tolerate the bad node for 300 seconds by default before eviction. The total is

$$
T \approx T_{\text{grace}} + T_{\text{toleration}} + T_{\text{schedule}} + T_{\text{start}}
$$

This is close to six minutes with default values. Traffic recovers much sooner, because the pods on the dead node are marked not ready and leave the EndpointSlices. For faster replacement, I shorten the toleration and keep spare replicas on other nodes.

**Next follow-up:** Why might a StatefulSet pod not come back?

**Answer:** Kubernetes cannot tell a dead node from a node that is cut off. A second pod with the same identity could corrupt data, so the StatefulSet waits until the old pod is confirmed gone. An operator can confirm that the node is down and then remove the pod by force. The volume must also detach and attach to the new node.

**Next follow-up:** How do the probes differ?

**Answer:** A failed readiness probe removes the pod from Service traffic and does not restart it. A failed liveness probe restarts the container. A startup probe holds the other two back until a slow application has started.

## 3. Path of a browser request into a private cluster

**One breath:** The browser resolves the name to an entry point that it can reach, opens a connection and completes TLS. The load balancer passes the traffic to an ingress proxy. The proxy matches host and path and forwards the request to a ready pod. The response returns through the same proxies.

```text
browser -> DNS caches and resolver -> load balancer -> ingress proxy -> pod
           (name to address)          (L4 or L7)       (host + path)   (port 8080)
```

**Step by step:**

1. **Name:** The browser checks its own cache, then the OS cache, then asks a recursive resolver. Split-horizon DNS can give `10.20.0.5` inside the company and no answer outside.
2. **Reachability:** The machine needs a route to `10.20.0.5`, and every firewall on the way must allow it. A DNS answer proves nothing about this.
3. **Connection:** HTTP/1.1 and HTTP/2 use a TCP handshake. HTTP/3 uses QUIC over UDP.
4. **TLS:** The browser sends the host name in SNI, checks the certificate and agrees on keys. ALPN picks the HTTP version. I assume that TLS ends at the ingress proxy. It can also end at the load balancer, or continue to the pod.
5. **Ingress:** The proxy matches the `Host` header and the path. It adds headers such as `X-Forwarded-For` and picks a backend from its pool.
6. **Pod:** The application checks the login, does its work and answers.
7. **Response:** The pod answers the proxy on the proxy's own connection. The proxy then answers the browser on the browser's connection.

**What to check at each hop:** I check routes, firewalls, security groups, NetworkPolicy, login rules, connection pools and timeouts.

**Internet browser against company browser:** The company browser reaches the private load balancer through the office network, a VPN or an access proxy. The public browser usually gets no DNS answer, and it has no route even if it learns the address. A ClusterIP is one step further away. It is a virtual address with meaning only in the cluster's data plane, so routers on the Internet have no path to it.

**Math:** Let $R$ be the round trip time. On a fresh connection with TLS 1.3, and without DNS time, the first response byte arrives after about

$$
T_{\text{TCP+TLS 1.3}} \approx \underbrace{R}_{\text{TCP}} + \underbrace{R}_{\text{TLS}} + \underbrace{R}_{\text{request}} + T_{\text{server}} = 3R + T_{\text{server}}
$$

QUIC joins the first two steps, so HTTP/3 needs about $2R + T_{\text{server}}$. With $R = 80$ ms, this is 240 ms against 160 ms before server time. A reused connection needs only $R + T_{\text{server}}$, so connection reuse matters more than the version.

**Intuition:** The load balancer is the front gate, the ingress proxy is the reception desk, and the pod is the person you came to see. The ClusterIP is an internal extension that an outside phone cannot dial.

**Next follow-up:** Does all ingress traffic pass through a ClusterIP?

**Answer:** No. Many ingress controllers read the EndpointSlices and connect straight to pod addresses. They do this to control balancing, retries and sticky sessions. Others send to the Service address. The `Ingress` object itself only holds configuration, and a controller's proxy carries the traffic.

**Next follow-up:** The name resolves but the page hangs. What do you check?

**Answer:** A hang suggests dropped packets, and an instant refusal suggests that no process listens on the port. I test the port with `nc -vz`, TLS with `openssl s_client -connect host:443 -servername host`, and HTTP with `curl -v`. This finds the first failing layer. Then I check the route, the VPN, the security group and the NetworkPolicy at that layer.

## 4. DNS TTL and negative TTL

**One breath:** The normal TTL says how long a cache may reuse a successful answer. The negative TTL says how long a cache may remember that the answer does not exist. The negative value comes from the zone's SOA record. A lookup made just before you create a record can therefore hide the new record for a while.

**Two kinds of negative answer:**

- **NXDOMAIN:** The name does not exist at all, so the result covers every record type for that name.
- **NODATA:** The name exists but has no record of the requested type. The response code is NOERROR, the answer section is empty, and the cached result covers only that name and type. A name with an A record and no AAAA record is the common case.

**Math:** The standard rule (RFC 2308) for the negative lifetime is

$$
T_{\text{neg}} = \min\left(\text{TTL}_{\text{SOA}},\ \text{MINIMUM}_{\text{SOA}}\right)
$$

In the practice zone this is $\min(3600, 900) = 900$ seconds. A resolver may cap it lower. A negative response without an SOA record gives no lifetime, so it should not be cached under this rule.

For a cached name with lookups arriving at random at rate $\lambda$, the share of lookups served from the cache is

$$
h = \frac{\lambda T}{1 + \lambda T}
$$

At one lookup per second, $T = 300$ s gives $h \approx 99.7\%$ and $T = 5$ s gives $h \approx 83\%$. A short TTL makes changes fast and sends more load to the DNS servers.

**Why a new record fails for some clients:** A client asked for the name at 10:00, before the record existed. Its resolver stored NXDOMAIN for 900 seconds. The record was created at 10:01, but this resolver does not ask again until 10:15. A client behind another resolver, which never asked early, sees the record at once. Slow copying to secondary name servers and local caches can add more delay.

**Intuition:** A normal TTL is a phone number written on a sticky note. A negative TTL is a note that says "this person has no phone". The second note stays wrong after the person buys a phone, until you throw the note away.

**Diagnosis:** I ask the authoritative server first with `dig @ns1.corp.example app.corp.example`. Then I ask the client's resolver. If only the second one says NXDOMAIN, I read the remaining TTL on the SOA record in its authority section. That number is the longest time left in that cache. I can flush a cache that I own, and otherwise I wait.

**Next follow-up:** You must move a record to a new address. When do you lower the TTL?

**Answer:** Lower it before the move, by at least the old TTL. If the old TTL is 3600 s, I set it to 60 s and wait at least 3600 s, so every cached copy has the short value. Then I change the address and keep the old target alive until traffic to it stops. Some clients ignore the TTL or keep open connections, so I watch the old target's traffic.

**Next follow-up:** How does negative caching show up inside Kubernetes?

**Answer:** Pods usually have a search list and `ndots:5`. A name with fewer than five dots is tried with each search suffix first. For `api.example.com`, three cluster suffixes fail before the real name is tried. With A and AAAA lookups, this makes $(3+1)\times 2 = 8$ queries, and six of them return NXDOMAIN. Negative caching makes these cheap. A trailing dot or a lower `ndots` avoids them.

## 5. gRPC compared with JSON over HTTP

**One breath:** They are not at the same layer. gRPC is a remote procedure call framework that runs on top of HTTP/2. The fair comparison is gRPC against JSON APIs over HTTP. I choose gRPC for typed internal calls and streaming, and JSON for public APIs and browsers.

| Point | gRPC | JSON API over HTTP |
|---|---|---|
| Contract | A `.proto` file with generated client and server code | OpenAPI or a contract kept by hand |
| Encoding | Usually Protocol Buffers, a binary format | Usually JSON text |
| Streaming | Unary, client, server and two-way streaming | Mostly request and response, with SSE or WebSocket for streams |
| Errors | A gRPC status code, sent in trailers | An HTTP status code with an error body |
| Browser | Needs gRPC-Web or a gateway | Works natively |
| Observability | Needs the schema and gRPC-aware tools | Easy to read with `curl` and access logs |
| Caching | No standard HTTP caching, because calls are POST | GET responses can use HTTP caches |
| Best fit | Internal services under one team's control | Public APIs, partners and browsers |

**On the wire:** A call is an HTTP/2 POST to `/package.Service/Method`. Each message has a 5-byte prefix, which is one compression flag and a 4-byte length. The final result arrives in the `grpc-status` trailer.

**Math:** Protocol Buffers sends a field number and not a field name. The tag of a field is

$$
\text{tag} = (\text{field number} \ll 3)\ |\ \text{wire type}
$$

For field 1 with the integer 150, the bytes are `08 96 01`, which is 3 bytes. The JSON text `{"id":150}` takes 10 bytes. The saving is large for numbers and small names. It almost disappears when the payload is mostly long strings, and compression narrows it further.

**Intuition:** gRPC is like calling a function whose form both sides agreed on in advance. JSON is like sending a letter that anyone can read, with each label written out every time.

**Next follow-up:** Why does one gRPC client send all calls to a single pod behind a ClusterIP?

**Answer:** A ClusterIP balances connections, and gRPC keeps one long-lived HTTP/2 connection with many calls on it. The first connection picks one pod, and every call then follows it. New pods get no traffic from this client. I fix it with a proxy that balances each request, or with a headless Service and client-side round robin. A maximum connection age on the server also spreads the load again over time.

**Next follow-up:** Your dashboard shows only HTTP 200, but users see gRPC errors. Why?

**Answer:** A gRPC error normally still has HTTP status 200, and the real result is in the trailer. I must chart `grpc-status`. The codes I look for first are `UNAVAILABLE` (14), `DEADLINE_EXCEEDED` (4) and `INTERNAL` (13).

**Next follow-up:** Is gRPC faster?

**Answer:** Often it is for many small structured messages, because encoding is cheap and connections are reused. It is not a rule, because JSON over HTTP/2 also reuses connections, and a slow database hides any difference. I would measure with the real payloads. Both need deadlines, authentication, tracing and limited retries.

## 6. HTTP/1.1, HTTP/2, HTTP/3 and head-of-line blocking

**One breath:** HTTP/1.1 handles one response at a time on each TCP connection. HTTP/2 puts many streams on one TCP connection, which removes the queue in the HTTP layer. TCP still delivers bytes in order, so one lost packet can stall every stream. HTTP/3 uses QUIC over UDP, which keeps order per stream, so a loss mostly delays only its own stream.

| Point | HTTP/1.1 | HTTP/2 | HTTP/3 |
|---|---|---|---|
| Transport | TCP | TCP | QUIC over UDP |
| Format | Text start line and headers | Binary frames | Binary frames on QUIC streams |
| Parallel work | Several connections, about six per host in browsers | Many streams on one connection | Many streams on one connection |
| Header compression | None | HPACK | QPACK |
| TLS | Optional and separate | Browsers require it | Built in, TLS 1.3 |
| HTTP-layer blocking | Yes | No | No |
| Transport-layer blocking | Yes, within each connection | Yes, across all streams | Mostly within one stream |
| Change of network | New connection | New connection | Can move with a connection ID |

**Two kinds of blocking:**

- **HTTP layer:** In HTTP/1.1, pipelined responses must return in request order. A slow first response holds back the ones behind it. HTTP/2 labels each frame with a stream ID, so responses can mix and finish in any order.
- **Transport layer:** TCP hands the application one ordered byte stream. If segment 5 is lost, segments 6 to 20 wait in the kernel, even when they belong to other streams. HTTP/2 cannot see or avoid this wait.

**Math:** Let each packet be lost with probability $p$, independently. Suppose $N$ packets are shared evenly by $k$ streams. The chance that a given stream is hit by at least one stall is about

$$
P_{\text{HTTP/2}} = 1-(1-p)^{N}, \qquad P_{\text{HTTP/3}} = 1-(1-p)^{N/k}
$$

With $p = 0.01$, $N = 100$ and $k = 10$, this gives 63% for HTTP/2 and 9.6% for HTTP/3. The model is simple, because real losses come in bursts, and in HTTP/2 a loss only stalls data that comes after it. The direction of the result still holds.

A single TCP connection also slows more after a loss than several do. The well-known estimate for one connection is

$$
\text{rate} \approx \frac{\text{MSS}}{R}\cdot\frac{C}{\sqrt{p}}
$$

Six HTTP/1.1 connections share the losses, so they can beat one HTTP/2 connection on a poor network.

**Intuition:** HTTP/1.1 is one checkout lane where each customer must finish first. HTTP/2 mixes everyone's items on one conveyor belt, and a jam stops the whole belt. HTTP/3 gives each customer a separate belt, and all the belts still share one power supply.

**Next follow-up:** When is HTTP/3 slower than HTTP/2?

**Answer:** It gains little on a clean network with low delay, such as inside a data center. QUIC often uses more CPU, because much of its work runs in user space. Some networks block or limit UDP, and the client then falls back to TCP. Streams also still share one congestion window.

**Next follow-up:** Can HTTP/3 streams still block each other?

**Answer:** Yes, in limited ways. All streams share congestion control and connection-level flow control. QPACK can make a stream wait for a header table update that travels on another stream. The page can also depend on one file before it uses another.

**Next follow-up:** Why did HTTP/2 need HPACK and HTTP/3 need QPACK?

**Answer:** Requests repeat large headers such as cookies, so both keep a table of headers already sent. HPACK relies on frames that arrive in one total order, and TCP gives that. QUIC gives no order between streams, so QPACK moves table updates to their own stream and lets the encoder limit the waiting.

**Next follow-up:** How does the client learn which version to use?

**Answer:** ALPN in the TLS handshake chooses between HTTP/1.1 and HTTP/2. For HTTP/3, the server advertises support in an `Alt-Svc` header or an HTTPS DNS record.

**Next follow-up:** Why is 0-RTT risky?

**Answer:** A returning client can send data in its first packet. An attacker can copy and replay that packet, so I allow it only for safe requests that can repeat without harm.

## 7. Debugging 5xx errors

**One breath:** I first measure who is affected and since when. I limit the damage early, usually with a rollback if the start matches a deploy. Then I find which hop created the status code, by matching one request ID through every log. I check the cluster state and the dependencies for that hop, fix the cause and watch the error rate and latency to prove it.

**Ordered plan:**

1. **Scope:** Split the error rate by route, zone, version, pod and status code. Fix the exact start time.
2. **Recent change:** Compare that time with deploys, configuration, certificates, scaling events and dependency changes.
3. **Limit the damage:** Roll back a suspect change, or move traffic away from a bad zone or version. This need not wait for the root cause. Save logs and events first.
4. **Find the source hop:** Take one failing request ID and compare the logs of the load balancer, the ingress and the application.
5. **Check Kubernetes:** Look at restarts, OOM kills, readiness, endpoints, ports and node health.
6. **Test the path:** Send the same request through the ingress, then to the Service, then to one pod. The first level that works shows that the fault lies above it. I also check cluster DNS, the CNI plugin, NetworkPolicy, TLS and proxy timeouts on that path.
7. **Check dependencies:** Look at the database, connection pools, slow downstream calls and retries.
8. **Fix, verify and prevent:** Send synthetic requests, watch error rate, latency and saturation for a full traffic cycle, add an alert and write down the cause.

```bash
kubectl get pods -l app=web -o wide          # restarts, readiness, node
kubectl describe pod POD                     # events, probe failures, OOMKilled
kubectl logs POD --previous                  # the log from before the crash
kubectl get endpointslices -l kubernetes.io/service-name=web
kubectl rollout history deployment/web       # what changed
kubectl rollout undo deployment/web          # rollback
```

**Who made the error:**

| Evidence | Likely source |
|---|---|
| The load balancer logs a 5xx, and the ingress has no entry for that request | The load balancer, or the link to the ingress |
| The ingress logs a 5xx, and its upstream status is empty or shows a connection error | The ingress could not get a valid answer from the pod |
| The ingress logs a 5xx, and its upstream status is the same 5xx | The application or something it calls |
| The application trace shows a failed or slow child call | The dependency |

**The four codes:**

| Code | Usual meaning | First checks | Limit the damage | Prove the fix |
|---|---|---|---|---|
| 500 | The application failed on the request | Stack traces, the last deploy, bad configuration, database errors | Roll back or switch off the feature | The exception count returns to its baseline |
| 502 | The proxy got a bad or broken answer | Crashed pods, wrong port, protocol or TLS mismatch, idle connections closed early | Remove bad pods or roll back | Upstream reset errors stop, also during a rollout |
| 503 | No backend is available, or load is refused | Empty EndpointSlices, failed readiness, wrong selector, rate limits | Restore ready pods, shed low-value load, or add capacity if it is the limit | Ready endpoints and headroom stay stable at peak |
| 504 | The proxy waited too long | Slow queries, full pools, locks, slow dependencies, dropped packets | Shed load or switch off the slow path | p99 latency stays well under the timeout |

Products differ here. For a refused connection, NGINX usually returns 502 and Envoy usually returns 503. I therefore read the proxy's own error detail and never trust the code alone.

**Math 1, a full pool:** Little's law says that the average number of busy requests is $L = \lambda W$. At 200 requests per second and 50 ms each, $L = 10$. If a dependency slows each request to 2 s, then $L = 400$. A pool of 100 connections can then serve only $100/2 = 50$ requests per second. The other requests queue and turn into 504 errors, although the service has not changed.

**Math 2, retries:** If each of $d$ layers makes up to $r$ attempts, a dead dependency can receive

$$
\text{load factor} = r^{d}
$$

With four attempts in three layers, one user request can become $4^3 = 64$ calls. For one layer with failure probability $p$, the expected number of attempts is $(1-p^r)/(1-p)$. That is 1.75 for $p = 0.5$ and $r = 3$, and it approaches 3 when everything fails. Retries therefore add the most load at the worst time.

**Intuition:** A 5xx is a complaint passed along a chain of people. The last person in the chain tells you about it, but any person before them could have caused it. The request ID lets you ask each one what they saw.

**Next follow-up:** Why do a few 502 errors appear during every rollout?

**Answer:** Kubernetes sends SIGTERM to the old pod and removes it from the endpoints at the same time. Some proxies still send it requests for a few seconds. The fix has three parts. A short `preStop` delay lets the proxies catch up, the application finishes open requests after SIGTERM, and `terminationGracePeriodSeconds` covers both. A readiness probe protects the new pods.

**Next follow-up:** Rare 502 errors appear with no deploy. What do you suspect?

**Answer:** I suspect a keep-alive mismatch. If the application closes idle connections before the proxy does, the proxy can send a request on a connection that is closing. The application's idle timeout should be longer than the proxy's.

**Next follow-up:** How do you make retries safe?

**Answer:** I retry in one layer only, on operations that can repeat without harm. I use exponential back-off with random jitter, a retry budget such as 10% of traffic, and a circuit breaker. Each caller's timeout must also cover the attempts below it:

$$
T_{\text{outer}} > r \, T_{\text{inner}} + \sum \text{back-off}
$$

**Next follow-up:** Should you scale out?

**Answer:** Only when the service's own capacity is the limit. If the database is saturated, more pods open more connections and make it worse.

## 8. AI at work

**Math:** Report time saved after checking and rework, so that the claim is fair:

$$
\text{net saving} = T_{\text{before}} - (T_{\text{prompt}} + T_{\text{check}} + T_{\text{rework}})
$$

**Intuition:** The interviewer already assumes that you use the tools. The real test is whether you verify the output and whether other people benefit from your method.

**Next follow-up:** How do you stop AI from adding bugs?

**Answer:** I keep changes small, write the tests myself or review each one, and read every changed line. I never paste secrets or private data into a tool that is not approved.

## Rapid fire

1. **What is the default Service type?** It is ClusterIP.
2. **What are `port`, `targetPort` and `nodePort`?** `port` is on the Service, `targetPort` is on the pod, and `nodePort` is on each node.
3. **Does Service traffic go through the API server?** No, the data plane on the nodes carries it.
4. **What does kube-proxy do in iptables mode?** It writes rules, and the Linux kernel moves the packets.
5. **Which pods get Service traffic?** Pods that match the selector and are ready get it.
6. **What is an EndpointSlice?** It is a list of backend addresses and ports for a Service, split into pieces so that updates stay small.
7. **Can two containers in one pod both listen on port 8080?** No, not on the same address, because they share one network namespace.
8. **What happens to a container that passes its memory limit?** The kernel kills it, and the status shows OOMKilled. A container that passes its CPU limit is only slowed down.
9. **Does a NetworkPolicy always work?** No, the CNI plugin must support and enforce it.
10. **What is the difference between L4 and L7 balancing?** L4 chooses per connection from addresses and ports. L7 reads each request and can use the host, path or headers.
11. **What does SNI do?** It tells the server the host name during the TLS handshake, so the server can pick the right certificate.
12. **What does ALPN do?** It lets client and server agree on the HTTP version inside the TLS handshake.
13. **What is the difference between NXDOMAIN and SERVFAIL?** NXDOMAIN says that the name does not exist. SERVFAIL says that the resolver could not get a valid answer.
14. **Does lowering a TTL shorten answers that are already cached?** No, those copies keep the old value until they expire.
15. **What does a recursive resolver do?** It follows the chain from the root to the authoritative server for the client, and it caches the result.
16. **Which transport does gRPC normally use?** It uses HTTP/2 over TCP.
17. **Why does gRPC need trailers?** The server may learn the final status only after it has streamed the messages.
18. **Does HTTP/2 remove head-of-line blocking?** It removes it in the HTTP layer, and TCP blocking remains.
19. **Why does HTTP/3 use UDP?** Networks already pass UDP, and QUIC can add its own streams, recovery and encryption above it without a change to the kernel.
20. **What lets a QUIC connection survive a move from Wi-Fi to mobile data?** The connection ID does, because it does not depend on the IP address.
21. **What is the difference between 502 and 504?** With 502 the proxy got a bad answer, and with 504 it got no answer in time.
22. **Readiness fails on every pod. What do users see?** The Service has no ready endpoints, so the proxy usually returns 503.
23. **What does `kubectl logs --previous` show?** It shows the log of the last container instance before the restart.
24. **A call to the pod IP works, but the ClusterIP fails. Where is the fault?** It is probably in the selector, the ports, the endpoints or the kube-proxy rules.
25. **What is the first question in any incident?** I ask what changed and when it started.

## Mistakes to avoid

- Do not say that a ClusterIP is the address of a load balancer machine. It is a virtual address in the data plane.
- Do not say that Kubernetes moves a running pod. It creates a new pod and removes the old one.
- Do not say that a DNS answer means the address is reachable.
- Do not put gRPC and HTTP at the same layer.
- Do not say that HTTP/3 is always faster or that it removes all blocking.
- Do not read a root cause from a status code alone.
- Do not raise timeouts or add retries first during an overload, because both can add more load.

## If you have only two minutes

Say these four sentences and offer to go deeper. A Service is a stable virtual address, and the node's data plane rewrites it to a ready pod. A browser reaches the cluster only through an entry point that was exposed on purpose. DNS caches remember missing names as well as found ones, and the SOA record sets that time. For 5xx errors, I find the hop that created the code before I guess at the cause.
