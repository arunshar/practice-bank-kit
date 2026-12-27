# o047: Browser-based cloud IDE

**Kind:** system-design | **Topic:** ML system design | **Roles:** SWE, Infra Eng, EM | **Level:** not stated | **Round:** phone screen and onsite system design, 60 minutes | **Reported:** Oct 2026 | **Mentions:** 12 (7 in the Aug to Oct 2026 trend report)

**Source:** a reported OpenAI interview (Oct 2026). Two accounts are merged here. One is a question page, and the other is an interview report with a slightly longer list of requirements.

## Problem

Design a development environment that lives entirely in a browser tab. Replit and GitHub Codespaces are the products to picture. A person opens a project, edits its files, runs or debugs the code and works in a terminal. Nothing is installed on the person's own machine.

**What users can do:**

1. Signed-in users create, open and manage project workspaces.
2. They browse folders, and they create, read, edit and delete files. Edits save automatically, and a project can be captured as a snapshot.
3. They run commands in an environment that belongs to that workspace alone. They get back stdout, stderr and the exit status.
4. They watch the output of a long command as it is produced, and they can stop the command.
5. They install packages, for example with `npm install`. The packages remain for as long as the session is active.
6. They share a workspace with other people for viewing or for editing.

**What the system must do:**

- It accepts new languages and runtimes over time.
- It serves many tenants at once. It needs isolation, security, resource limits and fair scheduling between them.
- It carries a large number of concurrent users, and it tries to bring a workspace back when the machine under it fails.

**What to present:** Cover functional and non-functional goals, the services and data stores, and the full path from a click on Run to text on the screen. Then cover isolation and security, the scaling plan, the main bottlenecks and the trade-offs.

The reports name three hard parts: the lifecycle of the virtual machines, live terminal streaming, and strong isolation between users.

## Examples

**Sizing inputs from the question page:**

| Input | Value |
|---|---|
| Concurrent users | 100,000 |
| Resources for each user | 2 vCPU and 4 GB of memory |
| Total compute | 200,000 vCPU and 400 TB of memory |
| Servers at about 40 GB each | about 10,000 |
| Users with a running command | 50 percent, so 50,000 processes |
| Terminal output | 1 KB/s for each process, so 50 MB/s in total |

**A message from the server to the browser:**

```json
{"type": "output", "process_id": "proc-123", "stream": "stdout", "data": "Hello World\n"}
```

**A message from the browser to the server:**

```json
{"type": "input", "process_id": "proc-123", "data": "user typed something\n"}
```

## Constraints

| Goal | Target |
|---|---|
| Workspace startup | under 5 seconds |
| Terminal output latency | under 100 ms |
| Reliability | 99.9 percent |
| Scale | 100,000 users at the same time |
| Security | one user can never reach another user's data |

- The page assumes interactive coding, with a limit of 12 hours for a session.
- Access control for sharing is in scope. Live co-editing of one document is outside the page's scope.

## Variants

1. **SSH host and task scheduler:** This version is in current rotation, and it has no browser editor. The user reaches a provisioned host over SSH, and the design centers on a task scheduler across the fleet of hosts. Before you choose a sandbox or a control plane, ask whether browser features, terminal streaming and long-lived files are out of scope.
2. **Devbox phone screen:** The prompt says "devbox". Candidates lose this round when they describe a generic container platform and never ask what the developer environment is for. One session lasted close to an hour. About ten minutes of it went to the candidate's own questions, and the interviewer gave little direction.

## Follow-ups

1. How does terminal text travel from the container to the browser?
2. How do you make startup fast and avoid cold starts?
3. How are users isolated from each other?
4. What happens when the page is refreshed or the connection drops?
5. How do you control server cost over the lifecycle of a virtual machine?
6. How do the API connection and the WebSocket connection each work, and how does each one fail? One interviewer asked about nearly every part, including both connections and failure handling.
7. How exactly does code get run and built online, and how are the virtual machines controlled? One interviewer spent most of the round here and paid little attention to several people editing together.
8. Is this a shared editor, or does each user get a private virtual machine? Commenters raised this question, and the candidate said that it depends on the design and the interviewer.
9. May you use a cloud VM service, or must you design the sandbox yourself? The answer in the discussion was again that it depends on the design.

## Assumptions

1. **Which prompt:** This is the browser IDE. The SSH version is answered separately in answer.md.
2. **Session type:** Sessions are interactive and end after 12 hours at most. Batch jobs that run for days belong to another product.
3. **Unit of isolation:** Each open workspace has one private sandbox. People who share a workspace share that sandbox.
4. **Persistence:** Files under `/workspace` are durable. Installed packages last for the session only and are rebuilt from the lock file later.
5. **Meaning of saved:** The editor shows "Saved" only after the edit is durable outside the sandbox host. Files that a command writes may lose up to 30 seconds of changes if a host dies.
6. **Host failure:** Files come back on a new host. Running processes do not, and the system never repeats a command on its own.
7. **Sharing:** The modes are private, view and edit. Two editors get conflict detection, and character-level co-editing is an extension.
8. **Building blocks:** Managed databases, object storage and rented servers are allowed. The sandbox layer is designed here, because the interviewers ask about it.
9. **Network:** Outbound traffic is closed except for package registries and an approved list.
10. **Load shape:** The mean session is 2 hours, and the peak start rate is 5 times the average. Neither number comes from the reports.
11. **Idle limits:** Free users get 5 idle minutes and paid users get 30, as the question page suggests.
