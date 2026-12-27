# f081: ACL authorization service for another service

**Kind:** system-design | **Topic:** ML system design | **Roles:** SWE | **Level:** not stated | **Round:** 60 minutes, and the stage of the loop is not stated | **Reported:** month not shown, counted in the trend guide of May 2026 | **Mentions:** 1

**Source:** a reported Snowflake interview (month not shown). Only a one-line summary was visible. It gives the inputs and the output, and its tags name distributed systems, access control, caching and throttling. Everything else in this file is marked as practice material.

## Problem

Some other service owns resources and receives user requests. It does not want to hold permission rules itself. Design a separate service that makes the permission decision for it.

The other service sends three values:

- **subject:** who wants to act
- **resource:** the thing they want to act on
- **action:** what they want to do to it

Your service looks at stored access control lists (ACLs) and answers allow or deny.

A full answer should cover these areas. The first three follow from the tags, and the last two were added for practice.

1. The rules, how they are stored, and how a decision is computed.
2. Caching, so that a check adds little time to each request of the other service.
3. Throttling, so that one busy caller cannot harm the rest.
4. What happens to a cached answer when somebody loses access.
5. What the calling service does when no answer arrives.

## Examples

The report gives no examples. The data below was made up for practice. It uses the groups, resource tree and deny rules from the Assumptions section.

```text
Resource tree      db:sales  >  schema:eu  >  table:orders
Group              analysts = {ana, ben}

Stored entries
  allow  group:analysts  read    on db:sales
  allow  user:ana        write   on table:orders
  deny   user:ben        read    on schema:eu
```

| Check | Decision | Reason |
|---|---|---|
| ana, table:orders, read | allow | The group entry on `db:sales` is inherited. |
| ana, table:orders, write | allow | Her own entry on the table matches. |
| ana, db:sales, write | deny | Rights flow down the tree and never up. |
| ben, db:sales, read | allow | The deny on `schema:eu` does not reach its parent. |
| ben, table:orders, read | deny | The deny on `schema:eu` beats the inherited allow. |
| cy, table:orders, read | deny | No entry matches, so the default is deny. |

After an administrator removes ana from `analysts`, the check (ana, table:orders, read) becomes deny. Her write access stays, because it comes from her own entry.

## Constraints

- The input is one (subject, resource, action) triple, and the output is allow or deny.
- The client is another service, so the check sits on the path of that service's own requests.
- The source gives no traffic, storage, latency, availability or freshness targets. State your own numbers before you size anything.
- The source does not say whether groups, a resource tree or deny rules exist. Ask about them first.
- The May 2026 trend guide says that Snowflake design interviewers go deep into lock contention, backpressure, and replica and sharding policy. It also says that they ask for pseudocode that acquires and releases locks.

## Variants

The source reports no variants.

## Follow-ups

The source reports no follow-ups. The questions below are likely ones, written for practice, and `answer.md` answers each of them.

1. How would you support groups inside groups?
2. How would you change the model to role-based access control?
3. How would you list everything that a user can read?
4. What happens when one resource, or one account, becomes very hot?
5. What should the calling service do when your service is down?
6. Why not put the permissions in a signed token, or ship them as a library?
7. How would you add conditions, such as an expiry time or a network range?
8. How would you run this in several regions?
9. What changes at ten times the traffic?
10. How would you move a live service onto this one safely?
11. What would you build first with a small team?

## Assumptions

These choices resolve the points that the report leaves open. They are practice values and did not come from the interviewer.

1. **Subjects:** A subject is a user or a machine account. Another system proves its identity before the check.
2. **Groups:** Users can belong to groups, and entries can name a user or a group. Groups do not nest in the base version. A user is in 10 groups on average and at most 500.
3. **Resource tree:** Each resource has at most one parent, and the tree has at most five levels. An entry on a parent applies to everything below it.
4. **Deny rules:** Deny entries exist. Any matching deny beats every matching allow, whatever its level. If nothing matches, the answer is deny.
5. **Actions:** An action is a plain name such as `read` or `write`. No action implies another.
6. **Accounts:** Every resource, user and group belongs to one customer account, and no check crosses accounts.
7. **Clients:** One service uses the system at launch, and others may join. Each client service has its own namespace.
8. **Size:** There are 20 million users, 100 million resources and 300 million ACL entries. One resource holds at most 1,000 entries.
9. **Traffic:** The peak is 100,000 checks per second and 500 permission changes per second.
10. **Freshness:** An ordinary check may miss a change for at most 5 seconds. A strict check sees every change that finished before the check began. The caller picks strict for sensitive actions, which are 5% of checks.
11. **Latency:** The p99 target is 10 ms for ordinary checks and 30 ms for strict checks, inside one region.
12. **Availability:** The target is 99.99% of checks answered per month.
13. **Failure rule:** If the system cannot prove a decision, the action is not allowed.
14. **Region:** The base version runs in one region with three zones.
15. **Out of scope:** Login, the user interface for administrators, and row-level filters inside a query are left out.
