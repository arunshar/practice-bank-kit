# w037: Two-way messaging between robot cars and the cloud

**Kind:** system-design | **Topic:** general system design | **Roles:** software engineer (SRE area) | **Level:** not stated | **Round:** onsite design | **Reported:** Aug 2026 | **Mentions:** 1

**Source:** a reported Waymo interview (Aug 2026). The candidate's own report is one line about cars and the cloud exchanging commands. The detailed requirements below come from the source's expansion of that line.

## Problem

You run a large fleet of driverless cars. Design the system that carries messages in both directions between those cars and your cloud services.

**Car to cloud:** Each car reports its condition all the time. The reports cover where it is, how fast it is moving, whether its hardware is healthy, what its sensors are doing, and which software release it runs.

**Cloud to car:** Staff and backend services send commands to one car or to many cars at once. The command types are:

- Begin or finish a mission.
- Drive to a given destination.
- Apply a configuration change.
- Return diagnostic data.
- Come to a safe stop.

**Command tracking:** For any command, the cloud must be able to say whether it was sent, whether it reached the car, whether the car acknowledged it, and whether it then succeeded or failed.

Your answer should cover these areas:

1. Requirements and the main quality goals.
2. The architecture and its main components.
3. The protocol, the handling of connections and the message format.
4. Command delivery, including acknowledgements, retries, duplicates and order.
5. Cars that go offline, and what happens when they return.
6. Security, permissions, audit records and monitoring.
7. Growth to a large fleet, and the main failures.

## Examples

This is a sample command envelope. The values are study data.

```json
{
  "command_id": "uuid",
  "vehicle_id": "vehicle-123",
  "type": "SAFE_STOP",
  "payload": {"reason": "operator_request"},
  "priority": "CRITICAL",
  "issued_at": "timestamp",
  "expires_at": "timestamp",
  "sequence": 481,
  "idempotency_key": "uuid",
  "signature": "cloud-signature"
}
```

## Constraints

- Links to the cars can be weak, can drop for a while, or can be cut off by a network partition.
- Safety-critical commands, such as a safe stop, need low latency and a status that can be traced.
- A car must never carry out the same command twice.
- The fleet is large, but no size, message rate or latency target is given.

## Variants

No variants are reported.

## Follow-ups

The report mentions small questions at the end of the round and does not say what they were. The practice questions below are written for this bank.

1. The car carries out a safe stop, but the acknowledgement is lost. What does the operator see, and what happens next?
2. The car's computer restarts in the middle of a command. Does the command run again?
3. How do you stop every car in one city within a few seconds, and who is allowed to do that?
4. Two operators send conflicting commands to the same car. Which one wins?
5. A cloud region is cut off but still running. How do you prevent two regions from controlling one car?
6. The car is offline for two hours. Which waiting commands should still run when it returns?
7. An attacker takes over a gateway. What can the attacker do?
8. How would the design change for ten times as many cars?

## Assumptions

- **Fleet size:** The design target is 100,000 connected cars. This number is chosen for the exercise and is not a Waymo figure.
- **Telemetry rate:** Each car sends a 500 byte state sample every second and a 2 KB health report every 10 seconds. Raw camera and lidar logs use a separate bulk upload system.
- **Command rate:** Each car receives 50 commands per day on average, and the peak rate is 10 times the average.
- **Latency goal:** For a connected car, 99% of safe stop commands get the car's accept or reject answer within 1 second. Routine commands get 5 seconds.
- **Targets:** A command can address one car, a named group, or every car in a region.
- **Meaning of sent:** A command is sent when a gateway writes it to a live connection. It is delivered only when the car says that it has stored it.
- **Double execution:** The network may deliver a command more than once. The car makes sure that its effect happens once.
- **Control boundary:** The cloud asks for an action, and the car decides whether and how to do it safely. Remote steering is out of scope.
- **Loss of the cloud:** A car stays safe without any cloud message. Its own policy decides when a lost link requires it to pull over.
- **Expiry:** Every command has an expiry time. A safe stop expires after 30 seconds, and no command lives longer than 24 hours.
- **Software updates:** The system reports the software version. The delivery of large update files is a separate system.
