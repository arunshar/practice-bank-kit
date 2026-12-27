# x032: Global configuration rollout

**Metadata:** kind system-design | topic ML system design | roles Software Engineer, Data Platform | level not stated | round onsite system design | reported Mar 2026, for interviews held Oct to Dec 2025 | mentions 1 | difficulty untagged

**Source:** a reported Netflix interview (Mar 2026). The source had no solution, so the answer was written for this bank. Everything marked "practice" was also added here.

## Problem

Many services run in several regions of the world, and each one reads configuration such as feature flags and YAML files. Engineers keep that configuration in a Git repository. Design the system that carries a change from the repository to every running service without causing a global outage.

The system must do the following:

1. **Trigger:** A Git commit starts the flow. The repository host tells your system about it with a webhook.
2. **Validation:** The system checks the change against a schema, shows people a difference that they can read, and collects approvals.
3. **Versioning:** Every change receives its own `config_id`, and an auditor can later see its full history.
4. **Rollout:** A change reaches a small canary first. It then spreads in stages, by region or by cluster.
5. **Reliability:** Operations are idempotent, failed steps are retried, and a bad change can be rolled back.
6. **Observability:** Operators can see what each region has acknowledged and what it has applied.
7. **Scale:** Updates are frequent, there are many configs, and several regions roll out in parallel.

Your answer should produce three things:

- **Components and data flow:** Cover parts such as an API gateway, a config service, a validation engine, a config store, a scheduler, a message bus and agents.
- **Storage and messaging model:** Cover topics and partitioning, version tables and rollout status.
- **Strategy for consistency and fault tolerance:** Explain what stays correct when parts fail.

## Examples

The source shows no examples. These practice examples were written for this bank.

| Situation | Expected behavior |
|---|---|
| A commit sets `timeout_ms: "fast"`, and the schema wants an integer | Validation fails with the field name. No region sees the change. |
| The same webhook arrives three times | One change exists, with one `config_id`. |
| A commit raises `retry_limit` from 3 to 5 for the playback service | The reviewer sees `playback/retry_limit: 3 -> 5`. After approval, one canary cluster gets it first. |
| Errors rise in the canary cluster | The rollout stops, the canary returns to the old version, and other regions never see the change. |
| One host is offline during the rollout | It fetches the current version when it returns. |
| An old message for version 7 arrives after version 8 was applied | The agent ignores version 7. |

A practice status view for one change could look like this:

```text
config_id=chg_4812  service=playback  state=BAKING  step=3 of 5
region   targeted  acked  applied  failed
A             800    800      798       2
B               0      0        0       0
```

## Constraints

The source gives no numbers. It says only that updates are frequent, configs are many and regions run in parallel. Ask for numbers before you calculate. The practice scale is in the Assumptions section.

## Variants

- **Reported framing:** Both the interview report and the trend guide compare this system to CI/CD. Expect to explain how shipping configuration differs from shipping code.
- **Practice, flags only:** The system carries only feature flags, and a flag must turn off within seconds.
- **Practice, no message bus:** The interviewer asks you to remove Kafka and still meet the requirements.

## Follow-ups

The source lists no follow-ups. These practice follow-ups match the stated requirements.

1. The webhook is lost, duplicated or delivered out of order. What happens?
2. Two engineers change the same service while a rollout is in progress. What happens?
3. How does the system decide that a canary is healthy?
4. A region loses contact with the control plane in the middle of a rollout. What happens?
5. After a rollback, Git still holds the bad value. How do you stop it from returning?
6. How do you ship an emergency change?
7. One commit changes two services that depend on each other. Is it atomic?
8. Why not let every agent consume from Kafka directly?
9. How is this different from a CI/CD system for code?
10. Who watches the config system itself, and how does it roll out its own config?

## Assumptions

- **Level:** The source does not state a level. The answer targets a senior engineer and marks what goes beyond that.
- **Scale:** There are 5 regions with 8 clusters each, 20,000 hosts, 2,000 services and 100,000 service instances. There are 50,000 configs of about 4 KB and 20,000 changes per day, with bursts of 10 changes per second.
- **Speed:** Within one stage, 99% of live instances apply a change within 30 seconds. A rollback reaches every affected cluster within 60 seconds.
- **Meaning of `config_id`:** It names one change, which can touch several files. Each file also has its own version number.
- **Meaning of acked and applied:** "Acked" means that the agent received and verified the files. "Applied" means that the service loaded them.
- **When approval happens:** Reviewers approve before the merge. A commit pushed directly to the main branch waits for approval inside the system.
- **Unit of rollout:** One service, together with all of its files, moves as one unit. Different services move independently.
- **Consistency:** Regions may run different versions during a rollout. One service instance never sees half of a change.
- **Outage rule:** Services keep running on their last good configuration when the config system is down.
- **Secrets:** Config files hold references to a secret manager, never the secret values.
- **Out of scope:** The system does not deploy binaries, run experiments or build the Git host.
