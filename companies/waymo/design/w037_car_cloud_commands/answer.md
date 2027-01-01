# w037: Two-way messaging between robot cars and the cloud, design answer

**Main idea:** Keep commands and telemetry on separate paths, because they need opposite guarantees. Commands are few, must be durable and must be traceable. Telemetry is large, and some of it can be dropped. Commands use at-least-once delivery, and a journal on the car makes each effect happen once. The car always makes the final safety decision.

**Pacing:** The candidate reported talking for almost the whole round, so prepare to lead. For a 45 minute round, this plan works: 5 minutes to clarify, 5 on scale, 10 on the architecture, 20 on command delivery and failures, and 5 on trade-offs.

**Clarify:**

Ask these questions first. The stated choice applies if the interviewer has no preference.

| Question | Choice |
|---|---|
| How many cars are connected at once? | 100,000 |
| Can the cloud drive the car directly? | No. It sends requests such as "stop safely", and the car plans the motion. |
| What latency does a safe stop need? | 99% of connected cars answer within 1 second. |
| Must a car work without the cloud? | Yes. A lost link must never make the car unsafe. |
| Who sends commands? | Operators, the dispatch service and maintenance tools send them. |
| Are raw sensor logs included? | No. They use a separate bulk upload. |

**Quality goals:**

- The command path is available 99.99% of the time.
- No accepted command is lost when one region fails.
- Every command ends in a final state, and that state says whether the car confirmed it.
- Telemetry load can never slow down a command.
- Every command can be traced to a person or a service.

**Scale:**

All inputs are assumptions for the exercise.

| Quantity | Arithmetic | Result |
|---|---|---|
| State samples | 100,000 cars x 1 per second | 100,000 messages/s |
| Health reports | 100,000 cars / 10 s | 10,000 messages/s |
| Telemetry bandwidth | 100,000 x 500 B + 10,000 x 2,000 B | 70 MB/s |
| Raw telemetry per day | 70 MB/s x 86,400 s | 6.05 TB |
| Stored per day at an assumed 4x compression | 6.05 / 4 | 1.5 TB |
| Commands, average | 100,000 x 50 / 86,400 | 58/s |
| Commands, peak | 58 x 10 | 580/s |
| State changes, peak | 580 x 6 states | 3,480 writes/s |
| Command storage per day | 5 million x (1 KB + 6 x 300 B) | 14 GB |
| Command storage per year | 14 GB x 365 x 5 replicas | 25.6 TB |
| Stop the whole fleet in 10 s | 100,000 / 10 | 10,000 commands/s |
| Car buffer for one hour offline | 700 B/s x 3,600 | 2.5 MB |

**Gateways:** Each car holds two connections, one active and one warm standby, so there are 200,000 connections. At a planned limit of 10,000 per gateway, the fleet needs 20 gateways. If one of three zones fails, the other two must supply all 20, so each zone runs 10 and the total is 30. Each gateway then normally holds about 6,700 connections.

**What the numbers show:** Average command traffic is small, so the command path can afford a strongly consistent store. A fleet-wide command is the hard case, because it is about 17 times the normal peak. Telemetry needs a partitioned log and cheap storage.

**API:**

Operators and services use this API:

```text
POST /v1/commands
  Idempotency-Key: <uuid>
  {vehicle_id, type, payload, priority, ttl_seconds, expected_mission_version?}
  -> 202 {command_id, state: "CREATED"}

POST /v1/command-groups
  {target: {vehicle_ids | group | region}, type, payload, rate_per_second, abort_if_failure_over}
  -> 202 {group_id, state: "PENDING_APPROVAL" | "RUNNING"}

GET  /v1/commands/{command_id}           -> current state and full history
GET  /v1/commands/{command_id}/events    -> live stream of state changes
POST /v1/commands/{command_id}/cancel    -> best effort until the car starts it
GET  /v1/vehicles/{vehicle_id}/state     -> last known state, its age, and link status
```

The car and the gateway exchange these messages:

```text
Car -> cloud:   Hello {vehicle_id, last_sequence per lane, unresolved command ids, reported config}
Car -> cloud:   CommandEvent {command_id, event_version, RECEIVED | ACCEPTED | REJECTED |
                              STARTED | SUCCEEDED | FAILED, reason, car_time}
Car -> cloud:   TelemetryBatch {boot_id, first_sample_number, samples[]}
Cloud -> car:   Command {the envelope from the question plus lane and control_epoch, all signed}
Cloud -> car:   EventAck {command_id, event_version}
Both ways:      Ping, every 5 seconds
```

**Two different ids:** The `idempotency_key` comes from the caller, and it stops a repeated API call from creating a second command. The `command_id` comes from the server, and it stops a repeated delivery from causing a second action. A strong candidate explains both.

**Protocol:** I choose gRPC streams with typed Protocol Buffers messages. QUIC is the preferred transport, because a session can survive a change of network address and one lost packet does not stall the other streams. Support for gRPC over QUIC differs between language libraries, so I would test the car's library first. If QUIC is blocked, the car falls back to HTTP/2 over TCP. In that case commands and telemetry use separate TCP connections, because one lost TCP packet delays everything behind it. MQTT also fits, especially on small devices, but its delivery levels cover only the hop to the broker. We would still need our own execution states.

**Data model:**

```text
commands            key: (vehicle_id, command_id)
  type, payload, priority, lane, sequence, issued_by, approved_by,
  issued_at, expires_at, expected_mission_version, state, state_version,
  vehicle_confirmed, group_id
  unique index: (issued_by, idempotency_key)

command_events      key: (vehicle_id, command_id, event_version)     append only
  state, reason, car_time, cloud_time, gateway_id

outbox              written in the same transaction as commands

sessions            key: vehicle_id
  for each of the two links: gateway_id, role (active | standby), session_epoch, last_seen

vehicle_shadow      key: vehicle_id
  desired_config_version, reported_config_version, software_version

car journal (on the car's disk)   key: command_id
  envelope, local_state, result, expires_at
```

**Store choice:** Commands live in a strongly consistent database that commits to a quorum across three regions with five replicas. An accepted command therefore survives the loss of a region. The key starts with `vehicle_id`, so all commands for one car sit together and can be ordered cheaply.

**Telemetry stores:** The latest state of each car sits in memory, and 100,000 rows of 1 KB need only 100 MB. Seven days of history sit in a time-series store, and older data goes to a data lake.

**Command states:** The states are CREATED, DISPATCHED, DELIVERED, ACKED and EXECUTING, followed by SUCCEEDED, FAILED or EXPIRED.

| Car event | Cloud state |
|---|---|
| None, but a gateway wrote it to the connection | DISPATCHED |
| RECEIVED, sent after the journal write | DELIVERED |
| ACCEPTED, sent after the safety check | ACKED |
| REJECTED | FAILED, with the reason |
| STARTED | EXECUTING |
| SUCCEEDED or FAILED | The same final state |

Each state has a fixed rank, and `event_version` is that rank. The ranks rise from CREATED to EXECUTING, then comes EXPIRED, and SUCCEEDED and FAILED share the top rank. The cloud applies an event only if its rank is higher, so a late DISPATCHED update cannot overwrite DELIVERED. EXPIRED is the one final state that a car report may replace, and only a final result from the car can replace it. The event history then keeps both rows, because their versions differ. EXPIRED means that the cloud stopped trying. It does not prove that the car did nothing, so `vehicle_confirmed` stays false until the car reports.

**Architecture:**

```text
 Operators / dispatch                                   Dashboards / alerts
        |                                                       ^
        v                                                       |
 API gateway (login, permissions, rate limits)                  |
        |                                                       |
        v                                                       |
 Command service ----> Command DB + outbox + audit log          |
        |                    |                                  |
        | direct push        | change feed                      |
        | (critical)         v                                  |
        |              Command bus (by vehicle_id)              |
        v                    |                                  |
 Router <--------------------+        Telemetry bus ----> stream jobs
   |  looks up session store           ^      |                 |
   v                                   |      v                 v
 Vehicle gateways, 30 in 3 zones ------+   Data lake     Latest state + 7 day store
   ||  active + standby links, mutual TLS
   ||
===||================= cellular network =======================
   ||
 Vehicle agent ---> Journal on disk
   |
   v
 Command arbiter ---> Safety controller ---> Driving system
                       (final decision, works with no cloud)
```

**A safe stop, step by step:**

1. The operator presses stop. The API checks the login and the role.
2. The command service writes the command, the outbox row and the audit event in one transaction.
3. The service then pushes the command straight to the router. The outbox feeds the same command to the bus as a backup, in case the service crashes after the commit.
4. The router finds both gateways of the car and sends the command on both links.
5. The agent checks the signature, the expiry and the journal. It stores the command and replies RECEIVED.
6. The safety controller picks a safe way to stop and replies ACCEPTED. It reports STARTED and later SUCCEEDED.

**Latency budget on a good link:** The estimates are API 20 ms, commit 50 ms, routing 10 ms, gateway 5 ms, downlink 100 ms, journal write 10 ms, safety check 5 ms and uplink 100 ms. The total is 300 ms. The 1 second goal leaves about 700 ms, which is enough for one resend. The first resend leaves 300 ms after the first send, so its answer arrives at about 600 ms. The second resend leaves 600 ms later, and its answer arrives after about 1.2 s.

**Deep dives:**

**1. Delivery and duplicates:** A sender cannot tell a lost message from a lost acknowledgement, so exactly-once delivery is not realistic here. The gateway resends until the car answers or the command expires. For critical commands, the waits are 300 ms, 600 ms, 1.2 s and then 2 s. A resend on the same live TCP or QUIC connection adds little, because the transport already resends lost packets. The useful resend goes over the other link or a new session.

**2. One effect on the car:** The agent writes the `command_id` to disk before it replies. A repeated command gets the stored status back and does not run again. The journal keeps an id until the command has expired and a margin for clock error has passed, so an old message cannot return as new.

**3. Restart in the middle of a command:** A journal cannot make a physical action and a disk write happen as one step. The agent therefore handles two cases after a restart.

- If the entry says RECEIVED or ACCEPTED, the agent checks the expiry and the safety rules again, and then it may run the command.
- If the entry says STARTED, the agent does not simply run it again. It compares the real state of the car with the goal and then finishes the command or reports FAILED.

This works best when a command names a goal. "Be on mission version 8, if the current version is 7" is safe to repeat. "Move to the next mission" is not. A safe stop is naturally safe to repeat, so a full disk must not block it.

**4. Order without blocking:** One sequence for all commands would let a slow configuration change hold up a safe stop. Each car has four lanes instead.

| Lane | Rule |
|---|---|
| Critical | It runs at once and never waits for a gap in the sequence. |
| Mission | It runs in order, and each command names the mission version it expects. |
| Configuration | Only the newest version matters. |
| Diagnostics | Order does not matter. |

A safe stop cancels current mission work. The arbiter then rejects new mission commands until someone with the right role sends a separate release command.

**5. Offline cars:** Three missed pings mark the car offline after 15 seconds. The operator screen shows the last known position with its age, and it never shows an old position as current. Waiting commands stay in the database until they expire. On the car, a local watchdog applies its own policy, such as finishing the trip or pulling over.

When the car returns, these steps happen in order:

1. The car proves its identity and sends Hello with its last sequence in each lane and its unresolved command ids.
2. The car uploads the command events that the cloud has not confirmed. The cloud corrects its records, and an EXPIRED command may become SUCCEEDED.
3. The gateway sends commands that are still valid. Critical commands go first.
4. The car sends its current state, and then it uploads old telemetry at low priority.

**6. Who owns a car:** The session table holds one `session_epoch` for each of the car's two links, and it rises by one each time that link reconnects. A gateway with an old epoch can no longer update that link's entry, and opening the standby link does not invalidate the active one. Each command also carries a `control_epoch`, and the car rejects any value lower than the highest one it has seen. A region that is cut off cannot commit to the quorum, so it cannot create new commands. The epoch stops old commands that it may still hold in memory.

**7. Fleet-wide commands:** One group record stores the target list, and a worker creates one command per car. The command id is a hash of the group id and the vehicle id, so a worker that restarts creates the same ids. Routine groups start with a small test set, run at a limited rate and stop when failures pass a threshold. An emergency group skips the slow ramp. At 10,000 commands per second with 6 states each, the database sees 60,000 writes per second. Partitioning by car spreads this load, and the DISPATCHED updates can be written in batches.

**8. Security:** Each car has a key in secure hardware, and both sides prove their identity with mutual TLS. The command service signs each command with a key that the gateways do not hold. A stolen gateway can delay or drop commands, but it cannot invent one. Certificates are rotated often and can be revoked. Roles limit who can send each type, and only a narrow emergency role may send a safe stop. A command to a region or the fleet needs two approvers. The audit log is append only. The API also checks each payload, limits the number of commands per caller, and raises an alert when a caller's pattern is unusual.

**Trade-offs:**

| Decision | Benefit | Cost |
|---|---|---|
| At-least-once delivery with a car journal | It is simple and survives lost messages. | The car needs durable storage and careful recovery. |
| Quorum commit across regions | No accepted command is lost with one region. | Each command waits about 50 ms. |
| Direct push for critical commands | It avoids the delay of the bus. | There are two paths, so duplicates are normal. |
| Two links per car | A dead gateway or carrier does not cut the car off. | Connection count doubles. |
| Long-lived connections | Commands arrive at once. | Gateways hold state, and deployments must drain slowly. |
| Final decision on the car | A cloud error cannot force an unsafe move. | A valid command can be rejected, and the operator must see why. |
| Dropping telemetry under load | Commands and health data stay fast. | Position history has gaps. |

**When I would choose differently:** For 500 cars in one city, I would use a managed MQTT broker, one regional database and no separate command bus.

**Failure modes and monitoring:**

| Failure | Response |
|---|---|
| Gateway dies | The standby link takes over at once. About 6,700 connections reopen over 10 seconds with random delays, which is 670 per second. |
| Command service crashes after a commit | The outbox feed still delivers the command. |
| Command bus is down | The direct push still serves critical commands. Routine commands wait. |
| Region is lost | The other regions keep the quorum, and cars reconnect with a higher epoch. |
| Database is down | No normal command can be created. Cars keep driving under local rules, and staff use a separate emergency procedure. |
| Acknowledgement is lost | The cloud resends, and the car returns its stored status. |
| Car clock is wrong | The car rejects routine commands until its time is trusted. A signed safe stop still goes to the safety controller. |
| Telemetry surge | Gateways lower the position sampling rate first. Safety and health events are never dropped by choice. |
| Bad command to many cars | Rate limits, two approvals and the stop threshold limit the damage. |

**Main metrics:**

- Time from the API call to ACCEPTED, by command type, region and carrier, at the 50th, 99th and 99.9th percentiles.
- The share of commands in each final state, and the share of EXPIRED commands that no car confirmed.
- The age of the oldest outbox row and the lag of each bus partition.
- The rates of resends, duplicates and rejections, with reasons.
- Connected cars compared with expected cars, by region, carrier and software version.
- The number of old-epoch messages rejected.

**Alerts:** Page the on-call engineer when critical commands miss the 1 second goal at a rate that would soon use up the monthly error budget. Page also when many cars disconnect in one area. A single offline car goes to the operations team. Test cars in each region receive a harmless command every minute, so the team sees a broken path before an operator needs it.

**Tracing:** The `command_id` acts as the trace id in every log, on the car and in the cloud.

**Follow-ups:**

1. **Lost acknowledgement:** The operator sees DISPATCHED and a note that the car has not confirmed. The gateway resends, and the car answers from its journal. If the link stays down, the command becomes EXPIRED and unconfirmed until the car returns.
2. **Restart in the middle:** The journal state decides. A command that had started is checked against the real state of the car and is not run again blindly.
3. **Stop a whole city:** Use a region group with the emergency role and two approvers. At 10,000 commands per second, 5,000 cars take about half a second to send. The two approvals take longer than the sending, so both approvers must be on duty and the screen must be ready in advance. Each car still picks a safe place to stop, because stopping on a rail crossing or in front of a fire station causes new danger.
4. **Conflicting operators:** Both commands name the mission version they expect. The first one raises the version, so the second one fails with a clear reason. A safe stop wins over both.
5. **Region cut off:** It cannot commit without the quorum, so it creates no commands. Cars reject its old epoch after they connect elsewhere.
6. **Offline for two hours:** A safe stop has expired. A mission command fails its version check if the mission changed. The newest configuration still applies, because it describes a desired state.
7. **Stolen gateway:** The attacker can read traffic on that gateway and can block messages. The attacker cannot sign commands. The standby link reduces the effect of blocking, and revoking the gateway's certificate ends the access.
8. **Ten times more cars:** Telemetry reaches 700 MB/s and connections reach 2 million. I would split the fleet into independent cells of about 100,000 cars. Each cell has its own gateways, bus and database partitions, so one failure affects one cell.

**What a strong answer shows at each level:**

The report does not state a level, so this table is a general guide.

| Level | What the answer shows |
|---|---|
| Mid-level (L4) | It has a clear diagram, separate command and telemetry paths, command states, retries with an id, and basic numbers. |
| Senior (L5) | It explains why exactly-once delivery fails, handles the restart case, uses priority lanes and expiry, and leads the discussion without prompts. |
| Staff (L6) | It adds epochs against double control, limits the damage of fleet-wide commands, defines service goals and alerts, and plans cells and staged rollout. |

**Common mistakes:**

- The design needs the cloud for the car to be safe.
- One queue carries both telemetry and commands.
- The word "sent" is shown to the operator as if it meant "done".
- Old commands run after a long outage.
