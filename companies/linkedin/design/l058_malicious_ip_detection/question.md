# l058: Detect and block malicious IP addresses across data centers

**Kind:** system-design | **Topic:** ML system design | **Roles:** SWE | **Level:** Senior (application track) in one report, not stated in the others | **Round:** Onsite system design | **Reported month:** Aug to Sep 2026 | **Mentions:** 3

**Source:** a reported LinkedIn interview (Aug to Sep 2026). The two reports that have a page describe the round in one or two sentences. The detailed list below comes from the source's own expansion of those sentences, so a real interviewer may start with only the first paragraph. The third mention gives only a title and keywords.

## Problem

A large web service receives requests from many client IP addresses. Some of these addresses take part in attacks, abuse the service or send spam. Design a system that finds those addresses and acts on their requests before the requests reach the backend services. The system sits inside the API gateway or directly in front of it.

Your design should explain these parts:

1. **Signals:** Say what the system collects. Candidates are request logs, failed logins, unusual request rates, reports from users and threat feeds from outside.
2. **Detection:** Show how live traffic becomes features, and how rules, thresholds or models turn those features into a risk level for an IP.
3. **Enforcement:** Show the decision path for one request. The system must be able to block a request, limit its rate or present a CAPTCHA challenge.
4. **Policy:** Explain how blocklists, allowlists and temporary bans are stored, how they reach the gateways, and which rule wins when several rules match.
5. **Records:** Keep each decision with its evidence and its expiry time. Support offline investigation, auditing and appeals.

## Examples

The reports give no examples. The cases below were written for this bank, and they are useful for checking a design aloud.

| Case | Input | A reasonable result |
|---|---|---|
| Password guessing | One IPv4 address makes 600 login attempts on 550 accounts in 10 minutes, and 97% fail | Block the address on login with a short expiry, and store the evidence |
| Shared office address | One IPv4 address makes 9,000 requests in 10 minutes from 400 signed-in accounts, and 1% fail | Allow the traffic |
| Rule conflict | A partner range 203.0.113.0/24 is on the allowlist, and 203.0.113.7 has an automatic temporary ban | Apply the stated priority order and explain the result |
| Forged header | A client connects from 198.51.100.9 and sends a forwarding header that claims 192.0.2.1 | Judge 198.51.100.9 |

## Constraints

- The traffic is high, and the lookup on each request must be fast. The reports give no numbers.
- A new rule must reach the gateways quickly.
- The system must keep working when one of its parts fails.
- Client addresses change over time. Many users can share one address behind NAT or a proxy.
- The design must cover both IPv4 and IPv6.
- Clients may forge the address that they claim to have.
- Attackers will try to avoid detection.
- False positives must stay low, because each one stops a real user.
- The system must protect user privacy.
- Rule changes must be auditable, and the team must be able to measure how well the blocking works.

## Variants

1. **Detection first:** The prompt asks for a system that identifies malicious addresses and reduces their harm. Signals, features, risk levels, appeals and privacy get most of the time. This was reported in Aug 2026.
2. **Gateway blocking first:** The prompt asks for malicious IP blocking at the API gateway. The request path, rule storage, rule distribution and failure handling get most of the time. This was reported in Sep 2026.
3. **Counting across data centers:** The traffic of one address is spread over several data centers. The keywords for this version are aggregation across data centers, streaming and top-k. No full statement was available.

## Follow-ups

1. How would you extend the system to several data centers?
2. How do you partition the data between data centers?
3. How do you keep policies and threat data in sync between data centers?
4. How do lookups work when the needed data was produced in another data center?
5. What happens to availability during a network partition or when replication falls behind?
6. How do you trade availability, update delay and consistency against each other?

The first question appears in both reports that have a page. The other five come from the source's expanded text.

## Assumptions

| Open point | Choice |
|---|---|
| Which emphasis comes first? | Ask the interviewer. By default, design the request path first, then detection, then several data centers. |
| What is the scale? | Assume a global average of 800,000 requests per second and a peak of 2,000,000. |
| How many data centers are there? | Assume five active data centers. The other four must carry the peak when one is lost. |
| How fast must a lookup be? | Assume that the policy check adds less than 1 ms at p99 inside the gateway. |
| How fast must a new ban take effect? | Assume 10 seconds at p99 in the data center that detects it, 30 seconds in all others, and 5 seconds for an approved emergency block. |
| What is judged, an IP or a user? | The IP or its prefix is the main key. Account and device signals lower the harm to shared addresses. |
| Does the system handle floods of raw packets? | No. A separate network layer absorbs volume attacks. This system handles completed connections and HTTP requests. |
| Which IPv6 unit is used? | Use the /64 prefix by default, and widen to /56 or /48 only when there is evidence. |
| Can automation ban forever? | No. Every automatic ban expires. Only a person can create a permanent block. |
| How exact must the counts be? | Request counts may be a few seconds late. The error of approximate counts must be known and small against the threshold. |
| How long is evidence kept? | Assume 30 days, with shorter or longer limits set by the privacy and legal teams. |
