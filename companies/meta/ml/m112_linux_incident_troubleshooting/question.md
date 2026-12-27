# m112: Linux incident troubleshooting for production engineers

**Kind:** ml-fundamentals | **Topic:** ML system design | **Difficulty:** medium | **Roles:** Production Engineer, Infra Eng, Perf Eng | **Level:** IC4 in one report, not stated in the others | **Round:** phone screen or onsite deep dive, 45 minutes | **Reported:** Aug 2026, Sep 2026 | **Mentions:** 4 | **Source:** a reported Meta interview (Aug 2026 and Sep 2026)

## Problem

This is a spoken round about a live production incident. You do not write code.

1. The interviewer gives you an incident in about one sentence.
2. You state a hypothesis and name the Linux command that tests it.
3. The interviewer tells you what that command prints.
4. You say what the output rules in or out, and you choose the next command.
5. You repeat this until you can name the root cause and show the evidence for it.
6. You then give two separate answers. The first is the action that stops customer harm now. The second is the change that stops the incident from coming back.

For every step, be ready to say four things:

- the idea you are testing,
- the signal, log or metric that would support or reject it,
- the exact command,
- the part of the system that the result points to. The candidates are the network, the host, operating system resources, the application process, a downstream dependency, and a recent deploy or change.

You must also explain how you limit user impact while you investigate, and when you would escalate or roll back.

## Examples

The reports hold no full transcript. These are the openings that a candidate can expect, without their causes.

| # | Opening line | Starting facts |
|---|---|---|
| E1 | Customers cannot place orders. | The page arrives at 2 AM. Nobody changed the code recently, and traffic is normal. |
| E2 | One server in the fleet has failed. | Equivalent servers still serve traffic normally. |
| E3 | A deployed service has a version problem. | You have a shell on the hosts. |

For E2, the failure can take any of these forms:

| Form | What monitoring shows |
|---|---|
| a | The host does not answer. |
| b | The service process has exited. |
| c | The service keeps restarting. |
| d | A resource on the host has run out. |
| e | The host answers, but its responses are wrong. |

A single turn of the dialogue looks like this. The output is invented for practice.

```text
You:          I suspect that the host rebooted. I will run `uptime`.
Interviewer:  up 212 days, load average: 0.41, 0.38, 0.40
You:          The host did not reboot and it is not busy, so I will look at the service next.
```

## Constraints

- The round lasts 45 minutes. One phone screen paired this scenario with a simple coding exercise, so your share of the time may be shorter.
- The answer is spoken. The interviewer plays the terminal, so vague requests get vague output.
- One guide says that the order of your questions counts for more than the final answer.
- The same guide says that asking for a dashboard as the first move fails the round. The interviewer wants probes at the Linux level.
- Say aloud when you move from diagnosis to mitigation, and again when you move to the lasting fix.
- The interviewer can add new limits at any time.

## Variants

1. **Failed orders:** The web tier returns HTTP 500 when a customer submits an order. The cause is a database write that fails because the disk has reached 100%.
2. **Crash loop:** A service restarts again and again after log rotation. The rotation damaged a configuration file while the daemon was reading it.
3. **One slow host:** The p99 latency is high on a single host. Its disk is failing and reports SMART warnings.
4. **Version mismatch:** A deployment left the wrong version running, or the rollout itself went wrong. You find the difference with Linux commands and terminal output.
5. **One dead server:** A single server has crashed while its peers are healthy. You describe each step and name a concrete command for it.
6. **Structured version of the dead server:** You give the hypothesis, signals and commands for every step. You separate the six fault locations, protect users, and state your rule for escalation or rollback.
7. **Other common causes:** The guide also lists an out-of-memory kill, a stuck connection pool, an expired certificate, broken DNS and a runaway log.

## Follow-ups

1. Which exact commands would you run at each step?
2. What changes if you have no metrics at all?
3. What changes if customers are being hurt while you investigate?
4. What is the immediate mitigation, and how does the durable fix differ from it?
5. How do you decide between the network, the host, its resources, the process, a dependency and a recent change?
6. When do you escalate, and when do you roll back?
7. Can you tell one incident story for each layer: disk, memory, network, kernel and application?

## Assumptions

- **Access:** I have a shell with `sudo` on the hosts and on a jump host. I ask if a command is not allowed.
- **Platform:** The hosts run a systemd-based Linux distribution. If they run containers, I use the matching container commands.
- **Database in E1:** The report does not say which database it is or where it runs. I assume PostgreSQL on its own host, and I confirm this before I act.
- **Service path:** I assume a load balancer, a web tier, and a database. I ask the interviewer to correct this picture in the first minute.
- **Log rotation variant:** The report does not give the mechanism. I assume that a wide file pattern in the rotation rule also matched the configuration file, and that the reload signal made the daemon read an empty file.
- **Version mismatch variant:** This report is one line long. I assume that one host still runs the old binary after a rollout that was marked as complete.
- **Dates:** The version mismatch report is from Aug 2026, and its own tag places the interview in late 2025. I keep the posting month in the metadata.
- **Dashboard warning:** I read this as advice about the first move. I still use the facts in the alert, and I confirm the scope with a command such as `curl` against a peer.
- **Detailed prompt for the dead server:** The candidate reported only that one server crashes and that commands were asked for. The longer list of failure forms comes from a structured summary, so a real interviewer may ask less.
- **Numbers:** All host names, outputs and sizes in `answer.md` are invented for practice.
