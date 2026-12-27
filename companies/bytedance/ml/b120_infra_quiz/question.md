# b120: Spoken Kubernetes networking, DNS and HTTP questions

- **Kind:** ml-fundamentals
- **Topic:** the nearest topic, because the topics file has no infrastructure topic
- **Roles:** Infrastructure Engineer, Software Engineer (TikTok infrastructure)
- **Level:** untagged
- **Round:** all four rounds of one infrastructure loop, mixed into coding rounds and project discussions
- **Reported month:** Oct 2026
- **Mentions:** 1
- **Difficulty:** untagged
- **Source:** a reported ByteDance interview (Oct 2026)

## Problem

You are in a loop for a TikTok infrastructure team that runs Kubernetes networking every day. Each of the four rounds puts a few spoken questions next to its coding task or project discussion. You write no code for this part. Answer aloud, in order, one layer at a time.

1. **Service addresses:** Say what a Service IP, a ClusterIP and a NodePort are, and how they relate. Follow a request to an ordinary ClusterIP Service until it reaches a pod. Then show how a NodePort opens the same Service on the node addresses. Keep the Service address, the pod address and the node address separate throughout.
2. **Nodes and pods:** Define a node and a pod, and say which resources each one owns. Can a node hold many pods? Can a pod spread over many nodes? Name what brings a pod back after a crash, and what happens when a whole node is lost.
3. **Request path:** An application runs in a private Kubernetes cluster, and people open it in a browser by its domain name. Follow one request in and its response back out. Cover the name lookup, network reachability, connection setup, TLS, the ingress proxy, the Service and the pod. Contrast a browser on the public Internet with one on the company network. Say why the public browser normally cannot reach an internal ClusterIP.
4. **DNS caching:** Contrast the TTL of a successful answer with the TTL of a cached failure. Define NXDOMAIN and NODATA. State the standard rule for how long a negative answer may be cached. Explain why some clients still cannot resolve a record that was created a moment ago.
5. **gRPC and HTTP:** Decide first whether the two belong to the same layer. Then compare gRPC with JSON APIs over HTTP on contract, encoding, streaming, errors, browser use, observability and best fit.
6. **HTTP versions:** Compare HTTP/1.1, HTTP/2 and HTTP/3 on connection use, multiplexing, header compression and transport. Separate blocking in the HTTP layer from blocking in the transport layer. Explain why HTTP/2 can still stall although it multiplexes streams.
7. **5xx errors:** A service in Kubernetes starts to return 5xx responses. Give an ordered investigation. Show how you find out whether the load balancer, the ingress proxy, the application or a dependency made the error. For each of 500, 502, 503 and 504, say what you check, how you limit the damage and how you prove the fix.
8. **AI at work:** Say how AI tools make you more efficient, and whether you have used them to help a whole team. Every round asked this.

## Examples

The source gives no worked example. An interviewer may still offer a concrete setup, so the small one below is practice data made up for this bank.

| Item | Practice value |
|---|---|
| Domain name | `app.corp.example` |
| Load balancer address | `10.20.0.5` |
| Node addresses | `10.0.1.11`, `10.0.1.12`, `10.0.1.13` |
| Service | `web`, ClusterIP `10.96.40.7`, port 80, targetPort 8080, nodePort 30080 |
| Ready pods | `10.244.1.5`, `10.244.2.9`, `10.244.3.4` |
| DNS zone SOA | record TTL 3600, MINIMUM 900 |

A strong candidate can say which of these addresses a laptop can use, which one belongs to no network interface, and how long a missing name stays cached.

## Constraints

- This is a spoken quiz, so there is no code and no editor.
- The questions can come at the end of a coding round or in the middle of a project discussion.
- The reported loop was in English, and the reporter found the communication hard. Short answers in a fixed order work best.
- The interviewers work on these systems daily, so expect a "why" or "what if" after each definition.

## Variants

The source shows no variant. These shapes are likely because the source material splits the quiz into the same topics.

- **Single topic:** The interviewer picks one topic, such as head-of-line blocking, and goes deep for ten minutes.
- **One long trace:** The interviewer asks what happens after you type a domain name, and then stops you at each hop.
- **Incident form:** The interviewer says that a service returns 502 after a deploy and plays the role of the cluster while you ask for data.

## Follow-ups

The source shows no follow-up beyond the topics above. The list below holds follow-ups that I expect, and `answer.md` answers each one.

1. Why does `ping` to a ClusterIP often fail while the Service works?
2. What does `externalTrafficPolicy: Local` change?
3. How long does it take Kubernetes to replace pods after a node dies?
4. Does all ingress traffic pass through a ClusterIP?
5. You must move a record to a new address. When do you lower the TTL?
6. Why does one gRPC client send all of its calls to a single pod behind a ClusterIP?
7. When is HTTP/3 slower than HTTP/2?
8. Why do a few 502 errors appear during every rollout?
9. Why can retries turn a small failure into an outage?

## Assumptions

- **Exact wording:** The original wording is unknown, because the source expanded short topic names. I treat the eight items above as the full scope.
- **Service IP:** I take "Service IP" to mean the ClusterIP of a normal Service. A headless Service has no such address.
- **Data plane:** I assume kube-proxy in iptables mode unless the interviewer names another one. I mention eBPF data planes as an alternative.
- **Request path:** I assume a load balancer in front of an ingress proxy, TLS that ends at the ingress proxy, and plain HTTP from there to the pod. I say this aloud and name the other places where TLS can end.
- **Internal cluster:** I take "internal" to mean that the entry point has a private address, which only the company network or a VPN can reach.
- **HTTP in question 5:** I take "HTTP" to mean JSON APIs over HTTP, because gRPC itself runs on HTTP/2.
- **Protocol versions:** I assume TLS 1.3 when I count round trips, and I count no DNS time.
- **5xx case:** I assume that the errors started recently, that users are affected, and that I may roll back.
- **Kubernetes defaults:** Default values change between versions and vendors. I state each one as a usual default and say that I would check the cluster.
