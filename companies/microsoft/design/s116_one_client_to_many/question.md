# s116: Scale a design from one client to many

**Kind:** system-design | **Topic:** ML system design | **Roles:** Software Engineer | **Level:** untagged | **Round:** onsite round 1 | **Reported month:** Oct 2026 | **Mentions:** 1 | **Frequency:** trend count 1 | **Difficulty:** untagged

**Source:** a reported Microsoft interview (Oct 2026).

## Problem

You are asked to design a system in steps. The first version is simple and serves only one client. You then grow the same design, step by step, until it serves many clients.

The discussion must cover three topics as the system grows:

1. load balancing
2. horizontal scaling
3. database sharding

The report does not say what the system does. You must ask the interviewer for a product. If the choice is left to you, name a product, say why it fits, and keep it for the whole round.

## Examples

The source shows no examples. The growth path below was made up for practice, and `answer.md` uses it.

```text
Product: a shared task list service. One client = one customer organization.

Stage   Clients    Users per client   Total users   Requests per day
0       1          100                100           5,000
1       100        100                10,000        500,000
2       10,000     100                1,000,000     50,000,000
3       100,000    200                20,000,000    1,000,000,000
```

## Constraints

- The report gives no product, traffic, storage, latency or availability targets. State your own numbers before you size anything.
- The design must start from one client. A design that opens with a sharded database skips the first part of the question.
- The three named topics must all appear, and each one needs a reason for the stage where it enters.

## Variants

The question write-up reports no variants. The trend guide lists the same question once in Oct 2026, as scaling a single-client system, with the keywords load balancing, sharding and scaling. It gives no further detail.

## Follow-ups

The report names three topics that the discussion moves through. `answer.md` covers them in its deep dives.

1. How do you balance load across servers?
2. How do you scale the service horizontally?
3. How do you shard the database?

The questions below are likely ones, written for practice. They did not come from the report. `answer.md` answers each of them.

4. What do you do when one client is far larger than the rest?
5. How do you move a client to another shard without downtime?
6. How do you handle a query that needs data from many shards?
7. What happens when the load balancer itself fails?
8. How do you stop one client from slowing down the others?
9. How would you run the system in several regions?
10. What would you build first with two engineers?

## Assumptions

These choices resolve the points that the report leaves open. They are practice numbers and did not come from the interviewer.

1. **Product:** The system is a shared task list service. Users create projects, add tasks, and see the changes that teammates make. The product is easy to explain, and it has both reads and writes.
2. **Client:** A client is one customer organization, also called a tenant. If the interviewer means one user or one device, the same stages apply and the shard key becomes the user.
3. **Growth:** The four stages in the Examples section describe the load.
4. **Activity:** Each user makes 50 requests per day. Reads are 90 percent and writes are 10 percent. One write in five creates a task.
5. **Peak:** Peak traffic is ten times the daily average, because offices work at the same hours.
6. **Record size:** One task takes 2 KB with its indexes. The service keeps tasks for three years.
7. **Latency:** The 99th percentile is under 200 ms for reads and under 400 ms for writes, measured at the service edge.
8. **Availability:** The target is 99.9 percent from stage 1 and 99.95 percent at stage 3.
9. **Consistency:** Users see their own writes at once. Teammates see a change within two seconds. An acknowledged write is never lost when one machine or one zone fails.
10. **Largest client:** At stage 3, the largest client has 500,000 users, which is 2.5 percent of all users.
11. **Region:** One region with three zones serves stages 1 to 3. Several regions are a follow-up.
12. **Out of scope:** File attachments, full-text search and billing are not designed here.
