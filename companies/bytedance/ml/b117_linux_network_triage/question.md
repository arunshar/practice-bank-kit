# b117: Spoken Linux and networking troubleshooting round

**Kind:** ml-fundamentals (the nearest fit for an oral infrastructure round) | **Topic:** ML system design | **Roles:** Infra Eng, SWE (SRE and network-focused SDE) | **Level:** untagged | **Round:** phone screen, onsite, or final round, 60 minutes, oral | **Reported month:** Sep 2026 | **Mentions:** 10 | **Difficulty:** medium

**Source:** a reported ByteDance interview (Sep 2026).

## Problem

You have a 60-minute conversation with an infrastructure interviewer. You mostly talk, and you write very little code. For each prompt, give an ordered plan, name the evidence that you would collect at each step, and then defend the plan through several deeper questions.

1. **Full disk:** An alert says that a Linux server has no free disk space.
   - Which commands do you run first, and how do you find the large files?
   - The disk is full, but you can find no large file. What can explain this, and how do you find the process that is responsible?
2. **Slow backend:** Users report that a backend service has become slow.
   - Which monitoring view do you open first?
   - How do you work through the network, the application server, the services it calls, and the database?
   - Be ready to discuss CPU load, memory pressure, garbage collection, lock contention, a slow dependency and DNS.
3. **Unreachable backend:** A web page loads in a browser, but the browser cannot reach the backend.
   - Name every place where the request can fail, from the DNS lookup through TLS and the load balancer to the service itself.
   - Suppose that you suspect DNS. How do you prove it, and how do you repair it?
4. **Networking basics:** Give a short, correct answer to each of these.
   - How does IPv4 differ from IPv6?
   - How does port forwarding differ from tunnelling?
   - How do you attach a network device to a node?
   - What do the common HTTP response codes mean?
   - What does a CDN do?
   - What is libvirt?
5. **Segment and packet size:** What decides how large a TCP segment or a network packet can be? Use the words segment, packet and frame correctly.
6. **Hosting an application:** You must run an application on a Linux machine. Name the ways to do it, such as a package from `apt`, a Docker container and a virtual machine. Give the actual steps for each one.
7. **Low-level networking:** Explain at a basic level how a machine boots over the network with PXE, how a routing table is used, and what a MAC address does.
8. **Shell script:** Write a small operations script in a few minutes, without any code generation tool.

## Examples

The source gives no worked example. These two sample prompts are written for practice, and they show the expected shape of an answer.

| Prompt | Data given | What a good first reply contains |
|---|---|---|
| Full disk | `df -h` shows `/` at 100%, and `du -xsh /` reports only 38 GB of a 100 GB disk | The gap between `df` and `du` is the clue, so the first hypothesis is a deleted file that is still open |
| Unreachable backend | `curl` by name fails, and `curl --resolve` with the known IP address succeeds | The network path and the service work, so the fault is in name resolution |

## Constraints

- The round lasts 60 minutes and is spoken.
- Each topic usually gets five or six follow-up questions, so depth matters as much as coverage.
- The full-disk answer should fit into 90 seconds before the first follow-up.
- The shell script must be written by hand.

## Variants

1. **Network-monitoring SDE, third round:** The same broad oral format is used for a developer role on a network-monitoring team. The round is therefore not limited to SRE titles.
2. **USDS SRE phone screen:** About 30 minutes go to common Linux commands and the slow-service question. A short coding task follows.
3. **Round with a coding close:** The oral part ends with one short LeetCode-style problem. The record mentions a bracket question, which matches b005 in this bank.

## Follow-ups

The source says that five or six probes per topic are normal, but it does not list them. The probes marked "practice" are written for this bank.

1. The disk is full and no large file is visible. Which process holds the space? (reported)
2. How do you confirm that DNS is the cause, and how do you fix it? (reported)
3. You cannot restart the process that holds the deleted file. How do you free the space? (practice)
4. `df -h` shows free space, but writes still fail with "No space left on device". Why? (practice)
5. The median latency is normal and p99 is ten times higher. What does that tell you? (practice)
6. CPU use is 30%, but the service is slow. What do you check next? (practice)
7. Who produced a 502, and how does it differ from a 503 and a 504? (practice)
8. Small requests succeed through a VPN, but large responses hang. Why? (practice)
9. The Docker container runs, but nobody can reach its port. What do you check? (practice)
10. Your shell script works on a small log. What fails on a very large one? (practice)

## Assumptions

1. **Operating system:** The server runs a modern Linux distribution with systemd, and the examples use Ubuntu command names.
2. **Access:** You have a shell with sudo on the server, plus dashboards for metrics, logs and traces.
3. **Priority:** Restoring service comes before finding the root cause. You save evidence before you restart anything.
4. **Meaning of "slow":** The latency of user requests rose compared with last week. The first question is whether p50 rose or only p99.
5. **Meaning of "cannot reach":** The page itself loads, and calls to the backend host fail. You still ask for the exact browser error, because it separates most causes.
6. **"Network device" in topic 4:** The term is ambiguous, so state the reading you chose. The answer covers a physical card, a VM interface and a container interface.
7. **Shell script task:** The source does not describe it. This entry practices three likely tasks: a disk usage alert, a count of 5xx errors by path from an access log, and a health check with retries.
8. **Closing coding task:** The source names only the bracket question. Practice it in b005 with explicit handling of the empty string and unmatched closers.
9. **Packet size numbers:** The link is standard Ethernet with an MTU of 1500 bytes unless the interviewer says otherwise.
10. **AI tools:** They are not allowed in this round unless the interviewer says so.
