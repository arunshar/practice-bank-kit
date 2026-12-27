# g081: Customer-support chat with a virtual agent and human escalation

**Metadata:** kind system-design, topic ML system design, roles SWE and Applied AI, level Senior, round onsite system design, reported Jul to Sep 2026 (a reported Google interview, Oct 2026), mentions 1.

## Problem

Build a real-time support chat service. A user opens a conversation and first talks to an automated virtual agent. The conversation moves to a human agent in three cases: the bot cannot solve the problem, the user asks for a person, or the system spots a risky intent.

### Functional requirements

- A user can start a support conversation and exchange messages with the other side in real time.
- The virtual agent reads each user message and writes an automated reply.
- Three triggers cause escalation. The user asks for a human, the bot reply has low confidence or the topic is unsupported, or the intent is high priority, such as fraud, account security or a refund dispute.
- After escalation, the system picks a suitable human agent. That agent sees the whole history and continues the same conversation.
- When no agent is free, the conversation waits in a queue, and the user sees where they stand.
- A human agent can close the conversation, transfer it to another agent or queue, or hand it back to the virtual agent.
- The full history is stored, and a client can fetch it by conversation ID.

### Non-functional requirements

- The service scales horizontally and stays highly available.
- Message delivery latency stays low.
- Messages inside one conversation keep their order.
- Two human agents must never own the same conversation at the same time.
- The design accounts for agent presence, skill tags (billing, account, shipping) and load balancing across agents.

### Deliverables

The candidate describes the core APIs, the services and storage, the conversation state machine, the escalation and assignment flow, and the choices made for reliability and scale.

## Examples (as data)

- Skill tags: billing, account, shipping.
- High-priority intents: fraud, account security, refund dispute.
- Escalation triggers: explicit request for a human, low-confidence or unsupported bot reply, high-priority intent.
- Human agent actions: close, transfer, hand back to the virtual agent.

## Variants

- The round was reported in one form only. A natural variant asks for voice support with the same escalation rules, which changes the transport but keeps the state machine and assignment logic.
- A second natural variant drops the bot and asks only for the human routing and queueing system.

## Follow-ups

The record says the interviewer asked about three probing questions per requirement. The record names these focus points, so expect a follow-up on each.

1. How do you guarantee a single owner per conversation? (Expected: a lock or lease per conversation with fencing.)
2. How do you keep message order? (Expected: an ordered log per conversation, partitioned by conversation ID.)
3. How do clients receive messages in real time? (Expected: a WebSocket gateway.)
4. How do you queue conversations and match them to agents? (Expected: a queue per skill.)
5. How do you know which agents are online and how loaded they are? (Expected: presence heartbeats.)
6. What happens when a gateway node, a router or the bot service fails mid-conversation?
7. How does the bot decide it is not confident enough, and how do you tune that threshold?

## Hints from the record

- The expected building blocks are a single-owner lease per conversation, a per-conversation ordered log keyed by conversation ID, a WebSocket gateway, a queue per skill and presence heartbeats.
- The interviewer was very interrogative. The candidate answered each question but felt unable to lead the discussion, and the recruiter later rated the round below expectations. The lesson is to set an agenda early and return to it after each interruption.

## Assumptions

- **Scale:** The service handles 5 million conversations per day, with about 20 messages per conversation, and peak traffic is 5 times the average.
- **Escalation rate:** About 20 percent of conversations reach a human agent.
- **Agents:** A human agent can hold up to 3 chats at once, and each agent has one or more skill tags.
- **Channels:** Web and mobile chat only. Voice and email are out of scope.
- **Bot:** The virtual agent is an LLM with retrieval over help articles and a small set of tools, such as order lookup. An intent classifier runs beside it.
- **Delivery semantics:** Delivery is at least once, and clients drop duplicates by message ID. The user sees exactly-once behavior.
- **Ordering scope:** Order is guaranteed within one conversation only. There is no global order across conversations.
- **Latency targets:** Human-to-human message delivery has a p99 under 300 ms. The first bot token arrives within 1.5 seconds at p95.
- **Retention:** History is kept for 2 years and is encrypted at rest, with PII redaction for analytics copies.
- **Regions:** Each conversation lives in one home region, and the design runs active-active across regions with conversations pinned to a home region.
