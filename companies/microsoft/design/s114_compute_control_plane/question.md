# s114: Azure Compute control plane

**Kind:** system-design | **Topic:** ML system design | **Roles:** Software Engineer (Azure Compute) | **Level:** untagged | **Round:** phone screen, paired with a coding problem (s012) | **Difficulty:** untagged | **Reported month:** Oct 2026, for an interview held between July and September 2026 | **Mentions:** 1

**Source:** a reported Microsoft interview (Oct 2026). The trend guide also counts one report from May to October 2026, with the keywords Azure, control plane and scaling. In a reply, the candidate said that a design round was a spoken discussion with a vice president and used no diagram. The reply does not say whether it was this round or the onsite one (s115).

## Problem

**Confirmed prompt:** The candidate reported one line. The interviewer asked for the design of the Azure control plane, and the team was Azure Compute.

**Working version for practice:** Design the service that manages virtual machines (VMs) in a cloud. Customers ask it to create, read, change and delete VMs. The service finds physical hosts, sets up the resources that each VM needs, and carries the request through to the end.

The source chose the VM scope to make the prompt usable. It says that the interviewer did not confirm this scope. Your answer should cover these areas:

1. Say what the control plane does and what the data plane does.
2. Show how the API, the stored resource records, the background workflows and the compute hosts work together.
3. Handle repeated requests, retries and work that fails halfway.
4. Explain how the real state reaches the requested state over time, while the service stays available and grows by adding machines.
5. Cover authentication, authorization, quotas and observability.
6. State your own scale numbers and defend them before you design.

## Examples

The source gives no example. The four cases below were made up for this bank.

**Example 1 (normal create):**

```text
request:  create vm "web-1", 4 vCPU, 16 GB, zone 1, key k1
reply:    202 Accepted, operation op-9, VM state CREATING
later:    GET op-9   -> RUNNING, step "attach disk"
finally:  GET op-9   -> SUCCEEDED
          GET web-1  -> provisioning SUCCEEDED, power RUNNING
```

**Example 2 (repeated request):**

```text
The client never receives the first reply and sends the same request with key k1.
reply:    202 Accepted, operation op-9 again
result:   one VM exists, and quota is charged once
```

**Example 3 (failure halfway):**

```text
The worker reserves a host and creates a disk, and then it crashes.
result:   another worker continues from the saved step
          no second disk is created, and no host space leaks
```

**Example 4 (quota race):**

```text
The quota is 100 vCPU, and 96 are in use.
Two create requests for 4 vCPU each arrive at the same moment.
result:   one is accepted, and the other gets a quota error
```

## Constraints

- The report gives no scale, latency or availability target. You must propose them.
- The scope is not confirmed. Ask whether the interviewer means VMs only.
- The round is a phone screen, and a coding problem shares it. The trend guide gives 45 to 60 minutes as the usual length of a Microsoft phone screen. Plan for about 25 to 30 minutes of design.

## Variants

**Reported:** The source shows no variant.

**Likely, added by this bank:**

- **General resource manager:** The control plane manages many resource types, and each type has its own provider service.
- **Scheduler focus:** The interviewer skips the API and asks only about placing VMs on hosts.
- **Fleet request:** One request asks for 1,000 identical VMs.

The same loop also asked for a load balancer for the compute layer in an onsite round. That is a separate question.

## Follow-ups

**Reported:** The source shows no follow-up.

**Likely, added by this bank:**

1. What happens to running VMs when the control plane is down?
2. A worker pauses for two minutes and then wakes up. How do you stop it from doing damage?
3. A delete arrives while the create is still running. What happens?
4. A host stops reporting. When is it safe to start its VMs somewhere else?
5. How do you create 1,000 VMs in one request?
6. One customer sends half of all the traffic. How do you protect the others?
7. A whole region fails. Which operations still work?
8. How do you find and clean up leaked disks, addresses and reservations?
9. How do you ship a new version of the control plane safely?
10. How do you test this system?

## Assumptions

- **Scope:** The service manages VMs. Network and disk services already exist, and this design calls them.
- **Size of one region:** One region has 50,000 hosts and 1,000,000 VMs in three availability zones.
- **Traffic:** Customers create 2 million VMs per day in the region. The peak is 250 creates per second, 600 changes per second in total, and 10,000 reads per second.
- **Speed:** The API accepts a request within 200 ms at p99. A typical create finishes in about 40 seconds.
- **Availability:** The target for accepting requests is 99.99% per month in each region.
- **Ownership:** Every VM belongs to one region for life. No other region may change it.
- **Consistency:** Quota, resource records and host reservations are strongly consistent. Usage pages and lists may be a few seconds old.
- **Conflicts:** One change runs on a VM at a time. A second update gets a conflict error, but a delete replaces the running change.
- **Quota:** Quota is charged when the request is accepted. It is returned when the VM is deleted or when a failed create is cleaned up. A stopped VM keeps its quota.
- **Failed create:** The VM record stays with state FAILED so that the customer can see why. The customer can retry or delete it.
- **Idempotency keys:** The service remembers a key for 24 hours.
- **Internals:** This is an interview design. It does not claim to describe how Azure works inside.
