# s120: Ticket platform linked to users and system status

**Kind:** system-design | **Topic:** ML system design | **Roles:** Software Engineer | **Level:** 62 | **Round:** manager round of a virtual onsite (behavioral plus design) | **Reported:** Aug 2026 | **Mentions:** 1 | **Difficulty:** not stated

**Source:** a reported Microsoft interview (Aug 2026). In replies, the candidate gave the level and said that the loop was part of an Azure hiring event.

## Problem

People open tickets when something they use is broken. Design the platform that stores these tickets, and connect each ticket to its owner and to the health history of the broken systems.

**Ticket operations:** A caller can open a ticket, read it and change it.

**Tickets and users:** Each ticket belongs to a user. Given a user, the platform returns all the tickets that matter for that user.

**Tickets and systems:** A ticket names one or more systems or services that are affected. Given a ticket, the platform returns those systems.

**Tickets and system history:** A ticket carries the time window of the incident. For that window, the platform shows how the affected systems were doing. This can be their status, their alerts or their health data.

**Load:** Many callers create, change and read tickets at the same time.

**What to cover in the discussion:**

- Present the storage model and the main entities.
- Explain how tickets, users, systems and status data relate to each other.
- Define the main API.
- Show how three lookups work: tickets for a user, systems for a ticket, and system status for a time range.
- Compare relational databases, NoSQL stores, search indexes, caches and asynchronous messages under high concurrency.
- Cover consistency, scale, access control, audit records and observability.

## Examples

The report gives no example inputs or outputs.

## Constraints

- Every ticket has an owner.
- A ticket can point to several systems.
- The status lookup is bounded by the incident window on the ticket.
- Creates, updates and reads must all work under high concurrency.
- The report gives no user count, request rate, latency target or retention period.
- The manager also asked behavioral questions and asked about recent projects on the resume, so the design part gets less than the full slot.

## Variants

- **Short wording from the candidate:** The candidate described a ticket that can be linked to all the related tickets of the same user. The longer statement asks for all tickets of a user. A complete answer supports both the list by user and the links from one ticket to another.
- **Trend guide wording:** The guide lists an incident ticket correlation platform with the keywords incident, correlation and streaming. It shows no problem text. This wording suggests that the platform could match tickets to live alerts as they arrive.

## Follow-ups

1. Which database design trade-offs matter when concurrency is high?

The report lists only this follow-up. The answer file adds likely extra probes and labels them as practice.

## Assumptions

1. **Scale:** There are 10 million users, 2 million new tickets per day and 50,000 monitored systems. These numbers are chosen here, because the report gives none.
2. **Relevant tickets:** The relevant tickets for a user are the tickets that the user owns. Links between tickets are a separate relation.
3. **Status source:** Monitoring tools already exist and send health summaries and alerts. This platform stores and queries them, and it does not probe the systems.
4. **Open incidents:** A ticket may have no end time yet. The platform then uses the current time as the end and marks the result as provisional.
5. **Window rule:** The window includes its start and excludes its end. All times are stored in UTC.
6. **State at the start:** The view also shows the last known status before the window begins, because a system may already be down at that moment.
7. **Consistency:** Ticket writes are strongly consistent, and a user sees their own write at once. Search results and status data may lag by a few seconds.
8. **Unknown systems:** A user may open a ticket without knowing the affected system. Support staff or a suggestion job can add the system later.
9. **Retention:** Raw health data stays for 30 days, five-minute summaries for 400 days and alerts for two years. Tickets stay for seven years.
10. **Out of scope:** Paging the engineer on call, chat, billing and the monitoring agents are not designed here.
