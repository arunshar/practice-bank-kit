# c052: Safe configuration changes and deployments for 200 services

**Metadata:** kind system-design | topic ML system design | roles Infra Eng (SRE) | level not stated | difficulty not stated | round first technical screen, 60 minutes shared with five short Python tasks (c019) | reported month Aug 2026 | mentions 1 | source: a reported Citadel interview (Aug 2026)

## Problem

A trading firm runs more than 200 services in several data centers and several cloud regions. Changing a setting or shipping a new build is risky today, because each path is manual and no single place says what should be running.

Design the control plane that replaces this process. Engineers must be able to propose a configuration change or a new build, see it checked, release it in steps, and undo it when it goes wrong. Nobody should need to log in to a host.

The present state has four parts, and your design must deal with each one:

| Legacy channel | How it is changed today |
|---|---|
| Property files | They are checked in to source control. |
| Environment variables | People set them by hand. |
| Shared NFS mount | Operators edit its files in place. |
| Deployment | Scripts connect to hosts one at a time over SSH. |

Your answer must state three things precisely. First, name the system of record. Second, define what rollout and rollback mean. Third, explain how the new path and the old channels run side by side while services migrate.

## Examples

The report gives no sample inputs or outputs. The table of legacy channels above is the only concrete data.

## Constraints

- The fleet has more than 200 services.
- The services span multiple data centers and multiple cloud regions.
- Both failed configuration changes and failed deployments need a rollback.
- Routine deployment cannot depend on an operator using SSH on individual hosts.
- The legacy channels must be migrated or replaced, and they coexist with the new path for a time.
- The exercise is spoken over a screen share, and it comes after the five Python tasks in the same hour. No running code is expected for this part.
- The report gives no traffic level, change rate, host count or recovery target. Ask for them, or state your own.

## Variants

The report shows no variants.

## Follow-ups

The source lists both of these as rehearsal prompts. It does not say that the interviewer asked them.

1. Trace a configuration change and a deployment from start to finish. Show where each legacy channel enters the new workflow, and say how a rollback begins.
2. A rollout succeeds in some regions and fails in others. Explain how the configuration and the service version both return to a pair that is known to work.

## Assumptions

Every number here is a choice made for this bank. None of them was reported.

- **Fleet size:** There are 240 services on six production sites (three data centers and three cloud regions). Each service runs 8 instances per site.
- **Non-production:** Test environments add half as many instances again.
- **Runtime:** Services run as processes or containers on Linux hosts. One agent runs on each host, and a host holds about 10 instances. The design does not require Kubernetes.
- **Change rate:** Each service has 3 code releases and 5 configuration releases per week.
- **Recovery target:** Once a rollback is ordered, every reachable instance is back on the good release within 5 minutes.
- **Control plane outage:** Running services must not notice it. New rollouts may stop until it returns.
- **System of record:** The release registry decides what should run. Git holds the authored source and the review history, and a merge alone changes nothing in production.
- **Release unit:** One release binds one artifact digest to one rendered configuration for each site. The two never move separately.
- **Known good:** A release earns this label at a site only after it passes that site's health gate and soak time.
- **Partial failure policy:** The default is to return every site to the previous good release, including the sites that looked healthy.
- **Legacy precedence:** The report does not say which old channel wins when they disagree. The design measures the effective value for each service and does not assume one global order.
- **Secrets:** They stay in an existing secret manager. Configuration holds references only.
- **Database migrations:** Service teams own them. The control plane only checks whether a release is declared safe to roll back.
- **Trading calendar:** Services that touch live markets have blackout windows, and a normal rollout cannot start inside one.
