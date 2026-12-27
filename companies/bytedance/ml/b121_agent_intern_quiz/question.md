# b121: AI agent intern quiz: OS, TCP, metrics and tool-call tracing

**Kind:** ml-fundamentals | **Topic:** evaluation and experiment design | **Roles:** SWE (AI agent) | **Level:** intern | **Round:** phone screen, held in Chinese | **Reported month:** Sep 2026 | **Mentions:** 1 | **Source:** a reported ByteDance interview (Sep 2026)

## Problem

You are in a phone screen for an AI agent internship. Before the coding task, the interviewer asks four short oral questions. Answer each one aloud.

### Part 1: Virtual memory

Why does an operating system use virtual memory? Can one process have a virtual address space that is larger than the installed RAM?

A full answer covers these points:

- It relates virtual addresses, physical addresses and pages.
- It gives the separate jobs of the MMU, the page tables and the kernel.
- It explains how the scheme provides isolation, protection and a large address space.
- It walks through an access to a page that is not in RAM.
- It says what swap offers and what swap costs in speed.

### Part 2: TCP three-way handshake

How does TCP open a connection, and why does it need the handshake?

A full answer covers these points:

- It names the flags that each side sends and gives a reason for each message.
- It explains the purpose of the initial sequence numbers.
- It argues why two messages are not enough.
- It says what the handshake promises and what it does not promise.

### Part 3: Precision, recall or F1 for three agents

Three AI agents serve different business uses, and you cannot trust their outputs equally. When should precision, recall or F1 be the main metric for judging them?

A full answer covers these points:

- It ties the choice to the business cost of a false positive and of a false negative.
- It explains how much of each error the use case can tolerate.
- It compares the agents with more than one offline number.

### Part 4: Tracing a failed tool call

An agent calls outside tools. One user request can trigger model inference, several tool calls, retries, fallback routes and a handoff to a person. A call then fails, times out or returns something odd. How would you trace it from start to end?

An engineer must be able to find the failing step, its cause, any retries, the inputs and outputs on both sides, and the effect on the user. A full answer covers these points:

- It defines trace IDs, span IDs and the parent-child structure of spans.
- It lists the fields to log for agent steps and tool calls, including input, output and exception status codes.
- It sets rules for timeouts, exceptions, retries, idempotency and partial success.
- It includes log redaction and access control.
- It names the metrics, the alerts and the debugging queries.

## Examples

**Handshake notation (reported):** The source describes the handshake with $x$ as the client's initial sequence number and $y$ as the server's. Fill in the blank table from memory. The complete table is under Follow-ups, so that a drill does not reveal it.

| Step | Direction | Flags | Sequence | Acknowledgment | State after the step |
|---|---|---|---|---|---|
| 1 | client to server | ? | ? | ? | ? |
| 2 | server to client | ? | ? | ? | ? |
| 3 | client to server | ? | ? | ? | ? |

**Confusion matrices (made up for this bank, not reported):** Three agents flag risky requests on the same 1,000 labeled cases, and 100 of the cases are truly risky. Compute precision, recall and F1 for each agent. Then pick an agent when a false positive costs 10 times a false negative, when the costs are reversed, and when the costs are equal.

| Agent | TP | FP | FN | TN |
|---|---|---|---|---|
| A | 60 | 5 | 40 | 895 |
| B | 95 | 95 | 5 | 805 |
| C | 80 | 20 | 20 | 880 |

The source gives no example for Part 1 or Part 4.

## Constraints

- The quiz is spoken, and it comes before one coding task in the same round.
- The interviewer asked which language the candidate preferred, and the interview was then held in Chinese.
- The report gives no time limit for the oral part. The Assumptions section sets one for practice.

## Variants

The source reports no variant of this quiz.

## Follow-ups

1. **Virtual memory:** What job does virtual memory do, and can the virtual address space be larger than physical memory?
2. **TCP:** Why does setup need three messages when two might seem enough?
3. **Metrics:** How does the tolerance for false positives and false negatives change the metric in each scenario?
4. **Tracing:** How would you trace the full chain when a tool call fails or throws an exception?
5. **Coding task:** A task on a directed graph follows the oral part. The question page does not describe it, and this bank matches it to the question on simple paths and simple cycles (b054).

**Complete handshake table (reported data, answer to the blank table above):**

| Step | Direction | Flags | Sequence | Acknowledgment | State after the step |
|---|---|---|---|---|---|
| 1 | client to server | SYN=1 | x | none | client is SYN-SENT |
| 2 | server to client | SYN=1, ACK=1 | y | x + 1 | server is SYN-RECEIVED |
| 3 | client to server | ACK=1 | not shown | y + 1 | client is ESTABLISHED, and the server is too once the ACK arrives |

## Assumptions

The source leaves these points open, and each line states the choice that this entry makes.

1. **The three agents:** The source does not describe the agents or their uses. The answer uses a payment approval agent, an incident detection agent and a support routing agent.
2. **Positive class:** The positive class is the event that the agent acts on or flags. For payment approval, it means "the agent approves the payment". For incident detection, it means "the agent raises an incident".
3. **Trust:** "Trustworthy" means a measured error rate on labeled cases, together with calibrated confidence. It does not mean a general impression of the agent.
4. **Comparison:** Scores are compared directly only when the agents do the same task on the same labeled cases. Agents with different tasks are each judged against their own costs and safety limits.
5. **Zero denominator:** A metric with a zero denominator is reported as undefined, together with the raw counts.
6. **Operating system:** Numbers use x86-64 Linux with 4 KB pages, 48-bit virtual addresses and four page-table levels.
7. **Missing sequence number:** The source does not show the sequence number of step 3. The answer uses x + 1, because the SYN consumes one sequence number.
8. **Tool calls:** Tools are remote HTTP services. Some of them only read data, and some have side effects such as sending a message or making a payment.
9. **Tracing stack:** The design follows the OpenTelemetry trace model. Any backend that can filter spans by attribute will do.
10. **Timing:** Each part gets about 90 seconds for the first answer and about two minutes for follow-ups.
11. **Meaning of VRAM:** The report used "VRAM" loosely for virtual memory. In this entry, VRAM means only video memory on a GPU.
