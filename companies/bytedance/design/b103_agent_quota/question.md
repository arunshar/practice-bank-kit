# b103: Hierarchical quota system for an AI agent platform

**Kind:** system-design | **Topic:** ML system design | **Roles:** SWE, likely AI agent infrastructure | **Level:** untagged | **Round:** round 3 | **Reported:** Aug to Sep 2026 | **Mentions:** 2 (one report, plus a second candidate who said they had the same questions)

**Source:** a reported ByteDance interview (Aug to Sep 2026).

## Problem

A company runs a platform on which customers launch AI agents. A single agent task may call several language models, use tools and start sub-agents. Design the service that works out how much quota each caller has left and enforces the limits.

The service must cover these needs:

1. **Limit types:** The platform limits model requests per minute, input tokens per minute, output tokens per minute, model spending per day in USD, tool calls per day, and the number of agent runs active at the same time.
2. **Hierarchy:** Every limit can be set at five levels, which are platform, tenant, team, user and agent. An operation needs room at all five levels. If one level has no room, the service rejects the operation or slows it down.
3. **Long tasks:** One task can pass through several services and run for minutes.
4. **Late information:** The service should block excess use before a request starts whenever it can. However, the exact token count is known only when the model call has finished.
5. **Limit policies:** Fixed windows, sliding windows and token buckets must all be supported, and each customer plan can have its own limits.
6. **Audit:** Finance must be able to audit usage and billing. Retries, duplicate messages and asynchronous callbacks can deliver the same event more than once.

Your design should explain the data model, the check and reservation step, the settlement of real usage, consistency across machines, safe retries, and how you prevent overselling when many requests arrive together.

The report itself names only a system that calculates quotas for agents. The detailed needs above come from an expanded question card, so a real interviewer may give you much less.

## Examples

The source gives no example. The case below was written for this bank as a warm-up.

| Level | Output tokens per minute: limit | Already used or held | Room left |
|---|---|---|---|
| Platform | 40,000,000 | 31,000,000 | 9,000,000 |
| Tenant | 1,000,000 | 640,000 | 360,000 |
| Team | 200,000 | 197,000 | 3,000 |
| User | 50,000 | 12,000 | 38,000 |
| Agent | 20,000 | 4,000 | 16,000 |

- A model call that may write up to 4,096 output tokens arrives. The team has room for only 3,000, so the call is rejected or delayed, and no level is charged.
- A call that may write up to 2,048 output tokens arrives next. Every level has room, so it is admitted.
- The second call finishes after writing 500 tokens. The usage event is then delivered twice. The final record must show 500 tokens once at every level.

## Constraints

- A hard limit may be exceeded by at most 1% of its configured value.
- The quota check must finish in under 20 ms at P99.
- Neither target is confirmed by the original report.
- The source gives no traffic scale, so ask for it or state your own.

## Variants

The source shows no variant. The bank adds one form to practice:

- **Bare prompt:** A trend listing gives only the title, a system that calculates quotas for agents. Practice opening from that one line, and get to the limit types, the hierarchy and the accuracy target through your own questions.

## Follow-ups

The source shows no follow-up. These practice follow-ups were written for this bank:

1. One tenant sends 20% of all traffic. What happens to its counters?
2. A streaming call is about to pass the amount it reserved. What do you do?
3. A worker dies in the middle of a model call and no usage event arrives. Who pays?
4. A parent agent waits for a sub-agent, but the concurrent run limit is full. How do you avoid a deadlock?
5. An admin lowers a limit below the current usage. What happens to running tasks?
6. The platform expands to three regions. How do you keep the 1% and 20 ms targets?
7. A task has run for four minutes and then reaches the daily budget. How do you avoid wasting the work?
8. How would you prove that the system does not oversell?

## Assumptions

- **Traffic:** The source gives none. I assume 5 million runs per day, 20 operations per run, a peak of 5 times the average, and capacity for twice the peak.
- **Hierarchy shape:** It is a tree. An agent has one user, a user has one team, and a team has one tenant.
- **Sub-agents:** A sub-agent charges its own agent level and the same user, team and tenant as the root run.
- **Hard and soft limits:** All six limit types are hard by default. A policy can mark a limit as soft, and then the service only warns or slows the caller.
- **Meaning of the 1% target:** It applies to usage counted at the time of admission, for each limit and each window.
- **Meaning of the 20 ms target:** It is measured from the model or tool gateway to the quota service and back, inside one region.
- **Slow or reject:** Per-minute limits return a retry time so that the caller can wait. Daily limits reject the operation or switch to a cheaper model by policy.
- **Daily window:** It resets at midnight UTC unless the plan names another time zone.
- **Token counts:** The provider's final usage report is the truth for billing.
- **Enforcement point:** Agents hold no provider keys. Every model and tool call goes through a gateway that the platform owns.
- **Regions:** The first version runs in one region across three availability zones. The multi-region design is a follow-up.
- **Out of scope:** Payment collection, invoices as documents, and the choice of prices are handled by other systems.
