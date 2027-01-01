# g081 answer: Support chat with a virtual agent and human escalation

This answer fits a 45-minute round. The record says the interviewer interrupted often, so the first move is to state an agenda out loud: requirements, numbers, API, state machine, architecture, then two deep dives. After each probing question, answer it in two or three sentences and say where you are returning on the agenda.

## Clarify

**Functional scope:** Users open a conversation, chat in real time with a bot, and escalate to a human on an explicit request, a low-confidence reply or a high-risk intent. Humans can close, transfer or hand back. History is fetchable by conversation ID, and waiting users see their queue position.

**Non-functional scope:** The service must scale horizontally and stay highly available. Delivery latency must be low, order must hold within a conversation, and one conversation must never have two human owners.

**Questions to ask:** I would ask about volume, the escalation rate, how many chats one agent can hold, whether voice is in scope, and whether the bot may take actions such as refunds.

**Non-goals:** Voice, email ticketing, agent workforce scheduling, the help-article authoring tool and the training pipeline for the bot are out of scope. I will mention bot evaluation because the escalation decision depends on it.

## Scale

**Conversations:** 5 million per day. With 86,400 seconds in a day, that is about 58 new conversations per second on average and about 290 per second at a 5x peak.

**Messages:** 5 million conversations times 20 messages is 100 million messages per day. That is about 1,160 messages per second on average and about 5,800 per second at peak. Each message fans out to 2 or 3 recipients (user, agent, and a supervisor or audit stream), so the gateway pushes about 15,000 frames per second at peak.

**Concurrent connections:** If a conversation lasts 10 minutes, the average concurrency is 5,000,000 times 10 divided by 1,440 minutes, which is about 35,000 open conversations. At the 5x peak that is about 175,000 user sockets, plus up to about 14,000 agent sockets. A gateway node that holds 50,000 sockets means 4 nodes would do, so I would run 10 per region for headroom and failure tolerance.

**Escalations and agents:** 20 percent of 5 million is 1 million escalations per day. At a 12-minute average handle time, the average number of active human chats is 1,000,000 times 12 divided by 1,440, which is about 8,300. At 3 chats per agent, that needs about 2,800 agents online on average and about 14,000 at the 5x peak. The routing system therefore tracks presence for roughly 15,000 agents. In practice escalations peak less sharply than raw messages, so 5x is a conservative staffing bound.

**Bot inference:** About half of the 100 million messages come from users, and about 80 percent of those arrive while the bot owns the conversation. That is about 40 million LLM calls per day, about 460 per second on average and about 2,300 per second at peak. With 1,500 prompt tokens and 200 output tokens per call, the peak load is about 3.5 million prompt tokens and 460,000 output tokens per second. This is the most expensive component by far.

**Storage:** At 500 bytes per message, 100 million messages is 50 GB per day, about 18 TB per year, and about 55 TB per year with 3 replicas. Two years of retention needs about 110 TB, which fits a wide-column store such as Bigtable.

## API

Client-facing API over HTTPS plus one WebSocket per client:

```
POST /v1/conversations                       -> {conversation_id, ws_token}
     body: {user_id, channel, locale, context: {order_id?}}
GET  /v1/conversations/{id}/messages?after_seq=N&limit=50
POST /v1/conversations/{id}/messages         (fallback when the socket is down)
     body: {client_msg_id, text, attachments[]}
POST /v1/conversations/{id}/escalate         body: {reason: "user_request"}
WS   /v1/stream?token=...
     client -> server: SEND {conversation_id, client_msg_id, text}
                       ACK  {conversation_id, seq}
                       TYPING {conversation_id}
     server -> client: MSG  {conversation_id, seq, sender, text, ts}
                       STATE {conversation_id, state, queue_position?, eta_s?}
```

Agent-facing API:

```
PUT  /v1/agents/{id}/presence      body: {status: online|away|offline, capacity: 3}
     (heartbeat every 10 s over the agent WebSocket)
POST /v1/conversations/{id}/accept     body: {agent_id, offer_id}
POST /v1/conversations/{id}/transfer   body: {target_skill | target_agent_id, note}
POST /v1/conversations/{id}/handback   body: {summary}
POST /v1/conversations/{id}/close      body: {resolution_code}
```

**Idempotency:** Every client write carries a `client_msg_id`. The message service stores it in a dedupe set per conversation, so a retried send never creates a second message.

## Data model

**Conversation (Spanner or another strongly consistent store, keyed by conversation_id):**

```
conversation_id   PK
user_id, region, channel, locale
state             BOT | QUEUED | OFFERED | HUMAN | CLOSED
owner_type        BOT | AGENT | NONE
owner_agent_id    nullable
offer_id          nullable (set while state is OFFERED)
owner_epoch       int64   (fencing token, increments on every ownership change)
skill_required    billing | account | shipping | ...
priority          int     (fraud and security get the top band)
last_seq          int64
created_at, updated_at
```

**Message (wide-column store, row key = conversation_id + seq):**

```
conversation_id, seq (monotonic per conversation), client_msg_id,
sender_type (USER | BOT | AGENT | SYSTEM), sender_id, text, attachments,
bot_confidence (nullable), intent_label (nullable), created_at
```

The row key keeps one conversation's messages together and in order, so a history read is one range scan.

**Agent presence (Redis or an in-memory store with a TTL):**

```
agent:{id} -> {status, skills[], capacity, active_count, last_heartbeat}   TTL 30 s
```

**Skill queues (sorted sets per skill and region):**

```
queue:{region}:{skill} -> members = conversation_id, score = priority band then enqueue time
```

**Audit log (append only):** Every state transition is written with the old state, the new state, the actor and the owner epoch.

## Architecture

```
 User app / Web                                Agent console
      |  WebSocket                                   |  WebSocket
      v                                              v
+-------------------- L7 load balancer (sticky by connection) ---------------+
      |                                              |
      v                                              v
+-----------------+     route by conversation_id    +-----------------+
| WS Gateway pool | <------------------------------> | WS Gateway pool |
| (stateless,     |   connection registry (Redis):   |                 |
|  holds sockets) |   user/agent -> gateway node     |                 |
+-----------------+                                  +-----------------+
      | SEND
      v
+--------------------+   append (seq)   +----------------------------+
| Conversation svc   | ---------------> | Ordered log, partitioned   |
| (owner of state    |                  | by conversation_id         |
|  machine, writes   |                  | (Pub/Sub ordering key or   |
|  with CAS on epoch)|                  |  Kafka-style partitions)   |
+--------------------+                  +----------------------------+
      |    ^                                   |            |           |
      |    | escalate / handback               v            v           v
      |    |                          +-------------+ +-----------+ +-----------+
      |    +------------------------- | Bot worker  | | Fan-out   | | Persister |
      |                               | (classifier,| | to        | | -> message|
      v                               |  LLM + RAG, | | gateways  | |    store  |
+--------------------+                |  confidence)| +-----------+ +-----------+
| Router / Matcher   | <-- presence --+-------------+
| (skill queues,     |     heartbeats from agent gateways
|  offers, leases)   |
+--------------------+
```

**Request path for a user message:**

1. The client sends `SEND` on its socket. The gateway forwards it to the conversation service shard that owns that conversation ID.
2. The conversation service checks the dedupe set, assigns the next `seq` with a conditional write on `last_seq`, and appends the message to the ordered log with the conversation ID as the ordering key.
3. The fan-out consumer looks up which gateway holds each participant's socket and pushes `MSG`. The persister writes the row to the message store. Clients send `ACK` with the highest `seq` they have seen.
4. When the conversation state is `BOT`, the bot worker consumes the message. It runs the intent classifier first. A high-risk intent goes straight to escalation. Otherwise the worker retrieves help articles, runs any tool the intent needs, and computes a confidence score from those results. If the score passes, the LLM writes the reply.
5. The reply streams to the user and is appended to the log as a `BOT` message. A low confidence score, or a user request for a human, triggers `escalate`.

**Conversation state machine:**

```
          create
            |
            v
   +----> BOT ---- escalate (user ask | low conf | risky intent) ----> QUEUED
   |        ^                                                          |   ^
   |        | handback                              offer to agent     |   | offer timeout
   |        |                                                          v   | or decline
   |      HUMAN <------------- accept (lease granted) ------------- OFFERED
   |        |
   |        +-- transfer --> QUEUED (new skill, priority kept)
   |        |
   +--------+-- close --> CLOSED  (BOT can also close on resolution or idle timeout)
```

Every transition is a compare-and-set on `(state, owner_epoch)`. A transition that sees a stale epoch fails and the caller re-reads.

## Deep dives

### 1. Single owner per conversation

**Options:** A distributed lock in Redis is fast but can be lost on failover, which allows two owners. A lock service such as Chubby or ZooKeeper is correct but adds a dependency on the hot path. A lease stored as a field in the conversation row in Spanner, with a fencing token, uses the store I already need.

**Choice:** I store ownership in the conversation row. Accepting a conversation is one transaction: read the row, check that `state = OFFERED` and that the offer ID matches, then set `state = HUMAN`, `owner_agent_id = A` and `owner_epoch = epoch + 1`. Only one transaction can win.

**Fencing:** Every agent write carries the epoch it got at accept time. The conversation service rejects any write whose epoch is lower than the current one. So if agent A's console freezes, the router reassigns to agent B, and A then wakes up, A's late messages are rejected and A's console shows that the chat moved.

**Lease expiry:** Agent ownership also has a liveness check. If an agent's presence heartbeat is missing for 30 seconds, the router moves their conversations back to `QUEUED` at the front of the queue with a new epoch. This makes failure recovery automatic without risking two owners.

### 2. Escalation decision and the ML inside the bot

**Problem framing:** The bot needs two decisions per user turn. The first is intent classification: which skill is this, and is it high risk? The second is answerability: should the bot reply, or should it hand off? Answerability is a binary decision with asymmetric costs. A bad bot answer on a refund dispute costs much more than an unneeded escalation.

**Labels:** Intent labels come from agents' resolution codes and the skill queue that finally resolved the chat. Answerability labels come from outcomes: a bot-handled conversation that ended with positive feedback and no repeat contact within 7 days is a positive. A conversation where the user asked for a human right after a bot reply, or reopened within 7 days, is a negative for that reply. A sample of transcripts gets human rubric grading to correct for noisy outcome labels.

**Features:** The features are the current message and recent turns, the classifier's intent probabilities, retrieval scores for the top help articles, whether a tool call succeeded, the user's account tier and past contact count, sentiment, and the number of bot turns so far.

**Model choice and baseline:** The baseline is a rules layer: keyword and regex triggers for "agent", "human" and fraud terms, plus escalation after 3 bot turns without resolution. The production stack keeps those rules as a safety floor and adds a small fine-tuned encoder for intent (fast and cheap, under 20 ms) and an answerability scorer. The scorer is a calibrated gradient-boosted model over the features above. They are all known before the reply is written, so a reply that passes can stream at once. I would calibrate it with isotonic regression so the threshold has a real meaning.

**Threshold:** I set the escalation threshold per intent. For high-risk intents the bot never answers. For low-risk intents I choose the threshold that keeps the bad-answer rate under a target, such as 2 percent, measured on graded samples. Conformal prediction is an option when I need a coverage guarantee on that rate.

**Offline metrics:** I would track intent macro-F1 and recall on high-risk classes, answerability AUC and expected calibration error, and the bad-answer rate at the chosen escalation rate.

**Online metrics:** I would track containment rate (conversations resolved without a human), escalation rate, customer satisfaction after the chat, repeat contact within 7 days, time to first human response, and agent handle time. Containment alone can be gamed by a bot that never lets go, so repeat contact and satisfaction act as guardrails.

**Serving and latency:** The classifier runs first so risky chats skip the LLM. The LLM streams tokens so the user sees text within 1.5 seconds. If the LLM times out after 5 seconds, the worker sends a short holding message and escalates. Prompt prefix caching on the system prompt and help-article context cuts prompt cost.

**Feedback loop:** Escalated chats produce the best training data, because the human's reply shows what the bot should have said. A risk is selection bias: the bot never sees outcomes for chats it always escalates. I would route a small random share of borderline chats with a slightly looser threshold, under human review, to keep exploring.

**Fairness and safety:** I would slice containment and satisfaction by locale, language and account tier to check that one group is not stuck with the bot more often. The LLM output passes a policy filter, the bot cannot issue refunds or change credentials without a human, and PII in prompts is limited to what the tool call needs.

### 3. Routing, queues and presence

**Queues:** Each region keeps one sorted set per skill. The score puts the priority band first and enqueue time second, so fraud chats jump ahead and ties go first-in first-out.

**Matching:** The router runs one active leader per region and skill shard, elected through the lock service. It picks the head of the queue and chooses the online agent with that skill, spare capacity and the fewest active chats. It sends an offer with a 20-second timeout. On decline or timeout the chat goes back to the head of the queue. Pushing offers works better than letting agents pull, because the router sees global load and can enforce fairness across agents.

**Presence:** The agent console sends a heartbeat every 10 seconds, and the presence key has a 30-second TTL. When the key expires, the agent drops out of matching and their open chats return to the queue. Agents can also set themselves to "away" so they finish current chats without getting new ones.

**Queue position:** The router publishes the position and an estimated wait every 15 seconds as a `STATE` event. The estimate uses recent throughput per skill: position divided by chats resolved per minute.

**Cold queue:** If a skill queue waits longer than a set limit, the router can widen the match to agents with a related skill, or offer the user a callback.

## Trade-offs

**Per-conversation order versus global throughput:** I order only within a conversation, which lets the log scale by partition. Cross-conversation order is not needed.

**At-least-once versus exactly-once delivery:** At-least-once with client dedupe on `seq` and server dedupe on `client_msg_id` is simpler and cheaper than true exactly-once.

**Push offers versus agent pull:** Push gives fair load and priority control, but it needs offer timeouts. Pull is simpler but lets fast agents grab easy chats.

**LLM bot versus intent-flow bot:** An LLM covers more questions but costs more and can hallucinate. The rules floor, the classifier and the action limits contain that risk.

**Spanner for state versus Redis for state:** Spanner costs a few milliseconds more per transition, but transitions happen a few times per conversation, so the correctness is worth it. Redis holds only data that can be rebuilt, such as presence and the connection registry.

## Failure modes and monitoring

**Gateway node dies:** Clients reconnect with the last `seq` they acknowledged. The new gateway replays missed messages from the log or the store. The connection registry entry expires and is rewritten.

**Conversation service shard dies:** Another instance takes the shard. State lives in Spanner and the log, so nothing is lost. CAS on `last_seq` stops two instances from assigning the same sequence number during handover.

**Router leader dies:** A new leader is elected within seconds. Offers in flight time out and their chats return to the queue. The accept transaction is still the single source of truth for ownership.

**Agent console freezes:** The heartbeat stops, presence expires, and chats are re-queued with a new epoch. Late writes from the old console fail the epoch check.

**Bot or LLM outage:** A circuit breaker opens, the worker sends a holding message, and all new chats go to `QUEUED`. Queues will grow, so the system shows longer wait estimates and offers callbacks.

**Region outage:** Conversations pinned to the failed region fail over to a secondary region that holds a replica of the state and log. The user reconnects and the history reloads.

**Monitoring:** I would track message delivery p50 and p99, reconnect rate, log consumer lag, queue length and wait time per skill, offer accept rate, agent utilization, epoch-conflict count (this should stay near zero), bot latency and timeout rate, containment, escalation rate by trigger, and satisfaction. Alerts fire on queue wait above the SLO, consumer lag above a few seconds, and any spike in epoch conflicts.

## Follow-ups

**1. Single owner:** Ownership is a field in the conversation row, changed only by a transaction that checks state and offer ID. Each change bumps a fencing epoch, and every agent write must carry the current epoch, so a stale agent can never write.

**2. Message order:** The conversation service assigns a monotonic `seq` with a conditional write, and the log uses conversation ID as the partition or ordering key. Clients render by `seq`, hold back out-of-order frames briefly, and fetch any gap from the history API.

**3. Real-time delivery:** Clients keep one WebSocket to a stateless gateway. A registry maps each user and agent to their gateway node. Fan-out consumers push through that node, and a reconnect replays from the last acknowledged `seq`. Long polling is the fallback for networks that block WebSockets.

**4. Queues and matching:** There is one priority queue per skill and region, a single router leader per shard, and push offers with a timeout. The accept transaction grants the lease.

**5. Presence and load:** Heartbeats every 10 seconds update a TTL key with status, skills, capacity and active count. The router picks the least-loaded eligible agent, and an expired key removes the agent and re-queues their chats.

**6. Mid-conversation failures:** Every component keeps state outside itself, in Spanner, the log or a TTL store. A replacement instance resumes from that state, and idempotency keys plus epoch checks make retries safe.

**7. Bot confidence:** A calibrated answerability scorer combines retrieval scores, tool results and classifier output, which are all known before the reply is written. Thresholds are set per intent against a bad-answer target from graded samples, and high-risk intents always escalate.

## What a strong L4/L5 answer shows

- The candidate states an agenda early and keeps control of the discussion, even when the interviewer asks many probing questions. The reported candidate felt unable to lead the discussion, and the recruiter later rated the round below expectations.
- The candidate draws the state machine and names the exact transaction that makes ownership exclusive, including the fencing token.
- The candidate shows the arithmetic for connections, agents and LLM calls, and spots that bot inference is the dominant cost.
- The candidate separates rebuildable state (presence, connection registry) from durable state (conversations, messages, ownership).
- The candidate treats the escalation decision as an ML problem with labels, calibration, per-intent thresholds and guardrail metrics.
- An L5 answer adds region pinning and failover, a cold-queue policy, the selection-bias problem in the feedback loop, and slice-level fairness checks.
